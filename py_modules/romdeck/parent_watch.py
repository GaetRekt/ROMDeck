"""Stop with the Decky that started this backend (19/12/2026).

Decky Loader runs with ``KillMode=process``: when it restarts, the old plugin backends can stay alive (SkullKey measured
eight, one of them at 4.5 GB). Each backend therefore watches its parent, by PID **and** start time (a PID can be reused):
when that process is gone, or when this backend was handed to another parent, it stops its own child processes (they get
a SIGTERM, then a SIGKILL two seconds later) and leaves. Games started through Steam are not children of the backend and
are never touched.
"""
from __future__ import annotations

import os
from pathlib import Path
import signal
import threading
import time


def start_time(pid: int, proc: Path = Path('/proc')) -> int | None:
    """Field 22 of /proc/<pid>/stat (start time in clock ticks), or None when the process is gone."""
    try:
        text = (proc / str(int(pid)) / 'stat').read_text(errors='replace')
        return int(text.rsplit(')', 1)[1].split()[19])
    except (OSError, ValueError, IndexError):
        return None


def descendants(pid: int, proc: Path = Path('/proc'), limit: int = 2000) -> list[int]:
    """Every process under ``pid``, children first (bounded walk of /proc)."""
    parents: dict[int, list[int]] = {}
    try:
        names = os.listdir(proc)
    except OSError:
        return []
    for name in names[:20000]:
        if not name.isdigit():
            continue
        try:
            parent = int((proc / name / 'stat').read_text(errors='replace').rsplit(')', 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        parents.setdefault(parent, []).append(int(name))
    out, queue = [], [int(pid)]
    while queue and len(out) < limit:
        for child in parents.get(queue.pop(0), []):
            out.append(child)
            queue.append(child)
    return out


class ParentWatch:
    """Watch the parent; call ``on_gone`` once (from a daemon thread) when it disappears."""

    def __init__(self, on_gone, pid: int | None = None, proc: Path = Path('/proc'), interval: float = 10.0,
                 own_ppid=os.getppid):
        self.proc = Path(proc)
        self.pid = int(pid if pid is not None else own_ppid())
        self.start = start_time(self.pid, self.proc)
        self.on_gone, self.interval, self.own_ppid = on_gone, max(0.05, float(interval)), own_ppid
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.fired = False

    def parent_alive(self) -> bool:
        """The same process is still our parent: its PID still runs, started at the same time, and is still our ppid."""
        if self.start is None or self.pid <= 1:
            return False
        try:
            if int(self.own_ppid()) != self.pid:
                return False
        except Exception:
            return False
        return start_time(self.pid, self.proc) == self.start

    def check(self) -> bool:
        """One check; True when the parent is gone (``on_gone`` then called once)."""
        if self.fired or self.parent_alive():
            return False
        self.fired = True
        try:
            self.on_gone()
        except Exception:
            pass
        return True

    def start_thread(self):
        """Check every ``interval`` seconds until stop(). Does nothing when the parent could not be read at start."""
        if self.start is None or self._thread is not None:
            return self
        def run():
            while not self._stop.wait(self.interval):
                if self.check():
                    return
        self._thread = threading.Thread(target=run, name='romdeck-parent-watch', daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()


def stop_children(pid: int | None = None, proc: Path = Path('/proc'), grace: float = 2.0, kill=os.kill,
                  sleep=time.sleep) -> list[int]:
    """SIGTERM to every process under ``pid`` (this backend by default), then SIGKILL to those still there."""
    own = int(pid if pid is not None else os.getpid())
    children = descendants(own, proc)
    for child in reversed(children):
        try:
            kill(child, signal.SIGTERM)
        except OSError:
            pass
    if children:
        sleep(grace)
        for child in reversed(children):
            if start_time(child, proc) is not None:
                try:
                    kill(child, signal.SIGKILL)
                except OSError:
                    pass
    return children
