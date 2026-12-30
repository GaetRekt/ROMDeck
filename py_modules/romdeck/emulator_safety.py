"""Safety around the automatic emulator updates (audit, decision relayed on 08/12/2026: keep them).

What emulator_updates.py installs by itself is kept safe in four ways:

- the previous version (N-1) of a ROMDeck portable emulator stays in ROMDeck's backups (emulator_install keeps one per
  emulator) until the new one has *started successfully once*: a launch through ROMDeck's launcher whose emulator was
  still running RUN_CONFIRM_SECONDS later (the launcher's output keeper writes a ``launch-runs/`` record then; a crash
  or a refusal within that time leaves none). Then the backup is deleted: one previous version at most, none once the
  new one is proven;
- until then « Revenir à la version précédente » puts N-1 back (rollback): the saves are copied first, as for an update,
  and never restored over the player's progress; the version left is held, so the automatic path does not take it
  again (a manual update still can);
- a source without a published digest (emulator_updates.NOTICE_SOURCES: Dolphin, Ryubing, Eden, RetroArch) is only
  applied automatically once its release is UNSIGNED_DELAY_SECONDS old (its publication date when the source gives one,
  otherwise the first time ROMDeck saw it); a manual update takes it at once;
- each update, rollback and confirmation is a history line « Dolphin 2509 → 2512 » (translated by the frontend);
- (25/12/2026) a Flathub emulator's update records the commit it replaced: « Revenir à la version précédente » asks
  Flathub for that exact commit again (``flatpak update --commit``), checks it is the one installed, and holds the
  newer commit so the automatic path does not take it again. It does not wait for a first start (Flatpak keeps no copy
  on the console, nothing has to be deleted) and does not hold back the next automatic update.

The state is one JSON file in ROMDeck's data folder, written atomically. Nothing here downloads anything."""
from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
from pathlib import Path

RUN_CONFIRM_SECONDS = 60
UNSIGNED_DELAY_SECONDS = 48 * 3600
HISTORY_MAX = 40
RUNS_MAX = 200
STATE_NAME = 'emulator-updates.json'
RUN_NAME = re.compile(r'[0-9a-f]{32}\.[0-9]{10,20}\.json')
_lock = threading.RLock()


COMMIT = re.compile(r'[0-9a-f]{64}')


def _empty() -> dict:
    return {'version': 1, 'pending': {}, 'held': {}, 'first_seen': {}, 'flatpak': {}, 'history': []}


def load(base: Path) -> dict:
    path = Path(base) / STATE_NAME
    try:
        if path.is_symlink():
            return _empty()
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return _empty()
    state = _empty()
    if isinstance(data, dict):
        for key in ('pending', 'held', 'first_seen', 'flatpak'):
            if isinstance(data.get(key), dict):
                state[key] = data[key]
        if isinstance(data.get('history'), list):
            state['history'] = [row for row in data['history'] if isinstance(row, dict)][-HISTORY_MAX:]
    return state


def save(base: Path, state: dict) -> None:
    path = Path(base) / STATE_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name('.' + STATE_NAME + '.tmp')
    state['history'] = state.get('history', [])[-HISTORY_MAX:]
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
        json.dump(state, stream, ensure_ascii=False)
        stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)


def _history(state: dict, kind: str, adapter: str, label: str, before: str, after: str, now: float, auto=False):
    state.setdefault('history', []).append({'kind': kind, 'adapter': adapter, 'label': label, 'from': before,
                                            'to': after, 'at': int(now), 'auto': bool(auto)})


def backups_root(home: Path) -> Path:
    return Path(home).resolve() / 'homebrew/data/ROMDeck/backups/emulators'


def _backup_ok(home: Path, path: str, label: str, kind: str) -> Path | None:
    """A backup emulator_install made for this emulator (« <time>-<label>-<digest>.AppDir|AppImage »), nothing else."""
    if not path:
        return None
    candidate = Path(path)
    root = backups_root(home)
    if (candidate.parent != root or candidate.is_symlink() or root.is_symlink()
            or not re.fullmatch(r'[0-9]+-' + re.escape(label) + r'-[0-9a-f]{12}\.' + kind, candidate.name)):
        return None
    if kind == 'AppDir' and not candidate.is_dir():
        return None
    if kind == 'AppImage' and not candidate.is_file():
        return None
    return candidate


def record_update(base: Path, done: dict, label: str, automatic: bool, now: float | None = None) -> dict:
    """After an update applied by emulators_update_all: a history line, and for a portable build whose previous version
    was kept, the pending entry that holds it until the new version has started once."""
    now = time.time() if now is None else now
    adapter = str(done.get('adapter') or '')
    before, after = str(done.get('previous') or ''), str(done.get('version') or '')
    with _lock:
        state = load(base)
        _history(state, 'update', adapter, label, before, after, now, automatic)
        state.get('held', {}).pop(adapter, None)
        runtime = done.get('runtime') if isinstance(done.get('runtime'), dict) else {}
        appdir_backup = str(runtime.get('previous_runtime_backup') or '')
        if done.get('kind') == 'portable' and appdir_backup:
            state['pending'][adapter] = {
                'adapter': adapter, 'label': label, 'from': before, 'to': after, 'at': int(now), 'auto': bool(automatic),
                'sha256': str(done.get('sha256') or ''), 'previous_sha256': str(done.get('previous_sha256') or ''),
                'appdir_backup': appdir_backup, 'image_backup': str(done.get('image_backup') or ''),
                'save_snapshot': str((done.get('save_snapshot') or {}).get('name') or '')
                if isinstance(done.get('save_snapshot'), dict) else ''}
        else:
            state['pending'].pop(adapter, None)
        state.setdefault('flatpak', {}).pop(adapter, None)
        previous_commit, installed_commit = str(done.get('previous_commit') or ''), str(done.get('installed_commit') or '')
        if (done.get('kind') == 'flatpak' and COMMIT.fullmatch(previous_commit) and COMMIT.fullmatch(installed_commit)
                and previous_commit != installed_commit and done.get('app_id')):
            state['flatpak'][adapter] = {'adapter': adapter, 'label': label, 'app_id': str(done['app_id']),
                                         'from': before, 'to': after, 'from_commit': previous_commit,
                                         'to_commit': installed_commit, 'at': int(now), 'auto': bool(automatic)}
        save(base, state)
        return state


# --- Automatic path: what may be installed without the player --------------------------------------------------------

def automatic_rows(base: Path, rows: list[dict], now: float | None = None) -> tuple[list[dict], list[dict]]:
    """Split check() rows the automatic path may apply from those it leaves for now (with the reason).

    Left: an emulator whose last update has not started once yet (its N-1 is the only proven version), a version the
    player rolled back from, a release without a published digest younger than UNSIGNED_DELAY_SECONDS."""
    now = time.time() if now is None else now
    allowed, deferred = [], []
    with _lock:
        state = load(base)
        changed = False
        for row in rows:
            adapter = str(row.get('adapter') or '')
            latest = str(row.get('latest_version') or '')
            if row.get('kind') == 'flatpak':
                # A Flathub row has no version to compare before installing: it is held by the commit rolled back from.
                latest = str((row.get('_plan') or {}).get('latest_commit') or '')
            if adapter in state['pending']:
                deferred.append({'adapter': adapter, 'reason': 'En attente d’un premier lancement réussi de la version installée'})
                continue
            if latest and state['held'].get(adapter) == latest:
                shown = str(row.get('latest_version') or '') or latest[:12]
                deferred.append({'adapter': adapter, 'reason': f'Version {shown} écartée après un retour arrière : mise à jour manuelle seulement'})
                continue
            release = row.get('_unsigned')
            if isinstance(release, dict):
                seen = state['first_seen'].setdefault(adapter, {})
                if latest and latest not in seen:
                    # One version remembered per emulator: the newest seen.
                    state['first_seen'][adapter] = seen = {latest: int(now)}
                    changed = True
                published = int(release.get('published') or 0)
                since = published if published > 0 else int(seen.get(latest) or now)
                ready_at = since + UNSIGNED_DELAY_SECONDS
                if now < ready_at:
                    deferred.append({'adapter': adapter, 'ready_at': ready_at,
                                     'reason': 'Version sans empreinte publiée depuis moins de 48 h : installée automatiquement plus tard'})
                    continue
            allowed.append(row)
        if changed:
            save(base, state)
    return allowed, deferred


# --- « Started successfully once » -------------------------------------------------------------------------------------

def _owner_of(path: str, home: Path) -> str:
    """The portable adapter whose AppDir or image holds this executable ('' for any other emulator)."""
    from .emulator_install import PORTABLE_APPS
    try:
        resolved = Path(path).resolve()
    except (OSError, RuntimeError):
        return ''
    applications = Path(home).resolve() / 'Applications'
    for adapter, manifest in PORTABLE_APPS.items():
        appdir = applications / manifest['appdir']
        image = applications / manifest['filename']
        if resolved == image or resolved == appdir or appdir in resolved.parents:
            return adapter
    return ''


def confirm_runs(base: Path, home: Path, now: float | None = None) -> list[str]:
    """Read the launcher's run records: a pending update whose emulator ran RUN_CONFIRM_SECONDS after an update is
    confirmed, its kept previous version deleted. Records are removed once read. The adapters confirmed."""
    now = time.time() if now is None else now
    folder = Path(base) / 'launch-runs'
    try:
        names = sorted(os.listdir(folder)) if folder.is_dir() and not folder.is_symlink() else []
    except OSError:
        names = []
    if not names:
        return []
    runs = []
    for name in names[:RUNS_MAX]:
        path = folder / name
        if RUN_NAME.fullmatch(name) and not path.is_symlink():
            try:
                data = json.loads(path.read_text(encoding='utf-8'))
                if isinstance(data, dict) and float(data.get('seconds') or 0) >= RUN_CONFIRM_SECONDS:
                    runs.append((float(data.get('started') or 0), str(data.get('emulator') or '')))
            except (OSError, ValueError, TypeError):
                pass
        try: path.unlink()
        except OSError: pass
    confirmed = []
    with _lock:
        state = load(base)
        for adapter, entry in list(state['pending'].items()):
            if any(started >= float(entry.get('at') or 0) - 5 and _owner_of(emulator, home) == adapter
                   for started, emulator in runs):
                _discard_backups(home, entry)
                del state['pending'][adapter]
                _history(state, 'confirmed', adapter, str(entry.get('label') or adapter), str(entry.get('from') or ''),
                         str(entry.get('to') or ''), now, entry.get('auto'))
                confirmed.append(adapter)
        if confirmed:
            save(base, state)
    return confirmed


def _discard_backups(home: Path, entry: dict) -> None:
    label = str(entry.get('label') or '')
    for key, kind in (('appdir_backup', 'AppDir'), ('image_backup', 'AppImage')):
        path = _backup_ok(home, str(entry.get(key) or ''), label, kind)
        try:
            if path is not None and path.is_dir():
                shutil.rmtree(path)
            elif path is not None:
                path.unlink()
        except OSError:
            pass


# --- Rollback ----------------------------------------------------------------------------------------------------------

def _flatpak_commit(app_id: str, home: Path) -> str:
    from .emulator_install import _flatpak_binary, _value
    flatpak = _flatpak_binary()
    if not flatpak:
        return ''
    try:
        return _value([flatpak, '--user', 'info', '--show-commit', app_id], Path(home))
    except OSError:
        return ''


def flatpak_rollback_check(base: Path, home: Path, adapter: str, installed: str | None = None) -> dict:
    """The Flathub commit a rollback of this emulator would put back, or why it cannot."""
    from .emulator_install import FLATPAK_APPS
    entry = load(base)['flatpak'].get(adapter)
    if not isinstance(entry, dict) or str(entry.get('app_id') or '') not in FLATPAK_APPS.get(adapter, ()):
        return {'allowed': False, 'reason': 'Aucune version précédente gardée pour cet émulateur'}
    if not COMMIT.fullmatch(str(entry.get('from_commit') or '')):
        return {'allowed': False, 'reason': 'Aucune version précédente gardée pour cet émulateur'}
    installed = _flatpak_commit(entry['app_id'], home) if installed is None else installed
    if installed != entry.get('to_commit'):
        return {'allowed': False, 'reason': 'La version installée a changé depuis la mise à jour'}
    return {'allowed': True, 'entry': entry, 'kind': 'flatpak'}


def rollback_check(base: Path, home: Path, adapter: str) -> dict:
    """What a rollback of this emulator would put back, or why it cannot ({'allowed': False, 'reason': …})."""
    from .emulator_install import PORTABLE_APPS
    from .emulator_updates import installed_version
    if adapter not in load(base)['pending'] and adapter in load(base)['flatpak']:
        return flatpak_rollback_check(base, home, adapter)
    entry = load(base)['pending'].get(adapter)
    if not isinstance(entry, dict) or adapter not in PORTABLE_APPS:
        return {'allowed': False, 'reason': 'Aucune version précédente gardée pour cet émulateur'}
    label = PORTABLE_APPS[adapter]['label']
    current = installed_version(home, adapter)
    if current is None or current['sha256'] != entry.get('sha256'):
        return {'allowed': False, 'reason': 'La version installée a changé depuis la mise à jour'}
    appdir = _backup_ok(home, str(entry.get('appdir_backup') or ''), label, 'AppDir')
    from .emulator_install import romdeck_appdir_sha
    if appdir is None or romdeck_appdir_sha(appdir, PORTABLE_APPS[adapter]['frontend']) != entry.get('previous_sha256'):
        return {'allowed': False, 'reason': 'Version précédente introuvable dans les sauvegardes de ROMDeck'}
    image = None
    if entry.get('image_backup'):
        image = _backup_ok(home, str(entry.get('image_backup')), label, 'AppImage')
        if image is None:
            return {'allowed': False, 'reason': 'Version précédente introuvable dans les sauvegardes de ROMDeck'}
    return {'allowed': True, 'entry': entry, 'appdir_backup': appdir, 'image_backup': image}


def rollback(base: Path, home: Path, adapter: str, cancel, progress, now: float | None = None) -> dict:
    """Put the kept previous version back in place of the new one, atomically per file: the new AppDir and image are
    moved aside, the backups moved in, checked, and only then is the new version deleted. Any failure puts everything
    back as it was. Saves are the caller's (copied first); this never touches them."""
    from .emulator_install import PORTABLE_APPS, _portable_target, _sha256, romdeck_appdir_sha
    with _lock:
        check = rollback_check(base, home, adapter)
        if not check['allowed']:
            raise ValueError(check['reason'])
        if check.get('kind') == 'flatpak':
            return _flatpak_rollback(base, home, adapter, check['entry'], cancel, progress, now)
        entry, appdir_backup, image_backup = check['entry'], check['appdir_backup'], check['image_backup']
        manifest = PORTABLE_APPS[adapter]
        appdir = Path(home).resolve() / 'Applications' / manifest['appdir']
        target = _portable_target(Path(home), manifest)
        progress(20, 'emulator-rollback', 20, f"Vérification de {manifest['label']} {entry.get('from') or ''}")
        if image_backup is not None and _sha256(image_backup) != entry.get('previous_sha256'):
            raise ValueError('Version précédente introuvable dans les sauvegardes de ROMDeck')
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Cancelled')
        aside_dir = appdir.with_name(f'.romdeck-rollback-{adapter}.AppDir')
        aside_image = target.with_name(f'.romdeck-rollback-{adapter}.image')
        for leftover in (aside_dir, aside_image):
            if leftover.exists() or leftover.is_symlink():
                raise FileExistsError('Un retour arrière précédent n’est pas terminé ; vérifier avant de reprendre')
        moves = []
        progress(60, 'emulator-rollback', 60, f"Retour à {manifest['label']} {entry.get('from') or ''}")
        try:
            os.replace(appdir, aside_dir); moves.append((aside_dir, appdir))
            os.replace(appdir_backup, appdir); moves.append((appdir, appdir_backup))
            if image_backup is not None:
                if target.exists() or target.is_symlink():
                    os.replace(target, aside_image); moves.append((aside_image, target))
                os.replace(image_backup, target); moves.append((target, image_backup))
            if romdeck_appdir_sha(appdir, manifest['frontend']) != entry.get('previous_sha256'):
                raise RuntimeError('La version précédente n’a pas passé la vérification finale')
        except BaseException:
            for source, destination in reversed(moves):
                try: os.replace(source, destination)
                except OSError: pass
            raise
        if aside_dir.is_dir() and not aside_dir.is_symlink():
            shutil.rmtree(aside_dir, ignore_errors=True)
        aside_image.unlink(missing_ok=True)
        now = time.time() if now is None else now
        state = load(base)
        state['pending'].pop(adapter, None)
        if entry.get('to'):
            state['held'][adapter] = str(entry['to'])
        _history(state, 'rollback', adapter, manifest['label'], str(entry.get('to') or ''), str(entry.get('from') or ''), now)
        save(base, state)
    return {'adapter': adapter, 'label': manifest['label'], 'from': entry.get('to') or '', 'to': entry.get('from') or ''}


def _flatpak_rollback(base: Path, home: Path, adapter: str, entry: dict, cancel, progress, now: float | None) -> dict:
    """Ask Flathub for the commit the last update replaced; a failure leaves the installed commit as it was (Flatpak
    deploys a commit atomically). The newer commit is held for the automatic path."""
    from .emulator_install import _flatpak_binary, _run_cancelable, flatpak_update_command
    flatpak = _flatpak_binary()
    if not flatpak:
        raise ValueError("Flatpak n'est pas installé sur ce système.")
    label = str(entry.get('label') or adapter)
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Cancelled')
    progress(30, 'emulator-rollback', 20, f"Retour à {label} {entry.get('from') or ''} depuis Flathub")
    _run_cancelable(flatpak_update_command(flatpak, str(entry['app_id']), str(entry['from_commit'])), Path(home), cancel)
    if _flatpak_commit(str(entry['app_id']), home) != entry['from_commit']:
        raise RuntimeError("Flatpak n'a pas confirmé le commit attendu")
    now = time.time() if now is None else now
    state = load(base)
    state['flatpak'].pop(adapter, None)
    state['held'][adapter] = str(entry.get('to_commit') or '')
    _history(state, 'rollback', adapter, label, str(entry.get('to') or ''), str(entry.get('from') or ''), now)
    save(base, state)
    return {'adapter': adapter, 'label': label, 'from': entry.get('to') or '', 'to': entry.get('from') or '',
            'kind': 'flatpak', 'app_id': str(entry['app_id'])}


def status(base: Path, home: Path) -> dict:
    """What the Settings show: emulators waiting for their first successful start (with « Revenir à la version
    précédente »), the versions left after a rollback, the last history lines (newest first)."""
    state = load(base)
    pending = []
    for adapter, entry in state['pending'].items():
        check = rollback_check(base, home, adapter)
        pending.append({'adapter': adapter, 'label': str(entry.get('label') or adapter), 'from': str(entry.get('from') or ''),
                        'to': str(entry.get('to') or ''), 'at': int(entry.get('at') or 0), 'auto': bool(entry.get('auto')),
                        'save_snapshot': str(entry.get('save_snapshot') or ''), 'can_rollback': bool(check['allowed']),
                        'reason': '' if check['allowed'] else check['reason'], 'kind': 'portable'})
    for adapter, entry in state['flatpak'].items():
        if adapter in state['pending'] or not isinstance(entry, dict):
            continue
        check = flatpak_rollback_check(base, home, adapter)
        if not check['allowed']:
            continue  # updated again or changed by hand since: nothing to offer
        pending.append({'adapter': adapter, 'label': str(entry.get('label') or adapter), 'from': str(entry.get('from') or ''),
                        'to': str(entry.get('to') or ''), 'at': int(entry.get('at') or 0), 'auto': bool(entry.get('auto')),
                        'save_snapshot': '', 'can_rollback': True, 'reason': '', 'kind': 'flatpak'})
    return {'pending': sorted(pending, key=lambda row: row['label'].lower()),
            'held': {str(key): str(value) for key, value in state['held'].items()},
            'history': list(reversed(state['history'][-10:])), 'confirm_seconds': RUN_CONFIRM_SECONDS,
            'unsigned_delay_hours': UNSIGNED_DELAY_SECONDS // 3600}
