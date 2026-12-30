import { useEffect, useState } from 'react';
import { rpc, Config, EmulatorFrequency, EmulatorUpdateStatus } from './rpc';
import { Action } from './uiControls';
import { FilterRow, Toggle } from './pageParts';
import { emulatorEventLine, emulatorFrequency } from './emulatorUpdater';
import { t, tx } from './i18n';

/** Audit (08/12/2026: emulator updates stay automatic). « Mettre à jour les émulateurs
 *  automatiquement » and when ROMDeck looks; the emulators whose new version has not started once yet, each with
 *  « Revenir à la version précédente » (two presses, like ROMDeck's own rollback); the last history lines. */
export function EmulatorUpdatesPanel({ config, busy, perform, loadOverview, restoreFocus }: {
  config: Config | null; busy: boolean; perform: (action: () => Promise<string>) => Promise<unknown>;
  loadOverview: () => Promise<void>; restoreFocus: (className: string) => void;
}) {
  const [status, setStatus] = useState<EmulatorUpdateStatus | null>(null);
  const [armed, setArmed] = useState('');
  const reload = () => rpc.emulatorUpdateStatus().then(setStatus).catch(() => setStatus(null));
  useEffect(() => { void reload(); }, []);
  const automatic = config?.emulators_auto_update !== false;
  const frequency = emulatorFrequency(config?.emulators_update_frequency);
  const setAutomatic = (value: boolean) => void perform(async () => {
    // A file migrated from « off » has « never »: turning the updates on again looks at start, as before.
    if (value && frequency === 'never') await rpc.set('emulators_update_frequency', 'startup');
    await rpc.set('emulators_auto_update', value);
    await loadOverview();
    return value ? t('Émulateurs mis à jour automatiquement') : t('Mise à jour automatique des émulateurs désactivée');
  }).finally(() => restoreFocus('romdeck-emulators-auto-update'));
  const setFrequency = (value: EmulatorFrequency) => void perform(async () => {
    await rpc.set('emulators_update_frequency', value);
    await loadOverview();
    return frequencyLabel(value);
  }).finally(() => restoreFocus('romdeck-emulators-frequency-' + value));
  const rollback = (adapter: string) => void perform(async () => {
    setArmed('');
    await rpc.emulatorRollback(adapter);
    window.setTimeout(() => void reload(), 4000);
    return t('Retour à la version précédente lancé · sauvegardes copiées avant');
  }).finally(() => restoreFocus('romdeck-emulator-rollback-' + adapter));
  return <div className="romdeck-job romdeck-emulator-updates">
    <Toggle className="romdeck-emulators-auto-update" label={t('Mettre à jour les émulateurs automatiquement')}
      description={t('Jamais pendant un jeu : les émulateurs portables installés par ROMDeck et les émulateurs Flathub de l’utilisateur sont mis à jour, sauvegardes copiées avant. La version précédente est gardée jusqu’au premier lancement réussi de la nouvelle. Une version sans empreinte publiée (Dolphin, Ryubing, Eden, RetroArch) attend 48 h. Désactivé : les nouvelles versions sont seulement annoncées. Ceux d’EmuDeck restent à EmuDeck.')}
      checked={automatic} disabled={busy} onChange={setAutomatic}/>
    <FilterRow label={t('Vérifier les nouvelles versions')} className="romdeck-emulators-frequency">
      {(['startup', 'daily', 'never'] as EmulatorFrequency[]).map(option => <Action key={option} disabled={busy}
        className={`romdeck-emulators-frequency-${option}${frequency === option ? ' romdeck-active' : ''}`}
        onClick={() => { if (frequency !== option) setFrequency(option); }} selected={frequency === option}>{frequencyLabel(option)}</Action>)}
    </FilterRow>
    {status?.pending.map(row => <div key={row.adapter} className="romdeck-emulator-pending">
      <strong>{emulatorEventLine({ kind: 'update', label: row.label, from: row.from, to: row.to })}</strong>
      <small>{row.kind === 'flatpak'
        ? t('Version Flathub précédente {a} disponible : Flathub la renvoie sur demande', { a: row.from || '?' })
        : t('En attente d’un premier lancement réussi ({n} s de jeu par ROMDeck) · version {a} gardée', { n: status.confirm_seconds, a: row.from || '?' })}</small>
      {!row.can_rollback && row.reason && <small className="romdeck-muted">{tx(row.reason)}</small>}
      <div className="romdeck-actions">
        {armed !== row.adapter && <Action className={'romdeck-emulator-rollback-' + row.adapter} disabled={busy || !row.can_rollback}
          onClick={() => setArmed(row.adapter)}>{t('Revenir à la version précédente ({a})', { a: row.from || '?' })}</Action>}
        {armed === row.adapter && <Action className={'romdeck-emulator-rollback-confirm-' + row.adapter} disabled={busy || !row.can_rollback}
          onClick={() => rollback(row.adapter)}>{t('Confirmer le retour à {name} {a}', { name: row.label, a: row.from || '?' })}</Action>}
        {armed === row.adapter && <Action className={'romdeck-emulator-rollback-cancel-' + row.adapter} disabled={busy}
          onClick={() => { setArmed(''); restoreFocus('romdeck-emulator-rollback-' + row.adapter); }}>{t('Annuler')}</Action>}
      </div>
    </div>)}
    {Boolean(status?.history.length) && <small className="romdeck-muted">{t('Dernières mises à jour : {list}',
      { list: status!.history.slice(0, 5).map(event => emulatorEventLine(event)).join(' · ') })}</small>}
  </div>;
}

export function frequencyLabel(value: EmulatorFrequency): string {
  return value === 'daily' ? t('Une fois par jour') : value === 'never' ? t('Jamais (sur demande)') : t('À l’ouverture de ROMDeck (puis toutes les 6 h)');
}
