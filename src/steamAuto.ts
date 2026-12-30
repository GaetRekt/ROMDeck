import { rpc } from './rpc';
import { createOrRepairSteamShortcut } from './steamBridge';
import { shortcutsInFlight as inFlight } from './joinShortcut';
import { isTrialRom, rememberTrialRom, trialActive } from './trialMark';

// One way to make a game's Steam shortcut without a gesture (after an acquisition, a DeckLink join, or the sweep at
// start-up), one game at a time: the backend's request and the page's own look at the tasks may come together, and two
// AddShortcut calls would make two shortcuts. Never touches an existing shortcut (preview.mapping). The set of games
// under way is shared with a DeckLink join's shortcut (joinShortcut.ts).

export async function createShortcutFor(romId: string, scope: any = globalThis): Promise<boolean> {
  if (!/^[a-f0-9]{8,64}$/.test(romId) || inFlight.has(romId)) return false;
  // Trial mark (trialMark.ts): no shortcut for the trial's ROM, now nor at the next start-up sweep.
  if (trialActive(scope)) { rememberTrialRom(romId); return false; }
  if (isTrialRom(romId)) return false;
  inFlight.add(romId);
  try {
    const config = await rpc.settings();
    if (config.steam_shortcut_after_acquisition === false) return false;
    const preview = await rpc.steamPreview(romId);
    if (!preview?.ok || !preview.allowed || preview.mapping) return false;
    const result = await createOrRepairSteamShortcut(preview, { besideEmulatorHomonym: true });
    return !!result?.ok;
  } catch { return false; }
  finally { inFlight.delete(romId); }
}

/** 23/11/2026: games acquired while ROMDeck's page did not watch (plugin reload, update) got no shortcut. */
export async function createMissingShortcuts(): Promise<number> {
  let made = 0;
  try {
    for (const romId of await rpc.shortcutsToCreate()) if (await createShortcutFor(String(romId))) made += 1;
  } catch { /* the backend may be reloading */ }
  return made;
}
