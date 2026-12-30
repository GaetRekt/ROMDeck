"""Verified, consented installation of redistributable emulator system assets."""
from __future__ import annotations

import errno
import hashlib
import json
import os
import shutil
import time
import zipfile
from pathlib import Path
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from .download import download_file
from .publish import NO_HARD_LINKS, publish
from .scanner import sha256_file
from .path_policy import unsafe_content_root
from .storage import external_path_available
from .gsh_store import public_diagnostic
from .bios import assembled_digest

REDISTRIBUTABLE = frozenset({"allowed", "permitted", "redistributable", "freely_redistributable", "open_source"})
DIRECT_ACQUISITION = frozenset({"direct_download", "remote_file", "remote_binary"})
FILE_REPRESENTATIONS = frozenset({"file", "binary", "raw", "bios_image", "firmware_file"})
PROVIDER_FILE_REPRESENTATIONS = FILE_REPRESENTATIONS | frozenset({"raw_file", "system_file"})
PROVIDER_ARCHIVE_REPRESENTATIONS = frozenset({"zip_archive", "system_archive"})
MAX_LOCAL_IMPORT_BYTES = 4 * 1024**3
MAX_ARCHIVE_MEMBERS = 4096
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 8 * 1024**3

# Small, reviewed manifests for freely redistributable system software whose
# upstream publishes both the licence and reproducible checksums.  This is not
# a bypass for RetroBIOS metadata: every entry must be independently auditable.
CURATED_REQUIREMENTS = {
  "sys:romdeck-psx-openbios-20241206": {
    "schema":"romdeck-curated-system-download-v1",
    "system_catalog_revision":"romdeck-curated-20241206",
    "download_consent_required":True,"payload_verification_required":True,
    "provides_binary_files":True,"supports_install":True,"supports_readiness":True,
    "requirement":{
      "id":"sys:romdeck-psx-openbios-20241206","title":"PCSX-Redux OpenBIOS (Libreboot)",
      "system":"psx","emulator":"duckstation","content_type":"bios",
      "source_id":"libreboot","version":"20241206","expected_path":"openbios.bin",
      "expected_path_base":"emulator_system_directory","install_supported":True,
      "content_verified":True,"automatic_ready_evaluation":True,
      "redistribution":"open_source","acquisition":"direct_download",
      "license":"MIT","source_url":"https://libreboot.org/docs/install/playstation.html"},
    "candidates":[{
      "id":"libreboot:20241206:openbios.bin",
      "url":"https://www.mirrorservice.org/sites/libreboot.org/release/stable/20241206/roms/playstation/openbios.bin",
      "filename":"openbios.bin","size":524288,"representation":"bios_image",
      "version":"20241206","hashes":[{
        "algorithm":"sha256","value":"57253fe00a1b2148e61da9955d0f327e21400ae84324e27c09a15c26252710ca",
        "verified":True,"scope":"file"}],
      "verified":True,"automatic_install_supported":True,
      "emulator_compatibility_verified":True,"payload_verification_required":True,
      "allowed_hosts":["www.mirrorservice.org"],"https_only":True,
      "forward_credentials":False}]
  }
}


def curated_items(system: str, content_type: str) -> list[dict]:
    """Public cards for the reviewed free-software manifests above."""
    items=[]
    for contract in CURATED_REQUIREMENTS.values():
        requirement=contract["requirement"]
        if requirement["system"]!=system or requirement["content_type"]!=content_type:
            continue
        candidate=contract["candidates"][0]
        items.append({
          "id":requirement["id"],"title":requirement["title"],"system":system,
          "source_id":requirement["source_id"],"emulator":requirement["emulator"],
          "content_type":content_type,"content_label":content_type.upper(),
          "content_verified":True,"install_supported":True,"regions":[],"availability":{},
          "expected_path":requirement["expected_path"],
          "expected_path_base":requirement["expected_path_base"],"size":candidate["size"],
          "version":requirement["version"],"file_hashes":candidate["hashes"],
          "acquisition":requirement["acquisition"],
          "redistribution":requirement["redistribution"],"required":False,"optional":False,
          "requirement_logic":"free_firmware_alternative","note":(
            "Alternative libre MIT vérifiée. Compatibilité inférieure possible à un dump Sony ; "
            "aucun BIOS existant n’est remplacé."),"candidate_count":1,
          "download_available":True,"automatic_ready_evaluation":True,
          "license":requirement["license"],"source_url":requirement["source_url"]})
    return items


def _relative_path(value: str) -> Path | None:
    if not isinstance(value,str) or not value or len(value)>240:
        return None
    path=Path(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        return None
    return path


# `emulator_writable_data` assets (GameSourceHub 0.1.334, Xbox hard disk image for xemu) go
# into the emulator's own data folder, which the emulator keeps writing to afterwards.
MUTABLE_SOURCE_SUFFIX = "-emulator-writable"
WRITABLE_DATA_ROOTS = {"xemu": (".var/app/app.xemu.xemu/data/xemu/xemu", "app.xemu.xemu")}
_HOME: Path | None = None


def configure_home(home) -> None:
    """The user's home, set by the service: writable emulator data lives under it."""
    global _HOME
    _HOME=Path(home) if home else None


def _flatpak_installed(home: Path, app_id: str) -> bool:
    return any((root/app_id).is_dir() for root in (Path("/var/lib/flatpak/app"),
                                                     home/".local/share/flatpak/app"))


def writable_data_root(emulator: str) -> Path | None:
    entry=WRITABLE_DATA_ROOTS.get(emulator)
    return (_HOME/entry[0]) if entry and _HOME is not None else None


def _writable_target(requirement: dict) -> tuple[Path | None,str]:
    emulator=str(requirement.get("emulator") or "")
    relative=_relative_path(requirement.get("expected_path"))
    entry=WRITABLE_DATA_ROOTS.get(emulator)
    if entry is None or _HOME is None:
        return None,"Données inscriptibles de cet émulateur non prises en charge"
    if relative is None:
        return None,"Chemin logique BIOS absent ou dangereux"
    home=_HOME
    if not _flatpak_installed(home,entry[1]):
        return None,f"Installer d’abord le Flatpak {entry[1]}"
    root=home/entry[0];target=root/relative
    current=home
    for part in Path(entry[0],relative).parts[:-1]:
        current=current/part
        if current.is_symlink():
            return None,"Un parent de destination est un lien symbolique"
    if target.is_symlink():
        return None,"La destination est un lien symbolique"
    try:
        target.resolve(strict=False).relative_to(root.resolve(strict=False))
    except (ValueError,OSError,RuntimeError):
        return None,"Destination hors des données de l’émulateur"
    return target,""


def _allowed_root(target: Path, bios_roots) -> Path | None:
    """The BIOS root, or emulator data folder, that holds this destination."""
    roots=[Path(value).expanduser().resolve() for value in list(bios_roots or ())[:32]]
    roots+=[root.resolve() for root in (writable_data_root(name) for name in WRITABLE_DATA_ROOTS)
            if root is not None and root.is_dir()]
    return next((root for root in roots if root in target.parents),None)


def _target(requirement: dict, bios_roots: list[str]) -> tuple[Path | None,str]:
    base=str(requirement.get("expected_path_base") or "")
    if base=="emulator_writable_data":
        return _writable_target(requirement)
    relative=_relative_path(requirement.get("expected_path"))
    if base!="emulator_system_directory":
        if base=="emulator_firmware_import":
            return None,"Ce firmware exige l’adaptateur d’import propre à l’émulateur"
        return None,"Base de destination émulateur non prise en charge"
    if relative is None:
        return None,"Chemin logique BIOS absent ou dangereux"
    roots=[]
    for value in bios_roots[:32]:
        try:
            root=Path(value).expanduser().resolve(strict=True)
        except (OSError,RuntimeError):
            continue
        if unsafe_content_root(root) or not external_path_available(root):
            continue
        if root.is_dir() and os.access(root,os.W_OK) and root not in roots:
            roots.append(root)
    if not roots:
        return None,"Configurer un dossier BIOS/firmware existant et accessible en écriture"
    root=roots[0]
    target=root/relative
    try:
        target.resolve(strict=False).relative_to(root)
    except (ValueError,OSError,RuntimeError):
        return None,"Destination hors du dossier BIOS autorisé"
    current=root
    for part in relative.parts[:-1]:
        current=current/part
        if current.is_symlink():
            return None,"Un parent de destination est un lien symbolique"
    if target.is_symlink():
        return None,"La destination BIOS est un lien symbolique"
    return target,""


def _token(plan: dict) -> str:
    bounded={key:plan.get(key) for key in (
      "requirement_id","candidate_id","system_catalog_revision","target","sha256","size","url",
      "preparation_mode","representation","hash_scope","preserve_container",
      "archive_inspection_required","assembly","writable_data")}
    return hashlib.sha256(json.dumps(bounded,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def _safe_archive_member(name: str) -> bool:
    if not isinstance(name,str) or not name or "\x00" in name or "\\" in name:
        return False
    path=PurePosixPath(name)
    return (not path.is_absolute() and not name.startswith("/")
            and all(part not in ("", ".", "..") for part in path.parts))


def _inspect_zip(path: Path, maximum_archive_bytes: int = 0) -> dict:
    """Inspect a provider archive without extracting or trusting member metadata."""
    size=path.stat().st_size
    limit=maximum_archive_bytes if 0<maximum_archive_bytes<=MAX_LOCAL_IMPORT_BYTES else MAX_LOCAL_IMPORT_BYTES
    if size<=0 or size>limit:
        raise ValueError("Taille de l’archive système hors limite")
    try:
        with zipfile.ZipFile(path,"r") as archive:
            members=archive.infolist()
            if not members or len(members)>MAX_ARCHIVE_MEMBERS:
                raise ValueError("Nombre de membres de l’archive système hors limite")
            total=0;files=0
            for item in members:
                if not _safe_archive_member(item.filename):
                    raise ValueError("Chemin dangereux détecté dans l’archive système")
                mode=(item.external_attr >> 16) & 0o170000
                if mode==0o120000:
                    raise ValueError("Lien symbolique interdit dans l’archive système")
                if item.file_size<0 or item.compress_size<0:
                    raise ValueError("Métadonnées d’archive système invalides")
                total+=item.file_size
                if total>MAX_ARCHIVE_UNCOMPRESSED_BYTES:
                    raise ValueError("Contenu décompressé de l’archive système hors limite")
                if not item.is_dir(): files+=1
            if files==0:
                raise ValueError("L’archive système ne contient aucun fichier")
    except zipfile.BadZipFile as error:
        raise ValueError("Le payload déclaré ZIP n’est pas une archive ZIP valide") from error
    return {"members":len(members),"files":files,"uncompressed_bytes":total}


def _local_token(plan: dict) -> str:
    bounded={key:plan.get(key) for key in (
      "requirement_id","catalog_revision","source","source_size","source_mtime_ns",
      "sha256","target","verified")}
    return hashlib.sha256(json.dumps(bounded,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def _allowed_local_file(value: str, allowed_roots: list[Path]) -> tuple[Path | None,str]:
    if not isinstance(value,str) or not value or len(value)>2000 or not Path(value).is_absolute():
        return None,"Choisir un fichier local absolu"
    raw=Path(value).expanduser()
    if raw.is_symlink(): return None,"Les liens symboliques ne sont pas acceptés pour un import système"
    try: source=raw.resolve(strict=True)
    except (OSError,RuntimeError): return None,"Fichier local introuvable"
    if not source.is_file(): return None,"La source doit être un fichier ordinaire"
    try: size=source.stat().st_size
    except OSError: return None,"Fichier local illisible"
    if size<=0 or size>MAX_LOCAL_IMPORT_BYTES: return None,"Taille du fichier système hors limite"
    permitted=False
    for raw_root in allowed_roots[:64]:
        try: root=Path(raw_root).expanduser().resolve(strict=True)
        except (OSError,RuntimeError): continue
        if root.is_dir() and (source==root or source.is_relative_to(root)):
            permitted=True;break
    if not permitted: return None,"Source hors des dossiers d’import autorisés"
    return source,""


def local_import_plan(store, requirement_id: str, system: str, content_type: str,
                      source_path: str, bios_roots: list[str], allowed_roots: list[Path]) -> dict:
    requirement=store.system_asset_requirement(requirement_id,system,content_type)
    blockers=[]
    target,target_error=_target(requirement,bios_roots)
    if target_error: blockers.append(target_error)
    source,source_error=_allowed_local_file(source_path,allowed_roots)
    if source_error: blockers.append(source_error)
    source_size=source.stat().st_size if source is not None else 0
    expected_size=int(requirement.get("size") or 0)
    if expected_size and source_size and source_size!=expected_size:
        blockers.append("La taille du fichier ne correspond pas au manifeste")
    declared=requirement.get("file_hashes") if isinstance(requirement.get("file_hashes"),list) else []
    if not declared: blockers.append("Le manifeste ne fournit aucune empreinte exploitable")
    digests={}
    if source is not None:
        # One read for both digests; the SHA-256 is always needed below (audit B-06: up to
        # three full reads of the same file, 17/11/2026).
        algorithms={str(item.get("algorithm") or "").lower() for item in declared if isinstance(item,dict)}
        sha_digest=hashlib.sha256()
        md5_digest=hashlib.md5(usedforsecurity=False) if "md5" in algorithms else None
        with source.open("rb") as handle:
            for chunk in iter(lambda:handle.read(1024*1024),b""):
                sha_digest.update(chunk)
                if md5_digest is not None: md5_digest.update(chunk)
        digests["sha256"]=sha_digest.hexdigest()
        if md5_digest is not None: digests["md5"]=md5_digest.hexdigest()
    matched=[item for item in declared if isinstance(item,dict)
             and digests.get(str(item.get("algorithm") or "").lower())==str(item.get("value") or "").lower()]
    if declared and source is not None and not matched:
        blockers.append("L’empreinte du fichier ne correspond à aucune variante déclarée")
    verified=bool(requirement.get("content_verified") and any(item.get("verified") is True for item in matched))
    sha=digests.get("sha256","")
    result={"allowed":not blockers,"blockers":blockers,"requirement_id":requirement_id,
      "title":str(requirement.get("title") or "")[:500],"system":str(requirement.get("system") or system)[:96],
      "emulator":str(requirement.get("emulator") or "")[:96],"content_type":content_type,
      "source_id":str(requirement.get("source_id") or "gamesourcehub")[:96],
      "version":str(requirement.get("version") or "")[:80],"source":str(source) if source else "",
      "source_size":source_size,"source_mtime_ns":source.stat().st_mtime_ns if source else 0,
      "sha256":sha,"target":str(target) if target else "","verified":verified,
      "verification_state":"verified" if verified else "hash_matched_unverified",
      "catalog_revision":str(requirement.get("catalog_revision") or "")[:120]}
    result["preview_token"]=_local_token(result) if result["allowed"] else ""
    return result


def import_local(db, store, requirement_id: str, system: str, content_type: str, source_path: str,
                 preview_token: str, bios_roots: list[str], allowed_roots: list[Path],
                 cancel=None, progress=None) -> dict:
    current=local_import_plan(store,requirement_id,system,content_type,source_path,bios_roots,allowed_roots)
    if not current["allowed"]: raise PermissionError(" ; ".join(current["blockers"]))
    if not preview_token or preview_token!=_local_token(current):
        raise ValueError("L’aperçu d’import BIOS/firmware est périmé")
    source=Path(current["source"]);target=Path(current["target"])
    target.parent.mkdir(parents=True,exist_ok=True)
    root=_allowed_root(target,bios_roots)
    if root is None or target.is_symlink() or not target.parent.resolve().is_relative_to(root):
        raise ValueError("Destination BIOS devenue dangereuse")
    if cancel is not None and cancel.is_set(): raise InterruptedError("Import annulé avant copie")
    if target.exists():
        if not target.is_file() or target.is_symlink() or sha256_file(target)!=current["sha256"]:
            raise FileExistsError("Un BIOS/firmware différent existe déjà ; aucun écrasement automatique")
        state="already-present"
    elif source==target:
        state="already-present"
    else:
        staging=target.with_name(target.name+".romdeck-importing")
        if staging.exists() or staging.is_symlink(): raise FileExistsError("Un staging d’import existe déjà")
        if progress: progress(15,"copying",0,"Copie du fichier système utilisateur")
        try:
            with source.open("rb") as reader,staging.open("xb") as writer:
                copied=0
                while True:
                    if cancel is not None and cancel.is_set(): raise InterruptedError("Import annulé")
                    chunk=reader.read(1024*1024)
                    if not chunk: break
                    writer.write(chunk);copied+=len(chunk)
                    if progress: progress(15+70*copied/max(1,current["source_size"]),"copying",
                                           100*copied/max(1,current["source_size"]),"Copie vérifiée")
                writer.flush();os.fsync(writer.fileno())
            if sha256_file(staging)!=current["sha256"]:
                raise ValueError("Le staging ne correspond plus au fichier prévisualisé")
            publish(staging,target)
        finally:
            staging.unlink(missing_ok=True)
        state="imported"
    if progress: progress(95,"recording",100,"Enregistrement du manifeste local")
    now=time.time();verification_source=("gamesourcehub-verified-user-import" if current["verified"]
                                         else "gamesourcehub-unverified-user-import")
    with db.transaction() as connection:
        connection.execute('''INSERT INTO system_assets(requirement_id,source_id,system,emulator,
          content_type,version,target_path,sha256,size,installed_at,verified,verification_source)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(requirement_id) DO UPDATE SET
          source_id=excluded.source_id,system=excluded.system,emulator=excluded.emulator,
          content_type=excluded.content_type,version=excluded.version,target_path=excluded.target_path,
          sha256=excluded.sha256,size=excluded.size,installed_at=excluded.installed_at,
          verified=excluded.verified,verification_source=excluded.verification_source''',
          (requirement_id,current["source_id"],current["system"],current["emulator"],content_type,
           current["version"],str(target),current["sha256"],current["source_size"],now,
           int(current["verified"]),verification_source))
    return {"ok":True,"state":state,"requirement_id":requirement_id,"system":current["system"],
            "emulator":current["emulator"],"target":str(target),"sha256":current["sha256"],
            "size":current["source_size"],"verified":current["verified"],
            "verification_state":current["verification_state"]}


def _assembled_parts_match(directory: Path, assembly: dict) -> bool:
    """True only for the exact files of the declared set directory, nothing more."""
    try:
        if directory.is_symlink() or not directory.is_dir(): return False
        names=sorted(item.name for item in directory.iterdir())
        if names!=sorted(part["name"] for part in assembly["parts"]): return False
        for part in assembly["parts"]:
            file=directory/part["name"]
            if (file.is_symlink() or not file.is_file() or file.stat().st_size!=part["size"]
                    or hashlib.sha1(file.read_bytes()).hexdigest()!=part["sha1"]):
                return False
        return True
    except OSError:
        return False


def _assemble(source: Path, target: Path, assembly: dict, cancel=None) -> None:
    """Split the verified combined dump into a staging folder, check every part by SHA-1,
    then rename the folder into place. Nothing is written at the target on failure."""
    data=source.read_bytes()
    if len(data)!=assembly["total_size"]:
        raise ValueError("La taille du dump ne correspond pas à l’assemblage déclaré")
    staging=target.with_name(target.name+".romdeck-installing")
    if staging.exists() or staging.is_symlink():
        raise FileExistsError("Un staging BIOS existe déjà")
    staging.mkdir()
    try:
        for part in assembly["parts"]:
            chunk=data[part["offset"]:part["offset"]+part["size"]]
            if len(chunk)!=part["size"] or hashlib.sha1(chunk).hexdigest()!=part["sha1"]:
                raise ValueError(f"La partie {part['name']} ne correspond pas à son empreinte SHA-1")
            with (staging/part["name"]).open("xb") as writer:
                writer.write(chunk);writer.flush();os.fsync(writer.fileno())
        if cancel is not None and cancel.is_set():
            raise InterruptedError("Installation RetroBIOS annulée avant publication")
        if target.exists() or target.is_symlink():
            raise FileExistsError("Un BIOS différent existe déjà ; aucun écrasement automatique")
        os.rename(staging,target)
    except BaseException:
        shutil.rmtree(staging,ignore_errors=True)
        raise


def plan(store, requirement_id: str, bios_roots: list[str], context: dict | None = None) -> dict:
    contract=CURATED_REQUIREMENTS.get(requirement_id)
    if contract is None:
        contract=(store.system_asset_preflight(requirement_id,context) if context
                  else store.system_asset_preflight(requirement_id))
    requirement=contract["requirement"]
    provider_authorized=contract.get("provider_acquisition_authorized") is True
    preparation=contract.get("preparation") if isinstance(contract.get("preparation"),dict) else {}
    import_contract=(preparation.get("import_contract")
                     if isinstance(preparation.get("import_contract"),dict) else {})
    destination=(import_contract.get("destination")
                 if isinstance(import_contract.get("destination"),dict) else {})
    validation=(import_contract.get("validation")
                if isinstance(import_contract.get("validation"),dict) else {})
    expected_relative=str(requirement.get("expected_path") or "")
    source_relative=str(destination.get("source_relative_path") or "")
    provider_preparation=(provider_authorized
      and contract.get("acquisition_allowed") is True
      and contract.get("acquisition_plan_available") is True
      and preparation.get("contract_version")==1
      and preparation.get("execution_owner")=="romdeck"
      and preparation.get("action")=="download_stage_verify_then_client_import"
      and preparation.get("provider_authorized") is True
      and preparation.get("acquisition_allowed") is True
      and preparation.get("client_payload_verification_required") is True
      and preparation.get("client_runtime_validation_required") is True
      and preparation.get("preserve_existing_files") is True
      and preparation.get("ready_must_be_computed_locally") is True
      and import_contract.get("schema")=="gamesourcehub-system-import-v1"
      and import_contract.get("contract_version")==1
      and import_contract.get("execution_owner")=="romdeck"
      and import_contract.get("client_import_authorized") is True
      and import_contract.get("starts_import") is False
      and import_contract.get("client_payload_verification_required") is True
      and import_contract.get("client_runtime_validation_required") is True
      and destination.get("logical_base") in ("emulator_system_directory","emulator_writable_data")
      and destination.get("logical_base")==str(requirement.get("expected_path_base") or "")
      and destination.get("absolute_path_provided") is False
      and destination.get("writable") is (destination.get("logical_base")=="emulator_writable_data")
      and source_relative==expected_relative
      and _relative_path(source_relative) is not None
      and validation.get("preserve_existing_files") is True)
    blockers=[]
    if not provider_preparation:
        for item in contract.get("blockers",[])[:16]:
            if isinstance(item,dict) and item.get("detail"):
                blockers.append(f"GameSourceHub [{str(item.get('code') or 'blocked')[:80]}] : {str(item['detail'])[:500]}")
    if not provider_preparation and not contract.get("provides_binary_files"):
        blockers.append("GameSourceHub ne fournit pas encore les octets")
    if not provider_preparation and not contract.get("supports_install"): blockers.append("GameSourceHub interdit l’installation automatique")
    if not provider_preparation and not contract.get("supports_readiness"): blockers.append("GameSourceHub ne certifie pas encore la readiness")
    if not contract.get("download_consent_required"): blockers.append("Le contrat de consentement explicite manque")
    if not contract.get("payload_verification_required"): blockers.append("La vérification du payload n’est pas obligatoire")
    if not provider_preparation and not requirement.get("install_supported"): blockers.append("Cette exigence n’est pas déclarée installable")
    if not provider_preparation and not requirement.get("content_verified"): blockers.append("Le contenu système n’est pas vérifié")
    if not provider_preparation and not requirement.get("automatic_ready_evaluation"): blockers.append("La readiness automatique n’est pas supportée")
    if not provider_authorized and str(requirement.get("redistribution") or "").lower() not in REDISTRIBUTABLE:
        blockers.append("Droit de redistribution automatique non établi")
    if not provider_authorized and str(requirement.get("acquisition") or "").lower() not in DIRECT_ACQUISITION:
        blockers.append("Mode d’acquisition automatique non autorisé")
    target,target_error=_target(requirement,bios_roots)
    if target_error: blockers.append(target_error)
    eligible=[]
    for candidate in contract.get("candidates",[]):
        sha_item=next((item for item in candidate.get("hashes",[])
                       if item.get("algorithm")=="sha256"
                       and (provider_preparation or item.get("verified") is True)),{})
        sha=str(sha_item.get("value") or "")
        parsed=urlsplit(candidate.get("url") or "")
        host=(parsed.hostname or "").lower()
        representation=str(candidate.get("representation") or "").lower()
        hash_scope=str(candidate.get("hash_scope") or sha_item.get("scope") or "").lower()
        certified=(candidate.get("verified") is True
                and candidate.get("automatic_install_supported") is True
                and candidate.get("emulator_compatibility_verified") is True
                and representation in FILE_REPRESENTATIONS)
        raw_preparation=(provider_preparation and representation in PROVIDER_FILE_REPRESENTATIONS
                and hash_scope=="file" and validation.get("format") in {"system_file","file"}
                and str(validation.get("hash_scope") or "").lower() in {"","file"})
        archive_preparation=(provider_preparation and representation in PROVIDER_ARCHIVE_REPRESENTATIONS
                and hash_scope=="archive" and validation.get("format")=="system_archive"
                and str(validation.get("hash_scope") or "").lower()=="archive"
                and validation.get("preserve_container") is True
                and validation.get("archive_paths_must_be_safe") is True
                and validation.get("client_archive_inspection_required") is True
                and candidate.get("archive_policy",{}).get("preserve_container") is True
                and candidate.get("archive_policy",{}).get("client_inspection_required") is True
                and candidate.get("archive_policy",{}).get("reject_traversal_and_links") is True)
        validation_sha=next((str(item.get("value") or "") for item in validation.get("file_hashes",[])
                             if item.get("algorithm")=="sha256"
                             and str(item.get("scope") or "").lower()==hash_scope),"")
        validation_size=int(validation.get("size") or 0)
        if (candidate.get("id") and candidate.get("url") and candidate.get("filename")
                and candidate.get("size") and sha
                and (certified or raw_preparation or archive_preparation)
                and candidate.get("payload_verification_required") is True
                and candidate.get("https_only") is True
                and candidate.get("forward_credentials") is False
                and host in candidate.get("allowed_hosts",[])
                and (not provider_preparation or (validation_sha==sha
                     and validation_size==int(candidate.get("size") or 0)))):
            eligible.append((candidate,sha,hash_scope,archive_preparation))
    if len(eligible)!=1:
        blockers.append("Il faut exactement un artefact direct, vérifié et compatible avec l’émulateur")
    candidate,sha,hash_scope,archive_mode=(eligible[0] if len(eligible)==1 else ({},"","",False))
    assembly=requirement.get("assembly") if isinstance(requirement.get("assembly"),dict) else {}
    if assembly and not assembly.get("supported"):
        blockers.append("Assemblage déclaré par GameSourceHub non pris en charge par ROMDeck")
        assembly={}
    elif assembly and (archive_mode or hash_scope!="file"
                       or int(candidate.get("size") or 0)!=assembly.get("total_size")):
        blockers.append("Le fichier source ne correspond pas à l’assemblage déclaré")
        assembly={}
    already_installed=False
    writable=str(requirement.get("expected_path_base") or "")=="emulator_writable_data"
    if writable and target is not None and target.exists() and len(eligible)==1:
        # The emulator writes into this file (Xbox hard disk: saves, settings): whatever is
        # there is the player's, kept as it is and never replaced.
        if target.is_file() and not target.is_symlink():
            already_installed=True
            blockers.append("Ce fichier de l’émulateur existe déjà ; il est conservé tel quel")
        else:
            blockers.append("Un BIOS/firmware différent existe déjà ; aucun écrasement automatique")
    elif assembly and target is not None and target.exists() and len(eligible)==1:
        if _assembled_parts_match(target,assembly):
            already_installed=True
            blockers.append("Cet asset système exact est déjà installé et vérifié")
        else:
            blockers.append("Un BIOS/firmware différent existe déjà ; aucun écrasement automatique")
    elif target is not None and target.exists() and len(eligible)==1:
        expected_size=int(candidate.get("size") or 0)
        try:
            exact=(target.is_file() and not target.is_symlink()
                   and target.stat().st_size==expected_size
                   and sha256_file(target)==sha)
        except OSError:
            exact=False
        if exact:
            already_installed=True
            blockers.append("Cet asset système exact est déjà installé et vérifié")
        else:
            blockers.append("Un BIOS/firmware différent existe déjà ; aucun écrasement automatique")
    result={"allowed":not blockers,"blockers":blockers,"requirement_id":requirement_id,
      "title":str(requirement.get("title") or "")[:500],"system":str(requirement.get("system") or "")[:96],
      "emulator":str(requirement.get("emulator") or "")[:96],
      "content_type":str(requirement.get("content_type") or "")[:32],
      "source_id":str(requirement.get("source_id") or "")[:96],
      "version":str(candidate.get("version") or requirement.get("version") or "")[:80],
      "candidate_id":str(candidate.get("id") or "")[:240],"filename":str(candidate.get("filename") or "")[:240],
      "size":int(candidate.get("size") or 0),"sha256":sha,
      "preparation_mode":"provider_local_validation" if provider_preparation else "certified_download",
      "representation":str(candidate.get("representation") or "")[:40],
      "hash_scope":hash_scope,"preserve_container":archive_mode,
      "archive_inspection_required":archive_mode,
      "assembly":assembly,
      "writable_data":writable,
      "maximum_archive_bytes":int(candidate.get("archive_policy",{}).get("maximum_archive_bytes") or 0),
      "upstream_verified":candidate.get("verified") is True,
      "local_validation_required":provider_preparation,
      "target":str(target) if target is not None else "",
      "already_installed":already_installed,
      "acquisition_allowed":contract.get("acquisition_allowed") is True,
      "acquisition_plan_available":contract.get("acquisition_plan_available") is True,
      "provider_acquisition_authorized":contract.get("provider_acquisition_authorized") is True,
      "authorization_allowed":provider_authorized,
      "authorization_meaning":"provider_permission_separate_from_installability",
      "system_asset_delivery":(contract.get("system_asset_delivery")
        if isinstance(contract.get("system_asset_delivery"),dict) else {}),
      "provider_diagnostic":public_diagnostic(contract.get("_gsh_diagnostic")),
      "preparation":preparation,
      "system_catalog_revision":str(contract.get("system_catalog_revision") or "")[:120],
      "url":str(candidate.get("url") or "")[:2000],
      "allowed_hosts":list(candidate.get("allowed_hosts") or [])[:16]}
    result["preview_token"]=_token(result) if result["allowed"] else ""
    return result


def public_plan(value: dict) -> dict:
    return {key:item for key,item in value.items() if key not in ("url","allowed_hosts")}


def install(db, store, requirement_id: str, preview_token: str, bios_roots: list[str],
            download_root: Path, cancel=None, progress=None, context: dict | None = None) -> dict:
    current=plan(store,requirement_id,bios_roots,context)
    if not current["allowed"]:
        raise PermissionError(" ; ".join(current["blockers"]))
    if not preview_token or preview_token!=_token(current):
        raise ValueError("Le preview RetroBIOS est périmé ; vérifier à nouveau avant installation")
    target=Path(current["target"])
    target.parent.mkdir(parents=True,exist_ok=True)
    root=_allowed_root(target,bios_roots)
    if root is None or target.is_symlink() or not target.parent.resolve().is_relative_to(root):
        raise ValueError("Destination BIOS devenue dangereuse")
    assembly=current.get("assembly") or {}
    if target.exists() and assembly:
        if not _assembled_parts_match(target,assembly):
            raise FileExistsError("Un BIOS différent existe déjà ; aucun écrasement automatique")
        state="already-present"
    elif target.exists():
        if (target.is_file() and target.stat().st_size==current["size"]
                and sha256_file(target)==current["sha256"]):
            state="already-present"
        else:
            raise FileExistsError("Un BIOS différent existe déjà ; aucun écrasement automatique")
    else:
        storage=Path(download_root)/hashlib.sha256(requirement_id.encode()).hexdigest()[:24]
        storage.mkdir(parents=True,exist_ok=True)
        downloaded=download_file(current["url"],storage/current["filename"],current["allowed_hosts"],
                                 current["sha256"],cancel,progress)
        source=Path(downloaded["path"])
        if source.stat().st_size!=current["size"]:
            raise ValueError("La taille téléchargée ne correspond pas au manifeste")
        if current.get("archive_inspection_required"):
            _inspect_zip(source,int(current.get("maximum_archive_bytes") or 0))
        if cancel is not None and cancel.is_set():
            raise InterruptedError("Installation RetroBIOS annulée avant publication")
        if assembly:
            _assemble(source,target,assembly,cancel)
        else:
            try:
                # A file the emulator writes to gets its own copy, not a link to the download.
                if current.get("writable_data"): raise OSError(errno.EXDEV,"own copy")
                os.link(source,target)
            except OSError as error:
                if error.errno!=errno.EXDEV and error.errno not in NO_HARD_LINKS: raise
                staging=target.with_name(target.name+".romdeck-installing")
                if staging.exists() or staging.is_symlink():
                    raise FileExistsError("Un staging BIOS existe déjà")
                with source.open("rb") as reader, staging.open("xb") as writer:
                    shutil.copyfileobj(reader,writer,1024*1024);writer.flush();os.fsync(writer.fileno())
                if sha256_file(staging)!=current["sha256"]:
                    staging.unlink(missing_ok=True)
                    raise ValueError("Le staging BIOS ne correspond pas au manifeste")
                try: publish(staging,target)
                finally: staging.unlink(missing_ok=True)
        state="installed"
    # An assembled set is recorded by its folder digest, which readiness re-checks.
    recorded_size,recorded_sha=(assembled_digest(target) if assembly
                                else (current["size"],current["sha256"]))
    now=time.time()
    verified=current.get("preparation_mode")!="provider_local_validation"
    verification_source=('libreboot-verified-download' if current['source_id']=='libreboot'
                         else ('gamesourcehub-provider-hash-matched' if not verified
                               else 'gamesourcehub-download'))
    if current.get("writable_data"):
        # Checked when placed; the emulator changes it afterwards (MUTABLE_SOURCE_SUFFIX).
        verification_source+=MUTABLE_SOURCE_SUFFIX
    with db.transaction() as connection:
        connection.execute('''INSERT INTO system_assets(requirement_id,source_id,system,emulator,
          content_type,version,target_path,sha256,size,installed_at,verified,verification_source)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
          ON CONFLICT(requirement_id) DO UPDATE SET source_id=excluded.source_id,
          system=excluded.system,emulator=excluded.emulator,content_type=excluded.content_type,
          version=excluded.version,target_path=excluded.target_path,sha256=excluded.sha256,
          size=excluded.size,installed_at=excluded.installed_at,verified=excluded.verified,
          verification_source=excluded.verification_source ''',
          (requirement_id,current["source_id"],current["system"],current["emulator"],
           current["content_type"],current["version"],str(target),recorded_sha,recorded_size,now,
           int(verified),verification_source))
    return {"ok":True,"state":state,"requirement_id":requirement_id,"system":current["system"],
            "emulator":current["emulator"],"target":str(target),"sha256":current["sha256"],
            "size":current["size"],"verified":verified,"locally_hash_matched":True,
            "archive_inspected":bool(current.get("archive_inspection_required")),
            "assembled_parts":len(assembly.get("parts") or [])}


_GROUP_LABELS = {
    "regional_bios_alternatives": "BIOS régional",
    "ps-bios": "BIOS PlayStation",
    "switch-system-firmware": "firmware Switch",
    "ipl": "ROM de démarrage (IPL)",
    "font": "ROM de police",
}


def group_label(group_id) -> str:
    """Readable name for a provider alternative group; unknown ids keep their words."""
    value = str(group_id or "").strip()
    if not value: return "sans nom"
    return _GROUP_LABELS.get(value) or value.replace("_", " ").replace("-", " ")
