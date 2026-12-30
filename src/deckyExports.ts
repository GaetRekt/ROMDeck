import { ButtonItem, Focusable, getGamepadNavigationTrees, Navigation, PanelSection, PanelSectionRow, staticClasses, TextField, ToggleField,
  afterPatch, appDetailsClasses, basicAppDetailsSectionStylerClasses, createReactTreePatcher, DialogButton, findInReactTree, playSectionClasses, QuickAccessTab, useQuickAccessVisible, GamepadButton, ModalRoot, showModal } from '@decky/ui';
import { openFilePicker } from '@decky/api';

// @decky/ui finds most of these inside Steam's own modules at run time: a Steam update can
// rename one and leave it undefined (audit C-06, 18/11/2026). GameDeck watches its exports
// the same way. tests/test_controller_frontend.py checks that every @decky/ui name used in
// src/ is listed here.
const EXPORTS: Record<string, unknown> = {
  ButtonItem, Focusable, getGamepadNavigationTrees, Navigation, PanelSection, PanelSectionRow,
  staticClasses, TextField, ToggleField, openFilePicker,
  afterPatch, appDetailsClasses, basicAppDetailsSectionStylerClasses, createReactTreePatcher, DialogButton, findInReactTree, playSectionClasses,
  QuickAccessTab, useQuickAccessVisible, GamepadButton, ModalRoot, showModal,
};

export function missingDeckyExports(): string[] {
  return Object.entries(EXPORTS).filter(([, value]) => value === undefined || value === null).map(([name]) => name);
}

// Steam client of 16/12/2026 (ES modules, rolldown bundle; Decky Loader 4.0.0 and @decky/ui 5): the CSS modules lost their
// readable names and @decky/ui reads its class maps from a table keyed by Steam's build, so a map, or one of its names, can
// be missing or empty on one client and present on the other. The helpers below take the value @decky/ui gives (old path,
// first) and fall back to a neutral result when the lookup found nothing: never a throw, never a selector such as « . »
// or « .undefined ».

/** A Steam class name from one of @decky/ui's class maps, or '' when the map or the name is missing. */
export function deckyClass(map: unknown, name: string): string {
  try {
    const value = map && typeof map === 'object' ? (map as Record<string, unknown>)[name] : undefined;
    return typeof value === 'string' && value.trim() ? value.trim() : '';
  } catch { return ''; }
}

/** A CSS selector for that class, or null when there is none (``querySelector('.')`` throws a SyntaxError). */
export function classSelector(map: unknown, name: string): string | null {
  const value = deckyClass(map, name);
  if (!value || /\s/.test(value)) return null;
  const escape = (globalThis as any).CSS?.escape;
  return '.' + (typeof escape === 'function' ? escape(value) : value.replace(/[^\w-]/g, (c) => `\\${c}`));
}

function navigation(): any {
  try { return Navigation as any; } catch { return undefined; }
}

/** ``Navigation.<method>(...args)`` when @decky/ui found it; false otherwise, or when Steam threw. */
export function callNavigation(method: 'Navigate' | 'NavigateBack' | 'CloseSideMenus' | 'OpenQuickAccessMenu', ...args: unknown[]): boolean {
  const target = navigation(), fn = target?.[method];
  if (typeof fn !== 'function') { console.warn(`[ROMDeck] Navigation.${method} not found`); return false; }
  try { fn.apply(target, args); return true; } catch (error) { console.warn(`[ROMDeck] Navigation.${method}`, error); return false; }
}

/** A value of @decky/ui's GamepadButton enum, or undefined when the enum (or the name) is missing. */
export function gamepadButton(name: string): number | undefined {
  try {
    const value = (GamepadButton as any)?.[name];
    return typeof value === 'number' ? value : undefined;
  } catch { return undefined; }
}

/** True when the functions Steam's game-page patch needs were all found. */
export function reactPatchAvailable(): boolean {
  return [afterPatch, createReactTreePatcher, findInReactTree].every((fn) => typeof fn === 'function');
}
