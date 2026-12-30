import type { GamepadButton } from '@decky/ui';
import { gamepadButton } from './deckyExports';
import { t } from './i18n';
export { shortSystemName } from './consoleBox';
export { callNavigation } from './deckyExports';

/** Console review, 12/12/2026, point 6 (NAV-10) and charter template P3-06: the page's extra buttons, said by Steam's own
 *  legend (named for the controller in use: L1/R1 or LB/RB) instead of a help line written in the page. B stays Steam's
 *  own « Back », A its « Select ». Y (Steam's OPTIONS) only when there are Discover filters to reset; LT/RT only on a list. */
export function romdeckLegend({ detail, resetFilters, probing = false }: { detail: boolean; resetFilters: boolean; probing?: boolean }): Partial<Record<GamepadButton, string>> {
  // Steam of 16/12/2026: a button whose value @decky/ui does not give is left out of the legend (never an « undefined » key).
  const legend: Partial<Record<GamepadButton, string>> = {};
  const add = (name: string, label: string) => { const button = gamepadButton(name); if (button !== undefined) legend[button as GamepadButton] = label; };
  // Charter review of 26/12/2026: one word on LB and RB, the same on both, so Steam draws the two buttons together
  // (« Rubriques » / « Sections », the theme kit's CX_RUBRIC_LEGEND 4.3.0, not vendored here).
  add('BUMPER_LEFT', t('Rubriques'));
  add('BUMPER_RIGHT', t('Rubriques'));
  if (!detail) {
    add('TRIGGER_LEFT', t('Page précédente'));
    add('TRIGGER_RIGHT', t('Page suivante'));
  }
  if (resetFilters) add('OPTIONS', t('Réinitialiser les filtres'));
  // Design review: while each player presses A to be identified, B cancels; the legend says it, not the help text.
  if (probing) add('CANCEL', t('Annuler'));
  return legend;
}
