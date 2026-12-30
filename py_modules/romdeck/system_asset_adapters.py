"""Transactional user-owned PS2/Switch system-file imports for installed Flatpaks."""
from __future__ import annotations
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import time
import zipfile
from urllib.parse import urlsplit

from .download import download_file
from .emulators import installed_emulators
from .scanner import sha256_file
from .bios import valid_prod_keys
from .gsh_store import public_diagnostic

MAX_KEYS=2*1024*1024
MAX_KEYS_ARCHIVE=16*1024*1024
MAX_FIRMWARE=4*1024**3
_HEX=re.compile(r"[0-9a-fA-F]+")
_KEY_NAME=re.compile(r"[a-z0-9_]{2,96}")
_NCA=re.compile(r"[0-9a-fA-F]{32}(?:\.cnmt)?\.nca")
_VERSION=re.compile(r"(?<!\d)v?(\d+)[._-](\d+)[._-](\d+)(?!\d)",re.IGNORECASE)

def _ini_value(text: str, section: str, key: str, value: str) -> str:
    lines=text.splitlines();header=f"[{section}]";start=None;end=len(lines)
    for index,line in enumerate(lines):
        if line.strip().lower()==header.lower():start=index+1;continue
        if start is not None and line.strip().startswith("[") and line.strip().endswith("]"):
            end=index;break
    entry=f"{key} = {value}"
    if start is None:
        if lines and lines[-1].strip():lines.append("")
        lines.extend((header,entry,""));return "\n".join(lines)+"\n"
    for index in range(start,end):
        raw=lines[index].split("=",1)
        if len(raw)==2 and raw[0].strip().lower()==key.lower():
            lines[index]=entry;return "\n".join(lines)+"\n"
    lines.insert(end,entry);return "\n".join(lines)+"\n"

# PCSX2's data folder per kind of install: the Flatpak's, else the XDG one that the AppImage (EmuDeck) and native
# builds use. Roadmap (ligne 984): the BIOS goes where *this* PCSX2 reads it — `[Folders] Bios` of its PCSX2.ini,
# absolute (EmuDeck: ~/Emulation/bios) or relative to the data folder — not always into the Flatpak.
PCSX2_ROOTS={"flatpak":".var/app/net.pcsx2.PCSX2/config/PCSX2","native":".config/PCSX2"}
# Where a configured BIOS folder may be: the player's home, or a removable disk (EmuDeck on the SD card).
PCSX2_BIOS_ROOTS=(Path("/run/media"),Path("/media"))

# The emulator each console launches with, set by the service (``configure_choices``). After EmuDeck was
# installed on the test machine (25/11/2026), its PCSX2 AppImage was found before the Flatpak the PS2 games launch
# with: « Vérifier les BIOS locaux » read the AppImage's empty BIOS folder (~/Emulation/bios) and a BIOS
# import would have gone there; Ryubing's Flatpak, behind EmuDeck's Ryujinx, no longer got the keys.
_CONFIGURED_CHOICE=None

def configure_choices(lookup) -> None:
    global _CONFIGURED_CHOICE
    _CONFIGURED_CHOICE=lookup

def _configured_adapter(system: str) -> tuple[str,str]:
    """(adapter, 'flatpak'|'native') of the emulator configured for this console, or ('','')."""
    lookup=_CONFIGURED_CHOICE
    if lookup is None: return "",""
    try: row=lookup(system)
    except Exception: return "",""
    if not row or not row.get("executable"): return "",""
    from .emulators import _adapter_id
    from .runtime_process import flatpak_app_id
    try: args=json.loads(row.get("args_json") or "[]")
    except (TypeError,ValueError): args=[]
    return _adapter_id(row["executable"],args),("flatpak" if flatpak_app_id(row["executable"],args) else "native")

def _pcsx2_backend(home: Path) -> str:
    adapter,backend=_configured_adapter("ps2")
    if adapter=="pcsx2": return backend
    detected=_detected(home,"ps2","pcsx2") or {}
    return "flatpak" if detected.get("backend")=="flatpak" else "native"

def pcsx2_root(home: Path, backend: str="") -> Path:
    return Path(home)/PCSX2_ROOTS["flatpak" if (backend or _pcsx2_backend(home))=="flatpak" else "native"]

def _ini_get(text: str, section: str, key: str):
    current=None
    for line in text.splitlines():
        stripped=line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):current=stripped[1:-1].strip();continue
        if current is not None and current.lower()==section.lower() and "=" in stripped:
            name,value=stripped.split("=",1)
            if name.strip().lower()==key.lower():return value.strip()
    return None

def pcsx2_bios_folder(home: Path, backend: str="") -> Path:
    """The folder this PCSX2 reads its BIOS from."""
    root=pcsx2_root(home,backend);config=root/"inis/PCSX2.ini";value=None
    try:
        if config.is_file() and not config.is_symlink() and config.stat().st_size<=2*1024*1024:
            value=_ini_get(config.read_text(encoding="utf-8",errors="replace"),"Folders","Bios")
    except OSError:value=None
    if not value:return root/"bios"
    if any(char in value for char in "\0\n\r") or len(value)>1024:raise ValueError("Dossier BIOS de PCSX2 illisible")
    folder=Path(value)
    return folder if folder.is_absolute() else root/folder

# The places where ROMDeck puts these files for the emulator, which « Vérifier les BIOS locaux » did not
# read: on the test machine, 25/11/2026, it said « ✕ prod.keys · absent » for the Switch while the keys from
# GameSourceHub were installed for Ryubing and Eden, and showed an example PS2 file name as missing while
# PCSX2 found its BIOS. Read only: nothing is created, moved or validated beyond these checks.
# Whole sentences, so the English translation table holds each one.
_PLACED_NOTES={("ryujinx",):"Installé pour Ryubing",("eden",):"Installé pour Eden",
               ("ryujinx","eden"):"Installé pour Ryubing et Eden"}
_RPCS3_FIRMWARE=(".var/app/net.rpcs3.RPCS3/config/rpcs3/dev_flash/sys/external/liblv2.sprx",
                 ".config/rpcs3/dev_flash/sys/external/liblv2.sprx")

def _regular(path: Path) -> bool:
    try: return path.is_file() and not path.is_symlink() and path.stat().st_size>0
    except OSError: return False

def emulator_placed_rows(home: Path, system: str, rows: list[dict]) -> list[dict]:
    home=Path(home);rows=[dict(row) for row in rows]
    if system=="switch":
        for name in ("prod.keys","title.keys"):
            places=[]
            for adapter in ("ryujinx","eden"):
                try: folder=_destination(home,"switch",adapter,"decryption_keys","prod.keys").parent
                except (OSError,ValueError): continue
                path=folder/name
                if valid_prod_keys(path) if name=="prod.keys" else _regular(path): places.append(adapter)
            for row in rows:
                if row.get("filename")==name and not row.get("found") and places:
                    row["found"]=True
                    row["note"]=_PLACED_NOTES[tuple(places)]
    elif system=="ps2":
        try:
            folder=pcsx2_bios_folder(home)
            entries=sorted(folder.iterdir())[:64] if folder.is_dir() else []
        except (OSError,ValueError):
            entries=[]
        for path in entries:
            try: valid=_regular(path) and _ps2_valid(path)
            except OSError: valid=False
            if valid:
                return [{"filename":path.name,"found":True,"note":"BIOS lu par PCSX2 dans son dossier","one_suffices":False}]
        for row in rows:
            if not row.get("found"): row["note"]="BIOS PS2 attendu dans le dossier BIOS de PCSX2"
    elif system=="ps3":
        if any(_regular(home/relative) for relative in _RPCS3_FIRMWARE):
            for row in rows:
                if row.get("filename")=="PS3UPDAT.PUP" and not row.get("found"):
                    row["found"]=True;row["note"]="Firmware installé dans RPCS3"
    return rows

def _pcsx2_folder_allowed(home: Path, folder: Path) -> bool:
    resolved=folder.resolve(strict=False)
    return any(resolved.is_relative_to(root.resolve(strict=False))
               for root in (Path(home).resolve(),*PCSX2_BIOS_ROOTS))

def _configure_pcsx2(home: Path, bios: Path, backend: str=""):
    """Finish PCSX2's first-run state after an exact BIOS was imported."""
    config=pcsx2_root(home,backend)/"inis/PCSX2.ini"
    config.parent.mkdir(parents=True,exist_ok=True)
    if config.is_symlink():raise ValueError("Configuration PCSX2 symbolique interdite")
    try:text=config.read_text(encoding="utf-8")
    except FileNotFoundError:text=""
    if len(text)>2*1024*1024:raise ValueError("Configuration PCSX2 anormalement volumineuse")
    updated=_ini_value(_ini_value(text,"UI","SetupWizardIncomplete","false"),
                       "Filenames","BIOS",bios.name)
    if updated==text:return False
    staging=config.with_name(config.name+".romdeck-configuring")
    if staging.exists() or staging.is_symlink():raise FileExistsError("Staging PCSX2 existant")
    backup=None
    try:
        if config.exists():
            backup=config.with_name(config.name+f".romdeck-backup-{int(time.time())}")
            if backup.exists() or backup.is_symlink():raise FileExistsError("Backup PCSX2 existant")
            os.link(config,backup)
        fd=os.open(staging,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            stream.write(updated);stream.flush();os.fsync(stream.fileno())
        os.replace(staging,config)
    finally:staging.unlink(missing_ok=True)
    return True

def _remote_token(value: dict) -> str:
    keys=("requirement_id","system_catalog_revision","candidate_id","size","sha256",
          "target","adapter","protocol","version","url")
    return hashlib.sha256(json.dumps({k:value.get(k) for k in keys},sort_keys=True,
      separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def _token(value: dict) -> str:
    keys=("requirement_id","catalog_revision","source","source_size","source_mtime_ns",
          "sha256","target","adapter","protocol","version","verification_state")
    return hashlib.sha256(json.dumps({k:value.get(k) for k in keys},sort_keys=True,
      separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def _source(path: str, allowed_roots: list[Path]):
    if not isinstance(path,str) or not path.startswith("/") or len(path)>2000: return None,"Choisir un fichier local absolu"
    raw=Path(path)
    if raw.is_symlink(): return None,"Les liens symboliques sont interdits"
    try: value=raw.resolve(strict=True);stat=value.stat()
    except OSError: return None,"Fichier utilisateur introuvable"
    if not value.is_file() or stat.st_size<=0 or stat.st_size>MAX_FIRMWARE: return None,"Fichier utilisateur invalide ou trop volumineux"
    for root in allowed_roots[:64]:
        try: resolved=Path(root).resolve(strict=True)
        except OSError: continue
        if resolved.is_dir() and value.is_relative_to(resolved): return value,""
    return None,"Source hors des dossiers d’import autorisés"

def _detected(home: Path, system: str, adapter: str):
    return next((item for item in installed_emulators(home)
      if item.get("id")==adapter and system in item.get("systems",[])),None)

SWITCH_ADAPTERS=("ryujinx","eden")

def _usable(home: Path, system: str, adapter: str) -> bool:
    detected=_detected(home,system,adapter)
    # Ryubing is imported into its Flatpak sandbox; Eden into its own data folder (the test console has only Eden's
    # AppImage, 22/11/2026); PCSX2 into the BIOS folder of the copy ROMDeck launches, Flatpak or not.
    # The Flatpak may be an alternative copy: EmuDeck's Ryujinx (~/Applications/publish) is found first.
    # That one reads ~/.config/Ryujinx, where ROMDeck imports too (alpha.380), unless it runs portable.
    if not detected: return False
    if adapter in ("eden","pcsx2"): return True
    copies=(detected,*(detected.get("alternatives") or ()))
    return any(copy.get("backend")=="flatpak" for copy in copies) or (adapter=="ryujinx" and bool(_ryujinx_native_copy(home)))

RYUJINX_ROOTS={"flatpak":".var/app/io.github.ryubing.Ryujinx/config/Ryujinx","native":".config/Ryujinx"}

def _ryujinx_native_copy(home: Path) -> str:
    """A Ryujinx outside Flatpak that keeps its data in ~/.config/Ryujinx (EmuDeck's, in
    ~/Applications/publish): not one started in portable mode, which uses the « portable » folder
    beside the program instead."""
    detected=_detected(home,"switch","ryujinx") or {}
    for copy in (detected,*(detected.get("alternatives") or ())):
        path=str(copy.get("path") or "")
        if not path or copy.get("backend")=="flatpak": continue
        try:
            if (Path(path).parent/"portable").exists(): continue
        except OSError: continue
        return path
    return ""

def _ryujinx_backend(home: Path) -> str:
    """Where Ryujinx's keys and firmware go: the copy chosen for the Switch, else the Flatpak (as
    before), else EmuDeck's copy."""
    adapter,backend=_configured_adapter("switch")
    if adapter=="ryujinx" and (backend=="flatpak" or _ryujinx_native_copy(home)): return backend
    detected=_detected(home,"switch","ryujinx") or {}
    if any(copy.get("backend")=="flatpak" for copy in (detected,*(detected.get("alternatives") or ()))): return "flatpak"
    return "native" if _ryujinx_native_copy(home) else "flatpak"

def switch_adapter(home: Path, preferred: str="") -> str:
    """The Switch emulator a firmware or key set goes to: the one asked for when ROMDeck can import
    into it, else Ryubing (Flatpak), else Eden."""
    if not preferred:
        configured,_=_configured_adapter("switch")
        if configured in SWITCH_ADAPTERS and _usable(home,"switch",configured): return configured
    if preferred in SWITCH_ADAPTERS and _usable(home,"switch",preferred): return preferred
    return next((adapter for adapter in SWITCH_ADAPTERS if _usable(home,"switch",adapter)),
                preferred if preferred in SWITCH_ADAPTERS else "ryujinx")

def _adapter_for(home: Path, system: str, adapter: str="") -> str:
    return "pcsx2" if system=="ps2" else switch_adapter(home,adapter) if system=="switch" else ""

def _unusable_reason(adapter: str) -> str:
    return ("Eden non installé" if adapter=="eden" else "PCSX2 non installé" if adapter=="pcsx2"
            else f"{adapter} Flatpak compatible non installé")

def _destination(home: Path, system: str, adapter: str, content_type: str, filename: str):
    home=Path(home).resolve()
    if system=="ps2" and adapter=="pcsx2" and content_type=="bios":
        if not filename or Path(filename).name!=filename or filename in (".",".."):raise ValueError("Nom de BIOS invalide")
        folder=pcsx2_bios_folder(home)
        if not _pcsx2_folder_allowed(home,folder):raise ValueError("Dossier BIOS de PCSX2 hors du dossier personnel")
        return folder/filename
    elif system=="switch" and adapter=="ryujinx" and content_type=="decryption_keys" and filename=="prod.keys":
        target=home/RYUJINX_ROOTS[_ryujinx_backend(home)]/"system"/filename
    elif system=="switch" and adapter=="ryujinx" and content_type=="firmware":
        target=home/RYUJINX_ROOTS[_ryujinx_backend(home)]/"bis/system/Contents/registered"
    elif system=="switch" and adapter=="eden" and content_type=="decryption_keys" and filename=="prod.keys":
        target=home/".local/share/eden/keys"/filename
    elif system=="switch" and adapter=="eden" and content_type=="firmware":
        target=home/".local/share/eden/nand/system/Contents/registered"
    else: raise ValueError("Aucun adaptateur d’import exact pour ce système")
    app_root=(home/(".local/share/eden" if adapter=="eden"
                    else RYUJINX_ROOTS["native"] if adapter=="ryujinx" and _ryujinx_backend(home)=="native"
                    else ".var/app")).resolve()
    if not target.resolve(strict=False).is_relative_to(app_root): raise ValueError("Destination hors du sandbox émulateur")
    return target

def _hashes(requirement: dict, contract: dict):
    values=[]
    for raw in [*(requirement.get("file_hashes") or []),
                *((contract.get("validation") or {}).get("file_hashes") or [])]:
        if not isinstance(raw,dict): continue
        algorithm=str(raw.get("algorithm") or "").lower();value=str(raw.get("value") or "").lower()
        if algorithm in ("sha256","sha1","md5") and _HEX.fullmatch(value or ""):
            pair=(algorithm,value,raw.get("verified") is True)
            if pair not in values: values.append(pair)
    return values

def _digest(path: Path, algorithm: str):
    digest=hashlib.new(algorithm,usedforsecurity=False)
    with path.open("rb") as stream:
        while chunk:=stream.read(1024*1024): digest.update(chunk)
    return digest.hexdigest()

def _ps2_valid(path: Path):
    size=path.stat().st_size
    if not 4*1024*1024<=size<=8*1024*1024:return False
    data=path.read_bytes()
    return b"RESET" in data and b"ROMVER" in data

def _firmware_entries(path: Path):
    try:
        with zipfile.ZipFile(path) as archive:
            infos=archive.infolist()
            if not 10<=len(infos)<=4096:return []
            result=[];seen=set();total=0
            for info in infos:
                if info.is_dir():continue
                name=Path(info.filename).name
                mode=(info.external_attr>>16)&0o170000
                if (mode==0o120000 or not _NCA.fullmatch(name) or name in seen
                        or Path(info.filename).is_absolute() or ".." in Path(info.filename).parts):return []
                total+=info.file_size
                if info.file_size<=0 or total>8*1024**3:return []
                seen.add(name);result.append((info,name))
            return result if len(result)>=10 else []
    except (OSError,zipfile.BadZipFile): return []

def _candidate_version(candidate: dict):
    """Return a comparable explicit version; never infer one from list order."""
    values=(str(candidate.get("version") or ""),str(candidate.get("filename") or ""))
    for value in values:
        matches=list(_VERSION.finditer(value))
        if matches:
            match=matches[-1]
            return tuple(int(match.group(index)) for index in range(1,4))
    return None

def _keyfile_entry(path: Path):
    """Locate the sole safe prod.keys member without exposing private values."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_KEYS_ARCHIVE:return None
        with zipfile.ZipFile(path) as archive:
            infos=archive.infolist()
            if not 1<=len(infos)<=64:return None
            matches=[];total=0
            for info in infos:
                member=Path(info.filename)
                mode=(info.external_attr>>16)&0o170000
                if (member.is_absolute() or ".." in member.parts or mode==0o120000):return None
                if info.is_dir():continue
                total+=info.file_size
                if info.file_size<0 or total>MAX_KEYS_ARCHIVE:return None
                if member.name.lower()=="prod.keys":matches.append(info)
            if len(matches)!=1 or not 0<matches[0].file_size<=MAX_KEYS:return None
            return matches[0]
    except (OSError,zipfile.BadZipFile):return None

def _extract_keyfile(archive_path: Path, output: Path):
    info=_keyfile_entry(archive_path)
    if info is None:raise ValueError("Archive de clés sans prod.keys unique et sûr")
    if output.exists() or output.is_symlink():raise FileExistsError("Staging prod.keys existant")
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with zipfile.ZipFile(archive_path) as archive,archive.open(info) as reader,os.fdopen(fd,"wb") as writer:
            fd=-1
            copied=0
            while chunk:=reader.read(64*1024):
                copied+=len(chunk)
                if copied>MAX_KEYS:raise ValueError("prod.keys trop volumineux")
                writer.write(chunk)
            writer.flush();os.fsync(writer.fileno())
        if not valid_prod_keys(output):raise ValueError("Structure prod.keys invalide")
        return output
    except Exception:
        output.unlink(missing_ok=True)
        raise
    finally:
        if fd>=0:os.close(fd)

def remote_plan(store, requirement_id: str, system: str, content_type: str,
                home: Path, context: dict, adapter: str=""):
    """Plan an authorized provider acquisition followed by a local adapter import."""
    adapter=_adapter_for(home,system,adapter)
    if not adapter or content_type not in (("bios",) if system=="ps2" else ("firmware","decryption_keys")):
        return None
    contract=store.system_asset_preflight(requirement_id,context)
    requirement=contract.get("requirement") if isinstance(contract.get("requirement"),dict) else {}
    preparation=contract.get("preparation") if isinstance(contract.get("preparation"),dict) else {}
    imported=preparation.get("import_contract") if isinstance(preparation.get("import_contract"),dict) else {}
    blockers=[]
    if contract.get("provider_acquisition_authorized") is not True:
        blockers.append("GameSourceHub n’autorise pas cette acquisition")
    if contract.get("acquisition_allowed") is not True or preparation.get("acquisition_allowed") is not True:
        blockers.append("Le plan d’acquisition fournisseur n’est pas actif")
    # GameSourceHub names the target emulator in the protocol (…:eden:v1, …:ryujinx:v1).
    expected=("user_dump_verified_import:v1" if system=="ps2" else
              f"user_keyfile_import:{adapter}:v1" if content_type=="decryption_keys" else
              f"emulator_firmware_import:{adapter}:v1")
    if (imported.get("protocol")!=expected or imported.get("client_import_authorized") is not True
            or imported.get("client_adapter_required") is not True
            or imported.get("client_payload_verification_required") is not True
            or (imported.get("validation") or {}).get("preserve_existing_files") is not True):
        blockers.append("Contrat d’import GameSourceHub incomplet pour cet adaptateur")
    if not _usable(home,system,adapter):blockers.append(_unusable_reason(adapter))
    filename=("prod.keys" if content_type=="decryption_keys" else
              Path(str(requirement.get("expected_path") or (imported.get("destination") or {}).get("filename") or "")).name)
    try:target=_destination(home,system,adapter,content_type,filename)
    except ValueError as exc:target=None;blockers.append(str(exc))
    candidates=contract.get("candidates") if isinstance(contract.get("candidates"),list) else []
    eligible=[]
    for candidate in candidates[:16]:
        if not isinstance(candidate,dict):continue
        url=str(candidate.get("url") or "");parsed=urlsplit(url)
        hosts=[str(value).lower() for value in candidate.get("allowed_hosts",[]) if isinstance(value,str)]
        sha=next((str(item.get("value") or "").lower() for item in candidate.get("hashes",[])
                  if isinstance(item,dict) and item.get("algorithm")=="sha256"
                  and re.fullmatch(r"[0-9a-fA-F]{64}",str(item.get("value") or ""))),"")
        size=int(candidate.get("size") or 0);name=Path(str(candidate.get("filename") or "")).name
        representation=str(candidate.get("representation") or "").lower()
        key_archive=(content_type=="decryption_keys" and name.lower().endswith(".zip") and
                     representation in {"archive","zip","zip_archive","keyfile_archive"})
        representation_ok=(representation in {"file","binary","raw","raw_file","bios_image","system_file"}
                           if system=="ps2" else key_archive or (name.lower().endswith(".zip") and
                           representation in {"archive","zip","zip_archive","firmware_archive",
                                              "emulator_firmware_archive","emulator_firmware_archive_or_import"}))
        integrity_ok=(key_archive or (size>0 and bool(sha)))
        if (candidate.get("id") and url and name and integrity_ok and parsed.scheme=="https"
                and parsed.hostname and not parsed.username and not parsed.password
                and parsed.hostname.lower() in hosts and candidate.get("https_only") is True
                and candidate.get("forward_credentials") is False and representation_ok):
            eligible.append((candidate,sha,hosts))
    if content_type=="decryption_keys" and eligible:
        versioned=[(item,_candidate_version(item[0])) for item in eligible]
        versioned=[item for item in versioned if item[1] is not None]
        if versioned:
            latest=max(item[1] for item in versioned)
            eligible=[item for item,version in versioned if version==latest]
        else:eligible=[]
    if len(eligible)!=1:
        blockers.append("Il faut exactement un candidat HTTPS déterministe et exploitable" if content_type=="decryption_keys" else
                        "Il faut exactement un candidat HTTPS avec taille, SHA-256 et format exploitables")
    candidate,sha,hosts=eligible[0] if len(eligible)==1 else ({},"",[])
    parsed_version=_candidate_version(candidate) if content_type=="decryption_keys" else None
    size=int(candidate.get("size") or 0)
    expected_size=int(requirement.get("size") or (imported.get("validation") or {}).get("size") or 0)
    if size and expected_size and size!=expected_size:blockers.append("La taille du candidat diffère du contrat d’import")
    already_installed=False
    if target and (target.exists() or target.is_symlink()):
        if content_type=="decryption_keys" and target.is_file() and not target.is_symlink() and valid_prod_keys(target):
            already_installed=True
        if content_type=="firmware" and target.is_dir() and not target.is_symlink():pass
        elif (system=="ps2" and target.is_file() and not target.is_symlink() and sha
              and target.stat().st_size==size and sha256_file(target)==sha and _ps2_valid(target)):
            already_installed=True
        elif content_type!="decryption_keys" or not already_installed:blockers.append("Une destination existe déjà ; aucun écrasement automatique")
    if content_type=="firmware":
        keys=_destination(home,"switch",adapter,"decryption_keys","prod.keys")
        if not valid_prod_keys(keys):blockers.append("Importer d’abord un prod.keys valide")
    result={"allowed":not blockers,"blockers":blockers,"requirement_id":requirement_id,
      "title":str(requirement.get("title") or "")[:500],"system":system,"emulator":adapter,
      "content_type":content_type,"source_id":str(requirement.get("source_id") or "gamesourcehub")[:96],
      "version":str(candidate.get("version") or (".".join(map(str,parsed_version)) if parsed_version else "")
                    or requirement.get("version") or "")[:80],
      "candidate_id":str(candidate.get("id") or "")[:240],"filename":str(candidate.get("filename") or "")[:240],
      "size":size,"sha256":sha,"target":str(target) if target else "","already_installed":already_installed,
      "acquisition_allowed":contract.get("acquisition_allowed") is True,
      "acquisition_plan_available":contract.get("acquisition_plan_available") is True,
      "provider_acquisition_authorized":contract.get("provider_acquisition_authorized") is True,
      "authorization_allowed":contract.get("provider_acquisition_authorized") is True,
      "authorization_meaning":"provider_permission_separate_from_installability",
      "adapter":adapter,"protocol":expected,"runtime_validation_required":True,
      "provider_diagnostic":public_diagnostic(contract.get("_gsh_diagnostic")),
      "preparation":preparation,"system_catalog_revision":str(contract.get("system_catalog_revision") or "")[:120],
      "url":str(candidate.get("url") or "")[:2000],"allowed_hosts":hosts}
    result["preview_token"]=_remote_token(result) if result["allowed"] else ""
    return result

def plan(store, requirement_id: str, system: str, content_type: str, source_path: str,
         allowed_roots: list[Path], home: Path, context: dict, adapter: str=""):
    adapter=_adapter_for(home,system,adapter)
    if not adapter:return None
    requirement=store.system_asset_requirement(requirement_id,system,content_type)
    source,error=_source(source_path,allowed_roots);blockers=[error] if error else []
    if not _usable(home,system,adapter):blockers.append(_unusable_reason(adapter))
    contract={};protocol=""
    try:
        preflight=store.system_asset_preflight(requirement_id,context)
        contract=((preflight.get("preparation") or {}).get("import_contract") or {})
        protocol=str(contract.get("protocol") or "")
    except Exception:
        preflight={}
    filename=Path(str(requirement.get("expected_path") or "")).name
    if system=="switch" and content_type=="decryption_keys":
        if requirement.get("emulator")!="ryujinx" or filename!="prod.keys" or requirement.get("acquisition")!="user_import":
            blockers.append("Cette référence n’est pas le prod.keys utilisateur de Ryubing")
        protocol="user_keys_structural_import:ryubing:v1"
    else:
        expected=("user_dump_verified_import:v1" if system=="ps2" else f"emulator_firmware_import:{adapter}:v1")
        if (protocol!=expected or contract.get("client_import_authorized") is not True
                or contract.get("client_adapter_required") is not True
                or contract.get("client_payload_verification_required") is not True
                or (contract.get("validation") or {}).get("preserve_existing_files") is not True):
            blockers.append("Contrat d’import GameSourceHub incomplet pour cet adaptateur")
    try: target=_destination(home,system,adapter,content_type,filename)
    except ValueError as exc: target=None;blockers.append(str(exc))
    size=source.stat().st_size if source else 0;sha=sha256_file(source) if source else ""
    expected_size=int(requirement.get("size") or (contract.get("validation") or {}).get("size") or 0)
    if expected_size and size and size!=expected_size:blockers.append("Taille différente du manifeste")
    hashes=_hashes(requirement,contract);matched=[]
    if source and hashes:
        for algorithm,value,verified in hashes:
            if _digest(source,algorithm)==value:matched.append((algorithm,value,verified))
        if not matched:blockers.append("Empreinte différente du manifeste")
    if source:
        if system=="ps2" and not _ps2_valid(source):blockers.append("Structure BIOS PS2 RESET/ROMVER invalide")
        elif content_type=="decryption_keys" and not valid_prod_keys(source):blockers.append("Structure prod.keys invalide")
        elif content_type=="firmware":
            if not matched:blockers.append("Le firmware doit correspondre à l’empreinte publiée")
            if not _firmware_entries(source):blockers.append("Archive firmware sans ensemble NCA sûr")
            keys=_destination(home,"switch",adapter,"decryption_keys","prod.keys")
            if not valid_prod_keys(keys):blockers.append("Importer d’abord un prod.keys valide")
    backup_required=False
    if target and (target.exists() or target.is_symlink()):
        if content_type=="firmware" and target.is_dir() and not target.is_symlink():backup_required=True
        else:blockers.append("Une destination existe déjà ; aucun écrasement automatique")
    verified=any(item[2] for item in matched)
    result={"allowed":not blockers,"blockers":blockers,"requirement_id":requirement_id,
      "title":str(requirement.get("title") or "")[:500],"system":system,"emulator":adapter,
      "content_type":content_type,"source_id":str(requirement.get("source_id") or "gamesourcehub")[:96],
      "version":str(requirement.get("version") or "")[:80],"source":str(source) if source else "",
      "source_size":size,"source_mtime_ns":source.stat().st_mtime_ns if source else 0,"sha256":sha,
      "target":str(target) if target else "","verified":verified,"adapter":adapter,"protocol":protocol,
      "runtime_validation_required":True,"verification_state":("verified" if verified else
        "structurally_valid_user_dump" if content_type=="decryption_keys" else "hash_matched_unverified"),
      "backup_required":backup_required,
      "catalog_revision":str(requirement.get("catalog_revision") or "")[:120]}
    result["preview_token"]=_token(result) if result["allowed"] else ""
    return result

def _copy(source: Path,target: Path,sha: str,cancel=None):
    target.parent.mkdir(parents=True,exist_ok=True)
    staging=target.with_name(target.name+".romdeck-importing")
    if staging.exists() or staging.is_symlink():raise FileExistsError("Staging existant")
    try:
        with source.open("rb") as reader,staging.open("xb") as writer:
            while chunk:=reader.read(1024*1024):
                if cancel is not None and cancel.is_set():raise InterruptedError("Import annulé")
                writer.write(chunk)
            writer.flush();os.fsync(writer.fileno())
        if sha256_file(staging)!=sha:raise ValueError("Le staging a dérivé")
        try:os.link(staging,target)
        except OSError as exc:
            # exFAT/FAT (an EmuDeck SD card) has no hard links: move the staging in, never over a file.
            if exc.errno not in (errno.EPERM,errno.ENOTSUP,errno.EOPNOTSUPP,errno.EMLINK):raise
            if target.exists() or target.is_symlink():raise FileExistsError(str(target))
            os.rename(staging,target)
    finally:staging.unlink(missing_ok=True)

def install(db, store, requirement_id, system, content_type, source_path, preview_token,
            allowed_roots, home, context, cancel=None, progress=None, adapter: str=""):
    current=plan(store,requirement_id,system,content_type,source_path,allowed_roots,home,context,adapter)
    if not current or not current["allowed"]:raise PermissionError(" ; ".join((current or {}).get("blockers",[])))
    if preview_token!=_token(current):raise ValueError("L’aperçu d’import adaptateur est périmé")
    source=Path(current["source"]);target=Path(current["target"])
    if progress:progress(10,"validating",100,"Validation privée du fichier utilisateur")
    if content_type!="firmware":_copy(source,target,current["sha256"],cancel)
    else:
        target.parent.mkdir(parents=True,exist_ok=True)
        staging=target.parent/(".romdeck-registered-"+preview_token[:12])
        if staging.exists():raise FileExistsError("Staging firmware déjà présent")
        staging.mkdir(mode=0o700)
        backup=None
        try:
            with zipfile.ZipFile(source) as archive:
                entries=_firmware_entries(source)
                for index,(info,name) in enumerate(entries):
                    if cancel is not None and cancel.is_set():raise InterruptedError("Import firmware annulé")
                    # Ryujinx reads <id>.nca/00 directories only, Eden flat <id>.nca files
                    # (romdeck.switch_firmware).
                    if current["adapter"]=="eden":output=staging/name
                    else:
                        (staging/name).mkdir(mode=0o755)
                        output=staging/name/"00"
                    with archive.open(info) as reader,output.open("xb") as writer:
                        shutil.copyfileobj(reader,writer,1024*1024);writer.flush();os.fsync(writer.fileno())
                    if progress:progress(15+75*(index+1)/max(1,len(entries)),"extracting",0,"Extraction NCA vérifiée")
            if target.exists():
                backup=target.with_name(target.name+f".romdeck-backup-{int(time.time())}")
                if backup.exists() or backup.is_symlink():raise FileExistsError("Backup firmware déjà présent")
                os.rename(target,backup)
            try:os.rename(staging,target)
            except Exception:
                if backup is not None and not target.exists():os.rename(backup,target)
                raise
        except Exception:shutil.rmtree(staging,ignore_errors=True);raise
    now=time.time()
    with db.transaction() as connection:
        connection.execute('''INSERT INTO system_assets(requirement_id,source_id,system,emulator,
          content_type,version,target_path,sha256,size,installed_at,verified,verification_source)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(requirement_id) DO UPDATE SET emulator=excluded.emulator,
          target_path=excluded.target_path,sha256=excluded.sha256,size=excluded.size,
          installed_at=excluded.installed_at,verified=excluded.verified,
          verification_source=excluded.verification_source''',
          (requirement_id,current["source_id"],system,current["adapter"],content_type,current["version"],
           str(target),current["sha256"],current["source_size"],now,int(current["verified"]),
           "romdeck-adapter-user-import"))
    if system=="ps2":_configure_pcsx2(home,target)
    if progress:progress(100,"complete",100,"Import adaptateur terminé ; validation runtime au prochain lancement")
    return {"ok":True,"state":"imported","requirement_id":requirement_id,"system":system,
      "emulator":current["adapter"],"target":str(target),"sha256":current["sha256"],
      "size":current["source_size"],"verified":current["verified"],
      "verification_state":current["verification_state"],"runtime_verified":False}

def install_remote(db, store, requirement_id, system, content_type, preview_token,
                   download_root, home, context, cancel=None, progress=None, adapter: str=""):
    """Acquire provider bytes, verify them locally, then run the exact adapter import."""
    current=remote_plan(store,requirement_id,system,content_type,home,context,adapter)
    adapter=current["adapter"] if current else adapter
    if not current or not current["allowed"]:
        raise PermissionError(" ; ".join((current or {}).get("blockers",[])))
    if not preview_token or preview_token!=_remote_token(current):
        raise ValueError("L’aperçu d’acquisition adaptateur est périmé")
    if current.get("already_installed"):
        target=Path(current["target"])
        if system=="ps2":_configure_pcsx2(home,target)
        file_sha=sha256_file(target);file_size=target.stat().st_size
        now=time.time()
        with db.transaction() as connection:
            connection.execute('''INSERT INTO system_assets(requirement_id,source_id,system,emulator,
              content_type,version,target_path,sha256,size,installed_at,verified,verification_source)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(requirement_id) DO UPDATE SET emulator=excluded.emulator,
              target_path=excluded.target_path,sha256=excluded.sha256,size=excluded.size,
              installed_at=excluded.installed_at,verification_source=excluded.verification_source''',
              (requirement_id,current["source_id"],system,current["adapter"],content_type,current["version"],
               str(target),file_sha,file_size,now,0,"gamesourcehub-adapter-download"))
        if progress:progress(100,"complete",100,"Fichier système exact déjà présent")
        return {"ok":True,"state":"already-present","requirement_id":requirement_id,"system":system,
          "emulator":current["adapter"],"target":str(target),"sha256":file_sha,
          "size":file_size,"verified":False,"verification_state":("structurally_valid_provider_keyfile"
            if content_type=="decryption_keys" else "hash_matched_unverified"),
          "runtime_verified":False,"acquisition":"gamesourcehub-authorized-download",
          "provider_acquisition_authorized":True}
    storage=Path(download_root)/hashlib.sha256(requirement_id.encode()).hexdigest()[:24]
    storage.mkdir(parents=True,exist_ok=True)
    def download_progress(percent,stage,stage_percent,detail):
        if progress:progress(percent*.65,stage,stage_percent,detail)
    archive_name=Path(str(current["filename"])).name
    staged_archive=storage/archive_name
    if (content_type=="decryption_keys" and staged_archive.is_file()
            and not staged_archive.is_symlink() and _keyfile_entry(staged_archive) is not None):
        downloaded={"path":str(staged_archive),"sha256":sha256_file(staged_archive),
                    "bytes":staged_archive.stat().st_size,"status":"staged-and-reinspected"}
    else:
        downloaded=download_file(current["url"],staged_archive,current["allowed_hosts"],
                                 current["sha256"],cancel,download_progress)
    source=Path(downloaded["path"])
    if content_type=="decryption_keys":
        if source.stat().st_size>MAX_KEYS_ARCHIVE:raise ValueError("Archive de clés trop volumineuse")
        extracted=storage/("prod-"+preview_token[:12]+".keys")
        try:
            _extract_keyfile(source,extracted)
            target=Path(current["target"]);file_sha=sha256_file(extracted);file_size=extracted.stat().st_size
            _copy(extracted,target,file_sha,cancel)
        finally:extracted.unlink(missing_ok=True)
        now=time.time()
        with db.transaction() as connection:
            connection.execute('''INSERT INTO system_assets(requirement_id,source_id,system,emulator,
              content_type,version,target_path,sha256,size,installed_at,verified,verification_source)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(requirement_id) DO UPDATE SET emulator=excluded.emulator,
              target_path=excluded.target_path,sha256=excluded.sha256,size=excluded.size,
              installed_at=excluded.installed_at,verified=excluded.verified,
              verification_source=excluded.verification_source''',
              (requirement_id,current["source_id"],system,current["adapter"],content_type,current["version"],
               str(target),file_sha,file_size,now,0,"gamesourcehub-authorized-structural-key-import"))
        if progress:progress(100,"complete",100,"prod.keys inspecté et importé sans écrasement")
        return {"ok":True,"state":"imported","requirement_id":requirement_id,"system":system,
          "emulator":current["adapter"],"target":str(target),"sha256":file_sha,"size":file_size,
          "verified":False,"verification_state":"structurally_valid_provider_keyfile",
          "runtime_verified":False,"acquisition":"gamesourcehub-authorized-download",
          "provider_acquisition_authorized":True}
    if source.stat().st_size!=current["size"]:
        raise ValueError("La taille téléchargée ne correspond pas au plan fournisseur")
    local=plan(store,requirement_id,system,content_type,str(source),[storage],home,context,adapter)
    if not local or not local["allowed"]:
        raise PermissionError(" ; ".join((local or {}).get("blockers",[])))
    def import_progress(percent,stage,stage_percent,detail):
        if progress:progress(65+percent*.35,stage,stage_percent,detail)
    result=install(db,store,requirement_id,system,content_type,str(source),local["preview_token"],
                   [storage],home,context,cancel,import_progress,adapter)
    return {**result,"acquisition":"gamesourcehub-authorized-download",
            "provider_acquisition_authorized":True}
