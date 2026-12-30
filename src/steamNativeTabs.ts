// ROMDeck in Steam's own tabs of a game page (28/11/2026: activity, own content,
// community and game information must hold ROMDeck's part too). Same recognition as GameDeck's
// steamCatalogContextTabs (by label, French and English). Pure part, tested under Node.

export type NativeTab = 'activity' | 'custom' | 'community' | 'info';
export const NATIVE_TABS: NativeTab[] = ['activity', 'custom', 'community', 'info'];

const TAB_ALIASES: Record<NativeTab, string[]> = {
  activity: ['activite', 'activity'],
  custom: ['contenu perso', 'personal content', 'your stuff'],
  community: ['communaute', 'community'],
  info: ['informations sur le jeu', 'game information', 'game info', 'information'],
};

export function normLabel(value: unknown): string {
  return String(value || '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\s+/g, ' ').trim().toLowerCase();
}

/** The native tab a label names, or null. Our own supplement and GameDeck's are never taken for a tab. */
export function tabOfLabel(label: unknown): NativeTab | null {
  const text = normLabel(label);
  for (const id of NATIVE_TABS) if (TAB_ALIASES[id].some((name) => text === name || text.startsWith(name + ' '))) return id;
  return null;
}

const ACTIVE_TOKEN = /(^|\s)(active|selected)(\s|$)/i;
export function isActiveTabClass(value: unknown): boolean { return ACTIVE_TOKEN.test(String(value || '')); }

/** Mutations worth a new scan: anything but a class change that does not toggle active/selected. */
export function tabMutationsAreRelevant(records: ArrayLike<any>): boolean {
  for (const record of Array.from(records || [])) {
    if (record?.type !== 'attributes' || record?.attributeName !== 'class') return true;
    const now = String(record?.target?.getAttribute?.('class') ?? record?.target?.className ?? '');
    if (isActiveTabClass(now) !== isActiveTabClass(record?.oldValue)) return true;
  }
  return false;
}

export type TabInfo = {
  title: string; platform: string; emulator: string; core: string; version: string; source: string; size: number; present: boolean;
  players: number; network: string; lastPlayed: number; launchCount: number; description: string;
  controllers?: { configurable: boolean; prepared: boolean; players: number; warning: string };
  fileName?: string; sha256?: string; missing?: string[]; saves?: { linked: boolean; snapshots: number; lastSnapshot: number };
  prerequisites?: { label: string; state: 'ready' | 'present' | 'missing' | 'not_required'; detail: string }[];
  /** DeckLink friends playing this game now (DeckLink 0.7.25 and later). */
  friends?: { name: string; joinable: boolean }[];
};
export type TabSection = { id: string; title: string; rows: [string, string][]; text?: string };
type Words = { t: (text: string, vars?: Record<string, string | number>) => string; date: (seconds: number) => string; bytes: (n: number) => string;
  network: (mode: string) => string; emulator: (id: string) => string; tx: (text: string) => string };

const filled = (rows: [string, string][]) => rows.filter(([, value]) => !!value);

function stateLabel(state: string, t: Words['t']): string {
  return state === 'ready' ? t('prêt') : state === 'present' ? t('présent, compatibilité non certifiée') : state === 'not_required' ? t('non requis') : t('manquant');
}

/** Prerequisites as the checks say (test console, 28/11/2026: internal codes were shown as « missing » for a game that runs). */
function prerequisiteSection(info: TabInfo, w: Words): TabSection {
  const { t } = w;
  const items = info.prerequisites || [];
  if (!items.length) return { id: 'prerequisites', title: t('Prérequis'), rows: [], text: t('BIOS, firmware et émulateur prêts') };
  return { id: 'prerequisites', title: t('Prérequis'), rows: items.map((item) => [w.tx(item.label), stateLabel(item.state, t)] as [string, string]),
    ...(items.some((item) => item.state === 'missing') ? { text: t('« Gérer dans ROMDeck » indique comment les obtenir.') } : {}) };
}

/** What each native tab shows for a ROMDeck game (empty sections left out). */
export function tabSections(tab: NativeTab, info: TabInfo, w: Words): TabSection[] {
  const { t } = w;
  const pads = info.controllers;
  if (tab === 'activity') {
    return [{ id: 'activity', title: t('Votre activité'), rows: filled([
      [t('Dernière partie'), info.lastPlayed ? w.date(info.lastPlayed) : t('Pas encore joué')],
      [t('Parties lancées'), info.launchCount ? String(info.launchCount) : ''],
      [t('Joueurs sur cette console'), info.players ? String(info.players) : ''],
      [t('Manettes'), pads?.prepared ? t('profil ROMDeck · {n} joueur(s)', { n: pads.players }) : ''],
    ]) }, ...(info.friends?.length ? [{ id: 'friends', title: t('Amis DeckLink sur ce jeu'),
      rows: info.friends.map((friend) => [friend.name, friend.joinable ? t('en jeu · rejoignable depuis DeckLink') : t('en jeu')] as [string, string]) }] : [])];
  }
  if (tab === 'custom') {
    const saves = info.saves;
    const sections: TabSection[] = [{ id: 'saves', title: t('Sauvegardes'), rows: filled([
      [t('Dossier de sauvegarde'), saves ? (saves.linked ? t('associé dans ROMDeck') : t('pas encore associé')) : ''],
      [t('Copies de sauvegarde'), saves ? (saves.snapshots ? t('{n} copie(s), la dernière le {date}', { n: saves.snapshots, date: w.date(saves.lastSnapshot) }) : t('aucune')) : ''],
    ]) }, { id: 'controllers', title: t('Manettes'), rows: filled([
      [t('Profil'), pads ? (pads.prepared ? t('profil ROMDeck · {n} joueur(s)', { n: pads.players }) : pads.configurable ? t('à configurer') : t('celui de l’émulateur')) : ''],
    ]), ...(pads?.warning ? { text: w.tx(pads.warning) } : {}) }, prerequisiteSection(info, w)];
    return sections.filter((section) => section.rows.length || section.text);
  }
  if (tab === 'community') {
    return [{ id: 'network', title: t('Jouer à plusieurs'), rows: filled([
      [t('Joueurs sur cette console'), info.players ? String(info.players) : ''],
      [t('Jeu en réseau'), info.network ? w.network(info.network) : t('Non')],
    ]), text: info.network ? t('« Jouer en réseau » ci-dessus héberge une partie ; vos amis la rejoignent depuis DeckLink.') : '' }];
  }
  const emulator = [w.emulator(info.emulator).replace(/ \([0-9a-f]{7,}\)$/i, ''), info.core ? t('cœur {a}', { a: info.core }) : ''].filter(Boolean).join(' · ');
  return [
    ...(info.description ? [{ id: 'about', title: t('À propos du jeu'), rows: [] as [string, string][], text: info.description }] : []),
    { id: 'details', title: t('Détails'), rows: filled([
      [t('Console'), info.platform], [t('Émulateur'), emulator], [t('Version du jeu'), info.version], [t('Taille'), w.bytes(info.size)],
      [t('Source'), w.tx(info.source)], [t('Fichier'), info.fileName || ''], [t('Empreinte'), info.sha256 ? info.sha256.slice(0, 16) + '…' : ''],
      [t('État du fichier'), info.present ? '' : t('Fichier du jeu absent')],
    ]) },
  ];
}

const DIR_UP = 9, DIR_DOWN = 10, CANCEL = 2;
/** Pure decision of one press (tested under Node): where the focus goes, or null when Steam keeps the press. ``below``: the
 *  focus is on Steam's own control drawn right under the ROMDeck blocks (test machine, 28/11/2026: Up from « Go to my media library »
 *  skipped the three blocks to the tab). */
export function nativeTabsMove(button: number, onTab: boolean, index: number, count: number, below = false): 'first' | 'next' | 'previous' | 'tab' | 'last' | null {
  if (onTab) return button === DIR_DOWN && count > 0 ? 'first' : null;
  if (index < 0) return below && button === DIR_UP && count > 0 ? 'last' : null;
  if (button === CANCEL) return 'tab';
  if (button === DIR_DOWN) return index + 1 < count ? 'next' : null;
  if (button === DIR_UP) return index > 0 ? 'previous' : 'tab';
  return null;
}
