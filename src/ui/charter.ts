/* The rules of the console charter that are not drawing: the design rules shared by the console plugins
 * (ConsoleDeck, MediaDeck, NovaHome, GameDeck). The same file in each of them (src/ui/charter.ts): a change is made in one
 * and copied to the others. Nothing is imported, no timer, no listener: Node runs this file as it is. ui/console.tsx binds
 * it to the plugin's language and to Steam.
 *
 *  - the sizes, spaces and motion of a full-screen page (the --cx-* tokens a console theme may set);
 *  - the colours without a theme: Escales (one hue per place, ui/palettes.ts) on the console's graphite ink, the --cx-* of the
 *    look (or of a theme) when they are set (CX_ACCENT_DEFAULT, CX_PLACE_ACCENT_DEFAULT); the place's marks by --cx-place;
 *  - what a notification sounds like, by its importance, never by where it shows;
 *  - what a destructive question says and where its focus starts;
 *  - the template of an application: tabs at the top or a rail on the left, LB / RB from one rubric to the next;
 *  - the formats: sizes in Go with one decimal, one pattern of date, a decimal comma and no-break spaces in French;
 *  - where a word may break: between words, else at a syllable with a hyphen, never between any two letters;
 *  - the one drawing of a switch: its state by the knob's place and the rail's colour, never in words;
 *  - the one drawing of a button: an outline at rest, filled with the accent under the focus;
 *  - the widths of a page, one per nature of screen; the open rubric of a rail drawn apart from the focus;
 *  - a game's sheet and its offers (kit 4.1): what LB / RB and B do on a sheet, the words of its places (fiche / page);
 *  - a slider and a list of choices of the kit's own (never Steam's blue-grey SliderField and Dropdown). */

/** The version of the shared kit (console.tsx, charter.ts, palettes.ts, updates.tsx) and of the charter it follows (CHARTE.md):
 * the plugins that carry the same version carry the same files, byte for byte. */
export const CX_KIT = '4.3.3';

// ---- tokens ---------------------------------------------------------------------------------------------------------

/** Text sizes of a full-screen page, in CSS pixels at Steam's 844 lines (a 1080p TV): the theme's --cx-fs-*. Never under
 * 16 px, the pills included since kit 4.1 (CX_CHIP: 16 px, no exception left). In the Quick Access menu, no size: Decky's
 * components. */
export const CX_FONT = { meta: 16, body: 18, title: 22, h1: 32 } as const;
export type CxFontRole = keyof typeof CX_FONT;
/** Spaces (--cx-space-*): one scale for margins, gaps and paddings. */
export const CX_SPACE = { xs: 4, s: 8, m: 12, l: 16, xl: 24, xxl: 32, page: 48 } as const;
export type CxSpaceStep = keyof typeof CX_SPACE;
/** Durations (--cx-dur-*), always multiplied by --cx-motion (1, or 0 under « Animations réduites »). Only transform and
 * opacity move. */
export const CX_DUR = { fast: 120, base: 220, slow: 360 } as const;
export type CxDurStep = keyof typeof CX_DUR;
export const CX_EASE = 'cubic-bezier(.2,.8,.2,1)';
/** A line of running text is at most this wide (--cx-measure): 60 to 65 characters. */
export const CX_MEASURE = '62ch';
/** How wide the content of a full-screen page may be, by the nature of the screen — one choice per nature, never a width of
 * a page's own: `reading` (words to read: a message, an article, a sheet's text) 960 px; `settings` (rows of settings, a
 * form, a list of lines) 1100 px; `gallery` (cards and tiles, a grid, a page of objects) 1180 px; `full` (a scene, a player,
 * a store's front) the whole width. CSS pixels at Steam's 844 lines, as the sizes. */
export const CX_PAGE_WIDTH = { reading: 960, settings: 1100, gallery: 1180, full: 0 } as const;
export type CxPageNature = keyof typeof CX_PAGE_WIDTH;
/** The `max-width` of a page's content of this nature: « 1100px », « none » for the whole width; an unknown nature is a
 * page of settings. */
export function cxPageWidthOf(nature: CxPageNature): string {
  const px = Object.prototype.hasOwnProperty.call(CX_PAGE_WIDTH, nature) ? CX_PAGE_WIDTH[nature] : CX_PAGE_WIDTH.settings;
  return px > 0 ? `${px}px` : 'none';
}

// ---- the focus and the choice in place --------------------------------------------------------------------------------

/** The edge of the choice in place (cxOn: a thin line of the place's hue inside) is carried by this custom property, never by a bare
 * `box-shadow`, so that the ring of the focus adds itself to it: « chosen » and « focused » are two states that combine.
 * (An inline `box-shadow` on cxOn would replace the ring of the focused choice in place, leaving only the lift.)
 * Registered as not inherited: a child of a choice in place never wears its edge. */
export const CX_ON_MARK = '--cx-on-mark';

/** The tokens the focus is drawn with (cx.ring, cx.ringArt, cx.surfaceFocus in ui/console.tsx). */
export type CxFocusTokens = { ring: string; ringArt: string; surfaceFocus: string };

/** The look of the choice in place, from the tokens: a lighter ground, its words in the place's hue (the accent but in Craie:
 * cxAccentTokens().place), its edge (never filled). */
export function cxOnLook(t: { surfaceFocus: string; accent: string; edge: string }) {
  return { background: t.surfaceFocus, color: t.accent, [CX_ON_MARK]: t.edge, boxShadow: `var(${CX_ON_MARK})` } as const;
}

/** The rules of the focus of an object: the double ring (the light ring on a picture), then the edge of the choice in place
 * when it is one. `!important`: the ring always wins over a shadow the element gives itself (inline, or a more precise
 * rule such as a `[data-on]` of a page), which would otherwise hide it. Movement and transitions stay in ui/console.tsx. */
export function cxFocusRules(t: CxFocusTokens): string {
  const ring = (r: string) => `box-shadow:${r},var(${CX_ON_MARK},0 0 transparent) !important;`;
  return `@property ${CX_ON_MARK}{syntax:'*';inherits:false;}
.cx-focus{${ring(t.ring)}transform:translateY(-4px);}
.cx-focus-grow{${ring(t.ring)}transform:scale(1.04);}
.cx-focus-flat{${ring(t.ring)}background-color:${t.surfaceFocus};}
.cx-focus-art{${ring(t.ringArt)}transform:scale(1.04);}
`;
}

// ---- the colours without a theme --------------------------------------------------------------------------------------

/** One rule of colour for every plugin: the console's look belongs to each plugin, not to the theme. Each plugin puts the
 * look the player chose (ui/palettes.ts, cxLookVars) inline on the root of its pages; outside them (a dialog of Steam, a
 * toast) the window's `cx-look` tag or a theme's --cx-* are read; and when none is there, these values: Escales on the
 * graphite ink — never Steam's blue, never the former mint. The accent is the place's hue; the ring has no glow. The rule
 * lives in the fallbacks of the tokens (cxAccentTokens, read by ui/console.tsx `cx`): the ring of a focused object, the fill of
 * a focused line, the choice in place, the motif under a title, the open rubric, the focused tab of CxTabs, the buttons. */
export type CxPlaceName = 'home' | 'store' | 'media' | 'social' | 'retro' | 'system';
/** Escales' hue of each place (the same as ui/palettes.ts CX_HUES through CX_ESCALES: a test holds them equal). */
export const CX_PLACE_ACCENT_DEFAULT: Record<CxPlaceName, string> = { home: '#edb067', store: '#8bbff6', media: '#f0967f', social: '#bfd994', retro: '#d1a6d8', system: '#eeebe4' };
/** The accent without anything set: home's amber. */
export const CX_ACCENT_DEFAULT = CX_PLACE_ACCENT_DEFAULT.home;
/** The ink of the console behind a page, inside the double ring, and written over the accent. */
export const CX_INK_DEFAULT = '#0d0c0a';
/** The words over the accent (a focused line, a focused tab): the ink itself (8.7:1 at least on every hue of Escales). */
export const CX_ON_ACCENT_DEFAULT = CX_INK_DEFAULT;
/** The light outer ring over a picture: the chalk of the text. */
export const CX_RING_ART_LIGHT = '#eeebe4';

export type CxAccentTokens = { ink: string; accent: string; onAccent: string; place: string; surfaceFocus: string; ring: string; ringArt: string };

/** The tokens that carry the accent, each read from the look (or a theme) with Escales' values of `place` as its fallback.
 * The ring and the ground of the choice in place are made of --cx-accent itself, so that a theme setting only --cx-accent is
 * followed by them too; the marks of the place (--cx-place) follow --cx-accent when only it is set. */
export function cxAccentTokens(place: CxPlaceName = 'home'): CxAccentTokens {
  const hue = CX_PLACE_ACCENT_DEFAULT[place] || CX_ACCENT_DEFAULT;
  const ink = `var(--cx-ink, ${CX_INK_DEFAULT})`, accent = `var(--cx-accent, ${hue})`;
  return {
    ink,
    accent,
    onAccent: `var(--cx-on-accent, ${CX_ON_ACCENT_DEFAULT})`,
    place: `var(--cx-place, ${accent})`,
    surfaceFocus: `var(--cx-surface-focus, color-mix(in srgb, ${accent} 16%, ${ink}))`,
    ring: `var(--cx-ring, 0 0 0 3px ${ink}, 0 0 0 5px ${accent})`,
    ringArt: `var(--cx-ring-art, 0 0 0 3px ${ink}, 0 0 0 5px ${CX_RING_ART_LIGHT})`,
  };
}

/** Our own class on the box of Steam's row of tabs (CxTabs): the rules below reach Steam's tabs inside it only. */
export const CX_TABS_CLASS = 'cx-tabs';
/** Steam's row of tabs inside our box, in the charter without a theme: sentence case at `size` (Steam writes 12 px spaced
 * capitals), the open tab in the accent's words and underlined, the focused tab filled with the accent. `tab`, `selected`:
 * Steam's class names of its tabbed page, found at run time; '' (nothing) when they are not plain class names. */
export function cxTabsRules(tab: string, selected: string, t: { accent: string; onAccent: string }, size: string): string {
  const plain = (c: string) => /^[A-Za-z_][\w-]*$/.test(c);
  if (!plain(tab) || !plain(selected)) return '';
  const at = `.${CX_TABS_CLASS} .${tab}`;
  return `${at},${at} *{font-size:${size};text-transform:none;letter-spacing:0;}
${at}.${selected}:not(.gpfocus){color:${t.accent};box-shadow:inset 0 -3px 0 ${t.accent};}
${at}.${selected}:not(.gpfocus) *{color:${t.accent};}
${at}.gpfocus{background:${t.accent};color:${t.onAccent};}
${at}.gpfocus *{color:${t.onAccent};}
`;
}

// ---- the template of an application -----------------------------------------------------------------------------------

/** A full-screen application with rubrics takes one of two forms, the same ink, the same buttons, no help written in the
 * page and no « ← Retour » beside B: tabs at the top (Steam's own row) for five rubrics at most, else a rail on the left
 * whose open rubric is always marked. */
export const CX_TABS_MAX = 5;
export type CxTemplate = 'tabs' | 'rail';
export const cxTemplateFor = (count: number): CxTemplate => (count <= CX_TABS_MAX ? 'tabs' : 'rail');
/** The rubric LB (-1) or RB (+1) opens: the one before or after the open one, none past either end (no wrap, as Steam's
 * tabs); the first one when the open one is not in the list. */
export function cxRubricStep(ids: readonly string[], open: string, dir: number): string | null {
  const i = ids.indexOf(open);
  if (i < 0) return ids[0] ?? null;
  const j = i + (dir < 0 ? -1 : 1);
  return j >= 0 && j < ids.length ? ids[j] : null;
}
/** The open rubric of a rail is never drawn as the focus: the focus is the accent's fill of the whole line (.cx-focus-row); the
 * open rubric keeps the ground of the rail and is marked by a short bar of the place's hue (--cx-place: the accent but in
 * Craie) on its left edge, its words in that hue and in bold. Under the focus the fill says it all: no bar (in the ink, it read
 * as a notch cut out of the line). */
export const CX_RUBRIC_OPEN_CLASS = 'cx-rubric-open';
export const CX_RUBRIC_BAR = { width: 4, inset: 10 } as const;
export function cxRubricRules(t: { place: string; onAccent?: string }): string {
  const at = `.${CX_RUBRIC_OPEN_CLASS}`, b = CX_RUBRIC_BAR;
  return `${at}{position:relative;}
${at}::before{content:"";position:absolute;left:0;top:${b.inset}px;bottom:${b.inset}px;width:${b.width}px;border-radius:${b.width}px;background:${t.place};}
.cx-focus-row${at}::before{display:none;}
`;
}
/** What the bumpers say in Steam's legend, in both forms: the same word on both, which Steam draws together (« LB RB Rubriques »). */
export const CX_RUBRIC_LEGEND = { lb: ['Rubriques', 'Sections'], rb: ['Rubriques', 'Sections'] } as const;

// ---- sound of a notification ----------------------------------------------------------------------------------------

/** How much a notification matters, said by whoever sends it:
 *  - info: something happened that nobody asked for (an update installed at night, a friend online) — no sound;
 *  - action: what the player asked for is done (an install finished), or needs them now — a short sound;
 *  - error: what the player asked for failed — a short sound;
 *  - call: someone calls or invites — the ring. */
export type CxLevel = 'info' | 'action' | 'error' | 'call';
export const CX_LEVELS: readonly CxLevel[] = ['info', 'action', 'error', 'call'];
/** Steam's own sounds (its sound enum, read by name in console.tsx; these numbers only when Steam does not say). */
export const CX_STEAM_SOUNDS = { ToastMiscShort: 7, ToastMisc: 6, ToastMessage: 4 } as const;
export type CxSteamSound = keyof typeof CX_STEAM_SOUNDS;

/** The level of a notification that does not say it (an older sender): urgent ones were the failures and calls a player
 * must see, so a short sound; the rest is information. */
export function cxLevelOf(n: { level?: unknown; urgent?: unknown }): CxLevel {
  return CX_LEVELS.includes(n.level as CxLevel) ? (n.level as CxLevel) : n.urgent === true ? 'action' : 'info';
}

/** An error must not sound like a success. Steam's table of toast sounds has no entry for it, so
 * the toast itself is silent and this file of Steam's interface is played by Steam's own playback (ui/console.tsx,
 * cxPlayUiSound): a sound pack loaded by Audio Loader replaces that file with its own, Steam's sound plays otherwise; the
 * short sound (ToastMisc) when that playback cannot be found. */
export const CX_ERROR_SOUND = 'deck_ui_misc_08';
/** What Steam's toast is told: `playSound` always given (Decky plays a sound when it is not), and which sound. */
export function cxSoundOf(level: CxLevel): { playSound: boolean; sound?: CxSteamSound; file?: string } {
  if (level === 'call') return { playSound: true, sound: 'ToastMessage' };
  if (level === 'error') return { playSound: false, file: CX_ERROR_SOUND };
  // Steam plays nothing for ToastMiscShort in its console mode (its sound table): an `action` asks
  // for ToastMisc, the short sound (deck_ui_toast.wav, which a sound pack may replace), like `error`.
  if (level === 'action') return { playSound: true, sound: 'ToastMisc' };
  return { playSound: false };
}

/** A level's sound alone, without any notification (a « Écouter » button of a settings page, the preview of a toast's
 * look, ConsoleDeck's compact toast): what Steam's interface plays — `nav` one of Steam's sounds by its name,
 * `file` a file of its interface, nothing for an information. */
export function cxLevelSound(level: CxLevel): { nav?: CxSteamSound; file?: string } {
  const s = cxSoundOf(level);
  if (s.file) return { file: s.file };
  return s.playSound && s.sound ? { nav: s.sound } : {};
}

// ---- a destructive question -----------------------------------------------------------------------------------------

export type CxDestructive = {
  /** « Désinstaller Black Ops 4 ? » */
  title: string;
  /** What will be lost, first and in plain words: « 150 Go libérés », « Sauvegarde : aucune ». */
  loss?: string[];
  /** What else to know, after the loss. */
  body?: string;
  /** The destructive button: « Désinstaller », « Effacer », « Supprimer ». */
  confirm: string;
  /** The safe button, where the focus starts: « Garder » by default (« Continuer » for an operation under way). */
  keep?: string;
  /** A third way between keeping and destroying, between the two buttons: « Copier puis désinstaller » (GameDeck,
   * ConsoleDeck). */
  alternative?: string;
};
export type CxDestructiveChoice = 'keep' | 'alternative' | 'confirm';
export type CxDestructivePlan = { title: string; lines: string[]; keep: string; confirm: string; focus: 'keep'; buttons: CxDestructiveChoice[]; alternative?: string };

/** The question as it is drawn: the loss before anything else, the safe button first and focused; B is the safe button,
 * X does nothing (never destructive), only A on the destructive button destroys. */
export function cxDestructivePlan(q: CxDestructive, keepWord: string): CxDestructivePlan {
  const clean = (s: unknown) => String(s ?? '').replace(/\s+/g, ' ').trim();
  const lines = [...(q.loss || []).map(clean), clean(q.body)].filter(Boolean);
  const alternative = clean(q.alternative);
  return { title: clean(q.title), lines, keep: clean(q.keep) || keepWord, confirm: clean(q.confirm), focus: 'keep',
    buttons: alternative ? ['keep', 'alternative', 'confirm'] : ['keep', 'confirm'], ...(alternative ? { alternative } : {}) };
}

// ---- where a word may break --------------------------------------------------------------------------------------------

/** A word is never cut between any two letters. Text breaks between words; a word wider than its box breaks at a syllable,
 * with a hyphen, and only there: the text carries soft hyphens (U+00AD) at its syllables and the box says
 * `hyphens: manual` with the language in `lang` (Steam's browser has no dictionary for `hyphens: auto`, it honours a soft
 * hyphen). `overflow-wrap: break-word` stays as the last resort for a word with no syllable that fits.
 * The syllables follow a short French rule that also reads English well enough: a break before a lone consonant between two
 * vowels (« Para-mètres »), between two consonants (« Tour-maline »), never inside a pair said as one (« ch », « ph »,
 * « tr », « bl »…), never in a run of vowels, never leaving fewer than three letters on either side. */
export const CX_SHY = '\u00ad';
/** The rules of a box of words: break between words, at a soft hyphen, or (last resort) inside a word too long. */
export const CX_WORDS_CSS = 'overflow-wrap:break-word;word-break:normal;hyphens:manual;-webkit-hyphens:manual;';
/** Only words at least this long get soft hyphens (a short word never needs to break). */
export const CX_SHY_FROM = 9;
const CX_LETTER = /\p{L}/u;
const CX_VOWEL = /[aeiouyàâäáãåéèêëíìîïóòôöõúùûüÿýæœø]/i;
const CX_KEEP = new Set(['bl', 'br', 'cl', 'cr', 'dr', 'fl', 'fr', 'gl', 'gr', 'pl', 'pr', 'tr', 'vr', 'kr', 'kl',
  'ch', 'ph', 'th', 'gn', 'sh', 'ck', 'qu', 'gu']);
const cxVowelAt = (w: string, i: number) => {
  const c = w[i];
  if (!c || !CX_VOWEL.test(c)) return false;
  // the u of « qu » and of « gu » before a vowel belongs to the consonant
  if ((c === 'u' || c === 'U') && i > 0 && /[qg]/i.test(w[i - 1]) && i + 1 < w.length && CX_VOWEL.test(w[i + 1])) return false;
  return true;
};

/** Where `word` may break, from left to right (a position i: `word.slice(0, i) + '-'`, then `word.slice(i)`): inside a run of
 * letters only (never next to a digit, an apostrophe or a hyphen), three letters at least on each side. */
export function cxSyllableBreaks(word: string): number[] {
  const w = String(word || ''), out: number[] = [];
  const letter = (i: number) => i >= 0 && i < w.length && CX_LETTER.test(w[i]);
  for (let i = 3; i <= w.length - 3; i++) {
    if (![i - 3, i - 2, i - 1, i, i + 1, i + 2].every(letter)) continue;
    const b = w[i].toLowerCase();
    if (cxVowelAt(w, i - 1)) {
      if (!cxVowelAt(w, i) && cxVowelAt(w, i + 1)) out.push(i);                       // V | C V
      else if (!cxVowelAt(w, i) && !cxVowelAt(w, i + 1) && cxVowelAt(w, i + 2) && CX_KEEP.has(b + w[i + 1].toLowerCase())) out.push(i);   // V | CC V, a pair said as one
      continue;
    }
    // inside a run of consonants with a vowel on both sides, at one place: between two that are not said as one; in a run of
    // three or more, before its last pair said as one, else before its last consonant
    if (!cxVowelAt(w, i)) {
      let back = i - 1; while (back >= 0 && letter(back) && !cxVowelAt(w, back)) back--;
      let fwd = i; while (fwd < w.length && letter(fwd) && !cxVowelAt(w, fwd)) fwd++;
      if (back < 0 || !letter(back) || fwd >= w.length || !letter(fwd)) continue;
      const last = w.slice(fwd - 2, fwd).toLowerCase();
      const at = fwd - back - 1 === 2 ? (CX_KEEP.has(last) ? -1 : back + 2) : CX_KEEP.has(last) ? fwd - 2 : fwd - 1;
      if (i === at) out.push(i);
    }
  }
  return out;
}

/** `text` with a soft hyphen at each syllable break of its words of CX_SHY_FROM letters or more; the rest as it is. */
export function cxSoftHyphens(text: string): string {
  return String(text ?? '').replace(/\S+/g, (word) => {
    if (word.length < CX_SHY_FROM || word.includes(CX_SHY)) return word;
    const at = cxSyllableBreaks(word);
    if (!at.length) return word;
    let out = '', from = 0;
    for (const i of at) { out += word.slice(from, i) + CX_SHY; from = i; }
    return out + word.slice(from);
  });
}

// ---- a switch -------------------------------------------------------------------------------------------------------

/** The one drawing of a setting that turns on or off: a rail and a round knob. Off: the knob on the left, white on a pale
 * rail. On: the knob on the right, the rail filled in the accent and the knob in the ink written over it. The state is read
 * by the knob's place and the rail's colour, never by a word beside it. Inside a focused line (the accent's fill), the
 * colours turn over so that the switch still shows: the rail on is the ink, its knob the accent. Only our own classes: the
 * knob is the rail's ::after, the focused line hands the switch its colours through custom properties. */
export const CX_SWITCH_CLASS = 'cx-switch';
export const CX_SWITCH_ON_CLASS = 'cx-switch-on';
export const CX_SWITCH = { width: 52, height: 30, knob: 22, inset: 4 } as const;
export function cxSwitchRules(t: { text: string; accent: string; onAccent: string; pale: string; paleOnAccent: string; dur: string; ease: string }): string {
  const s = CX_SWITCH, at = `.${CX_SWITCH_CLASS}`, on = `.${CX_SWITCH_ON_CLASS}`;
  return `${at}{flex:0 0 auto;position:relative;display:inline-block;width:${s.width}px;height:${s.height}px;border-radius:999px;background:var(--cx-switch-off,${t.pale});transition:background-color ${t.dur} ease;}
${at}::after{content:"";position:absolute;top:${s.inset}px;left:${s.inset}px;width:${s.knob}px;height:${s.knob}px;border-radius:50%;background:var(--cx-switch-knob-off,${t.text});transition:left ${t.dur} ${t.ease};}
${on}{background:var(--cx-switch-on,${t.accent});}
${on}::after{left:${s.width - s.knob - s.inset}px;background:var(--cx-switch-knob-on,${t.onAccent});}
.cx-focus-row{--cx-switch-off:${t.paleOnAccent};--cx-switch-knob-off:${t.onAccent};--cx-switch-on:${t.onAccent};--cx-switch-knob-on:${t.accent};}
`;
}

// ---- a button -------------------------------------------------------------------------------------------------------

/** The one drawing of a button of a full-screen page (CxButton), the same with and without a theme — never Steam's grey
 * square: at rest, an outline of the text's colour on the page's ground (a destructive one in the error's colour); under the
 * focus, filled with the accent, the ink written over it, a little larger. The main button of a screen (one at most) is
 * filled with the accent at rest too, to say beforehand what A does: its focus adds the light ring, and it recedes to the
 * accent's shade while a neighbour of its row has the focus, so that the one filled button of the row is the focused one.
 * A button that is a choice in place (`data-on`) wears cxOn's look, in the place's hue. Rounded ends, 48 px high at least, its words at 16 px at
 * least (the size is given by console.tsx: cxFont). Only our own classes. */
export const CX_BUTTON_CLASS = 'cx-button';
export const CX_BUTTON_FOCUS_CLASS = 'cx-button-focus';
export const CX_BUTTON = { minHeight: 48, edge: 2, padX: 24, padY: 10, gap: 10 } as const;
export type CxButtonKind = 'plain' | 'main' | 'danger';
export function cxButtonRules(t: { text: string; accent: string; onAccent: string; place: string; error: string; pale: string; surfaceFocus: string; accentShade: string; ringArt: string;
  dur: string; ease: string }): string {
  const b = CX_BUTTON, at = `.${CX_BUTTON_CLASS}`, focus = `.${CX_BUTTON_FOCUS_CLASS}`, main = `${at}[data-cx-button="main"]`;
  return `${at}{display:inline-flex;align-items:center;justify-content:center;gap:${b.gap}px;min-height:${b.minHeight}px;padding:${b.padY}px ${b.padX}px;box-sizing:border-box;border-radius:999px;border:${b.edge}px solid ${t.pale};background:transparent;color:${t.text};font-weight:700;line-height:1.25;text-align:center;text-transform:none;letter-spacing:0;white-space:normal;transition:transform ${t.dur} ${t.ease},background-color ${t.dur} ease,border-color ${t.dur} ease;}
${main}{background:${t.accent};border-color:${t.accent};color:${t.onAccent};}
${main} *{color:${t.onAccent};fill:${t.onAccent};}
${at}[data-cx-button="danger"]{border-color:${t.error};color:${t.error};}
${at}[data-on="true"]{background:${t.surfaceFocus};border-color:${t.place};color:${t.place};}
${at}[aria-disabled="true"]{opacity:.5;}
${at}.${CX_BUTTON_FOCUS_CLASS}{background:${t.accent} !important;border-color:${t.accent} !important;color:${t.onAccent} !important;transform:scale(1.04);}
${at}.${CX_BUTTON_FOCUS_CLASS} *{color:${t.onAccent} !important;fill:${t.onAccent} !important;}
${main}${focus}{box-shadow:${t.ringArt};}
${main}:has(~ ${at}${focus}),${at}${focus} ~ ${main}{background:${t.accentShade};border-color:transparent;color:${t.accent};}
${main}:has(~ ${at}${focus}) *,${at}${focus} ~ ${main} *{color:${t.accent};fill:${t.accent};}
`;
}

// ---- a pill ---------------------------------------------------------------------------------------------------------

/** A pill (.cx-chip, CxChip): a short label in bold on its own ground, read at a glance like an icon. 16 px since kit 4.1
 * (13 px before: the one exception to the floor, read with difficulty at 3 m), held in 24 px of height (2 px above and
 * under, a line of 1.25) so that a row of pills keeps its place. A sentence is never a pill. */
export const CX_CHIP = { px: 16, padY: 2, padX: 10, lineHeight: 1.25, height: 24 } as const;

// ---- a sheet and its offers -------------------------------------------------------------------------------------------

/** A game's sheet (CxSheet), one composition for the store wherever it opens: the scene at the top (the game's picture,
 * its title or logo, the main offer's line), ONE main button (the verb recommended: « Installer », « Acheter », « Jouer »),
 * then sections — the other offers (CxOffer: a place, its state, its price or promotion, one action), « À propos du jeu »,
 * the screenshots, the add-ons. The controller on a sheet: ▲ on the main button is an edge (the focus never leaves the
 * sheet for Steam's search); LB / RB are taken and do nothing (a sheet is no rubric: they never leave it, never empty
 * the history of the page under it); B closes the sheet and gives the focus back to what had it before it opened (the
 * tile, the line); Y the context (« Page du Magasin Steam »), ≡ the options. Sizes at Steam's 844 lines. */
export const CX_SHEET = { offerPlace: 240, offerHeight: 64, figureMin: 120, figureMax: 260, mainHeight: 56, roomUnder: 24 } as const;
/** What a press of `button` does on a sheet: 'ignore' for LB / RB (taken, nothing happens), 'pass' for the rest (B and
 * the D-pad have their own handlers). `bumpers`: Steam's numbers of LB and RB (@decky/ui GamepadButton). */
export function cxSheetPress(button: number, bumpers: readonly number[]): 'ignore' | 'pass' {
  return bumpers.includes(Number(button)) ? 'ignore' : 'pass';
}
/** The words of the store's places, one name per place in every plugin (charter § 9): the store's sheet of a game is a
 * « fiche » (Découvrir, the Catalogue: where it is chosen and got), its page in the library a « page »; Steam's own is the
 * « Page du Magasin Steam ». French first, then English. */
export const CX_STORE_WORDS = {
  sheet: ['Fiche du jeu', 'Game details'],
  openSheet: ['Voir la fiche', 'See the details'],
  page: ['Page du jeu', 'Game page'],
  steamStore: ['Page du Magasin Steam', 'Steam Store page'],
  about: ['À propos du jeu', 'About the game'],
  others: ['Autres sources', 'Other sources'],
  shots: ['Captures', 'Screenshots'],
  addons: ['Contenus additionnels', 'Add-ons'],
} as const;
export type CxStoreWord = keyof typeof CX_STORE_WORDS;

// ---- a slider and a list of choices -----------------------------------------------------------------------------------

/** A slider of the kit (CxSlider): a line whose value ◀ ▶ move by one step, from `min` to `max`, never past them; a value
 * off the steps goes to the nearest step in the way pressed. Its rail in the accent, the ink under the focus — never
 * Steam's blue-grey SliderField. */
export function cxSliderStep(value: number, dir: number, min: number, max: number, step: number): number {
  const lo = Math.min(min, max), hi = Math.max(min, max), st = Math.abs(step) || 1;
  const v = Math.min(hi, Math.max(lo, Number(value)));
  const on = (x: number) => Math.round((x - lo) / st) * st + lo;
  const here = Number.isFinite(v) ? v : lo;
  let next: number;
  if (dir > 0) next = Math.abs(on(here) - here) < 1e-9 ? here + st : Math.ceil((here - lo) / st) * st + lo;
  else if (dir < 0) next = Math.abs(on(here) - here) < 1e-9 ? here - st : Math.floor((here - lo) / st) * st + lo;
  else next = on(here);
  return Math.round(Math.min(hi, Math.max(lo, next)) * 1e6) / 1e6;
}
/** Where a slider's value stands on its rail, from 0 to 1. */
export const cxSliderShare = (value: number, min: number, max: number) => (max === min ? 0 : Math.min(1, Math.max(0, (Number(value) - min) / (max - min))));
/** A list of choices of the kit (CxSelect): the line shows the value chosen; A opens the list under it, the focus on the
 * value chosen (the first when none is); ▲ ▼ stop at the ends of the list; A chooses and closes, B closes without a change —
 * the focus back on the line both ways. Never Steam's blue-grey Dropdown. The index the focus starts on: */
export function cxSelectStart<T>(options: readonly (readonly [T, string])[], value: T | undefined): number {
  const i = options.findIndex(([v]) => v === value);
  return i >= 0 ? i : 0;
}

// ---- formats --------------------------------------------------------------------------------------------------------

export const NBSP = '\u00a0';   // before « : » and inside « » in French, between a number and its unit
export const NNBSP = '\u202f';  // before « ; ! ? % » in French (Intl writes it in numbers too)

/** French typography on a text: a no-break space before « : » and inside « », a narrow one before « ; ! ? % ». Spaces
 * already there are replaced, none is added where the text had none (a time « 04:16 », an address « https:// »). */
export function cxFrenchSpaces(text: string): string {
  return String(text)
    .replace(/ +:(?=\s|$)/g, NBSP + ':')
    .replace(/ +([;!?%])/g, NNBSP + '$1')
    .replace(/« +/g, '«' + NBSP)
    .replace(/ +»/g, NBSP + '»');
}

export type CxFormats = {
  /** « 12,8 Go », « 200 Go », « 640 Mo » / « 12.8 GB »: powers of 1024 as Steam counts, Go and To with one decimal at most. */
  bytes: (bytes: number) => string;
  /** « 1 234,5 » / « 1,234.5 ». */
  number: (n: number, decimals?: number) => string;
  /** « 95 % » / « 95% », from 0 to 100. */
  percent: (n: number, decimals?: number) => string;
  /** One pattern of date: « 12 décembre » this year, « 12 décembre 2025 » another / « December 12 », « December 12, 2025 ». */
  date: (d: Date | number, now?: Date) => string;
  /** « 3 j 4 h », « 2 h 15 min », « 8 min » / « 3 d 4 h ». */
  duration: (seconds: number) => string;
  /** cxFrenchSpaces in French, the text as it is in English. */
  text: (s: string) => string;
};

/** The formats in one language; `locale` the plugin's (fr-FR, fr-CA, en-US…). */
export function cxFormats(french: boolean, locale: string): CxFormats {
  const loc = locale || (french ? 'fr-FR' : 'en-US');
  const num = (n: number, decimals = 0) => {
    const v = Number(n) || 0;
    try { return v.toLocaleString(loc, { maximumFractionDigits: decimals, minimumFractionDigits: 0 }); } catch { return String(Math.round(v)); }
  };
  const unit = (n: string, u: string) => `${n}${NBSP}${u}`;
  return {
    number: num,
    bytes(bytes) {
      const units = french ? ['o', 'Ko', 'Mo', 'Go', 'To'] : ['B', 'KB', 'MB', 'GB', 'TB'];
      let v = Math.max(0, Number(bytes) || 0), u = 0;
      while (v >= 1024 && u < units.length - 1) { v /= 1024; u++; }
      return unit(num(v, u >= 3 ? 1 : 0), units[u]);
    },
    percent: (n, decimals = 0) => (french ? `${num(n, decimals)}${NNBSP}%` : `${num(n, decimals)}%`),
    date(d, now = new Date()) {
      const at = d instanceof Date ? d : new Date(Number(d));
      if (isNaN(at.getTime())) return '';
      const opts: Intl.DateTimeFormatOptions = { day: 'numeric', month: 'long', ...(at.getFullYear() !== now.getFullYear() ? { year: 'numeric' } : {}) };
      try { return at.toLocaleDateString(loc, opts); } catch { return at.toDateString(); }
    },
    duration(seconds) {
      const s = Math.max(0, Math.floor(Number(seconds) || 0)), d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
      if (d) return `${d}${NBSP}${french ? 'j' : 'd'} ${h}${NBSP}h`;
      if (h) return `${h}${NBSP}h ${m}${NBSP}min`;
      return `${m}${NBSP}min`;
    },
    text: (s) => (french ? cxFrenchSpaces(s) : String(s)),
  };
}
