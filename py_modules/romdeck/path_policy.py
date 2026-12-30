"""Distro-aware content root policy for SteamOS, Bazzite and CachyOS."""
from __future__ import annotations

import os
from pathlib import Path


_ATOMIC_ALIASES = (("/var/home", "/home"), ("/var/mnt", "/mnt"),
                   ("/var/roothome", "/root"))
_MOUNT_CONTAINERS = ("/mnt", "/media", "/run/media")
_SYSTEM_PREFIXES = ("/usr", "/bin", "/sbin", "/lib", "/lib64", "/etc",
                    "/proc", "/sys", "/dev", "/boot", "/run/current-system",
                    "/app", "/snap", "/nix", "/opt/steam", "/var/lib",
                    "/var/cache", "/var/log", "/var/tmp")
_BROAD_ROOTS = ("/home", "/root", "/tmp", "/opt", "/srv", "/var", "/var/home",
                "/var/mnt", "/run", "/run/media", "/media", "/mnt")


def _canonical(path: Path) -> Path:
    value = str(path)
    for real, alias in _ATOMIC_ALIASES:
        if value == real or value.startswith(real + "/"):
            return Path(alias + value[len(real):])
    return Path(value)


def _real_for(path: Path) -> str:
    value = str(path)
    for real, alias in _ATOMIC_ALIASES:
        if value == alias or value.startswith(alias + "/"):
            candidate = real + value[len(alias):]
            if os.path.exists(candidate):
                return candidate
    return value


def _resolved(path: Path) -> Path:
    try:
        return Path(os.path.realpath(str(path)))
    except (OSError, ValueError):
        return path


def _mount_root_reason(path: Path) -> str:
    value = str(path)
    container = next((item for item in _MOUNT_CONTAINERS
                      if value == item or value.startswith(item + "/")), None)
    if container is None:
        return ""
    if value == container:
        return "racine de montage"
    try:
        if os.path.ismount(_real_for(path)):
            return "racine de montage"
        ancestor = path.parent
        while str(ancestor) != container and len(ancestor.parts) > len(Path(container).parts):
            if os.path.ismount(_real_for(ancestor)):
                return ""
            ancestor = ancestor.parent
    except OSError:
        pass
    # Safe conservative fallback for an unplugged disk or a path not created yet.
    if container == "/mnt" and len(path.parts) <= 3:
        return "racine de montage"
    if container == "/media" and len(path.parts) <= 4:
        return "racine de montage"
    if container == "/run/media" and len(path.parts) <= 5:
        return "racine de montage"
    return ""


def unsafe_content_root(raw: str | Path, home: str | Path | None = None) -> str:
    """Return an end-user reason when a configured content root is too broad/unsafe."""
    try:
        path = Path(raw).expanduser()
    except (TypeError, ValueError):
        return "chemin invalide"
    if not path.is_absolute():
        return "chemin absolu requis"
    path = _canonical(_resolved(path))
    value = str(path)
    if value in _BROAD_ROOTS or path == Path("/"):
        return "racine trop large"
    if ((len(path.parts) == 3 and path.parts[:2] == ("/", "home"))
            or value.startswith("/root/")):
        return "dossier personnel entier"
    home_path = _canonical(_resolved(Path(home or Path.home()).expanduser()))
    if path == home_path or path in home_path.parents:
        return "racine ou dossier personnel entier"
    if any(value == prefix or value.startswith(prefix + "/") for prefix in _SYSTEM_PREFIXES):
        return "dossier système"
    lower_parts = [part.casefold() for part in path.parts]
    for marker in ("steamapps", "compatdata", "shadercache"):
        if marker in lower_parts:
            return "arbre Steam"
    if ".var" in lower_parts and "app" in lower_parts:
        return "données Flatpak d’application"
    return _mount_root_reason(path)


def require_safe_content_root(raw: str | Path, home: str | Path | None = None) -> Path:
    """Validate a content root and return its expanded path without requiring existence."""
    reason = unsafe_content_root(raw, home)
    if reason:
        raise ValueError(f"Dossier ROMDeck refusé : {reason}")
    return Path(raw).expanduser()
