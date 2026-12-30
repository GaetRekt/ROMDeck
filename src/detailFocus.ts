import { useEffect, type RefObject } from 'react';
import { focusControllerElement } from './controllerNavigation';

const ENABLED = 'button:not(:disabled):not([aria-disabled="true"]),[role="button"]:not([aria-disabled="true"])';

/** aimed: where the page last tried to put the focus; placed: where it was seen to land. */
export type DetailFocusState<T> = { aimed: T | null; placed: T | null; stopped: boolean };

/** One try of the page (pure, tested under Node). Cross-review 25/11/2026: once the focus was seen on the page's
 *  control, any other focus is the player's own move (back to the side column within the 1.4 s, or to another control):
 *  it is not taken back. A try that did not land yet (page not drawn, C1) is made again. */
export function detailFocusStep<T>(state: DetailFocusState<T>, focused: T | null, inside: boolean, target: T): 'focus' | 'keep' {
  if (state.stopped) return 'keep';
  if (state.aimed && focused === state.aimed) state.placed = state.aimed;
  if (state.placed && focused !== state.placed) { state.stopped = true; return 'keep'; }
  if (inside && !state.placed) return 'keep';
  if (focused === target) return 'keep';
  state.aimed = target;
  return 'focus';
}

/** 24/11/2026 (test console): A on « Voir la fiche » left the focus in the left menu — two frames were not
 *  enough for the page to be drawn. The page takes the focus over a second, on « Configurer et jouer » once it is enabled,
 *  else on its first action; never away from a control the player already moved to, inside the page or out of it. */
export function useDetailFocus(detailId: string, gameDetailRef: RefObject<HTMLElement | null>) {
  useEffect(() => {
    if (!detailId) return;
    const state: DetailFocusState<HTMLElement> = { aimed: null, placed: null, stopped: false };
    const timers = [0, 120, 350, 800, 1400].map(delay => window.setTimeout(() => {
      const detail = gameDetailRef.current; if (!detail) return;
      const target = detail.querySelector<HTMLElement>('.romdeck-play-action:not(:disabled):not([aria-disabled="true"])')
        || detail.querySelector<HTMLElement>(ENABLED);
      if (!target) return;
      // the page is drawn in Steam's main window: its own document, not this context's
      const focused = detail.ownerDocument.querySelector<HTMLElement>('.gpfocus');
      if (detailFocusStep(state, focused, !!focused && detail.contains(focused), target) === 'focus') focusControllerElement(target);
      if (!state.stopped) revealDetailTop(detail, target);
    }, delay));
    return () => timers.forEach(timer => window.clearTimeout(timer));
  }, [detailId]);
}

/** Visual check 25/12/2026: bringing the play button into view scrolled the page 175 px too far, so the title and the
 *  cover started behind Steam's top bar. While the focus is still the page's own (the player has not moved), the page
 *  goes back to its top; only if that would hide the focused control is it brought back into view. */
export function revealDetailTop(detail: HTMLElement, target: HTMLElement) {
  const root = detail.closest<HTMLElement>('.romdeck-root'); if (!root) return;
  const focused = detail.ownerDocument.querySelector<HTMLElement>('.gpfocus');
  if (focused && focused !== target && !target.contains(focused) && !focused.contains(target)) return;
  try {
    if (root.scrollTop > 0) root.scrollTop = 0;
    const box = target.getBoundingClientRect(), view = root.getBoundingClientRect();
    if (box.bottom > view.bottom) target.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  } catch {}
}
