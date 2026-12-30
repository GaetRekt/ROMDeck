import type { CSSProperties } from 'react';
import { language, t } from './i18n';

/** A source's name as a player reads it (24/12/2026: « Download Game PS » on a French console read as an English order): a
 *  catalogue prefix (« ROM · ») goes, a site named after the console it serves (« Download Game PS », « … Nintendo ») keeps
 *  only its name (the console is already on the sheet). The name itself is never translated. */
export function sourceName(label: unknown): string {
  let name = String(label || '').replace(/\s+/g, ' ').trim().replace(/^ROM\s*·\s*/i, '');
  const site = /^(Download\s+Game)\b/i.exec(name);
  if (site) name = 'Download Game';
  return name;
}

/** « chez Download Game » / « from Download Game »: where a version comes from, in a sentence. */
export function fromSource(label: unknown): string {
  const name = sourceName(label);
  return name ? t('chez {name}', { name }) : t('source non déclarée');
}

// Distinguishing line under a Store card title. GameSourceHub may give several cards
// the same public title (regional releases, Virtual Console, renamed sequels): with a
// controller there is no hover, so the hint must be visible text. It only shows data
// the provider sent (regions, tags, original name); nothing is guessed or renamed.

export type CardVariantSource = {
  id: string; title: string; raw_title?: string; regions?: string[]; title_tags?: string[];
  source_title?: string;
};

const REGION_LABELS: Record<string, string> = {
  Europe: 'Europe', USA: 'USA', Japan: 'Japon', World: 'Monde', Asia: 'Asie', Korea: 'Corée',
  China: 'Chine', France: 'France', Germany: 'Allemagne', Spain: 'Espagne', Italy: 'Italie',
  Brazil: 'Brésil', Australia: 'Australie', Canada: 'Canada', Netherlands: 'Pays-Bas',
  Sweden: 'Suède', Taiwan: 'Taïwan', 'Hong Kong': 'Hong Kong', UK: 'Royaume-Uni',
};

const MAX_REGIONS = 3;
const MAX_TEXT = 56; // two lines at 13px in a 180px card

// Lot 8: letters of every script count (Japanese titles were all reduced to the same key).
export function normalizeTitle(value: string): string {
  return value.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').normalize('NFC')
    .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

function bounded(value: string): string {
  const text = value.replace(/\s+/g, ' ').trim();
  return text.length > MAX_TEXT ? `${text.slice(0, MAX_TEXT - 1)}…` : text;
}

export function regionLabel(regions: string[] | undefined): string {
  const unique = Array.from(new Set((regions || []).map(region => region.trim()).filter(Boolean)));
  if (!unique.length) return '';
  const shown = unique.slice(0, MAX_REGIONS).map(region => REGION_LABELS[region] ? t(REGION_LABELS[region]) : region);
  return unique.length > MAX_REGIONS ? `${shown.join(', ')} +${unique.length - MAX_REGIONS}` : shown.join(', ');
}

/** Hint per card id; the original name is added only when the title is ambiguous on this page. */
export function cardVariantHints(cards: CardVariantSource[]): Record<string, string> {
  const counts = new Map<string, number>();
  for (const card of cards) {
    const key = normalizeTitle(card.title || '');
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  const hints: Record<string, string> = {};
  for (const card of cards) {
    const parts: string[] = [];
    const regions = regionLabel(card.regions);
    if (regions) parts.push(regions);
    const tags = (card.title_tags || []).map(tag => tag.trim()).filter(Boolean).slice(0, 3);
    if (tags.length) parts.push(tags.join(', '));
    const duplicated = (counts.get(normalizeTitle(card.title || '')) || 0) > 1;
    // Prefer the provider's DAT name (GSH 0.1.303 sourceTitle); fall back to the raw
    // name only when no tag already explains the difference.
    const source = (card.source_title || '').trim();
    const raw = (card.raw_title || '').trim();
    const original = source || (tags.length ? '' : raw);
    if (duplicated && original && normalizeTitle(original) !== normalizeTitle(card.title || '')) parts.push(original);
    if (parts.length) hints[card.id] = bounded(parts.join(' · '));
  }
  return hints;
}

const MONTHS_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
  'September', 'October', 'November', 'December'];
const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
  'septembre', 'octobre', 'novembre', 'décembre'];

/**
 * Release date for a Store sheet. IGDB stores a year-only date as 31 December at
 * 00:00 UTC; showing that day would invent precision, so only the year is shown
 * then. Unparseable values are returned as sent rather than hidden.
 */
export function formatReleaseDate(value: string | undefined, year?: number | string | null): string {
  const text = String(value || '').trim();
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?(Z|[+-]00:?00)?)?$/.exec(text);
  if (!match) return text || (year ? String(year) : '');
  const [, y, m, d, hh = '00', mm = '00', ss = '00'] = match;
  const month = Number(m), day = Number(d);
  if (month < 1 || month > 12 || day < 1 || day > 31) return text;
  const midnight = hh === '00' && mm === '00' && ss === '00';
  if (midnight && month === 12 && day === 31) return y;
  if (language() !== 'fr') return `${MONTHS_EN[month - 1]} ${day}, ${y}`;
  return `${day === 1 ? '1er' : day} ${MONTHS[month - 1]} ${y}`;
}

/** Visual pass, 25/11/2026: a square or wide cover (DS, PlayStation, Nintendo 64) left dark bands in the
 *  3:4 frame. The frame shows the same picture blurred behind it, so every card has the same shape without
 *  cropping the cover. Same address as the cover: no extra request. Quotes, backslashes and line breaks are
 *  dropped, so the address cannot leave the CSS string. */
export function coverBackdrop(url?: string | null, cropSystem?: string | null): CSSProperties | undefined {
  const clean = String(url || '').replace(/["\\\n\r]/g, '');
  if (!/^(https?:|data:image\/)/i.test(clean)) return undefined;
  const ratio = MEDIAN_BOX_RATIO[String(cropSystem || '')];
  return { '--romdeck-cover': `url("${clean}")`, ...(ratio ? { '--romdeck-cover-ratio': String(ratio) } : {}) } as CSSProperties;
}

/** 20/12/2026: libretro box art of one console comes in one format, give or take a few pixels; the card crops it
 *  to that console's median format (width / height), so a row of games keeps covers of the same size. Medians measured on
 *  40 boxes per console of the libretro-thumbnails repositories (20/12/2026). Consoles whose boxes differ by region
 *  (Super Nintendo, Game Boy, Game Boy Advance, Game Gear, Saturn, Mega-CD) are not cropped: the whole box shows. */
export const MEDIAN_BOX_RATIO: Record<string, number> = {
  nes: 0.731, n64: 1.365, nds: 1.115, genesis: 0.71, sms: 0.706, psx: 1, ps2: 0.715, psp: 0.582,
  gc: 0.715, wii: 0.714, dreamcast: 1, pcengine: 1, atari2600: 0.732,
};

/** « 130009 » → « 130 009 » (French) or « 130,009 » (English). */
export function formatCount(value: number): string {
  return new Intl.NumberFormat(language() === 'en' ? 'en-US' : 'fr-FR').format(Number(value) || 0);
}
