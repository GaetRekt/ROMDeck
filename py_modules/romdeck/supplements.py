"""Updates and DLC of an installed game, matched against the installed file (GameSourceHub contract 2, 0.1.367).

Since 22/11/2026, ROMDeck must offer an update or a DLC on its own for a
game already installed, choose the right one by its title id and version number when they are known, never one of
another base game, and say so when they are not known instead of guessing. Title ids and versions come from the source
or from a Switch file name; none of them is verified by GameSourceHub (`versionVerified: false`)."""
from __future__ import annotations

import re
from pathlib import Path

# « [title][US][v0] », « [title][USA][v0] » (test console's Mario Kart 8 Deluxe), « [title][v0(… »
SWITCH_NAME = re.compile(r'\[(0100[0-9A-Fa-f]{12})\](?:\[[A-Za-z]{2,4}\])*(?:\[v(\d{1,10})\b)?')


def base_of(title_id: str) -> str:
    """The base game's title id of a Switch title id: base …000 stays, update …800 → …000, DLC (base + 0x1000 + n) → base."""
    title = str(title_id or '').upper()
    if not re.fullmatch(r'[0-9A-F]{16}', title):
        return ''
    value = int(title, 16)
    if value & 0xFFF == 0x800:
        return f'{value - 0x800:016X}'
    if value & 0xFFF == 0 and not value & 0x1000:
        return title
    return f'{(value - 0x1000) & ~0xFFF:016X}'


def installed_identity(row: dict) -> dict:
    """What the installed file says of itself: Switch title id and version number from its name, ROMDeck's version label."""
    found = SWITCH_NAME.search(Path(str(row.get('path') or '')).name)
    title = found.group(1).upper() if found else ''
    number = int(found.group(2)) if found and found.group(2) else None
    if not title:
        # No title id in the name (test machine, Sniper Elite V2): an NSP's ticket or metadata names it.
        from .switch_nsp import nsp_identity
        read = nsp_identity(row.get('path') or '')
        alone = re.search(r'\[v(\d{1,10})\b', Path(str(row.get('path') or '')).name)
        number = int(alone.group(1)) if alone else None
        title, number = read['title_id'], read['version_number'] if read['version_number'] is not None else number
    return {'title_id': title, 'base_title_id': base_of(title), 'version_number': number,
            'version': str(row.get('installed_version') or '')[:40], 'system': str(row.get('system') or '')}


def annotate(item: dict, installed: dict) -> dict:
    """`match`: same (same base game), other (another base game: never offered), unknown (not enough to tell);
    `newer`: True/False/None for an update whose version number and the installed one are both known."""
    theirs = item.get('base_title_id') or base_of(item.get('title_id') or '')
    mine = installed.get('base_title_id') or ''
    match = 'unknown' if not (theirs and mine) else 'same' if theirs == mine else 'other'
    newer = None
    if item.get('kind') == 'update' and match != 'other' and installed.get('version_number') is not None:
        if item.get('version_number') is not None:
            newer = item['version_number'] > installed['version_number']
        elif installed['version_number'] == 0:
            # `[v0]` is the base game without any update: every update of this game is newer (test machine, 23/11/2026:
            # most lines carry « 1.3.2 », not a version number).
            newer = True
    reason = ('Pour un autre jeu de base : jamais installé sur ce jeu' if match == 'other'
              else 'Rattachée à ce jeu par GameSourceHub, sans identifiant de titre : vérifier son nom avant de l’installer'
              if match == 'unknown' else '')
    return {**item, 'base_title_id': theirs, 'match': match, 'newer': newer, 'reason': reason}


def title_version(db, row: dict, base: Path, emulator: str | None = None, ryubing_games: Path | None = None) -> int | None:
    """The version Eden runs for this file's title: its own `[vN]`, or the newest update ROMDeck put in Eden's NAND from
    any file of the same title (test console, 23/11/2026: the 4.0.1 installed from the .xci's page also runs the base .nsp,
    which then announced « v0 » as host and refused a 4.0.1 guest). With `emulator`, only what that emulator runs
    (two test consoles, 01/12/2026: an update in Eden's NAND made Ryubing announce a version it does not run)."""
    own = effective_version(row, base, emulator, ryubing_games)
    base_id = installed_identity(row)['base_title_id']
    if not base_id:
        return own
    found = [own or 0]
    for other in db.query("SELECT id,path,installed_version,system FROM roms WHERE system='switch' AND present=1 AND id<>?",
                          (str(row.get('id') or ''),)):
        if installed_identity(other)['base_title_id'] == base_id:
            found.append(effective_version(other, base, emulator, ryubing_games) or 0)
    best = max(found)
    return best if best or own is not None else own


def ryubing_update_version(games: Path | None, title_id: str) -> int | None:
    """The update Ryubing applies to a title: `games/<title id>/updates.json` « selected » (its own update manager),
    read from the file name's `[vN]`. None when there is none or it cannot be read."""
    if not games or not title_id:
        return None
    import json
    for name in (title_id.lower(), title_id.upper()):
        path = Path(games) / name / 'updates.json'
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
                continue
            selected = str((json.loads(path.read_text(encoding='utf-8-sig')) or {}).get('selected') or '')
        except (OSError, ValueError, AttributeError):
            continue
        found = re.search(r'\[v(\d{1,10})\]', Path(selected).name)
        if found:
            return int(found.group(1))
    return None


def effective_version(row: dict, base: Path, emulator: str | None = None, ryubing_games: Path | None = None) -> int | None:
    """The Switch version this console runs: the installed file's, or the newest update ROMDeck installed into the
    emulator for it (supplement_install manifests: Sniper Elite V2 runs 1.0.5 from a « [v0] » file). With `emulator`,
    only the updates installed into that emulator (ROMDeck installs them into Eden's NAND), plus, for Ryubing, the one
    its own update manager selected (`ryubing_games`: its `games` folder)."""
    from .supplement_install import installed_supplements
    version = installed_identity(row)['version_number']
    for record in installed_supplements(base, str(row.get('id') or '')).values():
        found = re.search(r'\[v(\d{1,10})\b', str(record.get('file') or ''))
        if emulator and str(record.get('emulator') or 'eden') != emulator:
            continue
        if record.get('kind') == 'update' and found:
            version = max(version or 0, int(found.group(1)))
    if emulator == 'ryujinx':
        selected = ryubing_update_version(ryubing_games, installed_identity(row)['base_title_id'])
        if selected is not None:
            version = max(version or 0, selected)
    return version


EDEN_CONFIG = '.config/eden/qt-config.ini'
LOOSE_SCAN_LIMIT = 400


def eden_game_dirs(home) -> list[tuple[Path, bool]]:
    """Folders Eden lists games from (« Paths\\gamedirs\\N\\path » and « deep_scan »), NAND and SD entries left out."""
    try:
        text = (Path(home) / EDEN_CONFIG).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return []
    paths, deep = {}, {}
    for line in text.splitlines():
        found = re.match(r'Paths\\gamedirs\\(\d{1,3})\\(path|deep_scan)\s*=\s*(.*)$', line.strip())
        if found:
            (paths if found.group(2) == 'path' else deep)[found.group(1)] = found.group(3).strip()
    return [(Path(value), deep.get(index, 'false') == 'true') for index, value in sorted(paths.items())
            if value.startswith('/')]


def eden_loose_updates(home, rom_path, base_title_id: str) -> list[dict]:
    """Update files of this game lying in Eden's game folders or next to the game, which Eden applies by itself.

    test console, 23/11/2026 (Mario Kart 8 Deluxe): « …[0100152000022800][v1376256][US](nsw2u.com).nsp » in the player's game
    folder was opened by Eden with the 4.0.1 ROMDeck had put in its NAND; Eden then mixed both (ExeFS 4.0.1, RomFS 3.0.5)
    and every network race broke. ROMDeck only reports them: the player's files are never moved."""
    base = str(base_title_id or '').upper()
    if not re.fullmatch(r'0100[0-9A-F]{9}000', base):
        return []
    update_id = base[:-3] + '800'
    folders = [(folder, deep) for folder, deep in eden_game_dirs(home)]
    try:
        folders.append((Path(str(rom_path)).parent, False))
    except (TypeError, ValueError):
        pass
    found, seen, scanned = [], set(), 0
    for folder, deep in folders:
        try:
            entries = folder.rglob('*') if deep else folder.iterdir()
            for entry in entries:
                scanned += 1
                if scanned > LOOSE_SCAN_LIMIT * 10:
                    break
                if entry.suffix.lower() not in ('.nsp', '.nsz') or str(entry) in seen:
                    continue
                name = SWITCH_NAME.search(entry.name)
                title, version = (name.group(1).upper(), int(name.group(2)) if name.group(2) else None) if name else ('', None)
                if not title and len(found) < LOOSE_SCAN_LIMIT:
                    from .switch_nsp import nsp_identity
                    read = nsp_identity(entry)
                    title, version = read['title_id'], read['version_number']
                if title == update_id:
                    seen.add(str(entry))
                    found.append({'file': entry.name[:160], 'path': str(entry), 'version_number': version})
        except OSError:
            continue
    return sorted(found, key=lambda item: item['version_number'] or 0)
