export type StickRange = { min: number[]; max: number[] };

/** Widens a player's stick range with the axes just read. A stick held still widens nothing: the same state object is
 *  returned, so React does not draw the page again at every frame. */
export function widenCalibration(previous: Record<number, StickRange>, player: number, axes: number[]): Record<number, StickRange> {
  const known = previous[player], current = known || { min: [...axes], max: [...axes] };
  const min = axes.map((value, index) => Math.min(current.min[index] ?? value, value));
  const max = axes.map((value, index) => Math.max(current.max[index] ?? value, value));
  if (known && known.min.length === min.length && known.max.length === max.length
    && min.every((value, index) => value === known.min[index]) && max.every((value, index) => value === known.max[index])) return previous;
  return { ...previous, [player]: { min, max } };
}
