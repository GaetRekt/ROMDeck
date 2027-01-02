/** A plugin's screens, written once and drawn two ways (surface/theme.ts decides):
 *  - with the console's theme, on a full-screen page: the console's kit (ui/console.tsx) — its rail, its rows, its colours;
 *  - without it: Steam's own components (its settings' column, Field, ToggleField, DropdownItem, DialogButton, TextField),
 *    with no colour, font, corner nor ground of ours, so that the page follows Steam or any CSS Loader theme;
 *  - in the quick access menu: Decky's components both ways, in the kit's box (CxQamPanel) with the theme only.
 *  Same pages, words, order and presses in every case.
 *  For another plugin of the console: copy src/ui/ and src/surface/ as they are; give src/game.ts (`refresh()`) and, in
 *  src/i18n.ts, `french`, `locale` and `tr(fr, en)`; draw the page in <Pages>, the
 *  panel in <Panel>, and take every row from here instead of @decky/ui. A screen never asks which design it wears. */
import { Children, cloneElement, createContext, Fragment, isValidElement, useContext, useEffect, useRef, useSyncExternalStore, type ComponentType, type CSSProperties, type ReactElement, type ReactNode, type RefObject } from 'react';
import * as D from '@decky/ui';
import { Focusable } from '@decky/ui';
import { FaCheckCircle, FaClock, FaExclamationTriangle, FaTimes, FaUser } from 'react-icons/fa';
import { tr } from '../i18n';
import { CX_DIR_LEFT, CX_DIR_RIGHT, CxButton, CxQamPanel, CxRailPage, CxRow, CxSection, CxSelect, CxStatus, CxStyle, CxSwitchRow, cx, cxFont, cxFrenchSpaces, cxLegend, cxLookJoin, cxOn, cxPageWidth, cxRubricBumpers,
  cxRubricLegend, cxShowRow, cxSpace, cxTakeFocus, useLook, type CxPlace, type CxTone } from '../ui/console';
import { ThemeWatch } from './theme';

// ---- the one decision ----------------------------------------------------------------------------------------------------

const watch = new ThemeWatch(() => (D.findSP as any)?.()?.document);
/** The console's theme is on, followed live. */
export function useConsoleTheme(): boolean { return useSyncExternalStore(watch.subscribe, watch.read, watch.read); }

type Surface = { theme: boolean; page: boolean };
const Where = createContext<Surface>({ theme: false, page: false });
const useSurface = () => useContext(Where);

/** With the theme, the player's palette (ui/console.tsx cxLookJoin), held while a page or a panel of the plugin is drawn;
 *  without it, nothing of ours on Steam's windows. Mounted in the background too, the palette is followed all the time. */
export function LookKeeper({ plugin }: { plugin: string }) {
  const theme = useConsoleTheme();
  useEffect(() => (theme ? holdLook(plugin) : undefined), [theme, plugin]);
  return null;
}
const held = new Map<string, { count: number; leave: () => void }>();
function holdLook(plugin: string): () => void {
  const hold = held.get(plugin) || { count: 0, leave: cxLookJoin(plugin) };
  hold.count += 1; held.set(plugin, hold);
  return () => { hold.count -= 1; if (!hold.count) { held.delete(plugin); hold.leave(); } };
}

// ---- the page and the panel ----------------------------------------------------------------------------------------------

export type PageEntry = { id: string; label: string; icon?: ComponentType<{ style?: CSSProperties }>; /** a space before it, in the kit's rail */ gap?: boolean };
type PagesProps = { plugin: string; place: CxPlace; title: string; pages: readonly PageEntry[]; open: string; onPick: (id: string) => void;
  /** Rules for the kit's design only, never written without the theme. */ css?: string;
  className?: string;
  /** B in the content, when something is open there (a sheet); otherwise B goes to the column, then leaves. */ onBack?: () => void;
  children: ReactNode };

/** A full-screen page with a column of pages: LB / RB from one to the next, B from the content to the column, then out. */
export function Pages(props: PagesProps) {
  const theme = useConsoleTheme();
  return theme ? <ConsolePages {...props} /> : <SteamPages {...props} />;
}

const UP = 9;
/** Up from the first row of the content stops there: Steam's own bar (search, account) is not above a page (seen on the
 *  console, 30/12/2026: the selection went to it from the first friend). */
function useTopStop(box: RefObject<HTMLElement>) {
  useEffect(() => {
    const root = box.current, doc = root?.ownerDocument;
    if (!root || !doc) return undefined;
    const press = (event: any) => {
      if (Number(event?.detail?.button ?? -1) !== UP) return;
      const at = Array.from(doc.querySelectorAll<HTMLElement>('.gpfocus')).pop(), first = stops(root)[0];
      if (!at || !first || !root.contains(at)) return;
      if (at.getBoundingClientRect().top <= first.getBoundingClientRect().top + 4) try { event.preventDefault?.(); event.stopPropagation?.(); event.stopImmediatePropagation?.(); } catch { /* an older client */ }
      // the selection has left the page all the same (Steam moved it first, or what is above takes no focus): it is taken back
      const page = root.closest('[data-surface]') || root;
      const back = () => { const now = Array.from(doc.querySelectorAll('.gpfocus')).pop(); if (at.isConnected && now && !page.contains(now)) cxTakeFocus(at, ''); };
      setTimeout(back, 0); setTimeout(back, 60);
    };
    doc.addEventListener('vgp_onbuttondown', press, true);
    return () => doc.removeEventListener('vgp_onbuttondown', press, true);
  }, []);
}

function Content({ theme, props, style }: { theme: boolean; props: PagesProps; style?: CSSProperties }) {
  const back = props.onBack, box = useRef<HTMLDivElement>(null);
  useTopStop(box);
  return <Where.Provider value={{ theme, page: true }}>
    <Focusable ref={box} className={props.className} flow-children="column" style={style} onCancelButton={back ? (event: any) => { event?.stopPropagation?.(); back(); } : undefined}>
      {props.children}
    </Focusable>
  </Where.Provider>;
}

function ConsolePages(props: PagesProps) {
  const look = useLook(props.plugin, props.place);
  return <div data-surface="console" style={{ ...look.vars, display: 'contents' }}>
    <LookKeeper plugin={props.plugin} />
    <CxRailPage title={<span>{props.title.split(' ').map((word, index) => <Fragment key={index}>{index ? ' ' : ''}<span style={{ whiteSpace: 'nowrap' }}>{word}</span></Fragment>)}</span>} rubrics={props.pages} open={props.open} onPick={props.onPick}>
      <style>{SURFACE_CSS + (props.css || '')}</style>
      <Content theme props={props} style={{ display: 'flex', flexDirection: 'column', minWidth: 0, maxWidth: cxPageWidth('settings') }} />
    </CxRailPage>
  </div>;
}

function SteamPages(props: PagesProps) {
  const root = useRef<HTMLDivElement>(null);
  // LB / RB: the page beside, and the selection on its line of the column, once it is the open one
  const pick = (id: string) => {
    props.onPick(id);
    setTimeout(() => { cxTakeFocus(root.current?.querySelector<HTMLElement>('[role="tab"][aria-selected="true"]') || null, ''); }, 60);
  };
  const step = cxRubricBumpers(props.pages.map((page) => page.id), props.open, pick);
  return <Focusable ref={root} data-surface="steam" onButtonDown={step} {...cxRubricLegend()} style={{ height: '100%' }}>
    <SteamColumn {...props}><Content theme={false} props={props} /></SteamColumn>
  </Focusable>;
}

/** Steam's own settings column. DFL's SidebarNavigation follows the address of the page; here the open page is the
 *  plugin's, so what it draws (Steam's paged settings) is given `page` and `onPageRequested` directly. */
function SteamColumn({ title, pages, open, onPick, children }: PagesProps) {
  // no 'separator' between the pages (`gap`): given one, Steam marks the line after the open page (seen on the console, 30/12/2026)
  const list: any[] = pages.map(({ id, label, icon: Icon }) => ({ identifier: id, title: label, icon: Icon ? <Icon /> : undefined, content: id === open ? children : null }));
  const native: any = D.SidebarNavigation;
  if (typeof native !== 'function') return <PlainColumn title={title} pages={pages} open={open} onPick={onPick}>{children}</PlainColumn>;
  const drawn = native({ pages: list.map((page) => ({ ...page, route: '/' + page.identifier })), disableRouteReporting: true });
  if (!isValidElement(drawn)) return <PlainColumn title={title} pages={pages} open={open} onPick={onPick}>{children}</PlainColumn>;
  return cloneElement(drawn as ReactElement<any>, { title, showTitle: true, pages: list, page: open, onPageRequested: onPick });
}
/** The same column with Steam's buttons, should its own not be found. */
function PlainColumn({ title, pages, open, onPick, children }: Pick<PagesProps, 'title' | 'pages' | 'open' | 'onPick' | 'children'>) {
  return <Focusable flow-children="row" style={{ display: 'grid', gridTemplateColumns: '260px minmax(0, 1fr)', height: '100%' }}>
    <Focusable role="tablist" flow-children="column"><D.DialogHeader>{title}</D.DialogHeader>
      {pages.map((page) => <D.DialogButton key={page.id} {...({ role: 'tab', 'aria-selected': page.id === open } as any)} onClick={() => onPick(page.id)}>{page.label}</D.DialogButton>)}
    </Focusable>
    <div style={{ overflowY: 'auto', minWidth: 0 }}>{children}</div>
  </Focusable>;
}

/** The plugin's panel in the quick access menu. */
export function Panel({ plugin, place, children }: { plugin: string; place: CxPlace; children: ReactNode }) {
  const theme = useConsoleTheme();
  const body = <Where.Provider value={{ theme, page: false }}>{children}</Where.Provider>;
  return theme ? <ConsolePanel plugin={plugin} place={place}>{body}</ConsolePanel> : body;
}
function ConsolePanel({ plugin, place, children }: { plugin: string; place: CxPlace; children: ReactNode }) {
  return <CxQamPanel style={useLook(plugin, place).vars}><LookKeeper plugin={plugin} /><CxStyle />{children}</CxQamPanel>;
}

/** Something drawn outside both (the plugin's icon in Decky's list) that differs with the theme. */
export function WithTheme({ children }: { children: (theme: boolean) => ReactNode }) { return <>{children(useConsoleTheme())}</>; }

// ---- the focus -----------------------------------------------------------------------------------------------------------

/** What takes the focus inside a box, in the page's order, whoever drew it (Steam marks each `Focusable`). */
export function stops(box: ParentNode | null | undefined, within = ''): HTMLElement[] {
  if (!box) return [];
  const boxes: ParentNode[] = within ? Array.from(box.querySelectorAll(within)) : [box];
  return boxes.flatMap((part) => Array.from(part.querySelectorAll<HTMLElement>('.DialogButton, button, .Focusable')))
    .filter((stop) => !stop.querySelector('.DialogButton, button, .Focusable') && (typeof stop.getClientRects !== 'function' || stop.getClientRects().length > 0));
}
/** The selection is in the page's column. */
export const inColumn = (box: Element | null | undefined) => !!box?.ownerDocument.querySelector('[data-cx-rail] .gpfocus, [role="tablist"] .gpfocus');
/** The kit's rail gives back a focus it was not told about; true when this element is the kit's and its focus was asked. */
export function takeKitFocus(element: HTMLElement): boolean | null { return element.closest?.('[data-cx-main]') ? cxTakeFocus(element, '') : null; }

/** What A does on a main button, by the box it is drawn in: a line of the kit does not answer `element.click()` in Steam's
 *  window (seen on the console, 30/12/2026), as Steam's own buttons do. */
const presses = new WeakMap<Element, () => void>();
export function press(stop: HTMLElement): void {
  for (let box: Element | null = stop; box; box = box.parentElement) { const run = presses.get(box); if (run) { run(); return; } }
  stop.click();
}

// ---- words ---------------------------------------------------------------------------------------------------------------

const pieces = (node: ReactNode): ReactNode[] => Children.toArray(node).flatMap((piece) => isValidElement(piece) && piece.type === Fragment ? pieces((piece.props as any).children) : [piece]);
/** Words given in several pieces joined into one text, with the no-break spaces French puts before « : » and « ? »; anything else as it is. */
function said(node: ReactNode): ReactNode {
  const all = pieces(node);
  if (!all.length || !all.every((piece) => typeof piece === 'string' || typeof piece === 'number')) return node;
  const text = all.join('');
  return tr('fr', 'en') === 'fr' ? cxFrenchSpaces(text) : text;
}
const isIcon = (node: ReactNode): node is ReactElement => isValidElement(node) && typeof node.type === 'function' && !(node.props as any)?.children;
/** The icon a button's words start with, apart from them: a row puts it in its own place. */
function iconAndWords(children: ReactNode): { icon?: ReactNode; words: ReactNode } {
  const all = pieces(children);
  if (!isIcon(all[0])) return { words: said(children) };
  const rest = all.slice(1);
  if (typeof rest[0] === 'string') rest[0] = rest[0].trimStart();
  return { icon: all[0], words: said(rest.filter((piece) => piece !== '')) };
}

/** Words at a role of the kit's scale; without the theme, Steam's own size and colour (only paler for `dim`). */
export function Words({ size = 'meta', dim, strong, mono, className, children }: { size?: 'meta' | 'body' | 'code'; dim?: boolean; strong?: boolean; mono?: boolean; className?: string; children: ReactNode }) {
  const { theme, page } = useSurface();
  const words = strong ? <b>{children}</b> : children;
  const plain: CSSProperties = { minWidth: 0, ...(dim ? { opacity: .74 } : {}), ...(mono ? { wordBreak: 'break-word', ...(theme ? { fontFamily: 'monospace' } : {}) } : {}) };
  if (!theme) return size === 'code' && page ? <div className={className} style={{ textAlign: 'center' }}><D.DialogHeader>{words}</D.DialogHeader></div> : <div className={className} style={plain}>{words}</div>;
  const px = size === 'code' ? { fontSize: 34, fontWeight: 700, letterSpacing: 6, lineHeight: 1.3, textAlign: 'center' as const } : { fontSize: page ? cxFont(size) : 16, lineHeight: 1.4 };
  return <div className={className} style={{ width: '100%', ...px, ...plain }}>{words}</div>;
}

// ---- sections and rows ---------------------------------------------------------------------------------------------------

export function PanelSection({ title, children }: { title?: string; children?: ReactNode }) {
  const { theme, page } = useSurface();
  if (!page) return <D.PanelSection title={title}>{children}</D.PanelSection>;
  if (theme) return <CxSection title={title && said(title)}>{children}</CxSection>;
  return <D.DialogControlsSection>{title ? <D.DialogControlsSectionHeader>{said(title)}</D.DialogControlsSectionHeader> : null}{children}</D.DialogControlsSection>;
}
export function PanelSectionRow({ children }: { children?: ReactNode }) {
  return useSurface().page ? <>{children}</> : <D.PanelSectionRow>{children}</D.PanelSectionRow>;
}
/** A title between the lines of one list. */
export function GroupTitle({ className, children }: { className?: string; children: ReactNode }) {
  if (!useSurface().theme) return <div className={className}><D.DialogControlsSectionHeader>{children}</D.DialogControlsSectionHeader></div>;
  return <div className={className} style={{ fontSize: cxFont('title'), fontWeight: 700, lineHeight: 1.25, margin: `${cxSpace('l')} 0 ${cxSpace('xs')}` }}>{children}</div>;
}
/** Lines one under the other: the kit's space between them; Steam's rows carry their own. */
export function Stack({ children, space }: { children: ReactNode; space?: boolean }) {
  return <div style={{ width: '100%', display: 'flex', flexDirection: 'column', ...(useSurface().theme ? { gap: cxSpace('s'), ...(space ? { marginTop: cxSpace('xl') } : {}) } : {}) }}>{children}</div>;
}

type Row = { children?: ReactNode; description?: ReactNode; onClick?: (event?: any) => void; disabled?: boolean; layout?: string;
  /** The row opens and closes what is under it: « ▾ » or « ▴ » at its end. */ open?: boolean;
  /** Its words in Steam's legend (« Sélectionner » otherwise). */ legend?: string;
  /** A press that removes or revokes something: in the kit, its words in the error's colour. */ danger?: boolean;
  /** The screen's one main button (join a friend, invite them). */ main?: boolean;
  /** Said at the end of the row: what it holds now, or what A does with it. */ value?: ReactNode;
  /** A picture before that, wide or (`tall`) a cover. */ picture?: string; tall?: boolean };

export function ButtonItem({ open, legend, danger, main, value, picture, tall, ...p }: Row) {
  const { theme, page } = useSurface();
  if (!page) return <D.ButtonItem layout="below" description={p.description} disabled={p.disabled} onClick={p.onClick}>{p.children}</D.ButtonItem>;
  const { icon, words } = iconAndWords(p.children), run = () => { if (!p.disabled) p.onClick?.(); };
  const keep = (box: HTMLElement | null) => { if (box) presses.set(box, run); };
  const ok = p.disabled ? '' : legend ?? (open === undefined ? undefined : open ? tr('Replier', 'Collapse') : tr('Déplier', 'Expand'));
  const mark = open === undefined && value === undefined && !picture ? null : <span style={{ display: 'inline-flex', alignItems: 'center', gap: 12 }}>
    {picture ? <Picture src={picture} tall={tall} /> : null}{value === undefined ? null : theme ? <span style={{ fontSize: cxFont('body'), fontWeight: 700 }}>{said(value)}</span> : <span>{said(value)}</span>}
    {open === undefined ? null : <span aria-hidden="true">{open ? '▴' : '▾'}</span>}</span>;
  if (!theme) return main ? <div ref={keep}><D.ButtonItem layout="below" description={said(p.description)} disabled={p.disabled} onClick={run}>{icon}{icon ? ' ' : null}{words}</D.ButtonItem></div>
    : <D.Field label={words} icon={icon} description={said(p.description)} disabled={p.disabled} focusable onActivate={run} {...cxLegend(ok === undefined ? {} : { ok })}>{mark}</D.Field>;
  if (main) return <div ref={keep} style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: cxSpace('s'), padding: `${cxSpace('s')} 0` }}>
    <CxButton kind="main" icon={icon} disabled={p.disabled} onClick={run} legend={legend ? { ok: legend } : undefined} onGamepadFocus={(event: any) => cxShowRow(event?.currentTarget)}>{words}</CxButton>
    {p.description ? <span role="status" style={{ fontSize: cxFont('meta'), lineHeight: 1.4, color: cx.dim, maxWidth: cx.measure }}>{said(p.description)}</span> : null}
  </div>;
  return <CxRow icon={icon} label={danger ? <span className="surface-danger">{words}</span> : words} description={said(p.description)} onActivate={run}
    style={p.disabled ? { opacity: .55 } : undefined} legend={ok === undefined ? undefined : { ok }} props={{ 'aria-disabled': p.disabled ? 'true' : undefined, 'aria-expanded': open }}>{mark}</CxRow>;
}

function Picture({ src, tall }: { src: string; tall?: boolean }) {
  const width = tall ? 36 : 96, height = tall ? 54 : 45;
  return <img src={src} alt="" style={{ height, width, flex: `0 0 ${width}px`, objectFit: 'cover', ...(useSurface().theme ? { borderRadius: tall ? 6 : cx.radiusSm } : {}) }} />;
}

/** « Accepter », « Refuser »: buttons, not lines. */
export function DialogButton({ main, ...p }: { children?: ReactNode; onClick?: () => void; onOKActionDescription?: string; main?: boolean }) {
  const { theme, page } = useSurface();
  if (!page || !theme) return <D.DialogButton onClick={p.onClick} onOKActionDescription={p.onOKActionDescription}>{p.children}</D.DialogButton>;
  return <CxButton kind={main ? 'main' : 'plain'} onClick={p.onClick} legend={p.onOKActionDescription ? { ok: p.onOKActionDescription } : undefined}
    onGamepadFocus={(event: any) => cxShowRow(event?.currentTarget)} style={{ alignSelf: 'flex-start' }}>{p.children}</CxButton>;
}

export function ToggleField(p: { label: string; description?: ReactNode; checked: boolean; onChange: (value: boolean) => void }) {
  const { theme, page } = useSurface();
  if (!page || !theme) return <D.ToggleField label={said(p.label)} description={said(p.description)} checked={p.checked} onChange={p.onChange} />;
  return <CxSwitchRow label={said(p.label)} description={said(p.description)} on={p.checked} onChange={p.onChange} />;
}

type Choice = { data: any; label: string };
export function DropdownItem(p: { label: string; description?: ReactNode; selectedOption: any; rgOptions: Choice[]; onChange: (option: any) => void }) {
  const { theme, page } = useSurface();
  if (!page || !theme) return <D.DropdownItem label={said(p.label)} description={said(p.description)} selectedOption={p.selectedOption} rgOptions={p.rgOptions} onChange={p.onChange} />;
  return <CxSelect label={said(p.label)} description={said(p.description)} value={p.selectedOption} options={p.rgOptions.map((option) => [option.data, option.label] as const)}
    onChange={(value) => { const option = p.rgOptions.find((item) => item.data === value); if (option) p.onChange(option); }} />;
}

type Option = { id: string; label: string; /** A drawing above its words. */ drawing?: ReactNode };
export type ChoiceGroup = { value: string; options: readonly Option[]; onPick: (id: string) => void };
/** A drawing in a hue of its own with the kit (a player's), in the colour of the words around it on a focused line and
 *  without the theme. */
export function Tint({ hue, children }: { hue: string; children: ReactNode }) {
  return useSurface().theme ? <span className="surface-tint" style={{ display: 'inline-flex', color: hue }}>{children}</span> : <>{children}</>;
}

/** A few values shown side by side, each with its drawing (how many players, how the screen is shared), all in one shape.
 *  The one in place is marked, never as the focus is: by the kit's own way, or by Steam's check. */
export function Choices({ groups }: { groups: readonly ChoiceGroup[] }) {
  const { theme } = useSurface();
  return <Focusable flow-children="row" style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'stretch', gap: theme ? cxSpace('s') : 8 }}>
    {groups.flatMap((group, part) => group.options.map((option, index) => {
      const on = option.id === group.value, apart: CSSProperties = part && !index ? { marginLeft: 16 } : {};
      const words = <>{option.drawing}{theme || !on ? <span>{said(option.label)}</span> : <span><FaCheckCircle aria-hidden="true" /> {said(option.label)}</span>}</>;
      const column: CSSProperties = { display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 6 };
      const legend = cxLegend({ ok: on ? tr('Choisi', 'Chosen') : tr('Choisir', 'Choose') });
      if (!theme) return <D.DialogButton key={`${part}:${option.id}`} {...({ 'aria-pressed': on } as any)} {...legend} style={{ ...column, ...apart, width: 'auto', minWidth: 120, height: 'auto' }} onClick={() => group.onPick(option.id)}>{words}</D.DialogButton>;
      return <Focusable key={`${part}:${option.id}`} aria-pressed={on} className="cx-item" focusClassName="cx-focus-flat" noFocusRing onActivate={() => group.onPick(option.id)} {...legend}
        onGamepadFocus={(event: any) => cxShowRow(event?.currentTarget)}
        style={{ ...column, ...apart, minWidth: 128, minHeight: 48, padding: `${cxSpace('s')} ${cxSpace('l')}`, boxSizing: 'border-box', borderRadius: cx.radius, fontSize: cxFont('meta'), fontWeight: 600,
          background: cx.surface, color: cx.text, ...(on ? cxOn : {}) }}>{words}</Focusable>;
    }))}
  </Focusable>;
}

/** A line whose value changes with ◀ and ▶ (a player's controller), A and X doing something else with it. */
export function ValueRow({ label, icon, value, onStep, onPress, legend, secondary, onBack, backLegend }: { label: ReactNode; icon?: ReactNode; value: ReactNode; onStep: (way: 1 | -1) => void;
  onPress: () => void; legend: string; secondary?: { legend: string; run: () => void }; /** B, while the line waits for something. */ onBack?: () => void; backLegend?: string }) {
  const { theme } = useSurface();
  const pad = { onGamepadDirection: (event: any) => { const way = Number(event?.detail?.button); if (way !== CX_DIR_LEFT && way !== CX_DIR_RIGHT) return false; onStep(way === CX_DIR_RIGHT ? 1 : -1); return true; },
    onSecondaryButton: secondary?.run, onCancelButton: onBack ? (event: any) => { event?.stopPropagation?.(); onBack(); } : undefined, ...cxLegend({ ok: legend, x: secondary?.legend, cancel: backLegend }) };
  const held = <span style={{ display: 'inline-flex', alignItems: 'center', gap: 14, ...(theme ? { fontSize: cxFont('body'), fontWeight: 700 } : {}) }}><span aria-hidden="true">◀</span><span>{said(value)}</span><span aria-hidden="true">▶</span></span>;
  if (!theme) return <D.Field icon={icon} label={said(label)} focusable onActivate={onPress} {...(pad as any)}>{held}</D.Field>;
  return <CxRow icon={icon} label={said(label)} onActivate={onPress} legend={{ ok: legend }} props={pad}>{held}</CxRow>;
}

/** A field to type in. */
export function TextField(p: { value: string; label?: ReactNode; description?: ReactNode; spellCheck?: boolean; onChange: (event: any) => void }) {
  const { theme, page } = useSurface();
  const input = (label: any) => <D.TextField value={p.value} label={label} onChange={p.onChange} {...({ spellCheck: p.spellCheck } as any)} />;
  if (!page) return <D.TextField value={p.value} label={p.label as any} description={p.description as any} onChange={p.onChange} {...({ spellCheck: p.spellCheck } as any)} />;
  if (!theme) return <D.Field label={said(p.label)} description={said(p.description)} childrenContainerWidth="fixed">{input('')}</D.Field>;
  return <div data-cx-row="" className="surface-field" style={{ ...BLOCK, gap: cxSpace('s') }}>
    <span style={{ fontSize: cxFont('body'), fontWeight: 600, lineHeight: 1.3 }}>{said(p.label)}</span>
    {input('')}
    {p.description ? <span style={{ fontSize: cxFont('meta'), lineHeight: 1.4, opacity: .74 }}>{said(p.description)}</span> : null}
  </div>;
}

const BLOCK: CSSProperties = { display: 'flex', flexDirection: 'column', gap: cxSpace('xs'), padding: `${cxSpace('m')} ${cxSpace('l')}`, borderRadius: cx.radius, background: cx.surface, color: cx.text,
  minWidth: 0, fontSize: cxFont('meta'), lineHeight: 1.45 };
/** Lines to read. `stop`: they take the focus, so that the pad scrolls to them; A does nothing there. */
export function TextBlock({ children, stop, center }: { children: ReactNode; stop?: boolean; center?: boolean }) {
  const { theme, page } = useSurface();
  const middle: CSSProperties = center ? { alignItems: 'center', textAlign: 'center' } : {};
  if (!page) return <Words>{children}</Words>;
  if (!theme) return <D.Field label={<div style={{ display: 'flex', flexDirection: 'column', width: '100%', ...middle }}>{children}</div>} focusable={!!stop} highlightOnFocus={!!stop} {...(stop ? cxLegend({ ok: '' }) : {})} />;
  if (!stop) return <div data-cx-row="" style={{ ...BLOCK, ...middle }}>{children}</div>;
  return <Focusable data-cx-row="" className="cx-item" focusClassName="cx-focus-flat" noFocusRing onActivate={() => undefined} {...cxLegend({ ok: '' })}
    onGamepadFocus={(event: any) => cxShowRow(event?.currentTarget)} style={{ ...BLOCK, ...middle }}>{children}</Focusable>;
}

const TONES: Record<CxTone, ComponentType | null> = { ok: FaCheckCircle, warn: FaExclamationTriangle, error: FaTimes, busy: FaClock, info: null };
/** One sentence of state: its icon, and in the kit its colour. */
export function StateLine({ tone = 'info', children }: { tone?: CxTone; children: ReactNode }) {
  const { theme, page } = useSurface(), Icon = TONES[tone];
  if (!page) return <Words><span role={tone === 'error' ? 'alert' : 'status'}>{children}</span></Words>;
  if (!theme) return <D.Field icon={Icon ? <Icon /> : undefined} label={<span role={tone === 'error' ? 'alert' : 'status'}>{said(children)}</span>} />;
  return <div data-cx-row="" style={{ ...BLOCK, fontSize: cxFont('body') }}><CxStatus tone={tone} label={said(children)} /></div>;
}
/** What the last press did. In the kit it stays in sight above the rows; Steam's page has no ground of ours to lay it on. */
export function LastPress({ error, children }: { error?: boolean; children: ReactNode }) {
  const line = <StateLine tone={error ? 'error' : 'info'}>{children}</StateLine>;
  return useSurface().theme ? <div style={{ position: 'sticky', top: 0, zIndex: 2, borderRadius: cx.radius, background: cx.raised }}>{line}</div> : line;
}

// ---- a person ------------------------------------------------------------------------------------------------------------

export type PersonState = 'join' | 'game' | 'online' | 'away' | 'offline' | 'blocked';
const DOT: Record<PersonState, string> = { join: cx.place, game: cx.ok, online: cx.place, away: cx.dim, offline: cx.dim, blocked: cx.error };
const AVATAR: CSSProperties = { position: 'relative', width: 44, height: 44, flex: '0 0 44px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
  background: cx.raised, color: cx.text, fontSize: 20, fontWeight: 700 };
/** A person's line: an initial (or an icon) for the avatar, the name, what they do, the game's picture. Without `onClick`,
 *  a header that takes no focus. The state is always in the words; the kit adds its dot and its colour. */
export function PersonRow({ name, line, state, image, icon, legend, onClick, secondary, onFocus, className }: { name: ReactNode; line?: ReactNode; state?: PersonState; image?: string; icon?: ReactNode;
  legend?: string; onClick?: () => void; secondary?: { legend?: string; run: () => void }; onFocus?: (focused: boolean) => void; className?: string }) {
  const { theme } = useSurface();
  const picture = image ? <Picture src={image} /> : null;
  const pad = onClick ? { onSecondaryButton: secondary?.run, onGamepadBlur: () => onFocus?.(false), ...cxLegend({ ok: legend, x: secondary?.legend }) } : {};
  const focus = (event: any) => { if (theme) cxShowRow(event?.currentTarget); onFocus?.(true); };
  if (!theme) return <D.Field className={className} icon={icon || <FaUser />} label={name} description={line} focusable={!!onClick} highlightOnFocus={!!onClick} onActivate={onClick} onGamepadFocus={onClick ? focus : undefined} {...pad}>{picture}</D.Field>;
  const coloured = state === 'game' || state === 'join';
  const body = <>
    <div aria-hidden="true" style={AVATAR}>{icon || (String(name).trim()[0] || '?').toUpperCase()}
      {state ? <span style={{ position: 'absolute', right: -2, bottom: -2, width: 14, height: 14, borderRadius: '50%', boxSizing: 'border-box', background: DOT[state], border: `2px solid ${cx.ink}` }} /> : null}</div>
    <div style={{ flex: '1 1 auto', minWidth: 0, display: 'flex', flexDirection: 'column', gap: cxSpace('xs') }}>
      <div style={{ fontSize: cxFont('body'), fontWeight: 600, lineHeight: 1.3 }}>{name}</div>
      {line ? <div className="surface-person-line" style={{ fontSize: cxFont('meta'), lineHeight: 1.3, ...(coloured && state ? { color: DOT[state] } : { opacity: .74 }), overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{line}</div> : null}
    </div>{picture}</>;
  const box: CSSProperties = { display: 'flex', alignItems: 'center', gap: cxSpace('l'), padding: `${cxSpace('s')} ${cxSpace('l')}`, minHeight: 64, boxSizing: 'border-box', color: cx.text };
  if (!onClick) return <div className={className} style={{ ...box, borderBottom: `1px solid ${cx.line}`, paddingBottom: cxSpace('l') }}>{body}</div>;
  return <Focusable className={`cx-item ${className || ''}`} focusClassName="cx-focus-row" noFocusRing onActivate={onClick} onGamepadFocus={focus} {...pad}
    style={{ ...box, borderRadius: cx.radius, background: cx.surface }}>{body}</Focusable>;
}

/** A QR code keeps its white ground and its margin both ways: a phone does not read it otherwise. */
export function QrPicture({ src, alt, size }: { src: string; alt: string; size: number }) {
  return <img src={src} alt={alt} style={{ width: size, height: size, padding: 8, background: cx.paper, ...(useSurface().theme ? { borderRadius: cx.radiusSm } : {}) }} />;
}

/** What the kit has no piece for: the field to type in (its focus is the ring of an object) and the words of a press that
 *  removes something. */
const SURFACE_CSS = `[data-surface="console"] .surface-field input { background: ${cx.ink} !important; color: ${cx.text} !important; border: 1px solid ${cx.line} !important;
  border-radius: ${cx.radiusSm} !important; padding: 10px 16px !important; font-size: ${cxFont('body')} !important; text-align: left !important; }
[data-surface="console"] .surface-field input:focus, [data-surface="console"] .surface-field input.gpfocus, [data-surface="console"] .surface-field .gpfocus input { box-shadow: ${cx.ring} !important; }
[data-surface="console"] .surface-danger { color: ${cx.error}; }
[data-surface="console"] .cx-focus-row .surface-danger, [data-surface="console"] .cx-focus-row .surface-tint, [data-surface="console"] .cx-focus-row .surface-person-line { color: inherit !important; }
`;
