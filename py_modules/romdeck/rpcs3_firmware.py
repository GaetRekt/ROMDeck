"""PS3 system software for RPCS3: the player's own PS3UPDAT.PUP, installed by RPCS3 itself.

ROMDeck never downloads this file and names no source for it (owner decision of 16/11/2026): the player copies it into a BIOS folder, ROMDeck reads its header and
version, then asks RPCS3 to install it with ``--installfw``.

Test machine, 13/11/2026: the RPCS3 Flatpak refuses ``--headless``; ``--no-gui
--installfw`` writes 4.93 into ``dev_flash`` (142 SPRX modules) and then leaves an error dialog
open. The job therefore judges the result on the files, not on the exit code: it waits until
``dev_flash`` holds the package's version and stops growing, then stops the RPCS3 it started.
A firmware already in ``dev_flash`` is moved aside first and put back if the install fails;
nothing is deleted.
"""
from __future__ import annotations

import os
import re
import struct
import time
from pathlib import Path

PUP_NAME = 'PS3UPDAT.PUP'
PUP_MAGIC = b'SCEUF\x00\x00\x00'
# 4.93 is 206 197 916 bytes; older and newer system updates stay well inside these bounds.
PUP_SIZE = (100*1024**2, 400*1024**2)
# Entry 0x100 of a PS3 update package is version.txt (« 4.93 »).
PUP_VERSION_ENTRY = 0x100
PUP_MAX_ENTRIES = 64
FLATPAK_ID = 'net.rpcs3.RPCS3'
DATA_ROOTS = {'flatpak': '.var/app/net.rpcs3.RPCS3/config/rpcs3', 'native': '.config/rpcs3'}
LIBLV2 = 'dev_flash/sys/external/liblv2.sprx'
VERSION_TXT = 'dev_flash/vsh/etc/version.txt'
INSTALL_TIMEOUT = 600.0
POLL_SECONDS = 1.0
_PUP_VERSION = re.compile(r'(\d{1,2})\.(\d{2})')
_RELEASE = re.compile(r'release:(\d{1,2})\.(\d{2})')


def _version_key(value: str) -> tuple[int, int]:
    match = _PUP_VERSION.fullmatch(value or '')
    return (int(match.group(1)), int(match.group(2))) if match else (-1, -1)


def pup_version(path) -> str:
    """« 4.93 » read from the package's own version.txt entry; '' for anything else."""
    try:
        path = Path(path)
        size = path.stat().st_size
        with path.open('rb') as stream:
            head = stream.read(0x30)
            if len(head) < 0x30 or head[:8] != PUP_MAGIC:
                return ''
            _package, _image, count, _header, _data = struct.unpack('>5Q', head[8:])
            if not 0 < count <= PUP_MAX_ENTRIES:
                return ''
            table = stream.read(count*0x20)
            if len(table) < count*0x20:
                return ''
            for index in range(count):
                entry, offset, length, _padding = struct.unpack_from('>4Q', table, index*0x20)
                if entry != PUP_VERSION_ENTRY:
                    continue
                if not 0 < length <= 64 or offset+length > size:
                    return ''
                stream.seek(offset)
                match = _PUP_VERSION.fullmatch(stream.read(length).decode('ascii', 'replace').strip('\x00 \r\n\t'))
                return f'{int(match.group(1))}.{match.group(2)}' if match else ''
    except (OSError, struct.error):
        return ''
    return ''


def find_package(bios_roots) -> Path | None:
    """The first PS3UPDAT.PUP of the BIOS folders with a readable header and version."""
    for value in list(bios_roots or ())[:16]:
        try:
            root = Path(str(value)).expanduser().resolve(strict=True)
            entries = {entry.name.upper(): entry for entry in root.iterdir()}
        except (OSError, RuntimeError, TypeError):
            continue
        candidate = entries.get(PUP_NAME)
        if candidate is None:
            continue
        try:
            if candidate.is_symlink() or not candidate.is_file():
                continue
            if not PUP_SIZE[0] <= candidate.stat().st_size <= PUP_SIZE[1]:
                continue
        except OSError:
            continue
        if pup_version(candidate):
            return candidate
    return None


def data_root(home: Path, backend: str) -> Path:
    return Path(home)/DATA_ROOTS['flatpak' if backend == 'flatpak' else 'native']


def firmware_installed(root: Path) -> bool:
    path = Path(root)/LIBLV2
    try:
        return path.is_file() and not path.is_symlink() and path.stat().st_size > 0
    except OSError:
        return False


def installed_version(root: Path) -> str:
    """The version RPCS3 itself shows, from dev_flash/vsh/etc/version.txt (« release:04.9300: »)."""
    path = Path(root)/VERSION_TXT
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 4096:
            return ''
        match = _RELEASE.search(path.read_text(encoding='ascii', errors='replace'))
    except OSError:
        return ''
    return f'{int(match.group(1))}.{match.group(2)}' if match else ''


def status(home: Path, bios_roots, backend: str) -> dict:
    root = data_root(home, backend)
    package = find_package(bios_roots)
    package_version = pup_version(package) if package else ''
    installed = firmware_installed(root)
    version = installed_version(root) if installed else ''
    newer = bool(installed and package_version and version
                 and _version_key(package_version) > _version_key(version))
    return {'backend': 'flatpak' if backend == 'flatpak' else 'native',
            'installed': installed, 'installedVersion': version,
            'package': package.name if package else '', 'packageVersion': package_version,
            'newer': newer, 'installable': bool(package_version and (not installed or newer))}


def install_command(executable: str, backend: str, package: Path) -> list[str]:
    """RPCS3's own installer; a fixed argument list, never a shell."""
    package = Path(package)
    if backend != 'flatpak':
        return [str(executable), '--no-gui', '--installfw', str(package)]
    folder = str(package.parent)
    # flatpak reads « path:mode »: a folder whose name holds ':' cannot be shared read-only.
    if ':' in folder or not package.parent.is_absolute():
        raise ValueError('Dossier BIOS illisible par le Flatpak RPCS3 : déplacer PS3UPDAT.PUP dans un dossier sans « : »')
    # Same `env -u FLATPAK_ID` as a game launch: otherwise RPCS3 first asks about its unofficial Flatpak build.
    return [str(executable), 'run', f'--filesystem={folder}:ro', '--command=env', FLATPAK_ID,
            '-u', 'FLATPAK_ID', 'rpcs3', '--no-gui', '--installfw', str(package)]


def _file_count(folder: Path, limit: int = 20000) -> int:
    total = 0
    for _current, _dirs, files in os.walk(folder, followlinks=False):
        total += len(files)
        if total > limit:
            break
    return total


def _has_files(folder: Path) -> bool:
    for _current, _dirs, files in os.walk(folder, followlinks=False):
        if files:
            return True
    return False


def _restore(root: Path, backup: Path | None) -> str:
    """Put the previous dev_flash back; a partial one is kept aside, never deleted."""
    if backup is None:
        return ''
    current = root/'dev_flash'
    aside = ''
    if current.exists() or current.is_symlink():
        failed = root/f'dev_flash.romdeck-failed-{time.time_ns()}'
        os.rename(current, failed)
        aside = str(failed)
    os.rename(backup, current)
    return aside


def install(home: Path, executable: str, backend: str, bios_roots, start, stop, busy,
            cancel=None, progress=None, clock=time.monotonic, sleep=time.sleep,
            timeout: float = INSTALL_TIMEOUT) -> dict:
    """Install the player's PS3UPDAT.PUP into this copy of RPCS3.

    ``start(argv)`` returns a process (``poll()``), ``stop(process)`` ends only that RPCS3,
    ``busy()`` says whether RPCS3 is already open (a game in progress is never interrupted)."""
    backend = 'flatpak' if backend == 'flatpak' else 'native'
    current = status(home, bios_roots, backend)
    if not current['installable']:
        if current['installed']:
            raise ValueError('Firmware PS3 déjà installé dans RPCS3')
        raise ValueError('Aucun PS3UPDAT.PUP lisible dans le dossier BIOS')
    package = find_package(bios_roots)
    expected = current['packageVersion']
    argv = install_command(executable, backend, package)
    if busy():
        raise RuntimeError('RPCS3 est ouvert : le fermer avant d’installer le firmware PS3')
    root = data_root(home, backend)
    root.mkdir(parents=True, exist_ok=True)
    flash = root/'dev_flash'
    if flash.is_symlink():
        raise ValueError('dev_flash de RPCS3 est un lien symbolique : installation refusée')
    backup = None
    if flash.is_dir() and _has_files(flash):
        backup = root/f'dev_flash.romdeck-backup-{time.time_ns()}'
        os.rename(flash, backup)
    if progress:
        progress(5, 'install', 0, f'Firmware PS3 {expected} en cours d’installation dans RPCS3')
    process = None
    try:
        process = start(argv)
        deadline = clock()+max(1.0, float(timeout))
        previous = -1
        while True:
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Installation annulée')
            complete = firmware_installed(root) and installed_version(root) == expected
            count = _file_count(flash) if complete else 0
            # Done once the version is there and two reads in a row find the same files.
            if complete and count == previous:
                break
            previous = count if complete else -1
            exited = process.poll() is not None
            if exited and not complete:
                raise RuntimeError('RPCS3 s’est arrêté sans installer le firmware PS3')
            if clock() >= deadline:
                raise TimeoutError('RPCS3 n’a pas terminé l’installation du firmware PS3 à temps')
            if progress:
                progress(10+min(80, count//15), 'install', 0, 'Firmware PS3 en cours d’installation dans RPCS3')
            sleep(POLL_SECONDS)
    except BaseException:
        if process is not None:
            stop(process)
        _restore(root, backup)
        raise
    stop(process)
    if progress:
        progress(100, 'complete', 100, f'Firmware PS3 {expected} installé dans RPCS3')
    return {'backend': backend, 'version': expected, 'package': package.name, 'files': previous,
            'backup': str(backup) if backup else ''}
