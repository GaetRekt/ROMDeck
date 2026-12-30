import type { PendingRequests } from './rpc';

// Audit (07/12/2026): « Rejoindre » from DeckLink reached this page only by Decky's `netplay-launch` and
// `shortcut-request` events. GameDeck measured on the test console (Decky Loader v3.3.1, 18/11/2026) that another plugin's
// reconnection can replace the listener table and silently drop a plugin's events: the join then did nothing. The
// backend keeps each request with a nonce (Service.pending_requests); this follower reads them every 3 s, but only
// while one waits, and once when asked (plugin start, Steam app start/stop, the job notifier's tick). The event and
// the poll can both bring the same request: a nonce is acted on once.
export const PENDING_POLL_MS = 3000;
const SEEN_LIMIT = 32;

type LaunchDetail = { appId?: unknown; romId?: unknown; mode?: unknown; nonce?: unknown };
type ShortcutDetail = { romId?: unknown; nonce?: unknown; reason?: unknown };
export type RequestFollowerDeps = {
  read: () => Promise<PendingRequests | null | undefined>;
  launch: (detail: LaunchDetail) => void;
  shortcut: (detail: ShortcutDetail) => void;
  schedule?: (run: () => void, ms: number) => unknown;
  cancel?: (handle: unknown) => void;
};
export type RequestFollower = {
  onLaunch: (detail: LaunchDetail) => void;
  onShortcut: (detail: ShortcutDetail) => void;
  check: () => void;
  stop: () => void;
};

export function createRequestFollower(deps: RequestFollowerDeps): RequestFollower {
  const schedule = deps.schedule || ((run: () => void, ms: number) => setTimeout(run, ms));
  const cancel = deps.cancel || ((handle: unknown) => clearTimeout(handle as ReturnType<typeof setTimeout>));
  const seen: string[] = [];
  let live = true, busy = false, timer: unknown = null;
  /** True the first time a nonce is met (a request without one is always passed on: older backend). */
  const fresh = (nonce: unknown): boolean => {
    const key = typeof nonce === 'string' ? nonce.slice(0, 64) : '';
    if (!key) return true;
    if (seen.includes(key)) return false;
    seen.push(key);
    if (seen.length > SEEN_LIMIT) seen.shift();
    return true;
  };
  const onLaunch = (detail: LaunchDetail) => { if (live && fresh(detail?.nonce)) deps.launch(detail); };
  const onShortcut = (detail: ShortcutDetail) => { if (live && fresh(detail?.nonce)) deps.shortcut(detail); };
  const run = async () => {
    busy = true;
    let pending = false;
    try {
      const value = await deps.read();
      if (!live) return;
      if (value?.launch) { pending = true; onLaunch(value.launch); }
      if (value?.shortcut) { pending = true; onShortcut(value.shortcut); }
    } catch { /* backend reloading or busy: the next trigger asks again */ }
    finally {
      busy = false;
      if (live && pending) timer = schedule(() => { timer = null; void run(); }, PENDING_POLL_MS);
    }
  };
  return {
    onLaunch, onShortcut,
    check: () => { if (live && !busy && timer === null) void run(); },
    stop: () => { live = false; if (timer !== null) cancel(timer); timer = null; },
  };
}

let current: RequestFollower | null = null;
/** Set by startNetplayLaunch while it runs. */
export function setRequestFollower(follower: RequestFollower | null) { current = follower; }
/** Ask the backend once whether a launch or a shortcut request waits (no-op when one check is already planned). */
export function checkPendingRequests() { current?.check(); }
