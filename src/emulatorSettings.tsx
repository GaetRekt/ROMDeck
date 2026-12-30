import { Fragment, useEffect, useRef, useState } from 'react';
import { rpc, EmulatorSettings, EmulatorSettingsPlan } from './rpc';
import { t, tx } from './i18n';
import { Action } from './uiControls';
import { focusControllerElement, focusTimeout } from './controllerNavigation';

/** Emulator settings of one console, with the controller only (24/11/2026: « configurer / gérer les conf des
 *  émulateurs depuis romdeck, 100 % à la manette »). A on a setting shows its next value; nothing is written until
 *  « Vérifier les changements » shows old → new and « Appliquer » confirms it (backend: emulator_settings.py). */
export function EmulatorSettingsBlock({ system, busy, perform }: {
  system: string;
  busy: boolean;
  perform: (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;
}) {
  const [emulators, setEmulators] = useState<EmulatorSettings[]>([]);
  const [pending, setPending] = useState<Record<string, Record<string, string>>>({});
  const [plan, setPlan] = useState<EmulatorSettingsPlan | null>(null);
  const [restore, setRestore] = useState<{ adapter: string; label: string; preview_token: string; files: { file: string }[] } | null>(null);
  const rootRef = useRef<HTMLDivElement>(null);
  const load = () => rpc.emulatorSettings(system).then(value => setEmulators(value.emulators)).catch(() => setEmulators([]));
  useEffect(() => { setPending({}); setPlan(null); setRestore(null); void load(); }, [system]);
  const focus = (className: string) => {
    for (const delay of [0, 120, 350]) focusTimeout(() => {
      const target = rootRef.current?.querySelector<HTMLElement>(`.${className}`);
      if (target) focusControllerElement(target);
    }, delay);
  };
  if (!emulators.length) return null;
  const cycle = (adapter: string, id: string) => {
    const emulator = emulators.find(item => item.adapter === adapter);
    const setting = emulator?.settings.find(item => item.id === id);
    if (!setting || !setting.choices.length) return;
    const shown = pending[adapter]?.[id] ?? setting.value;
    const index = setting.choices.findIndex(choice => choice.value === shown);
    const next = setting.choices[(index + 1) % setting.choices.length].value;
    setPending(current => {
      const mine = { ...(current[adapter] || {}) };
      if (next === setting.value) delete mine[id]; else mine[id] = next;
      return { ...current, [adapter]: mine };
    });
    setPlan(null);
  };
  return <div ref={rootRef} className="romdeck-emulator-settings">
    {emulators.map(emulator => {
      const mine = pending[emulator.adapter] || {};
      const count = Object.keys(mine).length;
      const shownPlan = plan?.adapter === emulator.adapter ? plan : null;
      const shownRestore = restore?.adapter === emulator.adapter ? restore : null;
      return <div className="romdeck-controller" key={emulator.adapter}>
        <h4>{t('Réglages de {name}', { name: emulator.label })}</h4>
        {!emulator.available && <small>{tx(emulator.reason)}</small>}
        {emulator.available && <>
          <small className="romdeck-muted">{t('A change la valeur ; rien n’est écrit avant « Appliquer ». Fermer l’émulateur avant d’appliquer.')}</small>
          {emulator.settings.map(setting => {
            const value = mine[setting.id];
            const label = value !== undefined ? setting.choices.find(choice => choice.value === value)?.label || value : setting.valueLabel;
            const advised = recommendedScale(setting.nativeHeight, screenHeight());
            return <Fragment key={setting.id}><Action className={`romdeck-emu-setting romdeck-emu-${emulator.adapter}-${setting.id}${value !== undefined ? ' romdeck-active' : ''}`}
              disabled={busy} onClick={() => cycle(emulator.adapter, setting.id)}>
              {t('{a} : {b}', { a: t(setting.label), b: tx(label) })}{value !== undefined ? ' •' : ''}</Action>
              {/* Console review, 12/12/2026, point 18: the first scale that reaches this screen's height. */}
              {advised && <small className="romdeck-muted romdeck-emu-advised">{t('Conseillé pour cet écran ({h}p) : {c}', { h: advised.height, c: tx(setting.choices.find(choice => choice.value === String(advised.scale))?.label || `${advised.scale}×`) })}</small>}
            </Fragment>;
          })}
          {count > 0 && !shownPlan && <div className="romdeck-actions">
            <Action className={`romdeck-emu-check-${emulator.adapter}`} disabled={busy} onClick={() => void perform(async () => {
              const value = await rpc.emulatorSettingsPreview(emulator.adapter, mine);
              setPlan(value);
              focus(value.allowed ? `romdeck-emu-apply-${emulator.adapter}` : `romdeck-emu-cancel-${emulator.adapter}`);
              return value.allowed ? t('Vérifier puis appliquer') : tx(value.reason);
            })}>{t('Vérifier les changements ({n})', { n: count })}</Action>
            <Action className={`romdeck-emu-cancel-${emulator.adapter}`} disabled={busy} onClick={() => { setPending(current => ({ ...current, [emulator.adapter]: {} })); setPlan(null); focus(`romdeck-emu-${emulator.adapter}-${emulator.settings[0]?.id}`); }}>{t('Annuler les changements')}</Action>
          </div>}
          {shownPlan && <div className={shownPlan.allowed ? 'romdeck-msg' : 'romdeck-error'}>
            {shownPlan.changes.map(change => <small key={change.id}>{t('{a} : {b}', { a: t(change.label), b: `${tx(change.from)} → ${tx(change.to)}` })}</small>)}
            {!shownPlan.allowed && <small>{tx(shownPlan.reason)}</small>}
            <small>{t('Le fichier de réglages est copié avant d’être modifié ; « Rétablir » le remet comme avant ROMDeck.')}</small>
            <div className="romdeck-actions">
              {shownPlan.allowed && <Action className={`romdeck-primary-action romdeck-emu-apply-${emulator.adapter}`} disabled={busy} onClick={() => void perform(async () => {
                const result = await rpc.emulatorSettingsApply(emulator.adapter, shownPlan.preview_token);
                setPlan(null); setPending(current => ({ ...current, [emulator.adapter]: {} })); await load();
                focus(`romdeck-emu-${emulator.adapter}-${emulator.settings[0]?.id}`);
                return t('{n} réglage(s) de {name} enregistré(s)', { n: result.changed, name: emulator.label });
              })}>{t('Appliquer')}</Action>}
              <Action className={`romdeck-emu-cancel-${emulator.adapter}`} disabled={busy} onClick={() => { setPlan(null); focus(`romdeck-emu-check-${emulator.adapter}`); }}>{t('Retour')}</Action>
            </div>
          </div>}
          {emulator.backup && !shownRestore && <Action className={`romdeck-emu-restore-${emulator.adapter}`} disabled={busy} onClick={() => void perform(async () => {
            const value = await rpc.emulatorSettingsRestorePreview(emulator.adapter);
            if (!value.allowed) return tx(value.reason);
            setRestore(value); focus(`romdeck-emu-restore-cancel-${emulator.adapter}`);
            return t('Confirmez pour rétablir');
          })}>{t('Rétablir les réglages d’avant ROMDeck')}</Action>}
          {shownRestore && <div className="romdeck-msg">
            <small>{t('{files} redeviendra comme avant le premier changement fait par ROMDeck. L’état actuel est copié avant.', { files: shownRestore.files.map(item => item.file).join(', ') })}</small>
            <div className="romdeck-actions">
              <Action className={`romdeck-danger-action romdeck-emu-restore-confirm-${emulator.adapter}`} disabled={busy} onClick={() => void perform(async () => {
                await rpc.emulatorSettingsRestore(emulator.adapter, shownRestore.preview_token);
                setRestore(null); await load(); focus(`romdeck-emu-${emulator.adapter}-${emulator.settings[0]?.id}`);
                return t('Réglages de {name} rétablis', { name: emulator.label });
              })}>{t('Confirmer le rétablissement')}</Action>
              <Action className={`romdeck-emu-restore-cancel-${emulator.adapter}`} disabled={busy} onClick={() => { setRestore(null); focus(`romdeck-emu-restore-${emulator.adapter}`); }}>{t('Annuler')}</Action>
            </div>
          </div>}
        </>}
      </div>;
    })}
  </div>;
}

/** The screen's height in pixels (Steam's window on the television), 0 when unknown. */
export function screenHeight(): number {
  try { return Math.round(Number(window.screen?.height || 0) * Number(window.devicePixelRatio || 1)); } catch { return 0; }
}

/** The smallest internal scale whose picture is at least as tall as the screen (Dolphin 528 → 3× for 1080p). */
export function recommendedScale(native: number | undefined, height: number): { scale: number; height: number } | null {
  if (!native || native <= 0 || !height || height < 240 || height > 4320) return null;
  return { scale: Math.min(6, Math.max(1, Math.ceil(height / native))), height };
}
