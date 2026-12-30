import { t, tx } from './i18n';
// Readable labels for the Downloads panel. The raw kind, state and error stay
// available as a technical line; nothing here changes what a job is or does.

const KINDS: Record<string, string> = {
  'catalog': 'Actualisation du catalogue',
  'scan': 'Analyse de la bibliothèque',
  'install': 'Import d’un jeu local',
  'download-install': 'Téléchargement et installation',
  'store-download-install': 'Installation depuis le Store',
  'romm-install': 'Installation depuis votre serveur de ROM',
  'store-update-install': 'Mise à jour depuis le Store',
  'store-acquisition-import': 'Acquisition et import',
  'emulator-install': 'Installation d’émulateur',
  'emulator-update': 'Mise à jour d’émulateur',
  'emulators-update': 'Mise à jour des émulateurs',
  'emulator-rollback': 'Retour à la version précédente d’un émulateur',
  'libretro-core-install': 'Installation d’un core RetroArch',
  'system-asset-install': 'Installation de BIOS/firmware',
  'system-asset-import': 'Import de BIOS/firmware',
  'vita3k-firmware-install': 'Installation du firmware PS Vita dans Vita3K',
  'rpcs3-firmware-install': 'Installation du firmware PS3 dans RPCS3',
  'xbox-disc-convert': 'Conversion d’un jeu Xbox pour xemu',
  'game-move': 'Déplacement d’un jeu vers un autre dossier',
  'game-verify': 'Vérification de l’empreinte d’un jeu',
  'library-verify': 'Vérification de la bibliothèque',
  'game-supplement-install': 'Mise à jour ou DLC installé dans Eden',
  'game-supplement-remove': 'Retrait d’une mise à jour ou d’un DLC d’Eden',
  'autopilot': 'Préparation automatique des consoles',
};

const STATES: Record<string, string> = {
  queued: 'En attente', running: 'En cours', complete: 'Terminée', failed: 'Échec',
  cancelled: 'Annulée', interrupted: 'Interrompue', retried: 'Relancée', dismissed: 'Rangée',
};

const STAGES: Record<string, string> = {
  waiting: 'attente', request: 'requête', download: 'téléchargement', verify: 'vérification',
  extract: 'extraction', import: 'import', install: 'installation', complete: 'fin',
  failed: '', cancelled: '', retried: '', dismissed: '', 'emulator-configure': 'configuration', 'save-snapshot': 'copie des sauvegardes',
  scanning: 'analyse', remove: 'retrait',
  'autopilot-bios': 'BIOS', 'autopilot-install': 'installation', 'autopilot-configure': 'configuration',
};

/** A stage whose total is unknown (library scan): no percentage, a moving bar (audit B-15). */
export function jobIndeterminate(state: string, stage: string): boolean {
  return state === 'running' && stage === 'scanning';
}

export function jobKindLabel(kind: string): string {
  return KINDS[kind] ? t(KINDS[kind]) : String(kind || t('Opération')).replace(/[-_]+/g, ' ').replace(/^./, (c) => c.toUpperCase());
}

export function jobStateLabel(state: string): string {
  return STATES[state] ? t(STATES[state]) : state || t('Inconnu');
}

/** "Échec · 5 %" or "En cours · téléchargement · 42 %", never the same word twice. */
export function jobStatusLine(state: string, stage: string, progress: number): string {
  const parts = [jobStateLabel(state)];
  const stageText = stage in STAGES ? (STAGES[stage] ? t(STAGES[stage]) : '') : stage;
  if (stageText && stage !== state && state !== 'complete') parts.push(stageText);
  if (!['complete', 'retried', 'dismissed'].includes(state) && !jobIndeterminate(state, stage)) parts.push(`${Math.round(Math.max(0, Math.min(100, Number(progress) || 0)))} %`);
  return parts.join(' · ');
}

export function relativeAge(seconds: number): string {
  const value = Math.max(0, Math.floor(Number(seconds) || 0));
  if (value < 45) return t('à l’instant');
  if (value < 3600) return t('il y a {n} min', { n: Math.max(1, Math.round(value / 60)) });
  if (value < 86400) return t('il y a {n} h', { n: Math.round(value / 3600) });
  return t('il y a {n} j', { n: Math.round(value / 86400) });
}

const KNOWN_ERRORS: [RegExp, string][] = [
  [/\bUnknown system\b/, 'Console inconnue de ROMDeck'],
  [/\bUnknown ROM\b/, 'Jeu introuvable dans la bibliothèque'],
  [/\bUnsafe (destination|staging|staging file|bundle staging|replacement journal)\b/, 'Emplacement refusé : hors des dossiers autorisés ; rien n’a été écrit'],
  [/\bRoot not configured\b/, 'Dossier non configuré dans les Paramètres'],
  [/\bRelease not found\b/, 'Version introuvable dans le catalogue'],
  [/\bSource changed during copy\b/, 'Le fichier source a changé pendant la copie ; relancer l’import'],
  [/\bSource removed during copy\b/, 'Le fichier source a été retiré pendant la copie ; rien n’a été installé'],
  [/\bSource outside configured roots\b/, 'Fichier hors des dossiers autorisés (Paramètres › Dossiers)'],
  [/\bExtension incompatible with system\b/, 'Format de fichier non pris en charge pour cette console'],
  [/\bInterrupted replacement needs manual recovery\b/, 'Remplacement interrompu : l’ancienne version est gardée à côté du jeu ; vérification manuelle nécessaire'],
  [/\b(Unsupported|Invalid) multi-file ROM bundle\b/, 'Archive multi-fichier non prise en charge'],
  [/\bInvalid expected SHA-256\b/, 'Empreinte SHA-256 attendue invalide'],
  [/\bRedirect to non-HTTPS blocked\b/, 'Redirection non sécurisée refusée'],
  [/\bConfigure install_root first\b/, 'Dossier d’installation non configuré (Paramètres › Stockages)'],
  [/^(ValueError: )?Invalid setting$/, 'Réglage invalide'],
  [/\bConfigure the GameSourceHub URL first\b/, 'Aucune adresse GameSourceHub configurée (Paramètres › Store)'],
  [/\bDownload directory (does not exist|removed during transfer)\b/, 'Dossier de téléchargement introuvable ; rien n’a été écrit ailleurs'],
  [/\bSHA-256 mismatch\b/, 'Fichier reçu différent de celui attendu (empreinte SHA-256) ; il a été écarté'],
  [/\bexceeds (configured )?size limit\b/, 'Fichier plus gros que la limite autorisée'],
  [/^(IncompleteDownload|IncompleteRead)\b|Incomplete server response/, 'Transfert interrompu par le serveur ; relancer reprendra où il s’est arrêté'],
  [/^gaierror\b|Name lookup timed out|Name or service not known|name resolution/i, 'Adresse du fournisseur introuvable (DNS) ; vérifier la connexion'],
  [/^JSONDecodeError\b/, 'Réponse illisible du fournisseur'],
  [/^(TimeoutError|socket\.timeout)\b|timed out/i, 'Délai réseau dépassé'],
  [/^(URLError|ConnectionError|ConnectionRefusedError|ConnectionResetError)\b/, 'Connexion au fournisseur impossible'],
  [/^HTTPError\b|HTTP (4|5)\d\d/, 'Le fournisseur a refusé la requête'],
  [/^PermissionError\b/, 'Accès refusé'],
  [/^FileExistsError\b/, 'Un fichier existe déjà à cette place ; rien n’a été écrasé'],
  [/^FileNotFoundError\b/, 'Fichier introuvable'],
  [/^OSError\b.*(No space left|Insufficient free space)/i, 'Espace disque insuffisant'],
  [/^InterruptedError\b|cancel/i, 'Opération annulée'],
  [/^Interrupted by restart$|^Interrompue par un redémarrage$/, 'Interrompue par un redémarrage'],
];

const LEGACY_DETAILS: Record<string, string> = {
  'Import verified': 'Import vérifié',
  'Download verified': 'Téléchargement vérifié',
  'Verifying downloaded file': 'Vérification du fichier téléchargé',
  'SHA-256 verification': 'Vérification SHA-256',
  'GameSourceHub ROM Discovery refreshed': 'Catalogue GameSourceHub actualisé',
  'Retrieving catalog': 'Récupération du catalogue',
  'Interrupted by restart': 'Interrompue par un redémarrage',
  'Cancelled; retained staging is validated on retry': 'Annulée ; les fichiers temporaires conservés seront revérifiés à la reprise',
};

/** French text for progress details recorded by older builds (kept in the job history). */
export function jobDetailLabel(detail: string): string {
  const text = String(detail || '');
  return LEGACY_DETAILS[text] ? t(LEGACY_DETAILS[text]) : tx(text);
}

/** Plain-language summary; null when the message is already readable French. */
export function jobErrorSummary(message: string): string | null {
  const text = String(message || '').trim();
  if (!text) return null;
  for (const [pattern, label] of KNOWN_ERRORS) if (pattern.test(text)) return t(label);
  // A user-facing exception whose message is already French: show the message itself.
  const french = /^(?:ValueError|RuntimeError|Exception): (.+)$/s.exec(text);
  if (french && /[àâçéèêëîïôûùü’]/i.test(french[1])) return tx(french[1]).slice(0, 240);
  if (/^[A-Z][A-Za-z]+(Error|Exception)\b/.test(text)) return t('Erreur technique');
  return null;
}

const USER_FACING_TYPES = new Set(['Exception', 'ValueError', 'RuntimeError']);

/** Readable message of a rejected RPC. Decky rejects with name "Python Exception",
 *  an empty message and the real error only as the last line(s) of pythonTraceback. */
export function errorText(error: unknown): string {
  const value = error as any;
  const traceback = typeof value?.pythonTraceback === 'string' ? value.pythonTraceback : '';
  if (traceback) {
    const lines = traceback.replace(/\s+$/, '').split('\n');
    let start = -1;
    for (let index = lines.length - 1; index >= 0; index--) {
      if (/^[A-Za-z_][\w.]*: ?/.test(lines[index]) || /^[A-Za-z_][\w.]*$/.test(lines[index])) { start = index; break; }
      if (/^\s/.test(lines[index])) break;
    }
    if (start >= 0) {
      const text = lines.slice(start).join(' ').trim();
      const match = /^([A-Za-z_][\w.]*)(?:: ?(.*))?$/.exec(text);
      if (match) {
        const type = match[1].split('.').pop() || match[1], message = (match[2] || '').trim();
        const plain = message && USER_FACING_TYPES.has(type) ? message : text;
        return plain.slice(0, 400);
      }
    }
  }
  if (value instanceof Error) return (value.message || value.name || 'Erreur inconnue').slice(0, 400);
  return String(error ?? 'Erreur inconnue').slice(0, 400);
}
