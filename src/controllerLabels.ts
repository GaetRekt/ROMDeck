// Controller sheet helpers (field reports of 30/12/2026), pure and tested under Node.

/** Two pads of the same model read the same (« Xbox 360 Controller » twice): each name that occurs more than once gets
 *  the pad's place in Steam's list, the « index Steam/SDL » shown under it (« Xbox 360 Controller · 2 »). */
export function distinctControllerNames(names: string[]): string[] {
  const counts = new Map<string, number>();
  for (const name of names) counts.set(name, (counts.get(name) || 0) + 1);
  return names.map((name, index) => ((counts.get(name) || 0) > 1 ? `${name} · ${index + 1}` : name));
}

const ACTIONABLE_BUTTON = 'button:not(:disabled):not([aria-disabled="true"]),[role="button"]:not([aria-disabled="true"])';

/** First focus of the « Configurer les joueurs » sheet: the launch button when it can be pressed (the first button was
 *  « − », and A then removed a player), else the sheet's first usable control. */
export function initialSetupFocus(root: ParentNode | null | undefined): HTMLElement | null {
  if (!root) return null;
  const launch = root.querySelector<HTMLElement>('.romdeck-launch-go');
  if (launch && !(launch as HTMLButtonElement).disabled && launch.getAttribute('aria-disabled') !== 'true'
      && !launch.classList?.contains('romdeck-action-disabled')) return launch;
  return root.querySelector<HTMLElement>(ACTIONABLE_BUTTON);
}
