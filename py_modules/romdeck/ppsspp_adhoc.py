"""PSP ad hoc through PPSSPP for a game hosted or joined from ROMDeck and DeckLink (22/11/2026).

Measured between two test consoles (21–22/11/2026, Street Fighter Alpha 3 MAX): two PPSSPP reach each
other's ad hoc game when the host runs PPSSPP's own ad hoc server (``EnableAdhocServer``) and both
consoles name the host's local address in ``proAdhocServer``, WLAN on, and ``ForcedFirstConnect`` set
(the first connection otherwise fails). PPSSPP reads these keys of ``ppsspp.ini`` [Network] when it
starts, and has no command line for them.

So, for one session only: ROMDeck notes the player's own values of these four keys, writes the
session's, and puts the player's back once that game's PPSSPP has stopped (PPSSPP writes its ini on
exit). A key the player changed meanwhile is left as it is. Nothing is written when PPSSPP has no
configuration yet."""
from __future__ import annotations

import json
import os
import re
import stat
import tempfile
import threading
import time
from pathlib import Path

PPSSPP_ADHOC_PORT = 27312  # PPSSPP's ad hoc server (TCP), the « room » the guests reach
KEYS = ('EnableWlan', 'EnableAdhocServer', 'proAdhocServer', 'ForcedFirstConnect')
# two test consoles, 27/11/2026 (Street Fighter Alpha 3 MAX, three tries): both PPSSPP had MacAddress
# ec:fd:62:d4:ec:73 in [SystemParam]. The game knows its opponent by that address: each console saw the other's room,
# and a challenge vanished at once (« No response from other player »). For the session, each console gets its own
# address, derived from its machine id (locally administered, stable), and the player's comes back afterwards.
SYSTEM_KEYS = ('MacAddress',)
STATE_FILE = 'ppsspp-adhoc.json'
MAX_INI = 4 * 1024 * 1024
_LOCK = threading.Lock()


def ppsspp_ini(home: Path, args) -> Path:
    """PPSSPP's ppsspp.ini, next to the controls.ini ROMDeck already prepares (Flatpak or native)."""
    values = {str(value) for value in (args or [])}
    if 'org.ppsspp.PPSSPP' in values:
        return Path(home) / '.var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SYSTEM/ppsspp.ini'
    return Path(home) / '.config/ppsspp/PSP/SYSTEM/ppsspp.ini'


def _section(lines: list[str], name: str) -> tuple[int, int]:
    """(header index, end index) of an ini section, (-1, -1) when absent."""
    start = next((i for i, line in enumerate(lines) if line.strip() == f'[{name}]'), -1)
    if start < 0:
        return -1, -1
    end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith('[')), len(lines))
    return start, end


def read_network(text: str, section: str = 'Network', keys=KEYS) -> dict:
    """These keys of a section as PPSSPP wrote them (« Key = Value »); a missing key is absent."""
    lines = text.splitlines()
    start, end = _section(lines, section)
    found = {}
    if start < 0:
        return found
    for line in lines[start + 1:end]:
        key, sep, value = line.partition('=')
        if sep and key.strip() in keys:
            found[key.strip()] = value.strip()
    return found


def write_network(text: str, values: dict, section: str = 'Network') -> str:
    """Set these keys of a section (None removes one), other lines untouched; the section is added if missing."""
    lines = text.splitlines()
    start, end = _section(lines, section)
    if start < 0:
        lines = [*lines, '', f'[{section}]']
        start, end = len(lines) - 1, len(lines)
    body = []
    done = set()
    for line in lines[start + 1:end]:
        key = line.partition('=')[0].strip()
        if '=' in line and key in values:
            if key not in done and values[key] is not None:
                body.append(f'{key} = {values[key]}')
            done.add(key)
            continue
        body.append(line)
    insert = len(body)
    while insert and not body[insert - 1].strip():
        insert -= 1
    body[insert:insert] = [f'{key} = {value}' for key, value in values.items() if key not in done and value is not None]
    return '\n'.join([*lines[:start + 1], *body, *lines[end:]]) + '\n'


def _atomic(target: Path, data: str) -> None:
    mode = stat.S_IMODE(target.stat().st_mode)
    fd, temporary = tempfile.mkstemp(prefix='.romdeck-', dir=str(target.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, target)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def console_mac(machine_id_paths=('/etc/machine-id', '/var/lib/dbus/machine-id')) -> str:
    """This console's own ad hoc address: from its machine id, first octet locally administered and unicast."""
    import hashlib
    seed = ''
    for path in machine_id_paths:
        try:
            seed = Path(path).read_text(encoding='utf-8').strip()
        except OSError:
            continue
        if seed:
            break
    if not seed:
        import socket
        seed = socket.gethostname() or 'romdeck'
    raw = bytearray(hashlib.sha256(('romdeck-ppsspp-adhoc:' + seed).encode()).digest()[:6])
    raw[0] = (raw[0] & 0xFC) | 0x02
    return ':'.join(f'{byte:02x}' for byte in raw)


def session_values(server: str, host: bool) -> dict:
    return {'EnableWlan': 'True', 'EnableAdhocServer': 'True' if host else 'False',
            'proAdhocServer': server, 'ForcedFirstConnect': 'True'}


def prepare(home: Path, args, server: str, host: bool, state_dir: Path) -> bool:
    """Write this session's ad hoc keys; the player's own values are kept in ``state_dir``. False when
    PPSSPP has no ppsspp.ini yet or the address is not an IPv4 address."""
    # an IPv4 address (the host of a DeckLink game), or a public ad hoc server's name (public_lobbies.py)
    if not (re.fullmatch(r'(?:\d{1,3}\.){3}\d{1,3}', str(server or ''))
            or re.fullmatch(r'(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', str(server or ''))):
        return False
    target = ppsspp_ini(home, args)
    if target.is_symlink() or not target.is_file() or target.stat().st_size > MAX_INI:
        return False
    state_dir = Path(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    record = state_dir / STATE_FILE
    with _LOCK:
        text = target.read_text(encoding='utf-8', errors='replace')
        current = read_network(text)
        previous = {key: current.get(key) for key in KEYS}
        try:
            earlier = json.loads(record.read_text(encoding='utf-8')) if record.is_file() and not record.is_symlink() else None
        except (OSError, ValueError):
            earlier = None
        if isinstance(earlier, dict) and earlier.get('target') == str(target) and isinstance(earlier.get('previous'), dict):
            # a session not put back yet (PPSSPP still running, plugin restarted): the player's values stay the first ones
            previous = {key: earlier['previous'].get(key) for key in KEYS}
        system_previous = {key: read_network(text, 'SystemParam', SYSTEM_KEYS).get(key) for key in SYSTEM_KEYS}
        if isinstance(earlier, dict) and earlier.get('target') == str(target) and isinstance(earlier.get('previous_system'), dict):
            system_previous = {key: earlier['previous_system'].get(key) for key in SYSTEM_KEYS}
        written = session_values(server, host)
        # Only over an address the file already holds: without one, PPSSPP draws its own at start.
        written_system = {'MacAddress': console_mac()} if system_previous.get('MacAddress') else {}
        session_text = write_network(text, written)
        if written_system:
            session_text = write_network(session_text, written_system, 'SystemParam')
        _atomic(target, session_text)
        payload = json.dumps({'version': 1, 'target': str(target), 'previous': previous, 'written': written,
                              'previous_system': system_previous, 'written_system': written_system,
                              'at': int(time.time())}, ensure_ascii=False)
        temporary = record.with_name(record.name + '.tmp')
        temporary.write_text(payload, encoding='utf-8')
        os.replace(temporary, record)
    return True


def restore(state_dir: Path) -> bool:
    """Put the player's own values back where the file still holds the session's. True when a session was restored."""
    record = Path(state_dir) / STATE_FILE
    with _LOCK:
        if not record.is_file() or record.is_symlink():
            return False
        try:
            saved = json.loads(record.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            saved = None
        target = Path(str((saved or {}).get('target') or ''))
        if (isinstance(saved, dict) and isinstance(saved.get('previous'), dict) and isinstance(saved.get('written'), dict)
                and target.name == 'ppsspp.ini' and target.is_file() and not target.is_symlink()
                and target.stat().st_size <= MAX_INI):
            text = target.read_text(encoding='utf-8', errors='replace')
            current = read_network(text)
            back = {key: saved['previous'].get(key) for key in KEYS
                    if current.get(key) == saved['written'].get(key)}
            text_back = write_network(text, back) if back else text
            if isinstance(saved.get('previous_system'), dict) and isinstance(saved.get('written_system'), dict):
                current_system = read_network(text_back, 'SystemParam', SYSTEM_KEYS)
                back_system = {key: saved['previous_system'].get(key) for key in SYSTEM_KEYS
                               if current_system.get(key) == saved['written_system'].get(key)
                               and saved['previous_system'].get(key) is not None}
                if back_system:
                    text_back = write_network(text_back, back_system, 'SystemParam')
            if text_back != text:
                _atomic(target, text_back)
        try:
            record.unlink()
        except OSError:
            pass
        return True


def ppsspp_pids(rom_path: str, proc_root=Path('/proc')) -> list[int]:
    """PPSSPP processes running this ROM (the Flatpak's PPSSPPSDL/PPSSPPQt, or a native one)."""
    wanted = {str(rom_path)}
    try:
        wanted.add(str(Path(rom_path).resolve()))
    except (OSError, RuntimeError):
        pass
    found = []
    try:
        entries = list(Path(proc_root).iterdir())
    except OSError:
        return []
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            parts = [part.decode('utf-8', 'replace') for part in (entry / 'cmdline').read_bytes().split(b'\0') if part]
        except OSError:
            continue
        if parts and wanted.intersection(parts[1:]) and 'ppsspp' in Path(parts[0]).name.lower() and parts[0] != 'bwrap':
            found.append(int(entry.name))
    return sorted(found)


def restore_after_game(rom_path: str, state_dir: Path, *, start_timeout: float = 240, interval: float = 3,
                       limit: float = 12 * 3600, proc_root=Path('/proc'), sleep=time.sleep, clock=time.monotonic) -> str:
    """Wait for this game's PPSSPP to start, then to stop, then restore. 'restored', or 'not-started' when the
    game never ran (the values are put back at once: nothing else will)."""
    deadline = clock() + start_timeout
    while clock() < deadline and not ppsspp_pids(rom_path, proc_root):
        sleep(interval)
    if not ppsspp_pids(rom_path, proc_root):
        restore(state_dir)
        return 'not-started'
    end = clock() + limit
    while clock() < end and ppsspp_pids(rom_path, proc_root):
        sleep(interval)
    sleep(1)  # PPSSPP writes ppsspp.ini as it exits
    restore(state_dir)
    return 'restored'
