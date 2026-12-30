import { useEffect, useRef } from 'react';
import type { RefObject } from 'react';
import { readJobs } from './jobsStore';
import { focusTimeout } from './controllerNavigation';
import { notify } from './notify';

/** Field report of 30/12/2026, point 14: the open home kept « 9 » games 30 s after the automatic scan had put 24 in the
 *  library. While ``active`` (the home is shown), a scan that completes, seen in the shared job list, calls ``reload``. */
export function useScanCompletionReload(active: boolean, reload: () => Promise<unknown> | unknown, everyMs = 4000): void {
  const seen = useRef(0);
  useEffect(() => {
    if (!active) return;
    let stopped = false;
    const check = async () => {
      try {
        const rows = await readJobs(2000);
        const done = rows.filter(job => job.kind === 'scan' && job.state === 'complete').reduce((latest, job) => Math.max(latest, Number(job.updated_at) || 0), 0);
        if (!seen.current) { seen.current = done || 1; return; }
        if (done > seen.current) { seen.current = done; if (!stopped) await reload(); }
      } catch {}
    };
    void check();
    const timer = window.setInterval(() => void check(), everyMs);
    return () => { stopped = true; window.clearInterval(timer); };
  }, [active, reload, everyMs]);
}

/** Field report of 30/12/2026 (GameCube .dol): « Enregistrer puis lancer » failed with its message below the bottom of the
 *  screen, so nothing seemed to happen. The message of the players sheet is brought into view and also notified. */
export function useLaunchErrorInView(open: boolean, error: string, sheet: RefObject<HTMLElement | null>): void {
  useEffect(() => {
    if (!open || !error) return;
    const handles = [0, 120].map(delay => focusTimeout(() => {
      const box = sheet.current?.querySelector<HTMLElement>('.romdeck-launch-feedback');
      try { box?.scrollIntoView?.({ block: 'center' }); } catch {}
    }, delay));
    notify({ title: 'ROMDeck', body: error, level: 'error' });
    return () => handles.forEach(handle => window.clearTimeout(handle));
  }, [open, error, sheet]);
}
