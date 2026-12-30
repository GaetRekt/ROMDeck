"""Choose where standalone emulators keep saves (17/11/2026: « rends réglables les
sauvegardes de chaque émulateur »).

Only emulators whose own config names its save folders with one key each are handled, from
their sources: DuckStation (`[MemoryCards] Directory`, `[Folders] SaveStates`) and PCSX2
(`[Folders] MemoryCards`, `[Folders] Savestates`); both accept an absolute path. Changing a
folder edits only those two keys after a backup of the file, copies the existing saves into
the new folder without overwriting, and never deletes. The emulator must be closed: both
rewrite their config on exit. Going back restores the emulator's own relative folders."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from .path_policy import require_safe_content_root
from .runtime_process import flatpak_app_running

GC_REGIONS = ('USA','EUR','JAP')


def _plain(default: str, sub: str):
    """One key naming one folder (relative to the data root by default)."""
    def dirs(value, data_root):
        path=Path(value or default)
        return {'': path if path.is_absolute() else data_root/path}
    return {'default':default,'value':lambda folder:str(Path(folder)/sub),'dirs':dirs,'pattern':None}


def _gci(card: str):
    """Dolphin GCI folder: « /base/<REGION> » form, default <GC>/<REGION>/Card X (MainSettings.cpp)."""
    def dirs(value, data_root):
        if value:
            base=Path(value)
            if base.name in GC_REGIONS: base=base.parent
            return {region:base/region for region in GC_REGIONS}
        return {region:data_root/'GC'/region/f'Card {card}' for region in GC_REGIONS}
    return {'default':'','value':lambda folder:str(Path(folder)/'GC'/f'Card {card}'/'USA'),'dirs':dirs,'pattern':None}


def _raw_card(card: str):
    """Dolphin raw memory card files MemoryCardX.<REGION>.raw (default in <GC>)."""
    def dirs(value, data_root):
        return {'':Path(value).parent if value else data_root/'GC'}
    return {'default':'','value':lambda folder:str(Path(folder)/'GC'/f'MemoryCard{card}.USA.raw'),
            'dirs':dirs,'pattern':f'MemoryCard{card}.*.raw'}


def _files(sub: str, pattern: str):
    """Flycast: user path checked first, default writable data folder otherwise (oslib.cpp)."""
    def dirs(value, data_root):
        return {'':Path(value) if value else data_root}
    return {'default':'','value':lambda folder:str(Path(folder)/sub),'dirs':dirs,'pattern':pattern}


# emulator: label, flatpak app id, process names, [(config file, data root)], keys
EMULATORS = {
  'duckstation': {'label':'DuckStation (PS1)','app_id':'org.duckstation.DuckStation','process':('duckstation',),
    'configs':(('.local/share/duckstation/settings.ini','.local/share/duckstation'),
               ('.var/app/org.duckstation.DuckStation/config/duckstation/settings.ini',
                '.var/app/org.duckstation.DuckStation/config/duckstation')),
    'keys':(('MemoryCards','Directory',_plain('memcards','saves')),('Folders','SaveStates',_plain('savestates','states')))},
  'pcsx2': {'label':'PCSX2 (PS2)','app_id':'net.pcsx2.PCSX2','process':('pcsx2',),
    'configs':(('.var/app/net.pcsx2.PCSX2/config/PCSX2/inis/PCSX2.ini','.var/app/net.pcsx2.PCSX2/config/PCSX2'),
               ('.config/PCSX2/inis/PCSX2.ini','.config/PCSX2')),
    'keys':(('Folders','MemoryCards',_plain('memcards','saves')),('Folders','Savestates',_plain('sstates','states')))},
  'dolphin-emu': {'label':'Dolphin (GameCube, Wii)','app_id':'org.DolphinEmu.dolphin-emu','process':('dolphin-emu',),
    'configs':(('.var/app/org.DolphinEmu.dolphin-emu/config/dolphin-emu/Dolphin.ini',
                '.var/app/org.DolphinEmu.dolphin-emu/data/dolphin-emu'),
               ('.config/dolphin-emu/Dolphin.ini','.local/share/dolphin-emu')),
    'keys':(('Core','GCIFolderAPath',_gci('A')),('Core','GCIFolderBPath',_gci('B')),
            ('Core','MemcardAPath',_raw_card('A')),('Core','MemcardBPath',_raw_card('B')),
            ('General','NANDRootPath',{'default':'','value':lambda folder:str(Path(folder)/'Wii'),
              'dirs':lambda value,data_root:{'':Path(value) if value else data_root/'Wii'},'pattern':None}))},
  'flycast': {'label':'Flycast (Dreamcast)','app_id':'org.flycast.Flycast','process':('flycast',),
    'configs':(('.var/app/org.flycast.Flycast/config/flycast/emu.cfg','.var/app/org.flycast.Flycast/data/flycast'),
               ('.config/flycast/emu.cfg','.local/share/flycast')),
    'keys':(('config','Dreamcast.VMUPath',_files('saves','*vmu_save*.bin')),
            ('config','Dreamcast.SavestatePath',_files('states','*.state')))},
}
# Not offered, from their sources: PPSSPP fixes its memory stick to ~/.config/ppsspp on Linux
# (memstick_dir.txt is read on Android/UWP only); RPCS3 (dev_hdd0), Cemu (mlc01) and Azahar
# (sdmc) keep installed titles in the same folder as saves; Ryujinx has no save folder setting.
NOT_CONFIGURABLE = {
  'ppsspp':'PPSSPP fixe sa carte mémoire dans ~/.config/ppsspp sous Linux',
  'rpcs3':'RPCS3 range les sauvegardes avec les jeux installés (dev_hdd0)',
  'cemu':'Cemu range les sauvegardes avec les titres installés (mlc01)',
  'azahar':'Azahar range les sauvegardes avec les titres installés (sdmc)',
  'ryujinx':'Ryujinx n’a pas de réglage pour le dossier des sauvegardes',
  'xemu':'xemu enregistre dans son disque dur virtuel, placé par ROMDeck dans ses données',
}
UNSAFE_FOLDER_CHARS = '\n\r\x00;:"='
MAX_CONFIG = 4*1024*1024
MAX_COPIED = 20000


def _ini_get(text: str, section: str, key: str) -> str | None:
    current=None
    for line in text.splitlines():
        stripped=line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            current=stripped[1:-1].strip();continue
        if current is not None and current.lower()==section.lower() and '=' in stripped:
            name,value=stripped.split('=',1)
            if name.strip().lower()==key.lower(): return value.strip()
    return None


def _ini_set(text: str, section: str, key: str, value: str) -> str:
    lines=text.splitlines();header=f'[{section}]';start=None;end=len(lines)
    for index,line in enumerate(lines):
        stripped=line.strip()
        if stripped.lower()==header.lower(): start=index+1;continue
        if start is not None and stripped.startswith('[') and stripped.endswith(']'):
            end=index;break
    entry=f'{key} = {value}'
    if start is None:
        if lines and lines[-1].strip(): lines.append('')
        lines.extend((header,entry,''));return '\n'.join(lines)+'\n'
    for index in range(start,end):
        name,sep,_=lines[index].partition('=')
        if sep and name.strip().lower()==key.lower():
            lines[index]=entry;return '\n'.join(lines)+'\n'
    lines.insert(end,entry);return '\n'.join(lines)+'\n'


def _config(home: Path, emulator: str):
    spec=EMULATORS[emulator]
    for relative,root in spec['configs']:
        path=Path(home)/relative
        if path.is_file() and not path.is_symlink():
            return path,Path(home)/root
    return None,None


def _running(spec: dict) -> bool:
    if spec['app_id'] and flatpak_app_running(spec['app_id']): return True
    try: entries=os.listdir('/proc')
    except OSError: return False
    for entry in entries:
        if not entry.isdigit(): continue
        try: name=Path('/proc',entry,'comm').read_text().strip().lower()
        except OSError: continue
        if any(name.startswith(process) for process in spec['process']): return True
    return False


def _current(text: str, data_root: Path, spec: dict) -> list[dict]:
    """Per key: its value now and the folders it designates."""
    result=[]
    for section,key,item in spec['keys']:
        value=_ini_get(text,section,key)
        if value is None: value=item['default']
        result.append({'section':section,'key':key,'item':item,'value':value,
                       'dirs':item['dirs'](value,data_root)})
    return result


def status(home: Path, save_root: str = '') -> list[dict]:
    """Each handled emulator found on this machine, with its current folders."""
    result=[]
    for emulator,spec in EMULATORS.items():
        config,data_root=_config(home,emulator)
        if config is None: continue
        try: text=config.read_text(encoding='utf-8',errors='replace') if config.stat().st_size<=MAX_CONFIG else ''
        except OSError: continue
        current=_current(text,data_root,spec)
        folders=[]
        for entry in current:
            for path in entry['dirs'].values():
                if str(path) not in folders: folders.append(str(path))
        custom=any(entry['value']!=entry['item']['default'] for entry in current)
        result.append({'emulator':emulator,'label':spec['label'],'config':str(config),
                       'folders':folders[:8],'saves':folders[0] if folders else '',
                       'states':folders[1] if len(folders)>1 else '','custom':custom,
                       'suggested':str(Path(save_root)/emulator) if save_root else ''})
    return result


def _copy_missing(source: Path, target: Path, pattern: str | None = None) -> tuple[int,int]:
    copied=kept=0
    if source.is_symlink() or not source.is_dir(): return 0,0
    try:
        if source.resolve()==target.resolve(): return 0,0
        if target.resolve().is_relative_to(source.resolve()):
            # The walk would descend into what it is writing.
            raise ValueError('Le nouveau dossier est à l’intérieur de l’ancien dossier de sauvegardes')
    except OSError:
        return 0,0
    for current,directories,names in os.walk(source,followlinks=False):
        relative=Path(current).relative_to(source)
        if pattern is not None:
            directories[:]=[]   # flat file family (Flycast VMUs, Dolphin raw cards)
            names=[name for name in names if Path(name).match(pattern)]
        for name in names:
            origin=Path(current)/name;destination=target/relative/name
            if origin.is_symlink() or not origin.is_file(): continue
            if destination.exists() or destination.is_symlink(): kept+=1;continue
            destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(origin,destination);copied+=1
            if copied>=MAX_COPIED: raise ValueError('Trop de fichiers de sauvegarde à copier')
    return copied,kept


def _flatpak_app(home: Path, config: Path, spec: dict) -> str:
    """The Flatpak app id when this config belongs to the emulator's Flatpak, else ''."""
    app_id=spec['app_id']
    try: config.relative_to(Path(home)/'.var/app'/app_id)
    except ValueError: return ''
    return app_id


def _grants_file(state_dir) -> Path | None:
    return Path(state_dir)/'flatpak-save-grants.json' if state_dir else None


def _load_grants(state_dir) -> dict:
    path=_grants_file(state_dir)
    try: value=json.loads(path.read_text()) if path and path.is_file() else {}
    except (OSError,ValueError): value={}
    return value if isinstance(value,dict) else {}


def _save_grants(state_dir, grants: dict) -> None:
    path=_grants_file(state_dir)
    if path is None: return
    path.parent.mkdir(parents=True,exist_ok=True)
    staging=path.with_name(path.name+'.tmp');staging.write_text(json.dumps(grants,sort_keys=True))
    os.replace(staging,path)


def _grant(app_id: str, folder: Path) -> None:
    """User-level Flatpak permission for the chosen folder (as EmuDeck does): without it the
    sandbox cannot open the memory cards (test machine, 17/11/2026: PCSX2 « Memory Card Read
    Failed … write-protected folder »). It also covers launches outside ROMDeck."""
    flatpak=shutil.which('flatpak') or '/usr/bin/flatpak'
    completed=subprocess.run([flatpak,'override','--user',f'--filesystem={folder}',app_id],
                             stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=30)
    if completed.returncode!=0:
        raise RuntimeError('Autorisation Flatpak refusée pour le dossier de sauvegarde')


def _revoke(home: Path, app_id: str, folder: str) -> None:
    """Remove only the filesystem entry ROMDeck added from the user override file."""
    path=Path(home)/'.local/share/flatpak/overrides'/app_id
    if path.is_symlink() or not path.is_file(): return
    lines=path.read_text(encoding='utf-8').splitlines();changed=False
    for index,line in enumerate(lines):
        key,sep,value=line.partition('=')
        if sep and key.strip()=='filesystems':
            entries=[item for item in value.split(';') if item]
            kept=[item for item in entries if item not in (folder,folder+':rw')]
            if kept!=entries: lines[index]='filesystems='+';'.join(kept)+(';' if kept else '');changed=True
    if changed:
        staging=path.with_name(path.name+'.romdeck-tmp')
        staging.write_text('\n'.join(lines)+'\n',encoding='utf-8');os.replace(staging,path)


def set_folder(home: Path, emulator: str, folder: str, state_dir=None) -> dict:
    """Point the emulator's saves and states to <folder>/{saves,states}, or back to its own
    folders when ``folder`` is empty."""
    if emulator not in EMULATORS: raise ValueError('Émulateur non pris en charge pour ce réglage')
    spec=EMULATORS[emulator]
    config,data_root=_config(home,emulator)
    if config is None:
        raise ValueError(f'Configuration de {spec["label"]} introuvable : lancer l’émulateur une première fois')
    if _running(spec):
        raise RuntimeError(f'{spec["label"]} est ouvert : le fermer avant de changer ses dossiers')
    folder=(folder or '').strip()
    if folder:
        # ';' separates Flatpak override entries and ':' starts an access mode: a folder named
        # « /x;/ » would otherwise open the whole filesystem to the emulator.
        if not folder.startswith('/') or any(char in folder for char in UNSAFE_FOLDER_CHARS):
            raise ValueError('Dossier de sauvegarde invalide')
        require_safe_content_root(folder,home)
    text=config.read_text(encoding='utf-8')
    if len(text)>MAX_CONFIG: raise ValueError('Configuration anormalement volumineuse')
    current=_current(text,data_root,spec)
    app_id=_flatpak_app(home,config,spec)
    grants=_load_grants(state_dir)
    if folder and app_id:
        _grant(app_id,Path(folder))
        recorded=grants.setdefault(app_id,[])
        if folder not in recorded: recorded.append(folder)
        _save_grants(state_dir,grants)
    copied=kept=0;updated=text;targets=[]
    for entry in current:
        item=entry['item']
        value=item['value'](folder) if folder else item['default']
        destinations=item['dirs'](value,data_root)
        for label,source in entry['dirs'].items():
            target=destinations.get(label)
            if target is None: continue
            if source.is_dir():
                target.mkdir(parents=True,exist_ok=True)
                done,present=_copy_missing(source,target,item['pattern']);copied+=done;kept+=present
            elif folder:
                target.mkdir(parents=True,exist_ok=True)
            if str(target) not in targets: targets.append(str(target))
        updated=_ini_set(updated,entry['section'],entry['key'],value)
    backup=None
    if updated!=text:
        backup=config.with_name(config.name+f'.romdeck-backup-{int(time.time())}')
        shutil.copy2(config,backup)
        staging=config.with_name(config.name+'.romdeck-tmp')
        staging.write_text(updated,encoding='utf-8')
        os.replace(staging,config)
    if app_id and grants.get(app_id):
        # Only the current folder keeps the access ROMDeck granted: moving from A to B used to
        # leave A open to the sandbox as well (audit B-03, 17/11/2026).
        for granted in [item for item in grants.get(app_id,[]) if item!=folder]:
            _revoke(home,app_id,granted);grants[app_id].remove(granted)
        if not grants[app_id]: grants.pop(app_id,None)
        _save_grants(state_dir,grants)
    return {'ok':True,'emulator':emulator,'copied':copied,'already_present':kept,'flatpak_grant':bool(folder and app_id),
            'backup':str(backup) if backup else '','saves':targets[0] if targets else '',
            'states':targets[1] if len(targets)>1 else '','folders':targets[:8]}
