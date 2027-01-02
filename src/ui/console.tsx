/* The console charter: the look and the controls shared by the console plugins (GameDeck, MediaDeck,
 * ConsoleDeck, NovaHome). This file is the same in each of them (src/ui/console.tsx), as is ./charter.ts (its rules without
 * drawing, which Node runs as they are): a change is made in one and copied to the others.
 * - Colours are the `--cx-*` tokens, always read with a fallback. The player's look (./palettes.ts: a preset — Escales by
 *   default, one hue per place — an ink, a hue of their own…) is put inline on the root of each page by the plugin itself
 *   (useLook, cxLookVars), the same with and without a theme; the windows of Steam get it from one `cx-look` tag kept by
 *   the plugins' shared registry (cxLookJoin). Every fallback is Escales' own value (charter.ts cxAccentTokens), never
 *   Steam's. A plugin writes no colour of its own: `cx.*`, or `cxMix(cx.*, percent)` for a shade of one.
 * - The look is chosen in one section that every plugin shows, alone or not (CxAppearanceSection): « Suivre la console » or
 *   its own setting, the preset, the hues, the ink, the game's colours, the text's size, reduced motion, the density.
 * - A state is an icon in its token colour and a sentence — never ✓ ✕ ⚠ ⏳ written in the text (same icons as GameDeck).
 * - Text: 16 px at least in a full-screen page (cxFont: meta 16, body 18, title 22, h1 32, times --cx-text-scale), a pill
 *   too since kit 4.1; in the Quick Access menu, no size at all — Decky's own components carry Steam's scale. Sentence case
 *   everywhere: no capitals by CSS, no letter-spacing. A word is never cut between two letters: lines break between
 *   words, a word too wide at a syllable with a hyphen (charter.ts cxSoftHyphens, `lang` on the box).
 * - A setting that turns on or off is CxSwitchRow (a line holding CxSwitch): its state by the knob's place and the rail's
 *   colour, never in words. A button of a page is CxButton: an outline at rest, the accent's fill under the focus — never
 *   Steam's grey square.
 * - Widths: a page's content is as wide as its nature allows (cxPageWidth: reading 960, settings 1100, gallery 1180, or full),
 *   never a width of its own.
 * - Focus: the double ring (cx.ring; cx.ringArt on a picture) for an object, the accent's fill (.cx-focus-row) for a line of
 *   a list or a menu, never a glow. A choice in place is cxOn (in the place's hue, never the ring); focused, it wears the ring
 *   too (charter.ts).
 * - Buttons: A validates, B goes really back, X never destroys at once (at most it asks, focus on « Garder »:
 *   confirmDestructive), Y the context (or stops what plays), ≡ the options. The legend is the only help (cxLegend).
 * - Notifications: cxToast, its sound by its importance (`level`), never by its place.
 * - A game's sheet (CxSheet: a scene, one main verb, sections) and its offers (CxOffer: a place, its state, its price or
 *   promotion, one action): the store's one composition, wherever it opens. LB / RB do nothing on a sheet, B gives the focus
 *   back to what had it. A number chosen on a rail is CxSlider, a value among many CxSelect — never Steam's SliderField or
 *   Dropdown in a full-screen page.
 * - An application with rubrics: CxTabs at the top for five rubrics at most, CxRailPage (a rail on the left, the
 *   open rubric always marked by its bar, never drawn as the focus) beyond; the same ink, the same buttons — LB / RB « Rubrique précédente / suivante » —, no
 *   help written in the page and no « ← Retour » beside B.
 * - Every CSS rule below aims at our own classes (`.cx-*`), never at a class of Steam nor of another plugin, and lives in
 *   our own tree (<CxStyle />): it goes away with it. One exception, kept inside our own box: <CxQamPanel>
 *   gives Steam's rows drawn INSIDE a plugin's Quick Access panel the console's focus and sentence-case titles without a
 *   theme — every rule starts with `.cx-qam`, the panel's own box, so nothing outside the plugin's panel changes.
 * - Nothing here runs by itself: no loop, no listener but the window's resize while a page that asked for it is shown
 *   (and four one-shot measures of Steam's top bar when such a page opens), the Quick Access menu's visibility while
 *   the plugin asked for it (cxWatchQuickAccessOpen), and Steam's history of its main window while a plugin is joined to the
 *   look's registry (cxLookJoin: where the player is, for the place's hue). */
import { Component, createContext, isValidElement, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore, type ComponentType, type CSSProperties, type ErrorInfo, type ReactElement, type ReactNode, type RefObject } from 'react';
import { ButtonItem, Field, Focusable, GamepadButton, ModalRoot, Navigation, PanelSectionRow, Spinner, Tabs, findSP, gamepadDialogClasses, gamepadTabbedPageClasses, getGamepadNavigationTrees,
  quickAccessControlsClasses, showModal } from '@decky/ui';
import { toaster } from '@decky/api';
import { FaCheckCircle, FaClock, FaExclamationTriangle, FaTimes } from 'react-icons/fa';
import { french, locale, tr } from '../i18n';
import { refresh as gameNow } from '../game';
import { novaHost, novaSend } from './novaNotify';
import { mainWindow, steamClass, steamSoundNumbers, uiAudio } from './steamInternals';
import { CX_CUSTOM_DEFAULT, CX_GAME_ACCENT_READY, CX_HUES, CX_INK_IDS, CX_INKS, CX_INTENSITY_NAMES, CX_LOOK_DEFAULT, CX_LOOK_TAG, CX_PALETTE_IDS, CX_PALETTES,
  CX_PLACE_ATTR, CX_PLACE_NAMES, CX_PLACES, CX_TEXT_SIZES, cxCustomAccent, cxGameAccent, cxGameAccentNext, cxHueSnap, cxHueTurn, cxLookClean, cxLookColours, cxLookCss, cxLookDiff, cxLookVars,
  cxPlaceHue, cxPlaceOfRoute,
  type CxInkId, type CxIntensity, type CxLook, type CxPaletteId, type CxPlace, type CxTune } from './palettes';
import { CX_BUTTON_CLASS, CX_BUTTON_FOCUS_CLASS, CX_CHIP, CX_DUR, CX_FONT, CX_RUBRIC_LEGEND, CX_SHEET, CX_STORE_WORDS, cxSelectStart, cxSheetPress, cxSliderShare, cxSliderStep, CX_RUBRIC_OPEN_CLASS, CX_SPACE, CX_STEAM_SOUNDS, CX_SWITCH_CLASS, CX_SWITCH_ON_CLASS, CX_TABS_CLASS, CX_WORDS_CSS,
  cxAccentTokens, cxButtonRules, cxDestructivePlan, cxRubricRules, cxRubricStep, cxFocusRules, cxFormats, cxLevelOf, cxLevelSound, cxOnLook, cxPageWidthOf, cxSoftHyphens, cxSoundOf, cxSwitchRules,
  cxTabsRules, type CxButtonKind, type CxDestructive, type CxDestructiveChoice, type CxDurStep, type CxFontRole, type CxLevel, type CxPageNature, type CxSpaceStep, type CxSteamSound } from './charter';

export { CX_CHIP, CX_SHEET, CX_STORE_WORDS, cxSelectStart, cxSheetPress, cxSliderShare, cxSliderStep } from './charter';
export type { CxStoreWord } from './charter';
export { CX_ACCENT_DEFAULT, CX_PLACE_ACCENT_DEFAULT, CX_RING_ART_LIGHT, CX_BUTTON, CX_BUTTON_CLASS, CX_BUTTON_FOCUS_CLASS, CX_DUR, CX_EASE, CX_ERROR_SOUND, CX_FONT, CX_INK_DEFAULT, CX_KIT, CX_MEASURE, CX_ON_ACCENT_DEFAULT, CX_ON_MARK,
  CX_PAGE_WIDTH, CX_RUBRIC_BAR, CX_RUBRIC_LEGEND, CX_RUBRIC_OPEN_CLASS, CX_SHY, CX_SPACE, CX_SWITCH, CX_SWITCH_CLASS, CX_SWITCH_ON_CLASS, CX_TABS_CLASS, CX_TABS_MAX, CX_WORDS_CSS, cxAccentTokens,
  cxDestructivePlan, cxFormats, cxFrenchSpaces, cxLevelOf, cxLevelSound, cxPageWidthOf, cxRubricStep, cxSoftHyphens, cxSoundOf, cxSyllableBreaks, cxTemplateFor } from './charter';
export type { CxButtonKind, CxDestructive, CxDestructiveChoice, CxFontRole, CxFormats, CxLevel, CxPageNature, CxSpaceStep, CxTemplate } from './charter';
export { CX_LOOK_DEFAULT, CX_LOOK_TAG, CX_PALETTE_IDS, CX_PALETTES, CX_PLACE_ATTR, CX_PLACES, cxLookClean, cxLookColours, cxLookCss, cxLookVars, cxPlaceOfRoute } from './palettes';
export type { CxLook, CxPaletteId, CxPlace } from './palettes';

export const CX_CHARTER = 3;
/** The key a toast drawn by the charter carries (cxToast): ConsoleDeck's routing of Decky's toasts lets it through. */
export const CX_TOAST_MARK = 'cxCharter';

/** The accent and what goes with it (ink, the ink over the accent, the place's marks, the ground of a choice in place, the two
 * rings): the look's (useLook, put on the page's root), else Escales' values (charter.ts). */
const ACCENT = cxAccentTokens();
/** Escales on the graphite ink: the value of each token when nothing sets it (./palettes.ts, the base of every preset). */
const BASE = cxLookColours(CX_LOOK_DEFAULT, 'home');
export const cx = {
  ink: ACCENT.ink,
  /** A raised, opaque surface: a panel, a bubble, a window of its own. */
  raised: `var(--cx-raised, ${BASE.raised})`,
  surface: `var(--cx-surface, ${BASE.surface})`,
  surfaceFocus: ACCENT.surfaceFocus,
  line: `var(--cx-line, ${BASE.line})`,
  text: `var(--cx-text, ${BASE.text})`,
  dim: `var(--cx-dim, ${BASE.dim})`,
  accent: ACCENT.accent,
  onAccent: ACCENT.onAccent,
  /** The place's hue: the marks of where one is (the motif under a title, the open rubric, the choice in place, a progress). */
  place: ACCENT.place,
  ok: `var(--cx-ok, ${BASE.ok})`,
  warn: `var(--cx-warn, ${BASE.warn})`,
  error: `var(--cx-error, ${BASE.error})`,
  live: `var(--cx-live, ${BASE.live})`,
  /** The words over `live` (« En direct »). */
  onLive: `var(--cx-on-live, ${BASE.onLive})`,
  radius: 'var(--cx-radius, 14px)',
  radiusSm: 'var(--cx-radius-sm, 10px)',
  ring: ACCENT.ring,
  /** The ring over a picture or a coloured scene (a cover, the home's art): ink inside, light outside. */
  ringArt: ACCENT.ringArt,
  /** The widest line of running text (60 to 65 characters). */
  measure: 'var(--cx-measure, 62ch)',
  /** The console's text size setting (1, 1.15, 1.3; never under 1) and its reduced motion setting (1, or 0). */
  textScale: 'var(--cx-text-scale, 1)',
  motion: 'var(--cx-motion, 1)',
  ease: 'var(--cx-ease, cubic-bezier(.2,.8,.2,1))',
  // Open to a theme too: the dark behind a picture (and its scrims), the white a QR code needs.
  shade: 'var(--cx-shade, #000000)',
  paper: 'var(--cx-paper, #ffffff)',
} as const;
/** A shade of a token: `cxMix(cx.ink, 90)` is the ink at 90 % over what lies under it. */
export const cxMix = (token: string, percent: number) => `color-mix(in srgb, ${token} ${percent}%, transparent)`;
/** The choice in place (filled would mean at once « focus », « chosen » and « main button »): a lighter ground, its words and
 * its edge in the place's hue — never filled. Filled is kept for the one main button of a screen; the focus is the ring. */
export const cxOn = cxOnLook({ surfaceFocus: cx.surfaceFocus, accent: cx.place, edge: `inset 0 0 0 1.5px ${cxMix(cx.place, 55)}` });
/** A size of a full-screen page, given at 1080 lines: scaled down on a smaller screen, never above, never under 13 px
 * (page title 34, row title 22, text 18, meta 15, chip 13). Never in the Quick Access menu, where Decky sizes the text. */
export const cxSize = (px: number) => `clamp(13px, calc(100vh * ${px} / 1080), ${Math.max(13, px)}px)`;
/** A size of a full-screen page, given in CSS pixels at Steam's 844 lines (a 1080p TV, 1500 × 844 in
 * Steam): never under 16 px — cxSize would give 13 px to every size from 12 to 16 there and flatten the hierarchy. Larger on a
 * taller window, in the same proportion (page title 30, section 24, row title 21, text 19, help and meta 16). The pills
 * (.cx-chip) keep their 13 px. cxSize stays for the quick access menu's few own sizes. */
export const CX_PAGE_LINES = 844;
export const CX_PAGE_MIN = 16;
/** Times « Taille du texte » of the console (--cx-text-scale, written by ConsoleDeck › Apparence; 1 without it). */
export const cxPage = (px: number) => {
  const at = Math.max(CX_PAGE_MIN, px);
  return `calc(clamp(${at}px, calc(100vh * ${at} / ${CX_PAGE_LINES}), ${Math.round((at * 1080) / CX_PAGE_LINES)}px) * ${cx.textScale})`;
};

/** How wide a page's content may be, by the nature of the screen (charter.ts CX_PAGE_WIDTH): `maxWidth: cxPageWidth('settings')`
 * is 1100 px; 'reading' 960, 'gallery' 1180, 'full' the whole width. (cxPage, above, is a size of text.) */
export const cxPageWidth = (nature: CxPageNature) => cxPageWidthOf(nature);

/** A text size of a full-screen page by its role: the theme's --cx-fs-* at 844 lines, larger on a taller
 * window in the same proportion, times « Taille du texte » (--cx-text-scale), never under 16 px. */
export const cxFont = (role: CxFontRole) => {
  const px = CX_FONT[role];
  return `max(${CX_PAGE_MIN}px, calc(clamp(var(--cx-fs-${role}, ${px}px), 100vh * ${px} / ${CX_PAGE_LINES}, ${Math.round((px * 1080) / CX_PAGE_LINES)}px) * ${cx.textScale}))`;
};
/** A space of the scale (--cx-space-*): `cxSpace('l')` is 16 px, times the density (--cx-density: 1 « Aérée », 0.85
 * « Compacte »). */
export const cxSpace = (step: CxSpaceStep) => `calc(var(--cx-space-${step}, ${CX_SPACE[step]}px) * var(--cx-density, 1))`;
/** A duration (--cx-dur-*), already times --cx-motion: 0 under « Animations réduites ». */
export const cxDur = (step: CxDurStep = 'base') => `calc(var(--cx-dur-${step}, ${CX_DUR[step]}ms) * ${cx.motion})`;
/** The formats of the plugin's language (charter.ts): `cxFmt.bytes(n)` « 12,8 Go », `cxFmt.date(d)`, `cxFmt.percent(95)`… */
export const cxFmt = cxFormats(french, locale);
/** The language of the words drawn (`lang` of a box of words): Steam's, French or English. */
export const CX_LANG = french ? 'fr' : 'en';
/** The style of a box of words (charter.ts CX_WORDS_CSS): lines break between words, a word only at its soft hyphens, a
 * word with no syllable that fits as the last resort. */
export const CX_WORDS: CSSProperties = { overflowWrap: 'break-word', wordBreak: 'normal', hyphens: 'manual', WebkitHyphens: 'manual' } as CSSProperties;
/** A label or a title given as text, with soft hyphens at the syllables of its long words (charter.ts cxSoftHyphens); any
 * other node as it is. */
export const cxWords = (node: ReactNode): ReactNode => (typeof node === 'string' ? cxSoftHyphens(node) : node);

export type CxTone = 'ok' | 'warn' | 'error' | 'busy' | 'info';
export const toneColor = (tone: CxTone) => ({ ok: cx.ok, warn: cx.warn, error: cx.error, busy: cx.accent, info: cx.dim })[tone];
const ICONS: Record<CxTone, ComponentType<{ style?: CSSProperties }> | null> = { ok: FaCheckCircle, warn: FaExclamationTriangle, error: FaTimes, busy: FaClock, info: null };

/** The size of a pill (.cx-chip, CxChip): 16 px since kit 4.1, as every other text of a full-screen page (charter.ts
 * CX_CHIP: 13 px was the one exception, too small at 3 m), in 24 px of height. A pill is a short label in bold on its own
 * ground, read at a glance like an icon; a sentence is never a pill. */
export const CX_CHIP_PX = CX_CHIP.px;
// Focus of our own Focusables, always with `noFocusRing`, and `className="cx-item"` for the movement. An object (a card, a
// tile, a button): `focusClassName="cx-focus"` (lifts), "cx-focus-grow" (grows) or "cx-focus-flat" (a block of text: no
// movement) — the double ring; "cx-focus-art" on a picture (the light ring). A line of a list or a menu: "cx-focus-row",
// the mint fill (it wins over the row's own ground and colour). Scroll bars: "cx-scroll". Durations and easing are the
// tokens (0 under « Animations réduites »). The four rings come last, from charter.ts (cxFocusRules): they add cxOn's edge.
export const CX_CSS = `
.cx-item{transition:transform ${cxDur('base')} ${cx.ease},box-shadow ${cxDur('base')} ${cx.ease},background-color ${cxDur('base')} ease;}
.cx-focus-row{background-color:${cx.accent} !important;color:${cx.onAccent} !important;}
.cx-scroll{scrollbar-width:none;}
.cx-scroll::-webkit-scrollbar{display:none;}
.cx-chip{display:inline-flex;align-items:center;gap:6px;font-size:${CX_CHIP_PX}px;font-weight:700;line-height:${CX_CHIP.lineHeight};padding:${CX_CHIP.padY}px ${CX_CHIP.padX}px;border-radius:999px;white-space:nowrap;}
.cx-line{display:flex;align-items:flex-start;gap:.5em;min-width:0;${CX_WORDS_CSS}}
${cxFocusRules(cx)}
${cxSwitchRules({ text: cx.text, accent: cx.accent, onAccent: cx.onAccent, pale: cxMix(cx.text, 18), paleOnAccent: cxMix(cx.onAccent, 28), dur: cxDur('base'), ease: cx.ease })}
${cxButtonRules({ text: cx.text, accent: cx.accent, onAccent: cx.onAccent, place: cx.place, error: cx.error, pale: cxMix(cx.text, 40), surfaceFocus: cx.surfaceFocus, accentShade: cxMix(cx.accent, 22),
  ringArt: cx.ringArt, dur: cxDur('base'), ease: cx.ease })}
${cxRubricRules({ place: cx.place, onAccent: cx.onAccent })}
.cx-offer.cx-focus-row .cx-figure{color:inherit !important;}
.cx-offer.cx-focus-row .cx-offer-state{color:inherit !important;opacity:.8;}
.cx-sheet .cx-stop.cx-focus-flat{background-color:transparent;}
.cx-sheet .cx-stop-art.cx-focus-art{transform:none;}
.cx-sheet-main[data-away]{background:${cxMix(cx.accent, 22)} !important;border-color:transparent !important;color:${cx.accent} !important;}
.cx-sheet-main[data-away] *{color:${cx.accent} !important;fill:${cx.accent} !important;}
.cx-slider-rail{position:relative;display:block;width:200px;height:8px;border-radius:999px;background:color-mix(in srgb, currentColor 22%, transparent);}
.cx-slider-fill{position:absolute;left:0;top:0;bottom:0;border-radius:999px;background:${cx.accent};}
.cx-slider-knob{position:absolute;top:50%;width:20px;height:20px;margin:-10px 0 0 -10px;border-radius:50%;background:${cx.text};box-shadow:0 0 0 3px ${cx.ink};}
.cx-focus-row .cx-slider-fill{background:currentColor;}
.cx-focus-row .cx-slider-knob{background:currentColor;box-shadow:0 0 0 3px ${cx.accent};}`;
/** Our rules, in our own tree: put it once in a page or a panel that uses the classes above. */
export function CxStyle() { return <style>{CX_CSS}</style>; }

/** The icon of a tone, in its token colour (inline, before a sentence). */
export function CxIcon({ tone }: { tone: CxTone }) {
  if (tone === 'busy' && Spinner) return <Spinner aria-hidden="true" data-cx-icon={tone} style={{ flex: '0 0 auto', width: '1.1em', height: '1.1em', color: cx.accent }} />;
  const Icon = ICONS[tone];
  return Icon ? <Icon aria-hidden="true" data-cx-icon={tone} style={{ flex: '0 0 auto', color: toneColor(tone), marginTop: '.15em' }} /> : null;
}

/** One state: icon, token colour, sentence; `detail` in the dim colour under it. Inline, so that it fits in a label. */
export function CxStatus({ tone = 'info', label, detail, children, style }: { tone?: CxTone; label?: ReactNode; detail?: ReactNode; children?: ReactNode; style?: CSSProperties }) {
  return (
    <span role={tone === 'error' ? 'alert' : 'status'} data-cx-status={tone} className="cx-line" lang={CX_LANG} style={style}>
      <CxIcon tone={tone} />
      <span style={{ minWidth: 0 }}>
        {label ?? children}
        {detail ? <span style={{ display: 'block', color: cx.dim }}>{detail}</span> : null}
      </span>
    </span>
  );
}

// ---- rows of a Quick Access panel: Decky's own components, the theme's sizes ------------------------------------------

/** A state in one row: its icon and sentence, what it means under it, the technical part folded under « Détails ». */
export function CxStatusRow({ tone, label, description, details, children }: { tone: CxTone; label: ReactNode; description?: ReactNode; details?: ReactNode; children?: ReactNode }) {
  return <>
    <PanelSectionRow><Field label={<CxStatus tone={tone} label={label} />} description={description}>{children}</Field></PanelSectionRow>
    {details ? <CxMore>{details}</CxMore> : null}
  </>;
}

/** Waiting for something: Steam's spinner and a sentence (« Lecture de l’état… »). */
export function CxBusy({ label, description }: { label: ReactNode; description?: ReactNode }) {
  return <CxStatusRow tone="busy" label={label} description={description} />;
}

/** Nothing to show: a sentence, a hint, one button at most. */
export function CxEmpty({ title, hint, action }: { title: ReactNode; hint?: ReactNode; action?: { label: string; onClick: () => void } }) {
  return <>
    <PanelSectionRow><Field label={title} description={hint} /></PanelSectionRow>
    {action ? <PanelSectionRow><ButtonItem layout="below" onClick={action.onClick}>{action.label}</ButtonItem></PanelSectionRow> : null}
  </>;
}

/** Something went wrong: what happens and what to do, « Réessayer », the code and the log folded. */
export function CxError({ title, hint, retry, details }: { title: ReactNode; hint?: ReactNode; retry?: () => void; details?: ReactNode }) {
  return <>
    <CxStatusRow tone="error" label={title} description={hint} />
    {retry ? <PanelSectionRow><ButtonItem layout="below" onClick={retry}>{tr('Réessayer', 'Try again')}</ButtonItem></PanelSectionRow> : null}
    {details ? <CxMore>{details}</CxMore> : null}
  </>;
}

/** « Détails » folded: what a player does not need to read (version, system, log, code) is one press away. GameDeck's
 * form: the label on the left, « ▾ » at the end of the line (« ▴ » once open) — a row that unfolds, not a
 * centred button with « ▸ ». */
export function CxMore({ title, children }: { title?: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const name = title || tr('Détails', 'Details');
  return <>
    <PanelSectionRow><ButtonItem layout="below" data-cx-more aria-expanded={open} onClick={() => setOpen(!open)}>
      <span style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1em', width: '100%', textAlign: 'left' }}>
        <span style={{ minWidth: 0 }}>{name}</span><span aria-hidden="true" style={{ flex: '0 0 auto', opacity: 0.8 }}>{open ? '▴' : '▾'}</span>
      </span></ButtonItem></PanelSectionRow>
    {open ? children : null}
  </>;
}

/** A plain line of « Détails »: a label and its value or explanation. */
export function CxDetail({ label, children }: { label: ReactNode; children?: ReactNode }) {
  return <PanelSectionRow><Field label={label} description={children} /></PanelSectionRow>;
}

// ---- pieces of a full-screen page ----------------------------------------------------------------------------------------

/** A section of a full-screen page: its title at --cx-fs-title, in sentence case (never capitals by CSS,
 * never letter-spaced), then its rows. Decky's PanelSection stays in the Quick Access menu. */
export function CxSection({ title, children, style }: { title?: ReactNode; children: ReactNode; style?: CSSProperties }) {
  return <section data-cx-section="" style={{ margin: `${cxSpace('xl')} 0 0`, ...style }}>
    {title ? <h2 style={{ margin: `0 0 ${cxSpace('m')}`, fontSize: cxFont('title'), fontWeight: 700, lineHeight: 1.25, color: cx.text,
      textTransform: 'none', letterSpacing: 0 }}>{title}</h2> : null}
    <div data-cx-rows="" style={{ display: 'flex', flexDirection: 'column', gap: cxSpace('s') }}>{children}</div>
  </section>;
}

/** Brings a row that takes the focus into view (a row of choices with its whole block), with its section's title when it
 * is the section's first row that takes the focus (reached by ▲, the row would otherwise come in alone and the title of its
 * section stay under Steam's top bar). The row first, then — once Steam's own scroll and ours have ended — the page is moved down until
 * the title shows under its `scroll-padding-top`, never so far that the row leaves the page (a `scroll-margin-top` was
 * not followed by Steam's window). */
export const CX_TITLE_LIFT_MS = 380;
export function cxShowRow(el: any, smooth = true): void {
  try {
    const box = el?.closest?.('[data-cx-choices]') || el;
    box?.scrollIntoView?.({ block: 'nearest', behavior: smooth ? 'smooth' : 'auto' });
    const rows = box?.parentElement;
    if (!rows?.hasAttribute?.('data-cx-rows')) return;
    for (let s = box.previousElementSibling; s; s = s.previousElementSibling) {
      if (s.matches?.('.Focusable') || s.querySelector?.('.Focusable')) return;     // not the first row that takes the focus
    }
    const title = rows.previousElementSibling as HTMLElement | null;
    const win = box.ownerDocument?.defaultView;
    if (!title || !win) return;
    const lift = () => {
      let pane = rows.parentElement as HTMLElement | null;
      while (pane && !/(auto|scroll)/.test(win.getComputedStyle(pane).overflowY)) pane = pane.parentElement;
      if (!pane) return;
      const view = pane.getBoundingClientRect();
      const top = view.top + (parseFloat(win.getComputedStyle(pane).scrollPaddingTop) || 0);
      const over = title.getBoundingClientRect().top - top;                 // < 0: the title is above what shows
      const room = view.bottom - box.getBoundingClientRect().bottom;        // how far the row may go down and still show
      if (over < 0 && room > 0) pane.scrollBy({ top: Math.max(over, -room), behavior: smooth ? 'smooth' : 'auto' });
    };
    if (smooth) win.setTimeout(lift, CX_TITLE_LIFT_MS); else lift();
  } catch { /* left where it is */ }
}

/** One row of a full-screen page: its label (--cx-fs-body), what it means under it (--cx-fs-meta, 16 px at least, as wide as
 * --cx-measure), its control on the right. With `onActivate`, the row itself takes the focus — a line of a list: the mint
 * fill, its words in the colour the fill gives (the description is the same colour, a little lighter: never a fixed grey
 * that the fill would hide). Without it, the control inside takes the focus (a Toggle, a DialogButton). */
export function CxRow({ label, description, children, onActivate, legend, autoFocus, style, icon, className, props }: { label: ReactNode; description?: ReactNode;
  children?: ReactNode; onActivate?: () => void; legend?: Parameters<typeof cxLegend>[0]; autoFocus?: boolean; style?: CSSProperties;
  /** An icon before the words, in the accent (the colour the fill gives once focused). */
  icon?: ReactNode;
  /** The row's own classes beside `cx-item` (a page's aims). */
  className?: string;
  /** Other props of the row's Focusable (`onGamepadDirection`, `onButtonDown`, `data-*`…). */
  props?: Record<string, any> }) {
  const look: CSSProperties = { display: 'flex', alignItems: 'center', gap: cxSpace('l'), padding: `${cxSpace('m')} ${cxSpace('l')}`,
    borderRadius: cx.radius, background: cx.surface, color: cx.text, minWidth: 0, ...style };
  const words = <span lang={CX_LANG} style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: cxSpace('xs'), ...CX_WORDS }}>
    <span style={{ fontSize: cxFont('body'), fontWeight: 600, lineHeight: 1.3, textTransform: 'none', letterSpacing: 0 }}>{label}</span>
    {description ? <span style={{ fontSize: cxFont('meta'), lineHeight: 1.4, opacity: 0.74, maxWidth: cx.measure }}>{description}</span> : null}
  </span>;
  const control = children ? <span style={{ flex: '0 0 auto' }}>{children}</span> : null;
  const mark = icon ? <span aria-hidden="true" data-cx-row-icon="" style={{ flex: '0 0 auto', display: 'grid', placeItems: 'center', width: '1.4em', fontSize: cxFont('title'), color: onActivate ? 'currentColor' : cx.accent }}>{icon}</span> : null;
  if (!onActivate) return <div data-cx-row="" className={className} style={look}>{mark}{words}{control}</div>;
  const classes = (className || '').split(/\s+/).filter(Boolean);
  return <Focusable {...props} data-cx-row="" className={classes.includes('cx-item') ? classes.join(' ') : [...classes, 'cx-item'].join(' ')} focusClassName="cx-focus-row" noFocusRing autoFocus={autoFocus} onActivate={onActivate}
    onGamepadFocus={(e: any) => { cxShowRow(e?.currentTarget); props?.onGamepadFocus?.(e); }} {...cxLegend(legend || {})} style={look}>{mark}{words}{control}</Focusable>;
}

/** The one drawing of a switch (charter.ts cxSwitchRules, in CxStyle): a rail and its knob, the state by the knob's place
 * and the rail's colour — never a word. Not focusable itself: the line that holds it is the stop (CxSwitchRow). `label`:
 * what it turns on or off, said to Steam's screen reader. */
export function CxSwitch({ on, label }: { on: boolean; label?: string }) {
  return <span className={on ? `${CX_SWITCH_CLASS} ${CX_SWITCH_ON_CLASS}` : CX_SWITCH_CLASS} data-on={on ? 'true' : 'false'} role="switch" aria-checked={on} aria-label={label} />;
}

/** A setting that turns on or off, as a line of a full-screen page: the whole line is one stop, A turns it over, and
 * Steam's legend says which way (« Activer » / « Désactiver »). The state is on the switch, never in words. */
export function CxSwitchRow({ label, description, on, onChange, autoFocus, disabled, icon, className, props }: { label: ReactNode; description?: ReactNode; on: boolean;
  onChange: (on: boolean) => void; autoFocus?: boolean; disabled?: boolean; icon?: ReactNode; className?: string; props?: Record<string, any> }) {
  return <CxRow label={label} description={description} autoFocus={autoFocus} style={disabled ? { opacity: 0.55 } : undefined} icon={icon} className={className}
    props={{ ...props, 'data-on': on }}
    onActivate={() => { if (!disabled) onChange(!on); }} legend={{ ok: disabled ? '' : on ? tr('Désactiver', 'Turn off') : tr('Activer', 'Turn on') }}>
    <CxSwitch on={on} label={typeof label === 'string' ? label : undefined} />
  </CxRow>;
}

/** The one button of a full-screen page (charter.ts cxButtonRules): an outline at rest, the accent's fill under the focus,
 * the same with and without a theme — never Steam's grey DialogButton. `kind`: 'main' for the one main button of a screen
 * (filled with the accent at rest too, its focus the light ring, receding while a neighbour of its row has the focus), 'danger' for a destructive one (in the error's colour), 'plain' otherwise. `on`: a button that
 * is a choice in place (a filter, a mode), drawn as cxOn. `disabled`: dimmed, A does nothing and the legend says nothing.
 * Its words in Steam's legend: `legend.ok`, else the button's own words. Other props go to its Focusable (`data-*`). */
export function CxButton({ children, onClick, kind = 'plain', on, disabled, autoFocus, icon, legend, size = 'body', className, style, ...rest }: {
  children: ReactNode; onClick?: () => void; kind?: CxButtonKind; on?: boolean; disabled?: boolean; autoFocus?: boolean; icon?: ReactNode;
  legend?: Parameters<typeof cxLegend>[0]; size?: 'body' | 'meta'; className?: string; style?: CSSProperties } & Record<string, any>) {
  const ok = disabled ? '' : legend?.ok ?? (typeof children === 'string' ? children : undefined);
  return <Focusable {...rest} className={className ? `cx-item ${CX_BUTTON_CLASS} ${className}` : `cx-item ${CX_BUTTON_CLASS}`} focusClassName={CX_BUTTON_FOCUS_CLASS} noFocusRing
    autoFocus={autoFocus} data-cx-button={kind} data-on={on === undefined ? undefined : on ? 'true' : 'false'} aria-pressed={on === undefined ? undefined : on}
    aria-disabled={disabled ? 'true' : undefined} onActivate={() => { if (!disabled) onClick?.(); }} {...cxLegend({ ...legend, ok })}
    style={{ fontSize: cxFont(size), ...style }}>
    {icon ? <span aria-hidden="true" style={{ flex: '0 0 auto', display: 'inline-flex' }}>{icon}</span> : null}
    <span lang={CX_LANG} style={{ minWidth: 0, ...CX_WORDS }}>{cxWords(children)}</span>
  </Focusable>;
}

/** A full-screen page that breaks (an error while drawing it, after a change of Steam) does not show Decky's red page nor a
 * blank screen: `fallback` when given (NovaHome: Steam's own home), else a short page of the charter — what happened, A
 * « Réessayer », B back. `onError` once per error (a notification, the log). */
export class CxErrorBoundary extends Component<{ name: string; children?: ReactNode; fallback?: (retry: () => void) => ReactNode; onError?: (e: unknown) => void }, { error: unknown }> {
  state: { error: unknown } = { error: null };
  static getDerivedStateFromError(error: unknown) { return { error: error ?? new Error('unknown') }; }
  componentDidCatch(error: unknown, info: ErrorInfo) {
    try { console.error(`[${this.props.name}] page error`, error, info?.componentStack); } catch { /* no console */ }
    try { this.props.onError?.(error); } catch { /* the page stays */ }
  }
  retry = () => this.setState({ error: null });
  render() {
    if (!this.state.error) return this.props.children ?? null;
    if (this.props.fallback) return this.props.fallback(this.retry);
    const back = () => { try { Navigation.NavigateBack(); } catch { /* stays */ } };
    return <Focusable onCancelButton={back} {...cxLegend({ cancel: tr('Retour', 'Back') })}
      style={{ position: 'fixed', inset: 0, zIndex: 10, background: cx.ink, color: cx.text, display: 'flex', flexDirection: 'column', justifyContent: 'center',
        gap: cxSpace('l'), padding: `0 ${cxSpace('page')}`, boxSizing: 'border-box' }}>
      <CxStyle />
      <div data-cx-page-error="" style={{ fontSize: cxFont('h1'), fontWeight: 800 }}>{tr('Cette page n’a pas pu s’afficher', 'This page could not be shown')}</div>
      <div style={{ fontSize: cxFont('body'), color: cx.dim, maxWidth: cx.measure, lineHeight: 1.45 }}>
        {tr(`${this.props.name} a rencontré une erreur en la dessinant. Le reste de la console n’est pas touché.`, `${this.props.name} ran into an error while drawing it. The rest of the console is not affected.`)}</div>
      <Focusable flow-children="row" style={{ display: 'flex', gap: cxSpace('m') }}>
        <CxButton kind="main" autoFocus onClick={this.retry}>{tr('Réessayer', 'Try again')}</CxButton>
        <CxButton onClick={back}>{tr('Revenir', 'Go back')}</CxButton>
      </Focusable>
    </Focusable>;
  }
}
/** A route's component wrapped in CxErrorBoundary: `routerHook.addRoute(path, cxSafeRoute('ConsoleDeck', Page))`. */
export function cxSafeRoute<P extends object>(name: string, Page: ComponentType<P>, onError?: (e: unknown) => void): ComponentType<P> {
  const Safe = (props: P) => <CxErrorBoundary name={name} onError={onError}><Page {...props} /></CxErrorBoundary>;
  return Safe;
}

/** A pill of 13 px: a tone colours it; `fill` paints it (a token: « En direct » on `cx.live`). */
export function CxChip({ tone, fill, children, style }: { tone?: CxTone; fill?: string; children: ReactNode; style?: CSSProperties }) {
  const look: CSSProperties = fill ? { background: fill, color: fill === cx.accent ? cx.onAccent : fill === cx.live ? cx.onLive : cx.text }
    : { background: cxMix(cx.shade, 72), color: tone ? toneColor(tone) : cx.text };
  return <span className="cx-chip" data-cx-chip={tone || 'plain'} style={{ ...look, ...style }}>{children}</span>;
}

/** Steam's top bar over a page: how far down it reaches (0 when it is hidden). Steam's own class for it, on both clients
 * (steamInternals.steamClass: its table on the old one, the known hashes on the new one); else whatever lies across the
 * top edge, outside the page itself. */
export function cxTopBar(root: HTMLElement | null): number {
  if (!root) return 0;
  const doc = root.ownerDocument, H = doc.defaultView?.innerHeight || 1080, W = doc.defaultView?.innerWidth || 1920;
  try {
    const headerClass = steamClass('header_Header', doc);
    if (headerClass) {
      const bar = doc.querySelector('.' + headerClass) as HTMLElement | null;
      // a bar found but still hidden (a home page may hide it; it comes back a moment after the page opens) is looked for
      // again below instead of counting as « no bar »
      if (bar) { const r = bar.getBoundingClientRect(); if (r.height > 0 && r.bottom > 0 && r.bottom < H / 4) return Math.round(r.bottom); }
    }
  } catch { /* looked for below */ }
  let edge = 0;
  try {
    for (const el of doc.elementsFromPoint(W / 2, 2) as HTMLElement[]) {
      if (root.contains(el) || el === doc.body || el === doc.documentElement) continue;
      const r = el.getBoundingClientRect();
      if (r.top <= 2 && r.height > 0 && r.height < H / 4) edge = Math.max(edge, r.bottom);
    }
  } catch { /* nothing measured */ }
  return Math.round(edge);
}
/** The same, kept up to date while the page is shown: measured when it opens, on the next frame, a few times more while
 * Steam's bar settles, and when the window changes size. `ready`: false while the page has not drawn its root yet (it is
 * measured once it has). */
export const CX_TOP_BAR_LATER = [150, 500, 1200, 3000];
export function useCxTopBar(root: RefObject<HTMLElement>, ready = true): number {
  const [top, setTop] = useState(0);
  useEffect(() => {
    const el = root.current; if (!el) return;
    const measure = () => setTop((t) => { const n = cxTopBar(el); return n === t ? t : n; });
    measure();
    const win = el.ownerDocument.defaultView;
    const frame = win?.requestAnimationFrame(measure);
    // The page may open while a home page still hides Steam's bar: measured 0, the title would go under
    // the bar once it comes back. Measured again while the bar settles (a handful of one-shot timers, no loop).
    const later = CX_TOP_BAR_LATER.map((ms) => win?.setTimeout(measure, ms));
    win?.addEventListener('resize', measure);
    return () => {
      if (frame !== undefined) win?.cancelAnimationFrame(frame);
      later.forEach((t) => t !== undefined && win?.clearTimeout(t));
      win?.removeEventListener('resize', measure);
    };
  }, [ready]);
  return top;
}
/** Room kept above what the focus brings into view, in a page that scrolls (`scroll-padding-top`): a row reached by ▲ is
 * never drawn flush against the top edge, where Steam's bar may still be settling. The root itself is moved by `top`. */
export const CX_SCROLL_TOP = 24;

// ---- the template of an application ---------------------------------------------------------------------------------------
// A full-screen application with rubrics takes one of two forms (charter.ts, cxTemplateFor): tabs at the top for five
// rubrics at most (CxTabs: Steam's own row, LB / RB moving between them), a rail on the left beyond (CxRailPage). Both:
// the ink of the console behind, B back where the player came from, LB / RB « Rubrique précédente / suivante » in Steam's
// legend, no help written in the page, no « ← Retour » beside B.

/** A rubric: its words (the console's lexicon) and its icon (Font Awesome). `away`: a line of the
 * rail that opens another place (a page of Steam, of another plugin) rather than a rubric of the page — LB / RB pass it by,
 * it is never the open one, A on it is `onPick` and its legend `ok` (« Ouvrir dans Steam »). */
export type CxRubric = { id: string; label: string; icon?: ComponentType<{ style?: CSSProperties }>; away?: boolean; ok?: string;
  /** A space before the line (`--cx-space-l`, no rule), to keep the rail's families apart. */
  gap?: boolean;
  /** A pill of 13 px at the end of the line, only when something there asks for attention (« Prêtes »,
   * « Pile 20 % »), never a count. */
  chip?: { tone?: CxTone; text: string } | null };
/** The rubrics LB / RB move between: not the lines that open another place. */
export const cxRubricIds = (rubrics: readonly CxRubric[]) => rubrics.filter((r) => !r.away).map((r) => r.id);
/** The rail's width, at Steam's 844 lines. */
export const CX_RAIL_WIDTH = 264;

/** The head of a page: its place's name (--cx-fs-h1), the place's short line under it (--cx-place) — the one motif of the screen — and
 * the product in a smaller, paler line: the place first (« Catalogue »), the product's name after (« GameDeck »). `mark`: an
 * emblem before the name. A name with a word too wide for the rail is drawn smaller, down to CX_HEAD_LEAST, so that it stays whole (« Découvrir » in a
 * window of 1080 lines); only past that does the word break at a syllable, with a hyphen (« Téléchar-gements »). */
export const CX_HEAD_LEAST = 24;
/** The share of its size a head's name is drawn at: 1 when its widest word holds in `room`. */
export const cxHeadFit = (widest: number, room: number, size: number, least = CX_HEAD_LEAST) => (!(room > 0) || !(size > 0) || widest <= room ? 1 : Math.min(1, Math.max(least / size, Math.floor((room / widest) * 1000) / 1000 - 0.004)));
/** Measures a name as it is drawn (its words laid out whole) and sizes it (--cx-head-fit): by the box's own observer, after the layout and before
 * the paint — never a layout asked in the frame that opens the page. Returns the stop. */
function cxFitHead(h1: HTMLElement | null): (() => void) | undefined {
  const view = h1?.ownerDocument?.defaultView as any;
  if (!h1 || typeof view?.ResizeObserver !== 'function') return undefined;
  const fit = () => {
    const was = h1.style.whiteSpace;
    try {
      h1.style.setProperty('--cx-head-fit', '1'); h1.style.whiteSpace = 'nowrap';
      let widest = 0, mark = 0;
      const doc = h1.ownerDocument, texts = doc.createTreeWalker(h1, 4), range = doc.createRange(), st = view.getComputedStyle(h1);
      for (let t = texts.nextNode(); t; t = texts.nextNode()) for (const w of String(t.nodeValue).matchAll(/\S+/g)) {
        range.setStart(t, w.index!); range.setEnd(t, w.index! + w[0].length);
        widest = Math.max(widest, range.getBoundingClientRect().width);
      }
      for (const e of Array.from(h1.children) as HTMLElement[]) if (!e.textContent) mark += e.getBoundingClientRect().width + (parseFloat(st.columnGap) || 0);
      h1.style.setProperty('--cx-head-fit', String(cxHeadFit(widest, h1.clientWidth - mark, parseFloat(st.fontSize))));
    } catch { /* as the kit writes it: at a syllable */ } finally { h1.style.whiteSpace = was; }
  };
  let on = true;
  const watch = new view.ResizeObserver(() => { if (on) fit(); });
  watch.observe(h1);
  // (other letters in the same box tell nobody)
  h1.ownerDocument.fonts?.ready?.then?.(() => { if (on && h1.isConnected) fit(); }, () => undefined);
  return () => { on = false; watch.disconnect(); };
}
export function CxPageHead({ title, sub, mark, style }: { title: ReactNode; sub?: ReactNode; mark?: ReactNode; style?: CSSProperties }) {
  const name = useRef<HTMLHeadingElement>(null);
  useEffect(() => cxFitHead(name.current), [title]);
  return <header data-cx-head="" style={{ display: 'flex', flexDirection: 'column', gap: cxSpace('s'), minWidth: 0, ...style }}>
    <h1 ref={name} lang={CX_LANG} style={{ margin: 0, display: 'flex', alignItems: 'center', gap: cxSpace('m'), fontSize: `calc(${cxFont('h1')} * var(--cx-head-fit, 1))`, fontWeight: 800, lineHeight: 1.15,
      color: cx.text, textTransform: 'none', letterSpacing: 0, ...CX_WORDS }}>{mark}{cxWords(title)}</h1>
    <div style={{ display: 'flex', alignItems: 'center', gap: cxSpace('m') }}>
      <span aria-hidden="true" data-cx-motif="" style={{ display: 'inline-block', width: 26, height: 3, borderRadius: 2, background: cx.place, flex: '0 0 auto' }} />
      {sub ? <span style={{ fontSize: cxFont('meta'), color: cx.dim, lineHeight: 1.3 }}>{sub}</span> : null}
    </div>
  </header>;
}

/** What LB / RB do in both forms: the rubric before or after the open one (none past the ends), for a Focusable's
 * `onButtonDown`; the press is taken so that nothing under the page moves too. */
export function cxRubricBumpers(ids: readonly string[], open: string, pick: (id: string) => void) {
  return (e: any) => {
    const b = Number(e?.detail?.button);
    if (b !== GamepadButton.BUMPER_LEFT && b !== GamepadButton.BUMPER_RIGHT) return;
    try { e.preventDefault?.(); e.stopPropagation?.(); } catch { /* a plain event */ }
    const next = cxRubricStep(ids, open, b === GamepadButton.BUMPER_LEFT ? -1 : 1);
    if (next) pick(next);
  };
}
/** Steam's legend for the bumpers, the same in both forms. */
export const cxRubricLegend = () => cxLegend({ lb: tr(...CX_RUBRIC_LEGEND.lb), rb: tr(...CX_RUBRIC_LEGEND.rb) });

/** The first control of a box in the page's order: the first `.Focusable` (Steam's class of a focusable element) that holds
 * no other one and is drawn. Null when there is none. */
export function cxFirstControl(box: Element | null): HTMLElement | null {
  if (!box) return null;
  try {
    for (const el of Array.from(box.querySelectorAll('.Focusable')) as HTMLElement[]) {
      if (el.querySelector('.Focusable')) continue;                       // a box of rows: its rows come after it
      const drawn = typeof el.getClientRects === 'function' ? el.getClientRects().length > 0 : true;
      if (drawn) return el;
    }
  } catch { /* no DOM */ }
  return null;
}

/** The focus goes into a box (the open rubric's content): its first control, through Steam's navigation tree.
 * The first control in the page's order — Steam's BFocusFirstChild gives back the child that had the focus last, a row in
 * the middle; it stays the way when no control is found. */
export function cxFocusInto(box: Element | null): boolean {
  if (cxTakeFocus(cxFirstControl(box), '')) return true;
  const node = cxNavNode(box, '');
  if (!node) return false;
  const now = Number(node.m_Tree?.m_Controller?.NavigationSource?.m_currentValue?.eActivationSourceType);
  const source = now > 0 ? now : CX_FOCUS_SOURCE;
  try { if (typeof node.BFocusFirstChild === 'function' && node.BFocusFirstChild(source)) return true; } catch { /* below */ }
  try { return typeof node.BTakeFocus === 'function' && node.BTakeFocus(source) !== false; } catch { return false; }
}

/** Steam's ▶ and ◀ of the D-pad (@decky/ui GamepadButton.DIR_RIGHT, DIR_LEFT), read from Decky when it has them. */
export const CX_DIR_RIGHT = (() => { const n = Number((GamepadButton as any)?.DIR_RIGHT); return Number.isFinite(n) ? n : 12; })();
export const CX_DIR_LEFT = (() => { const n = Number((GamepadButton as any)?.DIR_LEFT); return Number.isFinite(n) ? n : 11; })();

/** The rail of an application: the head (the place, the motif, the product), then one line per rubric. A line takes the
 * mint fill in focus (a line of a menu); the open rubric is always marked, and never as the focus — the accent's bar on its
 * left edge, its words in the accent and in bold, on the rail's own ground (charter.ts cxRubricRules) — even while the focus
 * is in its content. The page opens with the focus on the open
 * rubric's line: Steam gave none before the first press.
 * As in Steam's own settings, the rubric whose line takes the focus opens, so that what shows on the right is always the
 * focused line's rubric: `onFocusLine` is told every line that takes the focus ('' for a line to another place, then the
 * line's own id), else
 * `onPick` the rubric to open. ▶ goes into the focused rubric only: on the open one, into its
 * content (`onEnter`); on a line whose rubric is not open yet, it opens it and the focus stays on the line; on a line that
 * opens another place (`away`), it does nothing. It never falls into the page of another rubric. A does the same as ▶, and
 * opens the other place on an `away` line. */
/** Room kept under what the focus brings into view, in a page that scrolls (`scroll-padding-bottom`): Steam's legend
 * (« LB RB Rubriques · A · B », about 48 px from the bottom) never covers the line or the row the player is on; and the
 * room left at the end of a column for its last line to come up that far. */
export const CX_SCROLL_BOTTOM = 96;
export const CX_SCROLL_END = 128;
/** A line of the rail that takes the focus comes into view above Steam's legend (the column's `scroll-padding-bottom`);
 * the first one brings the head of the page back with it (the place's name, its motif) when the head scrolls too. */
export function cxShowLine(el: any, first: boolean): void {
  try {
    const head = first ? el?.closest?.('[data-cx-rail]')?.querySelector?.('[data-cx-head]') : null;
    (head || el)?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
  } catch { /* left where it is */ }
}
/** `scroll`: the lines scroll by themselves under the head, which never moves — the place's name is always read whole (it was
 * cut in half by the console's bar on the last rubrics). Without it, the box around the rail scrolls all of it. */
export function CxRail({ title, sub, mark, rubrics, open, onPick, onFocusLine, onEnter, railRef, scroll, children }: { title?: ReactNode; sub?: ReactNode; mark?: ReactNode;
  rubrics: readonly CxRubric[]; open: string; onPick: (id: string) => void; onFocusLine?: (id: string, line: string) => void; onEnter?: () => void; railRef?: RefObject<HTMLElement>;
  scroll?: boolean; children?: ReactNode }) {
  return <aside ref={railRef as any} data-cx-rail="" style={{ display: 'flex', flexDirection: 'column', gap: scroll ? 0 : cxSpace('xl'), minWidth: 0, boxSizing: 'border-box', ...(scroll ? { flex: '1 1 0', minHeight: 0 } : {}) }}>
    {title ? <CxPageHead title={title} sub={sub} mark={mark} style={scroll ? { flex: '0 0 auto', padding: `${cxSpace('xl')} ${cxSpace('l')} ${cxSpace('m')} ${cxSpace('xl')}` } : undefined} /> : null}
    <Focusable data-cx-rubrics="" flow-children="column" {...(scroll ? { className: 'cx-scroll', 'data-cx-rail-scroll': '' } : {})} style={{ display: 'flex', flexDirection: 'column', gap: cxSpace('xs'),
      ...(scroll ? { flex: '1 1 0', minHeight: 0, overflowY: 'auto', scrollPaddingTop: CX_SCROLL_TOP, scrollPaddingBottom: CX_SCROLL_BOTTOM, boxSizing: 'border-box',
        padding: `${cxSpace(title ? 'm' : 'xl')} ${cxSpace('l')} ${CX_SCROLL_END}px ${cxSpace('xl')}` } : {}) }}>
      {rubrics.map(({ id, label, icon: Icon, away, ok, gap, chip }) => {
        const on = id === open && !away;
        // true: Steam does not move the focus (▶ handled here); false: Steam moves it (▲ ▼ ◀)
        const direction = (e: any) => {
          if (Number(e?.detail?.button) !== CX_DIR_RIGHT) return false;
          if (away) return true;
          if (on) onEnter?.(); else onPick(id);
          return true;
        };
        return <Focusable key={id} data-cx-rubric={id} data-cx-gap={gap ? '' : undefined} aria-current={on ? 'page' : undefined} className={on ? `cx-item ${CX_RUBRIC_OPEN_CLASS}` : 'cx-item'} focusClassName="cx-focus-row" noFocusRing
          autoFocus={on} preferredFocus={on} onActivate={() => (on ? onEnter?.() : onPick(id))} onGamepadFocus={(e: any) => { cxShowLine(e?.currentTarget, !scroll && id === rubrics[0]?.id); if (onFocusLine) onFocusLine(away ? '' : id, id); else if (!on && !away) onPick(id); }}
          onGamepadDirection={direction} {...cxLegend({ ok: on ? tr('Entrer', 'Enter') : ok || tr('Ouvrir', 'Open') })}
          style={{ display: 'flex', flex: '0 0 auto', alignItems: 'center', gap: cxSpace('m'), minHeight: 48, padding: `${cxSpace('s')} ${cxSpace('l')}`, boxSizing: 'border-box',
            marginTop: gap ? cxSpace('l') : undefined, borderRadius: cx.radius, fontSize: cxFont('body'), fontWeight: on ? 700 : 600, lineHeight: 1.25, color: on ? cx.place : cx.text,
            background: 'transparent' }}>
          {Icon ? <Icon aria-hidden="true" style={{ flex: '0 0 auto', width: '1.05em', height: '1.05em' }} /> : null}
          {/* the pill under the words, never beside them: the rail is narrow and its words keep their whole width */}
          <span lang={CX_LANG} style={{ minWidth: 0, flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: cxSpace('xs'), ...CX_WORDS }}>
            <span>{cxWords(label)}</span>
            {chip?.text ? <CxChip tone={chip.tone}>{chip.text}</CxChip> : null}
          </span>
        </Focusable>;
      })}
    </Focusable>
    {children}
  </aside>;
}

/** The rail form, full screen: the rail on the left, the open rubric's content on the right (`search`, a field of the
 * template, on top of it). `onPick` opens a rubric; the focus follows LB / RB to the rubric's line in the rail.
 * A line that keeps the focus CX_RAIL_FOCUS_OPEN_MS opens its rubric (CxRail): holding ▼ runs down the rail without
 * drawing every rubric on the way. B in the content brings the focus back to the open rubric's line in the rail, as in
 * Steam's settings; B in the rail leaves the page (`contentBack: 'leave'`: B leaves from anywhere).
 * The content never takes the focus by itself while the player is in the rail: a row drawn with autoFocus once its state
 * is read would take it from the line, and the next press would start from the content (out of the page by ▲). Such a
 * focus is given back to the line the player is on before it is drawn. The content keeps the focus once the player went
 * in: ▶ or A on the open rubric, a press made while the focus is in it, or the page's own code giving a row the focus
 * (cxTakeFocus, as a page does to come back to the row it was left on). `holdRail` (ms): how long the page also looks,
 * after it opens, for a focus the content took without telling it; a rubric opened from the rail is looked after
 * CX_RAIL_HOLD_MS at least. */
export const CX_RAIL_FOCUS_OPEN_MS = 150;
export const CX_RAIL_HOLD_MS = 1200;
/** How long a focus given by cxTakeFocus counts as the page's own (the event of the move comes in that time). */
export const CX_FOCUS_GIVEN_MS = 1000;
export function CxRailPage({ title, sub, mark, rubrics, open, onPick, onBack, search, contentBack = 'rail', holdRail = 0, children }: { title: ReactNode; sub?: ReactNode; mark?: ReactNode;
  rubrics: readonly CxRubric[]; open: string; onPick: (id: string) => void; onBack?: () => void; search?: ReactNode; contentBack?: 'rail' | 'leave'; holdRail?: number; children: ReactNode }) {
  const root = useRef<HTMLDivElement>(null), rail = useRef<HTMLElement>(null), main = useRef<HTMLDivElement>(null);
  const top = useCxTopBar(root);
  const back = onBack || (() => { try { Navigation.NavigateBack(); } catch { /* stays */ } });
  const ids = cxRubricIds(rubrics);
  const line = (id: string) => (id ? rail.current?.querySelector(`[data-cx-rubric="${id}"]`) as HTMLElement | null : null);
  const timers = useRef<any[]>([]), openNow = useRef(open), soon = useRef<any>(null);
  // inside: the player went into the content; onLine: the line of the rail the player is on (the open one at first)
  const inside = useRef(false), onLine = useRef(open), givenBefore = useRef(0);
  openNow.current = open;
  // a focus given by the page's code since the player was last on a line of the rail, and just now
  const given = () => !!cxGiven && cxGiven.n > givenBefore.current && Date.now() - cxGiven.at < CX_FOCUS_GIVEN_MS && !!main.current?.contains(cxGiven.el);
  const onRail = (id: string) => { inside.current = false; onLine.current = id; givenBefore.current = cxGiven?.n || 0; };
  // a focus in the content the player did not ask for: true when it is to be given back to the rail
  const stray = () => {
    if (inside.current) return false;
    if (given()) { inside.current = true; return false; }
    return true;
  };
  const giveBack = () => { cxTakeFocus(line(onLine.current) || line(openNow.current), ''); };
  // Steam's own focus event on the node that takes it (vgp_onfocus), and the browser's: the focus is given back at once,
  // before the next frame (no blink in the content), and before any other press
  useEffect(() => {
    const el = root.current;
    if (!el) return undefined;
    let queued = false;
    const look = (event: Event) => {
      const at = event.target as Node | null;
      if (!at || !main.current?.contains(at) || !stray() || queued) return;
      queued = true;
      queueMicrotask(() => { queued = false; if (stray()) giveBack(); });
    };
    el.addEventListener('vgp_onfocus', look, true);
    el.addEventListener('focusin', look, true);
    keepRail(holdRail);
    return () => {
      el.removeEventListener('vgp_onfocus', look, true);
      el.removeEventListener('focusin', look, true);
      timers.current.forEach((t) => clearTimeout(t)); clearTimeout(soon.current);
    };
  }, []);
  // the same, looked for a while after the page opens and after a rubric opens: a focus that came without an event
  function keepRail(hold: number) {
    if (!(hold > 0)) return;
    timers.current.forEach((t) => clearTimeout(t));
    timers.current = [60, 250, 600, 1200, hold].filter((ms) => ms <= hold).map((ms) => setTimeout(() => {
      if (main.current?.querySelector('.gpfocus') && stray()) giveBack();
    }, ms));
  }
  // a rubric opened from the rail (its line focused, A, ▶, LB / RB)
  const pick = (id: string) => {
    clearTimeout(soon.current);
    onPick(id);
    keepRail(Math.max(holdRail, CX_RAIL_HOLD_MS));
  };
  // the focus on a line: the player is in the rail. Its rubric opens once the focus stays there; on the open one or a
  // line to another place, a rubric still waiting to open does not
  const focusLine = (id: string, at?: string) => {
    onRail(at ?? id);
    clearTimeout(soon.current);
    if (id && id !== openNow.current) soon.current = setTimeout(() => pick(id), CX_RAIL_FOCUS_OPEN_MS);
  };
  // a press made while the focus is in the content: the player is there
  const press = (e: any) => {
    const at = e?.target;
    if (at && at.nodeType === 1 ? main.current?.contains(at) : main.current?.querySelector('.gpfocus')) inside.current = true;
  };
  const toLine = (id: string) => {
    const done = cxTakeFocus(line(id), '');
    onRail(id);
    return done;
  };
  const step = (id: string) => {
    pick(id);
    toLine(id);
  };
  const bumpers = cxRubricBumpers(ids, open, step);
  // a rubric opened: its content starts at the top
  useEffect(() => { if (main.current) main.current.scrollTop = 0; }, [open]);
  return <Focusable ref={root} data-cx-template="rail" flow-children="row" onCancelButton={back} onButtonDown={(e: any) => { press(e); bumpers(e); }}
    {...cxLegend({ cancel: tr('Retour', 'Back') })} {...cxRubricLegend()}
    style={{ position: 'fixed', inset: 0, top, zIndex: 10, display: 'grid', gridTemplateColumns: `${CX_RAIL_WIDTH}px minmax(0, 1fr)`, background: cx.ink, color: cx.text }}>
    <CxStyle />
    {/* the rail's lines scroll as the content does: the one in focus above Steam's legend, never under it, nor under the head */}
    <div style={{ display: 'flex', minWidth: 0, minHeight: 0, overflow: 'hidden', borderRight: `1px solid ${cx.line}`, boxSizing: 'border-box' }}>
      <CxRail scroll railRef={rail} title={title} sub={sub} mark={mark} rubrics={rubrics} open={open} onPick={pick} onFocusLine={focusLine}
        onEnter={() => { clearTimeout(soon.current); inside.current = true; cxFocusInto(main.current); }} />
    </div>
    <Focusable ref={main} data-cx-main="" className="cx-scroll" flow-children="column"
      onCancelButton={contentBack === 'leave' ? undefined : () => { if (!toLine(openNow.current)) back(); }}
      style={{ minWidth: 0, overflowY: 'auto', scrollPaddingTop: CX_SCROLL_TOP, scrollPaddingBottom: CX_SCROLL_BOTTOM, boxSizing: 'border-box',
        padding: `${cxSpace('xl')} ${cxSpace('page')} ${CX_SCROLL_END}px`, display: 'flex', flexDirection: 'column', gap: cxSpace('xl') }}>
      {search ? <div data-cx-search="" style={{ maxWidth: 720 }}>{search}</div> : null}
      {children}
    </Focusable>
  </Focusable>;
}

/** The tabs form: Steam's own row of tabs (LB / RB move between them, the open one marked by Steam), each tab's content
 * keeping B for the page — Steam's tabs would otherwise take it to move the focus up to their row. `className` of a tab's
 * box (`tabClass`), for a page that looks for its focus in the tab shown. Five rubrics at most (CX_TABS_MAX). */
export type CxTab = CxRubric & { content: ReactNode };
export function CxTabs({ tabs, open, onPick, onBack, tabClass }: { tabs: readonly CxTab[]; open: string; onPick: (id: string) => void;
  onBack: () => void; tabClass?: (id: string) => string }) {
  // Steam's row of tabs in the charter even without a theme (the accent, sentence case at 16 px), inside our box only
  return <div className={CX_TABS_CLASS} style={{ display: 'contents' }}>
    <style>{cxTabsCss()}</style>
    <Tabs activeTab={open} onShowTab={onPick} autoFocusContents tabs={tabs.map(({ id, label, content }) => ({
      id, title: label, content: <Focusable className={tabClass?.(id)} data-cx-tab={id} onCancelButton={onBack}>{content}</Focusable>,
    }))} />
  </div>;
}
/** The rules of Steam's tabs inside CxTabs, from Steam's own class names of its tabbed page ('' when Decky cannot give them). */
export function cxTabsCss(): string {
  const c: any = gamepadTabbedPageClasses;
  const name = (k: string) => (typeof c?.[k] === 'string' ? c[k] : '');
  return cxTabsRules(name('Tab'), name('Selected'), cx, cxFont('meta'));
}

/** The tabs form, full screen: the ink of the console, the head when given, then the tabs. */
export function CxTabsPage({ title, sub, mark, tabs, open, onPick, onBack }: { title?: ReactNode; sub?: ReactNode; mark?: ReactNode; tabs: readonly CxTab[];
  open: string; onPick: (id: string) => void; onBack?: () => void }) {
  const root = useRef<HTMLDivElement>(null);
  const top = useCxTopBar(root);
  const back = onBack || (() => { try { Navigation.NavigateBack(); } catch { /* stays */ } });
  return <Focusable ref={root} data-cx-template="tabs" className="cx-scroll" onCancelButton={back} {...cxLegend({ cancel: tr('Retour', 'Back') })} {...cxRubricLegend()}
    style={{ position: 'fixed', inset: 0, top, zIndex: 10, overflowY: 'auto', scrollPaddingTop: CX_SCROLL_TOP, scrollPaddingBottom: 96, background: cx.ink, color: cx.text }}>
    <CxStyle />
    {title ? <CxPageHead title={title} sub={sub} mark={mark} style={{ padding: `${cxSpace('xl')} ${cxSpace('page')} 0` }} /> : null}
    <CxTabs tabs={tabs} open={open} onPick={onPick} onBack={back} />
  </Focusable>;
}

// ---- the bottom legend and the notifications -----------------------------------------------------------------------------

/** What each button does, for Steam's legend at the bottom: spread on a Focusable of our own. No legend is ever written
 * in the content. `ok: ''` hides « Sélectionner » where A does nothing worth saying. `lb` / `rb`: the bumpers (the
 * template of an application). */
export function cxLegend(l: { ok?: string; cancel?: string; x?: string; y?: string; menu?: string; view?: string; lb?: string; rb?: string }) {
  const out: Record<string, any> = {};
  if (l.ok !== undefined) out.onOKActionDescription = l.ok;
  if (l.cancel !== undefined) out.onCancelActionDescription = l.cancel;
  if (l.x !== undefined) out.onSecondaryActionDescription = l.x;
  if (l.y !== undefined) out.onOptionsActionDescription = l.y;
  if (l.menu !== undefined) out.onMenuActionDescription = l.menu;
  const map: Record<number, string> = {};
  if (l.view !== undefined) map[GamepadButton.SELECT] = l.view;
  if (l.lb !== undefined) map[GamepadButton.BUMPER_LEFT] = l.lb;
  if (l.rb !== undefined) map[GamepadButton.BUMPER_RIGHT] = l.rb;
  if (Object.keys(map).length) out.actionDescriptionMap = map;
  return out;
}

/** A destructive question: Steam's dialog marked destructive, what will be lost first, the focus on the safe
 * button (« Garder »), B the safe button — and Steam's legend says so (« B Garder », « B Annuler », never
 * « B Retour »), X nothing. True once A was pressed on the destructive button, false otherwise.
 * `look`: the dialog lives in Steam's modal layer, outside the plugin's roots — a plugin that sets its own
 * accent there (NovaHome without the theme) gives its class and its <style>, else the question would wear Steam's blue. */
export function confirmDestructive(q: CxDestructive, look?: { className?: string; head?: ReactNode }): Promise<boolean> {
  return cxChooseDestructive(q, look).then((choice) => choice === 'confirm');
}

/** The same question with a third way (`q.alternative`, between the two buttons: « Copier puis désinstaller »): the button A
 * was pressed on; 'keep' for B, a closed question or a failure. */
export function cxChooseDestructive(q: CxDestructive, look?: { className?: string; head?: ReactNode }): Promise<CxDestructiveChoice> {
  const plan = cxDestructivePlan(q, tr('Garder', 'Keep'));
  return new Promise((resolve) => {
    let done = false, shown: { Close: () => void } | null = null;
    const end = (choice: CxDestructiveChoice) => { if (done) return; done = true; try { shown?.Close(); } catch { /* already closed */ } resolve(choice); };
    try { shown = showModal(<CxConfirm plan={plan} look={look} pick={end} />, undefined, { fnOnClose: () => end('keep') }); }
    catch { end('keep'); }
  });
}

function CxConfirm({ plan, look, pick, closeModal }: { plan: ReturnType<typeof cxDestructivePlan>; look?: { className?: string; head?: ReactNode }; pick: (c: CxDestructiveChoice) => void; closeModal?: () => void }) {
  const words: Record<CxDestructiveChoice, string> = { keep: plan.keep, alternative: plan.alternative || '', confirm: plan.confirm };
  const button = (choice: CxDestructiveChoice) => <CxButton key={choice} kind={choice === 'confirm' ? 'danger' : 'plain'} autoFocus={choice === 'keep'}
    onClick={() => pick(choice)} data-cx-confirm={choice} legend={{ ok: words[choice], cancel: plan.keep }} style={{ minWidth: '10em' }}>{words[choice]}</CxButton>;
  return <ModalRoot bDestructiveWarning closeModal={closeModal} onCancel={() => pick('keep')} className={look?.className}>
    <CxStyle />{look?.head}
    <div style={{ display: 'flex', flexDirection: 'column', gap: cxSpace('l'), color: cx.text, maxWidth: 'min(720px, 80vw)' }}>
      <div style={{ fontSize: cxFont('title'), fontWeight: 700, lineHeight: 1.25 }}>{plan.title}</div>
      {plan.lines.map((line, n) => <div key={n} style={{ fontSize: cxFont(n < plan.lines.length - 1 || plan.lines.length === 1 ? 'body' : 'meta'),
        lineHeight: 1.45, color: n === 0 ? cx.text : cx.dim, maxWidth: cx.measure }}>{line}</div>)}
      <Focusable flow-children="row" style={{ display: 'flex', flexWrap: 'wrap', gap: cxSpace('m'), justifyContent: 'flex-end', marginTop: cxSpace('s') }}>
        {plan.buttons.map(button)}
      </Focusable>
    </div>
  </ModalRoot>;
}

/** A notification with the plugin's own icon (never Decky's logo), a short title and body without any mark. Nothing during
 * a game unless `urgent`: returns false then, and the caller keeps it for the end of the game.
 * Its sound follows `level` (charter.ts cxSoundOf): 'info' silent, 'action' and 'error' a short sound, 'call'
 * the ring — `playSound` is always given to Decky, which otherwise plays one for every toast. Without `level`: urgent is
 * 'action', the rest 'info'.
 * With `source` (the plugin's name), it goes to the console's one queue when ConsoleDeck runs (novaNotify.ts): ConsoleDeck
 * draws it — one at a time, its place, its time, its « Ne pas déranger » — and true says it took it. Without a host, as
 * before. ConsoleDeck's own drawing calls this without `source`. */
export function cxToast(t: { title: string; body: string; icon: ComponentType<{ style?: CSSProperties }> | ReactElement; onClick?: () => void; urgent?: boolean; duration?: number; source?: string; image?: string; key?: string; level?: CxLevel }): boolean {
  const level = cxLevelOf(t);
  if (t.source && novaHost()) {
    if (novaSend({ source: t.source, title: t.title, body: t.body, logo: toastLogo(t.icon), image: t.image, urgent: t.urgent, onClick: t.onClick, key: t.key, level })) return true;
  }
  if (!t.urgent && gameNow()) return false;
  let sound = cxSoundOf(level);
  // An error plays its own file through Steam's playback, the toast silent; the short sound if that cannot be done
  if (sound.file && !cxPlayUiSound(sound.file)) sound = { playSound: true, sound: 'ToastMisc' };
  // only the keys given: an `undefined` duration would replace Decky's own. CX_TOAST_MARK: drawn by
  // the charter — ConsoleDeck, which routes every other toast of Decky through the console's queue, lets this one through.
  toaster.toast({ title: t.title, body: t.body, logo: toastLogo(t.icon), playSound: sound.playSound, ...(sound.sound ? { sound: steamSound(sound.sound) } : {}),
    ...(t.onClick ? { onClick: t.onClick } : {}), ...(t.duration ? { duration: t.duration } : {}), [CX_TOAST_MARK]: CX_CHARTER } as any);
  return true;
}

/** A sound file of Steam's interface (`deck_ui_misc_08`), played by Steam's own playback of its interface sounds — the one
 * Audio Loader patches, so that a sound pack's file plays in place of Steam's. Found once (steamInternals.uiAudio, both
 * clients); false when it is not there (the caller falls back on a toast sound). */
export function cxPlayUiSound(file: string): boolean {
  try {
    const playback = uiAudio()?.m_AudioPlaybackManager;
    if (playback && typeof playback.PlayAudioURL === 'function') { playback.PlayAudioURL(`/sounds/${file}.wav`); return true; }
  } catch { /* below */ }
  return false;
}

/** A level's sound alone (charter.ts cxLevelSound), through Steam's own playback of its interface sounds — the one Audio
 * Loader patches, so a sound pack plays — and no notification at all: nothing reaches Steam's tray (a sound
 * preview must never leave an entry there). True when it played, or when the
 * level is silent; false when Steam's playback could not be found. */
export function cxPlayLevelSound(level: CxLevel): boolean {
  const s = cxLevelSound(level);
  if (s.file) return cxPlayUiSound(s.file) || cxPlayNavSound(steamSound('ToastMisc'));
  return s.nav ? cxPlayNavSound(steamSound(s.nav)) : true;
}
function cxPlayNavSound(n: number): boolean {
  try {
    const audio = uiAudio();
    if (audio && typeof audio.PlayNavSound === 'function') { audio.PlayNavSound(n); return true; }
  } catch { /* below */ }
  return false;
}

/** One of Steam's sounds by its name in Steam's own list (read once), the number charter.ts knows when Steam does not say. */
export function steamSound(name: CxSteamSound): number {
  const n = steamSoundNumbers()?.[name];
  return typeof n === 'number' ? n : CX_STEAM_SOUNDS[name];
}

// ---- a game's sheet and its offers (kit 4.1) --------------------------------------------------------------------------
// The store's one composition, wherever a game opens (Découvrir, the Catalogue): drawn after NovaHome's sheet of Découvrir
// (0.38.1), which set it. On the console's ink, under Steam's top bar and above its legend (a focused line is never hidden
// under it): the scene (`scene`: the game's picture, its title or logo, the main offer's line, its facts), ONE main button
// (`main`: the verb recommended, filled with the accent, receding to its shade while another stop has the focus — one fill
// on the screen), then the sections (CxSheetSection: « Autres sources » of CxOffer lines, « À propos du jeu » in a
// CxSheetStop, screenshots, add-ons). The controller: ▲ on the main button is an edge; LB / RB are taken and do nothing; B
// closes (`onClose`) and gives the focus back to what had it before the sheet opened (or to `origin`); Y and ≡ are the
// page's (`onY`, `onMenu`, said by `legend`). Only opacity moves as it comes in (none under reduced motion).

/** The legend's height (Steam's footer), which a sheet stops above. */
export const CX_LEGEND_ROOM = 'var(--gamepadui-current-footer-height, 48px)';
/** Brings a focused stop of a box that scrolls into view, with CX_SHEET.roomUnder under it (the legend never hides it) or
 * its top under the box's top; without animation under reduced motion. */
export function cxKeepInView(el: HTMLElement | null, box: HTMLElement | null, calm = false) {
  if (!el || !box) return;
  try {
    const b = box.getBoundingClientRect(), r = el.getBoundingClientRect(), pad = CX_SHEET.roomUnder;
    let dy = 0;
    if (r.bottom > b.bottom - pad) dy = r.bottom - (b.bottom - pad);
    if (r.top - dy < b.top + pad) dy = r.top - (b.top + pad);
    if (dy) box.scrollBy({ top: dy, behavior: calm ? 'auto' : 'smooth' });
  } catch { /* stays */ }
}
/** What the stops of a sheet tell it (CxOffer, CxSheetStop): the focus moved off the main button, and the box to scroll. */
type CxSheetCtx = { away: () => void; box: () => HTMLElement | null; legend: Parameters<typeof cxLegend>[0] };
const SheetContext = createContext<CxSheetCtx | null>(null);
/** The words a sheet uses for its places and sections (charter.ts CX_STORE_WORDS), in the plugin's language. */
export const cxStoreWord = (w: keyof typeof CX_STORE_WORDS) => tr(CX_STORE_WORDS[w][0], CX_STORE_WORDS[w][1]);
/** How often a sheet tries to give the focus to its main button after it opens (the page under it may take it back
 * once, on Steam's new client). */
export const CX_SHEET_FOCUS_TRIES = [0, 60, 200, 450, 900, 1600];

/** What has the focus now in Steam's main window (the pages' document), null when nothing does. */
export function cxFocusedNow(): HTMLElement | null {
  try {
    const doc: Document | undefined = (findSP as any)?.()?.document || (globalThis as any).document;
    const a = doc?.activeElement as HTMLElement | null | undefined;
    return a && a !== doc?.body && a !== doc?.documentElement ? a : null;
  } catch { return null; }
}

export function CxSheet({ scene, main, onClose, onY, onMenu, legend, origin, focusFirst, children, label }: {
  /** the top of the sheet: the game's picture, its title, the main offer's line */ scene?: ReactNode;
  /** the one main button: its words, A's verb in the legend, what it does */ main?: { words: ReactNode; verb: string; onClick: () => void } | null;
  onClose: () => void; onY?: () => void; onMenu?: () => void;
  /** Y's and ≡'s words in Steam's legend (B is « Retour ») */ legend?: { y?: string; menu?: string };
  /** where the focus goes back when the sheet closes; what had the focus when it opened by default */ origin?: HTMLElement | null;
  /** a stop to give the focus to instead of the main button (`[data-cx-offer="…"]` back from a source's page) */ focusFirst?: string;
  children?: ReactNode; /** the sheet's name for Steam's screen reader */ label?: string }) {
  const root = useRef<HTMLDivElement>(null);
  const top = useCxTopBar(root);
  const [entered, setEntered] = useState(false);
  // what had the focus before the sheet took it (the tile, the line): read once, as the sheet is first drawn — before any
  // focus is given — in Steam's main window, where the pages live
  const [from] = useState<HTMLElement | null>(() => (origin !== undefined ? origin : cxFocusedNow()));
  const mainEl = () => root.current?.querySelector('[data-cx-sheet-main]') as HTMLElement | null;
  const held = (on: boolean) => { const m = mainEl(); if (!m) return; if (on) m.removeAttribute('data-away'); else m.setAttribute('data-away', ''); };
  const words = { cancel: tr('Retour', 'Back'), ...(onY && legend?.y ? { y: legend.y } : {}), ...(onMenu ? { menu: legend?.menu ?? tr('Options', 'Options') } : {}), lb: '', rb: '' };
  const ctx = useMemo<CxSheetCtx>(() => ({ away: () => held(false), box: () => root.current, legend: words }), [legend?.y, legend?.menu, !!onY, !!onMenu]);
  useEffect(() => { const f = requestAnimationFrame(() => setEntered(true)); return () => cancelAnimationFrame(f); }, []);
  // the main button takes the focus (again until it holds it), or the stop asked for
  useEffect(() => {
    let alive = true;
    const take = () => {
      if (!alive) return;
      const el = root.current, now = el?.ownerDocument?.activeElement;
      if (!el || (now && el.contains(now) && now !== el)) return;
      const first = focusFirst ? el.querySelector(focusFirst) as HTMLElement | null : null;
      cxTakeFocus(first || mainEl() || cxFirstControl(el), '');
    };
    const timers = CX_SHEET_FOCUS_TRIES.map((ms) => setTimeout(take, ms));
    return () => { alive = false; timers.forEach(clearTimeout); };
  }, []);
  // closed: the focus goes back where it was (the tile, the line), when it is still on the page
  useEffect(() => () => {
    setTimeout(() => { if (from && from.isConnected) cxTakeFocus(from, ''); }, 0);
  }, []);
  const bumpers = [Number(GamepadButton.BUMPER_LEFT), Number(GamepadButton.BUMPER_RIGHT)];
  const up = Number((GamepadButton as any)?.DIR_UP ?? 9);
  const edge = (e: any) => { if (Number(e?.detail?.button) !== up) return false; const a = root.current?.ownerDocument?.activeElement; return !!a && !!mainEl()?.contains(a); };
  return <SheetContext.Provider value={ctx}>
    <Focusable ref={root} data-cx-sheet="" className="cx-sheet cx-scroll" aria-label={label} flow-children="column" onGamepadDirection={edge}
      onButtonDown={(e: any) => { if (cxSheetPress(e?.detail?.button, bumpers) === 'ignore') { try { e.preventDefault?.(); e.stopPropagation?.(); } catch { /* a plain event */ } } }}
      onCancelButton={(e: any) => { try { e?.preventDefault?.(); e?.stopPropagation?.(); } catch { /* a plain event */ } onClose(); }}
      onOptionsButton={onY} onMenuButton={onMenu} {...cxLegend(words)}
      style={{ position: 'fixed', inset: 0, top, bottom: CX_LEGEND_ROOM, zIndex: 12, background: cx.ink, color: cx.text, overflowY: 'auto', overflowX: 'hidden', boxSizing: 'border-box',
        padding: `${cxSpace('xl')} ${cxSpace('page')}`, scrollPaddingBottom: CX_SHEET.roomUnder, opacity: entered ? 1 : 0, transition: `opacity ${cxDur('fast')} ${cx.ease}` }}>
      <CxStyle />
      {scene}
      {main ? <div style={{ display: 'flex', marginTop: cxSpace('l') }}>
        {/* back on it, the column goes back to its top: the choice is made with the scene in view */}
        <CxButton kind="main" data-cx-sheet-main="" className="cx-sheet-main" autoFocus preferredFocus onClick={main.onClick}
          onGamepadFocus={() => { held(true); try { root.current?.scrollTo({ top: 0, behavior: 'auto' }); } catch { /* stays */ } }}
          legend={{ ...words, ok: main.verb }} style={{ minHeight: CX_SHEET.mainHeight, padding: `0 ${cxSpace('xl')}`, whiteSpace: 'nowrap' }}>{main.words}</CxButton>
      </div> : null}
      {children}
    </Focusable>
  </SheetContext.Provider>;
}

/** A section of a sheet: its title (cxFont title, sentence case), then what it holds. */
export function CxSheetSection({ title, children, name }: { title?: ReactNode; children: ReactNode; /** data-cx-sheet-section */ name?: string }) {
  return <section data-cx-sheet-section={name ?? ''}>
    {title ? <h2 style={{ margin: `${cxSpace('xxl')} 0 ${cxSpace('m')}`, fontSize: cxFont('title'), fontWeight: 500, lineHeight: 1.25, color: cx.text, textTransform: 'none', letterSpacing: 0 }}>{title}</h2> : null}
    {children}
  </section>;
}

/** A block of a sheet that is one stop of the focus without an action of its own (« À propos du jeu », « Votre partie »): the
 * column scrolls through it. Its ring keeps 12 × 16 px of room inside (never touching a letter), its words still aligned
 * with the titles. `art`: a row of pictures (the ring without growth, no room); `onActivate`: A does something (« Agrandir »). */
export function CxSheetStop({ name, children, ok, onActivate, art, style }: { name: string; children: ReactNode; ok?: string; onActivate?: () => void; art?: boolean; style?: CSSProperties }) {
  const sheet = useContext(SheetContext);
  const pad: CSSProperties = art ? {} : { padding: `${cxSpace('m')} ${cxSpace('l')}`, margin: `0 calc(-1 * ${cxSpace('l')})` };
  return <Focusable data-cx-stop={name} className={art ? 'cx-item cx-stop cx-stop-art' : 'cx-item cx-stop'} focusClassName={art ? 'cx-focus-art' : 'cx-focus-flat'} noFocusRing
    onActivate={onActivate || (() => undefined)} onGamepadFocus={(e: any) => { sheet?.away(); cxKeepInView(e?.currentTarget, sheet?.box() ?? null); }}
    {...cxLegend({ ...(sheet?.legend || {}), ok: onActivate ? ok ?? '' : '' })} style={{ borderRadius: cx.radius, scrollMarginBottom: CX_SHEET.roomUnder, ...pad, ...style }}>{children}</Focusable>;
}

/** A part of an offer's key figure: a price, a promotion in the accent, the price before it struck through. */
export type CxFigure = { text: string; tone?: 'accent' | 'strike' };
function CxFigureWords({ figure }: { figure: readonly CxFigure[] | string }) {
  const parts = typeof figure === 'string' ? [{ text: figure }] as CxFigure[] : figure;
  return <>{parts.map((s, n) => <span key={n} className={s.tone === 'accent' ? 'cx-figure' : undefined} data-cx-figure={s.tone || 'plain'}
    style={s.tone === 'accent' ? { color: cx.accent, fontWeight: 500 } : s.tone === 'strike' ? { color: cx.dim, textDecoration: 'line-through' } : undefined}>{s.text}</span>)}</>;
}

/** One way to get a game (a line of « Autres sources »): its place (« Magasin Steam », « Catalogue »), its own state
 * (« Possédé », « Promotion jusqu'au 3 janvier »), its key figure on the right (a price, a promotion, a size), and ONE
 * action — A does `verb`, the legend says it. The accent's fill under the focus (a line of a list), its words then in the
 * colour the fill gives. `off`: a way that cannot be had — no stop, in the dim colour. `addon`: a line of the add-ons (its
 * name takes the room, its state and price on the right). Inside a CxSheet it moves the main button back and keeps itself
 * in view; alone, it is a line like any other. */
export function CxOffer({ id, place, state, figure, verb, onActivate, off, addon, legend }: { id: string; place: ReactNode; state?: ReactNode;
  figure?: readonly CxFigure[] | string; verb?: string; onActivate?: () => void; off?: boolean; addon?: boolean; legend?: Parameters<typeof cxLegend>[0] }) {
  const sheet = useContext(SheetContext);
  const look: CSSProperties = { display: 'grid', gridTemplateColumns: addon ? 'minmax(0, 1fr) auto auto' : `${CX_SHEET.offerPlace}px minmax(0, 1fr) auto`, alignItems: 'center',
    columnGap: cxSpace('l'), minHeight: CX_SHEET.offerHeight, padding: `0 ${cxSpace('l')}`, boxSizing: 'border-box', borderRadius: cx.radius,
    background: off ? 'transparent' : cx.surface, color: off ? cx.dim : cx.text, scrollMarginBottom: CX_SHEET.roomUnder };
  const inner = <>
    <span lang={CX_LANG} style={{ fontSize: cxFont('body'), fontWeight: 500, lineHeight: 1.3, minWidth: 0, ...CX_WORDS }}>{cxWords(place)}</span>
    <span className="cx-offer-state" data-cx-offer-state="" lang={CX_LANG} style={{ fontSize: cxFont('meta'), lineHeight: 1.4, color: cx.dim, maxWidth: cx.measure, minWidth: 0, ...CX_WORDS, ...(addon ? { textAlign: 'right' } : {}) }}>{state}</span>
    <span style={{ fontSize: cxFont('body'), fontWeight: 500, textAlign: 'right', minWidth: figure ? CX_SHEET.figureMin : 0, maxWidth: CX_SHEET.figureMax, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }}>
      {figure ? <CxFigureWords figure={figure} /> : null}</span>
  </>;
  if (off || !verb || !onActivate) return <div data-cx-offer-off={id} style={look}>{inner}</div>;
  return <Focusable data-cx-offer={id} className="cx-item cx-offer" focusClassName="cx-focus-row" noFocusRing onActivate={onActivate}
    onGamepadFocus={(e: any) => { sheet?.away(); if (sheet) cxKeepInView(e?.currentTarget, sheet.box()); else cxShowRow(e?.currentTarget); }}
    {...cxLegend({ ...(sheet?.legend || {}), ...(legend || {}), ok: verb })} style={look}>{inner}</Focusable>;
}

// ---- a Quick Access panel in the console's look, with or without a theme --------------------------------------------------------

/** The class of the box a plugin's Quick Access panel is drawn in (<CxQamPanel>): every rule of cxQamCss starts with it. */
export const CX_QAM_CLASS = 'cx-qam';
/** The rules of a Quick Access panel without a theme (otherwise Steam's white focus on our buttons and section
 * titles in capitals). A focused button: the accent filled, the ink over it (cx.onAccent) — as a console theme draws it,
 * which wins when it is there (its rules are more precise; both read --cx-accent). A focused row (a switch, a list): the
 * accent's inner edge. A section's title: in sentence case, no letter-spacing. A row's description (the line under a
 * button, 12 px in Steam's own look): the charter's smallest size, 16 px. `titleClass`,
 * `fieldClass` and `descriptionClass` are Steam's classes of a section's title, of a row and of its description, found on
 * the client that runs (CxQamPanel); a rule whose class is unknown is left out, the others stay. Nothing aims outside
 * `.cx-qam`. */
export function cxQamCss(titleClass = '', fieldClass = '', descriptionClass = ''): string {
  const box = `.${CX_QAM_CLASS}`;
  const ok = (c: string) => /^[\w-]+$/.test(c);
  const rules = [
    `${box} .DialogButton.gpfocus{background:${cx.accent} !important;color:${cx.onAccent} !important;}`,
    `${box} .DialogButton.gpfocus *{color:${cx.onAccent} !important;fill:${cx.onAccent} !important;}`,
  ];
  if (ok(fieldClass)) rules.push(`${box} .${fieldClass}.gpfocus{box-shadow:inset 0 0 0 2px ${cx.accent} !important;}`);
  if (ok(titleClass)) rules.push(`${box} .${titleClass}{text-transform:none !important;letter-spacing:0 !important;}`);
  if (ok(descriptionClass)) rules.push(`${box} .${descriptionClass}{font-size:${cxFont('meta')} !important;line-height:1.35 !important;}`);
  return rules.join('\n');
}
const dflClass = (table: any, key: string): string => { try { const c = table?.[key]; return typeof c === 'string' ? c : ''; } catch { return ''; } };
/** A plugin's Quick Access panel (its `content`, or a quick tab's body: ui/quickTab.tsx) in the console's look: Steam's classes of a
 * section's title and of a row read from DFL's tables at once, then through steamInternals in the menu's own document before
 * the menu is painted (both clients); the rules live in the box and go away with it. */
export function CxQamPanel({ children, className, style }: { children: ReactNode; className?: string; style?: CSSProperties }) {
  const ref = useRef<HTMLDivElement>(null);
  const [classes, setClasses] = useState(() => ({ title: dflClass(quickAccessControlsClasses, 'PanelSectionTitle'), field: dflClass(gamepadDialogClasses, 'Field'),
    description: dflClass(gamepadDialogClasses, 'FieldDescription') }));
  useLayoutEffect(() => {
    const doc = ref.current?.ownerDocument;
    const title = steamClass('quickaccesscontrols_PanelSectionTitle', doc) || classes.title;
    if (title !== classes.title) setClasses((c) => ({ ...c, title }));
  }, []);
  return <div ref={ref} className={className ? `${CX_QAM_CLASS} ${className}` : CX_QAM_CLASS} style={style}><style>{cxQamCss(classes.title, classes.field, classes.description)}</style>{children}</div>;
}

// ---- the focus of a Quick Access panel -----------------------------------------------------------------------------------

/** Steam's controller does not follow `element.focus()`: its own navigation tree keeps the focus where it was (a panel
 * opened from Decky's list would show « B Retour » and nothing focused). The focus is given
 * through the tree's node of that element instead (`BTakeFocus`), the way Steam moves it; `.focus()` only when no node is
 * found (an older Steam). True when Steam's tree took it. */
export const CX_QAM_TREE = 'QuickAccess-NA';
/** `tree`: the id of a navigation tree (the Quick Access menu's by default), or '' to look in every tree (a full-screen
 * page lives in Steam's main window, whose tree's id is Steam's). */
export function cxNavNode(el: Element | null, tree = CX_QAM_TREE): any {
  if (!el) return null;
  try {
    const trees = ((getGamepadNavigationTrees() as any[]) || []).filter((x: any) => tree === '' || x?.m_ID === tree);
    const seen = new Set<any>(), todo: any[] = trees.map((t: any) => t?.m_Root).filter(Boolean);
    while (todo.length) {
      const n = todo.pop();
      if (!n || seen.has(n)) continue;
      seen.add(n);
      if (n.m_element === el) return n;
      if (Array.isArray(n.m_rgChildren)) todo.push(...n.m_rgChildren);
    }
  } catch { /* no tree */ }
  return null;
}
/** The last focus the plugin's own code gave (cxTakeFocus): CxRailPage tells it from a focus a row took by itself. */
let cxGiven: { el: HTMLElement; at: number; n: number } | null = null;
export function cxTakeFocus(el: HTMLElement | null, tree = CX_QAM_TREE): boolean {
  if (!el) return false;
  cxGiven = { el, at: Date.now(), n: (cxGiven?.n || 0) + 1 };
  const node = cxNavNode(el, tree);
  try {
    if (node && typeof node.BTakeFocus === 'function') {
      // the source Steam's controller is on now (its gamepad, 1, when a controller drives it), as a press would give
      const now = Number(node.m_Tree?.m_Controller?.NavigationSource?.m_currentValue?.eActivationSourceType);
      if (node.BTakeFocus(now > 0 ? now : CX_FOCUS_SOURCE) !== false) return true;
    }
  } catch { /* below */ }
  try { el.focus(); } catch { /* gone */ }
  return false;
}
/** The source of a focus change Steam is told: its gamepad (so it draws the focus as after a press of the D-pad). */
export const CX_FOCUS_SOURCE = 1;

/** The Quick Access menu's own document (its window), from its navigation tree. */
export function cxQuickAccessDocument(): Document | null {
  try {
    const t: any = (getGamepadNavigationTrees() as any[])?.find((x: any) => x?.m_ID === CX_QAM_TREE);
    return t?.m_Root?.m_element?.ownerDocument ?? null;
  } catch { return null; }
}
/** The words of a button of the menu: its last line (a badge, DeckLink's count of friends, comes first on its own line). */
export function cxButtonName(button: Element): string {
  const lines = ((button as HTMLElement).innerText || '').split('\n').map((x) => x.trim()).filter(Boolean);
  return lines[lines.length - 1] ?? '';
}
/** When the Quick Access menu last came on screen: its document's `visibilitychange`, one listener while the plugin asked
 * for it (cxWatchQuickAccessOpen at load, what it gives back at unload), no loop. */
let qamShownAt = 0, qamWatched: Document | null = null;
const onQamShown = () => { if (qamWatched?.visibilityState === 'visible') qamShownAt = Date.now(); };
export function cxWatchQuickAccessOpen(): () => void {
  const doc = cxQuickAccessDocument();
  if (doc && doc !== qamWatched) { qamWatched?.removeEventListener('visibilitychange', onQamShown); qamWatched = doc; doc.addEventListener('visibilitychange', onQamShown); }
  return () => { qamWatched?.removeEventListener('visibilitychange', onQamShown); qamWatched = null; };
}
export const CX_OPENED_WITHIN_MS = 2000;

/** A plugin's panel opened (from Decky's list or from its own tab): the focus stood on the header's back arrow — A went back
 * to the list — or on the plugin's icon in the column of tabs, or nowhere (« B Retour » alone in the legend). Once the
 * panel is drawn, while the focus is still there — never once the player moved it — it goes to the panel's first button,
 * `name`, through Steam's navigation tree (cxTakeFocus). The icon in the column only right after the menu opened: a player
 * going down the column of tabs passes the plugin's without being pulled into it. */
export function cxFocusPanelStart(name: string, tries = 8): void {
  const doc = cxQuickAccessDocument();
  if (!doc) return;
  const fresh = doc !== qamWatched;      // the first time since the plugin loaded: the menu has just opened
  if (fresh) cxWatchQuickAccessOpen();
  const button = [...doc.querySelectorAll('.DialogButton')].find((b) => cxButtonName(b) === name) as HTMLElement | undefined;
  if (!button) {
    if (tries > 0) setTimeout(() => cxFocusPanelStart(name, tries - 1), 80);   // the panel is still being drawn
    return;
  }
  const active = doc.activeElement as HTMLElement | null;
  if (active === button) return;
  const nowhere = !active || active === doc.body;
  const a = active?.getBoundingClientRect(), b = button.getBoundingClientRect();
  const bare = !!active && !cxButtonName(active);
  const arrow = bare && active!.classList.contains('DialogButton') && a!.bottom <= b.top + 1;
  const column = bare && a!.right <= b.left + 1 && (fresh || Date.now() - qamShownAt < CX_OPENED_WITHIN_MS);
  if (nowhere || arrow || column) cxTakeFocus(button);
}

/** The toast's logo: the element given, or the icon drawn in the accent colour. No background of its own: the icon sits
 * on the toast's own colour, inside its bubble (an opaque square would hide the bubble's outline and look like a block
 * apart from the text). */
export function toastLogo(icon: ComponentType<{ style?: CSSProperties }> | ReactElement): ReactElement {
  if (isValidElement(icon)) return icon;
  const Icon = icon as ComponentType<{ style?: CSSProperties }>;
  return <Icon style={{ width: '100%', height: '100%', padding: '18%', boxSizing: 'border-box', color: cx.accent }} />;
}

// ---- the look: one registry without a host, the plugin's own root, the section « Apparence » -------------------------------
// The look the player chose (./palettes.ts) is stored in Steam's shared localStorage (SharedJSContext: every Decky plugin
// reads the same): `cx.look.v1` for the console, `cx.look.v1.<plugin>` for a plugin set apart (only what differs from
// the default). No plugin is the host: the first one that joins creates `globalThis.__cxLook` (the plugins present, who
// listens, the preview of the moment), the last one that leaves takes it away with its tags. Whoever writes tells the
// others through it; nothing is polled.

/** Where the console's look is stored; a plugin's own is this key, a dot, its name. */
export const CX_LOOK_KEY = 'cx.look.v1';
export const CX_LOOK_REGISTRY = '__cxLook';
export type CxLookScope = 'console' | 'own';
type CxLookRegistry = { v: 1; plugins: string[]; subs: Set<() => void>; stamp: number; place: CxPlace; preview: { plugin: string; look: CxLook } | null;
  unroute: (() => void) | null };
const lookScope = (scope?: any): any => scope ?? globalThis;
const lookRegistry = (scope?: any): CxLookRegistry | null => {
  try { const r = lookScope(scope)[CX_LOOK_REGISTRY]; return r && typeof r === 'object' && r.v === 1 && r.subs instanceof Set ? r : null; } catch { return null; }
};
const lookStore = (scope?: any): Storage | null => { try { return lookScope(scope).localStorage ?? null; } catch { return null; } };
const readJson = (key: string, scope?: any): unknown => {
  try { const raw = lookStore(scope)?.getItem(key); return raw == null ? null : JSON.parse(raw); } catch { return null; }
};
/** The console's look as stored (the default when nothing is). */
export function cxConsoleLook(scope?: any): CxLook { return cxLookClean(readJson(CX_LOOK_KEY, scope)); }
/** A plugin's own setting: null while it follows the console. */
export function cxOwnLook(plugin: string, scope?: any): CxLook | null {
  const raw = readJson(`${CX_LOOK_KEY}.${plugin}`, scope);
  return raw && typeof raw === 'object' ? cxLookClean({ ...CX_LOOK_DEFAULT, ...(raw as object) }) : null;
}
/** Whether a plugin follows the console or keeps its own setting. */
export const cxLookScopeOf = (plugin: string, scope?: any): CxLookScope => (cxOwnLook(plugin, scope) ? 'own' : 'console');
/** The look a plugin draws with: its preview of the moment, its own setting, else the console's. */
export function cxLookOf(plugin: string, scope?: any): CxLook {
  const p = lookRegistry(scope)?.preview;
  if (p && p.plugin === plugin) return p.look;
  return cxOwnLook(plugin, scope) || cxConsoleLook(scope);
}
function lookChanged(scope?: any) {
  const r = lookRegistry(scope);
  if (!r) return;
  r.stamp++;
  cxLookTags(scope);
  for (const cb of Array.from(r.subs)) { try { cb(); } catch { /* one reader never stops the others */ } }
}
/** Saves a look where the plugin's scope says: the console's (every plugin that follows it changes), or the plugin's own
 * (only what differs from the default is kept). */
export function cxLookSave(plugin: string, look: CxLook, scope?: any): void {
  const clean = cxLookClean(look), own = cxLookScopeOf(plugin, scope) === 'own';
  try {
    if (own) lookStore(scope)?.setItem(`${CX_LOOK_KEY}.${plugin}`, JSON.stringify(cxLookDiff(clean)));
    else lookStore(scope)?.setItem(CX_LOOK_KEY, JSON.stringify(clean));
  } catch { /* the storage refuses: the look of the moment stays */ }
  lookChanged(scope);
}
/** « Suivre la console » or « Propre à ce plugin »: set apart, a plugin starts from the console's look of the moment and keeps
 * it whatever the console does next; back to the console, its own setting is forgotten. */
export function cxLookSetScope(plugin: string, to: CxLookScope, scope?: any): void {
  try {
    if (to === 'own') lookStore(scope)?.setItem(`${CX_LOOK_KEY}.${plugin}`, JSON.stringify(cxLookDiff(cxConsoleLook(scope))));
    else lookStore(scope)?.removeItem(`${CX_LOOK_KEY}.${plugin}`);
  } catch { /* the storage refuses */ }
  lookChanged(scope);
}
/** A look shown for a moment in one plugin (a palette's card under the focus); null takes it away. Nothing is saved. */
export function cxLookPreview(plugin: string, look: CxLook | null, scope?: any): void {
  const r = lookRegistry(scope);
  if (!r) return;
  const before = r.preview;
  r.preview = look ? { plugin, look: cxLookClean(look) } : before && before.plugin !== plugin ? before : null;
  if (before !== r.preview) { r.stamp++; for (const cb of Array.from(r.subs)) { try { cb(); } catch { /* next */ } } }
}

/** The documents of Steam's windows: this one, the main window, the others (Quick Access, the main menu, the overlay). */
export function cxSteamDocuments(): Document[] {
  const docs = new Set<Document>();
  const add = (d: any) => { if (d && typeof d.createElement === 'function' && d.documentElement) docs.add(d); };
  try { add((globalThis as any).document); } catch { /* no document */ }
  try { add((findSP as any)?.()?.document); } catch { /* no main window */ }
  try {
    const pm = (globalThis as any).g_PopupManager;
    const list = pm?.GetPopups?.() ?? Array.from(pm?.m_mapPopups?.values?.() ?? []);
    for (const p of list as any[]) add(p?.m_popup?.document ?? p?.window?.document);
  } catch { /* no other window */ }
  // the windows Steam draws as views of its main one (the Quick Access menu, the main menu): not in its list of popups on the
  // new client, found by the root of their navigation tree
  try { for (const t of (getGamepadNavigationTrees() as any[]) || []) add(t?.m_Root?.m_element?.ownerDocument); } catch { /* no tree */ }
  return Array.from(docs);
}
/** The one tag of each window (custom properties only: the console's look, the place's hues), and the place of its page on
 * its root; written only when they changed. With no plugin left, both are taken away. */
export function cxLookTags(scope?: any, docs: Document[] = cxSteamDocuments()): number {
  const r = lookRegistry(scope);
  const css = r ? cxLookCss(cxConsoleLook(scope)) : '';
  let n = 0;
  for (const doc of docs) {
    try {
      const root = doc.documentElement;
      let el = doc.getElementById(CX_LOOK_TAG);
      if (!r) { el?.remove(); root?.removeAttribute?.(CX_PLACE_ATTR); continue; }
      if (!el) { el = doc.createElement('style'); el.id = CX_LOOK_TAG; (doc.head || root).appendChild(el); }
      if (el.textContent !== css) el.textContent = css;
      if (root?.getAttribute?.(CX_PLACE_ATTR) !== r.place) root?.setAttribute?.(CX_PLACE_ATTR, r.place);
      n++;
    } catch { /* that window refuses: it keeps the theme's colours */ }
  }
  return n;
}
/** A plugin joins the look (at its load): the registry is created by the first, the tags written, Steam's history of its main
 * window followed (where the player is, for the place's hue). What it gives back is its leaving (at its unload): the last
 * one takes the tags, the listener and the registry away. Joining twice counts once. */
export function cxLookJoin(plugin: string, scope?: any): () => void {
  const g = lookScope(scope);
  let r = lookRegistry(scope);
  if (!r) {
    r = { v: 1, plugins: [], subs: new Set(), stamp: 0, place: 'home', preview: null, unroute: null };
    try { g[CX_LOOK_REGISTRY] = r; } catch { return () => undefined; }
  }
  if (!r.plugins.includes(plugin)) r.plugins.push(plugin);
  if (!r.unroute) {
    try {
      const history = mainWindow()?.m_history;
      const follow = (path: unknown) => {
        const reg = lookRegistry(scope), place = cxPlaceOfRoute(String(path || ''));
        if (reg && reg.place !== place) { reg.place = place; cxLookTags(scope); }
      };
      follow(history?.location?.pathname);
      const stop = typeof history?.listen === 'function' ? history.listen((loc: any) => follow(loc?.pathname ?? history?.location?.pathname)) : null;
      r.unroute = typeof stop === 'function' ? stop : null;
    } catch { r.unroute = null; }
  }
  cxLookTags(scope);
  let gone = false;
  return () => {
    if (gone) return;
    gone = true;
    const reg = lookRegistry(scope);
    if (!reg) return;
    reg.plugins = reg.plugins.filter((p) => p !== plugin);
    if (reg.preview?.plugin === plugin) reg.preview = null;
    if (reg.plugins.length) return;
    try { reg.unroute?.(); } catch { /* already gone */ }
    try { delete g[CX_LOOK_REGISTRY]; } catch { g[CX_LOOK_REGISTRY] = undefined; }
    cxLookTags(scope);
  };
}
const lookSubscribe = (cb: () => void) => {
  const r = lookRegistry();
  if (!r) return () => undefined;
  r.subs.add(cb);
  return () => { r.subs.delete(cb); };
};
const lookStamp = () => lookRegistry()?.stamp ?? -1;
/** Told each time the look changes (a choice saved, a preview shown or taken away, here or in another plugin); what it gives
 * back stops it. Outside React: what a plugin hands to its backend (MediaDeck's pages for the phone). */
export function cxLookWatch(cb: () => void): () => void { return lookSubscribe(cb); }

/** The look of a plugin's page in its place, kept up to date: `vars` goes inline on the page's root (style={{ ...vars }}),
 * the same with and without a theme. */
export function useLook(plugin: string, place: CxPlace) {
  const stamp = useSyncExternalStore(lookSubscribe, lookStamp, lookStamp);
  return useMemo(() => {
    const look = cxLookOf(plugin);
    return { look, scope: cxLookScopeOf(plugin), vars: cxLookVars(look, place) as CSSProperties, colours: cxLookColours(look, place) };
  }, [stamp, plugin, place]);
}

/** « Couleurs du jeu · Accent »: the hue of the picture under the focus in place of the place's own, bounded (palettes.ts
 * cxGameAccent). Shipped off (CX_GAME_ACCENT_READY) until its cost is measured on the console: null then, nothing is read. */
export const CX_GAME_ACCENT_WAIT_MS = 180;
const gameAccents = new Map<string, string | null>();
export function useGameAccent(look: CxLook, picture: string | null | undefined): string | null {
  const on = CX_GAME_ACCENT_READY && look.game?.accent === true && !!picture;
  const [shown, setShown] = useState<string | null>(null);
  useEffect(() => {
    if (!on || !picture) { setShown(null); return undefined; }
    let dead = false;
    const timer = setTimeout(() => {
      const known = gameAccents.get(picture);
      if (known !== undefined) { setShown((s) => cxGameAccentNext(s, known)); return; }
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => {
        if (dead) return;
        try {
          const canvas = document.createElement('canvas'); canvas.width = 24; canvas.height = 14;
          const g = canvas.getContext('2d', { willReadFrequently: true });
          g?.drawImage(img, 0, 0, 24, 14);
          const hue = g ? cxGameAccent(g.getImageData(0, 0, 24, 14).data) : null;
          if (gameAccents.size > 200) gameAccents.delete(gameAccents.keys().next().value as string);
          gameAccents.set(picture, hue);
          setShown((s) => cxGameAccentNext(s, hue));
        } catch { gameAccents.set(picture, null); }
      };
      img.src = picture;
    }, CX_GAME_ACCENT_WAIT_MS);
    return () => { dead = true; clearTimeout(timer); };
  }, [on, picture]);
  return on ? shown : null;
}

/** A small scene drawn with a look's own colours: its ink, a line under the focus, the hue of each place (the card of a
 * palette, its preview). The look's tokens are put on the scene's box (cxLookVars), the scene drawn with `cx.*` as any page.
 * The section « Apparence » draws its cards in one place whatever the plugin (CX_SCENE_PLACE): the same cards everywhere.
 * Home, not the settings: in the settings' chalk, Escales' card and Craie's would be the same drawing. */
export const CX_SCENE_PLACE: CxPlace = 'home';
const dot = (hue: string, size: number) => ({ '--cx-place': hue, width: size, height: size, borderRadius: '50%', background: cx.place } as CSSProperties);
export function CxLookScene({ look, place, large }: { look: CxLook; place: CxPlace; large?: boolean }) {
  const k = large ? 2.4 : 1;
  const tunable = CX_PALETTES[look.palette]?.tunable;
  return <div aria-hidden="true" data-cx-scene={look.palette} data-cx-scene-place={place} style={{ ...(cxLookVars(look, place) as CSSProperties), display: 'flex', flexDirection: 'column', gap: 6 * k, padding: 10 * k,
    borderRadius: cx.radiusSm, background: cx.ink, boxShadow: `inset 0 0 0 1px ${cx.line}`, minWidth: 0 }}>
    <span style={{ display: 'block', width: 26 * k, height: 3 * k, borderRadius: 2, background: cx.place }} />
    <span style={{ display: 'block', height: 14 * k, borderRadius: 4 * k, background: cx.accent }} />
    <span style={{ display: 'block', height: 10 * k, width: '70%', borderRadius: 4 * k, background: cx.surface }} />
    <span style={{ display: 'flex', gap: 4 * k }}>
      {(tunable || large ? CX_PLACES : (['home'] as CxPlace[])).map((p) => <span key={p} style={dot(cxPlaceHue(look, p), 10 * k)} />)}
      {!tunable ? [cx.ok, cx.warn, cx.error].map((x, i) => <span key={i} style={{ width: 10 * k, height: 10 * k, borderRadius: '50%', background: x }} />) : null}
    </span>
  </div>;
}

/** A line of choices: its words on the left, one button per value on the right, the chosen one in place. */
export function CxChoiceRow<T extends string | number>({ label, description, value, options, onChange }: { label: ReactNode; description?: ReactNode; value: T | undefined;
  options: readonly (readonly [T, string])[]; onChange: (v: T) => void }) {
  return <CxRow label={label} description={description}>
    <Focusable flow-children="row" style={{ display: 'flex', flexWrap: 'wrap', gap: cxSpace('s'), justifyContent: 'flex-end' }}>
      {options.map(([v, words]) => <CxButton key={String(v)} size="meta" on={v === value} onClick={() => onChange(v)} data-cx-choice={String(v)}>{words}</CxButton>)}
    </Focusable>
  </CxRow>;
}

/** A number chosen on a rail (charter.ts cxSliderStep), as a line of a full-screen page: the whole line is one stop, ◀ ▶
 * move the value by one step (never past `min` and `max`), each step given at once to `onChange`; its rail in the accent,
 * in the ink under the line's fill. `format` writes the value (« 30 % »). A does nothing: Steam's legend says nothing for
 * it. Never Steam's blue-grey SliderField in a full-screen page. */
export function CxSlider({ label, description, value, min, max, step = 1, format, onChange, icon, autoFocus, className, props }: { label: ReactNode; description?: ReactNode;
  value: number; min: number; max: number; step?: number; format?: (v: number) => string; onChange: (v: number) => void; icon?: ReactNode; autoFocus?: boolean;
  className?: string; props?: Record<string, any> }) {
  const at = useRef(value);
  at.current = value;
  const direction = (e: any) => {
    const b = Number(e?.detail?.button);
    if (b !== CX_DIR_LEFT && b !== CX_DIR_RIGHT) return false;
    const next = cxSliderStep(at.current, b === CX_DIR_RIGHT ? 1 : -1, min, max, step);
    if (next !== at.current) { at.current = next; onChange(next); }
    return true;
  };
  const share = cxSliderShare(value, min, max);
  const words = format ? format(value) : String(value);
  return <CxRow label={label} description={description} icon={icon} autoFocus={autoFocus} className={className} onActivate={() => undefined} legend={{ ok: '' }}
    props={{ ...props, 'data-cx-slider': String(value), 'aria-valuemin': min, 'aria-valuemax': max, 'aria-valuenow': value, 'aria-valuetext': words, role: 'slider', onGamepadDirection: direction }}>
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: cxSpace('l') }}>
      <span className="cx-slider-rail" aria-hidden="true">
        <span className="cx-slider-fill" style={{ width: `${share * 100}%` }} />
        <span className="cx-slider-knob" style={{ left: `${share * 100}%` }} />
      </span>
      <span data-cx-slider-value="" style={{ minWidth: '4.5em', textAlign: 'right', fontSize: cxFont('body'), fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>{words}</span>
    </span>
  </CxRow>;
}

/** A value among many (charter.ts cxSelectStart), as a line of a full-screen page: the line shows the value chosen and « ▾ »;
 * A opens the list right under it, the focus on the value chosen; ▲ ▼ stop at the list's ends; A on a line chooses it and
 * closes, B closes without a change — the focus back on the line both ways. The value chosen wears the choice in place
 * (cxOn) and a check. Never Steam's blue-grey Dropdown in a full-screen page. */
export function CxSelect<T extends string | number>({ label, description, value, options, onChange, icon, autoFocus, className, props }: { label: ReactNode; description?: ReactNode;
  value: T | undefined; options: readonly (readonly [T, string])[]; onChange: (v: T) => void; icon?: ReactNode; autoFocus?: boolean; className?: string; props?: Record<string, any> }) {
  const [open, setOpen] = useState(false);
  const line = useRef<HTMLElement | null>(null), list = useRef<HTMLDivElement>(null);
  const start = cxSelectStart(options, value);
  const back = () => { setOpen(false); setTimeout(() => { cxTakeFocus(line.current, ''); }, 0); };
  useEffect(() => {
    if (!open) return undefined;
    const t = setTimeout(() => { cxTakeFocus(list.current?.querySelector(`[data-cx-option-at="${start}"]`) as HTMLElement | null, ''); }, 0);
    return () => clearTimeout(t);
  }, [open]);
  const chosen = options[start]?.[1] ?? '';
  const up = Number((GamepadButton as any)?.DIR_UP ?? 9), down = Number((GamepadButton as any)?.DIR_DOWN ?? 10);
  return <div data-cx-select="" style={{ display: 'flex', flexDirection: 'column', gap: cxSpace('xs') }}>
    <CxRow label={label} description={description} icon={icon} autoFocus={autoFocus} className={className} onActivate={() => setOpen(!open)}
      legend={{ ok: open ? tr('Fermer', 'Close') : tr('Choisir', 'Choose') }}
      props={{ ...props, 'aria-expanded': open, 'data-cx-select-value': String(value ?? ''), onGamepadFocus: (e: any) => { line.current = e?.currentTarget ?? line.current; props?.onGamepadFocus?.(e); },
        ref: (el: HTMLElement | null) => { if (el) line.current = el; } }}>
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: cxSpace('s'), fontSize: cxFont('body'), fontWeight: 700 }}>
        <span lang={CX_LANG}>{chosen}</span><span aria-hidden="true" style={{ opacity: 0.7 }}>{open ? '▴' : '▾'}</span></span>
    </CxRow>
    {open ? <Focusable ref={list as any} data-cx-select-list="" role="listbox" flow-children="column" onCancelButton={(e: any) => { try { e?.stopPropagation?.(); e?.preventDefault?.(); } catch { /* a plain event */ } back(); }}
      {...cxLegend({ cancel: tr('Fermer', 'Close') })}
      style={{ display: 'flex', flexDirection: 'column', gap: cxSpace('xs'), padding: cxSpace('xs'), marginLeft: cxSpace('xxl'), borderRadius: cx.radius, background: cx.raised }}>
      {options.map(([v, words], i) => {
        const on = i === start && options[start]?.[0] === value;
        const edge = (e: any) => { const b = Number(e?.detail?.button); return (b === up && i === 0) || (b === down && i === options.length - 1); };
        return <Focusable key={String(v)} data-cx-option={String(v)} data-cx-option-at={i} role="option" aria-selected={on} className="cx-item" focusClassName="cx-focus-row" noFocusRing
          onActivate={() => { if (v !== value) onChange(v); back(); }} onGamepadDirection={edge} onGamepadFocus={(e: any) => cxShowRow(e?.currentTarget)}
          {...cxLegend({ ok: tr('Choisir', 'Choose'), cancel: tr('Fermer', 'Close') })}
          style={{ display: 'flex', alignItems: 'center', gap: cxSpace('m'), minHeight: 48, padding: `${cxSpace('s')} ${cxSpace('l')}`, boxSizing: 'border-box', borderRadius: cx.radius,
            fontSize: cxFont('body'), fontWeight: 600, ...(on ? cxOn : { color: cx.text }) }}>
          <span aria-hidden="true" style={{ width: '1em', flex: '0 0 auto', display: 'inline-flex' }}>{on ? <FaCheckCircle /> : null}</span>
          <span lang={CX_LANG} style={{ minWidth: 0, ...CX_WORDS }}>{cxWords(words)}</span>
        </Focusable>;
      })}
    </Focusable> : null}
  </div>;
}

/** Where a place's row starts from: a hue chosen by hand (its tune), else the preset's own — its real angle (Escales' amber
 * is 70°, between two stops of the rail) and its name, with the intensity nearest to its chroma for a first change. */
const hueOfPlace = (look: CxLook, place: CxPlace): { tune: CxTune; own?: readonly [string, string] } => {
  if (look.palette === 'custom') return { tune: look.custom || CX_CUSTOM_DEFAULT };
  const mine = look.places?.[place];
  if (mine) return { tune: mine };
  const pal = CX_PALETTES[look.palette] || CX_PALETTES.escales;
  const h = CX_HUES[pal.places[place] || pal.places.home];
  return { tune: { h: h.h, c: h.c >= 0.11 ? 'vivid' : h.c >= 0.08 ? 'medium' : 'soft' }, own: [h.fr, h.en] };
};
const INTENSITY_ORDER: CxIntensity[] = ['soft', 'medium', 'vivid'];
/** A hue said in words a player knows, never in degrees (« Corail », « Bleu ciel »): the name of the stretch of the colour
 * wheel (OKLCH) it falls in. French first, then English. */
export const CX_HUE_WORDS: readonly (readonly [number, string, string])[] = [
  [15, 'Rose', 'Pink'], [40, 'Corail', 'Coral'], [60, 'Orange', 'Orange'], [90, 'Ambre', 'Amber'], [115, 'Or', 'Gold'], [155, 'Vert', 'Green'], [190, 'Menthe', 'Mint'],
  [225, 'Bleu ciel', 'Sky blue'], [270, 'Bleu', 'Blue'], [300, 'Violet', 'Violet'], [345, 'Mauve', 'Mauve'], [360, 'Rose', 'Pink'],
];
export function cxHueWords(h: number): readonly [string, string] {
  const a = ((Number(h) % 360) + 360) % 360;
  const at = CX_HUE_WORDS.find(([to]) => a < to) || CX_HUE_WORDS[CX_HUE_WORDS.length - 1];
  return [at[1], at[2]];
}

/** One hue chosen with the controller, as the rest of the section: ◀ ▶ turn it by 15° and Y changes its intensity — a
 * preview only, on the plugin's own page; A saves what is shown, B (or leaving the row) gives back the hue of before;
 * X gives back the preset's own, at once. The words say the real angle (70° for Escales' amber, never the rail's 75°). */
export function CxHueRow({ label, tune, own, swatch, onPreview, onSave, onReset }: { label: ReactNode; tune: CxTune; own?: readonly [string, string]; swatch: string;
  onPreview: (t: CxTune | null) => void; onSave: (t: CxTune) => void; onReset?: () => void }) {
  const [shown, setShown] = useState<CxTune | null>(null);
  const showing = useRef<CxTune | null>(null);
  const show = (t: CxTune | null) => { showing.current = t; setShown(t); onPreview(t); };
  const from = () => showing.current || tune;
  useEffect(() => () => { if (showing.current) { showing.current = null; onPreview(null); } }, []);
  const direction = (e: any) => {
    const b = Number(e?.detail?.button);
    if (b !== CX_DIR_LEFT && b !== CX_DIR_RIGHT) return false;
    const f = from();
    show({ h: cxHueTurn(f.h, b === CX_DIR_RIGHT ? 1 : -1), c: f.c });
    return true;
  };
  const intensity = () => {
    const f = from();
    show({ h: cxHueSnap(f.h), c: INTENSITY_ORDER[(INTENSITY_ORDER.indexOf(f.c) + 1) % INTENSITY_ORDER.length] });
  };
  const keep = () => {
    const t = showing.current;
    if (!t) return;
    showing.current = null; setShown(null);
    onSave(t);
  };
  const cancel = (e: any) => {
    if (!showing.current) return;
    show(null);
    try { e?.stopPropagation?.(); e?.preventDefault?.(); } catch { /* a plain event */ }
  };
  const reset = onReset ? () => { showing.current = null; setShown(null); onReset(); } : undefined;
  const words = (t: CxTune) => CX_INTENSITY_NAMES[t.c] || CX_INTENSITY_NAMES.medium;
  // the colour in words (never its angle: data-cx-hue keeps it for the benches), what ◀ ▶ and A do in a few plain words
  const named = (t: CxTune) => cxHueWords(t.h);
  const description = shown
    ? tr(`Aperçu : ${named(shown)[0]}, ${words(shown)[0].toLowerCase()} · A pour la garder, rien n’est changé avant`, `Preview: ${named(shown)[1]}, ${words(shown)[1].toLowerCase()} · A to keep it; nothing changes until then`)
    : own ? tr(`${own[0]}, la couleur de la palette · ◀ ▶ pour en essayer une autre`, `${own[1]}, the palette’s own color · ◀ ▶ to try another`)
      : tr(`${named(tune)[0]}, ${words(tune)[0].toLowerCase()} · ◀ ▶ pour en essayer une autre`, `${named(tune)[1]}, ${words(tune)[1].toLowerCase()} · ◀ ▶ to try another`);
  const legend = shown ? { ok: tr('Enregistrer', 'Save'), cancel: tr('Annuler', 'Cancel'), y: tr('Intensité', 'Intensity'), ...(reset ? { x: tr('Rétablir', 'Reset') } : {}) }
    : { ok: '', y: tr('Intensité', 'Intensity'), ...(reset ? { x: tr('Rétablir', 'Reset') } : {}) };
  const colour = shown ? cxCustomAccent(shown.h, shown.c) : swatch;
  return <CxRow label={label} description={description} onActivate={keep} legend={legend}
    props={{ 'data-cx-hue': String(shown ? shown.h : tune.h), 'data-cx-hue-preview': shown ? 'true' : undefined, onGamepadDirection: direction, onOptionsButton: intensity,
      onCancelButton: cancel, onGamepadBlur: () => { if (showing.current) show(null); }, ...(reset ? { onSecondaryButton: () => reset() } : {}) }}>
    <span aria-hidden="true" data-cx-swatch={colour} style={{ '--cx-place': colour, display: 'block', width: 40, height: 28, borderRadius: cx.radiusSm, background: cx.place, boxShadow: `inset 0 0 0 2px ${cxMix(cx.text, 30)}` } as CSSProperties} />
  </CxRow>;
}

/** The section « Apparence » every plugin shows, alone or not, the same everywhere: the scope (« Suivre la console » or its
 * own; not in ConsoleDeck, which sets the console's: `console`), the palette (a card per preset: the focus on a card shows
 * it at once, A chooses it, B gives back what was there, Y opens it full screen), the hues (Escales, Craie, Personnalisée:
 * ◀ ▶ and Y show one, A saves it, B gives back the one of before, X the preset's own), the ink, the game's colours, the
 * text's size, reduced motion, the density. Every choice but a card or a hue under the focus is saved at once. */
export function CxAppearanceSection({ plugin, place, console: forConsole, title }: { plugin: string; place: CxPlace; console?: boolean; title?: ReactNode }) {
  const { look: shown, scope } = useLook(plugin, place);
  const saved = cxOwnLook(plugin) || cxConsoleLook();
  const look = saved;
  const save = (next: Partial<CxLook>) => { cxLookPreview(plugin, null); cxLookSave(plugin, cxLookClean({ ...look, ...next })); };
  const onCard = useRef<string | null>(null);
  useEffect(() => () => cxLookPreview(plugin, null), [plugin]);
  const pal = CX_PALETTES[look.palette];
  const card = (id: CxPaletteId) => {
    const candidate = cxLookClean({ ...look, palette: id });
    return <Focusable key={id} data-cx-palette={id} className="cx-item" focusClassName="cx-focus" noFocusRing aria-pressed={look.palette === id}
      onGamepadFocus={() => { onCard.current = id; cxLookPreview(plugin, id === look.palette ? null : candidate); }}
      onGamepadBlur={() => { onCard.current = null; setTimeout(() => { if (!onCard.current) cxLookPreview(plugin, null); }, 0); }}
      onActivate={() => save({ palette: id })}
      onOptionsButton={() => cxShowLook(candidate, CX_SCENE_PLACE)}
      onCancelButton={(e: any) => { if (shown.palette !== look.palette) { cxLookPreview(plugin, null); try { e?.stopPropagation?.(); e?.preventDefault?.(); } catch { /* a plain event */ } } }}
      {...cxLegend({ ok: tr('Choisir', 'Choose'), y: tr('Aperçu', 'Preview') })}
      style={{ display: 'flex', flexDirection: 'column', gap: cxSpace('s'), width: 168, padding: cxSpace('s'), boxSizing: 'border-box', borderRadius: cx.radius,
        ...(look.palette === id ? cxOn : { background: cx.surface, color: cx.text }) }}>
      <CxLookScene look={candidate} place={CX_SCENE_PLACE} />
      <span lang={CX_LANG} style={{ fontSize: cxFont('meta'), fontWeight: 700, lineHeight: 1.25, ...CX_WORDS }}>{tr(CX_PALETTES[id].fr, CX_PALETTES[id].en)}</span>
    </Focusable>;
  };
  // a hue: ◀ ▶ and Y show it on this page only (cxLookPreview), A saves it, B gives back the one of before; X gives back the preset's own
  const withHue = (p: CxPlace, t: CxTune | null): Partial<CxLook> => {
    if (look.palette === 'custom') return { custom: t || CX_CUSTOM_DEFAULT };
    const places = { ...(look.places || {}) };
    if (t) places[p] = t; else delete places[p];
    return { places };
  };
  const tune = (p: CxPlace, t: CxTune | null) => save(withHue(p, t));
  const hueShown = useRef<string | null>(null);
  const previewHue = (p: CxPlace, t: CxTune | null) => {
    if (t) {
      const candidate = cxLookClean({ ...look, ...withHue(p, t) });
      hueShown.current = JSON.stringify(candidate);
      cxLookPreview(plugin, candidate);
      return;
    }
    // taken away only if it is still the one this row showed (a card's preview, focused just after, stays)
    if (hueShown.current && JSON.stringify(cxLookOf(plugin)) === hueShown.current) cxLookPreview(plugin, null);
    hueShown.current = null;
  };
  const ownName = tr('Propre à cette application', 'This application only');
  return <CxSection title={title ?? tr('Apparence', 'Appearance')} style={{ marginTop: cxSpace('l') }}>
    {!forConsole ? <CxChoiceRow label={tr('Portée', 'Scope')}
      description={scope === 'own' ? tr('Ces réglages ne valent que pour cette application.', 'These settings apply to this application only.')
        : tr('Ces réglages valent pour toute la console : les autres applications les suivent aussi.', 'These settings apply to the whole console: the other applications follow them too.')}
      value={scope} options={[['console', tr('Suivre la console', 'Follow the console')], ['own', ownName]] as const}
      onChange={(v) => { cxLookPreview(plugin, null); cxLookSetScope(plugin, v); }} /> : null}
    <CxRow label={tr('Palette', 'Palette')} description={tr(pal.pitch[0], pal.pitch[1])} />
    <Focusable data-cx-palettes="" flow-children="row" style={{ display: 'flex', flexWrap: 'wrap', gap: cxSpace('m') }}>{CX_PALETTE_IDS.map(card)}</Focusable>
    {look.palette === 'custom' ? <CxHueRow label={tr('Couleur de la palette', 'Palette color')} tune={look.custom || CX_CUSTOM_DEFAULT} swatch={cxPlaceHue(look, place)}
      onPreview={(t) => previewHue(place, t)} onSave={(t) => tune(place, t)} onReset={() => save({ custom: CX_CUSTOM_DEFAULT })} />
      : pal.tunable ? CX_PLACES.map((p) => { const { tune: at, own } = hueOfPlace(look, p);
        return <CxHueRow key={p} label={tr(CX_PLACE_NAMES[p][0], CX_PLACE_NAMES[p][1])} tune={at} own={own} swatch={cxPlaceHue(look, p)}
          onPreview={(t) => previewHue(p, t)} onSave={(t) => tune(p, t)} onReset={look.places?.[p] ? () => tune(p, null) : undefined} />; }) : null}
    <CxChoiceRow label={tr('Fond', 'Background')} description={tr('La couleur derrière les pages. Noir convient aux écrans OLED.', 'The color behind the pages. Black suits OLED screens.')}
      value={look.ink ?? 'auto'} options={[['auto', tr('Celui de la palette', 'The palette’s own')], ...CX_INK_IDS.map((id) => [id, tr(CX_INKS[id].fr, CX_INKS[id].en)] as const)] as const}
      onChange={(v) => save({ ink: v === 'auto' ? undefined : (v as CxInkId) })} />
    <CxSwitchRow label={tr('Couleurs du jeu', 'Game colors')} description={tr('Le fond de l’accueil et de Découvrir prend la couleur de l’image du jeu, en plus sombre.',
      'The background of the home and of Discover takes on the color of the game’s picture, darker.')}
      on={look.game?.scene !== false} onChange={(on) => save({ game: { scene: on, accent: look.game?.accent === true } })} />
    <CxChoiceRow label={tr('Taille du texte', 'Text size')} value={look.text ?? 100}
      options={CX_TEXT_SIZES.map((n) => [n, cxFmt.percent(n)] as const)} onChange={(v) => save({ text: v as CxLook['text'] })} />
    <CxSwitchRow label={tr('Animations réduites', 'Reduced motion')} description={tr('Rien ne glisse ni ne grandit sous le focus.', 'Nothing slides or grows under the focus.')}
      on={look.calm === true} onChange={(on) => save({ calm: on })} />
    <CxChoiceRow label={tr('Densité', 'Density')} value={look.density ?? 'airy'}
      options={[['airy', tr('Aérée', 'Airy')], ['compact', tr('Compacte', 'Compact')]] as const} onChange={(v) => save({ density: v as CxLook['density'] })} />
  </CxSection>;
}

/** A preset full screen (Y on its card): the same scene, larger, its name and its pitch; B closes it. The section passes
 * CX_SCENE_PLACE, as for its cards. */
export function cxShowLook(look: CxLook, place: CxPlace): void {
  const pal = CX_PALETTES[look.palette];
  try {
    showModal(<ModalRoot>
      <div style={{ ...(cxLookVars(look, place) as CSSProperties), display: 'flex', flexDirection: 'column', gap: cxSpace('l'), color: cx.text, background: cx.ink, padding: cxSpace('xl'), borderRadius: cx.radius }}>
        <CxStyle />
        <div style={{ fontSize: cxFont('title'), fontWeight: 700 }}>{tr(pal.fr, pal.en)}</div>
        <div style={{ fontSize: cxFont('body'), color: cx.dim, maxWidth: cx.measure, lineHeight: 1.45 }}>{tr(pal.pitch[0], pal.pitch[1])}</div>
        <CxLookScene look={look} place={place} large />
      </div>
    </ModalRoot>);
  } catch { /* no modal: the card shows it already */ }
}
