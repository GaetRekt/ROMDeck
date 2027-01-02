import { ButtonItem, Focusable, TextField, ToggleField, Navigation } from '@decky/ui';
import { distinctControllerNames } from './controllerLabels';
import { FileSelectionType, openFilePicker } from '@decky/api';
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { rpc, DiscSet, SystemAssetType, MissingRomSearch, DecklinkInviteReadiness, CatalogEntry, Config, ControllerPlan, CoreComponent, CoreComponentPreview, EmulatorInstallPreview, EmulatorUpdatePreview, GameEmulatorOptions, GameSaves, GameVersionCompatibility, Job, Overview, PluginUpdateStatus, Readiness, Rom, Release, SaveRestorePreview, SteamPreview, StoreAcquisitionPreview, StoreDetail, StoreFacet, StoreInstallPreview, StoreStatus, StoreSupplementPage, StoreSupplementPreview, SystemAsset, SystemAssetImportPreview, SystemAssetInstallPreview, SystemInfo, SystemRetroarchOptions, UninstallPreview, DownloadCleanupPreview, BackupCleanupPreview, DefaultLocations, SaveLocations, SettingsImportPreview } from './rpc';
import { DownloadsTab } from './downloadsTab';
import { Action } from './uiControls';
import { shortSystemName, tinySystemName } from './consoleBox';
import { readableTitle } from './romTitle';
import { createOrRepairSteamShortcut, exactExternalShortcut, linkExternalSteamShortcut, removeManagedSteamShortcut, runSteamShortcut, syncMissingSteamArtwork } from './steamBridge';
import { BUTTON_LB, BUTTON_LT, BUTTON_RB, BUTTON_RT, BUTTON_Y, focusControllerElement, focusTimeout, pressControl, rememberControllerFocus, restoreControllerFocus, useControllerNavigation, useControllerShortcuts, firstFocusTarget } from './controllerNavigation';
import { bindSteamHeaderClearance } from './steamHeaderClearance';
import { removeRomdeckCollections, syncRomdeckCollections } from './steamCollections';
import { setMainMenuEntry } from './steamMainMenuEntry';
export { useStoreLink } from './storeLinkHook';
import { cardVariantHints, formatReleaseDate } from './storeCards';
import { language as uiLanguage, observeBackendText, t, tx } from './i18n';
import { errorText, jobDetailLabel, jobErrorSummary, jobIndeterminate, jobKindLabel, jobStatusLine, relativeAge } from './jobLabels';
import styles from './styles.css';

// Constants, helpers and small components of the ROMDeck page (audit R-17, 19/11/2026):
// moved out of page.tsx unchanged so that the tabs split from it can share them.
// A required BIOS group can list 100+ dumps (PS1 on GSH 0.1.302): page them for the controller.
export const BIOS_CHOICES_PER_PAGE=8;
// PS2 lists 191 BIOS references and PS1 247 on GSH 0.1.304: page them instead of
// silently showing only the first 24.
export const SYSTEM_ASSET_PAGE=24;
// 24 cards per page like the Store: 60 made a 7 000 px page to cross with a controller.
export const LIBRARY_PAGE_SIZE=24;
export const LETTERS=['#',...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'];
export const STORE_DETAIL_CACHE_MS=120_000;
export const STORE_DETAIL_CACHE_SIZE=24;

export type Tab = 'Accueil' | 'Bibliothèque' | 'Découvrir' | 'Téléchargements' | 'Systèmes' | 'Paramètres';
export const TABS: Tab[] = ['Accueil','Bibliothèque','Découvrir','Téléchargements','Systèmes','Paramètres'];

// A disabled Action stays the same focusable button (audit R-01, GD-): it used to be
// swapped for a <span> during every RPC, which unmounted the focused button, lost the
// controller focus and needed three timed restorations. The click is ignored instead.
export function Text({ value, onChange, label }: { value:string; onChange:(value:string)=>void; label:string }) {
  // test console 20/12/2026 (alpha.461): Steam drew the field's label (its DialogLabel) in capitals at 13 px. ROMDeck writes it
  // itself, in normal case at 16 px; the field keeps the same words for screen readers.
  return <div className="romdeck-input"><div className="romdeck-field-label">{label}</div><TextField aria-label={label} value={value} onChange={e => onChange(e.target.value)} />
    {!!value&&<Action className="romdeck-input-clear" ariaLabel={t('Effacer {label}',{ label })} onClick={()=>onChange('')}>{t('Effacer')}</Action>}
  </div>;
}
/** One field per line: a single-line TextField drops newlines as soon as it is edited, which
 *  merged several folders or emulator arguments into one value (test machine, 17/11/2026). */
export function MultiText({ value, onChange, label, addLabel }: { value:string; onChange:(value:string)=>void; label:string; addLabel:string }) {
  const lines=value.split('\n');
  // Review (24/11/2026): one stray A erased an argument of the launch command. A first press asks.
  const [confirm,setConfirm]=useState(-1);
  const update=(index:number,text:string)=>onChange(lines.map((line,i)=>i===index?text.replace(/[\r\n]+/g,' '):line).join('\n'));
  return <div className="romdeck-multitext">
    {lines.map((line,index)=><div className="romdeck-input" key={index}>
      <TextField label={index===0?label:`${label} · ${index+1}`} value={line} onChange={e=>update(index,e.target.value)} />
      {(!!line||lines.length>1)&&<Action className="romdeck-input-clear" ariaLabel={t('Effacer {label}',{ label: `${label} · ${index+1}` })}
        onClick={()=>{if(confirm!==index){setConfirm(index);return;}setConfirm(-1);onChange(lines.length>1?lines.filter((_,i)=>i!==index).join('\n'):'');}}>{confirm===index?t('Confirmer l’effacement'):t('Effacer')}</Action>}
    </div>)}
    {!!lines[lines.length-1].trim()&&<Action className="romdeck-multitext-add" onClick={()=>onChange(value+'\n')}>{addLabel}</Action>}
  </div>;
}
/** `grid` for a row that wraps on several lines (test console-VIS-ROMDECK-07, 12/12/2026: consoles cut at the right edge). */
export function FilterRow({label,className='',flow='row',children}:{label:string;className?:string;flow?:'row'|'grid';children:React.ReactNode}) {
  return <div className="romdeck-filter-section">
    <div className="romdeck-filter-label">{t(label)}</div>
    <Focusable className={`romdeck-system-filter ${className}`.trim()} flow-children={flow} aria-label={t('Filtre {a}', { a: t(label) })}>{children}</Focusable>
  </div>;
}
/** Audit O-02: a yes/no setting is a Steam toggle, readable at a glance with a controller. */
/** On/off setting. Lot 11 (test machine, 19/11/2026): built on Decky's ToggleField, the three Steam
 *  options were out of the controller's reach — « down » swung between two inner switches and
 *  never left them, and the section's jump button found no control to focus. It is now one
 *  ROMDeck action (the same button as everywhere else): A switches it, its state is spelt out. */
export function Toggle({ label, description, checked, disabled=false, onChange, className='' }: { label:string; description?:string; checked:boolean; disabled?:boolean; onChange:(value:boolean)=>void; className?:string }) {
  const state=checked?t('Activé'):t('Désactivé');
  return <div className="romdeck-toggle">
    <Action className={`romdeck-toggle-action${checked?' romdeck-toggle-on':''} ${className}`.trim()} disabled={disabled} okLabel={checked?t('Désactiver'):t('Activer')}
      ariaLabel={`${label} · ${state}`} onClick={()=>onChange(!checked)}>
      <span className="romdeck-toggle-row"><span className="romdeck-toggle-label">{label}</span><span className="romdeck-toggle-state">{state}</span><span className="romdeck-switch" data-on={checked} aria-hidden="true"/></span>
      {description&&<small className="romdeck-toggle-description">{description}</small>}
    </Action>
  </div>;
}
/** Audit O-03: one row per folder (or domain) with its state and « Retirer », one button that
 *  opens the Steam folder picker, and typing only as a fallback. Each change is saved at once,
 *  so a refused folder is reported on the spot instead of after « Enregistrer ». */
export function ValueList({ label, values, className, busy, onChange, onPick, status, validate, firstNote, inputLabel, addLabel }: {
  label:string; values:string[]; className:string; busy:boolean; onChange:(values:string[])=>void; onPick?:()=>void;
  status?:(value:string)=>boolean|undefined; validate:(value:string)=>boolean; firstNote?:string; inputLabel:string; addLabel:string }) {
  const [typing,setTyping]=useState(false);
  const [draft,setDraft]=useState('');
  // Navigation pass (25/11/2026): « Retirer » took a folder out of the list in one press; a first press now asks.
  const [confirmRemove,setConfirmRemove]=useState('');
  const clean=draft.trim();
  return <div className={`romdeck-value-list ${className}`}>
    <div className="romdeck-filter-label">{label}</div>
    {!values.length&&<small className="romdeck-muted">{t('Aucune entrée')}</small>}
    {values.map((value,index)=>{const available=status?.(value);return <div className="romdeck-value-row" key={value}>
      <div><span>{value}</span>{index===0&&firstNote&&<small>{firstNote}</small>}{available!==undefined&&<small className={available?'romdeck-storage-ready':'romdeck-storage-offline'}>{available?t('Disponible'):t('Hors ligne ou absent')}</small>}</div>
      <Focusable className="romdeck-value-row-actions" flow-children="row">
        {index>0&&firstNote&&<Action className={`${className}-first-${index}`} disabled={busy} onClick={()=>onChange([value,...values.filter(item=>item!==value)])}>{t('Mettre en premier')}</Action>}
        <Action className={`${className}-remove-${index}`} ariaLabel={t('Retirer {a} de la liste (aucun fichier supprimé)',{ a: value })} disabled={busy} onClick={()=>{if(confirmRemove!==value){setConfirmRemove(value);return;}setConfirmRemove('');onChange(values.filter(item=>item!==value));}}>{confirmRemove===value?t('Confirmer le retrait'):t('Retirer')}</Action>
      </Focusable>
    </div>;})}
    <div className="romdeck-actions">
      {onPick&&<Action className={`${className}-add`} disabled={busy} onClick={onPick}>{addLabel}</Action>}
      <Action className={`${className}-type`} disabled={busy} onClick={()=>{setTyping(value=>!value);setDraft('');}}>{typing?t('Fermer la saisie'):onPick?t('Saisir un chemin'):addLabel}</Action>
    </div>
    {typing&&<div className="romdeck-value-input"><Text label={inputLabel} value={draft} onChange={setDraft}/>
      <Action className={`${className}-type-confirm`} disabled={busy||!validate(clean)||values.includes(clean)} onClick={()=>{onChange([...values,clean]);setDraft('');setTyping(false);}}>{t('Ajouter')}</Action></div>}
  </div>;
}
/** Audit O-01: a bounded setting chosen among a few values (no slider: each D-pad step of a
 *  Steam slider would write the setting). */
export function Choice({ label, value, options, busy, onChange, className }: { label:string; value:number|undefined; options:[number,string][]; busy:boolean; onChange:(value:number)=>void; className:string }) {
  return <FilterRow label={label} className={className}>
    {options.map(([option,text])=><Action key={option} disabled={busy} className={value===option?'romdeck-active':''} onClick={()=>{if(value!==option)onChange(option);}} selected={value===option}>{text}</Action>)}
  </FilterRow>;
}
/** Audit U-01: the library sheet groups its controls; a closed group is one focusable header. */
/** PS Vita: Sony's PSVUPDAT.PUP and PSP2UPDAT.PUP imported by the player, installed into Vita3K. */
export function VitaFirmwareBlock({ status, busy, onLoad, onInstall }: { status:Awaited<ReturnType<typeof rpc.vita3kFirmware>>|null; busy:boolean; onLoad:()=>void; onInstall:()=>void }) {
  useEffect(()=>{ onLoad(); },[]);
  if(!status) return null;
  const line=(installed:boolean,name:string,label:string)=>installed?t('{a} : installé dans Vita3K',{ a: label }):name?t('{a} : {b} importé, à installer',{ a: label, b: name }):t('{a} : absent du dossier BIOS',{ a: label });
  return <div className="romdeck-controller romdeck-vita-firmware"><h4>{t('Firmware PS Vita')}</h4>
    <small>{line(status.installed.firmware,status.packages.firmware,t('Logiciel système'))}</small>
    <small>{line(status.installed.fonts,status.packages.fonts,t('Paquet de polices'))}</small>
    {!status.installable&&!(status.installed.firmware&&status.installed.fonts)&&<small className="romdeck-muted">{t('Téléchargez PSVUPDAT.PUP et PSP2UPDAT.PUP sur le site de Sony, puis copiez-les dans le dossier BIOS.')}</small>}
    {status.installable&&<Action className="romdeck-vita-firmware-install" disabled={busy||!status.emulator} onClick={onInstall}>{status.emulator?t('Installer dans Vita3K'):t('Installer d’abord Vita3K')}</Action>}
  </div>;
}
/** PS3: the player's own PS3UPDAT.PUP, installed by RPCS3 into its dev_flash. ROMDeck names no download source. */
export function Ps3FirmwareBlock({ status, busy, onLoad, onInstall }: { status:Awaited<ReturnType<typeof rpc.rpcs3Firmware>>|null; busy:boolean; onLoad:()=>void; onInstall:()=>void }) {
  useEffect(()=>{ onLoad(); },[]);
  if(!status) return null;
  return <div className="romdeck-controller romdeck-ps3-firmware"><h4>{t('Firmware PS3')}</h4>
    <small>{status.installed?(status.installedVersion?t('Installé dans RPCS3 : version {a}',{ a: status.installedVersion }):t('Installé dans RPCS3')):t('Absent de RPCS3')}</small>
    <small>{status.package?t('{a} version {b} dans le dossier BIOS',{ a: status.package, b: status.packageVersion }):t('Aucun PS3UPDAT.PUP lisible dans le dossier BIOS')}</small>
    {status.newer&&<small>{t('Une version plus récente est prête à être installée')}</small>}
    {!status.installed&&!status.package&&<small className="romdeck-muted">{t('Copiez votre PS3UPDAT.PUP dans le dossier BIOS : ROMDeck l’installera dans RPCS3.')}</small>}
    {status.installable&&<Action className="romdeck-ps3-firmware-install" disabled={busy||!status.emulator} onClick={onInstall}>{status.emulator?(status.newer?t('Mettre à jour dans RPCS3'):t('Installer dans RPCS3')):t('Installer d’abord RPCS3')}</Action>}
  </div>;
}
export function DetailGroup({ id, title, summary, open, onToggle, children }: { id:string; title:string; summary?:string; open:boolean; onToggle:(id:string)=>void; children:React.ReactNode }) {
  return <section className={`romdeck-detail-group${open?' romdeck-detail-group-open':''}`}>
    {/* 21/11/2026 (test console): the focus read « Steam et DeckLinkpas de raccourci »; a hidden « · »
        separates the title from its state, and the spoken label carries both. */}
    <Action okLabel={open?t('Fermer'):t('Ouvrir')} className={`romdeck-detail-group-toggle romdeck-detail-group-${id}`} ariaLabel={(open?t('Replier {a}',{ a: title }):t('Déplier {a}',{ a: title }))+(summary?' · '+summary:'')} onClick={()=>onToggle(id)}>
      <span className="romdeck-detail-group-title">{open?'▾':'▸'} {title}</span>{summary&&<small><span className="romdeck-sep"> · </span>{summary}</small>}
    </Action>
    {open&&<div className="romdeck-detail-group-body">{children}</div>}
  </section>;
}
// Audit R-07: Discover reopens on the last console and filters (per viewer, best effort).
export const STORE_FILTERS_KEY='romdeck-store-filters';
export type StoredStoreFilters={system:string;region:string;language:string;source:string;genre:string;sort:'title'|'title_desc'|'variants';candidates:boolean;last:string};
export function storedStoreFilters():StoredStoreFilters {
  // Console review, 12/12/2026, point 13: Discover opens on the most-versioned (known) games; a choice saved before that
  // (no « sortVersion ») was the old default, not the player's.
  const empty:StoredStoreFilters={system:'',region:'',language:'',source:'',genre:'',sort:'variants',candidates:false,last:''};
  try {
    const value=JSON.parse(localStorage.getItem(STORE_FILTERS_KEY)||'null');
    if(!value||typeof value!=='object')return empty;
    const text=(key:keyof StoredStoreFilters)=>typeof value[key]==='string'?String(value[key]).slice(0,120):'';
    return {system:text('system'),region:text('region'),language:text('language'),source:text('source'),genre:text('genre'),
      sort:value.sortVersion===2&&['title','title_desc','variants'].includes(value.sort)?value.sort:'variants',candidates:value.candidates===true,last:text('last')};
  } catch { return empty; }
}
/** Audit I-01: DeckLink is optional; without it the sheet shows no multiplayer block. */
export function decklinkInstalled():boolean {
  try { return Boolean((window as any).DeckyPluginLoader?.plugins?.some?.((plugin:any)=>plugin?.name==='DeckLink')); } catch { return false; }
}
// v2 (25/11/2026): « Prérequis et diagnostic » is no longer open by default (it opens when something is missing).
export const DETAIL_GROUPS_KEY='romdeck-detail-groups-v2';
export function storedDetailGroups():string[] {
  try { const value=JSON.parse(localStorage.getItem(DETAIL_GROUPS_KEY)||'null'); if(Array.isArray(value))return value.filter(item=>typeof item==='string').slice(0,4); } catch {}
  return [];
}
/** A fallback cover the libretro server does not have (404): show the drawn placeholder. */
export function hideBrokenCover(event:{currentTarget:HTMLImageElement}) { try { event.currentTarget.style.display='none'; } catch {} }
/** Sizes in Steam's language (PC console pass, 6/12/2026: « 226.7 GiB » in the French interface): « 226,7 Go » in
 *  French, « 226.7 GB » in English (binary multiples, as Steam counts them). */
export function prettyBytes(bytes:number|null|undefined, lang:'fr'|'en'=uiLanguage()) {
  if (bytes==null) return '—';
  // test console visual pass, 12/12/2026 (test console-VIS-ROMDECK-09): Steam and the console's other plugins write « Go » / « GB ».
  const units=lang==='fr'?['o','Ko','Mo','Go','To']:['B','KB','MB','GB','TB'];
  if (!bytes) return `0 ${units[0]}`;
  const pow=Math.max(0, Math.min(4, Math.floor(Math.log(Math.abs(bytes))/Math.log(1024))));
  const digits=pow?1:0;
  const value=new Intl.NumberFormat(lang==='fr'?'fr-FR':'en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits}).format(bytes/Math.pow(1024,pow));
  return `${value}\u00a0${units[pow]}`;
}

export async function copyProviderDiagnostic(diagnostic:{operation_id:string;trace_id:string|null}) {
  const text=`opération=${diagnostic.operation_id}\ntrace=${diagnostic.trace_id||t('indisponible')}`;
  try {
    if(navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      return t('Diagnostic copié');
    }
  } catch {}
  const area=document.createElement('textarea');
  area.value=text;
  area.setAttribute('readonly','');
  area.style.position='fixed';
  area.style.opacity='0';
  document.body.appendChild(area);
  area.select();
  const copied=document.execCommand('copy');
  area.remove();
  if(!copied)throw new Error(t('Copie indisponible sur cette version de Steam'));
  return t('Diagnostic copié');
}

export function storePreviewControlClass(releaseId:string) {
  return `romdeck-store-preview-${releaseId.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`;
}

export function supplementControlClass(supplementId:string) {
  return `romdeck-supplement-${supplementId.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`;
}

export function systemAssetSourceLabel(sourceId:string|undefined) {
  if(sourceId==='retrobios-metadata')return t('métadonnées RetroBIOS');
  if(sourceId==='libreboot')return t('Libreboot · source libre vérifiée');
  return t('Catalogue');
}

/** Kept for the screens that still pass it: the fallback card has no hue of its own any more (design review, 20/12/2026). */
export function coverHue(_system:string|null|undefined) {
  return {} as React.CSSProperties;
}

// Covers imported from EmulationStation (audit F-07) live on the player's disk: fetched one
// by one when the card comes into view, kept for the session (at most 96), never in a burst.
const localCovers=new Map<string,string>();
let localCoverQueue:Promise<unknown>=Promise.resolve();
export function LocalCover({romId,className,alt}:{romId:string;className:string;alt:string}) {
  const [src,setSrc]=useState(()=>localCovers.get(romId)||'');
  const ref=useRef<HTMLImageElement|null>(null);
  useEffect(()=>{
    if(src)return;
    let live=true;
    const load=()=>{localCoverQueue=localCoverQueue.then(async()=>{
      if(!live)return;
      try{
        const {dataUrl}=await rpc.localCover(romId);
        if(localCovers.size>=96)localCovers.delete(localCovers.keys().next().value as string);
        localCovers.set(romId,dataUrl);if(live)setSrc(dataUrl);
      }catch{/* the fallback card stays */}
    });};
    const node=ref.current;
    if(!node||typeof IntersectionObserver==='undefined'){load();return ()=>{live=false;};}
    const observer=new IntersectionObserver(entries=>{if(entries.some(entry=>entry.isIntersecting)){observer.disconnect();load();}},{rootMargin:'200px'});
    observer.observe(node);
    return ()=>{live=false;observer.disconnect();};
  },[romId,src]);
  return <img ref={ref} decoding="async" className={className} src={src||undefined} alt={alt} style={src?undefined:{visibility:'hidden'}} onError={event=>{event.currentTarget.style.display='none'}}/>;
}

export function CoverFallback({game,detail=false,tiny=false}:{game:Pick<CatalogEntry,'system'|'title'>;detail?:boolean;tiny?:boolean}) {
  // Design review (20/12/2026): the console's common fallback card, ink and mint for every system (it was a shade of
  // the console's hue), its short name top left, the player's title bottom left. The card below says them too; the
  // drawing is hidden from screen readers.
  const system=String(game.system||'');
  return <div className={`romdeck-card-placeholder${detail?' romdeck-detail-placeholder':''}`} aria-hidden="true">
    <span>{system?(tiny?tinySystemName(system):shortSystemName(system,'')):''}</span><strong>{readableTitle(game.title||'')}</strong></div>;
}

export function VersionCompatibilityPanel({compatibility,prelaunch=false}:{compatibility:GameVersionCompatibility;prelaunch?:boolean}) {
  const state=compatibility.state==='not_required'?t('aucune contrainte'):compatibility.state==='compatible'?'compatible':compatibility.state==='incompatible'?'incompatible':t('inconnu');
  return <div className="romdeck-version-compatibility">
    <h4>{prelaunch?t('Version exigée avant lancement'):t('Compatibilité de version')}</h4>
    <p>{t('Version installée :')} <strong>{compatibility.installedVersion||t('inconnue')}</strong>{compatibility.installedVersionSource?t(' · source {a}', { a: compatibility.installedVersionSource }):''} {t('· état global')} <strong>{state}</strong></p>
    {compatibility.requirements.length===0
      ? <small>{t('Aucun launcher, mod, correctif ou mode en ligne ne déclare de version exacte requise.')}</small>
      : compatibility.requirements.map(requirement=><div className={`romdeck-readiness romdeck-readiness-${requirement.state==='compatible'?'ready':requirement.state==='unknown'?'unverified':'missing'}`} key={requirement.id}>
          <strong>{requirement.component} · {requirement.kind}</strong>
          <span>{t('Requise exactement :')} {requirement.requiredVersion} {t('· source :')} {requirement.source}<small>{t('État :')} {requirement.state==='compatible'?'compatible':requirement.state==='incompatible'?'incompatible':t('inconnu')} {t('· politique :')} {requirement.enforcement==='block'?'bloquer':'avertir'}</small></span>
        </div>)}
    {prelaunch&&compatibility.blocking&&<div className="romdeck-error">{t('Lancement bloqué : installez la version exacte exigée ou désactivez explicitement le composant concerné.')}</div>}
  </div>;
}

/** Devices SDL and the browser take for a gamepad that are not one (test console, 21/11/2026: a Raspberry Pi Pico, 2e8a:00c0;
 *  22/11: to be left out). Same list as the launcher's NOT_CONTROLLERS. */
const NOT_CONTROLLERS=[/2e8a[^0-9a-f]+(?:product[^0-9a-f]*)?0*c0\b/i];
export function isRealGamepad(pad:{id?:string}|null|undefined):boolean {
  if(!pad)return false;
  const id=String(pad.id||'');
  return !NOT_CONTROLLERS.some(pattern=>pattern.test(id));
}
/** Steam's virtual pad (vendor 28de, product 11ff): when Steam Input wraps the controllers, the game sees only these. */
const STEAM_VIRTUAL=/28de[^0-9a-f]+(?:product[^0-9a-f]*)?0*11ff\b/i;
export function realGamepads(win:{navigator?:Navigator}|undefined=globalThis as any):Gamepad[] {
  let pads:Gamepad[]=[];
  try { pads=Array.from(win?.navigator?.getGamepads?.()||[]).filter((pad):pad is Gamepad=>isRealGamepad(pad)); } catch { return []; }
  // test console, 22/11/2026: « 7 manette(s) détectée(s) » with three virtual pads — each counted raw and wrapped by Steam,
  // plus the Pico. When Steam's virtual pads are there, they are the controllers the game will see.
  const wrapped=pads.filter(pad=>STEAM_VIRTUAL.test(String(pad.id||'')));
  return wrapped.length?wrapped:pads;
}

/** Steam's own list of the controllers it handles, Pico left out: on the test console the browser API gives nothing
 *  and this list gave the right count (2) where the other stores said 5 (22/11/2026). */
export function steamControllerList(store:any=(globalThis as any).ControllerStore||(globalThis as any).opener?.ControllerStore):any[]|null {
  const list=store?.m_controllerList;
  if(!Array.isArray(list))return null;
  const hex=(value:unknown)=>typeof value==='number'?value.toString(16):String(value??'').replace(/^0x/i,'').toLowerCase();
  return list.filter(item=>item&&!(hex(item.unVendorID)==='2e8a'&&hex(item.unProductID).replace(/^0+/,'')==='c0'));
}

export function controllerCount():number {
  const counts:number[]=[];
  // Steam's own list first: Chromium shows a pad in navigator.getGamepads() only once it has been used
  // (two test consoles, 22/11/2026: « 1 manette(s) détectée(s) » with two pads, ControllerStore listing both).
  const steam=steamControllerList();
  if(steam&&steam.length)return Math.min(16,steam.length);
  const pads=realGamepads().length;
  if(pads)return Math.min(16,pads);
  counts.push(pads);
  const getters=[
    ()=>(globalThis as any).ControllerStore?.m_rgControllers,
    ()=>(globalThis as any).ControllerStore?.m_Controllers,
    ()=>(globalThis as any).ControllerStore?.m_controllerList,
    ()=>(globalThis as any).opener?.ControllerStore?.m_controllerList,
    ()=>(globalThis as any).SteamInputStore?.m_rgControllers,
  ];
  for(const getter of getters) {
    try {
      const value=getter();
      if(Array.isArray(value))counts.push(value.filter(Boolean).length);
      else if(value instanceof Map || value instanceof Set)counts.push(value.size);
    } catch {}
  }
  return Math.min(16,Math.max(0,...counts));
}

export function controllerNames(count:number):string[] {
  let names:string[]=[];
  for(const getter of [
    ()=>(globalThis as any).ControllerStore?.m_controllerList,
    ()=>(globalThis as any).opener?.ControllerStore?.m_controllerList,
  ]) {
    try {
      const value=getter();
      if(!Array.isArray(value)||!value.length)continue;
      names=[...value].filter(Boolean)
        .sort((left:any,right:any)=>Number(left?.nControllerIndex??99)-Number(right?.nControllerIndex??99))
        .map((item:any)=>String(item?.strName||'Manette').slice(0,80));
      break;
    } catch {}
  }
  try {
    if(!names.length)for(const pad of realGamepads())if(pad.connected)names.push(String(pad.id||'Manette').slice(0,80));
  } catch {}
  while(names.length<count)names.push(t('Manette {n}',{ n: names.length+1 }));
  // test machine, 30/12/2026: two « Xbox 360 Controller » could not be told apart.
  return distinctControllerNames(names).slice(0,count);
}

export function activeSteamControllerIndex():number|null {
  const stores=[
    ()=>(globalThis as any).ControllerStore,
    ()=>(globalThis as any).opener?.ControllerStore,
  ];
  for(const getter of stores) {
    try {
      const store=getter();
      const active=Number(store?.m_nLastValidActiveControllerIndex);
      const list=store?.m_controllerList;
      if(!Number.isInteger(active)||active<0||active>15||!Array.isArray(list))continue;
      const matched=list.find((item:any)=>Number(item?.nControllerIndex)===active);
      if(matched)return active;
    } catch {}
  }
  return null;
}

export function controllerOrder(order:number[],players:number,detected:number):number[] {
  const limit=Math.max(players,detected,1);
  const next=order.filter((value,index)=>Number.isInteger(value)&&value>=0&&value<limit&&order.indexOf(value)===index).slice(0,players);
  for(let value=0;next.length<players&&value<limit;value+=1)if(!next.includes(value))next.push(value);
  return next;
}

export function controllerMaximum(plan:ControllerPlan,layout:string):number {
  const selected=plan.layouts?.find(item=>item.id===layout);
  const layoutMaximum=Number(selected?.maxPlayers||0);
  const declared=plan.effectiveMaxLocalPlayers||plan.maxLocalPlayers||1;
  return Math.max(1,Math.min(plan.detected||1,layoutMaximum?Math.min(declared,layoutMaximum):declared));
}

export function controllerTopology(adapter:string,system:string|null,players:number,layout='standard'):string {
  if(adapter==='stella')return layout==='paddles'?t('{a} paddle(s) · deux contrôleurs par port Atari', { a: players }):layout==='driving'?t('{a} contrôleur(s) Driving · un par port Atari', { a: players }):layout==='auto'?t('Détection Stella · {a} joueur(s) demandé(s)', { a: players }):t('{a} joystick(s) · ports Atari gauche et droit', { a: players });
  if(adapter==='dolphin-emu')return system==='wii'?(layout==='gamecube'?t('{a} port(s) GameCube SDL · jeu Wii compatible requis', { a: players }):layout==='classic-controller'?t('{a} manette(s) classique(s) Wii émulée(s)', { a: players }):layout==='wiimote-nunchuk'?t('{a} Wiimote(s) + Nunchuk · mouvement réel non automatisé', { a: players }):t('{a} Wiimote(s) émulée(s) · pointeur au stick droit', { a: players })):t('{a} port(s) GameCube SDL · couche de lancement isolée', { a: players });
  if(adapter==='ryujinx')return layout==='switch-joycon-pair'?t('{a} paire(s) de Joy-Con · affectation SDL2 sauvegardée', { a: players }):t('{a} Pro Controller · affectation SDL2 sauvegardée', { a: players });
  if(players<=1)return t('Port principal · joueur 1');
  if(adapter==='pcsx2')return players>5?t('Deux Multitap PS2 · ports 1 et 2'):players>2?t('Multitap PS2 sur le port 1'):t('Deux ports DualShock 2');
  if(adapter==='rpcs3')return t('{a} ports PS3 SDL isolés', { a: players });
  if(adapter==='xemu')return t('{a} port(s) Xbox · affectation automatique Steam/SDL', { a: players });
  if(adapter==='duckstation')return players>5?t('Deux Multitap PlayStation · ports 1 et 2'):players>2?t('Multitap PlayStation sur le port 1'):t('Deux ports DualShock PlayStation');
  if(adapter==='mesen')return system==='nes'&&players>2?t('Four Score NES'):system==='snes'&&players>2?t('Super Multitap SNES'):system==='pcengine'?t('TurboTap PC Engine'):t('{a} ports {b}', { a: players, b: String(system||'console').toUpperCase() });
  if(adapter==='punes')return t('Deux ports NES · manettes nommées pour puNES');
  if(adapter==='rmg')return t('{a} port(s) N64 · manettes Steam dans l’ordre', { a: players });
  if(adapter==='retroarch')return t('{a} RetroPad · core explicitement sélectionné', { a: players });
  return t('{a} ports à vérifier dans {b}', { a: players, b: adapter||t('l’émulateur') });
}

export function ControllerArtwork({layout,pressed=[]}:{layout:string;pressed?:boolean[]}) {
  const on=(index:number)=>pressed[index]?'#7dffce':'#8aa5b7';
  const dpad=pressed.slice(12,16).some(Boolean)?'#7dffce':'#8aa5b7';
  if(layout==='wiimote'||layout==='wiimote-nunchuk')return <svg className="romdeck-controller-art" viewBox="0 0 180 92" role="img" aria-label={layout==='wiimote'?'Wiimote':t('Wiimote et Nunchuk')}>
    {layout==='wiimote-nunchuk'&&<><path d="M24 63 C10 44 16 18 32 14 C50 10 59 31 51 52 L45 73Z" fill="#c9d4dc" stroke="#6f8798" strokeWidth="3"/><circle cx="33" cy="36" r="9" fill={on(10)}/></>}
    <rect x={layout==='wiimote'?66:88} y="5" width="44" height="82" rx="12" fill="#e6edf2" stroke="#748c9c" strokeWidth="3"/>
    <circle cx={layout==='wiimote'?88:110} cy="22" r="7" fill={on(0)}/><circle cx={layout==='wiimote'?88:110} cy="63" r="6" fill={on(1)}/>
    <path d={`M${layout==='wiimote'?80:102} 40h16M${layout==='wiimote'?88:110} 32v16`} stroke={dpad} strokeWidth="5" strokeLinecap="round"/>
  </svg>;
  if(layout==='switch-joycon-pair')return <svg className="romdeck-controller-art" viewBox="0 0 180 92" role="img" aria-label={t('Paire de Joy-Con')}>
    <rect x="35" y="8" width="42" height="76" rx="20" fill="#28bde0" stroke="#0a718c" strokeWidth="3"/><rect x="103" y="8" width="42" height="76" rx="20" fill="#ef4c5c" stroke="#922632" strokeWidth="3"/>
    <circle cx="56" cy="31" r="10" fill={on(10)}/><circle cx="124" cy="58" r="10" fill={on(11)}/><circle cx="124" cy="24" r="5" fill={on(3)}/><circle cx="136" cy="35" r="5" fill={on(1)}/><circle cx="112" cy="35" r="5" fill={on(2)}/><circle cx="124" cy="46" r="5" fill={on(0)}/>
  </svg>;
  const gamecube=layout==='gamecube';
  return <svg className="romdeck-controller-art" viewBox="0 0 180 92" role="img" aria-label={gamecube?t('Manette GameCube'):layout==='switch-pro'?t('Pro Controller'):t('Manette')}>
    <path d="M35 22 C18 24 10 58 20 78 C25 89 38 87 49 68 L63 61 H117 L131 68 C142 87 155 89 160 78 C170 58 162 24 145 22 L118 29 H62Z" fill={gamecube?'#6654a3':'#253746'} stroke={gamecube?'#a795e1':'#68869a'} strokeWidth="3"/>
    <circle cx="58" cy="43" r="12" fill="#111d26"/><circle cx="58" cy="43" r="7" fill={on(10)}/><circle cx="122" cy="48" r={gamecube?9:6} fill={on(0)}/><circle cx="139" cy="38" r="6" fill={on(1)}/><circle cx="123" cy="31" r="6" fill={on(3)}/><circle cx="107" cy="39" r="6" fill={on(2)}/>
    <path d="M72 58h20M82 48v20" stroke={dpad} strokeWidth="6" strokeLinecap="round"/>
  </svg>;
}

export const CONTROLLER_FACES=['A','B','X','Y'] as const;
export function controllerFaceOrder(mapping:string):string[] {
  const presets:Record<string,string[]>={standard:['A','B','X','Y'],'swap-ab':['B','A','X','Y'],'swap-xy':['A','B','Y','X'],'swap-both':['B','A','Y','X']};
  if(presets[mapping])return [...presets[mapping]];
  const values=mapping.startsWith('face:')?mapping.slice(5).split(','):[];
  return values.length===4&&new Set(values).size===4&&values.every(value=>CONTROLLER_FACES.includes(value as any))?values:['A','B','X','Y'];
}
export function cycleControllerFace(mapping:string,logical:number):string {
  const values=controllerFaceOrder(mapping),current=CONTROLLER_FACES.indexOf(values[logical] as any);
  const next=CONTROLLER_FACES[(current+1)%CONTROLLER_FACES.length],occupied=values.indexOf(next);
  [values[logical],values[occupied]]=[values[occupied],values[logical]];
  return `face:${values.join(',')}`;
}

// First enabled control of a settings section, stopping at the next heading;
// an empty section keeps the focus on its jump button.
export function firstSectionControl(heading:HTMLElement|null|undefined):HTMLElement|null {
  for(let node=heading?.nextElementSibling;node&&node.tagName!=='H3';node=node.nextElementSibling){
    const control=(node as HTMLElement).matches?.('button:not(:disabled),input,textarea')?node as HTMLElement
      :node.querySelector<HTMLElement>('button:not(:disabled),input,textarea');
    if(control)return control;
  }
  return null;
}

export function optionalReasonLabel(reason:string) {
  if(reason==='emulator_internal_hle_fallback')return t('l’émulateur a un remplacement intégré');
  if(reason==='conditional_on_documented_case')return t('utile seulement dans un cas documenté');
  if(reason==='documented_optional_in_source_profile')return t('facultatif selon le profil de l’émulateur');
  if(reason==='source_declared_optional')return t('déclaré facultatif par la source');
  return 'facultatif';
}

// GSH date facts on system assets, in plain French; unknown codes stay visible as sent.
export function assetDateKindLabel(kind:string){
  return ({catalogDate:t('Date documentée (catalogue)'),buildDate:t('Compilation'),releasedAt:t('Sortie'),
    sourcePublishedAt:t('Publication sur la source'),profiledAt:t('Profil de l’émulateur relevé le')} as Record<string,string>)[kind]||kind;
}
export function assetDatePrecisionLabel(precision?:string){
  if(!precision||precision==='day')return '';
  return ({month:t(' (au mois)'),year:t(' (à l’année)'),source_rounded_estimate:t(' (estimation arrondie par la source)')} as Record<string,string>)[precision]||` (${precision})`;
}
export function assetDateMeaningLabel(meaning?:string){
  if(!meaning)return t('sens non précisé');
  return ({emulator_profile_observation_date:t('date d’observation du profil, pas la date du fichier'),
    dat_catalogued_date_release_or_build_unspecified:t('date du catalogue, sortie ou compilation non précisée')} as Record<string,string>)[meaning]||meaning;
}

export const ASSET_CODE_LABELS:Record<string,string>={
  user_import:t('import de votre propre fichier'),unverified:t('non vérifiée'),verified:t('vérifiée'),direct_download:t('téléchargement direct'),provider_download:t('téléchargement fournisseur'),
  allowed:t('autorisée'),denied:'interdite',forbidden:'interdite',unknown:t('non établie'),
  emulator_system_directory:t('dossier système de l’émulateur'),emulator_data_directory:t('dossier de données de l’émulateur'),
  bios_directory:t('dossier BIOS'),rom_directory:t('dossier des jeux'),save_directory:t('dossier de sauvegardes'),
};
export function assetCodeLabel(value:string|undefined|null,empty:string){return value?(ASSET_CODE_LABELS[value]||value):empty;}

export const BIOS_GROUP_LABELS:Record<string,string>={regional_bios_alternatives:t('BIOS régional'),'ps-bios':t('BIOS PlayStation'),
  'switch-system-firmware':t('firmware Switch'),ipl:t('ROM de démarrage (IPL)'),font:t('ROM de police')};
export function biosGroupLabel(id:string){return BIOS_GROUP_LABELS[id]||String(id||'').replace(/[_-]+/g,' ');}
