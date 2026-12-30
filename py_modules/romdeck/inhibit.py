"""Sleep and idle lock while ROMDeck moves data.

Console debate on the test console, 12/12/2026 (point 3), and the 13/12 follow-up: a ROMDeck download runs inside the Python
process (urllib), so the console's power manager saw an idle console and could suspend or reboot it in the middle of a
transfer. While at least one job moves data (download, extraction, installation, move, emulator update), ROMDeck holds one
``systemd-inhibit --what=sleep:idle --mode=block --who=ROMDeck`` lock, given back when the last one ends, fails or is
cancelled, and when the plugin stops.

The locked command is ``cat`` reading a pipe ROMDeck keeps open: closing the pipe ends ``cat``, then ``systemd-inhibit``,
so the lock also goes away if the plugin process dies. Without ``systemd-inhibit`` (or when it refuses), nothing is held and
the transfer goes on as before.

19/12/2026 (test console, console's power manager): logind refuses ``sleep`` to a Decky plugin that is not root (polkit: « Access
denied as the requested operation requires interactive authentication ») and the whole ``sleep:idle`` lock fails, ``idle``
included, so the console never saw ROMDeck's transfers. When ``systemd-inhibit`` ends in error within ``REFUSAL_GRACE``
seconds, ``--what=idle`` alone (accepted without polkit) is taken instead, and kept for the rest of the plugin's life. Each
refusal is logged once; nothing is retried in a loop.
"""
from __future__ import annotations

import logging
import os
import shutil
import signal
import subprocess
import threading
from contextlib import contextmanager

WHO = 'ROMDeck'
WHY = 'Transfert de données en cours'
WHAT_FULL, WHAT_IDLE = 'sleep:idle', 'idle'
# How long a refused lock takes to show: systemd-inhibit asks logind and exits at once when refused.
REFUSAL_GRACE = 0.5
# Jobs that move data on the disk or over the network. Scans and verifications only read; removals are instant.
TRANSFER_KINDS = frozenset({
    'download-install', 'store-download-install', 'store-update-install', 'store-acquisition-import', 'install',
    'game-move', 'game-supplement-install', 'emulator-install', 'emulator-update', 'emulators-update',
    'emulator-rollback', 'system-asset-install', 'system-asset-import', 'libretro-core-install',
    'vita3k-firmware-install', 'rpcs3-firmware-install', 'xbox-disc-convert', 'romm-install',
})
# System tools only: Decky's own library path must not reach them.
_ENV = {'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'LANG': 'C'}


class TransferInhibitor:
    """Reference-counted lock: the first holder starts ``systemd-inhibit``, the last one stops it."""

    def __init__(self, which=shutil.which, popen=subprocess.Popen, stop_timeout: float = 2.0,
                 grace: float = REFUSAL_GRACE, log=None):
        self._which = which
        self._popen = popen
        self._stop_timeout = stop_timeout
        self._grace = grace
        self._log = log or logging.getLogger('romdeck').warning
        self._lock = threading.Lock()
        self._holders = 0
        self._process = None
        self._closed = False
        # What logind still accepts: ``sleep:idle`` first, ``idle`` after a refusal, None once both were refused.
        self._what: str | None = WHAT_FULL

    @property
    def what(self) -> str | None:
        return self._what

    def command(self, what: str = WHAT_FULL) -> list[str] | None:
        inhibit, cat = self._which('systemd-inhibit'), self._which('cat')
        if not inhibit or not cat:
            return None
        return [inhibit, f'--what={what}', '--mode=block', f'--who={WHO}', f'--why={WHY}', cat]

    @property
    def active(self) -> bool:
        with self._lock:
            return self._process is not None and self._process.poll() is None

    def acquire(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._holders += 1
            if self._process is not None and self._process.poll() is None:
                return
            self._process = None
            while self._what is not None:
                command = self.command(self._what)
                if not command:
                    return
                try:
                    process = self._popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL, env=dict(_ENV), close_fds=True,
                                          start_new_session=True)
                except (OSError, ValueError):
                    return
                code = _exit_within(process, self._grace)
                if code is None:
                    self._process = process
                    return
                _stop(process, 0)
                if code == 0:
                    # Ended at once without error: nothing is held, but logind did not refuse; tried again next time.
                    return
                if self._what == WHAT_FULL:
                    self._log('ROMDeck: logind refused the sleep:idle lock (systemd-inhibit exit %s); idle only from now on',
                              code)
                    self._what = WHAT_IDLE
                    continue
                self._log('ROMDeck: logind refused the idle lock too (systemd-inhibit exit %s); transfers go on unlocked',
                          code)
                self._what = None

    def release(self) -> None:
        with self._lock:
            if self._holders > 0:
                self._holders -= 1
            if self._holders:
                return
            process, self._process = self._process, None
        _stop(process, self._stop_timeout)

    def close(self) -> None:
        """Plugin stop: the lock goes away whatever still holds it, and no new one is taken."""
        # 22/12/2026: the unload never waits behind an acquire() still starting ``systemd-inhibit`` (up to its grace):
        # the lock is taken for 0.2 s at most, and each stop stage waits 0.1 s (pipe closed, SIGTERM, SIGKILL).
        locked = self._lock.acquire(timeout=0.2)
        try:
            self._closed = True
            self._holders = 0
            process, self._process = self._process, None
        finally:
            if locked:
                self._lock.release()
        _stop(process, min(self._stop_timeout, 0.1))

    @contextmanager
    def hold(self):
        self.acquire()
        try:
            yield self
        finally:
            self.release()


def _exit_within(process, grace: float):
    """The child's exit code when it ends within ``grace`` seconds (a refused lock), else None (the lock is held)."""
    try:
        return process.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        return None


def _stop(process, timeout: float) -> None:
    """Close the pipe (``cat`` ends, the lock with it), then SIGTERM, then SIGKILL to the whole group."""
    if process is None:
        return
    try:
        if process.stdin:
            process.stdin.close()
    except OSError:
        pass
    for sig in (None, signal.SIGTERM, signal.SIGKILL):
        if sig is not None:
            try:
                os.killpg(process.pid, sig)
            except (OSError, ProcessLookupError):
                try:
                    process.send_signal(sig)
                except (OSError, ProcessLookupError):
                    pass
        try:
            process.wait(timeout=timeout)
            return
        except subprocess.TimeoutExpired:
            continue
