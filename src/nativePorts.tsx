import { Focusable } from '@decky/ui';
import { useEffect, useRef, useState } from 'react';
import { rpc, NativePort, NativePortList } from './rpc';
import { Action } from './uiControls';
import { focusControllerElement, focusTimeout } from './controllerNavigation';
import { t } from './i18n';

/** Consoles that have at least one entry in the local catalogue of native PC ports (py_modules/romdeck/native_ports.json). */
export const NATIVE_PORT_CONSOLES = ['n64', 'snes', 'ps2', 'wii'];

/** Contract offered to the console's store (lot G9): when it registers an installer under this symbol, the sheet's « Installer »
 *  hands it the chosen port and the game; otherwise the sheet says the installation is not offered yet. ROMDeck installs nothing. */
export const PORT_INSTALLER = Symbol.for('gamedeck.native_ports');
type PortInstaller = { version: number; install: (request: { port: NativePort; romId: string }) => Promise<unknown> | unknown };

export function portInstaller(): PortInstaller | null {
  const value = (globalThis as any)[PORT_INSTALLER];
  return value && typeof value.install === 'function' ? value as PortInstaller : null;
}

function portLines(port: NativePort): string[] {
  const lines = [t('Jeu : {g}', { g: port.game })];
  lines.push(port.matchedVersion ? t('Version de votre fichier : {v}', { v: port.matchedVersion })
    : t('Version reconnue par le numéro du jeu ; le portage vérifiera le fichier'));
  lines.push(port.rom.expectedName ? t('Fichier attendu : {f}', { f: (port.rom.folder ? port.rom.folder + '/' : '') + port.rom.expectedName })
    : t('Le portage demande le fichier au premier lancement'));
  lines.push(port.licence ? t('Licence : {l}', { l: port.licence }) : t('Licence non indiquée par le projet'));
  if (port.linux === 'experimental') lines.push(t('Version Linux expérimentale'));
  if (port.linux === 'source') lines.push(t('Pas de version Linux prête à installer : à compiler depuis les sources'));
  lines.push(t('Projet : {u}', { u: port.projectUrl }));
  return lines;
}

/** 21/12/2026: « Version PC native disponible » on a game's page, and the sheet that chooses between the emulator and
 *  the port, the recommended one first. Nothing is downloaded or installed here. */
export function NativePorts({ romId, system, onPlayEmulator }: { romId: string; system: string; onPlayEmulator: () => void }) {
  const [list, setList] = useState<NativePortList | null>(null);
  const [open, setOpen] = useState(false);
  const [chosen, setChosen] = useState<NativePort | null>(null);
  const [message, setMessage] = useState('');
  const sheetRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    let active = true;
    setList(null); setOpen(false); setChosen(null); setMessage('');
    if (NATIVE_PORT_CONSOLES.includes(system)) rpc.nativePorts(romId).then(value => { if (active) setList(value); }).catch(() => {});
    return () => { active = false; };
  }, [romId, system]);
  useEffect(() => {
    if (!open) return;
    for (const delay of [0, 100, 300]) focusTimeout(() => focusControllerElement(sheetRef.current?.querySelector<HTMLElement>('.romdeck-native-option') || null), delay);
  }, [open, chosen?.id]);
  if (!list || (!list.available && !list.otherVersions.length)) return null;
  if (!list.available) return <small className="romdeck-muted romdeck-native-other">{t('Une version PC native existe pour une autre version de ce jeu.')}</small>;
  const close = () => { setOpen(false); setChosen(null); setMessage(''); focusTimeout(() => focusControllerElement(document.querySelector<HTMLElement>('.romdeck-native-choose')), 50); };
  const emulator = <Action key="emulator" className="romdeck-native-option romdeck-native-emulator" okLabel={t('Jouer')}
    onClick={() => { close(); onPlayEmulator(); }}>{t('Jouer avec l’émulateur')}{list.recommendPort ? '' : ' · ' + t('recommandé')}</Action>;
  const ports = list.ports.map((port, index) => <Action key={port.id} className="romdeck-native-option romdeck-native-port" okLabel={t('Voir')}
    onClick={() => { setChosen(port); setMessage(''); }}>{t('{p} · version PC native', { p: port.name })}{list.recommendPort && index === 0 ? ' · ' + t('recommandé') : ''}</Action>);
  const installer = portInstaller();
  return <div className="romdeck-native-ports">
    <h4>{t('Version PC native disponible')}</h4>
    <small className="romdeck-muted">{t('Ce jeu existe aussi en version PC native, qui se lance sans émulateur à partir de votre fichier.')}</small>
    <div className="romdeck-actions"><Action className="romdeck-native-choose" onClick={() => setOpen(true)}>{t('Choisir comment jouer')}</Action></div>
    {open && <div className="romdeck-launch-overlay" role="dialog" aria-modal="true" aria-label={t('Comment jouer')}>
      <Focusable className="romdeck-launch-dialog romdeck-native-sheet" ref={sheetRef as any} flow-children="column"
        onCancelButton={() => { if (chosen) setChosen(null); else close(); }}>
        <div className="romdeck-launch-heading"><div><div className="romdeck-eyebrow">{t('Comment jouer')}</div><h2>{chosen ? chosen.name : list.ports[0].game}</h2></div></div>
        {!chosen && <Focusable className="romdeck-actions romdeck-native-options" flow-children="column">
          {list.recommendPort ? [...ports, emulator] : [emulator, ...ports]}
        </Focusable>}
        {chosen && <>
          {portLines(chosen).map(line => <p key={line} className="romdeck-native-line">{line}</p>)}
          {!installer && <p className="romdeck-muted">{t('L’installation se fera par le magasin de la console ; elle n’y est pas encore proposée.')}</p>}
          {!!message && <p className="romdeck-notice">{message}</p>}
          <Focusable className="romdeck-actions" flow-children="row">
            {installer && <Action className="romdeck-native-option romdeck-native-install" okLabel={t('Installer')} onClick={() => {
              Promise.resolve(installer.install({ port: chosen, romId }))
                .then(() => setMessage(t('Demande envoyée au magasin de la console')))
                .catch(() => setMessage(t('Le magasin de la console n’a pas accepté la demande')));
            }}>{t('Installer avec le magasin de la console')}</Action>}
            <Action className={installer ? 'romdeck-native-back' : 'romdeck-native-option romdeck-native-back'} onClick={() => setChosen(null)}>{t('Retour')}</Action>
          </Focusable>
        </>}
      </Focusable>
    </div>}
  </div>;
}
