"""Ergonomics C6 (24/11/2026, two test consoles): when the host closed a RetroArch netplay game, the guest's
RetroArch stayed open on its own, the game going on alone, without a word.

After a join, ROMDeck finds the RetroArch its launcher started with ``--connect <host> --port <port>`` and watches that
TCP connection in /proc/net. Once it has been seen established, its disappearance for a few seconds while RetroArch
still runs means the host left: the player is told, and that RetroArch (that process only, never another emulator)
is asked to quit with SIGTERM, which RetroArch handles as a normal quit. A RetroArch that never connected (refused,
wrong version) is left to show its own message; a RetroArch the player closed ends the watch.
"""
from __future__ import annotations

import ipaddress
import os
import signal
import time
from pathlib import Path


def _cmdline(entry: Path) -> list[str]:
    try: return [part.decode(errors='replace') for part in (entry/'cmdline').read_bytes().split(b'\0') if part]
    except OSError: return []


def guest_process(proc_root: Path = Path('/proc')) -> tuple[int, str, int] | None:
    """(pid, host, port) of the RetroArch running as a netplay guest, or None."""
    try: entries=list(Path(proc_root).iterdir())
    except OSError: return None
    for entry in entries:
        if not entry.name.isdigit(): continue
        parts=_cmdline(entry)
        if not parts or not Path(parts[0]).name.lower().startswith('retroarch') or '--connect' not in parts: continue
        try:
            host=parts[parts.index('--connect')+1]
            port=int(parts[parts.index('--port')+1]) if '--port' in parts else 55435
            ipaddress.ip_address(host)
        except (IndexError,ValueError): continue
        if 1<=port<=65535: return int(entry.name),host,port
    return None


def _address(hexadecimal: str):
    raw=bytes.fromhex(hexadecimal)
    if len(raw)==4: return ipaddress.ip_address(raw[::-1])
    address=ipaddress.ip_address(b''.join(raw[index:index+4][::-1] for index in range(0,16,4)))
    return address.ipv4_mapped or address


def connected(host: str, port: int, net_root: Path = Path('/proc/net')) -> bool:
    """True while an established TCP connection goes to host:port."""
    wanted=ipaddress.ip_address(host)
    wanted=getattr(wanted,'ipv4_mapped',None) or wanted
    for name in ('tcp','tcp6'):
        try: lines=(Path(net_root)/name).read_text().splitlines()[1:]
        except OSError: continue
        for line in lines:
            fields=line.split()
            if len(fields)<4 or fields[3]!='01': continue
            address,_,remote_port=fields[2].rpartition(':')
            try:
                if int(remote_port,16)==port and _address(address)==wanted: return True
            except ValueError: continue
    return False


def watch_guest(stop, notify, proc_root: Path = Path('/proc'), net_root: Path = Path('/proc/net'), appear: float = 180,
                first_connection: float = 120, grace: float = 6, poll: float = 1.0, kill=os.kill,
                clock=time.monotonic, sleep=time.sleep, closed_early=None, early: float = 20,
                appear_poll: float = 0.25) -> str:
    """Runs in a thread after a join; returns why it ended (for tests and the log).

    two test consoles, 08/12/2026: the guest's RetroArch lived about one second, and the player saw nothing. It is looked
    for every quarter of a second until it appears; one that closes within ``early`` seconds is told (``closed_early``):
    the game's page then shows RetroArch's own log of that join. Never killed for it."""
    deadline=clock()+appear; found=None
    while not stop() and clock()<deadline:
        found=guest_process(proc_root)
        if found: break
        sleep(appear_poll)
    if not found: return 'no-guest'
    pid,host,port=found
    started=clock()
    deadline=started+first_connection; seen=False; lost_at=None
    while not stop():
        if not (Path(proc_root)/str(pid)).exists():
            if clock()-started<early:
                if closed_early is not None:
                    try: closed_early(seen)
                    except Exception: pass
                return 'closed-early'
            return 'closed'
        if connected(host,port,net_root):
            seen=True; lost_at=None
        elif seen:
            lost_at=lost_at if lost_at is not None else clock()
            if clock()-lost_at>=grace:
                # 25/12/2026: the pid is checked again before SIGTERM; a RetroArch that closed in the meantime may
                # have left its pid to another program, which is never signalled.
                parts=_cmdline(Path(proc_root)/str(pid))
                if not parts or not Path(parts[0]).name.lower().startswith('retroarch') or '--connect' not in parts:
                    return 'closed'
                try: notify()
                except Exception: pass
                try: kill(pid,signal.SIGTERM)
                except OSError: pass
                return 'host-left'
        elif clock()>=deadline:
            return 'never-connected'
        sleep(poll)
    return 'stopped'


# The host's side (review, 24/11/2026: « l'hôte n'apprend l'arrivée de l'invité que par le petit
# message de RetroArch »): each new established connection on the host's port is one player joining.
def host_process(proc_root: Path = Path('/proc')) -> tuple[int, int] | None:
    """(pid, port) of the RetroArch running as a netplay host, or None."""
    try: entries=list(Path(proc_root).iterdir())
    except OSError: return None
    for entry in entries:
        if not entry.name.isdigit(): continue
        parts=_cmdline(entry)
        if not parts or not Path(parts[0]).name.lower().startswith('retroarch') or '--host' not in parts: continue
        try: port=int(parts[parts.index('--port')+1]) if '--port' in parts else 55435
        except (IndexError,ValueError): continue
        if 1<=port<=65535: return int(entry.name),port
    return None


def incoming(port: int, net_root: Path = Path('/proc/net')) -> set:
    """Remote ends of the established connections whose local end is the port."""
    peers=set()
    for name in ('tcp','tcp6'):
        try: lines=(Path(net_root)/name).read_text().splitlines()[1:]
        except OSError: continue
        for line in lines:
            fields=line.split()
            if len(fields)<4 or fields[3]!='01': continue
            _,_,local_port=fields[1].rpartition(':')
            try:
                if int(local_port,16)==port: peers.add(fields[2])
            except ValueError: continue
    return peers


def watch_host(stop, joined, proc_root: Path = Path('/proc'), net_root: Path = Path('/proc/net'), appear: float = 180,
               poll: float = 1.0, clock=time.monotonic, sleep=time.sleep) -> str:
    deadline=clock()+appear; found=None
    while not stop() and clock()<deadline:
        found=host_process(proc_root)
        if found: break
        sleep(poll)
    if not found: return 'no-host'
    pid,port=found; seen=set()
    while not stop():
        if not (Path(proc_root)/str(pid)).exists(): return 'closed'
        now=incoming(port,net_root)
        for peer in sorted(now-seen):
            try: joined(len(now))
            except Exception: pass
        seen|=now
        sleep(poll)
    return 'stopped'
