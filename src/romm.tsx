import { TextField } from '@decky/ui';
import { useCallback, useEffect, useState } from 'react';
import { rpc, RommGamePage, RommPlatform, RommStatus } from './rpc';
import { Action } from './uiControls';
import { Text, prettyBytes } from './pageParts';
import { t, tn } from './i18n';

/** Optional RomM server (PC request of 19/12/2026): the player's own ROM library on their network or online.
 *  Settings › Advanced holds a single closed line until it is opened; the shelf in Discover exists only once a server is
 *  configured. The token is typed here, sent once, and never read back: the backend answers « configured » only. */

/** B while a console of the server is open goes back to the list of consoles (called by the page). */
export const rommBack: { current: (() => boolean) | null } = { current: null };

type Perform = (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;

export function RommSettings({ busy, perform }: { busy: boolean; perform: Perform }) {
  const [status, setStatus] = useState<RommStatus | null>(null);
  const [open, setOpen] = useState(false);
  const [address, setAddress] = useState('');
  const [token, setToken] = useState('');
  useEffect(() => { rpc.rommStatus().then(setStatus).catch(() => setStatus({ configured: false })); }, []);
  useEffect(() => { if (status?.configured && status.address) setAddress(status.address); }, [status?.address]);
  if (!status) return null;
  if (!status.configured && !open) {
    return <Action className="romdeck-romm-open" onClick={() => setOpen(true)}>{t('Ajouter un serveur de ROM personnel (RomM)')}</Action>;
  }
  const plain = address.trim().startsWith('http://');
  return <div className="romdeck-job romdeck-romm-settings">
    <strong>{t('Serveur de ROM personnel (RomM)')}</strong>
    <small>{status.configured ? t('Configuré · jeton enregistré') : t('Non configuré')}{status.configured && !status.secure ? ' · ' + t('HTTP sans chiffrement, réseau local seulement') : ''}</small>
    <Text label={t('Adresse du serveur (https://…)')} value={address} onChange={setAddress} />
    <div className="romdeck-input"><div className="romdeck-field-label">{status.configured ? t('Nouveau jeton d’accès (vide : garder l’actuel)') : t('Jeton d’accès')}</div>
      <TextField aria-label={t('Jeton d’accès')} bIsPassword value={token} onChange={e => setToken(e.target.value)} /></div>
    {plain && <small className="romdeck-muted">{t('HTTP sans chiffrement : accepté seulement pour une adresse du réseau local ; le jeton y circule en clair.')}</small>}
    <small className="romdeck-muted">{t('Le jeton se crée sur le serveur (Administration › jetons d’API, droit de lecture des jeux). Il reste sur cette console, dans un fichier lisible par elle seule, et n’est jamais affiché ni exporté.')}</small>
    <div className="romdeck-actions">
      <Action className="romdeck-romm-save" disabled={busy || !address.trim() || (!status.configured && !token.trim())} okLabel={t('Vérifier et enregistrer')}
        onClick={() => void perform(async () => {
          const next = await rpc.setRommServer(address.trim(), token.trim()); setToken(''); setStatus(next);
          return tn(next.platforms ?? 0, 'Serveur vérifié · {n} console', 'Serveur vérifié · {n} consoles');
        })}>{t('Vérifier et enregistrer')}</Action>
      {status.configured && <Action className="romdeck-romm-forget" disabled={busy} onClick={() => void perform(async () => {
        const next = await rpc.forgetRommServer(); setStatus(next); setAddress(''); setToken(''); setOpen(false);
        return t('Serveur oublié · jeton effacé de cette console');
      })}>{t('Oublier ce serveur')}</Action>}
      {!status.configured && <Action className="romdeck-romm-close" onClick={() => { setOpen(false); setToken(''); }}>{t('Fermer')}</Action>}
    </div>
  </div>;
}

export function RommShelf({ busy, perform }: { busy: boolean; perform: Perform }) {
  const [status, setStatus] = useState<RommStatus | null>(null);
  const [platforms, setPlatforms] = useState<RommPlatform[] | null>(null);
  const [platform, setPlatform] = useState<RommPlatform | null>(null);
  const [page, setPage] = useState<RommGamePage | null>(null);
  const [query, setQuery] = useState('');
  const [failure, setFailure] = useState('');
  useEffect(() => { rpc.rommStatus().then(setStatus).catch(() => setStatus({ configured: false })); }, []);
  const loadPlatforms = useCallback(() => {
    setFailure(''); setPlatforms(null);
    rpc.rommPlatforms().then(value => setPlatforms(value.platforms)).catch(error => { setPlatforms([]); setFailure(String(error?.message || error)); });
  }, []);
  useEffect(() => { if (status?.configured) loadPlatforms(); }, [status?.configured, loadPlatforms]);
  const loadGames = useCallback((target: RommPlatform, offset: number, text: string) => {
    setFailure(''); setPage(null);
    rpc.rommGames(target.id, text, offset).then(setPage).catch(error => { setPage({ items: [], total: 0, offset, limit: 24 }); setFailure(String(error?.message || error)); });
  }, []);
  rommBack.current = platform ? () => { setPlatform(null); setPage(null); setQuery(''); return true; } : null;
  useEffect(() => () => { rommBack.current = null; }, []);
  if (!status?.configured) return null;
  return <section className="romdeck-romm-shelf">
    <h2>{platform ? platform.name : t('Votre serveur de ROM')}</h2>
    {!!failure && <div className="romdeck-store-warning">{failure}</div>}
    {!platform && platforms === null && <div className="romdeck-empty">{t('Lecture des consoles du serveur…')}</div>}
    {!platform && platforms?.length === 0 && !failure && <div className="romdeck-empty">{t('Aucun jeu sur ce serveur.')}</div>}
    {!platform && !!platforms?.length && <div className="romdeck-actions romdeck-romm-platforms">
      {platforms.map(item => <Action key={item.id} className="romdeck-romm-platform" okLabel={t('Ouvrir')}
        onClick={() => { setPlatform(item); setQuery(''); loadGames(item, 0, ''); }}>
        {item.name} · {tn(item.games, '{n} jeu', '{n} jeux')}{item.system ? '' : ' · ' + t('console non prise en charge')}</Action>)}
    </div>}
    {!platform && <Action className="romdeck-romm-reload" disabled={busy} onClick={loadPlatforms}>{t('Relire le serveur')}</Action>}
    {platform && <>
      <Text label={t('Chercher sur cette console')} value={query} onChange={setQuery} />
      <div className="romdeck-actions">
        <Action className="romdeck-romm-search" onClick={() => loadGames(platform, 0, query)}>{t('Chercher')}</Action>
        <Action className="romdeck-romm-back" onClick={() => { setPlatform(null); setPage(null); setQuery(''); }}>{t('Retour aux consoles')}</Action>
      </div>
      {page === null && <div className="romdeck-empty">{t('Lecture des jeux…')}</div>}
      {page?.items.length === 0 && !failure && <div className="romdeck-empty">{t('Aucun jeu trouvé.')}</div>}
      {page?.items.map(game => <div className="romdeck-job romdeck-romm-game" key={game.id}>
        <strong>{game.name}</strong>
        <small>{game.file}{game.size ? ' · ' + prettyBytes(game.size) : ''}</small>
        {game.multiple || !platform.system
          ? <small className="romdeck-muted">{game.multiple ? t('Plusieurs fichiers : pas encore installable ici') : t('Console non prise en charge')}</small>
          : <Action className="romdeck-romm-install" disabled={busy} okLabel={t('Installer')} onClick={() => void perform(async () => {
              await rpc.installRommGame(game.id);
              return t('Installation lancée · suivi dans Téléchargements');
            })}>{t('Installer')}</Action>}
      </div>)}
      {page && page.total > page.limit && <div className="romdeck-actions">
        <Action className="romdeck-romm-previous" disabled={page.offset === 0} onClick={() => loadGames(platform, Math.max(0, page.offset - page.limit), query)}>{t('Page précédente')}</Action>
        <small>{t('{from}–{to} sur {total}', { from: page.offset + 1, to: Math.min(page.total, page.offset + page.limit), total: page.total })}</small>
        <Action className="romdeck-romm-next" disabled={page.offset + page.limit >= page.total} onClick={() => loadGames(platform, page.offset + page.limit, query)}>{t('Page suivante')}</Action>
      </div>}
    </>}
  </section>;
}
