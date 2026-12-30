"""Bounded first-party artwork cache for ROMDeck-owned Steam shortcuts."""
from __future__ import annotations

import base64
import hashlib
import os
import secrets
import stat
from pathlib import Path
from urllib.request import Request

MAX_ART_BYTES = 12 * 1024 * 1024
KINDS = {"cover", "hero", "logo", "header", "icon"}


def _image_type(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"RIFF") and len(data) >= 12 and data[8:12] == b"WEBP":
        return "webp"
    return ""


def _read_regular(path: Path) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size <= 0 or info.st_size > MAX_ART_BYTES:
            raise ValueError("Artwork cache file is invalid")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(MAX_ART_BYTES + 1)
    finally:
        os.close(fd)
    if len(data) > MAX_ART_BYTES or not _image_type(data):
        raise ValueError("Artwork must be a bounded PNG, JPEG or WebP image")
    return data


def _write_private(path: Path, data: bytes) -> None:
    # One temporary per writer: two simultaneous requests for the same artwork shared
    # « <key>.part » and the second os.replace failed (GD-, audit R-02, 17/11/2026).
    tmp = path.with_name(f"{path.name}.{secrets.token_hex(8)}.part")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(tmp, flags, 0o600)
    try:
        try:
            with os.fdopen(fd, "wb", closefd=False) as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        finally:
            os.close(fd)
        os.replace(tmp, path)
    except BaseException:
        try: tmp.unlink()
        except OSError: pass
        raise


def prune(cache_root: Path, max_bytes: int, keep: Path | None = None) -> int:
    """Remove the least recently used cached images beyond max_bytes (audit O-01).

    Only `<sha256>.image` files of ROMDeck's own cache are touched; Steam keeps its own
    copy of every artwork already applied, so a pruned image is simply fetched again.
    Returns the number of bytes freed."""
    root = Path(cache_root)
    if max_bytes <= 0 or root.is_symlink() or not root.is_dir():
        return 0
    entries = []
    for item in root.iterdir():
        if not item.name.endswith(".image") or len(item.name) != 70 or item.is_symlink():
            continue
        try:
            info = item.stat()
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode):
            entries.append((max(info.st_atime, info.st_mtime), info.st_size, item))
    total = sum(size for _, size, _ in entries)
    freed = 0
    for _, size, item in sorted(entries, key=lambda entry: entry[0]):
        if total <= max_bytes:
            break
        if keep is not None and item == keep:
            continue
        try:
            item.unlink()
        except OSError:
            continue
        total -= size
        freed += size
    return freed


def fetch(store, cache_root: Path, game_id: str, kind: str, known_asset_key: str = "",
          max_cache_bytes: int = 0) -> dict:
    """Resolve one role from GameSourceHub and return a Steam-safe encoded image.

    The StoreClient supplies the same-origin redirect policy. ROMDeck never talks to
    IGDB directly: IGDB/source media must first be selected and proxied by the
    configured GameSourceHub `/api/media/` service.
    """
    kind = str(kind or "").lower()
    if kind not in KINDS:
        return {"ok": False, "error": "Unsupported artwork role"}
    detail = store.detail(game_id)
    card = detail.get("card") if isinstance(detail, dict) else None
    artwork = card.get("artwork") if isinstance(card, dict) else None
    url = artwork.get(kind) if isinstance(artwork, dict) else ""
    if not url:
        return {"ok": False, "error": f"GameSourceHub provides no {kind} artwork"}

    root = Path(cache_root)
    if root.is_symlink():
        raise ValueError("Unsafe artwork cache")
    root.mkdir(parents=True, exist_ok=True)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Invalid artwork cache")
    key = hashlib.sha256((game_id + "\0" + kind + "\0" + url).encode()).hexdigest()
    target = root / (key + ".image")
    try:
        data = _read_regular(target)
    except (OSError, ValueError):
        request = Request(url, headers={"Accept": "image/png,image/jpeg,image/webp", "User-Agent": "ROMDeck/0.10"})
        with store.opener.open(request, timeout=20) as response:
            final_url = response.geturl()
            if store.absolute_media(final_url) != final_url:
                raise ValueError("Artwork response left the configured media service")
            data = response.read(MAX_ART_BYTES + 1)
        if len(data) > MAX_ART_BYTES:
            raise ValueError("Artwork exceeds the safety limit")
        if not _image_type(data):
            raise ValueError("Artwork response is not PNG, JPEG or WebP")
        _write_private(target, data)
        prune(root, max_cache_bytes, keep=target)

    asset_key = hashlib.sha256(data).hexdigest()
    meta = card.get("artwork_meta", {}).get(kind, {}) if isinstance(card, dict) else {}
    result = {"ok": True, "kind": kind, "asset_key": asset_key,
              "provider": str(meta.get("provider") or "gamesourcehub")[:80]}
    if known_asset_key == asset_key:
        return {**result, "unchanged": True}
    return {**result, "unchanged": False, "image_type": _image_type(data),
            "base64": base64.b64encode(data).decode("ascii")}
