"""Switch local wireless (LDN) through Ryubing's master server, for a public game joined from ROMDeck (30/11/2026).

Read in Ryubing's sources and measured from the test machine (roadmap, 23/11/2026): ``Config.json`` holds
``multiplayer_mode`` (0 disabled, 1 « LdnRyu » through the master server, 2 « LdnMitm » on the local network) and
``multiplayer_ldn_passphrase`` (empty: public games; ``Ryujinx-`` and 8 hexadecimal digits: a private group). With an
empty ``ldn_server`` Ryubing uses ldn.ryujinx.app (TCP 30456), whose public list is read by public_lobbies.py. Ryubing
reads these keys at start and has no command line for them.

So, for one session only, like ppsspp_adhoc.py: ROMDeck notes the player's own values of the two keys, writes the
session's, and puts the player's back once that game's Ryubing has stopped (Ryubing rewrites Config.json on exit). A key
the player changed meanwhile is left as it is. Nothing is written when Ryubing has no configuration yet; ``ldn_server``
and the other keys are never touched."""
from __future__ import annotations

import json
import os
import re
import stat
import tempfile
import threading
import time
from pathlib import Path

KEYS = ('multiplayer_mode', 'multiplayer_ldn_passphrase')
LDN_MASTER_SERVER = 1
LDN_SERVER_HOST = 'ldn.ryujinx.app'
LDN_SERVER_PORT = 30456
PASSPHRASE = re.compile(r'Ryujinx-[0-9a-f]{8}')
STATE_FILE = 'ryubing-ldn.json'
MAX_CONFIG = 2 * 1024 * 1024
_LOCK = threading.Lock()


def config_path(home: Path, args) -> Path:
    """The Config.json of the Ryubing that launches this game (Flatpak or a native/AppImage copy)."""
    values = {str(value) for value in (args or [])}
    if 'io.github.ryubing.Ryujinx' in values:
        return Path(home) / '.var/app/io.github.ryubing.Ryujinx/config/Ryujinx/Config.json'
    if 'org.ryujinx.Ryujinx' in values:
        return Path(home) / '.var/app/org.ryujinx.Ryujinx/config/Ryujinx/Config.json'
    return Path(home) / '.config/Ryujinx/Config.json'


def session_values(passphrase: str = '') -> dict:
    if passphrase and not PASSPHRASE.fullmatch(passphrase):
        raise ValueError('Phrase de groupe Ryubing invalide')
    return {'multiplayer_mode': LDN_MASTER_SERVER, 'multiplayer_ldn_passphrase': passphrase}


def _read(target: Path):
    if target.is_symlink() or not target.is_file() or target.stat().st_size > MAX_CONFIG:
        return None
    try:
        data = json.loads(target.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _atomic(target: Path, data: dict) -> None:
    mode = stat.S_IMODE(target.stat().st_mode)
    fd, temporary = tempfile.mkstemp(prefix='.romdeck-', dir=str(target.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            # Ryubing writes two-space indented JSON; the keys keep their order.
            stream.write(json.dumps(data, ensure_ascii=False, indent=2))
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


def prepare(home: Path, args, state_dir: Path, passphrase: str = '') -> bool:
    """Write this session's LDN keys; the player's own values are kept in ``state_dir``. False when Ryubing has no
    readable Config.json yet (it writes one at its first start) or the file does not carry these keys."""
    written = session_values(passphrase)
    target = config_path(home, args)
    state_dir = Path(state_dir)
    record = state_dir / STATE_FILE
    with _LOCK:
        data = _read(target)
        if data is None or any(key not in data for key in KEYS):
            return False
        previous = {key: data.get(key) for key in KEYS}
        try:
            earlier = json.loads(record.read_text(encoding='utf-8')) if record.is_file() and not record.is_symlink() else None
        except (OSError, ValueError):
            earlier = None
        if isinstance(earlier, dict) and earlier.get('target') == str(target) and isinstance(earlier.get('previous'), dict):
            # a session not put back yet (Ryubing still running, plugin restarted): the player's values stay the first ones
            previous = {key: earlier['previous'].get(key) for key in KEYS}
        _atomic(target, {**data, **written})
        state_dir.mkdir(parents=True, exist_ok=True)
        payload = json.dumps({'version': 1, 'target': str(target), 'previous': previous, 'written': written,
                              'at': int(time.time())}, ensure_ascii=False)
        temporary = record.with_name(record.name + '.tmp')
        temporary.write_text(payload, encoding='utf-8')
        os.replace(temporary, record)
    return True


def new_passphrase() -> str:
    """A private group for one session: « Ryujinx- » and 8 hexadecimal digits, Ryubing's own shape."""
    import secrets
    return 'Ryujinx-' + secrets.token_hex(4)


def session_passphrase(state_dir: Path) -> str:
    """The private group of the session ROMDeck prepared on this console, '' for a public one or none."""
    record = Path(state_dir) / 'netplay-data' / STATE_FILE
    if not record.is_file():
        record = Path(state_dir) / STATE_FILE
    try:
        if record.is_symlink() or not record.is_file():
            return ''
        saved = json.loads(record.read_text(encoding='utf-8'))
        value = str(((saved or {}).get('written') or {}).get('multiplayer_ldn_passphrase') or '')
    except (OSError, ValueError, AttributeError):
        return ''
    return value if PASSPHRASE.fullmatch(value) else ''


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
                and target.name == 'Config.json'):
            data = _read(target)
            if data is not None:
                back = {key: saved['previous'][key] for key in KEYS
                        if key in saved['previous'] and data.get(key) == saved['written'].get(key)}
                if back:
                    _atomic(target, {**data, **back})
        try:
            record.unlink()
        except OSError:
            pass
        return True


def ryubing_pids(rom_path: str, proc_root=Path('/proc')) -> list[int]:
    """Ryubing processes running this game (the Flatpak's or a native/AppImage Ryujinx)."""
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
        if parts and wanted.intersection(parts[1:]) and 'ryujinx' in Path(parts[0]).name.lower() and parts[0] != 'bwrap':
            found.append(int(entry.name))
    return sorted(found)


def restore_after_game(rom_path: str, state_dir: Path, *, start_timeout: float = 240, interval: float = 3,
                       limit: float = 12 * 3600, proc_root=Path('/proc'), sleep=time.sleep, clock=time.monotonic) -> str:
    """Wait for this game's Ryubing to start, then to stop, then restore. 'restored', or 'not-started' when the game
    never ran (the values are put back at once: nothing else will)."""
    deadline = clock() + start_timeout
    while clock() < deadline and not ryubing_pids(rom_path, proc_root):
        sleep(interval)
    if not ryubing_pids(rom_path, proc_root):
        restore(state_dir)
        return 'not-started'
    end = clock() + limit
    while clock() < end and ryubing_pids(rom_path, proc_root):
        sleep(interval)
    sleep(2)  # Ryubing writes Config.json as it exits
    restore(state_dir)
    return 'restored'
