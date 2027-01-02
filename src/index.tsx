import { definePlugin, routerHook } from '@decky/api';
import { PanelSection, PanelSectionRow, staticClasses, useQuickAccessVisible } from '@decky/ui';
import { useEffect, useRef, useState } from 'react';
import { FaGamepad } from 'react-icons/fa';
import { ControllerArtwork, RomdeckPage, requestResume } from './page';
import { applySteamGamePagePatch } from './steamGamePage';
import { rpc, BackendBusyError, Overview, ControllerOverlay, LaunchNotice, Rom, serviceNotReady } from './rpc';
import { ServiceUnavailablePanel } from './serviceState';
import { PanelButton } from './uiControls'; import { Panel } from './surface/index';
import { readableTitle } from './romTitle';
import { errorText } from './jobLabels';
import { refreshLanguage, t, tx } from './i18n';
import { RomdeckErrorBoundary } from './errorBoundary';
import { callNavigation, deckyClass, missingDeckyExports } from './deckyExports';
import { startJobNotifier } from './jobNotifier';
import { startUpdateNotifier } from './updateNotifier';
import { startEmulatorUpdater } from './emulatorUpdater';
import { startPresence } from './presence';
import { startNetplayLaunch } from './netplayLaunch';
import { setMainMenuEntry } from './steamMainMenuEntry';
import { runArtworkCatchUp } from './artworkCatchUp';
import { managedShortcutGone, pruneArtworkSignatures, runSteamShortcut, syncMissingSteamArtwork } from './steamBridge';
import { EMULATOR_NAMES } from './emulatorNames';
import { LaunchRepairButton } from './autopilotPanel';
import { mergedButtons, onChange, useSteamButtonTest } from './steamButtonTest';
import { focusControllerElement } from './controllerNavigation';
import { startAll } from './pluginStart';
import { appStore, mainRunningAppId, runningApps } from './steamInternals';
import { registerRomdeckStore } from './romdeckStore';
import { registerRomHandoff } from './romHandoff';
import { clearStaleTrialMark } from './trialMark';

const ROUTE = '/romdeck';
// Audit (07/12/2026): Steam's small text is about 12 px in the Quick Access menu; 13 px at least on a television.
const QAM_SMALL = { fontSize: 16 } as const;
  // test console 20/12: no text under 16 px in the panel
{ const missing = missingDeckyExports(); if (missing.length) console.warn('[ROMDeck] Decky/Steam exports missing:', missing.join(', ')); }

// Closing only after Navigate left the Quick Access menu open over ROMDeck on the test machine:
// close it first, navigate, then close again once Steam has switched the route.
/** AppID Steam runs, 0 when none: the backend then skips its /proc pass (audit v3 B-05). */
function runningAppId(): number {
  return mainRunningAppId();
}

function openRomdeckRoute() {
  callNavigation('CloseSideMenus');
  callNavigation('Navigate', ROUTE);
  window.setTimeout(() => { callNavigation('CloseSideMenus'); }, 120);
}

function Content() {
  // Audit: Steam's language read again each time the panel opens.
  useState(() => refreshLanguage());
  const [health, setHealth] = useState<Overview | null>(null);
  const [overlay, setOverlay] = useState<ControllerOverlay | null>(null);
  const [overlayMappings, setOverlayMappings] = useState<string[]>([]);
  const [overlayPlayer, setOverlayPlayer] = useState(0);
  const [overlayBusy, setOverlayBusy] = useState(false);
  const [overlayNotice, setOverlayNotice] = useState('');
  const [overlayTesting, setOverlayTesting] = useState(false);
  const [dolphinState, setDolphinState] = useState('');
  const [overlayTestButtons, setOverlayTestButtons] = useState<boolean[]>([]);
  const [overlayTestVgpButtons, setOverlayTestVgpButtons] = useState<boolean[]>([]);
  const [overlayTestAxes, setOverlayTestAxes] = useState<number[]>([]);
  const [overlayTestSeconds, setOverlayTestSeconds] = useState(0);
  const [error, setError] = useState('');
  const [lastGame, setLastGame] = useState<Rom | null>(null);
  const [launchNotice, setLaunchNotice] = useState<LaunchNotice | null>(null);
  // Console review, 12/12/2026, point 9: « Fermer … et lancer », confirmed with the focus on « Garder … ».
  const [closeConfirm, setCloseConfirm] = useState(false);
  const [closeState, setCloseState] = useState('');
  const keepRef = useRef<HTMLDivElement>(null);
  useEffect(()=>{
    if(!closeConfirm)return;
    const frame=requestAnimationFrame(()=>{const button=keepRef.current?.querySelector<HTMLElement>('button');if(button)focusControllerElement(button);});
    return()=>cancelAnimationFrame(frame);
  },[closeConfirm]);
  const [healthTry, setHealthTry] = useState(0);
  // Console charter (12/12/2026): Decky keeps this panel mounted after the Quick Access menu closes.
  // Robustness review (24/12/2026): « Reprendre » and the game count were read once, at mount; they are read again
  // each time the menu opens.
  const qamVisible=useQuickAccessVisible();
  useEffect(() => {
    if(!qamVisible)return;
    // Audit v3 B-04: a busy backend answers « occupé » after 6 s, then the panel asks again.
    // Audit: while the backend is still starting (or overran its start bound), asked again every 2 s.
    let live = true, timer = 0;
    const load = () => rpc.health().then(value => {
      if (!live) return;
      setHealth(value); setError('');
      const status = serviceNotReady(value);
      if (status && (status.state === 'starting' || status.code === 'timeout')) timer = window.setTimeout(load, 2000);
    }).catch(e => {
      if (!live) return;
      setError(errorText(e));
      if (e instanceof BackendBusyError) timer = window.setTimeout(load, 4000);
    });
    void load();
    return () => { live = false; window.clearTimeout(timer); };
  }, [healthTry, qamVisible]);
  const notReady = serviceNotReady(health);
  useEffect(() => { if (!notReady && qamVisible) rpc.recentGames(1).then(rows => setLastGame(rows[0] || null)).catch(() => {}); }, [!notReady, qamVisible]);
  // Its reads went on every 2 or 10 s behind a game. They run only while the menu shows; reopening it reads at once.
  useEffect(() => {
    if(!qamVisible)return;
    // 2 s while a game runs or a remap waits, 10 s otherwise (audit R-18): the panel can
    // stay open on the side of a game, on the machine that runs the emulator.
    let live=true,busy=false,timer=0,active=false;
    const schedule=()=>{if(live)timer=window.setTimeout(refresh,active?2000:10000);};
    const refresh=async()=>{
      if(busy)return;busy=true;
      try{
        const count=Array.from(navigator.getGamepads?.()||[]).filter(Boolean).length;
        const [value,notice]=await Promise.all([rpc.controllerOverlay(count,runningAppId()),rpc.launchNotice().catch(()=>null)]);
        if(!live)return;
        // Lot 3: a remap given up after repeated failures is not an activity to watch at 2 s.
        active=Boolean(value.active||(value.pending.queued&&!value.pending.exhausted));
        setLaunchNotice(notice&&notice.active?notice:null);
        setOverlay(previous=>{
          if(value.romId!==previous?.romId){
            const mappings=(value.pending.queued?value.pending.mappings:value.configuration.mappings)||[];
            setOverlayMappings(mappings);setOverlayPlayer(0);setOverlayNotice('');setOverlayTesting(false);
          }
          if(!value.active)setOverlayTesting(false);
          return value;
        });
      }catch(e){if(live)setOverlayNotice(errorText(e));}
      finally{busy=false;schedule();}
    };
    void refresh();
    return()=>{live=false;window.clearTimeout(timer);};
  },[qamVisible]);
  const faces=['A','B','X','Y'];
  const mappingFaces=(value:string)=>{
    if(value.startsWith('face:'))return value.slice(5).split(',');
    if(value==='swap-ab')return ['B','A','X','Y'];
    if(value==='swap-xy')return ['A','B','Y','X'];
    if(value==='swap-both')return ['B','A','Y','X'];
    return [...faces];
  };
  const cycleFace=(logical:number)=>setOverlayMappings(values=>values.map((value,index)=>{
    if(index!==overlayPlayer)return value;
    const current=mappingFaces(value),next=faces[(faces.indexOf(current[logical])+1)%faces.length];
    const other=current.indexOf(next);[current[logical],current[other]]=[current[other],current[logical]];
    return current.join(',')==='A,B,X,Y'?'standard':`face:${current.join(',')}`;
  }));
  const players=Math.max(0,overlay?.configuration.players||overlayMappings.length);
  const currentFaces=mappingFaces(overlayMappings[overlayPlayer]||'standard');
  const overlayPadIndex=overlay?.configuration.order?.[overlayPlayer]??overlayPlayer;
  const overlayLayout=overlay?.configuration.layouts?.[overlayPlayer]||overlay?.configuration.layout||'standard';
  useEffect(()=>{
    if(!overlayTesting||!overlay?.active)return;
    let frame=0,lastSeconds=-1,started=0;const duration=8000;const showButtons=onChange(setOverlayTestButtons),showAxes=onChange(setOverlayTestAxes);
    const read=()=>{
      const now=Date.now();if(!started)started=now;
      const pad=Array.from(navigator.getGamepads?.()||[]).filter(Boolean)[overlayPadIndex] as Gamepad|undefined;
      showButtons(mergedButtons(pad,steamOverlayButtons.current));if(pad){showAxes(Array.from(pad.axes).map(value=>Math.abs(value)<.08?0:Number(value.toFixed(2))));}
      const elapsed=now-started,seconds=Math.max(0,Math.ceil((duration-elapsed)/1000));
      if(seconds!==lastSeconds){lastSeconds=seconds;setOverlayTestSeconds(seconds);}
      if(elapsed>=duration){setOverlayTesting(false);return;}
      frame=requestAnimationFrame(read);
    };
    setOverlayTestButtons([]);setOverlayTestVgpButtons([]);setOverlayTestAxes([]);setOverlayTestSeconds(8);
    frame=requestAnimationFrame(read);
    return()=>cancelAnimationFrame(frame);
  },[overlayTesting,overlay?.active,overlay?.romId,overlayPadIndex]);
  const steamOverlayButtons=useSteamButtonTest(overlayTesting&&!!overlay?.active);
  const overlayTestRef=useRef<HTMLDivElement>(null);
  // test machine, 26/11/2026: Steam moves the focus before any DOM event can be taken, so a D-pad press during the test left
  // the frame. While the test runs, a focus that leaves the frame is brought back to it.
  useEffect(()=>{
    const root=overlayTestRef.current,doc=root?.ownerDocument;if(!overlayTesting||!root||!doc)return;
    let frame=0;
    const back=(event:FocusEvent)=>{
      if(root.contains(event.target as Node))return;
      cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>{const button=root.querySelector<HTMLElement>('button');if(button&&root.isConnected)focusControllerElement(button);});
    };
    doc.addEventListener('focusin',back,true);
    return()=>{cancelAnimationFrame(frame);doc.removeEventListener('focusin',back,true);};
  },[overlayTesting]);
  useEffect(()=>{
    if(!overlayTesting||!overlay?.active)return;
    const mapping:Record<number,number>={1:0,2:1,3:2,4:3,5:4,6:5,7:6,8:7,13:8,14:9,15:10,16:11,9:12,10:13,11:14,12:15};
    const update=(pressed:boolean)=>(event:any)=>{
      const index=mapping[Number(event?.detail?.button??-1)];if(index===undefined)return;
      event.preventDefault?.();event.stopPropagation?.();event.stopImmediatePropagation?.();
      setOverlayTestVgpButtons(values=>{const next=[...values];next[index]=pressed;return next;});
    };
    const down=update(true),up=update(false);
    // test machine, 26/11/2026: the quick-access menu is its own window; listening on this script's document let a D-pad
    // press move the focus out of the test. The presses are taken where the panel is shown.
    const doc=overlayTestRef.current?.ownerDocument||document;
    doc.addEventListener('vgp_onbuttondown',down,true);doc.addEventListener('vgp_onbuttonup',up,true);
    return()=>{doc.removeEventListener('vgp_onbuttondown',down,true);doc.removeEventListener('vgp_onbuttonup',up,true);};
  },[overlayTesting,overlay?.active,overlay?.romId]);
  const displayedTestButtons=Array.from({length:Math.max(overlayTestButtons.length,overlayTestVgpButtons.length)},(_,index)=>Boolean(overlayTestButtons[index]||overlayTestVgpButtons[index]));
  const activeButtons=displayedTestButtons.map((active,index)=>active?['A','B','X','Y','L1','R1','L2','R2','−','＋','L3','R3','↑','↓','←','→'][index]||`B${index}`:'').filter(Boolean);
  if (notReady) return <Panel plugin="ROMDeck" place="retro"><ServiceUnavailablePanel status={notReady} onRetry={async () => {
    await rpc.retryService().catch(() => undefined); setHealthTry(value => value + 1);
  }}/></Panel>;
  // Console design pass (9 December 2026): the panel title already says « ROMDeck »; its only section has no title of its own.
  return <Panel plugin="ROMDeck" place="retro"><div className="romdeck-qam"><PanelSection>
    {launchNotice&&!overlay?.active&&<>
      <PanelSectionRow><div className="romdeck-launch-notice" role="status" style={{padding:10}}>
        <b>{launchNotice.title?t('Dernier lancement de {title}',{ title: launchNotice.title }):t('Dernier lancement')}</b><br/>
        <small style={QAM_SMALL}>{tx(launchNotice.message||'')}</small>
      </div></PanelSectionRow>
      {launchNotice.romId&&launchNotice.openEmulator&&(()=>{
        const name=EMULATOR_NAMES[launchNotice.openEmulator.adapter]||launchNotice.openEmulator.appId;
        return closeConfirm?<>
          <PanelSectionRow><div ref={keepRef}><PanelButton layout="below" onClick={()=>setCloseConfirm(false)}>{t('Garder {e} ouvert',{ e: name })}</PanelButton></div></PanelSectionRow>
          <PanelSectionRow><PanelButton layout="below" onClick={()=>{
            const romId=launchNotice.romId!;setCloseConfirm(false);setCloseState(t('Fermeture de {e}…',{ e: name }));
            void rpc.closeOpenEmulator(romId).then(async(result)=>{
              setLaunchNotice(null);setCloseState('');
              if(result.appId)await runSteamShortcut(result.appId);
              else {requestResume(romId);openRomdeckRoute();}
            }).catch((error)=>setCloseState(errorText(error)));
          }}>{t('Confirmer : fermer {e} et lancer',{ e: name })}<br/><small style={QAM_SMALL}>{t('{e} reçoit une demande de fermeture ; il n’est arrêté de force qu’après 10 secondes sans réponse.',{ e: name })}</small></PanelButton></PanelSectionRow>
        </>:<PanelSectionRow><PanelButton layout="below" onClick={()=>setCloseConfirm(true)}>{t('Fermer {e} et lancer',{ e: name })}{closeState&&<><br/><small style={QAM_SMALL}>{closeState}</small></>}</PanelButton></PanelSectionRow>;
      })()}
      {launchNotice.romId&&(launchNotice.kind==='failed'||launchNotice.kind==='closed')&&<PanelSectionRow><LaunchRepairButton romId={launchNotice.romId} small={QAM_SMALL}/></PanelSectionRow>}
      {launchNotice.romId&&<PanelSectionRow><PanelButton layout="below" okLabel={t('Ouvrir la fiche')} onClick={()=>{requestResume(launchNotice.romId!);openRomdeckRoute();}}>{t('Ouvrir la fiche')}</PanelButton></PanelSectionRow>}
      <PanelSectionRow><PanelButton layout="below" okLabel={t('Masquer')} onClick={()=>{const at=launchNotice.at||0;setLaunchNotice(null);void rpc.dismissLaunchNotice(at).catch(()=>{});}}>{t('Masquer cet avis')}</PanelButton></PanelSectionRow>
    </>}
    {overlay?.active&&<>
      <PanelSectionRow><div style={{padding:10}}><b>{overlay.title}</b><br/><small style={QAM_SMALL}>{overlay.adapter} · {t('jeu en cours')}</small></div></PanelSectionRow>
      {/* Dolphin's room is started from its window only: ROMDeck presses « Start » for the host (dolphin_ui). */}
      {overlay.adapter==='dolphin-emu'&&<PanelSectionRow><PanelButton layout="below" onClick={()=>void rpc.dolphinNetplayStart(overlay.romId).then(result=>setDolphinState(result.ok?t('Partie NetPlay lancée'):t('La partie n’a pas démarré : la lancer avec « Start » dans la salle'))).catch(()=>setDolphinState(t('La partie n’a pas démarré : la lancer avec « Start » dans la salle')))}>{t('Lancer la partie NetPlay')}<br/><small style={QAM_SMALL}>{dolphinState||t('Dans la salle Dolphin, quand tous les joueurs sont là')}</small></PanelButton></PanelSectionRow>}
      {/* test console, 26/11/2026: the frame replaced the button pressed with A, and nothing had the focus during the test nor
          after it. One button stays in place: it shows the frame while the test runs and keeps the focus throughout. */}
      {(overlayTesting||overlay.canQueue&&players>0)?<>
        {!overlayTesting&&players>1&&<PanelSectionRow><PanelButton layout="below" onClick={()=>setOverlayPlayer(value=>(value+1)%players)}>{t('Joueur {n}/{total}', { n: overlayPlayer+1, total: players })}<br/><small style={QAM_SMALL}>{t('Changer de joueur')}</small></PanelButton></PanelSectionRow>}
        <div className="romdeck-overlay-test" ref={overlayTestRef}><PanelSectionRow><PanelButton layout="below" onClick={()=>setOverlayTesting(value=>!value)}>{overlayTesting?<div className="romdeck-controller-live" role="status" aria-live="polite">
        <ControllerArtwork layout={overlayLayout} pressed={displayedTestButtons}/>
        <span>{activeButtons.length?activeButtons.join(' · '):t('Appuyez sur les boutons et bougez les sticks')}</span>
        <small style={QAM_SMALL}>{t('Axes :')} {overlayTestAxes.length?overlayTestAxes.join(' · '):t('en attente')}</small>
        <small style={QAM_SMALL}>{t('Test passif · aucune configuration modifiée · fin automatique dans {n} s', { n: overlayTestSeconds })}</small>
        </div>:<>{t('Tester cette manette pendant 8 secondes')}<br/><small style={QAM_SMALL}>{t('Lecture seule des boutons et axes')}</small></>}</PanelButton></PanelSectionRow></div>
        {!overlayTesting&&<>
        {faces.map((face,index)=><PanelSectionRow key={face}><PanelButton layout="below" onClick={()=>cycleFace(index)}>{t('{face} émulé → {physical} physique', { face, physical: currentFaces[index] })}</PanelButton></PanelSectionRow>)}
        <PanelSectionRow><PanelButton disabled={overlayBusy} layout="below" onClick={async()=>{
          setOverlayBusy(true);setOverlayNotice('');
          try{const pending=await rpc.controllerOverlayQueue(overlay.romId,overlayMappings);setOverlay({...overlay,pending});setOverlayNotice(t('Remapping enregistré : application automatique après fermeture du jeu.'));}
          catch(e){setOverlayNotice(errorText(e));}finally{setOverlayBusy(false);}
        }}>{t('Enregistrer le remapping')}<br/><small style={QAM_SMALL}>{t('Application sûre après fermeture, avant la prochaine partie')}</small></PanelButton></PanelSectionRow>
        {overlay.pending.queued&&<PanelSectionRow><PanelButton disabled={overlayBusy} layout="below" onClick={async()=>{
          setOverlayBusy(true);try{await rpc.controllerOverlayCancel(overlay.romId);setOverlay({...overlay,pending:{queued:false,mappings:[],lastError:'',attempts:0}});setOverlayNotice(t('Modification annulée.'));}catch(e){setOverlayNotice(errorText(e));}finally{setOverlayBusy(false);}
        }}>{t('Annuler la modification en attente')}</PanelButton></PanelSectionRow>}
        </>}
      </>:<PanelSectionRow><div style={{padding:10,opacity:.8}}>{t('Préparez le profil manettes ROMDeck avant le lancement pour modifier ses boutons depuis le jeu.')}</div></PanelSectionRow>}
      {(overlayNotice||overlay.pending.lastError)&&<PanelSectionRow><div style={{padding:10}}>{tx(overlayNotice||overlay.pending.lastError)}</div></PanelSectionRow>}
    </>}
    {!overlay?.active&&overlay?.pending.queued&&<PanelSectionRow><div style={{padding:10}}>{t('Application du remapping de {title} dès que l’émulateur est complètement arrêté…', { title: overlay.title })}{overlay.pending.lastError&&<><br/><small style={QAM_SMALL}>{tx(overlay.pending.lastError)}</small></>}</div></PanelSectionRow>}
    <PanelSectionRow>
      <PanelButton disabled={overlayTesting} layout="below" okLabel={t('Ouvrir')} onClick={() => { openRomdeckRoute(); }}>
        {t('Ouvrir ROMDeck')}
      </PanelButton>
    </PanelSectionRow>
    {lastGame && <PanelSectionRow>
      <PanelButton disabled={overlayTesting} layout="below" okLabel={t('Ouvrir la fiche')} onClick={() => { requestResume(lastGame.id); openRomdeckRoute(); }}>
        {t('Reprendre : {title}', { title: readableTitle(lastGame.title) })}
      </PanelButton>
      {/* test console 20/12: Steam drew this help at 12 px (15 px with a theme) as the button's description; written here at 16 px. */}
      <div className="romdeck-panel-help" style={{ fontSize: 16, opacity: .8, padding: '4px 10px 8px' }}>{t('Ouvre la fiche, prête à jouer ; rien n’est lancé sans confirmation')}</div>
    </PanelSectionRow>}
    <PanelSectionRow>
      <div style={{ opacity: .8, padding: 10 }}>
        {health ? t((health.database.games ?? health.database.roms) > 1 ? '{n} jeux dans la bibliothèque' : '{n} jeu dans la bibliothèque', { n: health.database.games ?? health.database.roms }) + (health.database.missing ? ' · ' + t(health.database.missing > 1 ? '{n} fichiers absents' : '{n} fichier absent', { n: health.database.missing }) : '') : tx(error) || t('Chargement…')}
      </div>
    </PanelSectionRow>
  </PanelSection></div></Panel>;
}

/** Steam artwork of every ROMDeck shortcut, settled in the background after the plugin loads (see artworkCatchUp.ts). */
function startArtworkCatchUp() {
  let stopped = false;
  const wait = (ms: number) => new Promise<void>((resolve) => window.setTimeout(resolve, ms));
  const busy = () => runningApps().length > 0;
  const timer = window.setTimeout(() => {
    void rpc.settings().then((config) => runArtworkCatchUp({
      page: (offset, limit) => rpc.library('', '', limit, offset, '', ''),
      sync: (rows) => syncMissingSteamArtwork(rows, rows.length, config.steam_box_art === true),
      wait, busy, stopped: () => stopped,
    })).then(() => {
      if (stopped) return;
      const store = appStore();
      if (typeof store?.GetAppOverviewByAppID !== 'function') return;
      pruneArtworkSignatures((id) => { try { return !!store.GetAppOverviewByAppID(id); } catch { return null; } });
    }).catch(() => undefined);
  }, 45000);
  return () => { stopped = true; window.clearTimeout(timer); };
}

export default definePlugin(() => {
  // Trial mark left over from an interrupted trial: cleared, one line in the log, so that ROMDeck does not stay silent.
  clearStaleTrialMark();
  // Audit (07/12/2026): each starter on its own (pluginStart.ts); onDismount stops every one that started.
  const stopAll = startAll([
    ['route', () => {
      routerHook.addRoute(ROUTE, () => <RomdeckErrorBoundary><RomdeckPage /></RomdeckErrorBoundary>, { exact: true });
      return () => routerHook.removeRoute(ROUTE);
    }],
    ['job notifier', () => startJobNotifier()],
    ['Steam game page', () => { const steamPage = applySteamGamePagePatch(); return () => steamPage.remove(); }],
    ['update notifier', () => startUpdateNotifier()],
    ['emulator updater', () => startEmulatorUpdater()],
    ['presence', () => startPresence()],
    ['netplay launch', () => startNetplayLaunch()],
    // Audit R-15: « ROMDeck » in Steam's main menu, only when turned on in Settings; never after the unload.
    ['main menu entry', () => {
      let live = true;
      void rpc.settings().then(config => { if (live) setMainMenuEntry(!!config.steam_menu_entry); }).catch(() => {});
      return () => { live = false; setMainMenuEntry(false); };
    }],
    ['artwork catch-up', () => startArtworkCatchUp()],
    // 21/12/2026: ROMDeck's ROMs offered to another plugin (contract in romHandoff.tsx).
    ['rom handoff', () => registerRomHandoff()],
    // Demand T-STORE (20/12/2026): ROMDeck's games in NovaHome's merged « Découvrir » store (contract nova.stores v1).
    ['merged store', () => registerRomdeckStore({
      games: (query, system, sort, availableOnly, limit) => rpc.storeGames(query, system, '', '', '', '', sort, availableOnly, false, limit, 0, ''),
      consoles: () => rpc.storeFacets('').then((facets) => facets?.items || []),
      gameRunning: () => mainRunningAppId() !== 0,
      navigate: () => { callNavigation('Navigate', ROUTE); },
      // nova.stores revision 4 (23/12/2026): the installed ROM by its Steam shortcut, never one made here; false without it.
      play: async (gameIds) => {
        const found = await rpc.storeShortcut(gameIds);
        const appId = Number(found?.appId || 0) >>> 0;
        if (appId < 0x80000000 || await managedShortcutGone(appId)) return false;
        const launched = await runSteamShortcut(appId);
        // The shortcut runs ROMDeck's launcher, which records the launch itself (counted once).
        return !!launched.ok;
      },
    })],
  ]);
  return {
    name: 'ROMDeck',
    titleView: <div className={deckyClass(staticClasses, 'Title') || undefined}>ROMDeck</div>,
    content: <RomdeckErrorBoundary compact><Content /></RomdeckErrorBoundary>,
    icon: <FaGamepad />,
    onDismount() { stopAll(); }
  };
});
