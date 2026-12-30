"""Preview and consented removal of ROMDeck's own download staging folders.

test machine, 17/11/2026: 46 GiB under downloads/gamesourcehub-acquisition, mostly archives and
extracted copies of games already imported (installation copies the game into the
library, the staged files are never read again). Nothing here touches the library, BIOS
folders, saves or Steam: only ROMDeck's per-job staging folders, each tied to its job by
the same token the pipeline uses to create it."""
from __future__ import annotations

import errno
import fcntl
import hashlib
import json
import os
import shutil
from pathlib import Path

# (folder, kind): the staging roots ROMDeck creates, one sub-folder per job token.
STAGING_ROOTS = (('downloads/gamesourcehub-acquisition','acquisition'),
                 ('downloads/gamesourcehub','store'),
                 ('system-downloads','system'))
ACTIVE_JOB_STATES = frozenset({'queued','running'})
RESUMABLE_JOB_STATES = frozenset({'failed','cancelled','interrupted'})
MAX_FOLDERS = 2000
MAX_FILES_PER_FOLDER = 20000
LABEL_SUFFIXES = ('.romdeck-download.lock','.part.json','.part','.romdeck-xiso')


def _token(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()[:24]


def _job_tokens(db) -> dict[tuple[str,str],list[dict]]:
    """Map (kind, token) to the jobs that created or would reuse that staging folder."""
    mapping: dict[tuple[str,str],list[dict]]={}
    for row in db.query('SELECT id,kind,state,request_json,updated_at FROM jobs'):
        try: request=json.loads(row.get('request_json') or '{}')
        except (TypeError,ValueError): request={}
        if not isinstance(request,dict): continue
        keys=[]
        release=str(request.get('release_id') or '');artifact=str(request.get('artifact_id') or '')
        if row['kind']=='store-acquisition-import' and release and artifact:
            keys.append(('acquisition',_token(f'{release}:{artifact}')))
        elif row['kind']=='system-asset-install' and request.get('requirement_id'):
            keys.append(('system',_token(str(request['requirement_id']))))
        else:
            for value in (release,str(request.get('supplement_id') or '')):
                if value: keys.append(('store',_token(value)))
        for key in keys:
            mapping.setdefault(key,[]).append(row)
    return mapping


def _locked(folder: Path) -> bool:
    """A download in progress holds an exclusive flock on its .romdeck-download.lock."""
    for lock in folder.glob('*.romdeck-download.lock'):
        if lock.is_symlink() or not lock.is_file(): continue
        try: fd=os.open(lock,os.O_RDONLY|os.O_NOFOLLOW)
        except OSError: return True
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            fcntl.flock(fd,fcntl.LOCK_UN)
        except OSError as error:
            if error.errno in (errno.EWOULDBLOCK,errno.EAGAIN): return True
            return True
        finally:
            os.close(fd)
    return False


def _measure(folder: Path) -> tuple[int,int,str,int]:
    """Bytes, files and readable label of a folder (links not followed), plus the bytes its
    removal really frees: a file still hard-linked into the library frees nothing."""
    total=0;files=0;largest=(0,'');freeable=0
    for current,directories,names in os.walk(folder,followlinks=False):
        for name in names:
            path=Path(current)/name
            try: info=path.lstat()
            except OSError: continue
            if not path.is_symlink():
                total+=info.st_size;files+=1
                if info.st_nlink<=1: freeable+=info.st_size
                if info.st_size>largest[0]: largest=(info.st_size,name)
            if files>MAX_FILES_PER_FOLDER: raise ValueError('Dossier de téléchargement anormalement volumineux')
    label=largest[1]
    for suffix in LABEL_SUFFIXES:
        if label.endswith(suffix): label=label[:-len(suffix)]
    return total,files,label[:200],freeable


def _protected_folders(db) -> set[Path]:
    """Every folder holding a library game or a placed BIOS, at any depth."""
    folders=set()
    for sql in ('SELECT path FROM roms','SELECT target_path AS path FROM system_assets'):
        try: rows=db.query(sql)
        except Exception: continue
        for row in rows:
            value=str(row.get('path') or '')
            if not value: continue
            try: folders.update(Path(value).resolve().parents)
            except (OSError,RuntimeError): continue
    return folders


def _bases(base) -> list[Path]:
    """One staging base or several (ROMDeck data folder and a configured download folder)."""
    values=[base] if isinstance(base,(str,Path)) else list(base)
    result=[]
    for value in values:
        path=Path(value)
        if path.resolve() not in {item.resolve() for item in result}: result.append(path)
    return result


def inventory(db, base) -> list[dict]:
    jobs=_job_tokens(db);protected=_protected_folders(db);items=[]
    for root,kind in ((base_path/relative,kind) for base_path in _bases(base) for relative,kind in STAGING_ROOTS):
        if root.is_symlink() or not root.is_dir(): continue
        for folder in sorted(root.iterdir())[:MAX_FOLDERS]:
            if folder.is_symlink() or not folder.is_dir(): continue
            related=sorted(jobs.get((kind,folder.name),[]),key=lambda row:row.get('updated_at') or 0)
            states={row['state'] for row in related}
            resolved=folder.resolve()
            if resolved in protected:
                state='protected'
            elif states&ACTIVE_JOB_STATES or _locked(folder):
                state='active'
            elif related and related[-1]['state']=='complete':
                state='imported'
            elif states&RESUMABLE_JOB_STATES:
                state='resumable'
            else:
                state='unknown'
            try: size,files,label,freeable=_measure(folder)
            except (OSError,ValueError): continue
            items.append({'id':f'{kind}/{folder.name}','kind':kind,'state':state,'bytes':size,
                          'freeable':freeable,'files':files,'label':label,'path':folder})
    return items


def _selected(items: list[dict], include_unfinished: bool) -> list[dict]:
    allowed={'imported'}|({'resumable','unknown'} if include_unfinished else set())
    return [item for item in items if item['state'] in allowed and item['bytes']>0]


def _plan_token(selected: list[dict], include_unfinished: bool) -> str:
    payload=[[item['id'],item['state'],item['bytes'],item['files']] for item in selected]
    return hashlib.sha256(json.dumps([include_unfinished,payload],sort_keys=True).encode()).hexdigest()


def preview(db, base, include_unfinished: bool = False) -> dict:
    items=inventory(db,base)
    selected=_selected(items,bool(include_unfinished))
    summary={}
    for item in items:
        entry=summary.setdefault(item['state'],{'count':0,'bytes':0})
        entry['count']+=1;entry['bytes']+=item['bytes']
    largest=sorted(selected,key=lambda item:item['bytes'],reverse=True)[:12]
    return {'include_unfinished':bool(include_unfinished),'summary':summary,
            'total_bytes':sum(item['bytes'] for item in items),
            'removable_count':len(selected),'removable_bytes':sum(item['freeable'] for item in selected),
            'shared_bytes':sum(item['bytes']-item['freeable'] for item in selected),
            'largest':[{'label':item['label'],'state':item['state'],'bytes':item['bytes']} for item in largest],
            'preview_token':_plan_token(selected,bool(include_unfinished)) if selected else ''}


def clean(db, base, preview_token: str, include_unfinished: bool = False) -> dict:
    """Remove exactly the folders of a still-current preview; recheck each one first."""
    if not isinstance(preview_token,str) or len(preview_token)!=64:
        raise ValueError('Aperçu de nettoyage invalide')
    items=inventory(db,base)
    selected=_selected(items,bool(include_unfinished))
    if not selected or _plan_token(selected,bool(include_unfinished))!=preview_token:
        raise ValueError('Les téléchargements ont changé depuis l’aperçu ; mesurer à nouveau')
    roots={(base_path/relative).resolve() for base_path in _bases(base) for relative,_ in STAGING_ROOTS}
    removed=0;freed=0;skipped=[]
    for item in selected:
        folder=item['path']
        if (folder.is_symlink() or not folder.is_dir() or folder.parent.resolve() not in roots
                or _locked(folder)):
            skipped.append(item['label']);continue
        try:
            shutil.rmtree(folder)
            removed+=1;freed+=item['freeable']
        except OSError:
            skipped.append(item['label'])
    return {'ok':True,'removed':removed,'freed_bytes':freed,'skipped':skipped[:20]}
