"""Where installed standalone emulators keep their saves (read-only report).

17/11/2026: « pouvoir configurer où s'enregistrent les saves ». RetroArch is
configurable from ROMDeck (alpha.195); the standalone emulators keep their saves in their
own folders. This lists the folders that exist, so the player knows where they are."""
from __future__ import annotations

import os
import time
from pathlib import Path

# (emulator, label, relative folders under the home): Flatpak first, then native/AppImage.
EMULATOR_SAVE_FOLDERS = (
  ('duckstation','DuckStation (PS1)',('.var/app/org.duckstation.DuckStation/config/duckstation/memcards',
                                      '.local/share/duckstation/memcards')),
  ('pcsx2','PCSX2 (PS2)',('.var/app/net.pcsx2.PCSX2/config/PCSX2/memcards','.config/PCSX2/memcards')),
  ('dolphin-emu','Dolphin (GameCube, Wii)',('.var/app/org.DolphinEmu.dolphin-emu/data/dolphin-emu/GC',
                                             '.var/app/org.DolphinEmu.dolphin-emu/data/dolphin-emu/Wii/title',
                                             '.local/share/dolphin-emu/GC','.local/share/dolphin-emu/Wii/title')),
  ('ppsspp','PPSSPP (PSP)',('.var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SAVEDATA','.config/ppsspp/PSP/SAVEDATA')),
  ('rpcs3','RPCS3 (PS3)',('.var/app/net.rpcs3.RPCS3/config/rpcs3/dev_hdd0/home/00000001/savedata',
                          '.config/rpcs3/dev_hdd0/home/00000001/savedata')),
  ('ryujinx','Ryujinx (Switch)',('.var/app/io.github.ryubing.Ryujinx/config/Ryujinx/bis/user/save',
                                 '.config/Ryujinx/bis/user/save')),
  ('cemu','Cemu (Wii U)',('.var/app/info.cemu.Cemu/data/Cemu/mlc01/usr/save','.local/share/Cemu/mlc01/usr/save')),
  ('azahar','Azahar (3DS)',('.var/app/org.azahar_emu.Azahar/data/azahar-emu/sdmc/Nintendo 3DS',
                            '.local/share/azahar-emu/sdmc/Nintendo 3DS')),
  ('flycast','Flycast (Dreamcast)',('.var/app/org.flycast.Flycast/data/flycast','.local/share/flycast')),
  ('xemu','xemu (Xbox, disque dur virtuel)',('.var/app/app.xemu.xemu/data/xemu/xemu',)),
  ('mame','MAME (nvram)',('.var/app/org.mamedev.MAME/.mame/nvram','.mame/nvram')),
)
MAX_FILES = 20000


def _measure(folder: Path) -> tuple[int,int]:
    files=0;size=0
    for current,directories,names in os.walk(folder,followlinks=False):
        for name in names:
            path=Path(current)/name
            try:
                if path.is_symlink(): continue
                size+=path.lstat().st_size;files+=1
            except OSError:
                continue
            if files>=MAX_FILES: return files,size
    return files,size


def emulator_save_folders(home: Path) -> list[dict]:
    result=[]
    for emulator,label,relatives in EMULATOR_SAVE_FOLDERS:
        folders=[]
        for relative in relatives:
            folder=Path(home)/relative
            if folder.is_symlink() or not folder.is_dir(): continue
            files,size=_measure(folder)
            folders.append({'path':str(folder),'files':files,'bytes':size})
        if folders: result.append({'emulator':emulator,'label':label,'folders':folders})
    return result


# ---- 21/12/2026: each game's own save files, for the standalone emulators ----
# Before this, Ludusavi received the emulator's whole save folder for each of its games: two PCSX2 games each carried
# the other's memory cards. The launcher now takes a bounded snapshot of the watched save folders before it hands over to
# a standalone emulator and another one once the emulator's output has ended; the files created or changed in between
# belong to that game. The request asked for « the same thresholds as C4 »; C4 is a section of a study that
# was never sent here, so these are ROMDeck's own, conservative and bounded. Beyond any of them nothing is declared for
# the game, and the game page says so.
SAVE_WATCH_FILE = 'save-watch.json'
SAVE_RECORDS = 'launch-saves'
SNAPSHOT_MAX_FILES = 4000          # files walked in all watched folders; beyond, the snapshot is incomplete
SNAPSHOT_SECONDS = 2.0             # time spent walking them, before and after the game
SAVE_SETTLE_SECONDS = 1.0          # after the emulator's output ends, its last write reaches the disk
RECORD_MAX_FILES = 512             # changed files a launch record may list (all emulators' folders)
EXACT_MAX_FILES = 64               # changed files one launch may give its game
EXACT_MAX_BYTES = 256 * 1024 * 1024  # their total size (a virtual hard disk or a NAND image is beyond it)
EXACT_MAX_PER_GAME = 256           # files remembered for one game over all its launches
WATCH_MAX_FOLDERS = 32
RECORDS_MAX = 200


def save_snapshot(folders, max_files=SNAPSHOT_MAX_FILES, seconds=SNAPSHOT_SECONDS, clock=time.monotonic):
    """Every regular file under the watched folders, absolute path → [size, mtime_ns]. Bounded in files and time: past
    either bound the snapshot is ``complete: False`` and empty. Copied as is into the launcher (``ensure_launcher``)."""
    import stat
    files = {}
    deadline = clock() + seconds
    for folder in folders:
        for current, directories, names in os.walk(folder, followlinks=False):
            directories.sort()
            for name in names:
                path = os.path.join(current, name)
                try:
                    info = os.lstat(path)
                except OSError:
                    continue
                if not stat.S_ISREG(info.st_mode):
                    continue
                files[path] = [info.st_size, info.st_mtime_ns]
                if len(files) > max_files:
                    return {'files': {}, 'complete': False}
            if clock() > deadline:
                return {'files': {}, 'complete': False}
    return {'files': files, 'complete': True}


def save_changes(before, after, max_files=RECORD_MAX_FILES):
    """Files created or changed between two snapshots, as [path, size]. ``state``: 'none', 'ok', 'over' (more than
    max_files) or 'incomplete' (a snapshot was). Copied as is into the launcher."""
    if not before.get('complete') or not after.get('complete'):
        return {'state': 'incomplete', 'files': []}
    old = before.get('files') or {}
    changed = [[path, value[0]] for path, value in sorted((after.get('files') or {}).items()) if old.get(path) != value]
    if not changed:
        return {'state': 'none', 'files': []}
    if len(changed) > max_files:
        return {'state': 'over', 'files': [], 'count': len(changed)}
    return {'state': 'ok', 'files': changed}


def watch_folders(home: Path, configurable=()) -> list[dict]:
    """The save folders the launcher watches, with their emulator: the known folders that exist, and the folders set in
    the emulators ROMDeck can configure (``emulator_saves.status``)."""
    result, seen = [], set()
    entries = [(emulator, str(Path(home) / relative)) for emulator, _label, relatives in EMULATOR_SAVE_FOLDERS
               for relative in relatives]
    entries += [(str(item.get('emulator') or ''), str(folder)) for item in configurable or ()
                for folder in (item.get('folders') or [])]
    for adapter, folder in entries:
        path = Path(folder)
        if not adapter or not path.is_absolute() or folder in seen:
            continue
        try:
            if path.is_symlink() or not path.is_dir():
                continue
        except OSError:
            continue
        seen.add(folder)
        result.append({'adapter': adapter, 'path': folder})
        if len(result) >= WATCH_MAX_FOLDERS:
            break
    return result


def write_watch(base: Path, folders: list[dict]) -> None:
    """``save-watch.json``, read by the launcher. Written only when it changes."""
    import json
    target = Path(base) / SAVE_WATCH_FILE
    text = json.dumps({'schema': 'romdeck.save-watch.v1', 'folders': folders[:WATCH_MAX_FOLDERS]}, ensure_ascii=False)
    try:
        if target.is_file() and target.read_text(encoding='utf-8') == text:
            return
    except OSError:
        pass
    staging = target.with_name(f'.{target.name}.{os.getpid()}.tmp')
    try:
        staging.write_text(text, encoding='utf-8')
        os.replace(staging, target)
    finally:
        staging.unlink(missing_ok=True)


def read_records(base: Path) -> list[dict]:
    """The launcher's records (``launch-saves/<rom_id>.<time_ns>.json``), oldest first; each is removed once read."""
    import json
    import re
    folder = Path(base) / SAVE_RECORDS
    try:
        names = sorted(os.listdir(folder)) if folder.is_dir() and not folder.is_symlink() else []
    except OSError:
        return []
    records = []
    for name in names[:RECORDS_MAX]:
        path = folder / name
        match = re.fullmatch(r'([0-9a-f]{32})\.(\d{10,20})\.json', name)
        if match and not path.is_symlink():
            try:
                data = json.loads(path.read_text(encoding='utf-8')) if path.stat().st_size <= 1024 * 1024 else None
            except (OSError, ValueError):
                data = None
            if isinstance(data, dict) and data.get('state') in ('ok', 'over', 'incomplete'):
                files = [[str(item[0]), int(item[1])] for item in (data.get('files') or [])[:RECORD_MAX_FILES]
                         if isinstance(item, list) and len(item) == 2 and isinstance(item[0], str)
                         and isinstance(item[1], int) and not isinstance(item[1], bool)]
                records.append({'rom_id': match.group(1), 'at': int(match.group(2)) / 1e9,
                                'state': data['state'], 'files': files})
        try:
            path.unlink()
        except OSError:
            pass
    return records


def owned_by(path: str, folders: list[str]) -> bool:
    """True when the file lies inside one of the folders (no ``..``, no prefix trick)."""
    try:
        target = Path(os.path.normpath(path))
    except (TypeError, ValueError):
        return False
    return target.is_absolute() and any(target != Path(folder) and Path(folder) in target.parents for folder in folders)


def attribute(record: dict, folders: list[str]) -> dict:
    """What one launch gives its game, from the folders of that game's emulator: 'ok' with the files, 'none', or 'over'
    (a bound was passed: the snapshot, the count or the size)."""
    if record.get('state') in ('over', 'incomplete'):
        return {'state': 'over', 'files': []}
    files = [item for item in record.get('files') or [] if owned_by(item[0], folders)]
    if not files:
        return {'state': 'none', 'files': []}
    if len(files) > EXACT_MAX_FILES or sum(size for _path, size in files) > EXACT_MAX_BYTES:
        return {'state': 'over', 'files': []}
    return {'state': 'ok', 'files': files}
