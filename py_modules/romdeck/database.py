"""SQLite storage with WAL, no destructive reconciliation, transaction boundaries."""
from __future__ import annotations
from contextlib import contextmanager
from pathlib import Path
import json
import os
import re
import shutil
import sqlite3
import threading
import time

from .discs import playlist_for
import uuid

_SWITCH_TITLE_ID = re.compile(r'\b0100[0-9A-Fa-f]{9}([0-9A-Fa-f]{3})\b')


def _switch_supplement_path(path) -> int:
    """Same rule as scanner.switch_supplement, on the file name of a stored path."""
    match = _SWITCH_TITLE_ID.search(os.path.basename(str(path or '')))
    return int(bool(match and match.group(1) != '000'))


SCHEMA_VERSION = 24

class Database:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(str(self.path), timeout=30, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA busy_timeout=10000")
        # Disc images covered by their game's `.m3u` are listed once, as the playlist.
        self.conn.create_function("romdeck_playlist_for", 1, playlist_for, deterministic=True)
        # A Switch update or DLC recorded before alpha.298 stays in the database but is not listed as a game (test console, 22/11/2026).
        self.conn.create_function("romdeck_switch_supplement", 1, _switch_supplement_path, deterministic=True)
        try:
            self.migrate()
            self._ensure_indexes()
        except BaseException:
            self.conn.close()
            raise

    # Roadmap P4 « 20 000 à 100 000 entrées » (25/11/2026): the library page sorted every row each time
    # (`present DESC, title COLLATE NOCASE` had no index), 139 ms for the first page and 866 ms
    # 500 pages down with 100 000 games on the ARM test machine; with this index 5 ms and 181 ms. An index
    # changes no data: it is created at opening, without a schema version (still 22) or a backup.
    _INDEXES = (('roms', {'present', 'title'},
                 'CREATE INDEX IF NOT EXISTS idx_roms_order ON roms(present DESC, title COLLATE NOCASE)'),)

    def _ensure_indexes(self):
        with self.transaction() as db:
            for table, columns, statement in self._INDEXES:
                # Only on a table that has the columns (a reduced copy kept by an old test or tool may not).
                if columns <= {row[1] for row in db.execute(f'PRAGMA table_info({table})')}:
                    db.execute(statement)

    @contextmanager
    def transaction(self):
        with self.lock:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                yield self.conn
                self.conn.commit()
            except BaseException:
                self.conn.rollback()
                raise

    def migrate(self):
        version = self.conn.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise RuntimeError("Database schema newer than this ROMDeck build")
        if version == 0:
            existing = self.conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
            if existing:
                raise RuntimeError('Pre-existing unversioned database detected; keep the old ROMDeck runtime and use a fresh directory')
        if version == SCHEMA_VERSION:
            return
        if version == 1:
            backup=self.path.with_suffix('.backup-v1.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('''CREATE TABLE IF NOT EXISTS steam_shortcuts (
                  rom_id TEXT PRIMARY KEY, app_id INTEGER NOT NULL,
                  ownership TEXT NOT NULL CHECK(ownership IN ('managed','linked')),
                  payload_sha256 TEXT NOT NULL, updated_at REAL NOT NULL
                )''')
                db.execute('CREATE INDEX IF NOT EXISTS idx_steam_shortcuts_app ON steam_shortcuts(app_id)')
                db.execute('PRAGMA user_version=2')
            version=2
        if version == 2:
            backup=self.path.with_suffix('.backup-v2.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute("ALTER TABLE roms ADD COLUMN catalog_game_id TEXT NOT NULL DEFAULT ''")
                db.execute('CREATE INDEX IF NOT EXISTS idx_roms_catalog_game ON roms(catalog_game_id)')
                db.execute('PRAGMA user_version=3')
            version=3
        if version == 3:
            backup=self.path.with_suffix('.backup-v3.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('''CREATE TABLE IF NOT EXISTS controller_profiles (
                  rom_id TEXT PRIMARY KEY, adapter TEXT NOT NULL,
                  adapter_version TEXT NOT NULL, players INTEGER NOT NULL,
                  target_path TEXT NOT NULL, backup_path TEXT NOT NULL DEFAULT '',
                  before_sha256 TEXT NOT NULL DEFAULT '', after_sha256 TEXT NOT NULL,
                  launch_args_json TEXT NOT NULL DEFAULT '[]', updated_at REAL NOT NULL
                )''')
                db.execute('PRAGMA user_version=4')
            version=4
        if version == 4:
            backup=self.path.with_suffix('.backup-v4.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('ALTER TABLE roms ADD COLUMN managed_file INTEGER NOT NULL DEFAULT 0')
                db.execute('PRAGMA user_version=5')
            version=5
        if version == 5:
            backup=self.path.with_suffix('.backup-v5.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('''CREATE TABLE IF NOT EXISTS system_assets (
                  requirement_id TEXT PRIMARY KEY, source_id TEXT NOT NULL,
                  system TEXT NOT NULL, emulator TEXT NOT NULL,
                  content_type TEXT NOT NULL, version TEXT NOT NULL DEFAULT '',
                  target_path TEXT NOT NULL, sha256 TEXT NOT NULL,
                  size INTEGER NOT NULL, installed_at REAL NOT NULL
                )''')
                db.execute('CREATE INDEX IF NOT EXISTS idx_system_assets_adapter ON system_assets(system,emulator)')
                db.execute('PRAGMA user_version=6')
            version=6
        if version == 6:
            backup=self.path.with_suffix('.backup-v6.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                jobs=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
                if not jobs:
                    db.execute('''CREATE TABLE jobs (
                      id TEXT PRIMARY KEY, kind TEXT NOT NULL, state TEXT NOT NULL,
                      stage TEXT NOT NULL, progress REAL NOT NULL DEFAULT 0,
                      stage_progress REAL NOT NULL DEFAULT 0,
                      detail TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
                      result_json TEXT NOT NULL DEFAULT '{}', request_json TEXT NOT NULL DEFAULT '{}',
                      created_at REAL NOT NULL, updated_at REAL NOT NULL)''')
                    db.execute('CREATE INDEX IF NOT EXISTS idx_jobs_updated ON jobs(updated_at DESC)')
                elif 'request_json' not in {row[1] for row in db.execute('PRAGMA table_info(jobs)')}:
                    db.execute("ALTER TABLE jobs ADD COLUMN request_json TEXT NOT NULL DEFAULT '{}'")
                db.execute('PRAGMA user_version=7')
            version=7
        if version == 7:
            backup=self.path.with_suffix('.backup-v7.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                profiles=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='controller_profiles'").fetchone()
                if not profiles:
                    db.execute('''CREATE TABLE controller_profiles (
                      rom_id TEXT PRIMARY KEY, adapter TEXT NOT NULL,
                      adapter_version TEXT NOT NULL, players INTEGER NOT NULL,
                      controller_order_json TEXT NOT NULL DEFAULT '[]',
                      target_path TEXT NOT NULL, backup_path TEXT NOT NULL DEFAULT '',
                      before_sha256 TEXT NOT NULL DEFAULT '', after_sha256 TEXT NOT NULL,
                      launch_args_json TEXT NOT NULL DEFAULT '[]', updated_at REAL NOT NULL
                    )''')
                elif 'controller_order_json' not in {row[1] for row in db.execute('PRAGMA table_info(controller_profiles)')}:
                    db.execute("ALTER TABLE controller_profiles ADD COLUMN controller_order_json TEXT NOT NULL DEFAULT '[]'")
                db.execute('PRAGMA user_version=8')
            version=8
        if version == 8:
            backup=self.path.with_suffix('.backup-v8.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                profiles=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='controller_profiles'").fetchone()
                if not profiles:
                    db.execute('''CREATE TABLE controller_profiles (
                      rom_id TEXT PRIMARY KEY, adapter TEXT NOT NULL,
                      adapter_version TEXT NOT NULL, players INTEGER NOT NULL,
                      controller_order_json TEXT NOT NULL DEFAULT '[]',
                      controller_layout TEXT NOT NULL DEFAULT 'standard',
                      target_path TEXT NOT NULL, backup_path TEXT NOT NULL DEFAULT '',
                      before_sha256 TEXT NOT NULL DEFAULT '', after_sha256 TEXT NOT NULL,
                      launch_args_json TEXT NOT NULL DEFAULT '[]', updated_at REAL NOT NULL
                    )''')
                elif 'controller_layout' not in {row[1] for row in db.execute('PRAGMA table_info(controller_profiles)')}:
                    db.execute("ALTER TABLE controller_profiles ADD COLUMN controller_layout TEXT NOT NULL DEFAULT 'standard'")
                db.execute('PRAGMA user_version=9')
            version=9
        if version == 9:
            backup=self.path.with_suffix('.backup-v9.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                roms=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='roms'").fetchone()
                columns={row[1] for row in db.execute('PRAGMA table_info(roms)')} if roms else set()
                if roms and 'installed_version' not in columns:
                    db.execute("ALTER TABLE roms ADD COLUMN installed_version TEXT NOT NULL DEFAULT ''")
                if roms and 'version_source' not in columns:
                    db.execute("ALTER TABLE roms ADD COLUMN version_source TEXT NOT NULL DEFAULT ''")
                db.execute('''CREATE TABLE IF NOT EXISTS game_version_requirements (
                  id TEXT PRIMARY KEY, rom_id TEXT NOT NULL REFERENCES roms(id) ON DELETE CASCADE,
                  kind TEXT NOT NULL CHECK(kind IN ('launcher','mod','patch','online')),
                  component TEXT NOT NULL, required_version TEXT NOT NULL,
                  source TEXT NOT NULL, enforcement TEXT NOT NULL CHECK(enforcement IN ('block','warn')),
                  updated_at REAL NOT NULL
                )''')
                db.execute('CREATE INDEX IF NOT EXISTS idx_game_version_requirements_rom ON game_version_requirements(rom_id)')
                db.execute('PRAGMA user_version=10')
            version=10
        if version == 10:
            backup=self.path.with_suffix('.backup-v10.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                assets=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='system_assets'").fetchone()
                columns={row[1] for row in db.execute('PRAGMA table_info(system_assets)')} if assets else set()
                if assets and 'verified' not in columns:
                    db.execute('ALTER TABLE system_assets ADD COLUMN verified INTEGER NOT NULL DEFAULT 1')
                if assets and 'verification_source' not in columns:
                    db.execute("ALTER TABLE system_assets ADD COLUMN verification_source TEXT NOT NULL DEFAULT 'gamesourcehub-download'")
                db.execute('PRAGMA user_version=11')
            version=11
        if version == 11:
            backup=self.path.with_suffix('.backup-v11.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('''CREATE TABLE IF NOT EXISTS game_emulator_choices (
                  rom_id TEXT PRIMARY KEY REFERENCES roms(id) ON DELETE CASCADE,
                  adapter TEXT NOT NULL, executable TEXT NOT NULL,
                  args_json TEXT NOT NULL DEFAULT '[]', updated_at REAL NOT NULL
                )''')
                db.execute('PRAGMA user_version=12')
            version=12
        if version == 12:
            backup=self.path.with_suffix('.backup-v12.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('''CREATE TABLE IF NOT EXISTS game_save_sources (
                  rom_id TEXT PRIMARY KEY REFERENCES roms(id) ON DELETE CASCADE,
                  source_path TEXT NOT NULL, updated_at REAL NOT NULL
                )''')
                db.execute('PRAGMA user_version=13')
            version=13
        if version == 13:
            backup=self.path.with_suffix('.backup-v13.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                roms=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='roms'").fetchone()
                columns={row[1] for row in db.execute('PRAGMA table_info(roms)')} if roms else set()
                if roms:
                    if 'last_launched_at' not in columns:
                        db.execute('ALTER TABLE roms ADD COLUMN last_launched_at REAL NOT NULL DEFAULT 0')
                    if 'launch_count' not in columns:
                        db.execute('ALTER TABLE roms ADD COLUMN launch_count INTEGER NOT NULL DEFAULT 0')
                    db.execute('CREATE INDEX IF NOT EXISTS idx_roms_last_launched ON roms(last_launched_at DESC)')
                db.execute('PRAGMA user_version=14')
            version=14
        if version == 14:
            backup=self.path.with_suffix('.backup-v14.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                profiles=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='controller_profiles'").fetchone()
                columns={row[1] for row in db.execute('PRAGMA table_info(controller_profiles)')} if profiles else set()
                if profiles and 'controller_layouts_json' not in columns:
                    db.execute("ALTER TABLE controller_profiles ADD COLUMN controller_layouts_json TEXT NOT NULL DEFAULT '[]'")
                db.execute('PRAGMA user_version=15')
            version=15
        if version == 15:
            backup=self.path.with_suffix('.backup-v15.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                profiles=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='controller_profiles'").fetchone()
                columns={row[1] for row in db.execute('PRAGMA table_info(controller_profiles)')} if profiles else set()
                if profiles and 'controller_mappings_json' not in columns:
                    db.execute("ALTER TABLE controller_profiles ADD COLUMN controller_mappings_json TEXT NOT NULL DEFAULT '[]'")
                db.execute('PRAGMA user_version=16')
            version=16
        if version == 16:
            backup=self.path.with_suffix('.backup-v16.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                profiles=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='controller_profiles'").fetchone()
                columns={row[1] for row in db.execute('PRAGMA table_info(controller_profiles)')} if profiles else set()
                if profiles and 'controller_tunings_json' not in columns:
                    db.execute("ALTER TABLE controller_profiles ADD COLUMN controller_tunings_json TEXT NOT NULL DEFAULT '[]'")
                db.execute('PRAGMA user_version=17')
            version=17
        if version == 17:
            backup=self.path.with_suffix('.backup-v17.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('''CREATE TABLE IF NOT EXISTS controller_pending (
                  rom_id TEXT PRIMARY KEY REFERENCES roms(id) ON DELETE CASCADE,
                  mappings_json TEXT NOT NULL,
                  last_error TEXT NOT NULL DEFAULT '', attempts INTEGER NOT NULL DEFAULT 0,
                  queued_at REAL NOT NULL, updated_at REAL NOT NULL
                )''')
                db.execute('PRAGMA user_version=18')
            version=18
        if version == 18:
            # A file removed by a confirmed ROMDeck uninstall is not "missing": record it.
            backup=self.path.with_suffix('.backup-v18.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                columns={row[1] for row in db.execute('PRAGMA table_info(roms)')}
                if columns and 'uninstalled_at' not in columns:
                    db.execute('ALTER TABLE roms ADD COLUMN uninstalled_at REAL NOT NULL DEFAULT 0')
                db.execute('PRAGMA user_version=19')
            version=19
        if version == 19:
            # A file the scanner no longer recognises as a game (ScummVM data file,
            # ambiguous extension outside a console folder) still exists: it is not
            # "missing". Record it apart; the row and its history are kept.
            backup=self.path.with_suffix('.backup-v19.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                columns={row[1] for row in db.execute('PRAGMA table_info(roms)')}
                if columns and 'excluded_at' not in columns:
                    db.execute('ALTER TABLE roms ADD COLUMN excluded_at REAL NOT NULL DEFAULT 0')
                db.execute('PRAGMA user_version=20')
            version=20
        if version == 20:
            # Games above the scan hash limit (every CD/DVD image) had no identity at all:
            # « Retrouver le fichier » and the moved-file reattachment never worked for
            # them (audit B-02, 18/11/2026). weak_id = size + first and last MiB.
            backup=self.path.with_suffix('.backup-v20.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                columns={row[1] for row in db.execute('PRAGMA table_info(roms)')}
                if columns and 'weak_id' not in columns:
                    db.execute("ALTER TABLE roms ADD COLUMN weak_id TEXT NOT NULL DEFAULT ''")
                db.execute('PRAGMA user_version=21')
            version=21
        if version == 21:
            # Metadata read from the player's EmulationStation gamelists (audit F-07): kept
            # apart from the catalogue, so a re-import or a forget never touches catalogue rows.
            backup=self.path.with_suffix('.backup-v21.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('''CREATE TABLE IF NOT EXISTS game_local_metadata (
                  rom_id TEXT PRIMARY KEY, source TEXT NOT NULL, title TEXT NOT NULL DEFAULT '',
                  description TEXT NOT NULL DEFAULT '', rating REAL, release_date TEXT NOT NULL DEFAULT '',
                  developer TEXT NOT NULL DEFAULT '', publisher TEXT NOT NULL DEFAULT '',
                  genre TEXT NOT NULL DEFAULT '', players TEXT NOT NULL DEFAULT '',
                  cover_path TEXT NOT NULL DEFAULT '', imported_at REAL NOT NULL)''')
                db.execute('PRAGMA user_version=22')
            version=22
        if version == 22:
            # 19/12/2026: N64 ROMs are now hashed in big-endian order, and up to 64 MiB. Their recorded date is
            # cleared once so the next scan measures them again; nothing else changes.
            with self.transaction() as db:
                if {'mtime_ns','system'}<={row[1] for row in db.execute('PRAGMA table_info(roms)')}:
                    db.execute("UPDATE roms SET mtime_ns=-1 WHERE system='n64'")
                db.execute('PRAGMA user_version=23')
            version=23
        if version == 23:
            # 21/12/2026: the save files each game's launches created or changed in its standalone emulator's
            # folders, so Ludusavi receives that game's files only. New tables; no existing row changes.
            backup=self.path.with_suffix('.backup-v23.sqlite')
            dest=sqlite3.connect(str(backup))
            try: self.conn.backup(dest)
            finally: dest.close()
            with self.transaction() as db:
                db.execute('''CREATE TABLE IF NOT EXISTS game_save_files (
                  rom_id TEXT NOT NULL REFERENCES roms(id) ON DELETE CASCADE,
                  path TEXT NOT NULL, size INTEGER NOT NULL, recorded_at REAL NOT NULL,
                  PRIMARY KEY (rom_id, path)
                )''')
                db.execute('''CREATE TABLE IF NOT EXISTS game_save_tracking (
                  rom_id TEXT PRIMARY KEY REFERENCES roms(id) ON DELETE CASCADE,
                  state TEXT NOT NULL CHECK(state IN ('exact','over')),
                  adapter TEXT NOT NULL DEFAULT '', launches INTEGER NOT NULL DEFAULT 0, updated_at REAL NOT NULL
                )''')
                db.execute('PRAGMA user_version=24')
            version=24
        if version == SCHEMA_VERSION:
            return
        with self.transaction() as db:
            db.executescript('''
              CREATE TABLE IF NOT EXISTS roms (
                id TEXT PRIMARY KEY, root TEXT NOT NULL, path TEXT NOT NULL UNIQUE,
                system TEXT, title TEXT NOT NULL, size INTEGER NOT NULL,
                mtime_ns INTEGER NOT NULL, sha256 TEXT, present INTEGER NOT NULL DEFAULT 1,
                last_seen TEXT NOT NULL, preferred_source_id TEXT DEFAULT '',
                installed INTEGER NOT NULL DEFAULT 0, imported_at REAL NOT NULL,
                catalog_game_id TEXT NOT NULL DEFAULT '',
                managed_file INTEGER NOT NULL DEFAULT 0,
                installed_version TEXT NOT NULL DEFAULT '',
                version_source TEXT NOT NULL DEFAULT '',
                last_launched_at REAL NOT NULL DEFAULT 0,
                launch_count INTEGER NOT NULL DEFAULT 0,
                uninstalled_at REAL NOT NULL DEFAULT 0,
                excluded_at REAL NOT NULL DEFAULT 0,
                weak_id TEXT NOT NULL DEFAULT ''
              );
              CREATE TABLE IF NOT EXISTS game_local_metadata (
                rom_id TEXT PRIMARY KEY, source TEXT NOT NULL, title TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '', rating REAL, release_date TEXT NOT NULL DEFAULT '',
                developer TEXT NOT NULL DEFAULT '', publisher TEXT NOT NULL DEFAULT '',
                genre TEXT NOT NULL DEFAULT '', players TEXT NOT NULL DEFAULT '',
                cover_path TEXT NOT NULL DEFAULT '', imported_at REAL NOT NULL);
              CREATE INDEX IF NOT EXISTS idx_roms_system ON roms(system, present);
              CREATE INDEX IF NOT EXISTS idx_roms_title ON roms(title);
              CREATE INDEX IF NOT EXISTS idx_roms_root ON roms(root, last_seen);
              CREATE INDEX IF NOT EXISTS idx_roms_catalog_game ON roms(catalog_game_id);
              CREATE INDEX IF NOT EXISTS idx_roms_last_launched ON roms(last_launched_at DESC);
              CREATE INDEX IF NOT EXISTS idx_roms_order ON roms(present DESC, title COLLATE NOCASE);
              CREATE TABLE IF NOT EXISTS catalog_games (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, system TEXT,
                cover_url TEXT, description TEXT, source_id TEXT NOT NULL,
                metadata_json TEXT NOT NULL DEFAULT '{}', updated_at REAL NOT NULL
              );
              CREATE INDEX IF NOT EXISTS idx_catalog_title ON catalog_games(title);
              CREATE TABLE IF NOT EXISTS releases (
                id TEXT PRIMARY KEY, game_id TEXT NOT NULL,
                source_id TEXT NOT NULL, kind TEXT NOT NULL,
                version TEXT, url TEXT, sha256 TEXT, size INTEGER,
                updated_at REAL NOT NULL
              );
              CREATE INDEX IF NOT EXISTS idx_releases_game ON releases(game_id,source_id,kind);
              CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, kind TEXT NOT NULL, state TEXT NOT NULL,
                stage TEXT NOT NULL, progress REAL NOT NULL DEFAULT 0,
                stage_progress REAL NOT NULL DEFAULT 0,
                detail TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
                result_json TEXT NOT NULL DEFAULT '{}', request_json TEXT NOT NULL DEFAULT '{}', created_at REAL NOT NULL,
                updated_at REAL NOT NULL
              );
              CREATE INDEX IF NOT EXISTS idx_jobs_updated ON jobs(updated_at DESC);
              CREATE TABLE IF NOT EXISTS scans (
                id TEXT PRIMARY KEY, root TEXT NOT NULL, started_at REAL NOT NULL,
                finished_at REAL NOT NULL, files_seen INTEGER NOT NULL,
                missing_marked INTEGER NOT NULL, success INTEGER NOT NULL
              );
              CREATE INDEX IF NOT EXISTS idx_scans_root ON scans(root,finished_at DESC);
              CREATE TABLE IF NOT EXISTS catalog_state (
                source_id TEXT PRIMARY KEY, etag TEXT DEFAULT '', last_modified TEXT DEFAULT '',
                last_checked REAL NOT NULL DEFAULT 0, last_success REAL NOT NULL DEFAULT 0,
                count INTEGER NOT NULL DEFAULT 0
              );
              CREATE TABLE IF NOT EXISTS emulator_choices (
                system TEXT PRIMARY KEY, executable TEXT NOT NULL, args_json TEXT NOT NULL DEFAULT '[]'
              );
              CREATE TABLE IF NOT EXISTS game_emulator_choices (
                rom_id TEXT PRIMARY KEY REFERENCES roms(id) ON DELETE CASCADE,
                adapter TEXT NOT NULL, executable TEXT NOT NULL,
                args_json TEXT NOT NULL DEFAULT '[]', updated_at REAL NOT NULL
              );
              CREATE TABLE IF NOT EXISTS controller_profiles (
                rom_id TEXT PRIMARY KEY, adapter TEXT NOT NULL,
                adapter_version TEXT NOT NULL, players INTEGER NOT NULL,
                controller_order_json TEXT NOT NULL DEFAULT '[]',
                controller_layout TEXT NOT NULL DEFAULT 'standard',
                controller_layouts_json TEXT NOT NULL DEFAULT '[]',
                controller_mappings_json TEXT NOT NULL DEFAULT '[]',
                controller_tunings_json TEXT NOT NULL DEFAULT '[]',
                target_path TEXT NOT NULL, backup_path TEXT NOT NULL DEFAULT '',
                before_sha256 TEXT NOT NULL DEFAULT '', after_sha256 TEXT NOT NULL,
                launch_args_json TEXT NOT NULL DEFAULT '[]', updated_at REAL NOT NULL
              );
              CREATE TABLE IF NOT EXISTS controller_pending (
                rom_id TEXT PRIMARY KEY REFERENCES roms(id) ON DELETE CASCADE,
                mappings_json TEXT NOT NULL,
                last_error TEXT NOT NULL DEFAULT '', attempts INTEGER NOT NULL DEFAULT 0,
                queued_at REAL NOT NULL, updated_at REAL NOT NULL
              );
              CREATE TABLE IF NOT EXISTS steam_shortcuts (
                rom_id TEXT PRIMARY KEY, app_id INTEGER NOT NULL,
                ownership TEXT NOT NULL CHECK(ownership IN ('managed','linked')),
                payload_sha256 TEXT NOT NULL, updated_at REAL NOT NULL
              );
              CREATE INDEX IF NOT EXISTS idx_steam_shortcuts_app ON steam_shortcuts(app_id);
              CREATE TABLE IF NOT EXISTS system_assets (
                requirement_id TEXT PRIMARY KEY, source_id TEXT NOT NULL,
                system TEXT NOT NULL, emulator TEXT NOT NULL,
                content_type TEXT NOT NULL, version TEXT NOT NULL DEFAULT '',
                target_path TEXT NOT NULL, sha256 TEXT NOT NULL,
                size INTEGER NOT NULL, installed_at REAL NOT NULL,
                verified INTEGER NOT NULL DEFAULT 1,
                verification_source TEXT NOT NULL DEFAULT 'gamesourcehub-download'
              );
              CREATE INDEX IF NOT EXISTS idx_system_assets_adapter ON system_assets(system,emulator);
              CREATE TABLE IF NOT EXISTS game_version_requirements (
                id TEXT PRIMARY KEY, rom_id TEXT NOT NULL REFERENCES roms(id) ON DELETE CASCADE,
                kind TEXT NOT NULL CHECK(kind IN ('launcher','mod','patch','online')),
                component TEXT NOT NULL, required_version TEXT NOT NULL,
                source TEXT NOT NULL, enforcement TEXT NOT NULL CHECK(enforcement IN ('block','warn')),
                updated_at REAL NOT NULL
              );
              CREATE INDEX IF NOT EXISTS idx_game_version_requirements_rom ON game_version_requirements(rom_id);
              CREATE TABLE IF NOT EXISTS game_save_sources (
                rom_id TEXT PRIMARY KEY REFERENCES roms(id) ON DELETE CASCADE,
                source_path TEXT NOT NULL, updated_at REAL NOT NULL
              );
              CREATE TABLE IF NOT EXISTS game_save_files (
                rom_id TEXT NOT NULL REFERENCES roms(id) ON DELETE CASCADE,
                path TEXT NOT NULL, size INTEGER NOT NULL, recorded_at REAL NOT NULL,
                PRIMARY KEY (rom_id, path)
              );
              CREATE TABLE IF NOT EXISTS game_save_tracking (
                rom_id TEXT PRIMARY KEY REFERENCES roms(id) ON DELETE CASCADE,
                state TEXT NOT NULL CHECK(state IN ('exact','over')),
                adapter TEXT NOT NULL DEFAULT '', launches INTEGER NOT NULL DEFAULT 0, updated_at REAL NOT NULL
              );
            ''')
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")

    def close(self, timeout: float | None = None, checkpoint: bool = True) -> bool:
        """Close the connection; with ``timeout``, give up (False) when another thread holds it that long.

        ``checkpoint=False`` (plugin unload, 22/12/2026) skips the WAL checkpoint SQLite runs when the last connection
        closes: after hours of job progress the WAL can be large, and the next start checkpoints it anyway."""
        if not self.lock.acquire(timeout=-1 if timeout is None else max(0.0, float(timeout))):
            return False
        try:
            if not checkpoint and hasattr(self.conn, 'setconfig'):
                try: self.conn.setconfig(sqlite3.SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE, True)
                except (sqlite3.Error, AttributeError): pass
            self.conn.close()
            return True
        finally:
            self.lock.release()

    def query(self, sql: str, args: tuple = ()) -> list[dict]:
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def execute(self, sql: str, args: tuple = ()):
        with self.lock:
            self.conn.execute(sql, args)
            self.conn.commit()

    # Shared by search() and count(): the library page and its total use the same filter.
    _SEARCH_FROM = '''FROM roms r LEFT JOIN steam_shortcuts s ON s.rom_id=r.id
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id
          WHERE r.excluded_at=0
          -- The row shows the catalog title (« 3D Monster Maze ») while the raw title is the
          -- file stem (« 3DMonsterMaze »): search both (test machine, 16/11/2026).
          -- and the title imported from an EmulationStation gamelist (audit F-07).
          AND (?='' OR r.title LIKE ? ESCAPE '\\' OR COALESCE(c.title,'') LIKE ? ESCAPE '\\'
               OR EXISTS(SELECT 1 FROM game_local_metadata m WHERE m.rom_id=r.id AND m.title LIKE ? ESCAPE '\\'))
          AND (?='' OR r.system=?)
          -- A present disc whose playlist is present shows only through the playlist. The
          -- LIKE pre-filter (superset of discs.DISC_TAG) keeps the Python function off the
          -- other rows: 20 000 calls made each page take 160 ms (audit P-05, 18/11/2026).
          AND NOT (r.present=1 AND (r.path LIKE '%(dis%' OR r.path LIKE '%(cd%' OR r.path LIKE '% dis%'
                                    OR r.path LIKE '% cd%' OR r.path LIKE '%-dis%' OR r.path LIKE '%-cd%')
            AND romdeck_playlist_for(r.path)<>'' AND EXISTS(
            SELECT 1 FROM roms p WHERE p.path=romdeck_playlist_for(r.path) AND p.present=1 AND p.excluded_at=0))
          AND NOT (r.system='switch' AND r.path LIKE '%0100%' AND romdeck_switch_supplement(r.path)=1)
          -- Ergonomics B8 (24/11/2026): « Tous les jeux » kept every uninstalled game in the grid, marked
          -- « Désinstallé », with nothing to put it away at the controller; they stay one press away under their filter.
          AND (CASE WHEN ?='' THEN NOT (r.present=0 AND r.uninstalled_at>0)
                    ELSE (CASE ? WHEN 'missing' THEN r.present=0 AND r.uninstalled_at=0
                               WHEN 'uninstalled' THEN r.present=0 AND r.uninstalled_at>0
                               ELSE r.present=1 END) END)
          -- Audit R-21: quick filters reachable without the virtual keyboard.
          AND (?='' OR (CASE ? WHEN 'never' THEN COALESCE(r.launch_count,0)=0 AND COALESCE(r.last_launched_at,0)=0
                               WHEN 'week' THEN COALESCE(r.imported_at,0)>=?
                               WHEN 'multi' THEN (CASE WHEN json_valid(c.metadata_json) THEN CAST(COALESCE(
                                   json_extract(c.metadata_json,'$.max_local_players'),
                                   json_extract(c.metadata_json,'$.local_players_max'),0) AS INTEGER) ELSE 0 END)>=2
                               WHEN 'letter' THEN upper(substr(COALESCE(NULLIF(c.title,''),r.title),1,1))=?
                               WHEN 'other' THEN upper(substr(COALESCE(NULLIF(c.title,''),r.title),1,1)) NOT BETWEEN 'A' AND 'Z'
                               ELSE 1 END))'''

    @staticmethod
    def _search_args(query: str, system: str, presence: str, quick: str = ''):
        presence = presence if presence in ('present','missing','uninstalled') else ''
        expr = '%' + query.strip().replace('\\', '\\\\').replace('%','\\%').replace('_','\\_') + '%'
        quick = str(quick or '')
        letter = ''
        if quick.startswith('letter:') and len(quick)==8 and 'A'<=quick[7].upper()<='Z':
            letter = quick[7].upper(); quick = 'letter'
        elif quick not in ('never','week','multi','other'):
            quick = ''
        week = time.time()-7*86400
        return (query,expr,expr,expr,system,system,presence,presence,quick,quick,week,letter)

    def search(self, query: str = '', system: str = '', limit: int = 80, offset: int = 0,
               presence: str = '', quick: str = ''):
        limit = max(1, min(200, int(limit))); offset = max(0, int(offset))
        return self.query('''SELECT r.id,COALESCE(NULLIF(c.title,''),r.title) AS title,
          r.title AS raw_title,r.system,r.path,r.size,r.present,r.installed,
          r.preferred_source_id,r.sha256,r.catalog_game_id,r.installed_version,r.version_source,
          r.last_launched_at,r.launch_count,r.uninstalled_at,
          COALESCE(c.cover_url,'') AS cover_url,
          s.app_id AS steam_app_id,
          s.ownership AS steam_ownership
          '''+self._SEARCH_FROM+'''
          ORDER BY '''+self._search_order(query,system,presence,quick)+'''
          LIMIT ? OFFSET ?''', self._search_args(query,system,presence,quick)+(limit,offset))

    @staticmethod
    def _search_order(query: str, system: str, presence: str, quick: str) -> str:
        """Same order either way; only the broad listing walks `idx_roms_order`.

        Walking the index stops after one page when most games match (« Tous les jeux »: 5 ms instead of
        138, and 173 ms instead of 920 for 500 pages down, 100 000 games on the ARM test machine). When few games
        match, it reads almost every row out of order: a search with no result 584 ms against 186 for a
        sort, missing games 284 against 52, a letter 341 against 192. `+0` keeps the index out of those."""
        broad=(not str(query or '').strip() and not system and presence in ('','present')
               and not str(quick or ''))
        return 'r.present DESC,r.title COLLATE NOCASE' if broad else 'r.present+0 DESC,r.title COLLATE NOCASE'

    def count(self, query: str = '', system: str = '', presence: str = '', quick: str = '') -> int:
        """Games matching the library filter (audit R-08: « 24 sur 312 »)."""
        rows = self.query('SELECT COUNT(*) AS n '+self._SEARCH_FROM, self._search_args(query,system,presence,quick))
        return int(rows[0]['n']) if rows else 0

    def system_counts(self) -> dict:
        """Games per console as the library lists them (test console, 23/11/2026: « Nintendo Switch (2) » for one game,
        an update file counted though the library hides it); same filter as `count`, present games only."""
        rows = self.query('SELECT r.system AS system,COUNT(*) AS n '+self._SEARCH_FROM+' GROUP BY r.system',
                          self._search_args('','','present'))
        return {row['system']: int(row['n']) for row in rows}

    # test console, 26/11/2026 (alpha.394): « Reprendre » showed « Mario Kart 8 Deluxe [US] », a file the library hides. Home's rows
    # leave out what the library leaves out: excluded rows, Switch updates/DLC, discs covered by their present playlist.
    _HIDDEN_FROM_LIBRARY = '''AND r.excluded_at=0
          AND NOT (r.system='switch' AND r.path LIKE '%0100%' AND romdeck_switch_supplement(r.path)=1)
          AND NOT (r.present=1 AND (r.path LIKE '%(dis%' OR r.path LIKE '%(cd%')
            AND romdeck_playlist_for(r.path)<>'' AND EXISTS(
            SELECT 1 FROM roms p WHERE p.path=romdeck_playlist_for(r.path) AND p.present=1 AND p.excluded_at=0))'''

    def recent(self, limit: int = 6):
        limit=max(1,min(12,int(limit)))
        return self.query('''SELECT r.id,COALESCE(NULLIF(c.title,''),r.title) AS title,
          r.title AS raw_title,r.system,r.path,r.size,r.present,r.installed,
          r.preferred_source_id,r.sha256,r.catalog_game_id,r.installed_version,r.version_source,
          r.last_launched_at,r.launch_count,r.uninstalled_at,COALESCE(c.cover_url,'') AS cover_url,
          s.app_id AS steam_app_id,s.ownership AS steam_ownership
          FROM roms r LEFT JOIN steam_shortcuts s ON s.rom_id=r.id
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id
          -- `+r.present`: keeps `idx_roms_last_launched` (with `idx_roms_order` SQLite walked every
          -- present game, 305 ms for 100 000, 25/11/2026).
          WHERE +r.present=1 AND r.last_launched_at>0 '''+self._HIDDEN_FROM_LIBRARY+'''
          ORDER BY r.last_launched_at DESC,r.title COLLATE NOCASE LIMIT ?''',(limit,))

    def playlist_discs(self, playlist_path: str):
        """Disc entries listed by one `.m3u` (same folder, same title without disc tag)."""
        folder=str(Path(playlist_path).parent)
        rows=self.query("""SELECT id,title,path,present,size FROM roms
          WHERE excluded_at=0 AND path LIKE ? ESCAPE '\\'""",
          (folder.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'/%',))
        return [row for row in rows if playlist_for(row['path'])==str(playlist_path)]

    def playlist_groups(self, folder: str) -> dict:
        """Every disc entry of one folder, grouped by the `.m3u` that lists it: one read for a whole page."""
        rows=self.query("""SELECT id,title,path,present,size FROM roms
          WHERE excluded_at=0 AND path LIKE ? ESCAPE '\\'""",
          (str(folder).replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'/%',))
        groups={}
        for row in rows:
            playlist=playlist_for(row['path'])
            if playlist: groups.setdefault(playlist,[]).append(row)
        return groups

    def recently_added(self, limit: int = 8):
        limit=max(1,min(24,int(limit)))
        return self.query('''SELECT r.id,COALESCE(NULLIF(c.title,''),r.title) AS title,
          r.title AS raw_title,r.system,r.path,r.size,r.present,r.installed,
          r.preferred_source_id,r.sha256,r.catalog_game_id,r.installed_version,r.version_source,
          r.last_launched_at,r.launch_count,r.uninstalled_at,r.imported_at,COALESCE(c.cover_url,'') AS cover_url,
          s.app_id AS steam_app_id,s.ownership AS steam_ownership
          FROM roms r LEFT JOIN steam_shortcuts s ON s.rom_id=r.id
          LEFT JOIN catalog_games c ON c.id=r.catalog_game_id
          WHERE r.present=1 AND COALESCE(r.imported_at,0)>0 '''+self._HIDDEN_FROM_LIBRARY+'''
          ORDER BY r.imported_at DESC,r.title COLLATE NOCASE LIMIT ?''',(limit*3,))

    def ingest_launch_events(self, directory: Path, limit: int = 2000) -> int:
        """Fold the launcher's event files (``<rom_id>.<time_ns>``) into the history."""
        directory=Path(directory)
        try: names=sorted(os.listdir(directory))[:limit]
        except OSError: return 0
        counted=0
        for name in names:
            match=re.fullmatch(r'([0-9a-f]{32})\.(\d{10,20})',name)
            path=directory/name
            if not match or path.is_symlink():
                continue
            stamp=int(match.group(2))/1e9
            with self.transaction() as db:
                if db.execute('SELECT 1 FROM roms WHERE id=?',(match.group(1),)).fetchone():
                    db.execute('''UPDATE roms SET last_launched_at=MAX(last_launched_at,?),
                                  launch_count=launch_count+1 WHERE id=?''',(stamp,match.group(1)))
                    counted+=1
            try: path.unlink()
            except OSError: pass
        return counted

    def record_launch(self, rom_id: str):
        with self.transaction() as db:
            row=db.execute('SELECT present FROM roms WHERE id=?',(rom_id,)).fetchone()
            if not row: raise ValueError('ROM inconnue')
            if not int(row[0]): raise ValueError('Le fichier du jeu est absent')
            now=time.time()
            db.execute('''UPDATE roms SET last_launched_at=?,launch_count=launch_count+1
                          WHERE id=?''',(now,rom_id))
            result=db.execute('SELECT last_launched_at,launch_count FROM roms WHERE id=?',(rom_id,)).fetchone()
        return {'ok':True,'last_launched_at':float(result[0]),'launch_count':int(result[1])}

    def search_catalog(self, query='', system='', limit=80, offset=0):
        limit=max(1,min(200,int(limit))); offset=max(0,int(offset))
        expr='%' + query.strip().replace('\\', '\\\\').replace('%','\\%').replace('_','\\_') + '%'
        return self.query('''SELECT id,title,system,cover_url,description,source_id FROM catalog_games
          WHERE (?='' OR title LIKE ? ESCAPE '\\') AND (?='' OR system=?)
          ORDER BY title COLLATE NOCASE LIMIT ? OFFSET ?''',
          (query,expr,system,system,limit,offset))

    def job_update(self, jid: str, **fields):
        allowed={'state','stage','progress','stage_progress','detail','error','result_json'}
        fields={k:v for k,v in fields.items() if k in allowed}
        if not fields: return
        fields['updated_at']=time.time()
        with self.lock:
            self.conn.execute('UPDATE jobs SET ' + ','.join(f'{k}=?' for k in fields)
                              + ' WHERE id=?', (*fields.values(),jid))
            self.conn.commit()

    def create_job(self, kind: str, request=None):
        if request is None: request={}
        if not isinstance(request,dict): raise ValueError('Invalid job recovery request')
        encoded=json.dumps(request,ensure_ascii=False,separators=(',',':'))
        if len(encoded)>2048: raise ValueError('Job recovery request too large')
        jid=uuid.uuid4().hex
        now=time.time()
        self.execute('''INSERT INTO jobs(id,kind,state,stage,request_json,created_at,updated_at)
          VALUES(?,?,?,?,?,?,?)''',(jid,kind,'queued','waiting',encoded,now,now))
        return jid

    def jobs(self, limit=100):
        # The Downloads tab counts « All / Active / To fix / Done » on this list: 30 rows
        # showed « All (30) » with 200 jobs in the database (audit B-07, 17/11/2026).
        return self.query('SELECT * FROM jobs ORDER BY updated_at DESC LIMIT ?', (max(1,min(int(limit),100)),))

    JOBS_KEPT = 200

    def prune_jobs(self, keep: int = JOBS_KEPT) -> int:
        """Finished jobs were kept for ever (robustness review, 24/12/2026): the 200 newest stay, active ones always."""
        with self.transaction() as db:
            return db.execute("""DELETE FROM jobs WHERE state NOT IN ('queued','running') AND id NOT IN
              (SELECT id FROM jobs ORDER BY updated_at DESC LIMIT ?)""",(max(1,int(keep)),)).rowcount

    def mark_interrupted(self):
        self.execute("UPDATE jobs SET state='interrupted', detail='Interrompue par un redémarrage' WHERE state IN ('running','queued')")

    def stats(self):
        with self.lock:
            roms=self.conn.execute('SELECT COUNT(*) FROM roms WHERE present=1').fetchone()[0]
            missing=self.conn.execute('SELECT COUNT(*) FROM roms WHERE present=0 AND uninstalled_at=0 AND excluded_at=0').fetchone()[0]
            uninstalled=self.conn.execute('SELECT COUNT(*) FROM roms WHERE present=0 AND uninstalled_at>0').fetchone()[0]
            catalog=self.conn.execute('SELECT COUNT(*) FROM catalog_games').fetchone()[0]
            # test console, 26/11/2026: the quick-access menu said « 5 jeux » over a grid of 4 (a Switch update file
            # counted as a game). `games` is what the library lists; `roms` stays the count of files.
            games=self.count(presence='present')
            return {'roms':roms,'games':games,'missing':missing,'uninstalled':uninstalled,'catalog':catalog,'schema':SCHEMA_VERSION}


# SQLITE_CORRUPT and SQLITE_NOTADB (primary codes). Every other error (disk full, locked, I/O, permission)
# says nothing about the file itself: the library must never be set aside for it.
_CORRUPTION_CODES = {11, 26}
_CORRUPTION_WORDS = ('malformed', 'not a database', 'corrupt', 'file is encrypted')
COPY_COUNT = 2
COPY_INTERVAL = 24 * 3600


def is_corruption(error: BaseException) -> bool:
    """True only for errors that prove the file itself is damaged. OperationalError (« database or disk
    is full », « database is locked ») is a DatabaseError too, and was taken for damage (robustness review, 24/12/2026)."""
    code = getattr(error, 'sqlite_errorcode', None)
    if isinstance(code, int):
        return (code & 0xFF) in _CORRUPTION_CODES
    text = str(error).lower()
    return any(word in text for word in _CORRUPTION_WORDS)


def _readable(path: Path) -> bool:
    """True when SQLite opens the file and its quick check passes."""
    try:
        conn = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=5)
        try: return conn.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
        finally: conn.close()
    except sqlite3.Error:
        return False


def _damage(path: Path) -> str:
    """The reason the file is damaged, or '' when it is sound or the check could not tell (locked, disk
    full, read-only journal): only a quick_check answer other than « ok » or a corruption error counts."""
    try:
        conn = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=5)
        try: answer = str(conn.execute('PRAGMA quick_check').fetchone()[0])
        finally: conn.close()
    except sqlite3.Error as error:
        return (str(error) or 'DatabaseError') if is_corruption(error) else ''
    return '' if answer == 'ok' else ('quick_check: ' + answer)[:200]


def copy_names(path: Path):
    return [path.with_name(f'{path.stem}.copy-{n}.sqlite') for n in range(1, COPY_COUNT + 1)]


def rotate_copies(database: 'Database', now=time.time) -> str:
    """Two rotating copies of a sound library, at most one new copy a day, written through SQLite's backup
    API (consistent while the plugin runs) to a temporary name first. Skipped when space is short, and
    when the library holds no game while a copy does (an empty rebuild never pushes good copies out).
    Returns the name written, or ''."""
    path = database.path
    copies = copy_names(path)
    try:
        newest = copies[0]
        if newest.exists() and now() - newest.stat().st_mtime < COPY_INTERVAL:
            return ''
        with database.lock:
            rows = database.conn.execute('SELECT COUNT(*) FROM roms').fetchone()[0]
        if not rows and any(copy.exists() for copy in copies):
            return ''
        size = path.stat().st_size + sum(Path(str(path) + '-wal').stat().st_size
                                         for _ in [0] if Path(str(path) + '-wal').exists())
        if shutil.disk_usage(path.parent).free < 2 * size + 64 * 1024 * 1024:
            return ''
        temporary = path.with_name(path.stem + '.copy-new.sqlite')
        temporary.unlink(missing_ok=True)
        # A connection of its own, read-only, copied in steps: the plugin's connection is never held meanwhile.
        source = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=5)
        dest = sqlite3.connect(str(temporary))
        try:
            source.backup(dest, pages=256, sleep=0.005)
        finally:
            dest.close()
            source.close()
        for older, newer in reversed(list(zip(copies[1:], copies[:-1]))):
            if newer.exists(): os.replace(newer, older)
        os.replace(temporary, copies[0])
        os.utime(copies[0], (now(), now()))
        return copies[0].name
    except (OSError, sqlite3.Error):
        try: path.with_name(path.stem + '.copy-new.sqlite').unlink(missing_ok=True)
        except OSError: pass
        return ''


def _set_aside_files(path: Path):
    """Main files set aside earlier (not their -wal/-shm, not a failed restore), newest first."""
    found = [p for p in path.parent.glob(path.name + '.damaged-*')
             if not p.name.endswith(('-wal', '-shm')) and '.from-' not in p.name]
    return sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)


def open_database(path: Path, now=time.time):
    """Audit (05/12/2026): a damaged library file (power cut during a write, failing card) raised
    DatabaseError at every start and left the plugin silent. The damaged file and its journal are set
    aside under a dated name, never deleted; ROMDeck restarts from the newest readable copy or migration
    backup, or from an empty library that the folder scan fills again. Returns (database, recovery).

    Robustness review (24/12/2026): only a real corruption sets the file aside. A full disk or a lock held by
    another writer is raised, so that the start fails with « Réessayer » and the library stays in place."""
    path = Path(path)
    reason = _damage(path) if path.exists() else ''
    if not reason:
        try:
            database = Database(path)
        except sqlite3.DatabaseError as error:
            if not is_corruption(error):
                raise
            reason = str(error) or 'DatabaseError'
        else:
            recovery = {}
            try:
                with database.lock:
                    empty = not database.conn.execute('SELECT COUNT(*) FROM roms').fetchone()[0]
                aside = _set_aside_files(path) if empty else []
            except (OSError, sqlite3.Error):
                aside = []
            if aside:
                # An empty library beside a file set aside earlier: say so, the old file still holds the games.
                recovery = {'state': 'empty_beside_damaged', 'reason': '', 'set_aside': aside[0].name, 'backup': ''}
            # The daily copy (rotate_copies) is made by the caller, off the start path.
            return database, recovery
    stamp = time.strftime('%Y%m%d-%H%M%S', time.localtime(now()))
    aside = path.with_name(f'{path.name}.damaged-{stamp}')
    n = 1
    while aside.exists():
        n += 1
        aside = path.with_name(f'{path.name}.damaged-{stamp}-{n}')
    for suffix in ('', '-wal', '-shm'):
        source = Path(str(path) + suffix)
        if source.exists():
            os.replace(source, Path(str(aside) + suffix))
    backups = []
    for candidate in path.parent.glob(path.stem + '.backup-v*.sqlite'):
        match = re.fullmatch(re.escape(path.stem) + r'\.backup-v(\d+)\.sqlite', candidate.name)
        if match: backups.append((int(match.group(1)), candidate))
    # Daily copies first (newest data), then migration backups, newest schema first.
    candidates = [c for c in copy_names(path) if c.exists()] + [c for _v, c in sorted(backups, reverse=True)]
    restored = ''
    for candidate in candidates:
        if not _readable(candidate): continue
        temporary = path.with_name(path.name + '.restoring')
        shutil.copyfile(candidate, temporary)
        os.replace(temporary, path)
        try:
            database = Database(path)
        except sqlite3.DatabaseError:
            os.replace(path, path.with_name(f'{aside.name}.from-{candidate.name}'))
            continue
        restored = candidate.name
        break
    else:
        database = Database(path)
    return database, {'state': 'restored' if restored else 'rebuilt', 'reason': reason,
                      'set_aside': aside.name, 'backup': restored}
