"""Audit (07/12/2026): the Service is built off Decky's event loop, with a time bound.

`main.Plugin._main` used to build `Service(...)` inline: SQLite opening, migrations, profile
rewrites, default locations. An exception (locked or damaged database, unreadable settings,
full disk) left the plugin without `service`, so every RPC answered a raw AttributeError and
the panel stayed blank. The starter keeps a state the `health` RPC can always report:

* ``starting`` while the build thread runs (``error`` with ``timeout`` once it overruns
  ``START_SECONDS``: the thread cannot be killed, a late success still turns it ``ready``);
* ``ready`` once the Service exists;
* ``error`` with a readable message and the technical detail; ``start()`` tries again.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable

START_SECONDS = 20.0

STARTING_MESSAGE = 'ROMDeck démarre ; nouvel essai dans un instant'
TIMEOUT_MESSAGE = ('ROMDeck met trop de temps à démarrer (base de données occupée ou disque lent) ; '
                   'le démarrage continue en arrière-plan')
ERROR_MESSAGE = 'ROMDeck n’a pas pu démarrer : « Réessayer » relance le démarrage, le détail est dans le journal de Decky'


class ServiceStarter:
    """Builds the Service once in a daemon thread and reports where that build stands."""

    def __init__(self, build: Callable[[], Any], timeout: float = START_SECONDS,
                 log: Callable[[str], None] | None = None, clock: Callable[[], float] = time.monotonic,
                 on_ready: Callable[[Any], None] | None = None):
        self._build = build
        self._on_ready = on_ready
        self._timeout = timeout
        self._log = log
        self._clock = clock
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._done = threading.Event()
        self._stopped = False
        self.service: Any = None
        self.state = 'starting'
        self.detail = ''
        self.attempts = 0
        self.started_at: float | None = None

    def start(self) -> bool:
        """Start a build unless one runs or the Service is ready. True when a build was started."""
        with self._lock:
            if self._stopped or self.service is not None or (self._thread is not None and self._thread.is_alive()):
                return False
            self.state, self.detail = 'starting', ''
            self.attempts += 1
            self.started_at = self._clock()
            self._done.clear()
            self._thread = threading.Thread(target=self._run, name='romdeck-start', daemon=True)
            self._thread.start()
            return True

    def _run(self):
        try:
            service = self._build()
        except BaseException as error:   # noqa: BLE001 — any failure must become a readable state
            detail = f'{type(error).__name__}: {error}'.strip()[:300]
            with self._lock:
                self.state, self.detail = 'error', detail
            if self._log:
                try: self._log(f'ROMDeck service start failed: {detail}')
                except Exception: pass   # noqa: BLE001 — logging never hides the state
        else:
            close = None
            with self._lock:
                if self._stopped:
                    close = getattr(service, 'close', None)
                else:
                    # The plugin's `service` is set before `ready` is reported: health never sees a half state.
                    if self._on_ready: self._on_ready(service)
                    self.service, self.state, self.detail = service, 'ready', ''
            if close:   # unloaded while the build ran: nobody else would close it
                try: close()
                except Exception: pass   # noqa: BLE001
        finally:
            self._done.set()

    def wait(self, timeout: float | None = None) -> bool:
        return self._done.wait(timeout)

    def stop(self):
        """Plugin unload: a build that ends later closes its own Service."""
        with self._lock:
            self._stopped = True

    def status(self) -> dict:
        with self._lock:
            state, detail = self.state, self.detail
            running = self._thread is not None and self._thread.is_alive()
            elapsed = max(0.0, self._clock() - self.started_at) if self.started_at is not None else 0.0
        code = state
        if state == 'starting' and running and elapsed > self._timeout:
            state, code = 'error', 'timeout'
        message = {'ready': '', 'starting': STARTING_MESSAGE, 'timeout': TIMEOUT_MESSAGE}.get(code, ERROR_MESSAGE)
        return {'state': state, 'code': code, 'message': message, 'detail': detail, 'attempts': self.attempts,
                'elapsedMs': int(elapsed * 1000), 'retryable': state == 'error' and not running}


class ServiceUnavailable:
    """Stands for the Service until it is built: any use raises the starter's readable message."""

    def __init__(self, starter: ServiceStarter):
        object.__setattr__(self, '_starter', starter)

    def __getattr__(self, name):
        raise RuntimeError(self._starter.status()['message'] or STARTING_MESSAGE)

    def __bool__(self):
        return False
