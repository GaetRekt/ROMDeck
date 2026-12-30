"""One status per console and one action to prepare them (25/12/2026).

This module only orchestrates. It reads what the other modules already report (a game's readiness, the BIOS check, the
emulator install plan, the job list) and turns it into:

* one readable status per console that has games: ready, emulator to install or to configure, BIOS missing (which
  files), being prepared, or failed, each with the action that fixes it;
* the steps of « Tout préparer »: the emulators ROMDeck may install (shown first, confirmed once) and the profiles it may
  set from emulators already installed; BIOS and firmware stay with the player's files and the console's page;
* the safe repairs of a game that will not start (« Réparer »): its launch profile from an installed emulator, its file
  found again by its full SHA-256 when exactly one identical copy exists. Anything else is said, never guessed.

Nothing here installs, moves or deletes on its own: the Service runs each step with the existing public functions.
"""
from __future__ import annotations

import json

# Status codes, most urgent first (the panel sorts by this order).
STATUS_ORDER = ('error', 'busy', 'emulator_missing', 'emulator_unconfigured', 'bios_missing', 'blocked',
                'emulator_unavailable', 'unverified', 'ready')

# Jobs that prepare one console, read from their recovery request.
SYSTEM_JOB_KINDS = ('autopilot', 'emulator-install', 'emulator-update', 'system-asset-install', 'libretro-core-install')
ACTIVE_STATES = ('queued', 'running')

MESSAGES = {
    'ready': 'Prêt à jouer',
    'unverified': 'Prêt ; certains prérequis ne sont pas vérifiés',
    'emulator_missing': 'Aucun émulateur : ROMDeck peut l’installer',
    'emulator_unconfigured': 'Émulateur installé : ROMDeck peut le configurer',
    'emulator_unavailable': 'Aucun émulateur installable par ROMDeck : en choisir un sur la page de la console',
    'bios_missing': 'BIOS manquant',
    'blocked': 'À régler sur la page de la console',
    'busy': 'Préparation en cours',
    'error': 'La dernière préparation a échoué',
}


def _request(row: dict) -> dict:
    try: value = json.loads(row.get('request_json') or '{}')
    except (TypeError, ValueError): return {}
    return value if isinstance(value, dict) else {}


def job_systems(request: dict) -> list[str]:
    """Consoles a preparation job is about, from its recovery request."""
    found = []
    for value in (request.get('system'), (request.get('context') or {}).get('platform') if isinstance(request.get('context'), dict) else None):
        if isinstance(value, str) and value and value not in found: found.append(value)
    for value in request.get('systems') or [] if isinstance(request.get('systems'), list) else []:
        if isinstance(value, str) and value and value not in found: found.append(value)
    return found


def _failed_steps(row: dict) -> dict:
    try: result = json.loads(row.get('result_json') or '{}')
    except (TypeError, ValueError): return {}
    steps = result.get('steps') if isinstance(result, dict) else None
    return {str(step.get('system')): str(step.get('error') or '') for step in steps or []
            if isinstance(step, dict) and step.get('ok') is False and step.get('system')}


def jobs_by_system(rows) -> dict:
    """For each console: its active preparation job, else its last finished one when it failed.

    ``rows`` come newest first (Database.jobs). A failure is reported only while no later preparation of the same
    console succeeded, and never once the player put it away (dismissed) or retried it."""
    seen: dict[str, dict] = {}
    for row in rows or []:
        if not isinstance(row, dict) or row.get('kind') not in SYSTEM_JOB_KINDS: continue
        state = str(row.get('state') or '')
        # « Tout préparer » ends complete when at least one console was prepared; the others are in its result.
        step_errors = _failed_steps(row) if row.get('kind') == 'autopilot' and state == 'complete' else {}
        for system in job_systems(_request(row)):
            current = seen.get(system)
            if state in ACTIVE_STATES:
                if current is None or current.get('kind') != 'busy':
                    seen[system] = {'kind': 'busy', 'job_id': row.get('id'), 'progress': float(row.get('progress') or 0),
                                    'detail': str(row.get('detail') or '')[:200]}
                continue
            if current is not None: continue   # a newer job already decided
            if state == 'failed' or system in step_errors:
                seen[system] = {'kind': 'error', 'job_id': row.get('id'),
                                'error': (step_errors.get(system) or str(row.get('error') or ''))[:300]}
                # A « Tout préparer » is never retried as such: the console is prepared again from a new preview.
                if row.get('kind') == 'autopilot': seen[system]['fix'] = 'prepare'
            else:
                seen[system] = {'kind': 'settled'}
    return {system: value for system, value in seen.items() if value['kind'] != 'settled'}


def classify(system: str, label: str, games: int, readiness: dict | None, *, emulator_installed: bool,
             install: dict | None, bios_rows=(), job: dict | None = None, recoverable: bool = False) -> dict:
    """The status of one console and the action that fixes it.

    ``readiness`` is the readiness of one of its games (None when no game file could be checked); ``install`` the
    public emulator install plan; ``bios_rows`` the BIOS check rows; ``job`` its entry from jobs_by_system."""
    item = {'system': system, 'label': label, 'games': int(games or 0), 'status': 'ready', 'message': '',
            'missing_bios': [], 'fix': {'kind': 'none'}}

    def done(status, fix=None, message=''):
        item['status'] = status
        item['message'] = message or MESSAGES[status]
        if fix: item['fix'] = fix
        return item

    if job and job.get('kind') == 'busy':
        item['progress'] = max(0.0, min(100.0, float(job.get('progress') or 0)))
        return done('busy', {'kind': 'downloads', 'job_id': str(job.get('job_id') or '')})
    checks = [check for check in ((readiness or {}).get('checks') or []) if isinstance(check, dict)]
    blocking = [check for check in checks if check.get('blocking')]
    emulator = next((check for check in blocking if check.get('id') == 'emulator'), None)
    bios = next((check for check in blocking if check.get('id') == 'bios'), None)
    if job and job.get('kind') == 'error' and (emulator or bios or not readiness):
        # The console is still not ready after a failed preparation: say so, keep the way to prepare it again.
        base = classify(system, label, games, readiness, emulator_installed=emulator_installed, install=install,
                        bios_rows=bios_rows)
        item.update(base)
        item['error'] = str(job.get('error') or '')[:300]
        if recoverable and job.get('fix') != 'prepare': fix = {'kind': 'retry', 'job_id': str(job.get('job_id') or '')}
        elif (base.get('fix') or {}).get('kind') in ('prepare', 'open_bios'): fix = base['fix']
        else: fix = {'kind': 'open_system'}
        return done('error', fix)
    if emulator is not None:
        if emulator.get('code') == 'platform_without_emulator':
            return done('emulator_unavailable', {'kind': 'open_system'}, str(emulator.get('detail') or '')[:240])
        # Installed but no usable profile (none yet, or the profile's program is gone): auto_configure sets one.
        if emulator_installed:
            item['prepare_action'] = 'configure'
            return done('emulator_unconfigured', {'kind': 'prepare'})
        if install and install.get('allowed'):
            item['emulator'] = str(install.get('name') or install.get('adapter') or '')[:80]
            item['prepare_action'] = 'install'
            return done('emulator_missing', {'kind': 'prepare'})
        return done('emulator_unavailable', {'kind': 'open_system'})
    if bios is not None:
        missing = [str(row.get('filename') or '')[:120] for row in bios_rows or []
                   if isinstance(row, dict) and not row.get('found') and row.get('filename')]
        item['missing_bios'] = missing[:8]
        item['bios_one_suffices'] = any(isinstance(row, dict) and row.get('one_suffices') for row in bios_rows or [])
        return done('bios_missing', {'kind': 'open_bios'})
    if blocking:
        first = blocking[0]
        item['action'] = str(first.get('action') or '')[:240]
        return done('blocked', {'kind': 'open_system'}, str(first.get('detail') or '')[:240])
    if readiness is None:
        return done('blocked', {'kind': 'open_system'}, 'Aucun fichier de jeu de cette console n’a pu être vérifié')
    if readiness.get('state') == 'unverified':
        return done('unverified')
    return done('ready')


def sort_statuses(items: list[dict]) -> list[dict]:
    rank = {status: index for index, status in enumerate(STATUS_ORDER)}
    return sorted(items, key=lambda item: (rank.get(item.get('status'), len(rank)), -int(item.get('games') or 0),
                                           str(item.get('label') or '')))


def summary(items: list[dict]) -> dict:
    ready = sum(1 for item in items if item.get('status') in ('ready', 'unverified'))
    busy = sum(1 for item in items if item.get('status') == 'busy')
    preparable = sum(1 for item in items if (item.get('fix') or {}).get('kind') == 'prepare')
    return {'systems': len(items), 'ready': ready, 'busy': busy, 'attention': len(items) - ready - busy,
            'preparable': preparable}


def plan_steps(items: list[dict], only: str = '') -> list[dict]:
    """The steps « Tout préparer » runs, in the order shown: installs first, then the profiles."""
    steps = []
    for item in items:
        if only and item.get('system') != only: continue
        if (item.get('fix') or {}).get('kind') != 'prepare': continue
        action = item.get('prepare_action') or 'configure'
        steps.append({'system': item['system'], 'label': item.get('label') or item['system'], 'action': action,
                      'emulator': item.get('emulator', '')})
    return sorted(steps, key=lambda step: (step['action'] != 'install', step['label']))


def manual_steps(items: list[dict], only: str = '') -> list[dict]:
    """What ROMDeck cannot do alone, said once per console (the player's files, an emulator to choose)."""
    left = []
    for item in items:
        if only and item.get('system') != only: continue
        if item.get('status') in ('bios_missing', 'blocked', 'emulator_unavailable'):
            left.append({'system': item['system'], 'label': item.get('label') or item['system'],
                         'status': item['status'], 'message': item.get('message', ''),
                         'missing_bios': list(item.get('missing_bios') or [])})
    return left


# Readiness codes a player can only fix by hand, with the place where to do it (the panel and the launch notice).
MANUAL_FIXES = {
    'bios': 'open_bios',
    'emulator': 'open_system',
    'profile': 'open_game',
    'rom': 'open_game',
}


def remaining(readiness: dict) -> list[dict]:
    """Blocking checks left after the automatic repairs, each with what to do and where."""
    left = []
    for check in (readiness or {}).get('checks') or []:
        if not isinstance(check, dict) or not check.get('blocking'): continue
        left.append({'code': str(check.get('code') or check.get('id') or '')[:80],
                     'detail': str(check.get('detail') or '')[:240],
                     'action': str(check.get('action') or '')[:240],
                     'fix': MANUAL_FIXES.get(str(check.get('id') or ''), 'open_game')})
    return left[:8]
