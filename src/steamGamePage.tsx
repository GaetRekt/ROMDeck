import { routerHook } from '@decky/api';
import { afterPatch, appDetailsClasses, basicAppDetailsSectionStylerClasses, createReactTreePatcher, DialogButton, findInReactTree, Focusable, playSectionClasses } from '@decky/ui';
import { useConsoleTheme } from './surface/index';
import { cx } from './ui/console';
import { callNavigation, classSelector, deckyClass, reactPatchAvailable } from './deckyExports';
import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { rpc, SteamPageInfo } from './rpc';
import { requestResume } from './page';
import { decklinkInstalled } from './pageParts';
import { runSteamShortcut } from './steamBridge';
import { focusControllerElement } from './controllerNavigation';
import { useSteamPageNav } from './steamPageNav';
import { language, t, tx } from './i18n';
import { emulatorLabel } from './emulatorNames';
import { NativeTabsContent } from './steamNativeTabsView';

/** ROMDeck's block on the Steam library page of one of its games (23/11/2026: a page
 *  as full as GameDeck's). Same placement as GameDeck (a sibling after Steam's own header,
 *  never inside its Play subtree), its own marker so both plugins patch the page side by side. Nothing for any other
 *  app: the backend answers { romdeck: false }. */
const ROUTE = '/library/app/:appid';
const MARK = '__romdeckDetailsPatched';
const KEY = 'romdeck-steam-page-';
export const ROMDECK_ROUTE = '/romdeck';
const cache = new Map<number, { at: number; value: SteamPageInfo }>();

function bytes(value: number): string {
  if (!value) return '';
  const units = ['o', 'Ko', 'Mo', 'Go', 'To']; let index = 0; let size = value;
  while (size >= 1024 && index < units.length - 1) { size /= 1024; index += 1; }
  return `${size.toFixed(size >= 10 || index === 0 ? 0 : 1)} ${t(units[index])}`;
}

function appIdOf(ret: any): number {
  const node = findInReactTree(ret, (x: any) => x?.props?.children?.props?.overview != null) as any;
  return Number(node?.props?.children?.props?.overview?.appid || 0);
}

function isPlayNode(node: any): boolean {
  const name = typeof node?.props?.className === 'string' ? node.props.className : '';
  const container = deckyClass(playSectionClasses, 'Container'), section = deckyClass(basicAppDetailsSectionStylerClasses, 'PlaySection');
  return !!name && ((!!container && name.includes(container)) || (!!section && name.includes(section)));
}

function networkLabel(mode: string): string {
  return mode === 'netplay' ? t('Oui (netplay)') : mode === 'local-wireless' ? t('Oui (sans fil local, salon)') : mode === 'adhoc' ? t('Ad hoc (PSP)') : mode === 'rpcn' ? t('RPCN (compte du joueur)') : tx(mode);
}

function isShortcut(appId: number): boolean { return appId >= 0x80000000 && appId <= 0xffffffff; }

export function SteamPagePanel({ appId }: { appId: number }) {
  const cached = cache.get(appId);
  const [info, setInfo] = useState<SteamPageInfo | null>(cached && Date.now() - cached.at < 60000 ? cached.value : null);
  const [netOpen, setNetOpen] = useState(false);
  const [netMessage, setNetMessage] = useState('');
  const panelRef = useRef<HTMLDivElement>(null);
  // The pressed « Jouer en réseau » goes away: the selection moves to « Héberger » (test machine, 24/11/2026: it was lost).
  useEffect(() => {
    if (!netOpen) return;
    const timers = [0, 150, 400].map(delay => window.setTimeout(() => {
      const host = panelRef.current?.querySelector<HTMLElement>('.romdeck-steam-page-host');
      const active = host?.ownerDocument.activeElement;
      if (host && !(active && panelRef.current?.contains(active) && active !== host && active.closest('.romdeck-steam-page-join'))) focusControllerElement(host);
    }, delay));
    return () => timers.forEach(timer => window.clearTimeout(timer));
  }, [netOpen]);
  useEffect(() => {
    let live = true;
    void rpc.steamPageInfo(appId).then(value => { cache.set(appId, { at: Date.now(), value }); if (live) setInfo(value); }).catch(() => undefined);
    return () => { live = false; };
  }, [appId]);
  const theme = useConsoleTheme();
  // Play ↓ this block ↓ Steam's tabs, and back up (test machine, 27/11/2026: Down from Play went past it to « Activity »).
  useSteamPageNav(panelRef, !!info?.romdeck);
  if (!info?.romdeck) return null;
  const pads = info.controllers;
  const open = (setup = false) => { requestResume(info.romId, setup); callNavigation('Navigate', ROMDECK_ROUTE); };
  // Ergonomics D1 (24/11/2026): hosting took four screens and three presses (this page › « Gérer dans ROMDeck »
  // › « Vérifier la préparation réseau » › « Héberger »). One choice here now, like GameDeck's mode choice: host checks the
  // same readiness first and says why when it cannot; « join » opens the friends in DeckLink, where « Rejoindre » is.
  const host = async () => {
    setNetMessage(t('Vérification de la préparation réseau…'));
    try {
      const readiness = await rpc.decklinkInviteReadiness(info.romId);
      if (!readiness.canInvite) { setNetMessage(t('Invitation impossible : {a}', { a: tx(readiness.reason || '') })); return; }
      const prepared = await rpc.netplayHost(info.romId);
      const launched = await runSteamShortcut(prepared.appId);
      setNetMessage(launched.ok ? t('Partie en réseau ouverte : vos amis la rejoignent depuis DeckLink') : (launched.error || t('Lancement refusé')));
    } catch (error) { setNetMessage(tx(String((error as any)?.message || error))); }
  };
  return <Focusable ref={panelRef as any} className="romdeck-steam-page" style={{ margin: '6px 2.8vw 12px', padding: '14px 18px',
    // the console's surface with its theme; without it, the page's own ground and colours (30/12/2026)
    ...(theme ? { borderRadius: cx.radius, background: cx.surface, color: cx.text } : {}), display: 'flex', flexDirection: 'column', gap: 12, boxSizing: 'border-box',
    scrollMarginTop: 56, scrollMarginBottom: 56 }}>
    <Focusable className="romdeck-steam-page-actions" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }} flow-children="row">
      {!!info.network && info.present && !netOpen && <DialogButton onOKActionDescription={t('Ouvrir')} className="romdeck-steam-page-network" style={{ width: 'auto', minWidth: 220 }}
        onClick={() => { setNetOpen(true); setNetMessage(''); }}>{t('Jouer en réseau')}</DialogButton>}
      {netOpen && <DialogButton onOKActionDescription={t('Héberger')} className="romdeck-steam-page-host" style={{ width: 'auto', minWidth: 220 }} onClick={() => void host()}>
        {t('Héberger une partie en réseau')}</DialogButton>}
      {netOpen && decklinkInstalled() && <DialogButton onOKActionDescription={t('Rejoindre')} className="romdeck-steam-page-join" style={{ width: 'auto', minWidth: 220 }}
        onClick={() => callNavigation('Navigate', '/decklink')}>{t('Rejoindre un ami (DeckLink)')}</DialogButton>}
      {!!pads?.configurable && info.present && <DialogButton onOKActionDescription={t('Configurer')} className="romdeck-steam-page-controllers" style={{ width: 'auto', minWidth: 220 }}
        onClick={() => open(true)}>{t('Configurer les manettes')}</DialogButton>}
      <DialogButton onOKActionDescription={t('Ouvrir')} className="romdeck-steam-page-open" style={{ width: 'auto', minWidth: 220 }} onClick={() => open()}>
        {t('Gérer dans ROMDeck')}</DialogButton>
      {!info.present && <span style={theme ? { color: cx.error, fontSize: 16 } : undefined}>{t('Fichier du jeu absent')}</span>}
    </Focusable>
    {!!pads?.warning && <p className="romdeck-steam-page-controller-warning" style={{ margin: 0, ...(theme ? { fontSize: 16, color: cx.warn } : {}) }}>
      {tx(pads.warning)}{pads.configurable ? ' — ' + t('« Configurer les manettes » ci-dessus l’associe, puis « Jouer » suffit.') : ''}</p>}
    {!!netMessage && <p className="romdeck-steam-page-net-message" style={{ margin: 0, ...(theme ? { fontSize: 16 } : {}) }}>{netMessage}</p>}
    {/* 28/11/2026: the facts and the description go in Steam's own tabs (Activité, Contenu perso, Communauté,
        Informations sur le jeu), as GameDeck does; only the actions stay next to Play. */}
    <NativeTabsContent info={info} gameKey={info.romId} words={{ t, tx, bytes, network: networkLabel, emulator: emulatorLabel,
      date: (seconds) => new Date(seconds * 1000).toLocaleDateString(language() === 'en' ? 'en-GB' : 'fr-FR') }}/>
  </Focusable>;
}

/** In place right after the Play row, or after other plugins' hosts there (GameDeck draws its own after the same row:
 *  test machine, 27/11/2026, both moved their host back to first place on every change and a focused ROMDeck button lost the
 *  focus at once). */
export function settledAfter(row: Element, node: Element): boolean {
  if (node.parentElement !== row.parentElement) return false;
  for (let element = row.nextElementSibling; element; element = element.nextElementSibling) {
    if (element === node) return true;
    if (!Array.from(element.attributes).some(attribute => /^data-[a-z0-9-]*host$/.test(attribute.name))) return false;
  }
  return false;
}

/** test machine, 27/11/2026: on this Steam build the Play row is three levels inside the header, out of reach of the React patch.
 *  The block keeps its place in Steam's navigation tree (after the header, so Down from Play reaches it) and is drawn,
 *  through a portal, right after the rendered Play row — as GameDeck does. Its host follows the row if Steam rebuilds it. */
export function PlayRowPortal({ children }: { children: ReactNode }) {
  const bridge = useRef<HTMLSpanElement>(null);
  const [host, setHost] = useState<HTMLElement | null>(null);
  useLayoutEffect(() => {
    const marker = bridge.current, doc = marker?.ownerDocument, win = doc?.defaultView;
    if (!marker || !doc || !win) return;
    // Steam of 16/12/2026: a class @decky/ui did not find gives no selector (never « . », which throws), so no row is found.
    const selectors = [classSelector(basicAppDetailsSectionStylerClasses, 'PlaySection'), classSelector(playSectionClasses, 'Container')]
      .filter((value): value is string => !!value);
    const inner = classSelector(appDetailsClasses, 'InnerContainer');
    const node = doc.createElement('div');
    node.dataset.romdeckPlayRowHost = '1'; node.style.width = '100%'; node.style.boxSizing = 'border-box';
    let alive = true, observer: MutationObserver | null = null, watched: Node | null = null, timer = 0, delay = 1000;
    const place = () => {
      if (!alive) return;
      const root = (inner ? marker.closest<HTMLElement>(inner) : null) || doc.body;
      const row = selectors.map((selector) => root.querySelector<HTMLElement>(selector)).find(Boolean) || null;
      if (row?.parentElement) {
        if (!settledAfter(row, node) && !node.contains(doc.activeElement)) { row.parentElement.insertBefore(node, row.nextSibling); delay = 1000; }
        else delay = Math.min(8000, delay * 2);
        if (watched !== row.parentElement) { observer?.disconnect(); watched = row.parentElement; observer = new win.MutationObserver(() => place()); observer.observe(row.parentElement, { childList: true }); }
        setHost((current) => current || node);
      }
      win.clearTimeout(timer); timer = win.setTimeout(place, delay);
    };
    place();
    return () => { alive = false; win.clearTimeout(timer); observer?.disconnect(); node.remove(); setHost(null); };
  }, []);
  return <><span ref={bridge} aria-hidden="true" style={{ display: 'none' }}/>{host ? createPortal(children, host) : null}</>;
}

/** Steam sometimes wraps its Play section one or two React levels deeper than the details container: the block goes right
 *  after the real Play node, in the array that owns it, so it never lands below the activity feed (). */
function playAnchor(value: any, depth = 0): { owner: any[]; index: number } | null {
  if (depth > 10 || value == null) return null;
  const children = Array.isArray(value) ? value : value?.props?.children;
  if (Array.isArray(children)) {
    let last = -1;
    children.forEach((child: any, index: number) => { if (isPlayNode(child)) last = index; });
    if (last >= 0) return { owner: children, index: last };
    for (const child of children) { const found = playAnchor(child, depth + 1); if (found) return found; }
    return null;
  }
  return playAnchor(children, depth + 1);
}

type Handle = { remove: () => void };

export function applySteamGamePagePatch(): Handle {
  let token: any;
  const patched = new Set<any>();
  const unpatches = new Set<any>();
  const patch = (tree: any) => {
    // Steam of 16/12/2026: when @decky/ui did not find its React helpers the page is left as Steam drew it, without a throw.
    if (!reactPatchAvailable()) return tree;
    try { patchRoute(tree); } catch (error) { console.warn('[ROMDeck] Steam page route patch', error); }
    return tree;
  };
  const patchRoute = (tree: any) => {
    const route = findInReactTree(tree, (x: any) => typeof x?.renderFunc === 'function') as any;
    if (!route || route.renderFunc?.[MARK]) return tree;
    const patcher = createReactTreePatcher(
      [(inner: any) => findInReactTree(inner, (x: any) => x?.props?.children?.props?.overview != null)?.props?.children],
      (_args: any[], ret: any) => {
        try {
          const appId = appIdOf(ret);
          if (!isShortcut(appId)) return ret;
          const inner = deckyClass(appDetailsClasses, 'InnerContainer');
          const container = inner ? findInReactTree(ret, (x: any) => Array.isArray(x?.props?.children) && typeof x?.props?.className === 'string'
            && x.props.className.includes(inner)) as any : null;
          const children = container?.props?.children;
          if (!Array.isArray(children)) return ret;
          for (let index = children.length - 1; index >= 0; index--)
            if (String(children[index]?.key || '').startsWith(KEY)) children.splice(index, 1);
          // Never inside Steam's Play subtree: a sibling right after it (test machine 24/11/2026: placed by the index
          // in the details container, the block once landed below the activity feed; 27/11/2026: after Play, as GameDeck).
          const panel = <SteamPagePanel key={`${KEY}${appId}-panel`} appId={appId}/>;
          const anchor = playAnchor(children);
          if (anchor) for (let index = anchor.owner.length - 1; index >= 0; index--)
            if (String(anchor.owner[index]?.key || '').startsWith(KEY)) { anchor.owner.splice(index, 1); if (index < anchor.index) anchor.index -= 1; }
          // Right after Steam's Play row (as GameDeck); before the activity feed when Play is not found at all.
          if (anchor) anchor.owner.splice(anchor.index + 1, 0, panel);
          else children.splice(Math.min(2, children.length), 0, <PlayRowPortal key={`${KEY}${appId}`}>{panel}</PlayRowPortal>);
        } catch (error) { console.warn('[ROMDeck] Steam page patch', error); }
        return ret;
      });
    const unpatch = afterPatch(route, 'renderFunc', patcher) as any;
    if (unpatch?.unpatch) unpatches.add(unpatch);
    route.renderFunc[MARK] = true;
    patched.add(route.renderFunc);
    return tree;
  };
  try { token = routerHook.addPatch(ROUTE, patch as any); } catch (error) { console.error('[ROMDeck] Steam page route patch', error); }
  return { remove: () => {
    try { if (token) routerHook.removePatch(ROUTE, token); } catch { /* already gone */ }
    for (const fn of patched) { try { delete fn[MARK]; } catch { /* frozen */ } }
    for (const item of unpatches) { try { item.unpatch?.(); } catch { /* already restored */ } }
    patched.clear(); unpatches.clear();
  } };
}
