import { useEffect, useState } from 'react';
import { rpc, GamePatchList } from './rpc';
import { Action } from './uiControls';
import { DetailGroup } from './pageParts';
import { t, tn } from './i18n';

export const PATCH_CONSOLES = ['ps3', 'xbox360'];

/** 21/12/2026: « Correctifs de ce jeu » on a PS3 or Xbox 360 game page. The list is read when the fold opens; the PS3
 *  list is downloaded only by « Chercher les correctifs ». Every patch is off until the player turns it on, and turning it off
 *  gives the emulator's settings file back as it was. */
export function GamePatches({ romId, busy, perform, open, onToggle }: { romId: string; busy: boolean;
  perform: (fn: () => Promise<unknown>, success?: string) => Promise<unknown>; open: boolean; onToggle: (id: string) => void }) {
  const [list, setList] = useState<GamePatchList | null>(null);
  useEffect(() => {
    if (!open) return;
    let active = true;
    setList(null);
    rpc.gamePatches(romId).then(value => { if (active) setList(value); }).catch(() => { if (active) setList({ supported: false, console: '', serial: '', patches: [] }); });
    return () => { active = false; };
  }, [romId, open]);
  const on = list?.patches.filter(patch => patch.enabled).length ?? 0;
  return <DetailGroup id="patches" title={t('Correctifs de ce jeu')} summary={on ? tn(on, '{n} activé', '{n} activés') : ''} open={open} onToggle={onToggle}>
    {list === null && <div className="romdeck-empty">{t('Lecture des correctifs…')}</div>}
    {list?.reason === 'serial' && <small className="romdeck-muted">{t('Numéro de série du jeu introuvable : aucun correctif ne peut lui être associé.')}</small>}
    {list && !list.reason && list.supported && <>
      <small className="romdeck-muted">{t('Numéro de série : {s}', { s: list.serial })}{list.appVersion ? ' · ' + t('version {v}', { v: list.appVersion }) : ''}</small>
      {list.list === 'none' && list.canDownload && <small className="romdeck-muted">{t('Aucune liste de correctifs sur cette console. « Chercher les correctifs » la télécharge depuis la source officielle de l’émulateur.')}</small>}
      {list.list !== 'none' && list.patches.length === 0 && <small className="romdeck-muted">{t('Aucun correctif connu pour ce jeu.')}</small>}
      {list.patches.map(patch => <div className="romdeck-job romdeck-game-patch" key={patch.id}>
        <Action className="romdeck-game-patch-toggle" selected={patch.enabled} disabled={busy}
          okLabel={patch.enabled ? t('Désactiver') : t('Activer')}
          onClick={() => void perform(async () => {
            const next = await rpc.setGamePatch(romId, patch.id, !patch.enabled); setList(next);
            return patch.enabled ? t('Correctif désactivé · réglages remis comme avant') : t('Correctif activé pour la prochaine partie');
          })}>{patch.name} · {patch.enabled ? t('Activé') : t('Désactivé')}</Action>
        {!!patch.author && <small>{t('Par {a}', { a: patch.author })}</small>}
        {!patch.forVersion && <small className="romdeck-muted">{t('Prévu pour une autre version du jeu ({v})', { v: patch.versions.join(', ') })}</small>}
        {!!patch.notes && <small className="romdeck-muted">{patch.notes}</small>}
      </div>)}
      {list.canDownload
        ? <small className="romdeck-muted">{t('Source : wiki de l’émulateur, licence {l}, auteurs indiqués sous chaque correctif. Tout correctif est désactivé par défaut ; le désactiver rend le fichier de réglages tel qu’il était.', { l: list.licence || '' })}</small>
        : <small className="romdeck-muted">{t('Les correctifs de cette console ne sont pas téléchargés : leur source ne publie pas de licence. Ceux déjà placés dans le dossier « patches » de l’émulateur sont proposés ici.')}</small>}
      <small className="romdeck-muted">{t('Packs de textures : non proposés, le catalogue n’en décrit pas encore.')}</small>
      <div className="romdeck-actions">
        {list.canDownload && <Action className="romdeck-game-patches-refresh" disabled={busy} onClick={() => void perform(async () => {
          const next = await rpc.refreshGamePatches(romId); setList(next);
          return tn(next.patches.length, '{n} correctif pour ce jeu', '{n} correctifs pour ce jeu');
        })}>{t('Chercher les correctifs')}</Action>}
        {!list.canDownload && <Action className="romdeck-game-patches-refresh" disabled={busy} onClick={() => void perform(async () => {
          const next = await rpc.gamePatches(romId); setList(next);
          return tn(next.patches.length, '{n} correctif pour ce jeu', '{n} correctifs pour ce jeu');
        })}>{t('Relire le dossier des correctifs')}</Action>}
      </div>
    </>}
  </DetailGroup>;
}
