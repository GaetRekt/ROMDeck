"""User-supplied BIOS inventory. Never downloads, distributes, or guesses firmware keys."""
from __future__ import annotations
import hashlib
import os
import re
import time
from pathlib import Path
from .scanner import sha256_file
from .path_policy import unsafe_content_root
from .storage import external_path_available
from .mame_computers import MAME_COMPUTERS

# Advisory names only; no proprietary contents or auto-downloads.
KNOWN = {
  'gba': [('gba_bios.bin','Boot ROM GBA de 16 384 octets requise par MesenCE')],
  # Any one PS1 BIOS is enough; DuckStation picks it by region, OpenBIOS (GSH 0.1.358) fits all.
  'psx': [('scph5500.bin','BIOS PS1 japonais'),('scph5501.bin','BIOS PS1 américain'),
          ('scph5502.bin','BIOS PS1 européen'),('openbios.bin','OpenBIOS, BIOS PS1 libre (toutes régions)')],
  'ps2': [('SCPH-70012_BIOS_V12_USA_200.bin','BIOS PS2 attendu dans le dossier BIOS de PCSX2')],
  'ps3': [('PS3UPDAT.PUP','Firmware système officiel requis par RPCS3')],
  # 25/11/2026: GameSourceHub provides the keys (Consoles › Clés de déchiffrement).
  'switch': [('prod.keys','Clés de déchiffrement fournies par GameSourceHub ou extraites de votre console'),
             ('title.keys','Clés optionnelles, selon le contenu')],
  'xbox': [('mcpx_1.0.bin','ROM MCPX extraite par l’utilisateur'),
           ('Complex_4627.bin','ROM flash Xbox (nom publié par GameSourceHub)'),
           ('xbox_hdd.qcow2','Image disque Xbox préparée par l’utilisateur')],
  'atari5200': [('5200.rom','BIOS Atari 5200 requis par certains adaptateurs')],
  'atarilynx': [('lynxboot.img','Boot ROM Atari Lynx requise par le profil Beetle/Handy')],
  'atarist': [('tos.img','TOS Atari ST fourni par l’utilisateur ou alternative libre vérifiée')],
  'atari800': [('ATARIXL.ROM','ROM système Atari XL/XE requise selon le modèle')],
  'intellivision': [('exec.bin','ROM exécutive Intellivision requise par FreeIntv'),
                    ('grom.bin','ROM graphique Intellivision requise par FreeIntv')],
  'x68000': [('iplrom.dat','IPL X68000 requis par PX68k'),
             ('cgrom.dat','ROM de fonte X68000 requise par PX68k')],
  'fds': [('disksys.rom','BIOS Famicom Disk System requis')],
  'satellaview': [('BS-X.bin','BIOS BS-X Satellaview requis')],
  'pcfx': [('pcfx.rom','BIOS NEC PC-FX requis')],
  'naomi': [('naomi.zip','ROM système NAOMI requise')],
  'atomiswave': [('awbios.zip','ROM système Atomiswave requise')],
  'neogeocd': [('neocdz.zip','BIOS Neo Geo CDZ requis par FBNeo')],
  'channelf': [('sl31253.bin','ROM système Channel F requise'),
               ('sl31254.bin','ROM système Channel F requise'),
               ('sl90025.bin','ROM système Channel F requise')],
  'odyssey2': [('o2rom.bin','BIOS Odyssey² requis')],
  'pcenginecd': [('syscard3.pce','Carte système CD-ROM² (System Card 3) requise par Beetle PCE')],
  'saturn': [('sega_101.bin','BIOS Saturn japonais (jeux japonais)'),
             ('mpr-17933.bin','BIOS Saturn US/Europe')],
  'cdi': [('cdimono1.zip','ROM système Philips CD-i requise')],
  'colecovision': [('colecovision.rom','BIOS ColecoVision requis par GearColeco')],
  'sufamiturbo': [('STBIOS.bin','BIOS Sufami Turbo requis')],
  'dreamcast': [('dc_boot.bin','Depending on emulator'),('dc_flash.bin','Depending on emulator')],
  'gamate': [('gamate.zip','Set machine MAME Gamate requis')],
  'scv': [('scv.zip','Set machine MAME Super Cassette Vision requis')],
  'creativision': [('crvision.zip','Set machine MAME CreatiVision requis')],
  'gamecom': [('gamecom.zip','Set machine MAME Game.com requis')],
  'astrocade': [('astrocde.zip','Set machine MAME Astrocade requis')],
  'coco': [('coco3.zip','Set machine MAME Color Computer 3 requis')],
  'gamemaster': [('gmaster.zip','Set machine MAME Game Master requis')],
  'adventurevision': [('advision.zip','Set machine MAME Adventure Vision requis')],
  'pv2000': [('pv2000.zip','Set machine MAME PV-2000 requis')],
  # GameSourceHub 0.1.332: supracan.zip plus the UMC6650 device set.
  'superacan': [('supracan.zip','Set machine MAME Super A’Can requis'),
                ('umc6650.zip','Set périphérique MAME UMC6650 requis par le Super A’Can')],
  # Studio II: GameSourceHub's boot0.rom is split by ROMDeck into the four chips of studio2/.
  'studio2': [('84932.ic11','ROM système RCA Studio II (dossier studio2)'),
              ('84933.ic12','ROM système RCA Studio II (dossier studio2)'),
              ('85456.ic13','ROM système RCA Studio II (dossier studio2)'),
              ('85457.ic14','ROM système RCA Studio II (dossier studio2)')],
  # Oric: GameSourceHub 0.1.358 places basic11b.rom in orica/ (Microdisc set: disks only).
  'oric': [('basic11b.rom','ROM système Oric Atmos (dossier orica)')],
  # 02/12/2026: MAME computers of the catalogue (mame_computers.py): the machine set, and its parent's for a clone.
  **{row[0]:[(name+'.zip',f'Set machine MAME {row[1]} requis' if index==0 else f'Set MAME {name} requis par {row[1]}')
             for index,name in enumerate(row[3])] for row in MAME_COMPUTERS},
}

# Platforms whose basic adapters do not need an external BIOS to start ordinary
# content. This is deliberately smaller than the platform registry: unknown or
# emulator-specific firmware contracts remain unverified instead of guessed.
NO_EXTERNAL_BIOS = frozenset({
  'nes','snes','n64','gb','gbc','gba','nds','genesis','sms','gg',
  'gc','wii','xbox360','atari2600','atari7800','atarijaguar','atarijaguarcd',
  'psp','dos','scummvm',
  'c16','c64','vic20','amstradcpc','wonderswan','wonderswancolor',
  'virtualboy','sega32x','ngp','ngpc','zxspectrum',
  'arcade','fbneo','pcengine',
  'model3','primehack',
  'sg1000','pico','supergrafx','pokemini',
  'supervision','vectrex','gx4000','zx81',
  # 02/12/2026: Game & Watch sets carry their own ROMs; VICE ships the PET and C64 ROMs; ScummVM runs Z-code alone.
  'gameandwatch','pet','maxmachine','timex1000','zmachine',
})

# These platforms cannot boot ordinary retail content with the supported
# standalone adapters when the required user-supplied firmware is absent.
# Presence alone remains unverified until GameSourceHub supplies the exact
# adapter/region/hash contract; absence must nevertheless fail closed instead
# of launching an emulator into a black screen or setup error.
REQUIRED_EXTERNAL_FIRMWARE = frozenset({
  'psx','ps2','ps3','switch','xbox','atari5200','atarilynx','atarist','atari800',
  'intellivision','x68000',
  'fds','satellaview','sufamiturbo','pcfx','naomi','atomiswave','neogeocd','colecovision',
  'odyssey2','cdi',
  # test machine, 16/11/2026: Beetle PCE Fast refuses a CD without syscard3.pce
  # ("Firmware not found") and RetroArch exits at once.
  'pcenginecd',
  # Same day: Beetle Saturn "Cannot open BIOS file sega_101.bin", content refused.
  # (Not 3DO: Opera booted « 20th Century Video Almanac » with no BIOS file.)
  'saturn',
  # MAME stops at « Required files are missing » without the machine set.
  'gamate','scv','creativision','gamecom','astrocade','coco','gamemaster','adventurevision','pv2000',
  'superacan','studio2','oric',
  *(row[0] for row in MAME_COMPUTERS),
})

REQUIRED_ALL_FIRMWARE = frozenset({'intellivision','x68000','xbox','superacan','studio2',
                                   *(row[0] for row in MAME_COMPUTERS if len(row[3])>1)})

# MAME consoles whose set spans several managed files: every one must be present.
MULTI_FILE_MAME_SETS = frozenset({'superacan','studio2',*(row[0] for row in MAME_COMPUTERS if len(row[3])>1)})

# xemu needs one file per role; GameSourceHub 0.1.334 names the flash Complex_4627.bin.
XEMU_FILES = (('bootrom',('mcpx_1.0.bin',)),
              ('flash',('Complex_4627.bin','Complex_4627v1.03.bin')),
              ('hdd',('xbox_hdd.qcow2',)))


def xemu_missing_files(roots: list[str]) -> list[str]:
    """Roles absent from the BIOS folders and xemu's own data folder (writable disk)."""
    from .system_assets import writable_data_root
    names={entry['name'] for entry in inventory(list(roots or []))}
    data=writable_data_root('xemu')
    if data is not None and data.is_dir() and not data.is_symlink():
        # Hidden folder (~/.var), skipped by the BIOS inventory: read the disk name directly.
        names.update(name for _role,choices in XEMU_FILES for name in choices
                     if (data/name).is_file() and not (data/name).is_symlink())
    return [choices[0] for _role,choices in XEMU_FILES if not any(name in names for name in choices)]

# Emulator packages that ship a free firmware replacement ROMDeck has checked
# (Flathub Hatari 2.5: EmuTOS in /app/share/hatari). Original firmware stays optional.
# Not Amiberry: its bundled AROS ROM left « 10 out of 10 » (IPF) on a grey screen
# (test machine, 18/11/2026); commercial Amiga disks need the original Kickstart.
BUNDLED_FREE_FIRMWARE = {('atarist','flatpak:org.tuxfamily.hatari')}
BUNDLED_FIRMWARE_APPS = {'hatari':'org.tuxfamily.hatari'}

# libretro cores with a built-in free replacement for the system ROMs: Altirra OS in
# atari800, the a5200 built-in BIOS, FreeChaF's HLE. The hardware dump stays optional.
# PCSX-ReARMed's HLE BIOS: the core loads only Sony file names (scph1001, scph5501…), never openbios.bin, and runs
# without one (two test consoles, Bomberman World played on both consoles, 24/11/2026).
BUILTIN_REPLACEMENT_CORES = {('atari5200','a5200'),('atari800','atari800'),('channelf','freechaf'),('psx','pcsx_rearmed')}


def bundled_firmware_adapter(system: str, emulator: dict | None, core_id: str = '') -> str:
    """BIOS adapter id for an emulator requirement whose package bundles free firmware.

    ``core_id`` is the RetroArch core actually used: test machine, 16/11/2026, every Atari 800
    acquisition was refused (« aucun BIOS/firmware requis exploitable ») although the
    configured atari800 core boots with its Altirra OS, because the core of an already
    configured profile never reached this check.
    """
    if not isinstance(emulator,dict): return ''
    adapter=str(emulator.get('adapter') or '')
    if adapter=='retroarch' and (system,str(core_id or '')) in BUILTIN_REPLACEMENT_CORES:
        return f'libretro:{core_id}'
    # Standalone Atari800 (ROMDeck's portable build, alpha.447) carries the same Altirra OS and BASIC as its libretro
    # core: same BIOS rule (02/12/2026, an Atari 8-bit acquisition was refused once Atari800 became installable).
    if adapter=='atari800' and system=='atari800':
        return 'libretro:atari800'
    app_id=BUNDLED_FIRMWARE_APPS.get(adapter,'')
    flatpak=(str(emulator.get('source') or '').lower()=='flatpak'
             or (app_id and str(emulator.get('app_id') or '')==app_id)
             or str(emulator.get('backend') or '')=='flatpak')
    if app_id and flatpak and (system,f'flatpak:{app_id}') in BUNDLED_FREE_FIRMWARE:
        return f'flatpak:{app_id}'
    return ''

def valid_prod_keys(path: Path) -> bool:
    """Validate only the text structure of private Switch keys; never expose values."""
    try:
        path=Path(path)
        if path.is_symlink() or not path.is_file() or not 0<path.stat().st_size<=2*1024*1024:
            return False
        lines=path.read_text(encoding='ascii').splitlines()
    except (OSError,UnicodeError):
        return False
    names=set()
    for line in lines:
        line=line.strip()
        if not line or line.startswith(('#',';')): continue
        if '=' not in line: return False
        name,value=(part.strip().lower() for part in line.split('=',1))
        # The keyset includes AES-sized values as well as longer RSA material.
        # Validate encoding and bounds only; never parse or expose key values.
        if (not re.fullmatch(r'[a-z0-9_]{2,96}',name) or name in names
                or not re.fullmatch(r'[0-9a-f]+',value) or not 32<=len(value)<=4096
                or len(value)%2):
            return False
        names.add(name)
    required={'header_key_source','key_area_key_application_source','master_key_00'}
    return len(names)>=16 and required.issubset(names)

def inventory(roots: list[str], max_files=5000):
    found=[]
    for root_name in roots[:32]:
        root=Path(root_name).expanduser()
        if unsafe_content_root(root) or not external_path_available(root): continue
        try:
            if unsafe_content_root(root.resolve(strict=True)): continue
        except (OSError,RuntimeError):
            continue
        if not root.is_dir(): continue
        for file in root.rglob('*'):
            if len(found)>=max_files: break
            if file.is_file() and not file.is_symlink():
                found.append({'name':file.name,'path':str(file),'size':file.stat().st_size})
    return found


# 19/12/2026: a BIOS is recognised by its MD5 whatever its file name, then linked under the name the emulator
# expects. md5 → (system, expected name, size). Published reference dumps; the ones present on the test machine were checked there
# on 20/12/2026. MAME sets (.zip) are left out: their archives differ while their content is the same.
KNOWN_MD5 = {
    'a860e8c0b6d573d191e4ec7db1b1e4f6': ('gba', 'gba_bios.bin', 16384),
    '8dd7d5296a650fac7319bce665a6a53c': ('psx', 'scph5500.bin', 524288),
    '490f666e1afb15b7362b406ed1cea246': ('psx', 'scph5501.bin', 524288),
    '32736f17079d0b2b7024407c39bd3050': ('psx', 'scph5502.bin', 524288),
    'c4fd2ab09dfba85696a22901067761bb': ('psx', 'openbios.bin', 524288),
    '281f20ea4320404ec820fb7ec0693b38': ('atari5200', '5200.rom', 2048),
    'fcd403db69f54290b51035d82f835e7b': ('atarilynx', 'lynxboot.img', 512),
    '06daac977823773a3eea3422fd26a703': ('atari800', 'ATARIXL.ROM', 16384),
    '62e761035cb657903761800f4437b8af': ('intellivision', 'exec.bin', 8192),
    '0cd5946c6473e42e8e4c2137785e427f': ('intellivision', 'grom.bin', 2048),
    'ca30b50f880eb660a320674ed365ef7a': ('fds', 'disksys.rom', 8192),
    'fed4d8242cfbed61343d53d48432aced': ('satellaview', 'BS-X.bin', 1048576),
    '08e36edbea28a017f79f8d4f7ff9b6d7': ('pcfx', 'pcfx.rom', 1048576),
    '562d5ebf9e030a40d6fabfc2f33139fd': ('odyssey2', 'o2rom.bin', 1024),
    '38179df8f4ac870017db21ebcbf53114': ('pcenginecd', 'syscard3.pce', 262144),
    '85ec9ca47d8f6807718151cbcca8b964': ('saturn', 'sega_101.bin', 524288),
    '3240872c70984b6cbfda1586cab68dbe': ('saturn', 'mpr-17933.bin', 524288),
    'e10c53c2f8b90bab96ead2d368858623': ('dreamcast', 'dc_boot.bin', 2097152),
    '0a93f7940c455905bea6e392dfde92a4': ('dreamcast', 'dc_flash.bin', 131072),
    '2c66f5911e5b42b8ebe113403548eee7': ('colecovision', 'colecovision.rom', 8192),
    'd3a44ba7d42a74d3ac58cb9c14c6a5ca': ('sufamiturbo', 'STBIOS.bin', 262144),
    'ac9804d4c0e9d07e33472e3726ed15c3': ('channelf', 'sl31253.bin', 1024),
    'da98f4bb3242ab80d76629021bb27585': ('channelf', 'sl31254.bin', 1024),
    '95d339631d867c8f1d15a5f2ec26069d': ('channelf', 'sl90025.bin', 1024),
}
KNOWN_MD5_SIZES = frozenset(size for _, _, size in KNOWN_MD5.values())
_EXPECTED = {(system, name.lower()): name for system, name, _ in KNOWN_MD5.values()}
_REFERENCE = {(system, name.lower()): (digest, size) for digest, (system, name, size) in KNOWN_MD5.items()}
# Files a console runs without even where its firmware is otherwise required.
OPTIONAL_FILES = frozenset({'title.keys'})
_md5_cache: dict[tuple[str,int,int],str] = {}
MD5_CACHE_MAX = 20000


def _md5(path: Path) -> str:
    """MD5 of a file of a known BIOS size, kept per path, size and date ('' for any other size or on error)."""
    try:
        info=path.stat()
    except OSError:
        return ''
    if info.st_size not in KNOWN_MD5_SIZES: return ''
    key=(str(path),info.st_size,info.st_mtime_ns)
    if key in _md5_cache: return _md5_cache[key]
    try:
        digest=hashlib.md5(path.read_bytes()).hexdigest()
    except OSError:
        return ''
    if len(_md5_cache)>=MD5_CACHE_MAX: _md5_cache.clear()
    _md5_cache[key]=digest
    return digest


def recognised(roots: list[str], entries=None) -> dict[tuple[str,str],Path]:
    """(system, expected name in lower case) → the file whose bytes are that BIOS, for files named otherwise."""
    found: dict[tuple[str,str],Path]={}
    for entry in (inventory(roots) if entries is None else entries):
        if entry['size'] not in KNOWN_MD5_SIZES: continue
        known=KNOWN_MD5.get(_md5(Path(entry['path'])))
        if known is None or entry['name']==known[1]: continue
        found.setdefault((known[0],known[1].lower()),Path(entry['path']))
    return found


# 25/12/2026: where an emulator reads a BIOS inside the BIOS folder, when not at its top. Used only when that sub-folder
# already exists: libretro Flycast reads system/dc/, and ROMDeck points standalone Flycast at dc/ once it exists
# (emulators._flycast_bios_root), so creating it would hide the NAOMI sets kept at the top from Flycast.
EXPECTED_SUBDIR = {'dreamcast':'dc'}


def _expected_folder(root: Path, system: str) -> Path:
    sub=EXPECTED_SUBDIR.get(system)
    if sub and (root/sub).is_dir() and not (root/sub).is_symlink():
        return root/sub
    return root


def _usable_roots(roots) -> list[Path]:
    """Configured BIOS folders that exist and may be written, resolved, in order."""
    usable=[]
    for value in list(roots or ())[:32]:
        if not isinstance(value,str) or not value: continue
        root=Path(value).expanduser()
        if unsafe_content_root(root) or not external_path_available(root): continue
        try: resolved=root.resolve(strict=True)
        except (OSError,RuntimeError): continue
        if unsafe_content_root(resolved) or not resolved.is_dir() or resolved in usable: continue
        usable.append(resolved)
    return usable


def link_recognised(roots: list[str]) -> list[str]:
    """Make each BIOS recognised by its bytes available under its expected name where the emulators read it: a relative
    link in the folder the emulator reads (the top of the BIOS folder, or ``dc/``), the file itself untouched.
    Nothing is done where a file or link already has that exact name there.

    25/12/2026: the link used to be made next to the file. A dump kept in a sub-folder (EmuDeck users sort them as
    ``bios/PS1/scph5501.bin``) was then reported present while RetroArch and DuckStation, which read the top of the
    folder, did not see it."""
    made=[]
    for root in _usable_roots(roots):
        for entry in inventory([str(root)]):
            if entry['size'] not in KNOWN_MD5_SIZES: continue
            known=KNOWN_MD5.get(_md5(Path(entry['path'])))
            if known is None: continue
            source=Path(entry['path']);folder=_expected_folder(root,known[0]);target=folder/known[1]
            if source==target: continue
            try:
                if target.exists() or target.is_symlink(): continue
                os.symlink(os.path.relpath(source,folder),target)
            except (OSError,ValueError):
                continue
            made.append(str(target))
    return made


# 25/12/2026: BIOS the player already has elsewhere on the console (Downloads, ROM folders, a memory card, EmuDeck's or
# RetroDECK's folders, other emulators' folders), found by their bytes whatever their name, also inside zip archives,
# and copied under their expected name into the BIOS folder ROMDeck gives the emulators. Only the player's own files:
# nothing is ever downloaded. Sources are only read; nothing that exists is replaced.
COLLECT_MAX_ENTRIES = 60000
COLLECT_MAX_HASHED = 4000
COLLECT_MAX_ZIPS = 1500
COLLECT_SECONDS = 20.0
ZIP_MAX_BYTES = 256*1024*1024
ZIP_MAX_MEMBERS = 512
_SKIPPED_FOLDERS = frozenset({'steamapps','compatdata','shadercache','node_modules','__pycache__','proc','sys'})
# Arcade ROM folders hold thousands of MAME sets, whose chips have BIOS sizes; the table has no arcade BIOS to find.
_ARCADE_FOLDERS = frozenset({'arcade','mame','mame2003','mame2003-plus','mame2010','fbneo','fba','neogeo','naomi','naomi2',
                             'atomiswave','cps1','cps2','cps3','model2','model3','daphne','hbmame'})
_source_cache: dict[tuple[str,int,int],list[tuple[str,str]]] = {}


def _download_folders(home: Path) -> list[Path]:
    """The player's download folder (XDG user-dirs, never sourced), and the usual English and French names."""
    folders=[home/'Downloads',home/'Téléchargements']
    try:
        text=(home/'.config'/'user-dirs.dirs').read_text(encoding='utf-8')[:8192]
    except (OSError,UnicodeError):
        text=''
    match=re.search(r'^XDG_DOWNLOAD_DIR="\$HOME/([^"\n$`\\]{1,200})"\s*$',text,re.M)
    if match and '..' not in match.group(1).split('/'):
        folders.insert(0,home/match.group(1))
    return folders


def search_locations(home: Path, rom_roots=(), bios_roots=(), mounts=None) -> list[tuple[Path,int,str]]:
    """(folder, depth, kind) where a player's BIOS may already be. Only existing folders, each once."""
    from .storage import EXTERNAL_PREFIXES, mount_table
    home=Path(home)
    rows: list[tuple[Path,int,str]]=[]
    rows+=[(Path(value),4,'bios') for value in list(bios_roots or ())[:32] if isinstance(value,str) and value]
    rows+=[(folder,2,'downloads') for folder in _download_folders(home)]
    rows+=[(home/'Emulation'/'bios',3,'emudeck'),(home/'retrodeck'/'bios',3,'retrodeck')]
    rows+=[(home/relative,depth,'emulator') for relative,depth in (
        ('.config/retroarch/system',2),('.var/app/org.libretro.RetroArch/config/retroarch/system',2),
        ('.local/share/duckstation/bios',1),('.var/app/org.duckstation.DuckStation/config/duckstation/bios',1),
        ('.local/share/flycast',1),('.var/app/org.flycast.Flycast/data/flycast',2),
        ('.mednafen/firmware',1),('.var/app/com.github.AmatCoder.mednaffe/data/mednafen/firmware',1),
        ('.config/Mesen2',1),('.var/app/org.ares_emu.ares/data/ares/Firmware',3))]
    for mount,_filesystem,_device in (mount_table() if mounts is None else mounts)[:64]:
        mount=Path(mount)
        if not str(mount).startswith(EXTERNAL_PREFIXES): continue
        rows+=[(mount/'Emulation'/'bios',3,'removable'),(mount/'retrodeck'/'bios',3,'removable'),
               (mount/'bios',2,'removable'),(mount/'BIOS',2,'removable'),(mount,1,'removable')]
    # Last: the largest trees, so a time bound reached there leaves the other folders searched.
    rows+=[(Path(value),3,'roms') for value in list(rom_roots or ())[:32] if isinstance(value,str) and value]
    found=[];seen=set()
    for folder,depth,kind in rows:
        try:
            if folder.is_symlink() and kind!='bios': continue
            resolved=folder.expanduser().resolve(strict=True)
        except (OSError,RuntimeError):
            continue
        if not resolved.is_dir() or resolved==Path('/') or resolved in seen: continue
        seen.add(resolved);found.append((resolved,depth,kind))
    return found


def _walk(folder: Path, depth: int, budget: dict, skipped=_SKIPPED_FOLDERS):
    """Regular files under ``folder`` down to ``depth`` levels; hidden folders, links and Steam trees are skipped."""
    pending=[(folder,depth)]
    while pending:
        current,left=pending.pop()
        try: entries=list(os.scandir(current))
        except OSError: continue
        for entry in entries:
            budget['entries']+=1
            if budget['entries']>COLLECT_MAX_ENTRIES or time.monotonic()>budget['deadline']: return
            try:
                if entry.is_symlink(): continue
                if entry.is_dir():
                    if left>1 and not entry.name.startswith('.') and entry.name.casefold() not in skipped:
                        pending.append((Path(entry.path),left-1))
                elif entry.is_file():
                    yield Path(entry.path),entry.stat()
            except OSError:
                continue


def _zip_digests(path: Path) -> list[tuple[str,str]]:
    """(md5, member name) of the members of a zip whose size is a known BIOS size; bounded, never extracted to disk."""
    import zipfile
    results=[]
    try:
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist()[:ZIP_MAX_MEMBERS]:
                if info.is_dir() or info.flag_bits & 1 or info.file_size not in KNOWN_MD5_SIZES: continue
                with archive.open(info) as member:
                    data=member.read(info.file_size+1)
                if len(data)==info.file_size:
                    results.append((hashlib.md5(data).hexdigest(),info.filename))
    except (OSError,EOFError,RuntimeError,NotImplementedError,ValueError,zipfile.BadZipFile,zipfile.LargeZipFile):
        return results
    except Exception:   # zlib.error and other decoder errors of a damaged archive
        return results
    return results


def _digests(path: Path, info: os.stat_result, budget: dict) -> list[tuple[str,str]]:
    key=(str(path),info.st_size,info.st_mtime_ns)
    if key in _source_cache: return _source_cache[key]
    if info.st_size in KNOWN_MD5_SIZES:
        if budget['hashed']>=COLLECT_MAX_HASHED: return []
        budget['hashed']+=1
        digest=_md5(path)
        result=[(digest,'')] if digest else []
    elif path.suffix.lower()=='.zip' and 22<=info.st_size<=ZIP_MAX_BYTES:
        if budget['zips']>=COLLECT_MAX_ZIPS: return []
        budget['zips']+=1
        result=_zip_digests(path)
    else:
        return []
    if len(_source_cache)>=MD5_CACHE_MAX: _source_cache.clear()
    _source_cache[key]=result
    return result


def find_elsewhere(locations: list[tuple[Path,int,str]]) -> dict[tuple[str,str],dict]:
    """(system, expected name in lower case) → where a copy of that BIOS was found: path, zip member, kind of folder."""
    budget={'entries':0,'hashed':0,'zips':0,'deadline':time.monotonic()+COLLECT_SECONDS}
    found: dict[tuple[str,str],dict]={}
    for folder,depth,kind in locations:
        skipped=_SKIPPED_FOLDERS|_ARCADE_FOLDERS if kind=='roms' else _SKIPPED_FOLDERS
        for path,info in _walk(folder,depth,budget,skipped):
            for digest,member in _digests(path,info,budget):
                known=KNOWN_MD5.get(digest)
                if known is None: continue
                found.setdefault((known[0],known[1].lower()),
                                 {'system':known[0],'name':known[1],'md5':digest,'size':known[2],
                                  'path':path,'member':member,'kind':kind})
    return found


def _bytes_of(source: dict) -> bytes | None:
    """The BIOS bytes of a found copy, read again and checked against its MD5 (the file may have changed since)."""
    import zipfile
    try:
        if source['member']:
            with zipfile.ZipFile(source['path']) as archive:
                info=archive.getinfo(source['member'])
                if info.file_size!=source['size']: return None
                with archive.open(info) as member: data=member.read(source['size']+1)
        else:
            path=Path(source['path'])
            if path.is_symlink() or path.stat().st_size!=source['size']: return None
            data=path.read_bytes()
    except Exception:
        return None
    return data if len(data)==source['size'] and hashlib.md5(data).hexdigest()==source['md5'] else None


def _place(folder: Path, name: str, data: bytes, digest: str) -> bool:
    """Write ``name`` in ``folder`` without ever replacing a file: hidden part file, checked, then linked into place."""
    target=folder/name
    if target.exists() or target.is_symlink(): return False
    part=folder/f'.{name}.romdeck-part-{os.getpid()}'
    try:
        with open(part,'xb') as handle:
            handle.write(data);handle.flush();os.fsync(handle.fileno())
        if hashlib.md5(part.read_bytes()).hexdigest()!=digest: return False
        try:
            os.link(part,target)
        except FileExistsError:
            return False
        except OSError:
            # exFAT/FAT memory cards have no hard links: rename, after one more look at the name.
            if target.exists() or target.is_symlink(): return False
            os.rename(part,target)
        return True
    except OSError:
        return False
    finally:
        try: part.unlink()
        except OSError: pass


def collect_elsewhere(bios_roots, home: Path, rom_roots=(), mounts=None) -> list[dict]:
    """Copy into the first BIOS folder each recognised BIOS found only outside the BIOS folders.

    Returns what was placed: system, file name, MD5, where it came from (``~`` for the home folder) and the kind of
    folder. A BIOS already present in a BIOS folder, under its name or recognised under another, is left to
    :func:`link_recognised`."""
    roots=_usable_roots(bios_roots)
    if not roots: return []
    home=Path(home)
    entries=inventory([str(root) for root in roots])
    present={entry['name'].lower() for entry in entries}
    present|={key[1] for key in recognised([str(root) for root in roots],entries)}
    placed=[]
    for key,source in find_elsewhere(search_locations(home,rom_roots,(),mounts)).items():
        if key[1] in present or source['kind']=='bios': continue
        path=Path(source['path'])
        if any(path==root or root in path.parents for root in roots): continue
        data=_bytes_of(source)
        if data is None: continue
        folder=_expected_folder(roots[0],source['system'])
        if not _place(folder,source['name'],data,source['md5']): continue
        present.add(key[1])
        shown=str(path)
        try: shown='~/'+str(path.relative_to(home))
        except ValueError: pass
        placed.append({'system':source['system'],'filename':source['name'],'md5':source['md5'],
                       'from':(shown+' › '+source['member'])[:300] if source['member'] else shown[:300],
                       'kind':source['kind']})
    return placed


def location_signature(locations: list[tuple[Path,int,str]]) -> tuple:
    """Modification dates of the searched folders and of their direct sub-folders: a file dropped in one changes it."""
    parts=[]
    for folder,_depth,_kind in locations[:96]:
        try:
            parts.append((str(folder),folder.stat().st_mtime_ns))
            for entry in list(os.scandir(folder))[:256]:
                if entry.is_dir(follow_symlinks=False) and not entry.name.startswith('.'):
                    parts.append((entry.path,entry.stat(follow_symlinks=False).st_mtime_ns))
        except OSError:
            parts.append((str(folder),-1))
    return tuple(parts)


def check(roots:list[str], system: str):
    entries=inventory(roots)
    names={entry['name'].lower() for entry in entries}
    other={key[1]:path for key,path in recognised(roots,entries).items() if key[0]==system}
    # Visual pass 21/11/2026: « 0 / 1 expected BIOS found » for the PS1 read as a failure;
    # outside REQUIRED_ALL_FIRMWARE one known file is enough (the readiness check below).
    rows=KNOWN.get(system,[])
    one=system not in REQUIRED_ALL_FIRMWARE and len(rows)>1
    result=[]
    for name,note in rows:
        row={'filename':name,'found':name.lower() in names,'note':note,'one_suffices':one}
        if not row['found'] and name.lower() in other:
            row['found']=True; row['other_name']=other[name.lower()].name
        # 25/12/2026: what the player needs to look for: the reference dump's MD5 and size when published, and whether
        # the console runs without this file (no hard requirement, or an optional extra such as title.keys).
        reference=_REFERENCE.get((system,name.lower()))
        if reference is not None: row['md5'],row['size']=reference
        row['optional']=system not in REQUIRED_EXTERNAL_FIRMWARE or name.lower() in OPTIONAL_FILES
        result.append(row)
    satisfied=any(row['found'] for row in result)
    for row in result:
        # Missing and needed: not optional, and not one of several alternatives of which one is already there.
        row['needed']=not row['found'] and not row['optional'] and not (one and satisfied)
    return result


MAX_ASSEMBLED_FILES = 16
MAX_ASSEMBLED_FILE_BYTES = 16*1024*1024

def assembled_digest(directory: Path) -> tuple[int,str]:
    """Digest of a set directory ROMDeck assembled (Studio II): every regular file, by name.
    Subfolders, links or too many files mean the folder is no longer the one installed."""
    directory=Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError('Dossier de set absent')
    files=sorted(directory.iterdir(),key=lambda item:item.name)
    if not 0<len(files)<=MAX_ASSEMBLED_FILES:
        raise ValueError('Dossier de set inattendu')
    digest=hashlib.sha256();total=0
    for file in files:
        if file.is_symlink() or not file.is_file() or file.stat().st_size>MAX_ASSEMBLED_FILE_BYTES:
            raise ValueError('Dossier de set inattendu')
        data=file.read_bytes();total+=len(data)
        digest.update(file.name.encode('utf-8')+b'\0'+len(data).to_bytes(8,'big'));digest.update(data)
    return total,digest.hexdigest()


def managed_file_intact(path: Path, size: int, sha256: str, verification_source: str = '') -> bool:
    try:
        if str(verification_source or '').endswith('-emulator-writable'):
            # A disk the emulator writes to (xemu xbox_hdd.qcow2): only its presence is checked.
            return path.is_file() and not path.is_symlink()
        if (str(verification_source or '')=='romdeck-adapter-user-import'
                and path.is_dir() and not path.is_symlink()):
            # An emulator import adapter unpacks the provider archive (Ryujinx firmware: one
            # <id>.nca/00 per NCA, 238 for 22.5.0); the recorded digest is the archive's.
            # test machine, 17/11/2026: the folder failed the small-set check below, so the
            # installed firmware was never recognised and could not be chosen again.
            from .switch_firmware import firmware_ncas
            ncas=firmware_ncas(path)
            total=sum(item.stat().st_size for _,item in ncas)
            return bool(ncas) and (not size or 0.9*int(size)<=total<=1.5*int(size))
        if path.is_dir() and not path.is_symlink():
            return assembled_digest(path)==(size,sha256)
        return (path.is_file() and not path.is_symlink() and path.stat().st_size==size
                and sha256_file(path)==sha256)
    except (OSError,ValueError):
        return False


def _installed_contract(db,system:str,adapter:str):
    if db is None or not adapter: return None
    rows=db.query('SELECT * FROM system_assets WHERE system=? ORDER BY installed_at DESC',(system,))
    for row in rows:
        emulator=str(row.get('emulator') or '')
        compatible=(emulator==adapter or (adapter=='retroarch' and emulator.startswith('libretro:')))
        if not compatible: continue
        path=Path(row['target_path'])
        if not managed_file_intact(path,row['size'],row['sha256'],row.get('verification_source') or ''):
            return {'id':'bios','code':'bios_managed_asset_drifted','owner':'user',
                    'label':'BIOS / firmware','status':'missing','verified':False,'blocking':True,
                    'detail':'Le BIOS/firmware géré a disparu ou ne correspond plus à son manifeste',
                    'action':'Réparer depuis RetroBIOS ou restaurer le fichier vérifié',
                    'requirement_id':row['requirement_id']}
        if not bool(row.get('verified',1)):
            return {'id':'bios','code':'bios_user_import_hash_matched_unverified','owner':'gamesourcehub',
                    'label':'BIOS / firmware','status':'unverified','verified':False,'blocking':False,
                    'detail':'Fichier utilisateur placé et empreinte reconnue, mais le manifeste fournisseur ne certifie pas encore sa compatibilité',
                    'action':'GameSourceHub doit certifier cette empreinte pour cet émulateur et cette région',
                    'requirement_id':row['requirement_id']}
        return {'id':'bios','code':'bios_verified_from_manifest','owner':'romdeck',
                'label':'BIOS / firmware','status':'ready','verified':True,'blocking':False,
                'detail':'BIOS/firmware vérifié par SHA-256 et placé pour cet émulateur',
                'requirement_id':row['requirement_id']}
    return None


def readiness(roots:list[str], system: str, content_path: Path | None = None, adapter: str = '', db=None):
    """Report evidence only; advisory filenames never certify firmware bytes."""
    if system=='xbox' and adapter=='xemu':
        missing=xemu_missing_files(roots)
        if missing:
            return {'id':'bios','code':'bios_contract_or_file_missing','owner':'gamesourcehub',
                    'label':'BIOS / firmware','status':'missing','verified':False,'blocking':True,
                    'detail':'Fichiers système Xbox manquants : '+', '.join(missing),
                    'action':'Installer les fichiers manquants depuis la fiche du jeu'}
        return _installed_contract(db,system,adapter) or {
            'id':'bios','code':'bios_hash_unverified','owner':'gamesourcehub',
            'label':'BIOS / firmware','status':'unverified','verified':False,'blocking':False,
            'detail':'MCPX, ROM flash et disque Xbox présents ; empreintes non certifiées',
            'action':'Comparer leurs empreintes au manifeste GameSourceHub'}
    managed=_installed_contract(db,system,adapter)
    if managed is not None and not managed['blocking'] and system in MULTI_FILE_MAME_SETS:
        # One managed file is not the whole set (Super A'Can: supracan.zip without umc6650.zip
        # stops MAME at « Required files are missing »).
        missing=[entry['filename'] for entry in check(roots,system) if not entry['found']]
        if missing:
            return {'id':'bios','code':'bios_contract_or_file_missing','owner':'gamesourcehub',
                    'label':'BIOS / firmware','status':'missing','verified':False,'blocking':True,
                    'detail':'Firmware requis incomplet ('+', '.join(missing[:4])+')',
                    'action':'Installer les fichiers manquants depuis la fiche du jeu',
                    'requirement_id':managed.get('requirement_id','')}
    if managed is not None: return managed
    if ((adapter.startswith('libretro:') and (system,adapter[len('libretro:'):]) in BUILTIN_REPLACEMENT_CORES)
            or (system,adapter) in BUNDLED_FREE_FIRMWARE):
        return {'id':'bios','code':'bios_optional_hle_fallback','owner':'emulator',
                'label':'BIOS / firmware','status':'not_required','verified':True,'blocking':False,
                'detail':('FreeChaF fournit un HLE expérimental ; les ROM système matérielles restent optionnelles'
                          if system=='channelf' else
                          'Le Flatpak Hatari embarque EmuTOS, alternative libre au TOS ; un TOS original reste optionnel'
                          if system=='atarist' else
                          'Le core sélectionné fournit son remplacement libre intégré ; le dump matériel reste optionnel')}
    # test machine, 16/11/2026: Snes9x boots « Gekisou Sentai Car Rangers (J) (ST).smc » to its
    # title screen without STBIOS.bin, as GameSourceHub announced (BIOS conditional);
    # ROMDeck still refused to launch it. A raw .st cartridge keeps the requirement.
    if (system=='sufamiturbo' and adapter=='libretro:snes9x'
            and Path(content_path or '').suffix.lower() in ('.smc','.sfc')):
        return {'id':'bios','code':'bios_optional_standalone_cartridge','owner':'emulator',
                'label':'BIOS / firmware','status':'not_required','verified':True,'blocking':False,
                'detail':'Snes9x démarre cette cartouche Sufami Turbo au format SNES sans BIOS ; STBIOS.bin reste facultatif'}
    # Ryubing 1.3.x gates even an NRO command-line launch on prod.keys before
    # it executes the deferred application. Other adapters may genuinely load
    # homebrew without keys, so keep the exception adapter-specific.
    homebrew_without_firmware=(system=='switch' and Path(content_path or '').suffix.lower()=='.nro'
                               and adapter!='ryujinx')
    if system=='gba' and adapter=='mesen':
        entries=check(roots,system)
        found=[entry['filename'] for entry in entries if entry['found']]
        if not found:
            return {'id':'bios','code':'bios_required_by_emulator_missing','owner':'gamesourcehub',
                    'label':'BIOS / firmware','status':'missing','verified':False,'blocking':True,
                    'detail':'MesenCE requiert gba_bios.bin (16 384 octets) pour lancer ce contenu GBA',
                    'action':'Importer un dump GBA autorisé et le certifier par hash, ou sélectionner mGBA'}
        return {'id':'bios','code':'bios_hash_unverified','owner':'gamesourcehub',
                'label':'BIOS / firmware','status':'unverified','verified':False,'blocking':False,
                'detail':'gba_bios.bin est présent, mais son empreinte n’est pas certifiée',
                'action':'Comparer son empreinte au manifeste BIOS GameSourceHub','candidates':found}
    if system in NO_EXTERNAL_BIOS or homebrew_without_firmware:
        return {'id':'bios','code':'bios_not_required','owner':'romdeck',
                'label':'BIOS / firmware','status':'not_required',
                'verified':True,'blocking':False,
                'detail':('Aucune clé ni firmware requis pour ce homebrew Switch NRO'
                          if homebrew_without_firmware else
                          'Aucun BIOS externe requis par le profil de base déclaré')}
    entries=check(roots,system)
    found=[entry['filename'] for entry in entries if entry['found']]
    missing=[entry['filename'] for entry in entries if not entry['found']]
    if system=='switch' and entries and 'prod.keys' not in {name.lower() for name in found}:
        return {'id':'bios','code':'bios_contract_or_file_missing','owner':'gamesourcehub',
                'label':'BIOS / firmware','status':'missing',
                'verified':False,'blocking':True,
                'detail':'prod.keys est requis par le profil Switch sélectionné ; title.keys seul ne suffit pas',
                'action':'Importer les clés extraites de sa propre console ; GameSourceHub doit certifier leur compatibilité'}
    if entries and (not found or (system in REQUIRED_ALL_FIRMWARE and missing)):
        required=system in REQUIRED_EXTERNAL_FIRMWARE
        return {'id':'bios','code':'bios_contract_or_file_missing','owner':'gamesourcehub',
                'label':'BIOS / firmware','status':'missing',
                'verified':False,'blocking':required,
                'detail':(('Firmware requis incomplet ('+', '.join(missing[:4])+') ; le manifeste exact reste à confirmer pour cet émulateur')
                          if system in REQUIRED_ALL_FIRMWARE and missing else
                          'Firmware utilisateur requis introuvable ; le manifeste exact reste à confirmer pour cet émulateur'
                          if required else
                          'Aucun candidat BIOS trouvé ; exigence exacte à confirmer pour cet émulateur'),
                'action':'GameSourceHub doit fournir hash, licence, région et compatibilité émulateur ; sinon importer un dump autorisé'}
    if found:
        return {'id':'bios','code':'bios_hash_unverified','owner':'gamesourcehub',
                'label':'BIOS / firmware','status':'unverified',
                'verified':False,'blocking':False,
                'detail':'Fichier(s) candidat(s) trouvé(s), compatibilité et empreinte non certifiées',
                'action':'Comparer aux empreintes du manifeste BIOS GameSourceHub',
                'candidates':found[:8]}
    return {'id':'bios','code':'bios_adapter_contract_missing','owner':'gamesourcehub',
            'label':'BIOS / firmware','status':'unverified',
            'verified':False,'blocking':False,
            'detail':'Aucun contrat BIOS explicite n’est déclaré pour cet adaptateur',
            'action':'Ajouter un manifeste BIOS/firmware versionné pour ce système et cet émulateur'}
