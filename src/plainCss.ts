/** The page's stylesheet without the console's design: where things are (grids, sizes, scrolling, the way the pad moves)
 *  stays, what they look like goes (colours, grounds, fonts, corners, lines, shadows, rings), so that Steam's own
 *  components, or any CSS Loader theme on them, give the page its look. Made from styles.css itself: one sheet to keep.
 *  Pure: tests/test_surface_20261230.py runs it under Node. */
const LOOK = /^(?:-webkit-)?(?:color|background(?:-.*)?|font(?:-.*)?|letter-spacing|line-height|text-transform|border(?:-.*)?|box-shadow|outline(?:-.*)?|--rd-(?!steam-header).*|--cx-.*|--romdeck-cover-ring)$/;
/** What stays whatever its look: the white ground a phone needs to read a QR code, a cover's own picture behind it, and
 *  Steam's box around each button taken away (it is not the button's). */
const KEPT = /^background:\s*(?:#fff$|var\(--romdeck-cover\))/, BOX = /^(?:background:\s*transparent|border:\s*0)\s*!important$/;

/** A list of declarations cut at its `;`, those inside brackets or quotes left alone. */
export function declarations(body: string): string[] {
  const out: string[] = []; let depth = 0, quote = '', from = 0;
  for (let i = 0; i < body.length; i++) {
    const c = body[i];
    if (quote) { if (c === quote) quote = ''; continue; }
    if (c === '"' || c === "'") quote = c;
    else if (c === '(') depth++;
    else if (c === ')') depth--;
    else if (c === ';' && !depth) { out.push(body.slice(from, i)); from = i + 1; }
  }
  out.push(body.slice(from));
  return out.map((part) => part.trim()).filter(Boolean);
}

/** Steam's own colours (its --gp… variables, which a theme changes too) where something is laid over the page and must hide
 *  it, and lines in the colour of the words around them where only a frame told two blocks apart. */
export const PLAIN_EXTRA = `.romdeck-root.romdeck-root small{font-size:inherit;opacity:.74}
.romdeck-root.romdeck-root button small{opacity:1}
.romdeck-root.romdeck-root :is(.romdeck-job,.romdeck-notice,.romdeck-value-list,.romdeck-system,.romdeck-controller,.romdeck-steam,.romdeck-file-actions,.romdeck-uninstall,.romdeck-decklink-invite,.romdeck-readiness){border-top:1px solid color-mix(in srgb,currentColor 16%,transparent)}
.romdeck-root.romdeck-root :is(.romdeck-card-placeholder,.romdeck-track){border:1px solid color-mix(in srgb,currentColor 30%,transparent)}
.romdeck-root.romdeck-root .romdeck-track>div{background:currentColor}
.romdeck-root.romdeck-root :is(.romdeck-launch-overlay,.romdeck-job-filters,.romdeck-msg,.romdeck-error,.romdeck-focus-title){background:var(--gpSystemDarkestGrey,#0e141b)!important}
.romdeck-root.romdeck-root .romdeck-featured-picture{opacity:.25}
.romdeck-root.romdeck-root .romdeck-check,.romdeck-root.romdeck-root .romdeck-toggle-state{display:inline}
.romdeck-root.romdeck-root .romdeck-switch{display:none}
.romdeck-root.romdeck-root .romdeck-detail-hero-wide{background-image:none!important}
.romdeck-root.romdeck-root .romdeck-nav .romdeck-check{order:1;margin-left:auto}
`;

export function plainCss(css: string): string {
  const text = css.replace(/\/\*[\s\S]*?\*\//g, '');
  let out = '', from = 0, selector = '';
  for (let i = 0; i < text.length; i++) {
    if (text[i] === '{') { selector = text.slice(from, i); out += text.slice(from, i + 1); from = i + 1; }
    else if (text[i] === '}') {
      // between the last brace and this one: declarations (after « { »), or nothing (the end of an @media)
      const kept = declarations(text.slice(from, i)).filter((line) => KEPT.test(line) || (selector.includes('.Panel:has(') && BOX.test(line)) || !LOOK.test(line.slice(0, line.indexOf(':')).trim()));
      out += kept.join(';') + '}'; from = i + 1;
    }
  }
  return (out + text.slice(from)).replace(/[^{}]+\{\}/g, '').replace(/\n\s*\n/g, '\n') + PLAIN_EXTRA;
}
