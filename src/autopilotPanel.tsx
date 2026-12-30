import { Focusable } from '@decky/ui';
import { useCallback, useEffect, useState } from 'react';
import { rpc, AutopilotPreview, GameAutofix, SystemStatus, SystemsStatus } from './rpc';
import { Action, PanelButton } from './uiControls';
import { EMULATOR_NAMES } from './emulatorNames';
import { prettyBytes } from './pageParts';
import { errorText } from './jobLabels';
import { t, tn, tx } from './i18n';

/** 25/12/2026: one readable status per console with games, a fix button on each,
 *  and « Tout préparer », which shows what it will install and configure before the player confirms it once. */
export const AUTOPILOT_BUSY_POLL_MS = 4000;

export function fixLabel(item: SystemStatus): string {
  switch (item.fix.kind) {
    case 'prepare': return item.emulator ? t('Installer et configurer') : t('Configurer');
    case 'open_bios': return t('Ajouter le BIOS');
    case 'open_system': return t('Ouvrir la console');
    case 'retry': return t('Réessayer');
    case 'downloads': return t('Voir la progression');
    default: return '';
  }
}

function emulatorName(adapter?: string): string {
  return adapter ? EMULATOR_NAMES[adapter] || adapter : '';
}

export function stepLine(step: AutopilotPreview['steps'][number]): string {
  if (step.action === 'install') {
    const details = [step.source, step.version, step.size ? prettyBytes(step.size) : ''].filter(Boolean).join(' · ');
    return t('{c} : installer {e}', { c: step.label, e: emulatorName(step.emulator) || t('l’émulateur') }) + (details ? ` (${details})` : '');
  }
  return t('{c} : configurer l’émulateur déjà installé', { c: step.label });
}

export function AutopilotPanel({ busy, perform, openSystem, openDownloads }: {
  busy: boolean;
  perform: (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;
  openSystem: (system: string) => void;
  openDownloads: () => void;
}) {
  const [status, setStatus] = useState<SystemsStatus | null>(null);
  const [plan, setPlan] = useState<AutopilotPreview | null>(null);
  const [failed, setFailed] = useState('');
  const load = useCallback(async () => {
    try { setStatus(await rpc.systemsStatus()); setFailed(''); }
    catch (error) { setFailed(errorText(error)); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  // While a console is being prepared, its line follows the job; nothing is polled otherwise.
  const preparing = status?.summary.busy || 0;
  useEffect(() => {
    if (!preparing) return;
    const timer = window.setTimeout(() => void load(), AUTOPILOT_BUSY_POLL_MS);
    return () => window.clearTimeout(timer);
  }, [preparing, status, load]);
  const preview = (system = '') => perform(async () => {
    const value = await rpc.previewAutopilot(system);
    setPlan(value);
    return value.preview_token ? t('Vérifiez puis confirmez la préparation') : t('Rien à préparer automatiquement');
  });
  const confirm = () => perform(async () => {
    const token = plan?.preview_token || '';
    setPlan(null);
    await rpc.startAutopilot(token);
    await load();
    return t('Préparation lancée : suivez-la dans Téléchargements');
  });
  const fix = (item: SystemStatus) => {
    const kind = item.fix.kind;
    if (kind === 'prepare') return void preview(item.system);
    if (kind === 'open_system' || kind === 'open_bios') return openSystem(item.system);
    if (kind === 'downloads') return openDownloads();
    if (kind === 'retry' && item.fix.job_id) return void perform(async () => { await rpc.retry(item.fix.job_id!); await load(); return t('Nouvel essai lancé'); });
  };
  if (!status && !failed) return null;
  const items = status?.systems || [];
  const attention = items.filter(item => item.status !== 'ready' && item.status !== 'unverified');
  const ready = items.filter(item => item.status === 'ready' || item.status === 'unverified');
  return <div className="romdeck-autopilot romdeck-notice">
    <div className="romdeck-filter-toolbar"><div><strong>{t('Préparation automatique')}</strong>
      {status && <span>{t('{a} console(s) prête(s) sur {b}', { a: status.summary.ready, b: status.summary.systems })}</span>}</div></div>
    {failed && <p className="romdeck-error">{tx(failed)}</p>}
    <Focusable className="romdeck-actions" flow-children="row">
      {!!status?.summary.preparable && !plan && <Action className="romdeck-autopilot-all" disabled={busy} onClick={() => void preview('')}>{t('Tout préparer')}</Action>}
      <Action className="romdeck-autopilot-refresh" disabled={busy} onClick={() => void load()}>{t('Revérifier')}</Action>
    </Focusable>
    {plan && <div className="romdeck-autopilot-plan">
      {!!plan.steps.length && <><b>{t('ROMDeck va :')}</b><ul>{plan.steps.map(step => <li key={step.system + step.action}>{stepLine(step)}</li>)}</ul></>}
      {plan.place_bios && <p className="romdeck-muted">{t('Les BIOS déjà présents dans vos dossiers et reconnus par leur contenu seront mis sous le nom attendu ; aucun fichier n’est déplacé ni remplacé.')}</p>}
      {!!plan.manual.length && <><b>{t('À faire par vous :')}</b><ul>{plan.manual.map(item => <li key={item.system}>{item.label} · {tx(item.message)}{item.missing_bios.length ? ` (${item.missing_bios.join(', ')})` : ''}</li>)}</ul></>}
      <Focusable className="romdeck-actions" flow-children="row">
        {!!plan.preview_token && <Action className="romdeck-autopilot-confirm" disabled={busy} onClick={() => void confirm()}>{t('Confirmer la préparation')}</Action>}
        <Action className="romdeck-autopilot-cancel" disabled={busy} onClick={() => setPlan(null)}>{t('Annuler')}</Action>
      </Focusable>
    </div>}
    {attention.map(item => <Focusable key={item.system} className={`romdeck-autopilot-row romdeck-autopilot-${item.status}`} flow-children="row">
      <div><b>{item.label}</b> · {tn(item.games, '{n} jeu', '{n} jeux')}<br/>
        <small>{tx(item.message)}{item.status === 'busy' && item.progress ? ` · ${Math.round(item.progress)} %` : ''}</small>
        {!!item.missing_bios.length && <><br/><small>{item.bios_one_suffices ? t('Un de ces fichiers suffit :') : t('Fichiers attendus :')} {item.missing_bios.join(', ')}</small></>}
        {!!item.error && <><br/><small className="romdeck-error-tech">{tx(item.error)}</small></>}
      </div>
      {item.fix.kind !== 'none' && <Action className="romdeck-autopilot-fix" disabled={busy} onClick={() => fix(item)}>{fixLabel(item)}</Action>}
    </Focusable>)}
    {!!ready.length && <p className="romdeck-muted">{t('Prêtes : {list}', { list: ready.map(item => item.label).join(', ') })}</p>}
  </div>;
}

/** What « Réparer » did and what is left, in one readable line per point. */
export function autofixLines(result: GameAutofix): string[] {
  const lines: string[] = [];
  if (result.repaired.includes('rom_relinked')) lines.push(t('Fichier du jeu retrouvé et relié (copie identique)'));
  if (result.repaired.includes('emulator_configured')) lines.push(t('Émulateur installé configuré pour cette console'));
  for (const item of result.remaining) lines.push(tx(item.action || item.detail));
  if (!lines.length) lines.push(result.launchable ? t('Rien à réparer : le jeu est prêt') : t('Aucune réparation automatique possible : ouvrez la fiche du jeu'));
  else if (result.launchable && !result.remaining.length) lines.push(t('Le jeu est prêt à être relancé'));
  return lines;
}

/** Quick Access panel, under a failed launch notice: the safe repairs, then what is left to do. */
export function LaunchRepairButton({ romId, small }: { romId: string; small: React.CSSProperties }) {
  const [state, setState] = useState<{ running: boolean; lines: string[] }>({ running: false, lines: [] });
  useEffect(() => setState({ running: false, lines: [] }), [romId]);
  const run = () => {
    setState({ running: true, lines: [] });
    void rpc.autofixGame(romId).then(result => setState({ running: false, lines: autofixLines(result) }))
      .catch(error => setState({ running: false, lines: [errorText(error)] }));
  };
  return <PanelButton layout="below" okLabel={t('Réparer')} disabled={state.running} onClick={run}>
    {state.running ? t('Réparation en cours…') : t('Réparer automatiquement')}
    {state.lines.map(line => <span key={line}><br/><small style={small}>{line}</small></span>)}
  </PanelButton>;
}
