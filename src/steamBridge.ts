import { staleArtworkKeys } from './artworkCatchUp';
import { errorText } from './jobLabels';
import { t, tx } from './i18n';
import { rpc, SteamPreview } from './rpc';
import { artworkSignature, boxStyle, composedRole, coverPlan, FALLBACK_GROUND, FALLBACK_MINT, FALLBACK_TEXT, fittedTitle, GENERATED_HERO_EPOCH_MS, GENERATED_MARK, GENERATED_ROLES, headerPlan, heroPlan, heroTitle, isAbsentMark, knownAssetKey, shortSystemName, wrapTitle, type BoxPlan } from './consoleBox';
import { readableTitle } from './romTitle';
import { appStore, runningApps, steamClient, steamUIStore } from './steamInternals';

export type SteamCandidate = { appId:number; title:string };
const ART_SIG_KEY='romdeck-steam-artwork-assets-v1';
const MAX_STEAM_ART_BASE64=8*1024*1024;
const MAX_CANVAS_PIXELS=4_000_000;
const BOX_FONT='"Arial Black", "Helvetica Neue", Arial, sans-serif';

/** Title key for « same game? ». Lot 8 (19/11/2026): reduced to
 *  [a-z0-9], a Japanese title kept only its digits, so « ドラゴンクエスト3 » matched a Steam
 *  shortcut « ファイナルファンタジー3 ». Letters of every script are kept; Latin accents
 *  are still ignored; NFC puts kana marks back on their letters. */
export function normalizedTitle(value:unknown) {
  // ™ ® © go first: NFKD turns « ™ » into « TM » (« Pokémon™ » became « pokemontm »).
  return String(value || '').replace(/[™®©]/g,'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').normalize('NFC')
    .toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
}

export function exactExternalShortcut(title:string, mappedAppId=0):SteamCandidate|null {
  const wanted=normalizedTitle(title); if(!wanted)return null;
  const map=appStore()?.m_mapApps;
  if(!map?.forEach)return null;
  let hit:SteamCandidate|null=null;
  try { map.forEach((overview:any,key:any)=>{
    if(hit)return;
    const appId=Number(overview?.appid ?? overview?.app_id ?? key ?? 0)>>>0;
    if(appId<0x80000000 || appId===(Number(mappedAppId)>>>0))return;
    const candidate=String(overview?.display_name || overview?.sort_as || overview?.name || '');
    if(normalizedTitle(candidate)===wanted)hit={appId,title:candidate};
  }); } catch {}
  return hit;
}

const EMULATOR_HINT=/romdeck|retroarch|eden|ryujinx|ryubing|yuzu|suyu|citron|sudachi|dolphin|pcsx2|duckstation|ppsspp|flycast|mame|citra|azahar|lime3ds|cemu|xemu|rpcs3|melonds|mgba|snes9x|mednafen|vita3k|xenia|emulationstation|es-de|srm|steam-rom-manager|emudeck/;
const CONSOLE_NAMES:Record<string,string>={switch:'Switch',ps2:'PS2',psx:'PS1',psp:'PSP',ps3:'PS3',n64:'N64',snes:'SNES',nes:'NES',gc:'GameCube',gamecube:'GameCube',wii:'Wii',wiiu:'Wii U',n3ds:'3DS','3ds':'3DS',nds:'DS',gba:'GBA',dreamcast:'Dreamcast',xbox:'Xbox',genesis:'Mega Drive',megadrive:'Mega Drive'};
function consoleName(system:string) { return CONSOLE_NAMES[String(system||'').toLowerCase()]||String(system||'').toUpperCase()||'ROMDeck'; }

function quote(value:string) {
  return `"${String(value).replace(/\\/g,'\\\\').replace(/"/g,'\\"')}"`;
}

function quoteExe(value:string) {
  const raw=String(value||'').replace(/^"|"$/g,'');
  return `"${raw.replace(/"/g,'\\"')}"`;
}

function launchOptions(args:string[]) { return args.map(quote).join(' '); }

async function waitForApp(appId:number) {
  const store=appStore();
  for(let i=0;i<40;i++){
    try { if(store?.GetAppOverviewByAppID?.(appId))return true; } catch {}
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  return false;
}

async function details(appId:number) {
  const apps=steamClient()?.Apps;
  if(!apps?.RegisterForAppDetails)return null;
  return await new Promise<any>(resolve=>{
    let done=false,subscription:any,timer:any;
    const finish=(value:any=null)=>{if(done)return;done=true;clearTimeout(timer);try{subscription?.unregister?.()}catch{}resolve(value)};
    try { subscription=apps.RegisterForAppDetails(appId,(value:any)=>finish(value)); }
    catch { return finish(null); }
    // 25/12/2026: details Steam already holds can come back inside the call, before the subscription is returned.
    if(done){try{subscription?.unregister?.()}catch{}return;}
    timer=setTimeout(()=>finish(null),1800);
  });
}

function unquote(value:unknown) {
  const text=String(value||'').trim();
  return text.startsWith('"')&&text.endsWith('"') ? text.slice(1,-1).replace(/\\"/g,'"') : text;
}

function normalizeOptions(value:unknown) { return String(value||'').replace(/\s+/g,' ').trim(); }

async function waitForConfirmedShortcut(appId:number,executable:string,startDir:string,args:string[]) {
  let last:any=null;
  const wantedOptions=normalizeOptions(launchOptions(args));
  for(let i=0;i<25;i++){
    last=await details(appId);
    if(last && unquote(last.strShortcutExe)===executable && unquote(last.strShortcutStartDir)===(startDir||'')
      && normalizeOptions(last.strShortcutLaunchOptions)===wantedOptions)return {details:last,exeOk:true,dirOk:true,optionsOk:true};
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  return {details:last,exeOk:!!last&&unquote(last.strShortcutExe)===executable,
    dirOk:!!last&&unquote(last.strShortcutStartDir)===(startDir||''),
    optionsOk:!!last&&normalizeOptions(last.strShortcutLaunchOptions)===wantedOptions};
}

async function rollbackCreated(apps:any,appId:number) {
  try { if(appId>=0x80000000 && apps?.RemoveShortcut)await Promise.resolve(apps.RemoveShortcut(appId)); }
  catch {}
}

// Audit v3 B-06 (18/11/2026): up to 10 000 keys were parsed again for every artwork role.
// The table stays in memory; writes are grouped half a second later.
let signatureTable:Record<string,string>|null=null;
let signatureWrite=0;

function artworkSignatures():Record<string,string> {
  if(signatureTable)return signatureTable;
  try { const value=JSON.parse(localStorage.getItem(ART_SIG_KEY)||'{}');signatureTable=value&&typeof value==='object'?value:{}; }
  catch { signatureTable={}; }
  return signatureTable!;
}

function saveSignatures() {
  window.clearTimeout(signatureWrite);
  signatureWrite=window.setTimeout(()=>{ try { localStorage.setItem(ART_SIG_KEY,JSON.stringify(artworkSignatures())); } catch {} },500);
}

function rememberArtwork(appId:number,kind:string,key:string) {
  if(!key)return;
  const values=artworkSignatures();values[`${appId}:${kind}`]=key;
  const keys=Object.keys(values);if(keys.length>10000)for(const old of keys.slice(0,keys.length-8000))delete values[old];
  saveSignatures();
}

/** Forget the signatures of shortcuts Steam no longer lists (see staleArtworkKeys). */
export function pruneArtworkSignatures(exists:(appId:number)=>boolean|null):number {
  const values=artworkSignatures(),stale=staleArtworkKeys(values,exists);
  for(const key of stale)delete values[key];
  if(stale.length)saveSignatures();
  return stale.length;
}

function forgetArtwork(appId:number) {
  const values=artworkSignatures(),prefix=`${Number(appId)>>>0}:`;
  let changed=false;
  for(const key of Object.keys(values))if(key.startsWith(prefix)){delete values[key];changed=true;}
  if(changed)saveSignatures();
}

async function steamArtworkPayload(value:any) {
  const type=String(value?.image_type||'').toLowerCase();
  const encoded=String(value?.base64||'');
  if(!encoded||encoded.length>MAX_STEAM_ART_BASE64)throw new Error(t('Artwork Steam absent ou trop volumineux'));
  if(type==='png'||type==='jpg'||type==='jpeg')return {base64:encoded,image_type:type==='jpeg'?'jpg':type};
  if(type!=='webp')throw new Error(t('Format artwork non pris en charge : {type}',{ type: type||t('inconnu') }));
  return await new Promise<{base64:string;image_type:string}>((resolve,reject)=>{
    const image=new Image();
    image.onload=()=>{try{
      let width=image.naturalWidth||image.width,height=image.naturalHeight||image.height;
      const pixels=Math.max(1,width*height);
      if(pixels>MAX_CANVAS_PIXELS){const scale=Math.sqrt(MAX_CANVAS_PIXELS/pixels);width=Math.max(1,Math.round(width*scale));height=Math.max(1,Math.round(height*scale));}
      const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
      const context=canvas.getContext('2d');if(!context)throw new Error(t('Canvas indisponible'));
      context.drawImage(image,0,0,width,height);
      const output=canvas.toDataURL('image/png').split(',',2)[1]||'';
      if(!output||output.length>MAX_STEAM_ART_BASE64)throw new Error(t('Artwork PNG converti trop volumineux'));
      resolve({base64:output,image_type:'png'});
    }catch(error){reject(error)}};
    image.onerror=()=>reject(new Error(t('Décodage WebP impossible')));
    image.src=`data:image/webp;base64,${encoded}`;
  });
}

/** 29/11/2026 (« les jaquettes de consoles visible »): the capsule in its console's box, the page background at 1920 × 620.
 *  Drawn on a canvas from GameSourceHub's image (see consoleBox.ts); JPEG out, Steam takes it. */
async function composeSteamArtwork(kind:string,ready:{base64:string;image_type:string},system:string,label:string) {
  const image=await new Promise<HTMLImageElement>((resolve,reject)=>{
    const item=new Image();item.onload=()=>resolve(item);item.onerror=()=>reject(new Error(t('Décodage de l’image impossible')));
    item.src=`data:image/${ready.image_type==='jpg'?'jpeg':ready.image_type};base64,${ready.base64}`;
  });
  const iw=image.naturalWidth||image.width,ih=image.naturalHeight||image.height;
  const plan:BoxPlan=kind==='cover'?coverPlan(iw,ih):kind==='header'?headerPlan(iw,ih):heroPlan(iw,ih);
  const canvas=document.createElement('canvas');canvas.width=plan.width;canvas.height=plan.height;
  const context=canvas.getContext('2d');if(!context)throw new Error(t('Canvas indisponible'));
  const style=boxStyle(system);
  context.fillStyle='#0d1218';context.fillRect(0,0,plan.width,plan.height);
  context.save();
  context.beginPath();context.rect(0,plan.band.h,plan.width,plan.height-plan.band.h);context.clip();
  context.filter='blur(28px) brightness(0.55)';
  const bg=plan.background;context.drawImage(image,bg.x-40,bg.y-40,bg.w+80,bg.h+80);
  context.restore();
  context.filter='none';
  const box=plan.image;context.drawImage(image,box.x,box.y,box.w,box.h);
  if(plan.band.h>0){
    context.fillStyle=style.band;context.fillRect(plan.band.x,plan.band.y,plan.band.w,plan.band.h);
    context.fillStyle='rgba(0,0,0,0.18)';context.fillRect(0,plan.band.h-3,plan.width,3);
    const text=String(label||system).toUpperCase();
    let size=Math.round(plan.band.h*0.46);
    context.fillStyle=style.text;context.textAlign='center';context.textBaseline='middle';
    do { context.font=`800 ${size}px ${BOX_FONT}`; size-=2; } while(size>12&&context.measureText(text).width>plan.width-48);
    context.fillText(text,plan.width/2,plan.band.h/2+1);
  }
  const output=canvas.toDataURL('image/jpeg',0.9).split(',',2)[1]||'';
  if(!output||output.length>MAX_STEAM_ART_BASE64)throw new Error(t('Artwork composé trop volumineux'));
  return {base64:output,image_type:'jpg'};
}

/** DIR-02 (console debate, 12/12/2026): a role GameSourceHub has no image for (or a game without a catalog identity) gets a
 *  tile drawn here, without network. Design review (20/12/2026): the common fallback card, ink and mint at 165°
 *  for every console (no hue), the console's short name top left in mint, the player's title bottom left, both bold 700
 *  and at least 16 px once Steam shows the image (portrait about 230 px wide, landscape about 460). No brand, no logo. */
async function generatedTile(kind:string,title:string,system:string,label:string) {
  const size=GENERATED_ROLES[kind];if(!size)throw new Error(t('Canvas indisponible'));
  const canvas=document.createElement('canvas');canvas.width=size.width;canvas.height=size.height;
  const context=canvas.getContext('2d');if(!context)throw new Error(t('Canvas indisponible'));
  const angle=165*Math.PI/180,dx=Math.sin(angle),dy=-Math.cos(angle);
  const half=(Math.abs(size.width*dx)+Math.abs(size.height*dy))/2,cx=size.width/2,cy=size.height/2;
  const gradient=context.createLinearGradient(cx-dx*half,cy-dy*half,cx+dx*half,cy+dy*half);
  for(const [at,colour] of FALLBACK_GROUND)gradient.addColorStop(at,colour);
  context.fillStyle=gradient;context.fillRect(0,0,size.width,size.height);
  const portrait=size.height>size.width,unit=Math.min(size.width,size.height);
  const margin=Math.round(unit*(portrait?0.09:0.1));
  context.fillStyle=FALLBACK_MINT;context.textAlign='left';context.textBaseline='top';
  context.font=`700 ${Math.round(unit*(portrait?0.075:0.075))}px ${BOX_FONT}`;
  context.fillText(shortSystemName(system,label),margin,margin,size.width-2*margin);
  // Field report of 30/12/2026 (Libbet and the Magic Floor): on Steam's game page, a game without a logo has its name
  // written by Steam over the background, bottom left; the name ROMDeck drew there too was covered (« the Magic ») and
  // overlapped it. The background carries no title (heroTitle); the other tiles fit theirs to the width (fittedTitle).
  if(heroTitle(kind)){
    const lines=wrapTitle(readableTitle(title||'')||label||system,portrait?14:24,portrait?5:3);
    const titleSize=fittedTitle(lines,Math.round(unit*(portrait?0.09:0.11)),size.width-2*margin,
      (text,px)=>{context.font=`700 ${px}px ${BOX_FONT}`;return typeof context.measureText==='function'?context.measureText(text).width:0;});
    context.fillStyle=FALLBACK_TEXT;context.font=`700 ${titleSize}px ${BOX_FONT}`;context.textBaseline='alphabetic';
    const lineHeight=Math.round(titleSize*1.18),top=size.height-margin-lineHeight*(lines.length-1);
    lines.forEach((line,index)=>context.fillText(line,margin,top+index*lineHeight,size.width-2*margin));
  }
  const output=canvas.toDataURL('image/jpeg',0.9).split(',',2)[1]||'';
  if(!output||output.length>MAX_STEAM_ART_BASE64)throw new Error(t('Artwork composé trop volumineux'));
  return {base64:output,image_type:'jpg'};
}

/** What GameSourceHub's answer means for a role: no image there (a tile or the cover fills it), or a real error. */
export function artworkMissing(error:unknown) {
  return /provides no|No verified GameSourceHub identity/i.test(String(error||''));
}

// Steam library asset type per GameSourceHub artwork role (audit R-13): only the cover
// was applied, so a ROMDeck game had an empty banner and logo in Steam's game page.
const ARTWORK_ROLES:{kind:string;asset:number;urls:string}[]=[
  {kind:'cover',asset:0,urls:'GetCustomVerticalCapsuleURLs'},
  {kind:'hero',asset:1,urls:'GetCustomHeroImageURLs'},
  {kind:'logo',asset:2,urls:'GetCustomLogoImageURLs'},
  {kind:'header',asset:3,urls:'GetCustomLandcapeImageURLs'},
];
// A role GameSourceHub does not provide is asked again after a week, not at every page.
const ABSENT_RETRY_MS=7*24*3600*1000;

// GameSourceHub 0.1.358 (21/11/2026) began publishing hero and header images (ROM-79):
// an absence noted before that date is asked again once instead of waiting out the week.
export const ARTWORK_ROLES_EPOCH_MS=Date.UTC(2026,10,21);

// DIR-02 (13/12/2026): a role noted absent before ROMDeck filled the missing ones is asked again once, to get its fill.
export const GENERATED_FILL_EPOCH_MS=Date.UTC(2026,11,13);

export function absentRecently(value:string,now=Date.now(),kind='') {
  if(!isAbsentMark(value))return false;
  const noted=Number(value.slice(value.indexOf(':')+1)||0);
  if(value.startsWith('none:')&&noted<GENERATED_FILL_EPOCH_MS)return false;
  // test machine, 13/12/2026: an absence noted for a role ROMDeck fills (capsule, landscape capsule, background) is never trusted:
  // since DIR-02 such a role gets a tile, so that mark comes from an older version or a failed attempt. Asked again.
  if(value.startsWith('none:')&&kind&&GENERATED_ROLES[kind])return false;
  // Field report of 30/12/2026: a background drawn with the game's name before GENERATED_HERO_EPOCH_MS is made again once.
  if(value.startsWith(GENERATED_MARK)&&kind==='hero'&&noted<GENERATED_HERO_EPOCH_MS)return false;
  return noted>=ARTWORK_ROLES_EPOCH_MS&&now-noted<ABSENT_RETRY_MS;
}

// Audit C-03: an image Steam already shows for this role that ROMDeck did not put there
// (SteamGridDB plugin, the player's own choice) is kept, never overwritten.
function customImageFromElsewhere(appId:number,role:{urls:string},signed:string) {
  if(signed&&!signed.startsWith('none:'))return false;
  try {
    const store=appStore(),overview=store?.GetAppOverviewByAppID?.(appId),read=store?.[role.urls];
    if(!overview||typeof read!=='function')return false;
    const urls=read.call(store,overview);
    return Array.isArray(urls)&&urls.length>0;
  } catch { return false; }
}

/** A role never settled, or (29/11/2026) an image made otherwise than the box setting asks now: the games already in Steam get
 *  their console box once, and their plain image back when the option is turned off. */
export function artworkPending(appId:number,known:Record<string,string>,boxArt=false) {
  return ARTWORK_ROLES.some(role=>{
    const value=String(known[`${appId}:${role.kind}`]||'');
    if(!value)return true;
    if(isAbsentMark(value))return !absentRecently(value,Date.now(),role.kind);
    return !knownAssetKey(value,composedRole(role.kind,boxArt));
  });
}

/** DIR-02: GameSourceHub's cover as it is, asked again without a known key, to fill a missing background or landscape capsule. */
async function plainCatalogCover(romId:string,appId:number,noteMeta:(value:any)=>void) {
  try {
    const cover=await rpc.steamArtwork(romId,'cover','');noteMeta(cover);
    if(cover.ok&&!cover.unchanged&&(Number(cover.app_id)||0)===appId)return await steamArtworkPayload(cover);
  } catch { /* the tile then */ }
  return null;
}

export async function applyManagedSteamArtwork(appId:number,romId:string) {
  const id=Number(appId)>>>0;
  const apps=steamClient()?.Apps;
  if(id<0x80000000||!apps?.SetCustomArtworkForApp)return {ok:false,applied:0,unsupported:true};
  let applied=0,skipped=0,preserved=0,error='';
  // DIR-02: GameSourceHub's own cover (never the boxed one), kept to fill a missing background or landscape capsule.
  let plainCover:{base64:string;image_type:string}|null|undefined;
  const meta={title:'',system:'',label:''};
  const noteMeta=(value:any)=>{
    if(value?.title)meta.title=String(value.title);if(value?.system)meta.system=String(value.system);
    if(value?.system_label)meta.label=String(value.system_label);
  };
  const coverForFill=async()=>{
    if(plainCover===undefined)plainCover=await plainCatalogCover(romId,id,noteMeta);
    return plainCover;
  };
  for(const role of ARTWORK_ROLES){
    const signed=String(artworkSignatures()[`${id}:${role.kind}`]||'');
    if(absentRecently(signed,Date.now(),role.kind)){skipped+=1;continue;}
    if(customImageFromElsewhere(id,role,signed)){preserved+=1;continue;}
    try {
      // The remembered key without the composition mark; if the image was made another way than now, it is asked again.
      let artwork=await rpc.steamArtwork(romId,role.kind,isAbsentMark(signed)?'':signed.split('|')[0]);
      noteMeta(artwork);
      const composed=composedRole(role.kind,artwork.box_art===true);
      if(artwork.ok&&artwork.unchanged&&!knownAssetKey(signed,composed))artwork=await rpc.steamArtwork(romId,role.kind,'');
      if(!artwork.ok){
        if(artworkMissing(artwork.error)){
          // DIR-02: capsule, landscape capsule and background are never left empty: made from the cover, else a tile.
          if(GENERATED_ROLES[role.kind]&&(Number(artwork.app_id)||0)===id){
            const cover=role.kind==='cover'?null:await coverForFill();
            const made=cover?await composeSteamArtwork(role.kind,cover,meta.system,meta.label):await generatedTile(role.kind,meta.title,meta.system,meta.label);
            await Promise.resolve(apps.SetCustomArtworkForApp(id,made.base64,made.image_type,role.asset));
            try { await Promise.resolve(apps.ReportLibraryAssetCacheMiss?.(id,role.asset)); } catch {}
            rememberArtwork(id,role.kind,`${GENERATED_MARK}${Date.now()}`);applied+=1;continue;
          }
          rememberArtwork(id,role.kind,`none:${Date.now()}`);skipped+=1;continue;
        }
        if(role.kind==='cover')return {ok:false,applied,error:artwork.error};
        error=error||String(artwork.error||'');continue;
      }
      if((Number(artwork.app_id)||0)!==id)throw new Error(t('AppID artwork incohérent'));
      if(artwork.unchanged){skipped+=1;continue;}
      let ready=await steamArtworkPayload(artwork);
      if(role.kind==='cover')plainCover=ready;
      if(composed)ready=await composeSteamArtwork(role.kind,ready,String(artwork.system||''),String(artwork.system_label||''));
      await Promise.resolve(apps.SetCustomArtworkForApp(id,ready.base64,ready.image_type,role.asset));
      try { await Promise.resolve(apps.ReportLibraryAssetCacheMiss?.(id,role.asset)); } catch {}
      rememberArtwork(id,role.kind,artworkSignature(String(artwork.asset_key||''),composed));
      applied+=1;
    } catch(caught) {
      if(role.kind==='cover')return {ok:false,applied,error:errorText(caught)};
      error=error||errorText(caught);
    }
  }
  // The game's icon (23/11/2026: « peuplée comme GameDeck »): SetShortcutIcon takes a file ROMDeck writes.
  const iconKey=`${id}:icon`;
  if(apps.SetShortcutIcon&&!artworkSignatures()[iconKey]){
    try {
      const icon=await rpc.steamIcon(romId);
      if(icon.ok&&icon.path){await Promise.resolve(apps.SetShortcutIcon(id,icon.path));rememberArtwork(id,'icon',String(icon.asset_key||'set'));applied+=1;}
      else if(/no icon/i.test(String(icon.error||'')))rememberArtwork(id,'icon',`none:${Date.now()}`);
    } catch { /* the icon is optional */ }
  }
  return {ok:true,applied,skipped,preserved,error};
}

// Covers were only applied when a shortcut was created or repaired: a cover published
// later by GameSourceHub never reached Steam (test machine, 16/11/2026, Nova the Squirrel).
// Bounded catch-up for the library page shown: managed shortcuts with a catalog cover
// and a role never settled, a few per visit, one after the other (P-07: at most 4 games).
let artworkSyncRunning=false;
export async function syncMissingSteamArtwork(rows:{id:string;cover_url?:string;steam_app_id?:number|null;steam_ownership?:string|null}[],limit=4,boxArt=false) {
  if(artworkSyncRunning)return 0;
  artworkSyncRunning=true;
  let applied=0,visited=0;
  try {
    const known=artworkSignatures();
    for(const row of rows){
      if(visited>=limit)break;
      const id=Number(row.steam_app_id||0)>>>0;
      // DIR-02: a game without any catalog image is visited too: it gets a generated tile.
      if(row.steam_ownership!=='managed'||id<0x80000000||!artworkPending(id,known,boxArt))continue;
      visited+=1;
      const result=await applyManagedSteamArtwork(id,row.id);
      if(result.ok)applied+=result.applied||0;
      // test machine, 13/12/2026: one game whose artwork failed (Thwaite, HTTP 422) ended the batch, and the games after it
      // (Tourmaline) were never visited by the catch-up. Only a Steam without the artwork API stops the walk now.
      else if((result as {unsupported?:boolean}).unsupported)break;
    }
  } finally { artworkSyncRunning=false; }
  return applied;
}

export async function runSteamShortcut(appId:number) {
  const id=Number(appId)>>>0;
  const apps=steamClient()?.Apps;
  if(id<0x80000000)return {ok:false,error:t('AppID de raccourci non-Steam invalide')};
  if(!apps?.RunGame)return {ok:false,error:t('SteamClient.Apps.RunGame indisponible')};
  const shortcutGameId=((BigInt(id)<<32n)|0x02000000n).toString();
  await Promise.resolve(apps.RunGame(shortcutGameId,'',-1,100));
  return {ok:true,appId:id,shortcutGameId};
}

/** Whether Steam really started this shortcut (SteamUIStore.RunningApps), within `ms`. test console,
 *  22/11/2026: « Save then launch » closed its dialog and nothing ran; the player saw no message. */
export async function waitForRunningShortcut(appId:number,ms=20000,step=500) {
  const id=Number(appId)>>>0;
  const running=()=>{ try {
    const apps=runningApps();
    return Array.isArray(apps)&&apps.some((app:any)=>(Number(app?.appid||0)>>>0)===id);
  } catch { return false; } };
  const known=!!steamUIStore();
  if(!known)return true;  // nothing to check against: do not invent a failure
  for(let waited=0;waited<=ms;waited+=step){
    if(running())return true;
    await new Promise(resolve=>setTimeout(resolve,step));
  }
  return false;
}

export async function removeManagedSteamShortcut(appId:number) {
  const id=Number(appId)>>>0;
  const apps=steamClient()?.Apps;
  if(id<0x80000000)return {ok:false,error:t('AppID de raccourci non-Steam invalide')};
  if(!apps?.RemoveShortcut)return {ok:false,error:t('SteamClient.Apps.RemoveShortcut indisponible')};
  try {
    await Promise.resolve(apps.RemoveShortcut(id));
    const store=appStore();
    for(let i=0;i<40;i++){
      try { if(!store?.GetAppOverviewByAppID?.(id)){forgetArtwork(id);return {ok:true,removed:true,appId:id};} } catch {}
      await new Promise(resolve=>setTimeout(resolve,100));
    }
    return {ok:false,error:"Steam n'a pas confirmé le retrait du raccourci"};
  } catch(error) { return {ok:false,error:errorText(error)}; }
}

/** True only when Steam knows neither the overview nor the details of this shortcut (it was removed in Steam). */
export async function managedShortcutGone(appId:number):Promise<boolean> {
  // Without Steam's store or details API nothing can be told apart: the link is kept.
  const store=appStore();
  if(typeof store?.GetAppOverviewByAppID!=='function'||!steamClient()?.Apps?.RegisterForAppDetails)return false;
  try { if(store.GetAppOverviewByAppID(appId))return false; } catch { return false; }
  const found=await details(appId);
  return !found||!String(found.strShortcutExe||'').trim();
}

export async function createOrRepairSteamShortcut(preview:SteamPreview,options:{besideEmulatorHomonym?:boolean}={}) {
  if(!preview.ok||!preview.allowed||!preview.rom_id||!preview.title||!preview.executable||!preview.payload_sha256)
    return {ok:false,error:preview.reason||t('Prévisualisation Steam incomplète')};
  if(preview.mapping?.ownership==='linked')
    return {ok:false,error:t('Ce jeu est lié à un raccourci externe ; ROMDeck ne le modifie pas')};
  const apps=steamClient()?.Apps;
  if(!apps?.AddShortcut)return {ok:false,error:t('SteamClient.Apps.AddShortcut indisponible')};
  let appId=Number(preview.mapping?.app_id||0)>>>0,created=false;
  let name=preview.title;
  // test console-ROM-NET-01 (11/12/2026): Tourmaline's managed shortcut (AppID 2994819104) was gone from Steam; « Réparer le
  // raccourci » saw it and asked for « Oublier le lien » first. A shortcut ROMDeck made that Steam no longer has (no
  // overview, no details) is forgotten here and made again in the same press; an external link is never touched.
  if(appId&&preview.mapping?.ownership==='managed'&&await managedShortcutGone(appId)){
    const forgotten=await rpc.steamForget(preview.rom_id);
    if(!forgotten?.ok)return {ok:false,error:t('Le raccourci mémorisé est absent ; oublier le lien avant de recréer')};
    appId=0;
  }
  if(!appId){
    const duplicate=exactExternalShortcut(preview.title);
    if(duplicate){
      // test console, 22/11/2026: « Rogue Heroes: Ruins of Tasos » (Switch) met the player's PC game of the same
      // name, added by another plugin; the launch stopped silently. A homonym that launches no emulator
      // is another game: ROMDeck adds its own shortcut, named with the console so nobody confuses them.
      const found=await details(duplicate.appId);
      const text=`${unquote(found?.strShortcutExe)} ${String(found?.strShortcutLaunchOptions||'')}`.toLowerCase();
      // An automatic shortcut (after an acquisition, a DeckLink join) is made beside the player's own emulator shortcut,
      // named apart (test console, 23/11/2026: the player's « Mario Kart 8 Deluxe » from EmuDeck kept ROMDeck's base .nsp without
      // one, and « Rejoindre » launched the other file). By hand, the choice to link it stays offered.
      const besideHomonym=!!found&&!!options.besideEmulatorHomonym;
      if(besideHomonym){ /* named with the console below */ }
      else if(!found||EMULATOR_HINT.test(text))return {ok:false,error:t('Un raccourci externe exact existe déjà : {a}', { a: duplicate.title }),candidate:duplicate};
      name=`${preview.title} (${consoleName(preview.system||'')})`;
    }
    // Steam's observed API is most stable when AddShortcut only creates the
    // shell; paths and options are then applied through the dedicated setters.
    appId=Number(await apps.AddShortcut(name,quoteExe(preview.executable),'',''))>>>0;
    if(appId<0x80000000)return {ok:false,error:"Steam n'a pas retourné un AppID de raccourci valide"};
    created=true;await waitForApp(appId);
  } else {
    try { if(!appStore()?.GetAppOverviewByAppID?.(appId))return {ok:false,error:t('Le raccourci mémorisé est absent ; oublier le lien avant de recréer')}; }
    catch { return {ok:false,error:t('Impossible de vérifier le raccourci mémorisé')}; }
  }
  try {
    apps.SetShortcutName?.(appId,created?name:preview.title);
    apps.SetShortcutExe?.(appId,quoteExe(preview.executable));
    apps.SetShortcutStartDir?.(appId,preview.start_dir||'');
    apps.SetShortcutLaunchOptions?.(appId,launchOptions(preview.args||[]));
    const {details:confirmed,exeOk,dirOk,optionsOk}=await waitForConfirmedShortcut(appId,preview.executable,preview.start_dir||'',preview.args||[]);
    if(!confirmed)throw new Error("Steam n'a pas confirmé les détails du raccourci");
    if(!exeOk||!dirOk||!optionsOk)throw new Error(t('Confirmation Steam incohérente (exe={a}, dossier={b}, options={c})', { a: exeOk?'OK':'KO', b: dirOk?'OK':'KO', c: optionsOk?'OK':'KO' }));
    await rpc.steamCommit(preview.rom_id,appId,'managed',preview.payload_sha256);
    const artwork=await applyManagedSteamArtwork(appId,preview.rom_id);
    return {ok:true,appId,created,artwork};
  } catch(error) {
    if(created)await rollbackCreated(apps,appId);
    return {ok:false,error:errorText(error),rolledBack:created};
  }
}

export async function linkExternalSteamShortcut(preview:SteamPreview,candidate:SteamCandidate) {
  if(!preview.ok||!preview.allowed||!preview.rom_id||!preview.payload_sha256)
    return {ok:false,error:preview.reason||t('Prévisualisation Steam incomplète')};
  await rpc.steamCommit(preview.rom_id,candidate.appId,'linked',preview.payload_sha256);
  return {ok:true,appId:candidate.appId,linked:true};
}
