# ROMDeck — guide d'utilisation et dépannage manette

**Français** · [English](USER-GUIDE.md)

ROMDeck s'ouvre depuis le menu d'accès rapide (Decky → ROMDeck → « Ouvrir ROMDeck »), ou depuis le menu du bouton Steam si l'option est activée dans Paramètres › Intégration Steam. Il s'utilise entièrement à la manette, en mode Jeu :

| Touche | Action |
|---|---|
| A | valider |
| B | revenir en arrière |
| croix, stick gauche | déplacer la sélection |
| LB / RB | onglet précédent / suivant |
| LT / RT | page précédente / suivante de la liste de filtres sélectionnée, sinon des résultats |
| Y (Découvrir) | réinitialiser les filtres |

Une ligne d'aide rappelle ces touches en bas de l'écran. Les champs de texte ouvrent le clavier virtuel de Steam ; la plupart des réglages se font sans lui.

ROMDeck ne fournit ni jeu, ni BIOS, ni firmware, ni clé protégée. Il ne supprime jamais une ROM, une sauvegarde, un BIOS ou un raccourci Steam sans demande explicite et confirmation.

## Les écrans

### Accueil
- Les compteurs résument la bibliothèque. Quand des fichiers manquent, la case **« Fichiers absents · voir »** ouvre la liste des jeux concernés.
- **Reprendre** affiche vos derniers jeux lancés. Si rien n'est à régler, A relance directement le jeu par Steam ; sinon la fiche s'ouvre, la sélection sur le bouton de jeu.
- **Récemment ajoutés** montre les derniers jeux installés.
- Le panneau d'accès rapide propose aussi « Reprendre : <jeu> », qui ouvre la fiche sans rien lancer.

### Bibliothèque
- Recherche par titre, filtres par **plateforme** (seules les consoles qui ont des jeux), par **état** (« Tous les jeux », « Fichiers absents », « Désinstallés »), filtres rapides (« Jamais lancés », « Ajoutés cette semaine », « À plusieurs ») et par **lettre**.
- 24 jeux par page ; la pagination indique la page et le nombre de jeux.
- La fiche d'un jeu commence par sa jaquette, sa console, sa dernière partie et le bouton de jeu :
  - **Jouer** lance directement par Steam quand le profil manettes est prêt (ou qu'il n'y a rien à régler) ;
  - sinon **Configurer et jouer** ouvre d'abord le dialogue manettes.
- Le reste est rangé en groupes repliables : prérequis et diagnostic, émulateur et manettes, Steam et DeckLink, fichier, sauvegardes et désinstallation. Les groupes ouverts sont mémorisés.

### Dialogue manettes
Le premier écran est court : nombre de joueurs, manette et type de contrôleur de chaque joueur, mode (profil ROMDeck isolé ou configuration actuelle de l'émulateur), puis **Lancer**. « Options avancées » ajoute le test des boutons, le calibrage, la vibration, l'échange des boutons, le profil réutilisable et l'identification des manettes.

### Découvrir (Store GameSourceHub)
Sans service GameSourceHub configuré, l'onglet propose d'en ajouter un ou de continuer sans (voir [GAMESOURCEHUB.md](GAMESOURCEHUB.md)). Il rouvre la dernière console choisie et propose les consoles dont vous avez déjà des jeux.

1. Choisir une console (12 par page, « Consoles suivantes »), puis éventuellement rechercher un titre. Sous chaque titre, une ligne distingue les versions proches : régions, balises (disque, « Virtual Console »…) et nom d'origine quand le titre est en double.
2. **Voir la fiche** → choisir une version → **« Vérifier compatibilité, intégrité et destination »**. Rien n'est téléchargé à cette étape.
3. Si GameSourceHub autorise l'acquisition : **« Préparer l'acquisition autorisée »**. S'il faut choisir un BIOS, les choix arrivent par pages de 8. Ceux déjà installés sont marqués « déjà installé, empreinte conforme », et ceux de la région du jeu passent en premier. ROMDeck ne choisit jamais à votre place.
4. **« Consentir et préparer la console + acquérir + importer »** lance l'opération. Elle apparaît dans Téléchargements.

### Téléchargements
Chaque opération indique son type, son état (En attente, En cours, Terminée, Échec, Annulée, Interrompue), sa progression et son ancienneté. Une notification Steam signale la fin d'une installation (« Prêt à jouer : <jeu> ») ou un échec ; pendant une partie, elle attend le retour dans Steam. En cas d'échec, une phrase simple résume le problème ; la ligne « Détail technique » garde le message exact pour un diagnostic. Les opérations reprenables proposent une reprise après nouvelle vérification.

### Systèmes
Chaque console indique « Profil configuré » ou « À configurer » et son nombre de jeux. Les filtres « Avec des jeux » et « Profil configuré » raccourcissent la liste. « Détecter et configurer automatiquement » cherche un émulateur installé ; aucun émulateur n'est installé ni modifié sans confirmation.

Un émulateur manquant s'installe sur confirmation, sans droits administrateur : depuis Flathub si Flatpak est présent, sinon dans sa version portable officielle (`~/Applications`, empreinte vérifiée avant installation). La liste des émulateurs, de leurs versions portables et de leurs mises à jour est dans [EMULATORS.md](EMULATORS.md).

### Paramètres
Des raccourcis en tête mènent directement à chaque section. Principaux réglages :
- **Dossiers** : une ligne par dossier de ROMs, BIOS ou sauvegardes, avec son état et « Retirer » ; « Ajouter un dossier » ouvre le sélecteur de Steam. Chaque changement est enregistré aussitôt.
- **Sauvegardes des jeux** : emplacement des sauvegardes par émulateur, avec « Tout mettre dans … ».
- **Analyse** : analyser un dossier, ou « Vérifier ma bibliothèque » (empreinte des jeux installés par ROMDeck, rien n'est modifié).
- **Intégration Steam** : collections « ROMDeck · <console> », entrée dans le menu Steam, jaquettes libretro pour les jeux sans catalogue et mode « Bibliothèque seule » (sans Découvrir), tous désactivés par défaut. « Émulateurs portables officiels » fait préférer les versions portables à Flathub même quand Flatpak est présent.
- **Réglages avancés** : actualisation du catalogue, taille du cache des images, limite de l'empreinte complète à l'analyse.
- **Espace disque** : nettoyage des téléchargements conservés et des copies de sécurité, toujours après confirmation.
- **Exporter ou importer les réglages** : un fichier pour réinstaller une console ou changer de machine ; l'import montre d'abord ce qui sera appliqué.
- **Mise à jour de ROMDeck** : vérification automatique toutes les 6 h (une notification par nouvelle version), puis « Émulateurs toujours à jour », activé par défaut : toutes les 6 h, jamais pendant un jeu, les émulateurs portables installés par ROMDeck et les émulateurs Flathub sont mis à jour, sauvegardes copiées avant ; « Mettre à jour les émulateurs maintenant » le fait tout de suite. Les émulateurs d'EmuDeck restent gérés par EmuDeck.

« Générer un diagnostic » crée une archive sans chemin privé ni secret.

## Dépannage

**La sélection a disparu de l'écran.** Appuyer sur une direction : ROMDeck replace la sélection sur l'onglet actif du menu. Les fenêtres de Steam (menu Guide, accès rapide) gardent la main tant qu'elles sont ouvertes.

**Une manette n'est pas reconnue par le jeu.** Ouvrir **Configurer les manettes**, puis « Options avancées » et **« Identifier les manettes »**, et vérifier le port et le type émulé de chaque joueur. Le profil peut être enregistré pour la console et restauré plus tard.

**« Fermer l'émulateur avant de modifier sa configuration ».** L'émulateur tourne encore (y compris dans Flatpak). Quitter le jeu depuis Steam, puis recommencer.

**« … est déjà ouvert ; quitter l'émulateur avant de relancer un jeu ».** Une instance du même émulateur Flatpak est déjà lancée ; ROMDeck refuse d'en ouvrir une seconde.

**Un jeu est marqué « Fichier absent ».** Le fichier n'est plus à son emplacement : déplacé, renommé ou support débranché. Un jeu désinstallé par ROMDeck est marqué « Désinstallé » à part (filtre « Désinstallés ») ; il se réinstalle depuis Découvrir ou un import local. S'il a été déplacé dans un de vos dossiers ROM ou d'installation, ouvrir la fiche puis **« Retrouver le fichier déplacé »**. ROMDeck cherche un fichier strictement identique (même empreinte SHA-256) et le relie au jeu après confirmation, sans le copier ni le déplacer.

**Le Store affiche « catalogue périmé » ou « hors ligne ».** « Vérifier le Store » relit GameSourceHub. Une installation exige toujours une vérification réseau fraîche.

**L'émulateur se ferme aussitôt.** Ouvrir la fiche du jeu : ROMDeck garde la fin de ce qu'a écrit l'émulateur au dernier lancement (fichier privé, jamais exporté), ce qui donne en général la raison (BIOS, fichier, réglage).

**Ouvrir le menu de l'émulateur en jeu.** Select + Start pour RetroArch ; Select + R3 pour PCSX2, DuckStation et PPSSPP (sauvegardes d'état, réglages, quitter).

**Un BIOS est demandé.** Pour du contenu protégé, importer votre propre dump depuis la fiche système. ROMDeck vérifie son empreinte avant de le placer et n'en télécharge un qu'avec l'autorisation déclarée par GameSourceHub.

## Données et confidentialité

Toutes les données restent sur l'appareil (`~/homebrew/data/ROMDeck`). Les diagnostics excluent les chemins privés, jetons et secrets. Voir aussi le README, section « Données et confidentialité ».
