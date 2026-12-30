import { useCallback, useEffect, useState } from 'react';
import { rpc, DriveCollection } from './rpc';
import { Action } from './uiControls';
import { t, tn } from './i18n';

/** 19/12/2026: EmuDeck, RetroDECK and ES-DE collections with games, on the console and on plugged drives. Importing
 *  adds the folder to the folders of ROMs, read only, and scans it; the install folder, BIOS and saves stay as they are. */
export function DriveCollections({ busy, perform, systemName, onImported }: { busy: boolean;
  perform: (action: () => Promise<unknown>, success: string) => Promise<unknown>; systemName: (id: string) => string; onImported: () => void }) {
  const [items, setItems] = useState<DriveCollection[] | null>(null);
  const load = useCallback(() => { rpc.driveCollections().then(rows => setItems(Array.isArray(rows) ? rows : [])).catch(() => setItems([])); }, []);
  useEffect(load, [load]);
  return <>
    <h3 id="romdeck-settings-Collections">{t('Collections des disques branchés')}</h3>
    {items === null && <div className="romdeck-empty">{t('Recherche des collections EmuDeck, RetroDECK et ES-DE…')}</div>}
    {items?.map(item => <div className="romdeck-job romdeck-drive-collection" key={item.roms}>
      <strong>{item.layout} · {item.external ? t('disque branché') : t('stockage interne')}</strong><small>{item.roms}</small>
      <small>{tn(item.games, '{n} jeu', '{n} jeux')}{item.complete ? '' : '+'} · {tn(item.consoles, '{n} console', '{n} consoles')}{item.systems.length ? ' · ' + item.systems.slice(0, 4).map(systemName).join(', ') : ''}</small>
      {item.imported
        ? <small className="romdeck-drive-collection-imported">{t('Déjà dans vos dossiers de ROMs')}</small>
        : <Action className="romdeck-drive-collection-import" disabled={busy} onClick={() => void perform(async () => {
            await rpc.importDriveCollection(item.roms); load(); onImported();
          }, t('Collection ajoutée en lecture seule ; analyse dans Téléchargements'))}>{t('Importer en lecture seule')}</Action>}
    </div>)}
    {items?.length === 0 && <div className="romdeck-empty">{t('Aucune collection avec des jeux sur le stockage interne ni sur les disques branchés. Les dossiers EmuDeck vides sont ignorés.')}</div>}
    <Action className="romdeck-drive-collection-refresh" disabled={busy} onClick={() => { setItems(null); load(); }}>{t('Chercher à nouveau')}</Action>
  </>;
}
