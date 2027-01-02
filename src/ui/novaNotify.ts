/* One queue of notifications for the whole console. The same file in ConsoleDeck, MediaDeck, NovaHome
 * (src/ui/novaNotify.ts) and GameDeck (src/core/novaNotify.ts): a change is made in one and copied to the others. Node
 * runs this file as it is (nothing imported).
 *
 * ConsoleDeck, when it runs, puts a host on `globalThis` under Symbol.for('nova.notify') — every Decky plugin shares that
 * window. The host is the only one that draws: one notification at a time, at the place, for the time and in the style
 * chosen in ConsoleDeck › Apparence, held during a game under its « Ne pas déranger pendant un jeu », written in the
 * history of its panel. The other plugins hand theirs to it (novaSend) and keep what is theirs to decide (what is worth a
 * notification, Steam's « do not disturb » for a chat, nothing over MediaDeck's own player). No host — ConsoleDeck not
 * installed, off, or not started yet — novaSend says false and the plugin draws as before: nothing breaks without it.
 * Nothing runs by itself here: no timer, no listener. */
export const NOVA_NOTIFY = Symbol.for('nova.notify');
export const NOVA_NOTIFY_VERSION = 1;
export const NOVA_LIMITS = { source: 40, title: 120, body: 240, key: 160, image: 2048 } as const;

export type NovaNote = {
  /** The plugin that sends it, by name: the history says where each one came from. */
  source: string;
  title: string;
  body?: string;
  /** For Steam's toaster: a React element (the plugins share Steam's React). */
  logo?: unknown;
  /** A picture for the compact toast: https: or data:image only. */
  image?: string;
  /** Over a game even under « Ne pas déranger pendant un jeu » (a call ringing, a failure the player must see). */
  urgent?: boolean;
  /** How much it matters (the sound follows it, never the place): 'info' silent, 'action' and
   * 'error' a short sound, 'call' the ring. Not given (an older sender): urgent is 'action', the rest 'info'. A host of
   * the first form drops it; nothing breaks. */
  level?: 'info' | 'action' | 'error' | 'call';
  /** What A does on Steam's toast (the compact toast is never pressed: the history keeps it). */
  onClick?: () => void;
  /** The same key again while the first one waits: only the newest is kept. */
  key?: string;
};

export type NovaHost = {
  version: number;
  /** Who draws (« ConsoleDeck »). */
  owner: string;
  /** True: taken — shown now, queued, or held for the end of a game. False: the sender draws it itself. */
  send: (n: NovaNote) => boolean;
  /** The console's « Ne pas déranger pendant un jeu »: a sender may skip its own rounds during a game. */
  quietInGame: () => boolean;
};

const text = (v: unknown, max: number) => String(v ?? '').replace(/[\u0000-\u001f\u007f]+/g, ' ').trim().slice(0, max);
const scopeOf = (scope?: any): any => scope ?? globalThis;

/** A note as the host receives it: its words cut to size, a picture only from https: or data:image. Null without a title. */
export function cleanNote(n: any): NovaNote | null {
  if (!n || typeof n !== 'object') return null;
  const title = text(n.title, NOVA_LIMITS.title);
  if (!title) return null;
  const out: NovaNote = { source: text(n.source, NOVA_LIMITS.source) || '?', title, body: text(n.body, NOVA_LIMITS.body) };
  const image = typeof n.image === 'string' ? n.image.trim() : '';
  if (image && image.length <= NOVA_LIMITS.image && /^(https:\/\/|data:image\/(png|jpe?g|webp|gif);)/i.test(image)) out.image = image;
  if (n.logo !== undefined && n.logo !== null) out.logo = n.logo;
  if (n.urgent === true) out.urgent = true;
  if (n.level === 'info' || n.level === 'action' || n.level === 'error' || n.level === 'call') out.level = n.level;
  if (typeof n.onClick === 'function') out.onClick = n.onClick;
  const key = text(n.key, NOVA_LIMITS.key);
  if (key) out.key = key;
  return out;
}

/** The host now there, or null. */
export function novaHost(scope?: any): NovaHost | null {
  try {
    const h = scopeOf(scope)[NOVA_NOTIFY];
    return h && typeof h === 'object' && typeof h.send === 'function' && Number(h.version) >= 1 ? h : null;
  } catch { return null; }
}

/** Hands one notification to the host. False when there is none, when it refused or threw: then the sender draws it. */
export function novaSend(n: NovaNote, scope?: any): boolean {
  const h = novaHost(scope), note = cleanNote(n);
  if (!h || !note) return false;
  try { return h.send(note) === true; } catch { return false; }
}

/** The console's « Ne pas déranger pendant un jeu » when a host is there, else the plugin's own setting. */
export function novaQuiet(own: boolean, scope?: any): boolean {
  const h = novaHost(scope);
  if (!h) return own;
  try { return h.quietInGame() !== false; } catch { return own; }
}

/** Becomes the host (ConsoleDeck). What it gives back takes it away — only while it is still this one: a plugin reloaded
 * puts its new host before the old one goes, and the old one's stop leaves the new one alone. */
export function novaServe(host: { owner: string; send: NovaHost['send']; quietInGame: NovaHost['quietInGame'] }, scope?: any): () => void {
  const s = scopeOf(scope);
  const mine: NovaHost = { version: NOVA_NOTIFY_VERSION, owner: text(host.owner, NOVA_LIMITS.source),
    send: (n) => { const note = cleanNote(n); return !!note && host.send(note) === true; }, quietInGame: () => host.quietInGame() !== false };
  try { s[NOVA_NOTIFY] = mine; } catch { return () => undefined; }
  return () => { try { if (s[NOVA_NOTIFY] === mine) delete s[NOVA_NOTIFY]; } catch { /* nothing to take away */ } };
}
