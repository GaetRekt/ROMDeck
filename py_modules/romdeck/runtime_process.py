"""Liveness of emulator processes that escape ROMDeck's launch unit."""
from __future__ import annotations

import re
from pathlib import Path


_FLATPAK_APP_ID=re.compile(r'[A-Za-z][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+){2,}')


def flatpak_app_id(executable: str, args) -> str:
    """Return the application ID of a ``flatpak run`` profile, or an empty string."""
    if Path(str(executable or '')).name.lower()!='flatpak': return ''
    values=[str(value) for value in (args or [])]
    if 'run' not in values: return ''
    for value in values[values.index('run')+1:][:32]:
        if value.startswith('-'): continue
        return value if len(value)<=255 and _FLATPAK_APP_ID.fullmatch(value) else ''
    return ''


ROOM_SERVER_MARKERS=(b'azahar-room',)


def flatpak_app_running(app_id: str, proc_root=Path('/proc')) -> bool:
    """Detect a live instance of one Flatpak application.

    ``flatpak run`` moves the sandbox into its own ``app-flatpak-<id>-N.scope``
    and the transient ROMDeck service then ends with ``Result=success`` while
    the game keeps running. Neither that unit nor ``/proc/<pid>/exe`` (bwrap or
    the sandboxed binary, never ``flatpak``) can prove the emulator stopped, so
    the scope written in the cgroup is the authority. ``.flatpak-info`` covers
    hosts where Flatpak could not create a systemd scope.
    """
    if not app_id or not _FLATPAK_APP_ID.fullmatch(app_id): return False
    scope=re.compile(r'/app-flatpak-'+re.escape(app_id)+r'-\d+\.scope$')
    try: processes=list(Path(proc_root).glob('[0-9]*'))[:65536]
    except OSError: return False
    for process in processes:
        # A multiplayer room server of the same application (Azahar's azahar-room, opened by ROMDeck
        # before the game) is not the emulator: test machine, 22/11/2026, the launch was refused.
        try:
            if any(marker in (process/'cmdline').read_bytes()[:4096] for marker in ROOM_SERVER_MARKERS): continue
        except OSError: pass
        try: cgroup=(process/'cgroup').read_bytes()[:8192].decode(errors='replace')
        except OSError: cgroup=''
        if any(scope.search(line.strip()) for line in cgroup.splitlines()): return True
        try: info=(process/'root/.flatpak-info').read_bytes()[:8192].decode(errors='replace')
        except OSError: continue
        section=''
        for line in info.splitlines():
            line=line.strip()
            if line.startswith('['): section=line
            elif section=='[Application]' and line.partition('=')[0].strip()=='name':
                if line.partition('=')[2].strip()==app_id: return True
                break
    return False


def flatpak_instances(app_id: str, run=None) -> list[str]:
    """Instance IDs of one Flatpak application (``flatpak ps``), this user's only."""
    import subprocess
    if not app_id or not _FLATPAK_APP_ID.fullmatch(app_id): return []
    run=run or subprocess.run
    try:
        result=run(['flatpak','ps','--columns=instance,application'],stdin=subprocess.DEVNULL,
                   stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=5,check=False)
    except (OSError,subprocess.SubprocessError): return []
    out=[]
    for line in (result.stdout or '').splitlines()[:256]:
        parts=line.split()
        if len(parts)>=2 and parts[1]==app_id and re.fullmatch(r'[0-9]{1,12}',parts[0]): out.append(parts[0])
    return out


def stop_flatpak_app(app_id: str, timeout: float = 10.0, run=None, alive=None, sleep=None, clock=None) -> dict:
    """Roadmap L968 (27/11/2026): stop the exact Flatpak instance(s) of ``app_id`` and wait, bounded, until none is left.

    ROMDeck's transient launch service ends as soon as ``flatpak run`` hands over, while the emulator keeps running in its
    own ``app-flatpak-<id>-N.scope``: stopping the service never stops RPCS3. Only the instances of this application are
    killed (``flatpak kill <instance>``), never another emulator or the player's other Flatpak apps."""
    import subprocess
    import time as _time
    run=run or subprocess.run
    alive=alive or flatpak_app_running
    sleep=sleep or _time.sleep
    clock=clock or _time.monotonic
    if not app_id or not _FLATPAK_APP_ID.fullmatch(app_id):
        return {'ok':False,'reason':'invalid_app_id','stopped':[]}
    instances=flatpak_instances(app_id,run)
    if not instances and not alive(app_id):
        return {'ok':True,'already_stopped':True,'stopped':[]}
    for instance in instances:
        try: run(['flatpak','kill',instance],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                 stderr=subprocess.DEVNULL,timeout=5,check=False)
        except (OSError,subprocess.SubprocessError): pass
    deadline=clock()+max(0.5,min(float(timeout),60.0))
    while alive(app_id):
        if clock()>=deadline:
            return {'ok':False,'reason':'still_running','stopped':instances}
        sleep(0.25)
    return {'ok':True,'stopped':instances}


def flatpak_app_pids(app_id: str, proc_root=Path('/proc')) -> list[int]:
    """Processes of one Flatpak application's own scope (app-flatpak-<id>-N.scope), room servers excepted."""
    if not app_id or not _FLATPAK_APP_ID.fullmatch(app_id): return []
    scope=re.compile(r'/app-flatpak-'+re.escape(app_id)+r'-\d+\.scope$')
    pids=[]
    try: processes=list(Path(proc_root).glob('[0-9]*'))[:65536]
    except OSError: return []
    for process in processes:
        try:
            if any(marker in (process/'cmdline').read_bytes()[:4096] for marker in ROOM_SERVER_MARKERS): continue
            cgroup=(process/'cgroup').read_bytes()[:8192].decode(errors='replace')
        except OSError: continue
        if any(scope.search(line.strip()) for line in cgroup.splitlines()) and process.name.isdigit():
            pids.append(int(process.name))
    return sorted(pids)


def close_flatpak_app(app_id: str, timeout: float = 10.0, pids=None, signal_pid=None, alive=None, sleep=None, clock=None,
                      force=None) -> dict:
    """Console review, 12/12/2026, point 9: « Fermer PPSSPP et lancer ». Close an emulator the player cannot reach in Game
    Mode, cleanly: SIGTERM to the processes of its own scope (it saves its settings and memory cards on the way out), a
    bounded wait, and only then SIGKILL through ``flatpak kill`` (stop_flatpak_app). Nothing outside that scope."""
    import os as _os
    import signal as _signal
    import time as _time
    if not app_id or not _FLATPAK_APP_ID.fullmatch(app_id):
        return {'ok':False,'reason':'invalid_app_id','forced':False}
    pids=pids or flatpak_app_pids
    signal_pid=signal_pid or _os.kill
    alive=alive or flatpak_app_running
    sleep=sleep or _time.sleep
    clock=clock or _time.monotonic
    force=force or stop_flatpak_app
    targets=pids(app_id)
    if not targets and not alive(app_id):
        return {'ok':True,'already_stopped':True,'forced':False,'terminated':0}
    sent=0
    for pid in targets:
        try: signal_pid(pid,_signal.SIGTERM);sent+=1
        except OSError: pass
    deadline=clock()+max(0.5,min(float(timeout),30.0))
    while alive(app_id):
        if clock()>=deadline:
            result=force(app_id)
            return {'ok':bool(result.get('ok')),'forced':True,'terminated':sent,
                    **({'reason':result.get('reason')} if not result.get('ok') else {})}
        sleep(0.25)
    return {'ok':True,'forced':False,'terminated':sent}
