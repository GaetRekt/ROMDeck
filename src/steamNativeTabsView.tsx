import { Focusable } from '@decky/ui';
import { useConsoleTheme } from './surface/index';
import { cx } from './ui/console';
import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from 'react';
import { createPortal } from 'react-dom';
import { takeNavFocus } from './controllerNavigation';
import { isActiveTabClass, NATIVE_TABS, nativeTabsMove, tabMutationsAreRelevant, tabOfLabel, tabSections, type NativeTab, type TabInfo } from './steamNativeTabs';
import { FRIENDS_GAMES_REQUEST, FRIENDS_GAMES_UPDATE, friendsOnGame, type GameFriend } from './decklinkFriends';
import { mainRunningAppId } from './steamInternals';

/** ROMDeck's content in Steam's own tabs of the game page, the way GameDeck does it (steamCatalogContextNative): the tabs are
 *  found by their label, our host goes right under the active tab's panel, and the content follows the active tab. Steam's
 *  subtree is never touched. Navigation: Down from the active tab enters the content, Up from its first block and B anywhere
 *  in it give the focus back to the tab. */
const DIR_UP = 9, DIR_DOWN = 10, CANCEL = 2;
const MARK = 'data-romdeck-native-supplement';

function visible(element: Element | null): boolean {
  try { const r = element?.getBoundingClientRect(); return !!r && r.width > 4 && r.height > 4; } catch { return false; }
}

export function useNativeTabs(bridgeRef: RefObject<HTMLSpanElement | null>, key: string) {
  const [tab, setTab] = useState<NativeTab>('activity');
  const [activeTab, setActiveTab] = useState<HTMLElement | null>(null);
  const [host, setHost] = useState<HTMLElement | null>(null);
  useLayoutEffect(() => {
    const doc = bridgeRef.current?.ownerDocument, win = doc?.defaultView;
    if (!doc || !win) return;
    let node: HTMLElement | null = null, raf = 0, timer = 0, watched: HTMLElement[] = [];
    let observer: MutationObserver | null = null, classObserver: MutationObserver | null = null;
    // Audit (28/11/2026): the game page stays mounted behind a game launched from it, and Steam changes its interface
    // all the time. Nothing is scanned while a game runs and Steam's window is not in front; the scan comes back with it.
    const behindGame = () => { try { return mainRunningAppId({ win }) !== 0 && !doc.hasFocus(); } catch { return false; } };
    const scan = () => {
      if (behindGame()) return;
      const found = new Map<NativeTab, HTMLElement>();
      for (const element of Array.from(doc.querySelectorAll<HTMLElement>('button,[role="button"],[role="tab"],[tabindex="0"]'))) {
        if (element.closest(`[${MARK}],[data-gamedeck-native-supplement]`)) continue;
        const id = tabOfLabel(element.textContent);
        if (id && !found.has(id)) found.set(id, element);
      }
      const present = NATIVE_TABS.filter((id) => found.has(id));
      if (!present.length) return;
      const tabs = present.map((id) => found.get(id)!);
      if (watched.length !== tabs.length || watched.some((element, index) => element !== tabs[index])) {
        classObserver?.disconnect(); watched = tabs;
        classObserver = new win.MutationObserver((records) => { if (tabMutationsAreRelevant(records)) schedule(); });
        for (const element of tabs) classObserver.observe(element, { attributes: true, attributeOldValue: true, attributeFilter: ['class'] });
      }
      let bar: HTMLElement | null = tabs[0].parentElement;
      while (bar && bar !== doc.body && !tabs.every((element) => bar!.contains(element))) bar = bar.parentElement;
      if (!bar || bar === doc.body) return;
      if (!node || !node.isConnected) {
        node = doc.createElement('div');
        node.setAttribute(MARK, '1'); node.style.width = '100%'; node.style.boxSizing = 'border-box';
        setHost(node);
      }
      let activeId: NativeTab = present.includes('activity') ? 'activity' : present[0], activeElement = found.get(activeId)!;
      for (const id of present) {
        const element = found.get(id)!;
        if (element.getAttribute('aria-selected') === 'true' || element.getAttribute('aria-pressed') === 'true' || isActiveTabClass(element.className)) { activeId = id; activeElement = element; break; }
      }
      setTab(activeId); setActiveTab(activeElement);
      // test machine, 28/11/2026: the tab's panel (role=tabpanel, « _TabContentsScroll ») is absolutely placed and is what scrolls; a host
      // put beside it was drawn under it, over Steam's « Media » and « Notes ». As GameDeck does, the host is the panel's first
      // child, pushed below the tab bar when the bar overlaps it; without a panel, right after the bar.
      const controls = activeElement.getAttribute('aria-controls');
      const panel = (controls && doc.getElementById(controls)) || null;
      if (panel && !bar.contains(panel)) {
        if (node.parentElement !== panel || panel.firstElementChild !== node) panel.insertBefore(node, panel.firstChild);
      } else if (bar.parentElement && (node.parentElement !== bar.parentElement || node.previousSibling !== bar)) bar.parentElement.insertBefore(node, bar.nextSibling);
      node.style.paddingTop = '0px';
      const overlap = Math.ceil(bar.getBoundingClientRect().bottom - node.getBoundingClientRect().top);
      if (overlap > 0 && overlap < 400) node.style.paddingTop = `${overlap + 6}px`;
    };
    const schedule = () => { if (!raf) raf = win.requestAnimationFrame(() => { raf = 0; scan(); }); };
    // Steam's page changes all the time (clock, friends): one scan per 300 ms of structural changes outside our host.
    observer = new win.MutationObserver((records) => {
      if (timer || behindGame()) return;
      if (!records.some((record) => !(node && node.contains(record.target)) && (record.type === 'attributes'
        || Array.from(record.addedNodes).concat(Array.from(record.removedNodes)).some((added) => added.nodeType === 1 && !(node && (added === node || node.contains(added))))))) return;
      timer = win.setTimeout(() => { timer = 0; schedule(); }, 300);
    });
    observer.observe(doc.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['aria-selected', 'aria-pressed'] });
    doc.addEventListener('click', schedule, true);
    win.addEventListener('focus', schedule);
    scan();
    return () => {
      if (raf) win.cancelAnimationFrame(raf); if (timer) win.clearTimeout(timer);
      observer?.disconnect(); classObserver?.disconnect(); doc.removeEventListener('click', schedule, true); win.removeEventListener('focus', schedule);
      try { node?.remove(); } catch {}
      setHost(null);
    };
  }, [bridgeRef, key]);
  return { tab, host, activeTab };
}

function useNativeTabsNavigation(root: RefObject<HTMLDivElement | null>, tab: HTMLElement | null) {
  useEffect(() => {
    const element = root.current, doc = element?.ownerDocument;
    if (!element || !doc || !tab) return;
    let guard: { at: number; origin: HTMLElement } | null = null;
    const onButton = (event: any) => {
      const button = Number(event?.detail?.button ?? -1);
      if (![DIR_UP, DIR_DOWN, CANCEL].includes(button) || !visible(tab)) return;
      const target = (event?.target as HTMLElement | null) || doc.querySelector<HTMLElement>('.gpfocus');
      const stops = Array.from(element.querySelectorAll<HTMLElement>('[data-romdeck-native-stop]')).filter(visible);
      const current = target?.closest<HTMLElement>('[data-romdeck-native-stop]') || null;
      // Steam's own control right under the blocks, in the same tab panel (Up goes back to the last block, not the tab).
      const panel = element.parentElement?.parentElement;
      let below = false, under = false;
      if (!current && target && panel?.contains(target) && !element.contains(target)) {
        try { const gap = target.getBoundingClientRect().top - element.getBoundingClientRect().bottom; below = gap >= -4 && gap < 160; under = gap >= -4; } catch {}
      }
      // test machine, 28/11/2026: Down from the last block went past « Go to my media library » to « New Note », and Down from the page's
      // last control came back up into the blocks. Down from the last block takes Steam's control drawn right under them;
      // a Down pressed under the blocks never lands in them.
      if (button === DIR_DOWN && current && stops.indexOf(current) === stops.length - 1 && panel) {
        const bottom = element.getBoundingClientRect().bottom;
        const steam = Array.from(panel.querySelectorAll<HTMLElement>('.Focusable')).filter((item) => !element.contains(item) && !item.querySelector('.Focusable') && visible(item))
          .map((item) => ({ item, r: item.getBoundingClientRect() })).filter(({ r }) => r.top >= bottom - 4)
          .sort((a, b) => a.r.top - b.r.top || a.r.left - b.r.left)[0];
        if (steam && takeNavFocus(steam.item)) { try { event.preventDefault?.(); event.stopPropagation?.(); event.stopImmediatePropagation?.(); } catch {} }
        return;
      }
      if (button === DIR_DOWN && under && target) { guard = { at: Date.now(), origin: target }; return; }
      const move = nativeTabsMove(button, !!target && (target === tab || tab.contains(target)), current ? stops.indexOf(current) : -1, stops.length, below);
      if (!move) return;
      const index = current ? stops.indexOf(current) : -1;
      const next = move === 'first' ? stops[0] : move === 'next' ? stops[index + 1] : move === 'previous' ? stops[index - 1]
        : move === 'last' ? stops[stops.length - 1] : tab;
      if (!next || !takeNavFocus(next)) return;
      try { next.scrollIntoView({ block: 'nearest' }); } catch {}
      try { event.preventDefault?.(); event.stopPropagation?.(); event.stopImmediatePropagation?.(); } catch {}
    };
    // Steam moves the focus while it dispatches the press: the check waits a turn.
    const onFocus = () => {
      const held = guard; guard = null;
      if (held && Date.now() - held.at < 500) window.setTimeout(() => takeNavFocus(held.origin), 0);
    };
    doc.addEventListener('vgp_onbuttondown', onButton, true);
    element.addEventListener('focusin', onFocus);
    return () => { doc.removeEventListener('vgp_onbuttondown', onButton, true); element.removeEventListener('focusin', onFocus); };
  }, [root, tab]);
}

type Words = Parameters<typeof tabSections>[2];

/** DeckLink's friends in this game: its event, asked once when the page opens (nothing without DeckLink 0.7.25). */
function useDeckLinkFriends(info: TabInfo & { sha256?: string }): GameFriend[] {
  const [friends, setFriends] = useState<GameFriend[]>([]);
  useEffect(() => {
    const game = { title: info.title, platform: info.platform, sha256: info.sha256 };
    const onUpdate = (event: any) => {
      const detail = event?.detail;
      if (detail?.provider !== 'decklink' || Number(detail?.contract) !== 1) return;
      const next = friendsOnGame(detail.friends, game);
      setFriends((current) => JSON.stringify(current) === JSON.stringify(next) ? current : next);
    };
    window.addEventListener(FRIENDS_GAMES_UPDATE, onUpdate);
    try { window.dispatchEvent(new CustomEvent(FRIENDS_GAMES_REQUEST)); } catch {}
    return () => window.removeEventListener(FRIENDS_GAMES_UPDATE, onUpdate);
  }, [info.title, info.platform, info.sha256]);
  return friends;
}

export function NativeTabsContent({ info, words, gameKey }: { info: TabInfo; words: Words; gameKey: string }) {
  const bridge = useRef<HTMLSpanElement>(null);
  const root = useRef<HTMLDivElement>(null);
  const { tab, host, activeTab } = useNativeTabs(bridge, gameKey);
  useNativeTabsNavigation(root, activeTab);
  const friends = useDeckLinkFriends(info), theme = useConsoleTheme();
  const sections = tabSections(tab, friends.length ? { ...info, friends } : info, words);
  const size = theme ? { fontSize: 16 } : {};
  const content = <Focusable ref={root as any} flow-children="column" className="romdeck-native-tabs" data-romdeck-native-tab={tab}
    style={{ margin: '14px 2.8vw 18px', display: 'flex', flexDirection: 'column', gap: 12, ...(theme ? { color: cx.text } : {}) }}>
    {sections.map((section) => <Focusable key={section.id} data-romdeck-native-stop={section.id} tabIndex={0} role="group" aria-label={section.title}
      onActivate={() => {}} className="romdeck-native-block" style={{ padding: '14px 18px', ...(theme ? { borderRadius: cx.radius, background: cx.surface } : {}) }}>
      <div style={{ ...size, fontWeight: 700, opacity: 0.8, marginBottom: 8 }}>{section.title}</div>
      {!!section.rows.length && <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', gap: '10px 22px' }}>
        {section.rows.map(([label, value]) => <div key={label} style={{ minWidth: 0 }}>
          <div style={{ ...size, opacity: 0.75 }}>{label}</div>
          <div style={{ ...size, lineHeight: 1.3, overflowWrap: 'anywhere' }}>{value}</div></div>)}
      </div>}
      {!!section.text && <p style={{ margin: section.rows.length ? '10px 0 0' : 0, ...size, lineHeight: 1.5, opacity: 0.9 }}>{section.text}</p>}
    </Focusable>)}
    <small style={{ ...size, opacity: 0.5 }}>{info.title}</small>
  </Focusable>;
  return <><span ref={bridge} aria-hidden="true" style={{ display: 'none' }}/>{host && host.isConnected ? createPortal(content, host) : null}</>;
}
