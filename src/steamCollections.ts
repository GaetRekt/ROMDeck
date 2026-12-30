/** Audit R-14 (18/11/2026): optional Steam collections « ROMDeck · <console> ».
 *
 * Off by default (Steam synchronises collections across devices). Only shortcuts ROMDeck
 * manages are added; a game the user put in one of these collections by hand stays, and
 * the user's own collections are never read or changed. Turning the option off deletes only
 * the collections whose name starts with the ROMDeck prefix.
 */
export const COLLECTION_PREFIX = 'Consoles · ';
/** Chart (13/12/2026, recalled 19/12): one more collection with every game of this place on the console, so that a
 *  « Playable » shelf built from Steam's collections is complete. The English name is recognised too, so switching language
 *  renames it instead of leaving the other behind.
 *  Charter 3.5 § 9 (20/12/2026, design review): no product in a collection's name. The names of before (« ROMDeck · <console> »,
 *  « [ROMDeck] Installés ») were this plugin's own: they are taken away once the new ones are made. */
export const INSTALLED_COLLECTION = 'Consoles · Installés';
export const INSTALLED_NAMES = [INSTALLED_COLLECTION, 'Consoles · Installed'];
export const OLD_COLLECTION_PREFIX = 'ROMDeck · ';
export const OLD_INSTALLED_NAMES = ['[ROMDeck] Installés', '[ROMDeck] Installed'];
const oldName = (name: unknown) => typeof name === 'string' && (name.startsWith(OLD_COLLECTION_PREFIX) || OLD_INSTALLED_NAMES.includes(name));
import { appStore, collectionStore } from './steamInternals';
import { trialActive } from './trialMark';
type Collection = {
  displayName: string; allApps: any[];
  AsDragDropCollection: () => { AddApps: (a: any[]) => void; RemoveApps: (a: any[]) => void };
  Save: () => Promise<void>; Delete: () => Promise<void>;
};
export type CollectionRow = { app_id: number; system: string; label: string };

export async function syncRomdeckCollections(rows: CollectionRow[], win: any = globalThis, installedName: string = INSTALLED_COLLECTION) {
  // Trial mark (trialMark.ts): no collection made or changed during a trial; the next sync after it catches up.
  if (trialActive(win)) return { ok: true, collections: 0, failed: 0 };
  const cs = collectionStore({ win }), store = appStore({ win });
  if (!cs || !store) return { ok: false, error: 'collectionStore unavailable', collections: 0 };
  const ours = new Set(rows.map((row) => row.app_id >>> 0));
  const groups = new Map<string, CollectionRow[]>();
  for (const row of rows) { const list = groups.get(COLLECTION_PREFIX + row.label) || []; list.push(row); groups.set(COLLECTION_PREFIX + row.label, list); }
  const installed = INSTALLED_NAMES.includes(installedName) ? installedName : INSTALLED_COLLECTION;
  if (rows.length) groups.set(installed, rows);
  let done = 0, failed = 0;
  // The names of before 20/12/2026, made by this plugin: what they hold (a Steam game the player put there by hand too) moves
  // to the new name, then the old one goes.
  try {
    for (const old of Array.from(cs.userCollections?.values?.() || []) as Collection[]) {
      const name = old?.displayName;
      if (!oldName(name)) continue;
      const tag = OLD_INSTALLED_NAMES.includes(name) ? installed : COLLECTION_PREFIX + name.slice(OLD_COLLECTION_PREFIX.length);
      const id = cs.GetCollectionIDByUserTag?.(tag);
      let target: Collection | undefined = id ? cs.GetCollection?.(id) : undefined;
      if (!target) { target = cs.NewUnsavedCollection?.(tag, undefined, []); if (target) await target.Save(); }
      if (!target) continue;
      const present = new Set((target.allApps || []).map((app: any) => Number(app?.appid) >>> 0));
      const moving = (old.allApps || []).filter((app: any) => !present.has(Number(app?.appid) >>> 0));
      if (moving.length) { target.AsDragDropCollection().AddApps(moving); await target.Save(); }
      await old.Delete();
    }
  } catch { /* the old names stay; the next pass tries again */ }
  for (const [tag, games] of groups) {
    try {
      const id = cs.GetCollectionIDByUserTag?.(tag);
      let collection: Collection | undefined = id ? cs.GetCollection?.(id) : undefined;
      if (!collection) { collection = cs.NewUnsavedCollection?.(tag, undefined, []); if (collection) await collection.Save(); }
      if (!collection) { failed++; continue; }
      const wanted = new Set(games.map((game) => game.app_id >>> 0));
      const current = collection.allApps || [];
      const present = new Set(current.map((app: any) => Number(app?.appid) >>> 0));
      // Remove only ROMDeck shortcuts filed under another console; keep anything else.
      const stale = current.filter((app: any) => { const appid = Number(app?.appid) >>> 0; return ours.has(appid) && !wanted.has(appid); });
      if (stale.length) collection.AsDragDropCollection().RemoveApps(stale);
      const missing = [...wanted].filter((appid) => !present.has(appid))
        .map((appid) => store.GetAppOverviewByAppID?.(appid) || store.m_mapApps?.get?.(appid)).filter(Boolean);
      if (missing.length) collection.AsDragDropCollection().AddApps(missing);
      if (stale.length || missing.length) await collection.Save();
      done++;
    } catch { failed++; }
  }
  // The same collection under the other language's name: removed, so there is only one.
  for (const other of INSTALLED_NAMES.filter((name) => name !== installed)) {
    try {
      const id = cs.GetCollectionIDByUserTag?.(other);
      const collection: Collection | undefined = id ? cs.GetCollection?.(id) : undefined;
      if (collection) await collection.Delete();
    } catch {}
  }
  return { ok: failed === 0, collections: done, failed };
}

export async function removeRomdeckCollections(win: any = globalThis) {
  const cs = collectionStore({ win });
  if (!cs?.userCollections) return { ok: false, removed: 0 };
  let removed = 0;
  for (const collection of Array.from(cs.userCollections.values()) as Collection[]) {
    const name = collection?.displayName;
    if (name?.startsWith(COLLECTION_PREFIX) || INSTALLED_NAMES.includes(name) || oldName(name)) { await collection.Delete(); removed++; }
  }
  return { ok: true, removed };
}
