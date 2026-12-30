"""Helper processes ROMDeck starts for its own jobs, stopped at unload (22/12/2026).

Only what a job starts and waits for is registered here (a Flatpak installation, a 7z extraction): never an emulator, a
game, a room server kept across reloads or anything Steam started. ``stop_all`` sends SIGTERM, waits a few tenths of a
second, then SIGKILL, and never waits after the SIGKILL: the plugin's unload stays well under Decky's 5 s.
"""
from __future__ import annotations

from contextlib import contextmanager
import os
import signal
import threading
import time

_lock = threading.Lock()
_live: dict[int, object] = {}


def track(process):
    with _lock:
        _live[id(process)] = process
    return process


def untrack(process) -> None:
    with _lock:
        _live.pop(id(process), None)


@contextmanager
def owned(process):
    track(process)
    try:
        yield process
    finally:
        untrack(process)


def live() -> list:
    with _lock:
        return [process for process in _live.values() if _running(process)]


def _running(process) -> bool:
    try:
        return process.poll() is None
    except Exception:   # noqa: BLE001
        return False


def _signal(process, sig) -> None:
    try:
        # A helper started in its own session is stopped with its group (7z or flatpak children).
        if os.getpgid(process.pid) == process.pid and process.pid != os.getpgid(0):
            os.killpg(process.pid, sig)
            return
    except (OSError, AttributeError):
        pass
    try:
        process.send_signal(sig)
    except (OSError, ProcessLookupError):
        pass


def stop_all(budget: float = 0.3, clock=time.monotonic, sleep=time.sleep) -> list[int]:
    """SIGTERM every registered helper still running, SIGKILL those left after ``budget``; returns their PIDs."""
    targets = live()
    for process in targets:
        _signal(process, signal.SIGTERM)
    deadline = clock() + max(0.0, float(budget))
    while any(_running(process) for process in targets) and clock() < deadline:
        sleep(0.02)
    for process in targets:
        if _running(process):
            _signal(process, signal.SIGKILL)
    with _lock:
        for process in targets:
            _live.pop(id(process), None)
    return [int(getattr(process, 'pid', 0) or 0) for process in targets]
