// Kyty PS5-Native in ROMDeck (29/11/2026): what the preview says before anything is installed, and the next step.
// Pure part, tested under Node. French keys, `t()` at display. Every line comes from the plugin's own code (KytyPS5-Native
// release KytyPS5-Native-2026-11-28-b4520f4, main.py and plugin.json), read before ROMDeck offers it.
import type { KytyStatus } from './rpc';

export function kytyPreviewLines(status: Pick<KytyStatus, 'pinned' | 'ps5_apu'>): [string, Record<string, string | number>?][] {
  const pin = status.pinned;
  return [
    ['Plugin tiers {a} de superkeka, licence {b}, source : {c}', { a: pin.name, b: pin.license, c: pin.source.replace(/^https:\/\//, '') }],
    ['Version épinglée : {a} · empreinte SHA-256 {b}…, vérifiée par ROMDeck puis par Decky', { a: pin.release, b: pin.sha256.slice(0, 16) }],
    ['Ce plugin fonctionne avec les droits administrateur (root), comme il le déclare.'],
    ['Dans le plugin, à votre demande : téléchargement de l’émulateur depuis GitHub (environ 43 Mo) et de son service système.'],
    ...(status.ps5_apu ? [['Sur la puce PS5 : réglages du noyau (GTT 14 Gio, options amdgpu) puis redémarrage, à votre demande dans le plugin ; il sait aussi les retirer.'] as [string]] : []),
    ['Par défaut, il télécharge aussi les animations de démarrage et d’extinction de la PS5 (Sony) depuis un site de fans ; elles se désactivent dans le plugin.'],
    ['Vos jeux PS5 (dossiers avec sce_sys/param.json, ou archives .zar) vont dans son dossier de jeux ; il crée leurs raccourcis Steam. ROMDeck ne fournit aucun jeu PS5.'],
    ['Son dossier de jeux par défaut, ~/Games, est aussi celui des jeux PC de GameDeck : choisissez-en un propre dans Kyty, par exemple ~/Games/PS5.'],
    ['Decky affichera ensuite sa propre fenêtre de confirmation.'],
  ];
}

/** What to do next in Kyty's own plugin, or ''. */
export function kytyNextStep(status: Pick<KytyStatus, 'plugin_installed' | 'emulator_installed' | 'ps5_apu' | 'kernel_ok' | 'games'>): string {
  if (!status.plugin_installed) return '';
  if (!status.emulator_installed) return 'Étape suivante : dans Kyty PS5, « Install » pour télécharger l’émulateur.';
  if (status.ps5_apu && !status.kernel_ok) return 'Étape suivante : dans Kyty PS5, appliquer la configuration du noyau puis redémarrer.';
  if (!status.games) return 'Étape suivante : placez vos jeux PS5 dans le dossier des jeux de Kyty ; il crée leurs raccourcis Steam.';
  return 'Kyty PS5 est prêt : vos jeux sont dans la bibliothèque Steam.';
}

/** Lines the card adds about the folder and the video memory: [French key, values]. */
export function kytyNotes(status: Pick<KytyStatus, 'plugin_installed' | 'games_dir_shared' | 'games_dir_suggested' | 'video_memory'>): [string, Record<string, string | number>?][] {
  const notes: [string, Record<string, string | number>?][] = [];
  if (status.plugin_installed && status.games_dir_shared)
    notes.push(['Ce dossier est aussi celui des jeux PC (GameDeck) : dans Kyty PS5, choisissez plutôt {a}.', { a: status.games_dir_suggested || '~/Games/PS5' }]);
  const memory = status.video_memory;
  if (memory?.gtt_short && memory.gtt_mib && memory.gtt_wanted_mib)
    notes.push(['Mémoire vidéo réservée par le BIOS : {a} Mio · GTT disponible {b} Mio sur {c} voulus. Seul le réglage de mémoire vidéo du BIOS, devant la console, l’augmente.',
      { a: memory.vram_mib || 0, b: memory.gtt_mib, c: memory.gtt_wanted_mib }]);
  return notes;
}
