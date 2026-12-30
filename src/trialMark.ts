/** Trial mark (23/12/2026). The console's notification host reads `globalThis.ROMDeckTrial` on Steam's window while a
 *  trial of this plugin runs (a test ROM acquired, then played). While the mark is set, ROMDeck keeps nothing: no Steam
 *  shortcut or collection made for the trial's ROM, no note remembered on a game's page. The mark is only read here,
 *  never set; a mark still set when the plugin loads is left over from an interrupted trial: it is cleared, with one line
 *  in the log, so that the plugin does not stay silent.
 *  Two meanings since ConsoleDeck 0.34.0 (24/12/2026):
 *  - the string 'wake': ROMDeck still hands its notes to the console's queue (`nova.notify`), which shows them and wakes
 *    the screen; no Steam toast in its place, no sound of ROMDeck's own, and nothing kept, as above;
 *  - any other truthy value: ROMDeck says nothing at all (no toast, no note to the console, no sound) and keeps nothing. */
export const TRIAL_MARK = 'ROMDeckTrial';
export const TRIAL_CLEARED_LOG = `[ROMDeck] trial mark ${TRIAL_MARK} was still set at load; cleared`;

export const TRIAL_WAKE = 'wake';
export type TrialMode = 'off' | 'silent' | 'wake';

/** `off` without the mark, `wake` for the string 'wake', `silent` for any other truthy value. Never throws. */
export function trialMode(scope: any = globalThis): TrialMode {
  try {
    const value = scope?.[TRIAL_MARK];
    return !value ? 'off' : value === TRIAL_WAKE ? 'wake' : 'silent';
  } catch { return 'off'; }
}

/** True while the trial mark is set (any truthy value, 'wake' included): ROMDeck keeps nothing. Never throws. */
export function trialActive(scope: any = globalThis): boolean {
  return trialMode(scope) !== 'off';
}

/** True while the mark asks for silence (set, and not 'wake'): no note leaves ROMDeck at all. Never throws. */
export function trialSilent(scope: any = globalThis): boolean {
  return trialMode(scope) === 'silent';
}

/** At load: a mark still set is cleared and logged once. True when one was cleared. */
export function clearStaleTrialMark(scope: any = globalThis, log: (line: string) => void = (line) => { try { console.info(line); } catch {} }): boolean {
  if (!trialActive(scope)) return false;
  try { delete scope[TRIAL_MARK]; } catch {}
  try { if (scope?.[TRIAL_MARK]) scope[TRIAL_MARK] = 0; } catch {}
  log(TRIAL_CLEARED_LOG);
  return true;
}

/** Games acquired during a trial: the start-up sweep of missing shortcuts must not make theirs once the mark is gone.
 *  Kept for three days (the sweep looks back 72 hours at most), twenty games at most. */
const TRIAL_ROMS_KEY = 'romdeck.trialRoms';
export const TRIAL_ROM_TTL_MS = 72 * 3600_000;

function readTrialRoms(storage: Storage | undefined, now: number): Record<string, number> {
  try {
    const value = JSON.parse(storage?.getItem(TRIAL_ROMS_KEY) || '{}');
    if (!value || typeof value !== 'object' || Array.isArray(value)) return {};
    return Object.fromEntries(Object.entries(value).filter(([id, at]) => /^[a-f0-9]{8,64}$/.test(id) && now - Number(at) < TRIAL_ROM_TTL_MS)) as Record<string, number>;
  } catch { return {}; }
}

export function rememberTrialRom(romId: string, now = Date.now(), storage: Storage | undefined = globalThis.localStorage): void {
  if (!/^[a-f0-9]{8,64}$/.test(romId)) return;
  const roms = readTrialRoms(storage, now);
  roms[romId] = now;
  const kept = Object.entries(roms).sort((a, b) => b[1] - a[1]).slice(0, 20);
  try { storage?.setItem(TRIAL_ROMS_KEY, JSON.stringify(Object.fromEntries(kept))); } catch {}
}

export function isTrialRom(romId: string, now = Date.now(), storage: Storage | undefined = globalThis.localStorage): boolean {
  return Object.prototype.hasOwnProperty.call(readTrialRoms(storage, now), romId);
}
