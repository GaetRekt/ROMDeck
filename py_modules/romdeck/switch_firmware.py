"""Switch system firmware layouts (Ryujinx/Ryubing vs Eden) for ROMDeck-managed installs.

Ryujinx only enumerates *directories* under ``bis/system/Contents/registered`` and
reads ``<nca id>.nca/00`` inside each; a flat ``<id>.nca`` file is ignored
(test machine, 16/11/2026: "Using Firmware Version:" empty with 238 flat NCAs; with the
directory layout Ryubing 1.3.3 reports 22.5.0 and loads a retail XCI). Eden
reads flat ``<id>.nca`` files.
"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

NCA_NAME=re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]{0,79}\.nca")
MAX_NCAS=8192


def firmware_ncas(root: Path) -> list[tuple[str,Path]]:
    """(``<id>.nca``, regular file) for both layouts; symlinks and odd entries are skipped."""
    result=[]
    root=Path(root)
    if not root.is_dir() or root.is_symlink(): return result
    for entry in sorted(root.iterdir()):
        if entry.is_symlink() or not NCA_NAME.fullmatch(entry.name): continue
        if entry.is_file():
            result.append((entry.name,entry))
        elif entry.is_dir():
            part=entry/"00"
            if part.is_file() and not part.is_symlink() and not (entry/"01").exists():
                result.append((entry.name,part))
        if len(result)>MAX_NCAS: raise ValueError("Firmware Switch hors limites")
    return result


def firmware_present(root: Path) -> bool:
    try: return any(path.stat().st_size>0 for _,path in firmware_ncas(root))
    except (OSError,ValueError): return False


def flat_ncas(root: Path) -> list[Path]:
    root=Path(root)
    if not root.is_dir() or root.is_symlink(): return []
    return [entry for entry in sorted(root.iterdir())
            if NCA_NAME.fullmatch(entry.name) and entry.is_file() and not entry.is_symlink()]


def migrate_flat_ryujinx_firmware(root: Path) -> dict:
    """Rebuild a flat ROMDeck-installed Ryujinx firmware as ``<id>.nca/00`` (hard links).

    The previous tree is kept as ``registered.romdeck-backup-<time>``; nothing is deleted.
    """
    root=Path(root)
    flat=flat_ncas(root)
    if not flat: return {"state":"not_needed"}
    if any(entry.is_dir() for entry in root.iterdir() if NCA_NAME.fullmatch(entry.name)):
        return {"state":"mixed_layout_left_untouched"}
    staging=root.with_name(".registered.romdeck-layout")
    if staging.exists() or staging.is_symlink(): raise FileExistsError("Staging firmware Ryujinx déjà présent")
    staging.mkdir(mode=0o700)
    try:
        for entry in root.iterdir():
            target=staging/entry.name
            if entry in flat:
                target.mkdir(mode=0o755);os.link(entry,target/"00")
            elif entry.is_file() and not entry.is_symlink():
                os.link(entry,target)
            else:
                raise ValueError("Entrée firmware inattendue ; migration abandonnée")
        backup=root.with_name(f"registered.romdeck-backup-{int(time.time())}")
        if backup.exists() or backup.is_symlink(): raise FileExistsError("Backup firmware déjà présent")
        os.rename(root,backup)
        try: os.rename(staging,root)
        except Exception:
            os.rename(backup,root);raise
    except Exception:
        for path in sorted(staging.rglob("*"),reverse=True) if staging.exists() else []:
            path.rmdir() if path.is_dir() else path.unlink()
        if staging.exists(): staging.rmdir()
        raise
    return {"state":"migrated","ncas":len(flat),"backup":str(backup)}
