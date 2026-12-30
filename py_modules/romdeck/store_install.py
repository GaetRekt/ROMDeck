"""Bounded GameSourceHub game-install preview and confirmation contract.

Legal/catalog metadata is displayed when available but is not a runtime
compatibility gate.  Installation still requires a fresh, technically safe
payload contract: exact platform, direct HTTPS artifact, size and SHA-256.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.error import HTTPError
from .path_policy import unsafe_content_root
from .storage import external_path_available
from urllib.parse import unquote, urlsplit

from .download import allowed_host
from .systems import SYSTEMS, canonical_system_id
from .bios import REQUIRED_EXTERNAL_FIRMWARE, bundled_firmware_adapter
from .system_assets import plan as system_asset_plan, public_plan as public_system_asset_plan, group_label
from .emulators import (AUTO_ARGS, _selected_retroarch_core, emulator_choice,
                        installed_emulators, retroarch_cores, provider_core_context_id)
from .emulator_install import plan as emulator_install_plan, damaged_portable
from .decklink import _flatpak_version
from .gsh_store import (PreflightContextError, ProviderHTTPError, ProviderPermissionError, same_provider_platform,
                        ProviderTemporaryError, public_diagnostic)


VERSION_REQUIREMENT_KINDS = frozenset({"launcher", "mod", "patch", "online"})
VERSION_REQUIREMENT_POLICIES = frozenset({"block", "warn"})


def _text(value, limit: int) -> str:
    return str(value).strip()[:limit] if value is not None else ""


def _sha256(value) -> str:
    digest=_text(value,64).lower()
    return digest if re.fullmatch(r"[0-9a-f]{64}",digest) else ""


def _positive_size(value) -> int:
    return value if isinstance(value,int) and not isinstance(value,bool) and 0 < value <= 128*1024**3 else 0


def _version_requirements(contract: dict) -> tuple[list[dict], list[str]]:
    """Normalize only explicit exact-version declarations; never infer one."""
    declarations=[];declared=False
    for key in ("game_version_requirements","version_requirements","gameVersionRequirements"):
        if key in contract:
            declared=True;value=contract.get(key)
            declarations.extend(value if isinstance(value,list) else [value])
    launch=contract.get("launch_requirements") or contract.get("launchRequirements")
    if isinstance(launch,dict):
        for key in ("game_version_requirements","version_requirements","gameVersionRequirements"):
            if key in launch:
                declared=True;value=launch.get(key)
                declarations.extend(value if isinstance(value,list) else [value])
        for key in ("game_version","required_game_version","requiredGameVersion"):
            if key in launch:
                declared=True;declarations.append(launch.get(key))
    if not declared:return [],[]
    errors=[];requirements=[]
    for index,raw in enumerate(declarations[:64]):
        if not isinstance(raw,dict):
            errors.append(f"Contrainte de version #{index+1} invalide");continue
        kind=_text(raw.get("kind") or raw.get("type"),16).lower()
        component=_text(raw.get("component") or raw.get("name"),120)
        required=_text(raw.get("required_version") or raw.get("requiredVersion")
                       or raw.get("requires_version"),80)
        source=_text(raw.get("source") or raw.get("constraint_source")
                     or raw.get("constraintSource"),240)
        enforcement=_text(raw.get("enforcement") or raw.get("policy"),16).lower()
        if (kind not in VERSION_REQUIREMENT_KINDS or not component or not required
                or not source or enforcement not in VERSION_REQUIREMENT_POLICIES):
            errors.append(f"Contrainte de version #{index+1} incomplète ou non prise en charge")
            continue
        requirements.append({"kind":kind,"component":component,"requiredVersion":required,
                             "source":source,"enforcement":enforcement})
    if len(declarations)>64:errors.append("Trop de contraintes de version déclarées")
    unique=[]
    for item in requirements:
        if item not in unique:unique.append(item)
    return unique,errors


def _token(plan: dict) -> str:
    bounded={key:plan.get(key) for key in (
      "release_id","game_id","system","catalog_revision","content_type","selected_source_id",
      "artifact_kind","install_adapter","base_rom_id","base_sha256","base_version",
      "source_id","version","filename","size","sha256","target",
      "download_identity","resolution_state","resolution_intent",
      "acquisition_status","redistribution_status","license","version_requirements",
      "system_asset_requirements","emulator_requirement")}
    return hashlib.sha256(json.dumps(bounded,sort_keys=True,separators=(",",":"),
                                     ensure_ascii=True).encode()).hexdigest()


def provider_packaging(backend: object) -> str:
    """Project ROMDeck's precise backend onto GameSourceHub's packaging vocabulary."""
    value=_text(backend,40).lower()
    return "emudeck" if value.startswith("emudeck-") else value


def provider_emulator_id(adapter: object) -> str:
    """Project local adapter IDs onto the provider's documented system profiles."""
    value=_text(adapter,96).lower()
    return {"dolphin-emu":"dolphin"}.get(value,value)


def detected_emulator_version(detected: dict, home: Path) -> str:
    """Read a version only through a known non-GUI probe or Flatpak metadata."""
    backend=_text(detected.get("backend"),40).lower()
    adapter=_text(detected.get("id"),96)
    executable=_text(detected.get("path"),2000)
    if backend=="flatpak":
        app_id=next((str(value) for value in detected.get("launch_prefix",[])[:4]
                     if "." in str(value) and not str(value).startswith("-")),"")
        return _flatpak_version(executable,app_id,Path(home)).get("version","")
    if backend=="native" and adapter=="mgba":
        path=Path(executable)
        try:
            if (not path.is_absolute() or not path.is_file() or path.is_symlink()
                    or not os.access(path,os.X_OK)):
                return ""
            result=subprocess.run([str(path),"--version"],stdin=subprocess.DEVNULL,
              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=3,check=False,
              env={"HOME":str(home),"PATH":"/usr/bin:/bin:/usr/games","LC_ALL":"C"})
        except (OSError,subprocess.SubprocessError):
            return ""
        match=re.search(r"\b(\d+\.\d+(?:\.\d+)?)\b",(result.stdout or "")[:4096])
        return match.group(1) if result.returncode==0 and match else ""
    return ""


def emulator_environment(system: str, db, home: Path) -> tuple[dict,dict]:
    """Resolve the launch-ready emulator or one consented Flatpak preparation.

    The returned private install plan is deliberately kept beside the public
    requirement so every store path can use the same first-game behaviour.
    RetroArch only counts as launch-ready when an exact installed core is
    already selected; installing the frontend alone is not sufficient.
    """
    system=canonical_system_id(system)
    if not system:
        raise ValueError("Unknown system")
    home=Path(home)
    # 25/12/2026: a ROMDeck portable copy whose AppDir is damaged is not « ready »: its repair is planned instead.
    all_installed={item.get("id"):item for item in installed_emulators(home)
                   if system in item.get("systems",[]) and not damaged_portable(item.get("path"))}
    installed={key:item for key,item in all_installed.items() if key in AUTO_ARGS}
    configured=emulator_choice(db,system) if db is not None else None
    detected=(installed.get(configured.get("adapter")) if configured
              and configured.get("executable")==installed.get(configured.get("adapter"),{}).get("path")
              else None)
    configured_core=""
    if (detected is None and configured and configured.get("adapter")=="retroarch"
            and configured.get("executable")==all_installed.get("retroarch",{}).get("path")):
        selected=_selected_retroarch_core(configured)
        if selected and any(item["id"]==selected for item in retroarch_cores(home,system)):
            detected=all_installed["retroarch"];configured_core=selected
    if detected is None:
        detected=next((installed.get(adapter) for adapter in SYSTEMS[system].emulator_candidates
                       if installed.get(adapter)),None)
    if detected:
        requirement={"action":"use_installed","system":system,"adapter":detected["id"],
          "app_id":"","source":detected.get("backend","detected"),"remote_required":False,
          "already_detected":True}
        provider_adapter=(provider_core_context_id(configured_core) if configured_core
                          else provider_emulator_id(detected["id"]))
        context={"emulator":provider_adapter,"adapter_id":provider_adapter,
                 "packaging":provider_packaging(detected.get("backend","")),
                 "emulator_version":detected_emulator_version(detected,home)}
        return requirement,context
    retroarch=all_installed.get("retroarch")
    if retroarch and "retroarch" in SYSTEMS[system].emulator_candidates:
        requirement={"action":"use_installed","system":system,"adapter":"retroarch",
          "app_id":"","source":retroarch.get("backend","detected"),"remote_required":False,
          "already_detected":True,"requires_core_selection":True}
        context={"emulator":"retroarch","adapter_id":"retroarch",
                 "packaging":provider_packaging(retroarch.get("backend","")),
                 "emulator_version":detected_emulator_version(retroarch,home)}
        return requirement,context
    candidate=emulator_install_plan(system,home)
    requirement={"action":"install" if candidate.get("allowed") else "blocked",
      "system":system,"adapter":candidate.get("adapter","")[:96],
      "app_id":candidate.get("app_id","")[:160],"source":candidate.get("source","")[:80],
      "remote_required":candidate.get("remote_required") is True,
      "already_detected":candidate.get("already_detected") is True,
      "requires_core_selection":candidate.get("adapter")=="retroarch"}
    if candidate.get("allowed"):
        requirement["_install_plan"]=candidate
        context={"emulator":candidate.get("adapter",""),"adapter_id":candidate.get("adapter",""),
                 "packaging":"appimage" if candidate.get("backend")=="appimage" else "flatpak"}
    else:
        requirement["blockers"]=[str(item)[:300] for item in candidate.get("blockers",[])[:8]]
        context={}
    return requirement,context


def plan(store, release_id: str, system: str, game_id: str, install_root: str,
         safe_domains: list[str], db=None, bios_roots=(), home: Path | None = None,
         selected_source_id: str = "", contract_override: dict | None = None) -> dict:
    """Build a non-mutating plan from a fresh GameSourceHub preflight."""
    system=canonical_system_id(system)
    if not system:
        raise ValueError("Unknown system")
    if not isinstance(game_id,str) or not game_id or len(game_id)>240:
        raise ValueError("Invalid selected game identity")
    blockers=[]
    emulator_requirement={}
    selected_provider_adapter=""
    selected_source_id=_text(selected_source_id,160)
    if selected_source_id and not selected_source_id.startswith("source:"):
        raise ValueError("Invalid selected source identity")
    preflight_context={"canonical_game_id":game_id}
    if selected_source_id: preflight_context["source"]=selected_source_id
    if home is not None:
        emulator_requirement,environment=emulator_environment(system,db,Path(home))
        preflight_context.update(environment)
        selected_provider_adapter=environment.get("adapter_id","")
        if emulator_requirement.get("action")=="blocked":
            detail=" ; ".join(emulator_requirement.get("blockers",[]))
            blockers.append(f"Émulateur compatible non préparé : {detail}")
    try:
        contract=(dict(contract_override) if isinstance(contract_override,dict)
                  else store.preflight(release_id,preflight_context))
    except ProviderTemporaryError as exc:
        retry="réessayer le préflight" if exc.retryable else "actualiser le catalogue"
        trace=public_diagnostic(exc.diagnostic)
        suffix=f" · trace {trace['trace_id']}" if trace.get('trace_id') else " · trace indisponible"
        blockers.append(f"GameSourceHub [{exc.provider_code}] : index temporairement indisponible ; {retry}{suffix}")
        contract={"platform":system,"canonical_game_id":game_id,"content_type":"game",
                  "startsDownload":False,"systemAssetRequirements":[]}
    except PreflightContextError as exc:
        labels={
          "system_emulator_context_unknown":"GameSourceHub ne connaît pas encore l’émulateur sélectionné",
          "system_packaging_context_unknown":"GameSourceHub ne connaît pas encore ce packaging d’émulateur",
          "release_game_mismatch":"la release ne correspond pas au jeu sélectionné ; corriger le contexte",
          "release_source_mismatch":"la release ne correspond pas à la source sélectionnée ; corriger la source",
          "execution_context_mismatch":"le contexte d’émulation ne correspond pas à cette release",
        }
        trace=public_diagnostic(exc.diagnostic)
        suffix=f" · trace {trace['trace_id']}" if trace.get('trace_id') else " · trace indisponible"
        blockers.append(f"GameSourceHub [{exc.provider_code}] : "
                        f"{labels.get(exc.provider_code,'le contexte du préflight est refusé')}{suffix}")
        contract={"platform":system,"canonical_game_id":game_id,"content_type":"game",
                  "startsDownload":False,"systemAssetRequirements":[]}
    except (ProviderHTTPError,ProviderPermissionError) as exc:
        trace=public_diagnostic(exc.diagnostic)
        suffix=f" · trace {trace['trace_id']}" if trace.get('trace_id') else " · trace indisponible"
        blockers.append(f"GameSourceHub [{exc.provider_code}] refuse le préflight{suffix}")
        contract={"platform":system,"canonical_game_id":game_id,"content_type":"game",
                  "startsDownload":False,"systemAssetRequirements":[]}
    except (HTTPError,OSError,TimeoutError) as exc:
        status=f"HTTP {exc.code}" if isinstance(exc,HTTPError) else "réseau indisponible"
        blockers.append(f"GameSourceHub est temporairement indisponible ({status}) ; réessayer le préflight")
        contract={"platform":system,"canonical_game_id":game_id,"content_type":"game",
                  "startsDownload":False,"systemAssetRequirements":[]}
    # 30/12/2026 (field report, Tobu Tobu Girl): when the preflight itself failed (network, GameSourceHub refusal), the
    # placeholder contract above made every later check fail too, and the player read up to 11 « Bloqué · … » lines for
    # one cause. Those consequences are counted, not listed (« consequences »).
    preflight_failed=(contract_override is None and isinstance(contract,dict)
                      and set(contract)=={"platform","canonical_game_id","content_type","startsDownload","systemAssetRequirements"})
    root_blockers=list(blockers)
    version_requirements,version_requirement_errors=_version_requirements(contract)
    blockers.extend(version_requirement_errors)
    dependency_declarations=[]
    for key in ("systemAssetRequirements","system_asset_requirements","requiredSystemAssets"):
        if key not in contract: continue
        raw=contract.get(key)
        if isinstance(raw,list): dependency_declarations.extend(raw)
        else: blockers.append("Le contrat des dépendances système doit être une liste")
    # Declared before an uncertified selection empties the list below.
    declared_ids=set()
    for raw in dependency_declarations[:16]:
        if isinstance(raw,str): declared_ids.add(raw)
        elif isinstance(raw,dict):
            declared_ids.add(_text(raw.get("requirementId") or raw.get("requirement_id") or raw.get("id"),240))
    alternative_groups=[]
    raw_groups=contract.get("systemAssetAlternativeGroups")
    if isinstance(raw_groups,list):
        for index,raw_group in enumerate(raw_groups[:16]):
            if not isinstance(raw_group,dict):
                blockers.append(f"Groupe de dépendances système #{index+1} invalide");continue
            group_id=_text(raw_group.get("groupId") or raw_group.get("id")
                           or raw_group.get("alternativeGroup"),120)
            selected=_text(raw_group.get("selectedRequirementId")
                           or raw_group.get("selected_requirement_id"),240)
            candidates=[]
            values=(raw_group.get("candidates") or raw_group.get("requirements")
                    or raw_group.get("requirementIds") or [])
            if isinstance(values,list):
                for value in values[:64]:
                    if isinstance(value,str): identity=value;region_match=None;label=""
                    elif isinstance(value,dict):
                        identity=_text(value.get("requirementId") or value.get("id"),240)
                        region_match=(value.get("regionMatchesGame")
                                      if isinstance(value.get("regionMatchesGame"),bool) else None)
                        label=_text(value.get("title") or value.get("label"),200)
                    else: continue
                    if identity.startswith("sys:") and identity not in [item["requirement_id"] for item in candidates]:
                        candidates.append({"requirement_id":identity,"title":label,
                          "region_matches_game":region_match,"regions":[]})
            required=raw_group.get("required") is not False
            if selected and selected not in [item["requirement_id"] for item in candidates]:
                blockers.append(f"Le choix du groupe système {group_id or index+1} est absent de ses candidats")
                selected=""
            if required and not selected:
                blockers.append(f"Choix explicite requis pour le groupe système « {group_label(group_id) if group_id else index+1} »")
            alternative_groups.append({"id":group_id or f"group-{index+1}",
              "required":required,"selected_requirement_id":selected,"candidates":candidates,
              "candidate_total":len(values) if isinstance(values,list) else 0})
            if selected and not any((isinstance(item,dict) and _text(
                    item.get("requirementId") or item.get("requirement_id") or item.get("id"),240)==selected)
                    or item==selected for item in dependency_declarations):
                dependency_declarations.append({"requirementId":selected,"required":True})
    elif raw_groups is not None:
        blockers.append("Les groupes de dépendances système doivent être une liste")
    declarations_by_id={}
    for declaration in dependency_declarations:
        if not isinstance(declaration,dict): continue
        identity=_text(declaration.get("requirementId") or declaration.get("requirement_id")
                       or declaration.get("id"),240)
        if identity: declarations_by_id[identity]=declaration
    for group in alternative_groups:
        for candidate in group["candidates"]:
            declaration=declarations_by_id.get(candidate["requirement_id"],{})
            if isinstance(declaration.get("regionMatchesGame"),bool):
                candidate["region_matches_game"]=declaration["regionMatchesGame"]
            candidate["regions"]=[_text(value,60) for value in
              (declaration.get("regions") if isinstance(declaration.get("regions"),list) else [])[:16]
              if _text(value,60)]
    if dependency_declarations and contract.get("systemAssetDependencySelectionCertified") is not True:
        upstream=contract.get("systemAssetDependencyBlockers")
        codes=[]
        if isinstance(upstream,list):
            codes=[_text(item.get("code"),80) for item in upstream if isinstance(item,dict)]
        code=next((item for item in codes if item),"system_dependency_selection_uncertified")
        blockers.append(f"GameSourceHub [{code}] : la sélection exacte des BIOS/firmwares n’est pas certifiée")
        dependency_declarations=[]
    dependency_ids=[];dependency_contexts={}
    for index,raw in enumerate(dependency_declarations[:16]):
        if isinstance(raw,str): identity=raw;required=True
        elif isinstance(raw,dict):
            identity=_text(raw.get("requirementId") or raw.get("requirement_id") or raw.get("id"),240)
            required=(raw.get("required") is True or raw.get("requiredBySource") is True)
        else:
            blockers.append(f"Dépendance système #{index+1} invalide");continue
        if not required: continue
        if not identity.startswith("sys:") or len(identity)>240:
            blockers.append(f"Identité de dépendance système #{index+1} invalide");continue
        if identity not in dependency_ids:
            dependency_ids.append(identity)
            if isinstance(raw,dict):
                dependency_contexts[identity]={
                  "platform":_text(raw.get("platform"),96),
                  "emulator":_text(raw.get("emulator"),96),
                  "emulator_version":_text(raw.get("emulatorVersion") or raw.get("emulator_version"),80),
                  "adapter_id":_text(raw.get("adapterId"),96),
                  "packaging":_text(raw.get("packaging"),40),
                  "system_revision":_text(raw.get("systemCatalogRevision"),120),
                }
    if len(dependency_declarations)>16:
        blockers.append("Trop de dépendances système déclarées")
    # A declared required group (Switch firmware, PS1/PS2 BIOS…) already says what is
    # needed; do not also claim that nothing exploitable is declared.
    declared_required_group=any(group["required"] and any(item.get("requirement_id") in declared_ids
                                    for item in group["candidates"]) for group in alternative_groups)
    if (system in REQUIRED_EXTERNAL_FIRMWARE and not dependency_ids and not declared_required_group
            and not bundled_firmware_adapter(system,emulator_requirement,
                    _selected_retroarch_core(emulator_choice(db,system)) if db is not None else '')):
        blockers.append("GameSourceHub ne déclare aucun BIOS/firmware requis exploitable pour cette console")
    system_dependencies=[]
    for identity in dependency_ids:
        try:
            dependency=system_asset_plan(store,identity,list(bios_roots),dependency_contexts.get(identity))
        except Exception:
            blockers.append(f"Dépendance système {identity} indisponible ou invalide")
            continue
        public=public_system_asset_plan(dependency);system_dependencies.append(public)
        if dependency.get("system")!=system:
            blockers.append(f"Dépendance système {identity} annoncée pour une autre console")
        selected_adapter=emulator_requirement.get("adapter")
        expected_adapter=selected_provider_adapter or provider_emulator_id(selected_adapter)
        if (not dependency.get("emulator") or not expected_adapter
                or provider_emulator_id(dependency.get("emulator"))!=expected_adapter):
            blockers.append(f"Dépendance système {identity} non liée à l’émulateur sélectionné")
        if not dependency.get("allowed"):
            detail=" ; ".join(str(item)[:300] for item in dependency.get("blockers",[])[:8])
            blockers.append(f"Dépendance système {identity} non installable : {detail}")
    artifact_kind=_text(contract.get("artifactKind") or contract.get("artifact_kind"),16).lower() or "base"
    install_adapter=_text(contract.get("installAdapter") or contract.get("install_adapter"),80)
    if artifact_kind not in ("base","update"):
        blockers.append("Ce type de complément exige un adaptateur d’émulateur dédié")
    if not same_provider_platform(contract.get("platform"),system):
        blockers.append("La plateforme de la release ne correspond pas au jeu sélectionné")
    if contract.get("canonical_game_id")!=game_id:
        blockers.append("L’identité de la release ne correspond pas au jeu sélectionné")
    content_type=_text(contract.get("content_type"),32)
    if content_type!="game": blockers.append("Cette release n’est pas un contenu de jeu installable")
    if contract.get("downloadConsentRequired") is not True:
        blockers.append("GameSourceHub n’impose pas encore de consentement explicite")
    if contract.get("content_verified") is not True:
        blockers.append("Le contenu de la release n’est pas certifié")

    evidence=contract.get("acquisitionEvidence") if isinstance(contract.get("acquisitionEvidence"),dict) else {}
    acquisition=_text(evidence.get("acquisition_status"),64).lower()
    redistribution=_text(evidence.get("redistribution_status"),64).lower()
    license_name=_text(evidence.get("license"),160)
    artifacts=contract.get("artifacts") if isinstance(contract.get("artifacts"),list) else []
    resolution_state="direct";resolution_intent="";resolution_hosts=[];resolution_detail={}
    resolved_artifact=None
    if (len(artifacts)==1 and isinstance(artifacts[0],dict)
            and (artifacts[0].get("requires_resolution") is True
                 or artifacts[0].get("requiresResolution") is True
                 or artifacts[0].get("direct") is False)):
        resolution_state="required"
        try: resolved=store.resolve_artifact(artifacts[0])
        except Exception as exc:
            resolved={"download_ready":False,"interactive_required":False,
                      "code":"resolver_contract_invalid","reason":_text(exc,300)}
        resolution_intent=_text(resolved.get("resolution_intent"),64)
        resolution_detail={
          "client_resolution_required":resolved.get("client_resolution_required") is True,
          "client_resolution_supported":resolved.get("client_resolution_supported") is True,
          "provider_resolution_failure":resolved.get("provider_resolution_failure",{})
            if isinstance(resolved.get("provider_resolution_failure"),dict) else {}}
        if resolved.get("interactive_required") is True:
            resolution_state="interactive_required"
            blockers.append("La source exige une interaction navigateur ou une authentification")
        elif resolved.get("client_resolution_required") is True:
            resolution_state="not_ready"
            blockers.append("La source exige un résolveur côté client que ROMDeck ne prend pas encore en charge")
        elif resolved.get("deferred_hoster"):
            # A page whose link only comes after a wait and a form: only the game acquisition job does that.
            resolution_state="not_ready"
            blockers.append("Cet hébergeur n’est pris en charge que pour l’acquisition d’un jeu")
        elif resolved.get("download_ready") is not True:
            resolution_state="not_ready"
            reason=_text(resolved.get("reason") or resolved.get("code"),300)
            blockers.append(f"Le résolveur GameSourceHub n’a fourni aucune cible prête{': '+reason if reason else ''}")
        else:
            resolution_state="ready"
            resolved_artifact={**artifacts[0],"url":resolved.get("url"),
              "filename":resolved.get("filename") or artifacts[0].get("filename"),
              "direct":True,"requires_resolution":False}
            resolution_hosts=list(resolved.get("allowed_hosts") or [])[:4]
    direct=([resolved_artifact] if resolved_artifact else [item for item in artifacts
            if isinstance(item,dict) and item.get("direct") is True
            and not item.get("requires_resolution")])
    if contract.get("downloadReadinessChecked") is not True and resolution_state!="ready":
        blockers.append("La disponibilité du téléchargement n’est pas vérifiée")
    if contract.get("artifact_selection") not in ("one","all_required"):
        blockers.append("Le mode de sélection des artefacts n’est pas pris en charge")
    if len(artifacts)!=1 or (len(direct)!=1 and resolution_state=="direct"):
        blockers.append("Il faut exactement un artefact direct pour cette installation")
    artifact=direct[0] if len(direct)==1 else {}
    url=_text(artifact.get("url"),2000)
    parsed=urlsplit(url)
    host=(parsed.hostname or "").lower()
    effective_domains=resolution_hosts if resolution_state=="ready" else safe_domains
    blocked_host=""
    if (parsed.scheme!="https" or not host or parsed.username or parsed.password
            or not allowed_host(host,effective_domains)):
        blockers.append("Le domaine HTTPS de téléchargement n’est pas autorisé")
        # Audit O-05: the preview offers to allow the host GameSourceHub published, on
        # the player's explicit request, instead of typing it in Settings.
        if parsed.scheme=="https" and host and not (parsed.username or parsed.password) and resolution_state!="ready":
            blocked_host=host
    filename=Path(_text(artifact.get("filename"),240)
                  or unquote(parsed.path)).name
    if not filename or filename in (".","..") or len(filename)>220:
        blockers.append("Le nom du fichier téléchargé est invalide")
        filename=""
    elif Path(filename).suffix.lower() not in SYSTEMS[system].extensions:
        blockers.append("Le format de l’artefact n’est pas compatible avec cette console")

    integrity=artifact.get("integrity") if isinstance(artifact.get("integrity"),dict) else {}
    sha=_sha256(integrity.get("sha256") or artifact.get("source_checksum"))
    size=_positive_size(integrity.get("sizeBytes") or artifact.get("size_bytes")
                        or contract.get("size_bytes"))
    payload_verified=integrity.get("payloadVerified") is True
    if not sha: blockers.append("Aucune empreinte SHA-256 certifiée n’est fournie")
    if not size: blockers.append("La taille exacte de l’artefact n’est pas fournie")
    if not payload_verified: blockers.append("L’intégrité du payload n’est pas certifiée")

    root=Path(install_root).expanduser() if isinstance(install_root,str) and install_root else None
    target=None;base_rom_id="";base_sha="";base_version=""
    root_reason=unsafe_content_root(root) if root is not None else "non configuré"
    if root is not None and not root_reason:
        try: root_reason=unsafe_content_root(root.resolve(strict=True))
        except (OSError,RuntimeError): pass
    root_offline=bool(root is not None and not external_path_available(root))
    if (root is None or root_reason or root_offline or not root.is_absolute() or not root.is_dir()
            or not os.access(root,os.W_OK)):
        blockers.append("Configurer un dossier d’installation existant et accessible en écriture")
        if root_reason and root is not None:
            blockers.append(f"Dossier d’installation refusé : {root_reason}")
        if root_offline:
            blockers.append("Le stockage externe d’installation est hors ligne ou non monté")
    elif filename and artifact_kind=="base":
        target=root/system/filename
        try: target.resolve(strict=False).relative_to(root.resolve(strict=True))
        except (OSError,ValueError,RuntimeError):
            blockers.append("La destination calculée sort du dossier d’installation")
            target=None
        if target is not None and (target.exists() or target.is_symlink()):
            blockers.append("Un fichier existe déjà à la destination ; aucun écrasement automatique")

    source_identity=contract.get("sourceIdentity") if isinstance(contract.get("sourceIdentity"),dict) else {}
    source_id=_text(source_identity.get("id"),120) if source_identity.get("state")=="known" else "gamesourcehub"
    version=next((_text(contract.get(key),80) for key in ("installedVersion","version","revision")
                  if _text(contract.get(key),80)),"")
    if artifact_kind=="update":
        base=contract.get("baseRequirement") if isinstance(contract.get("baseRequirement"),dict) else {}
        if contract.get("supplementalInstallContractVersion")!=1:
            blockers.append("Le contrat d’installation du complément n’est pas certifié")
        if install_adapter!="whole_file_replace_v1":
            blockers.append("Cette update n’annonce pas l’adaptateur de remplacement complet certifié")
        if db is None:
            blockers.append("Le registre local du jeu installé est indisponible")
            rows=[]
        else:
            rows=db.query('''SELECT id,path,system,sha256,size,mtime_ns,preferred_source_id,catalog_game_id,
              managed_file,present,installed_version FROM roms
              WHERE catalog_game_id=? AND system=? AND present=1''',(game_id,system))
        if len(rows)!=1:
            blockers.append("L’update exige exactement une base gérée correspondant à ce jeu")
        else:
            row=rows[0];candidate=Path(row['path'])
            base_rom_id=str(row['id'])[:64];base_version=str(row.get('installed_version') or '')[:80]
            try:
                expected_dir=(root/SYSTEMS[system].folder).resolve(strict=True) if root else None
                resolved=candidate.resolve(strict=True)
                safe=(expected_dir is not None and resolved.parent==expected_dir and resolved.is_file()
                      and not candidate.is_symlink() and filename==resolved.name)
            except (OSError,RuntimeError):
                safe=False;resolved=candidate
            if not safe or not row.get('managed_file'):
                blockers.append("La base installée n’est pas un fichier géré remplaçable par ROMDeck")
            else:
                target=resolved
                try:
                    info=resolved.stat()
                    recorded=_sha256(row.get('sha256'))
                    # plan() runs again in confirm(): a multi-GB base was read twice before
                    # the download started (audit B-05, 18/11/2026). The recorded SHA-256
                    # is reused while size and mtime are those it was computed for.
                    if (recorded and row.get('size')==info.st_size
                            and row.get('mtime_ns')==info.st_mtime_ns):
                        base_sha=recorded
                    else:
                        digest=hashlib.sha256()
                        with resolved.open('rb') as stream:
                            while chunk:=stream.read(2*1024*1024): digest.update(chunk)
                        base_sha=digest.hexdigest()
                        if db is not None:
                            db.execute('UPDATE roms SET sha256=?,size=?,mtime_ns=? WHERE id=?',
                                       (base_sha,info.st_size,info.st_mtime_ns,row['id']))
                except OSError:
                    blockers.append("La base installée ne peut pas être vérifiée")
            required_version=_text(base.get("installedVersion"),80)
            required_sha=_sha256(base.get("sha256"))
            required_source=_text(base.get("sourceId"),120)
            if (base.get("canonicalGameId")!=game_id
                    or not same_provider_platform(base.get("platform"),system)):
                blockers.append("La contrainte de base ne correspond pas à l’identité sélectionnée")
            if not required_version or base_version!=required_version:
                blockers.append("La version installée ne correspond pas exactement à la base requise")
            if not required_sha or base_sha!=required_sha:
                blockers.append("L’empreinte de la base installée ne correspond pas à l’update")
            if not required_source or str(row.get('preferred_source_id') or '')!=required_source or source_id!=required_source:
                blockers.append("La source épinglée de la base ne correspond pas à l’update")
            result_version=_text(contract.get("resultVersion"),80)
            if not result_version:
                blockers.append("La version résultante de l’update n’est pas déclarée")
            else:
                version=result_version
            # test machine, 16/11/2026: Nova 1.0.6a, updated on 14/11, showed « version » and
            # « empreinte » mismatches for its own update. When the installed file is
            # already exactly the update's result, say so instead.
            if (artifact_kind=="update" and base_sha and sha and base_sha==sha
                    and (not result_version or base_version==result_version)):
                # Only the version/hash mismatches this explains are dropped: an offline install
                # folder or another real blocker stays visible (audit B-14, 17/11/2026).
                explained={"La version installée ne correspond pas exactement à la base requise",
                           "L’empreinte de la base installée ne correspond pas à l’update"}
                blockers[:]=[f"Update déjà appliquée : la version {base_version or result_version} installée est exactement celle de l’update",
                             *[item for item in blockers if item not in explained]]
    consequences=0
    if preflight_failed and len(blockers)>len(root_blockers):
        consequences=len(blockers)-len(root_blockers);blockers[:]=root_blockers
    result={
      "allowed":not blockers,"blockers":blockers,"consequences":consequences,"release_id":_text(release_id,240),
      "game_id":game_id,"system":system,"content_type":content_type,
      "selected_source_id":selected_source_id,
      "artifact_kind":artifact_kind,"install_adapter":install_adapter,
      "base_rom_id":base_rom_id,"base_sha256":base_sha,"base_version":base_version,
      "title":_text(contract.get("displayTitle") or contract.get("title"),500),
      "source_id":source_id,"source_label":_text(artifact.get("source"),200),
      "version":version,"filename":filename,"size":size,"sha256":sha,
      "target":str(target) if target is not None else "",
      "catalog_revision":_text(contract.get("catalogRevision"),120),
      "acquisition_status":acquisition or "unknown",
      "redistribution_status":redistribution or "unknown","license":license_name,
      "content_verified":contract.get("content_verified") is True,
      "payload_verified":payload_verified,"download_readiness_checked":(
        contract.get("downloadReadinessChecked") is True or resolution_state=="ready"),
      "resolution_state":resolution_state,"resolution_intent":resolution_intent,
      "resolution_detail":resolution_detail,
      "version_requirements":version_requirements,
      "provider_diagnostic":public_diagnostic(contract.get("_gsh_diagnostic")),
      "system_asset_requirements":system_dependencies,
      "system_asset_alternative_groups":alternative_groups,
      "emulator_requirement":emulator_requirement,"url":url,
      "download_identity":resolution_intent or url,
      "_download_hosts":effective_domains,"blocked_host":blocked_host,
    }
    result["preview_token"]=_token(result) if result["allowed"] else ""
    return result


def public_plan(value: dict) -> dict:
    public={key:item for key,item in value.items() if key!="url" and not key.startswith("_")}
    public["emulator_requirement"]={key:item for key,item in value.get("emulator_requirement",{}).items()
                                    if not key.startswith("_")}
    return public


def confirm(store, release_id: str, system: str, game_id: str, preview_token: str,
            install_root: str, safe_domains: list[str], db=None, bios_roots=(),
            home: Path | None = None, selected_source_id: str = "",
            contract_override: dict | None = None) -> dict:
    """Re-run the uncached preflight and bind confirmation to its exact facts."""
    if not isinstance(preview_token,str) or len(preview_token)!=64:
        raise ValueError("Confirmation d’installation Store invalide")
    current=plan(store,release_id,system,game_id,install_root,safe_domains,db,bios_roots,home,
                 selected_source_id,contract_override)
    if not current["allowed"]:
        raise PermissionError(" ; ".join(current["blockers"]))
    if preview_token!=_token(current):
        raise ValueError("L’aperçu Store a changé ; vérifier à nouveau avant installation")
    return current
