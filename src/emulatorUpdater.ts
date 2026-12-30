import { notify } from './notify';
import { rpc, EmulatorFrequency, EmulatorUpdateEvent } from './rpc';
import { t } from './i18n';
import { mainRunningAppId } from './steamInternals';

// 30/11/2026: emulators always up to date. Never during a game: the emulators ROMDeck
// keeps up to date (its portable builds, the user's Flathub emulators) are checked, and those with a verified update
// are updated, saves copied first (emulator_updates.py).
// Audit (08/12/2026: kept automatic): setting « emulators_update_frequency » says when ROMDeck looks
// (« startup »: at start, first look 3 min after, then every 6 h — the cadence before the setting; « daily »: at most
// once a day; « never »: only on request) and « emulators_auto_update » whether what it finds is installed by itself
// or only announced. The automatic call asks the backend for its automatic policy (update_all_emulators(true)):
// previous version kept until the new one has started once, 48 h before a release without a published digest,
// never during a game (). The end of the job is announced « Dolphin 2509 → 2512 » (jobNotifier.ts).
export const EMULATOR_CHECK_EVERY_MS = 6 * 3600_000;
export const EMULATOR_CHECK_DAILY_MS = 24 * 3600_000;
const LOOK_MS = 30 * 60_000;
const FIRST_LOOK_MS = 3 * 60_000;
const CHECKED_KEY = 'romdeck.emulatorsCheckedAt';

export function emulatorFrequency(value: unknown): EmulatorFrequency {
  return value === 'daily' || value === 'never' ? value : 'startup';
}

export function emulatorCheckDue(checkedAtMs: number, now: number, frequency: EmulatorFrequency = 'startup'): boolean {
  if (frequency === 'never') return false;
  const every = frequency === 'daily' ? EMULATOR_CHECK_DAILY_MS : EMULATOR_CHECK_EVERY_MS;
  return !(checkedAtMs > 0) || now - checkedAtMs >= every || now < checkedAtMs;
}

/** One history line, in Steam's language: « Dolphin 2509 → 2512 ». */
export function emulatorEventLine(event: Pick<EmulatorUpdateEvent, 'kind' | 'label' | 'from' | 'to'>): string {
  const before = event.from || '?', after = event.to || '?';
  if (event.kind === 'rollback') return t('{name} : retour de {a} à {b}', { name: event.label, a: before, b: after });
  if (event.kind === 'confirmed') return t('{name} {b} a démarré · version précédente supprimée', { name: event.label, b: after });
  return `${event.label} ${before} → ${after}`;
}

function gameRunning(): boolean {
  return mainRunningAppId() !== 0;
}

function checkedAt(): number {
  try { return Number(localStorage.getItem(CHECKED_KEY) || 0); } catch { return 0; }
}

export function startEmulatorUpdater(): () => void {
  let live = true, timer = 0, busy = false;
  const look = async () => {
    if (!live || busy) return;
    busy = true;
    try {
      const config = await rpc.settings();
      const frequency = emulatorFrequency(config.emulators_update_frequency);
      if (gameRunning() || !emulatorCheckDue(checkedAt(), Date.now(), frequency)) return;
      const found = await rpc.emulatorUpdatesCheck();
      // A game may have started during the check: the update waits for the next look.
      if (gameRunning()) return;
      try { localStorage.setItem(CHECKED_KEY, String(Date.now())); } catch {}
      if (!found.available) return;
      if (config.emulators_auto_update === false) {
        notify({ level: 'info', title: t('Mise à jour des émulateurs'), key: 'romdeck-emulator-updates',
          body: t('{n} mise(s) à jour disponible(s) · Paramètres › Mise à jour de ROMDeck', { n: found.available }), duration: 6000 });
        return;
      }
      // Automatic policy on the backend; the end of the job is announced by the job notifier, version by version.
      await rpc.emulatorsUpdateAll(true);
    } catch {
      // Offline or a source unreachable: the next look tries again.
    } finally {
      busy = false;
      if (live) timer = window.setTimeout(look, LOOK_MS);
    }
  };
  timer = window.setTimeout(look, FIRST_LOOK_MS);
  return () => { live = false; window.clearTimeout(timer); };
}
