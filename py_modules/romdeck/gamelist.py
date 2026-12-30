"""Read EmulationStation `gamelist.xml` files (ES-DE, RetroDECK, EmuDeck, legacy ES) — audit F-07.

A player who already scraped a library with ES-DE has titles, descriptions, dates and
covers for every game. ROMDeck reads them, never writes them, and attaches what matches a
library file by its name. Media are found the ES-DE way (`<media>/<system>/covers/<stem>.png`)
or, for legacy gamelists, from the `<image>`/`<thumbnail>` path of the entry.
"""
from __future__ import annotations

import os
import re
import stat
from pathlib import Path

MAX_GAMELIST_BYTES = 16 * 1024 * 1024
MAX_ENTRIES = 50_000
MAX_COVER_BYTES = 4 * 1024 * 1024
FIELDS = ('name', 'desc', 'rating', 'releasedate', 'developer', 'publisher', 'genre', 'players')
TEXT_LIMITS = {'name': 200, 'desc': 4000, 'developer': 120, 'publisher': 120, 'genre': 120, 'players': 16}
COVER_FOLDERS = ('covers', 'miximages', 'screenshots', 'titlescreens')
IMAGE_SUFFIXES = ('.png', '.jpg', '.jpeg', '.webp')
# ES-DE names that differ from the console folders ROMDeck and EmuDeck use.
SYSTEM_ALIASES = {'megadrive': 'genesis', 'pcenginecd': 'pcenginecd', 'tg16': 'pcengine', 'tg-cd': 'pcenginecd',
                  'sfc': 'snes', 'famicom': 'nes', 'mastersystem': 'mastersystem', 'sega32x': 'sega32x',
                  'megacd': 'segacd', 'n3ds': '3ds', 'ps1': 'psx', 'gc': 'gc', 'gamecube': 'gc'}


def _setting(path: Path, name: str) -> str:
    """One `<string name="…" value="…"/>` of ES-DE's es_settings.xml (small, flat file)."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024: return ''
        text = path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return ''
    match = re.search(r'<string\s+name="%s"\s+value="([^"]*)"' % re.escape(name), text)
    return match.group(1) if match else ''


def frontends(home: Path, rom_roots) -> list[dict]:
    """Where gamelists may live: each frontend's gamelists folder and its media folder."""
    home = Path(home)
    found = []
    for label, base in (('ES-DE', home / 'ES-DE'), ('RetroDECK', home / 'retrodeck' / 'ES-DE'),
                        ('EmulationStation', home / '.emulationstation')):
        gamelists = base / 'gamelists'
        if not gamelists.is_dir() or gamelists.is_symlink(): continue
        media = _setting(base / 'settings' / 'es_settings.xml', 'MediaDirectory') or _setting(base / 'es_settings.xml', 'MediaDirectory')
        media_dir = Path(os.path.expanduser(media)) if media else base / 'downloaded_media'
        if label == 'RetroDECK' and not media: media_dir = home / 'retrodeck' / 'downloaded_media'
        found.append({'label': label, 'gamelists': gamelists, 'media': media_dir, 'rom_relative': False})
    for root in rom_roots or []:
        root = Path(root).expanduser()
        if root.is_dir() and not root.is_symlink():
            found.append({'label': 'Dossier de ROMs', 'gamelists': root, 'media': None, 'rom_relative': True})
    return found


def gamelist_files(home: Path, rom_roots, limit: int = 300) -> list[dict]:
    files = []
    for frontend in frontends(home, rom_roots):
        try: systems = sorted(entry for entry in frontend['gamelists'].iterdir() if entry.is_dir() and not entry.is_symlink())
        except OSError: continue
        for folder in systems[:200]:
            path = folder / 'gamelist.xml'
            try:
                info = path.lstat()
            except OSError:
                continue
            if stat.S_ISREG(info.st_mode) and info.st_size <= MAX_GAMELIST_BYTES:
                files.append({**frontend, 'system': folder.name, 'path': path, 'bytes': info.st_size})
            if len(files) >= limit: return files
    return files


# Decky's bundled Python has no xml package (test machine, 20/11/2026: « No module named
# 'xml.etree' »). A gamelist is flat — <game> blocks of simple text children — so it is read
# with bounded expressions; entities other than the five predefined ones and numeric
# references are left as written, and a DTD is refused outright.
_ENTITY = re.compile(r'&(#x[0-9a-fA-F]{1,6}|#[0-9]{1,7}|amp|lt|gt|quot|apos);')
_NAMED = {'amp': '&', 'lt': '<', 'gt': '>', 'quot': '"', 'apos': "'"}


def _unescape(value: str) -> str:
    def one(match):
        token = match.group(1)
        if token in _NAMED: return _NAMED[token]
        try:
            code = int(token[2:], 16) if token[1:2] in ('x', 'X') else int(token[1:])
            return chr(code) if 0 < code < 0x110000 and not 0xD800 <= code <= 0xDFFF else ''
        except ValueError:
            return ''
    return _ENTITY.sub(one, value)


_SEPARATORS = ('>', ' ', '\t', '\n', '\r', '/')


def _element(text: str, name: str, start: int = 0) -> tuple[int, int, int] | None:
    """(content start, content end, after close) of the next <name …>…</name>, by plain
    searches: linear in the text, whatever unclosed or repeated tags it holds."""
    opening = '<' + name
    position = text.find(opening, start)
    while position >= 0 and text[position + len(opening):position + len(opening) + 1] not in _SEPARATORS:
        position = text.find(opening, position + 1)
    if position < 0: return None
    head_end = text.find('>', position)
    if head_end < 0: return None
    if text[head_end - 1] == '/': return (head_end + 1, head_end + 1, head_end + 1)
    close = text.find('</' + name + '>', head_end)
    if close < 0: return None
    return (head_end + 1, close, close + len(name) + 3)


def _strip_comments(text: str) -> str:
    parts, position = [], 0
    while True:
        start = text.find('<!--', position)
        if start < 0:
            parts.append(text[position:]); break
        parts.append(text[position:start])
        end = text.find('-->', start + 4)
        if end < 0: break
        position = end + 3
    return ''.join(parts)


def _text(block: str, name: str) -> str:
    found = _element(block, name)
    if not found: return ''
    value = block[found[0]:found[1]]
    if value.startswith('<![CDATA[') and value.endswith(']]>'): value = value[9:-3]
    elif '<' in value: return ''
    return _unescape(value).strip()[:TEXT_LIMITS.get(name, 400)]


def parse(path: Path) -> list[dict]:
    """Entries of one gamelist.xml. A file declaring a DTD or entities is refused."""
    with open(path, 'rb') as stream:
        data = stream.read(MAX_GAMELIST_BYTES + 1)
    if len(data) > MAX_GAMELIST_BYTES: raise ValueError('gamelist.xml trop volumineux')
    lowered = data.lower()
    if b'<!doctype' in lowered or b'<!entity' in lowered: raise ValueError('gamelist.xml avec DTD refusé')
    text = data.decode('utf-8', errors='replace')
    if '<gamelist' not in text[:4096].lower(): raise ValueError('Fichier qui n’est pas une gamelist')
    text = _strip_comments(text)
    entries, position = [], 0
    while len(entries) < MAX_ENTRIES:
        found = _element(text, 'game', position)
        if not found: break
        game, position = text[found[0]:found[1]], found[2]
        relative = _text(game, 'path')
        if not relative: continue
        entry = {'path': relative, **{field: _text(game, field) for field in FIELDS}}
        entry['image'] = _text(game, 'image') or _text(game, 'thumbnail')
        try:
            rating = float(entry['rating']) if entry['rating'] else None
            entry['rating'] = rating if rating is not None and 0 <= rating <= 1 else None
        except ValueError:
            entry['rating'] = None
        date = entry['releasedate']
        entry['releasedate'] = f'{date[:4]}-{date[4:6]}-{date[6:8]}' if re.fullmatch(r'\d{8}T\d{6}', date) else ''
        entries.append(entry)
    return entries


def _regular_image(path: Path) -> Path | None:
    try:
        info = path.lstat()
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_COVER_BYTES: return None
    if path.suffix.lower() not in IMAGE_SUFFIXES: return None
    return path


def cover_for(source: dict, entry: dict) -> str:
    """The entry's cover: legacy `<image>` next to the ROMs, else ES-DE's media folders."""
    stem = Path(entry['path'].replace('\\', '/')).stem
    if entry.get('image') and source.get('rom_relative'):
        relative = Path(entry['image'].replace('\\', '/'))
        if not relative.is_absolute() and '..' not in relative.parts:
            found = _regular_image(source['path'].parent / relative)
            if found: return str(found)
    media = source.get('media')
    if media:
        for folder in COVER_FOLDERS:
            for suffix in IMAGE_SUFFIXES:
                found = _regular_image(Path(media) / source['system'] / folder / f'{stem}{suffix}')
                if found: return str(found)
    return ''


def system_key(name: str) -> str:
    name = name.lower()
    return SYSTEM_ALIASES.get(name, name)


def match(rows: list[dict], sources: list[tuple[dict, list[dict]]], folder_of) -> list[tuple[dict, dict, dict]]:
    """(row, entry, source) for library files named by a gamelist entry.

    A file name is matched in the same console first; a name found in several consoles
    without a console match is left out rather than guessed."""
    by_name: dict[str, list[dict]] = {}
    for row in rows:
        by_name.setdefault(Path(str(row['path'])).name.lower(), []).append(row)
    pairs = []
    taken = set()
    for source, entries in sources:
        console = system_key(source['system'])
        for entry in entries:
            name = Path(entry['path'].replace('\\', '/')).name.lower()
            candidates = [row for row in by_name.get(name, []) if row['id'] not in taken]
            same = [row for row in candidates if system_key(folder_of(row['system'])) == console or system_key(row['system']) == console]
            chosen = same if same else candidates
            if len(chosen) != 1: continue
            taken.add(chosen[0]['id'])
            pairs.append((chosen[0], entry, source))
    return pairs
