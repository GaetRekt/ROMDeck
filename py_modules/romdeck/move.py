"""Move an installed game to another configured folder, typically on another disk.

Audit item 422/423 (« déplacer un jeu installé d'un disque à l'autre »). Only a game ROMDeck installed itself
(`managed_file`) moves. The copy is written into a hidden staging folder at the destination, checked (size and
SHA-256 of every file), published by rename, then the library row is switched in one transaction; the original
files are removed only after that. A failure before the switch (no space, disk unplugged, cancel) leaves the
original untouched and removes the partial copy when it can. Steam shortcuts start a game by its ROMDeck id, so
they keep working without a change.

What moves with the game, keeping its place under the console's folder:
- a game imported whole (folder with ROMDeck's marker) or a CUE/BIN bundle: its folder;
- a single file: the file and its saves written beside it (mGBA, melonDS…: same name, save extension);
- a multi-disc set: every disc of the set and its `.m3u` playlist, so the playlist stays valid.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil
import stat

from .database import Database
from .discs import playlist_for
from .installer import within
from .scanner import sha256_file
from .systems import SYSTEMS
from .uninstall import bundle_directory, folder_game_directory

SAVE_SIBLINGS = ('.sav', '.srm', '.dsv', '.rtc', '.eep', '.fla', '.mpk', '.sra', '.mcr')
SPACE_MARGIN = 64 * 1024 * 1024
STAGING = '.romdeck-move'


def _resolved(value) -> Path | None:
    try:
        path = Path(str(value or '')).expanduser()
        if not str(value or '').startswith('/'):
            return None
        return path.resolve(strict=True)
    except (OSError, RuntimeError):
        return None


def configured_roots(install_root, rom_roots) -> list[Path]:
    """The folders a game may live in: the install folder and the ROM folders, existing, once each."""
    result = []
    for value in [install_root, *list(rom_roots or [])[:32]]:
        path = _resolved(value)
        if path is not None and path.is_dir() and not path.is_symlink() and path not in result:
            result.append(path)
    return result


def game_root(db: Database, rom_id: str, install_root, rom_roots) -> Path | None:
    """The configured folder holding this game (its row's root when it is configured, else the install folder)."""
    rows = db.query('SELECT root,path FROM roms WHERE id=?', (rom_id,))
    roots = configured_roots(install_root, rom_roots)
    if rows:
        own = _resolved(rows[0]['root'])
        if own is not None and own in roots:
            return own
        try:
            path = Path(rows[0]['path']).resolve(strict=True)
            for root in roots:
                if within(path, root):
                    return root
        except (OSError, RuntimeError):
            pass
    return roots[0] if roots else None


def _set_rows(db: Database, row: dict) -> list[dict]:
    """The rows of a multi-disc set, this one first; just this row for any other game."""
    # The library shows a set by its playlist (« Game.m3u », discs as its members) or by one of its discs.
    playlist = str(row['path']) if str(row['path']).lower().endswith('.m3u') else playlist_for(row['path'])
    if not playlist:
        return [row]
    others = db.query('''SELECT * FROM roms WHERE system=? AND present=1 AND id<>?''', (row['system'], row['id']))
    group = [row] + [other for other in others[:400]
                     if playlist_for(other['path']) == playlist or other['path'] == playlist]
    return group


def _items(rows: list[dict], root: Path) -> tuple[list[Path], list[str]]:
    """Paths to move (files or folders, each once) and blockers."""
    items: list[Path] = []
    blockers: list[str] = []
    for row in rows:
        path = Path(row['path'])
        try:
            resolved = path.resolve(strict=True)
            info = path.lstat()
        except OSError:
            blockers.append('Un fichier du jeu est absent ou inaccessible'); continue
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or not within(resolved, root):
            blockers.append('Un fichier du jeu n’est pas un fichier régulier de son dossier'); continue
        folder = folder_game_directory(resolved, root) or bundle_directory(resolved, root)
        unit = [folder] if folder else [resolved, *[sibling for extension in SAVE_SIBLINGS
                                                   if (sibling := resolved.with_suffix(extension)).is_file()
                                                   and not sibling.is_symlink() and sibling != resolved]]
        for entry in unit:
            if entry not in items:
                items.append(entry)
    playlist = Path(playlist_for(rows[0]['path'])) if playlist_for(rows[0]['path']) else None
    if playlist is not None and playlist.is_file() and not playlist.is_symlink() and playlist not in items:
        items.append(playlist)
    return items, blockers


def _size(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    total = 0
    for current, _dirs, names in os.walk(path, followlinks=False):
        for name in names:
            entry = Path(current) / name
            if not entry.is_symlink():
                total += entry.stat().st_size
    return total


def _token(rows: list[dict], items: list[Path], target: Path) -> str:
    digest = hashlib.sha256()
    for row in rows:
        digest.update(f"{row['id']}|{row['path']}|{row.get('sha256')}|{row.get('managed_file')}\n".encode())
    for item in items:
        try:
            info = item.stat()
            digest.update(f'{item}|{info.st_size}|{info.st_mtime_ns}\n'.encode())
        except OSError:
            digest.update(f'{item}|missing\n'.encode())
    digest.update(str(target).encode())
    return digest.hexdigest()


def preview(db: Database, rom_id: str, install_root, rom_roots, target: str = '') -> dict:
    rows = db.query('SELECT * FROM roms WHERE id=?', (rom_id,))
    if not rows:
        return {'allowed': False, 'reason': 'ROM inconnue', 'targets': []}
    row = rows[0]
    root = game_root(db, rom_id, install_root, rom_roots)
    blockers: list[str] = []
    if not row.get('present'):
        blockers.append('Le fichier de ce jeu est absent')
    if not row.get('managed_file'):
        blockers.append('ROM importée ou antérieure : seul un jeu installé par ROMDeck se déplace')
    if row['system'] not in SYSTEMS:
        blockers.append('Console inconnue')
    if root is None:
        blockers.append('Le dossier du jeu n’est pas un dossier configuré')
    group = _set_rows(db, row) if not blockers else [row]
    if any(not member.get('managed_file') for member in group):
        blockers.append('Un disque du jeu n’a pas été installé par ROMDeck')
    items, problems = _items(group, root) if root is not None and not blockers else ([], [])
    blockers.extend(problems)
    size = sum(_size(item) for item in items) if not blockers else 0
    targets = []
    for candidate in configured_roots(install_root, rom_roots):
        if root is not None and (candidate == root or within(candidate, root) or within(root, candidate)):
            continue
        try:
            free = shutil.disk_usage(candidate).free
        except OSError:
            continue
        writable = os.access(candidate, os.W_OK)
        targets.append({'root': str(candidate), 'free': free, 'writable': writable,
                        'enough': writable and free >= size + SPACE_MARGIN})
    result = {'rom_id': rom_id, 'source_root': str(root) if root else '', 'size': size,
              'games': [member['id'] for member in group], 'files': len(items), 'targets': targets,
              'blockers': list(dict.fromkeys(blockers)), 'allowed': False, 'preview_token': ''}
    if blockers or not target:
        result['allowed'] = not blockers and any(item['enough'] for item in targets)
        if not blockers and not targets:
            result['blockers'] = ['Aucun autre dossier de jeux configuré : en ajouter un dans Paramètres']
        return result
    chosen = next((item for item in targets if item['root'] == str(_resolved(target) or '')), None)
    if chosen is None:
        result['blockers'] = ['Ce dossier n’est pas un autre dossier de jeux configuré']
        return result
    if not chosen['writable']:
        result['blockers'] = ['Ce dossier n’est pas modifiable']
        return result
    if not chosen['enough']:
        result['blockers'] = ['Espace disque insuffisant dans ce dossier']
        return result
    folder = SYSTEMS[row['system']].folder
    source_base = root / folder
    destination_base = Path(chosen['root']) / folder
    for item in items:
        if not within(item, source_base):
            result['blockers'] = ['Un fichier du jeu est hors du dossier de sa console']
            return result
        final = destination_base / item.relative_to(source_base)
        if final.exists() or final.is_symlink():
            result['blockers'] = ['Un fichier de même nom existe déjà dans ce dossier : rien ne sera écrasé']
            return result
    result.update(allowed=True, target=chosen['root'], preview_token=_token(group, items, Path(chosen['root'])))
    return result


def _copy(source: Path, destination: Path, cancel, step) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as reader, destination.open('xb') as writer:
        while True:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Déplacement annulé')
            block = reader.read(4 * 1024 * 1024)
            if not block:
                break
            writer.write(block)
            step(len(block))
        writer.flush()
        os.fsync(writer.fileno())
    shutil.copystat(source, destination, follow_symlinks=False)


def _files(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    found = []
    for current, _dirs, names in os.walk(path, followlinks=False):
        for name in sorted(names):
            entry = Path(current) / name
            if not entry.is_symlink() and entry.is_file():
                found.append(entry)
    return found


def execute(db: Database, rom_id: str, install_root, rom_roots, target: str, token: str, cancel=None, progress=None) -> dict:
    state = preview(db, rom_id, install_root, rom_roots, target)
    if not state['allowed'] or token != state['preview_token']:
        raise ValueError('L’aperçu du déplacement a expiré ; vérifier à nouveau')
    report = progress or (lambda *args: None)
    rows = {row['id']: row for row in db.query('SELECT * FROM roms WHERE id IN (%s)' % ','.join('?' * len(state['games'])),
                                                 tuple(state['games']))}
    source_root = Path(state['source_root'])
    destination_root = Path(state['target'])
    system = rows[rom_id]['system']
    source_base = source_root / SYSTEMS[system].folder
    destination_base = destination_root / SYSTEMS[system].folder
    group = [rows[game] for game in state['games']]
    items, _ = _items(group, source_root)
    destination_base.mkdir(parents=True, exist_ok=True)
    staging = destination_base / STAGING / rom_id
    if staging.is_symlink():
        raise RuntimeError('Le dossier de transit est un lien symbolique')
    if staging.exists():
        shutil.rmtree(staging)  # leftover of an interrupted move of this game: only ROMDeck's own partial copy
    total = max(1, state['size'])
    done = 0

    def step(count: int) -> None:
        nonlocal done
        done += count
        report(5 + 75 * done / total, 'copy', int(100 * done / total), 'Copie du jeu vers le nouveau dossier')

    published: list[Path] = []
    try:
        report(2, 'copy', 0, 'Copie du jeu vers le nouveau dossier')
        pairs = []
        for item in items:
            for source in _files(item):
                relative = source.relative_to(source_base)
                copy = staging / relative
                _copy(source, copy, cancel, step)
                pairs.append((source, copy, relative))
        report(82, 'verify', 0, 'Vérification de la copie (SHA-256)')
        for index, (source, copy, _relative) in enumerate(pairs):
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Déplacement annulé')
            if source.stat().st_size != copy.stat().st_size:
                raise ValueError('La copie n’a pas la taille du fichier d’origine')
            if sha256_file(copy) != sha256_file(source):
                raise ValueError('La copie ne correspond pas au fichier d’origine (SHA-256)')
            report(82 + 8 * (index + 1) / max(1, len(pairs)), 'verify', int(100 * (index + 1) / max(1, len(pairs))),
                   'Vérification de la copie (SHA-256)')
        report(91, 'publish', 0, 'Mise en place dans le nouveau dossier')
        for item in items:
            relative = item.relative_to(source_base)
            final = destination_base / relative
            if final.exists() or final.is_symlink():
                raise FileExistsError('Un fichier de même nom est apparu dans le nouveau dossier')
            final.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staging / relative, final)
            published.append(final)
        with db.transaction() as connection:
            for row in group:
                new_path = destination_base / Path(row['path']).resolve().relative_to(source_base)
                info = new_path.stat()
                changed = connection.execute('''UPDATE roms SET path=?,root=?,mtime_ns=? WHERE id=? AND path=?''',
                                             (str(new_path), str(destination_root), info.st_mtime_ns,
                                              row['id'], row['path'])).rowcount
                if not changed:
                    raise ValueError('La bibliothèque a changé pendant le déplacement')
        shutil.rmtree(staging, ignore_errors=True)  # only the empty folders the published files left
    except BaseException:
        for final in published:  # copies only: the originals are still in place
            try:
                shutil.rmtree(final) if final.is_dir() and not final.is_symlink() else final.unlink(missing_ok=True)
            except OSError:
                pass
        try:
            shutil.rmtree(staging)
        except OSError:
            pass
        raise
    finally:
        try:
            staging.parent.rmdir()  # only when empty
        except OSError:
            pass
    report(95, 'cleanup', 0, 'Retrait des fichiers d’origine')
    kept = []
    for item in items:
        try:
            if item.is_dir() and not item.is_symlink():
                shutil.rmtree(item)
            else:
                item.unlink()
        except OSError:
            kept.append(str(item))
    report(100, 'complete', 100, 'Jeu déplacé')
    return {'ok': True, 'rom_id': rom_id, 'games': state['games'], 'target': str(destination_root),
            'moved_bytes': state['size'], 'kept_originals': kept}
