import { notify } from './notify';
import { Navigation } from '@decky/ui';
import { rpc } from './rpc';
import { t } from './i18n';
import { mainRunningAppId } from './steamInternals';
import { isNewerVersion, updateNote } from './updateOffer';

// 21/11/2026: updates « like GameDeck », from the repository's releases.
// ROMDeck runs without root and Decky Loader installs plugins with its own confirmation:
// ROMDeck checks by itself (every 6 h, setting on by default), tells once per version, and
// the install stays one press in Settings, confirmed by Decky. Never during a game.
export const CHECK_EVERY_MS = 6 * 3600_000;
const LOOK_MS = 30 * 60_000;
const FIRST_LOOK_MS = 90_000;
const ANNOUNCED_KEY = 'romdeck.updateAnnounced';

export function updateDue(checkedAtSeconds: number, now: number): boolean {
  return !(checkedAtSeconds > 0) || now - checkedAtSeconds * 1000 >= CHECK_EVERY_MS;
}

function gameRunning(): boolean {
  return mainRunningAppId() !== 0;
}

function announced(): string {
  try { return localStorage.getItem(ANNOUNCED_KEY) || ''; } catch { return ''; }
}

export function startUpdateNotifier(): () => void {
  let live = true, timer = 0, busy = false;
  const look = async () => {
    if (!live || busy) return;
    busy = true;
    try {
      const config = await rpc.settings();
      if (config.plugin_update_auto_check === false) return;
      let status = await rpc.updateStatus();
      if (updateDue(status.checked_at || 0, Date.now())) status = await rpc.updateCheck();
      // During a game the news waits for the next look; it is not marked as told.
      // Design review: never an offer for a version that is not strictly newer than the installed one.
      if (!status.update_available || !status.latest || !isNewerVersion(status.latest, status.current)) return;
      if (gameRunning() || announced() === status.latest) return;
      // Design review: the place as the title, no product name; key and source (notify.ts) stay technical.
      notify({ level: 'info', ...updateNote(status.latest, t),
        onClick: () => { try { Navigation.Navigate('/romdeck'); } catch {} }, duration: 8000 });
      try { localStorage.setItem(ANNOUNCED_KEY, status.latest); } catch {}
    } catch {
      // Offline or the repository unreachable: the next look tries again.
    } finally {
      busy = false;
      if (live) timer = window.setTimeout(look, LOOK_MS);
    }
  };
  timer = window.setTimeout(look, FIRST_LOOK_MS);
  return () => { live = false; window.clearTimeout(timer); };
}
