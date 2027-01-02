import { useMemo } from 'react';
import { LookKeeper, useConsoleTheme } from './surface/index';
import { useLook } from './ui/console';
import { plainCss } from './plainCss';
import styles from './styles.css';

/** The page's design (30/12/2026): with the console's theme, styles.css on the console's look, in the place « Consoles »;
 *  without it, the same page made of Steam's buttons and fields, with none of our colours (plainCss.ts). One decision,
 *  surface/theme.ts, followed live. */
export function usePageLook() {
  const theme = useConsoleTheme(), { vars } = useLook('ROMDeck', 'retro');
  return { 'data-design': theme ? 'console' : 'steam', style: theme ? vars : undefined };
}
export function PageStyle() {
  const theme = useConsoleTheme();
  const css = useMemo(() => (theme ? styles : plainCss(styles)), [theme]);
  return <><LookKeeper plugin="ROMDeck"/><style>{css}</style></>;
}
