"""Decky entry point. No root privileges and no external API credentials required."""
from __future__ import annotations
import asyncio
import os
import signal
import threading
import time
from pathlib import Path
from functools import partial
# Decky Loader adds the plugin's py_modules directory to sys.path.
from romdeck.service import Service
from romdeck.update import PluginUpdater
from romdeck.startup import ServiceStarter, ServiceUnavailable

# 19/12/2026: Decky kills a plugin 5 s after asking it to stop; the whole unload is waited for this long at most.
# 22/12/2026: 4.5 s left no room for the process exit that follows; Service.close takes 0.6 s at most and every worker
# is a daemon thread (romdeck/workers.py), so the backend is gone well within one second.
UNLOAD_SECONDS=0.8
# 27/12/2026: Decky Loader (3.3.1 to 4.0.1) stops a plugin by sending SIGTERM, then closing its socket. Decky's own
# SIGTERM handler is an event loop handler, and once the socket is closed the plugin's loop spins on an empty read
# without ever running it: `_unload` was never called and the backend was killed 5 s later. ROMDeck answers SIGTERM
# itself, from the signal, waits for its stop this long at most, then leaves.
STOP_SIGNAL_SECONDS=2.5
_STOP_GUARD=threading.Lock()   # held only to mark a stop as started, never inside a signal handler
_exit_process=os._exit

try:
    import decky
except ImportError:
    decky=None

# Audit v3 B-04: these open a connection (GameSourceHub, Flathub, GitHub, the plugin's repository) and can
# wait 15 to 30 s; they run on `net_pool` so the panel and the library never wait behind them.
NETWORK_FUNCTIONS = frozenset({
    'Service.game_metadata_refresh','Service.store_status','Service.store_games','Service.store_facets',
    'Service.store_detail','Service.store_supplements','Service.store_supplement_preview',
    'Service.install_store_supplement','Service.releases','Service.refresh_catalog',
    'Service.store_release_preview','Service.store_acquisition_preview','Service.acquire_store_release',
    'Service.download_store_release','Service.system_assets','Service.system_asset_preview',
    'Service.system_asset_install','Service.system_asset_import_preview','Service.system_asset_import',
    'Service.core_components','Service.core_component_preview',
    'Service.core_component_install','Service.emulator_install_preview','Service.emulator_install',
    'Service.emulator_update_preview','Service.emulator_update','Service.refresh_missing_covers',
    'Service.steam_artwork','Service.steam_icon','PluginUpdater.check','PluginUpdater.install',
    'Service.emulators_update_check','Service.emulators_update_all','Service.refresh_game_patches',
    'Service.romm_configure','Service.romm_platforms','Service.romm_games','Service.romm_install',
    'Service.debrid_configure','Service.debrid_test','Service.debrid_phone_finish',
    # Robustness review (24/12/2026): public rooms and their round trips, updates and DLC (GameSourceHub), a job
    # retried (its preview reads the network again) and the Kyty release check held the local threads.
    'Service.public_lobbies','Service.public_lobby_pings','Service.join_public_lobby','Service.game_supplements',
    'Service.game_supplement_preview','Service.install_game_supplement','Service.job_retry',
    'Service.kyty_check_release',
})
# A DeckLink join may wait for its host for minutes: it has workers of its own.
JOIN_FUNCTIONS = frozenset({'Service.decklink_join'})


def network_function(function) -> bool:
    return getattr(function,'__qualname__','') in NETWORK_FUNCTIONS


# Lot 8 (19/11/2026): every RPC probed with hostile arguments (None, lists, dicts, 2**63, …);
# 51 of 109 let a raw OverflowError, ProgrammingError, TypeError or AttributeError reach the
# player. Arguments are checked once, here, by name, before any method runs.
_TEXT_PARAMS = frozenset({'adapter','nick','artifact_id','catalog_revision','component','component_id','confirmation_token',
    'content_type','controller_layout','core_id','emulator','enforcement','expected_sha256','game_id','genre','id',
    'installed_source_id','key','kind','known_asset_key','language','ownership','payload_sha256','presence',
    'preview_token','profile','query','quick','region','release_id','required_version','requirement_id','rom_id','row_id',
    'snapshot_id','sort','source','source_id','supplement_id','system','tag','token','purpose','entry_id','nonce','error','answer',
    'patch_id','address','provider','digest','file_name','n64_order','lang'})
_PATH_PARAMS = frozenset({'executable','folder','path','root','roms','source_path','target'})
_INT_PARAMS = {'limit':(0,500),'offset':(0,10_000_000),'controller_count':(0,16),
               'steam_appid':(0,0xffffffff),'app_id':(0,0xffffffff),'platform_id':(1,2**31-1),'romm_id':(1,2**31-1)}
_BOOL_PARAMS = frozenset({'automatic','available_only','enabled','force','has_candidates','include_games','include_unfinished',
                          'mine','replace','steam_removed','steam_running','allow_link'})
_LIST_PARAMS = frozenset({'args','controller_layouts','controller_mappings','controller_order','controller_tunings',
                          'selected_requirement_ids','ids','game_ids'})
# {setting id: value} of the emulator settings page (24/11/2026): short texts only, checked again by the schema.
_DICT_PARAMS = frozenset({'changes'})


def _rpc_argument(name, value, has_default):
    def refuse(): raise ValueError(f'Paramètre RPC invalide : {name}')
    if name in _TEXT_PARAMS or name in _PATH_PARAMS:
        if value is None and has_default: return ''
        if not isinstance(value,str) or len(value)>(4096 if name in _PATH_PARAMS else 512) or '\x00' in value: refuse()
        return value
    if name in _INT_PARAMS:
        if isinstance(value,bool): refuse()
        if isinstance(value,float) and value.is_integer(): value=int(value)
        if isinstance(value,str) and value.isdigit() and len(value)<12: value=int(value)
        low,high=_INT_PARAMS[name]
        if not isinstance(value,int) or not low<=value<=high: refuse()
        return value
    if name=='at':
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not 0<=value<2**53: refuse()
        return value
    if name in _BOOL_PARAMS:
        if isinstance(value,bool): return value
        if value in (0,1) and not isinstance(value,float): return bool(value)
        refuse()
    if name in _DICT_PARAMS:
        if (not isinstance(value,dict) or len(value)>32
                or any(not isinstance(k,str) or not isinstance(v,str) or len(k)>64 or len(v)>128 for k,v in value.items())): refuse()
        return value
    if name in _LIST_PARAMS:
        if value is None: return None
        if not isinstance(value,list) or len(value)>64: refuse()
        return value
    return value


def _checked(method):
    import functools,inspect
    signature=inspect.signature(method)
    @functools.wraps(method)
    async def call(self,*args,**kwargs):
        try: bound=signature.bind(self,*args,**kwargs)
        except TypeError: raise ValueError('Nombre d’arguments RPC invalide') from None
        for name,value in list(bound.arguments.items())[1:]:
            parameter=signature.parameters[name]
            if parameter.kind in (parameter.VAR_POSITIONAL,parameter.VAR_KEYWORD): continue
            bound.arguments[name]=_rpc_argument(name,value,parameter.default is not parameter.empty)
        return await method(*bound.args,**bound.kwargs)
    return call


class Plugin:
    async def _main(self):
        if decky:
            base=Path(decky.DECKY_PLUGIN_RUNTIME_DIR) if hasattr(decky,'DECKY_PLUGIN_RUNTIME_DIR') else Path(decky.DECKY_RUNTIME_DIR)
            home=Path(decky.DECKY_USER_HOME)
        else:
            base=Path.home()/'.local/share/romdeck'
            home=Path.home()
        settings=(Path(decky.DECKY_PLUGIN_SETTINGS_DIR) if decky and hasattr(decky,'DECKY_PLUGIN_SETTINGS_DIR')
                  else base/'settings')
        version=__import__('json').loads((Path(__file__).parent/'plugin.json').read_text())['version']
        # Console review, 12/12/2026, point 20: the day's Decky log was empty, without a start line or a version.
        if decky and hasattr(decky,'logger'): decky.logger.info('ROMDeck %s démarré',version)
        if decky: self._install_stop_signal()
        self.updater=PluginUpdater(Path(__file__).parent,settings,'ROMDeck','GaetRekt/ROMDeck',version)
        loop=asyncio.get_running_loop()
        def build():
            service=Service(base,home,default_locations=True)
            self._wire_events(service,loop)
            return service
        # Audit (07/12/2026): SQLite, migrations and profile rewrites run in a thread with a time bound;
        # until the Service exists `health` reports starting/error and every other RPC a readable message.
        log=decky.logger.error if decky and hasattr(decky,'logger') else None
        self._starter=ServiceStarter(build,log=log,on_ready=lambda service: setattr(self,'service',service))
        self.service=ServiceUnavailable(self._starter)
        self._starter.start()
        # 19/12/2026: Decky runs with KillMode=process; a restart could leave this backend behind. It watches the
        # Decky that started it (PID and start time) and leaves, with its children, when that Decky is gone.
        if decky:
            from romdeck.parent_watch import ParentWatch
            self._parent_watch=ParentWatch(self._parent_gone).start_thread()

    def _parent_gone(self):
        from romdeck.parent_watch import stop_children
        if decky and hasattr(decky,'logger'): decky.logger.warning('ROMDeck: Decky Loader gone, this backend stops')
        try:
            service=getattr(self,'service',None)
            if service is not None and hasattr(service,'close'): service.close(budget=2.0)
        except Exception: pass
        stop_children()
        os._exit(0)

    def _wire_events(self,service,loop):
        # Audit E-01: a change only the backend sees (end of a prerequisite job during a game)
        # reaches the frontend by a Decky event, which relays it to DeckLink on window.
        if decky and hasattr(decky,'emit'):
            def relay(detail):
                loop.call_soon_threadsafe(lambda: asyncio.ensure_future(decky.emit('presence',detail)))
            service.on_presence=relay
            def launch(detail):
                loop.call_soon_threadsafe(lambda: asyncio.ensure_future(decky.emit('netplay-launch',detail)))
            service.on_launch=launch
            def netplay_end(detail):
                loop.call_soon_threadsafe(lambda: asyncio.ensure_future(decky.emit('netplay-ended',detail)))
            service.on_netplay_end=netplay_end
            def netplay_join(detail):
                loop.call_soon_threadsafe(lambda: asyncio.ensure_future(decky.emit('netplay-joined',detail)))
            service.on_netplay_join=netplay_join
            def shortcut(detail):
                loop.call_soon_threadsafe(lambda: asyncio.ensure_future(decky.emit('shortcut-request',detail)))
            service.on_shortcut=shortcut

    async def _unload(self):
        # Decky kills a plugin 5 s after asking it to stop. Every step is bounded inside Service.close (0.6 s), and
        # the whole stop runs in its own daemon thread waited for UNLOAD_SECONDS at most: a step that never returns
        # cannot hold Decky, and nothing left running delays the process exit (22/12/2026).
        # Decky Loader 4.0.0 (test machine, 22/12/2026): once `_unload` yields, Decky may never resume it (an awaited
        # sleep ended with the SIGKILL 5 s later). Nothing here awaits: the stop is synchronous.
        report=self._stop()
        if report and decky and hasattr(decky,'logger'):
            level=decky.logger.warning if report.get('remainingWorkers') or report.get('timedOut') else decky.logger.info
            level('ROMDeck unload: %s',report)

    def _stop(self,budget=UNLOAD_SECONDS):
        """The whole stop, synchronous and run once: parent watch, service start, then self.service.close() in a daemon
        thread joined for `budget` at most. A second call waits for the first one's close within its own budget and
        returns None. Logs nothing: the caller may be a thread while the main thread is held by a signal."""
        with _STOP_GUARD:
            worker=getattr(self,'_stop_worker',None)
            first=not getattr(self,'_stop_started',False)
            self._stop_started=True
        if not first:
            if worker is not None: worker.join(budget)
            return None
        watch=getattr(self,'_parent_watch',None)
        if watch: watch.stop()
        starter=getattr(self,'_starter',None)
        if starter: starter.stop()
        if not getattr(self,'service',None): return {}
        done={}
        def stop():
            try: done['report']=self.service.close()
            except Exception as error: done['report']={'error':type(error).__name__}
        worker=threading.Thread(target=stop,name='romdeck-unload',daemon=True)
        self._stop_worker=worker
        worker.start()
        worker.join(budget)
        return done.get('report') or {'timedOut':True,'seconds':budget}

    def _install_stop_signal(self):
        """Answer SIGTERM from the signal itself (27/12/2026): Decky's handler is left to an event loop that no longer
        turns once Decky has closed the socket. Only the main thread may install it."""
        log=decky.logger if decky and hasattr(decky,'logger') else None
        if threading.current_thread() is not threading.main_thread():
            if log: log.warning('ROMDeck: stop signal handler not installed (not on the main thread)')
            return False
        try:
            signal.signal(signal.SIGTERM,self._on_stop_signal)
        except Exception as error:
            if log: log.warning('ROMDeck: stop signal handler not installed: %s',error)
            return False
        return True

    def _on_stop_signal(self,signum=None,frame=None):
        # Runs on the main thread between two bytecodes, possibly in the middle of anything: it takes no lock itself,
        # runs the stop in a daemon thread waited for STOP_SIGNAL_SECONDS at most, then leaves the process.
        if getattr(self,'_stop_signal_seen',False): return
        self._stop_signal_seen=True
        log=decky.logger if decky and hasattr(decky,'logger') else None
        if log: log.info('ROMDeck: stop requested by Decky (SIGTERM), stopping')
        done={}
        def run():
            try: done['report']=self._stop()
            except Exception as error: done['report']={'error':type(error).__name__}
        worker=threading.Thread(target=run,name='romdeck-stop-signal',daemon=True)
        worker.start()
        worker.join(STOP_SIGNAL_SECONDS)
        report=done['report'] if 'report' in done else {'timedOut':True,'seconds':STOP_SIGNAL_SECONDS}
        if log:
            try: log.info('ROMDeck stopped on SIGTERM: %s',report if report is not None else {'alreadyStopping':True})
            except Exception: pass
        _exit_process(0)

    def _service_status(self):
        starter=getattr(self,'_starter',None)
        if starter: return starter.status()
        return {'state':'ready','code':'ready','message':'','detail':'','attempts':0,'elapsedMs':0,'retryable':False}

    async def _worker(self,function,*args):
        if getattr(function,'__qualname__','') in JOIN_FUNCTIONS and getattr(self.service,'join_workers',None) is not None:
            pool=self.service.join_workers
        else:
            pool=self.service.net_pool if network_function(function) else self.service.rpc_pool
        future=pool.submit(partial(function,*args))
        return await asyncio.wrap_future(future)

    async def health(self):
        # answers even when the Service could not be built, with its state and a readable message.
        status=self._service_status()
        if status['state']!='ready': return {'service':status}
        overview=await self._worker(self.service.overview)
        return {**overview,'service':status} if isinstance(overview,dict) else overview
    async def retry_service(self):
        starter=getattr(self,'_starter',None)
        if starter: starter.start()
        return self._service_status()
    async def get_settings(self): return self.service.get_settings()
    async def set_setting(self,key:str,value): return await self._worker(self.service.set_setting,key,value)
    async def get_shortcuts_to_create(self): return await self._worker(self.service.shortcuts_to_create)
    async def get_steam_page_info(self,app_id): return await self._worker(self.service.steam_page_info,app_id)
    async def get_steam_icon(self,rom_id): return await self._worker(self.service.steam_icon,rom_id)
    async def get_friend_version(self,game_id): return await self._worker(self.service.friend_version,game_id)
    async def get_public_lobby_pings(self,rom_id): return await self._worker(self.service.public_lobby_pings,rom_id)
    async def dolphin_netplay_start(self,rom_id): return await self._worker(self.service.dolphin_netplay_start,rom_id)
    async def phone_entry_start(self,purpose): return await self._worker(self.service.phone_entry_start,purpose)
    async def phone_entry_status(self,entry_id): return self.service.phone_entry_status(entry_id)
    async def phone_entry_stop(self,entry_id=''): return self.service.phone_entry_stop(entry_id)
    async def configure_detected_storage(self,roms:str):
        return await self._worker(self.service.configure_detected_storage,roms)
    async def list_systems(self): return await self._worker(self.service.list_systems)
    async def get_library(self,query='',system='',limit=80,offset=0,presence='',quick=''):
        return await self._worker(self.service.library,query,system,limit,offset,presence,quick)
    async def get_library_count(self,query='',system='',presence='',quick=''):
        return await self._worker(self.service.library_count,query,system,presence,quick)
    async def get_recently_added(self,limit=8): return await self._worker(self.service.recently_added,limit)
    async def get_recent_games(self,limit=6):
        return await self._worker(self.service.recent_games,limit)
    async def locate_missing_rom(self,rom_id):
        return await self._worker(self.service.locate_missing_rom,rom_id)
    async def relink_missing_rom(self,rom_id,token):
        return await self._worker(self.service.relink_missing_rom,rom_id,token)
    async def get_library_item(self,rom_id):
        return await self._worker(self.service.library_item,rom_id)
    async def refresh_game_metadata(self,rom_id):
        return await self._worker(self.service.game_metadata_refresh,rom_id)
    async def get_catalog(self,query='',system='',limit=80,offset=0):
        return await self._worker(self.service.catalog,query,system,limit,offset)
    async def get_store_status(self):
        return await self._worker(self.service.store_status)
    async def get_store_games(self,query='',system='',region='',language='',source='',genre='',sort='title',available_only=False,has_candidates=False,limit=24,offset=0,catalog_revision=''):
        return await self._worker(self.service.store_games,query,system,region,language,source,genre,sort,available_only,has_candidates,limit,offset,catalog_revision)
    async def get_system_assets(self,system='',content_type='bios',limit=24,offset=0,mine=False):
        return await self._worker(self.service.system_assets,system,content_type,limit,offset,bool(mine))
    async def preview_system_asset_install(self,requirement_id,system='',content_type='bios',emulator=''):
        return await self._worker(self.service.system_asset_preview,requirement_id,system,content_type,emulator)
    async def install_system_asset(self,requirement_id,preview_token,system='',content_type='bios',emulator=''):
        return await self._worker(self.service.system_asset_install,requirement_id,preview_token,system,content_type,emulator)
    async def preview_system_asset_import(self,requirement_id,system,content_type,source_path):
        return await self._worker(self.service.system_asset_import_preview,requirement_id,system,content_type,source_path)
    async def import_system_asset(self,requirement_id,system,content_type,source_path,preview_token):
        return await self._worker(self.service.system_asset_import,requirement_id,system,content_type,source_path,preview_token)
    async def get_store_facets(self,system=''):
        return await self._worker(self.service.store_facets,system)
    async def get_store_detail(self,game_id,lang=''):
        return await self._worker(self.service.store_detail,game_id,lang)
    async def get_store_shortcut(self,game_ids=None):
        return await self._worker(self.service.store_shortcut,game_ids)
    async def get_store_supplements(self,release_id,game_id,catalog_revision,source='',kind='all',limit=24,offset=0):
        return await self._worker(self.service.store_supplements,release_id,game_id,catalog_revision,source,kind,limit,offset)
    async def get_game_supplements(self,rom_id,kind='all',offset=0):
        return await self._worker(self.service.game_supplements,rom_id,kind,offset)
    async def preview_game_supplement(self,rom_id,release_id,supplement_id,source_id=''):
        return await self._worker(self.service.game_supplement_preview,rom_id,release_id,supplement_id,source_id)
    async def install_game_supplement(self,rom_id,release_id,supplement_id,source_id,preview_token):
        return await self._worker(self.service.install_game_supplement,rom_id,release_id,supplement_id,source_id,preview_token)
    async def preview_remove_game_supplement(self,rom_id,supplement_id):
        return await self._worker(self.service.game_supplement_remove_preview,rom_id,supplement_id)
    async def remove_game_supplement(self,rom_id,supplement_id,preview_token):
        return await self._worker(self.service.remove_game_supplement,rom_id,supplement_id,preview_token)
    async def preview_store_supplement(self,release_id,supplement_id,system,game_id,catalog_revision,source=''):
        return await self._worker(self.service.store_supplement_preview,release_id,supplement_id,system,game_id,catalog_revision,source)
    async def install_store_supplement(self,release_id,supplement_id,system,game_id,catalog_revision,source,preview_token):
        return await self._worker(self.service.install_store_supplement,release_id,supplement_id,system,game_id,catalog_revision,source,preview_token)
    async def get_releases(self,game_id,kind='base',installed_source_id=''):
        return await self._worker(self.service.releases,game_id,kind,installed_source_id)
    async def start_scan(self,root): return await self._worker(self.service.scan,root)
    async def refresh_catalog(self,force=False): return await self._worker(self.service.refresh_catalog,force)
    # Audit v3 B-03: SQLite and JSON decoding off Decky's event loop.
    async def list_jobs(self): return await self._worker(self.service.job_list)
    async def cancel_job(self,id): return self.service.job_cancel(id)
    async def retry_job(self,id): return await self._worker(self.service.job_retry,id)
    async def dismiss_jobs(self,ids): return await self._worker(self.service.job_dismiss,ids)
    async def import_rom(self,path,system,replace=False,expected_sha256=''):
        return await self._worker(self.service.install,path,system,replace,expected_sha256)
    async def preview_store_release_install(self,release_id,system,game_id,source_id=''):
        return await self._worker(self.service.store_release_preview,release_id,system,game_id,source_id)
    async def preview_store_release_acquisition(self,release_id,system,game_id,artifact_id='',source_id='',selected_requirement_ids=None):
        return await self._worker(self.service.store_acquisition_preview,release_id,system,game_id,artifact_id,source_id,selected_requirement_ids or [])
    async def acquire_store_release(self,release_id,system,game_id,artifact_id,preview_token,source_id='',selected_requirement_ids=None):
        return await self._worker(self.service.acquire_store_release,release_id,system,game_id,artifact_id,preview_token,source_id,selected_requirement_ids or [])
    async def download_store_release(self,release_id,system,game_id,preview_token,source_id=''):
        return await self._worker(self.service.download_store_release,release_id,system,game_id,preview_token,source_id)
    async def list_emulators(self): return await self._worker(self.service.emulator_list)
    async def picked_path_kind(self,path): return await self._worker(self.service.picked_path_kind,path)
    async def choose_emulator(self,system,executable,args):
        return await self._worker(self.service.emulator_choose,system,executable,args)
    async def auto_configure_emulator(self,system):
        return await self._worker(self.service.emulator_auto,system)
    async def get_system_retroarch_cores(self,system):
        return await self._worker(self.service.system_retroarch_cores,system)
    async def choose_system_retroarch_core(self,system,core_id):
        return await self._worker(self.service.system_retroarch_core_choose,system,core_id)
    async def get_core_components(self,system):
        return await self._worker(self.service.core_components,system)
    async def preview_core_component_install(self,component_id,system):
        return await self._worker(self.service.core_component_preview,component_id,system)
    async def install_core_component(self,component_id,system,preview_token):
        return await self._worker(self.service.core_component_install,component_id,system,preview_token)
    async def get_emulator_settings(self,system): return await self._worker(self.service.emulator_settings_list,system)
    async def preview_emulator_settings(self,adapter,changes): return await self._worker(self.service.emulator_settings_preview,adapter,changes)
    async def apply_emulator_settings(self,adapter,preview_token): return await self._worker(self.service.emulator_settings_apply,adapter,preview_token)
    async def preview_emulator_settings_restore(self,adapter): return await self._worker(self.service.emulator_settings_restore_preview,adapter)
    async def restore_emulator_settings(self,adapter,preview_token): return await self._worker(self.service.emulator_settings_restore,adapter,preview_token)
    async def get_game_emulators(self,rom_id):
        return await self._worker(self.service.game_emulators,rom_id)
    async def choose_game_emulator(self,rom_id,adapter=''):
        return await self._worker(self.service.game_emulator_choose,rom_id,adapter)
    async def choose_game_retroarch_core(self,rom_id,core_id):
        return await self._worker(self.service.game_retroarch_core_choose,rom_id,core_id)
    async def preview_emulator_install(self,system,adapter=''):
        return await self._worker(self.service.emulator_install_preview,system,adapter)
    async def install_emulator(self,system,preview_token):
        return await self._worker(self.service.emulator_install,system,preview_token)
    async def preview_emulator_update(self,system):
        return await self._worker(self.service.emulator_update_preview,system)
    async def update_emulator(self,system,preview_token):
        return await self._worker(self.service.emulator_update,system,preview_token)
    async def game_readiness(self,rom_id): return await self._worker(self.service.game_readiness,rom_id)
    async def get_game_version_compatibility(self,rom_id):
        return await self._worker(self.service.game_version_compatibility,rom_id)
    async def set_game_version_requirement(self,rom_id,requirement_id,kind,component,required_version,source,enforcement='block'):
        return await self._worker(self.service.game_version_requirement_set,rom_id,requirement_id,kind,
                                  component,required_version,source,enforcement)
    async def remove_game_version_requirement(self,rom_id,requirement_id):
        return await self._worker(self.service.game_version_requirement_remove,rom_id,requirement_id)
    async def get_controller_plan(self,rom_id,controller_count=0):
        return await self._worker(self.service.game_controller_plan,rom_id,controller_count)
    async def prepare_game_controllers(self,rom_id,controller_count=0,controller_order=None,controller_layout='standard',controller_layouts=None,controller_mappings=None,controller_tunings=None):
        return await self._worker(self.service.game_controller_prepare,rom_id,controller_count,controller_order,controller_layout,controller_layouts,controller_mappings,controller_tunings)
    async def rollback_game_controllers(self,rom_id):
        return await self._worker(self.service.game_controller_rollback,rom_id)
    async def forget_game_controllers(self,rom_id):
        return await self._worker(self.service.game_controller_forget,rom_id)
    async def get_vita_firmware(self): return await self._worker(self.service.vita3k_firmware_status)
    async def install_vita_firmware(self): return await self._worker(self.service.vita3k_firmware_install)
    async def get_rpcs_firmware(self): return await self._worker(self.service.rpcs3_firmware_status)
    async def install_rpcs_firmware(self): return await self._worker(self.service.rpcs3_firmware_install)
    # 29/11/2026: Kyty PS5-Native offered as the player's choice (romdeck/kyty.py).
    async def get_kyty_status(self): return await self._worker(self.service.kyty_status)
    async def check_kyty_release(self): return await self._worker(self.service.kyty_check_release)
    async def get_controller_overlay(self,controller_count=0,steam_appid=0):
        return await self._worker(self.service.controller_overlay,controller_count,steam_appid)
    async def queue_controller_overlay_mapping(self,rom_id,controller_mappings):
        return await self._worker(self.service.controller_overlay_queue,rom_id,controller_mappings)
    async def cancel_controller_overlay_mapping(self,rom_id):
        return await self._worker(self.service.controller_overlay_cancel,rom_id)
    async def launch_game(self,rom_id): return await self._worker(self.service.game_launch,rom_id)
    async def record_game_launch(self,rom_id):
        return await self._worker(self.service.game_launch_record,rom_id)
    async def preview_uninstall_game(self,rom_id):
        return await self._worker(self.service.game_uninstall_preview,rom_id)
    async def uninstall_game(self,rom_id,preview_token,steam_removed=False):
        return await self._worker(self.service.game_uninstall,rom_id,preview_token,steam_removed)
    async def forget_library_entry(self,rom_id): return await self._worker(self.service.library_forget,rom_id)
    async def gamelist_import_preview(self): return await self._worker(self.service.gamelist_import_preview)
    async def gamelist_import(self,preview_token): return await self._worker(self.service.gamelist_import,preview_token)
    async def get_local_cover(self,rom_id): return await self._worker(self.service.local_cover,rom_id)
    async def gamelist_forget(self): return await self._worker(self.service.gamelist_forget)
    async def set_system_render(self,system,profile=''): return await self._worker(self.service.system_render_set,system,profile)
    async def get_default_locations(self): return await self._worker(self.service.default_locations)
    async def use_default_locations(self): return await self._worker(self.service.use_default_locations)
    async def preview_game_move(self,rom_id,target=''):
        return await self._worker(self.service.game_move_preview,rom_id,target)
    async def move_game(self,rom_id,target,preview_token):
        return await self._worker(self.service.game_move,rom_id,target,preview_token)
    async def preview_xbox_disc_convert(self,rom_id):
        return await self._worker(self.service.xbox_disc_convert_preview,rom_id)
    async def convert_xbox_disc(self,rom_id,preview_token):
        return await self._worker(self.service.xbox_disc_convert,rom_id,preview_token)
    async def set_emulator_save_folder(self,emulator,folder):
        return await self._worker(self.service.set_emulator_save_folder,emulator,folder)
    async def refresh_missing_covers(self,limit=4):
        return await self._worker(self.service.refresh_missing_covers,limit)
    async def get_save_locations(self): return await self._worker(self.service.save_locations)
    async def set_retroarch_save_root(self,path): return await self._worker(self.service.set_retroarch_save_root,path)
    async def preview_download_cleanup(self,include_unfinished=False):
        return await self._worker(self.service.download_cleanup_preview,include_unfinished)
    async def clean_downloads(self,preview_token,include_unfinished=False):
        return await self._worker(self.service.download_cleanup,preview_token,include_unfinished)
    async def get_launch_notice(self): return await self._worker(self.service.launch_notice)
    async def get_drive_collections(self): return await self._worker(self.service.drive_collections)
    async def import_drive_collection(self,roms): return await self._worker(self.service.import_drive_collection,roms)
    async def get_game_patches(self,rom_id): return await self._worker(self.service.game_patches,rom_id)
    async def refresh_game_patches(self,rom_id): return await self._worker(self.service.refresh_game_patches,rom_id)
    async def set_game_patch(self,rom_id,patch_id,enabled):
        return await self._worker(self.service.set_game_patch,rom_id,patch_id,enabled)
    # Optional RomM server: the token goes in, never out (get_romm_status says only whether one is configured).
    # Debrid service: the key goes in, never out (get_debrid_status says only which service has a key).
    async def get_debrid_status(self): return await self._worker(self.service.debrid_status)
    async def set_debrid_key(self,provider,key): return await self._worker(self.service.debrid_configure,provider,key)
    async def test_debrid_key(self): return await self._worker(self.service.debrid_test)
    async def forget_debrid_key(self): return await self._worker(self.service.debrid_forget)
    async def finish_debrid_phone_entry(self,entry_id): return await self._worker(self.service.debrid_phone_finish,entry_id)
    async def get_romm_status(self): return await self._worker(self.service.romm_status)
    async def set_romm_server(self,address,token=''): return await self._worker(self.service.romm_configure,address,token)
    async def forget_romm_server(self): return await self._worker(self.service.romm_forget)
    async def get_romm_platforms(self): return await self._worker(self.service.romm_platforms)
    async def get_romm_games(self,platform_id,query='',offset=0):
        return await self._worker(self.service.romm_games,platform_id,query,offset)
    async def install_romm_game(self,romm_id): return await self._worker(self.service.romm_install,romm_id)
    # a ROM for another plugin (contract in src/romHandoff.tsx); native PC ports, local catalogue.
    async def find_roms_for_request(self,system='',digest=''):
        return await self._worker(self.service.roms_for_request,system,digest)
    async def preview_rom_placement(self,rom_id,root,folder='',file_name='',allow_link=True,n64_order=''):
        return await self._worker(self.service.rom_placement_preview,rom_id,root,folder,file_name,allow_link,n64_order)
    async def place_rom_for_request(self,rom_id,root,folder='',file_name='',allow_link=True,n64_order=''):
        return await self._worker(self.service.rom_placement,rom_id,root,folder,file_name,allow_link,n64_order)
    async def get_native_ports(self,rom_id): return await self._worker(self.service.native_ports,rom_id)
    async def get_native_port_catalogue(self,system=''): return await self._worker(self.service.native_port_catalogue,system)
    async def get_setup_suggestion(self): return await self._worker(self.service.setup_suggestion)
    # 25/12/2026: one status per console, « Tout préparer » (preview, then confirmed job) and « Réparer » a game.
    async def get_systems_status(self): return await self._worker(self.service.systems_status)
    async def preview_autopilot(self,system=''): return await self._worker(self.service.autopilot_preview,system)
    async def start_autopilot(self,preview_token): return await self._worker(self.service.autopilot_start,preview_token)
    async def autofix_game(self,rom_id): return await self._worker(self.service.game_autofix,rom_id)
    async def answer_setup_suggestion(self,system,answer): return await self._worker(self.service.setup_answer,system,answer)
    async def dismiss_launch_notice(self,at): return await self._worker(self.service.launch_notice_dismiss,at)
    async def close_open_emulator(self,rom_id): return await self._worker(self.service.close_open_emulator,rom_id)
    async def get_library_duplicates(self): return await self._worker(self.service.library_duplicates)
    async def preview_backup_cleanup(self,include_games=False):
        return await self._worker(self.service.backup_cleanup_preview,include_games)
    async def clean_backups(self,preview_token,include_games=False):
        return await self._worker(self.service.backup_cleanup,preview_token,include_games)
    async def get_game_saves(self,rom_id): return await self._worker(self.service.game_saves,rom_id)
    async def set_game_save_source(self,rom_id,source=''): return await self._worker(self.service.game_save_source_set,rom_id,source)
    async def create_game_save_snapshot(self,rom_id): return await self._worker(self.service.game_save_snapshot,rom_id)
    async def preview_game_save_restore(self,rom_id,snapshot_id): return await self._worker(self.service.game_save_restore_preview,rom_id,snapshot_id)
    async def restore_game_save_snapshot(self,rom_id,snapshot_id,preview_token): return await self._worker(self.service.game_save_restore,rom_id,snapshot_id,preview_token)
    async def preview_steam_shortcut(self,rom_id):
        return await self._worker(self.service.steam_preview,rom_id)
    async def commit_steam_shortcut(self,rom_id,app_id,ownership,payload_sha256):
        return await self._worker(self.service.steam_commit,rom_id,app_id,ownership,payload_sha256)
    async def forget_steam_shortcut(self,rom_id):
        return await self._worker(self.service.steam_forget,rom_id)
    async def confirm_managed_steam_shortcut_removed(self,rom_id,app_id):
        return await self._worker(self.service.steam_removed,rom_id,app_id)
    async def get_steam_artwork(self,rom_id,kind,known_asset_key=''):
        return await self._worker(self.service.steam_artwork,rom_id,kind,known_asset_key)
    async def export_settings(self): return await self._worker(self.service.settings_export)
    async def preview_settings_import(self,path): return await self._worker(self.service.settings_import_preview,path)
    async def import_settings(self,path,token): return await self._worker(self.service.settings_import,path,token)
    async def get_steam_collection_rows(self):
        return await self._worker(self.service.steam_collection_rows)
    async def get_presence(self,steam_appid=0,controller_count=0,steam_running=False):
        return await self._worker(self.service.presence,steam_appid,controller_count,steam_running)
    async def get_decklink_activity(self,steam_appid,controller_count=0):
        return await self._worker(self.service.decklink_activity,steam_appid,controller_count)
    async def netplay_host(self,rom_id):
        return await self._worker(self.service.netplay_host,rom_id)
    async def netplay_host_internet(self,rom_id):
        return await self._worker(self.service.netplay_host_internet,rom_id)
    async def check_emulator_updates(self):
        return await self._worker(self.service.emulators_update_check)
    async def update_all_emulators(self,automatic=False):
        return await self._worker(self.service.emulators_update_all,automatic)
    async def get_emulator_update_status(self):
        return await self._worker(self.service.emulators_update_status)
    async def rollback_emulator(self,adapter):
        return await self._worker(self.service.emulator_rollback,adapter)
    async def get_public_lobbies(self,rom_id):
        return await self._worker(self.service.public_lobbies,rom_id)
    async def join_public_lobby(self,rom_id,row_id):
        return await self._worker(self.service.join_public_lobby,rom_id,row_id)
    async def dolphin_netplay_open(self,rom_id,nick=''):
        return await self._worker(self.service.dolphin_netplay_open,rom_id,nick)
    # Audit: the page's slow fallback behind the netplay-launch and shortcut-request events.
    async def get_pending_requests(self): return await self._worker(self.service.pending_requests)
    # 08/12/2026: the page tells why the shortcut a DeckLink join waits for could not be made.
    async def report_shortcut_request(self,rom_id,nonce,error=''):
        return await self._worker(self.service.shortcut_request_failed,rom_id,nonce,error)
    async def join_decklink_session(self,request):
        return await self._worker(self.service.decklink_join,request)
    async def get_decklink_invite_readiness(self,rom_id):
        return await self._worker(self.service.decklink_invite_readiness,rom_id)
    async def hash_rom(self,rom_id): return await self._worker(self.service.game_hash,rom_id)
    async def verify_library(self):
        return await self._worker(self.service.library_verify_start)
    async def verify_rom(self,rom_id): return await self._worker(self.service.game_hash_start,rom_id)
    async def pin_source(self,rom_id,source_id): return await self._worker(self.service.game_pin_source,rom_id,source_id)
    async def check_bios(self,system): return await self._worker(self.service.bios_check,system)
    async def create_diagnostic(self): return await self._worker(self.service.diagnosis)
    async def export_game_diagnostic(self,rom_id,controller_count=0):
        return await self._worker(self.service.game_diagnosis,rom_id,controller_count)
    async def game_launch_output(self,rom_id): return await self._worker(self.service.game_launch_output,rom_id)
    async def get_netplay_session_log(self,rom_id=''): return await self._worker(self.service.netplay_session_log,rom_id)
    async def get_plugin_update_status(self): return self.updater.status()
    async def check_plugin_update(self): return await self._worker(self.updater.check)
    async def install_plugin_update(self,tag='',confirmation_token=''):
        return await self._worker(self.updater.install,tag,confirmation_token)
    async def rollback_plugin_update(self): return await self._worker(self.updater.rollback)


# Lot 8: argument checks on every public RPC (see _rpc_argument).
for _name,_member in list(vars(Plugin).items()):
    if not _name.startswith('_') and asyncio.iscoroutinefunction(_member):
        setattr(Plugin,_name,_checked(_member))
