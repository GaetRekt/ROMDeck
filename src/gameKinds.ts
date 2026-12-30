// Genres and play modes as a French player reads them (store review of 24/12/2026: « Single player » and « Shooter,
// Puzzle, Adventure » on a French console). The catalogue gives IGDB's English names; the common ones are said in
// French when the console is in French, any other name is kept as given. Pure: the language is passed in.

export type KindLanguage = 'fr' | 'en';

const GENRES_FR: Record<string, string> = {
  'point-and-click': 'Point-and-click',
  fighting: 'Combat',
  shooter: 'Tir',
  music: 'Musique',
  platform: 'Plateforme',
  platformer: 'Plateforme',
  puzzle: 'Réflexion',
  racing: 'Course',
  'real time strategy (rts)': 'Stratégie en temps réel',
  'real-time strategy': 'Stratégie en temps réel',
  'role-playing (rpg)': 'Jeu de rôle',
  'role-playing': 'Jeu de rôle',
  rpg: 'Jeu de rôle',
  simulator: 'Simulation',
  simulation: 'Simulation',
  sport: 'Sport',
  sports: 'Sport',
  strategy: 'Stratégie',
  'turn-based strategy (tbs)': 'Stratégie au tour par tour',
  'turn-based strategy': 'Stratégie au tour par tour',
  tactical: 'Tactique',
  "hack and slash/beat 'em up": 'Beat them all',
  "beat 'em up": 'Beat them all',
  'hack and slash': 'Hack and slash',
  'quiz/trivia': 'Quiz',
  pinball: 'Flipper',
  adventure: 'Aventure',
  action: 'Action',
  'action-adventure': 'Action-aventure',
  indie: 'Indépendant',
  arcade: 'Arcade',
  'visual novel': 'Visual novel',
  'card & board game': 'Cartes et plateau',
  moba: 'MOBA',
  horror: 'Horreur',
  survival: 'Survie',
  stealth: 'Infiltration',
  educational: 'Éducatif',
  party: 'Party game',
};

const MODES_FR: Record<string, string> = {
  'single player': 'Solo',
  'single-player': 'Solo',
  singleplayer: 'Solo',
  multiplayer: 'Multijoueur',
  'co-operative': 'Coopération',
  cooperative: 'Coopération',
  'co-op': 'Coopération',
  'split screen': 'Écran partagé',
  'split-screen': 'Écran partagé',
  'massively multiplayer online (mmo)': 'Massivement multijoueur',
  mmo: 'Massivement multijoueur',
  'battle royale': 'Battle royale',
};

function key(name: string): string {
  return name.replace(/[’‘`]/g, "'").replace(/\s+/g, ' ').trim().toLowerCase();
}

function label(table: Record<string, string>, name: unknown, lang: KindLanguage): string {
  const text = typeof name === 'string' ? name.replace(/\s+/g, ' ').trim() : '';
  if (!text || lang !== 'fr') return text;
  return table[key(text)] || text;
}

/** One genre as the player reads it: French for the common IGDB names on a French console, else as given. */
export function genreLabel(name: unknown, lang: KindLanguage): string { return label(GENRES_FR, name, lang); }

/** One play mode as the player reads it: French for IGDB's game modes on a French console, else as given. */
export function modeLabel(name: unknown, lang: KindLanguage): string { return label(MODES_FR, name, lang); }

/** A list of genres or modes said once each, in the catalogue's order. */
export function kindLabels(names: unknown, lang: KindLanguage, kind: 'genre' | 'mode'): string[] {
  const out: string[] = [];
  for (const name of Array.isArray(names) ? names : []) {
    const said = kind === 'genre' ? genreLabel(name, lang) : modeLabel(name, lang);
    if (said && !out.includes(said)) out.push(said);
  }
  return out;
}

/** True when a genre has a French name here (the merged store's `details.genres` must be in the language asked). */
export function genreKnown(name: unknown): boolean {
  return typeof name === 'string' && Object.prototype.hasOwnProperty.call(GENRES_FR, key(name));
}

/** A dump's revision tag (« Rev 1.10 », « Rev A », « Revision 2 », « v1.1 »): technical, shown only in the details. */
export function isRevisionTag(tag: unknown): boolean {
  const text = typeof tag === 'string' ? tag.trim() : '';
  return /^(?:rev(?:ision)?(?:\.\s*|\s+)[0-9a-z][0-9a-z.]*|rev(?:ision)?\d[\d.]*|v\d+(?:\.\d+)*[a-z]?)$/i.test(text);
}
