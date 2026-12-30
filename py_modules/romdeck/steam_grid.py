"""Grid images of a Steam shortcut ROMDeck removed (24/12/2026).

Steam keeps a shortcut's custom images in ``userdata/<account>/config/grid/`` under names made from the shortcut's
AppID: ``<id>p`` (portrait capsule), ``<id>`` (wide capsule), ``<id>_hero``, ``<id>_logo``, ``<id>_icon``, plus
``<id>.json`` (where the logo sits). ``RemoveShortcut`` leaves them behind: on the test console, after an uninstall, the
three images of the removed shortcut stayed in the folder.

Only the exact names of that one id are removed (never a pattern), only regular files, and only in an account whose
``shortcuts.vdf`` was read and no longer lists a shortcut with this id: a shortcut still carrying the id (another one,
or the same one Steam has not written out yet) keeps its images. Never raises for a missing folder or file.
"""
from __future__ import annotations

import struct
from pathlib import Path

from .ludusavi import _read_vdf

MIN_SHORTCUT_APP_ID = 0x80000000
MAX_APP_ID = 0xFFFFFFFF
SUFFIXES = ('p', '', '_hero', '_logo', '_icon')
EXTENSIONS = ('.png', '.jpg', '.jpeg', '.webp')
MAX_ACCOUNTS = 16
MAX_VDF_BYTES = 16 * 1024 * 1024


def grid_names(app_id: int) -> list[str]:
    """Every file name Steam may give this shortcut's images, exact (the 64-bit game id of older clients too)."""
    app_id = int(app_id)
    if not MIN_SHORTCUT_APP_ID <= app_id <= MAX_APP_ID:
        raise ValueError('AppID de raccourci non-Steam invalide')
    game_id = (app_id << 32) | 0x02000000
    names = [f'{ident}{suffix}{ext}' for ident in (app_id, game_id) for suffix in SUFFIXES for ext in EXTENSIONS]
    return names + [f'{app_id}.json']


def _accounts(home: Path) -> list[Path]:
    root = Path(home) / '.local/share/Steam/userdata'
    try:
        if root.is_symlink() or not root.is_dir():
            return []
        return sorted(path for path in root.iterdir() if path.name.isdigit() and path.is_dir() and not path.is_symlink())[:MAX_ACCOUNTS]
    except OSError:
        return []


def listed_ids(account: Path) -> set[int] | None:
    """AppIDs of every shortcut in this account's shortcuts.vdf; None when it cannot be read (then nothing is removed)."""
    path = account / 'config/shortcuts.vdf'
    try:
        if not path.exists():
            return set()
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_VDF_BYTES:
            return None
        data, _ = _read_vdf(path.read_bytes())
    except (OSError, ValueError, struct.error):
        return None
    ids = set()
    for entry in (data.get('shortcuts') or {}).values():
        if isinstance(entry, dict):
            app_id = {str(key).lower(): value for key, value in entry.items()}.get('appid')
            if isinstance(app_id, int):
                ids.add(app_id & 0xFFFFFFFF)
    return ids


def remove_shortcut_grid(home: Path, app_id: int) -> dict:
    """Remove the grid images of this one shortcut id in every account where no shortcut carries it any more."""
    names = grid_names(app_id)
    app_id = int(app_id)
    removed, kept = [], []
    for account in _accounts(home):
        grid = account / 'config/grid'
        try:
            if grid.is_symlink() or not grid.is_dir():
                continue
        except OSError:
            continue
        present = [grid / name for name in names if (grid / name).is_file() and not (grid / name).is_symlink()]
        if not present:
            continue
        ids = listed_ids(account)
        if ids is None or app_id in ids:
            kept.append(account.name)
            continue
        for path in present:
            try:
                path.unlink()
                removed.append(f'{account.name}/{path.name}')
            except FileNotFoundError:
                pass
            except OSError:
                kept.append(account.name)
    return {'ok': True, 'app_id': app_id, 'removed': removed, 'kept': sorted(set(kept))}
