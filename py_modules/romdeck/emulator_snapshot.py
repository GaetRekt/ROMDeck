"""Copy an emulator's saves before ROMDeck updates it (audit F-08, 18/11/2026).

Emulators rewrite their own folders on update or first start. The snapshot is a tar.gz in
ROMDeck's data (`save-snapshots/before-emulator-update/`), listed by the backup inventory.
Paths in the archive are relative to the home folder, so it can be restored by hand with
`tar -xzf … -C ~`.

Rotation (robustness review, 27/12/2026): once a new copy has been written in full, only
the three newest copies of that emulator are kept; older ones are removed and logged. Only files
whose name is exactly the one this module writes (`<adapter>-YYYYMMDD-HHMMSS.tar.gz`, regular file,
directly in that folder) are ever considered: never the saves themselves, never another file, and
nothing at all when the new copy was not written."""
from __future__ import annotations

import logging
import os
import re
import shutil
import stat
import tarfile
import time
from pathlib import Path

MAX_BYTES = 4 * 1024 ** 3
MAX_FILES = 50000
FREE_MARGIN = 256 * 1024 ** 2
KEEP_COPIES = 3
SNAPSHOT_FOLDER = ('save-snapshots', 'before-emulator-update')
_ADAPTER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,63}')


# Lot 7 (test machine, 19/11/2026): a real Stella update copied nothing — 21 Flatpak emulators had no
# known save folder, RetroArch included. Explicit folders where the emulator keeps its saves
# and states (RetroArch's config holds 264 MB of cores and assets: only saves and states).
PRE_UPDATE_FOLDERS = {
    'retroarch': ('.var/app/org.libretro.RetroArch/config/retroarch/saves',
                  '.var/app/org.libretro.RetroArch/config/retroarch/states'),
    'stella': ('.var/app/io.github.stella_emu.Stella/config/stella/state', '.config/stella/state'),
}


def save_folders_for(adapter: str, home: Path, extra: list[str] | tuple[str, ...] = (),
                     app_ids: list[str] | tuple[str, ...] = ()) -> list[Path]:
    from .save_locations import EMULATOR_SAVE_FOLDERS
    folders = []
    for emulator, _label, relatives in EMULATOR_SAVE_FOLDERS:
        if emulator == adapter:
            folders += [Path(home) / relative for relative in relatives]
    folders += [Path(home) / relative for relative in PRE_UPDATE_FOLDERS.get(adapter, ())]
    if not folders:
        # Any other Flatpak emulator: its own config and data folders, within the size limit.
        for app_id in app_ids:
            if isinstance(app_id, str) and app_id and '/' not in app_id and not app_id.startswith('.'):
                folders += [Path(home) / '.var/app' / app_id / 'config', Path(home) / '.var/app' / app_id / 'data']
    folders += [Path(path) for path in extra if path]
    seen, result = set(), []
    for folder in folders:
        if folder.is_symlink() or not folder.is_dir():
            continue
        key = str(folder.resolve())
        if key not in seen:
            seen.add(key); result.append(folder)
    return result


def snapshot(adapter: str, folders: list[Path], home: Path, base: Path, cancel, progress) -> dict:
    files = []
    total = 0
    for folder in folders:
        for current, directories, names in os.walk(folder, followlinks=False):
            directories[:] = [name for name in directories if not (Path(current) / name).is_symlink()]
            for name in names:
                path = Path(current) / name
                try:
                    if path.is_symlink() or not path.is_file():
                        continue
                    total += path.stat().st_size
                except OSError:
                    continue
                files.append(path)
                if len(files) > MAX_FILES or total > MAX_BYTES:
                    return {'state': 'skipped', 'reason': 'Sauvegardes trop volumineuses pour une copie automatique', 'files': len(files)}
    if not files:
        return {'state': 'empty', 'files': 0}
    target_dir = Path(base).joinpath(*SNAPSHOT_FOLDER)
    target_dir.mkdir(parents=True, exist_ok=True)
    # A copy that would fill the disk is not started (robustness review, 24/12/2026): a full disk also stops the
    # library database. The archive is compressed; its uncompressed size plus a margin is the bound checked.
    try: free = shutil.disk_usage(target_dir).free
    except OSError: free = None
    if free is not None and free < total + FREE_MARGIN:
        return {'state': 'skipped', 'reason': 'Place insuffisante pour copier les sauvegardes avant la mise à jour',
                'files': len(files)}
    target = target_dir / f"{adapter}-{time.strftime('%Y%m%d-%H%M%S')}.tar.gz"
    partial = target.with_name(target.name + '.part')
    home = Path(home)
    done = 0
    try:
        with tarfile.open(partial, 'w:gz') as archive:
            for index, path in enumerate(files):
                if cancel.is_set():
                    raise InterruptedError('Copie des sauvegardes annulée')
                try:
                    name = str(path.relative_to(home)) if path.is_relative_to(home) else str(path).lstrip('/')
                    archive.add(path, arcname=name, recursive=False)
                    done += path.stat().st_size
                except OSError:
                    continue
                if index % 50 == 0:
                    progress(min(9, 1 + done * 8 / max(1, total)), 'save-snapshot', done * 100 / max(1, total),
                             f'{index + 1} / {len(files)} fichiers de sauvegarde')
        os.replace(partial, target)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise
    # Only now that the new copy is complete: a failed or cancelled copy has raised above and removes nothing.
    try:
        removed = rotate(target_dir, adapter, target.name, folders)
    except Exception as error:  # the update must not fail because an old copy could not be removed
        logging.getLogger('romdeck').warning('save copy rotation skipped for %s: %s', adapter, error)
        removed = []
    return {'state': 'saved', 'files': len(files), 'bytes': total, 'name': target.name, 'removed': removed}


def own_copies(target_dir: Path, adapter: str) -> list[tuple[str, Path]]:
    """ROMDeck's own copies for this emulator, oldest first: regular files directly in target_dir whose name is
    exactly `<adapter>-YYYYMMDD-HHMMSS.tar.gz`. Anything else (another emulator, a .part, a link, a folder, a file
    the player put there) is not one of them."""
    if not isinstance(adapter, str) or not _ADAPTER.fullmatch(adapter):
        return []
    pattern = re.compile(re.escape(adapter) + r'-(\d{8}-\d{6})\.tar\.gz')
    found = []
    try:
        entries = list(Path(target_dir).iterdir())
    except OSError:
        return []
    for entry in entries:
        match = pattern.fullmatch(entry.name)
        if not match:
            continue
        try:
            info = entry.lstat()
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode):
            found.append((match.group(1), entry))
    found.sort(key=lambda item: (item[0], item[1].name))
    return found


def rotate(target_dir: Path, adapter: str, newest: str, sources=(), keep: int = KEEP_COPIES) -> list[str]:
    """Remove this emulator's copies beyond the `keep` most recent, the copy just written (`newest`) always kept.
    Returns the removed names; each removal is logged. Nothing is removed when target_dir is a link, overlaps a
    saves folder that was copied, or when `newest` is not there (the new copy did not land)."""
    log = logging.getLogger('romdeck')
    target_dir = Path(target_dir)
    if keep < 1 or target_dir.is_symlink() or not target_dir.is_dir():
        return []
    try:
        resolved = target_dir.resolve()
        for source in sources or ():
            folder = Path(source).resolve()
            if resolved == folder or resolved.is_relative_to(folder) or folder.is_relative_to(resolved):
                log.warning('save copy rotation skipped for %s: %s overlaps a saves folder', adapter, target_dir)
                return []
    except OSError:
        return []
    copies = own_copies(target_dir, adapter)
    if newest not in {path.name for _stamp, path in copies}:
        return []
    others = [path for _stamp, path in reversed(copies) if path.name != newest]
    removed = []
    for path in others[keep - 1:]:
        try:
            path.unlink()
        except OSError as error:
            log.warning('old save copy not removed: %s (%s)', path, error)
            continue
        removed.append(path.name)
        log.info('old save copy removed (%s, %d newest kept): %s', adapter, keep, path)
    return removed
