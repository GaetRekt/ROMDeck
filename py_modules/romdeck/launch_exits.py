"""How each launch of a game ended, per emulator (30/12/2026).

Field report of 30/12/2026 (N64 under RetroArch's Mupen64Plus-Next, SIGSEGV twice): the page still read « Prêt à jouer »,
the emulator's log held nothing of the crash and nothing offered another emulator. The Steam launcher now writes, when the
emulator ends, ``launch-exits/<rom>.json``: per emulator profile (its executable and arguments), the exit code, the signal
(a Flatpak passes a crash on as 128 + signal), how long it ran and whether Steam stopped it. This module reads it for the
game page, the log view and the in-game notice. Nothing here is exported: the file stays in ROMDeck's data folder.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

SIGNAL_NAMES = {4: 'SIGILL', 5: 'SIGTRAP', 6: 'SIGABRT', 7: 'SIGBUS', 8: 'SIGFPE', 9: 'SIGKILL', 11: 'SIGSEGV',
                15: 'SIGTERM', 31: 'SIGSYS', 1: 'SIGHUP', 2: 'SIGINT'}
# Same lists as the launcher: a crash, and the signals of a stop asked from outside (never a crash).
CRASH_SIGNALS = (4, 5, 6, 7, 8, 11, 31)
STOP_SIGNALS = (1, 2, 9, 15)
# A failure code within this delay counts as a failed launch; later, the player may have quit an emulator that always
# returns a code.
FAILED_START_SECONDS = 20
_ID = re.compile(r'[a-f0-9]{32}')


def profile_key(executable: str, args_json: str) -> str:
    """Same key as the launcher's record_exit: the emulator profile the launch used."""
    return hashlib.sha256((str(executable) + '\0' + str(args_json)).encode('utf-8')).hexdigest()[:16]


def read_exits(base: Path, rom_id: str) -> dict:
    """{'last': key, 'runs': {key: record}}, or {} when nothing usable was written."""
    if not _ID.fullmatch(str(rom_id or '')): return {}
    folder = Path(base) / 'launch-exits'; path = folder / f'{rom_id}.json'
    try:
        if folder.is_symlink() or path.is_symlink() or not path.is_file() or path.stat().st_size > 65536: return {}
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or not isinstance(data.get('runs'), dict): return {}
    runs = {str(key): value for key, value in data['runs'].items() if isinstance(value, dict)}
    return {'last': str(data.get('last') or ''), 'runs': runs}


def _number(value, default=0.0) -> float:
    try: return float(value)
    except (TypeError, ValueError): return default


def crashed(record: dict | None) -> bool:
    """A run that died by a crash signal, or failed with a code shortly after it started; never one Steam stopped."""
    if not isinstance(record, dict) or record.get('stopped'): return False
    signal = int(_number(record.get('signal')))
    if signal in CRASH_SIGNALS: return True
    if signal in STOP_SIGNALS: return False
    return int(_number(record.get('code'))) != 0 and _number(record.get('seconds'), 1e9) < FAILED_START_SECONDS


def describe(record: dict | None) -> str:
    """One technical line for the emulator's log view: how the last launch ended."""
    if not isinstance(record, dict): return ''
    seconds = int(_number(record.get('seconds')))
    signal = int(_number(record.get('signal')))
    if record.get('stopped'): return f'[ROMDeck] stopped by Steam after {seconds} s (exit code {int(_number(record.get("code")))})'
    if signal: return f'[ROMDeck] ended by signal {signal} ({SIGNAL_NAMES.get(signal, "?")}) after {seconds} s'
    return f'[ROMDeck] exit code {int(_number(record.get("code")))} after {seconds} s'


def last_exit(base: Path, rom_id: str) -> dict | None:
    data = read_exits(base, rom_id)
    return data.get('runs', {}).get(data.get('last', '')) if data else None


def crash_for(base: Path, rom_id: str, executable: str, args_json: str) -> dict | None:
    """The last run of this game with this emulator profile, when it crashed."""
    data = read_exits(base, rom_id)
    record = data.get('runs', {}).get(profile_key(executable, args_json)) if data else None
    return record if crashed(record) else None


def crashed_executables(base: Path, rom_id: str) -> set[str]:
    """Executables whose last run of this game crashed (an alternative is not proposed among them)."""
    data = read_exits(base, rom_id)
    return {str(record.get('executable') or '') for record in (data.get('runs') or {}).values() if crashed(record)} if data else set()


def crash_summary(record: dict) -> dict:
    signal = int(_number(record.get('signal')))
    return {'signal': signal, 'signalName': SIGNAL_NAMES.get(signal, ''), 'code': int(_number(record.get('code'))),
            'seconds': int(_number(record.get('seconds'))), 'at': _number(record.get('at'))}
