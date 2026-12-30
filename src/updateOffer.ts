// The plugin-update notification (console design review of 21/12/2026): the place
// « Consoles » as its title, never the product; the text names the version and where to install it; never sent for a
// version that is not strictly newer than the installed one. Pure (no Decky import): tested under Node.

/** Stable: the console groups repeated offers under one line. */
export const UPDATE_NOTE_KEY = 'romdeck-plugin-update';

type Parsed = { core: [number, number, number]; pre: string[] };

/** « 0.10.0-alpha.467 », « v0.10.0 » → core and pre-release identifiers; null when it is not a version. */
export function parseVersion(value: unknown): Parsed | null {
  const match = /^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$/.exec(String(value ?? '').trim());
  if (!match) return null;
  const pre = match[4] ? match[4].split('.') : [];
  if (pre.some((part) => part === '')) return null;
  return { core: [Number(match[1]), Number(match[2]), Number(match[3])], pre };
}

/** Semantic-versioning precedence: <0, 0 or >0; null when either side is not a version. */
export function compareVersions(left: unknown, right: unknown): number | null {
  const a = parseVersion(left), b = parseVersion(right);
  if (!a || !b) return null;
  for (let index = 0; index < 3; index++) if (a.core[index] !== b.core[index]) return a.core[index] < b.core[index] ? -1 : 1;
  // A release comes after its pre-releases.
  if (!a.pre.length || !b.pre.length) return a.pre.length === b.pre.length ? 0 : a.pre.length ? -1 : 1;
  for (let index = 0; index < Math.max(a.pre.length, b.pre.length); index++) {
    const x = a.pre[index], y = b.pre[index];
    if (x === undefined) return -1;
    if (y === undefined) return 1;
    if (x === y) continue;
    const xNumber = /^\d+$/.test(x), yNumber = /^\d+$/.test(y);
    if (xNumber && yNumber) return Number(x) < Number(y) ? -1 : 1;
    if (xNumber !== yNumber) return xNumber ? -1 : 1;   // numeric identifiers come first
    return x < y ? -1 : 1;
  }
  return 0;
}

/** True only when the offered version is strictly newer than the installed one (an unreadable version is never offered). */
export function isNewerVersion(offered: unknown, installed: unknown): boolean {
  const order = compareVersions(offered, installed);
  return order !== null && order > 0;
}

/** Title and text of the notification, through the page's translator (t). */
export function updateNote(version: string, tr: (french: string, vars?: Record<string, unknown>) => string) {
  return { title: tr('Consoles'), body: tr('Version {version} disponible : Paramètres › Mises à jour', { version }), key: UPDATE_NOTE_KEY };
}
