import type { PresenceDetail } from './presence';
import { callable as deckyCallable } from '@decky/api';
import { wellFormed } from './wellFormed';

/** Full pass, lot 17 (19/11/2026): Decky's loader cannot encode a lone UTF-16 surrogate (half
 *  an emoji, e.g. in a DeckLink invite from a peer) and the call failed with a traceback before
 *  reaching ROMDeck. Every RPC argument is made well-formed first. */
function callable<Args extends unknown[] = [], Result = void>(route: string) {
  const call = deckyCallable<Args, Result>(route);
  return (...args: Args): Promise<Result> => call(...(args.map((arg) => wellFormed(arg)) as Args));
}

/** Audit v3 B-04: the quick-access panel, the presence and the job notifier never wait on a
 *  busy backend; after 6 s they show « ROMDeck est occupé » and try again at their next tick. */
export const PANEL_RPC_TIMEOUT_MS = 6000;
export const BACKEND_BUSY = 'ROMDeck est occupé ; nouvel essai dans un instant';
export class BackendBusyError extends Error {
  constructor() { super(BACKEND_BUSY); this.name = 'BackendBusyError'; }
}
export function withTimeout<A extends unknown[], R>(call: (...args: A) => Promise<R>, ms = PANEL_RPC_TIMEOUT_MS) {
  return (...args: A): Promise<R> => new Promise<R>((resolve, reject) => {
    const timer = setTimeout(() => reject(new BackendBusyError()), ms);
    let pending: Promise<R>;
    try { pending = Promise.resolve(call(...args)); } catch (error) { clearTimeout(timer); reject(error); return; }
    pending.then(value => { clearTimeout(timer); resolve(value); }, error => { clearTimeout(timer); reject(error); });
  });
}

/** The exact copy a DeckLink host had (GameSourceHub game, release, file), kept when this console had another. */
/** ROMDeck's block on the Steam page of one of its games (steamGamePage.tsx). */
export type SteamPageInfo = { romdeck: boolean; romId: string; title: string; platform: string; emulator: string; core: string;
  version: string; source: string; size: number; present: boolean; players: number; network: string; ready: string;
  lastPlayed: number; launchCount: number; description: string;
  controllers?: { configurable: boolean; prepared: boolean; players: number; warning: string };
  fileName?: string; sha256?: string; missing?: string[]; saves?: { linked: boolean; snapshots: number; lastSnapshot: number };
  prerequisites?: { label: string; state: 'ready' | 'present' | 'missing' | 'not_required'; detail: string }[] };
export type FriendVersion = { game?: string; release?: string; artifact?: string; version?: string; source?: string; sha256?: string; at?: number };
export type Overview = {
  version: string;
  database: { roms: number; games?: number; missing: number; uninstalled?: number; catalog: number; schema: number };
  roots: { path: string; available: boolean }[];
  bios_roots: { path: string; available: boolean }[];
  save_roots: { path: string; available: boolean }[];
  install_root_configured: boolean;
  install_root_available: boolean|null;
  storage_candidates: { label:string;base:string;roms:string;bios:string;saves:string;external:boolean;disk?:'ssd'|'hdd'|'sd'|'' }[];
  emudeck: { base: string; roms: string; bios: string; tools?: string; source?: 'settings'|'fallback'; exists: boolean; bios_exists: boolean; tools_exists?: boolean; cloud_sync?: boolean; version?: { branch: string; commit: string; tag: string } }[];
  install_free_bytes: number | null;
  replacement_recovery: {state:'unconfigured'|'ready'|'blocked';recovered:number;completed:number;blocked:number;reason?:string};
  database_recovery?: {state?:'restored'|'rebuilt'|'empty_beside_damaged';reason?:string;set_aside?:string;backup?:string};
  jobs: Job[];
  /** Audit: where the backend start stands; alone in the answer while it is not ready. */
  service?: ServiceStatus;
};
export type ServiceStatus = { state: 'starting' | 'ready' | 'error'; code: string; message: string; detail: string;
  attempts: number; elapsedMs: number; retryable: boolean };
/** The backend is not started (yet): its readable message, so a full overview is never read from a half answer. */
export function serviceNotReady(value: Partial<Overview> | null | undefined): ServiceStatus | null {
  const status = value?.service;
  return status && status.state !== 'ready' ? status : null;
}
export function readyOverview(value: Overview): Overview {
  const status = serviceNotReady(value);
  if (status) throw new Error(status.message);
  return value;
}
export type MissingRomSearch = {allowed:boolean;reason:string;rom_id?:string;title?:string;truncated?:boolean;searched_roots?:number;identity?:'full'|'partial';note?:string;
  candidates:{path:string;root:string;name:string;folder:string;token:string}[]};
export type PublicLobbyRow={id:string;name:string;game:string;match:boolean;players:number;maxPlayers:number;password:boolean;
  country:string;version:string;detail:string;fill:'empty'|'open'|'almost'|'full'|'unknown';joinable:boolean;reason:string;inGame?:number;
  playing?:{name:string;count:number}[];gameVersion?:string;versionDiffers?:boolean};
export type PublicLobbies={adapter:string;available:boolean;label:string;rows:PublicLobbyRow[];error:string;matching?:number;total?:number;romId:string};
export type Rom = {
  id: string; title: string; system: string | null; path: string; size: number;
  present: number; installed: number; preferred_source_id: string; sha256?: string;
  raw_title?:string; cover_url?:string; cover_source?:string; cover_name?:string;
  steam_app_id?:number|null; steam_ownership?:'managed'|'linked'|null;
  catalog_game_id?:string;
  installed_version?:string; version_source?:string;
  last_launched_at?:number; launch_count?:number; uninstalled_at?:number; imported_at?:number;
  // A playlist (.m3u) entry lists its discs; they are not shown on their own.
  disc_members?:{id:string;number:number;present:number;size:number}[];
  // A playlist entry: the playlist plus the discs or floppies it lists.
  content_size?:number;
  // Imported from the player's EmulationStation gamelists (audit F-07).
  local_cover?:boolean;
  local_imported?:boolean;
  local_metadata?:{source:string;description:string;rating:number|null;release_date:string;developer:string;publisher:string;genre:string;players:string};
};
export type GamelistImportPreview = {files:{frontend:string;system:string;path:string}[];fileCount:number;entries:number;matched:number;covers:number;
  errors:{path:string;error:string}[];sample:{file:string;title:string}[];alreadyImported:number;previewToken:string};
export type GameMetadataRefresh = {item:Rom;refreshed:boolean;stale:boolean;reason:string};
export type CatalogEntry = {
  id: string; title: string; system: string | null; cover_url: string;
  raw_title?: string; title_tags?: string[]; title_source?:'upstream_official'|'derived_from_source'; source_title?: string;
  description: string; source_id: string; platform_label?: string;
  release_count?: number; available_release_count?: number;
  regions?: string[]; languages?: string[]; availability?: {state?:string};
  artwork?:Record<string,string>; artwork_meta?:Record<string,{role?:string;provider?:string;width?:number;height?:number}>;
  installed?:boolean;
  igdb_id?:string; game_modes?:string[]; max_local_players?:number|null;
  themes?:string[]; adult?:boolean;
  /** nova.stores revision 4 (23/12/2026): facts of the listing, for the merged store's `year` and `details`. */
  release_year?:number|null; release_date?:string; developer?:string; publisher?:string;
  multiplayer_details?:Record<string,boolean|number>; screenshots?:string[];
  /** the dumps of this game on this console, itself included, gathered in one tile (romTitle.ts). */
  variants?:CatalogEntry[];
};
export type StorePage = {
  items: CatalogEntry[]; total: number; pageCount: number; nextOffset: number|null;
  catalogRevision?: string; stale?: boolean; offline_cached?: boolean; error?:string; notice?:string;
  snapshot_restarted?:boolean; snapshot_mismatch?:boolean;
};
export type StoreStatus = {
  available: boolean; gameCount: number; releaseCount: number; platformCount: number;
  catalogRevision: string|null; stale: boolean; serverVersion: string; maxPageSize: number;
  offline_cached?:boolean; error?:string;
};
export type StoreFacet = { id:string; label:string; count:number };
export type StoreGameMetadata = {
  description:string; release_date:string; release_year?:number|null; developer:string; publisher:string;
  genres:string[]; game_modes:string[]; igdb_id:string;
  external_ids:{igdb_id?:string}; multiplayer_details:Record<string,boolean|number>;
  max_local_players:number|null; screenshots:string[]; metadata_source:string;
  /** 24/12/2026: the language of `description` ('' when not said), who wrote it, short texts by language. */
  description_language?:string; description_credit?:{provider?:string;url?:string;license?:string};
  about?:Partial<Record<'fr'|'en',string>>;
};
export type StoreDetail = {
  card: CatalogEntry|null; description: string|null; metadata: Partial<StoreGameMetadata>;
  releases: {items: Release[]; total:number}; catalogRevision?:string; stale?:boolean; offline_cached?:boolean; error?:string;
  disc_sets?: DiscSet[];
};
export type DiscSet = {key:string;title:string;count:number;contiguous:boolean;discs:{number:number;release_id:string}[]};
export type Job = {
  id: string; kind: string; state: string; stage: string; progress: number;
  /** nova.stores revision 4: the catalogue game of a store acquisition. */
  game_id?: string;
  stage_progress: number; detail: string; error: string;
  created_at:number;updated_at:number;
  recoverable:boolean;
  report?:{mismatch:string[];missing:string[]};
  result?:{rom_id?:string;title?:string;save_snapshot?:string;save_snapshot_files?:number;save_snapshot_state?:string;save_snapshot_reason?:string;emulator_system?:string;adapter?:string;app_id?:string};
};
export type SystemInfo = {
  id: string; name: string; folder: string; extensions: string[]; emulators: string[];
  configured?: boolean; game_count?: number; profile?: {executable:string;args:string[]}|null;
  detection?: {state:'ready'|'needs_emulator'|'unsupported'|'emulator_only'|'empty';label:string};
};
export type Config = {
  rom_roots: string[]; install_root: string; catalog_url: string;
  catalog_refresh_seconds: number; bios_roots: string[]; save_roots: string[]; safe_remote_domains: string[]; artwork_cache_max_mb?: number; scan_hash_limit_mb?: number; steam_collections?: boolean; steam_box_art?: boolean; steam_menu_entry?: boolean; plugin_update_auto_check?: boolean; steam_shortcut_after_acquisition?: boolean; fallback_covers?: boolean; library_only?: boolean; portable_emulators?: boolean; emulators_auto_update?: boolean; emulators_update_frequency?: EmulatorFrequency;
  download_root?: string; keep_downloads_after_install?: boolean; retroarch_save_root?: string; netplay_nickname?: string; nintendo_buttons?: 'label' | 'position'; retroarch_menu_combo?: boolean; ludusavi_saves?: boolean; retroarch_uniform_image?: boolean; retroarch_tv_4x3?: boolean;
};
export type SaveLocations = { retroarch_save_root:string; retroarch_saves:string; retroarch_states:string;
  retroarch_own:string[]; suggested_root:string;
  ludusavi?:{ok?:boolean;state?:string;config?:string;games?:number;over?:number;waiting?:number};
  emulators?:{emulator:string;label:string;reason?:string;folders:{path:string;files:number;bytes:number}[]}[];
  configurable?:{emulator:string;label:string;config:string;saves:string;states:string;folders?:string[];custom:boolean;suggested:string}[] };
export type GameMoveTarget = { root:string; free:number; writable:boolean; enough:boolean };
export type GameMovePreview = { rom_id:string; source_root:string; size:number; games:string[]; files:number; targets:GameMoveTarget[]; blockers:string[]; allowed:boolean; preview_token:string; target?:string };
export type DefaultLocations = { source:'emudeck'|'romdeck'; base:string; install_root:string; rom_roots:string[];
  bios_roots:string[]; save_roots:string[]; download_root:string };
export type Release = { id: string; source_id: string; source_label?:string; kind: string; label?:string; version: string; display_title?:string; raw_title?:string; edition_tags?:string[]; size: number|null; url: string; sha256: string;
  source_identities?:{id:string;label:string}[];source_state?:'known'|'multiple'|'unknown';source_selection_required?:boolean;
  regions?:string[]; languages?:string[]; artifact_count?:number; direct_artifact_count?:number;
  supplemental_artifact_count?:number;representation?:string;source_filename_label?:string;
  availability?:{state?:string;reason?:string|null}; downloads_path?:string; supplements_path?:string };
export type StoreSupplement = {id:string;kind:'update'|'dlc';title:string;filename:string;
  declared_size:number|null;size_exact:boolean;source:string;source_id:string;ambiguous:boolean;
  duplicate_reference_count:number;provenance:string;preflight_available:boolean;downloads_path:string};
export type StoreSupplementPage = {schema:'gamesourcehub-rom-supplements-v1';items:StoreSupplement[];
  total:number;next_offset:number|null;kind:string;release_id:string;game_id:string;
  catalog_revision:string;provider_diagnostic?:ProviderDiagnostic;error?:string};
export type GameSupplement = {id:string;kind:'update'|'dlc';carrier_release_id:string;carrier_has_base_file:boolean;
  carrier_supplement_only:boolean;title:string;filename:string;source:string;source_id:string;automatic_install:boolean;
  preflight_available:boolean;version:string;version_number:number|null;title_id:string;base_title_id:string;
  version_verified:boolean;match:'same'|'other'|'unknown';newer:boolean|null;reason:string;installed?:boolean};
export type GameSupplementPreview = {allowed:boolean;blockers:string[];notices:string[];kind:string;version:string;
  emulator:string;base_title_id:string;source:string;filename:string;host:string;preview_token:string};
export type GameSupplementRemoval = {allowed:boolean;blockers:string[];notices:string[];files:string[];missing:string[];
  shared:string[];keys:string[];bytes:number;kind:string;version:string;preview_token:string};
export type GameSupplements = {romId:string;items:GameSupplement[];total:number;next_offset?:number|null;game_id?:string;
  catalog_revision?:string;counts?:{update:number;dlc:number};latest_update_version?:string;error?:string;
  romdeck_installed?:{supplement_id:string;kind:string;version:string;file:string;installed_at:number}[];
  installed:{title_id:string;base_title_id:string;version_number:number|null;file_version_number?:number|null;update_label?:string;packed?:boolean;loose_updates?:{file:string;version_number:number|null}[];version:string;system:string}};
export type StoreSupplementPreview = {schema:'gamesourcehub-rom-supplement-download-v1';release_id:string;
  supplement_id:string;game_id:string;kind:string;provider_authorized:boolean;acquisition_allowed:boolean;
  consent_required:boolean;download_ready:boolean;automatic_install_supported:false;install_adapter:string;
  install_reason:string;base_version:string;result_version:string;content_verified:boolean;
  source_identity:{id:string;label:string;state:'known'|'multiple'|'unknown';scope:string;requires_selection:boolean;payload_verified:boolean};
  base_source_identity:{id:string;label:string;state:'known'|'multiple'|'unknown';scope:string;requires_selection:boolean;payload_verified:boolean};
  artifact:{id:string;filename:string;declared_size:number|null;size_exact:boolean;representation:string;
    source:string;requires_resolution:boolean;checksums:{algorithm:string;value:string;verified:boolean}[]};
  blockers:{code:string;detail:string;retryable:boolean}[]|string[];provider_diagnostic?:ProviderDiagnostic;
  starts_download:false;install_allowed:boolean;install_plan?:StoreInstallPreview};
export type ReadinessCheck = {
  id:string; label:string; status:'ready'|'not_required'|'missing'|'unverified';
  verified:boolean; blocking:boolean; detail:string; candidates?:string[];
  code?:string; owner?:'romdeck'|'gamesourcehub'|'emulator'|'user'|'launcher'; action?:string;
};
export type GameVersionRequirement = {
  id:string; kind:'launcher'|'mod'|'patch'|'online'; component:string;
  requiredVersion:string; source:string; enforcement:'block'|'warn';
  state:'compatible'|'incompatible'|'unknown'; blocking:boolean;
};
export type GameVersionCompatibility = {
  state:'not_required'|'compatible'|'incompatible'|'unknown'; blocking:boolean;
  installedVersion:string; installedVersionSource:string; reason:string;
  requirements:GameVersionRequirement[];
};
export type Readiness = {
  ready:boolean; launchable:boolean; verified:boolean;
  state:'ready'|'unverified'|'blocked'; reason:string; checks:ReadinessCheck[];
  feedback?:{code:string;owner:string;detail:string;action:string}[];
  emulator?:string; adapter?:string;
  versionCompatibility?:GameVersionCompatibility;
  achievements?:{state:'on'|'no_account'|'off'|'unknown';hardcore:boolean};
  retroarchMenu?:{menu:string;menuLabel:string;added:boolean;quit:string;quitLabel:string;quitCleared:boolean;playerQuit?:string;playerQuitLabel?:string;quitPressTwice:boolean};
  controls?:{id:'amiga-desktop';sticks:''|'left'|'right'|'both';leftClick:string[];rightClick:string[];keyboard:string[]};
  /** 30/12/2026 (field report): the last launch with this emulator crashed, and the emulator to try next. */
  lastCrash?:{signal:number;signalName:string;code:number;seconds:number;at:number;adapter:string;
    alternative:{adapter:string;choice:string;installed:boolean}|null};
  /** How to open the emulator's menu and quit, for the emulators the page had nothing for. */
  controlsHelp?:string[];
};
export type ControllerPlan = {
  detected:number; adapter:string; status:'blocked'|'single'|'ready'|'limited'|'setup_required';
  mode:string; maxLocalPlayers:number; gameMaxLocalPlayers:number; effectiveMaxLocalPlayers:number;
  setupRequired:boolean; note:string;
  canPrepare:boolean; canReorder:boolean; perPlayerLayouts:boolean; canCustomize:boolean; canTune:boolean;
  layouts:{id:string;label:string;note:string;maxPlayers?:number}[];
  configuration:{state:string;prepared:boolean;adapter?:string;adapterVersion?:string;players?:number;order?:number[];layout?:string;layouts?:string[];mappings?:string[];tunings?:ControllerTuning[];drifted?:boolean;canRollback?:boolean;updatedAt?:number};
  issues:{code:string;owner:string;detail:string}[];
};
export type ControllerTuning = {deadzone:number;invertY:boolean;rumble:boolean};
export type EmulatorUpdateRow = {adapter:string;label:string;kind:'portable'|'flatpak';installed:boolean;installed_version?:string;latest_version?:string;update_available:boolean;allowed:boolean;reason:string;app_id?:string};
export type EmulatorUpdates = {rows:EmulatorUpdateRow[];available:number;checkedAt:number};
// Audit: updates waiting for a first successful start (rollback offered), versions left, history lines.
export type EmulatorUpdateEvent = {kind:'update'|'rollback'|'confirmed';adapter:string;label:string;from:string;to:string;at:number;auto:boolean};
export type EmulatorUpdatePending = {adapter:string;label:string;from:string;to:string;at:number;auto:boolean;save_snapshot:string;can_rollback:boolean;reason:string;kind?:'portable'|'flatpak'};
export type EmulatorUpdateStatus = {pending:EmulatorUpdatePending[];held:Record<string,string>;history:EmulatorUpdateEvent[];confirm_seconds:number;unsigned_delay_hours:number};
export type EmulatorFrequency = 'startup' | 'daily' | 'never';
export type ControllerPrepareResult = {ok:boolean;state:string;prepared?:boolean;adapter?:string;adapterVersion?:string;players?:number;order?:number[];layout?:string;layouts?:string[];mappings?:string[];tunings?:ControllerTuning[];reason?:string;restored?:boolean;unchanged?:boolean};
export type ControllerOverlay = {active:boolean;romId:string;title:string;adapter:string;canQueue:boolean;
  configuration:ControllerPlan['configuration'];applyMode:'after_emulator_exit';
  pending:{queued:boolean;mappings:string[];lastError:string;attempts:number;exhausted?:boolean;queuedAt?:number;updatedAt?:number}};
/** 25/12/2026: one status per console with games (autopilot.py) and the action that fixes it. */
export type AutopilotFixKind = 'none'|'prepare'|'open_system'|'open_bios'|'retry'|'downloads';
export type SystemStatus = {system:string;label:string;games:number;
  status:'ready'|'unverified'|'emulator_missing'|'emulator_unconfigured'|'emulator_unavailable'|'bios_missing'|'blocked'|'busy'|'error';
  message:string;missing_bios:string[];bios_one_suffices?:boolean;emulator?:string;progress?:number;error?:string;action?:string;
  fix:{kind:AutopilotFixKind;job_id?:string}};
export type SystemsStatus = {systems:SystemStatus[];summary:{systems:number;ready:number;busy:number;attention:number;preparable:number}};
export type AutopilotStep = {system:string;label:string;action:'install'|'configure';emulator?:string;source?:string;version?:string;size?:number};
/** 30/12/2026: every console that got new games in the last scan, and what ROMDeck did for it. */
export type SetupArrival = {system:string;label:string;games:number;status:'ready'|'configured'|'to_configure'|'no_emulator';adapter?:string;core?:string};
export type SetupSuggestion = {system?:string;label?:string;games?:number;arrivals?:SetupArrival[]};
export type AutopilotPreview = {steps:AutopilotStep[];manual:{system:string;label:string;status:string;message:string;missing_bios:string[]}[];
  place_bios:boolean;preview_token:string;summary:SystemsStatus['summary']};
export type GameAutofix = {repaired:('rom_relinked'|'emulator_configured')[];state:string;launchable:boolean;
  remaining:{code:string;detail:string;action:string;fix:'open_bios'|'open_system'|'open_game'}[]};
export type EmulatorInstallPreview = {
  allowed:boolean;system:string;adapter?:string;app_id?:string;source?:string;
  remote_required?:boolean;runtime_missing?:boolean;already_detected?:boolean;already_installed?:boolean;
  blockers:string[];preview_token:string;
  backend?:string;version?:string;variant?:string;target?:string;size?:number;sha256?:string;repair?:boolean;space_needed?:number;space_free?:number;space_warning?:string;
  choices:{adapter:string;app_id:string;already_detected:boolean;source?:string;backend?:string;version?:string;variant?:string;repair?:boolean}[];
};
export type EmulatorUpdatePreview = {allowed:boolean;system:string;adapter?:string;app_id?:string;source?:string;
  update_available:boolean;installed_version?:string;installed_commit?:string;latest_commit?:string;
  blockers:string[];preview_token:string};
export type PluginUpdateStatus = {current:string;latest:string|null;update_available:boolean;last_error:string;can_rollback:boolean;repo:string;base_url:string;
  checked_at:number;confirmation_token:string;release_title:string;release_summary:string;asset_name:string;asset_size:number;
  install_method?:'self'|'decky';asset_url?:string;asset_sha256?:string;plugin_name?:string};
// 21/12/2026: patches of the PS3 and Xbox 360 emulators for one game, by its serial; all off unless turned on.
export type GamePatch = { id:string; name:string; author:string; notes:string; patch_version:string; group:string; versions:string[]; enabled:boolean; forVersion:boolean; mine:boolean };
export type GamePatchList = { supported:boolean; console:string; serial:string; appVersion?:string; patches:GamePatch[]; list?:'cache'|'emulator'|'none'; configured?:boolean; canDownload?:boolean; licence?:string; origin?:string; checkedAt?:number; reason?:string };
// 21/12/2026: a ROM of the library for another plugin, placed by link or copy.
export type RomRequestCandidate = { rom_id:string; title:string; system:string; file_name:string; size:number; n64_order:string; match:'system'|'digest'; digest_kind:string };
export type RomRequestResult = { version:number; status:'ok'|'refused'; error?:string; message?:string; system?:string; digest?:string; candidates?:RomRequestCandidate[]; truncated?:boolean; skipped_folders?:number };
export type RomPlacement = { version:number; status:'ready'|'placed'|'already'|'refused'; error?:string; message?:string; method?:'link'|'copy'|'copy_converted'; rom_id?:string; title?:string; system?:string; path?:string; file_name?:string; size?:number; n64_order?:string; create_folders?:number; same_disk?:boolean };
// 21/12/2026: native PC ports of a game the player owns (local catalogue; installed later by the console's store).
export type NativePort = { id:string; name:string; game:string; system:string; projectUrl:string; licence:string; licenceAssets:string; linux:'release'|'source'|'experimental'; recommended:boolean;
  rom:{ expectedName:string; folder:string; pickedByPort:boolean; format:string; n64Ids:string[]; regions:string[]; serials:string[]; versions:string[]; hashes:Record<string,string[]> };
  status?:'compatible'|'probable'|'other_version'; matchedVersion?:string };
export type NativePortList = { rom_id:string; available:boolean; ports:NativePort[]; otherVersions:NativePort[]; recommendPort:boolean; identity:{ system:string; serial:string; region:string; revision:number|null } };
// Optional RomM server (19/12/2026): invisible until configured; the token is typed once and never read back.
export type DebridStatus = { configured:boolean; provider?:string; name?:string; saved_at?:number; key?:'configured'; tested?:boolean; providers:[string,string][] };
export type RommStatus = { configured:boolean; address?:string; secure?:boolean; local?:boolean; token?:'configured'; version?:string; platforms?:number };
export type RommPlatform = { id:number; name:string; slug:string; system:string; systemName:string; games:number };
export type RommGame = { id:number; name:string; file:string; size:number; platformId:number; multiple:boolean };
export type RommGamePage = { items:RommGame[]; total:number; offset:number; limit:number };
export type DriveCollection = { label:string; base:string; roms:string; layout:string; external:boolean; disk?:'ssd'|'hdd'|'sd'|''; games:number; consoles:number; systems:string[]; complete:boolean; imported:boolean };
export type SystemAssetType = 'bios'|'firmware'|'utility'|'decryption_keys'|'support_files';
export type ProviderDiagnostic = {v:number;started_utc:string;finished_utc:string;operation_id:string;
  phase:string;attempt:number;method:string;route:string;http_status:number|null;trace_id:string;
  trace_unavailable:boolean;server_version:string;error_code:string;retryable:boolean;
  refresh_required:boolean;retry_after_s:number|null;network_ms:number;server_ms:number|null;local_error_type:string};
export type SystemImportContract = {schema:'gamesourcehub-system-import-v1';contract_version:1;protocol:string;execution_owner:string;status:string;
  automatic_execution_supported:boolean;starts_import:boolean;client_import_authorized:boolean;client_adapter_required:boolean;
  client_payload_verification_required:boolean;client_runtime_validation_required:boolean;platform:string;emulator:string;adapter_id:string;packaging:string;
  profiled_version:string;required_by_source:boolean;optional:boolean;
  destination:{logical_base:string;filename:string;source_relative_path:string;packaging_resolution_required:boolean;absolute_path_provided:boolean;writable:boolean};
  validation:{file_hashes:{algorithm:string;value:string;verified:boolean;scope:string}[];size:number|null;format:string;reject_unexpected_paths:boolean;preserve_existing_files:boolean;client_runtime_verification_required:boolean;contents_in_logs_allowed:boolean};
  workflow:string[];firmware_requires_keys_first:boolean;keys_must_cover_firmware_generation:boolean;content_verified:boolean;runtime_compatibility_verified:boolean};
export type SystemPreparation = {contract_version:number|null;execution_owner:string;action:string;provider_authorized:boolean;acquisition_allowed:boolean;
  client_payload_verification_required:boolean;client_runtime_validation_required:boolean;preserve_existing_files:boolean;ready_must_be_computed_locally:boolean;
  steps:string[];import_contract:SystemImportContract|Record<string,never>};
export type SystemAsset = {id:string;title:string;system:string;emulator?:string;source_id?:string;content_type:SystemAssetType;content_label:string;content_verified:boolean;install_supported:boolean;regions:string[];availability:{state?:string};
  expected_path?:string;expected_path_base?:string;file_hashes?:{algorithm:string;value:string;verified:boolean}[];
  asset_version?:{label:string;scheme:string;components:number[];comparison_scope:string;provenance:string;payload_verified:boolean;conflict:boolean;console_model:string;region:string;romver:string};
  asset_dates?:Record<string,{value:string;precision:string;meaning:string;provenance:string;payload_verified:boolean}>;profiled_version?:string;
  acquisition?:string;redistribution?:string;required?:boolean|null;optional?:boolean|null;
  requirement_logic?:string;note?:string;note_language?:string;user_summary?:string;candidate_count?:number;download_available?:boolean;automatic_ready_evaluation?:boolean};
export type SystemAssetInstallPreview = {allowed:boolean;blockers:string[];requirement_id:string;title:string;system:string;emulator:string;
  content_type:string;source_id:string;version:string;candidate_id:string;filename:string;size:number;sha256:string;target:string;
  acquisition_allowed:boolean;acquisition_plan_available:boolean;provider_acquisition_authorized:boolean;preparation:SystemPreparation|Record<string,never>;
  authorization_allowed?:boolean;authorization_meaning?:string;adapter?:string;protocol?:string;runtime_validation_required?:boolean;
  provider_diagnostic?:ProviderDiagnostic;
  system_catalog_revision:string;preview_token:string};
export type SystemAssetImportPreview = {allowed:boolean;blockers:string[];requirement_id:string;title:string;system:string;emulator:string;
  content_type:SystemAssetType;source_id:string;version:string;source:string;source_size:number;sha256:string;
  target:string;verified:boolean;adapter?:string;protocol?:string;runtime_validation_required?:boolean;
  verification_state:'verified'|'hash_matched_unverified'|'structurally_valid_user_dump';catalog_revision:string;preview_token:string};
export type StoreInstallPreview = {allowed:boolean;blockers:string[];consequences?:number;blocked_host?:string;release_id:string;game_id:string;system:string;
  content_type:string;artifact_kind:'base'|'update'|'dlc';install_adapter:string;base_version:string;
  title:string;source_id:string;source_label:string;version:string;filename:string;size:number;sha256:string;
  target:string;catalog_revision:string;acquisition_status:string;redistribution_status:string;license:string;
  content_verified:boolean;payload_verified:boolean;download_readiness_checked:boolean;
  resolution_state:'direct'|'required'|'ready'|'interactive_required'|'not_ready';
  resolution_detail?:{client_resolution_required:boolean;client_resolution_supported:boolean;provider_resolution_failure?:{code?:string;scope?:string}};
  emulator_requirement:{action:'use_installed'|'install'|'blocked';system:string;adapter:string;app_id:string;source:string;remote_required:boolean;already_detected:boolean};
  system_asset_requirements:SystemAssetInstallPreview[];
  system_asset_alternative_groups:{id:string;required:boolean;selected_requirement_id:string;candidate_total:number;preselected_reason?:''|'model'|'installed_region'|'open_source'|'installed'|'latest'|'local_firmware';satisfied_locally?:boolean;candidates:{requirement_id:string;title:string;region_matches_game:boolean|null;regions:string[];installed_locally?:boolean;model_matches_game?:boolean;world_region?:boolean;open_source?:boolean;note?:string}[]}[];
  version_requirements:{kind:'launcher'|'mod'|'patch'|'online';component:string;requiredVersion:string;source:string;enforcement:'block'|'warn'}[];
  provider_diagnostic?:ProviderDiagnostic;
  preview_token:string};
export type StoreAcquisitionPreview = {allowed:boolean;blockers:string[];notices?:string[];release_id:string;game_id:string;system:string;
  catalog_revision:string;provider_authorized:boolean;installation_authorized:boolean;installation_verified:boolean;
  authorization_scope:string;consent_required:boolean;selection_required:boolean;artifact_id:string;mode:string;
  filename:string;expected_sha256:string;expected_size:number;resolution_state:'selection_required'|'direct'|'ready'|'interactive_required'|'not_ready';
  resolution_detail?:{client_resolution_required:boolean;client_resolution_supported:boolean;provider_resolution_failure?:{code?:string;scope?:string}};
  candidates:{artifact_id:string;mode:'direct_candidate'|'resolve_candidate';source:string;filename:string;representation:string;
    expected_sha256:string;expected_size:number;requires_resolution:boolean}[];
  inspection:{kind:string;member_count:number;member_extensions:string[];members:{name:string;size:number}[];members_truncated:boolean;inspection_scope:string;member_inspection_required:boolean;content_type:string;http_status:number;metadata_bytes:number;payload_verified:boolean;starts_payload_download:boolean;provider_diagnostic?:ProviderDiagnostic};
  emulator_requirement:{action:'use_installed'|'install'|'blocked';system:string;adapter:string;app_id:string;source:string;remote_required:boolean;already_detected:boolean;requires_core_selection?:boolean};
  core_requirement:{action:'use_installed'|'install'|'blocked';core_id:string;component_id:string;source:string;already_detected:boolean;version?:string;archive_size?:number;catalog_revision?:string;blockers:string[]};
  system_asset_requirements:(SystemAssetInstallPreview&{required?:boolean;already_installed?:boolean})[];
  system_asset_declarations:{requirement_id:string;title:string;content_type:string;required:boolean;optional:boolean;acquisition_allowed:boolean;content_verified:boolean;optional_reason?:string;note?:string}[];
  system_asset_alternative_groups:{id:string;required:boolean;selected_requirement_id:string;candidate_total:number;preselected_reason?:''|'model'|'installed_region'|'open_source'|'installed'|'latest'|'local_firmware';satisfied_locally?:boolean;candidates:{requirement_id:string;title:string;region_matches_game:boolean|null;regions:string[];installed_locally?:boolean;model_matches_game?:boolean;world_region?:boolean;open_source?:boolean;note?:string}[]}[];
  local_firmware?:{code:string;requirement_id:string;verified:boolean;provider_listed:boolean}|Record<string,never>;
  provider_requirements_status?:string;
  selected_system_requirement_ids:string[];
  system_preparation:{provider_authorized:boolean;client_payload_verification_required:boolean;client_runtime_validation_required:boolean;preserve_uncertified_dependencies:boolean};
  provider_diagnostic?:ProviderDiagnostic;
  preview_token:string};
export type SteamPreview = {
  ok:boolean; allowed:boolean; reason?:string; rom_id?:string; title?:string;
  executable?:string; start_dir?:string; args?:string[]; system?:string;
  payload_sha256?:string; readiness:Readiness;
  mapping:{app_id:number;ownership:'managed'|'linked';payload_sha256:string;updated_at:number}|null;
};
export type DownloadCleanupPreview = {
  include_unfinished:boolean; total_bytes:number; removable_count:number; removable_bytes:number; shared_bytes?:number; preview_token:string;
  summary:Partial<Record<'imported'|'active'|'resumable'|'unknown'|'protected',{count:number;bytes:number}>>;
  largest:{label:string;state:string;bytes:number}[];
};
export type SettingsImportPreview = {path:string;token:string;exported_at:number;settings:{key:string;state:'apply'|'unchanged'|'refused';reason?:string}[];profiles:{system:string;state:'apply'|'refused';reason?:string}[]};
/** Audit: the netplay launch and shortcut requests still waiting, each with its nonce. */
export type PendingLaunch = { appId: number; romId: string; mode: string; nonce: string };
export type PendingShortcut = { romId: string; nonce: string; reason?: 'join' };
export type PendingRequests = { launch: PendingLaunch | null; shortcut: PendingShortcut | null };
export type LibraryDuplicates = {count:number;groups:{system:string;title:string;bytes:number;copies:{romId:string;title:string;path:string;bytes:number;present:boolean;launches:number;lastLaunched:number}[]}[]};
export type LaunchNotice = {active:boolean;romId?:string;title?:string;kind?:string;message?:string;at?:number;openEmulator?:{appId:string;adapter:string}};
export type BackupCleanupPreview = {
  include_games:boolean; total_bytes:number; removable_count:number; removable_bytes:number; preview_token:string;
  summary:{kind:'schema'|'game'|'saves'|'controllers';state:'kept'|'removable'|'optional'|'protected'|'listed';count:number;bytes:number}[];
  games:{label:string;bytes:number;state:string}[];
};
export type UninstallPreview = {
  ok:boolean;allowed:boolean;reason:string;blockers:string[];rom_id:string;title:string;
  system:string;bytes:number;freed_bytes?:number;managedFile:boolean;preview_token:string;
  steam:{app_id:number;ownership:'managed'|'linked'}|null;
  requiresManagedSteamRemoval:boolean;linkedShortcutPreserved:boolean;preserves:string[];
  vita3kCopy?:{titleId:string;path:string;bytes:number}|null;
  /** 30/12/2026: the controller profile ROMDeck prepared for this game is restored with the uninstall. */
  restoresControllerProfile?:boolean;
};
export type GameDiagnosticExport = {file:string;filename:string;bytes:number;schema:string;readinessState:string;feedbackCount:number};
export type LaunchExit = {signal:number;signalName:string;code:number;seconds:number;at:number;crashed:boolean;stopped:boolean};
export type LaunchOutput = {rom_id:string;available:boolean;lines:string[];truncated:boolean;modified:number;exit?:LaunchExit};
/** The last RetroArch network session of a game (host or guest): which player this console was (netplay_log.py). */
export type NetplaySessionRole = {player:number|null;players:number[];spectator:boolean;inferred:boolean;source:string};
export type NetplaySessionLog = {rom_id:string;available:boolean;mode:'host'|'join'|'';started:number;modified:number;
  role:NetplaySessionRole|null;others:number[];state:'connected'|'connecting'|'waiting'|'disconnected'|'failed'|'unknown';
  events:{kind:string;players?:number[];error?:boolean}[];lines:string[];errors:string[];truncated:boolean};
export type GameEmulatorOptions = {romId:string;system:string;scope:'game'|'system'|'none';selectedAdapter:string;
  selectedCore:string;retroarchInstalled:boolean;
  coreOptions:{id:string;label:string;filename:string;systems:string[];selected:boolean}[];
  options:{adapter:string;backend:string;choice?:string;selected:boolean;autoProfile:boolean;romdeckPortable?:boolean}[]};
export type SystemRetroarchOptions = {system:string;retroarchInstalled:boolean;selectedCore:string;
  coreOptions:{id:string;label:string;filename:string;systems:string[];selected:boolean}[];
  render?:''|'sharp'|'smooth'|'crt';crtAvailable?:boolean};
export type SettingChanges = { [id: string]: string };
export type EmulatorSetting = {id:string;label:string;value:string;valueLabel:string;known:boolean;choices:{value:string;label:string}[];nativeHeight?:number};
export type EmulatorSettings = {adapter:string;label:string;available:boolean;reason:string;backup:boolean;settings:EmulatorSetting[]};
export type EmulatorSettingsPlan = {adapter:string;label:string;changes:{id:string;label:string;from:string;to:string;value:string}[];allowed:boolean;reason:string;preview_token:string};
export type CoreComponent = {id:string;core_id:string;filename:string;systems:string[];name:string;version:string;
  license:string;architecture:string;abi:string;archive_size:number;payload_verified:boolean;elf_verified:boolean;
  runtime_verified:boolean;installed:boolean};
export type CoreComponentPreview = {allowed:boolean;blockers:string[];component_id:string;system:string;core_id:string;
  name:string;version:string;license:string;archive_size:number;file_size:number;filename:string;
  runtime_verified:boolean;runtime_test_required:boolean;provider_diagnostic?:ProviderDiagnostic;preview_token:string};
export type GameSaves = {source:string;sourceMissing:boolean;
  candidates:{id:string;path:string;label:string;root:string;suggested?:boolean}[];
  snapshots:{id:string;createdAt:number;bytes:number;reason:'manual'|'pre-restore'}[];
  /** what the copy of the saves holds for this game (standalone emulators). */
  exact?:{state:''|'linked'|'retroarch'|'exact'|'none'|'over';files:number;shared?:number}};
export type SaveRestorePreview = {id:string;files:number;bytes:number;bytesUncompressed:number;
  sha256:string;previewToken:string;source:string;backupBeforeRestore:true;expiresIn:number};

export type DecklinkInviteStep = { id:string; label:string; state:'ready'|'missing'|'blocked'|'unknown'|'unavailable'|'adapter_required'; detail:string; blocking:boolean };
export type DecklinkInviteReadiness = { contractVersion:number; romId:string; steamAppId:number|null; adapter:string; transport:string; mode:string; canInvite:boolean; state:'hostable'|'blocked'|'awaiting_session_adapter'; reason:string; steps:DecklinkInviteStep[] };

/** Kyty PS5-Native (29/11/2026): its state, read by ROMDeck without writing anything; its plugin does the rest. */
export type KytyStatus = { pinned:{release:string;url:string;sha256:string;size:number;license:string;source:string;name:string};
  ps5_apu:boolean; plugin_installed:boolean; plugin_release:string; emulator_installed:boolean; emulator_version:string;
  kernel:{key:string;label:string;want:string;active:string;ok:boolean}[]; kernel_ok:boolean; games_dir:string; games:number; games_dir_shared?:boolean; games_dir_suggested?:string;
  video_memory?:{vram_mib?:number;gtt_mib?:number;gtt_wanted_mib?:number;gtt_short?:boolean} };
// 25/12/2026: md5/size of the reference dump, whether the console runs without it, the games waiting for it, and
// where a copy ROMDeck gathered came from.
export type BiosRow={filename:string;found:boolean;note:string;one_suffices?:boolean;other_name?:string;md5?:string;size?:number;
  optional?:boolean;needed?:boolean;game_count?:number;games?:string[];collected_from?:string};

export const rpc = {
  health: withTimeout(callable<[],Overview>('health')),
  retryService: withTimeout(callable<[],ServiceStatus>('retry_service')),
  settings: callable<[],Config>('get_settings'),
  set: callable<[key: string,value: unknown],{key:string,value:unknown}>('set_setting'),
  publicLobbyPings: callable<[rom_id:string],{romId:string;pings:Record<string,number|null>}>('get_public_lobby_pings'),
  friendVersion: callable<[game_id:string],FriendVersion>('get_friend_version'),
  shortcutsToCreate: callable<[],string[]>('get_shortcuts_to_create'),
  steamPageInfo: callable<[app_id:number],SteamPageInfo>('get_steam_page_info'),
  steamIcon: callable<[rom_id:string],{ok:boolean;path?:string;asset_key?:string;error?:string}>('get_steam_icon'),
  dolphinNetplayStart: callable<[rom_id:string],{ok:boolean;state:string}>('dolphin_netplay_start'),
  phoneEntryStart: callable<[purpose:string],{id:string;url:string;label:string;expiresIn:number}>('phone_entry_start'),
  phoneEntryStatus: callable<[entry_id:string],{status:string;value?:string}>('phone_entry_status'),
  phoneEntryStop: callable<[entry_id:string],{stopped:boolean}>('phone_entry_stop'),
  configureDetectedStorage: callable<[roms:string],{ok:boolean;candidate:Overview['storage_candidates'][number];settings:Partial<Config>}>('configure_detected_storage'),
  systems: callable<[],SystemInfo[]>('list_systems'),
  library: callable<[query: string,system: string,limit: number,offset: number,presence: ''|'present'|'missing'|'uninstalled',quick?: string],Rom[]>('get_library'),
  libraryCount: callable<[query: string,system: string,presence: ''|'present'|'missing'|'uninstalled',quick?: string],{total:number}>('get_library_count'),
  recentGames: withTimeout(callable<[limit:number],Rom[]>('get_recent_games')),
  libraryItem: callable<[rom_id:string],Rom>('get_library_item'),
  locateMissing: callable<[rom_id:string],MissingRomSearch>('locate_missing_rom'),
  relinkMissing: callable<[rom_id:string,token:string],{ok:boolean;rom_id:string;path:string}>('relink_missing_rom'),
  refreshGameMetadata: callable<[rom_id:string],GameMetadataRefresh>('refresh_game_metadata'),
  catalog: callable<[query: string,system: string,limit: number,offset: number],CatalogEntry[]>('get_catalog'),
  storeStatus: callable<[],StoreStatus>('get_store_status'),
  storeGames: callable<[query: string,system: string,region: string,language: string,source:string,genre:string,sort: 'title'|'title_desc'|'variants'|'relevance',available_only:boolean,has_candidates:boolean,limit: number,offset: number,catalog_revision:string],StorePage>('get_store_games'),
  systemAssets: callable<[system:string,content_type:SystemAssetType,limit:number,offset:number,mine:boolean],{items:SystemAsset[];total:number;error?:string;notice?:string;emulatorFilter?:string}>('get_system_assets'),
  systemAssetPreview: callable<[requirement_id:string,system:string,content_type:SystemAssetType,emulator:string],SystemAssetInstallPreview>('preview_system_asset_install'),
  systemAssetInstall: callable<[requirement_id:string,preview_token:string,system:string,content_type:SystemAssetType,emulator:string],{job_id:string}>('install_system_asset'),
  systemAssetImportPreview: callable<[requirement_id:string,system:string,content_type:SystemAssetType,source_path:string],SystemAssetImportPreview>('preview_system_asset_import'),
  systemAssetImport: callable<[requirement_id:string,system:string,content_type:SystemAssetType,source_path:string,preview_token:string],{job_id:string}>('import_system_asset'),
  storeFacets: callable<[system?:string],{items:StoreFacet[];regions:StoreFacet[];languages:StoreFacet[];sources:StoreFacet[];genres:StoreFacet[];error?:string;offline_cached?:boolean}>('get_store_facets'),
  storeDetail: callable<[game_id:string,lang?:string],StoreDetail>('get_store_detail'),
  /** nova.stores revision 4 (23/12/2026): the Steam shortcut of a catalogue game's ROM (its dumps' ids) on the console, read only. */
  storeShortcut: callable<[game_ids:string[]],{appId:number;romId:string}>('get_store_shortcut'),
  storeSupplements: callable<[release_id:string,game_id:string,catalog_revision:string,source:string,kind:'all'|'update'|'dlc',limit:number,offset:number],StoreSupplementPage>('get_store_supplements'),
  gameSupplementPreview: callable<[rom_id:string,release_id:string,supplement_id:string,source_id:string],GameSupplementPreview>('preview_game_supplement'),
  gameSupplementInstall: callable<[rom_id:string,release_id:string,supplement_id:string,source_id:string,preview_token:string],{job_id:string}>('install_game_supplement'),
  gameSupplementRemovePreview: callable<[rom_id:string,supplement_id:string],GameSupplementRemoval>('preview_remove_game_supplement'),
  gameSupplementRemove: callable<[rom_id:string,supplement_id:string,preview_token:string],{job_id:string}>('remove_game_supplement'),
  gameSupplements: callable<[rom_id:string,kind:'all'|'update'|'dlc',offset:number],GameSupplements>('get_game_supplements'),
  storeSupplementPreview: callable<[release_id:string,supplement_id:string,system:string,game_id:string,catalog_revision:string,source:string],StoreSupplementPreview>('preview_store_supplement'),
  storeSupplementInstall: callable<[release_id:string,supplement_id:string,system:string,game_id:string,catalog_revision:string,source:string,preview_token:string],{job_id:string}>('install_store_supplement'),
  releases: callable<[game_id: string,kind: string,installed_source_id: string],Release[]>('get_releases'),
  scan: callable<[root: string],{job_id:string}>('start_scan'),
  refresh: callable<[force: boolean],{job_id:string}>('refresh_catalog'),
  jobs: withTimeout(callable<[],Job[]>('list_jobs')),
  cancel: callable<[id: string],{cancel_requested:boolean}>('cancel_job'),
  retry: callable<[id: string],{job_id:string}>('retry_job'),
  dismissJobs: callable<[ids: string[]],{dismissed:string[]}>('dismiss_jobs'),
  emulatorSettings: callable<[system:string],{system:string;emulators:EmulatorSettings[]}>('get_emulator_settings'),
  emulatorSettingsPreview: callable<[adapter:string,changes:SettingChanges],EmulatorSettingsPlan>('preview_emulator_settings'),
  emulatorSettingsApply: callable<[adapter:string,preview_token:string],{adapter:string;written:string[];changed:number}>('apply_emulator_settings'),
  emulatorSettingsRestorePreview: callable<[adapter:string],{adapter:string;label:string;files:{name:string;file:string;bytes:number}[];allowed:boolean;reason:string;preview_token:string}>('preview_emulator_settings_restore'),
  emulatorSettingsRestore: callable<[adapter:string,preview_token:string],{adapter:string;restored:string[]}>('restore_emulator_settings'),
  storeInstallPreview: callable<[release_id:string,system:string,game_id:string,source_id:string],StoreInstallPreview>('preview_store_release_install'),
  storeAcquisitionPreview: callable<[release_id:string,system:string,game_id:string,artifact_id:string,source_id:string,selected_requirement_ids:string[]],StoreAcquisitionPreview>('preview_store_release_acquisition'),
  acquireStore: callable<[release_id:string,system:string,game_id:string,artifact_id:string,preview_token:string,source_id:string,selected_requirement_ids:string[]],{job_id:string}>('acquire_store_release'),
  downloadStore: callable<[release_id:string,system:string,game_id:string,preview_token:string,source_id:string],{job_id:string}>('download_store_release'),
  install: callable<[path: string,system: string,replace: boolean,sha: string],{job_id:string}>('import_rom'),
  emulators: callable<[],{id:string;path:string;systems:string[];auto_profile:boolean}[]>('list_emulators'),
  pickedPathKind: callable<[path:string],{kind:'dir'|'file'|'missing';path:string}>('picked_path_kind'),
  chooseEmulator: callable<[system:string,executable:string,args:string[]],unknown>('choose_emulator'),
  autoEmulator: callable<[system:string],{status:string;system:string;adapter?:string;reason?:string;candidates?:string[]}>('auto_configure_emulator'),
  systemRetroarchCores: callable<[system:string],SystemRetroarchOptions>('get_system_retroarch_cores'),
  chooseSystemRetroarchCore: callable<[system:string,core_id:string],SystemRetroarchOptions>('choose_system_retroarch_core'),
  setSystemRender: callable<[system:string,profile:string],SystemRetroarchOptions>('set_system_render'),
  coreComponents: callable<[system:string],{items:CoreComponent[];total:number;error?:string}>('get_core_components'),
  coreComponentPreview: callable<[component_id:string,system:string],CoreComponentPreview>('preview_core_component_install'),
  coreComponentInstall: callable<[component_id:string,system:string,preview_token:string],{job_id:string}>('install_core_component'),
  gameEmulators: callable<[rom_id:string],GameEmulatorOptions>('get_game_emulators'),
  chooseGameEmulator: callable<[rom_id:string,adapter:string],GameEmulatorOptions>('choose_game_emulator'),
  chooseGameRetroarchCore: callable<[rom_id:string,core_id:string],GameEmulatorOptions>('choose_game_retroarch_core'),
  emulatorInstallPreview: callable<[system:string,adapter?:string],EmulatorInstallPreview>('preview_emulator_install'),
  emulatorInstall: callable<[system:string,preview_token:string],{job_id:string}>('install_emulator'),
  emulatorUpdatePreview: callable<[system:string],EmulatorUpdatePreview>('preview_emulator_update'),
  emulatorUpdate: callable<[system:string,preview_token:string],{job_id:string}>('update_emulator'),
  readiness: callable<[rom_id: string],Readiness>('game_readiness'),
  versionCompatibility: callable<[rom_id:string],GameVersionCompatibility>('get_game_version_compatibility'),
  setVersionRequirement: callable<[rom_id:string,requirement_id:string,kind:'launcher'|'mod'|'patch'|'online',component:string,required_version:string,source:string,enforcement:'block'|'warn'],GameVersionCompatibility>('set_game_version_requirement'),
  removeVersionRequirement: callable<[rom_id:string,requirement_id:string],{ok:boolean;removed:boolean;compatibility:GameVersionCompatibility}>('remove_game_version_requirement'),
  controllerPlan: callable<[rom_id:string,controller_count:number],ControllerPlan>('get_controller_plan'),
  controllerPrepare: callable<[rom_id:string,controller_count:number,controller_order:number[],controller_layout:string,controller_layouts:string[],controller_mappings:string[],controller_tunings:ControllerTuning[]],ControllerPrepareResult>('prepare_game_controllers'),
  controllerRollback: callable<[rom_id:string],ControllerPrepareResult>('rollback_game_controllers'),
  controllerForget: callable<[rom_id:string],ControllerPrepareResult>('forget_game_controllers'),
  kytyStatus: callable<[],KytyStatus>('get_kyty_status'),
  kytyCheckRelease: callable<[],{ok:boolean;error?:string;url?:string;sha256?:string;release?:string;name?:string;size?:number}>('check_kyty_release'),
  vita3kFirmware: callable<[],{installed:{firmware:boolean;fonts:boolean};packages:{firmware:string;fonts:string};installable:boolean;emulator:boolean}>('get_vita_firmware'),
  installVita3kFirmware: callable<[],{job_id:string}>('install_vita_firmware'),
  rpcs3Firmware: callable<[],{backend:'flatpak'|'native';installed:boolean;installedVersion:string;package:string;packageVersion:string;newer:boolean;installable:boolean;emulator:boolean}>('get_rpcs_firmware'),
  installRpcs3Firmware: callable<[],{job_id:string}>('install_rpcs_firmware'),
  controllerOverlay: withTimeout(callable<[controller_count:number,steam_appid:number],ControllerOverlay>('get_controller_overlay')),
  controllerOverlayQueue: callable<[rom_id:string,controller_mappings:string[]],ControllerOverlay['pending']>('queue_controller_overlay_mapping'),
  controllerOverlayCancel: callable<[rom_id:string],{ok:boolean;cancelled:boolean;queued:boolean}>('cancel_controller_overlay_mapping'),
  launch: callable<[rom_id: string],{pid:number}>('launch_game'),
  recordLaunch: callable<[rom_id:string],{ok:boolean;last_launched_at:number;launch_count:number}>('record_game_launch'),
  uninstallPreview: callable<[rom_id:string],UninstallPreview>('preview_uninstall_game'),
  forgetEntry: callable<[rom_id:string],{ok:boolean;forgotten:boolean;rom_id:string}>('forget_library_entry'),
  gamelistImportPreview: callable<[],GamelistImportPreview>('gamelist_import_preview'),
  gamelistImport: callable<[preview_token:string],{ok:boolean;imported:number;covers:number}>('gamelist_import'),
  localCover: callable<[rom_id:string],{dataUrl:string}>('get_local_cover'),
  gamelistForget: callable<[],{ok:boolean;removed:number}>('gamelist_forget'),
  xboxConvertPreview: callable<[rom_id:string],{allowed:boolean;blockers:string[];size_before:number;size_after:number;freed:number;free_space:number;preview_token:string}>('preview_xbox_disc_convert'),
  xboxConvert: callable<[rom_id:string,preview_token:string],{job_id:string}>('convert_xbox_disc'),
  gameMovePreview: callable<[rom_id:string,target:string],GameMovePreview>('preview_game_move'),
  gameMove: callable<[rom_id:string,target:string,preview_token:string],{job_id:string}>('move_game'),
  setEmulatorSaveFolder: callable<[emulator:string,folder:string],SaveLocations&{ok:boolean;copied:number;already_present:number;backup:string;saves:string;states:string}>('set_emulator_save_folder'),
  refreshMissingCovers: callable<[limit:number],{checked:number;refreshed:number;covers:number;updated?:{id:string;cover_url:string;steam_app_id:number|null;steam_ownership:string|null}[]}>('refresh_missing_covers'),
  saveLocations: callable<[],SaveLocations>('get_save_locations'),
  setRetroarchSaveRoot: callable<[path:string],SaveLocations&{ok:boolean;copied:number;already_present:number}>('set_retroarch_save_root'),
  defaultLocations: callable<[],DefaultLocations>('get_default_locations'),
  useDefaultLocations: callable<[],{ok:boolean;applied:Partial<Config>;defaults:DefaultLocations}>('use_default_locations'),
  downloadCleanupPreview: callable<[include_unfinished:boolean],DownloadCleanupPreview>('preview_download_cleanup'),
  cleanDownloads: callable<[preview_token:string,include_unfinished:boolean],{ok:boolean;removed:number;freed_bytes:number;skipped:string[]}>('clean_downloads'),
  launchNotice: withTimeout(callable<[],LaunchNotice>('get_launch_notice')),
  dismissLaunchNotice: callable<[at:number],{ok:boolean}>('dismiss_launch_notice'),
  driveCollections: callable<[],DriveCollection[]>('get_drive_collections'),
  gamePatches: callable<[rom_id:string],GamePatchList>('get_game_patches'),
  refreshGamePatches: callable<[rom_id:string],GamePatchList>('refresh_game_patches'),
  setGamePatch: callable<[rom_id:string,patch_id:string,enabled:boolean],GamePatchList>('set_game_patch'),
  findRomsForRequest: callable<[system:string,digest:string],RomRequestResult>('find_roms_for_request'),
  previewRomPlacement: callable<[rom_id:string,root:string,folder:string,file_name:string,allow_link:boolean,n64_order:string],RomPlacement>('preview_rom_placement'),
  placeRomForRequest: callable<[rom_id:string,root:string,folder:string,file_name:string,allow_link:boolean,n64_order:string],RomPlacement>('place_rom_for_request'),
  nativePorts: callable<[rom_id:string],NativePortList>('get_native_ports'),
  nativePortCatalogue: callable<[system:string],{version:number; ports:NativePort[]}>('get_native_port_catalogue'),
  debridStatus: callable<[],DebridStatus>('get_debrid_status'),
  setDebridKey: callable<[provider:string,key:string],DebridStatus>('set_debrid_key'),
  testDebridKey: callable<[],DebridStatus>('test_debrid_key'),
  forgetDebridKey: callable<[],DebridStatus>('forget_debrid_key'),
  finishDebridPhoneEntry: callable<[entry_id:string],{status:string; reason?:string; debrid?:DebridStatus}>('finish_debrid_phone_entry'),
  rommStatus: callable<[],RommStatus>('get_romm_status'),
  setRommServer: callable<[address:string,token:string],RommStatus>('set_romm_server'),
  forgetRommServer: callable<[],RommStatus>('forget_romm_server'),
  rommPlatforms: callable<[],{platforms:RommPlatform[]}>('get_romm_platforms'),
  rommGames: callable<[platform_id:number,query:string,offset:number],RommGamePage>('get_romm_games'),
  installRommGame: callable<[romm_id:number],{job_id:string}>('install_romm_game'),
  importDriveCollection: callable<[roms:string],{ok:boolean;roms:string;games:number;job_id:string}>('import_drive_collection'),
  setupSuggestion: callable<[],SetupSuggestion>('get_setup_suggestion'),
  systemsStatus: callable<[],SystemsStatus>('get_systems_status'),
  previewAutopilot: callable<[system?:string],AutopilotPreview>('preview_autopilot'),
  startAutopilot: callable<[preview_token:string],{job_id:string}>('start_autopilot'),
  autofixGame: callable<[rom_id:string],GameAutofix>('autofix_game'),
  answerSetupSuggestion: callable<[system:string,answer:'configure'|'later'|'cancel'],{ok:boolean}>('answer_setup_suggestion'),
  closeOpenEmulator: callable<[romId:string],{ok:boolean;forced:boolean;appId:number}>('close_open_emulator'),
  libraryDuplicates: callable<[],LibraryDuplicates>('get_library_duplicates'),
  backupCleanupPreview: callable<[include_games:boolean],BackupCleanupPreview>('preview_backup_cleanup'),
  cleanBackups: callable<[preview_token:string,include_games:boolean],{ok:boolean;removed:number;freed_bytes:number;skipped:string[]}>('clean_backups'),
  recentlyAdded: callable<[limit:number],Rom[]>('get_recently_added'),
  uninstall: callable<[rom_id:string,preview_token:string,steam_removed:boolean],{ok:boolean;uninstalled:boolean;bytes:number;steamRemoved:boolean;linkedShortcutPreserved:boolean;preserved:string[];cleanupPending:boolean;vita3kCopyRemoved?:number;vita3kCopyError?:string}>('uninstall_game'),
  gameSaves: callable<[rom_id:string],GameSaves>('get_game_saves'),
  setGameSaveSource: callable<[rom_id:string,source:string],GameSaves>('set_game_save_source'),
  createGameSaveSnapshot: callable<[rom_id:string],GameSaves>('create_game_save_snapshot'),
  saveRestorePreview: callable<[rom_id:string,snapshot_id:string],SaveRestorePreview>('preview_game_save_restore'),
  restoreGameSave: callable<[rom_id:string,snapshot_id:string,preview_token:string],{ok:boolean;restored:string;files:number;backup:string;state:GameSaves}>('restore_game_save_snapshot'),
  steamPreview: callable<[rom_id:string],SteamPreview>('preview_steam_shortcut'),
  steamCommit: callable<[rom_id:string,app_id:number,ownership:'managed'|'linked',payload_sha256:string],{ok:boolean;app_id:number;ownership:string}>('commit_steam_shortcut'),
  steamForget: callable<[rom_id:string],{ok:boolean;forgotten:boolean}>('forget_steam_shortcut'),
  steamRemoved: callable<[rom_id:string,app_id:number],{ok:boolean;removed:boolean;app_id:number}>('confirm_managed_steam_shortcut_removed'),
  steamArtwork: callable<[rom_id:string,kind:string,known_asset_key:string],{ok:boolean;error?:string;app_id?:number;unchanged?:boolean;asset_key?:string;image_type?:string;base64?:string;system?:string;system_label?:string;title?:string;box_art?:boolean}>('get_steam_artwork'),
  exportSettings: callable<[],{path:string;settings:number;profiles:number}>('export_settings'),
  previewSettingsImport: callable<[path:string],SettingsImportPreview>('preview_settings_import'),
  importSettings: callable<[path:string,token:string],{settings:number;profiles:number}>('import_settings'),
  steamCollectionRows: callable<[],{app_id:number;system:string;label:string}[]>('get_steam_collection_rows'),
  presence: withTimeout(callable<[steam_appid:number,controller_count:number,steam_running:boolean],PresenceDetail>('get_presence')),
  decklinkActivity: callable<[steam_appid:number,controller_count:number],unknown>('get_decklink_activity'),
  decklinkJoin: callable<[request:unknown],unknown>('join_decklink_session'),
  pendingRequests: callable<[],PendingRequests>('get_pending_requests'),
  // 08/12/2026: the page could not make the shortcut a DeckLink join waits for; the join stops and says why.
  reportShortcutRequest: callable<[rom_id:string,nonce:string,error:string],{ok:boolean}>('report_shortcut_request'),
  netplayHost: callable<[rom_id:string],{ok:boolean;appId:number}>('netplay_host'),
  // PSP by Internet: PPSSPP's public relay (23/11/2026).
  netplayHostInternet: callable<[rom_id:string],{ok:boolean;appId:number}>('netplay_host_internet'),
  // Public rooms and servers of the game's emulator (request 22/11 21:10 UTC, public_lobbies.py).
  publicLobbies: callable<[rom_id:string],PublicLobbies>('get_public_lobbies'),
  joinPublicLobby: callable<[rom_id:string,row_id:string],{ok:boolean;appId:number;adapter:string;name:string;hint?:string}>('join_public_lobby'),
  dolphinNetplayOpen: callable<[rom_id:string,nick:string],{ok:boolean;appId:number}>('dolphin_netplay_open'),
  decklinkInviteReadiness: callable<[rom_id:string],DecklinkInviteReadiness>('get_decklink_invite_readiness'),
  hash: callable<[rom_id: string],{sha256:string}>('hash_rom'),
  verifyLibrary: callable<[],{job_id:string}>('verify_library'),
  verifyRom: callable<[rom_id: string],{job_id:string}>('verify_rom'),
  pin: callable<[rom_id:string,source_id:string],unknown>('pin_source'),
  bios: callable<[system:string],BiosRow[]>('check_bios'),
  diagnose: callable<[],{file:string;bytes:number}>('create_diagnostic'),
  gameDiagnostic: callable<[rom_id:string,controller_count:number],GameDiagnosticExport>('export_game_diagnostic'),
  gameLaunchOutput: callable<[rom_id:string],LaunchOutput>('game_launch_output'),
  getNetplaySessionLog: callable<[rom_id:string],NetplaySessionLog>('get_netplay_session_log'),
  emulatorUpdatesCheck: callable<[],EmulatorUpdates>('check_emulator_updates'),
  emulatorsUpdateAll: callable<[automatic: boolean],{job_id:string;count:number;disabled?:boolean;deferred?:{adapter:string;reason:string}[]}>('update_all_emulators'),
  emulatorUpdateStatus: callable<[],EmulatorUpdateStatus>('get_emulator_update_status'),
  emulatorRollback: callable<[adapter: string],{job_id:string}>('rollback_emulator'),
  updateStatus: callable<[],PluginUpdateStatus>('get_plugin_update_status'),
  updateCheck: callable<[],PluginUpdateStatus>('check_plugin_update'),
  updateInstall: callable<[tag:string,confirmation_token:string],{ok:boolean;installed:string;restart_required:boolean}>('install_plugin_update'),
  updateRollback: callable<[],{ok:boolean;restart_required:boolean}>('rollback_plugin_update'),
};
