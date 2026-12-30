import { useEffect, useRef } from 'react';
import { steamClient } from './steamInternals';

/** Owner, test console 25/11/2026 (« les tests ne fonctionnent pas ») : the button test read the browser's Gamepad API, which
 *  lists no controller in Steam's Big Picture window (test machine: `navigator.getGamepads()` empty with a pad connected), so
 *  nothing ever lit up. Steam tells each press through SteamClient.Input.RegisterForControllerInputMessages as
 *  (controller, code, pressed). Codes measured on the test machine with a virtual Xbox pad, put in the Gamepad API's standard order
 *  that the test already draws (A B X Y LB RB LT RT − ＋ L3 R3 ↑ ↓ ← →). R3 (26) is assumed next to L3 (25). */
export const STEAM_BUTTON_ORDER: Record<number, number> = {
  0: 0, 1: 1, 2: 2, 3: 3, 30: 4, 31: 5, 28: 6, 29: 7, 35: 8, 36: 9, 25: 10, 26: 11, 20: 12, 21: 13, 22: 14, 23: 15,
};

/** The pressed buttons after one Steam message, in standard order ('' controller filter: any controller). */
export function steamButtonsAfter(previous: boolean[], code: number, pressed: boolean): boolean[] | null {
  const index = STEAM_BUTTON_ORDER[code];
  if (index === undefined) return null;
  const next = Array.from({ length: 16 }, (_, i) => !!previous[i]);
  next[index] = !!pressed;
  return next;
}

/** Steam's message, in either form seen: (controller, code, pressed) on the test machine, or a list of events { nC, nA, bS } as other
 *  Steam builds send it (test console, 25/11/2026: nothing lit up with the first form only). */
export function steamPresses(args: any[]): [number, boolean, number][] {
  const event = (value: any): [number, boolean, number] => [Number(value?.nA ?? value?.eAction ?? value?.nAction ?? value?.action),
    !!(value?.bS ?? value?.bState ?? value?.bPressed ?? value?.pressed), Number(value?.nC ?? value?.nController ?? 0) || 0];
  if (Array.isArray(args[0])) return args[0].map(event);
  if (args[0] && typeof args[0] === 'object') return [event(args[0])];
  return [[Number(args[1]), !!args[2], Number(args[0]) || 0]];
}

/** code review, 25/11/2026: X held on one controller was cleared when X was released on another. Each controller keeps
 *  its own state; the test shows them together (Steam's controller numbers do not match the players' order). */
export function aggregate(perController: Map<number, boolean[]>): boolean[] {
  const all: boolean[] = [];
  for (const state of perController.values()) state.forEach((down, index) => { if (down) all[index] = true; });
  return Array.from({ length: Math.max(16, all.length) }, (_, index) => !!all[index]);
}

/** Publishes a value only when it changed (the test's frame loop ran its setters 60 times a second at rest). */
export function onChange<T>(publish: (value: T) => void): (value: T) => void {
  let last = '';
  return (value: T) => { const key = JSON.stringify(value); if (key !== last) { last = key; publish(value); } };
}

/** The test's buttons: what the Gamepad API reads OR what Steam reported. test console, 25/11/2026: the Gamepad API does list
 *  controllers there, one that never shows a press, and the frame loop overwrote Steam's presses with it 60 times a
 *  second, so nothing lit up (the probe showed Steam's (0, 2, true)). */
export function mergedButtons(pad: { buttons: readonly { pressed: boolean; value: number }[] } | undefined, steam: boolean[]): boolean[] {
  if (!pad) return [...steam];
  const merged = pad.buttons.map((button, index) => button.pressed || button.value > .45 || !!steam[index]);
  for (let index = merged.length; index < steam.length; index++) merged.push(!!steam[index]);
  return merged;
}

/** While `active`, keeps the presses Steam reports in the returned ref (read by the test's frame loop). */
export function useSteamButtonTest(active: boolean, onButtons?: (pressed: boolean[]) => void, input: any = steamClient()?.Input) {
  const pressed = useRef<boolean[]>([]);
  useEffect(() => {
    pressed.current = [];
    if (!active || typeof input?.RegisterForControllerInputMessages !== 'function') return;
    let handle: any;
    const perController = new Map<number, boolean[]>();
    try {
      handle = input.RegisterForControllerInputMessages((...args: any[]) => {
        let changed = false;
        for (const [code, down, controller] of steamPresses(args)) {
          const next = steamButtonsAfter(perController.get(controller) || [], code, down);
          if (next) { perController.set(controller, next); changed = true; }
        }
        if (changed) { pressed.current = aggregate(perController); onButtons?.(pressed.current); }
      });
    } catch { return; }
    return () => { pressed.current = []; try { handle?.unregister?.(); } catch {} };
  }, [active]);
  return pressed;
}
