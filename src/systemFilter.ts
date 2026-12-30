// Ergonomics C5 (24/11/2026): the Systems tab opens on the consoles that have games (12 of 97 on the test console).
// The « all » list stays one press away, and it is shown instead when no console has a game yet, or when a search
// finds only consoles without games (looking a console up by name must never come back empty because of the filter).
export type SystemView = 'all' | 'games' | 'configured';
type SystemLike = { id: string; name: string; emulators: string[]; game_count?: number; configured?: boolean };

export function filterSystems<T extends SystemLike>(systems: T[], query: string, chosen: SystemView) {
  const counts = { games: systems.filter(item => (item.game_count || 0) > 0).length, configured: systems.filter(item => item.configured).length };
  const needle = query.trim().toLocaleLowerCase();
  const matches = systems.filter(item => `${item.name} ${item.id} ${item.emulators.join(' ')}`.toLocaleLowerCase().includes(needle));
  const view: SystemView = chosen === 'games' && (counts.games === 0 || (needle !== '' && !matches.some(item => (item.game_count || 0) > 0))) ? 'all' : chosen;
  const results = matches.filter(item => view === 'all' || (view === 'games' ? (item.game_count || 0) > 0 : item.configured === true));
  return { results, counts, view };
}
