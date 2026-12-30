// The DeckLink friends playing this game, in « Activité » of its Steam page (roadmap, 28/11/2026). DeckLink 0.7.25 tells the
// plugins of the console which friends are in a game (`decklink:friends-games`, answered on `decklink:friends-games-request`).
// Pure part, tested under Node. A friend's game is this one when it is the same file (sha256 fingerprint), or the same title
// on the same console as an emulator plugin announced it: a PC game of the same name is never taken for it.
export const FRIENDS_GAMES_UPDATE = 'decklink:friends-games';
export const FRIENDS_GAMES_REQUEST = 'decklink:friends-games-request';
export type DeckLinkFriend = { name: string; game: string; provider: string; platform: string; contentId: string; joinable: boolean };
export type GameFriend = { name: string; joinable: boolean };
const MAX_SHOWN = 8;

export function normTitle(value: unknown): string {
  return String(value || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/\([^)]*\)|\[[^\]]*\]/g, ' ')
    .replace(/[^a-z0-9]+/g, ' ').trim();
}

/** The friends of DeckLink's list who play this game now (each name once, joinable first). */
export function friendsOnGame(list: unknown, game: { title: string; platform: string; sha256?: string }): GameFriend[] {
  const friends = Array.isArray(list) ? list : [];
  const title = normTitle(game.title), platform = normTitle(game.platform);
  const content = /^[0-9a-f]{64}$/.test(String(game.sha256 || '')) ? 'sha256:' + game.sha256 : '';
  const out = new Map<string, GameFriend>();
  for (const raw of friends) {
    if (!raw || typeof raw !== 'object') continue;
    const item = raw as Partial<DeckLinkFriend>;
    const name = String(item.name || '').trim().slice(0, 64);
    if (!name) continue;
    const same = (!!content && item.contentId === content)
      || (!!title && !!platform && normTitle(item.platform) === platform && normTitle(item.game) === title);
    if (!same) continue;
    const known = out.get(name);
    out.set(name, { name, joinable: !!item.joinable || !!known?.joinable });
  }
  return Array.from(out.values()).sort((a, b) => Number(b.joinable) - Number(a.joinable) || a.name.localeCompare(b.name)).slice(0, MAX_SHOWN);
}
