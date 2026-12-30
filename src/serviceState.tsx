import { PanelSection, PanelSectionRow } from '@decky/ui';
import { useState } from 'react';
import type { ServiceStatus } from './rpc';
import { t, tx } from './i18n';
import { PanelButton } from './uiControls';

/** Audit (07/12/2026): the quick access panel while the backend is starting or could not start.
 *  It shows the readable message, the technical detail, and « Réessayer » instead of a blank panel. */
export function ServiceUnavailablePanel({ status, onRetry }: { status: ServiceStatus; onRetry: () => Promise<void> }) {
  const [busy, setBusy] = useState(false);
  // Console design pass (9 December 2026): no section title repeating the panel title « ROMDeck ».
  return <PanelSection>
    <PanelSectionRow><div className="romdeck-service-state" role="status" aria-live="polite" style={{ padding: 10, fontSize: 16 }}>
      <b>{status.state === 'starting' ? t('Démarrage de ROMDeck…') : t('ROMDeck n’a pas démarré')}</b><br/>
      <span>{tx(status.message)}</span>
      {status.detail && <><br/><span style={{ opacity: .75, wordBreak: 'break-word' }}>{status.detail}</span></>}
    </div></PanelSectionRow>
    {status.state === 'error' && <PanelSectionRow>
      <PanelButton layout="below" disabled={busy || !status.retryable} onClick={async () => {
        setBusy(true);
        try { await onRetry(); } finally { setBusy(false); }
      }}>{t('Réessayer')}</PanelButton>
    </PanelSectionRow>}
  </PanelSection>;
}
