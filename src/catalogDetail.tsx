import { ButtonItem, Focusable, TextField, ToggleField, Navigation } from '@decky/ui';
import { FileSelectionType, openFilePicker } from '@decky/api';
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { rpc, DiscSet, SystemAssetType, MissingRomSearch, DecklinkInviteReadiness, CatalogEntry, Config, ControllerPlan, CoreComponent, CoreComponentPreview, EmulatorInstallPreview, EmulatorUpdatePreview, GameEmulatorOptions, GameSaves, GameVersionCompatibility, Job, Overview, PluginUpdateStatus, Readiness, Rom, Release, SaveRestorePreview, SteamPreview, StoreAcquisitionPreview, StoreDetail, StoreFacet, StoreInstallPreview, StoreStatus, StoreSupplementPage, StoreSupplementPreview, SystemAsset, SystemAssetImportPreview, SystemAssetInstallPreview, SystemInfo, SystemRetroarchOptions, UninstallPreview, DownloadCleanupPreview, BackupCleanupPreview, DefaultLocations, SaveLocations, SettingsImportPreview, FriendVersion } from './rpc';
import { Action } from './uiControls';
import { discNumber, readableTitle } from './romTitle';
import { isRevisionTag, kindLabels } from './gameKinds';
import { catalogTechnical, groupedReasons, releasesHeading, releasesKnown, sourcesToTry, variantButtonLabels } from './sheetLines';
import { acquisitionFallback, candidateLabel, FALLBACK_MAX_ATTEMPTS } from './acquisitionFallback';

/** A dump's button on the sheet: « Disque 2 » first for a game on several discs, then its other tags. */
/** The heading of the dumps: « Jeu sur 2 disques » when every dump is a disc of the game, else « 3 versions de ce jeu ». */
function variantsHeading(variants: { title: string; raw_title?: string }[], title: string): string {
  const numbers = variants.map((variant) => discNumber(variant.raw_title || variant.title) || discNumber(variant.title));
  const discs = new Set(numbers);
  if (numbers.every(Boolean) && discs.size >= 2) return t('Jeu sur {n} disques · {title}', { n: discs.size, title: readableTitle(title) });
  return tn(variants.length, '{n} version de ce jeu', '{n} versions de ce jeu');
}
import { createOrRepairSteamShortcut, exactExternalShortcut, linkExternalSteamShortcut, removeManagedSteamShortcut, runSteamShortcut, syncMissingSteamArtwork } from './steamBridge';
import { BUTTON_LB, BUTTON_LT, BUTTON_RB, BUTTON_RT, BUTTON_Y, focusControllerElement, focusTimeout, pressControl, rememberControllerFocus, restoreControllerFocus, useControllerNavigation, useControllerShortcuts, firstFocusTarget } from './controllerNavigation';
import { bindSteamHeaderClearance } from './steamHeaderClearance';
import { removeRomdeckCollections, syncRomdeckCollections } from './steamCollections';
import { setMainMenuEntry } from './steamMainMenuEntry';
import { cardVariantHints, coverBackdrop, formatReleaseDate, sourceName } from './storeCards';
import { language as uiLanguage, observeBackendText, t, tn, tx } from './i18n';
import { errorText, jobDetailLabel, jobErrorSummary, jobIndeterminate, jobKindLabel, jobStatusLine, relativeAge } from './jobLabels';
import styles from './styles.css';
import { copyProviderDiagnostic, BIOS_CHOICES_PER_PAGE, SYSTEM_ASSET_PAGE, LIBRARY_PAGE_SIZE, LETTERS, STORE_DETAIL_CACHE_MS, STORE_DETAIL_CACHE_SIZE, Tab, TABS, Text, MultiText, FilterRow, Toggle, ValueList, Choice, VitaFirmwareBlock, DetailGroup, STORE_FILTERS_KEY, StoredStoreFilters, storedStoreFilters, decklinkInstalled, DETAIL_GROUPS_KEY, storedDetailGroups, hideBrokenCover, prettyBytes, storePreviewControlClass, supplementControlClass, systemAssetSourceLabel, coverHue, CoverFallback, VersionCompatibilityPanel, controllerCount, controllerNames, activeSteamControllerIndex, controllerOrder, controllerMaximum, controllerTopology, ControllerArtwork, CONTROLLER_FACES, controllerFaceOrder, cycleControllerFace, firstSectionControl, optionalReasonLabel, assetDateKindLabel, assetDatePrecisionLabel, assetDateMeaningLabel, ASSET_CODE_LABELS, assetCodeLabel, BIOS_GROUP_LABELS, biosGroupLabel } from './pageParts';
import type { Dispatch, SetStateAction, RefObject, MutableRefObject } from 'react';
import type { SteamCandidate } from './steamBridge';

/** Discover game page (audit R-17, 19/11/2026), moved out of page.tsx unchanged. The page still owns the
 *  state; the context type is generated from the page by the TypeScript checker. */
export type CatalogDetailContext = {
  busy: boolean;
  chooseCatalog: (game: CatalogEntry, index: number) => void;
  cancelInlinePreview: (clear: () => void) => void;
  closeGameDetail: () => void;
  config: Config | null;
  focusFirstAvailable: (classes: string[]) => void;
  gameDetailRef: RefObject<HTMLDivElement>;
  loadOverview: () => Promise<void>;
  openScreenshot: (url: string, index: number) => void;
  pageStoreFacet: (next: number, targetClass: string, setter: (value: number) => void) => void;
  perform: (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;
  releases: Release[];
  rememberInlinePreviewFocus: (className: string) => void;
  restoreStorePreviewFocus: (releaseId: string) => void;
  restoreSupplementFocus: (releaseId: string, supplementId?: string) => void;
  selectedCatalog: CatalogEntry | null;
  selectedReleaseSources: Record<string, string>;
  setMessage: Dispatch<SetStateAction<string>>;
  setSelectedReleaseSources: Dispatch<SetStateAction<Record<string, string>>>;
  setStoreAcquisitionPlans: Dispatch<SetStateAction<Record<string, StoreAcquisitionPreview>>>;
  setStoreInstallPlans: Dispatch<SetStateAction<Record<string, StoreInstallPreview>>>;
  setStoreSupplementPreviews: Dispatch<SetStateAction<Record<string, StoreSupplementPreview>>>;
  setStoreSupplements: Dispatch<SetStateAction<Record<string, StoreSupplementPage>>>;
  setTab: Dispatch<SetStateAction<Tab>>;
  storeAcquisitionPlans: Record<string, StoreAcquisitionPreview>;
  storeDetail: StoreDetail | null;
  storeInstallPlans: Record<string, StoreInstallPreview>;
  storeStatus: StoreStatus | null;
  storeSupplementPreviews: Record<string, StoreSupplementPreview>;
  storeSupplements: Record<string, StoreSupplementPage>;
  supplementCloseFocusRef: MutableRefObject<string>;
};

export function CatalogDetail({ ctx }: { ctx: CatalogDetailContext }) {
  const { busy, chooseCatalog, cancelInlinePreview, closeGameDetail, config, focusFirstAvailable, gameDetailRef, loadOverview, openScreenshot, pageStoreFacet, perform, releases, rememberInlinePreviewFocus, restoreStorePreviewFocus, restoreSupplementFocus, selectedCatalog, selectedReleaseSources, setMessage, setSelectedReleaseSources, setStoreAcquisitionPlans, setStoreInstallPlans, setStoreSupplementPreviews, setStoreSupplements, setTab, storeAcquisitionPlans, storeDetail, storeInstallPlans, storeStatus, storeSupplementPreviews, storeSupplements, supplementCloseFocusRef } = ctx;
  // State that only this part uses (audit R-17, step 2).
  const [biosGroupOffsets,setBiosGroupOffsets]=useState<Record<string,number>>({});
  const [discPlans,setDiscPlans]=useState<Record<string,{number:number;release_id:string;preview:StoreAcquisitionPreview}[]>>({});
  const [galleryFor,setGalleryFor]=useState('');
  const [technicalFor,setTechnicalFor]=useState('');
  // 23/11/2026: the exact copy a DeckLink friend had when this console had another one (decklink.friend_version).
  const [friend,setFriend]=useState<FriendVersion|null>(null);
  useEffect(()=>{
    let live=true;setFriend(null);
    if(selectedCatalog?.id)void rpc.friendVersion(selectedCatalog.id).then(value=>{if(live&&value?.release)setFriend(value);}).catch(()=>undefined);
    return ()=>{live=false;};
  },[selectedCatalog?.id]);
  return <>
          {selectedCatalog && <div className="romdeck-detail romdeck-game-detail" ref={gameDetailRef}>
            <div className="romdeck-detail-toolbar"><span>{t('Fiche du catalogue')}</span></div>
            {/* GameSourceHub 0.1.358 (ROM-79): a wide image (IGDB screenshot) behind the hero. */}
            <div className={`romdeck-detail-hero${storeDetail?.card?.artwork?.hero?' romdeck-detail-hero-wide':''}`}
              style={storeDetail?.card?.artwork?.hero?{backgroundImage:`linear-gradient(90deg,color-mix(in srgb,var(--rd-surface-deep) 96%,transparent) 0%,color-mix(in srgb,var(--rd-surface-deep) 86%,transparent) 45%,color-mix(in srgb,var(--rd-surface-deep) 55%,transparent) 100%),url("${String(storeDetail.card.artwork.hero).replace(/["\\\n\r]/g,'')}")`}:undefined}>
              <div className="romdeck-detail-cover-frame" style={coverBackdrop(storeDetail?.card?.cover_url||selectedCatalog.cover_url)}>{(storeDetail?.card?.cover_url||selectedCatalog.cover_url)
                ? <img loading="eager" decoding="async" className="romdeck-cover" src={storeDetail?.card?.cover_url||selectedCatalog.cover_url} alt={t('Jaquette de {title}',{ title: selectedCatalog.title })} />
                : <CoverFallback game={selectedCatalog} detail/>}</div>
              <div className="romdeck-detail-copy"><div className="romdeck-detail-platform">{selectedCatalog.platform_label||selectedCatalog.system}</div><h3>{readableTitle(selectedCatalog.title)}</h3>
                {!!selectedCatalog.title_tags?.filter(tag=>!isRevisionTag(tag)).length&&<div className="romdeck-title-tags">{selectedCatalog.title_tags.filter(tag=>!isRevisionTag(tag)).map(tag=><span key={tag}>{tag}</span>)}</div>}
                <p className="romdeck-synopsis">{storeDetail?(storeDetail.description||t('Synopsis non fourni par la source.')):t('Chargement de la fiche…')}</p>
                {/* GameSourceHub 0.1.393: Wikipedia's text in the player's language, shown with where it comes from (CC BY-SA 4.0). */}
                {storeDetail?.description&&storeDetail.metadata?.description_credit?.provider==='wikipedia'&&<small className="romdeck-muted romdeck-description-credit">{t('Texte : Wikipédia (CC BY-SA 4.0)')}</small>}
                <p className="romdeck-muted">{t('Régions :')} {selectedCatalog.regions?.join(', ')||t('non déclarées')} {t('· Langues :')} {selectedCatalog.languages?.join(', ')||t('non déclarées')}</p>
              </div>
            </div>
            {/* one tile per game; its dumps (regions, revisions, translations, hacks) are chosen here. */}
            {(selectedCatalog.variants?.length||0)>1&&<div className="romdeck-variants"><h4>{variantsHeading(selectedCatalog.variants!,selectedCatalog.title)}</h4>
              <Focusable className="romdeck-variant-list" flow-children="row">{(()=>{const labels=variantButtonLabels(selectedCatalog.variants!);return selectedCatalog.variants!.map((variant,index)=><Action key={variant.id} className="romdeck-variant-choice" selected={variant.id===selectedCatalog.id} okLabel={t('Choisir cette version')}
                onClick={()=>{if(variant.id!==selectedCatalog.id)chooseCatalog({...variant,variants:selectedCatalog.variants},0);}}>{labels[index]||t('Version {n}',{ n: index+1 })}</Action>);})()}</Focusable></div>}
            {/* Visual pass, 25/11/2026: a box of « non renseigné » said nothing; only what the source gives is shown. */}
            {storeDetail?.metadata&&<div className="romdeck-metadata">
              {(()=>{const m=storeDetail.metadata;
                const credits=[m.developer&&t('Développeur : {a}', { a: m.developer }),m.publisher&&t('Éditeur : {a}', { a: m.publisher }),m.release_date&&t('Sortie : {a}',{ a: formatReleaseDate(storeDetail.metadata.release_date,storeDetail.metadata.release_year) })].filter(Boolean);
                // Store review of 24/12/2026: IGDB's genres and modes said in French on a French console (gameKinds.ts).
                const genres=kindLabels(m.genres,uiLanguage(),'genre'),modes=kindLabels(m.game_modes,uiLanguage(),'mode');
                const kinds=[genres.length&&`${t('Genres :')} ${genres.join(', ')}`,modes.length&&`${t('Modes :')} ${modes.join(', ')}`,m.max_local_players&&`${t('Joueurs locaux :')} ${m.max_local_players}`].filter(Boolean);
                return <>{!!credits.length&&<p>{credits.join(' · ')}</p>}{!!kinds.length&&<p>{kinds.join(' · ')}</p>}
                  {!credits.length&&!kinds.length&&<small>{t('Crédits, genres et date non fournis par la source')}</small>}</>;})()}
              {/* Audit U-07: six screenshot buttons came before the releases; they are now
                  behind one button, and their images are only loaded once opened. */}
              {!!storeDetail.metadata.screenshots?.length&&galleryFor!==(storeDetail.card?.id||'-')&&<Action className="romdeck-gallery-open" onClick={()=>setGalleryFor((storeDetail.card?.id||'-'))}>{t('Voir les captures ({n})',{ n: Math.min(6,storeDetail.metadata.screenshots.length) })}</Action>}
              {!!storeDetail.metadata.screenshots?.length&&galleryFor===(storeDetail.card?.id||'-')&&<Focusable className="romdeck-gallery" flow-children="grid">{storeDetail.metadata.screenshots.slice(0,6).map((url,index)=><Action className="romdeck-gallery-shot" key={url} onClick={()=>openScreenshot(url,index)} ariaLabel={t('Agrandir la capture {a}', { a: index+1 })}><img loading="lazy" decoding="async" src={url} alt={t('Capture {a} du jeu', { a: index+1 })} /></Action>)}</Focusable>}
            </div>}
            {!!storeDetail?.disc_sets?.length&&selectedCatalog&&<div className="romdeck-disc-sets">
              {storeDetail.disc_sets.map((set:DiscSet)=>{const plan=discPlans[set.key];const ready=!!plan&&plan.length===set.discs.length&&plan.every(item=>item.preview.allowed&&item.preview.preview_token);
                return <div className="romdeck-job" key={set.key}>
                <strong>{t('Jeu sur {n} disques · {title}',{ n: set.count, title: set.title })}</strong>
                <small>{set.contiguous?t('Disques publiés : {list}. ROMDeck les installe côte à côte et crée la liste de disques (.m3u) pour en changer dans l’émulateur.',{ list: set.discs.map(d=>d.number).join(', ') }):t('Disques publiés : {list} — il en manque chez la source ; le jeu risque de ne pas pouvoir être terminé.',{ list: set.discs.map(d=>d.number).join(', ') })}</small>
                {plan&&<div className="romdeck-checks">{plan.map(item=><small key={item.release_id}>{t('Disque {n}',{ n: item.number })} · {item.preview.filename||t('fichier à choisir')} · {item.preview.allowed?t('prêt'):(item.preview.blockers||[]).join(' ; ')}{(item.preview.system_asset_alternative_groups||[]).filter(group=>group.selected_requirement_id).map(group=>' · '+t('BIOS : {name}',{ name: group.candidates.find(c=>c.requirement_id===group.selected_requirement_id)?.title||group.selected_requirement_id })).join('')}</small>)}</div>}
                <div className="romdeck-actions">
                  <Action disabled={busy} onClick={()=>perform(async()=>{
                    const previews:{number:number;release_id:string;preview:StoreAcquisitionPreview}[]=[];
                    for(const disc of set.discs){
                      let value=await rpc.storeAcquisitionPreview(disc.release_id,selectedCatalog.system||'',selectedCatalog.id,'','',[]);
                      if(!value.allowed&&value.selection_required&&value.candidates?.length){
                        const usable=value.candidates.filter(c=>!/\.ecm$/i.test(c.filename));
                        const pick=usable.find(c=>/\.chd$/i.test(c.filename))||usable[0];
                        if(pick)value=await rpc.storeAcquisitionPreview(disc.release_id,selectedCatalog.system||'',selectedCatalog.id,pick.artifact_id,'',[]);
                      }
                      // A required BIOS group (PS1: 105 dumps) needs an explicit choice: the same
                      // one for every disc, a dump already installed first, else the game's region.
                      const choices=(value.system_asset_alternative_groups||[]).filter(group=>group.required&&!group.selected_requirement_id)
                        .map(group=>(group.candidates.find(c=>c.installed_locally)||group.candidates.find(c=>c.region_matches_game)||group.candidates[0])?.requirement_id).filter(Boolean) as string[];
                      if(choices.length)value=await rpc.storeAcquisitionPreview(disc.release_id,selectedCatalog.system||'',selectedCatalog.id,value.artifact_id,'',choices);
                      previews.push({number:disc.number,release_id:disc.release_id,preview:value});
                    }
                    setDiscPlans(current=>({...current,[set.key]:previews}));
                    return previews.every(item=>item.preview.allowed)?t('{n} disques vérifiés · prêts à installer',{ n: previews.length }):t('Au moins un disque ne peut pas être installé');
                  })}>{t('Préparer les {n} disques',{ n: set.count })}</Action>
                  {plan&&<Action className="romdeck-primary-action" disabled={busy||!ready} onClick={()=>perform(async()=>{
                    for(const item of plan){
                      // The first disc installs the shared BIOS: the next disc's earlier preview no
                      // longer matches (« l’aperçu a changé », test machine, 17/11/2026). Re-check it with the
                      // same file and BIOS choice just before queuing it.
                      const fresh=await rpc.storeAcquisitionPreview(item.release_id,selectedCatalog.system||'',selectedCatalog.id,item.preview.artifact_id,'',item.preview.selected_system_requirement_ids||[]);
                      if(!fresh.allowed||!fresh.preview_token||fresh.artifact_id!==item.preview.artifact_id)
                        throw new Error(t('Disque {n} : {reason}',{ n: item.number, reason: (fresh.blockers||[]).join(' ; ')||t('le fichier proposé a changé ; préparez à nouveau') }));
                      await rpc.acquireStore(item.release_id,selectedCatalog.system||'',selectedCatalog.id,fresh.artifact_id,fresh.preview_token,'',fresh.selected_system_requirement_ids||[]);
                    }
                    setDiscPlans(current=>{const next={...current};delete next[set.key];return next;});
                    setTab('Téléchargements');
                    return t('{n} disques ajoutés à la file · la liste de disques sera créée après l’installation',{ n: plan.length });
                  })}>{t('Consentir et installer les {n} disques',{ n: plan.length })}</Action>}
                </div>
              </div>;})}
            </div>}
            {!!releasesHeading(storeDetail,releases.length)&&<h4>{releasesHeading(storeDetail,releases.length)}</h4>}
            {releases.map(r=><div className="romdeck-job romdeck-release-card" key={r.id}><p><strong>{r.label||t('Jeu de base')}</strong>{r.version&&!isRevisionTag(r.version)?` · ${r.version}`:''}{r.size?<> · {t('téléchargement de {size}',{ size: prettyBytes(r.size) })}</>:null}</p>
              {friend?.release===r.id&&<div className="romdeck-friend-version"><span className="romdeck-pill romdeck-pill-open">{t('Version de votre ami')}</span>
                <small>{[friend.version,friend.source].filter(Boolean).join(' · ')||t('le fichier qu’il a, choisi exactement')}</small>
                <Action className={`romdeck-friend-version-take ${storePreviewControlClass(r.id)}-friend`} disabled={busy} onClick={()=>perform(async()=>{
                  const value=await rpc.storeAcquisitionPreview(r.id,selectedCatalog.system||'',selectedCatalog.id,friend.artifact||'','',[]);
                  setStoreAcquisitionPlans({[r.id]:value});
                  focusFirstAvailable([`romdeck-acquisition-confirm-${r.id}`,'romdeck-bios-choice-0',`romdeck-preview-cancel-${r.id}`]);
                  return value.allowed?t('Même fichier que votre ami · confirmation requise'):t('Acquisition autorisée mais techniquement bloquée');
                })}>{t('Prendre la version de votre ami')}</Action></div>}
              {!!r.edition_tags?.filter(tag=>!isRevisionTag(tag)).length&&<div className="romdeck-title-tags">{r.edition_tags.filter(tag=>!isRevisionTag(tag)).map(tag=><span key={tag}>{tag}</span>)}</div>}
              {!!r.source_identities?.length&&<div className="romdeck-actions">{r.source_identities.map(source=><Action key={source.id} disabled={busy} className={(selectedReleaseSources[r.id]||r.source_id)===source.id?'romdeck-active':''} onClick={()=>{setSelectedReleaseSources(previous=>({...previous,[r.id]:source.id}));setStoreInstallPlans({});setStoreAcquisitionPlans({});setStoreSupplements({});setStoreSupplementPreviews({});setMessage(t('Source sélectionnée : {a}', { a: sourceName(source.label) }));}}>{sourceName(source.label)}</Action>)}</div>}
              {r.source_selection_required&&!(selectedReleaseSources[r.id]||r.source_id)&&<div className="romdeck-store-warning">{t('Plusieurs origines sont publiées : choisissez explicitement une source avant tout préflight.')}</div>}
              {!!(r.source_filename_label||r.representation)&&<small>{t('Choix source ·')} {r.source_filename_label||t('nom binaire inconnu avant résolution')} {t('· format')} {r.representation||t('non déclaré')}</small>}
              <small>{r.regions?.join(', ')||t('région inconnue')} · {r.languages?.join(', ')||t('langue inconnue')} · {tn(r.artifact_count||0,'{n} fichier proposé','{n} fichiers proposés')}</small>
              {!!r.supplemental_artifact_count&&<div className="romdeck-store-warning">{t('{n} update(s)/DLC séparé(s) annoncé(s). Seuls ceux dont GameSourceHub certifie la base, la version, l’intégrité et l’adaptateur peuvent être installés, après un contrôle local.',{ n: r.supplemental_artifact_count })}</div>}
              {!!(r.supplements_path||r.supplemental_artifact_count)&&<Action className={`romdeck-supplements-${r.id.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`} disabled={busy||(r.source_selection_required&&!(selectedReleaseSources[r.id]||r.source_id))} onClick={()=>{rememberInlinePreviewFocus(`romdeck-supplements-${r.id.replace(/[^a-zA-Z0-9_-]/g,'_').slice(0,160)}`);void perform(async()=>{
                const value=await rpc.storeSupplements(r.id,selectedCatalog.id,storeDetail?.catalogRevision||storeStatus?.catalogRevision||'',selectedReleaseSources[r.id]||r.source_id||'','all',60,0);
                setStoreSupplements(previous=>({...previous,[r.id]:value}));setStoreSupplementPreviews({});
                return value.error||t('{a} référence(s) update/DLC chargée(s), sans téléchargement', { a: value.items.length });
              }).finally(()=>restoreSupplementFocus(r.id));}}>{storeSupplements[r.id]?t('Actualiser les références update/DLC'):t('Afficher les références update/DLC')}</Action>}
              {storeSupplements[r.id]&&<div className="romdeck-store-preflight">
                <small>{t('Ces éléments sont des références fournisseur distinctes du jeu de base. Un miroir, une partie ou une archive ne constitue pas automatiquement une version installable.')}</small>
                {storeSupplements[r.id].error&&<div className="romdeck-checks"><small>{t('Liste indisponible ·')} {storeSupplements[r.id].error}</small></div>}
                {storeSupplements[r.id].items.map(s=><div className="romdeck-job" key={s.id}>
                  <p><strong>{s.kind==='dlc'?'DLC':'Update'} · {s.title}</strong></p>
                  <small>{s.filename||t('nom non déclaré')} · {s.declared_size==null?t('taille inconnue'):`${prettyBytes(s.declared_size)} (${s.size_exact?t('attente exacte'):t('taille déclarée non certifiée')})`} {t('· source')} {s.source||t('non déclarée')}</small>
                  <small>{t('Référence opaque')} {s.id} · {s.duplicate_reference_count>1?t('{a} doublons stricts regroupés', { a: s.duplicate_reference_count }):t('référence unique')} {t('· provenance')} {s.provenance||t('inconnue')}</small>
                  {s.ambiguous&&<div className="romdeck-store-warning">{t('Identité ambiguë : aucun préflight ni choix automatique autorisé.')}</div>}
                  {s.preflight_available&&<Action className={`romdeck-supplement-select ${supplementControlClass(s.id)}`} disabled={busy} onClick={()=>{rememberInlinePreviewFocus(supplementControlClass(s.id));void perform(async()=>{
                    const value=await rpc.storeSupplementPreview(r.id,s.id,selectedCatalog.system||'',selectedCatalog.id,storeDetail?.catalogRevision||storeStatus?.catalogRevision||'',selectedReleaseSources[r.id]||r.source_id||'');
                    setStoreSupplementPreviews(previous=>({...previous,[s.id]:value}));
                    return t('Préflight autonome vérifié · aucun fichier téléchargé');
                  }).finally(()=>restoreSupplementFocus(r.id,s.id));}}>{t('Sélectionner et vérifier sans télécharger')}</Action>}
                  {storeSupplementPreviews[s.id]&&<div className="romdeck-store-preflight">
                    <small>{t('Autorisation fournisseur :')} {storeSupplementPreviews[s.id].provider_authorized?t('oui'):t('non')} {t('· acquisition permise :')} {storeSupplementPreviews[s.id].acquisition_allowed?t('oui'):t('non')} {t('· consentement requis :')} {storeSupplementPreviews[s.id].consent_required?t('oui'):t('non')}</small>
                    <small>{t('Payload :')} {storeSupplementPreviews[s.id].content_verified?t('certifié'):t('non vérifié')} {t('· prêt au téléchargement :')} {storeSupplementPreviews[s.id].download_ready?t('oui'):t('non')} {t('· installation transactionnelle :')} {storeSupplementPreviews[s.id].install_allowed?t('prête après confirmation'):t('bloquée')}.</small>
                    <small>{t('Origine de base :')} {storeSupplementPreviews[s.id].base_source_identity?.label||storeSupplementPreviews[s.id].base_source_identity?.id||t('inconnue')} {t('· origine de l’artefact :')} {storeSupplementPreviews[s.id].source_identity?.label||storeSupplementPreviews[s.id].source_identity?.id||t('inconnue')} {t('· octets certifiés par la provenance : non.')}</small>
                    <small>{t('Base requise :')} {storeSupplementPreviews[s.id].base_version||t('inconnue')} {t('· version résultante :')} {storeSupplementPreviews[s.id].result_version||t('inconnue')} {t('· adaptateur :')} {storeSupplementPreviews[s.id].install_adapter||t('absent')}.</small>
                    <small>{t('Artefact sélectionné :')} {storeSupplementPreviews[s.id].artifact?.filename||t('non exposé')} · {storeSupplementPreviews[s.id].artifact?.declared_size==null?t('taille inconnue'):prettyBytes(storeSupplementPreviews[s.id].artifact.declared_size)} {t('· résolution locale')} {storeSupplementPreviews[s.id].artifact?.requires_resolution?'requise':t('non déclarée')}.</small>
                    {!!storeSupplementPreviews[s.id].blockers?.length&&<div className="romdeck-checks">{storeSupplementPreviews[s.id].blockers.map((item,index)=><small key={`${s.id}:${index}`}>{t('Blocage ·')} {typeof item==='string'?item:(item.code||item.detail)}</small>)}</div>}
                    {storeSupplementPreviews[s.id].provider_diagnostic&&<><Action disabled={busy} onClick={()=>perform(()=>copyProviderDiagnostic(storeSupplementPreviews[s.id].provider_diagnostic!))}>{t('Copier le diagnostic fournisseur')}</Action></>}
                    {storeSupplementPreviews[s.id].install_plan&&<div className="romdeck-checks">{storeSupplementPreviews[s.id].install_plan!.blockers.map((item,index)=><small key={`${s.id}:install:${index}`}>{t('Contrôle local ·')} {item}</small>)}</div>}
                    {storeSupplementPreviews[s.id].install_plan?.allowed?<Action className="romdeck-primary-action" disabled={busy} onClick={()=>perform(async()=>{const plan=storeSupplementPreviews[s.id].install_plan!;await rpc.storeSupplementInstall(r.id,s.id,selectedCatalog.system||'',selectedCatalog.id,storeDetail?.catalogRevision||storeStatus?.catalogRevision||'',selectedReleaseSources[r.id]||r.source_id||'',plan.preview_token);setStoreSupplementPreviews({});setTab('Téléchargements');return t('Update certifiée ajoutée à la file · sauvegarde et rollback actifs');})}>{t('Confirmer la mise à jour transactionnelle')}</Action>
                    :<div className="romdeck-store-warning">{t('Aucune action d’installation n’est proposée tant que base/version/hash/source, payload et adaptateur ne sont pas tous certifiés et revérifiés localement.')}</div>}
                  </div>}
                </div>)}
                {!storeSupplements[r.id].error&&!storeSupplements[r.id].items.length&&<small>{t('Aucune référence update/DLC pour cette release.')}</small>}
                <Action disabled={busy} onClick={()=>{supplementCloseFocusRef.current=r.id;setStoreSupplements(previous=>{const next={...previous};delete next[r.id];return next;});setStoreSupplementPreviews({});setMessage('');}}>{t('Fermer les références update/DLC')}</Action>
              </div>}
              <Action className={`${storePreviewControlClass(r.id)} romdeck-primary-action`} disabled={busy||!selectedCatalog.system||r.availability?.state!=='candidate'||(r.source_selection_required&&!(selectedReleaseSources[r.id]||r.source_id))} onClick={()=>{rememberInlinePreviewFocus(storePreviewControlClass(r.id));let next:string[]|null=null;void perform(async()=>{
                const chosen=selectedReleaseSources[r.id]||r.source_id||'';
                // Field report of 30/12/2026, point 10: a blocked source (network, no ready target) tries the next
                // published sources by itself; the first usable one is selected and said.
                const tried:string[]=[];let first:{checked:Awaited<ReturnType<typeof rpc.storeInstallPreview>>;acquisition:Awaited<ReturnType<typeof rpc.storeAcquisitionPreview>>|null}|null=null;
                let source=chosen,checked=null as Awaited<ReturnType<typeof rpc.storeInstallPreview>>|null,acquisition=null as Awaited<ReturnType<typeof rpc.storeAcquisitionPreview>>|null;
                for(const candidate of sourcesToTry(chosen,r.source_identities)){
                  source=candidate;
                  const value=await rpc.storeInstallPreview(r.id,selectedCatalog.system||'',selectedCatalog.id,candidate);
                  checked=value;
                  if(value.allowed){acquisition=null;break;}
                  // Visual pass 21/11/2026: the certified download is refused for nearly every
                  // release, and the player read « Install refused » with the real next step
                  // (the authorised acquisition, a preview that downloads nothing) further down.
                  acquisition=await rpc.storeAcquisitionPreview(r.id,selectedCatalog.system||'',selectedCatalog.id,'',candidate,[]);
                  if(acquisition.allowed||acquisition.selection_required)break;
                  tried.push(sourceName(r.source_identities?.find(item=>item.id===candidate)?.label||candidate)||t('source par défaut'));
                  first=first||{checked:value,acquisition};
                }
                // None usable: the chosen source stays, with its own checks.
                if(first&&!checked?.allowed&&!acquisition?.allowed&&!acquisition?.selection_required){source=chosen;checked=first.checked;acquisition=first.acquisition;}
                if(source!==chosen)setSelectedReleaseSources(previous=>({...previous,[r.id]:source}));
                const switched=source!==chosen&&tried.length?t('{a} indisponible · {b} essayée à la place',{ a: tried.join(', '), b: sourceName(r.source_identities?.find(item=>item.id===source)?.label||source) })+' · ':'';
                setStoreInstallPlans({[r.id]:checked!});
                setStoreAcquisitionPlans(acquisition?{[r.id]:acquisition}:{});
                if(checked!.allowed)return switched+t('Contrat vérifié · confirmez l’installation ci-dessous');
                if(!acquisition)throw new Error(t('Aucune source de cette version n’a répondu'));
                next=acquisition.selection_required?[`romdeck-acquisition-source-${r.id}`,`romdeck-preview-cancel-${r.id}`]
                  :[`romdeck-acquisition-confirm-${r.id}`,'romdeck-bios-choice-0',`romdeck-preview-cancel-${r.id}`];
                return switched+(acquisition.selection_required?t('Acquisition autorisée · choisissez une source exacte')
                  :acquisition.allowed?t('Acquisition prête · confirmation requise')
                  :t('Acquisition autorisée mais techniquement bloquée · consultez les contrôles'));
              }).finally(()=>next?focusFirstAvailable(next):restoreStorePreviewFocus(r.id));}}>{t('Vérifier compatibilité, intégrité et destination')}</Action>
              {storeInstallPlans[r.id]&&<div className="romdeck-store-preflight">
                {/* Visual pass 21/11/2026: once the authorised acquisition is shown, the refused
                    certified download is one summary line instead of its full list of checks. */}
                {storeAcquisitionPlans[r.id]&&!storeInstallPlans[r.id].allowed?<small className="romdeck-certified-summary">{t('Installation directe indisponible : le téléchargement ci-dessous prend le relais.')}</small>:<>
                <small>{t('Opération :')} {storeInstallPlans[r.id].artifact_kind==='update'?t('mise à jour transactionnelle'):t('installation du jeu de base')}{storeInstallPlans[r.id].base_version?` · base exacte ${storeInstallPlans[r.id].base_version}`:''}</small>
                <small>{t('Informations source (non bloquantes) · acquisition :')} {assetCodeLabel(storeInstallPlans[r.id].acquisition_status,t('non déclarée'))} {t('· redistribution :')} {assetCodeLabel(storeInstallPlans[r.id].redistribution_status,t('non établie'))} {t('· licence :')} {storeInstallPlans[r.id].license||t('non renseignée')}</small>
                <small>{t('Payload :')} {storeInstallPlans[r.id].payload_verified?t('certifié'):t('non certifié')} {t('· taille')} {prettyBytes(storeInstallPlans[r.id].size)} {t('· SHA-256')} {storeInstallPlans[r.id].sha256?`${storeInstallPlans[r.id].sha256.slice(0,12)}…`:t('absent')}</small>
                <small>{t('Résolution :')} {storeInstallPlans[r.id].resolution_state==='ready'?t('cible prête obtenue de GameSourceHub au clic'):storeInstallPlans[r.id].resolution_state==='interactive_required'?t('interaction navigateur/authentification requise par la source'):storeInstallPlans[r.id].resolution_detail?.client_resolution_required?t('résolveur côté client requis mais non pris en charge par ROMDeck'):storeInstallPlans[r.id].resolution_state==='not_ready'?t('aucune cible prête'):storeInstallPlans[r.id].resolution_state==='required'?t('résolution nécessaire'):t('artefact direct')}</small>
                {!!storeInstallPlans[r.id].emulator_requirement?.adapter&&<small>
                  {t('Émulateur ·')} {storeInstallPlans[r.id].emulator_requirement.adapter} · {storeInstallPlans[r.id].emulator_requirement.action==='install'?t('installation depuis {a}{b} avant le jeu', { a: storeInstallPlans[r.id].emulator_requirement.source, b: storeInstallPlans[r.id].emulator_requirement.remote_required?t(' avec ajout de Flathub'):'' }):t('déjà détecté, profil vérifié avant le jeu')}
                </small>}
                {(storeInstallPlans[r.id].version_requirements||[]).map((requirement,index)=><small key={`${requirement.kind}:${requirement.component}:${index}`}>
                  {requirement.kind} · {requirement.component} {t(': version requise exactement')} {requirement.requiredVersion} {t('· source')} {requirement.source} · {requirement.enforcement==='block'?t('bloquera le lancement'):t('avertira avant lancement')}
                </small>)}
                {(storeInstallPlans[r.id].system_asset_requirements||[]).map(dependency=><small key={dependency.requirement_id}>
                  {t('Dépendance système ·')} {dependency.title} · {dependency.filename} · {prettyBytes(dependency.size)} · {t('SHA-256 vérifié · sera installée avant le jeu')}
                </small>)}
                {(storeInstallPlans[r.id].system_asset_alternative_groups||[]).map(group=><small key={group.id}>
                  {t('Groupe système {id}', { id: group.id })} · {group.selected_requirement_id?t('choix {id}', { id: group.selected_requirement_id }):t('choix explicite requis parmi {n} candidat(s)', { n: group.candidate_total })}
                </small>)}
                <small>{t('Version installée :')} {storeInstallPlans[r.id].version||t('inconnue')} {t('· destination :')} {storeInstallPlans[r.id].target||t('indisponible')}</small>
                {storeInstallPlans[r.id].provider_diagnostic&&<Action disabled={busy} onClick={()=>perform(()=>copyProviderDiagnostic(storeInstallPlans[r.id].provider_diagnostic!))}>{t('Copier le diagnostic fournisseur')}</Action>}
                {!!storeInstallPlans[r.id].blockers.length&&<div className="romdeck-checks">{groupedReasons(storeInstallPlans[r.id].blockers).map(item=><small key={item.text}>{t('Bloqué ·')} {item.text}{item.count>1?` (×${item.count})`:''}</small>)}
                  {!!storeInstallPlans[r.id].consequences&&<small className="romdeck-muted">{tn(storeInstallPlans[r.id].consequences||0,'Et {n} point qui en découle','Et {n} points qui en découlent')}</small>}</div>}
                </>}
                {/* test console, 27/11/2026: with the authorised acquisition shown below, this button made the player think a new domain
                    had to be allowed first; the acquisition (preview + explicit confirmation, hosts published by GameSourceHub)
                    does not need it. The button stays for the certified download alone. */}
                {!storeAcquisitionPlans[r.id]&&!!storeInstallPlans[r.id].blocked_host&&<Action className={`romdeck-allow-host ${storePreviewControlClass(r.id)}-host`} disabled={busy} onClick={()=>{const host=storeInstallPlans[r.id].blocked_host!;void perform(async()=>{
                  // Audit O-05: allow the host GameSourceHub published for this file, on request.
                  await rpc.set('safe_remote_domains',[...(config?.safe_remote_domains||[]).filter(item=>item!==host),host]);
                  await loadOverview();
                  const value=await rpc.storeInstallPreview(r.id,selectedCatalog.system||'',selectedCatalog.id,selectedReleaseSources[r.id]||r.source_id||'');
                  setStoreInstallPlans({[r.id]:value});
                  return t('{host} autorisé · contrôles refaits',{ host });
                }).finally(()=>restoreStorePreviewFocus(r.id));}}>{t('Autoriser le domaine {host} publié par GameSourceHub',{ host: storeInstallPlans[r.id].blocked_host })}</Action>}
                {storeInstallPlans[r.id].allowed&&<Action className="romdeck-primary-action" disabled={busy} onClick={()=>perform(async()=>{
                  const plan=storeInstallPlans[r.id];
                  await rpc.downloadStore(r.id,selectedCatalog.system||'',selectedCatalog.id,plan.preview_token,selectedReleaseSources[r.id]||r.source_id||'');
                  setTab('Téléchargements');
                  return storeInstallPlans[r.id].artifact_kind==='update'?t('Mise à jour vérifiée ajoutée à la file'):t('Installation vérifiée ajoutée à la file');
                })}>{storeInstallPlans[r.id].artifact_kind==='update'?t('Confirmer la mise à jour avec backup'):t('Confirmer le téléchargement certifié')}</Action>}
                {!storeInstallPlans[r.id].allowed&&!storeAcquisitionPlans[r.id]&&<Action className="romdeck-primary-action" disabled={busy} onClick={()=>perform(async()=>{
                  const value=await rpc.storeAcquisitionPreview(r.id,selectedCatalog.system||'',selectedCatalog.id,'',selectedReleaseSources[r.id]||r.source_id||'',[]);
                  setStoreAcquisitionPlans({[r.id]:value});
                  focusFirstAvailable(value.selection_required?[`romdeck-acquisition-source-${r.id}`,`romdeck-preview-cancel-${r.id}`]
                    :[`romdeck-acquisition-confirm-${r.id}`,'romdeck-bios-choice-0',`romdeck-preview-cancel-${r.id}`]);
                  return value.selection_required?t('Acquisition autorisée · choisissez une source exacte'):value.allowed?t('Acquisition prête · confirmation requise'):t('Acquisition autorisée mais techniquement bloquée');
                })}>{t('Préparer l’acquisition autorisée')}</Action>}
                {storeAcquisitionPlans[r.id]&&<div className="romdeck-store-preflight">
                  <small>{t('Autorisation fournisseur :')} {storeAcquisitionPlans[r.id].installation_authorized?t('oui'):t('non')} {t('· installation techniquement vérifiée par le serveur :')} {storeAcquisitionPlans[r.id].installation_verified?t('oui'):t('non')}</small>
                  <small>{t('ROMDeck validera la cible réseau, calculera le SHA-256 local, inspectera toute archive puis importera transactionnellement. Le hash local seul ne prouve pas l’authenticité amont.')}</small>
                  {storeAcquisitionPlans[r.id].selection_required&&<div className="romdeck-actions">{storeAcquisitionPlans[r.id].candidates.map(candidate=><Action className={`romdeck-acquisition-source-${r.id}`} key={candidate.artifact_id} disabled={busy} onClick={()=>perform(async()=>{
                    const plan=storeAcquisitionPlans[r.id],current=selectedReleaseSources[r.id]||r.source_id||'';
                    const ask=(artifact:string,from:string)=>rpc.storeAcquisitionPreview(r.id,selectedCatalog.system||'',selectedCatalog.id,artifact,from,from===current?plan.selected_system_requirement_ids||[]:[]);
                    let value:StoreAcquisitionPreview|null=null,reason='';
                    try{value=await ask(candidate.artifact_id,current);}catch(error){reason=errorText(error);}
                    if(value?.allowed){setStoreAcquisitionPlans({[r.id]:value});return t('Source exacte prête · confirmez ci-dessous');}
                    // Field report of 30/12/2026, 14:25: a chosen file that fails no longer ends the search (acquisitionFallback.ts).
                    const chosenLabel=candidateLabel(candidate,t('fichier choisi'));
                    const found=await acquisitionFallback({tried:[candidate.artifact_id],candidates:plan.candidates,currentSource:current,
                      sources:sourcesToTry(current,r.source_identities),preview:ask,progress:text=>setMessage(text),
                      sourceLabel:id=>sourceName(r.source_identities?.find(item=>item.id===id)?.label||id)||t('source par défaut'),
                      attemptText:(what,attempt)=>t('{a} indisponible · essai de {b} ({n}/{m})…',{ a: chosenLabel, b: what, n: attempt, m: FALLBACK_MAX_ATTEMPTS })});
                    if(found.value){
                      if(found.source!==current)setSelectedReleaseSources(previous=>({...previous,[r.id]:found.source}));
                      setStoreAcquisitionPlans({[r.id]:found.value});
                      focusFirstAvailable([`romdeck-acquisition-confirm-${r.id}`,'romdeck-bios-choice-0',`romdeck-preview-cancel-${r.id}`]);
                      return t('{a} indisponible · {b} prêt à la place · confirmez ci-dessous',{ a: chosenLabel, b: found.label });
                    }
                    if(value)setStoreAcquisitionPlans({[r.id]:value});
                    const summary=t('{a} indisponible · aucun autre fichier ni source prêt ({n} essai(s))',{ a: chosenLabel, n: found.failures.length });
                    if(!value)throw new Error(reason?`${summary} · ${reason}`:summary);
                    return summary;
                  })}>{candidate.source||'Source'} · {candidate.filename||t('fichier sans nom (réf. {a})', { a: candidate.artifact_id.slice(0,8) })} · {candidate.mode==='direct_candidate'?t('lien direct'):t('lien à résoudre')}</Action>)}</div>}
                  {!!storeAcquisitionPlans[r.id].artifact_id&&<small>{t('Fichier :')} {storeAcquisitionPlans[r.id].filename}{storeAcquisitionPlans[r.id].expected_size?' · '+prettyBytes(storeAcquisitionPlans[r.id].expected_size):''}</small>}
                  {storeAcquisitionPlans[r.id].provider_diagnostic&&<Action disabled={busy} onClick={()=>perform(()=>copyProviderDiagnostic(storeAcquisitionPlans[r.id].provider_diagnostic!))}>{t('Copier le diagnostic fournisseur')}</Action>}
                  {!!storeAcquisitionPlans[r.id].emulator_requirement?.adapter&&<small>{t('Émulateur ·')} {storeAcquisitionPlans[r.id].emulator_requirement.adapter} · {storeAcquisitionPlans[r.id].emulator_requirement.action==='install'?t('sera installé automatiquement avant le jeu'):t('installation existante réutilisée')}.</small>}
                  {!!storeAcquisitionPlans[r.id].core_requirement?.core_id&&<small>{t('Core RetroArch ·')} {storeAcquisitionPlans[r.id].core_requirement.core_id} · {storeAcquisitionPlans[r.id].core_requirement.action==='install'?t('sera installé et configuré automatiquement'):t('déjà installé, sera configuré automatiquement')}.</small>}
                  {(storeAcquisitionPlans[r.id].system_asset_alternative_groups||[]).map((group,groupIndex)=>{
                    const groupKey=`${r.id}:${group.id}`,pageOffset=Math.min(biosGroupOffsets[groupKey]||0,Math.max(0,group.candidates.length-1));
                    const choiceClass=`romdeck-bios-choice-${groupIndex}`;
                    return <div className="romdeck-controller" key={group.id}>
                    <strong>{t('Choisir le BIOS principal ·')} {biosGroupLabel(group.id)}{group.selected_requirement_id?t(' · choisi : {a}',{ a: group.candidates.find(item=>item.requirement_id===group.selected_requirement_id)?.title||group.selected_requirement_id }):''}</strong>
                    {group.preselected_reason&&<small className="romdeck-bios-preselected">{group.preselected_reason==='open_source'?t('Choisi par défaut : BIOS libre, valable pour toutes les régions. Un BIOS de console de la région du jeu reste plus compatible : importez-le ou choisissez-le ci-dessous.'):group.preselected_reason==='installed_region'?t('Choisi par défaut : BIOS déjà installé, de la région du jeu.'):group.preselected_reason==='installed'?t('Choisi par défaut : firmware déjà installé par ROMDeck.'):group.preselected_reason==='latest'?t('Choisi par défaut : le firmware le plus récent, téléchargé depuis GameSourceHub avec ses clés si elles manquent.'):group.preselected_reason==='local_firmware'?t('Firmware déjà présent dans l’émulateur : rien à télécharger. Choisissez-en un ci-dessous seulement pour le remplacer.'):t('Choisi par défaut : BIOS du modèle de console du jeu.')}</small>}
                    <small>{group.required?t('Un choix est obligatoire'):t('Choix facultatif')} {t('· un seul membre sera préparé, jamais tout le groupe.')}{group.candidate_total>group.candidates.length?t(' · {a} proposés sur {b}', { a: group.candidates.length, b: group.candidate_total }):''}</small>
                    <div className="romdeck-actions">{group.candidates.slice(pageOffset,pageOffset+BIOS_CHOICES_PER_PAGE).map(candidate=><Action className={choiceClass} key={candidate.requirement_id} disabled={busy||group.selected_requirement_id===candidate.requirement_id} onClick={()=>perform(async()=>{
                      const current=storeAcquisitionPlans[r.id];
                      const groupIds=new Set(group.candidates.map(item=>item.requirement_id));
                      const selected=[...(current.selected_system_requirement_ids||[]).filter(item=>!groupIds.has(item)),candidate.requirement_id];
                      const value=await rpc.storeAcquisitionPreview(r.id,selectedCatalog.system||'',selectedCatalog.id,current.artifact_id,selectedReleaseSources[r.id]||r.source_id||'',selected);
                      setStoreAcquisitionPlans({[r.id]:value});
                      // The chosen button becomes disabled: move on instead of losing focus.
                      focusFirstAvailable([`romdeck-acquisition-confirm-${r.id}`,`romdeck-bios-choice-${groupIndex+1}`,choiceClass,`romdeck-preview-cancel-${r.id}`]);
                      return value.allowed?t('BIOS principal sélectionné · confirmez la préparation'):t('BIOS sélectionné · consultez les contrôles locaux');
                    })} selected={group.selected_requirement_id===candidate.requirement_id}>{candidate.title||candidate.requirement_id}{candidate.installed_locally?t(' · déjà installé, empreinte conforme'):''}{candidate.model_matches_game?t(' · modèle du jeu'):''}{candidate.world_region?t(' · toutes régions'):candidate.region_matches_game===true?t(' · région correspondante'):''}{candidate.open_source?t(' · libre (open source)'):''}</Action>)}</div>
                    {group.candidates.length>BIOS_CHOICES_PER_PAGE&&<div className="romdeck-actions romdeck-bios-pages">
                      <Action className="romdeck-facet-prev" disabled={pageOffset===0} onClick={()=>pageStoreFacet(Math.max(0,pageOffset-BIOS_CHOICES_PER_PAGE),choiceClass,value=>setBiosGroupOffsets(current=>({...current,[groupKey]:value})))}>{t('Choix précédents')}</Action>
                      <span className="romdeck-facet-page">{t('Choix {a}–{b} / {c}',{ a: pageOffset+1, b: Math.min(pageOffset+BIOS_CHOICES_PER_PAGE,group.candidates.length), c: group.candidates.length })}</span>
                      <Action className="romdeck-facet-next" disabled={pageOffset+BIOS_CHOICES_PER_PAGE>=group.candidates.length} onClick={()=>pageStoreFacet(pageOffset+BIOS_CHOICES_PER_PAGE,choiceClass,value=>setBiosGroupOffsets(current=>({...current,[groupKey]:value})))}>{t('Choix suivants')}</Action>
                    </div>}
                  </div>;})}
                  {storeAcquisitionPlans[r.id].local_firmware?.code==='provider_no_required_external_assets'&&<small className="romdeck-bios-optional">{t('BIOS · GameSourceHub ne déclare aucun fichier externe requis pour cet émulateur (non certifié en jeu ; la préparation locale reste vérifiée).')}{(storeAcquisitionPlans[r.id].system_asset_declarations||[]).filter(item=>item.optional_reason).slice(0,4).map(item=>t(' Facultatif : {a} — {b}.',{ a: item.title||item.requirement_id, b: optionalReasonLabel(item.optional_reason||'') })).join('')}</small>}
                  {!!storeAcquisitionPlans[r.id].local_firmware?.requirement_id&&<small>{t('BIOS local ·')} {storeAcquisitionPlans[r.id].local_firmware!.verified?t('vérifié par SHA-256 et placé par ROMDeck'):t('placé par ROMDeck, empreinte conforme au manifeste GameSourceHub, compatibilité non certifiée')} · {storeAcquisitionPlans[r.id].local_firmware!.requirement_id}.</small>}
                  {!!storeAcquisitionPlans[r.id].system_asset_requirements.length&&<small>{t('Dépendances système prêtes :')} {storeAcquisitionPlans[r.id].system_asset_requirements.length} {t('· installation automatique avant le jeu si absentes, puis réutilisation locale aux téléchargements suivants.')}</small>}
                  {!!storeAcquisitionPlans[r.id].blockers.length&&<div className="romdeck-checks">{groupedReasons(storeAcquisitionPlans[r.id].blockers).map(item=><small key={item.text}>{t('Préparation ·')} {item.text}{item.count>1?` (×${item.count})`:''}</small>)}</div>}
                  {!!storeAcquisitionPlans[r.id].notices?.length&&<div className="romdeck-checks">{storeAcquisitionPlans[r.id].notices!.map(item=><small key={item}>{t('Attention ·')} {item}</small>)}</div>}
                  {storeAcquisitionPlans[r.id].allowed&&<Action className={`romdeck-primary-action romdeck-acquisition-confirm-${r.id}`} disabled={busy} onClick={()=>perform(async()=>{
                    const plan=storeAcquisitionPlans[r.id];await rpc.acquireStore(r.id,selectedCatalog.system||'',selectedCatalog.id,plan.artifact_id,plan.preview_token,selectedReleaseSources[r.id]||r.source_id||'',plan.selected_system_requirement_ids||[]);setTab('Téléchargements');
                    return t('Acquisition, inspection et import ajoutés à la file');
                  })}>{config?.steam_shortcut_after_acquisition===false?t('Consentir et préparer la console + acquérir + importer'):t('Consentir et préparer la console + acquérir + importer + ajouter à Steam')}</Action>}
                </div>}
                <Action className={`romdeck-preview-cancel-${r.id}`} disabled={busy} onClick={()=>cancelInlinePreview(()=>{setStoreInstallPlans({});setStoreAcquisitionPlans({});})}>{t('Annuler cette vérification')}</Action>
              </div>}
            </div>)}
            {releasesKnown(storeDetail)&&!releases.length&&<div className="romdeck-empty">{t('Aucune version installable n’est annoncée pour cette fiche.')}</div>}
            {/* Store review of 24/12/2026: the dump's own name, the IGDB reference, the revisions and the sources stay here,
                folded at the foot of the sheet, never on its main lines. */}
            {(()=>{
              const lines=catalogTechnical(selectedCatalog,storeDetail,releases);
              return !!lines.length&&<DetailGroup id="catalog-technical" title={t('Détails techniques')} open={technicalFor===selectedCatalog.id} onToggle={()=>setTechnicalFor(current=>current===selectedCatalog.id?'':selectedCatalog.id)}>
                {lines.map((line,index)=><small key={index} className="romdeck-muted romdeck-catalog-technical-line">{line}</small>)}
              </DetailGroup>;
            })()}
          </div>}
  </>;
}

/** Loads the Discover game page (with its short-lived cache) (audit R-17, step 3), moved out of page.tsx unchanged and called at the same
 *  place in the page: same order, same dependencies. Types generated by the checker. */
export type CatalogDetailLoadContext = {
  selectedCatalog: CatalogEntry | null;
  setError: Dispatch<SetStateAction<string>>;
  setReleases: Dispatch<SetStateAction<Release[]>>;
  setSelectedReleaseSources: Dispatch<SetStateAction<Record<string, string>>>;
  setStoreDetail: Dispatch<SetStateAction<StoreDetail | null>>;
  setStoreError: Dispatch<SetStateAction<string>>;
  setStoreInstallPlans: Dispatch<SetStateAction<Record<string, StoreInstallPreview>>>;
  setStoreSupplementPreviews: Dispatch<SetStateAction<Record<string, StoreSupplementPreview>>>;
  setStoreSupplements: Dispatch<SetStateAction<Record<string, StoreSupplementPage>>>;
  storeDetailCache: MutableRefObject<Map<string, { at: number; value: StoreDetail; }>>;
};

export function useCatalogDetailLoad(ctx: CatalogDetailLoadContext) {
  const { selectedCatalog, setError, setReleases, setSelectedReleaseSources, setStoreDetail, setStoreError, setStoreInstallPlans, setStoreSupplementPreviews, setStoreSupplements, storeDetailCache } = ctx;
  useEffect(()=>{
    let active=true;
    setReleases([]);
    setStoreInstallPlans({});
    setStoreSupplements({});setStoreSupplementPreviews({});setSelectedReleaseSources({});
    setStoreDetail(null);
    if(selectedCatalog){
      // Reopening a recent sheet (back, then the same card) shows it at once;
      // one request still revalidates it. Errors and offline copies are never kept.
      const cached=storeDetailCache.current.get(selectedCatalog.id);
      if(cached&&Date.now()-cached.at<=STORE_DETAIL_CACHE_MS){setStoreDetail(cached.value);setReleases(cached.value.releases.items);}
      rpc.storeDetail(selectedCatalog.id,uiLanguage())
        .then(value=>{
          if(!value.error&&!value.offline_cached&&value.card){
            const cache=storeDetailCache.current;cache.delete(selectedCatalog.id);
            cache.set(selectedCatalog.id,{at:Date.now(),value});
            while(cache.size>STORE_DETAIL_CACHE_SIZE)cache.delete(cache.keys().next().value!);
          }
          if(active){setStoreDetail(value);setReleases(value.releases.items);setStoreError(value.error||'')}
        })
        .catch(e=>{if(active)setError(errorText(e))});
    }
    return ()=>{active=false};
  },[selectedCatalog]);
}
