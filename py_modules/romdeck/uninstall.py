"""Explicit, ownership-aware ROM uninstall with stale-preview protection."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import time

from .database import Database
from .installer import within


def _row(db: Database, rom_id: str):
    rows=db.query('''SELECT r.*,s.app_id,s.ownership,c.rom_id AS controller_profile,
      (SELECT NULLIF(g.title,'') FROM catalog_games g WHERE g.id=r.catalog_game_id) AS catalog_title
      FROM roms r LEFT JOIN steam_shortcuts s ON s.rom_id=r.id
      LEFT JOIN controller_profiles c ON c.rom_id=r.id WHERE r.id=?''',(rom_id,))
    return rows[0] if rows else None


def _token(row: dict, path: Path) -> str:
    try: info=path.stat()
    except OSError: size=mtime=-1
    else: size=info.st_size;mtime=info.st_mtime_ns
    payload={key:row.get(key) for key in
             ('id','path','sha256','installed','present','managed_file','app_id','ownership')}
    payload.update(size=size,mtime_ns=mtime)
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def folder_game_directory(path: Path, root: Path) -> Path | None:
    """The folder of a game ROMDeck imported whole (installer.import_rom_folder), proven by
    its marker naming this entry file. A folder without the marker is never taken."""
    from .installer import FOLDER_GAME_MARKER
    from .systems import SYSTEMS
    parent=path.parent;marker=parent/FOLDER_GAME_MARKER
    try:
        if (parent.is_symlink() or not parent.is_dir() or marker.is_symlink() or not marker.is_file()
                or parent.parent.name not in {system.folder for system in SYSTEMS.values()}
                or not within(parent,root) or parent.parent.resolve()==root
                or marker.read_text(encoding='ascii').strip()!=path.name):
            return None
    except (OSError,UnicodeError):
        return None
    return parent


def _tree_files(folder: Path) -> list[Path]:
    files=[]
    for current,_dirs,names in os.walk(folder,followlinks=False):
        files.extend(Path(current)/name for name in names if not (Path(current)/name).is_symlink())
    return files


def bundle_directory(path: Path, root: Path) -> Path | None:
    """The folder of a CUE/BIN disc imported as one bundle (installer.import_rom_bundle):
    `<root>/<console>/<cue stem>/` holding exactly one .cue and the .bin tracks it names.
    Uninstalling only the .cue left 683 MiB of tracks behind (test machine, 17/11/2026)."""
    from .discs import MAX_CUE_FILES
    from .systems import SYSTEMS
    import re
    parent=path.parent
    try:
        if (parent.is_symlink() or not parent.is_dir() or parent.parent.name not in
                {system.folder for system in SYSTEMS.values()} or not within(parent,root)
                or parent.parent.resolve()==root):
            return None
        entries=list(parent.iterdir())
    except OSError:
        return None
    if not 2<=len(entries)<=MAX_CUE_FILES+1 or path not in entries: return None
    if any(entry.is_symlink() or not entry.is_file() for entry in entries): return None
    playlists=[entry for entry in entries if entry.suffix.lower()=='.m3u']
    if len(playlists)==1 and len(entries)<=9 and playlists[0].stem==parent.name and path==playlists[0]:
        # A floppy set (Amiga): its .m3u names exactly the other files of the folder.
        from .discs import FLOPPY_SET_SYSTEMS, read_playlist
        if parent.parent.name not in {SYSTEMS[system].folder for system in FLOPPY_SET_SYSTEMS}: return None
        listed={name.lower() for name in read_playlist(path)}
        return parent if listed=={entry.name.lower() for entry in entries if entry!=path} else None
    cues=[entry for entry in entries if entry.suffix.lower()=='.cue']
    bins={entry.name.lower() for entry in entries if entry.suffix.lower()=='.bin'}
    if len(cues)!=1 or len(bins)!=len(entries)-1 or cues[0].stem!=parent.name: return None
    try: text=cues[0].read_text(encoding='ascii')
    except (OSError,UnicodeError): return None
    references={Path(value.replace('\\','/')).name.lower()
                for value in re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$',text,re.I|re.M)}
    return parent if references==bins else None


def preview(db: Database, rom_id: str, install_root: Path):
    row=_row(db,rom_id)
    if not row:
        return {'ok':False,'allowed':False,'reason':'ROM inconnue'}
    path=Path(row['path']);root=Path(install_root).expanduser()
    blockers=[]
    try: root=root.resolve(strict=True)
    except OSError: blockers.append('Le dossier d’installation configuré est indisponible')
    try:
        resolved=path.resolve(strict=True)
        info=path.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            blockers.append('Le fichier installé n’est pas un fichier régulier sûr')
        if root.is_dir() and not within(resolved,root):
            blockers.append('Le fichier est hors du dossier d’installation ROMDeck')
    except OSError:
        resolved=path
        blockers.append('Le fichier installé est absent ou inaccessible')
    if not row.get('installed') or not row.get('present'):
        blockers.append('Ce jeu n’est pas marqué comme installé')
    if not row.get('managed_file'):
        blockers.append('ROM importée ou antérieure : propriété ROMDeck non prouvée')
    # 30/12/2026 (field report): the profile ROMDeck prepared is its own and is restored with the uninstall (by the
    # service, after confirmation); it no longer blocks it. The preview says so (restoresControllerProfile).
    restores=bool(row.get('controller_profile'))
    size=int(row['size'] or 0)
    folder=folder_game_directory(resolved,root) if not blockers else None
    bundle=folder or (bundle_directory(resolved,root) if not blockers else None)
    # Only the last link frees space: a game still sharing its file with a kept download
    # (import by hard link, alpha.204) frees nothing more until that download is cleaned.
    try:
        files=(_tree_files(folder) if folder is not None else
               [entry for entry in bundle.iterdir() if entry.is_file() and not entry.is_symlink()]
               if bundle is not None else [path])
        size=sum(info.st_size for info in (entry.stat() for entry in files))
        freed=sum(info.st_size for info in (entry.stat() for entry in files) if info.st_nlink<=1)
    except OSError:
        freed=size
    mapping=({'app_id':int(row['app_id']),'ownership':row['ownership']}
             if row.get('app_id') else None)
    return {'ok':not blockers,'allowed':not blockers,'reason':blockers[0] if blockers else '',
            'blockers':blockers,'rom_id':row['id'],'title':row.get('catalog_title') or row['title'],'system':row['system'],
            'bytes':size,'freed_bytes':freed,'bundle':bundle is not None,'managedFile':bool(row.get('managed_file')),
            'steam':mapping,'requiresManagedSteamRemoval':bool(mapping and mapping['ownership']=='managed'),
            'linkedShortcutPreserved':bool(mapping and mapping['ownership']=='linked'),
            'preserves':['saves','BIOS','firmwares','clés','sources téléchargées'],
            'restoresControllerProfile':restores,
            'preview_token':_token(row,resolved)}


def execute(db: Database, rom_id: str, preview_token: str, steam_removed: bool,
            install_root: Path):
    state=preview(db,rom_id,install_root)
    if not state.get('allowed'):
        raise RuntimeError(state.get('reason') or 'Désinstallation refusée')
    if not isinstance(preview_token,str) or preview_token!=state['preview_token']:
        raise RuntimeError('La prévisualisation de désinstallation est périmée')
    if state['requiresManagedSteamRemoval'] and not steam_removed:
        raise RuntimeError('Le raccourci Steam géré doit être retiré et confirmé avant le fichier')
    row=_row(db,rom_id);path=Path(row['path']).resolve(strict=True)
    root=Path(install_root).expanduser().resolve(strict=True)
    trash=root/'.romdeck'/ 'uninstalled'/rom_id
    trash.mkdir(parents=True,exist_ok=True)
    if trash.is_symlink() or not within(trash,root):
        raise RuntimeError('Zone transactionnelle de désinstallation non sûre')
    bundle=folder_game_directory(path,root) or bundle_directory(path,root)
    moved=bundle if bundle is not None else path
    staged=trash/(str(time.time_ns())+'-'+moved.name)
    os.replace(moved,staged)
    try:
        with db.transaction() as con:
            con.execute('UPDATE roms SET installed=0,present=0,managed_file=0,uninstalled_at=? WHERE id=?',(time.time(),rom_id))
            con.execute('DELETE FROM steam_shortcuts WHERE rom_id=?',(rom_id,))
    except BaseException:
        if staged.exists() and not moved.exists(): os.replace(staged,moved)
        raise
    cleanup_pending=False
    try:
        if staged.is_dir() and not staged.is_symlink():
            # A folder game has sub-folders (Xbox 360 RAWFiles/); rmtree never follows links.
            shutil.rmtree(staged)
        else:
            staged.unlink()
        trash.rmdir()
    except OSError:
        cleanup_pending=True
    return {'ok':True,'uninstalled':True,'rom_id':rom_id,'bytes':state['bytes'],
            'steamRemoved':bool(state['requiresManagedSteamRemoval']),
            # The backend cannot reach Steam: « steamRemoved » repeats the caller's statement. A caller
            # outside ROMDeck's screen said True without removing it (test console, 22/11/2026) and the shortcut
            # stayed; the app id tells such a caller which shortcut is its to remove.
            'steamRemovalBy':'caller' if state['requiresManagedSteamRemoval'] else '',
            'steamAppId':int(state['steam']['app_id']) if state['requiresManagedSteamRemoval'] else 0,
            'linkedShortcutPreserved':state['linkedShortcutPreserved'],
            'preserved':state['preserves'],'cleanupPending':cleanup_pending}
