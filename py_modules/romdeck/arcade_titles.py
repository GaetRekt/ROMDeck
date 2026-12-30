"""Arcade set names as game titles (30/12/2026, field report: « supertnk » shown instead of « Super Tank »).

An arcade game is a ZIP named after its MAME / FinalBurn Neo set. ``data/arcade_titles.json.gz`` (set name → the
listing's description, built by scripts/arcade_titles.py from MAME's and FinalBurn Neo's listings) gives its title. The
table only replaces a raw set name: a catalogue title, an imported gamelist title or any name that is not a bare set
name stays as it is. Read once, on first use (230 KB compressed, about 20 000 sets).
"""
from __future__ import annotations

import gzip
import json
import re
import threading
from pathlib import Path

DATA = Path(__file__).resolve().parent/'data'/'arcade_titles.json.gz'
# Consoles whose games are named after their arcade set (EmuDeck's cps*/fba folders are FinalBurn Neo's).
ARCADE_SYSTEMS = frozenset({'arcade', 'mame', 'fbneo', 'neogeo', 'naomi', 'atomiswave', 'model2', 'model3'})
ARCHIVE_SUFFIXES = ('.zip', '.7z')
SET_NAME = re.compile(r'^[a-z0-9_]{1,24}$')

_lock = threading.Lock()
_table: dict[str, str] | None = None


def _load(path: Path = DATA) -> dict[str, str]:
    try:
        with gzip.open(path, 'rb') as stream:
            titles = json.loads(stream.read().decode('utf-8')).get('titles')
    except (OSError, ValueError, EOFError, AttributeError):
        return {}
    return {str(key): str(value) for key, value in titles.items()} if isinstance(titles, dict) else {}


def table() -> dict[str, str]:
    """The table, read on first use and kept; an unreadable file gives an empty table (names stay as they are)."""
    global _table
    if _table is None:
        with _lock:
            if _table is None: _table = _load()
    return _table


def set_name(name) -> str:
    """« SuperTnk.zip » → « supertnk »; '' when the name cannot be a set name (spaces, brackets, too long)."""
    text = str(name or '').strip()
    base = text.rsplit('/', 1)[-1]
    lowered = base.lower()
    for suffix in ARCHIVE_SUFFIXES:
        if lowered.endswith(suffix):
            lowered = lowered[:-len(suffix)]
            break
    return lowered if SET_NAME.match(lowered) else ''


def arcade_title(name) -> str:
    """The game's title for a set name (with or without .zip/.7z, any case), '' when unknown."""
    key = set_name(name)
    return table().get(key, '') if key else ''


def title_for(system, name, fallback: str = '') -> str:
    """Title of an arcade console's game named ``name``; ``fallback`` (or ``name``) for other consoles and unknown sets."""
    if str(system or '') in ARCADE_SYSTEMS:
        found = arcade_title(name)
        if found: return found
    return fallback if fallback else str(name or '')


def is_raw_set_title(system, title) -> bool:
    """True when ``title`` is still a bare set name the table knows (a row scanned before the table existed)."""
    return str(system or '') in ARCADE_SYSTEMS and bool(arcade_title(title))


def refresh_library(db) -> int:
    """Rows of arcade consoles still titled with their set name take the table's title. Cheap: only arcade rows are
    read, and the table is loaded only when one of them looks like a set name. Returns the rows changed."""
    marks = ','.join('?'*len(ARCADE_SYSTEMS))
    rows = db.query(f'SELECT id,system,title FROM roms WHERE system IN ({marks})', tuple(sorted(ARCADE_SYSTEMS)))
    # Only a title that is exactly a set name (no extension, no space): « Super Tank » or « supertnk (hack) » stay.
    candidates = [row for row in rows if (key := set_name(row.get('title'))) and key == str(row.get('title') or '').lower()]
    if not candidates: return 0
    changes = [(found, row['id'], row['title']) for row in candidates if (found := arcade_title(row['title']))]
    if not changes: return 0
    with db.transaction() as conn:
        return sum(conn.execute('UPDATE roms SET title=? WHERE id=? AND title=?', change).rowcount for change in changes)
