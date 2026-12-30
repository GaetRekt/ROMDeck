"""Join an Eden room with the controller alone (ROMDeck presses the dialog's keys).

Eden joins a room only from its window: Ctrl+C opens « Direct Connect to Room » (fields already
filled by controllers.eden_room_prefill), Enter connects, Enter again accepts « Game already
running ». Then Eden opens its room window, which gamescope puts in front of the game: it is
closed (Escape), and the player stays in the room. Measured on the test machine, 22/11/2026, Eden nightly
1848b23121, Mario Strikers: Battle League, room hosted by ROMDeck.

Only the windows of this game's Eden process receive keys (x11keys). Nothing is typed when the
game's window is not found; a refused connection is closed (its message, then the dialog) so the
game comes back, and the player can still join by hand."""
from __future__ import annotations

import re
import time
from pathlib import Path

from .x11keys import Connection, X11Error, process_display

GAME_TITLE=re.compile(r'\((?:32|64)-bit\)')
STATES=('joined','no-game','no-dialog','failed','x11-error')


CONNECTED=re.compile(r'\(\d+/\d+ members\) - connected')
# Azahar (3DS, test machine 22/11/2026): same room model; its own « Direct Connect » shortcut is unusable, ROMDeck sets
# Ctrl+J (controllers.azahar_room_prefill); Connect is not the dialog's default button: Tab ×4 then Space.
PROFILES={
  'eden':{'label':'Eden','process':lambda name:'eden' in name,'game':lambda title:bool(GAME_TITLE.search(title)),
          'prefix':'Eden','open':'ctrl+c','confirm':('return',),'dismiss':'escape','popups':False},
  # Azahar's room window ignores Escape (closed by WM_DELETE_WINDOW, the player stays in the room), and the AppImage
  # opens « Update … is available » over the game at every start (test console, 22/11/2026): its dialogs are closed first.
  'azahar':{'label':'Azahar','process':lambda name:'azahar' in name and 'room' not in name and 'launcher' not in name,
            'game':lambda title:title.startswith('Azahar ') and title.count(' | ')==1,
            'prefix':'Azahar','open':'ctrl+j','confirm':('tab','tab','tab','tab','space'),'dismiss':'close','popups':True},
}


# Message boxes whose default button is the harmless answer, so Enter may close them when nothing else does: Azahar's
# update offer has only « Yes » and « Ignore » (default), no cancel button, and ignores the close request and Escape
# (test console, alpha.323, 22/11/2026). Any other box is only asked to close.
ENTER_SAFE_TITLES=('Update Available',)


def _dismiss(x, window, how: str):
    if how=='close': x.close_window(window)
    else: x.press(window,how)


def eden_pids(rom_path: str, proc_root=Path('/proc'), kind: str='eden') -> list[int]:
    """Processes running this ROM with the emulator (the AppImage's own process, or flatpak's)."""
    wanted={str(rom_path)}
    try: wanted.add(str(Path(rom_path).resolve()))
    except (OSError,RuntimeError): pass
    matches=PROFILES[kind]['process'];found=[]
    try: entries=list(Path(proc_root).iterdir())
    except OSError: return []
    for entry in entries:
        if not entry.name.isdigit(): continue
        try: parts=[part.decode('utf-8','replace') for part in (entry/'cmdline').read_bytes().split(b'\0') if part]
        except OSError: continue
        if parts and wanted.intersection(parts[1:]) and matches(Path(parts[0]).name.lower()):
            found.append(int(entry.name))
    return sorted(found)


def _game_window(windows, pids, kind: str='eden'):
    """The emulator's main window once a game runs (Eden: « (64-bit) » in the title; Azahar: « Azahar <version> |
    <game> »). By process first; by title for a Flatpak emulator, whose windows carry the sandbox's process numbers."""
    profile=PROFILES[kind]
    for window,pid,name in windows:
        if pid in pids and profile['game'](name): return window,pid
    for window,pid,name in windows:
        if name.startswith(profile['prefix']) and profile['game'](name): return window,pid
    return None


def join_room(rom_path: str, *, kind: str='eden', timeout: float=240, settle: float=8, proc_root=Path('/proc'),
              connect=Connection, sleep=time.sleep, clock=time.monotonic, log=None) -> str:
    """Join the room whose address the emulator's dialog already holds; returns one of STATES."""
    note=log or (lambda message: None);profile=PROFILES[kind];label=profile['label']
    deadline=clock()+timeout;found=None;display=('','')
    while clock()<deadline:
        pids=eden_pids(rom_path,proc_root,kind)
        display=next((value for value in (process_display(pid,proc_root) for pid in pids) if value[0]),('',''))
        if pids and display[0]:
            try:
                with connect(*display) as x: found=_game_window(x.windows(),set(pids),kind)
            except (OSError,X11Error):
                found=None
            if found: break
        sleep(2)
    if not found:
        note(f'{label} : fenêtre du jeu introuvable, salon non rejoint');return 'no-game'
    sleep(settle)
    main,owner=found
    try:
        with connect(*display) as x:
            mine=lambda: {window:name for window,pid,name in x.windows() if pid==owner}
            how=profile['dismiss']
            if profile['popups']:
                # the emulator's own message boxes (update offer…) would take the shortcut: closed first, checked after
                for window,name in [(window,name) for window,name in mine().items() if window!=main and x.transient_for(window)]:
                    attempts=[lambda w: x.close_window(w),lambda w: x.press(w,'escape')]
                    if name in ENTER_SAFE_TITLES: attempts.append(lambda w: x.press(w,'return'))
                    for attempt in attempts:
                        attempt(window);sleep(0.7)
                        if window not in mine(): break
                    if window in mine():
                        note(f'{label} : fenêtre « {name[:40]} » restée ouverte, salon non rejoint');return 'failed'
                    note(f'{label} : fenêtre « {name[:40]} » fermée avant le salon')
            def appeared(seen,seconds):
                end=clock()+seconds
                while clock()<end:
                    new=[window for window in mine() if window not in seen]
                    if new: return new[0]
                    sleep(0.3)
                return None
            def joined(current):
                for window,name in current.items():
                    if CONNECTED.search(name): _dismiss(x,window,how)
                if dialog in mine(): _dismiss(x,dialog,how)
                note(f'{label} : salon rejoint');return 'joined'
            before=set(mine())
            x.press(main,profile['open'])
            dialog=appeared(before,8)
            if dialog is None:
                note(f'{label} : « Direct Connect » ne s’est pas ouvert');return 'no-dialog'
            for key in profile['confirm']: x.press(dialog,key)
            seen=before|{dialog};warned=False;end=clock()+20
            while clock()<end:
                current=mine()
                if any(CONNECTED.search(name) for name in current.values()): return joined(current)
                if dialog not in current:
                    room=appeared(seen,5)
                    if room is not None: _dismiss(x,room,how)
                    note(f'{label} : salon rejoint');return 'joined'
                extra=[window for window in current if window not in seen]
                if extra:
                    seen|=set(extra)
                    if warned:
                        # a second message while the dialog stays: the room refused or did not answer
                        x.press(extra[0],'return');sleep(0.5)
                        if dialog in mine(): _dismiss(x,dialog,how)
                        note(f'{label} : connexion au salon refusée');return 'failed'
                    warned=True;x.press(extra[0],'return')
                sleep(0.3)
            if dialog in mine(): _dismiss(x,dialog,how)
            note(f'{label} : pas de réponse du salon');return 'failed'
    except (OSError,X11Error) as error:
        note(f'{label} : clavier X indisponible ({error})');return 'x11-error'


ROOM_MESSAGE_TITLES=('Error','Erreur')


def watch_room_messages(rom_path: str, *, kind: str='eden', interval: float=2, limit: float=6*3600, proc_root=Path('/proc'),
                        connect=Connection, sleep=time.sleep, clock=time.monotonic, log=None) -> int:
    """While the game runs, close Eden's room messages for the player: when the room goes away Eden
    shows « Connection to room lost. Try to reconnect. » with OK only, over the game, and the
    controller cannot close it (test console, 22/11/2026: Enter on a keyboard was needed). Only windows
    titled like Eden's message box, of this game's Eden process. Returns how many were closed."""
    note=log or (lambda message: None)
    closed=0;handled=set();end=clock()+limit;owner=None;display=('','')
    while clock()<end:
        pids=eden_pids(rom_path,proc_root,kind)
        if not pids: return closed
        if not display[0]:
            display=next((value for value in (process_display(pid,proc_root) for pid in pids) if value[0]),('',''))
        if display[0]:
            try:
                with connect(*display) as x:
                    windows=x.windows()
                    if owner is None:
                        found=_game_window(windows,set(pids),kind)
                        owner=found[1] if found else None
                    for window,pid,name in windows:
                        if pid==owner and name in ROOM_MESSAGE_TITLES and window not in handled:
                            handled.add(window);x.press(window,'return');closed+=1
                            note(f'{PROFILES[kind]["label"]} : message du salon fermé pour le joueur (connexion au salon perdue)')
            except (OSError,X11Error):
                pass
        sleep(interval)
    return closed
