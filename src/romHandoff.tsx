import { Focusable, ModalRoot, showModal } from '@decky/ui';
import { useEffect, useRef, useState } from 'react';
import { rpc, RomPlacement, RomRequestCandidate, RomRequestResult } from './rpc';
import { Action } from './uiControls';
import { focusControllerElement, focusTimeout } from './controllerNavigation';
import { prettyBytes } from './pageParts';
import { t } from './i18n';

/** 21/12/2026: ROMDeck's ROMs for another plugin, as a contract between plugins.
 *  `globalThis[Symbol.for('romdeck.roms')] = { version: 1, find(request), offer(request) }`:
 *  - find: the owned ROMs of a console or of a digest (no path of the player's disk), nothing written;
 *  - offer: ROMDeck's own sheet lists them at the controller; the player picks one and confirms; it is then placed at the
 *    expected name and folder (link on the same disk, copy otherwise). The promise always resolves, never rejects. */
export const ROM_HANDOFF = Symbol.for('romdeck.roms');
export const ROM_HANDOFF_VERSION = 1;
const DESTINATION_ERRORS = ['root', 'root_missing', 'outside', 'library', 'name', 'folder', 'escape', 'order'];

export type RomRequest = { system?: string; digest?: string; root?: string; folder?: string; fileName?: string;
  allowLink?: boolean; n64Order?: string; purpose?: string };
export type RomOfferResult = { version: number; status: 'placed' | 'already' | 'cancelled' | 'none' | 'refused' | 'busy' | 'unavailable';
  error?: string; message?: string; placement?: RomPlacement };

function text(value: unknown, max: number): string {
  return typeof value === 'string' ? value.slice(0, max) : '';
}

function normalised(request: RomRequest) {
  return { system: text(request?.system, 32).toLowerCase(), digest: text(request?.digest, 80), root: text(request?.root, 4096),
    folder: text(request?.folder, 1024), fileName: text(request?.fileName, 255), allowLink: request?.allowLink !== false,
    n64Order: text(request?.n64Order, 8).toLowerCase(), purpose: text(request?.purpose, 80).trim() };
}

function methodLine(placement: RomPlacement): string {
  if (placement.status === 'already') return t('Ce fichier est déjà à cet emplacement : rien ne sera écrit');
  if (placement.method === 'link') return t('Déposé par un lien : aucune copie, le fichier d’origine ne bouge pas');
  if (placement.method === 'copy_converted') return t('Copié dans l’ordre d’octets demandé (.z64) : le fichier d’origine ne change pas');
  return placement.same_disk ? t('Copié (le portage refuse les liens) : le fichier d’origine ne bouge pas')
    : t('Copié (autre disque) : le fichier d’origine ne bouge pas');
}

function OfferSheet({ request, candidates, finish }: { request: ReturnType<typeof normalised>; candidates: RomRequestCandidate[];
  finish: (result: RomOfferResult) => void }) {
  const [chosen, setChosen] = useState<RomRequestCandidate | null>(null);
  const [plan, setPlan] = useState<RomPlacement | null>(null);
  const [working, setWorking] = useState(false);
  const ref = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    for (const delay of [0, 100, 300]) focusTimeout(() => focusControllerElement(ref.current?.querySelector<HTMLElement>('.romdeck-handoff-option') || null), delay);
  }, [chosen?.rom_id, plan?.status]);
  const choose = async (candidate: RomRequestCandidate) => {
    setChosen(candidate); setPlan(null); setWorking(true);
    const value = await rpc.previewRomPlacement(candidate.rom_id, request.root, request.folder, request.fileName, request.allowLink, request.n64Order)
      .catch(() => ({ version: 1, status: 'refused', error: 'io', message: t('Le fichier n’a pas pu être déposé') } as RomPlacement));
    setPlan(value); setWorking(false);
  };
  const confirm = async () => {
    if (!chosen) return;
    setWorking(true);
    const placed = await rpc.placeRomForRequest(chosen.rom_id, request.root, request.folder, request.fileName, request.allowLink, request.n64Order)
      .catch(() => ({ version: 1, status: 'refused', error: 'io', message: t('Le fichier n’a pas pu être déposé') } as RomPlacement));
    setWorking(false);
    if (placed.status === 'placed' || placed.status === 'already') finish({ version: ROM_HANDOFF_VERSION, status: placed.status, placement: placed });
    else setPlan(placed);
  };
  return <Focusable className="romdeck-handoff-sheet" ref={ref as any} flow-children="column"
    onCancelButton={() => { if (chosen) { setChosen(null); setPlan(null); } else finish({ version: ROM_HANDOFF_VERSION, status: 'cancelled' }); }}>
    <div className="romdeck-eyebrow">{t('Votre jeu pour une version PC native')}</div>
    <h2>{request.purpose || t('Choisir le fichier du jeu')}</h2>
    {!chosen && <>
      <p>{t('Choisissez le fichier à utiliser. Il sera déposé au nom attendu ; l’original reste à sa place.')}</p>
      <Focusable className="romdeck-actions" flow-children="column">
        {candidates.map(candidate => <Action key={candidate.rom_id} className="romdeck-handoff-option" okLabel={t('Choisir')} disabled={working}
          onClick={() => void choose(candidate)}>{candidate.title} · {candidate.file_name} · {prettyBytes(candidate.size)}</Action>)}
        <Action className="romdeck-handoff-option romdeck-handoff-cancel" onClick={() => finish({ version: ROM_HANDOFF_VERSION, status: 'cancelled' })}>{t('Annuler')}</Action>
      </Focusable>
    </>}
    {chosen && <>
      <p>{chosen.title} · {chosen.file_name}</p>
      {working && !plan && <p className="romdeck-muted">{t('Vérification…')}</p>}
      {plan && (plan.status === 'refused'
        ? <p className="romdeck-error">{plan.message}</p>
        : <><p>{t('Nom attendu : {f}', { f: plan.file_name || '' })}</p><p className="romdeck-muted">{methodLine(plan)}</p></>)}
      <Focusable className="romdeck-actions" flow-children="row">
        {plan && plan.status !== 'refused' && <Action className="romdeck-handoff-option romdeck-handoff-confirm" okLabel={t('Déposer')} disabled={working}
          onClick={() => void confirm()}>{plan.status === 'already' ? t('Utiliser ce fichier') : t('Déposer le fichier')}</Action>}
        <Action className={plan && plan.status !== 'refused' ? 'romdeck-handoff-back' : 'romdeck-handoff-option romdeck-handoff-back'}
          onClick={() => { setChosen(null); setPlan(null); }}>{t('Retour')}</Action>
      </Focusable>
    </>}
  </Focusable>;
}

let offering = false;

export async function findRoms(request: RomRequest): Promise<RomRequestResult> {
  const value = normalised(request);
  return rpc.findRomsForRequest(value.system, value.digest)
    .catch(() => ({ version: ROM_HANDOFF_VERSION, status: 'refused', error: 'unavailable' } as RomRequestResult));
}

export async function offerRom(request: RomRequest): Promise<RomOfferResult> {
  const value = normalised(request);
  if (offering) return { version: ROM_HANDOFF_VERSION, status: 'busy' };
  if (typeof showModal !== 'function' || !ModalRoot) return { version: ROM_HANDOFF_VERSION, status: 'unavailable' };
  const found = await findRoms(value);
  if (found.status !== 'ok') return { version: ROM_HANDOFF_VERSION, status: 'refused', error: found.error, message: found.message };
  const candidates = found.candidates || [];
  if (!candidates.length) return { version: ROM_HANDOFF_VERSION, status: 'none' };
  // The destination is checked before anything is shown: a refused folder or name never reaches the player.
  const first = await rpc.previewRomPlacement(candidates[0].rom_id, value.root, value.folder, value.fileName, value.allowLink, value.n64Order)
    .catch(() => null);
  if (!first) return { version: ROM_HANDOFF_VERSION, status: 'unavailable' };
  if (first.status === 'refused' && DESTINATION_ERRORS.includes(first.error || ''))
    return { version: ROM_HANDOFF_VERSION, status: 'refused', error: first.error, message: first.message };
  offering = true;
  return new Promise<RomOfferResult>((resolve) => {
    let handle: { Close: () => void } | null = null, done = false;
    const finish = (result: RomOfferResult) => {
      if (done) return;
      done = true; offering = false; resolve(result);
      try { handle?.Close(); } catch { /* already closed */ }
    };
    const Root = ModalRoot as any;
    try {
      handle = showModal(<Root onCancel={() => finish({ version: ROM_HANDOFF_VERSION, status: 'cancelled' })}>
        <OfferSheet request={value} candidates={candidates} finish={finish}/>
      </Root>) as any;
    } catch {
      finish({ version: ROM_HANDOFF_VERSION, status: 'unavailable' });
    }
  });
}

/** Registers the bridge; the returned function takes it away (plugin unload). */
export function registerRomHandoff(): () => void {
  const bridge = Object.freeze({ version: ROM_HANDOFF_VERSION, find: findRoms, offer: offerRom });
  (globalThis as any)[ROM_HANDOFF] = bridge;
  return () => { if ((globalThis as any)[ROM_HANDOFF] === bridge) delete (globalThis as any)[ROM_HANDOFF]; };
}
