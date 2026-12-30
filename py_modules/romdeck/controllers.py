"""Transactional, versioned controller preparation for verified emulators."""
from __future__ import annotations

from pathlib import Path
import ctypes
import hashlib
from itertools import islice
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import threading
import time
import zlib

from .database import Database
from .installer import within
from .runtime_process import flatpak_app_id, flatpak_app_running
from .bios import XEMU_FILES


_LOCK = threading.RLock()
_SUPPORTED = {'mesen': 'mesen-settings-v2', 'retroarch': 'retroarch-append-v2',
              'rpcs3': 'rpcs3-sdl-steam-v2', 'pcsx2': 'pcsx2-global-sdl-v5',
              'dolphin-emu': 'dolphin-profile-sdl-v8',
              'duckstation': 'duckstation-xdg-sdl-v3',
              'ryujinx': 'ryubing-sdl-v4',
              'ppsspp': 'ppsspp-controls-sdl-v2',
              'cemu': 'cemu-2.6-sdl-steam-v1',
              'eden': 'eden-sdl3-steam-v3',
              'melonDS': 'melonds-toml-sdl2-v1',
              'azahar': 'azahar-qt-sdl2-v1',
              'gopher64': 'gopher64-1.2-cli-sdl3-v1',
              'stella': 'stella-cli-controller-v1',
              'xemu': 'xemu-toml-autobind-v1',
              'punes': 'punes-input-guid-v1',
              'rmg': 'rmg-input-automatic-v2'}
_MESEN_LIMITS = {'nes': 4, 'snes': 5, 'sms': 2, 'pcengine': 5}
_PCSX2_PORT_ORDER = (0, 2, 3, 4, 1, 5, 6, 7)
_DUCKSTATION_MULTITAP_ORDER = (0, 2, 3, 4, 1, 5, 6, 7)
_STELLA_LAYOUTS = {
    'auto': ('Auto',4),
    'joystick': ('Joystick',2),
    'paddles': ('Paddles',4),
    'driving': ('Driving',2),
}


def _adapter_version(adapter: str, system: str) -> str:
    if adapter == 'retroarch' and system == 'x68000':
        return 'retroarch-px68k-content-remap-v6'
    return _SUPPORTED[adapter]


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            digest.update(chunk)
    return digest.hexdigest()


def _atomic_write(path: Path, payload: bytes, mode=0o600):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+'.romdeck-tmp')
    fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,mode)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(payload);stream.flush();os.fsync(stream.fileno())
        os.chmod(temporary,mode)
        os.replace(temporary,path)
    except BaseException:
        try: temporary.unlink()
        except OSError: pass
        raise


def _active(db: Database, rom_id: str):
    rows=db.query('SELECT * FROM controller_profiles WHERE rom_id=?',(rom_id,))
    return rows[0] if rows else None


def _running(executable: str, proc_root=Path('/proc'), args=None) -> bool:
    # `flatpak run` execs bwrap and moves the game into its own scope: the
    # live process never has /usr/bin/flatpak as exe.
    app_id=flatpak_app_id(executable,args)
    if app_id: return flatpak_app_running(app_id,proc_root)
    try: expected=Path(executable).resolve()
    except OSError: return False
    try: processes=list(Path(proc_root).glob('[0-9]*'))[:65536]
    except OSError: return False
    for process in processes:
        try:
            if (process/'exe').resolve()==expected: return True
        except OSError:
            continue
    return False


def _safe_target(path: Path, home: Path):
    path=Path(path)
    if path.is_symlink(): raise ValueError('La configuration émulateur est un lien symbolique')
    resolved=path.resolve()
    if not within(resolved,Path(home).resolve()):
        raise ValueError('La configuration émulateur est hors du dossier utilisateur')
    if not resolved.is_file(): raise ValueError('Configuration émulateur introuvable ; lancer une fois l’émulateur puis réessayer')
    info=resolved.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size>8*1024*1024:
        raise ValueError('Configuration émulateur invalide ou trop volumineuse')
    return resolved,stat.S_IMODE(info.st_mode)


def ensure_mesen_settings(home: Path) -> bool:
    """test machine, 01/12/2026: MesenCE never set up opens its first-run wizard (mouse/keyboard) instead of the game. An empty
    settings.json (« {} ») is enough for it to start the game with its defaults; ROMDeck's controller profile then adds
    the ports. Nothing is written when MesenCE or Mesen 2 already has settings. True when ROMDeck wrote it."""
    home=Path(home)
    if any(path.exists() or path.is_symlink() for path in (home/'.config/MesenCE/settings.json',home/'.config/Mesen2/settings.json')):
        return False
    folder=home/'.config/MesenCE'
    if (home/'.config').is_symlink() or folder.is_symlink(): return False
    _atomic_write(folder/'settings.json',b'{}',0o644)
    return True


def _mesen_target(home: Path) -> Path:
    candidates=(Path(home)/'.config/MesenCE/settings.json',Path(home)/'.config/Mesen2/settings.json')
    return next((path for path in candidates if path.is_file()),candidates[0])


def _gopher64_target(home: Path, args) -> Path:
    values={str(value) for value in (args or [])}
    if 'io.github.gopher64.gopher64' in values:
        return Path(home)/'.var/app/io.github.gopher64.gopher64/config/gopher64/config.json'
    return Path(home)/'.config/gopher64/config.json'


def _gopher64_command(executable: str, args) -> list[str]:
    values=[str(value) for value in (args or [])]
    if Path(executable).name=='flatpak':
        if 'io.github.gopher64.gopher64' not in values:
            raise ValueError('Le profil Flatpak Gopher64 exact est introuvable')
        # test console, 27/11/2026: SDL hides Steam's virtual pads (28de:11ff) from a process Steam did not start; Steam sets
        # this hint for its games, ROMDeck's backend must set it to see the pad the game will get (as for Eden, 22/11).
        return [str(executable),'run','--env=SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD=1','io.github.gopher64.gopher64']
    path=Path(executable)
    # test machine, 01/12/2026: ROMDeck's portable build starts through ~/Applications/Gopher64.AppDir/AppRun.
    portable=path.name=='AppRun' and path.parent.name.lower().startswith('gopher64')
    if not path.name.lower().startswith('gopher64') and not portable:
        raise ValueError('Exécutable Gopher64 non reconnu')
    return [str(executable)]


def _gopher64_run(command, arguments) -> subprocess.CompletedProcess:
    try:
        result=subprocess.run([*command,*arguments],stdin=subprocess.DEVNULL,
          stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=8,check=False,
          env={**os.environ,'SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD':'1'})
    except (OSError,subprocess.SubprocessError) as error:
        raise ValueError('La commande manettes Gopher64 a échoué') from error
    if len(result.stdout or '')+len(result.stderr or '')>65536:
        raise ValueError('La réponse manettes Gopher64 dépasse la limite')
    if result.returncode:
        raise ValueError('Gopher64 a refusé la préparation des manettes')
    return result


# VID/PID of devices SDL takes for a controller but that are none (the launcher hides the same ones from emulators).
NOT_CONTROLLERS = ('2e8a:00c0',)   # « Arduino RaspberryPi Pico » of the test console


def _evdev_gamepad(path: str, root: Path = Path('/sys/class/input')) -> bool:
    """Whether /dev/input/eventN is a gamepad: a south face button (BTN_SOUTH, 0x130) and not a listed non-controller.
    test console, 27/11/2026: Gopher64's « Controller 1 » was the console's « Arduino RaspberryPi Pico » (event3), and GoldenEye
    ignored the player's pad. Unknown when sysfs cannot tell (kept)."""
    name=Path(str(path)).name
    if not str(path).startswith('/dev/input/') or not re.fullmatch(r'event\d+',name): return True
    device=Path(root)/name/'device'
    try:
        ident=(device/'id/vendor').read_text().strip().lower()+':'+(device/'id/product').read_text().strip().lower()
        words=(device/'capabilities/key').read_text().split()
    except OSError:
        return True
    if ident in NOT_CONTROLLERS: return False
    try: bits=int(''.join(word.rjust(16,'0') for word in words),16)
    except ValueError: return True
    return bool(bits>>0x130 & 1)


def gopher64_assignment_sound(target, players: int) -> bool:
    """Whether the pads Gopher64 has for the first ``players`` ports are still plugged in and are gamepads. test console,
    27/11/2026: a profile made before alpha.403 kept the Pico board (event3) for player 1; saving the same profile
    again changed nothing and GoldenEye still ignored the pad. Unknown values (not a device path) count as sound."""
    try: assigned=json.loads(Path(target).read_text(encoding='utf-8'))['input']['controller_assignment'][:max(1,int(players))]
    except (OSError,ValueError,KeyError,IndexError,TypeError): return True
    steam_present=_steam_pads_present()
    for path in assigned:
        if not isinstance(path,str) or not path.startswith('/dev/input/'): continue
        if not Path(path).exists() or not _evdev_gamepad(path): return False
        # test console (alpha.404): the source pad, kept by Steam Input, while Steam gives the game its own virtual pad
        if steam_present and _evdev_steam_slot(path) is None: return False
    return True


def _steam_pads_present(root: Path = Path('/sys/class/input')) -> bool:
    try:
        for device in Path(root).glob('event*/device'):
            try:
                if (device/'id/vendor').read_text().strip().lower()+':'+(device/'id/product').read_text().strip().lower()==STEAM_VIRTUAL_PAD:
                    return True
            except OSError: continue
    except OSError: pass
    return False


LAST_GOPHER64_CHOICE = ''   # last trace of the choice, returned by the preparation
STEAM_VIRTUAL_PAD = '28de:11ff'   # Valve « Steam Virtual Gamepad », named « Microsoft X-Box 360 pad N »


def _evdev_steam_slot(path: str, root: Path = Path('/sys/class/input')):
    """The player slot N of a Steam virtual pad (« … pad N », 28de:11ff), None for any other device."""
    name=Path(str(path)).name
    if not re.fullmatch(r'event\d+',name): return None
    device=Path(root)/name/'device'
    try:
        ident=(device/'id/vendor').read_text().strip().lower()+':'+(device/'id/product').read_text().strip().lower()
        label=(device/'name').read_text().strip()
    except OSError:
        return None
    if ident!=STEAM_VIRTUAL_PAD: return None
    found=re.search(r'(\d+)$',label)
    return int(found.group(1)) if found else 0


def _gopher64_pads(command, target: Path, available) -> list[int]:
    """Gopher64's controller numbers for players 1, 2… Each listed device is assigned to port 1 once and checked
    (Gopher64 lists SDL names, which cannot tell a pad from a HID board). test console, 27/11/2026 (alpha.404): the source pad
    (event11) answered nothing in the game: under Steam Input, Steam keeps it and gives the game its virtual pad
    (28de:11ff, « … pad 0 »). Steam's virtual pads first, in their slot order; the other gamepads only without them."""
    steam,others,seen=[],[],[]
    for controller in sorted(available):
        _gopher64_run(command,['--assign-controller',str(controller),'--port','1'])
        try: path=json.loads(target.read_text(encoding='utf-8'))['input']['controller_assignment'][0]
        except (OSError,ValueError,KeyError,IndexError,TypeError): path=None
        if not isinstance(path,str) or not _evdev_gamepad(path): continue
        slot=_evdev_steam_slot(path)
        if slot is None: others.append(controller)
        else: steam.append((slot,controller))
        seen.append(f'{controller}={path}'+('' if slot is None else f'(steam {slot})'))
    chosen=[controller for _,controller in sorted(steam)] if steam else others
    # Kept in the plugin log for a check on the console (test console, 27/11/2026: the list Gopher64 gives was unknown).
    trace=f'gopher64 controllers: listed {sorted(available)}, gamepads {"; ".join(seen) or "none"}, chosen {chosen}'
    import logging
    logging.getLogger('romdeck').info(trace)
    global LAST_GOPHER64_CHOICE
    LAST_GOPHER64_CHOICE=trace
    return chosen


def _gopher64_prepare(target: Path, original: bytes, command, players: int, order) -> bytes:
    try: data=json.loads(original.decode('utf-8'))
    except (UnicodeError,json.JSONDecodeError) as error:
        raise ValueError('Configuration Gopher64 JSON illisible') from error
    section=data.get('input') if isinstance(data,dict) else None
    if (not isinstance(section,dict) or not isinstance(section.get('input_profiles'),dict)
            or 'default' not in section['input_profiles']
            or not isinstance(section.get('controller_assignment'),list)
            or len(section['controller_assignment'])!=4
            or not isinstance(section.get('controller_enabled'),list)
            or len(section['controller_enabled'])!=4
            or not isinstance(section.get('input_profile_binding'),list)
            or len(section['input_profile_binding'])!=4):
        raise ValueError('Schéma de configuration Gopher64 non reconnu')
    version=_gopher64_run(command,['--version']).stdout.strip()
    if not re.fullmatch(r'gopher64 v1\.2\.\d+(?:[-+][A-Za-z0-9._-]+)?',version):
        raise ValueError('La version Gopher64 installée n’est pas qualifiée pour cet écrivain')
    listed=_gopher64_run(command,['--list-controllers']).stdout.splitlines()
    available={int(match.group(1)) for line in listed
               if (match:=re.fullmatch(r'Controller ([1-9][0-9]*): (.{1,240})',line.strip()))
               and match.group(2).strip().lower()!='none'}
    try:
        pads=_gopher64_pads(command,target,available)
        if any(index>=len(pads) for index in order):
            raise ValueError('Toutes les manettes choisies doivent être connectées et visibles dans Gopher64')
        wanted=[pads[index] for index in order]
        for port,controller in enumerate(wanted,1):
            _gopher64_run(command,['--assign-controller',str(controller),'--port',str(port)])
        if target.is_symlink() or not target.is_file() or target.stat().st_size>8*1024*1024:
            raise ValueError('Configuration Gopher64 remplacée pendant la préparation')
        changed=target.read_bytes()
        current=json.loads(changed.decode('utf-8'))
        current_input=current.get('input') if isinstance(current,dict) else None
        assignments=current_input.get('controller_assignment') if isinstance(current_input,dict) else None
        if (not isinstance(assignments,list) or len(assignments)!=4
                or any(not isinstance(assignments[index],str) or not assignments[index]
                       for index in range(players))
                or len(set(assignments[:players]))!=players):
            raise ValueError('Gopher64 n’a pas confirmé les affectations SDL demandées')
        current_input['controller_enabled']=[index<players for index in range(4)]
        return (json.dumps(current,ensure_ascii=False,indent=2,separators=(',',': '))+'\n').encode('utf-8')
    except BaseException:
        _atomic_write(target,original,0o600)
        raise


# The NES pad mapping MesenCE 2.2.1 writes itself for the first SDL controller (read in EmuDeck's settings on the test machine,
# 01/12/2026): A east, B south, D-pad, Start. The next controller is 0x100 further.
MESEN_NES_PAD = {'A': 4097, 'B': 4096, 'Up': 4125, 'Down': 4124, 'Left': 4123, 'Right': 4122, 'Start': 4107,
                 'TurboA': 4151, 'TurboB': 4152}


def _mesen_nes_pad(port: dict, controller: int) -> None:
    """A MesenCE never set up has no pad mapping, and « AutoConfigureInput » alone left the game deaf (test machine): the port
    gets the first free mapping slot filled like MesenCE's own, unless one already binds a pad button."""
    slots=[port.get(f'Mapping{index}') for index in range(1,5)]
    if any(isinstance(slot,dict) and any(isinstance(value,int) and value>=4096 for value in slot.values()) for slot in slots):
        return
    target=next((f'Mapping{index}' for index,slot in enumerate(slots,1)
                 if not isinstance(slot,dict) or not any(isinstance(value,int) and value for value in slot.values())),None)
    if target is None: return
    mapping=port.get(target) if isinstance(port.get(target),dict) else {}
    mapping.update({key:value+0x100*controller for key,value in MESEN_NES_PAD.items()})
    port[target]=mapping


def _mesen_payload(original: bytes, system: str, players: int) -> bytes:
    if system not in _MESEN_LIMITS:
        raise ValueError('Écriture MesenCE non prise en charge pour cette console')
    bom=original.startswith(b'\xef\xbb\xbf')
    try: data=json.loads(original.decode('utf-8-sig'))
    except (UnicodeError,json.JSONDecodeError) as error:
        raise ValueError('Configuration MesenCE JSON illisible') from error
    if not isinstance(data,dict): raise ValueError('Configuration MesenCE JSON illisible')
    section_name={'nes':'Nes','snes':'Snes','sms':'Sms','pcengine':'PcEngine'}[system]
    # test machine, 01/12/2026: a MesenCE never set up has no section yet (ROMDeck's « {} », which skips its first-run wizard);
    # MesenCE completes what is missing with its defaults. A section or port of another shape is still refused.
    section=data.setdefault(section_name,{})
    if not isinstance(section,dict): raise ValueError(f'Schéma MesenCE {section_name} non reconnu')

    def require_ports(*keys):
        for key in keys:
            section.setdefault(key,{'Type':'None'})
            if not isinstance(section.get(key),dict) or 'Type' not in section[key]:
                raise ValueError('Schéma de ports MesenCE non reconnu')

    if system=='nes':
        require_ports('Port1','Port2')
        section['AutoConfigureInput']=True
        if players<=2:
            section['Port1']['Type']='NesController';section['Port2']['Type']='NesController'
            for index,key in enumerate(('Port1','Port2')[:players]): _mesen_nes_pad(section[key],index)
        else:
            require_ports('Port1A','Port1B','Port1C','Port1D')
            for key in ('Port1A','Port1B','Port1C','Port1D'):
                section[key]['Type']='NesController'
            section['Port1']['Type']='FourScore';section['Port2']['Type']='None'
    elif system=='snes':
        require_ports('Port1','Port2')
        section['Port1']['Type']='SnesController'
        if players<=2:
            section['Port2']['Type']='SnesController'
        else:
            keys=('Port2A','Port2B','Port2C','Port2D');require_ports(*keys)
            section['Port2']['Type']='Multitap'
            for index,key in enumerate(keys):
                section[key]['Type']='SnesController' if index<players-1 else 'None'
    elif system=='sms':
        require_ports('Port1','Port2')
        section['Port1']['Type']='SmsController';section['Port2']['Type']='SmsController'
    else:
        keys=('Port1A','Port1B','Port1C','Port1D','Port1E')
        require_ports('Port1',*keys)
        section['Port1']['Type']='PceTurboTap'
        for index,key in enumerate(keys):
            section[key]['Type']='PceController' if index<players else 'None'
    encoded=json.dumps(data,ensure_ascii=False,indent=2,separators=(',',': ')).encode('utf-8')+b'\n'
    return (b'\xef\xbb\xbf'+encoded) if bom else encoded


def _controller_order(players: int, order=None) -> list[int]:
    if order is None: return list(range(players))
    if not isinstance(order,(list,tuple)) or len(order)!=players:
        raise ValueError('L’affectation doit contenir exactement une manette par joueur')
    values=[]
    for value in order:
        if isinstance(value,bool): raise ValueError('Index de manette invalide')
        try: index=int(value)
        except (TypeError,ValueError) as error: raise ValueError('Index de manette invalide') from error
        if index<0 or index>15: raise ValueError('Index de manette hors limites')
        values.append(index)
    if len(set(values))!=len(values):
        raise ValueError('Une manette ne peut pas être affectée à deux joueurs')
    return values


def _stored_order(row) -> list[int]:
    try: values=json.loads(row.get('controller_order_json') or '[]')
    except (TypeError,json.JSONDecodeError): return list(range(int(row.get('players') or 0)))
    try: return _controller_order(int(row.get('players') or 0),values)
    except ValueError: return list(range(int(row.get('players') or 0)))


def _controller_layouts(players: int, layout='standard', layouts=None) -> list[str]:
    fallback=str(layout or 'standard')[:40]
    if layouts is None: return [fallback]*players
    if not isinstance(layouts,(list,tuple)) or len(layouts)!=players:
        raise ValueError('La disposition doit contenir exactement un type par joueur')
    result=[]
    for value in layouts:
        item=str(value or '')
        if not item or len(item)>40 or not re.fullmatch(r'[a-z0-9-]+',item):
            raise ValueError('Type de contrôleur joueur invalide')
        result.append(item)
    return result


def _stored_layouts(row) -> list[str]:
    players=max(0,int(row.get('players') or 0))
    try: values=json.loads(row.get('controller_layouts_json') or '[]')
    except (TypeError,json.JSONDecodeError): values=[]
    try: return _controller_layouts(players,row.get('controller_layout') or 'standard',values or None)
    except ValueError: return [str(row.get('controller_layout') or 'standard')]*players


def _mapping_order(value: str) -> tuple[str,str,str,str]:
    presets={'standard':('A','B','X','Y'),'swap-ab':('B','A','X','Y'),
             'swap-xy':('A','B','Y','X'),'swap-both':('B','A','Y','X')}
    value=str(value or 'standard')
    if value in presets: return presets[value]
    match=re.fullmatch(r'face:([ABXY]),([ABXY]),([ABXY]),([ABXY])',value)
    if not match or set(match.groups())!={'A','B','X','Y'}:
        raise ValueError('Personnalisation de boutons inconnue')
    return match.groups()


def _controller_mappings(players: int, mappings=None) -> list[str]:
    if mappings is None: return ['standard']*players
    if not isinstance(mappings,(list,tuple)) or len(mappings)!=players:
        raise ValueError('Le mapping doit contenir exactement un réglage par joueur')
    values=[str(value or 'standard') for value in mappings]
    for value in values: _mapping_order(value)
    return values


NINTENDO_ADAPTERS = ('eden','azahar','melonDS')


def nintendo_default_mappings(adapter: str, players, mappings, preference: str):
    """test console, 23/11/2026: the pad's A is the Switch's, 3DS's or DS's A unless the player chose otherwise. A game
    whose buttons are all « standard » (nothing swapped) gets the label layout when Settings asks for it; a player's
    own swap is kept as it is."""
    if adapter not in NINTENDO_ADAPTERS or preference!='label': return mappings
    try: count=max(1,min(16,int(players)))
    except (TypeError,ValueError): return mappings
    values=list(mappings) if isinstance(mappings,(list,tuple)) else ['standard']*count
    if len(values)!=count or any(str(value or 'standard')!='standard' for value in values): return mappings
    return ['swap-both']*count


def _stored_mappings(row) -> list[str]:
    players=max(0,int(row.get('players') or 0))
    try: values=json.loads(row.get('controller_mappings_json') or '[]')
    except (TypeError,json.JSONDecodeError): values=[]
    try: return _controller_mappings(players,values or None)
    except ValueError: return ['standard']*players


def _controller_tunings(players: int, tunings=None) -> list[dict]:
    if tunings is None: return [{'deadzone':10,'invertY':False,'rumble':False} for _ in range(players)]
    if not isinstance(tunings,(list,tuple)) or len(tunings)!=players:
        raise ValueError('Le réglage fin doit contenir exactement une entrée par joueur')
    result=[]
    for value in tunings:
        if not isinstance(value,dict): raise ValueError('Réglage fin de manette invalide')
        try: deadzone=int(value.get('deadzone',10))
        except (TypeError,ValueError) as error: raise ValueError('Zone morte invalide') from error
        if deadzone<0 or deadzone>40: raise ValueError('La zone morte doit être comprise entre 0 et 40 %')
        invert=value.get('invertY',False);rumble=value.get('rumble',False)
        if not isinstance(invert,bool) or not isinstance(rumble,bool):
            raise ValueError('Réglage booléen de manette invalide')
        result.append({'deadzone':deadzone,'invertY':invert,'rumble':rumble})
    return result


def _stored_tunings(row) -> list[dict]:
    players=max(0,int(row.get('players') or 0))
    try: values=json.loads(row.get('controller_tunings_json') or '[]')
    except (TypeError,json.JSONDecodeError): values=[]
    try: return _controller_tunings(players,values or None)
    except ValueError: return _controller_tunings(players)


def _mapped_bindings(bindings, mapping: str):
    order=_mapping_order(mapping)
    replacements={f'`Button {logical}`':f'`Button {physical}`'
                  for logical,physical in zip(('A','B','X','Y'),order)}
    return tuple((key,replacements.get(value,value)) for key,value in bindings)


def _mapped_sdl_bindings(bindings, mapping: str):
    """Map known SDL face names while preserving all non-face bindings."""
    order=_mapping_order(mapping)
    replacements={logical:physical for logical,physical in zip(('A','B','X','Y'),order)}
    replacements.update({f'Face{logical}':f'Face{physical}' for logical,physical in
                         zip(('South','East','West','North'),
                             tuple({'A':'South','B':'East','X':'West','Y':'North'}[item] for item in order))})
    return tuple((key,replacements.get(value,value)) for key,value in bindings)


def _retroarch_payload(players: int, order=None, system='', mappings=None) -> bytes:
    order=_controller_order(players,order)
    player_mappings=_controller_mappings(players,mappings)
    lines=['# Generated and owned by ROMDeck. The user retroarch.cfg is not modified.',
           'config_save_on_exit = "false"',f'input_max_users = "{players}"']
    lines.extend(f'input_player{player}_joypad_index = "{order[player-1]}"' for player in range(1,players+1))
    if system!='x68000':
        # RetroPad follows Nintendo face positions; SDL/Steam Input exposes
        # physical A/B/X/Y as indices 0/1/2/3.
        baseline={'A':1,'B':0,'X':3,'Y':2}
        for player,mapping in enumerate(player_mappings,1):
            faces={logical:baseline[source] for logical,source in zip(('A','B','X','Y'),_mapping_order(mapping))}
            lines.extend(f'input_player{player}_{logical.lower()}_btn = "{faces[logical]}"'
                         for logical in ('A','B','X','Y'))
    return ('\n'.join(lines)+'\n').encode('utf-8')


def _retroarch_core_path(args) -> Path | None:
    values=[str(value) for value in (args or [])]
    for index,value in enumerate(values):
        core=''
        if value in ('-L','--libretro') and index+1<len(values) and values[index+1].endswith('.so'):
            core=values[index+1]
        elif value.startswith('--libretro=') and value.endswith('.so'): core=value.partition('=')[2]
        if core:
            path=Path(core)
            if not path.is_symlink() and path.is_file() and os.access(path,os.R_OK):
                return path.resolve()
    return None


def _retroarch_core_verified(args) -> bool:
    return _retroarch_core_path(args) is not None


# Multiplayer adapters (22/11/2026, « 2 à 4 joueurs par console, en ligne aussi »): the plan announced up to eight
# players with Team Player/4-Way Play (Mega Drive) and five with the Super Multitap (SNES), yet nothing plugged the
# adapter in. RetroArch applies a controller subclass only from a game remap, as for PX68k above. Device ids are the
# cores' own: Genesis Plus GX RETRO_DEVICE_MDPAD_3B_TEAMPLAYER = SUBCLASS(JOYPAD, 5) = 1537 on port 1 (players 1-4),
# snes9x RETRO_DEVICE_JOYPAD_MULTITAP = (1 << 8) | JOYPAD = 257 on port 2 (players 2-5).
# v2 (22/11/2026): v1 wrote <config>/remaps, a folder RetroArch never reads; the game then saw no
# multitap at all (Mega Bomberman: green bomber echoing player 1, places 3 and 4 dead, two test consoles).
MULTITAP_VERSION='retroarch-multitap-remap-v2'
MULTITAP_VERSIONS=('retroarch-multitap-remap-v1',MULTITAP_VERSION)
_MULTITAP_CORES={
    'genesis_plus_gx_libretro':('Genesis Plus GX','input_libretro_device_p1','1537',('genesis','megadrive')),
    'snes9x_libretro':('Snes9x','input_libretro_device_p2','257',('snes',)),
}


def _multitap_plan(db: Database, rom_id: str, system: str, args, home: Path, players: int, game_max_players: int):
    """(remap target, payload) when this game needs the console's multiplayer adapter, else None.

    Decided by the game's capacity, not by the local controllers: in a network game both consoles must declare the
    same adapter, whatever each one brings."""
    if max(int(players or 0),int(game_max_players or 0))<=2: return None
    core=_retroarch_core_path(args)
    if core is None: return None
    entry=_MULTITAP_CORES.get(core.stem)
    if not entry or system not in entry[3] or core.parent.name!='cores': return None
    rows=db.query('SELECT path FROM roms WHERE id=?',(rom_id,))
    if not rows: return None
    rom=Path(rows[0]['path'])
    if rom.is_symlink() or not rom.is_file(): return None
    remaps=_retroarch_remap_directory(core.parent.parent,Path(home))
    if remaps is None or not within(remaps,Path(home).resolve()): return None
    target=(remaps/entry[0]/(rom.stem+'.rmp')).resolve()
    if not within(target,remaps): return None
    return target,f'{entry[1]} = "{entry[2]}"\n'.encode('utf-8')


def _multitap_remap_intact(remap: Path | None) -> bool:
    """ROMDeck's adapter line still holds. RetroArch rewrites a loaded game remap on exit when
    `remap_save_on_exit` is on (its default): 19 lines of its own defaults around ours, test machine
    22/11/2026. That is RetroArch keeping it, not the player changing it."""
    try:
        if remap is None or remap.is_symlink() or not remap.is_file() or remap.stat().st_size>64*1024: return False
        lines=[line for line in remap.read_text(encoding='utf-8',errors='replace').splitlines() if line.strip()]
    except OSError:
        return False
    if not all(re.fullmatch(r'[a-z0-9_]+ = "[^"]*"',line) for line in lines): return False
    adapters=[line for line in lines if re.fullmatch(r'input_libretro_device_p[12] = "(1537|257)"',line)]
    if len(adapters)!=1: return False
    key=adapters[0].split(' = ')[0]
    return sum(1 for line in lines if line.split(' = ')[0]==key)==1


def _retroarch_remap_directory(config_root: Path, home: Path) -> Path | None:
    """Where RetroArch reads game remaps: `input_remapping_directory` of its retroarch.cfg, else its
    default on Linux, <config>/config/remaps (frontend_unix: DEFAULT_DIR_MENU_CONFIG + "remaps")."""
    folder=None
    try:
        config=config_root/'retroarch.cfg'
        if config.is_file() and not config.is_symlink() and config.stat().st_size<=4*1024*1024:
            match=re.search(r'^input_remapping_directory\s*=\s*"([^"\n]*)"\s*$',
                            config.read_text(encoding='utf-8',errors='replace'),re.MULTILINE)
            value=match.group(1).strip() if match else ''
            if value and value!='default':
                folder=Path(str(home)+value[1:]) if value.startswith('~/') else Path(value)
                if not folder.is_absolute(): folder=None
    except OSError:
        folder=None
    try: return (folder or config_root/'config'/'remaps').resolve()
    except (OSError,RuntimeError): return None


def _multitap_remap_from(append_target: Path) -> Path | None:
    """The remap a multitap profile wrote, named in its own (ROMDeck-owned) append file."""
    try: text=append_target.read_text(encoding='utf-8')
    except (OSError,UnicodeError): return None
    match=re.search(r'^# romdeck-multitap-remap: (/[^\n]+)$',text,re.MULTILINE)
    return Path(match.group(1)) if match else None


def _px68k_option_target(db: Database, rom_id: str, args, home: Path) -> Path:
    rows=db.query('SELECT path FROM roms WHERE id=?',(rom_id,))
    core=_retroarch_core_path(args)
    if not rows or core is None:
        raise ValueError('Contenu ou core PX68k introuvable')
    rom=Path(rows[0]['path'])
    if rom.is_symlink() or not rom.is_file():
        raise ValueError('Contenu X68000 indisponible ou non fiable')
    if core.parent.name!='cores':
        raise ValueError('Emplacement de configuration PX68k non reconnu')
    config_root=(core.parent.parent/'config'/'PX68K').resolve()
    if not within(config_root,Path(home).resolve()):
        raise ValueError('Destination du profil PX68k hors du dossier utilisateur')
    target=(config_root/(rom.stem+'.opt')).resolve()
    if not within(target,config_root):
        raise ValueError('Destination du profil PX68k invalide')
    return target


def _px68k_option_payload(target: Path) -> bytes:
    base=target.parent/'PX68K.opt'
    if base.exists():
        if base.is_symlink() or not base.is_file() or base.stat().st_size>1024*1024:
            raise ValueError('Options PX68k globales non fiables')
        try: text=base.read_text(encoding='utf-8')
        except (OSError,UnicodeError) as error:
            raise ValueError('Options PX68k globales illisibles') from error
    else:
        text=''
    # Libretro names the south face button (Xbox/Steam A) ``RetroPad B``.
    # PX68k consequently exposes it as j2k_p1_b, even though the couch UI
    # labels the physical control A.
    replacement='px68k_j2k_p1_b = "space"'
    pattern=re.compile(r'^\s*px68k_j2k_p1_b\s*=.*$',re.MULTILINE)
    if pattern.search(text): text=pattern.sub(replacement,text,count=1)
    else: text=text.rstrip('\n')+('\n' if text else '')+replacement+'\n'
    if not text.endswith('\n'): text+='\n'
    return text.encode('utf-8')


def _px68k_remap_payload() -> bytes:
    # Controller subclasses are applied only after the core advertises them.
    # A game remap is loaded at that stage, unlike the initial append config.
    # RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_JOYPAD, 5) = 1537 (Joy2Key Remap).
    return b'input_libretro_device_p1 = "1537"\n'


_PX68K_RUNTIME_REMAP_DEFAULTS={
    'input_libretro_device_p1':'1537',
    'input_player1_analog_dpad_mode':'0',
    'input_remap_port_p1':'0',
    'input_turbo_allow_dpad':'false',
    'input_turbo_bind':'-1',
    'input_turbo_button':'0',
    'input_turbo_duty_cycle':'0',
    'input_turbo_enable':'true',
    'input_turbo_mode':'0',
    'input_turbo_period':'6',
}


def _px68k_remap_intact(payload: bytes) -> bool:
    """Accept our seed or RetroArch's deterministic expansion of that seed."""
    try: text=payload.decode('utf-8')
    except UnicodeError: return False
    values={}
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith('#'): continue
        match=re.fullmatch(r'([a-zA-Z0-9_]+)\s*=\s*"([^"\r\n]*)"',line)
        if not match or match.group(1) in values: return False
        values[match.group(1)]=match.group(2)
    return values=={'input_libretro_device_p1':'1537'} or values==_PX68K_RUNTIME_REMAP_DEFAULTS


def _px68k_remap_target(option_target: Path) -> Path:
    # RetroArch loads game remaps from
    # $input_remapping_directory/$CORE_NAME/$CONTENT_STEM.rmp.  PX68K's
    # per-game options live in config/PX68K, while the default remap root is
    # config/remaps, so the two files deliberately do not share a directory.
    config_root=option_target.parent.parent
    target=(config_root/'remaps'/'PX68K'/(option_target.stem+'.rmp')).resolve()
    if not within(target,(config_root/'remaps').resolve()):
        raise ValueError('Destination du remap PX68k invalide')
    return target


def _px68k_append_target(row) -> Path | None:
    try: values=json.loads(row.get('launch_args_json') or '[]')
    except (TypeError,json.JSONDecodeError): return None
    if not isinstance(values,list): return None
    for index,value in enumerate(values[:-1]):
        if value=='--appendconfig' and isinstance(values[index+1],str):
            return Path(values[index+1])
    return None


def _rpcs3_payload(players: int, order=None, mappings=None, tunings=None) -> bytes:
    """Minimal RPCS3 profile: handler defaults provide the actual SDL mapping.

    Steam Input exposes stable, numbered virtual gamepads to the Steam shortcut.
    Inactive PS3 ports remain Null and no global RPCS3 profile is modified.
    """
    order=_controller_order(players,order)
    player_mappings=_controller_mappings(players,mappings)
    player_tunings=_controller_tunings(players,tunings)
    lines=['# Generated and owned by ROMDeck. Launch through the linked Steam shortcut.']
    for player in range(1,8):
        lines.append(f'Player {player} Input:')
        if player<=players:
            lines.extend(('  Handler: SDL',f'  Device: "Steam Virtual Gamepad {order[player-1]+1}"'))
            logical_order=_mapping_order(player_mappings[player-1])
            faces={logical:source for logical,source in zip(('A','B','X','Y'),logical_order)}
            tuning=player_tunings[player-1];deadzone=round(tuning['deadzone']*32767/100)
            up,down=('LS Y+','LS Y-') if tuning['invertY'] else ('LS Y-','LS Y+')
            rup,rdown=('RS Y+','RS Y-') if tuning['invertY'] else ('RS Y-','RS Y+')
            lines.extend(('  Config:',f'    Cross: {faces["A"]}',f'    Circle: {faces["B"]}',
                          f'    Square: {faces["X"]}',f'    Triangle: {faces["Y"]}',
                          f'    Left Stick Up: {up}',f'    Left Stick Down: {down}',
                          f'    Right Stick Up: {rup}',f'    Right Stick Down: {rdown}',
                          f'    Left Stick Deadzone: {deadzone}',f'    Right Stick Deadzone: {deadzone}',
                          f'    Large Vibration Motor Multiplier: {100 if tuning["rumble"] else 0}',
                          f'    Small Vibration Motor Multiplier: {100 if tuning["rumble"] else 0}'))
        else:
            lines.extend(('  Handler: "Null"','  Device: "Null"'))
    return ('\n'.join(lines)+'\n').encode('utf-8')


def _rpcs3_profile_target(home: Path, rom_id: str, players: int, args) -> tuple[Path,str]:
    name=f'ROMDeck-{rom_id[:12]}-{players}p'
    values={str(value) for value in (args or [])}
    root=(Path(home)/'.var/app/net.rpcs3.RPCS3/config/rpcs3/input_configs/global'
          if 'net.rpcs3.RPCS3' in values else
          Path(home)/'.config/rpcs3/input_configs/global')
    target=(root/(name+'.yml')).resolve()
    if not within(target,Path(home).resolve()):
        raise ValueError('Destination du profil RPCS3 hors du dossier utilisateur')
    return target,name


def _pcsx2_payload(players: int, order=None, mappings=None, pause_menu: bool = True) -> bytes:
    """PCSX2 controller sections using its documented SDL binding names.

    PCSX2 numbers the physical ports as Pad1/Pad2, followed by the extra three
    multitap slots for port 1 (Pad3..Pad5) and port 2 (Pad6..Pad8).  Its own UI
    presents them in the logical order below, which keeps SDL-0..SDL-7 aligned
    with player order rather than internal section order.
    """
    order=_controller_order(players,order)
    player_mappings=_controller_mappings(players,mappings)
    active={section:order[player] for player,section in enumerate(_PCSX2_PORT_ORDER[:players])}
    lines=['; Controller sections generated transactionally by ROMDeck.',
           '[UI]','SetupWizardIncomplete = false','','[InputSources]','SDL = true','','[Pad]',
           f'MultitapPort1 = {"true" if players>2 else "false"}',
           f'MultitapPort2 = {"true" if players>5 else "false"}','']
    if pause_menu:
        # v5 (30/11/2026): PCSX2's pause menu only had Escape on a keyboard. Player 1's Select + R3 opens it,
        # EmuDeck's own binding (its PCSX2.ini gives Select + Start to ShutdownVM, so that chord would quit);
        # « A & B » is a chord in pcsx2/Input/InputManager.cpp. The key is owned and restored like the pads.
        lines.extend(('[Hotkeys]',f'OpenPauseMenu = SDL-{order[0]}/Back & SDL-{order[0]}/RightStick',''))
    bindings=(('Up','DPadUp'),('Right','DPadRight'),('Down','DPadDown'),('Left','DPadLeft'),
              ('Triangle','FaceNorth'),('Circle','FaceEast'),
              ('Cross','FaceSouth'),('Square','FaceWest'),
              ('Select','Back'),('Start','Start'),('L1','LeftShoulder'),
              ('L2','+LeftTrigger'),('R1','RightShoulder'),('R2','+RightTrigger'),
              ('L3','LeftStick'),('R3','RightStick'),('LUp','-LeftY'),
              ('LRight','+LeftX'),('LDown','+LeftY'),('LLeft','-LeftX'),
              ('RUp','-RightY'),('RRight','+RightX'),('RDown','+RightY'),
              ('RLeft','-RightX'),('LargeMotor','LargeMotor'),('SmallMotor','SmallMotor'))
    for section in range(8):
        lines.append(f'[Pad{section+1}]')
        player=active.get(section)
        if player is None:
            lines.extend(('Type = None',''))
            continue
        lines.append('Type = DualShock2')
        lines.extend(f'{key} = SDL-{player}/{value}'
                     for key,value in _mapped_sdl_bindings(bindings,player_mappings[_PCSX2_PORT_ORDER.index(section)]))
        lines.append('')
    return ('\n'.join(lines)+'\n').encode('utf-8')


def _merge_ini_keys(original: bytes, layer: bytes) -> bytes:
    """Merge only keys present in ``layer`` while preserving unrelated INI data."""
    try:
        source=original.decode('utf-8-sig').splitlines()
        updates=layer.decode('utf-8').splitlines()
    except UnicodeError as error:
        raise ValueError('Configuration PCSX2 illisible') from error
    wanted={};section=None
    for line in updates:
        match=re.match(r'^\[([^]]+)\]\s*$',line.strip())
        if match:
            section=match.group(1);wanted.setdefault(section,{})
        elif section and '=' in line and not line.lstrip().startswith((';','#')):
            key,value=line.split('=',1);wanted[section][key.strip()]=value.strip()
    output=[];seen_sections=set();seen_keys={name:set() for name in wanted};section=None
    def finish(name):
        if name in wanted:
            for key,value in wanted[name].items():
                if key not in seen_keys[name]: output.append(f'{key} = {value}')
            seen_sections.add(name)
    for line in source:
        match=re.match(r'^\[([^]]+)\]\s*$',line.strip())
        if match:
            finish(section);section=match.group(1);output.append(line);continue
        if section in wanted and '=' in line and not line.lstrip().startswith((';','#')):
            key=line.split('=',1)[0].strip()
            if key in wanted[section]:
                output.append(f'{key} = {wanted[section][key]}');seen_keys[section].add(key);continue
        output.append(line)
    finish(section)
    for name,values in wanted.items():
        if name in seen_sections: continue
        if output and output[-1]!='': output.append('')
        output.append(f'[{name}]')
        output.extend(f'{key} = {value}' for key,value in values.items())
    return ('\n'.join(output).rstrip()+'\n').encode('utf-8')


def _ini_key_map(payload: bytes):
    try: lines=payload.decode('utf-8-sig').splitlines()
    except UnicodeError as error: raise ValueError('Configuration PCSX2 illisible') from error
    result={};section=None
    for line in lines:
        match=re.match(r'^\[([^]]+)\]\s*$',line.strip())
        if match: section=match.group(1);result.setdefault(section,{})
        elif section and '=' in line and not line.lstrip().startswith((';','#')):
            key,value=line.split('=',1);result[section][key.strip()]=value.strip()
    return result


def _pcsx2_owned_matches(current: bytes, expected: bytes, template: bytes) -> bool:
    actual_map=_ini_key_map(current);expected_map=_ini_key_map(expected)
    for section,keys in _ini_key_map(template).items():
        for key in keys:
            if actual_map.get(section,{}).get(key)!=expected_map.get(section,{}).get(key): return False
    return True


# Keys an emulator rewrites on its own (test machine, 21/11/2026, Eden, two players): Steam removes its virtual
# pads when the game quits, before Eden saves, and Eden writes « player_1_connected=false ». That one value
# blocked every later launch (« profil modifié ») and made re-preparing and restoring impossible.
# Eden also rewrites every « \default » flag on exit: true whenever the value equals its default (connection,
# type, vibration…), so the flags ROMDeck cleared come back (test machine, 21/11/2026, v3). They are put back too.
_VOLATILE_KEY = re.compile(r'player_\d+_connected|player_\d+_\w+\\default')


def _heal_volatile_keys(current: bytes, expected: bytes, template: bytes) -> bytes | None:
    """`current` with ROMDeck's value put back on the volatile keys, when only those drifted; else None."""
    actual_map=_ini_key_map(current);expected_map=_ini_key_map(expected);changes={}
    for section,keys in _ini_key_map(template).items():
        for key in keys:
            want=expected_map.get(section,{}).get(key);have=actual_map.get(section,{}).get(key)
            if have==want: continue
            if not _VOLATILE_KEY.fullmatch(key) or want is None or have is None: return None
            changes.setdefault(section,{})[key]=want
    if not changes: return None
    lines=current.decode('utf-8-sig').splitlines(keepends=True);section=None;out=[]
    for line in lines:
        match=re.match(r'^\[([^]]+)\]\s*$',line.strip())
        if match: section=match.group(1)
        elif section in changes and '=' in line and not line.lstrip().startswith((';','#')):
            key=line.split('=',1)[0].strip()
            if key in changes[section]:
                ending='\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
                line=f'{key}={changes[section][key]}{ending}'
        out.append(line)
    return ''.join(out).encode('utf-8')


def heal_volatile(row, target: Path) -> bool:
    """Put back the volatile keys of a prepared owned-key profile; True when the file was rewritten."""
    try:
        if row['adapter'] not in _OWNED_KEY_ADAPTERS or not target.is_file() or target.is_symlink(): return False
        backup=Path(row['backup_path']);expected=backup.with_name(backup.name+'.expected')
        if not expected.is_file(): return False
        expected_payload=expected.read_bytes()
        if _sha256_bytes(expected_payload)!=row['after_sha256']: return False
        healed=_heal_volatile_keys(target.read_bytes(),expected_payload,_owned_template(row))
        if healed is None: return False
        _atomic_write(target,healed,stat.S_IMODE(target.stat().st_mode))
        return True
    except (OSError,ValueError,TypeError,KeyError):
        return False


def _restore_ini_keys(current: bytes, backup: bytes, template: bytes) -> bytes:
    """Restore ROMDeck-owned PCSX2 keys, preserving runtime changes elsewhere."""
    source=current.decode('utf-8-sig').splitlines();original=_ini_key_map(backup)
    # The backup's own lines, as written (test console, 22/11/2026: Eden writes « key=value »; restoring as « key = value »
    # did not give the file back byte for byte).
    raw={};raw_section=None
    for backup_line in backup.decode('utf-8-sig').splitlines():
        match=re.match(r'^\[([^]]+)\]\s*$',backup_line.strip())
        if match: raw_section=match.group(1);continue
        if raw_section and '=' in backup_line and not backup_line.lstrip().startswith((';','#')):
            raw.setdefault(raw_section,{}).setdefault(backup_line.split('=',1)[0].strip(),backup_line)
    line_of=lambda name,key:raw.get(name,{}).get(key) or f'{key} = {original[name][key]}'
    owned=_ini_key_map(template);output=[];section=None;seen={name:set() for name in owned}
    def finish(name):
        if name not in owned: return
        for key in owned[name]:
            if key not in seen[name] and key in original.get(name,{}):
                output.append(line_of(name,key))
    for line in source:
        match=re.match(r'^\[([^]]+)\]\s*$',line.strip())
        if match:
            finish(section);section=match.group(1);output.append(line);continue
        if section in owned and '=' in line and not line.lstrip().startswith((';','#')):
            key=line.split('=',1)[0].strip()
            if key in owned[section]:
                seen[section].add(key)
                if key in original.get(section,{}): output.append(line_of(section,key))
                continue
        output.append(line)
    finish(section)
    existing=set(_ini_key_map(current))
    for name in owned:
        if name in existing or not original.get(name): continue
        if output and output[-1]!='': output.append('')
        output.append(f'[{name}]')
        output.extend(line_of(name,key) for key in original[name] if key in owned[name])
    return ('\n'.join(output).rstrip()+'\n').encode('utf-8')


def _pcsx2_target(home: Path, args) -> Path:
    values={str(value) for value in (args or [])}
    if 'net.pcsx2.PCSX2' in values:
        return Path(home)/'.var/app/net.pcsx2.PCSX2/config/PCSX2/inis/PCSX2.ini'
    return Path(home)/'.config/PCSX2/inis/PCSX2.ini'


def ensure_pcsx2_settings(home: Path, args, bios_roots=()) -> bool:
    """test machine, 01/12/2026 (a machine without EmuDeck, simulated): a PCSX2 never set up opened « Welcome to PCSX2! », a
    wizard for the mouse, had no BIOS, and « Configurer les manettes » refused (« Configuration introuvable »). When this
    copy has no PCSX2.ini at all, ROMDeck writes a small one: wizard done, no update check at start (ROMDeck updates
    its emulators) and ROMDeck's BIOS folder, where the player's PS2 BIOS is imported. PCSX2 fills in the rest; an
    existing file is never touched. True when ROMDeck wrote it."""
    target=_pcsx2_target(home,args)
    home=Path(home)
    parent=home
    for part in target.relative_to(home).parts[:-1]:
        parent=parent/part
        if parent.is_symlink(): return False
    if target.exists() or target.is_symlink(): return False
    from .system_asset_adapters import _ps2_valid
    folder=None
    for value in list(bios_roots or ())[:16]:
        root=Path(str(value)).expanduser()
        if not root.is_absolute() or not root.is_dir() or root.is_symlink(): continue
        try:
            if any(item.is_file() and not item.is_symlink() and _ps2_valid(item) for item in sorted(root.iterdir())[:256]):
                folder=root;break
        except OSError:
            continue
        if folder is None and not any(char in str(root) for char in '\0\n\r'): folder=folder or root
    # SettingsVersion: without it PCSX2 says « Settings failed to load, or are the incorrect version » (test machine).
    lines=['[UI]','SettingsVersion = 1','SetupWizardIncomplete = false','','[AutoUpdater]','CheckAtStartup = false','']
    if folder is not None: lines+=['[Folders]',f'Bios = {folder}','']
    target.parent.mkdir(parents=True,exist_ok=True)
    _atomic_write(target,('\n'.join(lines)+'\n').encode('utf-8'),0o644)
    return True


def _ppsspp_target(home: Path, args) -> Path:
    """Return PPSSPP's documented controls.ini without guessing a data root."""
    values={str(value) for value in (args or [])}
    if 'org.ppsspp.PPSSPP' in values:
        return Path(home)/'.var/app/org.ppsspp.PPSSPP/config/ppsspp/PSP/SYSTEM/controls.ini'
    return Path(home)/'.config/ppsspp/PSP/SYSTEM/controls.ini'


PPSSPP_PAD_DEVICES=(10,11,12,13)


def _ppsspp_payload(mapping: str, devices=PPSSPP_PAD_DEVICES) -> bytes:
    """SDL pad bindings used by PPSSPP's current Linux input backend.

    PPSSPP numbers SDL joysticks 10, 11, 12… in the order SDL opens them, and that order is not the player's: on
    the test console (21/11/2026) an « Arduino RaspberryPi Pico » was device 10 and Steam's pad 11, so a profile bound to
    10 alone left the game deaf. The PSP has one player: every pad slot gets the same bindings (a key lists several,
    comma-separated, as PPSSPP writes them itself).
    """
    physical={'A':'189','B':'190','X':'191','Y':'188'}
    faces={logical:physical[source] for logical,source in
           zip(('A','B','X','Y'),_mapping_order(mapping))}
    keys=(('Up','19'),('Down','20'),('Left','21'),('Right','22'),
          ('Cross',faces['A']),('Circle',faces['B']),('Square',faces['X']),('Triangle',faces['Y']),
          ('Start','197'),('Select','196'),('L','193'),('R','192'),
          ('An.Up','4003'),('An.Down','4002'),('An.Left','4001'),('An.Right','4000'))
    lines=['; Controller mapping managed transactionally by ROMDeck.','[ControlMapping]']
    lines.extend(f'{key} = '+','.join(f'{device}-{code}' for device in devices) for key,code in keys)
    return ('\n'.join(lines)+'\n').encode('utf-8')


_CEMU_STEAM_GUID='030079f6de280000ff11000001000000'


CEMU_FIRST_RUN_SETTINGS=b'<?xml version="1.0" encoding="UTF-8"?>\n<content>\n</content>\n'


def _cemu_root(home: Path, args) -> Path:
    values={str(value) for value in (args or [])}
    if 'info.cemu.Cemu' in values:
        return Path(home)/'.var/app/info.cemu.Cemu/config/Cemu/controllerProfiles'
    return Path(home)/'.config/Cemu/controllerProfiles'


def _cemu_payload(player: int, device: int, layout: str, mapping: str) -> bytes:
    kind={'wiiu-gamepad':'Wii U GamePad','wiiu-pro':'Wii U Pro Controller'}[layout]
    order=_mapping_order(mapping)
    # Cemu's Wii U face mappings are Nintendo-positioned. SDL button numbers
    # are semantic A/B/X/Y = 0/1/2/3.
    physical={'A':0,'B':1,'X':2,'Y':3}
    faces={logical:physical[source] for logical,source in zip(('A','B','X','Y'),order)}
    fixed=((5,9),(6,10),(7,42),(8,43),(9,6),(10,4),(11,11),(12,12),(13,13),
           (14,14),(15,7),(16,8),(17,45),(18,39),(19,44),(20,38),
           (21,47),(22,41),(23,46),(24,40))
    entries=[(1,faces['A']),(2,faces['B']),(3,faces['X']),(4,faces['Y']),*fixed]
    lines=['<?xml version="1.0" encoding="UTF-8"?>','<emulated_controller>',
           f'  <type>{kind}</type>',f'  <profile>ROMDeck Player {player+1}</profile>',
           '  <controller>','    <api>SDLController</api>',
           f'    <uuid>{device}_{_CEMU_STEAM_GUID}</uuid>',
           f'    <display_name>Steam Virtual Gamepad {device+1}</display_name>',
           '    <rumble>1</rumble>','    <axis><deadzone>0.25</deadzone><range>1</range></axis>',
           '    <rotation><deadzone>0.25</deadzone><range>1</range></rotation>',
           '    <trigger><deadzone>0.25</deadzone><range>1</range></trigger>','    <mappings>']
    lines.extend(f'      <entry><mapping>{logical}</mapping><button>{button}</button></entry>'
                 for logical,button in entries)
    lines.extend(('    </mappings>','  </controller>','</emulated_controller>'))
    return ('\n'.join(lines)+'\n').encode('utf-8')


def _cemu_expected(row) -> list[tuple[Path,bytes]]:
    target=Path(row['target_path']);players=int(row['players']);order=_stored_order(row)
    layouts=_stored_layouts(row);mappings=_stored_mappings(row)
    return [(target.with_name(f'controller{player}.xml'),
             _cemu_payload(player,order[player],layouts[player],mappings[player]))
            for player in range(players)]


def _eden_target(home: Path, args) -> Path:
    return Path(home)/'.config/eden/qt-config.ini'


# Eden (a yuzu fork) clears the name CRC, bytes 2-3, of every SDL GUID before matching, and
# reads raw joystick buttons, hats and axes (input_common/drivers/sdl_driver.cpp, GetGUID and
# SDL_EVENT_JOYSTICK_BUTTON_*). Adapter v1 used Cemu's Steam GUID, CRC included, and SDL
# gamepad button numbers: on the test machine (18/11/2026) SDL3 sees « Xbox 360 Controller » 045e:028e,
# no Steam virtual pad, and Balatro ignored every press. v2 binds the GUIDs detected at
# preparation (Steam virtual pads first when present: Steam hides the physical ones from
# the game) and the X-Box 360 raw layout.
_EDEN_STEAM_GUID='03000000'+_CEMU_STEAM_GUID[8:]
_EDEN_BUTTONS={'l':4,'r':5,'minus':6,'plus':7,'home':8,'lstick':9,'rstick':10}
_EDEN_HAT={'dup':'up','ddown':'down','dleft':'left','dright':'right'}


EDEN_ROOM_KEYS = ('ip','port','nickname')


def default_route_interface(proc_root=Path('/proc')) -> str:
    """Name of the interface of the default route (/proc/net/route), '' when unknown."""
    try: rows=(Path(proc_root)/'net'/'route').read_text(encoding='ascii',errors='replace').splitlines()[1:]
    except OSError: return ''
    for row in rows:
        fields=row.split()
        if len(fields)>2 and fields[1]=='00000000' and re.fullmatch(r'[A-Za-z0-9._-]{1,15}',fields[0]):
            return fields[0]
    return ''


def _ini_section_set(lines: list[str], section: str, values: dict) -> list[str]:
    """`key=value` and `key\\default=false` in one Qt ini section, other lines untouched."""
    try: start=next(i for i,line in enumerate(lines) if line.strip()==f'[{section}]')
    except StopIteration:
        lines=[*lines,'',f'[{section}]'];start=len(lines)-1
    end=next((i for i in range(start+1,len(lines)) if lines[i].startswith('[')),len(lines))
    wanted={key:value for key,value in values.items()}
    wanted.update({f'{key}\\default':'false' for key in values})
    body=[line for line in lines[start+1:end] if line.split('=',1)[0].strip() not in wanted]
    insert=len(body)
    while insert and not body[insert-1].strip(): insert-=1
    body[insert:insert]=[f'{key}={value}' for key,value in wanted.items()]
    return [*lines[:start+1],*body,*lines[end:]]


ROOM_FIELDS_SUFFIX='.romdeck-room.json'


def _ini_section_bounds(lines: list[str], section: str):
    start=next((i for i,line in enumerate(lines) if line.strip()==f'[{section}]'),None)
    if start is None: return None
    return start,next((i for i in range(start+1,len(lines)) if lines[i].startswith('[')),len(lines))


def _ini_get(lines: list[str], section: str, key: str):
    bounds=_ini_section_bounds(lines,section)
    if bounds is None: return None
    for line in lines[bounds[0]+1:bounds[1]]:
        name,sep,value=line.partition('=')
        if sep and name.strip()==key: return value.strip()
    return None


def _ini_put(lines: list[str], section: str, key: str, value) -> list[str]:
    """One raw `key=value` (no « \\default » companion); None removes the key."""
    bounds=_ini_section_bounds(lines,section)
    if bounds is None:
        return lines if value is None else [*lines,'',f'[{section}]',f'{key}={value}']
    start,end=bounds
    body=[line for line in lines[start+1:end] if line.partition('=')[0].strip()!=key]
    if value is not None:
        insert=len(body)
        while insert and not body[insert-1].strip(): insert-=1
        body.insert(insert,f'{key}={value}')
    return [*lines[:start+1],*body,*lines[end:]]


def _remember_room_fields(target: Path, lines: list[str], sections: dict) -> None:
    """test console, 23/11/2026: the room's address stayed in the player's own qt-config.ini after the game. The values
    ROMDeck is about to replace are kept once beside it (the first session's, a later one only updates what was written);
    restore_room_fields puts them back when the emulator is closed."""
    record=Path(str(target)+ROOM_FIELDS_SUFFIX)
    try: data=json.loads(record.read_text(encoding='utf-8')) if record.is_file() else None
    except (OSError,ValueError): data=None
    if not isinstance(data,dict) or data.get('version')!=1:
        data={'version':1,'before':{},'written':{}}
    for section,values in sections.items():
        before=data['before'].setdefault(section,{});written=data['written'].setdefault(section,{})
        for key,value in values.items():
            for name,wanted in ((key,str(value)),(key+'\\default','false')):
                if name not in before: before[name]=_ini_get(lines,section,name)
                written[name]=wanted
    _atomic_write(record,(json.dumps(data,ensure_ascii=False,sort_keys=True)+'\n').encode('utf-8'),0o600)


GAMEDIRS_PREFIX='Paths\\gamedirs\\'
EDEN_VIRTUAL_GAMEDIRS=('SDMC','UserNAND','SysNAND')


def _gamedirs_block(lines: list[str]) -> list[tuple[str,str]]:
    bounds=_ini_section_bounds(lines,'UI')
    if bounds is None: return []
    found=[]
    for line in lines[bounds[0]+1:bounds[1]]:
        name,sep,value=line.partition('=')
        if sep and name.strip().startswith(GAMEDIRS_PREFIX): found.append((name.strip(),value.strip()))
    return found


def _set_gamedirs_block(lines: list[str], block: list[tuple[str,str]]) -> list[str]:
    for name,_value in _gamedirs_block(lines): lines=_ini_put(lines,'UI',name,None)
    for name,value in block: lines=_ini_put(lines,'UI',name,value)
    return lines


def _gamedir_paths(block) -> list[str]:
    return [value for name,value in block if re.fullmatch(r'Paths\\gamedirs\\\d+\\path',name)]


def eden_hide_gamedirs(target: Path, lines: list[str]) -> list[str]:
    """test console, 23/11/2026 (Mario Kart 8 Deluxe): Eden lists every game folder of its
    settings and applies the update files it finds there, here a 3.0.5 left in the player's folder on top of the 4.0.1 in
    its NAND; the network race broke. For a network session Eden keeps only its NAND and SD entries; the game is launched
    by its path, so nothing is missing. The author's list is kept beside (same record as the room fields) and put back
    when Eden is closed. No file is moved."""
    block=_gamedirs_block(lines)
    paths=_gamedir_paths(block)
    if not any(path not in EDEN_VIRTUAL_GAMEDIRS for path in paths): return lines
    kept=[];number=0
    for index in sorted({int(re.match(r'Paths\\gamedirs\\(\d+)\\',name).group(1)) for name,_v in block
                         if re.match(r'Paths\\gamedirs\\\d+\\',name)}):
        entry=[(name,value) for name,value in block if name.startswith(f'{GAMEDIRS_PREFIX}{index}\\')]
        if dict(entry).get(f'{GAMEDIRS_PREFIX}{index}\\path') not in EDEN_VIRTUAL_GAMEDIRS: continue
        number+=1
        kept.extend((name.replace(f'{GAMEDIRS_PREFIX}{index}\\',f'{GAMEDIRS_PREFIX}{number}\\',1),value) for name,value in entry)
    kept.append((f'{GAMEDIRS_PREFIX}size',str(number)))
    record=Path(str(target)+ROOM_FIELDS_SUFFIX)
    try: data=json.loads(record.read_text(encoding='utf-8')) if record.is_file() else {'version':1,'before':{},'written':{}}
    except (OSError,ValueError): data={'version':1,'before':{},'written':{}}
    if not isinstance(data,dict) or data.get('version')!=1: data={'version':1,'before':{},'written':{}}
    data.setdefault('gamedirs_before',[list(item) for item in block])
    data['gamedirs_written']=_gamedir_paths(kept)
    _atomic_write(record,(json.dumps(data,ensure_ascii=False,sort_keys=True)+'\n').encode('utf-8'),0o600)
    return _set_gamedirs_block(lines,kept)


def room_fields_pending(home: Path) -> bool:
    home=Path(home)
    return any(Path(str(target)+ROOM_FIELDS_SUFFIX).is_file()
               for target in (_eden_target(home,()),*(home/relative for relative in AZAHAR_CONFIGS)))


def restore_room_fields(home: Path) -> int:
    """Put back the room fields ROMDeck wrote in Eden's and Azahar's qt-config.ini (address, port, nickname, Eden's
    network), only where the file still holds ROMDeck's value: a value the player changed since is kept. Call it once the
    emulator is closed, since it rewrites its file when it quits. Returns how many files were restored."""
    home=Path(home);restored=0
    for target in {_eden_target(home,()),*(home/relative for relative in AZAHAR_CONFIGS)}:
        record=Path(str(target)+ROOM_FIELDS_SUFFIX)
        if not record.is_file(): continue
        try: data=json.loads(record.read_text(encoding='utf-8'))
        except (OSError,ValueError): data=None
        if (not isinstance(data,dict) or data.get('version')!=1 or target.is_symlink() or not target.is_file()
                or target.stat().st_size>8*1024*1024):
            record.unlink(missing_ok=True);continue
        lines=target.read_text(encoding='utf-8',errors='replace').splitlines();changed=False
        before_dirs=data.get('gamedirs_before')
        if isinstance(before_dirs,list) and _gamedir_paths(_gamedirs_block(lines))==data.get('gamedirs_written'):
            lines=_set_gamedirs_block(lines,[(str(name),str(value)) for name,value in before_dirs]);changed=True
        for section,values in (data.get('written') or {}).items():
            for name,wanted in values.items():
                if _ini_get(lines,section,name)!=wanted: continue
                lines=_ini_put(lines,section,name,(data.get('before') or {}).get(section,{}).get(name));changed=True
        if changed:
            _atomic_write(target,('\n'.join(lines)+'\n').encode('utf-8'),stat.S_IMODE(target.stat().st_mode));restored+=1
        record.unlink(missing_ok=True)
    return restored


EDEN_DEFAULT_PROFILE_NAMES=('Eden','yuzu')
EDEN_PROFILES=('.local/share/eden/nand/system/save/8000000000000010/su/avators/profiles.dat',
               '.var/app/dev.eden_emu.eden/data/eden/nand/system/save/8000000000000010/su/avators/profiles.dat')


def eden_profile_name(path: Path, wanted: str) -> str:
    """The Switch user name in Eden's profile save, which the game shows to the others (Mario Kart 8 Deluxe, test machine ↔
    test console, 23/11/2026: both players were « Eden »). Replaced by `wanted` only while it is still Eden's default; a name the
    player chose is kept, the original kept once beside it. Layout: 0x10 bytes, then 8 users of 0xC8 bytes (UUID, UUID,
    timestamp, then the 0x20-byte name at 0x28). Returns the name in effect, '' when absent or not understood."""
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=0x10+8*0xC8: return ''
    data=bytearray(path.read_bytes())
    at=0x10
    if not any(data[at:at+16]): return ''
    current=bytes(data[at+0x28:at+0x48]).split(b'\x00',1)[0].decode('utf-8','replace')
    name=re.sub(r'[^A-Za-z0-9 _.-]','',str(wanted or ''))[:24].strip()
    if current not in EDEN_DEFAULT_PROFILE_NAMES or len(name)<2 or name==current: return current
    backup=path.with_name(path.name+'.romdeck-backup')
    if not backup.exists(): _atomic_write(backup,bytes(data),stat.S_IMODE(path.stat().st_mode))
    encoded=name.encode('utf-8')[:0x20];data[at+0x28:at+0x48]=encoded+b'\x00'*(0x20-len(encoded))
    _atomic_write(path,bytes(data),stat.S_IMODE(path.stat().st_mode))
    return name


def eden_room_prefill(home: Path, ip: str, port: int, nickname: str, proc_root=Path('/proc')) -> bool:
    """Fill Eden's « Direct Connect to Room » fields (qt-config.ini [UI] Multiplayer\\ip/port/nickname).

    Eden has no command line to join a room from its Qt window (eden-cli -m stops at « Could not access
    RoomMember » in nightly 1848b23121 and v0.2.1, two test consoles, 22/11/2026): ROMDeck opens the
    dialog (Ctrl+C) and connects for the player (eden_join), the fields being already there.

    The room's local wireless also needs Eden's network: Eden starts in airplane mode with no network
    interface, and Trine 4's « Multiplayer » then did nothing (test machine, 22/11/2026). For a room the
    player opens or joins, [Services] airplane_mode is turned off and network_interface set to the
    interface of the default route. Nothing is written when Eden has no configuration yet."""
    target=_eden_target(home,())
    if target.is_symlink() or not target.is_file() or target.stat().st_size>8*1024*1024: return False
    if not re.fullmatch(r'[0-9.]{7,15}',str(ip)) or not 1024<=int(port)<=65535: return False
    nickname=re.sub(r'[^A-Za-z0-9 _.-]','',str(nickname or ''))[:20] or 'ROMDeck'
    values={'Multiplayer\\ip':str(ip),'Multiplayer\\port':str(int(port)),'Multiplayer\\nickname':nickname}
    network={'airplane_mode':'false'}
    interface=default_route_interface(proc_root)
    if interface: network['network_interface']=interface
    original=target.read_text(encoding='utf-8',errors='replace').splitlines()
    _remember_room_fields(target,original,{'UI':values,'Services':network})
    lines=eden_hide_gamedirs(target,_ini_section_set(_ini_section_set(original,'UI',values),'Services',network))
    _atomic_write(target,('\n'.join(lines)+'\n').encode('utf-8'),stat.S_IMODE(target.stat().st_mode))
    # the game shows the Switch user's name to the others: the player's network name instead of « Eden »
    for relative in EDEN_PROFILES:
        try: eden_profile_name(Path(home)/relative,nickname)
        except OSError: pass
    return True


EDEN_FLATPAK_APP = re.compile(r'[A-Za-z][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){2,}')
EDEN_BAN_LIST = 'eden-room-bans.txt'


def eden_ban_list(home: Path, executable: str, args, data_dir: Path) -> str:
    """An (empty) ban list file for Eden's room (console review, 12/12/2026, point 20: « Ban list file not set! » at every
    room). The room reads it at start and writes it back on exit, so it must be writable by Eden: inside the app's own
    folder for a Flatpak, ROMDeck's netplay data otherwise. '' when it cannot be made."""
    exe=Path(str(executable))
    if exe.name=='flatpak':
        app=next((str(value) for value in list(args or []) if EDEN_FLATPAK_APP.fullmatch(str(value))),'')
        if not app: return ''
        folder=Path(home)/'.var/app'/app/'data'
        if not folder.is_dir(): return ''
    else:
        folder=Path(data_dir)
    path=folder/EDEN_BAN_LIST
    try:
        if path.is_symlink(): return ''
        folder.mkdir(parents=True,exist_ok=True)
        if not path.exists(): path.touch(mode=0o600)
    except OSError:
        return ''
    return str(path)


def eden_room_command(executable: str, args, name: str, port: int, title: str, title_id: str, ban_list: str = '') -> list[str]:
    """Eden's own room server (the Qt binary with --room), for the game's room on the host."""
    exe=Path(str(executable))
    if exe.name=='AppRun' and (exe.parent/'bin'/'eden').is_file(): base=[str(exe.parent/'bin'/'eden')]
    elif exe.name=='flatpak':
        prefix=[]
        for value in list(args or []):
            if str(value).startswith('-') or '{rom' in str(value): break
            prefix.append(str(value))
        base=[str(exe),*prefix]
    else: base=[str(exe)]
    return [*base,'--room','-n',re.sub(r'[^A-Za-z0-9 _.-]','',name)[:40] or 'ROMDeck','-p',str(int(port)),'-m','8',
            '-g',re.sub(r'[\x00-\x1f]','',title)[:80] or 'Switch','-i',title_id if re.fullmatch(r'[0-9A-Fa-f]{16}',title_id) else '0100000000000000',
            *(['-b',ban_list] if ban_list else [])]


AZAHAR_CONFIGS=('.var/app/org.azahar_emu.Azahar/config/azahar-emu/qt-config.ini','.config/azahar-emu/qt-config.ini')
# Azahar's default « Direct Connect to Room » shortcut is « Ctrl+Shift », with no key (sources, 22/11/2026): unusable.
AZAHAR_DIRECT_CONNECT_KEYS='Ctrl+J'


# Azahar 2126.2 enters a room under the emulated 3DS's own user name (system save « config », block 0x000A0000, 10 UTF-16
# characters), not under [UI] Multiplayer\\nickname: two fresh profiles are both « AZAHAR », and the room refuses the second
# one (« Username is already in use », two test consoles, 23/11/2026).
AZAHAR_CFG=('nand/data/00000000000000000000000000000000/sysdata/00010017/00000000/config')
AZAHAR_DATA={'.var/app/org.azahar_emu.Azahar/config/azahar-emu/qt-config.ini':'.var/app/org.azahar_emu.Azahar/data/azahar-emu',
             '.config/azahar-emu/qt-config.ini':'.local/share/azahar-emu'}
AZAHAR_DEFAULT_USERNAME='AZAHAR'


def azahar_console_name(path: Path, wanted: str) -> str:
    """The 3DS user name in Azahar's system save; replaced by `wanted` only while it is still the default « AZAHAR »
    (a name the player chose is kept), the original kept once beside it (« config.romdeck-backup »). Returns the
    name in effect, '' when the save is absent or not understood."""
    import struct
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size>1024*1024: return ''
    data=bytearray(path.read_bytes())
    if len(data)<4: return ''
    count,_=struct.unpack_from('<HH',data,0)
    for index in range(min(count,1024)):
        at=4+index*12
        if at+12>len(data): return ''
        block,offset,size,_flags=struct.unpack_from('<IIHH',data,at)
        if block!=0x000A0000: continue
        if size!=28 or offset+28>len(data): return ''
        current=bytes(data[offset:offset+28]).decode('utf-16-le','replace').split('\x00',1)[0]
        name=re.sub(r'[^A-Za-z0-9 _.-]','',str(wanted or ''))[:10].strip()
        if current!=AZAHAR_DEFAULT_USERNAME or len(name)<2 or name==current: return current
        backup=path.with_name(path.name+'.romdeck-backup')
        if not backup.exists(): _atomic_write(backup,bytes(data),stat.S_IMODE(path.stat().st_mode))
        encoded=name.encode('utf-16-le');data[offset:offset+28]=encoded+b'\x00'*(28-len(encoded))
        _atomic_write(path,bytes(data),stat.S_IMODE(path.stat().st_mode))
        return name
    return ''


def azahar_room_prefill(home: Path, ip: str, port: int, nickname: str = '') -> bool:
    """Azahar's « Direct Connect to Room » address, port and nickname ([UI] Multiplayer\\ip/port/nickname), and a
    working shortcut to open it (Ctrl+J) that ROMDeck presses once the game runs. The dialog refuses a nickname shorter
    than four characters and sends nothing (test console, 23/11/2026: a fresh Flatpak profile had none, « pas de réponse du
    salon »): the player's Steam name, else « ROMDeck ». Nothing is written when Azahar has no configuration yet."""
    home=Path(home)
    target=next((home/relative for relative in AZAHAR_CONFIGS if (home/relative).is_file()),None)
    if target is None or target.is_symlink() or target.stat().st_size>8*1024*1024: return False
    if not re.fullmatch(r'[0-9.]{7,15}',str(ip)) or not 1024<=int(port)<=65535: return False
    import unicodedata
    nick=re.sub(r'[^A-Za-z0-9 _.-]','',unicodedata.normalize('NFKD',str(nickname or '')).encode('ascii','ignore').decode('ascii')).strip()[:20]
    if len(nick)<4: nick='ROMDeck'
    values={'Multiplayer\\ip':str(ip),'Multiplayer\\port':str(int(port)),'Multiplayer\\nickname':nick,
            'Shortcuts\\Main%20Window\\Multiplayer%20Direct%20Connect%20to%20Room\\KeySeq':AZAHAR_DIRECT_CONNECT_KEYS}
    original=target.read_text(encoding='utf-8',errors='replace').splitlines()
    _remember_room_fields(target,original,{'UI':values})
    lines=_ini_section_set(original,'UI',values)
    _atomic_write(target,('\n'.join(lines)+'\n').encode('utf-8'),stat.S_IMODE(target.stat().st_mode))
    relative=next((key for key in AZAHAR_DATA if home/key==target),'')
    if relative:
        try: azahar_console_name(home/AZAHAR_DATA[relative]/AZAHAR_CFG,nick)
        except OSError: pass
    return True


def azahar_room_command(executable: str, args, name: str, port: int, title: str) -> list[str]:
    """Azahar's own room server (azahar-room) for the game's room on the host; --preferred-app is required."""
    exe=Path(str(executable))
    room_name=re.sub(r'[^A-Za-z0-9 _.-]','',name)[:40] or 'ROMDeck'
    app=re.sub(r'[\x00-\x1f]','',title)[:80] or '3DS'
    tail=['--room-name',room_name,'--port',str(int(port)),'--max_members','8','--preferred-app',app]
    if exe.name=='flatpak':
        app_id=next((str(value) for value in list(args or []) if re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){2,}',str(value))),
                    'org.azahar_emu.Azahar')
        return [str(exe),'run','--command=azahar-room',app_id,*tail]
    room=exe.parent/'azahar-room'
    return [str(room) if room.is_file() else str(exe),*([] if room.is_file() else ['--room']),*tail]


def _eden_guid(ryubing_id: str) -> str:
    """SDL GUID as Eden stores it (CRC cleared) from the System.Guid form of _sdl2_guid."""
    match=re.fullmatch(r'\d+-([0-9a-f]{8})-([0-9a-f]{4})-([0-9a-f]{4})-([0-9a-f]{4})-([0-9a-f]{12})',str(ryubing_id or ''))
    if not match: raise ValueError('Identifiant de manette SDL invalide')
    d1,d2,d3,d4,d5=match.groups()
    swap=lambda value:bytes.fromhex(value)[::-1].hex()
    raw=swap(d1)+swap(d2)+swap(d3)+d4+d5
    return raw[:4]+'0000'+raw[8:]


def _eden_devices() -> list[tuple[str,int]]:
    """(guid, port) per pad, in SDL order; Steam virtual pads only when Steam provides them.
    test machine, 21/11/2026: with Xbox pads Steam Input stays out of the way (no virtual pad while the
    game runs), so the game sees the pads themselves."""
    pads=_sdl2_gamepads(steam_virtual=True)
    steam=[pad for pad in pads if '-28de-' in pad['id'] and '-ff11-' in pad['id']]
    devices=[];seen={}
    for pad in (steam or pads):
        guid=_eden_guid(pad['id']);port=seen.get(guid,0);seen[guid]=port+1
        devices.append((guid,port))
    return devices


def _eden_param(device: tuple[str,int], **values) -> str:
    guid,port=device
    fields=['engine:sdl',*(f'{key}:{value}' for key,value in values.items()),
            f'port:{port}',f'guid:{guid}']
    return '"'+','.join(fields)+'"'


# melonDS and Azahar read the pad through SDL2's raw joystick API (melonDS
# EmuInstanceInput.cpp joystickButtonDown, Azahar input_common/sdl/sdl_impl.cpp). The
# Steam / X-Box 360 pad reports, in evdev order: A 0, B 1, X 2, Y 3, LB 4, RB 5, Back 6,
# Start 7, Guide 8; axes left 0/1, LT 2, right 3/4, RT 5; the D-pad as hat 0 (test machine,
# 17/11/2026). Their defaults bind nothing (melonDS: -1) or the keyboard (Azahar), so a
# game started from Steam ignored the pad. Nintendo buttons are mapped by position.
_MELONDS_TARGETS = ('.var/app/net.kuribo64.melonDS/config/melonDS/melonDS.toml','.config/melonDS/melonDS.toml')
_AZAHAR_TARGETS = ('.var/app/org.azahar_emu.Azahar/config/azahar-emu/qt-config.ini','.config/azahar-emu/qt-config.ini')


def _first_existing(home: Path, relatives, args, flatpak_id: str) -> Path:
    """The settings file of the copy that launches the game: the Flatpak's, or the native one (an AppImage, ROMDeck's
    portable build). test machine, 01/12/2026: a portable Azahar without settings yet got its profile written into the
    Flatpak's file, which it never reads; the controller did nothing."""
    values={str(value) for value in (args or [])}
    return Path(home)/(relatives[0] if flatpak_id in values else relatives[-1])


def _face_buttons(mapping='standard') -> dict:
    """SDL button of each Nintendo face button: by position (A east, B south, X north, Y west), then the player's
    « Configurer les joueurs » swap. test console, Star Rush, 23/11/2026: Azahar and melonDS ignored the swap, so a player
    who asked for A on the south button still had to press east to confirm."""
    baseline={'A':1,'B':0,'X':3,'Y':2}
    return {logical:baseline[source] for logical,source in zip(('A','B','X','Y'),_mapping_order(mapping))}


def _melonds_payload(device: int, mapping='standard') -> bytes:
    hat=lambda direction:0x100|direction
    faces=_face_buttons(mapping)
    joystick=(('A',faces['A']),('B',faces['B']),('X',faces['X']),('Y',faces['Y']),('L',4),('R',5),('Select',6),('Start',7),
              ('Up',hat(0x1)),('Right',hat(0x2)),('Down',hat(0x4)),('Left',hat(0x8)))
    lines=['[Instance0]',f'JoystickID = {int(device)}','','[Instance0.Joystick]',
           *(f'{key} = {value}' for key,value in joystick)]
    return ('\n'.join(lines)+'\n').encode('utf-8')


def _azahar_payload(device: int, mapping='standard') -> bytes:
    sdl=lambda **values:'"'+','.join(f'{key}:{value}' for key,value in
                                     sorted({**values,'engine':'sdl','guid':'0','port':int(device)}.items()))+'"'
    faces=_face_buttons(mapping)
    buttons=(('button_a',sdl(button=faces['A'])),('button_b',sdl(button=faces['B'])),('button_x',sdl(button=faces['X'])),
             ('button_y',sdl(button=faces['Y'])),('button_l',sdl(button=4)),('button_r',sdl(button=5)),
             ('button_select',sdl(button=6)),('button_start',sdl(button=7)),
             ('button_up',sdl(hat=0,direction='up')),('button_down',sdl(hat=0,direction='down')),
             ('button_left',sdl(hat=0,direction='left')),('button_right',sdl(hat=0,direction='right')),
             ('button_zl',sdl(axis=2,direction='+',threshold='0.5')),
             ('button_zr',sdl(axis=5,direction='+',threshold='0.5')),
             ('circle_pad',sdl(axis_x=0,axis_y=1,deadzone='0.100000')),
             ('c_stick',sdl(axis_x=3,axis_y=4,deadzone='0.100000')))
    lines=['[Controls]','profile = 0']
    for key,value in buttons:
        # A setting whose « \default » flag is true is read as its default (Citra ReadSetting).
        lines.extend((f'profiles\\1\\{key} = {value}',f'profiles\\1\\{key}\\default = false'))
    return ('\n'.join(lines)+'\n').encode('utf-8')


# puNES (test machine, 01/12/2026, portable 0.111): « P1J GUID=NULL », player 1 on the keyboard only. puNES reads evdev itself
# and names a pad by its own GUID (src/core/jstick.c js_guid_create, Linux): eight 16-bit words from the input device's
# bustype, vendor, product and version, its « uniq » XORed over bytes 4 to 15. It takes the first pad with that GUID,
# with its own default buttons for it (jsc/<GUID>.jsc, written by puNES). ROMDeck only names the pad of each port.
_PUNES_TARGETS = ('.var/app/io.github.punesemu.puNES/config/puNES/input.cfg','.config/puNES/input.cfg')


def _punes_guid(device: Path) -> str | None:
    """puNES's GUID of an input device (/sys/class/input/eventN/device); None without vendor and product."""
    try:
        bustype,vendor,product,version=(int((Path(device)/'id'/key).read_text().strip(),16)
                                        for key in ('bustype','vendor','product','version'))
    except (OSError,ValueError):
        return None
    if not vendor or not product: return None
    try: uniq=(Path(device)/'uniq').read_text().rstrip('\n').encode('utf-8')[:63]
    except (OSError,UnicodeError): uniq=b''
    words=(bustype-500,-100,vendor,vendor-200,product,product-300,version,version-400)
    raw=bytearray(b''.join((word&0xFFFF).to_bytes(2,'little') for word in words))
    for index,byte in enumerate(uniq): raw[4+index%12]^=byte
    return '{%04X%04X-%04X-%04X-%04X-%04X%04X%04X}'%tuple(int.from_bytes(raw[i:i+2],'little') for i in range(0,16,2))


def _punes_pads(root: Path = Path('/sys/class/input')) -> list[str]:
    """puNES GUIDs of the gamepads for players 1, 2…: Steam's virtual pads first, in their slot order (under Steam Input
    the game must read Steam's pad, test console alpha.404 with Gopher64), the other gamepads by event number without them."""
    steam,others=[],[]
    try: events=list(Path(root).glob('event*'))
    except OSError: return []
    for event in sorted(events,key=lambda path:int(path.name[5:]) if path.name[5:].isdigit() else 1<<30):
        path='/dev/input/'+event.name
        if not (event/'device'/'capabilities'/'key').is_file() or not _evdev_gamepad(path,root): continue
        guid=_punes_guid(event/'device')
        if not guid: continue
        slot=_evdev_steam_slot(path,root)
        if slot is None: others.append(guid)
        else: steam.append((slot,guid))
    return [guid for _,guid in sorted(steam)] if steam else others


def _punes_template(players: int) -> bytes:
    """Keys ROMDeck owns in puNES's input.cfg: the joystick of each prepared port."""
    return ''.join(f'[port {port}]\nP{port}J GUID=NULL\n' for port in range(1,int(players)+1)).encode('utf-8')


def _punes_merge(original: bytes, guids) -> bytes:
    layer=''.join(f'[port {port}]\nP{port}J GUID={guid}\n' for port,guid in enumerate(guids,1)).encode('utf-8')
    # puNES writes « key=value »: its form is kept (restoring puts the original lines back as they were).
    return re.sub(rb'(?m)^(P[1-4]J GUID) = ',rb'\1=',_merge_ini_keys(original,layer))


# RMG (test machine, 01/12/2026, portable RMG): without « Input Plugin Profile 0 » GoldenEye said « No controller in controller
# socket 1 ». RMG-Input (Source/RMG-Input/main.cpp, common.hpp) opens, for DeviceType 2 « Automatic », the N-th SDL
# gamepad for port N, so no device id is needed; UseProfile is emptied or a user profile would replace the section.
# Buttons are EmuDeck's « steamdeck » profile (InputType 0 = SDL gamepad button, 1 = gamepad axis, ExtraData 1 = +),
# Select + Start quits like EmuDeck's.
_RMG_TARGETS = ('.var/app/com.github.Rosalie241.RMG/config/RMG/mupen64plus.cfg','.config/RMG/mupen64plus.cfg')
_RMG_BUTTONS = (('A','0','a','0','0'),('B','0','x','2','0'),('Start','0','start','6','0'),
                ('DpadUp','0','dpup','11','0'),('DpadDown','0','dpdown','12','0'),
                ('DpadLeft','0','dpleft','13','0'),('DpadRight','0','dpright','14','0'),
                ('CButtonUp','1','righty-','3','0'),('CButtonDown','1','righty+','3','1'),
                ('CButtonLeft','1','rightx-','2','0'),('CButtonRight','1','rightx+','2','1'),
                ('LeftTrigger','0','leftshoulder','9','0'),('RightTrigger','0','rightshoulder','10','0'),
                ('ZTrigger','1','lefttrigger+','4','1'),
                ('AnalogStickUp','1','lefty-','1','0'),('AnalogStickDown','1','lefty+','1','1'),
                ('AnalogStickLeft','1','leftx-','0','0'),('AnalogStickRight','1','leftx+','0','1'),
                ('Hotkey_Shutdown','0;0','back;start','4;6','0;0'))


def _rmg_payload(players: int) -> bytes:
    lines=[]
    for port in range(int(players)):
        # v2 (test console, 02/12/2026): without « Sensitivity » RMG-Input reads 0 and multiplies the stick by it (GetKeys):
        # the stick did nothing. EmuDeck's profile sets 100 and a deadzone of 9.
        lines.extend((f"[Rosalie's Mupen GUI - Input Plugin Profile {port}]",'PluggedIn = True','DeviceType = 2',
                      'DeviceName = "Automatic"','UseProfile = ""','Deadzone = 9','Sensitivity = 100'))
        for key,kind,name,data,extra in _RMG_BUTTONS:
            lines.extend((f'{key}_InputType = "{kind}"',f'{key}_Name = "{name}"',f'{key}_Data = "{data}"',
                          f'{key}_ExtraData = "{extra}"'))
        lines.append('')
    return ('\n'.join(lines)+'\n').encode('utf-8')


def _eden_payload(players: int, order=None, layouts=None, mappings=None, devices=None, default_flags=True) -> bytes:
    order=_controller_order(players,order);layouts=_controller_layouts(players,'switch-pro',layouts)
    mappings=_controller_mappings(players,mappings)
    baseline={'A':1,'B':0,'X':3,'Y':2}
    lines=['; Eden SDL3 controller keys managed transactionally by ROMDeck.','[Controls]']
    for player in range(10):
        active=player<players;lines.append(f'player_{player}_connected = {str(active).lower()}')
        if not active: continue
        index=order[player]
        device=devices[index] if devices and index<len(devices) else (_EDEN_STEAM_GUID,index)
        kind=0 if layouts[player]=='switch-pro' else 1
        lines.extend((f'player_{player}_type = {kind}',
                      f'player_{player}_vibration_enabled = true',
                      f'player_{player}_vibration_strength = 100'))
        faces={logical:baseline[source] for logical,source in
               zip(('a','b','x','y'),_mapping_order(mappings[player]))}
        for logical in ('a','b','x','y'):
            lines.append(f'player_{player}_button_{logical} = '+_eden_param(device,button=faces[logical]))
        for name,button in _EDEN_BUTTONS.items():
            lines.append(f'player_{player}_button_{name} = '+_eden_param(device,button=button))
        for name,direction in _EDEN_HAT.items():
            lines.append(f'player_{player}_button_{name} = '+_eden_param(device,hat=0,direction=direction))
        lines.append(f'player_{player}_button_zl = '+_eden_param(device,axis=2,threshold='0.5',invert='+'))
        lines.append(f'player_{player}_button_zr = '+_eden_param(device,axis=5,threshold='0.5',invert='+'))
        lines.append(f'player_{player}_lstick = '+_eden_param(
            device,axis_x=0,axis_y=1,deadzone='0.150000',range='1.000000'))
        lines.append(f'player_{player}_rstick = '+_eden_param(
            device,axis_x=3,axis_y=4,deadzone='0.150000',range='1.000000'))
    if default_flags:
        # test machine, 21/11/2026 (Mario Strikers, player 2 never joined): Eden reads a key whose « \default » flag is
        # true as its default value, whatever is written (as Azahar does). A fresh qt-config.ini has
        # « player_1_connected\default=true », and player 2's default is « not connected ». v3 clears the flag
        # of every key it sets.
        flagged=[]
        for line in lines:
            if line.startswith('player_') and ' = ' in line:
                key=line.split(' = ',1)[0];flagged.extend((line,f'{key}\\default = false'))
            else: flagged.append(line)
        lines=flagged
    return ('\n'.join(lines)+'\n').encode('utf-8')


def _duckstation_language(home: Path) -> str:
    from .steam_language import duckstation_language
    return duckstation_language(home)


def _duckstation_payload(players: int, home: Path, bios_roots=(), order=None, mappings=None,
                         pause_menu: bool = True) -> bytes:
    """Isolated DuckStation settings using its official SDL binding schema.

    Dynamic user data stays in DuckStation's normal shared data directory, so
    memory cards and save states remain available across ROMDeck profiles. Only
    settings are isolated through XDG_CONFIG_HOME at launch time.
    """
    shared=(Path(home)/'.local/share/duckstation').resolve()
    bios=next((Path(value).resolve() for value in bios_roots
               if value and Path(value).is_absolute()),shared/'bios')
    controller_order=_controller_order(players,order)
    player_mappings=_controller_mappings(players,mappings)
    port_order=(0,1) if players<=2 else _DUCKSTATION_MULTITAP_ORDER
    active={section:controller_order[player] for player,section in enumerate(port_order[:players])}
    multitap='Disabled' if players<=2 else 'Port1Only' if players<=5 else 'BothPorts'
    bindings=(('Up','DPadUp'),('Right','DPadRight'),('Down','DPadDown'),('Left','DPadLeft'),
              ('Triangle','Y'),('Circle','B'),('Cross','A'),('Square','X'),
              ('Select','Back'),('Start','Start'),('Analog','Guide'),
              ('L1','LeftShoulder'),('L2','+LeftTrigger'),('R1','RightShoulder'),
              ('R2','+RightTrigger'),('L3','LeftStick'),('R3','RightStick'),
              ('LUp','-LeftY'),('LRight','+LeftX'),('LDown','+LeftY'),('LLeft','-LeftX'),
              ('RUp','-RightY'),('RRight','+RightX'),('RDown','+RightY'),('RLeft','-RightX'),
              ('LargeMotor','LargeMotor'),('SmallMotor','SmallMotor'))
    lines=['; Generated and owned by ROMDeck. User DuckStation settings are not modified.',
           # Current DuckStation reads [Main] (test machine, 16/11/2026: the setup wizard opened
           # instead of the game with [Interface] only); older builds read [Interface].
           # test machine, 01/12/2026: run from its AppImage (the only way current builds start), DuckStation asks « create a
           # launcher shortcut? » with the mouse unless [Main] NoDesktopFile is set (its CheckDesktopFile()).
           '[Main]','SetupWizardIncomplete = false','NoDesktopFile = true',
           # 30/12/2026 (field report, Steam in French): DuckStation's menus in Steam's language (Latin alphabets only).
           *((f'Language = {language}',) if (language:=_duckstation_language(home)) else ()),'',
           '[Interface]','SetupWizardIncomplete = false','',
           '[UI]','UnofficialBuildWarningConfirmed = true','',
           # test machine, 22/11/2026 (1 On 1): DuckStation opened « Update Available » over the game at launch, a window
           # the controller cannot close. Not checked at startup in ROMDeck's profile; the player's own settings keep it.
           '[AutoUpdater]','CheckAtStartup = false','',
           '[InputSources]','SDL = true','SDLControllerEnhancedMode = false','',
           '[ControllerPorts]',f'MultitapMode = {multitap}','',
           '[BIOS]',f'SearchDirectory = {bios}','',
           '[Folders]',f'Cache = {shared / "cache"}',f'Cheats = {shared / "cheats"}',
           f'Covers = {shared / "covers"}',f'GameIcons = {shared / "gameicons"}',
           f'GameSettings = {shared / "gamesettings"}',f'InputProfiles = {shared / "inputprofiles"}',
           f'Overlays = {shared / "resources/overlays"}',
           f'Patches = {shared / "patches"}',f'SaveStates = {shared / "savestates"}',
           f'Screenshots = {shared / "screenshots"}',f'Shaders = {shared / "shaders"}',
           f'Subchannels = {shared / "subchannels"}',f'Textures = {shared / "textures"}',
           f'UserResources = {shared / "resources"}',f'Videos = {shared / "videos"}','',
           '[MemoryCards]',f'Directory = {shared / "memcards"}','']
    if pause_menu:
        # v3 (30/11/2026): DuckStation's pause menu (save states, settings, quit) only had Escape on a
        # keyboard. Player 1's Select + R3 opens it, as PPSSPP's own menu does and as EmuDeck binds PCSX2's
        # (where Select + Start quits the game: test machine, EmuDeck's PCSX2.ini); DuckStation reads « A & B » as a
        # chord (InputManager, src/util/input_manager.cpp).
        lines.extend(('[Hotkeys]',f'OpenPauseMenu = SDL-{controller_order[0]}/Back & SDL-{controller_order[0]}/RightStick',''))
    for section in range(8):
        lines.append(f'[Pad{section+1}]')
        player=active.get(section)
        if player is None:
            lines.extend(('Type = None',''))
            continue
        lines.extend(('Type = AnalogController','AnalogDPadInDigitalMode = true'))
        logical_player=port_order.index(section)
        lines.extend(f'{key} = SDL-{player}/{value}'
                     for key,value in _mapped_sdl_bindings(bindings,player_mappings[logical_player]))
        lines.append('')
    return ('\n'.join(lines)+'\n').encode('utf-8')


def _ensure_duckstation_shared_dirs(home: Path):
    """Create only DuckStation's empty persistent directories, never settings."""
    home=Path(home).resolve()
    root=Path(home)/'.local/share/duckstation'
    root.mkdir(parents=True,exist_ok=True)
    resolved=root.resolve()
    if not within(resolved,home) or not resolved.is_dir():
        raise ValueError('Le dossier de données DuckStation est hors du dossier utilisateur')
    for relative in ('bios','cache','cheats','covers','gameicons','gamesettings','inputprofiles',
                     'memcards','patches','savestates','screenshots','shaders/reshade/Shaders',
                     'shaders/reshade/Textures','shaders/slang','subchannels','textures',
                     'resources/overlays','videos'):
        (resolved/relative).mkdir(parents=True,exist_ok=True)


_DOLPHIN_GCPAD_BINDINGS = (
    ('Buttons/A','`Button A`'),('Buttons/B','`Button B`'),
    ('Buttons/X','`Button X`'),('Buttons/Y','`Button Y`'),
    ('Buttons/Z','`Shoulder R`'),('Buttons/Start','`Start`'),
    ('Main Stick/Up','`Left Y+`'),('Main Stick/Down','`Left Y-`'),
    ('Main Stick/Left','`Left X-`'),('Main Stick/Right','`Left X+`'),
    ('Main Stick/Calibration','100.00'),
    ('C-Stick/Up','`Right Y+`'),('C-Stick/Down','`Right Y-`'),
    ('C-Stick/Left','`Right X-`'),('C-Stick/Right','`Right X+`'),
    ('C-Stick/Calibration','100.00'),
    ('Triggers/L','`Trigger L`'),('Triggers/R','`Trigger R`'),
    ('Triggers/L-Analog','`Trigger L`'),('Triggers/R-Analog','`Trigger R`'),
    ('D-Pad/Up','`Pad N`'),('D-Pad/Down','`Pad S`'),
    ('D-Pad/Left','`Pad W`'),('D-Pad/Right','`Pad E`'),
    ('Rumble/Motor','`Motor L` | `Motor R`'),('Options/Always Connected','True'),
)

_DOLPHIN_WIIMOTE_BINDINGS = (
    ('Buttons/A','`Button A`'),('Buttons/B','`Button B`'),
    ('Buttons/1','`Button X`'),('Buttons/2','`Button Y`'),
    ('Buttons/-','`Back`'),('Buttons/+','`Start`'),('Buttons/Home','`Thumb L`'),
    ('D-Pad/Up','`Pad N`'),('D-Pad/Down','`Pad S`'),
    ('D-Pad/Left','`Pad W`'),('D-Pad/Right','`Pad E`'),
    ('IR/Up','`Right Y+`'),('IR/Down','`Right Y-`'),
    ('IR/Left','`Right X-`'),('IR/Right','`Right X+`'),
    ('Shake/X','`Shoulder R`'),('Shake/Y','`Shoulder R`'),('Shake/Z','`Shoulder R`'),
    ('Rumble/Motor','`Motor L` | `Motor R`'),
)

_DOLPHIN_NUNCHUK_BINDINGS = (
    ('Extension','Nunchuk'),
    ('Nunchuk/Buttons/C','`Shoulder L`'),('Nunchuk/Buttons/Z','`Trigger L`'),
    ('Nunchuk/Stick/Up','`Left Y+`'),('Nunchuk/Stick/Down','`Left Y-`'),
    ('Nunchuk/Stick/Left','`Left X-`'),('Nunchuk/Stick/Right','`Left X+`'),
    ('Nunchuk/Stick/Calibration','100.00 100.00 100.00 100.00 100.00 100.00 100.00 100.00'),
)

_DOLPHIN_CLASSIC_BINDINGS = (
    ('Extension','Classic'),
    ('Classic/Buttons/A','`Button A`'),('Classic/Buttons/B','`Button B`'),
    ('Classic/Buttons/X','`Button X`'),('Classic/Buttons/Y','`Button Y`'),
    ('Classic/Buttons/ZL','`Shoulder L`'),('Classic/Buttons/ZR','`Shoulder R`'),
    ('Classic/Buttons/-','`Back`'),('Classic/Buttons/+','`Start`'),
    ('Classic/Buttons/Home','`Thumb L`'),
    ('Classic/Left Stick/Up','`Left Y+`'),('Classic/Left Stick/Down','`Left Y-`'),
    ('Classic/Left Stick/Left','`Left X-`'),('Classic/Left Stick/Right','`Left X+`'),
    ('Classic/Left Stick/Calibration','100.00 100.00 100.00 100.00 100.00 100.00 100.00 100.00'),
    ('Classic/Right Stick/Up','`Right Y+`'),('Classic/Right Stick/Down','`Right Y-`'),
    ('Classic/Right Stick/Left','`Right X-`'),('Classic/Right Stick/Right','`Right X+`'),
    ('Classic/Right Stick/Calibration','100.00 100.00 100.00 100.00 100.00 100.00 100.00 100.00'),
    ('Classic/Triggers/L','`Trigger L`'),('Classic/Triggers/R','`Trigger R`'),
    ('Classic/Triggers/L-Analog','`Trigger L`'),('Classic/Triggers/R-Analog','`Trigger R`'),
    ('Classic/D-Pad/Up','`Pad N`'),('Classic/D-Pad/Down','`Pad S`'),
    ('Classic/D-Pad/Left','`Pad W`'),('Classic/D-Pad/Right','`Pad E`'),
)


# v8 (22/11/2026): each control names both the pad itself and Steam's virtual pad (see _dolphin_both_pads).
DOLPHIN_PROFILE_VERSION = 'dolphin-profile-sdl-v8'
# Under Steam Input the game sees Steam's virtual pads only, and Dolphin names a device with
# SDL_GetGamepadName (InputCommon/ControllerInterface/SDL/SDLGamepad.cpp): « Steam Virtual Gamepad »,
# whatever pad is behind it (SDL3 3.2.30, test machine with Steam Input for Xbox pads on, 22/11/2026).
DOLPHIN_STEAM_PAD = 'Steam Virtual Gamepad'
_DOLPHIN_APP = 'org.DolphinEmu.dolphin-emu'
# Name SDL gives the Steam Input / X-Box 360 virtual pad. Dolphin moved to SDL3 in 2509:
# SDL2 says « X360 Controller », SDL3 « Xbox 360 Controller » (test machine, 17/11/2026, same pad
# read with both libraries). Dolphin matches the device name exactly.
DOLPHIN_PAD_NAMES = ('X360 Controller','Xbox 360 Controller')
_DOLPHIN_GC_MAGIC = b'\xc2\x33\x9f\x3d'
_DOLPHIN_WII_MAGIC = b'\x5d\x1c\x9e\xa3'


def dolphin_gamepad_name(executable: str = '', args=()) -> str:
    """SDL name the installed Dolphin will report for the pad; SDL3's when unknown."""
    values=[str(value) for value in (args or [])]
    version=''
    try:
        if Path(str(executable or '')).name=='flatpak' or _DOLPHIN_APP in values or not executable:
            completed=subprocess.run(['flatpak','info',_DOLPHIN_APP],capture_output=True,text=True,timeout=10)
            text=completed.stdout or ''
            match=re.search(r'(?m)^\s*Version:\s*(\d{4})(?!\d)',text)
            version=match.group(1) if match else ('2400' if re.search(r'(?m)^\s*Version:\s*5\.0-',text) else '')
        else:
            completed=subprocess.run([executable,'--version'],capture_output=True,text=True,timeout=10)
            text=(completed.stdout or '')+(completed.stderr or '')
            match=re.search(r'(?<![\d.])(\d{4})(?!\d)',text)
            # « 5.0-NNNNN » is the numbering used before 2407, long before SDL3.
            version=match.group(1) if match else ('2400' if re.search(r'\b5\.0-\d+',text) else '')
    except (OSError,subprocess.SubprocessError):
        version=''
    if version and int(version)<2509: return 'X360 Controller'
    return 'Xbox 360 Controller'


def _dolphin_disc_id(header: bytes) -> str:
    if len(header)<0x20: return ''
    if header[0x1c:0x20]!=_DOLPHIN_GC_MAGIC and header[0x18:0x1c]!=_DOLPHIN_WII_MAGIC: return ''
    value=header[:6]
    return value.decode('ascii') if re.fullmatch(rb'[A-Z0-9]{6}',value) else ''


def dolphin_game_id(path: Path, depth: int = 0) -> str:
    """Six-character disc ID Dolphin uses to pick GameSettings/<ID>.ini ('' when unknown)."""
    path=Path(path)
    if path.suffix.lower()=='.m3u':
        if depth: return ''
        lines=path.read_text(encoding='utf-8',errors='replace').splitlines()[:64]
        first=next((line.strip() for line in lines if line.strip() and not line.lstrip().startswith('#')),'')
        return dolphin_game_id(path.parent/first,1) if first else ''
    with path.open('rb') as stream:
        head=stream.read(0x100)
        magic=head[:4]
        if magic in (b'RVZ\x01',b'WIA\x01'):           # header 1 (0x48) + header 2 fields (0x10)
            return _dolphin_disc_id(head[0x58:0xd8])
        if magic==b'CISO':
            stream.seek(0x8000);return _dolphin_disc_id(stream.read(0x80))
        if magic==b'WBFS':
            shift=head[8] if len(head)>8 else 0
            if not 9<=shift<=20: return ''
            stream.seek(1<<shift);return _dolphin_disc_id(stream.read(0x80))
        if magic==b'\x01\xc0\x0b\xb1' and len(head)>=48:  # GCZ, little-endian 0xB10BC001
            _,_,compressed,_,block,blocks=struct.unpack('<IIQQII',head[:32])
            if not 0<blocks<=1<<24 or not 0<block<=1<<26: return ''
            flag=1<<63
            first=struct.unpack('<Q',head[32:40])[0]
            end=(struct.unpack('<Q',head[40:48])[0]&~flag) if blocks>1 else compressed
            start=first&~flag
            stream.seek(32+blocks*12+start)
            chunk=stream.read(min(max(0,end-start),block+4096))
            if not first&flag:
                try: chunk=zlib.decompressobj().decompress(chunk,0x100)
                except zlib.error: return ''
            return _dolphin_disc_id(chunk[:0x80])
        return _dolphin_disc_id(head)


def _dolphin_dirs(home: Path, executable: str, args) -> tuple[Path,Path]:
    """Dolphin's (config, user data) folders: Profiles/ live in the first, GameSettings/ in
    the second (UICommon::SetUserDirectory: Flatpak and fresh installs use the XDG split)."""
    home=Path(home)
    if flatpak_app_id(executable,args)==_DOLPHIN_APP:
        root=home/'.var/app'/_DOLPHIN_APP
        return root/'config/dolphin-emu',root/'data/dolphin-emu'
    legacy=home/'.dolphin-emu'
    if legacy.is_dir() and not legacy.is_symlink(): return legacy/'Config',legacy
    return home/'.config/dolphin-emu',home/'.local/share/dolphin-emu'


def _ini_lines_section(lines: list[str], section: str) -> tuple[int,int]:
    """(start, end) line indexes of a section's body, (-1, -1) when absent; case-insensitive."""
    start=-1
    for index,line in enumerate(lines):
        match=re.match(r'^\s*\[([^]]+)\]\s*$',line)
        if not match: continue
        if start>=0: return start,index
        if match.group(1).strip().lower()==section.lower(): start=index+1
    return (start,len(lines)) if start>=0 else (-1,-1)


def dolphin_ini_values(text: str, section: str) -> dict[str,str]:
    lines=text.splitlines();start,end=_ini_lines_section(lines,section);values={}
    for line in lines[start:end] if start>=0 else ():
        if '=' in line and not line.lstrip().startswith((';','#')):
            key,value=line.split('=',1);values[key.strip().lower()]=value.strip()
    return values


def dolphin_ini_update(text: str, section: str, updates: dict) -> str:
    """Set (or, for None, remove) keys of one section, keeping everything else verbatim."""
    lines=text.splitlines();start,end=_ini_lines_section(lines,section)
    wanted={key.lower():(key,value) for key,value in updates.items()}
    if start<0:
        additions=[f'{key} = {value}' for key,value in wanted.values() if value is not None]
        if not additions: return text
        prefix=lines+([''] if lines and lines[-1].strip() else [])
        return '\n'.join([*prefix,f'[{section}]',*additions])+'\n'
    body=[];seen=set()
    for line in lines[start:end]:
        key=line.split('=',1)[0].strip().lower() if '=' in line and not line.lstrip().startswith((';','#')) else ''
        if key in wanted:
            seen.add(key)
            if wanted[key][1] is not None: body.append(f'{wanted[key][0]} = {wanted[key][1]}')
            continue
        body.append(line)
    insert=len(body)
    while insert and not body[insert-1].strip(): insert-=1
    body[insert:insert]=[f'{key} = {value}' for lower,(key,value) in wanted.items()
                         if lower not in seen and value is not None]
    return '\n'.join([*lines[:start],*body,*lines[end:]])+'\n'


def _dolphin_canonical(text: str) -> str:
    text=re.sub(r'(?m)^(Device = SDL/\d+/)(?:X360 Controller|Xbox 360 Controller)$',r'\1X360 Controller',text)
    return re.sub(r'(`SDL/\d+/)(?:X360 Controller|Xbox 360 Controller):',r'\1X360 Controller:',text)


def _dolphin_both_pads(value: str, index: int, pad_name: str) -> str:
    """Every control of a binding on the pad itself or on Steam's virtual pad, whichever Dolphin has.

    ROMDeck prepares the profile before the game, when Steam's virtual pads do not exist yet, and
    Steam Input may or may not wrap the pads (test console: wrapped, no pad answered with the pad's own name;
    test machine: not wrapped). A control on a device Dolphin does not have resolves to nothing."""
    return re.sub(r'`([^`:/]+)`',lambda match:(f'(`SDL/{index}/{pad_name}:{match.group(1)}` | '
                                                  f'`SDL/{index}/{DOLPHIN_STEAM_PAD}:{match.group(1)}`)'),value)


def _dolphin_session_arguments(players: int, system: str, layouts) -> list[str]:
    """Port types, read by Dolphin from its layered configuration (command line included):
    SIDevice is a Main setting, a Wii Remote's source a WiiPad one (Config::WIIMOTE_n_SOURCE)."""
    values=[]
    if system=='wii':
        values.extend(f'--config=Wiimote.Wiimote{port+1}.Source={1 if port<players and layouts[port]!="gamecube" else 0}'
                      for port in range(4))
    for port in range(4):
        gamecube=port<players and (system!='wii' or layouts[port]=='gamecube')
        values.append(f'--config=Dolphin.Core.SIDevice{port}={6 if gamecube else 0}')
    return values


def _dolphin_profiles(rom_id: str, players: int, order, system: str, layouts, mappings, pad_name: str):
    """One Dolphin input profile per player: (GameSettings key, profile folder, name, payload).

    Dolphin's InputConfig reads mappings only from GCPadNew.ini/WiimoteNew.ini or from a
    per-game profile named in GameSettings/<ID>.ini [Controls]; command-line GCPad/Wiimote
    values never reach the controllers (test machine, 17/11/2026: 18 Wheeler ignored the pad)."""
    result=[]
    for port in range(players):
        if system!='wii' or layouts[port]=='gamecube':
            folder='GCPad';key=f'PadProfile{port+1}'
            bindings=_mapped_bindings(_DOLPHIN_GCPAD_BINDINGS,mappings[port])
        else:
            extension=(_DOLPHIN_NUNCHUK_BINDINGS if layouts[port]=='wiimote-nunchuk' else
                       _DOLPHIN_CLASSIC_BINDINGS if layouts[port]=='classic-controller' else
                       (('Extension','None'),))
            folder='Wiimote';key=f'WiimoteProfile{port+1}'
            bindings=_mapped_bindings((*_DOLPHIN_WIIMOTE_BINDINGS,*extension),mappings[port])
        name=f'ROMDeck-{rom_id[:16]}-{port+1}'
        lines=['[Profile]',f'Device = SDL/{order[port]}/{pad_name}',
               *(f'{k} = {_dolphin_both_pads(v,order[port],pad_name)}' for k,v in bindings)]
        result.append((key,folder,name,'\n'.join(lines)+'\n'))
    return result


def dolphin_netplay_session(db: Database, rom_id: str, home: Path, executable: str, args) -> Path:
    """Dolphin's user folder for one netplay session, under ROMDeck's own netplay-data: this game's
    controller profiles become its global pads (netplay ignores per-game profiles), and both consoles
    start from Dolphin's defaults otherwise. Host and guest build it the same way."""
    session=db.path.parent/'netplay-data'/str(rom_id)/'dolphin'
    # The game picked in Host is remembered by Dolphin in Config/Qt.ini (DolphinQt NetPlaySetupDialog,
    # « netplay/hostgame »): kept from one session to the next, so the host only presses « Host ».
    host_game=''
    try:
        previous=session/'Config'/'Qt.ini'
        if previous.is_file() and not previous.is_symlink() and previous.stat().st_size<=65536:
            match=re.search(r'(?m)^\[netplay\][ \t]*\n(?:(?!\[)[^\n]*\n)*?hostgame=([^\n]{1,200})$',previous.read_text(encoding='utf-8',errors='replace'))
            host_game=match.group(1).strip() if match else ''
    except OSError:
        host_game=''
    if session.is_dir() and not session.is_symlink(): shutil.rmtree(session)
    (session/'Config').mkdir(parents=True,exist_ok=True)
    for name,text in dolphin_netplay_controls(db,str(rom_id),home,executable,args).items():
        (session/'Config'/name).write_text(text,encoding='utf-8')
    if host_game and not any(char in host_game for char in '\r\x00[]'):
        (session/'Config'/'Qt.ini').write_text('[netplay]\nhostgame='+host_game+'\n',encoding='utf-8')
    return session.resolve()


def dolphin_netplay_controls(db: Database, rom_id: str, home: Path, executable: str, args) -> dict[str,str]:
    """GCPadNew.ini / WiimoteNew.ini for a Dolphin netplay session, from this game's prepared ROMDeck profiles.

    two test consoles, 22/11/2026: in netplay Dolphin reads the global GCPadNew.ini, never the per-game profiles of
    GameSettings/<ID>.ini; the session user folder (-u) gets them as its own global files instead."""
    row=_active(db,rom_id)
    if not row or row['adapter']!='dolphin-emu':
        # No profile prepared for this game (two test consoles, 22/11/2026: the host's session had Dolphin's
        # keyboard defaults and no pad answered): ROMDeck's standard bindings, pad N on port N+1, both names.
        rows=db.query('SELECT system FROM roms WHERE id=?',(rom_id,))
        system=str(rows[0]['system']) if rows else 'gc'
        layouts=['gamecube' if system!='wii' else 'wiimote']*4
        sections={'GCPad':[],'Wiimote':[]}
        for key,folder,name,payload in _dolphin_profiles(rom_id,4,[0,1,2,3],system,layouts,['standard']*4,
                                                         dolphin_gamepad_name(executable,args)):
            port=int(key[-1])
            body=[line for line in payload.splitlines() if line.strip() and not line.startswith('[')]
            sections[folder].append(f'[{folder}{port}]\n'+'\n'.join(body)+'\n')
        return {('GCPadNew.ini' if folder=='GCPad' else 'WiimoteNew.ini'):'\n'.join(parts)
                for folder,parts in sections.items() if parts}
    config,_=_dolphin_dirs(home,executable,args)
    sections={'GCPad':[],'Wiimote':[]}
    for port in range(1,min(4,int(row['players'] or 0))+1):
        for folder in ('GCPad','Wiimote'):
            path=Path(config)/'Profiles'/folder/f'ROMDeck-{rom_id[:16]}-{port}.ini'
            if path.is_symlink() or not path.is_file(): continue
            body=[line for line in path.read_text(encoding='utf-8',errors='replace').splitlines()
                  if line.strip() and not line.startswith('[')]
            sections[folder].append(f'[{folder}{port}]\n'+'\n'.join(body)+'\n')
    return {('GCPadNew.ini' if folder=='GCPad' else 'WiimoteNew.ini'):'\n'.join(parts)
            for folder,parts in sections.items() if parts}


def _dolphin_prepare(db: Database, rom_id: str, home: Path, executable: str, args, players: int,
                     order, system: str, layouts, mappings, base: Path) -> dict:
    rows=db.query('SELECT path FROM roms WHERE id=?',(rom_id,))
    if not rows: raise ValueError('ROM inconnue')
    try: game_id=dolphin_game_id(Path(rows[0]['path']))
    except OSError: game_id=''
    config,data=_dolphin_dirs(home,executable,args)
    if not game_id and Path(rows[0]['path']).suffix.lower() in DOLPHIN_PROGRAM_SUFFIXES:
        return _dolphin_user_folder(rom_id,players,order,system,layouts,mappings,
                                    dolphin_gamepad_name(executable,args),base,config)
    if not game_id:
        raise ValueError('Identifiant de disque illisible : Dolphin n’applique un profil manette par jeu '
                         'qu’à une image de disque GameCube/Wii (ISO, RVZ, WIA, GCZ, CISO, WBFS)')
    home_root=Path(home).resolve()
    for folder in (config,data):
        if not within(folder.resolve(),home_root): raise ValueError('Dossier Dolphin hors du dossier utilisateur')
    profiles=_dolphin_profiles(rom_id,players,order,system,layouts,mappings,dolphin_gamepad_name(executable,args))
    for ini in sorted({'GCPadNew.ini' if folder=='GCPad' else 'WiimoteNew.ini' for _,folder,_,_ in profiles}):
        path=config/ini
        try: ready=path.is_file() and not path.is_symlink() and re.search(r'(?m)^\s*\[',path.read_text(encoding='utf-8',errors='replace'))
        except OSError: ready=False
        if not ready:
            # Without it Dolphin loads its defaults and ignores per-game profiles (InputConfig::LoadConfig).
            raise ValueError('Lancer Dolphin une fois puis le fermer avant de préparer les manettes : '
                             f'sa configuration {ini} n’existe pas encore')
    game_ini=data/'GameSettings'/f'{game_id}.ini'
    if game_ini.is_symlink() or (game_ini.exists() and not game_ini.is_file()):
        raise ValueError('Réglages Dolphin du jeu non fiables (lien symbolique)')
    existed=game_ini.is_file()
    if existed and game_ini.stat().st_size>1024*1024: raise ValueError('Réglages Dolphin du jeu trop volumineux')
    try: original=game_ini.read_text(encoding='utf-8') if existed else ''
    except UnicodeError as error: raise ValueError('Réglages Dolphin du jeu illisibles') from error
    current=dolphin_ini_values(original,'Controls')
    controls={key:name for key,_,name,_ in profiles}
    previous={key:current.get(key.lower()) for key in controls}
    written=[]
    for key,folder,name,payload in profiles:
        path=config/'Profiles'/folder/f'{name}.ini'
        if path.is_symlink(): raise ValueError('Profil Dolphin ROMDeck non fiable (lien symbolique)')
        _atomic_write(path,payload.encode('utf-8'),0o644)
        written.append({'path':str(path),'payload':payload})
    if existed:
        backup=Path(base)/'controller-backups'/rom_id/(str(int(time.time()*1000))+f'-{game_id}.ini')
        _atomic_write(backup,original.encode('utf-8'),0o600)
        mode=stat.S_IMODE(game_ini.stat().st_mode)
    else:
        mode=0o644
    _atomic_write(game_ini,dolphin_ini_update(original,'Controls',controls).encode('utf-8'),mode)
    return {'game_id':game_id,'game_ini':str(game_ini),'game_ini_existed':existed,'controls':controls,
            'previous':previous,'profiles':written,
            'arguments':_dolphin_session_arguments(players,system,layouts)}


# 30/12/2026 (field report, test console, homebrew .dol under Dolphin): « Enregistrer puis lancer » stopped on « Identifiant de
# disque illisible » (a program file has no disc ID), and « Lancer sans modifier » gave a game no button answered, since
# EmuDeck's global pads name « Steam Deck Controller ». A per-game profile is chosen through GameSettings/<disc ID>.ini,
# which a program file does not have. Such a game gets its own Dolphin user folder (-u), owned by ROMDeck, whose
# GCPadNew.ini / WiimoteNew.ini map the pads ROMDeck detected, port by port; the player's Dolphin.ini and GFX.ini are
# copied there once (video settings), the player's own folders are never written.
DOLPHIN_PROGRAM_SUFFIXES = ('.dol', '.elf')


def _dolphin_user_folder(rom_id: str, players: int, order, system: str, layouts, mappings, pad_name: str,
                         base: Path, config: Path) -> dict:
    user=Path(base)/'controller-profiles'/rom_id/'dolphin-user'
    if user.is_symlink() or (user/'Config').is_symlink(): raise ValueError('Dossier Dolphin du jeu non fiable (lien symbolique)')
    (user/'Config').mkdir(parents=True,exist_ok=True)
    for name in ('Dolphin.ini','GFX.ini'):
        source=Path(config)/name;target=user/'Config'/name
        try:
            if (source.is_file() and not source.is_symlink() and source.stat().st_size<=1024*1024
                    and not target.exists() and not target.is_symlink()):
                _atomic_write(target,source.read_bytes(),0o600)
        except OSError:
            pass
    sections={'GCPad':[],'Wiimote':[]}
    for key,folder,_name,payload in _dolphin_profiles(rom_id,players,order,system,layouts,mappings,pad_name):
        body=[line for line in payload.splitlines() if line.strip() and not line.startswith('[')]
        sections[folder].append(f'[{folder}{int(key[-1])}]\n'+'\n'.join(body)+'\n')
    written=[]
    for folder,parts in sections.items():
        if not parts: continue
        path=user/'Config'/('GCPadNew.ini' if folder=='GCPad' else 'WiimoteNew.ini')
        if path.is_symlink(): raise ValueError('Profil Dolphin ROMDeck non fiable (lien symbolique)')
        payload='\n'.join(parts)
        _atomic_write(path,payload.encode('utf-8'),0o600)
        written.append({'path':str(path),'payload':payload})
    return {'mode':'user-folder','user':str(user.resolve()),'game_id':'','controls':{},'previous':{},
            'profiles':written,
            'arguments':['-u',str(user.resolve()),*_dolphin_session_arguments(players,system,layouts)]}


def _dolphin_intact(meta: dict) -> bool:
    if meta.get('mode')=='user-folder':
        return bool(meta.get('profiles')) and all(
            not Path(item['path']).is_symlink() and Path(item['path']).is_file()
            and _dolphin_canonical(Path(item['path']).read_text(encoding='utf-8'))==_dolphin_canonical(item['payload'])
            for item in meta['profiles'])
    game_ini=Path(meta['game_ini'])
    if game_ini.is_symlink() or not game_ini.is_file(): return False
    values=dolphin_ini_values(game_ini.read_text(encoding='utf-8'),'Controls')
    if any(values.get(key.lower())!=name for key,name in meta['controls'].items()): return False
    for item in meta['profiles']:
        path=Path(item['path'])
        if path.is_symlink() or not path.is_file(): return False
        if _dolphin_canonical(path.read_text(encoding='utf-8'))!=_dolphin_canonical(item['payload']): return False
    return True


def _dolphin_restore(meta: dict, archive: Path):
    if meta.get('mode')=='user-folder':
        archive.mkdir(parents=True,exist_ok=True);stamp=str(int(time.time()))
        for item in meta['profiles']:
            path=Path(item['path'])
            if path.is_file() and not path.is_symlink(): os.replace(path,archive/(path.name+'.'+stamp+'.disabled'))
        return
    game_ini=Path(meta['game_ini'])
    text=game_ini.read_text(encoding='utf-8')
    restored=dolphin_ini_update(text,'Controls',{key:meta['previous'].get(key) for key in meta['controls']})
    if not meta['game_ini_existed'] and not re.sub(r'(?m)^\s*\[Controls\]\s*$','',restored).strip():
        game_ini.unlink()
    else:
        _atomic_write(game_ini,restored.encode('utf-8'),stat.S_IMODE(game_ini.stat().st_mode))
    archive.mkdir(parents=True,exist_ok=True);stamp=str(int(time.time()))
    for item in meta['profiles']:
        path=Path(item['path'])
        if path.is_file() and not path.is_symlink(): os.replace(path,archive/(path.name+'.'+stamp+'.disabled'))


def refresh_dolphin_pad_names(db: Database, name: str) -> int:
    """Follow a Dolphin update across the SDL2/SDL3 boundary in ROMDeck's own profiles."""
    if name not in DOLPHIN_PAD_NAMES: return 0
    changed=0
    for row in db.query("SELECT * FROM controller_profiles WHERE adapter='dolphin-emu' AND adapter_version=?",
                        (DOLPHIN_PROFILE_VERSION,)):
        try:
            target=Path(row['target_path'])
            if not _profile_intact(row,target): continue
            for item in json.loads(target.read_text(encoding='utf-8'))['profiles']:
                path=Path(item['path']);text=path.read_text(encoding='utf-8')
                wanted=re.sub(r'(?m)^(Device = SDL/\d+/)(?:X360 Controller|Xbox 360 Controller)$',
                              lambda match:match.group(1)+name,text)
                if wanted!=text: _atomic_write(path,wanted.encode('utf-8'),0o644);changed+=1
        except (OSError,ValueError,KeyError,TypeError):
            continue
    return changed


def _stella_arguments(layout: str) -> list[str]:
    controller=_STELLA_LAYOUTS[layout][0]
    return [] if controller=='Auto' else ['-bc',controller]


XEMU_FLATPAK_DATA = '.var/app/app.xemu.xemu/data/xemu/xemu'


def _xemu_system_files(bios_roots=(), home: Path | None = None) -> dict[str,Path]:
    """Resolve the three Xbox system files: BIOS folders, then xemu's own data folder
    (where ROMDeck places the writable hard disk image)."""
    roots=[Path(value) for value in list(bios_roots or ())[:16]]
    if home is not None: roots.append(Path(home)/XEMU_FLATPAK_DATA)
    names={name:role for role,choices in XEMU_FILES for name in choices}
    found={}
    for root in roots:
        if not root.is_absolute() or not root.is_dir() or root.is_symlink(): continue
        try: candidates=islice(root.rglob('*'),4096)
        except OSError: continue
        for candidate in candidates:
            role=names.get(candidate.name)
            if role is None or role in found: continue
            try:
                if candidate.is_symlink() or not candidate.is_file() or candidate.stat().st_size<=0: continue
                resolved=candidate.resolve()
            except OSError: continue
            if within(resolved,root.resolve()): found[role]=resolved
    missing=[choices[0] for role,choices in XEMU_FILES if role not in found]
    if missing:
        raise ValueError('Fichiers système Xbox manquants : '+', '.join(missing))
    return found


def _xemu_payload(bios_roots, home: Path, args) -> bytes:
    files=_xemu_system_files(bios_roots,home)
    values=[str(value) for value in (args or [])]
    if 'app.xemu.xemu' in values:
        writable=(Path(home)/XEMU_FLATPAK_DATA).resolve()
        if not within(files['hdd'],writable):
            raise ValueError('Le disque Xbox du Flatpak xemu doit être placé dans '
                             '~/.var/app/app.xemu.xemu/data/xemu/xemu pour rester inscriptible')
    quote=lambda value:json.dumps(str(value),ensure_ascii=True)
    # Section names from xemu 0.8.136 config_spec.yml (sys.files, display.window, display.ui).
    lines=('# Generated and owned by ROMDeck. User xemu settings are not modified.\n'
           '[general]\nshow_welcome = false\nskip_boot_anim = true\n\n'
           '[general.updates]\ncheck = false\n\n'
           '[input]\nauto_bind = true\nbackground_input_capture = false\n\n'
           '[display.window]\nfullscreen_on_startup = true\n\n'
           '[display.ui]\nhide_cursor = true\n\n'
           '[sys.files]\n'
           f'bootrom_path = {quote(files["bootrom"])}\n'
           f'flashrom_path = {quote(files["flash"])}\n'
           f'hdd_path = {quote(files["hdd"])}\n'
           'dvd_path = ""\n')
    return lines.encode('utf-8')


def xemu_launch_config(bios_roots, home: Path) -> Path | None:
    """ROMDeck's own xemu config for every Xbox launch, written next to xemu's data (xemu
    rewrites its config file on exit, so it must stay writable). None until the three
    system files exist. The player's xemu.toml is never touched."""
    try: payload=_xemu_payload(bios_roots,home,['app.xemu.xemu'])
    except ValueError: return None
    folder=Path(home)/XEMU_FLATPAK_DATA
    parent=Path(home)
    for part in Path(XEMU_FLATPAK_DATA).parts:
        parent=parent/part
        if parent.is_symlink(): return None
    target=folder/'romdeck-xemu.toml'
    if target.is_symlink(): return None
    try: current=target.read_bytes() if target.is_file() else b''
    except OSError: current=b''
    if current!=payload:
        _atomic_write(target,payload,0o600)
    return target


class _SDLGuid(ctypes.Structure):
    _fields_=(('data',ctypes.c_ubyte*16),)


def _sdl2_guid(raw: bytes) -> str:
    """Match the System.Guid formatting used by Ryubing's SDL2 driver."""
    if not isinstance(raw,(bytes,bytearray)) or len(raw)!=16 or not any(raw):
        raise ValueError('GUID SDL2 de manette invalide')
    value=bytes(raw).hex()
    guid=(f'{value[4:6]}{value[6:8]}{value[2:4]}{value[0:2]}-'
          f'{value[10:12]}{value[8:10]}-{value[12:16]}-'
          f'{value[16:20]}-{value[20:32]}')
    return '0000'+guid[4:]


_STEAM_VIRTUAL_HINT='SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD'


def _sdl2_gamepads(steam_virtual: bool=False) -> list[dict[str,str]]:
    """Enumerate the same bounded SDL2 IDs consumed by stable Ryubing 1.3.3.

    steam_virtual: also list Steam Input's virtual pads (28de:11ff). SDL hides them from any process
    Steam did not start (SDL_ShouldIgnoreGameController, SDL 2.30), and Steam sets this hint for its
    games: an emulator started by Steam sees them, ROMDeck's backend did not (test console, 22/11/2026: Eden's
    profile named the Xbox pads, Eden saw only Steam's, no pad answered).
    Audit (05/12/2026): the hint is given to SDL itself, no longer put in os.environ, which every
    thread of the service shares (a subprocess started meanwhile inherited it)."""
    return _sdl2_enumerate(steam_virtual)


def _sdl2_enumerate(steam_virtual: bool=False) -> list[dict[str,str]]:
    library=None
    for name in ('libSDL2-2.0.so.0','libSDL2.so'):
        try:
            library=ctypes.CDLL(name)
            break
        except OSError:
            continue
    if library is None:
        raise ValueError('SDL2 est indisponible ; impossible de certifier les identifiants Ryubing')
    try:
        library.SDL_InitSubSystem.argtypes=[ctypes.c_uint32]
        library.SDL_InitSubSystem.restype=ctypes.c_int
        library.SDL_QuitSubSystem.argtypes=[ctypes.c_uint32]
        library.SDL_NumJoysticks.restype=ctypes.c_int
        library.SDL_IsGameController.argtypes=[ctypes.c_int]
        library.SDL_IsGameController.restype=ctypes.c_int
        library.SDL_JoystickGetDeviceGUID.argtypes=[ctypes.c_int]
        library.SDL_JoystickGetDeviceGUID.restype=_SDLGuid
        library.SDL_GameControllerNameForIndex.argtypes=[ctypes.c_int]
        library.SDL_GameControllerNameForIndex.restype=ctypes.c_char_p
    except AttributeError as error:
        raise ValueError('Bibliothèque SDL2 incompatible avec Ryubing') from error
    hint=_STEAM_VIRTUAL_HINT.encode()
    if steam_virtual:
        try:
            library.SDL_SetHintWithPriority.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int]
            library.SDL_SetHintWithPriority(hint,b'1',2)  # SDL_HINT_OVERRIDE
        except AttributeError as error:
            raise ValueError('Bibliothèque SDL2 incompatible avec Ryubing') from error
    flags=0x00000200|0x00002000  # SDL_INIT_JOYSTICK | SDL_INIT_GAMECONTROLLER
    if library.SDL_InitSubSystem(flags)!=0:
        if steam_virtual: _sdl2_reset_hint(library,hint)
        raise ValueError('SDL2 ne peut pas initialiser les manettes')
    try:
        count=max(0,min(16,int(library.SDL_NumJoysticks())))
        duplicates={};result=[]
        for index in range(count):
            if not library.SDL_IsGameController(index): continue
            stable=_sdl2_guid(bytes(library.SDL_JoystickGetDeviceGUID(index).data))
            duplicate=duplicates.get(stable,0);duplicates[stable]=duplicate+1
            raw_name=library.SDL_GameControllerNameForIndex(index)
            try: name=raw_name.decode('utf-8','replace')[:120] if raw_name else 'Gamepad SDL2'
            except (AttributeError,UnicodeError): name='Gamepad SDL2'
            result.append({'id':f'{duplicate}-{stable}','name':name})
        return result
    finally:
        library.SDL_QuitSubSystem(flags)
        if steam_virtual: _sdl2_reset_hint(library,hint)


def _sdl2_reset_hint(library, hint: bytes):
    """Back to what the process environment says (SDL 2.24+), or to SDL's default."""
    try:
        library.SDL_ResetHint.argtypes=[ctypes.c_char_p]
        library.SDL_ResetHint(hint)
    except AttributeError:
        value=os.environ.get(hint.decode())
        library.SDL_SetHintWithPriority(hint,value.encode() if value is not None else b'0',2)


def _ryujinx_target(home: Path, args) -> Path:
    values={str(value) for value in (args or [])}
    if 'io.github.ryubing.Ryujinx' in values:
        return Path(home)/'.var/app/io.github.ryubing.Ryujinx/config/Ryujinx/Config.json'
    if 'org.ryujinx.Ryujinx' in values:
        return Path(home)/'.var/app/org.ryujinx.Ryujinx/config/Ryujinx/Config.json'
    return Path(home)/'.config/Ryujinx/Config.json'


def _ryujinx_input(player: int, device: dict[str,str], controller_type: str, mapping='standard', tuning=None,
                   backend: str = 'GamepadSDL2') -> dict:
    """Default controller schema of stable Ryubing 1.3.3, still read as is by 1.4.0 (01/12/2026: its
    JsonInputConfigConverter reads GamepadSDL2 and GamepadSDL3 entries the same way; 1.4.0 writes GamepadSDL3)."""
    logical_order=_mapping_order(mapping)
    baseline={'A':'B','B':'A','X':'Y','Y':'X'}
    faces={logical:baseline[source] for logical,source in zip(('A','B','X','Y'),logical_order)}
    tuning=_controller_tunings(1,[tuning or {}])[0]
    return {
      'left_joycon_stick':{'joystick':'Left','invert_stick_x':False,'invert_stick_y':tuning['invertY'],
                           'rotate90_cw':False,'stick_button':'LeftStick'},
      'right_joycon_stick':{'joystick':'Right','invert_stick_x':False,'invert_stick_y':tuning['invertY'],
                            'rotate90_cw':False,'stick_button':'RightStick'},
      'deadzone_left':tuning['deadzone']/100.0,'deadzone_right':tuning['deadzone']/100.0,'range_left':1.0,'range_right':1.0,
      'trigger_threshold':0.5,
      'motion':{'motion_backend':'GamepadDriver','sensitivity':100,'gyro_deadzone':1.0,
                'enable_motion':True},
      'rumble':{'strong_rumble':1.0,'weak_rumble':1.0,'enable_rumble':tuning['rumble']},
      'led':None,
      'left_joycon':{'button_minus':'Minus','button_l':'LeftShoulder','button_zl':'LeftTrigger',
                     'button_sl':'SingleLeftTrigger0','button_sr':'SingleRightTrigger0',
                     'dpad_up':'DpadUp','dpad_down':'DpadDown','dpad_left':'DpadLeft','dpad_right':'DpadRight'},
      'right_joycon':{'button_plus':'Plus','button_r':'RightShoulder','button_zr':'RightTrigger',
                      'button_sl':'SingleLeftTrigger1','button_sr':'SingleRightTrigger1',
                      'button_x':faces['X'],'button_b':faces['B'],
                      'button_y':faces['Y'],'button_a':faces['A']},
      'version':1,'backend':backend,'id':str(device['id']),
      'name':str(device.get('name') or 'Gamepad SDL2')[:120],
      'controller_type':controller_type,'player_index':f'Player{player}',
    }


def _ryujinx_payload(original: bytes, players: int, order, layout: str, layouts=None, mappings=None, tunings=None,
                     gamepads=None) -> bytes:
    try: data=json.loads(original.decode('utf-8-sig'))
    except (UnicodeError,json.JSONDecodeError) as error:
        raise ValueError('Configuration Ryubing JSON illisible') from error
    # 01/12/2026: any Ryubing version must work. 1.3.3 writes version 70, 1.4.0 version 73
    # (its migrations 71-73 touch audio and GC only); the controller entries are the same.
    version=data.get('version') if isinstance(data,dict) else None
    if not isinstance(version,int) or isinstance(version,bool) or version<70 or version>999:
        raise ValueError('Configuration Ryubing trop ancienne ou illisible (version 70 ou plus requise)')
    backend='GamepadSDL3' if version>=73 else 'GamepadSDL2'
    current=data.get('input_config')
    if not isinstance(current,list) or len(current)>32 or any(not isinstance(item,dict) for item in current):
        raise ValueError('Schéma input_config Ryubing non reconnu')
    devices=list(gamepads if gamepads is not None else _sdl2_gamepads())[:16]
    if len(devices)<=max(order,default=-1):
        raise ValueError('Ryubing ne voit pas toutes les manettes sélectionnées via SDL2')
    selected=[devices[index] for index in order]
    identifiers=[str(item.get('id') or '') for item in selected]
    if any(not value or len(value)>80 for value in identifiers) or len(set(identifiers))!=players:
        raise ValueError('Identifiants SDL2 Ryubing absents ou ambigus')
    player_layouts=_controller_layouts(players,layout,layouts)
    player_mappings=_controller_mappings(players,mappings)
    player_tunings=_controller_tunings(players,tunings)
    controller_types=[{'switch-pro':'ProController','switch-joycon-pair':'JoyconPair'}[item]
                      for item in player_layouts]
    preserved=[item for item in current
               if str(item.get('player_index') or '') not in {f'Player{i}' for i in range(1,9)}]
    data['input_config']=[*preserved,*[_ryujinx_input(index+1,device,controller_types[index],player_mappings[index],player_tunings[index],backend)
                                      for index,device in enumerate(selected)]]
    return (json.dumps(data,ensure_ascii=False,indent=2,separators=(',',': '))+'\n').encode('utf-8')


def _ryujinx_expected(row) -> bytes:
    backup=Path(row['backup_path']) if row.get('backup_path') else None
    if not backup or not backup.is_file():
        raise ValueError('Sauvegarde Ryubing introuvable')
    sidecar=backup.with_name(backup.name+'.expected')
    if sidecar.is_file():
        payload=sidecar.read_bytes()
    else:
        payload=_ryujinx_payload(backup.read_bytes(),int(row['players']),_stored_order(row),
                                 str(row.get('controller_layout') or 'switch-pro'),_stored_layouts(row),_stored_mappings(row),_stored_tunings(row))
    if _sha256_bytes(payload)!=row['after_sha256']:
        raise ValueError('Profil Ryubing attendu invalide')
    return payload


def _ryujinx_canonical(value):
    if isinstance(value,dict): return {key:_ryujinx_canonical(item) for key,item in value.items()}
    if isinstance(value,list): return [_ryujinx_canonical(item) for item in value]
    if value=='Back': return 'Minus'
    if value=='Start': return 'Plus'
    # the same controller entry for Ryubing 1.4.0 (SDL3) as for 1.3.3 (SDL2)
    if value=='GamepadSDL3': return 'GamepadSDL2'
    return value


def json_owned_match(current, expected, prefix: bool = False) -> bool:
    """Every value ROMDeck wrote is still there; keys a newer Ryubing adds on save are allowed (1.4.0 adds
    `enable_dynamic_gamepad_swap` to every entry). Lists keep their length and order; with ``prefix``, a list ROMDeck
    owns only the start of (Gopher64's ports of the players) may be longer."""
    if isinstance(expected,dict):
        return isinstance(current,dict) and all(key in current and json_owned_match(current[key],value,prefix)
                                                 for key,value in expected.items())
    if isinstance(expected,list):
        return (isinstance(current,list) and (len(current)==len(expected) or prefix and len(current)>len(expected))
                and all(json_owned_match(item,value,prefix) for item,value in zip(current,expected)))
    return current==expected


# 30/12/2026 (field report, test console): five hours after a Gopher64 game, with other pads, the next launch was refused with
# « Le profil manettes a été modifié depuis sa préparation ». Hypothesis (not read in Gopher64's source): Gopher64 saves
# its config.json when it quits, so the file no longer has the bytes ROMDeck wrote. What ROMDeck owns in it is the
# players' ports (controller_assignment of ports 1..N, which pads) and controller_enabled; anything else Gopher64 or the
# player changes there is theirs. A real edit of those values (another pad assigned by hand) still counts as changed.
def _gopher64_owned(payload: bytes, players: int) -> dict:
    data=json.loads(payload.decode('utf-8'))
    section=data['input']
    return {'controller_enabled':list(section['controller_enabled']),
            'controller_assignment':list(section['controller_assignment'][:max(1,int(players))])}


def _gopher64_record_expected(row) -> None:
    """A Gopher64 profile prepared before alpha.487 has no copy of what ROMDeck wrote: while its file still has exactly
    those bytes, the copy is taken from it, so that the seal can follow later saves by Gopher64."""
    try:
        backup=Path(row['backup_path']) if row['backup_path'] else None
        if backup is None or not backup.parent.is_dir(): return
        expected=backup.with_name(backup.name+'.expected')
        if expected.exists() or expected.is_symlink(): return
        target=Path(row['target_path'])
        if target.is_symlink() or not target.is_file(): return
        payload=target.read_bytes()
        if _sha256_bytes(payload)==row['after_sha256']: _atomic_write(expected,payload,0o600)
    except (OSError,KeyError,TypeError):
        pass


def _gopher64_expected(row) -> dict | None:
    """The owned values of the file ROMDeck wrote, read back from the preparation's record (expected copy)."""
    backup=Path(row['backup_path']) if row['backup_path'] else None
    expected=backup.with_name(backup.name+'.expected') if backup else None
    if expected is None or expected.is_symlink() or not expected.is_file(): return None
    payload=expected.read_bytes()
    if _sha256_bytes(payload)!=row['after_sha256']: return None
    try: return _gopher64_owned(payload,int(row['players']))
    except (KeyError,TypeError,ValueError,AttributeError): return None


def _ryujinx_canonical_input(payload: bytes):
    try: data=json.loads(payload.decode('utf-8-sig'))
    except (UnicodeError,json.JSONDecodeError) as error:
        raise ValueError('Configuration Ryubing JSON illisible') from error
    values=data.get('input_config') if isinstance(data,dict) else None
    if not isinstance(values,list): raise ValueError('Schéma input_config Ryubing non reconnu')
    return _ryujinx_canonical(values)


_OWNED_KEY_ADAPTERS = ('pcsx2','eden','melonDS','azahar','punes','rmg')


def _pcsx2_pause_menu(version) -> bool:
    """Profiles before v5 own no hotkey: their seal stays the keys they were prepared with."""
    match=re.fullmatch(r'pcsx2-global-sdl-v(\d+)',str(version or ''))
    return bool(match) and int(match.group(1))>=5


DUCKSTATION_ISOLATED_VERSIONS=('duckstation-xdg-sdl-v2','duckstation-xdg-sdl-v3')


def _owned_template(row) -> bytes:
    """Keys ROMDeck owns in a global config the emulator rewrites on exit."""
    if row['adapter']=='pcsx2':
        return _pcsx2_payload(int(row['players']),_stored_order(row),_stored_mappings(row),
                              pause_menu=_pcsx2_pause_menu(row['adapter_version']))
    if row['adapter']=='eden':
        return _eden_payload(int(row['players']),_stored_order(row),_stored_layouts(row),_stored_mappings(row),
                             default_flags=str(row['adapter_version'] or '')!='eden-sdl3-steam-v2')
    if row['adapter']=='punes': return _punes_template(int(row['players']))
    if row['adapter']=='rmg': return _rmg_payload(int(row['players']))
    mapping=(_stored_mappings(row) or ['standard'])[0]
    if row['adapter']=='melonDS': return _melonds_payload(_stored_order(row)[0],mapping)
    return _azahar_payload(_stored_order(row)[0],mapping)


def _profile_intact(row, target: Path) -> bool:
    try:
        current=target.read_bytes()
        if row['adapter']=='cemu':
            expected=_cemu_expected(row);wanted={path.resolve() for path,_ in expected}
            actual={path.resolve() for path in target.parent.glob('controller[0-7].xml')
                    if path.is_file() and not path.is_symlink()}
            return actual==wanted and all(path.read_bytes()==payload for path,payload in expected)
        if _sha256_bytes(current)==row['after_sha256']:
            if row['adapter_version']==DOLPHIN_PROFILE_VERSION:
                return _dolphin_intact(json.loads(current.decode('utf-8')))
            if row['adapter_version'] in MULTITAP_VERSIONS:
                return _multitap_remap_intact(_multitap_remap_from(target))
            if row['adapter_version']=='retroarch-px68k-content-remap-v6':
                append_target=_px68k_append_target(row)
                remap_target=_px68k_remap_target(target)
                return bool(append_target and append_target.is_file()
                    and append_target.read_bytes()==_retroarch_payload(
                        int(row['players']),_stored_order(row),'x68000')
                    and remap_target.is_file()
                    and _px68k_remap_intact(remap_target.read_bytes()))
            return True
        if row['adapter'] in _OWNED_KEY_ADAPTERS:
            backup=Path(row['backup_path']);expected=backup.with_name(backup.name+'.expected')
            if not expected.is_file(): return False
            expected_payload=expected.read_bytes()
            if _sha256_bytes(expected_payload)!=row['after_sha256']: return False
            return _pcsx2_owned_matches(current,expected_payload,_owned_template(row))
        if row['adapter']=='ppsspp':
            # test machine, 21/11/2026 (Bomberman, PSP): PPSSPP rewrites controls.ini on exit (its defaults
            # added, ROMDeck's comment dropped); ROMDeck's own bindings are what must still hold.
            return _ppsspp_owned_intact(row,current)
        if row['adapter']=='gopher64':
            wanted=_gopher64_expected(row)
            if wanted is None: return False
            return json_owned_match(json.loads(current.decode('utf-8')).get('input'),wanted,prefix=True)
        if row['adapter']!='ryujinx': return False
        return json_owned_match(_ryujinx_canonical_input(current),_ryujinx_canonical_input(_ryujinx_expected(row)))
    except (OSError,ValueError,TypeError,json.JSONDecodeError):
        return False


# 25/12/2026 (« ROMDeck automatisé au maximum », manettes): an emulator update that resets its configuration left
# the profile « modifié » for good, since preparing again goes through the restore, which refuses a changed file so
# as not to overwrite the player's layout. The two cases are now told apart. A reset is a file that is gone, or one
# where every value ROMDeck changed is gone or back to what it was before ROMDeck's first write: nothing of the
# player's is in those values, and preparing again repairs them. Any other change (one value ROMDeck wrote still
# there beside an edited one, a value that is neither ROMDeck's nor the original) is the player's layout: it stays.
DRIFT_RESET = 'reset'
DRIFT_CUSTOMISED = 'customised'


def _owned_keys_reset(actual: dict, expected: dict, original: dict, owned: dict) -> bool:
    """True when each owned key ROMDeck changed is now absent or back to its original value.
    Keys ROMDeck left as they were tell nothing; volatile keys the emulator rewrites on its own are skipped."""
    informative=0
    for section,keys in owned.items():
        for key in keys:
            if _VOLATILE_KEY.fullmatch(key): continue
            want=expected.get(section,{}).get(key);before=original.get(section,{}).get(key)
            if want==before: continue
            informative+=1
            have=actual.get(section,{}).get(key)
            if have is not None and have!=before: return False
    return informative>0


def _verified_bytes(path, digest: str) -> bytes | None:
    """The file's bytes when they still match the digest recorded at preparation."""
    try:
        if not path: return None
        path=Path(path)
        if path.is_symlink() or not path.is_file(): return None
        payload=path.read_bytes()
    except OSError:
        return None
    return payload if _sha256_bytes(payload)==str(digest or '') else None


def drift_kind(row, target: Path) -> str:
    """'' for an intact profile, DRIFT_RESET when the emulator dropped ROMDeck's values (see above), DRIFT_CUSTOMISED
    otherwise. Anything that cannot be read or checked counts as customised: it is kept."""
    try:
        target=Path(target)
        if _profile_intact(row,target): return ''
        version=str(row['adapter_version'] or '')
        if version in MULTITAP_VERSIONS or version.startswith('retroarch-px68k-'):
            # several linked files outside ROMDeck's folder: a prepared game remap may remain
            return DRIFT_CUSTOMISED
        adapter=row['adapter']
        if adapter=='cemu':
            snapshot=_verified_bytes(row['backup_path'],row['before_sha256'])
            if snapshot is None: return DRIFT_CUSTOMISED
            files=json.loads(snapshot.decode('utf-8')).get('files')
            if not isinstance(files,dict): return DRIFT_CUSTOMISED
            current={}
            for path in target.parent.glob('controller[0-7].xml'):
                if path.is_symlink() or not path.is_file(): return DRIFT_CUSTOMISED
                current[path.name]=path.read_text(encoding='utf-8')
            return DRIFT_RESET if not current or current==files else DRIFT_CUSTOMISED
        if not target.exists() and not target.is_symlink(): return DRIFT_RESET
        if target.is_symlink() or not target.is_file(): return DRIFT_CUSTOMISED
        current=target.read_bytes()
        if adapter in _OWNED_KEY_ADAPTERS:
            backup=_verified_bytes(row['backup_path'],row['before_sha256'])
            expected=_verified_bytes(Path(row['backup_path']).with_name(Path(row['backup_path']).name+'.expected'),
                                     row['after_sha256']) if row['backup_path'] else None
            if backup is None or expected is None: return DRIFT_CUSTOMISED
            return (DRIFT_RESET if _owned_keys_reset(_ini_key_map(current),_ini_key_map(expected),_ini_key_map(backup),
                                                     _ini_key_map(_owned_template(row))) else DRIFT_CUSTOMISED)
        if adapter=='ppsspp':
            backup=_verified_bytes(row['backup_path'],row['before_sha256']) if row['backup_path'] else b''
            if backup is None: return DRIFT_CUSTOMISED
            owned=_ppsspp_owned_values(row)
            return (DRIFT_RESET if _owned_keys_reset(_ini_key_map(current),owned,_ini_key_map(backup),owned)
                    else DRIFT_CUSTOMISED)
        if adapter=='ryujinx':
            backup=_verified_bytes(row['backup_path'],row['before_sha256'])
            if backup is None: return DRIFT_CUSTOMISED
            have=_ryujinx_canonical_input(current)
            return DRIFT_RESET if have==[] or have==_ryujinx_canonical_input(backup) else DRIFT_CUSTOMISED
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,AttributeError,json.JSONDecodeError):
        return DRIFT_CUSTOMISED
    return DRIFT_CUSTOMISED


def _release_reset(db: Database, rom_id: str, row) -> None:
    """Lets go of a profile whose values the emulator already dropped: nothing to restore in its file. The backups
    taken at the first preparation stay in controller-backups; the next preparation backs up the file as it is now."""
    db.execute('DELETE FROM controller_profiles WHERE rom_id=?',(rom_id,))
    sync_launch_seal(db,rom_id)


def repair_arguments(db: Database, rom_id: str) -> dict | None:
    """The choices of a profile that an emulator reset (players, order, layouts, mappings, tunings), to prepare it
    again exactly as the player had it; None when the profile is intact, absent, or changed by the player."""
    row=_active(db,rom_id)
    if not row: return None
    current=status(db,rom_id)
    if current.get('driftKind')!=DRIFT_RESET: return None
    return {'adapter':row['adapter'],'players':int(row['players']),'order':_stored_order(row),
            'layout':str(row.get('controller_layout') or 'standard'),'layouts':_stored_layouts(row),
            'mappings':_stored_mappings(row),'tunings':_stored_tunings(row)}


def repair(db: Database, rom_id: str, adapter: str, system: str, executable: str, args, base: Path, home: Path,
           bios_roots=(), game_max_players=0) -> dict:
    """Prepares again, with the player's own choices, a profile that an emulator update reset. Never touches a
    profile the player changed, nor one prepared for another emulator."""
    wanted=repair_arguments(db,rom_id)
    if wanted is None:
        current=status(db,rom_id)
        if current.get('prepared'): return {'ok':True,**current,'unchanged':True,'repaired':False}
        return {'ok':False,'state':current.get('driftKind') or current.get('state'),'prepared':False,'repaired':False,
                'reason':'Réglages manettes modifiés par le joueur : conservés' if current.get('drifted')
                         else 'Aucun profil manettes à réparer'}
    if wanted['adapter']!=adapter:
        return {'ok':False,'state':'adapter_changed','prepared':False,'repaired':False,
                'reason':'Le profil manettes a été préparé pour un autre émulateur'}
    return prepare(db,rom_id,adapter,system,executable,args,wanted['players'],base,home,bios_roots,wanted['order'],
                   wanted['layout'],wanted['layouts'],wanted['mappings'],wanted['tunings'],game_max_players)


def status(db: Database, rom_id: str):
    row=_active(db,rom_id)
    if not row: return {'state':'not_prepared','prepared':False}
    target=Path(row['target_path'])
    heal_volatile(row,target)
    drifted=not _profile_intact(row,target)
    kind=drift_kind(row,target) if drifted else ''
    return {'state':'drifted' if drifted else 'prepared','prepared':not drifted,
            'adapter':row['adapter'],'adapterVersion':row['adapter_version'],
            'players':row['players'],'order':_stored_order(row),
            'layout':str(row.get('controller_layout') or 'standard'),
            'layouts':_stored_layouts(row),
            'mappings':_stored_mappings(row),
            'tunings':_stored_tunings(row),
            'drifted':drifted,'canRollback':not drifted,
            # 25/12/2026: why it changed, and whether preparing again puts it back without touching the player's layout
            'driftKind':kind,'repairable':kind==DRIFT_RESET,
            # Dolphin command-line profiles (v1-v6) never reached its controllers.
            'outdated':(row['adapter']=='dolphin-emu' and row['adapter_version']!=DOLPHIN_PROFILE_VERSION)
                       or (row['adapter']=='eden' and row['adapter_version']!=_SUPPORTED['eden'])
                       or row['adapter_version']=='retroarch-multitap-remap-v1',
            'updatedAt':row['updated_at']}


# A queued remap that keeps failing (profile drifted, shortcut removed) stops being retried
# after this many attempts; it stays visible with its error until the player cancels it.
PENDING_MAX_ATTEMPTS = 6


def pending_status(db: Database, rom_id: str) -> dict:
    rows=db.query('SELECT mappings_json,last_error,attempts,queued_at,updated_at '
                  'FROM controller_pending WHERE rom_id=?',(rom_id,))
    if not rows: return {'queued':False,'mappings':[],'lastError':'','attempts':0,'exhausted':False}
    row=rows[0]
    try: mappings=json.loads(row['mappings_json'])
    except (TypeError,json.JSONDecodeError): mappings=[]
    return {'queued':True,'mappings':mappings if isinstance(mappings,list) else [],
            'lastError':str(row.get('last_error') or '')[:240],
            'attempts':max(0,int(row.get('attempts') or 0)),
            'exhausted':int(row.get('attempts') or 0)>=PENDING_MAX_ATTEMPTS,
            'queuedAt':float(row.get('queued_at') or 0),
            'updatedAt':float(row.get('updated_at') or 0)}


def queue_mapping_change(db: Database, rom_id: str, mappings) -> dict:
    """Persist a bounded remap requested from the in-game Decky panel.

    Emulator configuration is deliberately not touched here. The service applies
    the request only after the exact managed game is no longer running.
    """
    with _LOCK:
        row=_active(db,rom_id)
        if not row: raise ValueError('Préparer d’abord le profil manettes avant de jouer')
        current=status(db,rom_id)
        if not current.get('prepared') or current.get('drifted'):
            raise ValueError('Le profil manettes a changé ; restaurez-le avant de programmer un remapping')
        values=_controller_mappings(int(row['players']),mappings)
        now=time.time()
        db.execute('''INSERT INTO controller_pending
          (rom_id,mappings_json,last_error,attempts,queued_at,updated_at)
          VALUES(?,?,\'\',0,?,?) ON CONFLICT(rom_id) DO UPDATE SET
          mappings_json=excluded.mappings_json,last_error=\'\',attempts=0,
          queued_at=excluded.queued_at,updated_at=excluded.updated_at''',
          (rom_id,json.dumps(values,separators=(',',':')),now,now))
        return pending_status(db,rom_id)


def cancel_mapping_change(db: Database, rom_id: str) -> dict:
    present=bool(db.query('SELECT 1 FROM controller_pending WHERE rom_id=?',(rom_id,)))
    db.execute('DELETE FROM controller_pending WHERE rom_id=?',(rom_id,))
    return {'ok':True,'cancelled':present,'queued':False}


SEALED_ADAPTERS = ('ryujinx', 'ppsspp', 'gopher64')+_OWNED_KEY_ADAPTERS


def _seal_path(db: Database, rom_id: str) -> Path:
    return Path(db.path).parent/'controller-seals'/(str(rom_id)+'.json')


def _ppsspp_devices(row) -> tuple:
    """v1 (alpha.286 and before) bound PPSSPP's device 10 only; v2 binds every pad slot."""
    return (10,) if str(row['adapter_version'] or '')=='ppsspp-controls-sdl-v1' else PPSSPP_PAD_DEVICES


def _ppsspp_owned_values(row) -> dict:
    mapping=(_stored_mappings(row) or ['standard'])[0]
    return {'ControlMapping':_ini_key_map(_ppsspp_payload(mapping,_ppsspp_devices(row))).get('ControlMapping',{})}


def _ppsspp_owned_intact(row, current: bytes) -> bool:
    actual=_ini_key_map(current).get('ControlMapping',{})
    # a v1 profile (device 10 only) stays ROMDeck's: it can be restored, or prepared again as v2
    wanted=_ppsspp_owned_values(row)['ControlMapping']
    return bool(wanted) and all(actual.get(key)==value for key,value in wanted.items())


def prepared_players(db: Database, rom_id: str) -> int:
    """Players of this game's prepared controller profile (1 when none): how many devices a network game asks for."""
    row=_active(db,rom_id)
    try: return max(1,min(16,int(row['players']))) if row else 1
    except (TypeError,ValueError,KeyError): return 1


def launch_seal(row) -> dict | None:
    """What the Steam launcher must still find in a config the emulator rewrites on exit.

    The launcher compared the whole file with the one ROMDeck wrote. Ryubing, PCSX2, Eden,
    melonDS and Azahar save their configuration when they quit, so a prepared profile
    blocked every launch after the first (test machine, 18/11/2026, Balatro: « controller
    profile changed after preparation »). The seal holds only the values ROMDeck owns,
    compared exactly as `_profile_intact` does.
    """
    if row['adapter']=='ryujinx':
        return {'schema':1,'mode':'json','target':row['target_path'],'key':'input_config',
                'value':_ryujinx_canonical_input(_ryujinx_expected(row))}
    if row['adapter']=='ppsspp':
        return {'schema':1,'mode':'ini','target':row['target_path'],'values':_ppsspp_owned_values(row)}
    if row['adapter']=='gopher64':
        wanted=_gopher64_expected(row)
        if wanted is None: return None
        return {'schema':1,'mode':'json','target':row['target_path'],'key':'input','value':wanted,'prefix':True}
    if row['adapter'] in _OWNED_KEY_ADAPTERS:
        backup=Path(row['backup_path']);expected=backup.with_name(backup.name+'.expected')
        expected_map=_ini_key_map(expected.read_bytes())
        values={section:{key:expected_map.get(section,{}).get(key) for key in keys}
                for section,keys in _ini_key_map(_owned_template(row)).items()}
        return {'schema':1,'mode':'ini','target':row['target_path'],'values':values}
    return None


def sync_launch_seal(db: Database, rom_id: str) -> bool:
    """Write the seal of a prepared, intact profile; remove it otherwise."""
    path=_seal_path(db,rom_id);row=_active(db,rom_id)
    if row and row['adapter']=='gopher64': _gopher64_record_expected(row)
    try:
        seal=launch_seal(row) if row and row['adapter'] in SEALED_ADAPTERS else None
    except (OSError,ValueError,TypeError,KeyError,json.JSONDecodeError):
        seal=None
    if seal is None:
        try: path.unlink()
        except FileNotFoundError: pass
        return False
    path.parent.mkdir(parents=True,exist_ok=True)
    _atomic_write(path,json.dumps(seal,ensure_ascii=False,separators=(',',':')).encode('utf-8'),0o600)
    return True


def sync_launch_seals(db: Database) -> int:
    """Seal profiles prepared before seals existed (start of the plugin)."""
    count=0
    for row in db.query('SELECT rom_id FROM controller_profiles'):
        if sync_launch_seal(db,row['rom_id']): count+=1
    return count


def _release_shared(db: Database, base, owners) -> bool:
    """Another game's profile on the same emulator file is restored first (its own backup), so this
    game can be prepared; the emulator is not running (checked before). two test consoles, 22/11/2026:
    « Save then launch » stopped on « already prepared for another game » with no way out at the pad.
    That game is prepared again at its next launch. A drifted file is left alone (refused)."""
    for row in owners or ():
        restored=rollback(db,str(row['rom_id']),base)
        if not restored.get('ok'): return False
    return True


def rollback(db: Database, rom_id: str, archive_root: Path):
    try: return _rollback(db,rom_id,archive_root)
    finally: sync_launch_seal(db,rom_id)


def _owned_profile(base: Path, rom_id: str, target: Path) -> bool:
    """A file only ROMDeck writes: anything in its own per-game folder, or an RPCS3 profile under ROMDeck's
    name for this game that still carries ROMDeck's header. Emulator files ROMDeck merged keys into are not."""
    try:
        if target.is_symlink(): return False
        own=(Path(base)/'controller-profiles'/rom_id).resolve()
        resolved=target.resolve()
    except OSError:
        return False
    if resolved==own or own in resolved.parents: return True
    if not target.name.startswith(f'ROMDeck-{rom_id[:12]}-') or not target.is_file(): return False
    try:
        with open(target,'rb') as handle: head=handle.read(256)
    except OSError:
        return False
    return head.startswith(b'# Generated and owned by ROMDeck')


def _set_aside_owned(base: Path, rom_id: str, target: Path, reason: str):
    """Moves a ROMDeck-owned profile (DuckStation: its whole isolated folder) to controller-rollbacks/<rom>;
    nothing is deleted. Returns the new path, or None when there was nothing to move."""
    if not target.exists() and not target.is_symlink(): return None
    source=target
    if target.name=='settings.ini' and target.parent.parent.name=='duckstation-xdg':
        source=target.parent.parent
    archive=Path(base)/'controller-rollbacks'/rom_id
    archive.mkdir(parents=True,exist_ok=True)
    destination=archive/(f'{source.name}.{int(time.time()*1000)}.{reason}')
    n=1
    while destination.exists():
        n+=1;destination=archive/(f'{source.name}.{int(time.time()*1000)}-{n}.{reason}')
    os.replace(source,destination)
    return destination


def _clear_untracked(base: Path, rom_id: str, target: Path, message: str):
    """Robustness review (24/12/2026): a profile ROMDeck wrote but no longer tracks (« Garder mes réglages »,
    a forgotten entry whose file came back) blocked « Préparer » for good. A ROMDeck-owned file is set
    aside under controller-rollbacks; anything else is still refused."""
    if not target.exists() and not target.is_symlink(): return
    if not _owned_profile(base,rom_id,target): raise ValueError(message)
    _set_aside_owned(base,rom_id,target,'untracked')


def release_owned(base: Path, rom_id: str, row) -> str:
    """Sets aside the profile file of a row about to be dropped when ROMDeck alone owns it."""
    if not row or not row['target_path'] or base is None: return ''
    target=Path(row['target_path'])
    try:
        if not _owned_profile(base,rom_id,target): return ''
        moved=_set_aside_owned(base,rom_id,target,'forgotten')
    except OSError:
        return ''
    return str(moved or '')


def forget(db: Database, rom_id: str, archive_root: Path | None = None):
    """« Garder mes réglages »: ROMDeck lets go of its profile without touching the emulator's file.

    test console, 21/11/2026 (PPSSPP): once the file had been edited, the profile was « modified »; restoring and preparing
    were both refused and the launcher kept refusing the game, even with « Conserver la configuration actuelle ». This
    is the way out: the file stays as the player left it, the copy taken before ROMDeck's first write stays in
    controller-backups, the launch seal goes. Preparing again later backs up the file as it is then. A profile only
    ROMDeck uses (its own per-game folder) is moved to controller-rollbacks, so that preparing again is not refused.
    """
    with _LOCK:
        row=_active(db,rom_id)
        if not row: return {'ok':True,'state':'not_prepared','restored':False}
        db.execute('DELETE FROM controller_profiles WHERE rom_id=?',(rom_id,))
        archived=release_owned(archive_root,rom_id,row) if archive_root is not None else ''
    sync_launch_seal(db,rom_id)
    return {'ok':True,'state':'forgotten','restored':False,'adapter':row['adapter'],
            'backup':str(row['backup_path'] or ''),'archived':archived}


def _save(db: Database, rom_id: str, adapter: str, version: str, players: int, order, layout: str, layouts, mappings, tunings,
          target: Path, backup: Path | None, before: str, after: str, launch_args):
    db.execute('''INSERT INTO controller_profiles
      (rom_id,adapter,adapter_version,players,controller_order_json,controller_layout,controller_layouts_json,controller_mappings_json,controller_tunings_json,target_path,backup_path,before_sha256,
       after_sha256,launch_args_json,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(rom_id) DO UPDATE SET adapter=excluded.adapter,
      adapter_version=excluded.adapter_version,players=excluded.players,
      controller_order_json=excluded.controller_order_json,
      controller_layout=excluded.controller_layout,
      controller_layouts_json=excluded.controller_layouts_json,
      controller_mappings_json=excluded.controller_mappings_json,
      controller_tunings_json=excluded.controller_tunings_json,
      target_path=excluded.target_path,backup_path=excluded.backup_path,
      before_sha256=excluded.before_sha256,after_sha256=excluded.after_sha256,
      launch_args_json=excluded.launch_args_json,updated_at=excluded.updated_at''',
      (rom_id,adapter,version,players,json.dumps(order,separators=(',',':')),layout,json.dumps(layouts,separators=(',',':')),json.dumps(mappings,separators=(',',':')),json.dumps(tunings,separators=(',',':')),str(target),str(backup or ''),before,after,
       json.dumps(launch_args,separators=(',',':')),time.time()))
    sync_launch_seal(db,rom_id)


def _rollback(db: Database, rom_id: str, archive_root: Path):
    with _LOCK:
        row=_active(db,rom_id)
        if not row: return {'ok':True,'state':'not_prepared','restored':False}
        target=Path(row['target_path'])
        heal_volatile(row,target)
        backup=Path(row['backup_path']) if row['backup_path'] else None
        legacy_pcsx2=bool(row['adapter']=='pcsx2'
            and row['adapter_version']=='pcsx2-global-sdl-v2' and backup and backup.is_file()
            and not backup.with_name(backup.name+'.expected').exists())
        if not target.is_file() or (not legacy_pcsx2 and not _profile_intact(row,target)):
            return {'ok':False,'state':'drifted','restored':False,
                    'reason':'La configuration a changé depuis sa préparation ; restauration automatique refusée'}
        if row['adapter']=='cemu':
            if not backup or not backup.is_file():
                return {'ok':False,'state':'backup_invalid','restored':False,
                        'reason':'La sauvegarde groupée Cemu est introuvable'}
            payload=backup.read_bytes()
            if _sha256_bytes(payload)!=row['before_sha256']:
                return {'ok':False,'state':'backup_invalid','restored':False,
                        'reason':'La sauvegarde groupée Cemu ne correspond plus à son empreinte'}
            try: snapshot=json.loads(payload.decode('utf-8'))
            except (UnicodeError,json.JSONDecodeError) as error:
                raise ValueError('Sauvegarde Cemu illisible') from error
            files=snapshot.get('files') if isinstance(snapshot,dict) else None
            if not isinstance(files,dict) or len(files)>8 or any(
                    not re.fullmatch(r'controller[0-7]\.xml',str(name)) or not isinstance(data,str)
                    for name,data in files.items()):
                raise ValueError('Sauvegarde Cemu invalide')
            root=target.parent.resolve()
            for path in root.glob('controller[0-7].xml'):
                if path.is_symlink() or not path.is_file():
                    raise ValueError('Profil Cemu non fiable pendant la restauration')
                path.unlink()
            for name,data in files.items(): _atomic_write(root/name,data.encode('utf-8'),0o600)
            db.execute('DELETE FROM controller_profiles WHERE rom_id=?',(rom_id,))
            return {'ok':True,'state':'rolled_back','restored':True,'adapter':row['adapter']}
        if backup:
            payload=backup.read_bytes()
            if _sha256_bytes(payload)!=row['before_sha256']:
                return {'ok':False,'state':'backup_invalid','restored':False,
                        'reason':'La sauvegarde de configuration ne correspond plus à son empreinte'}
            mode=stat.S_IMODE(target.stat().st_mode)
            if row['adapter'] in _OWNED_KEY_ADAPTERS:
                current=target.read_bytes();expected=backup.with_name(backup.name+'.expected')
                template=_owned_template(row)
                if not legacy_pcsx2:
                    expected_payload=expected.read_bytes()
                    if (_sha256_bytes(expected_payload)!=row['after_sha256'] or
                            not _pcsx2_owned_matches(current,expected_payload,template)):
                        return {'ok':False,'state':'drifted','restored':False,
                                'reason':f'Les réglages manette {row["adapter"]} gérés par ROMDeck ont changé'}
                _atomic_write(target,_restore_ini_keys(current,payload,template),mode)
            elif row['adapter']=='gopher64' and _sha256_file(target)!=row['after_sha256']:
                # Gopher64 saved its file since: only the ports ROMDeck set go back to what they were.
                current=target.read_bytes()
                try:
                    current_data=json.loads(current.decode('utf-8'));backup_data=json.loads(payload.decode('utf-8'))
                    for key in ('controller_assignment','controller_enabled'):
                        current_data['input'][key]=backup_data['input'][key]
                except (UnicodeError,json.JSONDecodeError,KeyError,TypeError) as error:
                    raise ValueError('Configuration Gopher64 illisible pendant la restauration') from error
                _atomic_write(target,(json.dumps(current_data,ensure_ascii=False,indent=2,separators=(',',': '))+'\n').encode('utf-8'),mode)
            elif row['adapter']=='ryujinx' and _sha256_file(target)!=row['after_sha256']:
                current=target.read_bytes()
                try:
                    current_data=json.loads(current.decode('utf-8-sig'))
                    backup_data=json.loads(payload.decode('utf-8-sig'))
                except (UnicodeError,json.JSONDecodeError) as error:
                    raise ValueError('Configuration Ryubing illisible pendant la restauration') from error
                if not isinstance(current_data,dict) or not isinstance(backup_data,dict):
                    raise ValueError('Configuration Ryubing invalide pendant la restauration')
                current_data['input_config']=backup_data.get('input_config',[])
                restored=(json.dumps(current_data,ensure_ascii=False,indent=2,separators=(',',': '))+'\n').encode('utf-8')
                _atomic_write(target,restored,mode)
            else:
                _atomic_write(target,payload,mode)
            sidecar=backup.with_name(backup.name+'.expected')
            try: sidecar.unlink()
            except FileNotFoundError: pass
        else:
            archive=Path(archive_root)/'controller-rollbacks'/rom_id
            archive.mkdir(parents=True,exist_ok=True)
            if row['adapter']=='duckstation':
                profile_root=target.parent.parent
                expected=(Path(archive_root)/'controller-profiles'/rom_id/'duckstation-xdg').resolve()
                if profile_root.resolve()!=expected:
                    return {'ok':False,'state':'target_invalid','restored':False,
                            'reason':'Le profil DuckStation isolé est hors de son emplacement ROMDeck'}
                destination=archive/('duckstation-xdg.'+str(int(time.time()))+'.disabled')
                os.replace(profile_root,destination)
            elif row['adapter_version'] in ('retroarch-px68k-content-options-v3',
                                             'retroarch-px68k-content-options-v4',
                                             'retroarch-px68k-content-options-v5',
                                             'retroarch-px68k-content-remap-v6'):
                append_target=_px68k_append_target(row)
                expected=(Path(archive_root)/'controller-profiles'/rom_id/'retroarch-players.cfg').resolve()
                if not append_target or append_target.resolve()!=expected or not append_target.is_file():
                    return {'ok':False,'state':'target_invalid','restored':False,
                            'reason':'Le profil PX68k isolé est hors de son emplacement ROMDeck'}
                remap_target=_px68k_remap_target(target)
                if (row['adapter_version']=='retroarch-px68k-content-remap-v6'
                        and not remap_target.is_file()):
                    return {'ok':False,'state':'target_invalid','restored':False,
                            'reason':'Le remap PX68k isolé est introuvable'}
                stamp=str(int(time.time()))
                os.replace(target,archive/(target.name+'.'+stamp+'.disabled'))
                os.replace(append_target,archive/(append_target.name+'.'+stamp+'.disabled'))
                if row['adapter_version']=='retroarch-px68k-content-remap-v6':
                    os.replace(remap_target,archive/(remap_target.name+'.'+stamp+'.disabled'))
            elif row['adapter_version'] in MULTITAP_VERSIONS:
                remap=_multitap_remap_from(target)
                stamp=str(int(time.time()))
                if remap and remap.is_file() and not remap.is_symlink():
                    os.replace(remap,archive/(remap.name+'.'+stamp+'.disabled'))
                os.replace(target,archive/(target.name+'.'+stamp+'.disabled'))
            else:
                if row['adapter_version']==DOLPHIN_PROFILE_VERSION:
                    _dolphin_restore(json.loads(target.read_text(encoding='utf-8')),archive)
                destination=archive/(target.name+'.'+str(int(time.time()))+'.disabled')
                os.replace(target,destination)
        db.execute('DELETE FROM controller_profiles WHERE rom_id=?',(rom_id,))
        return {'ok':True,'state':'rolled_back','restored':True,'adapter':row['adapter']}


def prepare(db: Database, rom_id: str, adapter: str, system: str, executable: str,
            args, players, base: Path, home: Path, bios_roots=(), controller_order=None,
            controller_layout='standard', controller_layouts=None, controller_mappings=None, controller_tunings=None,
            game_max_players=0):
    try: players=int(players)
    except (TypeError,ValueError): players=0
    if players<1 or players>16: raise ValueError('Le nombre de joueurs doit être compris entre 1 et 16')
    order=_controller_order(players,controller_order)
    layout=str(controller_layout or 'standard')
    layouts=_controller_layouts(players,layout,controller_layouts)
    mappings=_controller_mappings(players,controller_mappings)
    tunings=_controller_tunings(players,controller_tunings)
    if adapter=='dolphin-emu' and system=='wii':
        if any(item not in ('gamecube','wiimote','wiimote-nunchuk','classic-controller') for item in layouts):
            raise ValueError('Choisir explicitement un type de contrôleur Wii pris en charge')
    elif adapter=='stella' and system=='atari2600':
        if layout not in _STELLA_LAYOUTS:
            raise ValueError('Choisir un type de contrôleur Atari 2600 pris en charge')
        if players>_STELLA_LAYOUTS[layout][1]:
            raise ValueError(f'Ce type de contrôleur Atari prend en charge au plus {_STELLA_LAYOUTS[layout][1]} joueurs')
    elif adapter=='xemu' and system=='xbox':
        if layout!='xbox-controller':
            raise ValueError('Choisir explicitement le profil Manettes Xbox')
        if players>4:
            raise ValueError('xemu prend en charge au plus quatre joueurs locaux Xbox')
    elif adapter=='ryujinx' and system=='switch':
        if any(item not in ('switch-pro','switch-joycon-pair') for item in layouts):
            raise ValueError('Choisir un type de contrôleur Switch pris en charge')
        if players>8:
            raise ValueError('Ryubing prend en charge au plus huit joueurs locaux Switch')
    elif adapter=='cemu' and system=='wiiu':
        if any(item not in ('wiiu-gamepad','wiiu-pro') for item in layouts):
            raise ValueError('Choisir explicitement GamePad ou Pro Controller pour chaque joueur Wii U')
        if layouts.count('wiiu-gamepad')>1:
            raise ValueError('Cemu ne peut émuler qu’un seul Wii U GamePad à la fois')
        if players>8:
            raise ValueError('Cemu prend en charge au plus huit joueurs locaux Wii U')
    elif adapter=='eden' and system=='switch':
        if any(item not in ('switch-pro','switch-joycon-pair') for item in layouts):
            raise ValueError('Choisir explicitement Pro Controller ou paire de Joy-Con pour Eden')
        if players>8:
            raise ValueError('Eden prend en charge au plus huit joueurs locaux Switch')
    elif layout!='standard':
        raise ValueError('Ce mode de manette n’est pas pris en charge par cet adaptateur')
    if adapter not in ('ryujinx','dolphin-emu','cemu','eden') and any(item!=layout for item in layouts):
        raise ValueError('Cet émulateur impose le même type de contrôleur à tous les joueurs')
    if adapter not in ('ryujinx','dolphin-emu','pcsx2','duckstation','retroarch','rpcs3','ppsspp','cemu','eden','azahar','melonDS') and any(item!='standard' for item in mappings):
        raise ValueError('La personnalisation des boutons n’est pas certifiée pour cet émulateur')
    if adapter=='retroarch' and system=='x68000' and any(item!='standard' for item in mappings):
        raise ValueError('Le remap PX68k Joy2Key dédié ne peut pas être remplacé par un mapping RetroPad générique')
    if adapter not in ('ryujinx','rpcs3') and tunings!=_controller_tunings(players):
        raise ValueError('Les réglages de zone morte, axe et vibration ne sont certifiés que pour Ryubing et RPCS3')
    if adapter=='mesen' and order!=list(range(players)):
        raise ValueError('MesenCE gère automatiquement l’ordre des manettes ; une affectation personnalisée n’est pas garantie')
    if adapter=='rmg' and order!=list(range(players)):
        raise ValueError('RMG affecte automatiquement les manettes dans l’ordre Steam/SDL ; réordonner dans Steam')
    if adapter=='xemu' and order!=list(range(players)):
        raise ValueError('xemu affecte automatiquement les manettes dans l’ordre Steam/SDL ; réordonner dans Steam')
    if adapter=='ppsspp' and (system!='psp' or players!=1 or order!=[0]):
        raise ValueError('PPSSPP utilise une seule manette locale PSP ; le multijoueur passe par le réseau ad hoc')
    if adapter not in _SUPPORTED:
        return {'ok':False,'state':'unsupported','prepared':False,'adapter':adapter,
                'reason':f'Aucun écrivain transactionnel vérifié pour {adapter}'}
    if _running(executable,args=args):
        return {'ok':False,'state':'emulator_running','prepared':False,'adapter':adapter,
                'reason':'Fermer l’émulateur avant de modifier sa configuration'}
    version=_adapter_version(adapter,system)
    multitap=(_multitap_plan(db,rom_id,system,args,home,players,game_max_players)
              if adapter=='retroarch' and system!='x68000' else None)
    if multitap: version=MULTITAP_VERSION
    repaired=False
    with _LOCK:
        current=_active(db,rom_id)
        if current:
            current_status=status(db,rom_id)
            if (current_status.get('prepared') and current['adapter']==adapter
                    and (adapter!='gopher64' or gopher64_assignment_sound(current.get('target_path') or '',players))
                    and current['adapter_version']==version
                    and current['players']==players and _stored_order(current)==order
                    and str(current.get('controller_layout') or 'standard')==layout
                    and _stored_layouts(current)==layouts and _stored_mappings(current)==mappings
                    and _stored_tunings(current)==tunings):
                return {'ok':True,**current_status,'unchanged':True}
            if current_status.get('driftKind')==DRIFT_RESET:
                _release_reset(db,rom_id,current);repaired=True
            else:
                restored=rollback(db,rom_id,base)
                if not restored.get('ok'): return restored
        backup=None;before='';launch_args=[]
        if adapter=='mesen':
            maximum=_MESEN_LIMITS.get(system,0)
            if not maximum:
                raise ValueError('MesenCE ne prend pas en charge plusieurs manettes locales pour cette console')
            if players>maximum:
                raise ValueError(f'MesenCE prend en charge au plus {maximum} joueurs locaux pour cette console')
            ensure_mesen_settings(home)
            target,mode=_safe_target(_mesen_target(home),home)
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale MesenCE est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            original=target.read_bytes();before=_sha256_bytes(original)
            payload=_mesen_payload(original,system,players)
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+'-settings.json')
            _atomic_write(backup,original,0o600)
            _atomic_write(target,payload,mode)
        elif adapter=='gopher64':
            if system!='n64' or players>4:
                raise ValueError('Gopher64 prend en charge au plus quatre joueurs locaux N64')
            fresh=_gopher64_target(home,args)
            if not fresh.exists() and not fresh.is_symlink():
                # test console, 27/11/2026 (GoldenEye 007): a Gopher64 never opened by hand has no config.json, and « lancer une
                # fois l'émulateur » cannot be asked from Game Mode. Gopher64 writes its own default one when it lists the
                # controllers; nothing else is created or changed.
                _gopher64_run(_gopher64_command(executable,args),['--list-controllers'])
            target,mode=_safe_target(fresh,home)
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale Gopher64 est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            original=target.read_bytes();before=_sha256_bytes(original)
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+'-gopher64.json')
            _atomic_write(backup,original,0o600)
            try:
                payload=_gopher64_prepare(target,original,_gopher64_command(executable,args),players,order)
                _atomic_write(backup.with_name(backup.name+'.expected'),payload,0o600)
                _atomic_write(target,payload,mode)
            except BaseException:
                _atomic_write(target,original,mode)
                raise
        elif adapter=='retroarch':
            if not _retroarch_core_verified(args):
                return {'ok':False,'state':'core_unverified','prepared':False,'adapter':adapter,
                        'reason':'Le core RetroArch .so doit être déclaré explicitement avant la préparation'}
            append_target=Path(base)/'controller-profiles'/rom_id/'retroarch-players.cfg'
            _clear_untracked(base,rom_id,append_target,'Un profil RetroArch non suivi existe déjà pour ce jeu')
            append_payload=_retroarch_payload(min(players,16),order,system,mappings)
            if system=='x68000':
                target=_px68k_option_target(db,rom_id,args,home)
                remap_target=_px68k_remap_target(target)
                owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                                (str(target),rom_id))
                if owners or target.exists() or remap_target.exists():
                    raise ValueError('Des options PX68k par jeu existent déjà ; les conserver ou les retirer manuellement')
                payload=_px68k_option_payload(target)
                _atomic_write(append_target,append_payload,0o600)
                try:
                    _atomic_write(target,payload,0o600)
                    _atomic_write(remap_target,_px68k_remap_payload(),0o600)
                except BaseException:
                    try: append_target.unlink()
                    except FileNotFoundError: pass
                    try: target.unlink()
                    except FileNotFoundError: pass
                    try: remap_target.unlink()
                    except FileNotFoundError: pass
                    raise
            elif multitap:
                remap_target,remap_payload=multitap
                if remap_target.exists():
                    raise ValueError('Un remap RetroArch existe déjà pour ce jeu ; le conserver ou le retirer avant de préparer plusieurs joueurs')
                target=append_target
                # The adapter's places stay open in a network game (test console, 22/11/2026: « input_max_users = 2 » on each
                # console left no place for the other one's players): the adapter's own capacity, whatever is local.
                capacity=5 if remap_payload.startswith(b'input_libretro_device_p2') else 4
                append_payload=re.sub(rb'input_max_users = "\d+"',f'input_max_users = "{max(capacity,min(players,16))}"'.encode(),append_payload,count=1)
                payload=append_payload+f'# romdeck-multitap-remap: {remap_target}\n'.encode('utf-8')
                _atomic_write(target,payload,0o600)
                try: _atomic_write(remap_target,remap_payload,0o600)
                except BaseException:
                    try: target.unlink()
                    except FileNotFoundError: pass
                    raise
            else:
                target=append_target
                payload=append_payload
                _atomic_write(target,payload,0o600)
            launch_args=['--appendconfig',str(append_target.resolve())]
        elif adapter=='rpcs3':
            if system!='ps3' or players>7:
                raise ValueError('RPCS3 prend en charge au plus sept joueurs locaux PS3')
            target,profile_name=_rpcs3_profile_target(home,rom_id,players,args)
            _clear_untracked(base,rom_id,target,'Un profil RPCS3 ROMDeck non suivi existe déjà pour ce jeu')
            payload=_rpcs3_payload(players,order,mappings,tunings)
            _atomic_write(target,payload,0o600)
            launch_args=['--input-config',profile_name]
        elif adapter=='pcsx2':
            if system!='ps2' or players>8:
                raise ValueError('PCSX2 prend en charge au plus huit joueurs locaux PS2')
            ensure_pcsx2_settings(home,args,bios_roots)
            target,mode=_safe_target(_pcsx2_target(home,args),home)
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale PCSX2 est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            original=target.read_bytes();before=_sha256_bytes(original)
            payload=_merge_ini_keys(original,_pcsx2_payload(players,order,mappings))
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+'-PCSX2.ini')
            _atomic_write(backup,original,0o600)
            _atomic_write(backup.with_name(backup.name+'.expected'),payload,0o600)
            _atomic_write(target,payload,mode)
        elif adapter=='ppsspp':
            target=_ppsspp_target(home,args).resolve()
            if not within(target,Path(home).resolve()) or target.is_symlink():
                raise ValueError('Destination controls.ini PPSSPP invalide')
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale PPSSPP est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            layer=_ppsspp_payload(mappings[0])
            if target.exists():
                if not target.is_file() or target.stat().st_size>8*1024*1024:
                    raise ValueError('Configuration PPSSPP invalide ou trop volumineuse')
                original=target.read_bytes();before=_sha256_bytes(original)
                payload=_merge_ini_keys(original,layer)
                backup_dir=Path(base)/'controller-backups'/rom_id
                backup=backup_dir/(str(int(time.time()*1000))+'-controls.ini')
                _atomic_write(backup,original,0o600)
                mode=stat.S_IMODE(target.stat().st_mode)
            else:
                payload=layer;mode=0o600
            _atomic_write(target,payload,mode)
        elif adapter=='cemu':
            root=_cemu_root(home,args).resolve();home_root=Path(home).resolve()
            if not within(root,home_root) or root.is_symlink():
                raise ValueError('Destination des profils Cemu invalide')
            target=(root/'controller0.xml').resolve()
            owners=db.query("SELECT rom_id FROM controller_profiles WHERE adapter='cemu' AND rom_id<>?",(rom_id,))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'Les profils globaux Cemu sont déjà préparés pour un autre jeu ; restaurez-les d’abord'}
            expected=[((root/f'controller{player}.xml').resolve(),
                       _cemu_payload(player,order[player],layouts[player],mappings[player]))
                      for player in range(players)]
            managed={path for path,_ in expected}
            existing=[]
            for path in root.glob('controller[0-7].xml') if root.is_dir() else ():
                if path.is_symlink() or not path.is_file() or path.stat().st_size>1024*1024:
                    raise ValueError('Profil Cemu existant invalide')
                existing.append(path.resolve())
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+'-cemu.json')
            snapshot={'files':{path.name:path.read_text(encoding='utf-8') for path in existing}}
            original=(json.dumps(snapshot,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
            before=_sha256_bytes(original);_atomic_write(backup,original,0o600)
            for path in existing:
                if path not in managed: path.unlink()
            for path,data in expected: _atomic_write(path,data,0o600)
            payload=expected[0][1]
            # Cemu opens its mouse-driven « Getting started » wizard instead of the
            # game while settings.xml is absent; a controller-only player cannot get
            # past it (test machine, 16/11/2026). This explicit preparation creates the
            # minimal file Cemu then completes with its defaults; an existing one
            # is never touched.
            settings=root.parent/'settings.xml'
            if not settings.exists() and not settings.is_symlink() and within(settings.parent,home_root):
                _atomic_write(settings,CEMU_FIRST_RUN_SETTINGS,0o644)
        elif adapter in ('melonDS','azahar'):
            if players!=1:
                raise ValueError('Une seule manette locale est prise en charge pour cette console')
            relatives,app=((_MELONDS_TARGETS,'net.kuribo64.melonDS') if adapter=='melonDS' else
                           (_AZAHAR_TARGETS,'org.azahar_emu.Azahar'))
            own=_first_existing(home,relatives,args,app)
            between=[Path(home).joinpath(*own.relative_to(home).parts[:index]) for index in range(1,len(own.relative_to(home).parts))]
            if not own.exists() and not own.is_symlink() and not any(part.is_symlink() for part in between):
                # Never started yet: a file with ROMDeck's keys only; the emulator completes it with its defaults. Azahar
                # needs the profile count, or it reads none and makes its keyboard profile again (test machine, 01/12/2026).
                _atomic_write(own,b'[Controls]\nprofile=0\nprofiles\\size=1\n' if adapter=='azahar' else b'',0o644)
            target,mode=_safe_target(own,home)
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale de l’émulateur est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            original=target.read_bytes();before=_sha256_bytes(original)
            layer=(_melonds_payload(order[0],mappings[0]) if adapter=='melonDS'
                   else _azahar_payload(order[0],mappings[0]))
            payload=_merge_ini_keys(original,layer)
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+('-melonDS.toml' if adapter=='melonDS' else '-qt-config.ini'))
            _atomic_write(backup,original,0o600)
            _atomic_write(backup.with_name(backup.name+'.expected'),payload,0o600)
            _atomic_write(target,payload,mode)
        elif adapter=='rmg':
            if system!='n64' or players>4:
                raise ValueError('RMG prend en charge une à quatre manettes Nintendo 64')
            own=_first_existing(home,_RMG_TARGETS,args,'com.github.Rosalie241.RMG')
            between=[Path(home).joinpath(*own.relative_to(home).parts[:index]) for index in range(1,len(own.relative_to(home).parts))]
            if not own.exists() and not own.is_symlink() and not any(part.is_symlink() for part in between):
                _atomic_write(own,b'',0o644)   # never started: ROMDeck's sections only, RMG adds its defaults
            target,mode=_safe_target(own,home)
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale de RMG est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            original=target.read_bytes();before=_sha256_bytes(original)
            payload=_merge_ini_keys(original,_rmg_payload(players))
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+'-mupen64plus.cfg')
            _atomic_write(backup,original,0o600)
            _atomic_write(backup.with_name(backup.name+'.expected'),payload,0o600)
            _atomic_write(target,payload,mode)
        elif adapter=='punes':
            if system!='nes' or players>2:
                raise ValueError('puNES : une ou deux manettes NES (Four Score à régler dans puNES pour trois ou quatre joueurs)')
            pads=_punes_pads()
            if len(pads)<=max(order):
                raise ValueError('puNES ne voit pas toutes les manettes choisies : branchez-les puis recommencez')
            chosen=[pads[index] for index in order]
            if len(set(chosen))<len(chosen):
                raise ValueError('Ces manettes ont la même identité pour puNES, qui les confondrait : un seul joueur possible')
            own=_first_existing(home,_PUNES_TARGETS,args,'io.github.punesemu.puNES')
            between=[Path(home).joinpath(*own.relative_to(home).parts[:index]) for index in range(1,len(own.relative_to(home).parts))]
            if not own.exists() and not own.is_symlink() and not any(part.is_symlink() for part in between):
                _atomic_write(own,b'',0o644)   # never started: ROMDeck's keys only, puNES adds its defaults
            target,mode=_safe_target(own,home)
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale de puNES est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            original=target.read_bytes();before=_sha256_bytes(original)
            payload=_punes_merge(original,chosen)
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+'-input.cfg')
            _atomic_write(backup,original,0o600)
            _atomic_write(backup.with_name(backup.name+'.expected'),payload,0o600)
            _atomic_write(target,payload,mode)
        elif adapter=='eden':
            target,mode=_safe_target(_eden_target(home,args),home)
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale Eden est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            original=target.read_bytes();before=_sha256_bytes(original)
            devices=_eden_devices()
            if len(devices)<=max(order):
                raise ValueError('Eden ne voit pas toutes les manettes sélectionnées via SDL : branchez-les puis recommencez')
            layer=_eden_payload(players,order,layouts,mappings,devices)
            payload=_merge_ini_keys(original,layer)
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+'-eden.ini')
            _atomic_write(backup,original,0o600)
            _atomic_write(backup.with_name(backup.name+'.expected'),payload,0o600)
            _atomic_write(target,payload,mode)
        elif adapter=='dolphin-emu':
            if system not in ('gc','wii') or players>4:
                raise ValueError('Le profil Dolphin certifié prend en charge une à quatre manettes GameCube')
            target=Path(base)/'controller-profiles'/rom_id/'dolphin-controller-profile.json'
            _clear_untracked(base,rom_id,target,'Un profil Dolphin ROMDeck non suivi existe déjà pour ce jeu')
            meta=_dolphin_prepare(db,rom_id,home,executable,args,players,order,system,layouts,mappings,base)
            launch_args=meta['arguments']
            payload=(json.dumps({'adapter':version,'system':system,'players':players,'order':order,
                                 'layout':layout,'layouts':layouts,'mappings':mappings,**meta},
                                ensure_ascii=True,sort_keys=True,separators=(',',':'))+'\n').encode()
            _atomic_write(target,payload,0o600)
        elif adapter=='stella':
            if system!='atari2600':
                raise ValueError('Le profil Stella certifié est limité à l’Atari 2600')
            target=Path(base)/'controller-profiles'/rom_id/'stella-controller-cli.json'
            _clear_untracked(base,rom_id,target,'Un profil Stella ROMDeck non suivi existe déjà pour ce jeu')
            launch_args=_stella_arguments(layout)
            payload=(json.dumps({'adapter':version,'system':system,'players':players,'order':order,
                                 'layout':layout,'arguments':launch_args},
                                ensure_ascii=True,sort_keys=True,separators=(',',':'))+'\n').encode()
            _atomic_write(target,payload,0o600)
        elif adapter=='xemu':
            target=Path(base)/'controller-profiles'/rom_id/'xemu.toml'
            _clear_untracked(base,rom_id,target,'Un profil xemu non suivi existe déjà pour ce jeu')
            payload=_xemu_payload(bios_roots,home,args)
            _atomic_write(target,payload,0o600)
            launch_args=['-config_path',str(target.resolve())]
        elif adapter=='ryujinx':
            target,mode=_safe_target(_ryujinx_target(home,args),home)
            owners=db.query('SELECT rom_id FROM controller_profiles WHERE target_path=? AND rom_id<>?',
                            (str(target),rom_id))
            if owners and not _release_shared(db,base,owners):
                return {'ok':False,'state':'shared_config_in_use','prepared':False,'adapter':adapter,
                        'reason':'La configuration globale Ryubing est déjà préparée pour un autre jeu ; restaurez-la d’abord'}
            original=target.read_bytes();before=_sha256_bytes(original)
            payload=_ryujinx_payload(original,players,order,layout,layouts,mappings,tunings)
            backup_dir=Path(base)/'controller-backups'/rom_id
            backup=backup_dir/(str(int(time.time()*1000))+'-ryubing-Config.json')
            _atomic_write(backup,original,0o600)
            _atomic_write(backup.with_name(backup.name+'.expected'),payload,0o600)
            _atomic_write(target,payload,mode)
        else:
            if system!='psx' or players>8:
                raise ValueError('DuckStation prend en charge au plus huit joueurs locaux PlayStation')
            _ensure_duckstation_shared_dirs(home)
            target=Path(base)/'controller-profiles'/rom_id/'duckstation-xdg/duckstation/settings.ini'
            _clear_untracked(base,rom_id,target,'Un profil DuckStation ROMDeck non suivi existe déjà pour ce jeu')
            payload=_duckstation_payload(players,home,bios_roots,order,mappings)
            _atomic_write(target,payload,0o600)
        after=_sha256_file(target)
        _save(db,rom_id,adapter,version,players,order,layout,layouts,mappings,tunings,target,backup,before,after,launch_args)
        return {'ok':True,**status(db,rom_id),'unchanged':False,'repaired':repaired}


def launch_arguments(db: Database, rom_id: str):
    row=_active(db,rom_id)
    if not row: return []
    target=Path(row['target_path'])
    if not target.is_file() or not _profile_intact(row,target):
        raise RuntimeError('Le profil manettes a changé ; le réparer ou le restaurer avant lancement')
    try: values=json.loads(row['launch_args_json'] or '[]')
    except (TypeError,json.JSONDecodeError) as error:
        raise RuntimeError('Profil manettes invalide') from error
    if not isinstance(values,list) or len(values)>128 or any(not isinstance(x,str) or len(x)>500 for x in values):
        raise RuntimeError('Arguments du profil manettes invalides')
    return values


def launch_environment(db: Database, rom_id: str):
    """Return bounded environment overrides required by isolated profiles."""
    row=_active(db,rom_id)
    if not row or row['adapter_version'] not in DUCKSTATION_ISOLATED_VERSIONS: return {}
    target=Path(row['target_path'])
    if target.name!='settings.ini' or target.parent.name!='duckstation':
        raise RuntimeError('Profil DuckStation isolé invalide')
    return {'XDG_CONFIG_HOME':str(target.parent.parent.resolve())}


def merge_launch_arguments(configured, controller_args, rom_path: str) -> list[str]:
    """Merge a per-game controller layer without separating option operands.

    Dolphin's historical profile is ``-e {rom}``: inserting between those two
    values would make ``-e`` consume ``--config`` as the game path. Other known
    profiles either use a self-contained placeholder or a positional ROM.
    """
    values=[str(value) for value in (configured or [])]
    rom=Path(rom_path)
    suffix=rom.suffix.lower()
    scummvm=[]
    if suffix=='.scummvm':
        if rom.is_symlink() or not rom.is_file():
            raise RuntimeError('Manifeste ScummVM indisponible ou non fiable')
        try:
            size=rom.stat().st_size
            target=rom.read_text(encoding='ascii').strip()
        except (OSError,UnicodeError) as error:
            raise RuntimeError('Manifeste ScummVM illisible') from error
        if not 1<=size<=256 or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}',target):
            raise RuntimeError('Cible du manifeste ScummVM invalide')
        scummvm=[f'--path={rom.parent.resolve()}',target]
    placeholder=next((index for index,value in enumerate(values) if any(
      token in value for token in ('{rom}','{rom_dir}','{rom_name}'))),None)
    if placeholder is None:
        result=[*values,*controller_args,str(rom_path)]
        if suffix=='.elf' and '-batch' in result and '-elf' not in result:result.insert(-1,'-elf')
        return result
    insertion=placeholder
    if placeholder and values[placeholder-1] in ('-e','--exec','-dvd_path'):
        insertion=placeholder-1
    result=[]
    for index,value in enumerate(values):
        if index==insertion: result.extend(controller_args)
        if suffix=='.scummvm' and value=='{rom}':
            result.extend(scummvm)
        else:
            result.append(value.replace('{rom_dir}',str(rom.parent.resolve()))
                         .replace('{rom_name}',rom.stem).replace('{rom}',str(rom_path)))
    if suffix=='.scummvm':
        return result
    if str(rom_path) not in result:
        return result
    rom_index=result.index(str(rom_path))
    if suffix=='.elf' and '-batch' in result and '-elf' not in result:result.insert(rom_index,'-elf')
    return result
