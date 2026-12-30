import { useEffect, useState } from 'react';
import { rpc, LibraryDuplicates } from './rpc';
import { t } from './i18n';
import { prettyBytes } from './pageParts';

/** Console review, 12/12/2026, point 17: copies of one game on one console (three Mario Kart 8 Deluxe files on a disk 95 %
 *  full), with their size and launches. Read only: the copy to drop is uninstalled from its own page, after its confirmation. */
export function DuplicateCopies({ systemName }: { systemName: (id: string) => string }) {
  const [value, setValue] = useState<LibraryDuplicates | null>(null);
  useEffect(() => { let live = true; rpc.libraryDuplicates().then((result) => { if (live) setValue(result); }).catch(() => {}); return () => { live = false; }; }, []);
  if (!value?.groups.length) return null;
  return <div className="romdeck-duplicates">
    <h3>{t('Copies en double ({n})', { n: value.count })}</h3>
    <small className="romdeck-muted">{t('Le même jeu est présent plusieurs fois sur la même console. Rien n’est supprimé ici : pour libérer la place, désinstaller la copie en trop depuis sa fiche, dans la Bibliothèque.')}</small>
    {value.groups.map((group) => <div className="romdeck-job" key={group.system + group.title}>
      <strong>{group.title} · {systemName(group.system) || group.system}</strong>
      {group.copies.map((copy) => <small key={copy.romId}>{copy.present ? prettyBytes(copy.bytes) : t('fichier absent')} · {copy.launches === 0 ? t('jamais lancé') : copy.launches === 1 ? t('lancé une fois') : t('lancé {n} fois', { n: copy.launches })} · {copy.path}</small>)}
    </div>)}
  </div>;
}
