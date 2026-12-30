import { toaster } from '@decky/api';
import { uiAudio } from './steamInternals';
import { trialActive, trialMode, trialSilent } from './trialMark';

/** test console-NOTIF-03 (11/12/2026) and test console-VIS-ROMDECK-12 (12/12/2026): the console has one queue of notifications. When
 *  ConsoleDeck runs, it puts a host on `globalThis` under Symbol.for('nova.notify') (every Decky plugin shares that window):
 *  it draws one notification at a time, in the place and style chosen in its settings, holds the ordinary ones during a
 *  game and keeps a history. ROMDeck hands its notifications to it; without a host (ConsoleDeck absent, off or not started
 *  yet) or when the host refuses, ROMDeck shows Steam's toast as before. Contract `nova.notify` version 1: `send(note)`
 *  returns true when the host took the note. Nothing here runs by itself: no timer, no listener. */
export const NOVA_NOTIFY = Symbol.for('nova.notify');
export const NOTE_SOURCE = 'ROMDeck';
const LIMITS = { title: 120, body: 240, key: 160 } as const;

/** Console charter § 6 and § 13 (13/12/2026): the host decides the sound from the level. `info`: no sound;
 *  `action` and `error`: one short sound; `call`: the ring. Never `playSound: true` sent to the host. */
export type NoteLevel = 'info' | 'action' | 'error' | 'call';
export const NOTE_LEVELS: readonly NoteLevel[] = ['info', 'action', 'error', 'call'];
/** Steam's own sounds for the fallback toast. Not ToastMiscShort (7): Steam plays nothing for it in console mode. */
export const STEAM_SOUND_SHORT = 6; // ToastMisc
export const STEAM_SOUND_CALL = 4; // ToastMessage
/** Console charter, review of 19/12/2026: without ConsoleDeck an error must not sound like an action. Steam's UI serves
 *  its sound files; this one is played by Steam's own audio manager and the toast stays silent. False when Steam has no
 *  such manager or refuses: the toast then keeps ToastMisc. Never throws. */
export const ERROR_SOUND_URL = '/sounds/deck_ui_misc_08.wav';

/** ConsoleDeck 0.34.0 (24/12/2026): `globalThis[Symbol.for('consoledeck.quietNow')]()` returns a non-empty string (the
 *  reason) while the console wants no sound; ROMDeck then plays none of its own. False without ConsoleDeck. Never throws. */
export const CONSOLE_QUIET_NOW = Symbol.for('consoledeck.quietNow');
export function consoleQuiet(scope: any = globalThis): boolean {
  try {
    const quietNow = scope?.[CONSOLE_QUIET_NOW];
    if (typeof quietNow !== 'function') return false;
    const reason = quietNow();
    return typeof reason === 'string' && reason.length > 0;
  } catch { return false; }
}

export function playErrorSound(scope: any = globalThis): boolean {
  if (trialActive(scope) || consoleQuiet(scope)) return false;
  try {
    const manager = uiAudio({ win: scope })?.m_AudioPlaybackManager;
    if (!manager || typeof manager.PlayAudioURL !== 'function') return false;
    manager.PlayAudioURL(ERROR_SOUND_URL);
    return true;
  } catch { return false; }
}

export type RomdeckNote = {
  title: string;
  body?: string;
  /** Default `info`; an urgent note without a level is an `error`. */
  level?: NoteLevel;
  /** Shown over a game even when the console holds notifications during one: a failure the player must see now. */
  urgent?: boolean;
  /** The same key again while the first one waits: the console keeps only the newest. */
  key?: string;
  onClick?: () => void;
  /** Steam's toast only. */
  duration?: number;
};

export function noteLevel(note: Pick<RomdeckNote, 'level' | 'urgent'>): NoteLevel {
  return NOTE_LEVELS.includes(note.level as NoteLevel) ? note.level as NoteLevel : note.urgent === true ? 'error' : 'info';
}

const text = (value: unknown, max: number) => String(value ?? '').replace(/[\u0000-\u001f\u007f]+/g, ' ').trim().slice(0, max);

export function consoleHost(scope: any = globalThis): { send: (note: unknown) => unknown } | null {
  try {
    const host = scope?.[NOVA_NOTIFY];
    return host && typeof host === 'object' && typeof host.send === 'function' && Number(host.version) >= 1 ? host : null;
  } catch { return null; }
}

/** True when the console's queue took the note. */
export function sendToConsole(note: RomdeckNote, scope: any = globalThis): boolean {
  // Trial mark 'wake' (ConsoleDeck 0.34.0): the note still goes to the console, which shows it and wakes the screen.
  if (trialSilent(scope)) return false;
  const host = consoleHost(scope), title = text(note.title, LIMITS.title);
  if (!host || !title) return false;
  const out: Record<string, unknown> = { source: NOTE_SOURCE, title, body: text(note.body, LIMITS.body), level: noteLevel(note) };
  if (note.urgent === true) out.urgent = true;
  const key = text(note.key, LIMITS.key);
  if (key) out.key = key;
  if (typeof note.onClick === 'function') out.onClick = note.onClick;
  try { return host.send(out) === true; } catch { return false; }
}

/** Through the console's queue when there is one, else Steam's toast. Says which one took it; `trial` when the trial mark
 *  is set (trialMark.ts) and nothing was shown: the mark 'wake' still hands the note to the console (`console` when it
 *  took it) but never falls back on Steam's toast; any other mark sends, shows and plays nothing. */
export function notify(note: RomdeckNote, deps: { scope?: any; toast?: (args: Record<string, unknown>) => void } = {}): 'console' | 'steam' | 'trial' {
  const scope = deps.scope ?? globalThis, trial = trialMode(scope);
  if (trial === 'silent') return 'trial';
  if (sendToConsole(note, scope)) return 'console';
  if (trial === 'wake') return 'trial';
  const args: Record<string, unknown> = { title: note.title, body: note.body ?? '' }, level = noteLevel(note);
  // Same rule as the host: silent information, a short sound for an action or an error, the ring for a call. None
  // while the console asks for quiet (ConsoleDeck 0.34.0).
  if (level === 'info' || consoleQuiet(scope)) args.playSound = false;
  else if (level === 'error' && playErrorSound(scope)) args.playSound = false;
  else { args.playSound = true; args.sound = level === 'call' ? STEAM_SOUND_CALL : STEAM_SOUND_SHORT; }
  if (note.onClick) args.onClick = note.onClick;
  if (note.duration) args.duration = note.duration;
  try { (deps.toast ?? ((value: Record<string, unknown>) => toaster.toast(value as any)))(args); } catch {}
  return 'steam';
}

/** test console-NOTIF-03: the end of a network game (host left, RetroArch closed at once) stays readable on that game's page,
 *  whatever became of the notification. One note per game, the last 20 games, forgotten after 24 hours. */
const GAME_NOTES_KEY = 'romdeck.gameNotes';
export const GAME_NOTE_TTL_MS = 24 * 3600_000;
type GameNote = { title: string; body: string; at: number };

function readNotes(storage: Storage | undefined): Record<string, GameNote> {
  try { const value = JSON.parse(storage?.getItem(GAME_NOTES_KEY) || '{}'); return value && typeof value === 'object' && !Array.isArray(value) ? value : {}; } catch { return {}; }
}

export function rememberGameNote(romId: string, note: { title: string; body?: string }, now = Date.now(), storage: Storage | undefined = globalThis.localStorage, scope: any = globalThis): void {
  // Trial mark (either meaning): nothing kept on the game's page.
  if (!/^[a-f0-9]{8,64}$/.test(romId) || trialActive(scope)) return;
  const notes = readNotes(storage);
  notes[romId] = { title: text(note.title, LIMITS.title), body: text(note.body, LIMITS.body), at: now };
  const kept = Object.entries(notes).filter(([, value]) => now - Number(value?.at || 0) < GAME_NOTE_TTL_MS)
    .sort((a, b) => b[1].at - a[1].at).slice(0, 20);
  try { storage?.setItem(GAME_NOTES_KEY, JSON.stringify(Object.fromEntries(kept))); } catch {}
}

export function gameNote(romId: string, now = Date.now(), storage: Storage | undefined = globalThis.localStorage): GameNote | null {
  const note = readNotes(storage)[romId];
  return note && typeof note.title === 'string' && now - Number(note.at || 0) < GAME_NOTE_TTL_MS ? note : null;
}
