import { ButtonItem, Focusable, TextField, ToggleField, Navigation } from '@decky/ui';
import { FileSelectionType, openFilePicker } from '@decky/api';
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { DriveCollections } from './driveCollections';
import { RommSettings } from './romm';
import { DebridSettings } from './debrid';
import { rpc, DiscSet, SystemAssetType, MissingRomSearch, DecklinkInviteReadiness, CatalogEntry, Config, ControllerPlan, CoreComponent, CoreComponentPreview, EmulatorInstallPreview, EmulatorUpdatePreview, GameEmulatorOptions, GameSaves, GameVersionCompatibility, Job, Overview, PluginUpdateStatus, Readiness, Rom, Release, SaveRestorePreview, SteamPreview, StoreAcquisitionPreview, StoreDetail, StoreFacet, StoreInstallPreview, StoreStatus, StoreSupplementPage, StoreSupplementPreview, SystemAsset, SystemAssetImportPreview, SystemAssetInstallPreview, SystemInfo, SystemRetroarchOptions, UninstallPreview, DownloadCleanupPreview, BackupCleanupPreview, DefaultLocations, SaveLocations, SettingsImportPreview, GamelistImportPreview } from './rpc';
import { Action } from './uiControls';
import { EmulatorUpdatesPanel } from './emulatorUpdatesPanel';
import { NetworkName, NintendoButtons } from './networkName';
import { DuplicateCopies } from './duplicates';
import { createOrRepairSteamShortcut, exactExternalShortcut, linkExternalSteamShortcut, removeManagedSteamShortcut, runSteamShortcut, syncMissingSteamArtwork } from './steamBridge';
import { BUTTON_LB, BUTTON_LT, BUTTON_RB, BUTTON_RT, BUTTON_Y, focusControllerElement, focusTimeout, pressControl, rememberControllerFocus, restoreControllerFocus, useControllerNavigation, useControllerShortcuts, firstFocusTarget } from './controllerNavigation';
import { bindSteamHeaderClearance } from './steamHeaderClearance';
import { removeRomdeckCollections, syncRomdeckCollections } from './steamCollections';
import { setMainMenuEntry } from './steamMainMenuEntry';
import { cardVariantHints, formatReleaseDate } from './storeCards';
import { language as uiLanguage, observeBackendText, t, tx } from './i18n';
import { errorText, jobDetailLabel, jobErrorSummary, jobIndeterminate, jobKindLabel, jobStatusLine, relativeAge } from './jobLabels';
import styles from './styles.css';
import { copyProviderDiagnostic, BIOS_CHOICES_PER_PAGE, SYSTEM_ASSET_PAGE, LIBRARY_PAGE_SIZE, LETTERS, STORE_DETAIL_CACHE_MS, STORE_DETAIL_CACHE_SIZE, Tab, TABS, Text, MultiText, FilterRow, Toggle, ValueList, Choice, VitaFirmwareBlock, DetailGroup, STORE_FILTERS_KEY, StoredStoreFilters, storedStoreFilters, decklinkInstalled, DETAIL_GROUPS_KEY, storedDetailGroups, hideBrokenCover, prettyBytes, storePreviewControlClass, supplementControlClass, systemAssetSourceLabel, coverHue, CoverFallback, VersionCompatibilityPanel, controllerCount, controllerNames, activeSteamControllerIndex, controllerOrder, controllerMaximum, controllerTopology, ControllerArtwork, CONTROLLER_FACES, controllerFaceOrder, cycleControllerFace, firstSectionControl, optionalReasonLabel, assetDateKindLabel, assetDatePrecisionLabel, assetDateMeaningLabel, ASSET_CODE_LABELS, assetCodeLabel, BIOS_GROUP_LABELS, biosGroupLabel } from './pageParts';
import type { Dispatch, SetStateAction, RefObject } from 'react';

/** 19/12/2026: the kind of disk under a storage, read by the backend in sysfs. */
const diskName=(disk:string)=>disk==='hdd'?t('Disque dur'):disk==='sd'?t('Carte SD'):disk==='ssd'?t('SSD'):'';

/** Settings tab (audit R-17 step 4, 20/11/2026), moved out of page.tsx unchanged. The four
 *  previews only this tab shows (settings import, gamelists, download and backup cleanup)
 *  live here; leaving the tab now closes them. The rest of the context is generated from
 *  the page by the TypeScript checker. */
// Folder of the last settings export (Documents/ROMDeck): the import picker opens there.
let lastSettingsExport='';

export type ListKey='rom_roots'|'bios_roots'|'save_roots'|'safe_remote_domains';
// settingsBackRef: B on an open preview of this tab closes it (set by the tab, called by the page).
export type SettingsContext = {
  settingsBackRef: { current: (()=>boolean)|null };
  busy: boolean;
  catalogUrl: string;
  chooseFile: (label: string, current: string, apply: (value: string) => void) => Promise<void>;
  chooseFolder: (label: string, current: string, apply: (value: string) => void, append?: boolean) => Promise<void>;
  config: Config | null;
  configDirty: boolean;
  defaultLocations: DefaultLocations | null;
  downloadRootText: string;
  focusFirstAvailable: (classes: string[]) => void;
  installText: string;
  layoutRef: RefObject<HTMLDivElement>;
  loadOverview: () => Promise<void>;
  onRefresh: () => Promise<void>;
  onScan: (root: string) => Promise<void>;
  openUpdateConfirm: () => void;
  overview: Overview | null;
  perform: (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;
  pickInto: (key: ListKey, label: string, focusClass: string) => Promise<void>;
  pluginUpdate: PluginUpdateStatus | null;
  quickSetup: (candidate: { base: string; roms: string; bios: string; tools?: string | undefined; source?: "settings" | "fallback" | undefined; exists: boolean; bios_exists: boolean; tools_exists?: boolean | undefined; }, index: number) => Promise<void>;
  quickStorageSetup: (candidate: { label: string; base: string; roms: string; bios: string; saves: string; external: boolean; }, index: number) => Promise<void>;
  refreshCollections: (enabled?: boolean) => Promise<{ ok: boolean; error: string; collections: number; failed?: undefined; } | { ok: boolean; collections: number; failed: number; error?: undefined; } | null>;
  refreshEmuDeck: () => Promise<void>;
  restoreSettingsFocus: (className: string) => void;
  retroarchSaveText: string;
  saveList: (key: ListKey, values: string[], focusClass: string) => void;
  saveLocations: SaveLocations | null;
  setCatalogUrl: Dispatch<SetStateAction<string>>;
  setDownloadRootText: Dispatch<SetStateAction<string>>;
  setInstallText: Dispatch<SetStateAction<string>>;
  setPluginUpdate: Dispatch<SetStateAction<PluginUpdateStatus | null>>;
  setRetroarchSaveText: Dispatch<SetStateAction<string>>;
  setSaveLocations: Dispatch<SetStateAction<SaveLocations | null>>;
  setSetting: (key: string, value: unknown, done: string, focusClass?: string) => void;
  setTab: Dispatch<SetStateAction<Tab>>;
  setUpdateConfirm: Dispatch<SetStateAction<boolean>>;
  systemName: (id?: string | null | undefined) => string;
  tab: Tab;
  updateConfig: () => Promise<void>;
};

export function SettingsTab({ ctx }: { ctx: SettingsContext }) {
  const { settingsBackRef, busy, catalogUrl, chooseFile, chooseFolder, config, configDirty, defaultLocations, downloadRootText, focusFirstAvailable, installText, layoutRef, loadOverview, onRefresh, onScan, openUpdateConfirm, overview, perform, pickInto, pluginUpdate, quickSetup, quickStorageSetup, refreshCollections, refreshEmuDeck, restoreSettingsFocus, retroarchSaveText, saveList, saveLocations, setCatalogUrl, setDownloadRootText, setInstallText, setPluginUpdate, setRetroarchSaveText, setSaveLocations, setSetting, setTab, setUpdateConfirm, systemName, tab, updateConfig } = ctx;
  const [settingsImport,setSettingsImport]=useState<SettingsImportPreview|null>(null);
  const [gamelistPreview,setGamelistPreview]=useState<GamelistImportPreview|null>(null);
  const [downloadCleanup,setDownloadCleanup]=useState<DownloadCleanupPreview|null>(null);
  const [backupCleanup,setBackupCleanup]=useState<BackupCleanupPreview|null>(null);
  const [rollbackArmed,setRollbackArmed]=useState(false);
  // Visual pass 21/11/2026: B on these four previews left ROMDeck for Steam's library
  // (the page's back handler did not know them); the two measures had no way to close.
  settingsBackRef.current=()=>{
    if(gamelistPreview){setGamelistPreview(null);focusFirstAvailable(['romdeck-gamelist-preview']);return true;}
    if(settingsImport){setSettingsImport(null);focusFirstAvailable(['romdeck-settings-import']);return true;}
    if(downloadCleanup){setDownloadCleanup(null);focusFirstAvailable(['romdeck-cleanup-measure']);return true;}
    if(backupCleanup){setBackupCleanup(null);focusFirstAvailable(['romdeck-backups-measure']);return true;}
    if(rollbackArmed){setRollbackArmed(false);focusFirstAvailable(['romdeck-rollback']);return true;}
    return false;
  };
  useEffect(()=>()=>{settingsBackRef.current=null;},[settingsBackRef]);
  return <><h2>{t('Configuration')}</h2>
          <div className="romdeck-settings"><div className="romdeck-actions"><Action className="romdeck-emudeck-refresh" disabled={busy} onClick={refreshEmuDeck}>{t('Actualiser la détection EmuDeck')}</Action>
            <Action onClick={()=>perform(()=>rpc.diagnose(), t('Archive de diagnostic créée dans le répertoire runtime ROMDeck'))}>{t('Générer un diagnostic')}</Action></div>
            <Focusable className="romdeck-system-filter romdeck-settings-jumps" flow-children="row" aria-label={t('Aller à une section des paramètres')}>
              {([['EmuDeck','EmuDeck'],['Stockages',t('Stockages')],['Dossiers',t('Dossiers')],['Saves',t('Sauvegardes')],['Analyse',t('Analyse')],['Store','Store'],['Steam','Steam'],['Avancé',t('Avancé')],['Espace',t('Espace disque')],['Mises à jour',t('Mises à jour')]] as const).map(([section,label])=><Action key={section} onClick={()=>{const heading=layoutRef.current?.ownerDocument.getElementById(`romdeck-settings-${section}`);heading?.scrollIntoView({block:'start'});const control=firstSectionControl(heading);if(control)focusControllerElement(control)}}>{label}</Action>)}
            </Focusable>
            <div className="romdeck-notice">{t('Tous les parcours standards sont utilisables à la manette. A ouvre les sélecteurs Decky ou le clavier virtuel Steam ; B revient à l’écran précédent sans enregistrer.')}</div>
            <h3 id="romdeck-settings-EmuDeck">{t('Installations EmuDeck détectées')}</h3>
            {overview?.emudeck.filter(item=>item.exists||item.bios_exists||item.tools_exists).map((item,index)=><div className="romdeck-job" key={`${item.source||'fallback'}:${item.base}`}>
              <strong>{item.source==='settings'?t('Configuration officielle EmuDeck'):t('Emplacement standard détecté')}</strong>
              <small>{item.base}</small>
              {item.version&&<small className="romdeck-emudeck-version">{item.version.tag?t('Version EmuDeck : {tag}',{ tag: item.version.tag }):item.version.branch?t('Version EmuDeck : branche {branch}, commit {commit}',{ branch: item.version.branch, commit: item.version.commit }):t('Version EmuDeck : commit {commit}',{ commit: item.version.commit })}</small>}
              {item.cloud_sync&&<small className="romdeck-emudeck-cloud-sync">{t('Synchronisation cloud d’EmuDeck active : elle se fait quand un jeu est lancé par EmuDeck (ES-DE, Steam ROM Manager). Les jeux lancés par ROMDeck sauvegardent dans les mêmes dossiers, mais ne déclenchent ni l’envoi ni la récupération : lancer un jeu par EmuDeck pour synchroniser, surtout avant de jouer sur une autre console.')}</small>}
              <small>ROMs {item.exists?t('disponibles'):t('absentes')} {t('· BIOS')} {item.bios_exists?t('disponibles'):t('absents')} {t('· outils')} {item.tools_exists?t('disponibles'):t('absents')}</small>
              <Action className={`romdeck-emudeck-use-${index}`} disabled={busy||!item.exists} onClick={()=>quickSetup(item,index)}>{t('Utiliser cette installation')}</Action>
            </div>)}
            {!overview?.emudeck.some(item=>item.exists||item.bios_exists||item.tools_exists)&&<div className="romdeck-empty">{t('Aucune installation EmuDeck détectée. ROMDeck lit sans exécuter le fichier officiel ~/.config/EmuDeck/settings.sh, puis vérifie les emplacements standards.')}</div>}
            <DriveCollections busy={busy} perform={(fn,success)=>perform(fn,success)} systemName={systemName} onImported={()=>void loadOverview()}/>
            <h3 id="romdeck-settings-Stockages">{t('Stockages prêts pour ROMDeck')}</h3>
            <DuplicateCopies systemName={systemName}/>
            {overview?.storage_candidates.map((item,index)=><div className="romdeck-job" key={item.roms}>
              <strong>{item.label}{item.disk?` · ${diskName(item.disk)}`:''}</strong><small>{item.base}</small>
              <small>{t('ROMs disponibles · BIOS')} {item.bios?t('disponibles'):t('non détectés')} {t('· sauvegardes')} {item.saves?t('disponibles'):t('non détectées')}</small>
              <Action className={`romdeck-storage-use-${index}`} disabled={busy} onClick={()=>quickStorageSetup(item,index)}>{t('Utiliser ce stockage')}</Action>
            </div>)}
            {!overview?.storage_candidates.length&&<div className="romdeck-empty">{t('Aucun dossier Emulation/roms existant n’a été détecté sur le stockage interne ou les volumes montés. ROMDeck ne crée rien automatiquement.')}</div>}
            <h3 id="romdeck-settings-Dossiers">{t('Dossiers et fournisseurs')}</h3>
            <ValueList label={t('Dossiers de ROMs')} className="romdeck-rom-roots" values={config?.rom_roots||[]} busy={busy}
              status={value=>overview?.roots.find(item=>item.path===value)?.available} validate={value=>value.startsWith('/')}
              onChange={values=>saveList('rom_roots',values,'romdeck-rom-roots-add')} onPick={()=>void pickInto('rom_roots',t('Dossier ROMs'),'romdeck-rom-roots-add')}
              inputLabel={t('Chemin absolu du dossier de ROMs')} addLabel={t('Ajouter un dossier de ROMs')}/>
            <Text label={t('Dossier d\'installation (Emulation/roms)')} value={installText} onChange={setInstallText}/>
            <Action className="romdeck-picker-install-root" disabled={busy} onClick={()=>chooseFolder(t('Destination d’installation'),installText,setInstallText)}>{t('Choisir la destination d’installation')}</Action>
            {overview?.install_root_configured&&<small className={overview.install_root_available?'romdeck-storage-ready':'romdeck-storage-offline'}>{overview.install_root_available?t('Destination d’installation disponible'):t('Destination d’installation hors ligne ou absente — installation et Store bloqués sans modifier les jeux existants')}</small>}
            <ValueList label={t('Dossiers BIOS/firmwares')} className="romdeck-bios-roots" values={config?.bios_roots||[]} busy={busy}
              status={value=>overview?.bios_roots.find(item=>item.path===value)?.available} validate={value=>value.startsWith('/')}
              firstNote={t('Destination des BIOS installés par ROMDeck')}
              onChange={values=>saveList('bios_roots',values,'romdeck-bios-roots-add')} onPick={()=>void pickInto('bios_roots',t('Dossier BIOS/firmwares'),'romdeck-bios-roots-add')}
              inputLabel={t('Chemin absolu du dossier BIOS/firmwares')} addLabel={t('Ajouter un dossier BIOS/firmwares')}/>
            <ValueList label={t('Racines des sauvegardes (association par jeu ensuite)')} className="romdeck-save-roots" values={config?.save_roots||[]} busy={busy}
              status={value=>overview?.save_roots.find(item=>item.path===value)?.available} validate={value=>value.startsWith('/')}
              onChange={values=>saveList('save_roots',values,'romdeck-save-roots-add')} onPick={()=>void pickInto('save_roots',t('Dossier de sauvegardes'),'romdeck-save-roots-add')}
              inputLabel={t('Chemin absolu du dossier de sauvegardes')} addLabel={t('Ajouter un dossier de sauvegardes')}/>
            <Text label={t('Dossier des téléchargements temporaires (vide = dossier de données ROMDeck)')} value={downloadRootText} onChange={setDownloadRootText}/>
            <Action className="romdeck-picker-download-root" disabled={busy} onClick={()=>chooseFolder(t('Dossier des téléchargements temporaires'),downloadRootText,setDownloadRootText)}>{t('Choisir le dossier des téléchargements')}</Action>
            <Toggle className="romdeck-keep-downloads" label={t('Conserver les téléchargements après installation')} description={config?.keep_downloads_after_install?t('Archives et fichiers extraits gardés dans le dossier des téléchargements'):t('Après installation, seul le jeu est conservé')}
              checked={!!config?.keep_downloads_after_install} disabled={busy} onChange={value=>setSetting('keep_downloads_after_install',value,value?t('Les téléchargements seront conservés après installation'):t('Après installation, seul le jeu est conservé'))}/>
            {defaultLocations&&<div className="romdeck-job"><strong>{defaultLocations.source==='emudeck'?t('Dossiers par défaut (EmuDeck détecté)'):t('Dossiers par défaut')}</strong>
              <small>{t('Jeux')} · {defaultLocations.install_root}</small><small>{t('BIOS')} · {defaultLocations.bios_roots[0]}</small><small>{t('Sauvegardes')} · {defaultLocations.save_roots[0]}</small><small>{t('Téléchargements temporaires')} · {defaultLocations.download_root}</small>
              <small>{t('Les dossiers par défaut passent en tête ; les dossiers déjà configurés restent dans les listes et les jeux installés ne sont pas déplacés.')}</small>
              <Action className="romdeck-use-default-locations" disabled={busy} onClick={()=>perform(async()=>{await rpc.useDefaultLocations();await loadOverview();return t('Dossiers par défaut appliqués');})}>{t('Utiliser les dossiers par défaut')}</Action>
            </div>}
            <Text label={t('GameSourceHub (origine HTTPS ou /api/rom-discovery/bootstrap)')} value={catalogUrl} onChange={setCatalogUrl}/>
            <Action className="romdeck-config-save" disabled={busy||!configDirty} onClick={updateConfig}>{configDirty?t('Enregistrer la destination, les téléchargements et GameSourceHub'):t('Destination, téléchargements et GameSourceHub enregistrés')}</Action>
            <ValueList label={t('Domaines HTTPS de téléchargement autorisés')} className="romdeck-domains" values={config?.safe_remote_domains||[]} busy={busy}
              validate={value=>/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(value)}
              onChange={values=>saveList('safe_remote_domains',values,'romdeck-domains-type')}
              inputLabel={t('Nom de domaine (exemple.org)')} addLabel={t('Saisir un domaine')}/>
            <small className="romdeck-muted">{t('Les liens résolus par GameSourceHub utilisent les domaines qu’il publie ; cette liste ne sert qu’aux liens directs. L’aperçu d’installation propose d’autoriser le domaine publié quand il manque.')}</small>
            <h3 id="romdeck-settings-Saves">{t('Sauvegardes des jeux')}</h3>
            {saveLocations&&(()=>{const target=saveLocations.suggested_root;const pending=[...(target&&!saveLocations.retroarch_save_root?['retroarch']:[]),...(saveLocations.configurable||[]).filter(item=>item.suggested&&!item.saves.startsWith(item.suggested)).map(item=>item.emulator)];
              // Audit O-04: one place for every emulator's saves, with a common « all in … ».
              return target&&pending.length>0&&<Action className="romdeck-saves-all" disabled={busy} onClick={()=>void perform(async()=>{
                const done:string[]=[];const failed:string[]=[];
                if(pending.includes('retroarch')){try{const value=await rpc.setRetroarchSaveRoot(target);setSaveLocations(value);setRetroarchSaveText(value.retroarch_save_root);done.push('RetroArch');}catch(e){failed.push(`RetroArch : ${errorText(e)}`);}}
                for(const item of saveLocations.configurable||[]){if(!pending.includes(item.emulator))continue;
                  try{const value=await rpc.setEmulatorSaveFolder(item.emulator,item.suggested);setSaveLocations(value);done.push(item.label);}catch(e){failed.push(`${item.label} : ${errorText(e)}`);}}
                if(failed.length)throw new Error(t('Sauvegardes déplacées : {a} · refusées : {b}',{ a: done.join(', ')||t('aucune'), b: failed.join(' ; ') }));
                return t('Sauvegardes de {a} dans {b}',{ a: done.join(', '), b: target });
              }).finally(()=>restoreSettingsFocus('romdeck-saves-all'))}>{t('Tout mettre dans {a} ({n} émulateurs)',{ a: target, n: pending.length })}</Action>;})()}
            {saveLocations&&<div className="romdeck-job"><strong>{t('Sauvegardes RetroArch')}</strong>
              <small>{saveLocations.retroarch_save_root?t('Jeux lancés par ROMDeck : {a}',{ a: saveLocations.retroarch_saves }):t('Emplacement de RetroArch (inchangé) : {a}',{ a: saveLocations.retroarch_saves })}</small>
              <small>{t('États de sauvegarde : {a}',{ a: saveLocations.retroarch_states })}</small>
              <small>{t('Changer de dossier copie les sauvegardes existantes, sans rien écraser ni supprimer. RetroArch ouvert hors de ROMDeck garde son propre réglage.')}</small>
              <Text label={t('Dossier des sauvegardes RetroArch (vide = réglage de RetroArch)')} value={retroarchSaveText} onChange={setRetroarchSaveText}/>
              <div className="romdeck-actions">
                <Action className="romdeck-picker-retroarch-saves" disabled={busy} onClick={()=>chooseFolder(t('Dossier des sauvegardes RetroArch'),retroarchSaveText,setRetroarchSaveText)}>{t('Choisir le dossier')}</Action>
                {!retroarchSaveText&&saveLocations.suggested_root&&<Action className="romdeck-retroarch-saves-suggested" disabled={busy} onClick={()=>setRetroarchSaveText(saveLocations.suggested_root)}>{t('Proposer {a}',{ a: saveLocations.suggested_root })}</Action>}
                <Action className="romdeck-retroarch-saves-apply" disabled={busy||retroarchSaveText.trim()===saveLocations.retroarch_save_root} onClick={()=>perform(async()=>{const result=await rpc.setRetroarchSaveRoot(retroarchSaveText.trim());setSaveLocations(result);setRetroarchSaveText(result.retroarch_save_root);return result.retroarch_save_root?t('Sauvegardes RetroArch dans {a} · {n} fichiers copiés',{ a: result.retroarch_saves, n: result.copied }):t('RetroArch garde son propre emplacement de sauvegarde');})}>{t('Appliquer l’emplacement des sauvegardes')}</Action>
              </div>
            </div>}
            {/* Console review, 12/12/2026, point 2: Decky Ludusavi listed ROMDeck's games, but Ludusavi knew none of their saves. */}
            {saveLocations&&<div className="romdeck-job romdeck-ludusavi"><strong>{t('Copies des sauvegardes par Ludusavi')}</strong>
              <small>{saveLocations.ludusavi?.state==='synced'?t('{n} jeux ROMDeck déclarés à Ludusavi, sous le nom de leur raccourci Steam.',{ n: saveLocations.ludusavi.games||0 })
                :saveLocations.ludusavi?.state==='no-ludusavi'?t('Ludusavi n’est pas configuré sur cette console : rien n’est déclaré.')
                :saveLocations.ludusavi?.state==='off'?t('Les jeux ROMDeck ne sont pas déclarés à Ludusavi.')
                :saveLocations.ludusavi?.state==='unsupported'?t('La configuration de Ludusavi a une forme que ROMDeck ne modifie pas : rien n’est déclaré.')
                :t('Déclaration à Ludusavi en attente.')}</small>
              {!!saveLocations.ludusavi?.over&&<small>{t('{n} jeu(x) non déclaré(s) : trop de fichiers ont changé pendant une partie.',{ n: saveLocations.ludusavi.over })}</small>}
              {!!saveLocations.ludusavi?.waiting&&<small>{t('{n} jeu(x) sans partie enregistrée : rien n’est déclaré pour eux avant leur première partie.',{ n: saveLocations.ludusavi.waiting })}</small>}
              <small>{t('ROMDeck ajoute ses jeux aux jeux personnalisés de Ludusavi, sans modifier ni retirer les vôtres, et retire les siens quand un jeu quitte Steam.')}</small>
              <div className="romdeck-actions"><Action className="romdeck-ludusavi-toggle" disabled={busy} onClick={()=>void perform(async()=>{
                const next=config?.ludusavi_saves===false;
                await rpc.set('ludusavi_saves',next);await loadOverview();
                return next?t('Sauvegardes déclarées à Ludusavi'):t('Sauvegardes non déclarées à Ludusavi');
              }).finally(()=>restoreSettingsFocus('romdeck-ludusavi-toggle'))}>{config?.ludusavi_saves===false?t('Sauvegardes non déclarées à Ludusavi'):t('Sauvegardes déclarées à Ludusavi')}</Action></div>
            </div>}
            {saveLocations?.configurable?.map(item=><div className="romdeck-job" key={item.emulator}><strong>{t('Sauvegardes {a}',{ a: item.label })}</strong>
              {(item.folders?.length?item.folders:[item.saves,item.states]).filter(Boolean).map(folder=><small key={folder}>{t('Dossier : {a}',{ a: folder })}</small>)}
              <small>{t('ROMDeck modifie seulement ces deux dossiers dans la configuration de l’émulateur (copie de sauvegarde conservée), copie les fichiers existants sans rien écraser et, pour un Flatpak, lui donne accès au dossier choisi (retiré au retour). L’émulateur doit être fermé.')}</small>
              <div className="romdeck-actions">
                {item.suggested&&!item.saves.startsWith(item.suggested)&&<Action className={`romdeck-emulator-saves-${item.emulator}`} disabled={busy} onClick={()=>perform(async()=>{const result=await rpc.setEmulatorSaveFolder(item.emulator,item.suggested);setSaveLocations(result);return t('{a} : sauvegardes dans {b} · {n} fichiers copiés',{ a: item.label, b: result.saves, n: result.copied });})}>{t('Utiliser {a}',{ a: item.suggested })}</Action>}
                {item.custom&&<Action className={`romdeck-emulator-saves-reset-${item.emulator}`} disabled={busy} onClick={()=>perform(async()=>{const result=await rpc.setEmulatorSaveFolder(item.emulator,'');setSaveLocations(result);return t('{a} : retour à ses propres dossiers · {n} fichiers copiés',{ a: item.label, n: result.copied });})}>{t('Revenir aux dossiers de l’émulateur')}</Action>}
              </div>
            </div>)}
            {!!saveLocations?.emulators?.length&&<div className="romdeck-job"><strong>{t('Sauvegardes des autres émulateurs')}</strong>
              <small>{t('Ces émulateurs gardent leurs sauvegardes dans leurs propres dossiers ; ROMDeck ne peut pas les déplacer proprement.')}</small>
              {saveLocations.emulators.map(item=><Fragment key={item.emulator}>{item.folders.map(folder=><small key={folder.path}>{item.label} · {folder.path} · {t('{n} fichiers',{ n: folder.files })} · {prettyBytes(folder.bytes)}</small>)}{item.reason&&<small>{t('Non réglable : {a}',{ a: item.reason })}</small>}</Fragment>)}
            </div>}
            <h3 id="romdeck-settings-Analyse">{t('Analyse locale')}</h3>
            <Action className="romdeck-library-verify" disabled={busy} onClick={()=>perform(async()=>{await rpc.verifyLibrary();setTab('Téléchargements');return t('Vérification de la bibliothèque lancée · suivez-la dans Téléchargements');})}>{t('Vérifier ma bibliothèque')}<br/><small>{t('Recalcule l’empreinte des jeux installés par ROMDeck ; rien n’est modifié')}</small></Action>
            {!gamelistPreview&&<Action className="romdeck-gamelist-preview" disabled={busy} onClick={()=>void perform(async()=>{
              const value=await rpc.gamelistImportPreview();setGamelistPreview(value);
              // Nothing to import: « Importer » is greyed out, the focus goes to « Annuler » (test machine, 20/11/2026).
              focusFirstAvailable(value.matched?['romdeck-gamelist-confirm','romdeck-gamelist-cancel']:['romdeck-gamelist-cancel']);
              return value.fileCount?t('{a} gamelist(s) EmulationStation trouvée(s)',{ a: value.fileCount }):t('Aucune gamelist EmulationStation trouvée (ES-DE, RetroDECK, EmulationStation ou dossiers de ROMs)');
            })}>{t('Importer les métadonnées EmulationStation')}<br/><small>{t('Titres, descriptions et jaquettes déjà récupérés par ES-DE ou RetroDECK ; les fichiers gamelist.xml ne sont pas modifiés')}</small></Action>}
            {gamelistPreview&&<div className="romdeck-notice romdeck-gamelist-panel">
              <p>{t('{a} gamelist(s), {b} jeu(x) décrit(s) : {c} correspondent à votre bibliothèque, dont {d} avec une jaquette.',{ a: gamelistPreview.fileCount, b: gamelistPreview.entries, c: gamelistPreview.matched, d: gamelistPreview.covers })}</p>
              {gamelistPreview.sample.map(item=><small key={item.file}>{item.file} → {item.title||t('sans titre')}</small>)}
              {gamelistPreview.errors.map(item=><small key={item.path}>{t('Illisible :')} {item.path} · {tx(item.error)}</small>)}
              <small>{t('Le titre et la jaquette importés ne remplacent jamais ceux du catalogue GameSourceHub.')}</small>
              <div className="romdeck-actions">
                <Action className="romdeck-gamelist-confirm romdeck-primary-action" disabled={busy||!gamelistPreview.matched} onClick={()=>void perform(async()=>{
                  const result=await rpc.gamelistImport(gamelistPreview.previewToken);setGamelistPreview(null);await loadOverview();
                  focusFirstAvailable(['romdeck-gamelist-preview']);
                  return t('{a} jeu(x) enrichi(s), {b} jaquette(s)',{ a: result.imported, b: result.covers });
                })}>{t('Importer')}</Action>
                {!!gamelistPreview.alreadyImported&&<Action className="romdeck-gamelist-forget" disabled={busy} onClick={()=>void perform(async()=>{
                  const result=await rpc.gamelistForget();setGamelistPreview(null);await loadOverview();
                  focusFirstAvailable(['romdeck-gamelist-preview']);
                  return t('{a} fiche(s) importée(s) retirée(s) · gamelists et images non touchées',{ a: result.removed });
                })}>{t('Retirer les données importées ({a})',{ a: gamelistPreview.alreadyImported })}</Action>}
                <Action className="romdeck-gamelist-cancel" disabled={busy} onClick={()=>{setGamelistPreview(null);focusFirstAvailable(['romdeck-gamelist-preview']);}}>{t('Annuler')}</Action>
              </div>
            </div>}{config?.rom_roots.map(root=>{const available=overview?.roots.find(item=>item.path===root)?.available!==false;return <div className="romdeck-job" key={root}><span>{root}</span><small>{available?t('Stockage disponible'):t('Stockage externe hors ligne ou dossier absent — rebranchez-le avant analyse')}</small><Action disabled={busy||!available} onClick={()=>onScan(root)}>{available?t('Scanner ce dossier'):t('Analyse indisponible')}</Action></div>})}
            <h3 id="romdeck-settings-Store">{t('Store ROM')}</h3><Action disabled={!config?.catalog_url||busy} onClick={onRefresh}>{t('Tester la connexion GameSourceHub')}</Action>
            <h3 id="romdeck-settings-Steam">{t('Intégration Steam')}</h3>
            <Toggle className="romdeck-steam-collections" label={t('Collections Steam par console')} description={t('Range les raccourcis gérés par ROMDeck dans « ROMDeck · <console> ». Vos collections ne sont pas touchées ; désactiver supprime seulement ces collections.')}
              checked={!!config?.steam_collections} disabled={busy} onChange={value=>void perform(async()=>{
                await rpc.set('steam_collections',value);await loadOverview();
                if(!value){const result=await removeRomdeckCollections();return t('{n} collection(s) ROMDeck retirée(s) · aucun jeu touché',{ n: result.removed });}
                const result=await refreshCollections(true);
                if(!result?.ok&&!result?.collections)throw new Error(t('Collections Steam indisponibles dans cette version de Steam'));
                return t('{n} collection(s) ROMDeck à jour',{ n: result?.collections||0 });
              }).finally(()=>restoreSettingsFocus('romdeck-steam-collections'))}/>
            <Toggle className="romdeck-steam-box-art" label={t('Jaquettes au format boîtier de console')} description={t('Dans Steam, seule la jaquette portrait d’un jeu ROMDeck porte le bandeau de sa console, en 600 × 900, sans rognage. Désactivé (par défaut) : l’illustration du jeu telle quelle. Le fond de page, la capsule horizontale et le logo n’ont jamais de bandeau ; une image absente est remplacée par une tuile au nom du jeu. Une image posée par un autre outil n’est jamais remplacée.')}
              checked={config?.steam_box_art===true} disabled={busy} onChange={value=>setSetting('steam_box_art',value,value?t('Jaquettes boîtier : appliquées en arrière-plan à toute la bibliothèque, quelques jeux à la fois, jamais pendant une partie'):t('Images d’origine : rétablies en arrière-plan sur toute la bibliothèque, jamais pendant une partie'),'romdeck-steam-box-art')}/>
            <Toggle className="romdeck-steam-menu" label={t('ROMDeck dans le menu Steam')} description={t('Ajoute « ROMDeck » sous Bibliothèque dans le menu du bouton Steam. Rien n’est ajouté si Steam a changé ce menu.')}
              checked={!!config?.steam_menu_entry} disabled={busy} onChange={value=>void perform(async()=>{
                await rpc.set('steam_menu_entry',value);setMainMenuEntry(value);await loadOverview();
                return value?t('Entrée ROMDeck ajoutée au menu Steam'):t('Entrée ROMDeck retirée du menu Steam');
              }).finally(()=>restoreSettingsFocus('romdeck-steam-menu'))}/>
            <Toggle className="romdeck-library-only" label={t('Bibliothèque seule')} description={t('Masque Découvrir : ROMDeck gère seulement vos jeux locaux. Les émulateurs et les BIOS restent installables depuis Systèmes.')}
              checked={!!config?.library_only} disabled={busy} onChange={value=>setSetting('library_only',value,value?t('Découvrir masqué'):t('Découvrir affiché'),'romdeck-library-only')}/>
            <Toggle className="romdeck-portable-emulators" label={t('Émulateurs portables officiels')} description={t('Installe les émulateurs depuis leurs versions portables officielles (vérifiées par empreinte, sans droits administrateur) plutôt que depuis Flathub. Sans Flatpak sur le système, ROMDeck les utilise de toute façon. Les émulateurs déjà installés ne sont pas touchés.')}
              checked={!!config?.portable_emulators} disabled={busy} onChange={value=>setSetting('portable_emulators',value,value?t('Émulateurs portables officiels en priorité'):t('Flathub en priorité, versions portables si Flatpak manque'),'romdeck-portable-emulators')}/>
            <Toggle className="romdeck-fallback-covers" label={t('Jaquettes libretro pour les jeux sans catalogue')} description={t('Affiche la jaquette publiée par thumbnails.libretro.com. Le jeu est reconnu à son contenu grâce aux listes No-Intro et Redump de libretro-database, téléchargées une fois par console, et la boîte européenne est choisie, sinon l’américaine. Le nom des jeux concernés est alors envoyé à ce serveur.')}
              checked={!!config?.fallback_covers} disabled={busy} onChange={value=>setSetting('fallback_covers',value,value?t('Jaquettes libretro activées'):t('Jaquettes libretro désactivées'),'romdeck-fallback-covers')}/>
            <NetworkName config={config} busy={busy} perform={perform} loadOverview={loadOverview} restoreFocus={restoreSettingsFocus}/>
            <NintendoButtons config={config} busy={busy} perform={perform} loadOverview={loadOverview} restoreFocus={restoreSettingsFocus}
              emudeck={!!overview?.emudeck.some(item=>item.exists)}/>
            <h3 id="romdeck-settings-Avancé">{t('Paramètres avancés')}</h3>
            <RommSettings busy={busy} perform={(fn,success)=>perform(fn,success)}/>
            <DebridSettings busy={busy} perform={(fn,success)=>perform(fn,success)}/>
            <Choice label={t('Actualisation du catalogue GameSourceHub')} className="romdeck-advanced-refresh" value={config?.catalog_refresh_seconds} busy={busy}
              options={[[900,t('15 min')],[3600,t('1 h')],[21600,t('6 h')],[86400,t('24 h')]]} onChange={value=>setSetting('catalog_refresh_seconds',value,t('Actualisation du catalogue réglée'),'romdeck-advanced-refresh')}/>
            <Choice label={t('Taille du cache des images')} className="romdeck-advanced-artwork" value={config?.artwork_cache_max_mb} busy={busy}
              options={[[256,t('256 Mo')],[512,t('512 Mo')],[1024,t('1 Go')],[2048,t('2 Go')]]} onChange={value=>setSetting('artwork_cache_max_mb',value,t('Cache des images réglé · les images les plus anciennes sont retirées au-delà'),'romdeck-advanced-artwork')}/>
            <Choice label={t('Empreinte SHA-256 complète à l’analyse jusqu’à')} className="romdeck-advanced-hash" value={config?.scan_hash_limit_mb} busy={busy}
              options={[[16,t('16 Mo')],[64,t('64 Mo')],[256,t('256 Mo')],[1024,t('1 Go')]]} onChange={value=>setSetting('scan_hash_limit_mb',value,t('Limite d’empreinte réglée · prise en compte à la prochaine analyse'),'romdeck-advanced-hash')}/>
            <small className="romdeck-muted">{t('Au-delà de la limite, l’analyse calcule une identité partielle (taille, premier et dernier Mio) : plus rapide, suffisante pour retrouver un fichier déplacé.')}</small>
            <h3 id="romdeck-settings-Espace">{t('Espace disque · téléchargements conservés')}</h3>
            <p className="romdeck-muted">{t('ROMDeck garde chaque téléchargement après l’import (archives, fichiers extraits, reprises). Le nettoyage ne touche ni la bibliothèque, ni les BIOS, ni les sauvegardes.')}</p>
            <div className="romdeck-actions">
              <Action className="romdeck-cleanup-measure" disabled={busy} onClick={()=>perform(async()=>{const value=await rpc.downloadCleanupPreview(false);setDownloadCleanup(value);return t('Téléchargements mesurés');})}>{t('Mesurer les téléchargements conservés')}</Action>
            </div>
            {downloadCleanup&&<Toggle className="romdeck-cleanup-unfinished" label={t('Inclure les téléchargements inachevés')} description={t('Une reprise repartirait alors de zéro')} checked={downloadCleanup.include_unfinished} disabled={busy}
              onChange={value=>void perform(async()=>{const next=await rpc.downloadCleanupPreview(value);setDownloadCleanup(next);return next.include_unfinished?t('Téléchargements inachevés inclus'):t('Téléchargements inachevés exclus');})}/>}
            {downloadCleanup&&<div className="romdeck-job">
              <strong>{t('{a} conservés au total',{ a: prettyBytes(downloadCleanup.total_bytes) })}</strong>
              {([['imported',t('Déjà importés (supprimables sans perte)')],['resumable',t('Inachevés (une reprise repartirait de zéro)')],['unknown',t('Sans tâche connue')],['active',t('En cours (jamais touchés)')],['protected',t('Contiennent un jeu ou un BIOS (jamais touchés)')]] as const).map(([state,label])=>{const entry=downloadCleanup.summary[state];return entry?<small key={state}>{label} · {entry.count} · {prettyBytes(entry.bytes)}</small>:null;})}
              {!!downloadCleanup.shared_bytes&&<small>{t('{a} de ces téléchargements sont aussi les fichiers de jeux installés : les supprimer ne libère pas cette place.',{ a: prettyBytes(downloadCleanup.shared_bytes) })}</small>}
              {downloadCleanup.largest.slice(0,6).map((item,index)=><small key={`${item.label}:${index}`}>{item.label||t('Dossier sans fichier nommé')} · {prettyBytes(item.bytes)}</small>)}
              <Action className="romdeck-cleanup-confirm" disabled={busy||!downloadCleanup.preview_token} onClick={()=>perform(async()=>{const result=await rpc.cleanDownloads(downloadCleanup.preview_token,downloadCleanup.include_unfinished);setDownloadCleanup(await rpc.downloadCleanupPreview(downloadCleanup.include_unfinished));return result.skipped.length?t('{a} libérés · {n} dossiers ignorés (en cours d’utilisation)',{ a: prettyBytes(result.freed_bytes), n: result.skipped.length }):t('{a} libérés',{ a: prettyBytes(result.freed_bytes) });})}>{downloadCleanup.preview_token?t('Supprimer {n} téléchargements · {a}',{ n: downloadCleanup.removable_count, a: prettyBytes(downloadCleanup.removable_bytes) }):t('Rien à supprimer')}</Action>
            </div>}
            <h3 id="romdeck-settings-Sauvegardes">{t('Espace disque · copies de sécurité ROMDeck')}</h3>
            <p className="romdeck-muted">{t('ROMDeck garde une copie de sa base à chaque mise à niveau et l’ancienne version d’un jeu mis à jour. Rien n’est supprimé sans votre confirmation ; les sauvegardes de parties et les réglages d’émulateurs ne sont que comptés.')}</p>
            <div className="romdeck-actions">
              <Action className="romdeck-backups-measure" disabled={busy} onClick={()=>perform(async()=>{const value=await rpc.backupCleanupPreview(false);setBackupCleanup(value);return t('Copies de sécurité mesurées');})}>{t('Mesurer les copies de sécurité')}</Action>
            </div>
            {backupCleanup&&backupCleanup.summary.some(entry=>entry.kind==='game')&&<Toggle className="romdeck-backups-games" label={t('Inclure les anciennes versions des jeux')} description={t('Copies gardées lors d’une mise à jour de jeu')} checked={backupCleanup.include_games} disabled={busy}
              onChange={value=>void perform(async()=>{const next=await rpc.backupCleanupPreview(value);setBackupCleanup(next);return next.include_games?t('Anciennes versions de jeux incluses'):t('Anciennes versions de jeux exclues');})}/>}
            {backupCleanup&&<div className="romdeck-job">
              <strong>{t('{a} de copies au total',{ a: prettyBytes(backupCleanup.total_bytes) })}</strong>
              {backupCleanup.summary.map(entry=>{const labels:Record<string,string>={
                'schema:removable':t('Anciennes copies de la base (supprimables)'),'schema:kept':t('Copies récentes de la base (gardées)'),
                'game:optional':t('Anciennes versions de jeux mis à jour'),'game:protected':t('Anciennes versions liées à une mise à jour inachevée (jamais touchées)'),
                'saves:listed':t('Instantanés de sauvegardes de parties (jamais touchés ici)'),'controllers:listed':t('Copies des réglages manettes (jamais touchées ici)')};
                return <small key={`${entry.kind}:${entry.state}`}>{labels[`${entry.kind}:${entry.state}`]||entry.kind} · {entry.count} · {prettyBytes(entry.bytes)}</small>;})}
              {backupCleanup.include_games&&backupCleanup.games.slice(0,6).map((item,index)=><small key={`${item.label}:${index}`}>{item.label} · {prettyBytes(item.bytes)}</small>)}
              <Action className="romdeck-backups-confirm" disabled={busy||!backupCleanup.preview_token} onClick={()=>perform(async()=>{const result=await rpc.cleanBackups(backupCleanup.preview_token,backupCleanup.include_games);setBackupCleanup(await rpc.backupCleanupPreview(backupCleanup.include_games));return t('{a} libérés',{ a: prettyBytes(result.freed_bytes) });})}>{backupCleanup.preview_token?t('Supprimer {n} copies · {a}',{ n: backupCleanup.removable_count, a: prettyBytes(backupCleanup.removable_bytes) }):t('Rien à supprimer')}</Action>
            </div>}
            <h3 id="romdeck-settings-Transfert">{t('Exporter ou importer les réglages')}</h3>
            <p className="romdeck-muted">{t('Un fichier avec les dossiers, les options et le profil d’émulateur de chaque console, pour réinstaller une console ou passer à une autre machine. Les jeux, sauvegardes et BIOS n’en font pas partie.')}</p>
            <div className="romdeck-actions">
              <Action className="romdeck-settings-export" disabled={busy} onClick={()=>void perform(async()=>{const result=await rpc.exportSettings();lastSettingsExport=result.path;return t('Réglages exportés : {path}',{ path: result.path });}).finally(()=>restoreSettingsFocus('romdeck-settings-export'))}>{t('Exporter les réglages')}</Action>
              <Action className="romdeck-settings-import" disabled={busy} onClick={()=>void chooseFile(t('Fichier de réglages ROMDeck'),lastSettingsExport,path=>{void perform(async()=>{const value=await rpc.previewSettingsImport(path);setSettingsImport(value);return t('Aperçu prêt · confirmez l’import');});})}>{t('Importer des réglages…')}</Action>
            </div>
            {settingsImport&&<div className="romdeck-job romdeck-settings-import-preview">
              <strong>{settingsImport.path}</strong>
              {settingsImport.settings.filter(row=>row.state!=='unchanged').map(row=><small key={row.key}>{row.state==='apply'?'':t('Non repris · ')}{row.key}{row.reason?' · '+tx(row.reason):''}</small>)}
              {settingsImport.profiles.map(row=><small key={row.system}>{row.state==='apply'?'':t('Non repris · ')}{t('Profil {a}',{ a: systemName(row.system) })}{row.reason?' · '+tx(row.reason):''}</small>)}
              <div className="romdeck-actions">
                <Action className="romdeck-primary-action romdeck-settings-import-confirm" disabled={busy||![...settingsImport.settings,...settingsImport.profiles].some(row=>row.state==='apply')} onClick={()=>void perform(async()=>{
                  const result=await rpc.importSettings(settingsImport.path,settingsImport.token);setSettingsImport(null);await loadOverview();
                  return t('{a} réglage(s) et {b} profil(s) importés',{ a: result.settings, b: result.profiles });}).finally(()=>restoreSettingsFocus('romdeck-settings-import'))}>{t('Confirmer l’import')}</Action>
                <Action disabled={busy} onClick={()=>{setSettingsImport(null);focusFirstAvailable(['romdeck-settings-import']);}}>{t('Annuler')}</Action>
              </div>
            </div>}
            <h3 id="romdeck-settings-Mises à jour">{t('Mise à jour de ROMDeck')}</h3>
            <p className="romdeck-muted">{t('Version')} {pluginUpdate?.current||'—'} {t('· dépôt')} {pluginUpdate?.repo||'GaetRekt/ROMDeck'}{pluginUpdate?.latest?t(' · disponible {version}',{ version: pluginUpdate.latest }):''}</p>
            {pluginUpdate?.last_error&&<div className="romdeck-error">{pluginUpdate.last_error}</div>}
            <Toggle className="romdeck-update-auto" label={t('Vérifier automatiquement (toutes les 6 h)')} description={t('Une notification par nouvelle version, jamais pendant un jeu. L’installation reste à confirmer ici, puis par Decky Loader.')}
              checked={config?.plugin_update_auto_check!==false} disabled={busy} onChange={value=>setSetting('plugin_update_auto_check',value,value?t('Vérification automatique activée'):t('Vérification automatique désactivée'),'romdeck-update-auto')}/>
            <EmulatorUpdatesPanel config={config} busy={busy} perform={perform} loadOverview={loadOverview} restoreFocus={restoreSettingsFocus}/>
            <Action okLabel={t('Mettre à jour')} className="romdeck-emulators-check" disabled={busy} onClick={()=>perform(async()=>{const found=await rpc.emulatorUpdatesCheck();
              if(!found.rows.length)return t('Aucun émulateur mis à jour par ROMDeck sur cette console');
              const lines=found.rows.map(row=>`${row.label} ${row.installed_version||''}${row.latest_version&&row.latest_version!==row.installed_version?` → ${row.latest_version}`:''} · ${tx(row.reason)||t('mise à jour prête')}`);
              if(!found.available)return t('Émulateurs : {list}',{ list: lines.join(' ; ') });
              const started=await rpc.emulatorsUpdateAll(false);
              return t('{n} émulateur(s) en cours de mise à jour · {list}',{ n: started.count, list: lines.join(' ; ') });})}>{t('Mettre à jour les émulateurs maintenant')}</Action>
            <div className="romdeck-actions"><Action disabled={busy} onClick={()=>perform(async()=>{setUpdateConfirm(false);const value=await rpc.updateCheck();setPluginUpdate(value);return value.update_available?t('Mise à jour {a} disponible · vérifiez puis confirmez', { a: value.latest }):t('ROMDeck est à jour');})}>{t('Vérifier les mises à jour')}</Action>
              <Action disabled={busy||!pluginUpdate?.update_available||!pluginUpdate.latest||!pluginUpdate.confirmation_token} onClick={openUpdateConfirm}>{t('Préparer l’installation')} {pluginUpdate?.latest||''}</Action>
              {/* Visual pass 21/11/2026: one press replaced the installed version at once,
                  while an update asks for confirmation. The first press now only asks. */}
              {!rollbackArmed&&<Action className="romdeck-rollback" disabled={busy||!pluginUpdate?.can_rollback} onClick={()=>{setRollbackArmed(true);focusFirstAvailable(['romdeck-rollback-cancel']);}}>{t('Restaurer la version précédente')}</Action>}
              {rollbackArmed&&<Action className="romdeck-rollback-confirm" disabled={busy||!pluginUpdate?.can_rollback} onClick={()=>perform(async()=>{setRollbackArmed(false);const result=await rpc.updateRollback();setPluginUpdate(await rpc.updateStatus());return result.restart_required?t('Version précédente restaurée · recharger Decky Loader'):t('Version précédente restaurée');})}>{t('Confirmer le retour à la version précédente')}</Action>}
              {rollbackArmed&&<Action className="romdeck-rollback-cancel" disabled={busy} onClick={()=>{setRollbackArmed(false);focusFirstAvailable(['romdeck-rollback']);}}>{t('Annuler')}</Action>}</div>
            {pluginUpdate?.update_available&&<div className="romdeck-job"><strong>{pluginUpdate.release_title||pluginUpdate.latest}</strong>
              <small>{t('Archive officielle :')} {pluginUpdate.asset_name||t('Decky ZIP')} · {prettyBytes(pluginUpdate.asset_size)} {t('· SHA-256 obligatoire avant permutation')}</small>
              {pluginUpdate.release_summary&&<small>{pluginUpdate.release_summary}</small>}
            </div>}
            <p className="romdeck-muted">{t('Aucune suppression automatique ; aucune mise à jour provenant d\'une autre source n\'est appliquée silencieusement.')}</p>
          </div>
        </>;
}
