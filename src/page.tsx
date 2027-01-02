import { ButtonItem, Focusable, TextField, ToggleField } from '@decky/ui';
import { initialSetupFocus } from './controllerLabels'; import { storeEmptyState } from './sheetLines';
import { widenCalibration } from './stickCalibration';
import { callNavigation, romdeckLegend, shortSystemName } from './legend';
import { DISCOVER_DEFAULT_SORT, orderStoreFacets } from './discoverOrder';
import { FileSelectionType, openFilePicker } from '@decky/api';
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { rpc, readyOverview, DiscSet, SystemAssetType, MissingRomSearch, DecklinkInviteReadiness, CatalogEntry, Config, ControllerPlan, CoreComponent, CoreComponentPreview, EmulatorInstallPreview, EmulatorUpdatePreview, GameEmulatorOptions, GameSaves, GameVersionCompatibility, Job, Overview, PluginUpdateStatus, Readiness, Rom, Release, SaveRestorePreview, SteamPreview, StoreAcquisitionPreview, StoreDetail, StoreFacet, StoreInstallPreview, StoreStatus, StoreSupplementPage, StoreSupplementPreview, SystemAsset, SystemAssetImportPreview, SystemAssetInstallPreview, SystemInfo, SystemRetroarchOptions, UninstallPreview, DownloadCleanupPreview, BackupCleanupPreview, DefaultLocations, SaveLocations, SettingsImportPreview, GamelistImportPreview } from './rpc';
import { DownloadsTab } from './downloadsTab';
import { SystemsTab } from './systemsTab';
import { SettingsTab, ListKey } from './settingsTab';
import { GameDetail, useGameDetailLoad } from './gameDetail';
import { CatalogDetail, useCatalogDetailLoad } from './catalogDetail';
import { Action } from './uiControls';import { SetupPrompt } from './setupPrompt'; import { useErrorBannerDismiss } from './uiControls';
import { PublicLobbyList } from './publicLobbies'; import { RommShelf, rommBack } from './romm';
import { createOrRepairSteamShortcut, exactExternalShortcut, linkExternalSteamShortcut, removeManagedSteamShortcut, runSteamShortcut, syncMissingSteamArtwork, waitForRunningShortcut } from './steamBridge';
import { useDetailFocus } from './detailFocus';
import { BUTTON_LB, BUTTON_LT, BUTTON_RB, BUTTON_RT, BUTTON_Y, focusControllerElement, focusTimeout, pressControl, rememberControllerFocus, restoreControllerFocus, useControllerNavigation, useControllerShortcuts, firstFocusTarget, ACTIONABLE } from './controllerNavigation';
import { bindSteamHeaderClearance } from './steamHeaderClearance';
import { removeRomdeckCollections, syncRomdeckCollections } from './steamCollections';
import { setMainMenuEntry } from './steamMainMenuEntry';
import { coverBackdrop, formatCount, formatReleaseDate } from './storeCards';import { groupVariants, readableTitle } from './romTitle';
import { useHomeFacets, useOpenOnChosenConsole } from './facetEffects'; import { mergedButtons, onChange, useSteamButtonTest } from './steamButtonTest';
import { language as uiLanguage, observeBackendText, refreshLanguage, t, tn, tx } from './i18n';
import { errorText, jobDetailLabel, jobErrorSummary, jobIndeterminate, jobKindLabel, jobStatusLine, relativeAge } from './jobLabels';

import { PageStyle, usePageLook } from './look'; import { NavWords } from './navWords';
import { useCardReveal } from './cardReveal'; import { useLaunchErrorInView, useScanCompletionReload } from './pageEffects';
import { filterSystems, SystemView } from './systemFilter';
import { FocusTitle, PagingBar, useLibraryCount } from './pagingParts'; import { HomeSuggestions } from './homeSuggestions';
import { copyProviderDiagnostic, BIOS_CHOICES_PER_PAGE, SYSTEM_ASSET_PAGE, LIBRARY_PAGE_SIZE, LETTERS, STORE_DETAIL_CACHE_MS, STORE_DETAIL_CACHE_SIZE, Tab, TABS, Text, MultiText, FilterRow, Toggle, ValueList, Choice, VitaFirmwareBlock, DetailGroup, STORE_FILTERS_KEY, StoredStoreFilters, storedStoreFilters, decklinkInstalled, DETAIL_GROUPS_KEY, storedDetailGroups, hideBrokenCover, prettyBytes, storePreviewControlClass, supplementControlClass, systemAssetSourceLabel, coverHue, CoverFallback, LocalCover, VersionCompatibilityPanel, controllerCount, realGamepads, controllerNames, activeSteamControllerIndex, controllerOrder, controllerMaximum, controllerTopology, ControllerArtwork, CONTROLLER_FACES, controllerFaceOrder, cycleControllerFace, firstSectionControl, optionalReasonLabel, assetDateKindLabel, assetDatePrecisionLabel, assetDateMeaningLabel, ASSET_CODE_LABELS, assetCodeLabel, BIOS_GROUP_LABELS, biosGroupLabel, useStoreLink } from './pageParts';
export { ControllerArtwork } from './pageParts';

// Set by the Quick Access panel just before it navigates here: open this game's sheet
// with the controller on its play action. Consumed once by the page.
let pendingResumeRomId='',pendingSetupRomId='',setupFromSteam=false;// setup: « Configurer les manettes » from the Steam page (27/11/2026)
export function requestResume(romId:string,setup=false){pendingResumeRomId=String(romId||'').slice(0,64);pendingSetupRomId=setup?pendingResumeRomId:'';}

export function RomdeckPage() {
  const rootRef=useRef<HTMLDivElement>(null);useState(()=>refreshLanguage()); // Steam's language read again on opening
  // Backend messages (readiness, checks, refusals) follow the Steam language too.
  useEffect(()=>observeBackendText(rootRef.current),[]);
  const layoutRef=useRef<HTMLDivElement>(null);
  const settingsBackRef=useRef<(()=>boolean)|null>(null);
  useControllerNavigation(layoutRef);useCardReveal(rootRef);const fromStoreLink=useStoreLink({ open:(card)=>{setTab('Découvrir');setSelectedRom(null);setReleases([]);setStoreDetail(null);setSelectedCatalog(card);}, focusInstall:()=>{const target=layoutRef.current?.querySelector<HTMLElement>('.romdeck-primary-action:not(.romdeck-action-disabled)')||firstFocusTarget(layoutRef.current,['romdeck-primary-action']);if(target)focusControllerElement(target);} });// T-STORE: storeLinkHook.ts
  const shortcutRef=useRef<(button:number,target:HTMLElement)=>boolean>(()=>false);
  useControllerShortcuts(layoutRef,shortcutRef);
  // Older builds let focus scroll Steam's own overflow:hidden containers. Restore any
  // such offset once on mount; ROMDeck now scrolls inside its root only.
  useEffect(()=>{
    for(let node=rootRef.current?.parentElement;node;node=node.parentElement){
      try{if(node.scrollTop>0&&getComputedStyle(node).overflowY==='hidden')node.scrollTop=0;}catch{}
    }
  },[]);
  useEffect(()=>bindSteamHeaderClearance(rootRef.current),[]);
  const [tab,setTab]=useState<Tab>('Accueil');
  const [overview,setOverview]=useState<Overview|null>(null);
  const [config,setConfig]=useState<Config|null>(null);
  const [systems,setSystems]=useState<SystemInfo[]>([]);
  // Cards name the console (« Tiger Game.com »), not its identifier (« GAMECOM »).
  const systemName=(id?:string|null)=>id?(systems.find(item=>item.id===id)?.name||id.toUpperCase()):'';
  const [library,setLibrary]=useState<Rom[]>([]);
  const [libraryTotal,setLibraryTotal]=useState(0);
  const [recentGames,setRecentGames]=useState<Rom[]>([]);
  // Home « Récemment ajoutés »: a game just installed appeared nowhere until launched once.
  const [addedGames,setAddedGames]=useState<Rom[]>([]);
  const [catalog,setCatalog]=useState<CatalogEntry[]>([]);
  const catalogTiles=useMemo(()=>groupVariants(catalog),[catalog]);// one tile per game, dumps chosen on the sheet
  const [storeStatus,setStoreStatus]=useState<StoreStatus|null>(null);
  const [storeFacets,setStoreFacets]=useState<StoreFacet[]>([]);
  const [storeRegions,setStoreRegions]=useState<StoreFacet[]>([]);
  const [storeLanguages,setStoreLanguages]=useState<StoreFacet[]>([]);
  const [storeSources,setStoreSources]=useState<StoreFacet[]>([]);
  const [storeGenres,setStoreGenres]=useState<StoreFacet[]>([]);
  const [facetOffset,setFacetOffset]=useState(0);
  // Read at each opening of the page, not once per plugin load (test machine, 18/11/2026).
  const [storedFilters]=useState(storedStoreFilters);
  const [region,setRegion]=useState(storedFilters.region);
  const [language,setLanguage]=useState(storedFilters.language);
  const [storeSource,setStoreSource]=useState(storedFilters.source);
  const [storeGenre,setStoreGenre]=useState(storedFilters.genre);
  const [storeSort,setStoreSort]=useState<'title'|'title_desc'|'variants'>(storedFilters.sort);
  const [hasCandidates,setHasCandidates]=useState(storedFilters.candidates);
  const [advancedFiltersOpen,setAdvancedFiltersOpen]=useState(false);
  const [regionOffset,setRegionOffset]=useState(0);
  const [languageOffset,setLanguageOffset]=useState(0);
  const [sourceOffset,setSourceOffset]=useState(0);
  const [genreOffset,setGenreOffset]=useState(0);
  const [storeTotal,setStoreTotal]=useState(0);
  const [storeDetail,setStoreDetail]=useState<StoreDetail|null>(null);
  const [storeError,setStoreError]=useState(''),[catalogLoading,setCatalogLoading]=useState(false),[storePageFailed,setStorePageFailed]=useState(false);// field report 30/12/2026, point 9
  // Facets (consoles) have their own error: the grid effect clears storeError when no
  // console is chosen, which hid « GameSourceHub unavailable » on a first visit (test machine, 16/11/2026).
  const [storeFacetError,setStoreFacetError]=useState('');
  const [selectedScreenshot,setSelectedScreenshot]=useState<{url:string;index:number}|null>(null);
  const [storePageOffline,setStorePageOffline]=useState(false);
  const [storePageStale,setStorePageStale]=useState(false);
  const [selectedRom,setSelectedRom]=useState<Rom|null>(null);
  const [selectedCatalog,setSelectedCatalog]=useState<CatalogEntry|null>(null);
  const [readiness,setReadiness]=useState<Readiness|null>(null);
  const [controllers,setControllers]=useState(0);
  const [controllerPlan,setControllerPlan]=useState<ControllerPlan|null>(null);
  const [gameEmulators,setGameEmulators]=useState<GameEmulatorOptions|null>(null);
  const [launchSetup,setLaunchSetup]=useState(false);
  const [hasDecklink]=useState(decklinkInstalled);
  // Audit R-12: the controller dialog opens on a short screen; tests, calibration, buttons,
  // reusable profile and identification sit behind « Options avancées ».
  const [launchAdvanced,setLaunchAdvanced]=useState(false);
  // test console visual pass, 12/12/2026: a section opened once (« Steam et DeckLink ») stayed open on every page since; the
  // sections open folded each time ROMDeck opens, except one with something to fix (« Prérequis » when not launchable).
  const [detailGroups,setDetailGroups]=useState<string[]>([]);
  const toggleDetailGroup=useCallback((id:string)=>{
    setDetailGroups(current=>current.includes(id)?current.filter(item=>item!==id):[...current,id]);
    for(const delay of [0,100])focusTimeout(()=>focusControllerElement(gameDetailRef.current?.querySelector<HTMLElement>(`.romdeck-detail-group-${id}`)||null),delay);
  },[]);
  const [launchPlayers,setLaunchPlayers]=useState(1);
  const [launchOrder,setLaunchOrder]=useState<number[]>([0]);
  const [launchLayout,setLaunchLayout]=useState('standard');
  const [launchLayouts,setLaunchLayouts]=useState<string[]>(['standard']);
  const [launchMappings,setLaunchMappings]=useState<string[]>(['standard']);
  const [launchTunings,setLaunchTunings]=useState<{deadzone:number;invertY:boolean;rumble:boolean}[]>([{deadzone:10,invertY:false,rumble:false}]);
  const [controllerTestPlayer,setControllerTestPlayer]=useState<number|null>(null);
  const [controllerTestButtons,setControllerTestButtons]=useState<boolean[]>([]);
  const [controllerTestAxes,setControllerTestAxes]=useState<number[]>([]);
  const [controllerCalibrating,setControllerCalibrating]=useState<number|null>(null);
  const [controllerCalibration,setControllerCalibration]=useState<Record<number,{min:number[];max:number[]}>>({});
  const [controllerDeviceNotice,setControllerDeviceNotice]=useState('');
  const [controllerPresetAvailable,setControllerPresetAvailable]=useState(false);
  const [launchControllerMode,setLaunchControllerMode]=useState<'romdeck'|'existing'>('existing');
  const [controllerProbePlayer,setControllerProbePlayer]=useState<number|null>(null);
  const [controllerVerified,setControllerVerified]=useState<number[]>([]);
  const [controllerProbeStatus,setControllerProbeStatus]=useState('');
  const [pluginUpdate,setPluginUpdate]=useState<PluginUpdateStatus|null>(null);
  // Audit U-04: the check used to print raw JSON in the message banner.
  const [updateConfirm,setUpdateConfirm]=useState(false);
  const [systemAssets,setSystemAssets]=useState<SystemAsset[]>([]);
  const [systemAssetMine,setSystemAssetMine]=useState(true);
  const [systemAssetPage,setSystemAssetPage]=useState<{kind:SystemAssetType;offset:number;total:number}|null>(null);
  const [systemAssetPlans,setSystemAssetPlans]=useState<Record<string,SystemAssetInstallPreview>>({});
  const [systemAssetImportPlans,setSystemAssetImportPlans]=useState<Record<string,SystemAssetImportPreview>>({});

  // After a preview replaces the button that was pressed, move to the first
  // control that exists among the given classes (next step, else cancel).
  // 21/11/2026 (test console pass): the Library opened on its filters, the first game four presses down; A on
  // « Bibliothèque » now lands on the first game once the list is there.
  const focusAfterLoad=(classes:string[])=>{
    for(const delay of [150,450,1000])focusTimeout(()=>{
      const target=firstFocusTarget(layoutRef.current,classes);
      if(target&&!layoutRef.current?.querySelector('.romdeck-grid')?.contains(document.activeElement))focusControllerElement(target);
    },delay);
  };
  const focusFirstAvailable=(classes:string[])=>{
    for(const delay of [0,100,300])focusTimeout(()=>{
      const target=firstFocusTarget(layoutRef.current,classes);
      if(target)focusControllerElement(target);
    },delay);
  };

  const pageStoreFacet=(next:number,targetClass:string,setter:(value:number)=>void)=>{
    setter(next);
    for(const delay of [0,100,300,800])focusTimeout(()=>{
      const target=layoutRef.current?.querySelector<HTMLElement>(`.${targetClass}`);
      if(target)focusControllerElement(target);
    },delay);
  };
  const [emulatorInstallPlan,setEmulatorInstallPlan]=useState<EmulatorInstallPreview|null>(null);
  const [emulatorUpdatePlan,setEmulatorUpdatePlan]=useState<EmulatorUpdatePreview|null>(null);
  const [steamPreview,setSteamPreview]=useState<SteamPreview|null>(null);
  const [steamRemoveConfirm,setSteamRemoveConfirm]=useState(false);
  const [uninstallPreview,setUninstallPreview]=useState<UninstallPreview|null>(null);
  // Whole multi-disc set: one preview per present disc, removed after the playlist.
  const [uninstallSet,setUninstallSet]=useState<UninstallPreview[]>([]);
  const [gameSaves,setGameSaves]=useState<GameSaves|null>(null);
  const [saveRestorePreview,setSaveRestorePreview]=useState<SaveRestorePreview|null>(null);
  const [releases,setReleases]=useState<Release[]>([]);
  const [storeInstallPlans,setStoreInstallPlans]=useState<Record<string,StoreInstallPreview>>({});
  const [storeAcquisitionPlans,setStoreAcquisitionPlans]=useState<Record<string,StoreAcquisitionPreview>>({});
  // Multi-disc editions (GameSourceHub 0.1.324): one preview per disc, one consent for the set.
  const storeDetailCache=useRef(new Map<string,{at:number;value:StoreDetail}>());
  const playIntentRef=useRef('');
  const playLaunchRef=useRef('');
  const [storeSupplements,setStoreSupplements]=useState<Record<string,StoreSupplementPage>>({});
  const [storeSupplementPreviews,setStoreSupplementPreviews]=useState<Record<string,StoreSupplementPreview>>({});
  const [selectedReleaseSources,setSelectedReleaseSources]=useState<Record<string,string>>({});
  const [libraryQuery,setLibraryQuery]=useState('');
  const [storeQuery,setStoreQuery]=useState('');
  const [system,setSystem]=useState('');
  const [librarySystem,setLibrarySystem]=useState('');
  const [libraryPresence,setLibraryPresence]=useState<''|'missing'|'uninstalled'>('');
  const [libraryQuick,setLibraryQuick]=useState('');
  const [letterOffset,setLetterOffset]=useState(0);
  const [libraryFacetOffset,setLibraryFacetOffset]=useState(0);
  const [storeSystem,setStoreSystem]=useState(storedFilters.system);
  const [lastStoreSystem,setLastStoreSystem]=useState(storedFilters.last||storedFilters.system);
  const [systemQuery,setSystemQuery]=useState('');
  const [systemViewChoice,setSystemView]=useState<SystemView>('games');
  const [offset,setOffset]=useState(0);
  const [error,setError]=useState('');
  const [message,setMessage]=useState('');
  // 21/11/2026 (test console): a confirmation stayed over the page title until the next action.
  useEffect(()=>{if(!message)return;const timer=window.setTimeout(()=>setMessage(''),8000);return()=>window.clearTimeout(timer);},[message]);
  const [busy,setBusy]=useState(false);
  const [path,setPath]=useState('');
  const [installText,setInstallText]=useState('');
  const [downloadRootText,setDownloadRootText]=useState('');
  const [defaultLocations,setDefaultLocations]=useState<DefaultLocations|null>(null);
  const [saveLocations,setSaveLocations]=useState<SaveLocations|null>(null);
  const [retroarchSaveText,setRetroarchSaveText]=useState('');
  const [catalogUrl,setCatalogUrl]=useState('');
  const [emulatorText,setEmulatorText]=useState('');
  const [emulatorArgs,setEmulatorArgs]=useState('');
  const [sourcePin,setSourcePin]=useState('');
  // Name of the pinned source once the catalogue has told it (its id otherwise).
  const [resultFocusIndex,setResultFocusIndex]=useState(0);
  const [restoreResultFocus,setRestoreResultFocus]=useState(false);
  const [systemReturnId,setSystemReturnId]=useState('');
  const currentRequest=useRef(0);
  const systemDetailRef=useRef<HTMLDivElement>(null);
  const gameDetailRef=useRef<HTMLDivElement>(null);
  const launchSetupRef=useRef<HTMLDivElement>(null);
  const launchReturnFocusRef=useRef<HTMLElement|null>(null);
  const updateConfirmRef=useRef<HTMLDivElement>(null);
  const updateReturnFocusRef=useRef<HTMLElement|null>(null);
  const steamRemoveConfirmRef=useRef<HTMLDivElement>(null);
  const steamRemoveReturnFocusRef=useRef<HTMLElement|null>(null);
  const screenshotDialogRef=useRef<HTMLDivElement>(null);
  const screenshotReturnFocusRef=useRef<HTMLElement|null>(null);
  const inlinePreviewReturnFocusRef=useRef<HTMLElement|null>(null);
  const inlinePreviewReturnFocusSelectorRef=useRef('');
  const supplementCloseFocusRef=useRef('');
  const homeResumeFocused=useRef(false);
  useEffect(()=>{
    const romId=pendingResumeRomId;pendingResumeRomId='';
    if(!romId)return;
    homeResumeFocused.current=true;
    rpc.libraryItem(romId).then(rom=>{if(!rom||!rom.id)return;playIntentRef.current=rom.id;setTab('Bibliothèque');chooseLibrary(rom,0);}).catch(()=>{});
  },[]);
  useEffect(()=>{if(controllerPlan&&selectedRom&&pendingSetupRomId===selectedRom.id){pendingSetupRomId='';setupFromSteam=true;openLaunchSetup();}},[controllerPlan,selectedRom?.id]);
  const browseSystem=tab==='Découvrir'?storeSystem:librarySystem;
  const browseQuery=tab==='Découvrir'?storeQuery:libraryQuery;
  const {results:systemResults,counts:systemCounts,view:systemView}=filterSystems(systems,systemQuery,systemViewChoice);
  // Ergonomics B7: the home showed the same games in « Reprendre » and right below in « Récemment ajoutés ».
  const addedShown=addedGames.filter(game=>!recentGames.slice(0,3).some(item=>item.id===game.id)).slice(0,6);
  const libraryPlatforms=systems.filter(item=>(item.game_count||0)>0).map(item=>({...item,label:item.name,count:item.game_count||0}));
  const currentSystemInfo=systems.find(item=>item.id===system);
  // RetroArch core tools only where the console declares RetroArch (not Switch, Wii U…).
  const systemUsesRetroarch=!!currentSystemInfo?.emulators.includes('retroarch');

  const closeError=useCallback(()=>{
    setError('');
    for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(
      layoutRef.current?.querySelector<HTMLElement>('.romdeck-nav .romdeck-active')||null),delay);
  },[]);

  useErrorBannerDismiss(error,setError,layoutRef);
  const rememberInlinePreviewFocus=(className:string)=>{
    inlinePreviewReturnFocusRef.current=layoutRef.current?.ownerDocument.activeElement as HTMLElement|null;
    inlinePreviewReturnFocusSelectorRef.current=className;
  };

  const cancelInlinePreview=useCallback((clear:()=>void)=>{
    clear();setMessage('');
    for(const delay of [0,100,300,800,1200])focusTimeout(()=>{
      const target=layoutRef.current?.querySelector<HTMLElement>(`.${inlinePreviewReturnFocusSelectorRef.current}`)
        ||inlinePreviewReturnFocusRef.current;
      try{target?.focus({preventScroll:false});target?.scrollIntoView({block:'nearest',inline:'nearest'});}catch{}
      focusControllerElement(target);
    },delay);
  },[]);

  const closeLaunchSetup=useCallback(()=>{
    setLaunchSetup(false);if(setupFromSteam){setupFromSteam=false;callNavigation('NavigateBack');return;}// opened from the Steam page: back to it
    const target=launchReturnFocusRef.current;
    focusTimeout(()=>focusControllerElement(target),0);
  },[]);

  const openLaunchSetup=useCallback(()=>{
    launchReturnFocusRef.current=layoutRef.current?.ownerDocument.activeElement as HTMLElement|null;
    setLaunchSetup(true);
  },[]);

  const closeUpdateConfirm=useCallback(()=>{
    setUpdateConfirm(false);
    const target=updateReturnFocusRef.current;
    for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(target),delay);
  },[]);

  const openUpdateConfirm=useCallback(()=>{
    updateReturnFocusRef.current=layoutRef.current?.ownerDocument.activeElement as HTMLElement|null;
    setUpdateConfirm(true);
  },[]);

  const openSteamRemoveConfirm=useCallback(()=>{
    steamRemoveReturnFocusRef.current=layoutRef.current?.ownerDocument.activeElement as HTMLElement|null;
    setSteamRemoveConfirm(true);
  },[]);

  const closeSteamRemoveConfirm=useCallback(()=>{
    setSteamRemoveConfirm(false);
    const target=steamRemoveReturnFocusRef.current;
    for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(target),delay);
  },[]);

  const closeScreenshot=useCallback(()=>{
    setSelectedScreenshot(null);
    const target=screenshotReturnFocusRef.current;
    for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(target),delay);
  },[]);

  const openScreenshot=useCallback((url:string,index:number)=>{
    screenshotReturnFocusRef.current=layoutRef.current?.ownerDocument.activeElement as HTMLElement|null;
    setSelectedScreenshot({url,index});
  },[]);

  // One reload of the visible page per completed action. The page used to depend on the
  // message itself, written twice per action, and the Store facets reloaded with it: two GSH
  // calls for a SHA-256 check or a core choice (audit P-01, 17/11/2026).
  const [dataVersion,setDataVersion]=useState(0);
  const perform=useCallback(async (fn:()=>Promise<unknown>,success=t('Opération demandée'))=>{
    const focusLocator=rememberControllerFocus(layoutRef.current);
    setBusy(true);setError('');setMessage('');
    try { const result=await fn(); setMessage(typeof result==='string'?result:success); setDataVersion(value=>value+1); return result; }
    catch(e) { setError(errorText(e)); return null; }
    finally {setBusy(false);restoreControllerFocus(layoutRef.current,focusLocator);}
  },[]);
  // Called by the Downloads tab (audit R-17): it no longer reaches into the page's state.
  const openInstalledRom=async(romId:string)=>{
    const rom=await rpc.libraryItem(romId);setSelectedRom(rom);setSelectedCatalog(null);
    setSourcePin(rom.preferred_source_id||'');setTab('Bibliothèque');return t('Jeu installé ouvert');
  };
  const openSystemConfiguration=(id:string)=>{
    setSystemReturnId(id);setSystem(id);setEmulatorInstallPlan(null);setEmulatorUpdatePlan(null);setTab('Systèmes');
  };

  const pickerStart=(value:string,fallback='/home/deck')=>{
    const clean=value.split('\n').map(item=>item.trim()).find(Boolean)||fallback;
    if(!clean.startsWith('/'))return fallback;
    const last=clean.lastIndexOf('/');
    return last>0&&clean.slice(last+1).includes('.')?clean.slice(0,last):clean;
  };
  const chooseFolder=async(label:string,current:string,apply:(value:string)=>void,append=false)=>{
    const returnFocus=layoutRef.current?.ownerDocument.activeElement as HTMLElement|null;
    await perform(async()=>{
      let selected:any;
      try { selected=await openFilePicker(FileSelectionType.FOLDER,pickerStart(current),false,true,undefined,undefined,false,true,1); }
      catch(error) { if(/cancel/i.test(String(error)))return t('Sélection annulée'); throw error; }
      const chosen=String(selected?.realpath||selected?.path||'').trim();
      if(!chosen)return t('Sélection annulée');
      if(append){
        const values=current.split('\n').map(item=>item.trim()).filter(Boolean);
        apply([...values.filter(item=>item!==chosen),chosen].join('\n'));
      }else apply(chosen);
      return t('{a} sélectionné : {b}', { a: label, b: chosen });
    });
    for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(returnFocus),delay);
  };
  const chooseFile=async(label:string,current:string,apply:(value:string)=>void)=>{
    const returnFocus=layoutRef.current?.ownerDocument.activeElement as HTMLElement|null;
    await perform(async()=>{
      let selected:any;
      // Decky's picker lists a link to a folder (~/Applications on EmuDeck) as a file: A on it
      // picked the folder (test console, 22/11/2026). A folder reopens the picker inside it.
      let start=pickerStart(current),chosen='';
      for(let round=0;round<4&&!chosen;round++){
        try { selected=await openFilePicker(FileSelectionType.FILE,start,true,false,undefined,undefined,false,true,1); }
        catch(error) { if(/cancel/i.test(String(error)))return t('Sélection annulée'); throw error; }
        const picked=String(selected?.path||selected?.realpath||'').trim();
        if(!picked)return t('Sélection annulée');
        const kind=await rpc.pickedPathKind(picked).catch(()=>({kind:'file',path:picked}));
        if(kind.kind==='dir'&&kind.path)start=kind.path;
        else chosen=String(selected?.realpath||picked).trim();
      }
      if(!chosen)return t('Sélection annulée');
      apply(chosen);return t('{a} sélectionné : {b}', { a: label, b: chosen });
    });
    for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(returnFocus),delay);
  };

  const loadOverview=useCallback(async()=>{
    const [h,c,s,u,recent,added]=await Promise.all([rpc.health().then(readyOverview),rpc.settings(),rpc.systems(),rpc.updateStatus(),rpc.recentGames(6),rpc.recentlyAdded(9).catch(()=>[] as Rom[])]);
    setOverview(h);setConfig(c);setSystems(s);
    setRecentGames(recent);setAddedGames(added);
    setPluginUpdate(u);
    setInstallText(c.install_root);setCatalogUrl(c.catalog_url);
    setDownloadRootText(c.download_root||'');rpc.defaultLocations().then(setDefaultLocations).catch(()=>{});rpc.saveLocations().then(value=>{setSaveLocations(value);setRetroarchSaveText(value.retroarch_save_root);}).catch(()=>{});
  },[]);
  useEffect(()=>{loadOverview().catch(e=>setError(errorText(e)));},[loadOverview]);
  useScanCompletionReload(tab==='Accueil',useCallback(async()=>{await loadOverview();setDataVersion(value=>value+1);},[loadOverview]));useLaunchErrorInView(launchSetup,error,launchSetupRef);// field report 30/12/2026, points 14 and 5 (.dol: the error in view)

  // A new tab starts at its top. ROMDeck scrolls inside its own root: Steam's shared
  // `.BasicUI` container is no longer written to (audit C-04, 18/11/2026), another plugin
  // scrolling it (TabMaster, Junk-Store) would not expect ROMDeck to reset it.
  useEffect(()=>{
    const root=rootRef.current,win=root?.ownerDocument.defaultView;if(!root||!win)return;
    const reset=()=>{if(root.isConnected&&root.scrollTop>0)root.scrollTop=0;};
    const handles=[0,50,150].map(delay=>win.setTimeout(reset,delay));
    return()=>handles.forEach(handle=>win.clearTimeout(handle));
  },[tab]);

  useEffect(()=>{
    if(tab!=='Accueil'||!recentGames.length||homeResumeFocused.current)return;
    homeResumeFocused.current=true;
    const handles=[0,100,300].map(delay=>focusTimeout(()=>focusControllerElement(
      layoutRef.current?.querySelector<HTMLElement>('.romdeck-resume-first')||null),delay));
    return()=>handles.forEach(handle=>window.clearTimeout(handle));
  },[tab,recentGames.length]);

  useEffect(()=>{
    // A direct plugin-route open can mount outside Steam's current navigation
    // tree and otherwise leave a fully visible page with no controller focus.
    const handles=[0,100,300,800].map(delay=>focusTimeout(()=>{
      const root=layoutRef.current;
      const active=root?.ownerDocument.activeElement as HTMLElement|null;
      if(active&&root?.contains(active))return;
      focusControllerElement(root?.querySelector<HTMLElement>('.romdeck-resume-first')
        ||root?.querySelector<HTMLElement>('.romdeck-nav .romdeck-active')||null);
    },delay));
    return()=>handles.forEach(handle=>window.clearTimeout(handle));
  },[]);

  useEffect(()=>{
    // Audit v3 O-02: Steam announces each controller; a 10 s tick stays as a safety net.
    const update=()=>setControllers(controllerCount());
    update();const handle=setInterval(update,10000);
    window.addEventListener('gamepadconnected',update);window.addEventListener('gamepaddisconnected',update);
    return ()=>{clearInterval(handle);window.removeEventListener('gamepadconnected',update);window.removeEventListener('gamepaddisconnected',update);};
  },[]);

  useEffect(()=>{
    if(tab!=='Systèmes'||!system)return;
    let first=0,second=0;
    first=requestAnimationFrame(()=>{second=requestAnimationFrame(()=>{
      const detail=systemDetailRef.current;
      const target=detail?.querySelector<HTMLElement>('button:not(:disabled):not([aria-disabled="true"]),[role="button"]:not([aria-disabled="true"])')||null;
      focusControllerElement(target);
    });});
    return()=>{cancelAnimationFrame(first);cancelAnimationFrame(second);};
  },[tab,system]);

  useDetailFocus(selectedRom?.id||selectedCatalog?.id||'',gameDetailRef);

  // "Reprendre" means play: once this game's readiness says it can launch,
  // put the controller on its play action instead of the sheet's back button.
  useEffect(()=>{
    const wanted=playIntentRef.current;
    if(!wanted||!selectedRom||selectedRom.id!==wanted||!readiness||!controllerPlan)return;
    playIntentRef.current='';
    if(!readiness.launchable)return;
    for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(
      gameDetailRef.current?.querySelector<HTMLElement>('.romdeck-play-action')||null),delay);
    // Audit R-06: Home « Reprendre » goes all the way to the game when no choice is left.
    // The Quick Access panel and a launch notice only open the sheet (their promise:
    // nothing starts without a press on « Jouer »).
    const launch=playLaunchRef.current===wanted;playLaunchRef.current='';
    if(launch&&quickPlay)void perform(()=>launchSelectedGame(false));
    else if(launch){launchReturnFocusRef.current=gameDetailRef.current?.querySelector<HTMLElement>('.romdeck-play-action')||null;setLaunchSetup(true);}// 30/12/2026: « Rejouer » does what « Jouer » does on the sheet
  },[selectedRom,readiness,controllerPlan]);

  const closeGameDetail=useCallback(()=>{if(fromStoreLink.current){fromStoreLink.current=false;setSelectedCatalog(null);setStoreDetail(null);setReleases([]);callNavigation('NavigateBack');return;}// opened from the merged store: back to it
    setRestoreResultFocus(true);
    setSelectedRom(null);setSelectedCatalog(null);setStoreDetail(null);setReleases([]);setSelectedScreenshot(null);
    setStoreSupplements({});setStoreSupplementPreviews({});setSelectedReleaseSources({});
    // The Decky button finishes its own focus transition after onClick. Keep
    // restoring the exact card through that transition, including one late
    // pass once Steam's click handling has fully settled.
    for(const delay of [0,100,300,800,1200])focusTimeout(()=>{
      const card=layoutRef.current?.ownerDocument.getElementById(`romdeck-result-${resultFocusIndex}`);
      const target=card?.querySelector<HTMLElement>(ACTIONABLE)||null;
      try{target?.focus({preventScroll:false});}catch{}
      focusControllerElement(target);
    },delay);
  },[resultFocusIndex]);

  const restoreSupplementFocus=useCallback((releaseId:string,supplementId='')=>{
    const releaseClass=`romdeck-supplements-${releaseId.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`;
    const supplementClass=supplementId?supplementControlClass(supplementId):'romdeck-supplement-select';
    for(const delay of [0,100,300,800,1200])focusTimeout(()=>focusControllerElement(
      gameDetailRef.current?.querySelector<HTMLElement>(`.${supplementClass}`)
      ||gameDetailRef.current?.querySelector<HTMLElement>(`.${releaseClass}`)||null),delay);
  },[]);

  useEffect(()=>{
    if(!supplementCloseFocusRef.current||Object.keys(storeSupplements).length)return;
    const releaseId=supplementCloseFocusRef.current;supplementCloseFocusRef.current='';
    restoreSupplementFocus(releaseId);
  },[storeSupplements,restoreSupplementFocus]);

  const closeSystemDetail=useCallback(()=>{
    const id=systemReturnId||system;
    setSystem('');
    void rpc.systems().then(setSystems).catch(()=>{});
    for(const delay of [0,100,300,800])focusTimeout(()=>{
      const card=layoutRef.current?.ownerDocument.getElementById(`romdeck-system-${id}`);
      focusControllerElement(card?.querySelector<HTMLElement>(ACTIONABLE)||null);
    },delay);
  },[systemReturnId,system]);

  const screenshotOpen=!!selectedScreenshot;
  useEffect(()=>{
    if(!screenshotOpen)return;
    // Opened once: focus "next" (or the only button); browsing must not move focus back.
    const focus=()=>focusControllerElement(screenshotDialogRef.current?.querySelector<HTMLElement>('.romdeck-screenshot-next')
      ||screenshotDialogRef.current?.querySelector<HTMLElement>(ACTIONABLE)||null);
    const handles=[0,100,300,800].map(delay=>focusTimeout(focus,delay));
    const doc=screenshotDialogRef.current?.ownerDocument||layoutRef.current?.ownerDocument;
    const onKeyboardBack=(event:KeyboardEvent)=>{if(event.key==='Escape'){event.preventDefault();event.stopPropagation();closeScreenshot();}};
    doc?.addEventListener('keydown',onKeyboardBack,true);
    return()=>{handles.forEach(handle=>window.clearTimeout(handle));doc?.removeEventListener('keydown',onKeyboardBack,true);};
  },[screenshotOpen,closeScreenshot]);

  useEffect(()=>{
    if(!restoreResultFocus||selectedRom||selectedCatalog)return;
    let cancelled=false,timer=0,attempts=0;
    const attempt=()=>{
      if(cancelled)return;
      attempts+=1;
      // GD-: when the card left the list (uninstalled under a filter), the
      // same index is now the next neighbour; past the end, take the previous one.
      const doc=layoutRef.current?.ownerDocument;
      let card:HTMLElement|null=null;
      for(let index=resultFocusIndex;index>=0&&!card;index--)card=doc?.getElementById(`romdeck-result-${index}`)||null;
      const target=card?.querySelector<HTMLElement>(ACTIONABLE)||null;
      try{target?.focus({preventScroll:false});target?.scrollIntoView({block:'nearest',inline:'nearest'});}catch{}
      const active=target?.ownerDocument.activeElement||null;
      const focused=!!target&&(active===target||target.contains(active));
      if(!focused)focusControllerElement(target);
      // Steam's focus manager may clear early focus attempts while the click
      // transition is still settling. Reassert it for the full settling window,
      // then leave it in place without a state update that could blur it again.
      if(attempts<12)timer=focusTimeout(attempt,75);
      else if(!target)setRestoreResultFocus(false);
    };
    timer=focusTimeout(attempt,0);
    return()=>{cancelled=true;window.clearTimeout(timer);};
  },[restoreResultFocus,selectedRom,selectedCatalog,resultFocusIndex]);

  // GD-: the library reloads after the uninstall message; if the removed
  // card unmounts with focus, put it back on the neighbour once, never on later
  // reloads (paging, filters).
  const removalFocusRef=useRef(false);
  useEffect(()=>{
    if(!removalFocusRef.current||selectedRom||selectedCatalog)return;
    removalFocusRef.current=false;
    const doc=layoutRef.current?.ownerDocument;
    const handles=[0,100,300].map(delay=>focusTimeout(()=>{
      const active=doc?.activeElement as HTMLElement|null;
      if(active&&active!==doc?.body&&layoutRef.current?.contains(active)&&active.closest('.romdeck-game'))return;
      let card:HTMLElement|null=null;
      for(let index=resultFocusIndex;index>=0&&!card;index--)card=doc?.getElementById(`romdeck-result-${index}`)||null;
      focusControllerElement(card?.querySelector<HTMLElement>(ACTIONABLE)||null);
    },delay));
    return()=>handles.forEach(handle=>window.clearTimeout(handle));
  },[library]);

  const libraryKey=JSON.stringify([browseQuery,browseSystem,libraryPresence,libraryQuick,dataVersion]),libraryCount=useLibraryCount(libraryKey,tab==='Bibliothèque',offset,library.length,setOffset);
  useEffect(()=>{
    if (tab !== 'Bibliothèque' && tab !== 'Découvrir') return;
    if(tab==='Découvrir' && !config?.catalog_url){setCatalog([]);setStoreTotal(0);setStoreError('');setStorePageOffline(false);setStorePageStale(false);return;}
    // Without a console, a title of 2 characters or more searches the whole catalogue (21/11/2026).
    if(tab==='Découvrir' && !browseSystem && browseQuery.trim().length===1){setCatalog([]);setStoreTotal(0);setStoreError('');setStorePageOffline(false);setStorePageStale(false);setCatalogLoading(false);setStorePageFailed(false);return;} // 25/11: no title = whole catalogue
    const id=++currentRequest.current;if(tab==='Découvrir'){setCatalogLoading(true);setStorePageFailed(false);}
    const handle=setTimeout(()=>{
      const request=tab==='Bibliothèque' ? rpc.library(browseQuery,browseSystem,LIBRARY_PAGE_SIZE,offset,libraryPresence,libraryQuick) : rpc.storeGames(browseQuery,browseSystem,region,language,storeSource,storeGenre,storeSort,false,hasCandidates,24,offset,storeStatus?.catalogRevision||'');
      request.then(value=>{
        if(id!==currentRequest.current)return;
        if(tab==='Bibliothèque'){
          setLibrary(value as Rom[]);void syncMissingSteamArtwork(value as Rom[],4,config?.steam_box_art===true).catch(()=>0);
          const countKey=libraryKey;void rpc.libraryCount(browseQuery,browseSystem,libraryPresence,libraryQuick).then(count=>{if(id===currentRequest.current){setLibraryTotal(count.total);libraryCount.record(countKey,count.total);}}).catch(()=>{});
          // Covers GameSourceHub added after the install (bounded, backend-throttled).
          void rpc.refreshMissingCovers(4).then(async found=>{
            if(!found.covers)return;
            // The games that just got a cover, wherever they are in the list.
            await syncMissingSteamArtwork(found.updated||[],4,config?.steam_box_art===true);
            if(id!==currentRequest.current)return;
            setLibrary(await rpc.library(browseQuery,browseSystem,LIBRARY_PAGE_SIZE,offset,libraryPresence,libraryQuick));
          }).catch(()=>0);
        }
        else {const page=value as Awaited<ReturnType<typeof rpc.storeGames>>;setCatalogLoading(false);setStorePageFailed(!!page.error);setCatalog(page.items);setStoreTotal(page.total);setStoreError(page.error||page.notice||'');setStorePageOffline(page.offline_cached===true);setStorePageStale(page.stale===true);if(page.snapshot_restarted)setOffset(0);}
      }).catch(e=>{if(id===currentRequest.current){setError(errorText(e));if(tab==='Découvrir'){setCatalogLoading(false);setStorePageFailed(true);}}});
    },browseQuery?250:0);
    return ()=>{clearTimeout(handle);currentRequest.current++};
  },[tab,browseQuery,browseSystem,libraryPresence,libraryQuick,region,language,storeSource,storeGenre,storeSort,hasCandidates,offset,dataVersion,config?.catalog_url,storeStatus?.catalogRevision]);

  useEffect(()=>{
    if(tab!=='Découvrir'||!config?.catalog_url)return;
    let active=true;
    // GSH 0.1.314: with a console chosen, regions/languages/sources/genres are that console's only.
    Promise.all([rpc.storeStatus(),rpc.storeFacets(browseSystem||'')]).then(([status,facets])=>{
      if(active){setStoreStatus(status);if((facets.items||[]).length)setStoreFacets(facets.items||[]);setStoreRegions(facets.regions||[]);setStoreLanguages(facets.languages||[]);setStoreSources(facets.sources||[]);setStoreGenres(facets.genres||[]);setStoreFacetError(status.error||facets.error||'');}
    }).catch(e=>{if(active)setStoreFacetError(errorText(e))});
    return ()=>{active=false};
  },[tab,config?.catalog_url,browseSystem]);

  useHomeFacets(tab==='Accueil',config?.catalog_url,storeFacets.length>0,setStoreFacets);
  const orderedFacets=useMemo(()=>orderStoreFacets(storeFacets),[storeFacets]);
  useOpenOnChosenConsole(orderedFacets,storeSystem,facetOffset,setFacetOffset);

  useEffect(()=>{
    if(facetOffset>=storeFacets.length)setFacetOffset(Math.max(0,Math.floor(Math.max(0,storeFacets.length-1)/12)*12));
  },[storeFacets.length,facetOffset]);

  useEffect(()=>{
    if(regionOffset>=storeRegions.length)setRegionOffset(Math.max(0,Math.floor(Math.max(0,storeRegions.length-1)/8)*8));
  },[storeRegions.length,regionOffset]);

  useEffect(()=>{
    if(languageOffset>=storeLanguages.length)setLanguageOffset(Math.max(0,Math.floor(Math.max(0,storeLanguages.length-1)/8)*8));
  },[storeLanguages.length,languageOffset]);

  useEffect(()=>{
    if(sourceOffset>=storeSources.length)setSourceOffset(Math.max(0,Math.floor(Math.max(0,storeSources.length-1)/8)*8));
  },[storeSources.length,sourceOffset]);

  useEffect(()=>{
    if(genreOffset>=storeGenres.length)setGenreOffset(Math.max(0,Math.floor(Math.max(0,storeGenres.length-1)/8)*8));
  },[storeGenres.length,genreOffset]);


  useGameDetailLoad({ controllers, selectedRom, setControllerPlan, setError, setGameEmulators, setGameSaves, setReadiness, setSaveRestorePreview, setSteamPreview, setUninstallPreview, setUninstallSet });

  useEffect(()=>{setSteamRemoveConfirm(false);},[selectedRom?.id]);

  useEffect(()=>{
    if(!launchSetup||!controllerPlan)return;
    const available=controllerPlan.layouts||[];
    const savedLayout=String(controllerPlan.configuration.layout||'');
    const layout=available.some(item=>item.id===savedLayout)?savedLayout:(available[0]?.id||'standard');
    const maximum=controllerMaximum(controllerPlan,layout);
    const prepared=Number(controllerPlan.configuration.players||0);
    const players=Math.max(1,Math.min(maximum,prepared||maximum));
    const saved=controllerPlan.configuration.order||[];
    setLaunchPlayers(players);
    setLaunchOrder(controllerOrder(saved.length===players?saved:[],players,controllerPlan.detected));
    setLaunchLayout(layout);
    const savedLayouts=controllerPlan.configuration.layouts||[];
    setLaunchLayouts(savedLayouts.length===players?savedLayouts:[...Array(players)].map(()=>layout));
    const savedMappings=controllerPlan.configuration.mappings||[];
    setLaunchMappings(savedMappings.length===players?savedMappings:[...Array(players)].map(()=>'standard'));
    const savedTunings=controllerPlan.configuration.tunings||[];
    setLaunchTunings(savedTunings.length===players?savedTunings:[...Array(players)].map(()=>({deadzone:10,invertY:false,rumble:false})));
    setControllerTestPlayer(null);setControllerTestButtons([]);setControllerTestAxes([]);
    setControllerCalibrating(null);setControllerCalibration({});setControllerDeviceNotice('');
    try { setControllerPresetAvailable(Boolean(localStorage.getItem(`romdeck-controller-preset:${selectedRom?.system||'unknown'}:${controllerPlan.adapter}`))); }
    catch { setControllerPresetAvailable(false); }
    setLaunchControllerMode(controllerPlan.canPrepare&&!controllerPlan.configuration.drifted?'romdeck':'existing');
    setControllerProbePlayer(null);setControllerVerified([]);setControllerProbeStatus('');setLaunchAdvanced(false);
    const handles=[0,100,300,800].map(delay=>focusTimeout(()=>{const target=initialSetupFocus(launchSetupRef.current);focusControllerElement(target);try{target?.scrollIntoView?.({block:'nearest'});}catch{}},delay));// field report 30/12/2026, point 12: the launch button first, in view (it was « − »: A removed a player)
    return()=>handles.forEach(handle=>window.clearTimeout(handle));
  },[launchSetup,controllerPlan]);

  useEffect(()=>{
    if(controllerTestPlayer===null||!launchSetup||!controllerPlan)return;
    const win=launchSetupRef.current?.ownerDocument?.defaultView;if(!win)return;
    let frame=0;const showButtons=onChange(setControllerTestButtons),showAxes=onChange(setControllerTestAxes);
    const read=()=>{
      const assigned=controllerOrder(launchOrder,launchPlayers,controllerPlan.detected)[controllerTestPlayer];
      const pad=realGamepads(win)[assigned] as Gamepad|undefined;
      showButtons(mergedButtons(pad,steamTestButtons.current));if(pad){showAxes(Array.from(pad.axes).map(value=>Math.abs(value)<.08?0:Number(value.toFixed(2))));}
      // A still stick keeps the same state: the page is not drawn again at every frame (robustness review, 24/12/2026).
      if(pad&&controllerCalibrating===controllerTestPlayer)setControllerCalibration(previous=>widenCalibration(previous,controllerTestPlayer,Array.from(pad.axes)));
      frame=win.requestAnimationFrame(read);
    };
    frame=win.requestAnimationFrame(read);
    return()=>win.cancelAnimationFrame(frame);
  },[controllerTestPlayer,controllerCalibrating,launchSetup,controllerPlan,launchOrder,launchPlayers]);
  const steamTestButtons=useSteamButtonTest(controllerTestPlayer!==null&&!!launchSetup);

  useEffect(()=>{
    if(!launchSetup)return;
    const win=launchSetupRef.current?.ownerDocument?.defaultView;if(!win)return;
    const changed=()=>{
      const count=realGamepads(win).length;
      setControllerDeviceNotice(t('Manettes actualisées : {a} détectée(s) · affectations revérifiées', { a: count }));
      setControllers(count);
    };
    win.addEventListener('gamepadconnected',changed);win.addEventListener('gamepaddisconnected',changed);
    return()=>{win.removeEventListener('gamepadconnected',changed);win.removeEventListener('gamepaddisconnected',changed)};
  },[launchSetup]);

  useEffect(()=>{
    if(!updateConfirm)return;
    const focus=()=>focusControllerElement(
      updateConfirmRef.current?.querySelector<HTMLElement>(ACTIONABLE)||null);
    const handles=[0,100,300,800].map(delay=>focusTimeout(focus,delay));
    const doc=updateConfirmRef.current?.ownerDocument||layoutRef.current?.ownerDocument;
    const onKeyboardBack=(event:KeyboardEvent)=>{
      if(event.key!=='Escape')return;
      event.preventDefault();event.stopPropagation();closeUpdateConfirm();
    };
    doc?.addEventListener('keydown',onKeyboardBack,true);
    return()=>{handles.forEach(handle=>window.clearTimeout(handle));doc?.removeEventListener('keydown',onKeyboardBack,true);};
  },[updateConfirm,closeUpdateConfirm]);

  useEffect(()=>{
    if(!steamRemoveConfirm)return;
    const focus=()=>focusControllerElement(
      steamRemoveConfirmRef.current?.querySelector<HTMLElement>(ACTIONABLE)||null);
    const handles=[0,100,300,800].map(delay=>focusTimeout(focus,delay));
    const doc=steamRemoveConfirmRef.current?.ownerDocument||layoutRef.current?.ownerDocument;
    const onKeyboardBack=(event:KeyboardEvent)=>{
      if(event.key!=='Escape')return;
      event.preventDefault();event.stopPropagation();closeSteamRemoveConfirm();
    };
    doc?.addEventListener('keydown',onKeyboardBack,true);
    return()=>{handles.forEach(handle=>window.clearTimeout(handle));doc?.removeEventListener('keydown',onKeyboardBack,true);};
  },[steamRemoveConfirm,closeSteamRemoveConfirm]);

  useEffect(()=>{
    if(!launchSetup)return;
    const doc=launchSetupRef.current?.ownerDocument||layoutRef.current?.ownerDocument;
    if(!doc)return;
    const onKeyboardBack=(event:KeyboardEvent)=>{
      if(event.key!=='Escape')return;
      event.preventDefault();event.stopPropagation();closeLaunchSetup();
    };
    doc.addEventListener('keydown',onKeyboardBack,true);
    return()=>doc.removeEventListener('keydown',onKeyboardBack,true);
  },[launchSetup,closeLaunchSetup]);

  useEffect(()=>{
    const root=layoutRef.current,doc=root?.ownerDocument;if(!root||!doc)return;
    const onControllerBack=(event:any)=>{
      const isEscape=event.type==='keydown'&&event.key==='Escape';
      const isControllerBack=event.type==='vgp_onbuttondown'&&Number(event?.detail?.button??-1)===2;
      if(!isEscape&&!isControllerBack)return;
      if(selectedScreenshot||updateConfirm||steamRemoveConfirm||launchSetup||controllerProbePlayer!==null)return;
      const active=doc.activeElement as HTMLElement|null;
      if(isEscape&&active?.matches('input,textarea'))return;
      const foreignDialog=Array.from(doc.querySelectorAll<HTMLElement>('[role="dialog"]'))
        .some(dialog=>!dialog.closest('.romdeck-root'));
      if(foreignDialog)return;
      if(saveRestorePreview){event.preventDefault?.();event.stopPropagation?.();cancelInlinePreview(()=>setSaveRestorePreview(null));return;}
      if(uninstallPreview){event.preventDefault?.();event.stopPropagation?.();setUninstallSet([]);cancelInlinePreview(()=>setUninstallPreview(null));return;}
      if(selectedCatalog&&Object.keys(storeSupplementPreviews).length){event.preventDefault?.();event.stopPropagation?.();cancelInlinePreview(()=>setStoreSupplementPreviews({}));return;}
      if(selectedCatalog&&Object.keys(storeSupplements).length){event.preventDefault?.();event.stopPropagation?.();supplementCloseFocusRef.current=Object.keys(storeSupplements)[0]||'';setStoreSupplements({});setStoreSupplementPreviews({});setMessage('');return;}
      if(selectedCatalog&&(Object.keys(storeInstallPlans).length||Object.keys(storeAcquisitionPlans).length)){event.preventDefault?.();event.stopPropagation?.();cancelInlinePreview(()=>{setStoreInstallPlans({});setStoreAcquisitionPlans({});});return;}
      if(tab==='Systèmes'&&Object.keys(systemAssetImportPlans).length){event.preventDefault?.();event.stopPropagation?.();cancelInlinePreview(()=>setSystemAssetImportPlans({}));return;}
      if(tab==='Systèmes'&&Object.keys(systemAssetPlans).length){event.preventDefault?.();event.stopPropagation?.();cancelInlinePreview(()=>setSystemAssetPlans({}));return;}
      if(tab==='Systèmes'&&emulatorUpdatePlan){event.preventDefault?.();event.stopPropagation?.();cancelInlinePreview(()=>setEmulatorUpdatePlan(null));return;}
      if(tab==='Systèmes'&&emulatorInstallPlan){event.preventDefault?.();event.stopPropagation?.();cancelInlinePreview(()=>setEmulatorInstallPlan(null));return;}
      if(tab==='Paramètres'&&settingsBackRef.current?.()){event.preventDefault?.();event.stopPropagation?.();return;}
      if(tab==='Découvrir'&&!selectedCatalog&&rommBack.current?.()){event.preventDefault?.();event.stopPropagation?.();return;}
      if(selectedRom||selectedCatalog){event.preventDefault?.();event.stopPropagation?.();closeGameDetail();return;}
      if(tab==='Systèmes'&&system){event.preventDefault?.();event.stopPropagation?.();closeSystemDetail();return;}
      if(error){event.preventDefault?.();event.stopPropagation?.();closeError();}
    };
    doc.addEventListener('vgp_onbuttondown',onControllerBack,true);
    doc.addEventListener('keydown',onControllerBack,true);
    return()=>{doc.removeEventListener('vgp_onbuttondown',onControllerBack,true);doc.removeEventListener('keydown',onControllerBack,true);};
  },[selectedScreenshot,updateConfirm,steamRemoveConfirm,launchSetup,controllerProbePlayer,
      saveRestorePreview,uninstallPreview,storeInstallPlans,storeAcquisitionPlans,storeSupplements,storeSupplementPreviews,systemAssetImportPlans,systemAssetPlans,
      emulatorUpdatePlan,emulatorInstallPlan,selectedRom,selectedCatalog,tab,system,error,
      closeGameDetail,closeSystemDetail,closeError,cancelInlinePreview,restoreSupplementFocus]);

  useEffect(()=>{
    if(controllerProbePlayer===null||!launchSetup||!controllerPlan?.canReorder)return;
    const doc=launchSetupRef.current?.ownerDocument||layoutRef.current?.ownerDocument;
    const win=doc?.defaultView;if(!doc||!win)return;
    const player=controllerProbePlayer;
    const onProbe=(event:any)=>{
      const button=Number(event?.detail?.button??-1);
      event.preventDefault?.();event.stopPropagation?.();event.stopImmediatePropagation?.();
      if(button===2){setControllerProbePlayer(null);setControllerProbeStatus(t('Identification annulée'));return;}
      if(button!==1)return;
      win.setTimeout(()=>{
        const active=activeSteamControllerIndex();
        if(active===null||active>=controllerPlan.detected){
          setControllerProbePlayer(null);
          setControllerProbeStatus(t('Steam ne fournit pas l’identité de cette manette. Utilisez les flèches d’affectation manuelle.'));
          return;
        }
        setLaunchOrder(previous=>{
          const next=controllerOrder(previous,launchPlayers,controllerPlan.detected);
          const current=next[player],occupied=next.indexOf(active);
          if(occupied>=0&&occupied!==player)next[occupied]=current;
          next[player]=active;
          setControllerVerified(values=>[...values.filter(value=>value!==occupied),player].filter((value,index,array)=>array.indexOf(value)===index));
          return [...next];
        });
        const nextPlayer=player+1;
        if(nextPlayer<launchPlayers){
          setControllerProbePlayer(nextPlayer);
          setControllerProbeStatus(t('Joueur {a} identifié · passez la manette du joueur {b}', { a: player+1, b: nextPlayer+1 }));
        } else {
          setControllerProbePlayer(null);
          setControllerProbeStatus(t('{a} manette(s) identifiée(s) et affectée(s)', { a: launchPlayers }));
          for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(launchSetupRef.current?.querySelector<HTMLElement>('.romdeck-controller-probe button')||null),delay);
        }
      },0);
    };
    doc.addEventListener('vgp_onbuttondown',onProbe,true);
    return()=>doc.removeEventListener('vgp_onbuttondown',onProbe,true);
  },[controllerProbePlayer,launchSetup,controllerPlan,launchPlayers]);

  useCatalogDetailLoad({ selectedCatalog, setError, setReleases, setSelectedReleaseSources, setStoreDetail, setStoreError, setStoreInstallPlans, setStoreSupplementPreviews, setStoreSupplements, storeDetailCache });

  // Folder and domain lists are saved as soon as they change (audit O-03); this button
  // keeps the single-value fields (destination, downloads, GameSourceHub address).
  const updateConfig=async()=>{
    await perform(async()=>{
      await rpc.set('install_root',installText.trim());
      await rpc.set('catalog_url',catalogUrl.trim());
      await rpc.set('download_root',downloadRootText.trim());
      await loadOverview();
    },t('Configuration enregistrée'));
  };
  const configDirty=!!config&&(installText.trim()!==config.install_root||catalogUrl.trim()!==config.catalog_url||downloadRootText.trim()!==(config.download_root||''));
  const saveList=(key:ListKey,values:string[],focusClass:string)=>{
    void perform(async()=>{await rpc.set(key,values);await loadOverview();return t('Liste enregistrée');})
      .finally(()=>restoreSettingsFocus(focusClass));
  };
  const pickInto=async(key:ListKey,label:string,focusClass:string)=>{
    const current=(config?.[key] as string[]|undefined)||[];
    let chosen='';
    await chooseFolder(label,current.join('\n'),value=>{chosen=value.split('\n').pop()||'';});
    if(chosen&&!current.includes(chosen))saveList(key,[...current,chosen],focusClass);
  };
  // Audit R-14: keep the optional « ROMDeck · <console> » collections in step with the shortcuts.
  const refreshCollections=async(enabled=!!config?.steam_collections)=>{
    if(!enabled)return null;
    return syncRomdeckCollections(await rpc.steamCollectionRows(), globalThis, t('Consoles · Installés'));
  };
  const setSetting=(key:string,value:unknown,done:string,focusClass='')=>{
    void perform(async()=>{await rpc.set(key,value);await loadOverview();return done;})
      .finally(()=>{if(focusClass)restoreSettingsFocus(focusClass);});
  };
  const restoreSettingsFocus=(className:string)=>{
    for(const delay of [0,100,300,800])focusTimeout(()=>focusControllerElement(
      layoutRef.current?.querySelector<HTMLElement>(`.${className}`)||null),delay);
  };
  const restoreStorePreviewFocus=(releaseId:string)=>{
    const className=storePreviewControlClass(releaseId);
    for(const delay of [0,100,300,800])focusTimeout(()=>focusControllerElement(
      layoutRef.current?.querySelector<HTMLElement>(`.${className}`)||null),delay);
  };
  const restoreSystemActionFocus=(className:string)=>{
    for(const delay of [0,100,300,800])focusTimeout(()=>focusControllerElement(
      systemDetailRef.current?.querySelector<HTMLElement>(`.${className}`)||null),delay);
  };
  const restoreGameEmulatorFocus=(adapter:string)=>{
    for(const delay of [0,100,300,800,1200])focusTimeout(()=>{
      const controls=Array.from(gameDetailRef.current?.querySelectorAll<HTMLElement>('button,[role="button"]')||[]);
      const wanted=adapter?`${adapter} ·`:t('Utiliser le choix de la console');
      const target=controls.find(item=>(item.textContent||'').trim().startsWith(wanted))||null;
      focusControllerElement(target);
      try{target?.focus({preventScroll:false});target?.scrollIntoView({block:'nearest',inline:'nearest'});}catch{}
    },delay);
  };
  const refreshEmuDeck=async()=>{
    await perform(loadOverview,t('Détection EmuDeck actualisée'));
    restoreSettingsFocus('romdeck-emudeck-refresh');
  };
  const quickSetup=async(candidate:Overview['emudeck'][number],index:number)=>{
    if(!candidate?.exists)return setError(t('Le dossier ROMs de cette installation EmuDeck est indisponible'));
    await perform(async()=>{
      await rpc.set('rom_roots',[candidate.roms]);
      await rpc.set('install_root',candidate.roms);
      if(candidate.bios_exists)await rpc.set('bios_roots',[candidate.bios]);
      await loadOverview();
    },t('Chemins EmuDeck configurés'));
    restoreSettingsFocus(`romdeck-emudeck-use-${index}`);
  };
  const quickStorageSetup=async(candidate:Overview['storage_candidates'][number],index:number)=>{
    await perform(async()=>{
      await rpc.configureDetectedStorage(candidate.roms);
      await loadOverview();
    },t('Stockage ROMDeck configuré'));
    restoreSettingsFocus(`romdeck-storage-use-${index}`);
  };
  const onScan=async(root:string)=>{
    await perform(()=>rpc.scan(root),t('Analyse ajoutée à la file'));
  };
  const onRefresh=async()=>{
    await perform(async()=>{const value=await rpc.storeStatus();setStoreStatus(value);setStoreError(value.error||'');return value.error||t('Connexion au Store vérifiée');},t('Connexion au Store vérifiée'));
  };
  const chooseCatalog=(game:CatalogEntry,index:number)=>{
    setRestoreResultFocus(false);
    setResultFocusIndex(index);
    setSelectedCatalog(game);setSelectedRom(null);
    setReleases([]);setStoreDetail(null);
  };
  const loadSystemAssetPage=(offset:number)=>{
    const current=systemAssetPage;if(!current||!system)return;
    void perform(async()=>{
      const page=await rpc.systemAssets(system,current.kind,SYSTEM_ASSET_PAGE,offset,systemAssetMine);
      setSystemAssets(page.items);setSystemAssetPlans({});setSystemAssetImportPlans({});
      setSystemAssetPage({kind:current.kind,offset,total:page.total||current.total});
      for(const delay of [0,100,300,800])focusTimeout(()=>{
        const first=systemDetailRef.current?.querySelector<HTMLElement>('[class*="romdeck-system-asset-preview-"]');
        if(first)focusControllerElement(first);
      },delay);
      return page.error||t('Références {a}–{b} / {c}', { a: offset+1, b: Math.min(offset+SYSTEM_ASSET_PAGE,page.total||current.total), c: page.total||current.total });
    });
  };
  const openMissingGames=()=>{
    setLibraryQuery('');setLibrarySystem('');setLibraryPresence('missing');setOffset(0);
    setSelectedRom(null);setSelectedCatalog(null);setTab('Bibliothèque');
  };
  const chooseLibrary=(game:Rom,index:number)=>{
    setRestoreResultFocus(false);setResultFocusIndex(index);setReadiness(null);setSteamRemoveConfirm(false);
    setSelectedRom(game);setSourcePin(game.preferred_source_id||'');setSelectedCatalog(null);
    // Refresh at most this linked identity. The backend TTL prevents repeated
    // requests and opening the library never fans out into one request/card.
    // A list row carries only the imported title and cover; the page shows the rest.
    if(game.local_imported&&!game.local_metadata)void rpc.libraryItem(game.id).then(item=>{
      setSelectedRom(current=>current?.id===game.id&&item?.local_metadata?{...current,local_metadata:item.local_metadata}:current);
    }).catch(()=>{});
    void rpc.refreshGameMetadata(game.id).then(result=>{
      if(!result.refreshed)return;
      setSelectedRom(current=>current?.id===game.id?result.item:current);
      setLibrary(current=>current.map(item=>item.id===game.id?result.item:item));
    }).catch(()=>{});
  };
  const steamCandidate=steamPreview?.title
    ? exactExternalShortcut(steamPreview.title,steamPreview.mapping?.app_id||0) : null;
  const refreshSteam=async()=>{if(selectedRom)setSteamPreview(await rpc.steamPreview(selectedRom.id));};
  const refreshGameState=async()=>{
    if(!selectedRom)return;
    const [ready,steam,pads,emulators]=await Promise.all([
      rpc.readiness(selectedRom.id),rpc.steamPreview(selectedRom.id),rpc.controllerPlan(selectedRom.id,controllers),rpc.gameEmulators(selectedRom.id)
    ]);
    setReadiness(ready);setSteamPreview(steam);setControllerPlan(pads);setGameEmulators(emulators);
  };
  const changeLaunchPlayers=(players:number)=>{
    if(!controllerPlan)return;
    const maximum=controllerMaximum(controllerPlan,launchLayout);
    const bounded=Math.max(1,Math.min(maximum,players));
    setLaunchPlayers(bounded);
    setLaunchOrder(order=>controllerOrder(order,bounded,controllerPlan.detected));
    setLaunchLayouts(layouts=>Array.from({length:bounded},(_,index)=>layouts[index]||launchLayout));
    setLaunchMappings(mappings=>Array.from({length:bounded},(_,index)=>mappings[index]||'standard'));
    setLaunchTunings(tunings=>Array.from({length:bounded},(_,index)=>tunings[index]||{deadzone:10,invertY:false,rumble:false}));
    setControllerTestPlayer(null);setControllerTestButtons([]);setControllerTestAxes([]);
    setControllerProbePlayer(null);setControllerVerified([]);setControllerProbeStatus('');
  };
  const selectLaunchLayout=(layout:string)=>{
    if(!controllerPlan)return;
    const maximum=controllerMaximum(controllerPlan,layout);
    const focusIndex=Math.max(0,controllerPlan.layouts.findIndex(item=>item.id===layout));
    setLaunchLayout(layout);
    setLaunchLayouts(Array.from({length:launchPlayers},()=>layout));
    setControllerProbePlayer(null);setControllerVerified([]);setControllerProbeStatus('');
    setLaunchPlayers(players=>{
      const bounded=Math.max(1,Math.min(maximum,players));
      setLaunchOrder(order=>controllerOrder(order,bounded,controllerPlan.detected));
      return bounded;
    });
    for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(Array.from(launchSetupRef.current?.querySelectorAll<HTMLElement>('.romdeck-layout-choice button')||[])[focusIndex]||null),delay);
  };
  const selectPlayerLayout=(player:number,layout:string)=>{
    if(!controllerPlan?.perPlayerLayouts)return;
    setLaunchLayouts(previous=>Array.from({length:launchPlayers},(_,index)=>index===player?layout:(previous[index]||launchLayout)));
    if(player===0)setLaunchLayout(layout);
    setControllerProbePlayer(null);setControllerVerified([]);setControllerProbeStatus('');
  };
  const cyclePlayerFace=(player:number,logical:number)=>setLaunchMappings(previous=>
    Array.from({length:launchPlayers},(_,index)=>index===player?cycleControllerFace(previous[index]||'standard',logical):(previous[index]||'standard')));
  const resetPlayerMapping=(player:number)=>setLaunchMappings(previous=>
    Array.from({length:launchPlayers},(_,index)=>index===player?'standard':(previous[index]||'standard')));
  const controllerPresetKey=()=>`romdeck-controller-preset:${selectedRom?.system||'unknown'}:${controllerPlan?.adapter||'unknown'}`;
  const saveControllerPreset=()=>{
    try {
      localStorage.setItem(controllerPresetKey(),JSON.stringify({version:1,players:launchPlayers,layout:launchLayout,layouts:launchLayouts.slice(0,launchPlayers),mappings:launchMappings.slice(0,launchPlayers),tunings:launchTunings.slice(0,launchPlayers)}));
      setControllerPresetAvailable(true);setControllerDeviceNotice(t('Profil canapé enregistré pour cette console et cet émulateur'));
    } catch { setControllerDeviceNotice(t('Impossible d’enregistrer le profil local')); }
  };
  const loadControllerPreset=()=>{
    try {
      const raw=localStorage.getItem(controllerPresetKey()),value=raw?JSON.parse(raw):null;
      if(!value||value.version!==1||!Array.isArray(value.layouts)||!Array.isArray(value.mappings))throw new Error('invalid');
      const players=Math.max(1,Math.min(controllerMaximum(controllerPlan!,String(value.layout||launchLayout)),Number(value.players)||1));
      setLaunchPlayers(players);setLaunchLayout(String(value.layout||launchLayout));
      setLaunchLayouts(Array.from({length:players},(_,index)=>String(value.layouts[index]||value.layout||launchLayout)));
      setLaunchMappings(Array.from({length:players},(_,index)=>String(value.mappings[index]||'standard')));
      setLaunchTunings(Array.from({length:players},(_,index)=>({deadzone:Math.max(0,Math.min(40,Number(value.tunings?.[index]?.deadzone)||10)),invertY:Boolean(value.tunings?.[index]?.invertY),rumble:Boolean(value.tunings?.[index]?.rumble)})));
      setLaunchOrder(order=>controllerOrder(order,players,controllerPlan!.detected));setControllerDeviceNotice(t('Profil canapé restauré'));
    } catch { setControllerDeviceNotice(t('Profil enregistré invalide ou devenu incompatible')); }
  };
  const testControllerVibration=async(player:number)=>{
    const win=launchSetupRef.current?.ownerDocument?.defaultView;
    const assigned=controllerOrder(launchOrder,launchPlayers,controllerPlan?.detected||0)[player];
    const pad=Array.from(win?.navigator.getGamepads?.()||[]).filter(Boolean)[assigned] as any;
    const actuator=pad?.vibrationActuator||pad?.hapticActuators?.[0];
    try {
      if(!actuator?.playEffect)throw new Error('unsupported');
      await actuator.playEffect('dual-rumble',{duration:350,strongMagnitude:.65,weakMagnitude:.35});
      setControllerDeviceNotice(t('Vibration envoyée à la manette du joueur {a}', { a: player+1 }));
    } catch { setControllerDeviceNotice(t('Vibration non exposée pour la manette du joueur {a}', { a: player+1 })); }
  };
  const cycleController=(player:number,direction:number)=>{
    if(!controllerPlan)return;
    setControllerProbePlayer(null);setControllerVerified([]);setControllerProbeStatus('');
    const total=Math.max(launchPlayers,controllerPlan.detected,1);
    setLaunchOrder(previous=>{
      const next=controllerOrder(previous,launchPlayers,total);
      const current=next[player];
      const candidate=(current+direction+total)%total;
      const occupied=next.indexOf(candidate);
      if(occupied>=0)next[occupied]=current;
      next[player]=candidate;
      return [...next];
    });
  };
  const prepareControllerSelection=async()=>{
    if(!selectedRom)throw new Error(t('Jeu absent'));
    if(!controllerPlan?.canPrepare)throw new Error(t('Cet émulateur ne possède pas encore de profil manettes automatique vérifié'));
    const layouts=Array.from({length:launchPlayers},(_,index)=>launchLayouts[index]||launchLayout);
    const mappings=Array.from({length:launchPlayers},(_,index)=>launchMappings[index]||'standard');
    const tunings=Array.from({length:launchPlayers},(_,index)=>launchTunings[index]||{deadzone:10,invertY:false,rumble:false});
    const prepared=await rpc.controllerPrepare(selectedRom.id,launchPlayers,controllerOrder(launchOrder,launchPlayers,controllerPlan.detected),layouts[0]||launchLayout,layouts,mappings,tunings);
    if(!prepared.ok)throw new Error(prepared.reason||t('Préparation des manettes refusée'));
    await refreshGameState();
    return prepared;
  };
  // Audit R-06: « Jouer » launches at once when nothing would change in the controller
  // dialog: a ROMDeck profile already prepared, unchanged, for the pads present; or an
  // emulator without a ROMDeck profile and one pad at most.
  const quickPlay=!!(readiness?.launchable&&controllerPlan&&!controllerPlan.configuration.drifted&&!controllerPlan.setupRequired&&(
    controllerPlan.configuration.prepared?(controllerPlan.detected<=1||Number(controllerPlan.configuration.players||0)===controllerPlan.detected)
      :(!controllerPlan.canPrepare&&controllerPlan.detected<=1)));
  const launchSelectedGame=async(prepare=launchControllerMode==='romdeck')=>{
    if(!selectedRom)throw new Error(t('Jeu absent'));
    // Lot 3 (test machine, 19/11/2026): the first launch creates the Steam shortcut and took 967 ms
    // with only a greyed button to show for it; say at once that the launch is under way.
    setMessage(t('Lancement en cours…'));setupFromSteam=false;
    // The selected mode is a promise to the user, including for a single
    // player with the standard layout.  Preparing only multiplayer sessions
    // made the UI claim "profil isolé ROMDeck" while launching with the
    // emulator's existing configuration.
    if(prepare){
      await prepareControllerSelection();
    }
    // A direct Decky child window is not owned by Steam's game lifecycle and
    // can leave controller focus on the library. Always hand the actual play
    // session to Steam so Steam Input, overlays and controller focus behave as
    // they do for a native console title.
    const fresh=await rpc.steamPreview(selectedRom.id);
    setSteamPreview(fresh);
    let appId=Number(fresh.mapping?.app_id||0)>>>0;
    if(!appId){
      // test console, 26/11/2026: the player's own EmuDeck shortcut « Mario Kart 8 Deluxe » (Eden) stopped « Jouer » with a refusal;
      // as after an acquisition, ROMDeck's shortcut is made beside it, named with the console, the player's left untouched.
      const created=await createOrRepairSteamShortcut(fresh,{besideEmulatorHomonym:true});
      if(!created.ok)throw new Error(created.error||t('Création du raccourci Steam impossible'));
      appId=Number(created.appId||0)>>>0;
      setSteamPreview(await rpc.steamPreview(selectedRom.id));
      void refreshCollections().catch(()=>null);
    }
    const launched=await runSteamShortcut(appId);
    if(!launched.ok)throw new Error(launched.error);
    setMessage(t('Démarrage du jeu par Steam…'));
    if(!await waitForRunningShortcut(appId))
      throw new Error(t('Steam n’a pas démarré le jeu (raccourci {id}). Lancez-le depuis sa page Steam ; s’il ne démarre pas non plus, exportez le diagnostic du jeu.',{ id: appId }));
    // The launcher writes the launch event itself; recording here too counted every game twice (robustness review, 24/12/2026).
    try { setRecentGames(await rpc.recentGames(6)); } catch {}
    setLaunchSetup(false);
    return t('Lancement demandé à Steam');
  };
  useEffect(()=>{if(storeSystem)setLastStoreSystem(storeSystem);},[storeSystem]);
  useEffect(()=>{
    try{localStorage.setItem(STORE_FILTERS_KEY,JSON.stringify({system:storeSystem,region,language,source:storeSource,genre:storeGenre,sort:storeSort,sortVersion:2,candidates:hasCandidates,last:lastStoreSystem}));}catch{}
  },[storeSystem,region,language,storeSource,storeGenre,storeSort,hasCandidates,lastStoreSystem]);
  // A remembered console the catalogue no longer lists is dropped instead of showing an empty grid.
  useEffect(()=>{
    if(!storeFacets.length)return;
    if(storeSystem&&!storeFacets.some(item=>item.id===storeSystem)){setStoreSystem('');setOffset(0);}
    if(lastStoreSystem&&!storeFacets.some(item=>item.id===lastStoreSystem))setLastStoreSystem('');
  },[storeFacets]);
  // Audit F-11: « bibliothèque seule » hides Discover (catalogue and network installs of games).
  const visibleTabs=config?.library_only?TABS.filter(item=>item!=='Découvrir'):TABS;
  useEffect(()=>{if(config?.library_only&&tab==='Découvrir')setTab('Bibliothèque');},[config?.library_only,tab]);
  // 21/11/2026 (test console pass, defect 4): after « Découvrir » from the home page, a console's choice or an
  // acquisition, the focus was on nothing until a direction was pressed. Then: the first result, else the tab.
  useEffect(()=>{
    const timers=[350,900].map(delay=>window.setTimeout(()=>{
      const root=layoutRef.current,active=document.activeElement as HTMLElement|null;
      // 6/12/2026 (PC console pass): Steam's focus (.gpfocus) on the home's « Reprendre » was sent to the « Accueil » tab.
      if(!root||root.querySelector('.gpfocus')||(active&&active!==document.body&&active.isConnected&&root.contains(active)))return;
      const target=(tab==='Accueil'?root.querySelector<HTMLElement>('.romdeck-resume-first'):null)||firstFocusTarget(root,['romdeck-card-action','romdeck-detail-group-toggle','romdeck-job-filters .romdeck-active'])||root.querySelector<HTMLElement>('.romdeck-nav .romdeck-active');
      if(target)focusControllerElement(target);
    },delay));
    return()=>timers.forEach(timer=>window.clearTimeout(timer));
  },[tab,storeSystem,selectedCatalog?.id,selectedRom?.id]);
  const switchTab=(item:Tab)=>{fromStoreLink.current=false;setTab(item);if(item==='Systèmes')setSystem('');if(item==='Découvrir')setAdvancedFiltersOpen(false);setSelectedRom(null);setSelectedCatalog(null);setOffset(0);setError('');};
  // Audit R-10 (LB/RB: tabs), U-03 (LT/RT: the focused filter's page, else the results
  // page) and U-02 (Y: reset the Store filters).
  shortcutRef.current=(button,target)=>{
    const root=layoutRef.current;if(!root)return false;
    if(button===BUTTON_LB||button===BUTTON_RB){
      const index=visibleTabs.indexOf(tab);
      switchTab(visibleTabs[(index+(button===BUTTON_RB?1:-1)+visibleTabs.length)%visibleTabs.length]);
      for(const delay of [0,100,300])focusTimeout(()=>focusControllerElement(root.querySelector<HTMLElement>('.romdeck-nav .romdeck-active')),delay);
      return true;
    }
    if(button===BUTTON_LT||button===BUTTON_RT){
      const kind=button===BUTTON_RT?'next':'prev';
      const section=target.closest<HTMLElement>('.romdeck-filter-section,.romdeck-controller');
      const facet=section?.querySelector<HTMLElement>(`.romdeck-facet-${kind}`);
      if(facet){pressControl(facet);return true;}
      const pager=root.querySelector<HTMLElement>(`.romdeck-pagination .romdeck-page-${kind}`);
      if(pager&&!selectedRom&&!selectedCatalog){
        // The focused card belongs to the old page: put the controller on the new first card.
        const inGrid=!!target.closest('.romdeck-grid');
        if(pressControl(pager))for(const delay of [150,400,900])focusTimeout(()=>{
          const now=root.ownerDocument.activeElement as HTMLElement|null;
          if(!inGrid&&now&&root.contains(now))return;
          focusControllerElement(root.querySelector<HTMLElement>('.romdeck-grid .romdeck-card-action')||root.querySelector<HTMLElement>('.romdeck-pagination .romdeck-page-next'));
        },delay);
        return true;
      }
      return false;
    }
    if(button===BUTTON_Y&&tab==='Découvrir'&&!selectedCatalog&&resettableStoreFilterCount>0){resetStoreFilters();return true;}
    return false;
  };
  const activeStoreFilterCount=[storeQuery,storeSystem,region,language,storeSource,storeGenre,hasCandidates?'candidate':''].filter(Boolean).length;
  // Y and the toolbar button reset the filters but keep the chosen console (19/11/2026):
  // the console is cleared with « Toutes consoles » in its own row.
  const resettableStoreFilterCount=[storeQuery,region,language,storeSource,storeGenre,hasCandidates?'candidate':'',storeSort!==DISCOVER_DEFAULT_SORT?'sort':''].filter(Boolean).length;
  const activeAdvancedFilterCount=[region,language,storeSource,storeGenre,hasCandidates?'candidate':'',storeSort!==DISCOVER_DEFAULT_SORT?'sort':''].filter(Boolean).length;
  const resetAdvancedStoreFilters=()=>{
    setRegion('');setLanguage('');setStoreSource('');setStoreGenre('');setHasCandidates(false);setOffset(0);
  };
  const resetStoreFilters=()=>{
    setStoreQuery('');setRegion('');setLanguage('');setStoreSource('');setStoreGenre('');setHasCandidates(false);setStoreSort(DISCOVER_DEFAULT_SORT);setOffset(0);
    setRegionOffset(0);setLanguageOffset(0);setSourceOffset(0);setGenreOffset(0);
    setAdvancedFiltersOpen(false);
    // The pressed chip or button unmounts with the advanced filters: land on the kept console.
    focusFirstAvailable(['romdeck-platform-current','romdeck-platform-all']);
  };

  const pageLook=usePageLook(),storeEmpty=storeEmptyState({configured:!!config?.catalog_url,loading:catalogLoading,failed:storePageFailed});
  return <div className="romdeck-root" ref={rootRef} {...pageLook}>
    <PageStyle/>
    {/* 12/12/2026: no logo, surtitle nor back button. Charter 3.5 § 9 (20/12): the place only, never the product; « Consoles » since PS4/PS5/Switch games live here too. */}
    <div className="romdeck-top"><div className="romdeck-place"><h1 className="romdeck-place-title">{t('Consoles')}</h1>
        <div className="romdeck-motif" aria-hidden="true"/>
      </div>
    </div>
    {/* Console review 12/12, point 6: no help in the page; Steam's legend says LB/RB, LT/RT, Y (legend.ts; handled by useControllerShortcuts). */}
    <Focusable ref={layoutRef} className="romdeck-layout" flow-children="row" actionDescriptionMap={romdeckLegend({probing:controllerProbePlayer!==null,detail:!!(selectedRom||selectedCatalog),resetFilters:tab==='Découvrir'&&!selectedCatalog&&resettableStoreFilterCount>0})} onButtonDown={()=>undefined}>
      <Focusable className="romdeck-nav" flow-children="column" aria-label={t('Navigation ROMDeck')}>
        {visibleTabs.map((item)=><Action key={item} okLabel={t('Ouvrir')} className={tab===item?'romdeck-active':''}
          onClick={()=>{switchTab(item);if(item==='Bibliothèque')focusAfterLoad(['romdeck-card-action']);}}><NavWords tab={item}/></Action>)}
      </Focusable>
      <Focusable className="romdeck-main" flow-children="column">
        {error && <div className="romdeck-error">{jobErrorSummary(error.replace(/^Error: /,''))?<>{jobErrorSummary(error.replace(/^Error: /,''))}<small className="romdeck-error-tech">{t('Détail technique')} · {error}</small></>:tx(error)} <Action onClick={closeError}>{t('Fermer')}</Action></div>}<SetupPrompt openSystem={openSystemConfiguration}/>
        {message && <div className="romdeck-msg">{tx(message)}</div>}
        {tab==='Accueil' && <>
          <h2>{t('Votre espace d’émulation')}</h2>
          {/* Console review 12/12, points 14-15: recent games first; « Rejouer » (the game starts over, no automatic state). */}
          <h3>{t('Joués récemment')}</h3>
          {recentGames.length?<Focusable className="romdeck-resume-grid" flow-children="grid">
            {recentGames.slice(0,3).map((game,index)=><div className="romdeck-resume-card" key={game.id}>
              <div className="romdeck-resume-cover"><CoverFallback game={game} tiny/>{game.cover_url?<img loading="eager" decoding="async" className="romdeck-card-cover" src={game.cover_url} alt={t('Jaquette de {title}', { title: game.title })} onError={event=>{event.currentTarget.style.display='none'}}/>:game.local_cover&&<LocalCover romId={game.id} className="romdeck-card-cover" alt={t('Jaquette de {title}', { title: game.title })}/>}</div>
              <div><small><span title={systemName(game.system)||undefined}>{game.system?shortSystemName(game.system,systemName(game.system)):t('À identifier')}</span><span>{t((game.launch_count||1)>1?t('lancé {n} fois'):t('lancé une fois'), { n: game.launch_count||1 })}</span></small><strong>{readableTitle(game.title)}</strong></div>
              <Action okLabel={t('Jouer')} className={index===0?'romdeck-card-action romdeck-resume-first':'romdeck-card-action'} onClick={()=>{playIntentRef.current=game.id;playLaunchRef.current=game.id;setTab('Bibliothèque');chooseLibrary(game,0)}}>{t('Rejouer')}</Action>
            </div>)}
          </Focusable>:<div className="romdeck-empty">{t('Votre dernier jeu apparaîtra ici après son premier lancement confirmé par Steam.')}</div>}
          <div className="romdeck-stats">
            <div><strong>{overview?.database.games ?? overview?.database.roms ?? '—'}</strong><span>{t('Jeux locaux')}</span></div>
            {/* Visual pass, 25/11/2026: « Au catalogue » counted the old imported table (747), not Discover's 130 009 games. */}
            {config?.catalog_url
              ?<div><strong>{storeFacets.length?formatCount(storeFacets.reduce((total,item)=>total+item.count,0)):'—'}</strong><span>{t('Jeux à découvrir')}</span></div>
              :<div><strong>{overview?.database.catalog ?? '—'}</strong><span>{t('Au catalogue')}</span></div>}
            {(overview?.database.missing||0)>0&&<Action className="romdeck-stat-action" onClick={openMissingGames} ariaLabel={t('Voir les {n} jeux dont le fichier est absent', { n: overview?.database.missing })}><strong>{overview?.database.missing}</strong><span>{t('Fichiers absents · voir')}</span></Action>}{/* point 14: only when some are missing */}
            <div><strong>{prettyBytes(overview?.install_free_bytes)}</strong><span>{t('Espace disponible')}</span></div>
          </div>
          {!!addedShown.length&&<><h3>{t('Récemment ajoutés')}</h3>
          <Focusable className="romdeck-resume-grid romdeck-added-grid" flow-children="grid">
            {addedShown.map(game=><div className="romdeck-resume-card" key={game.id}>
              <div className="romdeck-resume-cover"><CoverFallback game={game} tiny/>{game.cover_url?<img loading="lazy" decoding="async" className="romdeck-card-cover" src={game.cover_url} alt={t('Jaquette de {title}', { title: game.title })} onError={event=>{event.currentTarget.style.display='none'}}/>:game.local_cover&&<LocalCover romId={game.id} className="romdeck-card-cover" alt={t('Jaquette de {title}', { title: game.title })}/>}</div>
              <div><small><span title={systemName(game.system)||undefined}>{game.system?shortSystemName(game.system,systemName(game.system)):t('À identifier')}</span><span>{game.imported_at?t('ajouté {age}',{ age: relativeAge(Date.now()/1000-game.imported_at) }):game.launch_count?t('déjà lancé'):t('jamais lancé')}</span></small><strong>{readableTitle(game.title)}</strong></div>
              <Action okLabel={t('Ouvrir la fiche')} className="romdeck-card-action" onClick={()=>{setTab('Bibliothèque');chooseLibrary(game,0)}}>{t('Voir la fiche')}</Action>
            </div>)}
          </Focusable></>}
          <HomeSuggestions recent={recentGames} catalogUrl={config?.catalog_url} revision={storeStatus?.catalogRevision||''} consoleName={systemName} onOpen={(game,id)=>{setStoreSystem(id);setOffset(0);setTab('Découvrir');chooseCatalog(game,0)}}/>
          {/* Visual pass, 25/11/2026: « Parcourir ma bibliothèque / Découvrir / Voir les tâches » repeated the side menu. */}
          {overview?.emudeck.some(x=>x.exists) && <div className="romdeck-notice">{t('EmuDeck détecté : configuration rapide disponible dans Paramètres.')}</div>}
          {!!overview?.database_recovery?.state&&<div className="romdeck-error">{overview.database_recovery.state==='empty_beside_damaged'?t('La bibliothèque ROMDeck est vide, mais une ancienne bibliothèque mise de côté existe encore sous « {file} ». Elle n’a pas été effacée : elle peut contenir vos jeux, raccourcis et réglages.', { file: overview.database_recovery.set_aside }):overview.database_recovery.state==='restored'?t('La bibliothèque ROMDeck était abîmée ({reason}). Elle a été mise de côté sous « {file} » et reprise depuis la sauvegarde « {backup} » ; les jeux ajoutés depuis réapparaissent au prochain balayage des dossiers.', { reason: overview.database_recovery.reason, file: overview.database_recovery.set_aside, backup: overview.database_recovery.backup }):t('La bibliothèque ROMDeck était abîmée ({reason}). Elle a été mise de côté sous « {file} » et reconstruite par le balayage des dossiers ; jeux, sauvegardes et émulateurs ne sont pas touchés.', { reason: overview.database_recovery.reason, file: overview.database_recovery.set_aside })}</div>}{!!overview?.replacement_recovery?.recovered&&<div className="romdeck-notice">{t('ROMDeck a restauré {n} jeu(x) interrompu(s) avant leur remplacement. Les sauvegardes ont été conservées.', { n: overview.replacement_recovery.recovered })}</div>}
          {!!overview?.replacement_recovery?.completed&&<div className="romdeck-notice">{t('ROMDeck a confirmé {n} remplacement(s) terminé(s) après redémarrage. Les anciennes versions restent sauvegardées.', { n: overview.replacement_recovery.completed })}</div>}
          {!!overview?.replacement_recovery?.blocked&&<div className="romdeck-error">{t('{n} remplacement(s) exigent une récupération manuelle. Aucun fichier n’a été supprimé.', { n: overview.replacement_recovery.blocked })}</div>}
          <div className="romdeck-notice">{t('Les ROMs et BIOS existants ne sont jamais supprimés par les scans.')}</div>
        </>}
        {/* Audit G-01: without a catalogue, Discover explains it and offers to add one or to go on without. */}
        {tab==='Découvrir'&&!selectedCatalog&&<RommShelf busy={busy} perform={perform}/>}
        {tab==='Découvrir'&&config&&!config.catalog_url&&<div className="romdeck-catalog-setup">
          <h2>{t('Ajouter un catalogue')}</h2>
          <p>{t('Le catalogue est une liste de jeux de console, avec pour chacun les fichiers que ce service déclare autorisés. Il est facultatif : votre bibliothèque, les émulateurs, les BIOS importés, les manettes et Steam fonctionnent sans lui.')}</p>
          <Text label={t('Adresse HTTPS du service GameSourceHub')} value={catalogUrl} onChange={setCatalogUrl}/>
          <div className="romdeck-actions">
            <Action className="romdeck-primary-action romdeck-catalog-save" disabled={busy||!catalogUrl.trim().startsWith('https://')} onClick={()=>void perform(async()=>{
              await rpc.set('catalog_url',catalogUrl.trim());await loadOverview();return t('Catalogue enregistré · choisissez une console');})}>{t('Utiliser ce catalogue')}</Action>
            <Action className="romdeck-catalog-skip" onClick={()=>switchTab('Bibliothèque')}>{t('Continuer sans catalogue')}</Action>
          </div>
        </div>}
        {(tab==='Bibliothèque'||(tab==='Découvrir'&&!!config?.catalog_url)) && <>
          <h2>{t(tab)}</h2>
          {/* Visual pass, 25/11/2026: the catalogue counters stay on the results, not above a game page. */}
          {tab==='Découvrir'&&storeStatus&&!selectedCatalog&&<div className="romdeck-store-status">
            <span><strong>{formatCount(storeFacets.reduce((total,item)=>total+item.count,0))}</strong> {t('jeux console indexés')}</span>
            <span><strong>{storeFacets.length}</strong> {t('consoles prises en charge')}</span>
            <span>{storeStatus.offline_cached||storePageOffline?t('Cache hors ligne'):storeStatus.stale||storePageStale?t('Instantané périmé'):t('Catalogue à jour')}</span>{/* test console visual pass, 12/12/2026: GameSourceHub's version number left the player's line */}
          </div>}
          {tab==='Découvrir'&&storePageOffline&&<div className="romdeck-store-warning">{t('Résultats affichés depuis le dernier cache local disponible. L’installation exige un préflight réseau frais.')}</div>}
          {tab==='Découvrir'&&!storePageOffline&&storePageStale&&<div className="romdeck-store-warning">{t('Cette page appartient à un snapshot périmé ; actualisez avant toute installation.')}</div>}
          {tab==='Découvrir'&&(storeError||storeFacetError)&&<div className="romdeck-store-warning">{storeError||storeFacetError}</div>}
          {/* Lot 4 (test machine, 19/11/2026): hidden with display:none, the results stayed in Steam's
              gamepad tree; « up » from « Retour aux résultats » put the focus on the invisible,
              disabled « Suivant » and « down » did not bring it back. Not mounted at all now. */}
          {!(selectedRom||selectedCatalog)&&<div className="romdeck-results">
          <div className="romdeck-search romdeck-filter-panel">
            {/* Visual pass, 25/11/2026: advanced-filter toggle moved from its own row into the toolbar; the summary names the chosen console. */}
            <div className="romdeck-filter-toolbar"><div><strong>{tab==='Découvrir'?t('Explorer le catalogue'):t('Filtrer la bibliothèque')}</strong><span>{tab==='Découvrir'?[storeSystem?(storeFacets.find(item=>item.id===storeSystem)?.label||systemName(storeSystem)||storeSystem):'',activeStoreFilterCount?tn(activeStoreFilterCount,'{n} filtre actif','{n} filtres actifs'):t('Aucun filtre')].filter(Boolean).join(' · '):tn(libraryTotal||library.length,'{n} jeu','{n} jeux')}</span></div>
              <Focusable className="romdeck-filter-tools" flow-children="row">
                {tab==='Découvrir'&&resettableStoreFilterCount>0&&<Action className="romdeck-filter-reset" ariaLabel={t('Réinitialiser les filtres (touche Y)')} onClick={resetStoreFilters}>{t('Réinitialiser les filtres')} <small>Y</small></Action>}
                {/* Review (24/11/2026): four rows of filters before the first card in the Library; État, Raccourcis and Lettre fold here too. */}
                <div className="romdeck-advanced-filter-toggle"><Action ariaLabel={advancedFiltersOpen?t('Masquer les filtres avancés'):t('Afficher les filtres avancés')} onClick={()=>setAdvancedFiltersOpen(value=>!value)}>{advancedFiltersOpen?t('▴ Masquer'):t('▾ Filtres avancés')}{(tab==='Découvrir'?activeAdvancedFilterCount:(libraryPresence?1:0)+(libraryQuick?1:0))?' · '+t('{n} actif(s)',{ n: tab==='Découvrir'?activeAdvancedFilterCount:(libraryPresence?1:0)+(libraryQuick?1:0) }):''}</Action></div>
                {tab==='Découvrir'&&<Action className="romdeck-store-check" disabled={busy||!config?.catalog_url} onClick={onRefresh}>{t('Actualiser le catalogue')}</Action>}
              </Focusable>
            </div>
            <Text label={t('Rechercher un jeu')} value={browseQuery} onChange={v=>{tab==='Découvrir'?setStoreQuery(v):setLibraryQuery(v);setOffset(0)}} />
            <FilterRow label={tab==='Découvrir'?'Consoles':'Plateformes'} className="romdeck-platform-filter" flow="grid">{tab==='Bibliothèque'&&<Action onClick={()=>{setLibrarySystem('');setOffset(0)}} selected={!librarySystem}>{t('Toutes plateformes')}</Action>}
              {tab==='Découvrir'&&<Action className={`romdeck-platform-all${!storeSystem?' romdeck-platform-current':''}`} onClick={()=>{setStoreSystem('');setOffset(0)}} selected={!storeSystem}>{t('Toutes consoles')}</Action>}
              {tab==='Découvrir'&&facetOffset>0&&<Action className="romdeck-facet-prev" onClick={()=>pageStoreFacet(Math.max(0,facetOffset-12),'romdeck-platform-choice',setFacetOffset)}>{t('Consoles précédentes')}</Action>}
              {tab==='Bibliothèque'&&libraryFacetOffset>0&&<Action className="romdeck-facet-prev" onClick={()=>pageStoreFacet(Math.max(0,libraryFacetOffset-12),'romdeck-library-platform-choice',setLibraryFacetOffset)}>{t('Plateformes précédentes')}</Action>}
              {(tab==='Découvrir'?orderedFacets.slice(facetOffset,facetOffset+12):libraryPlatforms.slice(libraryFacetOffset,libraryFacetOffset+12)).map(s=><Action className={tab==='Découvrir'?`romdeck-platform-choice${storeSystem===s.id?' romdeck-platform-current':''}`:'romdeck-library-platform-choice'} key={s.id} onClick={()=>{tab==='Découvrir'?setStoreSystem(s.id):setLibrarySystem(s.id);setOffset(0)}} selected={browseSystem===s.id}>{s.label} ({s.count})</Action>)}
              {tab==='Découvrir'&&<span className="romdeck-facet-page">{t('Consoles {a}–{b} / {c}', { a: storeFacets.length?facetOffset+1:0, b: Math.min(facetOffset+12,storeFacets.length), c: storeFacets.length })}</span>}
              {tab==='Découvrir'&&facetOffset+12<storeFacets.length&&<Action className="romdeck-facet-next" onClick={()=>pageStoreFacet(facetOffset+12,'romdeck-platform-choice',setFacetOffset)}>{t('Consoles suivantes')}</Action>}
              {tab==='Bibliothèque'&&libraryPlatforms.length>12&&<span className="romdeck-facet-page">{t('Plateformes {a}–{b} / {c}', { a: libraryFacetOffset+1, b: Math.min(libraryFacetOffset+12,libraryPlatforms.length), c: libraryPlatforms.length })}</span>}
              {tab==='Bibliothèque'&&libraryFacetOffset+12<libraryPlatforms.length&&<Action className="romdeck-facet-next" onClick={()=>pageStoreFacet(libraryFacetOffset+12,'romdeck-library-platform-choice',setLibraryFacetOffset)}>{t('Plateformes suivantes')}</Action>}
            </FilterRow>
            {tab==='Bibliothèque'&&advancedFiltersOpen&&<FilterRow label={'État'} className="romdeck-presence-filter">
              <Action onClick={()=>{setLibraryPresence('');setOffset(0)}} selected={!libraryPresence}>{t('Tous les jeux')}</Action>
              <Action className="romdeck-missing-filter" onClick={()=>{setLibraryPresence('missing');setOffset(0)}} selected={libraryPresence==='missing'}>{t('Fichiers absents ({n})', { n: overview?.database.missing ?? 0 })}</Action>
              {!!overview?.database.uninstalled&&<Action onClick={()=>{setLibraryPresence('uninstalled');setOffset(0)}} selected={libraryPresence==='uninstalled'}>{t('Désinstallés ({n})', { n: overview.database.uninstalled })}</Action>}
            </FilterRow>}
            {/* Audit R-21: quick filters, no virtual keyboard needed. */}
            {tab==='Bibliothèque'&&advancedFiltersOpen&&<FilterRow label={'Raccourcis'} className="romdeck-quick-filter">
              {([['',t('Aucun')],['never',t('Jamais lancés')],['week',t('Ajoutés cette semaine')],['multi',t('À plusieurs (2 joueurs et plus)')]] as const).map(([value,label])=>
                <Action key={value||'none'} className={libraryQuick===value?'romdeck-active':''} onClick={()=>{setLibraryQuick(value);setOffset(0)}} selected={libraryQuick===value}>{label}</Action>)}
            </FilterRow>}
            {tab==='Bibliothèque'&&advancedFiltersOpen&&<FilterRow label={'Lettre'} className="romdeck-letter-filter">
              {/* Lot 12 (test machine, 19/11/2026): a disabled « ◀ Lettres » was the row's entry point and Steam's
                  navigation never lands on a disabled button, so the whole Letter row was skipped going up
                  or down. The pagers are only shown when they can be used; paging refocuses a letter. */}
              {letterOffset>0&&<Action className="romdeck-facet-prev" onClick={()=>pageStoreFacet(Math.max(0,letterOffset-9),'romdeck-letter-choice',setLetterOffset)}>{t('◀ Lettres')}</Action>}
              {LETTERS.slice(letterOffset,letterOffset+9).map(letter=>{const value=letter==='#'?'other':`letter:${letter}`;
                return <Action key={letter} className={`romdeck-letter-choice${libraryQuick===value?' romdeck-active':''}`} onClick={()=>{setLibraryQuick(libraryQuick===value?'':value);setOffset(0)}} selected={libraryQuick===value}>{letter}</Action>;})}
              {letterOffset+9<LETTERS.length&&<Action className="romdeck-facet-next" onClick={()=>pageStoreFacet(letterOffset+9,'romdeck-letter-choice',setLetterOffset)}>{t('Lettres ▶')}</Action>}
            </FilterRow>}
            {tab==='Découvrir'&&advancedFiltersOpen&&<div className="romdeck-advanced-filters"><FilterRow label={'Régions'} className="romdeck-region-filter"><Action onClick={()=>{setRegion('');setOffset(0)}} selected={!region}>{t('Toutes régions')}</Action>
              {regionOffset>0&&<Action className="romdeck-facet-prev" onClick={()=>pageStoreFacet(Math.max(0,regionOffset-8),'romdeck-region-choice',setRegionOffset)}>{t('Régions précédentes')}</Action>}
              {storeRegions.slice(regionOffset,regionOffset+8).map(item=><Action className="romdeck-region-choice" key={item.id} onClick={()=>{setRegion(item.id);setOffset(0)}} selected={region===item.id}>{item.label} ({item.count})</Action>)}
              <span className="romdeck-facet-page">{t('Régions')} {storeRegions.length?regionOffset+1:0}–{Math.min(regionOffset+8,storeRegions.length)} / {storeRegions.length}</span>
              {regionOffset+8<storeRegions.length&&<Action className="romdeck-facet-next" onClick={()=>pageStoreFacet(regionOffset+8,'romdeck-region-choice',setRegionOffset)}>{t('Régions suivantes')}</Action>}
            </FilterRow>
            <FilterRow label="Langues" className="romdeck-language-filter"><Action onClick={()=>{setLanguage('');setOffset(0)}} selected={!language}>{t('Toutes langues')}</Action>
              {languageOffset>0&&<Action className="romdeck-facet-prev" onClick={()=>pageStoreFacet(Math.max(0,languageOffset-8),'romdeck-language-choice',setLanguageOffset)}>{t('Langues précédentes')}</Action>}
              {storeLanguages.slice(languageOffset,languageOffset+8).map(item=><Action className="romdeck-language-choice" key={item.id} onClick={()=>{setLanguage(item.id);setOffset(0)}} selected={language===item.id}>{item.label.toUpperCase()} ({item.count})</Action>)}
              <span className="romdeck-facet-page">{t('Langues {a}–{b} / {c}', { a: storeLanguages.length?languageOffset+1:0, b: Math.min(languageOffset+8,storeLanguages.length), c: storeLanguages.length })}</span>
              {languageOffset+8<storeLanguages.length&&<Action className="romdeck-facet-next" onClick={()=>pageStoreFacet(languageOffset+8,'romdeck-language-choice',setLanguageOffset)}>{t('Langues suivantes')}</Action>}
            </FilterRow>
            {storeSources.length>0&&<FilterRow label="Sources" className="romdeck-source-filter"><Action onClick={()=>{setStoreSource('');setOffset(0)}} selected={!storeSource}>{t('Toutes sources')}</Action>
              {sourceOffset>0&&<Action className="romdeck-facet-prev" onClick={()=>pageStoreFacet(Math.max(0,sourceOffset-8),'romdeck-source-choice',setSourceOffset)}>{t('Sources précédentes')}</Action>}
              {storeSources.slice(sourceOffset,sourceOffset+8).map(item=><Action className="romdeck-source-choice" key={item.id} onClick={()=>{setStoreSource(item.id);setOffset(0)}} selected={storeSource===item.id}>{item.label} ({item.count})</Action>)}
              <span className="romdeck-facet-page">{t('Sources {a}–{b} / {c}', { a: storeSources.length?sourceOffset+1:0, b: Math.min(sourceOffset+8,storeSources.length), c: storeSources.length })}</span>
              {sourceOffset+8<storeSources.length&&<Action className="romdeck-facet-next" onClick={()=>pageStoreFacet(sourceOffset+8,'romdeck-source-choice',setSourceOffset)}>{t('Sources suivantes')}</Action>}
            </FilterRow>}
            {storeGenres.length>0&&<FilterRow label="Genres" className="romdeck-genre-filter"><Action onClick={()=>{setStoreGenre('');setOffset(0)}} selected={!storeGenre}>{t('Tous genres')}</Action>
              {genreOffset>0&&<Action className="romdeck-facet-prev" onClick={()=>pageStoreFacet(Math.max(0,genreOffset-8),'romdeck-genre-choice',setGenreOffset)}>{t('Genres précédents')}</Action>}
              {storeGenres.slice(genreOffset,genreOffset+8).map(item=><Action className="romdeck-genre-choice" key={item.id} onClick={()=>{setStoreGenre(item.id);setOffset(0)}} selected={storeGenre===item.id}>{item.label} ({item.count})</Action>)}
              <span className="romdeck-facet-page">{t('Genres {a}–{b} / {c}', { a: storeGenres.length?genreOffset+1:0, b: Math.min(genreOffset+8,storeGenres.length), c: storeGenres.length })}</span>
              {genreOffset+8<storeGenres.length&&<Action className="romdeck-facet-next" onClick={()=>pageStoreFacet(genreOffset+8,'romdeck-genre-choice',setGenreOffset)}>{t('Genres suivants')}</Action>}
            </FilterRow>}
            <FilterRow label="Trier" className="romdeck-sort-filter">
              <Action onClick={()=>{setStoreSort('variants');setOffset(0)}} selected={storeSort==='variants'}>{t('Plus de versions')}</Action>
              <Action onClick={()=>{setStoreSort('title');setOffset(0)}} selected={storeSort==='title'}>{t('Titre A–Z')}</Action>
              <Action onClick={()=>{setStoreSort('title_desc');setOffset(0)}} selected={storeSort==='title_desc'}>{t('Titre Z–A')}</Action>
              <Action onClick={()=>{setHasCandidates(!hasCandidates);setOffset(0)}} selected={hasCandidates}>{t('Téléchargeable par ROMDeck')}</Action>
            </FilterRow></div>}
            {tab==='Découvrir'&&hasCandidates&&<div className="romdeck-muted">{t('Au moins un lien que ROMDeck peut télécharger lui-même (direct ou résolu par GameSourceHub) ; compatibilité, intégrité et destination restent vérifiées avant téléchargement.')}</div>}
          </div>
          <Focusable key={`${tab}:${browseSystem}:${offset}`} className="romdeck-grid" flow-children="grid">
            {(tab==='Bibliothèque'?library:catalogTiles).map((game,index)=><div key={game.id} id={`romdeck-result-${index}`} className="romdeck-game">
              <div className="romdeck-cover-frame" style={coverBackdrop((game as CatalogEntry|Rom).cover_url,(game as Rom).cover_source==='libretro'?game.system:'')}><CoverFallback game={game}/>{(game as CatalogEntry|Rom).cover_url?<img loading={index<8?'eager':'lazy'} decoding="async" className="romdeck-card-cover" src={(game as CatalogEntry|Rom).cover_url} alt={t('Jaquette de {title}',{ title: game.title })} onError={event=>{event.currentTarget.style.display='none'}} />:(game as Rom).local_cover&&<LocalCover romId={(game as Rom).id} className="romdeck-card-cover" alt={t('Jaquette de {title}',{ title: game.title })}/>}</div>
              {(()=>{const full=tab==='Découvrir'?((game as CatalogEntry).platform_label||game.system||t('Plateforme inconnue')):(systemName(game.system)||t('À identifier'));return <div className="romdeck-platform" title={full}>{game.system?shortSystemName(game.system,full):full}</div>;})()/* point 14: short name on a card */}
              {tab==='Bibliothèque'&&(game as Rom).present===0&&<small className="romdeck-card-missing">{(game as Rom).uninstalled_at?t('Désinstallé'):t('Fichier absent')}</small>}
              <div className="romdeck-game-title">{readableTitle(game.title)}</div>
              <FocusTitle text={readableTitle(game.title)}/>{/* the player's title; dumps, regions and the number of versions are on the sheet only */}
              <Action okLabel={t('Ouvrir la fiche')} className="romdeck-card-action" ariaLabel={t('Voir la fiche · {title}',{ title: game.title })} onClick={()=>tab==='Bibliothèque'
                ? chooseLibrary(game as Rom,index)
                : chooseCatalog(game as CatalogEntry,index)}>{t('Voir la fiche')}</Action>
            </div>)}
          </Focusable>
          {(tab==='Bibliothèque'?library:catalog).length===0 && <div className="romdeck-empty">{tab==='Découvrir'&&!config?.catalog_url?t('Configurez l’origine HTTPS GameSourceHub dans Paramètres.'):tab==='Découvrir'&&storeEmpty==='loading'?<span role="status" aria-live="polite">{t('Chargement du catalogue…')}</span>:tab==='Découvrir'&&storeEmpty==='unavailable'?t('Aucun jeu affiché : GameSourceHub ne répond pas et cette page n’est pas dans le cache hors ligne. Réessayez plus tard ; la bibliothèque reste accessible.'):tab==='Découvrir'&&!storeSystem?<>{storeQuery.trim().length===1?t('Choisissez une console prise en charge pour afficher ses jeux, ou cherchez un titre dans tout le catalogue.'):t('Aucun jeu de ce titre sur les consoles prises en charge.')}
            {(()=>{const last=storeFacets.find(item=>item.id===lastStoreSystem);
              const mine=storeFacets.filter(item=>item.id!==lastStoreSystem&&libraryPlatforms.some(own=>own.id===item.id)).slice(0,8);
              // Audit R-07: a starting point instead of the 87-console list.
              return (last||mine.length>0)&&<Focusable className="romdeck-system-filter romdeck-store-entry" flow-children="grid">
                {last&&<Action className="romdeck-store-entry-last romdeck-primary-action" onClick={()=>{setStoreSystem(last.id);setOffset(0);}}>{t('Dernière console : {a}',{ a: last.label })}</Action>}
                {mine.map(item=><Action key={item.id} className="romdeck-store-entry-mine" onClick={()=>{setStoreSystem(item.id);setOffset(0);}}>{item.label} <small>{tn(libraryPlatforms.find(own=>own.id===item.id)?.count||0,'{n} installé','{n} installés')}</small></Action>)}
              </Focusable>;})()}</>:tab==='Découvrir'&&storeError?t('Aucun jeu affiché : GameSourceHub ne répond pas et cette page n’est pas dans le cache hors ligne. Réessayez plus tard ; la bibliothèque reste accessible.'):tab==='Découvrir'&&[region,language,storeSource,storeGenre].some(Boolean)?<>{t('Aucun jeu de cette console avec ces filtres. Les listes de régions, langues, sources et genres sont communes à toutes les consoles : certaines valeurs n’ont aucun jeu ici.')}<Action className="romdeck-filter-reset-advanced" onClick={resetAdvancedStoreFilters}>{t('Retirer les filtres avancés (garder la console et la recherche)')}</Action></>:t('Aucun jeu pour ces filtres.')}</div>}
          <PagingBar store={tab==='Découvrir'} offset={offset} shown={library.length} storeTotal={storeTotal} libraryTotal={libraryTotal} counted={libraryCount.counted} setOffset={setOffset}/>
          </div>}
          {/* Audit R-17: the two game pages are rendered by src/gameDetail.tsx and src/catalogDetail.tsx. */}
          <GameDetail ctx={{ busy, cancelInlinePreview, closeGameDetail, closeSteamRemoveConfirm, config, controllerPlan, controllers, detailGroups, focusFirstAvailable, gameDetailRef, gameEmulators, gameSaves, hasDecklink, launchSelectedGame, loadOverview, openLaunchSetup, openSteamRemoveConfirm, perform, quickPlay, readiness, refreshCollections, refreshGameState, refreshSteam, rememberInlinePreviewFocus, removalFocusRef, restoreGameEmulatorFocus, restoreSettingsFocus, saveRestorePreview, selectedRom, setEmulatorArgs, setEmulatorInstallPlan, setEmulatorText, setEmulatorUpdatePlan, setGameEmulators, setGameSaves, setLibrary, setRestoreResultFocus, setSaveRestorePreview, setSelectedRom, setSourcePin, setSteamRemoveConfirm, setSystem, setSystemAssetPage, setSystemAssetPlans, setSystemAssets, setSystemReturnId, setTab, setUninstallPreview, setUninstallSet, sourcePin, steamCandidate, steamPreview, steamRemoveConfirm, steamRemoveConfirmRef, systemName, systems, toggleDetailGroup, uninstallPreview, uninstallSet }}/>
          <CatalogDetail ctx={{ busy, chooseCatalog, cancelInlinePreview, closeGameDetail, config, focusFirstAvailable, gameDetailRef, loadOverview, openScreenshot, pageStoreFacet, perform, releases, rememberInlinePreviewFocus, restoreStorePreviewFocus, restoreSupplementFocus, selectedCatalog, selectedReleaseSources, setMessage, setSelectedReleaseSources, setStoreAcquisitionPlans, setStoreInstallPlans, setStoreSupplementPreviews, setStoreSupplements, setTab, storeAcquisitionPlans, storeDetail, storeInstallPlans, storeStatus, storeSupplementPreviews, storeSupplements, supplementCloseFocusRef }}/>
        </>}
        {/* Audit R-17 (lot 6): the Downloads tab has its own state and its own 2 s poll. */}
        {tab==='Téléchargements' && <DownloadsTab busy={busy} perform={perform} onError={setError} openRom={openInstalledRom} openSystem={openSystemConfiguration}/>}
        {/* Audit R-17: Systems rendered by src/systemsTab.tsx; the page keeps its state. */}
        {tab==='Systèmes' && <SystemsTab ctx={{ busy, cancelInlinePreview, chooseFile, closeSystemDetail, config, currentSystemInfo, emulatorArgs, emulatorInstallPlan, emulatorText, emulatorUpdatePlan, loadOverview, loadSystemAssetPage, perform, rememberInlinePreviewFocus, restoreSystemActionFocus, setEmulatorArgs, setEmulatorInstallPlan, setEmulatorText, setEmulatorUpdatePlan, setSystem, setSystemAssetImportPlans, setSystemAssetMine, setSystemAssetPage, setSystemAssetPlans, setSystemAssets, setSystemQuery, setSystemReturnId, setSystemView, setTab, system, systemAssetImportPlans, systemAssetMine, systemAssetPage, systemAssetPlans, systemAssets, systemCounts, systemDetailRef, systemQuery, systemResults, systemUsesRetroarch, systemView, systems }}/>}
        {tab==='Paramètres' && <SettingsTab ctx={{ settingsBackRef, busy, catalogUrl, chooseFile, chooseFolder, config, configDirty, defaultLocations, downloadRootText, focusFirstAvailable, installText, layoutRef, loadOverview, onRefresh, onScan, openUpdateConfirm, overview, perform, pickInto, pluginUpdate, quickSetup, quickStorageSetup, refreshCollections, refreshEmuDeck, restoreSettingsFocus, retroarchSaveText, saveList, saveLocations, setCatalogUrl, setDownloadRootText, setInstallText, setPluginUpdate, setRetroarchSaveText, setSaveLocations, setSetting, setTab, setUpdateConfirm, systemName, tab, updateConfig }}/>}
      </Focusable>
      {selectedScreenshot&&<div className="romdeck-launch-overlay" role="dialog" aria-modal="true" aria-label={t('Capture du jeu agrandie')}>
        <Focusable className="romdeck-launch-dialog romdeck-screenshot-dialog" ref={screenshotDialogRef as any} flow-children="column" onCancelButton={closeScreenshot}>
          <img src={selectedScreenshot.url} decoding="async" alt={t('Capture {a} agrandie',{ a: selectedScreenshot.index+1 })} />
          {(()=>{const shots=(storeDetail?.metadata?.screenshots||[]).slice(0,6);const step=(delta:number)=>{const index=(selectedScreenshot.index+delta+shots.length)%shots.length;setSelectedScreenshot({url:shots[index],index});};
            // Browse the gallery without closing it (controller: left/right between the two buttons).
            return shots.length>1&&<Focusable className="romdeck-screenshot-nav" flow-children="row">
              <Action onClick={()=>step(-1)}>{t('◀ Capture précédente')}</Action>
              <span className="romdeck-muted">{t('{a} sur {n}',{ a: selectedScreenshot.index+1, n: shots.length })}</span>
              <Action className="romdeck-screenshot-next" onClick={()=>step(1)}>{t('Capture suivante ▶')}</Action>
            </Focusable>;})()}
          <Action onClick={closeScreenshot}>{t('Fermer la capture')}</Action>
        </Focusable>
      </div>}
      {updateConfirm&&pluginUpdate?.latest&&<div className="romdeck-launch-overlay" role="dialog" aria-modal="true" aria-label={t('Confirmer la mise à jour de ROMDeck')}>
        <Focusable className="romdeck-launch-dialog" ref={updateConfirmRef as any} flow-children="column" onCancelButton={closeUpdateConfirm}>
          <div className="romdeck-launch-heading"><div><div className="romdeck-eyebrow">{t('Mise à jour contrôlée')}</div><h2>{t('Installer {version}',{ version: pluginUpdate.latest })}</h2></div><span>{t('depuis {repo}',{ repo: pluginUpdate.repo })}</span></div>
          <p>{t('Version actuelle :')} <strong>{pluginUpdate.current}</strong> {t('· archive')} <strong>{pluginUpdate.asset_name||t('Decky ZIP')}</strong> · {prettyBytes(pluginUpdate.asset_size)}.</p>
          {pluginUpdate.release_summary&&<div className="romdeck-job"><strong>{pluginUpdate.release_title||pluginUpdate.latest}</strong><small>{pluginUpdate.release_summary}</small></div>}
          <div className="romdeck-store-warning">{pluginUpdate.install_method==='decky'
            ?t('Decky Loader installe les plugins : ROMDeck lui confie l’asset officiel annoncé et son SHA-256 ({sha}). Decky vérifie l’archive, demande sa propre confirmation, puis recharge ROMDeck.',{ sha: (pluginUpdate.asset_sha256||'').slice(0,12) })
            :t('ROMDeck téléchargera uniquement l’asset officiel annoncé, vérifiera son SHA-256 et son manifeste, conservera la version actuelle pour rollback, puis demandera un rechargement de Decky.')}</div>
          <div className="romdeck-actions"><Action disabled={busy||!pluginUpdate.confirmation_token||(pluginUpdate.install_method==='decky'&&!pluginUpdate.asset_sha256)} onClick={()=>perform(async()=>{
              if(pluginUpdate.install_method==='decky'){
                // test machine, 16/11/2026: Decky Loader (root) owns ~/homebrew/plugins and the
                // plugin got « Permission denied » replacing itself; Decky's own installer
                // downloads the archive, checks this SHA-256 and asks for confirmation.
                const backend=(window as any).DeckyBackend;
                if(!backend?.call) throw new Error(t('Installateur Decky Loader indisponible'));
                setUpdateConfirm(false);
                await backend.call('utilities/install_plugin',pluginUpdate.asset_url,pluginUpdate.plugin_name||'ROMDeck',
                                   pluginUpdate.latest!.replace(/^v/,''),pluginUpdate.asset_sha256,2);
                return t('Installation confiée à Decky Loader · confirmez dans sa fenêtre');
              }
              const result=await rpc.updateInstall(pluginUpdate.latest!,pluginUpdate.confirmation_token);
              setUpdateConfirm(false);setPluginUpdate(await rpc.updateStatus());
              return result.restart_required?t('Mise à jour installée · rechargez le plugin ROMDeck'):t('Mise à jour installée');
            })}>{t('Confirmer l’installation')}</Action>
            <Action disabled={busy} onClick={closeUpdateConfirm}>{t('Annuler')}</Action></div>
        </Focusable>
      </div>}
      {launchSetup&&selectedRom&&controllerPlan&&<div className="romdeck-launch-overlay" role="dialog" aria-modal="true" aria-label={t('Configuration des manettes avant lancement')}>
        <Focusable className="romdeck-launch-dialog" ref={launchSetupRef as any} flow-children="column" onCancelButton={closeLaunchSetup}>
          <div className="romdeck-launch-heading"><div><div className="romdeck-eyebrow">{t('AVANT DE JOUER')}</div><h2>{t('Configurer les joueurs')}</h2></div><span>{selectedRom.system?.toUpperCase()} · {controllerPlan.adapter||t('émulateur à choisir')}</span></div>
          <p>{controllerPlan.detected?t('{a} manette(s) détectée(s)', { a: controllerPlan.detected }):t('Aucune manette détectée par Steam')} {t('· capacité effective')} {controllerPlan.effectiveMaxLocalPlayers||controllerPlan.maxLocalPlayers||1} {t('joueur(s).')}</p>
          <h3>{t('1 · Joueurs et ports')}</h3>
          <div className="romdeck-player-stepper"><Action disabled={launchPlayers<=1||busy} onClick={()=>changeLaunchPlayers(launchPlayers-1)}>−</Action><strong>{launchPlayers>1?t('{n} joueurs',{ n: launchPlayers }):t('{n} joueur',{ n: launchPlayers })}</strong><Action disabled={busy||launchPlayers>=controllerMaximum(controllerPlan,launchLayout)} onClick={()=>changeLaunchPlayers(launchPlayers+1)}>+</Action></div>
          {controllerPlan.canReorder&&controllerPlan.detected>1&&<p className="romdeck-controller-help">{t('Choisissez la manette de chaque joueur avec ◀ et ▶. Une manette déjà utilisée est échangée automatiquement : aucun doublon possible.')}</p>}
          {controllerPlan.canReorder&&controllerPlan.detected>0&&<div className="romdeck-controller-probe">
            <Action disabled={busy} className={controllerProbePlayer!==null?'romdeck-mode-selected':''} onClick={()=>{
              if(controllerProbePlayer!==null){setControllerProbePlayer(null);setControllerProbeStatus(t('Identification annulée'));return;}
              setControllerVerified([]);setControllerProbeStatus(t('Joueur 1 : appuyez sur A avec sa manette'));setControllerProbePlayer(0);
            }}>{controllerProbePlayer===null?t('Identifier les manettes'):t('Joueur {n} · appuyez sur A',{ n: controllerProbePlayer+1 })}</Action>
            <small role="status" aria-live="polite">{controllerProbeStatus||t('Chaque joueur appuie sur A avec sa manette, dans l’ordre : J1, puis J2… Sa place lui est attribuée.')}</small>
          </div>}
          <div className="romdeck-controller-slots">{Array.from({length:launchPlayers},(_,index)=>{
            const assigned=controllerOrder(launchOrder,launchPlayers,controllerPlan.detected)[index];
            const name=controllerNames(controllerPlan.detected)[assigned]||t('Manette {n}',{ n: assigned+1 });
            const selectedLayout=launchLayouts[index]||launchLayout;
            const mapping=launchMappings[index]||'standard';
            const testing=controllerTestPlayer===index;
            return <div key={index} className={`romdeck-controller-slot${controllerVerified.includes(index)?' romdeck-controller-verified':''}`}><b>{t('Joueur {n}',{ n: index+1 })}{controllerVerified.includes(index)?t(' · identifiée'):''}</b>
              <ControllerArtwork layout={selectedLayout} pressed={testing?controllerTestButtons:[]}/>
              {controllerPlan.canReorder&&controllerPlan.detected>1?<div className="romdeck-controller-assignment"><Action disabled={busy} onClick={()=>cycleController(index,-1)}>◀</Action><span title={name}>{name}</span><Action disabled={busy} onClick={()=>cycleController(index,1)}>▶</Action><Action className="romdeck-controller-vibrate" disabled={busy} ariaLabel={t('Faire vibrer la manette du joueur {a}', { a: index+1 })} onClick={()=>void testControllerVibration(index)}>{t('Vibrer')}</Action></div>:<span>{name}</span>}
              <small>{controllerPlan.canReorder?`Port ${index+1} · index Steam/SDL ${assigned+1}`:t('Port {a} · ordre automatique de l’émulateur', { a: index+1 })}</small>
              {controllerPlan.perPlayerLayouts&&<div className="romdeck-player-layouts" aria-label={t('Type de contrôleur du joueur {a}', { a: index+1 })}>
                {controllerPlan.layouts.map(item=><Action key={item.id} className={selectedLayout===item.id?'romdeck-controller-type-selected':''} disabled={busy} onClick={()=>selectPlayerLayout(index,item.id)}><ControllerArtwork layout={item.id}/><span>{item.label}</span></Action>)}
              </div>}</div>;
          })}</div>
          <Action className="romdeck-launch-advanced" ariaLabel={launchAdvanced?t('Masquer les options avancées'):t('Afficher les options avancées')} disabled={busy} onClick={()=>{
            if(launchAdvanced){setControllerTestPlayer(null);setControllerCalibrating(null);setControllerProbePlayer(null);}
            setLaunchAdvanced(value=>!value);}}>{launchAdvanced?t('▴ Masquer les options avancées'):t('▾ Options avancées : tester, calibrer, boutons')}</Action>
          {launchAdvanced&&<>
          <div className="romdeck-controller-tools">{Array.from({length:launchPlayers},(_,index)=>{
            const mapping=launchMappings[index]||'standard',faces=controllerFaceOrder(mapping),tuning=launchTunings[index]||{deadzone:10,invertY:false,rumble:false},testing=controllerTestPlayer===index,calibrating=controllerCalibrating===index,calibration=controllerCalibration[index];
            return <div className="romdeck-controller-tool" key={index}><strong>{t('Joueur {n}',{ n: index+1 })}</strong><Focusable className="romdeck-actions romdeck-controller-test-row" flow-children="row">
              <Action className={testing?'romdeck-mode-selected':''} disabled={busy} onClick={()=>{setControllerTestPlayer(testing?null:index);setControllerCalibrating(null);setControllerTestButtons([]);setControllerTestAxes([])}}>{testing?t('Arrêter le test'):t('Tester les boutons')}</Action>
              <Action className={calibrating?'romdeck-mode-selected':''} disabled={busy} onClick={()=>{setControllerTestPlayer(index);setControllerCalibrating(calibrating?null:index);if(!calibrating)setControllerCalibration(previous=>({...previous,[index]:{min:[],max:[]}}))}}>{calibrating?t('Terminer le calibrage'):t('Calibrer les sticks')}</Action>
              <Action disabled={busy} onClick={()=>void testControllerVibration(index)}>{t('Tester la vibration')}</Action>
            </Focusable>{controllerPlan.canCustomize&&<div className="romdeck-face-editor"><small>{t('Bouton émulé → bouton physique')}</small><div className="romdeck-face-grid">{CONTROLLER_FACES.map((face,logical)=><Action key={face} disabled={busy} onClick={()=>cyclePlayerFace(index,logical)}><b>{face}</b><span>→ {faces[logical]}</span></Action>)}</div><Action disabled={busy||mapping==='standard'} onClick={()=>resetPlayerMapping(index)}>{t('Disposition standard')}</Action></div>}
            {controllerPlan.canTune&&<div className="romdeck-controller-tuning"><small>{t('Réglages persistants')}</small><div className="romdeck-deadzone"><Action disabled={busy||tuning.deadzone<=0} onClick={()=>setLaunchTunings(values=>values.map((value,player)=>player===index?{...value,deadzone:Math.max(0,value.deadzone-2)}:value))}>−</Action><span>{t('Zone morte')} {tuning.deadzone} %</span><Action disabled={busy||tuning.deadzone>=40} onClick={()=>setLaunchTunings(values=>values.map((value,player)=>player===index?{...value,deadzone:Math.min(40,value.deadzone+2)}:value))}>+</Action></div><div className="romdeck-actions"><Action className={tuning.invertY?'romdeck-mode-selected':''} disabled={busy} onClick={()=>setLaunchTunings(values=>values.map((value,player)=>player===index?{...value,invertY:!value.invertY}:value))}>{t('Inverser l’axe Y')}</Action><Action className={tuning.rumble?'romdeck-mode-selected':''} disabled={busy} onClick={()=>setLaunchTunings(values=>values.map((value,player)=>player===index?{...value,rumble:!value.rumble}:value))}>{t('Vibration persistante')}</Action></div></div>}
            {testing&&<div className="romdeck-controller-live" role="status" aria-live="polite"><span>{controllerTestButtons.some(Boolean)?controllerTestButtons.map((active,button)=>active?['A','B','X','Y','L1','R1','L2','R2','−','＋','L3','R3','↑','↓','←','→'][button]||`B${button}`:'').filter(Boolean).join(' · '):t('Appuyez sur un bouton ou bougez un stick')}</span><small>{t('Axes :')} {controllerTestAxes.length?controllerTestAxes.join(' · '):t('en attente')}</small>{calibration&&<small>{t('Plage observée :')} {calibration.min.map((value,axis)=>`A${axis} ${value.toFixed(2)}…${(calibration.max[axis]??value).toFixed(2)}`).join(' · ')||t('bougez chaque stick dans toutes les directions')}</small>}<small>{t('Gyroscope/mouvement : seulement si le navigateur et la manette l’exposent ; aucune donnée absente n’est simulée.')}</small></div>}</div>;
          })}</div>
          <div className="romdeck-controller-preset"><strong>{t('Profil réutilisable')}</strong><div className="romdeck-actions"><Action disabled={busy} onClick={saveControllerPreset}>{t('Enregistrer pour cette console')}</Action><Action disabled={busy||!controllerPresetAvailable} onClick={loadControllerPreset}>{t('Restaurer le profil canapé')}</Action></div><small>{t('Le profil conserve les types et boutons, jamais les identifiants privés des périphériques.')}</small></div>
          {controllerDeviceNotice&&<div className="romdeck-msg" role="status" aria-live="polite">{controllerDeviceNotice}</div>}
          </>}
          {!controllerPlan.canReorder&&controllerPlan.detected>1&&<p className="romdeck-controller-help">{controllerPlan.adapter} {t('utilise l’ordre automatique Steam/SDL. ROMDeck n’affiche pas une identification P1/P2 qu’il ne pourrait pas appliquer.')}</p>}
          {!!controllerPlan.layouts?.length&&!controllerPlan.perPlayerLayouts&&<><h3>{t('2 · Type de contrôleur')}</h3><div className="romdeck-layout-choice">
            {controllerPlan.layouts.map(item=><Action key={item.id} className={launchLayout===item.id?'romdeck-mode-selected':''} disabled={busy} onClick={()=>selectLaunchLayout(item.id)}><ControllerArtwork layout={item.id}/><span>{item.label}{item.maxPlayers?t(' · max {a} joueur(s)', { a: item.maxPlayers }):''}<br/><small>{item.note}</small></span></Action>)}
          </div></>}
          {controllerPlan.perPlayerLayouts&&<p className="romdeck-controller-help">{t('Chaque joueur peut utiliser sa propre disposition. Le profil affiche et enregistre séparément le port, la manette physique et le type émulé.')}</p>}
          {launchAdvanced&&<div className="romdeck-topology"><strong>{t('Topologie proposée')}</strong><p>{controllerPlan.perPlayerLayouts?launchLayouts.slice(0,launchPlayers).map((layout,index)=>`J${index+1} ${controllerPlan.layouts.find(item=>item.id===layout)?.label||layout}`).join(' · '):controllerTopology(controllerPlan.adapter,selectedRom.system,launchPlayers,launchLayout)}</p><small>{controllerPlan.note}</small></div>}
          <h3>{controllerPlan.layouts?.length?'3':'2'} {t('· Mode de configuration')}</h3>
          <div className="romdeck-mode-grid">
            <Action className={launchControllerMode==='romdeck'?'romdeck-mode-selected':''} disabled={!controllerPlan.canPrepare||controllerPlan.configuration.drifted||busy} onClick={()=>setLaunchControllerMode('romdeck')}>{t('Profil ROMDeck isolé')}<br/><small>{t('Sauvegarde et rollback automatiques')}</small></Action>
            <Action className={launchControllerMode==='existing'?'romdeck-mode-selected':''} disabled={busy} onClick={()=>setLaunchControllerMode('existing')}>{t('Conserver la configuration actuelle')}<br/><small>{t('Aucun fichier émulateur modifié')}</small></Action>
          </div>
          {controllerPlan.configuration.drifted&&<div className="romdeck-error">{t('Le profil a été modifié hors de ROMDeck. Gardez vos réglages (ROMDeck n’y touchera plus pour ce jeu) pour lancer avec, ou refaites un profil ensuite.')}</div>}
          {controllerPlan.configuration.drifted&&<div className="romdeck-actions"><Action disabled={busy} onClick={()=>perform(async()=>{
            if(!selectedRom)throw new Error(t('ROM absente'));
            const result=await rpc.controllerForget(selectedRom.id);
            if(!result.ok)throw new Error(result.reason||t('Action refusée'));
            await refreshGameState();return t('Réglages manettes gardés : ROMDeck n’y touche plus pour ce jeu');
          })}>{t('Garder mes réglages manettes')}</Action></div>}
          {controllerPlan.configuration.prepared&&!controllerPlan.configuration.drifted&&<div className="romdeck-msg">{t('Profil manettes prêt :')} {controllerPlan.configuration.players} {t('joueur(s)')} · {(controllerPlan.configuration.layouts||[controllerPlan.configuration.layout||'standard']).map(layout=>controllerPlan.layouts.find(item=>item.id===layout)?.label||layout).join(' · ')}.</div>}
          {readiness?.versionCompatibility&&<VersionCompatibilityPanel compatibility={readiness.versionCompatibility} prelaunch/>}
          {!readiness?.launchable&&<div className="romdeck-store-warning">{t('Le lancement restera verrouillé après la configuration :')} {readiness?.reason||t('les prérequis du jeu ne sont pas encore validés')}.</div>}
          {!controllerPlan.canPrepare&&launchPlayers>1&&<div className="romdeck-store-warning">{t('Configuration automatique non certifiée pour')} {controllerPlan.adapter}{t('. Conservez le profil actuel après avoir vérifié les ports dans l’émulateur, ou ouvrez Systèmes pour être guidé.')}</div>}
          {launchControllerMode==='existing'&&launchPlayers>1&&<div className="romdeck-store-warning">{t('ROMDeck ne modifiera aucun port dans ce mode. Vérifiez que la configuration actuelle de')} {controllerPlan.adapter} {t('contient bien')} {launchPlayers} {t('manettes avant de lancer.')}</div>}
          {controllerPlan.issues.map(issue=><small key={`${issue.owner}:${issue.code}`}>{issue.detail}</small>)}
          <div className="romdeck-launch-summary"><strong>{controllerPlan.layouts?.length?'4':'3'} {t('· Vérification')}</strong><span>{launchPlayers} {t('joueur(s)')} · {controllerPlan.perPlayerLayouts?launchLayouts.slice(0,launchPlayers).map((layout,index)=>`J${index+1} ${controllerPlan.layouts.find(item=>item.id===layout)?.label||layout}`).join(' · '):(controllerPlan.layouts.find(item=>item.id===launchLayout)?.label||t('profil standard'))} · {launchControllerMode==='romdeck'?t('profil isolé ROMDeck'):t('configuration existante')} · {steamPreview?.mapping?t('lancement Steam'):t('raccourci Steam créé automatiquement')}</span></div>
          <div className="romdeck-actions">
            <Action className="romdeck-primary-action romdeck-launch-go" disabled={busy||!readiness?.launchable||(launchControllerMode==='romdeck'&&!controllerPlan.canPrepare)} onClick={()=>perform(()=>launchSelectedGame())}>{launchControllerMode==='romdeck'?t('Enregistrer puis lancer'):t('Lancer sans modifier')}</Action>
          </div>
          {/* test console, 22/11/2026: a failed launch wrote its message on the page behind this dialog; nothing showed. */}
          {(error||message)&&<div className={error?'romdeck-error romdeck-launch-feedback':'romdeck-msg romdeck-launch-feedback'} role="status">{error||message}</div>}
          {/* test console, 22/11/2026: going down landed on the secondary save first; the main action now comes first. */}
          <div className="romdeck-actions romdeck-launch-secondary">
            {controllerPlan.canPrepare&&<Action disabled={busy||launchControllerMode!=='romdeck'||controllerPlan.configuration.drifted} onClick={()=>perform(async()=>{
              const prepared=await prepareControllerSelection();if(setupFromSteam){setupFromSteam=false;setLaunchSetup(false);callNavigation('NavigateBack');}
              return prepared.unchanged?t('Ce profil manettes est déjà enregistré'):t('Profil manettes enregistré avec sauvegarde automatique');
            })}>{t('Enregistrer ce profil manettes')}</Action>}
            <Action disabled={busy} onClick={closeLaunchSetup}>{t('Retour au jeu')}</Action>
            {!controllerPlan.canPrepare&&<Action disabled={busy} onClick={()=>{setLaunchSetup(false);setSystemReturnId(selectedRom.system||'');setSystem(selectedRom.system||'');setTab('Systèmes')}}>{t('Configurer l’émulateur')}</Action>}</div>
          {/* 23/11/2026: the public rooms before the launch, as GameDeck lists its launchers' servers (after the
              main actions, so going down from « Lancer » still reaches them first). */}
          {['retroarch','eden','dolphin-emu','ppsspp'].includes(controllerPlan.adapter)&&
            <PublicLobbyList romId={selectedRom.id} busy={busy} perform={perform} restoreFocus={restoreSettingsFocus}
              loadClass="romdeck-launch-lobbies-load" title={t('Jouer en ligne : salons publics')}/>}
        </Focusable>
      </div>}
    </Focusable>
  </div>;
}
