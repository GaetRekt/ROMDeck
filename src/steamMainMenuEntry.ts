/** Audit R-15 (18/11/2026): « ROMDeck » in Steam's Big Picture main menu, under « Bibliothèque ».
 *
 * Opt-in (Settings), same approach as GameDeck's steamMainMenuEntry (rc444): Steam draws its
 * main menu from the shared JS context in a separate « MainMenu » window, with one React
 * component (props ``loggedIn`` / ``menuOpen``) mapping items ``{key, route, label, icon}``
 * to its own route-item component. We wrap that component on its fiber and add ONE item of
 * the same type, cloned from « library », with ROMDeck's route: Steam draws it, navigates it
 * with the controller and opens it with its own router. If Steam's structure is not
 * recognised, nothing is inserted (silent fallback). No timer during a game.
 */
import { cloneElement, createElement, isValidElement } from 'react';
import { getGamepadNavigationTrees } from '@decky/ui';
import { mainRunningAppId, popupManager, steamClient } from './steamInternals';

export const MAIN_MENU_ENTRY_KEY = 'romdeck';
const MARK = '__romdeckMainMenuOriginal';
const HOOK = '__romdeckMainMenuRender';
const HOOKABLE = '__romdeckMainMenuHookable';
const RECHECK_MS = 15000;
let reason = 'disabled';
export const mainMenuEntryReason = () => reason;

function gameRunning(): boolean {
  return mainRunningAppId() !== 0;
}

export function mainMenuDocuments(win: any = globalThis): Document[] {
  const out = new Set<Document>();
  const named = (name: unknown) => /^MainMenu/i.test(String(name || ''));
  try {
    popupManager({ win })?.m_mapPopups?.forEach?.((popup: any, name: string) => {
      const doc = popup?.m_popup?.document || popup?.window?.document;
      if (doc && named(name)) out.add(doc);
    });
  } catch { /* popup manager internals changed */ }
  try {
    for (const tree of getGamepadNavigationTrees() || []) {
      const doc = (tree as any)?.m_Root?.m_element?.ownerDocument || (tree as any)?.Root?.Element?.ownerDocument;
      if (doc && named(doc.title)) out.add(doc);
    }
  } catch { /* old Decky */ }
  if (win.document) out.add(win.document);
  return [...out];
}

function fiberOf(el: Element): any {
  for (const key of Object.keys(el)) if (key.startsWith('__reactFiber$') || key.startsWith('__reactInternalInstance$')) return (el as any)[key];
  return null;
}

export function findMainMenuComponent(doc: Document): { fiber: any; host: Element } | null {
  let hosts: Element[] = [];
  try { hosts = Array.from(doc.querySelectorAll('[role="menu"]')); } catch { return null; }
  for (const host of hosts) {
    let fiber = fiberOf(host);
    for (let depth = 0; fiber && depth < 14; depth++, fiber = fiber.return) {
      const props = fiber.memoizedProps;
      if (typeof fiber.type === 'function' && props && typeof props === 'object' && 'menuOpen' in props && 'loggedIn' in props) return { fiber, host };
    }
  }
  return null;
}

const isElement = (value: any, key: string) => isValidElement(value) && (value as any).key === key;

function entryIcon() {
  // A gamepad, drawn like Steam's line icons.
  return createElement('svg', { viewBox: '0 0 36 36', fill: 'none', stroke: 'currentColor', strokeWidth: 2.6,
    strokeLinecap: 'round', strokeLinejoin: 'round', width: '100%', height: '100%', 'aria-hidden': true },
  createElement('path', { d: 'M9 12h18a5 5 0 0 1 5 5l-1 6a3 3 0 0 1-5 1.5L23 22H13l-3 2.5A3 3 0 0 1 5 23l-1-6a5 5 0 0 1 5-5z' }),
  createElement('path', { d: 'M12 15v5M9.5 17.5h5' }),
  createElement('path', { d: 'M24 16.5h.01M26.5 19h.01' }));
}

/** True when ``wrapped`` is the component or anywhere under it in a chain of plugins' wrappers (each marks its
 *  original under a ``…MainMenuOriginal`` key). 21/11/2026: GameDeck, ROMDeck and DeckLink wrap the same component;
 *  checking only the top made two of them wrap each other again every 15 s, without end. */
export function chainHas(type: any, wrapped: any): boolean {
  for (let current = type, depth = 0; current && depth < 4096; depth++) {
    if (current === wrapped) return true;
    const mark = Object.keys(current).find((key) => /MainMenuOriginal$/.test(key));
    current = mark ? current[mark] : null;
  }
  return false;
}

/** Our wrapper when it is already in the chain (on top or under another plugin's), else null. Only a wrapper that
 *  calls a replaceable render hook is taken back: one left by alpha.286 or before keeps the closure of an instance
 *  that may be stopped, and taking it would lose the entry. */
export function ownWrapperIn(type: any): any {
  for (let current = type, depth = 0; current && depth < 4096; depth++) {
    if (current[MARK] && current[HOOKABLE]) return current;
    const mark = Object.keys(current).find((key) => /MainMenuOriginal$/.test(key));
    current = mark ? current[mark] : null;
  }
  return null;
}

/** ``out`` = what Steam's menu component rendered; returns it with ROMDeck after « library », or after
 *  « GameDeck Store » when GameDeck put one there (21/11/2026: stable order GameDeck / ROMDeck whatever loads first). */
export function withRomdeckEntry(out: any, route: string, label: string): { tree: any; inserted: boolean; reason: string } {
  if (!isValidElement(out)) return { tree: out, inserted: false, reason: 'menu_render_unrecognized' };
  const children = (out.props as any)?.children;
  const lists = Array.isArray(children) ? children : [children];
  const at = lists.findIndex((list: any) => Array.isArray(list) && list.some((x: any) => isElement(x, 'library')));
  if (at < 0) return { tree: out, inserted: false, reason: 'library_item_not_found' };
  const items: any[] = lists[at];
  if (items.some((x) => isElement(x, MAIN_MENU_ENTRY_KEY))) return { tree: out, inserted: true, reason: 'entry_rendered' };
  const library = items[items.findIndex((x) => isElement(x, 'library'))];
  const index = Math.max(...['library', 'gamedeck-store'].map((key) => items.findIndex((x) => isElement(x, key))));
  const props = (library as any).props || {};
  if (typeof props.route !== 'string') return { tree: out, inserted: false, reason: 'library_item_shape_changed' };
  const entry = createElement((library as any).type, {
    ...props, key: MAIN_MENU_ENTRY_KEY, route, active: 'if-within-route', routeState: undefined, label, icon: entryIcon(),
  });
  const nextLists = lists.slice();
  nextLists[at] = [...items.slice(0, index + 1), entry, ...items.slice(index + 1)];
  const tree = Array.isArray(children) ? cloneElement(out, undefined, ...nextLists) : cloneElement(out, undefined, nextLists[at]);
  return { tree, inserted: true, reason: 'entry_rendered' };
}

type Patch = { fiber: any; original: (...a: any[]) => any; wrapped: (...a: any[]) => any; host: Element };

export function applySteamMainMenuEntry(route: string, label: string, win: any = globalThis): () => void {
  let stopped = false, patch: Patch | null = null, timer: ReturnType<typeof setTimeout> | undefined, scans = 0;
  reason = 'waiting_for_main_menu';
  const restore = () => {
    if (!patch) return;
    if ((patch.wrapped as any)[HOOK] === render) delete (patch.wrapped as any)[HOOK];
    for (const f of [patch.fiber, patch.fiber?.alternate]) if (f && f.type === patch.wrapped) f.type = patch.original;
    patch = null;
  };
  // The layer calls this instance's render through a hook: a reloaded instance replaces it, a stopped one lets go.
  const render = (out: any) => {
    if (stopped) return out;
    try { const result = withRomdeckEntry(out, route, label); reason = result.reason; return result.tree; }
    catch { reason = 'entry_render_failed'; return out; }
  };
  const install = (found: { fiber: any; host: Element }) => {
    const current = found.fiber.type;
    const mine = ownWrapperIn(current);
    if (mine) { mine[HOOK] = render; patch = { fiber: found.fiber, original: mine[MARK], wrapped: mine, host: found.host }; reason = 'entry_ready'; return; }
    const original = current;
    const wrapped: any = function RomdeckMainMenu(this: any, props: any) {
      const out = original.call(this, props);
      const hook = wrapped[HOOK];
      return typeof hook === 'function' ? hook(out) : out;
    };
    wrapped[MARK] = original; wrapped[HOOK] = render; wrapped[HOOKABLE] = true;
    for (const f of [found.fiber, found.fiber.alternate]) if (f) f.type = wrapped;
    patch = { fiber: found.fiber, original, wrapped, host: found.host };
    reason = 'entry_ready';
  };
  const scan = () => {
    timer = undefined;
    if (stopped || gameRunning()) return;
    try {
      if (!(patch && patch.host.isConnected && chainHas(patch.fiber.type, patch.wrapped))) {
        restore(); scans++;
        let found: { fiber: any; host: Element } | null = null;
        for (const doc of mainMenuDocuments(win)) { found = findMainMenuComponent(doc); if (found) break; }
        if (found) install(found); else reason = 'menu_component_unrecognized';
      }
    } catch { reason = 'scan_failed'; }
    if (!stopped) timer = setTimeout(scan, patch ? RECHECK_MS : Math.min(RECHECK_MS, 2000 * Math.max(1, scans)));
  };
  const soon = (delay = 300) => { if (stopped) return; if (timer !== undefined) clearTimeout(timer); timer = setTimeout(scan, delay); };
  let unregisterPopup: (() => void) | null = null, unregisterGame: (() => void) | null = null;
  try {
    const handle = popupManager({ win })?.AddPopupCreatedCallback?.((popup: any) => {
      try { if (/^MainMenu/i.test(String(popup?.GetName?.() ?? popup?.m_strName ?? ''))) soon(); } catch {}
    });
    unregisterPopup = () => { try { handle?.Unregister?.(); } catch {} };
  } catch {}
  try {
    // In game: no timer at all; back in Steam: one immediate check.
    const sub = steamClient({ win })?.GameSessions?.RegisterForAppLifetimeNotifications?.((note: any) => {
      if (note?.bRunning) { if (timer !== undefined) clearTimeout(timer); timer = undefined; } else soon(1000);
    });
    unregisterGame = () => { try { sub?.unregister?.(); } catch {} };
  } catch {}
  soon(0);
  return () => {
    stopped = true;
    if (timer !== undefined) clearTimeout(timer);
    unregisterPopup?.(); unregisterGame?.(); restore(); reason = 'disabled';
  };
}

/** Put back Steam's own menu component when an earlier ROMDeck instance (reloaded without
 *  onDismount) left its wrapper installed. Returns whether one was found. */
export function removeStaleEntry(win: any = globalThis): boolean {
  let removed = false;
  try {
    for (const doc of mainMenuDocuments(win)) {
      const found = findMainMenuComponent(doc);
      if (!found) continue;
      // a layer buried under another plugin's cannot be taken out: its hook goes, so it lets the menu through
      for (let link = found.fiber.type, depth = 0; link && depth < 4096; depth++) {
        if (link[MARK] && link[HOOK]) { delete link[HOOK]; removed = true; }
        const mark = Object.keys(link).find((key) => /MainMenuOriginal$/.test(key));
        link = mark ? link[mark] : null;
      }
      for (const f of [found.fiber, found.fiber.alternate]) {
        const original = f?.type?.[MARK];
        if (original) { f.type = original; removed = true; }
      }
    }
  } catch { /* Steam's structure changed: nothing to restore */ }
  return removed;
}

let stopEntry: (() => void) | null = null;
/** One entry per plugin instance: enabled from Settings and at load, removed on dismount. Charter 3.5 § 9 (20/12/2026): named
 *  by its place, « Consoles », never by the product (it was « ROMDeck Store »). */
export function setMainMenuEntry(enabled: boolean, route = '/romdeck', label = 'Consoles') {
  if (enabled && !stopEntry) stopEntry = applySteamMainMenuEntry(route, label);
  if (!enabled && stopEntry) { stopEntry(); stopEntry = null; }
  if (!enabled) removeStaleEntry();
}
