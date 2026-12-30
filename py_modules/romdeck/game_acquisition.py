"""Provider-authorized game acquisition, separate from certified installs.

This path never upgrades an unknown payload to a verified one.  It binds the
user to one provider-declared artifact, downloads into private staging,
computes the real local hash, inspects archives, and only then hands one
platform-compatible file to the transactional ROM importer.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import threading
import platform
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from .download import BLOCK_MAX, download_file
from . import owned_processes
from .discs import MAX_CUE_FILES
from .systems import SYSTEMS, canonical_system_id
from .bios import (REQUIRED_EXTERNAL_FIRMWARE, BUILTIN_REPLACEMENT_CORES, bundled_firmware_adapter, valid_prod_keys,
                   readiness as bios_readiness, managed_file_intact)
from .system_assets import plan as system_asset_plan, public_plan as public_system_asset_plan, group_label
from .emulators import (RETROARCH_CORES, retroarch_cores, provider_core_context_id,
                        emulator_choice, _selected_retroarch_core)
from .core_components import (plan as core_component_plan,
                              public_plan as public_core_component_plan,
                              host_architecture)
from .gsh_store import (PreflightContextError, ProviderTemporaryError, SnapshotMismatchError, same_provider_platform,
                        public_diagnostic)

ARCHIVES = frozenset({".zip", ".7z", ".rar"})
OPAQUE_ZIP_SYSTEMS = frozenset({"arcade", "fbneo", "mame", "model3", "naomi", "atomiswave", "neogeo"})
MAX_ARCHIVE_MEMBERS = 4096
SEVENZIP_VERSION = "26.06"
SEVENZIP_URL = "https://github.com/ip7z/7zip/releases/download/26.06/7z2606-linux-x64.tar.xz"
SEVENZIP_ARCHIVE_SHA256 = "2b539cf067b2ad48e1baa5093dbaa8818b73542d1222a0ffde9dc5f2922ea62e"
SEVENZIP_BINARY_SHA256 = "f94066e93f9a807547a3bff1021b3ec79d5ea4f57dfead018e9698182ad283b5"
SEVENZIP_BINARY_SIZE = 2878024
ZIP_MAGICS = (b"PK\x03\x04",b"PK\x05\x06",b"PK\x07\x08")
RAR4_MAGIC = b"Rar!\x1a\x07\x00"
RAR5_MAGIC = b"Rar!\x1a\x07\x01\x00"
SEVENZIP_MAGIC = b"7z\xbc\xaf\x27\x1c"
RAR_FORMATS = frozenset({"rar4","rar5"})
# Two downloads can end together: only one of them fetches the official 7-Zip.
_SEVENZIP_LOCK = threading.Lock()


def _core_preparation(store, system: str, emulator: dict, home: Path | None,
                      only_cores=None) -> dict:
    if emulator.get("adapter")!="retroarch" or not emulator.get("requires_core_selection"):
        return {}
    preferred=[core_id for core_id,contract in RETROARCH_CORES.items() if system in contract[1]]
    if only_cores:
        # GameSourceHub romsetConformance (0.1.316): only cores whose DAT matches this set.
        preferred=[core_id for core_id in only_cores if core_id in preferred]
    if not preferred:
        return {"action":"blocked","blockers":["Aucun core RetroArch allowlisté pour cette console"]}
    if home is not None:
        installed={item["id"] for item in retroarch_cores(home,system)}
        selected=next((core_id for core_id in preferred if core_id in installed),"")
        if selected:
            return {"action":"use_installed","core_id":selected,"component_id":"",
                    "source":"local","already_detected":True,"blockers":[]}
    try:
        catalog=store.core_components(system,host_architecture(),60,0)
    except Exception as exc:
        return {"action":"blocked","blockers":[
          f"Catalogue de cores GameSourceHub indisponible : {type(exc).__name__}"]}
    items=[item for item in catalog.get("items",[]) if isinstance(item,dict)
           and item.get("core_id") in preferred and system in item.get("systems",[])
           and item.get("payload_verified") is True and item.get("elf_verified") is True]
    items.sort(key=lambda item:preferred.index(item["core_id"]))
    if not items:
        return {"action":"blocked","blockers":[
          "GameSourceHub ne fournit aucun core Libretro vérifié compatible"]}
    item=items[0]
    result={"action":"install","core_id":item["core_id"],"component_id":item["id"],
      "source":"GameSourceHub","already_detected":False,"version":item.get("version",""),
      "archive_size":item.get("archive_size",0),"catalog_revision":catalog.get("revision",""),
      "blockers":[]}
    # When RetroArch already exists the complete immutable preview is available
    # now. For a first-ever installation it is intentionally finalized only
    # after Flatpak creates the user runtime directories.
    if home is not None and emulator.get("action")!="install":
        prepared=core_component_plan(store,item["id"],system,home)
        if prepared.get("allowed"):
            result["_install_plan"]=prepared
        else:
            result["action"]="blocked"
            result["blockers"]=[str(value)[:300] for value in prepared.get("blockers",[])[:8]]
    return result


def _sevenzip() -> str | None:
    return shutil.which("7zz") or shutil.which("7z") or shutil.which("7za")


def _portable_sevenzip_supported() -> bool:
    return platform.system()=="Linux" and platform.machine().lower() in {"x86_64","amd64"}


def _hash_file(path: Path, cancel=None) -> str:
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        while chunk:=stream.read(1024*1024):
            if cancel is not None and cancel.is_set():
                raise InterruptedError("Vérification de l’outil annulée")
            digest.update(chunk)
    return digest.hexdigest()


def _ensure_sevenzip(tools_root: Path, cancel=None, progress=None, archive_format: str = "") -> str:
    """The 7-Zip that reads this archive: the system's own, except for a RAR.

    Debian and Ubuntu build 7-Zip without its RAR decoder: their `7z` lists a RAR, then extracts nothing
    (« Unsupported Method »). A RAR therefore takes the official binary first, and the system's one only when the
    official binary cannot be had (offline, another architecture)."""
    system=_sevenzip()
    if archive_format in RAR_FORMATS:
        try:
            with _SEVENZIP_LOCK: return _official_sevenzip(tools_root,cancel,progress)
        except InterruptedError:
            raise
        except Exception:
            if not system: raise
            if progress: progress(1,"archive-tool",1,"Extracteur officiel indisponible : essai avec celui du système")
            return system
    if system: return system
    with _SEVENZIP_LOCK: return _official_sevenzip(tools_root,cancel,progress)


def _official_sevenzip(tools_root: Path, cancel=None, progress=None) -> str:
    """Install the immutable official 7zz console binary in private app data."""
    if not _portable_sevenzip_supported():
        raise RuntimeError("Aucun extracteur 7-Zip compatible avec cette architecture")
    root=Path(tools_root)/f"7zip-{SEVENZIP_VERSION}"
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    binary=root/"7zz";part=root/"7zz.part"
    if binary.is_symlink() or (binary.exists() and not binary.is_file()):
        raise ValueError("Extracteur 7-Zip local différent du manifeste immuable")
    if binary.exists():
        if (binary.stat().st_size==SEVENZIP_BINARY_SIZE
                and _hash_file(binary,cancel)==SEVENZIP_BINARY_SHA256):
            binary.chmod(0o700)
            return str(binary)
        # Cut by a stop while it was written: never run, fetched and checked again.
        binary.unlink()
    archive=root/"7z2606-linux-x64.tar.xz"
    if progress: progress(1,"archive-tool",1,"Préparation de l’extracteur 7-Zip officiel")
    download_file(SEVENZIP_URL,archive,["github.com"],SEVENZIP_ARCHIVE_SHA256,
                  cancel,progress)
    try:
        with tarfile.open(archive,"r:xz") as bundle:
            members=bundle.getmembers()
            chosen=next((item for item in members if item.name=="7zz"),None)
            if (chosen is None or not chosen.isfile() or chosen.size!=SEVENZIP_BINARY_SIZE
                    or len(members)>256):
                raise ValueError("Paquet 7-Zip officiel inattendu")
            source=bundle.extractfile(chosen)
            if source is None: raise ValueError("Binaire 7-Zip absent du paquet")
            # Under its final name only once complete: a stop in the middle never leaves a cut binary to refuse.
            part.unlink(missing_ok=True)
            with part.open("xb") as target:
                shutil.copyfileobj(source,target,1024*1024)
                target.flush();os.fsync(target.fileno())
        if _hash_file(part,cancel)!=SEVENZIP_BINARY_SHA256:
            raise ValueError("SHA-256 du binaire 7-Zip inattendu")
        part.chmod(0o700)
        os.replace(part,binary)
    finally:
        archive.unlink(missing_ok=True);part.unlink(missing_ok=True)
    return str(binary)


def _local_switch_keys(home: Path | None) -> Path | None:
    """Find a structurally valid key file already imported for a Switch runtime.

    Requirement identifiers may change when GameSourceHub refreshes its system
    catalogue.  A new identifier must not make the exact local prerequisite
    disappear: readiness is based on the bytes in the emulator directory, not
    on a previous provider row id.
    """
    if home is None:
        return None
    root=Path(home).resolve()
    candidates=(
      root/'.var/app/io.github.ryubing.Ryujinx/config/Ryujinx/system/prod.keys',
      root/'.var/app/org.ryujinx.Ryujinx/config/Ryujinx/system/prod.keys',
      root/'.config/Ryujinx/system/prod.keys',
      root/'.local/share/eden/keys/prod.keys',
      root/'.local/share/Eden/keys/prod.keys',
      root/'.config/eden/keys/prod.keys',
    )
    return next((path for path in candidates if valid_prod_keys(path)),None)


SWITCH_FIRMWARE_ROOTS=(
  '.local/share/eden/nand/system/Contents/registered',
  '.local/share/Eden/nand/system/Contents/registered',
  '.var/app/io.github.ryubing.Ryujinx/config/Ryujinx/bis/system/Contents/registered',
  '.var/app/org.ryujinx.Ryujinx/config/Ryujinx/bis/system/Contents/registered',
  '.config/Ryujinx/bis/system/Contents/registered',
)
FIRMWARE_VERSION=re.compile(r"firmware\D{0,4}(\d{1,2})\.(\d{1,2})\.(\d{1,2})",re.I)


def _local_switch_firmware(home: Path | None) -> Path | None:
    """A Switch firmware already in Eden's or Ryubing's system folder (test console, 22/11/2026:
    Eden played Mario Kart 8 Deluxe, yet the game's firmware group asked for a choice
    because ROMDeck's own records listed none)."""
    if home is None: return None
    from .switch_firmware import firmware_present
    root=Path(home).resolve()
    return next((root/relative for relative in SWITCH_FIRMWARE_ROOTS if firmware_present(root/relative)),None)


def _firmware_version(title) -> tuple | None:
    match=FIRMWARE_VERSION.search(str(title or ""))
    return tuple(int(value) for value in match.groups()) if match else None


def _text(value, limit: int) -> str:
    return str(value).strip()[:limit] if value is not None else ""


def _sha(value) -> str:
    value=_text(value,64).lower()
    return value if re.fullmatch(r"[0-9a-f]{64}",value) else ""


def _stable_token_value(value):
    """Remove request telemetry while preserving every material plan fact."""
    if isinstance(value,dict):
        return {key:_stable_token_value(item) for key,item in value.items()
                if key not in {"provider_diagnostic","_gsh_diagnostic"}}
    if isinstance(value,list):
        return [_stable_token_value(item) for item in value]
    return value


def _token(value: dict) -> str:
    facts={key:value.get(key) for key in (
      "release_id","game_id","system","catalog_revision","artifact_id","mode","selected_source_id",
      "filename","url","expected_sha256","expected_size","authorization_scope",
      "emulator_requirement","core_requirement","game_core_requirement","system_asset_requirements","inspection",
      "system_game_version_requirements")}
    # A debrid link changes from one request to the next (signed CDN links): the preview and the confirmation
    # compare the hoster page it came from instead.
    if value.get("_token_url"): facts["url"]=value["_token_url"]
    return hashlib.sha256(json.dumps(_stable_token_value(facts),sort_keys=True,separators=(",",":"),
                                     ensure_ascii=True).encode()).hexdigest()


def _safe_member(name: str) -> bool:
    normalized=name.replace("\\","/")
    path=PurePosixPath(normalized)
    return bool(normalized and not normalized.startswith("/") and not path.is_absolute()
                and ".." not in path.parts and "\0" not in normalized)


def _candidate(raw: dict, acquisition: dict, index: int) -> dict | None:
    if not isinstance(raw,dict) or not isinstance(acquisition,dict): return None
    artifact_id=_text(raw.get("artifact_id"),240)
    if (not artifact_id or acquisition.get("artifactId")!=artifact_id
            or acquisition.get("artifactIndex")!=index
            or acquisition.get("reference")!="artifacts"):
        return None
    mode=_text(acquisition.get("mode"),32)
    if mode not in {"direct_candidate","resolve_candidate"}: return None
    integrity=raw.get("integrity") if isinstance(raw.get("integrity"),dict) else {}
    raw_size=integrity.get("sizeBytes") or raw.get("size_bytes") or 0
    # GameSourceHub also exposes rounded source-listing sizes.  Its acquisition
    # contract explicitly says those are estimates, not exact expectations.
    # Only bind the confirmation/download to a size the provider marked as
    # verified; the real byte count and SHA-256 are still computed locally.
    exact_size=(int(raw_size) if isinstance(raw_size,int) and raw_size>0
                and (raw.get("size_verified") is True
                     or integrity.get("payloadVerified") is True) else 0)
    return {"artifact_id":artifact_id,"mode":mode,"source":_text(raw.get("source"),160),
      "filename":_text(raw.get("filename"),240),"representation":_text(
        raw.get("representation") or raw.get("package_type"),80),
      "expected_sha256":_sha(integrity.get("sha256") or raw.get("source_checksum")),
      "expected_size":exact_size,
      "requires_resolution":(mode=="resolve_candidate"
        or raw.get("requires_resolution") is True or raw.get("requiresResolution") is True),
      "_inspection_path":_text(acquisition.get("inspectionPath"),1200),
      "_artifact":raw}


INSPECTION_REASON_LABELS={
  "timeout":"délai dépassé chez l’hôte","connection_failed":"connexion à l’hôte impossible",
  "http_unavailable":"hôte indisponible","range_unsupported":"lecture partielle refusée par l’hôte",
  "resource_changed":"fichier modifié chez l’hôte","redirect_limit":"trop de redirections",
  "encoded_response":"réponse encodée inattendue","unexpected_response":"réponse inattendue",
  "inspection_capacity":"service d’inspection occupé",
}


def _inspection_blockers(inspection: dict, system: str, representation: str) -> list[str]:
    kind=_text(inspection.get("kind"),40).lower()
    if kind=="inspection_busy" or (kind=="inspection_unavailable" and inspection.get("retryable") is True
                                     and not inspection.get("requires_resolution")):
        # GSH 0.1.328 says why the inspection could not run.
        label=INSPECTION_REASON_LABELS.get(_text(inspection.get("reason"),40).lower(),"")
        if kind=="inspection_busy": label=label or INSPECTION_REASON_LABELS["inspection_capacity"]
        if label:
            return [f"GameSourceHub n’a pas pu inspecter cette archive pour le moment ({label}) : réessayer plus tard ou choisir une autre version"]
        return ["GameSourceHub n’a pas pu inspecter cette archive pour le moment : réessayer plus tard ou choisir une autre version"]
    if kind=="inspection_unavailable" and _text(inspection.get("reason"),40).lower()=="target_rejected":
        return ["GameSourceHub a refusé la cible de cette archive : choisir une autre version"]
    if kind=="inspection_unavailable":
        return ["L’inspection directe du payload est indisponible avant sa résolution"]
    content_type=_text(inspection.get("content_type"),120).lower()
    extensions={_text(value,24).lower() for value in inspection.get("member_extensions",[])}
    if kind in {"html_response","source_page"} or "text/html" in content_type:
        return ["L’inspection GameSourceHub détecte une page HTML, pas un payload de jeu direct"]
    if kind in {"zip_directory","7z_directory"}:
        # The ZIP *is* the romset for these consoles (it is not extracted, see
        # OPAQUE_ZIP_SYSTEMS): its chip files (.u15, .ic22…) are not ROMDeck formats.
        # test machine, 16/11/2026: Atomiswave sets came without `native_romset_zip`.
        if representation=="native_romset_zip" or (kind=="zip_directory" and system in OPAQUE_ZIP_SYSTEMS):
            return []
        compatible=set(SYSTEMS[system].extensions)-ARCHIVES
        if (kind=="7z_directory" and system in OPAQUE_ZIP_SYSTEMS
                and not extensions.intersection(compatible)):
            # test machine, 16/11/2026: Atomiswave 7z holding one raw chip dump (`u1`, no
            # extension) passed the preview, then failed after the download.
            return ["Cette archive 7z ne contient pas un romset utilisable : cette console attend le ZIP du jeu"]
        if extensions and not extensions.intersection(compatible):
            if extensions.intersection(ARCHIVES):
                return ["L’inspection GameSourceHub détecte une archive imbriquée non prise en charge"]
            shown=", ".join(sorted(extensions)[:8])
            return [f"L’archive inspectée ne contient aucun format compatible ({shown})"]
    if not kind:
        return ["GameSourceHub n’a renvoyé aucun résultat d’inspection contextualisé"]
    return []


def _system_version_state(contract: dict) -> dict:
    """Preserve provider uncertainty without turning it into a minimum version."""
    raw=contract.get("systemGameVersionRequirements")
    if not isinstance(raw,dict): return {}
    status=_text(raw.get("status"),32).lower()
    meaning=_text(raw.get("missingRequirementMeaning"),80)
    if status not in {"unknown","documented"}: status=""
    return {"status":status,"missing_requirement_meaning":meaning,
      "client_content_metadata_inspection_required":(
        raw.get("clientContentMetadataInspectionRequired") is True)}


def _archive_format(path: Path) -> str:
    """Identify supported containers by bytes first; filename is fallback only."""
    try:
        with path.open("rb") as stream: magic=stream.read(8)
    except OSError:
        magic=b""
    if any(magic.startswith(prefix) for prefix in ZIP_MAGICS): return "zip"
    if magic.startswith(RAR5_MAGIC): return "rar5"
    if magic.startswith(RAR4_MAGIC): return "rar4"
    if magic.startswith(SEVENZIP_MAGIC): return "7z"
    return path.suffix.lower().lstrip(".") if path.suffix.lower() in ARCHIVES else ""


# PS1 "ps-bios" lists 105 members on GSH 0.1.302; the UI pages them by 8.
MAX_GROUP_CANDIDATES=160


def _resolution_reason_label(reason: str) -> str:
    """French reason for an unresolved link; English contract errors keep their text as detail."""
    if not reason: return ""
    # test console, 23/11/2026: provider codes shown as they were.
    codes={"no_automatic_result":"l’hébergeur ne donne pas de lien automatique (étape humaine probable)",
           "link_unavailable":"lien indisponible chez l’hébergeur",
           "challenge_detected":"l’hébergeur demande une vérification humaine",
           "index_preparing":"GameSourceHub prépare son catalogue : réessayer dans un instant"}
    if reason in codes: return codes[reason]
    if reason=="Invalid hoster resolution contract":
        return ("le contrat de résolution de cet hébergeur est incohérent "
                "(détail technique : Invalid hoster resolution contract)")
    if reason=="Invalid ROMSFUN resolution contract":
        return ("le résolveur de lien de cette source n’est pas pris en charge (seuls ROMSFUN et les hébergeurs résolus par GameSourceHub sont qualifiés) "
                "(détail technique : Invalid ROMSFUN resolution contract)")
    if re.fullmatch(r"[A-Za-z0-9 ,.:;()/'_-]+",reason) and re.search(r"\b(the|is|not|invalid|must|does|missing)\b",reason,re.I):
        return f"réponse inattendue du fournisseur (détail technique : {reason})"
    return reason


def _dependency_failure_label(code: str, detail: str) -> str:
    """Plain-language reason for a system dependency that cannot be prepared."""
    if code=="system_acquisition_unavailable":
        return ("GameSourceHub ne déclare aucune source téléchargeable pour ce fichier ; "
                "importez votre propre copie depuis la fiche de la console")
    if "absent from the current catalog revision" in detail:
        return "ce fichier n’apparaît pas dans le catalogue système actuel de GameSourceHub"
    if code=="catalog_revision_mismatch":
        return "le catalogue a changé ; relancer la vérification"
    return "préparation impossible pour le moment"


def _expected_filename(value) -> str:
    """Display-only fallback title: the file name GameSourceHub expects, nothing else."""
    if not isinstance(value,str) or not value or len(value)>300 or "\x00" in value: return ""
    path=value.replace("\\","/")
    if path.endswith("/"): return ""
    name=PurePosixPath(path).name
    if not name or name in (".","..") or not re.fullmatch(r"[A-Za-z0-9._ ()+-]{1,120}",name): return ""
    return name


def _intact_installed_requirements(db, system: str) -> set[str]:
    """Requirement IDs ROMDeck placed for this console whose file still matches.

    Used only to label explicit choices; it never selects a member by itself."""
    if db is None or not hasattr(db,"query"): return set()
    try:
        rows=db.query("SELECT requirement_id,target_path,size,sha256,verification_source FROM system_assets WHERE system=?",(system,))
    except Exception:
        return set()
    intact=set()
    for row in rows[:64]:
        try:
            if managed_file_intact(Path(row["target_path"]),row["size"],row["sha256"],
                                   row.get("verification_source") or ""):
                intact.add(str(row["requirement_id"]))
        except (OSError,KeyError,TypeError,ValueError):
            continue
    return intact


def _recorded_emulators(db, system: str) -> dict:
    """requirement_id → emulator ROMDeck imported it into (one row per requirement)."""
    if db is None or not hasattr(db,"query"): return {}
    try: rows=db.query("SELECT requirement_id,emulator FROM system_assets WHERE system=?",(system,))
    except Exception: return {}
    return {str(row["requirement_id"]):str(row.get("emulator") or "") for row in rows[:64]
            if isinstance(row,dict)}


HOST_OBSERVATION_LABELS={
  "slow_or_stalled_transfers":"transferts lents ou qui s’arrêtent sans données",
}


def host_observation_notices(artifact: dict, now: float | None = None) -> list[str]:
    """Client observations GameSourceHub republishes on an artifact's host (0.1.326):
    shown before the download, never a blocker."""
    import time
    from datetime import datetime
    now=time.time() if now is None else now
    result=[]
    raw=artifact.get("hostObservations") if isinstance(artifact,dict) else None
    for item in (raw if isinstance(raw,list) else [])[:4]:
        if not isinstance(item,dict): continue
        host=_text(item.get("host") or artifact.get("host"),253).lower()
        expires=_text(item.get("expiresAt"),40)
        try:
            if expires and datetime.fromisoformat(expires.replace("Z","+00:00")).timestamp()<=now: continue
        except ValueError:
            continue
        label=HOST_OBSERVATION_LABELS.get(_text(item.get("kind"),60),"incident de transfert signalé")
        prefer=(" ; une autre source est préférable si la fiche en propose une"
                if _text(item.get("effect"),60)=="prefer_other_artifacts_when_available" else "")
        notice=f"Hôte {host or 'de cette source'} : {label} (observation récente){prefer}. Un transfert interrompu reprend automatiquement."
        if notice not in result: result.append(notice)
    return result


def _artifact_signals(raw: dict, inspection: dict | None = None) -> dict:
    """GameSourceHub 0.1.316 artifact evidence, bounded."""
    raw=raw if isinstance(raw,dict) else {};inspection=inspection if isinstance(inspection,dict) else {}
    result={"preferred_member":"","media_mismatch":None,"headered":None,"launch_risk":"",
            "conformance_status":"","conformant_cores":[],"core_missing":{}}
    archive=raw.get("archive") if isinstance(raw.get("archive"),dict) else {}
    preferred=archive.get("preferredMember") if isinstance(archive.get("preferredMember"),dict) else None
    raw_preferred=inspection.get("preferred_member")
    preferred=preferred or (raw_preferred if isinstance(raw_preferred,dict) else
                            {"name":raw_preferred} if isinstance(raw_preferred,str) and raw_preferred else None)
    if preferred and preferred.get("contractVersion",1)==1:
        name=_text(preferred.get("name"),240).replace("\\","/")
        if name and "/" not in name and ".." not in name and "\x00" not in name:
            result["preferred_member"]=name
    media=raw.get("mediaConsistency") if isinstance(raw.get("mediaConsistency"),dict) else inspection.get("media_consistency")
    if isinstance(media,dict) and media.get("platformMismatchSuspected") is True:
        result["media_mismatch"]={"medium":_text(media.get("medium"),24),
          "largest_member":_text(media.get("largestMember"),200),
          "largest_bytes":_bounded_size(media.get("largestMemberBytes")),
          "capacity_bytes":_bounded_size(media.get("mediumCapacityBytes"))}
    header=raw.get("cartridgeHeader") if isinstance(raw.get("cartridgeHeader"),dict) else inspection.get("cartridge_header")
    if isinstance(header,dict) and isinstance(header.get("headered"),bool):
        result["headered"]=header["headered"];result["launch_risk"]=_text(header.get("launchRisk"),80)
    conformance=raw.get("romsetConformance")
    if isinstance(conformance,dict) and conformance.get("contractVersion")==1:
        result["conformance_status"]=_text(conformance.get("status"),40)
        result["conformant_cores"]=[_text(value,64) for value in (conformance.get("conformantCores") or [])[:8]
                                    if isinstance(value,str) and re.fullmatch(r"[a-z0-9_]{1,64}",value)]
        for core in (conformance.get("cores") or [])[:8]:
            if isinstance(core,dict) and isinstance(core.get("coreId"),str):
                count=core.get("missingFileCount")
                if isinstance(count,int) and not isinstance(count,bool) and count>0:
                    result["core_missing"][_text(core["coreId"],64)]=min(count,9999)
    return result


def _bounded_size(value) -> int:
    return value if isinstance(value,int) and not isinstance(value,bool) and 0<=value<=16*1024**4 else 0



def _unavailable_required(contract: dict, system: str, installed=frozenset()) -> list[str]:
    """Names of the system files a preflight requires that no source offers and that are not already placed."""
    names=[]
    raws=contract.get("systemAssetRequirements") if isinstance(contract,dict) else None
    for raw in (raws if isinstance(raws,list) else [])[:32]:
        if not isinstance(raw,dict): continue
        identity=_text(raw.get("requirementId"),240)
        required=(raw.get("required") is True or raw.get("requiredBySource") is True
                  or _text(raw.get("expectedPath"),80) in ALWAYS_PREPARED_SETS.get(system,()))
        state=_text((raw.get("acquisitionAvailability") or {}).get("state")
                    if isinstance(raw.get("acquisitionAvailability"),dict) else "",40)
        if required and state=="unavailable" and identity not in installed:
            names.append(_text(raw.get("title"),120) or _expected_filename(raw.get("expectedPath")) or identity)
    return names

def _configured_retroarch_core(db, system: str) -> str:
    if db is None: return ""
    try:
        rows=db.query("SELECT args_json FROM emulator_choices WHERE system=?",(system,))
        args=json.loads(rows[0]["args_json"]) if rows else []
    except Exception:
        return ""
    if "-L" not in args or args.index("-L")+1>=len(args): return ""
    return Path(str(args[args.index("-L")+1])).name.removesuffix("_libretro.so")


ADAPTER_PUBLIC_KEYS=("allowed","blockers","requirement_id","title","system","emulator","content_type",
                     "source_id","version","candidate_id","filename","size","sha256","already_installed")


def _adapter_dependency(adapter_assets, identity: str, content_type: str, keys_coming: bool) -> dict | None:
    """Switch firmware or keys from GameSourceHub through ROMDeck's import adapter (download,
    verification, import into Ryubing, then Eden at the end of the job). A key file the game
    names « to import yourself » is replaced by a key set the provider serves directly."""
    def adapter_plan(requirement_id):
        try: value=adapter_assets["plan"](requirement_id,content_type)
        except Exception: return None
        return value if isinstance(value,dict) else None
    def public(value,replaces=""):
        result={key:value.get(key) for key in ADAPTER_PUBLIC_KEYS}
        result.update({"blockers":list(value.get("blockers") or [])[:8],"required":True,
                       "install_route":"adapter","runtime_verified":False,
                       "preview_token":value.get("preview_token") or ""})
        if replaces: result["replaces_requirement_id"]=replaces
        return result
    current=adapter_plan(identity)
    if current is not None:
        blockers=list(current.get("blockers") or [])
        # The firmware waits for the key set this same job installs first.
        if (content_type=="firmware" and keys_coming and not current.get("allowed")
                and blockers==["Importer d’abord un prod.keys valide"]):
            current={**current,"allowed":True,"blockers":[],"after_keys":True}
        if current.get("allowed") or current.get("already_installed"): return public(current)
    if content_type=="decryption_keys":
        try: substitutes=list(adapter_assets["keys"]())[:8]
        except Exception: substitutes=[]
        first_blocked=None
        for substitute in substitutes:
            if substitute==identity: continue
            candidate=adapter_plan(substitute)
            if candidate is not None and (candidate.get("allowed") or candidate.get("already_installed")):
                return public(candidate,identity)
            if candidate is not None and first_blocked is None: first_blocked=candidate
        # the provider's key set is the way in: its own reason is the useful one
        if first_blocked is not None: return public(first_blocked,identity)
    return public(current) if current is not None else None


def plan(store, release_id: str, system: str, game_id: str, artifact_id: str,
         install_root: str, context: dict | None = None,
         emulator_requirement: dict | None = None, bios_roots=(), home: Path | None = None,
         selected_source_id: str = "", db=None, selected_requirement_ids=(),
         adapter_assets=None) -> dict:
    """Prepare one exact source without requiring server payload certification.

    ``adapter_assets`` (Switch firmware and keys, 22/11/2026: « GameSourceHub fournit tout ce
    qu'il faut pour les consoles »): ``plan(requirement_id, content_type)`` returns the adapter
    import plan (system_asset_adapters.remote_plan) and ``keys()`` the provider's directly
    downloadable key sets, used when the game names a key file to import by hand."""
    system=canonical_system_id(system)
    if not system or not isinstance(game_id,str) or not game_id or len(game_id)>240:
        raise ValueError("Identité de jeu ou console invalide")
    emulator=dict(emulator_requirement) if isinstance(emulator_requirement,dict) else {}
    core=_core_preparation(store,system,emulator,home)
    effective_context={**(context if isinstance(context,dict) else {})}
    selected_source_id=_text(selected_source_id,160)
    if selected_source_id and not selected_source_id.startswith("source:"):
        raise ValueError("Identité de source sélectionnée invalide")
    if selected_source_id: effective_context["source"]=selected_source_id
    # A game preflight can infer the console from canonical_game_id, while the
    # separate system-asset route cannot.  Keep the exact canonical platform
    # in the shared context so dependency preflights receive a complete,
    # replayable emulator context (for example wiiu/cemu/flatpak).
    effective_context.setdefault("platform",system)
    if core.get("core_id"):
        provider_core=provider_core_context_id(core["core_id"])
        effective_context.update({"emulator":provider_core,"adapter_id":provider_core})
    try:
        contract=store.preflight(release_id,{**effective_context,"canonical_game_id":game_id})
    except (ProviderTemporaryError,PreflightContextError,SnapshotMismatchError) as exc:
        code=getattr(exc,"provider_code","catalog_revision_mismatch")
        diagnostic=public_diagnostic(getattr(exc,"diagnostic",{}))
        retryable=(getattr(exc,"retryable",False) is True
                   or isinstance(exc,(ProviderTemporaryError,SnapshotMismatchError)))
        messages={
          "catalog_revision_mismatch":"le snapshot a changé ; actualiser le catalogue",
          "release_game_mismatch":"la release ne correspond pas au jeu sélectionné ; corriger le contexte",
          "release_source_mismatch":"la release ne correspond pas à la source sélectionnée ; corriger la source",
          "execution_context_mismatch":"le contexte d’émulation ne correspond pas à cette release ; corriger l’émulateur",
          "system_emulator_context_unknown":"le contexte d’émulation n’est pas reconnu par le fournisseur ; choisir un profil compatible",
        }
        action=("sélection temporairement indisponible ; réessayer le préflight" if retryable
                else messages.get(code,"contexte refusé ; corriger la sélection"))
        return {"allowed":False,"blockers":[
          f"GameSourceHub [{code}] : {action}"
          +(f" · trace {diagnostic['trace_id']}" if diagnostic.get("trace_id")
            else " · trace indisponible")],
          "release_id":_text(release_id,240),"game_id":game_id,"system":system,
          "catalog_revision":"","provider_authorized":False,
          "installation_authorized":False,"installation_verified":False,
          "authorization_scope":"","consent_required":False,
          "selection_required":False,"artifact_id":_text(artifact_id,240),
          "mode":"","filename":"","expected_sha256":"","expected_size":0,
          "resolution_state":"provider_unavailable","candidates":[],"inspection":{},
          "system_game_version_requirements":{},"emulator_requirement":emulator,
          "core_requirement":core,"system_asset_requirements":[],
          "system_asset_declarations":[],"system_asset_alternative_groups":[],
          "selected_system_requirement_ids":[],"system_preparation":{},
          "provider_code":code,"provider_retryable":retryable,
          "provider_diagnostic":diagnostic,
          "url":"","_download_hosts":[],"preview_token":""}
    game=contract.get("gameAcquisition") if isinstance(contract.get("gameAcquisition"),dict) else {}
    blockers=[]
    if emulator.get("action")=="blocked":
        detail=" ; ".join(str(item)[:300] for item in emulator.get("blockers",[])[:8])
        blockers.append(f"Émulateur compatible non préparé : {detail}")
    if core.get("action")=="blocked":
        detail=" ; ".join(core.get("blockers",[]))
        blockers.append(f"Core RetroArch non préparé : {detail}")
    authorization_scope=_text(game.get("installationAuthorizationScope"),80)
    if (game.get("contractVersion")!=1 or game.get("canonicalGameId")!=game_id
            or game.get("releaseId")!=release_id):
        blockers.append("Contrat gameAcquisition v1 absent ou lié à une autre release")
    if (game.get("providerAuthorized") is not True or game.get("acquisitionAllowed") is not True
            or game.get("downloadAllowed") is not True
            or game.get("installationAuthorizedByThisPlan") is not True
            or authorization_scope!="provider_authority"):
        blockers.append("GameSourceHub n’autorise pas cette acquisition au titre du fournisseur")
    if game.get("downloadConsentRequired") is not True:
        blockers.append("Le contrat n’exige pas le consentement explicite attendu")
    if not same_provider_platform(contract.get("platform"),system) or contract.get("canonical_game_id")!=game_id:
        blockers.append("Le préflight ne correspond pas au jeu et à la console sélectionnés")
    raw_artifacts=contract.get("artifacts") if isinstance(contract.get("artifacts"),list) else []
    acquisition_artifacts=game.get("artifacts") if isinstance(game.get("artifacts"),list) else []
    by_index={item.get("artifactIndex"):item for item in acquisition_artifacts
              if isinstance(item,dict) and isinstance(item.get("artifactIndex"),int)}
    candidates=[]
    for index,raw in enumerate(raw_artifacts[:64]):
        item=_candidate(raw,by_index.get(index),index)
        if item:candidates.append(item)
    public_candidates=[{key:value for key,value in item.items() if not key.startswith("_")}
                       for item in candidates]
    chosen=next((item for item in candidates if item["artifact_id"]==artifact_id),None)
    if not artifact_id and len(candidates)==1: chosen=candidates[0]
    selection_required=chosen is None
    if selection_required:
        blockers.append("Sélectionner exactement une source/artefact avant l’acquisition")
    url="";hosts=[];resolution_state="selection_required";filename="";mode="";inspection={}
    resolution_detail={};deferred_hoster="";hoster_wait=0;debrid_notes=[];token_url=""
    expected_sha="";expected_size=0
    if chosen:
        artifact=chosen["_artifact"];mode=chosen["mode"]
        if mode=="resolve_candidate":
            try: resolved=store.resolve_artifact(artifact)
            except Exception as exc:
                resolved={"download_ready":False,"reason":_text(exc,300)}
            debrid_notes=debrid_notices(resolved)
            resolution_detail={
              "client_resolution_required":resolved.get("client_resolution_required") is True,
              "client_resolution_supported":resolved.get("client_resolution_supported") is True,
              "provider_resolution_failure":resolved.get("provider_resolution_failure",{})
                if isinstance(resolved.get("provider_resolution_failure"),dict) else {}}
            if resolved.get("interactive_required") is True:
                resolution_state="interactive_required"
                blockers.append("Cette source exige une interaction navigateur ou une authentification")
            elif resolved.get("client_resolution_required") is True:
                resolution_state="not_ready"
                blockers.append("Cette source exige un résolveur côté client que ROMDeck ne prend pas encore en charge")
            elif resolved.get("download_ready") is not True:
                resolution_state="not_ready"
                reason=_resolution_reason_label(_text(resolved.get("reason") or resolved.get("code"),300))
                blockers.append(f"La source n’a fourni aucune cible prête{': '+reason if reason else ''}")
            else:
                resolution_state="ready";url=_text(resolved.get("url"),2000)
                if resolved.get("resolved_by")=="debrid":
                    token_url="debrid:"+_text(resolved.get("resolution_intent"),64)
                filename=_text(resolved.get("filename") or chosen["filename"],240)
                # 1fichier, FileKeeper: the page now, its wait and form in the download job.
                deferred_hoster=_text(resolved.get("deferred_hoster"),20)
                hoster_wait=max(0,min(int(resolved.get("hoster_wait") or 0),600))
                hosts=[_text(host,253).lower() for host in (resolved.get("allowed_hosts") or [])[:8]
                       if _text(host,253)]
        else:
            resolution_state="direct";url=_text(artifact.get("url"),2000)
            filename=chosen["filename"]
        parsed=urlsplit(url);host=(parsed.hostname or "").lower()
        declared_host=_text(artifact.get("host"),253).lower()
        if not hosts and declared_host: hosts=[declared_host]
        if (parsed.scheme!="https" or not host or parsed.username or parsed.password
                or host not in hosts):
            blockers.append("La cible HTTPS ne correspond pas au domaine exact déclaré par le fournisseur")
        filename=Path(filename or unquote(parsed.path)).name
        suffix=Path(filename).suffix.lower()
        if not filename or filename in {".",".."} or len(filename)>220:
            blockers.append("Le nom de fichier de la source est invalide")
        elif suffix not in ARCHIVES and suffix not in SYSTEMS[system].extensions:
            blockers.append("Le format source n’est ni une archive inspectable ni un format de cette console")
        elif (suffix in {".7z",".rar"} and _sevenzip() is None
              and not _portable_sevenzip_supported()):
            blockers.append(f"Archive {suffix[1:]} reconnue, mais extracteur local 7z/7zz/7za indisponible")
        expected_sha=chosen["expected_sha256"]
        expected_size=chosen["expected_size"] if 0<chosen["expected_size"]<=BLOCK_MAX else 0
        inspection_path=chosen.get("_inspection_path","")
        if chosen["requires_resolution"]:
            # A relay/container is not a file.  GSH 0.1.299 guarantees that its
            # inspection would read zero bytes and only report this state.  Do
            # not call that endpoint: resolve first, then acquire and inspect
            # the resulting binary locally in acquire()/inspect_payload().
            inspection={"kind":"inspection_unavailable",
              "reason":"container_requires_resolution","requires_resolution":True,
              "metadata_bytes":0,"starts_payload_download":False}
        elif inspection_path and callable(getattr(store,"inspect_artifact",None)):
            try:
                inspection=store.inspect_artifact(inspection_path,release_id,chosen["artifact_id"],
                                                  game_id,_text(contract.get("catalogRevision"),120))
                blockers.extend(_inspection_blockers(inspection,system,chosen["representation"]))
                if (inspection.get("kind")=="rar_archive" and _sevenzip() is None
                        and not _portable_sevenzip_supported()):
                    blockers.append("Archive RAR détectée par signature, mais extracteur local indisponible")
            except Exception as exc:
                blockers.append(f"Inspection contextualisée du payload indisponible : {type(exc).__name__}")
    # GameSourceHub 0.1.316: media size, cartridge
    # header, exact archive member and arcade romset conformance per core.
    signals=_artifact_signals(chosen["_artifact"] if chosen else {},inspection)
    if (chosen and signals["conformance_status"]=="not_inspected" and inspection.get("kind")
            and inspection.get("kind")!="inspection_unavailable"):
        # The conformance result is computed by GameSourceHub during the inspection
        # just made; the preflight read before it still says "not_inspected".
        try:
            refreshed=store.preflight(release_id,{**effective_context,"canonical_game_id":game_id})
            again=next((item for item in (refreshed.get("artifacts") or [])[:64]
                        if isinstance(item,dict) and _text(item.get("artifact_id"),240)==chosen["artifact_id"]),None)
            if again: signals=_artifact_signals(again,inspection)
        except Exception:
            pass
    notices=[];game_core={}
    notices.extend(host_observation_notices(chosen["_artifact"] if chosen else {}))
    notices.extend(debrid_notes)
    if signals["media_mismatch"]:
        media=signals["media_mismatch"]
        blockers.append(f"Image « {media['largest_member'] or 'inconnue'} » plus grande qu’un support "
                        f"{(media['medium'] or 'disque').upper()} de cette console : contenu d’une autre console "
                        "suspecté par GameSourceHub")
    if signals["headered"] is False:
        notices.append("Cartouche sans en-tête : l’émulateur doit la reconnaître par sa base interne "
                       "(les cartouches connues démarrent, une inconnue peut rester sur un écran noir)")
    if signals["conformant_cores"] or signals["core_missing"]:
        known=[core_id for core_id in signals["conformant_cores"]
               if core_id in RETROARCH_CORES and system in RETROARCH_CORES[core_id][1]]
        if not known and signals["conformance_status"] not in ("","not_inspected"):
            detail=", ".join(f"{RETROARCH_CORES.get(core_id,(core_id,))[0]} ({count} fichier(s) manquant(s))"
                             for core_id,count in list(signals["core_missing"].items())[:4])
            blockers.append(f"Romset incomplet pour les cores disponibles : {detail or 'aucun core conforme'}")
        elif known:
            if core.get("core_id") and core["core_id"] not in known:
                core=_core_preparation(store,system,emulator,home,known)
                if core.get("action")=="blocked":
                    blockers.append("Core RetroArch conforme à ce romset non préparé : "+" ; ".join(core.get("blockers",[])))
            elif not core.get("core_id") and _configured_retroarch_core(db,system) not in ("",*known):
                game_core=_core_preparation(store,system,{"adapter":"retroarch","requires_core_selection":True},
                                            home,known)
                if game_core.get("action")=="blocked":
                    blockers.append("Core RetroArch conforme à ce romset non préparé : "+" ; ".join(game_core.get("blockers",[])))
                else:
                    notices.append(f"Romset conforme à {RETROARCH_CORES[game_core['core_id']][0]} : "
                                   "ce core sera utilisé pour ce jeu seulement")
    # The system files a game needs depend on the core that runs it (test console, 24/11/2026: with MAME 2003-Plus as the
    # arcade core, GameSourceHub asked « stvbios.zip » and « namcoc74.zip » for Snow Bros, files no source offers;
    # with FinalBurn Neo, nothing). The dependencies are those of the core that will launch the game, and when the
    # console's core asks for something unavailable another allowlisted core may take this game only.
    dependency_contract=contract
    if game_core.get("core_id"):
        game_context={**effective_context,"emulator":provider_core_context_id(game_core["core_id"]),
                      "adapter_id":provider_core_context_id(game_core["core_id"])}
        try:
            dependency_contract=store.preflight(release_id,{**game_context,"canonical_game_id":game_id})
            effective_context=game_context
        except Exception:
            dependency_contract=contract
    elif not core.get("core_id") and chosen:
        configured=_configured_retroarch_core(db,system)
        local=_intact_installed_requirements(db,system)
        missing=_unavailable_required(contract,system,local) if configured else []
        if missing:
            allowed=[core_id for core_id,(_label,systems) in RETROARCH_CORES.items()
                     if system in systems and core_id!=configured
                     and (not signals["conformant_cores"] or core_id in signals["conformant_cores"])]
            for alternative in allowed[:6]:
                alternative_context={**effective_context,"emulator":provider_core_context_id(alternative),
                                     "adapter_id":provider_core_context_id(alternative)}
                try:
                    candidate=store.preflight(release_id,{**alternative_context,"canonical_game_id":game_id})
                except Exception:
                    continue
                if _unavailable_required(candidate,system,local):
                    continue
                prepared=_core_preparation(store,system,{"adapter":"retroarch","requires_core_selection":True},
                                           home,[alternative])
                if prepared.get("action")=="blocked" or not prepared.get("core_id"):
                    continue
                game_core=prepared;dependency_contract=candidate;effective_context=alternative_context
                label=RETROARCH_CORES.get(configured,(configured,))[0]
                notices.append(f"{label} demande des fichiers système indisponibles ({', '.join(missing[:3])}) : "
                               f"ce jeu utilisera {RETROARCH_CORES[alternative][0]}, pour ce jeu seulement")
                break
    if signals["preferred_member"]:
        inspection={**inspection,"preferred_member":signals["preferred_member"]}
    root=Path(install_root).expanduser() if install_root else None
    if root is None or not root.is_absolute() or not root.is_dir() or not os.access(root,os.W_OK):
        blockers.append("Configurer un dossier d’installation existant et accessible en écriture")
    dependencies=[];dependency_plans=[]
    for raw in (dependency_contract.get("systemAssetRequirements")
                if isinstance(dependency_contract.get("systemAssetRequirements"),list) else [])[:32]:
        if not isinstance(raw,dict):continue
        identity=_text(raw.get("requirementId"),240)
        if not identity.startswith("sys:"):continue
        dependencies.append({"requirement_id":identity,
          "title":_text(raw.get("title"),200) or _expected_filename(raw.get("expectedPath")),
          "content_type":_text(raw.get("contentType"),32),
          "required":(raw.get("required") is True or raw.get("requiredBySource") is True
                      or _text(raw.get("expectedPath"),80) in ALWAYS_PREPARED_SETS.get(system,())),
          "optional":raw.get("optional") is True,
          "optional_reason":_text(raw.get("optionalReason"),60),
          "acquisition_state":_text((raw.get("acquisitionAvailability") or {}).get("state")
                                    if isinstance(raw.get("acquisitionAvailability"),dict) else "",40),
          "note":_text(raw.get("note"),300),
          # GameSourceHub 0.1.358 (SYSTEM-13-08): OpenBIOS (PCSX-Redux, MIT) is free software.
          "open_source":_text(raw.get("upstreamRedistribution"),40)=="open_source",
          "acquisition_allowed":raw.get("acquisitionAllowed") is True,
          "content_verified":raw.get("contentVerified") is True,
          "region_matches_game":(raw.get("regionMatchesGame")
            if isinstance(raw.get("regionMatchesGame"),bool) else None),
          "regions":[_text(value,60) for value in
            (raw.get("regions") if isinstance(raw.get("regions"),list) else [])[:16]
            if _text(value,60)]})
    dependency_by_id={item["requirement_id"]:item for item in dependencies}
    selected_ids=[]
    if isinstance(selected_requirement_ids,(list,tuple)):
        for value in selected_requirement_ids[:16]:
            identity=_text(value,240)
            if identity.startswith("sys:") and identity not in selected_ids:selected_ids.append(identity)
    alternative_groups=[];group_candidate_ids=set()
    # A core with its own built-in system software (PCSX-ReARMed's HLE BIOS) loads none of the group's files:
    # nothing is preselected or required for it, the player may still choose a file explicitly.
    launch_core=(game_core.get("core_id") or core.get("core_id")
                 or (_configured_retroarch_core(db,system) if emulator.get("adapter")=="retroarch" else ""))
    builtin_core=(system,launch_core) in BUILTIN_REPLACEMENT_CORES
    raw_groups=dependency_contract.get("systemAssetAlternativeGroups")
    installed_ids=_intact_installed_requirements(db,system)
    if isinstance(raw_groups,list):
        for index,raw_group in enumerate(raw_groups[:16]):
            if not isinstance(raw_group,dict):
                blockers.append(f"Groupe de dépendances système #{index+1} invalide");continue
            group_id=_text(raw_group.get("groupId") or raw_group.get("id")
                           or raw_group.get("alternativeGroup"),120) or f"group-{index+1}"
            values=(raw_group.get("candidates") or raw_group.get("requirements")
                    or raw_group.get("requirementIds") or [])
            candidates=[]
            # A « world » member (OpenBIOS) matches every region: it comes after a dump of the
            # game's own region, which GameSourceHub says to keep first (0.1.358).
            raw_world=raw_group.get("worldRegionRequirementIds")
            world_ids={value for value in (raw_world if isinstance(raw_world,list) else [])[:32]
                       if isinstance(value,str) and value.startswith("sys:")}
            if isinstance(values,list):
                for value in values[:MAX_GROUP_CANDIDATES]:
                    if isinstance(value,str):identity=value;label="";region_match=None
                    elif isinstance(value,dict):
                        identity=_text(value.get("requirementId") or value.get("id"),240)
                        label=_text(value.get("title") or value.get("label"),200)
                        region_match=(value.get("regionMatchesGame")
                                      if isinstance(value.get("regionMatchesGame"),bool) else None)
                    else:continue
                    if not identity.startswith("sys:") or identity in [item["requirement_id"] for item in candidates]:
                        continue
                    declaration=dependency_by_id.get(identity,{})
                    if isinstance(declaration.get("region_matches_game"),bool):
                        region_match=declaration["region_matches_game"]
                    candidates.append({"requirement_id":identity,
                      "title":label or declaration.get("title","") ,
                      "region_matches_game":region_match,
                      "regions":list(declaration.get("regions",[]))[:16],
                      "world_region":identity in world_ids,
                      "open_source":declaration.get("open_source") is True,
                      "note":_text(declaration.get("note"),300) if declaration.get("open_source") is True else "",
                      "installed_locally":identity in installed_ids})
                    group_candidate_ids.add(identity)
            # GameSourceHub 0.1.347: an Amiga group names the Kickstart of the
            # model read from the release title (« (AGA) » → A1200). A single such match is
            # preselected; the player can still pick another member.
            matching=raw_group.get("matchingModelRequirementIds")
            model_ids=[identity for identity in (matching if isinstance(matching,list) else [])[:8]
                       if isinstance(identity,str) and identity in [item["requirement_id"] for item in candidates]]
            model_match=model_ids[0] if len(model_ids)==1 and _text(raw_group.get("modelMatchBasis"),60) else ""
            for item in candidates: item["model_matches_game"]=item["requirement_id"]==model_match
            # Installed members, then the model match, then the game's own region, then a
            # member valid in every region; order otherwise kept.
            exact=lambda item:item["region_matches_game"] is True and not item["world_region"]
            candidates.sort(key=lambda item:(not item["installed_locally"],not item["model_matches_game"],
                                             not exact(item),item["region_matches_game"] is not True))
            chosen_ids=[identity for identity in selected_ids
                        if identity in [item["requirement_id"] for item in candidates]]
            if len(chosen_ids)>1:
                blockers.append(f"Choisir un seul membre du groupe système {group_id}")
            # Without a choice: the model match (Amiga), else a dump of the game's region the
            # player already has, else the one free member valid everywhere (OpenBIOS). The
            # player can still pick another member; nothing is preselected otherwise.
            installed_exact=[item["requirement_id"] for item in candidates if item["installed_locally"] and exact(item)]
            free_world=[item["requirement_id"] for item in candidates
                        if item["open_source"] and item["world_region"] and item["region_matches_game"] is not False]
            preselected,reason="",""
            if model_match:preselected,reason=model_match,"model"
            elif installed_exact:preselected,reason=installed_exact[0],"installed_region"
            elif len(free_world)==1:preselected,reason=free_world[0],"open_source"
            # Switch firmware has no region: a member ROMDeck already placed, else the firmware
            # already in Eden or Ryubing (nothing to fetch), else the newest one (22/11/2026).
            firmware_group=(system=="switch" and bool(candidates) and all(
                dependency_by_id.get(item["requirement_id"],{}).get("content_type","firmware") in ("firmware","")
                for item in candidates) and "firmware" in group_id.lower())
            # 22/11/2026 (≈17:00 UTC): « prend le plus récent que GameSourceHub propose pour
            # ROMDeck pour les BIOS / firmwares » — the newest member, without asking. A firmware
            # already in the emulator only counts when the group names no version.
            local_firmware_root=None
            if firmware_group and not preselected:
                installed=[item["requirement_id"] for item in candidates if item["installed_locally"]]
                versioned=[(version,item["requirement_id"]) for item in candidates
                           for version in [_firmware_version(item["title"])] if version]
                # the newest firmware the provider's newest key set can decrypt
                cap=None
                if versioned and isinstance(adapter_assets,dict) and callable(adapter_assets.get("keys_version")):
                    try: cap=adapter_assets["keys_version"]()
                    except Exception: cap=None
                covered=[item for item in versioned if cap is None or item[0]<=tuple(cap)]
                # nothing covered: the closest one to the keys, not the farthest
                versioned=covered or ([min(versioned)] if versioned else [])
                if versioned:preselected,reason=max(versioned)[1],("installed" if max(versioned)[1] in installed else "latest")
                elif installed:preselected,reason=installed[0],"installed"
                else:local_firmware_root=_local_switch_firmware(home)
            satisfied_locally=firmware_group and not chosen_ids and not preselected and local_firmware_root is not None
            selected=chosen_ids[0] if len(chosen_ids)==1 else ("" if builtin_core else preselected)
            required=raw_group.get("required") is not False and not builtin_core
            if builtin_core and not chosen_ids:
                notices.append(f"{RETROARCH_CORES.get(launch_core,(launch_core,))[0]} a son BIOS intégré : "
                               f"aucun fichier du groupe « {group_label(group_id)} » n’est nécessaire")
            if required and not selected and not satisfied_locally:
                blockers.append(f"Choix explicite requis pour le groupe système « {group_label(group_id)} »")
            alternative_groups.append({"id":group_id,"required":required,
              "selected_requirement_id":selected,"candidate_total":len(values) if isinstance(values,list) else 0,
              "model":_text(raw_group.get("amigaModel"),16) if model_match else "",
              "preselected_reason":("local_firmware" if satisfied_locally else
                                    reason if selected and selected==preselected and not chosen_ids else ""),
              "satisfied_locally":satisfied_locally,
              "candidates":candidates})
    elif raw_groups is not None:
        blockers.append("Les groupes de dépendances système doivent être une liste")
    unknown_selected=[identity for identity in selected_ids if identity not in group_candidate_ids]
    if unknown_selected:
        blockers.append("Le choix de BIOS/firmware ne correspond à aucun groupe déclaré")
    # A preselected member counts as the choice, so confirmation and resume carry it.
    selected_ids=[*selected_ids,*[group["selected_requirement_id"] for group in alternative_groups
                  if group["selected_requirement_id"] and group["selected_requirement_id"] not in selected_ids]]
    required_dependencies=[item for item in dependencies
                           if item["required"] and item["requirement_id"] not in group_candidate_ids]
    for group in alternative_groups:
        selected=group["selected_requirement_id"]
        if selected:
            declaration=dependency_by_id.get(selected)
            if declaration is None:
                blockers.append(f"Le membre choisi du groupe système {group['id']} est absent des exigences")
            elif declaration not in required_dependencies:
                required_dependencies.append(declaration)
    # Keys before firmware: Ryubing's firmware import needs a valid prod.keys first.
    required_dependencies.sort(key=lambda item:item.get("content_type")!="decryption_keys")
    adapter_keys_ready=False
    recorded=_recorded_emulators(db,system) if system=="switch" and isinstance(adapter_assets,dict) else {}
    target_adapter=_text((adapter_assets or {}).get("adapter"),20) if isinstance(adapter_assets,dict) else ""
    for dependency in required_dependencies:
        identity=dependency["requirement_id"]
        content_type=_text(dependency.get("content_type"),40)
        local_keys=(_local_switch_keys(home) if system=="switch"
                    and content_type=="decryption_keys" else None)
        # A firmware imported into Ryubing is not in Eden: installed counts for the same emulator only.
        installed_here=(identity in installed_ids and (not target_adapter
                        or recorded.get(identity,target_adapter)==target_adapter))
        if (local_keys is None and system=="switch" and content_type in ("firmware","decryption_keys")
                and isinstance(adapter_assets,dict) and not installed_here):
            adapted=_adapter_dependency(adapter_assets,identity,content_type,adapter_keys_ready)
            if adapted is not None:
                if adapted.get("allowed") and content_type=="decryption_keys": adapter_keys_ready=True
                if adapted.get("allowed") or adapted.get("already_installed"):
                    dependency_plans.append(adapted);continue
                if adapted.get("blockers"):
                    title=_text(dependency.get("title"),120)
                    name=f"« {title} » ({identity})" if title else identity
                    detail=" ; ".join(str(item)[:300] for item in adapted["blockers"][:4])
                    blockers.append(f"Dépendance système {name} non préparée : {detail}")
                    continue
        if local_keys is not None:
            dependency_plans.append({"allowed":False,"blockers":[],
              "requirement_id":identity,"system":"switch","emulator":"switch",
              "content_type":"decryption_keys","already_installed":True,
              "local_validation":"structurally_valid_prod_keys",
              "runtime_verified":False,"required":True})
            continue
        if identity in installed_ids:
            # Already placed by ROMDeck and still intact (Switch firmware 22.5.0 imported by
            # the Ryujinx adapter, test machine 17/11/2026): GameSourceHub's direct-download plan
            # would refuse it (« client_adapter_import_required ») and nothing is to be fetched.
            dependency_plans.append({"allowed":False,"blockers":[],
              "requirement_id":identity,"system":system,
              "content_type":_text(dependency.get("content_type"),40),
              "already_installed":True,"local_validation":"romdeck_managed_intact",
              "runtime_verified":False,"required":True})
            continue
        if dependency.get("acquisition_state")=="unavailable":
            # GSH 0.1.307 says so in the game preflight: no network preflight needed.
            title=_text(dependency.get("title"),120)
            name=f"« {title} » ({identity})" if title else identity
            blockers.append(f"Dépendance système {name} indisponible : "
                            f"{_dependency_failure_label('system_acquisition_unavailable','')}")
            continue
        try:
            prepared=system_asset_plan(store,identity,list(bios_roots),effective_context)
        except Exception as exc:
            code=_text(getattr(exc,"provider_code",""),80)
            detail=str(exc).strip()
            if "://" in detail or len(detail)>240: detail=""
            technical=(f"{type(exc).__name__} [{code}]" if code else type(exc).__name__)
            if detail and detail!=code:
                technical+=" · "+(detail[len(code):].lstrip(" ·") if code and detail.startswith(code) else detail)
            issue=getattr(exc,"validation_issue",{})
            if isinstance(issue,dict):
                loc=".".join(_text(item,80) for item in issue.get("loc",[])[:8])
                kind=_text(issue.get("type"),80)
                if loc or kind:
                    technical+=f" · validation {loc or 'champ inconnu'} / {kind or 'type inconnu'}"
            title=_text(dependency_by_id.get(identity,{}).get("title"),120)
            name=f"« {title} » ({identity})" if title else identity
            blockers.append(f"Dépendance système {name} indisponible : {_dependency_failure_label(code,detail)} "
                            f"(détail technique : {technical.rstrip(' ·')})")
            continue
        public=public_system_asset_plan(prepared)
        public["required"]=True
        dependency_plans.append(public)
        if not prepared.get("allowed") and not prepared.get("already_installed"):
            detail=" ; ".join(str(item)[:300] for item in prepared.get("blockers",[])[:8])
            blockers.append(f"Dépendance système {identity} non préparée : {detail}")
    declared_required_group=any(group["required"] and group["candidates"]
                                for group in alternative_groups)
    local_firmware_evidence={}
    provider_requirements_status=_text(contract.get("systemAssetRequirementsStatus"),60)
    # GSH 0.1.303: an explicit, justified "nothing external is required" for this exact
    # emulator context (HLE fallback or documented conditional file). It is not a runtime
    # certification; launch readiness still checks the local setup.
    provider_none_required=(provider_requirements_status=="no_required_external_assets"
        and not required_dependencies and not declared_required_group
        and all(item["optional_reason"] for item in dependencies))
    if (emulator_requirement is not None and system in REQUIRED_EXTERNAL_FIRMWARE
            and provider_none_required):
        local_firmware_evidence={"code":"provider_no_required_external_assets","requirement_id":"",
          "verified":False,"provider_listed":True}
        # The provider's word is trusted for the download (16/11/2026), but
        # the launch check is local: test machine, Satellaview « 3-ji no Wide Shou » downloaded
        # (BS-X « conditional ») and Snes9x then quit without BS-X.bin. Say so beforehand.
        core_used=core.get("core_id") or (_selected_retroarch_core(emulator_choice(db,system))
                                          if db is not None and emulator.get("adapter")=="retroarch" else "")
        members=[item.get("name") for item in (inspection.get("members") or []) if isinstance(item,dict)] \
            if isinstance(inspection,dict) else []
        content=Path(str((members[0] if len(members)==1 else "") or filename or ""))
        launch_adapter=(bundled_firmware_adapter(system,emulator,core_used)
                        or (f"libretro:{core_used}" if core_used else _text(emulator.get("adapter"),96)))
        try:
            launch_firmware=bios_readiness(list(bios_roots),system,content if content.name else None,launch_adapter,db)
        except Exception:
            launch_firmware={}
        if launch_firmware.get("blocking"):
            notices.append("GameSourceHub n’exige aucun BIOS pour cet émulateur, mais le lancement par ROMDeck "
                           "en demande un qui manque : le jeu pourra être téléchargé, pas lancé, tant que ce fichier "
                           "n’est pas importé")
    elif (emulator_requirement is not None and system in REQUIRED_EXTERNAL_FIRMWARE
            and not required_dependencies and not declared_required_group):
        core_used=core.get("core_id") or (_selected_retroarch_core(emulator_choice(db,system))
                                          if db is not None and emulator.get("adapter")=="retroarch" else "")
        local_firmware=bios_readiness(list(bios_roots),system,None,
                                      bundled_firmware_adapter(system,emulator,core_used)
                                      or _text(emulator.get("adapter"),96),db)
        verified=(local_firmware.get("status") in ("ready","not_required")
                  and local_firmware.get("verified") is True
                  and local_firmware.get("blocking") is not True)
        # A firmware ROMDeck itself placed from a GameSourceHub manifest, whose
        # SHA-256 still matches, counts when the provider lists that exact
        # requirement for this emulator context (even as optional). A file that
        # is merely present, or an asset the provider no longer lists, does not.
        provider_listed={item["requirement_id"] for item in dependencies}
        managed_match=(not verified
                       and local_firmware.get("code")=="bios_user_import_hash_matched_unverified"
                       and local_firmware.get("blocking") is not True
                       and local_firmware.get("requirement_id") in provider_listed)
        if verified or managed_match:
            local_firmware_evidence={"code":_text(local_firmware.get("code"),80),
              "requirement_id":_text(local_firmware.get("requirement_id"),240),
              "verified":verified,"provider_listed":local_firmware.get("requirement_id") in provider_listed}
        else:
            blockers.append("GameSourceHub ne déclare aucun BIOS/firmware requis exploitable pour cette console")
    preparation=contract.get("systemAssetPreparation") if isinstance(
      contract.get("systemAssetPreparation"),dict) else {}
    result={"allowed":not blockers,"blockers":blockers,"release_id":_text(release_id,240),
      "game_id":game_id,"system":system,"catalog_revision":_text(contract.get("catalogRevision"),120),
      "selected_source_id":selected_source_id,
      "provider_authorized":game.get("providerAuthorized") is True,
      "installation_authorized":game.get("installationAuthorizedByThisPlan") is True,
      "installation_verified":game.get("installationVerifiedByThisPlan") is True,
      "authorization_scope":authorization_scope,"consent_required":game.get("downloadConsentRequired") is True,
      "selection_required":selection_required,"artifact_id":chosen["artifact_id"] if chosen else "",
      "mode":mode,"filename":filename,"expected_sha256":expected_sha,"expected_size":expected_size,
      "resolution_state":resolution_state,"resolution_detail":resolution_detail,
      "candidates":public_candidates,
      "inspection":inspection,
      "provider_diagnostic":(inspection.get("provider_diagnostic")
        if isinstance(inspection.get("provider_diagnostic"),dict)
        else public_diagnostic(contract.get("_gsh_diagnostic"))),
      "system_game_version_requirements":_system_version_state(contract),
      "emulator_requirement":emulator,
      "core_requirement":core,
      "game_core_requirement":game_core,
      "notices":notices,
      "system_asset_requirements":dependency_plans,
      # Private: the install step must replay the exact dependency preflight
      # context of this preview (platform included). test machine, 16/11/2026:
      # "System asset preflight requires its console context" on Odyssey².
      "_dependency_context":dict(effective_context),
      "system_asset_declarations":dependencies,
      "system_asset_alternative_groups":alternative_groups,
      "local_firmware":local_firmware_evidence,
      "provider_requirements_status":provider_requirements_status,
      "selected_system_requirement_ids":selected_ids,
      "system_preparation":{"provider_authorized":preparation.get("providerAuthorized") is True,
        "client_payload_verification_required":preparation.get("clientPayloadVerificationRequired") is True,
        "client_runtime_validation_required":preparation.get("clientRuntimeValidationRequired") is True,
        "preserve_uncertified_dependencies":preparation.get("preserveUncertifiedDependencies") is True},
      "url":url,"_download_hosts":hosts,"_deferred_hoster":deferred_hoster,"_token_url":token_url}
    if deferred_hoster:
        result["notices"]=list(result.get("notices") or [])+[
          f"L’hébergeur impose une attente d’environ {hoster_wait} s au début du téléchargement" if hoster_wait
          else "Le lien est demandé à l’hébergeur au début du téléchargement"]
    result["preview_token"]=_token(result) if result["allowed"] else ""
    return result


def debrid_notices(resolved) -> list[str]:
    """What the preview says about the debrid service (never its key): link obtained, or the usual path taken."""
    if not isinstance(resolved,dict): return []
    if resolved.get("resolved_by")=="debrid":
        return ["Lien direct obtenu par votre service de débridage"]
    if resolved.get("debrid_fallback"):
        reason=_text(resolved.get("debrid_fallback"),160)
        return [f"Le service de débridage n’a pas servi ce lien ({reason}) : la voie habituelle est utilisée"]
    return []


def public_plan(value: dict) -> dict:
    result={key:item for key,item in value.items() if key!="url" and not key.startswith("_")}
    result["emulator_requirement"]={key:item for key,item in value.get("emulator_requirement",{}).items()
                                    if not key.startswith("_")}
    result["core_requirement"]={key:item for key,item in value.get("core_requirement",{}).items()
                                if not key.startswith("_")}
    result["game_core_requirement"]={key:item for key,item in (value.get("game_core_requirement") or {}).items()
                                     if not key.startswith("_")}
    return result


def confirm(store, release_id: str, system: str, game_id: str, artifact_id: str,
            preview_token: str, install_root: str, context: dict | None = None,
            emulator_requirement: dict | None = None, bios_roots=(), home: Path | None = None,
            selected_source_id: str = "", db=None, selected_requirement_ids=(),
            adapter_assets=None) -> dict:
    if not isinstance(preview_token,str) or len(preview_token)!=64:
        raise ValueError("Confirmation d’acquisition invalide")
    current=plan(store,release_id,system,game_id,artifact_id,install_root,context,
                 emulator_requirement,bios_roots,home,selected_source_id,db,selected_requirement_ids,
                 adapter_assets)
    if not current["allowed"]: raise PermissionError(" ; ".join(current["blockers"]))
    if _token(current)!=preview_token:
        raise ValueError("L’aperçu d’acquisition a changé ; le revérifier")
    return current


def _archive_records(path: Path, sevenzip: str | None,
                     archive_format: str) -> list[tuple[str,str,int]]:
    """List bounded regular archive members after traversal checks."""
    archive_format=archive_format or _archive_format(path)
    if archive_format=="zip":
        try:
            with zipfile.ZipFile(path) as archive:
                infos=archive.infolist()
                if len(infos)>MAX_ARCHIVE_MEMBERS: raise ValueError("Archive trop volumineuse en nombre de membres")
                total=0;records=[]
                for info in infos:
                    if info.is_dir(): continue
                    if not _safe_member(info.filename) or (info.external_attr>>16)&0o170000==0o120000:
                        raise ValueError("Archive contenant un chemin ou lien non sûr")
                    total+=info.file_size
                    if total>BLOCK_MAX: raise ValueError("Archive décompressée trop volumineuse")
                    records.append((info.filename,Path(info.filename).name,info.file_size))
        except zipfile.BadZipFile as exc: raise ValueError("Archive ZIP invalide") from exc
    else:
        seven=sevenzip or _sevenzip()
        if not seven: raise ValueError("Extracteur 7z local indisponible")
        listed=subprocess.run([seven,"l","-slt","--",str(path)],stdout=subprocess.PIPE,
          stderr=subprocess.PIPE,text=True,timeout=120,check=False)
        if listed.returncode: raise ValueError("Archive 7z illisible")
        records=[];total=0;members=0
        for block in listed.stdout.split("\n\n"):
            fields={line.split(" = ",1)[0]:line.split(" = ",1)[1]
                    for line in block.splitlines() if " = " in line}
            name=fields.get("Path","");folder=fields.get("Folder","")
            if not name or folder=="+" or name==str(path): continue
            members+=1
            if members>MAX_ARCHIVE_MEMBERS or not _safe_member(name):
                raise ValueError("Archive 7z contenant trop de membres ou un chemin non sûr")
            try:size=int(fields.get("Size","0"))
            except ValueError: raise ValueError("Taille de membre 7z invalide")
            total+=size
            if total>BLOCK_MAX: raise ValueError("Archive 7z décompressée trop volumineuse")
            records.append((name,Path(name).name,size))
    return records


def _archive_choice(path: Path, system: str, sevenzip: str | None = None,
                    archive_format: str | None = None, preferred_member: str = "") -> tuple[str,str,int]:
    extensions=set(SYSTEMS[system].extensions)-ARCHIVES
    archive_format=archive_format or _archive_format(path)
    candidates=[record for record in _archive_records(path,sevenzip,archive_format)
                if Path(record[0]).suffix.lower() in extensions]
    if len(candidates)>1 and preferred_member:
        # GameSourceHub archive.preferredMember (0.1.316) names the exact dump.
        exact=[record for record in candidates if Path(record[0]).name==preferred_member]
        if len(exact)==1: return exact[0]
    if len(candidates)>1:
        candidates=_goodtools_choice(candidates)
    if len(candidates)!=1:
        raise ValueError(f"L’archive contient {len(candidates)} fichier(s) compatible(s) ; choix unique impossible")
    return candidates[0]


def _floppy_bundle(path: Path, system: str, sevenzip: str | None,
                   archive_format: str) -> list[tuple[str,str,int]] | None:
    """Every disk of a complete floppy set, when the archive holds only that set."""
    from .discs import FLOPPY_SET_SYSTEMS, floppy_set
    if system not in FLOPPY_SET_SYSTEMS: return None
    extensions=set(SYSTEMS[system].extensions)-ARCHIVES
    records=[record for record in _archive_records(path,sevenzip,archive_format)
             if Path(record[0]).suffix.lower() in extensions]
    if len({record[1].lower() for record in records})!=len(records): return None
    ordered=floppy_set([record[1] for record in records])
    if not ordered: return None
    by_name={record[1]:record for record in records}
    return [by_name[name] for name in ordered]


# GoodTools sets bundle the verified dump with bad dumps, hacks and samples
# ("Cool Cool Jam (J) [!].ngc", "[b1]", "SAMPLE (U)"): test machine, 16/11/2026, every
# Neo Geo Pocket acquisition was refused. Only an unambiguous choice is made.
_GOODTOOLS_REJECTED=re.compile(r"\[(?:b|h|t|o|f|p|T[+-])\d*[^\]]*\]|\bSAMPLE\b|\((?:Demo|Beta|Proto|Sample)[^)]*\)",re.I)


def _goodtools_choice(candidates):
    verified=[record for record in candidates if "[!]" in Path(record[0]).name]
    if len(verified)>1:
        # "Baseball Stars Color (JUE) [!]" vs "[a1][!]": the original beats an alternate.
        original=[record for record in verified if not re.search(r"\[a\d*\]",Path(record[0]).name)]
        if len(original)==1: return original
    if len(verified)==1: return verified
    if verified: return candidates
    kept=[record for record in candidates if not _GOODTOOLS_REJECTED.search(Path(record[0]).name)]
    return kept if len(kept)==1 else candidates


def _read_archive_member(path: Path, member: str, size: int, sevenzip: str | None,
                         archive_format: str, maximum: int = 65536) -> bytes:
    if size<1 or size>maximum: raise ValueError("Descripteur de disque trop volumineux")
    if archive_format=="zip":
        with zipfile.ZipFile(path) as archive:
            data=archive.read(member,maximum+1)
    else:
        seven=sevenzip or _sevenzip()
        if not seven: raise ValueError("Extracteur 7z local indisponible")
        result=subprocess.run([seven,"x","-so","--",str(path),member],stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,timeout=30,check=False)
        if result.returncode: raise ValueError("Descripteur CUE illisible")
        data=result.stdout
    if len(data)!=size or len(data)>maximum: raise ValueError("Taille du descripteur CUE incohérente")
    return data


def _cue_bundle(path: Path, sevenzip: str | None,
                    archive_format: str) -> list[tuple[str,str,int]] | None:
    records=_archive_records(path,sevenzip,archive_format)
    cues=[record for record in records if Path(record[0]).suffix.lower()==".cue"]
    if not cues:return None
    if len(cues)!=1:raise ValueError("Archive contenant plusieurs descripteurs CUE")
    cue=cues[0]
    try:text=_read_archive_member(path,cue[0],cue[2],sevenzip,archive_format).decode("ascii")
    except UnicodeDecodeError as exc:raise ValueError("Descripteur CUE non ASCII") from exc
    references=re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$',text,re.I|re.M)
    tracks=re.findall(r'^\s*TRACK\s+\d+\s+\S+\s*$',text,re.I|re.M)
    if not references or not tracks or len(references)>MAX_CUE_FILES:
        raise ValueError("Descripteur CUE sans piste binaire bornée")
    cue_parent=PurePosixPath(cue[0]).parent
    by_lower={PurePosixPath(record[0]).as_posix().lower():record for record in records}
    selected=[cue]
    for reference in references:
        relative=PurePosixPath(reference.replace("\\","/"))
        if (relative.is_absolute() or ".." in relative.parts or len(relative.parts)!=1
                or relative.suffix.lower()!=".bin"):
            raise ValueError("Référence BIN du CUE non sûre")
        wanted=(cue_parent/relative).as_posix().lower()
        record=by_lower.get(wanted)
        if record is None:raise ValueError("Fichier BIN référencé par le CUE absent")
        # Staged under the exact name the CUE references: the archive may differ
        # in case (« Disc A.bin » for "DISC A.BIN") and Linux paths are case-sensitive.
        record=(record[0],relative.name,record[2])
        if record not in selected:selected.append(record)
    return selected


def _extract_archive_member(path: Path, record: tuple[str,str,int], output: Path,
                            sevenzip: str | None, archive_format: str,
                            cancel=None) -> None:
    member,_name,size=record
    output.unlink(missing_ok=True)
    if archive_format=="zip":
        with zipfile.ZipFile(path) as archive,archive.open(member) as reader,output.open("xb") as writer:
            copied=0
            while chunk:=reader.read(1024*1024):
                if cancel is not None and cancel.is_set():raise InterruptedError("Extraction annulée")
                copied+=len(chunk)
                if copied>size or copied>BLOCK_MAX:raise ValueError("Taille extraite incohérente")
                writer.write(chunk)
    else:
        seven=sevenzip or _sevenzip()
        process=subprocess.Popen([seven,"x","-so","--",str(path),member],stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)
        owned_processes.track(process)
        copied=0
        try:
            with output.open("xb") as writer:
                while chunk:=process.stdout.read(1024*1024):
                    if cancel is not None and cancel.is_set():
                        process.terminate();raise InterruptedError("Extraction annulée")
                    copied+=len(chunk)
                    if copied>size or copied>BLOCK_MAX:
                        process.terminate();raise ValueError("Taille extraite incohérente")
                    writer.write(chunk)
            if process.wait(timeout=30)!=0:raise ValueError("Extraction 7z refusée")
        finally:
            owned_processes.untrack(process)
            if process.poll() is None:process.kill()
    if output.stat().st_size!=size:
        output.unlink(missing_ok=True);raise ValueError("Taille du membre extrait incohérente")


def _single_dump_zip(path: Path, system: str) -> bool:
    """A NAOMI/Atomiswave ZIP holding one converted dump (« capcom_vs_snk.zip » → « cvs.dat », RomsPedia) is not a MAME
    ROM set: Flycast answers « Unknown game » for the ZIP and plays the dump (test machine, 23/11/2026). It is extracted."""
    if system not in {"naomi","atomiswave"}: return False
    try:
        with zipfile.ZipFile(path) as archive:
            infos=[info for info in archive.infolist() if not info.is_dir()]
    except (OSError,zipfile.BadZipFile):
        return False
    return (len(infos)==1 and Path(infos[0].filename).suffix.lower() in {".dat",".bin",".lst"}
            and Path(infos[0].filename).suffix.lower() in SYSTEMS[system].extensions)


def _inspect_opaque_zip(path: Path) -> None:
    """Validate a native zipped ROM set without unpacking its members.

    Arcade cores identify a set from its ZIP filename and consume the complete
    multi-file container.  Treating that container like a generic download
    archive both loses the set identity and incorrectly rejects every normal
    multi-member set.
    """
    try:
        with zipfile.ZipFile(path) as archive:
            infos=archive.infolist()
            if not infos or len(infos)>MAX_ARCHIVE_MEMBERS:
                raise ValueError("ROM-set ZIP vide ou trop volumineux en nombre de membres")
            total=0
            for info in infos:
                if info.is_dir(): continue
                if not _safe_member(info.filename) or (info.external_attr>>16)&0o170000==0o120000:
                    raise ValueError("ROM-set ZIP contenant un chemin ou lien non sûr")
                total+=info.file_size
                if total>BLOCK_MAX:
                    raise ValueError("ROM-set ZIP décompressé trop volumineux")
    except zipfile.BadZipFile as exc:
        raise ValueError("ROM-set ZIP invalide") from exc


MAX_FOLDER_GAME_FILES = 4096

# Optional provider sets ROMDeck prepares anyway, because the medium is only known after the
# download: Oric disk images need the Microdisc controller set (8 KiB). GameSourceHub 0.1.358
# named its folder « microdisc », 0.1.359 MAME's « oric_microdisc ».
ALWAYS_PREPARED_SETS = {"oric": ("microdisc", "oric_microdisc")}


def _folder_game(path: Path, system: str, sevenzip: str | None,
                 archive_format: str) -> tuple[str,list[tuple[str,str,int]]] | None:
    """An Xbox 360 game extracted as a folder (Live Arcade: `000D0000/<id>/default.xex`
    with RAWFiles/…): its folder inside the archive and every file under it.

    test machine, 20/11/2026: only default.xex (4.9 MB) was kept out of Banjo-Kazooie's 38 files,
    so Xenia had a game without its data."""
    from .scanner import FOLDER_GAME_ENTRIES
    entry=FOLDER_GAME_ENTRIES.get(system)
    if not entry: return None
    records=_archive_records(path,sevenzip,archive_format)
    entries=[record for record in records if PurePosixPath(record[0].replace("\\","/")).name.lower()==entry]
    if len(entries)!=1: return None
    base=PurePosixPath(entries[0][0].replace("\\","/")).parent
    kept=[]
    for member,_name,size in records:
        relative=PurePosixPath(member.replace("\\","/"))
        if base!=PurePosixPath(".") and base not in relative.parents: continue
        inner=relative.relative_to(base) if base!=PurePosixPath(".") else relative
        if not _safe_member(str(inner)): raise ValueError("Chemin non sûr dans le dossier du jeu")
        kept.append((member,str(inner),size))
    if len(kept)>MAX_FOLDER_GAME_FILES: raise ValueError("Trop de fichiers dans le dossier du jeu")
    return str(base),kept


def inspect_payload(path: Path, system: str, stage: Path, cancel=None, progress=None,
                    sevenzip: str | None = None, preferred_member: str = "") -> dict:
    """Return one inspected ROM, preserving native ZIP ROM-sets when required."""
    archive_format=_archive_format(path)
    if archive_format=="zip" and system in OPAQUE_ZIP_SYSTEMS and not _single_dump_zip(path,system):
        _inspect_opaque_zip(path)
        if progress:progress(5,"archive-inspect",100,"ROM-set ZIP natif inspecté")
        return {"path":str(path),"archive":False,"member":"","container":True}
    if archive_format not in {"zip","7z","rar4","rar5"}:
        if path.suffix.lower() not in SYSTEMS[system].extensions:
            raise ValueError("Format téléchargé incompatible avec la console")
        return {"path":str(path),"archive":False,"member":""}
    folder_game=_folder_game(path,system,sevenzip,archive_format)
    if folder_game:
        from .installer import within
        _base,records=folder_game
        stage.mkdir(parents=True,exist_ok=True)
        if stage.is_symlink() or not stage.is_dir():raise ValueError("Dossier d’extraction non sûr")
        name=re.sub(r"[\x00-\x1f/\\]","",path.stem).strip()[:120] or "Xbox 360"
        folder=stage/name
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise FileExistsError("Destination d’extraction déjà présente et non régulière")
        if folder.exists(): shutil.rmtree(folder)
        for index,(member,inner,size) in enumerate(records):
            output=folder/inner
            output.parent.mkdir(parents=True,exist_ok=True)
            if not within(output.parent.resolve(),folder.resolve()):raise ValueError("Dossier d’extraction non sûr")
            _extract_archive_member(path,(member,output.name,size),output,sevenzip,archive_format,cancel)
            if progress:progress(5,"archive-inspect",(index+1)*100/len(records),f"Dossier du jeu : {index+1}/{len(records)} fichiers")
        from .scanner import FOLDER_GAME_ENTRIES
        return {"path":str(folder/FOLDER_GAME_ENTRIES[system]),"archive":True,"member":"",
                "folder":str(folder),"folder_files":len(records)}
    # A CUE descriptor needs its BIN tracks (test machine, 16/11/2026: PC-FX imported
    # only « Disc A.cue » and the BIOS saw an audio CD). Every console whose
    # format admits .cue gets the same bounded CUE/BIN bundle as PS2.
    bundle=(_cue_bundle(path,sevenzip,archive_format) if ".cue" in SYSTEMS[system].extensions else None)
    if bundle:
        stage.mkdir(parents=True,exist_ok=True)
        if stage.is_symlink() or not stage.is_dir():raise ValueError("Dossier d’extraction non sûr")
        outputs=[]
        for index,record in enumerate(bundle):
            if progress:progress(5,"archive-inspect",index*100/len(bundle),
                                 f"Extraction du disque : {index+1}/{len(bundle)} fichiers")
            output=stage/record[1]
            if output.is_symlink() or (output.exists() and not output.is_file()):
                raise FileExistsError("Destination d’extraction déjà présente et non régulière")
            _extract_archive_member(path,record,output,sevenzip,archive_format,cancel)
            outputs.append(str(output))
        if progress:progress(5,"archive-inspect",100,
                             f"Bundle CUE/BIN inspecté : {len(outputs)} fichiers")
        # PCSX2 2.8.x can reject otherwise valid single-track CUE descriptors
        # while accepting their referenced raw image.  Keep the descriptor as
        # a sidecar, but launch the sole BIN. Multi-BIN discs still need their
        # CUE to preserve the track layout.
        primary_index=1 if system=="ps2" and len(bundle)==2 else 0
        return {"path":outputs[primary_index],"archive":True,
                "member":bundle[primary_index][0],
                "bundle":True,"bundle_files":outputs}
    floppies=_floppy_bundle(path,system,sevenzip,archive_format)
    if floppies:
        stage.mkdir(parents=True,exist_ok=True)
        if stage.is_symlink() or not stage.is_dir():raise ValueError("Dossier d’extraction non sûr")
        outputs=[]
        for record in floppies:
            output=stage/record[1]
            if output.is_symlink() or (output.exists() and not output.is_file()):
                raise FileExistsError("Destination d’extraction déjà présente et non régulière")
            _extract_archive_member(path,record,output,sevenzip,archive_format,cancel)
            outputs.append(output)
        from .discs import floppy_playlist_name
        playlist=stage/floppy_playlist_name([record[1] for record in floppies])
        if playlist.is_symlink() or (playlist.exists() and not playlist.is_file()):
            raise FileExistsError("Liste de disquettes déjà présente et non régulière")
        playlist.write_text("".join(record[1]+"\n" for record in floppies),encoding="utf-8")
        if progress:progress(5,"archive-inspect",100,f"Jeu sur {len(outputs)} disquettes inspecté")
        return {"path":str(playlist),"archive":True,"member":"","bundle":True,
                "bundle_files":[str(playlist),*(str(output) for output in outputs)]}
    member,name,size=_archive_choice(path,system,sevenzip,archive_format,preferred_member)
    stage.mkdir(parents=True,exist_ok=True)
    if stage.is_symlink() or not stage.is_dir():
        raise ValueError("Dossier d’extraction non sûr")
    output=stage/name
    if output.is_symlink() or (output.exists() and not output.is_file()):
        raise FileExistsError("Destination d’extraction déjà présente et non régulière")
    # This directory is disposable staging scoped to the exact release and
    # artifact. A previous interrupted attempt may have left a complete or
    # partial regular member; replace only that staging file and re-extract
    # from the freshly verified container.
    if progress:progress(5,"archive-inspect",100,f"Membre compatible sélectionné : {name}")
    _extract_archive_member(path,(member,name,size),output,sevenzip,archive_format,cancel)
    return {"path":str(output),"archive":True,"member":member}


def extract_all(path: Path, suffixes, stage: Path, tools_root: Path, cancel=None, progress=None,
                limit: int = 16) -> list[Path]:
    """Every member of an archive with one of these suffixes (a pack of DLC: one NSP each), or the file itself.

    The single-game inspection refuses an archive with several compatible files (« choix unique impossible »); a
    pack of add-ons is the opposite case, where each file is installed."""
    suffixes={str(value).lower() for value in suffixes}
    archive_format=_archive_format(path)
    if not archive_format:
        return [path] if path.suffix.lower() in suffixes else []
    sevenzip=(_ensure_sevenzip(tools_root,cancel,progress,archive_format)
              if archive_format in {"7z","rar4","rar5"} else None)
    records=[record for record in _archive_records(path,sevenzip,archive_format)
             if Path(record[0]).suffix.lower() in suffixes]
    if len(records)>limit:
        raise ValueError(f"L’archive contient {len(records)} fichiers : trop pour un seul complément")
    stage.mkdir(parents=True,exist_ok=True)
    if stage.is_symlink() or not stage.is_dir():raise ValueError("Dossier d’extraction non sûr")
    outputs=[]
    for record in records:
        output=stage/record[1]
        if output.is_symlink() or (output.exists() and not output.is_file()):
            raise FileExistsError("Destination d’extraction déjà présente et non régulière")
        if progress:progress(5,"archive-inspect",100,f"Extraction de {record[1]}")
        _extract_archive_member(path,record,output,sevenzip,archive_format,cancel)
        outputs.append(output)
    return outputs


def acquire(current: dict, storage: Path, system: str, cancel=None, progress=None,
            tools_root: Path | None = None, inspect: bool = True) -> dict:
    storage.mkdir(parents=True,exist_ok=True)
    source=storage/current["filename"]
    if source.exists():
        if source.is_symlink() or not source.is_file():
            raise ValueError("Payload local de reprise non régulier")
        size=source.stat().st_size
        if size<=0 or size>BLOCK_MAX:
            raise ValueError("Taille du payload local de reprise invalide")
        digest=hashlib.sha256()
        with source.open("rb") as stream:
            while chunk:=stream.read(1024*1024):
                if cancel is not None and cancel.is_set():
                    raise InterruptedError("Vérification locale annulée")
                digest.update(chunk)
        local_sha=digest.hexdigest()
        if current["expected_sha256"] and local_sha!=current["expected_sha256"]:
            raise ValueError("SHA-256 du payload local différent de l’attente fournisseur")
        result={"path":str(source),"sha256":local_sha,"bytes":size,
                "status":"already-present"}
        if progress:progress(100,"verify",100,"Payload local rehaché pour la reprise")
    else:
        url,hosts=current["url"],current["_download_hosts"]
        if current.get("_deferred_hoster"):
            from . import hosters
            def waiting(seconds,hoster):
                if progress:progress(0,"resolve",0,f"Attente imposée par {hoster} : {seconds} s")
            try:
                found=hosters.finish_deferred(current["_deferred_hoster"],url,cancel=cancel,waiting=waiting)
            except hosters.HosterError as exc:
                raise ValueError(str(exc)) from None
            url,hosts=found["url"],[found["host"]]
        result=download_file(url,source,hosts,current["expected_sha256"],cancel,progress)
    expected_size=current.get("expected_size") or 0
    if expected_size and result["bytes"]!=expected_size:
        if result.get("status")=="downloaded":source.unlink(missing_ok=True)
        raise ValueError("La taille téléchargée diffère de l’attente fournisseur")
    if not inspect:
        return {"download":result,"inspection":{"path":str(source)},"local_sha256":result["sha256"],
                "upstream_verified":bool(current.get("expected_sha256"))}
    sevenzip=None
    archive_format=_archive_format(source)
    if archive_format in {"7z","rar4","rar5"}:
        sevenzip=_ensure_sevenzip(tools_root or storage/"tools",cancel,progress,archive_format)
    inspected=inspect_payload(source,system,storage/"extracted",cancel,progress,sevenzip,
                              _text((current.get("inspection") or {}).get("preferred_member"),240))
    return {"download":result,"inspection":inspected,"local_sha256":result["sha256"],
            "upstream_verified":bool(current.get("expected_sha256"))}
