"""Find a moved ROM by its recorded SHA-256 (or, above the scan hash limit, its weak
identity: size, first and last MiB) and relink it on explicit confirmation.

Read-only search inside the allowed roots only (ROM roots + install root). Nothing
is moved, copied, renamed or deleted: confirming only points the existing library
entry at the identical file that was found. Bounded in files visited and time.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import time

from .database import Database
from .installer import within
from .scanner import SKIP_DIRS, rom_sha256, weak_identity

MAX_FILES = 200_000
MAX_SECONDS = 20.0
MAX_CANDIDATES = 8


def _row(db: Database, rom_id: str):
    rows=db.query('SELECT id,path,title,system,size,sha256,weak_id,present,uninstalled_at,excluded_at FROM roms WHERE id=?',(rom_id,))
    return rows[0] if rows else None


def _roots(roots) -> list[Path]:
    result=[]
    for value in list(roots or ())[:32]:
        if not isinstance(value,str) or not value or '\x00' in value: continue
        try: path=Path(value).expanduser().resolve(strict=True)
        except OSError: continue
        if path.is_dir() and not any(within(path,item) for item in result):
            result=[item for item in result if not within(item,path)]+[path]
    return result


def _token(row: dict, path: str, root: str) -> str:
    payload={key:row.get(key) for key in ('id','path','sha256','weak_id','size','present')}
    payload.update(candidate=path,root=root)
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _same_size_files(roots: list[Path], size: int, deadline: float, state: dict | None = None):
    visited=0
    for root in roots:
        for current,dirs,files in os.walk(root,followlinks=False):
            dirs[:]=[name for name in dirs if name not in SKIP_DIRS and not name.startswith('.romdeck')]
            for name in files:
                visited+=1
                if visited>MAX_FILES or time.monotonic()>deadline:
                    if state is not None: state['truncated']=True
                    return
                path=Path(current)/name
                try: info=path.lstat()
                except OSError: continue
                if stat.S_ISREG(info.st_mode) and info.st_size==size:
                    yield root,path


def _identity(row: dict):
    """(kind, value): the full SHA-256 when recorded, else the weak identity (B-02)."""
    digest=str(row.get('sha256') or '')
    if len(digest)==64: return 'sha256',digest
    weak=str(row.get('weak_id') or '')
    return ('weak',weak) if weak.startswith('w1:') else ('',None)


def _matches(path: Path, row: dict, kind: str, value: str) -> bool:
    weak=str(row.get('weak_id') or '')
    # A recorded weak identity rejects most same-size files after reading 2 MiB.
    if weak.startswith('w1:') and weak_identity(path)!=weak: return False
    return kind=='weak' or rom_sha256(path)==value


def preview(db: Database, rom_id: str, roots) -> dict:
    row=_row(db,rom_id)
    if not row: return {'allowed':False,'reason':'ROM inconnue','candidates':[]}
    base={'rom_id':row['id'],'title':row['title'],'candidates':[],'allowed':False}
    if row.get('present'):
        return {**base,'reason':'Le fichier de ce jeu est présent ; rien à retrouver'}
    if row.get('excluded_at'):
        return {**base,'reason':'Ce fichier existe encore mais n’est plus reconnu comme un jeu (fichier de données ou format ambigu) : rien à retrouver'}
    if row.get('uninstalled_at'):
        return {**base,'reason':'Ce jeu a été désinstallé par ROMDeck : le réinstaller plutôt que relier un autre fichier'}
    kind,digest=_identity(row)
    if not kind:
        return {**base,'reason':'Aucune empreinte enregistrée (SHA-256 ou identité partielle) : relancer un scan du dossier d’origine si le fichier y revient'}
    allowed=_roots(roots)
    if not allowed:
        return {**base,'reason':'Aucun dossier ROM ou d’installation accessible n’est configuré'}
    deadline=time.monotonic()+MAX_SECONDS
    taken={item['path'] for item in db.query('SELECT path FROM roms WHERE id<>?',(rom_id,))}
    candidates=[];truncated=False;walk={'truncated':False}
    for root,path in _same_size_files(allowed,int(row['size'] or 0),deadline,walk):
        if str(path) in taken: continue
        try:
            if not _matches(path,row,kind,digest): continue
        except OSError:
            continue
        candidates.append({'path':str(path),'root':str(root),'name':path.name,
                           'folder':str(path.parent),'token':_token(row,str(path),str(root)),
                           'identity':'full' if kind=='sha256' else 'partial'})
        if len(candidates)>=MAX_CANDIDATES: truncated=True;break
    if walk['truncated'] or time.monotonic()>deadline: truncated=True
    return {**base,'candidates':candidates,'allowed':bool(candidates),'searched_roots':len(allowed),
            'truncated':truncated,'identity':'full' if kind=='sha256' else 'partial',
            'note':'' if kind=='sha256' else 'Fichier trop gros pour une empreinte complète : reconnu par sa taille, son début et sa fin',
            'reason':'' if candidates else ('Recherche interrompue avant la fin : affiner les dossiers configurés'
                                            if truncated else ('Aucun fichier identique (même SHA-256) dans les dossiers autorisés'
                                                               if kind=='sha256' else 'Aucun fichier de même taille, début et fin dans les dossiers autorisés'))}


def relink(db: Database, rom_id: str, token: str, roots) -> dict:
    row=_row(db,rom_id)
    if not row: raise ValueError('ROM inconnue')
    if row.get('present'): raise ValueError('Le fichier de ce jeu est déjà présent')
    if row.get('uninstalled_at'): raise ValueError('Ce jeu a été désinstallé par ROMDeck')
    if not isinstance(token,str) or len(token)!=64: raise ValueError('Confirmation invalide')
    # code review, 25/11/2026: one deadline for every root, as in preview (it restarted for each of up to 32 roots).
    deadline=time.monotonic()+MAX_SECONDS
    for root in _roots(roots):
        if time.monotonic()>deadline: break
        # Re-derive the candidate from the token instead of trusting a client path.
        for _,path in _same_size_files([root],int(row['size'] or 0),deadline):
            if _token(row,str(path),str(root))!=token: continue
            info=path.lstat()
            if not stat.S_ISREG(info.st_mode) or not within(path.resolve(strict=True),root):
                raise ValueError('Le fichier trouvé n’est plus un fichier régulier du dossier autorisé')
            kind,value=_identity(row)
            if not kind or not _matches(path,row,kind,value):
                raise ValueError('Le fichier a changé depuis la recherche ; relancer la recherche')
            with db.transaction() as conn:
                if conn.execute('SELECT 1 FROM roms WHERE path=? AND id<>?',(str(path),rom_id)).fetchone():
                    raise ValueError('Ce fichier est déjà associé à un autre jeu')
                changed=conn.execute('''UPDATE roms SET path=?,root=?,mtime_ns=?,present=1
                  WHERE id=? AND present=0 AND path=?''',
                  (str(path),str(root),info.st_mtime_ns,rom_id,row['path'])).rowcount
            if not changed: raise ValueError('La bibliothèque a changé ; relancer la recherche')
            return {'ok':True,'rom_id':rom_id,'path':str(path)}
    if time.monotonic()>deadline: raise ValueError('Recherche interrompue avant la fin : relancer la recherche')
    raise ValueError('Fichier proposé introuvable ; relancer la recherche')
