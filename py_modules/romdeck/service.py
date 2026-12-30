"""Public service shared by Decky RPC and the local test CLI."""
from __future__ import annotations
from pathlib import Path
from .workers import DaemonExecutor
import hashlib
import shutil
import json
import logging
import os
import re
import stat
import time
import uuid
import secrets
import threading
from .database import Database, open_database
from .config import Settings
from .jobs import Jobs, join_pool
from .inhibit import TransferInhibitor
from .memory import release as release_memory
from .backup_cleanup import preview as backup_cleanup_preview, clean as backup_cleanup_clean
from .scanner import scan_root,sha256_file
from .installer import import_rom,import_rom_bundle,import_rom_folder,recover_replacements
from .catalog import fetch,ingest,release_candidates
from .diagnostics import status,create_bundle
from .archive_member import plan as archive_member_plan, public as archive_member_public, install as install_archive_member
from .emulators import (controls_help,installed_emulators,invalidate_installed_emulators,emudeck_status,retroarch_save_dirs,retroarch_user_save_dirs,configure,auto_configure,readiness,launch,write_launch_layers,
                        controller_plan,upgrade_generated_profiles,emulator_choice,
                        game_emulator_options,choose_game_emulator,choose_game_retroarch_core,
                        system_retroarch_options,choose_system_retroarch_core)
from .bios import check as bios_check
from .cartridge import ensure_atari800_basic_options
from .discs import M3U_SYSTEMS, disc_number, disc_sets, playlist_for, playlist_paths, refresh_playlist
from .systems import public_systems, system_detection, SYSTEMS
from .download import download_file
from .store_errors import store_error_message
from .gsh_store import StoreClient, SnapshotMismatchError, public_diagnostic
from .retrobios import RetroBiosMetadata
from .steam import (preview as steam_preview, commit_mapping as steam_commit,
                    forget as steam_forget, confirm_managed_removed as steam_confirm_removed)
from .launcher import ensure_launcher
from .decklink import activity as decklink_activity, join_session as decklink_join, invite_readiness as decklink_invite_readiness, presence_detail, process_table, shortcut_running
from .artwork import fetch as fetch_artwork
from .controllers import (sync_launch_seals, prepare as prepare_controllers, rollback as rollback_controllers,
                          forget as forget_controllers, prepared_players,
                          status as controller_status, pending_status as controller_pending_status,
                          queue_mapping_change, cancel_mapping_change)
from .uninstall import preview as uninstall_preview, execute as uninstall_execute
from .relocate import preview as relocate_preview, relink as relocate_relink
from .switch_firmware import migrate_flat_ryujinx_firmware
from .xbox_iso import (layout as xbox_disc_layout, extract_game_partition, REDUMP_GAME_OFFSET as XBOX_GAME_OFFSET,
                       collapse_video_partition as collapse_xbox_video_partition, filesystem_type, COLLAPSE_FILESYSTEMS)
from .download_cleanup import preview as download_cleanup_preview, clean as download_cleanup
from .save_locations import emulator_save_folders
from .emulator_saves import (status as emulator_save_status, set_folder as set_emulator_save_folder,
                             NOT_CONFIGURABLE as EMULATOR_SAVE_NOT_CONFIGURABLE)
from .system_assets import (plan as system_asset_plan, public_plan as public_system_asset_plan,
                            install as install_system_asset, local_import_plan,
                            import_local as import_local_system_asset,
                            curated_items as curated_system_asset_items,
                            configure_home as configure_system_asset_home)
from .emulator_install import (plan as emulator_install_plan, install as install_emulator,
                               update_plan as emulator_update_plan, update as update_emulator,
                               prepare_eden_runtime,prepare_eden_switch_assets,prepare_portable_runtime,
                               recover_interrupted_installs,PORTABLE_APPS)
from .version_compat import (evaluate as evaluate_version_compatibility,
                             remove_requirement as remove_version_requirement,
                             replace_gamesourcehub_requirements,
                             set_requirement as set_version_requirement)
from .store_install import (plan as store_install_plan, public_plan as public_store_install_plan,
                            confirm as confirm_store_install, detected_emulator_version,
                            provider_emulator_id, provider_packaging, emulator_environment)
from .game_acquisition import (plan as game_acquisition_plan,
                               public_plan as public_game_acquisition_plan,
                               confirm as confirm_game_acquisition,
                               acquire as acquire_game_artifact)
from .game_diagnostic import export as export_game_diagnostic
from .core_components import (plan as core_component_plan, public_plan as public_core_component_plan,
                              install as install_core_component, host_architecture,
                              ensure_destination as ensure_core_destination)
from .system_asset_adapters import (plan as adapter_asset_plan,
                                    install as install_adapter_asset,
                                    remote_plan as remote_adapter_asset_plan,
                                    install_remote as install_remote_adapter_asset,
                                    switch_adapter)
from .saves import (candidates as save_candidates, create_snapshot as create_save_snapshot,
                    inspect_snapshot as inspect_save_snapshot, list_snapshots as list_save_snapshots,
                    restore as restore_save_snapshot)
from .path_policy import require_safe_content_root
from .storage import external_path_available, mount_table, require_available_content_root, storage_candidates


def migrate_managed_ps2_single_bin_rows(db: Database) -> dict:
    """Retarget alpha.129 managed CUE rows without changing their identity.

    Only ROMDeck-managed PS2 rows with exactly one safe sibling BIN qualify.
    The row id is preserved, so controller profiles and Steam links remain
    attached. User-managed/external disc layouts are never rewritten.
    """
    migrated=0;blocked=0
    rows=db.query("""SELECT id,root,path FROM roms
                     WHERE system='ps2' AND managed_file=1 AND present=1
                     AND lower(path) LIKE '%.cue'""")
    for row in rows:
        try:
            root=Path(row['root']).resolve(strict=True)
            cue=Path(row['path'])
            if cue.is_symlink() or not cue.is_file() or cue.stat().st_size>65536:
                blocked+=1;continue
            cue=cue.resolve(strict=True)
            cue.relative_to(root)
            text=cue.read_text(encoding='ascii')
            references=re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$',text,re.I|re.M)
            if len(references)!=1:
                continue
            relative=Path(references[0].replace('\\','/'))
            if (relative.is_absolute() or '..' in relative.parts or len(relative.parts)!=1
                    or relative.suffix.lower()!='.bin'):
                blocked+=1;continue
            target=cue.parent/relative.name
            if target.is_symlink() or not target.is_file():
                blocked+=1;continue
            target=target.resolve(strict=True)
            if target.parent!=cue.parent:
                blocked+=1;continue
            st=target.stat()
            from .scanner import display_title
            with db.transaction() as con:
                conflict=con.execute('SELECT id FROM roms WHERE path=? AND id<>?',
                                     (str(target),row['id'])).fetchone()
                if conflict:
                    blocked+=1;continue
                changed=con.execute('''UPDATE roms SET path=?,title=?,size=?,mtime_ns=?,
                  sha256=NULL WHERE id=? AND path=?''',
                  (str(target),display_title(target),st.st_size,st.st_mtime_ns,
                   row['id'],row['path'])).rowcount
            migrated+=int(bool(changed))
        except (OSError,UnicodeError,ValueError):
            blocked+=1
    return {'migrated':migrated,'blocked':blocked}

PRESENCE_RECHECK_SECONDS = 60.0

LAUNCH_NOTICE_SECONDS = 1800.0

def artwork_refusal_status(error) -> int:
    """The HTTP status of a definitive refusal by GameSourceHub or its media (400-499 except 408 and 429), else 0."""
    status=getattr(error,'status',None) if not hasattr(error,'code') or not isinstance(getattr(error,'code',None),int) else error.code
    try: status=int(status or 0)
    except (TypeError,ValueError): return 0
    return status if 400<=status<500 and status not in (408,429) else 0


# RetroArch's own lines when it found no display (test console, 11/12/2026, netplay guest's --verbose log).
DISPLAY_FAILURES = (b'Failed to connect to Wayland server', b'Cannot open video driver', b'video_driver_init_internal',
                    b'Failed to create KHR_display surface', b'Failed to set video mode')


def netplay_display_failure(path: Path) -> bool:
    """Whether the guest's RetroArch log of its last join ends on a display failure (read only, last 64 KiB)."""
    try:
        if path.is_symlink() or not path.is_file(): return False
        with path.open('rb') as stream:
            stream.seek(max(0,path.stat().st_size-65536)); data=stream.read(65536)
    except OSError:
        return False
    return any(marker in data for marker in DISPLAY_FAILURES)
# The launcher's own exits are technical (English, for logs): what the player reads.
LAUNCH_FAILURES = {
  'game is not launchable':'Le jeu n’est pas prêt à être lancé : ouvrez sa fiche dans ROMDeck',
  'ROMDeck database is unavailable':'La base de ROMDeck est indisponible (absente ou occupée) : ouvrez ROMDeck puis relancez le jeu',
  'game or emulator is unavailable':'Le fichier du jeu ou l’émulateur est introuvable',
  'invalid emulator profile':'Le profil d’émulateur de ce jeu est invalide : choisissez de nouveau l’émulateur sur sa fiche',
  'controller profile is unavailable':'Le profil manettes préparé est introuvable : refaites la préparation sur la fiche',
  'controller profile changed after preparation':'Le profil manettes a été modifié depuis sa préparation : refaites-la sur la fiche',
  'invalid controller profile':'Le profil manettes préparé est invalide : refaites la préparation sur la fiche',
}

class Service:
    def __init__(self, base: Path, home: Path | None = None, default_locations: bool = False):
        self.base=Path(base); self.base.mkdir(parents=True,exist_ok=True)
        self.home=Path(home or Path.home())
        configure_system_asset_home(self.home)
        self.settings=Settings(self.base/'settings.json',self.home)
        self._apply_portable_preference()
        from . import netplay as _netplay
        _netplay.NICKNAME_OVERRIDE=str(self.settings.data.get('netplay_nickname') or '')
        from . import emulators as _emulators
        _emulators.RETROARCH_MENU_COMBO=self.settings.data.get('retroarch_menu_combo',True) is not False
        _emulators.RETROARCH_UNIFORM_IMAGE=self.settings.data.get('retroarch_uniform_image',True) is not False
        _emulators.RETROARCH_TV_4X3=self.settings.data.get('retroarch_tv_4x3',True) is not False
        _emulators.RETROARCH_PLAYER_HOME=self.home
        self.replacement_recovery=recover_replacements(self.settings.data['install_root'])
        self.db,self.database_recovery=open_database(self.base/'romdeck.sqlite3')
        from .system_asset_adapters import configure_choices
        configure_choices(lambda system,db=self.db: emulator_choice(db,system))
        self.ps2_bundle_migration=migrate_managed_ps2_single_bin_rows(self.db)
        # Before any job and before the profiles are read: an emulator whose installation was cut by a stop is put back.
        try: self.emulator_recovery=recover_interrupted_installs(self.home)
        except (OSError,ValueError): self.emulator_recovery=[]
        upgrade_generated_profiles(self.db,self.home)
        self.launcher=ensure_launcher(self.db)
        # Profiles prepared before alpha.217 get their launch seal (rewritten configs).
        try: sync_launch_seals(self.db)
        except Exception: pass
        self._refresh_launch_layers()
        try: self.remount_repairs=self.repair_remounted_paths()
        except Exception: self.remount_repairs=[]
        if default_locations:
            # 17/11/2026: folders work out of the box; only empty settings are filled.
            try: self.use_default_locations(only_empty=True)
            except (OSError,ValueError): pass
        self.switch_firmware_migration=self._migrate_switch_firmware_layout()
        self.inhibitor=TransferInhibitor()
        self.jobs=Jobs(self.db,inhibitor=self.inhibitor)
        # Set by main.py to relay a presence change to the frontend (decky.emit), audit E-01.
        self.on_presence=None
        # Set by main.py: netplay asks the frontend to start a game's Steam shortcut.
        self.on_launch=None
        # Ergonomics C6: tells the page a netplay host left, the guest's RetroArch being closed.
        self.on_netplay_end=None
        # Ergonomics (review): tells the host a player joined.
        self.on_netplay_join=None
        # Set by main.py: asks ROMDeck's page to create a game's Steam shortcut (DeckLink join).
        self.on_shortcut=None
        # Audit (07/12/2026): the requests sent by on_launch/on_shortcut are kept here too, so the page
        # reads them by a slow poll when Decky's event was lost (pending_requests); each carries a nonce.
        self._pending_lock=threading.Lock()
        self._pending_launch=None
        self._pending_shortcut=None
        # 08/12/2026: why the page could not make a requested shortcut, by request nonce (shortcut_request_failed).
        self._shortcut_failures={}
        # nonce -> how many joins wait for that shortcut now (a second « Rejoindre » shares the first one's request).
        self._shortcut_waiting={}
        self._presence_timer_lock=threading.Lock()
        self._presence_timer=None
        self._presence_closing=False
        self._room_restore_lock=threading.Lock();self._room_restore_active=False
        self._room_restore_until=0.0;self._room_restore_seen=False
        self.jobs.listeners.append(self._presence_after_job)
        self.jobs.listeners.append(self._shortcut_after_job)
        self._presence_seen: dict={}
        # Audit v3 B-04: local requests (library, panel, presence) and requests that open a
        # connection (Store, catalogue, Flathub, artwork, plugin update) no longer share threads.
        # Four slow GameSourceHub reads used to leave the quick-access panel waiting.
        # 22/12/2026: daemon workers (workers.py): a request stuck on a silent server never holds the backend's exit.
        self.rpc_pool=DaemonExecutor(max_workers=3,thread_name_prefix='romdeck-rpc')
        self.net_pool=DaemonExecutor(max_workers=4,thread_name_prefix='romdeck-net')
        # A DeckLink join can wait for its host for more than two minutes: its own workers, so that it holds neither
        # the local threads nor the network ones (robustness review, 24/12/2026).
        self.join_workers=DaemonExecutor(max_workers=2,thread_name_prefix='romdeck-join')
        # Off the plugin start path (audit B-12, 18/11/2026): it read the header of every
        # Atari 800 disk before ROMDeck answered its first request.
        self.rpc_pool.submit(self._prepare_atari800_basic_disks)
        # An Eden room server left by the previous plugin run is watched again (test machine, 22/11/2026:
        # after a plugin reload the room outlived its game).
        self.rpc_pool.submit(self._adopt_eden_room)
        self.rpc_pool.submit(self._watch_room_restore,10)
        # Console review, 12/12/2026, point 2: the saves of the games with a Steam shortcut, declared to Ludusavi.
        self._ludusavi_lock=threading.Lock();self._ludusavi_report={}
        self.rpc_pool.submit(self._ludusavi_quiet)
        # the catalogue's cached answers are trimmed off the start path (robustness review, 24/12/2026).
        self.rpc_pool.submit(self._purge_store_cache)
        # 25/12/2026: the BIOS the player already has elsewhere, gathered off the start path.
        self._bios_collect_lock=threading.Lock();self._bios_collected={}
        self.rpc_pool.submit(self._collect_bios)
        # One daily copy of a sound library, in the background: a large library on a slow card never delays the start.
        if not self.database_recovery:
            from .database import rotate_copies
            self.rpc_pool.submit(rotate_copies,self.db)
        self._scan_lock=threading.Lock()
        # the first automatic check of the folders of ROMs waits two minutes: the start's own work goes first.
        self._auto_scan_at=time.monotonic()
        self._job_retry_lock=threading.Lock()
        self._emulator_preview_lock=threading.Lock()
        self._store_bootstrap_lock=threading.Lock()
        self._store_bootstrap_memo=None
        self._emulator_previews={}
        self._core_component_previews={}
        self._emulator_settings_previews={}
        self._save_restore_lock=threading.Lock()
        self._save_restore_previews={}
        self._controller_pending_stop=threading.Event()
        self._controller_pending_wake=threading.Event()
        self._controller_pending_thread=threading.Thread(
          target=self._controller_pending_loop,name='romdeck-controller-pending',daemon=True)
        self._controller_pending_thread.start()

    # 22/12/2026: Decky Loader 4.0.0 kills a backend still alive 5 s after its stop request; the whole unload, process
    # exit included, stays well under one second whatever runs (main.UNLOAD_SECONDS).
    CLOSE_BUDGET = 0.6

    def close(self, budget: float = CLOSE_BUDGET):
        """Stop within one total deadline, well under Decky's 5 s unload budget.

        Nothing here waits for a worker to finish: jobs are told to stop, helper processes started by ROMDeck's own
        jobs are stopped (never a game or an emulator), the listening sockets are closed, and every pool worker is a
        daemon thread (workers.py) the process exit does not wait for. SQLite is closed only once no ROMDeck worker
        can still use it; otherwise it is left to the process exit.
        """
        from . import owned_processes
        started=time.monotonic();deadline=started+max(0.0,float(budget));phases={}
        def left(cap):
            return max(0.0,min(cap,deadline-time.monotonic()))
        def phase(name,since):
            phases[name]=round((time.monotonic()-since)*1000)
        # 19/12/2026: what gives the console back comes first: the sleep lock goes before any wait.
        mark=time.monotonic()
        try: self.inhibitor.close()
        except Exception: pass
        phase('inhibitor',mark)
        locked=self._presence_timer_lock.acquire(timeout=0.1)
        try:
            self._presence_closing=True
            timer=self._presence_timer
        finally:
            if locked: self._presence_timer_lock.release()
        if timer is not None: timer.cancel()
        mark=time.monotonic()
        self._controller_pending_stop.set();self._controller_pending_wake.set()
        self._controller_pending_thread.join(timeout=left(0.1))
        phase('controllerPending',mark)
        remaining=['romdeck-controller-pending'] if self._controller_pending_thread.is_alive() else []
        mark=time.monotonic()
        # Jobs refuse new work and see their cancel event first, then their helper processes stop.
        self.jobs.shutdown(timeout=0.0)
        try: owned_processes.stop_all(budget=left(0.2))
        except Exception: pass
        phase('jobs',mark)
        entry=getattr(self,'_phone_entry',None)
        if entry is not None:
            try: entry.close()
            except Exception: pass
        # The sleep lock is closed again: a job that stopped during the wait may have taken it back.
        try: self.inhibitor.close()
        except Exception: pass
        mark=time.monotonic()
        self.rpc_pool.shutdown(wait=False,cancel_futures=True)
        self.net_pool.shutdown(wait=False,cancel_futures=True)
        join_workers=getattr(self,'join_workers',None)
        if join_workers is not None: join_workers.shutdown(wait=False,cancel_futures=True)
        deadline_pools=time.monotonic()+left(1.0)
        for pool in (self.jobs.pool,self.jobs.short_pool):
            remaining+=join_pool(pool,deadline_pools)
        remaining+=join_pool(self.rpc_pool,deadline_pools)
        remaining+=join_pool(self.net_pool,deadline_pools)
        if join_workers is not None: remaining+=join_pool(join_workers,deadline_pools)
        phase('rpc',mark)
        closed=False
        if not remaining:
            mark=time.monotonic()
            try: closed=self.db.close(timeout=left(0.1),checkpoint=False)
            except Exception: closed=False
            phase('database',mark)
        return {'totalMs':round((time.monotonic()-started)*1000),'phases':phases,
                'remainingWorkers':remaining[:16],'databaseClosed':closed}

    def _purge_store_cache(self):
        from .gsh_store import purge_cache
        try: return purge_cache(self.base/'store-cache')
        except Exception: return {}

    def overview(self):
        self._maybe_collect_bios()
        return {**status(self.db,self.settings.data,self.home),
                'replacement_recovery':dict(self.replacement_recovery),
                'database_recovery':dict(getattr(self,'database_recovery',{}) or {}),
                'ps2_bundle_migration':dict(self.ps2_bundle_migration)}

    def list_systems(self):
        """Static registry plus two local facts per console: profile set, games present."""
        profiles={}
        try:
            for row in self.db.query('SELECT system,executable,args_json FROM emulator_choices'):
                try: args=json.loads(row['args_json'] or '[]')
                except (TypeError,ValueError): args=[]
                profiles[row['system']]={'executable':str(row['executable'] or '')[:512],
                  'args':[str(value)[:512] for value in (args if isinstance(args,list) else [])[:24]]}
            counts=self.db.system_counts()
        except Exception:
            profiles,counts={},{}
        try:
            detected={system for item in installed_emulators(self.home) for system in item.get('systems') or ()}
        except Exception:
            detected=set()
        # The current system profile lets "Modifier le profil" start from what is set.
        return [{**item,'configured':item['id'] in profiles,'game_count':counts.get(item['id'],0),
                 'profile':profiles.get(item['id']),
                 'detection':system_detection(counts.get(item['id'],0),bool(item['emulators']),
                                              item['id'] in profiles or item['id'] in detected)}
                for item in public_systems()]

    AUTO_SCAN_SECONDS=120.0

    def _auto_scan_soon(self):
        """At most every two minutes, in the background: the folders of ROMs that changed are scanned again."""
        now=time.monotonic()
        if now-getattr(self,'_auto_scan_at',-1e9)<self.AUTO_SCAN_SECONDS: return
        self._auto_scan_at=now
        try: self.rpc_pool.submit(self.auto_scan)
        except Exception: pass

    def auto_scan(self) -> list:
        """25/12/2026: games copied into a folder of ROMs, or a folder added in the settings, came into the library only
        after « Analyser ». A folder never scanned, or one whose sub-folders changed since its last complete scan, is
        scanned again (the usual job, seen in Téléchargements). A drive that is not plugged in is left alone: nothing is
        marked missing. Returns the folders whose scan was started."""
        from .scanner import changed_since
        self._arcade_titles_once()
        if not getattr(self,'_arrivals_checked',False):
            # 30/12/2026: games already in the library before the configuration on arrival (Game Boy on the test console)
            # get it once per start too: a console with games, no emulator choice and an installed emulator for it.
            self._arrivals_checked=True
            try: self._configure_arrivals(0.0)
            except Exception: pass
        try:
            if self.db.query("SELECT 1 FROM jobs WHERE kind='scan' AND state IN ('queued','running') LIMIT 1"): return []
        except Exception:
            return []
        started=[]
        for value in list(self.settings.data.get('rom_roots') or [])[:16]:
            if not isinstance(value,str) or not value: continue
            try:
                path=Path(value).expanduser().resolve()
                require_safe_content_root(path,self.home)
                require_available_content_root(path,self.home)
                if not path.is_dir(): continue
                last=self.db.query('SELECT MAX(started_at) AS at FROM scans WHERE root=? AND success=1',(str(path),))
                at=float((last[0]['at'] if last else 0) or 0)
                if at and not changed_since(path,at): continue
                self.scan(str(path));started.append(str(path))
            except (OSError,ValueError,RuntimeError):
                continue
        return started

    def _arcade_titles_once(self):
        """30/12/2026: arcade games scanned before the set name table keep « supertnk » until their folder changes: once
        per start their rows take the table's title (catalogue titles untouched). Run where the library is read: on the
        test machine the background pool was still busy with the start-up tasks, and the library kept the set names."""
        if getattr(self,'_arcade_titles_checked',False): return
        self._arcade_titles_checked=True
        try:
            from .arcade_titles import refresh_library
            renamed=refresh_library(self.db)
            if renamed: logging.getLogger('romdeck').info('arcade titles: %d game(s) renamed from their set name',renamed)
        except Exception:
            logging.getLogger('romdeck').exception('arcade titles: renaming the library failed')

    def library(self,query='',system='',limit=80,offset=0,presence='',quick=''):
        # presence='missing' lists games whose file vanished; nothing is removed or rewritten.
        self._arcade_titles_once()
        self._auto_scan_soon()
        page=self.db.search(query,system,limit,offset,presence,str(quick or '')[:16])
        # Presence was only refreshed by scanning the file's own folder: a game from a folder
        # since removed from the settings, or deleted outside ROMDeck, stayed « present »
        # (test machine, 16/11/2026). The page shown is checked; only the flag changes.
        items=page.get('items') if isinstance(page,dict) else page
        gone=[]
        # A file seen present is not checked again for 60 s: every page change woke an
        # external disk 24 times (audit P-04, 18/11/2026). A missing file is never cached.
        now=time.monotonic();seen=self._presence_seen
        if len(seen)>4096: seen.clear()
        # Robustness review (24/12/2026): a card or disk taken out then put back left its games « absent » for
        # good (nothing checked a row at 0 again) and the launcher refused them. A file on an external root that
        # is not mounted is shown absent without writing anything; a row at 0, neither uninstalled nor excluded,
        # whose file is back is marked present again.
        back=[];mounts=None
        for item in items or []:
            if not item.get('path'): continue
            if item.get('present')!=1:
                if item.get('present')==0 and not item.get('uninstalled_at'):
                    try: exists=Path(item['path']).exists()
                    except OSError: exists=False
                    if exists: item['present']=1;back.append(item['id'])
                continue
            key=(item['id'],item['path'])
            if now-seen.get(key,-PRESENCE_RECHECK_SECONDS)<PRESENCE_RECHECK_SECONDS: continue
            try: exists=Path(item['path']).exists()
            except OSError: exists=True
            if exists: seen[key]=now;continue
            item['present']=0;seen.pop(key,None)
            if mounts is None: mounts=mount_table()
            if external_path_available(item['path'],self.home,mounts): gone.append(item['id'])
        if gone or back:
            with self.db.transaction() as con:
                con.executemany('UPDATE roms SET present=0 WHERE id=? AND present=1',[(rom_id,) for rom_id in gone])
                con.executemany('UPDATE roms SET present=1 WHERE id=? AND present=0 AND uninstalled_at=0 AND excluded_at=0',
                                [(rom_id,) for rom_id in back])
        self._label_discs(items)
        self._attach_disc_members(items)
        self._local_metadata(items)
        self._fallback_covers(items)
        return page

    def _fallback_covers(self,items):
        """Audit G-04: without a catalogue cover, the libretro box art address (opt-in)."""
        if not self.settings.data.get('fallback_covers'): return
        from .libretro_covers import cover_url
        identities=self._covers_by_identity()
        for item in items or []:
            if not item.get('cover_url'):
                # the box art of the game the file was identified as (hash, header code, exact title), in the
                # preferred region; otherwise the address built from the file name, as before.
                known=identities.known(str(item.get('path') or ''),item.get('size')) if item.get('path') else None
                if known and known.get('url'):
                    item['cover_url']=known['url'];item['cover_source']='libretro';item['cover_name']=known.get('name','')
                    continue
                url=cover_url(item.get('system'),item.get('path') or item.get('raw_title') or '')
                if url: item['cover_url']=url;item['cover_source']='libretro'

    def _covers_by_identity(self):
        if getattr(self,'_cover_identity',None) is None:
            from .cover_identity import CoverIdentity
            self._cover_identity=CoverIdentity(self.base)
        return self._cover_identity

    def _identity_covers(self,limit=3):
        """a few library games without a catalogue cover are identified and given their libretro box art (network,
        bounded, remembered per file). Only with the libretro covers option on."""
        if not self.settings.data.get('fallback_covers'): return []
        rows=self.db.query('''SELECT r.id,r.system,r.path,r.size,s.app_id AS steam_app_id,s.ownership AS steam_ownership
          FROM roms r LEFT JOIN catalog_games c ON c.id=r.catalog_game_id LEFT JOIN steam_shortcuts s ON s.rom_id=r.id
          WHERE r.present=1 AND COALESCE(c.cover_url,'')='' '''+self.db._HIDDEN_FROM_LIBRARY+'''
          ORDER BY r.last_launched_at DESC,r.imported_at DESC LIMIT 5000''')
        found=self._covers_by_identity().resolve_many(rows,limit)
        return [{'id':row['id'],'cover_url':row['cover_url'],'steam_app_id':row['steam_app_id'],
                 'steam_ownership':row['steam_ownership']} for row in found]

    def library_count(self,query='',system='',presence='',quick=''):
        if not all(isinstance(value,str) for value in (query,system,presence,quick)):
            raise ValueError('Filtre de bibliothèque invalide')
        return {'total':self.db.count(query[:200],system[:40],presence,quick[:16])}

    def _ingest_launch_events(self):
        try: self.db.ingest_launch_events(self.base/'launch-events')
        except Exception: pass
        # the save files a standalone emulator wrote during each game.
        try: self._ingest_launch_saves()
        except Exception: pass
        # a launch that kept its emulator running confirms a pending emulator update (N-1 then deleted).
        try:
            from .emulator_safety import confirm_runs
            confirm_runs(self.base,self.home)
        except Exception: pass

    def _heal_disc_playlist(self,rom_id):
        """Write the missing `.m3u` of a disc installed before ROMDeck found its set
        (CUE/BIN bundles each in their own folder, test machine 17/11/2026: Ace Combat 3)."""
        try:
            rows=self.db.query('SELECT path,system,present,managed_file,preferred_source_id,catalog_game_id FROM roms WHERE id=?',(rom_id,))
            if not rows or not rows[0]['present'] or rows[0]['system'] not in M3U_SYSTEMS: return
            row=rows[0];target=playlist_for(str(row['path']))
            if not target or Path(target).exists(): return
            root=self.settings.data.get('install_root') or str(Path(target).parent)
            self._refresh_disc_playlist(Path(row['path']),row['system'],Path(root),bool(row['managed_file']),
                                        row['preferred_source_id'] or '',row['catalog_game_id'] or '')
        except (OSError,ValueError):
            pass

    def _attach_disc_members(self,rows):
        """A playlist entry lists its discs, so the card can open or remove them together.

        Robustness review (24/12/2026): each .m3u of the page read its whole folder again (300 games in one folder:
        0.5 to 0.7 s a page, 1 000: about 2 s). Each folder is read once per page and its rows grouped by playlist."""
        by_folder={}
        from .scanner import sheet_content_size
        for row in rows or []:
            # 30/12/2026 (field report): a .cue game showed the sheet's 74 bytes; its tracks count too.
            if isinstance(row,dict) and str(row.get('path') or '').lower().endswith(('.cue','.gdi')):
                total=sheet_content_size(Path(str(row['path'])))
                if total>int(row.get('size') or 0): row['content_size']=total
        for row in rows or []:
            if not isinstance(row,dict) or not str(row.get('path') or '').lower().endswith('.m3u'): continue
            folder=str(Path(str(row['path'])).parent)
            if folder not in by_folder:
                try: by_folder[folder]=self.db.playlist_groups(folder)
                except Exception: by_folder[folder]={}
            members=list(by_folder[folder].get(str(row['path']),[]))
            members=sorted(members,key=lambda item:disc_number(Path(str(item['path'])).stem))
            row['disc_members']=[{'id':item['id'],'number':disc_number(Path(str(item['path'])).stem),
                                  'present':int(item['present'] or 0),'size':int(item['size'] or 0)}
                                 for item in members]
            # The card showed the playlist's own 90 bytes (test machine, 20/11/2026: Air Bucks, two
            # 1 MB floppies): show what the game takes. CD sets sum their disc rows; a floppy
            # set (Amiga), whose disks are not library rows, sums the files its .m3u lists.
            total=sum(sheet_content_size(Path(str(item['path']))) or item['size'] for item in members if item['present'])
            if not total:
                # playlist_paths: discs kept in a sub-folder (« .hidden/ ») count too (25/12/2026).
                for entry in playlist_paths(Path(str(row['path']))):
                    try:
                        info=entry.lstat()
                        if stat.S_ISREG(info.st_mode): total+=info.st_size
                    except OSError: pass
            if total: row['content_size']=total+int(row.get('size') or 0)
        return rows

    @staticmethod
    def _label_discs(rows):
        """A disc entry shows the catalog title of the whole game: name its disc (test machine,
        17/11/2026: « Brain Dead 13 » three times, for the .m3u and both discs)."""
        for row in rows or []:
            if not isinstance(row,dict): continue
            number=disc_number(row.get('raw_title') or Path(str(row.get('path') or '')).stem)
            title=str(row.get('title') or '')
            if number and not str(row.get('path') or '').lower().endswith('.m3u') and not disc_number(title):
                row['title']=f'{title} (Disque {number})'
        return rows

    def recently_added(self,limit=8):
        """Newest installed games for Home; a disc covered by its .m3u is not listed twice."""
        rows=self.db.recently_added(limit)
        playlists={str(row['path']) for row in rows if str(row['path']).lower().endswith('.m3u')}
        result=[row for row in rows if playlist_for(str(row['path'])) not in playlists or not playlist_for(str(row['path']))]
        rows=self._label_discs(result[:max(1,min(24,int(limit)))]);self._local_metadata(rows);self._fallback_covers(rows)
        return rows

    def recent_games(self,limit=6):
        self._ingest_launch_events()
        rows=self._label_discs(self.db.recent(limit));self._fallback_covers(rows)
        return rows

    def _relocation_roots(self):
        return [*self.settings.data.get('rom_roots',[]),self.settings.data.get('install_root','')]

    def locate_missing_rom(self,rom_id):
        """Read-only search for a moved file by its recorded SHA-256."""
        return relocate_preview(self.db,rom_id,self._relocation_roots())

    def relink_missing_rom(self,rom_id,token):
        """Point the library entry at the identical file found; nothing is moved or deleted."""
        return relocate_relink(self.db,rom_id,token,self._relocation_roots())

    def library_item(self,rom_id):
        self._ingest_launch_events()
        self._heal_disc_playlist(rom_id)
        rows=self.db.query('''SELECT r.id,COALESCE(NULLIF(c.title,''),r.title) AS title,
          r.title AS raw_title,r.system,r.path,r.size,r.present,r.installed,
          r.preferred_source_id,r.sha256,r.catalog_game_id,r.installed_version,r.version_source,
          r.last_launched_at,r.launch_count,r.uninstalled_at,
          COALESCE(c.cover_url,'') AS cover_url,
          s.app_id AS steam_app_id,
          s.ownership AS steam_ownership FROM roms r
          LEFT JOIN steam_shortcuts s ON s.rom_id=r.id
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id WHERE r.id=?''',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        self._label_discs(rows)
        self._attach_disc_members(rows)
        self._local_metadata(rows,detail=True)
        self._fallback_covers(rows)
        return rows[0]

    def game_metadata_refresh(self,rom_id,max_age_seconds=21600):
        """Refresh one linked game's public card, never the whole library."""
        rows=self.db.query('''SELECT r.catalog_game_id,c.updated_at FROM roms r
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id WHERE r.id=?''',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        game_id=str(rows[0].get('catalog_game_id') or '')
        if not game_id:
            return {'item':self.library_item(rom_id),'refreshed':False,'stale':False,
                    'reason':'Jeu local non lié à GameSourceHub'}
        updated=float(rows[0].get('updated_at') or 0)
        age=max(300,min(86400,int(max_age_seconds or 21600)))
        if updated and time.time()-updated<age:
            return {'item':self.library_item(rom_id),'refreshed':False,'stale':False,
                    'reason':'Métadonnées locales encore fraîches'}
        try:
            # The language of the last sheet opened: the description kept stays in the player's language.
            result=self._store().detail(game_id,getattr(self,'_detail_lang',''))
            card=result['card']
            if card.get('id')!=game_id:
                raise ValueError('Identité GameSourceHub incohérente')
            self._persist_store_detail(result)
            return {'item':self.library_item(rom_id),'refreshed':True,'stale':False,'reason':''}
        except Exception as exc:
            return {'item':self.library_item(rom_id),'refreshed':False,'stale':True,
                    'reason':self._store_error(exc)}

    def catalog(self,query='',system='',limit=80,offset=0):
        return self.db.search_catalog(query,system,limit,offset)

    def _store(self):
        store=StoreClient(self.settings.data['catalog_url'], self.base/'store-cache')
        # Debrid (PC request of 19/12/2026): a client only when the author saved a key; reading it opens no connection.
        from . import debrid
        store._debrid=debrid.client_for(self.base)
        return store

    def _browse_store(self):
        """A client for read-only browsing that reuses the Store's shared bootstrap.

        Lot 14 (test machine, 19/11/2026): the BIOS list and the RetroArch cores of a console asked
        GameSourceHub for its bootstrap on every call, then for the page: two round trips,
        210-320 ms, the only read RPCs above 200 ms."""
        store=self._store()
        store.use_bootstrap(self._shared_store_bootstrap(store,self.STORE_BROWSE_BOOTSTRAP_SECONDS))
        return store

    def _retrobios(self):
        return RetroBiosMetadata(self.base/'retrobios-cache')

    @staticmethod
    def _store_error(exc):
        return store_error_message(exc)

    STORE_BOOTSTRAP_SHARE_SECONDS=10.0

    STORE_BROWSE_BOOTSTRAP_SECONDS=300.0

    @staticmethod
    def _snapshot_guarded(bootstrap):
        """True when every page request carries the revision, so a stale bootstrap gets a 409."""
        return (isinstance(bootstrap,dict) and int(bootstrap.get('snapshotContextVersion') or 0)==1
                and bootstrap.get('snapshotContextParameter')=='catalog_revision'
                and bool(bootstrap.get('catalogRevision')))

    def _shared_store_bootstrap(self,store,max_age=None):
        """One bootstrap shared by the Store screen's read-only calls.

        Status and facets share it for a few seconds. Paging and search may reuse
        it longer (``max_age``) only when the provider pins pages to a catalog
        revision: a stale revision is then refused with 409 and ``store_games``
        restarts from a fresh bootstrap. Downloads, preflights and refreshes keep
        requesting their own bootstrap."""
        url=self.settings.data['catalog_url']
        with self._store_bootstrap_lock:
            memo=self._store_bootstrap_memo
            if memo and memo[1]==url:
                age=time.monotonic()-memo[0]
                limit=self.STORE_BOOTSTRAP_SHARE_SECONDS
                if max_age is not None and self._snapshot_guarded(memo[2]): limit=max(limit,max_age)
                if 0<=age<=limit: return memo[2]
            payload=store.bootstrap()
            self._store_bootstrap_memo=None if payload.get('offline_cached') else (time.monotonic(),url,payload)
            return payload

    def store_status(self):
        try:
            return self._shared_store_bootstrap(self._store())
        except Exception as exc:
            return {'available':False,'gameCount':0,'releaseCount':0,'platformCount':0,
                    'catalogRevision':None,'stale':True,'serverVersion':'indisponible',
                    'maxPageSize':60,'offline_cached':False,'error':self._store_error(exc)}

    def store_games(self,query='',system='',region='',language='',source='',genre='',sort='title',
                    available_only=False,has_candidates=False,limit=24,offset=0,catalog_revision=''):
        if not system and len(' '.join(str(query or '').split()))==1:  # a single character: too broad (25/11)
            return {'items':[],'total':0,'pageCount':0,'nextOffset':None,
                    'offline_cached':False,'requires_console_selection':True}
        store=self._store()
        try:
            bootstrap=self._shared_store_bootstrap(store,self.STORE_BROWSE_BOOTSTRAP_SECONDS)
            if sort=='relevance':
                return self._mark_installed(self._store_search(store,bootstrap,query,system,region,language,source,genre,
                                                               available_only,has_candidates,limit,catalog_revision))
            return self._mark_installed(store.games(query,system,region,language,sort,available_only,
                                                    limit,offset,source,genre,catalog_revision,has_candidates,bootstrap))
        except SnapshotMismatchError:
            try:
                with self._store_bootstrap_lock: self._store_bootstrap_memo=None
                fresh=store.bootstrap(fresh=True)
                with self._store_bootstrap_lock:
                    self._store_bootstrap_memo=(time.monotonic(),self.settings.data['catalog_url'],fresh)
                latest=fresh.get('catalogRevision') or ''
                page=(self._store_search(store,fresh,query,system,region,language,source,genre,available_only,
                                         has_candidates,limit,latest) if sort=='relevance' else
                      store.games(query,system,region,language,sort,available_only,
                                  limit,0,source,genre,latest,has_candidates,fresh))
                return {**self._mark_installed(page),'snapshot_restarted':True,
                        'notice':'Le catalogue a changé ; les résultats ont repris à la première page.'}
            except Exception as exc:
                return {'items':[],'total':0,'pageCount':0,'nextOffset':None,
                        'offline_cached':False,'snapshot_mismatch':True,
                        'error':self._store_error(exc)}
        except Exception as exc:
            return {'items':[],'total':0,'pageCount':0,'nextOffset':None,
                    'offline_cached':False,'error':self._store_error(exc)}

    def _store_search(self,store,bootstrap,query,system,region,language,source,genre,available_only,has_candidates,
                      limit,catalog_revision):
        """Sort « relevance » (26/12/2026, report of the console's store: « mario » gave only titles beginning with
        « Mario »): the candidates come from the games with the most versions and from the alphabetical order, read at
        the same time, then store_search.rank puts first the names holding the words typed (wherever they stand), the
        games the catalogue recognises, then the best known. The first page's failure is the search's; a later page that
        fails only gives fewer candidates."""
        from . import store_search
        size=max(1,min(60,int(bootstrap.get('maxPageSize') or 60)))
        def read(sort_page):
            sort,page=sort_page
            client=store if page==0 and sort==store_search.PAGES[0][0] else self._store()
            return client.games(query,system,region,language,sort,available_only,size,page*size,source,genre,
                                catalog_revision,has_candidates,bootstrap)
        pool=DaemonExecutor(max_workers=len(store_search.PAGES),thread_name_prefix='romdeck-search')
        try:
            futures=[pool.submit(read,page) for page in store_search.PAGES]
            first=futures[0].result()
            rows=list(first.get('items') or [])
            for future in futures[1:]:
                try:rows.extend(future.result().get('items') or [])
                except SnapshotMismatchError:raise
                except Exception:continue
        finally:
            pool.shutdown(wait=False)
        items=store_search.rank(query,rows,max(1,min(60,int(limit or 24))))
        return {**first,'items':items,'sort':'relevance','total':len(items),'pageCount':1,'nextOffset':None}

    def repair_remounted_paths(self,table=None,labels=None,**probes):
        """19/12/2026: a disk that came back under another mount point (same label, the same folder on it) gets
        its recorded folders and its games' paths moved there; anything uncertain is left alone (storage.remount_target).
        Returns the [old root, new root] pairs applied."""
        from .storage import mount_table,disk_labels,remount_target,external_mount_root
        from .config import PATH_KEYS
        table=mount_table() if table is None else table
        labels=disk_labels() if labels is None else labels
        moves={}
        for key in PATH_KEYS:
            value=self.settings.data.get(key)
            for path in (value if isinstance(value,list) else [value]):
                if not isinstance(path,str) or not path:continue
                target=remount_target(path,table,labels,**probes)
                root=external_mount_root(path)
                if target and root is not None:
                    moves[str(root)]=str(external_mount_root(target) or '')
        moves={old:new for old,new in moves.items() if new and new!=old}
        if not moves:return []
        def moved(path):
            for old,new in moves.items():
                if path==old or path.startswith(old+'/'):return new+path[len(old):]
            return path
        values={}
        for key in PATH_KEYS:
            value=self.settings.data.get(key)
            new=[moved(item) if isinstance(item,str) else item for item in value] if isinstance(value,list) else (moved(value) if isinstance(value,str) else value)
            if new!=value:values[key]=new
        if values:self.settings.update(values)
        for old,new in moves.items():
            self.db.execute('UPDATE roms SET path=?||substr(path,?) WHERE path LIKE ? ESCAPE \'\\\'',
                            (new,len(old)+1,old.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'/%'))
            # the folder a row was scanned from moves with it, or the next scan would read every file again
            # and never mark one missing (robustness review, 24/12/2026).
            self.db.execute('UPDATE roms SET root=?||substr(root,?) WHERE root=? OR root LIKE ? ESCAPE \'\\\'',
                            (new,len(old)+1,old,old.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'/%'))
        return [[old,new] for old,new in moves.items()]

    def _mark_installed(self,page):
        """Each catalog row gets ``installed``: a game of the library comes from it and is on the console (20/12/2026,
        merged store « Découvrir » of NovaHome, state ``installed``). A field added; none changes."""
        items=page.get('items') if isinstance(page,dict) else None
        if not isinstance(items,list) or not items:return page
        ids=[str(item.get('id') or '')[:200] for item in items if isinstance(item,dict) and item.get('id')][:200]
        present=set()
        if ids:
            try:
                marks=','.join('?'*len(ids))
                present={row['catalog_game_id'] for row in self.db.query(
                    f'SELECT DISTINCT catalog_game_id FROM roms WHERE present=1 AND excluded_at=0 AND catalog_game_id IN ({marks})',tuple(ids))}
            except Exception:present=set()
        # 24/12/2026 (merged store): a row without an IGDB id or a short description takes those its game's sheet gave
        # (kept by _persist_store_detail when the sheet was opened); nothing is asked of the catalogue for them.
        known={}
        if ids:
            try:
                marks=','.join('?'*len(ids))
                for row in self.db.query(f'SELECT id,metadata_json FROM catalog_games WHERE id IN ({marks})',tuple(ids)):
                    try:meta=json.loads(row.get('metadata_json') or '{}')
                    except ValueError:continue
                    if isinstance(meta,dict):known[str(row['id'])]=meta
            except Exception:known={}
        def enrich(item):
            out={**item,'installed':str(item.get('id') or '') in present}
            meta=known.get(str(item.get('id') or ''))
            if meta:
                igdb=str(meta.get('igdb_id') or '')
                if not out.get('igdb_id') and igdb.isdigit() and not igdb.startswith('0') and len(igdb)<=12:out['igdb_id']=igdb
                about=meta.get('about') if isinstance(meta.get('about'),dict) else {}
                mine=out.get('about') if isinstance(out.get('about'),dict) else {}
                merged={code:text for code,text in about.items() if code in ('fr','en') and isinstance(text,str) and text}
                merged.update({code:text for code,text in mine.items() if isinstance(text,str) and text})
                if merged:out['about']=merged
            return out
        return {**page,'items':[enrich(item) if isinstance(item,dict) else item for item in items]}

    def system_assets(self,system='',content_type='bios',limit=24,offset=0,mine=False):
        curated=curated_system_asset_items(system,content_type)
        emulator=''
        if mine:
            try: emulator=str(emulator_environment(system,self.db,self.home)[1].get('emulator') or '')
            except Exception: emulator=''
        try:
            # Reserve stable slots for reviewed official/free fallbacks while
            # keeping GameSourceHub's own offset space.  A provider artifact is
            # the primary source only when its card describes an actually
            # verified, installable download; metadata-only references must not
            # hide a usable fallback.
            local_page=(curated[offset:offset+limit] if offset<len(curated) else [])
            provider_offset=max(0,int(offset)-len(curated))
            provider_limit=max(0,int(limit)-len(local_page))
            primary=(self._browse_store().system_assets(system,content_type,provider_limit,provider_offset,emulator)
                     if provider_limit else {'items':[],'total':0,'pageCount':0,'nextOffset':None})
            legacy_empty=(content_type in (primary.get(
              'system_asset_legacy_empty_content_type_filters') or []))
            if primary.get('items') or int(primary.get('total') or 0) or curated or legacy_empty:
                provider_items=list(primary.get('items') or [])
                provider_downloads=[item for item in provider_items
                    if item.get('install_supported') is True
                    and item.get('content_verified') is True
                    and item.get('download_available') is True]
                provider_metadata=[item for item in provider_items if item not in provider_downloads]
                items=[*provider_downloads,*local_page,*provider_metadata]
                total=len(curated)+int(primary.get('total') or 0)
                return {**primary,'items':items,'total':total,'pageCount':len(items),
                        'offset':int(offset),'limit':int(limit),
                        'nextOffset':int(offset)+len(items) if int(offset)+len(items)<total else None,
                        'curatedFreeAssets':len(curated),'emulatorFilter':emulator}
            return self._retrobios().assets(system,content_type,limit,offset)
        except Exception as exc:
            if curated:
                items=curated[offset:offset+limit]
                return {'items':items,'total':len(curated),'pageCount':len(items),
                        'limit':limit,'offset':offset,'nextOffset':None,
                        'curatedFreeAssets':len(curated),'notice':self._store_error(exc)}
            try:
                fallback=self._retrobios().assets(system,content_type,limit,offset)
                if fallback.get('items'):
                    fallback['notice']=self._store_error(exc)+' '+fallback.get('notice','')
                    return fallback
            except Exception:
                pass
            return {'items':[],'total':0,'error':self._store_error(exc)}

    def system_asset_preview(self,requirement_id,system='',content_type='bios',emulator=''):
        if str(requirement_id).startswith('retrobios:'):
            return {'allowed':False,'blockers':[
                "RetroBIOS ne fournit pas de licence de redistribution pour ces octets ; utiliser un dump utilisateur autorisé et un manifeste GameSourceHub certifié."],
                'requirement_id':str(requirement_id)[:240],'title':'','system':'','emulator':'',
                'content_type':'','source_id':'retrobios-metadata','version':'','candidate_id':'',
                'filename':'','size':0,'sha256':'','target':'','system_catalog_revision':'','preview_token':''}
        try:
            runtime_adapter=self._system_asset_runtime_adapter(system,content_type,emulator)
            context=self._system_asset_context(system,content_type,runtime_adapter)
            specialized=remote_adapter_asset_plan(self._store(),requirement_id,system,
                                                   content_type,self.home,context,runtime_adapter)
            if specialized is not None:
                return public_system_asset_plan(specialized)
            try:
                regular=system_asset_plan(self._store(),requirement_id,self.settings.data['bios_roots'],context)
                failure=None
            except Exception as exc:
                regular,failure=None,exc
            if regular is None or (not regular.get('allowed') and not regular.get('already_installed')):
                member=self._archive_member_plan(requirement_id)
                if member is not None: return archive_member_public(member)
            if failure is not None: raise failure
            return public_system_asset_plan(regular)
        except Exception as exc:
            code=getattr(exc,'code',None)
            suffix=f' (HTTP {int(code)})' if isinstance(code,int) and 400<=code<=599 else ''
            return {'allowed':False,
                    'blockers':[f'Préflight RetroBIOS indisponible auprès de GameSourceHub{suffix}'],
                    'requirement_id':str(requirement_id)[:240],'title':'','system':'','emulator':'',
                    'content_type':'','source_id':'','version':'','candidate_id':'','filename':'',
                    'size':0,'sha256':'','target':'','system_catalog_revision':'','preview_token':''}

    def system_asset_install(self,requirement_id,preview_token,system='',content_type='bios',emulator=''):
        if not isinstance(preview_token,str) or len(preview_token)!=64:
            raise ValueError('Preview RetroBIOS invalide')
        runtime_adapter=self._system_asset_runtime_adapter(system,content_type,emulator)
        context=self._system_asset_context(system,content_type,runtime_adapter)
        def pipeline(cancel,progress):
            if (system=='ps2' and content_type=='bios') or (system=='switch' and content_type in ('firmware','decryption_keys')):
                result=install_remote_adapter_asset(self.db,self._store(),requirement_id,system,
                  content_type,preview_token,self._staging()/'system-downloads',self.home,context,cancel,progress,
                  runtime_adapter)
                self._discard_system_staging(requirement_id)
                return result
            member=self._archive_member_plan(requirement_id)
            if member is not None and member.get('preview_token')==preview_token:
                result=install_archive_member(self.db,member,preview_token,self._staging()/'system-downloads',cancel,progress)
                self._refresh_launch_layers();self._discard_system_staging(requirement_id)
                return result
            result=install_system_asset(self.db,self._store(),requirement_id,preview_token,
              self.settings.data['bios_roots'],self._staging()/'system-downloads',cancel,progress,context)
            self._refresh_launch_layers()
            self._discard_system_staging(requirement_id)
            return result
        request={'version':1,'requirement_id':requirement_id}
        if context: request['context']=context
        return {'job_id':self.jobs.submit('system-asset-install',pipeline,request)}

    def _adapter_assets(self,store,system,emulator_adapter=''):
        """Switch firmware and keys for a game's acquisition (game_acquisition.plan, adapter_assets):
        the same import adapter as the Systems tab, into the emulator the game will use (Eden on the
        test console, which has no Ryubing: 22/11/2026)."""
        if system!='switch': return None
        adapter=switch_adapter(self.home,str(emulator_adapter or ''))
        def plan(requirement_id,content_type):
            context=self._system_asset_context(system,content_type,adapter)
            return remote_adapter_asset_plan(store,requirement_id,system,content_type,self.home,context,adapter)
        def keys():
            listing=store.system_assets('switch','decryption_keys',24,0)
            items=listing.get('items') if isinstance(listing,dict) else []
            # Eden's own key sets first, the newest version first within them
            def rank(item):
                version=[-int(part) for part in re.findall(r'\d+',str(item.get('version') or ''))[:4]]
                return ('eden' not in str(item.get('title') or '').lower(),version)
            ranked=sorted((item for item in (items or []) if isinstance(item,dict)
                           and item.get('acquisition')=='direct_download' and item.get('download_available') is True),
                          key=rank)
            return [str(item.get('id')) for item in ranked if str(item.get('id') or '').startswith('sys:')]
        def keys_version():
            # test console, 22/11/2026: firmware 23.5.0 with GameSourceHub's newest key set (22.5.0) made
            # Ryubing stop on « Unable to decrypt NCA section ». The firmware is capped by the keys.
            # The newest of the provider's key sets (test machine, 22/11/2026: the first one listed held 20.4.0
            # and capped the firmware at 21.0.0 while a 22.5.0 set was there).
            found=[]
            for identity in keys()[:6]:
                try: value=plan(identity,'decryption_keys') or {}
                except Exception: continue
                parsed=tuple(int(part) for part in re.findall(r'\d+',str(value.get('version') or ''))[:3])
                if len(parsed)==3: found.append(parsed)
            return max(found) if found else None
        return {'plan':plan,'keys':keys,'adapter':adapter,'keys_version':keys_version}

    def _install_adapter_dependency(self,store,system,dependency,cancel,progress):
        """A game's Switch firmware or keys: planned again right before the import (the keys the job
        installed first change the firmware's plan), then downloaded, verified and imported."""
        requirement_id=str(dependency.get('requirement_id') or '');content_type=str(dependency.get('content_type') or '')
        adapter=switch_adapter(self.home,str(dependency.get('emulator') or ''))
        context=self._system_asset_context(system,content_type,adapter)
        fresh=remote_adapter_asset_plan(store,requirement_id,system,content_type,self.home,context,adapter)
        if fresh and fresh.get('already_installed'):
            return {'ok':True,'state':'already_installed','requirement_id':requirement_id}
        if not fresh or not fresh.get('allowed'):
            raise PermissionError(' ; '.join((fresh or {}).get('blockers') or ['Import adaptateur indisponible']))
        result=install_remote_adapter_asset(self.db,store,requirement_id,system,content_type,fresh['preview_token'],
                                            self._staging()/'system-downloads',self.home,context,cancel,progress,adapter)
        self._discard_system_staging(requirement_id)
        return result

    def _archive_member_plan(self,requirement_id):
        """GameSourceHub 0.1.348: a file to extract from an official archive (capsimg.so)."""
        try: item=self._store().system_asset_item(str(requirement_id))
        except Exception: return None
        return archive_member_plan(item,str(requirement_id),self.settings.data['bios_roots']) if item else None

    def _system_asset_runtime_adapter(self,system='',content_type='bios',emulator=''):
        """Resolve a provider-generic asset onto the exact implemented importer: Ryubing (Flatpak)
        or Eden for Switch, the one asked for when ROMDeck can import into it."""
        if system=='ps2' and content_type=='bios': return 'pcsx2'
        if system=='switch' and content_type in ('firmware','decryption_keys'):
            return switch_adapter(self.home,str(emulator or ''))
        return emulator

    def _system_asset_context(self,system='',content_type='bios',emulator=''):
        if not system:
            return {}
        context={'platform':str(system)[:96],'content_type':str(content_type)[:32]}
        requested=provider_emulator_id(emulator)
        detected=next((item for item in installed_emulators(self.home)
          if system in item.get('systems',[]) and provider_emulator_id(item.get('id'))==requested),None)
        if detected is not None:
            adapter=provider_emulator_id(detected.get('id'))
            context.update({'emulator':adapter,'adapter_id':adapter,
                            'packaging':provider_packaging(detected.get('backend')),
                            'emulator_version':detected_emulator_version(detected,self.home)})
        elif requested:
            context.update({'emulator':requested,'adapter_id':requested})
        return context

    def _system_asset_import_roots(self):
        candidates=[self.home/'Downloads',self.home/'Documents',self.home/'Desktop',
                    Path('/run/media')/self.home.name,Path('/media')/self.home.name]
        candidates.extend(Path(value) for value in self.settings.data['rom_roots'])
        candidates.extend(Path(value) for value in self.settings.data['bios_roots'])
        roots=[]
        for candidate in candidates:
            try: resolved=candidate.expanduser().resolve(strict=True)
            except (OSError,RuntimeError): continue
            if resolved.is_dir() and resolved not in roots: roots.append(resolved)
        return roots

    def system_asset_import_preview(self,requirement_id,system,content_type,source_path):
        if str(requirement_id).startswith('retrobios:'):
            return {'allowed':False,'blockers':[
                "Empreinte RetroBIOS informative seulement : GameSourceHub doit encore certifier la destination de cet adaptateur avant toute copie."],
                'requirement_id':str(requirement_id)[:240],'title':'','system':str(system)[:96],
                'emulator':'','content_type':content_type,'source_id':'retrobios-metadata','version':'',
                'source':'','source_size':0,'sha256':'','target':'','verified':False,
                'verification_state':'hash_matched_unverified','catalog_revision':'','preview_token':''}
        adapter=('pcsx2' if system=='ps2' else 'ryujinx' if system=='switch' else '')
        context=self._system_asset_context(system,content_type,adapter) if adapter else {}
        specialized=adapter_asset_plan(self._store(),requirement_id,system,content_type,source_path,
          self._system_asset_import_roots(),self.home,context)
        if specialized is not None: return specialized
        return local_import_plan(self._store(),requirement_id,system,content_type,source_path,
                                 self.settings.data['bios_roots'],self._system_asset_import_roots())

    def system_asset_import(self,requirement_id,system,content_type,source_path,preview_token):
        if not isinstance(preview_token,str) or len(preview_token)!=64:
            raise ValueError("Confirmation d’import BIOS/firmware invalide")
        adapter=('pcsx2' if system=='ps2' else 'ryujinx' if system=='switch' else '')
        context=self._system_asset_context(system,content_type,adapter) if adapter else {}
        def pipeline(cancel,progress):
            specialized=adapter_asset_plan(self._store(),requirement_id,system,content_type,source_path,
              self._system_asset_import_roots(),self.home,context)
            if specialized is not None:
                return install_adapter_asset(self.db,self._store(),requirement_id,system,content_type,
                  source_path,preview_token,self._system_asset_import_roots(),self.home,context,cancel,progress)
            return import_local_system_asset(self.db,self._store(),requirement_id,system,content_type,
              source_path,preview_token,self.settings.data['bios_roots'],
              self._system_asset_import_roots(),cancel,progress)
        return {'job_id':self.jobs.submit('system-asset-import',pipeline)}

    def store_facets(self,system=''):
        try:
            store=self._store()
            return store.facets(self._shared_store_bootstrap(store),str(system or '')[:64])
        except Exception as exc:
            return {'items':[],'total':0,'offline_cached':False,'error':self._store_error(exc)}

    def store_detail(self,game_id,lang=''):
        """``lang``: the player's language (« fr », « en »); the sheet's description in it when the catalogue has one."""
        lang=str(lang or '') if str(lang or '') in ('fr','en') else ''
        if lang:self._detail_lang=lang
        try:
            result=self._store().detail(game_id,lang)
        except Exception as exc:
            return {'card':None,'description':None,'metadata':{},
                    'releases':{'items':[],'total':0},'offline_cached':False,
                    'error':self._store_error(exc)}
        self._persist_store_detail(result)
        releases=(result.get('releases') or {}).get('items') if isinstance(result.get('releases'),dict) else []
        return {**result,'disc_sets':disc_sets(releases or [])}

    def store_shortcut(self,game_ids):
        """Merged store, contract nova.stores revision 4 (23/12/2026): the Steam shortcut of a catalogue game's ROM on the
        console, for the store's `play`. ``game_ids``: the game's catalogue id, or the ids of its dumps (at most 24); the
        most recently played present ROM of them wins. Read only: nothing is made, nothing is launched here, no network.
        ``appId`` 0 when none of them has a present ROM with a non-Steam shortcut."""
        values=[game_ids] if isinstance(game_ids,str) else game_ids if isinstance(game_ids,list) else []
        ids=[]
        for value in values[:24]:
            if isinstance(value,str) and 0<len(value)<=240 and value not in ids: ids.append(value)
        if not ids:return {'appId':0,'romId':''}
        marks=','.join('?'*len(ids))
        rows=self.db.query(f'''SELECT r.id,s.app_id FROM roms r JOIN steam_shortcuts s ON s.rom_id=r.id
          WHERE r.catalog_game_id IN ({marks}) AND r.present=1 AND r.excluded_at=0
          ORDER BY r.last_launched_at DESC,r.id LIMIT 1''',tuple(ids))
        if not rows:return {'appId':0,'romId':''}
        app_id=int(rows[0].get('app_id') or 0)&0xffffffff
        if app_id<0x80000000:return {'appId':0,'romId':''}
        return {'appId':app_id,'romId':str(rows[0].get('id') or '')}

    def store_supplements(self,release_id,game_id,catalog_revision,source='',kind='all',limit=24,offset=0):
        """Expose provider references without promoting them to installable ROMs."""
        try:
            return self._store().supplements(release_id,game_id,catalog_revision,
                                             source,kind,limit,offset)
        except Exception as exc:
            return {'schema':'gamesourcehub-rom-supplements-v1','items':[],'total':0,
                    'next_offset':None,'release_id':str(release_id)[:240],
                    'game_id':str(game_id)[:240],'catalog_revision':str(catalog_revision)[:120],
                    'error':self._store_error(exc)}

    def friend_version(self,game_id):
        """The exact copy a DeckLink host had for this store game, when this console had another (decklink.friend_version)."""
        from .decklink import friend_version
        return friend_version(self.db.path.parent,str(game_id or '')[:120])

    def game_supplements(self,rom_id,kind='all',offset=0):
        result=self._game_supplements(rom_id,kind,offset)
        # The updates and DLC ROMDeck put in Eden for this game, listed even when GameSourceHub cannot be reached, so
        # they can always be taken back (24/11/2026: « défaire les essais une fois finis »).
        from .supplement_install import installed_supplements,version_label
        result['romdeck_installed']=[{'supplement_id':key,'kind':str(record.get('kind') or ''),
            'version':version_label(record),'file':str(record.get('file') or '')[:200],
            'installed_at':int(record.get('installed_at') or 0)}
            for key,record in sorted(installed_supplements(self.base,str(rom_id)).items())][:24]
        return result

    def _game_supplements(self,rom_id,kind='all',offset=0):
        """Updates and DLC of an installed game, from every release that carries them (GameSourceHub contract 2), each
        checked against the installed file: same base game or not, newer or not (request relayed 22/11/2026:
        « supporter juste les updates / DLC »). Nothing is downloaded here."""
        from .supplements import annotate, installed_identity
        rows=self.db.query('SELECT id,path,system,catalog_game_id,installed_version FROM roms WHERE id=?',(str(rom_id),))
        if not rows: raise ValueError('ROM inconnue')
        row=rows[0];game_id=str(row.get('catalog_game_id') or '')
        installed=installed_identity(row)
        if not game_id and row.get('system')=='switch' and installed['base_title_id']:
            try: game_id=self._link_switch_catalog(str(rom_id),installed['base_title_id'],str(row.get('path') or ''))
            except Exception as exc:
                return {'romId':str(rom_id),'items':[],'total':0,'installed':installed,'error':self._store_error(exc)}
        if not game_id:
            return {'romId':str(rom_id),'items':[],'total':0,'installed':installed,
                    'error':'Ce jeu n’est pas relié au catalogue GameSourceHub : ses mises à jour ne peuvent pas être cherchées'}
        try:
            store=self._browse_store()
            revision=str(store.bootstrap().get('catalogRevision') or '')
            listed=store.game_supplements(game_id,revision,'',kind,24,offset)
        except Exception as exc:
            return {'romId':str(rom_id),'items':[],'total':0,'installed':installed,'error':self._store_error(exc)}
        from .supplement_install import installed_supplements
        from .supplements import title_version
        done=installed_supplements(self.base,str(rom_id))
        # test console, 23/11/2026: « installée : v0 » while Eden ran the 4.0.1 ROMDeck had installed. The version this
        # console runs counts the updates ROMDeck installed; the newest one's label is shown with it.
        from .switch_nsp import content_meta_count
        from .supplements import eden_loose_updates
        installed={**installed,'packed':(content_meta_count(row.get('path') or '') or 0)>1,
                   'loose_updates':[{'file':item['file'],'version_number':item['version_number']}
                                    for item in eden_loose_updates(self.home,row.get('path') or '',installed['base_title_id'])][:4],
                   'file_version_number':installed['version_number'],
                   'version_number':title_version(self.db,row,self.base),'update_label':''}
        updates=[record for record in done.values() if record.get('kind')=='update']
        if updates:
            number=lambda record:int((re.search(r'\[v(\d{1,10})\b',str(record.get('file') or '')) or [0,0])[1])
            newest=max(updates,key=number)
            installed['update_label']=str(newest.get('supplement_version') or '')[:40]
        listed['items']=[{**annotate(item,installed),'installed':item['id'] in done} for item in listed['items']]
        return {**listed,'romId':str(rom_id),'installed':installed}

    def _link_switch_catalog(self,rom_id,base_title_id,path):
        """A scanned Switch game (test console, 23/11/2026: the player's Mario Kart 8 Deluxe .xci) has no catalogue link, so its
        updates could not be looked up. The link is made only on evidence: a GameSourceHub game found by the file's
        title whose own updates or DLC name the same base title id; one such game, never a guess by name alone."""
        import re as _re
        query=' '.join(_re.sub(r'\[[^\]]*\]|\([^)]*\)|\{[^}]*\}','',Path(path).stem).replace('_',' ').split())[:80]
        if len(query)<2: return ''
        store=self._browse_store()
        revision=str(store.bootstrap().get('catalogRevision') or '')
        found=store.games(query,'switch',limit=8)
        matches=[]
        for game in (found.get('items') or [])[:6]:
            listed=store.game_supplements(str(game.get('id') or ''),revision,'','all',60,0)
            if any(item.get('base_title_id')==base_title_id for item in listed.get('items') or []):
                matches.append(str(game['id']))
        if len(matches)!=1: return ''
        self.db.execute("UPDATE roms SET catalog_game_id=? WHERE id=? AND catalog_game_id=''",(matches[0],rom_id))
        return matches[0]

    SUPPLEMENT_EMULATORS=('eden',)

    def _game_supplement_plan(self,rom_id,release_id,supplement_id,source_id):
        """Everything checked before an update or DLC alone is downloaded: GameSourceHub's authorization, this game's
        emulator, the installed base's identity, one resolvable file. The returned plan keeps the URL private."""
        from .game_acquisition import ARCHIVES,_sha,_text,_resolution_reason_label
        from .supplements import installed_identity,base_of
        from urllib.parse import urlsplit,unquote
        row,adapter,_executable,_args,_game=self._public_lobby_game(rom_id)
        rom=self.db.query('SELECT id,path,system,catalog_game_id,installed_version FROM roms WHERE id=?',(str(rom_id),))[0]
        game_id=str(rom.get('catalog_game_id') or '');installed=installed_identity(rom)
        blockers=[];notices=[]
        if rom.get('system')!='switch':
            blockers.append('Mises à jour et DLC seuls : jeux Switch seulement pour l’instant')
        if adapter not in self.SUPPLEMENT_EMULATORS:
            blockers.append(f'Installation d’une mise à jour ou d’un DLC seul : Eden seulement pour l’instant (ce jeu se lance avec {adapter})'
                            if adapter else 'Installation d’une mise à jour ou d’un DLC seul : Eden seulement pour l’instant')
        if not installed['base_title_id']:
            blockers.append('Identité du jeu installé inconnue : ROMDeck ne devine pas à quel jeu appartient une mise à jour')
        if not game_id:
            raise ValueError('Ce jeu n’est pas relié au catalogue GameSourceHub')
        if source_id and not str(source_id).startswith('source:'):
            raise ValueError('Identité de source invalide')
        store=self._store()
        revision=str(store.bootstrap().get('catalogRevision') or '')
        unit=store.supplement_unit(str(release_id),str(supplement_id),game_id,revision,str(source_id or ''))
        kind=_text(unit.get('package_type'),16).lower()
        if kind not in ('update','dlc'): blockers.append('Complément d’un type inconnu')
        # test console, 23/11/2026 (Mario Kart 8 Deluxe): an update put in Eden's NAND over a file that carries its own made
        # Eden run the new program on the old data, and every network race broke. Refused, with the reason.
        from .switch_nsp import content_meta_count
        from .supplements import eden_loose_updates
        loose=eden_loose_updates(self.home,rom.get('path') or '',installed['base_title_id']) if kind=='update' else []
        if loose:
            blockers.append(f'Eden applique déjà la mise à jour « {loose[-1]["file"][:80]} » trouvée dans ses dossiers de jeux : '
                            'en installer une autre mélange les versions. Rangez ce fichier hors des dossiers de jeux d’Eden '
                            '(ROMDeck ne déplace pas vos fichiers)')
        if kind=='update' and (content_meta_count(rom.get('path') or '') or 0)>1:
            blockers.append('Ce fichier contient déjà une mise à jour intégrée : en installer une autre mélange les versions '
                            '(programme et données différents, parties en réseau coupées). Prends un fichier du jeu de base sans mise à jour')
        if unit.get('platform')!='switch' or unit.get('canonical_game_id')!=game_id:
            blockers.append('Ce complément ne correspond pas au jeu installé')
        if (unit.get('providerAuthorized') is not True or unit.get('acquisitionAllowed') is not True
                or unit.get('downloadConsentRequired') is not True):
            blockers.append('GameSourceHub n’autorise pas l’acquisition de ce complément')
        facts=unit.get('versionFacts') if isinstance(unit.get('versionFacts'),dict) else {}
        declared=_text(facts.get('baseTitleId') or '',16).upper() or base_of(_text(facts.get('titleId') or '',16))
        if declared and installed['base_title_id'] and declared!=installed['base_title_id']:
            blockers.append(f'GameSourceHub le donne pour un autre jeu ({declared}) : jamais installé sur ce jeu')
        version=_text(unit.get('resultVersion') or facts.get('version'),40)
        artifacts=[item for item in (unit.get('artifacts') if isinstance(unit.get('artifacts'),list) else [])[:8]
                   if isinstance(item,dict) and _text(item.get('artifact_id'),240)]
        chosen=None;resolved={};reasons=[]
        for artifact in artifacts if not blockers else []:
            if artifact.get('requires_resolution') is True:
                try: answer=store.resolve_artifact(artifact)
                except Exception as exc: answer={'download_ready':False,'reason':_text(exc,200)}
                if answer.get('download_ready') is not True or answer.get('interactive_required') is True:
                    reasons.append(_resolution_reason_label(_text(answer.get('reason') or answer.get('code'),200))
                                   or ('étape humaine' if answer.get('interactive_required') else 'lien non prêt'))
                    continue
                chosen,resolved=artifact,answer;break
            chosen,resolved=artifact,{'url':artifact.get('url'),'allowed_hosts':[artifact.get('host')]};break
        current={}
        if not blockers and not chosen:
            blockers.append('Aucun lien prêt chez l’hébergeur'+(f' : {reasons[0]}' if reasons else ''))
        if chosen:
            url=_text(resolved.get('url'),2000);parsed=urlsplit(url)
            hosts=[_text(host,253).lower() for host in (resolved.get('allowed_hosts') or [])[:8] if _text(host,253)]
            filename=Path(_text(resolved.get('filename') or chosen.get('filename'),240) or unquote(parsed.path)).name
            if parsed.scheme!='https' or (parsed.hostname or '').lower() not in hosts:
                blockers.append('La cible HTTPS ne correspond pas au domaine déclaré par le fournisseur')
            if not filename or Path(filename).suffix.lower() not in {*ARCHIVES,'.nsp'}:
                blockers.append('Le fichier n’est ni un NSP ni une archive inspectable')
            integrity=chosen.get('integrity') if isinstance(chosen.get('integrity'),dict) else {}
            current={'url':url,'filename':filename,'_download_hosts':hosts,
                     '_deferred_hoster':_text(resolved.get('deferred_hoster'),20),
                     'expected_sha256':_sha(integrity.get('sha256')),'expected_size':0,'inspection':{},
                     'artifact_id':_text(chosen.get('artifact_id'),240),'host':(parsed.hostname or '').lower()}
        notices.append('GameSourceHub ne certifie pas ce fichier : ROMDeck vérifie lui-même, après le téléchargement, '
                       'qu’il appartient à ce jeu avant de l’installer')
        identity={'rom_id':str(rom_id),'release_id':str(release_id),'supplement_id':str(supplement_id),
                  'source_id':str(source_id or ''),'artifact_id':current.get('artifact_id',''),'kind':kind,
                  'base_title_id':installed['base_title_id'],'adapter':adapter}
        token=__import__('hashlib').sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:32]
        return {'allowed':not blockers,'blockers':blockers,'notices':notices,'kind':kind,'version':version,
                'emulator':adapter,'base_title_id':installed['base_title_id'],
                'source':_text(chosen.get('source') if chosen else '',80),'filename':current.get('filename',''),
                'host':current.get('host',''),'preview_token':token if not blockers else '',
                '_current':current,'_identity':identity}

    SUPPLEMENT_INDEX_RETRIES=(3,6,12)

    def _supplement_plan_retrying(self,rom_id,release_id,supplement_id,source_id):
        """GameSourceHub answers « index_preparing » while it rebuilds its index (test console, 23/11/2026: seven presses in five
        minutes, the raw code shown each time). ROMDeck waits and tries again by itself a few times."""
        from .gsh_store import INDEX_PREPARING_CODES
        for wait in (*self.SUPPLEMENT_INDEX_RETRIES,None):
            try: return self._game_supplement_plan(rom_id,release_id,supplement_id,source_id)
            except Exception as exc:
                if wait is None or getattr(exc,'provider_code','') not in INDEX_PREPARING_CODES: raise
                time.sleep(wait)

    def game_supplement_preview(self,rom_id,release_id,supplement_id,source_id=''):
        from .gsh_store import ProviderHTTPError,ProviderTemporaryError,SnapshotMismatchError
        try: plan=self._supplement_plan_retrying(rom_id,release_id,supplement_id,source_id)
        except (ProviderTemporaryError,ProviderHTTPError,SnapshotMismatchError,OSError) as exc:
            # A provider state, said in words (« GameSourceHub prépare son catalogue… »), never its raw code.
            return {'allowed':False,'blockers':[self._store_error(exc)],'notices':[],'kind':'','version':'','emulator':'',
                    'base_title_id':'','source':'','filename':'','host':'','preview_token':''}
        return {key:value for key,value in plan.items() if not key.startswith('_')}

    def install_game_supplement(self,rom_id,release_id,supplement_id,source_id,preview_token):
        """Download the previewed update or DLC, check it belongs to this game, install it into Eden alone."""
        from .game_acquisition import acquire as acquire_game_artifact, extract_all
        from .supplement_install import install_eden,manifest_path
        plan=self._supplement_plan_retrying(rom_id,release_id,supplement_id,source_id)
        if not plan['allowed']: raise PermissionError(' ; '.join(plan['blockers']))
        if not preview_token or plan['preview_token']!=str(preview_token):
            raise PermissionError('Le complément a changé depuis l’aperçu : rouvre-le')
        current=plan['_current'];identity=plan['_identity']
        token=__import__('hashlib').sha256((str(rom_id)+':'+str(supplement_id)).encode()).hexdigest()[:24]
        storage=self._staging()/'downloads'/'gamesourcehub-supplement'/token
        manifest=manifest_path(self.base,str(rom_id),str(supplement_id))
        def pipeline(cancel,progress):
            def download_progress(percent,stage,stage_percent,detail):
                progress(percent*.8,stage,stage_percent,detail)
            acquired=acquire_game_artifact(current,storage,'switch',cancel,download_progress,self.base/'tools',
                                           inspect=False)
            # A pack (« 2 DLC ») holds one NSP per add-on: each is checked and installed.
            files=extract_all(Path(acquired['inspection']['path']),{'.nsp'},storage/'extracted',self.base/'tools',
                              cancel,download_progress)
            if not files:
                raise ValueError('Le fichier reçu ne contient aucun NSP : seuls les NSP s’installent seuls dans Eden')
            from .supplement_install import check_identity,nsp_contents
            for nsp in files:   # every file checked before the first one is written
                check_identity(nsp_contents(nsp)['titles'],identity['kind'],identity['base_title_id'])
            records=[]
            for index,nsp in enumerate(files):
                def install_progress(percent,stage,stage_percent,detail,index=index):
                    progress(80+(index+percent/100)*20/len(files),stage,stage_percent,detail)
                target=manifest if len(files)==1 else manifest.with_name(f'{manifest.stem}-{index+1}.json')
                records.append(install_eden(nsp,self.home,identity['kind'],identity['base_title_id'],target,cancel,
                  install_progress,{'supplement_id':str(supplement_id),'release_id':str(release_id),'rom_id':str(rom_id),
                                    'supplement_version':plan['version'],'file':nsp.name,
                                    'local_sha256':acquired['local_sha256']}))
            return {'install':{'rom_id':str(rom_id),'files':records},'download':acquired['download'],
                    'staging_removed':self._discard_staging(storage)}
        request={'version':1,'rom_id':str(rom_id),'release_id':str(release_id),'supplement_id':str(supplement_id),
                 'source_id':str(source_id or '')}
        return {'job_id':self.jobs.submit('game-supplement-install',pipeline,request)}

    def game_supplement_remove_preview(self,rom_id,supplement_id):
        """What « Retirer d'Eden » would take away for one update or DLC ROMDeck installed (24/11/2026)."""
        from .supplement_install import removal_plan
        if not self.db.query('SELECT id FROM roms WHERE id=?',(str(rom_id),)): raise ValueError('ROM inconnue')
        plan=removal_plan(self.base,self.home,str(rom_id),str(supplement_id))
        if plan['allowed'] and self._room_emulator_running():
            plan={**plan,'allowed':False,'preview_token':'','blockers':['Fermer Eden avant de retirer une mise à jour ou un DLC']}
        return {key:value for key,value in plan.items() if not key.startswith('_')}

    def remove_game_supplement(self,rom_id,supplement_id,preview_token):
        """Remove what the preview showed, as a task: each file is checked against its own name before any goes."""
        from .supplement_install import removal_plan,remove_eden
        if not self.db.query('SELECT id FROM roms WHERE id=?',(str(rom_id),)): raise ValueError('ROM inconnue')
        plan=removal_plan(self.base,self.home,str(rom_id),str(supplement_id))
        if not plan['allowed']: raise PermissionError(' ; '.join(plan['blockers']))
        if not preview_token or plan['preview_token']!=str(preview_token):
            raise PermissionError('Le complément a changé depuis l’aperçu : rouvre-le')
        if self._room_emulator_running(): raise PermissionError('Fermer Eden avant de retirer une mise à jour ou un DLC')
        def pipeline(cancel,progress):
            return {'remove':{'rom_id':str(rom_id),'supplement_id':str(supplement_id),**remove_eden(plan,self.home,cancel,progress)}}
        request={'version':1,'rom_id':str(rom_id),'supplement_id':str(supplement_id)}
        return {'job_id':self.jobs.submit('game-supplement-remove',pipeline,request)}

    def store_supplement_preview(self,release_id,supplement_id,system,game_id,catalog_revision,source=''):
        """Verify one supplement and, only for a certified manifest, its install plan."""
        try:
            store=self._store()
            result=dict(store.supplement_preflight(
                release_id,supplement_id,game_id,catalog_revision,source))
            contract=result.pop('_install_contract',{})
            if contract:
                plan=store_install_plan(store,supplement_id,system,game_id,
                  self.settings.data['install_root'],self.settings.data['safe_remote_domains'],
                  self.db,self.settings.data['bios_roots'],self.home,source,contract)
                result['install_plan']=public_store_install_plan(plan)
                result['install_allowed']=plan.get('allowed') is True
            return result
        except Exception as exc:
            diagnostic=public_diagnostic(getattr(exc,'diagnostic',{}))
            return {'schema':'gamesourcehub-rom-supplement-download-v1',
                    'release_id':str(release_id)[:240],
                    'supplement_id':str(supplement_id)[:240],
                    'game_id':str(game_id)[:240],'automatic_install_supported':False,
                    'starts_download':False,'install_allowed':False,'download_ready':False,
                    'blockers':[self._store_error(exc)],
                    'provider_diagnostic':diagnostic if isinstance(diagnostic,dict) else {}}

    def refresh_missing_covers(self,limit=4):
        """Installed games whose cached GameSourceHub card had no cover when they were
        installed: GSH adds artwork later (0.1.339 gave AcroJet one), but the cache was
        only refreshed by opening the Store page. Bounded: a few games per call, each at most
        every 12 hours, so the Library never triggers a burst of requests."""
        limit=max(1,min(int(limit or 4),8));cutoff=time.time()-12*3600
        rows=self.db.query('''SELECT DISTINCT r.catalog_game_id AS id FROM roms r
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id
          WHERE r.present=1 AND r.catalog_game_id<>'' AND COALESCE(c.cover_url,'')=''
            AND COALESCE(c.updated_at,0)<? LIMIT ?''',(cutoff,limit))
        refreshed=covers=0;found_ids=[]
        for row in rows:
            try:
                self.store_detail(row['id']);refreshed+=1
            except Exception:
                pass
            # Remember the attempt even when GSH failed or still has no cover; a game with no
            # cached card at all gets a minimal one (empty title: the file title still shows).
            self.db.execute('''INSERT INTO catalog_games(id,title,system,cover_url,description,source_id,metadata_json,updated_at)
              VALUES(?,'',NULL,'','','gamesourcehub','{}',?) ON CONFLICT(id) DO UPDATE SET updated_at=excluded.updated_at''',
              (row['id'],time.time()))
            found=self.db.query("SELECT COALESCE(cover_url,'') AS cover FROM catalog_games WHERE id=?",(row['id'],))
            if found and found[0]['cover']: covers+=1;found_ids.append(row['id'])
        # The games that just got a cover, with their Steam shortcut, so the artwork catch-up
        # handles them wherever they sit in the library list.
        updated=[]
        for catalog_id in found_ids:
            updated.extend(self.db.query('''SELECT r.id,COALESCE(c.cover_url,'') AS cover_url,
              s.app_id AS steam_app_id,s.ownership AS steam_ownership FROM roms r
              JOIN catalog_games c ON c.id=r.catalog_game_id LEFT JOIN steam_shortcuts s ON s.rom_id=r.id
              WHERE r.present=1 AND r.catalog_game_id=?''',(catalog_id,)))
        # then the games no catalogue covers, identified by their content (libretro covers option).
        try: identified=self._identity_covers()
        except Exception: identified=[]
        covers+=len(identified);updated.extend(identified)
        return {'checked':len(rows),'refreshed':refreshed,'covers':covers,'updated':updated[:16]}

    def _persist_store_detail(self,result):
        card=result['card'];metadata=result.get('metadata') if isinstance(result.get('metadata'),dict) else {}
        # Keep the bounded GSH projection locally so controller preflight remains
        # useful offline and never needs to poll the store while a game is running.
        self.db.execute('''INSERT INTO catalog_games(id,title,system,cover_url,description,source_id,metadata_json,updated_at)
          VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
          title=excluded.title,system=excluded.system,cover_url=excluded.cover_url,
          description=excluded.description,source_id=excluded.source_id,
          metadata_json=excluded.metadata_json,updated_at=excluded.updated_at''',
          (card['id'],card['title'],card.get('system'),card.get('cover_url',''),
           result.get('description') or '',card.get('source_id') or 'gamesourcehub',
           json.dumps(metadata,ensure_ascii=False,separators=(',',':')),time.time()))

    def releases(self,game_id,kind,installed_source_id=''):
        return release_candidates(self.db,game_id,kind,installed_source_id)

    def scan(self,root):
        permitted=[Path(p).expanduser().resolve() for p in self.settings.data['rom_roots']]
        path=Path(root).expanduser().resolve()
        if path not in permitted: raise ValueError('Root not configured')
        require_safe_content_root(path,self.home)
        require_available_content_root(path,self.home)
        def worker(cancel, progress):
            started_at=time.time()
            with self._scan_lock:
                if cancel.is_set(): raise InterruptedError('Scan cancelled before start')
                result=scan_root(self.db,path,cancel,progress,self.settings.data['scan_hash_limit_mb'])
            # A ROM folder may carry the BIOS too (25/12/2026).
            try: self._collect_bios()
            except Exception: pass
            # 30/12/2026: a console whose emulator is already installed is configured as soon as its games arrive.
            try: arrivals=self._configure_arrivals(started_at)
            except Exception: arrivals=[]
            self._setup_arrivals=arrivals
            # after a scan, ROMDeck may ask once per console with games and no emulator.
            self._setup_round=set();self._setup_pending=True
            if arrivals and isinstance(result,dict): result={**result,'arrivals':arrivals}
            return result
        return {'job_id':self.jobs.submit('scan',worker)}

    def refresh_catalog(self,force=False):
        url=self.settings.data['catalog_url']
        if not url: raise ValueError('Configure catalog_url first')
        return {'job_id':self.jobs.submit('catalog',lambda cancel,progress: self._catalog_task(
            url,force,cancel,progress))}

    def _catalog_task(self,url,force,cancel,progress):
        progress(5,'request',0,'Récupération du catalogue')
        if cancel.is_set(): raise InterruptedError()
        try:
            store=StoreClient(url,self.base/'store-cache')
        except ValueError:
            store=None
        if store is not None:
            bootstrap=store.bootstrap(fresh=bool(force))
            with self._store_bootstrap_lock: self._store_bootstrap_memo=None
            progress(100,'complete',100,'Catalogue GameSourceHub actualisé')
            return {'status':'refreshed','source':'gamesourcehub-rom-discovery',
                    'games':int(bootstrap.get('gameCount') or 0),
                    'releases':int(bootstrap.get('releaseCount') or 0),
                    'catalog_revision':str(bootstrap.get('catalogRevision') or '')[:120],
                    'link_quality_revision':str(bootstrap.get('linkQualityRevision') or '')[:120]}
        result=fetch(self.db,url,force=force,min_interval=self.settings.data['catalog_refresh_seconds'])
        progress(100,'complete',100,str(result.get('status')))
        return result

    def install(self,source,system,replace=False,expected_sha256=''):
        root=self.settings.data['install_root']
        if not root: raise ValueError('Configure install_root first')
        allowed=self.settings.data['rom_roots']
        # The copy ROMDeck writes into its install folder is ROMDeck's (the source stays
        # where it was): test machine, 16/11/2026, an imported copy could not be uninstalled
        # (« propriété ROMDeck non prouvée »). Only a newly written copy is marked.
        return {'job_id':self.jobs.submit('install',lambda cancel,progress: self._install_task(
            Path(source),system,Path(root),[Path(p) for p in allowed],cancel,progress,
            bool(replace),str(expected_sha256),managed_file=True))}

    def _record_install(self, path: str, system: str, root: Path, sha: str, source_id='',
                        catalog_game_id='', managed_file=False, installed_version='', version_source='',
                        size=None):
        from .scanner import display_title
        target=Path(path).resolve()
        st=target.stat()
        uid=uuid.uuid5(uuid.NAMESPACE_URL,str(target)).hex
        with self.db.transaction() as con:
            con.execute('''INSERT INTO roms(id,root,path,system,title,size,mtime_ns,sha256,
              last_seen,preferred_source_id,installed,imported_at,present,catalog_game_id,managed_file,
              installed_version,version_source)
              VALUES(?,?,?,?,?,?,?,?,?,?,1,?,1,?,?,?,?)
              ON CONFLICT(path) DO UPDATE SET installed=1,present=1,uninstalled_at=0,sha256=excluded.sha256,
              size=excluded.size,mtime_ns=excluded.mtime_ns,
              preferred_source_id=CASE WHEN excluded.preferred_source_id<>''
                THEN excluded.preferred_source_id ELSE roms.preferred_source_id END,
              catalog_game_id=CASE WHEN excluded.catalog_game_id<>''
                THEN excluded.catalog_game_id ELSE roms.catalog_game_id END,
              managed_file=CASE WHEN excluded.managed_file=1 THEN 1 ELSE roms.managed_file END,
              installed_version=CASE WHEN excluded.installed_version<>''
                THEN excluded.installed_version ELSE roms.installed_version END,
              version_source=CASE WHEN excluded.installed_version<>''
                THEN excluded.version_source ELSE roms.version_source END''',
              (uid,str(root.resolve()),str(target),system,display_title(target,system),
               int(size) if isinstance(size,int) and size>0 else st.st_size,
               st.st_mtime_ns,sha,uuid.uuid4().hex,source_id,time.time(),catalog_game_id,
               int(bool(managed_file)),str(installed_version or '')[:80],str(version_source or '')[:120]))
        return uid

    def _install_task(self, source,system,root,roots,cancel,progress,replace,sha,source_id='',
                      catalog_game_id='',managed_file=False,installed_version='',version_source='',
                      version_requirements=None,version_release_id='',allow_identical=False,
                      consume_source=False):
        result=import_rom(source,system,root,roots,cancel,progress,replace,sha,
                          allow_identical=allow_identical,consume_source=consume_source)
        rom_id=self._record_install(result['path'],system,root,result.get('sha256',''),source_id,catalog_game_id,
                                    managed_file and result.get('state')=='installed',installed_version,version_source)
        self._refresh_disc_playlist(Path(result['path']),system,root,managed_file,source_id,catalog_game_id)
        if version_requirements is not None:
            replace_gamesourcehub_requirements(self.db,rom_id,version_release_id,version_requirements)
        return {**result,'rom_id':rom_id,'emulator_profile':auto_configure(self.db,system,self.home)}

    def _refresh_disc_playlist(self, disc_path: Path, system: str, root: Path, managed=False,
                               source_id='', catalog_game_id=''):
        """Keep `<Title>.m3u` in step with the discs installed next to each other.

        The playlist inherits the disc's catalog identity, hence its title and cover."""
        try:
            playlist=refresh_playlist(disc_path,system)
            if playlist is None: return None
            digest=hashlib.sha256(playlist.read_bytes()).hexdigest()
            return self._record_install(str(playlist),system,root,digest,source_id,catalog_game_id,bool(managed))
        except (OSError,ValueError):
            return None

    def _install_folder_task(self, folder, system, root, roots, cancel, progress,
                             source_id='', catalog_game_id='', managed_file=False, version_source=''):
        result=import_rom_folder(Path(folder),system,root,roots,cancel,progress,True)
        rom_id=self._record_install(result['path'],system,root,result.get('sha256',''),source_id,
                                    catalog_game_id,managed_file,'',version_source,size=result.get('bytes'))
        return {**result,'rom_id':rom_id,'emulator_profile':auto_configure(self.db,system,self.home)}

    def _install_bundle_task(self, primary, members, system, root, roots, cancel, progress,
                             source_id='', catalog_game_id='', managed_file=False,
                             installed_version='', version_source='', consume_source=False):
        result=import_rom_bundle(primary,[Path(value) for value in members],system,root,roots,
                                 cancel,progress,consume_source)
        rom_id=self._record_install(result['path'],system,root,result.get('sha256',''),source_id,
                                    catalog_game_id,managed_file,installed_version,version_source,
                                    size=result.get('bytes'))
        self._refresh_disc_playlist(Path(result['path']),system,root,managed_file,source_id,catalog_game_id)
        return {**result,'rom_id':rom_id,
                'emulator_profile':auto_configure(self.db,system,self.home)}

    def download_release(self, release_id: str, system: str):
        # Historic JSON-catalog path, older than the GameSourceHub contract (preflight,
        # consent, mandatory SHA-256). No longer exposed over RPC (audit B-16, 18/11/2026);
        # kept for internal callers, and it now refuses a release without a SHA-256.
        if system not in SYSTEMS: raise ValueError('Unknown system')
        releases=self.db.query('SELECT * FROM releases WHERE id=?',(release_id,))
        if not releases: raise ValueError('Release not found')
        release=releases[0]
        games=self.db.query('SELECT system FROM catalog_games WHERE id=?',(release['game_id'],))
        if not games or games[0]['system'] != system:
            raise ValueError('Release platform does not match the catalog game')
        if release['kind']!='base':
            raise ValueError('Updates/DLC need separate emulator-specific install adapters')
        if not release['url']: raise ValueError('No direct HTTPS URL available')
        if not re.fullmatch(r'[0-9a-f]{64}',str(release.get('sha256') or '').lower()):
            raise ValueError('Release without a SHA-256: refused, nothing would verify the payload')
        from urllib.parse import urlsplit, unquote
        filename=Path(unquote(urlsplit(release['url']).path)).name
        if not filename or filename in ('.','..') or len(filename)>220:
            raise ValueError('Invalid filename')
        if Path(filename).suffix.lower() not in SYSTEMS[system].extensions:
            raise ValueError('File format is not compatible with this system')
        storage=self._staging()/'downloads'/system
        storage.mkdir(parents=True,exist_ok=True)
        root=self.settings.data['install_root']
        if not root: raise ValueError('Configure install_root before downloading')
        def pipeline(cancel,progress):
            def download_progress(percent,stage,stage_percent,detail):
                progress(percent*.68,stage,stage_percent,detail)
            result=download_file(release['url'],storage/filename,
                self.settings.data['safe_remote_domains'],release['sha256'] or '',
                cancel,download_progress)
            if cancel.is_set(): raise InterruptedError('Cancelled after download')
            def install_progress(percent,stage,stage_percent,detail):
                progress(68+percent*.32,stage,stage_percent,detail)
            done=self._install_task(Path(result['path']),system,Path(root),
                [self._staging()/'downloads'],cancel,install_progress,False,result['sha256'],release['source_id'],
                managed_file=True,installed_version=release.get('version') or '',
                version_source=f"catalog-release:{release_id}",consume_source=True)
            if not self.settings.data.get('keep_downloads_after_install'):
                for leftover in (Path(result['path']),Path(result['path']+'.part.json'),
                                 Path(result['path']+'.romdeck-download.lock')):
                    if leftover.parent.resolve()==storage.resolve() and not leftover.is_symlink():
                        leftover.unlink(missing_ok=True)
            return {'download':result,'install':done}
        return {'job_id':self.jobs.submit('download-install',pipeline)}

    def store_release_preview(self, release_id: str, system: str, game_id: str,
                              source_id: str = ''):
        return public_store_install_plan(store_install_plan(
          self._store(),release_id,system,game_id,self.settings.data['install_root'],
          self.settings.data['safe_remote_domains'],self.db,self.settings.data['bios_roots'],self.home,
          source_id))

    def _acquisition_space(self, plan: dict, system: str) -> tuple[list[str],list[str]]:
        """Room needed at the busiest moment, from the sizes GameSourceHub's inspection lists:
        archive (when its size is known) + extracted content (+ the XISO an Xbox Redump disc
        becomes) in the downloads folder; the final file in the library only when it is on
        another disk (same disk: the import hard-links the download)."""
        inspection=plan.get('inspection') if isinstance(plan.get('inspection'),dict) else {}
        members=[item for item in (inspection.get('members') or []) if isinstance(item,dict)
                 and isinstance(item.get('size'),int)]
        archive=str(inspection.get('kind') or '').endswith('_directory') and bool(members)
        download=int(plan.get('expected_size') or 0)
        extracted=sum(item['size'] for item in members) if archive else 0
        xiso=sum(item['size']-XBOX_GAME_OFFSET for item in members
                 if system=='xbox' and str(item.get('name','')).lower().endswith('.iso')
                 and item['size']>XBOX_GAME_OFFSET+65536)
        final=xiso or extracted or download
        if xiso and filesystem_type(self._staging()) in COLLAPSE_FILESYSTEMS:
            xiso=0   # converted in place, no second file
        need_staging=download+extracted+xiso
        if not need_staging: return [],[]
        # Review (24/11/2026): « environ 0.0 Gio » for a 290 Ko game. Mio below 1 Gio, Kio below 1 Mio.
        gib=lambda value:(f'{value/1024**3:.1f} Gio' if value>=1024**3 else f'{max(1,round(value/1024**2))} Mio' if value>=1024**2
                          else f'{max(1,round(value/1024))} Kio')
        blockers=[];notices=[]
        staging=self._staging();library=Path(self.settings.data.get('install_root') or '')
        try:
            staging.mkdir(parents=True,exist_ok=True)
            needs={staging.stat().st_dev:[need_staging,staging]}
            if library.is_dir():
                device=library.stat().st_dev
                if device not in needs: needs[device]=[final,library]
            for need,path in needs.values():
                free=shutil.disk_usage(path).free
                if need and free<need+256*1024*1024:
                    blockers.append(f'Espace disque insuffisant dans {path} : environ {gib(need)} nécessaires, {gib(free)} libres')
        except OSError:
            return [],[]
        if archive and not download:
            notices.append(f'Place nécessaire : environ {gib(need_staging)} pendant l’installation, plus l’archive téléchargée (taille non annoncée)')
        return blockers,notices

    def store_acquisition_preview(self, release_id: str, system: str, game_id: str,
                                  artifact_id: str = '', source_id: str = '',
                                  selected_requirement_ids=()):
        emulator,context=emulator_environment(system,self.db,self.home)
        store=self._store()
        plan=public_game_acquisition_plan(game_acquisition_plan(
          store,release_id,system,game_id,artifact_id,
          self.settings.data['install_root'],context,emulator,self.settings.data['bios_roots'],self.home,
          source_id,self.db,selected_requirement_ids,self._adapter_assets(store,system,emulator.get('adapter',''))))
        blockers,notices=self._acquisition_space(plan,plan.get('system') or system)
        if notices: plan['notices']=[*(plan.get('notices') or []),*notices]
        if blockers:
            plan['blockers']=[*(plan.get('blockers') or []),*blockers]
            plan['allowed']=False;plan['preview_token']=''
        return plan

    def acquire_store_release(self, release_id: str, system: str, game_id: str,
                              artifact_id: str, preview_token: str, source_id: str = '',
                              selected_requirement_ids=()):
        """Acquire one provider-authorized candidate, inspect it, then import it."""
        store=self._store()
        emulator,context=emulator_environment(system,self.db,self.home)
        current=confirm_game_acquisition(store,release_id,system,game_id,artifact_id,
                                         preview_token,self.settings.data['install_root'],context,
                                         emulator,self.settings.data['bios_roots'],self.home,source_id,self.db,
                                         selected_requirement_ids,self._adapter_assets(store,system,emulator.get('adapter','')))
        # Confirmation owns the canonical platform identity. Provider aliases
        # such as gamecube must never leak back into the asynchronous worker.
        system=current['system']
        space_blockers,_notices=self._acquisition_space(current,system)
        if space_blockers: raise OSError(' ; '.join(space_blockers))
        token=__import__('hashlib').sha256((release_id+':'+artifact_id).encode()).hexdigest()[:24]
        storage=self._staging()/'downloads'/'gamesourcehub-acquisition'/token
        root=Path(self.settings.data['install_root'])
        def pipeline(cancel,progress):
            emulator_result={};emulator_share=15 if current.get('emulator_requirement') else 0
            emulator=current.get('emulator_requirement',{})
            if emulator.get('action')=='install':
                install_plan=emulator.get('_install_plan')
                if not isinstance(install_plan,dict):
                    raise ValueError("Plan d'émulateur absent de la confirmation")
                def emulator_progress(percent,stage,stage_percent,detail):
                    progress(emulator_share*percent/100,stage,stage_percent,detail)
                emulator_result=install_emulator(install_plan,self.home,cancel,emulator_progress)
            core=current.get('core_requirement',{});core_result={}
            core_share=15 if core else 0
            if core.get('action')=='install':
                core_plan=core.get('_install_plan')
                if not isinstance(core_plan,dict):
                    ensure_core_destination(self.home,system)
                    core_plan=core_component_plan(store,core.get('component_id',''),system,self.home)
                    for key in ('core_id','version','archive_size'):
                        if core_plan.get(key)!=core.get(key):
                            raise ValueError("Le core RetroArch a changé depuis la confirmation")
                if not core_plan.get('allowed'):
                    raise PermissionError(' ; '.join(core_plan.get('blockers',[])))
                def core_progress(percent,stage,stage_percent,detail):
                    progress(emulator_share+core_share*percent/100,stage,stage_percent,detail)
                core_result=install_core_component(core_plan,self.base,cancel,core_progress)
            if core:
                selected=choose_system_retroarch_core(self.db,system,core.get('core_id',''),self.home)
                core_result={**core_result,'profile':selected,'core_id':core.get('core_id')}
            if emulator:
                progress(max(1,emulator_share+core_share-2),'emulator-configure',90,
                         "Configuration du profil de lancement ROMDeck")
                profile=auto_configure(self.db,system,self.home)
                if profile.get('status') not in ('configured','already_configured'):
                    raise RuntimeError(profile.get('reason') or "Profil d'émulateur non configuré")
                emulator_result={**emulator_result,'profile':profile,
                                 'adapter':emulator.get('adapter'),'system':system}
            dependency_results=[]
            dependencies=current.get('system_asset_requirements',[])
            installable=[item for item in dependencies if item.get('allowed')]
            dependency_share=15 if installable else 0
            for index,dependency in enumerate(installable):
                if cancel.is_set():
                    raise InterruptedError('Acquisition annulée avant les dépendances système')
                start=emulator_share+core_share+dependency_share*index/max(1,len(installable))
                span=dependency_share/max(1,len(installable))
                def dependency_progress(percent,stage,stage_percent,detail,start=start,span=span):
                    progress(start+span*percent/100,stage,stage_percent,detail)
                if dependency.get('install_route')=='adapter':
                    dependency_results.append(self._install_adapter_dependency(
                        store,system,dependency,cancel,dependency_progress))
                    continue
                dependency_results.append(install_system_asset(
                    self.db,store,dependency['requirement_id'],dependency['preview_token'],
                    self.settings.data['bios_roots'],self._staging()/'system-downloads',
                    cancel,dependency_progress,current.get('_dependency_context') or {**context,'platform':system}))
                self._discard_system_staging(dependency['requirement_id'])
            if dependency_results: self._refresh_launch_layers()
            eden_assets={}
            if system=='switch':
                eden_assets=prepare_eden_switch_assets(self.home)
            def acquisition_progress(percent,stage,stage_percent,detail):
                prerequisite_share=emulator_share+core_share+dependency_share
                progress(prerequisite_share+percent*(70-prerequisite_share)/100,
                         stage,stage_percent,detail)
            acquired=acquire_game_artifact(current,storage,system,cancel,acquisition_progress,
                                            self.base/'tools')
            inspected=Path(acquired['inspection']['path'])
            if cancel.is_set(): raise InterruptedError('Acquisition annulée avant import')
            def install_progress(percent,stage,stage_percent,detail):
                progress(70+percent*.3,stage,stage_percent,detail)
            if system=='xbox' and not acquired['inspection'].get('bundle') and xbox_disc_layout(inspected)=='redump':
                # xemu reads only the game partition: keep that (XISO) instead of the full dump.
                def convert_progress(percent,stage,stage_percent,detail):
                    progress(70,stage,stage_percent,detail)
                progress(70,'convert',0,'Écriture de la partition de jeu Xbox (XISO)')
                # In place on ext4/XFS (no second 7 GB file); a full copy otherwise.
                if not collapse_xbox_video_partition(inspected):
                    converted=extract_game_partition(inspected,storage/'xiso'/inspected.name,cancel,convert_progress)
                    if acquired['inspection'].get('archive'):
                        inspected.unlink(missing_ok=True)   # extracted from the archive by ROMDeck
                    inspected=converted
            if acquired['inspection'].get('folder'):
                installed=self._install_folder_task(acquired['inspection']['folder'],system,root,[storage],
                  cancel,install_progress,'gamesourcehub-provider',game_id,True,
                  f'gamesourcehub-acquisition:{release_id}')
            elif acquired['inspection'].get('bundle'):
                installed=self._install_bundle_task(inspected,
                  acquired['inspection'].get('bundle_files',[]),system,root,[storage],cancel,
                  install_progress,'gamesourcehub-provider',game_id,True,'',
                  f'gamesourcehub-acquisition:{release_id}',consume_source=True)
            else:
                installed=self._install_task(inspected,system,root,[storage],cancel,install_progress,
                  False,'','gamesourcehub-provider',game_id,True,'',
                  f'gamesourcehub-acquisition:{release_id}',[],release_id,True,consume_source=True)
            # GameSourceHub romsetConformance: the set matches another core than the
            # console's; install it if needed and select it for this game only.
            game_core=current.get('game_core_requirement') or {}
            game_core_result={}
            if game_core.get('core_id') and installed.get('rom_id'):
                if game_core.get('action')=='install':
                    plan=game_core.get('_install_plan')
                    if not isinstance(plan,dict) or not plan.get('allowed'):
                        raise PermissionError('Core RetroArch conforme non préparé')
                    install_core_component(plan,self.base,cancel,lambda *args:None)
                game_core_result=choose_game_retroarch_core(self.db,installed['rom_id'],game_core['core_id'],self.home)
            staging_removed=self._discard_staging(storage)
            # 21/11/2026: a game acquired without its Store page opened had no cover in the Library
            # (the card is kept when the page opens). Kept here too; a failure only costs the cover.
            try: self.store_detail(game_id)
            except Exception: pass
            return {'navigation':'completed','acquisition':'completed','staging_removed':staging_removed,
                    'game_core':{'core_id':game_core.get('core_id',''),
                                 'selected':bool(game_core_result)} if game_core else {},
                    'extraction':'completed' if acquired['inspection']['archive'] else 'not_required',
                    'import':'completed','launch':'not_attempted',
                    'release_id':release_id,'artifact_id':artifact_id,
                    'local_sha256':acquired['local_sha256'],
                    'upstream_verified':acquired['upstream_verified'],
                    'emulator':emulator_result,'core':core_result,'system_assets':dependency_results,
                    'eden_switch_assets':eden_assets,
                    'download':acquired['download'],'inspection':acquired['inspection'],
                    'install':installed}
        request={'version':1,'release_id':release_id,'system':system,
                 'game_id':game_id,'artifact_id':artifact_id,'source_id':source_id,
                 'selected_requirement_ids':list(current.get('selected_system_requirement_ids',[]))}
        return {'job_id':self.jobs.submit('store-acquisition-import',pipeline,request)}

    def _queue_store_install(self,store,current,release_id,system,game_id,source_id,request,
                             version_source_prefix='gamesourcehub-preflight'):
        """Queue one already revalidated base/update contract without exposing its URL."""
        url=current['url'];filename=current['filename'];expected_sha=current['sha256']
        installed_version=current['version']
        version_source=(f'{version_source_prefix}:{release_id}' if installed_version else '')
        root=self.settings.data['install_root']
        token=__import__('hashlib').sha256(release_id.encode()).hexdigest()[:24]
        storage=self._staging()/'downloads'/'gamesourcehub'/token
        storage.mkdir(parents=True,exist_ok=True)
        def pipeline(cancel,progress):
            emulator=current.get('emulator_requirement',{})
            emulator_result={}
            emulator_share=20 if emulator else 0
            if emulator.get('action')=='install':
                plan=emulator.get('_install_plan')
                if not isinstance(plan,dict): raise ValueError("Plan d'émulateur absent de la confirmation")
                def emulator_progress(percent,stage,stage_percent,detail):
                    progress(emulator_share*percent/100,stage,stage_percent,detail)
                emulator_result=install_emulator(plan,self.home,cancel,emulator_progress)
            if emulator:
                progress(max(1,emulator_share-2),'emulator-configure',90,
                         "Configuration du profil de lancement ROMDeck")
                profile=auto_configure(self.db,system,self.home)
                if profile.get('status') not in ('configured','already_configured'):
                    raise RuntimeError(profile.get('reason') or "Profil d'émulateur non configuré")
                emulator_result={**emulator_result,'profile':profile,
                                 'adapter':emulator.get('adapter'),'system':system}
            dependency_results=[]
            dependencies=current.get('system_asset_requirements',[])
            dependency_share=20 if dependencies else 0
            for index,dependency in enumerate(dependencies):
                if cancel.is_set(): raise InterruptedError('Installation annulée avant les dépendances système')
                start=emulator_share+dependency_share*index/max(1,len(dependencies))
                span=dependency_share/max(1,len(dependencies))
                def dependency_progress(percent,stage,stage_percent,detail,start=start,span=span):
                    progress(start+span*percent/100,stage,stage_percent,detail)
                dependency_results.append(install_system_asset(
                    self.db,store,dependency['requirement_id'],dependency['preview_token'],
                    self.settings.data['bios_roots'],self._staging()/'system-downloads',
                    cancel,dependency_progress))
                self._discard_system_staging(dependency['requirement_id'])
            def download_progress(percent,stage,stage_percent,detail):
                prerequisite_share=emulator_share+dependency_share
                progress(prerequisite_share+percent*(68-prerequisite_share)/100,stage,stage_percent,detail)
            result=download_file(url,storage/filename,
                current.get('_download_hosts') or self.settings.data['safe_remote_domains'],expected_sha,
                cancel,download_progress)
            if result.get('bytes')!=current['size']:
                if result.get('status')=='downloaded': Path(result['path']).unlink(missing_ok=True)
                raise ValueError('La taille téléchargée ne correspond pas au préflight certifié')
            if cancel.is_set(): raise InterruptedError('Cancelled after download')
            def install_progress(percent,stage,stage_percent,detail):
                progress(68+percent*.32,stage,stage_percent,detail)
            replacing=current.get('artifact_kind')=='update'
            done=self._install_task(Path(result['path']),system,Path(root),
                [self._staging()/'downloads'],cancel,install_progress,replacing,result['sha256'],current['source_id'],game_id,True,
                installed_version,version_source,current.get('version_requirements',[]),release_id,
                consume_source=True)
            return {'download':result,'install':done,'release_id':release_id,
                    'emulator':emulator_result,'system_assets':dependency_results,
                    'staging_removed':self._discard_staging(storage)}
        kind='store-update-install' if current.get('artifact_kind')=='update' else 'store-download-install'
        return {'job_id':self.jobs.submit(kind,pipeline,request)}

    def download_store_release(self, release_id: str, system: str, game_id: str,
                               preview_token: str, source_id: str = ''):
        """Install exactly the verified GameSourceHub artifact the user previewed."""
        store=self._store()
        current=confirm_store_install(store,release_id,system,game_id,preview_token,
                                      self.settings.data['install_root'],
                                      self.settings.data['safe_remote_domains'],self.db,
                                      self.settings.data['bios_roots'],self.home,source_id)
        request={'version':1,'release_id':release_id,'system':system,'game_id':game_id,
                 'source_id':source_id}
        return self._queue_store_install(store,current,release_id,system,game_id,source_id,request)

    def install_store_supplement(self,release_id,supplement_id,system,game_id,catalog_revision,
                                 source_id,preview_token):
        """Install only a freshly revalidated, certified whole-file supplement."""
        store=self._store()
        supplement=store.supplement_preflight(
          release_id,supplement_id,game_id,catalog_revision,source_id)
        contract=supplement.get('_install_contract')
        if not isinstance(contract,dict) or not contract:
            raise PermissionError("Ce complément ne fournit pas de manifeste d’installation certifié")
        current=confirm_store_install(store,supplement_id,system,game_id,preview_token,
          self.settings.data['install_root'],self.settings.data['safe_remote_domains'],self.db,
          self.settings.data['bios_roots'],self.home,source_id,contract)
        request={'version':1,'release_id':release_id,'supplement_id':supplement_id,
          'catalog_revision':catalog_revision,'system':system,'game_id':game_id,'source_id':source_id}
        return self._queue_store_install(store,current,supplement_id,system,game_id,source_id,
          request,'gamesourcehub-supplement')

    @staticmethod
    def _job_recovery(source):
        try: request=json.loads(source.get('request_json') or '{}')
        except (TypeError,ValueError): return None
        if not isinstance(request,dict) or request.get('version')!=1: return None
        kind=source.get('kind')
        if kind=='system-asset-install':
            requirement_id=request.get('requirement_id')
            if (not isinstance(requirement_id,str) or not requirement_id.startswith('sys:')
                    or len(requirement_id)>240): return None
            raw=request.get('context') if isinstance(request.get('context'),dict) else {}
            context={key:str(raw.get(key) or '')[:limit] for key,limit in (
              ('platform',96),('content_type',32),('emulator',96),('adapter_id',96))}
            return {'kind':kind,'requirement_id':requirement_id,'context':context}
        if kind=='emulator-install':
            system=request.get('system')
            if system not in SYSTEMS: return None
            return {'kind':kind,'system':system}
        if kind=='emulator-update':
            system=request.get('system')
            if system not in SYSTEMS: return None
            return {'kind':kind,'system':system}
        if kind=='romm-install':
            romm_id=request.get('romm_id')
            if isinstance(romm_id,bool) or not isinstance(romm_id,int) or not 0<romm_id<2**31: return None
            return {'kind':kind,'romm_id':romm_id}
        if kind not in ('store-download-install','store-update-install','store-acquisition-import'): return None
        release_id=request.get('release_id');system=request.get('system');game_id=request.get('game_id')
        if (not isinstance(release_id,str) or not release_id or len(release_id)>240
                or system not in SYSTEMS or not isinstance(game_id,str) or not game_id
                or len(game_id)>240): return None
        source_id=str(request.get('source_id') or '')[:160]
        if source_id and not source_id.startswith('source:'): return None
        result={'kind':kind,'release_id':release_id,'system':system,'game_id':game_id,
                'source_id':source_id}
        supplement_id=request.get('supplement_id')
        if supplement_id is not None:
            revision=str(request.get('catalog_revision') or '')[:120]
            if (not isinstance(supplement_id,str) or not supplement_id.startswith('sup:')
                    or len(supplement_id)>240 or not revision): return None
            result['supplement_id']=supplement_id;result['catalog_revision']=revision
        if kind=='store-acquisition-import':
            artifact_id=request.get('artifact_id')
            if not isinstance(artifact_id,str) or not artifact_id or len(artifact_id)>240:return None
            result['artifact_id']=artifact_id
            selected=request.get('selected_requirement_ids',[])
            if not isinstance(selected,list) or len(selected)>16:return None
            selected=[value for value in selected if isinstance(value,str)
                      and value.startswith('sys:') and len(value)<=240]
            if len(selected)!=len(request.get('selected_requirement_ids',[])):return None
            result['selected_requirement_ids']=selected
        return result

    def job_dismiss(self,ids):
        """Ergonomics B11 (24/11/2026): « 2 à corriger » stayed on the Downloads tab for ever, old failures the
        player could neither fix nor put away. A failed, cancelled or interrupted task can be put away: it leaves the
        « à corriger » count and the resume offer, its row and its error stay under « Toutes ». Nothing on disk is
        touched; the partial files of a task put away are left to the download cleanup, which asks first."""
        if isinstance(ids,str): ids=[ids]
        if not isinstance(ids,list) or not 1<=len(ids)<=64: raise ValueError('Liste de tâches invalide')
        if any(not isinstance(jid,str) or not re.fullmatch(r'[0-9a-f]{32}',jid) for jid in ids): raise ValueError('Tâche inconnue')
        dismissed=[]
        with self._job_retry_lock:
            for jid in dict.fromkeys(ids):
                rows=self.db.query('SELECT state FROM jobs WHERE id=?',(jid,))
                if rows and rows[0].get('state') in ('failed','cancelled','interrupted'):
                    self.db.job_update(jid,state='dismissed',stage='dismissed'); dismissed.append(jid)
        return {'dismissed':dismissed}

    def job_retry(self,id):
        with self._job_retry_lock:
            return self._job_retry_locked(id)

    def _job_retry_locked(self,id):
        rows=self.db.query('SELECT * FROM jobs WHERE id=?',(id,))
        if not rows: raise ValueError('Tâche inconnue')
        source=rows[0]
        if source.get('state') not in ('interrupted','cancelled','failed'):
            raise ValueError("Cette tâche n'est pas reprenable")
        request=self._job_recovery(source)
        if not request: raise ValueError('Cette tâche ne contient aucune reprise sûre')
        if request['kind']=='system-asset-install':
            context=request.get('context') or {}
            arguments=((request['requirement_id'],context.get('platform',''),
                        context.get('content_type','bios'),context.get('emulator',''))
                       if any(context.values()) else (request['requirement_id'],))
            preview=self.system_asset_preview(*arguments)
            if not preview.get('allowed'):
                raise PermissionError(' ; '.join(preview.get('blockers') or ['Asset système non installable']))
            result=self.system_asset_install(request['requirement_id'],preview['preview_token'],*arguments[1:])
            self.db.job_update(id,state='retried',stage='retried',detail='Nouvelle tâche créée après préflight')
            return result
        if request['kind']=='emulator-install':
            preview=self.emulator_install_preview(request['system'])
            if not preview.get('allowed'):
                raise PermissionError(' ; '.join(preview.get('blockers') or ['Émulateur non installable']))
            result=self.emulator_install(request['system'],preview['preview_token'])
            self.db.job_update(id,state='retried',stage='retried',detail='Nouvelle tâche créée après préflight')
            return result
        if request['kind']=='romm-install':
            # The .part kept in the downloads folder is resumed by the new job.
            result=self.romm_install(request['romm_id'])
            self.db.job_update(id,state='retried',stage='retried',detail='Nouvelle tâche créée après préflight')
            return result
        if request['kind']=='emulator-update':
            preview=self.emulator_update_preview(request['system'])
            if not preview.get('allowed'):
                raise PermissionError(' ; '.join(preview.get('blockers') or ['Mise à jour émulateur indisponible']))
            result=self.emulator_update(request['system'],preview['preview_token'])
            self.db.job_update(id,state='retried',stage='retried',detail='Nouvelle tâche créée après préflight')
            return result
        if request['kind']=='store-acquisition-import':
            # GameSourceHub may publish new evidence (archive.preferredMember…) right
            # after a first inspection, so the confirmation can differ from a preview
            # made a second earlier (test machine, 16/11/2026). A retry the player asked for
            # previews again once before giving up; a real change still blocks.
            for attempt in range(2):
                preview=self.store_acquisition_preview(request['release_id'],request['system'],
                                                       request['game_id'],request['artifact_id'],request['source_id'],
                                                       request.get('selected_requirement_ids',[]))
                if not preview.get('allowed'):
                    raise PermissionError(' ; '.join(preview.get('blockers') or ['Acquisition non prête']))
                try:
                    result=self.acquire_store_release(request['release_id'],request['system'],request['game_id'],
                                                      request['artifact_id'],preview['preview_token'],request['source_id'],
                                                      request.get('selected_requirement_ids',[]))
                    break
                except ValueError as exc:
                    if attempt or 'aperçu d’acquisition a changé' not in str(exc): raise
            self.db.job_update(id,state='retried',stage='retried',detail='Nouvelle acquisition créée après préflight')
            return result
        if request.get('supplement_id'):
            preview=self.store_supplement_preview(request['release_id'],request['supplement_id'],
              request['system'],request['game_id'],request['catalog_revision'],request['source_id'])
            install_plan=preview.get('install_plan') if isinstance(preview,dict) else None
            if not isinstance(install_plan,dict) or not install_plan.get('allowed'):
                raise PermissionError(' ; '.join((install_plan or {}).get('blockers')
                  or ['Complément non installable']))
            result=self.install_store_supplement(request['release_id'],request['supplement_id'],
              request['system'],request['game_id'],request['catalog_revision'],request['source_id'],
              install_plan['preview_token'])
            self.db.job_update(id,state='retried',stage='retried',detail='Nouvelle update créée après préflight')
            return result
        # download_store_release always runs a fresh GameSourceHub preflight;
        # no persisted URL, token, checksum or local path is trusted here.
        preview=self.store_release_preview(request['release_id'],request['system'],request['game_id'],
                                           request['source_id'])
        if not preview.get('allowed'):
            raise PermissionError(' ; '.join(preview.get('blockers') or ['Release non installable']))
        result=self.download_store_release(request['release_id'],request['system'],request['game_id'],
                                           preview['preview_token'],request['source_id'])
        self.db.job_update(id,state='retried',stage='retried',detail='Nouvelle tâche créée après préflight')
        return result

    def job_list(self):
        rows=[]
        for source in self.db.jobs():
            row={k:v for k,v in source.items() if k not in ('result_json','request_json')}
            row['recoverable']=(source.get('state') in ('interrupted','cancelled','failed')
                                and self._job_recovery(source) is not None)
            try: result=__import__('json').loads(source.get('result_json') or '{}')
            except (TypeError,ValueError): result={}
            if source.get('kind')=='library-verify' and isinstance(result,dict) and 'checked' in result:
                # Audit F-04: titles of the games that changed or vanished (bounded).
                row['report']={'mismatch':[str(item.get('title') or '')[:120] for item in result.get('mismatch') or [] if isinstance(item,dict)][:12],
                               'missing':[str(item.get('title') or '')[:120] for item in result.get('missing') or [] if isinstance(item,dict)][:12]}
            # Merged store, contract nova.stores revision 4 (23/12/2026): the catalogue game an acquisition is for, so the
            # store shows that game « installing » with its share done.
            if source.get('kind') in ('store-acquisition-import','store-download-install'):
                try: request=__import__('json').loads(source.get('request_json') or '{}')
                except (TypeError,ValueError): request={}
                game_id=request.get('game_id') if isinstance(request,dict) else None
                if isinstance(game_id,str) and 0<len(game_id)<=240: row['game_id']=game_id
            rom_id=(result.get('rom_id') or (result.get('install') or {}).get('rom_id')) if isinstance(result,dict) else None
            if isinstance(rom_id,str) and len(rom_id)==32:
                row['result']={'rom_id':rom_id}
            if isinstance(result,dict) and (result.get('installed') is True or result.get('updated') is True):
                emulator_system=result.get('emulator_system')
                adapter=result.get('adapter')
                app_id=result.get('app_id')
                if (emulator_system in SYSTEMS and isinstance(adapter,str)
                        and isinstance(app_id,str)):
                    row['result']={**row.get('result',{}),'emulator_system':emulator_system,
                                   'adapter':adapter,'app_id':app_id}
                snapshot=result.get('save_snapshot')
                if isinstance(snapshot,dict) and snapshot.get('state')=='saved':
                    row['result']={**row.get('result',{}),'save_snapshot':str(snapshot.get('name') or '')[:120],
                                   'save_snapshot_files':int(snapshot.get('files') or 0)}
                elif isinstance(snapshot,dict) and snapshot.get('state') in ('empty','skipped'):
                    # Lot 7: say it when nothing was copied, instead of saying nothing.
                    row['result']={**row.get('result',{}),'save_snapshot_state':snapshot['state'],
                                   'save_snapshot_reason':str(snapshot.get('reason') or '')[:160]}
            rows.append(row)
        # Audit R-09: the end-of-task notification names the game (one query for the list).
        ids=sorted({row['result']['rom_id'] for row in rows if isinstance(row.get('result'),dict) and row['result'].get('rom_id')})[:100]
        if ids:
            try:
                titles={item['id']:item['title'] for item in self.db.query(
                  "SELECT r.id,COALESCE(NULLIF(c.title,''),r.title) AS title FROM roms r "
                  "LEFT JOIN catalog_games c ON c.id=r.catalog_game_id WHERE r.id IN ("+",".join("?"*len(ids))+")",tuple(ids))}
            except Exception: titles={}
            for row in rows:
                rom_id=(row.get('result') or {}).get('rom_id')
                if rom_id in titles: row['result']['title']=str(titles[rom_id] or '')[:200]
        return rows
    def job_cancel(self,id): return {'cancel_requested':self.jobs.cancel(id)}

    def _migrate_switch_firmware_layout(self):
        """Ryujinx firmware installed flat by ROMDeck ≤ alpha.165 is invisible to Ryujinx:
        rebuild only that ROMDeck-owned tree as <id>.nca/00 (hard links, backup kept)."""
        results=[]
        try:
            rows=self.db.query("""SELECT target_path FROM system_assets
              WHERE system='switch' AND content_type='firmware' AND emulator='ryujinx'""")
        except Exception:
            return results
        allowed=(self.home/'.var/app').resolve()
        for row in rows:
            target=Path(row['target_path'])
            try:
                if target.name!='registered' or target.is_symlink() or not target.resolve().is_relative_to(allowed):
                    continue
                results.append(migrate_flat_ryujinx_firmware(target))
            except (OSError,ValueError) as exc:
                results.append({'state':'failed','error':type(exc).__name__})
        return results

    def _refresh_launch_layers(self):
        try: write_launch_layers(self.db,self.settings.data['bios_roots'],self.home,
                                 self.settings.data.get('retroarch_save_root') or '',
                                 self.settings.data.get('render_profiles') or {})
        except (OSError,RuntimeError): pass
        self._refresh_dolphin_pad_names()

    def _refresh_dolphin_pad_names(self):
        """Dolphin 2509 moved to SDL3, which names the pad differently: keep ROMDeck's
        per-game Dolphin profiles on the name the installed Dolphin reports."""
        from .controllers import DOLPHIN_PROFILE_VERSION,dolphin_gamepad_name,refresh_dolphin_pad_names
        try:
            if not self.db.query("SELECT 1 FROM controller_profiles WHERE adapter='dolphin-emu' AND adapter_version=? LIMIT 1",
                                 (DOLPHIN_PROFILE_VERSION,)): return
            choice=next((row for row in self.db.query("""SELECT executable,args_json FROM emulator_choices
                           UNION ALL SELECT executable,args_json FROM game_emulator_choices""")
                         if 'dolphin' in (str(row['executable'])+str(row['args_json'])).lower()),None)
            if choice is None: return
            try: args=json.loads(choice['args_json'] or '[]')
            except (TypeError,ValueError): args=[]
            refresh_dolphin_pad_names(self.db,dolphin_gamepad_name(choice['executable'],args))
        except (OSError,RuntimeError,ValueError): pass

    def phone_entry_start(self,purpose):
        """A QR code to type a text on the phone (23/11/2026); the page lives on this console's local address."""
        from .phone_entry import PhoneEntry
        from .netplay import lan_ip
        if getattr(self,'_phone_entry',None) is None: self._phone_entry=PhoneEntry()
        return self._phone_entry.start(str(purpose),lan_ip() or '')

    def phone_entry_status(self,entry_id):
        entry=getattr(self,'_phone_entry',None)
        return entry.status(str(entry_id)) if entry else {'status':'none'}

    def phone_entry_stop(self,entry_id=''):
        entry=getattr(self,'_phone_entry',None)
        return entry.stop(str(entry_id)) if entry else {'stopped':False}

    def _apply_portable_preference(self):
        from .emulator_install import set_portable_preference
        set_portable_preference(self.settings.data.get('portable_emulators') is True)

    def set_setting(self,key,value):
        self.settings.set(key,value)
        if key=='portable_emulators': self._apply_portable_preference()
        if key=='netplay_nickname':
            from . import netplay
            netplay.NICKNAME_OVERRIDE=self.settings.data['netplay_nickname']
        if key=='retroarch_menu_combo':
            from . import emulators
            emulators.RETROARCH_MENU_COMBO=self.settings.data['retroarch_menu_combo'] is not False
        if key in ('retroarch_uniform_image','retroarch_tv_4x3'):
            from . import emulators
            emulators.RETROARCH_UNIFORM_IMAGE=self.settings.data['retroarch_uniform_image'] is not False
            emulators.RETROARCH_TV_4X3=self.settings.data['retroarch_tv_4x3'] is not False
        if key in ('bios_roots','retroarch_menu_combo','retroarch_uniform_image','retroarch_tv_4x3'): self._refresh_launch_layers()
        if key=='ludusavi_saves': self._ludusavi_soon()
        if key=='install_root':
            self.replacement_recovery=recover_replacements(value)
        return {'key':key,'value':self.settings.data[key]}

    # 21/12/2026: patches of the PS3 and Xbox 360 emulators, by the game's serial (module game_patches).
    def _game_patch_target(self,rom_id):
        from .game_patches import GamePatches,SOURCES,ps3_identity,xbox360_identity
        rows=self.db.query('SELECT path,system FROM roms WHERE id=?',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        system=rows[0]['system']
        if system not in SOURCES: return None,system,{},None
        if getattr(self,'_game_patches',None) is None: self._game_patches=GamePatches(self.base,self.home)
        identity=(ps3_identity if system=='ps3' else xbox360_identity)(rows[0]['path'])
        flatpak=None
        if system=='ps3':
            choice=emulator_choice(self.db,system,rom_id)
            if choice:
                values=[str(choice.get('executable') or ''),str(choice.get('args_json') or '')]
                flatpak='net.rpcs3.RPCS3' in ' '.join(values)
        return self._game_patches,system,identity,flatpak

    def game_patches(self,rom_id):
        """« Correctifs de ce jeu »: the patches listed for this game's serial, all off unless the player turned them on."""
        patches,system,identity,flatpak=self._game_patch_target(rom_id)
        if patches is None: return {'supported':False,'console':system,'serial':'','patches':[]}
        if not identity.get('serial'):
            return {'supported':True,'console':system,'serial':'','appVersion':'','patches':[],'list':'none',
                    'configured':False,'canDownload':False,'licence':'','origin':'','checkedAt':0,'reason':'serial'}
        if system=='ps3': return patches.ps3_patches(identity['serial'],identity.get('app_version',''),flatpak)
        return patches.xbox360_patches(identity['serial'])

    def refresh_game_patches(self,rom_id):
        """Asked by the player: downloads the PS3 list (bounded, cached with its licence). The Xbox 360 list is never
        downloaded (its repository publishes no licence)."""
        patches,system,identity,_flatpak=self._game_patch_target(rom_id)
        if patches is not None and system=='ps3' and identity.get('serial'):
            patches.refresh_rpcs3()
        return self.game_patches(rom_id)

    def set_game_patch(self,rom_id,patch_id,enabled):
        patches,system,identity,flatpak=self._game_patch_target(rom_id)
        if patches is None or not identity.get('serial'): raise ValueError('Aucun correctif pour ce jeu')
        if system=='ps3':
            patches.set_ps3_patch(identity['serial'],identity.get('app_version',''),patch_id,bool(enabled),flatpak)
        else:
            patches.set_xbox360_patch(identity['serial'],patch_id,bool(enabled))
        return self.game_patches(rom_id)

    # 21/12/2026: a ROM of the library for another plugin (lot G5), placed by link or copy, never moved (rom_handoff).
    def _handoff_libraries(self):
        return [value for value in self.settings.data.get('rom_roots',[]) if value]

    def roms_for_request(self,system='',digest=''):
        from . import rom_handoff
        from .systems import SYSTEMS
        return rom_handoff.find(self.db,system,digest,known_systems=SYSTEMS)

    def rom_placement_preview(self,rom_id,root,folder='',file_name='',allow_link=True,n64_order=''):
        from . import rom_handoff
        try:
            return rom_handoff.plan(self.db,rom_id,root,folder,file_name,self.home,self._handoff_libraries(),
                                    bool(allow_link),n64_order)
        except rom_handoff.Refused as error:
            return rom_handoff.refused(error)

    def rom_placement(self,rom_id,root,folder='',file_name='',allow_link=True,n64_order=''):
        from . import rom_handoff
        try:
            return rom_handoff.place(self.db,rom_id,root,folder,file_name,self.home,self._handoff_libraries(),
                                     bool(allow_link),n64_order)
        except rom_handoff.Refused as error:
            return rom_handoff.refused(error)

    # 21/12/2026: native PC ports of a game the player owns, from the local catalogue (native_ports.json).
    def native_ports(self,rom_id):
        from . import native_ports
        rows=self.db.query('SELECT path,system FROM roms WHERE id=?',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        return {'rom_id':rom_id,**native_ports.ports_for(rows[0]['path'],rows[0]['system'] or '')}

    def native_port_catalogue(self,system=''):
        from . import native_ports
        system=str(system or '').strip().lower()
        return {'version':1,'ports':[native_ports.public_entry(entry) for entry in native_ports.catalogue()
                                     if not system or entry['system']==system]}

    # Debrid service (PC request of 19/12/2026): the key goes in, never out; without it nothing calls the service.
    def debrid_status(self):
        from . import debrid
        return debrid.public_status(self.base)

    def debrid_configure(self,provider,key):
        """Test the key (never /user), then save it 0600. A refused key is not saved."""
        from . import debrid
        client=debrid.Client(debrid.check_provider(provider),debrid.check_key(key))
        client.test()
        debrid.save(self.base,client.provider,key)
        return {**debrid.public_status(self.base),'tested':True}

    def debrid_test(self):
        from . import debrid
        client=debrid.client_for(self.base)
        if client is None: raise debrid.DebridError('refused','Aucune clé enregistrée')
        client.test()
        return {**debrid.public_status(self.base),'tested':True}

    def debrid_forget(self):
        from . import debrid
        debrid.forget(self.base)
        return debrid.public_status(self.base)

    def debrid_phone_finish(self,entry_id):
        """The key typed on the phone: taken here from the entry, tested and saved; the RPC answers the status only."""
        from . import debrid
        entry=getattr(self,'_phone_entry',None)
        taken=entry.take_secret(str(entry_id)) if entry else None
        if not taken: return {'status':(entry.status(str(entry_id)) if entry else {'status':'none'}).get('status','none')}
        purpose,value=taken
        try: result=self.debrid_configure(purpose.removeprefix('debrid-'),value)
        except debrid.DebridError as exc: return {'status':'refused','reason':str(exc)}
        return {'status':'done','debrid':result}

    # Optional RomM server (PC request of 19/12/2026): nothing is read or sent before the player configures one.
    def romm_status(self):
        from . import romm
        return romm.public_status(self.base)

    def _romm_client(self):
        from . import romm
        config=romm.load(self.base)
        if not config: raise romm.RommError('Aucun serveur de ROM configuré')
        return romm.Client(config['address'],config['token'])

    def romm_configure(self,address,token=''):
        """Checks the server (version without the token, then the console list with it) before keeping anything.
        An empty token keeps the stored one only for the same address: a token never goes to a server it was not typed for."""
        from . import romm
        address=romm.normalise_address(address)
        current=romm.load(self.base)
        if not str(token or '').strip():
            if not current or current['address']!=address: raise romm.RommError('Jeton d’accès vide')
            token=current['token']
        client=romm.Client(address,token)
        version=client.version()
        platforms=client.platforms()
        romm.save(self.base,address,client.token)
        return {**romm.public_status(self.base),'version':version,'platforms':len(platforms)}

    def romm_forget(self):
        from . import romm
        romm.forget(self.base)
        return romm.public_status(self.base)

    def romm_platforms(self):
        client=self._romm_client()
        rows=client.platforms()
        return {'platforms':[{**row,'systemName':SYSTEMS[row['system']].label if row['system'] else ''} for row in rows]}

    def romm_games(self,platform_id,query='',offset=0):
        from . import romm
        return self._romm_client().games(int(platform_id),str(query or ''),int(offset or 0),romm.PAGE_SIZE)

    def romm_install(self,romm_id):
        """Downloads one game of the server into the downloads folder, checks it against the server's checksum, then
        imports it into the install folder like any other download: it is in the library when the job ends."""
        from . import romm
        client=self._romm_client()
        romm_id=int(romm_id)
        plan=romm.install_plan(client,romm_id)
        root=self.settings.data.get('install_root')
        if not root: raise ValueError('Configure install_root before downloading')
        system=plan['system']
        storage=self._staging()/'downloads'/'romm'/system
        def pipeline(cancel,progress):
            def download_progress(percent,stage,stage_percent,detail):
                progress(percent*.68,stage,stage_percent,detail)
            result=romm.download(client,romm_id,plan['file'],storage,cancel,download_progress)
            if cancel.is_set(): raise InterruptedError('Cancelled after download')
            def install_progress(percent,stage,stage_percent,detail):
                progress(68+percent*.32,stage,stage_percent,detail)
            done=self._install_task(Path(result['path']),system,Path(root),[self._staging()/'downloads'],cancel,
                                    install_progress,False,result['sha256'],managed_file=True,consume_source=True)
            leftover=Path(result['path'])
            if leftover.parent.resolve()==storage.resolve() and not leftover.is_symlink(): leftover.unlink(missing_ok=True)
            return {'download':{key:result[key] for key in ('sha256','bytes','checked')},'install':done,
                    'title':plan['title'],'system':system}
        return {'job_id':self.jobs.submit('romm-install',pipeline,{'version':1,'romm_id':romm_id,'system':system,
                                                                     'title':plan['title']})}

    def drive_collections(self):
        """EmuDeck, RetroDECK and ES-DE collections with games, on the console and on plugged drives."""
        from .drive_collections import find
        return find(self.home,self.settings.data['rom_roots'])

    def import_drive_collection(self,roms):
        """one more folder of ROMs, read only (never the install folder, no BIOS or saves change), then its scan."""
        from .drive_collections import find
        if not isinstance(roms,str) or not roms.startswith('/') or len(roms)>4096:
            raise ValueError('Collection invalide')
        collection=next((item for item in find(self.home,self.settings.data['rom_roots']) if item['roms']==roms),None)
        if collection is None:
            raise ValueError('Collection introuvable ou sans jeu ; actualisez la liste')
        if not collection['imported']:
            self.settings.set('rom_roots',[*self.settings.data['rom_roots'],collection['roms']])
        return {'ok':True,'roms':collection['roms'],'games':collection['games'],**self.scan(collection['roms'])}

    def configure_detected_storage(self,roms):
        if not isinstance(roms,str) or not roms.startswith('/') or len(roms)>4096:
            raise ValueError('Stockage détecté invalide')
        candidate=next((item for item in storage_candidates(self.home)
                        if item['roms']==roms),None)
        if candidate is None:
            raise ValueError('Stockage détecté indisponible ; actualisez la détection')
        values={'rom_roots':[candidate['roms']],'install_root':candidate['roms']}
        if candidate['bios']:
            values['bios_roots']=[candidate['bios']]
        if candidate['saves']:
            values['save_roots']=[candidate['saves']]
        applied=self.settings.update(values)
        self.replacement_recovery=recover_replacements(candidate['roms'])
        self._refresh_launch_layers()
        return {'ok':True,'candidate':candidate,'settings':applied}

    def get_settings(self): return dict(self.settings.data)

    def emulator_list(self): return installed_emulators(self.home)
    def emulator_choose(self,system,executable,args): return configure(self.db,system,executable,args)
    def emulator_auto(self,system): return auto_configure(self.db,system,self.home)

    def system_retroarch_cores(self,system):
        result=system_retroarch_options(self.db,system,self.home)
        from .emulators import crt_preset
        result['render']=(self.settings.data.get('render_profiles') or {}).get(system,'')
        result['crtAvailable']=bool(crt_preset(self.home))
        return result

    def system_render_set(self,system,profile=''):
        """Audit F-10: RetroArch rendering for one console; '' gives RetroArch back its own."""
        from .systems import SYSTEMS
        if system not in SYSTEMS: raise ValueError('Console inconnue')
        if profile not in ('','sharp','smooth','crt'): raise ValueError('Rendu inconnu')
        if profile=='crt':
            from .emulators import crt_preset
            if not crt_preset(self.home): raise ValueError('Aucun préréglage CRT de RetroArch trouvé pour le pilote vidéo utilisé')
        profiles=dict(self.settings.data.get('render_profiles') or {})
        if profile: profiles[system]=profile
        else: profiles.pop(system,None)
        self.settings.set('render_profiles',profiles)
        self._refresh_launch_layers()
        return self.system_retroarch_cores(system)

    def system_retroarch_core_choose(self,system,core_id):
        return choose_system_retroarch_core(self.db,system,core_id,self.home)

    def core_components(self,system):
        if system not in SYSTEMS or 'retroarch' not in SYSTEMS[system].emulator_candidates:
            return {'items':[],'total':0,'error':'RetroArch non compatible avec ce système'}
        try:
            result=self._browse_store().core_components(system,host_architecture(),60,0)
            installed={item['id'] for item in system_retroarch_options(self.db,system,self.home)['coreOptions']}
            return {**result,'items':[{**item,'installed':item['core_id'] in installed}
                                      for item in result['items'] if system in item['systems']]}
        except Exception as exc:
            return {'items':[],'total':0,'error':self._store_error(exc)}

    def core_component_preview(self,component_id,system):
        value=core_component_plan(self._store(),component_id,system,self.home)
        public=public_core_component_plan(value)
        if not value.get('allowed'): return public
        token=uuid.uuid4().hex;now=time.time()
        with self._emulator_preview_lock:
            self._core_component_previews={key:item for key,item in self._core_component_previews.items()
              if item['expires_at']>now}
            self._core_component_previews[token]={'expires_at':now+600,'component_id':component_id,
                                                  'system':system,'plan':value}
        public['preview_token']=token
        return public

    def core_component_install(self,component_id,system,preview_token):
        if not isinstance(preview_token,str) or len(preview_token)!=32:
            raise ValueError("Confirmation d’installation du core invalide")
        with self._emulator_preview_lock:
            preview=self._core_component_previews.pop(preview_token,None)
        if (not preview or preview['expires_at']<time.time() or preview['component_id']!=component_id
                or preview['system']!=system):
            raise ValueError("L’aperçu d’installation du core a expiré")
        value=preview['plan']
        current=core_component_plan(self._store(),component_id,system,self.home)
        for key in ('allowed','core_id','filename','archive_size','file_size','_archive_sha','_file_sha','_target','_revision'):
            if current.get(key)!=value.get(key):
                raise ValueError("Le contrat ou la destination du core a changé ; revérifiez")
        def pipeline(cancel,progress):
            result=install_core_component(current,self.base,cancel,progress)
            detected=system_retroarch_options(self.db,system,self.home)
            if not any(item['id']==result['core_id'] for item in detected['coreOptions']):
                raise RuntimeError("Le core installé n’est pas détecté par ROMDeck")
            # The end-of-task notification names the core and its console (24/11/2026).
            from .emulators import RETROARCH_CORES
            label=RETROARCH_CORES.get(str(result.get('core_id') or ''),(str(result.get('core_id') or ''),))[0]
            console=SYSTEMS[system].label if system in SYSTEMS else system
            return {**result,'detected':True,'title':' · '.join(item for item in (label,console) if item)}
        return {'job_id':self.jobs.submit('libretro-core-install',pipeline,
          {'version':1,'component_id':component_id,'system':system})}

    # Emulator settings from ROMDeck, with the controller only (24/11/2026; emulator_settings.py).
    def emulator_settings_list(self,system):
        from .emulator_settings import SCHEMAS, describe
        if system not in SYSTEMS: raise ValueError('Console inconnue')
        emulators=[describe(self.home,adapter,self.base) for adapter in SYSTEMS[system].emulator_candidates if adapter in SCHEMAS]
        # RetroArch core options: shown once the core wrote its file (it ran at least once on this console).
        for adapter,schema in SCHEMAS.items():
            if system in schema.get('systems',()):
                value=describe(self.home,adapter,self.base)
                if value['available']: emulators.append(value)
        return {'system':system,'emulators':emulators}

    def _emulator_settings_token(self,value):
        token=uuid.uuid4().hex;now=time.time()
        with self._emulator_preview_lock:
            self._emulator_settings_previews={key:item for key,item in self._emulator_settings_previews.items() if item['expires_at']>now}
            self._emulator_settings_previews[token]={'expires_at':now+600,'plan':value}
        return token

    def _emulator_settings_take(self,adapter,token):
        if not isinstance(token,str) or len(token)!=32: raise ValueError('Confirmation invalide')
        with self._emulator_preview_lock: item=self._emulator_settings_previews.pop(token,None)
        if not item or item['expires_at']<time.time() or item['plan'].get('adapter')!=adapter:
            raise ValueError('L’aperçu a expiré : revérifie')
        return item['plan']

    def _emulator_running(self,adapter):
        from .emulator_settings import running_emulator
        return running_emulator(adapter,process_table())

    def emulator_settings_preview(self,adapter,changes):
        from .emulator_settings import plan
        value=plan(self.home,adapter,changes)
        if not value['changes']: return {**value,'preview_token':'','allowed':False,'reason':'Aucun changement'}
        running=self._emulator_running(adapter)
        return {**value,'allowed':not running,'reason':f'Fermer {value["label"]} avant de changer ses réglages' if running else '',
                'preview_token':self._emulator_settings_token(value) if not running else ''}

    def emulator_settings_apply(self,adapter,token):
        from .emulator_settings import apply
        return apply(self.home,self.base,adapter,self._emulator_settings_take(adapter,token),self._emulator_running)

    def emulator_settings_restore_preview(self,adapter):
        from .emulator_settings import restore_plan
        value=restore_plan(self.home,self.base,adapter)
        return {**value,'preview_token':self._emulator_settings_token(value) if value['allowed'] else ''}

    def emulator_settings_restore(self,adapter,token):
        from .emulator_settings import restore
        return restore(self.home,self.base,adapter,self._emulator_settings_take(adapter,token),self._emulator_running)

    def game_emulators(self,rom_id):
        return game_emulator_options(self.db,rom_id,self.home)

    def game_emulator_choose(self,rom_id,adapter=''):
        # test console 30/11/2026: with EmuDeck's Eden (no ROMDeck-pinned AppImage), choosing « eden » for a game failed with
        # « L'AppImage Eden installée ne correspond pas au manifeste ROMDeck ». ROMDeck's runtime is prepared only when
        # ROMDeck's own pinned file is there; otherwise the detected emulator is used as it is.
        pinned=(self.home/'Applications'/PORTABLE_APPS[adapter]['filename']) if adapter in PORTABLE_APPS else None
        # 01/12/2026 (test machine, openMSX and DOSBox Staging): an AppDir that already carries ROMDeck's marker is ready, whatever
        # version it holds (an automatic update, or a « latest » emulator without a pinned digest): nothing is prepared again.
        from .emulator_install import romdeck_appdir_sha
        ready=(adapter in PORTABLE_APPS and PORTABLE_APPS[adapter].get('flatpak_alternative')
               and romdeck_appdir_sha(self.home/'Applications'/PORTABLE_APPS[adapter]['appdir'],PORTABLE_APPS[adapter]['frontend']))
        eden_runtime=(prepare_portable_runtime(self.home,adapter)
                      if not ready and pinned is not None and pinned.is_file() and not pinned.is_symlink() else {})
        switch_assets=prepare_eden_switch_assets(self.home) if adapter in ('eden','lichii') else {}
        chosen=_switch_with_restore(self,rom_id,lambda:choose_game_emulator(self.db,rom_id,adapter,self.home))
        return {**chosen,'edenRuntime':eden_runtime,'switchAssets':switch_assets}

    def game_retroarch_core_choose(self,rom_id,core_id):
        return _switch_with_restore(self,rom_id,lambda:choose_game_retroarch_core(self.db,rom_id,core_id,self.home))

    def _switch_with_restore(self,rom_id,choose): return _switch_with_restore(self,rom_id,choose)

    def _restore_own_controller_profile(self,rom_id):
        """Restore (or let go, when the emulator already dropped its values) this game's ROMDeck controller profile."""
        from .controllers import DRIFT_RESET,_active,_release_reset,status as controller_status
        row=_active(self.db,str(rom_id))
        if not row: return {'ok':True,'restored':False}
        if controller_status(self.db,str(rom_id)).get('driftKind')==DRIFT_RESET:
            _release_reset(self.db,str(rom_id),row);return {'ok':True,'restored':False,'released':True}
        result=rollback_controllers(self.db,str(rom_id),self.base)
        if not result.get('ok'):
            raise RuntimeError('Le fichier de manettes de l’émulateur a été modifié hors de ROMDeck : « Garder mes réglages manettes » '
                               'sur la fiche le laisse tel quel, puis réessayez')
        return result

    def emulator_install_preview(self,system,adapter=''):
        plan=emulator_install_plan(system,self.home,adapter)
        public={key:value for key,value in plan.items() if not key.startswith('_')}
        if not plan.get('allowed'):
            public['preview_token']=''
            return public
        token=uuid.uuid4().hex
        now=time.time()
        with self._emulator_preview_lock:
            self._emulator_previews={key:value for key,value in self._emulator_previews.items()
                                     if value['expires_at']>now}
            self._emulator_previews[token]={'expires_at':now+600,'system':system,
                                            'adapter':adapter,'plan':plan}
        public['preview_token']=token
        return public

    def emulator_install(self,system,preview_token):
        if not isinstance(preview_token,str) or len(preview_token)!=32:
            raise ValueError("Confirmation d'installation d'émulateur invalide")
        with self._emulator_preview_lock:
            preview=self._emulator_previews.pop(preview_token,None)
        if not preview or preview['expires_at']<time.time() or preview['system']!=system:
            raise ValueError("L'aperçu d'installation d'émulateur a expiré")
        plan=preview['plan']
        current=emulator_install_plan(system,self.home,preview.get('adapter',''))
        if (not current.get('allowed') or current.get('adapter')!=plan.get('adapter')
                or current.get('app_id')!=plan.get('app_id')):
            raise ValueError("L'état des émulateurs a changé ; préparez une nouvelle installation")
        def pipeline(cancel,progress):
            return self._emulator_install_steps(system,plan,cancel,progress)
        request={'version':1,'system':system}
        return {'job_id':self.jobs.submit('emulator-install',pipeline,request)}

    def _emulator_install_steps(self,system,plan,cancel,progress):
        """Install a confirmed emulator plan, then set its launch profile (shared by the console page and « Tout
        préparer »)."""
        result=install_emulator(plan,self.home,cancel,progress)
        invalidate_installed_emulators()
        if plan.get('adapter')=='retroarch':
            progress(100,'complete',100,'RetroArch installé ; choisir un core vérifié sur la fiche du jeu')
            return {**result,'profile':{'status':'needs_core_selection','system':system,
                                        'adapter':'retroarch'}}
        progress(96,'emulator-configure',95,'Configuration du profil de lancement ROMDeck')
        if plan.get('adapter')=='pcsx2':
            # First settings for a PCSX2 never set up (controllers.ensure_pcsx2_settings): no wizard, ROMDeck's BIOS.
            from .controllers import ensure_pcsx2_settings
            ensure_pcsx2_settings(self.home,['net.pcsx2.PCSX2'] if plan.get('backend')=='flatpak' else [],
                                  self.settings.data.get('bios_roots') or [])
        profile=auto_configure(self.db,system,self.home)
        if profile.get('status') not in ('configured','already_configured'):
            raise RuntimeError(profile.get('reason') or "Profil d'émulateur non configuré")
        return {**result,'profile':profile}

    def emulator_update_preview(self,system):
        plan=emulator_update_plan(system,self.home,emulator_choice(self.db,system));public={k:v for k,v in plan.items() if not k.startswith('_')}
        if not plan.get('allowed'):
            public['preview_token']='';return public
        token=uuid.uuid4().hex;now=time.time()
        with self._emulator_preview_lock:
            self._emulator_previews={k:v for k,v in self._emulator_previews.items() if v['expires_at']>now}
            self._emulator_previews[token]={'expires_at':now+600,'system':system,'kind':'update','plan':plan}
        public['preview_token']=token;return public

    def emulator_update(self,system,preview_token):
        if not isinstance(preview_token,str) or len(preview_token)!=32:
            raise ValueError("Confirmation de mise à jour d'émulateur invalide")
        with self._emulator_preview_lock: preview=self._emulator_previews.pop(preview_token,None)
        if (not preview or preview['expires_at']<time.time() or preview['system']!=system
                or preview.get('kind')!='update'):
            raise ValueError("L'aperçu de mise à jour d'émulateur a expiré")
        plan=preview['plan'];current=emulator_update_plan(system,self.home,emulator_choice(self.db,system))
        for key in ('adapter','app_id','installed_commit','latest_commit'):
            if not current.get('allowed') or current.get(key)!=plan.get(key):
                raise ValueError("L'état de l'émulateur ou de Flathub a changé ; revérifiez")
        def pipeline(cancel,progress):
            # Audit F-08: emulators rewrite their folders on update; copy the saves first.
            from .emulator_snapshot import save_folders_for, snapshot
            progress(1,'save-snapshot',0,'Copie des sauvegardes de l’émulateur')
            extra=[]
            try:
                for item in self.save_locations().get('configurable') or []:
                    if item.get('emulator')==plan.get('adapter'): extra+=[item.get('saves') or '',item.get('states') or '']
            except Exception: pass
            saved=snapshot(str(plan.get('adapter') or 'emulator'),
                           save_folders_for(str(plan.get('adapter') or ''),self.home,extra,(str(plan.get('app_id') or ''),)),
                           self.home,self.base,cancel,progress)
            result=update_emulator(plan,self.home,cancel,progress)
            result={**result,'save_snapshot':saved}
            # 25/12/2026: history line, and the replaced Flathub commit kept for « Revenir à la version précédente ».
            try:
                from .emulator_safety import record_update
                record_update(self.base,result,str(result.get('app_id') or result.get('adapter') or ''),False)
            except Exception: pass
            invalidate_installed_emulators()
            progress(97,'emulator-configure',96,'Vérification du profil ROMDeck après mise à jour')
            profile=auto_configure(self.db,system,self.home)
            if profile.get('status') not in ('configured','already_configured'):
                raise RuntimeError(profile.get('reason') or "Profil d'émulateur non configuré")
            return {**result,'profile':profile}
        return {'job_id':self.jobs.submit('emulator-update',pipeline,{'version':1,'system':system})}

    def emulators_update_check(self):
        """Emulators ROMDeck keeps up to date (emulator_updates.py): installed and newest versions, nothing installed."""
        from .emulator_updates import check, public
        from .emulator_safety import confirm_runs
        try: confirm_runs(self.base,self.home)
        except Exception: pass
        rows=check(self.home)
        return {'rows':public(rows),'available':sum(1 for row in rows if row.get('allowed')),'checkedAt':int(time.time())}

    def emulators_automatic(self) -> bool:
        """« Mettre à jour les émulateurs automatiquement » on, and a frequency other than « never »."""
        data=self.settings.data
        return data.get('emulators_auto_update') is not False and data.get('emulators_update_frequency')!='never'

    def emulators_update_all(self,automatic=False):
        """30/11/2026: emulators always up to date. Every emulator with a verified update,
        one after the other, saves copied first; one that fails keeps its previous version and the others go on.

        automatic (the background updater, src/emulatorUpdater.ts; audit): nothing when the setting is off,
        and emulator_safety.automatic_rows leaves an emulator whose last update has not started once yet, a version the
        player rolled back from, and a release without a published digest younger than 48 h (a manual update takes it)."""
        from .emulator_updates import apply, check
        from .emulator_safety import automatic_rows, confirm_runs, record_update
        if automatic and not self.emulators_automatic(): return {'job_id':'','count':0,'disabled':True,'deferred':[]}
        try: confirm_runs(self.base,self.home)
        except Exception: pass
        rows=[row for row in check(self.home) if row.get('allowed')]
        held_back=[]
        if automatic: rows,held_back=automatic_rows(self.base,rows)
        if not rows: return {'job_id':'','count':0,'deferred':held_back}
        labels={str(row['adapter']):str(row.get('label') or row['adapter']) for row in rows}
        def pipeline(cancel,progress):
            from .emulator_snapshot import save_folders_for, snapshot
            done=[];failed=[];deferred=[]
            deadline=time.monotonic()+self.EMULATOR_UPDATE_WAIT_MAX_SECONDS
            for index,row in enumerate(rows):
                def share(percent,stage,stage_percent,detail,index=index):
                    progress((index*100+percent)/len(rows),stage,stage_percent,detail)
                # Audit (07/12/2026): the panel only looks before starting; a game launched during the job
                # (DeckLink, Steam's home) must not see its emulator replaced nor its saves copied while written.
                # Nothing is downloaded, copied or replaced until no game runs; past the bound, the next look retries.
                reason=self._emulator_update_blocker(row)
                while reason and time.monotonic()<deadline:
                    share(0,'waiting',0,f'En attente de la fin de la partie ({reason})')
                    if cancel.wait(self.EMULATOR_UPDATE_POLL_SECONDS): raise InterruptedError('Cancelled')
                    reason=self._emulator_update_blocker(row)
                if reason:
                    deferred.append({'adapter':row['adapter'],'reason':f'Partie en cours ({reason}) : reportée'})
                    continue
                try:
                    folders=save_folders_for(str(row['adapter']),self.home,[],(str(row.get('app_id') or ''),))
                    saved=snapshot(str(row['adapter']),folders,self.home,self.base,cancel,share)
                    applied={**apply(row,self.home,cancel,share),'save_snapshot':saved}
                    applied['label']=labels.get(str(row['adapter']),str(row['adapter']))
                    done.append(applied)
                    # history line, and N-1 kept until this version has started once.
                    try: record_update(self.base,applied,applied['label'],bool(automatic))
                    except Exception: pass
                except InterruptedError:
                    raise
                except Exception as error:
                    failed.append({'adapter':row['adapter'],'error':str(error)[:240]})
            invalidate_installed_emulators()
            # The job's last detail is the history line (« Dolphin 2509 → 2512 »), language-neutral.
            lines=[f"{row['label']} {row.get('previous') or '?'} → {row.get('version') or '?'}" for row in done]
            if lines: progress(100,'complete',100,' · '.join(lines))
            return {'updated':done,'failed':failed,'deferred':deferred+held_back,'automatic':bool(automatic)}
        return {'job_id':self.jobs.submit('emulators-update',pipeline,{'version':1,'automatic':bool(automatic)}),
                'count':len(rows),'deferred':held_back}

    def emulators_update_status(self):
        """Emulators whose update waits for a first successful start (with « Revenir à la version
        précédente »), versions left after a rollback, the last history lines."""
        from .emulator_safety import confirm_runs, status
        try: confirm_runs(self.base,self.home)
        except Exception: pass
        return status(self.base,self.home)

    def emulator_rollback(self,adapter):
        """Puts back the version kept before the last update of a ROMDeck portable emulator. Never during a
        game (same guard as the updates); the saves are copied first, as before an update, and never
        restored over the player's progress."""
        from .emulator_safety import rollback, rollback_check
        adapter=str(adapter or '')
        check=rollback_check(self.base,self.home,adapter)
        if not check['allowed']: raise ValueError(check['reason'])
        # 25/12/2026: a Flathub emulator goes back to the commit its last update replaced (emulator_safety).
        app_id=str(check['entry'].get('app_id') or '') if check.get('kind')=='flatpak' else ''
        row={'adapter':adapter,'kind':'flatpak','app_id':app_id} if app_id else {'adapter':adapter,'kind':'portable'}
        reason=self._emulator_update_blocker(row)
        if reason: raise ValueError(f'Partie en cours ({reason}) : retour arrière impossible maintenant')
        def pipeline(cancel,progress):
            from .emulator_snapshot import save_folders_for, snapshot
            reason=self._emulator_update_blocker(row)
            if reason: raise ValueError(f'Partie en cours ({reason}) : retour arrière impossible maintenant')
            folders=save_folders_for(adapter,self.home,[],(app_id,) if app_id else ())
            saved=snapshot(adapter,folders,self.home,self.base,cancel,progress)
            result=rollback(self.base,self.home,adapter,cancel,progress)
            invalidate_installed_emulators()
            progress(100,'complete',100,f"{result['label']} {result['from'] or '?'} → {result['to'] or '?'}")
            return {**result,'save_snapshot':saved,'title':result['label']}
        return {'job_id':self.jobs.submit('emulator-rollback',pipeline,{'version':1,'adapter':adapter})}

    EMULATOR_UPDATE_POLL_SECONDS = 15
    EMULATOR_UPDATE_WAIT_MAX_SECONDS = 12*3600

    def _emulator_update_blocker(self,row) -> str:
        """Why this emulator must not be updated now ('' when it may): an emulator runs (a game in progress, this one's
        or another's), this row's Flatpak runs, or a ROMDeck shortcut's own emulator runs. One /proc pass."""
        from .emulator_updates import playing_emulator
        try:
            table=process_table()
            playing=playing_emulator(table)
            if playing: return playing
            if row.get('kind')=='flatpak':
                from .runtime_process import flatpak_app_running
                if flatpak_app_running(str(row.get('app_id') or '')): return str(row.get('adapter') or 'flatpak')
            recent=self.db.query('''SELECT s.app_id FROM steam_shortcuts s JOIN roms r ON r.id=s.rom_id
              WHERE r.present=1 ORDER BY r.last_launched_at DESC,s.updated_at DESC LIMIT 12''')
            for shortcut in recent:
                if shortcut_running(self.db,shortcut['app_id'],table): return 'ROMDeck'
        except Exception:
            # An unreadable /proc or database proves nothing: wait rather than replace a running emulator.
            return 'état illisible'
        return ''

    def _staging(self) -> Path:
        """Root of temporary downloads: the configured folder, else ROMDeck's data folder."""
        value=self.settings.data.get('download_root') or ''
        return Path(value) if value else self.base

    def _staging_bases(self) -> list[Path]:
        bases=[self.base]
        if self._staging().resolve()!=self.base.resolve(): bases.append(self._staging())
        return bases

    def _discard_staging(self, folder) -> bool:
        """After a successful install, drop that job's own staging folder (archive,
        extraction, lock) unless the player keeps downloads. Failed or cancelled jobs
        never get here, so their resumable files stay."""
        if self.settings.data.get('keep_downloads_after_install'): return False
        try:
            folder=Path(folder)
            if folder.is_symlink() or not folder.is_dir(): return False
            parents={(base/relative).resolve() for base in self._staging_bases()
                     # 03/12/2026 (test machine, 5.1 GB left since 23/11): an update or DLC's download was never removed
                     # after Eden installed it, its folder was missing here.
                     for relative in ('downloads/gamesourcehub-acquisition','downloads/gamesourcehub','system-downloads',
                                      'downloads/gamesourcehub-supplement')}
            if folder.parent.resolve() not in parents: return False
            shutil.rmtree(folder)
            return True
        except OSError:
            return False

    def _discard_system_staging(self, requirement_id) -> bool:
        return self._discard_staging(self._staging()/'system-downloads'/
                                     hashlib.sha256(str(requirement_id).encode()).hexdigest()[:24])

    def picked_path_kind(self,path) -> dict:
        """What the file picker returned: Decky's picker lists a symbolic link to a folder as a file
        (test console, 22/11/2026: `~/Applications` shown as a 354-byte file, A chose it as the emulator).
        Read-only; a folder comes back resolved so the picker can be reopened inside it."""
        value=Path(str(path or '')).expanduser()
        if not value.is_absolute(): return {'kind':'missing','path':''}
        try: resolved=value.resolve(strict=True)
        except (OSError,RuntimeError): return {'kind':'missing','path':''}
        if resolved.is_dir(): return {'kind':'dir','path':str(resolved)}
        return {'kind':'file' if resolved.is_file() else 'missing','path':str(value) if resolved.is_file() else ''}

    def default_locations(self) -> dict:
        """EmuDeck's folders when it is installed, else ~/Emulation/{roms,bios,saves}."""
        layout=next((item for item in emudeck_status(self.home) if item.get('exists')),None)
        base=Path(layout['base']) if layout else self.home/'Emulation'
        roms=Path(layout['roms']) if layout else base/'roms'
        bios=Path(layout['bios']) if layout else base/'bios'
        return {'source':'emudeck' if layout else 'romdeck','base':str(base),
                'install_root':str(roms),'rom_roots':[str(roms)],'bios_roots':[str(bios)],
                'save_roots':[str(base/'saves')],'download_root':str(self.base)}

    def use_default_locations(self, only_empty=False):
        defaults=self.default_locations();values={}
        for key in ('install_root','rom_roots','bios_roots','save_roots'):
            current=self.settings.data.get(key)
            if only_empty and current: continue
            if isinstance(defaults[key],list):
                # Default folders first; folders already configured stay listed after them, so
                # their games, BIOS files and saves are still scanned and found.
                merged=list(defaults[key])
                for path in current or []:
                    if path not in merged: merged.append(path)
                values[key]=merged[:32]
            else:
                values[key]=defaults[key]
        if not only_empty: values['download_root']=''
        # Validate before creating anything: EmuDeck's settings file is the player's to edit.
        for key,value in values.items():
            self.settings._validate(key,value)
        for key,value in values.items():
            if key=='download_root': continue
            for path in ([value] if isinstance(value,str) else value):
                if path: Path(path).mkdir(parents=True,exist_ok=True)
        applied=self.settings.update(values) if values else {}
        if any(key=='bios_roots' for key in values): self._refresh_launch_layers()
        return {'ok':True,'applied':applied,'defaults':defaults}

    def save_locations(self) -> dict:
        """Where RetroArch saves now, and what ROMDeck would use (shown in Paramètres)."""
        chosen=self.settings.data.get('retroarch_save_root') or ''
        dirs=retroarch_save_dirs(chosen) if chosen else None
        own=retroarch_user_save_dirs(self.home)
        suggested=(self.settings.data.get('save_roots') or [''])[0] or self.default_locations()['save_roots'][0]
        return {'retroarch_save_root':chosen,
                'retroarch_saves':str(dirs[0]) if dirs else (str(own[0]) if own else ''),
                'retroarch_states':str(dirs[1]) if dirs else (str(own[1]) if len(own)>1 else ''),
                'retroarch_own':[str(path) for path in own[:4]],'suggested_root':suggested,
                'ludusavi':{key:value for key,value in dict(getattr(self,'_ludusavi_report',{}) or {}).items()
                            if key in ('ok','state','config','games','over','waiting')},
                **self._emulator_save_report(suggested)}

    def _emulator_save_report(self, suggested) -> dict:
        configurable=emulator_save_status(self.home,suggested)
        handled={item['emulator'] for item in configurable}
        others=[{**item,'reason':EMULATOR_SAVE_NOT_CONFIGURABLE.get(item['emulator'],'')}
                for item in emulator_save_folders(self.home) if item['emulator'] not in handled]
        return {'emulators':others,'configurable':configurable}

    def set_emulator_save_folder(self, emulator, folder):
        if not isinstance(emulator,str) or not isinstance(folder,str) or len(folder)>4096:
            raise ValueError('Réglage de sauvegarde invalide')
        result=set_emulator_save_folder(self.home,emulator,folder,self.base)
        try: self._save_watch()
        except Exception: pass
        return {**result,**self.save_locations()}

    def set_retroarch_save_root(self, path):
        """Choose (or clear) where RetroArch saves for ROMDeck launches. Existing saves and
        states are copied into the new folders when absent there; nothing is overwritten
        or deleted, so the previous location keeps its files."""
        if not isinstance(path,str) or len(path)>4096: raise ValueError('Dossier de sauvegarde invalide')
        path=path.strip()
        previous=self.settings.data.get('retroarch_save_root') or ''
        sources=([*retroarch_save_dirs(previous)] if previous and retroarch_save_dirs(previous)
                 else retroarch_user_save_dirs(self.home))
        copied=0;kept=0
        if path:
            self.settings._validate('retroarch_save_root',path)
            targets=retroarch_save_dirs(path)
            if targets is None: raise ValueError('Dossier de sauvegarde invalide')
            for target in targets: target.mkdir(parents=True,exist_ok=True)
            for source,target in zip(sources[:2],targets):
                if not source.is_dir() or source.is_symlink() or source.resolve()==target.resolve(): continue
                if target.resolve().is_relative_to(source.resolve()):
                    raise ValueError('Le nouveau dossier est à l’intérieur de l’ancien dossier de sauvegardes')
                for current,directories,names in os.walk(source,followlinks=False):
                    relative=Path(current).relative_to(source)
                    for name in names[:10000]:
                        origin=Path(current)/name;destination=target/relative/name
                        if origin.is_symlink() or not origin.is_file(): continue
                        if destination.exists() or destination.is_symlink(): kept+=1;continue
                        destination.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copy2(origin,destination);copied+=1
            self.settings.set('retroarch_save_root',path)
        else:
            self.settings.set('retroarch_save_root','')
        self._refresh_launch_layers()
        return {'ok':True,'copied':copied,'already_present':kept,**self.save_locations()}

    def download_cleanup_preview(self,include_unfinished=False):
        return download_cleanup_preview(self.db,self._staging_bases(),include_unfinished is True)

    def download_cleanup(self,preview_token,include_unfinished=False):
        with self._job_retry_lock:   # no job may be retried into a folder being removed
            return download_cleanup(self.db,self._staging_bases(),preview_token,include_unfinished is True)

    def launch_notice(self):
        """Last notice the Steam launcher left (audit R-05): Gamescope shows no notify-send."""
        folder=self.base/'launch-notices';empty={'active':False}
        def read(name):
            path=folder/name
            try:
                if path.is_symlink() or not path.is_file() or path.stat().st_size>8192: return {}
                value=json.loads(path.read_text(encoding='utf-8'))
                return value if isinstance(value,dict) else {}
            except (OSError,ValueError): return {}
        notice=read('last.json')
        try: at=float(notice.get('at') or 0)
        except (TypeError,ValueError): return empty
        if not at or time.time()-at>LAUNCH_NOTICE_SECONDS: return empty
        try: dismissed=float(read('dismissed.json').get('at') or 0)
        except (TypeError,ValueError): dismissed=0
        if dismissed>=at: return empty
        rom_id=str(notice.get('romId') or '')
        rows=self.db.query('''SELECT COALESCE(NULLIF(c.title,''),r.title) AS title FROM roms r
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id WHERE r.id=?''',(rom_id,)) if re.fullmatch(r'[a-f0-9]{32}',rom_id) else []
        message=str(notice.get('message') or '')[:400]
        kind=str(notice.get('kind') or '')[:16]
        if kind=='failed': message=LAUNCH_FAILURES.get(message,message)
        if kind=='closed':
            # 19/12/2026: the game closed right after its launch: the known cause from its last output lines.
            from .launch_diagnosis import closed_message
            try: seconds=float(message or 0)
            except (TypeError,ValueError): seconds=0.0
            lines=(self.game_launch_output(rom_id).get('lines') or []) if rows else []
            from .launch_exits import last_exit
            record=last_exit(self.base,rom_id) if rows else None
            # The record must be this launch's (written when the emulator ended, a moment after the notice at most).
            if record and abs(float(record.get('at') or 0)-at)>120: record=None
            message=closed_message([line for line in lines if line!=self.NETPLAY_LOG_HEADER and not line.startswith('[ROMDeck] ')],
                                   seconds,record)
            if not message: return empty
        result={'active':True,'romId':rom_id if rows else '','title':str(rows[0]['title'])[:120] if rows else '',
                'kind':kind,'message':message,'at':at}
        # Console review, 12/12/2026, point 9: the emulator left open, for « Fermer … et lancer » (while it still runs).
        app_id=str(notice.get('appId') or '')
        if kind=='emulator-open' and rows and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+){2,}',app_id):
            from .runtime_process import flatpak_app_running
            from .emulators import _adapter_id
            if flatpak_app_running(app_id):
                result['openEmulator']={'appId':app_id,'adapter':_adapter_id('flatpak',['run',app_id])}
        return result

    def close_open_emulator(self,rom_id):
        """Close the emulator named by the last launch notice of this game (SIGTERM, bounded wait, then SIGKILL), forget the
        notice, and give the game's Steam shortcut so the page launches it again. Only that notice's emulator is closed."""
        from .runtime_process import close_flatpak_app
        notice=self.launch_notice()
        target=notice.get('openEmulator') if notice.get('active') else None
        if not target or notice.get('romId')!=str(rom_id or ''):
            raise ValueError('Aucun émulateur ouvert à fermer pour ce jeu')
        closed=close_flatpak_app(target['appId'])
        if not closed.get('ok'):
            raise RuntimeError('L’émulateur ne s’est pas fermé ; réessayer dans un instant')
        self.launch_notice_dismiss(notice.get('at') or time.time())
        rows=self.db.query('SELECT app_id FROM steam_shortcuts WHERE rom_id=?',(str(rom_id),))
        return {'ok':True,'forced':bool(closed.get('forced')),'appId':int(rows[0]['app_id'])&0xffffffff if rows else 0}

    # 19/12/2026: « Configurer maintenant / Pas maintenant » after a scan that found games of a console without an
    # emulator. Asked once per console and scan; « Pas maintenant » is kept for good (setup-declined.json); B (cancel)
    # ends the questions until the next scan. The page never asks while a game runs (Steam's running app).
    _setup_pending=False
    _setup_round: set = set()

    def _setup_declined(self) -> set:
        try: values=json.loads((self.base/'setup-declined.json').read_text(encoding='utf-8'))
        except (OSError,ValueError): return set()
        return {value for value in values if isinstance(value,str)} if isinstance(values,list) else set()

    _setup_arrivals: list = []

    def _configure_arrivals(self,since):
        """Field report of 30/12/2026, 14:25 (test console, Game Boy never configured, RetroArch installed): four presses
        before playing a game just copied (« Ouvrir les réglages… », « Détecter et configurer automatiquement », then
        « Jouer », « Enregistrer puis lancer »). The consoles that got new games since ``since`` (rows the scan added) and
        have no emulator choice yet, while an installed emulator covers them, are configured now by the same
        auto-configuration (``auto_configure``); a console the player already set is never touched. Returns every console
        that got new games, with what was done, for the « Nouveaux jeux trouvés » notice."""
        rows=self.db.query("""SELECT system,COUNT(*) AS games FROM roms WHERE present=1 AND COALESCE(imported_at,0)>=?
          GROUP BY system ORDER BY games DESC, system""",(float(since),))
        if not rows: return []
        chosen={row['system'] for row in self.db.query('SELECT system FROM emulator_choices')}
        covered=set()
        for item in installed_emulators(self.home): covered.update(item.get('systems') or [])
        log=logging.getLogger('romdeck')
        arrivals=[]
        for row in rows[:32]:
            system=row['system']
            if system not in SYSTEMS: continue
            entry={'system':system,'label':SYSTEMS[system].label,'games':int(row['games'] or 0)}
            if system in chosen: entry['status']='ready'
            elif system not in covered: entry['status']='no_emulator'
            else:
                try: profile=auto_configure(self.db,system,self.home)
                except Exception as exc: profile={'status':'error','reason':f'{exc}'[:200]}
                status=profile.get('status')
                if status in ('configured','already_configured'):
                    entry.update(status='configured',adapter=str(profile.get('adapter') or '')[:64],
                                 core=str(profile.get('core') or '')[:64])
                    log.info('new games for %s: emulator configured automatically (%s%s)',system,entry['adapter'],
                             f", core {entry['core']}" if entry['core'] else '')
                else:
                    entry['status']='to_configure'
                    log.info('new games for %s: automatic configuration not possible (%s)',system,
                             profile.get('reason') or status)
            arrivals.append(entry)
        return arrivals

    def setup_suggestion(self):
        if not self._setup_pending: return {}
        skip=self._setup_declined()|set(self._setup_round)
        rows=self.db.query("SELECT system,COUNT(*) AS games FROM roms WHERE present=1 GROUP BY system ORDER BY games DESC, system")
        candidates=[row for row in rows if row['system'] in SYSTEMS and row['system'] not in skip]
        if not candidates:
            self._setup_pending=False;return {}
        covered={row['system'] for row in self.db.query('SELECT system FROM emulator_choices')}
        for item in installed_emulators(self.home): covered.update(item.get('systems') or [])
        for row in candidates:
            if row['system'] in covered: continue
            try: allowed=emulator_install_plan(row['system'],self.home).get('allowed')
            except (OSError,ValueError): allowed=False
            if not allowed: continue
            # 30/12/2026: the notice lists every console that got new games in the last scan, not only the one asked.
            return {'system':row['system'],'label':SYSTEMS[row['system']].label,'games':int(row['games']),
                    'arrivals':[dict(item) for item in (self._setup_arrivals or [])][:32]}
        self._setup_pending=False
        return {}

    def setup_answer(self,system,answer):
        if answer not in ('configure','later','cancel'): raise ValueError('Réponse inconnue')
        if not isinstance(system,str) or system not in SYSTEMS: raise ValueError('Console inconnue')
        if answer=='cancel':
            self._setup_pending=False;return {'ok':True}
        self._setup_round=set(self._setup_round)|{system}
        if answer=='later':
            declined=sorted(self._setup_declined()|{system})
            target=self.base/'setup-declined.json';temporary=target.with_name('.setup-declined.tmp')
            temporary.write_text(json.dumps(declined),encoding='utf-8');os.replace(temporary,target)
        return {'ok':True}

    # 25/12/2026, « Tout préparer »: one status per console with games and one action that prepares them all (autopilot.py).
    AUTOPILOT_PREVIEW_SECONDS = 600

    def _system_status(self,system,games,installed,by_system,jobs_rows):
        from . import autopilot
        sample=self.db.search('',system,1,0,'present')
        state=None
        if sample:
            try: state=readiness(self.db,system,Path(sample[0]['path']),self.settings.data['bios_roots'],self.home)
            except Exception: state=None
        checks=[check for check in ((state or {}).get('checks') or []) if isinstance(check,dict) and check.get('blocking')]
        install=None
        if any(check.get('id')=='emulator' for check in checks) and not installed.get(system):
            try: install=emulator_install_plan(system,self.home)
            except Exception: install=None
        bios_rows=[]
        if any(check.get('id')=='bios' for check in checks):
            try: bios_rows=bios_check(self.settings.data['bios_roots'],system)
            except OSError: bios_rows=[]
        job=by_system.get(system)
        recoverable=False
        if job and job.get('kind')=='error' and job.get('job_id'):
            source=next((row for row in jobs_rows if row.get('id')==job['job_id']),None)
            recoverable=bool(source) and self._job_recovery(source) is not None
        item=autopilot.classify(system,SYSTEMS[system].label,games,state,emulator_installed=bool(installed.get(system)),
                                install=install,bios_rows=bios_rows,job=job,recoverable=recoverable)
        if install and install.get('allowed'): item['emulator']=str(install.get('adapter') or '')[:64]
        return item

    def systems_status(self):
        """Every console with games: ready, emulator to install or configure, BIOS missing (which), being prepared, or
        failed, with the action that fixes it. Read only."""
        from . import autopilot
        counts=self.db.system_counts()
        installed={}
        for item in installed_emulators(self.home):
            for system in item.get('systems') or []: installed[system]=True
        jobs_rows=self.db.jobs()
        by_system=autopilot.jobs_by_system(jobs_rows)
        items=[self._system_status(system,games,installed,by_system,jobs_rows)
               for system,games in counts.items() if system in SYSTEMS and games]
        items=autopilot.sort_statuses(items)
        return {'systems':items,'summary':autopilot.summary(items)}

    def autopilot_preview(self,system=''):
        """What « Tout préparer » (or « Préparer » on one console) will do, before anything is done: the emulators it
        installs, the profiles it sets, the BIOS it places, and what is left to the player."""
        from . import autopilot
        if system and (not isinstance(system,str) or system not in SYSTEMS): raise ValueError('Console inconnue')
        status=self.systems_status()
        plans={};steps=[]
        for step in autopilot.plan_steps(status['systems'],system):
            if step['action']=='install':
                try: plan=emulator_install_plan(step['system'],self.home)
                except Exception: continue
                if not plan.get('allowed'): continue
                plans[step['system']]=plan
                step={**step,'emulator':str(plan.get('adapter') or '')[:64],
                      'source':str(plan.get('source') or plan.get('backend') or '')[:80],
                      'version':str(plan.get('version') or '')[:40],'size':max(0,int(plan.get('size') or 0))}
            steps.append(step)
        manual=autopilot.manual_steps(status['systems'],system)
        place_bios=any(item['status']=='bios_missing' for item in manual)
        token=''
        if steps or place_bios:
            token=uuid.uuid4().hex;now=time.time()
            with self._emulator_preview_lock:
                previews={key:value for key,value in getattr(self,'_autopilot_previews',{}).items() if value['expires_at']>now}
                previews[token]={'expires_at':now+self.AUTOPILOT_PREVIEW_SECONDS,'steps':steps,'plans':plans,
                                 'place_bios':place_bios}
                self._autopilot_previews=previews
        return {'steps':steps,'manual':manual,'place_bios':place_bios,'preview_token':token,'summary':status['summary']}

    def autopilot_start(self,preview_token):
        """Run a confirmed « Tout préparer »: BIOS recognised by their bytes put under their expected names, the
        emulators shown installed, the profiles set. A console that fails does not stop the others."""
        if not isinstance(preview_token,str) or len(preview_token)!=32:
            raise ValueError('Confirmation de préparation invalide')
        with self._emulator_preview_lock:
            preview=getattr(self,'_autopilot_previews',{}).pop(preview_token,None)
        if not preview or preview['expires_at']<time.time():
            raise ValueError('L’aperçu de préparation a expiré ; relancez « Tout préparer »')
        steps=list(preview['steps']);plans=dict(preview['plans']);place_bios=bool(preview.get('place_bios'))
        request={'version':1,'systems':[step['system'] for step in steps][:24]}
        def pipeline(cancel,progress):
            from .bios import link_recognised
            total=max(1,len(steps)+(1 if place_bios else 0));results=[];placed=[]
            if place_bios:
                progress(0,'autopilot-bios',0,'Recherche des BIOS déjà présents, reconnus par leur contenu')
                try: placed=link_recognised(self.settings.data['bios_roots'])
                except OSError: placed=[]
                if placed: self._refresh_launch_layers()
            done=1 if place_bios else 0
            for index,step in enumerate(steps):
                if cancel.is_set(): raise InterruptedError('Préparation annulée')
                system=step['system'];start=100*(done+index)/total;span=100/total
                def share(percent,stage,stage_percent,detail,start=start,span=span,label=step['label']):
                    progress(min(99,start+span*float(percent)/100),stage,stage_percent,f'{label} · {detail}'[:500])
                share(0,'autopilot-'+step['action'],0,'Préparation de la console')
                try:
                    if step['action']=='install':
                        plan=plans.get(system) or {}
                        current=emulator_install_plan(system,self.home)
                        if (not current.get('allowed') or current.get('adapter')!=plan.get('adapter')
                                or current.get('app_id')!=plan.get('app_id')):
                            raise ValueError("L'état des émulateurs a changé ; préparez une nouvelle installation")
                        self._emulator_install_steps(system,plan,cancel,share)
                    else:
                        profile=auto_configure(self.db,system,self.home)
                        if profile.get('status') not in ('configured','already_configured'):
                            raise RuntimeError(profile.get('reason') or "Profil d'émulateur non configuré")
                    results.append({'system':system,'action':step['action'],'ok':True})
                except InterruptedError:
                    raise
                except Exception as exc:
                    results.append({'system':system,'action':step['action'],'ok':False,'error':f'{exc}'[:300]})
            failed=[item for item in results if not item['ok']]
            if results and len(failed)==len(results):
                raise RuntimeError(' ; '.join(item['error'] for item in failed)[:400])
            progress(100,'complete',100,'Préparation terminée')
            return {'steps':results,'prepared':len(results)-len(failed),'failed':len(failed),'bios_placed':len(placed)}
        return {'job_id':self.jobs.submit('autopilot',pipeline,request)}

    def game_autofix(self,rom_id):
        """« Réparer » a game that does not start: the safe repairs only, then what is left, each with where to fix it.

        Safe repairs: the file found again when exactly one identical copy (full SHA-256) is in the allowed folders
        (nothing moved or deleted); a launch profile set from an emulator already installed when the console has none
        or its program is gone (auto_configure never replaces a working choice). Nothing is downloaded here."""
        from . import autopilot
        if not isinstance(rom_id,str) or not re.fullmatch(r'[a-f0-9]{32}',rom_id): raise ValueError('ROM inconnue')
        rows=self.db.query('SELECT id,system,path FROM roms WHERE id=?',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        system=rows[0]['system'];repaired=[]
        def blocking(state,check_id):
            return any(isinstance(check,dict) and check.get('blocking') and check.get('id')==check_id
                       for check in state.get('checks') or [])
        state=readiness(self.db,system,Path(rows[0]['path']),self.settings.data['bios_roots'],self.home)
        if blocking(state,'rom'):
            found=self.locate_missing_rom(rom_id)
            candidates=found.get('candidates') or []
            if (len(candidates)==1 and candidates[0].get('identity')=='full' and not found.get('truncated')):
                self.relink_missing_rom(rom_id,candidates[0]['token'])
                repaired.append('rom_relinked')
                rows=self.db.query('SELECT id,system,path FROM roms WHERE id=?',(rom_id,))
                state=readiness(self.db,system,Path(rows[0]['path']),self.settings.data['bios_roots'],self.home)
        emulator=next((check for check in state.get('checks') or [] if isinstance(check,dict)
                       and check.get('blocking') and check.get('id')=='emulator'),None)
        if emulator is not None and emulator.get('code')!='platform_without_emulator' and system in SYSTEMS:
            profile=auto_configure(self.db,system,self.home)
            if profile.get('status')=='configured': repaired.append('emulator_configured')
        after=self.game_readiness(rom_id)
        return {'repaired':repaired,'state':str(after.get('state') or ''),'launchable':bool(after.get('launchable')),
                'remaining':autopilot.remaining(after)}

    def launch_notice_dismiss(self,at):
        try: value=float(at)
        except (TypeError,ValueError): raise ValueError('Avis inconnu')
        folder=self.base/'launch-notices';folder.mkdir(parents=True,exist_ok=True)
        temporary=folder/'.dismissed.tmp'
        temporary.write_text(json.dumps({'at':value}),encoding='utf-8');os.replace(temporary,folder/'dismissed.json')
        return {'ok':True}

    def backup_cleanup_preview(self,include_games=False):
        return backup_cleanup_preview(self.base,self.settings.data['install_root'],include_games is True)

    def backup_cleanup(self,preview_token,include_games=False):
        return backup_cleanup_clean(self.base,self.settings.data['install_root'],preview_token,include_games is True)

    def game_readiness(self,rom_id):
        result=self.db.query('SELECT * FROM roms WHERE id=?',(rom_id,))
        if not result:
            check={'id':'rom','code':'rom_unknown','owner':'user','label':'Fichier ROM',
                   'status':'missing','verified':False,'blocking':True,'detail':'ROM inconnue',
                   'action':'Réinstaller ou rescanner la bibliothèque'}
            return {'ready':False,'launchable':False,'verified':False,'state':'blocked',
                    'reason':'ROM inconnue','checks':[check],
                    'feedback':[{'code':check['code'],'owner':check['owner'],'detail':check['detail'],'action':check['action']}]}
        state=readiness(self.db,result[0]['system'],Path(result[0]['path']),
                        self.settings.data['bios_roots'],self.home)
        self._publish_launch_blocker(rom_id,result[0]['system'],state)
        try: self._crash_offer(rom_id,result[0]['system'],state)
        except (OSError,ValueError,TypeError,KeyError): pass
        state['controlsHelp']=controls_help(str(state.get('adapter') or ''),self._prepared_version(rom_id))
        return state

    def _prepared_version(self,rom_id):
        rows=self.db.query('SELECT adapter_version FROM controller_profiles WHERE rom_id=?',(str(rom_id),))
        return str(rows[0]['adapter_version'] or '') if rows else ''

    def _crash_offer(self,rom_id,system,state):
        """30/12/2026 (field report, N64 under RetroArch, SIGSEGV twice): the page kept « Prêt à jouer » and nothing offered
        another emulator. When the last launch of this game with its current emulator crashed, the page says so and names
        the next emulator to try: one already installed first (in the console's install order, N64: Gopher64 first),
        else one ROMDeck can install. Emulators that already crashed on this game are not proposed again."""
        from .emulators import _adapter_id,emulator_choice,game_emulator_options
        from .emulator_install import _install_order
        from .launch_exits import crash_for,crash_summary,read_exits,crashed,profile_key
        choice=emulator_choice(self.db,system,rom_id)
        if not choice: return
        record=crash_for(self.base,rom_id,choice['executable'],choice['args_json'])
        if not record: return
        try: args=json.loads(choice['args_json'] or '[]')
        except (TypeError,ValueError): args=[]
        current=_adapter_id(choice['executable'],args)
        runs=(read_exits(self.base,rom_id) or {}).get('runs') or {}
        failed={str(item.get('executable') or '') for item in runs.values() if crashed(item)}
        order=_install_order(system)
        rank=lambda adapter:order.index(adapter) if adapter in order else len(order)
        installed=sorted((option for option in game_emulator_options(self.db,rom_id,self.home)['options']
                          if option['adapter']!=current),key=lambda option:rank(option['adapter']))
        alternative=None
        for option in installed:
            # The executable of this option is the one the choice would take: skip it when it crashed already.
            from .emulators import installed_emulators,_emulator_copies,profile_arguments,_split_choice
            adapter,backend=_split_choice(option['choice'])
            first=next((item for item in installed_emulators(self.home) if item['id']==adapter),None)
            copy=next((item for item in (_emulator_copies(first) if first else []) if not backend or item.get('backend')==backend),None)
            if copy is None: continue
            arguments=profile_arguments(adapter,system,copy,self.home)
            if crashed(runs.get(profile_key(copy['path'],json.dumps(arguments)))): continue
            alternative={'adapter':adapter,'choice':option['choice'],'installed':True};break
        if alternative is None:
            from .emulators import AUTO_ARGS,FLATPAK_APPS,adapter_reads
            from .emulator_install import PORTABLE_APPS as INSTALLABLE
            present={option['adapter'] for option in installed}|{current}
            for adapter in order:
                if adapter in present or adapter not in AUTO_ARGS: continue
                if adapter not in INSTALLABLE and adapter not in FLATPAK_APPS: continue
                rows=self.db.query('SELECT path FROM roms WHERE id=?',(str(rom_id),))
                if rows and not adapter_reads(adapter,rows[0]['path']): continue
                alternative={'adapter':adapter,'choice':adapter,'installed':False};break
        state['lastCrash']={**crash_summary(record),'adapter':current,'alternative':alternative}
        state['checks']=[*(state.get('checks') or []),{
            'id':'last_launch','code':'emulator_crashed','owner':'emulator','label':'Dernier lancement',
            'status':'unverified','verified':False,'blocking':False,
            'detail':'L’émulateur s’est arrêté brutalement au dernier lancement',
            'action':'« Essayer avec » sur la fiche du jeu change d’émulateur pour ce jeu'}]
        state['ready']=False;state['verified']=False
        if state.get('launchable'):
            state['state']='unverified'
            state['reason']='Le dernier lancement s’est arrêté brutalement : essayez un autre émulateur'

    def _publish_launch_blocker(self,rom_id,system,state):
        """Leave the Steam launcher a note when ROMDeck knows the game will not reach play.

        test machine, 17/11/2026: a Saturn game started from Steam without sega_101.bin (RetroArch
        quit at once) and a PS1 game opened DuckStation's first-run wizard; the player saw
        no reason. The launcher shows the note unless what it names has been fixed since;
        it never blocks the launch itself."""
        folder=self.base/'launch-blockers'
        target=folder/(str(rom_id)+'.json')
        checks=[check for check in (state.get('checks') or []) if isinstance(check,dict)]
        notes=[]
        bios=next((check for check in checks if check.get('id')=='bios' and check.get('blocking')),None)
        if bios is not None:
            from .bios import KNOWN
            notes.append({'kind':'bios','title':'ROMDeck · BIOS manquant',
                          'message':str(bios.get('detail') or '')[:300]+'. Ouvrir la fiche du jeu dans ROMDeck pour l’installer.',
                          'files':[name for name,_ in KNOWN.get(system,[])][:8],
                          'roots':[str(Path(value).expanduser()) for value in self.settings.data['bios_roots'][:16]
                                   if isinstance(value,str) and value]})
        unbound=next((check for check in checks if check.get('code')=='controller_unbound'),None)
        if unbound is not None:
            from .emulators import CONTROLLER_BINDINGS
            entry=next((value for (adapter,key),value in CONTROLLER_BINDINGS.items() if key==system and value[2] in str(unbound.get('detail') or '')),None)
            if entry is not None:
                notes.append({'kind':'setup','title':'ROMDeck · manette à configurer',
                              'message':str(unbound.get('detail') or '')[:300]+'. « Configurer les manettes » sur la fiche Steam du jeu, ou dans ROMDeck.',
                              'settings':[str(self.home/relative) for relative in entry[0]],'pattern':entry[1]})
        setup=next((check for check in checks if check.get('code')=='emulator_first_run_pending'),None)
        if setup is not None:
            from .emulators import first_run_markers
            paths,pattern=first_run_markers(str(setup.get('detail') or ''),self.home)
            notes.append({'kind':'setup','title':'ROMDeck · émulateur à configurer',
                          'message':str(setup.get('detail') or '')[:300]+'. Dans ROMDeck, « Configurer et jouer » l’évite.',
                          'settings':paths,'pattern':pattern})
        try:
            if not notes:
                if target.is_file() and not target.is_symlink(): target.unlink()
                return
            folder.mkdir(mode=0o700,exist_ok=True)
            if folder.is_symlink() or target.is_symlink(): return
            payload={'schema':'romdeck.launch-blocker.v2','notes':notes,'updatedAt':time.time()}
            temporary=folder/('.'+str(rom_id)+'.tmp')
            temporary.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
            os.chmod(temporary,0o600);os.replace(temporary,target)
        except OSError:
            pass

    def game_version_compatibility(self,rom_id):
        return evaluate_version_compatibility(self.db,rom_id)

    def game_version_requirement_set(self,rom_id,requirement_id,kind,component,
                                     required_version,source,enforcement='block'):
        return set_version_requirement(self.db,rom_id,requirement_id,kind,component,
                                       required_version,source,enforcement)

    def game_version_requirement_remove(self,rom_id,requirement_id):
        return remove_version_requirement(self.db,rom_id,requirement_id)

    def game_controller_plan(self,rom_id,controller_count=0):
        result=self.db.query('''SELECT r.system,r.catalog_game_id,c.metadata_json FROM roms r
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id WHERE r.id=?''',(rom_id,))
        if not result: raise ValueError('ROM inconnue')
        try: metadata=json.loads(result[0].get('metadata_json') or '{}')
        except (TypeError,ValueError): metadata={}
        metadata['_romdeck_catalog_linked']=bool(result[0].get('catalog_game_id'))
        return controller_plan(self.db,result[0]['system'],controller_count,metadata,rom_id)

    def game_controller_prepare(self,rom_id,controller_count=0,controller_order=None,controller_layout='standard',controller_layouts=None,controller_mappings=None,controller_tunings=None):
        rows=self.db.query('''SELECT r.system,c.metadata_json FROM roms r
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id WHERE r.id=?''',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        row=rows[0];choice=emulator_choice(self.db,row['system'],rom_id)
        if not choice: raise ValueError('Émulateur configuré introuvable')
        from .emulators import _adapter_id
        from .controllers import nintendo_default_mappings
        try: args=json.loads(choice['args_json'] or '[]')
        except (TypeError,ValueError): args=[]
        adapter=_adapter_id(choice['executable'],args)
        plan=self.game_controller_plan(rom_id,controller_count)
        players=max(1,min(16,int(controller_count or plan['detected'] or 1)))
        effective=int(plan.get('effectiveMaxLocalPlayers') or 0)
        if effective and players>effective:
            return {'ok':False,'state':'too_many_players','prepared':False,'adapter':adapter,
                    'reason':f'Ce jeu et cet émulateur acceptent au plus {effective} joueur(s) local(aux)'}
        controller_mappings=nintendo_default_mappings(adapter,players,controller_mappings,
                                                      self.settings.data.get('nintendo_buttons','label'))
        result=prepare_controllers(self.db,rom_id,adapter,row['system'],choice['executable'],args,
                                   players,self.base,self.home,self.settings.data['bios_roots'],controller_order,
                                   controller_layout,controller_layouts,controller_mappings,controller_tunings,
                                   game_max_players=int(plan.get('gameMaxLocalPlayers') or 0))
        if adapter=='gopher64' and isinstance(result,dict) and not result.get('unchanged'):
            from . import controllers as _controllers
            if _controllers.LAST_GOPHER64_CHOICE: result={**result,'devices':_controllers.LAST_GOPHER64_CHOICE}
        return result

    def game_controller_rollback(self,rom_id):
        if not self.db.query('SELECT id FROM roms WHERE id=?',(rom_id,)):
            raise ValueError('ROM inconnue')
        return rollback_controllers(self.db,rom_id,self.base)

    def game_controller_forget(self,rom_id):
        if not self.db.query('SELECT id FROM roms WHERE id=?',(rom_id,)):
            raise ValueError('ROM inconnue')
        return forget_controllers(self.db,rom_id,self.base)

    def controller_overlay(self,controller_count=0,steam_appid=0):
        """Expose only the active ROMDeck shortcut to the in-game Decky panel."""
        # The game just started from Steam is known through its launch event: fold the
        # events first, or it may not be among the most recent rows (test machine, 16/11/2026).
        self._ingest_launch_events()
        try: appid=int(steam_appid or 0)&0xffffffff
        except (TypeError,ValueError): appid=0
        if appid:
            # Audit v3 B-05: the panel knows the AppID Steam runs; one SQL row, no /proc pass.
            rows=self.db.query('''SELECT r.id,r.title,s.app_id FROM roms r
              JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.present=1 AND s.app_id=?''',(appid,))
            table=None
        else:
            rows=self.db.query('''SELECT r.id,r.title,s.app_id FROM roms r
              JOIN steam_shortcuts s ON s.rom_id=r.id
              WHERE r.present=1 ORDER BY r.last_launched_at DESC,s.updated_at DESC LIMIT 12''')
            # One /proc pass for the twelve candidates, and no readiness computation: the panel
            # only needs to know which one runs (audit P-02, 18/11/2026).
            table=process_table() if rows else []
        for row in rows:
            if table is not None and not shortcut_running(self.db,row['app_id'],table): continue
            plan=self._overlay_plan(row['id'],controller_count)
            return {'active':True,'romId':row['id'],'title':str(row['title'])[:120],
                    'adapter':str(plan.get('adapter') or '')[:64],
                    'canQueue':bool(plan.get('canCustomize')
                                    and plan.get('configuration',{}).get('prepared')
                                    and not plan.get('configuration',{}).get('drifted')),
                    'configuration':plan.get('configuration',{}),
                    'pending':controller_pending_status(self.db,row['id']),
                    'applyMode':'after_emulator_exit'}
        pending=self.db.query('''SELECT p.rom_id,r.title FROM controller_pending p
          JOIN roms r ON r.id=p.rom_id ORDER BY p.updated_at DESC LIMIT 1''')
        if pending:
            row=pending[0]
            return {'active':False,'romId':row['rom_id'],'title':str(row['title'])[:120],
                    'adapter':'','canQueue':False,'configuration':{},
                    'pending':controller_pending_status(self.db,row['rom_id']),
                    'applyMode':'after_emulator_exit'}
        return {'active':False,'romId':'','title':'','adapter':'','canQueue':False,
                'configuration':{},'pending':{'queued':False,'mappings':[],
                                              'lastError':'','attempts':0},
                'applyMode':'after_emulator_exit'}

    def _overlay_plan(self,rom_id,controller_count):
        """The panel polls every 2 s in game: the controller plan of one game is kept 5 s."""
        key=(rom_id,int(controller_count or 0));now=time.monotonic()
        cached=getattr(self,'_overlay_plan_cache',None)
        if cached and cached[0]==key and now-cached[1]<5: return cached[2]
        plan=self.game_controller_plan(rom_id,controller_count)
        self._overlay_plan_cache=(key,now,plan)
        return plan

    def controller_overlay_queue(self,rom_id,mappings):
        links=self.db.query('SELECT app_id FROM steam_shortcuts WHERE rom_id=?',(rom_id,))
        if not links: raise ValueError('Ce jeu n’est pas lié à un raccourci Steam ROMDeck')
        if not shortcut_running(self.db,links[0]['app_id'],process_table()):
            raise ValueError('Le jeu ROMDeck n’est plus actif ; utilisez sa fiche avant le prochain lancement')
        result=queue_mapping_change(self.db,rom_id,mappings)
        self._controller_pending_wake.set()
        return result

    def controller_overlay_cancel(self,rom_id):
        if not self.db.query('SELECT id FROM roms WHERE id=?',(rom_id,)):
            raise ValueError('ROM inconnue')
        return cancel_mapping_change(self.db,rom_id)

    def _apply_controller_pending_once(self):
        from .controllers import PENDING_MAX_ATTEMPTS
        rows=self.db.query('''SELECT p.rom_id,p.mappings_json,p.queued_at,p.attempts,
          s.app_id FROM controller_pending p
          LEFT JOIN steam_shortcuts s ON s.rom_id=p.rom_id
          WHERE p.updated_at<=? AND p.attempts<? ORDER BY p.queued_at LIMIT 8''',(time.time()-1.0,PENDING_MAX_ATTEMPTS))
        applied=0
        table=process_table() if rows else []
        for pending in rows:
            if self._controller_pending_stop.is_set(): break
            try:
                if pending.get('app_id') is None:
                    raise ValueError('Raccourci Steam ROMDeck introuvable')
                if shortcut_running(self.db,pending['app_id'],table):
                    # Lot 3: the game still runs; look again in 3 s, not at every 0.75 s tick
                    # (each look walks /proc, for the whole play session).
                    self.db.execute('UPDATE controller_pending SET updated_at=? WHERE rom_id=? AND mappings_json=?',
                                    (time.time()+self.PENDING_RUNNING_RECHECK-1.0,pending['rom_id'],pending['mappings_json']))
                    continue
                current=controller_status(self.db,pending['rom_id'])
                if not current.get('prepared') or current.get('drifted'):
                    raise ValueError('Le profil préparé a dérivé avant application du remapping')
                mappings=json.loads(pending['mappings_json'])
                result=self.game_controller_prepare(
                  pending['rom_id'],current['players'],current['order'],current['layout'],
                  current['layouts'],mappings,current['tunings'])
                if not result.get('ok'):
                    raise RuntimeError(str(result.get('reason') or result.get('state') or 'échec'))
                self.db.execute('DELETE FROM controller_pending WHERE rom_id=? AND mappings_json=?',
                                (pending['rom_id'],pending['mappings_json']))
                applied+=1
            except Exception as exc:
                # Retries double (5, 10, 20… s, at most 5 min) and stop after PENDING_MAX_ATTEMPTS.
                attempts=int(pending.get('attempts') or 0)
                self.db.execute('''UPDATE controller_pending SET last_error=?,attempts=attempts+1,
                  updated_at=? WHERE rom_id=? AND mappings_json=?''',
                  (f'{type(exc).__name__}: {str(exc)}'[:240],time.time()+min(300.0,5.0*2**attempts),
                   pending['rom_id'],pending['mappings_json']))
        return applied

    PENDING_RUNNING_RECHECK = 3.0

    def _controller_pending_delay(self) -> float:
        """Sleep until the next queued remap is due (0.75 s to 30 s); 30 s when none can be."""
        from .controllers import PENDING_MAX_ATTEMPTS
        rows=self.db.query('SELECT MIN(updated_at) AS due FROM controller_pending WHERE attempts<?',(PENDING_MAX_ATTEMPTS,))
        due=rows[0]['due'] if rows else None
        if due is None: return 30.0
        return max(0.75,min(30.0,float(due)+1.0-time.time()))

    def _controller_pending_loop(self):
        # A queued remap is applied once its game has quit: poll every 0.75 s only while one
        # is waiting, otherwise sleep until a request wakes the loop (audit B-09, 17/11/2026).
        delay=0.75
        while not self._controller_pending_stop.is_set():
            self._controller_pending_wake.wait(delay);self._controller_pending_wake.clear()
            if self._controller_pending_stop.is_set(): break
            try:
                self._apply_controller_pending_once()
                delay=self._controller_pending_delay()
            except Exception:
                delay=5.0

    def game_launch(self,rom_id):
        self._game_core_options(rom_id)
        result=launch(self.db,rom_id,self.settings.data['bios_roots'],self.home,
                      self.settings.data.get('retroarch_save_root') or '')
        self.db.record_launch(rom_id)
        return result

    def game_launch_record(self,rom_id):
        return self.db.record_launch(rom_id)

    def _xbox_redump(self,rom_id):
        rows=self.db.query('SELECT path,system,present FROM roms WHERE id=?',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        path=Path(rows[0]['path'])
        if (rows[0]['system']!='xbox' or not rows[0]['present'] or path.suffix.lower()!='.iso'
                or path.is_symlink() or xbox_disc_layout(path)!='redump'):
            raise ValueError('Ce jeu n’est pas une image Xbox Redump à convertir')
        return path

    def xbox_disc_convert_preview(self,rom_id):
        """Already-installed Redump Xbox image (alpha.192 converts at import only): keep
        just its game partition, the XISO xemu reads. The file keeps its path, so Steam
        shortcuts stay valid."""
        path=self._xbox_redump(rom_id)
        info=path.stat();after=info.st_size-XBOX_GAME_OFFSET
        free=shutil.disk_usage(path.parent).free
        blockers=[] if free>=after+256*1024*1024 else ['Espace disque insuffisant pour écrire la partition de jeu à côté du fichier']
        token=hashlib.sha256(f'{rom_id}:{path}:{info.st_size}:{info.st_mtime_ns}'.encode()).hexdigest()
        return {'allowed':not blockers,'blockers':blockers,'size_before':info.st_size,'size_after':after,
                'freed':info.st_size-after,'free_space':free,'preview_token':token if not blockers else ''}

    def xbox_disc_convert(self,rom_id,preview_token):
        current=self.xbox_disc_convert_preview(rom_id)
        if not current['allowed'] or preview_token!=current['preview_token']:
            raise ValueError('L’aperçu de conversion a expiré ; vérifier à nouveau')
        path=self._xbox_redump(rom_id)
        def pipeline(cancel,progress):
            progress(5,'convert',0,'Écriture de la partition de jeu Xbox (XISO)')
            if collapse_xbox_video_partition(path):
                progress(85,'verify',0,'Vérification de la partition de jeu Xbox')
                digest=sha256_file(path);info=path.stat()
                with self.db.transaction() as con:
                    con.execute('UPDATE roms SET sha256=?,size=?,mtime_ns=? WHERE id=?',
                                (digest,info.st_size,info.st_mtime_ns,rom_id))
                progress(100,'complete',100,'Jeu Xbox converti pour xemu')
                return {'ok':True,'rom_id':rom_id,'size':info.st_size,'freed':current['freed'],'in_place':True}
            hidden=path.with_name('.'+path.stem+'.romdeck-xiso.iso')
            if hidden.exists() or hidden.is_symlink(): hidden.unlink()
            def convert_progress(percent,stage,stage_percent,detail):
                progress(percent*.8,stage,stage_percent,detail)
            extract_game_partition(path,hidden,cancel,convert_progress)
            try:
                if cancel.is_set(): raise InterruptedError('Conversion XISO annulée')
                progress(85,'verify',0,'Vérification de la partition de jeu Xbox')
                digest=sha256_file(hidden);info=hidden.stat()
                if xbox_disc_layout(hidden)!='xiso': raise ValueError('La partition de jeu extraite n’est pas un XISO valide')
                os.replace(hidden,path)
            finally:
                hidden.unlink(missing_ok=True)
            with self.db.transaction() as con:
                con.execute('UPDATE roms SET sha256=?,size=?,mtime_ns=? WHERE id=?',
                            (digest,info.st_size,path.stat().st_mtime_ns,rom_id))
            progress(100,'complete',100,'Jeu Xbox converti pour xemu')
            return {'ok':True,'rom_id':rom_id,'size':info.st_size,'freed':current['freed']}
        return {'job_id':self.jobs.submit('xbox-disc-convert',pipeline,{'version':1,'rom_id':rom_id})}

    # Audit 422/423: an installed game moved to another configured folder (another disk); see move.py.
    def game_move_preview(self,rom_id,target=''):
        from .move import preview as move_preview
        return move_preview(self.db,rom_id,self.settings.data['install_root'],self.settings.data['rom_roots'],target)

    def game_move(self,rom_id,target,preview_token):
        from .move import execute as move_execute
        current=self.game_move_preview(rom_id,target)
        if not current['allowed'] or preview_token!=current['preview_token']:
            raise ValueError('L’aperçu du déplacement a expiré ; vérifier à nouveau')
        install_root,rom_roots=self.settings.data['install_root'],list(self.settings.data['rom_roots'])
        def pipeline(cancel,progress):
            return move_execute(self.db,rom_id,install_root,rom_roots,target,preview_token,cancel,progress)
        return {'job_id':self.jobs.submit('game-move',pipeline,{'version':1,'rom_id':rom_id,'target':str(target)[:512]})}

    def _game_root(self,rom_id):
        """The configured folder of this game: a game moved (or installed before the install folder changed) stays
        uninstallable from its own folder."""
        from .move import game_root
        root=game_root(self.db,rom_id,self.settings.data['install_root'],self.settings.data['rom_roots'])
        return str(root) if root else self.settings.data['install_root']

    def game_uninstall_preview(self,rom_id):
        result=uninstall_preview(self.db,rom_id,self._game_root(rom_id))
        if result.get('allowed'): result['vita3kCopy']=self._vita3k_copy(rom_id)
        return result

    def _vita3k_copy(self,rom_id):
        """Vita3K's own copy of a PS Vita game, removed with it unless another library
        file of the same title still needs it."""
        rows=self.db.query("SELECT path,system FROM roms WHERE id=?",(rom_id,))
        if not rows or rows[0]['system']!='psvita': return None
        from .vita3k import installed_copy, vpk_identity
        copy=installed_copy(self.home,rows[0]['path'])
        if not copy: return None
        others=self.db.query("SELECT path FROM roms WHERE system='psvita' AND present=1 AND id<>? AND lower(path) LIKE '%.vpk'",(rom_id,))
        if any(vpk_identity(row['path']).get('TITLE_ID')==copy['titleId'] for row in others[:200]): return None
        return copy

    # Rows that only describe a library entry; files (game, saves, snapshots) are never touched.
    _ENTRY_TABLES=('game_emulator_choices','controller_profiles','controller_pending',
                   'game_version_requirements','game_save_sources','game_local_metadata')

    # --- EmulationStation gamelists (audit F-07) -------------------------------------
    def _gamelist_scan(self):
        from .gamelist import gamelist_files, parse, match
        files=gamelist_files(self.home,self.settings.data.get('rom_roots') or [])
        sources=[];errors=[]
        for source in files:
            try: sources.append((source,parse(source['path'])))
            except (OSError,ValueError,SyntaxError) as error:
                errors.append({'path':str(source['path']),'error':str(error)[:160]})
        rows=self.db.query('SELECT id,path,system,title FROM roms WHERE present=1')
        from .systems import SYSTEMS
        folder_of=lambda system: SYSTEMS[system].folder if system in SYSTEMS else str(system or '')
        return files,sources,errors,match(rows,sources,folder_of)

    @staticmethod
    def _gamelist_token(files,pairs):
        return hashlib.sha256(json.dumps(sorted([str(f['path']),f['bytes']] for f in files)+
                                         sorted(row['id'] for row,_,_ in pairs)).encode()).hexdigest()

    def gamelist_import_preview(self):
        try:
            return self._gamelist_preview()
        finally:
            release_memory()   # up to 300 gamelists of 16 MB were just read

    def _gamelist_preview(self):
        files,sources,errors,pairs=self._gamelist_scan()
        from .gamelist import cover_for
        covers=sum(1 for row,entry,source in pairs[:2000] if cover_for(source,entry))
        token=self._gamelist_token(files,pairs)
        return {'files':[{'frontend':f['label'],'system':f['system'],'path':str(f['path'])} for f in files[:40]],
                'fileCount':len(files),'entries':sum(len(entries) for _,entries in sources),
                'matched':len(pairs),'covers':covers,'errors':errors[:10],
                'sample':[{'file':Path(row['path']).name,'title':entry['name']} for row,entry,_ in pairs[:5]],
                'alreadyImported':self.db.query('SELECT COUNT(*) AS n FROM game_local_metadata')[0]['n'],
                'previewToken':token}

    def gamelist_forget(self):
        """Undo the import: only ROMDeck's own rows go, the gamelists and media stay."""
        with self.db.transaction() as con:
            removed=con.execute('DELETE FROM game_local_metadata').rowcount
        return {'ok':True,'removed':removed}

    def gamelist_import(self,preview_token):
        try:
            return self._gamelist_import(preview_token)
        finally:
            release_memory()

    def _gamelist_import(self,preview_token):
        # One read of the gamelists, checked against the preview's token (it read them
        # twice before: once to recompute the preview, once to import).
        files,_,_,pairs=self._gamelist_scan()
        if not preview_token or preview_token!=self._gamelist_token(files,pairs):
            raise ValueError('Les gamelists ont changé depuis l’aperçu ; vérifiez à nouveau')
        from .gamelist import cover_for
        now=time.time();covers=0
        with self.db.transaction() as con:
            for row,entry,source in pairs:
                cover=cover_for(source,entry);covers+=bool(cover)
                con.execute('''INSERT INTO game_local_metadata(rom_id,source,title,description,rating,release_date,
                  developer,publisher,genre,players,cover_path,imported_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
                  ON CONFLICT(rom_id) DO UPDATE SET source=excluded.source,title=excluded.title,
                  description=excluded.description,rating=excluded.rating,release_date=excluded.release_date,
                  developer=excluded.developer,publisher=excluded.publisher,genre=excluded.genre,
                  players=excluded.players,cover_path=excluded.cover_path,imported_at=excluded.imported_at''',
                  (row['id'],f"{source['label']}:{source['path']}",entry['name'],entry['desc'],entry['rating'],
                   entry['releasedate'],entry['developer'],entry['publisher'],entry['genre'],entry['players'],cover,now))
        return {'ok':True,'imported':len(pairs),'covers':covers}

    def _local_metadata(self,items,detail=False):
        """Imported title and cover for games the catalogue does not describe."""
        ids=[item['id'] for item in items or [] if isinstance(item,dict) and item.get('id')]
        if not ids: return items
        marks=','.join('?'*len(ids))
        found={row['rom_id']:row for row in self.db.query(f'SELECT * FROM game_local_metadata WHERE rom_id IN ({marks})',tuple(ids))}
        for item in items:
            meta=found.get(item.get('id'))
            if not meta: continue
            if meta['title'] and item.get('title')==item.get('raw_title'): item['title']=meta['title']
            if meta['cover_path'] and not item.get('cover_url'): item['local_cover']=True
            item['local_imported']=True   # the page then asks for the details (description…)
            if detail:
                item['local_metadata']={key:meta[key] for key in ('description','rating','release_date','developer',
                                         'publisher','genre','players')}
                item['local_metadata']['source']=str(meta['source']).split(':',1)[0]
        return items

    def local_cover(self,rom_id):
        rows=self.db.query('SELECT cover_path FROM game_local_metadata WHERE rom_id=?',(str(rom_id),))
        if not rows or not rows[0]['cover_path']: raise ValueError('Aucune jaquette importée pour ce jeu')
        from .gamelist import _regular_image, MAX_COVER_BYTES
        from .artwork import _image_type
        path=_regular_image(Path(rows[0]['cover_path']))
        if path is None: raise ValueError('Jaquette importée introuvable')
        with open(path,'rb') as stream: data=stream.read(MAX_COVER_BYTES+1)
        kind=_image_type(data)
        if not kind or len(data)>MAX_COVER_BYTES: raise ValueError('Jaquette importée illisible')
        import base64
        return {'dataUrl':f'data:image/{"jpeg" if kind=="jpg" else kind};base64,'+base64.b64encode(data).decode()}

    def library_duplicates(self):
        """Console review, 12/12/2026, point 17: three Mario Kart 8 Deluxe files (7.7, 4.8 and 7.3 GB) on a disk 95 % full,
        unsaid. Copies of one game on one console: same catalogue identity, else the same title without its tags. Read only:
        nothing is ever removed here; the player uninstalls the copy of their choice from its page, with its confirmation."""
        import re as _re
        from .steam import _TAGS
        rows=self.db.query('''SELECT id,title,system,size,launch_count,last_launched_at,catalog_game_id,path,present FROM roms
          WHERE excluded_at=0 AND uninstalled_at=0 AND system IS NOT NULL AND system<>'' ORDER BY id LIMIT 20000''')
        groups={}
        for row in rows:
            title=_re.sub(r'\s+',' ',_TAGS.sub('',str(row['title'] or ''))).strip(' -_.').casefold()
            key=(row['system'],'id:'+row['catalog_game_id'] if row['catalog_game_id'] else 'title:'+title)
            if key[1] in ('title:','id:'): continue
            groups.setdefault(key,[]).append(row)
        result=[]
        for (system,_),copies in groups.items():
            if len(copies)<2: continue
            copies=sorted(copies,key=lambda row:(-int(row['present'] or 0),-int(row['launch_count'] or 0),-int(row['size'] or 0)))
            result.append({'system':system,'title':str(copies[0]['title'] or ''),
                           'bytes':sum(int(row['size'] or 0) for row in copies if row['present']),
                           'copies':[{'romId':row['id'],'title':str(row['title'] or ''),'path':str(row['path'] or ''),
                                      'bytes':int(row['size'] or 0),'present':bool(row['present']),
                                      'launches':int(row['launch_count'] or 0),'lastLaunched':float(row['last_launched_at'] or 0)}
                                     for row in copies[:8]]})
        result.sort(key=lambda group:-group['bytes'])
        return {'groups':result[:50],'count':len(result)}

    def library_forget(self,rom_id):
        """Remove a library entry whose file is gone (missing or uninstalled).

        test machine, 16-17/11/2026: test and moved-away games stayed listed forever, with no
        way to drop them. The file must be absent and no ROMDeck Steam shortcut attached;
        only database rows go, saves and snapshots stay on disk."""
        rows=self.db.query('SELECT path,present FROM roms WHERE id=?',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        path=Path(rows[0]['path'])
        try: exists=path.exists()
        except OSError: exists=True
        if exists or rows[0]['present']:
            raise ValueError('Le fichier du jeu est présent : utilisez la désinstallation')
        if self.db.query("SELECT 1 FROM steam_shortcuts WHERE rom_id=? AND ownership='managed'",(rom_id,)):
            raise ValueError('Retirez d’abord le raccourci Steam géré par ROMDeck')
        # A ROMDeck-owned controller profile is moved aside, so that the game coming back at the same path can
        # be prepared again (robustness review, 24/12/2026).
        from .controllers import release_owned
        for row in self.db.query('SELECT rom_id,target_path FROM controller_profiles WHERE rom_id=?',(rom_id,)):
            release_owned(self.base,rom_id,row)
        with self.db.transaction() as con:
            for table in self._ENTRY_TABLES:
                con.execute(f'DELETE FROM {table} WHERE rom_id=?',(rom_id,))
            con.execute('DELETE FROM steam_shortcuts WHERE rom_id=?',(rom_id,))
            con.execute('DELETE FROM roms WHERE id=?',(rom_id,))
        return {'ok':True,'forgotten':True,'rom_id':rom_id}

    def game_uninstall(self,rom_id,preview_token,steam_removed=False):
        rows=self.db.query('SELECT path,system FROM roms WHERE id=?',(rom_id,))
        vita_copy=self._vita3k_copy(rom_id)   # read before the .vpk leaves
        # 30/12/2026 (field report): uninstalling a game that had been launched was greyed until « Restaurer la configuration
        # précédente » was found in another section. ROMDeck restores its own profile as part of the confirmed uninstall,
        # after every other check has passed (the preview said so).
        state=uninstall_preview(self.db,rom_id,self._game_root(rom_id))
        if not state.get('allowed'): raise RuntimeError(state.get('reason') or 'Désinstallation refusée')
        if not isinstance(preview_token,str) or preview_token!=state.get('preview_token'):
            raise RuntimeError('La prévisualisation de désinstallation est périmée')
        if state.get('restoresControllerProfile'): self._restore_own_controller_profile(rom_id)
        result=uninstall_execute(self.db,rom_id,preview_token,bool(steam_removed),
                                 self._game_root(rom_id))
        # The managed shortcut removed with the game: its grid images go too (never those of another shortcut).
        if result.get('steamAppId'): result['grid']=self._drop_shortcut_grid(result['steamAppId'])
        if vita_copy:
            from .vita3k import remove_installed_copy
            try:
                removed=remove_installed_copy(self.home,vita_copy['titleId'])
                result['vita3kCopyRemoved']=removed['bytes']
                if removed['cleanupPending']: result['cleanupPending']=True
            except (OSError,ValueError) as error:
                result['vita3kCopyError']=str(error)
        # A disc removed alone must leave the playlist listing only the discs still there.
        if rows and rows[0]['system'] in M3U_SYSTEMS and disc_number(Path(rows[0]['path']).stem):
            try: refresh_playlist(Path(rows[0]['path']),rows[0]['system'],keep_existing=True,create=False)
            except OSError: pass
        return result

    def game_saves(self,rom_id):
        if not self.db.query('SELECT id FROM roms WHERE id=?',(rom_id,)): raise ValueError('ROM inconnue')
        linked=self.db.query('SELECT source_path FROM game_save_sources WHERE rom_id=?',(rom_id,))
        source=str(linked[0]['source_path']) if linked else ''
        from .saves import mark_suggested
        system=str((self.db.query('SELECT system FROM roms WHERE id=?',(rom_id,)) or [{}])[0].get('system') or '')
        available=mark_suggested(save_candidates(self.settings.data['save_roots']),system)
        valid=any(item['path']==source for item in available)
        return {'source':source if valid else '','sourceMissing':bool(source and not valid),'candidates':available,
                'snapshots':list_save_snapshots(rom_id,self.base/'save-snapshots'),'exact':self._exact_saves(rom_id)}

    def game_save_source_set(self,rom_id,source=''):
        if not self.db.query('SELECT id FROM roms WHERE id=?',(rom_id,)): raise ValueError('ROM inconnue')
        if not source:
            self.db.execute('DELETE FROM game_save_sources WHERE rom_id=?',(rom_id,));return self.game_saves(rom_id)
        if source not in {item['path'] for item in save_candidates(self.settings.data['save_roots'])}:
            raise ValueError('Choisissez un dossier proposé sous les racines de sauvegarde')
        self.db.execute('''INSERT INTO game_save_sources(rom_id,source_path,updated_at) VALUES(?,?,?)
          ON CONFLICT(rom_id) DO UPDATE SET source_path=excluded.source_path,updated_at=excluded.updated_at''',(rom_id,source,time.time()))
        return self.game_saves(rom_id)

    def game_save_snapshot(self,rom_id):
        state=self.game_saves(rom_id)
        if not state['source']: raise ValueError('Associez d’abord le dossier de sauvegarde de ce jeu')
        create_save_snapshot(rom_id,state['source'],self.settings.data['save_roots'],self.base/'save-snapshots',
                             'manual',self._library_files_in(state['source']))
        return self.game_saves(rom_id)

    def _library_files_in(self,folder):
        """Library ROM files under a save folder: never part of a save snapshot."""
        try: root=Path(folder).resolve()
        except OSError: return set()
        prefix=str(root).rstrip('/')+'/'
        rows=self.db.query("SELECT path FROM roms WHERE substr(path,1,?)=?",(len(prefix),prefix))
        return {str(Path(row['path'])) for row in rows}

    def game_save_restore_preview(self,rom_id,snapshot_id):
        state=self.game_saves(rom_id)
        if not state['source']: raise ValueError('Dossier de sauvegarde associé indisponible')
        facts=inspect_save_snapshot(self.base/'save-snapshots',rom_id,snapshot_id);token=uuid.uuid4().hex
        with self._save_restore_lock:
            self._save_restore_previews[token]={'rom_id':rom_id,'snapshot_id':snapshot_id,
                'source':state['source'],'sha256':facts['sha256'],'expires':time.time()+300}
        return {**facts,'previewToken':token,'source':state['source'],'backupBeforeRestore':True,'expiresIn':300}

    def game_save_restore(self,rom_id,snapshot_id,preview_token):
        with self._save_restore_lock: preview=self._save_restore_previews.pop(str(preview_token or ''),None)
        if (not preview or preview['expires']<time.time() or preview['rom_id']!=rom_id or preview['snapshot_id']!=snapshot_id):
            raise ValueError('Confirmation de restauration absente ou expirée')
        state=self.game_saves(rom_id)
        if state['source']!=preview['source']: raise ValueError('Association de sauvegarde modifiée ; recommencez')
        result=restore_save_snapshot(self.base/'save-snapshots',rom_id,snapshot_id,state['source'],
                                     self.settings.data['save_roots'],preview['sha256'],
                                     self._library_files_in(state['source']))
        return {**result,'state':self.game_saves(rom_id)}

    def _game_core_options(self,rom_id):
        """Game-specific core options a Steam launch needs (no ROMDeck code runs then)."""
        rows=self.db.query('SELECT system,path FROM roms WHERE id=?',(rom_id,))
        if not rows or rows[0]['system']!='atari800': return None
        choice=emulator_choice(self.db,'atari800',rom_id)
        if not choice: return None
        try: args=json.loads(choice.get('args_json') or '[]')
        except (TypeError,ValueError): return None
        try: return ensure_atari800_basic_options(self.home,args,Path(rows[0]['path']))
        except (OSError,ValueError): return None

    def _prepare_atari800_basic_disks(self):
        # Existing shortcuts too: « Adventure Island » (BASIC) stopped on the DOS menu. Only
        # games with a Steam shortcut need it: a launch from ROMDeck prepares its own.
        try:
            for row in self.db.query('''SELECT r.id FROM roms r JOIN steam_shortcuts s ON s.rom_id=r.id
                                        WHERE r.system='atari800' AND r.present=1 LIMIT 2000'''):
                self._game_core_options(row['id'])
        except Exception:
            pass

    def steam_preview(self,rom_id):
        self._game_core_options(rom_id)
        return steam_preview(self.db,rom_id,self.settings.data['bios_roots'],self.launcher)

    def steam_commit(self,rom_id,app_id,ownership,payload_sha256):
        result=steam_commit(self.db,rom_id,app_id,ownership,payload_sha256,
                            self.settings.data['bios_roots'],self.launcher)
        self._ludusavi_soon()
        return result

    def steam_forget(self,rom_id):
        result=steam_forget(self.db,rom_id);self._ludusavi_soon();return result

    def steam_removed(self,rom_id,app_id):
        result=steam_confirm_removed(self.db,rom_id,app_id);self._ludusavi_soon()
        if result.get('removed'): result['grid']=self._drop_shortcut_grid(app_id)
        return result

    # A removed shortcut's grid images (24/12/2026): Steam may write shortcuts.vdf a moment after RemoveShortcut; while
    # the id is still listed, the images stay and the look is tried again for a few seconds in the background.
    GRID_RETRY_SECONDS=10.0
    GRID_RETRY_STEP=0.5

    def _drop_shortcut_grid(self,app_id):
        from .steam_grid import remove_shortcut_grid
        try: result=remove_shortcut_grid(self.home,int(app_id))
        except (TypeError,ValueError,OSError) as error: return {'ok':False,'error':str(error)}
        if result['kept'] and self.GRID_RETRY_SECONDS>0:
            def retry():
                deadline=time.monotonic()+self.GRID_RETRY_SECONDS
                while time.monotonic()<deadline:
                    time.sleep(self.GRID_RETRY_STEP)
                    try:
                        if not remove_shortcut_grid(self.home,int(app_id))['kept']: return
                    except Exception: return
            threading.Thread(target=retry,name='romdeck-grid-cleanup',daemon=True).start()
            result['retrying']=True
        return result

    # ---- Ludusavi (console review of 12/12/2026, point 2) ----

    def _save_adapters(self):
        """rom row (id, system) → the emulator that runs it: the game's own choice, its controller profile, its console's."""
        from .emulators import _adapter_id
        per_game={row['rom_id']:str(row['adapter']) for row in self.db.query('SELECT rom_id,adapter FROM game_emulator_choices')}
        profiles={row['rom_id']:str(row['adapter']) for row in self.db.query('SELECT rom_id,adapter FROM controller_profiles')}
        per_system={}
        for row in self.db.query('SELECT system,executable,args_json FROM emulator_choices'):
            try: args=json.loads(row['args_json'] or '[]')
            except ValueError: args=[]
            per_system[row['system']]=_adapter_id(str(row['executable']),args if isinstance(args,list) else [])
        return lambda row: per_game.get(row['id']) or profiles.get(row['id']) or per_system.get(row['system']) or ''

    # ---- 21/12/2026: each game's own save files in its standalone emulator's folders ----

    def _save_watch(self) -> list:
        """The watched save folders, written for the launcher (``save-watch.json``)."""
        from .save_locations import watch_folders, write_watch
        try: configurable=emulator_save_status(self.home,'')
        except Exception: configurable=[]
        folders=watch_folders(self.home,configurable)
        try: write_watch(self.base,folders)
        except OSError: pass
        return folders

    def _ingest_launch_saves(self) -> int:
        """Fold the launcher's save records into ``game_save_files``: only the files in the folders of the emulator that
        runs the game; a launch beyond the bounds marks the game « over » (nothing declared for it any more)."""
        from .save_locations import read_records, attribute, EXACT_MAX_PER_GAME
        records=read_records(self.base)
        if not records: return 0
        watched=self._save_watch();adapter_of=self._save_adapters();changed=0
        for record in records:
            rows=self.db.query('SELECT id,system FROM roms WHERE id=?',(record['rom_id'],))
            if not rows: continue
            adapter=adapter_of(rows[0])
            folders=[item['path'] for item in watched if item['adapter']==adapter]
            if not folders: continue
            found=attribute(record,folders)
            if found['state']=='none': continue
            with self.db.transaction() as db:
                current=db.execute('SELECT state FROM game_save_tracking WHERE rom_id=?',(record['rom_id'],)).fetchone()
                state='over' if found['state']=='over' or (current and current[0]=='over') else 'exact'
                for path,size in found['files'] if state=='exact' else []:
                    db.execute('''INSERT INTO game_save_files(rom_id,path,size,recorded_at) VALUES(?,?,?,?)
                      ON CONFLICT(rom_id,path) DO UPDATE SET size=excluded.size,recorded_at=excluded.recorded_at''',
                      (record['rom_id'],path,size,record['at']))
                count=db.execute('SELECT COUNT(*) FROM game_save_files WHERE rom_id=?',(record['rom_id'],)).fetchone()[0]
                if count>EXACT_MAX_PER_GAME: state='over'
                if state=='over': db.execute('DELETE FROM game_save_files WHERE rom_id=?',(record['rom_id'],))
                db.execute('''INSERT INTO game_save_tracking(rom_id,state,adapter,launches,updated_at) VALUES(?,?,?,1,?)
                  ON CONFLICT(rom_id) DO UPDATE SET state=excluded.state,adapter=excluded.adapter,
                  launches=game_save_tracking.launches+1,updated_at=excluded.updated_at''',
                  (record['rom_id'],state,adapter,time.time()))
            changed+=1
        if changed: self._ludusavi_soon()
        return changed

    def _exact_saves(self,rom_id) -> dict:
        """The game page's line: 'linked', 'retroarch', 'exact' (n files), 'over', 'none' (« Pas encore de partie »)
        or '' (an emulator whose saves ROMDeck does not watch)."""
        from .save_locations import EMULATOR_SAVE_FOLDERS
        if self.db.query('SELECT 1 FROM game_save_sources WHERE rom_id=?',(rom_id,)): return {'state':'linked','files':0}
        rows=self.db.query('SELECT id,system FROM roms WHERE id=?',(rom_id,))
        adapter=self._save_adapters()(rows[0]) if rows else ''
        if adapter=='retroarch': return {'state':'retroarch','files':0}
        if adapter not in {emulator for emulator,_label,_folders in EMULATOR_SAVE_FOLDERS}: return {'state':'','files':0}
        tracking=self.db.query('SELECT state FROM game_save_tracking WHERE rom_id=?',(rom_id,))
        if tracking and tracking[0]['state']=='over': return {'state':'over','files':0}
        files=self.db.query('SELECT COUNT(*) AS n FROM game_save_files WHERE rom_id=?',(rom_id,))[0]['n']
        # A memory card the emulator shares between its games is written by each of them: declared for each, and said.
        shared=self.db.query('''SELECT COUNT(*) AS n FROM game_save_files f WHERE f.rom_id=? AND EXISTS(
          SELECT 1 FROM game_save_files o WHERE o.path=f.path AND o.rom_id<>f.rom_id)''',(rom_id,))[0]['n']
        return {'state':'exact' if files else 'none','files':int(files),'shared':int(shared)}

    def _ludusavi_wanted(self) -> dict:
        """Shortcut name → save files, for each present game with a managed Steam shortcut: the save folder linked on its
        page, else RetroArch's .srm and save states of this ROM, else the files its launches created or changed in its
        standalone emulator's folders. A game never played, or beyond the bounds, declares nothing."""
        from .ludusavi import shortcut_names, retroarch_patterns, glob_escape
        from .steam import shortcut_title
        rows=self.db.query('''SELECT r.id,r.path,r.system,r.title,r.catalog_game_id,s.app_id FROM roms r
          JOIN steam_shortcuts s ON s.rom_id=r.id WHERE s.ownership='managed' AND r.present=1 AND r.excluded_at=0
          ORDER BY r.id LIMIT 2000''')
        self._ludusavi_counts={'over':0,'waiting':0}
        if not rows: return {}
        names=shortcut_names(self.home)
        linked={row['rom_id']:str(row['source_path']) for row in self.db.query('SELECT rom_id,source_path FROM game_save_sources')}
        adapter_of=self._save_adapters()
        over={row['rom_id'] for row in self.db.query("SELECT rom_id FROM game_save_tracking WHERE state='over'")}
        exact={}
        for row in self.db.query('SELECT rom_id,path FROM game_save_files ORDER BY rom_id,path'):
            exact.setdefault(row['rom_id'],[]).append(str(row['path']))
        chosen=self.settings.data.get('retroarch_save_root') or ''
        dirs=retroarch_save_dirs(chosen) if chosen else None
        own=retroarch_user_save_dirs(self.home)
        saves,states=(dirs if dirs else ((own[0] if own else None),(own[1] if len(own)>1 else None)))
        standalone={item['emulator'] for item in emulator_save_folders(self.home)}
        wanted={}
        for row in rows:
            name=names.get(int(row['app_id'])&0xffffffff) or shortcut_title(self.db,dict(row))
            if not name or name in wanted: continue
            adapter=adapter_of(row)
            if row['id'] in linked: files=[glob_escape(linked[row['id']])]
            elif adapter=='retroarch': files=retroarch_patterns(Path(row['path']).stem,saves,states)
            elif row['id'] in over:
                files=[];self._ludusavi_counts['over']+=1   # beyond the bounds: nothing declared, and the page says so
            else:
                files=[glob_escape(path) for path in exact.get(row['id'],[])]
                if not files and adapter in standalone: self._ludusavi_counts['waiting']+=1
            if files: wanted[name]=files
        return wanted

    def ludusavi_sync(self) -> dict:
        from .ludusavi import sync
        off=self.settings.data.get('ludusavi_saves',True) is False
        with self._ludusavi_lock:
            # turned off: ROMDeck's own entries leave Ludusavi (the player's stay), nothing else is written
            report=sync(self.home,self.base,{} if off else self._ludusavi_wanted())
        if off and report.get('state')=='synced': report={**report,'state':'off'}
        if not off: report={**report,**getattr(self,'_ludusavi_counts',{})}
        self._ludusavi_report=report
        return report

    def _ludusavi_quiet(self):
        try: self._save_watch()
        except Exception: pass
        try: return self.ludusavi_sync()
        except Exception as error:   # never in the way of a shortcut or of the start
            self._ludusavi_report={'ok':False,'state':'error','error':str(error)[:200]}
            return self._ludusavi_report

    def _ludusavi_soon(self):
        try: self.rpc_pool.submit(self._ludusavi_quiet)
        except RuntimeError: pass   # pool closed: the plugin is stopping

    def steam_artwork(self,rom_id,kind,known_asset_key=''):
        rows=self.db.query('''SELECT r.catalog_game_id,r.system,r.title,s.app_id,s.ownership FROM roms r
          JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.id=?''',(rom_id,))
        if not rows:
            return {'ok':False,'error':'No Steam mapping for this ROM'}
        row=rows[0]
        if row['ownership']!='managed':
            return {'ok':False,'error':'External linked shortcuts keep their existing artwork'}
        # 29/11/2026: the console and the box setting, for the optional console box of the capsule. Console debate,
        # 12/12/2026 (DIR-02): the title too, so a game GameSourceHub has no image for (or no identity) gets a local tile.
        system=str(row['system'] or '')
        meta={'app_id':row['app_id'],'system':system[:32],
              'system_label':(SYSTEMS[system].label if system in SYSTEMS else system)[:60],
              'title':str(row['title'] or '')[:120],
              'box_art':bool(self.settings.data.get('steam_box_art',False))}
        if not row['catalog_game_id']:
            return {'ok':False,'error':'No verified GameSourceHub identity for this ROM',**meta}
        try:
            result=fetch_artwork(self._store(),self.base/'artwork',row['catalog_game_id'],kind,
                                 str(known_asset_key or '')[:64],
                                 self.settings.data['artwork_cache_max_mb']*1024*1024)
        except Exception as error:
            # test machine, 13/12/2026: GameSourceHub answered « HTTP 422 » for Thwaite's artwork; the exception left the game
            # without any image, and the page's catch-up stopped there, so Tourmaline after it never got its tile. A
            # definitive refusal (4xx other than 408/429) means: no image there, the page draws a tile.
            status=artwork_refusal_status(error)
            if status: return {'ok':False,'error':f'GameSourceHub provides no {kind} artwork (HTTP {status})',**meta}
            raise
        return {**result,**meta}

    def settings_export(self):
        """Audit F-12: one JSON file in Documents/ROMDeck (else ROMDeck's data), never a saves folder."""
        from .settings_transfer import export, export_folder
        return export(self.settings,self.db,export_folder(self.home,self.base))

    def settings_import_preview(self,path):
        from .settings_transfer import preview
        plan=preview(self.settings,path)
        self._settings_import_plans={plan['token']:{**plan,'expires_at':time.time()+600}}
        return plan

    def settings_import(self,path,token):
        from .settings_transfer import apply
        plan=getattr(self,'_settings_import_plans',{}).pop(str(token or ''),None)
        if not plan or plan['expires_at']<time.time() or plan['path']!=path:
            raise ValueError('L’aperçu de l’import a expiré ; recommencez')
        result=apply(self.settings,self.db,path,plan)
        self._refresh_launch_layers()
        self._apply_portable_preference()
        return result

    def steam_collection_rows(self):
        """Managed ROMDeck shortcuts of present games, with their console name (audit R-14).
        Linked (external) shortcuts are never filed by ROMDeck."""
        rows=self.db.query('''SELECT s.app_id,r.system FROM steam_shortcuts s JOIN roms r ON r.id=s.rom_id
          WHERE s.ownership='managed' AND r.present=1 AND r.excluded_at=0 AND r.system IS NOT NULL
          ORDER BY r.system,s.app_id LIMIT 5000''')
        return [{'app_id':int(row['app_id'])&0xffffffff,'system':row['system'],
                 'label':(SYSTEMS[row['system']].label if row['system'] in SYSTEMS else str(row['system']))[:60]}
                for row in rows if row['app_id']]

    # Jobs whose end can change what DeckLink shows for a running game (audit E-01).
    def kyty_status(self):
        """Kyty PS5-Native on this console (29/11/2026), read only: its own plugin does the install and the system work."""
        from .kyty import status
        return status(Path(self.home))

    def kyty_check_release(self):
        from .kyty import check_release
        return check_release()

    def vita3k_firmware_status(self):
        from .vita3k import firmware_status
        status=firmware_status(self.home,self.settings.data['bios_roots'])
        status['emulator']=any(item['id']=='vita3k' for item in installed_emulators(self.home))
        return status

    def vita3k_firmware_install(self):
        """Install the PSVUPDAT.PUP/PSP2UPDAT.PUP the player put in a BIOS folder into Vita3K."""
        from .vita3k import install_firmware
        import subprocess
        emulator=next((item for item in installed_emulators(self.home) if item['id']=='vita3k'),None)
        if emulator is None or emulator.get('backend')=='flatpak':
            raise ValueError('Vita3K n’est pas installé')
        home=self.home;roots=list(self.settings.data['bios_roots'])
        def run(argv):
            # Fixed argument list, no shell; Vita3K needs no display for `--firmware`.
            return subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                  env={'HOME':str(home),'PATH':'/usr/bin:/bin'},cwd=str(home),timeout=600,check=False).returncode
        def pipeline(cancel,progress):
            result=install_firmware(home,Path(emulator['path']),roots,run,cancel,progress)
            invalidate_installed_emulators()
            return result
        return {'job_id':self.jobs.submit('vita3k-firmware-install',pipeline,{'version':1})}

    def _rpcs3_copy(self):
        """(executable, 'flatpak'|'native') of the RPCS3 the PS3 launches with, else the first copy ROMDeck can
        run itself (an EmuDeck launcher script is not one), else None."""
        from .system_asset_adapters import _configured_adapter
        item=next((entry for entry in installed_emulators(self.home) if entry['id']=='rpcs3'),None)
        if item is None: return None
        copies=[copy for copy in (item,*(item.get('alternatives') or ())) if copy.get('backend')!='emudeck-launcher']
        adapter,configured=_configured_adapter('ps3')
        if adapter=='rpcs3':
            copies.sort(key=lambda copy:('flatpak' if copy.get('backend')=='flatpak' else 'native')!=configured)
        if not copies: return None
        copy=copies[0]
        return str(copy['path']),('flatpak' if copy.get('backend')=='flatpak' else 'native')

    def rpcs3_firmware_status(self):
        from .rpcs3_firmware import status
        copy=self._rpcs3_copy()
        result=status(self.home,self.settings.data['bios_roots'],copy[1] if copy else 'native')
        result['emulator']=copy is not None
        return result

    def rpcs3_firmware_install(self):
        """Install the PS3UPDAT.PUP the player put in a BIOS folder into the RPCS3 the PS3 uses."""
        from .rpcs3_firmware import FLATPAK_ID,install
        from .runtime_process import flatpak_app_running,stop_flatpak_app
        from .emulators import _steam_session_environment
        import signal
        import subprocess
        copy=self._rpcs3_copy()
        if copy is None: raise ValueError('RPCS3 n’est pas installé')
        executable,backend=copy
        home=self.home;roots=list(self.settings.data['bios_roots'])
        def running():
            if flatpak_app_running(FLATPAK_ID): return True
            try: processes=list(Path('/proc').glob('[0-9]*'))[:65536]
            except OSError: return False
            for process in processes:
                try:
                    if process.stat().st_uid==os.getuid() and (process/'comm').read_text().strip().lower()=='rpcs3': return True
                except OSError: continue
            return False
        def start(argv):
            # RPCS3 needs the player's display even with --no-gui (its end-of-install dialog); no shell.
            environment={'HOME':str(home),'PATH':'/usr/bin:/bin',**_steam_session_environment(os.getuid())}
            return subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                    env=environment,cwd=str(home),start_new_session=True)
        def stop(process):
            # Only the RPCS3 this job started: none was open before (``running`` refused the job otherwise).
            if backend=='flatpak': stop_flatpak_app(FLATPAK_ID)
            if process.poll() is None:
                try: os.killpg(process.pid,signal.SIGTERM)
                except OSError: pass
                try: process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    try: os.killpg(process.pid,signal.SIGKILL)
                    except OSError: pass
                    process.wait(timeout=5)
        def pipeline(cancel,progress):
            result=install(home,executable,backend,roots,start,stop,running,cancel,progress)
            invalidate_installed_emulators()
            return result
        return {'job_id':self.jobs.submit('rpcs3-firmware-install',pipeline,{'version':1})}

    PRESENCE_JOB_KINDS=frozenset({'vita3k-firmware-install','rpcs3-firmware-install','system-asset-install','system-asset-import','emulator-install',
                                  'emulator-update','libretro-core-install'})

    def presence(self,steam_appid=0,controller_count=0,steam_running=False):
        """Current `deck-presence:update` detail. With an AppID that Steam reports running,
        the game counts as running even before its emulator process appears; without one,
        the recent ROMDeck shortcuts are checked in one /proc pass."""
        from . import __version__ as version
        try: app_id=int(steam_appid)&0xffffffff
        except (TypeError,ValueError): app_id=0
        state='idle';current=None
        if app_id:
            current=decklink_activity(self.db,app_id,controller_count=controller_count,
                                      bios_roots=self.settings.data['bios_roots'],home=self.home)
            if current.get('game'): state='running' if (steam_running or current.get('active')) else 'idle'
        else:
            self._ingest_launch_events()
            rows=self.db.query('''SELECT s.app_id FROM roms r JOIN steam_shortcuts s ON s.rom_id=r.id
              WHERE r.present=1 ORDER BY r.last_launched_at DESC,s.updated_at DESC LIMIT 12''')
            table=process_table() if rows else []
            for row in rows:
                if shortcut_running(self.db,row['app_id'],table):
                    app_id=int(row['app_id']);state='running'
                    current=decklink_activity(self.db,app_id,controller_count=controller_count,
                                              bios_roots=self.settings.data['bios_roots'],home=self.home)
                    break
        return presence_detail(current,app_id,state,version,int(time.time()*1000),secrets.token_hex(8))

    # Audit v3 B-07: a BIOS or firmware is often installed in a burst of short jobs. The game's
    # whole preparation (BIOS, firmware, controllers) is computed once, after the last job of the
    # burst and off the job's thread, instead of once per job.
    PRESENCE_SETTLE_SECONDS = 0.5

    SHORTCUT_JOB_KINDS = ('store-acquisition-import','store-download-install')

    def shortcuts_to_create(self,hours=24):
        """Games installed by ROMDeck in the last hours that still have no Steam shortcut (23/11/2026:
        an installed game gets its shortcut by itself; on the test console every acquired game
        had none). Empty when « Ajouter à Steam après l'acquisition » is off; at most eight."""
        if self.settings.data.get('steam_shortcut_after_acquisition',True) is False: return []
        try: hours=max(1,min(72,int(hours)))
        except (TypeError,ValueError): hours=24
        found=[]
        for job in self.db.query("""SELECT result_json FROM jobs WHERE state='complete' AND kind IN (?,?) AND updated_at>=?
              ORDER BY updated_at DESC LIMIT 40""",(*self.SHORTCUT_JOB_KINDS,time.time()-hours*3600)):
            try: result=json.loads(job.get('result_json') or '{}')
            except (TypeError,ValueError): continue
            install=result.get('install') if isinstance(result,dict) and isinstance(result.get('install'),dict) else {}
            rom_id=str(install.get('rom_id') or (result.get('rom_id') if isinstance(result,dict) else '') or '')
            if not re.fullmatch(r'[a-f0-9]{8,64}',rom_id) or rom_id in found: continue
            if self.db.query('''SELECT r.id FROM roms r LEFT JOIN steam_shortcuts s ON s.rom_id=r.id
                  WHERE r.id=? AND r.present=1 AND r.excluded_at=0 AND s.rom_id IS NULL''',(rom_id,)):
                found.append(rom_id)
            if len(found)>=8: break
        return found

    def _shortcut_after_job(self,kind,state):
        """The page is asked for the shortcut as soon as an acquisition ends, whether or not it watched the task."""
        if state!='complete' or kind not in self.SHORTCUT_JOB_KINDS or not self.on_shortcut: return
        for rom_id in self.shortcuts_to_create(1):
            try: self._request_shortcut(rom_id)
            except Exception: pass

    # Audit: how long a request stays readable by the page's poll. The launch lasts as long as the
    # launcher's one-shot netplay request (netplay.REQUEST_TTL); the shortcut as long as decklink_join waits for it.
    PENDING_SHORTCUT_SECONDS = 30

    def _request_shortcut(self,rom_id,reason=''):
        """Ask the page for this game's Steam shortcut; returns the request's nonce.

        `reason='join'` (DeckLink « Rejoindre », 08/12/2026) is an explicit gesture: the page makes the shortcut even
        when the after-acquisition setting is off. A second « Rejoindre » while a first join still waits for the shortcut
        gets the same nonce and sends nothing more: one shortcut, never two."""
        rom_id=str(rom_id)
        with self._pending_lock:
            current=self._pending_shortcut
            if (reason=='join' and current and current.get('reason')=='join' and current['romId']==rom_id
                    and current['expires']>time.time() and self._shortcut_waiting.get(current['nonce'])
                    and current['nonce'] not in self._shortcut_failures):
                current['expires']=time.time()+self.PENDING_SHORTCUT_SECONDS
                return current['nonce']
            detail={'romId':rom_id,'nonce':secrets.token_hex(8),**({'reason':reason} if reason else {})}
            self._pending_shortcut={**detail,'expires':time.time()+self.PENDING_SHORTCUT_SECONDS}
        if self.on_shortcut: self.on_shortcut(detail)
        return detail['nonce']

    SHORTCUT_FAILURES_KEPT = 16

    def shortcut_request_failed(self,rom_id,nonce,error=''):
        """The page tells why it could not make the requested shortcut (08/12/2026): a waiting join stops at once and
        says so, instead of waiting SHORTCUT_WAIT_SECONDS for nothing. Only the request still pending is accepted."""
        rom_id,nonce=str(rom_id or ''),str(nonce or '')
        if not re.fullmatch(r'[a-f0-9]{8,64}',rom_id) or not re.fullmatch(r'[a-f0-9]{16}',nonce): return {'ok':False}
        text=' '.join(str(error or '').split())[:160]
        with self._pending_lock:
            current=self._pending_shortcut
            if not current or current['nonce']!=nonce or current['romId']!=rom_id: return {'ok':False}
            self._shortcut_failures[nonce]=text
            while len(self._shortcut_failures)>self.SHORTCUT_FAILURES_KEPT:
                self._shortcut_failures.pop(next(iter(self._shortcut_failures)))
            self._pending_shortcut=None
        return {'ok':True}

    def _request_launch(self,app_id,rom_id,mode):
        from .netplay import REQUEST_TTL
        detail={'appId':int(app_id),'romId':str(rom_id or ''),'mode':str(mode),'nonce':secrets.token_hex(8)}
        with self._pending_lock:
            self._pending_launch={**detail,'expires':time.time()+REQUEST_TTL}
        if self.on_launch: self.on_launch(detail)

    def pending_requests(self):
        """The launch and shortcut requests still waiting (), read by the page every 3 s while one waits.

        Nothing pending: an answer from memory, no file nor database read. A launch stops waiting once the
        launcher has taken its one-shot netplay request (or it expired); a shortcut once Steam's shortcut is known."""
        from .netplay import REQUEST_FILE
        now=time.time()
        with self._pending_lock:
            launch,shortcut=self._pending_launch,self._pending_shortcut
        if launch:
            request=self.db.path.parent/REQUEST_FILE
            taken=True
            try:
                if request.is_file() and not request.is_symlink() and request.stat().st_size<65536:
                    value=json.loads(request.read_text(encoding='utf-8'))
                    taken=not (isinstance(value,dict) and str(value.get('rom_id') or '')==launch['romId'])
            except (OSError,ValueError): taken=True
            if taken or launch['expires']<=now: launch=None
        if shortcut and (shortcut['expires']<=now or
                         self.db.query('SELECT 1 FROM steam_shortcuts WHERE rom_id=?',(shortcut['romId'],))):
            shortcut=None
        with self._pending_lock:
            if launch is None: self._pending_launch=None
            if shortcut is None: self._pending_shortcut=None
        public=lambda value: {k:v for k,v in value.items() if k!='expires'} if value else None
        return {'launch':public(launch),'shortcut':public(shortcut)}

    def _presence_after_job(self,kind,state):
        if state!='complete' or kind not in self.PRESENCE_JOB_KINDS or not self.on_presence: return
        with self._presence_timer_lock:
            if self._presence_closing: return
            if self._presence_timer is not None: self._presence_timer.cancel()
            timer=threading.Timer(self.PRESENCE_SETTLE_SECONDS,self._presence_settled)
            timer.daemon=True;timer.name='romdeck-presence-settle'
            self._presence_timer=timer
            timer.start()

    def _presence_settled(self):
        with self._presence_timer_lock:
            if self._presence_closing: return
            self._presence_timer=None
        try: detail=self.presence(0)
        except Exception: return
        relay=self.on_presence
        if relay and detail.get('state')=='running': relay(detail)

    def _announce_hosted(self):
        """One presence event for a hosted room, sent only once the game is seen running with its session
        verified. test machine, 22/11/2026 (Zombie Army Trilogy): Eden's room listened before the game counted as
        running; the single event left without « running », DeckLink kept « Non rejoignable »."""
        with self._presence_timer_lock:
            if self._presence_closing: return True
        try: detail=self.presence(0)
        except Exception: return False
        if detail.get('state')!='running' or (detail.get('activity') or {}).get('joinability')!='possible':
            return False
        relay=self.on_presence
        if relay: relay(detail)
        return True

    def _steam_page_controllers(self,row):
        """27/11/2026: controllers configurable from the Steam page too, not only from ROMDeck. The page says whether
        the emulator binds a pad for this game (test console, GoldenEye under Gopher64: it did not, and Steam's Play gave a game
        that ignored the pad) and offers « Configurer les manettes » where ROMDeck has a writer for that emulator."""
        from .emulators import controller_unbound,emulator_choice
        from .controllers import _SUPPORTED,status as controller_status
        try:
            choice=emulator_choice(self.db,str(row.get('system') or ''),str(row['id'])) or {}
            adapter=str(choice.get('adapter') or '')
            current=controller_status(self.db,str(row['id']))
            prepared=bool(current.get('prepared'))
            unbound=controller_unbound(adapter,str(row.get('system') or ''),self.home,prepared) if adapter else None
        except Exception:
            return {'configurable':False,'prepared':False,'players':0,'warning':''}
        warning=(unbound[0]+' : la manette ne répondra pas à ce jeu') if unbound else ''
        if prepared and adapter=='gopher64' and not warning:
            # Gopher64 keeps the device path of each pad (/dev/input/eventN): a pad reconnected elsewhere (Bluetooth,
            # restart) is no longer the one assigned, and the game ignores it as if nothing were bound.
            # test console, 27/11/2026: a profile made before alpha.403 had the Pico board (no gamepad) for player 1.
            from .controllers import gopher64_assignment_sound
            try:
                target=str(self.db.query('SELECT target_path FROM controller_profiles WHERE rom_id=?',(str(row['id']),))[0]['target_path'])
                if not gopher64_assignment_sound(target,int(current.get('players') or 1)):
                    warning='gopher64 n’utilise pas la manette que Steam donne au jeu : la manette ne répondra pas à ce jeu'
            except (IndexError,KeyError,TypeError,ValueError): pass
        return {'configurable':adapter in _SUPPORTED,'prepared':prepared,'players':int(current.get('players') or 0) if prepared else 0,
                'warning':warning}

    def steam_page_info(self,app_id):
        """What ROMDeck shows on the Steam page of one of its games (23/11/2026: « la fiche du jeu peuplée comme
        celle de GameDeck »): name, console, emulator and version, game version and source, size, players, network play,
        last session, description. {'romdeck': False} for any other app."""
        try: app=int(app_id)
        except (TypeError,ValueError): return {'romdeck':False}
        rows=self.db.query("""SELECT r.id,r.title,r.system,r.size,r.installed_version,r.version_source,r.catalog_game_id,r.path,
          r.last_launched_at,r.launch_count,r.present,r.sha256,s.ownership,c.title AS catalog_title,c.description,c.metadata_json
          FROM steam_shortcuts s JOIN roms r ON r.id=s.rom_id LEFT JOIN catalog_games c ON c.id=r.catalog_game_id
          WHERE s.app_id=?""",(app,))
        if not rows: return {'romdeck':False}
        row=rows[0]
        from .steam import shortcut_title
        try: activity=self.decklink_activity(app,0)
        except Exception: activity={}
        emulation=activity.get('emulationInfo') if isinstance(activity.get('emulationInfo'),dict) else {}
        release=activity.get('releaseInfo') if isinstance(activity.get('releaseInfo'),dict) else {}
        version=str(row.get('installed_version') or release.get('version') or '')
        if row.get('system')=='switch':
            from .supplements import effective_version
            from .supplement_install import installed_supplements
            labels=[str(item.get('supplement_version') or '') for item in installed_supplements(self.base,str(row['id'])).values()
                    if item.get('kind')=='update' and item.get('supplement_version')]
            from .supplements import title_version
            number=title_version(self.db,dict(row),self.base)
            version=labels[-1] if labels else (f'v{number}' if number else version)
        try: metadata=json.loads(row.get('metadata_json') or '{}')
        except (TypeError,ValueError): metadata={}
        description=str(row.get('description') or (metadata.get('description') if isinstance(metadata,dict) else '') or '')
        emulator=' '.join(value for value in (str(emulation.get('emulator') or ''),str(emulation.get('emulatorVersion') or '')[:24]) if value)
        return {'romdeck':True,'romId':str(row['id']),'title':shortcut_title(self.db,row)[:120],
                'platform':str(emulation.get('platform') or row.get('system') or '')[:48],
                'emulator':emulator[:80],'core':str(emulation.get('emulatorCore') or '')[:48],
                'version':version[:40],'source':'GameSourceHub' if str(row.get('version_source') or '').startswith('gamesourcehub-acquisition:')
                          else ('Fichier importé' if row.get('version_source') else ''),
                'size':int(row.get('size') or 0),'present':bool(row.get('present')),
                'players':int(emulation.get('gameMaxLocalPlayers') or 0),
                'network':str(emulation.get('networkMultiplayerMode') or '') if emulation.get('networkMultiplayerAvailable') else '',
                'ready':str(emulation.get('readinessState') or ''),
                'lastPlayed':float(row.get('last_launched_at') or 0),'launchCount':int(row.get('launch_count') or 0),
                'description':page_description(description),'controllers':self._steam_page_controllers(row),
                **self._steam_page_extras(row,emulation)}

    def _steam_page_extras(self,row,emulation):
        """The Steam page's tabs (28/11/2026, « rangé dans activité, contenu perso, communauté, informations sur le
        jeu » as GameDeck does): file and fingerprint, saves, missing prerequisites. Cheap reads only."""
        out={'fileName':Path(str(row.get('path') or '')).name[:160],'sha256':str(row.get('sha256') or '')[:64],
             'missing':[str(item)[:80] for item in (emulation.get('missing') or []) if isinstance(item,str)][:8],
             'saves':{'linked':False,'snapshots':0,'lastSnapshot':0.0}}
        # test console, 28/11/2026: « Manquant : bios_runtime_keys_present, switch_runtime_firmware_present » for a game that runs: the
        # DeckLink list holds every uncertified item. The page reads the checks: label, and ready / present / missing.
        try:
            from .emulators import readiness
            checks=readiness(self.db,str(row.get('system') or ''),Path(str(row.get('path') or '')),self.settings.data['bios_roots'],self.home).get('checks') or []
            out['prerequisites']=prerequisite_rows(checks)
        except Exception: out['prerequisites']=[]
        try:
            linked=self.db.query('SELECT source_path FROM game_save_sources WHERE rom_id=?',(str(row['id']),))
            snapshots=list_save_snapshots(str(row['id']),self.base/'save-snapshots')
            out['saves']={'linked':bool(linked and linked[0].get('source_path')),'snapshots':len(snapshots),
                          'lastSnapshot':max((float(item.get('createdAt') or 0) for item in snapshots),default=0.0)}
        except Exception: pass
        return out

    def steam_icon(self,rom_id):
        """The game's icon for its Steam shortcut, as a file Steam can read (SetShortcutIcon takes a path)."""
        rows=self.db.query("""SELECT r.catalog_game_id,s.ownership FROM roms r JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.id=?""",
                           (str(rom_id),))
        if not rows or rows[0]['ownership']!='managed' or not rows[0]['catalog_game_id']:
            return {'ok':False,'error':'No managed shortcut with a GameSourceHub identity'}
        result=fetch_artwork(self._store(),self.base/'artwork',rows[0]['catalog_game_id'],'icon','',
                             self.settings.data['artwork_cache_max_mb']*1024*1024)
        if not result.get('ok') or not result.get('base64'): return {'ok':False,'error':str(result.get('error') or 'No icon')[:120]}
        import base64
        suffix={'png':'.png','jpeg':'.jpg','jpg':'.jpg','webp':'.webp'}.get(str(result.get('image_type') or '').lower(),'.png')
        folder=self.base/'steam-icons';folder.mkdir(parents=True,exist_ok=True)
        target=folder/(re.sub(r'[^a-f0-9]','',str(rom_id))[:64]+suffix)
        tmp=target.with_name(target.name+'.tmp');tmp.write_bytes(base64.b64decode(result['base64']));os.chmod(tmp,0o644);os.replace(tmp,target)
        return {'ok':True,'path':str(target),'asset_key':str(result.get('asset_key') or '')}

    def decklink_activity(self,steam_appid,controller_count=0):
        return decklink_activity(self.db,steam_appid,controller_count=controller_count,
                                 bios_roots=self.settings.data['bios_roots'],home=self.home)
    SHORTCUT_WAIT_SECONDS = 20

    SHORTCUT_FAILED = 'ROMDeck n’a pas pu créer le raccourci Steam de ce jeu : ouvrir sa fiche dans ROMDeck, « Ajouter à Steam »'

    def decklink_join(self,request):
        result=decklink_join(self.db,request,self.home)
        # join_session asks for the host's core before the shortcut, and the join made again once the core is taken
        # can still lack the shortcut: the core first, then the shortcut (test console, 08/12/2026, Mega Drive « tourmaline »:
        # the raw « Créer d’abord le raccourci Steam de ce jeu dans ROMDeck » came back through that second join).
        if result.get('needsCore'):
            result=self._join_with_host_core(request,result)
        if result.get('needsShortcut'):
            result=self._join_after_shortcut(request,result)
        # Netplay: the frontend starts the Steam shortcut (the launcher then adds --connect).
        if result.get('ok') and result.get('appid') and self.on_launch:
            try: self._request_launch(int(result['appid']),result.get('romId',''),'join')
            except Exception: pass
        if result.get('ok') and result.get('adapter')=='retroarch':
            self._watch_netplay_guest(str(result.get('romId') or ''))
        if result.get('ok') and result.get('adapter') in ('eden','azahar'):
            self._eden_auto_join(str(result.get('romId') or ''),str(result.get('adapter')))
        if result.get('ok') and result.get('adapter')=='dolphin-emu':
            self._dolphin_auto(str(result.get('romId') or ''),'join')
        if result.get('ok') and result.get('adapter')=='ppsspp':
            rows=self.db.query('SELECT path FROM roms WHERE id=?',(str(result.get('romId') or ''),))
            if rows: self._ppsspp_restore_after(str(rows[0]['path']))
        if result.get('ok') and result.get('adapter')=='ryujinx':
            self._ryubing_restore_after(str(result.pop('restoreLdn','') or ''))
        return result

    def _join_after_shortcut(self,request,result):
        """The game is here, same file (sha256 checked by join_session), but has no Steam shortcut.

        test console, 23/11/2026, then 08/12/2026: « Créer d’abord le raccourci Steam » sent the guest out of DeckLink, into
        ROMDeck; he could not know it. The single « Rejoindre » press asks ROMDeck's page for the shortcut (the same
        flow as « Ajouter à Steam »: preview, SteamClient, commit), waits until Steam has it, then joins and launches.
        The after-acquisition setting does not apply: « Rejoindre » is the player's own gesture."""
        rom_id=str(result.get('needsShortcut') or '')
        notice=str(result.get('notice') or '')
        failed={**result,'error':self.SHORTCUT_FAILED}
        if not rom_id or not self.on_shortcut: return failed
        try: nonce=self._request_shortcut(rom_id,'join')
        except Exception: return failed
        with self._pending_lock: self._shortcut_waiting[nonce]=self._shortcut_waiting.get(nonce,0)+1
        try: return self._wait_join_shortcut(request,result,rom_id,nonce,notice,failed)
        finally:
            with self._pending_lock:
                left=self._shortcut_waiting.get(nonce,1)-1
                if left>0: self._shortcut_waiting[nonce]=left
                else: self._shortcut_waiting.pop(nonce,None)

    def _wait_join_shortcut(self,request,result,rom_id,nonce,notice,failed):
        end=time.monotonic()+self.SHORTCUT_WAIT_SECONDS
        while time.monotonic()<end and not self._presence_closing:
            if self.db.query('SELECT 1 FROM steam_shortcuts WHERE rom_id=?',(rom_id,)):
                again=decklink_join(self.db,request,self.home)
                if again.get('needsShortcut'): return {**again,'error':self.SHORTCUT_FAILED}
                if again.get('ok'):
                    again['notice']=' ; '.join(part for part in (notice,'Raccourci Steam de ce jeu créé par ROMDeck') if part)
                return again
            with self._pending_lock:
                reason=self._shortcut_failures.get(nonce)
            if reason is not None:
                return {**result,'error':(f'ROMDeck n’a pas pu créer le raccourci Steam de ce jeu ({reason}) : '
                                          'ouvrir sa fiche dans ROMDeck, « Ajouter à Steam »') if reason else self.SHORTCUT_FAILED}
            time.sleep(0.5)
        return failed

    def _ryubing_restore_after(self,rom_path):
        """The player's own Ryubing LDN settings come back once this game's Ryubing has stopped (ryubing_ldn.py)."""
        from .ryubing_ldn import restore_after_game
        state=self.db.path.parent/'netplay-data'
        threading.Thread(target=lambda: restore_after_game(rom_path,state),name='romdeck-ryubing-ldn',daemon=True).start()

    def _ppsspp_restore_after(self,rom_path):
        """The player's own PPSSPP ad hoc settings come back once this game's PPSSPP has stopped (ppsspp_adhoc.py)."""
        from .ppsspp_adhoc import restore_after_game
        state=self.db.path.parent/'netplay-data'
        threading.Thread(target=lambda: restore_after_game(rom_path,state),name='romdeck-ppsspp-adhoc',daemon=True).start()

    def netplay_host(self,rom_id):
        """Host a RetroArch netplay room on the local network for this game (netplay.py)."""
        from .netplay import ADAPTERS, netplay_engine, write_request
        from .emulators import _adapter_id
        rows=self.db.query('''SELECT r.id,r.path,r.present,r.sha256,COALESCE(ge.executable,e.executable) AS executable,
          COALESCE(ge.args_json,e.args_json) AS args_json,s.app_id FROM roms r
          LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id LEFT JOIN emulator_choices e ON e.system=r.system
          LEFT JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.id=?''',(str(rom_id),))
        if not rows: raise ValueError('ROM inconnue')
        row=rows[0]
        try: args=json.loads(row.get('args_json') or '[]')
        except (TypeError,ValueError): args=[]
        executable=str(row.get('executable') or '')
        adapter=_adapter_id(executable,args) if executable else ''
        if adapter=='dolphin-emu':
            # Dolphin hosts from its own window: the same window as « Open Dolphin to play online ».
            return self.dolphin_netplay_open(rom_id)
        if adapter not in ADAPTERS or not netplay_engine(adapter,executable,args):
            raise ValueError('La partie en réseau n’est prise en charge qu’avec RetroArch, Flycast, Dolphin, Eden, Azahar, PPSSPP et Ryubing pour l’instant')
        from .netplay import netplay_core_refusal
        if adapter=='retroarch' and netplay_core_refusal(netplay_engine(adapter,executable,args),self.home):
            raise ValueError(netplay_core_refusal(netplay_engine(adapter,executable,args),self.home))
        if not row.get('present') or len(str(row.get('sha256') or ''))!=64:
            raise ValueError('Fichier du jeu absent ou empreinte inconnue')
        if row.get('app_id') is None:
            raise ValueError('Créer d’abord le raccourci Steam de ce jeu')
        from .netplay import steam_persona_name
        nick=steam_persona_name(self.home)[:48] or 'ROMDeck'
        if adapter in ('eden','azahar'):
            self._eden_room_open(row,executable,args,nick,adapter)
            # the host joins its own room too, from the game (dialog filled with 127.0.0.1)
            self._eden_auto_join(str(row['id']),adapter)
        if adapter=='ppsspp':
            # PSP ad hoc: this console's PPSSPP runs the ad hoc server, named by its local address (ppsspp_adhoc.py)
            from .netplay import lan_ip
            from .ppsspp_adhoc import prepare
            address=lan_ip()
            if not address: raise ValueError('Adresse de cette console sur le réseau local introuvable')
            if not prepare(self.home,args,address,True,self.db.path.parent/'netplay-data'):
                raise ValueError('Configuration de PPSSPP introuvable : lancer PPSSPP une fois sur cette console')
            self._ppsspp_restore_after(str(row.get('path') or ''))
        if adapter=='ryujinx':
            # Ryubing LDN (01/12/2026): a private group drawn for this session; DeckLink gives its passphrase to friends
            # only (encrypted presence and invitations). Public games are joined from the game's page instead.
            from .ryubing_ldn import new_passphrase, prepare as ldn_prepare
            if not ldn_prepare(self.home,args,self.db.path.parent/'netplay-data',new_passphrase()):
                raise ValueError('Configuration de Ryubing introuvable : lancer Ryubing une fois sur cette console')
            self._ryubing_restore_after(str(row.get('path') or ''))
        write_request(self.db.path.parent,str(row['id']),'host',port=ADAPTERS[adapter][1],adapter=adapter,
                      local_players=prepared_players(self.db,str(row['id'])),nick=nick)
        # Ryubing LDN listens on nothing local (it reaches Ryubing's master server): two test consoles, 01/12/2026, the
        # session was never announced to DeckLink while waiting for port 30456. Announced once the game runs instead.
        self._watch_hosted_session(str(row['id']),None if adapter=='ryujinx' else ADAPTERS[adapter][1],ADAPTERS[adapter][2],
                                   600 if adapter in ('eden','azahar','ppsspp','ryujinx') else None)
        if adapter=='retroarch': self._watch_netplay_host(str(row['id']))
        return {'ok':True,'appId':int(row['app_id'])}

    def _watch_netplay_host(self,rom_id):
        """Review (24/11/2026): the host learnt a friend's arrival only from RetroArch's small message."""
        from .netplay_guest_watch import watch_host
        from .decklink import _public_title
        rows=self.db.query('SELECT * FROM roms WHERE id=?',(rom_id,))
        title=_public_title(self.db,rows[0]) if rows else ''
        previous=getattr(self,'_host_watch_stop',None)
        if previous is not None: previous.set()
        stop=threading.Event(); self._host_watch_stop=stop
        def joined(count):
            if self.on_netplay_join: self.on_netplay_join({'romId':rom_id,'title':title,'players':int(count)+1})
        threading.Thread(target=lambda: watch_host(lambda: stop.is_set() or self._presence_closing,joined),
                         name='romdeck-host-watch',daemon=True).start()

    def netplay_host_internet(self,rom_id):
        """PSP by Internet: host on PPSSPP's public relay (netplay.PPSSPP_RELAY_SERVER); DeckLink announces the game,
        the friend's « Rejoindre » points his PPSSPP at the same relay. The game's traffic goes through the relay."""
        from .emulators import _adapter_id
        from .netplay import PPSSPP_PORT, PPSSPP_RELAY_SERVER, steam_persona_name, write_request
        from .ppsspp_adhoc import prepare
        rows=self.db.query('''SELECT r.id,r.path,r.present,r.sha256,COALESCE(ge.executable,e.executable) AS executable,
          COALESCE(ge.args_json,e.args_json) AS args_json,s.app_id FROM roms r
          LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id LEFT JOIN emulator_choices e ON e.system=r.system
          LEFT JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.id=?''',(str(rom_id),))
        if not rows: raise ValueError('ROM inconnue')
        row=rows[0]
        try: args=json.loads(row.get('args_json') or '[]')
        except (TypeError,ValueError): args=[]
        executable=str(row.get('executable') or '')
        if (_adapter_id(executable,args) if executable else '')!='ppsspp':
            raise ValueError('La partie par Internet sur relais public n’existe que pour PPSSPP')
        if not row.get('present') or len(str(row.get('sha256') or ''))!=64:
            raise ValueError('Fichier du jeu absent ou empreinte inconnue')
        if row.get('app_id') is None: raise ValueError('Créer d’abord le raccourci Steam de ce jeu')
        if not prepare(self.home,args,PPSSPP_RELAY_SERVER,False,self.db.path.parent/'netplay-data'):
            raise ValueError('Configuration de PPSSPP introuvable : lancer PPSSPP une fois sur cette console')
        self._ppsspp_restore_after(str(row.get('path') or ''))
        nick=steam_persona_name(self.home)[:48] or 'ROMDeck'
        write_request(self.db.path.parent,str(row['id']),'host',port=PPSSPP_PORT,adapter='ppsspp',relay=True,
                      local_players=prepared_players(self.db,str(row['id'])),nick=nick)
        self._watch_hosted_session(str(row['id']),None,'tcp',600)
        return {'ok':True,'appId':int(row['app_id'])}

    PUBLIC_LOBBY_CRC_MAX = 64*1024*1024
    _crc_cache = {}

    def _public_lobby_game(self,rom_id):
        """The game, its emulator and what the public lists match on (public_lobbies.py)."""
        from .emulators import _adapter_id
        from .netplay import retroarch_core, switch_title_id
        rows=self.db.query('''SELECT r.id,r.title,r.path,r.present,COALESCE(ge.executable,e.executable) AS executable,
          COALESCE(ge.args_json,e.args_json) AS args_json,s.app_id FROM roms r
          LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id LEFT JOIN emulator_choices e ON e.system=r.system
          LEFT JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.id=?''',(str(rom_id),))
        if not rows: raise ValueError('ROM inconnue')
        row=rows[0]
        try: args=json.loads(row.get('args_json') or '[]')
        except (TypeError,ValueError): args=[]
        executable=str(row.get('executable') or '')
        adapter=_adapter_id(executable,args) if executable else ''
        path=Path(str(row.get('path') or ''))
        game={'title':str(row.get('title') or ''),'core':retroarch_core(executable,args) if adapter=='retroarch' else '',
              'title_id':switch_title_id(path) if adapter in ('eden','ryujinx') else '','crc32':'','disc_id':''}
        if adapter in ('eden','ryujinx'):
            # The version this console plays, compared with the one a room asks for (23/11/2026: « et
            # éventuellement la version du jeu aussi »): the label of the newest update ROMDeck installed.
            try:
                from .supplement_install import installed_supplements
                labels=[(int((re.search(r'\[v(\d{1,10})\b',str(item.get('file') or '')) or [0,0])[1]),str(item.get('supplement_version') or ''))
                        for item in installed_supplements(self.base,str(rom_id)).values() if item.get('kind')=='update']
                game['version_label']=max(labels)[1][:20] if labels else ''
            except (OSError,ValueError): game['version_label']=''
        try:
            info=path.stat()
            if adapter=='retroarch' and info.st_size<=self.PUBLIC_LOBBY_CRC_MAX and path.suffix.lower() not in ('.zip','.7z','.chd'):
                key=(str(path),info.st_mtime_ns,info.st_size)
                if key not in self._crc_cache:
                    import zlib
                    value=0
                    with path.open('rb') as stream:
                        while chunk:=stream.read(1024*1024): value=zlib.crc32(chunk,value)
                    self._crc_cache[key]=f'{value&0xffffffff:08X}'
                game['crc32']=self._crc_cache[key]
            if adapter=='dolphin-emu' and path.suffix.lower() in ('.iso','.gcm'):
                with path.open('rb') as stream: head=stream.read(6)
                if re.fullmatch(rb'[A-Z0-9]{6}',head): game['disc_id']=head.decode('ascii')
            if adapter=='dolphin-emu' and path.suffix.lower() in ('.rvz','.wia'):
                # RVZ/WIA keep the disc header after their two headers (0x48 + 0x10): test machine's GameCube and Wii games.
                with path.open('rb') as stream: head=stream.read(0x5e)
                if head[:4] in (b'RVZ\x01',b'WIA\x01') and re.fullmatch(rb'[A-Z0-9]{6}',head[0x58:0x5e]):
                    game['disc_id']=head[0x58:0x5e].decode('ascii')
        except OSError:
            pass
        return row,adapter,executable,args,game

    def public_lobbies(self,rom_id):
        """Public rooms/servers of this game's emulator, this game's first (request 22/11 21:10 UTC)."""
        from .public_lobbies import lobbies
        _row,adapter,_executable,_args,game=self._public_lobby_game(rom_id)
        return {**lobbies(adapter,game),'romId':str(rom_id)}

    def public_lobby_pings(self,rom_id):
        """Round trips to the first public rooms, asked once the list is shown (23/11/2026, like GameDeck)."""
        from .public_lobbies import pings
        _row,adapter,_executable,_args,game=self._public_lobby_game(rom_id)
        try: return {'romId':str(rom_id),'pings':pings(adapter,game)}
        except (OSError,ValueError): return {'romId':str(rom_id),'pings':{}}

    def join_public_lobby(self,rom_id,row_id):
        """Join a public room chosen on the game's page: the row is read again from the public list, so its address
        never comes from the page. Same path as a DeckLink join (launcher request, room prefill, automatic entry)."""
        from .public_lobbies import resolve
        from .netplay import steam_persona_name, write_request
        row,adapter,_executable,args,game=self._public_lobby_game(rom_id)
        if row.get('app_id') is None: raise ValueError('Créer d’abord le raccourci Steam de ce jeu')
        if not row.get('present'): raise ValueError('Fichier du jeu absent')
        try: lobby=resolve(adapter,str(row_id),game)
        except (OSError,ValueError) as exc: raise ValueError(f'Liste publique injoignable ({type(exc).__name__})') from exc
        if lobby is None: raise ValueError('Ce salon n’est plus dans la liste publique')
        if not lobby['joinable']: raise ValueError(lobby['reason'] or 'Salon non rejoignable')
        if adapter=='ryujinx':
            # Ryubing LDN (30/11/2026): no address to give; Ryubing goes to LDN mode for public games for this
            # session only, and the game is joined from the game's own local wireless menu (ryubing_ldn.py).
            from .ryubing_ldn import prepare as ldn_prepare
            if not ldn_prepare(self.home,args,self.db.path.parent/'netplay-data'):
                raise ValueError('Configuration de Ryubing introuvable : lancer Ryubing une fois sur cette console')
            self._ryubing_restore_after(str(row.get('path') or ''))
            return {'ok':True,'appId':int(row['app_id']),'adapter':adapter,'name':lobby['name'],
                    'hint':'Dans le jeu, ouvrir le mode sans fil local : la partie de Ryubing y apparaît'}
        nick=steam_persona_name(self.home)[:48] or 'ROMDeck'
        host,port=lobby['_host'],lobby['_port']
        if adapter=='eden':
            from .controllers import eden_room_prefill
            if not eden_room_prefill(self.home,host,port,nick):
                raise ValueError('Configuration d’Eden introuvable : lancer Eden une fois sur cette console')
        if adapter=='ppsspp':
            from .ppsspp_adhoc import prepare
            if not prepare(self.home,args,host,False,self.db.path.parent/'netplay-data'):
                raise ValueError('Configuration de PPSSPP introuvable : lancer PPSSPP une fois sur cette console')
        user_dir=''
        if adapter=='dolphin-emu':
            # Same window as a DeckLink join: this game's pads as the session's, the session filled in.
            from .controllers import dolphin_netplay_session
            user_dir=str(dolphin_netplay_session(self.db,str(row['id']),self.home,str(_executable or ''),args))
        write_request(self.db.path.parent,str(row['id']),'join',host,port,adapter=adapter,public=True,
                      local_players=prepared_players(self.db,str(row['id'])),nick=nick,user_dir=user_dir,
                      mitm_session=lobby.get('_session','') if adapter=='retroarch' else '',
                      host_code=lobby.get('_code','') if adapter=='dolphin-emu' else '')
        if adapter=='eden': self._eden_auto_join(str(row['id']),'eden')
        if adapter=='dolphin-emu': self._dolphin_auto(str(row['id']),'join')
        if adapter=='ppsspp': self._ppsspp_restore_after(str(row.get('path') or ''))
        if adapter=='retroarch': self._watch_netplay_guest(str(row['id']))
        return {'ok':True,'appId':int(row['app_id']),'adapter':adapter,'name':lobby['name']}

    JOIN_CORE_WAIT_SECONDS = 120

    def _join_with_host_core(self,request,result):
        """Ergonomics D3 (24/11/2026): « l'utilisateur ne devrait pas avoir à choisir un cœur pour jouer à deux ».
        When the host plays with another RetroArch core, « Rejoindre » installs that core from GameSourceHub (same checked
        archive, fingerprint and destination as the Systems tab: the press on « Rejoindre » is the consent, as GameDeck
        installs the Proton a game needs), takes it for this game only, and joins again; the join says so in one line.
        A core GameSourceHub does not offer, or a game whose controllers ROMDeck prepared for its current core, is refused
        with the reason, nothing changed."""
        core=str(result.get('needsCore') or ''); rom_id=str(result.get('romId') or '')
        core_id=core[:-len('_libretro')] if core.endswith('_libretro') else core
        rows=self.db.query('SELECT system FROM roms WHERE id=?',(rom_id,))
        if not rows or not re.fullmatch(r'[a-z0-9_]{1,48}',core_id): return result
        system=str(rows[0]['system'])
        def installed():
            return any(item['id']==core_id for item in system_retroarch_options(self.db,system,self.home)['coreOptions'])
        added=False
        if not installed():
            listing=self.core_components(system)
            component=next((item for item in listing.get('items',[]) if item.get('core_id')==core_id),None)
            if not component:
                return {**result,'error':f'Il faut le cœur RetroArch {core_id}, comme chez l’hôte : GameSourceHub ne le propose pas pour cette console'}
            preview=self.core_component_preview(component['id'],system)
            if not preview.get('allowed') or not preview.get('preview_token'):
                reason=' ; '.join(preview.get('blockers') or []) or 'installation refusée'
                return {**result,'error':f'Il faut le cœur RetroArch {core_id}, comme chez l’hôte : {reason}'}
            job=self.core_component_install(component['id'],system,preview['preview_token'])['job_id']
            end=time.monotonic()+self.JOIN_CORE_WAIT_SECONDS; state=''
            while time.monotonic()<end and not self._presence_closing:
                state=str((self.db.query('SELECT state FROM jobs WHERE id=?',(job,)) or [{}])[0].get('state') or '')
                if state in ('complete','failed','cancelled','interrupted'): break
                time.sleep(0.5)
            if state!='complete':
                return {**result,'error':(f'Installation du cœur {core_id} en échec : voir Téléchargements' if state in ('failed','cancelled','interrupted')
                                          else f'Le cœur {core_id} s’installe encore : réessayer « Rejoindre » dans un instant')}
            added=True
        reprepared=0
        try: self.game_retroarch_core_choose(rom_id,core_id)
        except RuntimeError as exc:
            # Controllers prepared for the current core (test console, 24/11/2026: the core was not changed
            # for that reason). For a join only: the preparation is undone, the host's core taken, and the same
            # players prepared again in the same order; on any failure the previous core and preparation come back.
            profile=self.db.query('SELECT players,controller_order_json FROM controller_profiles WHERE rom_id=?',(rom_id,))
            if not profile:
                return {**result,'error':f'Il faut le cœur RetroArch {core_id}, comme chez l’hôte{" (installé)" if added else ""} : {exc}'}
            players=int(profile[0]['players'] or 1)
            try: order=json.loads(profile[0]['controller_order_json'] or '[]')
            except (TypeError,ValueError): order=[]
            previous=game_emulator_options(self.db,rom_id,self.home).get('selectedCore')
            try:
                self.game_controller_rollback(rom_id)
                self.game_retroarch_core_choose(rom_id,core_id)
                prepared=self.game_controller_prepare(rom_id,players,order or None)
                if not prepared.get('ok'):
                    raise RuntimeError(str(prepared.get('reason') or 'préparation refusée'))
                reprepared=players
            except (RuntimeError,ValueError,OSError) as again:
                try:
                    if previous: self.game_retroarch_core_choose(rom_id,str(previous))
                    self.game_controller_prepare(rom_id,players,order or None)
                except (RuntimeError,ValueError,OSError): pass
                return {**result,'error':f'Il faut le cœur RetroArch {core_id}, comme chez l’hôte : la préparation des manettes n’a pas pu être refaite ({again})'}
        except ValueError as exc:
            return {**result,'error':f'Il faut le cœur RetroArch {core_id}, comme chez l’hôte{" (installé)" if added else ""} : {exc}'}
        retry=decklink_join(self.db,request,self.home)
        # 08/12/2026: the core taken, the shortcut may still be missing (decklink_join makes it next): the notice goes on.
        if retry.get('ok') or retry.get('needsShortcut'):
            retry['notice']=(f'Cœur {core_id} installé et pris pour ce jeu, comme chez l’hôte' if added
                             else f'Ce jeu prend le cœur {core_id}, comme chez l’hôte')
            if reprepared: retry['notice']+=f' ; manettes préparées de nouveau pour {reprepared} joueur(s)'
        return retry

    def _watch_netplay_guest(self,rom_id):
        """Ergonomics C6 (netplay_guest_watch): when the host leaves, the guest's RetroArch is closed and the player told."""
        from .netplay_guest_watch import watch_guest
        from .decklink import _public_title
        rows=self.db.query('SELECT * FROM roms WHERE id=?',(rom_id,))
        # the Steam shortcut's name, as DeckLink shows it (test machine, 24/11/2026: « Bubble Bobble (USA) » for « Bubble Bobble »)
        title=_public_title(self.db,rows[0]) if rows else ''
        previous=getattr(self,'_guest_watch_stop',None)
        if previous is not None: previous.set()
        stop=threading.Event(); self._guest_watch_stop=stop
        def notify():
            if self.on_netplay_end:
                self.on_netplay_end({'romId':rom_id,'title':title,'reason':'host-left'})
        def closed_early(connected):
            # 08/12/2026: RetroArch closed about one second after the join, silently; its log is on the game's page.
            if self.on_netplay_end:
                # Console review, 12/12/2026, point 10: a start without a display is said as such on the game's page.
                self.on_netplay_end({'romId':rom_id,'title':title,'reason':'closed-early','connected':bool(connected),
                                     'display':netplay_display_failure(self._netplay_log_path(rom_id))})
        threading.Thread(target=lambda: watch_guest(lambda: stop.is_set() or self._presence_closing,notify,
                                                    closed_early=closed_early),
                         name='romdeck-guest-watch',daemon=True).start()

    EDEN_ROOM_GRACE_SECONDS = 180

    def _eden_room_open(self,row,executable,args,nick,adapter='eden'):
        """Eden's (or Azahar's) room server for this game, kept while the game runs (netplay.EDEN_TRANSPORT,
        netplay.AZAHAR_TRANSPORT)."""
        import subprocess
        from .controllers import eden_room_command, eden_room_prefill, azahar_room_command, azahar_room_prefill, eden_ban_list
        from .netplay import EDEN_PORT, port_listening, switch_title_id
        from .decklink import shortcut_running, process_table
        old=getattr(self,'_eden_room',None)
        if old is not None and old.poll() is None: self._stop_room(old)
        if port_listening(EDEN_PORT,protocol='udp') and self._stop_recorded_room():
            # test machine, 23/11/2026: hosting again within the grace that follows a game's end (and after a plugin reload, when
            # the room is an adopted one) found the port taken by ROMDeck's own previous room.
            for _ in range(20):
                if not port_listening(EDEN_PORT,protocol='udp'): break
                time.sleep(0.25)
        if port_listening(EDEN_PORT,protocol='udp'):
            raise ValueError('Le port 24872 est déjà pris : un salon Eden ou Azahar est peut-être déjà ouvert sur cette console')
        rows=self.db.query('SELECT COALESCE(c.title,r.title) AS title,r.path FROM roms r LEFT JOIN catalog_games c ON c.id=r.catalog_game_id WHERE r.id=?',(str(row['id']),))
        title=str(rows[0]['title']) if rows else ('3DS' if adapter=='azahar' else 'Switch')
        title_id=switch_title_id(rows[0]['path']) if rows else ''
        if adapter=='azahar':
            # The host joins its own room: the dialog's address points at this console (and ROMDeck's shortcut opens it).
            if not azahar_room_prefill(self.home,'127.0.0.1',EDEN_PORT,nick):
                raise ValueError('Configuration d’Azahar introuvable : lancer Azahar une fois sur cette console')
            command=azahar_room_command(executable,args,nick,EDEN_PORT,title)
        else:
            command=eden_room_command(executable,args,nick,EDEN_PORT,title,title_id,
                                      eden_ban_list(self.home,executable,args,self.db.path.parent/'netplay-data'))
        log=self.db.path.parent/'netplay-data'/'eden-room.log';log.parent.mkdir(parents=True,exist_ok=True)
        with open(log,'wb') as out:
            room=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,
                                  cwd=str(self.home),start_new_session=True)
        self._eden_room=room
        # Audit (07/12/2026): the start time recorded with the PID tells this room from a later process
        # that reuses the number; only what this record proves is ever stopped (_recorded_room_pids).
        identity=self._proc_identity(room.pid)
        try: (log.parent/'eden-room.json').write_text(json.dumps({'pid':room.pid,'app_id':int(row['app_id']),
                                                                  **({'start':identity[1]} if identity else {})}),encoding='utf-8')
        except OSError: pass
        # The host joins its own room: the dialog's fields point at this console.
        if adapter=='eden': eden_room_prefill(self.home,'127.0.0.1',EDEN_PORT,nick)
        app_id=int(row['app_id'])
        def supervise():
            seen=False;start=time.monotonic()
            while room.poll() is None and not self._presence_closing:
                time.sleep(5)
                try: running=shortcut_running(self.db,app_id,process_table())
                except Exception: running=True
                if running: seen=True
                elif seen or time.monotonic()-start>self.EDEN_ROOM_GRACE_SECONDS:
                    self._stop_room(room)
                    return
        threading.Thread(target=supervise,name='romdeck-eden-room',daemon=True).start()

    @staticmethod
    def _is_room_server(argv) -> bool:
        """Eden's (« eden --room ») or Azahar's (azahar-room, or « flatpak run --command=azahar-room ») room server."""
        names=[Path(value.decode('utf-8','replace')).name.lower() for value in argv[:2]]
        return bool(((b'azahar-room' in argv or b'--command=azahar-room' in argv) and b'--room-name' in argv)
                    or (any(name.startswith('eden') for name in names) and b'--room' in argv))

    @staticmethod
    def _proc_identity(pid,proc_root=Path('/proc')):
        """(parent PID, start time in clock ticks since boot) of a live process, from /proc/<pid>/stat; None if gone."""
        try:
            raw=(Path(proc_root)/str(int(pid))/'stat').read_text(encoding='utf-8',errors='replace')
            fields=raw[raw.rindex(')')+2:].split()
            return int(fields[1]),int(fields[19])
        except (OSError,ValueError,IndexError,TypeError):
            return None

    # A room server that is not the recorded process's descendant (Flatpak reparents the sandbox when « flatpak run »
    # returns) is ROMDeck's only if it started within this many seconds after the recorded process.
    ROOM_CHILD_WINDOW_SECONDS = 30

    def _recorded_room_main(self,data,proc_root=Path('/proc')):
        """(PID, start time or None) of the room process ROMDeck recorded while it still is that process, else None.
        With a start time (since alpha.453), the PID counts only while its start time is the recorded one: a reused
        number is someone else's. A record from before has none: its PID counts only while it is a room server."""
        try: pid=int(data['pid'])
        except (KeyError,TypeError,ValueError): return None
        start=data.get('start')
        if isinstance(start,int) and not isinstance(start,bool):
            identity=self._proc_identity(pid,proc_root)
            return (pid,start) if identity is not None and identity[1]==start else None
        return (pid,None) if pid in self._room_server_pids(proc_root) else None

    def _recorded_room_pids(self,data,proc_root=Path('/proc')) -> list[int]:
        """Audit (07/12/2026): the room server processes ROMDeck itself opened, from its record (eden-room.json),
        never a room server the player or another tool opened: the recorded process (_recorded_room_main), the room
        servers below it, and those started just after it (Flatpak's sandbox, reparented once « flatpak run » ends)."""
        main=self._recorded_room_main(data,proc_root) if isinstance(data,dict) else None
        if main is None: return []
        pid,start=main
        try: ticks=os.sysconf('SC_CLK_TCK')
        except (OSError,ValueError,AttributeError): ticks=100
        found=[pid]
        for other in self._room_server_pids(proc_root):
            if other==pid: continue
            identity=self._proc_identity(other,proc_root)
            if identity is None: continue
            if start is not None and 0<=identity[1]-start<=self.ROOM_CHILD_WINDOW_SECONDS*ticks:
                found.append(other);continue
            seen=set();current=identity[0]
            while current>1 and current not in seen and len(seen)<64:
                if current==pid:
                    if start is None or identity[1]>=start: found.append(other)
                    break
                seen.add(current)
                parent=self._proc_identity(current,proc_root)
                if parent is None: break
                current=parent[0]
        return found

    def _stop_room_pids(self,pids,proc_root=Path('/proc')) -> bool:
        """SIGTERM to each (PID, start time) still the same process; True if one was signalled."""
        stopped=False
        for pid,start in pids:
            identity=self._proc_identity(pid,proc_root)
            if start is not None and (identity is None or identity[1]!=start): continue
            try: os.kill(pid,15);stopped=True
            except OSError: pass
        return stopped

    def _recorded_room_targets(self,data,proc_root=Path('/proc')):
        targets=[]
        for pid in self._recorded_room_pids(data,proc_root):
            identity=self._proc_identity(pid,proc_root)
            targets.append((pid,identity[1] if identity else None))
        return targets

    def _room_record(self):
        record=self.db.path.parent/'netplay-data'/'eden-room.json'
        try: data=json.loads(record.read_text(encoding='utf-8'))
        except (OSError,ValueError): data=None
        return record,(data if isinstance(data,dict) else None)

    @staticmethod
    def _room_server_pids(proc_root=Path('/proc')):
        """Room servers ROMDeck may stop: Eden's (« eden --room ») and Azahar's (azahar-room, in its Flatpak sandbox,
        where stopping « flatpak run » alone may leave the server running)."""
        found=[]
        try: entries=list(Path(proc_root).iterdir())
        except OSError: return found
        for entry in entries:
            if not entry.name.isdigit(): continue
            try: argv=(entry/'cmdline').read_bytes().split(b'\0')
            except OSError: continue
            if Service._is_room_server(argv): found.append(int(entry.name))
        return found

    def _stop_room(self,room):
        # Taken before the stop: once « flatpak run » ends, its sandbox is no longer below it.
        record,data=self._room_record()
        ours=self._recorded_room_targets(data) if data and data.get('pid')==getattr(room,'pid',None) else []
        try: room.terminate()
        except Exception: pass
        try: room.wait(5)
        except Exception:
            try: room.kill()
            except Exception: pass
        # Audit (07/12/2026): only what the record proves is ROMDeck's, never another room server.
        self._stop_room_pids([(pid,start) for pid,start in ours if pid!=getattr(room,'pid',None)])
        if ours: record.unlink(missing_ok=True)

    EDEN_JOIN_TIMEOUT_SECONDS = 240

    def _eden_auto_join(self,rom_id,adapter='eden'):
        """Join the Eden room with the controller alone: once the game runs, ROMDeck presses the
        « Direct Connect to Room » keys in this game's Eden windows only (eden_join, test machine 22/11/2026)."""
        self._watch_room_restore()
        rows=self.db.query('SELECT path FROM roms WHERE id=?',(str(rom_id),))
        if not rows: return
        path=str(rows[0]['path'])
        log_path=self.db.path.parent/'netplay-data'/'eden-join.log'
        def note(message):
            try:
                log_path.parent.mkdir(parents=True,exist_ok=True)
                with open(log_path,'a',encoding='utf-8') as out:
                    out.write(time.strftime('%Y-%m-%dT%H:%M:%S ')+str(message)+'\n')
            except OSError: pass
        def run():
            from .eden_join import join_room, watch_room_messages
            try: state=join_room(path,kind=adapter,timeout=self.EDEN_JOIN_TIMEOUT_SECONDS,log=note)
            except Exception as error:
                note(f'Eden : jonction interrompue ({type(error).__name__})');state='failed'
            self.eden_join_state={'romId':str(rom_id),'state':state,'at':time.time()}
            # test console, 22/11/2026: when the host left, « Connection to room lost » stayed over the game.
            if state=='joined':
                try: watch_room_messages(path,kind=adapter,log=note)
                except Exception: pass
        self.eden_join_state={'romId':str(rom_id),'state':'waiting','at':time.time()}
        threading.Thread(target=run,name='romdeck-eden-join',daemon=True).start()

    def _stop_recorded_room(self,proc_root=Path('/proc')):
        """Stop the room server ROMDeck itself opened (eden-room.json), never one opened by hand; True if one was."""
        record,data=self._room_record()
        ours=self._recorded_room_targets(data,proc_root) if data else []
        if not ours: return False
        stopped=self._stop_room_pids(ours,proc_root)
        if stopped: record.unlink(missing_ok=True)
        return stopped

    def _adopt_eden_room(self):
        """Stop the room server ROMDeck opened once its game no longer runs, across plugin reloads."""
        from .decklink import shortcut_running, process_table
        record,data=self._room_record()
        try: pid=int(data['pid']);app_id=int(data['app_id'])
        except (KeyError,ValueError,TypeError): return
        def ours():
            return self._recorded_room_main(data) is not None
        if not ours():
            record.unlink(missing_ok=True);return
        def watch():
            start=time.monotonic()
            while ours() and not self._presence_closing:
                try: running=shortcut_running(self.db,app_id,process_table())
                except Exception: running=True
                if not running and time.monotonic()-start>=self.EDEN_ROOM_ADOPT_GRACE_SECONDS:
                    # Only the processes the record proves are ROMDeck's (audit), never another room server.
                    self._stop_room_pids(self._recorded_room_targets(data))
                    record.unlink(missing_ok=True);return
                if running: start=time.monotonic()
                time.sleep(5)
            # the room is gone (stopped elsewhere): its record is stale
            if not ours(): record.unlink(missing_ok=True)
        threading.Thread(target=watch,name='romdeck-eden-room-adopted',daemon=True).start()

    EDEN_ROOM_ADOPT_GRACE_SECONDS = 30

    ROOM_RESTORE_POLL_SECONDS = 5
    ROOM_RESTORE_WAIT_SECONDS = 15*60

    def _room_emulator_running(self,proc_root=Path('/proc')) -> bool:
        """An Eden or Azahar process that is not a room server (the server has no qt-config of its own to rewrite)."""
        from .eden_join import PROFILES
        try: entries=list(Path(proc_root).iterdir())
        except OSError: return True
        for entry in entries:
            if not entry.name.isdigit(): continue
            try: parts=[part.decode('utf-8','replace') for part in (entry/'cmdline').read_bytes().split(b'\0') if part]
            except OSError: continue
            if not parts or '--room' in parts or '--room-name' in parts: continue
            names=[Path(value).name.lower() for value in parts[:3]]
            if any(profile['process'](name) for profile in PROFILES.values() for name in names): return True
        return False

    def _watch_room_restore(self,wait_seconds=None):
        """test console, 23/11/2026: put the player's own Eden / Azahar room fields back once the emulator is closed
        (controllers.restore_room_fields). One watcher at a time; `wait_seconds` is how long a game that has not started
        yet is waited for (at startup: a few seconds, since no launch is pending)."""
        from .controllers import restore_room_fields, room_fields_pending
        try:
            if not room_fields_pending(self.home): return
        except OSError: return
        wait=self.ROOM_RESTORE_WAIT_SECONDS if wait_seconds is None else float(wait_seconds)
        with self._room_restore_lock:
            # a new session while a watcher runs: it waits for this game too
            self._room_restore_until=max(self._room_restore_until,time.monotonic()+wait)
            if wait_seconds is None: self._room_restore_seen=False
            if self._room_restore_active: return
            self._room_restore_active=True;self._room_restore_seen=False
        def run():
            try:
                idle=0
                while not self._presence_closing:
                    if self._room_emulator_running(): self._room_restore_seen=True;idle=0
                    else: idle+=1
                    if ((self._room_restore_seen and idle>=2)
                            or (not self._room_restore_seen and time.monotonic()>=self._room_restore_until)):
                        try: restore_room_fields(self.home)
                        except OSError: pass
                        return
                    time.sleep(self.ROOM_RESTORE_POLL_SECONDS)
            finally:
                with self._room_restore_lock: self._room_restore_active=False
        threading.Thread(target=run,name='romdeck-room-restore',daemon=True).start()

    def dolphin_netplay_open(self,rom_id,nick=''):
        """Open Dolphin's own window for this game, netplay settings filled in (netplay.WINDOW_ADAPTERS)."""
        from .netplay import WINDOW_ADAPTERS, steam_persona_name, write_request
        from .emulators import _adapter_id
        rows=self.db.query('''SELECT r.id,r.present,COALESCE(ge.executable,e.executable) AS executable,
          COALESCE(ge.args_json,e.args_json) AS args_json,s.app_id FROM roms r
          LEFT JOIN game_emulator_choices ge ON ge.rom_id=r.id LEFT JOIN emulator_choices e ON e.system=r.system
          LEFT JOIN steam_shortcuts s ON s.rom_id=r.id WHERE r.id=?''',(str(rom_id),))
        if not rows: raise ValueError('ROM inconnue')
        row=rows[0]
        try: args=json.loads(row.get('args_json') or '[]')
        except (TypeError,ValueError): args=[]
        executable=str(row.get('executable') or '')
        if not executable or _adapter_id(executable,args)!='dolphin-emu':
            raise ValueError('Ce jeu ne se lance pas avec Dolphin')
        if not row.get('present'): raise ValueError('Fichier du jeu absent')
        if row.get('app_id') is None: raise ValueError('Créer d’abord le raccourci Steam de ce jeu')
        from .controllers import dolphin_netplay_session
        session=dolphin_netplay_session(self.db,str(row['id']),self.home,executable,args)
        write_request(self.db.path.parent,str(row['id']),'host',port=WINDOW_ADAPTERS['dolphin-emu'],adapter='dolphin-emu',
                      nick=str(nick or '')[:48] or steam_persona_name(self.home)[:48] or 'ROMDeck',user_dir=str(session),
                      local_players=prepared_players(self.db,str(row['id'])))
        # The player hosts from Dolphin's window, a minute or more after it opens: announced once Dolphin listens.
        self._watch_hosted_session(str(row['id']),WINDOW_ADAPTERS['dolphin-emu'],'udp',self.DOLPHIN_HOST_WATCH_SECONDS)
        # ROMDeck opens the room itself, with the controller alone (23/11/2026; dolphin_ui).
        self._dolphin_auto(str(row['id']),'host')
        return {'ok':True,'appId':int(row['app_id'])}

    def _dolphin_session_dir(self,rom_id):
        return str((self.db.path.parent/'netplay-data'/str(rom_id)/'dolphin').resolve())

    def _dolphin_log(self,message):
        log_path=self.db.path.parent/'netplay-data'/'dolphin-netplay.log'
        try:
            log_path.parent.mkdir(parents=True,exist_ok=True)
            with open(log_path,'a',encoding='utf-8') as out: out.write(time.strftime('%Y-%m-%dT%H:%M:%S ')+str(message)+'\n')
        except OSError: pass

    def _dolphin_auto(self,rom_id,action):
        """Host or join Dolphin's NetPlay room for the player, once Dolphin's window is there (dolphin_ui)."""
        from .dolphin_ui import drive
        def run():
            try: state=drive(self._dolphin_session_dir(rom_id),action,log=self._dolphin_log)
            except Exception as error:
                self._dolphin_log(f'Dolphin : NetPlay interrompu ({type(error).__name__})');state='failed'
            self.dolphin_netplay_state={'romId':str(rom_id),'action':action,'state':state,'at':time.time()}
        self.dolphin_netplay_state={'romId':str(rom_id),'action':action,'state':'waiting','at':time.time()}
        threading.Thread(target=run,name='romdeck-dolphin-netplay',daemon=True).start()

    def dolphin_netplay_start(self,rom_id):
        """« Start » in the room for the host, from ROMDeck's page or its quick access panel."""
        from .dolphin_ui import drive
        state=drive(self._dolphin_session_dir(str(rom_id)),'start',timeout=6,log=self._dolphin_log)
        return {'ok':state=='started','state':state}

    HOSTED_WATCH_SECONDS = 90
    DOLPHIN_HOST_WATCH_SECONDS = 900

    def _watch_hosted_session(self,rom_id,port,protocol,seconds=None):
        """test machine, 21/11/2026: presence events are never sent on a timer, so a room that starts
        listening a few seconds after the launch was never announced to DeckLink. For at most 90 s
        after « Host », one event is sent once the emulator really listens."""
        from .netplay import port_listening, read_session
        def watch():
            end=time.monotonic()+(seconds or self.HOSTED_WATCH_SECONDS)
            while time.monotonic()<end and not self._presence_closing:
                record=read_session(self.db.path.parent)
                if (record and record.get('rom_id')==rom_id and (port is None or port_listening(port,protocol=protocol))
                        and self._announce_hosted()):
                    return
                time.sleep(1)
        threading.Thread(target=watch,name='romdeck-hosted-watch',daemon=True).start()
    def decklink_invite_readiness(self,rom_id):
        return decklink_invite_readiness(self.db,rom_id,self.settings.data['bios_roots'],self.home)

    def game_hash(self,rom_id):
        result=self.db.query('SELECT path FROM roms WHERE id=?',(rom_id,))
        if not result: raise ValueError('Unknown ROM')
        return {'sha256':sha256_file(Path(result[0]['path']))}

    def game_hash_start(self,rom_id):
        """Verify a game's SHA-256 as a cancellable task with progress (audit U-05).

        The synchronous check held the whole page for the 30-60 s of an 8 GB disc. The
        recorded fingerprint is compared, never rewritten: a mismatch is only reported.
        """
        rows=self.db.query('SELECT path,sha256,title FROM roms WHERE id=?',(rom_id,))
        if not rows: raise ValueError('ROM inconnue')
        path=Path(rows[0]['path']);recorded=str(rows[0]['sha256'] or '').lower()
        if not path.is_file() or path.is_symlink(): raise ValueError('Le fichier du jeu est absent')
        def worker(cancel,progress):
            total=max(1,path.stat().st_size);done=0;digest=hashlib.sha256()
            with path.open('rb') as stream:
                while chunk:=stream.read(2*1024*1024):
                    if cancel.is_set(): raise InterruptedError('Vérification annulée')
                    digest.update(chunk);done+=len(chunk)
                    progress(done*100/total,'verify',done*100/total,f'{done//(1024*1024)} / {total//(1024*1024)} Mio')
            value=digest.hexdigest()
            state='match' if value==recorded else ('mismatch' if len(recorded)==64 else 'unrecorded')
            detail={'match':'SHA-256 identique à l’empreinte enregistrée','mismatch':'SHA-256 différente de l’empreinte enregistrée : le fichier a changé',
                    'unrecorded':'Aucune empreinte complète enregistrée pour comparer'}[state]
            progress(100,'verify',100,detail)
            return {'sha256':value,'state':state,'rom_id':rom_id,'detail':detail}
        return {'job_id':self.jobs.submit('game-verify',worker,{'version':1,'rom_id':rom_id})}

    def library_verify_start(self):
        """Audit F-04: re-hash every present game installed by ROMDeck that has a full
        SHA-256 on record, as one cancellable task. Nothing is rewritten, moved or deleted:
        files that changed or disappeared are only listed (after a disk move, a bad SD card…)."""
        if any(job.get('kind')=='library-verify' and job.get('state') in ('queued','running') for job in self.db.jobs()):
            raise ValueError('Une vérification de la bibliothèque est déjà en cours')
        rows=self.db.query("""SELECT r.id,r.path,r.sha256,r.size,COALESCE(NULLIF(c.title,''),r.title) AS title
          FROM roms r LEFT JOIN catalog_games c ON c.id=r.catalog_game_id
          WHERE r.managed_file=1 AND r.present=1 AND r.excluded_at=0 AND length(COALESCE(r.sha256,''))=64
          ORDER BY r.title COLLATE NOCASE""")
        if not rows: raise ValueError('Aucun jeu installé par ROMDeck avec une empreinte enregistrée')
        def worker(cancel,progress):
            total=max(1,sum(int(row['size'] or 0) for row in rows));done=0
            report={'checked':0,'match':0,'mismatch':[],'missing':[],'total':len(rows)}
            for index,row in enumerate(rows):
                path=Path(row['path'])
                if not path.is_file() or path.is_symlink():
                    report['missing'].append({'rom_id':row['id'],'title':row['title']});done+=int(row['size'] or 0);continue
                digest=hashlib.sha256()
                with path.open('rb') as stream:
                    while chunk:=stream.read(2*1024*1024):
                        if cancel.is_set(): raise InterruptedError('Vérification annulée')
                        digest.update(chunk);done+=len(chunk)
                        progress(min(99,done*100/total),'verify',min(99,done*100/total),
                                 f'{index+1} / {len(rows)} · {str(row["title"])[:60]}')
                report['checked']+=1
                if digest.hexdigest()==str(row['sha256']).lower(): report['match']+=1
                else: report['mismatch'].append({'rom_id':row['id'],'title':row['title']})
            detail=f"{report['match']} / {report['total']} jeux identiques · {len(report['mismatch'])} modifiés · {len(report['missing'])} absents"
            progress(100,'verify',100,detail)
            report['mismatch']=report['mismatch'][:50];report['missing']=report['missing'][:50]
            return {**report,'detail':detail}
        return {'job_id':self.jobs.submit('library-verify',worker,{'version':1})}

    def game_pin_source(self,rom_id,source_id):
        source_id=str(source_id or '').strip()
        if len(source_id)>100: raise ValueError('Invalid source')
        rows=self.db.query('SELECT preferred_source_id FROM roms WHERE id=?',(rom_id,))
        if not rows:
            raise ValueError('Unknown ROM')
        # Updates are accepted only from the pinned source: a typo pinned there blocked
        # them silently (test machine, 16/11/2026, `source:does-not-exist` was accepted).
        if (source_id and source_id!=(rows[0]['preferred_source_id'] or '')
                and not re.fullmatch(r'source:[0-9a-f]{16,64}',source_id)):
            raise ValueError('Identifiant de source invalide : laisser vide ou saisir un identifiant GameSourceHub « source:… » affiché sur une release')
        self.db.execute('UPDATE roms SET preferred_source_id=? WHERE id=?',(source_id,rom_id))
        return {'rom_id':rom_id,'preferred_source_id':source_id}

    def bios_check(self,system):
        from .system_asset_adapters import emulator_placed_rows
        self._collect_bios(force=True)
        rows=emulator_placed_rows(self.home,system,bios_check(self.settings.data['bios_roots'],system))
        # 25/12/2026: which games wait for a missing file, and where a file ROMDeck copied came from.
        games=[];count=0
        try:
            count=int(self.db.query('SELECT COUNT(*) AS n FROM roms WHERE system=? AND present=1',(system,))[0]['n'])
            games=[str(row['title'] or '')[:80] for row in self.db.query(
                'SELECT title FROM roms WHERE system=? AND present=1 ORDER BY title LIMIT 5',(system,))]
        except Exception:
            pass
        collected=getattr(self,'_bios_collected',{})
        for row in rows:
            if row.get('needed') and count:
                row['game_count']=count;row['games']=games
            origin=collected.get((system,str(row.get('filename') or '').lower()))
            if origin and row.get('found'): row['collected_from']=origin
        return rows

    BIOS_RECHECK_SECONDS=60

    def _bios_locations(self):
        from .bios import search_locations
        return search_locations(self.home,self.settings.data['rom_roots'],self.settings.data['bios_roots'])

    def _collect_bios(self,force=False):
        """25/12/2026: the BIOS the player already has elsewhere (Downloads, ROM folders, memory card, EmuDeck/RetroDECK
        or another emulator's folder, zip archives) is copied into the BIOS folder under its expected name, and a dump
        named otherwise or kept in a sub-folder is linked where the emulators read it. Done again only when one of the
        searched folders changed; never downloads anything."""
        from .bios import collect_elsewhere, link_recognised, location_signature
        lock=self.__dict__.setdefault('_bios_collect_lock',threading.Lock())
        if not lock.acquire(blocking=force): return []
        try:
            try: signature=location_signature(self._bios_locations())
            except OSError: signature=None
            if not force and signature is not None and signature==getattr(self,'_bios_signature',None): return []
            placed=[]
            try: placed=collect_elsewhere(self.settings.data['bios_roots'],self.home,self.settings.data['rom_roots'])
            except OSError: pass
            try: link_recognised(self.settings.data['bios_roots'])
            except OSError: pass
            collected=self.__dict__.setdefault('_bios_collected',{})
            for item in placed: collected[(item['system'],item['filename'].lower())]=item['from']
            # Read again after the copies: the BIOS folder itself changed.
            try: self._bios_signature=location_signature(self._bios_locations())
            except OSError: self._bios_signature=None
            return placed
        finally:
            lock.release()

    def _maybe_collect_bios(self):
        """At most once a minute, off the request thread: look again when a searched folder changed."""
        now=time.monotonic()
        if now-getattr(self,'_bios_recheck_at',-1e9)<self.BIOS_RECHECK_SECONDS: return
        self._bios_recheck_at=now
        try: self.rpc_pool.submit(self._collect_bios)
        except RuntimeError: pass

    def diagnosis(self): return create_bundle(self.db,self.settings.data,self.base/'diagnostics',self.home)
    def game_diagnosis(self,rom_id,controller_count=0):
        return export_game_diagnostic(self.db,rom_id,self.settings.data['bios_roots'],
                                      self.base,controller_count)

    LAUNCH_OUTPUT_LINES=40

    def game_launch_output(self,rom_id):
        """The end of what the emulator wrote at this game's last launch (launcher.keep_output_tail), shown on the game
        page only: it stays on the console and is never exported (01/12/2026: openMSX's « /share » was found there)."""
        import re as _re
        if not self.db.query('SELECT 1 FROM roms WHERE id=?',(str(rom_id),)):
            raise ValueError('ROM inconnue')
        path=self.base/'launch-logs'/f'{rom_id}.log'
        if path.parent!=self.base/'launch-logs' or path.is_symlink() or not path.is_file():
            return {'rom_id':rom_id,'available':False,'lines':[],'truncated':False,'modified':0}
        size=path.stat().st_size
        with path.open('rb') as stream:
            stream.seek(max(0,size-32768))
            data=stream.read(32768)
        text=_re.sub(r'\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07','',data.decode('utf-8','replace')).replace('\r\n','\n')
        rows=[row.split('\r')[-1].rstrip() for row in text.split('\n')]
        # Steam's 32-bit overlay is refused by every 64-bit emulator at each launch (« wrong ELF class … ignored »):
        # harmless, and it looked like the cause on the game page (test machine, 01/12/2026).
        rows=[row for row in rows if not ('gameoverlayrenderer.so' in row and 'LD_PRELOAD' in row and 'ignored' in row)]
        rows=[row if len(row)<=300 else row[:299]+'…' for row in rows if row.strip()]
        if size>32768 and rows: rows=rows[1:]   # the first row read is cut
        lines=rows[-self.LAUNCH_OUTPUT_LINES:]
        modified=int(path.stat().st_mtime)
        netplay=self._netplay_guest_log(rom_id,path.stat().st_mtime)
        if netplay: lines=[*lines,self.NETPLAY_LOG_HEADER,*netplay]
        # 30/12/2026 (field report): a crash (SIGSEGV) was nowhere in this view; how the launch ended comes last.
        ended=self._launch_end(rom_id,path.stat().st_mtime)
        if ended: lines=[*lines,ended['line']]
        return {'rom_id':rom_id,'available':True,'lines':lines,
                'truncated':len(rows)>self.LAUNCH_OUTPUT_LINES or size>32768,'modified':modified,
                **({'exit':ended['exit']} if ended else {})}

    def _launch_end(self,rom_id,log_time):
        """How the launch of this log ended (launch_exits), when its record belongs to that launch."""
        from .launch_exits import crash_summary,crashed,describe,last_exit
        record=last_exit(self.base,str(rom_id))
        if not record: return None
        try: at=float(record.get('at') or 0)
        except (TypeError,ValueError): return None
        # The log is written at the end of the output, the record when the emulator ends: a few seconds apart at most.
        if abs(at-float(log_time))>600: return None
        return {'line':describe(record),'exit':{**crash_summary(record),'crashed':crashed(record),
                                                 'stopped':bool(record.get('stopped'))}}

    NETPLAY_LOG_HEADER='--- RetroArch --verbose (netplay) ---'
    NETPLAY_LOG_LINES=30

    def _netplay_guest_log(self,rom_id,launch_time):
        """RetroArch's own log of this game's last netplay join (launcher: --verbose --log-file), when it belongs to the
        last launch: its [Netplay] lines and its last lines. two test consoles, 08/12/2026: the guest closed one second
        after its start and its plain output said nothing."""
        import re as _re
        folder=self.base/'launch-logs'/'netplay'
        path=self._netplay_log_path(rom_id)
        try:
            if folder.is_symlink() or path.is_symlink() or not path.is_file(): return []
            stat=path.stat()
            # emptied by the launcher at each join, before the emulator starts: older than that launch, it is another one's
            if stat.st_mtime<launch_time-600 or stat.st_size==0: return []
            with path.open('rb') as stream:
                stream.seek(max(0,stat.st_size-65536)); data=stream.read(65536)
        except OSError:
            return []
        text=_re.sub(r'\x1b\[[0-9;?]*[A-Za-z]','',data.decode('utf-8','replace')).replace('\r\n','\n')
        rows=[row.rstrip() for row in text.split('\n') if row.strip()]
        if stat.st_size>65536 and rows: rows=rows[1:]
        rows=[row if len(row)<=300 else row[:299]+'…' for row in rows]
        last=set(range(max(0,len(rows)-12),len(rows)))
        kept=[row for index,row in enumerate(rows) if index in last or '[Netplay]' in row or '[ERROR]' in row or '[WARN]' in row]
        return kept[-self.NETPLAY_LOG_LINES:]

    def _netplay_log_path(self,rom_id):
        """This game's last network session log (netplay_log: one file per session, host or guest), else the single
        file of the earlier versions."""
        from .netplay_log import latest_session_log
        folder=self.base/'launch-logs'/'netplay'
        latest=latest_session_log(folder,str(rom_id))
        return latest[1] if latest else folder/f'{rom_id}.log'

    def netplay_session_log(self,rom_id=''):
        """Read only: the last RetroArch network session of this game (of any game when ``rom_id`` is empty): which
        player this console was, the session's events and its relevant lines, addresses and session keys hidden.
        two test consoles, 22/12/2026: nobody could tell which console was player 1 and which player 2."""
        import re as _re
        from .netplay_log import read_session_log
        rom_id=str(rom_id or '')
        if rom_id and (not _re.fullmatch(r'[0-9a-f]{32}',rom_id) or not self.db.query('SELECT 1 FROM roms WHERE id=?',(rom_id,))):
            raise ValueError('ROM inconnue')
        folder=self.base/'launch-logs'/'netplay'
        if folder.parent.is_symlink():
            return read_session_log(self.base/'launch-logs'/'.absent',rom_id)
        return read_session_log(folder,rom_id)


PREREQUISITE_CHECKS=('emulator','emulator_setup','bios','switch-firmware','vita-firmware','atarist-tos','amiga-ipf','proton')


def prerequisite_rows(checks):
    """The Steam page's prerequisites from the readiness checks: label and ready / present (not certified) / missing."""
    def state(item):
        status=item.get('status')
        if status=='ready': return 'ready' if item.get('verified') is not False else 'present'
        if status=='not_required': return 'not_required'
        return 'missing'
    return [{'label':str(item.get('label') or '')[:60],'state':state(item),'detail':str(item.get('detail') or '')[:200]}
            for item in checks or [] if isinstance(item,dict) and item.get('id') in PREREQUISITE_CHECKS and item.get('label')][:8]


def page_description(text,limit=1400):
    """27/11/2026: the Steam page cut the description in the middle of a word (« which flies out horiz »). The whole
    text up to ``limit``, else cut after the last full word with an ellipsis; the page clamps it to a few lines."""
    text=re.sub(r'\s+',' ',str(text or '')).strip()
    if len(text)<=limit: return text
    cut=text[:limit]
    space=cut.rfind(' ')
    return (cut[:space] if space>limit//2 else cut).rstrip(' ,;:.')+'…'


SWITCH_NEEDS_RESTORE=('Restaurer d’abord la configuration manettes avant de changer d’émulateur',
                      'Restaurer d’abord la configuration manettes avant de changer de core')


def _switch_with_restore(service,rom_id,choose):
    """30/12/2026 (field report: from a crash under RetroArch to Gopher64, « Restaurer la configuration précédente »
    had to be found first). The controller profile ROMDeck prepared for this game is its own: it is restored here, then
    the emulator changes. A file the player changed since is never overwritten: that refusal is said."""
    try:
        return choose()
    except RuntimeError as error:
        if str(error) not in SWITCH_NEEDS_RESTORE: raise
    service._restore_own_controller_profile(rom_id)
    return choose()
