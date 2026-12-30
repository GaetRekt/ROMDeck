// Titles a player says, and one tile per game (design review, 20/12/2026). Pure, tested under Node.
//
// romTitle is NovaHome's rule (src/storeMerge.ts, MIT), kept identical so that the merged store and these pages give the
// same name: what is between brackets (« [Add by …] », « [!] », « [T+Fre] ») and between parentheses (« (USA, Europe) »,
// « (Rev 1) », « (Wii and Wii U Virtual Console) ») goes, a final version (« v1.1 ») goes, and No-Intro's « Legend of Zelda,
// The » is put back in order. A title that would be empty keeps its name. The raw name stays under « Détails techniques ».

export function romTitle(title: string): string {
  const raw = String(title || '').replace(/\s+/g, ' ').trim();
  let t = raw.replace(/\[[^\]]*\]/g, ' ').replace(/\([^()]*\)/g, ' ').replace(/[\[\]()]/g, ' ');
  t = t.replace(/\s+[-–—]?\s*v\d+(?:\.\d+)*[a-z]?\s*$/i, '').replace(/\s+/g, ' ').trim().replace(/[\s,:;–—-]+$/, '').trim();
  const m = /^(.+?),\s*(The|A|An|Le|La|Les|L')\b\s*(.*)$/i.exec(t);
  if (m) t = `${m[2]} ${m[1]}${m[3] ? ` ${m[3]}` : ''}`.replace(/\s+/g, ' ').trim();
  return t.length >= 2 ? t : raw;
}

/** A disc's number in a title, 0 when it names none: « (Disc 2) », « (Disc 1 of 3) », « (Disc #2) », and the bare forms at
 *  the end of a title (24/12/2026: « Resident Evil 4 - Disc #1 » and « … Disc #2 » were two tiles): « - Disc #1 »,
 *  « Disc 2 », « CD1 », « Disk 2/3 ». Same rule as the backend's discs.DISC_TAG. */
const DISC_MARK = /\s*\((?:Disc|Disk|CD)\s*#?\s*(\d{1,2})(?:\s*(?:of|\/)\s*\d{1,2})?\)|\s*[-–—:,]?\s*\b(?:Disc|Disk|CD)\s*#?\s*(\d{1,2})(?:\s*(?:of|\/)\s*\d{1,2})?(?=\s*(?:[\[(]|$))/i;
export function discNumber(title: unknown): number {
  const match = DISC_MARK.exec(String(title || ''));
  return match ? Number(match[1] || match[2]) : 0;
}

/** romTitle without a disc's number (one game, whatever its disc), and a file's slug (« chroma-circuit », « super_game »)
 *  written as words (« Chroma Circuit »). */
export function readableTitle(title: string): string {
  const named = romTitle(title), bare = named.replace(new RegExp(DISC_MARK.source, 'ig'), ' ').replace(/\s+/g, ' ').trim().replace(/[\s,:;–—-]+$/, '').trim();
  const clean = bare.length >= 2 ? bare : named;
  if (/^[a-z0-9]+(?:[-_][a-z0-9]+)+$/.test(clean)) {
    return clean.split(/[-_]+/).map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
  }
  return clean;
}

/** The key that makes two dumps the same game: its console and its readable title, case and accents aside. */
export function variantKey(system: unknown, title: unknown): string {
  const name = readableTitle(String(title || '')).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
    .replace(/[’'`]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  return `${String(system || '').toLowerCase()}:${name}`;
}

type Variantable = { id: string; system?: string | null; title: string };

/** One tile per game and console, in the order the list gives them: the first entry of each game stands for it and carries
 *  every dump of that game in `variants` (itself first); a game on several discs is one tile too. The choice of a variant is made on the sheet, never on the tile. */
export function groupVariants<T extends Variantable>(items: readonly T[]): (T & { variants: T[] })[] {
  const groups = new Map<string, T[]>();
  for (const item of items) {
    if (!item || !item.id) continue;
    const key = variantKey(item.system, item.title);
    const list = groups.get(key);
    if (list) list.push(item); else groups.set(key, [item]);
  }
  // The discs of one game: disc 1 stands for it and the discs follow in order (sort is stable: the rest keep theirs).
  return [...groups.values()].map((list) => {
    const ordered = list.some((item) => discNumber(item.title)) ? [...list].sort((a, b) => (discNumber(a.title) || 99) - (discNumber(b.title) || 99)) : list;
    return { ...ordered[0], variants: ordered };
  });
}

/** What tells a dump from the others of its game, for its button on the sheet: its tags (regions, revision, translation…),
 *  else its regions. A tag naming who made a hack (« Add by … », « by … », « hack by … ») is said « hack », never the name. */
export function variantLabel(entry: { title: string; raw_title?: string; source_title?: string; regions?: string[]; title_tags?: string[] }): string {
  const raw = String(entry.raw_title || entry.source_title || entry.title || '');
  const tags: string[] = [];
  for (const match of raw.matchAll(/[\[(]([^\[\]()]+)[\])]/g)) {
    let tag = match[1].replace(/\s+/g, ' ').trim();
    if (/\b(?:by|par)\b/i.test(tag)) tag = 'hack';
    if (tag === '!') continue;
    if (tag && !tags.includes(tag)) tags.push(tag);
  }
  for (const tag of entry.title_tags || []) if (tag && !tags.includes(tag)) tags.push(tag);
  if (!tags.length && entry.regions?.length) tags.push(entry.regions.join(', '));
  return tags.slice(0, 4).join(' · ');
}
