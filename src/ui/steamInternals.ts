/* steamInternals — the one way the console plugins reach Steam's insides, on BOTH of Steam's clients.
 * The same file in ConsoleDeck, NovaHome, MediaDeck and GameDeck (src/ui/steamInternals.ts): a change is made in one and
 * copied to the others.
 *
 *  - Steam's former client: webpack (build 1794536281), Decky 3.3.1, whose DFL (4.x) finds Steam's modules
 *    by their exports (`findModuleExport`, `findModuleByExport`, `findClassModule`);
 *  - Steam's current client (Vite / ES modules, since build 1797451042), Decky 4, whose DFL (5.x) exports only what a module
 *    exports, the rest being variables of the module's scope (`findVar`, `findModuleScopeByVar`); class tables lost their
 *    keys (lone variables of the new form, about eleven characters and a hyphen).
 *
 * Order of the ways for each « find X »: Steam's global first (`window.SteamUIStore`, `settingsStore`,
 * `RemotePlayStore_SteamUI`… — the new client still sets them all), then the export (webpack), then the module's scope
 * (Decky 4 only, `typeof DFL.findVar === 'function'`), then a table of class aliases, else null. Nothing here ever throws:
 * a missing piece turns its feature off and is told by `status()` (Technique page, diagnostic report).
 *
 * Nothing imported: DFL, React (SP_REACT) and Steam's window are read when called, through an `env` a test can give, so
 * that Node runs this file as it is (types stripped: no enum, no namespace). One search per load, kept; a search that found
 * nothing is tried once more, at least 5 s later (Decky 4 resolves the scopes of late chunks only at its start). Never a
 * search during a render that was not asked for by the caller. */

export type Env = { dfl?: any; win?: any; react?: any };
export type Kind = 'webpack' | 'esm' | 'unknown';
export type Via = 'global' | 'export' | 'scope' | 'alias' | 'none';
export type Found = { via: Via; ms: number };

const G: any = globalThis as any;
const RETRY_MS = 5000;
const CLASS_RETRY_MS = 30000;

function envOf(env?: Env): { dfl: any; win: any; react: any } {
  let dfl: any, win: any, react: any;
  try { dfl = env?.dfl !== undefined ? env.dfl : G.DFL; } catch { dfl = undefined; }
  try { win = env?.win !== undefined ? env.win : (typeof G.window !== 'undefined' ? G.window : G); } catch { win = G; }
  try { react = env?.react !== undefined ? env.react : G.SP_REACT; } catch { react = undefined; }
  return { dfl, win, react };
}

const now = (): number => { try { return typeof G.performance?.now === 'function' ? G.performance.now() : Date.now(); } catch { return Date.now(); } };
const clock = (): number => Date.now();

// ---- the cache and the status of each search ---------------------------------------------------------------------------

type Entry = { value: any; via: Via; ms: number; at: number; retried: boolean };
const CACHES = new WeakMap<object, Map<string, Entry>>();
const LOOSE = new Map<string, Entry>();
function cacheOf(env?: Env): Map<string, Entry> {
  const { dfl, win } = envOf(env);
  const owner = (dfl && (typeof dfl === 'object' || typeof dfl === 'function')) ? dfl : (win && typeof win === 'object' ? win : null);
  if (!owner) return LOOSE;
  let c = CACHES.get(owner);
  if (!c) { c = new Map(); CACHES.set(owner, c); }
  return c;
}

/** `search` once per load under `key`; a search that found nothing is done again once, at least 5 s after the first. */
function kept<T>(key: string, env: Env | undefined, search: () => { value: T | null; via: Via }): T | null {
  const cache = cacheOf(env);
  const had = cache.get(key);
  if (had && (had.value !== null || had.retried || clock() - had.at < RETRY_MS)) return had.value;
  const t0 = now();
  let got: { value: T | null; via: Via };
  try { got = search(); } catch { got = { value: null, via: 'none' }; }
  if (got.value === undefined) got = { value: null, via: 'none' };
  if (got.value === null) got.via = 'none';
  cache.set(key, { value: got.value, via: got.via, ms: Math.round((now() - t0) * 10) / 10, at: clock(), retried: !!had });
  return got.value;
}

/** What every search of this load found, and how (Technique page, diagnostic report). */
export function status(env?: Env): Record<string, Found> {
  const out: Record<string, Found> = {};
  for (const [k, e] of cacheOf(env)) out[k] = { via: e.via, ms: e.ms };
  return out;
}

/** Forgets every search (a test, or a page that asks to look again). */
export function forget(env?: Env): void { cacheOf(env).clear(); }

// ---- the client and Decky's DFL ------------------------------------------------------------------------------------------

/** webpack: Steam's chunks array exists (none in the new package). esm: Decky 4's DFL, or Steam's page loads modules. */
export function clientKind(env?: Env): Kind {
  const { dfl, win } = envOf(env);
  try { if (Array.isArray(win?.webpackChunksteamui)) return 'webpack'; } catch { /* below */ }
  try { if (typeof dfl?.findVar === 'function') return 'esm'; } catch { /* below */ }
  try { if (win?.document?.querySelector?.('script[type="module"]')) return 'esm'; } catch { /* below */ }
  return 'unknown';
}

/** The DFL Decky gives the plugins: 5 (Decky 4, scopes), 4 (Decky 3, webpack exports), 0 (none). */
export function deckyDfl(env?: Env): 4 | 5 | 0 {
  const { dfl } = envOf(env);
  try {
    if (typeof dfl?.findVar === 'function') return 5;
    if (typeof dfl?.findModuleExport === 'function' || typeof dfl?.findModuleChild === 'function') return 4;
  } catch { /* none */ }
  return 0;
}

// ---- generic -------------------------------------------------------------------------------------------------------------

/** Whether a function's source holds every needle, read safely (a proxy, a bound function, a getter that throws) and only
 * when it is shorter than `maxLen`. */
export function srcHas(fn: unknown, needles: string[], maxLen = 4000): boolean {
  if (typeof fn !== 'function') return false;
  let s = '';
  try { s = Function.prototype.toString.call(fn); } catch { return false; }
  if (typeof s !== 'string' || s.length >= maxLen) return false;
  return needles.every((n) => s.includes(n));
}

const safe = (filter: (x: any) => boolean) => (x: any) => { try { return !!filter(x); } catch { return false; } };

/** An export of Steam's modules (DFL.findModuleExport), the filter guarded; null when none. */
export function findExport<T = any>(filter: (e: any) => boolean, env?: Env): T | null {
  const { dfl } = envOf(env);
  try {
    if (typeof dfl?.findModuleExport === 'function') { const v = dfl.findModuleExport(safe(filter)); if (v !== undefined && v !== null) return v; }
  } catch { /* none */ }
  return null;
}

/** A variable of a module's scope (Decky 4's DFL.findVar); null under Decky 3 or when none. */
export function findScopeVar<T = any>(filter: (v: any) => boolean, env?: Env): T | null {
  const { dfl } = envOf(env);
  try {
    if (typeof dfl?.findVar === 'function') { const v = dfl.findVar(safe(filter)); if (v !== undefined && v !== null) return v; }
  } catch { /* none */ }
  return null;
}

/** The export, else the scope's variable, kept under `key` for the load. */
export function findAnywhere<T = any>(key: string, filter: (x: any) => boolean, env?: Env): T | null {
  return kept<T>(key, env, () => {
    const e = findExport<T>(filter, env);
    if (e !== null) return { value: e, via: 'export' };
    const v = findScopeVar<T>(filter, env);
    return v !== null ? { value: v, via: 'scope' } : { value: null, via: 'none' };
  });
}

/** Every object of the module that holds one passing `test` (Decky 3: by its exports; Decky 4: by its scope), filtered. */
export function findRendererObjects(test: (e: any) => boolean, env?: Env): any[] {
  const { dfl } = envOf(env);
  const t = safe(test);
  let mod: any = null;
  try {
    if (typeof dfl?.findModuleScopeByVar === 'function') mod = dfl.findModuleScopeByVar(t);
    if (!mod && typeof dfl?.findModuleByExport === 'function') mod = dfl.findModuleByExport(t);
  } catch { mod = null; }
  if (!mod || typeof mod !== 'object') return [];
  try { return Object.values(mod).filter(t); } catch { return []; }
}

// ---- named -----------------------------------------------------------------------------------------------------------------

/** Steam's store of its interface (windows, audio, menus): the global, else DFL's Router (the same object on Decky 3). */
export function steamUIStore(env?: Env): any | null {
  const { dfl, win } = envOf(env);
  try { if (win?.SteamUIStore) return win.SteamUIStore; } catch { /* below */ }
  try { if (dfl?.Router?.WindowStore) return dfl.Router; } catch { /* below */ }
  return null;
}

/** Steam's main window of its game mode (CreateBrowserView, CompositionStateStore, MenuStore…). */
export function mainWindow(env?: Env): any | null {
  try { return steamUIStore(env)?.WindowStore?.GamepadUIMainWindowInstance || null; } catch { return null; }
}

/** Steam's playback of its interface sounds (`PlayNavSound(n)`, `m_AudioPlaybackManager.PlayAudioURL(url)`): the one an
 * audio pack patches. The store's member first (both clients), the export that carries it on the old one. */
export function uiAudio(env?: Env): { PlayNavSound?: (n: number) => void; m_AudioPlaybackManager?: any } | null {
  return kept('uiAudio', env, () => {
    try { const a = steamUIStore(env)?.GamepadUIAudio; if (a) return { value: a, via: 'global' }; } catch { /* below */ }
    const holder = findExport((e: any) => !!e && typeof e === 'object' && !!e.GamepadUIAudio, env);
    if (holder?.GamepadUIAudio) return { value: holder.GamepadUIAudio, via: 'export' };
    const v = findScopeVar((e: any) => !!e && typeof e === 'object' && !!e.GamepadUIAudio, env);
    return v?.GamepadUIAudio ? { value: v.GamepadUIAudio, via: 'scope' } : { value: null, via: 'none' };
  });
}

/** Steam's own table of its interface sounds ({ ToastMisc: 6, ToastMiscShort: 7, … }). */
export function steamSoundNumbers(env?: Env): Record<string, number> | null {
  return findAnywhere('soundNumbers', (e: any) => !!e && typeof e === 'object' && typeof e.ToastMisc === 'number' && typeof e.ToastMiscShort === 'number', env);
}

/** Steam's client settings as it knows them now ({ system_idle_screensaver_ac_sec, … }). */
export function clientSettings(env?: Env): Record<string, any> | null {
  return kept('clientSettings', env, () => {
    const { win } = envOf(env);
    try { const s = win?.settingsStore; if (s?.m_ClientSettings && typeof s.m_ClientSettings === 'object') return { value: s, via: 'global' }; } catch { /* below */ }
    const isStore = (x: any) => !!x && typeof x === 'object' && !!x.m_ClientSettings && 'system_idle_screensaver_ac_sec' in x.m_ClientSettings;
    const e = findExport(isStore, env);
    if (e) return { value: e, via: 'export' };
    const v = findScopeVar(isStore, env);
    return v ? { value: v, via: 'scope' } : { value: null, via: 'none' };
  })?.m_ClientSettings ?? null;
}

/** Steam's writer of one client setting (key, value → serialized, `SteamClient.Settings.SetSetting`). Never built by us:
 * the protobuf's field numbers are Steam's. Null when not found: Steam's own delays stay. */
export function clientSettingWriter(env?: Env): ((key: string, value: number) => unknown) | null {
  return findAnywhere('settingWriter', (e: any) => typeof e === 'function' && e.length === 2 && srcHas(e, ['Settings.SetSetting', 'serializeBinaryToWriter'], 600), env);
}

/** Steam's store of its Remote Play (`m_remoteClientStreams`). */
export function remotePlayStore(env?: Env): any | null {
  return kept('remotePlay', env, () => {
    const { win } = envOf(env);
    try { if (win?.RemotePlayStore_SteamUI) return { value: win.RemotePlayStore_SteamUI, via: 'global' }; } catch { /* below */ }
    const isStore = (x: any) => !!x && typeof x === 'object' && x.m_remoteClientStreams !== undefined;
    const e = findExport(isStore, env);
    if (e) return { value: e, via: 'export' };
    const v = findScopeVar(isStore, env);
    return v ? { value: v, via: 'scope' } : { value: null, via: 'none' };
  });
}

/** Steam's hook of composition (the old way, a React hook found by what it calls), kept for the store's absence. */
function compositionHook(env?: Env): ((level: number, name?: string) => void) | null {
  const isHook = (e: any) => typeof e === 'function' && srcHas(e, ['AddMinimumCompositionStateRequest', 'ChangeMinimumCompositionStateRequest', 'RemoveMinimumCompositionStateRequest'], 20000)
    && !srcHas(e, ['m_mapCompositionStateRequests'], 20000);
  return findAnywhere('compositionHook', isHook, env);
}

/** Keeps Steam's main window composed at least at `level` (1: Notification, over a game) under `name`; the returned
 * function lets go (idempotent). Both clients have `CompositionStateStore.Add/RemoveMinimumCompositionStateRequest(level,
 * name)` on the main window. Neutral when the store is missing. */
export function holdComposition(level: number, name: string, env?: Env): () => void {
  let store: any = null;
  try { store = mainWindow(env)?.CompositionStateStore || null; } catch { store = null; }
  const cache = cacheOf(env);
  if (!store || typeof store.AddMinimumCompositionStateRequest !== 'function' || typeof store.RemoveMinimumCompositionStateRequest !== 'function') {
    if (!cache.has('composition')) cache.set('composition', { value: null, via: 'none', ms: 0, at: clock(), retried: true });
    return () => undefined;
  }
  if (!cache.has('composition') || cache.get('composition')!.via === 'none') cache.set('composition', { value: store, via: 'global', ms: 0, at: clock(), retried: true });
  try { store.AddMinimumCompositionStateRequest(level, name); } catch { return () => undefined; }
  let held = true;
  return () => {
    if (!held) return;
    held = false;
    try { store.RemoveMinimumCompositionStateRequest(level, name); } catch { /* gone with Steam */ }
  };
}

/** How this load keeps a layer composed, decided once (never again: the hooks a component calls stay the same from one
 * render to the next): Steam's store when the main window has it (both clients), else Steam's own hook (the old way). */
function compositionWay(env?: Env): 'store' | 'hook' | 'none' {
  const cache = cacheOf(env);
  const had = cache.get('compositionWay');
  if (had) return had.value;
  let way: 'store' | 'hook' | 'none' = 'none', via: Via = 'none';
  try {
    const store = mainWindow(env)?.CompositionStateStore;
    if (store && typeof store.AddMinimumCompositionStateRequest === 'function') { way = 'store'; via = 'global'; }
    else if (compositionHook(env)) { way = 'hook'; via = cache.get('compositionHook')?.via || 'export'; }
  } catch { way = 'none'; }
  cache.set('compositionWay', { value: way, via, ms: 0, at: clock(), retried: true });
  return way;
}

/** The same, for a component's life: added when it mounts, taken away when it goes or when `level` changes. */
export function useComposition(level: number, name: string, env?: Env): void {
  const { react } = envOf(env);
  if (compositionWay(env) === 'hook') { try { compositionHook(env)?.(level); } catch { /* nothing composed */ } return; }
  if (typeof react?.useEffect === 'function') react.useEffect(() => holdComposition(level, name, env), [level, name]);
}

/** The store's cache of an app's details (trailers…), found by `isCache`. */
export function appCache(isCache: (e: any) => any, env?: Env): any | null {
  return findAnywhere('appCache', isCache, env);
}

/** Steam's service of its screen saver (`GetLocalScreensavers`, `ForceScreensaver`): the new client closes its screen saver
 * with `ForceScreensaver({ enabled: false })`. */
export function screensaverService(env?: Env): { ForceScreensaver?: Function; GetLocalScreensavers?: Function } | null {
  return findAnywhere('screensaver', (e: any) => !!e && typeof e === 'object' && typeof e.GetLocalScreensavers === 'function' && typeof e.ForceScreensaver === 'function', env);
}

// ---- Steam's class names ------------------------------------------------------------------------------------------------

/** Readable name → the keys of its table on the old client (found by `findClassModule`), the first one being the class. */
const CLASS_KEYS: Record<string, string[]> = {
  header_Header: ['Header', 'OverrideHeaderBackground'],
  header_OverrideHeaderBackground: ['OverrideHeaderBackground', 'Header'],
  gamepadtoasts_GamepadToastPlaceholder: ['GamepadToastPlaceholder'],
  footer_BasicFooter: ['BasicFooter'],
  quickaccessmenu_Title: ['Title', 'QuickAccessMenu', 'QuickAccessMenuEmbedded'],   // DFL's staticClasses.Title
};

/** Known hashes of each readable name, old then new client. Generated from DeckThemes' table of Steam's class names
 * (between the two marks below); never edited by hand. */
// <steam-class-aliases>
export const STEAM_CLASS_ALIASES: Record<string, string[]> = {
  appdetails_InnerContainer: ['_1SvpjsckP9cPRxO6gCBHrw', 'aqfOaplliDM-'],
  appdetailsplaysection_Container: ['_3Yf8b2v5oOD8Wqsxu04ar', 'Aq5NYlWgszU-'],
  basicappdetailssectionstyler_PlaySection: ['_3scbHORkYB7utTUGfkMCC_', 'XzQVNZx-stM-'],
  footer_BasicFooter: ['_3T1iFy2maYycwqgFuzERyf', '_7byyHZsSfW4-'],
  gamepadtoasts_GamepadToastPlaceholder: ['_3sjShm2vhP7aWXeim3vaHq', 'k6iWTEEifb0-'],
  header_Header: ['_1E_SL1bTibeQ3PQRBZoS_-', 'fWRX0yh9hj0-'],
  header_OverrideHeaderBackground: ['MS2nBlIVdD81RAR7q2avW', 'xgLEJxC2C-8-'],
  quickaccesscontrols_PanelSectionTitle: ['_2iFf9Ep0S0da4zR3A2sn5k', '_1IigUZ3GHaZS2Y-3V3T2rT', '_9wgVBRkm6zw-'],
  quickaccessmenu_Title: ['_34nl5vUoFCDYYnmHNL7axB', 'ldDpFgRYF7Q-'],
  sharedappdetailsheader_SVGTitle: ['_2w_ZqzYdGhWzvgJvawgoKb', '_121fln1p_mlV8b9CUxpCDS', '_6YJu921-BwU-'],
  sharedappdetailsheader_TitleLogo: ['_38wKHu1trcUSKWNuCIVs7q', '_3NBxSLAZLbbbnul8KfDFjw', 'MDlRNe2WCnA-'],
  sharedappdetailsheader_TopCapsule: ['_2meE3N6-Wkw3yQUVtQK-i8', 'NZMJ6g2iVnFsOOp-lDmIP', 'i9KcRmbfbvg-'],
};
// </steam-class-aliases>

function inSheets(doc: any, hash: string): boolean {
  try {
    const needle = '.' + hash;
    for (const sheet of Array.from(doc?.styleSheets || []) as any[]) {
      let rules: any[] = [];
      try { rules = Array.from(sheet.cssRules || []); } catch { continue; }
      for (const r of rules) {
        const sel = r?.selectorText;
        if (typeof sel === 'string' && sel.includes(needle)) {
          const at = sel.indexOf(needle) + needle.length, next = sel[at];
          if (next === undefined || !/[\w-]/.test(next)) return true;
        }
      }
    }
  } catch { /* none */ }
  return false;
}

/** Steam's class for a readable name (`header_Header`), as this client names it: its table's key (old client), else the
 * first known hash drawn in `doc` or written in its style sheets, else ''. Kept once found. */
export function steamClass(name: string, doc?: any, env?: Env): string {
  const cache = cacheOf(env);
  const key = 'class:' + name;
  const had = cache.get(key);
  if (had && had.value) return had.value;
  // not found: looked for again at most every 30 s (the style sheets are long to read)
  if (had && clock() - had.at < CLASS_RETRY_MS) return '';
  const t0 = now();
  const { dfl, win } = envOf(env);
  const keys = CLASS_KEYS[name] || (name.includes('_') ? [name.slice(name.indexOf('_') + 1)] : []);
  let value = '', via: Via = 'none';
  try {
    if (keys.length && typeof dfl?.findClassModule === 'function') {
      const m = dfl.findClassModule((m: any) => { try { return keys.every((k) => typeof m?.[k] === 'string'); } catch { return false; } });
      const c = m?.[keys[0]];
      if (typeof c === 'string' && /^[\w-]+$/.test(c)) { value = c; via = 'export'; }
    }
  } catch { /* below */ }
  if (!value) {
    let d: any = doc;
    try { if (!d) d = win?.document || null; } catch { d = null; }
    for (const h of STEAM_CLASS_ALIASES[name] || []) {
      let drawn = false;
      try { drawn = !!d?.getElementsByClassName?.(h)?.length; } catch { drawn = false; }
      if (drawn || inSheets(d, h)) { value = h; via = 'alias'; break; }
    }
  }
  cache.set(key, { value, via, ms: Math.round((now() - t0) * 10) / 10, at: clock(), retried: true });
  return value;
}

/** The prototype of a node of Steam's focus navigation (FindNextFocusableChildInDirection), from a live node of a tree:
 * no module needed (a patch of the navigation, as CSS Loader's, that skips the nodes hidden by a theme). */
export function focusNavNodePrototype(env?: Env): any | null {
  return kept('focusNavNode', env, () => {
    const { dfl } = envOf(env);
    let trees: any[] = [];
    try { trees = typeof dfl?.getGamepadNavigationTrees === 'function' ? (dfl.getGamepadNavigationTrees() || []) : []; } catch { trees = []; }
    for (const t of trees) {
      let p: any = null;
      try { p = t?.m_Root ? Object.getPrototypeOf(t.m_Root) : null; } catch { p = null; }
      for (let i = 0; p && i < 6; i++) {
        try { if (Object.prototype.hasOwnProperty.call(p, 'FindNextFocusableChildInDirection')) return { value: p, via: 'global' }; } catch { break; }
        try { p = Object.getPrototypeOf(p); } catch { p = null; }
      }
    }
    return { value: null, via: 'none' };
  });
}

// ---- the tabs of the Quick Access menu -------------------------------------------------------------------------------------

export type TabsAdapter = { level: 3 | 4; hook: any; add(tab: any): void; removeById(id: number): void; registered(): number[] };

/** Decky's tabs hook, the same way on both Deckys: @decky/api's `tabsHook` (1.2.0 and Decky 4), else
 * `window.__TABS_HOOK_INSTANCE` (Decky 3.3.1, still set by Decky 4). `registered()`: the ids of the tabs Decky knows. */
export function deckyTabs(apiTabsHook?: any, env?: Env): TabsAdapter | null {
  const { win } = envOf(env);
  let hook: any = null;
  try { hook = apiTabsHook && typeof apiTabsHook.add === 'function' ? apiTabsHook : (win?.__TABS_HOOK_INSTANCE || null); } catch { hook = null; }
  if (!hook || typeof hook.add !== 'function' || typeof hook.removeById !== 'function') return null;
  const level: 3 | 4 = Array.isArray(hook.tabs) ? 3 : 4;
  const list = (): any[] => {
    try {
      if (Array.isArray(hook.tabs)) return hook.tabs;
      const st = hook.qamState?.publicState?.();
      if (Array.isArray(st?.tabs)) return st.tabs;
    } catch { /* none */ }
    return [];
  };
  return {
    level, hook,
    add: (tab: any) => { hook.add(tab); },
    removeById: (id: number) => { hook.removeById(id); },
    registered: () => list().map((t: any) => Number(t?.id)).filter((n) => Number.isFinite(n)),
  };
}

export type SeenTab = { key: number; title: string; decky: boolean };
export type StripHandle = { stop(): void; seen(): SeenTab[] };
const STRIP = Symbol.for('steamInternals.quickAccessStrip');

/** The list of the Quick Access menu's tabs, as Steam draws it once Decky added its own, given to `arrange` (which returns
 * a NEW array: Steam's and Decky's are never touched). One way under both Deckys: Steam's renderer of the menu (found by
 * its exports on Decky 3, by its scope on Decky 4) is patched after Decky's, down to the element whose `props.tabs` is the
 * list; that element's type is wrapped by a component (kept in a WeakMap, so React sees the same type on every render)
 * that draws the original with the arranged list. Decky's count of its tabs never sees our changes. `stop()` lets every
 * render through again. Null when the renderer or DFL's patchers are not there. */
export function arrangeQuickAccessStrip(arrange: (tabs: any[]) => any[], env?: Env): StripHandle | null {
  const { dfl, win, react } = envOf(env);
  if (typeof dfl?.afterPatch !== 'function' || typeof dfl?.createReactTreePatcher !== 'function' || typeof dfl?.findInReactTree !== 'function'
    || typeof react?.createElement !== 'function') return null;
  const renderers = findRendererObjects((e: any) => /QuickAccessMenu(BrowserView|Embedded)/.test(String(e?.type?.toString?.() ?? '')), env);
  const cache = cacheOf(env);
  cache.set('quickAccessStrip', { value: renderers.length ? renderers : null, via: renderers.length ? (deckyDfl(env) === 5 ? 'scope' : 'export') : 'none', ms: 0, at: clock(), retried: true });
  if (!renderers.length) return null;
  try { win?.[STRIP]?.stop?.(); } catch { /* a former load's: let through */ }
  let active = true, seen: SeenTab[] = [];
  const wrapped = new WeakMap<any, any>();
  const arrangedOf = (orig: any) => {
    let A = wrapped.get(orig);
    if (A) return A;
    A = function ArrangedQuickAccessTabs(props: any) {
      let tabs = props?.tabs;
      if (active && Array.isArray(tabs)) {
        try {
          seen = tabs.filter((t: any) => Number.isFinite(Number(t?.key)))
            .map((t: any) => ({ key: Number(t.key), title: typeof t.title === 'string' ? t.title : '', decky: t.decky === true }));
          const out = arrange(tabs.slice());
          if (Array.isArray(out) && out.length) tabs = out;
        } catch { /* Steam's list as it came */ }
      }
      return react.createElement(orig, tabs === props?.tabs ? props : { ...props, tabs });
    };
    try { (A as any).displayName = 'ArrangedQuickAccessTabs'; (A as any)[STRIP] = true; } catch { /* name only */ }
    wrapped.set(orig, A);
    return A;
  };
  const handler = (_args: any[], ret: any) => {
    if (!active) return ret;
    try {
      const holder = dfl.findInReactTree(ret, (x: any) => Array.isArray(x?.props?.tabs) && (typeof x?.type === 'function' || (x?.type && typeof x.type === 'object')));
      if (holder && !(holder.type as any)?.[STRIP]) holder.type = arrangedOf(holder.type);
    } catch { /* drawn as Steam and Decky made it */ }
    return ret;
  };
  const patches: any[] = [];
  try {
    const patcher = dfl.createReactTreePatcher([(tree: any) => dfl.findInReactTree(tree, (n: any) => n?.props?.onFocusNavDeactivated)], handler, 'ConsoleDeckTabs');
    for (const r of renderers) patches.push(dfl.afterPatch(r, 'type', patcher));
  } catch {
    for (const p of patches) { try { p?.unpatch?.(); } catch { /* left as a pass-through */ } }
    return null;
  }
  // the menu already drawn: its fiber takes the patched type, as Decky does after its own patch
  try {
    const root = typeof dfl.getReactRoot === 'function' ? dfl.getReactRoot(win?.document?.getElementById?.('root')) : null;
    const node = root && dfl.findInReactTree(root, (n: any) => renderers.includes(n?.elementType));
    if (node?.elementType?.type) { node.type = node.elementType.type; if (node.alternate) node.alternate.type = node.type; }
  } catch { /* drawn with it on the next opening */ }
  const handle: StripHandle = {
    stop() {
      if (!active) return;
      active = false;
      for (const p of patches) { try { p?.unpatch?.(); } catch { /* stays as a pass-through */ } }
      try { if (win?.[STRIP] === handle) delete win[STRIP]; } catch { /* gone */ }
    },
    seen: () => seen.map((t) => ({ ...t })),
  };
  try { win[STRIP] = handle; } catch { /* one load at a time anyway */ }
  return handle;
}
