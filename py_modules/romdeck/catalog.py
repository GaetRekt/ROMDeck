"""Optional GameSourceHub/ROMDeck catalog bridge; metadata is never executable."""
from __future__ import annotations
import hashlib
import json
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .netconnect import opener as fast_opener
from urllib.error import HTTPError
from .database import Database

MAX_CATALOG_BYTES = 64 * 1024 * 1024

class HTTPSOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != 'https':
            raise ValueError('Redirect to non-HTTPS blocked')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def _safe_media_url(url):
    if not isinstance(url,str) or len(url)>2048: return ''
    p=urlsplit(url)
    return url if p.scheme=='https' and p.hostname and not p.username and not p.password else ''


def _string(value,limit=500):
    return str(value)[:limit] if value is not None else ''


def ingest(db: Database, obj: object, source_id='gamesourcehub'):
    """Accept games/entries/items/flat list. Repeated import is idempotent."""
    if isinstance(obj,dict):
        values=obj.get('games') or obj.get('items') or obj.get('entries') or []
    else: values=obj
    if not isinstance(values,list): raise ValueError('Catalog games must be an array')
    if len(values)>500_000: raise ValueError('Too many entries')
    n=0; releases=0
    with db.transaction() as con:
        for item in values:
            if not isinstance(item,dict): continue
            title=_string(item.get('title') or item.get('name'),300).strip()
            if not title: continue
            gid=_string(item.get('canonical_game_id') or item.get('game_id') or item.get('id'),160)
            if not gid:
                gid=hashlib.sha256((title.casefold()+'|'+_string(item.get('system') or item.get('platform'),50)).encode()).hexdigest()[:24]
            system=_string(item.get('system') or item.get('platform'),80)
            cover=_safe_media_url(item.get('cover_url') or item.get('cover') or item.get('image'))
            desc=_string(item.get('description'),1600)
            sid=_string(item.get('source_id') or source_id,100)
            md={k:item.get(k) for k in ('region','languages','release_date','developer','genre') if k in item}
            con.execute('''INSERT INTO catalog_games(id,title,system,cover_url,description,source_id,metadata_json,updated_at)
              VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
              title=excluded.title,system=excluded.system,cover_url=excluded.cover_url,
              description=excluded.description,source_id=excluded.source_id,
              metadata_json=excluded.metadata_json,updated_at=excluded.updated_at''',
              (gid,title,system,cover,desc,sid,json.dumps(md),time.time()))
            n+=1
            artifacts=item.get('releases') or item.get('artifacts') or []
            if not isinstance(artifacts,list): artifacts=[]
            for artifact in artifacts[:100]:
                if not isinstance(artifact,dict): continue
                kind=_string(artifact.get('kind') or artifact.get('type') or 'base',30).lower()
                if kind not in ('base','update','dlc','mod','patch'): continue
                asid=_string(artifact.get('source_id') or sid,100)
                rid=_string(artifact.get('release_id') or artifact.get('id'),200)
                if not rid:
                    rid=hashlib.sha256((gid+asid+kind+_string(artifact.get('version'))).encode()).hexdigest()
                url=_safe_media_url(artifact.get('url') or artifact.get('download_url'))
                sha=_string(artifact.get('sha256'),64).lower()
                if sha and (len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha)): sha=''
                sz=artifact.get('size')
                sz=sz if isinstance(sz,int) and 0<=sz<=2**63-1 else None
                con.execute('''INSERT INTO releases(id,game_id,source_id,kind,version,url,sha256,size,updated_at)
                  VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                  game_id=excluded.game_id,source_id=excluded.source_id,kind=excluded.kind,
                  version=excluded.version,url=excluded.url,sha256=excluded.sha256,size=excluded.size,
                  updated_at=excluded.updated_at''',
                  (rid,gid,asid,kind,_string(artifact.get('version'),100),url,sha,sz,time.time()))
                releases+=1
    return {'games':n,'releases':releases}


def fetch(db: Database, url: str, source_id='gamesourcehub', force=False, min_interval=3600):
    parsed=urlsplit(url)
    if parsed.scheme!='https' or not parsed.hostname:
        raise ValueError('HTTPS URL required')
    state=db.query('SELECT * FROM catalog_state WHERE source_id=?',(source_id,))
    old=state[0] if state else {}
    now=time.time()
    if not force and now-old.get('last_checked',0)<min_interval:
        return {'status':'cached','games':old.get('count',0)}
    headers={'Accept':'application/json','User-Agent':'ROMDeck/0.10'}
    if old.get('etag'): headers['If-None-Match']=old['etag']
    if old.get('last_modified'): headers['If-Modified-Since']=old['last_modified']
    request=Request(url,headers=headers)
    opener=fast_opener(HTTPSOnly())
    try:
        with opener.open(request,timeout=18) as response:
            if urlsplit(response.geturl()).scheme!='https': raise ValueError('Insecure response')
            data=response.read(MAX_CATALOG_BYTES+1)
            if len(data)>MAX_CATALOG_BYTES: raise ValueError('Catalog too large')
            etag=response.headers.get('ETag','')[:250]
            modified=response.headers.get('Last-Modified','')[:250]
    except HTTPError as ex:
        if ex.code==304:
            db.execute('''INSERT INTO catalog_state(source_id,last_checked,count) VALUES(?,?,?)
                  ON CONFLICT(source_id) DO UPDATE SET last_checked=excluded.last_checked''',
                  (source_id,now,old.get('count',0)))
            return {'status':'not-modified','games':old.get('count',0)}
        raise
    result=ingest(db,json.loads(data),source_id)
    db.execute('''INSERT INTO catalog_state(source_id,etag,last_modified,last_checked,last_success,count)
       VALUES(?,?,?,?,?,?) ON CONFLICT(source_id) DO UPDATE SET
       etag=excluded.etag,last_modified=excluded.last_modified,last_checked=excluded.last_checked,
       last_success=excluded.last_success,count=excluded.count''',
       (source_id,etag,modified,now,now,result['games']))
    return {'status':'updated',**result}


def release_candidates(db: Database, game_id: str, kind: str, installed_source_id: str):
    """No silent UPDATE/DLC fallback across sources: explicit pin is mandatory."""
    if kind not in ('base','update','dlc','patch','mod'): raise ValueError('Invalid release type')
    if kind!='base' and not installed_source_id:
        return []
    if kind=='base':
        return db.query('SELECT * FROM releases WHERE game_id=? AND kind=? ORDER BY source_id,version DESC',(game_id,kind))
    return db.query('SELECT * FROM releases WHERE game_id=? AND kind=? AND source_id=? ORDER BY version DESC',
        (game_id,kind,installed_source_id))
