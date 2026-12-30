"""Vita3K: run an installed .vpk by its title ID instead of reinstalling it each launch.

Given a .vpk path, Vita3K extracts the whole archive into ux0/app/<TITLE_ID> before
running it, at every launch (test machine, 18/11/2026: vitaSnake was re-extracted on the
second run). Once the same title and version are installed, ``-r <TITLE_ID>`` boots it
directly. A different version, or an unreadable file, keeps the install-and-run path.
"""
from __future__ import annotations
import os
import re
import shutil
import struct
import time
import zipfile
from pathlib import Path

TITLE_ID = re.compile(r'[A-Z0-9]{9}')
SFO_LIMIT = 64*1024


def sfo_values(data: bytes) -> dict:
    """TITLE_ID and APP_VER of a PSF (param.sfo); {} for anything malformed."""
    if len(data)<20 or data[:4]!=b'\x00PSF': return {}
    try:
        key_table,data_table,count=struct.unpack_from('<III',data,8)
        if count>256 or key_table>len(data) or data_table>len(data): return {}
        values={}
        for index in range(count):
            key_offset,_fmt,length,_maximum,offset=struct.unpack_from('<HHIII',data,20+index*16)
            start=key_table+key_offset;end=data.index(b'\x00',start)
            key=data[start:end].decode('ascii')
            if key in ('TITLE_ID','APP_VER'):
                raw=data[data_table+offset:data_table+offset+min(length,64)]
                values[key]=raw.split(b'\x00',1)[0].decode('ascii',errors='strict')
    except (struct.error,ValueError,UnicodeError):
        return {}
    return values if TITLE_ID.fullmatch(values.get('TITLE_ID','')) else {}


def vpk_identity(path) -> dict:
    try:
        with zipfile.ZipFile(path) as archive:
            info=archive.getinfo('sce_sys/param.sfo')
            if info.file_size>SFO_LIMIT: return {}
            return sfo_values(archive.read(info))
    except (OSError,KeyError,zipfile.BadZipFile,RuntimeError):
        return {}


def preference_root(home: Path) -> Path:
    """Vita3K's data folder: config.yml pref-path when it is an absolute folder, else the default."""
    home=Path(home)
    default=home/'.local/share/Vita3K/Vita3K'
    try:
        for line in (home/'.config/Vita3K/config.yml').read_text(encoding='utf-8').splitlines()[:400]:
            if line.startswith('pref-path:'):
                value=line.split(':',1)[1].strip().strip('"\'')
                if value and Path(value).is_absolute() and Path(value).is_dir(): return Path(value)
    except (OSError,UnicodeError):
        pass
    return default


def installed_identity(home: Path, title_id: str) -> dict:
    if not TITLE_ID.fullmatch(title_id or ''): return {}
    sfo=preference_root(home)/'ux0/app'/title_id/'sce_sys/param.sfo'
    try:
        if sfo.is_symlink() or not sfo.is_file() or sfo.stat().st_size>SFO_LIMIT: return {}
        return sfo_values(sfo.read_bytes())
    except OSError:
        return {}



def _tree_bytes(folder: Path) -> int:
    total=0
    for current,dirs,files in os.walk(folder,followlinks=False):
        for name in files:
            try: total+=os.lstat(os.path.join(current,name)).st_size
            except OSError: pass
    return total


def installed_copy(home: Path, rom: str) -> dict | None:
    """The copy Vita3K made of this .vpk in ux0/app/<TITLE_ID>, if it is that title.

    Vita3K extracts a .vpk into its own folder at the first launch; uninstalling the game
    left that copy behind (a second full copy of the game). Saves (ux0/user), updates
    (ux0/patch) and DLC (ux0/addcont) live elsewhere and are not part of it."""
    if Path(rom).suffix.lower()!='.vpk': return None
    title=vpk_identity(rom).get('TITLE_ID','')
    if not TITLE_ID.fullmatch(title): return None
    folder=preference_root(home)/'ux0/app'/title
    try:
        if folder.is_symlink() or not folder.is_dir(): return None
    except OSError:
        return None
    if installed_identity(home,title).get('TITLE_ID')!=title: return None
    return {'titleId':title,'path':str(folder),'bytes':_tree_bytes(folder)}


def remove_installed_copy(home: Path, title: str) -> dict:
    """Move ux0/app/<TITLE_ID> aside in one rename, then delete it. Nothing else is touched."""
    if not TITLE_ID.fullmatch(title or ''): raise ValueError('Identifiant PS Vita invalide')
    root=preference_root(home);folder=root/'ux0/app'/title
    if folder.is_symlink() or not folder.is_dir() or installed_identity(home,title).get('TITLE_ID')!=title:
        raise ValueError('Copie Vita3K introuvable ou modifiée')
    size=_tree_bytes(folder)
    trash=root/'.romdeck-removed';trash.mkdir(exist_ok=True)
    if trash.is_symlink(): raise ValueError('Zone de retrait Vita3K non sûre')
    staged=trash/f'{title}-{time.time_ns()}'
    os.replace(folder,staged)
    try:
        shutil.rmtree(staged)
        trash.rmdir()
        pending=False
    except OSError:
        pending=True
    return {'titleId':title,'bytes':size,'cleanupPending':pending}


def launch_arguments(args: list, rom: str, home: Path) -> list:
    """Replace the .vpk by ``-r <TITLE_ID>`` when that exact version is already installed."""
    if Path(rom).suffix.lower()!='.vpk' or rom not in args or '-r' in args: return list(args)
    identity=vpk_identity(rom)
    if not identity: return list(args)
    installed=installed_identity(home,identity['TITLE_ID'])
    if not installed or installed.get('APP_VER')!=identity.get('APP_VER'): return list(args)
    index=args.index(rom)
    return [*args[:index],'-r',identity['TITLE_ID'],*args[index+1:]]


def system_files_present(home: Path) -> dict:
    """Firmware (os0/vs0) and font package (sa0) installed in Vita3K, without reading them."""
    root=preference_root(home)
    def populated(path: Path) -> bool:
        try: return path.is_dir() and not path.is_symlink() and any(path.iterdir())
        except OSError: return False
    return {'firmware':populated(root/'os0') and populated(root/'vs0'),
            'fonts':populated(root/'sa0/data/font/pvf')}


# Sony's own update packages, imported by the player into a BIOS folder: the system
# software (os0, vs0) and the font package (sa0). Vita3K installs them with `--firmware`
# without opening its interface (test machine, 18/11/2026: 8 s and 3 s, exit 0).
FIRMWARE_PACKAGES = {'firmware':('PSVUPDAT.PUP',50*1024**2,400*1024**2),
                     'fonts':('PSP2UPDAT.PUP',10*1024**2,200*1024**2)}
PUP_MAGIC = b'SCEUF'


def firmware_packages(bios_roots) -> dict:
    """{'firmware': Path|None, 'fonts': Path|None} found in the BIOS folders, header checked."""
    found={'firmware':None,'fonts':None}
    for value in list(bios_roots or ())[:16]:
        try: root=Path(str(value)).expanduser().resolve(strict=True)
        except (OSError,RuntimeError,TypeError): continue
        try: names={entry.name.upper():entry for entry in root.iterdir()}
        except OSError: continue
        for role,(name,low,high) in FIRMWARE_PACKAGES.items():
            candidate=names.get(name)
            if found[role] is not None or candidate is None: continue
            try:
                if candidate.is_symlink() or not candidate.is_file() or not low<=candidate.stat().st_size<=high: continue
                with candidate.open('rb') as stream:
                    if stream.read(len(PUP_MAGIC))!=PUP_MAGIC: continue
            except OSError:
                continue
            found[role]=candidate
    return found


def firmware_status(home: Path, bios_roots) -> dict:
    installed=system_files_present(home);packages=firmware_packages(bios_roots)
    return {'installed':installed,
            'packages':{role:(path.name if path else '') for role,path in packages.items()},
            'installable':any(packages[role] is not None and not installed['firmware' if role=='firmware' else 'fonts']
                              for role in packages)}


def install_firmware(home: Path, executable: Path, bios_roots, run, cancel=None, progress=None) -> dict:
    """Install the imported packages that are missing; `run(argv)` returns the exit code."""
    executable=Path(executable)
    if not executable.is_file() or executable.is_symlink() and not executable.resolve().is_file():
        raise ValueError('Vita3K introuvable')
    packages=firmware_packages(bios_roots);before=system_files_present(home)
    todo=[(role,path) for role,path in packages.items()
          if path is not None and not before['firmware' if role=='firmware' else 'fonts']]
    if not todo: raise ValueError('Aucun paquet PSVUPDAT.PUP ou PSP2UPDAT.PUP à installer dans le dossier BIOS')
    for index,(role,path) in enumerate(todo):
        if cancel is not None and cancel.is_set(): raise InterruptedError('Installation annulée')
        if progress: progress(int(100*index/len(todo)),'firmware-install',0,
                              'Installation du firmware PS Vita dans Vita3K' if role=='firmware' else 'Installation des polices PS Vita dans Vita3K')
        if run([str(executable),'--firmware',str(path)])!=0:
            raise RuntimeError(f'Vita3K a refusé le paquet {path.name}')
    after=system_files_present(home)
    if any(not after['firmware' if role=='firmware' else 'fonts'] for role,_ in todo):
        raise RuntimeError('Le firmware installé n’apparaît pas dans les dossiers de Vita3K')
    if progress: progress(100,'complete',100,'Firmware PS Vita installé dans Vita3K')
    return {'installed':after,'packages':[path.name for _,path in todo]}
