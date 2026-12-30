"""Explicit per-game support report with no local path or private title."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets

from . import __version__
from .emulators import readiness, controller_plan

SCHEMA="romdeck-game-diagnostic-v1"


def _bounded(value,limit):
    return str(value or "")[:limit]


def _safe_text(value,limit,private_values=()):
    text=str(value or "").replace("\r"," ").replace("\n"," ")
    for private in private_values:
        private=str(private or "")
        if len(private)>=4: text=text.replace(private,"[masqué]")
    text=re.sub(r'(?<![A-Za-z0-9])/(?:[^\s,;]+)',"[chemin masqué]",text)
    text=re.sub(r'(?i)(?<![A-Za-z0-9])[A-Z]:\\(?:[^\s,;]+)',"[chemin masqué]",text)
    return text[:limit]


def _feedback(items,private_values=()):
    result=[]
    for item in items if isinstance(items,list) else []:
        if not isinstance(item,dict): continue
        result.append({
            "code":_bounded(item.get("code"),80),
            "owner":_bounded(item.get("owner"),32),
            "detail":_safe_text(item.get("detail"),240,private_values),
            "action":_safe_text(item.get("action"),240,private_values),
        })
        if len(result)>=32: break
    return result


def _version_compatibility(value,private_values=()):
    value=value if isinstance(value,dict) else {}
    requirements=[]
    for item in value.get("requirements",[]) if isinstance(value.get("requirements"),list) else []:
        if not isinstance(item,dict): continue
        requirements.append({
            "kind":_bounded(item.get("kind"),16),
            "component":_safe_text(item.get("component"),80,private_values),
            "requiredVersion":_bounded(item.get("requiredVersion"),80),
            "source":_safe_text(item.get("source"),120,private_values),
            "enforcement":_bounded(item.get("enforcement"),16),
            "state":_bounded(item.get("state"),16),
            "blocking":bool(item.get("blocking")),
        })
        if len(requirements)>=32: break
    return {
        "state":_bounded(value.get("state") or "not_required",16),
        "blocking":bool(value.get("blocking")),
        "installedVersion":_bounded(value.get("installedVersion"),80),
        "installedVersionSource":_safe_text(value.get("installedVersionSource"),120,private_values),
        "requirements":requirements,
    }


def export(db,rom_id,bios_roots,base:Path,controller_count=0):
    rows=db.query('''SELECT r.id,r.system,r.size,r.present,r.installed,r.managed_file,r.sha256,
      r.preferred_source_id,r.catalog_game_id,r.installed_version,r.version_source,r.path,
      c.source_id AS catalog_source,c.metadata_json,s.app_id,s.ownership
      FROM roms r LEFT JOIN catalog_games c ON c.id=r.catalog_game_id
      LEFT JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.id=?''',(rom_id,))
    if not rows: raise ValueError("ROM inconnue")
    row=rows[0]
    private_values=(row.get("path"),Path(row.get("path") or "/").parent,Path(base))
    ready=readiness(db,row["system"],Path(row["path"]),bios_roots)
    try: metadata=json.loads(row.get("metadata_json") or "{}")
    except (TypeError,ValueError): metadata={}
    metadata["_romdeck_catalog_linked"]=bool(row.get("catalog_game_id"))
    controllers=controller_plan(db,row["system"],controller_count,metadata,row["id"])
    configuration=controllers.get("configuration") if isinstance(controllers.get("configuration"),dict) else {}
    report={
        "schema":SCHEMA,
        "generatedAt":datetime.now(timezone.utc).isoformat(),
        "romdeckVersion":__version__,
        "game":{
            "system":_bounded(row.get("system"),48),
            "size":max(0,int(row.get("size") or 0)),
            "present":bool(row.get("present")),
            "installed":bool(row.get("installed")),
            "managedFile":bool(row.get("managed_file")),
            "sha256":_bounded(row.get("sha256"),64),
            "catalogGameId":_bounded(row.get("catalog_game_id"),240),
            "catalogSource":_bounded(row.get("catalog_source"),100),
            "preferredSource":_bounded(row.get("preferred_source_id"),100),
        },
        "readiness":{
            "state":_bounded(ready.get("state"),32),
            "launchable":bool(ready.get("launchable")),
            "verified":bool(ready.get("verified")),
            "adapter":_bounded(ready.get("adapter"),64),
            "feedback":_feedback(ready.get("feedback"),private_values),
            "versionCompatibility":_version_compatibility(ready.get("versionCompatibility"),private_values),
        },
        "controllers":{
            "detected":max(0,min(16,int(controllers.get("detected") or 0))),
            "status":_bounded(controllers.get("status"),32),
            "mode":_bounded(controllers.get("mode"),32),
            "maxLocalPlayers":max(0,int(controllers.get("maxLocalPlayers") or 0)),
            "gameMaxLocalPlayers":max(0,int(controllers.get("gameMaxLocalPlayers") or 0)),
            "effectiveMaxLocalPlayers":max(0,int(controllers.get("effectiveMaxLocalPlayers") or 0)),
            "setupRequired":bool(controllers.get("setupRequired")),
            "profile":{
                "state":_bounded(configuration.get("state"),32),
                "prepared":bool(configuration.get("prepared")),
                "adapterVersion":_bounded(configuration.get("adapterVersion"),64),
                "players":max(0,min(16,int(configuration.get("players") or 0))),
                "layout":_bounded(configuration.get("layout"),32),
                "drifted":bool(configuration.get("drifted")),
            },
        },
        "steam":{
            "mapped":row.get("app_id") is not None,
            "appId":int(row.get("app_id") or 0),
            "ownership":_bounded(row.get("ownership"),16),
        },
        "decklink":{
            "contractVersion":2,
            "mapped":row.get("app_id") is not None,
            "readinessState":_bounded(ready.get("state"),32),
            "missingCodes":[item["code"] for item in _feedback(ready.get("feedback"),private_values) if item["code"]][:32],
            "versionCompatibility":_version_compatibility(ready.get("versionCompatibility"),private_values),
        },
        "privacy":{
            "localPathIncluded":False,
            "privateTitleIncluded":False,
            "note":"Chemins locaux, arguments, noms privés et journaux libres omis.",
        },
    }
    destination=Path(base)/"diagnostics"/"games"
    destination.mkdir(parents=True,exist_ok=True)
    name=("romdeck-game-diagnostic-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
          +"-"+str(rom_id)[:8]+".json")
    target=destination/name
    temporary=target.with_name("."+target.name+"."+secrets.token_hex(4)+".tmp")
    fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            json.dump(report,stream,ensure_ascii=False,indent=2)
            stream.write("\n");stream.flush();os.fsync(stream.fileno())
        os.replace(temporary,target)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    return {"file":str(target),"filename":name,"bytes":target.stat().st_size,
            "schema":SCHEMA,"readinessState":report["readiness"]["state"],
            "feedbackCount":len(report["readiness"]["feedback"])}
