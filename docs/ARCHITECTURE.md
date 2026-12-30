# Architecture

**Français** · [English](ARCHITECTURE.en.md)

ROMDeck est un plugin [Decky Loader](https://github.com/SteamDeckHomebrew/decky-loader) : une interface React dans Steam, un backend Python lancé par Decky avec les droits de l'utilisateur, et rien d'autre (aucun service système, aucun droit administrateur).

```text
Steam (mode Jeu)
 ├── panneau d'accès rapide (src/index.tsx)        ── reprendre, état, réglage des manettes en jeu
 └── page /romdeck (src/page.tsx)                  ── Accueil, Bibliothèque, Découvrir, Téléchargements, Systèmes, Paramètres
        │  appels @decky/api (contrat vérifié par scripts/check_contract.py)
        ▼
 main.py ── un pool de threads pour les appels, une file de tâches pour les opérations longues
        │
        ▼
 py_modules/romdeck/service.py
 ├── database.py           base SQLite locale (schéma versionné, copie avant chaque migration)
 ├── scanner.py, relocate.py, discs.py      inventaire en lecture seule, jeux déplacés, jeux multi-disques
 ├── systems.py            registre des consoles (dossier, formats, émulateurs)
 ├── emulators.py, emulator_install.py      détection, profils de lancement, installation Flathub confirmée
 ├── controllers.py        profils manettes par jeu, avec copie de sauvegarde et retour arrière
 ├── bios.py, system_assets.py, retrobios.py   BIOS et firmwares : inventaire, import vérifié par empreinte
 ├── installer.py, uninstall.py             import atomique, désinstallation après aperçu et confirmation
 ├── steam.py, launcher.py                  raccourcis Steam et lanceur utilisé par Steam
 ├── saves.py, emulator_saves.py            instantanés de sauvegardes, emplacement des sauvegardes par émulateur
 ├── jobs.py               file de tâches durable, annulation coopérative, reprise
 ├── download.py, netconnect.py             téléchargements HTTPS bornés, reprise des fichiers partiels
 ├── gsh_store.py, store_install.py, game_acquisition.py   catalogue GameSourceHub (facultatif)
 ├── decklink.py           état du jeu en cours pour DeckLink (facultatif)
 ├── rom_handoff.py, native_ports.py        ROM déposée pour un autre plugin, portages PC natifs (catalogue local)
 └── diagnostics.py, game_diagnostic.py     archives de diagnostic sans chemin privé ni secret
```

## Où vivent les données

Tout reste dans le dossier de données du plugin Decky (`~/homebrew/data/ROMDeck`) : base SQLite, réglages, journaux, tâches, cache d'images, copies de sécurité. Les jeux, BIOS et sauvegardes restent dans les dossiers que vous avez choisis ; ROMDeck n'y écrit que pour une installation, un import ou une restauration que vous avez confirmés.

## Ce qui parle au réseau

Rien sans action de votre part. Les seuls accès réseau sont : l'installation d'un émulateur (Flathub), le catalogue GameSourceHub s'il est configuré, les téléchargements que ce catalogue déclare autorisés, la vérification des mises à jour du plugin et, seulement si vous activez l'option, les jaquettes libretro (avec, une fois par console et par mois, la liste No-Intro ou Redump de libretro-database qui sert à reconnaître les jeux), et la liste des correctifs PS3 quand vous choisissez « Chercher les correctifs » sur la fiche d'un jeu (serveur de correctifs RPCS3, au plus une fois toutes les dix minutes), et, seulement si vous enregistrez une clé, le service de débridage choisi (Real-Debrid ou TorBox) pour les liens d'hébergeurs. Chaque téléchargement est en HTTPS vers un domaine autorisé, avec une taille bornée et une empreinte vérifiée avant import. Les redirections suivent les mêmes règles.

## Ce qui touche Steam

- ROMDeck crée, répare ou retire uniquement les raccourcis qu'il gère. Un raccourci créé par quelqu'un d'autre peut être lié (lecture seule) mais n'est jamais réécrit.
- Il pose la jaquette (et le bandeau, le logo, la capsule quand le catalogue les fournit), sans remplacer une image posée par vous ou par un autre plugin.
- Les jeux se lancent par Steam, avec un petit lanceur qui vérifie les prérequis (BIOS, profil manettes) juste avant le démarrage et explique un refus dans le panneau d'accès rapide.
- Options désactivées par défaut : collections « ROMDeck · <console> » et entrée « ROMDeck » dans le menu Steam.

## Avec les autres plugins

ROMDeck n'importe le code d'aucun autre plugin. Avec DeckLink, il est fournisseur : il émet l'événement `deck-presence:update` (jeu lancé, arrêté, prérequis recalculés) et répond à quelques appels (`get_decklink_activity`, `get_decklink_invite_readiness`). Il ne reprend pas le focus quand un autre plugin a une fenêtre ouverte, et n'écrit pas dans les conteneurs partagés de Steam.

Pour un portage PC natif installé par un autre plugin, ROMDeck propose la ROM possédée d'une console ou d'une empreinte (`rom_handoff.py`, passerelle `romdeck.roms`, `src/romHandoff.tsx`) : le joueur la choisit sur une feuille de ROMDeck, puis elle est déposée au nom attendu par un lien symbolique sur le même disque, par une copie sinon ; l'original n'est jamais déplacé ni modifié, la destination est vérifiée (dossier personnel ou disque monté, aucun fichier existant remplacé). La fiche d'un jeu signale « Version PC native disponible » d'après un catalogue local (`native_ports.py`, `native_ports.json` : console, code de cartouche ou numéro de série, empreinte quand le projet la publie) ; ROMDeck n'installe aucun portage et cette partie n'ouvre aucune connexion.

## Sécurité

- Chemins limités aux dossiers configurés ; les dossiers système et le dossier personnel entier sont refusés.
- Aucune commande construite à partir d'un nom de fichier ; les émulateurs sont lancés avec une liste d'arguments, jamais par un shell.
- Archives tierces : membres dangereux (chemins absolus, `..`, liens) refusés, tailles bornées.
- Aucune suppression automatique de ROM, sauvegarde, BIOS ou raccourci : seulement après aperçu et confirmation. Seule exception : les copies de sauvegarde que ROMDeck écrit avant la mise à jour d'un émulateur ; après chaque nouvelle copie réussie, les trois plus récentes de cet émulateur sont gardées et les plus anciennes retirées. Les sauvegardes elles-mêmes ne sont jamais touchées.
- Les diagnostics masquent les chemins personnels, jetons et secrets.

## Ressources

Le catalogue est paginé et lu à la demande ; les images sont mises en cache sur disque dans une limite réglable ; l'analyse ne calcule l'empreinte complète que jusqu'à une taille réglable, au-delà une identité partielle suffit à retrouver un fichier déplacé. Pendant une partie, le panneau ne s'actualise que toutes les 2 s et les autres minuteries s'arrêtent.
