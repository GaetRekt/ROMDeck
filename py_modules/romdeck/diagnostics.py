from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import json
import platform
import shutil
import zipfile
from .database import Database
from .emulators import emudeck_status, installed_emulators
from . import __version__
from .storage import external_path_available, mount_table, storage_candidates
from .gsh_store import DIAGNOSTIC_FILE, public_diagnostic

def status(db: Database, settings: dict, home: Path):
    mounts=mount_table()
    def configured_roots(key):
        roots=[]
        for name in settings.get(key,[])[:32]:
            p=Path(name).expanduser()
            roots.append({'path':str(p),'available':p.is_dir() and external_path_available(p,home,mounts)})
        return roots
    roots=configured_roots('rom_roots')
    bios_roots=configured_roots('bios_roots')
    save_roots=configured_roots('save_roots')
    install_name=settings.get('install_root') or ''
    install=Path(install_name).expanduser() if install_name else None
    install_available=(install.is_dir() and external_path_available(install,home,mounts)
                       if install is not None else None)
    free=shutil.disk_usage(install).free if install_available and install is not None else None
    safe_jobs=[{key:row[key] for key in ('id','kind','state','stage','progress','stage_progress',
                                         'created_at','updated_at')}
               for row in db.jobs(10)]
    return {'version':__version__,'python':platform.python_version(), 'platform':platform.system(),
            'database':db.stats(),'roots':roots,'bios_roots':bios_roots,'save_roots':save_roots,
            'install_root_configured':bool(install_name),'install_root_available':install_available,
            'install_free_bytes':free,
            'storage_candidates':storage_candidates(home,mounts),
            'emudeck':emudeck_status(home),'emulators':installed_emulators(home),
            'jobs':safe_jobs}


def create_bundle(db: Database, settings: dict, dest_dir: Path, home: Path):
    dest_dir=Path(dest_dir); dest_dir.mkdir(parents=True,exist_ok=True)
    name='romdeck-diagnostic-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.zip'
    dest=dest_dir/name
    # Export only enumerated, non-free-text values. health.jobs contains URLs,
    # errors and result paths, so the interactive health response is never embedded.
    health=status(db,settings,home)
    safe_health={k:health[k] for k in ('version','python','platform','database','install_free_bytes')}
    safe_health['roots']=[{'available':r['available']} for r in health['roots']]
    safe_health['bios_roots']=[{'available':r['available']} for r in health['bios_roots']]
    safe_health['save_roots']=[{'available':r['available']} for r in health['save_roots']]
    safe_health['install_root_configured']=health['install_root_configured']
    safe_health['install_root_available']=health['install_root_available']
    safe_health['emudeck']=[{k:r[k] for k in ('exists','bios_exists')} for r in health['emudeck']]
    safe_settings={k:settings[k] for k in ('catalog_refresh_seconds','artwork_cache_max_mb','scan_hash_limit_mb')}
    recent=db.query('SELECT id,kind,state,stage,progress,stage_progress,updated_at FROM jobs ORDER BY updated_at DESC LIMIT 100')
    scans=db.query('SELECT finished_at,files_seen,missing_marked,success FROM scans ORDER BY finished_at DESC LIMIT 30')
    provider_calls=[]
    provider_log=dest_dir.parent/'store-cache'/DIAGNOSTIC_FILE
    if provider_log.is_file():
        try:
            for line in provider_log.read_text(encoding='utf-8',errors='replace').splitlines()[-200:]:
                value=json.loads(line)
                projected=public_diagnostic(value)
                if projected:provider_calls.append(projected)
        except (OSError,ValueError):
            provider_calls=[]
    data={'health':safe_health,'settings':safe_settings,
          'jobs':recent,'scans':scans,'gamesourcehub_calls':provider_calls,
          'note':'Paths, titles, URLs, query strings, job errors/results and file contents omitted'}
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('diagnostics.json',json.dumps(data,indent=2,ensure_ascii=False))
    return {'file':str(dest),'bytes':dest.stat().st_size}
