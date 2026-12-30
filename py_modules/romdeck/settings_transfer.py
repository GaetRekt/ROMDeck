"""Export and import ROMDeck's settings in one file (audit F-12, 18/11/2026).

To reinstall a console or move to another machine: folders, options and the emulator
profile of each console. Nothing secret is in the settings; games, saves and BIOS are not
part of the file. An import is previewed first; each value is checked like a change made in
Settings, and a value refused on this machine (a folder that does not exist) is listed."""
from __future__ import annotations

import json
import os
import secrets
import time
from pathlib import Path

FORMAT = 'romdeck-settings'
MAX_BYTES = 1024 * 1024


def export_folder(home: Path, base: Path) -> Path:
    """Where the settings file goes (request, 19/11/2026: no longer in the saves folder).

    The user's Documents folder (XDG_DOCUMENTS_DIR, else ~/Documents), in a « ROMDeck »
    subfolder: visible in the file picker and kept if ROMDeck is uninstalled, which matters for
    a file meant to reinstall or move a console. Without Documents, ROMDeck's data folder."""
    home = Path(home)
    documents = home / 'Documents'
    try:
        for line in (home / '.config/user-dirs.dirs').read_text(encoding='utf-8').splitlines()[:64]:
            if line.startswith('XDG_DOCUMENTS_DIR='):
                value = line.split('=', 1)[1].strip().strip('"').replace('$HOME', str(home))
                if value.startswith('/') and value.rstrip('/') != str(home): documents = Path(value)
    except (OSError, UnicodeError):
        pass
    for candidate in ((documents / 'ROMDeck') if documents.is_dir() and not documents.is_symlink() else None,
                      Path(base) / 'exports'):
        if candidate is None: continue
        try:
            if candidate.is_symlink(): continue
            candidate.mkdir(parents=True, exist_ok=True)
            if candidate.is_dir() and not candidate.is_symlink(): return candidate
        except OSError:
            continue
    raise ValueError('Dossier d’export indisponible')


def export(settings, db, folder: Path) -> dict:
    folder = Path(folder)
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Dossier d’export indisponible')
    profiles = [{'system': row['system'], 'executable': row['executable'], 'args': json.loads(row['args_json'] or '[]')}
                for row in db.query('SELECT system,executable,args_json FROM emulator_choices ORDER BY system')]
    payload = {'format': FORMAT, 'version': 1, 'exported_at': int(time.time()),
               'settings': dict(settings.data), 'emulator_profiles': profiles}
    target = folder / f"romdeck-reglages-{time.strftime('%Y%m%d-%H%M%S')}.json"
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
    return {'path': str(target), 'settings': len(payload['settings']), 'profiles': len(profiles)}


def _read(path: str) -> dict:
    source = Path(str(path or ''))
    try:
        # Python 3.11 lets OSError (name too long) out of these probes, where 3.13 answers False.
        invalid = (not source.is_absolute() or source.is_symlink() or not source.is_file()
                   or source.stat().st_size > MAX_BYTES)
    except OSError:
        invalid = True
    if invalid:
        raise ValueError('Fichier de réglages invalide')
    try:
        payload = json.loads(source.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ValueError('Fichier de réglages illisible') from exc
    if not isinstance(payload, dict) or payload.get('format') != FORMAT or payload.get('version') != 1:
        raise ValueError('Ce fichier n’est pas un export de réglages ROMDeck')
    return payload


def preview(settings, path: str) -> dict:
    from .config import DEFAULTS
    payload = _read(path)
    rows = []
    for key, value in (payload.get('settings') or {}).items():
        if key not in DEFAULTS:
            continue
        if value == settings.data.get(key):
            rows.append({'key': key, 'state': 'unchanged'}); continue
        try:
            settings._validate(key, value); rows.append({'key': key, 'state': 'apply'})
        except ValueError as exc:
            rows.append({'key': key, 'state': 'refused', 'reason': str(exc)[:200]})
    profiles = []
    for item in (payload.get('emulator_profiles') or [])[:200]:
        if not isinstance(item, dict): continue
        executable = str(item.get('executable') or '')
        available = bool(executable) and Path(executable).is_file() and os.access(executable, os.X_OK)
        profiles.append({'system': str(item.get('system') or '')[:40], 'state': 'apply' if available else 'refused',
                         **({} if available else {'reason': 'Exécutable absent sur cette machine'})})
    return {'path': str(path), 'settings': rows, 'profiles': profiles, 'token': secrets.token_hex(16),
            'exported_at': int(payload.get('exported_at') or 0)}


def apply(settings, db, path: str, plan: dict) -> dict:
    from .emulators import configure
    payload = _read(path)
    values = {row['key']: payload['settings'][row['key']] for row in plan.get('settings', []) if row.get('state') == 'apply'}
    applied = 0
    for key, value in values.items():
        try:
            settings.update({key: value}); applied += 1
        except ValueError:
            pass
    wanted = {row['system'] for row in plan.get('profiles', []) if row.get('state') == 'apply'}
    profiles = 0
    for item in payload.get('emulator_profiles') or []:
        if isinstance(item, dict) and item.get('system') in wanted:
            try:
                configure(db, item['system'], str(item.get('executable') or ''), list(item.get('args') or [])); profiles += 1
            except ValueError:
                pass
    return {'settings': applied, 'profiles': profiles}
