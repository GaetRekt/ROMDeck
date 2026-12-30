"""Dolphin's NetPlay with the controller alone: ROMDeck presses the keys in this game's Dolphin windows only.

Dolphin has no command line to host or join a NetPlay room: everything happens in its Qt windows, and the player had a
keyboard to reach them (test console, 23/11/2026: « Alt+T, N, Entrée … Tab ×5, Espace »). Emulator menus must be
usable with the controller. The sequences below were measured on the test machine, Dolphin 2609b, 23/11/2026:

- menu « Tools » (Alt+T), « Start NetPlay… » (N, then Enter in the menu) opens « NetPlay Setup » on its « Connect » tab,
  address and port already filled by ROMDeck (launcher: Dolphin.NetPlay.*);
- host: Tab, Tab, Right selects the « Host » tab (the game list holds this game only, already selected), six Tab reach
  « Host », Space opens the room (« NetPlay » window, UDP 2626 listening);
- guest: five Tab reach « Connect », Space;
- start, in the « NetPlay » room: seven Tab reach « Start », Space.

Nothing is typed when the windows are not found; each step checks the window it expects, and the state is written to the
session log, so the player can still finish by hand."""
from __future__ import annotations

import time
from pathlib import Path

from .x11keys import Connection, X11Error, process_display

STATES = ('hosted', 'joined', 'started', 'no-window', 'no-dialog', 'failed', 'x11-error')
OPEN_KEYS = ('alt+t',)
HOST_KEYS = ('tab', 'tab', 'right', *('tab',) * 6, 'space')
JOIN_KEYS = (*('tab',) * 5, 'space')
START_KEYS = (*('tab',) * 7, 'space')


def dolphin_pids(session_dir: str, proc_root=Path('/proc')) -> list[int]:
    """Dolphin processes started with this session's own user folder (« -u <netplay-data>/<rom>/dolphin »)."""
    found = []
    try:
        entries = list(Path(proc_root).iterdir())
    except OSError:
        return []
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            parts = [part.decode('utf-8', 'replace') for part in (entry / 'cmdline').read_bytes().split(b'\0') if part]
        except OSError:
            continue
        if parts and 'dolphin-emu' in Path(parts[0]).name and str(session_dir) in parts:
            found.append(int(entry.name))
    return sorted(found)


def _find(windows, pids, test):
    for window, pid, name in windows:
        if pid in pids and test(name):
            return window
    for window, pid, name in windows:   # a Flatpak Dolphin's windows carry the sandbox's process numbers
        if test(name):
            return window
    return None


def _main(name: str) -> bool:
    return name.startswith('Dolphin ') and ' | ' not in name


def drive(session_dir: str, action: str, *, timeout: float = 90, proc_root=Path('/proc'), connect=Connection,
          sleep=time.sleep, clock=time.monotonic, log=None) -> str:
    """`host`, `join` or `start`; returns one of STATES."""
    note = log or (lambda message: None)
    deadline = clock() + timeout
    display = ('', '')
    pids: list[int] = []
    while clock() < deadline:
        pids = dolphin_pids(session_dir, proc_root)
        display = next((value for value in (process_display(pid, proc_root) for pid in pids) if value[0]), ('', ''))
        if pids and display[0]:
            try:
                with connect(*display) as x:
                    wanted = (lambda name: name == 'NetPlay') if action == 'start' else _main
                    if _find(x.windows(), set(pids), wanted):
                        break
            except (OSError, X11Error):
                pass
        sleep(2)
    else:
        note('Dolphin : salle NetPlay introuvable, partie non lancée' if action == 'start'
             else 'Dolphin : fenêtre introuvable, NetPlay non ouvert')
        return 'no-window'
    try:
        with connect(*display) as x:
            owned = set(pids)
            names = lambda: [(window, pid, name) for window, pid, name in x.windows() if name]
            def wait_for(test, seconds):
                end = clock() + seconds
                while clock() < end:
                    found = _find(names(), owned, test)
                    if found:
                        return found
                    sleep(0.3)
                return None
            def press(window, keys):
                for key in keys:
                    x.press(window, key)
                    sleep(0.25)
            if action == 'start':
                room = _find(names(), owned, lambda name: name == 'NetPlay')
                press(room, START_KEYS)
                sleep(3)
                if _find(names(), owned, lambda name: name.startswith('Dolphin ') and ' | ' in name):
                    note('Dolphin : partie lancée'); return 'started'
                note('Dolphin : la partie n’a pas démarré (lance-la avec « Start » dans la salle)'); return 'failed'
            main = _find(names(), owned, _main)
            sleep(2)   # Dolphin finishes drawing its game list
            setup = None
            # Up to three tries: on the test machine (23/11/2026) the menu did not open while the screen was asleep, and a key may
            # come before Dolphin is ready; a half-open menu is closed (Escape) before the next try.
            for attempt in range(3):
                press(main, OPEN_KEYS)
                menu = wait_for(lambda name: name == 'dolphin-emu', 4)
                press(menu or main, ('n', 'return'))
                setup = wait_for(lambda name: name == 'NetPlay Setup', 8)
                if setup is not None:
                    break
                press(main, ('escape',))
                sleep(3)
            if setup is None:
                note('Dolphin : « NetPlay Setup » ne s’est pas ouvert'); return 'no-dialog'
            sleep(0.8)
            press(setup, HOST_KEYS if action == 'host' else JOIN_KEYS)
            room = wait_for(lambda name: name == 'NetPlay', 15)
            if room is None:
                note('Dolphin : salle NetPlay non ouverte (refus de l’hôte, version ou adresse) : terminer à la main')
                return 'failed'
            note('Dolphin : salle NetPlay ouverte' if action == 'host' else 'Dolphin : salle NetPlay rejointe')
            return 'hosted' if action == 'host' else 'joined'
    except (OSError, X11Error) as error:
        note(f'Dolphin : clavier X indisponible ({error})')
        return 'x11-error'
