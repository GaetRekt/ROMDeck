// Steam-language labels. French is the source text and the lookup key; English
// covers every other Steam language. A missing English entry falls back to French
// (tests/i18n_cases.ts fails the gate when a t('…') literal has no translation).
import { EN, EN_PATTERNS } from './i18n_en';
import { placeWords } from './placeWords';

export type Language = 'fr' | 'en';
let current: Language | null = null;

/** Steam UI language: LocalizationManager first, then the browser language. */
export function steamLanguage(): Language {
  try {
    const g = globalThis as any;
    const locale = String(g.LocalizationManager?.m_rgLocalesToUse?.[0] || g.navigator?.language || 'en').toLowerCase();
    return locale.startsWith('fr') || locale === 'french' ? 'fr' : 'en';
  } catch { return 'en'; }
}

// Audit (07/12/2026): the language was read once, at the first call, so a change in Steam's settings showed
// only after a plugin reload. It is read again at most every LANGUAGE_REREAD_MS (a property read), and at once when the
// page or the panel opens (refreshLanguage). setLanguage() forces one (tests) until setLanguage(null).
export const LANGUAGE_REREAD_MS = 2000;
let forced: Language | null = null;
let readAt = 0;

export function language(): Language {
  if (forced) return forced;
  const now = Date.now();
  if (!current || now - readAt >= LANGUAGE_REREAD_MS || now < readAt) { current = steamLanguage(); readAt = now; }
  return current;
}
export function setLanguage(value: Language | null) { forced = value; current = null; readAt = 0; }
/** Read Steam's language again now: the page and the Quick Access panel call it when they open. */
export function refreshLanguage(): Language { current = null; return language(); }
/** What the console's shared files (src/ui, src/surface) read: the same language, their own two texts side by side. */
export const french = steamLanguage() === 'fr';
export const locale = french ? 'fr-FR' : 'en-US';
export const tr = (fr: string, en: string): string => (language() === 'fr' ? fr : en);

function fill(text: string, vars?: Record<string, unknown>): string {
  return vars ? text.replace(/\{(\w+)\}/g, (match, key) => key in vars ? String(vars[key] ?? '') : match) : text;
}

/** Translate a French source label; `{name}` placeholders are filled from vars. */
export function t(french: string, vars?: Record<string, unknown>): string {
  const lang = language();
  return placeWords(fill(lang === 'fr' ? french : (EN[french] ?? french), vars), lang);
}

/** The text as written, product names kept: only for « À propos » and « Détails techniques » (charter 3.5 § 9). */
export function tTech(french: string, vars?: Record<string, unknown>): string {
  return fill(language() === 'fr' ? french : (EN[french] ?? french), vars);
}

const PATTERNS: [RegExp, string][] = [...EN_PATTERNS];
/** Register dynamic French messages (from the backend or a peer) to translate at display. */
/** 21/11/2026 (test console): « 7 jeu(x) », « 1 version(s) » read badly. French singular for 0 and 1. */
export function tn(count: number, one: string, many: string, vars?: Record<string, unknown>): string {
  const n = Number(count) || 0;
  return t(Math.abs(n) > 1 ? many : one, { ...(vars || {}), n });
}
export function registerPatterns(rows: [RegExp, string][]) { PATTERNS.push(...rows); }

/** Translate a complete message produced elsewhere (backend, peer): exact entry, then patterns.
 *  Values captured by a pattern are translated too (a message nested in another). */
export function tx(text: unknown, depth = 0): string {
  const lang = language();
  return depth ? txRaw(text, depth) : placeWords(txRaw(text, depth), lang);
}

function txRaw(text: unknown, depth: number): string {
  const value = String(text ?? '');
  if (language() === 'fr' || !value) return value;
  if (EN[value]) return EN[value];
  const core = value.trim();
  if (core !== value && EN[core]) return value.replace(core, EN[core]);
  // Lot 15 (test machine, 19/11/2026): « · Réinstaller depuis une release… » stayed French in the
  // game page diagnostic: a separator glued to a backend message hid it from the dictionary.
  const glued = /^([·•—–:|,;]\s*)(.+)$/s.exec(core);
  if (glued && depth < 2) {
    const inner = tx(glued[2], depth + 1);
    if (inner !== glued[2]) return value.replace(core, glued[1] + inner);
  }
  for (const [pattern, english] of PATTERNS) {
    const match = pattern.exec(core);
    if (match) return english.replace(/\$(\d)/g, (_, index) => depth < 2 ? tx(match[Number(index)] ?? '', depth + 1) : match[Number(index)] ?? '');
  }
  return value;
}

const translated = new WeakMap<Text, string>();
const FRENCH_HINT = /[àâçéèêëîïôûùüœ’]|\b(le|la|les|des|du|une|aucun|aucune|pour|avec|sans|dans|est|non|fichier|jeu|jeux)\b/i;

function translateNode(node: Text) {
  // 30/12/2026: in English the page's own stylesheet was read as a message (its comments quote French words): « .a :is(.b) »
  // lost its space, and every rule written that way stopped applying.
  if (node.parentNode?.nodeName === 'STYLE') return;
  const value = node.nodeValue || '';
  // An exact dictionary entry is translated even without an accent or hint word
  // (« Profil de lancement » stayed French on the test machine, 16/11/2026).
  if (translated.get(node) === value || (!FRENCH_HINT.test(value) && !EN[value.trim()])) return;
  const english = tx(value);
  translated.set(node, english);
  if (english !== value) node.nodeValue = english;
}

function translateSubtree(root: Node) {
  if (root.nodeType === 3) { translateNode(root as Text); return; }
  const doc = root.ownerDocument || (root as Document);
  const walker = doc.createTreeWalker(root, 4 /* NodeFilter.SHOW_TEXT */);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) translateNode(node as Text);
}

/** Translate backend messages rendered anywhere under root when Steam is not in French.
 *  React renders each {expression} as its own text node, so whole messages match. */
export function observeBackendText(root: HTMLElement | null): () => void {
  if (!root || language() === 'fr') return () => {};
  const view = root.ownerDocument?.defaultView as (Window & typeof globalThis) | null;
  if (!view?.MutationObserver) return () => {};
  let pending = new Set<Node>(), scheduled = 0;
  // Audit P-07: a re-rendered page of 24 cards added each card and its children; every
  // subtree was walked once per added ancestor. Walk only connected roots of the batch.
  const flush = () => {
    scheduled = 0; const nodes = pending; pending = new Set();
    nodes.forEach((node) => {
      if (!node.isConnected) return;
      for (let parent = node.parentNode; parent && parent !== root; parent = parent.parentNode) if (nodes.has(parent)) return;
      translateSubtree(node);
    });
  };
  const observer = new view.MutationObserver((records) => {
    for (const record of records) {
      if (record.type === 'characterData') pending.add(record.target);
      record.addedNodes.forEach((node) => pending.add(node));
    }
    if (!scheduled) scheduled = view.requestAnimationFrame(flush);
  });
  translateSubtree(root);
  observer.observe(root, { subtree: true, childList: true, characterData: true });
  return () => { observer.disconnect(); if (scheduled) view.cancelAnimationFrame(scheduled); };
}
