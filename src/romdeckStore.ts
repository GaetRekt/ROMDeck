// ROMDeck's source in the console's merged store (20/12/2026, demand T-STORE of 19/12; contract src/novaStores.ts, MIT,
// copied unchanged from NovaHome / GameDeck). The catalog is read by the backend call get_store_games, the one NovaHome's
// bridge used, so both give the same games; registering under the id 'romdeck' replaces that bridge.
//
// - search: from 2 characters, at most 24 games, ranked by the backend (sort 'relevance', 26/12/2026);
// - featured: one shelf per console that has games (the well-known consoles first, in the order of ROMDeck's own Discover,
//   each with its titles that have the most versions), nothing while a game runs; the catalog (GameSourceHub) may answer
//   after the reader's 8 s: the late answer is kept and announced by the `nova-stores` event, the reader then asks again;
// - open / install: ROMDeck's own sheet of that game; install only puts the focus on ROMDeck's install button.
//
// Design review (20/12/2026, contract revision 3): the title a player says (romTitle), one item per game and console
// (the dumps of a game are its variants, chosen on the sheet; every item carries `keys.group`), `platform` = its console
// (`ps4`, `switch`…, never an emulator), the place « Consoles » (a PS4 game is not a retro game), shelves named by their
// console, `adult: true` when the catalogue or IGDB (theme « Erotic ») says so.
//
// Contract revision 4 (23/12/2026, NovaHome's unified store: one tile and one sheet per game, every source a line of it):
// - `year` of each game, `get: 'install'` when the catalogue has a version ROMDeck can install (else 'open');
// - `keys.igdb` whenever the catalogue knows it (it joins the same game across consoles and with its PC edition); never a
//   Steam app id, which would present a ROM as a PC game;
// - `install`: ROMDeck's sheet of that game, the focus on its install button; A there opens ROMDeck's own question
//   (version, emulator, storage, confirmation); B goes back to the store. Never an install by itself;
// - `play`: the installed ROM started by its Steam shortcut; false when it has none (the reader plays the library's);
// - `state: 'installing'` and `progress` while ROMDeck acquires the game, the `nova-stores` event on each change;
// - `details`: only what the catalogue's listing already gave (no request of its own, nothing during a game). No `rating`,
//   no `size`.
// 24/12/2026 (NovaHome: sheets with two or three lines): `about`, a short description (≤ 600 characters) only in a language
// the catalogue says (GameSourceHub's `descriptions` and `descriptionLanguage`, IGDB's English summary; Wikipedia's text
// says so and its licence); `genres` said in the language asked (gameKinds.ts, the common IGDB names only); a game's
// `keys.igdb` and `about` taken from another of its dumps, or from its sheet once opened (backend), when its first has none.
import { registerStore, NOVA_STORES_EVENT, DETAILS_MAX, type Details, type Lang, type Mode, type Shelf, type StoreItem, type StoreSource } from './novaStores';
import { groupVariants, readableTitle, variantKey } from './romTitle';
import { requestStoreLink, onStoreChanged, onStoreProgress, storeAcquisitionsNow } from './storeLink';
import { orderStoreFacets } from './discoverOrder';
import { genreKnown, genreLabel } from './gameKinds';

export const SOURCE_ID = 'romdeck';
export const SEARCH_MIN = 2, SEARCH_MAX = 24, SHELVES_MAX = 8;
const FEATURED_WAIT_MS = 7000, FEATURED_FRESH_MS = 10 * 60_000;
/** Rows kept in memory for `details` (the games the reader was given), and dumps remembered for their game. */
const SEEN_MAX = 600, VARIANTS_MAX = 2400;

export type CatalogRow = {
  id?: unknown; title?: unknown; system?: unknown; platform_label?: unknown; cover_url?: unknown;
  artwork?: Record<string, unknown> | null; artwork_meta?: Record<string, unknown> | null; igdb_id?: unknown; installed?: unknown;
  adult?: unknown; themes?: unknown;
  // Revision 4 (23/12/2026): facts of the listing (gsh_store._card), the number of dumps of this game, and the game's dumps.
  release_year?: unknown; release_date?: unknown; developer?: unknown; publisher?: unknown; game_modes?: unknown;
  max_local_players?: unknown; multiplayer_details?: unknown; screenshots?: unknown; available_release_count?: unknown;
  availability?: unknown; variant_count?: unknown; variant_ids?: unknown;
  // 24/12/2026: short descriptions by language and IGDB's genres.
  about?: unknown; genres?: unknown;
};
type Page = { items?: CatalogRow[] } | null | undefined;
export type Facet = { id: string; label: string; count: number };
export type StoreDeps = {
  /** get_store_games(query, system, …, sort, available_only, false, limit, 0, '') */
  // 26/12/2026: 'relevance' for a search — the backend reads more than the first alphabetical page and puts first the
  // names holding the words typed (wherever they stand), the games the catalogue recognises, then the best known.
  games: (query: string, system: string, sort: 'title' | 'variants' | 'relevance', availableOnly: boolean, limit: number) => Promise<Page>;
  /** get_store_facets(): the consoles of the catalog, with their number of games */
  consoles: () => Promise<Facet[] | null | undefined>;
  gameRunning: () => boolean;
  navigate: () => void;
  /** Revision 4: start the present ROM of one of these catalogue games by its Steam shortcut; false when there is none. */
  play?: (gameIds: string[]) => Promise<boolean> | boolean;
  scope?: any;
};

function text(value: unknown, max: number): string {
  return typeof value === 'string' ? value.trim().slice(0, max) : '';
}

/** The contract's `keys.group` of a game on a console: the same for all its dumps. */
export function groupKey(system: unknown, title: unknown): string {
  return `${SOURCE_ID}:${variantKey(system, title).replace(/[^a-z0-9:]+/g, '-').replace(/-+$/, '')}`.slice(0, 180);
}

/** Adult content as the catalogue or IGDB says it (its own mark, or IGDB's theme « Erotic »). */
export function isAdult(row: CatalogRow): boolean {
  if (row?.adult === true) return true;
  return Array.isArray(row?.themes) && row.themes.some((theme) => typeof theme === 'string' && /^erotic$/i.test(theme.trim()));
}

// A wide image is offered as `hero` or `landscape` only when the catalogue declares it a drawn illustration
// (IGDB artworks, publisher key art): launchers show these full frame, and a screenshot or a title screen cropped
// to 16:9 looks broken there. Without one the fields stay empty and the cover stands for the game.
const SCREEN_URL = /named_(?:titles|snaps)|thumbnails\.libretro|\/snaps?\/|\/titles?\/|screenshot/i;

/** The wide image of `slot` ('hero' or 'header') when it is a declared illustration, else ''. */
export function wideIllustration(row: CatalogRow, slot: 'hero' | 'header'): string {
  const art = row?.artwork && typeof row.artwork === 'object' ? row.artwork : {};
  const metas = row?.artwork_meta && typeof row.artwork_meta === 'object' ? row.artwork_meta : {};
  const meta = (metas as Record<string, any>)[slot];
  const url = text(art[slot], 2000);
  return url && meta && typeof meta === 'object' && meta.illustration === true && !SCREEN_URL.test(url) ? url : '';
}

// Titles a featured shelf never opens with: Super Mario Bros. on NES leads every "most versions" order and is
// the cartridge most catalogues show first, so each console's shelf would open on the same title screen.
const NEVER_FIRST: ReadonlyArray<{ platform: string; title: RegExp }> = [
  { platform: 'nes', title: /^super mario bros\.?$/i },
];

function neverFirst(item: StoreItem): boolean {
  return NEVER_FIRST.some((rule) => rule.platform === item.platform && rule.title.test(item.title));
}

/** Featured order: games with a real wide illustration first, the catalogue's order otherwise, and never a
 *  NEVER_FIRST title at the head of the shelf. */
export function featuredOrder(items: StoreItem[]): StoreItem[] {
  const wide = (item: StoreItem) => (item.art?.hero || item.art?.landscape ? 0 : 1);
  const ordered = items.map((item, index) => ({ item, index }))
    .sort((a, b) => wide(a.item) - wide(b.item) || a.index - b.index).map(({ item }) => item);
  const head = ordered.findIndex((item) => !neverFirst(item));
  if (head > 0) ordered.unshift(...ordered.splice(head, 1));
  return ordered;
}

/** The year the game came out, as the catalogue says it, or undefined. */
export function releaseYear(row: CatalogRow): number | undefined {
  const year = Number(row?.release_year);
  if (Number.isInteger(year) && year >= 1950 && year <= 2100) return year;
  const day = /^(\d{4})-\d{2}-\d{2}$/.exec(text(row?.release_date, 10));
  const fromDay = day ? Number(day[1]) : NaN;
  return fromDay >= 1950 && fromDay <= 2100 ? fromDay : undefined;
}

/** True when the catalogue has a version of this game that ROMDeck can install (a release with a file to get). */
export function canInstall(row: CatalogRow): boolean {
  const availability = row?.availability && typeof row.availability === 'object' ? row.availability as Record<string, unknown> : {};
  return Number(row?.available_release_count) > 0 || availability.hasReleaseCandidates === true;
}

/** The catalogue's IGDB id (digits, no leading zero), or ''. */
function igdbOf(row: CatalogRow): string {
  const raw = typeof row?.igdb_id === 'number' && Number.isInteger(row.igdb_id) ? String(row.igdb_id) : text(row?.igdb_id, 20);
  return /^[1-9]\d{0,11}$/.test(raw) ? raw : '';
}

export const ABOUT_MAX = 600;

/** A description for `details.about`: whitespace folded, at most ABOUT_MAX characters, cut after the last full sentence
 *  that fits (when that keeps a third of it), else after a word, with « … ». */
export function shortAbout(value: unknown, max = ABOUT_MAX): string {
  const all = typeof value === 'string' ? value.replace(/\s+/g, ' ').trim() : '';
  if (all.length <= max) return all;
  const head = all.slice(0, max - 1);
  const sentence = Math.max(head.lastIndexOf('. '), head.lastIndexOf('! '), head.lastIndexOf('? '));
  if (sentence >= max / 3) return head.slice(0, sentence + 1);
  const space = head.lastIndexOf(' ');
  return (space >= max / 3 ? head.slice(0, space) : head).replace(/[\s,;:–—-]+$/, '') + '…';
}

/** The row's short description in `lang`, or '' when the catalogue gave none in that language. */
export function aboutOf(row: CatalogRow, lang: Lang): string {
  const about = row?.about && typeof row.about === 'object' && !Array.isArray(row.about) ? row.about as Record<string, unknown> : {};
  return shortAbout(about[lang]);
}

/** One catalog row as a store item, or null without an id, a title or a console. */
export function toItem(row: CatalogRow): StoreItem | null {
  const id = text(row?.id, 180), platform = text(row?.system, 32).toLowerCase();
  const title = readableTitle(text(row?.title, 300)).slice(0, 120);
  if (!id || !title || !platform) return null;
  const art = row?.artwork && typeof row.artwork === 'object' ? row.artwork : {};
  const portrait = text(art.cover, 2000) || text(row?.cover_url, 2000);
  const landscape = wideIllustration(row, 'header'), hero = wideIllustration(row, 'hero');
  const igdb = igdbOf(row);
  const label = text(row?.platform_label, 60);
  const year = releaseYear(row);
  const installed = row?.installed === true;
  // Revision 4: no `keys.steam` on a ROM — the reader would take a Steam app id for the key of a PC game.
  return {
    source: SOURCE_ID, id, title, platform,
    keys: { gsh: id, group: groupKey(platform, title), ...(igdb ? { igdb } : {}) },
    ...(isAdult(row) ? { adult: true as const } : {}),
    art: { ...(portrait ? { portrait } : {}), ...(landscape ? { landscape } : {}), ...(hero ? { hero } : {}) },
    state: installed ? 'installed' : 'available',
    ...(label ? { facts: [label] } : {}),
    ...(year !== undefined ? { year } : {}),
    ...(installed ? {} : { get: canInstall(row) ? 'install' as const : 'open' as const }),
  };
}

const EMULATED: Record<Lang, string> = { fr: 'avec émulateur', en: 'with an emulator' };
const RUNS_MAX = 40;

/** The game modes the catalogue's facts say (IGDB's game modes and multiplayer details); a bare « Multiplayer » says
 *  neither local nor online, so it gives none. */
export function modesOf(row: CatalogRow): Mode[] {
  const modes = new Set<Mode>();
  for (const raw of Array.isArray(row?.game_modes) ? row.game_modes.slice(0, 12) : []) {
    const mode = typeof raw === 'string' ? raw.toLowerCase() : '';
    if (/single/.test(mode)) modes.add('solo');
    if (/split/.test(mode)) { modes.add('split'); modes.add('local'); }
    if (/co-?op/.test(mode)) modes.add('coop');
    if (/massively|\bmmo\b|battle royale/.test(mode)) modes.add('online');
  }
  const multi = row?.multiplayer_details && typeof row.multiplayer_details === 'object' ? row.multiplayer_details as Record<string, unknown> : {};
  if (multi.offlinecoop === true) { modes.add('local'); modes.add('coop'); }
  if (multi.splitscreen === true) { modes.add('split'); modes.add('local'); }
  if (multi.lancoop === true) { modes.add('lan'); modes.add('coop'); }
  if (multi.onlinecoop === true) { modes.add('online'); modes.add('coop'); }
  if (Number(multi.offlinemax) > 1 || Number(row?.max_local_players) > 1) modes.add('local');
  if (Number(multi.onlinemax) > 1) modes.add('online');
  const order: Mode[] = ['solo', 'local', 'split', 'online', 'coop', 'pvp', 'lan'];
  return order.filter((mode) => modes.has(mode));
}

/** Revision 4: the facts of one game for the reader, from its catalogue row only (no request), or null. */
export function rowDetails(id: string, row: CatalogRow | undefined, lang: Lang): Details | null {
  if (!row || typeof id !== 'string' || !id) return null;
  const out: Details = { id, lang };
  const year = releaseYear(row), date = text(row.release_date, 10);
  if (year !== undefined || /^\d{4}-\d{2}-\d{2}$/.test(date))
    out.released = { ...(/^\d{4}-\d{2}-\d{2}$/.test(date) ? { date } : {}), ...(year !== undefined ? { year } : {}) };
  const developer = text(row.developer, 60), publisher = text(row.publisher, 60);
  if (developer) out.developer = developer;
  if (publisher) out.publisher = publisher;
  const players = Number(row.max_local_players);
  if (Number.isInteger(players) && players >= 1 && players <= 64) out.players = { min: 1, max: players };
  const modes = modesOf(row);
  if (modes.length) out.modes = modes;
  const about = aboutOf(row, lang);
  if (about) out.about = about;
  // Genres in the language asked: in French only the names gameKinds.ts says in French.
  const genres: string[] = [];
  for (const raw of Array.isArray(row.genres) ? row.genres.slice(0, 12) : []) {
    if (typeof raw !== 'string' || (lang === 'fr' && !genreKnown(raw))) continue;
    const said = genreLabel(raw, lang).slice(0, 40);
    if (said && !genres.includes(said)) genres.push(said);
    if (genres.length >= 3) break;
  }
  if (genres.length) out.genres = genres;
  const label = text(row.platform_label, RUNS_MAX);
  if (label) { const said = `${label} · ${EMULATED[lang]}`; out.runs = { console: said.length <= RUNS_MAX ? said : label }; }
  const versions = Number(row.variant_count);
  if (Number.isInteger(versions) && versions >= 1 && versions <= 999) out.versions = versions;
  const art = row.artwork && typeof row.artwork === 'object' ? row.artwork : {};
  const logo = text(art.logo, 1000);
  if (/^https:\/\//.test(logo)) out.logo = logo;
  const shots = (Array.isArray(row.screenshots) ? row.screenshots : []).map((url) => text(url, 1000)).filter((url) => /^https:\/\//.test(url)).slice(0, 4);
  if (shots.length) out.shots = shots;
  if (isAdult(row)) out.adult = true;
  return Object.keys(out).length > 2 ? out : null;
}

/** One shelf per console that has games, in the order the catalog gives them. */
export function shelvesOf(rows: CatalogRow[], limit: number): Shelf[] {
  const shelves = new Map<string, Shelf>();
  for (const row of onePerGame(rows)) {
    const item = toItem(row);
    if (!item) continue;
    let shelf = shelves.get(item.platform);
    if (!shelf) {
      if (shelves.size >= SHELVES_MAX) continue;
      const name = text(row.platform_label, 60) || item.platform.toUpperCase();
      shelf = { id: `${SOURCE_ID}:${item.platform}`, title: { fr: name, en: name }, items: [] };
      shelves.set(item.platform, shelf);
    }
    if (shelf.items.length < limit) shelf.items.push(item);
  }
  return [...shelves.values()];
}

/** One row per game and console (its first dump stands for it), in the catalogue's order. Revision 4: the game is
 *  installed when one of its dumps is, and its row keeps how many dumps it has and their ids. */
export function onePerGame(rows: CatalogRow[]): CatalogRow[] {
  const keyed = rows.filter((row) => row && typeof row.id === 'string' && row.id && typeof row.title === 'string')
    .map((row) => ({ ...row, id: row.id as string, title: row.title as string, system: String(row.system || '').toLowerCase() }));
  return groupVariants(keyed).map(({ variants, ...row }) => {
    // 24/12/2026: the game's IGDB id, short description and genres from another of its dumps when the first has none.
    const igdbRow = igdbOf(row) ? null : variants.find((variant) => igdbOf(variant));
    const hasAbout = (value: CatalogRow) => !!(aboutOf(value, 'fr') || aboutOf(value, 'en'));
    const aboutRow = hasAbout(row) ? null : variants.find(hasAbout);
    const hasGenres = (value: CatalogRow) => Array.isArray(value.genres) && value.genres.length > 0;
    const genresRow = hasGenres(row) ? null : variants.find(hasGenres);
    return {
      ...row, installed: variants.some((variant) => variant.installed === true),
      variant_count: variants.length, variant_ids: variants.map((variant) => variant.id).slice(0, 24),
      ...(igdbRow ? { igdb_id: igdbRow.igdb_id } : {}), ...(aboutRow ? { about: aboutRow.about } : {}),
      ...(genresRow ? { genres: genresRow.genres } : {}),
    };
  });
}

/** The `nova-stores` event of ROMDeck's source on `scope`. Never throws. */
function announceOn(scope: any) {
  try {
    const where = scope ?? globalThis, Ev = where?.CustomEvent;
    if (typeof where?.dispatchEvent === 'function' && typeof Ev === 'function') where.dispatchEvent(new Ev(NOVA_STORES_EVENT, { detail: { id: SOURCE_ID } }));
  } catch { /* the next home shows it */ }
}

export function romdeckSource(deps: StoreDeps): StoreSource {
  let featured: { at: number; shelves: Shelf[] } | null = null;
  let loading: Promise<Shelf[]> | null = null;
  const announce = () => announceOn(deps.scope);
  // Revision 4: the rows of the games given to the reader (for `details`), and each dump's game (for `progress`, `play`).
  const seen = new Map<string, CatalogRow>();
  const gameOf = new Map<string, string>();
  const remember = (rows: CatalogRow[]) => {
    for (const row of rows) {
      const id = text(row?.id, 180);
      if (!id) continue;
      seen.delete(id); seen.set(id, row);
      for (const variant of Array.isArray(row.variant_ids) ? row.variant_ids : []) if (typeof variant === 'string' && variant) gameOf.set(variant, id);
    }
    while (seen.size > SEEN_MAX) seen.delete(seen.keys().next().value as string);
    if (gameOf.size > VARIANTS_MAX) gameOf.clear();
  };
  const dumpsOf = (id: string): string[] => {
    const ids = [id];
    const row = seen.get(id);
    for (const variant of Array.isArray(row?.variant_ids) ? row!.variant_ids as unknown[] : []) if (typeof variant === 'string' && variant && !ids.includes(variant)) ids.push(variant);
    return ids.slice(0, 24);
  };
  /** The item as it is now: « installing » with its share done while ROMDeck acquires one of its dumps. */
  const live = (item: StoreItem): StoreItem => {
    if (item.state === 'installed') return item;
    const acquiring = storeAcquisitionsNow();
    let progress: number | undefined;
    for (const [gameId, share] of Object.entries(acquiring)) {
      if (gameId === item.id || gameOf.get(gameId) === item.id) progress = Math.max(progress ?? 0, share);
    }
    if (progress === undefined) return item;
    return { ...item, state: 'installing', progress };
  };
  const items = (rows: CatalogRow[], limit: number): StoreItem[] => {
    const grouped = onePerGame(rows);
    remember(grouped);
    return grouped.map(toItem).filter((item): item is StoreItem => !!item).slice(0, limit);
  };
  const load = (limit: number): Promise<Shelf[]> => {
    if (!loading) {
      loading = Promise.resolve(deps.consoles())
        .then((facets) => {
          const known = orderStoreFacets((Array.isArray(facets) ? facets : []).filter((f) => f && typeof f.id === 'string' && Number(f.count) > 0)
            .map((f) => ({ id: f.id, label: String(f.label || f.id) })) ).slice(0, SHELVES_MAX);
          return Promise.all(known.map((facet) => Promise.resolve(deps.games('', facet.id, 'variants', false, limit))
            .then((page) => {
              const rows = Array.isArray(page?.items) ? page!.items! : [];
              remember(onePerGame(rows));
              const shelf = shelvesOf(rows, limit)[0];
              return shelf ? { ...shelf, items: featuredOrder(shelf.items) } : null;
            })
            .catch(() => null)));
        })
        .then((list) => { const shelves = list.filter((shelf): shelf is Shelf => !!shelf && shelf.items.length > 0); featured = { at: Date.now(), shelves }; return shelves; })
        .catch(() => [] as Shelf[])
        .finally(() => { loading = null; });
    }
    return loading;
  };
  return {
    version: 1, id: SOURCE_ID, plugin: 'ROMDeck', place: { fr: 'Consoles', en: 'Consoles' }, product: 'ROMDeck', kinds: ['retro'],
    async search(q: string, o: { limit: number; lang: Lang }) {
      const query = typeof q === 'string' ? q.trim() : '';
      if (query.length < SEARCH_MIN) return [];
      const limit = Math.max(1, Math.min(SEARCH_MAX, Number(o?.limit) || SEARCH_MAX));
      const page = await deps.games(query, '', 'relevance', false, limit);
      return items(Array.isArray(page?.items) ? page!.items! : [], limit).map(live);
    },
    async featured(o: { limit: number; lang: Lang }) {
      if (deps.gameRunning()) return [];
      const limit = Math.max(1, Math.min(60, Number(o?.limit) || 12));
      const now = (shelves: Shelf[]) => shelves.map((shelf) => ({ ...shelf, items: shelf.items.map(live) }));
      if (featured && Date.now() - featured.at < FEATURED_FRESH_MS) return now(featured.shelves);
      let late = false;
      const work = load(limit);
      const timer = new Promise<null>((resolve) => setTimeout(() => resolve(null), FEATURED_WAIT_MS));
      const shelves = await Promise.race([work, timer]);
      if (shelves) return now(shelves);
      late = true;
      void work.then((value) => { if (late && value.length) announce(); });
      return [];
    },
    open(item: StoreItem) {
      if (!requestStoreLink(item?.id, false, deps.scope)) return false;
      deps.navigate();
      return true;
    },
    // ROMDeck's sheet with the focus on « Installer »: the question (version, emulator, storage, confirmation) stays
    // ROMDeck's and nothing is installed until the player confirms it there. Answers at once (the reader bounds it to 4 s).
    install(item: StoreItem) {
      if (!requestStoreLink(item?.id, true, deps.scope)) return false;
      deps.navigate();
      return true;
    },
    async play(item: StoreItem) {
      const id = text(item?.id, 180);
      if (!id || typeof deps.play !== 'function' || deps.gameRunning()) return false;
      try { return (await deps.play(dumpsOf(id))) === true; } catch { return false; }
    },
    async details(asked: StoreItem[], o: { lang: Lang; cc: string }) {
      if (!Array.isArray(asked) || deps.gameRunning()) return [];
      const lang: Lang = o?.lang === 'en' ? 'en' : 'fr';
      return asked.slice(0, DETAILS_MAX).map((item) => { const id = text(item?.id, 180); return rowDetails(id, seen.get(id), lang); })
        .filter((details): details is Details => !!details);
    },
    subscribe(cb: () => void) {
      return onStoreChanged(() => { featured = null; cb(); });
    },
  };
}

/** Register ROMDeck in the merged store; returns the withdrawal (plugin unload). Never throws. Revision 4: an
 *  acquisition that starts, moves or ends sends the `nova-stores` event, so the reader reads the item's state again. */
export function registerRomdeckStore(deps: StoreDeps): () => void {
  try {
    const off = registerStore(romdeckSource(deps), deps.scope);
    const stop = onStoreProgress(() => announceOn(deps.scope));
    return () => { stop(); off(); };
  } catch { return () => undefined; }
}
