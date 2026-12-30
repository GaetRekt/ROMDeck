"""Title id and version of a Switch NSP read from its PFS0 header, without any key (test machine, 23/11/2026: « sniper elite
v2 remastered [v0](axekin.com).nsp » carries no title id in its name, so its updates could not be matched).

An NSP is a PFS0 archive: a 16-byte header (« PFS0 », file count, string table size), 24 bytes per file, then the
names. A titlekey-encrypted title ships its ticket as « <rights id>.tik », whose first 16 hex digits are the title id;
some dumps also ship « <id>.cnmt.xml », whose <Id> and <Version> are read when present. Nothing is decrypted, at most
a few dozen KiB are read, and any surprise gives '' rather than a guess."""
from __future__ import annotations

import re
import struct
from pathlib import Path

MAX_FILES = 512
MAX_STRINGS = 64 * 1024
MAX_XML = 64 * 1024
_TICKET = re.compile(r'([0-9a-fA-F]{16})[0-9a-fA-F]{16}\.tik')
_XML_ID = re.compile(r'<Id>\s*0x(0100[0-9a-fA-F]{12})\s*</Id>')
_XML_VERSION = re.compile(r'<Version>\s*(\d{1,10})\s*</Version>')


def _entries(stream) -> list[tuple[str, int, int]] | None:
    head = stream.read(16)
    if len(head) != 16 or head[:4] != b'PFS0':
        return None
    count, strings = struct.unpack_from('<II', head, 4)
    if not 0 < count <= MAX_FILES or not 0 < strings <= MAX_STRINGS:
        return None
    table = stream.read(24 * count)
    names = stream.read(strings)
    if len(table) != 24 * count or len(names) != strings:
        return None
    data_start = 16 + 24 * count + strings
    entries = []
    for index in range(count):
        offset, size, name_offset = struct.unpack_from('<QQI', table, 24 * index)
        if name_offset >= strings:
            return None
        end = names.find(b'\0', name_offset)
        name = names[name_offset:end if end >= 0 else strings].decode('utf-8', 'replace')
        entries.append((name, data_start + offset, size))
    return entries


def nsp_identity(path) -> dict:
    """{'title_id': '0100…' or '', 'version_number': int or None} of an NSP file."""
    found = {'title_id': '', 'version_number': None}
    target = Path(str(path))
    if target.suffix.lower() != '.nsp':
        return found
    try:
        with target.open('rb') as stream:
            entries = _entries(stream)
            if not entries:
                return found
            for name, offset, size in entries:
                if name.lower().endswith('.cnmt.xml') and 0 < size <= MAX_XML:
                    stream.seek(offset)
                    text = stream.read(size).decode('utf-8', 'replace')
                    title, version = _XML_ID.search(text), _XML_VERSION.search(text)
                    if title:
                        return {'title_id': title.group(1).upper(),
                                'version_number': int(version.group(1)) if version else None}
            for name, _offset, _size in entries:
                ticket = _TICKET.fullmatch(name)
                if ticket and ticket.group(1).upper().startswith('0100'):
                    found['title_id'] = ticket.group(1).upper()
                    break
    except (OSError, struct.error, ValueError):
        return {'title_id': '', 'version_number': None}
    return found


# test console, 23/11/2026 (Mario Kart 8 Deluxe): the player's .xci carries its own 3.0.5 update; with the 4.0.1 ROMDeck put in
# Eden's NAND, Eden ran the 4.0.1 program on 3.0.5 data (« ExeFS: Update (v0.23.0) », « RomFS: Update (v0.21.0) ») and
# every network race broke after a few minutes. One content-metadata file (« .cnmt.nca ») per title in the container:
# more than one means the file also carries an update or DLC. Read from the names only, no key.
def _hfs0_entries(stream, base: int) -> list[tuple[str, int, int]] | None:
    stream.seek(base)
    head = stream.read(16)
    if len(head) != 16 or head[:4] != b'HFS0':
        return None
    count, strings = struct.unpack_from('<II', head, 4)
    if not 0 < count <= MAX_FILES or not 0 < strings <= MAX_STRINGS:
        return None
    table = stream.read(0x40 * count)
    names = stream.read(strings)
    if len(table) != 0x40 * count or len(names) != strings:
        return None
    data_start = base + 16 + 0x40 * count + strings
    entries = []
    for index in range(count):
        offset, size, name_offset = struct.unpack_from('<QQI', table, 0x40 * index)
        if name_offset >= strings:
            return None
        end = names.find(b'\0', name_offset)
        entries.append((names[name_offset:end if end >= 0 else strings].decode('utf-8', 'replace'), data_start + offset, size))
    return entries


def content_meta_count(path) -> int | None:
    """How many titles (base, update, DLC) an .nsp or .xci holds, from its « .cnmt.nca » names; None when unreadable."""
    target = Path(str(path))
    suffix = target.suffix.lower()
    try:
        with target.open('rb') as stream:
            if suffix in ('.nsp', '.nsz'):
                entries = _entries(stream)
            elif suffix in ('.xci', '.xcz'):
                entries = None
                for start in (0, 0x1000):   # some dumps keep the 0x1000-byte key area in front
                    stream.seek(start + 0x100)
                    if stream.read(4) != b'HEAD':
                        continue
                    stream.seek(start + 0x130)
                    raw = stream.read(8)
                    if len(raw) != 8:
                        return None
                    root = _hfs0_entries(stream, start + struct.unpack('<Q', raw)[0])
                    secure = next((item for item in root or [] if item[0] == 'secure'), None)
                    entries = _hfs0_entries(stream, secure[1]) if secure else None
                    break
            else:
                return None
    except OSError:
        return None
    if not entries:
        return None
    return sum(1 for name, _offset, _size in entries if name.lower().endswith('.cnmt.nca'))
