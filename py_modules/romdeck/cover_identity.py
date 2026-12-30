"""Box art found from what a file is, not from what it is called (20/12/2026).

A ROM renamed « zelda.z64 » had no libretro box art: the address was built from the file name. Here the game is
identified first, then its box art chosen among the variants of the same title:

* identity: SHA-1 (or CRC32 and size) of the content, as the library scanner computes it (N64 in big-endian order), else the product code of
  the header (read by the header reader: « NZLP », « SLES-12345 », GameCube/Wii game code), else the file name when it is exactly a
  listed title without its tags;
* the No-Intro / Redump names come from the libretro-database `metadat` files, downloaded once per console when the option
  is on and kept in ROMDeck's data (refreshed after 30 days). They are CC BY-SA 4.0: they are read at run time and never
  shipped with ROMDeck;
* variant: Europe first, then USA, then the file's own region, then World (the player's « Europe d'abord, repli USA »: a
  USA cartridge shows the European box when there is one); Beta, Proto, Demo, Sample and Kiosk names are never chosen;
* address: thumbnails.libretro.com, with the libretro escaping (`&*/:`<>?\\|"` → `_`); each candidate is checked by a HEAD
  request, and the libretro-thumbnails repository (the server's source) answers when the server does not have the file.

Everything is bounded: a few games per call, a few HEAD requests per game, one list per console and month, and the answer
(found or not) is kept per file path and size.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request

from .libretro_covers import BASE, PLAYLISTS, _UNSAFE

DAT_ROOT = 'https://raw.githubusercontent.com/libretro/libretro-database/master/metadat/'
MIRROR_ROOT = 'https://raw.githubusercontent.com/libretro-thumbnails/'
# Disc consoles are listed by Redump, the others by No-Intro (PSP by both: Redump first).
REDUMP = {'psx', 'ps2', 'ps3', 'psp', 'gc', 'wii', 'saturn', 'segacd', 'dreamcast', 'naomi', 'pcenginecd', 'pcfx',
          '3do', 'cdi', 'neogeocd', 'amigacd32', 'xbox'}
# MAME-style short names are not No-Intro names: no identification there.
NO_LIST = {'arcade', 'mame', 'fbneo', 'neogeo'}
DAT_MAX_BYTES = 16 * 1024 * 1024
DAT_TTL = 30 * 86400
DAT_RETRY = 3600
NEGATIVE_TTL = 7 * 86400
CACHE_MAX = 20000
HEAD_TIMEOUT = 10
DAT_TIMEOUT = 40
CANDIDATES_CHECKED = 3
HASH_MAX_MB = 64
EXCLUDED = re.compile(r'\b(beta|proto(?:type)?|demo|sample|kiosk)\b', re.I)
REGIONS = {'Europe', 'USA', 'World', 'Japan', 'Asia', 'Australia', 'Brazil', 'Canada', 'China', 'France', 'Germany',
           'Hong Kong', 'Italy', 'Korea', 'Netherlands', 'Russia', 'Scandinavia', 'Spain', 'Sweden', 'Taiwan', 'UK',
           'Greece', 'Portugal', 'Denmark', 'Finland', 'Norway', 'Poland', 'Latin America', 'Mexico', 'Argentina'}
EUROPEAN = {'Europe', 'France', 'Germany', 'Italy', 'Spain', 'UK', 'Netherlands', 'Scandinavia', 'Sweden', 'Greece',
            'Portugal', 'Denmark', 'Finland', 'Norway', 'Poland'}
LANGUAGES = re.compile(r'^[A-Z][a-z](?:-[A-Z][a-z]+)?(?:,[A-Z][a-z](?:-[A-Z][a-z]+)?)*$')
_TAG = re.compile(r'\s*[\(\[][^\)\]]*[\)\]]')


# ---- names -----------------------------------------------------------------------------------------------------------

def base_title(name: str) -> str:
    """« Legend of Zelda, The - Ocarina of Time (Europe) (En,Fr,De) » → « Legend of Zelda, The - Ocarina of Time »."""
    return _TAG.sub('', str(name or '')).strip()


def title_key(text: str) -> str:
    """Comparable form of a title: no tags, no article « the », letters and digits only."""
    words = re.findall(r'[a-z0-9]+', base_title(text).lower())
    return ''.join(word for word in words if word != 'the')


def tags(name: str) -> list[str]:
    return [item.strip('()[] ') for item in re.findall(r'[\(\[][^\)\]]*[\)\]]', str(name or ''))]


def regions(name: str) -> set[str]:
    for tag in tags(name):
        parts = {part.strip() for part in tag.split(',')}
        if parts and parts <= REGIONS:
            return parts
    return set()


def excluded(name: str) -> bool:
    return any(EXCLUDED.search(tag) for tag in tags(name))


def _extra_tags(name: str) -> int:
    """Tags other than the region and the languages (Rev 1, GameCube, Virtual Console…)."""
    count = 0
    for tag in tags(name):
        parts = {part.strip() for part in tag.split(',')}
        if parts <= REGIONS or LANGUAGES.match(tag):
            continue
        count += 1
    return count


def ranked_variants(names: list[str], identified: str = '') -> list[str]:
    """Variants of one title in the order their box art is tried: Europe, then USA, then the file's own region (a game
    released only in Japan keeps its Japanese box), then World and the others. Within a region the identified name comes
    first, then the names with fewer extra tags (Rev 1, GameCube…). Beta, Proto, Demo, Sample and Kiosk are left out."""
    own = regions(identified) if identified else set()

    def rank(name: str):
        found = regions(name)
        if 'Europe' in found:
            group = 0
        elif found & EUROPEAN:
            group = 1
        elif 'USA' in found:
            group = 2
        elif own and found & own:
            group = 3
        elif 'World' in found:
            group = 4
        else:
            group = 5
        return (group, 0 if identified and name == identified else 1, _extra_tags(name), len(name), name)

    return sorted({name for name in names if name and not excluded(name)}, key=rank)


def thumbnail_urls(system: str, name: str) -> tuple[str, str]:
    """(thumbnails.libretro.com address, libretro-thumbnails repository address) of a box art name."""
    playlist = PLAYLISTS.get(str(system or ''), '')
    if not playlist or not name:
        return '', ''
    file = quote(name.translate(_UNSAFE)) + '.png'
    return (f'{BASE}/{quote(playlist)}/Named_Boxarts/{file}',
            f'{MIRROR_ROOT}{quote(playlist.replace(" ", "_"))}/master/Named_Boxarts/{file}')


# ---- lists (libretro-database metadat) --------------------------------------------------------------------------------

def parse_dat(text: str, game_codes: bool = False) -> dict:
    """Compact index of a clrmamepro DAT: names, SHA-1, CRC32+size, product codes and comparable titles. With
    `game_codes` (GameCube, Wii), the four-character game code inside « DL-DOL-GZLP-EUR » is indexed too."""
    names: list[str] = []
    position: dict[str, int] = {}
    sha1: dict[str, int] = {}
    crc: dict[str, int] = {}
    serial: dict[str, list[int]] = {}
    titles: dict[str, list[int]] = {}

    def add(table, key, index):
        bucket = table.setdefault(key, [])
        if index not in bucket:
            bucket.append(index)

    for block in re.finditer(r'^game \($(.*?)^\)$', text, re.M | re.S):
        body = block.group(1)
        found = re.search(r'^\s*name "((?:[^"\\]|\\.)*)"', body, re.M)
        if not found:
            continue
        name = found.group(1)
        if name not in position:
            position[name] = len(names)
            names.append(name)
            add(titles, title_key(name), position[name])
        index = position[name]
        for field in re.findall(r'serial "([^"]+)"', body):
            for code in (part.strip().upper() for part in field.split(',')):
                if code:
                    add(serial, code, index)
                if game_codes:
                    for token in code.split('-'):
                        if len(token) == 4 and token != code and re.fullmatch(r'[A-Z0-9]{4}', token):
                            add(serial, token, index)
        for rom in re.finditer(r'rom \((.*?)\)\s*$', body, re.M):
            fields = rom.group(1)
            digest = re.search(r'\bsha1 ([0-9A-Fa-f]{40})\b', fields)
            if digest:
                sha1.setdefault(digest.group(1).lower(), index)
            checksum = re.search(r'\bcrc ([0-9A-Fa-f]{8})\b', fields)
            size = re.search(r'\bsize (\d+)\b', fields)
            if checksum and size:
                crc.setdefault(f'{checksum.group(1).lower()}:{size.group(1)}', index)
    return {'names': names, 'sha1': sha1, 'crc': crc, 'serial': serial, 'titles': titles}


class CoverIdentity:
    """Identity → box art address, with its two caches (lists per console, answers per file)."""

    def __init__(self, base: Path, opener=None):
        self.base = Path(base) / 'covers'
        self._opener = opener
        self._lists: dict[str, dict] = {}
        self._list_failed: dict[str, float] = {}
        self._answers: dict[str, dict] | None = None
        self._lock = threading.Lock()
        self._busy = threading.Lock()
        self._primary_missing_until = 0.0

    # -- network
    def _open(self, request, timeout):
        if self._opener is not None:
            return self._opener(request, timeout)
        from .netconnect import opener
        return opener().open(request, timeout=timeout)

    def _exists(self, url: str) -> bool | None:
        """True / False from a HEAD request; None when the server could not answer (nothing is concluded)."""
        request = Request(url, method='HEAD', headers={'User-Agent': 'ROMDeck-covers'})
        try:
            with self._open(request, HEAD_TIMEOUT) as response:
                return 200 <= int(getattr(response, 'status', 200)) < 300
        except HTTPError as error:
            return False if error.code in (403, 404, 410) else None
        except (URLError, OSError, TimeoutError, ValueError):
            return None

    # -- lists
    def _list_path(self, system: str) -> Path:
        return self.base / 'lists' / f'{system}.json'

    def dat_index(self, system: str) -> dict | None:
        """The console's list (from memory, disk, or downloaded when absent or 30 days old); None when unavailable."""
        if system in NO_LIST or system not in PLAYLISTS:
            return None
        now = time.time()
        cached = self._lists.get(system)
        if cached and now - cached.get('fetched_at', 0) < DAT_TTL:
            return cached
        path = self._list_path(system)
        if cached is None:
            try:
                cached = json.loads(path.read_text(encoding='utf-8'))
                self._lists[system] = cached
            except (OSError, ValueError):
                cached = None
        if cached and now - cached.get('fetched_at', 0) < DAT_TTL:
            return cached
        if now - self._list_failed.get(system, -DAT_RETRY) < DAT_RETRY:
            return cached
        fresh = self._download_list(system)
        if fresh is None:
            self._list_failed[system] = now
            return cached
        fresh['fetched_at'] = now
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix('.tmp')
            temporary.write_text(json.dumps(fresh, separators=(',', ':')), encoding='utf-8')
            os.replace(temporary, path)
        except OSError:
            pass
        if len(self._lists) >= 6:
            self._lists.clear()
        self._lists[system] = fresh
        return fresh

    def _download_list(self, system: str) -> dict | None:
        folders = ('redump', 'no-intro') if system in REDUMP else ('no-intro', 'redump')
        for folder in folders:
            url = f'{DAT_ROOT}{folder}/{quote(PLAYLISTS[system])}.dat'
            request = Request(url, headers={'User-Agent': 'ROMDeck-covers'})
            try:
                with self._open(request, DAT_TIMEOUT) as response:
                    data = response.read(DAT_MAX_BYTES + 1)
            except HTTPError as error:
                if error.code == 404:
                    continue
                return None
            except (URLError, OSError, TimeoutError, ValueError):
                return None
            if len(data) > DAT_MAX_BYTES:
                return None
            index = parse_dat(data.decode('utf-8', 'replace'), system in ('gc', 'wii'))
            if index['names']:
                index['source'] = folder
                return index
        # Neither list exists for this console: remembered like a list, so it is not asked again for 30 days.
        return {'names': [], 'sha1': {}, 'crc': {}, 'serial': {}, 'titles': {}, 'source': ''}

    # -- answers per file
    def _answers_path(self) -> Path:
        return self.base / 'identity-v1.json'

    def _load_answers(self) -> dict:
        if self._answers is None:
            try:
                data = json.loads(self._answers_path().read_text(encoding='utf-8'))
                self._answers = data if isinstance(data, dict) else {}
            except (OSError, ValueError):
                self._answers = {}
        return self._answers

    def _save_answers(self):
        answers = self._load_answers()
        if len(answers) > CACHE_MAX:
            for key, _ in sorted(answers.items(), key=lambda item: item[1].get('at', 0))[:len(answers) - CACHE_MAX]:
                answers.pop(key, None)
        try:
            path = self._answers_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix('.tmp')
            temporary.write_text(json.dumps(answers, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
            os.replace(temporary, path)
        except OSError:
            pass

    @staticmethod
    def key(path: str, size) -> str:
        return f'{path}\0{int(size or 0)}'

    def known(self, path: str, size) -> dict | None:
        """The answer kept for this file (found or not), or None when it was never looked up."""
        with self._lock:
            return self._load_answers().get(self.key(path, size))

    def pending(self, path: str, size) -> bool:
        answer = self.known(path, size)
        return answer is None or (not answer.get('url') and time.time() - answer.get('at', 0) > NEGATIVE_TTL)

    # -- identification
    def identify(self, system: str, path: str, sha1: str = '', crc: str = '') -> tuple[str, str]:
        """(No-Intro / Redump name, how it was found) or ('', '')."""
        index = self.dat_index(system)
        if index is None:
            # The list could not be downloaded: nothing is concluded (and nothing remembered).
            return '', 'unavailable'
        if not index.get('names'):
            return '', ''
        names = index['names']
        file = Path(path)
        try:
            size = file.stat().st_size
        except OSError:
            size = 0
        if not sha1 and file.suffix.lower() not in ('.cue', '.m3u', '.gdi', '.chd', '.rvz', '.cso', '.zip', '.7z') \
                and 0 < size <= HASH_MAX_MB * 1024 * 1024:
            try:
                from .scanner import content_digests
                digests = content_digests(file)
                sha1, crc = digests['sha1'], digests['crc32']
            except OSError:
                pass
        if sha1 and sha1.lower() in index['sha1']:
            return names[index['sha1'][sha1.lower()]], 'sha1'
        if crc and f'{crc.lower()}:{size}' in index['crc']:
            return names[index['crc'][f'{crc.lower()}:{size}']], 'crc32'
        from .signatures import serial
        code = serial(file)
        if code and index['serial'].get(code.upper()):
            matches = [names[item] for item in index['serial'][code.upper()]]
            first = base_title(matches[0])
            same = [name for name in matches if base_title(name) == first]
            ranked = ranked_variants(same)
            return (ranked[0] if ranked else matches[0]), 'serial'
        key = title_key(file.stem)
        if key and index['titles'].get(key):
            return '', 'title:' + names[index['titles'][key][0]]
        return '', ''

    def variants(self, system: str, name: str) -> list[str]:
        index = self.dat_index(system) or {}
        listed = index.get('names') or []
        return [listed[item] for item in (index.get('titles') or {}).get(title_key(name), [])]

    def resolve(self, system: str, path: str, size, sha1: str = '', crc: str = '') -> dict:
        """Look one file up and remember the answer. {'url','name','via'}; 'url' is '' when nothing was found. An
        answer is not remembered when a server could not be reached (it is tried again later)."""
        identified, via = self.identify(system, path, sha1, crc)
        if via == 'unavailable':
            return {'url': '', 'name': '', 'via': via}
        if via.startswith('title:'):
            # Name only: no region known, every variant is ranked from Europe.
            title, identified, via = via[6:], '', 'title'
        else:
            title = identified
        candidates = ranked_variants(self.variants(system, title) or ([title] if title else []), identified)
        answer = {'url': '', 'name': '', 'via': via, 'at': time.time()}
        uncertain = False
        for name in candidates[:CANDIDATES_CHECKED]:
            primary, mirror = thumbnail_urls(system, name)
            if not primary:
                break
            if time.time() >= self._primary_missing_until:
                found = self._exists(primary)
                if found:
                    answer.update(url=primary, name=name)
                    break
                uncertain = uncertain or found is None
            found = self._exists(mirror)
            if found:
                if time.time() >= self._primary_missing_until:
                    # The server lacks a file its source has: skip it for a while instead of asking twice per game.
                    self._primary_missing_until = time.time() + 6 * 3600
                answer.update(url=mirror, name=name)
                break
            uncertain = uncertain or found is None
        if answer['url'] or not uncertain:
            with self._lock:
                self._load_answers()[self.key(path, size)] = answer
                self._save_answers()
        return answer

    def resolve_many(self, rows, limit: int = 3, budget: float = 45.0) -> list[dict]:
        """Resolve up to `limit` pending rows (dicts with id, system, path, size, sha256) within `budget` seconds. Only
        one walk at a time: a second call while one runs returns at once."""
        if not self._busy.acquire(blocking=False):
            return []
        found = []
        try:
            started, done = time.monotonic(), 0
            for row in rows:
                if done >= limit or time.monotonic() - started > budget:
                    break
                system, path = str(row.get('system') or ''), str(row.get('path') or '')
                if system in NO_LIST or system not in PLAYLISTS or not path or not self.pending(path, row.get('size')):
                    continue
                done += 1
                answer = self.resolve(system, path, row.get('size'))
                if answer.get('url'):
                    found.append({**row, 'cover_url': answer['url'], 'cover_name': answer['name']})
        finally:
            self._busy.release()
        return found
