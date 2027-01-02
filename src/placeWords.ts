// Places and natures on screen, never a product (charter 3.5 § 9, decision of 20/12/2026 at 14 h 45; design review).
// Every text shown by t() and tx() passes here: the names of the plugins and of the catalogue service give way to the place
// (« Consoles », « la page Amis », « le catalogue ») or disappear. Only « À propos » and « Détails techniques » keep them
// (tTech in i18n.ts). Pure, tested under Node over the whole dictionary (tests/test_place_words_20261221.py).

export const PRODUCT_NAMES = ['ROMDeck', 'DeckLink', 'SplitDeck', 'GameDeck', 'NovaHome', 'ConsoleDeck', 'MediaDeck', 'GameSourceHub'] as const;
const ANY_PRODUCT = new RegExp(`\\b(?:${PRODUCT_NAMES.join('|')})\\b`);

type Rule = [RegExp, string | ((match: string, ...groups: any[]) => string)];

// Order matters: whole phrases first, then a name after a preposition, then a name used as a subject, then as an adjective.
const FR: Rule[] = [
  // whole phrases (startup, updates, menu)
  [/\bROMDeck démarre\b/g, 'Démarrage en cours'],
  [/\bROMDeck met trop de temps à démarrer\b/g, 'Le démarrage prend trop de temps'],
  [/\bROMDeck n’a pas (?:pu )?démarr(?:er|é)/g, 'Le démarrage a échoué'],
  [/\bROMDeck est occupé/g, 'Occupé'],
  [/\bGameSourceHub (prépare|reconstruit) son catalogue/g, 'Le catalogue se $1'],
  [/\bpar ROMDeck puis par\b/g, 'ici puis par'],
  [/\s+pour ROMDeck\b/g, ''],
  [/\bavec ROMDeck\b/g, 'ici'],
  [/\bROMDeck a rencontré une erreur d’affichage/g, 'Erreur d’affichage'],
  [/\bROMDeck est à jour\b/g, 'Cette version est à jour'],
  [/\bROMDeck (\{version\}|\S+) disponible\b/g, 'Version $1 disponible'],
  [/« ROMDeck · <console> »/g, '« <console> »'],
  [/« ROMDeck »/g, '« Consoles »'],
  [/\bROMDeck dans le menu Steam\b/g, 'Consoles dans le menu Steam'],
  [/\[ROMDeck\]\s*/g, ''],
  [/\bbibliothèque ROMDeck\b/g, 'bibliothèque'],
  [/d’avant ROMDeck\b/g, 'd’origine'],
  [/comme avant ROMDeck\b/g, 'comme à l’origine'],
  [/\bhors de ROMDeck\b/g, 'hors d’ici'],
  [/\bjeux PC de GameDeck\b/g, 'jeux PC'],
  [/\s*\(GameDeck\)/g, ''],
  [/\s*\(DeckLink\)/g, ''],
  [/\s+·\s+DeckLink\b/g, ''],
  [/\bAmis DeckLink\b/g, 'Amis'],
  [/\bamis DeckLink\b/g, 'amis'],
  [/\bSteam et DeckLink\b/g, 'Steam et les parties entre amis'],
  [/\bPréparation DeckLink\b/g, 'Préparation réseau'],
  [/\bpour DeckLink\b/g, 'pour jouer entre amis'],
  // 30/12/2026: « la connexion directe chiffrée de : aucune adresse… », the name gone and its preposition left alone
  [/\bconnexion directe chiffrée de DeckLink\b/g, 'connexion directe chiffrée entre amis'],
  [/\bde DeckLink\b/g, 'de la page Amis'],
  [/\b(depuis|dans) DeckLink\b/g, '$1 la page Amis'],
  // the catalogue service
  [/\b([Cc])atalogue (système actuel )?(?:de )?GameSourceHub\b/g, '$1atalogue $2'],
  [/\bStore ROM GameSourceHub\b/g, 'catalogue de jeux'],
  [/\b(?:les téléchargements )?et GameSourceHub\b/g, (m: string) => m.replace('GameSourceHub', 'le catalogue')],
  [/\bde GameSourceHub\b/g, 'du catalogue'],
  [/(^|\s)à GameSourceHub\b/g, '$1au catalogue'],
  [/\b(dont|si|que|où|quand|mais|ou) GameSourceHub\b/g, '$1 le catalogue'],
  [/\bchez GameSourceHub\b/g, 'au catalogue'],
  [/\b(par|dans|depuis|pour) GameSourceHub\b/g, '$1 le catalogue'],
  [/^GameSourceHub \(/g, 'Catalogue ('],
  [/(^|[.!?]\s+|\n)GameSourceHub\b/g, '$1Le catalogue'],
  [/([;:,·]\s+|«\s*|\(\s*)GameSourceHub\b/g, '$1le catalogue'],
  [/\s+·\s+GameSourceHub$/g, ' · catalogue'],
  [/^·\s+GameSourceHub$/g, '· catalogue'],
  [/(\S) GameSourceHub\b/g, '$1 du catalogue'],
  // ROMDeck after a preposition
  [/\bpar ROMDeck\b/g, ''],
  [/\bde ROMDeck\b/g, ''],
  [/\b(dans|Dans) ROMDeck\b/g, '$1 Consoles'],
  [/\b(ouvrez|Ouvrir|ouvrir) ROMDeck\b/g, '$1 Consoles'],
  [/\bdepuis ROMDeck\b/g, 'd’ici'],
  [/\bque ROMDeck\b/g, 'que le plugin'],
  [/^ROMDeck\s+·\s+/g, ''],
  // a name as the subject of a sentence
  [/(^|[.!?]\s+|\n)ROMDeck\b/g, '$1Le plugin'],
  [/([;:,·]\s+|\(\s*)ROMDeck\b/g, '$1le plugin'],
  [/(^|[.!?]\s+|\n)DeckLink\b/g, '$1La page Amis'],
  [/([;:,]\s+)DeckLink\b/g, '$1la page Amis'],
  // a name used as an adjective (« raccourci ROMDeck », « Tunnel DeckLink »)
  [/\s+\b(?:ROMDeck|DeckLink|SplitDeck|GameDeck|NovaHome|ConsoleDeck|MediaDeck)\b/g, ''],
  [/\b(?:ROMDeck|DeckLink|SplitDeck|GameDeck|NovaHome|ConsoleDeck|MediaDeck)\b\s*/g, ''],
];

const VERB = '(?=(?:is|does|did|can|cannot|could|will|would|has|had|never|only|always|keeps|leaves|enters|opens|installs|checks|signs|manages|hands|changes|refuses|detects|reads|validates|adds|creates|confirmed|restored|downloads|guesses|shows|puts|uses|removes|asks|starts|sets|offers|gives|knows|tells|finds|makes|takes|waits|stops|runs|lists|copies|moves|applies|launches|writes|prepares|saves|records|tries|turns|sends|identifies|lets|joins|verifies|replaces|touches|deletes|needs|cleans|kept|found|added|made|did|no|not|now|also|first|then|still|prepared|installed|created|changed|provides|gets|certifies|publishes|declares|requires|allows|forbids|returned|rejected|refuses|provide)\\b)';
const EN: Rule[] = [
  [/\bROMDeck is starting…/g, 'Starting…'],
  [/\bROMDeck is starting\b/g, 'Starting'],
  [/\bROMDeck is taking too long to start\b/g, 'Starting is taking too long'],
  [/\bROMDeck (?:could not|did not) start\b/g, 'Starting failed'],
  [/\bROMDeck is busy\b/g, 'Busy'],
  [/\bROMDeck hit a display error/g, 'Display error'],
  [/\bROMDeck is up to date\b/g, 'This version is up to date'],
  [/\bROMDeck (\{version\}|\S+) available\b/g, 'Version $1 available'],
  [/\bGameSourceHub is (preparing|rebuilding) its catalogue\b/g, 'The catalogue is $1'],
  [/« ROMDeck · <console> »/g, '« <console> »'],
  // English text quotes with “ ” (visual check 25/12/2026).
  [/“ROMDeck · <console>”/g, '“<console>”'],
  [/« ROMDeck »/g, '« Consoles »'],
  [/“ROMDeck”/g, '“Consoles”'],
  [/\bROMDeck in the Steam menu\b/g, 'Consoles in the Steam menu'],
  [/\[ROMDeck\]\s*/g, ''],
  [/\bROMDeck-managed\b/g, 'managed'],
  [/\bthe settings from before ROMDeck\b/g, 'the original settings'],
  [/\bfrom before ROMDeck\b/g, 'from before'],
  [/\boutside ROMDeck\b/g, 'elsewhere'],
  [/\bwith ROMDeck\b/g, 'here'],
  [/\bROMDeck can install it\b/g, 'it can be installed here'],
  [/\bROMDeck can install\b/g, 'installable here'],
  [/\bROMDeck['’]s\b/g, 'its'],
  [/\bwhere GameDeck puts PC games\b/g, 'used for PC games'],
  [/\bby ROMDeck then by\b/g, 'here then by'],
  [/\s+(?:to|for) ROMDeck\b/g, ''],
  [/› ROMDeck (\w)/g, (_m: string, c: string) => '› ' + c.toUpperCase()],
  [/\s*\(GameDeck\)/g, ''],
  [/\s*\(DeckLink\)/g, ''],
  [/\s+·\s+DeckLink\b/g, ''],
  [/\bDeckLink friends\b/g, 'friends'],
  [/\bSteam and DeckLink\b/g, 'Steam and games with friends'],
  [/\bready for DeckLink\b/g, 'ready to play with friends'],
  [/\bDeckLink['’]s encrypted direct connection\b/g, 'the encrypted direct connection between friends'],
  [/\bDeckLink['’]s\b/g, 'the Friends page’s'],
  [/\b(from|in) DeckLink\b/g, '$1 the Friends page'],
  [/\bcompatible GameSourceHub ROM Store\b/g, 'compatible ROM catalogue'],
  [/^GameSourceHub catalogue\b/g, 'Catalogue'],
  [/\b(?:the |a )?GameSourceHub catalogue\b/g, 'the catalogue'],
  [/\bGameSourceHub['’]s current system catalogue\b/g, 'the current system catalogue'],
  [/^GameSourceHub (?=(?:\(|address\b|origin\b|service\b|connection\b|page\b|version\b|response\b|inspection\b|identity\b|import\b|core|plan\b|manifest\b|release\b|BIOS\b))/g, 'Catalogue '],
  [/\bGameSourceHub (?=(?:\(|address\b|origin\b|service\b|connection\b|page\b|version\b|response\b|inspection\b|identity\b|import\b|core|plan\b|manifest\b|release\b|BIOS\b))/g, 'catalogue '],
  [/\b(by|from|at|in|to|for) GameSourceHub\b/g, '$1 the catalogue'],
  [/\b(the|a|an|this|that) GameSourceHub\b/g, '$1 catalogue'],
  [/(^|[.!?]\s+|\n)GameSourceHub\b/g, '$1The catalogue'],
  [/([;:,·]\s+|«\s*|“|\(\s*)GameSourceHub\b/g, '$1the catalogue'],
  [new RegExp('GameSourceHub ' + VERB, 'g'), 'the catalogue '],
  [/(\S) GameSourceHub\b/g, '$1 catalogue'],
  [/\s+(?:by|through) ROMDeck\b/g, ''],
  [/\b(in|In) ROMDeck\b/g, '$1 Consoles'],
  [/\b(open|Open) ROMDeck\b/g, '$1 Consoles'],
  [/\bfrom ROMDeck\b/g, 'from here'],
  [/^ROMDeck\s+·\s+/g, ''],
  [new RegExp('(^|[.!?]\\s+|\\n)ROMDeck ' + VERB, 'g'), '$1The plugin '],
  [new RegExp('ROMDeck ' + VERB, 'g'), 'the plugin '],
  [new RegExp('(^|[.!?]\\s+|\\n)DeckLink ' + VERB, 'g'), '$1The Friends page '],
  [new RegExp('DeckLink ' + VERB, 'g'), 'the Friends page '],
  [/\b(?:the|a|an|this|that|its) ROMDeck\b/gi, (m: string) => m.replace(/\s*ROMDeck/, '')],
  [/\b(?:ROMDeck|DeckLink|SplitDeck|GameDeck|NovaHome|ConsoleDeck|MediaDeck)\b\s*/g, ''],
];

function tidy(text: string, original: string, lang: 'fr' | 'en'): string {
  let out = (lang === 'en' ? text.replace(/ +([;:])/g, '$1') : text).replace(/[ \t]{2,}/g, ' ').replace(/ +([.,…)])(?=\s|$)/g, '$1').replace(/\(\s+/g, '(').replace(/«\s*»|“\s*”/g, '').replace(/\s+·\s*$/g, '');
  // A text that began with the name (« ROMDeck · émulateur… ») gets its capital back.
  if (/^\[?(?:ROMDeck|DeckLink|SplitDeck|GameDeck|NovaHome|ConsoleDeck|MediaDeck|GameSourceHub)\b/.test(original)) out = out.replace(/^(\s*)([a-zà-ÿ])/, (_m, space: string, letter: string) => space + letter.toUpperCase());
  if (!original.startsWith(' ')) out = out.replace(/^\s+/, '');
  if (!original.endsWith(' ')) out = out.replace(/\s+$/, '');
  return out;
}

/** The text without any product name: the place or the action instead (FR or EN rules). */
export function placeWords(text: string, lang: 'fr' | 'en'): string {
  let value = String(text ?? '');
  // No rubric is named « Découvrir » / « Discover »: that is the merged store's name; ROMDeck's is « Catalogue ».
  if (value) value = value.replace(lang === 'fr' ? /\bDécouvrir\b/g : /\bDiscover\b/g, 'Catalogue');
  if (!value || !ANY_PRODUCT.test(value)) return value;
  let out = value;
  for (const [pattern, replacement] of lang === 'fr' ? FR : EN) out = out.replace(pattern, replacement as any);
  return tidy(out, value, lang);
}

/** True when a text names one of the products (the tests' check). */
export function namesProduct(text: string): boolean {
  return ANY_PRODUCT.test(String(text ?? ''));
}
