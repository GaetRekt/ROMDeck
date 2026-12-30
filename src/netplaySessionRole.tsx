import { useEffect, useState } from 'react';
import { rpc, NetplaySessionLog } from './rpc';
import { t } from './i18n';
import { relativeAge } from './jobLabels';

/** Which player this console was at this game's last RetroArch network session, read from RetroArch's own log of that
 *  session (two test consoles, 22/12/2026: nobody could tell player 1 from player 2). Read only, on this console. */
export function NetplaySessionRole({ romId }: { romId: string }) {
  const [log, setLog] = useState<NetplaySessionLog | null>(null);
  useEffect(() => {
    let alive = true; setLog(null);
    rpc.getNetplaySessionLog(romId).then(result => { if (alive) setLog(result); }).catch(() => { if (alive) setLog(null); });
    return () => { alive = false; };
  }, [romId]);
  if (!log?.available || log.rom_id !== romId) return null;
  const age = relativeAge(Date.now() / 1000 - (log.modified || log.started));
  const role = log.role;
  const side = log.mode === 'host' ? t('hôte') : t('invité');
  const players = role?.players ?? [];
  const main = role?.spectator
    ? t('Dernière partie en réseau ({s}, {a}) : vous étiez spectateur', { s: side, a: age })
    : players.length > 1
      ? t('Dernière partie en réseau ({s}, {a}) : vous étiez joueurs {n}', { s: side, a: age, n: players.join(', ') })
      : players.length === 1
        ? t('Dernière partie en réseau ({s}, {a}) : vous étiez joueur {n}', { s: side, a: age, n: players[0] })
        : t('Dernière partie en réseau ({s}, {a}) : numéro de joueur non indiqué par RetroArch', { s: side, a: age });
  const problems = log.errors.map(kind => kind === 'version-mismatch' ? t('versions de RetroArch différentes')
    : kind === 'core-mismatch' ? t('cœurs différents')
    : kind === 'content-mismatch' ? t('fichiers de jeu différents')
    : kind === 'password' ? t('mot de passe refusé')
    : kind === 'no-slot' ? t('aucune place de joueur libre')
    : t('connexion impossible'));
  return <div className="romdeck-netplay-role">
    <p>{main}{role?.inferred ? ' ' + t('(l’hôte joue en joueur 1 par défaut)') : ''}</p>
    {log.others.length > 0 && <small className="romdeck-muted">{t('Autres joueurs vus : {n}', { n: log.others.join(', ') })}</small>}
    {problems.length > 0 && <small className="romdeck-muted">{t('RetroArch a signalé : {a}', { a: problems.join(' · ') })}</small>}
  </div>;
}
