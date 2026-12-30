"""Declare the saves of ROMDeck's games to Ludusavi (console review of 12/12/2026, point 2).

On the test console, Decky Ludusavi listed six ROMDeck games for automatic backups, yet Ludusavi knew neither their names nor
the emulators' folders (`customGames: []`): nothing was ever copied. ROMDeck now writes one custom game per game that has
a Steam shortcut, under the shortcut's name, in « extend » mode (Ludusavi's own data for a game of that name is kept),
with that game's save files: RetroArch's `.srm` and save states for this ROM, the save folder the player linked on the
game page, or the files its own launches created or changed in its standalone emulator's save folders (21/12/2026:
no longer the whole folder, which carried every other game's saves; see save_locations).

Rules: only an existing Ludusavi configuration is changed (never created); the player's entries are never replaced or
removed (a name the player already uses is skipped); ROMDeck removes only the entries it wrote itself, recorded in its
own state file, and leaves one the player has edited since. The file is copied aside before each change and replaced
atomically. The configuration is YAML written by Ludusavi (serde): ROMDeck edits only the `customGames` block, line by
line, and refuses anything it does not recognize rather than guess.
"""
from __future__ import annotations

import json
import os
import re
import struct
import time
from pathlib import Path

CONFIGS = ('.var/app/com.github.mtkennerly.ludusavi/config/ludusavi/config.yaml', '.config/ludusavi/config.yaml')
STATE_FILE = 'ludusavi-games.json'
BACKUP_FILE = 'ludusavi-config.yaml.before-romdeck'
MAX_CONFIG = 4 * 1024 * 1024
MAX_GAMES = 2000
KEY = 'customGames'


def glob_escape(text: str) -> str:
    """A literal path for Ludusavi's glob patterns: ROM names often hold « [!] » or « (USA) [b1] »."""
    return re.sub(r'([\[\]*?{}])', r'[\1]', str(text))


def _scalar(raw: str) -> str:
    value = raw.strip()
    if value.startswith('"'):
        try: return str(json.loads(value))
        except ValueError: return value.strip('"')
    if value.startswith("'") and value.endswith("'") and len(value) >= 2:
        return value[1:-1].replace("''", "'")
    return value


def _quote(text: str) -> str:
    return json.dumps(str(text), ensure_ascii=False)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(' '))


def parse(text: str) -> dict:
    """Locate the top-level `customGames` block and its items. ``state``: 'absent', 'empty' (``customGames: []``),
    'block' or 'unsupported' (any other inline form, tabs, anchors…)."""
    lines = text.splitlines(keepends=True)
    start = next((index for index, line in enumerate(lines) if re.match(rf'{KEY}\s*:', line)), None)
    if start is None:
        return {'state': 'absent', 'lines': lines}
    rest = lines[start].split(':', 1)[1].strip()
    if rest == '[]':
        return {'state': 'empty', 'lines': lines, 'start': start, 'end': start + 1, 'items': [], 'dash': 0}
    if rest and not rest.startswith('#'):
        return {'state': 'unsupported', 'lines': lines}
    end = start + 1
    while end < len(lines):
        line = lines[end]
        if '\t' in line[:_indent(line) + 1]:
            return {'state': 'unsupported', 'lines': lines}
        if line.strip() and not line.startswith((' ', '-', '#')):
            break
        end += 1
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1   # trailing blank lines belong after the block
    body = lines[start + 1:end]
    dashes = [_indent(line) for line in body if line.lstrip(' ').startswith('- ') or line.strip() == '-']
    if not dashes:
        return {'state': 'block', 'lines': lines, 'start': start, 'end': end, 'items': [], 'dash': 0}
    dash = min(dashes)
    items, current = [], None
    for offset, line in enumerate(body):
        stripped = line.lstrip(' ')
        if _indent(line) == dash and (stripped.startswith('- ') or stripped.strip() == '-'):
            current = {'first': start + 1 + offset, 'last': start + 1 + offset}
            items.append(current)
        elif current is not None:
            current['last'] = start + 1 + offset
        elif line.strip() and not line.strip().startswith('#'):
            return {'state': 'unsupported', 'lines': lines}
    for item in items:
        chunk = lines[item['first']:item['last'] + 1]
        if any(re.search(r'(^|\s)[&*!]\w', line.split('#', 1)[0]) for line in chunk):
            return {'state': 'unsupported', 'lines': lines}
        item['name'] = ''
        item['files'] = None
        for index, line in enumerate(chunk):
            match = re.match(r'^[ ]*(?:- )?name:\s*(.*?)\s*$', line)
            if match and not item['name']:
                item['name'] = _scalar(match.group(1))
            match = re.match(r'^([ ]*)(?:- )?files:\s*(.*?)\s*$', line)
            if match and item['files'] is None:
                level = len(match.group(1)) + (2 if line.lstrip(' ').startswith('- ') else 0)
                inline = match.group(2)
                if inline == '[]':
                    item['files'] = []
                elif inline:
                    item['files'] = ['<inline>']
                else:
                    files = []
                    for following in chunk[index + 1:]:
                        rest_line = following.lstrip(' ')
                        if following.strip() and _indent(following) >= level and rest_line.startswith('- '):
                            files.append(_scalar(rest_line[2:]))
                        elif following.strip():
                            break
                    item['files'] = files
    return {'state': 'block', 'lines': lines, 'start': start, 'end': end, 'items': items, 'dash': dash}


def render(name: str, files, dash: int = 0) -> list[str]:
    pad = ' ' * dash
    lines = [f'{pad}- name: {_quote(name)}\n', f'{pad}  integration: extend\n']
    if files:
        lines.append(f'{pad}  files:\n')
        lines.extend(f'{pad}  - {_quote(path)}\n' for path in files)
    else:
        lines.append(f'{pad}  files: []\n')
    lines.append(f'{pad}  registry: []\n')
    return lines


def merge(text: str, wanted: dict, owned: dict) -> dict:
    """The new configuration text. ``wanted``: name → files ROMDeck declares now; ``owned``: name → files ROMDeck wrote
    before (its state). Returns text (None when unchanged or refused), the new ``owned`` and a report."""
    parsed = parse(text)
    report = {'state': parsed['state'], 'written': [], 'removed': [], 'kept': [], 'skipped': [], 'released': []}
    if parsed['state'] == 'unsupported':
        return {'text': None, 'owned': owned, 'report': report}
    lines = list(parsed['lines'])
    items = parsed.get('items', [])
    new_owned = {}
    drop = set()
    present = {}
    for number, item in enumerate(items):
        name = item['name']
        if not name:
            continue
        present.setdefault(name, number)
        if name in owned:
            if item['files'] is not None and list(item['files']) != list(owned[name]):
                report['released'].append(name)   # edited by the player since: theirs now, never touched again
                continue
            drop.add(number)
            if name not in wanted:
                report['removed'].append(name)
    blocks = []
    for name in sorted(wanted):
        if name in present and present[name] not in drop:
            report['skipped'].append(name)   # the player's own entry, or one released above
            continue
        files = list(wanted[name])
        if name in owned and list(owned[name]) == files:
            report['kept'].append(name)
        else:
            report['written'].append(name)
        new_owned[name] = files
        blocks.append((name, files))
    changed = bool(drop) and (report['removed'] or report['written']) or bool(report['written'])
    if not changed and parsed['state'] != 'absent' or (parsed['state'] == 'absent' and not blocks):
        return {'text': None, 'owned': new_owned if parsed['state'] != 'absent' else {}, 'report': report}
    dash = parsed.get('dash', 0)
    rendered = [line for name, files in blocks for line in render(name, files, dash)]
    if parsed['state'] == 'absent':
        if lines and not lines[-1].endswith('\n'):
            lines[-1] += '\n'
        lines.extend([f'{KEY}:\n', *rendered])
    else:
        kept_lines = []
        for number, item in enumerate(items):
            if number not in drop:
                kept_lines.extend(lines[item['first']:item['last'] + 1])
        head = lines[:parsed['start']]
        tail = lines[parsed['end']:]
        if not kept_lines and not rendered:
            block = [f'{KEY}: []\n']
        else:
            block = [f'{KEY}:\n', *kept_lines, *rendered]
        lines = head + block + tail
    return {'text': ''.join(lines), 'owned': new_owned, 'report': report}


def find_config(home: Path) -> Path | None:
    """The Ludusavi configuration in use (Flatpak first); None when Ludusavi has none: ROMDeck never creates it."""
    for relative in CONFIGS:
        path = Path(home) / relative
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_CONFIG:
                continue
        except OSError:
            continue
        return path
    return None


def _load_state(state_dir: Path) -> dict:
    try:
        data = json.loads((Path(state_dir) / STATE_FILE).read_text(encoding='utf-8'))
        if isinstance(data, dict) and isinstance(data.get('games'), dict):
            return data
    except (OSError, ValueError):
        pass
    return {'config': '', 'games': {}}


def _atomic_write(path: Path, data: bytes, mode: int = 0o600) -> None:
    staging = path.with_name(f'.{path.name}.{os.getpid()}.{time.time_ns()}.tmp')
    try:
        with staging.open('xb') as handle:
            os.chmod(staging, mode)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(staging, path)
    finally:
        staging.unlink(missing_ok=True)


def sync(home: Path, state_dir: Path, wanted: dict) -> dict:
    """Bring Ludusavi's custom games in line with ``wanted`` (name → files). Never raises for a missing Ludusavi."""
    config = find_config(home)
    state = _load_state(state_dir)
    if config is None:
        return {'ok': True, 'config': '', 'state': 'no-ludusavi', 'games': 0}
    owned = state['games'] if state.get('config') in ('', str(config)) else {}
    wanted = dict(list(sorted(wanted.items()))[:MAX_GAMES])
    try:
        original = config.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as error:
        return {'ok': False, 'config': str(config), 'state': 'unreadable', 'error': str(error)}
    result = merge(original, wanted, owned)
    report = result['report']
    if report['state'] == 'unsupported':
        return {'ok': False, 'config': str(config), 'state': 'unsupported', 'games': 0}
    if result['text'] is not None and result['text'] != original:
        Path(state_dir).mkdir(parents=True, exist_ok=True)
        _atomic_write(Path(state_dir) / BACKUP_FILE, original.encode('utf-8'))
        if config.is_symlink():
            return {'ok': False, 'config': str(config), 'state': 'unsafe'}
        _atomic_write(config, result['text'].encode('utf-8'), config.stat().st_mode & 0o777)
    Path(state_dir).mkdir(parents=True, exist_ok=True)
    _atomic_write(Path(state_dir) / STATE_FILE,
                  json.dumps({'config': str(config), 'games': result['owned'], 'updated': int(time.time())},
                             ensure_ascii=False, indent=1).encode('utf-8'))
    return {'ok': True, 'config': str(config), 'state': 'synced', 'games': len(result['owned']),
            **{key: report[key] for key in ('written', 'removed', 'skipped', 'released')}}


# ---- Steam shortcut names (shortcuts.vdf, binary KeyValues) ----

VDF_MAX_DEPTH = 32


def _read_vdf(data: bytes, offset: int = 0, depth: int = 0):
    # 25/12/2026: each zero byte opens a nested map; a shortcuts.vdf left full of zeros ended in RecursionError.
    if depth > VDF_MAX_DEPTH:
        raise ValueError('VDF nested too deeply')
    result = {}
    while offset < len(data):
        kind = data[offset]
        offset += 1
        if kind == 0x08:
            return result, offset
        end = data.index(b'\x00', offset)
        key = data[offset:end].decode('utf-8', 'replace')
        offset = end + 1
        if kind == 0x00:
            result[key], offset = _read_vdf(data, offset, depth + 1)
        elif kind == 0x01:
            end = data.index(b'\x00', offset)
            result[key] = data[offset:end].decode('utf-8', 'replace')
            offset = end + 1
        elif kind == 0x02:
            result[key] = struct.unpack_from('<I', data, offset)[0]
            offset += 4
        elif kind == 0x07:
            offset += 8
        else:
            raise ValueError('unknown VDF field')
    return result, offset


def shortcut_names(home: Path) -> dict:
    """Shortcut AppID → its name in Steam, from every account's shortcuts.vdf (read only)."""
    names = {}
    root = Path(home) / '.local/share/Steam/userdata'
    try:
        accounts = [path for path in root.iterdir() if path.name.isdigit()] if root.is_dir() else []
    except OSError:
        accounts = []
    for account in accounts[:16]:
        path = account / 'config/shortcuts.vdf'
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 16 * 1024 * 1024:
                continue
            data, _ = _read_vdf(path.read_bytes())
        except (OSError, ValueError, struct.error):
            continue
        for entry in (data.get('shortcuts') or {}).values():
            if not isinstance(entry, dict):
                continue
            lowered = {str(key).lower(): value for key, value in entry.items()}
            app_id, name = lowered.get('appid'), lowered.get('appname')
            if isinstance(app_id, int) and isinstance(name, str) and name.strip():
                names[app_id] = name.strip()
    return names


def retroarch_patterns(stem: str, saves: Path | None, states: Path | None) -> list[str]:
    """This ROM's battery saves and save states, at the top of RetroArch's folders or in a per-core subfolder."""
    patterns = []
    literal = glob_escape(stem)
    for folder, suffix in ((saves, '.srm'), (states, '.state*')):
        if folder is None:
            continue
        base = glob_escape(str(folder).rstrip('/'))
        patterns.extend((f'{base}/{literal}{suffix}', f'{base}/*/{literal}{suffix}'))
    return patterns
