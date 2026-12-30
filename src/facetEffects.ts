import { useEffect } from 'react';
import { rpc, StoreFacet } from './rpc';

// Visual pass, 25/11/2026. Home shows Discover's game count, so it loads the console facets
// itself when Discover has not been opened yet.
export function useHomeFacets(onHome: boolean, catalogUrl: string | undefined, loaded: boolean, setFacets: (items: StoreFacet[]) => void) {
  useEffect(() => {
    if (!onHome || !catalogUrl || loaded) return;
    let active = true;
    rpc.storeFacets('').then(facets => { if (active && (facets.items || []).length) setFacets(facets.items || []); }).catch(() => {});
    return () => { active = false; };
  }, [onHome, catalogUrl, loaded]);
}

// The chosen console opens the console row once the facets arrive, so the row's horizontal
// scroll does not hide it at the far right.
export function useOpenOnChosenConsole(facets: StoreFacet[], system: string, offset: number, setOffset: (value: number) => void) {
  const loaded = facets.length > 0;
  useEffect(() => {
    if (!loaded || !system) return;
    const index = facets.findIndex(item => item.id === system);
    if (index >= 0 && (index < offset || index >= offset + 12)) setOffset(index);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loaded]);
}
