import { ButtonItem, Focusable, TextField, ToggleField, Navigation } from '@decky/ui';
import { FileSelectionType, openFilePicker } from '@decky/api';
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { rpc, GameSupplements, GameSupplementPreview, DiscSet, SystemAssetType, MissingRomSearch, DecklinkInviteReadiness, CatalogEntry, Config, ControllerPlan, CoreComponent, CoreComponentPreview, EmulatorInstallPreview, EmulatorUpdatePreview, GameEmulatorOptions, GameSaves, GameVersionCompatibility, Job, Overview, PluginUpdateStatus, Readiness, Rom, Release, SaveRestorePreview, SteamPreview, StoreAcquisitionPreview, StoreDetail, StoreFacet, StoreInstallPreview, StoreStatus, StoreSupplementPage, StoreSupplementPreview, SystemAsset, SystemAssetImportPreview, SystemAssetInstallPreview, SystemInfo, SystemRetroarchOptions, UninstallPreview, DownloadCleanupPreview, BackupCleanupPreview, DefaultLocations, SaveLocations, SettingsImportPreview } from './rpc';
import { RomdeckInstalledSupplements } from './supplementRemoval';
import { Action } from './uiControls';
import { PublicLobbyList } from './publicLobbies';
import { GameMove } from './gameMove';
import { GamePatches, PATCH_CONSOLES } from './gamePatches';
import { NativePorts } from './nativePorts';
import { createOrRepairSteamShortcut, exactExternalShortcut, linkExternalSteamShortcut, removeManagedSteamShortcut, runSteamShortcut, syncMissingSteamArtwork } from './steamBridge';
import { BUTTON_LB, BUTTON_LT, BUTTON_RB, BUTTON_RT, BUTTON_Y, focusControllerElement, focusTimeout, pressControl, rememberControllerFocus, restoreControllerFocus, useControllerNavigation, useControllerShortcuts, firstFocusTarget } from './controllerNavigation';
import { bindSteamHeaderClearance } from './steamHeaderClearance';
import { removeRomdeckCollections, syncRomdeckCollections } from './steamCollections';
import { setMainMenuEntry } from './steamMainMenuEntry';
import { cardVariantHints, coverBackdrop, formatReleaseDate } from './storeCards';
import { emulatorLabel } from './emulatorNames';
import { LastLaunchOutput } from './launchOutput';
import { NetplaySessionRole } from './netplaySessionRole';
import { language as uiLanguage, observeBackendText, t, tn, tx } from './i18n';
import { gameNote } from './notify';
import { errorText, jobDetailLabel, jobErrorSummary, jobIndeterminate, jobKindLabel, jobStatusLine, relativeAge } from './jobLabels';
import styles from './styles.css';
import { copyProviderDiagnostic, BIOS_CHOICES_PER_PAGE, SYSTEM_ASSET_PAGE, LIBRARY_PAGE_SIZE, LETTERS, STORE_DETAIL_CACHE_MS, STORE_DETAIL_CACHE_SIZE, Tab, TABS, Text, MultiText, FilterRow, Toggle, ValueList, Choice, VitaFirmwareBlock, DetailGroup, STORE_FILTERS_KEY, StoredStoreFilters, storedStoreFilters, decklinkInstalled, DETAIL_GROUPS_KEY, storedDetailGroups, hideBrokenCover, prettyBytes, storePreviewControlClass, supplementControlClass, systemAssetSourceLabel, coverHue, CoverFallback, LocalCover, VersionCompatibilityPanel, controllerCount, controllerNames, activeSteamControllerIndex, controllerOrder, controllerMaximum, controllerTopology, ControllerArtwork, CONTROLLER_FACES, controllerFaceOrder, cycleControllerFace, firstSectionControl, optionalReasonLabel, assetDateKindLabel, assetDatePrecisionLabel, assetDateMeaningLabel, ASSET_CODE_LABELS, assetCodeLabel, BIOS_GROUP_LABELS, biosGroupLabel } from './pageParts';
import type { Dispatch, SetStateAction, RefObject, MutableRefObject } from 'react';
import type { SteamCandidate } from './steamBridge';

/** Library game page (audit R-17, 19/11/2026), moved out of page.tsx unchanged. The page still owns the
 *  state; the context type is generated from the page by the TypeScript checker. */
export type GameDetailContext = {
  busy: boolean;
  cancelInlinePreview: (clear: () => void) => void;
  closeGameDetail: () => void;
  closeSteamRemoveConfirm: () => void;
  config: Config | null;
  controllerPlan: ControllerPlan | null;
  controllers: number;
  detailGroups: string[];
  focusFirstAvailable: (classes: string[]) => void;
  gameDetailRef: RefObject<HTMLDivElement>;
  gameEmulators: GameEmulatorOptions | null;
  gameSaves: GameSaves | null;
  hasDecklink: boolean;
  launchSelectedGame: (prepare?: boolean) => Promise<string>;
  loadOverview: () => Promise<void>;
  openLaunchSetup: () => void;
  openSteamRemoveConfirm: () => void;
  perform: (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;
  quickPlay: boolean;
  readiness: Readiness | null;
  refreshCollections: (enabled?: boolean) => Promise<{ ok: boolean; error: string; collections: number; failed?: undefined; } | { ok: boolean; collections: number; failed: number; error?: undefined; } | null>;
  refreshGameState: () => Promise<void>;
  refreshSteam: () => Promise<void>;
  rememberInlinePreviewFocus: (className: string) => void;
  removalFocusRef: MutableRefObject<boolean>;
  restoreGameEmulatorFocus: (adapter: string) => void;
  restoreSettingsFocus: (className: string) => void;
  saveRestorePreview: SaveRestorePreview | null;
  selectedRom: Rom | null;
  setEmulatorArgs: Dispatch<SetStateAction<string>>;
  setEmulatorInstallPlan: Dispatch<SetStateAction<EmulatorInstallPreview | null>>;
  setEmulatorText: Dispatch<SetStateAction<string>>;
  setEmulatorUpdatePlan: Dispatch<SetStateAction<EmulatorUpdatePreview | null>>;
  setGameEmulators: Dispatch<SetStateAction<GameEmulatorOptions | null>>;
  setGameSaves: Dispatch<SetStateAction<GameSaves | null>>;
  setLibrary: Dispatch<SetStateAction<Rom[]>>;
  setRestoreResultFocus: Dispatch<SetStateAction<boolean>>;
  setSaveRestorePreview: Dispatch<SetStateAction<SaveRestorePreview | null>>;
  setSelectedRom: Dispatch<SetStateAction<Rom | null>>;
  setSourcePin: Dispatch<SetStateAction<string>>;
  setSteamRemoveConfirm: Dispatch<SetStateAction<boolean>>;
  setSystem: Dispatch<SetStateAction<string>>;
  setSystemAssetPage: Dispatch<SetStateAction<{ kind: SystemAssetType; offset: number; total: number; } | null>>;
  setSystemAssetPlans: Dispatch<SetStateAction<Record<string, SystemAssetInstallPreview>>>;
  setSystemAssets: Dispatch<SetStateAction<SystemAsset[]>>;
  setSystemReturnId: Dispatch<SetStateAction<string>>;
  setTab: Dispatch<SetStateAction<Tab>>;
  setUninstallPreview: Dispatch<SetStateAction<UninstallPreview | null>>;
  setUninstallSet: Dispatch<SetStateAction<UninstallPreview[]>>;
  sourcePin: string;
  steamCandidate: SteamCandidate | null;
  steamPreview: SteamPreview | null;
  steamRemoveConfirm: boolean;
  steamRemoveConfirmRef: RefObject<HTMLDivElement>;
  systemName: (id?: string | null | undefined) => string;
  systems: SystemInfo[];
  toggleDetailGroup: (id: string) => void;
  uninstallPreview: UninstallPreview | null;
  uninstallSet: UninstallPreview[];
};

export function GameDetail({ ctx }: { ctx: GameDetailContext }) {
  const { busy, cancelInlinePreview, closeGameDetail, closeSteamRemoveConfirm, config, controllerPlan, controllers, detailGroups, focusFirstAvailable, gameDetailRef, gameEmulators, gameSaves, hasDecklink, launchSelectedGame, loadOverview, openLaunchSetup, openSteamRemoveConfirm, perform, quickPlay, readiness, refreshCollections, refreshGameState, refreshSteam, rememberInlinePreviewFocus, removalFocusRef, restoreGameEmulatorFocus, restoreSettingsFocus, saveRestorePreview, selectedRom, setEmulatorArgs, setEmulatorInstallPlan, setEmulatorText, setEmulatorUpdatePlan, setGameEmulators, setGameSaves, setLibrary, setRestoreResultFocus, setSaveRestorePreview, setSelectedRom, setSourcePin, setSteamRemoveConfirm, setSystem, setSystemAssetPage, setSystemAssetPlans, setSystemAssets, setSystemReturnId, setTab, setUninstallPreview, setUninstallSet, sourcePin, steamCandidate, steamPreview, steamRemoveConfirm, steamRemoveConfirmRef, systemName, systems, toggleDetailGroup, uninstallPreview, uninstallSet } = ctx;
  // State that only this part uses (audit R-17, step 2).
  const [forgetConfirm,setForgetConfirm]=useState('');
  const [inviteReadiness,setInviteReadiness]=useState<DecklinkInviteReadiness|null>(null);
  // Public rooms of the game's emulator (request 22/11 21:10 UTC): loaded on demand, never on every page open.
  const [gameSupplements,setGameSupplements]=useState<GameSupplements|null>(null);
  const [allSaveFoldersRom,setAllSaveFoldersRom]=useState('');
  const [supplementPlan,setSupplementPlan]=useState<(GameSupplementPreview&{id:string;release:string;sourceId:string;romId:string})|null>(null);
  const [missingSearch,setMissingSearch]=useState<MissingRomSearch|null>(null);
  const [sourceChoices,setSourceChoices]=useState<{romId:string;items:{id:string;label:string}[]}|null>(null);
  const [sourceLabels,setSourceLabels]=useState<Record<string,string>>({});
  return <>
          {selectedRom && <div className="romdeck-detail romdeck-game-detail" ref={gameDetailRef}>{/* Console review, 12/12/2026, point 6: B is the real « Back » (to the card the page was opened from); no button for it. */}
            {/* Audit R-19: cover, title, console and « Jouer » first; the file path moves to « Fichier et source ». */}
            <div className="romdeck-detail-hero romdeck-library-hero">
              <div className="romdeck-detail-cover-frame" style={coverBackdrop(selectedRom.cover_url)}>{selectedRom.cover_url
                ? <img loading="eager" decoding="async" className="romdeck-cover" onError={hideBrokenCover} src={selectedRom.cover_url} alt={t('Jaquette de {title}',{ title: selectedRom.title })} />
                : selectedRom.local_cover
                  ? <LocalCover romId={selectedRom.id} className="romdeck-cover" alt={t('Jaquette de {title}',{ title: selectedRom.title })}/>
                  : <CoverFallback game={{system:selectedRom.system||'',title:selectedRom.title}} detail/>}</div>
              <div className="romdeck-detail-copy"><div className="romdeck-detail-platform">{systemName(selectedRom.system)||t('Console à identifier')}</div><h3>{selectedRom.title}</h3>
                <div className="romdeck-detail-facts">
                  <span>{selectedRom.last_launched_at?t('Dernière partie {a}',{ a: relativeAge(Date.now()/1000-selectedRom.last_launched_at) }):t('Jamais lancé')}</span>
                  {!!selectedRom.launch_count&&<span>{tn(selectedRom.launch_count,'{n} lancement','{n} lancements')}</span>}
                  <span>{prettyBytes(selectedRom.content_size??selectedRom.size)}</span>
                  {steamPreview?.mapping&&<span>{t('Dans Steam')}</span>}
                </div>
                {selectedRom.local_metadata&&<div className="romdeck-local-metadata">
                  <div className="romdeck-detail-facts">
                    {selectedRom.local_metadata.release_date&&<span>{selectedRom.local_metadata.release_date.slice(0,4)}</span>}
                    {selectedRom.local_metadata.developer&&<span>{selectedRom.local_metadata.developer}</span>}
                    {selectedRom.local_metadata.publisher&&selectedRom.local_metadata.publisher!==selectedRom.local_metadata.developer&&<span>{selectedRom.local_metadata.publisher}</span>}
                    {selectedRom.local_metadata.genre&&<span>{selectedRom.local_metadata.genre}</span>}
                    {selectedRom.local_metadata.players&&<span>{t('{n} joueur(s)',{ n: selectedRom.local_metadata.players })}</span>}
                    {selectedRom.local_metadata.rating!=null&&<span>{t('Note {a}/10',{ a: Math.round(selectedRom.local_metadata.rating*100)/10 })}</span>}
                  </div>
                  {selectedRom.local_metadata.description&&<p className="romdeck-local-description">{selectedRom.local_metadata.description}</p>}
                  <small className="romdeck-muted">{t('Données importées de {a}',{ a: tx(selectedRom.local_metadata.source) })}</small>
                </div>}
                <p className="romdeck-readiness-line">{readiness?.reason||t('Vérification…')}</p>
                {/* 30/12/2026 (field report, N64 under RetroArch, SIGSEGV twice): the crash is said here, with the emulator
                    to try next in one press; the controller profile ROMDeck prepared is restored by the backend on the way. */}
                {readiness?.lastCrash&&<div className="romdeck-notice romdeck-crash-panel" role="note">
                  <strong>{t('Le dernier lancement avec {e} s’est arrêté brutalement',{ e: emulatorLabel(readiness.lastCrash.adapter) })}</strong>
                  {/* 30/12/2026 (test machine): on one line the title ran into the detail (« crashedSignal 11 »). */}
                  <small style={{ display: 'block' }}>{readiness.lastCrash.signal
                    ?t('Signal {n} ({name}) au bout de {s} s',{ n: readiness.lastCrash.signal, name: readiness.lastCrash.signalName||'?', s: readiness.lastCrash.seconds })
                    :t('Code de sortie {c} au bout de {s} s',{ c: readiness.lastCrash.code, s: readiness.lastCrash.seconds })}</small>
                  {readiness.lastCrash.alternative
                    ?<Action className="romdeck-primary-action romdeck-crash-alternative" disabled={busy} onClick={()=>{const alternative=readiness.lastCrash!.alternative!;void perform(async()=>{
                      if(!selectedRom)throw new Error(t('ROM absente'));
                      const name=emulatorLabel(alternative.adapter);
                      if(!alternative.installed){
                        const preview=await rpc.emulatorInstallPreview(selectedRom.system||'',alternative.adapter);
                        if(!preview.allowed||!preview.preview_token)throw new Error(preview.blockers?.join(' ; ')||t('Installation de {a} impossible',{ a: name }));
                        await rpc.emulatorInstall(selectedRom.system||'',preview.preview_token);
                        return t('Installation de {a} lancée · suivie dans Téléchargements, puis « Essayer avec {a} »',{ a: name });
                      }
                      const value=await rpc.chooseGameEmulator(selectedRom.id,alternative.choice);setGameEmulators(value);
                      await refreshGameState();openLaunchSetup();
                      return t('{a} choisi pour ce jeu · réglez les joueurs puis lancez',{ a: name });
                    });}}>{readiness.lastCrash.alternative.installed
                      ?t('Essayer avec {a}',{ a: emulatorLabel(readiness.lastCrash.alternative.adapter) })
                      :t('Installer {a} pour essayer',{ a: emulatorLabel(readiness.lastCrash.alternative.adapter) })}</Action>
                    :<small>{t('Aucun autre émulateur installable pour cette console : « Voir ce qu’a écrit l’émulateur » ci-dessous peut dire pourquoi.')}</small>}
                </div>}
                {/* test console-NOTIF-03: the last network game's end (host left, RetroArch closed at once), whatever became of its notification. */}
                {(()=>{const note=gameNote(selectedRom.id);return note&&<div className="romdeck-notice romdeck-game-note"><strong>{note.title}</strong> · {note.body} <small>{relativeAge((Date.now()-note.at)/1000)}</small></div>;})()}
                {/* test console visual pass, 12/12/2026: one row, so that Down from « Jouer » leaves it instead of going to « Configurer les manettes ». */}<Focusable className="romdeck-actions romdeck-primary-actions romdeck-play-bar" flow-children="row">
                  {quickPlay
                    ?<Action okLabel={t('Jouer')} className="romdeck-primary-action romdeck-play-action" disabled={busy} onClick={()=>void perform(()=>launchSelectedGame(false))}>{t('Jouer')}</Action>
                    :<Action okLabel={t('Jouer')} className="romdeck-primary-action romdeck-play-action" disabled={!readiness?.launchable||busy||!controllerPlan} onClick={openLaunchSetup}>{/* Review: the player looks for « Jouer »; the setup still asks the players first. */}{t('Jouer')}</Action>}
                  {controllerPlan&&(quickPlay||controllerPlan.detected>0)&&<Action className="romdeck-controller-setup" disabled={busy||!readiness?.launchable} onClick={openLaunchSetup}>{t('Configurer les manettes')}</Action>}
                  {/* test console, 21/11/2026: a modified profile greyed every button, Restore included. The way out: */}
                  {controllerPlan?.configuration.drifted&&<Action className="romdeck-controller-keep" disabled={busy} onClick={()=>perform(async()=>{
                    if(!selectedRom)throw new Error(t('ROM absente'));
                    const result=await rpc.controllerForget(selectedRom.id);
                    if(!result.ok)throw new Error(result.reason||t('Action refusée'));
                    await refreshGameState();return t('Réglages manettes gardés : ROMDeck n’y touche plus pour ce jeu');
                  })}>{t('Garder mes réglages manettes')}</Action>}
                  {/* « Désinstaller… » left the play bar (test console navigation pass, 25/11/2026: down + A after « Jouer » could prepare an uninstall); the sections are folded now, so « Fichier, sauvegardes et désinstallation » is a few presses away. */}
                </Focusable>
                {/* 21/12/2026: « Version PC native disponible » and the emulator-or-port sheet. */}
                <NativePorts romId={selectedRom.id} system={selectedRom.system||''} onPlayEmulator={quickPlay?()=>void perform(()=>launchSelectedGame(false)):openLaunchSetup}/>
                {controllerPlan?.configuration.drifted&&<small className="romdeck-muted">{t('Le fichier de manettes de l’émulateur a changé depuis que ROMDeck l’a préparé. « Garder mes réglages manettes » le laisse tel quel et le jeu se lance avec ; « Configurer et jouer » pourra ensuite en refaire un.')}</small>}
                {quickPlay&&<small className="romdeck-muted">{controllerPlan?.configuration.prepared?t('Profil manettes ROMDeck prêt pour {n} joueur(s) · lancement direct par Steam',{ n: controllerPlan.configuration.players||1 }):t('Configuration actuelle de l’émulateur · lancement direct par Steam')}</small>}
                {/* test console, 27/11/2026: PPSSPP's menu (save states, quit) opens with Select + R3 (its own default, kept by ROMDeck's
                    profile); nothing said so, as « Select + Start » is said for RetroArch. Checked on the test machine. */}
                {controllerPlan?.adapter==='ppsspp'&&<small className="romdeck-muted romdeck-achievements">{t('Select + R3 ouvre le menu de PPSSPP en jeu (sauvegardes d’état, réglages, quitter)')}</small>}
                {/* 30/11/2026: DuckStation (profile v3) and PCSX2 (v5) open their pause menu with player 1's Select + R3 (Select + Start quits in EmuDeck's PCSX2). */}
                {['duckstation-xdg-sdl-v3','pcsx2-global-sdl-v5'].includes(controllerPlan?.configuration.adapterVersion||'')&&<small className="romdeck-muted romdeck-achievements">{t('Select + R3 ouvre le menu de {e} en jeu (sauvegardes d’état, réglages, quitter)',{ e: controllerPlan?.adapter==='pcsx2'?'PCSX2':'DuckStation' })}</small>}
                {/* Console review, 12/12/2026, point 1: the real menu combination of this session (L3 + R3 on the test console, not a generic « Select + Start »), and quitting always asks twice. */}
                {readiness?.retroarchMenu&&<small className="romdeck-muted romdeck-achievements romdeck-retroarch-menu">{readiness.retroarchMenu.menuLabel
                  ?t('{c} ouvre le menu de RetroArch en jeu (sauvegardes d’état, disque, options du cœur, quitter)',{ c: t(readiness.retroarchMenu.menuLabel) })
                  :t('Aucune combinaison n’ouvre le menu de RetroArch à la manette')}{/* 30/12/2026: RetroArch reads a quit combination at every frame it is held, so a single press quit at once whatever « quit_press_twice » said; ROMDeck's sessions have none. */}{' · '+(readiness.retroarchMenu.playerQuitLabel
                    ?t('{c} ne quitte pas le jeu lancé par ROMDeck : pour quitter, menu principal de RetroArch, « Quitter », ou bouton Steam, « Quitter le jeu »',{ c: t(readiness.retroarchMenu.playerQuitLabel) })
                    :t('Pour quitter : menu principal de RetroArch, « Quitter », ou bouton Steam, « Quitter le jeu »'))}</small>}
                {/* 30/12/2026 (field report, suggestion 4): how to open the menu and quit, for the other emulators too. */}
                {!!readiness?.controlsHelp?.length&&<small className="romdeck-muted romdeck-achievements romdeck-controls-help">{readiness.controlsHelp.map(line=>tx(line)).join(' · ')}</small>}
                {/* Roadmap, RetroAchievements (26/11/2026): read from RetroArch's own configuration, never written; the player signs in in RetroArch. */}
                {readiness?.achievements&&readiness.achievements.state!=='unknown'&&<small className="romdeck-muted romdeck-achievements">{readiness.achievements.state==='on'
                  ?t(readiness.achievements.hardcore?'RetroAchievements : activés, mode hardcore (sauvegardes rapides et ralenti coupés par RetroArch)':'RetroAchievements : activés dans RetroArch')
                  :readiness.achievements.state==='no_account'?t('RetroAchievements : activés sans compte · connectez-vous dans RetroArch › Réglages › Succès')
                  :t('RetroAchievements : désactivés · à activer dans RetroArch › Réglages › Succès')}</small>}
                {readiness?.controls?.id==='amiga-desktop'&&<div className="romdeck-controls-note" role="note">
                  <strong>{t('Si le jeu s’ouvre sur le bureau Amiga')}</strong>
                  <small>{readiness.controls.sticks
                    ?t('Souris : {a}', { a: t(({left:'stick gauche',right:'stick droit',both:'stick gauche ou droit'} as Record<string,string>)[readiness.controls.sticks]) })
                    :t('Souris au stick désactivée dans les options PUAE de RetroArch')}</small>
                  {!!readiness.controls.leftClick.length&&<small>{t('Clic gauche : {a} · double-clic pour ouvrir le disque, puis le jeu', { a: readiness.controls.leftClick.join(' / ') })}</small>}
                  {!!readiness.controls.rightClick.length&&<small>{t('Clic droit : {a} · menus du bureau', { a: readiness.controls.rightClick.join(' / ') })}</small>}
                  {!!readiness.controls.keyboard.length&&<small>{t('Clavier virtuel : {a}', { a: readiness.controls.keyboard.join(' / ') })}</small>}
                </div>}
              </div>
            </div>
            {selectedRom.present===0&&!!selectedRom.uninstalled_at&&<div className="romdeck-missing-panel">
              <strong>{t('Désinstallé')}</strong>
              <small>{t('Désinstallé par ROMDeck le {date} après confirmation. Sa fiche, son historique et ses sauvegardes sont conservés ; le réinstaller depuis Découvrir ou un import local le rend de nouveau jouable.',{ date: new Date(selectedRom.uninstalled_at*1000).toLocaleDateString(uiLanguage()==='en'?'en-GB':'fr-FR') })}</small>
            </div>}
            {selectedRom.present===0&&<div className="romdeck-missing-panel romdeck-forget-panel">
              <small>{t('Retirer cette entrée efface seulement sa fiche ROMDeck (choix d’émulateur, profils, lien de raccourci) ; aucun fichier n’est supprimé, les sauvegardes restent sur le disque.')}</small>
              {forgetConfirm!==selectedRom.id
                ?<Action className="romdeck-forget-entry romdeck-neutral-action" disabled={busy} onClick={()=>setForgetConfirm(selectedRom.id)}>{t('Retirer de la bibliothèque')}<br/><small>{t('Aucun fichier supprimé')}</small></Action>
                :<div className="romdeck-actions">
                  <Action className="romdeck-primary-action romdeck-forget-confirm" disabled={busy} onClick={()=>perform(async()=>{
                    await rpc.forgetEntry(selectedRom.id);
                    const gone=selectedRom.id;setForgetConfirm('');closeGameDetail();
                    setLibrary(current=>current.filter(item=>item.id!==gone));
                    return t('Entrée retirée de la bibliothèque · aucun fichier supprimé');
                  })}>{t('Confirmer le retrait')}</Action>
                  <Action disabled={busy} onClick={()=>setForgetConfirm('')}>{t('Annuler')}</Action>
                </div>}
            </div>}
            {selectedRom.present===0&&!selectedRom.uninstalled_at&&<div className="romdeck-missing-panel">
              <strong>{t('Fichier absent')}</strong>
              <small>{t('Le fichier n’est plus à son emplacement (déplacé, renommé ou support débranché). ROMDeck ne supprime un fichier que lors d’une désinstallation confirmée. S’il a été déplacé, ROMDeck peut chercher un fichier identique (même SHA-256) dans vos dossiers ROM et d’installation, puis le relier à ce jeu sur confirmation, sans le déplacer.')}</small>
              <Action className="romdeck-missing-search" disabled={busy} onClick={()=>perform(async()=>{
                const value=await rpc.locateMissing(selectedRom.id);setMissingSearch(value);
                focusFirstAvailable(['romdeck-relink-0','romdeck-missing-search']);
                return value.candidates.length?t('{a} fichier(s) identique(s) trouvé(s)', { a: value.candidates.length }):value.reason;
              })}>{t('Retrouver le fichier déplacé')}</Action>
              {missingSearch?.rom_id===selectedRom.id&&!missingSearch.candidates.length&&<small>{missingSearch.reason}</small>}
              {missingSearch?.rom_id===selectedRom.id&&missingSearch.candidates.map((candidate,index)=><div className="romdeck-job" key={candidate.token}>
                <strong>{candidate.name}</strong><small>{candidate.folder}{missingSearch.truncated?t(' · recherche partielle'):''}</small>
                {missingSearch.identity==='partial'&&missingSearch.note&&<small>{missingSearch.note}</small>}
                <Action className={`romdeck-primary-action romdeck-relink-${index}`} disabled={busy} onClick={()=>perform(async()=>{
                  await rpc.relinkMissing(selectedRom.id,candidate.token);
                  const rom=await rpc.libraryItem(selectedRom.id);setSelectedRom(rom);setMissingSearch(null);
                  return t('Fichier relié : le jeu est de nouveau présent');
                })}>{t('Relier ce fichier à «')} {selectedRom.title} »</Action></div>)}
            </div>}
            {/* Review: folded while all is ready (technical lines a player does not need), open by itself when something is missing. */}
            <DetailGroup id="play" title={t('Prérequis et diagnostic')} summary={readiness?(readiness.launchable?t('prêt'):t('à corriger')):''} open={detailGroups.includes('play')||readiness?.launchable===false} onToggle={toggleDetailGroup}>
            {readiness?.versionCompatibility&&<VersionCompatibilityPanel compatibility={readiness.versionCompatibility}/>} 
            {readiness?.checks.map(check=><div className={`romdeck-readiness romdeck-readiness-${check.status}`} key={check.id}>
              <strong>{check.label}</strong><span>{check.detail}{check.action&&<small>{t('Action :')} {check.action}</small>}</span>
              {check.code==='xbox_redump_image'&&<Action className="romdeck-xbox-convert" disabled={busy} onClick={()=>perform(async()=>{
                const preview=await rpc.xboxConvertPreview(selectedRom.id);
                if(!preview.allowed)throw new Error(preview.blockers.join(' ; '));
                await rpc.xboxConvert(selectedRom.id,preview.preview_token);
                return t('Conversion lancée · {a} libérés à la fin · suivi dans Téléchargements',{ a: prettyBytes(preview.freed) });
              })}>{t('Convertir pour xemu')}</Action>}
            </div>)}
            {!!readiness?.feedback?.length&&<div className="romdeck-feedback"><h4>{t('Diagnostic à corriger')}</h4>
              {readiness.feedback.map(item=><div key={`${item.owner}:${item.code}`}><code>{item.code}</code> {t('· responsable')} <strong>{({user:t('vous'),romdeck:t('Consoles'),gamesourcehub:t('Catalogue'),emulator:t('l’émulateur')} as Record<string,string>)[item.owner]||item.owner}</strong><br/><small>{item.detail}{item.action?` · ${item.action}`:''}</small></div>)}
            </div>}
            {readiness&&<Action disabled={busy} onClick={()=>perform(async()=>{
              const report=await rpc.gameDiagnostic(selectedRom.id,controllers);
              return t('Rapport {a} créé · {b} point(s) à transmettre · aucun chemin local ni titre privé', { a: report.filename, b: report.feedbackCount });
            })}>{t('Exporter le diagnostic de ce jeu')}</Action>}
            <LastLaunchOutput romId={selectedRom.id}/>
            {!readiness?.launchable&&selectedRom.system&&readiness?.checks.some(check=>check.blocking)&&<Action disabled={busy} onClick={()=>{
              setSystemReturnId(selectedRom.system!);setSystem(selectedRom.system!);{const info=systems.find(item=>item.id===selectedRom.system);setEmulatorText(info?.profile?.executable||'');setEmulatorArgs((info?.profile?.args||[]).join('\n'));}setSystemAssets([]);setSystemAssetPage(null);setSystemAssetPlans({});setEmulatorInstallPlan(null);setEmulatorUpdatePlan(null);setTab('Systèmes');
            }}>{/* test console, 22/11/2026: the old label promised a repair; the button opens the settings of the console. */}{t('Ouvrir les réglages {a} pour corriger', { a: systemName(selectedRom.system) })}</Action>}
            </DetailGroup>
            <DetailGroup id="emulator" title={t('Émulateur et manettes')} summary={gameEmulators?.selectedAdapter?emulatorLabel(gameEmulators.selectedAdapter):''} open={detailGroups.includes('emulator')} onToggle={toggleDetailGroup}>
            {/* 24/11/2026: the emulator's own settings (resolution, picture…) from ROMDeck, with the controller. */}
            {selectedRom.system&&<Action className="romdeck-open-emulator-settings" disabled={busy} onClick={()=>{
              setSystemReturnId(selectedRom.system!);setSystem(selectedRom.system!);{const info=systems.find(item=>item.id===selectedRom.system);setEmulatorText(info?.profile?.executable||'');setEmulatorArgs((info?.profile?.args||[]).join('\n'));}setSystemAssets([]);setSystemAssetPage(null);setSystemAssetPlans({});setEmulatorInstallPlan(null);setEmulatorUpdatePlan(null);setTab('Systèmes');
            }}>{t('Réglages de l’émulateur ({a})', { a: systemName(selectedRom.system) })}</Action>}
            {gameEmulators&&<div className="romdeck-controller"><h4>{t('Émulateur de ce jeu')}</h4>
              <p>{t('Choix actif :')} <strong>{gameEmulators.selectedAdapter?emulatorLabel(gameEmulators.selectedAdapter):t('aucun')}</strong> {t('· portée')} {gameEmulators.scope==='game'?t('ce jeu uniquement'):gameEmulators.scope==='system'?t('par défaut de la console'):t('non configurée')}.</p>
              <div className="romdeck-actions">
                {gameEmulators.scope==='game'&&<Action disabled={busy} onClick={()=>perform(async()=>{
                  const value=await rpc.chooseGameEmulator(selectedRom.id,'');setGameEmulators(value);await refreshGameState();
                  restoreGameEmulatorFocus(gameEmulators.selectedAdapter);
                  return t('Choix propre au jeu retiré · {a} actif', { a: value.selectedAdapter||t('aucun profil console') });
                })}>{t('Utiliser le choix de la console')}</Action>}
                {gameEmulators.options.map(option=><Action key={option.choice||option.adapter} disabled={busy||option.selected} onClick={()=>perform(async()=>{
                  // « azahar@flatpak »: another installed copy than the first found (test console, 23/11/2026)
                  const value=await rpc.chooseGameEmulator(selectedRom.id,option.choice||option.adapter);setGameEmulators(value);await refreshGameState();
                  restoreGameEmulatorFocus('');
                  return t('{a} sélectionné uniquement pour ce jeu', { a: emulatorLabel(option.adapter) });
                })} selected={option.selected}>{emulatorLabel(option.adapter)} · {option.romdeckPortable?t('portable ROMDeck'):option.backend}</Action>)}
              </div>
              {!gameEmulators.options.length&&<small>{t('Aucun autre profil automatique certifié et installé pour cette console. Le panneau Systèmes permet d’installer ou configurer un émulateur.')}</small>}
              {gameEmulators.retroarchInstalled&&<div className="romdeck-controller"><h4>{t('Core RetroArch de ce jeu')}</h4>
                <p>{t('Choix explicite, sans déduction depuis l’extension :')} <strong>{gameEmulators.selectedCore||t('aucun core sélectionné')}</strong>.</p>
                <div className="romdeck-actions">
                  {/* test console navigation pass (25/11/2026): the chosen core greyed out and the focus jumped away; it stays on it. */}
                  {gameEmulators.coreOptions.map(core=><Action className={`romdeck-retroarch-core-${core.id}`} key={core.id} disabled={busy} onClick={()=>core.selected?undefined:perform(async()=>{
                    const value=await rpc.chooseGameRetroarchCore(selectedRom.id,core.id);setGameEmulators(value);await refreshGameState();
                    focusFirstAvailable([`romdeck-retroarch-core-${core.id}`]);
                    return t('{a} sélectionné pour ce jeu · Steam et DeckLink utiliseront le même core', { a: core.label });
                  })} selected={core.selected}>{core.label}</Action>)}
                </div>
                {!gameEmulators.coreOptions.length&&<small>{t('Aucun core compatible installé dans les dossiers RetroArch/EmuDeck reconnus. ROMDeck ne lancera pas ce jeu en devinant un core.')}</small>}
              </div>}
              <small>{t('En changeant d’émulateur, ROMDeck restaure d’abord la configuration manettes qu’il avait préparée pour ce jeu ; un fichier que vous avez modifié n’est jamais écrasé.')}</small>
            </div>}
            {controllerPlan&&controllerPlan.detected>0&&<div className="romdeck-controller"><h4>{t('{n} manette(s) détectée(s)',{ n: controllerPlan.detected })}</h4>
              <p>{controllerPlan.adapter||t('Émulateur non choisi')} · {controllerPlan.note}</p>
              {controllerPlan.detected>=2&&<p>{controllerPlan.setupRequired?t('Configuration avant lancement recommandée.'):controllerPlan.status==='limited'?t('Certaines manettes ne pourront pas être utilisées.'):t('Affectation automatique disponible.')} {t('Capacité adaptateur :')} {controllerPlan.maxLocalPlayers||t('non déclarée')} {t('joueur(s). Jeu :')} {controllerPlan.gameMaxLocalPlayers||t('non déclaré')} {t('joueur(s) local(aux).')}</p>}
              {controllerPlan.configuration.prepared&&<p>{t('Profil ROMDeck préparé pour')} <strong>{controllerPlan.configuration.players}</strong> {t('joueur(s) · adaptateur {a}.',{ a: controllerPlan.configuration.adapterVersion })}</p>}
              {controllerPlan.configuration.drifted&&<p><strong>{t('Conflit :')}</strong> {t('le fichier de configuration a changé depuis la préparation. ROMDeck refuse de l’écraser ou de le restaurer automatiquement.')}</p>}
              {controllerPlan.detected>=2&&<div className="romdeck-actions">
                {controllerPlan.canPrepare&&!controllerPlan.configuration.prepared&&!controllerPlan.configuration.drifted&&<Action disabled={busy} onClick={()=>perform(async()=>{
                  if(!selectedRom)throw new Error(t('ROM absente'));
                  const defaultLayout=controllerPlan.layouts?.[0]?.id||'standard';
                  const result=await rpc.controllerPrepare(selectedRom.id,controllerPlan.detected,controllerOrder([],controllerPlan.detected,controllerPlan.detected),defaultLayout,Array.from({length:controllerPlan.detected},()=>defaultLayout),Array.from({length:controllerPlan.detected},()=>'standard'),Array.from({length:controllerPlan.detected},()=>({deadzone:10,invertY:false,rumble:false})));
                  if(!result.ok)throw new Error(result.reason||t('Préparation des manettes refusée'));
                  await refreshGameState();return result.unchanged?t('Profil manettes déjà prêt'):t('Profil {a} préparé avec sauvegarde', { a: result.adapterVersion||result.adapter });
                })}>{t('Préparer')} {controllerPlan.detected} {t('manettes')}</Action>}
                {controllerPlan.configuration.prepared&&<Action disabled={busy||!controllerPlan.configuration.canRollback} onClick={()=>perform(async()=>{
                  if(!selectedRom)throw new Error(t('ROM absente'));
                  const result=await rpc.controllerRollback(selectedRom.id);
                  if(!result.ok)throw new Error(result.reason||t('Restauration refusée'));
                  await refreshGameState();return t('Configuration précédente restaurée exactement');
                })}>{t('Restaurer la configuration précédente')}</Action>}
              </div>}
              {controllerPlan.issues.map(issue=><small key={`${issue.owner}:${issue.code}`}><code>{issue.code}</code> · {({user:t('vous'),romdeck:t('Consoles'),gamesourcehub:t('Catalogue'),emulator:t('l’émulateur')} as Record<string,string>)[issue.owner]||issue.owner} · {issue.detail}</small>)}
            </div>}
            </DetailGroup>
            <DetailGroup id="steam" title={hasDecklink?t('Steam et DeckLink'):'Steam'} summary={steamPreview?.mapping?t('raccourci lié'):t('pas de raccourci')} open={detailGroups.includes('steam')} onToggle={toggleDetailGroup}>
            {steamPreview&&<div className="romdeck-steam"><h4>Steam</h4>
              <p>{steamPreview.mapping
                ? (steamPreview.mapping.ownership==='managed'?t('Raccourci géré par ROMDeck'):t('Raccourci externe lié'))
                : steamCandidate?t('Raccourci externe exact détecté : {a}', { a: steamCandidate.title }):t('Aucun raccourci lié')}</p>
              <div className="romdeck-actions">
                {!steamPreview.mapping&&steamCandidate&&<Action disabled={!steamPreview.allowed||busy} onClick={()=>perform(async()=>{
                  const result=await linkExternalSteamShortcut(steamPreview,steamCandidate);if(!result.ok)throw new Error(result.error);
                  await refreshSteam();return t('Raccourci Steam existant lié sans modification');
                })}>{t('Lier l’existant')}</Action>}
                {steamPreview.mapping?.ownership!=='linked'&&<Action className="romdeck-steam-add" disabled={!steamPreview.allowed||busy} onClick={()=>perform(async()=>{
                  const result=await createOrRepairSteamShortcut(steamPreview);if(!result.ok)throw new Error(result.error);
                  await refreshSteam();void refreshCollections().catch(()=>null);const kept=Number((result as any).artwork?.preserved||0);
                  const done=result.created?t('Raccourci Steam créé et confirmé'):t('Raccourci Steam réparé et confirmé');
                  return kept?done+' · '+t('{n} image(s) posée(s) par un autre plugin ou par vous, conservée(s)',{ n: kept }):done;
                })}>{steamPreview.mapping?t('Réparer le raccourci'):steamCandidate?t('Ajouter à Steam (raccourci séparé)'):t('Ajouter à Steam')}</Action>}
              </div>
              {/* Ergonomics C2: the two ways out of Steam apart from adding and repairing, under their own title. */}
              {steamPreview.mapping&&<><h4 className="romdeck-steam-unlink-title">{t('Détacher de Steam')}</h4><div className="romdeck-actions romdeck-steam-unlink">
                {<Action disabled={busy} onClick={()=>perform(async()=>{
                  await rpc.steamForget(selectedRom.id);await refreshSteam();return t('Association oubliée ; le raccourci Steam est conservé');
                })}>{t('Oublier le lien')}</Action>}
                {steamPreview.mapping?.ownership==='managed'&&<Action className="romdeck-danger-action" disabled={busy} onClick={openSteamRemoveConfirm}>{t('Retirer de Steam')}</Action>}
              </div></>}
              {steamPreview.mapping?.ownership==='managed'&&steamRemoveConfirm&&<div className="romdeck-launch-overlay">
                <Focusable className="romdeck-launch-dialog" ref={steamRemoveConfirmRef as any} flow-children="column" onCancelButton={closeSteamRemoveConfirm}>
                <h2>{t('Retirer uniquement ce raccourci Steam géré ?')}</h2>
                <p>{t('La ROM, les sauvegardes, BIOS, firmwares et profils d’émulateur seront conservés. Aucun raccourci externe ne peut utiliser cette action.')}</p>
                <div className="romdeck-actions"><Action disabled={busy} onClick={()=>perform(async()=>{
                  if(!selectedRom||steamPreview.mapping?.ownership!=='managed')throw new Error(t('Mapping Steam géré absent'));
                  const appId=steamPreview.mapping.app_id;
                  const removed=await removeManagedSteamShortcut(appId);
                  if(!removed.ok)throw new Error(removed.error||t('Retrait Steam non confirmé'));
                  const confirmed=await rpc.steamRemoved(selectedRom.id,appId);
                  if(!confirmed.ok||!confirmed.removed)throw new Error(t('Mapping ROMDeck non confirmé après retrait Steam'));
                  setSteamRemoveConfirm(false);await refreshSteam();void refreshCollections().catch(()=>null);
                  // The dialog and the remove button are both gone: focus the add button (test console run, 22/11/2026: nothing had the focus).
                  focusFirstAvailable(['romdeck-steam-add','romdeck-detail-back']);
                  return t('Raccourci Steam géré retiré · jeu et données conservés');
                })}>{t('Confirmer le retrait Steam')}</Action>
                  <Action disabled={busy} onClick={closeSteamRemoveConfirm}>{t('Annuler')}</Action></div>
                </Focusable>
              </div>}
              <small>{t('ROMDeck ne modifie jamais automatiquement un raccourci externe. « Oublier » ne supprime rien dans Steam. « Retirer de Steam » exige une seconde confirmation et ne touche pas au jeu.')}</small>
            </div>}
            {controllerPlan?.adapter==='dolphin-emu'&&<div className="romdeck-dolphin-netplay"><h4>{t('Jouer en réseau · Dolphin')}</h4>
              <p>{t('Dolphin règle ses parties en réseau dans sa propre fenêtre. ROMDeck l’ouvre avec ce jeu dans sa liste et le réseau déjà réglé : Outils › Démarrer NetPlay, puis Héberger. Dès que la partie est hébergée, les amis DeckLink la voient et la rejoignent avec l’adresse déjà remplie (Connexion). Cette fenêtre se pilote au pavé tactile ou à la souris.')}</p>
              <div className="romdeck-actions"><Action className="romdeck-dolphin-netplay-open" disabled={busy} onClick={()=>perform(async()=>{
                // The player's Steam name in Dolphin's NetPlay window, not « ROMDeck » (test console run, 22/11/2026).
                let nick='';try{const self=(globalThis as any).friendStore?.m_FriendsUIFriendStore?.m_self;nick=String(self?.m_persona?.m_strPlayerName||'');}catch{}
                const prepared=await rpc.dolphinNetplayOpen(selectedRom.id,nick);
                const launched=await runSteamShortcut(prepared.appId);
                return launched.ok?t('Dolphin s’ouvre : Outils › Démarrer NetPlay'):(launched.error||t('Lancement refusé'));
              })}>{t('Ouvrir Dolphin pour jouer en réseau')}</Action></div></div>}
            {/* Console review, 12/12/2026, point 16: « Jouer à plusieurs » only once an invitation is possible for this game; before
                that, the block says what it does: check the network readiness. */}
            {hasDecklink&&<div className="romdeck-decklink-invite"><h4>{inviteReadiness?.romId===selectedRom.id&&inviteReadiness.canInvite?t('Jouer à plusieurs · DeckLink'):t('Préparation réseau · DeckLink')}</h4>
              {inviteReadiness?.romId===selectedRom.id?<>
                <p>{inviteReadiness.state==='hostable'
                  ?t('Prêt : hébergez une partie, vos amis la rejoignent depuis DeckLink, en réseau local ou par Internet.')
                  :inviteReadiness.state==='awaiting_session_adapter'
                  ?t('Le jeu est prêt pour DeckLink. Seule l’ouverture du salon réseau reste indisponible dans ROMDeck.')
                  :t('Invitation impossible : {a}',{ a: inviteReadiness.reason })}</p>
                {inviteReadiness.steps.map(step=><div className={`romdeck-readiness romdeck-readiness-${step.state==='ready'?'ready':step.blocking?'missing':'unverified'}`} key={step.id}>
                  <strong>{step.label}</strong><span>{step.detail}</span>
                </div>)}
              </>:<p>{t('Vérifie le raccourci Steam, les versions et le mode réseau avant d’inviter quelqu’un. Rien n’est modifié.')}</p>}
              {/* Audit R-20: no session adapter exists yet; say so instead of offering an invitation. */}
              <small className="romdeck-muted">{t('Jeu en réseau RetroArch, Flycast et Dolphin : l’hôte lance la partie ici, ses amis DeckLink la rejoignent avec le même fichier et le même émulateur. Par Internet (RetroArch et Flycast), la partie passe par la connexion directe chiffrée de DeckLink : aucune adresse publique, aucun port ouvert. Dolphin : réseau local seulement.')}</small>
              {inviteReadiness?.romId===selectedRom.id&&inviteReadiness.canInvite&&<div className="romdeck-actions"><Action className="romdeck-netplay-host" disabled={busy} onClick={()=>perform(async()=>{
                const prepared=await rpc.netplayHost(selectedRom.id);
                const launched=await runSteamShortcut(prepared.appId);
                return launched.ok?t('Partie en réseau ouverte : vos amis la rejoignent depuis DeckLink'):(launched.error||t('Lancement refusé'));
              })}>{t('Héberger une partie en réseau')}</Action>
                {/* PSP: ad hoc data goes from player to player, so by Internet the game meets on PPSSPP's public relay. */}
                {inviteReadiness.adapter==='ppsspp'&&<Action className="romdeck-netplay-host-internet" disabled={busy} onClick={()=>perform(async()=>{
                  const prepared=await rpc.netplayHostInternet(selectedRom.id);
                  const launched=await runSteamShortcut(prepared.appId);
                  return launched.ok?t('Partie PSP ouverte sur le relais public : vos amis la rejoignent depuis DeckLink, d’où qu’ils soient'):(launched.error||t('Lancement refusé'));
                })}>{t('Héberger par Internet (relais public PPSSPP)')}</Action>}
                {/* Dolphin: ROMDeck opens the NetPlay room itself; « Start » once the friends are in (dolphin_ui). */}
                {inviteReadiness.adapter==='dolphin-emu'&&<Action className="romdeck-dolphin-start" disabled={busy} onClick={()=>perform(async()=>{
                  const result=await rpc.dolphinNetplayStart(selectedRom.id);
                  return result.ok?t('Partie NetPlay lancée'):t('La partie n’a pas démarré : la lancer avec « Start » dans la salle');
                })}>{t('Lancer la partie NetPlay')}</Action>}</div>}
              <div className="romdeck-actions"><Action className="romdeck-decklink-invite-check" disabled={busy} onClick={async()=>{
                // The button is disabled (rendered without focus) during the
                // RPC, then relabelled: bring controller focus back to it.
                await perform(async()=>{
                  const result=await rpc.decklinkInviteReadiness(selectedRom.id);setInviteReadiness(result);
                  return result.canInvite?t('Invitation possible'):t('Préparation DeckLink vérifiée · invitation encore indisponible');
                });
                restoreSettingsFocus('romdeck-decklink-invite-check');
              }}>{inviteReadiness?.romId===selectedRom.id?t('Revérifier la préparation réseau'):t('Vérifier la préparation réseau')}</Action></div>
            </div>}
            <NetplaySessionRole romId={selectedRom.id}/>
            <PublicLobbyList romId={selectedRom.id} busy={busy} perform={perform} restoreFocus={restoreSettingsFocus}/>
            </DetailGroup>
            {/* test console, 23/11/2026: ~30 presses down to reach this list, and « Préparer la désinstallation » one press
                below it: its own group now, before the file group. */}
            <DetailGroup id="supplements" title={t('Mises à jour et DLC')} summary={gameSupplements?.romId===selectedRom.id&&!gameSupplements.error?t('{u} mise(s) à jour et {d} DLC chez GameSourceHub',{ u: gameSupplements.counts?.update??0, d: gameSupplements.counts?.dlc??0 }):''} open={detailGroups.includes('supplements')} onToggle={toggleDetailGroup}>
            {/* Updates and DLC alone for this installed game (GameSourceHub contract 2): every release that carries them,
                checked against the installed file; one made for another base game is shown, never offered. */}
            <div className="romdeck-game-supplements">
              {gameSupplements?.romId===selectedRom.id?<>
                {gameSupplements.error?<p>{tx(gameSupplements.error)}</p>
                  :<p>{t('{u} mise(s) à jour et {d} DLC chez GameSourceHub',{ u: gameSupplements.counts?.update??0, d: gameSupplements.counts?.dlc??0 })}
                    {gameSupplements.latest_update_version?' · '+t('dernière : {v}',{ v: gameSupplements.latest_update_version }):''}
                    {gameSupplements.installed.update_label?' · '+t('mise à jour installée par ROMDeck : {v}',{ v: gameSupplements.installed.update_label })
                      :gameSupplements.installed.version_number!==null?' · '+t('installée : v{n}',{ n: gameSupplements.installed.version_number }):''}</p>}
                {!gameSupplements.error&&!!gameSupplements.installed.loose_updates?.length&&<div className="romdeck-store-warning">{t('Eden applique aussi ces mises à jour trouvées dans ses dossiers de jeux : {list}. Deux versions mélangées coupent les parties en réseau ; rangez-les hors de ces dossiers (ROMDeck ne déplace pas vos fichiers).',{ list: gameSupplements.installed.loose_updates.map(item=>item.file).join(', ') })}</div>}
                {!gameSupplements.error&&gameSupplements.installed.packed&&<div className="romdeck-store-warning">{t('Ce fichier contient déjà une mise à jour intégrée : ROMDeck n’en installe pas une autre par-dessus (programme et données mélangés, parties en réseau coupées). Pour une autre version, prends un fichier du jeu de base.')}</div>}
                {!gameSupplements.error&&!gameSupplements.installed.update_label&&gameSupplements.installed.version_number===0&&<small>{t('Version lue dans le nom du fichier : une mise à jour intégrée au fichier (.xci) n’est pas comptée, l’écran titre du jeu fait foi.')}</small>}
                {(()=>{
                  // test console, 23/11/2026: four lines had the same file name and others a hoster's id (« EANe7GthzD »)
                  // or nothing: a readable label, numbered when two lines read the same, the source beside it.
                  const label=(item:typeof gameSupplements.items[number])=>{
                    const raw=String(item.title||'').trim();
                    const opaque=!raw||(!/[\s.\[]/.test(raw)&&raw.length<=16);
                    return opaque?`${item.kind==='dlc'?t('DLC'):t('Mise à jour')} ${item.version||t('(version inconnue)')}`:raw;
                  };
                  const seen:Record<string,number>={};const total:Record<string,number>={};
                  for(const item of gameSupplements.items){const key=label(item);total[key]=(total[key]||0)+1;}
                  return gameSupplements.items.map(item=>{const key=label(item);seen[key]=(seen[key]||0)+1;return {item,title:total[key]>1?`${key} · ${seen[key]}/${total[key]}`:key};});
                })().map(({item,title})=>
                  <Action key={item.id} className={`romdeck-game-supplement${item.match==='other'?' romdeck-lobby-locked':''}`} disabled={busy} onClick={()=>perform(async()=>{
                    if(item.match==='other') return tx(item.reason);
                    if(!item.preflight_available) return t('GameSourceHub ne propose pas encore de téléchargement pour cette ligne');
                    // The source's published id, never its label (test machine, 23/11/2026: « Axekin » was refused).
                    const preview=await rpc.gameSupplementPreview(selectedRom.id,item.carrier_release_id,item.id,item.source_id);
                    setSupplementPlan({...preview,id:item.id,release:item.carrier_release_id,sourceId:item.source_id,romId:selectedRom.id});
                    focusFirstAvailable(['romdeck-game-supplement-install','romdeck-game-supplement-cancel']);
                    return preview.allowed?t('Vérifié : confirmer pour télécharger et installer'):(preview.blockers.map(tx).join(t(' ; '))||t('Installation impossible'));
                  })}>
                    <span className="romdeck-lobby-name">{title}</span>
                    <span className="romdeck-lobby-pills">
                      <span className="romdeck-pill">{item.kind==='update'?t('mise à jour'):t('DLC')}</span>
                      {!!item.version&&<span className="romdeck-pill">{item.version}</span>}
                      {item.newer===true&&<span className="romdeck-pill romdeck-pill-open">{t('plus récente')}</span>}
                      {item.newer===false&&<span className="romdeck-pill">{t('déjà dépassée')}</span>}
                      {item.match==='same'&&<span className="romdeck-pill">{t('même jeu de base')}</span>}
                      {item.match!=='same'&&<span className="romdeck-pill romdeck-pill-locked">{item.match==='other'?t('autre jeu de base'):t('identité non vérifiée')}</span>}
                      {!!item.source&&<span className="romdeck-pill">{item.source}</span>}
                      {!item.carrier_has_base_file&&<span className="romdeck-pill">{t('sans le jeu de base')}</span>}
                      {item.installed&&<span className="romdeck-pill romdeck-pill-open">{t('installée par ROMDeck')}</span>}
                    </span>
                    {!!item.reason&&<small className="romdeck-lobby-detail">{tx(item.reason)}</small>}
                  </Action>)}
                {supplementPlan?.romId===selectedRom.id&&<div className="romdeck-store-preflight">
                  <strong>{supplementPlan.kind==='dlc'?t('DLC'):t('Mise à jour')}{supplementPlan.version?' '+supplementPlan.version:''}</strong>
                  <small>{t('Pour {e} · jeu {b}',{ e: supplementPlan.emulator||'—', b: supplementPlan.base_title_id||'—' })}{supplementPlan.source?' · '+supplementPlan.source:''}{supplementPlan.host?' · '+supplementPlan.host:''}</small>
                  {supplementPlan.blockers.map(item=><div className="romdeck-error" key={item}>{tx(item)}</div>)}
                  {supplementPlan.notices.map(item=><small key={item}>{tx(item)}</small>)}
                  <div className="romdeck-actions">
                    {supplementPlan.allowed&&<Action okLabel={t('Télécharger')} className="romdeck-game-supplement-install" disabled={busy} onClick={()=>perform(async()=>{
                      await rpc.gameSupplementInstall(selectedRom.id,supplementPlan.release,supplementPlan.id,supplementPlan.sourceId,supplementPlan.preview_token);
                      setSupplementPlan(null);setTab('Téléchargements');
                      return t('Téléchargement et installation lancés · suivez-les dans Téléchargements');
                    })}>{t('Télécharger et installer dans Eden')}</Action>}
                    <Action className="romdeck-game-supplement-cancel" disabled={busy} onClick={()=>{setSupplementPlan(null);restoreSettingsFocus('romdeck-game-supplements-load');}}>{t('Annuler')}</Action>
                  </div>
                </div>}
              </>:<p>{t('Les mises à jour et DLC de ce jeu chez GameSourceHub, comparés au fichier installé. Rien n’est téléchargé sans votre accord.')}</p>}
              {gameSupplements?.romId===selectedRom.id&&<RomdeckInstalledSupplements romId={selectedRom.id} items={gameSupplements.romdeck_installed??[]} busy={busy} perform={perform} restoreFocus={restoreSettingsFocus} onQueued={()=>setTab('Téléchargements')}/>}
              <div className="romdeck-actions"><Action className="romdeck-game-supplements-load" disabled={busy} onClick={async()=>{
                await perform(async()=>{
                  const result=await rpc.gameSupplements(selectedRom.id,'all',0);setGameSupplements(result);
                  return result.error?tx(result.error):t('{n} ligne(s) trouvée(s)',{ n: result.total });
                });
                restoreSettingsFocus('romdeck-game-supplements-load');
              }}>{gameSupplements?.romId===selectedRom.id?t('Actualiser les mises à jour et DLC'):t('Chercher les mises à jour et DLC')}</Action></div>
            </div>
            </DetailGroup>
            {PATCH_CONSOLES.includes(selectedRom.system||'')&&<GamePatches romId={selectedRom.id} busy={busy} perform={perform} open={detailGroups.includes('patches')} onToggle={toggleDetailGroup}/>}
            <DetailGroup id="files" title={t('Fichier, sauvegardes et désinstallation')} summary={gameSaves?.source?t('sauvegardes associées'):''} open={detailGroups.includes('files')} onToggle={toggleDetailGroup}>
            <div className="romdeck-actions romdeck-file-actions"><h4>{t('Fichier et source')}</h4>
              {/* Console review, 12/12/2026, point 14: the path is in « Détails techniques ». */}
              <small>{t('{size} sur le disque',{ size: prettyBytes(selectedRom.content_size??selectedRom.size) })}{selectedRom.installed_version?' · '+t('version {v}',{ v: selectedRom.installed_version }):''}</small>
              <Action disabled={busy} onClick={()=>perform(async()=>{
                // Audit U-05: above 256 MiB the check runs as a task (progress, cancel).
                if((selectedRom.size||0)>256*1024*1024){await rpc.verifyRom(selectedRom.id);setTab('Téléchargements');return t('Vérification lancée · suivez-la dans Téléchargements');}
                return 'SHA-256 : '+(await rpc.hash(selectedRom.id)).sha256;})}>{t('Vérifier SHA-256')}</Action>
              {/* Updates are accepted only from the pinned source. A free text field took any
                  identifier from a keyboard (test machine, 17/11/2026): offer the game's real sources. */}
              <small>{t('Source épinglée :')} {sourcePin?(sourceLabels[sourcePin]||sourcePin):t('aucune')}</small>
              {selectedRom.catalog_game_id&&<Action className="romdeck-source-choose" disabled={busy} onClick={()=>perform(async()=>{
                const detail=await rpc.storeDetail(selectedRom.catalog_game_id!,uiLanguage());
                const seen=new Map<string,string>();
                for(const release of detail.releases?.items||[]){
                  for(const identity of [...((release as any).source_identities||[]),{id:release.source_id,label:release.source_label}]){
                    if(identity?.id&&/^source:[0-9a-f]{16,64}$/.test(identity.id)&&!seen.has(identity.id))seen.set(identity.id,identity.label||identity.id);
                  }
                }
                setSourceChoices({romId:selectedRom.id,items:[...seen].map(([id,label])=>({id,label}))});
                setSourceLabels(current=>({...current,...Object.fromEntries(seen)}));
                return seen.size?t('{n} source(s) proposée(s) par le catalogue',{ n: seen.size }):t('Le catalogue ne propose aucune source pour ce jeu');
              })}>{t('Choisir la source épinglée')}</Action>}
              {sourceChoices?.romId===selectedRom.id&&<div className="romdeck-actions">
                {sourceChoices.items.map(item=><Action key={item.id} disabled={busy||item.id===sourcePin} onClick={()=>perform(async()=>{
                  await rpc.pin(selectedRom.id,item.id);setSourcePin(item.id);setSourceChoices(null);return t('Source épinglée');})}>{item.label}</Action>)}
                <Action disabled={busy||!sourcePin} onClick={()=>perform(async()=>{
                  await rpc.pin(selectedRom.id,'');setSourcePin('');setSourceChoices(null);return t('Source désépinglée');})}>{t('Ne rien épingler')}</Action>
              </div>}
              {selectedRom.present===1&&<Action disabled={busy||!config?.install_root} onClick={()=>perform(()=>rpc.install(selectedRom.path,selectedRom.system||'',false,''),t('Import ajouté'))}>{t('Importer dans le dossier configuré')}</Action>}
            </div>
            {gameSaves&&<div className="romdeck-controller"><h4>{t('Sauvegardes de ce jeu')}</h4>
              {gameSaves.source?<p>{t('Dossier associé :')} <strong>{gameSaves.source}</strong></p>:<p>{t('Aucun dossier associé. ROMDeck ne devine jamais une sauvegarde depuis le nom du jeu.')}</p>}
              {/* 21/12/2026: a standalone emulator's game declares only the files its own launches wrote. */}
              {gameSaves.exact?.state==='exact'&&<small className="romdeck-exact-saves">{t('Copie des sauvegardes : {n} fichier(s) écrits par ce jeu.',{ n: gameSaves.exact.files })}{gameSaves.exact.shared?' '+t('Dont {n} partagé(s) avec d’autres jeux du même émulateur (carte mémoire commune).',{ n: gameSaves.exact.shared }):''}</small>}
              {gameSaves.exact?.state==='none'&&<small className="romdeck-exact-saves">{t('Pas encore de partie : aucun fichier de sauvegarde de ce jeu n’est connu, rien n’est copié pour lui.')}</small>}
              {gameSaves.exact?.state==='over'&&<small className="romdeck-exact-saves">{t('Trop de fichiers ont changé pendant une partie : rien n’est copié pour ce jeu. Associez son dossier de sauvegarde ci-dessous.')}</small>}
              {gameSaves.sourceMissing&&<div className="romdeck-error">{t('Le dossier associé n’est plus sous une racine de sauvegarde autorisée. Aucune opération n’est possible.')}</div>}
              {!gameSaves.candidates.length&&<small>{t('Ajoutez d’abord une racine de sauvegarde dans Paramètres. Seuls cette racine et ses dossiers directs seront proposés.')}</small>}
              <div className="romdeck-actions">
                {gameSaves.candidates.filter(candidate=>allSaveFoldersRom===selectedRom.id||candidate.suggested!==false||candidate.path===gameSaves.source).map(candidate=><Action key={candidate.id} disabled={busy||candidate.path===gameSaves.source} onClick={()=>perform(async()=>{
                  const state=await rpc.setGameSaveSource(selectedRom.id,candidate.path);setGameSaves(state);setSaveRestorePreview(null);return t('Dossier associé : {a}', { a: candidate.label });
                })} selected={candidate.path===gameSaves.source}>{candidate.label}</Action>)}
                {allSaveFoldersRom!==selectedRom.id&&gameSaves.candidates.some(candidate=>candidate.suggested===false&&candidate.path!==gameSaves.source)&&<Action className="romdeck-save-folders-all" disabled={busy} onClick={()=>setAllSaveFoldersRom(selectedRom.id)}>{t('Autres dossiers ({n})',{ n: gameSaves.candidates.filter(candidate=>candidate.suggested===false&&candidate.path!==gameSaves.source).length })}</Action>}
                {gameSaves.source&&<Action disabled={busy} onClick={()=>perform(async()=>{const state=await rpc.setGameSaveSource(selectedRom.id,'');setGameSaves(state);setSaveRestorePreview(null);return t('Association retirée · aucun fichier supprimé');})}>{t('Retirer l’association')}</Action>}
                <Action disabled={busy||!gameSaves.source} onClick={()=>perform(async()=>{const state=await rpc.createGameSaveSnapshot(selectedRom.id);setGameSaves(state);return t('Snapshot privé créé');})}>{t('Créer un snapshot maintenant')}</Action>
              </div>
              {gameSaves.snapshots.map(snapshot=><div className="romdeck-job" key={snapshot.id}>
                <strong>{snapshot.reason==='pre-restore'?t('Sauvegarde automatique avant restauration'):t('Snapshot manuel')}</strong>
                <small>{new Date(snapshot.createdAt*1000).toLocaleString()} · {prettyBytes(snapshot.bytes)}</small>
                <Action className={`romdeck-save-preview-${snapshot.id.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`} disabled={busy} onClick={()=>{rememberInlinePreviewFocus(`romdeck-save-preview-${snapshot.id.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`);void perform(async()=>{const preview=await rpc.saveRestorePreview(selectedRom.id,snapshot.id);setSaveRestorePreview(preview);
                  // Lot 16 (test machine): the focus stayed on « Préparer la restauration ». The restore
                  // replaces current saves: like an uninstall, the focus goes to « Annuler ».
                  focusFirstAvailable(['romdeck-save-restore-cancel']);return t('Restauration vérifiée : {a} fichier(s) · confirmation requise', { a: preview.files });});}}>{t('Préparer la restauration')}</Action>
                {saveRestorePreview?.id===snapshot.id&&<div className="romdeck-store-preflight">
                  <small>{t('{n} fichier(s) ·',{ n: saveRestorePreview.files })} {prettyBytes(saveRestorePreview.bytesUncompressed)} {t('décompressés · SHA-256')} {saveRestorePreview.sha256.slice(0,12)}…</small>
                  <small>{t('ROMDeck créera d’abord un snapshot automatique du dossier actuel, puis utilisera un remplacement atomique.')}</small>
                  <div className="romdeck-actions"><Action disabled={busy} onClick={()=>perform(async()=>{const result=await rpc.restoreGameSave(selectedRom.id,snapshot.id,saveRestorePreview.previewToken);setGameSaves(result.state);setSaveRestorePreview(null);return t('{a} fichier(s) restauré(s) · backup actuel conservé', { a: result.files });})}>{t('Confirmer la restauration')}</Action>
                    <Action className="romdeck-save-restore-cancel" disabled={busy} onClick={()=>cancelInlinePreview(()=>setSaveRestorePreview(null))}>{t('Annuler')}</Action></div>
                </div>}
              </div>)}
            </div>}
            {!!selectedRom.disc_members?.length&&<div className="romdeck-disc-members"><h4>{t('Disques')}</h4>
              <small>{t('Liste de disques (.m3u) : l’émulateur change de disque sans quitter le jeu. Disques : {list}.',{ list: selectedRom.disc_members.map(item=>item.present===1?String(item.number):t('{n} (absent)',{ n: item.number })).join(', ') })}</small>
              {selectedRom.disc_members.length>0&&<small>{t('La désinstallation retire la liste et ses {n} disque(s) présents.',{ n: selectedRom.disc_members.filter(item=>item.present===1).length })}</small>}
            </div>}
            {/* Audit 422/423: another disk, without losing anything (gameMove.tsx). */}
            {selectedRom.present===1&&<div className="romdeck-move-block"><h4>{t('Emplacement')}</h4>
              <GameMove romId={selectedRom.id} busy={busy} perform={perform} onStarted={()=>void loadOverview()}/></div>}
            <div className="romdeck-uninstall"><h4>{t('Désinstallation')}</h4>
              {!uninstallPreview&&<Action className="romdeck-uninstall-preview romdeck-danger-action" disabled={busy} onClick={()=>{rememberInlinePreviewFocus('romdeck-uninstall-preview');void perform(async()=>{
                const value=await rpc.uninstallPreview(selectedRom.id);
                const discs:UninstallPreview[]=[];
                for(const member of (selectedRom.disc_members||[]).filter(item=>item.present===1)){
                  const disc=await rpc.uninstallPreview(member.id);
                  if(!disc.allowed){value.allowed=false;value.blockers=[...(value.blockers||[]),t('Disque {n} : {reason}',{ n: member.number, reason: disc.reason })];value.reason=value.reason||value.blockers[value.blockers.length-1];}
                  discs.push(disc);
                }
                value.bytes+=discs.reduce((sum,item)=>sum+(item.bytes||0),0);
                setUninstallSet(discs);setUninstallPreview(value);
                // Lot 5 (test machine, 19/11/2026): the pressed button disappears and the focus was lost
                // entirely. A deletion: the focus goes to « Annuler », never to the confirmation.
                focusFirstAvailable(['romdeck-uninstall-cancel']);
                if(!value.allowed)throw new Error(value.reason||t('Désinstallation refusée'));
                return t('Prévisualisation prête · une seconde confirmation est requise');
              });}}>{t('Préparer la désinstallation')}<br/><small>{t('Supprime le fichier du jeu · sauvegardes conservées')}</small></Action>}
              {uninstallPreview&&<>
                <p>{uninstallPreview.allowed
                  ? (uninstallPreview.freed_bytes!=null&&uninstallPreview.freed_bytes<uninstallPreview.bytes
                    ? t('{a} seront retirés de la bibliothèque, {b} libérés : le reste est encore partagé avec un téléchargement conservé. Saves, BIOS, firmwares, clés et téléchargements sources sont conservés.', { a: prettyBytes(uninstallPreview.bytes), b: prettyBytes(uninstallPreview.freed_bytes) })
                    : t('{a} seront retirés. Saves, BIOS, firmwares, clés et téléchargements sources sont conservés.', { a: prettyBytes(uninstallPreview.bytes) }))
                  : uninstallPreview.reason}</p>
                {uninstallPreview.vita3kCopy&&<small className="romdeck-uninstall-vita3k">{t('La copie installée dans Vita3K ({a}) sera aussi retirée ; les sauvegardes, mises à jour et DLC de Vita3K sont conservés.', { a: prettyBytes(uninstallPreview.vita3kCopy.bytes) })}</small>}
                {uninstallPreview.linkedShortcutPreserved&&<small>{t('Le raccourci Steam externe lié sera conservé sans modification.')}</small>}
                {/* 30/12/2026 (field report): no more « Restaurer la configuration précédente » to find first. */}
                {uninstallPreview.allowed&&uninstallPreview.restoresControllerProfile&&<small className="romdeck-uninstall-controllers">{t('La configuration manettes que ROMDeck avait préparée pour ce jeu sera d’abord restaurée dans l’émulateur.')}</small>}
                {!!uninstallPreview.blockers?.length&&uninstallPreview.blockers.map(item=><small key={item}>{item}</small>)}
                <div className="romdeck-actions"><Action className="romdeck-danger-action" disabled={busy||!uninstallPreview.allowed} onClick={()=>perform(async()=>{
                  let steamRemoved=false;
                  if(uninstallPreview.requiresManagedSteamRemoval&&uninstallPreview.steam){
                    const removed=await removeManagedSteamShortcut(uninstallPreview.steam.app_id);
                    if(!removed.ok)throw new Error(removed.error||t('Retrait Steam non confirmé'));
                    steamRemoved=true;
                  }
                  const result=await rpc.uninstall(selectedRom.id,uninstallPreview.preview_token,steamRemoved);
                  if(!result.ok)throw new Error(t('Désinstallation refusée'));
                  // The playlist goes first: a removed disc then never rewrites or recreates it.
                  for(const disc of uninstallSet){
                    let discSteamRemoved=false;
                    if(disc.requiresManagedSteamRemoval&&disc.steam){
                      const removed=await removeManagedSteamShortcut(disc.steam.app_id);
                      if(!removed.ok)throw new Error(removed.error||t('Retrait Steam non confirmé'));
                      discSteamRemoved=true;
                    }
                    const done=await rpc.uninstall(disc.rom_id,disc.preview_token,discSteamRemoved);
                    if(!done.ok)throw new Error(t('Désinstallation refusée'));
                  }
                  removalFocusRef.current=true;setRestoreResultFocus(true);setSelectedRom(null);setUninstallPreview(null);setUninstallSet([]);await loadOverview();
                  if(result.vita3kCopyError)return t('Jeu désinstallé · copie Vita3K non retirée : {a}', { a: result.vita3kCopyError });
                  return result.cleanupPending?t('Jeu désinstallé · nettoyage différé signalé'):t('Jeu désinstallé · saves et prérequis conservés');
                })}>{t('Confirmer la désinstallation')}</Action>
                  <Action className="romdeck-uninstall-cancel" disabled={busy} onClick={()=>cancelInlinePreview(()=>{setUninstallPreview(null);setUninstallSet([]);})}>{t('Annuler')}</Action></div>
              </>}
            </div>
            </DetailGroup>
            {/* Console review, 12/12/2026, point 14 (TXT-09): AppID and paths in a fold of their own, closed at each opening. */}
            <DetailGroup id="technical" title={t('Détails techniques')} open={detailGroups.includes('technical')} onToggle={toggleDetailGroup}>
              <small className="romdeck-file-path">{t('Fichier : {a}',{ a: selectedRom.path })}</small>
              {!!steamPreview?.mapping&&<small className="romdeck-muted romdeck-steam-appid">{t('AppID Steam : {id}',{ id: steamPreview.mapping.app_id })}{steamPreview.mapping.ownership==='managed'?' · '+t('raccourci géré par ROMDeck'):' · '+t('raccourci externe lié')}</small>}
              <small className="romdeck-muted">{t('Identifiant ROMDeck : {id}',{ id: selectedRom.id })}</small>
            </DetailGroup>
          </div>}
  </>;
}

/** Loads what the library game page shows when a game is opened (audit R-17, step 3), moved out of page.tsx unchanged and called at the same
 *  place in the page: same order, same dependencies. Types generated by the checker. */
export type GameDetailLoadContext = {
  controllers: number;
  selectedRom: Rom | null;
  setControllerPlan: Dispatch<SetStateAction<ControllerPlan | null>>;
  setError: Dispatch<SetStateAction<string>>;
  setGameEmulators: Dispatch<SetStateAction<GameEmulatorOptions | null>>;
  setGameSaves: Dispatch<SetStateAction<GameSaves | null>>;
  setReadiness: Dispatch<SetStateAction<Readiness | null>>;
  setSaveRestorePreview: Dispatch<SetStateAction<SaveRestorePreview | null>>;
  setSteamPreview: Dispatch<SetStateAction<SteamPreview | null>>;
  setUninstallPreview: Dispatch<SetStateAction<UninstallPreview | null>>;
  setUninstallSet: Dispatch<SetStateAction<UninstallPreview[]>>;
};

export function useGameDetailLoad(ctx: GameDetailLoadContext) {
  const { controllers, selectedRom, setControllerPlan, setError, setGameEmulators, setGameSaves, setReadiness, setSaveRestorePreview, setSteamPreview, setUninstallPreview, setUninstallSet } = ctx;
  useEffect(()=>{
    let active=true;
    setReadiness(null);
    setControllerPlan(null);
    setGameEmulators(null);
    setSteamPreview(null);
    setUninstallPreview(null);setUninstallSet([]);
    setGameSaves(null);setSaveRestorePreview(null);
    if(selectedRom)Promise.all([rpc.readiness(selectedRom.id),rpc.steamPreview(selectedRom.id),rpc.controllerPlan(selectedRom.id,controllers),rpc.gameEmulators(selectedRom.id),rpc.gameSaves(selectedRom.id)])
      .then(([ready,steam,pads,emulators,saves])=>{if(active){setReadiness(ready);setSteamPreview(steam);setControllerPlan(pads);setGameEmulators(emulators);setGameSaves(saves)}})
      .catch(e=>{if(active)setError(errorText(e))});
    return ()=>{active=false};
  },[selectedRom,controllers]);
}
