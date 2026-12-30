/** Background catch-up of the Steam artwork of ROMDeck's shortcuts.
 *  test console, 29/11/2026 (alpha.413): the box covers were not redone after the update. The
 *  catch-up only ran for the 24 games shown by the Library tab, 4 per visit, so a player who never opens it kept the old
 *  artwork. This walks the whole library once per plugin load, a few games at a time, waits while a game runs and stops
 *  with the plugin. Pure: rpc and Steam are passed in, so the walk is tested under Node. */
export type CatchUpRow={id:string;cover_url?:string;steam_app_id?:number|null;steam_ownership?:string|null};
export type CatchUpDeps={
  page:(offset:number,limit:number)=>Promise<CatchUpRow[]>;
  sync:(rows:CatchUpRow[])=>Promise<number>;
  wait:(ms:number)=>Promise<void>;
  busy:()=>boolean;
  stopped:()=>boolean;
};
export const CATCH_UP_PAGE=24, CATCH_UP_BATCH=4, CATCH_UP_MAX_GAMES=2000;

/** test machine, 13/12/2026 (alpha.458): Tourmaline, a managed shortcut without catalog identity, kept Steam's bare text tile:
 *  this walk only took games with a catalog cover, so the tile drawn for a game without any image never reached Steam.
 *  Every managed shortcut is visited; syncMissingSteamArtwork skips those already settled. */
export function needsArtwork(row:CatchUpRow) {
  return row.steam_ownership==='managed'&&(Number(row.steam_app_id||0)>>>0)>=0x80000000;
}

export async function runArtworkCatchUp(deps:CatchUpDeps,pauseMs=3000) {
  let applied=0,seen=0;
  for(let offset=0;offset<CATCH_UP_MAX_GAMES;offset+=CATCH_UP_PAGE){
    if(deps.stopped())break;
    let rows:CatchUpRow[];
    try { rows=await deps.page(offset,CATCH_UP_PAGE); } catch { break; }
    if(!Array.isArray(rows)||!rows.length)break;
    seen+=rows.length;
    const pending=rows.filter(needsArtwork);
    for(let index=0;index<pending.length;index+=CATCH_UP_BATCH){
      // Never compose images behind a running game; resume once it has ended.
      while(deps.busy()&&!deps.stopped())await deps.wait(pauseMs*5);
      if(deps.stopped())return {applied,seen};
      applied+=await deps.sync(pending.slice(index,index+CATCH_UP_BATCH)).catch(()=>0);
      await deps.wait(pauseMs);
    }
    if(rows.length<CATCH_UP_PAGE)break;
  }
  return {applied,seen};
}

/** Signature keys (`<appid>:<role>`) of shortcuts Steam no longer has. test console, 30/11/2026: 29 appids kept, 22 of games removed
 *  since, and the table only grew. Nothing is forgotten unless Steam knows at least one of the listed shortcuts, so a store
 *  not loaded yet never empties it; `exists` returns null when it cannot tell. */
export function staleArtworkKeys(table:Record<string,string>,exists:(appId:number)=>boolean|null):string[] {
  const ids=[...new Set(Object.keys(table).map(key=>Number(key.split(':')[0])>>>0).filter(id=>id>=0x80000000))];
  const known=new Map(ids.map(id=>[id,exists(id)] as [number,boolean|null]));
  if(![...known.values()].some(value=>value===true))return [];
  return Object.keys(table).filter(key=>known.get(Number(key.split(':')[0])>>>0)===false);
}
