import { useRef, useState } from 'react';
import { rpc, PublicLobbies } from './rpc';
import { Action } from './uiControls';
import { runSteamShortcut } from './steamBridge';
import { t, tx } from './i18n';

/** Public rooms of the game's emulator, the same list on the game page and in « Configurer et jouer » before the
 *  launch (23/11/2026: « une liste des serveurs … directement avant de lancer le jeu », like GameDeck's launchers).
 *  GameDeck's rules: joinable first, not full before full, then the chosen sort; A on a filter moves to its next value;
 *  the choice is kept per game; pings come after the list, colours always with their text. */
type LobbyFilters = { game: 'mine' | 'all'; places: 'all' | 'notFull' | 'withPlayers'; locked: 'hidden' | 'shown'; sort: 'players' | 'ping' | 'name' };
const LOBBY_FILTER_VALUES: { [K in keyof LobbyFilters]: LobbyFilters[K][] } = {
  game: ['mine', 'all'], places: ['all', 'notFull', 'withPlayers'], locked: ['hidden', 'shown'], sort: ['players', 'ping', 'name'] };

// Labels in a function so that every French text goes through t() (test_i18n.UnwrappedFrenchTests).
function lobbyFilterLabel(key: keyof LobbyFilters, value: string): string {
  switch (`${key}:${value}`) {
    case 'game:mine': return t('Jeu : ce jeu'); case 'game:all': return t('Jeu : tous');
    case 'places:notFull': return t('Places : non plein'); case 'places:withPlayers': return t('Places : avec des joueurs');
    case 'locked:shown': return t('Non rejoignables : affichés'); case 'locked:hidden': return t('Non rejoignables : masqués');
    case 'sort:name': return t('Tri : nom'); case 'sort:players': return t('Tri : joueurs'); case 'sort:ping': return t('Tri : ping');
    default: return t('Places : toutes');
  }
}

export function sanitizeLobbyFilters(value: any): LobbyFilters {
  const pick = <K extends keyof LobbyFilters>(key: K): LobbyFilters[K] =>
    (LOBBY_FILTER_VALUES[key] as string[]).includes(value?.[key]) ? value[key] : LOBBY_FILTER_VALUES[key][0];
  return { game: pick('game'), places: pick('places'), locked: pick('locked'), sort: pick('sort') };
}

function pingClass(ping: number | null | undefined): string {
  return ping == null ? 'unknown' : ping < 60 ? 'open' : ping < 120 ? 'almost' : 'full';
}

export function PublicLobbyList({ romId, busy, perform, restoreFocus, loadClass = 'romdeck-public-lobbies-load', title }: {
  romId: string; busy: boolean; perform: (action: () => Promise<string>) => Promise<unknown>;
  restoreFocus: (className: string) => void; loadClass?: string; title?: string;
}) {
  const [lobbies, setLobbies] = useState<PublicLobbies | null>(null);
  const [pings, setPings] = useState<Record<string, number | null>>({});
  const [filters, setFilters] = useState<LobbyFilters>(sanitizeLobbyFilters(null));
  const box = useRef<HTMLDivElement>(null);
  const mine = lobbies?.romId === romId ? lobbies : null;
  const rows = mine ? mine.rows.filter(row => (filters.game === 'all' || row.match)
      && (filters.places === 'all' || (filters.places === 'notFull' ? row.fill !== 'full' : row.players > 0))
      && (filters.locked === 'shown' || row.joinable))
    .sort((a, b) => Number(b.joinable) - Number(a.joinable) || Number(a.fill === 'full') - Number(b.fill === 'full')
      || (filters.sort === 'players' ? (b.inGame || 0) - (a.inGame || 0) || b.players - a.players : 0)
      || (filters.sort === 'ping' ? (pings[a.id] ?? 9999) - (pings[b.id] ?? 9999) : 0)
      || a.name.localeCompare(b.name)) : [];
  const shown = rows.slice(0, 60);
  const cycle = (key: keyof LobbyFilters) => setFilters(current => {
    const values = LOBBY_FILTER_VALUES[key] as string[];
    const next = { ...current, [key]: values[(values.indexOf(current[key]) + 1) % values.length] } as LobbyFilters;
    try { localStorage.setItem('rd-lobby-filters:' + romId, JSON.stringify(next)); } catch { /* per-viewer convenience */ }
    return next;
  });
  return <div className="romdeck-public-lobbies" ref={box}><h4>{mine?.label ? t(mine.label) : (title || t('Salons publics'))}</h4>
    {mine ? <>
      {!mine.available ? <p>{t('Pas de liste publique de salons pour cet émulateur.')}</p>
        : mine.error ? <p>{tx(mine.error)}</p>
        : <p>{t('{n} pour ce jeu sur {total} dans la liste publique', { n: mine.matching ?? 0, total: mine.total ?? 0 })}</p>}
      {mine.available && !mine.error && <div className="romdeck-lobby-filters">
        {(['game', 'places', 'locked', 'sort'] as const).map(key => <Action key={key} className="romdeck-lobby-filter" onClick={() => cycle(key)}>{lobbyFilterLabel(key, filters[key])}</Action>)}
      </div>}
      {mine.available && !mine.error && !shown.length && <p>{t('Aucun salon ne correspond à ces filtres.')}</p>}
      {shown.map(row =>
        <Action key={row.id} className={`romdeck-lobby${row.joinable ? '' : ' romdeck-lobby-locked'}`} disabled={busy} onClick={() => perform(async () => {
          if (!row.joinable) return tx(row.reason) || t('Salon non rejoignable');
          const joined = await rpc.joinPublicLobby(romId, row.id);
          const launched = await runSteamShortcut(joined.appId);
          if (launched.ok && joined.hint) return tx(joined.hint);
          return launched.ok ? t('Lancement vers le salon public « {name} »', { name: joined.name }) : (launched.error || t('Lancement refusé'));
        })}>
          <span className="romdeck-lobby-name">{row.name}</span>
          <span className="romdeck-lobby-pills">
            {!!row.inGame && <span className="romdeck-pill romdeck-pill-open">{t('{n} dans ce jeu', { n: row.inGame })}</span>}
            {!!row.game && <span className="romdeck-pill">{row.game}</span>}
            {(row.maxPlayers > 0 || row.players > 0) && <span className={`romdeck-pill romdeck-pill-${row.fill}`}>{row.maxPlayers
              ? t(row.fill === 'full' ? '{p}/{m} joueurs · complet' : row.fill === 'empty' ? '{p}/{m} joueurs · vide' : '{p}/{m} joueurs', { p: row.players, m: row.maxPlayers })
              : t('{n} joueur(s)', { n: row.players })}</span>}
            {row.id in pings && <span className={`romdeck-pill romdeck-pill-${pingClass(pings[row.id])}`}>{pings[row.id] == null ? t('ping inconnu') : t('{n} ms', { n: pings[row.id] as number })}</span>}
            {!!row.country && <span className="romdeck-pill">{row.country}</span>}
            {!!row.version && <span className="romdeck-pill">{tx(row.version)}</span>}
            {!!row.gameVersion && <span className={`romdeck-pill${row.versionDiffers ? ' romdeck-pill-almost' : ''}`}>{row.versionDiffers
              ? t('jeu en v{v} · pas votre version', { v: row.gameVersion }) : t('jeu en v{v}', { v: row.gameVersion })}</span>}
            {!row.joinable && <span className="romdeck-pill romdeck-pill-locked">{row.password ? t('mot de passe') : tx(row.reason)}</span>}
          </span>
          {!!row.playing?.length && <small className="romdeck-lobby-detail">{t('On y joue : {list}', { list: row.playing.map(item => `${item.name} (${item.count})`).join(', ') })}</small>}
          {!!row.detail && <small className="romdeck-lobby-detail">{tx(row.detail)}</small>}
        </Action>)}
      {rows.length > shown.length && <p>{t('{n} salons affichés sur {total} : affine les filtres pour voir les autres.', { n: shown.length, total: rows.length })}</p>}
    </> : <p>{t('Les salons publics de l’émulateur, filtrés sur ce jeu : rejoindre se fait comme depuis DeckLink. Rien n’est chargé avant votre demande.')}</p>}
    <div className="romdeck-actions"><Action className={loadClass} disabled={busy} onClick={async () => {
      await perform(async () => {
        const result = await rpc.publicLobbies(romId); setLobbies(result); setPings({});
        try { setFilters(sanitizeLobbyFilters(JSON.parse(localStorage.getItem('rd-lobby-filters:' + romId) || 'null'))); }
        catch { setFilters(sanitizeLobbyFilters(null)); }
        if (result.available && !result.error) void rpc.publicLobbyPings(romId).then(answer => { if (answer.romId === romId) setPings(answer.pings || {}); }).catch(() => undefined);
        return result.error ? tx(result.error) : t('Liste publique chargée');
      });
      // test console, 23/11/2026: the focus stayed on « Actualiser », under twenty rooms; it goes to the first room.
      window.setTimeout(() => {
        const first = box.current?.querySelector<HTMLElement>('.romdeck-lobby:not(.romdeck-lobby-locked)') || box.current?.querySelector<HTMLElement>('.romdeck-lobby');
        if (first) first.focus(); else restoreFocus(loadClass);
      }, 150);
    }}>{mine ? t('Actualiser les salons publics') : t('Voir les salons publics')}</Action></div>
  </div>;
}
