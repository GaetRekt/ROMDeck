import { realGamepads } from './pageParts';
import { addEventListener, removeEventListener } from '@decky/api';
import { rpc } from './rpc';
import { checkPendingRequests } from './pendingRequests';
import { steamClient } from './steamInternals';

// Audit E-01 (18/11/2026), contract in DeckLink's audit of 17/11: ROMDeck tells DeckLink when
// its state changes, by a DOM event on window, so that DeckLink stops polling ROMDeck during
// a game. Emitted at load, in answer to `deck-presence:request`, when Steam starts or stops a
// ROMDeck shortcut, and when the backend reports a change (end of a prerequisite job).
// Never on a timer.
export const PRESENCE_UPDATE = 'deck-presence:update';
export const PRESENCE_REQUEST = 'deck-presence:request';
const MAX_DETAIL_BYTES = 16 * 1024;

export type PresenceDetail = {
  contract: number; provider: 'romdeck'; providerVersion: string; at: number; nonce: string;
  appid: number; state: 'running' | 'stopped' | 'idle'; activity?: Record<string, unknown>;
};

function nonce(): string {
  try { const bytes = new Uint8Array(8); crypto.getRandomValues(bytes); return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join(''); }
  catch { return Math.random().toString(16).slice(2, 18).padEnd(16, '0'); }
}

export function stoppedDetail(last: PresenceDetail): PresenceDetail {
  return { ...last, state: 'stopped', at: Math.max(Date.now(), last.at + 1), nonce: nonce() };
}

function padCount(): number {
  return realGamepads().length;
}

let refreshPresence: () => void = () => {};
/** Ask ROMDeck's backend for the current state and announce it (safety net behind its event). */
export function presenceRefresh(): void { refreshPresence(); }

/** Started once by definePlugin; returns the stop function for onDismount. */
export function startPresence(): () => void {
  let last: PresenceDetail | null = null;
  let live = true;
  const dispatch = (detail: PresenceDetail | null | undefined) => {
    if (!live || !detail || detail.provider !== 'romdeck') return;
    if (last && detail.at < last.at) return;  // DeckLink ignores older ones too
    try { if (JSON.stringify(detail).length > MAX_DETAIL_BYTES) delete detail.activity; } catch { return; }
    last = detail;
    window.dispatchEvent(new CustomEvent(PRESENCE_UPDATE, { detail }));
  };
  const refresh = async (appid = 0, steamRunning = false, quietIfForeign = false) => {
    try {
      const detail = await rpc.presence(appid, padCount(), steamRunning);
      // Audit v3 B-02: another application starting during a ROMDeck game is not ROMDeck's;
      // announcing « idle » for it made DeckLink forget the game still running.
      if (quietIfForeign && detail?.state === 'idle') return;
      dispatch(detail);
    } catch { /* backend reloading */ }
  };
  // Audit v3 B-01: another plugin can empty this plugin's Decky listeners (GD-DL-020); the
  // job notifier then asks again when a prerequisite job ends during a game.
  refreshPresence = () => { void refresh(last?.state === 'running' ? last.appid : 0, last?.state === 'running'); };
  const onRequest = () => { void refresh(last?.state === 'running' ? last.appid : 0, last?.state === 'running'); };
  const onBackend = (detail: PresenceDetail) => dispatch(detail);
  window.addEventListener(PRESENCE_REQUEST, onRequest);
  addEventListener<[PresenceDetail]>('presence', onBackend);
  let lifetime: { unregister?: () => void } | null = null;
  try {
    lifetime = steamClient()?.GameSessions?.RegisterForAppLifetimeNotifications?.((note: any) => {
      // Audit: an app that starts or stops is also when a lost « Rejoindre » request is looked for.
      checkPendingRequests();
      const appid = Number(note?.unAppID) >>> 0;
      if (!appid) return;
      if (note?.bRunning) void refresh(appid, true, true);
      else if (last?.state === 'running' && last.appid === appid) dispatch(stoppedDetail(last));
    }) || null;
  } catch { lifetime = null; }
  void refresh();
  return () => {
    live = false;
    refreshPresence = () => {};
    window.removeEventListener(PRESENCE_REQUEST, onRequest);
    removeEventListener('presence', onBackend);
    try { lifetime?.unregister?.(); } catch {}
  };
}
