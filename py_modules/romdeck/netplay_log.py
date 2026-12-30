"""RetroArch's own log for each network session, on the host and on the guest.

At a two-console session on 22/12/2026 (RetroArch netplay, port 55435) nobody could tell which console was player 1
and which player 2: the host wrote no log and the guest's single file was emptied at each join. Each RetroArch
network session now logs to a file of its own (``--verbose --log-file``) in ``launch-logs/netplay``, named
``<rom>-<YYYYmmdd-HHMMSS>-<host|join>.log``. Only the last ``SESSION_LOG_KEEP`` files are kept, and a kept file
larger than ``SESSION_LOG_MAX_BYTES`` keeps its end only.

``open_session_log`` runs inside the launcher (its source is copied there, like save_locations' snapshot code): it
must stay self-contained. ``parse_session_log`` reads such a log tolerantly: RetroArch's wording changes between
versions, so every pattern is a loose, case-insensitive search, and an unknown line is simply not an event.
"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

SESSION_LOG_KEEP=12
SESSION_LOG_MAX_BYTES=2*1024*1024
SESSION_LOG_NAME=re.compile(r'^(?P<rom>[0-9a-f]{32})-(?P<stamp>\d{8}-\d{6})-(?P<mode>host|join)(?:-(?P<n>[1-9]))?\.log$')
LEGACY_LOG_NAME=re.compile(r'^(?P<rom>[0-9a-f]{32})\.log$')
READ_BYTES=256*1024
LINES=30
EVENTS=24


def open_session_log(folder, rom_id, mode, keep=SESSION_LOG_KEEP, max_bytes=SESSION_LOG_MAX_BYTES, now=None):
    """A new, empty, private (0600) log file for this session, after the rotation; None when it cannot be made safely
    (a link in the way, an unexpected name). Never follows a symbolic link, never removes another kind of file."""
    import os, re, time
    from pathlib import Path
    if mode not in ('host','join') or not re.fullmatch(r'[0-9a-f]{32}',str(rom_id or '')):
        return None
    folder=Path(folder)
    owned=re.compile(r'^[0-9a-f]{32}(?:-\d{8}-\d{6}-(?:host|join)(?:-[1-9])?)?\.log$')
    try:
        if folder.parent.is_symlink() or folder.is_symlink(): return None
        folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        if folder.is_symlink() or not folder.is_dir(): return None
        folder=folder.resolve()
        logs=[]
        for item in folder.iterdir():
            if owned.match(item.name) and not item.is_symlink() and item.is_file():
                stat=item.stat(); logs.append((stat.st_mtime,item.name,item,stat.st_size))
        logs.sort()
        room=max(0,int(keep)-1)   # the new session's file is one of the kept ones
        for _,_,item,_ in logs[:max(0,len(logs)-room)]:
            try: item.unlink()
            except OSError: pass
        for _,_,item,size in logs[max(0,len(logs)-room):]:
            if size<=max_bytes: continue
            # the end of a large log: where RetroArch said why the session stopped
            try:
                with item.open('rb') as stream:
                    stream.seek(size-max_bytes); tail=stream.read(max_bytes)
                cut=tail.find(b'\n')
                if 0<=cut<len(tail)-1: tail=tail[cut+1:]
                spare=item.with_name('.'+item.name+'.part')
                fd=os.open(spare,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
                try: os.write(fd,tail)
                finally: os.close(fd)
                os.replace(spare,item)
            except OSError:
                pass
        stamp=time.strftime('%Y%m%d-%H%M%S',time.localtime(time.time() if now is None else now))
        for suffix in ('','-2','-3','-4','-5','-6','-7','-8','-9'):
            path=folder/f'{rom_id}-{stamp}-{mode}{suffix}.log'
            try:
                fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            except FileExistsError:
                continue
            try: os.fchmod(fd,0o600)
            finally: os.close(fd)
            return path
    except OSError:
        return None
    return None


def session_logs(folder, rom_id=''):
    """This game's session logs (every game's when ``rom_id`` is empty), oldest first: (started, path, rom, mode).
    The single file of the earlier versions (``<rom>.log``, guest only) counts as a join started at its last write."""
    folder=Path(folder)
    found=[]
    try:
        if folder.is_symlink() or not folder.is_dir(): return []
        for item in folder.iterdir():
            if item.is_symlink() or not item.is_file(): continue
            match=SESSION_LOG_NAME.match(item.name)
            if match:
                try: started=time.mktime(time.strptime(match['stamp'],'%Y%m%d-%H%M%S'))
                except (ValueError,OverflowError): continue
                found.append((started,int(match['n'] or 1),item,match['rom'],match['mode']))
                continue
            legacy=LEGACY_LOG_NAME.match(item.name)
            if legacy:
                found.append((item.stat().st_mtime,0,item,legacy['rom'],'join'))
    except OSError:
        return []
    found=[entry for entry in found if not rom_id or entry[3]==rom_id]
    found.sort(key=lambda entry: (entry[0],entry[1],entry[2].name))
    return [(started,path,rom,mode) for started,_,path,rom,mode in found]


def latest_session_log(folder, rom_id=''):
    logs=session_logs(folder,rom_id)
    return logs[-1] if logs else None


# Loose, case-insensitive searches over RetroArch's messages (msg_hash_us.h, netplay_frontend.c), in order: the first
# pattern found on a line names its event.
_SELF_PLAYER=re.compile(r'\byou have joined as player\s*#?(\d+)',re.I)
_SELF_DEVICES=re.compile(r'\byou have joined with input devices?\s*([0-9][0-9 ,;/&and]*)',re.I)
_PEER_PLAYER=re.compile(r'has joined as player\s*#?(\d+)',re.I)
_PEER_DEVICES=re.compile(r'has joined with input devices?\s*([0-9][0-9 ,;/&and]*)',re.I)
_PATTERNS=(
    ('version-mismatch',re.compile(r'not running retroarch|old version of retroarch|different version of retroarch|'
                                   r'peer is running (?:an? )?(?:old|different) version(?! of the core)|version mismatch',re.I)),
    ('core-mismatch',re.compile(r'different core\b|core mismatch|different version of the core',re.I)),
    ('content-mismatch',re.compile(r'\bcrc\b|content (?:mismatch|differ)|different content|content not found|'
                                   r'(?:could not|couldn.t|cannot) (?:find|load) (?:the )?content',re.I)),
    ('password',re.compile(r'(?:incorrect|wrong|invalid) password|password (?:incorrect|refused)',re.I)),
    ('no-slot',re.compile(r'no (?:free|available) (?:player )?slots?|cannot (?:switch to )?play|unable to play',re.I)),
    ('self-spectator',re.compile(r'\byou have left the game\b|\byou are (?:now )?spectating\b|'
                                 r'\byou (?:have )?(?:entered|joined as|are now an?|switched to) spectat',re.I)),
    ('peer-left',re.compile(r'\bplayer\b.*\bhas left\b|\bhas left the game\b|client has disconnected|'
                            r'\bhas disconnected\b(?!.*\bhost\b)',re.I)),
    ('disconnected',re.compile(r'netplay disconnected|disconnected from|connection (?:to (?:the )?(?:netplay )?host )?'
                               r'(?:was )?(?:lost|closed|reset)|host (?:has )?(?:left|disconnected|closed)|'
                               r'netplay (?:has )?(?:stopped|ended)',re.I)),
    ('error',re.compile(r'failed to (?:initiali[sz]e|init|connect|start)|could not connect|unable to connect|'
                        r'connection (?:refused|failed|timed out)|netplay[^\n]*\bfailed\b',re.I)),
    ('connected',re.compile(r'\bconnected to\b|got connection from|connection (?:established|accepted)',re.I)),
    ('connecting',re.compile(r'\bconnecting to\b',re.I)),
    ('waiting',re.compile(r'waiting for (?:a )?client',re.I)),
    ('peer-spectator',re.compile(r'spectat',re.I)),
)
_ERRORS=('version-mismatch','core-mismatch','content-mismatch','password','no-slot','error')
EVENT_KINDS=('self-joined','peer-joined','version-warning',*(name for name,_ in _PATTERNS))

_ANSI=re.compile(r'\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07')
_IPV4=re.compile(r'(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])')
_IPV6=re.compile(r'(?<![\w:])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?![\w:])')
_SECRETS=re.compile(r'(?i)(--mitm-session[= ]|mitm[_ -]?session[\s:=]*|password[\s:=]+|token[\s:=]+)\S+')
_LONG_TOKEN=re.compile(r'(?<![\w/.-])[A-Za-z0-9+/=_-]{32,}(?![\w/.-])')
_HOME=re.compile(r'/(?:home|var/home|Users)/[^/\s"\']+')


def redact(line):
    """A log line as it may be shown: addresses other than this console's loopback, session keys, passwords and the
    home folder's user name hidden. RetroArch's own on-screen wording (and the player names it shows) is kept."""
    line=_SECRETS.sub(lambda match: match.group(1)+'[masqué]',line)
    def ipv4(match):
        parts=match.group(1).split('.')
        if any(int(part)>255 for part in parts): return match.group(0)
        return match.group(0) if parts[0]=='127' or match.group(1)=='0.0.0.0' else '[adresse]'
    line=_IPV4.sub(ipv4,line)
    def ipv6(match):
        text=match.group(0)
        # « 12:34:56 » is a time, not an address: an address has a hex letter or « :: »
        if '::' not in text and not re.search(r'[A-Fa-f]',text): return text
        return text if text in ('::1','::') else '[adresse]'
    line=_IPV6.sub(ipv6,line)
    line=_HOME.sub('~',line)
    line=_LONG_TOKEN.sub('[masqué]',line)
    return line


def _numbers(text):
    return sorted({int(value) for value in re.findall(r'\d+',text) if 1<=int(value)<=16})


def parse_session_log(text, mode=''):
    """Events, role and relevant lines of a RetroArch netplay log. ``mode`` is the session's side (host / join): a
    host that never says otherwise plays as player 1 (RetroArch's default), marked as inferred."""
    text=_ANSI.sub('',str(text or '')).replace('\r\n','\n').replace('\r','\n')
    events=[]; lines=[]
    players=[]; spectator=False; source=''; others=set(); state='unknown'
    for raw in text.split('\n'):
        line=raw.strip()
        if not line: continue
        kind=None; event={}
        match=_SELF_PLAYER.search(line) or _SELF_DEVICES.search(line)
        if match:
            numbers=_numbers(match.group(1))
            if numbers:
                kind='self-joined'; players=numbers; spectator=False; source='log'; event={'players':numbers}
        if kind is None:
            match=_PEER_PLAYER.search(line) or _PEER_DEVICES.search(line)
            if match and _numbers(match.group(1)):
                kind='peer-joined'; numbers=_numbers(match.group(1)); others.update(numbers); event={'players':numbers}
        if kind is None:
            for name,pattern in _PATTERNS:
                if pattern.search(line):
                    kind=name; break
        netplay_line='[netplay]' in line.lower()
        # « WARNING: … a different version of RetroArch. If problems occur … »: the session goes on, only a warning
        if kind in ('version-mismatch','core-mismatch') and 'warning' in line.lower() and 'cannot' not in line.lower():
            kind='version-warning'
        if kind in ('peer-spectator','error','connected','connecting','waiting','disconnected') and not netplay_line:
            kind=None   # « spectator » or « failed to connect » elsewhere ([Wayland], a menu label) is not a network event
        if kind=='self-spectator':
            spectator=True; players=[]; source='log'
        if kind in ('connected','self-joined','peer-joined'): state='connected'
        elif kind=='waiting' and state=='unknown': state='waiting'
        elif kind=='connecting' and state in ('unknown','waiting'): state='connecting'
        elif kind=='disconnected': state='disconnected'
        elif kind in _ERRORS and state!='connected': state='failed'
        if kind:
            events.append({'kind':kind,**event,**({'error':True} if kind in _ERRORS else {})})
        if kind or netplay_line or '[error]' in line.lower():
            shown=redact(line)
            lines.append(shown if len(shown)<=300 else shown[:299]+'…')
    inferred=False
    if not source and mode=='host' and not any(event['kind'] in _ERRORS for event in events):
        players=[1]; source='host'; inferred=True
    return {'role':{'player':players[0] if players else None,'players':players,'spectator':spectator,
                    'inferred':inferred,'source':source},
            'others':sorted(others),'state':state,'events':events[-EVENTS:],'lines':lines[-LINES:],
            'errors':sorted({event['kind'] for event in events if event['kind'] in _ERRORS})}


def read_session_log(folder, rom_id=''):
    """The last session's log of this game (of any game when ``rom_id`` is empty), read and parsed, read-only."""
    latest=latest_session_log(folder,rom_id)
    if latest is None:
        return {'available':False,'rom_id':rom_id,'mode':'','started':0,'modified':0,'role':None,'others':[],
                'state':'unknown','events':[],'lines':[],'errors':[],'truncated':False}
    started,path,rom,mode=latest
    try:
        stat=path.stat()
        with path.open('rb') as stream:
            stream.seek(max(0,stat.st_size-READ_BYTES)); data=stream.read(READ_BYTES)
    except OSError:
        return {'available':False,'rom_id':rom,'mode':mode,'started':int(started),'modified':0,'role':None,'others':[],
                'state':'unknown','events':[],'lines':[],'errors':[],'truncated':False}
    truncated=stat.st_size>READ_BYTES
    text=data.decode('utf-8','replace')
    if truncated and '\n' in text: text=text.split('\n',1)[1]   # the first row read is cut
    parsed=parse_session_log(text,mode)
    return {'available':True,'rom_id':rom,'mode':mode,'started':int(started),'modified':int(stat.st_mtime),
            **parsed,'truncated':truncated}
