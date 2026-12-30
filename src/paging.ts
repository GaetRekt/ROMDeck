/**
 * Library paging (cross-review of 25/11/2026, alpha.387): with exactly 24 games and the count known, the bar said
 * « Page 1 / 2 » and « Suivant » led to an empty « Page 2 / 1 ». The estimate (one more page whenever this one is full)
 * is kept only while the count for the current filters is pending or failed.
 * `counted`: the total counted for the current filters, null otherwise.
 */
export function libraryPaging(size: number, offset: number, shown: number, counted: number | null) {
  const total = counted !== null ? counted : offset + shown + (shown >= size ? 1 : 0);
  const pages = Math.max(1, Math.ceil(total / size));
  const page = Math.floor(offset / size) + 1;
  const hasNext = offset + size < total;
  // A game removed from the last page left it empty: back to the last page that still has games.
  const back = counted !== null && offset > 0 && offset >= counted ? (pages - 1) * size : null;
  return { total, pages, page, hasNext, back };
}
