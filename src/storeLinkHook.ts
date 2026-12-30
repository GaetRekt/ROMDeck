import { useEffect, useRef } from 'react';
import { rpc, type CatalogEntry } from './rpc';
import { STORE_LINK_EVENT, takeStoreLink } from './storeLink';
import { focusTimeout } from './controllerNavigation';
import { language } from './i18n';

/** Demand T-STORE (20/12/2026): a game chosen in NovaHome's merged store opens on its own ROMDeck sheet; « Installer »
 *  there only puts the focus on ROMDeck's install button (the confirmation stays ROMDeck's). The returned ref is true
 *  while that sheet is the one the store opened: B on it then goes back to the store instead of ROMDeck's results. */
export function useStoreLink(actions: { open: (card: CatalogEntry) => void; focusInstall: () => void }) {
  const fromStoreLink = useRef(false);
  const latest = useRef(actions);
  latest.current = actions;
  useEffect(() => {
    let live = true;
    const follow = () => {
      const link = takeStoreLink();
      if (!link) return;
      void rpc.storeDetail(link.id, language()).then((detail) => {
        const card = detail?.card;
        if (!live || !card) return;
        fromStoreLink.current = true;
        latest.current.open(card);
        // The release list loads after the sheet: the install button is looked for a few times.
        if (link.install) for (const delay of [300, 800, 1500, 2500, 4000]) focusTimeout(() => latest.current.focusInstall(), delay);
      }).catch(() => {});
    };
    follow();
    window.addEventListener(STORE_LINK_EVENT, follow);
    return () => { live = false; window.removeEventListener(STORE_LINK_EVENT, follow); };
  }, []);
  return fromStoreLink;
}
