"""21/12/2026: native PC ports for a game the player owns, from a local catalogue (native_ports.json).

A port is matched by console and by the identifier the game file carries in its header: the N64 cartridge code (« ZL »,
region letter, revision), the GameCube / Wii game code with its maker (« RWLE01 »), the PlayStation serial (« SCUS-97124 »),
or, for a console whose files carry none, a digest of the file. When the port's repository lists the accepted dumps, the
file's digest (N64: big-endian order) tells « compatible » from « another version ».

ROMDeck installs nothing: each entry gives what the console's store needs to install the port later (project, licence,
accepted versions and digests, expected file name), and the ROM is placed by rom_handoff. No network access, no image.
Consoles whose ports need personal keys or licences are never listed (Switch, Switch 2, Wii U, PS3, PS4, PS5, Xbox 360).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .rom_handoff import file_digests
from .signatures import GC_MAGIC, WII_MAGIC, serial as header_serial

CATALOGUE = Path(__file__).with_name('native_ports.json')
EXCLUDED_SYSTEMS = frozenset({'switch', 'switch2', 'wiiu', 'ps3', 'ps4', 'ps5', 'xbox360'})
# Words that mark an entry needing a personal key, a licence file or an executable of another console: never listed.
EXCLUDED_WORDS = ('prod.keys', 'title.keys', 'keys.txt', 'exefs', 'romfs', '.rap', '.pkg', '.xex', 'otp.bin', 'seeprom')
SYSTEMS = frozenset({'n64', 'snes', 'nes', 'gb', 'gbc', 'gba', 'genesis', 'psx', 'ps2', 'gc', 'wii', 'dreamcast', 'saturn'})
HASH_MAX_BYTES = 128 * 1024 * 1024        # cartridges only; disc images are matched by serial
_ID = re.compile(r'[A-Z0-9]{2}')
_GAME_CODE = re.compile(r'[A-Z0-9]{6}')
_SERIAL = re.compile(r'[A-Z]{4}-\d{5}')
_BRACKET_CODE = re.compile(r'[\[(]([A-Z0-9]{6})[\])]')
_REGION_NAMES = {'E': 'USA', 'P': 'Europe', 'J': 'Japan', 'D': 'Germany', 'F': 'France', 'S': 'Spain', 'I': 'Italy',
                 'U': 'Australia', 'X': 'Europe', 'Y': 'Europe'}
_N64_SWAP = {b'\x37\x80\x40\x12': 'v64', b'\x40\x12\x37\x80': 'n64'}

_catalogue: list[dict] | None = None


def _clean_entry(raw: dict) -> dict | None:
    """One catalogue entry, or None when it is malformed or excluded."""
    if not isinstance(raw, dict):
        return None
    system = str(raw.get('system') or '').lower()
    text = json.dumps(raw).lower()
    if system in EXCLUDED_SYSTEMS or system not in SYSTEMS or any(word in text for word in EXCLUDED_WORDS):
        return None
    if 'nintendo.com' in text or any(key in raw for key in ('cover', 'cover_url', 'logo', 'image')):
        return None
    url = str(raw.get('project_url') or '')
    if not url.startswith('https://') or not raw.get('id') or not raw.get('name') or not raw.get('game'):
        return None
    match = raw.get('match') or {}
    hashes = {kind: [item for item in (raw.get('hashes') or {}).get(kind, [])
                     if isinstance(item, dict) and re.fullmatch(r'[0-9a-f]+', str(item.get('value', '')))]
              for kind in ('sha1', 'md5', 'sha256') if (raw.get('hashes') or {}).get(kind)}
    ids = [value for value in match.get('n64_ids', []) if _ID.fullmatch(str(value))]
    serials = [value for value in match.get('serials', []) if _GAME_CODE.fullmatch(value) or _SERIAL.fullmatch(value)]
    if not ids and not serials and not hashes:
        return None                         # nothing to recognise the game by
    rom = raw.get('rom') or {}
    return {'id': str(raw['id']), 'name': str(raw['name']), 'game': str(raw['game']), 'system': system,
            'n64_ids': ids, 'regions': [str(r) for r in match.get('regions', [])], 'serials': serials, 'hashes': hashes,
            'expected_name': str(rom.get('expected_name') or ''), 'folder': str(rom.get('folder') or ''),
            'picked_by_port': bool(rom.get('picked_by_port')), 'format': str(rom.get('format') or 'any'),
            'project_url': url, 'licence': str(raw.get('licence') or ''), 'licence_assets': str(raw.get('licence_assets') or ''),
            'linux': str(raw.get('linux') or 'release'), 'recommended': bool(raw.get('recommended'))}


def catalogue(path: Path | None = None) -> list[dict]:
    global _catalogue
    if path is not None:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        return [entry for entry in map(_clean_entry, data.get('ports', [])) if entry]
    if _catalogue is None:
        try:
            data = json.loads(CATALOGUE.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            data = {}
        _catalogue = [entry for entry in map(_clean_entry, data.get('ports', [])) if entry]
    return _catalogue


def _n64_header(path: Path) -> bytes:
    with open(path, 'rb') as stream:
        head = stream.read(64)
    order = _N64_SWAP.get(head[:4])
    if order == 'v64':
        swapped = bytearray(head); swapped[0::2] = head[1::2]; swapped[1::2] = head[0::2]; head = bytes(swapped)
    elif order == 'n64':
        words = bytearray(head)
        words[0::4] = head[3::4]; words[1::4] = head[2::4]; words[2::4] = head[1::4]; words[3::4] = head[0::4]
        head = bytes(words)
    return head if head[:4] == b'\x80\x37\x12\x40' else b''


def _disc_game_code(path: Path) -> str:
    """The six-character GameCube / Wii game code with its maker (« RWLE01 »): plain image, WBFS, CISO, WIA / RVZ."""
    offsets = (0, 0x200, 0x8000, 0x58)     # ISO/GCM, WBFS, CISO, WIA/RVZ (disc header copy)
    try:
        with open(path, 'rb') as stream:
            for offset in offsets:
                stream.seek(offset)
                head = stream.read(0x20)
                if len(head) == 0x20 and (head[0x18:0x1C] == WII_MAGIC or head[0x1C:0x20] == GC_MAGIC):
                    code = head[:6].decode('ascii', 'replace')
                    if _GAME_CODE.fullmatch(code):
                        return code
    except OSError:
        return ''
    match = _BRACKET_CODE.search(path.name)
    return match.group(1) if match else ''


def identity(path: str | Path, system: str) -> dict:
    """What the file says about itself: N64 cartridge code, region and revision; disc game code or serial."""
    path = Path(path)
    value = {'system': system, 'serial': '', 'n64_id': '', 'region': '', 'revision': None}
    try:
        if system == 'n64':
            head = _n64_header(path)
            code = head[0x3B:0x3F].decode('ascii', 'replace') if head else ''
            if re.fullmatch(r'[A-Z0-9]{4}', code):
                value.update(serial=code, n64_id=code[1:3], region=code[3], revision=head[0x3F])
        elif system in ('gc', 'wii'):
            code = _disc_game_code(path)
            if code:
                value.update(serial=code, region=code[3])
        elif system in ('psx', 'ps2'):
            value['serial'] = header_serial(path) or ''
    except OSError:
        pass
    return value


def _digests(path: Path) -> dict:
    try:
        if path.is_file() and path.stat().st_size <= HASH_MAX_BYTES:
            return file_digests(path)
    except OSError:
        pass
    return {}


def _status(entry: dict, ident: dict, digests_of) -> tuple[str, str]:
    """('compatible' | 'probable' | 'other_version' | '', label of the matched version)."""
    hashes = entry['hashes']
    keyed = bool(entry['n64_ids'] or entry['serials'])
    if keyed:
        if entry['n64_ids']:
            if ident['n64_id'] not in entry['n64_ids']:
                return '', ''
            if entry['regions'] and ident['region'] not in entry['regions']:
                return 'other_version', ''
        elif ident['serial'] not in entry['serials']:
            return '', ''
    if not hashes:
        return ('probable' if keyed else ''), ''
    digests = digests_of()
    if not digests:
        return ('probable' if keyed else ''), ''
    for kind, items in hashes.items():
        for item in items:
            if digests.get(kind) == item['value']:
                return 'compatible', str(item.get('label') or '')
    return ('other_version' if keyed else ''), ''


def public_entry(entry: dict) -> dict:
    """What the console's store needs to install the port later (lot G9), and what the sheet shows."""
    return {'id': entry['id'], 'name': entry['name'], 'game': entry['game'], 'system': entry['system'],
            'projectUrl': entry['project_url'], 'licence': entry['licence'], 'licenceAssets': entry['licence_assets'],
            'linux': entry['linux'], 'recommended': entry['recommended'],
            'rom': {'expectedName': entry['expected_name'], 'folder': entry['folder'], 'pickedByPort': entry['picked_by_port'],
                    'format': entry['format'], 'n64Ids': entry['n64_ids'], 'regions': entry['regions'],
                    'serials': entry['serials'],
                    'versions': [item.get('label', '') for items in entry['hashes'].values() for item in items],
                    'hashes': {kind: [item['value'] for item in items] for kind, items in entry['hashes'].items()}}}


def ports_for(path: str | Path, system: str, entries: list[dict] | None = None) -> dict:
    """The ports of one game file: available (compatible or probable) first, recommended first, then other versions."""
    entries = catalogue() if entries is None else entries
    system = str(system or '').lower()
    relevant = [entry for entry in entries if entry['system'] == system]
    ident = identity(path, system) if relevant else {'system': system, 'serial': '', 'n64_id': '', 'region': '', 'revision': None}
    cache: dict = {}

    def digests_of():
        if 'value' not in cache:
            cache['value'] = _digests(Path(path))
        return cache['value']

    available, other = [], []
    for entry in relevant:
        status, version = _status(entry, ident, digests_of)
        if not status:
            continue
        item = {**public_entry(entry), 'status': status, 'matchedVersion': version}
        (available if status in ('compatible', 'probable') else other).append(item)
    rank = {'compatible': 0, 'probable': 1}
    available.sort(key=lambda item: (not item['recommended'], rank[item['status']], item['name'].casefold()))
    return {'available': bool(available), 'ports': available, 'otherVersions': other,
            'identity': {'system': system, 'serial': ident['serial'], 'region': _REGION_NAMES.get(ident['region'], ident['region']),
                         'revision': ident['revision']},
            'recommendPort': bool(available and available[0]['recommended'])}
