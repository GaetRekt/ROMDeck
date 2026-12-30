// DeckLink full pass, lot 5 (test machine, 19/11/2026): a string holding half an emoji (a lone UTF-16
// surrogate, left by a cut by length or received from a peer) never reached the plugin:
// Decky's loader failed to encode the call (UnicodeEncodeError in its local socket) and the
// action failed with a Python traceback. Every argument is made well-formed before the call.
const LONE = /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/g;

export function wellFormed<T>(value: T, depth = 0): T {
  if (typeof value === 'string') return value.replace(LONE, '') as T;
  if (depth > 8 || value === null || typeof value !== 'object') return value;
  if (Array.isArray(value)) return value.map((item) => wellFormed(item, depth + 1)) as T;
  const out: Record<string, unknown> = {};
  for (const [key, item] of Object.entries(value as Record<string, unknown>)) out[wellFormed(key)] = wellFormed(item, depth + 1);
  return out as T;
}
