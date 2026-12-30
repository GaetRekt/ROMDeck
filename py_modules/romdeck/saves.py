"""Controller-first, per-game save snapshots with fail-closed restoration."""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import os
import shutil
import stat
import uuid
import zipfile
from .installer import within
from .path_policy import unsafe_content_root
from .storage import external_path_available

LIMIT_BYTES = 2 * 1024**3
LIMIT_FILES = 100_000

def _roots(values):
    result=[]
    for value in values[:32]:
        try:
            root=Path(value).expanduser().resolve(strict=True)
            if (not unsafe_content_root(root) and external_path_available(root) and root.is_dir()
                    and not root.is_symlink()): result.append(root)
        except (OSError,RuntimeError): pass
    return result

def _source(path,allowed_roots):
    src=Path(path).expanduser().resolve(strict=True);roots=_roots(allowed_roots)
    if not src.is_dir() or src.is_symlink() or not any(src==root or within(src,root) for root in roots):
        raise ValueError('Dossier de sauvegarde hors des racines configurées')
    return src

# Save folders named after the emulators that run a console (EmuDeck's « saves/<emulator> » layout). test console, 24/11/2026
# (D5): a Switch game's page listed the folders of every emulator, ten focus stops before « désinstaller ».
SAVE_FOLDER_HINTS={
    'switch':('eden','lichii','yuzu','ryujinx','citron','sudachi','suyu'),'3ds':('azahar','citra','lime3ds'),
    'gc':('dolphin','primehack'),'wii':('dolphin','primehack'),'primehack':('primehack','dolphin'),'wiiu':('cemu',),
    'psx':('duckstation','retroarch'),'ps2':('pcsx2','aethersx2'),'ps3':('rpcs3',),'psp':('ppsspp','retroarch'),
    'psvita':('vita3k',),'nds':('melonds','retroarch'),'dreamcast':('flycast','retroarch'),'naomi':('flycast','retroarch'),
    'atomiswave':('flycast','retroarch'),'xbox':('xemu',),'xbox360':('xenia',),'model3':('supermodel',),'model2':('model2',),
}


def mark_suggested(items, system: str):
    """Flag the folders named after this console's emulators (RetroArch for the rest), and every root itself."""
    names={name.casefold() for name in SAVE_FOLDER_HINTS.get(str(system or ''),('retroarch',))}
    return [{**item,'suggested':item['path']==item['root'] or Path(item['path']).name.casefold() in names} for item in items]


def candidates(allowed_roots):
    """Only roots and direct child folders: never crawl a whole user home."""
    result=[]
    for root in _roots(allowed_roots):
        entries=[root]
        # ROMDeck's own working folders (.romdeck-staging…) are never a save folder (test machine, 16/11/2026).
        try: entries.extend(sorted((p for p in root.iterdir() if p.is_dir() and not p.is_symlink()
                                    and not p.name.startswith('.romdeck')),key=lambda p:p.name.casefold())[:256])
        except OSError: pass
        for path in entries:
            relative='.' if path==root else path.relative_to(root).as_posix()
            result.append({'id':hashlib.sha256(str(path).encode()).hexdigest()[:24],
                           'path':str(path),'label':f'{root.name} / {relative}','root':str(root)})
    return result[:512]

def _follow_roots(allowed_roots):
    """Where a linked folder under a save folder may lead (test console, 26/11/2026): EmuDeck links saves/retroarch/{saves,states}
    to ~/.var/app/org.libretro.RetroArch/config/retroarch/{saves,states}. The configured save roots, and the Flatpak
    emulators' own data (~/.var/app); never a ROM folder or the rest of the home."""
    result=list(_roots(allowed_roots))
    homes={Path.home(),*(Path(value) for value in [os.environ.get('DECKY_USER_HOME')] if value)}
    for home in homes:
        try:
            apps=(home/'.var'/'app').resolve(strict=True)
            if apps.is_dir() and apps not in result: result.append(apps)
        except (OSError,RuntimeError): pass
    return result

def _followed(target,follow):
    return any(target==root or within(target,root) for root in follow)

def _files(source,follow):
    """(relative path, real path, stat) of the regular files under source. A linked folder or file is followed only when
    it leads under `follow`; each folder is read once (device, inode), so a link loop ends."""
    seen=set();stack=[(source,Path())]
    while stack:
        real,logical=stack.pop()
        try: info=real.stat()
        except OSError: continue
        if (info.st_dev,info.st_ino) in seen: continue
        seen.add((info.st_dev,info.st_ino))
        try: entries=sorted(os.scandir(real),key=lambda entry:entry.name)
        except OSError: continue
        for entry in entries:
            path=real/entry.name;relative=logical/entry.name
            try:
                if entry.is_symlink():
                    target=path.resolve(strict=True)
                    if not _followed(target,follow): continue
                    if target.is_dir(): stack.append((target,relative))
                    elif target.is_file(): yield relative,target,target.stat()
                elif entry.is_dir(follow_symlinks=False): stack.append((path,relative))
                elif entry.is_file(follow_symlinks=False): yield relative,path,entry.stat(follow_symlinks=False)
            except (OSError,RuntimeError): continue

EMPTY_SNAPSHOT='Ce dossier ne contient aucun fichier de sauvegarde : aucun instantané n’a été créé'

def _archive(source,destination,exclude=frozenset(),follow=(),allow_empty=False):
    if not destination.parent.is_dir(): raise ValueError('Dossier de snapshots absent')
    if destination.exists(): raise FileExistsError('Snapshot déjà présent')
    count=0;size=0
    # code review, 25/11/2026: the ZIP was written under its final name, so the save list showed it (and
    # inspect_snapshot failed on it) before it was complete. It is written as a hidden .part, then renamed.
    partial=destination.with_name(f'.{destination.name}.part')
    try:
        with zipfile.ZipFile(partial,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as archive:
            for relative,path,info in _files(source,tuple(follow)):
                if not stat.S_ISREG(info.st_mode): continue
                # mGBA/melonDS save beside the ROM: a linked ROM folder must not pull the
                # library's games into every snapshot (21.7 MB for a few KiB of saves).
                if (str(source/relative) in exclude or str(path) in exclude
                        or any(part.startswith('.romdeck') for part in relative.parts)): continue
                size+=info.st_size;count+=1
                if size>LIMIT_BYTES or count>LIMIT_FILES: raise ValueError('Limite du snapshot dépassée')
                archive.write(path,relative.as_posix())
        # test console, 26/11/2026: two snapshots of 22 bytes (empty ZIPs) were listed as saves. A snapshot with no file is not one.
        if count==0 and not allow_empty: raise ValueError(EMPTY_SNAPSHOT)
        os.chmod(partial,0o600)
        if destination.exists(): raise FileExistsError('Snapshot déjà présent')
        os.replace(partial,destination)
    except BaseException:
        partial.unlink(missing_ok=True);raise
    return {'archive':str(destination),'files':count,'bytes_uncompressed':size,'bytes':destination.stat().st_size}

def snapshot(source,allowed_roots,destination):
    return _archive(_source(source,allowed_roots),Path(destination).expanduser().resolve(),follow=_follow_roots(allowed_roots))

def create_snapshot(rom_id,source,allowed_roots,storage,reason='manual',exclude=()):
    src=_source(source,allowed_roots);folder=Path(storage)/rom_id
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    target=folder/f'{stamp}-{reason}-{uuid.uuid4().hex[:8]}.zip'
    # The copy made before a restore may be empty (restoring into an empty folder).
    result=_archive(src,target,frozenset(str(Path(value)) for value in exclude),_follow_roots(allowed_roots),reason=='pre-restore')
    return {**result,'id':target.name,'createdAt':target.stat().st_mtime,'reason':reason}

def list_snapshots(rom_id,storage):
    folder=Path(storage)/rom_id
    if not folder.is_dir(): return []
    result=[]
    for path in sorted(folder.glob('*.zip'),key=lambda p:p.stat().st_mtime,reverse=True)[:100]:
        try:
            info=path.stat()
            if path.is_symlink() or not stat.S_ISREG(info.st_mode): continue
            result.append({'id':path.name,'createdAt':info.st_mtime,'bytes':info.st_size,
                           'reason':'pre-restore' if '-pre-restore-' in path.name else 'manual'})
        except OSError: pass
    return result

def _safe_archive(storage,rom_id,snapshot_id):
    if not snapshot_id or len(snapshot_id)>160 or Path(snapshot_id).name!=snapshot_id or not snapshot_id.endswith('.zip'):
        raise ValueError('Identité de snapshot invalide')
    folder=(Path(storage)/rom_id).resolve();archive=(folder/snapshot_id).resolve(strict=True)
    if archive.parent!=folder or archive.is_symlink() or not archive.is_file(): raise ValueError('Snapshot introuvable')
    return archive

def inspect_snapshot(storage,rom_id,snapshot_id):
    archive=_safe_archive(storage,rom_id,snapshot_id);count=0;size=0
    digest=hashlib.sha256()
    with archive.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''): digest.update(chunk)
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            parts=Path(item.filename).parts;mode=(item.external_attr>>16)&0xFFFF
            if (not item.filename or item.filename.startswith('/') or '..' in parts or item.is_dir()
                    or stat.S_ISLNK(mode) or item.flag_bits&1): raise ValueError('Snapshot contient une entrée non sûre')
            count+=1;size+=item.file_size
            if count>LIMIT_FILES or size>LIMIT_BYTES: raise ValueError('Limite du snapshot dépassée')
    return {'id':snapshot_id,'files':count,'bytesUncompressed':size,'bytes':archive.stat().st_size,'sha256':digest.hexdigest()}

def restore(storage,rom_id,snapshot_id,source,allowed_roots,expected_sha256,exclude=()):
    """Write the snapshot's files back over the current ones; delete nothing.

    The folder was formerly swapped whole, which erased everything the snapshot did
    not contain: ROMs beside their saves (mGBA, melonDS) or the other games of a
    shared emulator save folder (test machine, 16/11/2026). Every file is staged, then
    replaced atomically; files absent from the snapshot are left untouched and the
    pre-restore backup keeps the state before restoring.
    """
    src=_source(source,allowed_roots);archive=_safe_archive(storage,rom_id,snapshot_id)
    inspected=inspect_snapshot(storage,rom_id,snapshot_id)
    if inspected['sha256']!=expected_sha256: raise ValueError('Snapshot modifié depuis la confirmation')
    backup=create_snapshot(rom_id,str(src),allowed_roots,storage,'pre-restore',exclude);follow=_follow_roots(allowed_roots)
    stage=src.parent/f'.{src.name}.romdeck-restore-{uuid.uuid4().hex}'
    stage.mkdir(mode=0o700)
    written=0
    try:
        staged=[]
        with zipfile.ZipFile(archive) as bundle:
            for item in bundle.infolist():
                if item.is_dir(): continue
                target=(stage/item.filename).resolve()
                if not within(target,stage): raise ValueError('Entrée de snapshot hors staging')
                destination=(src/item.filename).resolve()
                # Through a linked folder (EmuDeck), the file lives where the snapshot read it: under the same follow roots.
                if not (within(destination,src) or _followed(destination,follow)):
                    raise ValueError('Entrée de snapshot hors du dossier')
                # Lot 16: checked while staging, before any file is replaced (a folder in a
                # save's place stopped the restore halfway, other saves already overwritten).
                if destination.exists() and not destination.is_file(): raise ValueError('Destination de restauration non régulière')
                target.parent.mkdir(parents=True,exist_ok=True)
                with bundle.open(item) as reader,target.open('xb') as writer: shutil.copyfileobj(reader,writer,1024*1024)
                staged.append((target,destination))
        written=_replace_all(staged,stage,backup['id'])
    except _RestoreKept:
        raise
    except BaseException:
        shutil.rmtree(stage,ignore_errors=True)
        raise
    shutil.rmtree(stage,ignore_errors=True)
    return {'ok':True,'restored':snapshot_id,'files':inspected['files'],'written':written,'backup':backup['id']}


class _RestoreKept(RuntimeError):
    """The undo itself failed: the staging folder, which holds the player's files as they were, is kept."""


def _replace_all(staged,stage,backup_id):
    """All or nothing (cross-review 25/11/2026: an I/O error at the second replacement left one save restored and the
    other recent). Each current file is kept aside first (hard link, or a copy where links are not supported), then
    replaced atomically; on any error the files already replaced get their previous content back, and files the snapshot
    added are moved back into the staging folder. Nothing of the player's is deleted."""
    kept=stage/'.romdeck-before';done=[]
    try:
        for index,(target,destination) in enumerate(staged):
            destination.parent.mkdir(parents=True,exist_ok=True)
            if destination.exists() and not destination.is_file(): raise ValueError('Destination de restauration non régulière')
            before=None
            if destination.exists():
                before=kept/str(index);kept.mkdir(mode=0o700,exist_ok=True)
                try: os.link(destination,before)
                except OSError: shutil.copy2(destination,before)
            done.append((target,destination,before))
            os.replace(target,destination)
        return len(done)
    except BaseException as error:
        failed=[]
        for target,destination,before in reversed(done):
            try:
                # The entry whose replacement failed is undone too: its kept copy is its own current content.
                if before is not None: os.replace(before,destination)
                elif destination.exists(): os.replace(destination,target)
            except OSError: failed.append(str(destination))
        if failed:
            raise _RestoreKept(f'Restauration interrompue et retour arrière incomplet ({len(failed)} fichier(s)) : '
                               f'les fichiers d’avant sont gardés dans {kept} et la copie avant restauration est {backup_id}') from error
        raise RuntimeError(f'Restauration annulée, rien n’a changé : {error}. Copie avant restauration : {backup_id}') from error
