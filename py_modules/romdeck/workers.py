"""Thread pools that never hold the backend's exit (22/12/2026).

Decky Loader 4.0.0 kills a plugin backend that is still alive 5 s after its stop request. After hours of use, ROMDeck's
reload ended that way while a fresh start stopped in 0.1 s: ``concurrent.futures.ThreadPoolExecutor`` workers are
non-daemon threads that the interpreter joins without any time limit when the process exits (``threading._shutdown``
runs ``concurrent.futures.thread._python_exit``, which joins every worker ever started), and a download, an extraction
or a network read still running there kept the process alive past Decky's budget even after ``shutdown(wait=False)``.

``DaemonExecutor`` keeps the parts of ``ThreadPoolExecutor`` ROMDeck uses (``submit`` returning a
``concurrent.futures.Future``, ``shutdown(wait, cancel_futures)``, the ``with`` block, ``_threads``, ``_shutdown``) with
daemon workers that are registered nowhere: once ``_unload`` returns, nothing waits for them.
"""
from __future__ import annotations

from concurrent.futures import Future
import itertools
import queue
import threading


class DaemonExecutor:
    """A bounded pool of daemon worker threads, started on demand."""

    _ids = itertools.count()

    def __init__(self, max_workers: int | None = None, thread_name_prefix: str = ''):
        if max_workers is None:
            max_workers = 4
        if max_workers <= 0:
            raise ValueError('max_workers must be greater than 0')
        self._max_workers = int(max_workers)
        self._prefix = thread_name_prefix or f'DaemonExecutor-{next(self._ids)}'
        self._work_queue: queue.SimpleQueue = queue.SimpleQueue()
        self._idle = threading.Semaphore(0)
        self._threads: set[threading.Thread] = set()
        self._lock = threading.Lock()
        self._shutdown = False

    def submit(self, fn, /, *args, **kwargs) -> Future:
        with self._lock:
            if self._shutdown:
                raise RuntimeError('cannot schedule new futures after shutdown')
            future: Future = Future()
            self._work_queue.put((future, fn, args, kwargs))
            self._adjust_thread_count()
            return future

    def map(self, fn, *iterables, timeout: float | None = None):
        """Like ``Executor.map``: every call submitted at once, results yielded in order."""
        futures = [self.submit(fn, *args) for args in zip(*iterables)]
        def results():
            try:
                for future in futures:
                    yield future.result(timeout)
            finally:
                for future in futures:
                    future.cancel()
        return results()

    def _adjust_thread_count(self):
        if self._idle.acquire(timeout=0):
            return
        if len(self._threads) < self._max_workers:
            thread = threading.Thread(target=self._work, name=f'{self._prefix}_{len(self._threads)}', daemon=True)
            thread.start()
            self._threads.add(thread)

    def _work(self):
        while True:
            item = self._work_queue.get()
            if item is None:
                # wakes the next worker too
                self._work_queue.put(None)
                return
            future, fn, args, kwargs = item
            del item
            if future.set_running_or_notify_cancel():
                try:
                    result = fn(*args, **kwargs)
                except BaseException as error:   # noqa: BLE001 — handed to the caller through the future
                    future.set_exception(error)
                    del error
                else:
                    future.set_result(result)
                    del result
            del future, fn, args, kwargs
            if self._shutdown:
                self._work_queue.put(None)
                return
            self._idle.release()

    def shutdown(self, wait: bool = True, *, cancel_futures: bool = False):
        with self._lock:
            self._shutdown = True
            if cancel_futures:
                while True:
                    try:
                        item = self._work_queue.get_nowait()
                    except queue.Empty:
                        break
                    if item is not None:
                        item[0].cancel()
            self._work_queue.put(None)
        if wait:
            for thread in list(self._threads):
                thread.join()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.shutdown(wait=True)
        return False
