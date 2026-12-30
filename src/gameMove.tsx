import { useState } from 'react';
import { rpc, GameMovePreview } from './rpc';
import { Action } from './uiControls';
import { prettyBytes } from './pageParts';
import { t, tx } from './i18n';

/** Audit 422/423: move an installed game to another configured folder (another disk). Three steps, each one press:
 *  « Déplacer vers un autre dossier… » lists the other game folders with their free space; choosing one shows what
 *  moves and asks to confirm; the move then runs as a task (copy, SHA-256 check, switch, originals removed). */
export function GameMove({ romId, busy, perform, onStarted }: {
  romId: string; busy: boolean; perform: (action: () => Promise<string>) => Promise<unknown>; onStarted: () => void;
}) {
  const [plan, setPlan] = useState<GameMovePreview | null>(null);
  const [chosen, setChosen] = useState<GameMovePreview | null>(null);
  const close = () => { setPlan(null); setChosen(null); };
  if (!plan) return <Action className="romdeck-move-preview" disabled={busy} onClick={() => void perform(async () => {
    const value = await rpc.gameMovePreview(romId, '');
    setPlan(value);
    if (value.blockers.length) throw new Error(tx(value.blockers[0]));
    return t('Choisissez le dossier de destination');
  })}>{t('Déplacer vers un autre dossier…')}<br /><small>{t('Vers un autre disque, sans rien perdre : copie vérifiée avant de retirer l’original')}</small></Action>;
  if (!chosen) return <div className="romdeck-move">
    <small>{t('Taille à déplacer : {size} · {n} élément(s)', { size: prettyBytes(plan.size), n: plan.files })}</small>
    {plan.blockers.map(item => <small key={item}>{tx(item)}</small>)}
    <div className="romdeck-actions">
      {plan.targets.map(target => <Action key={target.root} className="romdeck-move-target" disabled={busy || !target.enough} onClick={() => void perform(async () => {
        const value = await rpc.gameMovePreview(romId, target.root);
        if (!value.allowed) throw new Error(tx(value.blockers[0] || t('Déplacement refusé')));
        setChosen(value);
        return t('Vérifiez puis confirmez le déplacement');
      })}>{target.root}<br /><small>{target.enough ? t('{free} libres', { free: prettyBytes(target.free) }) : !target.writable ? t('Dossier non modifiable') : t('Espace insuffisant : {free} libres', { free: prettyBytes(target.free) })}</small></Action>)}
      <Action className="romdeck-move-cancel" disabled={busy} onClick={close}>{t('Annuler')}</Action>
    </div>
  </div>;
  return <div className="romdeck-move">
    <p>{t('Déplacer {size} de {from} vers {to}. Le jeu reste dans la bibliothèque et son raccourci Steam continue de fonctionner ; l’original n’est retiré qu’après vérification de la copie.', { size: prettyBytes(chosen.size), from: chosen.source_root, to: chosen.target || '' })}</p>
    {chosen.games.length > 1 && <small>{t('Les {n} disques du jeu et sa liste de disques sont déplacés ensemble.', { n: chosen.games.length - 1 })}</small>}
    <div className="romdeck-actions">
      <Action className="romdeck-move-cancel" disabled={busy} onClick={close}>{t('Annuler')}</Action>
      <Action className="romdeck-move-confirm" disabled={busy} onClick={() => void perform(async () => {
        await rpc.gameMove(romId, chosen.target || '', chosen.preview_token);
        close(); onStarted();
        return t('Déplacement lancé · suivi dans Téléchargements');
      })}>{t('Confirmer le déplacement')}</Action>
    </div>
  </div>;
}
