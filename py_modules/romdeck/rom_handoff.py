"""21/12/2026: a ROM the player owns, found for another plugin and placed where its consumer expects it.

Another plugin (a native PC port installed by the console's store, lot G5) asks for a ROM of a console, or for the ROM with a
given digest. ROMDeck lists the matching files of its library; once the player has confirmed one on ROMDeck's own sheet, the
file is placed at the name and in the folder the consumer expects:

- a symbolic link when the destination is on the same disk as the ROM and the consumer accepts links;
- a copy only when a link cannot work (another disk), when the consumer refuses links, or when it asks for the big-endian N64
  order (.z64) and the file is in another order (the copy is converted, the original never is);
- the original is never moved, renamed, rewritten or deleted.

The destination is checked strictly: an absolute folder given by the caller (`root`), that exists, inside the user's home or
on a mounted drive, never a system folder, the home itself or a library folder of ROMDeck; `folder` and `file_name` are
plain relative names (no « .. », no absolute path, no hidden name), and the final folder, links resolved, stays inside
`root`. An existing file is never overwritten: the same content (or a link to the same ROM) is reported as already there,
anything else is refused. Expected failures come back as ``{'status': 'refused', 'error': <code>, 'message': <text>}``.
No network access.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import threading
import uuid
import zlib
from pathlib import Path

from .scanner import _big_endian, n64_order

VERSION = 1
MAX_CANDIDATES = 20
# A digest other than the recorded SHA-256 is computed on the files of one console only, and only for files small enough to
# read quickly (every cartridge console fits; disc images do not).
HASH_SCAN_FILES = 64
HASH_SCAN_BYTES = 512 * 1024 * 1024
COPY_MARGIN = 64 * 1024 * 1024
MAX_FOLDER_PARTS = 8
DIGEST_LENGTHS = {64: 'sha256', 40: 'sha1', 32: 'md5', 8: 'crc32'}
_SYSTEM = re.compile(r'[a-z0-9_]{1,32}')
_HEX = re.compile(r'[0-9a-f]+')
_MOUNT_CONTAINERS = ('/mnt', '/media', '/run/media')
_SYSTEM_PREFIXES = ('/usr', '/bin', '/sbin', '/lib', '/lib64', '/etc', '/proc', '/sys', '/dev', '/boot', '/opt', '/srv',
                    '/var/lib', '/var/cache', '/var/log', '/var/tmp', '/tmp', '/root', '/snap', '/nix', '/app')
# Names a desktop, a service manager or a shell would act on by themselves: never written, whatever the folder.
_REFUSED_SUFFIXES = ('.desktop', '.service', '.timer', '.socket', '.sh', '.so', '.bashrc', '.profile', '.rules')

MESSAGES = {
    'request': 'Indiquez une console ou une empreinte',
    'system': 'Console inconnue',
    'digest': 'Empreinte invalide (SHA-256, SHA-1, MD5 ou CRC32 en hexadécimal)',
    'digest_needs_system': 'Une empreinte autre que SHA-256 demande aussi la console',
    'rom': 'Ce jeu n’est plus dans la bibliothèque',
    'rom_file': 'Ce jeu n’est pas un fichier unique : il ne peut pas être déposé',
    'root': 'Dossier de destination refusé',
    'root_missing': 'Le dossier de destination n’existe pas',
    'outside': 'Le dossier de destination doit être dans le dossier personnel ou sur un disque monté',
    'library': 'Le dossier de destination est un dossier de la bibliothèque',
    'name': 'Nom de fichier refusé',
    'folder': 'Sous-dossier refusé',
    'escape': 'Le sous-dossier sort du dossier de destination',
    'exists_different': 'Un autre fichier porte déjà ce nom : il n’est pas remplacé',
    'no_space': 'Pas assez de place sur le disque de destination',
    'order': 'Ordre d’octets demandé inconnu',
    'copy_failed': 'La copie n’a pas pu être vérifiée',
    'io': 'Le fichier n’a pas pu être déposé',
}


class Refused(ValueError):
    def __init__(self, code: str, detail: str = ''):
        super().__init__(MESSAGES.get(code, code) + (f' : {detail}' if detail else ''))
        self.code = code


def refused(error: Refused) -> dict:
    return {'version': VERSION, 'status': 'refused', 'error': error.code, 'message': str(error)}


def parse_digest(text: str) -> tuple[str, str]:
    """« sha1:abcd… » or a bare hexadecimal digest (kind from its length) → (kind, lower-case value); ('', '') if empty."""
    value = str(text or '').strip().lower()
    if not value:
        return '', ''
    kind = ''
    if ':' in value:
        kind, value = value.split(':', 1)
        kind = kind.strip().replace('-', '')
    value = value.strip()
    expected = DIGEST_LENGTHS.get(len(value))
    if not expected or not _HEX.fullmatch(value) or (kind and kind != expected):
        raise Refused('digest')
    return expected, value


_digest_cache: dict[tuple, dict] = {}
_digest_lock = threading.Lock()


def file_digests(path: Path) -> dict:
    """SHA-256, SHA-1, MD5 and CRC32 of a file, an N64 ROM in big-endian order (the order No-Intro and the ports list).

    Kept in memory by path, size and modification time."""
    info = os.stat(path)
    key = (str(path), info.st_size, info.st_mtime_ns)
    with _digest_lock:
        if key in _digest_cache:
            return _digest_cache[key]
    order = n64_order(path)
    sha256, sha1, md5, crc = hashlib.sha256(), hashlib.sha1(), hashlib.md5(), 0
    with open(path, 'rb') as stream:
        while chunk := stream.read(1024 * 1024):
            if order and order != 'z64' and len(chunk) % 4 == 0:
                chunk = _big_endian(chunk, order)
            sha256.update(chunk); sha1.update(chunk); md5.update(chunk); crc = zlib.crc32(chunk, crc)
    value = {'sha256': sha256.hexdigest(), 'sha1': sha1.hexdigest(), 'md5': md5.hexdigest(),
             'crc32': f'{crc & 0xffffffff:08x}', 'order': order}
    with _digest_lock:
        if len(_digest_cache) > 512:
            _digest_cache.clear()
        _digest_cache[key] = value
    return value


def _candidate(row: dict, match: str, kind: str = '') -> dict:
    path = Path(row['path'])
    return {'rom_id': row['id'], 'title': row['title'], 'system': row['system'] or '', 'file_name': path.name,
            'size': int(row['size'] or 0), 'n64_order': n64_order(path) if row['system'] == 'n64' else '',
            'match': match, 'digest_kind': kind}


def find(db, system: str = '', digest: str = '', known_systems=None) -> dict:
    """The owned ROMs of a console, or the one(s) with a digest. Never returns a path of the player's disk."""
    system = str(system or '').strip().lower()
    try:
        kind, value = parse_digest(digest)
        if not system and not kind:
            raise Refused('request')
        if system and (not _SYSTEM.fullmatch(system) or (known_systems is not None and system not in known_systems)):
            raise Refused('system')
        if kind and kind != 'sha256' and not system:
            raise Refused('digest_needs_system')
    except Refused as error:
        return refused(error)
    sql = 'SELECT id,path,system,title,size,sha256 FROM roms WHERE present=1 AND excluded_at=0'
    args: tuple = ()
    if system:
        sql += ' AND system=?'; args = (system,)
    if kind == 'sha256':
        sql += ' AND (sha256=? OR sha256 IS NULL OR sha256=\'\')'; args = (*args, value)
    rows = db.query(sql + ' ORDER BY title COLLATE NOCASE LIMIT 2000', args)
    candidates, folders, scanned, truncated = [], 0, 0, False
    for row in rows:
        path = Path(row['path'])
        if not path.is_file():
            folders += 1
            continue
        if not kind:
            candidates.append(_candidate(row, 'system'))
        elif kind == 'sha256' and row['sha256'] == value:
            candidates.append(_candidate(row, 'digest', kind))
        else:
            # No recorded SHA-256 (a large file), or another kind of digest: computed on this console's small files only.
            if not system or int(row['size'] or 0) > HASH_SCAN_BYTES:
                continue
            if scanned >= HASH_SCAN_FILES:
                truncated = True
                continue
            scanned += 1
            try:
                if file_digests(path)[kind] == value:
                    candidates.append(_candidate(row, 'digest', kind))
            except OSError:
                continue
        if len(candidates) >= MAX_CANDIDATES:
            truncated = True
            break
    return {'version': VERSION, 'status': 'ok', 'system': system, 'digest': f'{kind}:{value}' if kind else '',
            'candidates': candidates, 'truncated': truncated, 'skipped_folders': folders}


def _canonical(value: str) -> str:
    for real, alias in (('/var/home', '/home'), ('/var/mnt', '/mnt')):
        if value == real or value.startswith(real + '/'):
            return alias + value[len(real):]
    return value


def _inside(child: str, parent: str) -> bool:
    return child == parent or child.startswith(parent.rstrip('/') + '/')


def _on_mounted_drive(path: str) -> bool:
    for container in _MOUNT_CONTAINERS:
        if not path.startswith(container + '/'):
            continue
        ancestor = Path(path)
        while str(ancestor) != container and str(ancestor) != '/':
            try:
                if os.path.ismount(ancestor):
                    return True
            except OSError:
                return False
            ancestor = ancestor.parent
    return False


def _check_name(file_name: str) -> str:
    name = str(file_name or '')
    if (not name or name in ('.', '..') or '/' in name or '\\' in name or name.startswith('.') or name.startswith('-')
            or any(ord(c) < 32 or ord(c) == 127 for c in name) or len(name.encode('utf-8')) > 255
            or name.lower().endswith(_REFUSED_SUFFIXES) or name != name.strip()):
        raise Refused('name')
    return name


def _check_folder(folder: str) -> list[str]:
    value = str(folder or '').strip()
    if not value:
        return []
    if value.startswith('/') or '\\' in value:
        raise Refused('folder')
    parts = [part for part in value.split('/') if part != '']
    if len(parts) > MAX_FOLDER_PARTS:
        raise Refused('folder')
    for part in parts:
        if (part in ('.', '..') or part.startswith('.') or len(part.encode('utf-8')) > 255
                or any(ord(c) < 32 or ord(c) == 127 for c in part)):
            raise Refused('folder')
    return parts


def check_destination(root: str, folder: str, file_name: str, home: Path, library_roots=()) -> tuple[Path, Path, list[str]]:
    """(resolved root, final file path, folder parts still to create) or Refused. Creates nothing."""
    raw = str(root or '')
    if not raw or not raw.startswith('/') or '\x00' in raw:
        raise Refused('root')
    name = _check_name(file_name)
    parts = _check_folder(folder)
    resolved = os.path.realpath(raw)
    if not os.path.isdir(resolved):
        raise Refused('root_missing')
    canonical = _canonical(resolved)
    home_real = _canonical(os.path.realpath(str(home)))
    if canonical in ('/', home_real, '/home', '/mnt', '/media', '/run/media'):
        raise Refused('root')
    if not _inside(canonical, home_real):
        if any(_inside(canonical, prefix) for prefix in _SYSTEM_PREFIXES):
            raise Refused('root')
        if not _on_mounted_drive(canonical):
            raise Refused('outside')
    for library in library_roots or ():
        if not library:
            continue
        library_real = _canonical(os.path.realpath(str(Path(library).expanduser())))
        if _inside(canonical, library_real) or _inside(library_real, canonical):
            raise Refused('library')
    # Walk the folder: every existing part must be a real folder inside the root once links are resolved.
    current = Path(resolved)
    missing: list[str] = []
    for index, part in enumerate(parts):
        candidate = current / part
        if os.path.lexists(candidate):
            real = os.path.realpath(candidate)
            if not os.path.isdir(real) or not _inside(real, resolved):
                raise Refused('escape')
            current = Path(real)
        else:
            missing = parts[index:]
            current = candidate
            for rest in parts[index + 1:]:
                current = current / rest
            break
    target = current / name
    if not missing and os.path.lexists(target) and not os.path.islink(target) and not os.path.isfile(target):
        raise Refused('exists_different')
    return Path(resolved), target, missing


def _same_content(target: Path, original: Path, size: int) -> bool:
    try:
        if os.path.samefile(target, original):
            return True
        if os.path.getsize(target) != size:
            return False
        return _sha256(target) == _sha256(original)
    except OSError:
        return False


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _device(path) -> int:
    return os.stat(path).st_dev


def _rom_file(db, rom_id: str) -> tuple[dict, Path]:
    rows = db.query('SELECT id,path,system,title,size FROM roms WHERE id=? AND present=1 AND excluded_at=0', (rom_id,))
    if not rows:
        raise Refused('rom')
    path = Path(rows[0]['path'])
    try:
        info = os.stat(path)
    except OSError:
        raise Refused('rom') from None
    if not stat.S_ISREG(info.st_mode):
        raise Refused('rom_file')
    return rows[0], Path(os.path.realpath(path))


def plan(db, rom_id: str, root: str, folder: str, file_name: str, home: Path, library_roots=(), allow_link: bool = True,
         wanted_order: str = '') -> dict:
    """What placing would do, without doing it: method 'link', 'copy' or 'copy_converted', or 'already'."""
    wanted_order = str(wanted_order or '').strip().lower()
    if wanted_order not in ('', 'z64'):
        raise Refused('order')
    row, original = _rom_file(db, rom_id)
    resolved, target, missing = check_destination(root, folder, file_name, home, library_roots)
    size = os.path.getsize(original)
    order = n64_order(original) if row['system'] == 'n64' else ''
    convert = bool(wanted_order and order and order != wanted_order)
    existing = os.path.lexists(target)
    if existing:
        if os.path.islink(target):
            if os.path.realpath(target) == str(original) and not convert:
                return _plan(row, target, 'already', 'link', size, order, wanted_order)
            raise Refused('exists_different')
        if not convert and _same_content(target, original, size):
            return _plan(row, target, 'already', 'copy', size, order, wanted_order)
        if convert:
            try:
                same = file_digests(target)['sha256'] == file_digests(original)['sha256'] and n64_order(target) == wanted_order
            except OSError:
                same = False
            if same:
                return _plan(row, target, 'already', 'copy_converted', size, order, wanted_order)
        raise Refused('exists_different')
    if _inside(str(target), str(original)) or str(target) == str(original):
        raise Refused('exists_different')
    # The device of the folder that will hold the file: its nearest existing ancestor.
    holder = target.parent
    while not os.path.isdir(holder):
        holder = holder.parent
    same_disk = _device(holder) == _device(original)
    if convert:
        method = 'copy_converted'
    elif allow_link and same_disk:
        method = 'link'
    else:
        method = 'copy'
    if method != 'link' and shutil.disk_usage(holder).free < size + COPY_MARGIN:
        raise Refused('no_space')
    result = _plan(row, target, 'ready', method, size, order, wanted_order)
    result['create_folders'] = len(missing)
    result['same_disk'] = same_disk
    return result


def _plan(row: dict, target: Path, status: str, method: str, size: int, order: str, wanted: str) -> dict:
    return {'version': VERSION, 'status': status, 'method': method, 'rom_id': row['id'], 'title': row['title'],
            'system': row['system'] or '', 'path': str(target), 'file_name': target.name, 'size': size,
            'n64_order': (wanted if method == 'copy_converted' else order)}


def _make_folders(resolved: Path, target: Path) -> None:
    parent = target.parent
    parent.mkdir(parents=True, exist_ok=True)
    if not _inside(os.path.realpath(parent), str(resolved)):
        raise Refused('escape')


def place(db, rom_id: str, root: str, folder: str, file_name: str, home: Path, library_roots=(), allow_link: bool = True,
          wanted_order: str = '') -> dict:
    """Places the ROM as planned. The original is only ever read."""
    planned = plan(db, rom_id, root, folder, file_name, home, library_roots, allow_link, wanted_order)
    if planned['status'] == 'already':
        return planned
    _row, original = _rom_file(db, rom_id)
    resolved, target, _missing = check_destination(root, folder, file_name, home, library_roots)
    _make_folders(resolved, target)
    try:
        if planned['method'] == 'link':
            try:
                os.symlink(str(original), str(target))
            except FileExistsError:
                raise Refused('exists_different') from None
        else:
            _copy(original, target, planned['method'] == 'copy_converted')
    except Refused:
        raise
    except OSError as error:
        raise Refused('io', error.strerror or '') from None
    return {**planned, 'status': 'placed'}


def _copy(original: Path, target: Path, convert: bool) -> None:
    order = n64_order(original) if convert else ''
    temporary = target.parent / f'.{target.name}.{uuid.uuid4().hex[:8]}.part'
    written = hashlib.sha256()
    try:
        with open(original, 'rb') as source, open(temporary, 'xb') as out:
            while chunk := source.read(1024 * 1024):
                if order and order != 'z64' and len(chunk) % 4 == 0:
                    chunk = _big_endian(chunk, order)
                out.write(chunk); written.update(chunk)
            out.flush(); os.fsync(out.fileno())
        os.chmod(temporary, 0o644)
        if _sha256(temporary) != written.hexdigest():
            raise Refused('copy_failed')
        try:
            os.link(temporary, target)          # fails if the name was taken meanwhile: never overwrites
        except FileExistsError:
            raise Refused('exists_different') from None
        except OSError:
            # A file system without hard links (exFAT, FAT): last check, then rename.
            if os.path.lexists(target):
                raise Refused('exists_different') from None
            os.rename(temporary, target)
    finally:
        try:
            os.unlink(temporary)
        except OSError:
            pass
