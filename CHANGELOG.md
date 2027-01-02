# Journal des versions

**Français** · [English](CHANGELOG.en.md)

## 0.10.0-alpha.489 — interface de la console (2 janvier 2027)

- **Nouvelle interface** : la page de ROMDeck suit le thème de la console quand il est installé (une colonne de rubriques, couleurs lues dans le thème) et revient aux composants de Steam sans lui. Le changement de thème est suivi page ouverte.
- **Réglages** : une ligne par section, au lieu de la grille de pastilles de saut.
- **Catalogue** : sur la fiche d'un jeu, seuls les boutons principaux sont pleins ; le bouton qui a le focus se voit de nouveau. Les petits choix ne sont plus rognés en bas.
- **Page Steam d'un jeu** : les blocs de ROMDeck suivent le thème.
- **PlayStation 5** : les lignes techniques de la console sont repliées.
- **Anglais** : la feuille de style de la page n'est plus traduite par erreur ; « DeckLink » ne laisse plus de « de » derrière lui.

## 0.10.0-alpha.488 — titres des jeux d'arcade (30 décembre 2026)

- **Jeux d'arcade sous leur vrai nom** : un jeu d'arcade rangé sous le nom de son set (« supertnk.zip ») s'appelle désormais « Super Tank » dans la bibliothèque, la recherche et le raccourci Steam. Vaut pour les dossiers Arcade, MAME, FinalBurn Neo (et les dossiers cps1/cps2/cps3/fba d'EmuDeck), Neo Geo, NAOMI, Atomiswave et Sega Model 2/3. La table (environ 20 000 sets, originaux et variantes) vient des listes publiées par MAME 0.289 et FinalBurn Neo 1.0.0.03 ; un set inconnu garde son nom de fichier.
- Un titre venant du catalogue ou d'une liste EmulationStation importée reste prioritaire. Les jeux déjà analysés prennent leur titre dès l'ouverture de la bibliothèque, sans nouvelle analyse.
- **Console réglée à l'arrivée des jeux** : quand une analyse trouve des jeux d'une console sans émulateur choisi alors qu'un émulateur installé la prend en charge (Game Boy avec RetroArch), ROMDeck la règle aussitôt par la configuration automatique ; plus besoin d'ouvrir les réglages de la console avant « Jouer ». Les jeux déjà présents dans la bibliothèque en profitent une fois au démarrage. Un choix fait par le joueur n'est jamais remplacé.
- L'avis « Nouveaux jeux trouvés » liste toutes les consoles qui ont reçu des jeux, avec ce qui a été fait pour chacune, et dit ce que « Configurer maintenant » va installer. « Configurer maintenant » lance directement la préparation de la console (la même que « Préparer » sur sa page), puis ouvre la page pour suivre la progression.
- **RetroArch : aucun bouton de la manette ne quitte un jeu lancé par ROMDeck**. La touche « quitter » d'EmuDeck (Select maintenu + Start) n'est plus active dans les sessions de ROMDeck, pas plus que les autres raccourcis de sortie ; « Fermer le contenu » revient au menu de RetroArch. Le retroarch.cfg du joueur n'est pas modifié. On quitte par le menu principal de RetroArch, « Quitter », ou par le bouton Steam, « Quitter le jeu » ; la fiche le dit sous ces mots exacts.
- **Catalogue** : quand le fichier choisi pour une source échoue, ROMDeck essaie les autres fichiers de cette source, puis les sources suivantes, et dit chaque essai ; la première solution prête est sélectionnée.
- DuckStation et PCSX2 : la fiche dit que Select + R3 ouvre le menu dès que l'émulateur est choisi, y compris avant la première préparation du profil manettes.
- openMSX passe en plein écran deux secondes après le démarrage : au lancement, l'image restait en 640 × 480 dans le coin inférieur gauche sous gamescope. Les profils préparés par l'alpha.487 sont mis à jour.
- openMSX : sa barre de menus restait sur le jeu, car elle s'affiche tant que le pointeur est en haut de l'écran et gamescope l'y laisse. Le menu est maintenant détaché et replié en haut à gauche, dans la bordure noire (une fois par installation : un joueur qui le rattache garde son choix). Le panneau de plantage met le signal sur sa propre ligne.
- Les jeux d'arcade déjà dans la bibliothèque prennent leur titre dès la première ouverture de la bibliothèque, sans attendre la tâche de fond (vérifié sur la machine de test : 7 jeux renommés).

## 0.10.0-alpha.487 — émulateur qui plante, manettes Gopher64, Dolphin et openMSX, désinstallation (30 décembre 2026)

- **Émulateur qui s'arrête brutalement** : ROMDeck note comment chaque lancement s'est terminé, par jeu et par émulateur. Après un plantage, la fiche ne dit plus « Prêt à jouer » : elle indique le signal et la durée, et propose « Essayer avec » l'émulateur suivant pour cette console (Gopher64 d'abord pour la Nintendo 64), ou de l'installer s'il manque. « Voir ce qu'a écrit l'émulateur » se termine par la façon dont le lancement a pris fin.
- **Changer d'émulateur sans détour** : la configuration manettes que ROMDeck avait préparée pour le jeu est restaurée d'elle-même ; il n'est plus nécessaire de trouver « Restaurer la configuration précédente » avant. Un fichier modifié hors de ROMDeck n'est jamais écrasé.
- **Plus de fausse alerte** « s'est fermé juste après son lancement » après une sortie normale : seuls un plantage, un code d'erreur ou une fermeture dans les premières secondes la déclenchent.
- **Gopher64** : une partie n'est plus refusée parce que Gopher64 a réenregistré son fichier de réglages ; seuls les ports des joueurs choisis par ROMDeck comptent. Une autre manette affectée à la main reste signalée.
- **GameCube et Wii, programmes .dol et .elf** : ils se préparent et se lancent avec les manettes détectées, dans un dossier Dolphin propre au jeu. Un échec de « Enregistrer puis lancer » s'affiche à l'écran et en notification au lieu de rester sous le bas de la feuille.
- **MSX (openMSX)** : le port A prend la première manette qu'openMSX voit et le port B la deuxième, quel que soit leur numéro, et le jeu démarre en plein écran.
- **Deux copies d'un même jeu** : retirer la copie ne fait plus disparaître l'entrée d'origine (son identifiant, son titre, son raccourci).
- **Désinstaller un jeu déjà lancé** : la confirmation n'est plus grisée ; ROMDeck restaure d'abord la configuration manettes qu'il avait préparée et le dit.
- **Catalogue** : quand la source choisie ne répond pas, les sources suivantes de la version sont essayées seules, et celle qui convient est sélectionnée. Une même raison de blocage n'est plus répétée : elle s'affiche une fois, et les contrôles qui en découlent sont comptés.
- **Fiche Steam sans image** : l'arrière-plan fabriqué ne porte plus le nom du jeu, que Steam écrit déjà par-dessus ; les noms longs des autres images tiennent dans leur largeur.
- **Accueil** : le nombre de jeux et les nouveautés se mettent à jour à la fin de l'analyse automatique des dossiers.
- **Menus dans la langue de Steam** : RetroArch (quand sa langue est restée l'anglais par défaut) et DuckStation, pour les langues à alphabet latin.
- **Fiche de chaque jeu** : comment ouvrir le menu de l'émulateur et comment quitter, aussi pour Gopher64, Dolphin, Flycast et les autres.
- **Petites corrections** : un jeu PSP en EBOOT.PBP prend le titre de son PARAM.SFO (ou le nom de son dossier) ; la taille d'un jeu .cue ou .gdi compte ses pistes ; une archive dans un dossier PSP n'est plus ignorée sans un mot.

## 0.10.0-alpha.486 — quitter RetroArch, réglage des joueurs et Rejouer (30 décembre 2026)

- **Quitter un jeu par Steam** : « Quitter le jeu » ferme bien l'émulateur, même quand il passe par un intermédiaire (AppImage, script, Flatpak) qui ne transmettait pas l'arrêt. Un émulateur qui ne répond pas est fermé au bout de 10 secondes.
- **Plus de partie perdue sur un seul appui** : RetroArch quittait dès le premier appui sur sa combinaison « quitter » (Select + Start chez EmuDeck), même réglé pour demander un second appui. Dans les jeux lancés par ROMDeck, aucune combinaison ne ferme RetroArch d'un coup : on quitte par son menu (« Quitter RetroArch ») ou par le bouton Steam, et la fiche du jeu le dit. Le retroarch.cfg du joueur n'est pas modifié.
- **Réglages de session RetroArch sans dossier BIOS** : la combinaison du menu, la demande d'un second appui et l'image uniforme s'appliquent aussi quand aucun dossier BIOS n'est choisi, comme la fiche l'annonçait.
- **Game Boy, Game Boy Color, Game Gear et GBA** : « Jouer » n'est plus grisé quand RetroArch a plusieurs cœurs pour la console. ROMDeck prend Gambatte (puis mGBA, SameBoy) pour le Game Boy et le Game Boy Color, mGBA pour la GBA, Genesis Plus GX pour la Game Gear ; un autre cœur se choisit toujours dans Systèmes. Pour les autres consoles, ROMDeck demande toujours lequel prendre.
- **Configurer les joueurs** : le bouton « Vibrer » a sa propre ligne et n'est plus coupé, la ligne du haut (« AVANT DE JOUER », console et émulateur) n'est plus rognée, et le curseur arrive sur « Enregistrer puis lancer », affiché à l'écran, au lieu de « − » qui retirait un joueur.
- **Deux manettes identiques** : leur nom porte leur numéro (« Xbox 360 Controller · 2 ») pour savoir laquelle est laquelle.
- **Rejouer** (accueil) : lance le jeu, ou ouvre d'abord le réglage des joueurs quand il le faut, comme « Jouer » sur la fiche.
- **Catalogue** : « Chargement du catalogue… » pendant le chargement, et un message clair quand GameSourceHub ne répond pas, au lieu de « Aucun jeu de ce titre ».

## 0.10.0-alpha.485 — jeux en RAR, disques à plusieurs pistes et cartes exFAT (30 décembre 2026)

- **Jeux en RAR** : un jeu téléchargé en RAR s'installe aussi sous Debian, Ubuntu et leurs dérivés. Leur 7-Zip ne sait pas lire le RAR ; ROMDeck prend maintenant l'extracteur officiel de 7-Zip, vérifié, pour ces archives.
- **Disques avec de la musique** (Mega-CD, Saturn, PC Engine CD, Neo Geo CD, PC-FX…) : un jeu CUE/BIN de plus de 8 pistes n'est plus refusé une fois téléchargé. Jusqu'à 99 pistes, la limite d'un CD. Dans une archive 7z ou RAR, l'extraction d'un disque à nombreuses pistes peut être longue ; ROMDeck indique le fichier en cours.
- **Carte mémoire ou disque en exFAT ou FAT** : les imports et les téléchargements y aboutissent. Un fichier déjà présent n'est toujours jamais remplacé.
- **Émulateurs** : arrêter la console ou mettre ROMDeck à jour pendant l'installation d'un émulateur ne le fait plus disparaître, et l'installation peut être relancée. Un émulateur perdu ainsi avec une version précédente revient au démarrage de ROMDeck si sa copie est encore dans ses sauvegardes.
- **Fiche du catalogue** : elle n'affiche plus « 0 version répertoriée » pendant qu'elle se charge, ni quand le catalogue ne répond pas.

## 0.10.0-alpha.484 — arrêt propre (27 décembre 2026)

- **Arrêt propre** : ROMDeck s'arrête désormais de lui-même quand Decky l'arrête ou le recharge (mise à jour, rechargement du plugin, redémarrage de Decky), au lieu d'être interrompu de force au bout de 5 secondes.

## 0.10.0-alpha.483 — copies de sauvegarde limitées (27 décembre 2026)

- **Copies des sauvegardes avant la mise à jour d'un émulateur** : ROMDeck garde désormais les trois plus récentes de chaque émulateur et retire les plus anciennes, seulement après avoir écrit la nouvelle copie en entier. Les sauvegardes elles-mêmes et tout autre fichier du dossier ne sont jamais touchés ; chaque copie retirée est notée dans le journal de ROMDeck.

## 0.10.0-alpha.482 — recherche, couleurs de la console et solidité (27 décembre 2026)

- **Recherche qui trouve les jeux connus** : « mario » donne maintenant Super Mario Bros., Super Mario 64, Galaxy ou Odyssey, et plus seulement les titres qui commencent par « Mario ». Un mot cherché compte autant où qu'il soit dans le nom ; les jeux que le catalogue reconnaît (fiche, image) passent avant un simple fichier, et la notoriété (avis et note IGDB, nombre de versions) départage. La recherche du magasin commun de la console lit pour cela les jeux les plus répandus du catalogue en plus de l'ordre alphabétique, et montre chaque jeu une seule fois en tête (sa meilleure version), les autres versions après.
- **Couleurs de la console** : la page, les cartes et les panneaux sur l'encre et les surfaces de la console, sans gris-vert ni bleu nuit, même sans thème.
- **Menu de gauche** : lignes sans fond au repos ; la rubrique ouverte a une barre à gauche et ses mots dans la teinte du lieu ; la ligne sous le curseur est pleine, sans barre.
- **Légende** : un seul mot sur LB et RB, « Rubriques ».
- **Accueil** : même police partout ; les chiffres « Jeux locaux / à découvrir / Espace » ne touchent plus la rangée du dessus ; la jaquette sélectionnée a l'anneau de la console.

- **Bibliothèque jamais écartée à tort** : un disque plein ou une base tenue par un autre programme au démarrage ne fait plus prendre la bibliothèque pour abîmée. ROMDeck ne démarre pas et propose « Réessayer », la bibliothèque reste en place ; seul un fichier réellement endommagé est mis de côté. ROMDeck garde désormais deux copies de la bibliothèque (une par jour au plus, seulement s'il y a la place) et repart de la plus récente si le fichier est abîmé. Une bibliothèque vide à côté d'une ancienne bibliothèque mise de côté est signalée, avec le nom du fichier.
- **Carte ou disque retiré puis remis** : les jeux reviennent d'eux-mêmes dès que leurs fichiers sont de nouveau là, et Steam les lance. Tant qu'un disque externe n'est pas monté, ses jeux sont affichés absents sans que rien soit enregistré.
- **« Garder mes réglages » puis « Préparer »** : la préparation des manettes n'est plus refusée pour de bon (« Un profil … non suivi existe déjà »). Le profil que ROMDeck avait écrit est rangé à part, jamais effacé ; un fichier qui n'est pas celui de ROMDeck est toujours respecté. Même chose quand un jeu retiré de la bibliothèque revient au même endroit.
- **Une partie = un lancement** : un jeu lancé depuis ROMDeck ou depuis le magasin commun de la console n'est plus compté deux fois dans « Reprendre » et l'historique.
- **Import interrompu** : un import arrêté en cours de route n'apparaît plus comme un jeu après l'analyse des dossiers.
- **Analyse des dossiers** : après un changement de dossier, les jeux déjà connus ne sont plus relus en entier à chaque analyse et un jeu supprimé est bien marqué absent ; un disque revenu sous un autre nom de montage suit aussi.
- **Menu rapide réactif** : les salons publics, les mises à jour et contenus additionnels d'un jeu, la reprise d'une tâche et la vérification de Kyty passent par les fils réservés au réseau ; rejoindre une partie DeckLink a ses propres fils. La bibliothèque et le menu rapide ne les attendent plus.
- **Cache du catalogue** : deux lectures simultanées de la même page ne se gênent plus, un cache impossible à écrire (disque plein) n'est plus pris pour une panne du réseau, et le cache est réduit au démarrage (réponses de plus de 30 jours, au plus 1 000).
- **Bibliothèque plus rapide** avec beaucoup de jeux à plusieurs disques rangés dans un même dossier.
- Le menu rapide relit « Reprendre » et le nombre de jeux à chaque ouverture ; le calibrage d'un stick immobile ne redessine plus la page ; seules les 200 dernières tâches sont gardées ; la copie des sauvegardes avant la mise à jour d'un émulateur n'est pas lancée quand la place manque.
- **Automatisation** : Systèmes montre l'état de chaque console (prête, émulateur à installer ou configurer, BIOS manquant avec les fichiers, préparation en cours, échec) avec un bouton pour corriger ; « Tout préparer » montre puis installe et configure en une confirmation ; « Réparer automatiquement » après un lancement raté.
- **Détection automatique** : disques rangés dans un sous-dossier d'une liste .m3u, .m3u et .zip hors dossier de console, jeux PS3/PS4/Wii U en dossier nommés d'après leur dossier, nouvelle analyse automatique des dossiers de ROMs modifiés, émulateurs de ~/AppImages et ~/.local/bin, et un état clair par console dans Systèmes.
- **Émulateurs** : une copie d'émulateur ROMDeck endommagée est réparée au lieu d'être ignorée (copie abîmée mise de côté) ; les mises à jour Flathub installent exactement la version vérifiée et peuvent revenir à la précédente ; l'installation d'un émulateur portable vérifie l'espace disque avant tout téléchargement ; l'installation d'un core ne laisse plus de fichiers temporaires.
- **Manettes** : un profil remis à zéro par une mise à jour de l'émulateur est reconnu et refait avec les choix du joueur ; un réglage modifié par le joueur reste intact.
- Téléchargements, sauvegardes Ludusavi, cache du magasin, partie en réseau et saisie par téléphone plus robustes : un serveur qui ignore la reprise ne fait plus échouer le téléchargement, un shortcuts.vdf abîmé ne bloque plus la synchronisation, une réponse en cache perdue n'empêche plus le catalogue de répondre, seul RetroArch reçoit l'arrêt quand l'hôte quitte, et l'interrogation du téléphone s'arrête à la fermeture de la page.
- **Affichage** : les champs de recherche et de dossier retrouvent toute leur largeur ; le bouton Jouer sélectionné se distingue ; la fiche d'un jeu s'ouvre en haut ; les boutons ne débordent plus de leur cadre ; noms de consoles courts sur l'accueil ; ponctuation anglaise corrigée.
- **Firmware PS3** : le PS3UPDAT.PUP placé par le joueur dans le dossier BIOS est vérifié puis installé dans RPCS3 depuis Systèmes ; un jeu PS3 n'est plus lancé sans firmware installé.
- **BIOS** : les BIOS déjà présents ailleurs (téléchargements, dossiers ROM, carte mémoire, dossiers EmuDeck/RetroDECK ou d'autres émulateurs, archives ZIP) sont reconnus par leur empreinte et copiés sous leur nom attendu dans le dossier BIOS ; la vérification indique MD5, taille, caractère facultatif et jeux concernés.

## 0.10.0-alpha.481 — fiches en français, essais qui réveillent (24 décembre 2026)

- **Fiche en français, pour de bon** : sur une console en français, les genres et les modes de jeu se lisent en français (« Tir, Réflexion, Aventure », « Solo », « Coopération », « Écran partagé »…) ; un nom que ROMDeck ne connaît pas reste tel que le catalogue le donne. La description s'affiche dans la langue de la console quand le catalogue en a une (texte de Wikipédia, cité avec sa licence) ; sinon celle du catalogue, comme avant.
- **Détails techniques à part** : le nom d'origine du fichier, la référence IGDB, la révision (« Rev 1.10 ») et la source de chaque version quittent les lignes principales de la fiche pour un bloc « Détails techniques » replié en bas de page. Les boutons des versions d'un jeu ne citent la révision que lorsqu'elle seule les distingue.
- **Magasin commun de la console plus riche** : chaque jeu de ROMDeck donne son identifiant IGDB dès que le catalogue le connaît (sous ses différents noms, depuis une autre version du même jeu, ou depuis sa fiche une fois ouverte), une courte description (600 caractères au plus) seulement dans une langue que le catalogue indique, et ses genres dans la langue demandée.
- **Essais qui réveillent l'écran** : avec la marque d'essai `ROMDeckTrial` à la valeur `'wake'`, ROMDeck confie quand même ses notifications à la console (qui les montre et allume l'écran), sans notification Steam de secours ni son à lui, et sans rien garder : ni raccourci, ni collection, ni note sur la page du jeu. Toute autre valeur vraie garde le silence complet, comme avant ; une marque restée posée au chargement est toujours effacée.
- **Heures calmes respectées** : ROMDeck ne joue plus son propre son quand la console demande le calme (heures calmes, repos, jeu en « Ne pas déranger », essai en cours).

## 0.10.0-alpha.480 — essais silencieux, images et fiches (24 décembre 2026)

- **Essais sans traces** : tant que la marque d'essai `ROMDeckTrial` est posée sur la fenêtre de Steam, ROMDeck ne dit rien de lui-même (ni notification, ni son) et ne crée ni raccourci Steam ni collection pour le jeu de l'essai, ni sur le moment ni au démarrage suivant. Une marque restée posée au chargement du plugin est retirée, avec une ligne dans le journal.
- **Images du raccourci retirées avec lui** : désinstaller un jeu, ou retirer son raccourci Steam depuis ROMDeck, retire aussi les images de ce raccourci dans la grille de Steam (jaquette, bannière, héros, logo, icône), et elles seules : noms exacts tirés de l'identifiant du raccourci, et seulement quand plus aucun raccourci de ce compte ne porte cet identifiant.
- **Fiche en français** : la provenance d'une version se lit « chez Download Game » plutôt que « Download Game PS », et la référence IGDB du jeu passe dans les détails techniques.
- **Un jeu sur plusieurs disques = une seule tuile** : « Resident Evil 4 - Disc #1 » et « … Disc #2 » forment un seul jeu dans les listes ; sa fiche annonce « Jeu sur 2 disques » et propose « Disque 1 », « Disque 2 ». Les noms de disque sans parenthèses (« - Disc 2 », « CD2 », « Disk 2/5 ») sont reconnus partout, y compris pour la liste de disques (.m3u) des consoles qui l'utilisent.
- **Fiches plus complètes** : le développeur, l'éditeur, les genres et la date donnés par le catalogue ne sont plus effacés par des champs vides de la carte du jeu.

## 0.10.0-alpha.479 — un jeu, plusieurs sources (23 décembre 2026)

- **Un même jeu, plusieurs façons de l'obtenir** : dans le magasin commun de la console, chaque jeu de ROMDeck donne désormais son année de sortie et dit s'il peut être installé par ROMDeck ou seulement ouvert dans sa page. Son identifiant IGDB, quand le catalogue le connaît, sert à réunir le même jeu sur plusieurs consoles et avec sa version PC sur une seule fiche ; un jeu de console n'est jamais présenté comme un jeu PC.
- **Installer depuis le magasin commun** : choisir « Installer » sur la ligne « Consoles » ouvre la fiche du jeu dans ROMDeck, sur son bouton Installer ; la question de ROMDeck (version, émulateur, stockage, confirmation) reste la sienne et rien n'est installé sans votre confirmation. B revient là d'où vous veniez.
- **Jouer depuis le magasin commun** : un jeu déjà installé se lance par son raccourci Steam ; sans raccourci, rien n'est créé et le magasin passe par la bibliothèque.
- **Installation en cours visible** : pendant que ROMDeck récupère un jeu, le magasin commun le montre « en cours d'installation » avec son avancement en pourcentage, mis à jour au fil de la tâche.
- **Fiches plus complètes** : le magasin commun reçoit la date de sortie, le développeur, l'éditeur, le nombre de joueurs en local, les modes de jeu (solo, local, écran partagé, en ligne, coopération, réseau local), la console et l'émulateur, le nombre de versions, le logo et jusqu'à quatre captures, à partir de ce que le catalogue a déjà donné : aucune requête de plus, rien pendant une partie. La description, les genres et la note ne sont pas transmis, faute de savoir dans quelle langue le catalogue les écrit ou d'où vient la note.
- Un jeu dont une seule version est installée apparaît désormais comme installé dans le magasin commun.

## 0.10.0-alpha.478 — quel joueur en réseau (23 décembre 2026)

- **Quel joueur êtes-vous en réseau** : quand ROMDeck lance une partie RetroArch en réseau, la console qui héberge comme celle qui rejoint garde désormais le journal de RetroArch pour cette partie. La fiche du jeu indique ensuite, dans le bloc du jeu en réseau, quel joueur était cette console à la dernière partie (« vous étiez joueur 2 », ou spectateur), les autres joueurs vus et, s'il y en a eu, le problème signalé par RetroArch (versions ou cœurs différents, fichiers de jeu différents, aucune place libre, connexion impossible).
- Ces journaux restent sur la console : un fichier par partie, seules les dernières parties sont gardées et chaque fichier a une taille limitée. Ce qui s'affiche masque les adresses réseau et les clés de session.

## 0.10.0-alpha.477 — magasin et dépôt public (23 décembre 2026)

- **Images larges du magasin de la console** : un jeu de ROMDeck n'apparaît plus en grand avec une capture d'écran (écran-titre, capture recadrée) ; seule une vraie illustration (illustration IGDB, image d'éditeur) sert d'image large, sinon la jaquette le représente.
- **Étagères « À la une »** : chaque console commence par un jeu qui a une vraie illustration, et jamais par Super Mario Bros. sur NES, présent en tête de tous les catalogues.
- **Archive source et dépôt** : l'archive source publiée ne contient plus que le plugin, de quoi le construire, la documentation, les journaux, la licence, le logo et les captures ; les commentaires du code sont réécrits en explications techniques. Le README explique désormais les réglages, la confidentialité (ce qui est stocké, ce qui sort sur le réseau), le dépannage, la construction depuis les sources et la compatibilité avec Decky Loader 4.
- **Messages traduits en anglais** : deux messages du plugin (cœur RetroArch manquant pour rejoindre un hôte, incident de transfert chez un hébergeur) s'affichent de nouveau en anglais quand Steam est en anglais.

## 0.10.0-alpha.476 — arrêt sous Decky 4.0.0 (22 décembre 2026)

- L'arrêt du plugin ne dépend plus des minuteries de la boucle d'événements : sous Decky Loader 4.0.0, elles ne se déclenchent pas pendant `_unload`, et l'attente `asyncio.sleep` d'alpha.475 menait encore au SIGKILL après 5 s. L'attente est désormais une jonction bornée du fil d'arrêt (0,8 s au plus), sans aucun `await` : Decky 4 peut ne jamais reprendre un `_unload` qui rend la main. Vérifié sur la machine de test : « stopped in 0.1s » au lieu de 5,1 s.

## 0.10.0-alpha.475 — arrêt du plugin borné (22 décembre 2026)
- **Rechargement sans arrêt forcé** : après plusieurs heures d’utilisation, recharger ou mettre à jour ROMDeck pouvait laisser son processus en vie plus de 5 secondes, et Decky Loader le tuait (« Sending SIGKILL »). Les tâches de fond (téléchargements, extractions, requêtes réseau) attendent désormais dans des fils que la fin du processus n’attend jamais, et l’arrêt prend moins d’une seconde quoi qu’il reste en cours : verrou de veille rendu d’abord, tâches prévenues, outils lancés par une tâche de ROMDeck (extraction 7z, installation Flatpak) arrêtés, page de saisie par téléphone fermée, base de données refermée sans attendre. Un jeu ou un émulateur en cours n’est jamais arrêté. Une tâche interrompue reprend comme avant au démarrage suivant.

## 0.10.0-alpha.474 — ROM pour un portage et versions PC natives (21 décembre 2026)
- **Version PC native disponible** : la fiche d’un jeu Nintendo 64, Super Nintendo, PlayStation 2 ou Wii dit « Version PC native disponible » quand un portage PC natif connu accepte ce fichier, d’après un catalogue local de 14 portages communautaires relevés sur leurs dépôts officiels (licence, versions du jeu acceptées, empreintes publiées, nom de fichier attendu). Le jeu est reconnu par le code de sa cartouche ou de son disque (« NZLE », « RWLE01 », « SCUS-97124 ») et, quand le projet publie ses empreintes, par celle du fichier (N64 lue dans l’ordre big-endian, quel que soit le format .z64, .v64 ou .n64). « Choisir comment jouer » ouvre une feuille à la manette : jouer avec l’émulateur ou voir le portage, le recommandé en premier ; le portage montre le jeu, la version du fichier, le fichier attendu, la licence et l’adresse du projet. ROMDeck n’installe rien : l’installation se fera par le magasin de la console, qui vérifiera l’empreinte SHA-256 du téléchargement. Une autre version ou région du même jeu est seulement signalée. Consoles jamais listées : Switch, Switch 2, Wii U, PS3, PS4, PS5, Xbox 360. Aucune connexion, aucune image.
- **Votre ROM pour une version PC native** : un autre plugin de la console peut demander à ROMDeck le fichier d’un jeu (par console ou par empreinte SHA-256, SHA-1, MD5 ou CRC32). ROMDeck ouvre sa propre feuille, le joueur choisit le fichier et confirme ; le fichier est alors déposé au nom et dans le dossier attendus par le portage : un lien quand le portage est sur le même disque, une copie vérifiée seulement sur un autre disque (ou si le portage refuse les liens, ou demande l’ordre .z64). Le fichier d’origine n’est jamais déplacé ni modifié, aucun fichier existant n’est remplacé, et la destination doit être dans le dossier personnel ou sur un disque monté, hors des dossiers système et de la bibliothèque.

## 0.10.0-alpha.473 — service de débridage en option (21 décembre 2026)
- **Service de débridage en option (Real-Debrid, TorBox)** : dans Paramètres › Paramètres avancés, une ligne fermée « Ajouter un service de débridage » permet de choisir Real-Debrid ou TorBox et de saisir sa clé d’API, au clavier de Steam ou sur le téléphone (QR code, champ masqué). La clé est vérifiée sans lire le compte (Real-Debrid : nombre de torrents actifs ; TorBox : interrogation du cache avec une empreinte nulle), puis gardée dans un fichier du dossier de données lisible par ROMDeck seul (0600), hors des paramètres : elle n’est jamais renvoyée à l’écran, ni écrite dans un journal, un message, l’export des paramètres ou l’archive de diagnostic ; l’écran dit seulement « clé enregistrée » et le service choisi. Une clé refusée n’est pas gardée. Sans clé, rien n’est envoyé au service.
- **Liens d’hébergeurs débridés d’abord** : avec une clé, une page d’hébergeur que ROMDeck sait déjà résoudre (1fichier, FileKeeper, VikingFile et les hébergeurs résolus par le catalogue) est d’abord confiée au service : Real-Debrid rend un lien direct ; TorBox seulement s’il garde déjà le fichier (rien n’est ajouté sinon). Le lien obtenu suit la voie de téléchargement habituelle (HTTPS, domaine exact, empreinte vérifiée, reprise, installation). Au moindre échec (fichier non gardé, hébergeur non pris en charge, clé refusée, service injoignable, réponse inattendue), la voie habituelle est utilisée telle quelle et l’aperçu le dit. Aucun CAPTCHA n’est résolu ni contourné ; les redirections du service sont refusées, pour que la clé n’aille jamais à une autre adresse.

## 0.10.0-alpha.472 — serveur de ROM personnel en option (21 décembre 2026)
- **Serveur RomM en option** : un serveur RomM (bibliothèque de ROM que l’on héberge soi-même) peut être ajouté dans Paramètres › Paramètres avancés, avec son adresse et un jeton d’accès créé sur le serveur (droit de lecture des jeux). Sans serveur, rien n’apparaît ailleurs et aucune connexion n’est ouverte. Le serveur est vérifié avant d’être retenu (version, puis liste des consoles avec le jeton). Le jeton est gardé dans un fichier du dossier de données lisible par ROMDeck seul (0600), hors des paramètres : il n’est jamais renvoyé à l’écran, ni écrit dans un journal, une tâche, l’export des paramètres ou l’archive de diagnostic ; l’écran dit seulement « jeton enregistré ». HTTPS est la règle ; HTTP n’est accepté que pour une adresse du réseau local, vérifiée à chaque connexion, et l’écran le dit. Les redirections sont refusées, pour que le jeton n’aille jamais à une autre adresse.
- **Parcourir et installer depuis le serveur** : une fois le serveur ajouté, Découvrir montre « Votre serveur de ROM » : ses consoles (celles que ROMDeck ne prend pas en charge sont listées à part), puis les jeux d’une console, par pages de 24, avec une recherche. « Installer » télécharge le jeu comme une tâche ordinaire de Téléchargements (taille bornée, reprise du fichier partiel après une coupure, empreinte SHA-1, sinon MD5 ou CRC32, comparée à celle du serveur ; un fichier différent est écarté), puis l’importe dans le dossier d’installation : il est dans la bibliothèque à la fin de la tâche. Une tâche en échec se relance depuis Téléchargements. Les jeux en plusieurs fichiers (le serveur les envoie en archive) ne sont pas encore installables.

## 0.10.0-alpha.471 — correctifs de jeux PS3 et Xbox 360 (21 décembre 2026)
- **Correctifs de ce jeu (PS3 et Xbox 360)** : la fiche d’un jeu PS3 ou Xbox 360 a un volet « Correctifs de ce jeu » qui liste, par numéro de série du jeu (lu dans PARAM.SFO, l’en-tête d’un .pkg, une image ISO, l’en-tête du default.xex ou, à défaut, le nom du fichier), les correctifs connus : nom, auteurs, notes, versions du jeu visées. Tous sont désactivés par défaut ; les activer puis les désactiver rend le fichier de réglages de l’émulateur octet pour octet tel qu’il était (lignes entières ajoutées puis retirées, parents vides compris).
- **PS3** : la liste est celle que télécharge le bouton de l’émulateur (serveur de correctifs RPCS3), écrite sur le wiki de RPCS3 sous licence CC BY-SA 4.0 ; elle n’est téléchargée que sur « Chercher les correctifs », au plus une fois toutes les dix minutes, avec l’empreinte actuelle envoyée au serveur (réponse « à jour » sans nouveau téléchargement), taille bornée à 16 Mio, empreinte SHA-256 vérifiée ; elle est gardée dans le dossier de données avec sa source et sa licence. Quand la liste propre de l’émulateur ne contient pas le correctif, la liste gardée y est écrite et l’ancienne remise dès qu’aucun correctif activé ici ne reste (sauf si l’émulateur l’a remplacée entre-temps). La liste déjà téléchargée par l’émulateur est lue sans réseau.
- **Xbox 360** : le dépôt des correctifs de Xenia ne publie pas de licence ; ils ne sont donc ni téléchargés ni gardés. Les fichiers `.patch.toml` déjà présents dans le dossier `patches` de l’émulateur sont proposés et activés en place (`is_enabled`).
- **Packs de textures** : non proposés, le catalogue n’en décrit pas encore (aucun contrat).

## 0.10.0-alpha.470 — sauvegardes exactes par jeu, offre de mise à jour sans doublon (21 décembre 2026)
- **Sauvegardes exactes par jeu pour les émulateurs autonomes** : au lieu du dossier entier de l’émulateur, chaque jeu déclaré à Ludusavi ne contient plus que les fichiers que ses propres parties ont créés ou modifiés. Le lanceur relève les dossiers de sauvegarde de l’émulateur (PCSX2, DuckStation, Dolphin, PPSSPP, RPCS3, Ryujinx, Cemu, Azahar, Flycast, xemu, MAME, et les dossiers choisis dans Paramètres) avant la partie et après la fermeture de l’émulateur ; seuls les fichiers des dossiers de l’émulateur du jeu lui sont attribués. Limites : relevé de 4 000 fichiers et 2 s au plus, 64 fichiers et 256 Mio par partie, 256 fichiers par jeu ; au-delà, rien n’est déclaré pour ce jeu et sa fiche le dit (un disque dur virtuel ou une mémoire NAND entière n’est jamais déclaré comme sauvegarde d’un jeu). Un jeu jamais lancé ne déclare rien et sa fiche dit « Pas encore de partie » ; une carte mémoire commune à plusieurs jeux est déclarée pour chacun et signalée comme partagée. Un dossier associé sur la fiche et les sauvegardes RetroArch restent inchangés. Base de données en version 24 (copie de la version 23 conservée).
- **Notification de mise à jour** : son titre est le lieu « Consoles » et son texte « Version … disponible : Paramètres › Mises à jour », sans nom de produit ; elle n’est plus envoyée quand la version proposée n’est pas strictement plus récente que la version installée (préversions comprises : alpha.466 n’est pas proposée sur alpha.467).

## 0.10.0-alpha.469 — charte 3.5 : lieux plutôt que noms de produits, titres lisibles, contrat nova.stores révision 3 (21 décembre 2026)
- **Titres lisibles, une tuile par jeu** : les tuiles, les fiches, les raccourcis Steam et le magasin réuni de la console donnent le titre que dit un joueur, sans les marques du fichier (crochets, parenthèses, version finale ; « Legend of Zelda, The » remis dans l’ordre ; « chroma-circuit » devient « Chroma Circuit »). Les fichiers d’un même jeu sur une même console (régions, révisions, traductions, modifications) forment une seule tuile ; la fiche les liste sous « versions de ce jeu » et c’est là qu’on choisit. Le nombre de versions ne paraît plus sur les tuiles. Le nom d’origine reste dans les détails techniques de la fiche.
- **Magasin réuni de la console, contrat révision 3** : un élément par jeu (même clé de groupe pour ses versions), la console de chaque jeu (`ps4`, `switch`…), le lieu « Consoles », des étagères nommées par leur console, et le contenu pour adultes signalé quand le catalogue ou IGDB (thème « Erotic ») le dit.
- **Carte de repli encre et menthe** : un jeu sans jaquette, dans les pages comme dans les images Steam créées pour lui, montre la même carte pour toutes les consoles (fond encre teinté de menthe, nom court de la console en haut, titre en bas, textes lisibles à l’écran), au lieu d’une teinte par console.
- **Des lieux, pas des noms de produits** : la page s’appelle « Consoles » (elle accueille aussi des jeux PlayStation 4, PlayStation 5 et Switch), sa rubrique de catalogue « Catalogue », l’entrée du menu Steam « Consoles », les collections Steam « Consoles · <console> » et « Consoles · Installés » (les anciennes sont reprises, jeux ajoutés à la main compris). Les messages disent le lieu ou l’action ; le nom des outils ne reste que dans « À propos » et les détails techniques.
- **Navigation à la manette** : chaque bouton donne à la légende de Steam ce que fait A (« Jouer », « Ouvrir la fiche », « Installer »…, rien sur un bouton inactif), y compris dans le menu d’accès rapide et sur la page Steam du jeu ; pendant l’identification des manettes, la légende dit « B Annuler » au lieu d’une aide écrite. Le focus est menthe sans thème et dessiné à l’intérieur de l’élément, pour qu’un thème qui rogne ne le coupe plus ; dans le menu d’accès rapide, la ligne focalisée est menthe avec un texte encre.
- **Lisibilité** : plus aucun texte sous 16 px (cartes, boutons de carte, consoles, filtres, aide du menu rapide) ; le libellé du champ de recherche est écrit en casse normale ; les « ✕ » des messages d’échec sont retirés.

## 0.10.0-alpha.468 — collections EmuDeck et RetroDECK des disques branchés (21 décembre 2026)
- **Collections des disques branchés** : Paramètres › Stockages liste les collections EmuDeck (`Emulation/roms`), RetroDECK (`retrodeck/roms`) et ES-DE (`ROMs`) du stockage interne et des disques branchés (`/run/media`, `/media`, `/mnt`), avec le nombre de jeux et de consoles. Seuls comptent les dossiers qui contiennent un fichier jouable : l’arborescence vide qu’EmuDeck crée sur un disque est ignorée. Les pistes d’un `.cue`, d’un `.gdi` ou d’un `.m3u` comptent pour un seul jeu, et un dossier atteint par un lien du dossier personnel n’apparaît qu’une fois. « Importer en lecture seule » ajoute le dossier aux dossiers de ROMs et l’analyse : le dossier d’installation, les BIOS et les sauvegardes ne changent pas, et rien n’est écrit sur le disque.

## 0.10.0-alpha.467 — jaquettes par identifiant et dans la bonne région (20 décembre 2026)
- **Jaquettes trouvées d’après le jeu, dans la bonne région** : avec l’option « Jaquettes libretro pour les jeux sans catalogue », un jeu renommé (« zelda.z64 ») reçoit la boîte d’Ocarina of Time. ROMDeck reconnaît le jeu à son contenu (empreinte SHA-1 ou CRC32, calculée dans l’ordre big-endian pour la Nintendo 64), sinon au code produit de son en-tête (« NZLP », « SLES-12345 », code de jeu GameCube/Wii), sinon au titre exact du fichier. Les noms No-Intro et Redump viennent des listes de libretro-database, téléchargées une fois par console et gardées un mois dans les données de ROMDeck ; elles ne sont pas fournies avec ROMDeck. La boîte européenne est choisie d’abord, sinon l’américaine, sinon celle de la région du jeu ; les versions Beta, Proto, Demo, Sample et Kiosk sont écartées. Chaque adresse thumbnails.libretro.com est vérifiée, et le dépôt libretro-thumbnails répond quand le serveur n’a pas l’image. Trois jeux au plus par visite de la Bibliothèque, réponse retenue par fichier (un jeu sans jaquette est réessayé après une semaine).
- **Rangées de jaquettes régulières** : une boîte libretro d’une console à format unique (NES, Nintendo 64, DS, Mega Drive, Master System, PlayStation 1 et 2, PSP, GameCube, Wii, Dreamcast, PC Engine, Atari 2600) est recadrée au format médian de cette console ; les consoles dont la boîte change selon la région (Super Nintendo, Game Boy, Game Boy Advance, Game Gear, Saturn, Mega-CD) gardent la boîte entière.

## 0.10.0-alpha.466 — BIOS reconnus par leur contenu, émulateur proposé après une analyse (20 décembre 2026)
- **BIOS reconnus quel que soit leur nom** : un BIOS renommé (« PS1 USA.bin » au lieu de `scph5501.bin`) est reconnu par son empreinte MD5, comparée à une table de 24 BIOS de référence (PlayStation, Saturn, Dreamcast, PC Engine CD, PC-FX, Famicom Disk System, Satellaview, Sufami Turbo, Intellivision, ColecoVision, Atari 5200/800/Lynx, Odyssey², Channel F, GBA). La page BIOS l’indique « présent · reconnu sous un autre nom : PS1 USA.bin », et avant chaque lancement ROMDeck crée, à côté du fichier, un lien au nom attendu par l’émulateur. Le fichier d’origine n’est ni renommé, ni déplacé, ni modifié ; un fichier qui porte déjà le nom attendu n’est jamais remplacé. Seuls les fichiers aux tailles de ces BIOS sont lus, une fois par chemin, taille et date. Rien n’est téléchargé.
- **« Configurer maintenant / Pas maintenant »** : quand une analyse de la bibliothèque trouve des jeux d’une console qu’aucun émulateur installé ne lance, ROMDeck le propose une fois par console. Le choix part sur « Pas maintenant », qui est retenu pour cette console ; B annule jusqu’à la prochaine analyse ; « Configurer maintenant » ouvre la page de la console, où l’émulateur s’installe comme d’habitude. Jamais pendant un jeu.

## 0.10.0-alpha.465 — console reconnue à l’en-tête, cause d’une fermeture au lancement (20 décembre 2026)
- **Console reconnue par l’en-tête du fichier** : un `.iso`, un `.bin` ou un `.cue` rangé hors d’un dossier de console n’était pas classé. ROMDeck lit maintenant quelques octets (64 Kio au plus) : GameCube, Wii, PlayStation et PlayStation 2 (par leur fichier `SYSTEM.CNF`), PSP, Saturn, Mega-CD, Dreamcast et Nintendo 64. Un fichier inconnu reste non classé, sans erreur ; un fichier déjà lu ne l’est pas une seconde fois. Les pistes d’un disque (`.bin` cités par un `.cue` ou un `.gdi`) restent dans leur jeu et ne deviennent jamais des jeux à part.
- **Pourquoi le jeu s’est fermé tout de suite** : quand l’émulateur s’arrête juste après le lancement, le panneau du jeu le dit en une phrase tirée des dernières lignes qu’il a écrites : BIOS, clés ou firmware manquants, cœur RetroArch absent, fichier non reconnu, rendu Vulkan ou OpenGL, affichage introuvable, disque plein, droits, bibliothèque système, plantage. Sans cause connue, le message général renvoie à « Voir ce qu’a écrit l’émulateur au dernier lancement » ; aucun chemin de la console n’apparaît dans la phrase.

## 0.10.0-alpha.464 — empreinte des ROM N64, contrôle des mises à jour plus sobre (20 décembre 2026)
- **ROM Nintendo 64 dans les trois ordres d’octets** : un même jeu en `.z64`, `.v64` ou `.n64` a désormais une seule empreinte, celle de l’image `.z64` que liste No-Intro ; plus de doublon entre ces fichiers, et un jeu déplacé se retrouve quel que soit son format. Le fichier n’est jamais réécrit. Les ROM N64 (64 Mio au plus) sont toutes mesurées ; celles déjà connues le sont une fois de plus au prochain scan.
- **Mises à jour des émulateurs sans gaspiller le quota GitHub** (60 appels par heure sans compte) : la dernière version est lue sur la page des versions du projet, ce qui ne compte pas ; l’API n’est appelée que si la version a changé, avec la dernière réponse en référence (une réponse inchangée ne compte pas non plus).

## 0.10.0-alpha.463 — arrêt avec Decky, disques remontés, type de disque (20 décembre 2026)
- **ROMDeck s’arrête avec Decky** : Decky laisse ses plugins en vie quand il redémarre (`KillMode=process`) ; le backend de ROMDeck surveille désormais le Decky qui l’a lancé (numéro et heure de départ du processus, un numéro réutilisé ne trompe pas) et, s’il a disparu, s’arrête avec ses propres processus fils. Les jeux lancés par Steam ne sont jamais touchés.
- **Arrêt en moins de 5 s** : le verrou de veille est rendu en premier, chaque attente est bornée, et l’arrêt entier est attendu 4,5 s au plus : une étape qui ne rend jamais la main ne retient plus Decky.
- **Disque revenu sous un autre chemin** : au démarrage, le montage automatique peut prendre un disque externe sous un autre point de montage. Quand le dossier enregistré manque, que l’ancien point de montage n’est plus monté, qu’un seul disque de même étiquette est monté ailleurs et qu’il porte exactement le même dossier, ROMDeck y déplace ses dossiers et les chemins de ses jeux. Dans tout autre cas, rien ne change.
- **Type de disque** : les stockages proposés dans Paramètres › Stockages indiquent « SSD », « Disque dur » ou « Carte SD », lus dans le système à partir du périphérique (partitions, LUKS et Btrfs compris).

## 0.10.0-alpha.462 — Découvrir de la console, internes de Steam, collection des jeux installés (20 décembre 2026)
- **Jeux rétro dans « Découvrir »** : ROMDeck s’inscrit au store fusionné de la console (contrat `nova.stores` v1, fichier `novaStores.ts` de NovaHome et GameDeck repris tel quel, MIT). La recherche part de 2 caractères (24 jeux au plus) ; l’accueil montre une étagère par console qui a des jeux, et rien n’est demandé pendant une partie. A sur un jeu ouvre **sa** fiche ROMDeck, B y ramène à Découvrir ; « Installer » pose seulement le focus sur le bouton d’installation de ROMDeck, la confirmation reste la sienne. Un jeu déjà sur la console est marqué « installé » (`get_store_games` ajoute le champ `installed`, sans rien changer d’autre) ; une installation terminée le signale au store. ROMDeck déchargé, sa source disparaît ; rechargé, elle revient, sans doublon.
- **Collection « [ROMDeck] Installés »** : avec l’option des collections Steam, une collection de plus réunit tous les jeux ROMDeck de la console (« [ROMDeck] Installed » en anglais, renommée au changement de langue) ; elle est retirée avec les autres quand l’option est coupée.
- **Internes de Steam par un seul module** (`src/steamInternals.ts`) : `SteamUIStore`, `appStore`, `collectionStore`, `g_PopupManager`, `SteamClient`, la fenêtre principale et le lecteur de sons de Steam sont lus par lui seul, d’abord par les globaux que posent les deux clients Steam, puis par un export (Decky 3.3.1) ou une variable de module (Decky 4), sinon rien et sans erreur. `DFL.Router` n’est plus lu qu’en dernier recours. Toujours compatible avec l’ancien client et Decky 3.3.1 comme avec le nouveau et Decky 4 : `@decky/ui` reste celui du loader.

## 0.10.0-alpha.461 — charte de la console (20 décembre 2026)
- **Charte de la console, relevé du 19/12** : plus de « ✓ » dans les textes (filtres, tris, choix d’émulateur, de cœur, de rendu, de sauvegardes, réglages importés, BIOS) ; le choix en cours est marqué par le trait d’accent, la teinte et le gras (`romdeck-active`), et « Déjà présent » remplace la coche des émulateurs déjà installés. Plus de capitales forcées dans les onglets de la fiche Steam (16 px, casse normale). L’accent de repli est celui de la console (`#74efd1`), y compris pour le type de manette choisi. Sans ConsoleDeck, une erreur joue son propre son (`deck_ui_misc_08`, par le lecteur audio de Steam, notification muette) ; l’ancien son revient si la lecture est refusée. Traduction orpheline « ← Retour aux résultats » retirée.

## 0.10.0-alpha.460 — verrou de veille accepté, nouveau client Steam (19 décembre 2026)
- **Verrou de veille visible par la console** : un plugin Decky sans droits root se voit refuser par le système le verrou « veille et inactivité » (`sleep:idle`), et le verrou entier tombait. ROMDeck le tente d’abord, puis, si le système le refuse aussitôt, prend le verrou « inactivité » seul, accepté sans authentification, pour toute la suite de la session. Le refus est noté une seule fois dans le journal, sans nouvelle tentative en boucle. Le nom affiché reste « ROMDeck », pour que le gestionnaire d’alimentation de la console reconnaisse un transfert en cours.
- **Prêt pour le client Steam du 16 décembre 2026** (Decky Loader 4.0.0) : `@decky/ui` passe en 5.0.4. Chaque recherche dans les modules de Steam garde son ancien chemin d’abord et rend un résultat neutre quand rien n’est trouvé : noms de classes absents ou vides, navigation, boutons de la légende, correctif de la fiche Steam. Plus aucune exception dans ces cas ; la fiche Steam reste alors telle que Steam la dessine.
- **Dépôt public indiqué** : `package.json` nomme le dépôt de ROMDeck (champ `repository`).

## 0.10.0-alpha.459 — retours de la console, suite (13 décembre 2026)
- **Select + Start ne quitte plus RetroArch d’un coup** : dans les jeux lancés par ROMDeck, quitter RetroArch demande toujours un second appui ; si la combinaison « quitter » du joueur est celle que ROMDeck donne au menu, elle est retirée pour la session. La fiche du jeu donne la vraie combinaison du menu (par exemple L3 + R3 avec la configuration d’EmuDeck), plus une phrase générique. Le `retroarch.cfg` du joueur n’est jamais modifié.
- **Sauvegardes déclarées à Ludusavi** : quand Ludusavi est configuré sur la console, ROMDeck ajoute à ses jeux personnalisés, en mode « extend », chaque jeu qui a un raccourci Steam géré, sous le nom de ce raccourci : sauvegardes et états de sauvegarde RetroArch de ce jeu, dossier de sauvegarde associé sur la fiche, ou dossier de sauvegarde de l’émulateur. Les entrées du joueur ne sont jamais modifiées ni retirées ; ROMDeck retire les siennes quand un jeu quitte Steam, et ne crée jamais de configuration Ludusavi. Copie du fichier avant chaque changement. Réglage dans Paramètres › Sauvegardes.
- **Tuile d’un jeu sans image enfin posée dans Steam** : un jeu sans fiche au catalogue (Tourmaline sur la machine d’essai) gardait la tuile de texte nue de Steam : le rattrapage en arrière-plan ne visitait que les jeux ayant une jaquette au catalogue. Tous les raccourcis gérés sont visités, et une absence notée par une version précédente sur la jaquette, la capsule ou le fond est redemandée. Un jeu dont les images sont refusées par GameSourceHub (erreur HTTP 4xx, Thwaite sur la machine d’essai) reçoit aussi sa tuile, et cet échec n’arrête plus le rattrapage des jeux suivants.
- **Légende de Steam au lieu d’aide écrite** : plus de ligne « LB/RB Onglet · LT/RT Page » dans la page ni de bouton « ← Retour aux résultats » ; la barre de boutons de Steam dit « Rubrique précédente / suivante », « Page précédente / suivante » et, dans Découvrir, « Réinitialiser les filtres », avec les noms de boutons de la manette utilisée. B revient à la carte d’origine.
- **Rubrique ouverte visible** : dans le menu latéral, la rubrique ouverte garde une barre d’accent de 4 px et un texte en gras quand le focus est dans la page ; la ligne sous le focus est un aplat d’accent.
- **« Fermer … et lancer »** : quand un jeu ne démarre pas parce que son émulateur est déjà ouvert, le menu rapide de ROMDeck propose « Fermer PPSSPP et lancer », avec une confirmation qui s’ouvre sur « Garder PPSSPP ouvert ». La fermeture demande d’abord à l’émulateur de se fermer et ne l’arrête de force qu’après 10 secondes sans réponse.
- **Affichage des parties en réseau** : chaque lancement reprend l’affichage de la session Steam quand le sien manque ; un RetroArch invité qui s’arrête sans avoir trouvé d’affichage le dit sur la fiche (« RetroArch n’a pas trouvé d’affichage »).
- **Couleurs de la console** : les couleurs de fond, de surface, de texte et de bordure de ROMDeck reposent sur celles de la console (`--cx-ink`, `--cx-surface`, `--cx-text`), avec les valeurs précédentes en repli ; le bouton principal n’a plus de dégradé vers une menthe fixe et suit l’accent choisi.
- **Découvrir** s’ouvre sur les consoles connues (NES, Super Nintendo, Nintendo 64, GameCube, Wii, Switch, Game Boy, DS, Mega Drive, PlayStation, PSP…) et sur les jeux qui ont le plus de versions au catalogue ; les autres machines suivent par ordre alphabétique et le tri par titre reste au choix.
- **Casse et détails techniques** : plus de capitales espacées (nom de console, étiquettes de filtres) ; nom court du système sur les cartes ; l’AppID Steam, le chemin du fichier et l’identifiant ROMDeck passent dans un repli « Détails techniques » de la fiche. À l’accueil, les jeux récents viennent avant les chiffres, et la tuile « Fichiers absents » n’apparaît que s’il y en a.
- **« Rejouer »** : les boutons des jeux récents disaient « Reprendre » alors que le jeu repart de son début ; ils disent « Rejouer », sous « Joués récemment ».
- **« Jouer à plusieurs · DeckLink »** n’est écrit que lorsqu’une invitation est possible pour ce jeu ; sinon le bloc s’appelle « Préparation réseau · DeckLink ».
- **Copies en double** : Paramètres › Stockages liste les jeux présents plusieurs fois sur une même console, avec la taille et le nombre de lancements de chaque copie. Rien n’est supprimé : la copie en trop se désinstalle depuis sa fiche.
- **Résolution interne de Dolphin et de PCSX2** : les libellés suivent la hauteur d’origine de chaque émulateur (Dolphin 528 lignes : 2× = 1056p, 3× = 1584p ; PCSX2 448 lignes), et la page indique l’échelle conseillée pour la hauteur de l’écran.
- **Archive installable sans carte des sources** : `dist/index.js.map` (3 Mo) n’est plus livré dans le ZIP Decky (contrôlé à l’empaquetage) ; une ligne « ROMDeck x.y.z démarré » ouvre le journal de Decky ; le salon Eden reçoit un fichier de bannissement (vide) au lieu d’écrire « Ban list file not set! ».

## 0.10.0-alpha.458 — passe visuelle de la console, file de notifications, charte de la console (12 et 13 décembre 2026)
- **Accueil à la croix** : la deuxième rangée de « Récemment ajoutés » (et des autres rangées de cartes) est atteinte par Bas depuis la première, au lieu de sauter à la bannière « À la une ». Le bouton de la bannière occupe toute sa largeur, sur un fond sombre opaque : lisible quelle que soit l'image.
- **Carte entière à l'écran** : quand le bouton d'une carte prend le focus, toute la carte est amenée à l'écran, jaquette comprise, sous l'en-tête de Steam, en descendant comme en remontant.
- **Jaquette absente** : la vignette de remplacement n'écrit plus la console ni le titre, déjà sous la carte (et parfois sous un autre nom de console) ; c'est un simple dégradé à la couleur de la console.
- **Titres sur trois lignes** dans la Bibliothèque et Découvrir.
- **En-tête allégé** : un seul titre de page, plus de logo « ROMDECK » ni de surtitre, plus de bouton « ← Retour » ni de « A Valider » (la légende de Steam les donne déjà) ; l'aide nomme les gâchettes comme Steam : LB/RB, LT/RT.
- **Charte de la console** : fond à l'encre de la console (`--cx-ink`), focus en anneau sur un fond éclairci (`--cx-ring`) au lieu d'un bouton rempli de menthe ; le bouton principal d'un écran reste rempli.
- **Consoles et plateformes** : leur rangée de filtres passe à la ligne au lieu de sortir de l'écran à droite.
- **Fiche d'un jeu** : les sections s'ouvrent repliées à chaque ouverture de ROMDeck (sauf « Prérequis » quand le jeu n'est pas lançable) ; Bas depuis « Jouer » descend vers les sections ; « Retirer de Steam » a le style des actions destructrices ; l'AppID passe en ligne de diagnostic.
- **Réparer un raccourci disparu de Steam** : un raccourci géré par ROMDeck que Steam ne connaît plus est oublié puis recréé par le même appui, au lieu de demander « Oublier le lien » d'abord. Un raccourci externe n'est jamais touché.
- **Unités et compteurs** : tailles en Go et Mo (GB et MB en anglais) ; Découvrir n'affiche plus le numéro de version de GameSourceHub ; Téléchargements explique l'écart de « Toutes » (opérations relancées ou rangées).
- **Pagination masquée** quand la liste tient sur une page.
- **Notifications par la file de la console** : quand ConsoleDeck est présent, les notifications de ROMDeck passent par sa file (`nova.notify`) : une à la fois, retenues pendant une partie selon son réglage, gardées dans son historique. La fermeture de la partie par l'hôte et le RetroArch invité qui se ferme aussitôt passent en urgent, et restent lisibles sur la fiche du jeu pendant 24 heures. Sans ConsoleDeck, les notifications de Steam comme avant.
- **Menu rapide** : le panneau ne lit plus l'état des manettes et du lancement quand le menu rapide est fermé ; il relit dès sa réouverture.
- **Illustrations dans Steam sans boîtier ni bandeau** : par défaut, la jaquette, la capsule horizontale, le fond de page et le logo d'un jeu ROMDeck sont l'illustration du jeu telle quelle, sans le bandeau au nom de la console : l'accueil de la console montre des images propres. Le format boîtier reste un réglage, désactivé par défaut et limité à la jaquette portrait ; un réglage « activé » enregistré avant cette version (l'ancien défaut) est désactivé une fois. Le fond de page garde l'image entière sur une copie floutée d'elle-même, sans bandeau ni déformation. Les jeux déjà dans Steam reçoivent leur image d'origine en arrière-plan, quelques-uns à la fois.
- **Plus d'emplacement vide dans Steam** : un jeu pour lequel le catalogue n'a pas de capsule horizontale ou de fond reçoit une image faite à partir de sa jaquette ; un jeu sans aucune image (ou sans fiche au catalogue) reçoit une tuile dessinée sur la console, sans réseau : dégradé d'encre à la teinte de la console, nom court du système (NES, Mega Drive, Switch…) et titre du jeu. Le logo n'est jamais inventé. Une image posée par un autre outil n'est toujours jamais remplacée, et une vraie image publiée plus tard par le catalogue prend la place de la tuile.
- **Titre de page « Jeux rétro · ROMDeck »** : la page plein écran dit le lieu, « Jeux rétro » (« Retro games » en anglais), avec le nom du produit plus petit et plus pâle, et un court trait de la couleur d'accent sous le titre.
- **Registre de la console** : plus aucun tutoiement dans les textes français ; les consignes s'écrivent à l'infinitif (« Lancer Eden une fois sur cette console », « Créer d'abord le raccourci Steam de ce jeu », « Fermer Dolphin avant de changer ses réglages »). La carte de la console n'est nommée que comme carte (« carte BC-250 »). Un test le vérifie sur toutes les chaînes françaises affichées.
- **La console ne se met plus en veille pendant un transfert** : tant qu'un téléchargement, une installation, une extraction, un déplacement de jeu ou une mise à jour d'émulateur est en cours, ROMDeck tient un verrou du système contre la veille et la mise au repos (`systemd-inhibit --what=sleep:idle --who=ROMDeck`). Le verrou est rendu à la fin du dernier transfert, après une erreur ou une annulation, et à l'arrêt du plugin ; un programme de gestion de l'énergie le voit dans `systemd-inhibit --list`. Sans `systemd-inhibit` sur le système, rien ne change.
- **Niveaux de notification** : chaque notification envoyée à la file de la console porte son niveau : information sans son (mise à jour disponible, tâche terminée), action (jeu prêt à jouer, joueur qui rejoint la partie), erreur (échec, lancement arrêté, partie en réseau fermée). Sans la file de la console, la notification de Steam suit la même règle, avec un son court qui joue aussi en mode console.
- **Calque de lancement sans flou** : le voile plein écran pendant un lancement est un fond d'encre opaque, sans flou calculé à chaque image.

## 0.10.0-alpha.457 — menu rapide aligné sur la charte de la console (9 décembre 2026)
- **Menu rapide** : la section unique du panneau ne répète plus « ROMDeck » sous le titre « ROMDeck » ; elle n'a plus de titre, comme le panneau « ROMDeck n’a pas démarré ». Textes de 13 px au moins, aucun emoji dans les boutons : vérifiés par un test.

## 0.10.0-alpha.456 — « Rejoindre » par Internet rétabli (8 décembre 2026)
- **Correction d'alpha.455** : pour annoncer son cœur, l'hôte ajoutait l'empreinte du fichier à l'identifiant de sa session (« <id>.c<empreinte> »). Or DeckLink nomme son tunnel d'après cet identifiant et n'accepte que 24 caractères hexadécimaux : toute jonction par Internet échouait avec « Canal direct indisponible », vu sur la console de test. L'identifiant redevient celui d'avant ; l'avertissement « cœur différent de l'hôte » attendra un champ propre transmis par DeckLink. Le journal de RetroArch de l'invité et l'avis de fermeture précoce restent.

## 0.10.0-alpha.455 — invité RetroArch qui se ferme aussitôt après « Rejoindre » : journal, avertissement de cœur (8 décembre 2026)
- **Constat** (essai à deux consoles, Mega Drive « Tourmaline », PicoDrive) : le RetroArch de la console invitée démarrait puis se fermait au bout d'une seconde, sans un mot ; le tunnel DeckLink n'avait porté que les deux en-têtes de connexion de RetroArch (24 octets dans chaque sens). Le raccourci créé par « Rejoindre » est identique à celui d'« Ajouter à Steam » (même programme, mêmes options, même dossier) et la surveillance de l'invité ne ferme RetroArch qu'après une connexion établie puis perdue : ni l'un ni l'autre n'en sont la cause. Les deux consoles avaient le même cœur PicoDrive de nom, mais plus le même fichier.
- **Journal de RetroArch pour l'invité** : une console qui rejoint une partie RetroArch lance RetroArch avec son journal détaillé (`--verbose`), écrit dans un fichier propre à ce jeu, vidé à chaque jonction et gardé sur la console. La fiche du jeu, « Voir ce qu'a écrit l'émulateur au dernier lancement », en montre les lignes de la partie en réseau et les dernières lignes. Un RetroArch Flatpak n'a le droit d'écrire que dans ce dossier.
- **Cœur ou RetroArch différents de l'hôte, dit avant le lancement** : l'hôte annonce l'empreinte de son fichier de cœur avec sa session (compatible avec les versions précédentes de DeckLink et de ROMDeck). « Rejoindre » prévient quand le fichier du cœur de cette console n'est pas le même, ou quand la version de RetroArch diffère, puis continue la jonction.
- **Fermeture aussitôt signalée** : un RetroArch invité qui se ferme dans les 20 secondes qui suivent son démarrage n'est plus silencieux ; une notification le dit et renvoie à la fiche du jeu.

## 0.10.0-alpha.454 — émulateurs mis à jour avec retour arrière, Rejoindre crée le raccourci (8 décembre 2026)
- **Réglage « Mettre à jour les émulateurs automatiquement »**, activé par défaut, avec le moment où ROMDeck cherche les nouvelles versions : à l'ouverture de ROMDeck (puis toutes les 6 heures, comme avant), une fois par jour, ou jamais (seulement sur demande). Désactivé, les nouvelles versions sont annoncées sans être installées. Un réglage existant est repris sans surprise : qui avait coupé les mises à jour automatiques garde « jamais ».
- **Jamais pendant une partie** : la mise à jour automatique passe par la même garde que la mise à jour demandée, qui attend la fin de toute partie avant de toucher un émulateur.
- **Version précédente gardée jusqu'au premier lancement réussi** : après la mise à jour d'un émulateur portable installé par ROMDeck, l'ancienne version reste dans les copies de ROMDeck jusqu'à ce que la nouvelle ait tourné au moins 60 secondes lors d'un lancement par ROMDeck. Elle est alors supprimée : une seule version précédente au plus par émulateur. D'ici là, aucune autre mise à jour automatique de cet émulateur n'est faite.
- **« Revenir à la version précédente »** dans Paramètres › Mise à jour de ROMDeck, pour chaque émulateur en attente de ce premier lancement (deux appuis). Les sauvegardes sont copiées avant, comme pour une mise à jour, et ne sont jamais remplacées. La version abandonnée n'est plus reprise automatiquement ; une mise à jour demandée reste possible.
- **48 heures d'attente pour les sources sans empreinte publiée** (Dolphin, Ryubing, Eden, RetroArch) : une nouvelle version n'est installée automatiquement que 48 heures après sa publication (ou après sa première détection quand la source ne donne pas de date). « Mettre à jour les émulateurs maintenant » la prend tout de suite.
- **Historique « Dolphin 2509 → 2512 »** : la fin d'une mise à jour, d'un retour arrière et la confirmation d'une nouvelle version sont annoncés dans la langue de Steam, et les dernières lignes restent affichées dans les Paramètres.
- **« Rejoindre » crée le raccourci Steam qui manque** : une console invitée qui a le jeu dans ROMDeck, avec le même fichier que l'hôte (empreinte SHA-256 toujours vérifiée), mais sans raccourci Steam, n'est plus renvoyée vers ROMDeck avec « Crée d'abord le raccourci Steam de ce jeu ». Le seul appui sur « Rejoindre » dans DeckLink crée le raccourci comme « Ajouter à Steam », puis rejoint la partie et lance le jeu. Cela vaut aussi quand l'hôte joue avec un autre cœur RetroArch, pris pour ce jeu dans le même appui, et même si la création automatique du raccourci après une acquisition est désactivée. Deux appuis rapprochés ne créent qu'un raccourci. Si la création échoue, la raison s'affiche aussitôt, en français ou en anglais, au lieu d'une attente de 20 secondes.

## 0.10.0-alpha.453 — audit : démarrage protégé, mises à jour hors partie, Rejoindre sans événement perdu (8 décembre 2026)
- **Mise à jour des émulateurs jamais en pleine partie** : le panneau vérifiait qu'aucun jeu ne tournait avant de lancer la mise à jour de tous les émulateurs, mais une partie démarrée pendant le travail (par DeckLink ou depuis l'accueil) pouvait voir son émulateur remplacé et ses sauvegardes copiées pendant qu'elles s'écrivaient. Avant chaque émulateur, le travail attend maintenant qu'aucun émulateur ni jeu ROMDeck ne tourne (« En attente de la fin de la partie »), puis reprend. Rien n'est téléchargé, copié ni remplacé pendant l'attente ; au-delà de 12 heures, l'émulateur est reporté à la vérification suivante.
- **Démarrage du plugin plus robuste** : chaque service lancé au chargement (page ROMDeck, notifications, page de jeu Steam, mises à jour, présence, parties en réseau, entrée du menu Steam, jaquettes) démarre seul. Si l'un échoue après un changement interne de Steam, les autres fonctionnent, et le déchargement retire tout ce qui a démarré, page comprise : plus de route en double au rechargement suivant.
- **Serveurs de salle du joueur épargnés** : à la fin d'une partie Eden ou Azahar, ROMDeck arrêtait tous les serveurs de salle de la console, y compris un serveur ouvert à la main. Il n'arrête plus que celui qu'il a lui-même ouvert, reconnu par son numéro de processus et sa date de démarrage (un numéro réutilisé par un autre programme n'est jamais visé), et les processus de son bac à sable Flatpak.
- **Bibliothèque indisponible au lancement** : si la base de ROMDeck est absente, abîmée ou occupée, le lancement d'un jeu s'arrête avec l'avis « La base de ROMDeck est indisponible » dans le panneau, au lieu d'une erreur Python brute ; l'attente d'une base occupée est bornée à 5 secondes.
- **Langue de Steam suivie sans rechargement** : la langue était lue une fois pour toutes au chargement du plugin. Elle est relue à l'ouverture de la page et du panneau, et toutes les deux secondes au plus.
- **Couleur d'accent de la console** : l'accent et le texte sur accent suivent les jetons `--cx-accent` et `--cx-on-accent` de la charte console (réglables dans ConsoleDeck › Apparence) quand ils existent ; sans eux, les couleurs restent celles d'avant.
- **Un démarrage raté n'est plus un panneau vide** : la bibliothèque de ROMDeck (base, migrations, réglages) s'ouvre maintenant à côté de Steam, avec une durée surveillée, au lieu de bloquer le chargement du plugin. Si elle ne peut pas s'ouvrir (base verrouillée, disque plein, réglages illisibles), le panneau affiche « ROMDeck n'a pas démarré », la raison et un bouton « Réessayer », au lieu d'un écran vide ; chaque autre action donne un message lisible plutôt qu'une erreur Python.
- **« Rejoindre » ne dépend plus seulement d'un événement** : quand DeckLink demande de rejoindre une partie (ou la création d'un raccourci Steam), la demande reste gardée par ROMDeck jusqu'au démarrage du jeu. Si l'événement envoyé à l'interface se perd (rechargement d'un autre plugin), l'interface la retrouve en la relisant : à chaque tour des notifications, quand Steam démarre ou arrête une application, puis toutes les 3 secondes tant qu'une demande attend. Une demande reçue deux fois ne lance le jeu qu'une fois.
- **Moins de travail en jeu pour reconnaître un émulateur** : la liste des processus ne suit plus le chemin réel de chaque programme (des centaines sous Proton) mais seulement de ceux dont le nom désigne un émulateur, et une même liste sert pendant une seconde à toutes les vérifications.
- **Sortie de l'émulateur gardée sans écritures en continu** : la fin de ce qu'écrit l'émulateur (montrée sur la fiche du jeu) reste en mémoire et n'est écrite qu'à la fin de la partie, ou au plus toutes les 30 secondes si elle a changé, au lieu de toutes les 2 secondes. Si l'écriture échoue (disque plein), la copie continue de lire la sortie jusqu'au bout : l'émulateur n'écrit jamais dans un tube fermé, et il retrouve le comportement normal des signaux d'un lancement direct.
- **Texte lisible sur une télévision** : 13 px au moins dans le menu d'accès rapide et 15 px au moins sur la page plein écran et sur la page Steam d'un jeu.

## 0.10.0-alpha.452 — passe console : focus stable à l'ouverture, tailles en français (6 décembre 2026)
- **Focus à l'ouverture** (passe console de la console de test) : en ouvrant ROMDeck, le focus arrivait sur le premier « Reprendre » de l'accueil, puis sautait une demi-seconde plus tard sur l'onglet « Accueil ». Un appui sur A pendant ce temps visait un autre bouton. Le focus reste maintenant sur « Reprendre ».
- **Tailles dans la langue de Steam** : « 226,7 Gio » en français, avec la virgule, au lieu de « 226.7 GiB ». L'anglais garde « 226.7 GiB ».
- **En-tête traduit** : « ÉMULATION · MODE JEU » en français, au lieu de « EMULATION / GAME MODE ».

## 0.10.0-alpha.451 — manettes J1/J2 plus simples, une bibliothèque abîmée ne rend plus ROMDeck muet (6 décembre 2026)
- **Qui est J1, qui est J2** (retour de l'auteur, 5 décembre) : dans « Configurer les joueurs », l'identification des manettes n'est plus cachée dans les options avancées. Chaque joueur appuie sur A, dans l'ordre, et prend sa place. Chaque place a un bouton « Vibrer » qui fait vibrer la manette qui l'occupe ; ◀ et ▶ changent la manette d'une place.
- **Bibliothèque abîmée** (audit) : si le fichier de la bibliothèque est illisible (coupure pendant une écriture, carte défaillante), ROMDeck ne restait plus muet à chaque démarrage. Le fichier et son journal sont mis de côté sous un nom daté, jamais supprimés. ROMDeck repart de la sauvegarde de migration lisible la plus récente, ou d'une bibliothèque vide que le balayage des dossiers remplit à nouveau. Un avis l'indique en tête de la page. Jeux, sauvegardes et émulateurs ne sont pas touchés.
- **Manettes virtuelles de Steam pour Eden** (audit) : l'indice qui les fait voir est donné à SDL pendant l'énumération, au lieu d'une variable d'environnement partagée par tous les fils du service, dont pouvait hériter un sous-processus lancé au même moment.

## 0.10.0-alpha.450 — Dragon 32 en jeu, stick RMG, barres de puNES, ROMDeck ne remplit plus le disque (3 décembre 2026)
- **RMG** : le stick de la manette ne faisait rien (constaté sur la console de test). Sans réglage « Sensitivity », RMG lit 0 et multiplie la position du stick par ce rapport. « Configurer les manettes » écrit maintenant `Sensitivity = 100` et `Deadzone = 9`, comme le profil d'EmuDeck. Les profils déjà préparés sont refaits à la prochaine préparation.
- **puNES** : sur la console de test, il restait en fenêtre avec sa barre de menus au-dessus du jeu. ROMDeck le lance maintenant avec `--hidden-gui`, qui masque menus, barre d'outils et barre d'état dès le départ, plein écran ou non. Les profils puNES déjà générés sont mis à jour ; un réglage modifié par le joueur n'est pas touché.
- **Place disque** :
  - les anciennes versions gardées après chaque mise à jour d'émulateur n'étaient jamais retirées (huit Vita3K, 3,2 Go sur la machine de test) ; seule la plus récente est désormais conservée par émulateur, une copie gardée à la main n'est jamais touchée ;
  - le téléchargement d'une mise à jour ou d'un DLC Switch restait après son installation dans Eden (5,1 Go sur la machine de test) ; il est maintenant supprimé comme les autres téléchargements.
- **Ordinateurs MAME** :
  - MAME ouvre les cassettes et disquettes en écriture : le dossier du jeu lui est maintenant ouvert en écriture, comme pour l'Oric. Sinon : « Read-only file system », et MAME s'arrêtait.
  - Dragon 32 : la cassette est chargée et lancée seule (`CLOADM:EXEC` tapé par ROMDeck). Vérifié sur la machine de test : « 3D Lunattack », acquis depuis GameSourceHub, atteint son écran titre.
  - Apple II, BBC Micro et Coleco Adam : MAME exige aussi les ROM de leurs périphériques par défaut (contrôleur de disquette, Télétexte…). ROMDeck les déclare maintenant et la fiche nomme chacune, au lieu de l'erreur fatale de MAME. GameSourceHub ne les publie pas encore : retour au catalogue.
  - Apple II : machine Apple //e (`apple2e`), dont GameSourceHub fournit le set, carte vocale retirée. TRS-80 : Model I Level I (`trs80`), le seul set fourni ; il ne lit que des cassettes.
- 96 consoles vérifiées sur 146.

## 0.10.0-alpha.449 — les 49 plateformes manquantes du catalogue ont leur console (2 décembre 2026)
Demande, d'après un audit du catalogue : « il y a 49 trucs manquants côté ROMDeck, fixe ça ». GameSourceHub 0.1.426 liste 141 plateformes ; 49 n'avaient aucune console dans ROMDeck, donc leurs jeux n'étaient ni rangés ni lançables. Chacune en a maintenant une (146 consoles connues).
- **33 ordinateurs et consoles lancés par MAME** : Apple I, Apple II, Apple IIGS, BBC Micro, Acorn Electron, Acorn Atom, Archimedes, TRS-80, Dragon 32/64, SAM Coupé, Coleco Adam, Tatung Einstein, Enterprise, Fujitsu FM-7 et FM Towns, NEC PC-8801, Sharp MZ-700, Sinclair QL, TI-99/4A, Mattel Aquarius, Memotech MTX512, Camputers Lynx, Exidy Sorcerer, VTech VZ200, Kaypro II, Luxor ABC 800, Interact, Robotron Z 1013, Galaksija, Orao, Elektronika BK, Amstrad PCW, Casio Loopy. La machine MAME et l'option de chaque type de fichier (disquette, cassette, cartouche, programme) viennent de MAME lui-même (`-listmedia`, `-listxml`) : ROMDeck choisit l'option selon le fichier du jeu. Le set système de la machine est exigé avant de lancer : tant que GameSourceHub ne le fournit pas, la fiche dit lequel manque. Pour les pilotes que MAME marque « préliminaires » (PCW, Archimedes, BK, FM Towns, Orao, PC-8801, TRS-80, Loopy), la fiche prévient que le jeu peut ne pas tourner.
- **Commodore PET** (VICE xpet) et **Z-machine / Infocom** (ScummVM) : vérifiés sur la machine de test, Acey Deucy (PET) et Lost Pig (IF Archive) démarrent depuis Steam.
- **Commodore Max Machine** (VICE, mode Ultimax), **Timex Sinclair 1000** (core RetroArch EightyOne, comme le ZX81), **PlayStation 4** (shadPS4 depuis Flathub, qui devient installable) : ajoutés, non vérifiés.
- **Commodore Plus/4** : GameSourceHub l'appelle « plus4 », ROMDeck attendait « c16 » ; ses jeux apparaissent maintenant dans le store de la console Commodore 16 / Plus/4.
- **Sans émulateur sous Linux**, reconnus et expliqués sur la fiche au lieu d'« inconnu » : PlayStation 5, Switch 2, Xbox One, Wang VS, N-Gage, LaserDisc, Action Max, Super Control Station, GP32, Game & Watch (GameSourceHub publie des vidages que MAME ne charge pas, décision du 17/11 maintenue).
- Aucun de ces ordinateurs MAME n'a pu être essayé en jeu : GameSourceHub ne répond pas aujourd'hui (liaison vers le PC coupée), donc ni jeu ni set système n'a pu être acquis. 95 consoles vérifiées sur 146.

## 0.10.0-alpha.448 — 93 consoles vérifiées : MAME, FinalBurn Neo et Amiga 600 (2 décembre 2026)
- Trois consoles de plus vérifiées de bout en bout sur la machine de test, avec ROMDeck seul (configuration automatique de l'émulateur, raccourci Steam, manette) :
  - **MAME** (MAME Flathub) et **FinalBurn Neo** (core RetroArch) avec Robby Roto, ROM que MAMEdev offre pour un usage non commercial (mamedev.org/roms) : Select ajoute des crédits, Start lance la partie, le stick creuse les tunnels.
  - **Amiga 600** (RetroArch, PUAE) avec Blaze (Aminet, libre) : écran titre, le tir lance le niveau.
- README et `docs/CONSOLES.md` : 93 consoles vérifiées sur 98. Restent non vérifiées faute de jeu utilisable sur la machine de test : PrimeHack, Sammy Atomiswave, Sega Model 3 ; et sans émulateur installable : Sega Model 2 (Windows seulement), Atari Jaguar CD (BigPEmu bloqué sur « Press S »).

## 0.10.0-alpha.447 — Atari800 installé par ROMDeck ; Eden se met à jour seul ; 37 émulateurs installables, tous à jour automatiquement (2 décembre 2026)
Demande : « d'autres émulateurs à faire ? fais les ».
- **Atari800 (Atari 8-bit)** : installé par ROMDeck en version portable officielle (AppImage x86_64 publiée avec son empreinte sur GitHub), mis à jour automatiquement, lancé en plein écran. Il embarque les remplaçants libres du système et du BASIC d'Atari : aucun fichier BIOS n'est nécessaire.
- **Disques BASIC** : un disque qui ne contient qu'un programme BASIC (« Adventure Island ») s'arrêtait sur le menu de l'Atari DOS 2.5, car Atari800 démarre sans BASIC comme la plupart des jeux le veulent. Le lanceur ajoute maintenant `-basic` pour ces disques seulement, avec la règle déjà utilisée pour le core RetroArch. Vérifié sur la machine de test : le jeu démarre (« RESTORE OLD GAME (Y/N)? »).
- **Eden** se met maintenant à jour seul depuis ses versions stables (stable.eden-emu.dev, empreinte mesurée comme pour RetroArch, Dolphin et Ryubing). Seule une version publiée après la version installée est prise : la v0.2.1 de juin ne remplace pas la nightly de novembre qu'utilise ROMDeck (vérifié sur la machine de test : « À jour »).
- `docs/EMULATORS.md` : 37 émulateurs installables par ROMDeck, tous mis à jour automatiquement.
- Non faits, avec la raison : BigPEmu (Jaguar CD), dont Flathub propose toujours la 1.221 qui s'arrête sur « Press S » ; Model 2 Emulator, programme Windows seulement ; simple64, abandonné au profit de Gopher64 ; Snes9x, dont l'AppImage officielle est la même fenêtre à menus que le Flatpak écarté ; A7800, Virtual Jaguar et Mednafen sans version Linux officielle utilisable telle quelle. Leurs consoles, sauf Jaguar CD et Model 2, ont déjà un émulateur installable.

## 0.10.0-alpha.446 — RetroArch, Dolphin et Ryubing se mettent à jour seuls, même sans empreinte publiée (2 décembre 2026)
Demande : « pour retroarch, dolphin et ryubing faut pouvoir les maj aussi même sans signature ».
- Leurs sources ne publient pas l'empreinte de leurs fichiers : jusqu'ici, une nouvelle version était seulement annoncée et arrivait avec ROMDeck. Elle s'installe maintenant toute seule, avec les autres (« Émulateurs toujours à jour »).
- Contrôles faits à la place de l'empreinte : fichier pris uniquement sur le site officiel du projet (buildbot libretro, dl.dolphin-emu.org, git.ryujinx.app), en HTTPS, à l'adresse que donne sa propre liste de versions ; taille annoncée par la forge vérifiée (Ryubing) ; type de fichier vérifié (AppImage, archive 7z pour RetroArch). ROMDeck mesure ensuite l'empreinte et l'installation la contrôle comme une empreinte publiée. Comme pour les autres : jamais pendant un jeu, sauvegardes copiées avant, ancienne version gardée et remise si quelque chose échoue.
- Vérifié sur la machine de test : mise à jour de RetroArch par ce chemin (archive de 171 Mio prise sur le buildbot, AppImage extraite et mesurée, 33 fichiers de sauvegarde copiés avant) ; Vita3K mis à jour en même temps (4488 → 4489).
- `docs/EMULATORS.md` : RetroArch, Dolphin et Ryubing passent en « ✅ automatique ».

## 0.10.0-alpha.445 — « Configurer les manettes » visible pour puNES et RMG ; RMG attend la manette de Steam (2 décembre 2026)
- **La fiche cachait « Configurer les manettes » pour puNES et RMG.** Les écritures d'alpha.441/442 fonctionnaient, mais le plan de manettes les déclarait non disponibles (`canPrepare: false`, relevé sur la console de test). Elles sont maintenant proposées, et puNES accepte aussi un ordre de manettes choisi. Un test vérifie désormais que chaque émulateur doté d'une écriture de manettes est bien proposé.
- **RMG sous Steam Input (console de test, GoldenEye)** : aucune entrée n'arrivait en jeu. RMG n'ouvre ses manettes qu'une fois, au démarrage de l'émulation ; s'il ne trouve encore aucune manette, il bascule le port sur le clavier pour toute la partie. Steam crée sa manette virtuelle au lancement du jeu, et RMG démarrait avant elle. Quand Steam masque une manette branchée (il va donc fournir la sienne), le lanceur attend maintenant que la manette de Steam apparaisse, six secondes au plus, avant de démarrer RMG.
- **Amiberry vérifié à la manette** sur la machine de test avec Blaze (jeu libre d'Aminet, 1994) : le tir lance la partie, le stick fait avancer et reculer le personnage.

## 0.10.0-alpha.444 — Xenia : plus de « Sign In » à chaque lancement ; Vita3K et DOSBox vérifiés (2 décembre 2026)
- **Xenia** : un jeu qui demande un profil (Banjo-Kazooie) ouvre la fenêtre « Sign In » de Xenia. Elle se pilote à la manette, mais créer le profil demande de taper un gamertag (Steam + X pour le clavier). Une fois le profil créé, Xenia le connecte sans retenir ce choix : la fenêtre revenait à chaque lancement. Le lanceur de ROMDeck connecte maintenant d'office le profil quand il n'y en a qu'un et que le joueur n'a pas choisi d'emplacement 0. Seulement pour le Xenia Linux, pas celui d'EmuDeck sous Wine.
- Vérifié sur la machine de test : profil créé une fois à la manette, puis au lancement suivant le jeu passe directement à sa question Xbox LIVE (« Continue playing offline » à la manette), puis au menu et à la partie. Le profil d'essai a ensuite été retiré.
- **Vita3K** : manette vérifiée en jeu (vitaSnake : A entre dans le jeu, la croix choisit le mode).
- **DOSBox Staging** : la manette est vue comme le joystick du PC émulé. Un jeu DOS qui ne lit que le clavier (row4) ne peut pas s'y jouer sans modèle clavier de Steam Input : la fiche le dit maintenant, au lieu de « Le jeu doit prendre en charge deux contrôleurs ».

## 0.10.0-alpha.443 — openMSX : la manette dirige enfin le jeu (1er décembre 2026)
- **openMSX ignorait la manette.** Dans Antarctic Adventure, en « PLAY with JOYSTICK », le pingouin ne réagissait pas au stick. openMSX branche bien un joystick MSX sur le port A, mais il calcule son affectation avant d'avoir vu les manettes : l'affectation restait vide.
- ROMDeck la pose maintenant au lancement, deux secondes après le démarrage et seulement pour les manettes qu'openMSX voit : stick ou croix, A = bouton 0, B = bouton 1. La manette 1 va sur le port A, la manette 2 sur le port B.
- Les profils openMSX générés avant cette version reçoivent ces réglages à la mise à jour, pour la console comme pour un jeu. Une machine choisie à la main n'est pas touchée.
- Vérifié sur la machine de test : le pingouin va à gauche puis à droite au stick et saute la première crevasse. Ce jeu demande encore la touche « 1 » du clavier pour choisir le joystick : c'est son propre menu.

## 0.10.0-alpha.442 — RMG : « Configurer les manettes » (1er décembre 2026)
- **RMG (Rosalie's Mupen GUI) reçoit maintenant la manette.** Sans profil d'entrée, GoldenEye affichait « No controller in controller socket 1 ». « Configurer les manettes » écrit les ports N64 en mode « Automatic » de RMG, qui ouvre la manette SDL de chaque joueur dans l'ordre de Steam. Les boutons sont ceux du profil « steamdeck » d'EmuDeck, et Select + Start quitte le jeu comme avec EmuDeck. Un profil utilisateur choisi dans RMG est désactivé pour ces ports, sinon il remplacerait celui de ROMDeck.
- Une à quatre manettes. Seules ces clés appartiennent à ROMDeck : RMG réécrit son fichier en quittant, le profil reste valide, et « Restaurer » remet les valeurs d'origine. Le fichier de la copie lancée est visé (portable ROMDeck ou Flatpak).
- **Faux signalement corrigé** : la fiche disait « RMG n'associe aucune manette au port 1 » même pour un RMG réglé à la main. Le contrôle cherchait une clé que RMG n'écrit pas (`PluginEnabled` au lieu de `PluggedIn`). Un profil utilisateur (celui d'EmuDeck, `UseProfile = "steamdeck"`) compte aussi comme réglé.
- Vérifié sur la machine de test avec le RMG portable : Start fait passer GoldenEye de l'intro à « Select File », le profil tient après la fermeture de RMG, et la restauration est acceptée.

## 0.10.0-alpha.441 — puNES : « Configurer les manettes » (1er décembre 2026)
- **puNES reçoit maintenant la manette du joueur.** Jusqu'ici, il laissait le joueur 1 au clavier (`P1J GUID=NULL`) et ROMDeck ne pouvait que le signaler. « Configurer les manettes » écrit dans `input.cfg` l'identifiant de chaque manette, calculé comme puNES le calcule (type de bus, fabricant, produit, version et numéro de série de la manette). puNES garde ses propres boutons par défaut pour cette manette.
- Un ou deux joueurs (ports NES 1 et 2), dans l'ordre choisi ; les manettes virtuelles de Steam passent en premier quand elles existent. Deux manettes que puNES ne saurait pas distinguer (même identité) sont refusées avec une explication, au lieu de donner la même manette aux deux joueurs.
- Seules ces clés appartiennent à ROMDeck : puNES peut réécrire son fichier en quittant, le profil reste valide, et « Restaurer » remet les lignes d'origine. Le fichier de la copie lancée est visé (portable ROMDeck ou Flatpak).
- Vérifié sur la machine de test avec le puNES portable : la 240p Test Suite répond au stick et à Start, le profil tient après la fermeture de puNES, et la restauration remet `P1J GUID=NULL`.

## 0.10.0-alpha.440 — PlayStation jouable avec ROMDeck seul : DuckStation (1er décembre 2026)
- **DuckStation portable démarre enfin.** Les versions officielles récentes refusent de tourner une fois extraites (« Process Startup Failed », sans texte) : elles vérifient qu'elles tournent depuis leur AppImage montée. ROMDeck garde son AppDir suivi (empreinte, mises à jour), mais son `AppRun` lance maintenant l'AppImage vérifiée elle-même.
- **Plus de question « créer un raccourci ? »** au premier lancement (fenêtre à la souris) : les réglages isolés de « Configurer les manettes » posent `[Main] NoDesktopFile = true`, en plus de l'assistant déjà désactivé.
- Vérifié sur la machine de test, sans réglage EmuDeck : Ace Combat 3 jusqu'à l'écran titre, menu Select + R3 à la manette, puis tout remis. `docs/EMULATORS.md` : 23 émulateurs portables vérifiés en jeu.
- **Thème Nova de GameDeck** : l'accent et le texte sur accent de ROMDeck suivent `--gamedeck-accent` / `--gamedeck-on-accent` quand GameDeck les définit (couleurs actuelles sinon), y compris le focus des modes.

## 0.10.0-alpha.439 — NES jouable avec ROMDeck seul : MesenCE (1er décembre 2026)
- **Mesen portable vient maintenant de MesenCE** (Mesen Community Edition, nesdev-org, 2.2.1, archive Linux avec son empreinte publiée) : le Mesen 2.1.1 de SourMesen plantait sur tout jeu NES. MesenCE est aussi la version qu'utilise EmuDeck. Un Mesen 2.1.1 déjà installé par ROMDeck passe à MesenCE par la mise à jour automatique.
- **Premier lancement** : MesenCE jamais configuré ouvrait son assistant (souris ou clavier). ROMDeck pose un `settings.json` vide à l'installation et au lancement s'il n'y en a aucun ; MesenCE démarre alors le jeu avec ses valeurs par défaut.
- **Manettes** : sur des réglages neufs, « Configurer les manettes » ajoute la section de la console et les ports manquants, au lieu de refuser (« Schéma MesenCE non reconnu »). Pour la NES, si le port n'a encore aucune affectation de manette, ROMDeck pose celle que MesenCE écrit lui-même pour la première manette. Une affectation existante n'est jamais remplacée.
- Vérifié sur la machine de test, sans réglage EmuDeck : Thwaite (homebrew NES) passe de l'écran de licence au menu avec Start. `docs/EMULATORS.md` : 22 émulateurs portables vérifiés en jeu.

## 0.10.0-alpha.438 — manettes des émulateurs portables vérifiées ; puNES signalé (1er décembre 2026)
- Manette vérifiée en jeu sur la machine de test avec les émulateurs portables de ROMDeck, sans réglage EmuDeck :
  - mGBA : Goodboy Galaxy passe de l'intro à la partie ;
  - Flycast : 4 Wheel Thunder quitte sa démo pour l'écran titre ;
  - xemu : la vidéo d'intro d'Agent Under Fire est interrompue ;
  - PCSX2, Cemu, Azahar et Gopher64 : alpha.437.
- **puNES** n'affecte aucune manette au joueur 1 (`P1J GUID=NULL`, clavier seulement), et ROMDeck ne sait pas encore la configurer : la fiche et la page Steam du jeu le disent maintenant (« puNES n'associe aucune manette au joueur 1 »).

## 0.10.0-alpha.437 — jouable avec ROMDeck seul, sans EmuDeck : PCSX2, Cemu, Azahar, Gopher64 (1er décembre 2026)
Demande : « un max fonctionnel entièrement avec ROMDeck, et toujours détecter ce que l'utilisateur a déjà installé ». Sur machine de test, chaque essai simule une machine sans EmuDeck : réglages natifs de l'émulateur mis de côté, émulateur portable de ROMDeck, « Configurer les manettes », jeu lancé par Steam. Puis tout est remis.
- **PCSX2** n'avait jamais été configuré : son assistant (à la souris) s'ouvrait, il n'avait pas de BIOS, et « Configurer les manettes » refusait (« Configuration introuvable »). ROMDeck écrit maintenant ses premiers réglages quand il n'en a aucun : assistant marqué fait, pas de vérification de mise à jour au démarrage, et le dossier BIOS de ROMDeck (où arrive le BIOS importé). C'est fait à l'installation et à la préparation des manettes ; un fichier existant n'est jamais touché. La fiche le signale tant que ce n'est pas fait. Vérifié : 7 Sins démarre, et Select + R3 ouvre le menu.
- **Azahar et melonDS** : pour une copie sans réglages encore, le profil manettes était écrit dans le fichier d'une autre copie (celui du Flatpak), que la copie lancée ne lit pas. Il va maintenant dans le fichier de la copie qui lance le jeu, créé s'il manque. Pour Azahar, avec le nombre de profils, sans quoi il recrée son profil clavier. Vérifié : Mario Party Star Rush répond à la croix.
- **Gopher64** : « Configurer les manettes » refusait la copie portable (« Exécutable Gopher64 non reconnu »). Vérifié : GoldenEye passe de l'intro à la sélection de mission à la manette.
- **Nintendo 64** : sur une machine sans émulateur, ROMDeck installe d'abord Gopher64, dont il sait configurer la manette, au lieu de RMG, qui démarrait sans manette. Un RMG déjà installé reste détecté et utilisé (test).
- **Cemu** vérifié aussi depuis zéro : pas d'assistant, profil « ROMDeck Player 1 », plein écran.

## 0.10.0-alpha.436 — RMG sans manette signalé sur la fiche (1er décembre 2026)
- Essai des manettes avec les émulateurs portables sur la machine de test. GoldenEye sous RMG (portable 0.9.1) affichait « No controller in controller socket 1 », alors que la fiche ne disait rien : RMG n'avait aucun profil d'entrée (`Input Plugin Profile 0`), et ROMDeck ne sait pas encore en écrire un. La fiche et la page Steam du jeu affichent maintenant « RMG n'associe aucune manette au port 1 », pour les copies native et Flatpak. Un profil au clavier est signalé aussi.
- Vérifié pour les autres : PCSX2 et Azahar étaient déjà signalés ; Cemu portable lit les réglages natifs, qui ont une manette SDL pour le joueur 1.

## 0.10.0-alpha.435 — l'émulateur portable installé par ROMDeck passe en premier ; Mesen et DuckStation portables à reprendre (1er décembre 2026)
- **Le portable que ROMDeck a installé passe avant les autres copies du même émulateur.** Sur machine de test, le binaire Mesen d'EmuDeck (`~/Applications/Mesen`) cachait le `Mesen.AppDir` que ROMDeck venait d'installer et qu'il tient à jour : la fiche ne le proposait pas. Un AppDir portant la marque de ROMDeck vient maintenant en premier. Sinon, l'ordre est inchangé (le binaire Mesen reste préféré à un AppDir étranger).
- **Essai Mesen et DuckStation portables** (accord donné : dossiers EmuDeck renommés le temps de l'essai, puis remis) :
  - Mesen 2.1.1 portable plante au chargement de tout jeu NES (`std::bad_cast`). Ce n'est ni la configuration (assistant de premier lancement fait), ni la locale. Le MesenCE 2.2.1 d'EmuDeck lance les mêmes jeux.
  - DuckStation du 26/11 portable s'arrête sur « Process Startup Failed », sans message. Le processeur a bien SSE4.1.
  - Les deux sont marqués « installé, le jeu ne démarre pas » dans `docs/EMULATORS.md`. Machine de test a retrouvé ses copies EmuDeck.

## 0.10.0-alpha.434 — RetroArch et Gopher64 portables vérifiés ; mise à jour automatique éprouvée (1er décembre 2026)
- Vérifié sur la machine de test : Nova the Squirrel (homebrew NES, cœur FCEUmm) avec le RetroArch portable de ROMDeck 1.22.2, et GoldenEye avec Gopher64 portable 1.2.4. `docs/EMULATORS.md` : 21 émulateurs portables vérifiés en jeu. Restent Mesen et DuckStation (dossiers EmuDeck présents sur la machine de test) et RPCS3 (pas de jeu PS3).
- « Mettre à jour les émulateurs maintenant » avec 13 portables installés : tous lus « à jour » sauf Vita3K (4482 → 4487), mis à jour seul, avec vérification de l'empreinte publiée et enregistrement de la nouvelle version. Eden et RetroArch : « mise à jour avec ROMDeck » (leurs sources ne publient pas d'empreinte).
- Aucun changement de code.

## 0.10.0-alpha.433 — PCSX2 portable vérifié en jeu (1er décembre 2026)
- À la demande, son BIOS PS2 a été copié, sans rien écraser, dans `~/Emulation/bios`, le dossier BIOS des réglages natifs de PCSX2. La ligne « BIOS de cette copie de PCSX2 » (alpha.432) disparaît alors de la fiche.
- Vérifié sur la machine de test : 7 Sins démarre avec le PCSX2 portable de ROMDeck (2.8.2). Avec le profil manettes de ROMDeck, Select + R3 ouvre le menu de pause. Profil rendu et choix remis ensuite.
- `docs/EMULATORS.md` : 19 émulateurs portables vérifiés en jeu. Aucun changement de code.

## 0.10.0-alpha.432 — émulateurs portables vérifiés en jeu, et ce qui les empêchait (1er décembre 2026)
Essai sur la machine de test : neuf émulateurs portables installés par ROMDeck (mGBA, PCSX2, Flycast, RMG, Azahar, puNES, Amiberry, Cemu, xemu), puis un jeu lancé par Steam avec chacun.
- **Le lanceur reconnaît les émulateurs portables.** Ils démarrent par `~/Applications/<Nom>.AppDir/AppRun`, et le lanceur ne regardait que le nom « AppRun ». Résultat : xemu sans sa configuration ROMDeck (écran « Configure machine settings »), Amiberry sans Kickstart ni modèle A1200 pour un jeu AGA (écran AROS), Flycast sans dossier BIOS, Mesen sans ses micrologiciels, mGBA sans son dossier de réglages. Les correctifs du jour pour Ryubing (`--hide-updates`, manettes) ne s'appliquaient pas non plus à sa copie portable. Le nom de l'AppDir compte maintenant. Revérifié : Alien Breed 3D (A1200) et Agent Under Fire (xemu) démarrent.
- **puNES** ouvrait « puNES Initial Setup », une fenêtre à la souris, avant tout jeu. ROMDeck prépare un `~/.config/puNES/puNES.cfg` vide (puNES le complète) à l'installation et au lancement. Un fichier existant n'est jamais touché, et rien ne va dans l'AppDir, qu'une mise à jour remplace.
- **Cemu** démarre en plein écran (`-f`) : sa fenêtre et sa barre de menus restaient visibles par-dessus le jeu.
- **PCSX2** : la fiche vérifie aussi le BIOS dans le dossier de la copie choisie. Le PCSX2 portable lit les réglages natifs (`~/.config/PCSX2`), dont le dossier BIOS n'avait pas de BIOS PS2, alors que la fiche le disait reconnu. La ligne « BIOS de cette copie de PCSX2 » le signale sans bloquer « Jouer ».
- La fiche affiche « portable ROMDeck » au lieu de « emudeck-appdir » pour les émulateurs que ROMDeck a installés.
- Vérifié à l'image sur la machine de test : 240p Test Suite (puNES), Goodboy Galaxy démo (mGBA), Chroma Circuit (Flycast), GoldenEye (RMG), Mario Party Star Rush (Azahar), Alien Breed 3D (Amiberry), Homebrew App Store (Cemu), Agent Under Fire (xemu). `docs/EMULATORS.md` : 18 émulateurs portables vérifiés en jeu. Mesen et DuckStation n'ont pas pu être essayés : machine de test a déjà leurs dossiers EmuDeck, que ROMDeck ne remplace pas.

## 0.10.0-alpha.431 — essai Ryubing à deux consoles réussi ; clés vérifiées pour la copie lancée (1er décembre 2026)
- **Vérifié à deux consoles** (deux consoles de test, accord donné) : Mario Kart 8 Deluxe sous Ryubing 1.3.3. Machine de test héberge par ROMDeck en groupe LDN privé ; la console de test « Rejoindre » par DeckLink ; salle « Jeu sans fil local » créée sur la machine de test, rejointe par la console de test (deux Mii dans le garage) ; course à deux sur Mario Kart Stadium, commandes séparées, vue de chaque console. À la sortie, les deux `Config.json` reviennent aux réglages du joueur (mode 0, phrase vide). Rendu possible par alpha.429, alpha.430 et DeckLink 0.7.31.
- **Clés Ryubing vérifiées là où la copie lancée les lit.** Sur la console de test, les clés du Flatpak faisaient dire « prêt » pour la copie d'EmuDeck (`~/Applications/publish`, données dans `~/.config/Ryujinx` sans clés), que la fiche lançait ensuite. Seul compte maintenant le dossier de la copie choisie : celui du Flatpak, le dossier `portable` à côté d'une copie native, sinon `~/.config/Ryujinx`.

## 0.10.0-alpha.430 — la manette répond dans Ryubing quand Steam Input gère les manettes (1er décembre 2026)
- Essai à deux consoles, suite : la console de test a **rejoint** par DeckLink la partie Ryubing hébergée sur la machine de test (groupe LDN privé, Mario Kart 8 Deluxe). Mais sa manette ne répondait pas : Steam, quand Steam Input gère les manettes, passe aux jeux la liste `SDL_GAMECONTROLLER_IGNORE_DEVICES` qui cache les vraies manettes, et le profil Ryubing préparé par ROMDeck vise justement la vraie manette (« No matching controllers found »). Pour Ryubing, le lanceur ne reprend plus la liste de Steam (seuls les périphériques qui ne sont pas des manettes restent cachés) et retire `SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT`, comme SplitDeck 0.3.89.

## 0.10.0-alpha.429 — Ryubing à deux consoles : session annoncée, bonne version, sans fenêtre de mise à jour (1er décembre 2026)
Essai deux consoles de test accepté par l'auteur (Mario Kart 8 Deluxe, Ryubing 1.3.3, groupe LDN privé par DeckLink). Trois défauts trouvés et corrigés :
- **La partie hébergée n'était jamais annoncée à DeckLink.** Après « Héberger », ROMDeck attendait que l'émulateur écoute sur son port local ; Ryubing n'écoute rien en local (il passe par le serveur de Ryubing). DeckLink gardait la présence du démarrage, « aucune session active vérifiée », et l'ami ne voyait pas « Rejoindre ». L'annonce part maintenant dès que le jeu tourne avec sa session vérifiée.
- **Version du jeu fausse.** Une mise à jour installée par ROMDeck dans Eden était comptée pour Ryubing, qui fait tourner le jeu de base : l'hôte annonçait la v1507328, l'ami en v0 était refusé (« Version du jeu différente »). Seules comptent maintenant les mises à jour de l'émulateur qui lance le jeu, des deux côtés ; pour Ryubing, ROMDeck lit aussi celle choisie dans son propre gestionnaire (`games/<titre>/updates.json`).
- **Écran noir au lancement.** Ryubing 1.3.3 ouvrait par-dessus le jeu « Mettre à jour vers 1.4.0 ? », une fenêtre que seule une touche Échap fermait. ROMDeck lance Ryubing avec `--hide-updates` (option lue dans Ryubing 1.3.3) : les mises à jour des émulateurs restent faites par ROMDeck.
- Vérifié sur la machine de test : groupe privé écrit puis réglages du joueur remis à la fermeture du jeu ; « Rejoindre » proposé sur la console de test une fois l'annonce envoyée. Jonction complète à refaire avec cette version des deux côtés.

## 0.10.0-alpha.428 — dépôt à jour, sortie du dernier lancement sur la fiche (1er décembre 2026)
Demande : « met bien à jour le repos avec captures à jour, informations à jour, liste des émulateurs fonctionnels ».
- **Liste des émulateurs** : `docs/EMULATORS.md` (et `.en.md`), générée depuis les tables d'installation et de mise à jour par `scripts/emulators_doc.py` : pour chacun des 44 émulateurs, ses consoles, son installation par ROMDeck (portable officiel en dernière version ou épinglé, Flathub), sa mise à jour automatique, et ce qui a été vérifié sur la machine de test. Le README a une section « Émulateurs » et les compteurs (36 installés par ROMDeck, 24 portables, 35 à jour tout seuls) sont vérifiés par les tests.
- **Captures refaites sur la machine de test** : accueil, bibliothèque, fiche d'un jeu, Découvrir, Téléchargements, Systèmes, Paramètres, plus deux nouvelles : « Émulateurs toujours à jour » et le menu de DuckStation ouvert par Select + R3. Galerie, README et guide d'utilisation (installation sans Flatpak, mises à jour, menus en jeu) mis à jour.
- **Sortie du dernier lancement sur la fiche** : « Prérequis et diagnostic › Voir ce qu'a écrit l'émulateur au dernier lancement » montre les 40 dernières lignes gardées par le lanceur (alpha.427), codes de couleur et avertissement inoffensif de l'overlay 32 bits de Steam retirés, lues seulement à la demande, jamais exportées. Nouvelle méthode `game_launch_output`. Vérifié sur la machine de test (Antarctic Adventure, openMSX).
- **Corrigé, vu sur les captures** : la barre de raccourcis collante des Paramètres et la barre de filtres des Téléchargements étaient transparentes (une règle générale des panneaux de boutons les rendait sans fond), le texte défilait à travers ; elles sont de nouveau opaques, et la barre des Paramètres n'a plus le fondu de droite des listes défilantes. Téléchargements affichait « Ouvrir la configuration openmsx » : les noms d'émulateurs de l'interface sont complétés (même liste que la documentation, vérifiée par un test), aussi dans « Émulateur de ce jeu » sur la fiche.

## 0.10.0-alpha.427 — openMSX sans Flatpak, journal du dernier lancement (1er décembre 2026)
- **Journal du dernier lancement** : la fin de ce qu'écrit l'émulateur au lancement d'un jeu est gardée pour chaque jeu (256 Kio au plus, dans le dossier de données de ROMDeck, lisible par son seul utilisateur, jamais exportée car elle peut contenir des chemins et des noms). Un émulateur qui se ferme aussitôt laisse ainsi sa raison.
- **openMSX 22.0** (MSX) s'installe sans Flatpak : dernière version stable sur GitHub (archive ZIP officielle, empreinte publiée vérifiée), dont seuls `bin/` et `share/` sont dépliés. Grâce au journal du dernier lancement, la cause de sa fermeture immédiate a été trouvée : il cherchait ses machines dans « /share ». Le lanceur de ROMDeck lui donne maintenant son dossier de données et un dossier personnel propre (`~/.local/share/romdeck-openmsx`, sans la fenêtre « Quick Setup Editor » qui ne se ferme qu'à la souris), comme pour le Flatpak ; le `~/.openMSX` du joueur n'est pas utilisé.
- **Vérifié sur la machine de test, à l'image** : Antarctic Adventure joué avec openMSX portable ; le menu de pause de PCSX2 (7 Sins) et celui de DuckStation (Ace Combat 3) s'ouvrent avec Select + R3 (alpha.419). Puis tout remis en place.

## 0.10.0-alpha.426 — Ryubing, quelle que soit sa version (1er décembre 2026)
Demande : « Ryu, faut que ça marche peu importe la version ».
- **Profils de manettes Ryubing pour toutes les versions.** ROMDeck n'exigeait que la configuration de Ryubing 1.3.3 (`Config.json` version 70) : avec la 1.4.0 (version 73, SDL3), préparer les manettes était refusé. Il accepte maintenant toute configuration à partir de la version 70 et écrit des entrées `GamepadSDL3` pour la 1.4.0, `GamepadSDL2` avant. Les identifiants de manettes sont les mêmes avec SDL2 et SDL3 (constaté sur la machine de test avec une manette Xbox virtuelle), et la 1.4.0 lit encore les anciennes entrées : les profils déjà préparés restent valables.
- **Profil gardé quand Ryubing réécrit sa configuration.** La 1.4.0 ajoute un champ à chaque manette en quittant ; ROMDeck ne compare plus que les valeurs qu'il a écrites (dans le module et dans le lanceur), et `GamepadSDL2`/`GamepadSDL3` valent la même entrée.
- **Ryubing 1.4.0 installable sans Flatpak**, depuis sa forge officielle ; la forge ne publie pas d'empreinte : ROMDeck épingle celle qu'il a mesurée. La vérification des mises à jour annonce une version plus récente de Ryubing.
- **Vérifié sur la machine de test** : Ryubing 1.4.0 portable installé par ROMDeck ; profil de manettes préparé sur une configuration version 73 (`GamepadSDL3`, bon identifiant) ; Balatro lancé par Steam avec lui ; à la fermeture, Ryubing a réécrit sa configuration (nouveau champ ajouté) et le profil est resté « préparé », non modifié. Puis profil restauré (manettes d'origine), choix du jeu remis, Ryubing portable retiré.
- Le sans-fil local (LDN) et l'hébergement privé par DeckLink utilisent les mêmes réglages dans les deux versions (`multiplayer_mode`, phrase de groupe, serveur), lus dans les sources de la 1.4.0.

## 0.10.0-alpha.425 — encore plus d'émulateurs suivis par la mise à jour automatique (1er décembre 2026)
- **Lichii BC-250** se met à jour tout seul (dernière version publiée sur GitHub avec son empreinte), comme les autres émulateurs portables.
- **puNES** est suivi lui aussi : sa version actuelle (0.111) n'a pas d'empreinte publiée et reste celle de ROMDeck ; la suivante sera installée automatiquement, GitHub publiant désormais l'empreinte de chaque nouveau fichier.
- **Dolphin** et **RetroArch** portables, dont les sources ne publient pas d'empreinte : la vérification lit leur dernière version stable (page de mise à jour de Dolphin, buildbot de libretro) et annonce une version plus récente, qui arrive avec une version suivante de ROMDeck. Aujourd'hui : Dolphin 2609b et RetroArch 1.22.2, déjà ceux de ROMDeck.
- Restent hors de la mise à jour automatique : Eden (ROMDeck garde un build plus récent que la dernière version stable, avec le correctif de Mario Strikers), Ryubing (la 1.4.0 du 30 novembre passe à SDL3 ; les profils de manettes de ROMDeck sont écrits pour la 1.3.3), les émulateurs d'EmuDeck (EmuDeck) et les Flatpak installés pour tout le système (ROMDeck fonctionne sans droits administrateur).

## 0.10.0-alpha.424 — DOSBox Staging sans Flatpak (1er décembre 2026)
- **DOSBox Staging** (DOS) s'installe sans Flatpak : ROMDeck prend sa dernière version stable sur GitHub (archive `tar.xz` officielle, empreinte publiée vérifiée) et n'en déplie que le programme, ses bibliothèques, ses ressources et ses extensions. Il n'a besoin que de libstdc++ et de la libc du système. Il suit ensuite la mise à jour automatique.
- ROMDeck sait déplier une archive d'arborescence en `tar.xz` ou en ZIP dont le dossier racine change à chaque version : seuls les fichiers et dossiers ordinaires des parties gardées sont écrits, tout lien sortant, fichier spécial ou dossier racine inattendu refuse l'archive entière.
- Corrigé : choisir pour un jeu un émulateur portable de ROMDeck déjà installé échouait (« 'sha256' ») pour les émulateurs suivis en « dernière version », et aurait échoué pour tout émulateur portable après une mise à jour automatique. Un dossier d'émulateur portant la marque de ROMDeck est maintenant utilisé tel quel.
- **openMSX** n'est pas proposé : son archive officielle s'installe (bibliothèques trouvées), mais un jeu MSX lancé avec elle se fermait aussitôt sur la machine de test, sans message lisible. Il reste sur Flathub en attendant.
- **Vérifié sur la machine de test** : DOSBox Staging 0.83.1 installé par ROMDeck, un jeu DOS lancé par Steam avec lui (processus actif) ; puis retiré, choix du jeu remis.

## 0.10.0-alpha.423 — encore plus d'émulateurs installés tout seuls (1er décembre 2026)
Demande : « un max d'émulateurs possible auto installables ». Sept de plus s'installent sans Flatpak, sans droits administrateur :
- **DuckStation** (PlayStation), **RPCS3** (PlayStation 3), **RMG** (Nintendo 64), **Amiberry** (Amiga) et **Mesen** (NES, Super Nintendo, Game Boy, PC Engine…) : ROMDeck prend leur **dernière version stable** publiée sur GitHub, seulement si GitHub publie son empreinte SHA-256, et la vérifie (Mesen : l'exécutable sort du ZIP vérifié). Ils suivent ensuite la mise à jour automatique ; RPCS3, qui publie presque un build par jour, au plus une fois par semaine.
- **Dolphin** (GameCube, Wii) 2609b et **puNES** (NES) 0.111 : leurs sources ne publient pas d'empreinte ; ROMDeck épingle celle qu'il a mesurée, comme pour RetroArch. Ils se mettent à jour avec ROMDeck.
- **Vita3K** et **Xenia**, déjà installables, se mettent maintenant à jour tout seuls (Vita3K : build 4377 → 4480 disponible).
- Un émulateur déjà présent sous le même nom de dossier (installé par un autre outil) est signalé dès l'aperçu et gardé tel quel ; une image téléchargée est retirée si son installation échoue.
- **Vérifié sur la machine de test** : RMG 0.9.1 (dernière version) et Dolphin 2609b installés par ROMDeck et détectés ; un jeu GameCube lancé par Steam avec le Dolphin portable (processus actif) ; DuckStation et Mesen correctement refusés (dossiers d'une autre installation déjà là). Puis retirés et le choix du jeu remis. Image non observable (capture de la machine de test noire).
- Toujours sans version portable : DOSBox Staging et openMSX (archives d'arborescence, lot suivant), ares, bsnes, Stella, ScummVM, MAME, Hatari, Ryubing (pas de build Linux officiel exploitable).

## 0.10.0-alpha.422 — partie Ryubing privée par DeckLink (1er décembre 2026)
Demande : héberger une partie Switch en sans-fil local avec Ryubing et la faire rejoindre par un ami via DeckLink.
- **Héberger** (« Héberger une partie » sur la fiche d'un jeu Switch lancé avec Ryubing) : ROMDeck tire une phrase de groupe privée pour cette partie (`Ryujinx-` et 8 chiffres hexadécimaux, la forme de Ryubing), met Ryubing en mode LDN avec ce groupe, lance le jeu et annonce la partie à DeckLink tant qu'il tourne. Les réglages du joueur reviennent à la fermeture de Ryubing.
- **Rejoindre** par DeckLink : la phrase n'arrive que par la présence chiffrée de DeckLink (0.7.29) ; ROMDeck vérifie qu'elle a la forme exacte de Ryubing, que c'est le même jeu Switch et la même mise à jour, règle le Ryubing de l'ami sur ce groupe et lance le jeu. La partie se rejoint dans le menu sans-fil local du jeu. Par Internet aussi : les deux Ryubing se retrouvent sur le serveur de Ryubing, sans tunnel.
- Une session sans phrase valide est refusée, sans rien écrire.
- **Non vérifié à deux consoles** (la console de test n'est pas utilisée pour les essais) ; sur la machine de test, l'hébergement est vérifié jusqu'à la session annoncée (voir ci-dessous).

## 0.10.0-alpha.421 — melonDS et Gopher64 sans Flatpak (1er décembre 2026)
- **melonDS 1.1** (Nintendo DS) : son AppImage officiel est publié dans un ZIP. ROMDeck vérifie le ZIP (empreinte publiée par GitHub), en sort le seul AppImage attendu (aucun autre fichier, aucun lien), le vérifie à son tour et le déplie comme les autres.
- **Gopher64 1.2.4** (Nintendo 64) : publié comme un seul exécutable Linux ; ROMDeck le vérifie et le range dans `~/Applications/Gopher64.AppDir` avec son propre lanceur. Il n'a besoin que de bibliothèques présentes partout (libstdc++, fontconfig, libc).
- Sans Flatpak, la Nintendo DS prend melonDS et la Nintendo 64 Gopher64 ; les deux suivent aussi la mise à jour automatique (dernière version stable de GitHub ; pour melonDS, l'empreinte publiée est celle du ZIP et l'AppImage est mesuré en le sortant).
- **Vérifié sur la machine de test** : les deux installés par ROMDeck, détectés avant les Flatpak, vus « à jour » par la vérification ; un jeu Nintendo DS lancé par Steam avec le melonDS portable (processus actif). Puis retirés, choix du jeu remis. Image non observable (capture de la machine de test noire).

## 0.10.0-alpha.420 — émulateurs toujours à jour, RetroArch sans Flatpak (30 novembre 2026)
Suite de la demande (prérequis installés tout seuls quel que soit le système) : RetroArch, qui fait tourner la plupart des consoles, s'installe maintenant aussi sans Flatpak.
- **RetroArch 1.22.2 officiel** depuis le buildbot de libretro (`stable/1.22.2/linux/x86_64/RetroArch.7z`, 179 Mo). Le buildbot ne publie pas d'empreinte : ROMDeck épingle celle de l'archive et celle de l'AppImage qu'elle contient, et vérifie les deux.
- L'archive est ouverte avec le 7-Zip officiel déjà géré par ROMDeck ; l'AppImage est dépliée dans `~/Applications/RetroArch.AppDir` comme les autres émulateurs portables.
- Les dossiers de RetroArch nécessaires à ses menus et à la manette (`assets`, `autoconfig`, `cores` pour les fiches des cœurs, `filters`) sont copiés dans `~/.config/retroarch` **seulement s'ils n'existent pas** : rien du joueur n'est remplacé. Bases de données, shaders et overlays (300 Mo) sont laissés de côté ; RetroArch fonctionne sans eux.
- Sans Flatpak, NES, Super Nintendo, PlayStation, Nintendo 64, Game Boy et les autres consoles de RetroArch passent par ce RetroArch ; le cœur se choisit ensuite sur la fiche du jeu, comme avant.
**Émulateurs toujours à jour** (demande : « faut que les émulateurs soient toujours a jour ») :
- Toutes les 6 heures, jamais pendant un jeu, ROMDeck met à jour tout seul les émulateurs qu'il gère : ses versions portables (dernière version **stable** publiée sur GitHub, prise seulement si GitHub publie son empreinte SHA-256, vérifiée avant dépliage) et les émulateurs Flathub de l'utilisateur (`flatpak --user`, commit confirmé après). Les sauvegardes de l'émulateur sont copiées avant ; l'ancienne version portable est gardée et remise si quelque chose échoue ; un émulateur en cours d'utilisation, ou un disque sans assez de place, attend la vérification suivante.
- Réglage **« Émulateurs toujours à jour »** (Paramètres › Mise à jour de ROMDeck), activé par défaut, et bouton « Mettre à jour les émulateurs maintenant » qui dit, pour chacun, la version installée et la dernière.
- Restent à leur canal : les émulateurs d'EmuDeck (EmuDeck), ceux du système (le système), RetroArch portable (le buildbot ne publie pas d'empreinte : il suit les versions de ROMDeck).

**RetroArch sans Flatpak** :
- **Vérifié sur la machine de test** : installation par ROMDeck (téléchargement, empreintes, extraction, `assets` 6 563 fichiers, `autoconfig` 562, `filters` 118 ; `cores` déjà présent laissé tel quel), RetroArch portable détecté avant le Flatpak ; puis retiré. **Non vérifié** : un jeu lancé avec ce RetroArch (capture d'écran de la machine de test noire).

## 0.10.0-alpha.419 — émulateurs installés sans Flatpak, quel que soit le système (30 novembre 2026)
Demande : que ROMDeck, comme GameDeck, installe ses prérequis tout seul quel que soit le système. ROMDeck installait déjà l'émulateur, le cœur RetroArch et les BIOS autorisés avec le jeu, et son propre 7-Zip officiel ; mais sans Flatpak, l'installation d'un émulateur s'arrêtait sur « Flatpak n'est pas installé ».
- **Sept émulateurs en version portable officielle**, comme les outils de GameDeck : sans droits administrateur, sans gestionnaire de paquets, une version figée par émulateur, taille et empreinte SHA-256 vérifiées avant tout dépliage (identiques à l'empreinte publiée par GitHub, sauf mGBA 0.10.5 qui n'en publie pas) :
  - PPSSPP 1.20.4 (PSP), PCSX2 2.8.2 (PS2), Azahar 2127.1 (3DS), mGBA 0.10.5 (GBA, Game Boy), Cemu 2.6 (Wii U), xemu 0.8.139 (Xbox), Flycast 2.7 (Dreamcast, NAOMI, Atomiswave).
  - Installés dans `~/Applications/<Émulateur>.AppDir`, avec sauvegarde et retour arrière comme Eden, Vita3K et Xenia. L'image téléchargée s'appelle `romdeck-…AppImage` pour ne jamais rencontrer un fichier d'EmuDeck.
- **Sans Flatpak**, ROMDeck prend la version portable ; avec Flatpak, Flathub reste le choix par défaut. Le nouveau réglage **« Émulateurs portables officiels »** (Paramètres › Intégration Steam) les met en premier même quand Flatpak fonctionne. Les émulateurs déjà installés ne sont jamais remplacés.
- Le contrôle d'un émulateur déplié accepte un `AppRun` qui est un lien interne (PCSX2, mGBA, xemu) et trouve l'exécutable à l'installation quand l'image ne se lit pas d'avance (PPSSPP, DwarFS).
- Le jeu installé avec un émulateur portable est déclaré « appimage » à GameSourceHub, plus « flatpak ».
- **Limites** : RetroArch, Dolphin (GameCube, Wii), DuckStation, RPCS3 et les autres restent sur Flathub ou une copie déjà installée ; RetroArch portable (archive 7z officielle et ses fichiers de menu) est le lot suivant. Systèmes sans Flatpak simulés par les tests. Sur machine de test : xemu et PPSSPP portables installés par ROMDeck, Bomberman (PSP) lancé par Steam avec le PPSSPP portable ; image non observable (capture noire, aussi avec le Flatpak).

**Menus des émulateurs à la manette** (feuille de route) :
- DuckStation (profil v3) et PCSX2 (profil v5) ouvrent leur menu de pause (sauvegardes d'état, réglages, quitter) avec **Select + R3** du joueur 1, comme PPSSPP. Ils n'avaient que la touche Échap d'un clavier. Pas Select + Start : la configuration de PCSX2 posée par EmuDeck le donne déjà à « Quitter le jeu » (constaté sur la machine de test). La fiche du jeu le dit.
- Les profils déjà préparés gardent leur contenu ; la touche vient en préparant de nouveau. Pour PCSX2, la touche est rendue avec le reste à la restauration (vérifié sur la machine de test avec 7 Sins : ligne écrite, lancement par Steam accepté, `Keyboard/Escape` d'origine rendu).
- PPSSPP : rien à changer, Select + R3 est son propre réglage, déjà gardé par ROMDeck.

**Ryubing : sans fil local par Internet (LDN)** (feuille de route) :
- La fiche d'un jeu Switch joué avec Ryubing liste les parties publiques du serveur de Ryubing (`ldn.ryujinx.app`) : jeu, version du jeu, joueurs, groupe privé ou non, partie déjà lancée. Lu sur la machine de test : 38 parties.
- « Rejoindre » met Ryubing en mode LDN pour cette partie seulement, puis lance le jeu ; la partie se rejoint dans le menu sans fil local du jeu. Les réglages du joueur (`multiplayer_mode`, phrase de groupe) reviennent quand Ryubing se ferme ; une valeur changée entre-temps est laissée.
- Non fait : héberger un groupe privé et passer sa phrase à un ami par DeckLink, et la jonction réelle entre deux consoles (la console de test est hors essais).

## 0.10.0-alpha.418 — Lichii BC-250 garde ses propres réglages (30 novembre 2026)
Essai de GameDeck sur la console de test avec alpha.417 : Lichii BC-250 s'installe depuis la carte Switch, et **Mario Kart 8 Deluxe** y tourne en plein écran 1920 × 1080 sous le mode Jeu, menus à la manette, sortie propre par Steam. Le réglage par défaut de Lichii (`nx2_switches.txt`) suffit, sans `game.ini`. Corrigé :
- **Lichii réécrivait les réglages d'Eden** (`~/.config/eden/qt-config.ini`, 235 lignes après un lancement : mode avion, filtre, anticrénelage, NVDEC…). ROMDeck le lance désormais avec son propre dossier de réglages, `~/.config/romdeck-lichii`, copié une seule fois depuis celui d'Eden (la correspondance des manettes suit). Celui d'Eden n'est plus jamais écrit. Clés, firmware et NAND restent partagés.
- **La fenêtre « Lichii has a new look »** du premier lancement ne se fermait qu'au clavier : elle est désactivée dans ce dossier (`[UI] show_whats_new=false`, l'équivalent de « Don't show again »).
- **Revenir à Eden pour un jeu** échouait avec l'Eden d'EmuDeck (« L'AppImage Eden installée ne correspond pas au manifeste ROMDeck ») : l'Eden épinglé de ROMDeck n'est plus préparé que si son fichier est présent ; sinon l'Eden détecté est utilisé tel quel.
- Après « Préparer » un émulateur, le focus va sur « Confirmer l'installation ».
- Non vérifié sur la console de test à la publication : la fenêtre « new look » et la copie des réglages.

## 0.10.0-alpha.417 — retouches vues sur la console de test (30 novembre 2026)
Retour de GameDeck sur alpha.415 : la carte Kyty (ligne mémoire vidéo, actualisation à la manette) et les jaquettes boîtier (7 jeux sur 7) sont vérifiées sur la console de test. Trois détails :
- L'heure de « État de Kyty relu à … » suit la langue de l'interface (« 10:02:56 » en français, au lieu de « 10:02:56 AM »).
- « 0 jeu(x) » devient « 0 jeu », « 2 jeux ».
- Les empreintes des jaquettes des raccourcis que Steam n'a plus sont oubliées à la fin de la repose en arrière-plan (sur la console de test : 22 jeux retirés sur 29). Rien n'est oublié tant que Steam ne connaît aucun des raccourcis listés, pour ne pas vider la table au démarrage.

## 0.10.0-alpha.416 — Lichii BC-250, émulateur Switch proposé sur la console de test (30 novembre 2026)
Demande (29 novembre), relayée par GameDeck : proposer et installer les émulateurs faits pour la BC-250 quand ROMDeck la détecte.
- **Lichii BC-250** (lethevimlet, GPL-3.0), version épinglée `v21` : archive de 156 Mo, empreinte SHA-256 `364eb973…ba2ff` vérifiée avant tout dépliage.
  - Proposé dans Systèmes › Nintendo Switch › « Préparer l'installation automatique », **seulement sur la puce BC-250**. Eden reste l'émulateur par défaut ; Lichii est un choix de plus.
  - Installé sans droits administrateur dans `~/Applications/LichiiBC250.AppDir` : seuls le programme, ses bibliothèques et sa licence sont dépliés, avec refus de toute l'archive au moindre chemin ou lien qui sortirait du dossier.
  - Rien de son installateur d'origine n'est exécuté : ni conteneur, ni raccourcis qui ferment Steam, ni réglages du système (CMOS, swap, zram, noyau, fréquences).
  - Lichii partage les dossiers d'Eden (`~/.config/eden`, `~/.local/share/eden`, constaté en le lançant) : les clés, le firmware et les réglages d'Eden lui servent tels quels, et ROMDeck les vérifie de la même façon. Après l'installation, les clés déjà importées pour Ryubing sont reprises, sans rien écraser.
- **Dépôt pacman `bc250-emulators`** (MastaG) : non signé et réservé à l'administrateur ; ROMDeck ne l'ajoute pas.
- **Limites** : la préparation des manettes et les salons réseau propres à Eden ne sont pas encore proposés pour Lichii (il lit toutefois la configuration d'Eden). Sur machine de test, Intel, x86_64 : bibliothèques résolues et démarrage de 15 s sans plantage. **Aucun jeu lancé ; non essayé sur la console de test.**

## 0.10.0-alpha.415 — Kyty et jaquettes : retours de la console de test (30 novembre 2026)
Retour de GameDeck sur la console de test avec alpha.414 (29 novembre).
- **« Confirmer » échouait avec `CERTIFICATE_VERIFY_FAILED`** : le téléchargement de vérification du plugin Kyty n'utilisait pas le magasin de certificats du système, contrairement au reste de ROMDeck depuis alpha.231. Il l'utilise maintenant. La vérification des certificats reste entière.
- **Focus manette** : à l'ouverture de l'aperçu Kyty, le focus va sur « Confirmer » (il se perdait avec le bouton qui disparaît) ; « Annuler » le rend à « Installer Kyty PS5… ».
- **« Actualiser l'état de Kyty »** dit maintenant qu'il a relu l'état, et à quelle heure. Une lecture en échec affiche son erreur au lieu de faire disparaître la carte.
- **Jaquettes au format boîtier** : elles n'étaient refaites que pour les 24 jeux affichés de l'onglet Bibliothèque, 4 par visite. Après le chargement du plugin, ROMDeck les repose maintenant en arrière-plan sur toute la bibliothèque, 4 jeux à la fois, en attendant la fin d'une partie en cours. Une image posée par un autre outil n'est toujours pas remplacée.
- **Dossier des jeux PS5** : le dossier par défaut de Kyty, `~/Games`, est aussi celui où GameDeck installe les jeux PC. L'aperçu le dit, et la carte conseille `~/Games/PS5` tant que Kyty utilise `~/Games`.
- **Mémoire vidéo** : sur la puce PS5, la carte dit combien le BIOS réserve de mémoire vidéo et combien de GTT reste pour Kyty, quand c'est moins que les 14 Gio voulus. Seul le réglage du BIOS, devant la console, l'augmente (console de test : 4096 Mio réservés, 11 673 Mio de GTT).
- Collections Steam par console : toujours désactivées par défaut, et plus proposées (réponse de l'auteur, 29 novembre).
- **Non vérifié sur la console de test** à la publication : l'installation de Kyty et la repose des jaquettes y restent à constater.

## 0.10.0-alpha.414 — Kyty PS5, au choix du joueur (29 novembre 2026)
Demande : « je veux que romdeck puisse laisse le choix d'installer l'émulateur kyty son plugin etc ».
- **Où** : onglet Systèmes, carte « PlayStation 5 · Kyty PS5-Native ». Elle montre où en est la console, sans rien écrire : puce PS5 (BC-250) détectée ou non, plugin Kyty installé, émulateur installé, réglages du noyau appliqués, dossier des jeux et nombre de jeux.
- **« Installer Kyty PS5… »** ouvre d'abord un aperçu de ce que fera le plugin, tel qu'on le lit dans son code :
  - c'est un plugin tiers, de superkeka, sous licence GPL-2.0 ;
  - il fonctionne avec les droits root ;
  - il télécharge l'émulateur (environ 43 Mo) ;
  - il règle le noyau, puis redémarre la console, à votre demande ;
  - **par défaut, il télécharge aussi les animations de démarrage de la PS5 depuis un site de fans** ;
  - il crée les raccourcis Steam de vos jeux PS5.
  - ROMDeck ne fournit aucun jeu PS5.
- **Installation**, après votre confirmation :
  - ROMDeck télécharge la version épinglée `KytyPS5-Native-2026-11-28-b4520f4` et vérifie son empreinte SHA-256 ;
  - puis il demande à Decky de l'installer. Decky affiche sa propre confirmation et vérifie de nouveau l'empreinte.
- **Ensuite**, tout se fait dans le plugin Kyty : « Ouvrir Kyty PS5 », et la carte indique l'étape suivante (émulateur, noyau, jeux).
- ROMDeck n'exécute rien de Kyty, n'écrit aucun fichier système et ne demande jamais root.
- **Non vérifié sur une console** : l'installation n'a pas encore été faite sur la console de test. Vérifié : l'empreinte de la version épinglée, téléchargée depuis GitHub, et l'appel d'installation de Decky 3.3.1, lu sur la machine de test.

## 0.10.0-alpha.413 — jaquettes au format boîtier de console dans Steam (29 novembre 2026)
Demande, relayée par GameDeck : « Je veux qu'il y ait les jaquettes de consoles visible (genre switch, etc sur les jeux consoles) ». Sur la console de test (alpha.411), trois défauts :
- la jaquette DS faisait 528 × 476, rognée dans la vignette verticale de Steam ;
- la jaquette N64 ne montrait rien de la console ;
- le fond de la page du jeu (940 × 529) était étiré en plein écran, donc flou.

Changements :
- **Jaquette** : 600 × 900, avec en haut un bandeau aux couleurs de la console et son nom. Dessous, l'image entière, sans rognage, sur un fond flouté tiré d'elle-même. Aucun logo de marque n'est dessiné : seulement le nom de la console, en texte.
- **Fond de la page du jeu** : 1920 × 620, l'image nette au centre et une copie floutée sur toute la largeur.
- **Logo et image large** : tels que GameSourceHub les fournit. ROMDeck n'en fabrique pas.
- Les jeux déjà dans Steam reçoivent la nouvelle jaquette au fil des visites de la Bibliothèque ROMDeck, 4 jeux par visite. Une image posée par un autre outil (SteamGridDB, thème) n'est jamais remplacée.
- **Option** « Jaquettes au format boîtier de console » (Réglages › Intégration Steam), activée par défaut. Désactivée, ROMDeck remet les images d'origine.
- **Vérifié** : le rendu a été fait dans le moteur de Steam de la machine de test, sur les vraies images de GameSourceHub (Nintendo DS, Nintendo 64, PSP et le fond de GoldenEye 007). La pose dans la bibliothèque Steam n'a pas encore été observée à l'écran.

## 0.10.0-alpha.412 — fiche Steam : vos amis DeckLink sur ce jeu (29 novembre 2026)
- L'onglet « Activité » de la fiche Steam d'un jeu ROMDeck liste les amis DeckLink qui y jouent en ce moment, et dit si leur partie peut être rejointe depuis DeckLink. C'est une case de la feuille de route du 28 novembre.
- Un ami est retenu s'il joue au même fichier (même empreinte), ou au même titre sur la même console. Un jeu PC du même nom n'est jamais pris pour ce jeu.
- Il faut DeckLink 0.7.25 ou plus récent ; sans lui, rien ne change.

## 0.10.0-alpha.411 — audit de code du 28 novembre : rien sous un jeu (28 novembre 2026)
- Suggestion de l'audit de code demandé par l'auteur, retenue. La fiche Steam d'un jeu reste ouverte derrière le jeu lancé depuis elle. Le repérage des onglets Steam (Activité, Contenu perso…) relisait les boutons de la page jusqu'à toutes les 300 ms, aussi pendant la partie. Il ne fait plus rien tant qu'un jeu tourne et que Steam n'est pas au premier plan ; il reprend quand Steam revient devant.
- Suggestions non retenues pour l'instant :
  -, ne plus résoudre le chemin des processus. Le gain est faible, et la détection d'un émulateur lancé par un lien symbolique d'un autre nom serait fausse ;
  -, seconde connexion SQLite, et, découpage de `service.py` : chantiers de structure, à traiter à part.

## 0.10.0-alpha.410 — fiche Steam : prérequis lisibles et justes (28 novembre 2026)
Relevé de la console de test par GameDeck, sur Mario Kart 8 Deluxe, Steam en français :
- **Prérequis** : « Contenu perso › Prérequis » affichait des codes internes (« Manquant : bios_runtime_keys_present, switch_runtime_firmware_present ») pour un jeu qui fonctionne. Ces deux éléments étaient présents, mais non certifiés par GameSourceHub. La fiche lit maintenant les contrôles de préparation et affiche chaque prérequis par son nom (« BIOS / firmware », « Firmware Switch »…), avec son état : prêt, présent (compatibilité non certifiée), manquant ou non requis.
- **Description en anglais** : GameSourceHub ne fournit qu'une description, sans variante par langue. Demande ouverte.
- **Source et empreinte** : elles n'apparaissent que si elles sont connues pour le fichier. Pour ce jeu, elles ne le sont pas.

## 0.10.0-alpha.409 — fiche Steam rangée dans les onglets de Steam (28 novembre 2026)
Demande, relayée par GameDeck : « c'est pas dans activité, contenu perso, communauté, informations sur le jeu, faut que ça soit rangé dedans aussi ».
- **Au-dessus des onglets**, à côté de « Jouer » : les actions seulement (Jouer en réseau, Configurer les manettes, Gérer dans ROMDeck), l'avertissement manettes et le message réseau.
- **Dans les onglets de Steam**, sous l'onglet ouvert, comme GameDeck :
  - **Activité** : dernière partie, parties lancées, joueurs sur cette console, profil de manettes ;
  - **Contenu perso** : sauvegardes (dossier associé, copies et date de la dernière), profil de manettes, prérequis (BIOS, firmware) prêts ou manquants ;
  - **Communauté** : jeu à plusieurs et en réseau, et comment vos amis rejoignent par DeckLink ;
  - **Informations sur le jeu** : description, console, émulateur et cœur, version, taille, source, nom du fichier, empreinte.
- Onglets reconnus par leur libellé (français et anglais), comme GameDeck. Le contenu suit l'onglet ouvert et ne touche jamais au contenu de Steam.
- **À la manette** : Bas depuis l'onglet ouvert entre dans les blocs ROMDeck ; Haut depuis le premier bloc, ou B depuis n'importe lequel, rend la main à l'onglet.
- **Navigation au-dessus des onglets** : les éléments que Steam marque non sélectionnables, comme « STEAM CLOUD: UP TO DATE », ne comptent plus comme la rangée sous le bloc. Le même défaut avait été trouvé et corrigé dans SplitDeck.

## 0.10.0-alpha.408 — Passe autonome du suivi des 67 demandes : échantillons réels, arrêt exact de RPCS3, menu étroit (27 novembre 2026)
- **Échantillons réels de GameSourceHub (lignes 424 et 484) :** un jeu de réponses réelles, daté et versionné, est rejoué par les tests. Il vient de GSH 0.1.384, révision `f5031a80…` : découverte, facettes, recherche, fiche, releases, préparation de Thwaite NES et fichiers système GBA. Toute adresse y est remplacée par `provider.invalid`, sans jeton ni adresse IP. Le client ROMDeck relit tout le parcours à partir de ces seules réponses.
- **Arrêt exact de RPCS3 (ligne 968) :** quand ROMDeck arrête son service de lancement, l'émulateur Flatpak survit dans sa propre unité ; c'est observé de nouveau sur la machine de test. Une nouvelle fonction arrête, de façon bornée, les seules instances d'une application Flatpak donnée. Prouvé sur la machine de test : RPCS3 arrêté en moins de 10 s, l'autre application Flatpak en cours intacte. Elle sera branchée sur l'import PS3 quand GameSourceHub en publiera le contrat.
- **Menu sous 850 px de large (ligne 1096) :** vérifié en natif sur la machine de test, avec l'échelle de l'interface Steam à 1,6 (fenêtre de 800 px). Le menu passe en rangée, ses 6 entrées et le contenu restent atteignables à la manette.
- **Jeux vérifiés à la manette sur la machine de test :**
  - Dreamcast (Armada) ;
  - ScummVM (Beneath a Steel Sky) ;
  - 3DS (Mario Party Star Rush, après « Configurer les manettes » depuis la fiche Steam) ;
  - PC Engine CD avec le BIOS importé par le joueur (1552 Tenka Tairan).
- **Demandes à GameSourceHub :** manifeste de fichier système signé, release libre déclarant un fichier système requis (-98), date d'ajout pour le rayon « Nouveautés » (-99).

## 0.10.0-alpha.407 — Gopher64 voit enfin la manette virtuelle de Steam pendant la préparation (27 novembre 2026)
- **Relevé console de test (GameDeck, alpha.406) :** l'affectation refaite visait encore `event11`, alors que la manette virtuelle de Steam (`event12`, 28de:11ff) existait. SDL cache les manettes virtuelles de Steam à tout programme que Steam n'a pas lancé. Steam lève ce masque pour ses jeux, mais pas pour les appels de préparation de ROMDeck. Gopher64 ne listait donc que la manette source. C'est le défaut déjà corrigé pour Eden le 22/11. Les appels de préparation Gopher64 portent maintenant `SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD=1`, dans la sandbox Flatpak comme en natif.
- La préparation renvoie et journalise la liste brute de Gopher64 et le choix fait (« gopher64 controllers: listed …, gamepads …, chosen … »), pour la vérifier sur la console.

## 0.10.0-alpha.406 — Gopher64 reçoit la manette que Steam donne au jeu (27 novembre 2026)
- **Relevé console de test (GameDeck, alpha.404, GoldenEye 007) :** la Pico était bien écartée, mais la préparation retenait `event11`, la manette source. Sous Steam Input, Steam garde cette manette pour lui et donne au jeu sa manette virtuelle, « Microsoft X-Box 360 pad 0 » (`28de:11ff`, Steam Virtual Gamepad). Start et A restaient sans effet. ROMDeck retient maintenant en priorité les manettes virtuelles de Steam, dans l'ordre des joueurs (« pad 0 », « pad 1 »…). Il ne prend une manette source que si aucune manette Steam n'existe, comme sur la machine de test, où la manette source répond.
- Un profil Gopher64 resté sur la manette source alors qu'une manette Steam existe est signalé sur la fiche Steam (« gopher64 n'utilise pas la manette que Steam donne au jeu »). Il est refait au prochain « Enregistrer ce profil manettes ».

## 0.10.0-alpha.405 — Fenêtre « Configurer les joueurs » : Bas descend dans la colonne de gauche (27 novembre 2026)
- **Relevé console de test (GameDeck, alpha.403) :** dans la fenêtre ouverte par « Configurer les manettes », Bas depuis « Profil ROMDeck isolé » partait à droite, sur « Conserver la configuration actuelle ». Cette carte est dessinée quelques pixels plus bas sur la même rangée. Ensuite, Bas menait à « Retour au jeu » : « Enregistrer puis lancer » et « Enregistrer ce profil manettes » ne s'atteignaient qu'avec Gauche. Un élément presque au même niveau compte maintenant comme la même rangée, jamais comme celle du dessous. Bas depuis « Profil ROMDeck isolé » mène à « Enregistrer puis lancer ». Reproduit dans le banc de navigation avec les positions relevées.

## 0.10.0-alpha.404 — Un profil Gopher64 mal affecté est refait ; Bas sous les onglets ne remonte plus au bloc ROMDeck (27 novembre 2026)
- **Gopher64, profil déjà enregistré (console de test, alpha.402) :** le profil de GoldenEye fait avant alpha.403 gardait la carte Pico (`event3`) pour le joueur 1. « Enregistrer ce profil manettes » répondait « déjà enregistré » sans rien refaire, et la fiche Steam annonçait « profil ROMDeck · 1 joueur(s) ». Un profil Gopher64 dont l'appareil n'est plus branché, ou n'est pas une manette, est maintenant signalé sur la fiche Steam (« La manette associée à gopher64 n'est plus branchée ou n'est pas une manette »), puis refait à l'enregistrement suivant.
- **Fiche Steam :** sur un onglet sans contenu (Activité vide sur la machine de test), Bas faisait remonter le focus dans le bloc ROMDeck, et la page allait et venait. Pour Steam, le bloc vient après les onglets ; un Bas appuyé sous le bloc n'y entre plus. Vérifié sur la machine de test : Bas reste sur l'onglet, Haut revient au bloc puis à Jouer, et le contenu des autres onglets reste atteignable.

## 0.10.0-alpha.403 — Gopher64 ne prend plus la carte Pico pour une manette ; bloc Steam entièrement visible (27 novembre 2026)
- **Gopher64 (console de test, GoldenEye 007, relevé de vérification d'alpha.401) :** la préparation affectait le premier appareil listé par Gopher64. Sur la console de test, c'est la carte « Arduino RaspberryPi Pico » (`event3`), qui n'est pas une manette : Start et A restaient sans effet. ROMDeck vérifie maintenant chaque appareil que Gopher64 propose. Il n'en garde que les vraies manettes (bouton A présent dans les capacités du périphérique) et écarte la carte Pico, comme le fait déjà le lanceur. Vérifié sur la machine de test avec Gopher64 : le pad est retenu, en 0,7 s ; le retour arrière rend le fichier à l'identique.
- **Fiche Steam sur un écran de 844 px de haut (console de test) :** avec le focus sur les actions, Steam ne faisait défiler que jusqu'à elles. La grille d'informations et la description restaient sous l'écran, jamais vues. Quand le focus entre dans le bloc ROMDeck, le bloc s'affiche maintenant en entier, avec une marge pour la barre de légende de Steam. Vérifié sur la machine de test en revenant des onglets.
- La date de dernière partie suit la langue : « 27/11/2026 », et non plus « 11/27/2026 ».

## 0.10.0-alpha.402 — Manettes configurables depuis la fiche Steam, navigation complète du bloc ROMDeck (27 novembre 2026)
- **Demande :** pouvoir configurer les manettes aussi en lançant depuis la fiche Steam, pas seulement depuis ROMDeck.
  - Le bloc ROMDeck de la fiche Steam propose « Configurer les manettes » pour les émulateurs dont ROMDeck sait écrire le profil.
  - Il affiche en clair quand la manette ne répondra pas, par exemple « gopher64 n'associe aucune manette au joueur 1 », ou une manette Gopher64 qui n'est plus branchée au même endroit.
  - Le bouton ouvre directement la fenêtre de configuration ROMDeck de ce jeu. « Enregistrer ce profil manettes » ou « Retour au jeu » ramène aussitôt sur la fiche Steam.
  - Le bloc indique ensuite « Manettes : profil ROMDeck · 1 joueur(s) », et le Jouer de Steam suffit.
  - La note du lanceur renvoie aussi vers la fiche Steam.
  - Vérifié sur la machine de test, avec GoldenEye 007 sous Gopher64 sans fichier de configuration : avertissement, configuration et retour, puis Jouer de Steam. Start passe l'intro et mène au choix de mission.
- **Navigation manette de la fiche, revue en entier sur la machine de test :**
  - Jouer ↓ actions ↓ onglets et retour ; gauche et droite sur toutes les actions, y compris la rangée « Héberger / Rejoindre un ami / Configurer les manettes / Gérer » ; B revient à la bibliothèque.
  - Depuis les icônes manette et réglages de Steam, à droite, Bas arrive sur l'action la plus proche, et non plus sur la première.
  - Bas depuis le bloc arrive sur l'onglet ouvert, et non plus sur l'onglet le plus proche, qui changeait l'onglet affiché.
  - La fiche d'un jeu hors ROMDeck n'est pas touchée.

## 0.10.0-alpha.401 — Fiches Steam des jeux ROMDeck lisibles et jouables à la manette ; manette sous Gopher64 (27 novembre 2026)
- **Demande :** « les fiches ROMDeck aussi bien intégrées que les fiches GameDeck ; les infos sont à peine visibles au-dessus du bouton Jouer ». Le bloc ROMDeck de la fiche Steam passe maintenant **sous** la rangée Jouer, comme celui de GameDeck. Les actions viennent en premier (« Jouer en réseau », « Gérer dans ROMDeck »). Les informations suivent en grille lisible : console, émulateur et cœur, version, source, taille, joueurs, jeu en réseau, dernière partie. Les valeurs s'affichent en entier, sur plusieurs lignes au besoin, sans points de suspension. La description suit en entier, jusqu'à six lignes. L'ancienne mention « Haut pour venir à ces boutons » n'a plus lieu d'être.
- **Manette :** Jouer ↓ actions ROMDeck ↓ onglets Steam (Activité…), et le même chemin en remontant. Gauche et droite passent d'une action à l'autre. Avant, Bas depuis Jouer sautait le bloc. Vérifié au pad virtuel sur la machine de test (Bubble Bobble), y compris « Jouer en réseau » → « Héberger » / « Rejoindre un ami ».
- **Avec GameDeck installé :** GameDeck place lui aussi son emplacement juste après la rangée Jouer. Les deux se repoussaient à chaque changement, et un bouton ROMDeck perdait le focus aussitôt. Le bloc ROMDeck reste maintenant derrière l'emplacement d'un autre plugin et ne bouge plus quand il a le focus.
- La description n'est plus coupée au milieu d'un mot (« which flies out horiz »). Elle est donnée jusqu'à 1 400 caractères, coupée après le dernier mot entier avec « … » au-delà.
- **Gopher64 jamais ouvert (console de test, GoldenEye 007) :** la fiche annonçait « Prêt à jouer », mais Start, A et le stick étaient ignorés. Gopher64 n'ouvre une manette que si sa configuration l'affecte au port 1, et ce Gopher64 n'avait encore aucun fichier de configuration. ROMDeck signale maintenant ce cas (« gopher64 n'associe aucune manette au joueur 1 »). « Jouer » (profil ROMDeck) fait d'abord créer à Gopher64 son fichier par défaut, avec sa propre commande, puis y affecte la manette. Le retour arrière rend ce fichier par défaut, sans rien supprimer. Vérifié sur la machine de test avec Gopher64 1.2.1 sans fichier de configuration : le pad est affecté, puis Start passe l'intro de GoldenEye et mène au choix de mission.

## 0.10.0-alpha.400 — La fiche dit comment ouvrir le menu de PPSSPP (27 novembre 2026)
- La fiche d'un jeu PSP indique maintenant « Select + R3 ouvre le menu de PPSSPP en jeu (sauvegardes d'état, réglages, quitter) », comme elle le dit pour RetroArch avec Select + Start. C'est la combinaison propre à PPSSPP, que le profil manettes de ROMDeck conserve. Vérifié sur la machine de test : Select + R3 ouvre le menu pendant Street Fighter Alpha 3 MAX. Sur la console de test, rien ne l'indiquait, et le menu n'avait été ouvert qu'avec la touche Échap.

## 0.10.0-alpha.399 — PSP à deux : chaque console a sa propre adresse ad hoc (27 novembre 2026)
- Essais de Street Fighter Alpha 3 MAX entre deux consoles de test (trois essais, dans les deux sens). Chaque console voyait le salon de l'autre, mais un défi n'arrivait jamais : « No response from other player », et la ligne disparaissait de la liste. La cause : les deux PPSSPP portaient la même `MacAddress` (`ec:fd:62:d4:ec:73`), et le jeu reconnaît son adversaire à cette adresse. Pour la durée d'une partie en réseau, ROMDeck donne maintenant à chaque console sa propre adresse. Elle est tirée de l'identifiant de la machine, stable, et marquée comme adresse locale. L'adresse du joueur revient quand PPSSPP s'arrête, comme les autres réglages ad hoc.

## 0.10.0-alpha.398 — Focus de « Configurer les joueurs », noms des gâchettes comme dans Steam (27 novembre 2026)
- **Fenêtre « Configurer les joueurs » (console de test, Mario Kart 8).** En remontant depuis « Retour au jeu », le focus sautait « Enregistrer ce profil manettes » et « Enregistrer puis lancer » pour aller jusqu'à « Profil ROMDeck isolé ». Une rangée plus proche l'emporte maintenant sur un bouton plus loin dans la même colonne. Reproduit dans le banc de navigation avec les positions relevées sur la console de test.
- **Cohérence avec Steam, GameDeck et DeckLink :**
  - les gâchettes s'appellent `L1/R1` et `L2/R2` dans la légende du haut et dans le test de manette (avant : `LB/RB` et `LT/RT`) ;
  - l'écran s'appelle « Paramètres » dans la notification de mise à jour et dans « Paramètres avancés ». « Réglages » ne désigne plus que des réglages précis, ou le menu de RetroArch qui porte ce nom.

## 0.10.0-alpha.397 — Acquisition sans bouton trompeur, vouvoiement partout (27 novembre 2026)
- **Fiche Découvrir.** Quand l'acquisition autorisée par GameSourceHub prend le relais (aperçu, puis confirmation explicite), le bouton « Autoriser le domaine … » du téléchargement certifié direct ne s'affiche plus. Sur la console de test, il faisait croire qu'une nouvelle autorisation était nécessaire avant d'installer. Le téléchargement certifié direct garde ce bouton.
- **Cohérence entre les plugins.** ROMDeck vouvoie maintenant partout, comme DeckLink 0.7.17. Une trentaine de messages tutoyaient encore (« ton ami », « tes amis la rejoignent », « Lance-le depuis sa page Steam »…). Les traductions anglaises sont inchangées.

## 0.10.0-alpha.396 — « Jouer » à côté du raccourci EmuDeck du joueur, moins de travail pendant les jeux (27 novembre 2026)
- **« Jouer » quand vous avez déjà votre propre raccourci d'émulateur du même nom.** C'est le cas du raccourci EmuDeck « Mario Kart 8 Deluxe », qui lance Eden. ROMDeck crée maintenant son raccourci à côté, nommé avec la console (« Mario Kart 8 Deluxe (Nintendo Switch) »), puis lance le jeu. Avant, « Enregistrer puis lancer » s'arrêtait sur un refus. Le raccourci du joueur n'est jamais modifié. C'était déjà le comportement après une acquisition.
- **Pendant un jeu, sans tâche en cours**, ROMDeck ne lit plus les tâches et l'avis de lancement qu'une fois par minute, au lieu de toutes les 20 s. Les notifications attendent de toute façon la fin du jeu. Une acquisition en cours garde son rythme de 3 s.

## 0.10.0-alpha.395 — Accueil : bandeau « À la une », « Reprendre » sans fichiers masqués (26 novembre 2026)
- **Accueil, bandeau « À la une pour vous ».** La première suggestion s'affiche en grand, avec l'image large du jeu fournie par le catalogue, sa console et le début de sa description. A ouvre sa fiche. Le bandeau n'apparaît que si le catalogue fournit l'image.
- **Accueil, « Reprendre » et « Récemment ajoutés ».** Ces rangées écartent maintenant ce que la bibliothèque masque : mises à jour et DLC Switch, disques couverts par leur playlist. Sur la console de test, « Reprendre » affichait « Mario Kart 8 Deluxe [US] », un fichier absent de la grille.
- **Fiche d'un jeu.** La ligne RetroAchievements a sa propre ligne. Elle suivait la ligne du profil manettes sans séparation.
- **Mesures sur la machine de test, sans changement nécessaire :**
  - bibliothèque : première carte utilisable en 105 ms après rechargement, 54 ms à chaud ;
  - jaquettes : servies par le cache (en-têtes de cache, ETag, réponse 304) ;
  - défilement : aucune requête ni modification de la page.

## 0.10.0-alpha.394 — Accueil : suggestions et bon compte ; RetroAchievements sur la fiche (26 novembre 2026)
D'après le bilan de la feuille de route :
- **Accueil, nouvelle rangée « À découvrir sur *console* ».** Elle propose quatre jeux du catalogue pour la console que vous lancez le plus, d'après les lancements enregistrés par ROMDeck, en écartant ceux que vous avez déjà. Le catalogue n'est lu qu'une fois par console et par révision. La rangée n'apparaît pas sans catalogue configuré ni jeu déjà lancé.
- **Accueil, compteur.** Il affiche « Jeux locaux » et compte les jeux comme la bibliothèque. Avant, il comptait aussi les fichiers qu'elle masque (mises à jour, disques d'une playlist). C'est le même écart que celui corrigé dans le menu d'accès rapide en alpha.390.
- **Fiche d'un jeu RetroArch, état de RetroAchievements :** activés, activés sans compte, ou désactivés, avec le mode hardcore et l'endroit où les activer dans RetroArch. ROMDeck lit seulement l'état dans la configuration de RetroArch. Il ne lit ni le nom, ni le mot de passe, ni le jeton, et n'écrit rien dans `retroarch.cfg`.

## 0.10.0-alpha.393 — Sauvegardes EmuDeck : les dossiers liés sont enfin sauvegardés (26 novembre 2026)
D'après un essai sur la console de test :
- Avec EmuDeck, `saves/retroarch/saves` et `saves/retroarch/states` sont des liens vers les dossiers de RetroArch (`~/.var/app/org.libretro.RetroArch/…`). ROMDeck ne les suivait pas : la sauvegarde d'un jeu RetroArch donnait un instantané vide, présenté comme une sauvegarde. Les dossiers liés sont maintenant suivis quand ils mènent dans vos dossiers de sauvegardes ou dans les données d'un émulateur Flatpak (`~/.var/app`), jamais ailleurs dans votre dossier personnel. Une boucle de liens ne bloque rien. La restauration écrit à travers les mêmes liens.
- Un dossier sans aucun fichier ne donne plus d'instantané. ROMDeck répond « Ce dossier ne contient aucun fichier de sauvegarde : aucun instantané n'a été créé ».

## 0.10.0-alpha.392 — Restauration de sauvegarde tout ou rien, focus de la fiche (26 novembre 2026)
D'après la revue et les essais indépendants du 25/11 :
- **Restauration d'une sauvegarde.** Une erreur disque au deuxième fichier laissait un mélange : un fichier restauré, l'autre dans sa version récente. Désormais, chaque fichier actuel est gardé de côté avant d'être remplacé, par un lien ou une copie quand le disque n'accepte pas les liens (exFAT). Si un remplacement échoue, les fichiers déjà remplacés reprennent leur contenu d'avant, et un fichier que la sauvegarde avait ajouté est retiré. Le message dit « Restauration annulée, rien n'a changé », avec le nom de la copie faite avant la restauration. Si ce retour arrière échouait lui-même, le dossier qui contient les fichiers d'avant est conservé, jamais effacé.
- **Fiche d'un jeu.** La page place le focus pendant 1,4 s, le temps de s'afficher. Si vous reveniez dans la colonne latérale pendant ce délai, elle vous reprenait le focus. Une fois que le focus a atteint la fiche, tout déplacement de votre part est respecté. Un essai qui n'a pas encore abouti, parce que la page n'était pas dessinée, est toujours refait.

## 0.10.0-alpha.391 — Bibliothèque : plus de page vide, titre entier sur la carte choisie (26 novembre 2026)
D'après une passe de parcours en navigateur isolé (25/11) :
- Avec exactement 24 jeux, la bibliothèque disait « Page 1 / 2 », et « Suivant » menait à une page vide « Page 2 / 1 ». Le nombre de pages suit désormais le total compté pour les filtres en cours. L'estimation ne sert plus que pendant le comptage ou s'il échoue.
- Si vous retirez le dernier jeu de la dernière page, la bibliothèque revient à la page précédente au lieu de rester sur une page vide.
- La carte sélectionnée affiche son titre entier par-dessus sa jaquette quand il est trop long pour ses deux lignes. Dans Découvrir, elle affiche aussi ce qui distingue l'édition. La grille ne bouge pas.

## 0.10.0-alpha.390 — Test de manette en jeu : le focus reste (26 novembre 2026)
D'après l'essai sur la console de test en alpha.389 :
- Menu d'accès rapide, en jeu : pendant « Tester cette manette pendant 8 secondes », le focus reste sur le cadre du test, même quand on essaie la croix, puis revient sur le bouton à la fin. Avant, il disparaissait dès l'appui sur A et ne revenait qu'après un appui sur la croix.
- Le menu d'accès rapide compte les jeux comme la bibliothèque. Il disait « 5 jeux dans la bibliothèque » au-dessus d'une grille de 4, parce qu'il comptait aussi les fichiers que la bibliothèque masque (mise à jour Switch, disques d'une playlist).

## 0.10.0-alpha.389 — Déplacer un jeu vers un autre disque (26 novembre 2026)
- Fiche d'un jeu installé par ROMDeck, « Fichier, sauvegardes et désinstallation » › Emplacement › « Déplacer vers un autre dossier… » : choisir un autre dossier de jeux configuré (sur un autre disque par exemple), avec son espace libre, puis confirmer. Le déplacement est une tâche suivie dans Téléchargements, avec annulation : copie dans un dossier de transit caché, vérification de chaque fichier (taille et SHA-256), mise en place, mise à jour de la bibliothèque, et seulement alors retrait de l'original.
- Ce qui part avec le jeu : son dossier (jeu en dossier, CUE/BIN), ou le fichier et ses sauvegardes posées à côté (même nom), ou, pour un jeu sur plusieurs disques, tous ses disques et sa liste `.m3u`.
- Jamais d'écrasement : un fichier de même nom à la destination bloque le déplacement. L'espace manquant le bloque aussi. Une erreur, un disque retiré ou une annulation avant la fin laissent l'original en place, et la copie partielle est retirée. Un jeu importé (pas installé par ROMDeck) ne se déplace pas.
- Le raccourci Steam continue de fonctionner : il lance le jeu par son identifiant ROMDeck.
- Désinstallation : elle part du dossier où se trouve le jeu, s'il fait partie des dossiers configurés. Un jeu déplacé, ou installé avant un changement du dossier d'installation, reste désinstallable.
- Vérifié sur la machine de test avec un second disque (image ext4 montée) : 2020 Super Baseball déplacé depuis la fiche, puis lancé par son raccourci Steam depuis le nouveau disque ; Aconcagua (213 Mo) déplacé puis ramené ; une annulation pendant la copie laisse le jeu en place sans reste ; disque presque plein (100 Mo libres) : « Espace disque insuffisant ». Machine de test remise dans son état d'origine.

## 0.10.0-alpha.388 — Corrections de la revue de code du 25/11 (26 novembre 2026)
- Sauvegardes : une sauvegarde en cours d'écriture n'apparaît plus dans la liste de la fiche. Elle est écrite sous un nom provisoire caché, puis renommée une fois complète. Avant, la liste pouvait montrer une archive encore illisible.
- Raccourci Steam après une acquisition : un contrôle lancé juste avant le rechargement de ROMDeck ne crée plus le raccourci à la place du nouveau.
- Retrouver un jeu déplacé : la confirmation cherche avec une seule limite de temps pour tous les dossiers, comme l'aperçu. Avant, la limite repartait pour chacun des 32 dossiers possibles.
- Test des boutons : chaque manette garde ses propres appuis. Relâcher X sur une manette n'efface plus le X tenu sur l'autre. L'affichage ne se met à jour que lorsqu'il change, au lieu de 60 fois par seconde.

## 0.10.0-alpha.387 — Le test des boutons s'allume aussi sur la console de test (26 novembre 2026)
- Test des boutons (préparation des manettes et menu rapide pendant un jeu) : il affiche les appuis lus par l'API Gamepad du navigateur **ou** signalés par Steam. Sur la console de test, l'API Gamepad voit des manettes, dont une qui ne remonte jamais d'appui, et elle effaçait 60 fois par seconde ce que Steam venait de signaler. La sonde faite sur la console de test montrait pourtant les appuis de Steam (X : `(0, 2, true)`). Machine de test affiche toujours « X · RB ».

## 0.10.0-alpha.386 — Test des boutons sur d'autres versions de Steam, options avancées à la croix (25 novembre 2026)
Revue de la console de test sur alpha.385 :
- Test des boutons : ROMDeck lit aussi l'autre forme sous laquelle Steam transmet les appuis (liste d'événements). Sur la console de test, rien ne s'allumait encore ; machine de test affiche toujours les appuis.
- Options avancées de la préparation : « ▴ Masquer les options avancées » n'occupe plus toute la largeur. La croix vers le bas mène donc à « Tester les boutons », et non plus à « Tester la vibration ».
- « Arrêter le test » sélectionné est lisible : texte sombre sur fond clair, au lieu de vert sur vert.

## 0.10.0-alpha.385 — Précédent / Suivant à la croix, test des boutons qui répond (25 novembre 2026)
Signalé par l'auteur sur la console de test : « je peux pas descendre sur précédent / suivant », « glitchs de focus », « les tests ne fonctionnent pas ».
- Pagination : « Précédent » et « Suivant » forment une rangée. Depuis « Suivant », la croix à gauche va sur « Précédent » ; avant, elle sautait dans le menu de gauche.
- Grille de jeux : elle repart de zéro à chaque page ou console. En descendant depuis les consoles, la sélection arrive sur la carte du haut juste en dessous ; avant, Steam la remettait à la position de la page précédente (17e carte), et la page sautait.
- Test des boutons (préparation des manettes et menu rapide pendant un jeu) : il lit désormais les appuis que Steam signale. Dans la fenêtre de Steam, l'API Gamepad du navigateur ne voit aucune manette, et rien ne s'allumait. Les axes restent indiqués à 0 quand Steam ne les transmet pas.
- Vérifié sur la machine de test à la manette virtuelle : grille → « Suivant », « Précédent » ↔ « Suivant », entrée dans la grille par le haut ; test des boutons : « X · LB » tant qu'ils sont appuyés.

## 0.10.0-alpha.384 — Boutons entiers, jeux sous « Toutes consoles » (25 novembre 2026)
Signalé par l'auteur sur la console de test : « les boutons sont coupés, + je vois pas les jeux là ».
- Boutons : chaque bouton de ROMDeck était posé dans une case sombre de Steam, plus large ou plus étroite que lui (menu de gauche : boutons de 160 px dans des cases de 153 px). Dans la rangée des consoles, cette case de 76 px de haut coupait le haut et le bas de la puce sélectionnée. Les cases sont retirées : chaque bouton est dessiné seul, avec sa propre mise en avant.
- Découvrir : « Toutes consoles » sans titre affiche maintenant le catalogue entier, trié par titre, page par page, au lieu d'un message demandant de choisir une console. Les jeux des consoles non prises en charge sont écartés, comme pour la recherche. Une seule lettre tapée attend toujours un titre plus long ou une console.
- Vérifié sur la machine de test : plus de case autour des boutons, puce sélectionnée entière (52 px dans la rangée de 54 px), « Toutes consoles » affiche « !Clik! », « #1 Anagrams »… ; en défilant, la page passe proprement sous la barre de Steam.

## 0.10.0-alpha.383 — Synchronisation cloud d'EmuDeck signalée (25 novembre 2026)
- Quand la synchronisation cloud des sauvegardes d'EmuDeck est active, Paramètres › EmuDeck le dit. Elle ne se fait que pour les jeux lancés par EmuDeck (ES-DE, Steam ROM Manager), au début et à la fin de la partie. Les jeux lancés par ROMDeck sauvegardent dans les mêmes dossiers mais ne déclenchent ni l'envoi ni la récupération. ROMDeck lit seulement l'interrupteur `cloud_sync_status` de `settings.sh`, jamais le fournisseur ni le compte.
- ROMDeck ne passe pas par les lanceurs d'EmuDeck pour ses émulateurs natifs. Ces lanceurs peuvent installer un émulateur manquant, ouvrir une fenêtre bloquante (AutoMap de Ryujinx, Dolphin et Cemu) invisible en mode Jeu, ou démarrer RetroArch en hôte de partie en réseau. ROMDeck lance directement les émulateurs qu'EmuDeck a installés, avec leurs réglages. Les lanceurs ne servent qu'à Xenia et Model 2, programmes Windows qu'il faut lancer par Proton.
- Retour GameSourceHub retour au catalogue : le catalogue n'a pas de plateforme Sega Model 2 (ni Model 3) ; le lancement réel d'un jeu Model 2 reste à vérifier.

## 0.10.0-alpha.382 — Cadres d'EmuDeck au choix, retroarch.cfg toujours protégé (25 novembre 2026)
- Avec EmuDeck installé, le réglage d'image des jeux RetroArch dit « Image : réglages d'EmuDeck » au lieu de « RetroArch décide », et une ligne explique qu'il garde les cadres décoratifs et les formes par console d'EmuDeck. Par défaut, l'image reste la même sur toutes les consoles (4:3 pour les consoles de salon).
- Dans ce mode, ROMDeck interdit maintenant aussi à RetroArch de réécrire `retroarch.cfg` en se fermant. Avant, cette protection ne valait qu'avec l'image uniforme.
- Vérifié sur la machine de test avec EmuDeck 2.7.1 : 2020 Super Baseball, lancé par son raccourci Steam, s'affiche dans le cadre Super Nintendo d'EmuDeck ; `retroarch.cfg` a la même date et la même empreinte avant et après la partie.

## 0.10.0-alpha.381 — Xenia Canary et Model 2 Emulator d'EmuDeck (25 novembre 2026)
- Xenia Canary (Xbox 360) et Model 2 Emulator (Sega Model 2) installés par EmuDeck sont reconnus. Ce sont des programmes Windows qu'EmuDeck lance par Proton avec ses propres lanceurs (`Emulation/tools/launchers/xenia.sh` et `model-2-emulator.sh`). ROMDeck passe par ces mêmes lanceurs, avec l'argument que leur donnent Steam ROM Manager et ES-DE : le chemin du jeu sur le lecteur Z: pour Xenia, le nom du jeu pour Model 2. Un lanceur dont le programme a été retiré n'est pas proposé.
- Xenia installé par ROMDeck reste le premier choix ; celui d'EmuDeck s'ajoute comme autre copie, à choisir pour une console ou pour un jeu.
- Avant de lancer un jeu par un lanceur EmuDeck, ROMDeck vérifie que la version de Proton qu'il demande est installée (Proton Experimental par défaut, ou celle de son fichier `.config`). Sinon, le jeu ne démarre pas et la fiche dit quoi installer. Avant, le lanceur restait bloqué sur une fenêtre d'erreur que le mode Jeu n'affiche pas (machine de test).
- Nouvelle console Sega Model 2. Ses jeux (fichiers .zip au format MAME) vont dans `roms/model2/roms`, le dossier où Model 2 Emulator les cherche.

## 0.10.0-alpha.380 — Clés et firmware Switch pour le Ryujinx d'EmuDeck (25 novembre 2026)
- Quand la Switch est réglée sur le Ryujinx installé par EmuDeck (`~/Applications/publish/Ryujinx`), ROMDeck y installe les clés (`prod.keys`) et le firmware, dans `~/.config/Ryujinx`, le dossier que lit cette copie. EmuDeck y fait pointer son lien `~/Emulation/bios/ryujinx/keys`.
- Sans réglage pour la Switch, le Flatpak Ryubing reste prioritaire, comme avant. Le Ryujinx d'EmuDeck n'est pris que s'il est le seul installé. Un Ryujinx lancé en mode portable (dossier `portable` à côté du programme) n'est jamais visé.
- « Vérifier les BIOS locaux » regarde le dossier du Ryujinx choisi pour la Switch.
- Vérifié sur la machine de test avec EmuDeck 2.7.1 :
  - clés v22.5.0 et firmware 22.5.0 de GameSourceHub installés par le parcours normal dans `~/.config/Ryujinx` ;
  - Balatro (Switch) lancé depuis son raccourci Steam par le Ryujinx d'EmuDeck, jeu affiché ;
  - le réglage de la Switch a ensuite été remis sur Ryubing en Flatpak.

## 0.10.0-alpha.379 — Avec EmuDeck installé, BIOS et clés vont à l'émulateur de la console (25 novembre 2026)
- Constaté en installant un vrai EmuDeck (2.7.1) sur la machine de test : ses copies de PCSX2 et de Ryujinx passent devant les Flatpak avec lesquels la PS2 et la Switch se lancent. Les jeux se lançaient toujours avec l'émulateur choisi, mais :
  - « Vérifier les BIOS locaux » lisait le dossier BIOS du PCSX2 d'EmuDeck (`~/Emulation/bios`, vide) et annonçait le BIOS PS2 absent ;
  - un BIOS PS2 installé depuis GameSourceHub serait allé dans ce dossier, que le PCSX2 de la console ne lit pas ;
  - les clés Switch ne seraient plus allées dans Ryubing (Flatpak), seulement dans Eden.
- Le dossier BIOS de PCSX2 et l'émulateur Switch qui reçoit les clés et le firmware suivent maintenant l'émulateur choisi pour la console. Sans choix, l'ordre de détection habituel s'applique. Le Ryujinx d'EmuDeck n'a pas encore d'import de clés ; les clés vont alors à Ryubing ou Eden, comme avant.
- Vérifié sur la machine de test avec EmuDeck : PS2 « ✓ SCPH-70004…EUR · BIOS lu par PCSX2 dans son dossier », Switch « ✓ prod.keys · Installé pour Ryubing et Eden ».

## 0.10.0-alpha.378 — Ryujinx d'EmuDeck et mises à jour laissées à EmuDeck (25 novembre 2026)
- Demande : « si EmuDeck est installé, il faut que ROMDeck soit fonctionnel avec ».
- Ryujinx (Ryubing) installé par EmuDeck est trouvé dans `~/Applications/publish/Ryujinx`, le dossier où EmuDeck le décompresse. Avant, ROMDeck ne le voyait pas et proposait une seconde installation via Flathub. Un lien symbolique est ignoré.
- BigPEmu installé par EmuDeck dans `~/Applications/BigPEmu/BigPEmu` est trouvé par la règle des dossiers d'alpha.377 (test ajouté).
- Mise à jour d'un émulateur installé par EmuDeck : ROMDeck ne le touche pas et l'explique (« mettez-le à jour depuis EmuDeck (Gérer les émulateurs) ») au lieu de dire seulement que ce n'est pas un Flatpak.

## 0.10.0-alpha.377 — EmuDeck tel qu'installé sur la console de test (25 novembre 2026)
- Vita3K installé par EmuDeck est trouvé : EmuDeck le range dans un dossier, `~/Applications/Vita3K/Vita3K`, et non en AppImage. ROMDeck ne regarde dans un tel dossier que si son nom est exactement celui de l'émulateur, et n'y retient qu'un exécutable du même nom ; un lien symbolique est ignoré. Une AppImage ou un AppDir de Vita3K reste prioritaire.
- Paramètres › EmuDeck affiche la version d'EmuDeck (« Version EmuDeck : branche main, commit 52258a6 », ou le nom de la version quand elle est publiée). EmuDeck n'écrit aucun fichier de version : ROMDeck lit les fichiers git de `~/.config/EmuDeck/backend` sans lancer git, sans sortir de ce dossier, et sans lire autre chose que les lignes de chemins de `settings.sh`. Le diagnostic la reprend.
- Vérifié sur une copie de la disposition relevée sur la console de test le 25/11 (chemins `"$HOME"/Emulation`, AppImage d'Azahar, Cemu, DuckStation, Eden, PCSX2, RPCS3 et shadPS4, dossier Vita3K). Machine de test n'a pas d'EmuDeck : rien n'y change.

## 0.10.0-alpha.376 — Filtres de Découvrir et Accueil (25 novembre 2026)
- Découvrir et Bibliothèque :
  - le bouton « Filtres avancés » rejoint la barre du panneau au lieu d'occuper sa propre ligne sous les consoles : les premiers jeux remontent d'environ 80 pixels ;
  - les boutons « précédentes » et « suivantes » des consoles, régions, langues, sources et genres n'apparaissent que lorsqu'ils servent, au lieu de rester grisés (la manette Steam ne s'arrête jamais sur un bouton grisé).
- Découvrir :
  - le résumé du panneau nomme la console choisie (« PlayStation · 1 filtre actif ») ou indique « Aucun filtre » ;
  - la rangée des consoles s'ouvre sur la console choisie, même quand elle est loin dans l'ordre alphabétique ;
  - « Vérifier le Store » devient « Actualiser le catalogue ».
- Accueil :
  - la tuile « Au catalogue » comptait l'ancien catalogue importé (747) alors que Découvrir annonce 130 009 jeux : elle affiche désormais « Jeux à découvrir » avec le même chiffre que Découvrir ;
  - « Récemment ajoutés » dit quand le jeu a été ajouté (« ajouté il y a 19 h ») au lieu de « déjà lancé » ;
  - les boutons « Reprendre » et « Voir la fiche » sont discrets, comme ceux des grilles ;
  - la rangée « Parcourir ma bibliothèque / Découvrir / Voir les tâches », qui répétait le menu de gauche, est retirée.
- Vérifié à l'écran et à la manette virtuelle sur la machine de test.

## 0.10.0-alpha.375 — Passe visuelle des grilles et des fiches (25 novembre 2026)
- Jaquettes : une jaquette carrée ou large (DS, PlayStation, Nintendo 64) ne laisse plus de bandes noires. La même image, floutée, remplit le cadre derrière elle, sans recadrer la jaquette. Cela vaut pour les grilles et les deux fiches.
- Grilles : le bouton de chaque carte est discret et tient sur une ligne ; la jaquette et le titre passent devant. Dans la bibliothèque, la console est nommée en entier (« PlayStation », « Nintendo DS ») au lieu de son code.
- Bibliothèque : le sous-titre donne le nombre total de jeux, et non plus ceux de la page.
- Découvrir :
  - le nombre de jeux du catalogue a son séparateur de milliers (130 009) ;
  - les compteurs du catalogue ne s'affichent plus au-dessus d'une fiche.
- Fiche du magasin :
  - seules les informations fournies par la source s'affichent (développeur, éditeur, sortie, genres, modes, joueurs locaux), une ligne discrète sinon ;
  - une version sans taille connue n'affiche plus « téléchargement de — ».
- Fiche de la bibliothèque : « 23 lancements » au lieu de « 23 lancement(s) », et le nom de l'émulateur (« Dolphin ») au lieu de son identifiant.
- Vérifié à l'écran sur la machine de test.

## 0.10.0-alpha.374 — Bibliothèque rapide avec 100 000 jeux, vérification des BIOS juste (25 novembre 2026)
- « Tous les jeux » s'affiche sans trier toute la bibliothèque à chaque page. Avec 100 000 jeux, mesuré sur un ordinateur ARM plus lent que la console de test :
  - première page : 5 ms au lieu de 138 ms ;
  - 500 pages plus bas : 180 ms au lieu de 920 ms.
- Les recherches, les filtres (console, lettre, manquants, désinstallés, multijoueur) et « Récents » gardent leur vitesse d'avant. C'est là qu'un parcours dans l'ordre serait plus lent.
- Un index est créé à l'ouverture de la base. Aucune donnée ne change, et la version du schéma reste 22.
- Consoles › « Vérifier les BIOS locaux » lit aussi les fichiers que ROMDeck a posés chez l'émulateur. Avant, sur la machine de test, il affichait « ✕ prod.keys · absent » alors que les clés de GameSourceHub étaient installées. Il lit désormais :
  - pour la Switch, `prod.keys` et `title.keys` de Ryubing et d'Eden (« Installé pour Ryubing et Eden ») ;
  - pour la PS2, le BIOS du dossier lu par PCSX2, à la place d'un nom d'exemple ;
  - pour la PS3, le firmware installé dans RPCS3.
- La note de `prod.keys` dit que GameSourceHub fournit ces clés.
- Vérifié sur la machine de test : padtest (PS2) lancé par ROMDeck. PCSX2 trouve le BIOS (« BIOS Found: Europe v02.00 ») dans le dossier choisi par alpha.372, et le programme initialise la manette.

## 0.10.0-alpha.373 — Jonction lancée une seule fois, indication sur la fiche Steam (25 novembre 2026)
- Une jonction DeckLink ne relance pas le raccourci Steam d’un jeu déjà en cours, ni deux fois en 20 secondes. C’est une précaution : un RetroArch reparti seul hors réseau après la fermeture de l’hôte, vu une fois sur la console de test, ne s’est pas reproduit sur la machine de test.
- Fiche Steam d’un jeu ROMDeck : sous « Jouer en réseau » et « Gérer dans ROMDeck », l’indication « Depuis « Jouer » : Haut pour venir à ces boutons ». Ces boutons sont au-dessus de « Jouer », pas à sa droite comme ceux de Steam.
- Vérifié à deux consoles avec DeckLink : rejoindre par A sur la carte d’un ami (2 s) ; « Un joueur a rejoint ta partie » chez l’hôte ; RetroArch de l’invité refermé 7 s après la fermeture de l’hôte (C6).

## 0.10.0-alpha.372 — BIOS PS2 pour PCSX2 d’EmuDeck (25 novembre 2026)
- Le BIOS PS2 importé ou téléchargé va dans le dossier que lit le PCSX2 lancé par ROMDeck. Avant, il allait toujours dans le PCSX2 Flatpak.
- Le dossier est celui de `[Folders] Bios` dans `PCSX2.ini`. C'est par exemple `~/Emulation/bios` avec le PCSX2 d’EmuDeck (AppImage), y compris sur une carte SD.
- Le PCSX2 Flatpak n’est plus exigé. Un dossier hors du dossier personnel ou d’un disque amovible est refusé. Un BIOS déjà présent n’est jamais écrasé.
- Sur une carte SD sans liens physiques (exFAT), le fichier vérifié est déplacé en place.

## 0.10.0-alpha.371 — Réglages des émulateurs, troisième lot (25 novembre 2026)
- PCSX2 : correctifs grand écran 16:9 et moteur de rendu (automatique, Vulkan, OpenGL, logiciel).
- DuckStation : correctif grand écran, synchronisation verticale, moteur de rendu.
- PPSSPP : plein écran. Eden : mode de la console (salon ou portable).
- Les clés ont été relues dans les fichiers réels de la machine de test. Mêmes garanties : à la manette, aperçu, émulateur fermé, copie avant, « Rétablir ».

## 0.10.0-alpha.370 — Relevés de navigation de la console de test (25 novembre 2026)
- Fiche d'un jeu : « Désinstaller… » quitte la barre de jeu. Un appui vers le bas puis A après « Jouer » pouvait préparer une désinstallation. Les sections étant repliées, « Fichier, sauvegardes et désinstallation » reste à quelques appuis.
- Fiche d'un jeu : après le choix d'un cœur RetroArch, la sélection reste sur ce cœur au lieu de sauter ailleurs. Le cœur déjà choisi n'est plus grisé.
- La phrase sous les cœurs dit maintenant qu'en rejoignant un ami, ROMDeck refait seul la préparation des manettes.

## 0.10.0-alpha.369 — Passe de navigation à la manette (25 novembre 2026)
- Découvrir, sans console choisie : « Dernière console » et les consoles qui ont des jeux étaient sur une seule ligne qui sortait de l'écran (jusqu'à 2768 pixels pour 1280). Elles passent à la ligne, et la croix va d'une ligne à l'autre.
- Paramètres : « Retirer » un dossier de la liste demande un second appui (« Confirmer le retrait »).
- Passe complète à la manette, onglet par onglet, sur la machine de test : Accueil, Bibliothèque (A à droite mène au premier jeu), Systèmes, Téléchargements, Paramètres (parcourus jusqu'au dernier bouton) ; aucune impasse restante.

## 0.10.0-alpha.368 — Remontées de GameDeck : page console, « Jouer », bibliothèque, arrivée d'un ami (25 novembre 2026)
- Page d'une console (Systèmes) : les réglages de l'émulateur viennent en premier. La commande de lancement (exécutable et arguments) est repliée sous « Commande de lancement (avancé) ». « Effacer » un argument demande un second appui (« Confirmer l'effacement ») : un A de travers effaçait un argument de la commande.
- Fiche d'un jeu : le premier bouton s'appelle « Jouer » (et non plus « Configurer et jouer via Steam ») ; il demande toujours les joueurs quand c'est nécessaire. « Prérequis et diagnostic » est replié quand tout est prêt, et s'ouvre de lui-même quand il manque quelque chose.
- Bibliothèque : « État », « Raccourcis » et « Lettre » sont rangés sous « Filtres avancés » (avec le nombre de filtres actifs), comme dans Découvrir. Il ne reste que la recherche et les plateformes avant les jeux.
- Hôte d'une partie RetroArch : notification « Un joueur a rejoint ta partie » quand un ami arrive, comme l'invité est prévenu quand l'hôte ferme.
- Tailles : « environ 0.0 Gio » devient « 290 Kio » ou « 12 Mio » pour les petits jeux.
- Jaquette absente : la vignette montre la console et le titre, sans « Jaquette indisponible » en toutes lettres.
- Paramètres : une ligne dit que les consoles portables et l'arcade gardent la forme de leur cœur quand les consoles de salon sont en 4:3.

## 0.10.0-alpha.367 — Rejoindre avec le cœur de l'hôte, même avec des manettes préparées (25 novembre 2026)
- Rejoindre un ami qui joue avec un autre cœur RetroArch : quand les manettes du jeu étaient préparées pour le cœur actuel, ROMDeck refusait de changer de cœur (cas de la console de test). Pour une jonction, il défait maintenant cette préparation, prend le cœur de l'hôte, puis prépare de nouveau les mêmes joueurs dans le même ordre. DeckLink le dit en une ligne (« manettes préparées de nouveau pour 2 joueur(s) »). Si la nouvelle préparation échoue, l'ancien cœur et l'ancienne préparation sont remis, et la raison est donnée.
- Les réglages d'un émulateur dont la clé est absente du fichier montrent la valeur par défaut de l'émulateur, marquée « (par défaut) », au lieu de « Valeur de l'émulateur ».

## 0.10.0-alpha.366 — Réglages des émulateurs, deuxième lot : Flycast, melonDS, options de cœur RetroArch (25 novembre 2026)
- Flycast (Dreamcast, NAOMI, Atomiswave) : résolution interne (480p à 1920p), écran large 16:9, mise à l'échelle entière, images par seconde à l'écran. Les noms de réglages ont été relus dans Flycast installé.
- melonDS (DS) : disposition des écrans (naturelle, verticale, côte à côte, hybride), taille des écrans (égale, un écran en grand, un seul écran…), inversion des écrans, mise à l'échelle entière.
- Options de cœur RetroArch, dans la page de la console, dès que le cœur a déjà servi une fois. Nintendo 64 (Mupen64Plus-Next) : moteur de rendu (GLideN64 ou ParaLLEl-RDP) et résolution de chacun. PlayStation (PCSX-ReARMed) : résolution doublée et tramage. Les options sont écrites dans le fichier du cœur (`.opt`), avec les mêmes garanties : aperçu, confirmation, RetroArch fermé, copie avant, « Rétablir ».
- Tout reste faisable à la manette, sans clavier.

## 0.10.0-alpha.365 — Réglages des émulateurs depuis ROMDeck, à la manette (24 novembre 2026)
- Nouveau : la page d'une console (onglet Systèmes) a une section « Réglages de <émulateur> » pour PCSX2, Dolphin, PPSSPP, DuckStation, Azahar et Eden (échelle seulement pour Eden). On y trouve la résolution interne, la forme de l'image, le filtrage des textures, le compteur d'images par seconde et, selon l'émulateur, la synchronisation verticale, le plein écran, le saut d'images, la géométrie précise (PGXP) ou la disposition des écrans 3DS. Tout se fait à la manette, sans clavier : A passe à la valeur suivante.
- Rien n'est écrit sans « Vérifier les changements » (valeur actuelle → nouvelle valeur) puis « Appliquer ». L'écriture est refusée tant que l'émulateur est ouvert, ou si son fichier a changé depuis l'aperçu. Le fichier est copié avant chaque changement, et seules les lignes concernées sont modifiées.
- « Rétablir les réglages d'avant ROMDeck » remet le fichier comme avant le premier changement fait par ROMDeck, après confirmation.
- La fiche d'un jeu a un bouton « Réglages de l'émulateur (<console>) » qui ouvre cette section.
- Si l'émulateur n'a encore jamais été lancé, son fichier de réglages n'existe pas : la page demande de le lancer une fois.
- Image des jeux RetroArch : les consoles de salon (NES, Super Nintendo, Master System, Mega Drive, PlayStation, Saturn, Dreamcast, PC Engine, Nintendo 64…) sont toutes en 4:3, comme sur un téléviseur de l'époque. Mesuré sur la console de test avec alpha.364 : la forme donnée par chaque cœur faisait encore trois largeurs (NES 1,28, Master System 1,52, PlayStation 1,33). Les consoles portables et l'arcade (jeux verticaux) gardent la forme de leur cœur. Réglage « Consoles de salon : 4:3 / forme du cœur » dans Paramètres.

## 0.10.0-alpha.364 — La même image sur toutes les consoles, bloc de la fiche Steam à sa place (24 novembre 2026)
- Image des jeux RetroArch : la même sur toutes les consoles, à la forme d'origine du jeu, sans cadre décoratif. Avant, sur une console avec EmuDeck, la NES était étirée sur tout l'écran 16:9, la Master System entourée du cadre d'EmuDeck et la PlayStation en 4:3. Ces écarts venaient des réglages par cœur que RetroArch charge après ceux de ROMDeck. Pour les jeux lancés par ROMDeck seulement, ces réglages par cœur sont ignorés. RetroArch n'enregistre plus non plus sa configuration en quittant un jeu ROMDeck : ton `retroarch.cfg` reste tel quel, mais un réglage changé dans le menu de RetroArch pendant un jeu ROMDeck n'est pas gardé. Le réglage « Image des jeux RetroArch » (Paramètres) rend la main à RetroArch. Le rendu choisi par console (net, lissé, CRT) s'applique toujours.
- Fiche Steam d'un jeu ROMDeck : le bloc ROMDeck se place toujours entre l'image du jeu et la rangée « Jouer ». Avant, il changeait de place d'un affichage à l'autre, et se retrouvait parfois sous le fil d'activité de Steam, hors de l'écran. Il est aussi un peu plus compact (description sur deux lignes).
- Onglet Systèmes : le filtre actif porte une coche, comme ceux de la Bibliothèque.

## 0.10.0-alpha.363 — Liste d'ergonomie de l'auteur, second lot : jeu en réseau, accueil, fiche, téléchargements (24 novembre 2026)
- Fiche Steam d'un jeu ROMDeck : un bouton « Jouer en réseau » à côté de « Gérer dans ROMDeck ». Il propose « Héberger une partie en réseau » et « Rejoindre un ami (DeckLink) ». Héberger vérifie la préparation réseau puis lance la partie ; si c'est impossible, la raison s'affiche sous les boutons. Avant, il fallait quatre écrans et trois appuis.
- Rejoindre un ami qui joue avec un autre cœur RetroArch : ROMDeck installe ce cœur depuis GameSourceHub, avec les mêmes vérifications que l'onglet Systèmes, le prend pour ce jeu seulement, puis rejoint. DeckLink l'annonce en une ligne. Si GameSourceHub ne propose pas ce cœur, ou si les manettes de ce jeu sont préparées pour son cœur actuel, rien ne change et la raison est donnée.
- Quand l'hôte ferme la partie RetroArch, le RetroArch du joueur invité se ferme aussi, avec une notification « L'hôte a fermé la partie ». Avant, il restait ouvert seul, sans message. Seul ce RetroArch est fermé, et seulement après six secondes sans connexion à l'hôte. Un RetroArch que le joueur a fermé, ou qui ne s'est jamais connecté, n'est pas touché.
- Accueil : un jeu déjà proposé dans « Reprendre » n'apparaît plus juste dessous dans « Récemment ajoutés ». Les titres passent sur deux lignes au lieu d'être coupés ; la console et le nombre de lancements ont chacun leur ligne.
- Onglet Systèmes : il s'ouvre sur les consoles qui ont des jeux. « Toutes » reste à un appui. Une recherche qui ne trouve qu'une console sans jeu la montre quand même.
- Téléchargements : les échecs peuvent être rangés, un par un (« Ranger ») ou tous ensemble (« Ranger les échecs (n) »). Ils quittent le compteur « à corriger » ; ils restent visibles sous « Toutes ». Quand « À suivre » est vide alors que des échecs plus anciens attendent, l'onglet le dit.
- Bibliothèque : « Tous les jeux » ne montre plus les jeux désinstallés. Ils restent sous le filtre « Désinstallés (n) ».
- Fiche d'un jeu : un bouton « Désinstaller… » à côté de « Jouer » ouvre la section de désinstallation et place la sélection sur « Préparer la désinstallation ». Rien n'est supprimé sans l'aperçu et la seconde confirmation. Dans la section Steam, « Oublier le lien » et « Retirer de Steam » sont rangés sous leur propre titre, « Détacher de Steam ».
- En-tête : l'aide des touches est plus lisible, et le bouton « ← Retour » est plus petit (il répète la touche B).

## 0.10.0-alpha.362 — Liste d'ergonomie de l'auteur : notifications, fiche, nom du jeu (24 novembre 2026)
- Notifications regroupées : les messages arrivés pendant une partie s'affichent au retour dans Steam. Au-delà de trois, ils sont regroupés en une ligne par sorte : prêts à jouer, terminés, échecs. Avant, seuls les trois premiers s'affichaient et les autres étaient perdus (le « Prêt à jouer » de la Master System n'était jamais venu).
- « Terminé : Installation d'un core RetroArch » dit maintenant quel cœur, et pour quelle console (« FCEUmm · Nintendo Entertainment System »).
- Fiche d'un jeu : ouvrir une fiche de la bibliothèque à la manette met la sélection sur « Configurer et jouer » dès qu'il est disponible, au lieu de la laisser dans le menu de gauche. La sélection n'est jamais reprise à un bouton où le joueur s'est déjà déplacé.
- Nom du jeu montré aux amis par DeckLink : le même que le raccourci Steam (« Snow Bros. - Nick and Tom » au lieu du nom du fichier « snowbros », « Bubble Bobble » au lieu de « Bubble Bobble (USA) »). Un seul nom par lancement, donc une seule notification chez l'ami.
- Vérifié à deux consoles par DeckLink, machine de test hôte (alpha.361) : Master System, arcade (Snow Bros.) et PlayStation (Bomberman World). Les commandes du joueur invité sont vues chez l'hôte. Avec la console de test en hôte cet après-midi, ces consoles et la NES sont faites dans les deux sens.

## 0.10.0-alpha.361 — Arcade et PlayStation : le BIOS demandé est celui du cœur qui lance le jeu (24 novembre 2026)
- Corrigé (vu sur la console de test) : avec MAME 2003-Plus comme cœur d'arcade de la console, l'aperçu refusait Snow Bros. Il demandait « stvbios.zip » et « namcoc74.zip », qu'aucune source ne propose. FinalBurn Neo n'a besoin de rien pour ce jeu. Les fichiers système demandés sont maintenant ceux du cœur qui lancera le jeu. Quand le cœur de la console exige un fichier introuvable, ROMDeck essaie les autres cœurs de la console. Il garde le premier qui n'exige rien d'introuvable, pour ce jeu seulement, et le dit dans l'aperçu.
- Corrigé : PCSX-ReARMed fonctionne avec son BIOS intégré. Il ne charge jamais l'OpenBIOS (`openbios.bin`), car il ne cherche que les noms des BIOS Sony. Pour un jeu lancé avec ce cœur, ROMDeck ne télécharge plus de BIOS inutile, et la fiche n'affiche plus « non vérifié » : elle dit que le cœur a son BIOS intégré. Avec SwanStation, Beetle PSX ou DuckStation, le BIOS reste demandé comme avant.

## 0.10.0-alpha.360 — PlayStation : les cœurs SwanStation et Beetle PSX de GameSourceHub s'installent (24 novembre 2026)
- Corrigé (machine de test) : GameSourceHub publie trois cœurs RetroArch pour la PlayStation, mais ROMDeck n'acceptait que PCSX-ReARMed. SwanStation et Beetle PSX (`mednafen_psx`) étaient refusés avec « Core non reconnu ou incompatible avec la console », parce que la table de ROMDeck utilisait un nom (`beetle_psx`) qu'aucun fichier libretro ne porte. Les trois s'installent maintenant. Les anciens noms restent reconnus pour les réglages qui les citent.
- Vérifié à deux consoles par DeckLink, la console de test héberge et machine de test rejoint en un appui :
  - PlayStation : Bomberman World, PCSX-ReARMed, mode bataille, le joueur 2 joue ;
  - arcade : Snow Bros., FinalBurn Neo, Nick et Tom au même endroit des deux côtés ;
  - Master System : Bubble Bobble, synchrone, même mot de passe de fin de partie des deux côtés.

## 0.10.0-alpha.359 — Jeu en réseau RetroArch : l'hôte garde la place du joueur 1 (24 novembre 2026)
- Corrigé (deux consoles de test, NES, Bubble Bobble) : après avoir rejoint une partie en invité, une console qui hébergeait ensuite jouait le joueur 2 dans sa propre partie. Son Start ne passait plus l'écran titre. RetroArch enregistre toute sa configuration en quittant, y compris la demande de place de l'invité, qui restait dans son `retroarch.cfg`. ROMDeck indique maintenant chaque place dans le fichier qu'il ajoute au lancement : les places qu'il ne demande pas sont marquées « non demandées ». Une valeur restée dans la configuration du joueur ne déplace donc plus personne. Le `retroarch.cfg` du joueur n'est pas modifié.
- Vérifié à deux consoles par DeckLink : NES (FCEUmm), la console de test héberge, machine de test rejoint en un appui, les deux joueurs agissent et les deux écrans montrent le même état.

## 0.10.0-alpha.358 — Retrait d'Eden : version lisible et tâche nommée (24 novembre 2026)
- Vérifié par GameDeck sur la console de test : premier retrait réel. La 4.0.1 de Mario Kart 8 Deluxe (5 fichiers, 4,86 Go) est retirée de la NAND d'Eden. Le jeu de l'auteur affiche de nouveau sa version d'origine, et ses fichiers sont inchangés.
- Corrigé : une mise à jour installée sans version connue s'affichait « Mise à jour » tout court. La ligne prend maintenant la version du nom du fichier (« v1507328 »).
- Les tâches d'installation et de retrait d'une mise à jour ou d'un DLC dans Eden ont un nom lisible dans Téléchargements. Une notification dit quand elles sont finies.

## 0.10.0-alpha.357 — Sauvegardes : les dossiers de l'émulateur du jeu d'abord (24 novembre 2026)
- Corrigé (vu par GameDeck sur la console de test) : sur la fiche d'un jeu Switch, « Sauvegardes de ce jeu » proposait les dossiers de tous les émulateurs (`saves / azahar`, `saves / Cemu`, `saves / dolphin`…). Il fallait plus de dix arrêts de manette pour atteindre la désinstallation. Tant qu'aucun dossier n'est associé, la fiche ne propose plus que la racine et les dossiers nommés d'après les émulateurs de la console (Eden, Ryujinx, yuzu… pour la Switch ; RetroArch pour les consoles qu'il fait tourner). Les autres restent derrière « Autres dossiers (n) ».

## 0.10.0-alpha.356 — Retirer d'Eden une mise à jour ou un DLC installé par ROMDeck (24 novembre 2026)
- Nouveau (demande : « défaire les essais une fois finis ») : la fiche d'un jeu Switch liste, sous « Mises à jour et DLC », ce que ROMDeck a installé dans Eden, même quand GameSourceHub ne répond pas. Chaque ligne a « Retirer d'Eden ». Jusqu'ici, rien ne permettait de reprendre une mise à jour posée dans la NAND d'Eden, par exemple la 4.0.1 de Mario Kart 8 Deluxe sur la console de test.
- Un aperçu dit ce qui part : les fichiers que ROMDeck a écrits lui-même dans Eden, et les lignes de clé qu'il a ajoutées. Il dit aussi ce qui reste : un fichier déjà présent avant ROMDeck, un fichier dont un autre complément installé par ROMDeck a besoin, et toujours le jeu lui-même. Le retrait est refusé tant qu'Eden est ouvert.
- Après confirmation, le retrait est une tâche suivie dans Téléchargements. Chaque fichier est d'abord vérifié : le nom d'un contenu Switch est le début de sa propre empreinte SHA-256. Un seul fichier modifié, et rien n'est retiré. Le fichier de clés d'Eden est copié avant d'être réécrit. Le suivi de l'installation est archivé, pas effacé.
- Nouvelles méthodes `preview_remove_game_supplement` et `remove_game_supplement` (contrat RPC : 138).

## 0.10.0-alpha.355 — Mario Kart 8 Deluxe à deux consoles : prévenir quand les versions d'Eden diffèrent (23 novembre 2026)
- Vérifié entre deux consoles de test (DeckLink, à la manette) : avec la même version d'Eden (v0.2.1) des deux côtés, deux courses entières de Mario Kart 8 Deluxe en sans-fil local, sans aucune erreur. Avec deux versions différentes (v0.2.1 et master-1848b23121), celui qui rejoignait décrochait après 44 s à 2 min, dans un sens comme dans l'autre.
- « Rejoindre » une partie Eden compare la version annoncée par l'hôte à celle de cette console. Si elles diffèrent, la jonction a lieu quand même, puisque Sniper Elite V2 et Zombie Army Trilogy ont joué entre ces deux versions, mais le joueur est prévenu : « les parties en sans-fil local peuvent se couper ». Il faut DeckLink 0.6.65 pour voir l'avertissement.

## 0.10.0-alpha.354 — L'hôte Switch annonce la bonne version (23 novembre 2026)
- Corrigé (vu en rejoignant la console de test depuis machine de test) : héberger Mario Kart 8 Deluxe depuis le `.nsp` de base annonçait « v0 », alors qu'Eden faisait tourner la 4.0.1 installée depuis la fiche du `.xci`. Machine de test, en 4.0.1, était alors refusée : « l'hôte a la v0 ». La mise à jour installée dans Eden compte désormais pour tous les fichiers du même jeu, côté hôte comme dans « Mises à jour et DLC » et sur la fiche Steam (alpha.351 ne le faisait que côté invité).

## 0.10.0-alpha.353 — Partie en réseau Switch sans déplacer les fichiers du joueur (23 novembre 2026)
- Nouveau (proposé par GameDeck après le diagnostic de Mario Kart 8 Deluxe) : pendant une partie en réseau, Eden ne garde que sa NAND et sa carte SD dans sa liste de dossiers de jeux. Ainsi il n'applique plus une mise à jour rangée dans le dossier de jeux du joueur (la 3.0.5 de l'auteur) par-dessus celle installée par ROMDeck.
  - La liste du joueur est remise quand Eden est fermé, avec les réglages de salon. Une liste changée entre-temps par le joueur est gardée.
  - Aucun fichier n'est déplacé ni renommé.
- « Rejoindre » ne refuse donc plus quand une telle mise à jour est dans un dossier de jeux. « Mises à jour et DLC » continue de la signaler et de refuser d'installer par-dessus.

## 0.10.0-alpha.352 — Fiche Steam des jeux ROMDeck, comme GameDeck (23 novembre 2026)
- Nouveau (demande : « la fiche du jeu peuplée comme celle de GameDeck ») : la page Steam d'un jeu ROMDeck montre un bloc ROMDeck. Il donne la console, l'émulateur et sa version, la version du jeu, la source, la taille, le nombre de joueurs sur la console, le jeu en réseau, la dernière partie et la description du catalogue.
  - Le bouton « Gérer dans ROMDeck » ouvre la fiche du jeu dans ROMDeck, prête à jouer.
  - Utilisable à la manette : un appui vers le haut depuis « Jouer ».
  - Rien n'est ajouté sur la page des autres jeux. ROMDeck et GameDeck modifient cette page chacun de leur côté, sans se gêner.
- L'icône du jeu est posée sur son raccourci Steam quand GameSourceHub en publie une, en plus de la jaquette, de la bannière, du fond et du logo.
- Un raccourci créé tout seul (après une acquisition ou en rejoignant) n'est plus empêché par un raccourci du joueur au même nom qui lance un émulateur (EmuDeck, Steam ROM Manager) : ROMDeck crée le sien à côté, nommé avec la console. Vu sur la console de test : le `.nsp` de base de Mario Kart restait sans raccourci à cause de « Mario Kart 8 Deluxe » d'EmuDeck.
- Vérifié sur la machine de test : les fiches de Mario Kart 8 Deluxe et de 2020 Super Baseball ; le focus passe de « Jouer » à « Gérer dans ROMDeck », et A ouvre la fiche ROMDeck. Les réglages de salon d'Eden sont remis seuls après la fermeture du jeu (R12, vu en natif).

## 0.10.0-alpha.351 — Switch : mises à jour qu'Eden trouve seul, bon fichier pour rejoindre (23 novembre 2026)
- Trouvé sur la console de test par GameDeck : l'auteur range un fichier de mise à jour 3.0.5 de Mario Kart 8 Deluxe dans le dossier de ses jeux, et Eden l'applique de lui-même, en plus de la 4.0.1 installée par ROMDeck. Les deux versions se mélangent et les courses en réseau se coupent.
  - ROMDeck repère ces fichiers dans les dossiers de jeux d'Eden et à côté du jeu, et les nomme :
    - dans « Mises à jour et DLC », un avertissement, et le refus d'installer une autre mise à jour par-dessus ;
    - dans « Rejoindre », un refus clair, avec le nom du fichier.
  - ROMDeck ne déplace jamais les fichiers du joueur.
- Corrigé (alpha.350 lançait encore le `.xci`) : une mise à jour installée dans Eden vaut pour tous les fichiers du même jeu. Avant, elle ne comptait que pour le fichier depuis lequel on l'avait installée, et le `.xci` passait devant le `.nsp` de base.
- Nom du raccourci Steam : le titre du catalogue perd aussi sa région (« 007 - GoldenEye » et non plus « 007 - GoldenEye (USA) »).

## 0.10.0-alpha.350 — Raccourci Steam à chaque installation, salons du bon jeu et sa version (23 novembre 2026)
Demandes de l'auteur relayées par GameDeck.
- **Raccourci Steam créé à chaque installation, sans geste.** Sur la console de test, aucun jeu acquis n'avait de raccourci : la page de ROMDeck ne le créait que si elle avait vu la tâche se terminer (rechargement ou mise à jour du plugin entre-temps).
  - Le backend le demande désormais à la fin de chaque acquisition.
  - Au démarrage, ROMDeck rattrape les jeux installés dans les dernières 24 h qui n'en ont pas.
  - Une seule création à la fois par jeu ; un raccourci existant n'est jamais touché ; même réglage qu'avant.
- **Nom du raccourci** : le titre du catalogue (« Mario Kart 8 Deluxe »), sinon le nom du fichier sans ses étiquettes, et non plus « Mario Kart 8 Deluxe [USA] ». Les images de la fiche Steam suivent la création du raccourci, comme avant.
- **Salons publics d'Eden** :
  - chaque salon dit ce qu'on y joue (« On y joue : Mario Kart 8 Deluxe (3), … ») ;
  - un salon réservé à un autre jeu n'est plus compté pour ce jeu, même si un membre y joue (« ACNH Only » apparaissait sous Mario Kart) ;
  - un salon qui nomme ce jeu sous un autre identifiant est reconnu ;
  - les salons « tous jeux » ne comptent que si quelqu'un y joue à ce jeu ;
  - la version du jeu demandée par un salon (« Use Game Version: v4.0.1 ») est affichée, en orange quand elle diffère de la mise à jour installée par ROMDeck.
- « Rejoindre » un salon Switch prend le meilleur fichier même sans raccourci : ROMDeck crée alors le raccourci de ce fichier au lieu de lancer un autre fichier du même jeu.

## 0.10.0-alpha.349 — Switch : fichier avec mise à jour intégrée repéré, base préférée pour rejoindre (23 novembre 2026)
- Cause trouvée par GameDeck dans le journal d'Eden de la console de test (Mario Kart 8 Deluxe) : le `.xci` de l'auteur porte sa propre 3.0.5, et la 4.0.1 installée par ROMDeck dans Eden s'y ajoutait. Eden faisait alors tourner le programme 4.0.1 sur les données 3.0.5, et les courses en réseau se coupaient.
- ROMDeck lit maintenant combien de titres un `.xci` ou un `.nsp` contient (jeu, mise à jour, DLC), d'après les noms de ses métadonnées de contenu et sans clé.
  - « Mises à jour et DLC » prévient quand le fichier porte déjà une mise à jour et refuse d'en installer une autre par-dessus, avec la raison.
  - « Rejoindre » un salon Switch préfère, parmi les fichiers du même jeu, celui de la version de l'hôte, puis celui sans mise à jour intégrée. Avant, le premier fichier trouvé était pris.

## 0.10.0-alpha.348 — Version annoncée à l'ami corrigée (23 novembre 2026)
- Corrigé (vu sur la machine de test juste après alpha.347) : la version annoncée à un ami pour un jeu acquis par ROMDeck valait « 1 », le numéro de format de la tâche d'acquisition, et non la version du jeu. Elle reste vide quand ROMDeck ne connaît pas la version ; la publication et le fichier exacts restent annoncés.

## 0.10.0-alpha.347 — Même version que l'ami, raccourci créé en rejoignant, menu de RetroArch à la manette (23 novembre 2026)
- Nouveau (demande : « communique la version que vous avez pour prendre les mêmes à chaque fois ») :
  - l'hôte annonce d'où vient son fichier exact (jeu, publication et fichier de GameSourceHub) dans la version que DeckLink partage ;
  - quand ta console n'a pas le même fichier, « Rejoindre » le dit, et la fiche du jeu dans Découvrir marque « Version de ton ami » avec « Prendre la version de ton ami ». Le bouton prépare l'acquisition de ce fichier-là, avec l'aperçu et la confirmation habituels.
  - DeckLink 0.6.63 est nécessaire des deux côtés.
- « Rejoindre » sans raccourci Steam (R3, vu sur la console de test) : ROMDeck crée lui-même le raccourci du jeu, comme après une acquisition (même réglage), puis poursuit la jonction. Il ne remplace jamais un raccourci existant. Avant, il fallait quitter DeckLink et passer par la fiche du jeu.
- Menu de RetroArch à la manette (demande : menus des émulateurs utilisables à la manette) : Select + Start ouvre le menu de RetroArch dans les jeux lancés par ROMDeck (sauvegardes d'état, disque, options du cœur, quitter). Sur machine de test, aucune combinaison n'était réglée et Steam prend le bouton Guide. Une combinaison que le joueur a déjà réglée lui-même dans RetroArch est gardée. Réglage dans Paramètres, à côté des boutons Nintendo.

## 0.10.0-alpha.346 — Jeu en réseau refusé d'avance pour les cœurs non déterministes (23 novembre 2026)
- « Héberger » et la jonction DeckLink lisent le fichier d'information du cœur RetroArch (`savestate_features`). RetroArch n'ouvre une partie en réseau que pour un cœur « deterministic ». Avant, GoldenEye 007 (Mupen64Plus-Next) se lançait sur la machine de test sans jamais ouvrir de salle (« Core does not support netplay »). ROMDeck le dit maintenant avant de lancer quoi que ce soit.
- Constaté sur la machine de test : les deux cœurs Nintendo 64 de RetroArch (Mupen64Plus-Next, ParaLLEl N64) sont « serialized », donc sans jeu en réseau. Le multijoueur N64 à deux consoles demanderait un émulateur autonome avec serveur de jeu en réseau (RMG, simple64, gopher64) ; ce n'est pas encore intégré.

## 0.10.0-alpha.345 — Défauts vus sur la console de test : boutons Nintendo, liste des mises à jour, salons, réglages d'Eden (23 novembre 2026)
Lot de défauts relevés par GameDeck sur la console de test (R1 à R15).
- Boutons Nintendo : le A de la manette est maintenant le A de la Switch, de la 3DS et de la DS. Dans Mario Kart 8 Deluxe, « A » ramenait à l'écran titre. S'applique à Eden, Azahar et melonDS quand les boutons du jeu n'ont pas été échangés. Réglage dans Paramètres, « Boutons Nintendo : par libellé / par position » ; il prend effet à la prochaine préparation des manettes.
- Réglages d'Eden et d'Azahar remis après la partie : l'adresse, le port et le pseudo du salon, ainsi que le réseau d'Eden, reviennent aux valeurs du joueur une fois l'émulateur fermé. Une valeur changée entre-temps par le joueur est gardée.
- Mises à jour et DLC :
  - section repliable à part, loin de « Préparer la désinstallation » ;
  - libellé lisible pour chaque ligne, numéroté quand deux lignes se ressemblent, avec la source à côté ;
  - codes des hébergeurs traduits en phrases ;
  - version installée qui compte les mises à jour installées par ROMDeck, et rappel qu'une mise à jour intégrée à un `.xci` n'est pas lue.
- Salons publics : le focus va au premier salon après le chargement, une ligne par salon.
- Le bandeau rouge d'erreur se ferme seul quand on passe à autre chose, ou après 20 s.
- Le filtre des plateformes compte les jeux comme la bibliothèque les montre : un fichier de mise à jour Switch ne compte plus comme un jeu.
- GameSourceHub : retour au catalogue sur les dépendances système de Neo Geo, PC Engine et Saturn.

## 0.10.0-alpha.344 — Liste des salons avant de jouer, ping, joueurs dans ce jeu (23 novembre 2026)
- Nouveau (demande : une liste des serveurs juste avant de lancer, comme GameDeck pour ses launchers) : « Configurer et jouer » montre « Jouer en ligne : salons publics » pour RetroArch, Eden, Dolphin et PPSSPP. C'est la même liste que sur la fiche : filtres à la manette, choix retenu par jeu, un appui lance le jeu dans le salon.
  - Eden : chaque salon dit combien de joueurs sont dans **ce jeu** (« 5 dans ce jeu »), d'après le jeu que chaque membre annonce ; ces salons passent en tête.
  - Ping de chaque salon (vert, orange, rouge, toujours avec sa valeur en ms), mesuré après l'affichage de la liste et gardé une minute ; tri par ping.
- Dolphin : l'ouverture automatique de la salle est retentée jusqu'à trois fois (machine de test : le menu ne s'ouvrait pas pendant la veille de l'écran).
- Vérifié entre deux consoles de test : Dolphin NetPlay sans clavier de bout en bout (salle ouverte seule, rejointe seule, partie lancée depuis ROMDeck). Sur machine de test : salon public Eden de Mario Kart 8 Deluxe rejoint depuis la nouvelle liste (5 joueurs dans ce jeu, 22 ms), partie publique « Ads 4/8 » rejointe dans le jeu, puis la même « erreur de communication » qu'entre nos deux consoles : la coupure vient du sans-fil local d'Eden sur la machine de test, pas de ROMDeck ni de DeckLink.

## 0.10.0-alpha.343 — Dolphin NetPlay sans clavier (23 novembre 2026)
- Nouveau (demande : menus des émulateurs utilisables à la manette) : le jeu en réseau de Dolphin ne demande plus de clavier.
  - « Héberger » : ROMDeck ouvre lui-même la salle NetPlay dans la fenêtre de Dolphin (menu Outils, Démarrer NetPlay, onglet Héberger, bouton Héberger).
  - « Rejoindre » (DeckLink ou salon public) : ROMDeck entre dans la salle pour l'invité, l'adresse étant déjà remplie.
  - « Lancer la partie NetPlay », sur la fiche ou dans le panneau rapide de ROMDeck (bouton ···) pendant le jeu : ROMDeck appuie sur « Démarrer » dans la salle.
  - ROMDeck n'envoie ces touches qu'aux fenêtres du Dolphin de ce jeu. Un échec est noté dans le journal de session, et l'on peut toujours finir à la main.
- Vérifié sur la machine de test (Dolphin 2609b, The $1,000,000 Pyramid) : salle ouverte seule après « Héberger », partie lancée depuis ROMDeck. Côté invité : à vérifier entre deux consoles.

## 0.10.0-alpha.342 — Pseudo en réseau, saisie depuis le téléphone (23 novembre 2026)
- Nouveau (demande) : Paramètres › « Pseudo en réseau ». C'est le nom que les autres joueurs voient dans les salons de RetroArch, Dolphin, Eden, Azahar et PPSSPP ; vide, c'est le nom Steam.
  - À la manette, A sur le champ ouvre le clavier de Steam.
  - « Saisir sur le téléphone (QR code) » : le téléphone ouvre une page d'une seule case, servie par la console sur le réseau local, pour cinq minutes et une seule fois. Rien ne sort du réseau local, rien n'est gardé.
- Corrigé (deux consoles de test, Mario Kart 8 Deluxe) : dans le jeu, les deux joueurs s'appelaient « Eden », le nom du profil Switch par défaut. ROMDeck lui donne le pseudo en réseau tant qu'il garde ce nom par défaut, avec une copie du profil d'origine.
- Essais Mario Kart 8 Deluxe entre deux consoles de test : « Rejoindre » DeckLink en un appui, salle du jeu vue et rejointe, départ de course, en réseau local et par Internet. Aucune des quatre courses n'est allée à l'arrivée : « erreur de communication » du jeu après 2 à 4 minutes, sans capture ni surcharge de la machine de test ; pistes restantes : versions d'Eden différentes, données de jeu mêlées sur une console.

## 0.10.0-alpha.341 — Cœurs sans jeu en réseau, catalogue en préparation, salle Dolphin (23 novembre 2026)
- Corrigé (machine de test, 1941 et A.P.B.) : ROMDeck proposait « Héberger » avec les cœurs MAME 2003-Plus et Handy, que RetroArch refuse (« Core does not support netplay ») : le jeu se lançait sans partie en réseau. La fiche le dit maintenant, et l'hébergement est refusé avant tout lancement, avec le conseil de choisir un autre cœur.
- Corrigé (trouvé par la console de test) : pendant que GameSourceHub prépare son catalogue, l'aperçu d'une mise à jour affichait le code brut « index_preparing ». ROMDeck réessaie seul quelques fois, puis le dit en clair.
- Corrigé (machine de test, Wii) : la fenêtre NetPlay de Dolphin montrait tout le dossier du jeu et choisissait le premier titre (« 240p-suite » au lieu de The $1,000,000 Pyramid). Elle ne montre plus que le jeu hébergé.
- Vérifié entre deux consoles de test par DeckLink : Super Nintendo (2020 Super Baseball, Snes9x, entrées de l'invité vues chez l'hôte) et Wii (The $1,000,000 Pyramid, Dolphin, partie lancée à deux).

## 0.10.0-alpha.340 — NAOMI : un ZIP à un seul fichier est extrait (23 novembre 2026)
- Corrigé (machine de test, Capcom vs SNK) : certaines sources publient un jeu NAOMI en ZIP qui ne contient qu'un fichier converti (`capcom_vs_snk.zip` → `cvs.dat`). ROMDeck le gardait comme un jeu d'arcade en ZIP, et Flycast répondait « Unknown game ». Ce fichier est maintenant extrait ; un vrai jeu d'arcade en plusieurs fichiers reste en ZIP.
- Essai du jeu en réseau Flycast (GGPO) avec ce second jeu NAOMI : même échec qu'avec Akatsuki, « Verification mismatch », entre deux instances de Flycast 2.7 sur la même console avec des fichiers identiques. Le blocage vient de Flycast.

## 0.10.0-alpha.339 — Jeu Switch scanné relié au catalogue ; ré-héberger aussitôt (23 novembre 2026)
- Corrigé (trouvé par la console de test, Mario Kart 8 Deluxe) : un jeu Switch entré par un scan n'était pas relié au catalogue GameSourceHub, et « Mises à jour et DLC » répondait « pas relié au catalogue ».
  - ROMDeck le relie maintenant par son identifiant de titre : il cherche le jeu par son nom chez GameSourceHub et ne garde que celui dont les mises à jour ou DLC portent le même identifiant de base. Sans cette preuve, rien n'est relié.
- Corrigé (machine de test) : « Héberger » juste après avoir fermé le jeu, ou après un rechargement du plugin, refusait « port 24872 déjà pris » : l'ancien salon de ROMDeck vivait encore. ROMDeck arrête maintenant son propre salon précédent, jamais un salon ouvert à la main.

## 0.10.0-alpha.338 — Salons Eden : une autre version d'Eden n'est plus refusée (23 novembre 2026)
- Corrigé (trouvé par la console de test, Mario Kart 8 Deluxe) : « Rejoindre » refusait une Eden d'une autre version que celle de l'hôte (v0.2.1 contre master). Or ces deux versions se sont rejointes en sans-fil local le 22 novembre (Sniper Elite V2, Zombie Army Trilogy).
  - Le contrôle de version reste pour Azahar, dont le salon refuse vraiment une autre version (Star Rush). La version d'Eden reste annoncée.

## 0.10.0-alpha.337 — Salons Switch : même jeu, pas même fichier ; inspections plus patientes (23 novembre 2026)
- Corrigé (trouvé par la console de test, Mario Kart 8 Deluxe) : « Rejoindre » une partie Switch exigeait le même fichier que l'hôte. Machine de test avait le jeu en `.nsp`, la console de test en `.xci` : refus « pas le même fichier (empreinte SHA-256) ».
  - Le sans-fil local d'Eden demande le même jeu et la même version. L'hôte annonce maintenant l'identifiant de titre et la version qu'il fait tourner, y compris une mise à jour installée par ROMDeck. L'invité rejoint avec n'importe quel fichier de ce jeu.
  - Une version différente est refusée clairement (« l'hôte a la v…, cette console la v… ») avec le chemin pour s'aligner : « Mises à jour et DLC » sur la fiche.
- Corrigé : la version d'un fichier « [titre][USA][v0] » n'était pas lue (région sur trois lettres).
- Corrigé (machine de test, NAOMI) : GameSourceHub lit l'archive chez l'hébergeur pour l'inspecter, ce qui dépassait les 15 s laissées à toute requête (Capcom vs SNK, Street Fighter Zero 3 Upper, et la N64 sur la console de test). L'inspection a maintenant 90 s ; les deux NAOMI s'inspectent en 18 à 21 s.

## 0.10.0-alpha.336 — Installer une mise à jour ou un DLC seul dans Eden (23 novembre 2026)
- Nouveau (demande) : depuis « Mises à jour et DLC » sur la fiche d'un jeu Switch installé, une mise à jour ou un DLC se télécharge et s'installe seul dans Eden, sans toucher au jeu de base.
  - Un appui sur une ligne ouvre l'aperçu : autorisation de GameSourceHub, émulateur du jeu, identité du jeu installé, lien prêt chez l'hébergeur. « Télécharger et installer dans Eden » lance une tâche suivie dans Téléchargements.
  - GameSourceHub ne certifie pas ces fichiers. Avant d'écrire quoi que ce soit, ROMDeck vérifie lui-même le NSP reçu : ses tickets ou ses métadonnées doivent désigner ce jeu de base, avec le bon type (mise à jour ou DLC). Un fichier d'un autre jeu est refusé.
  - Installation comme « Install Files to NAND » d'Eden : contenus copiés dans la NAND, jamais par-dessus un fichier différent ; clés de titre ajoutées comme Eden les range, après une copie du fichier de clés ; manifeste de ce qui a été écrit.
  - Un pack (« 2 DLC ») est installé fichier par fichier, après vérification de tous.
  - La ligne installée est marquée « installée par ROMDeck ».
- Corrigé : la fiche envoyait le libellé de la source (son nom affiché) au lieu de son identifiant ; GameSourceHub répondait « Référence invalide ».
- Vérifié sur la machine de test : mise à jour 5 de Sniper Elite V2 (VikingFile), qu'Eden applique au lancement (« Update (v0.5.0) applied », jeu en 1.0.5) ; pack de 2 DLC de Trine 4 installé, le jeu démarre avec.
- Limites : Eden seulement (Ryubing plus tard) ; NSP seulement ; DLC présent dans la NAND mais pas encore vu dans le jeu.

## 0.10.0-alpha.335 — Sessions Dolphin publiques rejointes depuis la fiche (23 novembre 2026)
- Nouveau : une session Dolphin publique (liste de Dolphin) du même disque, sans mot de passe et pas encore commencée, peut être rejointe depuis la fiche du jeu.
  - Dolphin s'ouvre avec la session remplie : son code de traversée (le serveur de Dolphin trouve l'hôte, même derrière une box), ou son adresse si l'hôte est en direct. Comme depuis DeckLink, les manettes du jeu sont celles de la session.
  - Le code vient de la liste publique, relue par ROMDeck au moment de rejoindre ; la page ne peut pas le choisir.
- Les jeux GameCube et Wii en `.rvz` ou `.wia` sont reconnus dans la liste (identifiant de disque lu dans l'en-tête) ; avant, seuls les `.iso` l'étaient.
- Une session protégée par mot de passe (Dolphin publie alors son code chiffré) ou déjà en partie reste affichée mais n'est pas proposée.
- Limite : vérifié par la commande de lancement et la liste réelle ; aucune session publique ouverte de nos jeux, la jonction réelle n'est pas encore vérifiée.

## 0.10.0-alpha.334 — Salons publics RetroArch derrière le relais (23 novembre 2026)
- Corrigé : la liste publique de RetroArch annonce comme « joignables » les salons qui passent par son relais (l'hôte est derrière une box). ROMDeck les aurait rejoints à l'adresse de l'hôte, qui ne répond pas.
  - Ces salons sont maintenant rejoints par le relais de RetroArch, avec leur numéro de session (`--mitm-session`). La fiche les marque « relais RetroArch ».
  - Le numéro de session vient de la liste publique, relue par ROMDeck au moment de rejoindre ; la page ne peut pas le choisir.
- Un hôte ni ouvert ni relayé est dit « injoignable » ; avant, il était mis à tort sur le compte du relais.
- Limite : vérifié sur la liste réelle (6 salons relayés sur 26) et par la commande de lancement ; aucun salon relayé de nos jeux n'était ouvert, donc la jonction réelle n'est pas encore vérifiée.

## 0.10.0-alpha.333 — Azahar et melonDS suivent l'inversion des boutons (23 novembre 2026)
- Corrigé (trouvé par la console de test, Mario Party Star Rush) : « Configurer les joueurs » propose d'inverser A/B ou X/Y, mais Azahar (3DS) et melonDS (DS) gardaient les boutons Nintendo par position. Un joueur qui voulait valider avec le bouton du bas ne le pouvait pas.
  - Les deux émulateurs appliquent maintenant l’inversion choisie, comme RetroArch, PCSX2, Eden et Dolphin, et l’écran joueurs la propose pour eux (il ne la montrait pas).
- Par défaut rien ne change : A reste le bouton de droite, comme sur une console Nintendo.

## 0.10.0-alpha.332 — Identifiant de titre Switch lu dans le NSP (23 novembre 2026)
- Corrigé (machine de test, Sniper Elite V2) : un jeu Switch dont le nom de fichier ne porte pas son identifiant de titre ne pouvait être comparé à ses mises à jour ni aux salons publics Eden.
  - ROMDeck lit maintenant cet identifiant dans l'en-tête du NSP, sans clé : le nom du ticket (`<identifiant>.tik`), ou les métadonnées `.cnmt.xml` quand elles sont présentes (avec la version).
  - Quelques Kio sont lus, rien n'est déchiffré ; un fichier inattendu ne donne rien plutôt qu'une supposition. Les XCI ne sont pas lus.
- Les noms « [titre][US][v0] » et « [v0(… » sont aussi reconnus.

## 0.10.0-alpha.331 — Mises à jour et DLC d'un jeu installé (23 novembre 2026)
- Corrigé : GameSourceHub 0.1.367 publie son contrat de compléments en version 2 ; ROMDeck n'acceptait que la 1 et répondait « Cette version de GameSourceHub ne propose pas cette fonction » sur tous les jeux. Les deux versions sont acceptées.
- Nouveau (demande, 22 novembre) : la fiche d'un jeu installé a une section « Mises à jour et DLC ».
  - Elle liste les mises à jour et DLC de ce jeu chez GameSourceHub, quelle que soit la publication qui les porte, mises à jour les plus récentes en tête.
  - Chaque ligne est comparée au fichier installé : même jeu de base ou non, plus récente ou déjà dépassée. L'identité vient de GameSourceHub ou, à défaut, du nom de fichier Switch (`[0100…][vN]`).
  - Une ligne faite pour un autre jeu de base est affichée mais jamais proposée. Quand l'identité manque, la fiche le dit au lieu de deviner.
  - Rien n'est téléchargé à l'affichage. Un appui ouvre la vérification préalable de GameSourceHub, qui dit si l'installation automatique est possible.
- Limite : l'installation dans Eden ou Ryubing reste au lot suivant ; GameSourceHub ne l'autorise encore que pour des manifestes relus.

## 0.10.0-alpha.330 — Salons Azahar : deux consoles ne portent plus le même nom (23 novembre 2026)
- Corrigé (trouvé par la console de test, Mario Party Star Rush) : Azahar 2126.2 entre dans un salon sous le nom d'utilisateur de la 3DS émulée, rangé dans sa sauvegarde système, et non sous le pseudo de la boîte « Direct Connect ». Deux profils neufs s'appellent tous deux « AZAHAR », et le salon refusait le second (« Username is already in use »).
  - En préparant un salon, ROMDeck remplace ce nom par le nom Steam du joueur (10 caractères au plus), seulement s'il vaut encore « AZAHAR ».
  - Un nom choisi par le joueur est gardé. Une copie de la sauvegarde d'origine est faite une fois, à côté (« config.romdeck-backup »).
- Limite : deux consoles d'un même compte Steam portent le même nom ; dans ce cas, changer celui de l'une dans Azahar › Configurer › Système.

## 0.10.0-alpha.329 — Salons Azahar : un pseudo valide est toujours écrit (23 novembre 2026)
- Corrigé (trouvé par la console de test, Mario Party Star Rush) : la boîte « Direct Connect » d'Azahar refuse un pseudo de moins de quatre caractères et n'envoie rien. Un profil Flatpak neuf n'en avait aucun, et le salon restait muet (« pas de réponse du salon »), même avec la même version d'Azahar des deux côtés. En préparant le salon, ROMDeck écrit maintenant le nom Steam du joueur, sans accents et limité à 20 caractères, ou « ROMDeck » s'il est trop court.

## 0.10.0-alpha.328 — Salons Eden et Azahar : une version différente est dite avant de lancer (23 novembre 2026)
- Corrigé (vu entre deux consoles de test, Mario Party Star Rush) : le salon d'Azahar refuse un membre d'une autre version sans réponse lisible. ROMDeck lançait le jeu, puis écrivait « pas de réponse du salon ».
  - ROMDeck lit maintenant la version que l'émulateur écrit dans son journal à chaque démarrage : celle de l'installation que le jeu utilise (Flatpak, AppImage ou AppDir).
  - L'hôte l'annonce à DeckLink.
  - Avant de lancer quoi que ce soit, l'ami qui rejoint voit : « Version d'Azahar différente : l'hôte a 2126.2, cette console 2125.1.2… », avec le chemin pour choisir la même copie.
  - Eden aussi.
  - Une version encore inconnue (émulateur jamais démarré) ne bloque rien.
- Corrigé (vu sur la console de test) : « Rejoindre » juste après l'acquisition d'un jeu répondait « Crée d'abord le raccourci Steam ». ROMDeck crée pourtant ce raccourci seul, mais il ne regardait la fin des tâches que toutes les 20 s. Pendant une acquisition, il regarde maintenant toutes les 3 s, et le message dit de réessayer dans quelques secondes.

## 0.10.0-alpha.327 — PSP par Internet : partie hébergée sur le relais public de PPSSPP (23 novembre 2026)
- Nouveau (demande : « finir Internet pour PSP ») : « Héberger par Internet (relais public PPSSPP) » sur la fiche d'un jeu PSP.
  - En ad hoc, les consoles s'envoient leurs données directement l'une à l'autre après s'être trouvées. Un tunnel DeckLink ne peut donc pas les porter.
  - PPSSPP sait relayer tout le jeu par un serveur public de « paquets relayés » (aemu_postoffice). C'est le cas de socom.cc, le serveur par défaut de PPSSPP, que la liste de PPSSPP donne en mode relais.
  - L'hôte et l'ami qui rejoint par DeckLink pointent tous deux PPSSPP vers ce serveur, pour cette partie seulement. Les réglages du joueur sont remis quand le jeu s'arrête.
  - La partie est annoncée à DeckLink dès que le jeu tourne (`ppsspp-relay`), sans port local à attendre.
- « Héberger une partie en réseau » garde le réseau local, avec le serveur ad hoc de la console hôte.

## 0.10.0-alpha.326 — Un même émulateur installé deux fois : choisir la copie par jeu (23 novembre 2026)
- Corrigé (vu sur la console de test) : à la demande, ROMDeck a installé Azahar 2126.2 en Flatpak à côté de l'AppImage plus ancienne d'EmuDeck (2125.1.2). Le Flatpak n'était jamais proposé : ROMDeck ne retenait qu'une copie par émulateur, celle d'EmuDeck d'abord. Dans « Émulateur de ce jeu », chaque copie installée est maintenant proposée (« azahar · emudeck-appimage », « azahar · flatpak »). Le choix vaut pour ce jeu seulement. Ailleurs, la première copie trouvée reste celle utilisée, comme avant, et rien n'est retiré ni remplacé.

## 0.10.0-alpha.325 — Salons publics des émulateurs sur la fiche du jeu (23 novembre 2026)
- Nouveau (demande du 22/11) : la fiche d'un jeu propose « Voir les salons publics » de son émulateur, filtrés sur ce jeu.
  - Sources : RetroArch (liste publique de libretro, par empreinte CRC du jeu et par cœur), Eden (salons publics de son service, par identifiant du jeu Switch), Dolphin (sessions publiques, par identifiant du disque) et PPSSPP (serveurs ad hoc publics).
  - Présentation identique à la liste des serveurs de GameDeck : pastilles de couleur selon le remplissage (ouvert, presque plein à 75 %, complet), une pastille grise et la ligne atténuée pour un salon non rejoignable (mot de passe, autre jeu, relais).
  - Filtres qui changent de valeur à chaque appui sur A (jeu, places, non rejoignables, tri), retenus par jeu, et 60 salons au plus.
- A sur un salon le rejoint par le même chemin qu'une partie DeckLink : RetroArch se connecte à l'hôte, Eden entre seul dans le salon, PPSSPP prend le serveur ad hoc choisi pour cette partie seulement.
- Sécurité : la liste n'est chargée qu'à la demande (une minute de cache, taille et durée bornées), sans rien envoyer sur le joueur. Les adresses restent dans le plugin, et un salon est relu dans la liste publique au moment de le rejoindre. Une adresse privée n'est jamais rejointe depuis une liste publique.
- Pas encore : rejoindre une session Dolphin publique (code de traversée), un salon RetroArch derrière le relais de libretro, un salon protégé par un mot de passe ; Azahar n'a pas de liste publique.

## 0.10.0-alpha.324 — Azahar : la boîte de mise à jour est vraiment fermée avant le salon (23 novembre 2026)
- Corrigé (vu sur la console de test avec alpha.323) : la boîte « Update Available » d'Azahar ne répond ni à la demande de fermeture ni à Échap (elle n'a que « Yes » et « Ignore »). ROMDeck la notait fermée alors qu'elle restait devant le jeu. ROMDeck vérifie maintenant après chaque essai que la boîte a disparu. Pour cette boîte seulement, il appuie sur Entrée, qui choisit son bouton par défaut « Ignore ». Une autre boîte qui resterait ouverte ne reçoit aucune touche, et le salon n'est pas rejoint (« restée ouverte »).

## 0.10.0-alpha.323 — Salons Azahar : la boîte de mise à jour et la fenêtre du salon ne bloquent plus le jeu (22 novembre 2026)
- Corrigé (vu sur la console de test) : avec Azahar en AppImage, la boîte « Update … for Azahar is available » s'ouvre devant le jeu à chaque lancement. Le raccourci de ROMDeck y partait, et le salon n'était jamais rejoint ; la manette ne fermait pas la boîte. Avant d'entrer dans le salon, ROMDeck ferme maintenant les boîtes de dialogue d'Azahar comme le bouton de fermeture de leur fenêtre (ici « Ignore »), sans toucher à la fenêtre du jeu. Le réglage d'Azahar n'est pas modifié.
- Corrigé (vu sur la machine de test) : la fenêtre du salon d'Azahar (« … (1/8 members) - connected ») et la boîte « Direct Connect » restaient devant le jeu, car Azahar ignore Échap. Elles sont fermées par la même demande de fermeture ; le joueur reste dans le salon (« Connected » dans la barre d'état d'Azahar).

## 0.10.0-alpha.322 — Salons Eden et Azahar par Internet, à travers DeckLink (22 novembre 2026)
- Nouveau (demande : « à travers DeckLink Internet aussi, sur tout ») : un ami qui n'est pas sur le même réseau rejoint un salon Eden (Switch) ou Azahar (3DS) hébergé par ROMDeck à travers le tunnel chiffré de DeckLink (0.6.58). Les champs « Direct Connect » de l'émulateur reçoivent le bout local du tunnel (127.0.0.1 et son port), et ROMDeck entre dans le salon tout seul comme sur le réseau local. Le salon porte tout le jeu sans fil local : un seul tunnel par ami suffit.
- Non vérifié entre deux consoles à la publication : vérifié par les tests (chemin complet du tunnel, dans les deux sens).

## 0.10.0-alpha.321 — PSP : partie ad hoc hébergée par ROMDeck et rejointe par DeckLink (22 novembre 2026)
- Nouveau (demande : refaire par DeckLink la partie PSP jouée à la main) : « Héberger une partie en réseau » marche aussi pour un jeu PSP lancé avec PPSSPP. Le PPSSPP de l'hôte sert de serveur ad hoc. La partie est annoncée à DeckLink dès que ce serveur écoute (TCP 27312), et l'ami la rejoint par « Rejoindre » avec le même fichier.
- PPSSPP n'a pas d'option de lancement pour cela : ROMDeck écrit, pour cette partie seulement, quatre réglages de `ppsspp.ini` [Network] (WLAN, serveur ad hoc chez l'hôte, adresse de l'hôte chez tous, première connexion forcée). Ce sont les réglages qui ont marché à la main entre deux consoles de test (Street Fighter Alpha 3 MAX). Les valeurs du joueur sont notées avant, puis remises quand PPSSPP s'arrête. Une valeur changée entre-temps par le joueur reste la sienne.
- Réseau local seulement pour l'instant : l'ad hoc de PPSSPP relie aussi les joueurs entre eux, en direct ; le passage par le tunnel de DeckLink reste à faire.

## 0.10.0-alpha.320 — 3DS : salons Azahar hébergés par ROMDeck et rejoints par DeckLink (22 novembre 2026)
- Nouveau (demande : « d'autres consoles aussi ») : « Héberger une partie en réseau » pour un jeu 3DS lancé avec Azahar ouvre le serveur de salon d'Azahar (`azahar-room`, UDP 24872, réseau local) et l'annonce à DeckLink. Une fois le jeu démarré, ROMDeck entre lui-même dans le salon, chez l'hôte comme chez l'ami qui rejoint depuis DeckLink, sans clavier. Ensuite, le jeu local du jeu voit les autres consoles.
- Azahar se règle autrement qu'Eden : son raccourci « Direct Connect to Room » par défaut (« Ctrl+Shift ») n'a pas de touche, ROMDeck en pose un (Ctrl+J) au moment d'un salon. Le bouton Connect n'est pas celui par défaut de la fenêtre, ROMDeck l'atteint au clavier émulé. Le pseudo est le nom de la console émulée.
- Corrigé : le serveur de salon d'Azahar est la même application Flatpak qu'Azahar, et le lanceur refusait le jeu (« org.azahar_emu.Azahar est déjà ouvert »). Le serveur de salon n'est plus compté comme l'émulateur en cours. Il est arrêté avec le jeu, sandbox compris.
- Vérifié sur la machine de test (Azahar 2126.2, Mario Party: Star Rush) : salon ouvert par « Héberger », « Azahar : salon rejoint » 17 s après le lancement, DeckLink annonce « Session multijoueur ROMDeck vérifiée ». L'essai à deux consoles reste à faire (le jeu doit être sur la console de test).
- Fiabilité : une fiche de salon devenue périmée (serveur arrêté ailleurs) est effacée.

## 0.10.0-alpha.319 — Salons Eden : « Connexion au salon perdue » ne bloque plus le jeu (22 novembre 2026)
- Corrigé (console de test, invité de Zombie Army Trilogy) : quand l'hôte quittait, Eden affichait « Connection to room lost. Try to reconnect. — OK » par-dessus le jeu, et ni A ni B de la manette ne la fermaient (il fallait Entrée au clavier). Après une entrée dans un salon, ROMDeck surveille maintenant les fenêtres d'Eden de ce jeu tant qu'il tourne : il ferme lui-même ce message (titre « Error », OK seul) et le note dans `netplay-data/eden-join.log`. Seules les fenêtres du processus Eden du jeu sont touchées.
- Vérifié sur la machine de test (Duck Game, salon hébergé par ROMDeck, serveur de salon coupé) : message fermé en quelques secondes, jeu intact.

## 0.10.0-alpha.318 — Une partie hébergée est annoncée à DeckLink même quand le salon écoute avant le jeu (22 novembre 2026)
- Corrigé (machine de test, Zombie Army Trilogy) : le salon d'Eden écoutait avant que le jeu compte comme « en cours ». L'unique annonce de ROMDeck partait alors sans « en cours », DeckLink l'ignorait et gardait « aucune session active vérifiée » : l'ami voyait « Non rejoignable ». ROMDeck n'annonce maintenant la partie qu'une fois le jeu en cours et la session vérifiée, et réessaie jusque-là (pendant la durée de veille habituelle).
- Vérifié entre deux consoles de test : **premier jeu Switch en sans fil local entre deux consoles**, Zombie Army Trilogy, rejoint par DeckLink à la manette seule. L'ami entre dans le salon Eden sans clavier, trouve la partie de l'hôte dans « Partie locale », et les deux joueurs jouent la même mission. Journaux d'Eden : point d'accès créé chez l'hôte, connexion et synchronisation chez l'invité.

## 0.10.0-alpha.317 — Salons Eden rejoignables par DeckLink ; « Enregistrer puis lancer » ne reste plus muet (22 novembre 2026)
- Corrigé : un salon Eden hébergé par ROMDeck n'était jamais annoncé, et DeckLink disait « Non rejoignable » (Duck Game, Trine 4 entre deux consoles de test). Eden se lance par `Eden.AppDir/AppRun` ; le lanceur cherchait « eden » dans le nom de l'exécutable et ignorait la demande d'hôte. Vérifié : session publiée, puis « Rejoindre » par DeckLink réussi deux fois depuis la console de test, à la manette seule, avec « Eden : salon rejoint » sans clavier (jonction automatique côté invité d'alpha.312).
- Corrigé : Eden démarre en mode avion, sans interface réseau, et le multijoueur des jeux ne répondait pas. Quand le joueur héberge ou rejoint un salon, ROMDeck coupe le mode avion d'Eden et choisit l'interface de la route par défaut (`[Services]`).
- Corrigé : « Enregistrer puis lancer » s'arrêtait sur « configuration globale déjà préparée pour un autre jeu », sans issue à la manette. Si cet autre jeu ne tourne pas, ROMDeck restaure d'abord sa configuration d'origine (sauvegarde), puis prépare le jeu demandé. Un fichier modifié à la main depuis reste refusé. Vérifié sur la machine de test : Duck Game lancé alors que Trine 4 tenait la configuration d'Eden.
- Corrigé (console de test, défaut A) : la fenêtre de lancement ne se ferme plus tant que Steam n'a pas réellement démarré le jeu. Si rien ne démarre en 20 s, elle le dit et propose la suite (page Steam, diagnostic).
- Mesuré : Trine 4 n'a pas de sans fil local ; son multijoueur est le jeu en ligne de Nintendo (erreur 2306-0520 sous Eden).

## 0.10.0-alpha.316 — Raccourci Steam : un jeu homonyme d'un autre plugin ne bloque plus le lancement (22 novembre 2026)
- Corrigé (console de test, « Rogue Heroes: Ruins of Tasos » sur Switch) : l'auteur a le même jeu en version PC, avec un raccourci Steam créé par un autre plugin. ROMDeck refusait de créer le sien (« raccourci externe exact »), et « Enregistrer puis lancer » ne lançait rien. ROMDeck regarde maintenant ce que lance le raccourci homonyme. S'il lance un émulateur ou ROMDeck, c'est ce jeu : le lien est proposé, pas de doublon. Sinon c'est un autre jeu : ROMDeck ajoute son propre raccourci, nommé avec la console (« Rogue Heroes: Ruins of Tasos (Switch) »), pour que personne ne les confonde.
- Corrigé : « Ajouter à Steam » restait grisé, donc inaccessible à la manette, dès qu'un raccourci homonyme existait. Il est actif et s'appelle « Ajouter à Steam (raccourci séparé) ».
- Non vérifié sur la console de test à la publication ; vérifié par tests.

## 0.10.0-alpha.315 — Switch : la borne des clés prend le plus récent paquet de clés (22 novembre 2026)
- Corrigé (machine de test, Trine 4) : le firmware choisi d'office était le 21.0.0. ROMDeck lisait la version du premier paquet de clés de GameSourceHub (20.4.0) au lieu de la plus récente (22.5.0), et bornait le firmware trop bas. La borne prend maintenant la plus récente des versions de clés proposées. Le job lancé avec ce mauvais choix a été annulé avant tout remplacement : le firmware de Ryubing est intact.
- Corrigé : quand un firmware ou des clés sont réimportés dans un autre émulateur, la fiche locale de ROMDeck n'en notait pas le changement (« ryujinx » restait inscrit pour un import dans Eden). L'émulateur suit maintenant le dernier import.
- Vérifié sur la machine de test avec GameDeck rc672 (défaut GameDeck 11) : ROUNDS lancé avec un préfixe neuf, le correctif réseau du jeu n'ouvre plus de terminal ; le jeu passe par l'`xdg-open` de GameDeck et arrive à son menu.

## 0.10.0-alpha.314 — Switch : firmware et clés importés dans Eden, le firmware le plus récent que les clés couvrent (22 novembre 2026)
- Nouveau : ROMDeck importe le firmware et les clés que sert GameSourceHub directement dans Eden : `keys/prod.keys`, et le firmware en fichiers NCA dans `nand/system/Contents/registered`. Il suit pour cela le contrat d'import propre à Eden publié par GameSourceHub (`emulator_firmware_import:eden:v1`, `user_keyfile_import:eden:v1`). Les prérequis vont dans l'émulateur du jeu : Eden, ou Ryubing s'il est choisi. Jusqu'ici, tout passait par Ryubing en Flatpak, absent de la console de test.
- L'ancien firmware n'est jamais effacé : il est mis de côté (`registered.romdeck-backup-<date>`) avant que le nouveau prenne sa place. Un firmware importé dans Ryubing ne compte plus comme installé pour un jeu lancé avec Eden.
- Consigne de l'auteur (« prends le plus récent que GameSourceHub propose ») : quand un firmware doit être choisi, ROMDeck prend d'office le plus récent, mais seulement parmi ceux que le plus récent paquet de clés de GameSourceHub sait déchiffrer. Mesuré sur la console de test : le firmware 23.5.0 avec des clés 22.5.0 arrêtait Ryubing (« Unable to decrypt NCA section »). Le 22.5.0, lui, démarre.
- Corrigé : après un redémarrage du plugin, le serveur de salon Eden survivait à son jeu. ROMDeck note maintenant son numéro de processus et l'arrête 30 s après la fin du jeu. Un autre processus sous le même numéro n'est jamais touché.
- Corrigé : la fiche disait « prod.keys importé par l'utilisateur » pour des clés venues de GameSourceHub ; elle dit maintenant « prod.keys présent ».
- Vérifié sur la machine de test : firmware 22.5.0 téléchargé (325 Mio) et importé dans Eden en 25 s, soit 238 NCA à plat, l'ancien gardé à côté. Eden relance Duck Game (« Installed firmware: 22.5.0 »).

## 0.10.0-alpha.313 — Switch : firmware et clés par GameSourceHub, sans rien apporter à la main (22 novembre 2026)
- Consigne de l'auteur : « GameSourceHub fournit tout ce qu'il faut pour les consoles ». Pour un jeu Switch, le firmware et les clés manquants sont maintenant pris chez GameSourceHub pendant l'installation du jeu. ROMDeck les télécharge, les vérifie et les importe avec l'adaptateur déjà utilisé par l'onglet Systèmes (Ryubing, puis copie vers Eden en fin d'installation). Les clés passent avant le firmware, dont l'import les exige. Jusqu'ici, le firmware choisi pour un jeu était refusé (« client_adapter_import_required »).
- Le `prod.keys` qu'un jeu déclare « à importer vous-même » est remplacé par un paquet de clés que GameSourceHub sert en téléchargement direct : ceux d'Eden d'abord, le plus récent d'abord. Des clés valides déjà présentes (Eden ou Ryubing) sont gardées et rien n'est téléchargé.
- Corrigé (console de test, 22/11) : le groupe « firmware Switch » (dix firmwares) exigeait un choix alors qu'Eden avait déjà son firmware, que ROMDeck ne comptait pas. Un firmware déjà présent dans Eden ou Ryubing suffit maintenant (« rien à télécharger »). À défaut, ROMDeck prend celui qu'il a déjà installé, sinon le plus récent. Le joueur peut toujours en choisir un autre.
- Si l'import n'est pas possible, la raison s'affiche sous la fiche (par exemple « ryujinx Flatpak compatible non installé »).
- Vérifié sur la machine de test (Mario Kart 8 Deluxe) : le groupe prend d'office le firmware 22.5.0 déjà installé et les clés locales sont reconnues ; plus aucun blocage de prérequis. Le jeu reste bloqué par sa seule source (un site du catalogue, dont les fichiers sont chez deux hébergeurs), voir le lot suivant.

## 0.10.0-alpha.312 — Switch : entrer dans un salon Eden à la manette seule (22 novembre 2026)
- Nouveau (demande) : il n'y a plus de clavier à prendre pour entrer dans un salon Eden. Une fois le jeu démarré, ROMDeck ouvre lui-même « Multijoueur › Connexion directe » (adresse, port et nom déjà remplis), lance la connexion, accepte l'avertissement « Game already running », puis ferme la fenêtre du salon qu'Eden ouvre devant le jeu. Le joueur reste dans le salon et retrouve son jeu. C'est vrai pour l'ami qui rejoint depuis DeckLink comme pour l'hôte, qui entre dans son propre salon.
- Les touches vont uniquement aux fenêtres du processus Eden de ce jeu, par le serveur X (sans bibliothèque ni commande externe). Rien ne part vers une autre application et l'état réel du clavier n'est pas modifié. ROMDeck n'appuie sur rien si la fenêtre du jeu n'apparaît pas. Si le salon refuse la connexion, son message puis la fenêtre « Connexion directe » sont refermés pour rendre le jeu. On peut toujours entrer à la main (Ctrl+C). Le déroulé est noté dans `netplay-data/eden-join.log`.
- Mesuré dans les sources d'Eden : `eden-cli -m` ne crée jamais son membre de salon (`Network::Init()` absent de ce frontend), et la fenêtre Qt n'a aucune option pour rejoindre au démarrage. La fenêtre « Connexion directe » est donc le seul chemin.
- Vérifié sur la machine de test (Eden nightly 1848b23121, Mario Strikers: Battle League, salon ouvert par « Héberger ») : « Eden : salon rejoint » 17 s après le lancement, sans aucune touche ; le jeu reste au premier plan et la console est dans le salon (« 1/8 members - connected »). Le côté invité entre deux consoles reste à vérifier : il n'y a pas encore de jeu Switch commun à la machine de test et à la console de test.

## 0.10.0-alpha.311 — DuckStation : plus de fenêtre de mise à jour par-dessus le jeu (22 novembre 2026)
- Corrigé (machine de test, « 1 On 1 ») : DuckStation ouvrait « Update Available » au lancement, par-dessus le jeu, et la manette ne pouvait pas la fermer. Le profil DuckStation de ROMDeck (isolé, préparé par « Configurer les manettes ») ne vérifie plus les mises à jour au démarrage ; les réglages propres du joueur ne sont pas touchés. Les profils préparés avant cette version sont à préparer de nouveau. Vérifié sur la machine de test : le jeu démarre directement.
- Vérifié sur la console de test par GameDeck : « Enregistrer puis lancer » relance le jeu avec alpha.310 (Mario Kart 8 Deluxe, 2 joueurs), et Eden v0.2.1 entre dans le salon Eden ouvert par la machine de test (nightly).

## 0.10.0-alpha.310 — écran « Configurer les joueurs » : trois régressions de la console de test (22 novembre 2026)
- Corrigé : « 1 manette(s) détectée(s) » avec deux manettes (deux consoles de test). Chromium ne montre une manette dans `navigator.getGamepads()` qu'après un appui ; la liste de Steam (`ControllerStore`) passe maintenant en premier.
- Corrigé : une erreur pendant « Enregistrer puis lancer » s'écrivait sur la page, derrière la fenêtre de lancement, et le joueur ne voyait rien. La fenêtre affiche maintenant elle-même le message de l'action et ses erreurs. Sur machine de test, le lancement réussit, y compris quand le raccourci Steam doit être recréé ; la cause de l'échec sur la console de test se lira dans ce message.
- Corrigé : après « Conserver la configuration actuelle » (carte de droite), « bas » restait sur la carte, et « Lancer sans modifier » n'était pas atteignable. Faute de commande alignée dessous, « bas » va maintenant à la plus proche (vérifié au pad sur la machine de test).

## 0.10.0-alpha.309 — Switch : salons Eden par ROMDeck et DeckLink (22 novembre 2026)
- Nouveau : « Héberger une partie en réseau » pour un jeu Switch lancé avec Eden ouvre **le serveur de salon d'Eden** sur la console (UDP 24872, salon privé du réseau local), l'annonce à DeckLink dès qu'il écoute, et l'arrête quand le jeu se ferme.
- Nouveau : chez l'hôte comme chez l'ami qui rejoint depuis DeckLink, ROMDeck remplit les champs de « Multijoueur › Connexion directe » d'Eden : adresse (la console elle-même pour l'hôte, l'hôte pour l'ami), port et nom Steam. Dans le jeu : **Ctrl+C**, puis « Connexion », puis « OK » ; ensuite le mode sans fil local du jeu voit les autres consoles.
- Mesuré : `eden-cli --multiplayer` ne rejoint pas de salon (« Could not access RoomMember », dans la nightly 1848b23121 comme dans la v0.2.1) ; seule la fenêtre Qt d'Eden le fait. Eden avertit qu'entrer dans un salon pendant le jeu est déconseillé ; l'entrée réussit tout de même.
- Vérifié sur la machine de test : salon ouvert par ROMDeck, Mario Strikers: Battle League lancé, connexion en jeu (« 1/8 members - connected »), puis « Quick Battle › Local Wireless » crée une salle. L'essai entre deux consoles attend le jeu sur la console de test.
- La version d'Eden non lue ne bloque plus l'invitation : le salon refuse lui-même une version incompatible.

## 0.10.0-alpha.308 — Dolphin en réseau par DeckLink : manettes et pseudo sans préparation (22 novembre 2026)
- Vérifié entre deux consoles de test : la partie Dolphin hébergée sur la machine de test est rejointe depuis DeckLink à la manette, la partie démarre des deux côtés, et le joueur 2 de la console de test change son camion en Versus, vu sur les deux écrans (18 Wheeler, 11:17 UTC).
- Corrigé : sans profil manettes préparé pour le jeu, le dossier de session de Dolphin n'avait que les réglages par défaut (clavier), et aucune manette n'agissait, ni chez l'hôte ni chez l'invité. La session reçoit maintenant les commandes standard de ROMDeck : manette N sur le port N+1, avec les deux noms d'appareil (la manette elle-même et la manette virtuelle de Steam).
- Corrigé : dans le salon, tout le monde s'appelait « ROMDeck ». L'hôte et l'invité prennent maintenant leur nom Steam (compte le plus récent de `loginusers.vdf`), sans accents : « Léa » devient « Lea ».

## 0.10.0-alpha.307 — compte des manettes juste ; revérifications de la console de test (22 novembre 2026)
- Corrigé (console de test) : « 5 manette(s) détectée(s) » avec deux manettes, malgré alpha.304. L'écran prenait le plus grand de deux comptes, et celui du serveur comptait chaque joystick du noyau : les manettes, leurs jumelles virtuelles de Steam (28de:11ff) et la Pico. Le compte que Steam donne à la page gagne maintenant ; celui du serveur, utilisé seulement quand la page n'en donne pas, laisse de côté les jumelles de Steam et la Pico.
- Vérifié sur la console de test par GameDeck : GameCube à deux manettes sous Steam Input avec alpha.306 (18 Wheeler, le camion du joueur 2 change avec la manette 2).
- Retours GameSourceHub : « 1944: The Loop Master » (arcade) livré avec un jeu de ROMs incomplet pour FBNeo ; Mario Kart 8 Deluxe sans source acquérable (suivi de retour au catalogue).

## 0.10.0-alpha.306 — Dolphin : les manettes répondent aussi sous Steam Input, en local et en réseau (22 novembre 2026)
- Corrigé (console de test, GameCube à deux manettes : aucune manette n'agissait ; reproduit sur la machine de test en activant Steam Input pour les manettes Xbox) : sous Steam Input, le jeu ne voit que les manettes virtuelles de Steam, et Dolphin nomme un appareil d'après SDL (`SDL_GetGamepadName`) : « Steam Virtual Gamepad », quelle que soit la manette derrière. Les profils de ROMDeck nommaient « Xbox 360 Controller ». Chaque commande du profil vise maintenant les deux appareils (opérateur `|` de Dolphin), puisque ROMDeck prépare le profil avant le jeu, quand les manettes virtuelles n'existent pas encore. Vérifié sur la machine de test avec 18 Wheeler, avec et sans Steam Input : la manette 1 mène au menu, la manette 2 choisit le camion du joueur 2 en Versus. Le salon réseau reprend les mêmes profils.
- Les profils Dolphin préparés avant cette version sont signalés à préparer de nouveau (« Configurer les manettes »).
- Partie en réseau Dolphin : le jeu choisi dans l'onglet « Héberger » est gardé d'une session à l'autre ; à partir de la deuxième fois, l'hôte n'a plus qu'à appuyer sur « Héberger ». La fenêtre de Dolphin se pilote toujours au pavé tactile ou au pointeur.

## 0.10.0-alpha.305 — bibliothèque à la manette ; ancienne mise à jour Switch masquée (22 novembre 2026)
- Corrigé (console de test) : dans la grille de la bibliothèque et de Découvrir, « bas » depuis une carte sans carte dessous (dernière rangée incomplète) sortait vers la pagination ; il va maintenant à la carte la plus proche de la rangée suivante.
- Corrigé (console de test) : « gauche » depuis la première colonne ne monte plus au menu quand le menu est au-dessus du contenu (écran étroit) ; il y va toujours quand le menu est à gauche.
- Corrigé (console de test) : une mise à jour ou un DLC Switch enregistré avant alpha.298 restait une carte de la bibliothèque. Il n'est plus listé ; rien n'est effacé, ni le fichier ni la ligne.
- Vérifié sur la console de test par GameDeck : Eden à deux (alpha.303), chaque manette dirige son joueur dans Mario Kart 8 Deluxe.

## 0.10.0-alpha.304 — Dolphin en réseau par DeckLink (22 novembre 2026)
- Corrigé (console de test) : « 5 manette(s) détectée(s) » avec deux manettes. Dans l'interface de Steam de la console de test, l'API du navigateur ne donne aucune manette, et ROMDeck prenait le plus grand des comptes de plusieurs listes de Steam. Il prend maintenant la liste des manettes que Steam gère (`ControllerStore`), sans la Pico.
- Nouveau : une partie Dolphin hébergée depuis ROMDeck est annoncée à DeckLink dès que Dolphin écoute (Outils › Démarrer NetPlay › Héberger, UDP 2626). « Héberger une partie en réseau » de DeckLink ouvre la même fenêtre que « Ouvrir Dolphin pour jouer en réseau ».
- Nouveau : un ami qui rejoint depuis DeckLink reçoit la fenêtre de Dolphin avec **l'adresse de l'hôte déjà remplie** (Connexion) et ses propres manettes de session ; il n'a plus rien à taper (relevé de la nuit sur la console de test : adresse tapée au clavier). Même vérification que pour RetroArch et Flycast : même fichier (SHA-256), même émulateur, hôte du réseau local. Pas de tunnel Internet pour Dolphin.
- Corrigé : la fenêtre de Dolphin ouverte pour le réseau n'a pas le jeu sur sa ligne de commande, et ROMDeck la croyait fermée : la partie hébergée était effacée au lieu d'être annoncée. Le dossier de session du jeu suffit maintenant à la reconnaître. Vérifié sur la machine de test : 18 Wheeler hébergé depuis la fenêtre de Dolphin, salon annoncé (« Partie en réseau ouverte », UDP 2626 vérifié).

## 0.10.0-alpha.303 — Switch (Eden) : le profil vise les manettes que Steam donne au jeu (22 novembre 2026)
- Corrigé (console de test, Mario Kart 8 Deluxe à deux) : quand Steam Input enveloppe les manettes, Eden lancé par Steam ne voit que les manettes virtuelles de Steam (28de:11ff), mais ROMDeck préparait le profil avec l'identifiant des manettes physiques : aucune manette n'agissait. SDL cache ces manettes virtuelles à tout programme que Steam n'a pas lancé, dont le serveur de ROMDeck. ROMDeck les demande maintenant à SDL (`SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD`, le réglage que Steam donne à ses jeux) le temps de préparer un profil Eden. Sur une console où Steam laisse les manettes telles quelles (machine de test), rien ne change. Non vérifié en jeu sur la console de test à la publication.

## 0.10.0-alpha.302 — 4 joueurs : le remappage réécrit par RetroArch reste reconnu (22 novembre 2026)
- Corrigé : RetroArch réécrit à la fermeture du jeu le remappage qu'il a chargé (`remap_save_on_exit`, actif par défaut), en ajoutant ses propres valeurs autour de la ligne de ROMDeck. ROMDeck y voyait une modification du joueur : le profil passait « modifié » et ne pouvait plus être restauré ni préparé de nouveau (machine de test, Mega Bomberman, juste après alpha.301). Le profil reste reconnu tant que la ligne de l'adaptateur (Team Player, Super Multitap) est là, une seule fois, et que le fichier ne contient que des réglages RetroArch.

## 0.10.0-alpha.301 — 4 joueurs Mega Drive/SNES : l'adaptateur est enfin branché ; relevés de la console de test (22 novembre 2026)
- Corrigé (Mega Bomberman, deux consoles de test, cause lue dans le journal de RetroArch) : le remappage qui branche **Team Player** (Mega Drive) ou le **Super Multitap** (Super Nintendo) était écrit dans `<config>/remaps`, un dossier que RetroArch ne lit pas : il lit `input_remapping_directory` de son `retroarch.cfg`, par défaut `<config>/config/remaps`. Sans adaptateur, le jeu affichait quatre joueurs mais le vert répétait le joueur 1 et les manettes 3 et 4 ne pilotaient personne, en local comme en réseau. ROMDeck lit maintenant ce dossier dans la configuration de RetroArch. **Les jeux préparés à plus de deux joueurs avec alpha.297 à 300 sont à préparer de nouveau** (« Configurer les manettes »).
- Corrigé : après « Confirmer le retrait Steam », plus rien n'avait le focus (la fenêtre et le bouton « Retirer de Steam » disparaissent) ; « Ajouter à Steam » le prend maintenant.
- Corrigé : le sélecteur de fichiers de Decky présente un lien vers un dossier (`~/Applications` d'EmuDeck) comme un fichier ; A le choisissait comme émulateur au lieu d'y entrer. ROMDeck vérifie ce qui a été choisi et, pour un dossier, rouvre le sélecteur dedans.
- Corrigé : « Détecter et configurer automatiquement » enregistrait le profil sans l'afficher ; la page disait « Aucun profil enregistré » jusqu'à ce qu'on la rouvre. Le profil s'affiche tout de suite.
- « Préparer l'installation automatique » explique maintenant le choix grisé (✓) : l'émulateur est déjà sur la console, rien à installer, « Détecter et configurer automatiquement » l'utilise.
- La désinstallation appelée hors de l'écran de ROMDeck dit que le retrait du raccourci Steam revient à l'appelant (`steamRemovalBy`) et donne son identifiant (`steamAppId`) : le serveur de ROMDeck n'a pas accès à Steam.

## 0.10.0-alpha.300 — 4 joueurs en réseau : les réglages de session arrivent enfin à RetroArch (22 novembre 2026)
- Corrigé (Mega Bomberman à 4, deux consoles de test, cause trouvée sur la commande réelle) : RetroArch ne garde que la **dernière** option `--appendconfig`. Dès qu'un profil manettes était préparé, la commande en portait deux, et RetroArch laissait tomber la première : le fichier système de ROMDeck (dossier BIOS, sauvegardes) et la demande de places en réseau ajoutée à ce fichier. L'invité ne demandait donc jamais les places 3 et 4, et l'hôte ne gardait que la place 1. Les fichiers sont maintenant joints en une seule option, dans l'ordre : système, profil manettes, réseau.

## 0.10.0-alpha.299 — 4 joueurs en réseau : l'invité demande les places libres (22 novembre 2026)
- Corrigé (Mega Bomberman à 4, deux consoles de test) : RetroArch attribue des **places** de l'hôte, pas les manettes de l'invité, et refuse toute demande qui inclut une place déjà prise. L'invité demandait les places 1 et 2, déjà à l'hôte : il n'en recevait qu'une, et sa deuxième manette ne jouait personne. L'hôte annonce maintenant combien de places il garde pour ses joueurs (session DeckLink), et l'invité demande les suivantes (3 et 4 quand l'hôte a deux joueurs). Il faut DeckLink 0.6.54 des deux côtés.

## 0.10.0-alpha.298 — Dolphin en réseau avec tes manettes ; relevés de la console de test (22 novembre 2026)
- Corrigé : en partie en réseau, Dolphin ignorait le profil manettes préparé par ROMDeck (il ne lit que sa configuration générale) ; la manette ne faisait rien. « Ouvrir Dolphin pour jouer en réseau » donne maintenant à Dolphin un dossier de session (`-u`) dont la configuration des manettes est celle du jeu ; les deux consoles partent aussi des mêmes réglages.
- Corrigé : une mise à jour ou un DLC Switch (identifiant se terminant par autre chose que 000, par exemple `…800`) n'apparaît plus comme un jeu ; le lancer donnait « Game updates cannot be loaded directly ».
- Corrigé : « Restaurer la configuration précédente » remet les lignes d'origine telles quelles (le fichier d'Eden revenait avec `clé = valeur` au lieu de `clé=valeur`).
- Corrigé : le nombre de manettes détectées comptait chaque manette deux fois quand Steam les enveloppe (7 au lieu de 3) ; seules les manettes que le jeu verra sont comptées.
- Corrigé : avec l'adaptateur multijoueur (alpha.297), le profil limitait RetroArch au nombre de manettes locales (`input_max_users`) : en réseau, l'autre console n'avait plus de place. Le profil ouvre maintenant toutes les places de l'adaptateur (4 avec Team Player, 5 avec le Super Multitap).
- La fenêtre de lancement met « Enregistrer puis lancer » avant « Enregistrer ce profil manettes » ; « Réparer les prérequis » s'appelle « Ouvrir les réglages … pour corriger » (il ouvre les réglages de la console, il ne répare rien seul).

## 0.10.0-alpha.297 — jusqu'à 4 joueurs par console, en ligne aussi (RetroArch) (22 novembre 2026)
- Nouveau : pour un jeu Mega Drive ou Super Nintendo à plus de deux joueurs, ROMDeck branche l'adaptateur multijoueur de la console : **Team Player** (Genesis Plus GX, joueurs 1 à 4) ou **Super Multitap** (Snes9x, joueurs 2 à 5). La fiche l'annonçait déjà (« jusqu'à huit joueurs avec Team Player », « cinq avec le Super Multitap ») sans rien configurer. RetroArch n'applique ce type de manette que depuis un remappage du jeu : ROMDeck l'écrit, le vérifie et le range avec le profil quand tu restaures ; un remappage que tu as fait toi-même n'est jamais écrasé. Le choix suit la capacité du jeu, pas le nombre de manettes branchées, pour que les deux consoles d'une partie en réseau déclarent le même adaptateur.
- Nouveau : en partie en réseau RetroArch, chaque manette préparée pour le jeu sur cette console demande sa place (`netplay_request_device_pN`). Auparavant une console n'amenait qu'une manette, même avec deux joueurs à côté.

## 0.10.0-alpha.296 — Flycast en réseau : mêmes réglages des deux côtés (22 novembre 2026)
- Corrigé : les réglages de Flycast (`emu.cfg` : périphériques branchés, cartes mémoire créées, axes analogiques envoyés) font partie de l'état comparé entre les deux consoles. Pour une partie en réseau, Flycast reçoit aussi un dossier de réglages de session, vide : les deux consoles partent des réglages par défaut de Flycast. Tes réglages habituels reviennent au lancement suivant.

## 0.10.0-alpha.295 — Flycast en réseau : les cartes mémoire aussi dans le dossier de session (22 novembre 2026)
- Corrigé : le fichier de réglages de Flycast peut envoyer les cartes mémoire VMU et les états ailleurs (sur la machine de test : `~/Emulation/saves/flycast`). Une carte déjà utilisée d'un côté suffisait à faire échouer la vérification entre les deux consoles. Pour une partie en réseau, ces deux dossiers sont aussi ceux de la session.

## 0.10.0-alpha.294 — Flycast en réseau : le dossier de session est vraiment utilisé (22 novembre 2026)
- Corrigé : Flatpak impose son propre `XDG_DATA_HOME` dans le bac à sable, quel que soit `--env` : Flycast continuait de lire la mémoire du jeu dans son dossier habituel, et la vérification entre les deux consoles échouait encore. Le dossier de session passe maintenant par `env` au lancement de Flycast, comme pour RPCS3. Vérifié sur la machine de test : Flycast cherche son état dans le dossier de session.

## 0.10.0-alpha.293 — Flycast en réseau par Flatpak démarre de nouveau (22 novembre 2026)
- Corrigé : en alpha.292, le dossier de données de session était aussi donné à la commande `flatpak` elle-même, qui ne trouvait plus son installation (« app/org.flycast.Flycast … not installed ») : Flycast ne démarrait pas en partie en réseau. Le dossier n'est maintenant donné qu'à l'émulateur (`--env` pour un Flatpak). Vérifié sur la machine de test : l'hôte reste en attente sur UDP 19713.

## 0.10.0-alpha.292 — Flycast en réseau : les deux consoles partent du même état (22 novembre 2026)
- Corrigé (deux consoles de test) : une partie Flycast en réseau s'arrêtait au bout de 3 s chez l'invité (« Peer verification failed »). Flycast compare entre les deux consoles le jeu, le BIOS et la mémoire sauvegardée du jeu (NVMEM, EEPROM) : la console qui avait déjà joué au jeu avait une mémoire différente. Pour une partie en réseau seulement, ROMDeck donne à Flycast un dossier de données vide, à lui ; tes sauvegardes ne sont pas touchées et servent de nouveau au lancement suivant.

## 0.10.0-alpha.291 — le Pico ne compte plus parmi les manettes ; ton nom dans le NetPlay de Dolphin (22 novembre 2026)
- Corrigé (relevé de la console de test) : le Raspberry Pi Pico, déjà ignoré par les émulateurs depuis alpha.290, était encore compté par ROMDeck (« 3 manette(s) détectée(s) » au lieu de 2) et pouvait recevoir une place de joueur. Il est retiré du compte, de la liste des manettes et du test des boutons.
- La fenêtre NetPlay de Dolphin ouverte par ROMDeck porte ton nom Steam au lieu de « ROMDeck ».

## 0.10.0-alpha.290 — un appareil USB qui n'est pas une manette n'est plus pris pour la manette 1 (22 novembre 2026)
- Corrigé (vu sur la console de test, demande « faut pas la prendre en compte ») : un Raspberry Pi Pico branché en USB (2e8a:00c0) était pris par les émulateurs pour une manette, et passait avant celle du joueur. Le lanceur de ROMDeck l'ajoute à la liste des appareils que SDL doit ignorer, à la suite de celle que Steam donne déjà, pour les émulateurs installés directement comme pour les Flatpak.
- Corrigé : le nom d'un jeu Switch gardait des restes du nom de fichier quand l'identifiant de titre avait perdu son crochet (« SUPER BOMBERMAN COLLECTION v01002D4023E52000] ») ou quand le nom du site était écrit avec une espace (« Mario Strikers Battle League (nsw2u xyz) »). Vaut pour les jeux ajoutés désormais ; les raccourcis Steam déjà créés ne sont pas renommés.
- Nouveau : **« Ouvrir Dolphin pour jouer en réseau »** sur la fiche d'un jeu GameCube ou Wii. Dolphin ne règle ses parties en réseau que dans sa fenêtre : ROMDeck l'ouvre (sans lancer le jeu), avec le dossier du jeu dans sa liste et le réseau réglé pour cette session (connexion directe, port 2626, ton pseudo). Outils › Démarrer NetPlay, puis Héberger ou Connexion. Cette fenêtre demande le pavé tactile ou une souris ; le lancement suivant redevient un lancement normal.

## 0.10.0-alpha.289 — Eden : le joueur 2 est vraiment branché (21 novembre 2026)
- Corrigé : Eden lit un réglage marqué « valeur par défaut » (`\default=true`) à sa valeur par défaut, quoi qu'il y ait d'écrit. Un fichier de configuration neuf contient `player_1_connected\default=true`, et le joueur 2 n'est pas connecté par défaut : le profil à deux manettes de ROMDeck écrivait « joueur 2 connecté » sans effet. Le profil Eden passe en version 3 et retire cette marque sur chaque réglage qu'il écrit. Eden la remet en se fermant sur les valeurs égales au défaut : ROMDeck la remet aussi avant chaque lancement, comme « joueur N connecté ». Un profil de version 2 reste reconnu.
- Vérifié sur la machine de test (Mario Strikers Battle League, deux manettes) : Eden branche maintenant le joueur 2 (« Npad connected 1 » dans son journal), et la deuxième manette répond quand elle est liée au joueur 1. Reste ouvert : le jeu ne compte encore qu'une manette à l'écran « Single Console » ; la cause est dans la présentation du joueur 2 au jeu par Eden, pas dans le lien de la manette.

## 0.10.0-alpha.288 — sortir d'un profil manettes modifié ; l'entrée du menu Steam survit aux rechargements (21 novembre 2026)
- Corrigé (vu sur la console de test) : quand le fichier de manettes d'un émulateur avait été modifié après la préparation par ROMDeck, tout était refusé — préparer, restaurer, lancer, même avec « Conserver la configuration actuelle » — et les boutons de la fiche étaient grisés. Nouveau bouton **« Garder mes réglages manettes »** sur la fiche et dans la fenêtre de lancement : ROMDeck laisse le fichier tel quel, oublie son profil pour ce jeu (la copie d'avant sa première écriture reste dans `controller-backups`) et le jeu se lance avec ces réglages. « Configurer et jouer » peut ensuite refaire un profil ; « Restaurer » remettra alors le fichier gardé.
- Corrigé : un profil PSP préparé avant alpha.287 (première manette seule) était jugé « déjà enregistré » : « Enregistrer puis lancer » ne le remplaçait pas, il fallait d'abord Restaurer. Le profil PSP passe en version 2 ; un profil de version 1 reste reconnu et restaurable, et « Enregistrer » le remplace directement.
- Menu du bouton Steam : la garde d'alpha.287 reprend sa couche à travers un crochet remplaçable. Après un rechargement de ROMDeck, une couche enterrée sous celle d'un autre plugin est reprise par la nouvelle instance au lieu de rester muette ; désactivée, elle laisse passer le menu. Chaîne suivie jusqu'à 4 096 niveaux (433 mesurés sur la console de test avant la correction).

## 0.10.0-alpha.287 — PSP : toutes les manettes répondent ; l'entrée du menu Steam ne se réemballe plus (21 novembre 2026)
- Corrigé : le profil PSP ne liait que la première manette vue par PPSSPP. Sur la console de test, un autre périphérique USB (un Raspberry Pi Pico) était cette « première manette » et la manette du joueur venait en second : Bomberman ne répondait à rien. Chaque emplacement de manette de PPSSPP (10 à 13) reçoit maintenant les mêmes commandes (la PSP n'a qu'un joueur). Un profil préparé avant cette version reste reconnu : « Configurer et jouer via Steam » le remplace par le nouveau.
- Corrigé : GameDeck, ROMDeck et maintenant DeckLink ajoutent chacun leur entrée au menu du bouton Steam en emballant le même composant de Steam. ROMDeck ne vérifiait que le sommet de la chaîne : quand un autre plugin s'emballait par-dessus, ROMDeck se réemballait au-dessus de lui au contrôle suivant (toutes les 15 s), l'autre aussi, sans fin — la chaîne grandissait et chaque ouverture du menu la parcourait en entier. ROMDeck retrouve maintenant son emballage n'importe où dans la chaîne et ne s'ajoute plus.

## 0.10.0-alpha.286 — les manettes répondent dans les jeux PSP, et un jeu PSP se relance (21 novembre 2026)
- Corrigé : sous Steam en mode jeu, les émulateurs qui lisent les manettes par SDL (PPSSPP notamment) n'en recevaient aucune quand leur fenêtre n'avait pas le focus : un jeu PSP restait figé sur son premier écran. ROMDeck autorise maintenant les événements de manette en arrière-plan pour l'émulateur qu'il lance, et pour lui seul (y compris dans les Flatpak).
- Corrigé : PPSSPP réécrit son fichier de commandes en se fermant (ses valeurs par défaut ajoutées, le commentaire de ROMDeck retiré) ; le lancement suivant était refusé (« Le profil manettes a été modifié… »). Seules les touches posées par ROMDeck comptent désormais ; une touche réellement changée est toujours refusée.
- Vérifié sur la machine de test : Bomberman (PSP) répond à la manette jusqu'au menu « Battle Game », et ouvre un groupe ad hoc (« Host a Group (UMD vs UMD) », en attente de joueurs). Raccourci Steam créé automatiquement après l'acquisition (fonction d'alpha.281).

## 0.10.0-alpha.285 — les manettes répondent dans les jeux GameCube et Wii (21 novembre 2026)
- Corrigé : sous Steam en mode jeu (gamescope), la fenêtre de Dolphin n'a pas le « focus » des entrées, et Dolphin ignorait toutes les manettes, joueur 1 compris : un jeu GameCube ou Wii restait sur son écran titre. ROMDeck lance maintenant Dolphin avec la saisie en arrière-plan, pour cette partie seulement (la configuration du joueur n'est pas modifiée).
- Vérifié sur la machine de test avec deux manettes : 18 Wheeler (GameCube) passe l'écran titre avec la manette 1, et dans le mode Versus la manette 2 choisit son camion (« 2P »). Même essai sur Xbox (xemu, 007 Agent Under Fire) : la manette 2 fait passer l'écran titre.
- Essais de jeu à plusieurs (suite) : sur Switch avec Eden, le joueur 1 répond ; la prise en compte du joueur 2 reste à confirmer. Ryubing 1.3.3 n'ouvre pas Mario Strikers sur la machine de test.

## 0.10.0-alpha.284 — « ROMDeck Store » dans le menu Steam (21 novembre 2026)
- Demande : le menu qui s'ouvre avec le bouton Steam de la manette (Bibliothèque, Magasin…) montre maintenant « ROMDeck Store », comme « GameDeck Store ». L'entrée est activée par défaut, y compris pour les installations existantes (une seule fois) ; Réglages › Steam permet toujours de la retirer, et ce choix est gardé.
- Ordre stable avec GameDeck : « ROMDeck Store » se place après « GameDeck Store » quand il est là, sinon après « Bibliothèque », quel que soit le plugin chargé en premier. ROMDeck n'ajoute que sa propre entrée et ne touche pas aux autres.
- Vérifié sur la machine de test : « ROMDeck Store » apparaît sous « Library » après la mise à jour.

## 0.10.0-alpha.283 — un jeu Switch à plusieurs manettes ne se bloque plus après sa première partie (21 novembre 2026)
- Corrigé : après une partie d'un jeu Switch préparé pour plusieurs joueurs avec Eden, le lancement suivant était refusé (« Le profil manettes a été modifié depuis sa préparation »), et préparer à nouveau ou revenir en arrière était refusé aussi : le jeu restait bloqué. Cause : quand le jeu se ferme, Steam retire les manettes avant qu'Eden enregistre sa configuration, et Eden écrit que le joueur 2 est débranché (`player_1_connected=false`). ROMDeck remet maintenant cette seule valeur au lancement, à l'ouverture de la fiche et avant de préparer ou de revenir en arrière ; toute autre modification de ses réglages de manette est toujours refusée.
- Trouvé pendant les essais de jeu à plusieurs sur la machine de test (Mario Strikers: Battle League, deux manettes). Reste ouvert : en jeu, Eden ne reçoit que la manette du joueur 1 ; le joueur 2 n'est pas encore pris en compte (en cours d'analyse).

## 0.10.0-alpha.282 — une partie ouverte n'est plus annoncée « session inactive » (21 novembre 2026)
- Corrigé : pendant qu'une console héberge une partie vérifiée par ROMDeck, DeckLink affichait chez l'ami « Réseau netplay · session inactive · adaptateur de salon requis ». ROMDeck annonce maintenant « session vérifiée » (et « en cours d'ouverture » tant qu'elle n'est pas confirmée). Vu pendant l'essai S4 avec la console de test (21/11, 18:16), qui a réussi : la console de test a rejoint la partie de la machine de test par le réseau local en 6 s, 10 à 12 ms d'aller-retour.

## 0.10.0-alpha.281 — corrections vues sur la console de test (21 novembre 2026)
Défauts relevés à la manette sur la console de test par GameDeck, à la demande.
- La barre « A Valider · B Retour · LB/RB Onglet · LT/RT Page » ne flotte plus sur le bas de la page : elle est dans l'en-tête, sans le « B Retour » que Steam affiche déjà. L'en-tête est plus bas.
- Le bandeau de confirmation (« … ajoutés à la file ») ne recouvre plus le titre et disparaît seul au bout de 8 s.
- Téléchargements : « À suivre » montre ce qui tourne, ce qui vient de finir (15 min) et les échecs du jour ; les vieux échecs restent dans « À corriger ». Le texte d'introduction est en clair, et l'exception brute (« ValueError… ») n'est plus affichée sur les cartes.
- Après une acquisition, ROMDeck ajoute le jeu à Steam (le bouton de consentement le dit : « + ajouter à Steam » ; réglage activé par défaut ; un raccourci existant n'est jamais modifié). La jaquette du jeu acquis est gardée même si sa fiche n'a pas été ouverte.
- Bibliothèque : A sur « Bibliothèque » amène directement sur le premier jeu. Après un changement d'écran (accueil → Découvrir, choix d'une console, acquisition), la manette retrouve un élément au lieu de rien.
- Fiche : plus de jargon (identifiants d'opération, temps réseau, « zip_directory », « état candidate ») ; le bouton « Copier le diagnostic fournisseur » reste pour l'assistance. Tailles nommées : « téléchargement de 298.7 KiB » au Store, « 512.0 KiB sur le disque » en bibliothèque.
- Pluriels écrits en entier (« 7 jeux sur cette page », « 1 version disponible ») ; « Releases » devient « versions ».
- Libellés de section lus séparés de leur état (« Steam et DeckLink · pas de raccourci »).
- Systèmes : « Émulateur automatique » au lieu de « À configurer » pour les consoles sans profil personnel ; les boutons « Configurer » ne débordent plus de leur carte. Paramètres utilisent toute la largeur ; vignettes de l'accueil lisibles (12 px au lieu de 8–10) ; la rangée des consoles s'estompe à droite pour montrer qu'elle continue.

## 0.10.0-alpha.280 — ROMDeck cherche lui-même ses mises à jour (21 novembre 2026)
- Nouveau (comme GameDeck) : ROMDeck vérifie lui-même toutes les 6 heures s'il existe une nouvelle version sur son dépôt, et le dit une seule fois par une notification, jamais pendant un jeu. La notification ouvre ROMDeck ; l'installation se fait en un appui dans Réglages › Mise à jour de ROMDeck.
- Réglage « Vérifier automatiquement (toutes les 6 h) », activé par défaut.
- Ce qui reste manuel, et pourquoi : ROMDeck ne tourne pas en root, et c'est Decky Loader qui installe les plugins, avec sa propre fenêtre de confirmation. ROMDeck ne la contourne pas. GameDeck, lui, tourne en root et n'installe tout seul qu'une version signée (Ed25519) ; nos versions sont vérifiées par SHA-256.

## 0.10.0-alpha.279 — GameSourceHub 0.1.361 : vikingfile résolu par le fournisseur d'abord (21 novembre 2026)
- GameSourceHub 0.1.361 a répondu à notre retour de midi : il résout désormais lui-même les liens vikingfile, par un contrat qualifié, et compte ces jeux comme téléchargeables. ROMDeck suit d'abord ce contrat, comme l'auteur l'a décidé (« garder la confiance en GameSourceHub »). Son propre résolveur (alpha.277) ne sert plus qu'en secours, si la tentative de GameSourceHub échoue ou s'il ne publie pas de contrat. Une étape humaine annoncée par GameSourceHub n'est jamais contournée par ce secours.
- Vérifié sur la machine de test : 007 - The World Is Not Enough (PlayStation) et A.S.P. (SNES) restent prêts, résolus par GameSourceHub.

## 0.10.0-alpha.278 — 1fichier et FileKeeper (21 novembre 2026)
- Nouveau : les liens 1fichier et FileKeeper du catalogue sont pris en charge. Ces hébergeurs font attendre tout visiteur (60 s pour 1fichier, quelques secondes pour FileKeeper), puis donnent le lien par leur propre formulaire. L'aperçu lit la page une seule fois : nom du fichier, fichier supprimé, protégé par mot de passe, CAPTCHA ou quota gratuit en cours. L'attente et le formulaire ont lieu au début du téléchargement, affichés dans la tâche (« Attente imposée par 1fichier : 62 s ») et annulables. Aucun CAPTCHA n'est contourné, aucun mot de passe n'est deviné.
- Sûreté : le lien 1fichier doit rester sur le stockage de 1fichier ; celui de FileKeeper peut être sur un autre serveur, mais jamais sur une adresse privée. Le fichier est ensuite inspecté et vérifié comme tout autre téléchargement.
- Vérifié sur la machine de test : les deux aperçus sont prêts avec l'attente annoncée ; FileKeeper résolu pour de vrai (5 s d'attente, reprise acceptée, 220 Mo). 1fichier n'a pas été téléchargé pour de vrai : un téléchargement gratuit bloque la connexion près de 4 h, la console de test comprise.
- Écrit d'après les contrats envoyés par GameDeck (lecture seule, aucun fichier copié).

## 0.10.0-alpha.277 — les jeux hébergés chez vikingfile s'installent (21 novembre 2026)
- Nouveau : ROMDeck résout lui-même les liens vikingfile.com que GameSourceHub publie sans les résoudre. Sur un échantillon de 16 consoles, c'était la seule source de 41 jeux (PlayStation, PS2, PSP, N64, SNES, GBA, DS, Wii, 3DS…), tous refusés jusqu'ici (« le résolveur de lien de cette source n'est pas pris en charge »).
- Comment : deux redirections lues sans rien télécharger, de la page publique au lien du fichier sur le stockage de vikingfile (valable environ 48 h, reprise possible). Chaque redirection est contrôlée avant d'être suivie. Un lien qui sort de vikingfile.com est refusé : un fichier absent renvoie vers un domaine sosie. Le fichier obtenu est ensuite inspecté, vérifié et importé comme tout autre téléchargement. Rien n'est écrit sur le lien ni gardé de lui.
- Messages clairs quand ce n'est pas possible : fichier supprimé, hébergeur qui limite les demandes, page qui demande une étape dans un navigateur, hébergeur injoignable.
- Vérifié sur la machine de test : « A.S.P. - Air Strike Patrol » (SNES, seule source vikingfile) résolu, téléchargé, extrait de son archive RAR, vérifié et importé ; « 007 - The World Is Not Enough » (PlayStation) prêt, en attente du seul choix du BIOS.
- Mesures et contrats repris des informations envoyées par GameDeck le 21/11 (lecture seule, aucun fichier copié).

## 0.10.0-alpha.276 — passe : focus après une annulation, textes du jeu en réseau (21 novembre 2026)
- Corrigé : dans Téléchargements, après « Confirmer l'annulation », le focus ne tombait sur rien, car le bouton disparaissait avec la tâche. Il revient maintenant dans la carte de la tâche (« Reprendre après un nouveau préflight »), sinon sur le filtre choisi. Il en va de même quand la demande de confirmation expire au bout de 6 s. Vérifié à la manette sur la machine de test avec un téléchargement PS2 de 2,1 Go.
- La fiche d'un jeu ne parle plus de « réseau local » seulement : « Héberger une partie en réseau », avec RetroArch et Flycast, en réseau local ou par Internet par DeckLink.
- Vérifié pendant la même passe : l'onglet Téléchargements reste stable pendant un transfert (3 mises à jour en 10 s, aucune tâche longue), et le panneau d'accès rapide de ROMDeck ne présente aucun défaut.

## 0.10.0-alpha.275 — Flycast par Internet avec DeckLink (21 novembre 2026)
- Nouveau : les parties Flycast (Dreamcast, NAOMI, Atomiswave) passent aussi par le tunnel de DeckLink (0.6.40). Flycast en réseau (GGPO) s'attend à un partenaire fixé d'avance. Par le tunnel, chaque console voit ce partenaire sur sa propre machine : l'invité est lancé avec `server=127.0.0.1`, et DeckLink relaie les paquets entre les deux consoles.
- Le tunnel sert aussi en réseau local pour Flycast. D'après le code de Flycast, un hôte sans adresse de partenaire envoie ses paquets à sa propre machine : la partie Flycast en réseau local de l'alpha.270 n'a donc sans doute jamais marché entre deux consoles. Elle n'avait été vérifiée que sur une seule. Ce sera confirmé avec la console de test.
- Vérifié sur la machine de test avec Akatsuki Bk Ausf Achse (NAOMI), chaque moitié séparément, car les deux ports fixes ne tiennent pas sur une seule console : la partie hébergée est annoncée à DeckLink et son Flycast envoie ses paquets au tunnel ; l'invité, lancé par la vraie jonction ROMDeck, envoie les siens au tunnel. L'essai complet se fera avec la console de test.

## 0.10.0-alpha.274 — jeu en réseau par Internet avec DeckLink (21 novembre 2026)
- Nouveau : un ami rejoint maintenant une partie RetroArch hébergée par ROMDeck depuis un autre réseau, par Internet. C'est l'option choisie par l'auteur : la partie passe par la connexion directe chiffrée entre amis de DeckLink (0.6.39). Rien de public : pas de salon libretro, pas d'adresse IP publique publiée, aucun port ouvert vers l'extérieur. ROMDeck lance RetroArch en invité vers l'extrémité locale du tunnel (127.0.0.1), et seulement pour RetroArch. Le même fichier de jeu et le même cœur restent exigés.
- Corrigé : une partie hébergée n'apparaissait jamais « rejoignable » dans DeckLink. ROMDeck ne prévient DeckLink que lors d'un changement, et RetroArch n'ouvre sa partie que quelques secondes après le lancement. Après « Héberger », ROMDeck surveille maintenant ce port pendant 90 secondes au plus et prévient DeckLink dès qu'il écoute.
- Corrigé : RetroArch ignore le port donné en ligne de commande quand un fichier de réglages est ajouté. Il visait donc toujours le port 55435. Le port est maintenant aussi écrit dans ce fichier.
- Vérifié sur la machine de test avec 007 Shitou : partie hébergée annoncée en moins de 5 s ; un second RetroArch rejoint par le tunnel (« joined as player 2 », 141 Ko de l'hôte vers l'invité, 23 Ko en retour). L'essai entre deux consoles réelles reste à faire avec la console de test.

## 0.10.0-alpha.273 — recherche dans tout le catalogue, Studio II à la manette (21 novembre 2026)
- Nouveau : dans Découvrir, « Toutes consoles » cherche maintenant un titre dans tout le catalogue dès deux lettres. Avant, il fallait d'abord choisir une console, et la recherche n'affichait rien. Chaque carte indique sa console ; les jeux des consoles que ROMDeck ne gère pas sont écartés. Vérifié sur la machine de test : « Crash » donne 20 jeux de six consoles, et la fiche s'ouvre normalement.
- Nouveau : le RCA Studio II se joue à la manette. Ses deux pavés de dix touches suivent la croix et le stick (2, 4, 6, 8), puis A (5), B (0), X (1), Y (3), LB (7) et RB (9) ; la seconde manette tient le second pavé. Comme pour l'Oric, ROMDeck passe son propre fichier de manette à MAME et ne modifie pas sa configuration. Vérifié par Steam avec Space War : la manette passe l'avertissement de MAME, puis X et Y agissent sur le jeu.

## 0.10.0-alpha.272 — passe visuelle, lot 1 : focus, retour B, textes, contrôles (21 novembre 2026)
- Passe visuelle demandée par l'auteur, menée à la manette sur la machine de test en 1280×800 : six onglets, fiches, aperçus et fenêtres. Aucun bouton coupé ni débordement trouvé. Changements d'onglet mesurés entre 8 et 45 ms jusqu'au premier rendu, sans tâche longue.
- Corrigé : la fenêtre « Configurer les joueurs » plaçait le focus sur le bouton « − », grisé pour un jeu à un joueur. Le focus initial d'une fenêtre ou d'une carte ne va plus jamais sur un bouton grisé.
- Corrigé : dans Paramètres, B sur un aperçu (métadonnées EmulationStation, import des réglages, mesure des téléchargements gardés ou des copies de sécurité) quittait ROMDeck au lieu de fermer l'aperçu. B le ferme maintenant et rend le focus à son bouton. Les deux mesures n'avaient aucun moyen d'être refermées.
- Corrigé : « Restaurer la version précédente » remplaçait la version installée dès le premier appui. Il demande maintenant une confirmation, comme la mise à jour.
- Fiche du catalogue : « Vérifier compatibilité, intégrité et destination » affichait « Installation refusée » et une longue liste de contrôles pour presque chaque jeu, l'étape utile étant plus bas. Le même appui prépare maintenant l'acquisition autorisée (un aperçu, rien n'est téléchargé), résume en une ligne le téléchargement certifié indisponible et place le focus sur l'étape suivante. Pour un jeu PlayStation, le choix d'OpenBIOS par défaut apparaît donc dès le premier appui.
- Corrigé : textes restés en français dans Steam en anglais (« choisi : » du choix du BIOS, « Invitation impossible : », note des BIOS facultatifs, « destination »). Un test interdit désormais ce cas.
- « Vérifier les BIOS locaux » : la PlayStation affichait « 0 / 1 BIOS attendus trouvés » alors qu'un BIOS était présent. Les consoles où un seul BIOS suffit le disent (« 1 BIOS trouvé parmi 4 possibles · un seul suffit »), et la PlayStation reconnaît ses trois régions et OpenBIOS.
- Boutons des cartes de jeux et des consoles : leur libellé d'accessibilité donne le nom du jeu ou de la console.
- GameSourceHub 0.1.359 a corrigé le nom du dossier du Microdisc (`oric_microdisc`) : ROMDeck reconnaît les deux noms.
- Mesuré et laissé : l'ouverture d'une fiche prend environ 60 ms sur la machine de test, surtout en travail natif (style, mise en page), et non dans le code de ROMDeck (profil CPU). La part d'un autre plugin a été signalée à son auteur.

## 0.10.0-alpha.271 — BIOS PS1 libre, Oric, grandes images (21 novembre 2026)
- Nouveau : un jeu PlayStation s'installe sans BIOS Sony. GameSourceHub 0.1.358 publie OpenBIOS (PCSX-Redux, logiciel libre sous licence MIT), valable pour toutes les régions. ROMDeck le choisit par défaut quand tu n'as pas déjà un BIOS de la région du jeu, et le dit sur la fiche. Un BIOS Sony de la bonne région reste plus compatible : il passe avant s'il est installé, et tu peux toujours en choisir un autre. Vérifié sur la machine de test : DuckStation démarre 007 Racing (USA) avec le fichier publié, empreinte comprise (« Using BIOS: OpenBIOS », jeu lancé).
- Nouveau : console Tangerine Oric (Oric Atmos, par MAME), 812 jeux dans le catalogue. Les fichiers système de MAME (`orica`, et `microdisc` pour les disquettes) s'installent avec le jeu. Une cassette se charge toute seule (ROMDeck tape `CLOAD""` pour toi). Une disquette démarre par le contrôleur Microdisc. À la manette : croix et stick gauche pour les flèches, A pour Espace, B et Start pour Entrée. Ta configuration MAME n'est pas modifiée : ROMDeck passe son propre fichier de manette. Vérifié par Steam avec 3D Fongus : la cassette charge (6 minutes, comme sur la vraie machine), l'écran-titre s'affiche, la manette choisit la difficulté et valide. La version disquette démarre le DOS Sedoric. Limite : une disquette sans démarrage automatique attend un nom de programme au clavier.
- Nouveau : les grandes images publiées par GameSourceHub (captures IGDB) servent de bannière au raccourci Steam et de fond à la fiche du jeu dans Découvrir. Un rôle d'image noté absent avant cette version est redemandé une fois, sans attendre la semaine habituelle.
- Corrigé en essayant : MAME s'arrêtait sur une cassette ou une disquette Oric (« Read-only file system »), car il ouvre ces fichiers en écriture. Le dossier du jeu lui est désormais ouvert en écriture, pour l'Oric seulement ; la cassette n'est pas modifiée (même empreinte après la partie).
- Corrigé en essayant : MAME cherche le fichier du Microdisc dans un dossier `oric_microdisc`, alors que GameSourceHub le place dans `microdisc`. ROMDeck en garde une copie vérifiée sous le nom attendu par MAME, dans ses propres données. Signalé à GameSourceHub.
- 90 consoles vérifiées sur 97 reconnues.

## 0.10.0-alpha.270 — jeu en réseau local avec Flycast (Dreamcast, NAOMI, Atomiswave) (20 novembre 2026)
- Nouveau : « Héberger une partie en réseau local » marche aussi pour les jeux lancés avec Flycast. ROMDeck active le jeu en réseau de Flycast (GGPO, port UDP 19713) par ses réglages, en hôte ou en invité. DeckLink ne montre la partie qu'une fois le port de Flycast ouvert. Un ami la rejoint avec le même fichier et Flycast ; une partie RetroArch ne lance jamais Flycast, et inversement.
- Dolphin (GameCube, Wii) n'est pas pris en charge : son jeu en réseau ne se règle que dans ses propres fenêtres, sans option de ligne de commande.
- Vérifié sur la machine de test avec Akatsuki Bk Ausf Achse (NAOMI) : hébergement depuis la fiche par Steam, port ouvert, partie annoncée comme vérifiée, jonction acceptée, un second Flycast synchronisé (479 paquets GGPO dans chaque sens en 12 s), partie close à l'arrêt.

## 0.10.0-alpha.269 — jeu en réseau local avec RetroArch (20 novembre 2026)
- Nouveau : « Héberger une partie en réseau local » sur la fiche d'un jeu lancé avec RetroArch (groupe « Steam et DeckLink »). ROMDeck lance le jeu par Steam en mode hôte (`--host`) avec un réglage qui garde la partie privée : pas d'annonce dans le salon public de RetroArch, pas de serveur relais, pas de traversée de NAT. Tant que RetroArch écoute réellement sur son port, DeckLink annonce la partie à tes amis.
- Nouveau : un ami la rejoint depuis DeckLink. ROMDeck vérifie qu'il a **le même fichier** (empreinte SHA-256) et **le même cœur** RetroArch, puis lance le jeu par Steam en mode invité (`--connect`). Chaque refus dit pourquoi : fichier différent, autre cœur, adresse hors du réseau local, raccourci Steam manquant.
- Réseau local seulement pour l'instant : l'adresse de l'hôte doit être privée (192.168…, 10…, 172.16–31…). Le jeu par Internet, Dolphin et Flycast viendront ensuite.
- Correctif trouvé en essayant : si RetroArch était déjà ouvert, le lancement était refusé mais la partie était tout de même annoncée. La session n'est maintenant écrite qu'au moment où le jeu démarre vraiment.
- Vérifié sur la machine de test : hébergement depuis la fiche, port ouvert, partie annoncée comme vérifiée, jonction acceptée, un second RetroArch connecté (« joined as player 2 », ping 9 ms), partie close à l'arrêt du jeu.

## 0.10.0-alpha.268 — mémoire rendue après les gros travaux (20 novembre 2026)
- Le backend de ROMDeck vit aussi longtemps que Steam. Après un gros travail, il gardait la mémoire utilisée. Mesure : la lecture d'une gamelist EmulationStation de 15 Mo laissait le processus à 76 Mo une fois tout libéré. ROMDeck rend maintenant cette mémoire au système à la fin de chaque tâche (scan, import, acquisition) et après la lecture des gamelists : 16 Mo dans la même mesure. Sur la machine de test, le backend passe de 60 à 56 Mo juste après un scan, et finit à 62 Mo au lieu de 66 Mo après une série de travaux.
- L'import des gamelists ne les lit plus qu'une fois au lieu de deux.
- Vérifié : aucune fuite. Trois séries de scan, de 24 pages de Découvrir et de 169 vérifications de jeux font varier la mémoire de 0,4 Mo.
- Code : une fonction qui s'appelait elle-même à l'intérieur d'une autre (comparaison des réglages de manette de Ryubing) est déplacée au niveau du module. Un test interdit désormais ce cas, qui crée un cycle de références à chaque appel.

## 0.10.0-alpha.267 — journal de Xenia conservé (20 novembre 2026)
- Xenia écrivait son journal (`xenia.log`) dans son propre dossier d'application, remplacé à chaque mise à jour de l'émulateur : le journal d'une partie qui a posé problème disparaissait. Il va maintenant dans `~/.local/share/Xenia/xenia.log`, à côté des sauvegardes. Le profil créé par ROMDeck la veille est mis à jour au démarrage du plugin ; un profil réglé à la main n'est pas modifié.
- BigPEmu (Atari Jaguar, Jaguar CD) a été essayé sur la machine de test : l'archive Linux officielle s'installe correctement, mais l'émulateur s'arrête sur un écran qui demande la touche S du clavier, puis ouvre son menu sans charger le jeu. Il n'est donc pas proposé : la Jaguar garde son émulateur actuel.

## 0.10.0-alpha.266 — Nintendo DS en vrai plein écran, six nouveaux jeux vérifiés (20 novembre 2026)
- Correctif : melonDS était lancé sans son option de plein écran ; la fenêtre gardait sa barre de menus (Fichier, Système, Affichage…) au-dessus des deux écrans de la DS. ROMDeck passe maintenant `-f`, et les profils déjà créés par ROMDeck sont mis à jour au démarrage du plugin. Un profil réglé à la main n'est pas modifié.
- Vérifié sur la machine de test avec un autre jeu sur six consoles déjà validées, chaque fois acquis dans Découvrir, ajouté à Steam depuis sa fiche puis lancé depuis Steam : Nintendo 64 (GoldenEye 007), Game Boy Advance (007 Nightfire), Super Nintendo (3 Ninjas Kick Back), Nintendo DS (Chou Kowai Hanashi DS), Mega Drive (007 Shitou - The Duel), PC Engine (21 Emon). Tous s'affichent en plein écran.

## 0.10.0-alpha.265 — Xbox 360 avec Xenia, jeux en dossier (20 novembre 2026)
- Nouveau : la Xbox 360 a un émulateur que ROMDeck installe lui-même. Xenia n'existe pas sur Flathub, si bien que tous les jeux Xbox 360 de Découvrir étaient refusés (« Émulateur compatible non préparé »). ROMDeck télécharge maintenant l'archive Linux officielle de Xenia Canary (version et empreinte épinglées), n'en extrait que l'exécutable et sa licence, et le range dans `~/Applications/Xenia.AppDir`. Les sauvegardes et contenus de Xenia restent dans `~/.local/share/Xenia` (mode non portable), hors du dossier remplacé lors d'une mise à jour.
- Nouveau : un jeu Xbox 360 livré en dossier (jeux Live Arcade : `default.xex` avec ses données) est importé en entier, dans `xbox360/<nom du jeu>/`, en une seule opération. Avant, seul `default.xex` était gardé (Banjo-Kazooie : 1 fichier sur 38), et le jeu ne pouvait pas démarrer. Le jeu prend le nom de son dossier, et sa désinstallation retire tout le dossier, uniquement quand ROMDeck l'a lui-même créé (fichier témoin).
- Vérifié sur la machine de test : Xenia installé depuis ROMDeck, Banjo-Kazooie acquis dans Découvrir (37 fichiers), raccourci Steam créé depuis la fiche, jeu affiché en plein écran depuis Steam, puis arrêté sans processus restant. 89 consoles vérifiées sur 96 (Xbox 360 et Amiga 1200 ajoutées).
- Passe de navigation à la manette sur les six onglets : chaque élément atteint est visible, dans la page, et jamais caché sous la barre d'aide ; la grille Systèmes atteint sa 96e console. Aucun contrôle coupé sur les écrans contrôlés.
- Atomiswave : les 12 premiers jeux de Découvrir sont refusés, car GameSourceHub ne donne qu'une page web d'hébergeur et pas de lien vers un fichier (résolveurs d'hébergeurs attendus).

## 0.10.0-alpha.264 — dépôt public allégé (20 novembre 2026)
- Les 182 rapports de travail datés (`docs/NN-….md`) quittent le dépôt public, qui passe de 427 à 245 fichiers. La documentation publique (guide, installation, consoles, architecture, validation, en français et en anglais) reste ; les rapports restent dans la copie de travail.
- Aucun changement de code.

## 0.10.0-alpha.263 — onglet Paramètres séparé (20 novembre 2026)
- Code (audit R-17, étape 4) : l'onglet Paramètres quitte `page.tsx` pour `settingsTab.tsx`, déplacé tel quel. Son contexte est généré par le compilateur TypeScript, comme pour Systèmes et les fiches. Les quatre aperçus propres à cet onglet (import des réglages, gamelists, nettoyage des téléchargements et des copies de sécurité) vivent avec lui ; quitter l'onglet les referme désormais. `page.tsx` passe de 1 600 à 1 396 lignes.
- Correctif : quand aucune gamelist EmulationStation n'est trouvée, le focus allait sur « Importer », grisé ; il va maintenant sur « Annuler ». Constaté sur la machine de test.
- Vérifié à la manette sur la machine de test : parcours Paramètres du lot 11 rejoué avec le même résultat qu'avant le découpage (saut vers une section, mesures, export puis import des réglages, recherche de mise à jour ; l'accès au diagnostic échoue comme avant, à cause du script de test). Aperçu des gamelists puis annulation. Fichier d'export de test supprimé ensuite.

## 0.10.0-alpha.262 — rendu de l'image par console (20 novembre 2026)
- Nouveau (audit F-10) : Systèmes › une console › « Choisir un core RetroArch » › « Rendu de l'image » : Par défaut, Net, Lissé ou CRT. Le choix s'applique à chaque lancement RetroArch de la console, depuis ROMDeck comme depuis Steam.
- ROMDeck passe son propre fichier à RetroArch (`--appendconfig`, accolé à celui des BIOS et des sauvegardes) et, pour CRT, le préréglage `crt-easymode` livré avec RetroArch (`--set-shader`), dans le langage du pilote vidéo utilisé (GLSL pour `gl`, slang pour Vulkan). La configuration RetroArch du joueur n'est jamais modifiée ; « Par défaut » rend la main à RetroArch. CRT est grisé si aucun préréglage n'est trouvé.
- Vérifié sur la machine de test avec Cave Story (Mega Drive, Genesis Plus GX) lancé par Steam : lignes de balayage visibles en CRT, contours adoucis en Lissé, commande de lancement vérifiée ; choix parcourus et appliqués à la manette ; console remise sur « Par défaut » ensuite.
- Correctif trouvé en même temps : les quatre choix s'empilaient alors que la manette les parcourt de gauche à droite ; ils sont maintenant sur une ligne.
- Nouveaux tests : préréglage selon le pilote vidéo, fichiers et arguments, CRT écarté sans préréglage, valeurs `--appendconfig` jointes, choix validé puis retiré, lanceur Steam qui transmet le rendu.

## 0.10.0-alpha.261 — import des gamelists EmulationStation (20 novembre 2026)
- Nouveau (audit F-07) : Paramètres › Analyse locale › « Importer les métadonnées EmulationStation ». ROMDeck lit les `gamelist.xml` d'ES-DE, de RetroDECK, d'EmulationStation, ou ceux rangés à côté des ROMs. Il en reprend les titres, descriptions, dates, développeurs, éditeurs, genres, nombres de joueurs, notes et jaquettes déjà récupérés, et les rattache aux jeux de la bibliothèque qui portent le même nom de fichier.
- Un aperçu annonce le nombre de fichiers trouvés, de jeux décrits, de jeux reconnus et de jaquettes avant tout import. Les fichiers `gamelist.xml` et les images ne sont jamais modifiés. « Retirer les données importées » annule l'import.
- Le titre et la jaquette du catalogue GameSourceHub restent prioritaires. Un nom de fichier présent dans plusieurs consoles n'est rattaché qu'à la bonne console, sinon il est laissé de côté. Le titre importé est cherchable dans la bibliothèque.
- Les jaquettes importées se chargent une par une quand la carte devient visible, jamais en rafale.
- Sécurité : une gamelist avec DTD ou entités est refusée ; fichiers et images bornés en taille ; lien symbolique ou chemin qui sort du dossier refusé ; lecture linéaire même sur un fichier piégé.
- Trouvé sur la machine de test : le Python intégré à Decky n'a pas de module XML (« No module named 'xml.etree' ») ; la lecture se fait sans lui, et un test empêche désormais tout import de `xml` ou `html` dans le backend.
- Vérifié à la manette sur la machine de test avec des gamelists de test ES-DE (`megadrive`, `sega32x`, `gba`) : aperçu « 3 gamelists, 3 jeux décrits, 2 reconnus, 1 jaquette » (le jeu GBA présent deux fois est laissé de côté), import, titre, jaquette, date, développeur, note et description sur la carte et la fiche, puis retrait ; fichiers de test supprimés ensuite.
- Base de données : schéma 22 (table `game_local_metadata`), copie de sauvegarde avant migration.

## 0.10.0-alpha.260 — Amiga : jeux qui s'ouvrent sur le bureau (20 novembre 2026)
- Air Bucks et 1869 démarrent sur le bureau Amiga (Workbench) : on lance le jeu depuis son icône, à la souris. Vérifié sur la machine de test : la manette suffit déjà avec PUAE. Le stick gauche déplace la souris ; un double-clic sur L2 ouvre la disquette puis le jeu ; l'écran titre d'Air Bucks est atteint. Rien n'est donc automatisé.
- Nouveau : la fiche d'un jeu Amiga lancé par PUAE indique ces commandes : souris, clic gauche, clic droit, clavier virtuel. Elles sont lues dans les options PUAE que RetroArch appliquera vraiment. Si le joueur a changé ou désactivé la souris au stick, la fiche le dit.
- Correctif : un jeu en plusieurs disquettes ou disques affichait la taille de sa liste de disques (90 octets pour Air Bucks) au lieu de celle du jeu. La fiche affiche maintenant la somme des disques (2,0 Mio pour Air Bucks, 4,0 Mio pour 1869).
- Tests : deux tests de la version précédente écrivaient des fichiers dans le dossier du projet au lieu d'un dossier temporaire ; corrigé. Ces fichiers n'étaient pas dans les archives publiées.
- Nouveaux tests : commandes par défaut, options globales puis propres au cœur, souris désactivée, taille d'un jeu en plusieurs disquettes.

## 0.10.0-alpha.259 — PS Vita : la désinstallation retire aussi la copie de Vita3K (20 novembre 2026)
- Correctif : Vita3K installe un jeu PS Vita dans son propre dossier au premier lancement. Désinstaller le jeu dans ROMDeck laissait cette seconde copie complète. L'aperçu de désinstallation l'annonce maintenant avec sa taille, et la désinstallation la retire.
- Les sauvegardes, les mises à jour et les DLC installés dans Vita3K sont conservés. La copie reste en place si un autre fichier de la bibliothèque contient le même jeu, ou si le dossier de Vita3K contient un autre titre ou un lien symbolique.
- Vérifié sur la machine de test : vitaSnake importé par ROMDeck, aperçu « copie Vita3K 1,9 Mo », désinstallation, copie retirée, sauvegarde Vita3K du jeu gardée ; état d'origine remis ensuite.
- Nouveaux tests : copie trouvée avec sa taille, seul le dossier du jeu retiré, autre titre ou lien symbolique refusé, copie gardée quand un autre fichier en a besoin.

## 0.10.0-alpha.258 — affichage en 1920×1080 (20 novembre 2026)
- Passe visuelle en 1920×1080 sur la machine de test (l'auteur a autorisé le changement d'affichage de la VM). À cette définition, Steam agrandit l'interface de 1,42 : la page dispose de 1353×761 points. Tous les onglets, la fiche d'un jeu installé et la fiche du catalogue ont été contrôlés : aucun texte coupé, aucun bouton coupé, aucune police de moins de 12 points visible.
- Correctif : le bouton « Voir la fiche » des cartes (Bibliothèque et Découvrir) dépassait de sa carte, qui en coupait le bord droit ; il paraissait décalé vers la droite. Steam impose une largeur minimale de 160 points à ses boutons, plus que les 125 qu'une carte leur laisse. Le bouton s'adapte maintenant à la carte, centré.
- Vérifié sur la machine de test en 1920×1080 puis de nouveau en 1280×800 : boutons centrés (31 points de chaque côté), aucun élément coupé.
- Nouveau test : la règle qui laisse le bouton se réduire à sa carte.

## 0.10.0-alpha.257 — Découvrir : Y garde la console choisie (19 novembre 2026)
- Décision de l'auteur : la touche Y de Découvrir efface la recherche, la région, la langue, la source, le genre, le filtre « avec sources » et le tri, et garde la console choisie ainsi que la page de la rangée des consoles. Le bouton de la barre fait la même chose et s'appelle désormais « Réinitialiser les filtres » (au lieu de « Tout réinitialiser »).
- Nouveau : un choix « Toutes consoles » en tête de la rangée des consoles de Découvrir, comme « Toutes plateformes » dans la bibliothèque. C'est maintenant la façon de retirer la console.
- Y agit aussi quand seul le tri a changé ; il ne fait plus rien quand seule la console est choisie.
- Correctif : Y pressé sur un choix des filtres avancés (une région, par exemple) refermait ces filtres et laissait la manette sans focus ; la pression suivante pouvait sortir de ROMDeck. Constaté sur la machine de test. Le focus va maintenant sur la console gardée (ou sur « Toutes consoles »).
- Nouveaux tests : ce que Y efface et garde, le choix « Toutes consoles », le focus après Y, les libellés en anglais.
- Vérifié à la manette sur la machine de test (interface en anglais) : 3DO puis la région Canada choisis, Y efface la région, garde 3DO et met le focus dessus ; « Toutes consoles » retire la console ; Y sans filtre ne fait rien.

## 0.10.0-alpha.256 — passe complète, lot 17 : texte bien formé vers Decky (19 novembre 2026)
- Correctif : un texte contenant la moitié d'un emoji (par exemple le nom d'un joueur ou le titre d'une partie reçus dans une invitation DeckLink) faisait échouer l'appel dans le chargeur de Decky lui-même, avant d'atteindre ROMDeck, avec une trace Python. Constaté sur la machine de test pendant la passe de DeckLink 0.6.23. Chaque argument envoyé au backend est maintenant nettoyé de ces moitiés de caractère ; un emoji entier est gardé.
- Nouveaux tests : l'invitation DeckLink et la recherche arrivent au chargeur en texte valide ; un seul passage vers le backend.
- Vérifié sur la machine de test : export et import des réglages, listes vides de la bibliothèque et de Systèmes, durées des appels inchangées.

## 0.10.0-alpha.255 — passe complète, lot 16 : import, remplacement et restauration interrompus (19 novembre 2026)
- Correctif : une restauration de sauvegarde pouvait s'arrêter à mi-chemin. Quand un dossier occupait la place d'un fichier de la copie, l'erreur n'arrivait qu'après le remplacement d'autres sauvegardes. Tout est maintenant vérifié avant le premier fichier remplacé : soit tout est restauré, soit rien ne change.
- Correctif : un fichier source supprimé pendant son import donnait « No such file or directory ». Le message dit maintenant que le fichier a été retiré pendant la copie et que rien n'a été installé.
- Après « Préparer la restauration », le focus va sur « Annuler », comme pour une désinstallation (il restait sur le bouton pressé) ; la confirmation est juste au-dessus.
- Vérifié à la manette sur la machine de test : restauration réelle de 33 fichiers avec le nouveau contrôle, copie avant restauration gardée ; aperçu suivant avec le focus sur « Annuler », confirmation atteinte, annulation.
- Messages lisibles au lieu d'« Erreur technique » : fichier hors des dossiers autorisés, format non pris en charge par la console, remplacement interrompu à vérifier.
- Nouveaux tests : import annulé puis repris ; disque plein pendant la copie puis reprise ; source retirée ; jeu existant jamais écrasé sans demande ; remplacement qui garde l'ancienne version ; arrêt brutal entre les deux renommages, jeu rendu au démarrage suivant ; deux imports simultanés ; lien symbolique refusé ; restauration qui garde les sauvegardes absentes de la copie ; disque plein pendant la préparation ; copie modifiée après la confirmation ; entrée hostile.

## 0.10.0-alpha.254 — passe complète, lot 15 : états vides et d'erreur (19 novembre 2026)
- Correctif : dans l'interface en anglais, la section « Diagnostic » de la fiche d'un jeu gardait l'action proposée en français (« · Réinstaller depuis une release GameSourceHub compatible… »). Un séparateur collé devant un message du backend l'empêchait d'être reconnu par le dictionnaire ; c'est corrigé pour tous les messages.
- Correctif : une liste sans résultat (bibliothèque filtrée sans jeu, Découvrir sans console choisie) gardait une barre de pages faite de deux boutons grisés, sur laquelle la manette s'arrêtait en descendant. Elle n'est plus affichée quand il n'y a rien à parcourir.
- Les problèmes du plan de manettes nomment le responsable en clair (« vous », « l'émulateur ») au lieu du code interne.
- Vérifié sur la machine de test, en anglais, écran par écran : bibliothèque, Découvrir et Systèmes sans résultat, Découvrir sans console, fiche d'un jeu dont le fichier manque, tâches à corriger ; aucun texte coupé. La même passe en 1920×1080 demande la console de test.

## 0.10.0-alpha.253 — passe complète, lot 14 : chaque appel mesuré (19 novembre 2026)
- Les 38 appels de lecture de l'interface ont été chronométrés sur la machine de test, par la route de Decky : tous sous 30 ms, sauf les quatre qui interrogent GameSourceHub.
- Correctif : la liste des BIOS d'une console (226 à 320 ms) et celle de ses cœurs RetroArch (210 ms) redemandaient le point d'entrée de GameSourceHub avant chaque page, soit deux allers-retours. Elles réutilisent maintenant celui que partagent déjà les écrans du catalogue.
- Mesuré après correctif sur la machine de test : BIOS 135 ms, cœurs 117 ms (un seul aller-retour, temps de réseau jusqu'au serveur de GameSourceHub) ; page Atari 5200 ouverte à la manette avec sa section BIOS.
- Le verrou vide laissé à côté de chaque fichier téléchargé est supprimé une fois le téléchargement terminé.
- Nouveaux tests : un seul point d'entrée pour les listes de plusieurs consoles ; aucun verrou laissé ; bibliothèque de 3 000 jeux lue en moins de 200 ms (page, recherche, filtre, dernière page, récents).
- Description et sujets du dépôt mis à jour pour la forge.

## 0.10.0-alpha.252 — passe complète, lot 13 : coupures, disque plein, redémarrage pendant une tâche (19 novembre 2026)
- Correctif : un téléchargement arrêté pendant sa vérification finale (redémarrage de Steam, mise à jour ou rechargement de ROMDeck) ne pouvait plus jamais aboutir. Tous les octets étaient déjà sur le disque, et la reprise demandait au serveur la suite d'un fichier complet : refus HTTP 416 à chaque nouvel essai, « Le fournisseur a refusé la requête ». Le fichier complet est maintenant vérifié sur place, sans nouvel appel au serveur. Sans empreinte fournie par la source, seuls les 64 derniers Kio sont relus pour prouver que le fichier distant n'a pas changé (machine de test : 872 Mio retéléchargés avant ce correctif). Un fichier partiel plus long que le fichier distant est écarté et le téléchargement repart de zéro.
- Correctif : une tâche arrêtée par un redémarrage de ROMDeck apparaissait comme « Opération annulée », alors que le joueur n'avait rien annulé. Elle apparaît maintenant comme « Interrompue par un redémarrage », toujours reprenable.
- Correctif (audit B-08) : la recherche de l'adresse d'un fournisseur (DNS) n'avait pas de délai et pouvait occuper une connexion aussi longtemps que le système insistait. Elle est bornée par le délai de la requête, 10 s au plus.
- Messages lisibles au lieu d'« Erreur technique » : espace disque insuffisant (vérifié avant le téléchargement), dossier de téléchargement retiré pendant le transfert, fichier reçu différent de l'empreinte attendue, fichier trop gros, transfert coupé par le serveur, adresse introuvable.
- Nouveaux tests contre un vrai serveur local : coupure au milieu du fichier (reprise au bon octet), serveur qui ne répond plus, serveur qui ignore la reprise, annulation pendant l'attente avant un nouvel essai, disque plein en cours d'écriture puis reprise, dossier retiré, deux téléchargements du même fichier, fichier distant modifié entre deux essais, fichier existant jamais écrasé, redémarrage pendant une tâche.
- Vérifié sur la machine de test avec de vrais téléchargements Dreamcast : redémarrage du backend à 31 % → « Interrompue par un redémarrage », reprise à 59 Mio sur 134, jeu installé ; redémarrages juste après la vérification → reprise en 5 s sans nouveau téléchargement. L'arrêt pendant la vérification elle-même (2 à 3 s) n'a pas pu être visé après le correctif : couvert par les tests.

## 0.10.0-alpha.251 — export des réglages rangé dans Documents (19 novembre 2026)
- L'export des réglages n'est plus écrit dans le dossier de sauvegardes des jeux : il va dans « Documents/ROMDeck » (le dossier Documents déclaré par le système, sinon « ~/Documents »), créé au besoin. Sans dossier Documents, il va dans le dossier de données de ROMDeck. Un dossier remplacé par un lien symbolique n'est pas suivi. Rien n'est déplacé ni supprimé : un export déjà fait dans le dossier de sauvegardes y reste.
- « Importer des réglages… » ouvre le sélecteur dans le dossier du dernier export.
- Vérifié à la manette seule sur la machine de test : export écrit dans « /home/deck/Documents/ROMDeck », sélecteur d'import ouvert sur ce dossier avec le fichier exporté, B referme le sélecteur.

## 0.10.0-alpha.250 — passe complète, lot 12 : filtres à la manette, catalogue en reconstruction (19 novembre 2026)
- Correctif : la rangée « Lettre » de la bibliothèque était inaccessible à la manette, en descendant comme en remontant. Son premier bouton, « ◀ Lettres », était désactivé sur la première page, et la navigation de Steam ne s'arrête jamais sur un bouton désactivé : elle sautait toute la rangée. Les boutons de page des lettres n'apparaissent plus que lorsqu'ils servent.
- Correctif : quand GameSourceHub reconstruit son catalogue, il répond « rom_index_preparing » avec un délai avant nouvel essai. ROMDeck ne réessayait que pour l'ancien code « index_preparing », et jamais pour les listes de Découvrir : la page restait vide avec « temporairement indisponible ». Il réessaie désormais une fois après le délai indiqué, et si la reconstruction dure, il l'écrit : « GameSourceHub reconstruit son catalogue ; réessayez dans quelques secondes ».
- Parcours rejoués à la manette seule sur la machine de test : les quatre vues du panneau DeckLink (Présence, Amis, Diagnostics, Confidentialité), les filtres de la bibliothèque (état, raccourcis, lettre et ses pages) et de Découvrir (console, région, tri, réinitialisation par Y).

## 0.10.0-alpha.249 — passe complète, lot 11 : réglages accessibles à la manette (19 novembre 2026)
- Correctif : les options marche/arrêt étaient hors de portée de la manette. Dans Paramètres › Intégration Steam, « bas » faisait osciller le focus entre deux interrupteurs sans jamais aller plus loin (Réglages avancés, Espace disque et Mises à jour restaient inaccessibles en descendant), et le bouton « Steam » de la barre des sections n'y trouvait rien à sélectionner. Chaque option est désormais un bouton : A la bascule, son état (« Activé » / « Désactivé ») est écrit à côté de son nom. Même correction pour « Seulement pour mon émulateur » dans Systèmes.
- Parcours rejoués à la manette seule sur la machine de test : tout Paramètres d'un bout à l'autre (47 arrêts), mesure des téléchargements et des copies de sécurité, export des réglages, recherche de mise à jour, diagnostic ; reprise depuis l'Accueil ; panneau d'accès rapide (« Ouvrir ROMDeck », « Reprendre » qui ouvre la fiche prête à jouer sans rien lancer).

## 0.10.0-alpha.248 — minuteries en jeu et backend mesurés, chargements des fiches séparés (19 novembre 2026)
- Aucun changement visible pour le joueur. Mesures sur la machine de test en complément d'alpha.247 : le processus de ROMDeck consomme 0,02 % d'un cœur au repos comme en jeu, 0,10 % en jeu avec son panneau d'accès rapide ouvert (le panneau vérifie l'état toutes les 2 s, et s'arrête à sa fermeture). Au redémarrage du plugin, l'ancien processus s'arrête en 7 ms sans aucun fil restant et la base de données est fermée.
- Découpage de la page principale, troisième étape (audit R-17) : les chargements de la fiche d'un jeu et de la fiche Découvrir sont rangés avec elles, appelés au même moment qu'avant ; la page principale passe à 1 556 lignes. Aucun chargement n'est propre à une seule partie : la touche B, la fermeture d'une fiche et la visionneuse de captures en ont besoin, l'état reste donc dans la page.

## 0.10.0-alpha.247 — passe complète, lot 9 : minuteries et écouteurs mesurés (19 novembre 2026)
- Aucun changement pour le joueur : vérification des minuteries, écouteurs et abonnements Steam de ROMDeck et de DeckLink, mesurés dans l'interface de Steam sur la machine de test. Au repos, ROMDeck garde une vérification des tâches toutes les 20 s, un écouteur de présence et un abonnement aux lancements de Steam ; la page ouverte ajoute le compte des manettes toutes les 10 s ; en jeu, rien de plus. Après déchargement, ROMDeck comme DeckLink ne laissent plus rien.
- Interface compilée : 694 Kio, dont 2 icônes Font Awesome sur toute la bibliothèque (le tri fonctionne) et 31 Kio de mentions des composants tiers.
- Nouveaux tests : tout ce que le plugin démarre au chargement est arrêté au déchargement ; chaque écouteur ajouté par la présence et le suivi des tâches est retiré.

## 0.10.0-alpha.246 — titres non latins (19 novembre 2026)
- Correctif : pour reconnaître un raccourci Steam déjà existant, ROMDeck comparait les titres réduits aux lettres latines et aux chiffres. Un titre japonais ne gardait que ses chiffres : « ドラゴンクエスト3 » pouvait être lié au raccourci « ファイナルファンタジー3 ». Les lettres de toutes les écritures comptent désormais (katakana demi-chasse et pleine chasse comparés comme égaux) ; les accents latins restent ignorés. Même correction pour les indices de titres en double de Découvrir. Constat transmis par GameDeck, qui avait le même défaut.
- « ™ », « ® » et « © » sont retirés avant la normalisation Unicode : « Pokémon™ » devenait « pokemontm » et ne correspondait plus à « Pokémon ».

## 0.10.0-alpha.245 — passe complète, lot 8 : état des parties de la page, appels RPC vérifiés (19 novembre 2026)
- Correctif : la liste des cœurs GameSourceHub chargée pour une console restait affichée sur la console suivante (cœurs de la Mega Drive sur la page de la Super Nintendo). Systèmes, la fiche d'un jeu et la fiche Découvrir gardent maintenant elles-mêmes ce qui ne sert qu'à elles (14 éléments), et ce qui appartient à une console est effacé quand une autre s'ouvre (audit R-17, deuxième étape).
- Chaque méthode appelée par l'interface vérifie ses arguments avant de s'exécuter : identifiants et filtres en texte borné, chemins, nombres et listes bornés. Sondées avec des valeurs hostiles, 51 méthodes sur 109 laissaient passer une erreur technique brute (« OverflowError: Python int too large… », « 'NoneType' object has no attribute 'strip' »). Un appel mal formé, venu d'un autre plugin par exemple, reçoit désormais « Paramètre RPC invalide : rom_id ».
- Vérifié sur la machine de test : correction des cœurs, refus lisible par la vraie route de Decky, parcours manette de non-régression (11 étapes) identique.

## 0.10.0-alpha.244 — page principale découpée, mise à jour d'émulateur et restauration réelles (19 novembre 2026)
- La page principale de ROMDeck est découpée (audit R-17) : 2 652 lignes ramenées à 1 605, avec Systèmes, la fiche d'un jeu de la bibliothèque, la fiche Découvrir et les éléments communs dans leurs propres fichiers. Rien ne change à l'écran ; les parcours à la manette, les mesures de délai et la passe visuelle ont été rejoués sur la machine de test à l'identique.
- Correctif : la copie des sauvegardes faite avant la mise à jour d'un émulateur (alpha.229) ne copiait rien pour 21 émulateurs Flatpak, dont RetroArch et Stella, faute de dossier connu. RetroArch (sauvegardes et états, sans ses cœurs) et Stella ont leurs dossiers ; les autres émulateurs Flatpak sont copiés depuis leurs dossiers de configuration et de données. Téléchargements indique aussi quand aucune sauvegarde n'a été trouvée ou que la copie a été sautée.
- Vérifié à la manette sur la machine de test : mise à jour réelle de Stella depuis Flathub (ramenée au commit précédent pour l'essai), avec la copie de ses états avant la mise à jour ; restauration réelle d'un instantané de sauvegardes (33 fichiers, copie de l'état courant gardée, contenu identique avant et après).

## 0.10.0-alpha.243 — passe complète, lot 6 : sauvegardes à la manette, onglet Téléchargements séparé (19 novembre 2026)
- Parcours rejoués à la manette seule sur la machine de test : dossier de sauvegardes lié, instantané créé, aperçu de restauration (33 fichiers vérifiés) puis annulation ; contrôle de mise à jour d'un émulateur depuis Systèmes (« déjà à jour » pour Stella ; aucune mise à jour disponible sur la machine de test, la mise à jour réelle reste à rejouer).
- L'onglet Téléchargements est sorti de la page principale (audit R-17) avec ses propres données : son actualisation toutes les 2 s ne redessine plus que lui. La vue choisie (« Toutes », « À corriger »…) reste retenue d'une visite à l'autre. Comportement inchangé, vérifié à la manette.

## 0.10.0-alpha.242 — passe complète, lot 5 : BIOS, annuler/reprendre, désinstallation, sans plugins voisins (19 novembre 2026)
- Nouveaux parcours rejoués à la manette seule sur la machine de test : BIOS de l'Atari 5200 installé depuis Systèmes (aperçu, confirmation, fichier placé avec l'empreinte SHA-256 déclarée) ; jeu PlayStation acquis avec choix du BIOS, annulé en cours de téléchargement puis repris là où il s'était arrêté (41,9 % puis 52,6 %), importé ; aperçu de désinstallation puis annulation ; jeu lancé par Steam avec GameDeck et DeckLink déchargés.
- Correctif : « Commodore Amiga 1200 » disparaissait des consoles de Découvrir dès qu'une console était sélectionnée. La liste des consoles reste la même quelle que soit la console choisie.
- Correctif : après « Préparer la désinstallation », plus aucun élément n'avait le focus. Le focus va maintenant sur « Annuler », jamais sur la confirmation d'une suppression.
- Interface en anglais : « candidat(s) documentaire(s) », « core(s) … compatible(s) », « Compilation » et « Sortie » s'affichaient en français ; un test refuse désormais tout texte français écrit en dur hors des traductions.
- DeckLink 0.6.22 vérifiée après un vrai redémarrage de la machine de test : présence publiée sans ouvrir le menu d'accès rapide.

## 0.10.0-alpha.241 — passe complète, lot 4 : parcours complets à la manette (19 novembre 2026)
- Parcours rejoués à la manette seule sur la machine de test, de Découvrir à « Jouer » : console Atari 2600, fiche, choix de la source, vérification, préparation de l'acquisition, confirmation, tâche terminée, console filtrée dans la bibliothèque, raccourci Steam, profil des manettes, lancement par Steam (« 3-D Genesis » sous Stella). Avec GameSourceHub injoignable (délai ou refus), Découvrir affiche un message clair dès 2 s et la bibliothèque répond en moins de 0,3 s.
- Correctif : après « Préparer l'acquisition autorisée », le focus tombait sur « Annuler cette vérification », juste sous le nouveau bouton de confirmation ; un second appui sur A annulait la vérification au lieu de la confirmer. Le focus va désormais sur la confirmation dès qu'elle apparaît.
- Correctif : sur la fiche d'un jeu, « haut » depuis « Retour aux résultats » posait le focus sur un bouton « Suivant » invisible de la liste masquée, et « bas » ne le ramenait pas. Même défaut dans Systèmes, sur « Modifier le profil ». Les listes ne sont plus du tout affichées derrière une fiche ou une console.

## 0.10.0-alpha.240 — passe complète, lot 3 : noms de fichiers étrangers, remappage en attente, mentions des composants tiers (19 novembre 2026)
- Un seul fichier dont le nom n'est pas en UTF-8 (nom en Latin-1 ou en Shift-JIS, courant dans les dossiers de ROM venus d'ailleurs) faisait échouer tout le scan : aucun jeu du dossier n'était importé. Ces fichiers et dossiers sont désormais écartés et comptés (« N ignorés (nom non UTF-8) »), le reste du dossier est importé.
- Un chemin trop long (plus de 255 octets pour un nom) choisi comme dossier de ROM, de BIOS, de sauvegardes, d'installation ou de téléchargement est refusé avec un message clair, au lieu d'une erreur système. L'import d'un fichier de réglages au chemin trop long est refusé de même.
- Remappage des manettes demandé en jeu : pendant la partie, la liste des processus n'est plus relue toutes les 0,75 s mais toutes les 3 s. Un remappage qui ne peut pas s'appliquer (raccourci retiré, profil modifié) est réessayé à intervalles qui doublent, puis abandonné après 6 essais ; il reste affiché avec son erreur jusqu'à « Annuler », et le panneau ne le surveille plus toutes les 2 s.
- « Jouer » affiche « Lancement en cours… » dès l'appui : le premier lancement, qui crée le raccourci Steam, prenait près d'une seconde sans autre signe qu'un bouton grisé.
- Mentions des composants tiers : `THIRD_PARTY_NOTICES.md` (`@decky/api` LGPL-2.1, `react-icons` MIT avec les icônes Font Awesome sous CC BY 4.0), recopié en tête de l'interface compilée ; `LICENSE` et ces mentions sont maintenant dans le paquet installable.
- Mesures sur la machine de test (1280×800) : ouverture du plugin prête en 32 à 41 ms, changement d'onglet 8 à 52 ms, fiche d'un jeu 19 à 25 ms, retour 33 à 45 ms. Passe visuelle automatique des cinq onglets et d'une fiche : aucun texte coupé, aucune police sous 12 px, rien hors écran hors des rangées à défilement.

## 0.10.0-alpha.239 — passe complète, lot 2 : backend jamais bloqué, interface plus sobre (19 novembre 2026)
- Les requêtes qui ouvrent une connexion (Store, catalogue, fichiers système, Flathub, jaquettes, mise à jour du plugin) ont maintenant leurs propres fils. Quatre lectures lentes de GameSourceHub ne laissent plus le panneau d'accès rapide, la bibliothèque ou la présence en « Chargement… » sans fin.
- Le panneau, la présence et le suivi des tâches n'attendent plus un backend occupé : après 6 s, « ROMDeck est occupé ; nouvel essai dans un instant », puis nouvel essai.
- Fin d'une rafale de tâches de prérequis (un BIOS en plusieurs fichiers) pendant une partie : la préparation du jeu est calculée une seule fois, après la dernière tâche, et hors du fil de la tâche ; plus rien n'est annoncé une fois le plugin déchargé.
- Téléchargements : une liste de tâches inchangée ne redessine plus toute la page toutes les 2 s, et l'onglet comme les notifications partagent une seule lecture des tâches. Le nombre de manettes suit les branchements annoncés par Steam au lieu d'être relu toutes les 2 s.
- Deux méthodes d'import de fichiers système interrogeaient GameSourceHub sans être reconnues comme réseau : trouvées par un nouveau test, corrigées.

## 0.10.0-alpha.238 — firmware PS Vita importé, Amiga 1200 dans Découvrir (19 novembre 2026)
- Firmware PS Vita : le joueur copie dans son dossier BIOS les deux paquets de mise à jour qu'il a téléchargés sur le site de Sony, `PSVUPDAT.PUP` (système) et `PSP2UPDAT.PUP` (polices). Systèmes › PlayStation Vita les détecte (nom sans tenir compte de la casse, taille plausible, en-tête `SCEUF`, aucun lien symbolique suivi) et propose « Installer dans Vita3K ». ROMDeck lance alors `Vita3K --firmware` pour chaque paquet manquant, sans shell et sans ouvrir l'interface de Vita3K, dans une tâche suivie dans Téléchargements, puis vérifie que les dossiers `os0`, `vs0` et `sa0` sont remplis. ROMDeck ne télécharge jamais lui-même le firmware de Sony.
- La fiche d'un jeu PS Vita distingue maintenant « firmware importé, pas encore installé » (avec le chemin vers Systèmes) de « firmware absent ».
- Découvrir propose « Commodore Amiga 1200 » juste après l'Amiga : ce sont les jeux AGA du catalogue Amiga de GameSourceHub, lus par son filtre `flag=aga`. Les fiches, l'acquisition et l'installation se rangent dans la console Amiga 1200 ; la vérification de plateforme accepte les jeux Amiga de GameSourceHub pour cette console, et elle seule.
- Les jeux sur plusieurs disquettes nommées par lettres (« (Disk A) » à « (Disk D) ») forment aussi un seul jeu avec sa liste `.m3u`, dans l'ordre. Auparavant l'acquisition échouait (« 4 fichiers compatibles, choix unique impossible »). Les lettres ne sont lues que pour les disquettes, jamais pour les CD.
- Vérifié sur la machine de test : les deux paquets copiés dans le dossier BIOS sont installés par ROMDeck en une tâche (`os0` 7 Mo, `vs0` 106 Mo, `sa0` 91 Mo), l'avertissement de la fiche de vitaSnake disparaît et le jeu atteint son menu par Steam. Découvrir affiche « Commodore Amiga 1200 » (128 jeux) ; « Air Bucks (AGA) » et « 1869 (AGA) » (4 disquettes A à D) sont acquis, ajoutés à Steam et démarrent sous PUAE en Amiga 1200 avec toutes leurs disquettes. Limite : ces deux jeux s'ouvrent sur le bureau Workbench de leur disquette et se lancent à la souris ; ROMDeck ne démarre pas le programme à leur place.

## 0.10.0-alpha.237 — revérification des 87 consoles, PS3 sans boîte de dialogue, audit v3 (18 novembre 2026)
- Passe complète par Steam sur la machine de test : un jeu par console, 87 consoles, captures à l'appui. Aucune régression depuis la passe du 16/11 ; Atari 7800, Vectrex et Switch revérifiés avec les jeux de référence (Asteroids, Armor Attack, Balatro).
- PS3 : RPCS3 installé depuis Flathub demandait à chaque démarrage « Unofficial Build Warning… use this build anyway? », avec « No » (quitter) comme bouton par défaut : impossible à franchir à la manette. ROMDeck le lance désormais par `env -u FLATPAK_ID` dans son propre bac à sable, sans shell ; le jeu démarre directement.
- Présence pour DeckLink : quand un jeu ROMDeck tourne, le démarrage d'une autre application n'annonce plus « inactif » (DeckLink oubliait le jeu en cours). Si un autre plugin a coupé l'écouteur d'événements de ROMDeck (GD-DL-020), la fin d'une tâche de prérequis pendant une partie est quand même annoncée, par le notificateur des tâches.
- Le panneau en jeu reçoit l'AppID que Steam fait tourner : il ne parcourt plus `/proc` toutes les 2 s, et le plan des manettes est gardé 5 s.
- La liste des tâches n'occupe plus la boucle d'événements de Decky ; les signatures des images Steam restent en mémoire au lieu d'être relues à chaque image.

## 0.10.0-alpha.236 — disquettes IPF sous PUAE (18 novembre 2026)
- GameSourceHub 0.1.348 publie `capsimg.so`, la bibliothèque dont PUAE a besoin pour les disquettes IPF, comme membre d'une archive officielle (`rsn8887/capsimg` 1.2, licence SPS, usage non commercial). Depuis Systèmes › Commodore Amiga › fichiers de support, ROMDeck télécharge cette archive, vérifie sa taille et son SHA-256, en extrait le seul fichier Linux de la machine, le vérifie de nouveau (taille, SHA-256, en-tête ELF), puis le place dans le dossier BIOS, après aperçu et confirmation, sans jamais écraser un fichier présent.
- La fiche d'un jeu IPF sous PUAE sans `capsimg` indique maintenant où l'installer.
- Vérifié par Steam sur la machine de test : « Alien Breed 3D (Europe) (AGA) », qui restait sur « insérez une disquette », atteint son écran titre sous PUAE en Amiga 1200.

## 0.10.0-alpha.235 — jeux Amiga du Store : Kickstart par modèle, jeux sur plusieurs disquettes (18 novembre 2026)
- GameSourceHub 0.1.347 répond à retour au catalogue : un seul Kickstart est demandé, au choix selon le modèle (A500, A600 ou A1200), et celui du modèle du jeu est désigné d'après son titre. ROMDeck le présélectionne (« modèle du jeu ») ; le joueur peut en choisir un autre. Les acquisitions Amiga du Store aboutissent de nouveau.
- Un jeu livré en plusieurs disquettes dans une même archive (« … (Disk 1).ipf », « … (Disk 2).ipf ») s'installe en entier dans un dossier, avec une liste `<Titre>.m3u` qui devient l'entrée de la bibliothèque. Les disquettes n'apparaissent pas comme des jeux séparés, et la désinstallation retire le dossier entier. PUAE lit la liste ; Amiberry reçoit la première disquette et toutes les autres dans son échangeur de disquettes.
- Sous PUAE, un jeu au format IPF sans la bibliothèque `capsimg` est signalé, sans blocage, avec le conseil de choisir Amiberry ; demande transmise à GameSourceHub.
- Vérifié par Steam sur la machine de test : « Alien Breed 3D (Europe) (AGA) » acquis depuis le Store avec le Kickstart A1200, ses deux disquettes installées, écran titre sous Amiberry en Amiga 1200. Sous PUAE, le Kickstart est trouvé mais le jeu attend sa disquette (IPF sans `capsimg`).

## 0.10.0-alpha.234 — Amiga 600 et 1200 (18 novembre 2026)
- GameSourceHub range tous les jeux Amiga sous une seule plateforme ; ses versions AGA portent le drapeau `aga` et « (AGA) » dans leur nom. Amiberry démarre désormais un jeu dont le nom porte « (AGA) » ou « (A1200) » en Amiga 1200, et « (A600) » en Amiga 600, au lieu de l'Amiga 500 de la console, puis lui donne le Kickstart de ce modèle s'il est présent. Même règle par un lancement direct et par Steam.
- Constat transmis à GameSourceHub : l'aperçu d'acquisition d'un jeu Amiga exige à la fois les Kickstart A500, A1200 et les deux ROM de la CD32, dont aucun n'est téléchargeable. Toute acquisition Amiga depuis le Store est donc refusée tant que le joueur n'importe pas ses propres Kickstart ; ROMDeck ne contourne pas ces exigences. GameSourceHub n'a pas non plus de plateforme Amiga 600 ou 1200, ni de filtre par drapeau.
- Non vérifié en jeu : aucun Kickstart A600/A1200 sur la machine de test, et aucun jeu Amiga acquérable.

## 0.10.0-alpha.233 — PlayStation Vita avec Vita3K (18 novembre 2026)
- Vita3K s'installe depuis Systèmes : il n'existe pas sur Flathub, ROMDeck télécharge donc l'AppImage officielle d'une build numérotée et immuable (`Vita3K-builds`, build 4377), vérifiée par sa taille et son SHA-256, puis l'extrait dans `~/Applications/Vita3K.AppDir`, comme Eden. Une fois extraite, l'AppImage ne se met plus à jour seule.
- Les jeux PS Vita (`.vpk`) se lancent en plein écran par l'interface simple de Vita3K, sans son interface complète ni son assistant de premier démarrage. Au premier lancement, Vita3K installe le jeu ; ensuite, ROMDeck le lance directement par son identifiant (lu dans le `param.sfo` du `.vpk`) au lieu de le réinstaller à chaque fois. Une autre version du même jeu est réinstallée. Même règle pour un lancement direct et par Steam.
- La fiche signale, sans bloquer, l'absence du firmware PS Vita ou de son paquet de polices dans Vita3K : les homebrews démarrent sans, beaucoup de jeux du commerce non.
- L'installation des émulateurs portables (Eden, Vita3K) est commune : même vérification, même extraction atomique, mêmes sauvegardes.
- Vérifié par Steam sur la machine de test : Vita3K installé par ROMDeck, « vitaSnake » (homebrew libre, GPL-3.0) installé au premier lancement puis lancé par `-r GRZB00002`, menu du jeu en plein écran. La PlayStation Vita devient une console vérifiée (87 sur 96). Le catalogue GameSourceHub ne propose encore aucune version PS Vita téléchargeable.

## 0.10.0-alpha.232 — six émulateurs de plus (18 novembre 2026)
- Nouveaux émulateurs, proposés après ceux qui existaient pour chaque console (le choix automatique ne change pas) et installables depuis Systèmes : **VICE** (C64, VIC-20, Commodore 16/Plus 4), **Amiberry** (Amiga 500, 600, 1200 et CD32), **SameBoy** (Game Boy, Game Boy Color), **bsnes** (Super Nintendo), **BlastEm** (Mega Drive) et **puNES** (NES). GameSourceHub les connaît tous ; les paquets Flathub et leurs options ont été vérifiés.
- VICE lance le programme de la machine (`x64sc`, `xvic`, `xplus4`) en plein écran sans barres, et donne à une cartouche VIC-20 l'option de son adresse (`.20`, `.40`, `.60`, `.a0`, `.b0`). Amiberry démarre sans son interface, avec le modèle de la console et, s'il est présent, le Kickstart du joueur (`-r`, et `-K` pour la CD32), par un lancement direct comme par Steam.
- Un émulateur choisi explicitement dans Systèmes s'installe à côté de celui qui est déjà détecté ; seul le choix automatique garde l'émulateur en place.
- SameBoy n'est pas proposé pour un jeu en ZIP, qu'il ne sait pas ouvrir ; un profil qui l'imposerait est bloqué avant le lancement avec « Cet émulateur ne lit pas ce format de fichier ».
- Vita3K n'est plus proposé à l'installation : il n'existe pas sur Flathub. Un Vita3K déjà installé reste détecté.
- Vérifié par Steam sur la machine de test : C64, VIC-20 (« A.E. ») et Plus/4 sous VICE, CD32 (« Arabian Nights », Kickstart passé par Steam) sous Amiberry, Game Boy sous SameBoy, Super Nintendo sous bsnes, Mega Drive (« Cave Story ») sous BlastEm, NES (« Nova the Squirrel ») sous puNES. La Commodore 16 / Plus 4 devient une console vérifiée (86 sur 96).
- Non retenus : DeSmuME et Snes9x en Flatpak (fenêtre avec menus, aucune option plein écran), simple64 (en fin de vie, remplacé par gopher64). Amiga 500 sous Amiberry : sans Kickstart, son ROM AROS laisse un jeu IPF du commerce sur un écran gris ; l'Amiga garde son statut « lançable mais non vérifié ».

## 0.10.0-alpha.231 — HTTPS sur CachyOS et SteamOS, noms des consoles (18 novembre 2026)
- Sur CachyOS (console de test), aucune connexion HTTPS n'aboutissait : catalogue, téléchargements, jaquettes et mise à jour du plugin échouaient sur « CERTIFICATE_VERIFY_FAILED ». L'OpenSSL fourni avec Decky Loader cherche ses certificats dans `/usr/lib/ssl`, qui existe sous Ubuntu mais pas sous CachyOS, SteamOS ni les autres systèmes dérivés d'Arch. ROMDeck utilise alors le magasin de certificats du système (`/etc/ssl/certs/ca-certificates.crt`, `/etc/ssl/cert.pem`…), toujours avec vérification du certificat et du nom d'hôte. Un test vérifie qu'aucune connexion ne passe ailleurs.
- Découvrir, en 1920×1080 : les pastilles de la rangée « Consoles » étaient coupées à deux lettres (« 3D », « N »…). Elles gardent leur largeur et la rangée défile.
- Les pastilles des consoles portent le nom du registre de ROMDeck, et non celui du catalogue (« Entex Adventure Vision » au lieu de « Entext Adventure Vision »).

## 0.10.0-alpha.230 — journal des versions en anglais (18 novembre 2026)
- `CHANGELOG.en.md` : traduction anglaise de tout le journal des versions, de la reconstruction alpha.1 à cette version. Le README et la documentation en anglais y renvoient ; sélecteur de langue en tête des deux journaux.

## 0.10.0-alpha.229 — documentation en anglais (18 novembre 2026)
- Toute la documentation publiée existe en anglais : installation, consoles prises en charge (générée comme la version française), architecture, GameSourceHub, feuille de route, validation, contribution, sécurité et index. Sélecteur de langue en tête de chaque page ; un test vérifie que chaque page française a sa version anglaise. Le journal des versions reste en français.

## 0.10.0-alpha.228 — guide et galerie en anglais (18 novembre 2026)
- `docs/USER-GUIDE.md` : guide d'utilisation en anglais, avec les libellés anglais de l'interface ; `docs/GALLERY.en.md` : galerie en anglais. Le README anglais y renvoie ; sélecteur de langue en tête des pages françaises et anglaises.

## 0.10.0-alpha.227 — README en anglais (18 novembre 2026)
- `README.en.md` : version anglaise complète du README, avec sa bannière et son tableau des consoles (généré et vérifié par la gate comme la version française) ; sélecteur de langue en tête des deux pages.

## 0.10.0-alpha.226 — badge de statut (18 novembre 2026)
- README : le badge de version (« invalid », le service de badges ne lit pas les préversions de ce dépôt) devient un badge « statut : alpha expérimentale » relié à la page des versions.

## 0.10.0-alpha.225 — nouvelle identité et dépôt plus clair (18 novembre 2026)
- Nouveau logo original (cartouche avec croix directionnelle et boutons, aux couleurs de l'interface), en versions icône, logo horizontal pour fonds sombre et clair, et bannière ; l'ancien logo reprenait un personnage de jeu existant.
- README refait : bannière, badges (version tenue à jour automatiquement), animation de la navigation à la manette, points forts, tableau des consoles qui fonctionnent par fabricant (généré depuis le code et vérifié par la gate), captures en grille, schéma du fonctionnement, installation en quatre étapes, touches, questions fréquentes.
- Galerie complète (`docs/GALLERY.md`) : onze captures de la version courante et l'animation.
- `docs/CONSOLES.md` classé par fabricant, avec une colonne « Vérifiée ».
- Racine du dépôt allégée : `CONTRIBUTING.md` et `SECURITY.md` rejoignent `docs/`, la configuration Rollup rejoint `scripts/`.

## 0.10.0-alpha.224 — focus manette quand Steam n'a pas le focus du navigateur (18 novembre 2026)
- Rattrapage du focus manette : ROMDeck ne se fie plus au seul focus du navigateur. Sur certaines machines (console de test), aucune fenêtre de Steam ne le garde quelques secondes après un clic de souris, alors que la manette pilote toujours Steam ; ROMDeck refusait alors de replacer la sélection. Il interroge maintenant la navigation de Steam, et ne prend jamais la main quand un menu latéral est ouvert.

## 0.10.0-alpha.223 — sauvegardes avant mise à jour d'émulateur, export des réglages (18 novembre 2026)
- Avant de mettre à jour un émulateur, ROMDeck copie ses sauvegardes dans une archive (`save-snapshots/before-emulator-update/` dans ses données), jamais supprimée automatiquement. La tâche indique le nombre de fichiers copiés (F-08).
- Paramètres › Exporter ou importer les réglages : un fichier avec les dossiers, les options et le profil d'émulateur de chaque console. L'import montre d'abord ce qui sera appliqué et ce qui est refusé sur cette machine (dossier ou exécutable absent), puis demande confirmation (F-12).

## 0.10.0-alpha.222 — jaquettes sans catalogue, mode bibliothèque seule (18 novembre 2026)
- Option « Jaquettes libretro pour les jeux sans catalogue », désactivée par défaut : un jeu sans fiche de catalogue affiche la jaquette publiée par thumbnails.libretro.com d'après le nom de son fichier (nommage No-Intro). Le nom des jeux concernés est alors envoyé à ce serveur ; une jaquette absente laisse la vignette dessinée (G-04).
- Option « Bibliothèque seule » : masque Découvrir ; ROMDeck gère seulement les jeux locaux, les émulateurs et BIOS restent installables depuis Systèmes (F-11).
- L'archive installable ne contient plus les captures du README.

## 0.10.0-alpha.221 — dépôt public, sans GameSourceHub, DeckLink facultatif (18 novembre 2026)
- Nouveau README : avertissement « projet expérimental », captures de la version courante, fonctionnalités, fonctionnement, ce que ROMDeck ne fait pas, installation, touches de la manette, indépendance vis-à-vis des autres projets. Documentation publiée réécrite et rangée : guide, installation, consoles prises en charge (générée depuis le registre, 85 consoles vérifiées sur 96), architecture, GameSourceHub, feuille de route, validation.
- L'archive source ne contient plus que le produit, ses tests et sa documentation : les notes de travail, journaux de session et retours entre projets restent hors de la publication, et la vérification de l'archive le contrôle.
- Sans catalogue configuré, Découvrir explique ce qu'est GameSourceHub et propose « Utiliser ce catalogue » ou « Continuer sans catalogue » (G-01). Systèmes indique comment installer un core depuis RetroArch quand il n'y a pas de catalogue (G-02). Un test vérifie que démarrage, analyse, bibliothèque, prérequis, BIOS locaux, manettes et raccourci Steam fonctionnent sans catalogue et sans aucune connexion réseau (G-03, G-05).
- Fiche d'un jeu : sans DeckLink installé, le groupe s'appelle « Steam » et le bloc multijoueur disparaît (I-01).
- Paramètres : la barre de raccourcis, sur deux lignes, ne cache plus la section atteinte ni le réglage sélectionné.
- Découvrir retrouve la dernière console à chaque ouverture de la page, et pas seulement au chargement du plugin.

## 0.10.0-alpha.220 — présence pour DeckLink, intégration Steam et filtres rapides (18 novembre 2026)
- DeckLink : ROMDeck annonce lui-même l'état de ses jeux par l'événement `deck-presence:update`. L'annonce part au chargement, en réponse à `deck-presence:request`, au lancement et à l'arrêt d'un jeu ROMDeck signalés par Steam, et à la fin d'une installation de BIOS, d'émulateur ou de core pendant une partie. Rien n'est émis sur minuterie. Le contenu est celui que DeckLink reçoit déjà par RPC, sans chemin ni session ; la joignabilité n'est jamais « prête » dans un événement (E-01).
- Option : collections Steam « ROMDeck · <console> », désactivée par défaut. Seuls les raccourcis gérés par ROMDeck y sont rangés ; un jeu ajouté à la main y reste, et vos collections ne sont jamais touchées. La désactiver supprime seulement ces collections (R-14).
- Option : « ROMDeck » dans le menu du bouton Steam, sous Bibliothèque, désactivée par défaut. Si Steam a changé ce menu, rien n'est ajouté (R-15).
- Bibliothèque : filtres rapides sans clavier, « Jamais lancés », « Ajoutés cette semaine », « À plusieurs (2 joueurs et plus) » et une lettre de A à Z (R-21).

## 0.10.0-alpha.219 — notifications, Découvrir mémorisé, vérification de la bibliothèque (18 novembre 2026)
- Notifications Steam de fin de tâche : « Prêt à jouer : <jeu> » après une installation, et les échecs. Elles concernent les installations, imports, émulateurs, BIOS et vérifications, jamais l'analyse ni les actualisations du catalogue. Pendant une partie, elles attendent le retour dans Steam. Un lancement arrêté par ROMDeck (BIOS manquant, profil modifié…) est aussi annoncé (R-09, F-03).
- Découvrir rouvre la dernière console et les derniers filtres. Sans console choisie, il propose « Dernière console » et les consoles dont des jeux sont installés. Une console retirée du catalogue est oubliée (R-07).
- Dialogue manettes : un premier écran court (joueurs, type de contrôleur, mode, « Lancer » en premier). Tests, calibrage, boutons, profil réutilisable et identification sont sous « Options avancées » (R-12).
- Paramètres › Analyse : « Vérifier ma bibliothèque » recalcule l'empreinte des jeux installés par ROMDeck et liste ceux qui ont changé ou disparu. Rien n'est modifié ni supprimé (F-04).
- Stockages prêts : les dossiers RetroDECK (`retrodeck/roms`, `bios`, `saves`) et ES-DE (`ROMs`) sont proposés comme ceux d'EmuDeck, en interne et sur carte SD (F-05).
- DeckLink, fiche d'un jeu : « Vérifier la préparation réseau » remplace « Préparer une invitation ». Les invitations arriveront avec les salons vérifiés (R-20).

## 0.10.0-alpha.218 — fiche de jeu et Paramètres à la manette (18 novembre 2026)
- Fiche d'un jeu de la bibliothèque : jaquette, titre, console, dernière partie et « Jouer » en tête. Le reste est rangé en quatre groupes repliables : prérequis, émulateur et manettes, Steam et DeckLink, fichier et sauvegardes. Seul le premier est ouvert ; les groupes ouverts sont mémorisés. Le chemin du fichier passe dans « Fichier et source » (U-01, R-19).
- « Jouer » lance directement par Steam quand le dialogue manettes ne changerait rien : profil ROMDeck déjà préparé et inchangé pour les manettes présentes, ou émulateur sans profil ROMDeck avec une seule manette. Sinon, « Configurer et jouer » reste le bouton principal. « Reprendre » sur l'Accueil va jusqu'au jeu dans ce cas. Le panneau d'accès rapide ouvre toujours la fiche sans rien lancer (R-06).
- Manette : LB/RB changent d'onglet. LT/RT passent à la page suivante ou précédente de la liste de filtres sélectionnée, sinon des résultats. Y réinitialise les filtres de Découvrir. Une ligne d'aide rappelle les touches en bas de l'écran (R-10, U-02, U-03).
- Découvrir : « Vérifier le Store » est à côté de « Tout réinitialiser », au-dessus de la grille. Bibliothèque : la pagination affiche « Page x / y » et le nombre de jeux (U-02, R-08).
- Paramètres › Dossiers : chaque dossier de ROMs, BIOS ou sauvegardes est une ligne, avec son état et « Retirer ». « Ajouter un dossier » ouvre le sélecteur Steam ; la saisie d'un chemin reste possible. Chaque changement est enregistré aussitôt, et un dossier refusé l'est sur le moment. Le premier dossier BIOS, celui où ROMDeck installe, peut être choisi (O-03).
- Les réglages oui/non sont des interrupteurs Steam : conserver les téléchargements, téléchargements inachevés et anciennes versions dans le nettoyage, « Seulement pour mon émulateur » (O-02).
- Sauvegardes des jeux : une seule section pour tous les émulateurs, avec « Tout mettre dans ~/Emulation/saves » (O-04).
- Réglages avancés : fréquence d'actualisation du catalogue, taille du cache des images et limite de l'empreinte complète à l'analyse. Le cache des images respecte maintenant sa taille ; les images les plus anciennes sont retirées au-delà (O-01).
- Store : quand le domaine d'un lien direct n'est pas autorisé, l'aperçu propose « Autoriser le domaine … publié par GameSourceHub », puis refait les contrôles (O-05).
- Systèmes : « Enregistrer le profil » est placé juste sous l'exécutable et les arguments, et n'est actif qu'après une modification (U-09).
- « Retirer de la bibliothèque » est un bouton neutre qui précise « aucun fichier supprimé ». « Préparer la désinstallation » précise « supprime le fichier du jeu · sauvegardes conservées » (U-06).
- Texte secondaire agrandi à 14 px au minimum, pour une lecture à distance sur un téléviseur (R-11).

## 0.10.0-alpha.217 — manettes : Switch et Wii vérifiées en jeu (18 novembre 2026)
- Un jeu dont le profil manettes ROMDeck est préparé pour Ryubing, PCSX2, Eden, melonDS ou Azahar se lance de nouveau après la première partie. Ces émulateurs réécrivent leur configuration en quittant, et le lanceur Steam refusait le lancement suivant (« profil manettes modifié »). Il vérifie maintenant uniquement les réglages posés par ROMDeck.
- Switch / Ryubing : la fiche signale quand le joueur 1 est au clavier, ce qui est le réglage par défaut de Ryubing. « Configurer les manettes » associe alors la manette. Il faut qu'elle soit branchée pendant la préparation.
- Switch / Eden : la manette fonctionne. Eden recevait un identifiant de manette qui ne pouvait pas correspondre, et des numéros de boutons qu'il ne lit pas. Un profil Eden préparé avec une version précédente est marqué à refaire.
- Vérifié sur la machine de test, par Steam : Balatro sous Ryubing et sous Eden (partie lancée, tutoriel), et un jeu Wii sur disque sous Dolphin avec le profil par jeu (écran titre passé, pointeur de la Wiimote sur le stick droit).

## 0.10.0-alpha.216 — audit : manette, Steam et cohabitation (18 novembre 2026)
- Un bouton désactivé pendant une action reste le même bouton et garde le focus de la manette. Il était remplacé par un texte, et le focus devait être rattrapé après coup (R-01, GD-).
- Panneau en jeu : si le dernier lancement par Steam a été arrêté par ROMDeck (BIOS manquant, profil manettes modifié, émulateur déjà ouvert…), la raison s'affiche, avec « Ouvrir la fiche ». En mode jeu, les notifications du bureau ne s'affichent pas (R-05).
- Le panneau en jeu interroge ROMDeck toutes les 2 s pendant une partie, et toutes les 10 s sinon (R-18).
- Steam : en plus de la jaquette, ROMDeck pose le bandeau, le logo et la capsule horizontale quand GameSourceHub les fournit (R-13). Une image déjà posée par un autre plugin (SteamGridDB…) ou par vous est conservée, jamais écrasée (C-03).
- Cohabitation : ROMDeck ne reprend plus le focus quand un autre plugin a une fenêtre ouverte ou un contrôle actif (C-02). Il n'écrit plus dans le conteneur de défilement partagé de Steam (C-04). Le plugin passe à `api_version` 2, avec des dépendances Decky épinglées, et signale les composants Steam introuvables après une mise à jour de Steam (C-06).
- Textes : les derniers libellés français codés en dur (Joueur, Manette, Choix…, disponibles) suivent la langue de Steam. Le contrôle de la gate les repère désormais (R-04).
- « Vérifier les BIOS locaux » affiche une liste (présent / absent) au lieu de JSON brut (U-04). « Vérifier SHA-256 » d'un jeu de plus de 256 Mio devient une tâche, avec progression et annulation (U-05).
- Fiche GameSourceHub : les captures sont derrière « Voir les captures (n) », et leurs images ne se chargent qu'à l'ouverture (U-07). Téléchargements : « Annuler… » demande une confirmation et rappelle que la reprise reste possible (U-08).
- Traduction de l'interface : les nœuds ajoutés en même temps ne sont plus parcourus plusieurs fois (P-07).

## 0.10.0-alpha.215 — audit : performances et robustesse du backend (18 novembre 2026)
- Une installation de BIOS, un import de BIOS ou un core RetroArch n'attend plus derrière deux longs téléchargements : ces tâches courtes ont leur propre file (R-16).
- Panneau en jeu : la liste des processus est lue une seule fois par actualisation, et non plus jusqu'à douze fois avec un calcul de disponibilité complet pour chaque jeu récent (P-02).
- Ouvrir une fiche ne calcule plus trois fois la disponibilité du même jeu en parallèle : les demandes simultanées partagent un seul calcul (P-03).
- Bibliothèque : un fichier vu présent n'est revérifié qu'une fois par minute, au lieu de réveiller un disque externe à chaque page (P-04).
- Recherche dans la bibliothèque environ 7 fois plus rapide sur une grande collection (20 000 jeux : 160 ms → 21 ms). La détection des jeux multi-disques ne s'applique plus qu'aux fichiers concernés (P-05).
- « Retrouver le fichier » et le rattachement d'un jeu déplacé fonctionnent pour les images de disque trop grosses pour une empreinte complète (CD, DVD). Elles sont reconnues par leur taille, leur début et leur fin, et la fiche le précise. Base en version 21, sauvegardée avant migration (B-02).
- Mise à jour du Store : le jeu installé n'est plus lu deux fois en entier avant le téléchargement. Son empreinte enregistrée est réutilisée tant que le fichier n'a pas changé (B-05).
- La détection des émulateurs installés est réutilisée pendant 5 s si leurs dossiers n'ont pas changé, et refaite dès qu'un émulateur est installé ou mis à jour (B-10).
- Paramètres › Espace disque : nouvelle section « copies de sécurité ROMDeck ». Elle mesure les anciennes copies de la base et les anciennes versions des jeux mis à jour. Les copies de la base au-delà des trois plus récentes sont supprimables. Les anciennes versions de jeux ne le sont que si on les inclut, et jamais pendant une mise à jour inachevée. Tout se fait après confirmation. Les sauvegardes de parties et les réglages d'émulateurs sont seulement comptés (B-11).
- Le démarrage du plugin ne lit plus l'en-tête de chaque disque Atari 800. Cette préparation se fait en arrière-plan pour les raccourcis Steam, et au lancement depuis ROMDeck (B-12).
- Analyse de la bibliothèque : une barre animée et le nombre de fichiers remplacent un pourcentage qui ne voulait rien dire (B-15).
- L'ancien chemin de téléchargement direct `download_release` n'est plus exposé à l'interface, et refuse une version sans SHA-256 (B-16).

## 0.10.0-alpha.214 — corrections de l'audit, suite (18 novembre 2026)
- Une erreur d'affichage de ROMDeck n'emporte plus la page ni le menu d'accès rapide partagé avec les autres plugins. Un message s'affiche, avec « Réessayer » (C-01).
- Téléchargements : l'onglet compte jusqu'à 100 tâches, et non plus 30 au maximum (B-07).
- La progression d'un téléchargement ou d'une installation n'est plus écrite en base à chaque bloc de 1 à 2 Mio, mais au plus quatre fois par seconde (B-08).
- La boucle qui applique les remappages manette demandés en jeu ne se réveille plus en permanence sans demande en attente (B-09).
- Un BIOS importé est lu une seule fois pour ses empreintes, et non plus jusqu'à trois (B-06).
- La barre d'extraction du firmware Switch va jusqu'au bout (B-13).
- « Update déjà appliquée » ne masque plus un autre problème réel, comme un dossier d'installation hors ligne (B-14).
- Vérifié sur la machine de test : page et Bibliothèque affichées ; Téléchargements « All (100) ».

## 0.10.0-alpha.213 — GameSourceHub 0.1.345 (18 novembre 2026)
- GameSourceHub 0.1.345 ajoute la source de l'artefact (`source`) dans la requête de résolution des hébergeurs. ROMDeck alpha.211-212 refusait ce contrat, et les jeux Switch par Pixeldrain n'étaient plus acquérables. ROMDeck accepte ce champ s'il est égal à la source de l'artefact, et le transmet tel quel.
- Les pages de partage que le résolveur marque `fallback_page` / `downloadable: false` ne sont plus prises comme cible.
- Vérifié sur la machine de test : l'aperçu d'acquisition de Balatro (Pixeldrain) est de nouveau prêt.

## 0.10.0-alpha.212 — corrections de l'audit du 17 novembre (18 novembre 2026)
- Corrections de robustesse, de manette et de cohabitation :
  - deux demandes simultanées de la même jaquette ne se gênent plus (R-02, GD-) ;
  - les appels qui lisent le disque, la base ou le réseau ne bloquent plus le reste de ROMDeck pendant qu'ils s'exécutent (R-03) ;
  - un `metadata.json`, un `.exe` ou un `.conf` posé hors d'un dossier console n'apparaît plus comme un jeu (B-01) ;
  - changer de dossier de sauvegardes retire à l'émulateur Flatpak l'accès à l'ancien dossier (B-03) ;
  - l'absence de `readelf` est signalée avant le téléchargement d'un core RetroArch, plus après (B-04) ;
  - une action sur une fiche ne recharge plus deux fois la page, ni les filtres du Store (P-01).
- Vérifié sur la machine de test : la Bibliothèque se charge (24 jeux) ; le Store Switch donne 1 336 jeux, ou 440 avec « Téléchargeable par ROMDeck ».

## 0.10.0-alpha.211 — jeux Switch du Store (17 novembre 2026)
- GameSourceHub 0.1.342-0.1.344 (réponse à retour au catalogue) : ROMDeck télécharge maintenant les jeux dont le lien est une page d'hébergeur que GameSourceHub résout lui-même (Pixeldrain, GoFile, MultiUp, MediaFire, Rootz). Le contrat de résolution est suivi exactement, et le fichier obtenu est validé comme avant. Un lien qui exige un compte, un cookie ou une étape humaine reste refusé.
- Store : « Téléchargeable par ROMDeck » ne montre que les jeux qui ont au moins un lien direct ou résolu (440 jeux Switch, contre 1 336 qui n'ont parfois que des pages).
- Un firmware Switch déjà installé par ROMDeck est de nouveau reconnu, et peut être choisi sans nouveau téléchargement. Son contrôle d'intégrité échouait sur ses 238 fichiers.
- Les titres de jeux et noms de raccourcis Steam n'incluent plus les étiquettes d'uploader des fichiers Switch (`[0100…]`, `[v0]`, `(site.com)`).
- Vérifié sur la machine de test : Balatro (Switch, 83 Mio sur Pixeldrain) est téléchargé, importé, puis lancé par son raccourci Steam sous Ryubing, jusqu'à l'écran titre.

## 0.10.0-alpha.210 — manette DS, 3DS et N64 (17 novembre 2026)
- Passe « entrée » sur les émulateurs autonomes, jeux lancés par Steam sur la machine de test. Mesen, mGBA, Stella, Flycast, Ryubing, openMSX et MAME réagissent à la manette. gopher64 (N64), melonDS (DS) et Azahar (3DS) ne réagissaient pas : par défaut, leur configuration n'associe aucune manette, ou seulement le clavier.
- Nouveaux profils manettes pour melonDS et Azahar (« Configurer les manettes » sur la fiche du jeu). ROMDeck associe la manette Steam dans leur configuration, boutons Nintendo par position, après une sauvegarde restaurable. Seules ses propres clés sont contrôlées et restaurées, car ces émulateurs réécrivent leur fichier en quittant.
- La fiche du jeu et le raccourci Steam signalent aussi « manette à configurer » pour gopher64, melonDS et Azahar.
- Vérifié sur la machine de test :
  - les trois bancs de test réagissent à A une fois le profil préparé ;
  - après retour arrière, les configurations d'origine sont revenues.

## 0.10.0-alpha.209 — la manette répond dans Dolphin (17 novembre 2026)
- Sessions de 3 minutes lancées par Steam sur la machine de test. L'image et le son tiennent sur RetroArch, DuckStation, xemu, gopher64, Dolphin et PCSX2. La manette répond sur les trois premiers, pas dans Dolphin ni dans PCSX2 :
  - leur configuration d'origine associe le joueur 1 au clavier (Dolphin) ou à rien (PCSX2) ;
  - la fiche du jeu et le raccourci Steam le signalent maintenant (« manette à configurer ») ;
  - le conseil donné dit ce que fait « Configurer les manettes » pour chaque émulateur.
- Dolphin : le profil manettes de ROMDeck n'avait jamais d'effet.
  - Dolphin ignore les assignations de manette passées en ligne de commande. Il ne les lit que dans sa configuration ou dans un profil désigné par les réglages du jeu.
  - Dolphin 2509 et suivants (SDL3) nomment aussi la manette Steam « Xbox 360 Controller » au lieu de « X360 Controller ».
  - ROMDeck écrit désormais un profil Dolphin par joueur, au nom de manette de la version installée. Il le désigne dans les réglages du seul jeu (`GameSettings/<ID>.ini`, section `[Controls]`) ; le fichier est sauvegardé s'il existait, et la configuration globale n'est pas modifiée.
  - L'identifiant est lu dans l'image : ISO, RVZ, WIA, GCZ, CISO, WBFS, ou premier disque d'un `.m3u`.
  - Le retour arrière remet les réglages du jeu comme avant.
  - Si Dolphin passe de SDL2 à SDL3, ROMDeck corrige le nom dans ses profils.
  - Un ancien profil reste signalé tant qu'il n'est pas refait.
- Vérifié sur la machine de test (Dolphin 2609b) :
  - 18 Wheeler passe de « Press the A Button to create a new file » à l'écran titre ;
  - 7 Sins (PCSX2, profil ROMDeck) avance jusqu'au tutoriel ;
  - les deux profils ont ensuite été retirés, et la configuration d'origine est intacte.

## 0.10.0-alpha.208 — jaquettes ajoutées après l'installation (17 novembre 2026)
- Un jeu installé avant que GameSourceHub n'ait sa jaquette n'en recevait jamais sur Steam : la fiche gardée par ROMDeck n'était mise à jour qu'en ouvrant la page Store du jeu. À l'ouverture de la Bibliothèque, ROMDeck revérifie maintenant ces jeux, 4 au plus à chaque fois et chacun au plus toutes les 12 heures. Il pose aussitôt les jaquettes trouvées sur leur raccourci Steam, où que le jeu soit dans la liste.
- Vérifié sur la machine de test : GameSourceHub 0.1.339 donne une jaquette à « AcroJet » (PC-98, retour au catalogue). En ouvrant la Bibliothèque, la jaquette arrive sur son raccourci Steam.

## 0.10.0-alpha.207 — conversion Xbox en place (17 novembre 2026)
- Conversion d'un jeu Xbox Redump en XISO (à l'import et par « Convertir pour xemu ») : sur ext4 et XFS, ROMDeck retire la partition vidéo du début du fichier en place (`fallocate`, `FALLOC_FL_COLLAPSE_RANGE`). Il n'écrit plus une seconde copie de 7,4 Go, et l'opération ne prend qu'un instant. Le résultat est validé comme avant (signature XDVDFS, taille exacte).
- Ailleurs (btrfs, overlay…), ou si le fichier est partagé avec un téléchargement conservé, ROMDeck garde la copie vérifiée. L'estimation de place de l'aperçu en tient compte.
- Vérifié sur l'ext4 de la machine de test, avec une image Redump synthétique : repliement en 0,015 s, XISO valide de la taille attendue, données du jeu à la bonne position. Pas de nouveau téléchargement Xbox complet pour cet essai : le contenu produit est le même que par la copie, déjà vérifiée en jeu (alpha.192 et 198).

## 0.10.0-alpha.206 — place réellement libérée (17 novembre 2026)
- Depuis l'import par lien (alpha.204-205), un téléchargement conservé et le jeu installé peuvent partager les mêmes fichiers. Le nettoyage des téléchargements n'annonce et ne compte plus que la place réellement libérée. Il indique à part la part encore utilisée par des jeux installés.
- L'aperçu de désinstallation distingue de même la taille retirée de la bibliothèque et la place libérée.

## 0.10.0-alpha.205 — jeux en plusieurs fichiers rattachés sans copie (17 novembre 2026)
- Les jeux CUE/BIN téléchargés par ROMDeck (PS1, PC Engine CD, PC-FX…) sont aussi rattachés à la bibliothèque par des liens quand elle est sur le même disque, comme les fichiers seuls depuis l'alpha.204. La publication du dossier du jeu reste atomique.
- Vérifié sur la machine de test, téléchargements gardés temporairement :
  - « 1 on 1 (Japan) » (PS1, 7z d'un site du catalogue) : `.bin` et `.cue` de la bibliothèque partagent leur inode avec les fichiers extraits ;
  - « Alshark » (Sega CD, CHD) : même chose pour un fichier seul.
  - Après nettoyage, les jeux restent installés.

## 0.10.0-alpha.204 — place disque à l'installation (17 novembre 2026)
- Un jeu téléchargé par ROMDeck n'est plus copié dans la bibliothèque quand elle est sur le même disque que les téléchargements : il y est rattaché par un lien, après vérification de son SHA-256 comme avant. Pour un jeu Xbox, cela évite une copie de 7,4 Go et le temps qu'elle prend. Les fichiers personnels importés sont toujours copiés.
- L'aperçu d'acquisition calcule, d'après les tailles annoncées par l'inspection GameSourceHub, la place nécessaire au moment le plus chargé : contenu extrait, XISO d'un jeu Xbox Redump, et copie finale si la bibliothèque est sur un autre disque. Il bloque avant le téléchargement si cette place manque, et l'indique sinon (« Place nécessaire : environ 14,2 Gio… » pour Agent Under Fire).
- Vérifié sur la machine de test : téléchargements gardés temporairement, « Galaxy Invaders » (Gamate) installé ; le fichier de la bibliothèque et le fichier extrait partagent le même inode (deux liens). Après nettoyage, le jeu reste installé.
- GameSourceHub 0.1.337 : rien de nouveau pour ROMDeck (PS Vita, retour au catalogue et retour au catalogue inchangés).

## 0.10.0-alpha.203 — revue de sécurité des ajouts du 17 novembre (17 novembre 2026)
- Dossiers de sauvegarde (émulateurs et RetroArch) : les caractères `;`, `:`, `=` et `"` sont refusés. Le chemin sert d'autorisation Flatpak, où `;` sépare les entrées et `:` donne un mode d'accès : un dossier nommé `/x;/` aurait ouvert tout le système de fichiers à l'émulateur.
- Un dossier de sauvegarde choisi à l'intérieur de l'ancien est refusé : la copie serait descendue dans ce qu'elle écrivait. Les dossiers internes à un Flatpak étaient déjà refusés.
- Dossiers par défaut : ils sont validés avant toute création de dossier (ceux d'EmuDeck viennent d'un fichier que le joueur peut modifier).
- Relus sans défaut : nettoyage des téléchargements et suppression après installation (dossiers de tâche seulement, liens refusés, `rmtree` sans suivi des liens), conversion Xbox, assemblage Studio II, données inscriptibles de xemu, lanceur Steam.

## 0.10.0-alpha.202 — dossiers par défaut sans perte (17 novembre 2026)
- « Utiliser les dossiers par défaut » ne remplace plus les listes de dossiers (ROMs, BIOS, sauvegardes) : les dossiers par défaut passent en tête, et ceux déjà configurés restent à la suite. Leurs jeux, BIOS et sauvegardes restent donc analysés et trouvés. Les jeux installés ne sont jamais déplacés.
- Vérifié sur la machine de test : une saisie au clavier dans une ligne d'arguments ne modifie que cette ligne.

## 0.10.0-alpha.201 — champs à plusieurs lignes (17 novembre 2026)
- Corrigé : les champs « un par ligne » étaient des champs d'une seule ligne. Arguments d'un émulateur, dossiers de ROMs, dossiers BIOS, racines de sauvegardes et domaines autorisés perdaient leurs retours à la ligne à la première modification, et leurs valeurs se collaient (par exemple `runorg.mamedev.MAMEsupracan-rompath…`). Chaque valeur a maintenant son propre champ, avec « Effacer » et « Ajouter une ligne », utilisables à la manette. L'enregistrement est inchangé.
- Vérifications de la soirée, sans changement de code :
  - Flycast écrit le VMU d'un jeu jamais lancé dans le dossier choisi ;
  - les écritures de Dolphin dans l'ancienne NAND viennent de sa reprise après plantage, exécutée avant la lecture de sa configuration ;
  - les nouveaux Paramètres se parcourent à la manette sans perte de sélection ;
  - un ancien `.part` d'un site du catalogue reprend sur la machine de test ;
  - retour au catalogue envoyé (jaquettes PC-98).

## 0.10.0-alpha.200 — sauvegardes réglables : Dolphin et Flycast (17 novembre 2026)
- Dolphin : cartes mémoire GameCube (dossiers GCI par région et fichiers `.raw`) et mémoire Wii (NAND, qui contient les sauvegardes Wii et les chaînes installées) passent dans `<dossier>/dolphin-emu`. Clés `GCIFolderAPath`/`BPath`, `MemcardAPath`/`BPath` et `NANDRootPath`, d'après le source de Dolphin. Les états de sauvegarde de Dolphin n'ont pas de réglage et restent à leur place.
- Flycast : VMU et états de sauvegarde dans `<dossier>/flycast/{saves,states}` (`Dreamcast.VMUPath`, `Dreamcast.SavestatePath`). La mémoire système (`dc_nvmem.bin`) et les données NAOMI restent dans le dossier de Flycast.
- Mêmes garanties qu'en alpha.199 : copie de la configuration, copie des fichiers sans écrasement, rien de supprimé, autorisation Flatpak ajoutée puis retirée au retour, émulateur fermé obligatoire.
- Paramètres : chaque émulateur réglable affiche tous ses dossiers. Les autres disent pourquoi ils ne le sont pas, d'après leur source : PPSSPP fixe sa carte mémoire dans `~/.config/ppsspp` sous Linux ; RPCS3, Cemu et Azahar rangent les sauvegardes avec les jeux installés ; Ryujinx n'a pas de réglage ; xemu enregistre dans son disque dur virtuel.
- Vérifié sur la machine de test : Dolphin réglé (16 fichiers copiés), jeu GameCube lancé par Steam, NAND écrite au nouvel endroit. Flycast réglé (4 VMU copiés), jeu lancé ; aucune écriture de VMU pendant l'essai (homebrew).

## 0.10.0-alpha.199 — sauvegardes réglables par émulateur ; reprise des anciens téléchargements (17 novembre 2026)
- Paramètres › Dossiers : pour DuckStation (PS1) et PCSX2 (PS2), « Utiliser <dossier de sauvegardes>/<émulateur> » place les cartes mémoire et les états de sauvegarde dans `…/saves` et `…/states` (disposition EmuDeck). « Revenir aux dossiers de l'émulateur » rétablit ses propres dossiers.
- ROMDeck modifie seulement ces deux dossiers dans la configuration de l'émulateur, après en avoir gardé une copie. Il copie les fichiers existants sans rien écraser ni supprimer, et refuse si l'émulateur est ouvert (il réécrit sa configuration en quittant).
- Pour un émulateur Flatpak, ROMDeck lui donne accès au dossier choisi (autorisation Flatpak utilisateur, comme EmuDeck), puis la retire au retour. Sans elle, PCSX2 ne pouvait pas ouvrir ses cartes mémoire. Le réglage vaut aussi quand l'émulateur est ouvert hors de ROMDeck.
- Vérifié sur la machine de test : PCSX2 réglé sur `~/Emulation/saves/pcsx2`, « 7 Sins » lancé par Steam, cartes mémoire ouvertes depuis le nouveau dossier. DuckStation réglé de même.
- Les autres émulateurs restent affichés avec leurs propres dossiers (leur configuration ne nomme pas les sauvegardes avec une clé simple).
- Téléchargements interrompus avant l'alpha.197 (sans taille enregistrée) : ils reprennent aussi, sur la seule vérification du recouvrement de 64 Kio.

## 0.10.0-alpha.198 — conversion des jeux Xbox déjà installés ; revérification complète (17 novembre 2026)
- Fiche d'un jeu Xbox installé au format Redump complet : nouveau bouton « Convertir pour xemu ». Après un aperçu (taille avant et après, espace libre), ROMDeck écrit la partition de jeu à côté du fichier, la valide, puis remplace le fichier d'un seul coup et met à jour son empreinte. Le chemin ne change pas, les raccourcis Steam restent valables. Vérifié : « Agent Under Fire » (USA) converti (7,8 Go → 7,4 Go), lancé par son raccourci Steam jusqu'à l'écran titre.
- Revérification par Steam des 76 consoles prises en charge après les alpha.191 à 197 : aucune régression.

## 0.10.0-alpha.197 — reprise des téléchargements sans validateur (17 novembre 2026)
- Un téléchargement interrompu ou annulé chez un hôte qui n'envoie ni ETag ni SHA-256 (un site du catalogue derrière Cloudflare) repart maintenant de là où il s'était arrêté, au lieu de recommencer à zéro.
- Sécurité de la reprise : la taille totale est enregistrée au premier téléchargement, et les 64 Kio qui précèdent la coupure sont redemandés au serveur. Ils doivent être identiques à ceux déjà reçus et la taille doit être la même ; sinon le fichier partiel est jeté et le téléchargement repart du début. Les archives gardent leur contrôle CRC à l'extraction.
- Vérifié sur la machine de test : « 007 Racing (USA) » (257 Mio, depuis ce même site) annulé à 92 Mio, puis repris : la progression continue depuis 92 Mio, l'archive s'extrait sans erreur et le jeu est installé.

## 0.10.0-alpha.196 — où sont les sauvegardes des autres émulateurs (17 novembre 2026)
- Paramètres › Dossiers : sous les sauvegardes RetroArch, liste des dossiers où les émulateurs autonomes installés gardent leurs sauvegardes (DuckStation, PCSX2, Dolphin, PPSSPP, RPCS3, Ryujinx, Cemu, Azahar, Flycast, xemu, MAME), avec leur nombre de fichiers et leur taille. Seuls les dossiers présents sur le disque sont listés ; ROMDeck ne les déplace pas.

## 0.10.0-alpha.195 — emplacement des sauvegardes RetroArch (17 novembre 2026)
- Paramètres › Dossiers › Sauvegardes RetroArch : affiche où RetroArch enregistre aujourd'hui (lu dans son `retroarch.cfg`), et permet de choisir un dossier, par défaut le dossier de sauvegardes (`~/Emulation/saves`). Les jeux lancés par ROMDeck, directement ou depuis Steam, enregistrent alors dans `<dossier>/retroarch/saves` et `…/states`, comme avec EmuDeck.
- En changeant de dossier, les sauvegardes et états existants y sont copiés : rien n'est écrasé, rien n'est supprimé, l'ancien emplacement garde ses fichiers. Le `retroarch.cfg` du joueur n'est pas modifié (couche ROMDeck), et RetroArch ouvert hors de ROMDeck garde son propre réglage. Vider le champ revient au réglage de RetroArch.
- Vérifié sur la machine de test : 33 fichiers copiés vers `~/Emulation/saves/retroarch`. Après « Neo Turf Masters » lancé par Steam, sa sauvegarde FBNeo est mise à jour dans le nouveau dossier, l'ancienne copie restant intacte.

## 0.10.0-alpha.194 — seul le jeu reste après installation ; dossiers par défaut (17 novembre 2026)
- Après une installation réussie (jeu, mise à jour, BIOS ou firmware), ROMDeck supprime le dossier de téléchargement de cette tâche : archive, fichiers extraits, verrou. Seul ce qui sert au jeu reste. Après un échec ou une annulation, les fichiers sont gardés pour la reprise. Réglage « Conserver les téléchargements après installation », désactivé par défaut.
- Dossiers par défaut : au démarrage, les réglages encore vides prennent ceux d'EmuDeck s'il est installé, sinon `~/Emulation/roms`, `~/Emulation/bios` et `~/Emulation/saves` (créés au besoin). Les dossiers déjà configurés ne changent jamais. Paramètres › Dossiers affiche ces dossiers par défaut, avec « Utiliser les dossiers par défaut ».
- Nouveau réglage : dossier des téléchargements temporaires (par exemple sur la carte SD). Vide, c'est le dossier de données de ROMDeck. Le nettoyage de l'espace disque examine les deux.

## 0.10.0-alpha.193 — nettoyage des téléchargements (17 novembre 2026)
- Paramètres › Espace disque : ROMDeck mesure les téléchargements qu'il conserve après l'import (archives, fichiers extraits, reprises), puis les supprime sur confirmation. Par défaut, seuls les téléchargements déjà importés sont proposés ; les inachevés (dont la reprise repartirait de zéro) sont à inclure explicitement.
- Ne sont jamais touchés : les téléchargements en cours (tâche active ou fichier verrouillé), un dossier qui contiendrait un jeu de la bibliothèque ou un BIOS placé, et tout ce qui est hors des dossiers de téléchargement de ROMDeck. La bibliothèque, les BIOS et les sauvegardes restent intacts : l'import copie toujours le jeu.
- Le nettoyage n'agit que si les dossiers n'ont pas changé depuis l'aperçu. Sur machine de test : 116 dossiers, 44,2 Gio libérés, bibliothèque intacte.

## 0.10.0-alpha.192 — Xbox avec xemu (17 novembre 2026)
- Xbox : GameSourceHub 0.1.334 publie la ROM MCPX, la ROM flash (`Complex_4627.bin`) et l'image disque `xbox_hdd.qcow2`. Le disque est un fichier que xemu modifie (sauvegardes, réglages). ROMDeck le copie dans le dossier de données du Flatpak xemu, et ne le vérifie qu'à l'installation. Un disque déjà présent est conservé tel quel, jamais remplacé.
- Chaque lancement Xbox, direct ou depuis Steam, utilise une configuration xemu propre à ROMDeck (`romdeck-xemu.toml` dans les données de xemu) qui désigne ces trois fichiers. Le `xemu.toml` du joueur n'est pas modifié.
- Corrigé : la configuration xemu générée par ROMDeck (profil manettes) écrivait `[files]` et `[window]`, que xemu 0.8 ignore. Elle utilise maintenant `[sys.files]`, `[display.window]` et `[display.ui]`.
- Corrigé : le lanceur Steam glissait les arguments ajoutés (couche, profil manettes) entre `-dvd_path` et le chemin du jeu.
- La préparation d'un jeu Xbox exige un fichier par rôle (MCPX, ROM flash sous l'un ou l'autre nom, disque) et cherche aussi le disque dans les données de xemu.
- Jeux Xbox : GameSourceHub publie des dumps Redump complets (partition vidéo en tête), sur lesquels xemu reste sur un écran noir. À l'import, après la vérification de l'empreinte, ROMDeck garde la seule partition de jeu (format XISO, que lit xemu). La copie est faite par le noyau, annulable, et précédée d'un contrôle d'espace libre ; le résultat est validé avant installation. Un jeu déjà installé au format Redump est signalé à la préparation du lancement.

## 0.10.0-alpha.191 — Super A'Can, Studio II, Amiga CD32, Neo Geo CD (17 novembre 2026)
- Deux nouvelles consoles avec MAME, dont GameSourceHub 0.1.332 publie maintenant les BIOS : Funtech Super A'Can (`supracan.zip` et le set périphérique `umc6650.zip`, tous deux exigés avant le lancement) et RCA Studio II.
- Studio II : GameSourceHub publie un seul dump (`boot0.rom`) à découper. ROMDeck le vérifie par SHA-256, le découpe en ses quatre ROM, contrôle chacune par SHA-1, puis place le dossier `studio2/` d'un seul coup. En cas d'erreur, rien n'est écrit. Un dossier existant n'est jamais écrasé, et une ROM modifiée ensuite est signalée. Une forme d'assemblage inconnue est refusée, pour ne jamais installer le dump brut à la place.
- Amiga CD32 jouable sans changement de ROMDeck : GameSourceHub 0.1.332 publie les deux kickstarts. « Arabian Nights » est vérifié par Steam avec PUAE.
- Neo Geo CD jouable : GameSourceHub 0.1.333 rend le BIOS acquérable, et ROMDeck lance maintenant le disque par le sous-système `neocd` de FBNeo (`--subsystem neocd`). Sans lui, le core répondait « Romset is unknown ». « Neo Turf Masters » est vérifié par Steam jusqu'au menu du jeu, à la manette.
- Vérifiés par Steam sur la machine de test : « Sango Fighter » (Super A'Can, intro) et « TV Arcade I - Space War » (Studio II, démarré dans MAME). Le Studio II se commande avec deux pavés numériques que MAME associe au clavier seulement (touches Q/W/E/A/S/D/Z/X/C et Alt gauche) ; une association manette reste à faire.

## 0.10.0-alpha.190 — téléchargement d'un hôte muet (17 novembre 2026)
- Un téléchargement affiche « Connexion à <hôte> · <fichier> » dès son début. Un hôte qui ne répond pas ne laisse plus l'étape précédente à l'écran : les échecs nocturnes PS1 du 16/11 affichaient « Configuration du profil de lancement » alors que c'était le jeu qui ne se téléchargeait pas depuis son site du catalogue (cause établie dans les notes de test, que la reprise automatique de l'alpha.186 couvre ; une première rédaction accusait à tort le BIOS).

## 0.10.0-alpha.189 — Game Master, Adventure Vision, PV-2000 (17 novembre 2026)
- Trois nouvelles consoles avec MAME, dont GameSourceHub 0.1.330 publie maintenant les sets machine : Hartung Game Master, Entex Adventure Vision et Casio PV-2000. Chacune est vérifiée par Steam.

## 0.10.0-alpha.188 — Super Cassette Vision (17 novembre 2026)
- La console Epoch Super Cassette Vision revient : GameSourceHub 0.1.329 publie le set MAME complet. « Astro Wars II » est vérifié par Steam.

## 0.10.0-alpha.187 — désinstallation CUE/BIN complète, CoCo (17 novembre 2026)
- Désinstaller un disque CUE/BIN retire maintenant tout son dossier (pistes `.bin` comprises), et non plus le seul `.cue`. L'aperçu annonce la taille réelle.
- Steam : la notification au lancement couvre aussi un émulateur jamais configuré (assistant DuckStation, Cemu), en plus du BIOS manquant.
- Nouvelle console Tandy Color Computer (cartouches, MAME `coco3`), vérifiée par Steam. Passe sur les consoles restantes du catalogue ; retours retour au catalogue et 73.

## 0.10.0-alpha.186 — améliorations, consoles MAME, multi-disques PS1 (17 novembre 2026)
- Téléchargements : une coupure passagère reprend toute seule le fichier `.part` (trois essais, « Connexion interrompue · reprise n/3 »). L'aperçu signale un hôte réputé lent (GameSourceHub 0.1.326) et dit pourquoi une archive n'a pas pu être inspectée (0.1.328).
- Bibliothèque : retrait d'une entrée absente ou désinstallée, sans toucher aucun fichier ; source épinglée choisie dans la liste des sources réelles du jeu ; jeu multi-disques affiché une seule fois, avec ses disques et une désinstallation de l'ensemble.
- Accueil : rangée « Récemment ajoutés », et les cartes portent le nom de la console.
- Multi-disques : les archives CUE/BIN, installées dans un dossier par disque, ont maintenant leur `.m3u` (rattrapé à l'ouverture de la fiche pour les jeux déjà installés). Vérifié avec Ace Combat 3 (PS1, 2 disques) dans DuckStation.
- Steam : un jeu bloqué par un BIOS manquant est annoncé par une notification au lieu d'un émulateur qui se ferme sans rien montrer.
- Nouvelles consoles MAME : Gamate, CreatiVision, Game.com et Astrocade, avec leur set machine publié par GameSourceHub et ajouté au `-rompath`. Vérifiées par Steam. Super Cassette Vision écartée (set incomplet).
- Saturn de nouveau jouable avec les BIOS désormais publiés par GameSourceHub. Revérification des 67 consoles sans régression, détail des améliorations en les notes de test. Textes français restants traduits.

## 0.10.0-alpha.185 — jeux multi-disques (17 novembre 2026)
- Fiche Store : un jeu publié en plusieurs disques s'affiche comme « Jeu sur N disques ». « Préparer les N disques » vérifie chaque disque (fichier `.chd` de préférence, même BIOS pour tous), puis un seul consentement les installe tous ; chaque disque reste une acquisition vérifiée.
- Après l'installation, ROMDeck crée la liste de disques `<Titre>.m3u` (PS1, Sega CD, Saturn, PC Engine CD, PC-FX) et l'ajoute à la bibliothèque. Les entrées de disque affichent « (Disque N) ». Désinstaller un disque met la liste à jour.
- Vérifié sur la machine de test : deux disques 3DO installés d'un coup, liste lue par Beetle PCE Fast. Le core 3DO ne lit pas les `.m3u` : chaque disque se lance séparément.

## 0.10.0-alpha.184 — FDS, PC Engine CD et Satellaview jouables (17 novembre 2026)
- Avec GameSourceHub 0.1.324, les BIOS de ces consoles s'installent avec le jeu. Vérifié par Steam : PC Engine CD (System Card 3.00), Satellaview (BS-X), FDS (Adian no Tsue).
- FDS avec Mesen : le BIOS est copié dans le dossier Firmware de Mesen s'il y manque (jamais remplacé), et Mesen insère tout seul la face de disquette demandée par le jeu, qu'une manette ne pouvait pas changer.

## 0.10.0-alpha.183 — MAME autonome : Arcadia 2001 et PV-1000 (17 novembre 2026)
- MAME (Flatpak) gère maintenant des consoles en plus de l'arcade : chaque console nomme sa machine MAME et son emplacement de cartouche.
- Nouvelles consoles **Emerson Arcadia 2001** (49 jeux au Store) et **Casio PV-1000** (13), installées et lancées par Steam en plein écran (3D Bowling, Amidar).
- Game & Watch et les machines à BIOS MAME (Apple II, Coco, Dragon, Gamate, SCV, Astrocade…) attendent leurs fichiers chez GameSourceHub.

## 0.10.0-alpha.182 — consoles EmuDeck : MSX, MSX2, Atomiswave, dossiers reconnus (17 novembre 2026)
- Nouvelles consoles MSX et MSX2 avec openMSX (Flatpak), installé depuis le Store. Le C-BIOS libre lance les cartouches sans ROM système. openMSX s'ouvre en plein écran sans sa fenêtre de configuration, dans un dossier propre à ROMDeck : le `~/.openMSX` du joueur n'est pas touché. Vérifié : Antarctic Adventure (MSX), Aleste (MSX2).
- Nouvelle console Atomiswave avec Flycast et son BIOS `awbios.zip` ; les romsets ZIP du joueur sont reconnus. Les archives du Store (vidages bruts) sont refusées dès l'aperçu et signalées à GameSourceHub.
- Scan : les 29 variantes de dossiers d'EmuDeck (`megadrive`, `sfc`, `tg16`, `famicom`, `cps2`, `n3ds`…) sont rattachées à leur console.
- Aperçu : une archive 7z sans membre reconnu, pour une console à romset ZIP, est refusée avant le téléchargement au lieu d'échouer après.
- Bilan des consoles EmuDeck dans ROMDeck : les notes de test.

## 0.10.0-alpha.181 — catalogue GameSourceHub élargi (16 novembre 2026)
- Store : GameCube, Master System et Game Gear n'affichaient aucun jeu quand la console était demandée par son identifiant ROMDeck (`gc`, `sms`, `gg`), que GameSourceHub 0.1.323 n'accepte plus. Les requêtes portent désormais toujours l'identifiant GameSourceHub (1 433, 537 et 1 131 jeux).
- Aperçu d'acquisition : si GameSourceHub n'exige aucun BIOS mais que le lancement par ROMDeck en demande un qui manque, un avertissement l'indique avant le téléchargement (Satellaview sans `BS-X.bin`).
- Vérifié sur la machine de test : performances sur 94 925 jeux, toutes les requêtes en moins de 0,6 s une fois en cache. Retours retour au catalogue (BS-X, PC Engine CD, disques de test Wii U).

## 0.10.0-alpha.180 — remappage en jeu fiable, source épinglée vérifiée (16 novembre 2026)
- Menu d'accès rapide : le panneau ROMDeck reconnaît le jeu lancé depuis Steam. Le remappage des manettes en jeu était inaccessible, car le panneau ne voyait pas la partie en cours.
- Fiche : la source épinglée n'accepte qu'un identifiant GameSourceHub (`source:…`), une valeur vide ou la valeur actuelle. Une faute de frappe bloquait en silence les mises à jour.
- Vérifié sur la machine de test :
  - installation de Supermodel depuis Flathub ;
  - core `vice_xplus4` depuis GameSourceHub et configuration automatique de la C16 ;
  - remappage mis en file pendant le jeu puis appliqué à la sortie ;
  - diagnostic d'un jeu sans donnée privée.
- FDS : contrat de BIOS manquant pour Mesen, signalé à GameSourceHub.

## 0.10.0-alpha.179 — « Reprendre » à jour, jaquettes Steam rattrapées (16 novembre 2026)
- Accueil : les jeux lancés depuis la bibliothèque Steam apparaissent dans « Reprendre ». Le lanceur, qui lit la base sans l'écrire, laisse un fichier d'événement que ROMDeck intègre (date et nombre de lancements).
- Raccourcis Steam : une jaquette publiée après la création du raccourci est appliquée à l'ouverture de la bibliothèque, au plus 4 par visite, pour les raccourcis gérés par ROMDeck seulement (Nova the Squirrel en était privé).
- Vérifié sur la machine de test :
  - deux téléchargements simultanés, dont un annulé sans gêner l'autre ;
  - filtres et recherche de la bibliothèque ;
  - outils de fiche.
- Les jeux PS1 multi-disques et les archives ECM sont signalés à GameSourceHub.

## 0.10.0-alpha.178 — mises à jour déjà appliquées, état de lancement à jour (16 novembre 2026)
- Mises à jour du Store : une mise à jour déjà installée l'indique clairement (« Update déjà appliquée : la version 1.0.6a installée… ») au lieu de deux écarts techniques de version et d'empreinte.
- L'avertissement sur les mises à jour et DLC séparés est traduit et décrit le fonctionnement actuel ; le test anti-français couvre aussi les textes longs.
- Lanceur Steam : après le retrait d'une exigence de version, le lancement suivant remet l'état de lancement à « prêt » au lieu de laisser « bloqué ».
- Vérifié sur la machine de test :
  - import d'un BIOS refusé sur empreinte ;
  - exigence de version bloquant le lancement Steam puis retirée ;
  - activité DeckLink pendant et après un jeu ;
  - filtres, tris et pagination du Store.
- Signalé, non modifié : GameSourceHub publie des BIOS de constructeurs comme redistribuables (décision de l'auteur attendue).

## 0.10.0-alpha.177 — Sufami Turbo jouable (16 novembre 2026)
- Sufami Turbo : une cartouche au format SNES (`.smc`, `.sfc`) se lance avec Snes9x sans `STBIOS.bin`, comme l'annonce GameSourceHub. ROMDeck autorisait son téléchargement mais en bloquait le lancement. Une cartouche brute `.st` garde l'exigence du BIOS. Vérifié sur la machine de test : « Gekisou Sentai Car Rangers » acquis, raccourci Steam, écran titre.

## 0.10.0-alpha.176 — mise à jour par Decky Loader, import désinstallable, mode hors ligne (16 novembre 2026)
- Mise à jour du plugin : elle échouait sur toute installation Decky normale (« Permission denied », le dossier des plugins appartient à Decky Loader, qui tourne en root). La mise à jour est désormais confiée à l'installateur de Decky Loader, avec l'archive officielle et son SHA-256 publié. Decky vérifie l'archive, demande confirmation, installe et recharge ROMDeck. Vérifié sur la machine de test : 174 → 175 en 8 s, bibliothèque intacte. Une version déjà installée n'est plus proposée.
- Paramètres : les raccourcis de section fonctionnent en anglais (« Updates » ne faisait rien) ; « Storage », « Folders », « Analysis » et « available » sont traduits.
- Import local : la copie que ROMDeck crée dans son dossier d'installation peut être désinstallée par ROMDeck, et la source reste intacte. Une ROM laissée en place reste au joueur.
- Bibliothèque : un jeu dont le fichier a disparu, ou dont le dossier a été retiré des réglages, apparaît « manquant » au lieu de rester « présent ».
- Découvrir, GameSourceHub indisponible : une console absente du cache hors ligne l'explique, au lieu d'afficher « Aucun jeu pour ces filtres ».
- Manettes : la capacité RetroArch suit la console et ses adaptateurs officiels (Mega Drive 8, SNES 5, NES 4, portables 1…), au lieu de 16 partout.
- Vérifié sur la machine de test : core choisi par jeu (Genesis Plus GX ↔ PicoDrive), deux joueurs en ordre inversé puis retour arrière, import et refus du doublon.

## 0.10.0-alpha.175 — Mesen plein écran partout, Atari 800 jouable (16 novembre 2026)
- Mesen : la SNES, la Game Gear, la GB, la GBC, la Master System et la PC Engine s'affichent en plein écran, sans barre de menus. L'AppDir de Mesen gardait sa barre malgré `--fullscreen` ; le binaire simple de MesenCE est désormais préféré, et les profils générés migrent vers lui. Les profils personnalisés ne sont pas modifiés.
- Atari 800 : les jeux ne sont plus refusés pour « aucun BIOS exploitable ». Le core atari800 fournit son OS libre (Altirra), et cette exception s'applique aussi au core d'un profil déjà configuré (de même pour a5200 et FreeChaF).
- Atari 800 : un disque DOS contenant un programme BASIC démarre directement. ROMDeck active le BASIC du core pour ce jeu seulement (fichier d'options par jeu, sans toucher aux réglages globaux). « Adventure Island » restait sur le menu DOS.
- Points ouverts de les notes de test revérifiés sur la machine de test.

## 0.10.0-alpha.174 — téléchargements sans attente, mise à jour du bon émulateur (16 novembre 2026)
- Téléchargements : chaque acquisition attendait environ 30 s avant le premier octet. L'hôte publie une adresse IPv6 qui ne répond jamais, et chaque adresse avait droit au délai entier. Désormais, chaque tentative dispose de 3 s, sauf la dernière, et les familles IPv6 et IPv4 alternent. Vérifié sur la machine de test : 3 s avant le premier octet au lieu de 30. Cela vaut aussi pour le catalogue, GameSourceHub, RetroBIOS et la mise à jour du plugin.
- Mise à jour d'émulateur : l'aperçu porte sur l'émulateur configuré de la console, et non plus sur le premier Flatpak trouvé (PS1 et NES annonçaient RetroArch). Un émulateur non Flatpak est signalé comme tel. La version installée s'affiche ; elle restait vide à cause d'une option `flatpak` inexistante. Vérifié par une mise à jour réelle de Dolphin.
- Découvrir : quand GameSourceHub est indisponible et qu'aucun cache n'existe, le bandeau d'erreur s'affiche ; avant, seul « Consoles 0–0 / 0 » apparaissait.
- Vérifié sur la machine de test : réparer, retirer et rajouter un raccourci Steam ; lier puis oublier un raccourci externe sans le modifier ; annuler un téléchargement à 30 % puis le reprendre depuis le fichier partiel.

## 0.10.0-alpha.173 — bibliothèque et sauvegardes : rien ne se perd (16 novembre 2026)
- Un jeu déplacé garde son identité : au scan suivant, l'entrée manquante est reliée au fichier identique au lieu de laisser un doublon nu et un orphelin. Un fichier qui revient à son ancien chemin ne fait plus échouer tout le scan (collision d'identifiant).
- Sauvegardes : la restauration d'un instantané réécrit ses fichiers sans plus supprimer ceux qu'il ne contient pas. Elle remplaçait le dossier entier et pouvait effacer une ROM rangée à côté de ses sauvegardes (mGBA, melonDS) ou les sauvegardes des autres jeux d'un dossier partagé. Les ROMs de la bibliothèque ne sont plus copiées dans les instantanés, et les dossiers internes `.romdeck-*` ne sont plus proposés.
- Désinstallation : l'aperçu nomme le jeu par son titre de catalogue.
- Vérifié sur la machine de test : déplacement aller-retour, désinstallation par l'interface (fichier et raccourci Steam retirés, sauvegardes conservées), diagnostic sans donnée privée.

## 0.10.0-alpha.172 — reprises fiables, galerie à la manette (16 novembre 2026)
- Reprise d'une acquisition : si GameSourceHub publie une nouvelle indication entre l'aperçu et la confirmation (membre d'archive préféré), la reprise refait l'aperçu une fois au lieu d'échouer sur « l'aperçu a changé ». Sur machine de test, les neuf tâches à corriger sont reprises (huit imports vérifiés, Nightfire 3DO refusé à juste titre).
- Capture agrandie du Store : boutons « capture précédente / suivante » et position (« 2 sur 6 ») pour parcourir la galerie à la manette sans la fermer.
- Libellés : « Afficher/Masquer les filtres avancés », « · N actif(s) », texte alternatif des captures.
- Parcours complet à la manette virtuelle vérifié sur la machine de test : focus stable entre colonne et contenu, retour sur la même carte après une fiche, fermeture des fenêtres par B.

## 0.10.0-alpha.171 — fiche Store : avertissements dès le premier aperçu (16 novembre 2026)
- Les indications de GameSourceHub 0.1.316 (membre d'archive préféré, image trop grande pour la console, cartouche sans en-tête) sont lues aussi dans la réponse d'inspection : sur un artefact jamais inspecté, le premier aperçu les manquait parce qu'elles n'apparaissent dans le préflight qu'après coup. Vérifié dans l'interface : « Warning · Cartridge without a header… » sur une cartouche 7800.
- Derniers libellés traduits : confirmation du téléchargement certifié ou de la mise à jour, en-tête de mise à jour du plugin (« Install {version} », « from {repo} »), identification des manettes (« Player N · press A »). Le test anti-français couvre aussi Confirmer, Installer, Choisir, Supprimer, Ajouter, Préparer, depuis.

## 0.10.0-alpha.170 — interface entièrement dans la langue de Steam (16 novembre 2026)
- Passe visuelle de l'interface ROMDeck sous Steam en anglais (onglets, fiche jeu, fiche Store, aperçu, fiche système), captures à l'appui : les derniers libellés restés en français sont traduits (« Configurer », « Suivant », « Effacer », « Annuler », « oui/non », « Enregistrer », « Profil actuel », « Releases répertoriées », « Sortie », « artefact(s) · état », « Informations source », nombre de manettes détectées, format d'illustration).
- Le traducteur de messages du backend traduit désormais toute entrée exacte du dictionnaire, même sans accent ni mot indicatif : « Profil de lancement » restait en français.
- Nouveau test : aucun texte français hors traduction dans le JSX, les ternaires ni les gabarits.

## 0.10.0-alpha.169 — adoption GameSourceHub 0.1.316 (16 novembre 2026)
- Arcade : `romsetConformance` (DAT FinalBurn Neo et MAME 2003-Plus comparés au set) choisit le core conforme. Si la console utilise un autre core, celui-ci est installé au besoin et sélectionné **pour ce jeu seulement** (« Romset conforme à MAME 2003-Plus : ce core sera utilisé pour ce jeu seulement ») ; sans core conforme, l'acquisition est refusée avec le nombre de fichiers manquants par core.
- `mediaConsistency.platformMismatchSuspected` : une image plus grande que le support de la console (« 007 Nightfire » en 3DO, ISO de 1,4 Gio pour un CD) bloque l'acquisition.
- `cartridgeHeader.headered: false` (Atari 7800) : avertissement « Attention · » dans l'aperçu, sans blocage (les cartouches connues démarrent).
- `archive.preferredMember` : le membre exact désigné par GameSourceHub est extrait ; la règle GoodTools locale reste le repli.
- Catalogue de cores : Beetle SuperGrafx installé par ROMDeck depuis GameSourceHub ; « 1941: Counter Attack » (SuperGrafx) démarre et se joue sous Steam.
- Vérifié sur la machine de test par les aperçus réels (3DO bloqué, 7800 averti, 1941 arcade → MAME 2003-Plus pour ce jeu, NGP → `Cool Cool Jam (J) [!].ngc`).

## 0.10.0-alpha.168 — Mesen en plein écran (16 novembre 2026)
- Les consoles Mesen (NES, SNES, GB, GBC, SMS, Game Gear, PC Engine) se lancent avec `--fullscreen`. Une note de la machine de test affirmait que ce mode donnait une image noire sous gamescope ; revérifié écran réveillé, le jeu s'affiche en plein écran sans barre de menus (NES, GB, GBC, PC Engine). La variante AppDir de Mesen ignore l'option pour SNES et Game Gear : la barre de menus reste, le jeu reste visible.
- Migration exacte des profils Mesen générés ; un profil personnalisé n'est pas modifié.
- Wii U (Cemu) : « Configurer et jouer » crée le `settings.xml` minimal s'il manque. Cemu ouvrait sinon son assistant « Getting started », qui se pilote à la souris et qu'une manette ne peut pas franchir ; un fichier existant n'est jamais modifié. Vérifié sur la machine de test : l'assistant disparaît et Cemu démarre le titre (le homebrew App Store reste ensuite à 0 i/s : il dépend de l'environnement Aroma d'une vraie Wii U).
- PS3 : premier lancement confirmé après la précompilation RPCS3 (~6 600 variantes, environ 10 min, progression affichée) : jeu à 60 i/s.

## 0.10.0-alpha.167 — passe visuelle : plein écran, arcade, Atari ST, recherche (16 novembre 2026)
- PS1 (DuckStation), PS2 (PCSX2) et 3DS (Azahar) se lancent en plein écran : leurs barres de menus et d'état restaient à l'écran. Les profils générés existants sont migrés à l'identique (un profil personnalisé n'est jamais modifié) ; le profil Switch généré sans `-f` est aussi rattrapé. Vérifié sous gamescope : affichage sans aucune interface d'émulateur.
- Arcade : MAME 2003-Plus plantait (segfault) faute de pouvoir écrire `hiscore.dat` dans son dossier système ; seul `<BIOS>/mame2003-plus` est accordé en écriture. Les romsets GameSourceHub à l'ancienne nomenclature (« 1941 ») tournent sous ce core alors que FBNeo les refuse.
- Atari ST : un `tos.img` importé par l'utilisateur est désormais passé à Hatari (`--tos`), qui gardait toujours EmuTOS. Pour une image IPF sans TOS, un avertissement non bloquant le recommande (deux originaux IPF restent sur le bureau EmuTOS, un jeu STX démarre).
- Bibliothèque : la recherche porte aussi sur le titre affiché (catalogue) ; « 3D Monster Maze » ou « Crash Landing » n'étaient trouvés que par le nom de fichier sans espaces.
- Vérifié par Steam sur la machine de test, captures à l'appui : Switch commerciale sous Eden (Mario Strikers), PS2 (7 Sins), NAOMI (sélection des personnages), CD-i (disque lancé), GameCube (18 Wheeler), ZX81 (3D Monster Maze), Atari 7800 (Asteroids), arcade (1941), Atari ST (The Addams Family).

## 0.10.0-alpha.166 — firmware Switch invisible pour Ryujinx (16 novembre 2026)
- Le firmware Switch installé par ROMDeck pour Ryujinx/Ryubing était posé en fichiers `<id>.nca` à plat ; Ryujinx ne lit que des dossiers `<id>.nca/00` et ne voyait aucun firmware (« Using Firmware Version: » vide, « TimeZoneBinary system title not found », dialogue au lieu d'un jeu commercial).
- L'installation produit désormais la disposition Ryujinx. Au démarrage, un firmware posé à plat **par ROMDeck** (et seulement lui) est reconstruit en liens physiques, sans copie ; l'ancienne arborescence est conservée en `registered.romdeck-backup-<date>`.
- Contrôle « Firmware Switch » et copie du firmware vers Eden : les deux dispositions sont reconnues ; Eden reçoit toujours des `<id>.nca` à plat.
- Vérifié sur la machine de test : après migration, Ryubing 1.3.3 annonce le firmware 22.5.0 et charge « Mario Strikers: Battle League v1.0.0 » ; le homebrew `spacenx` plante toujours (libnx 2345-0018), indépendamment du firmware.

## 0.10.0-alpha.165 — Wii : exécutables DOL refusés par Dolphin (16 novembre 2026)
- Dolphin 2609a refusait sans explication le homebrew Wii « 240p Test Suite » (« Failed to init core ») : son lecteur DOL vérifie chaque section complétée à 32 octets, et ce fichier finit 12 octets trop tôt. Le lecteur DOL le rejette sans rien journaliser.
- Au lancement par Dolphin (direct ou raccourci Steam), un DOL dans ce cas est copié dans `data/derived/<id>.dol` avec le remplissage de zéros manquant ; l'original n'est jamais modifié. Vérifié sur la machine de test : écran d'accueil « Wii GX Ver. 1.20 » par Steam.

## 0.10.0-alpha.164 — disques CUE/BIN pour toutes les consoles CD (16 novembre 2026)
- Une archive CUE/BIN est importée avec toutes ses pistes pour chaque console dont le format admet `.cue` (PC-FX, PC Engine CD, Saturn, Sega CD, 3DO, CD-i, Neo Geo CD, PS1…), et plus seulement pour la PS2. Le PC-FX n'importait que le `.cue` et le BIOS voyait un CD audio ; une archive PS1 CUE+BIN était refusée (« 2 fichiers compatibles »).
- Chaque piste est extraite sous le nom exact que référence le CUE (« BATTLE HEAT.BIN ») même si l'archive l'écrit autrement : Linux distingue la casse. Vérifié sur la machine de test : « Battle Heat! » (PC-FX) démarre par Steam (vidéo d'introduction).
- Le disque est publié dans son propre dossier ; le CUE est l'entrée de bibliothèque et ses pistes BIN ne deviennent pas des jeux séparés au scan. La PS2 garde sa règle (BIN unique lancé par PCSX2).
- Archives GoodTools : entre deux dumps vérifiés, l'original `[!]` l'emporte sur sa variante `[a1][!]` (« Baseball Stars Color »).
- Lanceur Steam : séquence d'échappement dépréciée corrigée dans le gabarit (aucun changement de comportement).

## 0.10.0-alpha.163 — consoles sans jeu : acquisition et lancement réels (16 novembre 2026)
- Archives GoodTools (« Cool Cool Jam (J) [!].ngc », « [b1] », « SAMPLE ») : le dump vérifié `[!]` est choisi ; à défaut, les dumps défectueux, hacks, trainers et versions d'essai sont écartés et un membre restant unique est retenu. Deux régions restent un choix ambigu refusé. Toutes les acquisitions Neo Geo Pocket échouaient.
- L'installation d'une dépendance système reprend exactement le contexte de son aperçu (console comprise) : « System asset preflight requires its console context » sur Odyssey².
- SuperGrafx : Beetle PCE Fast n'est plus proposé (il ne l'émule pas : écran blanc) ; Beetle SuperGrafx et Beetle PCE sont reconnus.
- PC Engine CD (`syscard3.pce`) et Saturn (`sega_101.bin` / `mpr-17933.bin`) : BIOS obligatoire ; son absence bloque le lancement avec un message clair au lieu d'un émulateur qui se ferme aussitôt. La 3DO n'est pas concernée : Opera a démarré un disque sans aucun fichier BIOS.
- Vérifié par Steam sur la machine de test : Odyssey² (« 4 in 1 Row »), Vectrex (« Armor Attack »), 3DO (« 20th Century Video Almanac »), PC-FX (menu BIOS), CD-i (menu Philips) ; retour au catalogue complété.

## 0.10.0-alpha.162 — passe complète des émulateurs sur la machine de test (16 novembre 2026)
- Lanceur Steam : il applique maintenant les mêmes couches BIOS qu'un lancement direct (`launch-layers.json` : dossier système RetroArch, `BiosPath`/`ContentPath` de Flycast, accès lecture seule à la racine BIOS). NAOMI démarre depuis Steam.
- PlayStation (DuckStation) : ROM passée en argument positionnel (l'option `-exe` n'existe plus) et assistant de première configuration désactivé dans le profil ROMDeck.
- Nouveau contrôle « configuration initiale de l'émulateur » (DuckStation, Cemu) : non bloquant, il signale l'assistant à faire une fois.
- Sauvegardes Nintendo DS (melonDS) et GBA (mGBA) : seul le dossier du jeu est accordé en écriture à ces Flatpak (la sauvegarde s'écrit à côté de la ROM) ; « Unable to write to DS save » disparaît. Même règle pour les homebrews Switch `.nro`/`.nso` ouverts en écriture par Ryujinx.
- Sega Pico : Genesis Plus GX n'est plus proposé (il n'émule pas la Pico) ; un core RetroArch connu qui ne gère pas la console bloque le lancement avec « choisir un autre core ».
- Amstrad GX4000 : les cartouches brutes `.bin` sont encapsulées au lancement dans un conteneur CPR dérivé (l'original n'est pas modifié), avec des options cap32 propres à ce jeu pour le modèle 6128+. Barbarian II démarre.
- Passe réelle par le raccourci Steam sur une cinquantaine de consoles, résultats et limites restantes dans les notes de test ; retour au catalogue (romset FBNeo, cartouche 7800 sans en-tête).

## 0.10.0-alpha.161 — Atari ST jouable avec Hatari (16 novembre 2026)
- Hatari (Flathub `org.tuxfamily.hatari` 2.5) ajouté comme émulateur installable et configurable automatiquement pour l'Atari ST (`run org.tuxfamily.hatari --fullscreen {rom}`). Le Store ne proposait aucun émulateur préparable pour cette console.
- Le paquet Flathub embarque EmuTOS (`tos.img`, `etos256us.img`…) : le TOS original devient facultatif pour ce seul paquet, au lancement comme à l'acquisition. Un Hatari natif garde l'exigence d'un TOS.
- Vérifié sur la machine de test : installation par ROMDeck (aperçu puis confirmation), acquisition de « 10th Frame » (image IPF), « Prêt à jouer », lancement réel (bibliothèque CAPS présente, disque inséré en A:, suivi par le scope Flatpak).

## 0.10.0-alpha.160 — messages du backend dans la langue de Steam (16 novembre 2026)
- Les quelque 700 messages produits par le backend (état de lancement, contrôles BIOS/émulateur/manettes, refus d'installation, progression des tâches, erreurs du Store) s'affichent en anglais quand Steam n'est pas en français : traductions exactes et 69 motifs pour les messages composés (`src/i18n_en_backend.ts`).
- Un traducteur limité à la page ROMDeck remplace à l'affichage les textes reconnus ; il est inactif quand Steam est en français. Les valeurs insérées dans un message (nom d'émulateur, version, fichier) restent intactes, et un message imbriqué dans un autre est traduit aussi.
- Test : tout message français du backend (littéral, f-string ou libellé de contrôle) doit avoir sa traduction ; rendu vérifié sur des messages réels de la machine de test.

## 0.10.0-alpha.159 — adoption GameSourceHub 0.1.314/0.1.315 (16 novembre 2026)
- Filtres du Store propres à la console choisie : régions, langues, sources et genres viennent de `facets?platform=` (SNES : 15 régions au lieu de 18, chacune avec son nombre de jeux) ; cache par révision et console ; repli sur les filtres globaux avec un GSH plus ancien.
- Longueur maximale de recherche lue dans le bootstrap (`queryMaxLength`), 150 par défaut.
- Références système : résumé court de GameSourceHub (`userSummary`) en tête quand Steam est en français ; note technique étiquetée selon sa langue (`noteLanguage`).
- Compteurs et étiquettes des filtres (« Languages 1–8 / 11 », « Sort ») suivent la langue de Steam.
- Retours retour au catalogue et 58 résolus côté GameSourceHub, adoptés.

## 0.10.0-alpha.158 — toute l'interface dans la langue de Steam (16 novembre 2026)
- Bibliothèque, fiches de jeu, Découvrir et fiches du Store, Systèmes et références BIOS, Paramètres, préparation des manettes et Steam/DeckLink suivent maintenant la langue de Steam (environ 750 libellés anglais, `src/i18n_en_ui.ts`). Régions et dates de sortie du Store sont aussi localisées (« March 4, 1994 »).
- Vérifié sur la machine de test (Steam en anglais) : aucun texte français restant sur les onglets Bibliothèque, Découvrir, Systèmes, Paramètres et Téléchargements.
- Reste en français : les messages produits par le backend (état de lancement, contrôles, raisons de refus), traduits dans l'étape suivante.
- Tests : `tests/test_i18n.py` couvre toutes les clés ; les tests de source s'appuient sur `tests/i18n_source.py` (vue française reconstruite).

## 0.10.0-alpha.157 — langue de Steam, première étape (16 novembre 2026)
- Demande : les libellés suivent la langue de Steam. Langue lue dans `LocalizationManager` (puis la langue du navigateur) : français si Steam est en français, anglais pour toute autre langue.
- Traduits dans cette étape : navigation, Accueil, panneau d'accès rapide (reprise, remapping des manettes en jeu), Téléchargements (types, états, phases, âges, résumés d'erreur), bandeaux de message et d'erreur, jaquette absente.
- Les autres écrans (Bibliothèque, Découvrir, Systèmes, Paramètres, fiches) restent en français pour l'instant ; ils seront traduits écran par écran. Un test bloque toute clé `t('…')` sans traduction anglaise.
- Vérifié sur la machine de test (Steam en anglais) : « Home | Library | Discover | Downloads | Systems | Settings », « Your emulation space », « Unreadable provider response · 20 h ago ».

## 0.10.0-alpha.156 — diagnostics : confidentialité vérifiée, état « non vérifié » expliqué (16 novembre 2026)
- Un jeu « lançable mais non vérifié » liste désormais ses prérequis présents mais non certifiés (clés et firmware Switch) dans « Diagnostic à corriger », le rapport de jeu et les codes transmis à DeckLink ; avant, la liste était vide (Mario Strikers, Eden).
- Le responsable de chaque point est nommé en français (vous, ROMDeck, GameSourceHub).
- Confidentialité vérifiée sur la machine de test : l'archive de diagnostic et trois rapports de jeu ne contiennent ni chemin, ni titre, ni URL, adresse IP ou jeton.
- Compatible avec DeckLink 0.6.5, qui affiche ces codes en français.

## 0.10.0-alpha.155 — recherche et filtres du Store (16 novembre 2026)
- Une recherche de plus de 150 caractères ne provoque plus « GameSourceHub a refusé la requête (HTTP 422) : rouvrir la fiche » : elle est tronquée à la limite du fournisseur, espaces normalisés.
- Liste vide avec des filtres avancés : explication (les régions, langues, sources et genres sont communs à toutes les consoles) et bouton « Retirer les filtres avancés (garder la console et la recherche) ».
- Balayage recherche/pagination : aucun doublon entre pages, bornes d'offset et de taille sûres, bibliothèque robuste aux caractères spéciaux ; retour au catalogue (facettes par console, `_` joker, limite 150).

## 0.10.0-alpha.154 — balayage des fiches et des consoles (16 novembre 2026)
- Systèmes : les notes techniques des références BIOS fournies par GameSourceHub (en anglais, parfois très longues) sont présentées « Note du fournisseur (anglais) » et limitées à trois lignes ; retour au catalogue.
- Balayage en lecture seule sur la machine de test : 74 jeux × 8 lectures de fiche et 6 lectures par console, sans erreur ni appel de plus de 4 s ; GameSourceHub 0.1.310 relu, Store inchangé.

## 0.10.0-alpha.153 — Téléchargements lisibles (16 novembre 2026)
- Les tâches relancées affichent « Relancée » et « Nouvelle acquisition créée après préflight », au lieu de l'état brut `retried`, d'un pourcentage figé et de l'ancienne erreur.
- Une tâche interrompue (reprenable) est comptée et listée dans « À corriger ».
- Libellés de progression en français (« Import vérifié », « Téléchargement vérifié », « Catalogue GameSourceHub actualisé »…), y compris pour les tâches déjà enregistrées.
- Une erreur au message déjà en français est affichée telle quelle au lieu de « Erreur technique » ; « Dossier d'installation non configuré » et « Réglage invalide » résumés en français.
- Balayage de robustesse des RPC (arguments vides, très longs, de mauvais type) : aucun blocage ni plantage atteignable depuis l'interface.

## 0.10.0-alpha.152 — messages d'erreur lisibles, faux « fichiers absents » (15 novembre 2026)
- Les erreurs d'une action affichent leur vrai message : Decky les transmettait sous le seul libellé « Python Exception ». Les messages techniques courants (console inconnue, emplacement refusé…) sont résumés en français, le texte exact reste en « Détail technique ».
- Store : seules les pannes réseau sont annoncées « temporairement indisponible ». Adresse non configurée, serveur incompatible, catalogue changé, référence périmée ou réponse refusée par sécurité ont chacun leur message et la marche à suivre.
- Bibliothèque : un fichier toujours présent que l'analyse ne reconnaît plus comme jeu (fichier de données ScummVM comme `sky.dsk`, `.smc` hors dossier console) n'est plus compté ni affiché « Fichier absent ». Il est masqué sans être supprimé ; les fichiers installés ou gérés par ROMDeck ne sont jamais masqués ainsi. Schéma v20 (sauvegarde `backup-v19` avant migration).
- GameSourceHub 0.1.308 relu : changements limités à sa console d'administration, contrat ROM inchangé.

## 0.10.0-alpha.151 — retours GameDeck GD- (15 novembre 2026)
- Après une désinstallation confirmée, la fiche se ferme et la sélection revient sur la carte du jeu dans la liste ; si la carte a quitté la liste filtrée, la sélection va au jeu suivant, ou au précédent en fin de liste, une seule fois après le rechargement (pas lors des changements de page suivants).
- GD- vérifié : jaquettes déjà affichées entières (`object-fit: contain`), phases des opérations posées par l'action elle-même, état « présent » lu dans la bibliothèque vivante.
- Compatible avec DeckLink 0.6.3 (contrat ROMDeck v2 inchangé).

## 0.10.0-alpha.150 — adoption GameSourceHub 0.1.307 (16 novembre 2026)
- BIOS requis retrouvés directement par leur identifiant (les Kickstart Amiga étaient au-delà de la 39ᵉ page) ; un BIOS sans source téléchargeable est expliqué sans requête supplémentaire. Aperçu Amiga : 22 s → 7 s.
- Systèmes : option « Seulement pour mon émulateur » pour les références (PS2 : 10 BIOS PCSX2 au lieu de 191 entrées mêlées).
- Noms de groupes de BIOS lisibles (« BIOS régional », « firmware Switch »…).

## 0.10.0-alpha.149 — passe complète : requêtes, messages, retours visibles (16 novembre 2026)
- Aperçus d'acquisition : une même opération ne redemande plus le catalogue ni les pages de références GameSourceHub (Amiga : 248 → 29 requêtes, plus de 30 s → 22 s).
- Dépendances système et liens non résolus expliqués en français, avec un détail technique séparé.
- Les messages de résultat et les erreurs restent visibles quand la page est défilée (ils apparaissaient hors écran pour les actions du bas des Paramètres).
- Audits complets sur la machine de test : 69 consoles du Store, 73 jeux, 80 détails de consoles ; retour GameSourceHub retour au catalogue.

## 0.10.0-alpha.148 — détail Systèmes et aperçus plus justes (15 novembre 2026)
- Systèmes : le détail affiche le profil actuel de la console et pré-remplit les champs ; les outils RetroArch n'apparaissent que pour les consoles qui l'utilisent (plus sur la Switch).
- Installation directe : plus de message contradictoire « aucun BIOS/firmware requis » quand un groupe de firmware requis est déclaré (Switch).
- Messages d'acquisition traduits (« non vérifiée », « non établie », « lien direct / à résoudre »).

## 0.10.0-alpha.147 — références système complètes et lisibles (15 novembre 2026)
- Systèmes : les listes de références (BIOS, firmware, utilitaires, clés, fichiers de support) sont paginées. Avant, seules les 24 premières s'affichaient, sur 191 BIOS PS2 et 247 BIOS PS1.
- Dates, modes d'acquisition, redistribution et emplacements des fichiers système affichés en français au lieu de codes techniques.
- Retour GameSourceHub retour au catalogue (shaders classés BIOS, libellé de source « edge|emulation »).

## 0.10.0-alpha.146 — passe navigation, panneau d'accès rapide (15 novembre 2026)
- Manette : depuis la dernière rangée de jeux, « bas » atteint enfin la pagination (« Suivant » était inatteignable dans la Bibliothèque et le Store) ; « haut » depuis la pagination remonte vers les jeux.
- Panneau d'accès rapide : « Reprendre : <dernier jeu> » ouvre directement sa fiche, prête à jouer ; résumé « N jeux dans la bibliothèque · fichiers absents » au lieu du compteur de cache trompeur ; le menu se referme correctement à l'ouverture de ROMDeck.
- Vérifications : identifiants Store des 37 jeux liés toujours valides ; ami Internet DeckLink réciproque ajouté côté machine de test.

## 0.10.0-alpha.145 — Steam ne se décale plus, jouer en tête de fiche (15 novembre 2026)
- ROMDeck défile dans sa propre page : parcourir une page longue à la manette ne fait plus sortir l'en-tête de Steam ni remonter sa barre de boutons au milieu de l'écran, et l'élément sélectionné reste visible au-dessus de cette barre.
- Fiche locale : « Configurer et jouer » et « Configurer les manettes » sont juste sous l'état du jeu (un appui depuis « Retour ») ; les vérifications SHA-256, la source épinglée et l'import sont regroupés dans « Fichier et source ».

## 0.10.0-alpha.144 — fond des pages longues, fiche locale homogène (15 novembre 2026)
- Le fond sombre couvre désormais toute la hauteur des pages longues ; il devenait gris sous le premier écran, car la racine restait à la hauteur de l'écran dans le panneau Steam.
- Fiche locale : sections DeckLink et Désinstallation encadrées comme les autres (bordure rouge pour la désinstallation).

## 0.10.0-alpha.143 — jeux désinstallés distincts des fichiers absents (15 novembre 2026)
- Schéma 19 (sauvegarde v18 automatique) : une désinstallation confirmée marque le jeu « Désinstallé » ; il ne compte plus dans « Fichiers absents » et n'est plus proposé à « Retrouver le fichier déplacé ». Le scan ou une réinstallation lève la marque. Filtre « Désinstallés » dans la Bibliothèque.

## 0.10.0-alpha.142 — retrouver un fichier déplacé, guide d'utilisation (15 novembre 2026)
- Jeux absents : « Retrouver le fichier déplacé » cherche un fichier identique (même SHA-256) dans les dossiers ROM et d'installation, puis le relie au jeu sur confirmation, sans copier, déplacer ni supprimer quoi que ce soit. Contrat RPC 87.
- Documentation : guide d'utilisation et de dépannage manette en français (`docs/GUIDE-UTILISATEUR.md`), relié depuis le README.
- Correction : l'insigne « Fichier absent · rien n'a été supprimé » (alpha.140) était faux pour un jeu désinstallé par ROMDeck ; il devient « Fichier absent » et la fiche explique les causes possibles.

## 0.10.0-alpha.141 — adoption GameSourceHub 0.1.303/0.1.304 (15 novembre 2026)
- Titres : balises typées (disque, région, langue, révision, annotation) et nom source GameSourceHub utilisés sur les cartes ; les variantes identiques deviennent distinctes (« Virtual Console », « Final Fantasy IV »).
- BIOS : le statut fournisseur « aucun fichier externe requis » est accepté s'il est justifié fichier par fichier ; les raisons (remplacement intégré, cas documenté) sont affichées.
- Retours retour au catalogue à 52 résolus par le fournisseur et adoptés (retour au catalogue, les notes de test).

## 0.10.0-alpha.140 — fichiers absents consultables, Bibliothèque allégée (15 novembre 2026)
- Accueil : « Fichiers absents · voir » ouvre la liste des jeux dont le fichier a disparu (consultation seule).
- Bibliothèque : filtre « État », pages de 24 jeux (page 2,2 fois moins haute), plateformes réelles de la bibliothèque (51 sur la machine de test) paginées par 12 au lieu d'une liste figée de 12 consoles.

## 0.10.0-alpha.139 — Reprendre mène au jeu (15 novembre 2026)
- Accueil : « Reprendre » ouvre la fiche avec le focus sur « Configurer et jouer » quand le jeu est lançable (un appui au lieu de sept) ; vérifié à la manette sur la machine de test jusqu'au lancement par Steam et à l'arrêt propre.
- Titres locaux : les numéros de version gardent leurs points (`…-1.20` au lieu de `…-1 20`), appliqué au prochain scan.

## 0.10.0-alpha.138 — panneaux Systèmes, Téléchargements et Paramètres (15 novembre 2026)
- Téléchargements : types et états en français, plus de « failed · failed », ancienneté lisible, erreurs techniques résumées avec détail conservé, filtres sur une ligne.
- Systèmes : état par console (profil configuré, nombre de jeux), filtres Toutes / Avec des jeux / Profil configuré, boutons « Configurer » ou « Modifier le profil », nom de console dans le détail.
- Paramètres : les six sauts de section tiennent sur une ligne et mènent au premier contrôle de leur section.
- Vérifié à la manette sur la machine de test.

## 0.10.0-alpha.137 — recherche et fiches du Store plus rapides (15 novembre 2026)
- Recherche et pagination réutilisent le bootstrap GameSourceHub jusqu'à 5 min quand les pages sont épinglées à une révision ; une révision changée est détectée (409) et la navigation repart d'un bootstrap frais. Une requête serveur au lieu de deux par recherche (environ −0,4 s).
- Fiches récentes gardées 2 min (24 au plus) : réouverture en 50 ms au lieu de 400, avec revalidation par une seule requête. « Chargement de la fiche… » pendant l'attente au lieu d'un faux « synopsis non fourni ».

## 0.10.0-alpha.136 — choix de BIOS praticables à la manette (15 novembre 2026)
- Les BIOS à choisir sans titre GameSourceHub affichent le nom de fichier attendu (`iplrom.dat`, `scph7000.bin`…).
- Ordre : déjà installés, puis région correspondante. Groupes longs paginés par 8 (PS1 : 105 membres, tous conservés jusqu'à 160) ; l'en-tête rappelle le BIOS choisi.
- Manette : après « Préparer l'acquisition », focus sur le premier BIOS à choisir ; après un choix, passage automatique au groupe suivant puis à « Consentir ». Vérifié au pad sur X68000 et PS1.
- Retour GameSourceHub retour au catalogue.

## 0.10.0-alpha.135 — BIOS déjà installés repérables dans les choix (15 novembre 2026)
- Acquisition : dans un groupe de BIOS à choisir (X68000 IPL/police, PS1, PS2…), les membres déjà placés par ROMDeck et intacts (taille + SHA-256) sont marqués « déjà installé, empreinte conforme » et listés en premier ; aucun n'est sélectionné automatiquement.
- Contrôle sur Intellivision, X68000, PS1 et Lynx : l'exception « BIOS géré listé par GSH » d'alpha.134 ne s'applique qu'en l'absence de dépendance requise ou de groupe.
- DeckLink 0.6.2 publié à côté (amis LAN visibles dans « Amis ») ; contrat ROMDeck inchangé.

## 0.10.0-alpha.134 — parcours manette Store → acquisition (15 novembre 2026)
- Acquisition : un BIOS placé par ROMDeck, à empreinte conforme et listé par GameSourceHub pour le contexte exact de l'émulateur (même en optionnel), satisfait une console à firmware requis. Un fichier simplement présent, modifié ou non listé reste bloquant. Débloque A.P.B. (Lynx/Handy) sur la machine de test ; acquisition réelle sans doublon ni écrasement.
- Le plan d'acquisition affiche la preuve « BIOS local » utilisée.
- Manette : après « Préparer l'acquisition autorisée », le focus va sur « Consentir… » (ou sur le choix de source, ou sur « Annuler »), au lieu de remonter en haut de la release.
- Fiche : date de sortie formatée ; année seule pour une date IGDB à l'année (31/12 minuit) ; `release_year` projeté.
- Retour GameSourceHub retour au catalogue (BIOS Lynx/Handy listés optionnels).

## 0.10.0-alpha.133 — ouverture du Store plus rapide (15 novembre 2026)
- Facettes du Store mises en cache par révision de catalogue (15 min au plus) et bootstrap partagé 10 s entre statut et facettes : facettes 1,8 s → 0,33 s, consoles affichées 450 ms après l'ouverture sur la machine de test.
- Retours GameSourceHub : retour au catalogue (latence facettes, pas d'ETag) ; retour au catalogue rectifié (le `title_tags: []` venait du client).

## 0.10.0-alpha.132 — cartes Store distinguables, adoption GSH 0.1.302 (15 novembre 2026)
- Store : chaque carte affiche une ligne « régions · balises · nom d'origine » ; le nom d'origine n'apparaît que si le titre est en double sur la page (ex. quatre « Final Fantasy II » SNES). Deux lignes au plus, boutons alignés ; vérifié en natif.
- Adoption GameSourceHub 0.1.302 : contrat inchangé, retour au catalogue (balise disque PS1, balises perdues SNES).

## 0.10.0-alpha.131 — préparation DeckLink, jetons de thème, gardes Flatpak, reprise de focus (15 novembre 2026)
- GD- : registre Decky et panneaux QAM vérifiés stables sur trois rechargements natifs ; aucun changement de code nécessaire.
- GD- : les couleurs de `styles.css` passent par des jetons locaux `--rd-*` (texte, surfaces, bordures, focus, avertissement, danger, action principale, désactivé) aux valeurs identiques ; un mode `prefers-contrast: more` ne modifie que ROMDeck. Style calculé identique sur la machine de test (123 éléments, 0 différence).
- GD- : section « Jouer à plusieurs · DeckLink » dans la fiche et RPC `get_decklink_invite_readiness` : raccourci Steam, jeu lançable, versions et mode réseau vérifiés par jeu, sans jamais annoncer d'invitation possible tant qu'aucun adaptateur de salon n'est qualifié.
- Le lanceur des raccourcis Steam (`romdeck-launcher`) refuse lui aussi un second `flatpak run` d'une application déjà ouverte (code 75, notification) ; vérifié en natif sur la machine de test avec Flycast.
- Le bouton « Préparer une invitation » conserve le focus manette après sa RPC (perte de focus trouvée au parcours natif).
- Correctif général : toute action exécutée par `perform` mémorise le contrôle focalisé (id, ou classes `romdeck-*` + libellé, ou classe unique si le libellé change) et le refocalise après la RPC si plus rien n'a le focus ; aucune devinette en cas d'ambiguïté, annulation par toute nouvelle entrée. Vérifié dans Chromium et en natif (« Vérifier SHA-256 »).
- Garde de configuration manettes Flatpak vérifiée en natif avec Dolphin : `emulator_running` pendant le jeu, configuration inchangée.

## 0.10.0-alpha.130 — manettes par joueur, suivi Flatpak, navigation manette, déchargement borné, GSH 0.1.296 à 0.1.301 (15 novembre 2026)
- Revalide le parcours joueur complet : création et confirmation du raccourci Steam géré, préparation manette, lancement par `romdeck-launcher`, BIN transmis à PCSX2 et historique de lancement actualisé.
- Qualifie les actifs historiques GameSourceHub 0.1.295 pour Lynx/Handy, Intellivision/FreeIntv et X68000/PX68k : cinq téléchargements hachés et importés transactionnellement, puis trois runtimes actifs six secondes sans résidu.
- Rejoue ces trois titres par leurs vrais raccourcis Steam : APB atteint son titre Lynx, Advanced D&D atteint une vue de donjon après entrée manette et 177 affiche puis quitte son invite clavier X68000 avec le seul bouton A.
- Ajoute pour PX68k un profil par jeu qui active le sous-périphérique Joy2Key de RetroArch, mappe A vers Espace et place le remap dans `config/remaps/PX68K` sans modifier la configuration globale.
- Accepte uniquement l'expansion déterministe du remap que RetroArch écrit au premier lancement, afin de conserver détection de dérive et rollback transactionnel après une vraie session.
- Ajoute une disposition visuelle par joueur dans l’assistant manettes : port physique, identité Steam/SDL et type émulé sont choisis sur la même carte.
- Permet les profils mixtes Switch (Pro Controller ou paire de Joy-Con par joueur) et Wii (GameCube, Wiimote, Nunchuk ou Classic Controller par joueur), avec stockage schéma 15 et compatibilité des anciens profils globaux.
- Valide sur la machine de test deux pads, un profil Ryubing `ProController + JoyconPair`, un profil Dolphin `GameCube + Wiimote/Nunchuk`, puis leurs rollbacks exacts.
- Remplace les sigles textuels par de grandes silhouettes SVG adaptées au type choisi (Pro Controller, Joy-Con, GameCube, Wiimote et Nunchuk), sans dépendance d'image ni logo de marque embarqué.
- Ajoute un test live par joueur via l'API Gamepad : boutons, croix directionnelle, gâchettes, clics de sticks et axes s'illuminent dans l'assistant avant le lancement.
- Ajoute les presets persistants `A ↔ B` et `X ↔ Y` au schéma 16 ; leur écriture transactionnelle est activée uniquement pour les writers Ryubing et Dolphin réellement validés.
- Valide sur la machine de test les remappings mixtes Ryubing puis Dolphin, y compris l'ordre `[1,0]`, la relecture de la couche CLI exacte et le rollback sans résidu.
- Remplace les deux presets par un éditeur bijectif bouton par bouton : chaque bouton émulé A/B/X/Y choisit un bouton physique sans doublon, avec remise à zéro immédiate.
- Étend l'écriture transactionnelle des boutons à PCSX2 et DuckStation, puis valide leurs fichiers réels sur la machine de test et leurs rollbacks exacts.
- Ajoute le calibrage visuel des axes, le test de vibration, la détection de branchement/débranchement, et un profil canapé réutilisable par console/émulateur sans identifiant privé de périphérique.
- Ajoute au schéma 17 les réglages fins par joueur. Ryubing applique réellement zone morte, inversion Y et vibration ; les autres adaptateurs restent en mesure non destructive tant que leurs champs exacts ne sont pas qualifiés.
- Étend l'éditeur aux couches isolées RetroArch et RPCS3. RetroArch écrit les quatre boutons RetroPad dans son `--appendconfig`; RPCS3 écrit boutons, zone morte, inversion verticale et multiplicateurs de vibration dans son profil YAML nommé.
- Valide en runtime A.P.B./Handy avec la couche RetroArch réellement présente dans le processus, puis `basicwater.fake.self` avec RPCS3 journalisant le profil SDL enrichi et ses valeurs exactes.
- Projette vers DeckLink les layouts, permutations et réglages bornés par joueur, sans chemin, GUID, nom de périphérique ni autre donnée privée.
- Ajoute les writers transactionnels PPSSPP, Cemu 2.6 et Eden SDL3 : remapping des boutons, profils par joueur Cemu/Eden, sauvegarde, détection de dérive et rollback exact. xemu conserve son auto-bind isolé jusqu'à disponibilité d'un format de remapping par jeu réversible.
- Valide réellement sur la machine de test le jeu PSP Cornell Box dans PPSSPP, le RPX Homebrew App Store dans Cemu et SpaceNX dans Eden avec leurs profils générés ; les trois unités restent actives, leurs runtimes reconnaissent les configurations et leurs arrêts/rollbacks ne laissent aucun résidu.
- Adopte la relecture GameSourceHub 0.1.296 sans rouvrir le groupe BIOS PS2 déjà corrigé ; conserve l’inspection locale obligatoire des 7z/RAR dont le répertoire distant n’est pas publié.
- Adopte GameSourceHub 0.1.297 : conserve jusqu’à 64 membres sûrs du répertoire 7z distant, leurs tailles déclarées, la troncature et la portée d’inspection, avec le nouveau budget borné de 135168 octets. Ces indications ne remplacent jamais hash, staging, inspection ou extraction locale.
- Ajoute dans le panneau Decky en jeu un éditeur A/B/X/Y par joueur pour le profil ROMDeck actif. Aucun hotkey global ni patch Steam n’est installé.
- Le schéma 18 persiste uniquement la permutation en attente. Elle est appliquée transactionnellement après l’arrêt exact de l’émulateur, jamais pendant son exécution, puis devient active à la partie suivante ; annulation et erreur bornée sont visibles.
- Ajoute au panneau en jeu un test passif de huit secondes : silhouette du type choisi, boutons et axes en direct, sans mutation de profil ni écriture Steam Input. Les actions ROMDeck sont neutralisées pendant la mesure ; les boutons utilisent l'API Gamepad ou les événements Decky officiels lorsque Steam masque le pad au navigateur.
- Ajoute un writer transactionnel Gopher64 1.2 pour N64 : détection des manettes par la CLI officielle, affectation SDL P1 à P4, activation exacte des ports, refus des périphériques absents, sauvegarde, détection de dérive et rollback octet pour octet.
- Qualifie ce writer sur la machine de test avec Gopher64 1.2.1 : pad virtuel visible, profil P1 relu dans la configuration native, fixture N64 lancée dans une unité active, puis arrêt ciblé, rollback et retour du jeu à RetroArch/Mupen64Plus-Next. La capture de la fixture reste noire et ne vaut pas preuve de gameplay.
- Adopte GameSourceHub 0.1.298/0.1.299 : un lien `known_unusable_link` ne produit aucune destination, tandis qu'un conteneur `direct=false`/`requires_resolution=true` est résolu avant toute inspection de fichier. L'inspection fournisseur différée reste à zéro octet et le payload binaire obtenu est inspecté localement après téléchargement.
- Corrige le rafraîchissement manuel du Store : une origine GameSourceHub utilise maintenant un bootstrap ROM Discovery frais et sa révision de qualité des liens, au lieu d'être interprétée comme un ancien fichier catalogue JSON. Les installations et la bibliothèque locale restent intactes.
- Adopte GameSourceHub 0.1.300/0.1.301 et sa politique de liens v2 : un échec fournisseur ambigu conserve le candidat délégué au client, sans devenir une cible prête ni une exclusion globale.
- Valide strictement `clientResolution`, garde les défis humains prioritaires et expose un blocage spécifique lorsque la capacité de résolution cliente n'est pas implémentée. ROMDeck n'invente aucun résolveur universel et ne divulgue pas l'URL d'origine dans ses plans publics.
- Vérifie la coexistence par 495 tests, le contrat RPC 84/84, TypeScript, compilation Python et build Rollup.
- Transmet à Flycast le BIOS géré et le dossier de contenu par lancement (`config:Dreamcast.BiosPath/ContentPath`), sans écrire `emu.cfg`.
- Suit les émulateurs Flatpak par leur scope `app-flatpak-<id>-N` (repli `.flatpak-info`) au lieu de l'exécutable `flatpak`, qui n'est jamais le processus vivant : la garde « fermer l'émulateur avant de modifier sa configuration » protège désormais aussi les profils Flatpak.
- Refuse un second `flatpak run` d'une application déjà ouverte au lieu de créer une instance hors de portée de ROMDeck ; accepte une unité de lancement terminée en succès lorsque le scope de l'application est vivant.
- Gate : 506 tests Python, contrat RPC 84/84, TypeScript, compilation Python et build Rollup ; rejeu réel Flycast sur la machine de test.
- Navigation manette (retours GameDeck GD- à 007) : une direction visant un contrôle hors ROMDeck, ou reçue alors qu'une autre fenêtre Steam est active, n'est plus capturée ; le menu suit sa géométrie réelle (colonne ou ligne sous 850 px) ; les reprises de focus programmées sont annulées par toute nouvelle entrée ou au démontage.
- Corrige `focus()` qui considérait `<body>` comme un focus déjà acquis et ne récupérait donc pas une page active sans focus hors arbre Steam.
- Déchargement borné (GD-) : échéance totale de 3,5 s, nouvelles tâches refusées, pools arrêtés sans attente illimitée, SQLite fermée seulement sans worker vivant, durées par phase journalisées. Mesuré à 1 ms au repos sur la machine de test.
- Gate : 516 tests Python (dont scénarios Chromium du vrai `controllerNavigation.ts`), contrat RPC 84/84, TypeScript, compilation Python et build Rollup.

## 0.10.0-alpha.129 — bundles PS2 CUE/BIN atomiques (14 novembre 2026)
- Reconnaît les images CD PS2 décrites par un CUE et un ou plusieurs BIN dans les archives ZIP/7z/RAR.
- Valide strictement le CUE ASCII, ses chemins relatifs, ses pistes et la présence exacte des BIN référencés.
- Extrait uniquement les membres liés et publie le bundle complet par renommage atomique d’un dossier ; le CUE n’est jamais visible sans ses pistes.
- Lance le BIN pour un disque PS2 mono-piste (PCSX2 2.8.2 refuse le CUE de 7 Sins) tout en conservant le CUE ; les ensembles multi-BIN gardent le CUE comme entrée.
- Migre uniquement les anciennes entrées CUE gérées par ROMDeck vers leur BIN unique en préservant identifiant, profil manette et lien Steam.
- Refuse traversées, liens, membres manquants, descripteurs multiples, collisions et formats annexes inattendus.
- Réutilise le payload 7 Sins déjà téléchargé après un préflight et une reprise frais, sans télécharger une seconde fois ses 215 Mio.
- Valide réellement 7 Sins jusqu’au menu principal avec BIOS EUR, Vulkan et manette Xbox virtuelle ; le jeu est reconnu comme `SLES-53297`.

## 0.10.0-alpha.128 — choix BIOS PS2 conservé dans l’acquisition (14 novembre 2026)
- Corrige le parcours d’acquisition fournisseur qui perdait `systemAssetAlternativeGroups` et réduisait à tort les alternatives `required=null` à des dépendances facultatives indépendantes.
- Affiche à la manette le groupe BIOS principal et exige exactement un choix explicite avant toute acquisition.
- Prépare uniquement le BIOS sélectionné ; ROM1/ROM2 restent des sidecars facultatifs et AetherSX2 n’est jamais substitué à PCSX2.
- Lie le choix au jeton de confirmation et à la reprise bornée afin qu’il soit revalidé sur un préflight frais.
- Rectifie le retour ROM44 : GameSourceHub 0.1.295 publiait correctement le groupe, le défaut était côté ROMDeck.

## 0.10.0-alpha.127 — lancement Mesen visible dans Steam (14 novembre 2026)
- Retire `--fullscreen` uniquement des profils Mesen générés par ROMDeck : sur MesenCE 2026.08.11/machine de test, Steam reconnaissait le jeu actif mais Gamescope ne recevait qu'une image noire.
- Migre les deux anciens profils ROMDeck exacts vers le profil visible, sans modifier les commandes personnalisées.
- Conserve `--donotsavesettings`, le profil manette transactionnel et le lancement réel par raccourci Steam.
- Valide Nova 1.0.6a jusqu'au titre, menus, sélection du niveau, niveau 1 et déplacement à la manette ; le lancement direct backend reste un outil diagnostic, pas le parcours joueur.
- Consigne le défaut GameSourceHub PS2 systémique observé sur 7 Sins, Black et Bully : dépendances toutes facultatives et groupe BIOS principal absent.

## 0.10.0-alpha.126 — préparation client GameSourceHub 0.1.295 (14 novembre 2026)
- Conserve le contrat d'import local reçu avec `409 system_acquisition_unavailable` et présente le refus comme une indisponibilité distante, pas comme une interdiction d'utiliser un dump local autorisé.
- Réutilise le sélecteur manette, le staging, les contrôles de format/hash, l'import sans écrasement et la validation runtime existants pour les BIOS, firmwares, clés et fichiers de support.
- Accepte le groupe BIOS principal PCSX2 comme un choix obligatoire parmi des alternatives, sans rendre ROM1/ROM2 obligatoires ni accepter un profil AetherSX2.
- Branche le premier manifeste update qualifié : une référence `sup:` n'obtient un bouton d'installation que si base gérée unique, version, SHA-256, source, payload et `whole_file_replace_v1` sont tous revérifiés.
- Télécharge l'update après confirmation, conserve une sauvegarde horodatée, remplace atomiquement, préserve les sauvegardes du jeu et rejoue un préflight frais lors d'une reprise.
- Laisse le CAPTCHA humain limité au parcours GameDeck PC : aucune action CAPTCHA ROM n'est inventée.

## 0.10.0-alpha.125 — capacités multijoueur réseau DeckLink (14 novembre 2026)
- Distingue le multijoueur local du multijoueur réseau de l’émulateur sélectionné.
- Ajoute Eden `Local Wireless`/`eden-room` et conserve Ryujinx `LDN`/`ryujinx-ldn` comme transports distincts.
- Transmet à DeckLink le mode réseau, l’état de session, le besoin d’un adaptateur et les contraintes de versions jeu/émulateur.
- Ne déclare jamais un jeu rejoignable sur la seule présence d’une capacité : aucun salon, adresse, phrase secrète, clé, chemin ou commande n’est exposé.
- Refuse explicitement un transport de session inconnu et conserve le refus fermé tant qu’un salon réel n’est pas vérifié.

## 0.10.0-alpha.124 — alias GameCube de bout en bout (14 novembre 2026)
- Normalise l'identifiant fournisseur `gamecube` en `gc` avant la détection ou la préparation de Dolphin.
- Conserve cette identité canonique dans la tâche asynchrone et sa requête durable de reprise.
- Évite l'exception RPC « Unknown system » dans le parcours d'acquisition GameSourceHub.
- Ajoute une régression couvrant le passage réel par l'aperçu d'acquisition, en plus de l'ancien aperçu certifié.
- Stabilise la confirmation d'acquisition : les traces et durées d'inspection volatiles ne changent plus le jeton, tandis que les faits matériels restent liés.
- Rend la reprise d'extraction idempotente dans le staging dédié : un membre régulier incomplet est réextrait, sans toucher à la bibliothèque ni accepter un lien ou une destination anormale.
- Permet à une reprise Store de reconnaître une ROM déjà installée seulement après égalité locale de taille et SHA-256 ; le comportement d'import manuel et tout contenu différent restent protégés par le refus d'écrasement.
- Accepte un firmware local comme prérequis seulement lorsqu'il est géré, rehaché et vérifié pour l'adaptateur ; un actif PCSX2 marqué non vérifié reste refusé.

## 0.10.0-alpha.123 — provenance séparée des compléments GSH294 (14 novembre 2026)
- Projette séparément `sourceIdentity` de l'artefact et `baseSourceIdentity` de la release.
- Préserve l'état inconnu d'un artefact au lieu de lui faire hériter l'origine de sa base.
- Refuse une dérive d'identité de base entre sélection et préflight.
- Affiche ces deux provenances sans les transformer en preuve d'intégrité ou de compatibilité.

## 0.10.0-alpha.122 — identités de source GameSourceHub 0.1.294 (14 novembre 2026)
- Projette les identifiants de source publiés avec leurs libellés sans recycler `origins` comme filtre technique.
- Ajoute le choix explicite, utilisable à la manette, lorsqu'une release possède plusieurs origines.
- Lie l'ID `source:…` aux listes de compléments, préflights, confirmations et reprises de jobs.
- Refuse les identifiants non publiés au lieu d'inventer un alias depuis un nom d'affichage.

## 0.10.0-alpha.121 — compléments ROM GameSourceHub 0.1.293 (14 novembre 2026)
- Ajoute un parcours séparé, entièrement utilisable à la manette, pour lister puis préflight-er les références update/DLC d’une release sans les promouvoir en ROMs de base.
- Lie chaque choix au jeu, à la release, à la révision et à l’identifiant source exact renvoyé par GameSourceHub ; une identité ambiguë ne propose aucun préflight.
- N’expose ni URL de payload ni action de téléchargement/installation. Permission fournisseur, disponibilité, intégrité, version de base/résultat et adaptateur restent affichés séparément.
- Respecte `private, no-store` pour les listes et préflights et conserve opération/trace 0.1.293 dans les diagnostics expurgés.
- Rejoue Horgihugh/Switch en production : 15 références, préflight HTTP 200, acquisition autorisée mais téléchargement non prêt et installation automatique refusée par cinq blocages structurés.

## 0.10.0-alpha.120 — contrat système GameSourceHub 0.1.292 (14 novembre 2026)
- Distingue les quatre types d’actifs système effectifs, les filtres acceptés et les filtres legacy vides ; `utility` répond désormais proprement avec une page vide.
- Projette `systemAssetDeliveryContractVersion=1` jusqu’au plan public afin d’expliquer que l’endpoint de métadonnées ne sert pas directement les octets sans annuler une acquisition externe autorisée.
- Conserve validation locale, import par adaptateur et vérification runtime obligatoires ; aucune permission, empreinte ou compatibilité n’est déduite du nouveau champ.
- Rejoue Wii U/Cemu sur 0.1.292 avec le refus attendu `409 system_acquisition_unavailable`, sans appel `utility` dans la recherche de dépendances.

## 0.10.0-alpha.119 — adoption GameSourceHub 0.1.291 (14 novembre 2026)
- Attend de manière bornée `downloadIndexPreparation.ready` avant les préflights et conserve les `503 index_preparing` réessayables.
- Consomme les diagnostics de validation 0.1.291 et distingue annulation sans en-têtes d’un flux HTTP interrompu après réponse.
- Supprime le faux 422 Wii U en ne sondant plus le type `utility`, absent des types système certifiés du fournisseur.
- Rejoue Wii U/Cemu en `409 system_acquisition_unavailable` et PS2/PCSX2 en `409 system_emulator_mismatch`, avec traces corrélées et sans contournement.

## 0.10.0-alpha.118 — multi local et contexte système exact (14 novembre 2026)
- Conserve la plateforme canonique dans chaque préflight de dépendance afin que Wii U/Cemu et les autres actifs reçoivent un contexte fournisseur complet.
- Valide sur la machine de test quatre manettes Steam simultanées, un profil Dolphin quatre joueurs réordonné, son état prêt et son rollback exact.
- Revalide le choix Switch par jeu entre Eden et Ryubing sans confondre leurs clés, firmwares ou certifications runtime.

## 0.10.0-alpha.117 — publication propre (14 novembre 2026)
- Reprend sans changement fonctionnel la matrice et les corrections alpha.116.
- Retire du source publié l’image noire temporaire produite par le test Toolkit et ignore désormais ces captures locales.

## 0.10.0-alpha.116 — matrice réelle et diagnostics manette (14 novembre 2026)
- Corrige les libellés des 409 : un mauvais jeu, une mauvaise source ou un contexte d’émulation refusé ne sont plus présentés comme une panne temporaire.
- Rend opération + trace copiables à la manette dans les aperçus Store, BIOS/firmwares/clés et cores Libretro.
- Route les actifs fournisseur génériques PS2/Switch vers les adaptateurs d’import réellement implémentés (PCSX2/Ryujinx), y compris depuis la page Systèmes.
- Qualifie en production GBA, Wii, Wii U, Dreamcast, Atari 7800, C64, PS2, PS3 et Xbox, et sonde quinze familles supplémentaires sans télécharger de nouveau jeu.
- Confirme les acquisitions prêtes GBA/Wii/Dreamcast/Atari 7800/C64 et consigne les contrats système encore incomplets pour Wii U, PS2, PS3 et Xbox avec leurs traces exactes.
- Valide le résolveur réel en refus borné HTTP 400, un vrai 409 de packaging, les cores historiques installés et le firmware Switch préparable pour Ryujinx.

## 0.10.0-alpha.115 — traces API GameSourceHub (14 novembre 2026)
- Envoie `X-GSH-Client: romdeck`, la version exacte et un UUID d’opération stable sur Discovery, préflights, assets système, inspections, cores et résolveurs.
- Conserve pour chaque tentative les traces, codes, statut, retryabilité, révisions et temps réseau/serveur, y compris dans les exceptions HTTP et les pannes sans réponse.
- Différencie les vrais conflits 409, répète au plus une fois les 429 et `503 index_preparing` en respectant un `Retry-After` borné, sans transformer un résolveur 200 non prêt en succès d’installation.
- Affiche une trace et une opération copiables dans les aperçus Store, et ajoute les 200 derniers appels expurgés à l’archive de diagnostic sans query, URL, corps ni secret.
- Stocke localement un journal JSONL privé borné à 2 Mio, avec modèles de routes et contexte non secret nécessaire au replay ; DeckLink ne reçoit aucun endpoint ou identifiant administratif.

## 0.10.0-alpha.114 — contrat GameSourceHub 0.1.287 (14 novembre 2026)
- Distingue les reconstructions d’index `503` réessayables des vrais conflits `409`, sans casser la navigation sur le dernier catalogue complet.
- Conserve `formatVersion` et `memberInspectionRequired` de l’inspection contextualisée et fait primer les signatures ZIP/RAR4/RAR5/7z sur un suffixe trompeur.
- Prépare automatiquement 7-Zip lorsqu’un RAR est détecté par ses octets, puis conserve l’inspection bornée et le choix d’un membre compatible unique.
- Expose honnêtement `systemGameVersionRequirements.status=unknown` et l’inspection locale obligatoire sans inventer de minimum firmware, de clés ni de compatibilité runtime.
- Revalide réellement Mario Strikers sur GameSourceHub 0.1.287 : navigation, fiche, préflight autorisé, inspection RAR5 et dépendance locale de clés passent ; aucun nouveau téléchargement ou gameplay n’est revendiqué.

## 0.10.0-alpha.113 — Eden corrigé pour Mario Strikers (14 novembre 2026)
- Remplace Eden 0.2.1 par le nightly officiel immuable `1848b23121`, postérieur aux correctifs amont VP9/NVDEC et au gel d’intro de Mario Strikers.
- Ajoute une migration transactionnelle de l’AppImage et de l’AppDir ROMDeck : sauvegarde de la version précédente, validation ELF/hash/structure et rollback en cas d’échec.
- Les diagnostics Decky machine de test distinguent le crash invité `2002-6063` de la stable, l’absence de ce crash sur le nightly et le démarrage HLE observé avec Ryubing.

## 0.10.0-alpha.112 — Mario Switch, Eden et archives RAR (14 novembre 2026)
- Ajoute Eden 0.2.1 comme second émulateur Switch installable depuis son AppImage officiel Legacy amd64, épinglé par taille et SHA-256, sans écraser une installation existante.
- Extrait atomiquement l’AppImage validée en AppDir suivi par systemd : le runtime DwarFS quitte après montage et la variante Steam Deck PGO provoque `SIGILL` sur les CPU virtuels sans x86-64-v3 complet.
- Expose les choix d’émulateurs installables dans la page Systèmes et conserve Ryubing comme choix automatique par défaut.
- Reconnaît et inspecte les archives de jeux `.rar` avec l’extracteur 7z borné déjà utilisé pour les archives `.7z`.
- Prépare automatiquement le binaire officiel 7-Zip 26.06 sur Linux x86_64 avec doubles SHA-256 immuables, cache privé et extraction limitée au seul exécutable attendu.
- Considère un `prod.keys` local structurellement valide comme une dépendance déjà satisfaite même si GameSourceHub renouvelle l’identifiant de son exigence.
- Réutilise sans écrasement les clés et le firmware déjà importés dans Ryubing lorsque le joueur choisit Eden, puis contrôle la readiness dans les chemins propres à Eden.
- Acquiert et importe réellement *Mario Strikers: Battle League* depuis GameSourceHub ; Eden atteint Vulkan, audio et décodage vidéo avant une panique invitée `2002-6063`, tandis que Ryubing reste actif mais ne dépasse pas l’initialisation GPU dans ses logs. Aucun rendu jouable n’est donc certifié.

## 0.10.0-alpha.111 — cores historiques et préparation RetroBIOS (14 novembre 2026)
- Adopte le catalogue GameSourceHub 0.1.285 de 23 cores, dont les 14 nouveaux cores historiques, sans présenter la validation ELF statique comme une preuve runtime.
- Canonise Master System/Game Gear et mappe `cap32` vers `libretro:caprice32` ainsi que `mednafen_pcfx` vers `libretro:beetle_pcfx` pour obtenir les bons profils système.
- Sélectionne le core avant le préflight du premier jeu afin de préparer automatiquement ses BIOS/firmwares exacts.
- Autorise la préparation locale des payloads RetroBIOS fournisseur : HTTPS borné, taille et SHA-256 exacts, absence d’écrasement et état final non certifié runtime.
- Inspecte les archives système ZIP contre traversées/liens/bombes, valide le hash du conteneur entier et conserve le ZIP à la destination logique au lieu de l’extraire.
- Relie la racine BIOS gérée au `system_directory` RetroArch via un append-config isolé, sans modifier la configuration utilisateur.

## 0.10.0-alpha.110 — inspection GameSourceHub 0.1.284 (14 novembre 2026)
- Consomme le `gameAcquisition.artifacts[].inspectionPath` contextualisé et borné avant le téléchargement.
- Refuse en préflight les faux ZIP HTML, les archives sans membre compatible et les archives imbriquées connues, tout en conservant les ROM-sets ZIP natifs.
- Corrige GearColeco vers `colecovision.rom`, FBNeo Neo Geo CDZ vers `neocdz.zip` et ajoute Neo Geo CD au core FBNeo.
- Reconnaît le HLE expérimental de FreeChaF et n’impose plus systématiquement ses trois ROM système comme ensemble obligatoire.

## 0.10.0-alpha.109 — préparation automatique et extension EmuDeck (14 novembre 2026)
- Unifie le parcours candidat GameSourceHub avec la préparation du parcours certifié : émulateur, profil, core Libretro et dépendances système sont installés avant le premier jeu puis réutilisés.
- Lie le consentement aux plans exacts et bloque avant téléchargement si un BIOS, firmware ou core obligatoire n’est pas préparé.
- Ajoute les Flatpaks et profils directs RMG, PrimeHack, Supermodel, MAME et ares ; ROMDeck atteint 23 adaptateurs installables automatiquement.
- Étend le registre à 80 plateformes avec FDS, Satellaview, Sufami Turbo, Pico, SG-1000, NAOMI, Neo Geo CD, SuperGrafx, PC-FX, ColecoVision, Channel F, Odyssey², Pokémon Mini, Supervision, Vectrex, CD-i, GX4000 et ZX81.
- Préserve les ZIP natifs NAOMI, lance MAME par `rompath` et nom de driver, et refuse les firmwares historiques absents au lieu d’ouvrir un runtime incomplet.

## 0.10.0-alpha.108 — matrice GameSourceHub multi-émulateurs (14 novembre 2026)
- Valide de bout en bout des jeux GameSourceHub sur Atari 7800/5200, PC Engine, Virtual Boy, NGPC, WonderSwan/Color, Amstrad CPC, C64, VIC-20, Jaguar, Arcade, 32X et Neo Geo.
- Installe depuis GameSourceHub puis éprouve les cœurs a5200, Atari800, VICE xvic et FinalBurn Neo.
- Préserve les ROM-sets ZIP natifs Arcade/FBNeo/Neo Geo après inspection sûre au lieu d'exiger un membre unique.
- Accepte les cartouches VIC-20 adressées et réutilise un payload de staging rehaché lors d'une reprise, sans écrasement.
- Ne traite plus les tailles fournisseur arrondies comme exactes et bloque Intellivision/X68000 sur leurs ensembles firmware complets.
- Transmet les payloads HTML/IPF/nested-7z, classements Neo Geo erronés et dépendances système absentes à GameSourceHub.

## 0.10.0-alpha.107 — acquisition GameSourceHub 0.1.282 (14 novembre 2026)
- Corrige « Avec version candidate » : le Store envoie désormais `has_candidates=true&available_only=false` et conserve le parcours certifié strict séparé.
- Consomme `gameAcquisition` v1 sans confondre autorisation fournisseur, hash inconnu et validation technique.
- Ajoute une sélection explicite de source/artefact, un consentement frais, une cible HTTPS exacte et une confirmation liée au préflight courant.
- Calcule le SHA-256 local, inspecte ZIP/7z avec limites de membres/taille et extrait un seul contenu compatible avant import transactionnel.
- Affiche séparément autorisation, certification serveur, résolution, attentes d’intégrité et dépendances système à préparer localement.

## 0.10.0-alpha.106 — jeux EmuDeck et cycle de vie Flatpak (14 novembre 2026)
- Ajoute à la matrice machine de test huit vrais jeux libres issus du catalogue public EmuDeck : GBC, Mega Drive, Master System et Game Gear.
- Valide leurs huit lancements par ROMDeck ainsi que deux jeux NES réellement installés depuis GameSourceHub, tous actifs après trois secondes avec statut 0.
- Valide PicoDrive et Genesis Plus GX sur de vrais jeux, en plus du profil Mesen déjà fonctionnel.
- Lie désormais chaque lancement Flatpak à son parent avec `--die-with-parent`, afin qu'un arrêt de l'unité ROMDeck ne laisse plus le sandbox d'émulation actif.
- Rejoue la correction sur RetroArch, Cemu, Ryubing et PCSX2 et confirme zéro processus résiduel sans recours à `flatpak kill`.

## 0.10.0-alpha.105 — audit de toutes les pages et matrice émulateurs (14 novembre 2026)
- Sépare les recherches et filtres de Bibliothèque, Découvrir et Systèmes afin qu'une page ne modifie plus silencieusement l'autre.
- Corrige l'entrée D-pad dans la navigation latérale, la cible réelle des événements Steam Input et la remise en haut de chaque page.
- Rend les vues Téléchargements et Systèmes plus denses : filtres de tâches, recherche système et vraie substitution grille/détail sans contenu hors écran.
- Ajoute des raccourcis de sections Paramètres, uniformise les champs à 52 px et limite Accueil à trois reprises visibles.
- Rejoue les 32 jeux présents de la bibliothèque machine de test sur 21 systèmes : 28 restent actifs à trois secondes et 4 petites fixtures terminent proprement avec statut 0.
- Confirme notamment Wii, Wii U, Switch, PS2 et PS3, puis arrête toutes les unités et tous les processus d'émulation ciblés.

## 0.10.0-alpha.104 — refonte Découvrir et fiches GameSourceHub (14 novembre 2026)
- Recompose Découvrir avec une barre de contexte, des groupes de filtres nommés, un compteur actif et une remise à zéro globale.
- Replie par défaut régions, langues, sources, genres et tri afin de ramener le panneau initial de 893 px à 367 px sur la machine de test.
- Renforce la hiérarchie des actions principales et dangereuses tout en neutralisant correctement leur rendu lorsqu'elles sont indisponibles.
- Remplace la fiche linéaire du Store par un hero jaquette/contenu, une barre de retour stable et des cartes de versions plus lisibles.
- Valide à 1280×800 l'absence de débordement horizontal, des actions de 52 px et le retour réel à la manette avec restauration du focus.

## 0.10.0-alpha.103 — ergonomie manette et zone sûre Steam (14 novembre 2026)
- Mesure la hauteur réelle du header Steam et décale la route ROMDeck pour empêcher tout chevauchement du bouton Retour à 800p comme aux autres tailles.
- Donne au bouton Retour une action dédiée, lisible et stable, sans dépendre des classes CSS générées de Steam.
- Uniformise toutes les cibles d’action à 52 px et agrandit à 48 px les flèches compactes d’affectation des manettes.
- Empêche les actions désactivées des filtres horizontaux d’être comprimées ou étirées par le conteneur Focusable de Steam.
- Corrige les cartes Reprendre qui débordaient de 12 px à cause du modèle de boîte du conteneur Decky natif.
- Vérifie sur la machine de test Accueil, Bibliothèque, Découvrir, Téléchargements, Systèmes et Paramètres sans débordement horizontal ni action sous-dimensionnée.

## 0.10.0-alpha.102 — bibliothèque VM complète et catalogue Switch honnête (14 novembre 2026)
- Rejoue les 32/32 entrées présentes sur la machine de test, couvrant 21/21 systèmes et tous les adaptateurs déjà installés, avec unités actives, statut 0 et aucun processus résiduel.
- Valide une navigation réelle D-pad/A entre Téléchargements, Systèmes et Paramètres avec focus et page active cohérents.
- Récupère proprement d'un gel CEF par redémarrage complet demandé, laisse Steam terminer sa mise à jour puis vérifie le retour de Decky et ROMDeck.
- Confirme GameSourceHub 0.1.279 : 34 fiches Switch consultables mais 0 résultat `available_only`, conformément aux préflights actuellement non installables.

## 0.10.0-alpha.101 — audit GameSourceHub Switch et grande passe de validation (14 novembre 2026)
- Adopte et vérifie le contrat courant GameSourceHub 0.1.276 avec les filtres `source`, `genre`, révision de snapshot et contexte Ryubing.
- Contrôle exhaustivement les 34 jeux Switch retournés par `available_only=true` : aucun ne fournit encore un payload direct certifié ni une dépendance firmware exacte, donc aucun faux téléchargement n'est déclenché.
- Documente pour GameSourceHub les champs requis pour un vrai test retail : URL/redirects bornés, nom, taille, SHA-256, représentation NSP/XCI, version et firmware compatible.
- Rejoue une large matrice locale et machine de test avant publication, puis produit séparément les archives source et plugin Decky vérifiées.

## 0.10.0-alpha.100 — ScummVM, DOSBox et dépôt rationalisé (14 novembre 2026)
- Corrige le lancement des manifestes ScummVM : une cible ASCII bornée est extraite du `.scummvm`, puis lancée avec son dossier de données explicite, sur le chemin direct comme via Steam.
- Valide réellement *Beneath a Steel Sky* et *Flight of the Amazon Queen* avec ScummVM, ainsi que Four in a Row avec DOSBox Staging, tous actifs six secondes avec statut 0 avant arrêt ciblé.
- Porte la campagne machine de test à 25 jeux distincts, 21 systèmes et 17 des 18 émulateurs détectés ; xemu reste le seul non lancé faute d'un ensemble Xbox légal complet présent.
- Empêche les données internes d'un jeu ScummVM, telles que `sky.dsk`, d'être inventoriées comme un second jeu d'une autre console.
- Regroupe l'onboarding interne sous `docs/development/` et corrige toutes les références, afin d'alléger la racine publique sans déplacer les fichiers standards du projet.

## 0.10.0-alpha.99 — dépôt public et clés Switch GameSourceHub (14 novembre 2026)
- Transforme le dossier source en dépôt publiable avec logo, README utilisateur, guide d’installation, politique de sécurité, contribution et modèles GitHub/Gitea.
- Ajoute le logo transparent aux archives source et Decky et vérifie sa présence au packaging.
- Adopte les candidats `keyfile_archive` autorisés par GameSourceHub pour Switch, même lorsque le catalogue ne certifie pas encore taille et SHA-256.
- Sélectionne uniquement la version sémantique la plus récente et non ambiguë, puis borne et inspecte l’archive avant d’extraire le seul `prod.keys`.
- Valide localement la structure privée sans journaliser de valeur, refuse liens, traversées, doublons, archives volumineuses et tout écrasement existant.
- Accepte les entrées firmware Switch `.nca` et `.cnmt.nca` aux noms de contenu exacts ; valide sur la machine de test les clés et le firmware 22.5.0 GameSourceHub puis le lancement Ryubing de `spacenx.nro`.

## 0.10.0-alpha.98 — acquisition GameSourceHub PS2/Switch (13 novembre 2026)
- Sépare l’autorisation fournisseur de la certification technique et adopte le contrat GameSourceHub 0.1.273.
- Accepte un candidat PS2/Switch autorisé avec taille et SHA-256 attendus sans prétendre que le serveur a déjà validé les octets ou le runtime.
- Télécharge en staging HTTPS borné, vérifie localement taille/hash/structure, puis délègue à l’adaptateur PCSX2 ou Ryubing transactionnel alpha.97.
- Conserve l’exigence `prod.keys` avant un firmware Switch et n’annonce la readiness qu’après validation locale.

## 0.10.0-alpha.97 — imports PCSX2 et Ryubing (13 novembre 2026)
- Ajoute les adaptateurs transactionnels de dumps utilisateur pour le BIOS PCSX2, `prod.keys` Ryubing et les archives firmware Switch.
- Résout uniquement les destinations Flatpak exactes et refuse symlinks, fichiers hors dossiers autorisés, dérive de taille/hash et écrasement silencieux.
- Valide la structure `RESET`/`ROMVER` des BIOS PS2 et la structure privée de `prod.keys` sans journaliser ses valeurs.
- Exige clés valides, hash d’archive et ensemble NCA borné avant firmware ; une version précédente est sauvegardée par renommage atomique.

## 0.10.0-alpha.96 — cores Libretro GameSourceHub (13 novembre 2026)
- Adopte le contrat `gamesourcehub-libretro-cores-v1` de GameSourceHub 0.1.272 pour neuf cores x86_64 vérifiés.
- Ajoute le parcours manette catalogue → aperçu → consentement → téléchargement → extraction sûre → détection locale.
- Vérifie taille et SHA-256 de l’archive et du fichier, entrée ZIP unique, ELF compatible, symboles Libretro, bibliothèques et versions de symboles avant publication atomique sans écrasement.
- Conserve explicitement le runtime non certifié jusqu’à un lancement de jeu réel et enregistre le hash installé sans exposer de chemin privé au frontend.

## 0.10.0-alpha.95 — contrat de préparation GameSourceHub (13 novembre 2026)
- Adopte le contrat GameSourceHub 0.1.272 de préparation/import des assets système sans confondre autorisation d’acquisition, vérification du payload et validation runtime locale.
- Ajoute à l’écran Systèmes les catalogues `decryption_keys` et `support_files`, accessibles à la manette même si l’ancienne liste d’affichage `contentTypes` ne les expose pas encore.
- Projette de façon bornée le protocole d’import, la destination logique, les hashes, l’ordre clés→firmware et les obligations d’adaptateur/runtime.
- Conserve le refus fermé : un plan fournisseur ne déclenche aucun téléchargement protégé et ne rend pas l’asset installable tant que l’adaptateur ROMDeck, la destination et la readiness locale ne sont pas certifiés.

## 0.10.0-alpha.94 — choix du core RetroArch par système (13 novembre 2026)
- Ajoute dans l'écran Systèmes un inventaire manette des cores RetroArch installés et compatibles.
- Permet de choisir explicitement un core système avant le téléchargement d'un jeu Store, notamment lorsque plusieurs cores sont présents.
- N'expose jamais le chemin privé du core au frontend et refuse les cores absents, incompatibles ou non vérifiés.
- Protège les profils manettes déjà préparés : ils doivent être restaurés avant un changement de core système.

## 0.10.0-alpha.93 — core RetroArch unique auto-configuré (13 novembre 2026)
- Configure automatiquement RetroArch au niveau système quand un seul core installé, compatible et vérifié existe pour la plateforme.
- Conserve le choix manuel si aucun core ou plusieurs cores compatibles sont présents, sans remplacer une configuration existante.
- Transmet au préflight GameSourceHub l'identité exacte `libretro:<core>` au lieu du faux adaptateur générique `retroarch`.
- Débloque notamment les profils locaux Lynx/Handy, Amiga/PUAE, Amstrad CPC/Caprice32 et WonderSwan/Beetle WonderSwan sur la machine de test.
- Revalide GameSourceHub 0.1.269 sur dix plateformes historiques sans créer de téléchargement à partir d'un artefact incomplet.

## 0.10.0-alpha.92 — détection des clés Ryubing importées (13 novembre 2026)
- Reconnaît en lecture seule `prod.keys` déjà importé dans les trois emplacements exacts Ryubing/Ryujinx Flatpak ou natif, sans autoriser l'inventaire générique à parcourir les données d'applications.
- Rend alors le jeu Switch lançable mais non certifié, jusqu'à ce que GameSourceHub fournisse la compatibilité exacte des clés et du firmware avec ce jeu.
- Maintient un blocage explicite si seule `title.keys` est présente : elle ne remplace jamais `prod.keys`.
- Refuse aussi le faux positif d'une `prod.keys` laissée uniquement dans le dossier BIOS générique : Ryubing doit réellement pouvoir la lire dans son propre dossier système.
- Distingue le firmware Ryubing réellement installé dans `Contents/registered` : non requis pour un NRO, présent mais non certifié pour un jeu retail, ou exigence encore inconnue sans sélection fournisseur.
- Transforme une indisponibilité HTTP 502/timeout du préflight GameSourceHub en aperçu bloqué réessayable au lieu d'une exception RPC Decky.

## 0.10.0-alpha.91 — micro-ordinateurs dans le Store et nouveaux lancements (13 novembre 2026)
- Inclut Amiga, Commodore, CPC, ZX Spectrum, PC-98, X68000, Atari ST/8-bit et les autres ordinateurs historiques dans Découvrir ; seuls les jeux PC natifs, DOS et ScummVM restent exclus.
- Ajoute les exécutables homebrew `.3dsx` et `.elf` au profil Nintendo 3DS.
- Valide des lancements réels supplémentaires sur Nintendo DS, Nintendo 3DS, Dreamcast, Nintendo 64, PSP et Wii avec des fixtures publiques vérifiées.
- Documente le plantage Gopher64 observé sur la machine de test et le repli explicite, limité au jeu, vers Mupen64Plus-Next pour N64.
- Valide Cemu avec un RPX Wii U public et documente le refus correct de Ryubing avant chargement d'un NRO sans `prod.keys`; transmet aussi les incohérences de vocabulaire Cemu et de firmware Switch observées sur GameSourceHub 0.1.267.

## 0.10.0-alpha.90 — matrice EmuDeck étendue (13 novembre 2026)
- Étend les formats directs Wii, Wii U, Switch, Xbox 360, Jaguar et Lynx selon la feuille de compatibilité EmuDeck.
- Ajoute 21 familles majeures RetroArch/EmuDeck au registre, dont Amiga, Commodore 16/64/VIC-20, Amstrad CPC, WonderSwan, Virtual Boy, Sega CD/32X, PC Engine CD, Neo Geo Pocket, Intellivision, ZX Spectrum, PC-98 et X68000.
- Permet d’installer RetroArch depuis son paquet Flathub exact tout en conservant le choix explicite et vérifié du core par jeu.
- Refuse les cores RetroArch compilés pour une autre architecture CPU au lieu de les présenter comme lançables.
- Corrige Atari Lynx : `lynxboot.img` est désormais un prérequis bloquant au lieu d’un faux « BIOS non requis ».
- Ajoute BigPEmu au contrat Jaguar et au diagnostic manette sans inventer d’installeur automatique.

## 0.10.0-alpha.89 — adoption GameSourceHub 0.1.265 (13 novembre 2026)
- Ajoute un résolveur au clic pour un site du catalogue : capacités v2 relues, contrat source/mode/URL exact, POST same-origin borné, aucun envoi de cookie et aucun téléchargement avant `download_ready=true`.
- Conserve les résultats `browser_required`/`interactive_required` comme blocages visibles au lieu de les transformer en lien prêt ou de boucler automatiquement.
- Revalide la cible résolue juste avant la tâche et lie la confirmation à l'intention source plutôt qu'à une URL signée éphémère ; seuls les hôtes exacts de la cible fraîche sont transmis au downloader.
- Consomme les groupes `systemAssetAlternativeGroups`, expose leur cardinalité et refuse de choisir arbitrairement un BIOS parmi les 105 variantes DuckStation observées.
- Transmet désormais aussi `emulator_version` dans le contexte du préflight système et affiche les libellés format/fichier source des variantes.

## 0.10.0-alpha.88 — priorité aux dumps GameSourceHub (13 novembre 2026)
- Place avant les fallbacks officiels/libres tout asset GameSourceHub réellement vérifié, téléchargeable et installable.
- Ne confond pas les références de métadonnées GameSourceHub/RetroBIOS avec des dumps disponibles : elles restent après le fallback utilisable et ne déclenchent aucun téléchargement.
- Revalide GameSourceHub 0.1.264 : PS2, PS3 et Switch ne fournissent toujours aucun asset système automatiquement installable dans les réponses observées ; le firmware PS3 officiel Sony 4.93 demeure le seul fallback officiel testé de bout en bout.
- Transmet au fournisseur le besoin de certifier les dumps locaux par payload, ainsi que le protocole d'import propre à chaque émulateur.

## 0.10.0-alpha.87 — firmware PS3 officiel et readiness RPCS3 réelle (13 novembre 2026)
- Valide le firmware PS3 officiel Sony 4.93 (206 197 916 octets, SHA-256 `158471fd834f8ea8036136b6aab43cd86c7ba73d79ca30e0af3c0fe0001cf365`) puis son installation dans RPCS3 sur la machine de test.
- Reconnaît le `dev_flash` réellement installé par RPCS3 au lieu d’exiger qu’une copie du PUP reste dans le dossier BIOS ; cet état est lançable mais reste non certifié par un manifeste ROMDeck persistant.
- Corrige la sonde de police du Flatpak RPCS3 pour son chemin réel `/usr/share/fonts/dejavu/DejaVuSans.ttf`.
- Ne transforme toujours pas les empreintes RetroBIOS en sources de téléchargement : elles servent à identifier et vérifier les imports utilisateur.

## 0.10.0-alpha.86 — OpenBIOS PS1 libre et audit firmware réel (13 novembre 2026)
- Ajoute PCSX-Redux OpenBIOS 20241206 comme alternative PS1 libre MIT, issue de la release Libreboot, avec taille fixe et SHA-256 vérifié contre le SHA-512 officiel.
- Présente cet asset avant les variantes RetroBIOS indicatives, avec confirmation explicite, téléchargement HTTPS borné, staging, contrôle d’empreinte, placement atomique et aucun écrasement.
- Enregistre le manifeste pour que la readiness DuckStation revalide le fichier à chaque lancement ; la compatibilité potentiellement inférieure au BIOS Sony reste annoncée.
- Reteste GameSourceHub 0.1.263 : les assets PS2, PS3 et Switch observés restent non installables (`content_verified=false`, `install_supported=false`, redistribution non établie), donc aucun octet protégé n’est récupéré.
- Valide sur la machine de test le téléchargement, l’empreinte, l’installation, la readiness et le lancement réel de Tetrade PS1 avec OpenBIOS ; corrige aussi la restauration du focus manette après chargement et preview des assets système.

## 0.10.0-alpha.85 — Campagne multi-console et redirect GitHub borné (13 novembre 2026)
- Valide les 34 consoles réellement exposées par les facettes GameSourceHub jusqu’au préflight : catalogue, fiche, release, alias de plateforme et sélection d’émulateur.
- Exécute réellement six familles locales prêtes (NES, GB, GBA, SNES, GameCube et Atari 2600) et confirme un processus d’émulation vivant avant arrêt ciblé.
- Termine le premier cycle Store complet sur Thwaite NES v0.04 : préflight, téléchargement, SHA-256, import, version, readiness et lancement Mesen.
- Autorise uniquement la transition connue `github.com` vers `release-assets.githubusercontent.com` pour les assets de release GitHub ; aucun wildcard ni autre hôte `githubusercontent.com` n’est accepté.

## 0.10.0-alpha.84 — Métadonnées juridiques non bloquantes pour les jeux (13 novembre 2026)
- Retire acquisition, redistribution et licence des conditions techniques d’installation et de lancement d’un jeu GameSourceHub.
- Conserve ces valeurs comme informations de fiche uniquement ; leur absence ne produit plus de bloqueur ni n’empêche un jeton d’installation.
- Maintient les contrôles nécessaires au fonctionnement sûr : identité jeu/plateforme, artefact HTTPS direct, extension compatible, taille, SHA-256, payload, destination, émulateur et BIOS/firmware requis.
- Les jeux déjà locaux ne subissent aucun contrôle de licence distant au lancement.

## 0.10.0-alpha.83 — Réinstallation d’asset évitée avant réseau (13 novembre 2026)
- Détecte dans l’aperçu qu’un BIOS/firmware certifié identique est déjà présent, à partir de sa taille et de son SHA-256 exacts, puis n’émet aucun jeton ni tâche de téléchargement.
- Distingue ce cas d’un fichier différent, qui reste préservé et bloqué avant tout accès réseau avec un motif explicite d’absence d’écrasement.
- Reteste GameSourceHub 0.1.263 après redémarrage : les contextes Gopher64/N64 et Stella/Atari 2600 sont désormais reconnus ; leurs releases commerciales observées restent correctement refusées faute de droits, licence et intégrité certifiés.

## 0.10.0-alpha.82 — Premier asset système libre certifié (13 novembre 2026)
- Consomme le vocabulaire de contexte GameSourceHub 0.1.263 et transmet au préflight système l’adaptateur, le packaging et la version installée réellement observés.
- Ajoute une sonde non graphique strictement allowlistée `mgba --version`, sans shell, environnement d’affichage ni interrogation arbitraire d’AppImage/AppDir.
- Permet de valider le nouveau BIOS GBA libre Cult of GBA uniquement dans le contexte certifié mGBA 0.10.5 natif ; tout autre contexte reste fermé.
- Expose et teste la frontière entre certification du fournisseur, certification du payload et compatibilité locale ; aucun BIOS protégé n’est concerné.

## 0.10.0-alpha.81 — Contrat GameSourceHub 0.1.261 fermé proprement (13 novembre 2026)
- Normalise les identités fournisseur `melonDS` vers `melonds` et `dolphin-emu` vers `dolphin`, tout en conservant les IDs locaux exacts pour le lancement et DeckLink.
- Distingue un vrai `catalog_revision_mismatch` des refus de contexte 409 ; un émulateur inconnu de GameSourceHub devient un aperçu bloqué lisible, pas une exception RPC ni un faux changement de snapshot.
- Respecte `systemAssetDependencySelectionCertified=false` : les 105 variantes BIOS PS1 indicatives ne sont plus préflightées comme 105 exigences simultanées. ROMDeck affiche un seul blocage fournisseur borné et n’installe rien.
- Ajoute quatre régressions couvrant les conflits 409, les alias fournisseur, la comparaison d’adaptateur et la sélection de dépendances non certifiée.

## 0.10.0-alpha.80 — Packaging EmuDeck normalisé pour GameSourceHub (13 novembre 2026)
- Projette les backends locaux précis `emudeck-appdir` et `emudeck-appimage` vers le vocabulaire de contrat GameSourceHub `emudeck`, sans perdre leur identité interne dans ROMDeck ou DeckLink.
- Évite le HTTP 409 `system_packaging_context_unknown` qui interrompait le préflight avant l’évaluation des droits, du payload et des dépendances.
- Ajoute une régression dédiée sur un Mesen AppDir détecté ; validation réelle machine de test et matrice multi-console consignées séparément.

## 0.10.0-alpha.79 — Contrat GameSourceHub 0.1.260 contextualisé (13 novembre 2026)
- Ajoute les facettes serveur source et genre à Découvrir, par pages bornées et avec restauration du focus manette ; aucun filtrage incomplet des seules cartes visibles.
- Épingle chaque page de jeux à `catalog_revision`. Un HTTP 409 de snapshot relance proprement la première page courante au lieu de mélanger deux révisions ou de reprendre un cache silencieux.
- Transmet au préflight v2 l’identité du jeu, la révision, l’adaptateur, le packaging et la version d’émulateur installée vérifiable.
- Consomme `requiredBySource` et les groupes alternatifs du nouveau contrat système : une variante régionale indicative n’est plus traitée comme une dépendance obligatoire ; la dépendance exacte reste bloquée si la destination, les droits ou la compatibilité ne sont pas certifiés.
- Transforme les réponses système HTTP 409 structurées en motifs utilisateur stables (`rights_not_verified`, `payload_unavailable`, compatibilité, etc.) et conserve le contexte console/émulateur dans une reprise de tâche.
- Contrat réel 0.1.260 : filtres SNES source+genre validés sur 315 résultats ; PS2 retourne une dépendance BIOS requise et des bloqueurs structurés, sans octet ni jeton installable. Gate source : 335 tests, RPC 71/71, compileall, typecheck et build PASS.
- Alpha.79 déployée sur la machine de test : navigation sources/genres et sélection d'un site du catalogue validées au pad, préflight PS2/direct BIOS validés sans exception ni tâche, log backend vide, route et entrée distante restaurées.

## 0.10.0-alpha.78 — Découvrir console-only et RetroBIOS auto-actualisé (13 novembre 2026)
- Découvrir n’interroge plus le catalogue tant qu’une console prise en charge n’est pas choisie ; le filtre « Toutes plateformes » reste réservé à la bibliothèque locale.
- Les facettes GameSourceHub sont réduites aux systèmes console réellement reconnus par ROMDeck. Windows, micro-ordinateurs non pris en charge, DOS et ScummVM ne peuvent plus apparaître dans le Store console.
- RetroBIOS actualise automatiquement le profil demandé au plus toutes les dix minutes, conserve ETag/commit, utilise `If-None-Match`, publie l’état du cache et retombe sur la dernière copie valide hors ligne.
- Une liste vide `systemAssetRequirements` ne contourne plus l’exigence firmware des consoles complexes.
- Matrice réelle machine de test : 15 jeux candidats sur 15 plateformes, 15 émulateurs correctement sélectionnés, mais zéro jeton installable car GameSourceHub 0.1.258 omet encore certification, droits, licence, SHA-256 et/ou artefact compatible. Aucun téléchargement n’a été lancé.
- Gate source : 331 tests, contrat RPC 71/71, compileall, typecheck, build, packaging et intégrité PASS.
- Alpha.78 déployée et chargée sur la machine de test. Runtime : 34 consoles et 24 246 jeux console affichés, navigation Découvrir validée au pad, cache RetroBIOS réel `updated` puis `fresh` sur le commit `9d8dcb1634f5`, et préflight PS2 correctement bloqué sur la déclaration BIOS/firmware vide.

## 0.10.0-alpha.77 — Prérequis Store installés dans une seule opération (13 novembre 2026)
- Le préflight d’un jeu lie désormais l’émulateur réellement sélectionné, les exigences BIOS/firmware exactes et l’artefact du jeu dans une même confirmation.
- Un émulateur absent est installé depuis l’AppID Flathub allowlisté puis configuré avant le jeu ; un moteur compatible déjà présent est réutilisé sans installation concurrente.
- Les fichiers système librement redistribuables ne sont installés que si GameSourceHub fournit consentement, licence, taille, SHA-256, compatibilité émulateur et destination certifiés.
- Les consoles à firmware obligatoire sont refusées si le préflight du jeu omet `systemAssetRequirements`; une dépendance liée à une autre console ou un autre émulateur est également refusée.
- Les BIOS, firmwares et clés protégées restent en import de dump utilisateur vérifié : RetroBIOS ne fournit que des métadonnées et ne vaut pas autorisation de télécharger les octets.
- Gate source : 329 tests, contrat RPC 71/71, compileall, typecheck, build, packaging et intégrité PASS. Machine de test charge alpha.77 ; GameSourceHub 0.1.258 ne fournit encore aucun jeu avec ce contrat positif complet, donc aucun jeu ni BIOS réel n’a été acquis.

## 0.10.0-alpha.76 — Fallback RetroBIOS sûr et DOSBox Staging (13 novembre 2026)
- Consulte l’API de métadonnées RetroBIOS lorsque GameSourceHub ne fournit aucune exigence BIOS/firmware pour le système demandé.
- N’expose jamais les chemins de dépôt comme téléchargements : RetroBIOS précise que ses métadonnées sont MIT mais qu’aucune licence n’est accordée sur les BIOS, firmwares, clés ou ROMs tiers.
- Affiche donc noms, exigences, tailles et empreintes comme aide de diagnostic seulement ; téléchargement et copie restent fermés tant que GameSourceHub ne certifie pas redistribution, compatibilité et destination d’adaptateur.
- Ajoute DOSBox Staging `io.github.dosbox-staging` à l’installation Flathub allowlistée avec le profil documenté `--fullscreen --conf {rom}`.
- Retire le faux lancement direct des ZIP DOS : seuls les launchers `.conf` sont désormais classés automatiquement comme contenus DOS lançables.
- Les besoins côté GameSourceHub et la frontière légale RetroBIOS sont transmis par le pont PC-only ; aucun BIOS, firmware, clé ou jeu supplémentaire n’a été téléchargé.
- Machine de test détecte 17 émulateurs après installation de DOSBox Staging 0.83.0. Gate finale : 323 tests, contrat RPC 71/71, compileall, typecheck et build PASS ; alpha.76 déployée, non publiée.

## 0.10.0-alpha.75 — Matrice émulateurs et N64/Gopher64 (13 novembre 2026)
- Confronte le catalogue GameSourceHub 0.1.257 sur 22 plateformes : les cartes `available_only` restent des candidats syntaxiques, pas des contenus installables attestés.
- Refuse le préflight actuel de `240p Test Suite` NES et d’un jeu PSP commercial lorsque droits, licence, SHA-256, taille ou payload ne sont pas certifiés ; aucun nouveau contenu n’est téléchargé.
- Installe sur la machine de test melonDS, Azahar, Cemu, Flycast, PCSX2 et ScummVM depuis les AppID Flathub allowlistés, puis vérifie leurs profils directs.
- Ajoute Gopher64 comme moteur N64 prioritaire : Flatpak `io.github.gopher64.gopher64`, lancement plein écran direct, profil P1 Xbox/Steam Input documenté et avertissement honnête pour l’affectation multijoueur.
- Migre uniquement les profils ROMDeck exacts Gopher64 sans plein écran et l’ancienne fixture PCSX2 possédée vers les profils Flatpak actuels.
- Machine de test expose désormais 16 émulateurs détectés. Les lancements Steam NES/GBA/Atari/GameCube et directs GB/SNES ont créé les processus attendus ; la capture Gamescope reste noire et ne prouve pas le rendu.
- Gate finale : 318 tests, contrat RPC 71/71, compileall, typecheck et build PASS. Build de développement déployé sur la machine de test, non publié.

## 0.10.0-alpha.74 — Confirmations imbriquées controller-first (13 novembre 2026)
- B annule maintenant l’aperçu le plus profond avant de fermer une fiche : Store, installation/mise à jour d’émulateur, RetroBIOS, import BIOS/firmware, restauration de sauvegarde et désinstallation.
- Chaque aperçu possède aussi une action d’annulation visible et focusable ; le focus revient au bouton qui a créé l’aperçu.
- Un seul aperçu Store ou système reste actif à la fois, afin d’éviter plusieurs jetons de confirmation concurrents dans une interface console.
- Une annulation efface le message de confirmation devenu périmé sans modifier de fichier ni consommer le jeton backend.
- Publication confirmée : commit `75286da572b07b360ea3fbd938a06a45fa5faeed`, tag `v0.10.0-alpha.74`, cinq assets publics vérifiés.

## 0.10.0-alpha.73 — Parcours intégral à la manette (13 novembre 2026)
- Ajoute les sélecteurs de dossiers Decky pour les ROMs, la destination d’installation, les BIOS/firmwares et les sauvegardes.
- Ajoute les sélecteurs de fichiers pour les exécutables d’émulateur et les imports utilisateur BIOS/firmware ; les champs texte restent un mode avancé utilisable avec le clavier virtuel Steam.
- Permet d’effacer chaque champ texte avec un contrôle focusable sans ouvrir de clavier.
- Donne à B un comportement hiérarchique : annuler une confirmation, fermer une fiche ou revenir de la configuration d’un système avant de quitter ROMDeck, avec restauration du focus.
- Masque la grille des systèmes pendant leur configuration et expose un bouton de retour visible.
- Traite l’annulation des sélecteurs comme une action normale, restaure le bouton d’origine et restaure aussi la navigation latérale après fermeture d’une erreur.
- Machine de test : clavier virtuel, sélecteurs Decky dossier/fichier, retours des fiches jeu/système et focus exact validés uniquement à la manette ; aucun réglage ni chemin n’a été modifié pendant ces contrôles.
- Gate finale : 314 tests, contrat RPC 71/71, compileall, typecheck, build, packaging et intégrité des archives PASS.

## 0.10.0-alpha.72 — Galerie IGDB navigable à la manette (13 novembre 2026)
- Transforme les captures GameSourceHub same-origin en contrôles focusables plutôt qu’en images décoratives.
- Ouvre une vue agrandie bornée, ferme avec B/Échap ou le bouton visible et rend le focus à la capture d’origine.
- Conserve la limite de six captures, le chargement paresseux et le décodage asynchrone.
- La validation machine de test a détecté puis corrigé les boutons HTML que Steam sautait au D-pad et la perte de focus au retour ; la fiche réelle `James Bond 007: Agent Under Fire` expose cinq captures, l’aperçu tient dans 1200×637 à 1280×800 et B rend le focus à la première capture.
- Gate finale : 311 tests, RPC 71/71, compileall, typecheck et build PASS.

## 0.10.0-alpha.71 — État hors ligne par page Store (13 novembre 2026)
- Propage l’état `offline_cached` et `stale` de la page de résultats jusqu’à l’interface, au lieu de se fier uniquement au bootstrap.
- Affiche un avertissement manette explicite et rappelle qu’une installation exige toujours un préflight réseau frais.
- Vérifie qu’une page filtrée reprise du cache conserve exactement ses critères et son tri.
- Gate : 310 tests, RPC 71/71, compileall, typecheck et build PASS. Machine de test en ligne : 24 cartes, statut frais exact et aucun faux avertissement hors ligne.

## 0.10.0-alpha.70 — Filtres Store attestés de bout en bout (13 novembre 2026)
- Refuse d’envoyer un filtre ou tri non annoncé dans le bootstrap ROM Discovery.
- Vérifie que chaque page GameSourceHub renvoie exactement plateforme, région, langue, disponibilité et tri demandés.
- Ferme le cas où l’interface afficherait une coche active alors qu’un serveur ancien aurait ignoré silencieusement le critère.
- Gate : 308 tests, RPC 71/71, compileall, typecheck et build PASS. Machine de test : SNES + USA + FR + candidats + variantes attestés, 27 résultats et ordre 5/4/3 versions.

## 0.10.0-alpha.69 — Filtre Store des versions candidates (13 novembre 2026)
- Ajoute le filtre serveur `available_only` annoncé par GameSourceHub, combinable avec recherche, plateforme, région, langue et tri.
- Le libellé reste volontairement « version candidate » : aucune fiche n’est déclarée installable avant le préflight droits/licence/taille/hash/payload.
- Remet la pagination à zéro lors de l’activation et explique la limite directement dans l’interface manette.
- Gate : 307 tests, RPC 71/71, compileall, typecheck et build PASS. Machine de test : 36 926 résultats candidats contre 36 955 fiches totales, 24 cartes et zéro chevauchement sur 75 contrôles.

## 0.10.0-alpha.68 — Tri Store attesté (13 novembre 2026)
- Ajoute les trois tris serveur annoncés par GameSourceHub : titre A–Z, titre Z–A et nombre de versions.
- Transmet le tri avec recherche, plateforme, région, langue et pagination ; aucun tri limité aux seules cartes visibles.
- Refuse tout identifiant de tri non allowlisté côté client backend.
- Gate : 306 tests, RPC 71/71, compileall, typecheck et build PASS. Machine de test : tri `variants` réel sur SNES/USA/FR, 27 résultats, premières cartes à 5, 4 puis 3 versions.

## 0.10.0-alpha.67 — Filtres région/langue controller-first (13 novembre 2026)
- Transmet les filtres GameSourceHub officiels `region` et `language` jusqu’à la requête paginée réelle, sans filtrage approximatif côté client.
- Affiche les 18 régions et 20 langues annoncées par GameSourceHub par groupes bornés de huit choix.
- Réinitialise la page des jeux lors d’un changement de filtre et conserve plateforme, région et langue dans une même requête serveur.
- Restaure activement le focus Steam sur le premier choix après chaque page de plateforme, région ou langue.
- Gate source : 305 tests, contrat RPC 71/71, compileall, typecheck et build PASS.
- Machine de test : 18 régions et 20 langues réelles, filtre Europe + EN à 2 343 résultats, 24 cartes, 15 jaquettes, zéro chevauchement sur 71 contrôles et focus restauré sur Italy après pagination.

## 0.10.0-alpha.66 — Filtre Store multi-console borné (13 novembre 2026)
- Confronte le client au Store réel GameSourceHub 0.1.256 : 36 955 jeux, 45 339 versions, 131 plateformes et 20 842 jaquettes.
- N’affiche plus les 131 facettes dans une seule ligne de contrôles ; douze consoles maximum sont rendues à la fois.
- Conserve l’accès à toutes les plateformes par pages précédente/suivante et affiche la plage courante ainsi que le filtre actif.
- Le catalogue de jeux reste paginé à 24 cartes ; aucun chargement global n’est ajouté.
- Gate source : 304 tests, contrat RPC 71/71, compileall, typecheck et build PASS.
- Machine de test : pages 1/2 sur 131 consoles, filtre Atari 2600 à 698 résultats, 24 cartes, 16 jaquettes rendues et zéro chevauchement sur 52 contrôles visibles.

## 0.10.0-alpha.65 — Configuration de stockage atomique (13 novembre 2026)
- Remplace les quatre écritures frontend successives par une seule RPC backend.
- Redécouvre et revalide le candidat au moment de la confirmation afin de refuser un volume retiré entre affichage et clic.
- Valide tous les réglages avant mutation, les écrit dans un seul remplacement atomique et restaure l’état en mémoire si l’écriture échoue.
- Sérialise les sauvegardes de configuration concurrentes et nettoie le fichier temporaire si la permutation finale échoue.
- Gate source : 303 tests, contrat RPC 71/71, compileall, typecheck et build PASS.
- Machine de test : candidat disparu refusé sans aucune mutation des réglages ; bridge installé vérifié à 71/71 méthodes, zéro méthode manquante ou inutilisée.

## 0.10.0-alpha.64 — Choix visuel du stockage (13 novembre 2026)
- Détecte en lecture seule les layouts `Emulation/roms` déjà présents dans le home et sur les volumes externes réellement montés.
- Ajoute dans Paramètres des cartes sélectionnables à la manette pour configurer ROMs et destination d’installation sans saisir de chemin.
- Reprend automatiquement BIOS et sauvegardes seulement quand les dossiers correspondants existent ; aucun dossier n’est créé silencieusement.
- Borne la détection à 128 montages et 16 candidats, déduplique les chemins et refuse les dossiers résiduels hors ligne.
- Gate source : 300 tests, RPC 70/70, compileall, typecheck et build PASS.
- Machine de test : état vide, apparition/disparition d’une fixture interne, bouton actif et 24 contrôles sans chevauchement validés ; fixture supprimée sans modifier la configuration.

## 0.10.0-alpha.63 — État guidé de tous les emplacements (13 novembre 2026)
- Distingue dans la santé interactive la racine d’installation, les ROMs, les BIOS/firmwares et les sauvegardes, chacune avec son état disponible/hors ligne.
- Affiche sous chaque réglage une explication lisible et controller-first des opérations bloquées, au lieu d’attendre une erreur au téléchargement, à RetroBIOS ou au snapshot.
- Conserve la confidentialité du diagnostic exporté : seulement les booléens et compteurs sont inclus, jamais les chemins configurés.
- Réutilise une même photographie bornée de `/proc/mounts` pour éviter des résultats contradictoires pendant un appel de santé.
- Gate source : 297 tests, RPC 70/70, compileall, typecheck et build PASS.
- Machine de test : alpha.63 chargée, destination disponible affichée dans Paramètres et 22 contrôles visibles sans chevauchement à 1280×800.


## 0.10.0-alpha.62 — Stockages externes réellement présents (13 novembre 2026)
- Lit une seule table de montages bornée et distingue un volume actif d’un ancien dossier vide resté sur la racine système.
- Couvre microSD SteamOS, `/run/media/<utilisateur>/<volume>`, `/mnt` CachyOS et `/var/mnt` Bazzite/Fedora Atomic.
- Refuse scan, import, Store, BIOS/RetroBIOS et sauvegardes tant que le stockage externe configuré n’est pas réellement monté, sans marquer les jeux absents ni supprimer de données.
- Affiche dans Paramètres un état explicite « stockage hors ligne » et désactive l’analyse jusqu’au retour du volume.
- Gate source : 296 tests, RPC 70/70, compileall, typecheck et build PASS.

## 0.10.0-alpha.61 — Stockages sûrs SteamOS/Bazzite/CachyOS (13 novembre 2026)
- Refuse comme racines ROMDeck la racine système, un home entier, un arbre Steam/Flatpak, un conteneur ou la racine exacte d’un volume monté.
- Accepte les sous-dossiers EmuDeck usuels sur stockage interne, microSD SteamOS, disque externe CachyOS et alias Fedora Atomic/Bazzite `/var/home` et `/var/mnt`.
- Revérifie les chemins résolus au moment de l’import et du préflight Store afin qu’un lien symbolique ne puisse pas rediriger une destination apparemment sûre vers le système.
- Applique aussi la protection aux anciens réglages lors des scans ROM, inventaires BIOS, snapshots de sauvegardes, installations RetroBIOS et récupération de remplacements.
- Gate final alpha.61 : 292 tests, RPC 70/70, compileall, typecheck, build, packaging et intégrité des deux ZIP PASS.

## 0.10.0-alpha.60 — Reprendre un jeu réellement lancé (13 novembre 2026)
- Ajoute un historique de lancement strictement local : date du dernier lancement et compteur par jeu, sans export vers GameSourceHub ou DeckLink.
- Enregistre un lancement direct uniquement après création réussie du processus, et un lancement Game Mode uniquement après acceptation par Steam.
- Remplace le faux bloc générique « Reprendre » par les derniers jeux réellement lancés, avec jaquette, titre officiel, accès manette direct à la fiche et à l’assistant prélancement.
- Donne le premier focus manette au jeu à reprendre lorsqu’un historique existe ; sans historique, l’accueil explique quand cette section sera alimentée.
- Migre le schéma 13 vers 14 avec sauvegarde préalable `backup-v13`, valeurs neutres et index borné sur la dernière activité.

## 0.10.0-alpha.59 — Contraintes GameSourceHub liées à l’installation (13 novembre 2026)
- Consomme les contraintes exactes `launcher`, `mod`, `patch` et `online` déclarées par le préflight GameSourceHub, sans inférer de version depuis un titre ou un nom de fichier.
- Exige pour chaque contrainte composant, version exacte, source et politique `block`/`warn`; une déclaration incomplète ferme l’installation avant téléchargement.
- Lie la liste normalisée au jeton de confirmation et l’affiche dans le préflight controller-first avant l’action Installer.
- Après installation réussie, remplace transactionnellement uniquement les contraintes possédées par GameSourceHub ; les exigences manuelles de l’utilisateur sont préservées.
- Le même résultat alimente ensuite readiness, fiche, assistant pré-lancement, lancement direct, Steam autonome et DeckLink.

## 0.10.0-alpha.58 — Préflight GameSourceHub multi-console borné (13 novembre 2026)
- Normalise explicitement les seuls identifiants fournisseur connus qui diffèrent des IDs ROMDeck/EmuDeck : `gamecube→gc`, `mastersystem→sms` et `gamegear→gg`.
- Une release GameCube commerciale candidate atteint désormais le préflight et affiche droits, licence, taille, SHA-256 et payload manquants au lieu d’une fenêtre technique `Python Exception`.
- Les plateformes inconnues restent refusées sans inférence depuis leur libellé ; destination et comparaison utilisent toujours l’ID ROMDeck canonique.
- Gate source : 280 tests, RPC 68/68, compileall, typecheck et build PASS.

## 0.10.0-alpha.57 — Retrait explicite d’un raccourci Steam géré (13 novembre 2026)
- Ajoute sur la fiche locale une action controller-first distincte pour retirer uniquement le raccourci Steam possédé par ROMDeck, sans désinstaller le jeu.
- Exige une seconde confirmation en modale, piégeage du focus, annulation B/Échap et restauration du focus.
- Ne supprime le mapping local qu’après confirmation Steam de disparition de l’AppID exact ; un mapping externe, changé ou incohérent est refusé.
- Efface seulement les signatures d’artwork ROMDeck de cet AppID après retrait confirmé ; ROM, saves, BIOS, firmware et profils restent intacts.
- Gate source : 279 tests, RPC 68/68, compileall, typecheck et build PASS. Validation machine de test consignée dans les notes de test.

## 0.10.0-alpha.56 — Cores RetroArch sur stockage EmuDeck externe (13 novembre 2026)
- Corrige la contradiction qui découvrait un `emulationPath` EmuDeck externe puis rejetait ses cores parce qu’ils étaient hors du home.
- Autorise uniquement `tools/retroarch/cores` et `tools/RetroArch/cores` contenus dans la racine `tools` issue du `settings.sh` validé ; un symlink qui sort de cette racine reste refusé.
- Conserve validation nom/système, appartenance au joueur, fichier ordinaire, lisibilité et en-tête ELF partagé.
- Ajoute une régression avec layout externe type carte SD et une tentative de sortie par symlink.
- Gate source : 275 tests, RPC 67/67, compileall, typecheck et build PASS. Machine de test : layout externe isolé accepte Snes9x et refuse un core mGBA atteint par symlink sortant ; répertoire temporaire supprimé automatiquement.

## 0.10.0-alpha.55 — Version exacte des émulateurs Flatpak pour DeckLink (13 novembre 2026)
- Renseigne `emulatorVersion` depuis le paquet Flatpak exact et ajoute sa révision/commit vérifiée dans `emulatorRevision`; si la version marketing est absente, la valeur exacte `commit:<64 hex>` sert de repli.
- Interroge uniquement un AppID allowlisté, comme l'auteur du home joueur, sans shell, avec environnement borné et timeout de trois secondes.
- Met en cache le résultat cinq minutes : les polls DeckLink répétés ne relancent aucune commande Flatpak.
- Rejette version contenant des contrôles et commit non hexadécimal ; AppImage/AppDir/native restent honnêtement sans version plutôt que d’invoquer un GUI avec `--version`.
- Gate source : 274 tests, RPC 67/67, compileall, typecheck et build PASS. Machine de test : Dolphin fournit un commit de 64 hex, projeté exactement comme version de 71 caractères ; second appel servi par cache en 0 ms.

## 0.10.0-alpha.54 — Identité émulateur enrichie pour DeckLink (13 novembre 2026)
- Le contrat fournisseur DeckLink v2 expose maintenant le backend borné (`native`, `flatpak`, `emudeck-appimage` ou `emudeck-appdir`), l’AppID Flatpak uniquement s’il appartient à l’allowlist ROMDeck et le core RetroArch uniquement s’il est connu.
- Aucun chemin d’exécutable/core, argument de commande ou valeur arbitraire n’est transmis ; les consommateurs v2 existants conservent les champs précédents.
- Les tests couvrent un core mGBA natif et un paquet Flatpak mGBA, avec vérification explicite d’absence de fuite de chemin.
- GameSourceHub reçoit une demande structurée distincte pour publier source, version, licence et empreinte des cores libretro avant toute installation automatique.
- Gate source : 271 tests, RPC 67/67, compileall, typecheck et build PASS. Machine de test : contrat v2 réel sur association Steam Mesen, backend borné et absence de chemin privé vérifiés après déploiement alpha.54.

## 0.10.0-alpha.53 — Cores RetroArch explicites par jeu (13 novembre 2026)
- Inventorie sans récursion les cores libretro réellement installés dans les dossiers utilisateur RetroArch et les layouts EmuDeck reconnus ; seuls les noms exacts allowlistés et fichiers ELF partagés ordinaires, lisibles et possédés par l’utilisateur sont proposés.
- La fiche locale permet de choisir le core compatible à la manette, sans jamais le déduire de l’extension du jeu ; le chemin local reste privé.
- Le profil par jeu obtenu est partagé par readiness, lancement direct, lanceur Steam, préparation multimanette et DeckLink. Changer de core exige d’abord le rollback d’un profil manettes préparé.
- Un core supprimé, illisible, inconnu, hors système ou remplacé par un lien symbolique bloque désormais proprement avant lancement.
- Après sélection, le focus revient sur « Utiliser le choix de la console », action active et logique ; il ne tente pas de cibler le bouton du core devenu désactivé.
- Gate source : 269 tests, RPC 67/67, compileall, typecheck et build PASS.
- Machine de test : absence réelle de RetroArch/core détectée sans faux positif ; fixture isolée SNES parcourue au D-pad, choix Snes9x, focus post-sélection, propagation readiness/Steam et blocage après disparition du core vérifiés, puis fixture et entrée distante retirées.

## 0.10.0-alpha.52 — Mises à jour d’émulateurs Flatpak consenties (13 novembre 2026)
- Compare le commit du paquet utilisateur installé au commit courant du même AppID allowlisté sur Flathub ; aucun binaire natif/AppImage/EmuDeck n’est remplacé implicitement.
- Ajoute un aperçu controller-first, un jeton frais à usage unique, une confirmation, une tâche annulable/reprenable et la vérification du commit réellement installé.
- Revérifie les deux commits juste avant l’opération et le profil ROMDeck après mise à jour ; une dérive ou un paquet non allowlisté ferme le parcours.
- Corrige le focus perdu après un résultat « déjà à jour » : le bouton de vérification récupère le focus aux bornes Steam/Decky.
- Gate source : 265 tests, RPC 66/66, compileall, typecheck et build PASS.
- Machine de test : six Flatpaks allowlistés (Dolphin, Ryubing, RPCS3, PPSSPP, xemu, Stella) comparés réellement et déjà à jour ; PS2 sans paquet correspondant refusé proprement, UI/focus validés au D-pad sans mutation.

## 0.10.0-alpha.51 — Snapshots et restauration des sauvegardes à la manette (13 novembre 2026)
- Ajoute à chaque fiche locale une association explicite jeu ↔ dossier de sauvegarde parmi les seules racines configurées et leurs dossiers directs ; aucune correspondance n’est déduite du titre.
- Crée des snapshots ZIP privés et bornés, puis restaure seulement après un aperçu et une seconde confirmation controller-first.
- Avant restauration, capture automatiquement l’état vivant ; extraction en staging, validation anti-traversal/symlink/chiffrement, empreinte liée au jeton frais et remplacement atomique avec rollback.
- SQLite v12→v13 mémorise uniquement l’association après backup complet ; retirer l’association ne supprime aucun fichier ni snapshot.
- Gate source : 260 tests, RPC 64/64, compileall, typecheck et build PASS.
- Machine de test : cycle isolé réel snapshot→mutation→restauration, backup pré-restauration et schéma 13 vérifiés ; panneau 1280×800 atteint au D-pad, état sans racine lisible sans chevauchement, entrée distante nettoyée.

## 0.10.0-alpha.50 — Jaquettes liées rafraîchies sans rafale (13 novembre 2026)
- À l’ouverture d’un jeu installé lié à GameSourceHub, rafraîchit uniquement sa fiche publique si le cache local a plus de six heures.
- Réinjecte dans la bibliothèque le titre officiel, la jaquette proxifiée, l’identité IGDB et les métadonnées joueurs enrichies après l’installation, sans forcer un passage préalable par le Store.
- Les jeux locaux non liés ne contactent jamais le fournisseur ; une indisponibilité conserve la fiche locale et une fiche fraîche ne déclenche aucun nouvel appel.
- Le Store réel 0.1.256 annonce 20 842 covers : les entrées enrichies comme plusieurs jeux 007 exposent correctement leurs médias IGDB same-origin, tandis que `240p Test Suite` reste honnêtement sans image car aucune donnée amont n’est fournie.
- Gate source : 255 tests, RPC 59/59, compileall, typecheck, build, packaging et intégrité des archives PASS.
- Machine de test : une liaison GBA temporaire obsolète récupère le titre officiel et une vraie jaquette IGDB au premier appel ; le second est servi localement par le TTL. Liaison et ligne catalogue d’origine restaurées, aucune donnée de jeu modifiée.

## 0.10.0-alpha.49 — Versions exactes jusque dans Steam et mise à jour confirmée (13 novembre 2026)
- Ferme le dernier contournement de compatibilité : le lanceur autonome des raccourcis Steam relit les contraintes launcher/mod/correctif/online juste avant `exec`, compare la version comme identité opaque exacte et bloque avant tout émulateur si la politique l’exige.
- Un avertissement non bloquant reste lançable mais est notifié ; blocage et avertissement enregistrent un état borné avec version installée/provenance, version requise/source, composant et politique pour le diagnostic Game Mode.
- Le parcours de mise à jour affiche version, release et asset officiel, puis ouvre une confirmation controller-first ; l’installation exige le jeton frais issu de la vérification, expire après une heure, valide SHA-256/manifeste et conserve le rollback.
- Le rechargement du plugin reste explicite après permutation afin de ne pas interrompre silencieusement Steam/Decky.
- Gate source : 252 tests, RPC 58/58, compileall, typecheck, build, packaging et intégrité des archives PASS.
- Machine de test : le lanceur Steam sort avec le code 78 avant émulateur sur contrainte bloquante ; le dialogue de confirmation s’ouvre au pad avec focus direct, deux boutons visibles et retour B sur l’action d’origine. Fixture, contrainte et état temporaire retirés ; entrée distante désactivée.

## 0.10.0-alpha.48 — Focus stable du choix d’émulateur (13 novembre 2026)
- Restaure explicitement le focus après le rerender asynchrone d’un choix par jeu : après sélection, le bouton de retour au profil console reçoit le focus ; après retour, le bouton de l’émulateur effectif le récupère.
- Réessaie aux bornes 0/100/300/800/1200 ms afin de traverser le gestionnaire de focus Steam sans boucle permanente.
- Gate finale : 248 tests, RPC 58/58, compileall, typecheck, build et archives PASS. Machine de test : les deux transitions de focus sont directes après rechargement effectif du frontend ; zéro override résiduel.

## 0.10.0-alpha.47 — Choix d’émulateur par jeu (13 novembre 2026)
- Ajoute un profil émulateur propre à chaque jeu avec repli explicite sur le choix par défaut de la console.
- Le moteur résolu est partagé par readiness, lancement direct, lanceur Steam, prévisualisation Steam, préparation manettes et contrat DeckLink ; aucune branche ne conserve silencieusement l’ancien choix global.
- La fiche locale ne propose que les émulateurs compatibles, installés et disposant d’un profil direct borné ; le choix reste entièrement navigable à la manette.
- Une configuration manettes déjà préparée bloque un changement effectif d’émulateur jusqu’à sa restauration, afin de ne laisser aucun profil orphelin.
- SQLite v11→v12 crée la table dédiée après backup complet ; retirer le choix par jeu restaure le profil console sans supprimer l’émulateur ni ses données.
- Gate finale : 248 tests, RPC 58/58, compileall, typecheck, build, packaging et archives PASS. Machine de test : migration, choix/repli Switch au pad et nettoyage vérifiés.

## 0.10.0-alpha.46 — Mise à jour complète transactionnelle (13 novembre 2026)
- Ajoute un chemin effectif d’update uniquement pour le contrat certifié `whole_file_replace_v1` : base ROMDeck gérée unique, identité jeu/plateforme, source épinglée, version exacte et SHA-256 actuel doivent tous correspondre.
- Le préflight exige en plus droits, licence, taille, SHA-256 du nouveau payload, version résultante et nom de fichier identique ; toute dérive invalide la confirmation.
- Le téléchargement est vérifié puis passe par le remplacement journalisé existant : backup durable conservé, commit atomique et récupération après coupure.
- L’interface distingue installation de base et mise à jour transactionnelle, affiche la version de base exigée et demande une confirmation explicite « avec backup ».
- Les DLC et imports natifs d’émulateurs restent fermés : ils exigent des adapters RPCS3/Ryubing/etc. distincts, pas un remplacement générique.
- Gate locale : 241 tests, contrat RPC 56/56, compileall, typecheck, build, packaging et intégrité des archives PASS ; une base modifiée après aperçu est refusée sans créer de job.
- Machine de test : backend alpha.46 déployé ; remplacement transactionnel isolé, backup préservé, version `2.0` persistée et nettoyage de la fixture validés.

## 0.10.0-alpha.45 — Version requise avant lancement et compléments Store (13 novembre 2026)
- Réutilise le résultat de compatibilité exact dans l’assistant visuel juste avant lancement : version installée, provenance, version requise, source de la contrainte, état et politique avertissement/blocage.
- Une contrainte bloquante incompatible ou inconnue reste fermée avant tout processus et affiche maintenant l’action corrective dans cette dernière étape controller-first.
- Projette le compteur borné d’updates/DLC séparés fourni par GameSourceHub sur chaque release Store, sans recopier les URL ni les assimiler à la base.
- Explique dans la fiche pourquoi ces compléments ne sont pas installés automatiquement : le contrat fournisseur courant exige encore identité/version de base, droits, intégrité et adaptateur d’émulateur certifié.
- Le contrat partagé à reprendre dans GameDeck reste documenté ; ROMDeck ne modifie pas la copie GameDeck indépendante depuis ce workspace.
- Gate finale : 238 tests, contrat RPC 56/56, compileall, typecheck, build, packaging et intégrité des archives PASS.
- Machine de test : alpha.45 chargée ; la fixture launcher bloquante affiche dans la modale pré-lancement version installée inconnue, version requise `999.0-test`, source, état inconnu et politique bloquer. Le lancement reste désactivé, B restaure le focus. Fixture et pad retirés, entrée distante désactivée.

## 0.10.0-alpha.44 — Profils Wii visuels (13 novembre 2026)
- Ajoute quatre choix explicites dans l’assistant avant lancement : Wiimote émulée, Wiimote + Nunchuk, Manette classique Wii et Manettes GameCube.
- La couche Dolphin est uniquement passée en arguments de session : sources Wiimote/ports GameCube, périphériques SDL, boutons, pointeur, extension et ordre joueur. Aucun `WiimoteNew.ini` utilisateur n’est modifié.
- Le mouvement réel, les capteurs et MotionPlus restent explicitement non automatisés ; ROMDeck ne prétend pas les remplacer avec une manette standard.
- Corrige le résumé solo qui masquait auparavant le type Wii ou Switch sélectionné derrière « Port principal ».
- Machine de test : Dolphin Flatpak 2609a accepte la couche CLI ; les quatre cartes sont visibles sans chevauchement à 1280×800 et parcourues au pad. Le choix Nunchuk affiche maintenant son résumé exact en solo. Fixture UI et profil Wii temporaire supprimés, entrée distante désactivée.
- Gate finale : 237 tests, contrat RPC 56/56, compileall, typecheck, build, packaging et intégrité des archives PASS.

## 0.10.0-alpha.43 — Diagnostic par jeu transmissible (13 novembre 2026)
- Ajoute depuis chaque fiche locale un export explicite du diagnostic du jeu, utilisable entièrement à la manette.
- Le rapport JSON attribue chaque blocage à ROMDeck, GameSourceHub, l’émulateur, l’utilisateur ou un launcher et inclut readiness, version exacte, manettes, Steam et le contrat DeckLink v2.
- Les chemins locaux, arguments, titres privés et textes contenant des chemins Unix/Windows sont omis ou masqués ; le fichier est créé en mode `0600` sous le runtime ROMDeck.
- L’interface confirme le nom du rapport et le nombre de points à transmettre sans afficher de donnée privée.
- Le contrat frontend/backend passe à 56 RPC.
- Gate finale : 235 tests, contrat RPC 56/56, compileall, typecheck, build, packaging et intégrité des archives PASS.
- Machine de test : export backend réel d’un jeu PS2 bloqué puis export depuis la fiche uniquement à la manette ; mode `0600`, projection DeckLink v2, confidentialité et retour visible validés. L’entrée distante a été désactivée après le contrôle.

## 0.10.0-alpha.42 — Reprise des installations système (13 novembre 2026)
- Étend la reprise persistante aux installations d’émulateur Flathub et aux BIOS/firmwares redistribuables certifiés.
- Ne persiste que le système ou l’identifiant de besoin GameSourceHub ; URL, chemin local, jeton, hash et destination sont recalculés par un nouveau préflight.
- Refuse les systèmes et identifiants hostiles, ainsi que toute tâche encore active, terminée ou déjà relancée.
- Une reprise réussie marque la tâche source `retried` sous verrou afin d’empêcher les doubles installations par appuis répétés.
- L’écran des opérations explique le traitement des imports locaux et nomme l’action de reprise selon Store, émulateur ou RetroBIOS.
- Un refus HTTP du préflight RetroBIOS devient un blocage structuré et lisible au lieu d’une exception réseau brute.
- Gate finale : 232 tests, contrat RPC 55/55, compileall, typecheck, build, packaging et intégrité des archives PASS.

## 0.10.0-alpha.41 — Reprise transactionnelle après coupure (13 novembre 2026)
- Journalise et synchronise sur disque la frontière de remplacement avant de déplacer l’ancienne version d’un jeu.
- Au redémarrage du backend, restaure l’original si la publication n’a pas eu lieu, ou confirme le remplacement terminé sans supprimer la sauvegarde.
- Refuse les journaux corrompus, liens et chemins hors racine ; l’Accueil expose les récupérations automatiques et les cas exigeant une intervention manuelle.
- Ajoute les régressions coupure entre backup/commit, redémarrage, commit déjà terminé et disque plein avant écriture de staging.
- Corrige l’ouverture directe de la route sans focus : Accueil reçoit maintenant le focus initial puis le D-pad navigue normalement.
- Gate finale : 227 tests, contrat RPC 55/55, compileall, typecheck, build, packaging et intégrité des archives PASS.

## 0.10.0-alpha.40 — Préflight Store attesté et consentement en deux temps (13 novembre 2026)
- Remplace l’installation directe depuis une release `candidate` par un aperçu visuel obligatoire : acquisition, redistribution, licence, disponibilité, contenu, taille, SHA-256, version et destination.
- Refuse avant création de tâche tout artefact dont les droits, la licence, la readiness réseau ou l’intégrité du payload ne sont pas attestés par le préflight GameSourceHub courant.
- La confirmation est liée à l’identité jeu/plateforme/source, la révision catalogue, l’URL, la taille, le hash et la destination ; toute dérive impose une nouvelle vérification.
- L’URL de téléchargement reste privée au backend. Le téléchargement exige ensuite la taille et le SHA-256 annoncés, ne remplace aucun fichier et conserve la reprise par nouveau préflight.
- GameSourceHub 0.1.256 a été sondé sur un jeu PSP commercial réel : le candidat est `syntax_only`, acquisition non vérifiée, redistribution inconnue, licence/hash/taille absents ; ROMDeck l’explique et le refuse sans télécharger.
- Le focus du bouton est restauré après le rerender asynchrone à partir d’une classe conservée par Decky ; le premier essai par `id`, remplacé par `ButtonItem`, a été rejeté après preuve runtime.
- Gate finale : 222 tests, contrat RPC 55/55, compileall, typecheck et build PASS. Machine de test : rendu 1280×800, médias, focus, dix bloqueurs et zéro tâche PSP vérifiés.

## 0.10.0-alpha.39 — Import utilisateur RetroBIOS guidé (13 novembre 2026)
- Ajoute un parcours manette pour sélectionner un dump BIOS/firmware utilisateur, vérifier taille et empreinte contre le manifeste GameSourceHub, prévisualiser la destination puis confirmer la copie.
- Les sources sont limitées à Downloads/Documents/Desktop, supports amovibles et dossiers ROM/BIOS configurés ; liens symboliques, fichiers hors racines, empreintes inconnues et collisions sont refusés.
- La copie est transactionnelle, annulable et sans écrasement. Readiness distingue maintenant un import certifié d’une empreinte reconnue mais non certifiée par le fournisseur.
- SQLite v10→v11 sauvegarde l’état avant d’ajouter la provenance de vérification des assets système.
- GameSourceHub 0.1.256 a été revalidé sur la machine de test : le catalogue système répond, mais l’installation automatique distante reste désactivée par le serveur.
- Gate finale : 220 tests, contrat RPC 54/54, compileall, typecheck, build et archives PASS. Machine de test : import positif certifié/readiness, refus du mauvais hash réel, migration v11 et nettoyage des fixtures vérifiés.

## 0.10.0-alpha.38 — Compatibilité exacte des versions de jeu (13 novembre 2026)
- Ajoute un registre versionné pour les contraintes déclarées par un launcher, mod, correctif ou mode en ligne : version installée, version exacte requise, origine, état et politique `block`/`warn`.
- Le préflight GameSourceHub enregistre la version uniquement lorsqu’elle est explicitement fournie ; un import local reste honnêtement `inconnu`.
- Readiness, lancement direct, création/réparation Steam et DeckLink partagent le même résultat : une contrainte bloquante incompatible ou inconnue ferme le lancement avant processus.
- La fiche manette affiche tous les détails de compatibilité, et le schéma v9→v10 est sauvegardé avant migration.
- GameDeck reste préservé ; le contrat à mutualiser et le besoin fournisseur GameSourceHub sont documentés.
- Gate finale : 215 tests, contrat RPC 52/52, compileall, typecheck, build, packaging et intégrité des archives PASS. Machine de test : migration v10/backup v9, blocage readiness/Steam et nettoyage de la contrainte de validation vérifiés.

## 0.10.0-alpha.37 — Identification guidée des manettes (13 novembre 2026)
- L’assistant avant lancement propose désormais « Identifier les manettes » : chaque joueur appuie sur A avec son propre pad, dans l’ordre P1…Pn.
- L’index actif réellement exposé par Steam Input est confronté aux contrôleurs connus puis affecté au joueur courant. Une manette déjà affectée est échangée automatiquement, sans doublon.
- Chaque joueur validé reçoit un état visuel distinct. Le texte d’état est annoncé via `aria-live` et B annule immédiatement la séquence sans fermer le reste de la configuration.
- Si Steam ne fournit plus l’identité active, ROMDeck n’invente aucune correspondance : le test s’arrête et les flèches d’affectation manuelle restent disponibles.
- Une modification manuelle du nombre, du type ou de l’ordre remet les validations à zéro afin de ne jamais conserver un résultat périmé.
- L’identification n’est proposée qu’aux adaptateurs capables d’appliquer l’ordre choisi. Mesen et les autres moteurs à ordre automatique restent explicitement signalés, sans fausse affectation P1/P2.
- Focus durci après ouverture rapide : plusieurs tentatives bornées et garde directionnelle empêchent une modale visible sans contrôle actif ou un déplacement derrière l’overlay.
- Machine de test/Dolphin : deux pads identifiés et réellement échangés (`P1→SDL 2`, `P2→SDL 1`), deux validations visuelles et annulation B confirmées à la manette ; Mesen vérifié en mode automatique honnête.
- Gate source : 208 tests, contrat RPC 49/49, compileall, typecheck et build.

## 0.10.0-alpha.36 — Assistant manettes cohérent jusqu’au lancement (13 novembre 2026)
- Le choix « Profil ROMDeck isolé » est désormais réellement appliqué avant chaque lancement, y compris avec un seul joueur et le type standard. L’interface ne peut plus annoncer un profil qu’elle n’a pas préparé.
- Le bouton de lancement attend maintenant le plan manettes complet ; une sélection très rapide d’un jeu ne peut plus ouvrir un overlay vide pendant le chargement asynchrone.
- L’assistant est présenté comme un parcours console lisible : joueurs/ports, type de contrôleur quand l’émulateur en propose, mode de configuration, puis vérification avant lancement.
- Le libellé final distingue explicitement « Enregistrer puis lancer » de « Lancer sans modifier ». En mode configuration existante et multijoueur, un avertissement rappelle que ROMDeck ne peut pas garantir les ports de l’émulateur.
- Régression frontend ajoutée pour le profil un joueur, le verrouillage pendant chargement et les deux modes de lancement.
- Machine de test : alpha.36 chargée, assistant NES/Mesen 1280×800 contrôlé sans chevauchement ; navigation des modes et retour B vers le bouton d’origine validés à la manette. Gate source : 206 tests, contrat RPC 49/49, compileall, typecheck et build.

## 0.10.0-alpha.35 — Détection EmuDeck portable et focus stable (13 novembre 2026)
- Lecture bornée et non exécutable de `~/.config/EmuDeck/settings.sh` pour reprendre les chemins officiels `emulationPath`, `romsPath`, `biosPath` et `toolsPath`, y compris sur stockage externe ou carte SD.
- Le parseur refuse substitutions de commande, variables inconnues, chemins relatifs, fichier démesuré, appartenance inattendue et lien sortant du répertoire EmuDeck ; aucun script utilisateur n’est sourcé.
- Les emplacements historiques `~/Emulation` et `~/Games/Emulation` restent des replis dédupliqués, sans masquer la configuration officielle.
- La page Paramètres affiche séparément chaque installation détectée et laisse choisir à la manette laquelle adopter ; elle indique la présence des ROMs, BIOS et outils avant toute écriture de réglages ROMDeck.
- Le rafraîchissement de la détection et l’adoption d’un emplacement restaurent le focus après les rerenders asynchrones.
- Détection Flatpak renforcée avec l’arbre de déploiement `app/<AppID>/current`, en plus des exports de commandes, pour les installations utilisateur et système typiques de SteamOS, Bazzite et CachyOS.
- Machine de test Ubuntu : backend alpha.35 chargé, six émulateurs Flatpak et trois moteurs natifs/AppDir retrouvés ; page Paramètres 1280×800 et rafraîchissement uniquement à la manette validés. Les trois distributions cibles restent à tester matériellement avant certification globale.
- Gate source : 205 tests, contrat RPC 49/49, compileall, typecheck et build.

## 0.10.0-alpha.34 — Profils Switch/Ryubing visuels et transactionnels (13 novembre 2026)
- Ajout du writer Ryubing 1.3.3/SDL2 : jusqu’à huit joueurs, ordre P1–P8 choisi avant lancement, Pro Controller ou paire de Joy-Con.
- Énumération des GUID SDL2 réellement présents, validation stricte du schéma `Config.json` v70, sauvegarde exacte, ownership exclusif, détection de dérive et rollback de la section manettes sans écraser les autres changements runtime de Ryubing.
- Préservation des réglages sans rapport et du profil Handheld ; refus explicite des versions Ryubing/SDL non certifiées.
- Parcours borné xemu corrigé pour ne plus matérialiser un arbre BIOS complet avant la limite de 4096 entrées.
- L’assistant visuel peut être ouvert et enregistrer un profil manettes même si le lancement reste bloqué par un firmware absent ; il affiche alors la raison exacte au lieu de masquer la configuration.
- Navigation 1280×800 corrigée : la barre de plateformes défile dans son propre panneau, la fenêtre pré-lancement piège le focus et les choix Pro Controller/Joy-Con restent accessibles sans atteindre un bouton caché derrière l’overlay.
- Machine de test : deux pads virtuels Steam/SDL, permutation, Pro Controller, paire de Joy-Con, normalisation Ryubing, rollback et retour de focus validés. Aucun gameplay Switch revendiqué sans `prod.keys` utilisateur autorisées.
- Gate source : 200 tests, contrat RPC 49/49, compilation Python, typecheck et build.

## 0.10.0-alpha.33 — Profil Xbox/xemu et migration Switch/Ryubing (12 novembre 2026)
- L’écran obligatoire avant lancement propose désormais une topologie Xbox explicite jusqu’à quatre joueurs pour xemu, dans l’ordre Steam/SDL réellement géré par l’émulateur.
- ROMDeck crée un `xemu.toml` isolé par jeu : plein écran, curseur masqué, mises à jour désactivées, auto-affectation SDL et chemins exacts vers MCPX, flash ROM et disque Xbox fournis par l’utilisateur. Aucun réglage xemu/EmuDeck global n’est modifié.
- Le profil est empreinté, idempotent, intégré à la commande officielle `-config_path`, inséré avant l’opérande `-dvd_path`, et archivé au rollback.
- La préparation refuse les fichiers système absents, les permutations non garanties et plus de quatre joueurs. Pour le Flatpak xemu, elle refuse aussi un disque QCOW2 hors de son répertoire inscriptible plutôt que de laisser démarrer une console en échec silencieux.
- Le paquet Switch proposé est maintenant le successeur maintenu Ryubing `io.github.ryubing.Ryujinx`. L’ancien ID Ryujinx reste détectable ; seuls un profil ROMDeck exact ou une fixture Switch possédée par `validation-tools` migrent lorsque Ryubing est installé. Un choix utilisateur reste intact.
- Le profil Ryubing utilise son option officielle `-f`. La validation machine de test de Ryubing 1.3.3 a montré que son interface bloque aussi un NRO sur l’absence de `prod.keys`; la readiness reflète désormais ce prérequis runtime au lieu d’annoncer à tort le homebrew prêt.
- La version exposée par le backend est resynchronisée avec le manifeste : le diagnostic et l’interface ne restent plus bloqués sur l’ancienne alpha.28.
- Aucun firmware, clé, BIOS ou jeu protégé n’est téléchargé par cette évolution.
- Gate source : 195 tests, contrat RPC 49/49, typecheck et build.

## 0.10.0-alpha.32 — Types de contrôleurs Atari 2600 avant lancement (12 novembre 2026)
- L’écran pré-lancement propose désormais la détection Stella ou un choix explicite entre joysticks Atari, paddles et contrôleurs Driving.
- Chaque choix expose sa capacité réelle et ajuste immédiatement le sélecteur de joueurs : deux joysticks/Driving ou quatre paddles.
- ROMDeck applique le type avec les options officielles Stella `-bc` dans une couche de lancement isolée par jeu ; aucun fichier global Stella/EmuDeck n’est modifié.
- Le manifeste contient type, joueurs et arguments, participe à l’idempotence, refuse les types ou nombres incompatibles et se retire par rollback.
- Le mode Détection Stella conserve la base de propriétés et l’analyse interne de l’émulateur, notamment pour les jeux dont le périphérique est déjà connu.
- Stella peut être détecté ou installé avec consentement depuis son paquet Flathub officiel allowlisté, puis reçoit automatiquement le profil de lancement direct vérifié.
- Un lien `Applications/stella` qui revient vers les outils de validation ROMDeck n’est plus présenté comme une installation durable. L’ancien profil possédé migre uniquement vers un vrai portable EmuDeck ou le Flatpak vérifié ; un profil personnalisé reste intact.
- La détection multi-manette agrège désormais correctement les vues Steam, CEF et navigateur : une source vide ne masque plus quatre contrôleurs réellement vus par Steam Input, et les noms/ports sont repris de `ControllerStore` quand il est disponible.
- La modale 1280×800 affiche les quatre types Atari sur une ligne sans chevauchement, reste scrollable et ramène le bouton de lancement dans le champ visible lorsque le focus descend à la manette.
- DeckLink 0.5.4 conserve maintenant le type et l’ordre préparés par ROMDeck et corrige le même défaut d’agrégation des compteurs ; le trajet réel machine de test expose quatre manettes, `paddles`, `[0,1,2,3]`, Stella et une readiness prête.
- Gate source : 189 tests, contrat RPC 49/49, typecheck et build.

## 0.10.0-alpha.31 — Choix visuel du type de contrôleur Wii (12 novembre 2026)
- L’écran obligatoire avant lancement affiche désormais les types de contrôleur réellement pris en charge par l’adaptateur et conserve le choix par jeu.
- Pour Wii, ROMDeck propose explicitement « Manettes GameCube » uniquement aux jeux qui acceptent officiellement cette topologie ; le choix standard est refusé afin de ne jamais présenter une fausse configuration Wiimote.
- Le profil Dolphin reste une couche de lancement isolée : il affecte jusqu’à quatre ports GameCube dans l’ordre Steam/SDL choisi et désactive les sources Wiimote pour cette session, sans modifier les profils Dolphin/EmuDeck globaux.
- Les Wiimotes, Nunchuk, manettes classiques, capteurs et mouvements restent volontairement non automatisés tant que leurs contrats d’entrée ne sont pas certifiés.
- La migration v8→v9 sauvegarde la base avant d’ajouter le type de contrôleur ; DeckLink reçoit cette valeur bornée avec l’ordre et le nombre de joueurs.
- Gate source : 183 tests, contrat RPC 49/49, typecheck et build.

## 0.10.0-alpha.30 — Affectation visuelle et persistante des manettes (12 novembre 2026)
- L’écran obligatoire avant lancement permet d’affecter chaque manette détectée à P1, P2, etc. uniquement à la manette, avec échange automatique quand un périphérique déjà utilisé est choisi.
- L’ordre Steam/SDL est conservé par jeu en SQLite puis réellement écrit dans les profils isolés RetroArch, RPCS3, PCSX2, Dolphin GameCube et DuckStation ; nombre de joueurs, topologie et ordre font partie de l’idempotence transactionnelle.
- MesenCE reste honnêtement en ordre automatique : son autoconfiguration ne fournit pas d’identité de périphérique stable, donc ROMDeck n’affiche pas une permutation qu’il ne pourrait garantir.
- La migration v7→v8 sauvegarde la base avant d’ajouter l’ordre des contrôleurs. Les profils historiques retrouvent l’ordre naturel sans être réécrits silencieusement.
- DeckLink reçoit l’aptitude de permutation et l’ordre préparé sous forme bornée, sans nom de périphérique ni chemin privé.
- Les cartes d’affectation gardent des contrôles de 42 px, un libellé tronqué et une grille responsive pour éviter tout chevauchement à 720p.
- Machine de test : permutation `[1,0]` à la manette, lancement Dolphin via Steam, persistance après réouverture et projection DeckLink vérifiés ; aucun pad ni processus laissé actif.

## 0.10.0-alpha.29 — Profil multimanette DuckStation isolé (12 novembre 2026)
- DuckStation prépare deux à huit DualShock SDL dans un `XDG_CONFIG_HOME` propre au jeu, sans modifier les réglages globaux, EmuDeck, les cartes mémoire ni les sauvegardes.
- La topologie respecte l'ordre interne officiel des ports PlayStation : deux ports directs, Multitap sur le port 1 jusqu'à cinq joueurs, puis deux Multitap jusqu'à huit joueurs.
- Les dossiers de données persistantes restent partagés avec DuckStation et le BIOS utilise le premier dossier configuré par ROMDeck ; seul le fichier de réglages isolé est possédé, empreinté et archivé au rollback.
- Les exécutables PS1 `.exe` utilisent désormais explicitement l'opérande officiel `-exe`, tandis que les images disque conservent le lancement positionnel.
- Un ancien choix DuckStation possédé par `validation-tools` migre vers l'AppDir officiel installé ; le chemin `AppRun` est conservé pour garder l'identité de l'émulateur et éviter FUSE, sans remplacer un profil personnalisé.
- L'écran « Configurer les joueurs » décrit la topologie PlayStation avant le lancement et autorise la préparation certifiée DuckStation.
- Les scripts de validation utilisent explicitement `python3`; gate portée à 178 tests, contrat RPC 49/49, typecheck et build.

## 0.10.0-alpha.28 — Profil multimanette Dolphin GameCube isolé (12 novembre 2026)
- Dolphin prépare deux à quatre ports GameCube via sa couche officielle `--config`, sans modifier `Dolphin.ini`, `GCPadNew.ini`, EmuDeck, le NAND ni les sauvegardes.
- Les mappings reprennent le profil `SDL Gamepad.ini` livré par Dolphin et affectent les Steam/Xbox Virtual Gamepads dans l'ordre SDL observé.
- Le manifeste de commande possédé par ROMDeck est empreinté, refuse les dérives et peut être retiré par rollback ; la ligne de commande conserve correctement l'opérande `-e ROM`.
- Le lancement principal crée si nécessaire un raccourci géré puis passe par Steam : le jeu possède le focus Gamescope/Steam Input et les manettes ne pilotent plus la bibliothèque derrière l'émulateur.
- Les anciens binaires Dolphin de `validation-tools` migrent uniquement vers le Flatpak officiel installé ; les profils utilisateur ordinaires ne sont pas remplacés.
- Le profil désactive la télémétrie Dolphin pour la session et évite son dialogue de premier démarrage sans inscrire l'utilisateur, avec le préfixe CLI officiel `Dolphin.*`.
- Wii reste explicitement non automatisé : les Wiimotes, extensions et capteurs nécessitent un writer séparé.
- Gate complète portée à 173 tests et contrat RPC 49/49.

## 0.10.0-alpha.27 — Écran de préparation des manettes avant lancement (12 novembre 2026)
- « Jouer » ouvre désormais une étape visuelle obligatoire : nombre de joueurs, manettes détectées, ports et topologie proposée sont lisibles avant le démarrage de l'émulateur.
- Le joueur choisit explicitement entre un profil ROMDeck isolé et la configuration existante ; les écritures non certifiées restent désactivées et renvoient vers le panneau de l'émulateur.
- La préparation transactionnelle est appliquée juste avant le lancement pour les adaptateurs certifiés et conserve leurs garanties de sauvegarde, empreinte, refus de dérive et rollback.
- Retour/B ou Échap ferme l'écran et restitue le focus au bouton de lancement ; toutes les actions restent accessibles à la manette.
- DeckLink reçoit et conserve les codes bornés de firmware manquant sans fuite de chemin ni détail sensible ; suite portée à 167 tests.

## 0.10.0-alpha.26 — Firmware obligatoire bloquant avant lancement (12 novembre 2026)
- L'absence de firmware utilisateur requis bloque désormais PS1, PS2, PS3, Switch retail, Xbox et les familles Atari qui dépendent d'une ROM système.
- ROMDeck n'ouvre plus PCSX2 vers un écran noir quand aucun BIOS PS2 n'est présent ; le diagnostic reste attribué au contrat GameSourceHub et guide vers un dump autorisé.
- Un firmware présent mais non certifié reste distingué d'un firmware absent : il est lançable mais non déclaré vérifié tant que le manifeste hash/région/adaptateur manque.
- Les homebrews Switch `.nro` conservent leur exception explicite sans clés protégées.

## 0.10.0-alpha.25 — Profil multimanette PCSX2 isolé par jeu (12 novembre 2026)
- PCSX2 peut préparer deux à huit manettes SDL avec une topologie DualShock 2 et multitap conforme à l'ordre logique de ses ports.
- Le profil est un `-gamecfg` propre au jeu : ni `PCSX2.ini`, ni les profils EmuDeck, ni une configuration globale utilisateur ne sont modifiés.
- Les deux multitaps ne sont activés qu'à partir de trois puis six joueurs ; les ports inutilisés sont explicitement déconnectés et le rollback archive uniquement le fichier possédé par ROMDeck.
- Le format et les noms de bindings ont été vérifiés dans les sources officielles PCSX2 ; l'ancien `--cfgpath` absent des versions Qt modernes n'est pas utilisé.
- Suite portée à 165 tests.

## 0.10.0-alpha.24 — Profil multimanette RPCS3 et prérequis runtime (12 novembre 2026)
- RPCS3 peut préparer un profil SDL propre au jeu pour deux à sept Steam Virtual Gamepads, injecté par `--input-config` sans modifier le profil global.
- Le profil est versionné, empreinté, refusé en cas de dérive et archivé au rollback comme les autres fichiers possédés par ROMDeck.
- La readiness vérifie désormais dans le sandbox du Flatpak RPCS3 la police DejaVu requise et bloque avec `rpcs3_flatpak_font_missing` au lieu de laisser l'émulateur quitter silencieusement.
- Un jeu local sans identité catalogue ne produit plus un faux défaut GameSourceHub pour son nombre de joueurs ; ce diagnostic est correctement attribué au fichier utilisateur.
- Suite portée à 163 tests.

## 0.10.0-alpha.23 — Continuité Store vers bibliothèque (12 novembre 2026)
- Après confirmation d'une version, l'interface ouvre directement le suivi des téléchargements ; une tâche terminée ouvre la fiche locale exacte par son identifiant borné.
- Les jeux installés depuis GameSourceHub reprennent dans la bibliothèque le titre officiel et la jaquette same-origin déjà validée, tout en conservant le nom de fichier brut séparément.
- Les imports sans identité catalogue gardent leur titre local et un visuel de remplacement honnête ; aucune correspondance approximative n'est inventée.
- Suite portée à 160 tests.

## 0.10.0-alpha.22 — Reprise persistante et revalidée du Store (12 novembre 2026)
- Les tâches GameSourceHub mémorisent uniquement version de contrat, release, système et identité du jeu ; aucune URL, jeton, checksum ou chemin privé n’est persisté pour la reprise.
- Après interruption, annulation ou échec, l’UI propose « Reprendre après nouveau préflight » uniquement si cette identité bornée est valide.
- La reprise rappelle le préflight GameSourceHub avant de réutiliser le staging contrôlé ; une tâche active ou terminée ne peut pas être dupliquée par ce chemin.
- Migration SQLite v6→v7 sauvegardée ; les nouveaux champs internes sont retirés de `health`, diagnostics et RPC de liste.
- Contrat porté à 49 RPC et suite à 159 tests.

## 0.10.0-alpha.21 — Réparation contextuelle des prérequis (12 novembre 2026)
- Une fiche locale bloquée par un émulateur, BIOS, firmware ou profil manquant affiche une action directe « Réparer les prérequis ».
- L’action ouvre le bon système, réinitialise les aperçus devenus hors contexte et transfère le focus manette vers les outils de détection/installation.
- Le diagnostic structuré et son responsable restent visibles avant l’action ; ROMDeck ne masque ni ne contourne un contenu protégé manquant.
- Suite portée à 154 tests.

## 0.10.0-alpha.20 — Progression lisible et grilles réellement spatiales (12 novembre 2026)
- Les copies et téléchargements affichent désormais octets lisibles, débit moyen et ETA ; une reprise ne compte que les nouveaux octets dans le débit.
- Les tâches indiquent l’âge de leur dernière mise à jour afin de distinguer une opération active d’une progression figée.
- La navigation D-pad dans les grilles est géométrique : Haut/Bas conservent la colonne et Gauche/Droite la ligne, y compris vers les cartes hors écran.
- Corrige le cas réel de la grille des 39 systèmes où Bas suivait l’ordre DOM et exigeait 22 pressions pour atteindre PSP.
- Suite portée à 153 tests.

## 0.10.0-alpha.19 — Installation d’émulateur consentie et vérifiée (12 novembre 2026)
- Ajoute un parcours manette aperçu → confirmation → tâche pour installer un émulateur Flatpak depuis Flathub, puis vérifier le paquet et configurer automatiquement son profil ROMDeck.
- Les couples système/adaptateur/AppID sont exclusivement issus des tables internes allowlistées ; aucune commande, URL ou AppID de GameSourceHub n’est exécuté.
- Refuse d’installer un second moteur lorsqu’un émulateur compatible est déjà détecté, refuse les aperçus expirés ou réutilisés et revalide l’état local au moment de la confirmation.
- Le résultat borné de la tâche permet de revenir directement à la configuration du système, sans exposer de chemin local.
- Ajoute sept régressions d’installation et une régression frontend ; contrat porté à 48 RPC et suite à 149 tests.

## 0.10.0-alpha.18 — Audit géométrique complet et focus Steam (12 novembre 2026)
- Les six sections, la fiche Store et le panneau système NES ont été parcourus sur la machine de test uniquement à la manette.
- Les contrôles visibles ont été mesurés : aucune intersection, aucune cible inférieure à 40×36 px et aucun dépassement non volontaire.
- Le contrôle de restauration du focus lit désormais `activeElement` dans le document Steam qui porte la carte, et non dans le contexte Decky séparé.
- Le ruban de plateformes reste horizontalement défilable à la manette ; ses éléments hors viewport ne sont pas traités comme une collision.

## 0.10.0-alpha.17 — Jaquettes visibles et cartes sans chevauchement (12 novembre 2026)
- Les jaquettes GameSourceHub disponibles sont affichées entièrement, sans recadrage, et les huit premières sont chargées immédiatement pour la navigation console.
- Une fiche sans média amont reçoit un visuel de remplacement honnête avec plateforme, titre et mention « Jaquette indisponible » au lieu d'un rectangle `ROM` vide.
- Les boutons des cartes occupent une zone basse dédiée ; largeur, retour à la ligne et contraintes flex empêchent titres et actions de se superposer.
- La fiche jeu conserve la même zone média stable, avec la vraie jaquette ou le même fallback explicite.

## 0.10.0-alpha.16 — Vrais titres et parcours Store console (12 novembre 2026)
- Les titres officiels normalisés fournis par GameSourceHub deviennent prioritaires ; les titres DAT bruts restent conservés mais leurs suffixes techniques reconnus ne polluent plus les cartes.
- Les suffixes ambigus ou titres légitimes comme `Mortal Kombat (2011)` ne sont pas réécrits.
- Ouvrir une fiche remplace la grille et place le focus sur « Retour aux résultats » ; fermer la fiche restaure la carte exacte.
- Les cartes ont une géométrie stable, une jaquette avec fallback, un titre limité à deux lignes et le vrai libellé de plateforme.
- Les releases affichent maintenant « Jeu de base », une révision réelle quand elle existe et une source lisible ; le titre de fichier DAT n'est plus utilisé comme numéro de version.
- Les pannes du statut, des pages, facettes et fiches GameSourceHub restent dans l'interface et n'ouvrent plus d'exception Python Decky.

## 0.10.0-alpha.15 — Accès RetroBIOS direct à la manette (12 novembre 2026)
- La sélection d'une console transfère désormais le focus Steam vers le premier contrôle de son panneau de configuration et fait défiler ce panneau à l'écran.
- Le joueur atteint ainsi les actions BIOS, firmware et utilitaires sans parcourir les dizaines de cartes de consoles restantes.
- Le comportement est couvert par le contrat frontend et a été découvert lors du parcours réel avec une manette Xbox virtuelle sur la machine de test.
- Une panne HTTP temporaire de GameSourceHub produit désormais un message borné dans ROMDeck au lieu d'une fenêtre technique « Python Exception ».

## 0.10.0-alpha.14 — RetroBIOS vérifié et placement automatique (12 novembre 2026)
- Le contrat `gamesourcehub-rom-system-download-v1` est consommé via un preview sans téléchargement puis une confirmation explicite à la manette.
- L'automatisation exige simultanément : octets fournis, installation et readiness autorisées, redistribution établie, acquisition directe, artefact unique, taille exacte, SHA-256 certifié, compatibilité émulateur vérifiée et politique HTTPS sans credentials.
- Les fichiers simples redistribuables sont téléchargés avec reprise sûre puis publiés atomiquement sous le premier dossier BIOS configuré, selon `expectedPathBase=emulator_system_directory` et le chemin logique du manifeste.
- Les archives, importeurs de firmware propres à un émulateur, hashes non certifiés, chemins ambigus, BIOS protégés et collisions sont refusés sans modifier l'existant.
- Le schéma SQLite v6 mémorise l'identité, l'émulateur, le chemin et l'empreinte du composant installé. Une disparition ou dérive de hash bloque ensuite la readiness.
- La configuration rapide EmuDeck enregistre aussi son dossier `bios`; un champ manette permet de configurer explicitement les racines BIOS hors EmuDeck.
- Le chemin positif est couvert avec une fixture libre vérifiée ; le serveur réel GameSourceHub 0.1.251 reste correctement bloqué car il annonce `supportsSystemAssetInstall=false`, `providesBinaryFiles=false` et `supportsReadinessCertification=false`.

## 0.10.0-alpha.13 — Cycle de vie GameSourceHub et désinstallation sûre (12 novembre 2026)
- Les nouveaux téléchargements Store installés par ROMDeck sont marqués comme fichiers gérés ; les imports, installations historiques et chemins externes restent protégés par défaut.
- La migration SQLite v4→v5 sauvegarde la base puis ajoute cette propriété d'appartenance sans adopter rétroactivement les fichiers existants.
- La désinstallation fonctionne en deux confirmations à la manette, refuse un preview périmé, les chemins hors racine, les fichiers non réguliers et tout contenu non géré.
- Un raccourci Steam `managed` est retiré et confirmé avant le fichier ; un raccourci lié/externe bloque la suppression. Saves, BIOS, firmwares, clés, sources et autres versions restent intacts.
- Le fichier passe par un staging privé `.romdeck/uninstalled` avant commit de la base, avec compensation en cas d'échec ; aucun effacement n'est déclenché par un scan ou une disparition du catalogue.
- Cycle machine de test complet avec la release GameSourceHub NES 240p Test Suite v0.05 : téléchargement, installation, ajout Steam, lancement Mesen, rendu et navigation manette, contrat DeckLink, retrait Steam puis désinstallation.
- Les lacunes fournisseur constatées (démos non installables, licence/joueurs, intégrité/réutilisation, révisions et manifeste RetroBIOS) sont consignées pour le catalogue GameSourceHub.

## 0.10.0-alpha.12 — Validation d’un jeu commercial officiel (12 novembre 2026)
- Goodboy Galaxy Chapter Zero 1.0.7, démo officielle du jeu commercial GBA, est importé depuis la page du développeur avec empreinte SHA-256 contrôlée.
- Les binaires Ubuntu `mgba` et `mgba-qt` sont reconnus depuis `/usr/games`; le frontend SDL reçoit le profil plein écran `-f`.
- ROMDeck fournit à mGBA SDL une configuration XDG isolée avec les boutons Xbox A/B/Start/Select/L/R. Le profil mGBA global de l'utilisateur reste intact.
- Le préflight devient dépendant de l’adaptateur : MesenCE/GBA bloque explicitement sans `gba_bios.bin` de 16 384 octets, tandis que mGBA conserve le profil sans BIOS externe.
- Le raccourci Steam géré a été créé et lancé sur la machine de test. Une séquence uniquement manette a passé l'intro et atteint le gameplay rendu dans Gamescope.
- DeckLink 0.5.2 a reçu en direct le contrat v2 complet pour cette session GBA et a publié une présence LAN expurgée correcte.
- Le Store GameSourceHub a été audité sans télécharger ses titres commerciaux : les candidats de deux sites du catalogue restent non certifiables sans licence, droit de redistribution, taille et checksum.

## 0.10.0-alpha.11 — Matrice multi-consoles et lanceur stable (12 novembre 2026)
- MesenCE est détecté et auto-configuré pour NES, SNES, Game Boy/Color, GBA, Master System, Game Gear et PC Engine avec le même profil direct borné.
- Les capacités manettes sont désormais propres à chaque console : Four Score NES (4), Super Multitap SNES (5), deux ports Master System, TurboTap PC Engine (5), et limite mono-joueur explicite pour les consoles portables à link.
- Les écritures SNES, Master System et PC Engine sont transactionnelles, sauvegardées et restaurables avec les mêmes protections d’empreinte et de dérive que la NES.
- Le registre couvre maintenant Xbox/Xbox 360 et les familles Atari 2600/5200/7800/Lynx/Jaguar/ST/8-bit, avec capacités manettes et prérequis firmware conservateurs.
- Les homebrews `.dol`/`.elf`, PS-EXE, PS2 ELF, PS3 SELF/ELF et Switch NRO sont reconnus. Un NRO libre est explicitement prêt sans clés protégées ; les contenus commerciaux restent soumis aux contrats firmware.
- Le lancement direct sort du scope Decky via un service systemd utilisateur transitoire et ne projette qu’un ensemble borné de variables de session. Une stabilisation refuse désormais un PID qui quitte immédiatement.
- MesenCE reçoit `--donotsavesettings` afin de préserver les profils transactionnels ; seuls les anciens profils exactement générés par ROMDeck sont migrés.
- Machine de test : lancements exacts confirmés pour GB, GBA, SNES, Atari 2600, PS1, PS2 et Switch. GameCube expose correctement l’échec de dépendances du Dolphin portable ; PS3 et Xbox détaillent leurs prérequis manquants.
- Tous les contenus de validation sont libres ou officiellement redistribués ; aucun jeu commercial, BIOS, firmware ou clé n’est inclus.

## 0.10.0-alpha.10 — Profils multimanette transactionnels (12 novembre 2026)
- MesenCE/NES dispose d'un adaptateur vérifié pour deux joueurs et le Four Score jusqu'à quatre joueurs. ROMDeck sauvegarde le `settings.json`, ne modifie que la topologie d'entrée attendue et peut restaurer exactement les octets précédents.
- RetroArch reçoit un `--appendconfig` propre au jeu avec indices RetroPad bornés ; le `retroarch.cfg` utilisateur reste immuable et un core `.so` explicite est obligatoire.
- La migration SQLite v3→v4 crée l'état des profils manettes après sauvegarde de la base. Une empreinte protège chaque configuration : toute dérive bloque lancement et rollback automatique au lieu d'écraser une modification externe.
- La fiche propose Préparer/Restaurer à la manette. Les autres émulateurs restent explicitement non supportés tant que leur format/version et leurs identités SDL ne sont pas vérifiés.
- DeckLink reçoit l'état, le nombre de joueurs et la version d'adaptateur du profil, sans chemin local.
- Sur machine de test, deux contrôleurs Xbox virtuels ont été reconnus par Steam aux slots 0/1. Le cycle MesenCE appliquer → contrôle ROMDeck/DeckLink → restaurer a rendu exactement le SHA-256 initial du fichier.

## 0.10.0-alpha.9 — Métadonnées IGDB amont et limite joueurs par jeu (12 novembre 2026)
- Les fiches ROM consomment désormais la projection bornée fournie par GameSourceHub : identité IGDB, description, crédits, date, genres, modes, captures proxifiées et détails multijoueur. ROMDeck ne contacte jamais IGDB et ne stocke aucun secret Twitch.
- Les captures restent obligatoirement sous `/api/media/` sur l’origine GameSourceHub ; les URL tierces ou signées reçues directement sont refusées.
- La fiche consultée est mise en cache dans SQLite. Le préflight manettes fonctionne ainsi hors ligne et ne pollue pas GameSourceHub pendant le jeu.
- Le nombre de joueurs locaux est dérivé de `max_local_players`, `offlinemax` et `offlinecoopmax`. Le diagnostic `game_player_count_missing` disparaît lorsqu’une valeur existe et un dépassement jeu/émulateur est signalé séparément.
- Le contrat GameSourceHub `gamesourcehub-rom-system-assets-v1` est consommé en lecture seule : adaptateur, acquisition, redistribution, chemin logique et hashes déclarés sont affichés sans rendre un candidat installable.
- DeckLink reçoit les limites émulateur, jeu et effective comme extensions bornées du contrat v2.

## 0.10.0-alpha.8 — Diagnostics, multi-manettes, BIOS GSH et mises à jour (12 novembre 2026)
- Les erreurs de préparation portent désormais un code, un responsable et une action ; les lacunes de contrat BIOS et du nombre de joueurs locaux sont explicitement attribuées à GameSourceHub.
- Tous les adaptateurs d’émulateur connus déclarent une capacité multi-manettes conservatrice. À partir de deux contrôleurs, ROMDeck montre la préparation requise avant lancement sans prétendre modifier silencieusement la configuration globale de l’émulateur.
- Le contrat DeckLink v2 transmet l’état de préparation et le plan manettes bornés, sans chemins, tout en acceptant le contrat v1 pendant les mises à jour décalées.
- Le catalogue système `bios|firmware|utility` de GameSourceHub est consultable séparément depuis Systèmes. Aucun contenu système n’est rendu installable sans contrat hash/licence/compatibilité.
- Mise à jour manuelle du plugin depuis son dépôt : asset Decky exact, checksum SHA-256 obligatoire, archive hostile/bornes contrôlées, remplacement atomique et rollback de la version précédente.

## 0.10.0-alpha.7 — Navigation manette et runtime Mesen robuste (12 novembre 2026)
- Navigation Steam Input réelle capturée au niveau document : transfert explicite barre latérale → contenu, repli géométrique borné et récupération du focus après un rerender asynchrone.
- Les actions désactivées ne restent plus dans l'arbre de focus Steam ; le parcours manette machine de test atteint la fiche, répare le raccourci puis lance le jeu sans clavier ni souris.
- Détection des AppImages extraites `*.AppDir/AppRun`, avec préférence sur l'AppImage dépendante de FUSE et identification correcte de l'adaptateur après résolution du lien symbolique.
- Le lanceur ROMDeck et le lancement direct injectent le runtime .NET local pour un binaire situé sous un AppDir, y compris lorsque `AppRun` a été résolu vers `usr/bin/Mesen`.
- Mesen reçoit le profil officiel `ROM puis --fullscreen`. Son assistant initial a été validé sur la machine de test ; le binaire stable charge la ROM et reçoit deux manettes.
- Chaîne réelle contrôlée : ROMDeck → réparation Steam confirmée → lancement AppID → Mesen → ROM ; DeckLink v1 annonce NES/Mesen et l'identité SHA-256, sans chemin local et sans faux support netplay.
- Limite machine de test/NVIDIA : le flux de capture Gamescope/PipeWire reste noir pour la surface OpenGL Mesen, bien que la fenêtre X11 interne et le chargement ROM soient confirmés. La sortie physique n'est pas déclarée certifiée par cette capture.

## 0.10.0-alpha.6 — Validation source réelle et lancement Steam (12 novembre 2026)
- Validation réelle sur la machine de test d'une source Gitea exposée par GameSourceHub : recherche, préflight, téléchargement HTTP repris/vérifié et import du logiciel libre `240p Test Suite` pour NES.
- Détection EmuDeck étendue aux exécutables Linux officiels portant un nom exact dans `~/Applications`, en plus des AppImages et Flatpaks ; le binaire officiel MesenCE 2.2.1 est détecté et configuré sans inventer d'adaptateur.
- Confirmation des raccourcis Steam rendue tolérante au délai de propagation du client Steam avant validation/commit ; le raccourci réel a lancé le lanceur ROMDeck puis Mesen avec la ROM attendue.
- Contrat DeckLink vérifié pendant l'exécution : AppID actif, plateforme, émulateur, identité de contenu et refus fermé du netplay non pris en charge.
- Les filtres de plateforme restent sur une rangée horizontale bornée et les groupes principaux exposent explicitement leur direction au navigateur Steam.
- Limite observée sur cette VM de laboratoire : le processus Mesen et la fenêtre plein écran démarrent, mais la capture gamescope reste noire ; la sortie vidéo n'est donc pas certifiée. Le passage D-pad latéral barre→contenu reste aussi à durcir.

## 0.10.0-alpha.5 — Bridge Steam/media et EmuDeck (12 novembre 2026)
- Une tâche d'import terminée expose uniquement l'identité ROM sûre et permet d'ouvrir directement la fiche installée depuis Téléchargements, sans nouvelle recherche au clavier.
- Les RPC utilisent un pool possédé et fermé par ROMDeck, afin d'éviter un processus résiduel et le `SIGKILL` de Decky après activité backend.
- Le jeu installé conserve son identité canonique GameSourceHub ; le préflight est refusé si la release ne correspond pas exactement au jeu sélectionné.
- Les médias explicites GameSourceHub (y compris ceux dont le fournisseur annoncé est IGDB) sont projetés par rôle, téléchargés uniquement depuis `/api/media/`, bornés, mis en cache dans l'espace ROMDeck et appliqués seulement aux raccourcis Steam `managed`.
- Les raccourcis liés externes conservent leurs artworks. Les raccourcis ROMDeck se lancent par leur GameID Steam non-Steam, afin de conserver Steam Input et le parcours manette.
- Détection automatique étendue aux binaires natifs, AppImages EmuDeck et Flatpaks installés avec AppID explicite. Aucun core RetroArch, émulateur ou firmware n'est inventé ou installé silencieusement.
- Migration SQLite v2→v3 sauvegardée : ajout de l'identité catalogue à la ROM installée, sans modifier les raccourcis ou fichiers existants.

## 0.10.0-alpha.4 — Lanceur ROMDeck et contrat DeckLink (12 novembre 2026)
- Les raccourcis Steam gérés passent par un lanceur ROMDeck commun, sans shell, afin de conserver les profils à jour et d'être identifiables par DeckLink.
- Contrat DeckLink v1 côté fournisseur : activité confirmée par AppID/processus, métadonnées émulateur bornées sans chemin local et refus fermé des transports netplay non encore vérifiés.
- Détection/configuration automatique des profils de lancement directs connus après import Store, sans remplacer un choix utilisateur et sans inventer de core RetroArch.

## 0.10.0-alpha.3 — Readiness et premier bridge Steam (12 novembre 2026)
- Préparation au lancement structurée par contrôles ROM, émulateur, profil et BIOS/firmware.
- Distinction explicite entre `launchable` (lancement techniquement possible) et `ready` (prérequis vérifiés) : un BIOS indicatif ou un core RetroArch non déclaré n'est plus présenté comme certifié.
- La fiche locale affiche chaque contrôle et permet encore un lancement explicitement configuré lorsque les limites non vérifiées sont signalées sans blocage.
- Six régressions ciblées ajoutées ; aucun téléchargement ou installation automatique de BIOS/firmware.
- Premier bridge Steam sûr via les méthodes réellement observées `SteamClient.Apps` : preview backend, détection exacte d'un raccourci externe, lien explicite sans modification, création/réparation confirmée par Steam et rollback limité au raccourci nouvellement créé.
- Persistance séparée `managed`/`linked`, empreinte de payload contre les previews périmées et action « Oublier » non destructive. Migration SQLite v1→v2 sauvegardée et transactionnelle.
- Aucune écriture directe de `shortcuts.vdf`, aucune suppression de raccourci externe, aucun redémarrage Steam forcé.
- Version runtime synchronisée avec le paquet, refus Steam structuré pour une ROM inconnue et déchargement Decky sans thread d'exécuteur résiduel.

## 0.10.0-alpha.2 — Store ROM GameSourceHub et téléchargement renforcé (12 novembre 2026)
- Navigation ROM Discovery paginée sans import du catalogue complet : bootstrap, facettes, recherche, fiches, versions et médias de même origine, avec cache ETag et repli hors ligne.
- Préflight ROM Store séparé du téléchargement ; seuls les jeux, plateformes et artefacts HTTPS directs uniques compatibles sont acceptés. Les contenus système, multipart et résolutions interactives restent refusés.
- Parcours UI Découvrir → fiche → version → tâche de téléchargement/import, contrat RPC porté à 26 méthodes.
- Téléchargements sérialisés par destination, reprise HTTP strictement validée (`Content-Range`, taille et ETag), staging atomique et refus d'écraser une destination apparue pendant le transfert.
- Backend déplacé sous `py_modules/`, format réellement déployé par Decky Loader ; une connexion SQLite ouverte pendant le refus d'une migration incompatible est désormais refermée immédiatement.
- 43 tests backend, contrat RPC, typecheck, build et contrôles d'archives exécutés pour cette préversion. Aucun contenu ROM/BIOS n'est inclus ni distribué.
- Limites : pas encore de bridge Steam, installation automatique BIOS/émulateur, multipart, resolver, reprise persistante des jobs ou certification manette/CachyOS.

## En développement — incrément P0 (8 novembre 2026)
- Premier build Decky réel : prise en charge du CSS, lockfile npm et workflow CI ; vérification des ZIP et checksums.
- Imports sérialisés, staging symlinké refusé, checksum des fichiers déjà en place, publication sans écrasement et restauration sur erreur de remplacement.
- Téléchargements refusés si la plateforme ne correspond pas au jeu de la release.
- Corrections des annulations tardives et de la libération des événements de tâches.
- Diagnostic expurgé des chemins/URLs/titres et des erreurs/résultats de tâches.
- Fiches protégées contre les réponses tardives ; polling sans chevauchement ; contrat de 21 RPC testé dans les deux sens.
- Comparaison avec les sources locales GameDeck 2.2.0-rc445 dans les notes de test. Aucun code historique 0.9 fusionné, schéma DB inchangé, aucune publication ni certification matérielle.

## 0.10.0-alpha.1 — reconstruction (8 novembre 2026)
- Réimplémentation alpha de ROMDeck (backend bibliothèque, JSON catalogue distant, interface Decky élémentaire, scans, import, téléchargement HTTPS, tests).
- Documentation de développement ajoutée : vision store, état vérifié du code, intégrations, sécurité, validation et priorités.
- Le dépôt historique 0.9.0 n'est **pas** inclus dans ce code : documents historiques conservés séparément dans `docs/reference/`.
- Aucune prétention d'intégration Steam auto, BIOS protégé auto, EmuDeck auto-install ni validation console : ces objectifs restent à implémenter.

> Ajouter ici chaque lot réel avec tests exécutés, modifications de schéma et limitations.
