import { useEffect, useState } from 'react';
import { rpc, LaunchOutput } from './rpc';
import { t } from './i18n';
import { Action } from './uiControls';
import { errorText, relativeAge } from './jobLabels';

/** 01/12/2026: the end of what the emulator wrote at this game's last launch, kept by ROMDeck's launcher (private file,
 *  never exported). Read only when the player asks: an emulator that closes at once usually says why there. */
export function LastLaunchOutput({ romId }: { romId: string }) {
  const [output, setOutput] = useState<LaunchOutput | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  useEffect(() => { setOutput(null); setError(''); }, [romId]);
  const load = async () => {
    setLoading(true); setError('');
    try { setOutput(await rpc.gameLaunchOutput(romId)); } catch (reason) { setError(errorText(reason)); }
    finally { setLoading(false); }
  };
  if (!output) return <>
    <Action className="romdeck-launch-output-open" disabled={loading} onClick={load}>{t('Voir ce qu’a écrit l’émulateur au dernier lancement')}</Action>
    {error && <small className="romdeck-error-tech">{error}</small>}
  </>;
  return <div className="romdeck-launch-output">
    {output.available
      ? <><small className="romdeck-muted">{t('Dernier lancement {a} · fin de la sortie de l’émulateur, gardée sur cette console seulement', { a: relativeAge(Date.now() / 1000 - output.modified) })}</small>
        <pre>{output.lines.length ? output.lines.join('\n') : t('(l’émulateur n’a rien écrit)')}</pre>
        {/* 30/12/2026 (field report): a crash (SIGSEGV) was nowhere in this view. */}
        {output.exit && <small className={output.exit.crashed ? 'romdeck-error-tech romdeck-launch-exit' : 'romdeck-muted romdeck-launch-exit'}>{output.exit.stopped
          ? t('Fin du lancement : arrêté par Steam au bout de {s} s', { s: output.exit.seconds })
          : output.exit.signal
            ? t('Fin du lancement : l’émulateur s’est arrêté sur le signal {n} ({name}) au bout de {s} s', { n: output.exit.signal, name: output.exit.signalName || '?', s: output.exit.seconds })
            : t('Fin du lancement : code de sortie {c} au bout de {s} s', { c: output.exit.code, s: output.exit.seconds })}</small>}</>
      : <small className="romdeck-muted">{t('Rien de gardé pour ce jeu : la sortie de l’émulateur est gardée à partir du prochain lancement par ROMDeck.')}</small>}
    <Action className="romdeck-launch-output-close" onClick={() => setOutput(null)}>{t('Masquer la sortie de l’émulateur')}</Action>
  </div>;
}
