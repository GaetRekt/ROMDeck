// Deep link into a catalog game sheet (20/12/2026, merged store « Découvrir » of NovaHome, contract nova.stores v1):
// another plugin's page asks ROMDeck to show one game, optionally with the focus on its install button. The request is
// kept here until the page reads it (the page may not be mounted yet), and announced by a window event when it is.
// No import: Node runs this file in the tests.

export const STORE_LINK_EVENT = 'romdeck-store-link';
const MAX_AGE_MS = 60_000;

export type StoreLink = { id: string; install: boolean; at: number };

let pending: StoreLink | null = null;
const changed = new Set<() => void>();

function now(): number { try { return Date.now(); } catch { return 0; } }

/** Remember « show this game » for the page and tell a mounted page. False for an invalid id. */
export function requestStoreLink(id: unknown, install = false, scope: any = globalThis): boolean {
  if (typeof id !== 'string' || !id || id.length > 200) return false;
  pending = { id, install: !!install, at: now() };
  try {
    const Ev = scope?.CustomEvent;
    if (typeof scope?.dispatchEvent === 'function' && typeof Ev === 'function') scope.dispatchEvent(new Ev(STORE_LINK_EVENT, { detail: { id } }));
  } catch { /* the page reads the request when it mounts */ }
  return true;
}

/** The request waiting for the page, taken once; a request older than a minute is dropped. */
export function takeStoreLink(): StoreLink | null {
  const link = pending;
  pending = null;
  if (!link || now() - link.at > MAX_AGE_MS) return null;
  return link;
}

/** Tell the merged store that what ROMDeck offers changed (a game installed or removed). */
export function storeChanged(): void {
  changed.forEach((cb) => { try { cb(); } catch { /* one listener */ } });
}

/** Listen to storeChanged(); returns the withdrawal. */
export function onStoreChanged(cb: () => void): () => void {
  changed.add(cb);
  return () => { changed.delete(cb); };
}

// Contract nova.stores revision 4 (23/12/2026): the catalogue games ROMDeck is acquiring now and their share done (an
// integer 0..100), set by the task poller, read by the merged store's source; a change tells the progress listeners.
const ACQUISITIONS_MAX = 24;
let acquisitions: Record<string, number> = {};
const progressed = new Set<() => void>();

/** The games being acquired now, from the running tasks (`game_id`, `progress`). True when it changed. */
export function storeAcquisitions(jobs: ReadonlyArray<{ game_id?: unknown; progress?: unknown }>): boolean {
  const next: Record<string, number> = {};
  for (const job of Array.isArray(jobs) ? jobs : []) {
    const id = job?.game_id;
    if (typeof id !== 'string' || !id || id.length > 240) continue;
    if (!(id in next) && Object.keys(next).length >= ACQUISITIONS_MAX) continue;
    const share = Math.max(0, Math.min(100, Math.floor(Number(job.progress) || 0)));
    next[id] = Math.max(next[id] ?? 0, share);
  }
  const before = Object.keys(acquisitions), after = Object.keys(next);
  if (before.length === after.length && after.every((id) => acquisitions[id] === next[id])) return false;
  acquisitions = next;
  progressed.forEach((cb) => { try { cb(); } catch { /* one listener */ } });
  return true;
}

/** The games being acquired now (a copy). */
export function storeAcquisitionsNow(): Record<string, number> {
  return { ...acquisitions };
}

/** Listen to the acquisitions' changes; returns the withdrawal. */
export function onStoreProgress(cb: () => void): () => void {
  progressed.add(cb);
  return () => { progressed.delete(cb); };
}
