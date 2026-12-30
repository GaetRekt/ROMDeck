"""Game collections of EmuDeck, RetroDECK or ES-DE on the console and on plugged drives (19/12/2026).

The layouts are the ones `storage.storage_candidates` already recognises (`Emulation/roms`, `retrodeck/roms`, `ROMs`, in
the home folder and under /run/media, /media, /mnt). A layout only counts as a collection when it holds at least one
playable file: EmuDeck creates a folder per console with a `systeminfo.txt` and nothing else, and those empty trees are
left out. Tracks named by a `.cue`, `.gdi` or `.m3u` count once, with their sheet or playlist, as in the library.

Nothing is written here: a collection is read, then imported as one more folder of ROMs (never as the install folder),
and the usual scan reads it.
"""
from __future__ import annotations

import os
from pathlib import Path

from .scanner import SKIP_DIRS, _sheet_tracks
from .storage import mount_table, storage_candidates
from .systems import detect_system

MAX_FILES = 20000
MAX_DEPTH = 4
PLAYLIST_MAX = 65536


def _playlist_entries(base: Path, files: list[str]) -> set[str]:
    """Lower-case base names of the discs a `.m3u` of this folder lists."""
    names = set()
    for name in files:
        if Path(name).suffix.lower() != '.m3u':
            continue
        playlist = base / name
        try:
            if playlist.is_symlink() or playlist.stat().st_size > PLAYLIST_MAX:
                continue
            text = playlist.read_text(errors='ignore')
        except OSError:
            continue
        for line in text.splitlines()[:64]:
            line = line.strip()
            if line and not line.startswith('#'):
                names.add(Path(line.replace('\\', '/')).name.lower())
    return names


def summary(roms: str | Path, max_files: int = MAX_FILES) -> dict:
    """{'games': n, 'consoles': {system: n}, 'complete': bool} for one roms folder, read once and bounded."""
    root = Path(roms)
    consoles: dict[str, int] = {}
    seen = 0
    complete = True
    hidden: set[tuple[str, str]] = set()  # (folder, name) listed by a playlist of a parent folder
    try:
        walker = os.walk(root, followlinks=False)
        for base, dirs, files in walker:
            depth = len(Path(base).relative_to(root).parts)
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and depth < MAX_DEPTH
                       and not (Path(base) / d).is_symlink()]
            folder = Path(base)
            listed = _playlist_entries(folder, files)
            tracks = _sheet_tracks(folder, files) | listed
            # A playlist often names discs kept in a sub-folder (EmuDeck: « Game.m3u » and « .hidden/Game (Disc 1).cue »).
            for name in listed:
                hidden.add(name)
            for name in files:
                seen += 1
                if seen > max_files:
                    complete = False
                    raise StopIteration
                lower = name.lower()
                if lower in tracks or (Path(name).suffix.lower() != '.m3u' and lower in hidden):
                    continue
                path = folder / name
                if path.is_symlink():
                    continue
                system = detect_system(path, root)
                if system:
                    consoles[system] = consoles.get(system, 0) + 1
    except StopIteration:
        pass
    except OSError:
        complete = False
    return {'games': sum(consoles.values()), 'consoles': consoles, 'complete': complete}


def _resolved(value: str) -> str:
    try:
        return os.path.realpath(value)
    except (OSError, ValueError):
        return value


def find(home: str | Path, rom_roots: list[str], table=None, sys_root: str | Path = '/sys') -> list[dict]:
    """The layouts that hold games, each once (a home link to a drive is the same collection), with their counts and
    whether the folder is already one of ROMDeck's folders of ROMs."""
    mounts = mount_table() if table is None else table
    imported = {_resolved(str(root)) for root in rom_roots or []}
    result, seen = [], set()
    for candidate in storage_candidates(home, mounts, sys_root):
        real = _resolved(candidate['roms'])
        if real in seen:
            continue
        seen.add(real)
        counts = summary(candidate['roms'])
        if not counts['games']:
            continue
        result.append({**candidate, 'real': real, 'games': counts['games'], 'consoles': len(counts['consoles']),
                       'systems': sorted(counts['consoles'], key=lambda system: -counts['consoles'][system])[:8],
                       'complete': counts['complete'], 'imported': real in imported})
    return result
