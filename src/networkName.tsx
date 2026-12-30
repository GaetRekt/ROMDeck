import { useEffect, useState } from 'react';
import qrcode from 'qrcode-generator';
import { rpc, Config } from './rpc';
import { Action } from './uiControls';
import { Text } from './pageParts';
import { pollEvery } from './phonePoll';
import { t, tx } from './i18n';

/** Nintendo face buttons (test console, 23/11/2026: « A » went back to Mario Kart 8 Deluxe's title screen). « label »: the
 *  pad's A is the console's A; « position »: Nintendo's layout, A on the east button. Eden, Azahar and melonDS, for a
 *  game whose buttons were not swapped by the player; applied at the next controller preparation. */
export function NintendoButtons({ config, busy, perform, loadOverview, restoreFocus, emudeck = false }: {
  config: Config | null; busy: boolean; perform: (action: () => Promise<string>) => Promise<unknown>;
  loadOverview: () => Promise<void>; restoreFocus: (className: string) => void; emudeck?: boolean;
}) {
  const value = config?.nintendo_buttons === 'position' ? 'position' : 'label';
  return <div className="romdeck-job romdeck-nintendo-buttons"><strong>{t('Boutons Nintendo (Switch, 3DS, DS)')}</strong>
    <small>{value === 'label'
      ? t('Le A de la manette est le A de la console, comme écrit sur les boutons.')
      : t('Disposition Nintendo : le A de la console est le bouton de droite (B sur une manette Xbox).')}</small>
    <small>{t('S’applique à la prochaine préparation des manettes d’un jeu dont vous n’avez pas échangé les boutons.')}</small>
    <div className="romdeck-actions"><Action className="romdeck-nintendo-buttons-toggle" disabled={busy} onClick={() => void perform(async () => {
      const next = value === 'label' ? 'position' : 'label';
      await rpc.set('nintendo_buttons', next);
      await loadOverview();
      return next === 'label' ? t('Boutons Nintendo : par libellé') : t('Boutons Nintendo : par position');
    }).finally(() => restoreFocus('romdeck-nintendo-buttons-toggle'))}>{value === 'label' ? t('Boutons Nintendo : par libellé') : t('Boutons Nintendo : par position')}</Action></div>
    <strong>{t('Menu de RetroArch à la manette')}</strong>
    <small>{t('Select + Start ouvre le menu de RetroArch en jeu (sauvegardes d’état, disque, options du cœur, quitter), sauf si vous avez déjà votre propre combinaison dans RetroArch.')}</small>
    <small>{t('Dans les jeux lancés par ROMDeck, aucune combinaison de boutons ne ferme RetroArch d’un coup : on quitte par son menu ou par le bouton Steam ; la fiche du jeu donne la combinaison du menu.')}</small>
    <div className="romdeck-actions"><Action className="romdeck-retroarch-menu-toggle" disabled={busy} onClick={() => void perform(async () => {
      const next = config?.retroarch_menu_combo === false;
      await rpc.set('retroarch_menu_combo', next);
      await loadOverview();
      return next ? t('Menu de RetroArch : Select + Start') : t('Menu de RetroArch : pas de combinaison ajoutée');
    }).finally(() => restoreFocus('romdeck-retroarch-menu-toggle'))}>{config?.retroarch_menu_combo === false ? t('Menu de RetroArch : pas de combinaison ajoutée') : t('Menu de RetroArch : Select + Start')}</Action></div>
    {/* (24/11/2026): the same picture on every console. */}
    <strong>{t('Image des jeux RetroArch')}</strong>
    <small>{t('Même image sur toutes les consoles : la forme d’origine du jeu, sans cadre décoratif ni réglage propre à un cœur. Votre retroarch.cfg n’est pas modifié ; les réglages changés dans le menu de RetroArch pendant un jeu ROMDeck ne sont pas enregistrés.')}</small>
    {/* 25/11/2026, EmuDeck installed: its decorative frames and per-console shapes are what « RetroArch décide » shows. */}
    {emudeck && <small>{t('EmuDeck est installé : « Image : réglages d’EmuDeck » garde ses cadres décoratifs et ses formes par console.')}</small>}
    <div className="romdeck-actions"><Action className="romdeck-uniform-image-toggle" disabled={busy} onClick={() => void perform(async () => {
      const next = config?.retroarch_uniform_image === false;
      await rpc.set('retroarch_uniform_image', next);
      await loadOverview();
      return next ? t('Image : la même sur toutes les consoles') : emudeck ? t('Image : réglages d’EmuDeck') : t('Image : RetroArch décide');
    }).finally(() => restoreFocus('romdeck-uniform-image-toggle'))}>{config?.retroarch_uniform_image === false ? (emudeck ? t('Image : réglages d’EmuDeck') : t('Image : RetroArch décide')) : t('Image : la même sur toutes les consoles')}</Action></div>
    {config?.retroarch_uniform_image !== false && <small>{t('Consoles de salon en 4:3 comme sur un téléviseur ; les consoles portables et l’arcade (jeux verticaux) gardent la forme de leur cœur.')}</small>}
    {config?.retroarch_uniform_image !== false && <div className="romdeck-actions"><Action className="romdeck-tv-4x3-toggle" disabled={busy} onClick={() => void perform(async () => {
      const next = config?.retroarch_tv_4x3 === false;
      await rpc.set('retroarch_tv_4x3', next);
      await loadOverview();
      return next ? t('Consoles de salon : 4:3') : t('Consoles de salon : forme du cœur');
    }).finally(() => restoreFocus('romdeck-tv-4x3-toggle'))}>{config?.retroarch_tv_4x3 === false ? t('Consoles de salon : forme du cœur') : t('Consoles de salon : 4:3')}</Action></div>}
  </div>;
}

/** Network name shown to the other players in every emulator's room (23/11/2026). Typed with Steam's on-screen
 *  keyboard (A on the field, controller only) or on the phone: the QR code opens a one-field page this console serves on
 *  its local network for five minutes, once (phone_entry.py). */
export function qrDataUri(text: string): string {
  const qr = qrcode(0, 'M');
  qr.addData(text);
  qr.make();
  return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(qr.createSvgTag({ cellSize: 6, margin: 3, scalable: true } as any));
}

export function NetworkName({ config, busy, perform, loadOverview, restoreFocus }: {
  config: Config | null; busy: boolean; perform: (action: () => Promise<string>) => Promise<unknown>;
  loadOverview: () => Promise<void>; restoreFocus: (className: string) => void;
}) {
  const saved = String(config?.netplay_nickname || '');
  const [text, setText] = useState(saved);
  const [phone, setPhone] = useState<{ id: string; url: string } | null>(null);
  const [phoneState, setPhoneState] = useState('');
  useEffect(() => setText(saved), [saved]);
  const save = (value: string) => perform(async () => {
    await rpc.set('netplay_nickname', value.trim());
    await loadOverview();
    return value.trim() ? t('Pseudo en réseau : {a}', { a: value.trim() }) : t('Pseudo en réseau : votre nom Steam');
  }).finally(() => restoreFocus('romdeck-nickname-save'));
  const stopPhone = () => {
    if (phone) void rpc.phoneEntryStop(phone.id).catch(() => undefined);
    setPhone(null); setPhoneState('');
  };
  useEffect(() => {
    if (!phone) return;
    return pollEvery(async () => {
      const state = await rpc.phoneEntryStatus(phone.id);
      if (state.status === 'done' && state.value) { setText(state.value); setPhone(null); setPhoneState(''); await save(state.value); return false; }
      if (state.status !== 'waiting') { setPhoneState(state.status === 'expired' ? t('QR code expiré : recommencer') : t('Saisie arrêtée')); setPhone(null); return false; }
      return true;
    }, 1500);
  }, [phone?.id]);
  return <div className="romdeck-job romdeck-network-name"><strong>{t('Pseudo en réseau')}</strong>
    <small>{t('Le nom que les autres joueurs voient dans les salons (RetroArch, Dolphin, Eden, Azahar, PPSSPP). Vide : votre nom Steam.')}</small>
    <Text label={t('Pseudo (24 caractères au plus)')} value={text} onChange={value => setText(value.slice(0, 24))}/>
    <div className="romdeck-actions">
      <Action className="romdeck-nickname-save" disabled={busy || text.trim() === saved} onClick={() => void save(text)}>{t('Enregistrer le pseudo')}</Action>
      <Action className="romdeck-nickname-phone" disabled={busy} onClick={() => void perform(async () => {
        const started = await rpc.phoneEntryStart('nickname');
        setPhone({ id: started.id, url: started.url }); setPhoneState('');
        return t('Scannez le QR code avec votre téléphone');
      })}>{t('Saisir sur le téléphone (QR code)')}</Action>
      {!!saved && <Action className="romdeck-nickname-steam" disabled={busy} onClick={() => { setText(''); void save(''); }}>{t('Utiliser mon nom Steam')}</Action>}
    </div>
    {phone && <div className="romdeck-phone-entry">
      <img className="romdeck-qr" src={qrDataUri(phone.url)} alt={t('QR code de saisie')}/>
      <small>{t('Le téléphone doit être sur le même réseau que la console. Le lien sert une fois, pendant 5 minutes.')}</small>
      <small className="romdeck-file-path">{phone.url}</small>
      <div className="romdeck-actions"><Action className="romdeck-nickname-phone-stop" onClick={stopPhone}>{t('Annuler la saisie sur le téléphone')}</Action></div>
    </div>}
    {!!phoneState && <small>{tx(phoneState)}</small>}
  </div>;
}
