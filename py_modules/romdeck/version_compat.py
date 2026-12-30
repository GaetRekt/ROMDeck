"""Exact game-version requirements shared by launch, mods, patches and online adapters."""
from __future__ import annotations

import re
import time

from .database import Database

KINDS = {'launcher', 'mod', 'patch', 'online'}
ENFORCEMENTS = {'block', 'warn'}
_IDENTITY = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:-]{0,119}$')


def _text(value, maximum: int, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f'{label} invalide')
    result = value.strip()
    if not result or len(result) > maximum or '\x00' in result or '\n' in result or '\r' in result:
        raise ValueError(f'{label} invalide')
    return result


def _same_version(installed: str, required: str) -> bool:
    """Versions are opaque upstream identities: trim/casefold, never guess SemVer ranges."""
    return installed.strip().casefold() == required.strip().casefold()


def set_requirement(db: Database, rom_id, requirement_id, kind, component,
                    required_version, source, enforcement='block'):
    rom_id = _text(rom_id, 64, 'Jeu')
    requirement_id = _text(requirement_id, 120, 'Identifiant de contrainte')
    if not _IDENTITY.fullmatch(requirement_id):
        raise ValueError('Identifiant de contrainte invalide')
    kind = _text(kind, 16, 'Type de contrainte').lower()
    if kind not in KINDS:
        raise ValueError('Type de contrainte non pris en charge')
    component = _text(component, 120, 'Composant')
    required_version = _text(required_version, 80, 'Version requise')
    source = _text(source, 240, 'Source de la contrainte')
    enforcement = _text(enforcement, 16, 'Politique').lower()
    if enforcement not in ENFORCEMENTS:
        raise ValueError('Politique de contrainte invalide')
    if not db.query('SELECT 1 FROM roms WHERE id=?', (rom_id,)):
        raise ValueError('ROM inconnue')
    existing=db.query('SELECT rom_id FROM game_version_requirements WHERE id=?',(requirement_id,))
    if existing and existing[0]['rom_id']!=rom_id:
        raise ValueError('Identifiant de contrainte déjà utilisé par un autre jeu')
    db.execute('''INSERT INTO game_version_requirements
      (id,rom_id,kind,component,required_version,source,enforcement,updated_at)
      VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
      rom_id=excluded.rom_id,kind=excluded.kind,component=excluded.component,
      required_version=excluded.required_version,source=excluded.source,
      enforcement=excluded.enforcement,updated_at=excluded.updated_at''',
      (requirement_id, rom_id, kind, component, required_version, source, enforcement, time.time()))
    return evaluate(db, rom_id)


def remove_requirement(db: Database, rom_id, requirement_id):
    rom_id = _text(rom_id, 64, 'Jeu')
    requirement_id = _text(requirement_id, 120, 'Identifiant de contrainte')
    present = bool(db.query('SELECT 1 FROM game_version_requirements WHERE id=? AND rom_id=?',
                            (requirement_id, rom_id)))
    db.execute('DELETE FROM game_version_requirements WHERE id=? AND rom_id=?',
               (requirement_id, rom_id))
    return {'ok': True, 'removed': present, 'compatibility': evaluate(db, rom_id)}


def replace_gamesourcehub_requirements(db: Database, rom_id: str, release_id: str,
                                       requirements: list[dict]):
    """Replace only requirements owned by a verified GameSourceHub preflight."""
    rom_id=_text(rom_id,64,'Jeu');release_id=_text(release_id,240,'Release')
    if not db.query('SELECT 1 FROM roms WHERE id=?',(rom_id,)):raise ValueError('ROM inconnue')
    rows=[]
    for index,item in enumerate(requirements[:64]):
        if not isinstance(item,dict):raise ValueError('Contrainte fournisseur invalide')
        kind=_text(item.get('kind'),16,'Type de contrainte').lower()
        if kind not in KINDS:raise ValueError('Type de contrainte non pris en charge')
        component=_text(item.get('component'),120,'Composant')
        required=_text(item.get('requiredVersion'),80,'Version requise')
        source=_text(item.get('source'),240,'Source de la contrainte')
        enforcement=_text(item.get('enforcement'),16,'Politique').lower()
        if enforcement not in ENFORCEMENTS:raise ValueError('Politique de contrainte invalide')
        fingerprint=f'{release_id}\x1f{kind}\x1f{component}\x1f{required}\x1f{source}\x1f{index}'
        requirement_id='gsh:'+__import__('hashlib').sha256(fingerprint.encode()).hexdigest()[:64]
        rows.append((requirement_id,rom_id,kind,component,required,source,enforcement,time.time()))
    with db.transaction() as con:
        con.execute("DELETE FROM game_version_requirements WHERE rom_id=? AND id LIKE 'gsh:%'",(rom_id,))
        con.executemany('''INSERT INTO game_version_requirements
          (id,rom_id,kind,component,required_version,source,enforcement,updated_at)
          VALUES(?,?,?,?,?,?,?,?)''',rows)
    return evaluate(db,rom_id)


def evaluate(db: Database, rom_id: str):
    roms = db.query('SELECT installed_version,version_source FROM roms WHERE id=?', (rom_id,))
    if not roms:
        return {'state': 'unknown', 'blocking': True, 'installedVersion': '',
                'installedVersionSource': '', 'requirements': [], 'reason': 'ROM inconnue'}
    installed = str(roms[0].get('installed_version') or '')[:80]
    installed_source = str(roms[0].get('version_source') or '')[:120]
    rows = db.query('''SELECT id,kind,component,required_version,source,enforcement,updated_at
      FROM game_version_requirements WHERE rom_id=? ORDER BY kind,component,id''', (rom_id,))
    requirements = []
    for row in rows[:64]:
        if not installed:
            state = 'unknown'
        elif _same_version(installed, row['required_version']):
            state = 'compatible'
        else:
            state = 'incompatible'
        blocking = row['enforcement'] == 'block' and state != 'compatible'
        requirements.append({
            'id': str(row['id'])[:120], 'kind': str(row['kind'])[:16],
            'component': str(row['component'])[:120],
            'requiredVersion': str(row['required_version'])[:80],
            'source': str(row['source'])[:240], 'enforcement': str(row['enforcement'])[:16],
            'state': state, 'blocking': blocking,
        })
    if not requirements:
        state, reason = 'not_required', 'Aucune contrainte de version déclarée'
    elif any(item['state'] == 'incompatible' for item in requirements):
        state, reason = 'incompatible', 'La version installée ne satisfait pas toutes les contraintes'
    elif any(item['state'] == 'unknown' for item in requirements):
        state, reason = 'unknown', 'La version installée est inconnue'
    else:
        state, reason = 'compatible', 'Version compatible avec toutes les contraintes'
    return {'state': state, 'blocking': any(item['blocking'] for item in requirements),
            'installedVersion': installed, 'installedVersionSource': installed_source,
            'requirements': requirements, 'reason': reason}


def readiness_checks(compatibility: dict) -> list[dict]:
    checks = []
    installed = compatibility.get('installedVersion') or 'inconnue'
    for item in compatibility.get('requirements', []):
        state = item['state']
        required = item['requiredVersion']
        source = item['source']
        if state == 'compatible':
            detail = f'Installée {installed} · requise {required} · source {source}'
            status, verified = 'ready', True
        elif state == 'incompatible':
            detail = f'Installée {installed} · requise exactement {required} · source {source}'
            status, verified = 'missing', False
        else:
            detail = f'Installée inconnue · requise exactement {required} · source {source}'
            status, verified = 'unverified', False
        checks.append({
            'id': f"version:{item['id']}",
            'label': f"Version · {item['component']}",
            'status': status, 'verified': verified, 'blocking': bool(item['blocking']),
            'detail': detail, 'code': f'game_version_{state}', 'owner': 'launcher',
            'action': ('Installer la version exacte demandée ou désactiver explicitement ce composant'
                       if state != 'compatible' else ''),
        })
    return checks
