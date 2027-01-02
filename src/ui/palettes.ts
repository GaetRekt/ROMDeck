/* The palettes of the console: the one table every console plugin (ConsoleDeck, MediaDeck, NovaHome, GameDeck) and the
 * console theme draw their colours from. The same file in each of them (src/ui/palettes.ts): a change is made in one and
 * copied to the others. Nothing is imported, no timer, no listener: Node runs this file as it is (the tests, and the
 * theme's build, which reads the table it exports).
 *
 *  - A palette is an option the player chooses (Settings › Appearance of any plugin); the default is Escales (« Waypoints »):
 *    one hue per place — amber at home, Rigel blue in the stores, brick in videos, lichen with friends, heather in the
 *    consoles, chalk in the settings — on a graphite ink barely warm. One colour per screen, several on the console, no glow.
 *  - Four other presets: Veillée (one lamp of amber on a brown ink), Craie (the focus always chalk, the place's hue only marks
 *    where one is), Ardoise (one cold greyed hue), Menthe 2026 (the former identity, without its glow); and Personnalisée,
 *    a hue and an intensity chosen with the D-pad, its contrast guaranteed by construction (a fixed lightness).
 *  - What a plugin draws with: the `--cx-*` custom properties of cxLookVars(look, place), put inline on the root of its
 *    pages (no global CSS), and the one <style id="cx-look"> of each Steam window (cxLookCss) that the plugins' shared
 *    registry keeps (ui/console.tsx).
 *  - The look is stored without a host (`cx.look.v1` for the console, `cx.look.v1.<plugin>` for a plugin set apart):
 *    cxLookClean reads any stored value safely, cxLookMigrate turns the former settings into it once. */

// ---- colour arithmetic (sRGB, OKLab / OKLCH, WCAG) ----------------------------------------------------------------------

type Rgb = [number, number, number];
const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const toLinear = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const toGamma = (c: number) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
/** « #rrggbb » (or « #rgb ») as three channels from 0 to 1; null for anything else. */
export function cxRgb(hex: string): Rgb | null {
  const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(hex || '').trim());
  if (!m) return null;
  const h = m[1].length === 3 ? m[1].split('').map((c) => c + c).join('') : m[1];
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255) as Rgb;
}
export function cxHex(rgb: readonly number[]): string {
  return '#' + rgb.slice(0, 3).map((v) => Math.round(clamp01(v) * 255).toString(16).padStart(2, '0')).join('');
}
/** The relative luminance of WCAG. */
export function cxLuminance(hex: string): number {
  const c = cxRgb(hex);
  if (!c) return 0;
  const [r, g, b] = c.map(toLinear);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
/** The contrast ratio of WCAG between two colours (1 to 21). */
export function cxContrast(a: string, b: string): number {
  const [hi, lo] = [cxLuminance(a), cxLuminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}
/** `fg` laid at `alpha` over `bg`, as one solid colour. */
export function cxOver(fg: string, bg: string, alpha: number): string {
  const f = cxRgb(fg), g = cxRgb(bg);
  if (!f || !g) return fg;
  return cxHex(f.map((v, i) => alpha * v + (1 - alpha) * g[i]));
}
/** sRGB → OKLab (L 0 to 1, a, b). */
export function cxOklab(hex: string): [number, number, number] {
  const c = cxRgb(hex) || [0, 0, 0];
  const [r, g, b] = c.map(toLinear);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}
const labToLinear = (L: number, a: number, b: number): Rgb => {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3,
    s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
};
/** OKLCH → « #rrggbb », the chroma lowered step by step until the colour exists on the screen (its hue and lightness kept). */
export function cxOklch(L: number, C: number, h: number): string {
  for (let c = Math.max(0, C); ; c -= 0.002) {
    const k = Math.max(0, c);
    const lin = labToLinear(L, k * Math.cos((h * Math.PI) / 180), k * Math.sin((h * Math.PI) / 180));
    if (k === 0 || lin.every((v) => v >= -1e-4 && v <= 1 + 1e-4)) return cxHex(lin.map((v) => toGamma(clamp01(v))));
  }
}
/** How far apart two colours are seen (OKLab distance × 100). */
export function cxDeltaE(a: string, b: string): number {
  const x = cxOklab(a), y = cxOklab(b);
  return 100 * Math.hypot(x[0] - y[0], x[1] - y[1], x[2] - y[2]);
}
/** A colour as a person with a colour vision deficiency sees it (Machado 2009, full severity, on linear RGB). */
export const CX_CVD = {
  deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]],
  protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.3039]],
} as const;
export type CxVision = keyof typeof CX_CVD;
export function cxSimulate(hex: string, vision: CxVision): string {
  const c = (cxRgb(hex) || [0, 0, 0]).map(toLinear), M = CX_CVD[vision];
  return cxHex(M.map((row) => toGamma(clamp01(row[0] * c[0] + row[1] * c[1] + row[2] * c[2]))));
}
const rgbaOf = (hex: string, alpha: number) => {
  const c = cxRgb(hex) || [0, 0, 0];
  return `rgba(${c.map((v) => Math.round(v * 255)).join(',')},${alpha})`;
};

// ---- places, inks, hues, presets ------------------------------------------------------------------------------------------

/** Where the player is: each place has its hue in Escales. A plugin's pages are in one place (MediaDeck: media; ConsoleDeck:
 * system; GameDeck: store; NovaHome: home, store, social, system; ROMDeck and Kyty: retro; DeckLink and SplitDeck: social). */
export type CxPlace = 'home' | 'store' | 'media' | 'social' | 'retro' | 'system';
export const CX_PLACES: readonly CxPlace[] = ['home', 'store', 'media', 'social', 'retro', 'system'];
export const CX_PLACE_NAMES: Record<CxPlace, readonly [string, string]> = {
  home: ['Accueil et bibliothèque', 'Home and library'],
  store: ['Découvrir et magasins', 'Discover and stores'],
  media: ['Vidéos et directs', 'Videos & live'],
  social: ['Amis et discussions', 'Friends and chats'],
  retro: ['Consoles', 'Consoles'],
  system: ['Paramètres', 'Settings'],
};
/** The place of a route of Steam's main window (`/library/home`, `/mediadeck/play`…): the page's own place, home else. */
export const CX_ROUTE_PLACES: readonly (readonly [RegExp, CxPlace])[] = [
  [/^\/(store|nova-discover|gamedeck|steamweb)/, 'store'],
  [/^\/(mediadeck|media)(\/|$)/, 'media'],
  [/^\/(novahome\/(friends|chat)|friends|chat|decklink|splitdeck)(\/|$)/, 'social'],
  [/^\/(romdeck|kyty)/, 'retro'],
  [/^\/(settings|consoledeck|novahome\/settings|notifications)(\/|$)/, 'system'],
];
export function cxPlaceOfRoute(path: string): CxPlace {
  const p = String(path || '');
  for (const [re, place] of CX_ROUTE_PLACES) if (re.test(p)) return place;
  return 'home';
}

/** A neutral ground: the ink behind a page, a raised surface (a panel, a bubble), the text and the dimmed text. */
export type CxNeutral = { ink: string; raised: string; text: string; dim: string };
export type CxInkId = 'graphite' | 'veillee' | 'ardoise' | 'noire';
export const CX_INK_IDS: readonly CxInkId[] = ['graphite', 'veillee', 'ardoise', 'noire'];
export const CX_INKS: Record<CxInkId | 'menthe', CxNeutral & { fr: string; en: string }> = {
  graphite: { fr: 'Graphite', en: 'Graphite', ink: '#0d0c0a', raised: '#1b1917', text: '#eeebe4', dim: '#b4b1aa' },
  veillee: { fr: 'Brun', en: 'Brown', ink: '#12100d', raised: '#1f1c18', text: '#f3ece0', dim: '#a6a198' },
  ardoise: { fr: 'Bleuté', en: 'Bluish', ink: '#090d10', raised: '#151a1f', text: '#eaedf1', dim: '#afb5bc' },
  noire: { fr: 'Noir', en: 'Black', ink: '#000000', raised: '#121110', text: '#eeebe4', dim: '#b4b1aa' },
  menthe: { fr: 'Nuit', en: 'Night', ink: '#070c11', raised: '#111820', text: '#eaf2f5', dim: '#a7b3bb' },
};
/** The colours of the states: done, to watch, failed, live (and the text over live). */
export type CxStates = { ok: string; warn: string; error: string; live: string; onLive: string };
const STATES: CxStates = { ok: '#7ccd8e', warn: '#efd369', error: '#ed756e', live: '#d33a3c', onLive: '#ffffff' };

/** A hue of the console, with where it comes from in OKLCH (for the hue selector's starting point). */
export type CxHue = { fr: string; en: string; hex: string; h: number; c: number };
export const CX_HUES = {
  ambre: { fr: 'Ambre', en: 'Amber', hex: '#edb067', h: 70, c: 0.115 },
  rigel: { fr: 'Bleu ciel', en: 'Sky blue', hex: '#8bbff6', h: 250, c: 0.095 },
  brique: { fr: 'Brique', en: 'Brick', hex: '#f0967f', h: 35, c: 0.115 },
  lichen: { fr: 'Vert tendre', en: 'Soft green', hex: '#bfd994', h: 125, c: 0.095 },
  bruyere: { fr: 'Mauve', en: 'Mauve', hex: '#d1a6d8', h: 322, c: 0.085 },
  craie: { fr: 'Blanc craie', en: 'Chalk white', hex: '#eeebe4', h: 85, c: 0.01 },
  ardoise: { fr: 'Ardoise', en: 'Slate', hex: '#a1c2df', h: 245, c: 0.055 },
  lampe: { fr: 'Ambre de lampe', en: 'Lamp amber', hex: '#e6ad5c', h: 72, c: 0.12 },
  menthe: { fr: 'Menthe', en: 'Mint', hex: '#74efd1', h: 172, c: 0.13 },
} as const satisfies Record<string, CxHue>;
export type CxHueId = keyof typeof CX_HUES;
/** Escales' hue of each place. */
export const CX_ESCALES: Record<CxPlace, CxHueId> = { home: 'ambre', store: 'rigel', media: 'brique', social: 'lichen', retro: 'bruyere', system: 'craie' };

export type CxPaletteId = 'escales' | 'veillee' | 'craie' | 'ardoise' | 'menthe' | 'custom';
export const CX_PALETTE_IDS: readonly CxPaletteId[] = ['escales', 'veillee', 'craie', 'ardoise', 'menthe', 'custom'];
/** A preset: its names and its pitch (FR / EN), its own ink, its states, the hue of each place, and what the focus is drawn
 * with: `place` the place's hue, `chalk` the text's colour (the place's hue then only marks where one is), `one` one hue. */
export type CxPalette = { fr: string; en: string; pitch: readonly [string, string]; ink: CxInkId | 'menthe'; states: CxStates;
  focus: 'place' | 'chalk' | 'one'; places: Record<CxPlace, CxHueId>; onAccent?: string; tunable: boolean };
const all = (hue: CxHueId) => Object.fromEntries(CX_PLACES.map((p) => [p, hue])) as Record<CxPlace, CxHueId>;
export const CX_PALETTES: Record<CxPaletteId, CxPalette> = {
  escales: { fr: 'Escales', en: 'Waypoints', ink: 'graphite', states: STATES, focus: 'place', places: CX_ESCALES, tunable: true,
    pitch: ['Une couleur par lieu : ambre à l’accueil, bleu ciel dans les magasins, brique dans les vidéos, vert tendre chez les amis, mauve dans les consoles, blanc craie dans les réglages.',
      'One color per place: amber at home, sky blue in the stores, brick in videos, soft green with friends, mauve in consoles, chalk white in settings.'] },
  veillee: { fr: 'Veillée', en: 'Lamplight', ink: 'veillee', focus: 'one', places: all('lampe'), tunable: false,
    states: { ok: '#a7bb8c', warn: '#d9b25f', error: '#ec6f78', live: '#b8372f', onLive: '#ffffff' },
    pitch: ['Une seule lumière chaude, l’ambre d’une lampe, sur un fond brun très sombre.', 'One warm light, the amber of a lamp, on a very dark brown background.'] },
  craie: { fr: 'Craie', en: 'Chalk', ink: 'graphite', states: STATES, focus: 'chalk', places: CX_ESCALES, tunable: true,
    pitch: ['Ce qui a le focus est toujours en blanc craie ; la couleur du lieu ne sert qu’aux repères.', 'What has the focus is always chalk white; the place’s color only marks where you are.'] },
  ardoise: { fr: 'Ardoise', en: 'Slate', ink: 'ardoise', states: STATES, focus: 'one', places: all('ardoise'), tunable: false,
    pitch: ['Une seule couleur, un bleu gris et froid, pour qui aime le froid sans le néon.', 'A single color, a cool gray blue, for those who like cool colors without neon.'] },
  menthe: { fr: 'Menthe 2026', en: 'Mint 2026', ink: 'menthe', focus: 'one', places: all('menthe'), onAccent: '#032019', tunable: false,
    states: { ok: '#5cbe78', warn: '#ffc46b', error: '#ff6b6b', live: '#e0263a', onLive: '#ffffff' },
    pitch: ['L’ancienne identité de la console, gardée en option, sans le halo.', 'The console’s former identity, kept as an option, without the glow.'] },
  custom: { fr: 'Personnalisée', en: 'Custom', ink: 'graphite', states: STATES, focus: 'place', places: CX_ESCALES, tunable: true,
    pitch: ['Une couleur et son intensité, choisies à la manette ; le texte reste toujours lisible.', 'A color and its intensity, chosen with the controller; the text always stays easy to read.'] },
};
export const CX_PALETTE_DEFAULT: CxPaletteId = 'escales';

/** The intensities of a hue chosen by hand (OKLCH chroma). */
export const CX_INTENSITIES = { soft: 0.06, medium: 0.1, vivid: 0.13 } as const;
export type CxIntensity = keyof typeof CX_INTENSITIES;
export const CX_INTENSITY_NAMES: Record<CxIntensity, readonly [string, string]> = { soft: ['Douce', 'Soft'], medium: ['Moyenne', 'Medium'], vivid: ['Vive', 'Vivid'] };
/** The hue rail: 24 steps of 15°. */
export const CX_HUE_STEP = 15;
/** An angle on the rail (what a hue chosen by hand keeps): the nearest stop, 0 to 345. */
export function cxHueSnap(h: number): number {
  return (((Math.round((Number(h) || 0) / CX_HUE_STEP) * CX_HUE_STEP) % 360) + 360) % 360;
}
/** The next stop of the rail from an angle, turned right (+1) or left (−1). A preset's own hue may sit between two stops
 * (Escales' amber is 70°): the first turn goes to the nearest stop that way (75° or 60°), each other one 15° further. */
export function cxHueTurn(h: number, way: 1 | -1): number {
  const at = (Number(h) || 0) / CX_HUE_STEP;
  const n = way > 0 ? Math.floor(at + 1e-9) + 1 : Math.ceil(at - 1e-9) - 1;
  return (((n * CX_HUE_STEP) % 360) + 360) % 360;
}
/** A hue chosen by hand: a fixed lightness (0.80; 0.74 for the reds and pinks, 345° to 50°, so that they never turn
 * powdery), the intensity's chroma, lowered only where the screen cannot show it. The contrast is thus guaranteed. */
export function cxCustomAccent(h: number, c: CxIntensity | number = 'medium'): string {
  const hue = ((Math.round(Number(h) || 0) % 360) + 360) % 360;
  const chroma = typeof c === 'number' ? Math.max(0, Math.min(0.13, c)) : CX_INTENSITIES[c] ?? CX_INTENSITIES.medium;
  const L = hue >= 345 || hue <= 50 ? 0.74 : 0.8;
  return cxOklch(L, chroma, hue);
}

// ---- the look ---------------------------------------------------------------------------------------------------------------

/** A hue chosen by hand: its angle (0 to 345, by 15) and its intensity. */
export type CxTune = { h: number; c: CxIntensity };
/** The player's look: a preset; an ink (left out: the preset's own); a hue of their own per place (Escales, Craie); the hue
 * of Personnalisée; the game's colours; the size of the text (100, 115, 130 — left out: the console's, 100 without one);
 * reduced motion (left out: the console's); the density of the spaces. */
export type CxLook = { v: 1; palette: CxPaletteId; ink?: CxInkId; places?: Partial<Record<CxPlace, CxTune>>; custom?: CxTune;
  game?: { scene: boolean; accent: boolean }; text?: 100 | 115 | 130; calm?: boolean; density?: 'airy' | 'compact' };
export const CX_LOOK_DEFAULT: CxLook = { v: 1, palette: CX_PALETTE_DEFAULT };
export const CX_TEXT_SIZES = [100, 115, 130] as const;
export const CX_CUSTOM_DEFAULT: CxTune = { h: 75, c: 'medium' };
/** « Couleurs du jeu · Accent » stays off and hidden until its cost is measured on the console (rafnav). */
export const CX_GAME_ACCENT_READY = false;

const isTune = (t: any): t is CxTune => !!t && typeof t === 'object' && Number.isFinite(Number(t.h)) && Object.prototype.hasOwnProperty.call(CX_INTENSITIES, t.c);
const tuneOf = (t: any): CxTune => ({ h: cxHueSnap(t.h), c: t.c });
/** Any stored value as a look: what is not understood is left out (the default then), nothing throws. */
export function cxLookClean(raw: unknown): CxLook {
  const o: any = raw && typeof raw === 'object' ? raw : {};
  const look: CxLook = { v: 1, palette: (CX_PALETTE_IDS as readonly string[]).includes(o.palette) ? o.palette : CX_PALETTE_DEFAULT };
  if ((CX_INK_IDS as readonly string[]).includes(o.ink)) look.ink = o.ink;
  if (o.places && typeof o.places === 'object') {
    const places: Partial<Record<CxPlace, CxTune>> = {};
    for (const p of CX_PLACES) if (isTune(o.places[p])) places[p] = tuneOf(o.places[p]);
    if (Object.keys(places).length) look.places = places;
  }
  if (isTune(o.custom)) look.custom = tuneOf(o.custom);
  if (o.game && typeof o.game === 'object') look.game = { scene: o.game.scene !== false, accent: o.game.accent === true };
  if ((CX_TEXT_SIZES as readonly number[]).includes(Number(o.text))) look.text = Number(o.text) as CxLook['text'];
  if (typeof o.calm === 'boolean') look.calm = o.calm;
  if (o.density === 'airy' || o.density === 'compact') look.density = o.density;
  return look;
}
/** The fields of `look` that differ from the default (what a plugin set apart stores). */
export function cxLookDiff(look: CxLook): Partial<CxLook> {
  const out: any = {}, d: any = CX_LOOK_DEFAULT;
  for (const [k, v] of Object.entries(cxLookClean(look))) if (k !== 'v' && JSON.stringify(v) !== JSON.stringify(d[k])) out[k] = v;
  return out;
}

/** The former settings, turned into a look once: ConsoleDeck's « Taille du texte » (--cx-text-scale, 1.15 or 1.3) and
 * « Animations réduites » (--cx-motion 0), NovaHome's `calm`, MediaDeck's own text size, the theme's « Couleur d'accent ».
 * Whoever had chosen the mint keeps it; everyone else goes to Escales. Nothing given, nothing set (the default). */
export function cxLookMigrate(old: { textScale?: number; motion?: number; calm?: boolean; textPct?: number; accent?: string }): CxLook {
  const look: CxLook = { v: 1, palette: CX_PALETTE_DEFAULT };
  const pct = Number(old.textPct) || Math.round((Number(old.textScale) || 0) * 100);
  if (pct === 115 || pct === 130) look.text = pct;
  if (old.motion === 0 || old.calm === true) look.calm = true;
  if (/^(menthe|mint|#74efd1)$/i.test(String(old.accent || '').trim())) look.palette = 'menthe';
  return look;
}

/** The hue a place is drawn with in a look (its accent in Escales, its marks in Craie). */
export function cxPlaceHue(look: CxLook, place: CxPlace): string {
  const pal = CX_PALETTES[look.palette] || CX_PALETTES[CX_PALETTE_DEFAULT];
  if (look.palette === 'custom') { const t = look.custom || CX_CUSTOM_DEFAULT; return cxCustomAccent(t.h, t.c); }
  const own = pal.tunable ? look.places?.[place] : undefined;
  if (own) return cxCustomAccent(own.h, own.c);
  return CX_HUES[pal.places[place] || pal.places.home].hex;
}
/** The neutral ground of a look: its chosen ink, else its preset's own. */
export function cxNeutralOf(look: CxLook): CxNeutral {
  const pal = CX_PALETTES[look.palette] || CX_PALETTES[CX_PALETTE_DEFAULT];
  const n = CX_INKS[look.ink || pal.ink];
  return { ink: n.ink, raised: n.raised, text: n.text, dim: n.dim };
}

/** Every colour of a look in a place, as values (no `var()`): what cxLookVars writes and the tests measure. */
export type CxColours = CxNeutral & CxStates & { surface: string; surfaceSolid: string; line: string; accent: string; onAccent: string; place: string; surfaceFocus: string };
export function cxLookColours(lookIn: CxLook, place: CxPlace): CxColours {
  const look = cxLookClean(lookIn);
  const pal = CX_PALETTES[look.palette];
  const n = cxNeutralOf(look);
  const mark = cxPlaceHue(look, place);
  const accent = pal.focus === 'chalk' ? n.text : mark;
  const onAccent = pal.onAccent && !look.ink ? pal.onAccent : cxContrast(accent, n.ink) >= 7 ? n.ink : '#000000';
  return { ...n, ...pal.states, surface: rgbaOf(n.text, 0.06), surfaceSolid: cxOver(n.text, n.ink, 0.06), line: rgbaOf(n.text, 0.1), accent, onAccent, place: mark,
    surfaceFocus: cxOver(accent, n.ink, 0.16) };
}
/** The custom properties of a look in a place, to put inline on the root of a plugin's page (and in the window's tag): every
 * `--cx-*` colour, the two rings without any glow, and — only when the look sets them — the text's scale, the motion and the
 * density (left out, the console's own go through). */
export function cxLookVars(look: CxLook, place: CxPlace): Record<string, string> {
  const c = cxLookColours(look, place), l = cxLookClean(look);
  const v: Record<string, string> = {
    '--cx-ink': c.ink, '--cx-raised': c.raised, '--cx-surface': c.surface, '--cx-surface-focus': c.surfaceFocus, '--cx-line': c.line,
    '--cx-text': c.text, '--cx-dim': c.dim, '--cx-accent': c.accent, '--cx-on-accent': c.onAccent, '--cx-place': c.place,
    '--cx-ok': c.ok, '--cx-warn': c.warn, '--cx-error': c.error, '--cx-live': c.live, '--cx-on-live': c.onLive,
    '--cx-ring': `0 0 0 3px ${c.ink}, 0 0 0 5px ${c.accent}`, '--cx-ring-art': `0 0 0 3px ${c.ink}, 0 0 0 5px ${c.text}`,
  };
  if (l.text) v['--cx-text-scale'] = String(l.text / 100);
  if (l.calm !== undefined) v['--cx-motion'] = l.calm ? '0' : '1';
  if (l.density) v['--cx-density'] = l.density === 'compact' ? '0.85' : '1';
  return v;
}
/** The theme's older names, the same colours: so that a theme or a plugin not yet on the `--cx-*` follows the look. */
export function cxLegacyAliases(v: Record<string, string>): Record<string, string> {
  return {
    '--nova-ink': v['--cx-ink'], '--nova-ink-2': v['--cx-raised'], '--nova-line': v['--cx-line'], '--nova-text': v['--cx-text'], '--nova-dim': v['--cx-dim'],
    '--nova-mint': v['--cx-accent'], '--nova-mint-ink': v['--cx-on-accent'], '--nova-sun': v['--cx-warn'], '--nova-ring': `0 0 0 0.36vh ${v['--cx-accent']}`,
    '--nova-glow': '0 0 0 transparent', '--gamedeck-accent': v['--cx-accent'], '--gamedeck-on-accent': v['--cx-on-accent'], '--gamedeck-background': v['--cx-raised'],
  };
}
/** The id of the one tag of a Steam window that carries the console's look (ui/console.tsx keeps it). */
export const CX_LOOK_TAG = 'cx-look';
/** The attribute of a window's root that says where its page is (cxPlaceOfRoute). */
export const CX_PLACE_ATTR = 'data-cx-place';
/** What the tag holds: custom properties only, the look of home on the root, then what changes in each other place. Four
 * `:root` win over the theme's own (`:root:root`, its accent options `:root:root:root`), whatever the order. */
export function cxLookCss(look: CxLook): string {
  const root = ':root:root:root:root';
  const decl = (o: Record<string, string>) => Object.entries(o).map(([k, val]) => `${k}:${val};`).join('');
  const base = cxLookVars(look, 'home'), full = { ...base, ...cxLegacyAliases(base) };
  let css = `${root}{${decl(full)}}\n`;
  for (const place of CX_PLACES) {
    if (place === 'home') continue;
    const v = cxLookVars(look, place), all2 = { ...v, ...cxLegacyAliases(v) };
    const diff = Object.fromEntries(Object.entries(all2).filter(([k, val]) => full[k as keyof typeof full] !== val));
    if (Object.keys(diff).length) css += `${root}[${CX_PLACE_ATTR}="${place}"]{${decl(diff)}}\n`;
  }
  return css;
}

// ---- the game's colours -------------------------------------------------------------------------------------------------------

/** The hue of a game's picture, bounded so that it reads like the console's own hues: OKLCH lightness 0.80 (0.74 from 0 to
 * 50°), chroma at most 0.10, 0.075 for the mint and teal (150–205°), 0.085 for the violet (265–310°). `pixels`: RGBA bytes
 * of the picture drawn small (24 × 14 is enough). Null for a grey picture (the place's hue then). */
export const CX_GAME_CHROMA = { max: 0.1, mint: 0.075, violet: 0.085, grey: 0.035 } as const;
export function cxGameAccent(pixels: ArrayLike<number>): string | null {
  let sa = 0, sb = 0, w = 0;
  for (let i = 0; i + 2 < pixels.length; i += 4) {
    const [L, a, b] = cxOklab(cxHex([pixels[i] / 255, pixels[i + 1] / 255, pixels[i + 2] / 255]));
    if (L <= 0.25 || L >= 0.92) continue;
    const C = Math.hypot(a, b), wt = C * C;
    sa += a * wt; sb += b * wt; w += wt;
  }
  if (!w) return null;
  const a = sa / w, b = sb / w, Cm = Math.hypot(a, b);
  if (Cm < CX_GAME_CHROMA.grey) return null;
  const h = ((Math.atan2(b, a) * 180) / Math.PI + 360) % 360;
  const cap = h >= 150 && h <= 205 ? CX_GAME_CHROMA.mint : h >= 265 && h <= 310 ? CX_GAME_CHROMA.violet : CX_GAME_CHROMA.max;
  return cxOklch(h <= 50 ? 0.74 : 0.8, Math.min(Cm * 1.15, cap), h);
}
/** Under this distance (OKLab × 100), a new picture's hue does not replace the one shown (no flicker from one cover to the next). */
export const CX_GAME_STILL = 4;
export function cxGameAccentNext(shown: string | null, next: string | null): string | null {
  if (!shown || !next) return next;
  return cxDeltaE(shown, next) < CX_GAME_STILL ? shown : next;
}

/** The whole table, as the theme's build reads it (cx-palettes.json): every preset, every place, every token. */
export function cxPalettesExport() {
  return {
    version: 1, default: CX_PALETTE_DEFAULT, places: CX_PLACE_NAMES, inks: CX_INKS, hues: CX_HUES,
    presets: Object.fromEntries(CX_PALETTE_IDS.map((id) => [id, { fr: CX_PALETTES[id].fr, en: CX_PALETTES[id].en, pitch: CX_PALETTES[id].pitch,
      css: cxLookCss({ v: 1, palette: id }), places: Object.fromEntries(CX_PLACES.map((p) => [p, cxLookVars({ v: 1, palette: id }, p)])) }])),
  };
}
