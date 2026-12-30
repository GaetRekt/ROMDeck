"""Incremental filesystem inventory. No deletions and no auto-extraction."""
from __future__ import annotations
import hashlib
import os
import re
import stat
from pathlib import Path
import time
import uuid
from .discs import MAX_CUE_FILES
from .systems import detect_system, ps3_folder_entry, BY_EXTENSION, SYSTEMS
from .database import Database

SKIP_DIRS = {'.git','.Trash-1000','lost+found','__pycache__','.staging','.romdeck'}
SKIP_EXT = {'.part','.tmp','.bak'}


# A game kept as its folder (Xbox 360 `default.xex`) is named after that folder.
FOLDER_GAME_ENTRIES = {'xbox360': 'default.xex'}


def folder_game_name(path: Path) -> str:
    """Name of the folder a game kept as its folder is known by, or '' (25/12/2026). A PS3 game's ``EBOOT.BIN`` was
    named « EBOOT », a PS4 game « eboot » and a Wii U game its ``code/*.rpx`` (« cking » for Mario Kart 8)."""
    path=Path(path);name=path.name.lower()
    if name in FOLDER_GAME_ENTRIES.values(): return path.parent.name
    if name=='eboot.bin':
        if ps3_folder_entry(path):
            game=path.parent.parent
            return (game.parent if game.name.upper()=='PS3_GAME' else game).name
        return path.parent.name
    if path.suffix.lower()=='.rpx' and path.parent.name.lower()=='code': return path.parent.parent.name
    return ''


def pbp_title(path: Path) -> str:
    """TITLE of the PARAM.SFO inside a PSP .pbp, '' when unreadable (30/12/2026, field report: a homebrew read « EBOOT »).
    PBP header: b'\\0PBP', version, then the offsets of PARAM.SFO and of the next part."""
    import struct
    try:
        with Path(path).open('rb') as stream:
            head=stream.read(40)
            if len(head)<40 or head[:4]!=b'\x00PBP': return ''
            start,end=struct.unpack_from('<II',head,8)
            if not 40<=start<end or end-start>65536: return ''
            stream.seek(start);data=stream.read(end-start)
        if data[:4]!=b'\x00PSF': return ''
        key_table,data_table,count=struct.unpack_from('<III',data,8)
        for index in range(min(count,256)):
            key_offset,_fmt,length,_maximum,offset=struct.unpack_from('<HHIII',data,20+index*16)
            key=data[key_table+key_offset:data.index(b'\x00',key_table+key_offset)].decode('ascii')
            if key=='TITLE':
                raw=data[data_table+offset:data_table+offset+min(length,256)].split(b'\x00',1)[0]
                return re.sub(r'\s+',' ',raw.decode('utf-8',errors='replace')).strip()[:200]
    except (OSError,struct.error,ValueError,UnicodeError):
        return ''
    return ''


def display_title(path: Path, system: str = '') -> str:
    """Readable title from a file name; dots inside numbers (versions such as 1.20) are kept."""
    path=Path(path)
    if system:
        # 30/12/2026 (field report): an arcade game is named after its set (« supertnk.zip »): MAME's / FinalBurn Neo's title.
        from .arcade_titles import ARCADE_SYSTEMS, arcade_title
        if system in ARCADE_SYSTEMS:
            found=arcade_title(path.name if path.suffix.lower() in ('.zip','.7z') else path.stem)
            if found: return found
    if path.suffix.lower()=='.pbp' and path.stem.lower() in ('eboot','param'):
        # 30/12/2026 (field report): a PSP homebrew read « EBOOT »: its PARAM.SFO title, else its folder's name.
        found=pbp_title(path)
        if found: return found
        stem=path.parent.name or path.stem
    else:
        stem=folder_game_name(path) or path.stem
    # Uploader tags of Switch dumps (test machine, 17/11/2026, Steam shortcut « Balatro
    # [0100CD801CE5E000][v0](axekin com »): title ID, version, site name. No-Intro tags
    # such as (Japan) or (v0.06) are kept.
    # test machine, 22/11/2026: « SUPER BOMBERMAN COLLECTION v01002D4023E52000][v0](axekin.com) » (opening bracket lost,
    # « v » glued to the title ID) and « … [v0](nsw2u xyz) » (site name with a space) stayed in Steam's names.
    stem=re.sub(r'\[?\bv?[0-9A-Fa-f]{16}\]|\[v\d+\]','',stem)
    stem=re.sub(r'\(?\b[\w-]+\.(?:com|net|org|to|cc|io|me|st|xyz)\b\)?','',stem,flags=re.I)
    stem=re.sub(r'\(\s*[\w-]+ (?:com|net|org|to|cc|io|me|st|xyz)\s*\)','',stem,flags=re.I)
    stem=stem.replace('_',' ')
    stem=re.sub(r'(?<!\d)\.|\.(?!\d)',' ',stem)
    return re.sub(r'\s+',' ',stem).strip()


_SWITCH_TITLE_ID=re.compile(r'\b0100[0-9A-Fa-f]{9}([0-9A-Fa-f]{3})\b')


def switch_supplement(path: Path) -> bool:
    """A Switch update (title ID ending in 800) or DLC (any other non-000 ending): not a game of its own.

    test console, 22/11/2026: « Mario Kart 8 Deluxe [0100152000022800][v1376256] » was listed as a game; launching it gave Eden's
    « Game updates cannot be loaded directly »."""
    match=_SWITCH_TITLE_ID.search(path.name)
    return bool(match and match.group(1)!='000')


def sha256_file(path: Path, cancel=None) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk := f.read(1024*1024):
            if cancel and cancel.is_set():
                raise InterruptedError('Cancelled')
            h.update(chunk)
    return h.hexdigest()


WEAK_CHUNK = 1024*1024

# 19/12/2026: N64 ROMs exist in three byte orders (.z64 big-endian, .v64 byte-swapped, .n64 little-endian words), told
# apart by their first four bytes. No-Intro lists the big-endian image: hashing that order makes the three files of one game
# one identity (and no duplicates). The file itself is never rewritten. N64 cartridges are at most 64 MiB: all are hashed.
N64_ORDERS = {b'\x80\x37\x12\x40': 'z64', b'\x37\x80\x40\x12': 'v64', b'\x40\x12\x37\x80': 'n64'}
N64_HASH_MB = 64


def n64_order(path: Path) -> str:
    """'z64', 'v64' or 'n64' from the first four bytes; '' when the file is no N64 ROM."""
    try:
        with Path(path).open('rb') as stream: head=stream.read(4)
    except OSError:
        return ''
    return N64_ORDERS.get(head, '')


def _big_endian(chunk: bytes, order: str) -> bytes:
    if order == 'v64':
        swapped=bytearray(chunk); swapped[0::2]=chunk[1::2]; swapped[1::2]=chunk[0::2]
        return bytes(swapped)
    if order == 'n64':
        words=bytearray(chunk)
        words[0::4]=chunk[3::4]; words[1::4]=chunk[2::4]; words[2::4]=chunk[1::4]; words[3::4]=chunk[0::4]
        return bytes(words)
    return chunk


def content_digests(path: Path, cancel=None) -> dict:
    """SHA-1, SHA-256 and CRC32 in one pass by 1 MiB blocks; an N64 ROM is read in big-endian order."""
    import zlib
    order=n64_order(path)
    sha1,sha256,crc=hashlib.sha1(),hashlib.sha256(),0
    with Path(path).open('rb') as f:
        while chunk := f.read(1024*1024):
            if cancel and cancel.is_set():
                raise InterruptedError('Cancelled')
            if order and order != 'z64' and len(chunk) % 4 == 0:
                chunk=_big_endian(chunk, order)
            sha1.update(chunk); sha256.update(chunk); crc=zlib.crc32(chunk, crc)
    return {'sha1':sha1.hexdigest(),'sha256':sha256.hexdigest(),'crc32':f'{crc & 0xffffffff:08x}','order':order}


def rom_sha256(path: Path, cancel=None) -> str:
    """The library's identity of a ROM file: its SHA-256, in big-endian order for an N64 ROM."""
    return content_digests(path, cancel)['sha256'] if n64_order(path) else sha256_file(path, cancel)


def weak_identity(path: Path, size: int | None = None) -> str:
    """Cheap identity of a file too large to hash: size, first and last MiB.

    Not proof of identical content: callers present it as a partial match, and confirm
    with the full SHA-256 whenever one is recorded (audit B-02, 18/11/2026).
    """
    h=hashlib.sha256(b'romdeck-weak-v1\0')
    with Path(path).open('rb') as f:
        if size is None: size=os.fstat(f.fileno()).st_size
        h.update(str(int(size)).encode()+b'\0')
        h.update(f.read(WEAK_CHUNK))
        if size>WEAK_CHUNK:
            f.seek(max(WEAK_CHUNK,size-WEAK_CHUNK))
            h.update(f.read(WEAK_CHUNK))
    return 'w1:'+h.hexdigest()


def _ps2_companion_files(base: Path, files: list[str], root: Path) -> set[str]:
    """Hide disc sidecars so one CUE/BIN set becomes one library row.

    PS2 keeps its validated rule (a single raw BIN is the PCSX2 target); every
    other CD console keeps the CUE and hides the BIN tracks it references.
    """
    lowered={name.lower():name for name in files}
    cues=[(name,detect_system(base/name,root)) for name in files if Path(name).suffix.lower()=='.cue']
    cues=[(name,system) for name,system in cues if system and '.cue' in SYSTEMS[system].extensions]
    if len(cues)!=1:
        return set()
    cue_name,cue_system=cues[0];cue_path=base/cue_name
    try:
        if cue_path.is_symlink() or cue_path.stat().st_size>65536:
            return set()
        text=cue_path.read_text(encoding='ascii')
    except (OSError,UnicodeError):
        return set()
    references=re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$',text,re.I|re.M)
    if not 1<=len(references)<=MAX_CUE_FILES:
        return set()
    names=[]
    for value in references:
        relative=Path(value.replace('\\','/'))
        if relative.is_absolute() or '..' in relative.parts or len(relative.parts)!=1:
            return set()
        actual=lowered.get(relative.name.lower())
        if actual is None or Path(actual).suffix.lower()!='.bin':
            return set()
        names.append(actual.lower())
    # A single raw image is the validated PCSX2 launch target. Multi-track
    # layouts retain the descriptor and hide their individual track files.
    if cue_system!='ps2':
        return set(names)
    return {cue_name.lower()} if len(set(names))==1 else set(names)


SHEET_FILE = re.compile(r'^\s*FILE\s+"?([^"\r\n]+?)"?\s+\w+\s*$', re.I | re.M)


def _sheet_tracks(base: Path, files: list[str], skipped: set[str] = frozenset()) -> set[str]:
    """Track files a .cue or .gdi sheet of this folder names (20/12/2026): now that a .bin can be recognised by its
    header, the tracks of a disc stay part of their sheet, never a game of their own."""
    names=set()
    for name in files:
        suffix=Path(name).suffix.lower()
        # A sheet already set aside (a PS2 .cue whose single .bin is the game) leaves its track as the game.
        if suffix not in ('.cue','.gdi') or name.lower() in skipped: continue
        sheet=base/name
        try:
            if sheet.is_symlink() or sheet.stat().st_size>65536: continue
            text=sheet.read_text(errors='ignore')
        except OSError:
            continue
        if suffix=='.cue':
            names.update(match.group(1).strip().lower() for match in SHEET_FILE.finditer(text))
        else:
            for line in text.splitlines()[1:100]:
                parts=line.split()
                if len(parts)>=5: names.add(parts[4].strip('"').lower())
    return {name for name in names if '/' not in name}


def _floppy_companion_files(base: Path, files: list[str], root: Path) -> set[str]:
    """Disks listed by a floppy set's `.m3u` (Amiga): the playlist is the one library row."""
    from .discs import FLOPPY_SET_SYSTEMS, read_playlist
    lowered={name.lower():name for name in files};hidden=set()
    for name in [value for value in files if Path(value).suffix.lower()=='.m3u'][:4]:
        if detect_system(base/name,root) not in FLOPPY_SET_SYSTEMS: continue
        listed=read_playlist(base/name)
        if listed and all(value.lower() in lowered for value in listed):
            hidden.update(value.lower() for value in listed)
    return hidden


def _playlist_listed(base: Path, files: list[str], root: Path) -> set[str]:
    """Files a console's `.m3u` lists that the library would otherwise show as games of their own (25/12/2026), as
    case-folded full paths: discs kept in a sub-folder (EmuDeck and ES-DE « .hidden/ »), discs whose names do not follow
    the playlist's, disks of a floppy set. Discs named after their playlist beside it stay rows: the library already
    groups them under it (discs.playlist_for)."""
    from .discs import playlist_for, playlist_paths
    hidden=set()
    for name in [value for value in files if Path(value).suffix.lower()=='.m3u'][:8]:
        playlist=base/name
        if not detect_system(playlist,root): continue
        for entry in playlist_paths(playlist):
            if entry.suffix.lower()=='.m3u' or playlist_for(str(entry))==str(playlist): continue
            hidden.add(str(entry).casefold())
    return hidden


def _ps3_folder_game(base: Path, dirs: list[str], files: list[str]) -> bool:
    """A PS3 game folder: a disc dump (``PS3_GAME/``) or an installed game (``PARAM.SFO`` and ``USRDIR/``)."""
    upper={name.upper() for name in dirs}
    return 'PS3_GAME' in upper or ('USRDIR' in upper and any(name.upper()=='PARAM.SFO' for name in files))


def utf8_name(name) -> bool:
    """False for a name that is not valid UTF-8 (Latin-1 or Shift-JIS bytes, read back by Python
    with lone surrogates): it can be neither stored nor handed to Steam or an emulator."""
    try: str(name).encode('utf-8')
    except UnicodeEncodeError: return False
    return True


def scan_root(db: Database, root: Path, cancel=None, progress=None, max_hash_mb=16):
    root=Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Scan cancelled')
    sid=uuid.uuid4().hex
    now=time.time()
    found=0; changed=0; ignored=0; unreadable=0; psp_archives=0
    # A failed or cancelled traversal never marks existing rows missing.
    # Rows are found by path as well as by root: after the configured folder changed, every file was hashed
    # again at each scan (robustness review, 24/12/2026).
    prefix=_like_prefix(root)
    existing={r['path']:r for r in db.query('''SELECT path,size,mtime_ns,sha256,weak_id,launch_count,installed,managed_file FROM roms
      WHERE root=? OR path LIKE ? ESCAPE '\\' ''',(str(root),prefix))}
    batch=[]
    scummvm_roots=set()
    # Files a playlist lists (case-folded paths), and PS3 games kept as their folder (only their EBOOT.BIN is a game).
    listed_paths=set();ps3_roots=set()
    def _walk_error(exc: OSError):
        # An unreadable subtree must not produce a false missing-file reconciliation.
        raise exc
    try:
        for base, dirs, files in os.walk(root, followlinks=False, onerror=_walk_error):
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Scan cancelled')
            # A single file or folder named in another encoding used to fail the whole scan
            # (test machine, 19/11/2026: « Pok\xe9mon (France).gba », UnicodeEncodeError): it is skipped and counted.
            kept=[d for d in dirs if utf8_name(d)];unreadable+=len(dirs)-len(kept)
            # Every ROMDeck work folder (.romdeck, .romdeck-staging with its *.bundle.part imports, …) is skipped:
            # an interrupted import was listed as a game (robustness review, 24/12/2026).
            dirs[:]=[d for d in kept if d not in SKIP_DIRS and not d.startswith('.romdeck') and not (Path(base)/d).is_symlink()]
            readable=[name for name in files if utf8_name(name)]
            unreadable+=len(files)-len(readable);ignored+=len(files)-len(readable);files=readable
            base_path=Path(base)
            ps2_companions=_ps2_companion_files(base_path,files,root)|_floppy_companion_files(base_path,files,root)
            ps2_companions|=_sheet_tracks(base_path,files,ps2_companions)
            if any(Path(name).suffix.lower()=='.scummvm' for name in files):
                scummvm_roots.add(base_path)
            listed_paths|=_playlist_listed(base_path,files,root)
            if _ps3_folder_game(base_path,dirs,files): ps3_roots.add(base_path)
            inside_ps3=any(base_path==game or game in base_path.parents for game in ps3_roots)
            inside_scummvm=any(base_path==managed or managed in base_path.parents
                               for managed in scummvm_roots)
            for file in files:
                if cancel is not None and cancel.is_set():
                    raise InterruptedError('Scan cancelled')
                file_path=Path(base)/file
                if (file.lower() in ps2_companions or file_path.is_symlink()
                        or file_path.suffix.lower() in SKIP_EXT):
                    ignored+=1; continue
                # ScummVM data files frequently reuse console extensions (for
                # example BASS ships ``sky.dsk``). A .scummvm manifest owns its
                # whole directory tree, so only manifests are library entries.
                if inside_scummvm and file_path.suffix.lower()!='.scummvm':
                    ignored+=1; continue
                # A file inside a PS3 game folder, or a disc a playlist lists, shows through its game. A row the player
                # already played, or one ROMDeck installed, keeps its own place (never turned into a missing game).
                if ((inside_ps3 and not ps3_folder_entry(file_path)) or str(file_path).casefold() in listed_paths):
                    seen_row=existing.get(str(file_path)) or {}
                    if not (seen_row.get('launch_count') or seen_row.get('installed') or seen_row.get('managed_file')):
                        ignored+=1; continue
                sys_id=detect_system(file_path, root)
                if not sys_id or (sys_id=='switch' and switch_supplement(file_path)):
                    # 30/12/2026 (field report): a PSP homebrew kept as its .zip was skipped without a word.
                    if not sys_id and _psp_archive(file_path,root): psp_archives+=1
                    ignored+=1; continue
                # .bin is ambiguous and skipped; cue/gdi references are kept as one logical game.
                # Stop the scan on I/O errors: a partial inventory must not mark files missing.
                st=file_path.stat()
                if not stat.S_ISREG(st.st_mode): continue
                old=existing.get(str(file_path))
                digest=old.get('sha256') if old else None
                weak=old.get('weak_id') or '' if old else ''
                large=st.st_size>(N64_HASH_MB if sys_id=='n64' else max_hash_mb)*1024*1024
                if not old or (st.st_size,st.st_mtime_ns)!=(old['size'],old['mtime_ns']):
                    digest=(rom_sha256(file_path,cancel) if sys_id=='n64' else sha256_file(file_path,cancel)) if not large else None
                    weak=''
                    changed+=1
                if large and not weak: weak=weak_identity(file_path,st.st_size)
                batch.append((uuid.uuid5(uuid.NAMESPACE_URL, str(file_path)).hex, str(root),str(file_path),
                              sys_id,display_title(file_path,sys_id),st.st_size,st.st_mtime_ns,digest,sid,now,weak))
                found+=1
                if len(batch)>=500:
                    _flush(db,batch); batch=[]
                # The total is unknown while walking: no made-up percentage (found/(found+500)
                # read 17 %, 29 %… whatever the library size, audit B-15). The UI shows an
                # indeterminate bar for the 'scanning' stage and the count.
                if progress and found % 128 == 0:
                    progress(0,'scanning',0,f'{found} fichiers')
        if batch: _flush(db,batch)
        with db.transaction() as conn:
            # Only this completed scan may mark missing; installed files are never removed.
            # A row not seen whose file still exists was deliberately skipped (ScummVM
            # data file, ambiguous extension): record it as excluded, not missing.
            # Files installed or managed by ROMDeck are never hidden this way.
            # Files this scan owns by their path but recorded under another folder (the configured folder changed)
            # take this root, so that a deleted one is marked missing. Only scanned rows; installed games keep theirs.
            conn.execute('''UPDATE roms SET root=? WHERE root<>? AND path LIKE ? ESCAPE '\\'
              AND managed_file=0 AND installed=0''',(str(root),str(root),prefix))
            unseen=conn.execute('''SELECT id,path,present FROM roms WHERE root=? AND last_seen<>?
              AND uninstalled_at=0 AND excluded_at=0 AND managed_file=0 AND installed=0''',(str(root),sid)).fetchall()
            excluded=[(now,row[0]) for row in unseen if _still_regular_file(row[1])]
            if excluded:
                conn.executemany('UPDATE roms SET present=0,excluded_at=? WHERE id=?',excluded)
            missing=conn.execute('''UPDATE roms SET present=0 WHERE root=? AND last_seen<>? AND present=1''',(str(root),sid)).rowcount
            reattached=_reattach_moved(conn,str(root),sid,now)
            conn.execute('''INSERT INTO scans(id,root,started_at,finished_at,files_seen,missing_marked,success)
                  VALUES(?,?,?,?,?,?,1)''',(sid,str(root),now,time.time(),found,missing))
            conn.execute('''DELETE FROM scans WHERE id IN
              (SELECT id FROM scans WHERE root=? ORDER BY finished_at DESC LIMIT -1 OFFSET 3)''',(str(root),))
        if progress:
            detail=(f'{found} fichiers inventoriés · {unreadable} ignorés (nom non UTF-8)'
                    if unreadable else f'{found} fichiers inventoriés')
            if psp_archives:
                detail=f'{detail} · {psp_archives} archive(s) PSP ignorée(s) : décompressez-les pour garder leur dossier avec EBOOT.PBP'
            progress(100,'completed',100,detail)
        return {'scan_id':sid,'found':found,'updated':changed,'ignored':ignored,'missing_marked':missing,
                'reattached':reattached,'unreadable_names':unreadable,'psp_archives':psp_archives}
    except BaseException:
        # Partial newly seen rows may remain, but absence is never inferred from an interrupted scan.
        raise


def sheet_content_size(path: Path) -> int:
    """Size of a .cue or .gdi disc: the sheet and the track files it names in its folder (30/12/2026, field report: a
    Dreamcast/PlayStation game showed 74 bytes, the sheet's own size). 0 when it is not a readable sheet."""
    path=Path(path);suffix=path.suffix.lower()
    if suffix not in ('.cue','.gdi'): return 0
    try:
        if path.is_symlink() or path.stat().st_size>65536: return 0
        text=path.read_text(errors='ignore')
        if suffix=='.cue': names=[match.group(1).strip() for match in SHEET_FILE.finditer(text)]
        else: names=[line.split()[4].strip('"') for line in text.splitlines()[1:100] if len(line.split())>=5]
        total=path.stat().st_size;folded=None;seen=set()
        for name in names[:MAX_CUE_FILES]:
            if '/' in name or name.lower() in seen: continue
            seen.add(name.lower())
            track=path.parent/name
            if not track.exists():
                # A sheet written on another system may name its tracks in another case.
                if folded is None: folded={entry.name.lower():entry for entry in path.parent.iterdir()}
                track=folded.get(name.lower())
            if track is not None and not track.is_symlink() and track.is_file(): total+=track.stat().st_size
        return total
    except OSError:
        return 0


def _psp_archive(path: Path, root: Path) -> bool:
    """An archive in a PSP folder: ROMDeck reads PSP games as .iso, .cso or .pbp, not inside an archive."""
    if path.suffix.lower() not in ('.zip','.7z','.rar'): return False
    try: parts=path.relative_to(root).parts[:-1]
    except ValueError: return False
    return any(part.lower()=='psp' for part in parts) or Path(root).name.lower()=='psp'


def _reattach_moved(conn, root: str, sid: str, started: float = 0.0) -> int:
    """A file moved by the player keeps its library identity.

    Rows are keyed by path, so a moved game came back as a new bare row (title from
    the file name, no catalogue link, shortcut or saves) while the original stayed
    « missing » and could no longer be relinked (test machine, 16/11/2026). When a row first
    seen by this scan is the only identical file (same SHA-256, or same weak identity for
    files too large to hash, and console) of exactly
    one missing row, and carries no player data of its own, the missing row is pointed
    at the new path and the bare duplicate row is dropped. No file is touched.

    30/12/2026 (field report: chroma-circuit.cdi copied under another name, scanned, the copy deleted, scanned again):
    the original row, still in place and seen by this scan, was taken for « the moved file » of its missing copy, dropped,
    and the copy's row took its path; the original's id and title were lost. Only a row this scan added (imported at or
    after its start) can be a moved file: a row already in the library keeps its identity.
    """
    # Files above the hash limit (CD/DVD images) are matched by their weak identity,
    # only between two rows that both lack a full SHA-256 (audit B-02, 18/11/2026).
    pairs=conn.execute('''SELECT n.id,o.id,n.path,n.size,n.mtime_ns,o.path FROM roms n JOIN roms o
      ON o.system IS n.system AND o.id<>n.id AND (
        (n.sha256 IS NOT NULL AND n.sha256<>'' AND o.sha256=n.sha256)
        OR (COALESCE(n.sha256,'')='' AND COALESCE(o.sha256,'')='' AND n.weak_id<>''
            AND o.weak_id=n.weak_id AND o.size=n.size))
      WHERE n.root=? AND n.last_seen=? AND n.present=1 AND n.imported_at>=?
        AND n.managed_file=0 AND n.installed=0 AND n.catalog_game_id='' AND n.launch_count=0
        AND n.uninstalled_at=0 AND n.excluded_at=0
        AND o.present=0 AND o.uninstalled_at=0 AND o.excluded_at=0''',(root,sid,started)).fetchall()
    by_new={};by_old={}
    for pair in pairs:
        by_new.setdefault(pair[0],[]).append(pair);by_old.setdefault(pair[1],[]).append(pair)
    tables=[row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if row[0]!='roms' and any(column[1]=='rom_id' for column in conn.execute(f'PRAGMA table_info("{row[0]}")'))]
    count=0
    for new_id,matches in by_new.items():
        if len(matches)!=1 or len(by_old[matches[0][1]])!=1: continue
        _,old_id,path,size,mtime_ns,old_path=matches[0]
        if _still_regular_file(old_path): continue
        if any(conn.execute(f'SELECT 1 FROM "{table}" WHERE rom_id=? LIMIT 1',(new_id,)).fetchone() for table in tables):
            continue
        conn.execute('DELETE FROM roms WHERE id=?',(new_id,))
        conn.execute('''UPDATE roms SET path=?,root=?,present=1,last_seen=?,size=?,mtime_ns=? WHERE id=?''',
                     (path,root,sid,size,mtime_ns,old_id))
        count+=1
    return count


def _like_prefix(root) -> str:
    text=str(root).rstrip('/')
    return text.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'/%'


def _still_regular_file(path: str) -> bool:
    try: return stat.S_ISREG(os.lstat(path).st_mode)
    except OSError: return False


def _flush(db: Database, batch: list[tuple]):
    with db.transaction() as conn:
        # Row ids are derived from the first path, but a relinked or reattached row
        # keeps its id at a new path: a file appearing again at the old path would
        # collide on the primary key and fail the whole scan (test machine, 16/11/2026).
        by_path={row[1]:row[0] for row in conn.execute(
            f"SELECT id,path FROM roms WHERE path IN ({','.join('?'*len(batch))})",[item[2] for item in batch])} if batch else {}
        taken={row[0] for row in conn.execute(
            f"SELECT id FROM roms WHERE id IN ({','.join('?'*len(batch))})",[item[0] for item in batch])} if batch else set()
        fixed=[]
        for item in batch:
            path=item[2]
            if path in by_path: item=(by_path[path],*item[1:])
            elif item[0] in taken: item=(uuid.uuid4().hex,*item[1:])
            fixed.append(item)
        batch=fixed
        conn.executemany('''INSERT INTO roms(id,root,path,system,title,size,mtime_ns,sha256,last_seen,imported_at,weak_id,present)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,1)
          ON CONFLICT(path) DO UPDATE SET
          system=excluded.system,title=excluded.title,size=excluded.size,mtime_ns=excluded.mtime_ns,
          sha256=excluded.sha256,weak_id=excluded.weak_id,last_seen=excluded.last_seen,present=1,uninstalled_at=0,excluded_at=0,
          root=CASE WHEN roms.managed_file=0 AND roms.installed=0 THEN excluded.root ELSE roms.root END''',batch)


# 25/12/2026: a game copied into a folder of ROMs stayed out of the library until the player pressed « Analyser ».
# Adding, removing or renaming a file changes its folder's date: comparing the folders' dates to the last complete scan
# tells, without opening a single file, whether a folder of ROMs needs a new scan. The walk is bounded.
CHANGE_MAX_DIRS = 4096
CHANGE_MAX_DEPTH = 6
CLOCK_SKEW = 120.0


def changed_since(root: str | Path, since: float, now: float | None = None,
                  max_dirs: int = CHANGE_MAX_DIRS, max_depth: int = CHANGE_MAX_DEPTH) -> bool | None:
    """True when a folder of ``root`` changed after ``since`` (seconds), False when none did, None when ``root``
    cannot be read. A date far in the future (a card written by a device with a wrong clock) is not a change, or the
    folder would be scanned again and again. Past ``max_dirs`` folders, the ones read decide."""
    root=Path(root)
    now=time.time() if now is None else now
    try:
        if not root.is_dir(): return None
    except OSError:
        return None
    pending=[(root,0)];seen=0
    while pending:
        folder,depth=pending.pop()
        try:
            info=os.stat(folder,follow_symlinks=False)
        except OSError:
            if folder==root: return None
            continue
        if since<info.st_mtime<=now+CLOCK_SKEW: return True
        seen+=1
        if seen>=max_dirs: return False
        if depth>=max_depth: continue
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    name=entry.name
                    if name in SKIP_DIRS or name.startswith('.romdeck') or not utf8_name(name): continue
                    try:
                        if entry.is_dir(follow_symlinks=False): pending.append((Path(entry.path),depth+1))
                    except OSError:
                        continue
        except OSError:
            if folder==root: return None
    return False
