import { RefObject, useEffect } from 'react';

/** test console visual pass, 12/12/2026 (test console-VIS-ROMDECK-02, 1500 × 844): only a card's « Voir la fiche » button takes the focus,
 *  and Steam scrolled just far enough to show that button. The cover above it stayed under Steam's header, or off the
 *  screen, and going back up a row did not bring the page back down. When a button inside a card takes the focus, the
 *  whole card is brought into view; `.romdeck-root`'s scroll-padding keeps it clear of Steam's header and legend. */
export const CARD_SELECTOR = '.romdeck-game, .romdeck-resume-card';
/** Steam scrolls to the focused button itself while it handles the press: the card is shown a moment later. */
export const CARD_REVEAL_DELAY_MS = 90;

export function cardOf(target: EventTarget | null, root: HTMLElement): HTMLElement | null {
  const card = (target as HTMLElement | null)?.closest?.(CARD_SELECTOR) as HTMLElement | null;
  return card && root.contains(card) ? card : null;
}

export function useCardReveal(rootRef: RefObject<HTMLElement | null>) {
  useEffect(() => {
    const root = rootRef.current, win = root?.ownerDocument.defaultView;
    if (!root || !win) return;
    let timer = 0;
    const onFocus = (event: FocusEvent) => {
      const card = cardOf(event.target, root);
      if (!card) return;
      win.clearTimeout(timer);
      timer = win.setTimeout(() => { try { if (card.isConnected) card.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch {} }, CARD_REVEAL_DELAY_MS);
    };
    root.addEventListener('focusin', onFocus);
    return () => { win.clearTimeout(timer); root.removeEventListener('focusin', onFocus); };
  }, []);
}
