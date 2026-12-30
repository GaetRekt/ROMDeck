// Audit (07/12/2026): definePlugin used to start the route, the notifiers, the Steam game page patch,
// presence and netplay one after the other, without a guard. One that threw (a Steam internal that changed) failed the
// whole plugin and left the /romdeck route registered without removal, a duplicate at the next reload.
// Each starter now runs on its own; the stop of every one that did start is kept, and stopAll() runs them in reverse
// order (the route, started first, is removed last), each on its own as well.

export type Starter = [name: string, start: () => (() => void)];

export function startAll(starters: Starter[], report: (message: string, error: unknown) => void = defaultReport): () => void {
  const stops: [string, () => void][] = [];
  for (const [name, start] of starters) {
    try {
      const stop = start();
      stops.push([name, typeof stop === 'function' ? stop : () => {}]);
    } catch (error) {
      report(`[ROMDeck] ${name} did not start`, error);
    }
  }
  let stopped = false;
  return () => {
    if (stopped) return;
    stopped = true;
    for (const [name, stop] of stops.reverse()) {
      try { stop(); } catch (error) { report(`[ROMDeck] ${name} did not stop`, error); }
    }
  };
}

function defaultReport(message: string, error: unknown) {
  try { console.error(message, error); } catch {}
}
