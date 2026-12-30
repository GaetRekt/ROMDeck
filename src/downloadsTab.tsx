import { Focusable } from '@decky/ui';
import { useEffect, useRef, useState } from 'react';
import { rpc, Job } from './rpc';
import { readJobs, sameJobs } from './jobsStore';
import { t, tx } from './i18n';
import { errorText, jobDetailLabel, jobErrorSummary, jobIndeterminate, jobKindLabel, jobStatusLine, relativeAge } from './jobLabels';
import { Action } from './uiControls';
import { emulatorLabel } from './emulatorNames';
import { ACTIONABLE, focusControllerElement, focusTimeout } from './controllerNavigation';

/** Downloads and operations (audit R-17, lot 6, 19/11/2026). Moved out of page.tsx with its own
 *  state: its 2 s poll re-renders this tab only, not the whole page (audit v3 O-01). */
type JobView = 'attention' | 'active' | 'failed' | 'complete' | 'all';
// The chosen view is kept from one visit to the next, as when it lived in the page.
let lastJobView: JobView = 'attention';

export function recoveryLabel(kind:string) {
  if(kind==='emulator-install')return t('Revérifier puis installer l’émulateur');
  if(kind==='emulator-update')return t('Revérifier puis mettre à jour l’émulateur');
  if(kind==='system-asset-install')return t('Revérifier puis installer le BIOS/firmware');
  return t('Reprendre après nouveau préflight');
}

/** « À suivre » (21/11/2026, test console): what runs, what just finished (15 min: a small game is done before the
 *  tab opens) and what failed in the last day. Older failures stay under « À corriger ». */
export function needsAttention(job: Job, nowSeconds: number): boolean {
  const age = nowSeconds - (job.updated_at || 0);
  if (['queued', 'running'].includes(job.state)) return true;
  if (job.state === 'complete') return age < 15 * 60;
  if (['failed', 'cancelled'].includes(job.state) || job.recoverable) return age < 24 * 3600;
  return false;
}

export function DownloadsTab({ busy, perform, onError, openRom, openSystem }: {
  busy: boolean;
  perform: (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;
  onError: (message: string) => void;
  openRom: (romId: string) => Promise<string>;
  openSystem: (system: string) => void;
}) {
  const [jobs,setJobs]=useState<Job[]>([]);
  const [cancelConfirm,setCancelConfirm]=useState('');
  // Visual pass 21/11/2026 (test machine): « Confirm cancellation » vanished with the running job, and so
  // did it when the 6 s confirmation expired: the focus was lost. It goes back into the job's card
  // (« Resume » once offered), else to the selected filter, only if nothing else holds it.
  const anchorRef=useRef<HTMLSpanElement>(null);
  const refocusJob=(jobId:string)=>{
    for(const delay of [300,900,1800,3000])focusTimeout(()=>{
      const root=anchorRef.current?.closest('.romdeck-root') as HTMLElement|null;
      const active=root?.ownerDocument.activeElement as HTMLElement|null;
      if(!root||(active&&root.contains(active)&&active.offsetParent))return;
      const card=root.querySelector<HTMLElement>(`[data-job-id="${jobId}"]`);
      focusControllerElement(card?.querySelector<HTMLElement>(ACTIONABLE)||root.querySelector<HTMLElement>('.romdeck-job-filters .romdeck-active'));
    },delay);
  };
  const [jobView,setView]=useState<JobView>(lastJobView);
  const setJobView=(value:JobView)=>{lastJobView=value;setView(value);};
  useEffect(()=>{
    let active=true;
    let handle: ReturnType<typeof setTimeout>;
    const update=async()=>{
      try { const rows=await readJobs(); if(active)setJobs(previous=>sameJobs(previous,rows)?previous:rows); }
      catch(e) { if(active)onError(errorText(e)); }
      finally { if(active)handle=setTimeout(update,2000); }
    };
    void update();
    return ()=>{active=false;clearTimeout(handle)};
  },[]);
  const jobCounts={active:jobs.filter(item=>['queued','running'].includes(item.state)).length,failed:jobs.filter(item=>['failed','cancelled','interrupted'].includes(item.state)).length,complete:jobs.filter(item=>item.state==='complete').length};
  const failedIds=jobs.filter(item=>['failed','cancelled','interrupted'].includes(item.state)).map(item=>item.id);
  // Ergonomics B11: failures can be put away (« Ranger »), one or all; the row stays under « Toutes ».
  const dismiss=(ids:string[])=>void perform(()=>rpc.dismissJobs(ids),ids.length>1?t('{n} échecs rangés',{ n: ids.length }):t('Échec rangé')).finally(()=>refocusJob(''));
  const visibleJobs=jobs.filter(item=>jobView==='all'||jobView==='active'&&['queued','running'].includes(item.state)||jobView==='failed'&&['failed','cancelled','interrupted'].includes(item.state)||jobView==='complete'&&item.state==='complete'||jobView==='attention'&&needsAttention(item,Date.now()/1000));
  return <><span ref={anchorRef} hidden />
          <h2>{t('Téléchargements et opérations')}</h2>
          <p className="romdeck-muted">{t('Vos téléchargements et installations. Une tâche interrompue peut être reprise ; elle revérifie sa source avant de repartir.')}</p>
          <div className="romdeck-job-summary"><div><strong>{jobCounts.active}</strong><span>{t('en cours')}</span></div><div><strong>{jobCounts.failed}</strong><span>{t('à corriger')}</span></div><div><strong>{jobCounts.complete}</strong><span>{t('terminées')}</span></div></div>
          {/* test console visual pass, 12/12/2026: « Toutes (58) » over 0 + 0 + 56; the two others were relaunched or put away. */}
          {jobs.length>jobCounts.active+jobCounts.failed+jobCounts.complete&&<small className="romdeck-muted">{t('« Toutes » compte aussi {n} opération(s) relancée(s) ou rangée(s)',{ n: jobs.length-jobCounts.active-jobCounts.failed-jobCounts.complete })}</small>}
          <Focusable className="romdeck-actions romdeck-job-filters" flow-children="row" aria-label={t('Filtrer les opérations')}>
            <Action className={jobView==='attention'?'romdeck-active':''} onClick={()=>setJobView('attention')}>{t('À suivre')}</Action>
            <Action className={jobView==='active'?'romdeck-active':''} onClick={()=>setJobView('active')}>{t('En cours ({n})', { n: jobCounts.active })}</Action>
            <Action className={jobView==='failed'?'romdeck-active':''} onClick={()=>setJobView('failed')}>{t('À corriger ({n})', { n: jobCounts.failed })}</Action>
            <Action className={jobView==='complete'?'romdeck-active':''} onClick={()=>setJobView('complete')}>{t('Terminées ({n})', { n: jobCounts.complete })}</Action>
            <Action className={jobView==='all'?'romdeck-active':''} onClick={()=>setJobView('all')}>{t('Toutes ({n})', { n: jobs.length })}</Action>
          </Focusable>
          {!!failedIds.length&&['attention','failed'].includes(jobView)&&<div className="romdeck-actions"><Action disabled={busy} onClick={()=>dismiss(failedIds.slice(0,64))}>{t('Ranger les échecs ({n})',{ n: failedIds.length })}</Action></div>}
          {visibleJobs.length===0 && <div className="romdeck-empty">{jobView==='attention'&&failedIds.length?t('Rien à suivre. {n} échec(s) plus ancien(s) attendent sous « À corriger » : les reprendre ou les ranger.',{ n: failedIds.length }):jobs.length?t('Aucune opération dans cette vue.'):t('Aucune opération récente.')}</div>}
          {visibleJobs.map(j=>{const message=jobDetailLabel((j.state==='retried'?j.detail:j.error||j.detail)||t('En attente')),summary=jobErrorSummary(message);
            return <div className={`romdeck-job romdeck-job-${j.state}`} key={j.id} data-job-id={j.id}><div className="romdeck-job-top"><strong>{jobKindLabel(j.kind)}</strong><span className="romdeck-job-state">{jobStatusLine(j.state,j.stage,j.progress)}</span></div>
            {jobIndeterminate(j.state,j.stage)
              ?<div className="romdeck-track romdeck-track-indeterminate"><div /></div>
              :<div className="romdeck-track"><div style={{width:`${Math.max(0,Math.min(100,j.progress))}%`}} /></div>}
            <small>{summary||message} · {relativeAge(Date.now()/1000-j.updated_at)}{['queued','running'].includes(j.state)&&!jobIndeterminate(j.state,j.stage)?` · ${t('phase {n} %',{n:Math.round(j.stage_progress)})}`:''}</small>
            {j.state==='complete'&&!!j.result?.save_snapshot&&<small className="romdeck-job-report">{t('{n} fichiers de sauvegarde copiés avant la mise à jour : {name} (données ROMDeck › save-snapshots)',{ n: j.result.save_snapshot_files||0, name: j.result.save_snapshot })}</small>}
            {j.state==='complete'&&j.result?.save_snapshot_state==='empty'&&<small className="romdeck-job-report">{t('Aucune sauvegarde de l’émulateur trouvée à copier avant la mise à jour')}</small>}
            {j.state==='complete'&&j.result?.save_snapshot_state==='skipped'&&<small className="romdeck-job-report">{t('Sauvegardes de l’émulateur non copiées avant la mise à jour : {reason}',{ reason: tx(j.result.save_snapshot_reason||'') })}</small>}
                        {!!j.report?.mismatch.length&&<small className="romdeck-job-report">{t('Fichiers modifiés depuis l’installation : {list}',{ list: j.report.mismatch.join(', ') })}</small>}
            {!!j.report?.missing.length&&<small className="romdeck-job-report">{t('Fichiers introuvables : {list}',{ list: j.report.missing.join(', ') })}</small>}
            {j.state==='complete'&&j.result?.rom_id&&<Action onClick={()=>void perform(()=>openRom(j.result!.rom_id!))}>{t('Ouvrir le jeu installé')}</Action>}
            {j.state==='complete'&&j.result?.emulator_system&&<Action onClick={()=>openSystem(j.result!.emulator_system!)}>{t('Ouvrir la configuration')} {j.result.adapter?emulatorLabel(j.result.adapter):t('émulateur')}</Action>}
            {j.recoverable&&<Action disabled={busy} onClick={()=>perform(()=>rpc.retry(j.id),t('Reprise revalidée et ajoutée à la file'))}>{recoveryLabel(j.kind)}</Action>}
            {['failed','cancelled','interrupted'].includes(j.state)&&<Action disabled={busy} onClick={()=>dismiss([j.id])}>{t('Ranger')}</Action>}
            {/* Audit U-08: a single A press cancelled a multi-GB download. The first press
                asks, the second (within 6 s) cancels; the files kept allow a resume. */}
            {(['queued','running'].includes(j.state)) && (cancelConfirm===j.id
              ?<Action className="romdeck-danger-action romdeck-job-cancel-confirm" onClick={()=>{setCancelConfirm('');void perform(()=>rpc.cancel(j.id),t('Annulation demandée · les fichiers déjà reçus sont gardés pour reprendre')).finally(()=>refocusJob(j.id));}}>{t('Confirmer l’annulation')}</Action>
              :<Action className="romdeck-job-cancel" onClick={()=>{setCancelConfirm(j.id);window.setTimeout(()=>{setCancelConfirm(value=>value===j.id?'':value);refocusJob(j.id);},6000);}}>{t('Annuler…')}</Action>)}</div>;})}
  </>;
}
