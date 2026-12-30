/** Field report of 30/12/2026, 14:25 (Tobu Tobu Girl, Game Boy, two sources): the automatic loop of the catalogue sheet
 *  stops when a source answers « choose a file »; the file chosen then failed in 2 s and nothing else was tried for
 *  36 s, while the other source was ready in 3 s. After a chosen file fails, the other files of that source are tried,
 *  then the next sources (their single file, or each of their files), as the automatic loop does; each attempt is said.
 *  Pure: the preview call and the progress line are given by the sheet. */

export type FallbackCandidate = { artifact_id: string; source?: string; filename?: string };
export type FallbackPreview = { allowed?: boolean; selection_required?: boolean; candidates?: FallbackCandidate[] };

export const FALLBACK_MAX_ATTEMPTS = 8;
export const FALLBACK_FILES_PER_SOURCE = 3;

export function candidateLabel(candidate: FallbackCandidate | undefined, fallback = ''): string {
  if (!candidate) return fallback;
  const name = String(candidate.filename || '').trim();
  const source = String(candidate.source || '').trim();
  return [source, name].filter(Boolean).join(' · ') || fallback || String(candidate.artifact_id || '').slice(0, 8);
}

export async function acquisitionFallback<T extends FallbackPreview>(options: {
  /** artifact ids already tried (the chosen file) */
  tried: string[];
  /** the files the current source proposed */
  candidates: FallbackCandidate[] | undefined;
  currentSource: string;
  /** every source in the order the automatic loop uses (sourcesToTry) */
  sources: string[];
  preview: (artifactId: string, source: string) => Promise<T>;
  progress: (text: string) => void;
  sourceLabel: (id: string) => string;
  /** French template with {a} (what is tried) and {n}/{m} (attempt, maximum); translated by the caller */
  attemptText: (what: string, attempt: number) => string;
  maxAttempts?: number;
}): Promise<{ value: T | null; source: string; label: string; failures: string[] }> {
  const max = Math.max(1, options.maxAttempts ?? FALLBACK_MAX_ATTEMPTS);
  const done = new Set(options.tried.filter(Boolean));
  const failures: string[] = [];
  let attempts = 0;
  const attempt = async (artifact: string, source: string, label: string): Promise<T | null> => {
    if (attempts >= max) return null;
    attempts += 1;
    options.progress(options.attemptText(label, attempts));
    try {
      const value = await options.preview(artifact, source);
      if (value?.allowed) return value;
      if (!artifact && value?.selection_required) return value;
      failures.push(label);
      return null;
    } catch {
      failures.push(label);
      return null;
    }
  };
  // 1. the other files of the current source
  for (const candidate of (options.candidates || []).filter(item => item && item.artifact_id && !done.has(item.artifact_id))) {
    done.add(candidate.artifact_id);
    const label = candidateLabel(candidate, options.sourceLabel(options.currentSource));
    const value = await attempt(candidate.artifact_id, options.currentSource, label);
    if (value?.allowed) return { value, source: options.currentSource, label, failures };
  }
  // 2. the next sources: their own file, or each of the files they propose
  for (const source of options.sources.filter(item => item !== options.currentSource)) {
    if (attempts >= max) break;
    const sourceText = options.sourceLabel(source);
    const first = await attempt('', source, sourceText);
    if (first?.allowed) return { value: first, source, label: sourceText, failures };
    if (!first?.selection_required) continue;
    const files = (first.candidates || []).filter(item => item && item.artifact_id && !done.has(item.artifact_id)).slice(0, FALLBACK_FILES_PER_SOURCE);
    if (!files.length) failures.push(sourceText);
    for (const candidate of files) {
      done.add(candidate.artifact_id);
      const label = candidateLabel(candidate, sourceText);
      const value = await attempt(candidate.artifact_id, source, label);
      if (value?.allowed) return { value, source, label, failures };
    }
  }
  return { value: null, source: options.currentSource, label: '', failures };
}
