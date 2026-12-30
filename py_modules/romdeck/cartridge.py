"""Launch-time cartridge containers derived from raw dumps (never modifies the original)."""
from __future__ import annotations

import os
import re
import struct
import tempfile
from pathlib import Path

CPR_BANK=16384
CPR_MAX_BANKS=32


def cpr_container(raw: bytes) -> bytes:
    """Wrap a raw Amstrad GX4000/Plus cartridge in the RIFF ``AMS!`` container cap32 reads.

    No-Intro distributes GX4000 cartridges as raw ``.bin`` banks; libretro cap32
    only loads cartridges from ``.cpr`` (test machine, 16/11/2026: BASIC screen instead
    of the game).
    """
    if not raw or len(raw)%CPR_BANK or len(raw)//CPR_BANK>CPR_MAX_BANKS:
        raise ValueError('Cartouche GX4000 brute de taille inattendue')
    chunks=b''.join(b'cb%02d'%index+struct.pack('<I',CPR_BANK)+raw[offset:offset+CPR_BANK]
                    for index,offset in enumerate(range(0,len(raw),CPR_BANK)))
    return b'RIFF'+struct.pack('<I',4+len(chunks))+b'AMS!'+chunks


def needs_cpr(rom: Path, args) -> bool:
    return rom.suffix.lower()=='.bin' and any(re.search(r'(^|/)cap32_libretro\.so$',str(value)) for value in args)


def derived_cpr(rom: Path, data_dir: Path, rom_id: str) -> Path:
    """Write ``<data>/derived/<rom_id>.cpr`` atomically (0600) and return it."""
    if not re.fullmatch(r'[0-9a-f]{32}',rom_id): raise ValueError('Identifiant de jeu invalide')
    if rom.is_symlink() or rom.stat().st_size>CPR_BANK*CPR_MAX_BANKS:
        raise ValueError('Cartouche GX4000 brute de taille inattendue')
    data=cpr_container(rom.read_bytes())
    directory=Path(data_dir)/'derived';directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    target=directory/f'{rom_id}.cpr'
    descriptor,temporary=tempfile.mkstemp(dir=directory,prefix='.cpr-')
    try:
        with os.fdopen(descriptor,'wb') as stream: stream.write(data)
        os.chmod(temporary,0o600);os.replace(temporary,target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True);raise
    return target


def retroarch_config_dir(home: Path, args) -> Path:
    if 'org.libretro.RetroArch' in {str(value) for value in args}:
        return Path(home)/'.var/app/org.libretro.RetroArch/config/retroarch'
    return Path(home)/'.config/retroarch'


def ensure_cpr_core_options(home: Path, args, rom_id: str) -> Path | None:
    """cap32 refuses a cartridge unless the model is 6128+ ("Please select CPC6128+").

    RetroArch reads game-specific core options from ``config/cap32/<content>.opt``;
    the derived content is named after the ROMDeck id, so this file concerns only
    that game. The user's global ``cap32.opt`` is copied, never modified, and an
    existing game file is left untouched.
    """
    if not re.fullmatch(r'[0-9a-f]{32}',rom_id): return None
    directory=retroarch_config_dir(home,args)/'config'/'cap32'
    target=directory/f'{rom_id}.opt'
    if target.exists() or target.is_symlink(): return target
    base=directory/'cap32.opt'
    lines=[]
    if base.is_file() and not base.is_symlink() and base.stat().st_size<=65536:
        lines=[line for line in base.read_text(encoding='utf-8',errors='replace').splitlines()
               if line.strip() and not line.startswith('cap32_model ')]
    directory.mkdir(parents=True,exist_ok=True)
    descriptor,temporary=tempfile.mkstemp(dir=directory,prefix='.opt-')
    try:
        with os.fdopen(descriptor,'w',encoding='utf-8') as stream:
            stream.write('\n'.join([*lines,'cap32_model = "6128+"'])+'\n')
        os.chmod(temporary,0o600);os.replace(temporary,target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True);raise
    return target


def _dol_required(header: bytes) -> int:
    offsets=struct.unpack('>18I',header[0:72]);sizes=struct.unpack('>18I',header[144:216])
    return max([offset+((size+31)&~31) for offset,size in zip(offsets,sizes) if size]+[0])


def dol_padded_length(data: bytes) -> int:
    """Length Dolphin's DolReader requires: every non-empty section's end, padded to 32 bytes.

    Dolphin bound-checks ``offset + AlignUp(size, 32)`` and silently rejects the
    file otherwise ("Failed to init core"). test machine, 16/11/2026: the 240p Test
    Suite Wii DOL ends 12 bytes short. Returns 0 when nothing is needed.
    """
    if len(data)<0x100: return 0
    required=_dol_required(data[:0x100])
    return required if len(data)<required<=len(data)+31 else 0


def needs_dol_padding(rom: Path, args) -> bool:
    if rom.suffix.lower()!='.dol' or not any('dolphin' in str(value).lower() for value in args): return False
    try:
        if rom.is_symlink(): return False
        size=rom.stat().st_size
        with rom.open('rb') as stream: header=stream.read(0x100)
    except OSError:
        return False
    if len(header)<0x100: return False
    return size<_dol_required(header)<=size+31


def derived_padded_dol(rom: Path, data_dir: Path, rom_id: str) -> Path:
    """Write ``<data>/derived/<rom_id>.dol``: the original bytes plus zero padding (0600)."""
    if not re.fullmatch(r'[0-9a-f]{32}',rom_id): raise ValueError('Identifiant de jeu invalide')
    data=rom.read_bytes();required=dol_padded_length(data)
    if not required: raise ValueError('Exécutable DOL sans remplissage nécessaire')
    directory=Path(data_dir)/'derived';directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    target=directory/f'{rom_id}.dol'
    descriptor,temporary=tempfile.mkstemp(dir=directory,prefix='.dol-')
    try:
        with os.fdopen(descriptor,'wb') as stream: stream.write(data+b'\0'*(required-len(data)))
        os.chmod(temporary,0o600);os.replace(temporary,target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True);raise
    return target


ATARI_EXECUTABLE_EXTENSIONS = {'COM','EXE','XEX','OBJ','BIN'}
ATARI_DOS_FILES = {'DOS','DUP','AUTORUN'}


def atari_dos2_files(path: Path) -> list[tuple[str,str]]:
    """In-use (name, extension) of an ATR disk's Atari DOS 2.x directory (sectors 361-368)."""
    try:
        path=Path(path)
        if path.is_symlink() or not path.is_file() or path.stat().st_size>16*1024*1024: return []
        with path.open('rb') as stream:
            header=stream.read(16)
            if len(header)<16 or header[0:2]!=b'\x96\x02': return []
            sector_size=int.from_bytes(header[4:6],'little')
            if sector_size not in (128,256): return []
            files=[]
            for sector in range(361,369):
                offset=(16+(sector-1)*128 if sector_size==128
                        else 16+3*128+(sector-4)*256)
                stream.seek(offset);data=stream.read(128)
                if len(data)<128: return []
                for index in range(8):
                    entry=data[index*16:(index+1)*16]
                    flag=entry[0]
                    if flag==0: return files
                    if flag&0x80 or not flag&0x40: continue
                    raw=entry[5:16]
                    if any(byte<0x20 or byte>0x7e for byte in raw): return []
                    files.append((raw[:8].decode('ascii').strip(),raw[8:].decode('ascii').strip()))
            return files
    except OSError:
        return []


def atari_disk_needs_basic(path: Path) -> bool:
    """A DOS disk holding a BASIC program and no machine-code executable.

    test machine, 16/11/2026: « Adventure Island » (ADVNTISL.BAS + AUTORUN.SYS) stops on
    the DOS 2.5 menu with BASIC disabled, and starts (« RESTORE OLD GAME (Y/N)? »)
    once the atari800 core enables its internal BASIC.
    """
    if Path(path).suffix.lower()!='.atr': return False
    files=atari_dos2_files(path)
    programs=[(name,ext) for name,ext in files if name not in ATARI_DOS_FILES]
    return (any(ext=='BAS' for _,ext in programs)
            and not any(ext in ATARI_EXECUTABLE_EXTENSIONS for _,ext in programs))


def ensure_atari800_basic_options(home: Path, args, rom_path: Path) -> Path | None:
    """Game-specific atari800 options enabling BASIC, for this content only.

    RetroArch reads ``config/Atari800/<content name>.opt``. The user's global
    ``Atari800.opt`` is copied, never modified, and an existing game file is kept.
    """
    if not any(str(value).endswith('atari800_libretro.so') for value in args): return None
    rom_path=Path(rom_path)
    if not atari_disk_needs_basic(rom_path): return None
    directory=retroarch_config_dir(home,args)/'config'/'Atari800'
    target=directory/f'{rom_path.stem}.opt'
    if target.exists() or target.is_symlink(): return target
    base=directory/'Atari800.opt'
    lines=[]
    if base.is_file() and not base.is_symlink() and base.stat().st_size<=65536:
        lines=[line for line in base.read_text(encoding='utf-8',errors='replace').splitlines()
               if line.strip() and not line.startswith('atari800_internalbasic ')]
    directory.mkdir(parents=True,exist_ok=True)
    descriptor,temporary=tempfile.mkstemp(dir=directory,prefix='.opt-')
    try:
        with os.fdopen(descriptor,'w',encoding='utf-8') as stream:
            stream.write('\n'.join([*lines,'atari800_internalbasic = "enabled"'])+'\n')
        os.chmod(temporary,0o600);os.replace(temporary,target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True);raise
    return target
