/** « Is the console's theme on? » — decided here and nowhere else. The page and the panel wear the console's design with
 *  its theme, and Steam's own components (so any other CSS Loader theme too) without it; in doubt, Steam's.
 *
 *  Colours cannot tell: a plugin of the console puts the --cx-* colours on Steam's windows by itself (the `cx-look` tag of
 *  ui/console.tsx), theme or not. The sizes and spaces of a page are the theme's alone (its nova-tokens.css): both of
 *  THEME_MARKS on the root of Steam's main window say that it is on.
 *  CSS Loader adds and removes <style> elements in the head: that is watched while someone listens, nothing is polled.
 *  No import: node runs this file as it is. */
export const THEME_MARKS = ['--cx-fs-body', '--cx-space-l'] as const;

/** True when Steam's window carries the theme; false for any doubt (no window, a mark missing, an error). */
export function themeOn(doc: Document | null | undefined): boolean {
  try {
    const style = doc?.defaultView?.getComputedStyle(doc.documentElement);
    return !!style && THEME_MARKS.every((mark) => style.getPropertyValue(mark).trim() !== '');
  } catch { return false; }
}

/** One answer for the whole plugin, followed live: `read()` now, `subscribe()` told each time it changes. */
export class ThemeWatch {
  document: () => Document | null | undefined;
  listeners = new Set<() => void>();
  now = false;
  stop: (() => void) | null = null;
  constructor(document: () => Document | null | undefined) { this.document = document; }
  find = (): Document | null => { try { return this.document() || null; } catch { return null; } };
  read = (): boolean => (this.stop ? this.now : themeOn(this.find()));
  check = (): void => {
    const next = themeOn(this.find());
    if (next === this.now) return;
    this.now = next;
    for (const listener of Array.from(this.listeners)) { try { listener(); } catch { /* the others are told */ } }
  };
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    // a page that opens reads the window again, whatever was missed since
    if (!this.stop) this.stop = this.watch(); else this.check();
    return () => {
      this.listeners.delete(listener);
      if (!this.listeners.size) { this.stop?.(); this.stop = null; }
    };
  };
  watch(): (() => void) | null {
    const doc = this.find(), view: any = doc?.defaultView;
    this.now = themeOn(doc);
    if (!doc?.head || typeof view?.MutationObserver !== 'function') return null;
    let timer: any = null;
    // a theme is several <style> put or taken away in a row: read once they are all there
    const observer = new view.MutationObserver(() => { if (timer === null) timer = view.setTimeout(() => { timer = null; this.check(); }, 60); });
    observer.observe(doc.head, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['disabled', 'media'] });
    return () => { observer.disconnect(); if (timer !== null) view.clearTimeout(timer); };
  }
}
