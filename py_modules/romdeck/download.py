"""Opt-in HTTPS downloads from explicitly allowed hosts; no bypass or scraping.

This is not a torrent resolver. It accepts only user-authorized direct HTTPS files.
"""
from __future__ import annotations
import hashlib
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import time
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler
from urllib.error import HTTPError
from .systems import SYSTEMS
from .publish import publish
from .progress import transfer_detail
# Same name as urllib's: tests patch download.build_opener.
from .netconnect import opener as build_opener

BLOCK_MAX = 128 * 1024**3
CHUNK = 1024*1024
TRUSTED_REDIRECT_HOSTS = {
    # GitHub release assets always leave github.com for this dedicated CDN.
    # Keep the transition exact: no wildcard and no generic githubusercontent host.
    "github.com": ("release-assets.githubusercontent.com",),
}


class IncompleteDownload(IOError):
    """The server closed the transfer before the announced size."""


# A source that stalls (test machine, 17/11/2026: LoLROMs at 137 KiB/s, then nothing for 30 s)
# failed the whole job at the first timeout. Transient network errors now resume from
# the .part file a few times; anything else (space, checksum, target) still fails at once.
RETRY_DELAYS = (3, 10, 20)
# Seconds without a byte before a read gives up (and is retried from the .part).
READ_TIMEOUT = 30


def _transient(error: BaseException) -> bool:
    import http.client
    from urllib.error import URLError
    if isinstance(error, HTTPError):
        return error.code in (502, 503, 504)
    if isinstance(error, (TimeoutError, ConnectionError, IncompleteDownload,
                          http.client.IncompleteRead)):
        return True
    if isinstance(error, URLError) and not isinstance(error, HTTPError):
        return isinstance(error.reason, (TimeoutError, ConnectionError, OSError))
    return False


def allowed_host(host: str, domains: list[str]) -> bool:
    return any(host.lower() == d.lower().strip('.') for d in domains)


def check_url(url: str, domains: list[str]):
    p=urlsplit(url)
    if p.scheme!='https' or not p.hostname or p.username or p.password:
        raise ValueError('Only HTTPS direct URLs without embedded credentials are allowed')
    if not allowed_host(p.hostname,domains):
        raise ValueError('Download domain is not in safe_remote_domains')

class SafeRedirects(HTTPRedirectHandler):
    def __init__(self, domains): self.domains=domains
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        check_url(newurl,self.domains)
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def download_file(url: str, dest: Path, domains: list[str], expected_sha256='',
                  cancel=None, progress=None):
    check_url(url,domains)
    origin=(urlsplit(url).hostname or "").lower()
    effective_domains=list(domains)
    for host in TRUSTED_REDIRECT_HOSTS.get(origin,()):
        if host not in effective_domains: effective_domains.append(host)
    dest=Path(dest)
    if not dest.parent.is_dir(): raise ValueError('Download directory does not exist')
    if dest.is_symlink(): raise ValueError('Symlink destination forbidden')
    lock=dest.with_name(dest.name+'.romdeck-download.lock')
    if lock.is_symlink(): raise ValueError('Symlink lock forbidden')
    fd=os.open(lock,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        while True:
            if cancel is not None and cancel.is_set(): raise InterruptedError('Download cancelled')
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if cancel is not None: cancel.wait(.1)
                else: time.sleep(.1)
        if progress:
            # Shown until the first bytes arrive: a host that never answers no longer
            # leaves the previous step's label (« Configuration du profil… ») on screen (test machine, 16/11:
            # LoLROMs never answered a PS1 game request for 30 s).
            progress(1,'download',0,f'Connexion à {origin} · {dest.name}')
        for attempt in range(len(RETRY_DELAYS)+1):
            try:
                try:
                    result=_download_file(url,dest,effective_domains,expected_sha256,cancel,progress)
                except ResumeMismatch:
                    # The remote file changed: the kept bytes are useless, start over at once.
                    dest.with_name(dest.name+'.part').unlink(missing_ok=True)
                    dest.with_name(dest.name+'.part.json').unlink(missing_ok=True)
                    if progress: progress(5,'download',0,'Fichier distant modifié depuis la pause · téléchargement repris depuis le début')
                    result=_download_file(url,dest,effective_domains,expected_sha256,cancel,progress)
                # Lot 14: the empty lock stayed next to every finished download. It is removed
                # while held; a download waiting on it then finds the file in place, and one
                # that creates a new lock finds it too: neither writes anything.
                try: lock.unlink()
                except OSError: pass
                return result
            except Exception as error:
                if attempt>=len(RETRY_DELAYS) or not _transient(error): raise
                delay=RETRY_DELAYS[attempt]
                if progress:
                    progress(5,'download',0,f'Connexion interrompue · reprise {attempt+1}/{len(RETRY_DELAYS)} dans {delay} s')
                if cancel is not None:
                    if cancel.wait(delay): raise InterruptedError('Download paused; staging retained')
                else:
                    time.sleep(delay)
    finally:
        os.close(fd)


RESUME_OVERLAP = 64*1024


class ResumeMismatch(ValueError):
    """The server's bytes before the cut point differ from the kept .part."""


def _read_exactly(response, count: int) -> bytes:
    data=b''
    while len(data)<count:
        chunk=response.read(count-len(data))
        if not chunk: raise IncompleteDownload('Incomplete server response')
        data+=chunk
    return data


def _download_file(url: str, dest: Path, domains: list[str], expected_sha256='',
                   cancel=None, progress=None):
    part=dest.with_name(dest.name+'.part')
    marker=dest.with_name(dest.name+'.part.json')
    if part.is_symlink() or marker.is_symlink(): raise ValueError('Symlink staging forbidden')
    expected_sha256=expected_sha256.strip().lower()
    if expected_sha256 and not re.fullmatch(r'[a-f0-9]{64}',expected_sha256):
        raise ValueError('Invalid expected SHA-256')
    previous={}
    if marker.exists():
        try: previous=json.loads(marker.read_text())
        except (ValueError,OSError): pass
    part_size=part.stat().st_size if part.exists() else 0
    recorded_size=previous.get('size') if isinstance(previous.get('size'),int) else 0
    same_request=part.exists() and previous.get('url')==url and previous.get('sha256')==expected_sha256
    # Without a SHA-256 or an ETag (LoLROMs behind Cloudflare sends neither, 17/11/2026),
    # resume only when the total size was recorded, and prove the cut point: the bytes just
    # before it are fetched again and must equal the end of the .part.
    weak=not expected_sha256 and not previous.get('etag')
    # A .part.json written before alpha.197 has no size: the overlap check alone decides,
    # and the size is recorded from this response on.
    # A complete weak .part (restart during the final check) is proven the same way: only
    # the overlap is fetched again, then nothing more (lot 13, test machine: 872 MiB fetched again).
    resume=(part_size if same_request and (not weak or 0<part_size<=recorded_size
                                            or ('size' not in previous and part_size>0)) else 0)
    if resume<0 or resume>BLOCK_MAX: resume=0
    if resume and expected_sha256 and recorded_size and part_size>=recorded_size:
        # Lot 13 (19/11/2026): the backend restarted while the SHA-256 of a complete .part
        # was computed. Asking for bytes past the end got HTTP 416 and the job failed on every
        # retry. A complete .part is checked here; a wrong one is fetched again from zero.
        if part_size==recorded_size and not dest.exists() and _sha256(part,cancel)==expected_sha256:
            return _finish(part,marker,dest,expected_sha256,part_size,progress)
        part.unlink(missing_ok=True);marker.unlink(missing_ok=True)
        resume=0
    if dest.exists():
        if expected_sha256 and _sha256(dest,cancel)==expected_sha256:
            return {'path':str(dest),'sha256':expected_sha256,'bytes':dest.stat().st_size,'status':'already-present'}
        raise FileExistsError('Download target exists; will not overwrite')
    overlap=min(RESUME_OVERLAP,resume) if resume and weak else 0
    headers={'User-Agent':'ROMDeck/0.10','Accept':'application/octet-stream'}
    if resume:
        headers['Range']=f'bytes={resume-overlap}-'
        if previous.get('etag'): headers['If-Range']=previous['etag']
    opener=build_opener(SafeRedirects(domains))
    try:
        response=opener.open(Request(url,headers=headers),timeout=READ_TIMEOUT)
    except HTTPError as error:
        if error.code!=416 or not resume: raise
        # The kept .part reaches past the server's file: it cannot be a prefix of it.
        error.close()
        part.unlink(missing_ok=True);marker.unlink(missing_ok=True)
        raise ResumeMismatch('Kept partial download is longer than the remote file') from None
    with response:
        check_url(response.geturl(),domains)
        code=getattr(response,'status',200)
        if code==206 and not resume:
            raise ValueError('Unexpected partial response without a valid resume request')
        if code==206:
            content_range=response.headers.get('Content-Range','')
            match=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',content_range)
            if not match or int(match.group(1))!=resume-overlap:
                raise ValueError('Invalid Content-Range for resume')
            range_end,total_size=map(int,match.group(2,3))
            if range_end<resume-1 or total_size<=range_end or total_size>BLOCK_MAX:
                raise ValueError('Invalid Content-Range bounds for resume')
            prior_etag=previous.get('etag','')
            response_etag=response.headers.get('ETag','')
            if prior_etag and response_etag and prior_etag!=response_etag:
                raise ValueError('Remote file validator changed during resume')
            if overlap:
                fresh=_read_exactly(response,overlap)
                with part.open('rb') as stored:
                    stored.seek(resume-overlap);kept=stored.read(overlap)
                if (recorded_size and total_size!=recorded_size) or total_size<resume or fresh!=kept:
                    raise ResumeMismatch('Remote file differs from the kept partial download')
        else:
            # 25/12/2026: a host that ignores Range answers 200 with the whole file; the overlap asked for is
            # not part of it, so it no longer shortens the expected size (the complete file was taken as cut).
            resume=0;overlap=0
        length=response.headers.get('Content-Length')
        total=resume-overlap+int(length) if length and length.isdigit() else 0
        if code==206:
            if length and int(length)!=range_end-(resume-overlap)+1:
                raise ValueError('Content-Length does not match resumed range')
            if total and total!=total_size:
                raise ValueError('Resumed response size does not match Content-Range')
            total=total_size
        if total>BLOCK_MAX:
            raise ValueError('Download exceeds configured size limit')
        if total and shutil.disk_usage(dest.parent).free<total-resume+16*1024*1024:
            raise OSError('Insufficient free space')
        etag=response.headers.get('ETag','')[:200]
        _write_marker(marker,{'url':url,'sha256':expected_sha256,'etag':etag,'size':total})
        mode='ab' if resume else 'wb'
        written=resume
        transfer_started=time.monotonic()
        transfer_initial=resume
        with part.open(mode) as out:
            while chunk:=response.read(CHUNK):
                if cancel is not None and cancel.is_set():
                    raise InterruptedError('Download paused; staging retained')
                out.write(chunk); written+=len(chunk)
                if written>BLOCK_MAX: raise ValueError('Download exceeds size limit')
                if progress:
                    pct= min(90,written/total*90) if total else 5
                    progress(pct,'download',min(100,written/total*100) if total else 0,
                             transfer_detail(written,total,time.monotonic()-transfer_started,
                                             transfer_initial))
            out.flush(); os.fsync(out.fileno())
        if total and written!=total: raise IncompleteDownload('Incomplete server response')
    if not dest.parent.is_dir(): raise FileNotFoundError('Download directory removed during transfer')
    if progress: progress(92,'verify',20,'Vérification du fichier téléchargé')
    digest=_sha256(part,cancel)
    if expected_sha256 and digest!=expected_sha256:
        part.unlink(missing_ok=True);marker.unlink(missing_ok=True)
        raise ValueError('SHA-256 mismatch; discarded untrusted bytes')
    return _finish(part,marker,dest,digest,written,progress)


def _finish(part:Path,marker:Path,dest:Path,digest:str,size:int,progress=None):
    if dest.exists(): raise FileExistsError('Download target appeared during transfer')
    # Lot 13: the folder removed during the transfer (writes go on into the open, deleted
    # .part) ended in a bare « No such file or directory » for the .part. Nothing is recreated.
    if not dest.parent.is_dir(): raise FileNotFoundError('Download directory removed during transfer')
    publish(part,dest)
    marker.unlink(missing_ok=True)
    if progress: progress(100,'complete',100,'Téléchargement vérifié')
    return {'path':str(dest),'sha256':digest,'bytes':size,'status':'downloaded'}


def _write_marker(path:Path,payload:dict):
    tmp=path.with_name(path.name+'.tmp')
    if tmp.is_symlink(): raise ValueError('Symlink marker temporary file forbidden')
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as stream:
        json.dump(payload,stream)
        stream.flush();os.fsync(stream.fileno())
    os.replace(tmp,path)


def _sha256(path:Path,cancel=None):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(CHUNK):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Verification interrupted')
            h.update(chunk)
    return h.hexdigest()
