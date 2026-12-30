"""Give a finished file its final name without ever replacing another one, on every file system.

A hard link then the removal of the temporary name does it in one step where links exist. exFAT and FAT, the usual formats
of memory cards and external disks, have none: `link` answers EPERM and the import, or the download, failed at 100 %.
"""
from __future__ import annotations

import ctypes
import errno
import os
from pathlib import Path

# What file systems without hard links answer (EPERM: exFAT, FAT; the others: network and FUSE file systems).
NO_HARD_LINKS = frozenset({errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.ENOSYS, errno.EMLINK})
_AT_FDCWD = -100
_RENAME_NOREPLACE = 1


def _rename_noreplace(source: Path, target: Path) -> bool:
    """The kernel's own « rename unless the name is taken »; False when the system or the file system lacks it."""
    try:
        rename = ctypes.CDLL(None, use_errno=True).renameat2
    except (OSError, AttributeError):
        return False
    rename.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    rename.restype = ctypes.c_int
    if rename(_AT_FDCWD, os.fsencode(source), _AT_FDCWD, os.fsencode(target), _RENAME_NOREPLACE) == 0:
        return True
    code = ctypes.get_errno()
    if code in (errno.EINVAL, errno.ENOSYS, errno.ENOTSUP, errno.EOPNOTSUPP):
        return False
    raise OSError(code, os.strerror(code), str(source), None, str(target))


def publish(source: Path, target: Path) -> None:
    """Move ``source`` to ``target`` in the same file system. FileExistsError when the name is taken, by a file, a folder or
    a link: nothing is replaced and ``source`` stays."""
    source, target = Path(source), Path(target)
    try:
        os.link(source, target)
    except OSError as error:
        if error.errno not in NO_HARD_LINKS:
            raise
        if _rename_noreplace(source, target):
            return
        # Last resort: the name is taken first with an empty file of our own (O_EXCL), which the rename then replaces.
        os.close(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600))
        try:
            os.rename(source, target)
        except OSError:
            target.unlink(missing_ok=True)
            raise
        return
    source.unlink()
