// Steam's internals, through one module only (20/12/2026; idea taken from the
// MIT module of the same name in ConsoleDeck, NovaHome, MediaDeck and GameDeck, rewritten for ROMDeck).
//
// Until the console switches Steam client, ROMDeck must work on the old client (webpack, Decky Loader 3.3.1, DFL 4) and on
// the new one (ES modules, Decky Loader 4, DFL 5). Rules:
// - no import: DFL and Steam's window are read at call time, from an `env` a test can give;
// - for each piece: Steam's global first (both clients still set them), then a webpack export (DFL 4), then a module scope
//   variable only when DFL has `findVar` (DFL 5), else `null`;
// - nothing ever throws; a missing piece disables its feature and `status()` says how each piece was found;
// - one export/scope search per load, kept; an empty search is tried again once, at least 5 s later.
// Node runs this file once its types are stripped (no enum, no namespace).

export type Env = { dfl?: any; win?: any };
export type Via = 'global' | 'export' | 'scope' | 'none';

type Found = { via: Via; ms: number; value: any; at: number; retried: boolean };

const RETRY_MS = 5000;
const SOURCE_MAX = 4000;
const found = new Map<string, Found>();

function windowOf(env?: Env): any {
  if (env && 'win' in env) return env.win;
  try { return typeof window !== 'undefined' ? window : (globalThis as any); } catch { return undefined; }
}

function dflOf(env?: Env): any {
  if (env && 'dfl' in env) return env.dfl;
  try { return windowOf(env)?.DFL; } catch { return undefined; }
}

function now(): number {
  try { return Date.now(); } catch { return 0; }
}

function read(target: any, key: string): any {
  try { return target == null ? undefined : target[key]; } catch { return undefined; }
}

/** 'webpack' for the old client (webpackChunksteamui), 'esm' for the new one, 'unknown' without a window. */
export function clientKind(env?: Env): 'webpack' | 'esm' | 'unknown' {
  const win = windowOf(env);
  if (!win) return 'unknown';
  try { return Array.isArray(win.webpackChunksteamui) ? 'webpack' : 'esm'; } catch { return 'unknown'; }
}

/** 5 under Decky 4 (DFL has findVar), 4 under Decky 3 (findModuleExport only), 0 without DFL. */
export function deckyDfl(env?: Env): 4 | 5 | 0 {
  const dfl = dflOf(env);
  if (!dfl) return 0;
  if (typeof read(dfl, 'findVar') === 'function') return 5;
  return typeof read(dfl, 'findModuleExport') === 'function' ? 4 : 0;
}

/** Whether a function's source holds every needle; any failure (proxy, bound function, throwing getter) is false. */
export function srcHas(fn: unknown, needles: string[], maxLen = SOURCE_MAX): boolean {
  if (typeof fn !== 'function') return false;
  let text = '';
  try { text = Function.prototype.toString.call(fn); } catch { return false; }
  if (typeof text !== 'string' || text.length > maxLen) return false;
  try { return needles.every((needle) => text.includes(needle)); } catch { return false; }
}

function guarded(filter: (value: any) => boolean): (value: any) => boolean {
  return (value: any) => { try { return filter(value) === true; } catch { return false; } };
}

/** A webpack export matching the filter (DFL 4 and 5), or null. */
export function findExport(filter: (value: any) => boolean, env?: Env): any {
  const find = read(dflOf(env), 'findModuleExport');
  if (typeof find !== 'function') return null;
  try { return find(guarded(filter)) ?? null; } catch { return null; }
}

/** A module scope variable matching the filter, only under DFL 5 (findVar), else null. */
export function findScopeVar(filter: (value: any) => boolean, env?: Env): any {
  const find = read(dflOf(env), 'findVar');
  if (typeof find !== 'function') return null;
  try { return find(guarded(filter)) ?? null; } catch { return null; }
}

/** A piece found once by its global, then an export, then a scope variable; kept per key. */
export function findAnywhere(key: string, global: string | null, filter: ((value: any) => boolean) | null, env?: Env): any {
  const start = now();
  if (global) {
    const value = read(windowOf(env), global);
    if (value != null) { found.set(key, { via: 'global', ms: 0, value, at: start, retried: false }); return value; }
  }
  const kept = found.get(key);
  if (kept && kept.via !== 'global' && kept.via !== 'none') return kept.value;
  if (kept && kept.via === 'none' && (kept.retried || start - kept.at < RETRY_MS)) return null;
  if (!filter) { found.set(key, { via: 'none', ms: 0, value: null, at: start, retried: !!kept }); return null; }
  let value = findExport(filter, env), via: Via = value != null ? 'export' : 'none';
  if (value == null) { value = findScopeVar(filter, env); if (value != null) via = 'scope'; }
  found.set(key, { via, ms: Math.max(0, now() - start), value: value ?? null, at: start, retried: via === 'none' && !!kept });
  return value ?? null;
}

/** How each piece asked for so far was found, for the Technique page and the diagnostic report. */
export function status(): Record<string, { via: Via; ms: number }> {
  const out: Record<string, { via: Via; ms: number }> = {};
  found.forEach((entry, key) => { out[key] = { via: entry.via, ms: entry.ms }; });
  return out;
}

/** Forget every kept search (tests; a reload of the plugin starts empty anyway). */
export function forget(): void { found.clear(); }

// The pieces ROMDeck uses. Each reads the given window (a popup passes its own) and never throws.

/** window.SteamUIStore, else DFL.Router (the same object under Decky 3). */
export function steamUIStore(env?: Env): any {
  const store = findAnywhere('SteamUIStore', 'SteamUIStore', null, env);
  if (store != null) return store;
  const router = read(dflOf(env), 'Router');
  if (router != null) { found.set('SteamUIStore', { via: 'export', ms: 0, value: router, at: now(), retried: false }); return router; }
  return null;
}

/** The Steam main window instance (menus, composition, navigation). */
export function mainWindow(env?: Env): any {
  return read(read(steamUIStore(env), 'WindowStore'), 'GamepadUIMainWindowInstance') ?? null;
}

/** The running game Steam shows in front, as an app id (0 when none). */
export function mainRunningAppId(env?: Env): number {
  try { return Number(read(steamUIStore(env), 'MainRunningAppID') || 0) >>> 0; } catch { return 0; }
}

/** Steam's running apps list, or []. */
export function runningApps(env?: Env): any[] {
  const apps = read(steamUIStore(env), 'RunningApps');
  return Array.isArray(apps) ? apps : [];
}

/** Steam's audio player for its own sounds, or null. */
export function uiAudio(env?: Env): any {
  return read(steamUIStore(env), 'GamepadUIAudio') ?? null;
}

export function appStore(env?: Env): any { return findAnywhere('appStore', 'appStore', null, env); }
export function collectionStore(env?: Env): any { return findAnywhere('collectionStore', 'collectionStore', null, env); }
export function popupManager(env?: Env): any { return findAnywhere('g_PopupManager', 'g_PopupManager', null, env); }
export function steamClient(env?: Env): any { return findAnywhere('SteamClient', 'SteamClient', null, env); }
