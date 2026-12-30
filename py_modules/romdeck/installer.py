"""Transactional local ROM import with verified resume, staging, and opt-in replacement."""
from __future__ import annotations
import hashlib
import fcntl
import re
import time
from .progress import transfer_detail
import json
import os
from pathlib import Path
import shutil
from .systems import SYSTEMS
from .publish import publish
from .path_policy import require_safe_content_root
from .storage import require_available_content_root

CHUNK = 2 * 1024 * 1024
MAX_RECOVERY_JOURNALS = 256


def within(path: Path, root: Path) -> bool:
    try: path.resolve().relative_to(root.resolve()); return True
    except ValueError: return False


def import_rom(source: Path, system: str, install_root: Path, source_roots: list[Path],
               cancel=None, progress=None, replace=False, expected_sha256='',
               allow_identical=False, consume_source=False):
    """``consume_source``: the source is ROMDeck's own download, dropped after the install.
    On the same filesystem it is hard-linked instead of copied (no second copy of a
    multi-gigabyte game); the SHA-256 is still computed on the staged file."""
    # Serialize imports per destination, including separate plugin processes.
    require_safe_content_root(install_root)
    require_available_content_root(install_root)
    root = Path(install_root).expanduser().resolve(strict=True)
    require_safe_content_root(root)
    require_available_content_root(root)
    if not root.is_dir(): raise NotADirectoryError('Install root must already exist')
    fd = os.open(root / '.romdeck-import.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        while True:
            if cancel is not None and cancel.is_set(): raise InterruptedError('Import cancelled')
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if cancel is not None: cancel.wait(.1)
                else: time.sleep(.1)
        return _import_rom(source, system, root, source_roots, cancel, progress, replace,
                           expected_sha256,allow_identical,consume_source)
    finally:
        os.close(fd)


def import_rom_bundle(primary: Path, members: list[Path], system: str, install_root: Path,
                      source_roots: list[Path], cancel=None, progress=None, consume_source=False):
    """Publish a validated multi-file disc as one atomic directory rename."""
    require_safe_content_root(install_root)
    require_available_content_root(install_root)
    root=Path(install_root).expanduser().resolve(strict=True)
    fd=os.open(root/'.romdeck-import.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        while True:
            if cancel is not None and cancel.is_set():raise InterruptedError('Import cancelled')
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if cancel is not None:cancel.wait(.1)
                else:time.sleep(.1)
        return _import_rom_bundle(primary,members,system,root,source_roots,cancel,progress,consume_source)
    finally:
        os.close(fd)


FOLDER_GAME_MARKER='.romdeck-folder-game'
MAX_FOLDER_FILES=4096


def import_rom_folder(folder: Path, system: str, install_root: Path, source_roots: list[Path],
                      cancel=None, progress=None, consume_source=False):
    """Publish a game that is a whole folder (Xbox 360 `default.xex` with its data).

    The tree is copied (or hard-linked) into `<console>/<folder name>/` and renamed into
    place in one step. A marker naming the entry file proves later that ROMDeck made the
    folder, so that only such a folder is ever removed whole."""
    from .scanner import FOLDER_GAME_ENTRIES
    entry_name=FOLDER_GAME_ENTRIES.get(system)
    if not entry_name: raise ValueError('Unsupported folder game')
    require_safe_content_root(install_root)
    require_available_content_root(install_root)
    root=Path(install_root).expanduser().resolve(strict=True)
    raw=Path(folder).expanduser()
    if raw.is_symlink() or not raw.is_dir(): raise ValueError('Invalid game folder')
    source=raw.resolve(strict=True)
    if not any(within(source,Path(value)) for value in source_roots):
        raise ValueError('Game folder outside configured roots')
    entry=source/entry_name
    if entry.is_symlink() or not entry.is_file(): raise ValueError('Game folder without its entry file')
    files=[];total=0
    for current,dirs,names in os.walk(source,followlinks=False):
        for name in [*dirs,*names]:
            if (Path(current)/name).is_symlink(): raise ValueError('Link inside a game folder')
        for name in names:
            path=Path(current)/name
            if not path.is_file(): raise ValueError('Special file inside a game folder')
            files.append(path);total+=path.stat().st_size
            if len(files)>MAX_FOLDER_FILES: raise ValueError('Too many files in a game folder')
    fd=os.open(root/'.romdeck-import.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        while True:
            if cancel is not None and cancel.is_set():raise InterruptedError('Import cancelled')
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if cancel is not None:cancel.wait(.1)
                else:time.sleep(.1)
        dest_dir=root/SYSTEMS[system].folder
        dest_dir.mkdir(parents=True,exist_ok=True)
        if not within(dest_dir,root):raise ValueError('Unsafe destination')
        target_dir=dest_dir/source.name
        if target_dir.exists() or target_dir.is_symlink():
            raise FileExistsError('Already installed; explicit folder replacement unsupported')
        staging=dest_dir/'.romdeck-staging';staging.mkdir(exist_ok=True)
        if staging.is_symlink() or not within(staging,root):raise ValueError('Unsafe staging')
        part=staging/(hashlib.sha256(str(source).encode()).hexdigest()[:24]+'.folder.part')
        if part.is_symlink() or (part.exists() and not part.is_dir()):raise ValueError('Unsafe folder staging')
        if part.exists():shutil.rmtree(part)
        link=consume_source and source.stat().st_dev==dest_dir.stat().st_dev
        if not link and shutil.disk_usage(dest_dir).free<total+16*1024*1024:raise OSError('Insufficient free space')
        part.mkdir(mode=0o700)
        copied=0;started=time.monotonic()
        for path in files:
            target=part/path.relative_to(source)
            target.parent.mkdir(parents=True,exist_ok=True)
            if link:
                try:
                    os.link(path,target);copied+=path.stat().st_size;continue
                except OSError:
                    if shutil.disk_usage(dest_dir).free<total+16*1024*1024:raise OSError('Insufficient free space')
            fd_target=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with path.open('rb') as reader,os.fdopen(fd_target,'wb') as writer:
                while chunk:=reader.read(CHUNK):
                    if cancel is not None and cancel.is_set():raise InterruptedError('Folder import paused; staging kept')
                    writer.write(chunk);copied+=len(chunk)
                    if progress:progress(min(90,copied/max(1,total)*90),'copy',min(100,copied/max(1,total)*100),
                                         transfer_detail(copied,total,time.monotonic()-started,0))
                writer.flush();os.fsync(writer.fileno())
        (part/FOLDER_GAME_MARKER).write_text(entry_name+'\n',encoding='ascii')
        if cancel is not None and cancel.is_set():raise InterruptedError('Folder import cancelled before commit')
        os.rename(part,target_dir)
    finally:
        os.close(fd)
    primary=target_dir/entry_name
    sha=_digest(primary,cancel)
    if progress:progress(100,'complete',100,f'Dossier du jeu importé : {len(files)} fichiers')
    return {'state':'installed','path':str(primary),'sha256':sha,'bytes':total,'folder':str(target_dir),'files':len(files)}


def _import_rom_bundle(primary: Path, members: list[Path], system: str, root: Path,
                       source_roots: list[Path], cancel=None, progress=None, consume_source=False):
    from .discs import FLOPPY_SET_SYSTEMS, MAX_CUE_FILES, floppy_set, read_playlist
    floppy=system in FLOPPY_SET_SYSTEMS and Path(primary).suffix.lower()=='.m3u'
    if system not in SYSTEMS or ('.cue' not in SYSTEMS[system].extensions and not floppy):
        raise ValueError('Unsupported multi-file ROM bundle')
    raw=[Path(value).expanduser() for value in members]
    if not 2<=len(raw)<=MAX_CUE_FILES+1 or any(value.is_symlink() for value in raw):
        raise ValueError('Invalid multi-file ROM bundle')
    sources=[value.resolve(strict=True) for value in raw]
    primary=Path(primary).expanduser().resolve(strict=True)
    if primary not in sources:
        raise ValueError('Primary PS2 file missing from bundle')
    if len({value.name.lower() for value in sources})!=len(sources):
        raise ValueError('Duplicate bundle member name')
    if (any(not value.is_file() for value in sources)
            or any(not any(within(value,Path(source_root)) for source_root in source_roots)
                   for value in sources)):
        raise ValueError('Bundle source outside configured roots')
    if floppy:
        # A floppy set: the playlist lists exactly the other members, disk 1 to N.
        disks=[value for value in sources if value!=primary]
        listed=read_playlist(primary)
        if not listed or listed!=floppy_set([value.name for value in disks]):
            raise ValueError('Floppy playlist does not match its disks')
        return _publish_bundle(primary,sources,system,root,primary,cancel,progress,consume_source)
    cues=[value for value in sources if value.suffix.lower()=='.cue']
    bins=[value for value in sources if value.suffix.lower()=='.bin']
    if len(cues)!=1 or len(cues)+len(bins)!=len(sources):
        raise ValueError('Unexpected PS2 bundle sidecar')
    descriptor=cues[0]
    try:cue=descriptor.read_text(encoding='ascii')
    except (OSError,UnicodeError) as exc:raise ValueError('Invalid PS2 CUE descriptor') from exc
    references=re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$',cue,re.I|re.M)
    if (not references or len(references)>MAX_CUE_FILES
            or {Path(value.replace('\\','/')).name.lower() for value in references}
               != {value.name.lower() for value in bins}):
        raise ValueError('PS2 CUE references do not match staged BIN files')
    # PCSX2 launches a single-track BIN; every other CD adapter opens the CUE.
    expected_primary=bins[0] if system=='ps2' and len(bins)==1 else descriptor
    if primary!=expected_primary:
        raise ValueError('Invalid primary file for PS2 disc layout')
    return _publish_bundle(primary,sources,system,root,descriptor,cancel,progress,consume_source)


def _publish_bundle(primary: Path, sources: list[Path], system: str, root: Path, descriptor: Path,
                    cancel=None, progress=None, consume_source=False):
    """Copy (or link) a validated bundle into `<folder>/<descriptor stem>/`, atomically."""
    dest_dir=root/SYSTEMS[system].folder
    dest_dir.mkdir(parents=True,exist_ok=True)
    if not within(dest_dir,root):raise ValueError('Unsafe destination')
    bundle_dir=dest_dir/descriptor.stem
    if bundle_dir.exists() or bundle_dir.is_symlink():
        raise FileExistsError('Already installed; explicit bundle replacement unsupported')
    staging=dest_dir/'.romdeck-staging';staging.mkdir(exist_ok=True)
    if staging.is_symlink() or not within(staging,root):raise ValueError('Unsafe staging')
    token=hashlib.sha256('\0'.join(str(value) for value in sources).encode()).hexdigest()[:24]
    part=staging/(token+'.bundle.part')
    if part.is_symlink() or (part.exists() and not part.is_dir()):
        raise ValueError('Unsafe bundle staging')
    if part.exists():shutil.rmtree(part)
    total=sum(value.stat().st_size for value in sources)
    # ROMDeck's own download on the same filesystem: hard links, no second copy (alpha.205).
    link=consume_source and all(value.stat().st_dev==dest_dir.stat().st_dev for value in sources)
    if not link and shutil.disk_usage(dest_dir).free<total+16*1024*1024:raise OSError('Insufficient free space')
    part.mkdir(mode=0o700)
    copied=0;copy_started=time.monotonic()
    try:
        for source in sources:
            target=part/source.name
            if link:
                try:
                    os.link(source,target);copied+=source.stat().st_size
                    if progress:progress(min(90,copied/max(1,total)*90),'copy',min(100,copied/max(1,total)*100),
                                         'Fichiers téléchargés rattachés à la bibliothèque')
                    continue
                except OSError:
                    if shutil.disk_usage(dest_dir).free<total+16*1024*1024:raise OSError('Insufficient free space')
            fd_target=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with source.open('rb') as reader,os.fdopen(fd_target,'wb') as writer:
                while chunk:=reader.read(CHUNK):
                    if cancel is not None and cancel.is_set():
                        raise InterruptedError('Bundle import paused; staging kept')
                    writer.write(chunk);copied+=len(chunk)
                    if progress:progress(min(90,copied/max(1,total)*90),'copy',
                      min(100,copied/max(1,total)*100),
                      transfer_detail(copied,total,time.monotonic()-copy_started,0))
                writer.flush();os.fsync(writer.fileno())
        if cancel is not None and cancel.is_set():raise InterruptedError('Bundle import cancelled before commit')
        directory_fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory_fd)
        finally:os.close(directory_fd)
        os.rename(part,bundle_dir)
    except Exception:
        raise
    target=bundle_dir/primary.name
    sha=_digest(target,cancel)
    if progress:progress(100,'complete',100,'Bundle importé atomiquement' if primary.suffix.lower()=='.m3u' else 'Bundle CUE/BIN importé atomiquement')
    return {'state':'installed','path':str(target),'sha256':sha,'bytes':total,
            'bundle_files':[str(bundle_dir/value.name) for value in sources]}


def _import_rom(source: Path, system: str, install_root: Path, source_roots: list[Path],
               cancel=None, progress=None, replace=False, expected_sha256='',
               allow_identical=False, consume_source=False):
    """Safe files only. Never overwrite preexisting EmuDeck content implicitly."""
    if system not in SYSTEMS: raise ValueError('Unsupported system')
    expected_sha256 = expected_sha256.strip().lower()
    if expected_sha256 and not re.fullmatch(r'[a-f0-9]{64}', expected_sha256):
        raise ValueError('Invalid expected SHA-256')
    src=Path(source).expanduser().resolve(strict=True)
    if not src.is_file() or not any(within(src,Path(root)) for root in source_roots):
        raise ValueError('Source outside configured roots')
    if src.suffix.lower() not in SYSTEMS[system].extensions:
        raise ValueError('Extension incompatible with system')
    require_safe_content_root(install_root)
    require_available_content_root(install_root)
    root=Path(install_root).expanduser().resolve(strict=True)
    require_safe_content_root(root)
    require_available_content_root(root)
    if not root.is_dir(): raise NotADirectoryError('Install root must already exist')
    dest_dir=root/SYSTEMS[system].folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    if not within(dest_dir,root): raise ValueError('Unsafe destination')
    target=dest_dir/src.name
    if target.is_symlink() or not within(target,root): raise ValueError('Unsafe destination')
    staging=dest_dir/'.romdeck-staging'
    staging.mkdir(exist_ok=True)
    if staging.is_symlink() or not within(staging,root): raise ValueError('Unsafe staging')
    token=hashlib.sha256(str(src).encode()).hexdigest()[:24]
    part=staging/(token+'.part')
    manifest=staging/(token+'.part.json')
    replacement_journal=staging/(token+'.replace.json')
    if part.is_symlink() or manifest.is_symlink(): raise ValueError('Unsafe staging file')
    _recover_replacement(replacement_journal,target,root)
    if target.exists() and target.resolve()==src:
        sha = _digest(src, cancel)
        if expected_sha256 and sha != expected_sha256: raise ValueError('SHA-256 mismatch')
        return {'state':'already-in-place','path':str(target),'sha256':sha,'bytes':src.stat().st_size}
    if target.exists() and not replace:
        if (allow_identical and target.is_file()
                and target.stat().st_size==src.stat().st_size):
            source_sha=_digest(src,cancel);target_sha=_digest(target,cancel)
            if source_sha==target_sha:
                if expected_sha256 and source_sha!=expected_sha256:
                    raise ValueError('SHA-256 mismatch')
                return {'state':'already-installed-identical','path':str(target),
                        'sha256':target_sha,'bytes':target.stat().st_size}
        raise FileExistsError('Already installed; explicit replace required')
    stat=src.stat()
    descriptor={'source':str(src),'target':str(target),'size':stat.st_size,'mtime_ns':stat.st_mtime_ns}
    offset=0
    if part.exists() and manifest.exists():
        try:
            prior=json.loads(manifest.read_text())
            if prior==descriptor and part.stat().st_size<=stat.st_size:
                offset=part.stat().st_size
                # Never trust an existing staging prefix after restart.
                if not _same_prefix(src,part,offset): offset=0
        except (OSError,ValueError): offset=0
    linked=False
    if consume_source and not part.exists() and not part.is_symlink():
        try:
            if src.stat().st_dev==dest_dir.stat().st_dev:
                os.link(src,part);linked=True;offset=stat.st_size
        except OSError:
            linked=False
    free=shutil.disk_usage(dest_dir).free
    if not linked and free < stat.st_size-offset+16*1024*1024:
        raise OSError('Insufficient free space')
    manifest.write_text(json.dumps(descriptor),encoding='utf-8')
    # A previously unrelated stage is never trusted; truncate when prefix invalid.
    mode='ab' if offset else 'wb'
    copy_started=time.monotonic()
    copy_initial=offset
    if linked:
        if progress: progress(90,'copy',100,'Fichier téléchargé rattaché à la bibliothèque')
    else:
      with src.open('rb') as reader, part.open(mode) as writer:
          reader.seek(offset)
          while chunk:=reader.read(CHUNK):
              if cancel is not None and cancel.is_set():
                  raise InterruptedError('Import paused; staging kept for resume')
              writer.write(chunk); offset+=len(chunk)
              if progress: progress(min(90,offset/stat.st_size*90 if stat.st_size else 90),
                                    'copy',min(100,offset/stat.st_size*100 if stat.st_size else 100),
                                    transfer_detail(offset,stat.st_size,time.monotonic()-copy_started,
                                                    copy_initial))
          writer.flush(); os.fsync(writer.fileno())
    if progress: progress(92,'verify',20,'Vérification SHA-256')
    expected_sha256=expected_sha256.lower()
    sha=_digest(part,cancel)
    if expected_sha256 and sha!=expected_sha256:
        part.unlink(missing_ok=True); manifest.unlink(missing_ok=True)
        raise ValueError('SHA-256 mismatch: staging removed')
    # Lot 16: the copy reads an open file, so a source deleted meanwhile was only noticed
    # here, as a bare « No such file or directory ».
    try: after=src.stat()
    except FileNotFoundError: raise RuntimeError('Source removed during copy; staging retained') from None
    if (after.st_size,after.st_mtime_ns)!=(stat.st_size,stat.st_mtime_ns):
        raise RuntimeError('Source changed during copy; staging retained')
    if cancel is not None and cancel.is_set(): raise InterruptedError('Import cancelled before commit')
    backup = None
    if target.is_symlink(): raise ValueError('Unsafe destination')
    if target.exists():
        if not replace: raise FileExistsError('Destination appeared during import')
        # Never destroy previous data; timestamped backup is deliberately retained.
        backup=dest_dir/(target.name+'.romdeck-backup-'+str(int(time.time_ns())))
        _write_json_atomic(replacement_journal,{
            'version':1,'target':str(target),'backup':str(backup),
            'staged_sha256':sha,'created_at_ns':time.time_ns(),
        })
        os.replace(target,backup)
    try:
        # publish creates atomically and fails if a competing writer created target.
        if replace:
            os.replace(part,target)
        else:
            publish(part,target)
    except OSError:
        if backup is not None and not target.exists():
            os.replace(backup,target)
        replacement_journal.unlink(missing_ok=True)
        raise
    replacement_journal.unlink(missing_ok=True)
    manifest.unlink(missing_ok=True)
    if progress: progress(100,'complete',100,'Import vérifié')
    return {'state':'installed','path':str(target),'sha256':sha,'bytes':stat.st_size}


def _digest(path: Path, cancel=None) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        while data:=f.read(CHUNK):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Verification interrupted')
            h.update(data)
    return h.hexdigest()


def _same_prefix(source: Path, part: Path, count: int) -> bool:
    with source.open('rb') as src, part.open('rb') as staged:
        remaining=count
        while remaining:
            a=src.read(min(CHUNK,remaining)); b=staged.read(len(a))
            if not a or a!=b: return False
            remaining-=len(a)
    return True


def _write_json_atomic(path: Path, payload: dict):
    """Persist a tiny recovery record before the irreversible commit boundary."""
    tmp=path.with_name(path.name+'.tmp')
    if path.is_symlink() or tmp.is_symlink(): raise ValueError('Unsafe replacement journal')
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as stream:
        json.dump(payload,stream,separators=(',',':'))
        stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,path)
    directory_fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(directory_fd)
    finally: os.close(directory_fd)


def _recover_replacement(journal: Path, target: Path, root: Path):
    """Close a prior interrupted replacement without guessing or deleting data."""
    if not journal.exists(): return
    if journal.is_symlink(): raise ValueError('Unsafe replacement journal')
    try: record=json.loads(journal.read_text(encoding='utf-8'))
    except (OSError,ValueError) as exc: raise RuntimeError('Replacement recovery journal is invalid') from exc
    if not isinstance(record,dict) or record.get('version')!=1:
        raise RuntimeError('Replacement recovery journal is unsupported')
    recorded_target=Path(str(record.get('target') or '')).resolve()
    backup=Path(str(record.get('backup') or '')).resolve()
    if (recorded_target!=target.resolve() or not within(recorded_target,root)
            or not within(backup,root) or backup.parent!=target.parent
            or not backup.name.startswith(target.name+'.romdeck-backup-')):
        raise RuntimeError('Replacement recovery journal paths are unsafe')
    if target.exists():
        # Publication completed before the interruption. The backup is retained.
        journal.unlink()
        return
    if not backup.is_file() or backup.is_symlink():
        raise RuntimeError('Interrupted replacement needs manual recovery')
    os.replace(backup,target)
    journal.unlink()


def recover_replacements(install_root: Path):
    """Recover bounded, owned replacement journals after a backend restart."""
    raw=Path(install_root).expanduser()
    if not str(install_root) or not raw.is_dir():
        return {'state':'unconfigured','recovered':0,'completed':0,'blocked':0}
    try:
        require_safe_content_root(raw)
    except ValueError:
        return {'state':'blocked','recovered':0,'completed':0,'blocked':1,
                'reason':'unsafe_install_root'}
    root=raw.resolve()
    try:
        require_safe_content_root(root)
    except ValueError:
        return {'state':'blocked','recovered':0,'completed':0,'blocked':1,
                'reason':'unsafe_install_root'}
    journals=[]
    for system in SYSTEMS.values():
        staging=root/system.folder/'.romdeck-staging'
        if staging.is_dir() and not staging.is_symlink():
            journals.extend(sorted(staging.glob('*.replace.json')))
            if len(journals)>MAX_RECOVERY_JOURNALS:
                return {'state':'blocked','recovered':0,'completed':0,'blocked':len(journals),
                        'reason':'too_many_recovery_journals'}
    recovered=completed=blocked=0
    for journal in journals:
        try:
            record=json.loads(journal.read_text(encoding='utf-8'))
            target=Path(str(record.get('target') or '')) if isinstance(record,dict) else Path('')
            existed=target.is_file() and not target.is_symlink()
            _recover_replacement(journal,target,root)
            if existed: completed+=1
            else: recovered+=1
        except (OSError,RuntimeError,ValueError):
            blocked+=1
    return {'state':'blocked' if blocked else 'ready','recovered':recovered,
            'completed':completed,'blocked':blocked}
