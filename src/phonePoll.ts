/** Ask `step` every `ms` until it answers false or the returned stop is called.
 *
 *  25/12/2026: the phone entry's poll (network name, debrid key) kept its timer in a ref that the page's cleanup
 *  cleared; a close that came while a status request was under way was undone by that request, which planned the
 *  next one. Once stopped, nothing is planned again, whatever an answer in flight says. */
export function pollEvery(step: () => Promise<boolean>, ms: number,
  schedule: (run: () => void, ms: number) => unknown = (run, delay) => setTimeout(run, delay),
  cancel: (handle: unknown) => void = handle => clearTimeout(handle as ReturnType<typeof setTimeout>)): () => void {
  let live = true, timer: unknown = null;
  const run = async () => {
    timer = null;
    if (!live) return;
    let again = true;
    try { again = await step(); } catch { /* the next tick retries */ }
    if (live && again) timer = schedule(() => void run(), ms);
  };
  timer = schedule(() => void run(), ms);
  return () => { live = false; if (timer !== null) cancel(timer); timer = null; };
}
