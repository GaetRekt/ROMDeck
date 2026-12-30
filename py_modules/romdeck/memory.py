"""Give memory back to the system after a heavy one-shot task (20/11/2026).

ROMDeck's backend lives as long as Steam. glibc keeps freed heap memory in the process; Python
keeps its arenas while a single object in them is alive. Measured: a 15 MB EmulationStation
gamelist parsed three times left the process at 76 MB after everything was freed;
`malloc_trim(0)` brought it back to 16 MB. GameDeck rc633 found the same on the test console
(1 483 → 526 MB after a source sync). Called at the end of each job and after reading
gamelists; never required for correctness, never raises.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import gc
import threading

_LIBC = None
_LOCK = threading.Lock()


def _libc():
    global _LIBC
    if _LIBC is None:
        try:
            name = ctypes.util.find_library('c') or 'libc.so.6'
            library = ctypes.CDLL(name)
            _LIBC = library if hasattr(library, 'malloc_trim') else False   # musl has none
        except OSError:
            _LIBC = False
    return _LIBC


def release() -> bool:
    """Collect cycles, then hand free heap pages back to the system. True if trimmed."""
    if not _LOCK.acquire(blocking=False):
        return False   # another thread is already doing it
    try:
        gc.collect()
        library = _libc()
        if not library:
            return False
        try:
            return bool(library.malloc_trim(0))
        except (OSError, AttributeError, ValueError):
            return False
    finally:
        _LOCK.release()
