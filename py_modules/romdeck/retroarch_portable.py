"""Official portable RetroArch for systems without Flatpak (30/11/2026: prerequisites whatever the system).

The libretro buildbot publishes one archive per stable release, ``stable/<version>/linux/x86_64/RetroArch.7z``
(no published checksum: ROMDeck pins the SHA-256 it measured). Read on 30/11/2026 for 1.22.2, 17 406 entries:

- ``RetroArch-Linux-x86_64/RetroArch-Linux-x86_64.AppImage`` (squashfs, AppRun → usr/bin/retroarch);
- next to it ``….AppImage.home/.config/retroarch/``: the folders an AppImage RetroArch reads from
  ``~/.config/retroarch`` by default — assets (menu, 77 MiB), autoconfig (controller profiles), cores (the core
  information files only, no core), filters, plus database (168 MiB), shaders and overlays.

ROMDeck takes the AppImage (unpacked like the other portable emulators) and seeds only assets, autoconfig, cores and
filters into ``~/.config/retroarch``, each only when the player has no such folder: nothing of the player's is ever
replaced. The other folders are left out (RetroArch works without them; its online updater can add them)."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .installer import within

ARCHIVE_ROOT = 'RetroArch-Linux-x86_64/RetroArch-Linux-x86_64.AppImage.home/.config/retroarch'
SEED_DIRS = ('assets', 'autoconfig', 'cores', 'filters')
MAX_SEED_FILES = 12000
MAX_SEED_BYTES = 256 * 1024 * 1024


def config_root(home: Path) -> Path:
    return Path(home) / '.config/retroarch'


def missing_seed_dirs(home: Path) -> list[str]:
    root = config_root(home)
    return [name for name in SEED_DIRS if not (root / name).exists() and not (root / name).is_symlink()]


def _chown_tree(path: Path, uid: int, gid: int) -> None:
    for item in [path, *path.rglob('*')]:
        try:
            os.chown(item, uid, gid, follow_symlinks=False)
        except PermissionError:
            pass


def _check_tree(base: Path) -> None:
    """Regular files and folders only, all inside ``base``, bounded in number and size."""
    resolved = base.resolve()
    files = 0
    total = 0
    for item in base.rglob('*'):
        if item.is_symlink():
            raise ValueError('Lien symbolique refusé dans les fichiers de RetroArch')
        if not within(item.resolve(), resolved):
            raise ValueError('Fichier de RetroArch hors destination')
        if item.is_file():
            files += 1
            total += item.stat().st_size
        elif not item.is_dir():
            raise ValueError('Type de fichier refusé dans les fichiers de RetroArch')
        if files > MAX_SEED_FILES or total > MAX_SEED_BYTES:
            raise ValueError('Fichiers de RetroArch plus volumineux que prévu')


def seed_home(archive: Path, home: Path, sevenzip: str, owner: tuple[int, int], timeout: int = 900) -> list[str]:
    """Copy the missing folders of RetroArch's own configuration from the verified archive. Returns their names."""
    missing = missing_seed_dirs(home)
    if not missing:
        return []
    root = config_root(home)
    if root.is_symlink():
        raise ValueError('Le dossier de configuration de RetroArch ne peut pas être un lien')
    created = not root.exists()
    root.mkdir(parents=True, exist_ok=True, mode=0o755)
    uid, gid = owner
    if created:
        for folder in (root.parent, root):
            try:
                os.chown(folder, uid, gid)
            except PermissionError:
                pass
    staging = Path(tempfile.mkdtemp(prefix='.romdeck-seed-', dir=str(root)))
    seeded = []
    try:
        command = [sevenzip, 'x', '-y', '-bd', f'-o{staging}', '--', str(archive),
                   *(f'{ARCHIVE_ROOT}/{name}' for name in missing)]
        result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout, check=False)
        if result.returncode:
            raise ValueError('Extraction des fichiers de RetroArch refusée par 7-Zip')
        base = staging / ARCHIVE_ROOT
        if not base.is_dir() or base.is_symlink():
            raise ValueError('Fichiers de RetroArch absents de l’archive')
        _check_tree(staging)
        for name in missing:
            source = base / name
            destination = root / name
            if not source.is_dir() or destination.exists() or destination.is_symlink():
                continue
            _chown_tree(source, uid, gid)
            os.replace(source, destination)
            seeded.append(name)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return seeded
