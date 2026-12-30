import { addEventListener, removeEventListener } from '@decky/api';
import { notify, rememberGameNote } from './notify';
import { t } from './i18n';
import { runSteamShortcut } from './steamBridge';
import { createShortcutFor } from './steamAuto';
import { createOrRepairSteamShortcut } from './steamBridge';
import { createJoinShortcutHandler } from './joinShortcut';
import { rpc } from './rpc';
import { createRequestFollower, setRequestFollower } from './pendingRequests';
import { runningApps } from './steamInternals';

// Netplay (20/11/2026): when DeckLink asks ROMDeck to join a friend's room, the backend writes
// the one-shot request and emits `netplay-launch`; Steam then starts the game's shortcut and
// the launcher adds --connect. Only a non-Steam shortcut AppID is accepted.
/** test console, 25/11/2026 (C6): after the host left, the guest's RetroArch closed and another one started by itself, out of
 *  netplay, 9 s later. A second start of a shortcut that already runs is kept by Steam and played once the first game
 *  ends; the one-shot netplay request is gone by then, so it runs alone. One start per shortcut, never over a running one. */
export const LAUNCH_REPEAT_MS = 20000;
export function shouldStartShortcut(appId: number, now: number, last: Map<number, number>, running: (id: number) => boolean): boolean {
  if (running(appId)) return false;
  const before = last.get(appId);
  if (before !== undefined && now - before < LAUNCH_REPEAT_MS) return false;
  last.set(appId, now);
  return true;
}
function shortcutRunning(appId: number): boolean {
  try {
    const apps = runningApps();
    return Array.isArray(apps) && apps.some((app: any) => (Number(app?.appid || 0) >>> 0) === (appId >>> 0));
  } catch { return false; }
}

export function startNetplayLaunch(): () => void {
  const started = new Map<number, number>();
  const onLaunch = (detail: { appId?: unknown; mode?: unknown }) => {
    const appId = Number(detail?.appId);
    if (!Number.isSafeInteger(appId) || appId < 0x80000000 || appId > 0xffffffff) return;
    if (!shouldStartShortcut(appId, Date.now(), started, shortcutRunning)) return;
    void runSteamShortcut(appId).catch(() => {});
  };
  // test console, 23/11/2026, then 08/12/2026: DeckLink's « Rejoindre » for a game without its Steam shortcut. The backend
  // asks with `reason: 'join'`; the shortcut is made as by « Ajouter à Steam » (never over an existing one, whatever the
  // after-acquisition setting) and a failure is told back; the backend then goes on with the join and the launch.
  const joinShortcut = createJoinShortcutHandler({
    preview: (romId) => rpc.steamPreview(romId),
    create: (preview) => createOrRepairSteamShortcut(preview, { besideEmulatorHomonym: true }),
    report: (romId, nonce, error) => rpc.reportShortcutRequest(romId, nonce, error),
  });
  const onShortcut = (detail: { romId?: unknown; nonce?: unknown; reason?: unknown }) => {
    const romId = String(detail?.romId || '');
    if (!/^[a-f0-9]{8,64}$/.test(romId)) return;
    if (detail?.reason === 'join') { void joinShortcut(detail).catch(() => {}); return; }
    void createShortcutFor(romId);
  };
  // Ergonomics C6 (24/11/2026): the host closed the game; the backend closed this console's RetroArch.
  // test console-NOTIF-03 (11/12/2026): through the console's queue when ConsoleDeck runs, as an urgent note (the game is over and
  // the player must know why), and kept on the game's page.
  const onEnded = (detail: { romId?: unknown; title?: unknown; reason?: unknown }) => {
    const title = String(detail?.title || '').slice(0, 120), romId = String(detail?.romId || '');
    const tell = (note: { title: string; body: string }) => { rememberGameNote(romId, note); notify({ ...note, urgent: true, level: 'error' }); };
    // two test consoles, 08/12/2026: the guest's RetroArch closed one second after « Rejoindre », silently. Its own log of
    // that join (--verbose) is on the game's page (launchOutput.tsx).
    if (detail?.reason === 'closed-early' && (detail as { display?: unknown }).display === true) {
      tell({ title: t('RetroArch n’a pas trouvé d’affichage'), body: title ? t('{title} : la partie en réseau s’est arrêtée avant la première image. Relancer « Rejoindre » ; si cela recommence, le détail est sur la fiche du jeu.', { title }) : t('La partie en réseau s’est arrêtée avant la première image. Relancer « Rejoindre » ; si cela recommence, le détail est sur la fiche du jeu.') });
      return;
    }
    if (detail?.reason === 'closed-early') {
      tell({ title: t('RetroArch s’est fermé aussitôt'), body: title ? t('{title} : la partie en réseau n’a pas commencé. Détail sur la fiche du jeu, « Voir ce qu’a écrit l’émulateur au dernier lancement »', { title }) : t('La partie en réseau n’a pas commencé. Détail sur la fiche du jeu, « Voir ce qu’a écrit l’émulateur au dernier lancement »') });
      return;
    }
    tell({ title: t('L’hôte a fermé la partie'), body: title ? t('{title} : RetroArch est refermé ici aussi', { title }) : t('RetroArch est refermé ici aussi') });
  };
  // Audit: the event and the 3 s fallback poll go through one follower that acts once per request nonce.
  const follower = createRequestFollower({ read: () => rpc.pendingRequests(), launch: onLaunch, shortcut: onShortcut });
  setRequestFollower(follower);
  addEventListener<[{ appId?: unknown; mode?: unknown }]>('netplay-launch', follower.onLaunch);
  addEventListener<[{ romId?: unknown }]>('shortcut-request', follower.onShortcut);
  addEventListener<[{ romId?: unknown; title?: unknown; reason?: unknown }]>('netplay-ended', onEnded);
  // Review (24/11/2026): the host is told when a friend arrives, as the guest is told the host left.
  const onJoined = (detail: { title?: unknown; players?: unknown }) => {
    const title = String(detail?.title || '').slice(0, 120); const players = Math.max(2, Math.min(16, Number(detail?.players) || 2));
    // Can wait for the end of the game when the console holds notifications during one; a newer arrival replaces it.
    notify({ level: 'action', title: t('Un joueur a rejoint votre partie'), body: title ? t('{title} : {n} joueurs', { title, n: players }) : t('{n} joueurs', { n: players }), key: 'romdeck-netplay-joined' });
  };
  addEventListener<[{ title?: unknown; players?: unknown }]>('netplay-joined', onJoined);
  // A join asked while the plugin reloaded is found at once.
  follower.check();
  return () => {
    follower.stop(); setRequestFollower(null);
    removeEventListener('netplay-launch', follower.onLaunch); removeEventListener('shortcut-request', follower.onShortcut);
    removeEventListener('netplay-ended', onEnded); removeEventListener('netplay-joined', onJoined);
  };
}
