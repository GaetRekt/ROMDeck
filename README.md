<p align="center">
  <b>Français</b> · <a href="README.en.md">English</a>
</p>

<p align="center">
  <img src="assets/brand/romdeck-banner.svg" width="100%" alt="ROMDeck — vos jeux rétro dans Steam, à la manette">
</p>

<p align="center">
  <a href="https://github.com/GaetRekt/ROMDeck/releases"><img alt="Statut : alpha expérimentale" src="https://img.shields.io/badge/statut-alpha%20exp%C3%A9rimentale-f0b429?style=for-the-badge&labelColor=0c1523"></a>
  <img alt="Consoles vérifiées" src="https://img.shields.io/badge/consoles%20v%C3%A9rifi%C3%A9es-96-8ce2c0?style=for-the-badge&labelColor=0c1523">
  <img alt="Émulateurs installés par ROMDeck" src="https://img.shields.io/badge/%C3%A9mulateurs%20install%C3%A9s-38-8ce2c0?style=for-the-badge&labelColor=0c1523">
  <img alt="Decky Loader" src="https://img.shields.io/badge/Decky%20Loader-plugin-8ce2c0?style=for-the-badge&labelColor=0c1523">
  <img alt="SteamOS et Linux" src="https://img.shields.io/badge/SteamOS%20%C2%B7%20Linux-mode%20Jeu-8ce2c0?style=for-the-badge&labelColor=0c1523">
  <a href="LICENSE"><img alt="Licence MIT" src="https://img.shields.io/badge/licence-MIT-8ce2c0?style=for-the-badge&labelColor=0c1523"></a>
</p>

<p align="center"><b>Vos jeux rétro dans le mode Jeu de Steam : bibliothèque, émulateurs, BIOS et lancement, à la manette.</b></p>

<!-- ai-notice -->
> [!IMPORTANT]
> **Projet réalisé avec l'IA, à l'état d'ébauche.** Le code et la documentation de ce dépôt ont été écrits avec l'aide de l'intelligence artificielle. Ce n'est pas un produit fini : il sert à proposer des idées et à montrer ce qu'il est possible de faire. Essayez-le, inspirez-vous-en, reprenez-le ; il est fourni sans garantie ni suivi promis.

> [!WARNING]
> ⚠️ **Projet expérimental, pas pour la production.** Testé sur une console de test.
> Installez-le sur une machine de test, sauvegardez vos données avant toute mise à jour et attendez-vous à des défauts.
> Aucune garantie n'est donnée.

## Sommaire

- [Présentation](#présentation)
- [Fonctionnalités](#fonctionnalités)
- [Consoles qui fonctionnent](#consoles)
- [Émulateurs](#emulateurs)
- [Captures](#captures)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Réglages](#réglages)
- [Compatibilité et limites](#compatibilité-et-limites)
- [Plugins associés](#plugins-associés)
- [Confidentialité](#confidentialité)
- [Dépannage](#dépannage)
- [Construire depuis les sources](#construire-depuis-les-sources)
- [Licence](#licence)
- [Crédits](#crédits)

## Présentation

**ROMDeck transforme le mode Jeu de Steam en console rétro.** Vos jeux de NES, Mega Drive, PlayStation, GameCube et des dizaines d'autres consoles apparaissent dans une vraie bibliothèque, avec leur jaquette. ROMDeck choisit le bon émulateur, vérifie ce qui manque, ajoute le jeu à Steam et le lance en un appui. Tout se fait à la manette, sans clavier.

**Pour qui ?** Les joueurs qui ont un PC de salon, une Steam Deck ou une console Linux en mode Jeu, avec Decky Loader, et leurs propres jeux rétro.

**Quel problème ?** Jouer à des jeux émulés en mode Jeu demande d'ordinaire d'installer et de régler chaque émulateur, de placer les BIOS, de configurer les manettes et de créer les raccourcis Steam à la main, souvent au clavier. ROMDeck fait tout cela depuis la manette et dit clairement ce qui manque quand un jeu ne peut pas encore se lancer.

<p align="center">
  <img src="assets/screenshots/parcours.gif" width="80%" alt="Le catalogue, puis Rejouer sur l'accueil, puis la partie">
</p>

```mermaid
flowchart LR
  A[Vos dossiers de jeux] --> B(ROMDeck)
  C[Catalogue GameSourceHub<br/>facultatif] -.-> B
  B --> D{Prêt ?}
  D -- émulateur, BIOS,<br/>manettes OK --> E[Raccourci Steam]
  D -- il manque quelque chose --> F[ROMDeck propose<br/>la solution]
  F --> D
  E --> G((Jouer))
```

- **Sur votre appareil, rien d'autre** : ROMDeck est un plugin Decky Loader. Ses données restent dans son dossier ; vos jeux, BIOS et sauvegardes restent dans vos dossiers.
- **Réseau limité et réglable** : par défaut, seulement la recherche de mises à jour, la sienne et celles des émulateurs ; le reste suit vos demandes ([détail](#confidentialité)).
- **Steam reste maître chez lui** : ROMDeck ne touche qu'aux raccourcis qu'il a créés, et garde les images posées par vous ou par un autre plugin.
- **Rien n'est supprimé sans vous** : aucun jeu, sauvegarde, BIOS ou raccourci n'est effacé sans votre confirmation.

Pour aller plus loin : [l'architecture](docs/ARCHITECTURE.md).

## Fonctionnalités

| | |
|---|---|
| 🎮 **Tout à la manette** | A pour valider, B pour revenir, LB/RB pour changer d'onglet, LT/RT pour tourner les pages. Pensé pour un écran de salon. |
| 📚 **Une vraie bibliothèque** | Vos dossiers de jeux sont analysés : console reconnue, jaquette, dernière partie, filtres (jamais lancés, à plusieurs, par lettre). Un jeu déplacé est retrouvé tout seul. |
| ▶️ **Jouer en un appui** | « Jouer » lance le jeu par Steam quand tout est prêt. Sinon, ROMDeck dit exactement ce qui manque et comment le régler. |
| 🧩 **Émulateurs et BIOS** | Le bon émulateur est proposé pour chaque console et s'installe sur confirmation, sans droits administrateur. Vos BIOS sont reconnus par leur empreinte. |
| 🪄 **Préparation automatique** | « Tout préparer » montre ce qui va être installé, puis installe et configure émulateurs et BIOS après une seule confirmation ; « Réparer automatiquement » reprend un lancement raté. |
| 📦 **Sans Flatpak, quel que soit le système** | 25 émulateurs existent en version portable officielle (RetroArch, PCSX2, Dolphin, DuckStation, PPSSPP, RPCS3, Ryubing, Cemu, xemu…), vérifiée avant installation par l'empreinte du projet quand il en publie une. |
| 🔄 **Émulateurs à jour tout seuls** | Toutes les 6 heures par défaut, jamais pendant un jeu : les versions portables et les émulateurs Flathub sont mis à jour tout seuls, sauvegardes copiées avant. |
| 🌍 **Jouer à plusieurs en réseau** | Netplay RetroArch, Flycast et Dolphin, salons Eden et Azahar, ad hoc PSP, sans-fil local Switch par Ryubing (parties publiques et groupes privés), avec les amis de DeckLink. |
| 🕹️ **Manettes par jeu** | Joueurs, ports, type de manette et boutons, enregistrés pour chaque jeu, avec retour arrière possible. |
| 💾 **Sauvegardes protégées** | Emplacement réglable par émulateur, instantanés, et copie automatique avant chaque mise à jour d'émulateur. |
| 🟦 **Intégré à Steam** | Raccourcis Steam avec l'illustration du jeu (format boîtier de la console en option), panneau d'accès rapide pendant la partie, menu de l'émulateur à la manette (Select + Start pour RetroArch, Select + R3 pour PCSX2, DuckStation et PPSSPP). |
| 🔍 **Diagnostic** | Pour chaque jeu, ROMDeck dit ce qui manque et garde la fin de ce qu'a écrit l'émulateur au dernier lancement : un émulateur qui se ferme aussitôt laisse sa raison. |
| 🌐 **Catalogue facultatif** | Relié à un service GameSourceHub, l'onglet **Catalogue** parcourt des jeux rétro, console par console. Sans lui, tout le reste fonctionne. |

<h2 id="consoles">Consoles qui fonctionnent</h2>

<!-- consoles:start (généré par scripts/consoles_doc.py) -->
**96 consoles vérifiées** sur 146 reconnues : un jeu lancé depuis Steam a atteint son écran titre sur la machine de test. Le détail (formats, émulateurs) est dans [docs/CONSOLES.md](docs/CONSOLES.md).

| | Vérifiées ✅ | Reconnues, pas encore essayées |
|---|---|---|
| **Nintendo** | Nintendo Entertainment System · Famicom Disk System · Super Nintendo · Satellaview · Sufami Turbo · Nintendo 64 · Nintendo Virtual Boy · Game Boy · Game Boy Color · Game Boy Advance · Pokémon Mini · Nintendo DS · Nintendo 3DS · GameCube · Nintendo Wii · Nintendo Wii U · Nintendo Switch | Game & Watch · Metroid Prime Trilogy / PrimeHack · Nintendo Switch 2 |
| **Sega** | Sega SG-1000 · Sega Master System · Sega Game Gear · Sega Mega Drive · Sega Pico · Sega CD · Sega 32X · Sega Saturn · Dreamcast · Sega NAOMI | Sega Model 2 · Sega Model 3 |
| **Sony** | PlayStation · PlayStation 2 · PlayStation 3 · PlayStation Portable · PlayStation Vita | PlayStation 4 · PlayStation 5 |
| **Microsoft** | Xbox · Xbox 360 | Microsoft Xbox One |
| **NEC** | PC Engine · PC Engine SuperGrafx · PC Engine CD · NEC PC-FX · NEC PC-98 | — |
| **SNK** | Neo Geo · Neo Geo CD · Neo Geo Pocket · Neo Geo Pocket Color | — |
| **Atari** | Atari 2600 · Atari 5200 · Atari 7800 · Atari 8-bit · Atari Lynx · Atari Jaguar · Atari ST | Atari Jaguar CD |
| **Commodore** | Commodore PET · Commodore VIC-20 · Commodore 16 / Plus/4 · Commodore 64 · Commodore Amiga · Commodore Amiga 600 · Commodore Amiga 1200 · Commodore Amiga CD32 | Commodore Max Machine |
| **Bandai** | Bandai WonderSwan · Bandai WonderSwan Color | — |
| **Arcade** | Arcade · MAME · FinalBurn Neo | Sammy Atomiswave |
| **Ordinateurs** | MSX · MSX2 · Amstrad CPC · Sinclair ZX81 · Sinclair ZX Spectrum · Tandy TRS-80 Color Computer · Dragon 32/64 · Tangerine Oric · Sharp X68000 · DOS · ScummVM · Z-machine (Infocom) | Amstrad PCW · Timex Sinclair 1000 · Sinclair QL · SAM Coupé · Tandy TRS-80 · Apple I · Apple II · Apple IIGS · BBC Micro · Acorn Electron · Acorn Atom · Acorn Archimedes · Fujitsu FM-7 · Fujitsu FM Towns · NEC PC-8801 · Sharp MZ-700 · TI-99/4A · Mattel Aquarius · Coleco Adam · Tatung Einstein · Enterprise 64/128 · Memotech MTX512 · Camputers Lynx · Exidy Sorcerer · VTech Laser VZ200 · Kaypro II · Luxor ABC 800 · Interact Family Computer · Robotron Z 1013 · Galaksija · PEL Varaždin Orao · Elektronika BK · Wang VS |
| **Autres consoles** | Fairchild Channel F · Magnavox Odyssey² · Mattel Intellivision · ColecoVision · GCE Vectrex · Bally Astrocade · Emerson Arcadia 2001 · RCA Studio II · VTech CreatiVision · Casio PV-1000 · Casio PV-2000 · Epoch Super Cassette Vision · Entex Adventure Vision · Amstrad GX4000 · 3DO · Philips CD-i · Watara Supervision · Bit Corporation Gamate · Hartung Game Master · Tiger Game.com · Funtech Super A'Can | Casio Loopy · GamePark GP32 · Nokia N-Gage · Super Control Station · LaserDisc · Action Max |
<!-- consoles:end -->

<h2 id="emulateurs">Émulateurs</h2>

<!-- emulators:start (généré par scripts/emulators_doc.py) -->
**38 émulateurs installés par ROMDeck** sur 45 pris en charge, sans droits administrateur. **25 existent en version portable officielle** : ils s’installent même sans Flatpak, quel que soit le système. **38 se mettent à jour tout seuls**, jamais pendant un jeu.

Mis à jour automatiquement en version portable : RetroArch, Mesen, puNES, RMG, Gopher64, mGBA, melonDS, Azahar, Dolphin, Cemu, Eden, Ryubing, Lichii BC-250, xemu, Xenia Canary, Flycast, DuckStation, PCSX2, RPCS3, PPSSPP, Vita3K, openMSX, Atari800, DOSBox Staging, Amiberry ; et tous les émulateurs Flathub. Détail par émulateur : [docs/EMULATORS.md](docs/EMULATORS.md).
<!-- emulators:end -->

## Captures

<table>
  <tr>
    <td width="50%"><img src="assets/screenshots/accueil.jpg" alt="Accueil"><br><sub><b>Accueil</b> — reprendre une partie, jeux récents</sub></td>
    <td width="50%"><img src="assets/screenshots/bibliotheque.jpg" alt="Bibliothèque"><br><sub><b>Bibliothèque</b> — vos jeux, console par console</sub></td>
  </tr>
  <tr>
    <td><img src="assets/screenshots/fiche-jeu.jpg" alt="Fiche d'un jeu"><br><sub><b>Fiche d'un jeu</b> — « Jouer » en un appui</sub></td>
    <td><img src="assets/screenshots/manettes.jpg" alt="Manettes"><br><sub><b>Manettes</b> — joueurs et type de manette avant de jouer</sub></td>
  </tr>
  <tr>
    <td><img src="assets/screenshots/decouvrir.jpg" alt="Catalogue"><br><sub><b>Catalogue</b> — les jeux du service, avec leur jaquette</sub></td>
    <td><img src="assets/screenshots/fiche-catalogue.jpg" alt="Fiche du catalogue"><br><sub><b>Fiche du catalogue</b> — description, captures et versions</sub></td>
  </tr>
  <tr>
    <td><img src="assets/screenshots/en-jeu.jpg" alt="Une partie"><br><sub><b>En jeu</b> — lancé par Steam, plein écran</sub></td>
    <td><img src="assets/screenshots/parametres.jpg" alt="Paramètres"><br><sub><b>Paramètres</b> — dossiers, sauvegardes, options</sub></td>
  </tr>
</table>

<p align="center"><a href="docs/GALLERY.md"><b>Voir toutes les captures →</b></a><br><sub>Captures de décembre 2026, avec des jeux libres. L'interface suit la langue de Steam (français ou anglais).</sub></p>

## Installation

1. Installez [Decky Loader](https://decky.xyz) sur votre machine (SteamOS ou Linux en mode Jeu).
2. Téléchargez `ROMDeck-…-decky.zip` depuis la [dernière version](https://github.com/GaetRekt/ROMDeck/releases).
3. Dans Decky : **Paramètres › Développeur › Installer un plugin depuis un ZIP**.
4. Ouvrez le menu d'accès rapide (bouton **⋯**), onglet Decky, **ROMDeck › Ouvrir Consoles**, puis ajoutez vos dossiers de jeux dans **Paramètres › Dossiers**.

Les mises à jour suivantes se font depuis **Paramètres › Mises à jour**. Le [guide d'installation](docs/INSTALLATION.md) détaille la vérification de l'archive ; pour revenir en arrière, réinstallez l'archive de la version voulue.

## Utilisation

1. **Bibliothèque** : vos jeux analysés, par console, avec filtres et recherche. Ouvrez la fiche d'un jeu.
2. **Fiche d'un jeu** : « Jouer » quand tout est prêt ; sinon « Prérequis et diagnostic » dit ce qui manque (émulateur, BIOS, manettes) et propose la correction.
3. **Systèmes** : l'état de chaque console et de son émulateur, installation sur confirmation.
4. **Catalogue** (facultatif) : les jeux du service GameSourceHub, console par console.
5. **Téléchargements** et **Paramètres** : tâches en cours, dossiers, sauvegardes, mises à jour.

| Touche | Action |
|:---:|---|
| **A** / **B** | valider / revenir |
| **LB** / **RB** | onglet précédent / suivant |
| **LT** / **RT** | page précédente / suivante |
| **Y** | réinitialiser les filtres (Catalogue) |

Chaque écran est décrit dans le [guide d'utilisation](docs/GUIDE-UTILISATEUR.md).

## Réglages

Tout se règle à la manette dans l'onglet **Paramètres**, rangé en sections :

| Section | Ce qu'on y règle |
|---|---|
| Dossiers et fournisseurs | dossiers de ROMs, de BIOS et de sauvegardes, dossier d'installation, téléchargements temporaires, adresse du catalogue (facultatif), domaines HTTPS de téléchargement autorisés |
| Sauvegardes des jeux | emplacement par émulateur, déclaration des sauvegardes à Ludusavi |
| Analyse locale | analyse des dossiers, vérification de la bibliothèque, import de listes EmulationStation |
| Intégration Steam | collections par console, jaquettes au format boîtier, entrée « Consoles » du menu Steam, « Bibliothèque seule », émulateurs portables officiels, jaquettes libretro, pseudo en réseau, boutons Nintendo |
| Paramètres avancés | serveur RomM et service de débridage (facultatifs), fréquence d'actualisation du catalogue, cache des images, limite d'empreinte SHA-256 |
| Espace disque | téléchargements conservés et copies de sécurité, avec ce que chaque nettoyage libère |
| Exporter ou importer les réglages | un fichier de réglages, sans clé ni jeton |
| Mise à jour | ROMDeck : vérification toutes les 6 h, installation par Decky Loader sur confirmation. Émulateurs : automatique ou non, fréquence, retour à la version précédente d'un émulateur |

## Compatibilité et limites

- **Systèmes** : SteamOS ou Linux en mode Jeu de Steam, avec Decky Loader, sur processeur x86-64. Essayé sur une machine virtuelle de test et sur une console de salon sous Linux ; les autres configurations ne sont pas qualifiées.
- **Consoles** : seules les consoles marquées ✅ ont un jeu vérifié jusqu'à l'écran titre ; les autres sont reconnues mais pas encore essayées ([détail](docs/CONSOLES.md)).
- **Vos fichiers** : ROMDeck ne fournit ni jeu, ni BIOS, ni firmware, ni clé ; certaines consoles ne démarrent pas sans les vôtres.
- **Émulateurs** : quelques versions portables ne démarrent pas encore certains jeux ; l'état de chacun est dans [docs/EMULATORS.md](docs/EMULATORS.md).
- **Jeu en réseau** : les deux joueurs doivent avoir le même jeu et une version compatible de l'émulateur ; par Internet, il passe par DeckLink.
- **Nouveau client Steam et Decky Loader 4** : avec le client Steam de décembre 2026, utilisez Decky Loader 4.0 (Decky 3.3.1 ne charge plus son interface avec ce client) ; sous Decky 4, l'arrêt et le rechargement de ROMDeck prennent moins d'une seconde.
- **Statut alpha** : l'interface et les réglages peuvent changer d'une version à l'autre ; les changements sont dans le [journal des versions](CHANGELOG.md).

## Plugins associés

ROMDeck fonctionne seul. Il ne prend pas la main quand un autre plugin a une fenêtre ouverte.

| Plugin | Ce qui passe entre eux | S'il est absent |
|---|---|---|
| [DeckLink](https://github.com/GaetRekt/DeckLink) | Vos amis voient à quoi vous jouez (console, émulateur) et rejoignent vos parties en réseau (netplay, salons, sans-fil local Switch) ; la fiche Steam d'un jeu montre les amis qui y jouent. | Réseau local et salons publics seulement ; pas d'amis affichés. |
| [SplitDeck](https://github.com/GaetRekt/SplitDeck) | Plugin frère pour l'écran partagé des jeux PC qui n'en ont pas ; les deux n'échangent rien. | Rien ne change. |
| [GameDeck](https://github.com/GaetRekt/GameDeck) | Le magasin des jeux PC ; l'entrée « Consoles » de ROMDeck se place à côté dans le menu de Steam. ROMDeck sait aussi lui proposer vos ROMs et lui confier l'installation d'un portage PC ; GameDeck ne s'en sert pas encore. | L'entrée « Consoles » se place après Bibliothèque. |
| [NovaHome](https://github.com/GaetRekt/NovaHome) | Les jeux de ROMDeck apparaissent dans son magasin commun et dans sa recherche, d'où l'on peut les installer et les lancer. | Rien ne change : tout se fait depuis ROMDeck. |
| [ConsoleDeck](https://github.com/GaetRekt/ConsoleDeck) | Reçoit les notifications de ROMDeck dans sa file et lui dit quand rester silencieux. | Notifications ordinaires de Steam. |

Le catalogue facultatif vient d'un service GameSourceHub ([contrat](docs/GAMESOURCEHUB.md)).

## Confidentialité

- **Ce qui est stocké** : tout reste sur la console, dans le dossier de données du plugin (`~/homebrew/data/ROMDeck`) : base SQLite, réglages, journaux, tâches, cache d'images, copies de sécurité. Les jeux, BIOS et sauvegardes restent dans vos dossiers ; ROMDeck y écrit pour une installation, un import ou une restauration que vous confirmez. Deux exceptions automatiques, sans jamais remplacer un fichier de jeu ni un BIOS : il copie dans votre dossier BIOS les BIOS que vous avez déjà ailleurs sur la console, et il déclare les sauvegardes de vos jeux à Ludusavi si ce dernier est configuré (désactivable dans **Paramètres › Sauvegardes**). Un jeton RomM ou une clé de débridage est gardé dans un fichier lisible par ROMDeck seul (0600), jamais affiché, journalisé ni exporté.
- **Ce qui sort sur le réseau** : par défaut, une recherche de mise à jour de ROMDeck et des émulateurs toutes les 6 h (Flathub ou la page de publication officielle du projet) ; les émulateurs sont mis à jour tout seuls, jamais pendant un jeu. Les deux se désactivent dans **Paramètres › Mises à jour**. Le reste suit vos choix : installation d'un émulateur, catalogue GameSourceHub et téléchargements qu'il autorise, salons publics, jaquettes libretro, correctifs PS3/Xbox 360, serveur RomM, service de débridage.
- **Transport** : HTTPS, sauf les listes publiques de salons RetroArch et PPSSPP (lues en HTTP), un serveur RomM de votre réseau local et la page de saisie depuis le téléphone. L'empreinte publiée par la source est vérifiée quand elle existe ; quelques émulateurs et certains fichiers du catalogue n'en ont pas, ROMDeck mesure alors la sienne.
- **Aucune mesure d'audience**, aucun compte, aucun envoi de la liste de vos jeux. Le rapport de diagnostic que vous exportez ne contient ni chemin privé ni secret.

## Dépannage

<details>
<summary><b>ROMDeck fournit-il des jeux ou des BIOS ?</b></summary>

Non. Vous utilisez vos propres fichiers. Avec un catalogue GameSourceHub, ROMDeck ne télécharge que ce que ce service déclare autorisé, et vérifie chaque fichier avant de l'installer.
</details>

<details>
<summary><b>Faut-il EmuDeck, RetroDECK ou ES-DE ?</b></summary>

Non. ROMDeck reconnaît leurs dossiers s'ils sont là, et fonctionne aussi bien sans eux.
</details>

<details>
<summary><b>Faut-il Flatpak ? Et les mises à jour des émulateurs ?</b></summary>

Non. Sans Flatpak, ROMDeck installe la version portable officielle de l'émulateur dans `~/Applications`, après vérification de son empreinte quand le projet en publie une ; avec Flatpak, il prend Flathub, sauf si « Émulateurs portables officiels » est activé. « Mettre à jour les émulateurs automatiquement » (activé par défaut) les met à jour toutes les 6 h, jamais pendant un jeu ; la fréquence se règle. Un émulateur installé par EmuDeck ou par le système reste tel quel. La liste complète est dans [docs/EMULATORS.md](docs/EMULATORS.md).
</details>

<details>
<summary><b>Et sans GameSourceHub ?</b></summary>

Tout fonctionne sauf l'onglet Catalogue : bibliothèque, émulateurs, BIOS, manettes, Steam, sauvegardes. Le mode « Bibliothèque seule » masque Catalogue, et une option affiche des jaquettes publiques (libretro) pour les jeux sans catalogue.
</details>

<details>
<summary><b>Un jeu ne se lance pas, que faire ?</b></summary>

Ouvrez sa fiche : le groupe « Prérequis et diagnostic » dit ce qui bloque et propose la correction. « Exporter le diagnostic de ce jeu » crée un rapport sans chemin privé, à joindre à un signalement.
</details>

<details>
<summary><b>Fonctionne-t-il avec les autres plugins Decky ?</b></summary>

Oui. ROMDeck ne prend pas la main quand un autre plugin a une fenêtre ouverte. Avec [DeckLink](https://github.com/GaetRekt/DeckLink), vos amis voient à quoi vous jouez ; sans lui, rien ne change.
</details>

## Construire depuis les sources

Il faut Node.js 20 ou plus récent, npm et Python 3.10 ou plus récent.

```bash
npm ci --ignore-scripts                                          # dépendances verrouillées
npm run typecheck && npm run build                               # vérification TypeScript, puis dist/index.js
python3 scripts/check_contract.py                                # appels entre l'interface et le backend
python3 scripts/package.py && python3 scripts/check_artifacts.py # archives dans release/
```

`release/ROMDeck-…-decky.zip` s'installe par Decky (**Paramètres › Développeur › Installer un plugin depuis un ZIP**).

[Contribuer](docs/CONTRIBUTING.md) · [Sécurité](docs/SECURITY.md) · [Journal des versions](CHANGELOG.md)

## Licence

Code sous licence [MIT](LICENSE). Les jeux, BIOS, firmwares, clés et marques de tiers gardent leurs licences et ne font pas partie du projet.

## Crédits

L'interface embarque ces bibliothèques ; le détail et le texte des licences sont dans [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

| Projet | Usage | Licence |
|---|---|---|
| [`@decky/api`](https://github.com/SteamDeckHomebrew/loader-api) | lien avec [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) | LGPL-2.1 |
| [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) | QR de saisie depuis le téléphone | MIT |
| [react-icons](https://github.com/react-icons/react-icons) | icônes | MIT |
| Émulateurs (RetroArch et ses cœurs, Dolphin, PCSX2, DuckStation, PPSSPP, Ryubing…) | installés sur confirmation depuis leurs sources officielles, jamais embarqués | la licence publiée par chaque projet ; liste : [docs/EMULATORS.md](docs/EMULATORS.md) |
| [libretro-thumbnails](https://github.com/libretro-thumbnails/libretro-thumbnails) | jaquettes publiques facultatives | celle du dépôt libretro |
| [libretro-database](https://github.com/libretro/libretro-database) | listes No-Intro et Redump lues à la demande pour reconnaître un jeu, jamais embarquées | CC BY-SA 4.0 |
| [Correctifs de jeux RPCS3](https://wiki.rpcs3.net/index.php?title=Help:Game_Patches) | liste des correctifs PS3 téléchargée à la demande et gardée dans le dossier de données, jamais embarquée ; auteurs affichés sous chaque correctif | CC BY-SA 4.0 |
| EmuDeck, RetroDECK, ES-DE | dossiers reconnus s'ils sont présents, rien n'est copié | la leur |
