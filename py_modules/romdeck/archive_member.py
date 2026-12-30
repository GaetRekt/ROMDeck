"""System files that only exist inside an official archive (GameSourceHub 0.1.348).

`capsimg.so`, the SPS IPF library PUAE needs, is published as an `archiveMemberReference`:
the official release ZIP (address, size, SHA-256), then per system and architecture the
member path, size, SHA-256 and install name. It is not a direct
file: ROMDeck downloads the archive, checks it, extracts that one member, checks it
again and places it in the BIOS folder. Nothing is overwritten.
"""
from __future__ import annotations
import hashlib
import os
import platform
import re
import time
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from .download import download_file
from .publish import publish
from .scanner import sha256_file

ALLOWED_HOSTS = ('github.com',)
MAX_ARCHIVE = 64*1024*1024
MAX_MEMBER = 16*1024*1024
SHA256 = re.compile(r'[0-9a-f]{64}')
INSTALL_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}')
ARCHITECTURES = {'x86_64':'x86_64','amd64':'x86_64','aarch64':'aarch64','arm64':'aarch64'}


def host_architecture() -> str:
    return ARCHITECTURES.get(platform.machine().lower(),'')


def reference_for_host(item: dict, architecture: str = '') -> dict | None:
    """The member for this machine (Linux), every field checked; None otherwise."""
    if not isinstance(item,dict): return None
    reference=item.get('archiveMemberReference')
    if not isinstance(reference,dict) or reference.get('contractVersion')!=1: return None
    url=str(reference.get('archiveUrl') or '');parsed=urlsplit(url)
    archive_sha=str(reference.get('archiveSha256') or '').lower()
    try: archive_size=int(reference.get('archiveSizeBytes') or 0)
    except (TypeError,ValueError): return None
    if (parsed.scheme!='https' or (parsed.hostname or '').lower() not in ALLOWED_HOSTS
            or parsed.username or parsed.password or not SHA256.fullmatch(archive_sha)
            or not 0<archive_size<=MAX_ARCHIVE):
        return None
    architecture=architecture or host_architecture()
    for member in (reference.get('members') if isinstance(reference.get('members'),list) else [])[:16]:
        if not isinstance(member,dict) or member.get('os')!='linux' or member.get('architecture')!=architecture:
            continue
        path=PurePosixPath(str(member.get('memberPath') or ''))
        name=str(member.get('installFileName') or '')
        sha=str(member.get('sha256') or '').lower();magic=str(member.get('magic') or '').lower()
        try: size=int(member.get('sizeBytes') or 0)
        except (TypeError,ValueError): return None
        if (path.is_absolute() or '..' in path.parts or not path.parts or not INSTALL_NAME.fullmatch(name)
                or name!=str(item.get('expectedPath') or '') or not SHA256.fullmatch(sha)
                or not 0<size<=MAX_MEMBER or not re.fullmatch(r'[0-9a-f]{2,16}',magic)):
            return None
        return {'archive_url':url,'archive_sha256':archive_sha,'archive_size':archive_size,
                'member_path':str(path),'install_name':name,'size':size,'sha256':sha,'magic':magic,
                'version':str(reference.get('libraryVersion') or '')[:40],
                'licence':str(reference.get('licence') or '')[:300],
                'licence_url':str(reference.get('licenceUrl') or '')[:300],
                'repository':str(reference.get('repository') or '')[:120],
                'release':str(reference.get('releaseTag') or '')[:40]}
    return None


def _bios_root(bios_roots) -> Path | None:
    for value in list(bios_roots or ())[:16]:
        if not isinstance(value,str) or not value: continue
        try: root=Path(value).expanduser().resolve(strict=True)
        except (OSError,RuntimeError): continue
        if root.is_dir(): return root
    return None


def _token(value: dict) -> str:
    keys=('requirement_id','archive_url','archive_sha256','archive_size','member_path','install_name',
          'size','sha256','target')
    return hashlib.sha256(repr([value.get(key) for key in keys]).encode()).hexdigest()


def plan(item: dict, requirement_id: str, bios_roots, architecture: str = '') -> dict | None:
    """None when the item has no usable archive member for this machine."""
    reference=reference_for_host(item,architecture)
    if reference is None: return None
    blockers=[]
    if str(item.get('redistribution') or '').lower()!='allowed':
        blockers.append('GameSourceHub ne déclare pas ce fichier redistribuable')
    if str(item.get('expectedPathBase') or '')!='emulator_system_directory':
        blockers.append('Destination du fichier non prise en charge')
    root=_bios_root(bios_roots)
    target=root/reference['install_name'] if root is not None else None
    if target is None: blockers.append('Aucun dossier BIOS configuré')
    already=False
    if target is not None and (target.exists() or target.is_symlink()):
        try: already=(target.is_file() and not target.is_symlink() and target.stat().st_size==reference['size']
                      and sha256_file(target)==reference['sha256'])
        except OSError: already=False
        blockers.append('Ce fichier exact est déjà installé' if already
                        else 'Un fichier différent existe déjà ; aucun écrasement automatique')
    result={'allowed':not blockers,'blockers':blockers,'requirement_id':requirement_id,
            'title':str(item.get('title') or '')[:300],'system':str(item.get('platform') or '')[:96],
            'emulator':str(item.get('emulator') or '')[:96],
            'content_type':str(item.get('contentType') or '')[:32],
            'source_id':str(item.get('sourceId') or '')[:96],'version':reference['version'],
            'filename':reference['install_name'],'size':reference['size'],'sha256':reference['sha256'],
            'target':str(target) if target is not None else '','already_installed':already,
            'preparation_mode':'archive_member','archive_member':reference['member_path'],
            'archive_source':f"{reference['repository']} {reference['release']}".strip(),
            'licence':reference['licence'],'licence_url':reference['licence_url'],
            '_reference':reference}
    result['preview_token']=_token({**result,**reference}) if result['allowed'] else ''
    return result


def public(value: dict) -> dict:
    return {key:item for key,item in value.items() if not key.startswith('_')}


def install(db, current: dict, preview_token: str, download_root: Path, cancel=None, progress=None) -> dict:
    reference=current['_reference']
    if not current['allowed'] or not preview_token or preview_token!=current['preview_token']:
        raise ValueError('Aperçu périmé ; vérifier à nouveau avant installation')
    target=Path(current['target'])
    if target.exists() or target.is_symlink():
        raise FileExistsError('Un fichier existe déjà ; aucun écrasement automatique')
    storage=Path(download_root)/hashlib.sha256(current['requirement_id'].encode()).hexdigest()[:24]
    storage.mkdir(parents=True,exist_ok=True)
    archive=storage/'archive.zip'
    downloaded=download_file(reference['archive_url'],archive,list(ALLOWED_HOSTS),
                             reference['archive_sha256'],cancel,progress)
    if Path(downloaded['path']).stat().st_size!=reference['archive_size']:
        raise ValueError('La taille de l’archive ne correspond pas au manifeste')
    staging=target.with_name('.'+target.name+'.romdeck-installing')
    if staging.exists() or staging.is_symlink(): raise FileExistsError('Un staging existe déjà')
    try:
        with zipfile.ZipFile(downloaded['path']) as bundle:
            info=bundle.getinfo(reference['member_path'])
            if (info.is_dir() or info.file_size!=reference['size']
                    or (info.external_attr>>16)&0o170000==0o120000):
                raise ValueError('Membre d’archive inattendu')
            digest=hashlib.sha256();written=0
            with bundle.open(info) as reader, staging.open('xb') as writer:
                while chunk:=reader.read(1024*1024):
                    if cancel is not None and cancel.is_set(): raise InterruptedError('Installation annulée')
                    written+=len(chunk)
                    if written>reference['size']: raise ValueError('Membre d’archive trop grand')
                    digest.update(chunk);writer.write(chunk)
                writer.flush();os.fsync(writer.fileno())
        with staging.open('rb') as reader: head=reader.read(len(reference['magic'])//2).hex()
        if written!=reference['size'] or digest.hexdigest()!=reference['sha256'] or head!=reference['magic']:
            raise ValueError('Le fichier extrait ne correspond pas au manifeste')
        try: os.chmod(staging,0o644)
        except PermissionError: pass   # exFAT and FAT: the mount sets the rights, not the file
        publish(staging,target)
    except KeyError as error:
        raise ValueError('Membre absent de l’archive officielle') from error
    finally:
        staging.unlink(missing_ok=True)
    with db.transaction() as connection:
        connection.execute('''INSERT INTO system_assets(requirement_id,source_id,system,emulator,
          content_type,version,target_path,sha256,size,installed_at,verified,verification_source)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
          ON CONFLICT(requirement_id) DO UPDATE SET source_id=excluded.source_id,
          system=excluded.system,emulator=excluded.emulator,content_type=excluded.content_type,
          version=excluded.version,target_path=excluded.target_path,sha256=excluded.sha256,
          size=excluded.size,installed_at=excluded.installed_at,verified=excluded.verified,
          verification_source=excluded.verification_source''',
          (current['requirement_id'],current['source_id'],current['system'],current['emulator'],
           current['content_type'],current['version'],str(target),reference['sha256'],reference['size'],
           time.time(),0,'gamesourcehub-archive-member-hash-matched'))
    if progress: progress(100,'complete',100,'Fichier extrait de l’archive officielle et vérifié')
    return {'ok':True,'state':'installed','requirement_id':current['requirement_id'],'target':str(target),
            'sha256':reference['sha256'],'size':reference['size'],'archive_member':reference['member_path']}
