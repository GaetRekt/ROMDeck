import { ButtonItem, Focusable, TextField, ToggleField, Navigation } from '@decky/ui';
import { FileSelectionType, openFilePicker } from '@decky/api';
import { EmulatorSettingsBlock } from './emulatorSettings';
import { KytyBlock } from './kytyBlock';
import { AutopilotPanel } from './autopilotPanel';
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { rpc, BiosRow, DiscSet, SystemAssetType, MissingRomSearch, DecklinkInviteReadiness, CatalogEntry, Config, ControllerPlan, CoreComponent, CoreComponentPreview, EmulatorInstallPreview, EmulatorUpdatePreview, GameEmulatorOptions, GameSaves, GameVersionCompatibility, Job, Overview, PluginUpdateStatus, Readiness, Rom, Release, SaveRestorePreview, SteamPreview, StoreAcquisitionPreview, StoreDetail, StoreFacet, StoreInstallPreview, StoreStatus, StoreSupplementPage, StoreSupplementPreview, SystemAsset, SystemAssetImportPreview, SystemAssetInstallPreview, SystemInfo, SystemRetroarchOptions, UninstallPreview, DownloadCleanupPreview, BackupCleanupPreview, DefaultLocations, SaveLocations, SettingsImportPreview } from './rpc';
import { Action } from './uiControls';
import { createOrRepairSteamShortcut, exactExternalShortcut, linkExternalSteamShortcut, removeManagedSteamShortcut, runSteamShortcut, syncMissingSteamArtwork } from './steamBridge';
import { BUTTON_LB, BUTTON_LT, BUTTON_RB, BUTTON_RT, BUTTON_Y, focusControllerElement, focusTimeout, pressControl, rememberControllerFocus, restoreControllerFocus, useControllerNavigation, useControllerShortcuts, firstFocusTarget } from './controllerNavigation';
import { bindSteamHeaderClearance } from './steamHeaderClearance';
import { removeRomdeckCollections, syncRomdeckCollections } from './steamCollections';
import { setMainMenuEntry } from './steamMainMenuEntry';
import { cardVariantHints, formatReleaseDate } from './storeCards';
import { language as uiLanguage, observeBackendText, t, tx } from './i18n';
import { errorText, jobDetailLabel, jobErrorSummary, jobIndeterminate, jobKindLabel, jobStatusLine, relativeAge } from './jobLabels';
import styles from './styles.css';
import { copyProviderDiagnostic, BIOS_CHOICES_PER_PAGE, SYSTEM_ASSET_PAGE, LIBRARY_PAGE_SIZE, LETTERS, STORE_DETAIL_CACHE_MS, STORE_DETAIL_CACHE_SIZE, Tab, TABS, Text, MultiText, FilterRow, Toggle, ValueList, Choice, VitaFirmwareBlock, Ps3FirmwareBlock, DetailGroup, STORE_FILTERS_KEY, StoredStoreFilters, storedStoreFilters, decklinkInstalled, DETAIL_GROUPS_KEY, storedDetailGroups, hideBrokenCover, prettyBytes, storePreviewControlClass, supplementControlClass, systemAssetSourceLabel, coverHue, CoverFallback, VersionCompatibilityPanel, controllerCount, controllerNames, activeSteamControllerIndex, controllerOrder, controllerMaximum, controllerTopology, ControllerArtwork, CONTROLLER_FACES, controllerFaceOrder, cycleControllerFace, firstSectionControl, optionalReasonLabel, assetDateKindLabel, assetDatePrecisionLabel, assetDateMeaningLabel, ASSET_CODE_LABELS, assetCodeLabel, BIOS_GROUP_LABELS, biosGroupLabel } from './pageParts';
import type { Dispatch, SetStateAction, RefObject } from 'react';

/** Systems and emulators tab (audit R-17, 19/11/2026), moved out of page.tsx unchanged.
 *  The page still owns the state; the context type is generated from the page by the
 *  TypeScript checker, so a missing name fails the typecheck instead of the console. */
export type SystemsContext = {
  busy: boolean;
  cancelInlinePreview: (clear: () => void) => void;
  chooseFile: (label: string, current: string, apply: (value: string) => void) => Promise<void>;
  closeSystemDetail: () => void;
  config: Config | null;
  currentSystemInfo: SystemInfo | undefined;
  emulatorArgs: string;
  emulatorInstallPlan: EmulatorInstallPreview | null;
  emulatorText: string;
  emulatorUpdatePlan: EmulatorUpdatePreview | null;
  loadOverview: () => Promise<void>;
  loadSystemAssetPage: (offset: number) => void;
  perform: (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;
  rememberInlinePreviewFocus: (className: string) => void;
  restoreSystemActionFocus: (className: string) => void;
  setEmulatorArgs: Dispatch<SetStateAction<string>>;
  setEmulatorInstallPlan: Dispatch<SetStateAction<EmulatorInstallPreview | null>>;
  setEmulatorText: Dispatch<SetStateAction<string>>;
  setEmulatorUpdatePlan: Dispatch<SetStateAction<EmulatorUpdatePreview | null>>;
  setSystem: Dispatch<SetStateAction<string>>;
  setSystemAssetImportPlans: Dispatch<SetStateAction<Record<string, SystemAssetImportPreview>>>;
  setSystemAssetMine: Dispatch<SetStateAction<boolean>>;
  setSystemAssetPage: Dispatch<SetStateAction<{ kind: SystemAssetType; offset: number; total: number; } | null>>;
  setSystemAssetPlans: Dispatch<SetStateAction<Record<string, SystemAssetInstallPreview>>>;
  setSystemAssets: Dispatch<SetStateAction<SystemAsset[]>>;
  setSystemQuery: Dispatch<SetStateAction<string>>;
  setSystemReturnId: Dispatch<SetStateAction<string>>;
  setSystemView: Dispatch<SetStateAction<"all" | "games" | "configured">>;
  setTab: Dispatch<SetStateAction<Tab>>;
  system: string;
  systemAssetImportPlans: Record<string, SystemAssetImportPreview>;
  systemAssetMine: boolean;
  systemAssetPage: { kind: SystemAssetType; offset: number; total: number; } | null;
  systemAssetPlans: Record<string, SystemAssetInstallPreview>;
  systemAssets: SystemAsset[];
  systemCounts: { games: number; configured: number; };
  systemDetailRef: RefObject<HTMLDivElement>;
  systemQuery: string;
  systemResults: SystemInfo[];
  systemUsesRetroarch: boolean;
  systemView: "all" | "games" | "configured";
  systems: SystemInfo[];
};

export function SystemsTab({ ctx }: { ctx: SystemsContext }) {
  const { busy, cancelInlinePreview, chooseFile, closeSystemDetail, config, currentSystemInfo, emulatorArgs, emulatorInstallPlan, emulatorText, emulatorUpdatePlan, loadOverview, loadSystemAssetPage, perform, rememberInlinePreviewFocus, restoreSystemActionFocus, setEmulatorArgs, setEmulatorInstallPlan, setEmulatorText, setEmulatorUpdatePlan, setSystem, setSystemAssetImportPlans, setSystemAssetMine, setSystemAssetPage, setSystemAssetPlans, setSystemAssets, setSystemQuery, setSystemReturnId, setSystemView, setTab, system, systemAssetImportPlans, systemAssetMine, systemAssetPage, systemAssetPlans, systemAssets, systemCounts, systemDetailRef, systemQuery, systemResults, systemUsesRetroarch, systemView, systems } = ctx;
  // State that only this part uses (audit R-17, step 2).
  const [commandOpen,setCommandOpen]=useState(false);
  const [biosCheck,setBiosCheck]=useState<{system:string;rows:BiosRow[]}|null>(null);
  const [coreComponentPlans,setCoreComponentPlans]=useState<Record<string,CoreComponentPreview>>({});
  const [coreComponents,setCoreComponents]=useState<CoreComponent[]>([]);
  const [systemAssetImportPath,setSystemAssetImportPath]=useState('');
  const [systemRetroarch,setSystemRetroarch]=useState<SystemRetroarchOptions|null>(null);
  const [vitaFirmware,setVitaFirmware]=useState<Awaited<ReturnType<typeof rpc.vita3kFirmware>>|null>(null);
  const [ps3Firmware,setPs3Firmware]=useState<Awaited<ReturnType<typeof rpc.rpcs3Firmware>>|null>(null);
  // Lot 8 (test machine, 19/11/2026): the GameSourceHub core list of the Mega Drive stayed on the
  // Super Nintendo page. What belongs to one console is cleared when another opens.
  useEffect(()=>{setCoreComponents([]);setCoreComponentPlans({});setSystemRetroarch(null);setBiosCheck(null);setVitaFirmware(null);setPs3Firmware(null);setSystemAssetImportPath('');},[system]);
  return <><h2>{t('Systèmes et émulateurs')}</h2><p className="romdeck-muted">{t('Les commandes d’émulateur sont configurées explicitement. Aucun émulateur non libre n’est fourni.')}</p>
          {!system&&<AutopilotPanel busy={busy} perform={perform} openDownloads={()=>setTab('Téléchargements')} openSystem={(id)=>{setSystemReturnId(id);setSystem(id);setEmulatorInstallPlan(null);setEmulatorUpdatePlan(null);}}/>}
          {!system&&<KytyBlock busy={busy}/>}
          {!system&&<div className="romdeck-system-browser"><div className="romdeck-filter-toolbar"><div><strong>{t('Choisir une plateforme')}</strong><span>{t('{a} système(s) affiché(s) sur {b}', { a: systemResults.length, b: systems.length })}</span></div></div><Text label={t('Rechercher une console ou un émulateur')} value={systemQuery} onChange={setSystemQuery}/>
            <Focusable className="romdeck-actions romdeck-system-views" flow-children="row">
              <Action className={systemView==='all'?'romdeck-active':''} onClick={()=>setSystemView('all')} selected={systemView==='all'}>{t('Toutes ({n})', { n: systems.length })}</Action>
              <Action className={systemView==='games'?'romdeck-active':''} onClick={()=>setSystemView('games')} selected={systemView==='games'}>{t('Avec des jeux ({n})', { n: systemCounts.games })}</Action>
              <Action className={systemView==='configured'?'romdeck-active':''} onClick={()=>setSystemView('configured')} selected={systemView==='configured'}>{t('Profil configuré ({n})', { n: systemCounts.configured })}</Action>
            </Focusable></div>}
          {/* Lot 4: not mounted while a console is open (same invisible-focus trap as the results). */}
          {!system&&<div className="romdeck-grid">{systemResults.map(s=><div id={`romdeck-system-${s.id}`} className={`romdeck-system${s.configured?' romdeck-system-ready':''}`} key={s.id}><b>{s.name}</b>
            {s.detection&&<span className={`romdeck-system-detection romdeck-detection-${s.detection.state}`}>{tx(s.detection.label)}</span>}
            <span className="romdeck-system-state">{s.configured?t('Profil personnalisé'):t('Émulateur automatique')}{s.game_count?' · '+t(s.game_count>1?'{n} jeux':'{n} jeu',{ n: s.game_count }):''}</span><small>{s.emulators.join(' · ')}</small>
            <Action ariaLabel={s.configured?t('Modifier le profil · {a}',{ a: s.name }):t('Configurer · {a}',{ a: s.name })} onClick={()=>{setSystemReturnId(s.id);setSystem(s.id);setEmulatorText(s.profile?.executable||'');setEmulatorArgs((s.profile?.args||[]).join('\n'));setSystemAssets([]);setSystemAssetPage(null);setSystemAssetPlans({});setSystemAssetImportPlans({});setSystemAssetImportPath('');setEmulatorInstallPlan(null);setEmulatorUpdatePlan(null);setSystemRetroarch(null)}}>{s.configured?t('Modifier le profil'):t('Configurer')}</Action></div>)}</div>}
          {!system&&systemResults.length===0&&<div className="romdeck-empty">{t('Aucun système ni émulateur ne correspond à cette recherche.')}</div>}
          {system && <div className="romdeck-detail romdeck-system-detail" ref={systemDetailRef}><Action onClick={closeSystemDetail}>{t('Retour aux systèmes')}</Action><h3>{t('Configurer :')} {systems.find(item=>item.id===system)?.name||system}</h3>
            {/* Review (24/11/2026, ①): the emulator's settings came after the launch command, seventeen
                focus stops down, past one-press « Effacer » buttons. They come first; the command is folded under « avancé ». */}
            <EmulatorSettingsBlock system={system} busy={busy} perform={perform}/>
            <p className="romdeck-muted romdeck-system-profile">{currentSystemInfo?.profile?.executable?t('Profil actuel : {profile}',{ profile: [currentSystemInfo.profile.executable,...currentSystemInfo.profile.args].join(' ') }):t('Aucun profil enregistré pour cette console.')}</p>
            <Action className="romdeck-launch-command-toggle" onClick={()=>setCommandOpen(value=>!value)}>{commandOpen?t('Masquer la commande de lancement'):t('Commande de lancement (avancé)')}</Action>
            {commandOpen&&<><Text label={t('Exécutable de l\'émulateur (chemin ou nom)')} value={emulatorText} onChange={setEmulatorText}/>
            <Action className="romdeck-picker-emulator" disabled={busy} onClick={()=>chooseFile(t('Exécutable'),emulatorText,setEmulatorText)}>{t('Parcourir les exécutables')}</Action>
            <MultiText label={t('Arguments (un par ligne ; {rom} = chemin du jeu)')} addLabel={t('Ajouter un argument')} value={emulatorArgs} onChange={setEmulatorArgs}/></>}
            {commandOpen&&(()=>{const args=emulatorArgs.split('\n').map(x=>x.trim()).filter(Boolean);const saved=currentSystemInfo?.profile;
              // Audit U-09: the button that saves the profile sits with the profile, enabled only after a change.
              const changed=emulatorText.trim()!==(saved?.executable||'')||args.join('\n')!==(saved?.args||[]).join('\n');
              return <Action className="romdeck-system-profile-save" disabled={!emulatorText.trim()||!changed||busy} onClick={()=>void perform(async()=>{await rpc.chooseEmulator(system,emulatorText.trim(),args);await loadOverview();return t('Profil enregistré');}).finally(()=>restoreSystemActionFocus('romdeck-system-profile-save'))}>{changed?t('Enregistrer le profil'):t('Profil enregistré')}</Action>;})()}
            <Action disabled={busy} onClick={()=>perform(async()=>{
              const result=await rpc.autoEmulator(system);
              if(result.status==='needs_manual'&&result.candidates?.includes('retroarch'))setSystemRetroarch(await rpc.systemRetroarchCores(system));
              // The saved profile shows at once (test console, 22/11/2026: the page said no profile until reopened).
              if(result.status==='configured'||result.status==='already_configured'){
                await loadOverview();
                const fresh=(await rpc.systems().catch(()=>[] as any[])).find((item:any)=>item.id===system);
                if(fresh?.profile){setEmulatorText(fresh.profile.executable||'');setEmulatorArgs((fresh.profile.args||[]).join('\n'));}
              }
              return result.status==='configured'?t('Profil {a} configuré automatiquement', { a: result.adapter }):
                result.status==='already_configured'?t('Profil {a} déjà configuré', { a: result.adapter }):(result.reason||t('Configuration manuelle requise'));
            })}>{t('Détecter et configurer automatiquement')}</Action>
            {system==='psvita'&&<VitaFirmwareBlock status={vitaFirmware} busy={busy} onLoad={()=>rpc.vita3kFirmware().then(setVitaFirmware).catch(()=>setVitaFirmware(null))}
              onInstall={()=>perform(async()=>{await rpc.installVita3kFirmware();setTab('Téléchargements');return t('Installation du firmware PS Vita lancée');})}/>}
            {system==='ps3'&&<Ps3FirmwareBlock status={ps3Firmware} busy={busy} onLoad={()=>rpc.rpcs3Firmware().then(setPs3Firmware).catch(()=>setPs3Firmware(null))}
              onInstall={()=>perform(async()=>{await rpc.installRpcs3Firmware();setTab('Téléchargements');return t('Installation du firmware PS3 lancée');})}/>}
            {systemUsesRetroarch&&<Action className="romdeck-system-retroarch-cores" disabled={busy} onClick={()=>perform(async()=>{const value=await rpc.systemRetroarchCores(system);setSystemRetroarch(value);return value.coreOptions.length?t('{n} core(s) RetroArch compatible(s)',{ n: value.coreOptions.length }):t('Aucun core RetroArch compatible installé');})}>{t('Choisir un core RetroArch')}</Action>}
            {systemRetroarch&&<div className="romdeck-controller"><h4>{t('Core RetroArch du système')}</h4>
              {!systemRetroarch.retroarchInstalled&&<small>{t('RetroArch n’est pas installé.')}</small>}
              {systemRetroarch.coreOptions.map(core=><Action className={`romdeck-system-core-${core.id}`} key={core.id} disabled={busy||core.selected} onClick={()=>perform(async()=>{const value=await rpc.chooseSystemRetroarchCore(system,core.id);setSystemRetroarch(value);return t('Core {a} sélectionné pour {b}', { a: core.label, b: system });})} selected={core.selected}>{core.label} · {core.filename}</Action>)}
              {!systemRetroarch.coreOptions.length&&<small>{t('Aucun core compatible vérifié dans les dossiers RetroArch/EmuDeck reconnus.')}</small>}
              <h4>{t('Rendu de l’image')}</h4>
              <Focusable className="romdeck-render-choices" flow-children="row">
                {([['',t('Par défaut')],['sharp',t('Net')],['smooth',t('Lissé')],['crt',t('CRT')]] as const).map(([profile,label])=>
                  <Action key={profile||'default'} className={`romdeck-render-${profile||'default'}`} disabled={busy||(profile==='crt'&&!systemRetroarch.crtAvailable)}
                    onClick={()=>perform(async()=>{const value=await rpc.setSystemRender(system,profile);setSystemRetroarch(value);return t('Rendu {a} appliqué aux prochains lancements RetroArch de cette console',{ a: label });})} selected={(systemRetroarch.render||'')===profile}>
                    {label}</Action>)}
              </Focusable>
              <small>{t('Appliqué par ROMDeck à chaque lancement RetroArch de cette console ; votre configuration RetroArch n’est pas modifiée. « Par défaut » rend la main à RetroArch.')}</small>
              {!systemRetroarch.crtAvailable&&<small>{t('CRT indisponible : aucun préréglage crt-easymode trouvé pour le pilote vidéo de RetroArch.')}</small>}
            </div>}
            {systemUsesRetroarch&&!config?.catalog_url&&<small className="romdeck-muted">{t('Sans catalogue, installez un core depuis RetroArch : menu principal › Charger un core › Télécharger un core. ROMDeck le détecte ensuite.')}</small>}
            {systemUsesRetroarch&&<Action okLabel={t('Installer')} className="romdeck-core-components" disabled={busy||!config?.catalog_url} onClick={()=>perform(async()=>{const value=await rpc.coreComponents(system);setCoreComponents(value.items);setCoreComponentPlans({});return value.error||t('{n} core(s) GameSourceHub compatible(s)',{ n: value.items.length });})}>{t('Installer un core vérifié depuis GameSourceHub')}</Action>}
            {coreComponents.map(core=><div className="romdeck-job" key={core.id}><strong>{core.name}</strong>
              <small>{core.core_id} · {core.version||t('version non déclarée')} · {core.license||t('licence non déclarée')} · {prettyBytes(core.archive_size)} {t('· payload/ELF')} {core.payload_verified&&core.elf_verified?t('vérifiés'):t('non vérifiés')} {t('· runtime')} {core.runtime_verified?t('certifié'):t('à tester avec un jeu')}</small>
              {core.installed?<small>{t('Déjà installé et détecté.')}</small>:<Action className={`romdeck-core-preview-${core.core_id}`} disabled={busy} onClick={()=>{const className=`romdeck-core-preview-${core.core_id}`;rememberInlinePreviewFocus(className);void perform(async()=>{const value=await rpc.coreComponentPreview(core.id,system);setCoreComponentPlans({[core.id]:value});return value.allowed?t('Archive et destination vérifiées · confirmation requise'):value.blockers.join(' · ');}).finally(()=>restoreSystemActionFocus(className));}}>{t('Vérifier l’installation du core')}</Action>}
              {coreComponentPlans[core.id]&&<div className={coreComponentPlans[core.id].allowed?'romdeck-msg':'romdeck-error'}>{coreComponentPlans[core.id].allowed?t('{a} · {b} extrait · aucun écrasement · test avec un jeu requis', { a: coreComponentPlans[core.id].filename, b: prettyBytes(coreComponentPlans[core.id].file_size) }):coreComponentPlans[core.id].blockers.join(' · ')}</div>}
              {coreComponentPlans[core.id]?.provider_diagnostic&&<><small>{t('Diagnostic fournisseur · opération')} <code>{coreComponentPlans[core.id].provider_diagnostic!.operation_id}</code> {t('· trace')} <code>{coreComponentPlans[core.id].provider_diagnostic!.trace_id||t('indisponible')}</code>.</small><Action disabled={busy} onClick={()=>perform(()=>copyProviderDiagnostic(coreComponentPlans[core.id].provider_diagnostic!))}>{t('Copier le diagnostic fournisseur')}</Action></>}
              {coreComponentPlans[core.id]?.allowed&&<Action disabled={busy} onClick={()=>perform(async()=>{await rpc.coreComponentInstall(core.id,system,coreComponentPlans[core.id].preview_token);setCoreComponentPlans({});setTab('Téléchargements');return t('Installation du core ajoutée à la file');})}>{t('Confirmer le téléchargement et l’installation')}</Action>}
              {coreComponentPlans[core.id]&&<Action disabled={busy} onClick={()=>cancelInlinePreview(()=>setCoreComponentPlans({}))}>{t('Annuler l’installation du core')}</Action>}
            </div>)}
            <Action className="romdeck-emulator-install-check" disabled={busy} onClick={()=>{rememberInlinePreviewFocus('romdeck-emulator-install-check');void perform(async()=>{
              const plan=await rpc.emulatorInstallPreview(system);setEmulatorInstallPlan(plan);
              return plan.allowed?t('{a} peut être installé depuis {b}. Confirmation requise.', { a: plan.adapter, b: plan.source }):plan.blockers.join(' · ');
            }).finally(()=>restoreSystemActionFocus('romdeck-emulator-install-check'));}}>{t('Préparer l’installation automatique')}</Action>
            {emulatorInstallPlan&&<div className={emulatorInstallPlan.allowed?'romdeck-msg':'romdeck-error'}>
              {emulatorInstallPlan.allowed
                ? `${emulatorInstallPlan.repair?t('Réparation : la copie ROMDeck endommagée est mise de côté puis réinstallée · '):''}${emulatorInstallPlan.adapter} · ${emulatorInstallPlan.app_id} · ${emulatorInstallPlan.source}${emulatorInstallPlan.version?` · ${emulatorInstallPlan.version}`:''}${emulatorInstallPlan.variant?` · ${emulatorInstallPlan.variant}`:''}${emulatorInstallPlan.remote_required&&emulatorInstallPlan.source==='Flathub'?t(' · la source officielle Flathub sera ajoutée'):''}${emulatorInstallPlan.space_warning?` · ${tx(emulatorInstallPlan.space_warning)}`:''}`
                : emulatorInstallPlan.blockers.join(' · ')}
            </div>}
            {emulatorInstallPlan&&emulatorInstallPlan.choices.map(choice=><Action key={choice.adapter} disabled={busy||choice.already_detected||emulatorInstallPlan.allowed&&emulatorInstallPlan.adapter===choice.adapter} onClick={()=>perform(async()=>{
              const plan=await rpc.emulatorInstallPreview(system,choice.adapter);setEmulatorInstallPlan(plan);
              return plan.allowed?t('{a} peut être installé depuis {b}. Confirmation requise.', { a: plan.adapter, b: plan.source }):plan.blockers.join(' · ');
            // test console 30/11 (Lichii): the focus stayed on « Préparer lichii » while « Confirmer l'installation » appeared below.
            }).finally(()=>restoreSystemActionFocus('romdeck-emulator-install-confirm'))}>{choice.already_detected?t('Déjà présent · '):''}{t('Préparer')} {choice.adapter} · {choice.source||choice.backend||t('source vérifiée')}{choice.version?` ${choice.version}`:''}</Action>)}
            {emulatorInstallPlan?.choices.some(choice=>choice.already_detected)&&<small className="romdeck-install-detected-note">{t('« Déjà présent » : sur cette console, rien à installer ; « Détecter et configurer automatiquement » l’utilise.')}</small>}
            {emulatorInstallPlan?.allowed&&<Action className="romdeck-emulator-install-confirm" disabled={busy} onClick={()=>perform(async()=>{
              await rpc.emulatorInstall(system,emulatorInstallPlan.preview_token);setEmulatorInstallPlan(null);setTab('Téléchargements');
              return t('Installation de {a} ajoutée à la file', { a: emulatorInstallPlan.adapter });
            })}>{emulatorInstallPlan.source==='Flathub'?t('Confirmer l’installation depuis Flathub'):t('Confirmer l’installation depuis {a}', { a: emulatorInstallPlan.source })}</Action>}
            {emulatorInstallPlan&&<Action disabled={busy} onClick={()=>cancelInlinePreview(()=>setEmulatorInstallPlan(null))}>{t('Annuler la préparation de l’installation')}</Action>}
            <Action className="romdeck-emulator-update-check" disabled={busy} onClick={()=>{rememberInlinePreviewFocus('romdeck-emulator-update-check');void perform(async()=>{const plan=await rpc.emulatorUpdatePreview(system);setEmulatorUpdatePlan(plan);return plan.allowed?t('{a} peut être mis à jour · confirmation requise', { a: plan.adapter }):plan.blockers.join(' · ');}).finally(()=>restoreSystemActionFocus('romdeck-emulator-update-check'));}}>{t('Vérifier les mises à jour de l’émulateur')}</Action>
            {emulatorUpdatePlan&&<div className={emulatorUpdatePlan.allowed?'romdeck-msg':'romdeck-notice'}>
              {emulatorUpdatePlan.allowed
                ? t('{a} {b} · commit installé {c}… → Flathub {d}…', { a: emulatorUpdatePlan.adapter, b: emulatorUpdatePlan.installed_version||'', c: emulatorUpdatePlan.installed_commit?.slice(0,12), d: emulatorUpdatePlan.latest_commit?.slice(0,12) })
                : emulatorUpdatePlan.blockers.join(' · ')}
            </div>}
            {emulatorUpdatePlan?.allowed&&<Action disabled={busy} onClick={()=>perform(async()=>{await rpc.emulatorUpdate(system,emulatorUpdatePlan.preview_token);setEmulatorUpdatePlan(null);setTab('Téléchargements');return t('Mise à jour de {a} ajoutée à la file', { a: emulatorUpdatePlan.adapter });})}>{t('Confirmer la mise à jour depuis Flathub')}</Action>}
            {emulatorUpdatePlan&&<Action disabled={busy} onClick={()=>cancelInlinePreview(()=>setEmulatorUpdatePlan(null))}>{t('Annuler la vérification de mise à jour')}</Action>}
            <Action className="romdeck-bios-check" disabled={busy} onClick={()=>perform(async()=>{const rows=await rpc.bios(system);setBiosCheck({system,rows});
              return !rows.length?t('Aucun BIOS connu pour cette console')
                :rows.some(row=>row.one_suffices)?t('{a} BIOS trouvé(s) parmi {b} possibles · un seul suffit',{ a: rows.filter(row=>row.found).length, b: rows.length })
                :t('{a} / {b} BIOS attendus trouvés',{ a: rows.filter(row=>row.found).length, b: rows.length });})}>{t('Vérifier les BIOS locaux')}</Action>
            {biosCheck?.system===system&&biosCheck.rows.length>0&&<div className="romdeck-job romdeck-bios-check-result">
              {biosCheck.rows.map(row=><small key={row.filename}>{row.filename} · {row.found?t('présent'):t('absent')}{row.other_name?' · '+t('reconnu sous un autre nom : {a}',{ a: row.other_name }):''}{row.collected_from?' · '+t('copié depuis {a}',{ a: row.collected_from }):''}{row.optional?' · '+t('facultatif'):''}{!row.found&&row.md5?' · MD5 '+row.md5:''}{row.needed&&row.game_count?' · '+t('attendu par {n} jeu(x) : {a}',{ n: row.game_count, a: (row.games||[]).join(', ') }):''}{row.note?' · '+tx(row.note):''}</small>)}
            </div>}
            <Toggle className="romdeck-system-assets-mine" label={t('Seulement pour mon émulateur')} description={t('Masque les fichiers que l’émulateur choisi n’utilise pas')} checked={systemAssetMine} disabled={busy}
              onChange={value=>{setSystemAssetMine(value);setSystemAssets([]);setSystemAssetPage(null);setSystemAssetPlans({});setSystemAssetImportPlans({});}}/>
            <div className="romdeck-actions">
              <Action className="romdeck-system-assets-bios" disabled={!config?.catalog_url||busy} onClick={()=>{void perform(async()=>{const page=await rpc.systemAssets(system,'bios',SYSTEM_ASSET_PAGE,0,systemAssetMine);setSystemAssets(page.items);setSystemAssetPage({kind:'bios',offset:0,total:page.total||page.items.length});setSystemAssetPlans({});setSystemAssetImportPlans({});return page.error||page.notice||t('{a} référence(s) BIOS', { a: page.total });}).finally(()=>restoreSystemActionFocus('romdeck-system-assets-bios'));}}>{t('Références BIOS')}</Action>
              <Action className="romdeck-system-assets-firmware" disabled={!config?.catalog_url||busy} onClick={()=>{void perform(async()=>{const page=await rpc.systemAssets(system,'firmware',SYSTEM_ASSET_PAGE,0,systemAssetMine);setSystemAssets(page.items);setSystemAssetPage({kind:'firmware',offset:0,total:page.total||page.items.length});setSystemAssetPlans({});setSystemAssetImportPlans({});return page.error||page.notice||t('{a} référence(s) firmware', { a: page.total });}).finally(()=>restoreSystemActionFocus('romdeck-system-assets-firmware'));}}>{t('Références firmware')}</Action>
              <Action className="romdeck-system-assets-utility" disabled={!config?.catalog_url||busy} onClick={()=>{void perform(async()=>{const page=await rpc.systemAssets(system,'utility',SYSTEM_ASSET_PAGE,0,systemAssetMine);setSystemAssets(page.items);setSystemAssetPage({kind:'utility',offset:0,total:page.total||page.items.length});setSystemAssetPlans({});setSystemAssetImportPlans({});return page.error||page.notice||t('{a} référence(s) utilitaire', { a: page.total });}).finally(()=>restoreSystemActionFocus('romdeck-system-assets-utility'));}}>{t('Références utilitaires')}</Action>
              <Action className="romdeck-system-assets-decryption_keys" disabled={!config?.catalog_url||busy} onClick={()=>{void perform(async()=>{const page=await rpc.systemAssets(system,'decryption_keys',SYSTEM_ASSET_PAGE,0,systemAssetMine);setSystemAssets(page.items);setSystemAssetPage({kind:'decryption_keys',offset:0,total:page.total||page.items.length});setSystemAssetPlans({});setSystemAssetImportPlans({});return page.error||page.notice||t('{a} référence(s) de clés', { a: page.total });}).finally(()=>restoreSystemActionFocus('romdeck-system-assets-decryption_keys'));}}>{t('Références clés')}</Action>
              <Action className="romdeck-system-assets-support_files" disabled={!config?.catalog_url||busy} onClick={()=>{void perform(async()=>{const page=await rpc.systemAssets(system,'support_files',SYSTEM_ASSET_PAGE,0,systemAssetMine);setSystemAssets(page.items);setSystemAssetPage({kind:'support_files',offset:0,total:page.total||page.items.length});setSystemAssetPlans({});setSystemAssetImportPlans({});return page.error||page.notice||t('{a} fichier(s) de support', { a: page.total });}).finally(()=>restoreSystemActionFocus('romdeck-system-assets-support_files'));}}>{t('Fichiers de support')}</Action>
            </div>
            {!!systemAssets.length&&<><Text label={t('Fichier utilisateur à importer (Downloads, Documents, support amovible ou dossier configuré)')} value={systemAssetImportPath} onChange={value=>{setSystemAssetImportPath(value);setSystemAssetImportPlans({})}}/>
              <Action className="romdeck-picker-system-asset" disabled={busy} onClick={()=>chooseFile(t('Fichier BIOS/firmware'),systemAssetImportPath,value=>{setSystemAssetImportPath(value);setSystemAssetImportPlans({})})}>{t('Choisir le fichier à la manette')}</Action></>}
            {systemAssetPage&&systemAssetPage.total>SYSTEM_ASSET_PAGE&&<div className="romdeck-actions romdeck-system-asset-pages">
              <Action disabled={busy||systemAssetPage.offset===0} onClick={()=>loadSystemAssetPage(Math.max(0,systemAssetPage.offset-SYSTEM_ASSET_PAGE))}>{t('Références précédentes')}</Action>
              <span className="romdeck-facet-page">{t('Références')} {systemAssetPage.offset+1}–{Math.min(systemAssetPage.offset+SYSTEM_ASSET_PAGE,systemAssetPage.total)} / {systemAssetPage.total}</span>
              <Action disabled={busy||systemAssetPage.offset+SYSTEM_ASSET_PAGE>=systemAssetPage.total} onClick={()=>loadSystemAssetPage(systemAssetPage.offset+SYSTEM_ASSET_PAGE)}>{t('Références suivantes')}</Action>
            </div>}
            {systemAssets.map(asset=><div className="romdeck-job" key={asset.id}><strong>{asset.title}</strong><small>{asset.content_label||asset.content_type} · {asset.emulator||t('émulateur non déclaré')} · {systemAssetSourceLabel(asset.source_id)} · {asset.regions.join(', ')||t('région non déclarée')} {t('· octets')} {asset.content_verified?t('déjà certifiés'):t('à vérifier localement')} {t('· parcours')} {asset.install_supported?t('déjà certifié'):t('préparation client requise')}</small>
              {!!asset.asset_version?.label&&<small>{t('Version du fichier :')} {asset.asset_version.label}{asset.asset_version.console_model?t(' · modèle {a}', { a: asset.asset_version.console_model }):''}{asset.asset_version.region?t(' · région {a}', { a: asset.asset_version.region }):''}{asset.asset_version.romver?` · ROMVER ${asset.asset_version.romver}`:''}{asset.asset_version.conflict?t(' · déclarations en conflit'):''} · {asset.asset_version.payload_verified?t('relue dans le payload'):t('déclaration source à confirmer localement')}</small>}
              {!!asset.profiled_version&&<small>{t('Version de l’émulateur inspecté par la source :')} {asset.profiled_version} {t('(distincte de la version BIOS/firmware)')}</small>}
              {Object.entries(asset.asset_dates||{}).map(([kind,date])=><small key={kind}>{t('{a} : {b}',{ a: assetDateKindLabel(kind), b: date.value })}{assetDatePrecisionLabel(date.precision)} · {assetDateMeaningLabel(date.meaning)} · {date.payload_verified?t('confirmée dans le payload'):t('métadonnée source')}</small>)}
              {(asset.acquisition||asset.redistribution)&&<small>{t('Acquisition :')} {assetCodeLabel(asset.acquisition,t('non déclarée'))} {t('· redistribution :')} {assetCodeLabel(asset.redistribution,t('non établie'))}{asset.candidate_count?' · '+t('{n} candidat(s) documentaire(s)',{ n: asset.candidate_count }):''}</small>}
              {asset.expected_path&&<small>{t('Nom/chemin logique attendu :')} {asset.expected_path} ({assetCodeLabel(asset.expected_path_base,t('base émulateur'))})</small>}
              {!!asset.file_hashes?.length&&<small>{t('Empreintes déclarées :')} {asset.file_hashes.map(hash=>`${hash.algorithm}:${hash.value}${hash.verified?t(' vérifiée'):t(' non certifiée')}`).join(' · ')}</small>}
              {/* GSH 0.1.314: userSummary is a short French summary; note stays the technical text. */}
              {!!asset.user_summary&&uiLanguage()==='fr'&&<small className="romdeck-asset-summary">{asset.user_summary}</small>}
              {asset.note&&(()=>{const noteLang=asset.note_language||(/[àâçéèêëîïôûùü’]/i.test(asset.note)?'fr':'en');
                return <small className="romdeck-provider-note" lang={noteLang}>{t('{a} : {b}',{ a: t('Note du fournisseur')+(noteLang===uiLanguage()?'':noteLang==='en'?t(' (anglais)'):t(' (français)')), b: asset.note })}</small>;})()}
              <Action className={`romdeck-system-asset-preview-${asset.id.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`} disabled={busy} onClick={()=>{const className=`romdeck-system-asset-preview-${asset.id.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`;rememberInlinePreviewFocus(className);void perform(async()=>{const plan=await rpc.systemAssetPreview(asset.id,asset.system,asset.content_type,asset.emulator||'');setSystemAssetPlans({[asset.id]:plan});return plan.allowed?t('Installation RetroBIOS vérifiée · confirmer ci-dessous'):plan.blockers.join(' · ');}).finally(()=>restoreSystemActionFocus(className));}}>{t('Vérifier l’installation automatique')}</Action>
              {systemAssetPlans[asset.id]&&<div className={systemAssetPlans[asset.id].allowed?'romdeck-msg':'romdeck-error'}>
                {systemAssetPlans[asset.id].allowed?t('{a} · {b} · SHA-256 attendu, vérifié après téléchargement · destination {c}', { a: systemAssetPlans[asset.id].filename, b: prettyBytes(systemAssetPlans[asset.id].size), c: systemAssetPlans[asset.id].target }):systemAssetPlans[asset.id].blockers.join(' · ')}
              </div>}
              {systemAssetPlans[asset.id]?.authorization_allowed&&<small>{t('Autorisé par GameSourceHub ; vérification, import local et validation runtime restent requis.')}</small>}
              {systemAssetPlans[asset.id]?.provider_diagnostic&&<><small>{t('Diagnostic fournisseur · opération')} <code>{systemAssetPlans[asset.id].provider_diagnostic!.operation_id}</code> {t('· trace')} <code>{systemAssetPlans[asset.id].provider_diagnostic!.trace_id||t('indisponible')}</code>.</small><Action disabled={busy} onClick={()=>perform(()=>copyProviderDiagnostic(systemAssetPlans[asset.id].provider_diagnostic!))}>{t('Copier le diagnostic fournisseur')}</Action></>}
              {!!(systemAssetPlans[asset.id]?.preparation as any)?.action&&<div className="romdeck-notice">
                <small>{t('Plan GameSourceHub :')} {(systemAssetPlans[asset.id].preparation as any).action} {t('· exécution')} {(systemAssetPlans[asset.id].preparation as any).execution_owner||'client'} {t('· readiness calculée localement.')}</small>
                {!!(systemAssetPlans[asset.id].preparation as any).import_contract?.protocol&&<small>{t('Import :')} {(systemAssetPlans[asset.id].preparation as any).import_contract.protocol} · {(systemAssetPlans[asset.id].preparation as any).import_contract.status}{(systemAssetPlans[asset.id].preparation as any).import_contract.client_adapter_required?t(' · adaptateur ROMDeck requis'):''}{(systemAssetPlans[asset.id].preparation as any).import_contract.client_runtime_validation_required?t(' · validation dans l’émulateur requise'):''}</small>}
                {!!(systemAssetPlans[asset.id].preparation as any).import_contract?.firmware_requires_keys_first&&<small>{t('Les clés compatibles avec cette génération doivent être importées avant le firmware.')}</small>}
              </div>}
              {systemAssetPlans[asset.id]?.allowed&&<Action disabled={busy} onClick={()=>perform(async()=>{await rpc.systemAssetInstall(asset.id,systemAssetPlans[asset.id].preview_token,asset.system,asset.content_type,asset.emulator||'');setSystemAssetPlans(current=>{const next={...current};delete next[asset.id];return next;});setTab('Téléchargements');return t('Installation RetroBIOS ajoutée à la file');})}>{t('Confirmer le téléchargement et l’installation')}</Action>}
              {systemAssetPlans[asset.id]&&<Action disabled={busy} onClick={()=>cancelInlinePreview(()=>setSystemAssetPlans({}))}>{t('Annuler la vérification automatique')}</Action>}
              <Action className={`romdeck-system-asset-import-${asset.id.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`} disabled={busy||!systemAssetImportPath} onClick={()=>{const className=`romdeck-system-asset-import-${asset.id.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`;rememberInlinePreviewFocus(className);void perform(async()=>{const plan=await rpc.systemAssetImportPreview(asset.id,asset.system,asset.content_type,systemAssetImportPath);setSystemAssetImportPlans({[asset.id]:plan});return plan.allowed?t('Import utilisateur vérifié · confirmer ci-dessous'):plan.blockers.join(' · ');}).finally(()=>restoreSystemActionFocus(className));}}>{t('Vérifier mon fichier et sa destination')}</Action>
              {systemAssetImportPlans[asset.id]&&<div className={systemAssetImportPlans[asset.id].allowed?'romdeck-msg':'romdeck-error'}>
                {systemAssetImportPlans[asset.id].allowed?`${prettyBytes(systemAssetImportPlans[asset.id].source_size)} · ${systemAssetImportPlans[asset.id].verification_state==='structurally_valid_user_dump'?t('structure privée validée'):t('empreinte reconnue')} · ${t('destination {a}',{ a: systemAssetImportPlans[asset.id].target })} · ${systemAssetImportPlans[asset.id].adapter?t('adaptateur {a} · ',{ a: systemAssetImportPlans[asset.id].adapter }):''}${systemAssetImportPlans[asset.id].verified?t('compatibilité certifiée'):t('compatibilité fournisseur non certifiée · validation runtime encore requise')}`:systemAssetImportPlans[asset.id].blockers.join(' · ')}
              </div>}
              {systemAssetImportPlans[asset.id]?.allowed&&<Action disabled={busy} onClick={()=>perform(async()=>{const plan=systemAssetImportPlans[asset.id];await rpc.systemAssetImport(asset.id,asset.system,asset.content_type,systemAssetImportPath,plan.preview_token);setSystemAssetImportPlans(current=>{const next={...current};delete next[asset.id];return next;});setTab('Téléchargements');return t('Import BIOS/firmware ajouté à la file');})}>{t('Confirmer la copie vérifiée')}</Action>}
              {systemAssetImportPlans[asset.id]&&<Action disabled={busy} onClick={()=>cancelInlinePreview(()=>setSystemAssetImportPlans({}))}>{t('Annuler la vérification du fichier')}</Action>}
            </div>)}
            {!!systemAssets.length&&<p className="romdeck-muted">{t('ROMDeck télécharge uniquement depuis un manifeste revu intégré ou si GameSourceHub certifie licence, redistribution, SHA-256, taille, compatibilité émulateur et destination. Pour un dump utilisateur autorisé, ROMDeck exige une empreinte connue, copie atomiquement sans écraser et distingue compatibilité certifiée ou non certifiée.')}</p>}
          </div>}
  </>;
}
