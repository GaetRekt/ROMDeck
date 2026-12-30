"""Safe provider side of the versioned DeckLink ROMDeck activity contract."""
from __future__ import annotations

from pathlib import Path
import json
import os
import pwd
import re
import subprocess
import threading
import time

from .database import Database
from .controllers import prepared_players
from .emulators import (_adapter_id, EMULATOR_ALIASES, FLATPAK_APPS, RETROARCH_CORES,
                        readiness, controller_plan)
from .systems import SYSTEMS
from .netplay import ADAPTERS as NETPLAY_ADAPTERS, LOOPBACK, hosted_session, netplay_core_refusal, netplay_engine, parse_compatibility, private_lan, retroarch_core, retroarch_core_file, retroarch_join_warnings, write_request

CONTRACT_VERSION=2
from .ryubing_ldn import PASSPHRASE

NETPLAY_LABELS={
    'retroarch':'Netplay','dolphin-emu':'Netplay','flycast':'Netplay',
    'eden':'Local Wireless','ryujinx':'LDN','ppsspp':'Ad hoc','rpcs3':'RPCN','azahar':'Local Wireless',
}
NETWORK_MULTIPLAYER={
    # A declared family is intentionally not a joinable session.  These bounded
    # capabilities let DeckLink explain what the selected runtime can do while
    # keeping room addresses, passphrases and emulator configuration private.
    'retroarch':('retroarch-netplay','netplay',True,True,False),
    'dolphin-emu':('dolphin-netplay','netplay',True,True,False),
    'flycast':('flycast-netplay','netplay',True,True,False),
    'eden':('eden-room','local-wireless',True,True,True),
    'azahar':('azahar-room','local-wireless',True,True,False),
    'ryujinx':('ryujinx-ldn','local-wireless',True,True,False),
    'ppsspp':('ppsspp-adhoc','adhoc',True,True,False),
    'rpcs3':('rpcs3-rpcn','rpcn',True,True,False),
}
_VERSION_CACHE={}
_VERSION_CACHE_LOCK=threading.Lock()
_VERSION_CACHE_TTL=300


def _emulator_identity(executable: str, args) -> dict:
    path=Path(executable);name=path.name.lower();values=[str(value) for value in (args or [])]
    app_id=''
    if name=='flatpak':
        known={item for app_ids in FLATPAK_APPS.values() for item in app_ids}
        app_id=next((value for value in values[:4] if value in known),'')
        backend='flatpak'
    elif name=='apprun' or any(part.lower().endswith('.appdir') for part in path.parts):
        backend='emudeck-appdir'
    elif path.suffix.lower()=='.appimage': backend='emudeck-appimage'
    else: backend='native'
    core=''
    for index,value in enumerate(values):
        candidate=''
        if value in ('-L','--libretro') and index+1<len(values): candidate=values[index+1]
        elif value.startswith('--libretro='): candidate=value.partition('=')[2]
        if candidate.endswith('_libretro.so'):
            identity=Path(candidate).name[:-len('_libretro.so')]
            if identity in RETROARCH_CORES: core=identity
            break
    return {'backend':backend[:32],'package':app_id[:96],'core':core[:64]}


# Room servers refuse a member of another version without a readable answer (Star Rush, test console Azahar 2125.1.2 against
# test machine 2126.2, 23/11/2026: « pas de réponse du salon »). The emulator writes its version at each start in its log; that
# is the one installation the game runs with (Flatpak data folder, or the user's own folder for an AppImage/AppDir).
ROOM_VERSION_LOGS={
    'azahar':(('.var/app/org.azahar_emu.Azahar/data/azahar-emu/log/azahar_log.txt','.local/share/azahar-emu/log/azahar_log.txt'),
              re.compile(r'Azahar Version: ([^|\r\n]+?)\s*(?:\||$)',re.M)),
    'eden':(('.var/app/dev.eden_emu.eden/data/eden/log/eden_log.txt','.local/share/eden/log/eden_log.txt'),
            re.compile(r'Eden Version: [^|\r\n]*\|\s*(\S+)',re.M)),
}

# Only Azahar's room refuses another version. Eden v0.2.1 (test console) and Eden master-1848b23121 (test machine) met in the same room
# and played local wireless on 22/11/2026 (Sniper Elite V2, Zombie Army Trilogy); refusing them (alpha.328) blocked
# Mario Kart 8 Deluxe on 23/11. Eden's version is still announced, for the record.
ROOM_VERSION_ENFORCED=('azahar',)
# Eden: announced and compared; a difference is told to the player without refusing (see join_session).
ROOM_VERSION_WARNED=('eden',)


def room_version(adapter: str, executable: str, args, home: Path | None) -> str:
    """The version the emulator wrote in its log at its last start, '' when unknown (never started, other emulator)."""
    entry=ROOM_VERSION_LOGS.get(adapter)
    if not entry or not home: return ''
    flatpak=Path(str(executable)).name=='flatpak'
    logs=[relative for relative in entry[0] if relative.startswith('.var/app/')==flatpak]
    for relative in logs:
        try:
            with (Path(home)/relative).open('rb') as stream: head=stream.read(16384).decode('utf-8','replace')
        except OSError:
            continue
        found=entry[1].search(head)
        if found: return found.group(1).strip()[:80]
    return ''


def _flatpak_version(executable: str, app_id: str, home: Path | None) -> dict:
    """Resolve an exact allowlisted Flatpak version at most once per five minutes."""
    if not home or not app_id: return {'version':'','revision':''}
    player_home=Path(home).resolve();key=(str(player_home),app_id)
    now=time.monotonic()
    with _VERSION_CACHE_LOCK:
        cached=_VERSION_CACHE.get(key)
        if cached and now-cached['at']<_VERSION_CACHE_TTL:
            return {'version':cached['version'],'revision':cached['revision']}
    try:
        stat=player_home.stat();name=pwd.getpwuid(stat.st_uid).pw_name
    except (OSError,KeyError): return {'version':'','revision':''}
    environment={'HOME':str(player_home),'USER':name,'LOGNAME':name,
                 'PATH':'/usr/local/bin:/usr/bin:/bin'}
    options=dict(stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,
                 timeout=3,check=False,env=environment)
    if os.geteuid()==0: options.update(user=stat.st_uid,group=stat.st_gid)
    def value(scope: str, flag: str) -> str:
        try: result=subprocess.run([executable,scope,'info',flag,app_id],**options)
        except (OSError,subprocess.SubprocessError): return ''
        raw=result.stdout.strip()[:160] if result.returncode==0 else ''
        return raw if raw and all(character.isprintable() for character in raw) else ''
    version=revision=''
    for scope in ('--user','--system'):
        version=value(scope,'--show-version');revision=value(scope,'--show-commit')
        if version or revision: break
    if revision and not re.fullmatch(r'[0-9a-fA-F]{40,64}',revision): revision=''
    revision=revision.lower()[:64]
    result={'version':version[:80] or (f'commit:{revision}' if revision else ''),
            'revision':revision}
    with _VERSION_CACHE_LOCK:
        _VERSION_CACHE[key]={'at':now,**result}
        if len(_VERSION_CACHE)>64:
            oldest=min(_VERSION_CACHE,key=lambda item:_VERSION_CACHE[item]['at'])
            _VERSION_CACHE.pop(oldest,None)
    return result


_PROC=Path('/proc')
# Audit (07/12/2026): under Proton or Wine there are hundreds of processes, and every one had its argv[0]
# resolved (a filesystem walk per path component), every 5 s for an adopted room and every 2 s with the panel open in
# game. Only a process whose argv[0] names an emulator (or an AppDir/AppImage) is resolved now; the others keep their
# argv[0] as written, which is what the launcher exec()s anyway. One table serves every caller for PROCESS_TABLE_SECONDS.
PROCESS_TABLE_SECONDS=1.0
_TABLE_LOCK=threading.Lock()
_TABLE_CACHE: dict = {}
_CANDIDATE_TOKENS: tuple[str,...] | None = None


def _candidate_tokens() -> tuple[str,...]:
    global _CANDIDATE_TOKENS
    if _CANDIDATE_TOKENS is None:
        tokens={alias.lower() for aliases in EMULATOR_ALIASES.values() for alias in aliases}
        try:
            from .emulator_settings import RUNNING
            tokens|={needle.lower() for needles in RUNNING.values() for needle in needles}
        except Exception: pass   # noqa: BLE001 — the aliases alone still find every emulator ROMDeck launches
        tokens|={'apprun','.appdir','.appimage'}
        _CANDIDATE_TOKENS=tuple(sorted(token for token in tokens if token))
    return _CANDIDATE_TOKENS


def process_candidate(argv0: str) -> bool:
    """Whether a process may be an emulator: its argv[0] (path included, for « X.AppDir/AppRun ») names one."""
    lowered=str(argv0).lower()
    return any(token in lowered for token in _candidate_tokens())


def clear_process_table_cache():
    with _TABLE_LOCK: _TABLE_CACHE.clear()


def process_table(proc_root=_PROC, max_age: float | None = None) -> list[tuple[str,str,tuple[str,...]]]:
    # One pass over /proc: (executable, basename, arguments) per process. The in-game panel used to re-read every
    # cmdline once per recent shortcut, twelve times every 2 s during a game (audit P-02, 18/11/2026); callers now
    # share one table, cached PROCESS_TABLE_SECONDS for the real /proc (max_age=0 reads again).
    root=Path(proc_root)
    if max_age is None: max_age=PROCESS_TABLE_SECONDS if root==_PROC else 0.0
    key=str(root)
    if max_age>0:
        with _TABLE_LOCK:
            cached=_TABLE_CACHE.get(key)
            if cached and 0<=time.monotonic()-cached[0]<max_age: return list(cached[1])
    try: entries=list(root.iterdir())
    except OSError: return []
    table=[]
    for entry in entries:
        if not entry.name.isdigit(): continue
        try:
            parts=[part.decode(errors='replace') for part in (entry/'cmdline').read_bytes().split(b'\0') if part]
            if not parts: continue
            first=Path(parts[0])
            executable=str(first.resolve()) if process_candidate(parts[0]) else str(first)
            table.append((executable,first.name.lower(),tuple(parts[1:])))
        except (OSError,ValueError,RuntimeError):
            continue
    if max_age>0:
        with _TABLE_LOCK: _TABLE_CACHE[key]=(time.monotonic(),table)
    return list(table)


def _process_active(executable: str, rom_path: str, proc_root=_PROC, adapter='custom',
                    table=None, rom_id: str='') -> bool:
    wanted_exe=str(Path(executable).resolve())
    # a process that is not an emulator candidate keeps its argv[0] unresolved; the launcher runs the
    # configured path itself, so that path matches as written too.
    written_exe=str(Path(executable))
    wanted_rom=str(Path(rom_path).resolve())
    aliases={value.lower() for value in EMULATOR_ALIASES.get(adapter,())}
    # Dolphin's netplay window has no game on its command line, only this game's session folder (-u):
    # without it a hosted room counted as « not running » and was never announced (test machine, 22/11/2026).
    session=('/netplay-data/'+rom_id+'/dolphin') if adapter=='dolphin-emu' and rom_id else ''
    for exe,name,arguments in (process_table(proc_root) if table is None else table):
        delegated=name in aliases or any(alias in name for alias in aliases)
        if (exe==wanted_exe or exe==written_exe or delegated) and (wanted_rom in arguments
                or (session and any(value.endswith(session) for value in arguments))):
            return True
    return False


_SHORTCUT_SQL='''SELECT r.*,COALESCE(ge.executable,e.executable) AS executable,
      COALESCE(ge.args_json,e.args_json) AS args_json,c.metadata_json FROM steam_shortcuts s
      JOIN roms r ON r.id=s.rom_id LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id
      LEFT JOIN emulator_choices e ON e.system=r.system
      LEFT JOIN catalog_games c ON c.id=r.catalog_game_id
      WHERE s.app_id=?'''


def _public_title(db: Database, row) -> str:
    """The name friends see: the Steam shortcut's (24/11/2026: DeckLink showed « Rejoindre · snowbros »,
    the arcade file name, and announced « Bubble Bobble » then « Bubble Bobble (USA) » for one launch)."""
    try:
        from .steam import shortcut_title
        return shortcut_title(db,dict(row)) or str(row['title'])
    except Exception:
        return str(row['title'])


def shortcut_running(db: Database, steam_appid, table) -> bool:
    # Whether the emulator of this ROMDeck shortcut runs, without the readiness work.
    try: app_id=int(steam_appid)
    except (TypeError,ValueError): return False
    rows=db.query(_SHORTCUT_SQL,(app_id,))
    if not rows: return False
    row=rows[0];executable=str(row.get('executable') or '')
    if not executable: return False
    try: args=json.loads(row.get('args_json') or '[]')
    except (TypeError,ValueError): args=[]
    return _process_active(executable,row['path'],adapter=_adapter_id(executable,args),table=table,rom_id=str(row['id']))


# 23/11/2026: « communique la version que vous avez pour prendre les mêmes à chaque fois ». The host announces
# where its exact file comes from (GameSourceHub game, release and file), in DeckLink's releaseInfo; a guest without
# the same file keeps it, and ROMDeck's store page then offers that very file (« Version de ton ami »).
SWITCH_FILE_VERSION=re.compile(r'\[v(\d{1,10})\b')
_GSH_RELEASE_PREFIX='gamesourcehub-acquisition:'
_ID=re.compile(r'[A-Za-z0-9:._-]{1,80}')


def provenance(db: Database, row) -> dict:
    """GameSourceHub game, release and file of this installed copy, from its acquisition; {} when unknown."""
    game=str(row.get('catalog_game_id') or '')
    source=str(row.get('version_source') or '')
    release=source[len(_GSH_RELEASE_PREFIX):] if source.startswith(_GSH_RELEASE_PREFIX) else ''
    digest=str(row.get('sha256') or '').lower()
    artifact=source_label=version=''
    try:
        jobs=db.query("""SELECT request_json,result_json FROM jobs WHERE kind IN ('store-acquisition-import','store-download-install')
          AND state IN ('complete','done') ORDER BY updated_at DESC LIMIT 200""")
    except Exception:
        jobs=[]
    for job in jobs:
        try: request=json.loads(job.get('request_json') or '{}');result=json.loads(job.get('result_json') or '{}')
        except (TypeError,ValueError): continue
        if not isinstance(request,dict) or not isinstance(result,dict): continue
        if digest and str(result.get('local_sha256') or '').lower()==digest or (
                release and str(request.get('release_id') or '')==release and str(request.get('game_id') or '')==game):
            release=release or str(request.get('release_id') or '');game=game or str(request.get('game_id') or '')
            artifact=str(result.get('artifact_id') or request.get('artifact_id') or '')
            acquisition=result.get('acquisition') if isinstance(result.get('acquisition'),dict) else {}
            source_label=str(acquisition.get('source') or acquisition.get('source_label') or '')
            # request['version'] is the job's own format number (1), not the game's version (test machine, 23/11/2026)
            break
    if not (_ID.fullmatch(game) and _ID.fullmatch(release)): return {}
    return {'game':game,'release':release,'artifact':artifact if _ID.fullmatch(artifact or '-') and artifact else '',
            'source':re.sub(r'[\x00-\x1f]','',source_label)[:48] or 'GameSourceHub',
            'version':re.sub(r'[\x00-\x1f]','',version)[:80]}


def provenance_text(value: dict) -> str:
    """DeckLink's releaseInfo.release (160 characters at most): « gsh game=… release=… artifact=… »."""
    if not value: return ''
    text=f"gsh game={value['game']} release={value['release']}"
    if value.get('artifact'): text+=f" artifact={value['artifact']}"
    return text[:160]


def parse_provenance(text) -> dict:
    found=dict(re.findall(r'\b(game|release|artifact)=([A-Za-z0-9:._-]{1,80})',str(text or '')[:200]))
    if not str(text or '').startswith('gsh ') or not found.get('game') or not found.get('release'): return {}
    return {'game':found['game'],'release':found['release'],'artifact':found.get('artifact','')}


FRIEND_VERSIONS_FILE='decklink-friend-versions.json'


def remember_friend_version(base: Path, value: dict, friend_version: str = '', friend_source: str = '', sha256: str = '') -> None:
    """The host's exact copy, kept for ROMDeck's store page (twenty games at most, newest first)."""
    path=Path(base)/FRIEND_VERSIONS_FILE
    try: items=json.loads(path.read_text(encoding='utf-8')) if path.is_file() else []
    except (OSError,ValueError): items=[]
    items=[item for item in items if isinstance(item,dict) and item.get('game')!=value['game']][:19]
    items.insert(0,{**value,'version':str(friend_version or '')[:80],'source':str(friend_source or value.get('source') or '')[:48],
                    'sha256':sha256 if re.fullmatch(r'[0-9a-f]{64}',sha256 or '') else '','at':int(time.time())})
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(items,ensure_ascii=False),encoding='utf-8');os.replace(tmp,path)


def friend_version(base: Path, game_id: str) -> dict:
    try: items=json.loads((Path(base)/FRIEND_VERSIONS_FILE).read_text(encoding='utf-8'))
    except (OSError,ValueError): return {}
    return next((item for item in items if isinstance(item,dict) and item.get('game')==str(game_id)),{}) if isinstance(items,list) else {}


def _ryubing_games(home, args):
    """Ryubing's `games` folder for this launch (Flatpak or native copy), where its update manager keeps updates.json."""
    from .ryubing_ldn import config_path
    return config_path(Path(home or Path.home()), args).parent / 'games'


def activity(db: Database, steam_appid, proc_root=Path('/proc'), controller_count=0,
             bios_roots=(), home: Path | None = None):
    try: app_id=int(steam_appid)
    except (TypeError,ValueError): app_id=0
    rows=db.query(_SHORTCUT_SQL,(app_id,))
    if not rows:
        return {'contractVersion':CONTRACT_VERSION,'active':False,
                'joinReason':'Jeu ROMDeck non associé à cet AppID'}
    row=rows[0]
    executable=str(row.get('executable') or '')
    try: args=__import__('json').loads(row.get('args_json') or '[]')
    except (TypeError,ValueError): args=[]
    adapter=_adapter_id(executable,args) if executable else 'custom'
    emulator_identity=_emulator_identity(executable,args) if executable else {
      'backend':'unknown','package':'','core':''}
    emulator_version=(_flatpak_version(executable,emulator_identity['package'],home)
                      if emulator_identity['backend']=='flatpak' else {'version':'','revision':''})
    if executable and adapter in ROOM_VERSION_LOGS:
        logged=room_version(adapter,executable,args,home)
        if logged: emulator_version={**emulator_version,'version':logged}
    running=bool(executable and _process_active(executable,row['path'],proc_root,adapter,rom_id=str(row['id'])))
    system=SYSTEMS.get(row.get('system'))
    digest=str(row.get('sha256') or '').lower()
    content_id='sha256:'+digest if len(digest)==64 and all(c in '0123456789abcdef' for c in digest) else ''
    netplay=NETPLAY_LABELS.get(adapter,'')
    network=NETWORK_MULTIPLAYER.get(adapter)
    ready=readiness(db,row['system'],Path(row['path']),bios_roots)
    try: game_metadata=json.loads(row.get('metadata_json') or '{}')
    except (TypeError,ValueError): game_metadata={}
    controllers=controller_plan(db,row['system'],controller_count,game_metadata,row['id'])
    configured_order=controllers.get('configuration',{}).get('order') or []
    controller_order=[int(value) for value in configured_order
                      if isinstance(value,int) and not isinstance(value,bool) and 0<=value<=15][:16]
    configuration=controllers.get('configuration',{})
    controller_layouts=[str(value)[:40] for value in configuration.get('layouts',[])[:16]
                        if isinstance(value,str)]
    controller_mappings=[str(value)[:40] for value in configuration.get('mappings',[])[:16]
                         if isinstance(value,str) and re.fullmatch(r'(standard|swap-(ab|xy|both)|face:[ABXY](,[ABXY]){3})',value)]
    controller_tunings=[{'deadzone':max(0,min(40,int(value.get('deadzone',10)))),
                         'invertY':bool(value.get('invertY')),'rumble':bool(value.get('rumble'))}
                        for value in configuration.get('tunings',[])[:16] if isinstance(value,dict)]
    missing=[str(item.get('code') or '')[:80] for item in ready.get('feedback',[])
             if item.get('code')][:8]
    version_compatibility=ready.get('versionCompatibility') or {}
    version_requirements=[{
        'kind':str(item.get('kind') or '')[:16],
        'component':str(item.get('component') or '')[:80],
        'requiredVersion':str(item.get('requiredVersion') or '')[:80],
        'source':str(item.get('source') or '')[:120],
        'enforcement':str(item.get('enforcement') or '')[:16],
        'state':str(item.get('state') or 'unknown')[:16],
    } for item in version_compatibility.get('requirements',[])[:16]]
    reason=(f'{netplay} pris en charge par {adapter}, mais aucune session active vérifiée'
            if netplay else f'Aucun adaptateur netplay vérifié pour {adapter}')
    # Netplay (netplay.py): a room this console hosts, published only while RetroArch listens.
    core=netplay_engine(adapter,executable,args)
    switch_title=None
    if adapter in ('eden','ryujinx'):
        from .supplements import title_version
        from .netplay import switch_title_id
        switch_title=(switch_title_id(row.get('path') or ''),
                      title_version(db,dict(row),db.path.parent,adapter,_ryubing_games(home,args) if adapter=='ryujinx' else None))
    hosted=(hosted_session(db.path.parent,str(row['id']),digest,core,running,proc_root,adapter=adapter,
                           switch_title=switch_title,core_file=retroarch_core_file(args) if adapter=='retroarch' else '')
            if core and content_id else None)
    if hosted and hosted.get('verified'):
        reason='Partie en réseau ouverte'
    elif hosted:
        reason='Partie en réseau en cours d’ouverture'
    origin=provenance(db,row)
    return {
        'contractVersion':CONTRACT_VERSION,'active':running,'game':_public_title(db,row)[:120],
        'joinReason':reason,
        'releaseInfo':{'version':(str(row.get('installed_version') or '') or origin.get('version',''))[:80],
                       'source':(origin.get('source') or str(row.get('version_source') or row.get('preferred_source_id') or ''))[:48],
                       'release':provenance_text(origin)},
        'emulationInfo':{
            'platform':system.label[:48] if system else str(row.get('system') or '')[:48],
            'emulator':adapter[:64],'emulatorVersion':emulator_version['version'],
            'emulatorRevision':emulator_version['revision'],
            'emulatorBackend':emulator_identity['backend'],
            'emulatorPackage':emulator_identity['package'],'emulatorCore':emulator_identity['core'],
            'gameId':str(row['id'])[:80],
            'contentId':content_id[:128],'region':'','netplay':netplay[:48],
            'networkMultiplayerAvailable':bool(network),
            'networkMultiplayerMode':network[1] if network else '',
            'netplayTransport':network[0] if network else '',
            # 21/11/2026 (S4 on the test console): « session inactive » while this console hosted. The values are
            # DeckLink's own (capability.ts): verified when ROMDeck checked the hosted session.
            'netplaySessionState':('verified' if hosted and hosted.get('verified') else 'active_unverified' if hosted
                                   else 'inactive' if network else 'unavailable'),
            'netplayJoinSupport':('verified' if hosted and hosted.get('verified') else 'adapter_required' if network
                                  else 'unavailable'),
            'netplayRequiresSameGameVersion':bool(network and network[2]),
            'netplayRequiresSameEmulatorVersion':bool(network and network[3]),
            'netplayCrossEmulator':bool(network and network[4]),
            'readinessState':str(ready.get('state') or 'unknown')[:32],
            'gameVersionCompatibility':{
                'state':str(version_compatibility.get('state') or 'not_required')[:16],
                'blocking':bool(version_compatibility.get('blocking')),
                'installedVersion':str(version_compatibility.get('installedVersion') or '')[:80],
                'installedVersionSource':str(version_compatibility.get('installedVersionSource') or '')[:120],
                'requirements':version_requirements,
            },
            'missing':missing,
            'controllerCount':controllers['detected'],
            'controllerMode':str(controllers.get('mode') or '')[:32],
            'maxLocalPlayers':controllers['maxLocalPlayers'],
            'gameMaxLocalPlayers':controllers.get('gameMaxLocalPlayers',0),
            'effectiveMaxLocalPlayers':controllers.get('effectiveMaxLocalPlayers',0),
            'controllerSetupRequired':bool(controllers['setupRequired']),
            'controllerCanReorder':bool(controllers.get('canReorder')),
            'controllerProfileState':str(controllers.get('configuration',{}).get('state') or 'not_prepared')[:32],
            'controllerProfilePlayers':int(controllers.get('configuration',{}).get('players') or 0),
            'controllerProfileOrder':controller_order,
            'controllerProfileLayout':str(controllers.get('configuration',{}).get('layout') or 'standard')[:32],
            'controllerProfileLayouts':controller_layouts,
            'controllerProfileMappings':controller_mappings,
            'controllerProfileTunings':controller_tunings,
            'controllerProfileAdapter':str(controllers.get('configuration',{}).get('adapterVersion') or '')[:64],
            'controllerNote':str(controllers.get('note') or '')[:160],
        },
        'richPresence':{'status':'En jeu' if running else 'Inactif','details':{}},
        'session':hosted,
    }


def join_session(db: Database, request, home: Path | None = None):
    if not isinstance(request,dict) or request.get('contractVersion') not in (1,CONTRACT_VERSION):
        return {'ok':False,'error':'Contrat DeckLink non pris en charge'}
    session=request.get('session')
    if not isinstance(session,dict) or session.get('provider')!='romdeck':
        return {'ok':False,'error':'Session ROMDeck invalide'}
    transport=str(session.get('transport') or '')
    supported={item[0] for item in NETWORK_MULTIPLAYER.values()}|{'ppsspp-relay'}
    if transport not in supported:
        return {'ok':False,'error':'Transport netplay ROMDeck non pris en charge'}
    adapters={value[0]:name for name,value in NETPLAY_ADAPTERS.items()}
    from .netplay import PPSSPP_RELAY_TRANSPORT
    adapters[PPSSPP_RELAY_TRANSPORT]='ppsspp'
    if transport not in adapters:
        # Only RetroArch and Flycast have a verified adapter (netplay.py). Failing closed is
        # required: catalogue/netplay capability alone never proves joinability.
        return {'ok':False,'error':'Aucun adaptateur de session netplay vérifié pour ce transport'}
    wanted_adapter=adapters[transport]
    from .netplay import parse_switch_compatibility
    switch=parse_switch_compatibility(session.get('compatibilityId')) if wanted_adapter in ('eden','ryujinx') else None
    parsed=parse_compatibility(session.get('compatibilityId')) or ((switch[0],switch[2]) if switch else None)
    if not parsed:
        return {'ok':False,'error':'Session sans empreinte du jeu : impossible de vérifier que c’est le même'}
    host=str(session.get('host') or '')
    try: port=int(session.get('port') or 0)
    except (TypeError,ValueError): port=0
    # Netplay over the Internet (21/11/2026): DeckLink carries RetroArch's
    # stream through the friends' direct channel and gives the local end of its tunnel.
    tunnel=request.get('tunnel') if isinstance(request.get('tunnel'),dict) else None
    if tunnel is not None:
        try: tunnel_port=int(tunnel.get('port') or 0)
        except (TypeError,ValueError): tunnel_port=0
        # Eden's and Azahar's rooms too (22/11/2026): their « Direct Connect » fields get the tunnel's local end.
        if wanted_adapter not in ('retroarch','flycast','eden','azahar') or tunnel.get('host')!='127.0.0.1' or not 1024<=tunnel_port<=65535:
            return {'ok':False,'error':'Tunnel DeckLink invalide pour cette partie'}
        host,port=LOOPBACK,tunnel_port
    elif wanted_adapter=='ryujinx':
        # Ryubing LDN goes through Ryubing's master server, on the LAN or over the Internet: the group's passphrase is
        # what matters, not the host's address.
        if not PASSPHRASE.fullmatch(str(session.get('ldnPassphrase') or '')):
            return {'ok':False,'error':'Session Ryubing sans phrase de groupe valide'}
    elif not private_lan(host) or not 1024<=port<=65535:
        return {'ok':False,'error':'Hôte hors du réseau local : seule une partie en réseau local est prise en charge'}
    sha,core=parsed
    if switch:
        # Same Switch game (title id), whatever its container: version checked below.
        from .netplay import switch_title_id
        from .supplements import effective_version
        candidates=db.query('''SELECT r.id,r.title,r.path,r.imported_at,COALESCE(ge.executable,e.executable) AS executable,
          COALESCE(ge.args_json,e.args_json) AS args_json,s.app_id FROM roms r
          LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id LEFT JOIN emulator_choices e ON e.system=r.system
          LEFT JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.system='switch' AND r.present=1''')
        rows=[row for row in candidates if switch_title_id(row.get('path') or '')==switch[0]]
        if not rows:
            return {'ok':False,'error':'Ce jeu Switch n’est pas dans votre bibliothèque'}
        theirs=switch[1]
        # test console, 23/11/2026: the player's .xci (own 3.0.5 inside) was chosen over the base .nsp, and Eden mixed it with
        # the 4.0.1 in its NAND. The file of the host's version first, then one without an update inside.
        from .switch_nsp import content_meta_count
        # An update in Eden's NAND applies to every file of the title (test console, 23/11/2026: the base .nsp counted as v0
        # because the 4.0.1 had been installed from the .xci's page, so the .xci was still chosen).
        # Only what this console's emulator for the game runs (01/12/2026: Eden's NAND update counted for Ryubing).
        def row_args(row):
            try: return __import__('json').loads(row.get('args_json') or '[]')
            except (TypeError,ValueError): return []
        games=_ryubing_games(home,row_args(rows[0])) if wanted_adapter=='ryujinx' else None
        nand=max((effective_version(dict(row),db.path.parent,wanted_adapter,games) or 0 for row in rows),default=0)
        def version_of(row):
            found=SWITCH_FILE_VERSION.search(Path(str(row.get('path') or '')).name)
            return max(int(found.group(1)) if found else 0,nand)
        rows=sorted(rows,key=lambda row:(theirs is not None and version_of(row)!=theirs,
                                         (content_meta_count(row.get('path') or '') or 0)>1))
        versions={version_of(row) for row in rows}
        # alpha.353: update files lying in Eden's game folders no longer refuse the join. For the network session Eden
        # keeps only its NAND and SD entries (controllers.eden_hide_gamedirs, put back when Eden is closed).
        if theirs is not None and None not in versions and theirs not in versions:
            mine=max(version for version in versions if version is not None)
            return {'ok':False,'error':f'Version du jeu différente : l’hôte a la v{theirs}, cette console la v{mine}. '
                                       'Installer la même mise à jour (« Mises à jour et DLC » sur la fiche du jeu)'}
    else:
        rows=db.query('''SELECT r.id,r.title,r.imported_at,COALESCE(ge.executable,e.executable) AS executable,
          COALESCE(ge.args_json,e.args_json) AS args_json,s.app_id FROM roms r
          LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id LEFT JOIN emulator_choices e ON e.system=r.system
          LEFT JOIN steam_shortcuts s ON s.rom_id=r.id WHERE lower(r.sha256)=? AND r.present=1''',(sha,))
    if not rows:
        release_info=request.get('releaseInfo') if isinstance(request.get('releaseInfo'),dict) else {}
        origin=parse_provenance(release_info.get('release'))
        if origin:
            try: remember_friend_version(db.path.parent,origin,str(release_info.get('version') or ''),
                                         str(release_info.get('source') or ''),sha)
            except OSError: pass
            return {'ok':False,'friendVersion':origin,
                    'error':'Vous n’avez pas le même fichier que l’hôte. Ouvrez ce jeu dans ROMDeck › Découvrir : « Prendre la version de votre ami » télécharge exactement le sien'}
        return {'ok':False,'error':'Ce jeu n’est pas dans votre bibliothèque avec le même fichier que l’hôte (empreinte SHA-256)'}
    def core_of(row):
        try: args=json.loads(row.get('args_json') or '[]')
        except (TypeError,ValueError): args=[]
        executable=str(row.get('executable') or '')
        adapter=_adapter_id(executable,args) if executable else ''
        return netplay_engine(adapter,executable,args) if adapter==wanted_adapter else ''
    same=[row for row in rows if core_of(row)==core]
    if not same:
        # Ergonomics D3: the service installs and takes the host's core for this game, then joins again.
        extra={'needsCore':core,'romId':str(rows[0]['id'])} if wanted_adapter=='retroarch' and core else {}
        return {'ok':False,**extra,'error':(f'Il faut le cœur RetroArch {core}, comme chez l’hôte' if wanted_adapter=='retroarch'
                                    else 'Il faut lancer ce jeu avec Dolphin, comme chez l’hôte' if wanted_adapter=='dolphin-emu'
                                    else 'Il faut lancer ce jeu avec Eden, comme chez l’hôte' if wanted_adapter=='eden'
                                    else 'Il faut lancer ce jeu avec Azahar, comme chez l’hôte' if wanted_adapter=='azahar'
                                    else 'Il faut lancer ce jeu avec PPSSPP, comme chez l’hôte' if wanted_adapter=='ppsspp'
                                    else 'Il faut lancer ce jeu avec Ryubing, comme chez l’hôte' if wanted_adapter=='ryujinx'
                                    else 'Il faut lancer ce jeu avec Flycast, comme chez l’hôte')}
    # Switch: the best file comes first (host's version, no update inside); without its shortcut it gets one
    # rather than another file of the same title being launched (test console, 23/11/2026: base .nsp next to the player's .xci).
    chosen=(same[0] if same[0].get('app_id') is not None else None) if switch else next((row for row in same if row.get('app_id') is not None),None)
    if not chosen:
        # Just acquired: ROMDeck's page makes the shortcut a few seconds after « Import vérifié » (jobNotifier)
        newest=max((float(row.get('imported_at') or 0) for row in rows),default=0)
        if time.time()-newest<120:
            return {'ok':False,'needsShortcut':str(same[0]['id']),'error':'Le raccourci Steam de ce jeu tout juste acquis est en cours de création : réessayer dans quelques secondes'}
        return {'ok':False,'needsShortcut':str(same[0]['id']),'error':'Créer d’abord le raccourci Steam de ce jeu dans ROMDeck'}
    warning=''
    if wanted_adapter in ROOM_VERSION_WARNED:
        # Mario Kart 8 Deluxe, 23/11/2026: Eden v0.2.1 against Eden master-1848b23121 broke every race after 44 s to 2 min
        # (whoever joined left with « erreur de communication »); the same v0.2.1 on both sides ran two whole races. Sniper
        # Elite V2 and Zombie Army Trilogy did play across both versions on 22/11, so the join goes on, with the warning.
        game=request.get('game') if isinstance(request.get('game'),dict) else {}
        info=game.get('emulationInfo') if isinstance(game.get('emulationInfo'),dict) else {}
        theirs=str(info.get('emulatorVersion') or '').strip()[:80]
        try: chosen_args=json.loads(chosen.get('args_json') or '[]')
        except (TypeError,ValueError): chosen_args=[]
        mine=room_version(wanted_adapter,str(chosen.get('executable') or ''),chosen_args,Path(home or Path.home()))
        if theirs and mine and not theirs.startswith('commit:') and theirs!=mine:
            warning=(f'Versions d’Eden différentes (hôte {theirs[:40]}, cette console {mine[:40]}) : '
                     'les parties en sans-fil local peuvent se couper. La même version des deux côtés est la plus sûre')
    if wanted_adapter in ROOM_VERSION_ENFORCED:
        game=request.get('game') if isinstance(request.get('game'),dict) else {}
        info=game.get('emulationInfo') if isinstance(game.get('emulationInfo'),dict) else {}
        theirs=str(info.get('emulatorVersion') or '').strip()[:80]
        try: chosen_args=json.loads(chosen.get('args_json') or '[]')
        except (TypeError,ValueError): chosen_args=[]
        mine=room_version(wanted_adapter,str(chosen.get('executable') or ''),chosen_args,Path(home or Path.home()))
        if theirs and mine and not theirs.startswith('commit:') and theirs!=mine:
            name=wanted_adapter.capitalize()
            return {'ok':False,'error':f'Version d’{name} différente : l’hôte a {theirs}, cette console {mine}. Le salon refuse une autre version : choisir la même dans « Émulateur de ce jeu »'}
    if wanted_adapter=='retroarch':
        # two test consoles, 08/12/2026: the guest's RetroArch closed one second after its start, the core files differing
        # (same name, PicoDrive). What differs from the host is said before RetroArch starts, the join going on.
        game=request.get('game') if isinstance(request.get('game'),dict) else {}
        info=game.get('emulationInfo') if isinstance(game.get('emulationInfo'),dict) else {}
        try: chosen_args=json.loads(chosen.get('args_json') or '[]')
        except (TypeError,ValueError): chosen_args=[]
        chosen_executable=str(chosen.get('executable') or '')
        identity=_emulator_identity(chosen_executable,chosen_args) if chosen_executable else {'backend':'','package':''}
        mine=(_flatpak_version(chosen_executable,identity['package'],home)
              if identity['backend']=='flatpak' and home else {'version':'','revision':''})
        found=retroarch_join_warnings(core,session.get('sessionId'),info,retroarch_core_file(chosen_args),mine)
        if found: warning=' ; '.join(part for part in (warning,*found) if part)
    try: host_players=max(1,min(8,int(session.get('hostPlayers') or 1)))
    except (TypeError,ValueError): host_players=1
    user_dir=''
    if wanted_adapter=='dolphin-emu':
        # Dolphin's window, the host's address filled in, this game's pads as the session's (same folder as the host's).
        from .controllers import dolphin_netplay_session
        try: chosen_args=json.loads(chosen.get('args_json') or '[]')
        except (TypeError,ValueError): chosen_args=[]
        user_dir=str(dolphin_netplay_session(db,str(chosen['id']),Path(home or Path.home()),str(chosen.get('executable') or ''),chosen_args))
    from .netplay import steam_persona_name
    if wanted_adapter=='eden':
        # Eden joins from the game (« Direct Connect to Room »): the host's address is already in the dialog, and
        # ROMDeck presses its keys once the game runs (service._eden_auto_join).
        from .controllers import eden_room_prefill
        if not eden_room_prefill(Path(home or Path.home()),host,port,steam_persona_name(home)):
            return {'ok':False,'error':'Configuration d’Eden introuvable : lancer Eden une fois sur cette console'}
    if wanted_adapter=='azahar':
        # Azahar (3DS): same room model; the dialog's address and ROMDeck's shortcut to open it are written.
        from .controllers import azahar_room_prefill
        if not azahar_room_prefill(Path(home or Path.home()),host,port,steam_persona_name(home)):
            return {'ok':False,'error':'Configuration d’Azahar introuvable : lancer Azahar une fois sur cette console'}
    if wanted_adapter=='ppsspp':
        # PSP ad hoc: PPSSPP reaches the host's ad hoc server, named in ppsspp.ini for this session (ppsspp_adhoc.py).
        from .ppsspp_adhoc import prepare
        try: chosen_args=json.loads(chosen.get('args_json') or '[]')
        except (TypeError,ValueError): chosen_args=[]
        # by Internet (`ppsspp-relay`): the same public relay as the host, not the host's own address
        from .netplay import PPSSPP_RELAY_SERVER
        server=PPSSPP_RELAY_SERVER if transport==PPSSPP_RELAY_TRANSPORT else host
        if not prepare(Path(home or Path.home()),chosen_args,server,False,db.path.parent/'netplay-data'):
            return {'ok':False,'error':'Configuration de PPSSPP introuvable : lancer PPSSPP une fois sur cette console'}
    if wanted_adapter=='ryujinx':
        # The host's private group, for this session only; the player's own values come back when Ryubing closes.
        from .ryubing_ldn import prepare as ldn_prepare
        try: chosen_args=json.loads(chosen.get('args_json') or '[]')
        except (TypeError,ValueError): chosen_args=[]
        if not ldn_prepare(Path(home or Path.home()),chosen_args,db.path.parent/'netplay-data',str(session.get('ldnPassphrase'))):
            return {'ok':False,'error':'Configuration de Ryubing introuvable : lancer Ryubing une fois sur cette console'}
        return {'ok':True,'appid':int(chosen['app_id']),'romId':str(chosen['id']),'adapter':wanted_adapter,
                'restoreLdn':str(chosen.get('path') or ''),
                'notice':'Dans le jeu, ouvrir le mode sans fil local : la partie de l’ami y apparaît',
                **({'warning':warning} if warning else {})}
    write_request(db.path.parent,str(chosen['id']),'join',host,port,adapter=wanted_adapter,tunnel=tunnel is not None,
                  local_players=prepared_players(db,str(chosen['id'])),first_device=host_players+1,user_dir=user_dir,
                  nick=steam_persona_name(home)[:48] or 'ROMDeck')
    return {'ok':True,'appid':int(chosen['app_id']),'romId':str(chosen['id']),'adapter':wanted_adapter,
            **({'warning':warning} if warning else {})}


def invite_readiness(db: Database, rom_id: str, bios_roots=(), home: Path | None = None):
    """Explain, per game, what an invitation would need, without ever claiming joinability.

    Each step is verified locally. ``canInvite`` stays False until a session
    adapter is qualified for the transport: catalogue capability, a Steam
    shortcut or a matching version never prove a joinable room. The result
    carries no path, key, firmware, room address or passphrase.
    """
    rows=db.query('''SELECT r.*,COALESCE(ge.executable,e.executable) AS executable,
      COALESCE(ge.args_json,e.args_json) AS args_json,s.app_id,s.ownership
      FROM roms r LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id
      LEFT JOIN emulator_choices e ON e.system=r.system
      LEFT JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.id=?''',(str(rom_id),))
    if not rows: raise ValueError('ROM inconnue')
    row=rows[0];steps=[]
    def step(code,label,state,detail,blocking):
        steps.append({'id':code,'label':label,'state':state,'detail':str(detail)[:200],'blocking':bool(blocking)})
    executable=str(row.get('executable') or '')
    try: args=json.loads(row.get('args_json') or '[]')
    except (TypeError,ValueError): args=[]
    adapter=_adapter_id(executable,args) if executable else ''
    network=NETWORK_MULTIPLAYER.get(adapter)
    app_id=row.get('app_id')
    if app_id is None:
        step('steam','Raccourci Steam','missing',
             'Associer ou créer le raccourci Steam du jeu : DeckLink identifie la partie par son AppID',True)
    else:
        owner='créé par ROMDeck' if row.get('ownership')=='managed' else 'raccourci existant lié'
        step('steam','Raccourci Steam','ready',f'AppID {int(app_id)} · {owner}',False)
    ready=readiness(db,row['system'],Path(row['path']),bios_roots) if row.get('present') else {
        'launchable':False,'reason':'Fichier du jeu absent'}
    step('launch','Jeu lançable','ready' if ready.get('launchable') else 'blocked',
         'Prérequis vérifiés' if ready.get('launchable') else (ready.get('reason') or 'Prérequis incomplets'),
         not ready.get('launchable'))
    same_game=bool(network and network[2]);same_emulator=bool(network and network[3])
    installed=str(row.get('installed_version') or '')[:80]
    digest=str(row.get('sha256') or '').lower()
    if netplay_engine(adapter,executable,args) and re.fullmatch(r'[0-9a-f]{64}',digest):
        # Netplay (netplay.py): the guest must hold the very same file (SHA-256), stricter than
        # a version number; an unknown version label no longer blocks hosting.
        step('game_version','Version du jeu','ready','Même fichier exigé chez l’ami (empreinte SHA-256)',False)
    elif installed:
        step('game_version','Version du jeu','ready',installed,False)
    else:
        step('game_version','Version du jeu','unknown',
             'Version installée inconnue : tous les joueurs doivent avoir la même version' if same_game
             else 'Version installée inconnue',same_game)
    identity=_emulator_identity(executable,args) if executable else {'backend':'unknown','package':''}
    version=(_flatpak_version(executable,identity['package'],home)['version']
             if identity['backend']=='flatpak' else '')
    if version:
        step('emulator_version','Version de l’émulateur','ready',f'{adapter} {version}'[:120],False)
    elif adapter=='retroarch' and retroarch_core(executable,args):
        # RetroArch's netplay handshake compares core name and version itself and refuses a
        # mismatch with its own message: an unread version does not block hosting.
        step('emulator_version','Version de l’émulateur','unknown',
             'Version de RetroArch non lue : RetroArch vérifie le cœur et sa version à la connexion',False)
    elif adapter in ('eden','azahar'):
        # Eden's (and Azahar's) room server compares the network version of each player and refuses a mismatch itself.
        step('emulator_version','Version de l’émulateur','unknown',
             f'Version d’{adapter.capitalize()} non lue : le salon refuse lui-même une version incompatible à la connexion',False)
    else:
        step('emulator_version','Version de l’émulateur','unknown',
             f'Version exacte de {adapter or "l’émulateur"} non lue'
             +(' : elle doit être identique chez tous les joueurs' if same_emulator else ''),same_emulator)
    label=NETPLAY_LABELS.get(adapter,'')
    if not network:
        step('session','Session réseau','unavailable',
             f'Aucun mode réseau connu pour {adapter or "cet émulateur"}',True)
    elif adapter=='retroarch' and netplay_core_refusal(retroarch_core(executable,args),home):
        step('session','Session réseau','unavailable',netplay_core_refusal(retroarch_core(executable,args),home),True)
    elif adapter=='retroarch' and retroarch_core(executable,args):
        step('session','Session réseau','ready',
             f'Netplay RetroArch ({retroarch_core(executable,args)}) : hébergez la partie, '
             'vos amis la rejoignent depuis DeckLink avec le même fichier et le même cœur',False)
    elif adapter=='flycast' and netplay_engine(adapter,executable,args):
        step('session','Session réseau','ready',
             'Netplay Flycast (GGPO) : hébergez la partie, vos amis la rejoignent depuis DeckLink '
             'avec le même fichier et Flycast',False)
    elif adapter=='eden' and netplay_engine(adapter,executable,args):
        step('session','Session réseau','ready',
             'Salon Eden : hébergement ; ROMDeck entre dans le salon dès que le jeu a démarré, puis choisir « Sans fil local » dans le jeu ; '
             'vos amis rejoignent depuis DeckLink, réseau local seulement',False)
    elif adapter=='azahar' and netplay_engine(adapter,executable,args):
        step('session','Session réseau','ready',
             'Salon Azahar : hébergement ; ROMDeck entre dans le salon dès que le jeu a démarré, puis choisir le jeu local dans le jeu ; '
             'vos amis rejoignent depuis DeckLink, réseau local seulement',False)
    elif adapter=='ppsspp' and netplay_engine(adapter,executable,args):
        step('session','Session réseau','ready',
             'Ad hoc PPSSPP : hébergement ; ce PPSSPP sert de serveur ad hoc, puis choisir le jeu ad hoc dans le jeu ; '
             'vos amis rejoignent depuis DeckLink avec le même fichier, réseau local seulement',False)
    elif adapter=='dolphin-emu' and netplay_engine(adapter,executable,args):
        step('session','Session réseau','ready',
             'Netplay Dolphin : hébergement ; ROMDeck ouvre lui-même la salle NetPlay de Dolphin, puis « Lancer la partie NetPlay » '
             'quand vos amis sont là ; ils rejoignent depuis DeckLink, ROMDeck entre dans la salle pour eux',False)
    else:
        mode='local sans fil' if network[1]=='local-wireless' else network[1]
        step('session','Session réseau','adapter_required',
             f'{label} ({mode}) existe dans {adapter}, mais ROMDeck ne sait pas encore ouvrir ni rejoindre '
             'ce salon : invitation impossible pour l’instant',True)
    prepared=all(not item['blocking'] for item in steps if item['id']!='session')
    blocking=[item for item in steps if item['blocking']]
    hostable=prepared and not blocking and adapter in NETPLAY_ADAPTERS and bool(netplay_engine(adapter,executable,args))
    return {'contractVersion':CONTRACT_VERSION,'romId':str(row['id'])[:80],
            'steamAppId':int(app_id) if app_id is not None else None,
            'adapter':adapter[:64],'transport':network[0] if network else '',
            'mode':network[1] if network else '','canInvite':hostable,
            'state':'hostable' if hostable else 'awaiting_session_adapter' if prepared and network else 'blocked',
            'reason':blocking[0]['detail'] if blocking else '','steps':steps}


PRESENCE_CONTRACT = 1


def presence_detail(current: dict | None, app_id: int, state: str, version: str, at_ms: int, nonce: str) -> dict:
    """`deck-presence:update` detail (audit E-01, contract in DeckLink's audit of 17/11/2026).

    Only what the v2 RPC already sends: no path, session, key or room address. Joinability
    is never `ready` in an event; DeckLink confirms one by `get_decklink_activity`."""
    detail = {'contract':PRESENCE_CONTRACT,'provider':'romdeck','providerVersion':str(version)[:40],
              'at':int(at_ms),'nonce':str(nonce)[:32],'appid':int(app_id) if state!='idle' else 0,
              'state':state if state in ('running','stopped','idle') else 'idle'}
    if detail['state']!='idle' and isinstance(current,dict) and current.get('game'):
        detail['activity']={
            'game':str(current.get('game') or '')[:120],
            # A hosted session RetroArch or Flycast really listens on (21/11/2026): « possible »
            # makes DeckLink confirm it by one RPC; an event never says « ready ».
            'joinability':'possible' if isinstance(current.get('session'),dict) and current['session'].get('verified') is True else 'unavailable',
            'joinReason':str(current.get('joinReason') or '')[:160],
            'emulationInfo':current.get('emulationInfo') or {},
            'launcherInfo':None,'serverInfo':None,
            'releaseInfo':current.get('releaseInfo') or {'version':'','source':'','release':''},
        }
    return detail

