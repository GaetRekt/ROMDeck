"""Install the small, data-driven launcher used by managed Steam shortcuts."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .database import Database
from .mgba import ensure_config as ensure_mgba_config
from .mame_ctrlr import ensure as ensure_mame_ctrlr


def _save_code() -> str:
    """the launcher's snapshot code is save_locations' own (one rule), with its bounds."""
    import inspect
    from . import save_locations as saves
    bounds=''.join(f'{name}={getattr(saves,name)!r}\n' for name in
                   ('SNAPSHOT_MAX_FILES','SNAPSHOT_SECONDS','SAVE_SETTLE_SECONDS','RECORD_MAX_FILES'))
    return bounds+inspect.getsource(saves.save_snapshot)+'\n'+inspect.getsource(saves.save_changes)


def _netplay_log_code() -> str:
    """the launcher opens each network session's RetroArch log with netplay_log's own code (one rule), with its bounds."""
    import inspect
    from . import netplay_log
    bounds=''.join(f'{name}={getattr(netplay_log,name)!r}\n' for name in ('SESSION_LOG_KEEP','SESSION_LOG_MAX_BYTES'))
    return bounds+inspect.getsource(netplay_log.open_session_log)


def ensure_launcher(db: Database) -> Path:
    """Create an executable launcher without embedding a ROM or emulator command."""
    directory=db.path.parent/'launchers'
    directory.mkdir(parents=True,exist_ok=True)
    target=directory/'romdeck-launcher'
    database=json.dumps(str(db.path.resolve()))
    status_directory=json.dumps(str((db.path.parent/'launch-status').resolve()))
    mgba_xdg=json.dumps(str(ensure_mgba_config(db.path.parent)))
    mame_ctrlr=json.dumps(str(ensure_mame_ctrlr(db.path.parent)))
    from .mame_computers import autoboot_table, media_table
    mame_media=json.dumps(json.dumps(media_table(),sort_keys=True))
    mame_autoboot=json.dumps(json.dumps(autoboot_table(),sort_keys=True))
    from .emulator_safety import RUN_CONFIRM_SECONDS
    save_code=_save_code()
    netplay_log_code=_netplay_log_code()
    source=f'''#!/usr/bin/env python3
import json
import hashlib
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time

DATABASE={database}
STATUS_DIRECTORY={status_directory}
MGBA_XDG_CONFIG_HOME={mgba_xdg}
MAME_CTRLR_DIRECTORY={mame_ctrlr}
MAME_MEDIA=json.loads({mame_media})
MAME_AUTOBOOT=json.loads({mame_autoboot})
PROC_ROOT="/proc"
RUN_CONFIRM_SECONDS={RUN_CONFIRM_SECONDS}
FLATPAK_APP_ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]*(?:\\.[A-Za-z0-9_-]+){{2,}}")
{save_code}
{netplay_log_code}

def vita3k_sfo(data):
    """TITLE_ID/APP_VER of a param.sfo, same rule as vita3k.sfo_values."""
    import struct
    values=dict()
    if len(data)<20 or data[:4]!=b"\\x00PSF": return values
    try:
        key_table,data_table,count=struct.unpack_from("<III",data,8)
        if count>256: return dict()
        for index in range(count):
            key_offset,_fmt,length,_maximum,offset=struct.unpack_from("<HHIII",data,20+index*16)
            start=key_table+key_offset;key=data[start:data.index(b"\\x00",start)].decode("ascii")
            if key in ("TITLE_ID","APP_VER"):
                values[key]=data[data_table+offset:data_table+offset+min(length,64)].split(b"\\x00",1)[0].decode("ascii")
    except (struct.error,ValueError,UnicodeError):
        return dict()
    return values if re.fullmatch(r"[A-Z0-9]{{9}}",values.get("TITLE_ID","")) else dict()

def vita3k_installed_args(args,rom_path):
    """Run an already installed .vpk by title ID: given the .vpk, Vita3K reinstalls it each time."""
    import zipfile
    try:
        with zipfile.ZipFile(rom_path) as archive:
            info=archive.getinfo("sce_sys/param.sfo")
            wanted=vita3k_sfo(archive.read(info)) if info.file_size<=65536 else dict()
    except (OSError,KeyError,zipfile.BadZipFile,RuntimeError):
        return args
    if not wanted: return args
    home=Path(os.environ.get("HOME") or Path.home())
    root=home/".local/share/Vita3K/Vita3K"
    try:
        for line in (home/".config/Vita3K/config.yml").read_text(encoding="utf-8").splitlines()[:400]:
            if line.startswith("pref-path:"):
                value=line.split(":",1)[1].strip().strip(chr(34)+chr(39))
                if value and Path(value).is_absolute() and Path(value).is_dir(): root=Path(value)
    except (OSError,UnicodeError):
        pass
    sfo=root/"ux0/app"/wanted["TITLE_ID"]/"sce_sys/param.sfo"
    try:
        installed=vita3k_sfo(sfo.read_bytes()) if sfo.is_file() and not sfo.is_symlink() and sfo.stat().st_size<=65536 else dict()
    except OSError:
        installed=dict()
    if not installed or installed.get("APP_VER")!=wanted.get("APP_VER"): return args
    index=args.index(rom_path)
    return [*args[:index],"-r",wanted["TITLE_ID"],*args[index+1:]]

def flatpak_app_running(app_id):
    """Same rule as runtime_process.flatpak_app_running: the app scope is the authority."""
    scope=re.compile(r"/app-flatpak-"+re.escape(app_id)+r"-\\d+\\.scope$")
    try: processes=list(Path(PROC_ROOT).glob("[0-9]*"))[:65536]
    except OSError: return False
    for process in processes:
        # Azahar's room server (azahar-room, opened by ROMDeck before the game) is not the emulator.
        try:
            if b"azahar-room" in (process/"cmdline").read_bytes()[:4096]: continue
        except OSError: pass
        try: cgroup=(process/"cgroup").read_bytes()[:8192].decode(errors="replace")
        except OSError: cgroup=""
        if any(scope.search(line.strip()) for line in cgroup.splitlines()): return True
        try: info=(process/"root/.flatpak-info").read_bytes()[:8192].decode(errors="replace")
        except OSError: continue
        section=""
        for line in info.splitlines():
            line=line.strip()
            if line.startswith("["): section=line
            elif section=="[Application]" and line.partition("=")[0].strip()=="name":
                if line.partition("=")[2].strip()==app_id: return True
                break
    return False

def remember_notice(title, message, kind):
    """Gamescope shows no notify-send: leave the last notice for the in-game panel (R-05)."""
    try:
        directory=Path(STATUS_DIRECTORY).parent/"launch-notices";directory.mkdir(parents=True,exist_ok=True)
        payload={{"schema":"romdeck.launch-notice.v1","romId":globals().get("rom_id",""),
                  "kind":kind,"title":str(title)[:80],"message":str(message)[:400],"at":time.time(),
                  "appId":str(globals().get("open_app_id",""))[:128]}}
        temporary=directory/".last.tmp"
        temporary.write_text(json.dumps(payload,ensure_ascii=False),encoding="utf-8")
        os.chmod(temporary,0o600);os.replace(temporary,directory/"last.json")
    except OSError:
        pass

def seal_matches(target):
    """The emulator rewrote its config on exit: accept it while ROMDeck's own values hold.
    Same rule as controllers._profile_intact (seal written by the backend)."""
    seal_file=Path(DATABASE).parent/"controller-seals"/(globals().get("rom_id","")+".json")
    try:
        if seal_file.is_symlink() or not seal_file.is_file() or seal_file.stat().st_size>524288: return False
        seal=json.loads(seal_file.read_text(encoding="utf-8"))
        if seal.get("schema")!=1 or seal.get("target")!=str(target) or target.stat().st_size>8388608: return False
        text=target.read_text(encoding="utf-8-sig")
        if seal.get("mode")=="json":
            def canonical(value):
                if isinstance(value,dict): return {{key:canonical(item) for key,item in value.items()}}
                if isinstance(value,list): return [canonical(item) for item in value]
                return {{"Back":"Minus","Start":"Plus","GamepadSDL3":"GamepadSDL2"}}.get(value,value) if isinstance(value,str) else value
            # Same rule as controllers.json_owned_match: keys a newer emulator adds on save are allowed; with
            # « prefix » (Gopher64's ports), a list ROMDeck owns only the start of may be longer.
            prefix=seal.get("prefix") is True
            def owned(current,expected):
                if isinstance(expected,dict):
                    return isinstance(current,dict) and all(key in current and owned(current[key],value) for key,value in expected.items())
                if isinstance(expected,list):
                    return (isinstance(current,list) and (len(current)==len(expected) or prefix and len(current)>len(expected))
                            and all(owned(a,b) for a,b in zip(current,expected)))
                return current==expected
            data=json.loads(text)
            return isinstance(data,dict) and owned(canonical(data.get(seal["key"])),seal["value"])
        if seal.get("mode")=="ini":
            current={{}};section=None
            for line in text.splitlines():
                match=re.match(r"^\\[([^]]+)\\]\\s*$",line.strip())
                if match: section=match.group(1);current.setdefault(section,{{}})
                elif section and "=" in line and not line.lstrip().startswith((";","#")):
                    key,value=line.split("=",1);current[section][key.strip()]=value.strip()
            values=seal.get("values")
            if not isinstance(values,dict) or not values: return False
            wrong={{(name,key):value for name,keys in values.items() for key,value in keys.items()
                    if current.get(name,{{}}).get(key)!=value}}
            if not wrong: return True
            # 21/11/2026 (Eden, two players): Steam removes its virtual pads before Eden saves on exit,
            # and Eden writes « player_N_connected=false » (and its « \\default » flag). Only those keys are put back; anything else
            # still refuses the launch.
            if not all(re.fullmatch(r"player_\\d+_connected|player_\\d+_\\w+\\\\default",key) and value is not None
                       and current.get(name,{{}}).get(key) is not None for (name,key),value in wrong.items()):
                return False
            out=[];section=None
            for line in text.splitlines(keepends=True):
                match=re.match(r"^\\[([^]]+)\\]\\s*$",line.strip())
                if match: section=match.group(1)
                elif section and "=" in line and not line.lstrip().startswith((";","#")):
                    key=line.split("=",1)[0].strip()
                    if (section,key) in wrong:
                        ending="\\n" if line.endswith("\\n") else ""
                        line=key+"="+wrong[(section,key)]+ending
                out.append(line)
            mode=target.stat().st_mode&0o777
            pending=target.with_name("."+target.name+".romdeck-heal")
            pending.write_text("".join(out),encoding="utf-8");os.chmod(pending,mode);os.replace(pending,target)
            return True
    except (OSError,ValueError,KeyError,AttributeError,TypeError):
        return False
    return False

# Devices that are not game controllers but that SDL takes for one (test console, 21/11/2026: an « Arduino RaspberryPi Pico »
# became PPSSPP's first controller and the player's pad came second; 22/11: « faut pas la prendre en compte »).
# Added to the list Steam already gives, never in place of it.
NOT_CONTROLLERS=("0x2e8a/0x00c0",)
def steam_pad_list_dropped():
    """two test consoles, 01/12/2026 (Mario Kart 8 Deluxe, Ryubing): with Steam Input on, Steam lists the real pads in
    SDL_GAMECONTROLLER_IGNORE_DEVICES so that games see only its virtual pad, but ROMDeck's Ryubing profile names the
    real pads (Config.json input_config ids): Ryubing found « No matching controllers ». For Ryubing, Steam's list is
    dropped (as SplitDeck 0.3.89 does); only devices that are not controllers stay hidden."""
    return ("ryubing" in probe or "ryujinx" in probe) and "org.ryujinx.ryujinx" not in probe

def ignored_devices():
    listed=([] if steam_pad_list_dropped() else
            [value for value in os.environ.get("SDL_GAMECONTROLLER_IGNORE_DEVICES","").split(",") if value])
    for device in NOT_CONTROLLERS:
        if device not in listed: listed.append(device)
    return ",".join(listed)

def fail(message, code):
    print("ROMDeck launcher: "+message, file=sys.stderr)
    remember_notice("ROMDeck",message,"failed")
    raise SystemExit(code)

def publish_version_status(state, message, requirements):
    """Keep Steam/Game Mode failures visible without trusting a shell."""
    payload={{
        "schema":"romdeck.launch-version-status.v1","romId":rom_id,
        "state":state,"message":message,"requirements":requirements[:16],
        "updatedAt":time.time(),
    }}
    try:
        directory=Path(STATUS_DIRECTORY);directory.mkdir(parents=True,exist_ok=True)
        target=directory/(rom_id+".json");temporary=directory/("."+rom_id+".tmp")
        temporary.write_text(json.dumps(payload,ensure_ascii=False),encoding="utf-8")
        os.chmod(temporary,0o600);os.replace(temporary,target)
    except OSError:
        pass
    if state in ("blocked","warning"): remember_notice("ROMDeck · version du jeu",message,state)
    notifier=shutil.which("notify-send")
    if notifier:
        try:
            subprocess.run([notifier,"ROMDeck · version du jeu",message],
                           stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL,timeout=3,check=False)
        except (OSError,subprocess.SubprocessError):
            pass

if len(sys.argv)!=2 or not re.fullmatch(r"[a-f0-9]{{32}}",sys.argv[1]):
    fail("invalid game identity", 64)
rom_id=sys.argv[1]
# Audit (07/12/2026): a missing, locked or damaged database ends in the translated notice, not a traceback.
connection=None
try:
    connection=sqlite3.connect("file:"+DATABASE+"?mode=ro",uri=True,timeout=5)
    connection.row_factory=sqlite3.Row
    row=connection.execute("""SELECT r.path,r.present,r.uninstalled_at,r.excluded_at,r.system AS rom_system,
      r.installed_version,r.version_source,
      COALESCE(ge.executable,e.executable) AS executable,
      COALESCE(ge.args_json,e.args_json) AS args_json,
      c.target_path AS controller_target,c.after_sha256 AS controller_sha256,
      c.launch_args_json AS controller_args,c.adapter_version AS controller_adapter
      FROM roms r LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id
      LEFT JOIN emulator_choices e ON e.system=r.system
      LEFT JOIN controller_profiles c ON c.rom_id=r.id WHERE r.id=?""",(rom_id,)).fetchone()
    requirements=connection.execute("""SELECT kind,component,required_version,source,enforcement
      FROM game_version_requirements WHERE rom_id=? ORDER BY kind,component,id LIMIT 64""",
      (rom_id,)).fetchall()
except sqlite3.Error:
    fail("ROMDeck database is unavailable", 75)
finally:
    try:
        if connection is not None: connection.close()
    except Exception: pass
# A row left « absent » while its card was out launches again once the file is back: the file decides, not
# the flag (robustness review, 24/12/2026). Uninstalled or excluded games stay refused.
def file_is_back(row):
    if row["uninstalled_at"] or row["excluded_at"] or not row["path"]: return False
    try: return Path(str(row["path"])).exists()
    except OSError: return False
if row is None or not row["executable"] or not (row["present"] or file_is_back(row)):
    fail("game is not launchable", 66)
installed=str(row["installed_version"] or "").strip()
installed_source=str(row["version_source"] or "").strip() or "source inconnue"
version_issues=[]
blocking=[]
for requirement in requirements:
    required=str(requirement["required_version"] or "").strip()
    compatible=bool(installed) and installed.casefold()==required.casefold()
    if compatible:
        continue
    state="inconnue" if not installed else "incompatible"
    item={{
        "kind":str(requirement["kind"] or "")[:16],
        "component":str(requirement["component"] or "")[:120],
        "installedVersion":installed[:80],"installedVersionSource":installed_source[:120],
        "requiredVersion":required[:80],"source":str(requirement["source"] or "")[:240],
        "enforcement":str(requirement["enforcement"] or "")[:16],"state":state,
    }}
    version_issues.append(item)
    if item["enforcement"]=="block":
        blocking.append(item)
if blocking:
    first=blocking[0]
    message=(f'{{first["component"]}} exige {{first["requiredVersion"]}} '
             f'(installée : {{installed or "inconnue"}} ; source : {{first["source"]}}). '
             'Lancement bloqué avant démarrage de l’émulateur.')
    publish_version_status("blocked",message,version_issues)
    fail(message,78)
if version_issues:
    first=version_issues[0]
    message=(f'Avertissement : {{first["component"]}} exige {{first["requiredVersion"]}} '
             f'(installée : {{installed or "inconnue"}} ; source : {{first["source"]}}).')
    publish_version_status("warning",message,version_issues)
elif (Path(STATUS_DIRECTORY)/(rom_id+".json")).exists():
    # A requirement since removed must not leave « blocked » behind (test machine, 16/11/2026).
    publish_version_status("ready","",[])
# ROMDeck found that this game will not reach play (missing BIOS, emulator never set
# up): say so in Game Mode, where an emulator quitting or opening a wizard explains
# nothing (test machine, 17/11/2026). A note is dropped once what it names is fixed; the
# emulator still decides.
def note_still_true(note):
    if note.get("kind")=="setup":
        if row["controller_adapter"]: return False
        pattern=str(note.get("pattern") or "")
        for value in (note.get("settings") or [])[:8]:
            path=Path(str(value))
            try:
                if path.is_file() and not path.is_symlink():
                    if not pattern or re.search(pattern,path.read_text(encoding="utf-8",errors="replace")[:262144]):
                        return False
            except (OSError,re.error):
                continue
        return True
    names=[name for name in (note.get("files") or [])[:8] if isinstance(name,str) and re.fullmatch(r"[A-Za-z0-9_.+ -]{{1,80}}",name)]
    bases=[Path(value) for value in (note.get("roots") or [])[:16] if isinstance(value,str)]
    return not any((base/name).exists() or (base/"dc"/name).exists() for base in bases for name in names)
try:
    blocker_file=Path(STATUS_DIRECTORY).parent/"launch-blockers"/(rom_id+".json")
    if blocker_file.is_file() and not blocker_file.is_symlink() and blocker_file.stat().st_size<=16384:
        blocker=json.loads(blocker_file.read_text(encoding="utf-8"))
        notes=blocker.get("notes") if isinstance(blocker.get("notes"),list) else [{{
            "kind":"bios","title":"ROMDeck · BIOS manquant",
            "message":str(blocker.get("reason") or "BIOS requis introuvable")+". Ouvrir la fiche du jeu dans ROMDeck pour l’installer.",
            "files":blocker.get("files"),"roots":blocker.get("roots")}}]
        notifier=shutil.which("notify-send")
        for note in notes[:4]:
            if not isinstance(note,dict) or not note_still_true(note): continue
            message=str(note.get("message") or "")[:400]
            remember_notice(str(note.get("title") or "ROMDeck"),message,"note")
            if notifier:
                subprocess.run([notifier,str(note.get("title") or "ROMDeck")[:80],message],stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3,check=False)
            print("ROMDeck launcher: "+message,file=sys.stderr)
except (OSError,ValueError,subprocess.SubprocessError):
    pass
rom=Path(row["path"])
emulator=Path(row["executable"])
if not rom.is_file() or not emulator.is_file() or not os.access(emulator,os.X_OK):
    fail("game or emulator is unavailable", 66)
try:
    configured=json.loads(row["args_json"])
except (TypeError,ValueError):
    fail("invalid emulator profile", 65)
if not isinstance(configured,list) or len(configured)>20 or any(not isinstance(item,str) or len(item)>200 for item in configured):
    fail("invalid emulator profile", 65)
rom_path=str(rom.resolve())
# Dolphin bound-checks each DOL section padded to 32 bytes and silently refuses
# a file that ends short ("Failed to init core"). Same rule as
# romdeck.cartridge.derived_padded_dol: zero padding on a derived copy.
if (rom.suffix.lower()==".dol" and not rom.is_symlink()
        and any("dolphin" in value.lower() for value in [str(emulator),*configured])):
    with rom.open("rb") as stream:
        header=stream.read(0x100)
    if len(header)==0x100:
        size=rom.stat().st_size
        words=[int.from_bytes(header[index:index+4],"big") for index in range(0,216,4)]
        required=max([offset+((length+31)&~31) for offset,length in zip(words[0:18],words[36:54]) if length]+[0])
        if size<required<=size+31 and re.fullmatch(r"[0-9a-f]{{32}}",rom_id):
            derived=Path(DATABASE).parent/"derived";derived.mkdir(mode=0o700,exist_ok=True)
            target=derived/(rom_id+".dol");temporary=derived/(".dol-"+rom_id+"-"+str(os.getpid()))
            temporary.write_bytes(rom.read_bytes()+bytes(required-size))
            os.chmod(temporary,0o600);os.replace(temporary,target)
            rom_path=str(target.resolve())
# cap32 loads GX4000 cartridges only from a RIFF "AMS!" container; No-Intro
# dumps are raw .bin banks. Same rule as romdeck.cartridge.derived_cpr.
if rom.suffix.lower()==".bin" and any(re.search(r"(^|/)cap32_libretro\\.so$",value) for value in configured):
    raw=rom.read_bytes() if not rom.is_symlink() and rom.stat().st_size<=16384*32 else b""
    if not raw or len(raw)%16384 or not re.fullmatch(r"[0-9a-f]{{32}}",rom_id):
        fail("unexpected GX4000 cartridge size",65)
    chunks=b"".join(b"cb%02d"%index+(16384).to_bytes(4,"little")+raw[offset:offset+16384]
                    for index,offset in enumerate(range(0,len(raw),16384)))
    derived=Path(DATABASE).parent/"derived";derived.mkdir(mode=0o700,exist_ok=True)
    target=derived/(rom_id+".cpr");temporary=derived/(".cpr-"+rom_id+"-"+str(os.getpid()))
    temporary.write_bytes(b"RIFF"+(4+len(chunks)).to_bytes(4,"little")+b"AMS!"+chunks)
    os.chmod(temporary,0o600);os.replace(temporary,target)
    rom_path=str(target.resolve())
    # cap32 needs the 6128+ model for a cartridge: game-specific options for this
    # derived content only (romdeck.cartridge.ensure_cpr_core_options).
    config=(Path.home()/".var/app/org.libretro.RetroArch/config/retroarch" if "org.libretro.RetroArch" in configured
            else Path.home()/".config/retroarch")/"config"/"cap32"
    options=config/(rom_id+".opt")
    if not options.exists() and not options.is_symlink():
        lines=[]
        base=config/"cap32.opt"
        try:
            if base.is_file() and not base.is_symlink() and base.stat().st_size<=65536:
                lines=[line for line in base.read_text(encoding="utf-8",errors="replace").splitlines()
                       if line.strip() and not line.startswith("cap32_model ")]
            config.mkdir(parents=True,exist_ok=True)
            pending=config/(".opt-"+rom_id+"-"+str(os.getpid()))
            pending.write_text("\\n".join([*lines,'cap32_model = "6128+"'])+"\\n",encoding="utf-8")
            os.chmod(pending,0o600);os.replace(pending,options)
        except OSError:
            pass
controller_args=[]
if row["controller_target"]:
    controller_target=Path(row["controller_target"])
    if not controller_target.is_file():
        fail("controller profile is unavailable", 66)
    digest=hashlib.sha256()
    with controller_target.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            digest.update(chunk)
    if digest.hexdigest()!=row["controller_sha256"] and not seal_matches(controller_target):
        fail("controller profile changed after preparation", 65)
    try:
        controller_args=json.loads(row["controller_args"] or "[]")
    except (TypeError,ValueError):
        fail("invalid controller profile", 65)
    if not isinstance(controller_args,list) or len(controller_args)>128 or any(not isinstance(item,str) or len(item)>500 for item in controller_args):
        fail("invalid controller profile", 65)
# BIOS layers published by the backend (launch-layers.json): the same RetroArch
# system directory and Flycast BIOS/content paths as a direct ROMDeck launch.
layer_args=[];layer_root=None;mame_devices=None
try:
    layers=json.loads((Path(DATABASE).parent/"launch-layers.json").read_text(encoding="utf-8"))
except (OSError,ValueError):
    layers={{}}
# test machine, 01/12/2026: ROMDeck's portable emulators start through ~/Applications/<Name>.AppDir/AppRun, so the name alone
# (« apprun ») hid which emulator it was: xemu got no -config_path, Amiberry no Kickstart, Flycast no BIOS folder. The
# AppDir's name joins the probe (« xemu.appdir », « amiberry.appdir »…).
probe=" ".join([emulator.name.lower(),*([emulator.parent.name.lower()] if emulator.name.lower()=="apprun" else []),
                *[str(value).lower() for value in configured[:4]]])
# Amiberry: an AGA/A1200 or A600 game installed as an Amiga 500 gets its own model
# (same rule as emulators.amiberry_game_model), before its Kickstart is chosen.
if "amiberry" in probe and "--model" in configured and configured.index("--model")+1<len(configured):
    model_index=configured.index("--model")+1
    if configured[model_index]=="A500":
        lowered=rom.name.lower()
        for needle,model in (("(aga)","A1200"),("(a1200)","A1200"),("(a600)","A600")):
            if needle in lowered:
                configured=[*configured[:model_index],model,*configured[model_index+1:]];break
# Mesen only reads firmware from its own Firmware folder: it asked for disksys.rom
# although ROMDeck had installed it in its BIOS root (test machine, 17/11/2026). Copy each
# missing file there; an existing file is never replaced.
mesen=layers.get("mesen") if isinstance(layers,dict) else None
if ("mesen" in emulator.name.lower() or emulator.parent.name.lower()=="mesen.appdir") and isinstance(mesen,dict):
    target_dir=Path(str(mesen.get("root") or ""))
    names=[name for name in (mesen.get("names") or [])[:16] if isinstance(name,str) and re.fullmatch(r"[A-Za-z0-9_.-]{{1,64}}",name)]
    sources=[Path(value) for value in (mesen.get("sources") or [])[:16] if isinstance(value,str)]
    if target_dir.is_dir() and not target_dir.is_symlink():
        for name in names:
            target=target_dir/name
            if target.exists() or target.is_symlink():
                continue
            source=next((root/name for root in sources if (root/name).is_file() and not (root/name).is_symlink()),None)
            if source is None:
                continue
            try:
                temporary=target_dir/("."+name+".romdeck-"+str(os.getpid()))
                shutil.copyfile(source,temporary);os.chmod(temporary,0o644);os.replace(temporary,target)
            except OSError:
                pass
kind=("retroarch" if "retroarch" in probe else "flycast" if "flycast" in probe else "hatari" if "hatari" in probe
      else "amiberry" if "amiberry" in probe
      else "mame" if "org.mamedev.mame" in probe or emulator.name.lower()=="mame"
      else "xemu" if "xemu" in probe else "")
layer=layers.get(kind) if isinstance(layers,dict) and kind else None
if isinstance(layer,dict) and isinstance(layer.get("root"),str) and Path(layer["root"]).is_dir():
    layer_root=Path(layer["root"]).resolve()
    if kind=="hatari":
        tos=Path(str(layer.get("tos") or ""))
        if tos.is_file() and not tos.is_symlink() and tos.parent.resolve()==layer_root:
            layer_args=["--tos",str(tos.resolve())]
        else:
            layer_root=None
    elif kind=="amiberry":
        # The player's Kickstart for the configured model (-r, and -K for the CD32);
        # without it Amiberry boots its bundled AROS ROM.
        model=configured[configured.index("--model")+1] if "--model" in configured and configured.index("--model")+1<len(configured) else ""
        kickstarts=layer.get("kickstarts") if isinstance(layer.get("kickstarts"),dict) else {{}}
        files=[Path(value) for value in (kickstarts.get(model) or [])[:2] if isinstance(value,str)]
        if files and all(item.is_file() and not item.is_symlink() and item.parent.resolve()==layer_root for item in files):
            layer_args=["-r",str(files[0].resolve())]+(["-K",str(files[1].resolve())] if len(files)>1 else [])
        else:
            layer_root=None
    elif kind=="mame":
        # The BIOS folder joins -rompath after the arguments are expanded (below), with
        # ROMDeck's device sets renamed for MAME (emulators.mame_device_sets).
        if ";" in str(layer_root): layer_root=None
        devices=Path(str(layer.get("devices") or ""))
        mame_devices=(devices.resolve() if layer.get("devices") and devices.is_dir() and not devices.is_symlink()
                      and devices.resolve().is_relative_to(Path(DATABASE).parent.resolve()) and ";" not in str(devices) else None)
    elif kind=="xemu":
        # ROMDeck's own xemu config (MCPX, flash, writable disk). No Flatpak grant: the
        # folder is xemu's own data, which a read-only grant would make unwritable.
        extra=layer.get("args")
        if (isinstance(extra,list) and len(extra)==2 and extra[0]=="-config_path"
                and isinstance(extra[1],str) and Path(extra[1]).is_file()
                and "-config_path" not in controller_args and "-config_path" not in configured):
            layer_args=extra
        layer_root=None
    elif kind=="retroarch":
        extra=layer.get("args")
        if isinstance(extra,list) and len(extra)<=4 and all(isinstance(value,str) and len(value)<=500 for value in extra):
            layer_args=extra
    else:
        content=str(rom.parent.resolve())
        if not any(char in content+str(layer_root) for char in ("\\n","\\r","\\x00",",",";")):
            layer_args=["-config","config:Dreamcast.BiosPath="+str(layer_root)+",config:Dreamcast.ContentPath="+content]
elif kind=="retroarch" and isinstance(layer,dict):
    # 30/12/2026: no BIOS folder, the session file all the same (menu and quit combinations, image), as the page says.
    extra=layer.get("args")
    if isinstance(extra,list) and len(extra)<=4 and all(isinstance(value,str) and len(value)<=500 for value in extra):
        layer_args=extra
controller_args=[*layer_args,*controller_args]
# RetroArch keeps only the LAST --appendconfig value (retroarch.c, RA_OPT_APPENDCONFIG). The system
# layer and the players profile each brought one, so with pads prepared the system file and the
# netplay request joined to it were dropped (two test consoles, Mega Bomberman, 22/11/2026: the guest's
# places 3 and 4 never asked). One value, joined with '|', in the order they were given.
if kind=="retroarch" and controller_args.count("--appendconfig")>1:
    joined=[];merged=[];index=0
    while index<len(controller_args):
        if controller_args[index]=="--appendconfig" and index+1<len(controller_args):
            joined.append(controller_args[index+1]);index+=2
            if len(joined)==1: merged.extend(["--appendconfig",""])
            continue
        merged.append(controller_args[index]);index+=1
    merged[merged.index("--appendconfig")+1]="|".join(joined)
    controller_args=merged
# test machine, 21/11/2026 (18 Wheeler, two pads): under gamescope Dolphin's render window does not hold the
# input focus, and Dolphin dropped every pad, player 1 included. Background input, for this session only.
if "dolphin" in probe and not any(str(value).startswith("--config=Dolphin.Input.BackgroundInput") for value in [*configured,*controller_args]):
    controller_args=[*controller_args,"--config=Dolphin.Input.BackgroundInput=True"]
# test machine, 01/12/2026: puNES opens « puNES Initial Setup » (mouse/keyboard only) before any game when its profile has no
# puNES.cfg; an empty one is enough (emulator_install.ensure_punes_profile), an existing one is never touched.
# test machine, 01/12/2026: MesenCE never set up opens its first-run wizard; an empty JSON object lets it start the game (controllers.
# ensure_mesen_settings). Nothing written when MesenCE or Mesen 2 already has settings.
if "mesen" in probe:
    try:
        mesen_home=Path.home()/".config"
        if not any((mesen_home/name/"settings.json").exists() or (mesen_home/name/"settings.json").is_symlink() for name in ("MesenCE","Mesen2")) \
                and not (mesen_home/"MesenCE").is_symlink():
            (mesen_home/"MesenCE").mkdir(parents=True,exist_ok=True);(mesen_home/"MesenCE"/"settings.json").write_text("{{}}")
    except OSError:
        pass
if "punes" in probe:
    try:
        punes_cfg=Path.home()/".config/puNES/puNES.cfg"
        if not punes_cfg.exists() and not punes_cfg.is_symlink() and not punes_cfg.parent.is_symlink():
            punes_cfg.parent.mkdir(parents=True,exist_ok=True);punes_cfg.touch()
    except OSError:
        pass
# test machine, 01/12/2026: Cemu started with « -g » only kept its window and menu bar (File, Options…) over the game in Game
# Mode; « -f » (Cemu 2.x: fullscreen) for its games, unless the player's arguments already ask for it.
# First, not among the arguments inserted before the game: Cemu's « -g » takes the game as its value.
if "cemu" in probe and not any(value in ("-f","--fullscreen") for value in [*configured,*controller_args]):
    configured=["-f",*configured]
# two test consoles, 01/12/2026: Ryubing 1.3.3 asked « update to 1.4.0? » over the game, a window only a keyboard closes,
# and the screen stayed black behind it. ROMDeck keeps its emulators up to date itself: Ryubing's own check is hidden
# for its games (« --hide-updates », read in Ryubing 1.3.3). Not the old org.ryujinx build.
if ("ryubing" in probe or "ryujinx" in probe) and "org.ryujinx.ryujinx" not in probe and "--hide-updates" not in [*configured,*controller_args]:
    controller_args=[*controller_args,"--hide-updates"]
# test machine, 02/12/2026 (Banjo-Kazooie): a game asking for a profile gets Xenia's « Sign In » window. Once the player has made
# a profile there, Xenia signs it in but never saves « logged_profile_slot_0_xuid » (profile_manager.cc UpdateConfig only
# overrides it in memory), so the window came back at every launch. With exactly one profile and no slot 0 set by the
# player, it is signed in for this launch. Native Linux Xenia only (EmuDeck's Windows build runs through xenia.sh).
if "xenia" in probe and "xenia.sh" not in probe and ".exe" not in probe \
        and not any(str(value).startswith("--logged_profile_slot_0_xuid") for value in [*configured,*controller_args]):
    try:
        xenia_home=Path.home()/".local/share/Xenia"
        xenia_settings=xenia_home/"xenia-canary.config.toml"
        xenia_chosen=(re.search(r'(?m)^logged_profile_slot_0_xuid\\s*=\\s*"[0-9A-Fa-f]+"',
                                xenia_settings.read_text(encoding="utf-8",errors="replace"))
                      if xenia_settings.is_file() else None)
        xenia_profiles=([entry.name for entry in (xenia_home/"content").iterdir()
                         if re.fullmatch(r"[0-9A-F]{{16}}",entry.name) and (entry/"FFFE07D1"/"00010000"/entry.name).is_dir()]
                        if (xenia_home/"content").is_dir() else [])
        if not xenia_chosen and len(xenia_profiles)==1:
            controller_args=[*controller_args,"--logged_profile_slot_0_xuid="+xenia_profiles[0]]
    except OSError:
        pass
def atari_disk_needs_basic(path):
    """Same rule as cartridge.atari_disk_needs_basic: a DOS 2 disk holding a BASIC program and no machine-code file.
    test machine, 02/12/2026 (standalone Atari800 7.2.1): « Adventure Island » (ADVNTISL.BAS + AUTORUN.SYS) stopped on the
    DOS 2.5 menu, Atari800 starting without BASIC like most games want."""
    try:
        if path.suffix.lower()!=".atr" or path.is_symlink() or path.stat().st_size>16*1024*1024: return False
        with path.open("rb") as stream:
            header=stream.read(16)
            if len(header)<16 or header[0:2]!=b"\\x96\\x02": return False
            sector_size=int.from_bytes(header[4:6],"little")
            if sector_size not in (128,256): return False
            files=[]
            for sector in range(361,369):
                stream.seek(16+(sector-1)*128 if sector_size==128 else 16+3*128+(sector-4)*256)
                data=stream.read(128)
                if len(data)<128: return False
                for index in range(8):
                    entry=data[index*16:(index+1)*16]
                    if entry[0]==0: break
                    if entry[0]&0x80 or not entry[0]&0x40: continue
                    if any(byte<0x20 or byte>0x7e for byte in entry[5:16]): return False
                    files.append((entry[5:13].decode("ascii").strip(),entry[13:16].decode("ascii").strip()))
                else:
                    continue
                break
    except OSError:
        return False
    programs=[(name,ext) for name,ext in files if name not in ("DOS","DUP","AUTORUN")]
    return (any(ext=="BAS" for _,ext in programs)
            and not any(ext in ("COM","EXE","XEX","OBJ","BIN") for _,ext in programs))
if "atari800" in probe and "retroarch" not in probe and "-basic" not in [*configured,*controller_args] \
        and atari_disk_needs_basic(rom):
    controller_args=[*controller_args,"-basic"]
# Rendering chosen for this console (audit F-10, emulators.retroarch_render_layer): RetroArch
# keeps one --appendconfig value, so the ROMDeck system file and the rendering file are joined.
if kind=="retroarch" and isinstance(layers,dict):
    render=((layers.get("retroarch") or {{}}).get("render") or {{}}).get(str(row["rom_system"] or ""))
    if isinstance(render,list) and len(render)<=4 and all(isinstance(value,str) and len(value)<=500 for value in render):
        render=list(render)
        if "--appendconfig" in render and "--appendconfig" in controller_args[:-1]:
            at=controller_args.index("--appendconfig")+1;cut=render.index("--appendconfig")
            controller_args=[*controller_args[:at],controller_args[at]+"|"+render[cut+1],*controller_args[at+1:]]
            del render[cut:cut+2]
        controller_args=[*controller_args,*render]
# FBNeo loads a Neo Geo CD disc only through its `neocd` subsystem (emulators.RETROARCH_SUBSYSTEMS).
if kind=="retroarch" and "-L" in configured and configured.index("-L")+1<len(configured):
    subsystem={{("neogeocd","fbneo_libretro.so"):"neocd"}}.get(
        (str(row["rom_system"] or ""),Path(configured[configured.index("-L")+1]).name))
    if subsystem:
        controller_args=["--subsystem",subsystem,*controller_args]
# Netplay (netplay.py, 20/11/2026): a one-shot request written by ROMDeck just before Steam
# starts this game. Read once, for this ROM only, within its two minutes; RetroArch only.
netplay_file=Path(DATABASE).parent/"netplay-request.json"
netplay_session=None
dolphin_window=None
netplay_data=None
netplay_log_dir=None
# Eden's AppDir runs as « …/Eden.AppDir/AppRun »: the name alone hid it, so a hosted room was never
# published and DeckLink said « Non rejoignable » (two test consoles, Duck Game and Trine 4, 22/11/2026).
eden_path=any("eden" in part.lower() for part in emulator.parts)
netplay_kind=kind or ("dolphin-emu" if "dolphin" in probe else "eden" if "eden" in probe or eden_path
                      else "azahar" if "azahar" in probe else "ppsspp" if "ppsspp" in probe
                      else "ryujinx" if "ryujinx" in probe or "ryubing" in probe else "")
if netplay_kind in ("retroarch","flycast","dolphin-emu","eden","azahar","ppsspp","ryujinx") and netplay_file.is_file() and not netplay_file.is_symlink():
    try:
        netplay=json.loads(netplay_file.read_text(encoding="utf-8"))
    except (OSError,ValueError):
        netplay=None
    if (isinstance(netplay,dict) and netplay.get("rom_id")==rom_id and float(netplay.get("expires") or 0)>time.time()
            and (netplay.get("adapter") or "retroarch")==netplay_kind):
        try:
            netplay_file.unlink()
        except OSError:
            pass
        import ipaddress
        try:
            netplay_port=int(netplay.get("port") or 0)
        except (TypeError,ValueError):
            netplay_port=0
        import unicodedata
        # « Léa » → « Lea », not « La »: accents dropped before the filter.
        nick=re.sub(r"[^A-Za-z0-9 _.-]","",unicodedata.normalize("NFKD",str(netplay.get("nick") or "")).encode("ascii","ignore").decode("ascii"))[:24] or "ROMDeck"
        host=str(netplay.get("host") or "")
        try:
            private=ipaddress.ip_address(host).version==4 and ipaddress.ip_address(host).is_private and not ipaddress.ip_address(host).is_loopback
            public_ip=ipaddress.ip_address(host).version==4 and ipaddress.ip_address(host).is_global
        except ValueError:
            private=False;public_ip=False
        extra=[]
        if netplay_kind in ("eden","azahar","ppsspp","ryujinx"):
            # Ryubing LDN: ROMDeck wrote the session's group in Config.json (ryubing_ldn.py); nothing on the command line.
            # PPSSPP (PSP ad hoc): ROMDeck wrote the session's [Network] keys in ppsspp.ini (ppsspp_adhoc.py); the host's
            # ad hoc server is published and announced once it listens.
            # Eden joins its room from the game (« Direct Connect to Room », fields filled by ROMDeck): nothing
            # changes on the command line; the host's room is published and announced once it listens.
            if netplay.get("mode")=="host" and 1024<=netplay_port<=65535 and re.fullmatch(r"[a-f0-9]{{24}}",str(netplay.get("session_id") or "")):
                netplay_session=dict(rom_id=rom_id,session_id=netplay["session_id"],port=netplay_port,
                                     players=max(1,min(8,int(netplay.get("players") or 1))),
                                     # PSP by Internet: PPSSPP's public relay instead of this console's ad hoc server
                                     **(dict(relay=True) if netplay.get("relay") is True and netplay_kind=="ppsspp" else dict()))
        elif netplay_kind=="dolphin-emu":
            # Dolphin's netplay lives in its window only (netplay.WINDOW_ADAPTERS): its window opens, without the
            # game started, the game's folder in its list and the netplay settings filled in for this session.
            dolphin_window=["--config=Dolphin.General.ISOPaths=1","--config=Dolphin.General.ISOPath0="+str(rom.parent.resolve()),
                            "--config=Dolphin.NetPlay.TraversalChoice=direct","--config=Dolphin.NetPlay.Nickname="+nick]
            if 1024<=netplay_port<=65535:
                dolphin_window+=["--config=Dolphin.NetPlay.HostPort="+str(netplay_port),"--config=Dolphin.NetPlay.ConnectPort="+str(netplay_port)]
            # the session's own user folder (ROMDeck's, under netplay-data): this game's pads as global ones
            user_dir=Path(str(netplay.get("user_dir") or ""))
            sessions=(Path(DATABASE).parent/"netplay-data").resolve()
            if (user_dir.is_absolute() and user_dir.is_dir() and not user_dir.is_symlink()
                    and str(user_dir.resolve()).startswith(str(sessions)+os.sep)):
                dolphin_window=["-u",str(user_dir.resolve()),*dolphin_window]
                netplay_data=user_dir.resolve()
                # Only this game in the NetPlay list: the folder's first game was preselected (test machine, 23/11/2026: the
                # Wii folder's « 240p-suite » instead of The $1,000,000 Pyramid). A link in the session's own folder.
                games=netplay_data/"games"
                try:
                    games.mkdir(exist_ok=True)
                    for old in games.iterdir():
                        if old.is_symlink(): old.unlink()
                    (games/rom.name).symlink_to(rom.resolve())
                    dolphin_window=[("--config=Dolphin.General.ISOPath0="+str(games)) if item.startswith("--config=Dolphin.General.ISOPath0=")
                                    else item for item in dolphin_window]
                except OSError:
                    pass
            # Joined from DeckLink: the host's address is already in « Connect » (test console run, 22/11/2026: typed by hand).
            if netplay.get("mode")=="join" and private:
                dolphin_window+=["--config=Dolphin.NetPlay.Address="+host]
            # A public session chosen on the game's page: by its traversal host code, or at its public address.
            code=str(netplay.get("host_code") or "")
            if netplay.get("mode")=="join" and netplay.get("public") is True and re.fullmatch(r"[0-9A-Za-z]{{8}}",code) and not host:
                dolphin_window=[item for item in dolphin_window if item!="--config=Dolphin.NetPlay.TraversalChoice=direct"]
                dolphin_window+=["--config=Dolphin.NetPlay.TraversalChoice=traversal","--config=Dolphin.NetPlay.HostCode="+code]
            elif netplay.get("mode")=="join" and netplay.get("public") is True and public_ip:
                dolphin_window+=["--config=Dolphin.NetPlay.Address="+host]
            # Hosted: the room is published (written below) and announced to DeckLink once Dolphin listens.
            if netplay.get("mode")=="host" and 1024<=netplay_port<=65535 and re.fullmatch(r"[a-f0-9]{{24}}",str(netplay.get("session_id") or "")):
                netplay_session=dict(rom_id=rom_id,session_id=netplay["session_id"],port=netplay_port,
                                     players=max(1,min(8,int(netplay.get("players") or 1))))
        elif kind=="flycast":
            # Flycast's GGPO netplay (UDP 19713) is set by configuration overrides.
            ggpo=["-config","network:Enable=yes","-config","network:GGPO=yes"]
            if netplay.get("mode")=="host":
                extra=[*ggpo,"-config","network:ActAsServer=yes"]
            elif netplay.get("mode")=="join" and (private or (netplay.get("tunnel") is True and host=="127.0.0.1")):
                # Through DeckLink's tunnel, « 127.0.0.1 » makes Flycast bind 19712 and send to
                # 19713, where DeckLink relays (Flycast 2.5 core/network/ggpo.cpp).
                extra=[*ggpo,"-config","network:ActAsServer=no","-config","network:server="+host]
        elif 1024<=netplay_port<=65535 and netplay.get("mode")=="host":
            extra=["--host","--port",str(netplay_port),"--nick",nick]
        elif 1024<=netplay_port<=65535 and netplay.get("mode")=="join" and (private or (netplay.get("tunnel") is True and host=="127.0.0.1")
                                                                       or (netplay.get("public") is True and public_ip)):
            # A DeckLink tunnel (Internet play) is joined on this console's loopback only; a public RetroArch room
            # (lobby.libretro.com, chosen on the game's page) at its public address.
            extra=["--connect",host,"--port",str(netplay_port),"--nick",nick]
            # A public room behind RetroArch's relay: the address is the relay's, the session picks the room.
            mitm=str(netplay.get("mitm_session") or "")
            if netplay.get("public") is True and public_ip and re.fullmatch(r"[A-Za-z0-9+/=]{{8,64}}",mitm):
                extra.append("--mitm-session="+mitm)
        # two test consoles, 08/12/2026 (Mega Drive « Tourmaline », PicoDrive): the guest's RetroArch closed one second
        # after its start and its output said nothing (RetroArch logs only with --verbose). two test consoles, 22/12/2026:
        # nobody could tell which console was player 1 or 2, the host writing no log at all. Host and guest now log
        # each session to a file of their own, kept on this console only (launch-logs/netplay/<game>-<time>-<side>.log,
        # the last SESSION_LOG_KEEP, each bounded; netplay_log.open_session_log), read by get_netplay_session_log.
        if (extra and kind=="retroarch" and netplay.get("mode") in ("host","join")
                and re.fullmatch(r"[0-9a-f]{{32}}",rom_id)):
            netplay_log=open_session_log(Path(DATABASE).parent/"launch-logs"/"netplay",rom_id,
                                         "host" if netplay.get("mode")=="host" else "join")
            if netplay_log is not None:
                netplay_log_dir=netplay_log.parent
                extra=[*extra,"--verbose","--log-file",str(netplay_log)]
        config=str(netplay.get("config") or "")
        if kind=="retroarch" and extra and config and Path(config).is_file() and Path(config).parent.resolve()==Path(DATABASE).parent.resolve():
            if "--appendconfig" in controller_args[:-1]:
                at=controller_args.index("--appendconfig")+1
                controller_args=[*controller_args[:at],controller_args[at]+"|"+config,*controller_args[at+1:]]
            else:
                extra=[*extra,"--appendconfig",config]
        if extra and kind=="flycast" and re.fullmatch(r"[0-9a-f]{{32}}",rom_id):
            # GGPO checks that both sides start from the same game, BIOS and saved memory (NVMEM, EEPROM): a game
            # played before on one console only failed with « Peer verification failed » (two test consoles, 22/11/2026).
            # For this session only, Flycast keeps its data in an empty folder owned by ROMDeck; the player's own
            # saves are not touched, and the BIOS keeps coming from Dreamcast.BiosPath.
            session_data=Path(DATABASE).parent/"netplay-data"/rom_id
            try:
                if session_data.is_dir() and not session_data.is_symlink():
                    import shutil
                    shutil.rmtree(session_data)
                (session_data/"flycast").mkdir(parents=True,exist_ok=True)
                # The settings too (two test consoles, 22/11/2026, still « Peer verification failed »: emu.cfg decides
                # which devices and VMU exist and how many analog axes GGPO sends). Flycast's defaults on both sides.
                (session_data/"config"/"flycast").mkdir(parents=True,exist_ok=True)
                netplay_data=session_data.resolve()
                # emu.cfg can send the VMU memory cards and states elsewhere (test machine: ~/Emulation/saves/flycast), and
                # a VMU used before is part of what GGPO compares (22/11/2026): both go to the session folder too.
                session_flycast=str(netplay_data/"flycast")
                if not any(char in session_flycast for char in (",",";","\\n")):
                    extra=[*extra,"-config","config:Dreamcast.VMUPath="+session_flycast,
                           "-config","config:Dreamcast.SavestatePath="+session_flycast]
            except OSError:
                netplay_data=None
        if extra:
            controller_args=[*controller_args,*extra]
            if netplay.get("mode")=="host" and re.fullmatch(r"[a-f0-9]{{24}}",str(netplay.get("session_id") or "")):
                # Written just before the emulator starts (below): a launch refused by a later
                # check (emulator already open) must not leave a room behind.
                netplay_session=dict(rom_id=rom_id,session_id=netplay["session_id"],port=netplay_port,
                                     players=max(1,min(8,int(netplay.get("players") or 1))))
# MAME 2003-Plus writes hiscore.dat/artwork in <system>/mame2003-plus and
# segfaults when it cannot (test machine, 16/11/2026): only that folder is writable.
core_write_dir=None
if kind=="retroarch" and layer_root is not None and "-L" in configured:
    core_file=Path(configured[configured.index("-L")+1]).name if configured.index("-L")+1<len(configured) else ""
    folder={{"mame2003_plus_libretro.so":"mame2003-plus"}}.get(core_file)
    if folder:
        try:
            candidate=layer_root/folder
            if not candidate.is_symlink():
                candidate.mkdir(exist_ok=True)
                if candidate.is_dir() and not candidate.is_symlink(): core_write_dir=candidate.resolve()
        except OSError:
            core_write_dir=None
placeholder=next((index for index,item in enumerate(configured) if any(
    token in item for token in ("{{rom}}","{{rom_dir}}","{{rom_name}}"))),None)
if placeholder is None:
    args=[*configured,*controller_args,rom_path]
else:
    # Never between an option and its value: Dolphin `-e {{rom}}`, xemu `-dvd_path {{rom}}`.
    insertion=placeholder-1 if placeholder and configured[placeholder-1] in ("-e","--exec","-dvd_path") else placeholder
    args=[]
    for index,item in enumerate(configured):
        if index==insertion:
            args.extend(controller_args)
        if rom.suffix.lower()==".scummvm" and item=="{{rom}}":
            if rom.is_symlink():
                fail("untrusted ScummVM manifest",65)
            try:
                manifest_size=rom.stat().st_size
                scummvm_target=rom.read_text(encoding="ascii").strip()
            except (OSError,UnicodeError):
                fail("invalid ScummVM manifest",65)
            if not 1<=manifest_size<=256 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{{0,127}}",scummvm_target):
                fail("invalid ScummVM target",65)
            args.extend(["--path="+str(rom.parent.resolve()),scummvm_target])
        else:
            args.append(item.replace("{{rom_dir}}",str(rom.parent.resolve()))
                        .replace("{{rom_name}}",rom.stem).replace("{{rom}}",rom_path))
if dolphin_window is not None:
    # no batch mode and no game to start: Dolphin's window, where the player opens NetPlay
    kept=[];skip=False
    for item in args:
        if skip:
            skip=False;continue
        if item in ("-b","--batch"): continue
        if item in ("-e","--exec"):
            skip=True;continue
        if item==rom_path: continue
        kept.append(item)
    args=[*kept,*dolphin_window]
# 02/12/2026: MAME computers (mame_computers.py) take the media option of the game's file type (same rule as
# emulators.mame_media_arguments).
if "{{media}}" in args:
    media=MAME_MEDIA.get(str(row["rom_system"] or ""),dict()).get(rom.suffix.lower())
    if not media: fail("file type not supported by this MAME machine",65)
    args=[media if item=="{{media}}" else item for item in args]
    autoboot=MAME_AUTOBOOT.get(str(row["rom_system"] or ""),dict()).get(rom.suffix.lower())
    if autoboot and "-autoboot_command" not in args:
        args.extend(["-autoboot_delay",autoboot[0],"-autoboot_command",autoboot[1]])
if kind=="mame" and layer_root is not None and "-rompath" in args:
    rompath_index=args.index("-rompath")+1
    if rompath_index<len(args) and ";" not in args[rompath_index]:
        args[rompath_index]=args[rompath_index]+";"+str(layer_root)
        if mame_devices is not None: args[rompath_index]+=";"+str(mame_devices)
# Oric (GameSourceHub 0.1.358): a disk boots through the Microdisc controller instead of
# the tape command (same rule as emulators.oric_disk_arguments), and the gamepad gives the
# arrow keys, Space and Return through ROMDeck's own controller file.
if kind=="mame" and args and any(machine in args for machine in ("orica","oric1","studio2")):
    if "orica" in args and rom.suffix.lower()==".dsk" and "-cass" in args:
        oric=[];skip=0
        for item in args:
            if skip:
                skip-=1;continue
            if item in ("-autoboot_delay","-autoboot_command"):
                skip=1;continue
            oric.extend(("-ext","microdisc","-flop1") if item=="-cass" else (item,))
        args=oric
    if "-ctrlr" not in args and (Path(MAME_CTRLR_DIRECTORY)/"romdeck.cfg").is_file():
        args.extend(("-ctrlrpath",MAME_CTRLR_DIRECTORY,"-ctrlr","romdeck"))
# DuckStation boots a PS-EXE given as the positional boot filename; its current
# CLI has no -exe option ("Cannot use batch mode, because no boot filename").
if rom.suffix.lower()==".elf" and "-batch" in args and "-elf" not in args:
    args.insert(args.index(rom_path),"-elf")
if rom.suffix.lower()==".vpk" and "vita3k" in str(emulator).lower() and rom_path in args and "-r" not in args:
    args=vita3k_installed_args(args,rom_path)
# Amiberry: a floppy set's .m3u becomes disk 1 in DF0 plus the disk swapper
# (same rule as emulators.amiberry_playlist_arguments).
if rom.suffix.lower()==".m3u" and "amiberry" in probe and rom_path in args:
    try:
        lines=[line.strip() for line in rom.read_text(encoding="utf-8").splitlines()] if rom.stat().st_size<=8192 and not rom.is_symlink() else []
    except (OSError,UnicodeError):
        lines=[]
    names=[line for line in lines if line and not line.startswith("#")][:16]
    disks=[rom.parent/name for name in names if "/" not in name and name not in (".","..")]
    if disks and len(disks)==len(names) and all(disk.is_file() and not disk.is_symlink() and "," not in str(disk) for disk in disks):
        index=args.index(rom_path)
        args=[*args[:index],"-0",str(disks[0]),"-diskswapper="+",".join(str(disk) for disk in disks),*args[index+1:]]
# RPCS3 asks « unofficial Flatpak build? » at each start while FLATPAK_ID is set, « No »
# (quit) being the default: run it through `env -u FLATPAK_ID` in its own sandbox
# (same rule as emulators.rpcs3_without_flatpak_warning).
if "run" in args and "net.rpcs3.RPCS3" in args and not any(value.startswith("--command=") for value in args):
    rpcs3_index=args.index("net.rpcs3.RPCS3")
    if args.index("run")<rpcs3_index:
        args=[*args[:rpcs3_index],"--command=env","net.rpcs3.RPCS3","-u","FLATPAK_ID","rpcs3",*args[rpcs3_index+1:]]
# VICE: a VIC-20 cartridge named by its load address needs that address's option.
vic20_option={{".20":"-cart2",".40":"-cart4",".60":"-cart6",".a0":"-cartA",".b0":"-cartB"}}.get(rom.suffix.lower())
if vic20_option and "--command=xvic" in args and rom_path in args and vic20_option not in args:
    args.insert(args.index(rom_path),vic20_option)
if emulator.name.lower()=="flatpak" and "run" in args:
    run_index=args.index("run")
    app_id=next((value for value in args[run_index+1:run_index+33] if not value.startswith("-")),"")
    if FLATPAK_APP_ID.fullmatch(app_id) and flatpak_app_running(app_id):
        # Steam loses track of a Flatpak game once it moves into its own
        # scope; a second `flatpak run` would start an untracked instance.
        message=app_id+" est déjà ouvert ; quitter l’émulateur avant de relancer un jeu"
        # Console review, 12/12/2026, point 9: the notice names the open emulator, so the panel can offer to close it.
        open_app_id=app_id
        remember_notice("ROMDeck",message,"emulator-open")
        notifier=shutil.which("notify-send")
        if notifier:
            try:
                subprocess.run([notifier,"ROMDeck",message],stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3,check=False)
            except (OSError,subprocess.SubprocessError):
                pass
        fail(message,75)
    roots=[]
    for candidate in (Path(DATABASE).parent.resolve(),rom.parent.resolve(),layer_root):
        if candidate is None: continue
        if candidate not in roots: roots.append(candidate)
    # melonDS and mGBA write the save next to the ROM, Ryujinx opens a homebrew
    # NRO/NSO read-write: only the game's own directory is writable.
    # MAME opens an Oric tape or disk read-write and stops on a read-only folder
    # (« Read-only file system », test machine 21/11/2026), without falling back to read-only.
    writable_game=(app_id in ("net.kuribo64.melonDS","io.mgba.mGBA")
                   or (app_id in ("io.github.ryubing.Ryujinx","org.ryujinx.Ryujinx") and rom.suffix.lower() in (".nro",".nso"))
                   or (app_id=="org.mamedev.MAME" and "orica" in args and rom.suffix.lower() in (".tap",".dsk"))
                   # 03/12/2026 (test machine, Dragon 32 « 3D Lunattack », .cas): same for the catalogue's MAME computers
                   # (mame_computers.py), whose tapes and disks MAME also opens read-write.
                   or (app_id=="org.mamedev.MAME" and rom.suffix.lower() in MAME_MEDIA.get(str(row["rom_system"] or ""),dict())))
    writable={{rom.parent.resolve()}} if writable_game else set()
    grants=[]
    for root in roots:
        grant=f"--filesystem={{root}}" if root in writable else f"--filesystem={{root}}:ro"
        if grant not in args: grants.append(grant)
    if core_write_dir is not None and f"--filesystem={{core_write_dir}}" not in args:
        grants.append(f"--filesystem={{core_write_dir}}")
    # ROMDeck's chosen RetroArch save folder must stay writable inside the sandbox.
    save_layer=str((layer or {{}}).get("saves") or "") if kind=="retroarch" and isinstance(layer,dict) else ""
    if save_layer.startswith("/") and Path(save_layer).is_dir() and not Path(save_layer).is_symlink():
        if f"--filesystem={{save_layer}}" not in args: grants.append(f"--filesystem={{save_layer}}")
    # SDL hands controllers to a window only while it holds the focus (see below).
    if not any(str(value).startswith("--env=SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS") for value in args):
        grants.append("--env=SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1")
    if netplay_data is not None and f"--filesystem={{netplay_data}}" not in args:
        grants.append(f"--filesystem={{netplay_data}}")
    # A RetroArch netplay guest's log (above): its own folder is writable, ROMDeck's data folder stays read-only.
    if netplay_log_dir is not None and f"--filesystem={{netplay_log_dir}}" not in args:
        grants.append(f"--filesystem={{netplay_log_dir}}")
    if not any(str(value).startswith("--env=SDL_GAMECONTROLLER_IGNORE_DEVICES") for value in args):
        grants.append("--env=SDL_GAMECONTROLLER_IGNORE_DEVICES="+ignored_devices())
    args[run_index+1:run_index+1]=grants
    # Flatpak sets XDG_DATA_HOME inside the sandbox whatever --env says (test machine, 22/11/2026: Flycast kept reading
    # ~/.var/app/org.flycast.Flycast/data): the session folder goes through `env`, as RPCS3's FLATPAK_ID above.
    if netplay_data is not None and app_id=="org.flycast.Flycast" and "--command=env" not in args:
        at=args.index(app_id,run_index)
        args=[*args[:at],"--command=env",app_id,"XDG_DATA_HOME="+str(netplay_data),"XDG_CONFIG_HOME="+str(netplay_data/"config"),"flycast",*args[at+1:]]
runtime=Path.home()/".local/share/romdeck-runtime/dotnet"
if (emulator.name.lower()=="apprun" or any(part.lower().endswith(".appdir") for part in emulator.parts)) and (runtime/"dotnet").is_file():
    os.environ.setdefault("DOTNET_ROOT",str(runtime))
    os.environ["PATH"]=str(runtime)+os.pathsep+os.environ.get("PATH","")
if emulator.name.lower()=="mgba" or (emulator.name.lower()=="apprun" and emulator.parent.name.lower()=="mgba.appdir"):
    os.environ["XDG_CONFIG_HOME"]=MGBA_XDG_CONFIG_HOME
if any(part.lower()=="lichiibc250.appdir" for part in emulator.parts):
    # Lichii BC-250 keeps its own qt-config.ini (it rewrote Eden's, test console 30/11/2026); ROMDeck seeds it at install.
    lichii_config=Path.home()/".config/romdeck-lichii"
    if lichii_config.is_symlink():
        fail("unexpected Lichii settings folder",65)
    (lichii_config/"eden").mkdir(parents=True,exist_ok=True,mode=0o700)
    os.environ["XDG_CONFIG_HOME"]=str(lichii_config)
if (emulator.name.lower().startswith("eden") and emulator.suffix.lower()==".appimage") or any(
        part.lower()=="eden.appdir" for part in emulator.parts):
    # ROMDeck pins and updates the AppImage itself.  Eden's bundled updater
    # otherwise starts a background prompt that is unsuitable in Game Mode.
    os.environ["DISABLE_AUTO_UPDATES"]="1"
if row["controller_adapter"] in ("duckstation-xdg-sdl-v2","duckstation-xdg-sdl-v3"):
    target=Path(row["controller_target"])
    if target.name!="settings.ini" or target.parent.name!="duckstation":
        fail("invalid isolated DuckStation profile",65)
    os.environ["XDG_CONFIG_HOME"]=str(target.parent.parent.resolve())
# The database is opened read-only here: a launch from the Steam library is left as an
# empty event file that the plugin turns into « recently played » (test machine, 16/11/2026:
# games started from Steam never reached the Home tab).
try:
    events=Path(STATUS_DIRECTORY).parent/"launch-events"
    events.mkdir(mode=0o700,exist_ok=True)
    (events/(rom_id+"."+str(time.time_ns()))).write_bytes(b"")
except OSError:
    pass
if netplay_session:
    try:
        session_path=Path(DATABASE).parent/"netplay-session.json"
        temporary=session_path.with_name(".netplay-session.json.tmp")
        temporary.write_text(json.dumps(dict(netplay_session,started=time.time())),encoding="utf-8")
        os.replace(temporary,session_path)
    except OSError:
        pass
# test machine, 21/11/2026 (PSP, PPSSPP): under gamescope the emulator's window does not always hold the
# input focus, and SDL then hands it no controller event at all (same cause as Dolphin's background
# input). Allowed for this process only; the emulator's own settings are not changed.
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS","1")
def wait_for_steam_pads(limit=6.0, root=Path("/sys/class/input")):
    """test console, 02/12/2026 (GoldenEye, RMG Flatpak 0.9.1): RMG opens its controllers once, when emulation starts
    (RMG-Input InitiateControllers), and an « Automatic » port with no pad yet falls back to the keyboard for the whole
    session. Steam creates its virtual pad (28de:11ff) as the game starts; RMG was quicker, and no input reached it.
    When Steam hides a pad that is plugged in (its SDL list), it will give its own: wait for it, a few seconds at most."""
    listed=set(value.strip().lower() for value in os.environ.get("SDL_GAMECONTROLLER_IGNORE_DEVICES","").split(",")
               if value.strip() and value.strip().lower() not in NOT_CONTROLLERS)
    start=time.monotonic()
    while True:
        present=set()
        for device in root.glob("event*/device"):
            try: present.add("0x"+(device/"id/vendor").read_text().strip().lower()+"/0x"+(device/"id/product").read_text().strip().lower())
            except OSError: continue
        if "0x28de/0x11ff" in present or not (present & listed) or time.monotonic()-start>=limit: return
        time.sleep(0.2)
if "rmg" in probe or "rosalie241" in probe:
    wait_for_steam_pads()
os.environ["SDL_GAMECONTROLLER_IGNORE_DEVICES"]=ignored_devices()
if steam_pad_list_dropped(): os.environ.pop("SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT",None)
# Console review, 12/12/2026, point 10: a RetroArch netplay guest (test console, 11/12/2026, Tourmaline) started without a
# display: « Failed to connect to Wayland server », then « Cannot open video driver ». Every launch gets the display of
# the Steam session it belongs to, like a launch from the Steam shortcut: when DISPLAY is missing or names no X socket,
# DISPLAY, XAUTHORITY and the runtime folder are read from this user's Steam process (read only, bounded).
def x_display_reachable(display):
    match=re.fullmatch(r":([0-9]+)(?:[.][0-9]+)?",str(display or ""))
    return bool(match) and Path("/tmp/.X11-unix/X"+match.group(1)).exists()
def session_display(proc_root=Path("/proc")):
    if x_display_reachable(os.environ.get("DISPLAY","")): return ""
    uid=os.getuid()
    try: processes=sorted((item for item in proc_root.glob("[0-9]*") if item.name.isdigit()),key=lambda item:int(item.name),reverse=True)[:65536]
    except OSError: return ""
    for process in processes:
        try:
            if process.stat().st_uid!=uid: continue
            if (process/"comm").read_text(errors="replace").strip().lower() not in ("steam","steamwebhelper"): continue
            raw=(process/"environ").read_bytes()[:262144]
        except OSError:
            continue
        values=dict()
        for entry in raw.split(b"\\0"):
            key,separator,value=entry.partition(b"=")
            if separator and len(value)<=4096: values[key.decode("ascii","replace")]=value.decode("utf-8","replace")
        display=values.get("DISPLAY","")
        if not x_display_reachable(display): continue
        os.environ["DISPLAY"]=display
        authority=values.get("XAUTHORITY","")
        if authority and Path(authority).is_file(): os.environ["XAUTHORITY"]=authority
        runtime="/run/user/"+str(uid)
        if values.get("XDG_RUNTIME_DIR")==runtime and Path(runtime).is_dir(): os.environ["XDG_RUNTIME_DIR"]=runtime
        return display
    return ""
session_display()
# Native emulators only: given to `flatpak` itself, XDG_DATA_HOME hides the user's Flatpak installation (« app … not
# installed », test machine 22/11/2026); a Flatpak emulator gets it through --env above.
if netplay_data is not None and kind=="flycast" and not (emulator.name.lower()=="flatpak" and "run" in args):
    os.environ["XDG_DATA_HOME"]=str(netplay_data);os.environ["XDG_CONFIG_HOME"]=str(netplay_data/"config")
# 01/12/2026 (test machine: openMSX closed at once and left no trace anywhere): the end of the emulator's own output for
# the last launch of each game, 256 KiB at most, in ROMDeck's data folder only (0600, never exported: it can hold
# paths and names). A small child keeps it while the game runs; it ends with the emulator's output.
# Audit (07/12/2026): the tail was rewritten every 2 s while the emulator wrote (Eden, Azahar, RPCS3: about
# 128 KiB/s of writes during the game), and a failed write ended the child, so the emulator then wrote into a closed
# pipe. The tail now stays in memory and is written at the end of the output, or at most every 30 s and only when it
# changed; a write that fails is tried again at the next window and the pipe is drained until EOF whatever happens.
OUTPUT_TAIL=262144
OUTPUT_WRITE_SECONDS=30
def copy_output(read_end,target,clock=time.monotonic):
    tail=bytearray();state=dict(changed=False,writing=False,writes=0,last=clock())
    def write_tail():
        if state["writing"] or not state["changed"]: return
        state["writing"]=True
        try:
            temporary=target.with_name(target.name+".tmp")
            descriptor=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
            with os.fdopen(descriptor,"wb") as out: out.write(bytes(tail[-OUTPUT_TAIL:]))
            os.replace(temporary,target);state["writes"]+=1;state["changed"]=False
        except Exception:
            pass
        finally:
            state["writing"]=False;state["last"]=clock()
    copy_output.flush=write_tail
    while True:
        try:
            chunk=os.read(read_end,65536)
        except OSError:
            chunk=b""
        if chunk:
            tail+=chunk;state["changed"]=True
            if len(tail)>2*OUTPUT_TAIL: del tail[:-OUTPUT_TAIL]
            if clock()-state["last"]>=OUTPUT_WRITE_SECONDS: write_tail()
            continue
        # End of the output: always written once, so an empty output replaces the previous launch's.
        if not state["writes"]: state["changed"]=True
        write_tail()
        return state["writes"]
def keep_output_tail():
    logs=Path(DATABASE).parent/"launch-logs"
    try:
        logs.mkdir(mode=0o700,exist_ok=True)
        read_end,write_end=os.pipe()
        child=os.fork()
    except OSError:
        return False
    if child==0:
        try:
            import signal
            os.close(write_end)
            # The child outlives the emulator's last write: a hang-up or Ctrl+C never closes the pipe under it, and
            # Steam's SIGTERM writes the tail at once, then the copy goes on until the emulator's output ends.
            signal.signal(signal.SIGHUP,signal.SIG_IGN);signal.signal(signal.SIGINT,signal.SIG_IGN)
            signal.signal(signal.SIGTERM,lambda *_: getattr(copy_output,"flush",lambda: None)())
            # Audit: an emulator still running RUN_CONFIRM_SECONDS after its launch has started: a record for
            # emulator_safety.confirm_runs (a pending emulator update is then confirmed). An output that ends earlier
            # (a crash, a refusal at start) leaves none.
            import threading
            started=time.time()
            def confirm_run():
                try:
                    runs=Path(DATABASE).parent/"launch-runs";runs.mkdir(mode=0o700,exist_ok=True)
                    record=runs/(rom_id+"."+str(time.time_ns())+".json")
                    record.write_text(json.dumps(dict(emulator=str(emulator.resolve()),started=started,
                                                      seconds=time.time()-started)),encoding="utf-8")
                except Exception:
                    pass
            confirm=threading.Timer(RUN_CONFIRM_SECONDS,confirm_run);confirm.daemon=True;confirm.start()
            copy_output(read_end,logs/(rom_id+".log"))
            confirm.cancel()
            # 30/12/2026: the « closed » notice is left by the supervisor below, which knows how the emulator ended
            # (a normal exit at 12 s with code 0 was reported as a launch that failed).
            try: record_saves(started)
            except Exception: pass
        except BaseException:
            try:
                while os.read(read_end,65536): pass
            except BaseException:
                pass
        os._exit(0)
    os.close(read_end);os.dup2(write_end,1);os.dup2(write_end,2);os.close(write_end)
    return True
# 21/12/2026: the files a standalone emulator creates or changes in its save folders during this game are this
# game's saves. Folders from save-watch.json (written by the plugin); RetroArch keeps per-ROM files and is not watched.
def watched_save_folders():
    if any("retroarch" in str(value).lower() for value in [emulator,*args[:4]]): return []
    try:
        source=Path(DATABASE).parent/"save-watch.json"
        if source.is_symlink() or not source.is_file() or source.stat().st_size>65536: return []
        data=json.loads(source.read_text(encoding="utf-8"))
        folders=[str(item.get("path") or "") for item in data.get("folders")[:32] if isinstance(item,dict)]
    except (OSError,ValueError,TypeError,AttributeError):
        return []
    return [folder for folder in folders if folder.startswith("/") and os.path.isdir(folder) and not os.path.islink(folder)]
try:
    save_folders=watched_save_folders()
    saves_before=save_snapshot(save_folders) if save_folders else None
except Exception:
    save_folders,saves_before=[],None
def record_saves(started):
    """After the emulator's output has ended: the launch record read by the plugin (save_locations.read_records)."""
    if saves_before is None: return
    time.sleep(SAVE_SETTLE_SECONDS)
    found=save_changes(saves_before,save_snapshot(save_folders))
    if found["state"]=="none": return
    records=Path(DATABASE).parent/"launch-saves";records.mkdir(mode=0o700,exist_ok=True)
    temporary=records/("."+rom_id+".tmp")
    temporary.write_text(json.dumps(dict(schema="romdeck.launch-saves.v1",started=started,ended=time.time(),**found)),
                         encoding="utf-8")
    os.replace(temporary,records/(rom_id+"."+str(time.time_ns())+".json"))
# 30/12/2026 (test machine, RetroArch AppImage, Bubble Bobble): Steam's « Quitter le jeu » left RetroArch running; only a
# SIGTERM sent to RetroArch itself closed it. A wrapper between Steam and the game (an AppImage runtime, a shell script, a
# Flatpak) does not always pass Steam's stop on. The launcher now stays the process Steam started and watches the emulator:
# a stop from Steam (SIGTERM, SIGHUP, SIGINT) goes to the emulator and to every process it started; any of them still there
# STOP_SECONDS later is killed; the launcher ends with the emulator's own exit code. Killed outright, the launcher still
# takes the emulator with it (PR_SET_PDEATHSIG).
STOP_SECONDS=10
def process_tree(root_pid):
    """(pid, start time) of every process under root_pid, read from /proc (bounded)."""
    children=dict();started=dict()
    try: entries=[entry for entry in Path(PROC_ROOT).glob("[0-9]*") if entry.name.isdigit()][:65536]
    except OSError: return []
    for entry in entries:
        try:
            stat=(entry/"stat").read_text(errors="replace");fields=stat[stat.rindex(")")+2:].split()
            children.setdefault(int(fields[1]),[]).append(int(entry.name));started[int(entry.name)]=fields[19]
        except (OSError,ValueError,IndexError):
            continue
    found=[];queue=[root_pid]
    while queue and len(found)<4096:
        for pid in children.get(queue.pop(),[]):
            if pid not in found: found.append(pid);queue.append(pid)
    return [(pid,started.get(pid,"")) for pid in found]
def same_process(pid,start):
    try:
        stat=(Path(PROC_ROOT)/str(pid)/"stat").read_text(errors="replace")
        return stat[stat.rindex(")")+2:].split()[19]==start
    except (OSError,ValueError,IndexError):
        return False
# 30/12/2026 (field report, test console, N64 under RetroArch Flatpak): the emulator crashed (SIGSEGV) twice, the page still read
# « Prêt à jouer » and the emulator's log said nothing of it. How each launch ended is kept per game and per emulator
# (launch-exits/<rom>.json, 0600): exit code, signal, seconds, whether Steam stopped it. A Flatpak (bwrap) passes a crash
# on as 128 + signal. The in-game « closed » notice is left only for a crash, a failure code, or an exit within
# QUICK_EXIT_SECONDS; never after a stop asked by Steam.
QUICK_EXIT_SECONDS=5
CRASH_SIGNALS=(4,5,6,7,8,11,31)
STOP_SIGNALS=(1,2,9,15)
def record_exit(code,seconds,stopped):
    signal_number=code-128 if 128<code<160 else 0
    try:
        folder=Path(DATABASE).parent/"launch-exits";folder.mkdir(mode=0o700,exist_ok=True)
        target=folder/(rom_id+".json");data={{}}
        try:
            if target.is_file() and not target.is_symlink() and target.stat().st_size<65536:
                data=json.loads(target.read_text(encoding="utf-8"))
        except (OSError,ValueError):
            data={{}}
        runs=data.get("runs") if isinstance(data,dict) and isinstance(data.get("runs"),dict) else {{}}
        key=hashlib.sha256((str(row["executable"])+"\\0"+str(row["args_json"])).encode("utf-8")).hexdigest()[:16]
        runs[key]=dict(at=time.time(),seconds=round(seconds,1),code=code,signal=signal_number,stopped=bool(stopped),
                       executable=str(row["executable"])[:500])
        runs=dict(sorted(runs.items(),key=lambda item:-float((item[1] or {{}}).get("at") or 0))[:8])
        temporary=folder/("."+rom_id+".tmp")
        temporary.write_text(json.dumps(dict(schema="romdeck.launch-exit.v1",last=key,runs=runs)),encoding="utf-8")
        os.chmod(temporary,0o600);os.replace(temporary,target)
    except Exception:
        pass
    if stopped or signal_number in STOP_SIGNALS: return
    if signal_number in CRASH_SIGNALS or code!=0 or seconds<QUICK_EXIT_SECONDS:
        remember_notice("",str(int(seconds)),"closed")
def supervise(child):
    import signal
    state=dict(at=0.0,tree=[]);begun=time.monotonic()
    def stop(_signum,_frame):
        if not state["at"]: state["at"]=time.monotonic()
        tree=process_tree(child)
        state["tree"]=[*state["tree"],*[item for item in tree if item not in state["tree"]]][:4096]
        for pid in [child,*[pid for pid,_ in tree]]:
            try: os.kill(pid,signal.SIGTERM)
            except OSError: pass
    for name in ("SIGTERM","SIGHUP","SIGINT"): signal.signal(getattr(signal,name),stop)
    status=None
    while True:
        if status is None:
            try: pid,value=os.waitpid(child,os.WNOHANG)
            except ChildProcessError: pid,value=child,0
            if pid==child: status=value
        if state["at"]:
            left=[(pid,start) for pid,start in state["tree"] if same_process(pid,start)]
            if status is not None and not left: break
            if time.monotonic()-state["at"]>=STOP_SECONDS:
                for pid in ([] if status is not None else [child])+[pid for pid,_ in left]:
                    try: os.kill(pid,signal.SIGKILL)
                    except OSError: pass
                if status is None:
                    try: status=os.waitpid(child,0)[1]
                    except ChildProcessError: status=0
                break
        elif status is not None:
            break
        time.sleep(0.2)
    code=os.waitstatus_to_exitcode(status)
    code=128-code if code<0 else code
    record_exit(code,time.monotonic()-begun,bool(state["at"]))
    return code
copying=False
if keep_output_tail():
    copying=True
try:
    emulator_pid=os.fork()
except OSError:
    emulator_pid=-1
if emulator_pid>0:
    # The output copy ends with the emulator's output, not with the launcher.
    try:
        quiet=os.open(os.devnull,os.O_WRONLY);os.dup2(quiet,1);os.dup2(quiet,2);os.close(quiet)
    except OSError:
        pass
    os._exit(supervise(emulator_pid))
if emulator_pid==0:
    try:
        import ctypes,signal
        ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGTERM,0,0,0)
    except Exception:
        pass
if copying:
    # Python ignores SIGPIPE and execv keeps an ignored signal: with the pipe drained until EOF, the emulator gets the
    # default disposition of a native launch back.
    import signal
    signal.signal(signal.SIGPIPE,signal.SIG_DFL)
try:
    os.execv(str(emulator.resolve()),[str(emulator.resolve()),*args])
except OSError as error:
    sys.stderr.write("ROMDeck: "+str(error)+"\\n")
    os._exit(127)
'''
    try:
        current=target.read_text(encoding='utf-8')
    except (FileNotFoundError,OSError):
        current=''
    if current!=source:
        temporary=target.with_suffix('.tmp')
        fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o700)
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            stream.write(source)
            stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,target)
    target.chmod(0o700)
    return target.resolve()
