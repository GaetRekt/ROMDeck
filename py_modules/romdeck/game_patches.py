"""Game patches for the PS3 and Xbox 360 emulators, per game serial.

PS3. The patch list is the one the emulator's own « Download latest patches » button fetches: the JSON answer of
``https://rpcs3.net/compatibility?patch&api=v1&v=1.2`` (``return_code``, ``sha256``, ``patch``: the text of patch.yml). The
patches are written on the emulator's wiki (Help:Game Patches), whose content is under CC BY-SA 4.0 unless otherwise noted
(footer of the wiki, read on 21/12/2026 from the archived pages of 2022 and 2024, the live wiki answering a browser
challenge). The licence allows a copy, so the list is cached in ROMDeck's data folder with that licence and the source
recorded; each patch keeps its authors. It is downloaded only when the player asks (« Chercher les correctifs »), at most
once per ``REFRESH_SECONDS``, with the current digest sent as ``&sha256=`` (the server then answers « up to date », the
same role as an ETag). The emulator reads patch definitions from ``patches/patch.yml`` and the player's choices from
``patch_config.yml`` (``hash › description › title › serial › app version › Enabled: true``, written by yaml-cpp). Enabling
inserts whole lines into patch_config.yml; disabling removes them and every parent left empty, so enabling then disabling
gives back the same bytes. When the emulator's own patch.yml lacks a patch, the cached list is written there (the file the
emulator's button writes) and the previous file is put back once no patch enabled here remains, unless the emulator
replaced it meanwhile.

Xbox 360. The emulator's patches come from github.com/xenia-canary/game-patches, which publishes no licence (no LICENSE
file, GitHub reports none, its package.json names none; checked 21/12/2026). They are therefore neither downloaded nor
cached by ROMDeck. The ``*.patch.toml`` files already in the emulator's ``patches`` folder (put there by the player) are
offered by title ID; enabling turns that patch's ``is_enabled = false`` into ``true`` in place, disabling turns it back,
the rest of the file untouched.

Texture packs: GameSourceHub has no contract for them (none in its ROMDeck contract), so none is offered."""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import threading
import time
from pathlib import Path
from urllib.request import Request

RPCS3_ENGINE = '1.2'
RPCS3_URL = 'https://rpcs3.net/compatibility?patch&api=v1&v=' + RPCS3_ENGINE
MAX_LIST = 16 * 1024 * 1024
MAX_CONFIG = 4 * 1024 * 1024
MAX_TOML = 1024 * 1024
MAX_PATCHES_SHOWN = 64
REFRESH_SECONDS = 10 * 60
HEADER_READ = 64 * 1024
SOURCES = {
    'ps3': {'kind': 'rpcs3', 'licence': 'CC BY-SA 4.0', 'cached': True,
            'origin': 'https://wiki.rpcs3.net/index.php?title=Help:Game_Patches', 'url': RPCS3_URL},
    'xbox360': {'kind': 'xenia', 'licence': '', 'cached': False,
                'origin': 'https://github.com/xenia-canary/game-patches', 'url': ''},
}
_lock = threading.Lock()


# --------------------------------------------------------------------------------------------- identity (serial)
def _sfo(path: Path) -> dict:
    """TITLE_ID and APP_VER of a PARAM.SFO (PS3 uses the same PSF layout as the PS Vita)."""
    from .vita3k import sfo_values
    try:
        if not path.is_file() or path.stat().st_size > HEADER_READ:
            return {}
        return sfo_values(path.read_bytes())
    except OSError:
        return {}


_PS3_NAME = re.compile(r'(?<![A-Z0-9])([BN][A-Z]{3})[-_ ]?(\d{5})(?![0-9])')


def _iso_find(stream, names: list[str]) -> bytes | None:
    """The bytes (64 KiB at most) of a file found by its path in an ISO 9660 image, or None."""
    def read(offset, length):
        stream.seek(offset); return stream.read(length)
    pvd = read(16 * 2048, 2048)
    if len(pvd) < 2048 or pvd[1:6] != b'CD001':
        return None
    record = pvd[156:156 + 34]
    extent, size = struct.unpack_from('<I', record, 2)[0], struct.unpack_from('<I', record, 10)[0]
    for depth, wanted in enumerate(names):
        found = None
        data = read(extent * 2048, min(size, 256 * 1024))
        index = 0
        while index < len(data):
            length = data[index]
            if length == 0:
                index = (index // 2048 + 1) * 2048
                continue
            entry = data[index:index + length]
            if len(entry) < 34:
                break
            name = entry[33:33 + entry[32]].decode('ascii', 'replace').split(';')[0].upper()
            if name == wanted:
                found = (struct.unpack_from('<I', entry, 2)[0], struct.unpack_from('<I', entry, 10)[0], bool(entry[25] & 2))
                break
            index += length
        if found is None:
            return None
        extent, size, is_dir = found
        if depth < len(names) - 1 and not is_dir:
            return None
    if size > HEADER_READ:
        return None
    return read(extent * 2048, size)


def ps3_identity(path: str | Path) -> dict:
    """{'serial': 'BLUS30443', 'app_version': '01.00'} for a PS3 game (folder, EBOOT, .iso, .pkg), else {}. Reads at
    most 64 KiB; the file name is the last resort (« … [BLUS30443] »). Never raises."""
    from .vita3k import sfo_values
    path = Path(path)
    found: dict = {}
    try:
        if path.is_dir():
            for candidate in (path / 'PS3_GAME' / 'PARAM.SFO', path / 'PARAM.SFO'):
                found = _sfo(candidate)
                if found: break
        elif path.suffix.lower() == '.pkg':
            with path.open('rb') as stream:
                head = stream.read(0x60)
            if head[:4] == b'\x7fPKG':
                content_id = head[0x30:0x54].split(b'\x00', 1)[0].decode('ascii', 'replace')
                match = re.fullmatch(r'[A-Z]{2}\d{4}-([A-Z]{4}\d{5})_\d{2}-.*', content_id)
                if match: found = {'TITLE_ID': match.group(1)}
        elif path.suffix.lower() == '.iso':
            with path.open('rb') as stream:
                data = _iso_find(stream, ['PS3_GAME', 'PARAM.SFO'])
            found = sfo_values(data) if data else {}
        else:
            # PS3_GAME/USRDIR/EBOOT.BIN (or a .self/.elf beside it): PARAM.SFO is two folders up.
            for parent in list(path.parents)[:3]:
                for candidate in (parent / 'PARAM.SFO', parent / 'PS3_GAME' / 'PARAM.SFO'):
                    found = _sfo(candidate)
                    if found: break
                if found: break
    except (OSError, ValueError, struct.error):
        found = {}
    serial = str(found.get('TITLE_ID') or '')
    if not re.fullmatch(r'[A-Z]{4}\d{5}', serial):
        match = _PS3_NAME.search(path.name.upper())
        serial = match.group(1) + match.group(2) if match else ''
        found = {}
    version = str(found.get('APP_VER') or '')
    return {'serial': serial, 'app_version': version if re.fullmatch(r'\d{2}\.\d{2}', version) else ''} if serial else {}


XGD_OFFSETS = (0, 0xFD90000, 0x2080000, 0x18300000)   # XISO, XGD2, XGD3, XGD1 game partitions
_XEX_EXECUTION_INFO = 0x00040006


def xex_title_id(header: bytes) -> str:
    """The title ID (8 hexadecimal digits) in a XEX2 header's execution info, or ''."""
    try:
        if header[:4] != b'XEX2':
            return ''
        count = struct.unpack_from('>I', header, 0x14)[0]
        for index in range(min(count, 64)):
            key, value = struct.unpack_from('>II', header, 0x18 + index * 8)
            if key == _XEX_EXECUTION_INFO:
                title = struct.unpack_from('>I', header, value + 0x0C)[0]
                return f'{title:08X}' if title else ''
    except struct.error:
        return ''
    return ''


def _xdvdfs_default_xex(stream, partition: int) -> bytes:
    def read(offset, length):
        stream.seek(offset); return stream.read(length)
    volume = read(partition + 0x10000, 0x20)
    if volume[:20] != b'MICROSOFT*XBOX*MEDIA':
        return b''
    root_sector, root_size = struct.unpack_from('<II', volume, 0x14)
    table = read(partition + root_sector * 2048, min(root_size, 256 * 1024))
    pending, seen = [0], set()
    while pending:
        offset = pending.pop()
        if offset in seen or offset + 14 > len(table):
            continue
        seen.add(offset)
        left, right, sector, size, _attributes, length = struct.unpack_from('<HHIIBB', table, offset)
        if left == 0xFFFF:
            continue
        name = table[offset + 14:offset + 14 + length].decode('ascii', 'replace').lower()
        if name == 'default.xex':
            return read(partition + sector * 2048, min(size, HEADER_READ))
        for child in (left, right):
            if child: pending.append(child * 4)
    return b''


_XBOX_NAME = re.compile(r'[\[(]([0-9A-Fa-f]{8})[\])]')


def xbox360_identity(path: str | Path) -> dict:
    """{'serial': '415407D7'} (the title ID) for an Xbox 360 game: default.xex, its folder, or a disc image. Never raises."""
    path = Path(path)
    title = ''
    try:
        if path.is_dir():
            path = path / 'default.xex'
        if path.suffix.lower() == '.xex' and path.is_file():
            with path.open('rb') as stream:
                title = xex_title_id(stream.read(HEADER_READ))
        elif path.suffix.lower() == '.iso' and path.is_file():
            with path.open('rb') as stream:
                for partition in XGD_OFFSETS:
                    header = _xdvdfs_default_xex(stream, partition)
                    title = xex_title_id(header) if header else ''
                    if title: break
    except (OSError, ValueError, struct.error):
        title = ''
    if not title:
        match = _XBOX_NAME.search(path.name)
        title = match.group(1).upper() if match else ''
    return {'serial': title, 'app_version': ''} if title else {}


# --------------------------------------------------------------------------------------------- YAML subset
_KEY = re.compile(r'''^(?P<key>"(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^\s#'"\-\[{][^#]*?|-[^\s][^#]*?)\s*:(?:\s+(?P<value>.*?))?\s*$''')


def _unquote(text: str) -> str:
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] == '"':
        try:
            return json.loads(text)
        except ValueError:
            return text[1:-1]
    if len(text) >= 2 and text[0] == text[-1] == "'":
        return text[1:-1].replace("''", "'")
    return text


def _flow_list(text: str) -> list[str]:
    text = text.strip()
    if text.startswith('[') and text.endswith(']'):
        return [_unquote(part) for part in re.findall(r'''"(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^,\s\]\[][^,\]]*''', text[1:-1])
                if part.strip()]
    return [_unquote(text)] if text else []


def _key_line(line: str):
    """(indent, key, inline value) for a « key: » line, else None (lists, comments, scalars' text)."""
    stripped = line.lstrip(' ')
    if not stripped or stripped.startswith('#'):
        return None
    match = _KEY.match(stripped.rstrip('\r\n'))
    if not match or stripped.startswith('- '):
        return None
    value = match.group('value') or ''
    if value.startswith('#'):
        value = ''
    return len(line) - len(stripped), _unquote(match.group('key')), value


_SKIPPED = frozenset({'Patch', 'Configurable Values'})


def _yaml_tree(text: str) -> list[dict]:
    """Block-style YAML as nodes {key, value, children, items, anchor}; patch bodies are not kept (they are not shown)."""
    roots: list[dict] = []
    stack: list[dict] = []
    capture = None
    for line in text.splitlines():
        stripped = line.lstrip(' ')
        indent = len(line) - len(stripped)
        if capture is not None:
            if not stripped.strip() or indent > capture['indent']:
                capture['lines'].append(stripped.strip())
                continue
            parts = capture['lines']
            capture['node']['value'] = (' '.join(part for part in parts if part) if capture['folded']
                                        else '\n'.join(parts).strip())
            capture = None
        if not stripped.strip() or stripped.startswith('#'):
            continue
        while stack and stack[-1]['indent'] >= indent:
            stack.pop()
        top = stack[-1] if stack else None
        if top is not None and top.get('skip'):
            continue
        if stripped.startswith('- ') or stripped == '-':
            if top is not None:
                top['items'].append(stripped[2:].split(' #', 1)[0].strip())
            continue
        parsed = _key_line(line)
        if parsed is None:
            # A scalar continued on the next lines (« notes: &name » then the quoted text below it).
            if top is not None and not top['children']:
                top['value'] = (top['value'] + ' ' + stripped.strip()).strip()
            continue
        _indent, key, value = parsed
        anchor = None
        match = re.match(r'&(\S+)\s*(.*)$', value)
        if match:
            anchor, value = match.group(1), match.group(2)
        node = {'key': key, 'value': value, 'children': [], 'items': [], 'anchor': anchor, 'indent': indent,
                'skip': key in _SKIPPED}
        if value[:1] in ('>', '|'):
            capture = {'node': node, 'indent': indent, 'lines': [], 'folded': value.startswith('>')}
            node['value'] = ''
        (top['children'] if top is not None else roots).append(node)
        stack.append(node)
    if capture is not None:
        parts = capture['lines']
        capture['node']['value'] = ' '.join(part for part in parts if part) if capture['folded'] else '\n'.join(parts).strip()
    return roots


def _collect_anchors(nodes: list[dict], anchors: dict) -> None:
    for node in nodes:
        if node['anchor']:
            anchors[node['anchor']] = node
        _collect_anchors(node['children'], anchors)


def _resolve(node: dict, anchors: dict, depth: int = 0) -> dict:
    value = node['value'].strip()
    if value.startswith('*') and depth < 8:
        target = anchors.get(value[1:].split()[0])
        if target is not None:
            return _resolve(target, anchors, depth + 1)
    return node


def _children(node: dict, anchors: dict, depth: int = 0) -> list[dict]:
    rows = []
    for child in _resolve(node, anchors)['children']:
        if child['key'] == '<<':
            if depth < 8: rows.extend(_children(child, anchors, depth + 1))
        else:
            rows.append(child)
    return rows


def _scalar(node: dict, anchors: dict, depth: int = 0) -> str:
    value = _resolve(node, anchors)['value'].strip()
    if value.startswith('['):
        # Notes made of several parts, some of them anchors: [ *common_notes, "this game only" ].
        parts = []
        for item in _flow_list(value):
            target = anchors.get(item[1:]) if item.startswith('*') else None
            parts.append(_scalar(target, anchors, depth + 1) if target is not None and depth < 8
                         else ('' if item.startswith('*') else item))
        return ' '.join(part.strip() for part in parts if part.strip())
    if value.startswith('*'):
        return ''
    text = _unquote(value)
    return text.strip('"') if text.startswith('"') else text


def _close(node: dict, end: int) -> None:
    node['end'] = end
    for position, child in enumerate(node['children']):
        _close(child, node['children'][position + 1]['line'] if position + 1 < len(node['children']) else end)


def parse_patch_list(text: str) -> dict:
    """The parts of a patch.yml that ROMDeck shows: {serial: {description: {'meta': …, 'games': […]}}}. Patch bodies are
    skipped; anchors (« Games: *name », « Notes: *name ») are resolved; each description keeps author, notes, version, group."""
    roots = _yaml_tree(text)
    anchors: dict = {}
    _collect_anchors(roots, anchors)
    resolve = lambda node: _resolve(node, anchors)
    children = lambda node: _children(node, anchors)
    scalar = lambda node: _scalar(node, anchors)

    index: dict = {}
    for top in roots:
        if not re.match(r'(PPU|SPU|PRX|OVL)-', top['key']):
            continue
        for described in top['children']:
            patch = {'hash': top['key'], 'description': described['key'], 'author': '', 'notes': '', 'patch_version': '',
                     'group': '', 'games': []}
            for field in described['children']:
                name = {'Author': 'author', 'Notes': 'notes', 'Patch Version': 'patch_version', 'Group': 'group'}.get(field['key'])
                if name:
                    patch[name] = scalar(field)
                elif field['key'] == 'Games':
                    for title in children(field):
                        for serial in children(title):
                            target = resolve(serial)
                            versions = _flow_list(target['value']) if target['value'].strip().startswith('[') else \
                                [_unquote(item) for item in target['items']] or _flow_list(target['value'])
                            game = {'hash': top['key'], 'title': title['key'], 'serial': serial['key'], 'versions': versions}
                            patch['games'].append(game)
            for game in patch['games']:
                index.setdefault(game['serial'], {}).setdefault(patch['description'], {'meta': patch, 'games': []})['games'].append(game)
    return index


def patches_for(index: dict, serial: str) -> list[dict]:
    """The patches listed for one serial, by description (several executables can carry the same one)."""
    rows = []
    for description, item in sorted((index.get(serial) or {}).items()):
        meta = item['meta']
        versions = sorted({version for game in item['games'] for version in game['versions']})
        rows.append({'id': 'p' + hashlib.sha256(description.encode('utf-8')).hexdigest()[:16], 'name': description,
                     'author': meta['author'][:200], 'notes': meta['notes'][:600], 'patch_version': meta['patch_version'][:20],
                     'group': meta['group'][:80], 'versions': versions, 'games': item['games']})
    return rows[:MAX_PATCHES_SHOWN]


# --------------------------------------------------------------------------------------------- patch_config.yml (exact edit)
class ConfigFormatError(ValueError):
    pass


def _config_nodes(lines: list[str]) -> list[dict]:
    """Key nodes of a block-style YAML map: indent, key, value, first line, end line (exclusive, descendants included)."""
    nodes = []
    for number, line in enumerate(lines):
        stripped = line.lstrip(' ')
        if not stripped.strip() or stripped.lstrip().startswith('#'):
            continue
        parsed = _key_line(line)
        if parsed is None:
            raise ConfigFormatError('Fichier de réglages des correctifs dans un format non pris en charge')
        indent, key, value = parsed
        nodes.append({'indent': indent, 'key': key, 'value': value, 'line': number, 'children': []})
    roots: list[dict] = []
    stack: list[dict] = []
    for node in nodes:
        while stack and stack[-1]['indent'] >= node['indent']:
            stack.pop()
        if stack:
            if stack[-1]['value']:
                raise ConfigFormatError('Fichier de réglages des correctifs dans un format non pris en charge')
            stack[-1]['children'].append(node)
        else:
            if node['indent'] != (roots[0]['indent'] if roots else node['indent']):
                raise ConfigFormatError('Fichier de réglages des correctifs dans un format non pris en charge')
            roots.append(node)
        stack.append(node)

    for position, root in enumerate(roots):
        _close(root, roots[position + 1]['line'] if position + 1 < len(roots) else len(lines))
    # Trailing blank lines or comments belong to no node.
    for root in roots:
        _trim(root, lines)
    return roots


def _trim(node: dict, lines: list[str]) -> None:
    end = node['end']
    while end > node['line'] + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith('#')):
        end -= 1
    node['end'] = end
    for child in node['children']:
        _trim(child, lines)


_PLAIN = re.compile(r'''^[A-Za-z0-9_.(][^:#\n"'\[\]{},&*!|>%@`]*$''')


def _yaml_key(key: str) -> str:
    return key if _PLAIN.fullmatch(key) and key == key.strip() and ': ' not in key and ' #' not in key \
        else json.dumps(key, ensure_ascii=False)


def _child(nodes: list[dict], key: str):
    return next((node for node in nodes if node['key'] == key), None)


def config_enabled(text: str, path: tuple) -> bool:
    try:
        nodes = _config_nodes(text.splitlines(keepends=True))
    except ConfigFormatError:
        return False
    for key in path:
        node = _child(nodes, key)
        if node is None:
            return False
        last = node
        nodes = node['children']
    if last['value']:
        return last['value'].strip().lower() == 'true'   # legacy « 01.00: true »
    flag = _child(nodes, 'Enabled')
    return bool(flag and flag['value'].strip().lower() == 'true')


def config_enable(text: str, path: tuple) -> str:
    """patch_config.yml with « Enabled: true » under hash › description › title › serial › version, inserted as whole lines."""
    lines = text.splitlines(keepends=True)
    roots = _config_nodes(lines)
    nodes, parent, depth = roots, None, 0
    while depth < len(path):
        node = _child(nodes, path[depth])
        if node is None:
            break
        parent, nodes, depth = node, node['children'], depth + 1
    if depth == len(path):
        if parent['value']:
            raise ConfigFormatError('Réglage de correctif dans un ancien format : à changer dans l’émulateur')
        flag = _child(nodes, 'Enabled')
        if flag is not None:
            if flag['value'].strip().lower() == 'true':
                return text
            raise ConfigFormatError('Réglage de correctif dans un ancien format : à changer dans l’émulateur')
        indent = nodes[0]['indent'] if nodes else parent['indent'] + 2
        return ''.join(lines[:parent['line'] + 1] + [' ' * indent + 'Enabled: true\n'] + lines[parent['line'] + 1:])
    base = (nodes[0]['indent'] if nodes else (parent['indent'] + 2 if parent else 0))
    new = []
    for step, key in enumerate(path[depth:]):
        new.append(' ' * (base + 2 * step) + _yaml_key(key) + ':\n')
    new.append(' ' * (base + 2 * (len(path) - depth)) + 'Enabled: true\n')
    at = parent['end'] if parent else (roots[-1]['end'] if roots else len(lines))
    if at == len(lines) and lines and not lines[-1].endswith('\n'):
        # yaml-cpp writes no final newline: the new last line has none either, so removing it restores the bytes.
        lines[-1] += '\n'
        new[-1] = new[-1][:-1]
    if not lines:
        new[-1] = new[-1][:-1]
    return ''.join(lines[:at] + new + lines[at:])


def config_disable(text: str, path: tuple) -> str:
    """patch_config.yml without « Enabled » for that path, and without the parents it leaves empty."""
    lines = text.splitlines(keepends=True)
    roots = _config_nodes(lines)
    chain, nodes = [], roots
    for key in path:
        node = _child(nodes, key)
        if node is None:
            return text
        chain.append(node)
        nodes = node['children']
    target = chain[-1]
    if target['value']:
        raise ConfigFormatError('Réglage de correctif dans un ancien format : à changer dans l’émulateur')
    flag = _child(target['children'], 'Enabled')
    if flag is None:
        return text
    remove = {flag['line']}
    remaining = [child for child in target['children'] if child is not flag]
    for position in range(len(chain) - 1, -1, -1):
        node = chain[position]
        if position < len(chain) - 1:
            remaining = [child for child in node['children'] if child is not chain[position + 1]]
        if remaining:
            break
        remove.update(range(node['line'], node['end']))
    last_line_removed = (len(lines) - 1) in remove and not lines[-1].endswith('\n')
    kept = [line for number, line in enumerate(lines) if number not in remove]
    if last_line_removed and kept and kept[-1].endswith('\n'):
        kept[-1] = kept[-1][:-1]
    return ''.join(kept)


# --------------------------------------------------------------------------------------------- Xbox 360 patch files
_TOML_ENABLED = re.compile(r'^(?P<head>\s*is_enabled\s*=\s*)(?P<value>true|false)(?P<tail>\s*(?:#.*)?)$')
_TOML_TEXT = re.compile(r'''^\s*(name|desc|author)\s*=\s*("(?:[^"\\]|\\.)*"|'[^']*')''')


def toml_patches(text: str) -> list[dict]:
    """The [[patch]] blocks of a .patch.toml: name, description, author, enabled, and the line of « is_enabled »."""
    rows, current = [], None
    lines = text.splitlines(keepends=True)
    for number, line in enumerate(lines):
        stripped = line.strip()
        if stripped == '[[patch]]':
            current = {'name': '', 'desc': '', 'author': '', 'enabled': False, 'line': -1}
            rows.append(current)
            continue
        if current is None or stripped.startswith('[[patch.') or stripped.startswith('['):
            if stripped.startswith('[') and not stripped.startswith('[[patch'):
                current = None
            continue
        if current['line'] < 0:
            match = _TOML_ENABLED.match(line.rstrip('\r\n'))
            if match:
                current['enabled'] = match.group('value') == 'true'
                current['line'] = number
                continue
        match = _TOML_TEXT.match(line)
        if match and not current[match.group(1)]:
            raw = match.group(2)
            current[match.group(1)] = (_unquote(raw) if raw.startswith('"') else raw[1:-1])[:600]
    return rows


def toml_toggle(text: str, number: int, enabled: bool) -> str:
    lines = text.splitlines(keepends=True)
    line = lines[number]
    body = line.rstrip('\r\n')
    ending = line[len(body):]
    match = _TOML_ENABLED.match(body)
    if not match:
        raise ValueError('Ce correctif ne peut pas être activé ici')
    lines[number] = match.group('head') + ('true' if enabled else 'false') + match.group('tail') + ending
    return ''.join(lines)


# --------------------------------------------------------------------------------------------- files
def _write_like(path: Path, data: bytes, like: Path | None = None) -> None:
    """Atomic write keeping the author and mode of the file replaced (or of its folder for a new file)."""
    reference = like if like is not None and like.exists() else (path if path.exists() else path.parent)
    info = reference.stat()
    mode = (info.st_mode & 0o777) if reference.is_file() else 0o644
    temporary = path.with_name('.' + path.name + '.romdeck-tmp')
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        if hasattr(os, 'geteuid') and os.geteuid() == 0:
            try: os.chown(temporary, info.st_uid, info.st_gid)
            except OSError: pass
        os.replace(temporary, path)
    except BaseException:
        try: temporary.unlink()
        except OSError: pass
        raise


def _read(path: Path, limit: int) -> bytes | None:
    try:
        if path.is_symlink() or not path.is_file():
            return None
        if path.stat().st_size > limit:
            raise ValueError('Fichier de correctifs trop grand')
        return path.read_bytes()
    except OSError:
        return None


def _sha(data: bytes | None) -> str:
    return hashlib.sha256(data).hexdigest() if data is not None else ''


class GamePatches:
    """Patch lists and choices; ``base`` is ROMDeck's data folder, ``home`` the player's home."""

    def __init__(self, base: Path, home: Path, opener=None, clock=time.time):
        self.root = Path(base) / 'game-patches'
        self.home = Path(home)
        self._opener = opener
        self._clock = clock
        self._index: tuple[str, dict] | None = None

    # -- PS3 folders
    def rpcs3_dirs(self, flatpak: bool | None = None) -> list[Path]:
        native = self.home / '.config/rpcs3'
        packaged = self.home / '.var/app/net.rpcs3.RPCS3/config/rpcs3'
        order = [packaged, native] if flatpak else [native, packaged]
        if flatpak is None:
            return [folder for folder in order if folder.is_dir()]
        return [order[0]]

    # -- cached list
    @property
    def cache(self) -> Path:
        return self.root / 'rpcs3' / 'patch.yml'

    @property
    def meta_path(self) -> Path:
        return self.root / 'rpcs3' / 'source.json'

    @property
    def state_path(self) -> Path:
        return self.root / 'state.json'

    def _state(self) -> dict:
        try:
            value = json.loads(self.state_path.read_text(encoding='utf-8'))
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_state(self, state: dict) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.state_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(state, indent=1, sort_keys=True), encoding='utf-8')
        os.replace(temporary, self.state_path)

    def source_info(self) -> dict:
        try:
            meta = json.loads(self.meta_path.read_text(encoding='utf-8'))
            return meta if isinstance(meta, dict) else {}
        except (OSError, ValueError):
            return {}

    def _open(self, request, timeout):
        if self._opener is not None:
            return self._opener(request, timeout)
        from .netconnect import opener
        return opener().open(request, timeout=timeout)

    def refresh_rpcs3(self, force: bool = False) -> dict:
        """Download the PS3 patch list (asked by the player). Returns the source record; unchanged within REFRESH_SECONDS."""
        with _lock:
            meta = self.source_info()
            current = _read(self.cache, MAX_LIST)
            if current is not None and not force and self._clock() - float(meta.get('checked_at') or 0) < REFRESH_SECONDS:
                return dict(meta, fresh=False)
            url = RPCS3_URL + (('&sha256=' + _sha(current)) if current is not None else '')
            request = Request(url, headers={'User-Agent': 'ROMDeck-game-patches', 'Accept': 'application/json'})
            try:
                with self._open(request, 30) as response:
                    raw = response.read(MAX_LIST + 1)
            except (OSError, TimeoutError) as error:   # URLError and HTTPError are OSError
                raise ValueError('Serveur des correctifs injoignable pour le moment') from error
            if len(raw) > MAX_LIST:
                raise ValueError('Liste des correctifs trop grande')
            try:
                data = json.loads(raw.decode('utf-8'))
            except (UnicodeError, ValueError):
                raise ValueError('Liste des correctifs illisible') from None
            if not isinstance(data, dict):
                raise ValueError('Liste des correctifs illisible')
            code = data.get('return_code')
            now = self._clock()
            if code == 1 and current is not None:
                meta.update(checked_at=now)
                self._write_meta(meta)
                return dict(meta, fresh=False)
            if code != 0:
                raise ValueError('Le serveur des correctifs ne donne pas de liste pour le moment')
            text, digest = data.get('patch'), str(data.get('sha256') or '').lower()
            if not isinstance(text, str) or not text.startswith('Version: ' + RPCS3_ENGINE):
                raise ValueError('Liste des correctifs illisible')
            payload = text.encode('utf-8')
            if digest != _sha(payload):
                raise ValueError('Empreinte de la liste des correctifs différente de celle annoncée')
            self.cache.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.cache.with_suffix('.tmp')
            temporary.write_bytes(payload)
            os.replace(temporary, self.cache)
            meta = {'source': SOURCES['ps3']['url'], 'origin': SOURCES['ps3']['origin'], 'licence': SOURCES['ps3']['licence'],
                    'licence_checked': '2026-12-21', 'sha256': digest, 'fetched_at': now, 'checked_at': now, 'size': len(payload)}
            self._write_meta(meta)
            self._index = None
            return dict(meta, fresh=True)

    def _write_meta(self, meta: dict) -> None:
        self.meta_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.meta_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(meta, indent=1, sort_keys=True), encoding='utf-8')
        os.replace(temporary, self.meta_path)

    def _list(self, path: Path) -> tuple[bytes | None, dict]:
        data = _read(path, MAX_LIST)
        if data is None:
            return None, {}
        key = str(path) + ':' + _sha(data)
        if self._index is not None and self._index[0] == key:
            return data, self._index[1]
        index = parse_patch_list(data.decode('utf-8', 'replace'))
        self._index = (key, index)
        return data, index

    # -- PS3 patches of one game
    def ps3_patches(self, serial: str, version: str, flatpak: bool | None) -> dict:
        folders = self.rpcs3_dirs(flatpak)
        folder = folders[0] if folders else None
        emulator_list = folder / 'patches' / 'patch.yml' if folder else None
        cache_data, cache_index = self._list(self.cache)
        own_data = _read(emulator_list, MAX_LIST) if emulator_list else None
        if cache_data is not None:
            index, origin = cache_index, 'cache'
        elif own_data is not None:
            index, origin = parse_patch_list(own_data.decode('utf-8', 'replace')), 'emulator'
        else:
            index, origin = {}, 'none'
        config = _read(folder / 'patch_config.yml', MAX_CONFIG) if folder else None
        text = config.decode('utf-8', 'replace') if config is not None else ''
        state = self._state().get('rpcs3', {})
        rows = []
        for patch in patches_for(index, serial):
            paths = self._paths(patch, serial, version)
            row = {key: patch[key] for key in ('id', 'name', 'author', 'notes', 'patch_version', 'group', 'versions')}
            row['enabled'] = any(config_enabled(text, path) for path in paths)
            row['forVersion'] = not version or any(path[4] in (version, 'All') for path in paths)
            row['mine'] = patch['id'] in (state.get('enabled') or {}).get(serial, [])
            rows.append(row)
        meta = self.source_info()
        return {'supported': True, 'console': 'ps3', 'serial': serial, 'appVersion': version, 'patches': rows,
                'list': origin, 'configured': folder is not None, 'canDownload': True, 'licence': SOURCES['ps3']['licence'],
                'origin': SOURCES['ps3']['origin'], 'checkedAt': float(meta.get('checked_at') or 0)}

    @staticmethod
    def _paths(patch: dict, serial: str, version: str) -> list[tuple]:
        paths = []
        for game in patch['games']:
            if game['serial'] != serial:
                continue
            versions = game['versions'] or ['All']
            chosen = [item for item in versions if item in (version, 'All')] if version else []
            for item in chosen or versions:
                paths.append((game['hash'], patch['name'], game['title'], serial, item))
        return paths

    def set_ps3_patch(self, serial: str, version: str, patch_id: str, enabled: bool, flatpak: bool | None) -> dict:
        with _lock:
            folders = self.rpcs3_dirs(flatpak)
            if not folders or not folders[0].is_dir():
                raise ValueError('L’émulateur PS3 n’a pas encore de dossier de réglages : lancez-le une fois')
            folder = folders[0]
            cache_data, cache_index = self._list(self.cache)
            own_path = folder / 'patches' / 'patch.yml'
            own_data = _read(own_path, MAX_LIST)
            own_index = parse_patch_list(own_data.decode('utf-8', 'replace')) if own_data is not None else {}
            patch = next((row for row in patches_for(cache_index or own_index, serial) if row['id'] == patch_id), None)
            if patch is None:
                raise ValueError('Correctif inconnu pour ce jeu')
            paths = self._paths(patch, serial, version)
            config_path = folder / 'patch_config.yml'
            before = _read(config_path, MAX_CONFIG)
            text = before.decode('utf-8') if before is not None else ''
            state = self._state()
            record = state.setdefault('rpcs3', {})
            mine = record.setdefault('enabled', {})
            files = record.setdefault('files', {})
            key = str(config_path)
            if enabled:
                if not self._defined(own_index, patch, paths):
                    if cache_data is None:
                        raise ValueError('Liste des correctifs absente : cherchez d’abord les correctifs de ce jeu')
                    self._install_list(record, own_path, own_data, cache_data)
                if key not in files and (before is None or not text.strip() or text.strip() == '{}'):
                    files[key] = {'original': None if before is None else before.decode('utf-8')}
                new = text if text.strip() not in ('', '{}') else ''
                for path in paths:
                    new = config_enable(new, path)
                ids = set(mine.get(serial, [])) | {patch_id}
                mine[serial] = sorted(ids)
            else:
                new = text
                for path in paths:
                    new = config_disable(new, path)
                remaining = [item for item in mine.get(serial, []) if item != patch_id]
                if remaining: mine[serial] = remaining
                else: mine.pop(serial, None)
                if not new.strip() and key in files:
                    new = files.pop(key)['original']
            if new is None:
                if config_path.exists():
                    config_path.unlink()
            elif new.encode('utf-8') != before:
                folder.mkdir(parents=True, exist_ok=True)
                _write_like(config_path, new.encode('utf-8'))
            if not enabled and not any(mine.values()):
                self._restore_list(record, own_path)
            self._save_state(state)
        return {'ok': True, 'enabled': bool(enabled)}

    @staticmethod
    def _defined(index: dict, patch: dict, paths: list[tuple]) -> bool:
        listed = index.get(patch['games'][0]['serial'] if patch['games'] else '', {}).get(patch['name'])
        if not listed:
            return False
        hashes = {game['hash'] for game in listed['games']}
        return all(path[0] in hashes for path in paths)

    def _install_list(self, record: dict, own_path: Path, own_data: bytes | None, cache_data: bytes) -> None:
        """Write the cached list where the emulator reads it (what its own download button does), keeping the previous one."""
        if own_data == cache_data:
            return
        if 'list' not in record:
            backup = self.root / 'rpcs3' / 'emulator-patch.yml.before'
            if own_data is not None:
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_bytes(own_data)
            record['list'] = {'path': str(own_path), 'previous': _sha(own_data) if own_data is not None else None}
        own_path.parent.mkdir(parents=True, exist_ok=True)
        _write_like(own_path, cache_data, like=own_path if own_path.exists() else None)
        record['list']['written'] = _sha(cache_data)

    def _restore_list(self, record: dict, own_path: Path) -> None:
        info = record.pop('list', None)
        if not info or info.get('path') != str(own_path):
            return
        current = _read(own_path, MAX_LIST)
        if _sha(current) != info.get('written'):
            return   # the emulator replaced it meanwhile: its newer list stays
        backup = self.root / 'rpcs3' / 'emulator-patch.yml.before'
        if info.get('previous') is None:
            own_path.unlink()
        else:
            data = backup.read_bytes()
            if _sha(data) == info['previous']:
                _write_like(own_path, data)
        try: backup.unlink()
        except OSError: pass

    # -- Xbox 360 patches of one game
    def xenia_dirs(self) -> list[Path]:
        return [folder for folder in (self.home / '.local/share/Xenia/patches', self.home / 'Emulation/roms/xbox360/patches')
                if folder.is_dir()]

    def _xenia_files(self, title_id: str) -> list[Path]:
        found = []
        for folder in self.xenia_dirs():
            try:
                for path in sorted(folder.iterdir()):
                    if (re.fullmatch(r'[A-Fa-f0-9]{8}.*\.patch\.toml', path.name) and path.name[:8].upper() == title_id
                            and path.is_file() and not path.is_symlink()):
                        found.append(path)
            except OSError:
                continue
        return found[:16]

    def xbox360_patches(self, title_id: str) -> dict:
        rows = []
        for path in self._xenia_files(title_id):
            data = _read(path, MAX_TOML)
            if data is None:
                continue
            for number, patch in enumerate(toml_patches(data.decode('utf-8', 'replace'))):
                if patch['line'] < 0:
                    continue
                rows.append({'id': 'x' + hashlib.sha256(f'{path.name}#{number}'.encode('utf-8')).hexdigest()[:16],
                             'name': patch['name'] or path.name, 'author': patch['author'], 'notes': patch['desc'],
                             'patch_version': '', 'group': '', 'versions': [path.name[len(title_id):-len('.patch.toml')].strip(' -')[:80]],
                             'enabled': patch['enabled'], 'forVersion': True, 'mine': False})
        return {'supported': True, 'console': 'xbox360', 'serial': title_id, 'appVersion': '', 'patches': rows[:MAX_PATCHES_SHOWN],
                'list': 'emulator' if rows else 'none', 'configured': bool(self.xenia_dirs()), 'canDownload': False,
                'licence': '', 'origin': SOURCES['xbox360']['origin'], 'checkedAt': 0}

    def set_xbox360_patch(self, title_id: str, patch_id: str, enabled: bool) -> dict:
        with _lock:
            for path in self._xenia_files(title_id):
                data = _read(path, MAX_TOML)
                if data is None:
                    continue
                text = data.decode('utf-8')
                for number, patch in enumerate(toml_patches(text)):
                    if 'x' + hashlib.sha256(f'{path.name}#{number}'.encode('utf-8')).hexdigest()[:16] != patch_id:
                        continue
                    if patch['line'] < 0:
                        raise ValueError('Ce correctif ne peut pas être activé ici')
                    new = toml_toggle(text, patch['line'], enabled)
                    if new != text:
                        _write_like(path, new.encode('utf-8'))
                    return {'ok': True, 'enabled': bool(enabled)}
        raise ValueError('Correctif inconnu pour ce jeu')
