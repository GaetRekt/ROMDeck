/** Console review, 12/12/2026, point 13 (NEW-11): Discover opened like an archive index — « !Clik! (Proto 1) », then 3DO,
 *  Nintendo 3DS, Luxor ABC 800 and Acorn Atom. It now opens on the well-known consoles, in this order, and on the titles
 *  with the most versions in the catalogue (the known games; a prototype has one). The rest follows, alphabetically. */
export const KNOWN_CONSOLES = ['nes', 'snes', 'n64', 'gc', 'wii', 'switch', 'gb', 'gbc', 'gba', 'nds', '3ds',
  'genesis', 'sms', 'gamegear', 'segacd', 'saturn', 'dreamcast', 'psx', 'ps2', 'psp', 'psvita', 'pcengine', 'neogeo',
  'arcade', 'mame', 'fbneo', 'atari2600', 'wiiu', 'ps3', 'xbox'];

export function orderStoreFacets<T extends { id: string; label: string }>(items: T[]): T[] {
  const rank = new Map(KNOWN_CONSOLES.map((id, index) => [id, index] as [string, number]));
  return [...items].sort((a, b) => {
    const left = rank.get(a.id), right = rank.get(b.id);
    if (left !== undefined || right !== undefined) return (left ?? 1e6) - (right ?? 1e6);
    return a.label.localeCompare(b.label);
  });
}

/** Discover's ordering when the player never chose one: the most versions first. */
export const DISCOVER_DEFAULT_SORT = 'variants' as const;
