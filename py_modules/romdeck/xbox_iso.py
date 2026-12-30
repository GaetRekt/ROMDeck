"""Xbox disc images for xemu: a Redump dump keeps the DVD video partition in front of the
game partition, and xemu 0.8 only reads the game partition (XISO). test machine, 17/11/2026:
« 007 - Agent Under Fire (USA).iso » (Redump, 7 825 162 240 bytes) left xemu on a black
screen while the xemu dashboard booted with the same MCPX, flash and disk."""
from __future__ import annotations

import ctypes
import ctypes.util
import errno
import os
import shutil
from pathlib import Path

from .publish import publish

XDVDFS_MAGIC = b'MICROSOFT*XBOX*MEDIA'
SECTOR = 2048
VOLUME_DESCRIPTOR = 32*SECTOR          # 0x10000, relative to the game partition
REDUMP_GAME_OFFSET = 0x18300000         # sector 198144, start of the game partition
CHUNK = 64*1024*1024


def _magic_at(stream, partition: int) -> bool:
    stream.seek(partition+VOLUME_DESCRIPTOR)
    head=stream.read(SECTOR)
    return len(head)==SECTOR and head[:20]==XDVDFS_MAGIC and head[0x7EC:0x7EC+20]==XDVDFS_MAGIC


def layout(path: Path) -> str:
    """'xiso', 'redump' or '' (unknown) for one disc image, read from two sectors only."""
    try:
        path=Path(path)
        if path.is_symlink() or not path.is_file(): return ''
        with path.open('rb') as stream:
            if _magic_at(stream,0): return 'xiso'
            if path.stat().st_size>REDUMP_GAME_OFFSET+VOLUME_DESCRIPTOR and _magic_at(stream,REDUMP_GAME_OFFSET):
                return 'redump'
    except OSError:
        return ''
    return ''


def extract_game_partition(source: Path, target: Path, cancel=None, progress=None) -> Path:
    """Write the game partition of a Redump image to ``target`` (new file, never replaced)."""
    source=Path(source);target=Path(target)
    if layout(source)!='redump': raise ValueError('Image Xbox non reconnue au format Redump')
    if target.exists() or target.is_symlink(): raise FileExistsError('Une image XISO existe déjà à cet endroit')
    size=source.stat().st_size-REDUMP_GAME_OFFSET
    target.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(target.parent).free<size+256*1024*1024:
        raise OSError('Espace disque insuffisant pour extraire la partition de jeu Xbox')
    staging=target.with_name(target.name+'.romdeck-xiso')
    if staging.exists() or staging.is_symlink(): staging.unlink()
    try:
        with source.open('rb') as reader, staging.open('xb') as writer:
            done=0
            while done<size:
                if cancel is not None and cancel.is_set(): raise InterruptedError('Conversion XISO annulée')
                count=min(CHUNK,size-done)
                try:
                    copied=os.copy_file_range(reader.fileno(),writer.fileno(),count,
                                              REDUMP_GAME_OFFSET+done,done)
                except OSError:
                    reader.seek(REDUMP_GAME_OFFSET+done);data=reader.read(count)
                    writer.seek(done);writer.write(data);copied=len(data)
                if copied<=0: raise OSError('Lecture interrompue de l’image Xbox')
                done+=copied
                if progress: progress(int(done*100/size),'convert',int(done*100/size),'Écriture de la partition de jeu Xbox (XISO)')
            writer.flush();os.fsync(writer.fileno())
        if staging.stat().st_size!=size or layout(staging)!='xiso':
            raise ValueError('La partition de jeu extraite n’est pas un XISO valide')
        publish(staging,target)
    finally:
        staging.unlink(missing_ok=True)
    return target


FALLOC_FL_COLLAPSE_RANGE = 0x08
COLLAPSE_FILESYSTEMS = ('ext4','xfs')


def filesystem_type(path: Path) -> str:
    """Filesystem of the mount holding ``path`` (longest mount point in /proc/self/mounts)."""
    try:
        target=str(Path(path).resolve())
        best=('','')
        with open('/proc/self/mounts',encoding='utf-8') as mounts:
            for line in mounts:
                fields=line.split()
                if len(fields)<3: continue
                point=fields[1].replace('\\040',' ')
                if (target==point or target.startswith(point.rstrip('/')+'/')) and len(point)>len(best[0]):
                    best=(point,fields[2])
        return best[1]
    except OSError:
        return ''


def collapse_video_partition(path: Path) -> bool:
    """Drop the DVD video partition of a Redump image in place: the file becomes its XISO
    without writing a second copy (ext4/XFS FALLOC_FL_COLLAPSE_RANGE, 0x18300000 is a multiple
    of their block size). Returns False, leaving the file untouched, when the filesystem
    refuses or the file is shared with another link (a kept download)."""
    path=Path(path)
    if layout(path)!='redump' or path.is_symlink(): return False
    info=path.stat()
    if info.st_nlink>1 or REDUMP_GAME_OFFSET%max(4096,info.st_blksize or 4096): return False
    libc=ctypes.CDLL(ctypes.util.find_library('c') or 'libc.so.6',use_errno=True)
    libc.fallocate.argtypes=(ctypes.c_int,ctypes.c_int,ctypes.c_longlong,ctypes.c_longlong)
    fd=os.open(path,os.O_RDWR|os.O_NOFOLLOW)
    try:
        if libc.fallocate(fd,FALLOC_FL_COLLAPSE_RANGE,0,REDUMP_GAME_OFFSET)!=0:
            code=ctypes.get_errno()
            if code in (errno.EOPNOTSUPP,errno.EINVAL,errno.ENOSYS,errno.EPERM): return False
            raise OSError(code,os.strerror(code))
        os.fsync(fd)
    finally:
        os.close(fd)
    if layout(path)!='xiso' or path.stat().st_size!=info.st_size-REDUMP_GAME_OFFSET:
        raise ValueError('La partition de jeu extraite n’est pas un XISO valide')
    return True
