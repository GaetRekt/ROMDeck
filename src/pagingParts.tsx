import { Focusable } from '@decky/ui';
import { useEffect, useState } from 'react';
import { Action } from './uiControls';
import { t, tn } from './i18n';
import { libraryPaging } from './paging';
import { LIBRARY_PAGE_SIZE } from './pageParts';

// Moved out of page.tsx (26/11/2026), which keeps under its size guard (tests/test_full_pass_lot7.py).

/** The library's count, kept with the filters it was made for: a count for other filters is not a total (src/paging.ts).
 *  A game removed from the last page sends the library back to the last page that still has games. */
export function useLibraryCount(key: string, active: boolean, offset: number, shown: number, setOffset: (offset: number) => void) {
  const [counted, setCounted] = useState<{ key: string; total: number } | null>(null);
  const now = counted?.key === key ? counted.total : null;
  const back = active ? libraryPaging(LIBRARY_PAGE_SIZE, offset, shown, now).back : null;
  useEffect(() => { if (back !== null && back !== offset) setOffset(back); }, [back]);
  return { counted: now, record: (countKey: string, total: number) => setCounted({ key: countKey, total }) };
}

/** Précédent · Page x / y · Suivant, for the library (counted or estimated total) as for the Store. */
export function PagingBar({ store, offset, shown, storeTotal, libraryTotal, counted, setOffset }: { store: boolean; offset: number; shown: number; storeTotal: number; libraryTotal: number; counted: number | null; setOffset: (offset: number) => void }) {
  const size = store ? 24 : LIBRARY_PAGE_SIZE;
  const total = store ? storeTotal : libraryPaging(size, offset, shown, counted).total;
  const pages = Math.max(1, Math.ceil(total / size));
  // Lot 15 (test machine, 19/11/2026): with nothing to page through, the bar only held two
  // greyed buttons, and « down » from the last control stopped on them.
  if (total === 0 && offset === 0) return null;
  // test console visual pass, 12/12/2026: 9 games showed two greyed buttons under Steam's legend; the toolbar above the
  // grid already says how many games there are.
  if (pages === 1 && offset === 0) return null;
  // Audit R-08: page x / y and the total, for the library as for the Store.
  return <Focusable className="romdeck-actions romdeck-pagination" flow-children="row"><Action className="romdeck-page-prev" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - size))}>{t('Précédent')}</Action>
    <span>{t('Page {a} / {b}', { a: Math.floor(offset / size) + 1, b: pages })}{store ? tn(storeTotal, ' · {n} résultat', ' · {n} résultats') : tn(libraryTotal, ' · {n} jeu', ' · {n} jeux')}</span>
    <Action className="romdeck-page-next" disabled={offset + size >= total} onClick={() => setOffset(offset + size)}>{t('Suivant')}</Action></Focusable>;
}

// Shorter titles fit the card's two lines.
const FOCUS_TITLE_FROM = 30;
/** Cross-review 25/11/2026: two editions that differ only at the end looked alike once cut. The selected card shows its
 *  whole title over its cover; the grid does not move (aria-hidden: the card's button already names it). */
export function FocusTitle({ text }: { text: string }) {
  return text.length > FOCUS_TITLE_FROM ? <div className="romdeck-focus-title" aria-hidden="true">{text}</div> : null;
}
