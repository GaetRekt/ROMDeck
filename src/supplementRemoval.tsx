import { useState } from 'react';
import { rpc, GameSupplementRemoval, GameSupplements } from './rpc';
import { Action } from './uiControls';
import { prettyBytes } from './pageParts';
import { t, tx } from './i18n';

/** Updates and DLC ROMDeck put in Eden for this game, each with « Retirer d'Eden » (24/11/2026: « défaire les
 *  essais une fois finis »). A preview first: what goes (the files ROMDeck wrote, the key lines it added), what stays;
 *  then one confirmation; the removal runs as a task that checks every file before the first one goes. */
export function RomdeckInstalledSupplements({ romId, items, busy, perform, restoreFocus, onQueued }: {
  romId: string; items: NonNullable<GameSupplements['romdeck_installed']>; busy: boolean;
  perform: (action: () => Promise<string>) => Promise<unknown>; restoreFocus: (className: string) => void; onQueued: () => void;
}) {
  const [plan, setPlan] = useState<(GameSupplementRemoval & { id: string; romId: string }) | null>(null);
  if (!items.length) return null;
  const mine = plan?.romId === romId ? plan : null;
  return <div className="romdeck-game-supplements-installed">
    <h4>{t('Installés par ROMDeck dans Eden')}</h4>
    {items.map(item => <Action key={item.supplement_id} className="romdeck-game-supplement-remove-preview" disabled={busy}
      onClick={() => perform(async () => {
        const preview = await rpc.gameSupplementRemovePreview(romId, item.supplement_id);
        setPlan({ ...preview, id: item.supplement_id, romId });
        restoreFocus(preview.allowed ? 'romdeck-game-supplement-remove' : 'romdeck-game-supplement-remove-cancel');
        return preview.allowed ? t('Vérifié : confirmer pour retirer') : (preview.blockers.map(tx).join(t(' ; ')) || t('Retrait impossible'));
      })}>
      <span className="romdeck-lobby-name">{t('Retirer d’Eden : {name}', { name: `${item.kind === 'dlc' ? t('DLC') : t('Mise à jour')}${item.version ? ' ' + item.version : ''}` })}</span>
      {!!item.file && <small className="romdeck-lobby-detail">{item.file}</small>}
    </Action>)}
    {mine && <div className="romdeck-store-preflight">
      <strong>{t('Retirer d’Eden : {name}', { name: `${mine.kind === 'dlc' ? t('DLC') : t('Mise à jour')}${mine.version ? ' ' + mine.version : ''}` })}</strong>
      <small>{t('{n} fichier(s), {size} · {k} clé(s) ajoutée(s) par ROMDeck · le jeu et vos fichiers ne sont pas touchés',
        { n: mine.files.length, size: prettyBytes(mine.bytes), k: mine.keys.length })}</small>
      {mine.blockers.map(item => <div className="romdeck-error" key={item}>{tx(item)}</div>)}
      {mine.notices.map(item => <small key={item}>{tx(item)}</small>)}
      <div className="romdeck-actions">
        {mine.allowed && <Action className="romdeck-game-supplement-remove" disabled={busy} onClick={() => perform(async () => {
          await rpc.gameSupplementRemove(romId, mine.id, mine.preview_token);
          setPlan(null); onQueued();
          return t('Retrait lancé · suivez-le dans Téléchargements');
        })}>{t('Retirer d’Eden')}</Action>}
        <Action className="romdeck-game-supplement-remove-cancel" disabled={busy}
          onClick={() => { setPlan(null); restoreFocus('romdeck-game-supplements-load'); }}>{t('Annuler')}</Action>
      </div>
    </div>}
  </div>;
}
