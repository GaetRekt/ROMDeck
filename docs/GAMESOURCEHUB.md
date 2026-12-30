# GameSourceHub (facultatif)

**Français** · [English](GAMESOURCEHUB.en.md)

ROMDeck fonctionne entièrement sans GameSourceHub : bibliothèque, analyse, import, émulateurs, BIOS importés, manettes, Steam et sauvegardes n'en dépendent pas. GameSourceHub est un service séparé qui publie un **catalogue de jeux rétro** et, pour les fichiers qu'il déclare autorisés, comment les obtenir. Quand son adresse HTTPS est renseignée dans Paramètres, l'onglet Découvrir l'utilise.

## Ce que ROMDeck lui demande

| Besoin | Point d'accès |
|---|---|
| Version du service, révision du catalogue, consoles | `/api/rom-discovery/bootstrap`, `/api/rom-discovery/capabilities` |
| Liste paginée des jeux d'une console, filtres | `/api/rom-discovery/games`, `/api/rom-discovery/facets` |
| Fiche d'un jeu et de ses versions | `/api/rom-discovery/games/<id>`, `/api/rom-discovery/releases/<id>` |
| Vérification avant téléchargement (compatibilité, intégrité, destination) | `/api/rom-store-downloads/releases/<id>/…` |
| Lien prêt d'un hébergeur, quand le service sait le résoudre | `/api/download-resolver/capabilities`, `/api/download-resolver/resolve` |
| Cores RetroArch vérifiés | `/api/rom-store-downloads/core-components/` |
| Images (jaquettes, captures) | `/api/media/` |

ROMDeck ne contacte que l'adresse configurée, et pour les fichiers, uniquement les hôtes HTTPS que la réponse du service autorise pour ce fichier. Les pages déjà vues restent consultables hors ligne depuis un cache local ; une installation exige toujours une vérification fraîche.

## Ce que ROMDeck vérifie lui-même

Les réponses du service sont des indications, pas une autorité :

- la console et le format du fichier doivent correspondre à ce que l'émulateur choisi sait lire ;
- la taille et l'empreinte SHA-256 annoncées sont recalculées sur le fichier téléchargé avant tout import ;
- une archive n'est extraite qu'après contrôle de ses membres (chemins, liens, tailles) ;
- une mise à jour ou un contenu additionnel ne s'applique qu'au même jeu, de la même console, depuis la même source ;
- rien n'est écrasé : un fichier existant est conservé, un remplacement passe par une copie de sauvegarde.

## BIOS et firmwares

Un BIOS ou un firmware n'est téléchargé que si GameSourceHub le déclare explicitement autorisé à la redistribution, et toujours après votre accord ; son empreinte est vérifiée avant placement. Pour tout le reste, ROMDeck guide l'import de vos propres fichiers et les reconnaît par leur empreinte, sans réseau.

## Sans le service

Laissez l'adresse vide : Découvrir propose d'en configurer une ou de continuer sans, et le reste de ROMDeck fonctionne normalement. Si le service est configuré mais injoignable, la bibliothèque reste utilisable et Découvrir affiche les pages en cache.
