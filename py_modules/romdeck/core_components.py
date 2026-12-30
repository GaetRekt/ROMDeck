"""Consent-first installation of verified GameSourceHub Libretro core archives."""
from __future__ import annotations
import errno
import hashlib
import json
import os
import platform
from pathlib import Path
import re
import shutil
import subprocess
import zipfile
from urllib.parse import urlsplit

from .download import download_file
from .publish import publish
from .emulators import (RETROARCH_CORES, _is_elf_shared_object, _retroarch_core_roots,
                        installed_emulators)
from .systems import SYSTEMS
from .gsh_store import public_diagnostic

MAX_ARCHIVE=128*1024*1024
MAX_FILE=256*1024*1024
SHA=re.compile(r"[a-f0-9]{64}")

def host_architecture():
    value=platform.machine().lower()
    return {"amd64":"x86_64","arm64":"aarch64"}.get(value,value)

def _retroarch(home: Path, system: str):
    return next((item for item in installed_emulators(home)
      if item.get("id")=="retroarch" and system in item.get("systems",[])),None)

def _destination(home: Path, detected: dict) -> Path:
    home=Path(home).resolve();candidates=_retroarch_core_roots(home)
    if detected.get("backend")=="flatpak":
        preferred=home/".var/app/org.libretro.RetroArch/config/retroarch/cores"
        candidates=sorted(candidates,key=lambda pair: pair[0]!=preferred)
    uid=home.stat().st_uid
    for root,base in candidates:
        try:
            resolved=root.resolve(strict=True);allowed=base.resolve(strict=True)
            resolved.relative_to(allowed)
            stat=resolved.stat()
            if resolved.is_dir() and stat.st_uid==uid and os.access(resolved,os.W_OK|os.X_OK):
                return resolved
        except (OSError,ValueError): pass
    raise ValueError("Aucun dossier de cores utilisateur RetroArch existant et inscriptible")


def ensure_destination(home: Path, system: str) -> Path:
    """Create only RetroArch Flatpak's bounded per-user core directory."""
    home=Path(home).resolve();detected=_retroarch(home,system)
    if not detected: raise ValueError("RetroArch compatible n’est pas installé")
    try: return _destination(home,detected)
    except ValueError:
        if detected.get("backend")!="flatpak": raise
    target=home/".var/app/org.libretro.RetroArch/config/retroarch/cores"
    try: target.resolve(strict=False).relative_to(home)
    except (OSError,ValueError): raise ValueError("Destination de cores hors du dossier utilisateur")
    target.mkdir(parents=True,exist_ok=True,mode=0o700)
    uid=home.stat().st_uid;gid=home.stat().st_gid
    if os.geteuid()==0:
        current=target
        while current!=home and current.is_relative_to(home):
            try: os.chown(current,uid,gid)
            except OSError: pass
            current=current.parent
    return _destination(home,detected)

def _int(value, maximum):
    if isinstance(value,bool): raise ValueError("Invalid core component size")
    number=int(value)
    if number<=0 or number>maximum: raise ValueError("Invalid core component size")
    return number

def plan(store, component_id: str, system: str, home: Path):
    blockers=[];detected=None;target=None
    if system not in SYSTEMS or "retroarch" not in SYSTEMS[system].emulator_candidates:
        blockers.append("RetroArch n’est pas compatible avec ce système")
    else:
        detected=_retroarch(home,system)
        if not detected: blockers.append("RetroArch compatible n’est pas installé")
    arch=host_architecture();packaging="flatpak" if detected and detected.get("backend")=="flatpak" else "native"
    try:
        raw=store.core_component_preflight(component_id,system,arch,"glibc",packaging)
    except Exception as exc:
        return {"allowed":False,"blockers":[*blockers,"Préflight du core GameSourceHub indisponible"],
                "component_id":str(component_id)[:240],"system":system,"core_id":"","name":"",
                "version":"","license":"","archive_size":0,"file_size":0,"filename":"",
                "runtime_verified":False,"preview_token":"","_error":type(exc).__name__}
    core_id=str(raw.get("coreId") or "");filename=str(raw.get("filename") or "")
    systems=raw.get("systems") if isinstance(raw.get("systems"),list) else []
    artifact=raw.get("artifact") if isinstance(raw.get("artifact"),dict) else {}
    archive=raw.get("archive") if isinstance(raw.get("archive"),dict) else {}
    destination=raw.get("destination") if isinstance(raw.get("destination"),dict) else {}
    transaction=raw.get("transaction") if isinstance(raw.get("transaction"),dict) else {}
    expected=archive.get("expectedEntries") if isinstance(archive.get("expectedEntries"),list) else []
    archive_sha=str(artifact.get("sha256") or "").lower();file_sha=str(archive.get("entrySha256") or "").lower()
    try: archive_size=_int(artifact.get("sizeBytes"),MAX_ARCHIVE);file_size=_int(archive.get("entrySizeBytes"),MAX_FILE)
    except (TypeError,ValueError): archive_size=file_size=0;blockers.append("Tailles du core invalides")
    contract=RETROARCH_CORES.get(core_id)
    if not contract or system not in contract[1]: blockers.append("Core non reconnu ou incompatible avec la console")
    if filename!=core_id+"_libretro.so" or expected!=[filename] or destination.get("filename")!=filename:
        blockers.append("Nom ou archive du core non conforme")
    if raw.get("architecture")!=arch or raw.get("abi")!="glibc" or raw.get("architectureIsClientTarget") is not True:
        blockers.append("Architecture ou ABI du core incompatible")
    if (raw.get("allowed") is not True or raw.get("installSupported") is not True
            or raw.get("payloadVerified") is not True or raw.get("elfStructureVerified") is not True
            or artifact.get("representation")!="zip_archive" or artifact.get("payloadVerified") is not True):
        blockers.append("Payload ou structure ELF non certifié")
    if not SHA.fullmatch(archive_sha) or not SHA.fullmatch(file_sha): blockers.append("Empreintes SHA-256 invalides")
    if (archive.get("rejectExtraEntries") is not True or archive.get("rejectLinks") is not True
            or archive.get("rejectAbsoluteOrTraversalPaths") is not True
            or destination.get("logicalBase")!="retroarch_user_cores_directory"
            or destination.get("overwriteAllowed") is not False):
        blockers.append("Règles d’extraction ou de destination insuffisantes")
    if (raw.get("downloadConsentRequired") is not True or raw.get("installConsentRequired") is not True
            or transaction.get("stageBeforeWrite") is not True
            or transaction.get("preserveExistingFiles") is not True
            or transaction.get("recordInstalledHash") is not True):
        blockers.append("Consentement ou transaction du core incomplet")
    path=str(artifact.get("urlPath") or "")
    if not path.startswith("/api/rom-store-downloads/core-components/") or not path.endswith("/payload"):
        blockers.append("Chemin de téléchargement fournisseur invalide")
    if detected:
        try:
            target=_destination(home,detected)/filename
            if target.exists() or target.is_symlink(): blockers.append("Un core portant ce nom existe déjà ; aucun écrasement")
        except ValueError as exc: blockers.append(str(exc))
    if not shutil.which("readelf"):
        # The downloaded core is validated with readelf: say so before downloading it
        # (audit B-04, 17/11/2026; SteamOS images may lack binutils).
        blockers.append("readelf (binutils) est requis pour valider le core et n’est pas installé")
    return {"allowed":not blockers,"blockers":blockers,"component_id":component_id,"system":system,
      "core_id":core_id,"name":str(raw.get("name") or core_id)[:200],"version":str(raw.get("version") or "")[:80],
      "license":str(raw.get("license") or "")[:120],"archive_size":archive_size,"file_size":file_size,
      "filename":filename,"runtime_verified":raw.get("runtimeCompatibilityVerified") is True,
      "runtime_test_required":transaction.get("runtimeTestRequired") is True,"preview_token":"",
      "provider_diagnostic":public_diagnostic(raw.get("_gsh_diagnostic")),
      "_target":str(target) if target else "","_url":store._url(path),"_archive_sha":archive_sha,
      "_file_sha":file_sha,"_required_symbols":[str(x)[:120] for x in raw.get("requiredExportSymbols",[])[:32]],
      "_needed_libraries":[str(x)[:120] for x in raw.get("neededLibraries",[])[:32]],
      "_symbol_versions":[str(x)[:120] for x in raw.get("requiredSymbolVersions",[])[:64]],
      "_revision":str(raw.get("revision") or "")[:120]}

def public_plan(value: dict):
    return {key:item for key,item in value.items() if not key.startswith("_")}

def _sha(path: Path):
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        while chunk:=stream.read(1024*1024): digest.update(chunk)
    return digest.hexdigest()

def _static_checks(path: Path, value: dict):
    if not _is_elf_shared_object(path): raise ValueError("Le payload n’est pas un objet ELF partagé compatible")
    readelf=shutil.which("readelf")
    if not readelf: raise RuntimeError("readelf est requis pour valider le core")
    def run(*args):
        result=subprocess.run([readelf,*args,str(path)],capture_output=True,text=True,timeout=20,check=False)
        if result.returncode: raise ValueError("readelf a refusé le core")
        return result.stdout
    symbols=run("-Ws");dynamic=run("-d");versions=run("--version-info")
    for symbol in value["_required_symbols"]:
        if not re.search(r"\b"+re.escape(symbol)+r"\b",symbols): raise ValueError(f"Symbole Libretro absent: {symbol}")
    for library in value["_needed_libraries"]:
        if library not in dynamic: raise ValueError(f"Dépendance ELF absente: {library}")
    for version in value["_symbol_versions"]:
        if version not in versions: raise ValueError(f"Version de symbole absente: {version}")

def install(value: dict, base: Path, cancel=None, progress=None):
    """25/12/2026: the verified archive and the staged copy are removed once the core is in place or refused; only a
    download interrupted before its end keeps its resumable part (download.py)."""
    if not value.get("allowed"): raise PermissionError("Core Libretro non installable")
    base=Path(base);staging=base/"core-components";staging.mkdir(parents=True,exist_ok=True)
    archive_path=staging/(value["component_id"].replace(":","_")+".zip")
    extracted=staging/(value["component_id"].replace(":","_")+".so.staged")
    try:
        return _install(value,base,archive_path,extracted,cancel,progress)
    finally:
        for leftover in (archive_path,extracted):
            try:
                if leftover.is_file() and not leftover.is_symlink(): leftover.unlink()
            except OSError: pass


def _install(value: dict, base: Path, archive_path: Path, extracted: Path, cancel, progress):
    host=(urlsplit(value["_url"]).hostname or "").lower()
    result=download_file(value["_url"],archive_path,[host],value["_archive_sha"],cancel,progress)
    if result["bytes"]!=value["archive_size"] or archive_path.stat().st_size!=value["archive_size"]:
        raise ValueError("Taille de l’archive différente du préflight")
    if cancel is not None and cancel.is_set(): raise InterruptedError("Installation du core annulée")
    if extracted.exists(): extracted.unlink()
    with zipfile.ZipFile(archive_path) as source:
        infos=source.infolist()
        if len(infos)!=1 or infos[0].filename!=value["filename"] or infos[0].is_dir():
            raise ValueError("L’archive ne contient pas l’unique core attendu")
        info=infos[0];mode=(info.external_attr>>16)&0o170000
        if mode==0o120000 or info.file_size!=value["file_size"] or info.file_size>MAX_FILE:
            raise ValueError("Entrée ZIP lien ou taille inattendue")
        fd=os.open(extracted,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o700)
        with source.open(info) as incoming,os.fdopen(fd,"wb") as outgoing:
            shutil.copyfileobj(incoming,outgoing,1024*1024);outgoing.flush();os.fsync(outgoing.fileno())
    if _sha(extracted)!=value["_file_sha"]: extracted.unlink(missing_ok=True);raise ValueError("SHA-256 du core extrait invalide")
    _static_checks(extracted,value)
    target=Path(value["_target"])
    if target.exists() or target.is_symlink(): raise FileExistsError("Le core cible existe déjà")
    try: publish(extracted,target)
    except OSError as exc:
        if exc.errno!=errno.EXDEV: raise
        fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o700)
        try:
            with extracted.open("rb") as incoming,os.fdopen(fd,"wb") as outgoing:
                shutil.copyfileobj(incoming,outgoing,1024*1024);outgoing.flush();os.fsync(outgoing.fileno())
        except Exception: target.unlink(missing_ok=True);raise
    os.chmod(target,0o700);extracted.unlink(missing_ok=True)
    manifest=base/"core-components-installed.json";records=[]
    if manifest.is_symlink(): target.unlink(missing_ok=True);raise ValueError("Manifest de cores symbolique interdit")
    try: records=json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else []
    except (OSError,ValueError): records=[]
    records=[x for x in records[-255:] if isinstance(x,dict) and x.get("component_id")!=value["component_id"]]
    records.append({"component_id":value["component_id"],"core_id":value["core_id"],"system":value["system"],
      "filename":value["filename"],"sha256":value["_file_sha"],"revision":value["_revision"],
      "runtime_verified":False})
    temp=manifest.with_suffix(".tmp")
    if temp.is_symlink(): target.unlink(missing_ok=True);raise ValueError("Staging du manifeste symbolique interdit")
    try:
        fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            json.dump(records,stream,indent=2);stream.flush();os.fsync(stream.fileno())
        os.replace(temp,manifest)
    except Exception:
        temp.unlink(missing_ok=True);target.unlink(missing_ok=True);raise
    if progress: progress(100,"complete",100,"Core installé et contrôles ELF terminés ; test jeu restant")
    return {"installed":True,"core_id":value["core_id"],"system":value["system"],"filename":value["filename"],
            "sha256":value["_file_sha"],"runtime_verified":False,"runtime_test_required":True}
