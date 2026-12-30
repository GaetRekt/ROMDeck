"""Console of a disc or cartridge image read from its header, when the extension is shared (19/12/2026).

A ``.iso``, ``.bin`` or ``.cue`` outside a console folder stayed « not classified ». A few bytes tell most of them apart:
GameCube and Wii discs carry a magic word, Sega discs a name in their first sector (Saturn, Mega-CD, Dreamcast), a PSP
UMD names itself in its ISO 9660 volume, a PlayStation disc names its boot file in SYSTEM.CNF (« BOOT2 » on a PS2), and an
N64 ROM starts with one of three byte orders. At most 64 KiB are read per file, in a few small reads; a file is read once
per size and date (kept in memory). Anything unknown gives None, never an error.
"""
from __future__ import annotations

from pathlib import Path
import re
import threading

READ_MAX = 64 * 1024
RAW_SECTOR, ISO_SECTOR = 2352, 2048
N64 = {b'\x80\x37\x12\x40', b'\x37\x80\x40\x12', b'\x40\x12\x37\x80'}
GC_MAGIC, WII_MAGIC = b'\xc2\x33\x9f\x3d', b'\x5d\x1c\x9e\xa3'
SEGA = ((b'SEGA SEGASATURN', 'saturn'), (b'SEGADISCSYSTEM', 'segacd'), (b'SEGA SEGAKATANA', 'dreamcast'))

_cache: dict[tuple[str, int, int], str | None] = {}
_lock = threading.Lock()
CACHE_MAX = 20000


class _Reader:
    """Bounded reads of one file: READ_MAX bytes in total, whatever the offsets."""

    def __init__(self, stream):
        self.stream, self.used = stream, 0

    def read(self, offset: int, length: int) -> bytes:
        length = max(0, min(length, READ_MAX - self.used))
        if not length or offset < 0:
            return b''
        try:
            self.stream.seek(offset)
            data = self.stream.read(length)
        except (OSError, ValueError):
            return b''
        self.used += len(data)
        return data


def _layout(reader: _Reader) -> tuple[int, int] | None:
    """(sector size, data offset in a sector) of an ISO 9660 image: plain 2048-byte sectors, or raw 2352-byte sectors
    (mode 1: data after 16 bytes, mode 2 form 1: after 24); None when no volume descriptor is found."""
    for size, skip in ((ISO_SECTOR, 0), (RAW_SECTOR, 16), (RAW_SECTOR, 24)):
        if reader.read(16 * size + skip + 1, 5) == b'CD001':
            return size, skip
    return None


def _sector(reader: _Reader, layout, lba: int, length: int = ISO_SECTOR) -> bytes:
    size, skip = layout
    return reader.read(lba * size + skip, min(length, ISO_SECTOR))


def _system_cnf(reader: _Reader, layout) -> str | None:
    """'ps2' or 'psx' from SYSTEM.CNF in the root directory, None when there is none."""
    content = _system_cnf_text(reader, layout)
    if content is None:
        return None
    if re.search(rb'BOOT2\s*=', content):
        return 'ps2'
    if re.search(rb'BOOT\s*=', content):
        return 'psx'
    return None


def _system_cnf_text(reader: _Reader, layout) -> bytes | None:
    """The first 512 bytes of SYSTEM.CNF (upper case) from the root directory, None when there is none."""
    pvd = _sector(reader, layout, 16)
    if len(pvd) < 190:
        return None
    root = pvd[156:190]
    extent, length = int.from_bytes(root[2:6], 'little'), int.from_bytes(root[10:14], 'little')
    if not 0 < extent < 10_000_000:
        return None
    directory = _sector(reader, layout, extent, min(length, ISO_SECTOR))
    at = 0
    while at < len(directory):
        size = directory[at]
        if size == 0:
            break
        name = directory[at + 33: at + 33 + directory[at + 32]].upper()
        if name.split(b';')[0] == b'SYSTEM.CNF':
            return _sector(reader, layout, int.from_bytes(directory[at + 2: at + 6], 'little'), 512).upper()
        at += size
    return None


def _detect(path: Path) -> str | None:
    with path.open('rb') as stream:
        reader = _Reader(stream)
        head = reader.read(0, 64)
        if head[:4] in N64:
            return 'n64'
        if head[0x1C:0x20] == GC_MAGIC:
            return 'gc'
        if head[0x18:0x1C] == WII_MAGIC:
            return 'wii'
        for offset in (0, 16):
            sample = head[offset:offset + 16] if len(head) >= offset + 16 else b''
            for marker, system in SEGA:
                if sample.startswith(marker):
                    return system
        layout = _layout(reader)
        if layout is None:
            return None
        pvd = _sector(reader, layout, 16, 80)
        if pvd[8:40].strip(b' \x00') == b'PSP GAME' or pvd[40:72].strip(b' \x00').startswith(b'UMD'):
            return 'psp'
        return _system_cnf(reader, layout)


def _first_track(cue: Path) -> Path | None:
    """The first data file a .cue sheet names, next to it."""
    try:
        text = cue.read_text(errors='ignore')[:8192]
    except OSError:
        return None
    match = re.search(r'^\s*FILE\s+"?([^"\r\n]+?)"?\s+BINARY', text, re.I | re.M)
    if not match:
        return None
    track = (cue.parent / match.group(1)).resolve()
    return track if track.parent == cue.parent.resolve() and track.is_file() else None


def detect(path: str | Path) -> str | None:
    """The console a file's header names, or None. Read once per path, size and date."""
    path = Path(path)
    target = _first_track(path) if path.suffix.lower() == '.cue' else path
    if target is None:
        return None
    try:
        info = target.stat()
    except OSError:
        return None
    key = (str(target), info.st_size, info.st_mtime_ns)
    with _lock:
        if key in _cache:
            return _cache[key]
    try:
        system = _detect(target)
    except OSError:
        system = None
    with _lock:
        if len(_cache) >= CACHE_MAX:
            _cache.clear()
        _cache[key] = system
    return system


# 20/12/2026: the product code a disc or cartridge carries, in the form the No-Intro / Redump lists use, so box art
# can be found for a file whatever its name. N64: the four characters at 0x3B (« NZLP »); PlayStation 1 and 2: the boot
# file of SYSTEM.CNF (« SLES_123.45 » → « SLES-12345 »); GameCube and Wii: the four-character game code at offset 0.
_BOOT = re.compile(rb'BOOT2?\s*=\s*CDROM0?:\\?(?:[^\\;\r\n]*\\)?([A-Z]{4})[_-](\d{3})\.?(\d{2})')
_N64_SWAP = {b'\x37\x80\x40\x12': 'v64', b'\x40\x12\x37\x80': 'n64'}


def _serial(path: Path) -> str | None:
    with path.open('rb') as stream:
        reader = _Reader(stream)
        head = reader.read(0, 64)
        if head[:4] in N64:
            order = _N64_SWAP.get(head[:4])
            if order == 'v64':
                swapped = bytearray(head); swapped[0::2] = head[1::2]; swapped[1::2] = head[0::2]; head = bytes(swapped)
            elif order == 'n64':
                words = bytearray(head)
                words[0::4] = head[3::4]; words[1::4] = head[2::4]; words[2::4] = head[1::4]; words[3::4] = head[0::4]
                head = bytes(words)
            code = head[0x3B:0x3F]
            return code.decode('ascii') if re.fullmatch(rb'[A-Z0-9]{4}', code) else None
        if head[0x1C:0x20] == GC_MAGIC or head[0x18:0x1C] == WII_MAGIC:
            code = head[0:4]
            return code.decode('ascii') if re.fullmatch(rb'[A-Z0-9]{4}', code) else None
        layout = _layout(reader)
        if layout is None:
            return None
        content = _system_cnf_text(reader, layout)
        match = _BOOT.search(content or b'')
        return f'{match.group(1).decode()}-{match.group(2).decode()}{match.group(3).decode()}' if match else None


def serial(path: str | Path) -> str | None:
    """The product code read from a file's header (a .cue: its first track), or None. Never raises."""
    path = Path(path)
    target = _first_track(path) if path.suffix.lower() == '.cue' else path
    if target is None:
        return None
    try:
        return _serial(target)
    except (OSError, ValueError):
        return None


# 25/12/2026: a .zip outside a console folder was « not classified », though most hold a single cartridge (« Game
# (Europe).gba » in « Game (Europe).zip »). Only the archive's directory is read (no extraction, no decompression); notes,
# pictures and checksums beside the ROM are ignored. Arcade sets (several chip dumps) and anything else stay unknown.
ZIP_MAX_MEMBERS = 64
ZIP_IGNORED = frozenset({'.txt', '.nfo', '.diz', '.jpg', '.jpeg', '.png', '.gif', '.pdf', '.htm', '.html', '.url',
                         '.sfv', '.md5', '.sha1', '.xml', '.dat'})
_zip_cache: dict[tuple[str, int, int], str | None] = {}


def _zip_member_system(path: Path) -> str | None:
    import zipfile
    from .systems import BY_EXTENSION
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) > ZIP_MAX_MEMBERS:
            return None
        names = [item.filename for item in members if not item.is_dir()]
    kept = [name for name in names if Path(name).suffix.lower() not in ZIP_IGNORED]
    if len(kept) != 1:
        return None
    choices = BY_EXTENSION.get(Path(kept[0]).suffix.lower(), [])
    systems = {item.id for item in choices}
    return next(iter(systems)) if len(systems) == 1 else None


def zip_member_system(path: str | Path) -> str | None:
    """The console of the single ROM a zip archive holds, from its member's extension; None otherwise. Never raises."""
    path = Path(path)
    try:
        info = path.stat()
    except OSError:
        return None
    key = (str(path), info.st_size, info.st_mtime_ns)
    with _lock:
        if key in _zip_cache:
            return _zip_cache[key]
    try:
        system = _zip_member_system(path)
    except Exception:
        system = None
    with _lock:
        if len(_zip_cache) >= CACHE_MAX:
            _zip_cache.clear()
        _zip_cache[key] = system
    return system
