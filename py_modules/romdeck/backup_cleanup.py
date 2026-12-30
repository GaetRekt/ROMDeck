"""Inventory and consented removal of ROMDeck's own backup copies (audit B-11, 18/11/2026).

ROMDeck never deletes a backup on its own: every schema migration leaves
``romdeck.backup-vN.sqlite`` (test machine: 19 files) and every Store update keeps the replaced
game as ``<game>.romdeck-backup-<time>`` next to it. Nothing listed them. This module
measures them and, on an explicit confirmation whose token must still match, removes:

- schema backups older than the three most recent ones;
- replaced game copies, only when the player includes them, and never while a
  replacement journal of that console folder is pending (it may still need the copy).

Emulator configuration backups and save snapshots are only counted: they are restore
points for a player's settings and saves, outside this cleanup. The one automatic rotation is
emulator_snapshot's (robustness review, 27/12/2026): after a new copy of an emulator's saves is
written, that emulator's copies beyond the three newest are removed; never the saves themselves.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from pathlib import Path

from .systems import SYSTEMS

KEEP_SCHEMA_BACKUPS = 3
MAX_GAME_BACKUPS = 2000
_SCHEMA = re.compile(r'romdeck\.backup-v(\d{1,4})\.sqlite')


def _regular(path: Path):
    try: info=path.lstat()
    except OSError: return None
    return info if stat.S_ISREG(info.st_mode) else None


def _tree_bytes(folder: Path, limit: int = 20000) -> tuple[int,int]:
    count=size=0
    if not folder.is_dir() or folder.is_symlink(): return 0,0
    for current,dirs,files in os.walk(folder,followlinks=False):
        for name in files:
            info=_regular(Path(current)/name)
            if info: count+=1;size+=info.st_size
            if count>=limit: return count,size
    return count,size


def inventory(base: Path, install_root: str = '') -> list[dict]:
    base=Path(base);items=[]
    schema=[]
    for entry in base.glob('romdeck.backup-v*.sqlite'):
        match=_SCHEMA.fullmatch(entry.name);info=_regular(entry)
        if match and info: schema.append((int(match.group(1)),entry,info))
    schema.sort(key=lambda item:item[0],reverse=True)
    for index,(version,entry,info) in enumerate(schema):
        items.append({'kind':'schema','path':entry,'label':f'Base v{version}','bytes':info.st_size,
                      'mtime_ns':info.st_mtime_ns,
                      'state':'kept' if index<KEEP_SCHEMA_BACKUPS else 'removable'})
    raw=str(install_root or '')
    root=Path(raw).expanduser() if raw else None
    if root and root.is_dir() and not root.is_symlink():
        found=0
        for system in SYSTEMS.values():
            folder=root/system.folder
            if not folder.is_dir() or folder.is_symlink(): continue
            staging=folder/'.romdeck-staging'
            pending=staging.is_dir() and any(staging.glob('*.replace.json'))
            for entry in folder.glob('*.romdeck-backup-*'):
                info=_regular(entry)
                if not info: continue
                found+=1
                items.append({'kind':'game','path':entry,'label':entry.name.split('.romdeck-backup-')[0],
                              'bytes':info.st_size,'mtime_ns':info.st_mtime_ns,
                              'state':'protected' if pending else 'optional'})
                if found>=MAX_GAME_BACKUPS: break
    for name,kind in (('save-snapshots','saves'),('controller-backups','controllers')):
        count,size=_tree_bytes(base/name)
        if count: items.append({'kind':kind,'path':base/name,'label':name,'bytes':size,
                                'count':count,'mtime_ns':0,'state':'listed'})
    return items


def _removable(items: list[dict], include_games: bool) -> list[dict]:
    return [item for item in items if item['state']=='removable'
            or (include_games and item['state']=='optional')]


def _token(removable: list[dict], include_games: bool) -> str:
    payload=[[str(item['path']),item['bytes'],item['mtime_ns']] for item in removable]
    return hashlib.sha256(json.dumps([bool(include_games),sorted(payload)],separators=(',',':'))
                          .encode()).hexdigest()[:32]


def preview(base: Path, install_root: str = '', include_games: bool = False) -> dict:
    items=inventory(base,install_root)
    removable=_removable(items,include_games)
    summary: dict[str,dict]={}
    for item in items:
        key=f"{item['kind']}:{item['state']}"
        entry=summary.setdefault(key,{'kind':item['kind'],'state':item['state'],'count':0,'bytes':0})
        entry['count']+=int(item.get('count') or 1);entry['bytes']+=item['bytes']
    return {'include_games':bool(include_games),'total_bytes':sum(item['bytes'] for item in items),
            'removable_count':len(removable),'removable_bytes':sum(item['bytes'] for item in removable),
            'summary':list(summary.values()),
            'games':[{'label':item['label'],'bytes':item['bytes'],'state':item['state']}
                     for item in items if item['kind']=='game'][:12],
            'preview_token':_token(removable,include_games) if removable else ''}


def clean(base: Path, install_root: str, preview_token: str, include_games: bool = False) -> dict:
    if not isinstance(preview_token,str) or not re.fullmatch(r'[0-9a-f]{32}',preview_token):
        raise ValueError('Confirmation invalide : mesurez à nouveau les copies de sécurité')
    removable=_removable(inventory(base,install_root),include_games)
    if not removable or _token(removable,include_games)!=preview_token:
        raise ValueError('Les copies de sécurité ont changé depuis la mesure : mesurez à nouveau')
    removed=freed=0;skipped=[]
    for item in removable:
        path=Path(item['path']);info=_regular(path)
        if not info or info.st_mtime_ns!=item['mtime_ns'] or info.st_size!=item['bytes']:
            skipped.append(path.name);continue
        try: path.unlink()
        except OSError: skipped.append(path.name);continue
        removed+=1;freed+=info.st_size
    return {'ok':True,'removed':removed,'freed_bytes':freed,'skipped':skipped}
