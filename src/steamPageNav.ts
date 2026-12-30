import { useEffect, type RefObject } from 'react';
import { getGamepadNavigationTrees } from '@decky/ui';
import { takeNavFocus } from './controllerNavigation';

const DIR_UP = 9, DIR_DOWN = 10;
/** Farthest gap, in pixels, between the block and the Steam control it hands the focus to (GameDeck uses the same). */
const NEAR = 360;

export type Box = { top: number; bottom: number; left: number; right: number };
export type NavPlan = { kind: 'enter' } | { kind: 'leave'; index: number } | null;

/** Steam's row drawn right above (dir -1) or right below (dir 1) the block: the leaves nearest to it, within NEAR. */
function nearestRow(block: Box, leaves: Box[], dir: number): number[] {
  const gaps = leaves.map(box => dir < 0 ? block.top - box.bottom : box.top - block.bottom);
  const near = gaps.map((gap, index) => ({ gap, index })).filter(item => item.gap >= -4 && item.gap <= NEAR);
  if (!near.length) return [];
  const best = Math.min(...near.map(item => item.gap));
  return near.filter(item => item.gap <= best + 24).map(item => item.index);
}

/** One controller press on Steam's game page (pure, tested under Node). The ROMDeck block is drawn by a portal after
 *  Steam's Play row, outside the place Steam's navigation gives it: Play ↓ the block ↓ Steam's tabs, and back up, are
 *  resolved from what is drawn. Up from the block goes to the leftmost control of the row above (Steam's Play), Down to
 *  the control of the row below nearest to the one left. Nothing near: Steam keeps the press. */
export function steamPageNavPlan(button: number, origin: Box, inBlock: boolean, block: Box, leaves: Box[], selected: boolean[] = []): NavPlan {
  if (button !== DIR_UP && button !== DIR_DOWN) return null;
  const dir = button === DIR_DOWN ? 1 : -1;
  if (inBlock) {
    const row = nearestRow(block, leaves, dir);
    if (!row.length) return null;
    // Down onto Steam's tabs: the open one, as Steam does, not the nearest (it would switch the tab).
    const open = dir > 0 ? row.find(index => selected[index]) : undefined;
    if (open !== undefined) return { kind: 'leave', index: open };
    const centre = (origin.left + origin.right) / 2;
    const score = (index: number) => dir < 0 ? leaves[index].left : Math.abs((leaves[index].left + leaves[index].right) / 2 - centre);
    return { kind: 'leave', index: row.reduce((best, index) => score(index) < score(best) ? index : best) };
  }
  // Steam side: only a control of the row drawn right above (Down) or right below (Up) enters the block.
  const row = nearestRow(block, leaves, -dir);
  const gap = dir > 0 ? block.top - origin.bottom : origin.top - block.bottom;
  if (gap < -4 || gap > NEAR || !row.length) return null;
  const rowGap = Math.min(...row.map(index => dir > 0 ? block.top - leaves[index].bottom : leaves[index].top - block.bottom));
  return gap <= rowGap + 24 ? { kind: 'enter' } : null;
}
/** Entering the block: the action drawn nearest, across, to the control left (Steam's gear, right, gives the last one). */
export function nearestAction(origin: Box, actions: (Box | null)[]): number {
  const centre = (origin.left + origin.right) / 2;
  let best = -1, score = Infinity;
  actions.forEach((item, index) => {
    if (!item) return;
    const distance = Math.max(0, item.left - centre, centre - item.right);
    if (distance < score) { score = distance; best = index; }
  });
  return best;
}
/** Steam's navigation tree has the block after the tabs (the block is drawn by a portal higher up): Down from a tab
 *  with nothing under it took the focus up into the block, and the page jumped up and down (test machine, 27/11/2026, empty
 *  « Activity »). A Down pressed below the block never lands in it. */
export function downFromBelow(button: number, origin: Box, block: Box): boolean {
  return button === DIR_DOWN && origin.top >= block.bottom - 4;
}
// end of the pure part

/** Every element Steam's navigation knows, with its node (one walk per press). */
function navNodes(): Map<Element, any> {
  const out = new Map<Element, any>();
  let trees: any[] = [];
  try { trees = getGamepadNavigationTrees() || []; } catch { return out; }
  const stack = trees.map((tree: any) => tree?.m_Root || tree?.Root).filter(Boolean), seen = new Set<any>();
  while (stack.length && seen.size < 20000) {
    const node = stack.pop(); if (!node || seen.has(node)) continue; seen.add(node);
    const element = node.m_element || node.Element; if (element) out.set(element, node);
    for (const child of node.m_rgChildren || node.Children || []) stack.push(child);
  }
  return out;
}

function box(element: Element): Box | null {
  try { const r = element.getBoundingClientRect(); return r.width > 0 && r.height > 0 ? { top: r.top, bottom: r.bottom, left: r.left, right: r.right } : null; }
  catch { return null; }
}

/** Steam's focusable leaves drawn on the page (containers and panels left out), outside the block. */
function steamLeaves(doc: Document, block: HTMLElement): { element: HTMLElement; box: Box }[] {
  const out: { element: HTMLElement; box: Box }[] = [];
  // test machine, 27/11/2026 (SplitDeck): « STEAM CLOUD: UP TO DATE » under the block is `focusable: false`; counted as the row
  // below, Up from the row Steam really goes to skipped the block. Steam's own non-focusable leaves are left out.
  const nodes = navNodes();
  for (const element of Array.from(doc.querySelectorAll<HTMLElement>('.Focusable'))) {
    if (block.contains(element) || element.querySelector('.Focusable')) continue;
    if (nodes.get(element)?.m_Properties?.focusable === false) continue;
    const found = box(element);
    if (found && found.bottom - found.top < 200) out.push({ element, box: found });
  }
  return out;
}

export function useSteamPageNav(blockRef: RefObject<HTMLElement | null>, ready: boolean) {
  useEffect(() => {
    const block = blockRef.current, doc = block?.ownerDocument;
    if (!ready || !block || !doc) return;
    let below: { at: number; origin: HTMLElement } | null = null;
    const onButton = (evt: any) => {
      const button = Number(evt?.detail?.button ?? -1);
      if (button !== DIR_UP && button !== DIR_DOWN) return;
      const target = (evt?.target as HTMLElement | null)?.closest?.('.Focusable') as HTMLElement | null || doc.querySelector<HTMLElement>('.gpfocus');
      const area = box(block), origin = target && box(target);
      if (!target || !area || !origin) return;
      if (!block.contains(target) && downFromBelow(button, origin, area)) { below = { at: Date.now(), origin: target }; return; }
      const leaves = steamLeaves(doc, block);
      const plan = steamPageNavPlan(button, origin, block.contains(target), area, leaves.map(item => item.box),
        leaves.map(item => item.element.getAttribute('role') === 'tab' && item.element.getAttribute('aria-selected') === 'true'));
      if (!plan) return;
      const actions = Array.from(block.querySelectorAll<HTMLElement>('.romdeck-steam-page-actions button:not(:disabled)'));
      const dest = plan.kind === 'enter' ? actions[nearestAction(origin, actions.map(box))] : leaves[plan.index].element;
      if (!dest || !takeNavFocus(dest)) return;
      try { evt.preventDefault?.(); evt.stopPropagation?.(); evt.stopImmediatePropagation?.(); } catch {}
    };
    // test console, 27/11/2026 (844 px high): with the focus on the actions, Steam scrolled only to them and the facts and the
    // description stayed below the screen, never seen (nothing in them takes the focus). The whole block is shown.
    let timer = 0;
    // Steam moves the focus while it dispatches the press, before this page's listener sees it: the check waits a turn.
    const reveal = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        if (below && Date.now() - below.at < 500) { const back = below.origin; below = null; takeNavFocus(back); return; }
        timer = window.setTimeout(() => { try { block.scrollIntoView({ block: 'nearest' }); } catch {} }, 90);
      }, 0);
    };
    block.addEventListener('focusin', reveal);
    doc.addEventListener('vgp_onbuttondown', onButton, true);
    return () => { window.clearTimeout(timer); block.removeEventListener('focusin', reveal); doc.removeEventListener('vgp_onbuttondown', onButton, true); };
  }, [ready]);
}
