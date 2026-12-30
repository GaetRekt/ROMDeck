"""A minimal X11 client: list one process's windows and send it key presses.

Eden joins a multiplayer room only from its window (« Direct Connect to Room », Ctrl+C, then
Connect): no command line does it (eden-cli -m never creates its RoomMember, Eden sources,
22/11/2026). ROMDeck already fills the dialog; this module presses its keys for the player, so a
room is joined with the controller alone.

Pure Python over the X socket, no library and no external command. Keys are sent with
SendEvent to windows whose _NET_WM_PID is the emulator's own process: nothing reaches any other
application, and the real keyboard state is never touched. Qt honours the modifiers carried by a
synthetic event (test machine, 22/11/2026: xdotool --window ctrl+c opened Eden's dialog)."""
from __future__ import annotations

import os
import re
import socket
import struct
from pathlib import Path

KEYSYMS={'ctrl':0xffe3,'alt':0xffe9,'shift':0xffe1,'return':0xff0d,'escape':0xff1b,'tab':0xff09,'space':0x20,
         'left':0xff51,'up':0xff52,'right':0xff53,'down':0xff54,'home':0xff50,'end':0xff57,
         **{chr(code):code for code in range(ord('a'),ord('z')+1)}}
CONTROL_MASK=4
MODIFIER_MASKS={'shift':1,'ctrl':4,'alt':8}
KEY_PRESS,KEY_RELEASE=2,3
VIEWABLE=2
WM_NAME,STRING,CARDINAL=39,31,6
WINDOW_TYPE,WM_TRANSIENT_FOR=33,68
CLIENT_MESSAGE=33


class X11Error(Exception):
    pass


def display_number(display: str) -> int:
    """« :1 », « :1.0 » or « unix:1 » → 1; a remote display (host:n) is refused."""
    match=re.fullmatch(r'(?:unix)?:(\d+)(?:\.\d+)?',str(display or '').strip())
    if not match: raise X11Error('Affichage X local introuvable')
    return int(match.group(1))


def _pad(length: int) -> int:
    return (4-length%4)%4


def xauth_cookie(path, number: int) -> tuple[bytes,bytes]:
    """MIT-MAGIC-COOKIE-1 for this display from an .Xauthority file; (b'',b'') when absent
    (gamescope's Xwayland is reached without one)."""
    try: data=Path(path).read_bytes() if path else b''
    except OSError: return b'',b''
    at=0;wanted=str(number).encode()
    def field():
        nonlocal at
        if at+2>len(data): raise ValueError
        size=struct.unpack('>H',data[at:at+2])[0];value=data[at+2:at+2+size]
        if len(value)!=size: raise ValueError
        at+=2+size;return value
    try:
        while at+2<=len(data):
            family=struct.unpack('>H',data[at:at+2])[0];at+=2
            _address,number_field,name,cookie=field(),field(),field(),field()
            if family in (256,0xffff) and number_field==wanted and name==b'MIT-MAGIC-COOKIE-1':
                return name,cookie
    except ValueError:
        pass
    return b'',b''


class Connection:
    def __init__(self, display: str, xauthority: str='', timeout: float=3.0, sock=None):
        number=display_number(display)
        if sock is None:
            sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);sock.settimeout(timeout)
            try: sock.connect(f'/tmp/.X11-unix/X{number}')
            except OSError:
                sock.close();sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);sock.settimeout(timeout)
                sock.connect(f'\0/tmp/.X11-unix/X{number}')
        self.sock=sock;self.sequence=0;self.atoms={}
        name,cookie=xauth_cookie(xauthority,number)
        self._send(struct.pack('<BxHHHHxx',0x6c,11,0,len(name),len(cookie))
                   +name+b'\0'*_pad(len(name))+cookie+b'\0'*_pad(len(cookie)))
        head=self._read(8)
        extra=self._read(struct.unpack('<H',head[6:8])[0]*4)
        if head[0]!=1:
            raise X11Error('Connexion X refusée : '+extra[:head[1]].decode('latin-1','replace'))
        vendor_len,=struct.unpack('<H',extra[16:18]);formats=extra[21]
        self.min_keycode,self.max_keycode=extra[26],extra[27]
        screen=32+vendor_len+_pad(vendor_len)+8*formats
        self.root,=struct.unpack('<I',extra[screen:screen+4])
        self._keymap=None

    def close(self):
        try: self.sock.close()
        except OSError: pass

    def __enter__(self): return self
    def __exit__(self,*_): self.close()

    def _send(self, data: bytes):
        self.sock.sendall(data)

    def _read(self, size: int) -> bytes:
        data=b''
        while len(data)<size:
            chunk=self.sock.recv(size-len(data))
            if not chunk: raise X11Error('Connexion X fermée')
            data+=chunk
        return data

    def request(self, data: bytes, reply: bool=True) -> bytes:
        self._send(data);self.sequence=(self.sequence+1)&0xffff
        if not reply: return b''
        while True:
            head=self._read(32)
            if head[0]==1:
                body=self._read(struct.unpack('<I',head[4:8])[0]*4)
                if struct.unpack('<H',head[2:4])[0]==self.sequence: return head+body
            elif head[0]==0:
                if struct.unpack('<H',head[2:4])[0]==self.sequence:
                    raise X11Error(f'Erreur X {head[1]}')
            # events and stale replies are skipped

    def sync(self):
        """A round trip (GetInputFocus): earlier requests, SendEvent included, are processed."""
        self.request(struct.pack('<BxH',43,1))

    def atom(self, name: str) -> int:
        if name not in self.atoms:
            raw=name.encode()
            reply=self.request(struct.pack('<BBHH2x',16,1,2+(len(raw)+_pad(len(raw)))//4,len(raw))+raw+b'\0'*_pad(len(raw)))
            self.atoms[name]=struct.unpack('<I',reply[8:12])[0]
        return self.atoms[name]

    def children(self, window: int) -> list[int]:
        reply=self.request(struct.pack('<BxHI',15,2,window))
        count,=struct.unpack('<H',reply[16:18])
        return list(struct.unpack(f'<{count}I',reply[32:32+4*count]))

    def viewable(self, window: int) -> bool:
        try: return self.request(struct.pack('<BxHI',3,2,window))[26]==VIEWABLE
        except X11Error: return False

    def property(self, window: int, prop: int, kind: int=0, length: int=256) -> bytes:
        if not prop: return b''
        try: reply=self.request(struct.pack('<BBHIIIII',20,0,6,window,prop,kind,0,length))
        except X11Error: return b''
        fmt=reply[1];count,=struct.unpack('<I',reply[16:20])
        return reply[32:32+count*max(1,fmt//8)]

    def name(self, window: int) -> str:
        value=self.property(window,self.atom('_NET_WM_NAME'),self.atom('UTF8_STRING'))
        if value: return value.decode('utf-8','replace')
        return self.property(window,WM_NAME,STRING).decode('latin-1','replace')

    def pid(self, window: int) -> int:
        value=self.property(window,self.atom('_NET_WM_PID'),CARDINAL,1)
        return struct.unpack('<I',value[:4])[0] if len(value)>=4 else 0

    def transient_for(self, window: int) -> int:
        """The window a dialog belongs to (WM_TRANSIENT_FOR), 0 for a top-level window: Qt sets it on its message
        boxes and dialogs, never on the main window."""
        value=self.property(window,WM_TRANSIENT_FOR,WINDOW_TYPE,1)
        return struct.unpack('<I',value[:4])[0] if len(value)>=4 else 0

    def close_window(self, window: int):
        """Ask this window to close, as its title bar's close button would (WM_DELETE_WINDOW): a Qt message box
        takes its Escape/« reject » answer. Azahar's room window ignores Escape but closes this way and keeps the
        player in the room (test machine, 22/11/2026)."""
        event=struct.pack('<BBHII5I',CLIENT_MESSAGE,32,0,window,self.atom('WM_PROTOCOLS'),self.atom('WM_DELETE_WINDOW'),0,0,0,0)
        self.request(struct.pack('<BBHII',25,0,11,window,0)+event,reply=False)
        self.sync()

    def windows(self, depth: int=2) -> list[tuple[int,int,str]]:
        """Viewable windows (id, _NET_WM_PID, title): root's children and theirs. Under gamescope
        Qt's top-level windows are root's children (test machine, 22/11/2026)."""
        found=[];level=[self.root]
        for _ in range(depth):
            following=[]
            for parent in level:
                try: kids=self.children(parent)
                except X11Error: continue
                for window in kids:
                    following.append(window)
                    if self.viewable(window):
                        found.append((window,self.pid(window),self.name(window)))
            level=following
        return found

    def keycode(self, keysym: int) -> int:
        if self._keymap is None:
            count=self.max_keycode-self.min_keycode+1
            reply=self.request(struct.pack('<BxHBBxx',101,2,self.min_keycode,count))
            per=reply[1];syms=struct.unpack(f'<{count*per}I',reply[32:32+4*count*per])
            self._keymap={}
            for index in range(count):
                for sym in syms[index*per:(index+1)*per]:
                    self._keymap.setdefault(sym,self.min_keycode+index)
        if keysym not in self._keymap: raise X11Error(f'Touche absente du clavier X : {keysym:#x}')
        return self._keymap[keysym]

    def _key_event(self, window: int, code: int, keycode: int, state: int):
        event=struct.pack('<BBHIIIIhhhhHBx',code,keycode,0,0,self.root,window,0,1,1,1,1,state,1)
        self.request(struct.pack('<BBHII',25,0,11,window,1 if code==KEY_PRESS else 2)+event,reply=False)

    def press(self, window: int, combo: str):
        """« return », « escape » or « ctrl+c » to this window, as SendEvent key events."""
        keys=str(combo).lower().split('+')
        modifiers=[key for key in keys[:-1]];key=keys[-1]
        if any(modifier not in MODIFIER_MASKS for modifier in modifiers) or key not in KEYSYMS:
            raise X11Error('Combinaison non prise en charge : '+combo)
        state=0
        for modifier in modifiers:
            self._key_event(window,KEY_PRESS,self.keycode(KEYSYMS[modifier]),state);state|=MODIFIER_MASKS[modifier]
        code=self.keycode(KEYSYMS[key])
        self._key_event(window,KEY_PRESS,code,state);self._key_event(window,KEY_RELEASE,code,state)
        for modifier in reversed(modifiers):
            self._key_event(window,KEY_RELEASE,self.keycode(KEYSYMS[modifier]),state);state&=~MODIFIER_MASKS[modifier]
        self.sync()


def process_display(pid: int, proc_root=Path('/proc')) -> tuple[str,str]:
    """DISPLAY and XAUTHORITY of a running process (same user)."""
    try: raw=(Path(proc_root)/str(int(pid))/'environ').read_bytes()
    except (OSError,ValueError): return '',''
    values=dict(item.split(b'=',1) for item in raw.split(b'\0') if b'=' in item)
    return (values.get(b'DISPLAY',b'').decode('utf-8','replace'),
            values.get(b'XAUTHORITY',b'').decode('utf-8','replace'))
