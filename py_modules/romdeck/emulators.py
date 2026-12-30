"""Read-only EmuDeck discovery and per-system executable choices."""
from __future__ import annotations
from pathlib import Path
import copy
import hashlib
import threading
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import time
from .database import Database
from .systems import SYSTEMS
from .bios import link_recognised, readiness as bios_readiness, valid_prod_keys
from .installer import within
from .cartridge import (derived_cpr, derived_padded_dol, ensure_cpr_core_options, needs_cpr,
                        needs_dol_padding, ensure_atari800_basic_options)
from .runtime_process import flatpak_app_id, flatpak_app_running
from .switch_firmware import firmware_present as switch_firmware_present
from .controllers import (status as controller_status,
                          launch_arguments as controller_launch_arguments,
                          launch_environment as controller_launch_environment,
                          merge_launch_arguments, xemu_launch_config)
from .mgba import ensure_config as ensure_mgba_config, is_sdl as is_mgba_sdl
from .lichii import ensure_config as ensure_lichii_config, is_lichii
from .xbox_iso import layout as xbox_disc_layout
from .mame_computers import MACHINE_OPTIONS, MAME_COMPUTERS, NO_EMULATOR, autoboot_table, media_table
from .vita3k import launch_arguments as vita3k_launch_arguments, system_files_present as vita3k_system_files

EMULATOR_ALIASES = {
  'retroarch': ('retroarch',), 'mesen': ('mesen','Mesen'), 'snes9x': ('snes9x',),
  'gopher64': ('gopher64',), 'simple64': ('simple64',),
  'mgba': ('mgba','mGBA','mgba-qt'), 'melonDS': ('melonDS','melonds'),
  'azahar': ('azahar',), 'lime3ds': ('lime3ds',), 'dolphin-emu': ('dolphin-emu','dolphin-emu-qt'),
  'cemu': ('cemu',), 'eden': ('eden','Eden'), 'lichii': ('lichii','Lichii'), 'ryujinx': ('ryujinx','Ryujinx'),
  'mednafen': ('mednafen',), 'flycast': ('flycast',), 'duckstation': ('duckstation','duckstation-qt'),
  'pcsx2': ('pcsx2','PCSX2'), 'rpcs3': ('rpcs3',), 'ppsspp': ('ppsspp','PPSSPPQt'),
  'vita3k': ('vita3k',), 'mame': ('mame',), 'dosbox-staging': ('dosbox-staging',),
  'scummvm': ('scummvm',), 'xemu': ('xemu',), 'xenia': ('xenia','xenia_canary'),
  'stella': ('stella',), 'a7800': ('a7800',), 'virtualjaguar': ('virtualjaguar',),
  'bigpemu': ('bigpemu','BigPEmu'),
  'hatari': ('hatari',), 'atari800': ('atari800',),
  'rmg': ('RMG','rmg'), 'primehack': ('primehack',),
  'supermodel': ('supermodel',), 'shadps4': ('shadps4','shadPS4'), 'openmsx': ('openmsx',),
  # Model 2 Emulator is a Windows program: found only through EmuDeck's launcher (EMUDECK_LAUNCHERS).
  'model2': ('model2emu',),
  'ares': ('ares',),
  # Flathub only: VICE has one program per machine (x64sc, xvic, xplus4); a native
  # x64sc found on PATH would launch the wrong machine for VIC-20 or Plus/4 games.
  'vice': (), 'amiberry': ('amiberry',), 'sameboy': ('sameboy',), 'bsnes': ('bsnes',),
  'blastem': ('blastem',), 'punes': ('punes',),
}

# These Flatpak emulators write the cartridge save next to the ROM (melonDS
# `<rom>.sav`, mGBA `<rom>.sav`); with a read-only grant melonDS reports
# "Unable to write to DS save" (test machine, 16/11/2026). Only the game's own
# directory is granted read-write, never the ROMDeck data root.
SAVE_BESIDE_ROM_APPS = frozenset({'net.kuribo64.melonDS','io.mgba.mGBA'})
# Ryujinx opens a homebrew NRO/NSO read-write (ProcessLoader.LoadNxo) and falls
# back to its library on "Read-only file system" (test machine, 16/11/2026).
WRITE_OPEN_ROM_APPS = {'io.github.ryubing.Ryujinx':('.nro','.nso'),'org.ryujinx.Ryujinx':('.nro','.nso')}


# Cores that write in their own folder of RetroArch's system directory and crash
# when it is read-only (MAME 2003-Plus: hiscore.dat, artwork; test machine, 16/11/2026).
CORE_SYSTEM_WRITE_DIRS = {'mame2003_plus_libretro.so':'mame2003-plus'}


def core_system_write_dir(args, system_root: Path | None) -> Path | None:
    """Create and return the core's own system subfolder; never the system root itself."""
    if system_root is None or '-L' not in args: return None
    index=list(args).index('-L')+1
    folder=CORE_SYSTEM_WRITE_DIRS.get(Path(str(args[index])).name) if index<len(args) else None
    if not folder: return None
    candidate=Path(system_root)/folder
    try:
        if candidate.is_symlink(): return None
        candidate.mkdir(exist_ok=True)
        return candidate.resolve() if candidate.is_dir() and not candidate.is_symlink() else None
    except OSError:
        return None


def game_directory_writable(app_id: str, rom: Path) -> bool:
    return app_id in SAVE_BESIDE_ROM_APPS or rom.suffix.lower() in WRITE_OPEN_ROM_APPS.get(app_id,())

FLATPAK_APPS = {
  'retroarch': ('org.libretro.RetroArch',),
  'gopher64': ('io.github.gopher64.gopher64',), 'mgba': ('io.mgba.mGBA',),
  'melonDS': ('net.kuribo64.melonDS',), 'azahar': ('org.azahar_emu.Azahar',),
  'lime3ds': ('io.github.lime3ds.Lime3DS',),
  'dolphin-emu': ('org.DolphinEmu.dolphin-emu',), 'cemu': ('info.cemu.Cemu',),
  # Ryubing is the maintained successor. Keep the archived Ryujinx ID only for
  # discovery/migration of existing user installations.
  'ryujinx': ('io.github.ryubing.Ryujinx','org.ryujinx.Ryujinx'),
  'flycast': ('org.flycast.Flycast',),
  'duckstation': ('org.duckstation.DuckStation',), 'pcsx2': ('net.pcsx2.PCSX2',),
  'rpcs3': ('net.rpcs3.RPCS3',), 'ppsspp': ('org.ppsspp.PPSSPP',),
  # Vita3K is not on Flathub (18/11/2026): only a native or EmuDeck copy is detected.
  'mame': ('org.mamedev.MAME',),
  'dosbox-staging': ('io.github.dosbox-staging',),
  'scummvm': ('org.scummvm.ScummVM',),
  'xemu': ('app.xemu.xemu',),
  'stella': ('io.github.stella_emu.Stella',),
  'rmg': ('com.github.Rosalie241.RMG',),
  'primehack': ('io.github.shiiion.primehack',),
  'supermodel': ('com.supermodel3.Supermodel',),
  'openmsx': ('org.openmsx.openMSX',),
  'shadps4': ('net.shadps4.shadPS4',),
  'ares': ('dev.ares.ares',),
  # Flathub Hatari 2.5 ships EmuTOS (tos.img, etos256us.img) in /app/share/hatari.
  'hatari': ('org.tuxfamily.hatari',),
  # Added 18/11/2026 as alternatives, after the existing choices of each console. Not
  # DeSmuME (GTK window with menus, no full-screen option) nor the Snes9x Flatpak (same).
  'vice': ('net.sf.VICE',), 'amiberry': ('com.blitterstudio.amiberry',),
  'sameboy': ('io.github.sameboy.SameBoy',), 'bsnes': ('dev.bsnes.bsnes',),
  'blastem': ('com.retrodev.blastem',), 'punes': ('io.github.punesemu.puNES',),
}

# Only profiles with a documented, bounded direct-file launch shape belong here.
# RetroArch is deliberately excluded until an installed core is resolved.
def _openmsx_joystick(port: int) -> str:
    """Port N's mapping on host pad joyN, once SDL has announced it (openMSX refuses a binding to a missing pad).
    Kept for the upgrade of profiles generated by alpha.443 to alpha.486 (OPENMSX_JOYSTICKS_443)."""
    return (f'after time 2 {{if {{"joy{port}" in [openmsx_info joystick]}} '
            f'{{set msxjoystick{port}_config [string map {{J joy{port}}} $::romdeck_joy]}}}}')


OPENMSX_JOY_MAPPING = ('set romdeck_joy {UP {{J -axis1} {J hat0 up}} DOWN {{J +axis1} {J hat0 down}} '
                       'LEFT {{J -axis0} {J hat0 left}} RIGHT {{J +axis0} {J hat0 right}} A {{J button0}} B {{J button1}}}')
OPENMSX_JOYSTICKS_443 = ('-command',OPENMSX_JOY_MAPPING,'-command',_openmsx_joystick(1),'-command',_openmsx_joystick(2),
                         '-command','plug joyporta msxjoystick1; plug joyportb msxjoystick2')
# 30/12/2026 (field report, test console, Steam Input with virtual Xbox 360 pads, openMSX portable): the ports were plugged but
# the pad did nothing, and openMSX's menu bar stayed over the game. Hypothesis (not checked on that console): the host
# pads openMSX listed there were not named joy1 and joy2 (SDL numbers the pads it opens, the ones Steam hides included),
# so the « joyN in the list » test bound nothing. MSX port N now takes the N-th pad openMSX lists, whatever its number,
# and the binding is made again four seconds later for a pad announced late; a failure never stops the game (catch).
# The game goes full screen, where openMSX's menu bar fades out (imgui.ini mainMenuBarFade), two seconds after the start:
# test machine, 30/12/2026 (Antarctic Adventure, openMSX 22 Flatpak under gamescope): « set fullscreen on » given at the
# start left the 640x480 picture in the bottom-left corner of the 1280x800 screen; set once the window is shown, the
# picture fills the screen. The bar only fades while the pointer is away from it (gamescope's pointer stayed on it there).
OPENMSX_BIND = ('proc romdeck_bind {n} {set j [lindex [lsort -dictionary [openmsx_info joystick]] [expr {$n-1}]]; '
                'if {$j ne ""} {set ::msxjoystick${n}_config [string map [list J $j] $::romdeck_joy]}}')
OPENMSX_REBIND = 'foreach t {2 6} {after time $t {catch {romdeck_bind 1}; catch {romdeck_bind 2}}}'


OPENMSX_FULLSCREEN = 'after realtime 2 {set fullscreen on}'
OPENMSX_JOYSTICKS_487 = ('-command',OPENMSX_JOY_MAPPING,'-command',OPENMSX_BIND,'-command',OPENMSX_REBIND,
                         '-command','plug joyporta msxjoystick1; plug joyportb msxjoystick2',
                         '-command','set fullscreen on')


# One « -command » each: configure() takes arguments of at most 200 characters. J stands for the host pad.
# Each key holds a list of bindings, one « joyN input » element each (MSXJoystick::getDefaultConfig).
OPENMSX_JOYSTICKS = ('-command',OPENMSX_JOY_MAPPING,'-command',OPENMSX_BIND,'-command',OPENMSX_REBIND,
                     '-command','plug joyporta msxjoystick1; plug joyportb msxjoystick2',
                     '-command',OPENMSX_FULLSCREEN)


AUTO_ARGS = {
  # Mesen --fullscreen: an earlier test machine note reported a black frame, but that
  # capture method returned black for every window once the display slept.
  # Rechecked 16/11/2026 with the display awake: the Mesen ELF shows the game
  # full screen without its menu bar; the AppDir build ignores the option and
  # stays visible with its menu bar, so the option is harmless there.
  'mesen': ('{rom}','--fullscreen','--donotsavesettings'), 'snes9x': ('{rom}',),
  'gopher64': ('-f','{rom}'), 'simple64': ('{rom}',),
  # Azahar -f, DuckStation/PCSX2 -fullscreen: without them the menu and status
  # bars stay on screen; all three remain visible under gamescope (test machine, 16/11/2026).
  # melonDS 1.1: -f/--fullscreen (test machine, 20/11/2026: without it the window kept its menu bar).
  'mgba': ('-f','{rom}'), 'melonDS': ('-f','{rom}'), 'azahar': ('-f','{rom}'),
  'lime3ds': ('{rom}',),
  # Skip Dolphin's first-run analytics question without opting the player in.
  # These command-line layer values are session-scoped and keep telemetry off.
  'dolphin-emu': ('-b','--config=Dolphin.Analytics.PermissionAsked=True',
                  '--config=Dolphin.Analytics.Enabled=False','-e','{rom}'),
  'cemu': ('-g','{rom}'),
  # ROMDeck launches the atomically extracted AppDir because Eden's DwarFS
  # AppImage runtime daemonizes its mounted child and exits immediately.
  # Eden's Qt frontend accepts yuzu-compatible -f/-g options.  AppImage
  # runtime options are transport details and must not be forwarded to Qt.
  'eden': ('-f','-g','{rom}'),
  # Lichii BC-250 keeps Eden's -f/-g (its tools/bc250-install.sh: lichii -f -g <game>).
  'lichii': ('-f','-g','{rom}'),
  'ryujinx': ('-f','{rom}'),
  'mednafen': ('{rom}',), 'flycast': ('{rom}',),
  'duckstation': ('-batch','-fullscreen','{rom}'), 'pcsx2': ('-batch','-fullscreen','{rom}'),
  'rpcs3': ('--no-gui','{rom}'),
  'ppsspp': ('{rom}',),
  # EmuDeck-style DOS entries are launcher configuration files.  DOSBox
  # Staging documents --conf for layering one exact game configuration;
  # arbitrary ZIP archives are not directly launchable content.
  'dosbox-staging': ('--fullscreen','--conf','{rom}'), 'scummvm': ('{rom}',),
  'stella': ('{rom}',),
  'xemu': ('-full-screen','-dvd_path','{rom}'),
  'rmg': ('--fullscreen','--nogui','--quit-after-emulation','{rom}'),
  'primehack': ('-b','-e','{rom}'),
  'supermodel': ('{rom}',),
  # Only through EmuDeck's launcher (LAUNCHER_ARGS): the set name, looked up in the emulator's `roms` folder.
  'model2': ('{rom_name}',),
  # C-BIOS MSX2+ (shipped with openMSX) runs MSX1 and MSX2 cartridges without system ROMs.
  # alpha.443 (test machine, 01/12/2026, Antarctic Adventure « PLAY with JOYSTICK »): the penguin ignored the pad. openMSX
  # plugs « msxjoystick1 » in port A, but computes its default mapping when it is created, before SDL announces the pads
  # (src/input/JoystickManager.cc), so « msxjoystick1_config » was empty; set at once, « Invalid binding: joy1 » stops
  # openMSX. Two seconds in, each MSX joystick gets host pad joyN when present (stick or D-pad, A button 0, B button 1).
  'openmsx': ('-machine','C-BIOS_MSX2+',*OPENMSX_JOYSTICKS,'{rom}'),
  # MAME needs the driver (set basename), not the archive path. Keep its ROM
  # lookup bounded to the imported file's exact parent directory.
  'mame': ('-rompath','{rom_dir}','{rom_name}'),
  'ares': ('{rom}',),
  # Hatari: `hatari [options] [diskimage]`; -f/--fullscreen is a documented option.
  'hatari': ('--fullscreen','{rom}'),
  # Vita3K: the SDL frontend is a plain window that runs the game and quits with it
  # (no Qt interface or first-run wizard); a .vpk is installed, then run.
  'vita3k': ('--frontend','sdl','-F','{rom}'),
  'shadps4': ('-g','{rom}','-f','true'),
  # 02/12/2026: Atari800's SDL build (-fullscreen; the first pad is joystick 1 by default).
  'atari800': ('-fullscreen','{rom}'),
  # Xenia Canary: cvars as --name=value. Not portable, so saves and installed content stay
  # in ~/.local/share/Xenia when ROMDeck replaces its AppDir.
  'xenia': ('--fullscreen=true','--portable=false','{rom}'),
  # VICE: the file argument is autostarted (disk, tape, cartridge, program); the
  # full-screen option depends on the machine (SYSTEM_ARGS).
  'vice': ('{rom}',),
  # Amiberry: -G starts emulation without its GUI; the file type is detected.
  'amiberry': ('--model','A500','-G','{rom}'),
  'sameboy': ('--fullscreen','{rom}'), 'bsnes': ('--fullscreen','{rom}'),
  'blastem': ('-f','{rom}'), 'punes': ('--fullscreen','yes','--hidden-gui','{rom}'),
}

# Conservative local-controller capabilities. These describe preparation, not
# game-specific player counts: that metadata belongs to GameSourceHub.
# MAME standalone for EmuDeck consoles ROMDeck had no emulator for (16-17/11/2026):
# each cartridge console names its MAME machine and media slot. Only consoles that
# boot without a system ROM are listed; the others need MAME BIOS sets GameSourceHub
# does not publish yet. Game & Watch is not handled: GameSourceHub ships single .bin
# dumps, not MAME sets, and EmuDeck uses the gw core's .mgw files.
# Mesen per console. FDS: a game waiting for « side B » cannot be served from a
# controller (test machine, 17/11/2026, « Bめんをせっとしてね ») — Mesen's own option inserts
# the requested side; with --donotsavesettings nothing is written to settings.json.
MESEN_SYSTEM_ARGS = {
  'fds': ('{rom}','--fullscreen','--donotsavesettings','--nes.fdsAutoInsertDisk=true'),
}

# Files an emulator can open, when it is narrower than the console's formats: SameBoy
# answers « Cartridge type 117 is not yet supported » to a zipped ROM (test machine, 18/11/2026).
ADAPTER_EXTENSIONS = {'sameboy':('.gb','.gbc','.sgb','.isx')}


def adapter_reads(adapter: str, path) -> bool:
    allowed=ADAPTER_EXTENSIONS.get(adapter)
    return allowed is None or Path(str(path or '')).suffix.lower() in allowed


# VICE program per machine, chosen with `flatpak run --command=<program>`.
VICE_PROGRAMS = {'c64':'x64sc','vic20':'xvic','c16':'xplus4','pet':'xpet','maxmachine':'x64sc'}
AMIBERRY_MODELS = {'amiga':'A500','amiga600':'A600','amiga1200':'A1200','amigacd32':'CD32'}
# VICE has no generic -fullscreen: each video chip has its own option (VICII, VIC, TED);
# +fullscreen-decorations hides the menu and status bars there (VICE 3.10, test machine 18/11/2026).
VICE_FULLSCREEN = {'c64':'-VICIIfull','vic20':'-VICfull','c16':'-TEDfull','pet':'-CRTCfull','maxmachine':'-VICIIfull'}
# Commodore MAX Machine cartridges run on the C64 in its Ultimax mode (VICE « -model ultimax »).
VICE_MODEL_ARGS = {'maxmachine':('-model','ultimax')}
# VIC-20 cartridges named by their load address are not autostarted by VICE: each
# address has its own option (A.E. (World).60 exited at once, test machine 18/11/2026).
VIC20_CARTRIDGE_OPTIONS = {'.20':'-cart2','.40':'-cart4','.60':'-cart6','.a0':'-cartA','.b0':'-cartB'}


def vice_cartridge_arguments(args: list, rom: str) -> list:
    """Put the VIC-20 address option just before the cartridge, nothing for other files."""
    option=VIC20_CARTRIDGE_OPTIONS.get(Path(rom).suffix.lower())
    if not option or '--command=xvic' not in args or rom not in args or option in args: return list(args)
    index=args.index(rom)
    return [*args[:index],option,*args[index:]]


SYSTEM_ARGS = {
  'amiberry': {system:('--model',model,'-G','{rom}') for system,model in AMIBERRY_MODELS.items()},
  'vice': {system:(*VICE_MODEL_ARGS.get(system,()),option,'+fullscreen-decorations','{rom}') for system,option in VICE_FULLSCREEN.items()},
  # Infocom and other Z-code games through ScummVM's Glk engine: the game is detected in its folder.
  'scummvm': {'zmachine':('-f','--auto-detect','--path={rom_dir}')},
}


# EmuDeck's Windows emulators, run by Proton through EmuDeck's own launcher (test console survey, 25/11/2026): the
# launcher in `<tools>/launchers`, the program under `<roms>`. The launcher picks Proton, the prefix and the
# Steam app id itself, as from ES-DE or Steam ROM Manager; ROMDeck passes the same argument they do.
EMUDECK_LAUNCHERS = {
  'xenia': ('xenia.sh','xbox360/xenia_canary.exe'),
  'model2': ('model-2-emulator.sh','model2/emulator_multicpu.exe'),
}
# Steam ROM Manager gives Xenia `"Z:${filePath}"` (a Windows path into Wine's Z: drive); ES-DE gives
# Model 2 `%BASENAME%`, the set name the emulator looks up in its `roms` folder.
LAUNCHER_ARGS = {'xenia': ('Z:{rom}',), 'model2': ('{rom_name}',)}


def profile_arguments(adapter: str, system: str, candidate: dict, home: Path | None = None) -> list:
    """Launch arguments of an automatic profile for one console (prefix included)."""
    prefix=list(candidate.get('launch_prefix',[]))
    if candidate.get('backend')=='emudeck-launcher':
        return [*prefix,*LAUNCHER_ARGS[adapter]] if adapter in LAUNCHER_ARGS else []
    if adapter=='openmsx': prefix=_openmsx_prefix(prefix,Path(home or Path.home()))
    if adapter=='vice':
        program=VICE_PROGRAMS.get(system)
        if not program or prefix[:1]!=['run']: return []
        prefix=['run',f'--command={program}',*prefix[1:]]
    if adapter=='xenia':
        # Xenia writes xenia.log next to its executable, inside the AppDir an update replaces.
        log=Path(home or Path.home())/'.local/share/Xenia/xenia.log'
        return [*prefix,*AUTO_ARGS['xenia'][:-1],f'--log_file={log}',AUTO_ARGS['xenia'][-1]]
    if adapter=='mame': args=MAME_SYSTEM_ARGS.get(system,AUTO_ARGS['mame'])
    elif adapter=='mesen': args=MESEN_SYSTEM_ARGS.get(system,AUTO_ARGS['mesen'])
    else: args=SYSTEM_ARGS.get(adapter,{}).get(system,AUTO_ARGS.get(adapter,()))
    return [*prefix,*args]


MAME_SYSTEM_ARGS = {
  'arcadia2001': ('arcadia','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'pv1000': ('pv1000','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  # Machines with a BIOS set: the launch appends the BIOS folder to -rompath.
  'gamate': ('gamate','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'scv': ('scv','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'creativision': ('crvision','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'gamecom': ('gamecom','-rompath','{rom_dir}','-cart1','{rom}','-skip_gameinfo'),
  'astrocade': ('astrocde','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'coco': ('coco3','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'gamemaster': ('gmaster','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'adventurevision': ('advision','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'pv2000': ('pv2000','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'superacan': ('supracan','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  'studio2': ('studio2','-rompath','{rom_dir}','-cart','{rom}','-skip_gameinfo'),
  # Oric Atmos: a tape is loaded by typing CLOAD"" (MAME reads « \\n » as Return) once
  # BASIC is ready: at 2 s « CL » was lost (test machine, 21/11/2026: « OAD"" ?SYNTAX ERROR »).
  # The launcher turns a .dsk into « -ext microdisc -flop1 » (oric_disk_arguments).
  'oric': ('orica','-rompath','{rom_dir}','-cass','{rom}','-autoboot_delay','5',
           '-autoboot_command','CLOAD""\\n','-skip_gameinfo'),
  # 02/12/2026: computers of the GameSourceHub catalogue (mame_computers.py); « {media} » becomes the media option
  # MAME gives the game's file type (mame_media_arguments, and the Steam launcher).
  **{row[0]:(row[2],'-rompath','{rom_dir}',*MACHINE_OPTIONS.get(row[0],()),'{media}','{rom}','-skip_gameinfo')
     for row in MAME_COMPUTERS},
}
MAME_MEDIA = media_table()
MAME_AUTOBOOT = autoboot_table()


def mame_media_arguments(args: list[str], system: str, rom_path: str) -> list[str]:
    """« {media} » replaced by the MAME media option of this file type (-flop1, -cass, -cart…)."""
    if '{media}' not in args: return list(args)
    option=MAME_MEDIA.get(system,{}).get(Path(str(rom_path)).suffix.lower())
    if not option: raise ValueError('Type de fichier non pris en charge par cette machine MAME')
    result=[option if item=='{media}' else item for item in args]
    autoboot=MAME_AUTOBOOT.get(system,{}).get(Path(str(rom_path)).suffix.lower())
    if autoboot and '-autoboot_command' not in result:
        result.extend(('-autoboot_delay',autoboot[0],'-autoboot_command',autoboot[1]))
    return result



def oric_disk_arguments(args: list[str], rom_path: str) -> list[str]:
    """A disk image boots through the Microdisc controller, without the tape command."""
    if not str(rom_path).lower().endswith('.dsk') or 'orica' not in args or '-cass' not in args:
        return list(args)
    out=[];skip=0
    for index,item in enumerate(args):
        if skip: skip-=1;continue
        if item in ('-autoboot_delay','-autoboot_command'): skip=1;continue
        if item=='-cass': out.extend(('-ext','microdisc','-flop1'));continue
        out.append(item)
    return out

# MAME machine sets (BIOS) per console, installed in the BIOS folder.
MAME_MACHINE_SETS = {'gamate':'gamate.zip','scv':'scv.zip','creativision':'crvision.zip',
                     'gamecom':'gamecom.zip','astrocade':'astrocde.zip','coco':'coco3.zip',
                     'gamemaster':'gmaster.zip','adventurevision':'advision.zip','pv2000':'pv2000.zip',
                     'superacan':'supracan.zip',
                     **{row[0]:row[3][0]+'.zip' for row in MAME_COMPUTERS}}

CONTROLLER_PROFILES = {
  'mesen': (4,'automatic','Capacité ajustée selon la console MesenCE'),
  'snes9x': (5,'automatic','Manettes SDL détectées automatiquement'),
  'gopher64': (4,'setup_required','Mapping Xbox/Steam Input par défaut pour P1 ; affecter explicitement les ports multijoueurs'),
  'simple64': (4,'setup_required','Affecter chaque port dans les réglages de simple64'),
  'mgba': (1,'limited','Le multijoueur local requiert un adaptateur link dédié'),
  'melonDS': (1,'limited','Le multijoueur DS utilise le réseau, pas plusieurs pads locaux'),
  'azahar': (1,'limited','Le multijoueur 3DS utilise le réseau local émulé, pas plusieurs pads locaux'),
  'lime3ds': (1,'limited','Le multijoueur 3DS utilise le réseau local émulé, pas plusieurs pads locaux'),
  'dolphin-emu': (4,'setup_required','Préconfigurer les ports GameCube/Wii dans Dolphin'),
  'cemu': (8,'setup_required','Créer et affecter un profil de contrôleur par joueur dans Cemu'),
  'eden': (8,'setup_required','Affecter les joueurs et profils dans les réglages d’entrée'),
  'lichii': (8,'setup_required','Affecter les joueurs et profils dans les réglages d’entrée de Lichii'),
  'ryujinx': (8,'setup_required','Profils Pro Controller ou paire de Joy-Con préparés depuis les manettes SDL2 détectées'),
  'mednafen': (8,'setup_required','Affecter les ports et éventuels multitaps dans Mednafen'),
  'flycast': (4,'setup_required','Vérifier les ports Maple et profils Flycast'),
  'duckstation': (8,'setup_required','Activer le multitap si le jeu le nécessite'),
  'pcsx2': (8,'setup_required','Activer le multitap et affecter les ports si nécessaire'),
  'rpcs3': (7,'setup_required','Affecter les handlers et joueurs dans RPCS3'),
  'ppsspp': (1,'limited','Le multijoueur PSP utilise le réseau ad hoc'),
  'vita3k': (1,'limited','Le multijoueur Vita ne correspond pas à plusieurs pads locaux'),
  'retroarch': (16,'setup_required','Le core et les ports RetroPad doivent être connus'),
  'mame': (4,'setup_required','Affecter les entrées joueur dans MAME'),
  'dosbox-staging': (2,'setup_required','Manette vue comme joystick PC ; jeu au clavier : modèle clavier de Steam Input'),
  'scummvm': (1,'limited','Jeux principalement mono-joueur'),
  'xemu': (4,'setup_required','Affecter les quatre ports Xbox après validation du matériel émulé'),
  'xenia': (4,'setup_required','Créer un profil Xenia au premier « Sign In » (Steam + X : clavier) ; ROMDeck le reconnecte ensuite'),
  'stella': (4,'setup_required','Choisir le type de contrôleur Atari déclaré par le jeu'),
  'bigpemu': (2,'setup_required','Affecter les deux ports Jaguar dans BigPEmu et vérifier le pavé numérique'),
  'a7800': (2,'setup_required','Vérifier les deux ports Atari 7800 et le type de contrôleur'),
  'virtualjaguar': (2,'setup_required','Vérifier les deux ports Jaguar et le mapping clavier numérique'),
  'hatari': (2,'setup_required','Configurer les ports joystick Atari ST selon le jeu'),
  'atari800': (4,'setup_required','Configurer les ports Atari 8-bit selon le jeu et le modèle'),
  'rmg': (4,'setup_required','Ports N64 préparés par ROMDeck dans l’ordre des manettes Steam'),
  'primehack': (4,'setup_required','Profil Dolphin/PrimeHack à affecter selon les contrôleurs'),
  'supermodel': (2,'setup_required','Configurer les entrées Model 3 selon la borne'),
  'model2': (2,'setup_required','Configurer les entrées Model 2 dans Model 2 Emulator (F1 : touches)'),
  'openmsx': (2,'setup_required','Ports joystick A et B reliés aux manettes 1 et 2 par ROMDeck au lancement'),
  'shadps4': (4,'setup_required','Compatibilité et profils d’entrée à valider jeu par jeu'),
  'ares': (4,'setup_required','Configurer les ports de la console sélectionnée dans ares'),
  'vice': (2,'setup_required','Choisir dans VICE le port joystick attendu par le jeu'),
  'amiberry': (2,'setup_required','Vérifier dans Amiberry le port joystick attendu par le jeu'),
  'sameboy': (1,'limited','Le multijoueur local requiert un adaptateur link dédié'),
  'bsnes': (2,'setup_required','Affecter les deux ports SNES dans bsnes'),
  'blastem': (2,'setup_required','Affecter les deux ports Mega Drive dans BlastEm'),
  'punes': (4,'setup_required','Ports 1 et 2 préparés par ROMDeck ; Four Score à régler dans puNES pour trois ou quatre joueurs'),
}

# Exact installed libretro core names only.  The system column narrows what the
# player may explicitly select; ROMDeck never guesses a core from a ROM suffix.
RETROARCH_CORES = {
  'mesen': ('Mesen', ('nes',)),
  'fceumm': ('FCEUmm', ('nes',)),
  'nestopia': ('Nestopia UE', ('nes',)),
  'snes9x': ('Snes9x', ('snes','satellaview','sufamiturbo')),
  'mesen-s': ('Mesen-S', ('snes','satellaview','sufamiturbo')),
  'mupen64plus_next': ('Mupen64Plus-Next', ('n64',)),
  'parallel_n64': ('ParaLLEl N64', ('n64',)),
  'gambatte': ('Gambatte', ('gb','gbc')),
  'mgba': ('mGBA', ('gb','gbc','gba')),
  'sameboy': ('SameBoy', ('gb','gbc')),
  'vba_next': ('VBA Next', ('gba',)),
  'melonds': ('melonDS', ('nds',)),
  # Genesis Plus GX has no Sega Pico support (test machine, 16/11/2026: black screen); PicoDrive has.
  'genesis_plus_gx': ('Genesis Plus GX', ('genesis','sg1000','sms','gg','segacd')),
  'picodrive': ('PicoDrive', ('genesis','pico','sg1000','sms','gg','segacd','sega32x')),
  'mednafen_saturn': ('Beetle Saturn', ('saturn',)),
  'flycast': ('Flycast', ('dreamcast','naomi','atomiswave')),
  'beetle_psx_hw': ('Beetle PSX HW', ('psx',)),
  'beetle_psx': ('Beetle PSX', ('psx',)),
  'pcsx_rearmed': ('PCSX-ReARMed', ('psx',)),
  # The libretro files are mednafen_psx(_hw)_libretro.so and swanstation_libretro.so, the ids GameSourceHub publishes
  # (test machine, 24/11/2026: « Core non reconnu » for both). The beetle_psx ids above stay for settings that name them.
  'mednafen_psx': ('Beetle PSX', ('psx',)),
  'mednafen_psx_hw': ('Beetle PSX HW', ('psx',)),
  'swanstation': ('SwanStation', ('psx',)),
  'ppsspp': ('PPSSPP', ('psp',)),
  'fbneo': ('FinalBurn Neo', ('arcade','fbneo','neogeo','neogeocd')),
  'mame': ('MAME', ('arcade','mame','neogeo')),
  'mame2003_plus': ('MAME 2003-Plus', ('arcade','mame')),
  'opera': ('Opera', ('3do',)),
  # Beetle PCE Fast has no SuperGrafx support (test machine, 16/11/2026: white screen
  # on « 1941: Counter Attack ») ; Beetle SuperGrafx and Beetle PCE have.
  'mednafen_pce_fast': ('Beetle PCE Fast', ('pcengine','pcenginecd')),
  'mednafen_supergrafx': ('Beetle SuperGrafx', ('pcengine','pcenginecd','supergrafx')),
  'mednafen_pce': ('Beetle PCE', ('pcengine','pcenginecd','supergrafx')),
  'mednafen_pcfx': ('Beetle PC-FX', ('pcfx',)),
  'gearcoleco': ('Gearcoleco', ('colecovision',)),
  'freechaf': ('FreeChaF', ('channelf',)),
  'o2em': ('O2EM', ('odyssey2',)),
  'pokemini': ('PokeMini', ('pokemini',)),
  'potator': ('Potator', ('supervision',)),
  'vecx': ('vecx', ('vectrex',)),
  'same_cdi': ('SAME CD-i', ('cdi',)),
  'stella': ('Stella', ('atari2600',)),
  'a5200': ('Atari800 5200', ('atari5200',)),
  'prosystem': ('ProSystem', ('atari7800',)),
  'handy': ('Handy', ('atarilynx',)),
  'virtualjaguar': ('Virtual Jaguar', ('atarijaguar',)),
  'atari800': ('Atari800', ('atari800',)),
  'puae': ('PUAE', ('amiga','amiga600','amiga1200','amigacd32')),
  'vice_xplus4': ('VICE xplus4', ('c16',)),
  'vice_x64': ('VICE x64', ('c64',)),
  'vice_x64sc': ('VICE x64sc', ('c64',)),
  'vice_xvic': ('VICE xvic', ('vic20',)),
  'cap32': ('Caprice32', ('amstradcpc','gx4000')),
  'mednafen_wswan': ('Beetle Cygne', ('wonderswan','wonderswancolor')),
  'mednafen_vb': ('Beetle VB', ('virtualboy',)),
  'mednafen_ngp': ('Beetle NeoPop', ('ngp','ngpc')),
  'freeintv': ('FreeIntv', ('intellivision',)),
  'fuse': ('Fuse', ('zxspectrum',)),
  'np2kai': ('Neko Project II Kai', ('pc98',)),
  'px68k': ('PX68k', ('x68000',)),
  '81': ('EightyOne', ('zx81','timex1000')),
}

# Field report of 30/12/2026 (EmuDeck RetroArch with Gambatte and mGBA): with several verified cores, Game Boy, Game Boy
# Color and Game Gear stayed without an emulator (« profil ou core à confirmer manuellement ») and « Jouer » greyed. For these
# consoles the first installed core of this order is chosen; the player can still pick another one in Systèmes. Every other
# console keeps asking when several cores are installed.
RETROARCH_CORE_PREFERENCE = {
  'gb': ('gambatte','mgba','sameboy'),
  'gbc': ('gambatte','mgba','sameboy'),
  'gba': ('mgba','vba_next'),
  'gg': ('genesis_plus_gx','picodrive'),
}


def preferred_retroarch_core(system: str, cores: list[dict]) -> dict | None:
    """The core auto_configure takes among several installed ones: only for consoles with a preference order."""
    if len(cores)==1: return cores[0]
    by_id={str(core.get('id') or ''):core for core in cores}
    for core_id in RETROARCH_CORE_PREFERENCE.get(system,()):
        if core_id in by_id: return by_id[core_id]
    return None

PROVIDER_CORE_CONTEXT_ALIASES = {
  'cap32':'caprice32',
  'mednafen_pcfx':'beetle_pcfx',
}


def provider_core_context_id(core_id: str) -> str:
    """Map an installed core identity to GameSourceHub's BIOS profile identity."""
    value=str(core_id or '').strip().lower()
    return 'libretro:'+PROVIDER_CORE_CONTEXT_ALIASES.get(value,value) if value else ''

MESEN_CONTROLLER_PROFILES = {
  'nes': (4,'automatic','Deux ports NES ou Four Score transactionnel'),
  'snes': (5,'setup_required','Deux ports SNES ou Super Multitap transactionnel'),
  'sms': (2,'setup_required','Deux ports Master System transactionnels'),
  'pcengine': (5,'setup_required','TurboTap PC Engine transactionnel jusqu’à cinq joueurs'),
  'gb': (1,'limited','Le multijoueur Game Boy requiert un adaptateur link dédié'),
  'gbc': (1,'limited','Le multijoueur Game Boy Color requiert un adaptateur link dédié'),
  'gba': (1,'limited','Le multijoueur GBA requiert un adaptateur link dédié'),
  'gg': (1,'limited','Le multijoueur Game Gear requiert un adaptateur link dédié'),
}

# RetroArch announced 16 local players for every console (test machine, 16/11/2026: a Mega
# Drive game showed « capacité effective 16 »). Bound it by the console's maximum with
# its official adapters (Four Score, Super Multitap, Team Player/4-Way Play, TurboTap,
# PlayStation multitap); handhelds link consoles together instead of sharing pads.
_RA_HANDHELD_NOTE='Console portable : le multijoueur passe par un câble link, pas par plusieurs manettes'
RETROARCH_SYSTEM_PLAYERS = {
  **{system:(1,'limited',_RA_HANDHELD_NOTE) for system in (
     'gb','gbc','gba','gg','ngp','ngpc','atarilynx','wonderswan','wonderswancolor',
     'pokemini','supervision','virtualboy')},
  'nes':(4,'setup_required','Deux ports NES, quatre joueurs avec le Four Score'),
  'snes':(5,'setup_required','Deux ports SNES, cinq joueurs avec le Super Multitap'),
  'genesis':(8,'setup_required','Deux ports, jusqu’à huit joueurs avec Team Player ou 4-Way Play'),
  'sms':(2,'setup_required','Deux ports Master System'),
  'pcengine':(5,'setup_required','Un port PC Engine, cinq joueurs avec le TurboTap'),
  'psx':(8,'setup_required','Deux ports, huit joueurs avec deux multitaps'),
  **{system:(4,'setup_required','Quatre ports manette') for system in ('n64','dreamcast','atari5200')},
}

_EMUDECK_SETTING_KEYS=('emulationPath','romsPath','biosPath','toolsPath')


def _emudeck_setting_value(raw: str, home: Path) -> Path | None:
    """Parse one path assignment without sourcing user-controlled shell code."""
    if not isinstance(raw,str) or not raw or len(raw)>4096 or '\0' in raw:
        return None
    if '$(' in raw or '`' in raw:
        return None
    try:
        lexer=shlex.shlex(raw,posix=True);lexer.whitespace_split=True;lexer.commenters='#'
        values=list(lexer)
    except ValueError:
        return None
    if len(values)!=1:
        return None
    value=values[0]
    home_text=str(Path(home).resolve())
    if value=='~': value=home_text
    elif value.startswith('~/'): value=home_text+'/'+value[2:]
    elif value=='$HOME' or value=='${HOME}': value=home_text
    elif value.startswith('$HOME/'): value=home_text+'/'+value[6:]
    elif value.startswith('${HOME}/'): value=home_text+'/'+value[8:]
    if '$' in value or '\n' in value or '\r' in value:
        return None
    path=Path(value)
    return path if path.is_absolute() else None


def _emudeck_configured_layout(home: Path) -> dict | None:
    """Read only EmuDeck's documented settings.sh path assignments."""
    home=Path(home).resolve();config_root=home/'.config'/'EmuDeck'
    settings=config_root/'settings.sh'
    try:
        resolved=settings.resolve(strict=True)
        if not within(resolved,config_root.resolve(strict=True)):
            return None
        stat=resolved.stat()
        if not resolved.is_file() or stat.st_size>128*1024 or stat.st_uid!=home.stat().st_uid:
            return None
        payload=resolved.read_text(encoding='utf-8',errors='strict')
    except (OSError,UnicodeError):
        return None
    found={}
    pattern=re.compile(r'^\s*(?:export\s+)?('+'|'.join(_EMUDECK_SETTING_KEYS)+r')\s*=\s*(.*?)\s*$')
    for line in payload.splitlines():
        match=pattern.match(line)
        if not match: continue
        path=_emudeck_setting_value(match.group(2),home)
        if path is not None: found[match.group(1)]=path
    base=found.get('emulationPath')
    if base is None:
        for key in ('romsPath','biosPath','toolsPath'):
            if key in found:
                base=found[key].parent;break
    if base is None:return None
    # EmuDeck's cloud save sync (25/11/2026): only its on/off switch is read, never the provider or its account.
    # It runs from EmuDeck's own launchers (download before, upload after a game), not for games ROMDeck starts.
    sync=re.search(r'^\s*(?:export\s+)?cloud_sync_status\s*=\s*["\']?(true|false)["\']?\s*$',payload,re.M)
    return {'base':base,'roms':found.get('romsPath',base/'roms'),
            'bios':found.get('biosPath',base/'bios'),
            'tools':found.get('toolsPath',base/'tools'),'source':'settings',
            'cloud_sync':bool(sync and sync.group(1)=='true')}


def _emudeck_layouts(home: Path):
    home=Path(home).resolve();layouts=[]
    configured=_emudeck_configured_layout(home)
    if configured:layouts.append(configured)
    layouts.extend({'base':base,'roms':base/'roms','bios':base/'bios',
                    'tools':base/'tools','source':'fallback'}
                   for base in (home/'Emulation',home/'Games'/'Emulation'))
    result=[];seen=set()
    for layout in layouts:
        identity=tuple(str(Path(layout[key]).absolute()) for key in ('base','roms','bios','tools'))
        if identity in seen:continue
        seen.add(identity);result.append(layout)
    return result


_GIT_HASH=re.compile(r'^[0-9a-f]{40}$')
_GIT_NAME=re.compile(r'^[A-Za-z0-9._-]{1,100}(/[A-Za-z0-9._-]{1,100}){0,3}$')


def _small_text(path: Path, root: Path, limit: int) -> str:
    try:
        resolved=path.resolve(strict=True)
        if not within(resolved,root) or not resolved.is_file() or resolved.stat().st_size>limit: return ''
        return resolved.read_text(encoding='ascii',errors='strict')
    except (OSError,UnicodeError):
        return ''


def emudeck_version(home: Path) -> dict | None:
    """EmuDeck's version, read from its backend's git files without running git.

    EmuDeck writes no version file: on the test console (25/11/2026) only ``git describe`` in
    ``~/.config/EmuDeck/backend`` gave it (``2.7EA-143-g52258a6``, branch ``main``). ROMDeck reads
    HEAD and the matching ref; a tag is named only when it points exactly at that commit."""
    try: root=(Path(home)/'.config'/'EmuDeck').resolve(strict=True)
    except OSError: return None
    git=root/'backend'/'.git'
    if not git.is_dir() or git.is_symlink(): return None
    head=_small_text(git/'HEAD',root,256).strip()
    branch='';commit=''
    packed=_small_text(git/'packed-refs',root,2*1024*1024).splitlines()
    if head.startswith('ref: refs/heads/'):
        branch=head[len('ref: refs/heads/'):]
        if not _GIT_NAME.match(branch) or '..' in branch: return None
        commit=_small_text(git/'refs'/'heads'/branch,root,128).strip()
        if not commit:
            commit=next((line.split(' ',1)[0] for line in packed if line.endswith(' refs/heads/'+branch)),'')
    else:
        commit=head
    if not _GIT_HASH.match(commit): return None
    tag='';previous=''
    for line in packed:
        if line.startswith('^') and line[1:]==commit and previous: tag=previous;break
        parts=line.split(' ',1)
        previous=parts[1][len('refs/tags/'):] if len(parts)==2 and parts[1].startswith('refs/tags/') else ''
        if previous and parts[0]==commit: tag=previous;break
    if not tag:
        try: loose=[item for item in list((git/'refs'/'tags').iterdir())[:2000] if item.is_file()]
        except OSError: loose=[]
        tag=next((item.name for item in loose if _small_text(item,root,128).strip()==commit),'')
    if tag and not _GIT_NAME.match(tag): tag=''
    return {'branch':branch,'commit':commit[:7],'tag':tag}


def emudeck_status(home: Path):
    version=emudeck_version(home)
    return [{'base':str(item['base']),'roms':str(item['roms']),'bios':str(item['bios']),
             'tools':str(item['tools']),'source':item['source'],
             'exists':Path(item['roms']).is_dir(),'bios_exists':Path(item['bios']).is_dir(),
             'tools_exists':Path(item['tools']).is_dir(),
             **({'cloud_sync':True} if item.get('cloud_sync') else {}),
             **({'version':version} if version and item['source']=='settings' else {})} for item in _emudeck_layouts(home)]


def _flatpak_installed(app_id: str, home: Path) -> bool:
    roots=(Path(home)/'.local/share/flatpak',Path('/var/lib/flatpak'))
    return any((root/'app'/app_id/'current').exists() or (root/'exports/bin'/app_id).exists()
               for root in roots)


def _packaged_binary(path) -> bool:
    """AppDir runner or AppImage, as opposed to a plain executable."""
    path=Path(path)
    return (path.suffix.lower()=='.appimage'
            or any(part.lower().endswith('.appdir') for part in path.parts))


_EMUDECK_SUBPATHS={'ryujinx':('publish/Ryujinx',)}


def emudeck_managed(path, home: Path) -> bool:
    """True when EmuDeck is installed and this emulator lies in one of its install folders."""
    home=Path(home)
    if not (home/'.config'/'EmuDeck'/'settings.sh').is_file(): return False
    try: resolved=Path(path).resolve()
    except (OSError,RuntimeError): return False
    roots=[home/'Applications',*(Path(item['tools']) for item in _emudeck_layouts(home))]
    return any(within(resolved,root.resolve()) for root in roots if root.is_dir())


# 25/12/2026: emulators the player installed outside EmuDeck: Gear Lever keeps its AppImages in ~/AppImages, and a
# downloaded build is often put in ~/.local/bin, out of Decky's small PATH. Same matching rules as EmuDeck's folders.
USER_APP_FOLDERS = ('AppImages', '.local/bin')


def _user_binary(adapter: str, home: Path) -> str:
    return _binary_in_folders(adapter,Path(home),tuple(Path(home)/folder for folder in USER_APP_FOLDERS),emudeck=False)


def _emudeck_binary(adapter: str, home: Path):
    return _binary_in_folders(adapter,home,(home/'Applications',*(Path(item['tools']) for item in _emudeck_layouts(home))))


def _binary_in_folders(adapter: str, home: Path, roots, emudeck: bool = True):
    validation_root=(home/'homebrew/data/ROMDeck/validation-tools').resolve()
    needles={alias.lower().replace('-','') for alias in EMULATOR_ALIASES[adapter]}
    needles.add(adapter.lower().replace('-emu','').replace('-',''))
    exact_names={alias.lower() for alias in EMULATOR_ALIASES[adapter]}
    candidates=[]
    for root in roots:
        if not root.is_dir(): continue
        try: entries=list(root.iterdir())
        except OSError: continue
        for path in entries[:1000]:
            try:
                if within(path.resolve(),validation_root): continue
            except OSError:
                continue
            compact=path.name.lower().replace('-','')
            if path.is_dir() and path.name.lower().endswith('.appdir') and any(needle in compact for needle in needles):
                runner=path/'AppRun'
                if runner.is_file() and os.access(runner,os.X_OK): candidates.append(runner)
                continue
            # EmuDeck installs Vita3K as a folder, ~/Applications/Vita3K/Vita3K (test console survey, 25/11/2026):
            # one level down, only a file named exactly like the emulator.
            if path.is_dir() and not path.is_symlink() and path.name.lower() in exact_names:
                try: inner=[item for item in list(path.iterdir())[:200] if item.name.lower() in exact_names]
                except OSError: inner=[]
                candidates.extend(item for item in inner if item.is_file() and not item.is_symlink() and os.access(item,os.X_OK))
                continue
            if any(needle in compact for needle in needles) and path.is_file() and os.access(path,os.X_OK):
                if (path.name.lower() in exact_names or path.suffix.lower()=='.appimage'
                        or root.name=='tools'):
                    candidates.append(path)
    # EmuDeck's own folders whose name is not the emulator's: Ryujinx (Ryubing) is unpacked into
    # ~/Applications/publish (EmuDeck's emuDeckRyujinx.sh; « publish » seen on the test console, 25/11/2026).
    for relative in (_EMUDECK_SUBPATHS.get(adapter,()) if emudeck else ()):
        path=home/'Applications'/relative
        try:
            if (path.is_file() and not path.is_symlink() and not path.parent.is_symlink()
                    and os.access(path,os.X_OK)): candidates.append(path)
        except OSError: pass
    def priority(path: Path):
        appdir=path.name.lower()=='apprun' and path.parent.name.lower().endswith('.appdir')
        packaging=0 if appdir else 1 if path.suffix.lower()=='.appimage' else 2
        # Mesen: test machine, 16/11/2026, two MesenCE 2.2.1 builds side by side. The plain
        # binary (commit 20ba206) opens the game full screen; the Mesen.AppDir build
        # (commit 4b8a196) gets the same --fullscreen but keeps its menu bar (SNES,
        # Game Gear, GB...). The plain binary therefore wins for Mesen only.
        if adapter=='mesen': packaging={2:0,0:1,1:2}[packaging]
        # test machine, 01/12/2026: the AppDir ROMDeck installed itself (its marker) comes first. For Mesen it wraps the plain
        # binary (MesenCE release zip), and ROMDeck keeps it up to date; EmuDeck's Mesen binary otherwise hid it.
        try: managed=appdir and (path.parent/'.romdeck-source.sha256').is_file()
        except OSError: managed=False
        return (0 if managed else 1,packaging,len(str(path)),str(path).lower())
    return str(sorted(candidates,key=priority)[0]) if candidates else ''


def _emudeck_launcher(adapter: str, home: Path) -> str:
    """EmuDeck's launcher of a Windows emulator, when both it and the program it runs are installed."""
    names=EMUDECK_LAUNCHERS.get(adapter)
    if not names: return ''
    for layout in _emudeck_layouts(home):
        script=Path(layout['tools'])/'launchers'/names[0]
        program=Path(layout['roms'])/names[1]
        try:
            if (script.is_file() and not script.is_symlink() and not script.parent.is_symlink()
                    and os.access(script,os.X_OK) and program.is_file() and not program.is_symlink()):
                return str(script)
        except OSError:
            continue
    return ''


_PROTON_SETTING=re.compile(r'^FORCED_PROTON_VER=(.*)$',re.M)
_LIBRARY_PATH=re.compile(r'^\s*"path"\s+"([^"]{1,400})"',re.M)


def emudeck_launcher_proton(launcher: Path, home: Path) -> dict:
    """The Proton an EmuDeck launcher asks for and whether Steam has it, found the way EmuDeck's
    proton-launch.sh looks (`steamapps/common/Proton <version>` or `compatibilitytools.d/<version>`, in every
    Steam library). test machine, 25/11/2026: without Proton Experimental the script waited on a zenity box that Game
    Mode never shows, for a game started by ROMDeck outside Steam."""
    home=Path(home);version='- Experimental'
    text=_small_text(Path(str(launcher)+'.config'),Path(launcher).parent,4096)
    match=_PROTON_SETTING.search(text) if text else None
    if match:
        value=match.group(1).strip().strip('"\'').strip()
        if value and re.fullmatch(r'[A-Za-z0-9 ._+-]{1,64}',value): version=value
    steam_roots=[home/'.steam/root',home/'.steam/steam',home/'.local/share/Steam']
    libraries=list(steam_roots)
    for root in steam_roots:
        listing=_small_text(root/'steamapps/libraryfolders.vdf',root.resolve(),65536) if root.is_dir() else ''
        libraries.extend(Path(path) for path in _LIBRARY_PATH.findall(listing or '')[:16])
    found=False
    for library in libraries:
        try:
            if ((library/'steamapps/common'/f'Proton {version}'/'proton').is_file()
                    or (library/'compatibilitytools.d'/version/'proton').is_file()):
                found=True;break
        except (OSError,ValueError):
            continue
    return {'version':version,'name':'Proton Experimental' if version=='- Experimental' else version,'found':found}


def _native_binary(aliases, roots=(Path('/usr/local/bin'),Path('/usr/local/games'),
                                   Path('/usr/bin'),Path('/usr/games'))):
    """Find distro binaries omitted from Decky's deliberately small PATH."""
    for root in roots:
        for alias in aliases:
            candidate=root/alias
            if candidate.is_file() and os.access(candidate,os.X_OK):
                return str(candidate)
    return ''


_INSTALLED_MEMO: dict = {}
_INSTALLED_MEMO_LOCK = threading.Lock()
INSTALLED_MEMO_SECONDS = 5.0


def invalidate_installed_emulators():
    with _INSTALLED_MEMO_LOCK: _INSTALLED_MEMO.clear()


def _installed_fingerprint(home: Path) -> tuple:
    folders=[*(os.environ.get('PATH','').split(os.pathsep)),'/usr/local/bin','/usr/local/games',
             '/usr/bin','/usr/games',home/'Applications',home/'homebrew/data/ROMDeck/validation-tools',
             *(home/folder for folder in USER_APP_FOLDERS)]
    for root in (home/'.local/share/flatpak',Path('/var/lib/flatpak')):
        folders.extend((root/'app',root/'exports/bin'))
    try:
        for item in _emudeck_layouts(home): folders.extend((Path(item['tools']),Path(item['tools'])/'launchers'))
    except OSError: pass
    stamps=[]
    for folder in folders:
        try: stamps.append((str(folder),os.stat(folder).st_mtime_ns))
        except (OSError,ValueError): stamps.append((str(folder),0))
    return tuple(stamps)


def installed_emulators(home: Path | None = None):
    """Emulators found on this machine; memoised 5 s while their folders are unchanged.

    It is asked for by every Store preview, adapter, core and diagnostic, and each time
    walked PATH, Flatpak and EmuDeck for ~40 emulators (audit B-10, 18/11/2026). A folder
    whose entries change (install, removal) invalidates the memo at once; installs done
    by ROMDeck also clear it explicitly.
    """
    home=Path(home or Path.home())
    key=str(home);fingerprint=_installed_fingerprint(home);now=time.monotonic()
    with _INSTALLED_MEMO_LOCK:
        cached=_INSTALLED_MEMO.get(key)
        if cached and cached[1]==fingerprint and now-cached[0]<INSTALLED_MEMO_SECONDS:
            return copy.deepcopy(cached[2])
    result=_installed_emulators_uncached(home)
    with _INSTALLED_MEMO_LOCK:
        if len(_INSTALLED_MEMO)>8: _INSTALLED_MEMO.clear()
        _INSTALLED_MEMO[key]=(now,fingerprint,copy.deepcopy(result))
    return result


def _installed_emulators_uncached(home: Path):
    """One entry per emulator, the first found in PATH → native → EmuDeck → Flatpak order (what every caller uses),
    and its other installed copies in `alternatives`. test console, 23/11/2026: Azahar's Flatpak, installed by ROMDeck at
    the player's request beside EmuDeck's older AppImage, was never offered, the AppImage always winning."""
    result=[]
    flatpak=shutil.which('flatpak')
    for name,aliases in EMULATOR_ALIASES.items():
        found_copies=[]
        binary=next((p for alias in aliases if (p:=shutil.which(alias))),None) or _native_binary(aliases)
        if binary: found_copies.append((binary,'native',[]))
        emudeck=_emudeck_binary(name,home)
        if emudeck:
            found=Path(emudeck)
            found_copies.append((emudeck,'emudeck-appdir' if found.name.lower()=='apprun' and found.parent.name.lower().endswith('.appdir')
                                 else 'emudeck-appimage' if found.suffix.lower()=='.appimage' else 'emudeck-portable',[]))
        launcher=_emudeck_launcher(name,home)
        if launcher: found_copies.append((launcher,'emudeck-launcher',[]))
        user=_user_binary(name,home)
        if user and all(user!=path for path,_,_ in found_copies):
            found=Path(user)
            found_copies.append((user,'appdir' if found.name.lower()=='apprun' else
                                 'appimage' if found.suffix.lower()=='.appimage' else 'user-binary',[]))
        app_id=next((app for app in FLATPAK_APPS.get(name,()) if _flatpak_installed(app,home)),None) if flatpak else None
        if flatpak and app_id: found_copies.append((flatpak,'flatpak',['run',app_id]))
        if not found_copies: continue
        binary,backend,prefix=found_copies[0]
        systems=[system.id for system in SYSTEMS.values() if name in system.emulator_candidates]
        result.append({'id':name,'path':binary,'systems':systems,
                       'backend':backend,'launch_prefix':prefix,
                       'auto_profile':name in AUTO_ARGS,
                       'alternatives':[{'path':path,'backend':kind,'launch_prefix':launch}
                                       for path,kind,launch in found_copies[1:]]})
    return result


def _emulator_copies(item: dict) -> list[dict]:
    """The detected emulator and its other installed copies, each a full entry (same id and systems)."""
    return [item,*[{**item,**copy,'alternatives':[]} for copy in item.get('alternatives') or []]]


def _split_choice(value: str) -> tuple[str,str]:
    """« azahar » or « azahar@flatpak » (a copy other than the first found) → (adapter, backend)."""
    adapter,_,backend=str(value or '').partition('@')
    return adapter,backend


def _retroarch_core_roots(home: Path) -> list[tuple[Path,Path]]:
    home=Path(home).resolve()
    roots=[(home/'.config/retroarch/cores',home),
           (home/'.var/app/org.libretro.RetroArch/config/retroarch/cores',home)]
    for layout in _emudeck_layouts(home):
        tools=Path(layout['tools'])
        roots.extend(((tools/'retroarch/cores',tools),(tools/'RetroArch/cores',tools)))
    result=[];seen=set()
    for root,allowed_base in roots:
        identity=(str(root.absolute()),str(allowed_base.absolute()))
        if identity not in seen:
            seen.add(identity);result.append((root,allowed_base))
    return result


def _is_elf_shared_object(path: Path) -> bool:
    try:
        with path.open('rb') as stream:
            header=stream.read(20)
    except OSError:
        return False
    if len(header)<20 or header[:4]!=b'\x7fELF' or header[4] not in (1,2): return False
    byteorder='little' if header[5]==1 else 'big' if header[5]==2 else ''
    if not byteorder or int.from_bytes(header[16:18],byteorder)!=3:
        return False
    expected_machine={
      'x86_64':62,'amd64':62,
      'aarch64':183,'arm64':183,
      'i386':3,'i486':3,'i586':3,'i686':3,'x86':3,
      'arm':40,'armv6l':40,'armv7l':40,
    }.get(platform.machine().lower())
    return expected_machine is None or int.from_bytes(header[18:20],byteorder)==expected_machine


def retroarch_cores(home: Path | None = None, system: str = '') -> list[dict]:
    """Inventory readable user-owned cores from bounded, known directories."""
    player_home=Path(home or Path.home()).resolve();found=[];seen=set()
    for priority,(root,allowed_base) in enumerate(_retroarch_core_roots(player_home)):
        try:
            resolved_root=root.resolve(strict=True)
            resolved_base=allowed_base.resolve(strict=True)
            if not within(resolved_root,resolved_base) or not resolved_root.is_dir(): continue
            entries=sorted(resolved_root.iterdir(),key=lambda item:item.name.lower())[:512]
        except OSError:
            continue
        for candidate in entries:
            if candidate.is_symlink() or not candidate.name.endswith('_libretro.so'): continue
            core_id=candidate.name[:-len('_libretro.so')]
            contract=RETROARCH_CORES.get(core_id)
            if not contract or core_id in seen: continue
            label,systems=contract
            if system and system not in systems: continue
            try:
                path=candidate.resolve(strict=True)
                stat=path.stat()
                if (not within(path,resolved_root) or not path.is_file() or stat.st_size<18
                        or stat.st_uid!=player_home.stat().st_uid or not os.access(path,os.R_OK)
                        or not _is_elf_shared_object(path)):
                    continue
            except OSError:
                continue
            seen.add(core_id)
            found.append({'id':core_id,'label':label,'systems':list(systems),
                          'path':str(path),'filename':candidate.name,'rootPriority':priority})
    return found


def _selected_retroarch_core(choice) -> str:
    if not choice or choice.get('adapter')!='retroarch': return ''
    try: args=json.loads(choice.get('args_json') or '[]')
    except (TypeError,ValueError): return ''
    values=[str(value) for value in args]
    for index,value in enumerate(values):
        core=''
        if value in ('-L','--libretro') and index+1<len(values): core=values[index+1]
        elif value.startswith('--libretro='): core=value.partition('=')[2]
        if core.endswith('_libretro.so'):
            return Path(core).name[:-len('_libretro.so')]
    return ''


def _retroarch_core_path(args) -> Path | None:
    values=[str(value) for value in (args or [])]
    for index,value in enumerate(values):
        core=''
        if value in ('-L','--libretro') and index+1<len(values): core=values[index+1]
        elif value.startswith('--libretro='): core=value.partition('=')[2]
        if core.endswith('_libretro.so'):
            return Path(core)
    return None


# FBNeo loads a Neo Geo CD disc only through its `neocd` subsystem; without it the core
# answers « Romset is unknown » (test machine, 17/11/2026, Neo Turf Masters .chd).
RETROARCH_SUBSYSTEMS = {('neogeocd','fbneo'):'neocd'}


def retroarch_subsystem_arguments(system: str, args) -> list[str]:
    core=_retroarch_core_path(args)
    name=core.name[:-len('_libretro.so')] if core else ''
    subsystem=RETROARCH_SUBSYSTEMS.get((system,name))
    return ['--subsystem',subsystem] if subsystem else []


def retroarch_user_save_dirs(home: Path) -> list[Path]:
    """Save and state folders RetroArch uses on its own (its retroarch.cfg, else defaults)."""
    folders=[]
    for config in (Path(home)/'.var/app/org.libretro.RetroArch/config/retroarch',Path(home)/'.config/retroarch'):
        cfg=config/'retroarch.cfg'
        if not config.is_dir(): continue
        values={}
        try:
            if cfg.is_file() and cfg.stat().st_size<4*1024*1024:
                for line in cfg.read_text(encoding='utf-8',errors='replace').splitlines():
                    key,_,value=line.partition('=')
                    key=key.strip()
                    if key in ('savefile_directory','savestate_directory'):
                        values[key]=value.strip().strip('"')
        except OSError:
            pass
        for key,default in (('savefile_directory','saves'),('savestate_directory','states')):
            raw=values.get(key) or ''
            if raw in ('','default'): path=config/default
            elif raw.startswith('~/'): path=Path(home)/raw[2:]
            elif raw.startswith('/'): path=Path(raw)
            else: continue
            if path not in folders: folders.append(path)
    return folders


def retroarch_save_dirs(save_root) -> tuple[Path,Path] | None:
    """Saves and states under the chosen save folder (EmuDeck layout: retroarch/saves, retroarch/states)."""
    if not isinstance(save_root,str) or not save_root.startswith('/') or any(char in save_root for char in ('\n','\r','\x00','"',';',':','=')):
        return None
    base=Path(save_root)/'retroarch'
    return base/'saves',base/'states'


# 23/11/2026: emulator menus usable with the controller. RetroArch's own menu (save states, disc, core options,
# quit) had no controller combination on the test machine (« input_menu_toggle_gamepad_combo = "0" », Guide taken by Steam).
# ROMDeck's games get « Select + Start » (RetroArch's value 4) unless the player set a combination of their own.
# Set by the service from the « retroarch_menu_combo » setting.
RETROARCH_MENU_COMBO = True
RETROARCH_PLAYER_HOME: Path | None = None
RETROARCH_SELECT_START = '4'

# (24/11/2026, test console with EmuDeck): three consoles, three pictures — NES stretched over the 16:9 screen,
# Master System inside EmuDeck's decorative frame, PlayStation in 4:3 with bands. They came from RetroArch's per-core
# overrides, which RetroArch loads after ROMDeck's --appendconfig. For ROMDeck's games only: the game's own shape
# (« Core provided »), no overlay, overrides skipped, and nothing of this session written back to the player's
# retroarch.cfg (RetroArch saves its whole configuration on exit otherwise, as seen with netplay on 24/11/2026).
# Set by the service from the « retroarch_uniform_image » setting.
RETROARCH_UNIFORM_IMAGE = True
# test console measure, 24/11/2026 (alpha.364): « shape given by the core » still gave three widths — NES 1.28, Master System
# 1.52 (Genesis Plus GX's 8:7 pixels), PlayStation 1.33. The consoles played on a 4:3 television all get 4:3; handhelds
# and arcade (vertical games) keep their core's shape. Set by the service from « retroarch_tv_4x3 ».
RETROARCH_TV_4X3 = True
TV_4X3_SYSTEMS = frozenset({'nes','fds','snes','satellaview','sufamiturbo','n64','genesis','pico','sg1000','sms','saturn',
    'dreamcast','psx','3do','pcengine','supergrafx','pcfx','colecovision','channelf','odyssey2','cdi','atari2600',
    'atari5200','atari7800','atarijaguar','segacd','sega32x','pcenginecd','intellivision','neogeocd'})
UNIFORM_IMAGE_LINES = ('aspect_ratio_index = "22"\n', 'video_aspect_ratio_auto = "false"\n', 'video_scale_integer = "false"\n',
                       'input_overlay_enable = "false"\n', 'auto_overrides_enable = "false"\n')
# Always, whatever the image mode: with « RetroArch décide » (EmuDeck's frames and per-console shapes, 25/11/2026) RetroArch
# would otherwise write its whole configuration, ROMDeck's --appendconfig values included, back to the player's retroarch.cfg.
SESSION_ONLY_LINES = ('config_save_on_exit = "false"\n',)


# Console review of 12/12/2026, point 1: the test console's retroarch.cfg (EmuDeck) had its menu on L3 + R3 and « quit » on
# Start + Select with « quit_press_twice = false »; the game page said « Select + Start opens the menu », and that chord
# quit the game at once, without a save state. Every ROMDeck session now asks for a second press before quitting, and a
# quit combination equal to the menu one is cleared for the session. RetroArch's own codes (input_combo_type), read only.
RETROARCH_COMBOS = {'1':'Bas + Y + L1 + R1','2':'L3 + R3','3':'L1 + R1 + Start + Select','4':'Select + Start','5':'L3 + R1',
                    '6':'L1 + R1','7':'Start maintenu','8':'Select maintenu','9':'Bas + Select','10':'L2 + R2'}
SESSION_QUIT_LINES = ('quit_press_twice = "true"\n',)
# Field report of 30/12/2026 (test console, RetroArch Flatpak 1.22.2, EmuDeck's « Select + Start » quit combination): the game quit
# at the first press, ten times out of ten, although the session asked for a second one. RetroArch 1.22.2 (runloop.c, « Check
# quit hotkey ») reads a quit combination as long as it is held, frame after frame, and counts each frame as a new press:
# a press of 60 ms already lasts several frames, so « quit_press_twice » never holds for a combination. Only a quit hotkey is
# read on its edge. ROMDeck's sessions therefore never quit by a combination: the quit combination is set to none for the
# session (the player's retroarch.cfg is not modified) and the game page says how to quit (RetroArch's menu, or Steam).
SESSION_NO_QUIT_COMBO_LINE = 'input_quit_gamepad_combo = "0"\n'
# Field report of 30/12/2026, 14:25 (test console, EmuDeck's retroarch.cfg): Select + Start pressed twice 0.7 s apart still quit,
# with the combination cleared. EmuDeck binds a quit HOTKEY there: « input_enable_hotkey_btn = "4" » (Select) and
# « input_exit_emulator_btn = "6" » (Start), read on its edge, so the second press confirmed « quit_press_twice ». ROMDeck's
# sessions unbind every quit binding of RetroArch (key, button, axis, mouse button; hotkeys are not per player), so no
# pad press quits a game launched by ROMDeck; the menu (its own « Quitter ») and Steam's « Quitter le jeu » still do.
# « nul » is RetroArch's own value for an unbound input. The menu combination and the hotkey enabler are kept.
SESSION_NO_QUIT_BINDING_LINES = tuple(f'{key} = "nul"\n' for key in (
    'input_exit_emulator','input_exit_emulator_btn','input_exit_emulator_axis','input_exit_emulator_mbtn'))+(
    # « Fermer le contenu » (a hotkey too) returns to RetroArch's menu instead of quitting it (RetroArch 1.10+ setting).
    'quit_on_close_content = "0"\n',)


def _player_retroarch_combos(home: Path | None) -> dict:
    """The player's own menu and quit combinations, from the first retroarch.cfg found (Flatpak first), never written."""
    base=Path(home) if home else Path.home()
    for cfg in (base/'.var/app/org.libretro.RetroArch/config/retroarch/retroarch.cfg',base/'.config/retroarch/retroarch.cfg'):
        try:
            if not cfg.is_file(): continue
        except OSError: continue
        values=_retroarch_cfg_values(cfg,('input_menu_toggle_gamepad_combo','input_quit_gamepad_combo',
                                          'input_exit_emulator_btn','input_enable_hotkey_btn'))
        return {'menu':values.get('input_menu_toggle_gamepad_combo','0') or '0','quit':values.get('input_quit_gamepad_combo','0') or '0',
                'quitHotkey':_retroarch_quit_hotkey_label(values.get('input_enable_hotkey_btn',''),values.get('input_exit_emulator_btn',''))}
    return {'menu':'0','quit':'0','quitHotkey':''}


# RetroArch's joypad button numbers as its SDL2 and udev drivers give them for an XInput-style pad (EmuDeck: 4 Select, 6 Start).
RETROARCH_PAD_BUTTONS = {'0':'A','1':'B','2':'X','3':'Y','4':'Select','5':'Guide','6':'Start','7':'L3','8':'R3','9':'L1','10':'R1',
                         '11':'Haut','12':'Bas','13':'Gauche','14':'Droite'}


def _retroarch_quit_hotkey_label(enable: str, exit_button: str) -> str:
    """« Select + Start » for EmuDeck's quit hotkey, '' when the player's configuration binds none to a pad button."""
    exit_button=str(exit_button or '').strip()
    if exit_button in ('','nul') or not exit_button.isdigit(): return ''
    name=RETROARCH_PAD_BUTTONS.get(exit_button,f'bouton {exit_button}')
    enable=str(enable or '').strip()
    if enable in ('','nul') or not enable.isdigit(): return name
    return f'{RETROARCH_PAD_BUTTONS.get(enable,f"bouton {enable}")} + {name}'


def retroarch_session_language(home: Path | None) -> int:
    """30/12/2026 (field report, Steam in French): RetroArch's menu in the language of Steam for ROMDeck's sessions, when
    the player left RetroArch's own language at English (0, its default; EmuDeck's value). 0: nothing to add."""
    from .steam_language import retroarch_language
    base=Path(home) if home else Path.home()
    for cfg in (base/'.var/app/org.libretro.RetroArch/config/retroarch/retroarch.cfg',base/'.config/retroarch/retroarch.cfg'):
        try:
            if not cfg.is_file(): continue
        except OSError: continue
        if (_retroarch_cfg_values(cfg,('user_language',)).get('user_language') or '0')!='0': return 0
        break
    return retroarch_language(base)


# 30/12/2026 (field report, suggestion 4): the game page said how to open the menu and quit for RetroArch, PPSSPP,
# DuckStation and PCSX2 (their bindings are ROMDeck's), nothing for the others. What the emulator's own configuration
# really binds, else the way that always works since alpha.486: Steam's « Quitter le jeu » reaches every emulator.
QUIT_BY_STEAM = 'Pour quitter : bouton Steam, « Quitter le jeu »'
CONTROLS_HELP = {
    # Field report of 30/12/2026: Gopher64 closed at the first press of Select + Start.
    'gopher64': ('Gopher64 n’a pas de menu à la manette, et Select + Start le ferme aussitôt, sans confirmation',),
    # ROMDeck's Dolphin profiles bind the game pads only; Dolphin's hotkeys stay on the keyboard.
    'dolphin-emu': ('Aucun bouton de la manette n’ouvre le menu de Dolphin',),
    # Test machine, 30/12/2026: the menu bar is undocked and folded at the top-left corner (OPENMSX_MENU_WINDOW).
    'openmsx': ('Le menu d’openMSX est replié en haut à gauche (« openMSX main menu ») : il s’ouvre à la souris ou au pavé tactile',),
}


PAUSE_MENU_HELP = {
    'duckstation': ('Select + R3 ouvre le menu de DuckStation en jeu (sauvegardes d’état, réglages, quitter) dès que ROMDeck '
                    'a préparé le profil manettes (« Jouer », puis « Enregistrer puis lancer »)',),
    'pcsx2': ('Select + R3 ouvre le menu de PCSX2 en jeu (sauvegardes d’état, réglages, quitter) dès que ROMDeck '
              'a préparé le profil manettes (« Jouer », puis « Enregistrer puis lancer »)',),
}


def controls_help(adapter: str, prepared_version: str = '') -> list[str]:
    """Lines the game page shows under « Jouer »: how to open the emulator's menu and how to quit."""
    if adapter in ('retroarch', 'ppsspp', ''): return []
    if prepared_version in ('duckstation-xdg-sdl-v3', 'pcsx2-global-sdl-v5'): return []
    lines = list(CONTROLS_HELP.get(adapter, ()))
    # Field report of 30/12/2026, 14:25: DuckStation's page said « Select + R3 » only once its profile was prepared. ROMDeck's
    # profile (DuckStation v3, PCSX2 v5) binds it, and « Jouer », « Enregistrer puis lancer » prepares it: said before too.
    lines.extend(PAUSE_MENU_HELP.get(adapter, ()))
    if adapter == 'rmg' and str(prepared_version).startswith('rmg-'):
        lines.append('Select + Start ferme RMG (profil manettes ROMDeck)')
    return [*lines, QUIT_BY_STEAM]


def retroarch_session_combos(home: Path | None) -> dict:
    """What a game launched by ROMDeck really uses: the menu combination (ROMDeck's Select + Start, or the player's own),
    the quit combination (cleared when it is the menu's) and the second press always asked before quitting.
    Codes are RetroArch's; ``menuLabel``/``quitLabel`` are French names ('' when none) the page translates."""
    player=_player_retroarch_combos(home)
    added=retroarch_menu_combo(home)
    menu=added or (player['menu'] if player['menu'] in RETROARCH_COMBOS else '0')
    player_quit=player['quit'] if player['quit'] in RETROARCH_COMBOS else '0'
    # 30/12/2026: no quit combination in a ROMDeck session (SESSION_NO_QUIT_COMBO_LINE). ``playerQuitLabel`` names the
    # player's own one, which does not quit there; ``quitPressTwice`` still holds for a quit hotkey or key.
    return {'menu':menu,'menuLabel':RETROARCH_COMBOS.get(menu,''),'added':bool(added),
            'quit':'0','quitLabel':'','quitCleared':player_quit!='0',
            'playerQuit':player_quit,'playerQuitLabel':(RETROARCH_COMBOS.get(player_quit,'') if player_quit!=menu else '')
                or (player.get('quitHotkey','') if player.get('quitHotkey','')!=RETROARCH_COMBOS.get(menu,'') else ''),
            'quitPressTwice':True}


def retroarch_menu_combo(home: Path | None) -> str:
    """The combination ROMDeck adds, '' when off or when the player's retroarch.cfg already has one."""
    if not RETROARCH_MENU_COMBO: return ''
    base=Path(home) if home else Path.home()
    for cfg in (base/'.var/app/org.libretro.RetroArch/config/retroarch/retroarch.cfg',base/'.config/retroarch/retroarch.cfg'):
        try:
            if not cfg.is_file() or cfg.stat().st_size>4*1024*1024: continue
            values=_retroarch_cfg_values(cfg,('input_menu_toggle_gamepad_combo',))
        except OSError: continue
        if values.get('input_menu_toggle_gamepad_combo','0') not in ('0',''): return ''
    return RETROARCH_SELECT_START


def _retroarch_system_arguments(db: Database, bios_roots, save_root: str = '') -> tuple[list[str],Path | None]:
    """Point RetroArch at ROMDeck's managed BIOS root without changing user config.
    With a chosen save folder, games launched by ROMDeck also save there."""
    root=None
    for value in list(bios_roots or ())[:32]:
        if not isinstance(value,str) or not value or any(char in value for char in ('\n','\r','\x00')):
            continue
        try: candidate=Path(value).expanduser().resolve(strict=True)
        except (OSError,RuntimeError): continue
        if candidate.is_dir(): root=candidate;break
    # 30/12/2026: without a BIOS folder the session file is still given (menu and quit combinations, image, nothing saved
    # back): the game page described them for every RetroArch game, and only games with a BIOS folder had them.
    target=db.path.parent/'retroarch-system.cfg'
    if target.is_symlink(): raise RuntimeError('Le profil système RetroArch est un lien symbolique')
    lines=[f'# Managed by ROMDeck; user retroarch.cfg is never modified.\n']
    if root is not None:
        escaped=str(root).replace('\\','\\\\').replace('"','\\"')
        lines.append(f'system_directory = "{escaped}"\n')
    saves=retroarch_save_dirs(save_root)
    if saves is not None:
        for key,folder in zip(('savefile_directory','savestate_directory'),saves):
            if folder.is_symlink(): continue
            try: folder.mkdir(parents=True,exist_ok=True)
            except OSError: continue
            lines.append(f'{key} = "{folder}"\n')
    combos=retroarch_session_combos(RETROARCH_PLAYER_HOME)
    if combos['added']: lines.append('input_menu_toggle_gamepad_combo = "%s"\n'%combos['menu'])
    language=retroarch_session_language(RETROARCH_PLAYER_HOME)
    if language: lines.append(f'user_language = "{language}"\n')
    lines.append(SESSION_NO_QUIT_COMBO_LINE)
    lines.extend(SESSION_NO_QUIT_BINDING_LINES)
    lines.extend(SESSION_QUIT_LINES)
    if RETROARCH_UNIFORM_IMAGE: lines.extend(UNIFORM_IMAGE_LINES)
    lines.extend(SESSION_ONLY_LINES)
    payload=''.join(lines).encode('utf-8')
    try: current=target.read_bytes() if target.is_file() else b''
    except OSError: current=b''
    if current!=payload:
        target.parent.mkdir(parents=True,exist_ok=True)
        staging=target.with_name(f'.{target.name}.{os.getpid()}.{time.time_ns()}.tmp')
        try:
            with staging.open('xb') as handle:
                os.chmod(staging,0o600);handle.write(payload);handle.flush();os.fsync(handle.fileno())
            if target.is_symlink(): raise RuntimeError('Le profil système RetroArch est devenu dangereux')
            os.replace(staging,target)
        finally:
            staging.unlink(missing_ok=True)
    return ['--appendconfig',str(target.resolve())],root


def _flycast_bios_root(bios_roots) -> Path | None:
    for value in list(bios_roots or ())[:32]:
        if (not isinstance(value,str) or not value
                or any(char in value for char in ('\n','\r','\x00',',',';'))):
            continue
        try: base=Path(value).expanduser().resolve(strict=True)
        except (OSError,RuntimeError): continue
        if not base.is_dir(): continue
        for candidate in (base/'dc',base):
            try: resolved=candidate.resolve(strict=True)
            except (OSError,RuntimeError): continue
            if resolved.is_dir() and not any(char in str(resolved) for char in ('\n','\r','\x00',',',';')):
                return resolved
    return None


# openMSX 22 opens its mouse-driven « Quick Setup Editor » over the game until it is
# closed once (test machine, 16/11/2026, imgui.ini `showQuickSetupEditor=1`). ROMDeck gives the
# Flatpak its own OPENMSX_HOME inside the app's data folder, prepared without that
# window; the player's own ~/.openMSX is never read or changed.
# Test machine, 30/12/2026: openMSX draws its docked menu bar over the game while the pointer is in the top strip of the
# screen (ImGuiManager hoverMenuBar), and gamescope left the pointer there at every launch. Undocked, the menu is a
# small window ROMDeck stores collapsed at the top-left corner, in the black border around the 4:3 picture.
OPENMSX_MENU_WINDOW = b"[Window][openMSX main menu]\nPos=0,0\nSize=80,40\nCollapsed=1\n"
OPENMSX_IMGUI = (b"[openmsx][machine]\nshowQuickSetupEditor=0\n\n[openmsx][manager]\nmainMenuBarUndocked=1\nmainMenuBarFade=1\n\n"
                 + OPENMSX_MENU_WINDOW)
OPENMSX_MENU_TUCKED = '.romdeck-menu-tucked'


def tuck_openmsx_menu(ini: Path) -> bool:
    """Once per openMSX home (marker file next to imgui.ini): an imgui.ini written by an earlier ROMDeck (or by openMSX
    itself) gets the undocked, collapsed menu. A player who docks it again afterwards keeps that choice. True if changed."""
    ini=Path(ini);marker=ini.parent/OPENMSX_MENU_TUCKED
    try:
        if marker.exists() or not ini.is_file() or ini.is_symlink(): return False
        text=ini.read_bytes()
        if re.search(rb'(?m)^mainMenuBarUndocked=',text): text=re.sub(rb'(?m)^mainMenuBarUndocked=.*$',b'mainMenuBarUndocked=1',text)
        elif re.search(rb'(?m)^\[openmsx\]\[manager\]\s*$',text):
            text=re.sub(rb'(?m)^(\[openmsx\]\[manager\]\s*\n)',rb'\1mainMenuBarUndocked=1\n',text,count=1)
        else: text=text.rstrip(b'\n')+b'\n\n[openmsx][manager]\nmainMenuBarUndocked=1\nmainMenuBarFade=1\n'
        text=re.sub(rb'(?ms)^\[Window\]\[openMSX main menu\]\n(?:[^\[\n][^\n]*\n?)*',b'',text)
        text=text.rstrip(b'\n')+b'\n\n'+OPENMSX_MENU_WINDOW
        with open(ini,'r+b') as handle:   # in place: the file keeps its owner (the player), the plugin runs as root
            handle.seek(0);handle.write(text);handle.truncate()
        stat=ini.stat();marker.write_bytes(b'');os.chown(marker,stat.st_uid,stat.st_gid)
        return True
    except OSError:
        return False


OPENMSX_ARGS_WITHOUT_JOYSTICK = ('-machine','C-BIOS_MSX2+','{rom}')   # generated before alpha.443
OPENMSX_ARGS_443 = ('-machine','C-BIOS_MSX2+',*OPENMSX_JOYSTICKS_443,'{rom}')   # generated by alpha.443 to alpha.486
OPENMSX_ARGS_487 = ('-machine','C-BIOS_MSX2+',*OPENMSX_JOYSTICKS_487,'{rom}')   # generated by alpha.487


def _openmsx_old_tail(values) -> int:
    """Length of a generated openMSX tail older than the current one at the end of ``values``, 0 when none."""
    for tail in (OPENMSX_ARGS_487,OPENMSX_ARGS_443,OPENMSX_ARGS_WITHOUT_JOYSTICK):
        if len(values)>=len(tail) and list(values[-len(tail):])==list(tail): return len(tail)
    return 0


def openmsx_home(home: Path) -> Path:
    return Path(home)/'.var/app/org.openmsx.openMSX/data/romdeck-openmsx'


def ensure_openmsx_home(home: Path) -> Path:
    root=openmsx_home(home);share=root/'share';ini=share/'imgui.ini'
    share.mkdir(parents=True,exist_ok=True)
    if not ini.exists() and not ini.is_symlink():
        ini.write_bytes(OPENMSX_IMGUI)
    return root


def _openmsx_prefix(prefix, home: Path):
    """``flatpak run --env=OPENMSX_HOME=<ROMDeck home> org.openmsx.openMSX``."""
    values=list(prefix or [])
    if values[:1]!=['run'] or 'org.openmsx.openMSX' not in values: return values
    root=ensure_openmsx_home(home)
    return ['run',f'--env=OPENMSX_HOME={root}',*values[1:]]


def first_run_markers(detail: str, home: Path) -> tuple[list[str],str]:
    """Files whose state ends a first-run warning, for the Steam launcher's note:
    DuckStation is set up once a settings.ini says SetupWizardIncomplete = false, Cemu
    once its settings.xml exists (empty pattern)."""
    home=Path(home)
    if detail.startswith('DuckStation'):
        return ([str(home/'.local/share/duckstation/settings.ini'),
                 str(home/'.var/app/org.duckstation.DuckStation/config/duckstation/settings.ini'),
                 str(home/'.var/app/org.duckstation.DuckStation/data/duckstation/settings.ini')],
                r'(?im)^\s*SetupWizardIncomplete\s*=\s*false\s*$')
    if detail.startswith('Cemu'):
        return ([str(home/'.var/app/info.cemu.Cemu/config/Cemu/settings.xml'),str(home/'.config/Cemu/settings.xml'),
                 str(home/'.local/share/Cemu/settings.xml')],'')
    return [],''


# Emulators whose stock config drives player 1 from the keyboard (Dolphin) or binds nothing
# (PCSX2): a game started from Steam then ignores the controller (test machine, 17/11/2026: 18 Wheeler
# and 7 Sins stayed on « Press A / START » for 3 minutes of pad presses). Per (adapter, system):
# config files (Flatpak then native) and the pattern that proves a controller is bound.
CONTROLLER_BINDINGS = {
  ('dolphin-emu','gc'):(('.var/app/org.DolphinEmu.dolphin-emu/config/dolphin-emu/GCPadNew.ini','.config/dolphin-emu/GCPadNew.ini'),
                        r'(?ms)^\[GCPad1\][^\[]*?^\s*Device\s*=\s*(SDL|evdev)/','Dolphin est réglé sur le clavier pour la manette GameCube 1'),
  ('dolphin-emu','wii'):(('.var/app/org.DolphinEmu.dolphin-emu/config/dolphin-emu/WiimoteNew.ini','.config/dolphin-emu/WiimoteNew.ini'),
                         r'(?ms)^\[Wiimote1\][^\[]*?^\s*Device\s*=\s*(SDL|evdev)/','Dolphin est réglé sur le clavier pour la Wiimote 1'),
  ('pcsx2','ps2'):(('.var/app/net.pcsx2.PCSX2/config/PCSX2/inis/PCSX2.ini','.config/PCSX2/inis/PCSX2.ini'),
                   r'(?ms)^\[Pad1\][^\[]*?=\s*SDL-\d+/','PCSX2 n’associe aucune manette au port 1'),
  # gopher64 opens a pad only for a port whose controller_assignment names it (src/ui/input.rs):
  # with null it stays on the keyboard (test machine, 17/11/2026: hash-bench ignored A).
  # melonDS binds no joystick input by default (-1), Azahar only the keyboard.
  ('melonDS','nds'):(('.var/app/net.kuribo64.melonDS/config/melonDS/melonDS.toml','.config/melonDS/melonDS.toml'),
                     r'(?ms)^\[Instance0\.Joystick\][^\[]*?^\s*A\s*=\s*\d','melonDS n’associe aucune manette à la console'),
  ('azahar','3ds'):(('.var/app/org.azahar_emu.Azahar/config/azahar-emu/qt-config.ini','.config/azahar-emu/qt-config.ini'),
                    r'(?m)^profiles\\1\\button_a\s*=\s*"?[^"\n]*engine:sdl','Azahar est réglé sur le clavier pour la console'),
  # test machine, 01/12/2026 (GoldenEye, portable RMG 0.9.1): no « Input Plugin Profile 0 » section, the game said « No controller
  # in controller socket 1 » and the page said nothing, until « Configurer les manettes » wrote it (alpha.442).
  # alpha.442: the key is « PluggedIn » (RMG-Core Settings.cpp; « PluginEnabled » never matched). A profile that names a
  # user profile (EmuDeck: UseProfile = "steamdeck", its port 0 left at « None ») is the player's own setup.
  ('rmg','n64'):(('.config/RMG/mupen64plus.cfg','.var/app/com.github.Rosalie241.RMG/config/RMG/mupen64plus.cfg'),
                 r'(?ms)^\[Rosalie\'s Mupen GUI - Input Plugin Profile 0\](?:(?=[^\[]*?^\s*UseProfile\s*=\s*"[^"\s])'
                 r'|(?=[^\[]*?^\s*PluggedIn\s*=\s*True)(?![^\[]*?^\s*DeviceName\s*=\s*"(?:Keyboard|None)"))',
                 'RMG n’associe aucune manette au port 1'),
  # test machine, 01/12/2026 (portable puNES 0.111): « P1J GUID=NULL », player 1 on the keyboard only, until « Configurer les
  # manettes » names the pad (alpha.441). Flatpak puNES keeps its files in its own folder.
  ('punes','nes'):(('.config/puNES/input.cfg','.var/app/io.github.punesemu.puNES/config/puNES/input.cfg'),
                   r'(?m)^P1J GUID=(?!NULL\s*$)\S','puNES n’associe aucune manette au joueur 1'),
  ('gopher64','n64'):(('.var/app/io.github.gopher64.gopher64/config/gopher64/config.json','.config/gopher64/config.json'),
                      r'"controller_assignment"\s*:\s*\[\s*"','gopher64 n’associe aucune manette au joueur 1'),
  # Ryubing's default input_config gives Player1 to WindowKeyboard (test machine, 18/11/2026:
  # Balatro stayed on its title screen); a pad entry ends with backend…player_index.
  ('ryujinx','switch'):(('.var/app/io.github.ryubing.Ryujinx/config/Ryujinx/Config.json',
                         '.var/app/org.ryujinx.Ryujinx/config/Ryujinx/Config.json','.config/Ryujinx/Config.json'),
                        r'"backend"\s*:\s*"Gamepad[^"]*"\s*,(?:\s*"[a-z_]+"\s*:\s*"[^"]*"\s*,){0,4}\s*"player_index"\s*:\s*"Player1"',
                        'Ryubing est réglé sur le clavier pour le joueur 1'),
}


def controller_writer_available(adapter: str, system: str) -> bool:
    """Whether « Configurer les manettes » has a verified writer for this emulator and console (controllers.prepare)."""
    return (adapter in ('retroarch','rpcs3','pcsx2','duckstation','ppsspp','gopher64') or
           (adapter=='cemu' and system=='wiiu') or
           (adapter=='eden' and system=='switch') or
           (adapter=='dolphin-emu' and system in ('gc','wii')) or
           (adapter=='stella' and system=='atari2600') or
           (adapter=='xemu' and system=='xbox') or
           (adapter=='ryujinx' and system=='switch') or
           (adapter=='mesen' and system in ('nes','snes','sms','pcengine')) or
           (adapter=='melonDS' and system=='nds') or
           (adapter=='azahar' and system=='3ds') or
           # test console, 02/12/2026: the writers of alpha.441/442 were left out, so the game page hid them.
           (adapter=='punes' and system=='nes') or
           (adapter=='rmg' and system=='n64'))


def controller_unbound(adapter: str, system: str, home: Path, prepared: bool):
    """(detail, config files, pattern) when the emulator's own config binds no controller for
    player 1 and ROMDeck prepared no profile for this game; None otherwise or when unknown."""
    entry=CONTROLLER_BINDINGS.get((adapter,system))
    if entry is None or prepared: return None
    relatives,pattern,detail=entry
    paths=[Path(home)/relative for relative in relatives]
    for path in paths:
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size>4*1024*1024: continue
            if re.search(pattern,path.read_text(encoding='utf-8',errors='replace')): return None
            return detail,[str(item) for item in paths],pattern
        except OSError:
            continue
    # test console, 27/11/2026 (GoldenEye 007): a Gopher64 never opened by hand has no config file, its stock setup, which binds
    # no controller either; « Prêt à jouer » was shown and Start, A and the stick were ignored. Its writer creates the file
    # (controllers.py). The others, never started, stay unknown: their first-run check speaks for them.
    if adapter=='gopher64' and not any(path.exists() or path.is_symlink() for path in paths):
        return detail,[str(item) for item in paths],pattern
    return None


def _first_run_pending(adapter: str, home: Path, isolated_profile: bool) -> str:
    """An emulator that has never been set up opens its first-run wizard instead of
    the game (test machine, 16/11/2026: DuckStation Setup Wizard, Cemu "Getting started")."""
    if adapter=='duckstation' and not isolated_profile:
        candidates=(home/'.local/share/duckstation/settings.ini',
                    home/'.var/app/org.duckstation.DuckStation/config/duckstation/settings.ini',
                    home/'.var/app/org.duckstation.DuckStation/data/duckstation/settings.ini')
        for path in candidates:
            try:
                if path.is_file() and not path.is_symlink():
                    text=path.read_text(encoding='utf-8',errors='replace')[:262144]
                    if re.search(r'^\s*SetupWizardIncomplete\s*=\s*false\s*$',text,re.I|re.M): return ''
            except OSError: continue
        return 'DuckStation n’a jamais été configuré : son assistant de premier démarrage s’ouvrira à la place du jeu'
    if adapter=='cemu':
        for path in (home/'.var/app/info.cemu.Cemu/config/Cemu/settings.xml',home/'.config/Cemu/settings.xml',
                     home/'.local/share/Cemu/settings.xml'):
            if path.is_file() and not path.is_symlink(): return ''
        return 'Cemu n’a jamais été configuré : son assistant « Getting started » s’ouvrira à la place du jeu'
    if adapter=='pcsx2':
        # test machine, 01/12/2026: « Configurer les manettes » now writes PCSX2's first settings (no wizard, ROMDeck's BIOS).
        for path in (home/'.config/PCSX2/inis/PCSX2.ini',home/'.var/app/net.pcsx2.PCSX2/config/PCSX2/inis/PCSX2.ini'):
            if path.is_file() and not path.is_symlink(): return ''
        return ('PCSX2 n’a jamais été configuré : son assistant s’ouvrirait à la place du jeu. '
                '« Configurer les manettes » le prépare (assistant évité, BIOS du dossier de ROMDeck)')
    return ''


# Kickstart file names (the RetroArch PUAE convention GameSourceHub follows) per
# Amiberry model; the CD32 also needs its extended ROM.
AMIBERRY_KICKSTARTS = {'A500':(('kick34005.A500',),()),'A600':(('kick40063.A600','kick37350.A600'),()),
                       'A1200':(('kick40068.A1200',),()),'CD32':(('kick40060.CD32',),('kick40060.CD32.ext',))}


def amiberry_kickstarts(bios_roots) -> tuple[Path | None, dict]:
    """First BIOS root holding Kickstarts, and the files found there per Amiberry model."""
    for value in list(bios_roots or ())[:32]:
        if not isinstance(value,str) or not value or any(char in value for char in ('\n','\r','\x00',',',';')):
            continue
        try: root=Path(value).expanduser().resolve(strict=True)
        except (OSError,RuntimeError): continue
        found={}
        for model,(mains,extensions) in AMIBERRY_KICKSTARTS.items():
            def pick(names):
                for name in names:
                    candidate=root/name
                    try:
                        if candidate.is_file() and not candidate.is_symlink() and 0<candidate.stat().st_size<=2*1024*1024:
                            return candidate
                    except OSError:
                        continue
                return None
            main=pick(mains);extension=pick(extensions) if extensions else None
            if main is not None and (not extensions or extension is not None):
                found[model]=[str(main)]+([str(extension)] if extension is not None else [])
        if found: return root,found
    return None,{}


# GameSourceHub has a single `amiga` platform; its AGA releases carry `flags: ["aga"]` and
# « (AGA) » in their file name (Alien Breed 3D (Europe) (AGA), 18/11/2026). Such a game
# needs the A1200 chipset, whatever console folder it was installed in.
AMIBERRY_NAME_MODELS = (('(aga)','A1200'),('(a1200)','A1200'),('(a600)','A600'))


def amiberry_game_model(args, rom) -> list:
    """Raise an Amiga 500 profile to the model the game's name asks for."""
    values=[str(value) for value in args or ()]
    if '--model' not in values or values.index('--model')+1>=len(values): return values
    index=values.index('--model')+1
    if values[index]!='A500': return values
    name=Path(str(rom or '')).name.lower()
    model=next((model for needle,model in AMIBERRY_NAME_MODELS if needle in name),None)
    if model: values[index]=model
    return values


def rpcs3_without_flatpak_warning(args) -> list:
    """RPCS3 asks « unofficial Flatpak build, use it anyway? » at every start when FLATPAK_ID
    is set (gui_application.cpp), with « No » (quit) as the default button: a controller
    cannot get past it (test machine console pass, 18/11/2026). Run it through `env -u FLATPAK_ID`
    inside its own sandbox; arguments stay separate, no shell."""
    values=[str(value) for value in args or ()]
    if 'run' not in values or 'net.rpcs3.RPCS3' not in values or any(v.startswith('--command=') for v in values):
        return values
    index=values.index('net.rpcs3.RPCS3')
    if values.index('run')>index: return values
    return [*values[:index],'--command=env','net.rpcs3.RPCS3','-u','FLATPAK_ID','rpcs3',*values[index+1:]]


def amiberry_playlist_arguments(args, rom) -> list:
    """A floppy set's `.m3u`: disk 1 in DF0 and every disk in Amiberry's swapper."""
    from .discs import read_playlist
    rom=str(rom or '');values=[str(value) for value in args or ()]
    if Path(rom).suffix.lower()!='.m3u' or rom not in values: return values
    folder=Path(rom).parent
    disks=[folder/name for name in read_playlist(Path(rom))]
    if not disks or any(not disk.is_file() or disk.is_symlink() or ',' in str(disk) for disk in disks): return values
    index=values.index(rom)
    return [*values[:index],'-0',str(disks[0]),'-diskswapper='+','.join(str(disk) for disk in disks),*values[index+1:]]


def _ipf_content(rom_path) -> bool:
    """An IPF disk, or a floppy playlist that lists one."""
    from .discs import read_playlist
    path=Path(str(rom_path or ''))
    if path.suffix.lower()=='.ipf': return True
    return path.suffix.lower()=='.m3u' and any(name.lower().endswith('.ipf') for name in read_playlist(path))


def _capsimg_present(bios_roots) -> bool:
    for value in list(bios_roots or ())[:16]:
        try: root=Path(str(value)).expanduser()
        except (TypeError,ValueError): continue
        if any((root/name).is_file() for name in ('capsimg.so','capsimg_libretro.so')): return True
    return False


def amiberry_kickstart_arguments(bios_roots, args) -> tuple[list, Path | None]:
    """`-r` (and `-K` for the CD32) when the player's Kickstart is present; else AROS."""
    values=[str(value) for value in args or ()]
    model=values[values.index('--model')+1] if '--model' in values and values.index('--model')+1<len(values) else ''
    root,found=amiberry_kickstarts(bios_roots)
    files=found.get(model) or []
    if not files: return [],None
    return ['-r',files[0],*(['-K',files[1]] if len(files)>1 else [])],root


def user_tos_image(bios_roots) -> Path | None:
    """The player's own ``tos.img`` in a BIOS root (Hatari otherwise always boots its EmuTOS)."""
    for value in list(bios_roots or ())[:32]:
        if not isinstance(value,str) or not value or any(char in value for char in ('\n','\r','\x00',',')):
            continue
        try: root=Path(value).expanduser().resolve(strict=True)
        except (OSError,RuntimeError): continue
        for name in ('tos.img','TOS.IMG'):
            candidate=root/name
            try:
                if (candidate.is_file() and not candidate.is_symlink()
                        and 128*1024<=candidate.stat().st_size<=1024*1024):
                    return candidate.resolve()
            except OSError:
                continue
    return None


# Firmware Mesen loads from its own Firmware folder (FDS disk BIOS).
MESEN_FIRMWARE = ('disksys.rom',)


# Audit F-10: one rendering per console, applied to RetroArch launches only through a
# ROMDeck-owned file added with --appendconfig (and a stock CRT preset with --set-shader).
# The player's retroarch.cfg, core overrides and shader presets are never written.
RENDER_PROFILES={
    'sharp':('# ROMDeck: sharp pixels\n','video_smooth = "false"\n','video_shader_enable = "false"\n'),
    'smooth':('# ROMDeck: smoothed image\n','video_smooth = "true"\n','video_shader_enable = "false"\n'),
    'crt':('# ROMDeck: CRT look (stock RetroArch preset)\n','video_smooth = "false"\n','video_shader_enable = "true"\n'),
}
CRT_PRESET='crt/crt-easymode'
FLATPAK_RETROARCH_FILES=(Path('/var/lib/flatpak/app/org.libretro.RetroArch/current/active/files'),)


def _retroarch_cfg_values(path: Path, keys) -> dict:
    values={}
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>4*1024*1024: return values
        for line in path.read_text(encoding='utf-8',errors='replace').splitlines():
            key,sep,value=line.partition('=')
            if sep and key.strip() in keys: values[key.strip()]=value.strip().strip('"')
    except OSError:
        pass
    return values


def crt_preset(home: Path) -> str:
    """The stock crt-easymode preset in the shader language of the player's video driver
    (gl → GLSL, vulkan/glcore → slang), as RetroArch will see the path; '' when absent."""
    home=Path(home)
    for flatpak,folder in ((True,home/'.var/app/org.libretro.RetroArch/config/retroarch'),(False,home/'.config/retroarch')):
        values=_retroarch_cfg_values(folder/'retroarch.cfg',('video_driver','video_shader_dir'))
        if not values and not (folder/'retroarch.cfg').is_file(): continue
        language='glsl' if values.get('video_driver','gl') in ('gl','gl1') else 'slang'
        base=values.get('video_shader_dir','').replace('~',str(home),1) or ('/app/share/libretro/shaders' if flatpak else '/usr/share/libretro/shaders')
        preset=f'{base.rstrip("/")}/shaders_{language}/{CRT_PRESET}.{language}p'
        host=[Path(preset)]
        if flatpak and preset.startswith('/app/'):
            host=[files/preset[len('/app/'):] for files in (*FLATPAK_RETROARCH_FILES,home/'.local/share/flatpak/app/org.libretro.RetroArch/current/active/files')]
        if any(candidate.is_file() for candidate in host): return preset
    return ''


def retroarch_render_layer(base: Path, home: Path, profiles) -> dict:
    """{system: extra RetroArch arguments} for the consoles given a rendering."""
    layer={}
    if not isinstance(profiles,dict): return layer
    preset=None
    for system,profile in list(profiles.items())[:256]:
        if profile not in RENDER_PROFILES or not isinstance(system,str): continue
        target=Path(base)/f'retroarch-render-{profile}.cfg'
        if target.is_symlink(): continue
        payload=''.join(RENDER_PROFILES[profile])
        try:
            if not target.is_file() or target.read_text(encoding='utf-8')!=payload:
                staging=target.with_name(f'.{target.name}.tmp');staging.write_text(payload,encoding='utf-8')
                os.chmod(staging,0o600);os.replace(staging,target)
        except OSError:
            continue
        args=['--appendconfig',str(target)]
        if profile=='crt':
            if preset is None: preset=crt_preset(home)
            if not preset: continue
            args+=['--set-shader',preset]
        layer[system]=args
    return layer


def _render_arguments(db: Database, system: str) -> list:
    """The rendering published for this console, as the Steam launcher reads it."""
    try: layers=json.loads((db.path.parent/'launch-layers.json').read_text(encoding='utf-8'))
    except (OSError,ValueError): return []
    render=((layers.get('retroarch') or {}).get('render') or {}).get(system) if isinstance(layers,dict) else None
    return render if isinstance(render,list) and len(render)<=4 and all(isinstance(v,str) and len(v)<=500 for v in render) else []


def merge_render_arguments(system_args: list, render_args: list) -> list:
    """RetroArch keeps a single --appendconfig value: join both files with '|'."""
    args=list(system_args)
    render=list(render_args or [])
    if '--appendconfig' in render and '--appendconfig' in args:
        extra=render[render.index('--appendconfig')+1]
        index=args.index('--appendconfig')+1
        args[index]=f'{args[index]}|{extra}'
        del render[render.index('--appendconfig'):render.index('--appendconfig')+2]
    return [*args,*render]


def write_launch_layers(db: Database, bios_roots, home: Path | None = None, retroarch_saves: str = '',
                        render_profiles=None) -> dict:
    """Publish the per-adapter BIOS layers for the Steam launcher script.

    A Steam shortcut runs the standalone launcher, not this backend: without
    this file, RetroArch and Flycast lost the BIOS root that a direct ROMDeck
    launch passes (test machine emulator pass, 16/11/2026: NAOMI could not load its BIOS).
    """
    layers={}
    # a BIOS named otherwise but recognised by its bytes gets its expected name before any launch.
    try: link_recognised(list(bios_roots or ()))
    except OSError: pass
    try:
        args,root=_retroarch_system_arguments(db,bios_roots,retroarch_saves)
        if args:
            # 30/12/2026: the session file without a BIOS folder too (no root: nothing granted beyond ROMDeck's folder).
            layers['retroarch']={'args':args,**({'root':str(root)} if root is not None else {})}
            saves=retroarch_save_dirs(retroarch_saves)
            if saves is not None and saves[0].is_dir(): layers['retroarch']['saves']=str(saves[0].parent)
    except RuntimeError:
        pass
    root=_flycast_bios_root(bios_roots)
    if root is not None: layers['flycast']={'root':str(root)}
    tos=user_tos_image(bios_roots)
    if tos is not None: layers['hatari']={'tos':str(tos),'root':str(tos.parent)}
    root,kickstarts=amiberry_kickstarts(bios_roots)
    if root is not None: layers['amiberry']={'root':str(root),'kickstarts':kickstarts}
    root=_mame_bios_root(bios_roots)
    if root is not None:
        layers['mame']={'root':str(root)}
        devices=mame_device_sets(root,db.path.parent)
        if devices is not None: layers['mame']['devices']=str(devices)
    config=xemu_launch_config(bios_roots,Path(home or Path.home()))
    if config is not None: layers['xemu']={'root':str(config.parent),'args':['-config_path',str(config)]}
    mesen_firmware=Path(home or Path.home())/'.config/MesenCE/Firmware'
    if mesen_firmware.is_dir() and not mesen_firmware.is_symlink():
        layers['mesen']={'root':str(mesen_firmware),'names':list(MESEN_FIRMWARE),
                         'sources':[str(Path(value).expanduser()) for value in list(bios_roots or ())[:16]
                                    if isinstance(value,str) and value]}
    render=retroarch_render_layer(db.path.parent,Path(home or Path.home()),render_profiles)
    # Only with ROMDeck's system layer, which makes the image uniform in the first place (no BIOS root: nothing added).
    if RETROARCH_UNIFORM_IMAGE and RETROARCH_TV_4X3 and 'retroarch' in layers and layers['retroarch'].get('args'):
        target=db.path.parent/'retroarch-aspect-4x3.cfg'
        if not target.is_symlink():
            payload='# ROMDeck: 4:3, as on the television of the time\naspect_ratio_index = "0"\n'
            if not target.is_file() or target.read_text(encoding='utf-8')!=payload:
                staging=target.with_name(f'.{target.name}.tmp');staging.write_text(payload,encoding='utf-8')
                os.chmod(staging,0o600);os.replace(staging,target)
            for system in sorted(TV_4X3_SYSTEMS):
                args=list(render.get(system) or [])
                if '--appendconfig' in args: args[args.index('--appendconfig')+1]+=f'|{target}'
                else: args=['--appendconfig',str(target),*args]
                render[system]=args
    if render: layers.setdefault('retroarch',{})['render']=render
    target=db.path.parent/'launch-layers.json'
    if target.is_symlink(): raise RuntimeError('La couche de lancement est un lien symbolique')
    staging=target.with_name('.launch-layers.json.tmp')
    staging.write_text(json.dumps(layers,sort_keys=True),encoding='utf-8')
    os.chmod(staging,0o600);os.replace(staging,target)
    return layers


def _mame_bios_root(bios_roots) -> Path | None:
    """First BIOS folder MAME can take in -rompath (a ';' would split the path)."""
    for value in list(bios_roots or ())[:32]:
        if not isinstance(value,str) or not value or any(char in value for char in ('\n','\r','\x00',';')):
            continue
        try: base=Path(value).expanduser().resolve(strict=True)
        except (OSError,RuntimeError): continue
        if base.is_dir() and not any(char in str(base) for char in ('\n','\r','\x00',';')):
            return base
    return None


# MAME looks for a device's ROMs in a folder named after the device (oric_microdisc), not
# after its ROM_START block (microdisc), where GameSourceHub 0.1.358 places them: test machine,
# 21/11/2026, « microdis.rom NOT FOUND (tried in oric_microdisc orica oric1) »
#. ROMDeck copies the verified file under MAME's name in its own data,
# the BIOS folder is not touched; once the provider uses MAME's name, nothing is copied.
MAME_DEVICE_SET_ALIASES = {
  'microdisc': ('oric_microdisc', 'microdis.rom', 8192, '0d2ef6e67322f48f4b7e08d8bbe68827e2074561'),
  'jasmin': ('oric_jasmin', 'jasmin.rom', 2048, '70e59b8abd67092f050462abc6cb5271e4c15f01'),
}


def mame_device_sets(bios_root: Path | None, base: Path) -> Path | None:
    """ROMDeck's folder of MAME device sets renamed for MAME, or None when nothing is needed."""
    if bios_root is None: return None
    target=Path(base)/'derived'/'mame-device-sets'
    if ';' in str(target): return None
    ready=False
    for folder,(device,name,size,sha1) in MAME_DEVICE_SET_ALIASES.items():
        source=Path(bios_root)/folder/name
        try:
            if (Path(bios_root)/device).exists() or source.is_symlink() or not source.is_file() or source.stat().st_size!=size:
                continue
            data=source.read_bytes()
        except OSError:
            continue
        if hashlib.sha1(data).hexdigest()!=sha1: continue
        out_dir=target/device
        try:
            out_dir.mkdir(parents=True,exist_ok=True)
            if target.is_symlink() or out_dir.is_symlink(): return None
            out=out_dir/name
            if out.is_symlink(): return None
            if not out.is_file() or out.read_bytes()!=data:
                staging=out.with_name('.'+name+'.tmp')
                staging.write_bytes(data);os.replace(staging,out)
        except OSError:
            continue
        ready=True
    return target if ready else None


def mame_rompath_with_bios(args: list[str], root: Path | None) -> list[str]:
    """Append the BIOS folder to MAME's -rompath, so a machine set placed there loads."""
    if root is None or '-rompath' not in args: return list(args)
    result=list(args);index=result.index('-rompath')+1
    if index<len(result) and ';' not in result[index]:
        result[index]=result[index]+';'+str(root)
    return result


def _flycast_system_arguments(bios_roots, rom_path: Path) -> tuple[list[str],Path | None]:
    """Expose managed BIOS/content roots to Flycast for this launch only.

    Flycast's standalone frontend does not search an EmuDeck-style ``bios/dc``
    directory by default.  Its documented transient ``-config`` layer avoids
    copying BIOS archives into Flycast's private data directory or changing
    the player's persistent ``emu.cfg``.
    """
    root=None
    for value in list(bios_roots or ())[:32]:
        if (not isinstance(value,str) or not value
                or any(char in value for char in ('\n','\r','\x00',',',';'))):
            continue
        try: base=Path(value).expanduser().resolve(strict=True)
        except (OSError,RuntimeError): continue
        if not base.is_dir(): continue
        candidates=(base/'dc',base)
        for candidate in candidates:
            try: resolved=candidate.resolve(strict=True)
            except (OSError,RuntimeError): continue
            if (resolved.is_dir()
                    and not any(char in str(resolved) for char in ('\n','\r','\x00',',',';'))):
                root=resolved;break
        if root is not None: break
    if root is None: return [],None
    content=Path(rom_path).parent.resolve()
    if any(char in str(content) for char in ('\n','\r','\x00',',',';')):
        raise RuntimeError('Le chemin du jeu ne peut pas être transmis sûrement à Flycast')
    transient=(f'config:Dreamcast.BiosPath={root},'
               f'config:Dreamcast.ContentPath={content}')
    return ['-config',transient],root


def auto_configure(db: Database, system: str, home: Path | None = None):
    """Select the first installed safe profile without replacing user choice."""
    if system not in SYSTEMS: raise ValueError('Unknown system')
    upgrade_generated_profiles(db,home)
    existing=db.query('SELECT executable,args_json FROM emulator_choices WHERE system=?',(system,))
    if existing:
        executable=Path(existing[0]['executable'])
        if executable.is_file() and os.access(executable,os.X_OK):
            try: args=json.loads(existing[0]['args_json'])
            except (TypeError,ValueError): args=[]
            return {'status':'already_configured','system':system,
                    'adapter':_adapter_id(str(executable),args),'executable':str(executable)}
    installed={row['id']:row for row in installed_emulators(home)}
    for adapter in SYSTEMS[system].emulator_candidates:
        candidate=installed.get(adapter)
        args=AUTO_ARGS.get(adapter)
        full=profile_arguments(adapter,system,candidate,home) if candidate and args else []
        if full:
            saved=configure(db,system,candidate['path'],full)
            return {'status':'configured','adapter':adapter,'backend':candidate.get('backend','native'),**saved}
    retroarch=installed.get('retroarch')
    if retroarch and 'retroarch' in SYSTEMS[system].emulator_candidates:
        core=preferred_retroarch_core(system,retroarch_cores(home,system))
        if core is not None:
            saved=configure(db,system,retroarch['path'],[
              *retroarch.get('launch_prefix',[]),'-L',core['path'],'--fullscreen','{rom}'
            ])
            return {'status':'configured','adapter':'retroarch','core':core['id'],
                    'backend':retroarch.get('backend','native'),**saved}
    detected=[name for name in SYSTEMS[system].emulator_candidates if name in installed]
    reason=('Émulateur détecté, mais profil ou core à confirmer manuellement'
            if detected else 'Aucun émulateur compatible installé détecté')
    return {'status':'needs_manual','system':system,'candidates':detected,'reason':reason}


def configure(db: Database, system: str, executable: str, args: list[str]):
    if system not in SYSTEMS: raise ValueError('Unknown system')
    if not isinstance(args,list) or len(args)>20 or any(not isinstance(x,str) or len(x)>200 for x in args):
        raise ValueError('Invalid arguments')
    candidate=Path(executable).expanduser()
    binary=shutil.which(executable) if not candidate.is_absolute() else str(candidate)
    if not binary or not os.path.isfile(binary) or not os.access(binary,os.X_OK):
        raise ValueError('Executable not found')
    path=Path(binary)
    saved=(path.absolute() if path.name.lower()=='apprun' and path.parent.name.lower().endswith('.appdir')
           else path.resolve())
    db.execute('''INSERT INTO emulator_choices(system,executable,args_json) VALUES(?,?,?)
      ON CONFLICT(system) DO UPDATE SET executable=excluded.executable,args_json=excluded.args_json''',
      (system,str(saved),json.dumps(args)))
    return {'system':system,'executable':str(saved),'args':args}


def emulator_choice(db: Database, system: str, rom_id: str = ''):
    """Resolve a per-game profile first, then the non-destructive system default."""
    if system not in SYSTEMS: raise ValueError('Unknown system')
    if rom_id:
        rows=db.query('''SELECT adapter,executable,args_json,'game' AS scope
          FROM game_emulator_choices WHERE rom_id=?''',(rom_id,))
        if rows: return rows[0]
    rows=db.query('''SELECT '' AS adapter,executable,args_json,'system' AS scope
      FROM emulator_choices WHERE system=?''',(system,))
    if not rows: return None
    row=rows[0]
    try: args=json.loads(row['args_json'])
    except (TypeError,ValueError): args=[]
    row['adapter']=_adapter_id(row['executable'],args)
    return row


def game_emulator_options(db: Database, rom_id: str, home: Path | None = None):
    rows=db.query('SELECT id,system,path FROM roms WHERE id=?',(rom_id,))
    if not rows: raise ValueError('ROM inconnue')
    system=rows[0]['system']
    if system not in SYSTEMS: raise ValueError('Système de ROM inconnu')
    current=emulator_choice(db,system,rom_id)
    options=[]
    for detected in installed_emulators(home):
        adapter=detected['id']
        if system not in detected.get('systems',[]) or adapter not in AUTO_ARGS: continue
        if not adapter_reads(adapter,rows[0]['path']): continue
        for index,item in enumerate(_emulator_copies(detected)):
            args=profile_arguments(adapter,system,item,home)
            if not args: continue
            selected=bool(current and current.get('scope')=='game'
                          and current.get('adapter')==adapter
                          and current.get('executable')==item['path']
                          and current.get('args_json')==json.dumps(args))
            backend=item.get('backend','native')
            # test machine, 01/12/2026: ROMDeck's own portable builds (~/Applications/<Name>.AppDir with its marker) read
            # « emudeck-appdir » on the game page; the backend value stays (saved choices use it), the page is told.
            exe=Path(str(item.get('path') or ''))
            portable=exe.name=='AppRun' and (exe.parent/'.romdeck-source.sha256').is_file()
            options.append({'adapter':adapter,'backend':backend,'choice':adapter if index==0 else f'{adapter}@{backend}',
                            'selected':selected,'autoProfile':True,'romdeckPortable':portable})
    cores=retroarch_cores(home,system)
    selected_core=_selected_retroarch_core(current)
    public_cores=[{key:value for key,value in item.items() if key not in ('path','rootPriority')}
                  | {'selected':item['id']==selected_core} for item in cores]
    return {'romId':rom_id,'system':system,
            'scope':current.get('scope') if current else 'none',
            'selectedAdapter':current.get('adapter') if current else '',
            'selectedCore':selected_core,'retroarchInstalled':any(
              item['id']=='retroarch' and system in item.get('systems',[])
              for item in installed_emulators(home)),
            'coreOptions':public_cores,
            'options':options}


def system_retroarch_options(db: Database, system: str, home: Path | None = None):
    """Expose only verified core identities for controller-first system setup."""
    if system not in SYSTEMS or 'retroarch' not in SYSTEMS[system].emulator_candidates:
        raise ValueError('RetroArch non compatible avec ce système')
    detected=next((item for item in installed_emulators(home)
                   if item['id']=='retroarch' and system in item.get('systems',[])),None)
    current=emulator_choice(db,system)
    selected=_selected_retroarch_core(current)
    cores=[{key:value for key,value in item.items() if key not in ('path','rootPriority')}
           | {'selected':item['id']==selected} for item in retroarch_cores(home,system)]
    return {'system':system,'retroarchInstalled':bool(detected),'selectedCore':selected,
            'coreOptions':cores}


def choose_system_retroarch_core(db: Database, system: str, core_id: str,
                                 home: Path | None = None):
    if system not in SYSTEMS or 'retroarch' not in SYSTEMS[system].emulator_candidates:
        raise ValueError('RetroArch non compatible avec ce système')
    detected=next((item for item in installed_emulators(home)
                   if item['id']=='retroarch' and system in item.get('systems',[])),None)
    if not detected: raise ValueError('RetroArch compatible non installé')
    core=next((item for item in retroarch_cores(home,system) if item['id']==str(core_id or '')),None)
    if not core: raise ValueError('Core RetroArch compatible non installé')
    args=[*detected.get('launch_prefix',[]),'-L',core['path'],'--fullscreen','{rom}']
    current=emulator_choice(db,system)
    changed=not current or current.get('adapter')!='retroarch' or (
      current.get('executable')!=detected['path'] or current.get('args_json')!=json.dumps(args))
    prepared=db.query('''SELECT cp.rom_id FROM controller_profiles cp
      JOIN roms r ON r.id=cp.rom_id WHERE r.system=? LIMIT 1''',(system,))
    if prepared and changed:
        raise RuntimeError('Restaurer d’abord les configurations manettes de ce système avant de changer de core')
    configure(db,system,detected['path'],args)
    return system_retroarch_options(db,system,home)


def choose_game_retroarch_core(db: Database, rom_id: str, core_id: str,
                               home: Path | None = None):
    rows=db.query('SELECT id,system FROM roms WHERE id=?',(rom_id,))
    if not rows: raise ValueError('ROM inconnue')
    system=rows[0]['system']
    if system not in SYSTEMS or 'retroarch' not in SYSTEMS[system].emulator_candidates:
        raise ValueError('RetroArch non compatible avec ce système')
    detected=next((item for item in installed_emulators(home)
                   if item['id']=='retroarch' and system in item.get('systems',[])),None)
    if not detected: raise ValueError('RetroArch compatible non installé')
    core=next((item for item in retroarch_cores(home,system) if item['id']==str(core_id or '')),None)
    if not core: raise ValueError('Core RetroArch compatible non installé')
    args=[*detected.get('launch_prefix',[]),'-L',core['path'],'--fullscreen','{rom}']
    proposed={'adapter':'retroarch','executable':detected['path'],'args_json':json.dumps(args)}
    current=emulator_choice(db,system,rom_id)
    prepared=db.query('SELECT adapter FROM controller_profiles WHERE rom_id=?',(rom_id,))
    changed=bool(current) != bool(proposed) or bool(current and (
      current.get('executable')!=proposed['executable'] or current.get('args_json')!=proposed['args_json']))
    if prepared and changed:
        raise RuntimeError('Restaurer d’abord la configuration manettes avant de changer de core')
    db.execute('''INSERT INTO game_emulator_choices(rom_id,adapter,executable,args_json,updated_at)
      VALUES(?,?,?,?,?) ON CONFLICT(rom_id) DO UPDATE SET adapter=excluded.adapter,
      executable=excluded.executable,args_json=excluded.args_json,updated_at=excluded.updated_at''',
      (rom_id,'retroarch',proposed['executable'],proposed['args_json'],time.time()))
    return game_emulator_options(db,rom_id,home)


def choose_game_emulator(db: Database, rom_id: str, adapter: str,
                         home: Path | None = None):
    rows=db.query('SELECT id,system,path FROM roms WHERE id=?',(rom_id,))
    if not rows: raise ValueError('ROM inconnue')
    system=rows[0]['system']
    if system not in SYSTEMS: raise ValueError('Système de ROM inconnu')
    adapter,backend=_split_choice(adapter)
    current=emulator_choice(db,system,rom_id)
    if adapter:
        if adapter not in SYSTEMS[system].emulator_candidates or adapter not in AUTO_ARGS:
            raise ValueError('Émulateur non compatible ou profil automatique non certifié')
        if not adapter_reads(adapter,rows[0]['path']):
            raise ValueError('Cet émulateur ne lit pas ce format de fichier')
        first=next((item for item in installed_emulators(home)
                    if item['id']==adapter and system in item.get('systems',[])),None)
        detected=next((item for item in (_emulator_copies(first) if first else [])
                       if not backend or item.get('backend')==backend),None)
        if not detected: raise ValueError('Émulateur compatible non installé')
        args=profile_arguments(adapter,system,detected,home)
        if not args: raise ValueError('Émulateur compatible non installé')
        proposed={'adapter':adapter,'executable':detected['path'],'args_json':json.dumps(args)}
    else:
        proposed=emulator_choice(db,system,'')
    prepared=db.query('SELECT adapter FROM controller_profiles WHERE rom_id=?',(rom_id,))
    changed=bool(current) != bool(proposed) or bool(current and proposed and (
      current.get('executable')!=proposed.get('executable')
      or current.get('args_json')!=proposed.get('args_json')))
    if prepared and changed:
        raise RuntimeError('Restaurer d’abord la configuration manettes avant de changer d’émulateur')
    if adapter:
        db.execute('''INSERT INTO game_emulator_choices(rom_id,adapter,executable,args_json,updated_at)
          VALUES(?,?,?,?,?) ON CONFLICT(rom_id) DO UPDATE SET adapter=excluded.adapter,
          executable=excluded.executable,args_json=excluded.args_json,updated_at=excluded.updated_at''',
          (rom_id,adapter,proposed['executable'],proposed['args_json'],time.time()))
    else:
        db.execute('DELETE FROM game_emulator_choices WHERE rom_id=?',(rom_id,))
    return game_emulator_options(db,rom_id,home)


def upgrade_generated_profiles(db: Database, home: Path | None = None):
    """Upgrade exact ROMDeck-generated profiles without replacing custom choices."""
    legacy=json.dumps(['{rom}','--fullscreen'])
    hardened=json.dumps(['{rom}','--fullscreen','--donotsavesettings'])
    gamescope_visible=json.dumps(list(AUTO_ARGS['mesen']))
    changed=0
    legacy_dolphin=json.dumps(['-b','-e','{rom}'])
    invalid_main_dolphin=json.dumps([
      '-b','--config=Main.Analytics.PermissionAsked=True',
      '--config=Main.Analytics.Enabled=False','-e','{rom}'])
    hardened_dolphin=json.dumps(list(AUTO_ARGS['dolphin-emu']))
    dolphin_app=FLATPAK_APPS['dolphin-emu'][0]
    legacy_dolphin_flatpak=json.dumps(['run',dolphin_app,'-b','-e','{rom}'])
    invalid_main_dolphin_flatpak=json.dumps([
      'run',dolphin_app,'-b','--config=Main.Analytics.PermissionAsked=True',
      '--config=Main.Analytics.Enabled=False','-e','{rom}'])
    hardened_dolphin_flatpak=json.dumps(['run',dolphin_app,*AUTO_ARGS['dolphin-emu']])
    hardened_duckstation=(json.dumps(['-batch','{rom}']),json.dumps(list(AUTO_ARGS['duckstation'])))
    player_home=Path(home or Path.home())
    current_ryubing=FLATPAK_APPS['ryujinx'][0]
    legacy_ryujinx=FLATPAK_APPS['ryujinx'][1]
    gopher64_app=FLATPAK_APPS['gopher64'][0]
    melonds_app=FLATPAK_APPS['melonDS'][0]
    melonds_generated={json.dumps(['run',melonds_app,'{rom}']):json.dumps(['run',melonds_app,'-f','{rom}'])}
    for row in db.query('SELECT system,executable,args_json FROM emulator_choices'):
        if (row['system']=='xbox360' and row['args_json']==json.dumps(['--fullscreen=true','--portable=false','{rom}'])
                and Path(str(row['executable'])).parent.name.lower().endswith('.appdir')):
            log=player_home/'.local/share/Xenia/xenia.log'
            db.execute('''UPDATE emulator_choices SET args_json=?
                          WHERE system=? AND executable=? AND args_json=?''',
                       (json.dumps(['--fullscreen=true','--portable=false',f'--log_file={log}','{rom}']),
                        row['system'],row['executable'],row['args_json']))
            changed+=1
        if row['system']=='nds' and row['args_json'] in melonds_generated:
            db.execute('''UPDATE emulator_choices SET args_json=?
                          WHERE system=? AND executable=? AND args_json=?''',
                       (melonds_generated[row['args_json']],row['system'],row['executable'],row['args_json']))
            changed+=1
        if (row['system']=='nds' and row['args_json']==json.dumps(['{rom}'])
                and Path(str(row['executable'])).name.lower() in ('melonds',)):
            db.execute('''UPDATE emulator_choices SET args_json=?
                          WHERE system=? AND executable=? AND args_json=?''',
                       (json.dumps(['-f','{rom}']),row['system'],row['executable'],row['args_json']))
            changed+=1
        if (row['system']=='n64'
                and row['args_json']==json.dumps(['run',gopher64_app,'{rom}'])):
            db.execute('''UPDATE emulator_choices SET args_json=?
                          WHERE system=? AND executable=? AND args_json=?''',
                       (json.dumps(['run',gopher64_app,*AUTO_ARGS['gopher64']]),row['system'],
                        row['executable'],row['args_json']))
            changed+=1
        if (row['system']=='switch'
                and row['args_json']==json.dumps(['run',legacy_ryujinx,'{rom}'])
                and _flatpak_installed(current_ryubing,player_home)
                and not _flatpak_installed(legacy_ryujinx,player_home)):
            db.execute('''UPDATE emulator_choices SET args_json=?
                          WHERE system=? AND executable=? AND args_json=?''',
                       (json.dumps(['run',current_ryubing,*AUTO_ARGS['ryujinx']]),row['system'],
                        row['executable'],row['args_json']))
            changed+=1
        if row['args_json'] in (legacy,hardened) and row['args_json']!=gamescope_visible and _adapter_id(
                row['executable'],json.loads(row['args_json']))=='mesen':
            db.execute('UPDATE emulator_choices SET args_json=? WHERE system=? AND args_json=?',
                       (gamescope_visible,row['system'],row['args_json']));changed+=1
        if (row['args_json']==gamescope_visible
                and _adapter_id(row['executable'],json.loads(row['args_json']))=='mesen'
                and _packaged_binary(row['executable'])):
            replacement=_emudeck_binary('mesen',player_home)
            if replacement and not _packaged_binary(replacement):
                replacement_path=Path(replacement)
                saved=(replacement_path.absolute()
                       if replacement_path.name.lower()=='apprun'
                       and replacement_path.parent.name.lower().endswith('.appdir')
                       else replacement_path.resolve())
                if str(saved)!=row['executable']:
                    db.execute('''UPDATE emulator_choices SET executable=?
                                  WHERE system=? AND executable=? AND args_json=?''',
                               (str(saved),row['system'],row['executable'],row['args_json']))
                    changed+=1
        if (row['system'] in MESEN_SYSTEM_ARGS and row['args_json']==gamescope_visible
                and _adapter_id(row['executable'],json.loads(row['args_json']))=='mesen'):
            db.execute('UPDATE emulator_choices SET args_json=? WHERE system=? AND args_json=?',
                       (json.dumps(list(MESEN_SYSTEM_ARGS[row['system']])),row['system'],row['args_json']));changed+=1
        openmsx_args=json.loads(row['args_json'] or '[]')
        openmsx_tail=_openmsx_old_tail(openmsx_args)
        if openmsx_tail and _adapter_id(row['executable'],openmsx_args)=='openmsx':
            head=openmsx_args[:-openmsx_tail]
            if head==['run','org.openmsx.openMSX']: head=_openmsx_prefix(head,player_home)
            db.execute('UPDATE emulator_choices SET args_json=? WHERE system=? AND args_json=?',
                       (json.dumps([*head,*AUTO_ARGS['openmsx']]),row['system'],row['args_json']));changed+=1
        elif row['args_json']==json.dumps(['run','org.openmsx.openMSX',*AUTO_ARGS['openmsx']]):
            db.execute('UPDATE emulator_choices SET args_json=? WHERE system=? AND args_json=?',
                       (json.dumps([*_openmsx_prefix(['run','org.openmsx.openMSX'],player_home),
                                    *AUTO_ARGS['openmsx']]),row['system'],row['args_json']));changed+=1
        if (row['args_json']==json.dumps(['{rom}'])
                and _adapter_id(row['executable'],['{rom}'])=='mgba'):
            db.execute('UPDATE emulator_choices SET args_json=? WHERE system=? AND args_json=?',
                       (json.dumps(['-f','{rom}']),row['system'],json.dumps(['{rom}'])));changed+=1
        # Development validation binaries are ROMDeck-owned disposable fixtures,
        # not durable emulator choices. Migrate only the exact generated Dolphin
        # profile when the official installed Flatpak can take over. A custom
        # executable anywhere else is deliberately left untouched.
        validation_root=db.path.parent/'validation-tools'
        executable=Path(row['executable'])
        owned_validation=within(executable,validation_root)
        if (row['system']=='ps2' and owned_validation
                and row['args_json'] in (json.dumps(['-batch','{rom}']),json.dumps(list(AUTO_ARGS['pcsx2'])))):
            pcsx2_app=FLATPAK_APPS['pcsx2'][0]
            flatpak=shutil.which('flatpak')
            if flatpak and _flatpak_installed(pcsx2_app,player_home):
                db.execute('''UPDATE emulator_choices SET executable=?,args_json=?
                              WHERE system=? AND executable=? AND args_json=?''',
                           (str(Path(flatpak).resolve()),
                            json.dumps(['run',pcsx2_app,*AUTO_ARGS['pcsx2']]),row['system'],
                            row['executable'],row['args_json']))
                changed+=1
        if (row['system']=='switch' and owned_validation
                and row['args_json']==json.dumps(['{rom}'])
                and _adapter_id(row['executable'],['{rom}']) in ('eden','ryujinx')
                and _flatpak_installed(current_ryubing,player_home)):
            flatpak=shutil.which('flatpak')
            if flatpak:
                db.execute('''UPDATE emulator_choices SET executable=?,args_json=?
                              WHERE system=? AND executable=? AND args_json=?''',
                           (str(Path(flatpak).resolve()),
                            json.dumps(['run',current_ryubing,*AUTO_ARGS['ryujinx']]),row['system'],
                            row['executable'],row['args_json']))
                changed+=1
        if (row['system']=='gc' and row['args_json'] in (
                legacy_dolphin,legacy_dolphin_flatpak,
                invalid_main_dolphin,invalid_main_dolphin_flatpak)
                and not owned_validation
                and _adapter_id(row['executable'],json.loads(row['args_json']))=='dolphin-emu'):
            replacement=(hardened_dolphin_flatpak
                         if row['args_json'] in (legacy_dolphin_flatpak,invalid_main_dolphin_flatpak)
                         else hardened_dolphin)
            db.execute('UPDATE emulator_choices SET args_json=? WHERE system=? AND executable=? AND args_json=?',
                       (replacement,row['system'],row['executable'],row['args_json']))
            changed+=1
        if (row['system']=='psx' and row['args_json'] in hardened_duckstation
                and owned_validation):
            replacement=_emudeck_binary('duckstation',player_home)
            if replacement and not within(Path(replacement).resolve(),validation_root):
                replacement_path=Path(replacement)
                saved=(replacement_path.absolute()
                       if replacement_path.name.lower()=='apprun'
                       and replacement_path.parent.name.lower().endswith('.appdir')
                       else replacement_path.resolve())
                db.execute('''UPDATE emulator_choices SET executable=?
                              WHERE system=? AND executable=? AND args_json=?''',
                           (str(saved),row['system'],row['executable'],row['args_json']))
                changed+=1
        if (row['system']=='atari2600' and row['args_json']==json.dumps(list(AUTO_ARGS['stella']))
                and owned_validation):
            replacement=_emudeck_binary('stella',player_home)
            if replacement and not within(Path(replacement).resolve(),validation_root):
                db.execute('''UPDATE emulator_choices SET executable=?
                              WHERE system=? AND executable=? AND args_json=?''',
                           (str(Path(replacement).resolve()),row['system'],row['executable'],row['args_json']))
                changed+=1
            else:
                stella_app=FLATPAK_APPS['stella'][0]
                flatpak=shutil.which('flatpak')
                if flatpak and _flatpak_installed(stella_app,player_home):
                    replacement_args=json.dumps(['run',stella_app,*AUTO_ARGS['stella']])
                    db.execute('''UPDATE emulator_choices SET executable=?,args_json=?
                                  WHERE system=? AND executable=? AND args_json=?''',
                               (str(Path(flatpak).resolve()),replacement_args,row['system'],
                                row['executable'],row['args_json']))
                    changed+=1
        app_id=dolphin_app
        flatpak=shutil.which('flatpak')
        if (row['system']=='gc' and row['args_json'] in (
                legacy_dolphin,invalid_main_dolphin,hardened_dolphin)
                and owned_validation and flatpak
                and _flatpak_installed(app_id,player_home)):
            replacement=json.dumps(['run',app_id,*AUTO_ARGS['dolphin-emu']])
            db.execute('''UPDATE emulator_choices SET executable=?,args_json=?
                          WHERE system=? AND executable=? AND args_json=?''',
                       (str(Path(flatpak).resolve()),replacement,row['system'],
                        row['executable'],row['args_json']))
            changed+=1
    changed+=_upgrade_fullscreen_profiles(db)
    # alpha.450 (test console, 02/12/2026): puNES ran windowed with its menu bar over the game. « --hidden-gui » hides the menu,
    # tool and status bars from the start (its mainWindow.cpp), full screen or not (« --fullscreen-window » showed them on
    # test machine). Generated puNES profiles get it, for consoles and games alike.
    old_punes=['--fullscreen','yes','{rom}']
    for table,key in (('emulator_choices','system'),('game_emulator_choices','rom_id')):
        for row in db.query(f'SELECT {key},executable,args_json FROM {table}'):
            try: values=json.loads(row['args_json'] or '[]')
            except (TypeError,ValueError): continue
            if values[-3:]==old_punes and _adapter_id(row['executable'],values)=='punes':
                db.execute(f'UPDATE {table} SET args_json=? WHERE {key}=? AND args_json=?',
                           (json.dumps([*values[:-3],*AUTO_ARGS['punes']]),row[key],row['args_json']));changed+=1
    # alpha.443: a game's own openMSX choice made before the joystick was plugged gets it too.
    for row in db.query('SELECT rom_id,executable,args_json FROM game_emulator_choices'):
        try: values=json.loads(row['args_json'] or '[]')
        except (TypeError,ValueError): continue
        tail=_openmsx_old_tail(values)
        if tail and _adapter_id(row['executable'],values)=='openmsx':
            db.execute('UPDATE game_emulator_choices SET args_json=? WHERE rom_id=? AND args_json=?',
                       (json.dumps([*values[:-tail],*AUTO_ARGS['openmsx']]),row['rom_id'],row['args_json']));changed+=1
    # 30/12/2026: openMSX's menu bar over the game (OPENMSX_MENU_WINDOW), for the homes made before.
    for ini in (openmsx_home(player_home)/'share'/'imgui.ini',player_home/'.local/share/romdeck-openmsx/share/imgui.ini'):
        tuck_openmsx_menu(ini)   # a file, not a profile row: not counted in ``changed``
    return changed


# Exact profiles generated by earlier ROMDeck versions -> current generated args.
_FULLSCREEN_UPGRADES = (
  ('duckstation',['-batch','{rom}']),('pcsx2',['-batch','{rom}']),('azahar',['{rom}']),('ryujinx',['{rom}']),
  ('mesen',['{rom}','--donotsavesettings']),
)


def _upgrade_fullscreen_profiles(db: Database) -> int:
    changed=0
    for table,key in (('emulator_choices','system'),('game_emulator_choices','rom_id')):
        for row in db.query(f'SELECT {key} AS key,executable,args_json FROM {table}'):
            try: args=json.loads(row['args_json'])
            except (TypeError,ValueError): continue
            for adapter,old in _FULLSCREEN_UPGRADES:
                prefix=['run',FLATPAK_APPS[adapter][0]] if adapter in FLATPAK_APPS else []
                for candidate_prefix in ([],prefix) if prefix else ([],):
                    if args!=[*candidate_prefix,*old] or _adapter_id(row['executable'],args)!=adapter: continue
                    replacement=json.dumps([*candidate_prefix,*AUTO_ARGS[adapter]])
                    db.execute(f'UPDATE {table} SET args_json=? WHERE {key}=? AND executable=? AND args_json=?',
                               (replacement,row['key'],row['executable'],row['args_json']))
                    changed+=1
    return changed


def _adapter_id(executable: str, args=()) -> str:
    path=Path(executable);name=path.name.lower()
    if name=='apprun' and path.parent.name.lower().endswith('.appdir'):
        name=path.parent.name[:-7].lower()
    if path.parent.name=='launchers':
        launched=next((adapter for adapter,(script,_program) in EMUDECK_LAUNCHERS.items() if name==script),None)
        if launched: return launched
    if name=='flatpak':
        values={str(value) for value in (args or [])[:4]}
        for adapter,app_ids in FLATPAK_APPS.items():
            if values.intersection(app_ids): return adapter
    for adapter,aliases in EMULATOR_ALIASES.items():
        if name in {alias.lower() for alias in aliases}:
            return adapter
        compact=name.replace('-','')
        appimage_needles={alias.lower().replace('-','') for alias in aliases}
        appimage_needles.add(adapter.lower().replace('-emu','').replace('-',''))
        if name.endswith('.appimage') and any(needle in compact for needle in appimage_needles):
            return adapter
    return 'custom'


def _uses_local_dotnet(executable: str | Path) -> bool:
    """Recognize an extracted AppImage even after AppRun's symlink is resolved."""
    path=Path(executable)
    return path.name.lower()=='apprun' or any(part.lower().endswith('.appdir') for part in path.parts)


# Not controllers (test console, 21/11/2026: a Raspberry Pi Pico), same list as the launcher and the frontend.
NOT_CONTROLLER_IDS = {('2e8a','00c0')}
STEAM_VIRTUAL_ID = ('28de','11ff')


def detected_controller_count(sys_root=Path('/sys/class/input'),udev_root=Path('/run/udev/data')):
    """Count kernel input devices classified as joysticks by udev.

    test console, 22/11/2026: « 5 manette(s) détectée(s) » with two pads. Steam's virtual pads (28de:11ff) double
    the pads Steam wraps, and the Pico is no controller: neither is counted when real pads are there."""
    found=[]
    try: events=sorted(Path(sys_root).glob('event*'))[:64]
    except OSError: events=[]
    for event in events:
        try:
            ident=tuple((event/'device'/'id'/name).read_text().strip().lower().zfill(4)[-4:] for name in ('vendor','product'))
        except OSError:
            ident=('','')
        try:
            device=(event/'dev').read_text().strip()
            properties=(Path(udev_root)/('c'+device)).read_text(errors='replace').splitlines()
            if 'E:ID_INPUT_JOYSTICK=1' in properties: found.append(ident)
        except OSError:
            try: name=(event/'device/name').read_text(errors='replace').lower()
            except OSError: continue
            if any(token in name for token in ('gamepad','controller','x-box','xbox','dualsense','dualshock','joy-con','8bitdo','gulikit')):
                found.append(ident)
    pads=[ident for ident in found if ident not in NOT_CONTROLLER_IDS]
    real=[ident for ident in pads if ident!=STEAM_VIRTUAL_ID]
    return min(16,len(real) if real else len(pads))


def _steam_session_environment(uid: int, proc_root=Path('/proc')):
    """Read only the bounded display/session keys from the player's Steam process."""
    allowed={}
    try: processes=sorted(Path(proc_root).glob('[0-9]*'),key=lambda item:int(item.name),reverse=True)[:65536]
    except OSError: return allowed
    for process in processes:
        try:
            if process.stat().st_uid!=uid: continue
            name=(process/'comm').read_text(errors='replace').strip().lower()
            if name not in ('steamwebhelper','steam'): continue
            raw=(process/'environ').read_bytes()[:256*1024]
        except OSError:
            continue
        values={}
        for entry in raw.split(b'\0'):
            key,separator,value=entry.partition(b'=')
            if not separator or len(value)>4096: continue
            try: values[key.decode('ascii')]=value.decode('utf-8')
            except UnicodeError: continue
        display=values.get('DISPLAY','')
        if re.fullmatch(r':\d+(?:\.\d+)?',display): allowed['DISPLAY']=display
        wayland=values.get('WAYLAND_DISPLAY','')
        if re.fullmatch(r'wayland-\d+',wayland): allowed['WAYLAND_DISPLAY']=wayland
        runtime=f'/run/user/{uid}'
        if values.get('XDG_RUNTIME_DIR')==runtime: allowed['XDG_RUNTIME_DIR']=runtime
        bus=values.get('DBUS_SESSION_BUS_ADDRESS','')
        if bus.startswith('unix:path='):
            try: bus_path=Path(bus[10:]).resolve()
            except OSError: bus_path=None
            if bus_path and bus_path.exists() and within(bus_path,Path('/run')):
                allowed['DBUS_SESSION_BUS_ADDRESS']=bus
        authority=values.get('XAUTHORITY','')
        if authority and len(authority)<=4096:
            try: authority_path=Path(authority).resolve()
            except OSError: authority_path=None
            if authority_path and authority_path.is_file() and (within(authority_path,Path('/run')) or within(authority_path,Path('/home'))):
                allowed['XAUTHORITY']=str(authority_path)
        if allowed.get('DISPLAY') or allowed.get('WAYLAND_DISPLAY'): return allowed
    return allowed


def _systemd_launch(command, environment, home: Path, uid: int, gid: int, rom_id: str,
                   flatpak_app: str = ''):
    runner=shutil.which('systemd-run')
    systemctl=shutil.which('systemctl')
    if not runner or not systemctl: return None
    safe_id=re.sub(r'[^a-zA-Z0-9]','',str(rom_id))[:16] or 'game'
    unit=f'romdeck-launch-{safe_id}-{time.time_ns()}'
    allowed_keys=('HOME','USER','LOGNAME','PATH','DISPLAY','WAYLAND_DISPLAY','XAUTHORITY',
                  'XDG_RUNTIME_DIR','XDG_CONFIG_HOME','DBUS_SESSION_BUS_ADDRESS','DOTNET_ROOT')
    user_mode=os.geteuid()!=0
    invocation=[runner]
    if user_mode: invocation.append('--user')
    invocation.extend(['--quiet','--collect'])
    if not user_mode: invocation.extend((f'--uid={uid}',f'--gid={gid}'))
    invocation.extend([f'--working-directory={home}','--property=KillMode=mixed',
                '--property=TimeoutStopSec=10',f'--unit={unit}']
    )
    invocation.extend(f'--setenv={key}={environment[key]}' for key in allowed_keys if environment.get(key))
    invocation.extend(command)
    client_environment=os.environ.copy()
    for key in ('XDG_RUNTIME_DIR','DBUS_SESSION_BUS_ADDRESS'):
        if environment.get(key): client_environment[key]=environment[key]
    started=subprocess.run(invocation,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
                           text=True,timeout=8,check=False,env=client_environment)
    if started.returncode:
        detail=(started.stderr or '').strip().splitlines()[-1:] or ['échec systemd']
        raise RuntimeError('Lancement de l’émulateur refusé : '+detail[0][:300])
    service=unit+'.service';pid=0
    for _ in range(10):
        query=[systemctl]
        if user_mode: query.append('--user')
        query.extend(['show',service,'--property=MainPID','--value'])
        queried=subprocess.run(query,
                               stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,
                               timeout=2,check=False,env=client_environment)
        try: pid=int(queried.stdout.strip())
        except ValueError: pid=0
        if pid: break
        time.sleep(0.05)
    if not pid: raise RuntimeError('L’émulateur s’est arrêté immédiatement après son lancement')
    # A transient MainPID can exist for a loader that immediately fails (for
    # example an incomplete portable emulator with a missing shared library).
    # Let the unit settle briefly, then refuse that false-positive launch.
    time.sleep(0.2)
    state_query=[systemctl]
    if user_mode: state_query.append('--user')
    state_query.extend(['show',service,'--property=ActiveState,SubState,Result,ExecMainStatus'])
    settled=subprocess.run(state_query,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                           text=True,timeout=2,check=False,env=client_environment)
    state={}
    for line in settled.stdout.splitlines():
        key,separator,value=line.partition('=')
        if separator: state[key]=value
    handed_to_scope=(flatpak_app and not settled.returncode and state.get('Result')=='success'
                     and state.get('ExecMainStatus')=='0' and flatpak_app_running(flatpak_app))
    if handed_to_scope: return {'pid':pid,'unit':service}
    if settled.returncode or state.get('ActiveState')!='active' or state.get('SubState')!='running':
        active=state.get('ActiveState') or 'introuvable'
        result=state.get('Result') or 'arrêt immédiat'
        status=state.get('ExecMainStatus') or 'inconnu'
        raise RuntimeError(f'L’émulateur s’est arrêté immédiatement (état {active}, résultat {result}, code {status})')
    return {'pid':pid,'unit':service}


_READINESS_FLIGHTS: dict = {}
_READINESS_FLIGHTS_LOCK = threading.Lock()


def readiness(db: Database, system: str, rom_path: Path, bios_roots=(), home: Path | None = None):
    """Readiness of one game; concurrent identical requests share one computation.

    Opening a game sheet fires game_readiness, steam_preview and DeckLink's activity at the
    same time, and each computed versions, BIOS hashes and emulator profiles again (audit
    P-03, 18/11/2026). Only calls already in flight are shared: a later call always
    recomputes, so a BIOS dropped in a folder is seen at the next request.
    """
    key=(str(getattr(db,'path','')),id(db),str(system),str(rom_path),
         tuple(str(root) for root in (bios_roots or ())),str(Path(home or Path.home())))
    with _READINESS_FLIGHTS_LOCK:
        flight=_READINESS_FLIGHTS.get(key)
        leader=flight is None
        if leader:
            flight={'done':threading.Event(),'result':None,'error':None}
            _READINESS_FLIGHTS[key]=flight
    if not leader:
        flight['done'].wait()
        if flight['error'] is not None: raise flight['error']
        return copy.deepcopy(flight['result'])
    try:
        flight['result']=_readiness_uncached(db,system,rom_path,bios_roots,home)
        return copy.deepcopy(flight['result'])
    except BaseException as exc:
        flight['error']=exc
        raise
    finally:
        with _READINESS_FLIGHTS_LOCK: _READINESS_FLIGHTS.pop(key,None)
        flight['done'].set()


def _readiness_uncached(db: Database, system: str, rom_path: Path, bios_roots=(), home: Path | None = None):
    from .version_compat import evaluate as evaluate_version, readiness_checks as version_checks
    rom_path=Path(rom_path)
    checks=[]
    roms=db.query('SELECT id FROM roms WHERE path=?',(str(rom_path),))
    choice=emulator_choice(db,system,roms[0]['id'] if roms else '')
    choices=[choice] if choice else []
    compatibility=evaluate_version(db,roms[0]['id']) if roms else None
    if compatibility:
        checks.extend(version_checks(compatibility))
    def finish(extra=None):
        result=_readiness_result(checks)
        if compatibility is not None: result['versionCompatibility']=compatibility
        if extra: result.update(extra)
        return result
    if not rom_path.is_file():
        checks.append({'id':'rom','label':'Fichier ROM','status':'missing','verified':False,
                       'blocking':True,'detail':'Fichier ROM indisponible'})
        return finish()
    checks.append({'id':'rom','label':'Fichier ROM','status':'ready','verified':True,
                   'blocking':False,'detail':'Fichier présent'})
    unsupported=next((row[2] for row in NO_EMULATOR if row[0]==system),'')
    if unsupported:
        # 02/12/2026: a platform of the catalogue that no emulator ROMDeck installs can run on Linux.
        checks.append({'id':'emulator','code':'platform_without_emulator','owner':'upstream','label':'Émulateur',
                       'status':'unsupported','verified':False,'blocking':True,'detail':unsupported})
        return finish()
    preliminary=next((row for row in MAME_COMPUTERS if row[0]==system and row[4]=='preliminary'),None)
    if preliminary:
        checks.append({'id':'emulator_driver','code':'mame_driver_preliminary','owner':'upstream',
                       'label':'Pilote MAME','status':'unverified','verified':False,'blocking':False,
                       'detail':f'MAME marque le pilote {preliminary[2]} comme préliminaire : le jeu peut ne pas tourner'})
    if system=='xbox' and rom_path.suffix.lower()=='.iso' and xbox_disc_layout(rom_path)=='redump':
        # xemu shows a black screen on a full Redump dump (test machine, 17/11/2026).
        checks.append({'id':'disc_format','code':'xbox_redump_image','owner':'romdeck',
                       'label':'Format du disque','status':'unsupported','verified':False,'blocking':True,
                       'detail':'Image Redump complète : xemu ne lit que la partition de jeu (XISO)',
                       'action':'« Convertir pour xemu » sur la fiche du jeu : ROMDeck garde la seule partition de jeu'})
    if not choices:
        checks.append({'id':'emulator','label':'Émulateur','status':'missing','verified':False,
                       'blocking':True,'detail':'Choisir un émulateur pour cette plateforme'})
        checks.append(bios_readiness(list(bios_roots),system,rom_path,db=db))
        return finish()
    binary=Path(choices[0]['executable'])
    if not binary.is_file() or not os.access(binary,os.X_OK):
        checks.append({'id':'emulator','label':'Émulateur','status':'missing','verified':False,
                       'blocking':True,'detail':'Émulateur configuré absent ou non exécutable'})
        checks.append(bios_readiness(list(bios_roots),system,rom_path,db=db))
        return finish()
    try: args=json.loads(choices[0]['args_json'])
    except (TypeError,ValueError): args=[]
    adapter=_adapter_id(str(binary),args)
    checks.append({'id':'emulator','label':'Émulateur','status':'ready','verified':True,
                   'blocking':False,'detail':f'Exécutable disponible ({adapter})'})
    if not adapter_reads(adapter,rom_path):
        checks.append({'id':'profile','code':'emulator_format_unsupported','owner':'user',
                       'label':'Profil de lancement','status':'missing','verified':False,'blocking':True,
                       'detail':'Cet émulateur ne lit pas ce format de fichier',
                       'action':'Choisir un autre émulateur pour ce jeu'})
        checks.append(bios_readiness(list(bios_roots),system,rom_path,db=db))
        return finish()
    core_path=_retroarch_core_path(args) if adapter=='retroarch' else None
    bios_adapter=(f'libretro:{core_path.name.removesuffix("_libretro.so")}'
                  if adapter=='retroarch' and core_path is not None else adapter)
    if adapter=='hatari' and 'org.tuxfamily.hatari' in args:
        bios_adapter='flatpak:org.tuxfamily.hatari'
    if adapter=='retroarch' and core_path is None:
        checks.append({'id':'profile','label':'Profil de lancement','status':'missing',
                       'verified':False,'blocking':True,
                       'detail':'Core RetroArch non sélectionné explicitement'})
    elif adapter=='retroarch' and (core_path.is_symlink() or not core_path.is_file()
                                  or not os.access(core_path,os.R_OK)):
        checks.append({'id':'profile','label':'Profil de lancement','status':'missing',
                       'verified':False,'blocking':True,
                       'detail':'Core RetroArch sélectionné absent ou illisible'})
    elif adapter=='retroarch' and core_path.name.removesuffix('_libretro.so') in RETROARCH_CORES \
         and system not in RETROARCH_CORES[core_path.name.removesuffix('_libretro.so')][1]:
        label=RETROARCH_CORES[core_path.name.removesuffix('_libretro.so')][0]
        checks.append({'id':'profile','label':'Profil de lancement','status':'missing',
                       'verified':False,'blocking':True,'code':'retroarch_core_incompatible',
                       'detail':f'Le core RetroArch {label} ne gère pas cette console : choisir un autre core'})
    else:
        checks.append({'id':'profile','label':'Profil de lancement','status':'ready',
                       'verified':True,'blocking':False,
                       'detail':'Arguments de lancement configurés'})
    if binary.parent.name=='launchers' and adapter in EMUDECK_LAUNCHERS:
        proton=emudeck_launcher_proton(binary,Path(home or Path.home()))
        if not proton['found']:
            experimental=proton['version']=='- Experimental'
            checks.append({'id':'proton','code':'emudeck_proton_missing','owner':'user','label':'Proton',
                           'status':'missing','verified':False,'blocking':True,
                           'detail':('Le lanceur EmuDeck attend Proton Experimental, absent de Steam' if experimental
                                     else 'Le lanceur EmuDeck attend une version de Proton absente de Steam'),
                           'action':('Installer Proton Experimental depuis la bibliothèque Steam (Outils), puis relancer le jeu'
                                     if experimental else
                                     'Installer cette version de Proton, ou la changer dans le fichier .config du lanceur EmuDeck')})
    if adapter=='rpcs3' and 'net.rpcs3.RPCS3' in {str(value) for value in args}:
        command=[str(binary),'run','--command=sh','net.rpcs3.RPCS3','-c',
                 'test -r /usr/share/fonts/dejavu/DejaVuSans.ttf || test -r /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf || test -r /usr/share/fonts/TTF/DejaVuSans.ttf']
        try:
            font_check=subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                      timeout=3,check=False)
            font_ready=font_check.returncode==0
        except (OSError,subprocess.SubprocessError):
            font_ready=False
        if not font_ready:
            checks.append({'id':'rpcs3-runtime-font','label':'Runtime graphique RPCS3',
                           'status':'missing','verified':False,'blocking':True,
                           'detail':'Le Flatpak RPCS3 ne contient pas la police DejaVu attendue et quitte au démarrage',
                           'code':'rpcs3_flatpak_font_missing','owner':'emulator',
                           'action':'Mettre à jour/corriger le paquet RPCS3 ou sélectionner un build qui fournit DejaVuSans.ttf'})
    runtime_firmware=None
    if adapter=='rpcs3':
        player_home=Path(home or Path.home())
        candidates=(
          player_home/'.var/app/net.rpcs3.RPCS3/config/rpcs3/dev_flash/sys/external/liblv2.sprx',
          player_home/'.config/rpcs3/dev_flash/sys/external/liblv2.sprx',
        )
        if any(path.is_file() and not path.is_symlink() and path.stat().st_size>0 for path in candidates):
            runtime_firmware={'id':'bios','code':'bios_runtime_firmware_present','owner':'emulator',
              'label':'BIOS / firmware','status':'ready','verified':False,'blocking':False,
              'detail':'Firmware PS3 installé et reconnu dans le dev_flash RPCS3',
              'action':'Conserver le PUP officiel ou son empreinte pour pouvoir reproduire cette installation'}
        else:
            # A PS3UPDAT.PUP left in a BIOS folder made the generic check say « candidate found » and the game
            # was launched into RPCS3 without firmware. RPCS3 reads dev_flash only: say what is missing and where to act.
            from .rpcs3_firmware import find_package
            imported=find_package(bios_roots) is not None
            runtime_firmware={'id':'bios','code':('rpcs3_firmware_not_installed' if imported else 'rpcs3_firmware_missing'),
              'owner':'user','label':'BIOS / firmware','status':'missing','verified':False,'blocking':True,
              'detail':('Firmware PS3 importé, pas encore installé dans RPCS3' if imported else
                        'Firmware PS3 absent de RPCS3 : les jeux ne démarrent pas sans lui'),
              'action':('Installer le firmware depuis Systèmes › PlayStation 3' if imported else
                        'Copier son PS3UPDAT.PUP dans le dossier BIOS, puis l’installer dans RPCS3 depuis Systèmes › PlayStation 3')}
    eden_like=adapter in ('eden','lichii')
    eden_name='Lichii' if adapter=='lichii' else 'Eden'
    if adapter in ('ryujinx','eden','lichii'):
        player_home=Path(home or Path.home())
        # Do not weaken the generic path policy to crawl Flatpak application
        # data. Inspect only the three exact user-key locations supported by
        # Ryubing, archived Ryujinx Flatpak and the native build.
        # test console, 01/12/2026: the Flatpak's keys made « ready » for EmuDeck's copy (~/Applications/publish, data in
        # ~/.config/Ryujinx without keys), which the game page then launched. Only the folder this copy reads counts:
        # the Flatpak's, the « portable » folder next to a native build, else ~/.config/Ryujinx.
        from .ryubing_ldn import config_path as _ryubing_config
        portable=binary.parent/'portable'
        ryujinx_key_candidates=((portable/'system/prod.keys',)
                                if binary.name.lower()!='flatpak' and portable.is_dir() and not portable.is_symlink()
                                else (_ryubing_config(player_home,args).parent/'system/prod.keys',))
        key_candidates=((player_home/'.local/share/eden/keys/prod.keys',)
                        if eden_like else ryujinx_key_candidates)
        if any(valid_prod_keys(path) for path in key_candidates):
            runtime_firmware={'id':'bios','code':'bios_runtime_keys_present','owner':'user',
              'label':'BIOS / firmware','status':'ready','verified':False,'blocking':False,
              # test console, 22/11/2026: keys fetched from GameSourceHub were called « imported by the user ».
              'detail':f'prod.keys présent dans le dossier système {eden_name if eden_like else "Ryubing/Ryujinx"}',
              'action':'GameSourceHub doit encore certifier la compatibilité des clés et du firmware avec ce jeu'}
        else:
            generic_keys=bios_readiness(list(bios_roots),system,rom_path,adapter,db)
            if generic_keys.get('status')!='missing':
                runtime_firmware={'id':'bios','code':'bios_runtime_keys_not_imported','owner':'user',
                  'label':'BIOS / firmware','status':'missing','verified':False,'blocking':True,
                  'detail':f'prod.keys existe dans un dossier BIOS ROMDeck mais n’est pas importé dans le dossier système {eden_name if eden_like else "Ryubing/Ryujinx"}',
                  'action':f'Importer ce fichier utilisateur avec {eden_name if eden_like else "Ryubing/Ryujinx"} afin que l’émulateur puisse réellement le lire'}
            else:
                runtime_firmware=generic_keys
    checks.append(runtime_firmware or bios_readiness(list(bios_roots),system,rom_path,bios_adapter,db))
    if adapter=='pcsx2' and system=='ps2':
        # test machine, 01/12/2026: ROMDeck's portable PCSX2 reads the native settings (~/.config/PCSX2), whose BIOS folder
        # was EmuDeck's ~/Emulation/bios without a PS2 BIOS; the page said the BIOS was recognised (it was in ROMDeck's
        # folders and the Flatpak's) and PCSX2 opened on « requires a PlayStation 2 BIOS ». The copy launched must see one.
        # Shown, not blocking: a PCSX2 in its own portable mode reads another folder, and « Jouer » stays the player's.
        from .system_asset_adapters import pcsx2_bios_folder,_ps2_valid
        try:
            folder=pcsx2_bios_folder(Path(home or Path.home()),'flatpak' if binary.name.lower()=='flatpak' else 'native')
            entries=sorted(folder.iterdir())[:64] if folder.is_dir() and not folder.is_symlink() else []
        except (OSError,ValueError):
            folder,entries=None,[]
        def _ps2_bios(path):
            try: return path.is_file() and not path.is_symlink() and _ps2_valid(path)
            except OSError: return False
        if folder is not None and not any(_ps2_bios(path) for path in entries):
            checks.append({'id':'bios-copy','code':'pcsx2_bios_not_in_copy_folder','owner':'user',
              'label':'BIOS de cette copie de PCSX2','status':'missing','verified':False,'blocking':False,
              'detail':f'Cette copie de PCSX2 cherche son BIOS dans {folder} : aucun BIOS PS2 n’y est',
              'action':'Importer le BIOS pour PCSX2 depuis la fiche de la console, ou choisir la copie de PCSX2 qui l’a déjà'})
    if adapter in ('ryujinx','eden','lichii'):
        if rom_path.suffix.lower()=='.nro':
            checks.append({'id':'switch-firmware','code':'switch_firmware_not_required_for_nro',
              'owner':'romdeck','label':'Firmware Switch','status':'not_required',
              'verified':True,'blocking':False,
              'detail':'Aucun firmware système n’est exigé pour ce homebrew NRO ; Ryubing exige néanmoins prod.keys sur le runtime observé'})
        else:
            player_home=Path(home or Path.home())
            ryujinx_registered_roots=(
              player_home/'.var/app/io.github.ryubing.Ryujinx/config/Ryujinx/bis/system/Contents/registered',
              player_home/'.var/app/org.ryujinx.Ryujinx/config/Ryujinx/bis/system/Contents/registered',
              player_home/'.config/Ryujinx/bis/system/Contents/registered',
            )
            registered_roots=((player_home/'.local/share/eden/nand/system/Contents/registered',)
                              if eden_like else ryujinx_registered_roots)
            # Both layouts: Ryujinx <id>.nca/00 directories, Eden flat <id>.nca files.
            present=any(switch_firmware_present(root) for root in registered_roots)
            firmware_present=present
            checks.append({'id':'switch-firmware',
              'code':('switch_runtime_firmware_present' if firmware_present
                      else 'switch_runtime_firmware_requirement_unknown'),
              'owner':('user' if firmware_present else 'gamesourcehub'),
              'label':'Firmware Switch',
              'status':('ready' if firmware_present else 'unverified'),
              'verified':False,'blocking':False,
              'detail':(f'Un firmware est installé dans {eden_name if eden_like else "Ryubing/Ryujinx"}, mais sa version et sa compatibilité avec ce jeu ne sont pas certifiées'
                        if firmware_present else
                        'Aucun firmware installé n’est détecté ; GameSourceHub ne certifie pas encore si ce jeu et cette version en exigent un'),
              'action':('GameSourceHub doit relier le jeu à la version de firmware compatible'
                        if firmware_present else
                        'Obtenir la dépendance exacte avant d’importer un firmware utilisateur')})
    if roms:
        prepared=controller_status(db,roms[0]['id'])
        if prepared.get('state')=='drifted':
            checks.append({'id':'controllers','label':'Profil manettes','status':'missing',
                           'verified':False,'blocking':True,
                           'detail':'Le profil manettes a été modifié après sa préparation',
                           'code':'controller_profile_drifted','owner':'user',
                           'action':'Garder mes réglages manettes, ou les préparer à nouveau'})
        if (adapter=='retroarch' and core_path is not None and core_path.name.startswith('puae')
                and _ipf_content(rom_path) and not _capsimg_present(bios_roots)):
            # test machine, 18/11/2026: PUAE found the A1200 Kickstart but stayed on « insert disk »
            # for Alien Breed 3D (IPF) without capsimg; Amiberry ships its CAPS library.
            checks.append({'id':'amiga-ipf','label':'Disquettes IPF','status':'unverified',
                           'verified':False,'blocking':False,'code':'puae_ipf_needs_capsimg','owner':'user',
                           'detail':'PUAE ne lit les disquettes IPF qu’avec la bibliothèque capsimg, absente du dossier système',
                           'action':'Installer capsimg depuis Systèmes (fichiers de support Amiga) ou choisir Amiberry pour ce jeu'})
        if adapter=='vita3k':
            installed=vita3k_system_files(Path(home or Path.home()))
            if not installed['firmware'] or not installed['fonts']:
                # test machine, 18/11/2026: vitaSnake boots without them; Vita3K logs « Missing ltn0.pvf ».
                from .vita3k import firmware_packages
                imported=any(firmware_packages(bios_roots).values())
                checks.append({'id':'vita-firmware','label':'Firmware PS Vita','status':'unverified',
                               'verified':False,'blocking':False,'code':'vita3k_firmware_missing','owner':'user',
                               'detail':('Firmware PS Vita importé, pas encore installé dans Vita3K' if imported else
                                         'Firmware ou paquet de polices PS Vita absent de Vita3K : les homebrews démarrent, beaucoup de jeux du commerce non'),
                               'action':('Installer depuis Systèmes › PlayStation Vita' if imported else
                                         'Copier PSVUPDAT.PUP et PSP2UPDAT.PUP, téléchargés sur le site de Sony, dans le dossier BIOS, puis les installer depuis Systèmes')})
        if (system=='atarist' and adapter=='hatari' and rom_path.suffix.lower()=='.ipf'
                and user_tos_image(bios_roots) is None):
            # test machine, 16/11/2026: two protected IPF originals stay on the EmuTOS desktop
            # while an STX game boots; a real TOS is the usual remedy.
            checks.append({'id':'atarist-tos','label':'TOS Atari ST','status':'unverified',
                           'verified':False,'blocking':False,'code':'atarist_ipf_prefers_original_tos','owner':'user',
                           'detail':'Les originaux protégés au format IPF démarrent souvent mal sous EmuTOS',
                           'action':'Importer le TOS de sa propre machine (tos.img) si le jeu reste sur le bureau'})
        unbound=controller_unbound(adapter,system,Path(home or Path.home()),
                                   prepared.get('state')=='prepared' and not prepared.get('outdated'))
        if unbound:
            checks.append({'id':'controller','label':'Manette','status':'unverified',
                           'verified':False,'blocking':False,'code':'controller_unbound','owner':'user',
                           'detail':unbound[0]+' : la manette ne répondra pas à ce jeu',
                           'action':('« Configurer les manettes » sur la fiche du jeu prépare un profil pour ce jeu, sans toucher aux autres'
                                     if adapter=='dolphin-emu' else
                                     '« Configurer les manettes » sur la fiche du jeu associe la manette dans la configuration de l’émulateur, après une sauvegarde restaurable')})
        pending=_first_run_pending(adapter,Path(home or Path.home()),prepared.get('state')=='prepared')
        if pending:
            checks.append({'id':'emulator_setup','label':'Configuration initiale de l’émulateur','status':'unverified',
                           'verified':False,'blocking':False,'code':'emulator_first_run_pending','owner':'user',
                           'detail':pending,
                           'action':'Utiliser « Configurer et jouer » ou ouvrir l’émulateur une fois pour terminer son assistant'})
    extra={'emulator':str(binary),'adapter':adapter}
    if (adapter=='retroarch' and core_path is not None and core_path.name.startswith('puae')
            and system in AMIGA_DESKTOP_SYSTEMS):
        extra['controls']=amiga_mouse_controls(Path(home or Path.home()),args)
    if adapter=='retroarch':
        extra['achievements']=retroarch_achievements(Path(home or Path.home()))
        extra['retroarchMenu']=retroarch_session_combos(Path(home or Path.home()))
    return finish(extra)


def retroarch_achievements(home: Path) -> dict:
    """Roadmap (RetroAchievements, 26/11/2026): whether RetroArch's own achievements are on, read from its retroarch.cfg.
    Only `cheevos_enable`, `cheevos_hardcore_mode_enable` and whether `cheevos_username` is filled are read; the name, the
    password and the token are never kept or returned, and the file is never written (the player signs in in RetroArch)."""
    for config in (Path(home)/'.var/app/org.libretro.RetroArch/config/retroarch',Path(home)/'.config/retroarch'):
        cfg=config/'retroarch.cfg'
        try:
            if not cfg.is_file() or cfg.stat().st_size>=4*1024*1024: continue
            values={}
            for line in cfg.read_text(encoding='utf-8',errors='replace').splitlines():
                key,_,value=line.partition('=');key=key.strip()
                if key in ('cheevos_enable','cheevos_hardcore_mode_enable','cheevos_username'): values[key]=value.strip().strip('"')
        except OSError:
            continue
        enabled=values.get('cheevos_enable')=='true';account=bool(values.get('cheevos_username'))
        return {'state':'on' if enabled and account else 'no_account' if enabled else 'off',
                'hardcore':enabled and values.get('cheevos_hardcore_mode_enable')=='true'}
    return {'state':'unknown','hardcore':False}


# Floppy Amiga games that open on their Workbench (Air Bucks, 1869: test machine, 18/11/2026) are
# started from their icon with the mouse. PUAE drives that mouse from the controller; the
# game page says how, from the options RetroArch will really use.
AMIGA_DESKTOP_SYSTEMS=frozenset({'amiga','amiga600','amiga1200'})
_PUAE_BUTTONS={'a':'B','b':'A','x':'Y','y':'X','l':'L1','r':'R1','l2':'L2','r2':'R2',
               'l3':'L3','r3':'R3','select':'Select','start':'Start'}
_PUAE_DEFAULTS={'puae_analogmouse':'both','puae_mapper_l2':'MOUSE_LEFT_BUTTON',
                'puae_mapper_r2':'MOUSE_RIGHT_BUTTON','puae_mapper_select':'TOGGLE_VKBD'}


def _core_option_values(path: Path) -> dict:
    values={}
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>1024*1024: return values
        for line in path.read_text(encoding='utf-8',errors='replace').splitlines():
            key,sep,value=line.partition('=')
            if sep and key.strip().startswith('puae_'): values[key.strip()]=value.strip().strip('"')
    except OSError:
        pass
    return values


def amiga_mouse_controls(home: Path, args) -> dict:
    """How the controller drives the Amiga mouse under PUAE, read from the global core
    options then the PUAE override, as RetroArch applies them."""
    from .cartridge import retroarch_config_dir
    root=retroarch_config_dir(home,args)
    options=dict(_PUAE_DEFAULTS)
    options.update(_core_option_values(root/'retroarch-core-options.cfg'))
    options.update(_core_option_values(root/'config'/'PUAE'/'PUAE.opt'))
    def buttons(action):
        return [label for key,label in _PUAE_BUTTONS.items() if options.get(f'puae_mapper_{key}')==action]
    sticks=options.get('puae_analogmouse','')
    sticks=sticks if sticks in ('left','right','both') else ''
    return {'id':'amiga-desktop','sticks':sticks,'leftClick':buttons('MOUSE_LEFT_BUTTON'),
            'rightClick':buttons('MOUSE_RIGHT_BUTTON'),'keyboard':buttons('TOGGLE_VKBD')}


def _readiness_result(checks):
    metadata={
      'rom':('rom_file_missing','user','Réinstaller depuis une release GameSourceHub compatible ou relier le fichier local'),
      'emulator':('emulator_missing','romdeck','Installer ou sélectionner un émulateur compatible'),
      'profile':('emulator_profile_unverified','romdeck','Déclarer un profil de lancement et ses composants requis'),
    }
    for item in checks:
        if item.get('id') in metadata and item.get('status') not in ('ready','not_required'):
            code,owner,action=metadata[item['id']]
            item.setdefault('code',code);item.setdefault('owner',owner);item.setdefault('action',action)
        else:
            item.setdefault('code',str(item.get('id') or 'unknown')+'_ready')
            item.setdefault('owner','romdeck')
    launchable=not any(item.get('blocking') for item in checks)
    verified=launchable and all(item.get('verified') for item in checks)
    if not launchable:
        reason=next(item['detail'] for item in checks if item.get('blocking'))
        state='blocked'
    elif not verified:
        reason='Lançable, mais certains prérequis ne sont pas vérifiés'
        state='unverified'
    else:
        reason='Prêt à jouer'
        state='ready'
    feedback=[{'code':str(item.get('code',''))[:80],'owner':str(item.get('owner',''))[:32],
               'detail':str(item.get('detail',''))[:240],'action':str(item.get('action',''))[:240]}
              for item in checks if item.get('status') not in ('ready','not_required')
              # A present but uncertified prerequisite (Switch keys/firmware) explains
              # an "unverified" state: report it too, never as blocking.
              or (item.get('verified') is False and item.get('status')!='not_required')]
    return {'ready':verified,'launchable':launchable,'verified':verified,
            'state':state,'reason':reason,'checks':checks,'feedback':feedback}


def _local_player_limit(metadata) -> int:
    if not isinstance(metadata,dict): return 0
    candidates=[metadata.get('max_local_players'),metadata.get('local_players_max')]
    details=metadata.get('multiplayer_details')
    if isinstance(details,dict):
        candidates.extend((details.get('offlinemax'),details.get('offlinecoopmax')))
    values=[]
    for candidate in candidates:
        if isinstance(candidate,bool): continue
        try: value=int(candidate)
        except (TypeError,ValueError): continue
        if 0<value<=64: values.append(value)
    return max(values,default=0)


def controller_plan(db: Database, system: str, controller_count=0, game_metadata=None, rom_id=''):
    # What Steam reports from the page (ControllerStore) wins: the kernel also lists virtual and non-controller devices.
    reported=max(0,min(16,int(controller_count or 0)))
    count=reported or detected_controller_count()
    choice=emulator_choice(db,system,rom_id)
    choices=[choice] if choice else []
    if not choices:
        return {'detected':count,'adapter':'','status':'blocked','maxLocalPlayers':0,
                'gameMaxLocalPlayers':_local_player_limit(game_metadata),'effectiveMaxLocalPlayers':0,
                'mode':'unknown','canPrepare':False,'canReorder':False,'perPlayerLayouts':False,'canCustomize':False,'canTune':False,'layouts':[],
                'configuration':{'state':'not_prepared','prepared':False},
                'setupRequired':count>=2,'note':'Choisir un émulateur avant de préparer les manettes',
                'issues':[{'code':'controller_emulator_missing','owner':'romdeck','detail':'Aucun émulateur configuré'}]}
    try: args=json.loads(choices[0]['args_json'])
    except (TypeError,ValueError): args=[]
    adapter=_adapter_id(choices[0]['executable'],args)
    maximum,mode,note=(MESEN_CONTROLLER_PROFILES.get(system,CONTROLLER_PROFILES['mesen'])
                       if adapter=='mesen' else
                       RETROARCH_SYSTEM_PLAYERS.get(system,CONTROLLER_PROFILES['retroarch'])
                       if adapter=='retroarch' else
                       CONTROLLER_PROFILES.get(adapter,(0,'unknown','Capacité multi-manettes non déclarée pour cet adaptateur')))
    game_maximum=_local_player_limit(game_metadata)
    effective=min(value for value in (maximum,game_maximum) if value) if maximum or game_maximum else 0
    issues=[]
    if count>=2 and not game_maximum:
        linked=bool(isinstance(game_metadata,dict) and game_metadata.get('_romdeck_catalog_linked'))
        issues.append({'code':'game_player_count_missing' if linked else 'local_game_player_count_unknown',
                       'owner':'gamesourcehub' if linked else 'user',
                       'detail':('Le nombre de joueurs local du jeu doit être fourni par GameSourceHub'
                                 if linked else
                                 'Ce jeu local sans identité catalogue ne déclare pas son nombre de joueurs')})
    if maximum and count>maximum:
        issues.append({'code':'controller_count_exceeds_adapter','owner':'emulator',
                       'detail':f'{adapter} annonce au plus {maximum} joueur(s) local(aux)'})
    if game_maximum and count>game_maximum:
        issues.append({'code':'controller_count_exceeds_game','owner':'gamesourcehub',
                       'detail':f'Les métadonnées du jeu annoncent au plus {game_maximum} joueur(s) local(aux)'})
    if mode=='unknown':
        issues.append({'code':'controller_adapter_contract_missing','owner':'romdeck',
                       'detail':f'Ajouter un profil manettes pour {adapter}'})
    prepared=controller_status(db,rom_id) if rom_id else {'state':'not_prepared','prepared':False}
    prepared_for_count=(prepared.get('prepared') and int(prepared.get('players') or 0)>=count)
    status=('single' if count<2 else 'limited' if mode=='limited' or (effective and count>effective)
            else 'ready' if mode=='automatic' or prepared_for_count else 'setup_required')
    can_prepare=controller_writer_available(adapter,system)
    can_reorder=(adapter in ('retroarch','rpcs3','pcsx2','duckstation','gopher64') or
                 (adapter=='dolphin-emu' and system in ('gc','wii')) or
                 (adapter=='ryujinx' and system=='switch') or
                 (adapter=='punes' and system=='nes'))
    layouts=([{'id':'wiimote','label':'Wiimote émulée','maxPlayers':4,
               'note':'Boutons, pointeur au stick droit et secousse sur RB. Aucun mouvement réel ni MotionPlus n’est inventé.'},
              {'id':'wiimote-nunchuk','label':'Wiimote + Nunchuk','maxPlayers':4,
               'note':'Stick gauche pour le Nunchuk, C sur LB et Z sur la gâchette gauche ; mouvement réel non automatisé.'},
              {'id':'classic-controller','label':'Manette classique Wii','maxPlayers':4,
               'note':'Disposition complète Classic Controller sur chaque manette Steam/SDL.'},
              {'id':'gamecube','label':'Manettes GameCube','maxPlayers':4,
               'note':'Uniquement pour les jeux Wii qui acceptent officiellement les manettes GameCube.'}]
             if adapter=='dolphin-emu' and system=='wii' else
             [{'id':'auto','label':'Détection Stella','maxPlayers':4,
               'note':'Utilise la base de propriétés du jeu et l’analyse interne de Stella.'},
              {'id':'joystick','label':'Joysticks Atari','maxPlayers':2,
               'note':'Un joystick numérique par port Atari.'},
              {'id':'paddles','label':'Paddles','maxPlayers':4,
               'note':'Deux paddles par port, pour Breakout, Warlords et jeux compatibles.'},
              {'id':'driving','label':'Volants Driving','maxPlayers':2,
               'note':'Contrôleur rotatif Driving, un par port.'}]
             if adapter=='stella' and system=='atari2600' else [])
    if adapter=='xemu' and system=='xbox':
        layouts=[{'id':'xbox-controller','label':'Manettes Xbox','maxPlayers':4,
                  'note':'xemu affecte automatiquement les quatre ports selon l’ordre Steam/SDL.'}]
    if adapter=='ryujinx' and system=='switch':
        layouts=[{'id':'switch-pro','label':'Pro Controller','maxPlayers':8,
                  'note':'Une manette SDL2 complète par joueur, avec disposition Nintendo.'},
                 {'id':'switch-joycon-pair','label':'Paire de Joy-Con','maxPlayers':8,
                  'note':'Chaque joueur utilise une paire de Joy-Con émulée depuis sa manette SDL2.'}]
    if adapter=='eden' and system=='switch':
        layouts=[{'id':'switch-pro','label':'Pro Controller','maxPlayers':8,
                  'note':'Profil SDL3 Eden lié au port Steam Input choisi.'},
                 {'id':'switch-joycon-pair','label':'Paire de Joy-Con','maxPlayers':8,
                  'note':'Eden émule une paire détachée depuis la manette SDL3 du joueur.'}]
    if adapter=='cemu' and system=='wiiu':
        layouts=[{'id':'wiiu-gamepad','label':'Wii U GamePad','maxPlayers':1,
                  'note':'Un seul GamePad peut être émulé ; écran tactile et gyro réels ne sont pas inventés.'},
                 {'id':'wiiu-pro','label':'Wii U Pro Controller','maxPlayers':8,
                  'note':'Manette SDL Steam Input complète pour les jeux compatibles Pro Controller.'}]
    if count>=2 and mode=='setup_required' and not can_prepare:
        issues.append({'code':'controller_writer_unavailable','owner':'romdeck',
                       'detail':f'Aucun écrivain transactionnel vérifié pour {adapter}'})
    return {'detected':count,'adapter':adapter,'status':status,'mode':mode,
            'maxLocalPlayers':maximum,'gameMaxLocalPlayers':game_maximum,
            'effectiveMaxLocalPlayers':effective,
            'setupRequired':count>=2 and status=='setup_required',
            'canPrepare':can_prepare,'canReorder':can_reorder,
            'perPlayerLayouts':bool((adapter=='ryujinx' and system=='switch') or
                                    (adapter=='eden' and system=='switch') or
                                    (adapter=='cemu' and system=='wiiu') or
                                    (adapter=='dolphin-emu' and system=='wii')),
            'canCustomize':bool(adapter in ('ryujinx','dolphin-emu','pcsx2','duckstation','retroarch','rpcs3','ppsspp','cemu','eden','azahar','melonDS')),
            'canTune':bool(adapter in ('ryujinx','rpcs3')),
            'layouts':layouts,'configuration':prepared,
            'note':note,'issues':issues[:8]}


def launch(db: Database, rom_id: str, bios_roots=(), home: Path | None = None, retroarch_saves: str = ''):
    entries=db.query('SELECT * FROM roms WHERE id=?',(rom_id,))
    if not entries: raise ValueError('ROM not found')
    entry=entries[0]
    path=Path(entry['path'])
    if not entry['present'] or not path.is_file(): raise FileNotFoundError('ROM file unavailable')
    try: link_recognised(list(bios_roots or ()))
    except OSError: pass
    ready=readiness(db,entry['system'],path,bios_roots)
    if not ready['launchable']: raise RuntimeError(ready['reason'])
    conf=emulator_choice(db,entry['system'],rom_id)
    if not conf: raise RuntimeError('Profil émulateur absent après readiness')
    args=json.loads(conf['args_json'])
    # {rom} explicit placeholder permits CLI-specific placement. Otherwise append ROM.
    adapter=_adapter_id(conf['executable'],args)
    # A second `flatpak run` cannot be tracked or stopped through ROMDeck's
    # transient unit and was observed to leave two live instances on the test machine.
    app_id=flatpak_app_id(conf['executable'],args)
    if app_id and flatpak_app_running(app_id):
        raise RuntimeError(f'{app_id} est déjà ouvert ; quitter l’émulateur avant de relancer un jeu')
    if adapter=='retroarch':
        system_args,sandbox_bios=_retroarch_system_arguments(db,bios_roots,retroarch_saves)
        system_args=merge_render_arguments(system_args,_render_arguments(db,entry['system']))
        system_args=[*system_args,*retroarch_subsystem_arguments(entry['system'],args)]
    elif adapter=='flycast':
        system_args,sandbox_bios=_flycast_system_arguments(bios_roots,path)
    elif adapter=='mame':
        system_args,sandbox_bios=[],_mame_bios_root(bios_roots)
    elif adapter=='xemu':
        # Same ROMDeck-owned config as the Steam launcher's xemu layer.
        config=xemu_launch_config(bios_roots,Path(home or Path.home()))
        ignored='-config_path' in args or '-config_path' in controller_launch_arguments(db,rom_id)
        system_args,sandbox_bios=(['-config_path',str(config)] if config and not ignored else []),None
    elif adapter=='amiberry':
        args=amiberry_game_model(args,path)
        system_args,sandbox_bios=amiberry_kickstart_arguments(bios_roots,args)
    elif adapter=='hatari' and user_tos_image(bios_roots) is not None:
        tos=user_tos_image(bios_roots);system_args,sandbox_bios=['--tos',str(tos)],tos.parent
    else:
        system_args,sandbox_bios=[],None
    extra=[*system_args,*controller_launch_arguments(db,rom_id)]
    content=path
    if needs_cpr(path,args):
        content=derived_cpr(path,db.path.parent,rom_id)
        ensure_cpr_core_options(Path(home or Path.home()),args,rom_id)
    elif needs_dol_padding(path,[conf['executable'],*args]):
        content=derived_padded_dol(path,db.path.parent,rom_id)
    else:
        try: ensure_atari800_basic_options(Path(home or Path.home()),args,path)
        except OSError: pass
    expanded=merge_launch_arguments(args,extra,str(content))
    if adapter=='vice': expanded=vice_cartridge_arguments(expanded,str(content))
    if adapter=='amiberry': expanded=amiberry_playlist_arguments(expanded,str(content))
    if adapter=='rpcs3': expanded=rpcs3_without_flatpak_warning(expanded)
    if adapter=='vita3k': expanded=vita3k_launch_arguments(expanded,str(content),Path(home or Path.home()))
    if adapter=='mame':
        expanded=mame_rompath_with_bios(expanded,sandbox_bios)
        devices=mame_device_sets(sandbox_bios,db.path.parent)
        if devices is not None and '-rompath' in expanded:
            index=expanded.index('-rompath')+1
            if index<len(expanded): expanded[index]=expanded[index]+';'+str(devices)
        expanded=oric_disk_arguments(expanded,str(content))
    expanded=mame_media_arguments(expanded,entry["system"],str(content))
    # Flathub emulator manifests intentionally expose little or none of $HOME.
    # Grant only the ROMDeck data and game directories read-only for this one
    # launch instead of creating a broad persistent Flatpak override.
    if Path(conf['executable']).name.lower()=='flatpak' and 'run' in expanded:
        run_index=expanded.index('run')
        roots=[]
        for candidate in (db.path.parent.resolve(),path.parent.resolve(),sandbox_bios):
            if candidate is None: continue
            if candidate not in roots: roots.append(candidate)
        writable={path.parent.resolve()} if game_directory_writable(app_id,path) else set()
        grants=[]
        for root in roots:
            grant=f'--filesystem={root}' if root in writable else f'--filesystem={root}:ro'
            if grant not in expanded: grants.append(grant)
        core_dir=core_system_write_dir(args,sandbox_bios) if adapter=='retroarch' else None
        if core_dir is not None and f'--filesystem={core_dir}' not in expanded:
            grants.append(f'--filesystem={core_dir}')
        saves=retroarch_save_dirs(retroarch_saves) if adapter=='retroarch' else None
        if saves is not None and saves[0].is_dir() and f'--filesystem={saves[0].parent}' not in expanded:
            grants.append(f'--filesystem={saves[0].parent}')
        # Flatpak moves the sandboxed process into its own user scope, so the
        # transient service may end while the game runs; liveness is read from
        # that scope (flatpak_app_running). The flag still binds the sandbox to
        # its launcher when Flatpak keeps it as parent.
        lifecycle=[] if '--die-with-parent' in expanded else ['--die-with-parent']
        expanded[run_index+1:run_index+1]=[*lifecycle,*grants]
    home=Path(home or Path.home()).resolve()
    environment=os.environ.copy();environment['HOME']=str(home)
    environment.update(controller_launch_environment(db,rom_id))
    if is_mgba_sdl(conf['executable']):
        environment['XDG_CONFIG_HOME']=str(ensure_mgba_config(db.path.parent))
    if is_lichii(conf['executable']):
        # Its own qt-config.ini: Lichii rewrote Eden's (test console, 30/11/2026). Keys and firmware stay shared.
        environment['XDG_CONFIG_HOME']=str(ensure_lichii_config(home))
    runtime=home/'.local/share/romdeck-runtime/dotnet'
    if _uses_local_dotnet(conf['executable']) and (runtime/'dotnet').is_file():
        environment.setdefault('DOTNET_ROOT',str(runtime));environment['PATH']=str(runtime)+os.pathsep+environment.get('PATH','')
    process_options={}
    try: home_info=home.stat()
    except OSError: home_info=None
    if home_info and home_info.st_uid and os.geteuid() in (0,home_info.st_uid):
        environment['USER']=environment['LOGNAME']=home.name
        runtime_dir=Path('/run/user')/str(home_info.st_uid)
        if runtime_dir.is_dir(): environment['XDG_RUNTIME_DIR']=str(runtime_dir)
        environment.update(_steam_session_environment(home_info.st_uid))
        if os.geteuid()==0:
            process_options={'user':home_info.st_uid,'group':home_info.st_gid}
            try:
                groups=sorted(set(os.getgrouplist(home.name,home_info.st_gid)))[:64]
            except (KeyError,OSError):
                groups=[]
            if groups: process_options['extra_groups']=groups
        systemd_result=_systemd_launch([conf['executable'],*expanded],environment,home,
                                       home_info.st_uid,home_info.st_gid,rom_id,app_id)
        if systemd_result:
            if app_id: systemd_result['runtimeTracking']='flatpak_scope'
            return {**systemd_result,'emulator':conf['executable']}
    proc=subprocess.Popen([conf['executable'],*expanded],stdin=subprocess.DEVNULL,
       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,
       cwd=str(home),env=environment,**process_options)
    return {'pid':proc.pid,'emulator':conf['executable']}
