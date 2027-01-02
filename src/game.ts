import { runningApps } from './steamInternals';

/** Whether Steam lists a running game: what ui/console.tsx (the console's shared kit) asks before it draws a notification of
 *  its own. ROMDeck's own notifications go through notify.ts. */
export function refresh(): boolean { return runningApps().length > 0; }
