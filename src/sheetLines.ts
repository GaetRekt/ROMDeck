// Lines of a catalogue sheet (store review of 24/12/2026, a French console): what a player reads on the sheet's main
// lines, and what goes to its folded « Détails techniques » (the dump's own name, the IGDB reference, revisions, sources).
// Pure, tested under Node.
import { t, tn } from './i18n';
import { discNumber, readableTitle, variantLabel } from './romTitle';
import { sourceName } from './storeCards';
import { isRevisionTag } from './gameKinds';

type VariantLike = { title: string; raw_title?: string; source_title?: string; regions?: string[]; title_tags?: string[] };
type ReleaseLike = { label?: string; version?: string; source_label?: string; source_id?: string; edition_tags?: string[] };

export function discAwareLabel(variant: VariantLike, revisions = true): string {
  const number = discNumber(variant.raw_title || variant.title) || discNumber(variant.title);
  const tags = variantLabel(variant).split(' · ').filter((tag) => tag && !discNumber(`(${tag})`) && (revisions || !isRevisionTag(tag)));
  return [number ? t('Disque {n}', { n: number }) : '', ...tags].filter(Boolean).join(' · ');
}

/** Store review of 24/12/2026: « Rev 1.10 » is technical. The buttons of a game's dumps leave a revision out, unless two
 *  of them would then read the same; the revision is then the only thing that tells them apart. */
export function variantButtonLabels(variants: VariantLike[]): string[] {
  const plain = variants.map((variant) => discAwareLabel(variant, false));
  return variants.map((variant, index) => (plain[index] && plain.indexOf(plain[index]) === plain.lastIndexOf(plain[index]) ? plain[index] : discAwareLabel(variant)));
}

/** Whether the catalogue has answered for this sheet. Before that, or when the read failed, how many versions the game has
 *  is not known: an empty list is not « 0 version », nor « no installable version ». */
export function releasesKnown(detail: { error?: string } | null): boolean {
  return !!detail && !detail.error;
}

/** « 3 versions répertoriées », '' while nothing is known yet. */
export function releasesHeading(detail: { error?: string } | null, count: number): string {
  return count || releasesKnown(detail) ? tn(count, '{n} version répertoriée', '{n} versions répertoriées') : '';
}

/** The lines of a sheet's « Détails techniques »: the dump's own name, the IGDB reference, the revision, where the
 *  description comes from, and each version's source and revision. */
export function catalogTechnical(entry: { title: string; raw_title?: string; title_tags?: string[] } | null,
  detail: { description?: string | null; metadata?: { igdb_id?: string; description_credit?: { provider?: string; url?: string; license?: string } } } | null,
  releases: ReleaseLike[]): string[] {
  if (!entry) return [];
  const lines: string[] = [];
  if ((entry.raw_title || '') !== readableTitle(entry.title)) lines.push(t('Nom d’origine : {name}', { name: entry.raw_title || entry.title }));
  const igdb = detail?.metadata?.igdb_id;
  if (igdb) lines.push(t('Référence IGDB : {id}', { id: igdb }));
  const revisions = (entry.title_tags || []).filter(isRevisionTag);
  if (revisions.length) lines.push(t('Révision : {rev}', { rev: revisions.join(', ') }));
  const credit = detail?.description ? detail?.metadata?.description_credit : undefined;
  if (credit?.provider) lines.push(t('Description : {source}', { source: [credit.provider === 'wikipedia' ? t('Wikipédia') : credit.provider, credit.license, credit.url].filter(Boolean).join(' · ') }));
  for (const release of releases.slice(0, 24)) lines.push(releaseTechnical(release));
  return lines;
}

/** The technical lines of a release: its revision and where it comes from (store review of 24/12/2026). */
export function releaseTechnical(release: ReleaseLike): string {
  const revisions = [release.version, ...(release.edition_tags || [])].filter((tag): tag is string => !!tag && isRevisionTag(tag));
  const source = sourceName(release.source_label || release.source_id);
  return [release.label || t('Jeu de base'), source ? t('source : {name}', { name: source }) : t('source non déclarée'),
    ...Array.from(new Set(revisions)).map((rev) => t('révision : {rev}', { rev }))].join(' · ');
}

/** Field report of 30/12/2026, point 9: an empty catalogue page said « Aucun jeu de ce titre » while it was still loading
 *  (about 15 s) and when GameSourceHub did not answer. What an empty page says first; '' leaves the usual messages. */
export function storeEmptyState(state: { configured: boolean; loading: boolean; failed: boolean }): '' | 'loading' | 'unavailable' {
  if (!state.configured) return '';
  if (state.loading) return 'loading';
  return state.failed ? 'unavailable' : '';
}

/** Field report of 30/12/2026, point 10: a blocked version listed up to 11 « Bloqué · … » lines for one cause. Identical
 *  reasons are shown once, in their first order, with how many times they came. */
export function groupedReasons(items: readonly string[]): { text: string; count: number }[] {
  const out: { text: string; count: number }[] = [];
  for (const raw of items || []) {
    const text = String(raw || '').trim();
    if (!text) continue;
    const found = out.find((item) => item.text === text);
    if (found) found.count += 1; else out.push({ text, count: 1 });
  }
  return out;
}

/** Field report of 30/12/2026, point 10: a version whose chosen source is blocked tries the next ones by itself. The
 *  sources to try, the chosen one first, each once, at most ``limit``. */
export function sourcesToTry(chosen: string, sources: readonly { id: string }[] | undefined, limit = 4): string[] {
  const ids = [chosen, ...(sources || []).map((item) => item.id)].filter((id) => typeof id === 'string');
  return Array.from(new Set(ids)).slice(0, Math.max(1, limit));
}
