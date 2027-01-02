import { Navigation, QuickAccessTab } from '@decky/ui';
import { useEffect, useRef, useState } from 'react';
import { rpc, type KytyStatus } from './rpc';
import { language, t, tn, tx } from './i18n';
import { Action } from './uiControls';
import { DetailGroup } from './pageParts';
import { kytyNextStep, kytyNotes, kytyPreviewLines } from './kytyText';
import { firstFocusTarget, focusControllerElement, focusTimeout } from './controllerNavigation';

/** Kyty PS5-Native, offered as the player's choice (29/11/2026). Its own Decky plugin installs the emulator, sets the kernel and makes the Steam shortcuts
 *  of the PS5 games, as root and on the player's action; ROMDeck shows where things stand and, after a preview and a
 *  confirmation, asks Decky to install that plugin from one pinned release whose fingerprint it checked. Decky then shows its
 *  own confirmation and checks the fingerprint again. */
export function KytyBlock({ busy }: { busy: boolean }) {
  const [status, setStatus] = useState<KytyStatus | null>(null);
  const [preview, setPreview] = useState(false);
  const [message, setMessage] = useState('');
  const [working, setWorking] = useState(false);
  const [technical, setTechnical] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  // test console 29/11 (alpha.414): a failed read hid the whole card, and a refresh that changed nothing looked inert.
  const load = (announce = false) => rpc.kytyStatus().then((next) => {
    setStatus(next);
    if (announce) setMessage(t('État de Kyty relu à {a}', { a: new Date().toLocaleTimeString(language() === 'fr' ? 'fr-FR' : 'en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) }));
  }).catch((error: any) => { if (announce) setMessage(t('Lecture de l’état de Kyty impossible : {a}', { a: String(error?.message || error).slice(0, 120) })); });
  useEffect(() => { void load(); }, []);
  // test console 29/11 (alpha.414): « Installer Kyty PS5… » disappears when the preview opens, and the focus was lost with it.
  // Hand it to « Confirmer » (or back to the install button after « Annuler »), like the other previews of ROMDeck.
  const focusOn = (classes: string[]) => { for (const delay of [0, 100, 300]) focusTimeout(() => focusControllerElement(firstFocusTarget(box.current, classes)), delay); };
  if (!status) return null;
  const install = async () => {
    setWorking(true); setMessage(t('Vérification de l’archive du plugin Kyty…'));
    try {
      const release = await rpc.kytyCheckRelease();
      if (!release.ok || !release.url || !release.sha256) { setMessage(tx(release.error || '')); return; }
      const backend = (window as any).DeckyBackend;
      if (typeof backend?.call !== 'function') { setMessage(t('Decky ne permet pas l’installation d’un plugin depuis ici')); return; }
      // Decky's own installer (Decky 3: utilities/install_plugin): its confirmation window, its download, its fingerprint check.
      await backend.call('utilities/install_plugin', release.url, release.name, release.release, release.sha256, 0);
      setPreview(false);
      setMessage(t('Decky affiche sa confirmation : acceptez-la pour installer Kyty PS5. Ensuite, « Ouvrir Kyty PS5 ».'));
    } catch (error: any) {
      setMessage((String(error?.message || error) || t('Installation impossible')));
    } finally { setWorking(false); }
  };
  const open = () => {
    try { (window as any).DeckyPluginLoader?.deckyState?.setActivePlugin?.(status.pinned.name); } catch {}
    try { Navigation.OpenQuickAccessMenu(QuickAccessTab.Decky); } catch {}
  };
  const state = (ok: boolean, yes: string, no: string) => (ok ? '' : '· ') + (ok ? yes : no);
  return <div ref={box} className="romdeck-controller romdeck-kyty">
    <h4>{t('PlayStation 5')}</h4>{/* the emulator's name leaves the section title; it stays below, where it is chosen */}
    <small className="romdeck-muted">{t('Émulateur tiers, à installer seulement si vous le choisissez. ROMDeck ne fournit aucun jeu ni fichier PS5.')}</small>
    <small className="romdeck-kyty-state">{status.plugin_installed && status.emulator_installed ? t('Émulateur installé ({a})', { a: status.emulator_version || '?' }) : t('Émulateur pas encore installé')}</small>
    {kytyNotes(status).map(([key, values]) => <small key={key} className="romdeck-kyty-note">{'⚠ ' + t(key, values)}</small>)}
    {!!kytyNextStep(status) && <small className="romdeck-muted">{t(kytyNextStep(status))}</small>}
    {!status.plugin_installed && !preview && <Action okLabel={t('Installer')} className="romdeck-kyty-preview" disabled={busy || working} onClick={() => { setPreview(true); focusOn(['romdeck-kyty-install', 'romdeck-kyty-cancel']); }}>{t('Installer Kyty PS5…')}</Action>}
    {!status.plugin_installed && preview && <div className="romdeck-kyty-plan">
      {kytyPreviewLines(status).map(([key, values]) => <small key={key}>{t(key, values)}</small>)}
      <Action className="romdeck-kyty-install" disabled={busy || working} onClick={() => void install()}>{t('Confirmer : demander à Decky d’installer Kyty PS5')}</Action>
      <Action className="romdeck-kyty-cancel" disabled={working} onClick={() => { setPreview(false); focusOn(['romdeck-kyty-preview', 'romdeck-kyty-refresh']); }}>{t('Annuler')}</Action>
    </div>}
    {status.plugin_installed && <Action className="romdeck-kyty-open" disabled={busy} onClick={open}>{t('Ouvrir Kyty PS5')}</Action>}
    <Action className="romdeck-kyty-refresh" disabled={busy || working} onClick={() => { setMessage(t('Lecture de l’état de Kyty…')); void load(true); }}>{t('Actualiser l’état de Kyty')}</Action>
    <DetailGroup id="kyty" title={t('Détails techniques')} open={technical} onToggle={() => setTechnical(!technical)}>
      <small>{state(status.ps5_apu, t('Puce PS5 détectée (carte BC-250) : mode natif'), t('Pas de puce PS5 : Kyty utilisera son mode Vulkan, sans réglage du noyau'))}</small>
      <small>{state(status.plugin_installed, t('Plugin Kyty installé ({a})', { a: status.plugin_release || '?' }), t('Plugin Kyty absent'))}</small>
      {status.plugin_installed && <small>{state(status.emulator_installed, t('Émulateur installé ({a})', { a: status.emulator_version || '?' }), t('Émulateur pas encore installé'))}</small>}
      {status.kernel.map((row) => <small key={row.key}>{state(row.ok, t('{a} : appliqué', { a: tx(row.label) }), t('{a} : actuellement {b}', { a: tx(row.label), b: row.active || '?' }))}</small>)}
      {status.plugin_installed && <small>{t('Dossier des jeux : {a}', { a: status.games_dir }) + ' · ' + tn(status.games, '{n} jeu', '{n} jeux', { n: status.games })}</small>}
    </DetailGroup>
    {!!message && <small className="romdeck-kyty-message">{message}</small>}
  </div>;
}
