import { rpc, Job } from './rpc';

/** Audit v3 O-03: one reader for the job list shared by the Downloads tab (2 s), the job
 *  notifier (20 s) and anything else that needs it. A request already on its way is shared, and
 *  a result younger than `maxAgeMs` is reused instead of asking the backend again. */
let latest: { at: number; rows: Job[] } | null = null;
let inflight: Promise<Job[]> | null = null;

export function readJobs(maxAgeMs = 1500): Promise<Job[]> {
  if (latest && Date.now() - latest.at < maxAgeMs) return Promise.resolve(latest.rows);
  if (inflight) return inflight;
  const pending = rpc.jobs().then(rows => {
    latest = { at: Date.now(), rows: Array.isArray(rows) ? rows : [] };
    return latest.rows;
  });
  inflight = pending;
  const clear = () => { if (inflight === pending) inflight = null; };
  pending.then(clear, clear);
  return pending;
}

/** Audit v3 O-01: the Downloads tab polls every 2 s; an unchanged list must not re-render the
 *  whole page (game page and grid included). Compares every field, in order. */
export function sameJobs(a: readonly Job[] | null | undefined, b: readonly Job[] | null | undefined): boolean {
  if (a === b) return true;
  if (!a || !b || a.length !== b.length) return false;
  for (let index = 0; index < a.length; index++) {
    if (a[index] === b[index]) continue;
    try { if (JSON.stringify(a[index]) !== JSON.stringify(b[index])) return false; } catch { return false; }
  }
  return true;
}
