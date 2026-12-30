// Jaquettes au format du boîtier de la console (29/11/2026: the console must be
// recognisable on its games' covers; test console with ROMDeck alpha.411: the DS image was
// 528 × 476 in a 2:3 capsule, the N64 one had nothing saying Nintendo 64, the page background was 940 × 529 stretched to
// 1920 × 1080). Pure part, tested under Node: the console's band, where each image goes, and the signature that makes the games
// already in Steam get the new image once. No brand logo is drawn: the band carries the console's name as text.

export const BOX_VERSION = 'box1';
export const COVER_SIZE = { width: 600, height: 900 };
export const HERO_SIZE = { width: 1920, height: 620 };
const BAND_RATIO = 0.09;

export type BoxStyle = { band: string; text: string };
const DEFAULT_STYLE: BoxStyle = { band: '#2b3540', text: '#e6eef4' };
// Colour of the band at the top of each console's boxes (descriptive colours, no artwork copied).
const STYLES: Record<string, BoxStyle> = {
  switch: { band: '#e60012', text: '#ffffff' },
  nds: { band: '#ececec', text: '#222222' }, '3ds': { band: '#ececec', text: '#c4161c' },
  n64: { band: '#141414', text: '#ffffff' }, gc: { band: '#1c1c1c', text: '#ffffff' },
  wii: { band: '#f2f2f2', text: '#1a8fd1' }, wiiu: { band: '#f2f2f2', text: '#009ac7' }, primehack: { band: '#f2f2f2', text: '#1a8fd1' },
  nes: { band: '#4a4a4a', text: '#ffffff' }, fds: { band: '#4a4a4a', text: '#ffffff' }, snes: { band: '#55508a', text: '#ffffff' },
  gb: { band: '#5f6a63', text: '#ffffff' }, gbc: { band: '#5c3f8f', text: '#ffffff' }, gba: { band: '#3f3f9a', text: '#ffffff' },
  virtualboy: { band: '#8b0000', text: '#ffffff' },
  psx: { band: '#111111', text: '#ffffff' }, ps2: { band: '#0a2f7a', text: '#ffffff' }, ps3: { band: '#111111', text: '#ffffff' },
  psp: { band: '#111111', text: '#ffffff' }, psvita: { band: '#1d5fbf', text: '#ffffff' },
  genesis: { band: '#111111', text: '#ffffff' }, sms: { band: '#f2f2f2', text: '#c8102e' }, gg: { band: '#111111', text: '#ffffff' },
  segacd: { band: '#111111', text: '#ffffff' }, sega32x: { band: '#111111', text: '#ffffff' }, saturn: { band: '#1f2a6b', text: '#ffffff' },
  dreamcast: { band: '#f3f3f3', text: '#e85b0f' },
  xbox: { band: '#107c10', text: '#ffffff' }, xbox360: { band: '#5dc21e', text: '#ffffff' },
  pcengine: { band: '#f2f2f2', text: '#222222' }, pcenginecd: { band: '#f2f2f2', text: '#222222' },
  neogeo: { band: '#111111', text: '#d4af37' }, neogeocd: { band: '#111111', text: '#d4af37' },
  atari2600: { band: '#5a3a1e', text: '#ffffff' }, atarilynx: { band: '#111111', text: '#ffffff' }, atarijaguar: { band: '#b01e23', text: '#ffffff' },
};

export function boxStyle(system: string): BoxStyle {
  return STYLES[String(system || '').toLowerCase()] || DEFAULT_STYLE;
}

export type Rect = { x: number; y: number; w: number; h: number };
const round = (r: Rect): Rect => ({ x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.w), h: Math.round(r.h) });

/** The whole image inside the area, centred, never cropped. */
export function containRect(iw: number, ih: number, area: Rect): Rect {
  if (!(iw > 0 && ih > 0)) return round(area);
  const scale = Math.min(area.w / iw, area.h / ih), w = iw * scale, h = ih * scale;
  return round({ x: area.x + (area.w - w) / 2, y: area.y + (area.h - h) / 2, w, h });
}

/** The image covering the whole area (cropped), for the blurred background. */
export function coverRect(iw: number, ih: number, area: Rect): Rect {
  if (!(iw > 0 && ih > 0)) return round(area);
  const scale = Math.max(area.w / iw, area.h / ih), w = iw * scale, h = ih * scale;
  return round({ x: area.x + (area.w - w) / 2, y: area.y + (area.h - h) / 2, w, h });
}

export type BoxPlan = { width: number; height: number; band: Rect; background: Rect; image: Rect };
/** 600 × 900 capsule: the console's band at the top, the whole image under it on a blurred copy of itself. */
export function coverPlan(iw: number, ih: number): BoxPlan {
  const { width, height } = COVER_SIZE, bandHeight = Math.round(height * BAND_RATIO);
  const below: Rect = { x: 0, y: bandHeight, w: width, h: height - bandHeight };
  return { width, height, band: { x: 0, y: 0, w: width, h: bandHeight }, background: coverRect(iw, ih, below), image: containRect(iw, ih, below) };
}

/** 1920 × 620 page background: a blurred copy across the width, the sharp image in the middle. */
export function heroPlan(iw: number, ih: number): BoxPlan {
  const { width, height } = HERO_SIZE, all: Rect = { x: 0, y: 0, w: width, h: height };
  return { width, height, band: { x: 0, y: 0, w: 0, h: 0 }, background: coverRect(iw, ih, all), image: containRect(iw, ih, all) };
}

/** Console debate on the test console, 12/12/2026 (DIR-02) and the 13/12 follow-up: the images exported to Steam are the game's own
 *  art, without box nor console band, so the console's home shelf shows clean art. The box stays a player's choice, for the
 *  portrait capsule only. The page background is always fitted (the whole image on a blurred copy of itself, no band, never
 *  stretched); logo and header stay as GameSourceHub gives them. */
export function composedRole(kind: string, boxArt: boolean): boolean {
  return kind === 'hero' || (boxArt && kind === 'cover');
}

/** 920 × 430 landscape capsule (Steam's header, twice its 460 × 215), made from the cover when GameSourceHub has none. */
export const HEADER_SIZE = { width: 920, height: 430 };
export function headerPlan(iw: number, ih: number): BoxPlan {
  const { width, height } = HEADER_SIZE, all: Rect = { x: 0, y: 0, w: width, h: height };
  return { width, height, band: { x: 0, y: 0, w: 0, h: 0 }, background: coverRect(iw, ih, all), image: containRect(iw, ih, all) };
}

/** Size of each role ROMDeck fills by itself when GameSourceHub has no image for it (DIR-02: every managed game gets a
 *  capsule, a landscape capsule and a background). The logo is never invented. */
export const GENERATED_ROLES: Record<string, { width: number; height: number }> = { cover: COVER_SIZE, hero: HERO_SIZE, header: HEADER_SIZE };

/** Mark remembered for an image ROMDeck generated: looked at again after the same week as an absence, and never mistaken for
 *  an image another tool put there. */
export const GENERATED_MARK = 'gen:';
export function isAbsentMark(value: string): boolean {
  return value.startsWith('none:') || value.startsWith(GENERATED_MARK);
}

// Short system names for a generated tile (console charter, formats P3-11: short name when space is short). Plain text only.
const SHORT_NAMES: Record<string, string> = {
  nes: 'NES', fds: 'Famicom Disk System', snes: 'SNES', n64: 'N64', gc: 'GameCube', wii: 'Wii', wiiu: 'Wii U', switch: 'Switch',
  gb: 'Game Boy', gbc: 'Game Boy Color', gba: 'GBA', nds: 'DS', '3ds': '3DS', virtualboy: 'Virtual Boy',
  psx: 'PS1', ps2: 'PS2', ps3: 'PS3', psp: 'PSP', psvita: 'PS Vita', ps4: 'PS4', ps5: 'PS5', switch2: 'Switch 2', xboxone: 'Xbox One',
  genesis: 'Mega Drive', sms: 'Master System', gg: 'Game Gear', segacd: 'Mega-CD', sega32x: '32X', saturn: 'Saturn', dreamcast: 'Dreamcast',
  pcengine: 'PC Engine', pcenginecd: 'PC Engine CD', neogeo: 'Neo Geo', neogeocd: 'Neo Geo CD',
  atari2600: 'Atari 2600', atarilynx: 'Lynx', atarijaguar: 'Jaguar', xbox: 'Xbox', xbox360: 'Xbox 360',
  pet: 'Commodore PET', c64: 'C64', amiga: 'Amiga', zmachine: 'Z-machine',
};

export function shortSystemName(system: string, label = ''): string {
  const known = SHORT_NAMES[String(system || '').toLowerCase()];
  if (known) return known;
  const text = String(label || system || '').trim();
  return text.length > 18 ? `${text.slice(0, 17).trimEnd()}…` : text;
}

// Visual check 25/12/2026: the 64 px cover of a home card cut every name after two letters (« Me… », « ami… »). It gets a
// label of four characters at most, never an ellipsis.
const TINY_NAMES: Record<string, string> = {
  fds: 'FDS', gc: 'GC', wiiu: 'WiiU', switch: 'NSW', switch2: 'NSW2', gb: 'GB', gbc: 'GBC', nds: 'DS', virtualboy: 'VB',
  psvita: 'Vita', xboxone: 'XB1', xbox360: 'X360', genesis: 'MD', sms: 'SMS', gg: 'GG', segacd: 'MCD', saturn: 'SAT',
  dreamcast: 'DC', pcengine: 'PCE', pcenginecd: 'PCE', neogeo: 'NEO', neogeocd: 'NGCD', atari2600: '2600', atarilynx: 'LYNX',
  atarijaguar: 'JAG', amiga: 'AMI', c64: 'C64', pet: 'PET', zmachine: 'Z', fbneo: 'FBN', arcade: 'ARC', mame: 'MAME',
  satellaview: 'BS', sufamiturbo: 'ST', apple2: 'AII', msx: 'MSX', dos: 'DOS', scummvm: 'SCUM',
};

export function tinySystemName(system: string): string {
  const id = String(system || '').toLowerCase().trim();
  if (!id) return '';
  const short = SHORT_NAMES[id];
  return TINY_NAMES[id] || (short && short.length <= 4 ? short : id.replace(/[^a-z0-9]/g, '').slice(0, 3).toUpperCase());
}

/** The title on at most `maxLines` lines of `maxChars`, cut on spaces; the last line ends with « … » when the rest does not fit. */
export function wrapTitle(title: string, maxChars: number, maxLines: number): string[] {
  const words = String(title || '').replace(/\s+/g, ' ').trim().split(' ').filter(Boolean);
  const lines: string[] = [];
  let line = '', index = 0;
  for (; index < words.length; index += 1) {
    const word = words[index].length > maxChars ? `${words[index].slice(0, maxChars - 1)}…` : words[index];
    const next = line ? `${line} ${word}` : word;
    if (next.length <= maxChars) { line = next; continue; }
    if (lines.length === maxLines - 1) break;
    lines.push(line);
    line = word;
  }
  if (line) lines.push(line);
  if (index < words.length && lines.length) {
    const last = lines.length - 1, text = lines[last];
    lines[last] = `${text.length >= maxChars ? text.slice(0, maxChars - 1) : text}…`;
  }
  return lines;
}

/** Field report of 30/12/2026: whether a generated tile carries the game's name. Not the page background: Steam writes
 *  the name over it itself when there is no logo, and both overlapped. */
export function heroTitle(kind: string): boolean {
  return kind !== 'hero';
}

/** A background generated before this date had the game's name drawn on it: made again once. */
export const GENERATED_HERO_EPOCH_MS = Date.UTC(2026, 11, 30, 12);

/** The largest font size, from ``start`` down to 12 px, at which every line fits ``width`` (``measure`` gives a line's
 *  width at a size). Long names were squeezed or cut instead. */
export function fittedTitle(lines: readonly string[], start: number, width: number, measure: (text: string, px: number) => number): number {
  let size = Math.max(12, Math.round(start));
  while (size > 12 && lines.some((line) => measure(line, size) > width)) size -= 2;
  return size;
}

/** Kept for older callers: generated tiles have no hue any more (design review, 20/12/2026, ink and mint for every
 *  console). Always 0. */
export function tileHue(_system: string): number {
  return 0;
}

/** The common fallback card's ground (« carte-repli.md »): ink with a touch of mint, the same for every console, as the
 *  stops of a 165° gradient. Theme colours are not readable from a canvas: the charter's values are used. */
export const FALLBACK_GROUND: readonly [number, string][] = [[0, '#183030'], [0.55, '#0e1a1d'], [1, '#070c11']];
export const FALLBACK_MINT = '#74efd1', FALLBACK_TEXT = '#eaf2f5';

/** What ROMDeck remembers for an image it put in Steam: GameSourceHub's key, plus the composition when it composed it. */
export function artworkSignature(assetKey: string, composed: boolean): string {
  return composed ? `${assetKey}|${BOX_VERSION}` : assetKey;
}

/** The key sent to the backend: the remembered one only when it was made the way it would be now (else the image comes again). */
export function knownAssetKey(signed: string, composed: boolean): string {
  if (!signed || isAbsentMark(signed)) return '';
  const [key, made = ''] = signed.split('|');
  return made === (composed ? BOX_VERSION : '') ? key : '';
}
