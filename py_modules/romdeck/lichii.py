"""Lichii BC-250's own settings folder.

test console, 30/11/2026 (alpha.417, Mario Kart 8 Deluxe): Lichii reads and rewrites Eden's
``~/.config/eden/qt-config.ini`` (235 changed lines after one launch: airplane mode, scaling filter, anti-aliasing,
NVDEC...), so playing once with Lichii changed Eden silently. ROMDeck now starts Lichii with
``XDG_CONFIG_HOME=~/.config/romdeck-lichii``: its own ``eden/qt-config.ini``, copied once from Eden's (so the
controller mapping carries over), never written back. Keys, firmware and NAND stay shared through the data folder
(``~/.local/share/eden``), as upstream intends. Its first launch also opened « Lichii has a new look », which the
controller cannot close: ``[UI] show_whats_new`` is set to false in that copy (the dialog's « Don't show again »).
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

CONFIG_DIR = '.config/romdeck-lichii'
APPDIR = 'lichiibc250.appdir'


def is_lichii(executable) -> bool:
    return any(part.lower() == APPDIR for part in Path(str(executable or '')).parts)


def config_home(home: Path) -> Path:
    return Path(home) / CONFIG_DIR


def _ui_whats_new_off(text: str) -> str:
    lines = text.splitlines()
    if any(line.strip().startswith('show_whats_new=') for line in lines):
        return text
    entries = ['show_whats_new\\default=false', 'show_whats_new=false']
    try:
        index = next(i for i, line in enumerate(lines) if line.strip() == '[UI]')
        lines[index + 1:index + 1] = entries
    except StopIteration:
        lines += ([''] if lines else []) + ['[UI]', *entries]
    return '\n'.join(lines) + '\n'


def ensure_config(home: Path) -> Path:
    """Create Lichii's settings folder the first time; never touch Eden's file. Returns XDG_CONFIG_HOME."""
    home = Path(home)
    root = config_home(home)
    folder = root / 'eden'
    target = folder / 'qt-config.ini'
    if root.is_symlink() or folder.is_symlink() or target.is_symlink():
        raise ValueError('Dossier de réglages Lichii inattendu (lien)')
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not target.exists():
        source = home / '.config/eden/qt-config.ini'
        text = ''
        if source.is_file() and not source.is_symlink() and source.stat().st_size < 4 * 1024 * 1024:
            text = source.read_text(encoding='utf-8', errors='replace')
        staging = folder / '.qt-config.ini.romdeck'
        staging.write_text(_ui_whats_new_off(text), encoding='utf-8')
        os.replace(staging, target)
    else:
        current = target.read_text(encoding='utf-8', errors='replace')
        updated = _ui_whats_new_off(current)
        if updated != current:
            staging = folder / '.qt-config.ini.romdeck'
            staging.write_text(updated, encoding='utf-8')
            os.replace(staging, target)
    try:
        info = home.stat()
        for path in (root, folder, target):
            os.chown(path, info.st_uid, info.st_gid, follow_symlinks=False)
    except OSError:
        pass
    return root
