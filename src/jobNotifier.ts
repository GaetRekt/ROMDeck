import { presenceRefresh } from './presence';
import { notify } from './notify';
import { rpc, Job } from './rpc';
import { readJobs } from './jobsStore';
import { jobKindLabel } from './jobLabels';
import { createMissingShortcuts, createShortcutFor } from './steamAuto';
import { t, tx } from './i18n';
import { checkPendingRequests } from './pendingRequests';
import { emulatorEventLine } from './emulatorUpdater';
import { mainRunningAppId } from './steamInternals';
import { storeAcquisitions, storeChanged } from './storeLink';
import { trialMode } from './trialMark';

// Audit R-09 / F-03 (18/11/2026): a player who starts an installation and leaves ROMDeck
// learns when it is ready or has failed. Rare and useful only: installations, imports,
// emulators, BIOS and verifications; never the scan nor catalogue refreshes; never while a
// game runs (the message waits for the return to Steam).
const NOTIFIED_KINDS = new Set(['download-install', 'store-download-install', 'store-update-install',
  'store-acquisition-import', 'install', 'emulator-install', 'emulator-update', 'system-asset-install',
  'system-asset-import', 'libretro-core-install', 'game-verify', 'library-verify', 'xbox-disc-convert', 'game-move',
  'game-supplement-install', 'game-supplement-remove', 'emulators-update', 'emulator-rollback', 'romm-install', 'autopilot',
  'vita3k-firmware-install', 'rpcs3-firmware-install']);
const ACTIVE_STATES = new Set(['queued', 'running']);
const POLL_MS = 20000;
// While a game is being acquired, its end is looked for every 3 s: the Steam shortcut is made right after « Import vérifié »
// (test console, 23/11/2026: « Rejoindre » from DeckLink nine seconds after the import found no shortcut yet).
const ACQUISITION_POLL_MS = 3000;
// 27/11/2026 (« le moins d'impacts sur les performances pendant les jeux »): during a game the notices wait for
// its end anyway; with no task running, the jobs and the launch notice are read once a minute instead of every 20 s.
export const IN_GAME_POLL_MS = 60000;
export function nextPollMs(acquiring: boolean, runningJobs: number, inGame: boolean): number {
  return acquiring ? ACQUISITION_POLL_MS : inGame && runningJobs === 0 ? IN_GAME_POLL_MS : POLL_MS;
}

function gameRunning(): boolean {
  return mainRunningAppId() !== 0;
}

type EmulatorJobResult = { updated?: { label?: string; adapter?: string; previous?: string; version?: string }[];
  failed?: { adapter?: string }[]; label?: string; from?: string; to?: string };

/** Audit: « Dolphin 2509 → 2512 » for the emulators updated, « Dolphin : retour de 2512 à 2509 » for a
 *  rollback, in Steam's language. An automatic look that updated nothing says nothing. */
export function emulatorJobNotification(job: Job): { title: string; body: string } | null {
  const result = (job.result || {}) as EmulatorJobResult;
  if (job.kind === 'emulator-rollback')
    return { title: t('Version précédente rétablie'), body: emulatorEventLine({ kind: 'rollback', label: result.label || '', from: result.from || '', to: result.to || '' }) };
  const updated = result.updated || [], failed = result.failed || [];
  if (!updated.length && !failed.length) return null;
  const lines = updated.map(row => emulatorEventLine({ kind: 'update', label: row.label || row.adapter || '', from: row.previous || '', to: row.version || '' }));
  if (failed.length) lines.push(t('échec : {list}', { list: failed.map(row => row.adapter || '').join(', ') }));
  return { title: t('Émulateurs mis à jour'), body: lines.join(' · ') };
}

export function jobNotification(job: Job): { title: string; body: string } | null {
  if (!NOTIFIED_KINDS.has(job.kind)) return null;
  if (job.state === 'complete' && (job.kind === 'emulators-update' || job.kind === 'emulator-rollback')) return emulatorJobNotification(job);
  const name = job.result?.title || '';
  if (job.state === 'complete') {
    const ready = ['download-install', 'store-download-install', 'store-update-install', 'store-acquisition-import', 'install', 'romm-install'].includes(job.kind);
    return { title: ready && name ? t('Prêt à jouer : {name}', { name }) : t('Terminé : {kind}', { kind: jobKindLabel(job.kind) }),
      body: job.kind === 'library-verify' ? tx(job.detail || '') : name && !ready ? name : t('ROMDeck · Téléchargements') };
  }
  if (job.state === 'failed') {
    return { title: t('Échec : {kind}', { kind: jobKindLabel(job.kind) }),
      body: (name ? name + ' · ' : '') + tx(String(job.error || '').slice(0, 160)) };
  }
  return null;
}

/** Console charter levels: a failure or a stopped launch is an `error` (short sound), a game ready to play an `action`,
 *  the rest (tasks finished, emulators updated) an `info` without sound. */
export function jobNoteLevel(note: { title: string }): 'info' | 'action' | 'error' {
  const head = (text: string) => text.split('(')[0].trimEnd();
  const starts = (prefixes: string[]) => prefixes.some(prefix => prefix && note.title.startsWith(prefix));
  if (starts([t('Échec : {kind}', { kind: '' }), head(t('Échecs ({n})', { n: '' })), t('Lancement arrêté')])) return 'error';
  if (starts([t('Prêt à jouer : {name}', { name: '' }), head(t('Prêts à jouer ({n})', { n: '' }))])) return 'action';
  return 'info';
}

/** What waited during a game, shown on the return to Steam (24/11/2026: two toasts at the same second,
 *  and a fourth message silently dropped — the Master System's « Prêt à jouer »). Three or fewer stay as they are; more become
 *  one line per kind: the games ready to play, the other finished tasks, the failures. Nothing is lost. */
export function mergeNotifications(notes: { title: string; body: string }[]): { title: string; body: string }[] {
  if (notes.length <= 3) return notes;
  const ready = notes.filter(note => note.title.startsWith(t('Prêt à jouer : {name}', { name: '' }))), failed = notes.filter(note => note.title.startsWith(t('Échec : {kind}', { kind: '' })));
  const other = notes.filter(note => !ready.includes(note) && !failed.includes(note));
  const out: { title: string; body: string }[] = [];
  if (ready.length) out.push({ title: t('Prêts à jouer ({n})', { n: ready.length }),
    body: ready.map(note => note.title.slice(t('Prêt à jouer : {name}', { name: '' }).length)).join(' · ') });
  if (other.length) out.push({ title: t('Terminés ({n})', { n: other.length }),
    body: other.map(note => note.body && note.body !== t('ROMDeck · Téléchargements') ? note.body : note.title).join(' · ') });
  if (failed.length) out.push({ title: t('Échecs ({n})', { n: failed.length }), body: failed.map(note => note.title).join(' · ') });
  return out;
}

/** Started once by definePlugin; returns the stop function for onDismount. */
// Same kinds as Service.PRESENCE_JOB_KINDS: their end can change a running game's readiness.
const PRESENCE_JOB_KINDS = new Set(['vita3k-firmware-install', 'rpcs3-firmware-install', 'system-asset-install', 'system-asset-import', 'emulator-install', 'emulator-update', 'libretro-core-install']);

// 21/11/2026 (test console pass): an acquired game had no Steam shortcut until « Steam et DeckLink › Ajouter à Steam ».
// The consent button says « + ajouter à Steam » (setting on by default); the shortcut is made when the import is done.
const SHORTCUT_JOB_KINDS = new Set(['store-acquisition-import', 'store-download-install']);
const STORE_CHANGE_JOB_KINDS = new Set(['store-acquisition-import', 'store-download-install', 'store-update-install', 'download-install', 'install', 'romm-install']);

export async function addShortcutAfterAcquisition(job: Job): Promise<boolean> {
  const result0 = job.result as (Job['result'] & { install?: { rom_id?: string } }) | undefined;
  const romId = String(result0?.install?.rom_id || result0?.rom_id || '');
  return romId ? createShortcutFor(romId) : false;
}

export function startJobNotifier(): () => void {
  let live = true, timer = 0, busy = false;
  // Tasks seen running, and every task already listed at the first look: a task that
  // finished before ROMDeck loaded is never announced, one that starts and ends between
  // two looks (a BIOS in a second) still is.
  const running = new Set<string>();
  const known = new Set<string>();
  let first = true;
  const waiting: { title: string; body: string }[] = [];
  // Trial mark (trialMark.ts): a note of the trial is never held for later (it would come out once the mark is gone).
  // 'wake' hands it to the console's queue at once (no Steam toast); any other mark drops it.
  const take = (note: { title: string; body: string }) => {
    const trial = trialMode();
    if (trial === 'off') waiting.push(note);
    else if (trial === 'wake') notify({ title: note.title, body: note.body, level: jobNoteLevel(note) });
  };
  // A launch stopped by ROMDeck (BIOS missing, profile changed…) is announced once, back in Steam.
  let noticeAt = -1;
  let presenceAfterJob = false;
  let acquiring = false;
  const tick = async () => {
    if (!live || busy) return; busy = true;
    acquiring = false;
    try {
      const jobs = await readJobs();
      // code review, 25/11/2026: a read started before the notifier stopped (plugin reload) still created the
      // shortcut afterwards; the new notifier takes over instead.
      if (!live) return;
      for (const job of jobs) {
        const fresh = !first && !known.has(job.id);
        known.add(job.id);
        if (ACTIVE_STATES.has(job.state)) { running.add(job.id); if (SHORTCUT_JOB_KINDS.has(String(job.kind))) acquiring = true; continue; }
        if (!running.delete(job.id) && !fresh) continue;
        if (job.state === 'complete' && PRESENCE_JOB_KINDS.has(String(job.kind)) && gameRunning()) presenceAfterJob = true;
        const note = jobNotification(job);
        if (note) take(note);
        if (job.state === 'complete' && SHORTCUT_JOB_KINDS.has(String(job.kind)) && live) await addShortcutAfterAcquisition(job);
        // A game installed or removed changes what ROMDeck offers in the merged store (T-STORE, 20/12/2026).
        if (job.state === 'complete' && STORE_CHANGE_JOB_KINDS.has(String(job.kind))) storeChanged();
      }
      first = false;
      // nova.stores revision 4 (23/12/2026): the games being acquired and their share done, for the merged store.
      storeAcquisitions(jobs.filter((job) => ACTIVE_STATES.has(job.state) && STORE_CHANGE_JOB_KINDS.has(String(job.kind))));
      if (presenceAfterJob) { presenceAfterJob = false; presenceRefresh(); }
      if (known.size > 500) { known.clear(); jobs.forEach(job => known.add(job.id)); }
      // Audit: each tick also looks for a « Rejoindre » or shortcut request whose Decky event was lost.
      checkPendingRequests();
      const notice = await rpc.launchNotice().catch(() => null);
      const at = Number(notice?.active ? notice.at || 0 : 0);
      if (noticeAt >= 0 && at > noticeAt)
        take({ title: notice!.title ? t('Lancement arrêté : {title}', { title: notice!.title }) : t('Lancement arrêté'),
          body: notice!.openEmulator ? t('L’émulateur est déjà ouvert : le menu rapide de ROMDeck propose de le fermer et de lancer le jeu.')
            : tx(String(notice!.message || '').slice(0, 160)) });
      if (noticeAt < 0 || at > noticeAt) noticeAt = at;
      if (waiting.length && !gameRunning()) for (const note of mergeNotifications(waiting.splice(0))) notify({ title: note.title, body: note.body, level: jobNoteLevel(note) });
    } catch { /* the backend may be reloading: try again at the next tick */ }
    finally { busy = false; if (live) timer = window.setTimeout(tick, nextPollMs(acquiring, running.size, gameRunning())); }
  };
  timer = window.setTimeout(tick, 2000);
  // Games acquired while the page was not watching (reload, update): their shortcut now, once.
  window.setTimeout(() => { if (live) void createMissingShortcuts(); }, 6000);
  return () => { live = false; window.clearTimeout(timer); };
}
