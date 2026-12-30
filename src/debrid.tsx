import { TextField } from '@decky/ui';
import { useEffect, useState } from 'react';
import { rpc, DebridStatus } from './rpc';
import { Action } from './uiControls';
import { qrDataUri } from './networkName';
import { pollEvery } from './phonePoll';
import { t, tx } from './i18n';

/** Debrid service (PC request of 19/12/2026): Real-Debrid or TorBox unlocks the hoster links the store already resolves.
 *  Settings › Advanced holds a single closed line until it is opened. The key is typed here (Steam keyboard) or on the
 *  phone (QR code, password field); it goes to the backend once and is never read back: the screens only know
 *  « key saved » and which service. Without a key nothing calls the service. */

type Perform = (fn: () => Promise<unknown>, success?: string) => Promise<unknown>;

export function DebridSettings({ busy, perform }: { busy: boolean; perform: Perform }) {
  const [status, setStatus] = useState<DebridStatus | null>(null);
  const [open, setOpen] = useState(false);
  const [provider, setProvider] = useState('realdebrid');
  const [key, setKey] = useState('');
  const [phone, setPhone] = useState<{ id: string; url: string } | null>(null);
  const [phoneState, setPhoneState] = useState('');
  useEffect(() => { rpc.debridStatus().then(setStatus).catch(() => setStatus({ configured: false, providers: [] })); }, []);
  useEffect(() => { if (status?.configured && status.provider) setProvider(status.provider); }, [status?.provider]);
  useEffect(() => {
    if (!phone) return;
    return pollEvery(async () => {
      const state = await rpc.finishDebridPhoneEntry(phone.id);
      if (state.status === 'done' && state.debrid) { setStatus(state.debrid); setPhone(null); setPhoneState(t('Clé vérifiée et enregistrée')); return false; }
      if (state.status === 'refused') { setPhone(null); setPhoneState(state.reason || t('Clé refusée')); return false; }
      if (state.status !== 'waiting') { setPhone(null); setPhoneState(state.status === 'expired' ? t('QR code expiré : recommencer') : t('Saisie arrêtée')); return false; }
      return true;
    }, 1500);
  }, [phone?.id]);
  if (!status) return null;
  if (!status.configured && !open) {
    return <Action className="romdeck-debrid-open" onClick={() => setOpen(true)}>{t('Ajouter un service de débridage (Real-Debrid, TorBox)')}</Action>;
  }
  const providers = status.providers.length ? status.providers : [['realdebrid', 'Real-Debrid'], ['torbox', 'TorBox']];
  const stopPhone = () => {
    if (phone) void rpc.phoneEntryStop(phone.id).catch(() => undefined);
    setPhone(null); setPhoneState('');
  };
  return <div className="romdeck-job romdeck-debrid-settings">
    <strong>{t('Service de débridage')}</strong>
    <small>{status.configured ? t('Clé enregistrée · {a}', { a: status.name || '' }) : t('Aucune clé : rien n’est envoyé au service')}</small>
    <small className="romdeck-muted">{t('Les liens d’hébergeurs passent d’abord par ce service ; s’il ne sert pas un lien, la voie habituelle est utilisée.')}</small>
    <div className="romdeck-actions">
      {providers.map(([id, name]) => <Action key={id} className={'romdeck-debrid-provider-' + id} disabled={busy}
        onClick={() => setProvider(id)}>{provider === id ? t('{a} · choisi', { a: name }) : name}</Action>)}
    </div>
    <div className="romdeck-input"><div className="romdeck-field-label">{status.configured ? t('Nouvelle clé (vide : garder l’actuelle)') : t('Clé d’API du service')}</div>
      <TextField aria-label={t('Clé d’API du service')} bIsPassword value={key} onChange={e => setKey(e.target.value)} /></div>
    <small className="romdeck-muted">{t('La clé reste sur cette console, dans un fichier lisible par elle seule ; elle n’est jamais affichée, journalisée ni exportée.')}</small>
    <div className="romdeck-actions">
      <Action className="romdeck-debrid-save" disabled={busy || !key.trim()} okLabel={t('Vérifier et enregistrer')}
        onClick={() => void perform(async () => {
          const value = key.trim(); setKey('');
          const next = await rpc.setDebridKey(provider, value); setStatus(next);
          return t('Clé vérifiée et enregistrée');
        })}>{t('Vérifier et enregistrer')}</Action>
      <Action className="romdeck-debrid-phone" disabled={busy} onClick={() => void perform(async () => {
        const started = await rpc.phoneEntryStart('debrid-' + provider);
        setPhone({ id: started.id, url: started.url }); setPhoneState('');
        return t('Scannez le QR code avec votre téléphone');
      })}>{t('Saisir sur le téléphone (QR code)')}</Action>
      {status.configured && <Action className="romdeck-debrid-test" disabled={busy} onClick={() => void perform(async () => {
        const next = await rpc.testDebridKey(); setStatus(next);
        return t('Clé acceptée par le service');
      })}>{t('Vérifier la clé')}</Action>}
      {status.configured && <Action className="romdeck-debrid-forget" disabled={busy} onClick={() => void perform(async () => {
        const next = await rpc.forgetDebridKey(); setStatus(next); setKey(''); setOpen(false);
        return t('Clé effacée de cette console');
      })}>{t('Oublier la clé')}</Action>}
      {!status.configured && <Action className="romdeck-debrid-close" onClick={() => { stopPhone(); setOpen(false); setKey(''); }}>{t('Fermer')}</Action>}
    </div>
    {phone && <div className="romdeck-phone-entry">
      <img className="romdeck-qr" src={qrDataUri(phone.url)} alt={t('QR code de saisie')}/>
      <small>{t('Le téléphone doit être sur le même réseau que la console. Le lien sert une fois, pendant 5 minutes.')}</small>
      <div className="romdeck-actions"><Action className="romdeck-debrid-phone-stop" onClick={stopPhone}>{t('Annuler la saisie sur le téléphone')}</Action></div>
    </div>}
    {!!phoneState && <small>{tx(phoneState)}</small>}
  </div>;
}
