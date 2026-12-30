/* nova.stores — the console's merged store, as a contract between plugins, version 1.
 * The SAME file in NovaHome (src/ui/novaStores.ts) and GameDeck (src/core/novaStores.ts), sent to ROMDeck (MIT on both
 * sides). Nothing imported: Node runs it as it is.
 *
 * No host. The first plugin that registers creates the registry, a plain object of data on
 * `globalThis[Symbol.for('nova.stores')] = { version: 1, revision, sources: [] }`. Each plugin adds or takes away its own
 * source, then sends the window's `nova-stores` event (`detail: { id }`). Nobody depends on NovaHome to register; a plugin
 * reloaded breaks nothing; NovaHome is only the first reader.
 *
 * Promises (as GameDeckAchievements' and DeckLinkFriends'):
 *  - fields may be added, none changes meaning; a source of another version is ignored;
 *  - the reader bounds each call (4 s for `search`, 8 s for `featured`): a source that throws, is late or gives anything
 *    else drops out of that search only, without a raw message;
 *  - nothing during a game: `featured` is asked only while the home is shown and no game runs;
 *  - `install` never installs anything by itself: it opens the SOURCE's question (its size, its disk, its first focus),
 *    which stays the source's; the merged store draws no install box;
 *  - no search is written to a disk or a log; the reader keeps a search's results in memory only, while Steam runs, so that
 *    B from a source's page finds them again (NovaHome: searchKeep.ts).
 * Copies of different revisions (idea F3 of SkullKey's shared menu): the registry carries the highest `revision` that
 * touched it; an older copy registers into the registry it finds without replacing it.
 *
 * Revision 2 (a field added, nothing changes meaning): `StoreItem.form`, how a console
 * game is made to run here — 'port' (a native PC port or recompilation: Ship of Harkinian, a « Recomp ») or 'emulator' (the
 * console's game packed with its emulator). Such an item is on its console (`platform`), but it is NEVER the same tile as
 * that console's game from another source (a ROM of ROMDeck): the reader gives it a tile of its own. Left out, a reader of revision 1 sees the item as before; a source of revision 1 gives no `form`.
 *
 * Revision 3 (a field added, nothing changes meaning): `StoreItem.adult`, true when the
 * SOURCE knows the item is for adults (Steam's content descriptors 3 « Adult Only Sexual Content » or 4 « Frequent Nudity or
 * Sexual Content », IGDB's « Erotic » theme, a catalogue's own mark). A reader leaves such an item out unless the player
 * chose to see it (adult content out of Découvrir by default, a setting to show it).
 * Only `true` is kept; a source that does not know says nothing (the reader may still judge by evident words).
 *
 * Revision 4 (fields and calls added, nothing changes meaning): what makes ONE game of the same game in several places, and
 * lets the player choose where to get it.
 *  - `StoreItem.store`: the shop within the source (SkullKey: 'epic', 'gog', 'amazon', 'ea'); the reader keeps one offer per
 *    (source, store), so Epic and GOG of the same game stay two ways to it.
 *  - `StoreItem.get`: how a player gets an item he does not own — 'install' (the source installs it), 'buy', 'claim' (free, to
 *    add to an account), 'open' (only the source's page). Left out, the reader infers it (`inferGet`).
 *  - `StoreItem.progress`: the share done (0 to 100), only with the state 'installing'.
 *  - `StoreItem.keys.sgdb`: SteamGridDB's id of the game (digits).
 *  - `StoreSource.play(item)`: launches an item installed by the source's own launcher; false when it cannot (the reader then
 *    plays the library's shortcut). It never installs and never asks anything.
 *  - `StoreSource.details(items, { lang, cc })`: the facts of items (`Details`), at most DETAILS_MAX a call, asked for a shelf
 *    drawn, results arrived or a sheet opened — never per press, never during a game; bounded by the reader (DETAILS_MS).
 *    Every field is optional; a text is given only in the language asked, else left out.
 *  - `install(item)` opens, FOR THAT ITEM, the source's own install question — its version, its storage, its confirmation —
 *    with the focus in it; B in that question goes back where the player came from. Never a silent install. The reader bounds
 *    `install` and `play` (PLAY_MS): a source that does not answer gives false, without a raw message.
 * A reader of revision 4 with a source of revision 3 infers `get`, plays through the library and asks no details; a reader of
 * revision 3 drops the new fields (its cleanItem) and never calls `play` nor `details`. */

export const NOVA_STORES = Symbol.for('nova.stores');
export const NOVA_STORES_VERSION = 1;
export const NOVA_STORES_REVISION = 4;
export const NOVA_STORES_EVENT = 'nova-stores';
export const SEARCH_MS = 4000, FEATURED_MS = 8000;
/** Revision 4: the bound of a `details` call, the most items it is asked at once, the bound of `play` and `install`. */
export const DETAILS_MS = 4000, DETAILS_MAX = 24, PLAY_MS = 4000;
/** At most this many items from one call of a source. */
export const MAX_ITEMS = 60;

export type Words = { fr: string; en: string };
export type Platform = 'pc' | string;
export type ItemState = 'available' | 'owned' | 'installed' | 'installing' | 'update' | 'unavailable';
export const STATES: readonly ItemState[] = ['available', 'owned', 'installed', 'installing', 'update', 'unavailable'];
export type Kind = 'pc' | 'retro' | 'owned' | 'free';
/** Revision 2: how a console game runs here (see the header). */
export type Form = 'port' | 'emulator';
export const FORMS: readonly Form[] = ['port', 'emulator'];
/** Revision 4: how a player gets an item he does not own (the reader's verb). */
export type Get = 'install' | 'buy' | 'claim' | 'open';
export const GETS: readonly Get[] = ['install', 'buy', 'claim', 'open'];
/** Revision 4: a game mode, as the sources know them (Steam's categories, IGDB's game modes, a catalogue's flags). */
export type Mode = 'solo' | 'local' | 'split' | 'online' | 'coop' | 'pvp' | 'lan';
export const MODES: readonly Mode[] = ['solo', 'local', 'split', 'online', 'coop', 'pvp', 'lan'];

export type StoreItem = {
  source: string;
  id: string;
  title: string;
  platform: Platform;
  keys?: { steam?: number; igdb?: string; gsh?: string; group?: string;
    /** Revision 4: SteamGridDB's game id, digits only. */
    sgdb?: string };
  art?: { portrait?: string; landscape?: string; hero?: string };
  state: ItemState;
  /** Revision 2: a console game made to run here (a PC port, or packed with its emulator); never set for a PC game. */
  form?: Form;
  /** Revision 3: the source knows the item is for adults (see the header); only true is ever given. */
  adult?: true;
  facts?: string[];
  genres?: string[];
  year?: number;
  /** Revision 4: the shop within the source (SkullKey: 'epic' | 'gog' | 'amazon' | 'ea'); one offer per (source, store). */
  store?: string;
  /** Revision 4: how the item is got when it is not owned; left out, the reader infers it (inferGet). */
  get?: Get;
  /** Revision 4: the share done, an integer 0 to 100, only with the state 'installing'. */
  progress?: number;
};

/** Revision 4: what a source knows of its items, asked in batches for a shelf drawn or a sheet opened — never per press,
 *  never during a game. Every field optional; a text only in the language asked, else left out. */
export type Details = {
  id: string; lang: Lang;
  /** ≤ 600 characters, plain text, in `lang` only. */
  about?: string;
  /** ≤ 3, ≤ 40 characters each, in `lang`. */
  genres?: string[];
  released?: { date?: string; year?: number; soon?: true };
  publisher?: string; developer?: string;
  price?: { final: number; initial?: number; currency: string; pct?: number; ends?: number; free?: true };
  rating?: { kind: 'players' | 'press'; pct: number; count?: number };
  runs?: { linux?: true; proton?: true; console?: string };
  players?: { min: number; max: number };
  modes?: Mode[];
  /** Controller support as the source knows it. */
  pad?: 'full' | 'partial';
  /** Bytes; `max` ≥ `min` (a catalogue: its versions' range). */
  size?: { min: number; max?: number };
  /** How many versions the source has (said on the sheet only). */
  versions?: number;
  /** The version installed. */
  version?: string;
  age?: { board: 'pegi' | 'esrb' | 'usk' | 'cero'; value: string };
  logo?: string;
  shots?: string[];
  adult?: true;
};
export type Shelf = { id: string; title: Words; items: StoreItem[] };
export type Lang = 'fr' | 'en';

export type StoreSource = {
  version: 1;
  id: string;
  plugin: string;
  place: Words;
  product?: string;
  kinds: Kind[];
  search?(q: string, o: { limit: number; lang: Lang }): Promise<StoreItem[]>;
  featured?(o: { limit: number; lang: Lang }): Promise<Shelf[]>;
  open(item: StoreItem): boolean | Promise<boolean>;
  install?(item: StoreItem): boolean | Promise<boolean>;
  subscribe?(cb: () => void): () => void;
  /** Revision 4: launches an installed item by the source's own launcher; false when it cannot (the reader then plays the
   *  library's shortcut). Never installs, never asks anything. */
  play?(item: StoreItem): boolean | Promise<boolean>;
  /** Revision 4: the facts of items, at most DETAILS_MAX per call, bounded by the reader (DETAILS_MS). */
  details?(items: StoreItem[], o: { lang: Lang; cc: string }): Promise<unknown[]>;
};

type Registry = { version: 1; revision: number; sources: StoreSource[] };

const scopeOf = (scope?: any): any => scope ?? globalThis;

function registry(scope?: any, create = false): Registry | null {
  const g = scopeOf(scope);
  let r: any;
  try { r = g[NOVA_STORES]; } catch { r = undefined; }
  if (r && typeof r === 'object' && r.version === NOVA_STORES_VERSION && Array.isArray(r.sources)) {
    if (typeof r.revision !== 'number' || r.revision < NOVA_STORES_REVISION) { try { r.revision = NOVA_STORES_REVISION; } catch { /* kept */ } }
    return r;
  }
  if (!create) return null;
  if (r !== undefined && r !== null) return null;   // something else lives there: left alone
  const made: Registry = { version: 1, revision: NOVA_STORES_REVISION, sources: [] };
  try { g[NOVA_STORES] = made; } catch { return null; }
  return made;
}

function tell(id: string, scope?: any) {
  const g = scopeOf(scope);
  try {
    const Ev = g.CustomEvent;
    if (typeof g.dispatchEvent === 'function' && typeof Ev === 'function') g.dispatchEvent(new Ev(NOVA_STORES_EVENT, { detail: { id } }));
  } catch { /* nobody listens */ }
}

const ID = /^[A-Za-z0-9:_.-]{1,180}$/;
const words = (w: any): w is Words => !!w && typeof w.fr === 'string' && typeof w.en === 'string' && !!w.fr.trim() && !!w.en.trim();

/** A source as the contract wants it (version 1, an id, a plugin, its place in both languages, `open`); null otherwise. */
export function validSource(s: any): s is StoreSource {
  try {
    return !!s && s.version === 1 && typeof s.id === 'string' && ID.test(s.id) && typeof s.plugin === 'string' && !!s.plugin
      && words(s.place) && Array.isArray(s.kinds) && typeof s.open === 'function';
  } catch { return false; }
}

/** Registers a source (the one of the same id is replaced); returns its withdrawal. Never throws. */
export function registerStore(s: StoreSource, scope?: any): () => void {
  if (!validSource(s)) return () => undefined;
  const r = registry(scope, true);
  if (!r) return () => undefined;
  try {
    const at = r.sources.findIndex((x) => x?.id === s.id);
    if (at >= 0) r.sources.splice(at, 1, s); else r.sources.push(s);
  } catch { return () => undefined; }
  tell(s.id, scope);
  return () => {
    const now = registry(scope);
    if (!now) return;
    try { const at = now.sources.indexOf(s); if (at >= 0) { now.sources.splice(at, 1); tell(s.id, scope); } } catch { /* gone */ }
  };
}

/** The sources registered, version 1 only, each checked; a copy of the list (the registry is never handed out). */
export function stores(scope?: any): StoreSource[] {
  const r = registry(scope);
  if (!r) return [];
  try { return r.sources.filter(validSource).slice(0, 32); } catch { return []; }
}

/** Listens to the registry's changes (a source came or went); returns the stop. */
export function watchStores(cb: () => void, scope?: any): () => void {
  const g = scopeOf(scope);
  const on = () => { try { cb(); } catch { /* the reader goes on */ } };
  try { g.addEventListener?.(NOVA_STORES_EVENT, on); } catch { return () => undefined; }
  return () => { try { g.removeEventListener?.(NOVA_STORES_EVENT, on); } catch { /* gone */ } };
}

const clip = (v: unknown, n: number) => String(v ?? '').replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
/** A picture's address: https (or Steam's own loopback host, or a path of Steam's page); anything else is dropped. */
export function safeArt(u: unknown): string | undefined {
  if (typeof u !== 'string' || u.length > 1000) return undefined;
  if (/^\/(assets|customimages)\//.test(u)) return u;
  try {
    const url = new URL(u);
    if (url.protocol !== 'https:') return undefined;
    return url.href;
  } catch { return undefined; }
}

/** An item as the contract bounds it (ids, lengths, https pictures, a known state); null when it cannot be one. */
export function cleanItem(x: unknown, source: string): StoreItem | null {
  const i: any = x;
  if (!i || typeof i !== 'object') return null;
  const id = typeof i.id === 'string' ? i.id : typeof i.id === 'number' && Number.isFinite(i.id) ? String(i.id) : '';
  const title = clip(i.title, 120);
  const platform = clip(i.platform || 'pc', 32).toLowerCase();
  if (!ID.test(id) || !title || !/^[a-z0-9_-]{1,32}$/.test(platform) || !STATES.includes(i.state)) return null;
  const out: StoreItem = { source, id, title, platform, state: i.state };
  if (platform !== 'pc' && FORMS.includes(i.form)) out.form = i.form;
  if (i.adult === true) out.adult = true;
  const k = i.keys;
  if (k && typeof k === 'object') {
    const keys: StoreItem['keys'] = {};
    const steam = Number(k.steam);
    if (Number.isInteger(steam) && steam > 0 && steam < 0x80000000) keys.steam = steam;
    for (const n of ['igdb', 'gsh', 'group'] as const) { const v = clip(k[n], 120); if (v && ID.test(v)) keys[n] = v; }
    const sgdb = typeof k.sgdb === 'number' && Number.isInteger(k.sgdb) ? String(k.sgdb) : typeof k.sgdb === 'string' ? k.sgdb : '';
    if (/^\d{1,12}$/.test(sgdb)) keys.sgdb = sgdb;
    if (Object.keys(keys).length) out.keys = keys;
  }
  const a = i.art;
  if (a && typeof a === 'object') {
    const art: StoreItem['art'] = {};
    for (const n of ['portrait', 'landscape', 'hero'] as const) { const v = safeArt(a[n]); if (v) art[n] = v; }
    if (Object.keys(art).length) out.art = art;
  }
  if (Array.isArray(i.facts)) { const f = i.facts.map((s: unknown) => clip(s, 60)).filter(Boolean).slice(0, 2); if (f.length) out.facts = f; }
  if (Array.isArray(i.genres)) { const g = i.genres.map((s: unknown) => clip(s, 40)).filter(Boolean).slice(0, 4); if (g.length) out.genres = g; }
  const y = Number(i.year);
  if (Number.isInteger(y) && y >= 1950 && y <= 2100) out.year = y;
  if (typeof i.store === 'string' && /^[a-z0-9_-]{1,16}$/.test(i.store)) out.store = i.store;
  if (GETS.includes(i.get)) out.get = i.get;
  if (out.state === 'installing' && typeof i.progress === 'number' && Number.isInteger(i.progress) && i.progress >= 0 && i.progress <= 100) out.progress = i.progress;
  return out;
}

/** Revision 4: how an item not owned is got, when its source did not say (a source of revision 3): Steam's game to buy, or to
 *  claim when Steam says it is free to play (`free`); a source that can open its install question installs; else its page. */
export function inferGet(i: Pick<StoreItem, 'source' | 'get'>, canInstall: boolean, free = false): Get {
  if (i.get && GETS.includes(i.get)) return i.get;
  if (i.source === 'steam') return free ? 'claim' : 'buy';
  if (canInstall && (i.source === 'gamedeck' || i.source === 'romdeck')) return 'install';
  return 'open';
}

const ISO_DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
const BOARDS = ['pegi', 'esrb', 'usk', 'cero'] as const;
const DETAIL_KEYS = new Set(['id', 'lang', 'about', 'genres', 'released', 'publisher', 'developer', 'price', 'rating', 'runs', 'players', 'modes', 'pad', 'size',
  'versions', 'version', 'age', 'logo', 'shots', 'adult']);
const int = (v: unknown, lo: number, hi: number): number | undefined => (typeof v === 'number' && Number.isInteger(v) && v >= lo && v <= hi ? v : undefined);

/** Revision 4: a source's `Details` as the contract bounds them (lengths, numbers in their bounds, https pictures, known
 *  values); a text (`about`, `genres`) only when the answer says the language asked; an unknown field dropped. Null when
 *  nothing is left but its id and language, or when it cannot be one. */
export function cleanDetails(x: unknown, lang: Lang): Details | null {
  const d: any = x;
  if (!d || typeof d !== 'object' || Array.isArray(d)) return null;
  const id = typeof d.id === 'string' ? d.id : typeof d.id === 'number' && Number.isFinite(d.id) ? String(d.id) : '';
  if (!ID.test(id)) return null;
  const out: Details = { id, lang };
  const sameLang = d.lang === lang;
  const about = sameLang ? clip(d.about, 600) : '';
  if (about) out.about = about;
  if (sameLang && Array.isArray(d.genres)) { const g = d.genres.map((v: unknown) => clip(v, 40)).filter(Boolean).slice(0, 3); if (g.length) out.genres = g; }
  const r = d.released;
  if (r && typeof r === 'object') {
    const rel: NonNullable<Details['released']> = {};
    const m = typeof r.date === 'string' ? ISO_DAY.exec(r.date) : null;
    if (m && Number(m[2]) >= 1 && Number(m[2]) <= 12 && Number(m[3]) >= 1 && Number(m[3]) <= 31) rel.date = r.date;
    const year = int(r.year, 1950, 2100); if (year !== undefined) rel.year = year;
    if (r.soon === true) rel.soon = true;
    if (Object.keys(rel).length) out.released = rel;
  }
  for (const n of ['publisher', 'developer'] as const) { const v = clip(d[n], 60); if (v) out[n] = v; }
  const p = d.price;
  if (p && typeof p === 'object' && typeof p.currency === 'string') {
    const final = int(p.final, 0, 1e9);
    const free = p.free === true;
    if (free) out.price = { final: 0, currency: /^[A-Z]{3}$/.test(p.currency) ? p.currency : '', free: true };
    else if (final !== undefined && /^[A-Z]{3}$/.test(p.currency)) {
      const price: NonNullable<Details['price']> = { final, currency: p.currency };
      const initial = int(p.initial, 0, 1e9); if (initial !== undefined && initial >= final) price.initial = initial;
      const pct = int(p.pct, 1, 100); if (pct !== undefined) price.pct = pct;
      const ends = int(p.ends, 1, 4102444800); if (ends !== undefined) price.ends = ends;
      out.price = price;
    }
  }
  const rt = d.rating;
  if (rt && typeof rt === 'object' && (rt.kind === 'players' || rt.kind === 'press')) {
    const pct = typeof rt.pct === 'number' && Number.isFinite(rt.pct) && rt.pct >= 0 && rt.pct <= 100 ? Math.round(rt.pct) : undefined;
    if (pct !== undefined) { const count = int(rt.count, 0, 1e9); out.rating = { kind: rt.kind, pct, ...(count !== undefined ? { count } : {}) }; }
  }
  const ru = d.runs;
  if (ru && typeof ru === 'object') {
    const runs: NonNullable<Details['runs']> = {};
    if (ru.linux === true) runs.linux = true;
    if (ru.proton === true) runs.proton = true;
    const c = clip(ru.console, 40); if (c) runs.console = c;
    if (Object.keys(runs).length) out.runs = runs;
  }
  const pl = d.players;
  if (pl && typeof pl === 'object') { const min = int(pl.min, 1, 64), max = int(pl.max, 1, 64); if (min !== undefined && max !== undefined && min <= max) out.players = { min, max }; }
  if (Array.isArray(d.modes)) { const m = [...new Set(d.modes.filter((v: unknown) => MODES.includes(v as Mode)) as Mode[])].slice(0, 7); if (m.length) out.modes = m; }
  if (d.pad === 'full' || d.pad === 'partial') out.pad = d.pad;
  const sz = d.size;
  if (sz && typeof sz === 'object') {
    const min = int(sz.min, 1, 2 ** 50), max = int(sz.max, 1, 2 ** 50);
    if (min !== undefined) out.size = { min, ...(max !== undefined && max >= min ? { max } : {}) };
  }
  const versions = int(d.versions, 1, 999); if (versions !== undefined) out.versions = versions;
  const version = clip(d.version, 32); if (version) out.version = version;
  const ag = d.age;
  if (ag && typeof ag === 'object' && (BOARDS as readonly string[]).includes(ag.board)) { const v = clip(ag.value, 8); if (v) out.age = { board: ag.board, value: v }; }
  const logo = safeArt(d.logo); if (logo) out.logo = logo;
  if (Array.isArray(d.shots)) { const s = d.shots.map(safeArt).filter((u: string | undefined): u is string => !!u).slice(0, 4); if (s.length) out.shots = s; }
  if (d.adult === true) out.adult = true;
  for (const k of Object.keys(out)) if (!DETAIL_KEYS.has(k)) delete (out as any)[k];
  return Object.keys(out).length > 2 ? out : null;
}

/** A call of a source, bounded in time; whatever it gives back that is not a list ends as an empty one. */
export function bounded<T>(work: () => Promise<T> | T, ms: number, timers: { set: (f: () => void, ms: number) => any; clear: (id: any) => void } = { set: (f, t) => setTimeout(f, t), clear: (id) => clearTimeout(id) }): Promise<T | null> {
  return new Promise((done) => {
    let over = false;
    const id = timers.set(() => { if (!over) { over = true; done(null); } }, ms);
    let p: any;
    try { p = work(); } catch { over = true; timers.clear(id); done(null); return; }
    Promise.resolve(p).then((v) => { if (!over) { over = true; timers.clear(id); done(v); } }, () => { if (!over) { over = true; timers.clear(id); done(null); } });
  });
}

/** What a source finds for `q`, checked: [] when it has no search, throws, is late or answers anything else. */
export async function searchIn(s: StoreSource, q: string, lang: Lang, limit = 20, timers?: Parameters<typeof bounded>[2]): Promise<StoreItem[]> {
  if (typeof s.search !== 'function') return [];
  const got = await bounded(() => s.search!(q, { limit, lang }), SEARCH_MS, timers);
  return Array.isArray(got) ? got.slice(0, MAX_ITEMS).map((x) => cleanItem(x, s.id)).filter((x): x is StoreItem => !!x) : [];
}

/** The shelves a source puts forward, checked: [] when it has none, throws, is late or answers anything else. */
export async function featuredOf(s: StoreSource, lang: Lang, limit = 12, timers?: Parameters<typeof bounded>[2]): Promise<Shelf[]> {
  if (typeof s.featured !== 'function') return [];
  const got = await bounded(() => s.featured!({ limit, lang }), FEATURED_MS, timers);
  if (!Array.isArray(got)) return [];
  const out: Shelf[] = [];
  for (const sh of got.slice(0, 8)) {
    if (!sh || typeof sh !== 'object' || !words((sh as any).title) || !Array.isArray((sh as any).items)) continue;
    const id = clip((sh as any).id, 60) || `${s.id}-${out.length}`;
    const items = (sh as any).items.slice(0, MAX_ITEMS).map((x: unknown) => cleanItem(x, s.id)).filter((x: StoreItem | null): x is StoreItem => !!x);
    if (items.length) out.push({ id, title: { fr: clip((sh as any).title.fr, 60), en: clip((sh as any).title.en, 60) }, items });
  }
  return out;
}

/** Revision 4: what a source tells of `items` (at most DETAILS_MAX), checked: [] when it has no `details`, throws, is late or
 *  answers anything else; an answer for an id not asked is dropped. */
export async function detailsOf(s: StoreSource, items: StoreItem[], lang: Lang, cc: string, timers?: Parameters<typeof bounded>[2]): Promise<Details[]> {
  if (typeof s.details !== 'function' || !Array.isArray(items) || !items.length) return [];
  const asked = items.slice(0, DETAILS_MAX);
  const ids = new Set(asked.map((i) => i.id));
  const got = await bounded(() => s.details!(asked, { lang, cc }), DETAILS_MS, timers);
  if (!Array.isArray(got)) return [];
  const out: Details[] = [];
  const seen = new Set<string>();
  for (const x of got.slice(0, DETAILS_MAX)) { const d = cleanDetails(x, lang); if (d && ids.has(d.id) && !seen.has(d.id)) { seen.add(d.id); out.push(d); } }
  return out;
}

/** Revision 4: the source's own launcher for an installed item: false when it has no `play`, throws, is late or says no. */
export async function playIn(s: StoreSource, item: StoreItem, timers?: Parameters<typeof bounded>[2]): Promise<boolean> {
  if (typeof s.play !== 'function') return false;
  return (await bounded(() => s.play!(item), PLAY_MS, timers)) === true;
}

/** Revision 4: the source's install question for an item, bounded as `play`: false when it has none, throws, is late or says no. */
export async function installIn(s: StoreSource, item: StoreItem, timers?: Parameters<typeof bounded>[2]): Promise<boolean> {
  if (typeof s.install !== 'function') return false;
  return (await bounded(() => s.install!(item), PLAY_MS, timers)) === true;
}
