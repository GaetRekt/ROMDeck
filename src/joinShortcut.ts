import type { SteamPreview } from './rpc';

// test console, 08/12/2026 (Mega Drive « tourmaline »): the guest had the game, same file, but no Steam shortcut, and DeckLink's
// « Rejoindre » answered « Créer d’abord le raccourci Steam de ce jeu dans ROMDeck ». The backend now asks this page for
// the shortcut with `reason: 'join'` and waits; the page makes it by the same flow as « Ajouter à Steam » (preview,
// SteamClient, commit), whatever the after-acquisition setting, since « Rejoindre » is the player's own gesture. A
// failure is told back to the backend (report_shortcut_request), which stops waiting and shows the reason.

/** One shortcut at a time per game, shared with steamAuto.ts: two AddShortcut calls would make two shortcuts. */
export const shortcutsInFlight = new Set<string>();

export type JoinShortcutDeps = {
  preview: (romId: string) => Promise<SteamPreview>;
  create: (preview: SteamPreview) => Promise<{ ok: boolean; error?: string } | null | undefined>;
  report: (romId: string, nonce: string, error: string) => Promise<unknown>;
};
/** made: a shortcut was added; ready: one is already there or being made; failed: told to the backend. */
export type JoinShortcutOutcome = { state: 'made' | 'ready' | 'failed' | 'ignored'; error?: string };

const ROM_ID = /^[a-f0-9]{8,64}$/;
const NONCE = /^[a-f0-9]{16}$/;

function message(value: unknown): string {
  return String((value as any)?.message ?? value ?? '').replace(/\s+/g, ' ').trim().slice(0, 160);
}

export function createJoinShortcutHandler(deps: JoinShortcutDeps) {
  return async (detail: { romId?: unknown; nonce?: unknown }): Promise<JoinShortcutOutcome> => {
    const romId = String(detail?.romId || '');
    const nonce = typeof detail?.nonce === 'string' && NONCE.test(detail.nonce) ? detail.nonce : '';
    if (!ROM_ID.test(romId)) return { state: 'ignored' };
    // Pressed twice, or an acquisition's request at the same time: the shortcut under way is the one awaited.
    if (shortcutsInFlight.has(romId)) return { state: 'ready' };
    shortcutsInFlight.add(romId);
    let error = '';
    try {
      const preview = await deps.preview(romId);
      // Already made (by the first press): never a second one; the backend sees it and goes on.
      if (preview?.mapping && Number(preview.mapping.app_id) > 0) return { state: 'ready' };
      if (!preview?.ok || !preview.allowed) error = message(preview?.reason);
      else {
        const result = await deps.create(preview);
        if (result?.ok) return { state: 'made' };
        error = message(result?.error);
      }
    } catch (reason) { error = message(reason); }
    finally { shortcutsInFlight.delete(romId); }
    if (nonce) { try { await deps.report(romId, nonce, error); } catch { /* the backend's wait ends by itself */ } }
    return { state: 'failed', error };
  };
}
