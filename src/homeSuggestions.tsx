import { Focusable } from '@decky/ui';
import { useEffect, useState } from 'react';
import { rpc, type CatalogEntry, type Rom } from './rpc';
import { Action } from './uiControls';
import { CoverFallback } from './pageParts';
import { shortSystemName } from './consoleBox';
import { t } from './i18n';
import { groupVariants, readableTitle } from './romTitle';

/** Roadmap, home (« recommandations fondées sur des données réelles », 26/11/2026): the console the player launches most,
 *  from ROMDeck's own launch counts, then a few of its catalogue games the library does not hold yet. One library read and
 *  one catalogue page per console and catalogue revision; nothing when there is no catalogue or no launched game. */
export const SUGGESTIONS_SHOWN = 5;

/** The wide picture of the featured game: the catalogue's hero, else its header; none means no banner. */
export function featuredPicture(game: Pick<CatalogEntry, 'artwork'>): string {
  const art = game.artwork || {};
  return art.hero || art.header || '';
}

export function favouriteSystem(recent: Pick<Rom, 'system' | 'launch_count'>[]): string {
  const counts = new Map<string, number>();
  for (const game of recent) if (game.system) counts.set(game.system, (counts.get(game.system) || 0) + Math.max(1, game.launch_count || 0));
  let best = '', most = 0;
  for (const [system, count] of counts) if (count > most) { best = system; most = count; }
  return best;
}

export function titleKey(value: string): string {
  return String(value || '').replace(/\([^()]*\)|\[[^\[\]]*\]/g, ' ').toLocaleLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

export function notOwned(catalog: CatalogEntry[], owned: string[], limit = SUGGESTIONS_SHOWN): CatalogEntry[] {
  const mine = new Set(owned.map(titleKey));
  return catalog.filter((game) => !mine.has(titleKey(game.raw_title || game.title)) && !mine.has(titleKey(game.title))).slice(0, limit);
}

export function HomeSuggestions({ recent, catalogUrl, revision, consoleName, onOpen }: { recent: Rom[]; catalogUrl?: string; revision: string; consoleName: (id: string) => string; onOpen: (game: CatalogEntry, system: string) => void }) {
  const system = favouriteSystem(recent);
  const [games, setGames] = useState<CatalogEntry[]>([]);
  useEffect(() => {
    setGames([]);
    if (!catalogUrl || !system) return;
    let live = true;
    void Promise.all([rpc.library('', system, 200, 0, '', ''), rpc.storeGames('', system, '', '', '', '', 'variants', false, true, 24, 0, revision)])
      .then(([owned, page]) => { if (live) setGames(groupVariants(notOwned(page.items || [], owned.map((rom) => rom.title)))); })
      .catch(() => { if (live) setGames([]); });
    return () => { live = false; };
  }, [catalogUrl, system, revision]);
  if (!games.length) return null;
  // Roadmap, home « bandeau vedette » (26/11/2026): the first suggestion, wide, when the catalogue has its picture.
  const featured = featuredPicture(games[0]) ? games[0] : null;
  const rest = (featured ? games.slice(1) : games).slice(0, SUGGESTIONS_SHOWN - 1);
  return <><h3>{t('À découvrir sur {console}', { console: consoleName(system) })}</h3>
    {/* A background on this Focusable was overridden by Steam's own Panel rules (test machine): the picture is an <img> under the text. */}
    {featured && <Focusable className="romdeck-featured">
      <img className="romdeck-featured-picture" src={featuredPicture(featured)} alt="" aria-hidden="true" loading="lazy" decoding="async" onError={(event) => { event.currentTarget.style.display = 'none'; }} />
      <div className="romdeck-featured-shade" aria-hidden="true" />
      <div className="romdeck-featured-text"><small>{t('À la une pour vous')} · {featured.platform_label || consoleName(system)}</small><strong>{readableTitle(featured.title)}</strong>
        {!!featured.description && <span>{featured.description.slice(0, 180)}{featured.description.length > 180 ? '…' : ''}</span>}</div>
      <Action okLabel={t('Ouvrir la fiche')} className="romdeck-card-action romdeck-featured-action" onClick={() => onOpen(featured, system)}>{t('Voir la fiche')}</Action>
    </Focusable>}
    <Focusable className="romdeck-resume-grid romdeck-suggestion-grid" flow-children="grid">
      {rest.map((game) => <div className="romdeck-resume-card" key={game.id}>
        <div className="romdeck-resume-cover"><CoverFallback game={game} tiny />{game.cover_url ? <img loading="lazy" decoding="async" className="romdeck-card-cover" src={game.cover_url} alt={t('Jaquette de {title}', { title: game.title })} onError={(event) => { event.currentTarget.style.display = 'none'; }} /> : null}</div>
        <div><small><span title={game.platform_label || consoleName(system)}>{shortSystemName(system, game.platform_label || consoleName(system))}</span><span>{t('pas encore dans votre bibliothèque')}</span></small><strong>{readableTitle(game.title)}</strong></div>
        <Action okLabel={t('Ouvrir la fiche')} className="romdeck-card-action" onClick={() => onOpen(game, system)}>{t('Voir la fiche')}</Action>
      </div>)}
    </Focusable></>;
}
