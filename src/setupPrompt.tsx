import { Focusable } from '@decky/ui';
import { useEffect, useRef, useState } from 'react';
import { rpc, AutopilotPreview, SetupArrival } from './rpc';
import { Action } from './uiControls';
import { focusControllerElement, focusTimeout } from './controllerNavigation';
import { mainRunningAppId } from './steamInternals';
import { stepLine } from './autopilotPanel';
import { EMULATOR_NAMES } from './emulatorNames';
import { t, tn } from './i18n';

/** 19/12/2026: after a scan that found games of a console without an emulator, ROMDeck asks once « Configurer
 *  maintenant / Pas maintenant ». The focus starts on « Pas maintenant »; B cancels (asked again after the next scan
 *  only); « Pas maintenant » is kept for that console. Never while a game runs. */
export const SETUP_POLL_MS = 4000;

type Offer = { system: string; label: string; games: number; arrivals: SetupArrival[] };

/** 30/12/2026 (field report, 14:25): the notice named MSX only, although Game Boy games had arrived too. One line per
 *  console that got new games, with what ROMDeck did for it. */
export function arrivalLine(item: SetupArrival): string {
  const games = tn(item.games, '{n} jeu', '{n} jeux');
  switch (item.status) {
    case 'configured': {
      const emulator = item.adapter ? EMULATOR_NAMES[item.adapter] || item.adapter : '';
      return t('{c} ({g}) : émulateur réglé automatiquement{e}, prête à jouer', { c: item.label, g: games, e: emulator ? ` (${emulator})` : '' });
    }
    case 'ready': return t('{c} ({g}) : prête à jouer', { c: item.label, g: games });
    case 'to_configure': return t('{c} ({g}) : émulateur installé, à configurer dans la console', { c: item.label, g: games });
    default: return t('{c} ({g}) : aucun émulateur installé', { c: item.label, g: games });
  }
}

export function SetupPrompt({ openSystem }: { openSystem: (system: string) => void }) {
  const [offer, setOffer] = useState<Offer | null>(null);
  const [plan, setPlan] = useState<AutopilotPreview | null>(null);
  const laterRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    let live = true, timer = 0;
    const look = async () => {
      if (!live) return;
      if (!offer && mainRunningAppId() === 0) {
        const found = await rpc.setupSuggestion().catch(() => null);
        if (live && found?.system) setOffer({ system: found.system, label: found.label || found.system, games: Number(found.games || 0), arrivals: Array.isArray(found.arrivals) ? found.arrivals : [] });
      }
      if (live) timer = window.setTimeout(look, SETUP_POLL_MS);
    };
    timer = window.setTimeout(look, 1500);
    return () => { live = false; window.clearTimeout(timer); };
  }, [offer]);
  // What « Configurer maintenant » will do (the console's own « Préparer », read only): shown before the press.
  useEffect(() => {
    setPlan(null);
    if (!offer) return;
    let live = true;
    void rpc.previewAutopilot(offer.system).then(value => { if (live) setPlan(value); }).catch(() => null);
    return () => { live = false; };
  }, [offer?.system]);
  useEffect(() => {
    if (!offer) return;
    for (const delay of [0, 100, 300]) focusTimeout(() => focusControllerElement(laterRef.current?.querySelector<HTMLElement>('.romdeck-setup-later') || null), delay);
  }, [offer?.system]);
  if (!offer) return null;
  /** Field report of 30/12/2026, 14:25: « Configurer maintenant » opened the console page, where « Préparer… » and
   *  « Confirmer… » were still needed. The press is the confirmation of the plan shown above it: the preparation starts at
   *  once (a fresh preview, the same job as the console's « Préparer »), then the console page shows it. */
  const configure = async (system: string) => {
    try {
      const fresh = await rpc.previewAutopilot(system);
      if (fresh.preview_token && fresh.steps.length) await rpc.startAutopilot(fresh.preview_token);
    } catch { /* the console page says what is left */ }
    openSystem(system);
  };
  const answer = (choice: 'configure' | 'later' | 'cancel') => {
    const system = offer.system;
    setOffer(null);
    void rpc.answerSetupSuggestion(system, choice).catch(() => null);
    if (choice === 'configure') void configure(system);
  };
  const others = offer.arrivals.filter(item => item.system !== offer.system);
  const steps = plan?.preview_token ? plan.steps.filter(step => step.system === offer.system) : [];
  return <div className="romdeck-launch-overlay" role="dialog" aria-modal="true" aria-label={t('Configurer un émulateur')}>
    <Focusable className="romdeck-launch-dialog romdeck-setup-prompt" ref={laterRef as any} flow-children="column" onCancelButton={() => answer('cancel')}>
      <div className="romdeck-launch-heading"><div><div className="romdeck-eyebrow">{t('Nouveaux jeux trouvés')}</div><h2>{offer.label}</h2></div></div>
      <p>{tn(offer.games, '{n} jeu de cette console a été trouvé, mais aucun émulateur ne la lance encore.', '{n} jeux de cette console ont été trouvés, mais aucun émulateur ne la lance encore.')}</p>
      {!!steps.length && <p className="romdeck-muted romdeck-setup-plan">{t('« Configurer maintenant » va :')} {steps.map(stepLine).join(' · ')}</p>}
      {!!others.length && <div className="romdeck-setup-arrivals"><b>{t('Aussi trouvés :')}</b><ul>{others.map(item => <li key={item.system}>{arrivalLine(item)}</li>)}</ul></div>}
      <div className="romdeck-actions">
        <Action className="romdeck-setup-later" onClick={() => answer('later')}>{t('Pas maintenant')}</Action>
        <Action className="romdeck-setup-now" onClick={() => answer('configure')}>{t('Configurer maintenant')}</Action>
      </div>
    </Focusable>
  </div>;
}
