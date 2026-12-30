# Installer ROMDeck

**Français** · [English](INSTALLATION.en.md)

Ce guide couvre une installation de release, un build source et un déploiement développeur. ROMDeck cible Decky Loader sous SteamOS ou une distribution Linux compatible.

## Avant de commencer

- Installez Decky Loader et vérifiez qu’un autre plugin s’ouvre correctement.
- Gardez au moins 2 Gio libres pour le plugin et ses caches, davantage pour les jeux et firmwares.
- Sauvegardez le répertoire de données ROMDeck avant toute mise à niveau alpha.
- N’exécutez ni Decky ni ROMDeck avec `sudo`.

## Installer une release

1. Téléchargez, depuis la [page des versions](https://github.com/GaetRekt/ROMDeck/releases), l’archive `ROMDeck-<version>-decky.zip` et son fichier `.sha256`.
2. Vérifiez l’archive :

   ```bash
   sha256sum -c ROMDeck-<version>-decky.zip.sha256
   ```

3. Le plus simple : Decky Loader › Paramètres › Développeur › installer un plugin depuis un fichier ZIP. Sinon, décompressez l’archive (le premier niveau contient le dossier `ROMDeck`, avec `plugin.json`, `main.py`, `dist/` et `py_modules/`) et copiez `ROMDeck` dans `~/homebrew/plugins/ROMDeck`, puis redémarrez Decky Loader.
4. Ouvrez **Accès rapide → Decky → ROMDeck → Ouvrir ROMDeck**.

Une fois installé, ROMDeck vérifie lui-même les nouvelles versions (Paramètres › Mise à jour de ROMDeck) et confie l’installation à Decky Loader, qui contrôle l’empreinte de l’archive.

## Premier démarrage

1. Dans **Paramètres › Dossiers**, ajoutez les dossiers qui contiennent vos jeux avec « Ajouter un dossier de ROMs », ou choisissez un stockage détecté (EmuDeck, RetroDECK, ES-DE). ROMDeck ne déplace rien pendant une analyse.
2. Choisissez un dossier d’installation distinct si vous utilisez le catalogue.
3. Dans **Paramètres › Analyse**, lancez l’analyse de chaque dossier et attendez la fin de la tâche.
4. Dans **Systèmes**, vérifiez l’émulateur choisi pour chaque console et lancez son diagnostic.
5. Configurez GameSourceHub seulement si vous en avez une instance : utilisez son URL de catalogue ROMDeck et les domaines HTTPS exacts qu’elle annonce.
6. Prévisualisez toujours un BIOS, firmware ou fichier de clés avant de confirmer l’installation.

Les jeux PC natifs sont volontairement absents de Découvrir. Les ordinateurs historiques émulés restent considérés comme des systèmes console.

## Compiler les sources

Prérequis :

- Python 3.10 ou supérieur ;
- Node.js 20 ou supérieur ;
- npm 10 ou supérieur ;
- Git et `sha256sum` pour le workflow complet.

```bash
git clone https://github.com/GaetRekt/ROMDeck.git
cd ROMDeck
npm ci --ignore-scripts
npm run check
python3 scripts/package.py
python3 scripts/check_artifacts.py
```

`npm run check` exécute le typecheck TypeScript, tous les tests backend, la validation du contrat RPC et le build frontend. Ne publiez pas une archive si une étape échoue.

## Déploiement développeur

Après avoir appairé Decky Toolkit à la machine cible :

```bash
decky-toolkit status
decky-toolkit deploy . --build always --restart plugin
```

Le déploiement remplace uniquement le dossier du plugin. Les données runtime restent séparées. Pour une session de développement interactive, utilisez `decky-toolkit dev .` sur une machine de test, jamais sur votre seule copie de données.

## Mise à niveau et retour arrière

Avant une mise à niveau :

1. terminez ou annulez les téléchargements actifs ;
2. exportez un diagnostic et sauvegardez le répertoire de données ROMDeck ;
3. conservez l’ancienne archive Decky jusqu’à validation de la nouvelle version.

Pour revenir en arrière, arrêtez Decky Loader, restaurez l’ancien dossier `~/homebrew/plugins/ROMDeck`, puis restaurez les données uniquement si la nouvelle version a effectué une migration signalée dans le changelog.

## Désinstallation

Supprimer `~/homebrew/plugins/ROMDeck` retire le plugin mais pas les jeux, firmwares ni données runtime. Supprimez ces données séparément uniquement après avoir contrôlé leur chemin exact et réalisé une sauvegarde.

## Dépannage

- Plugin absent : vérifiez que `plugin.json` est directement sous `~/homebrew/plugins/ROMDeck/`.
- Écran vide : redémarrez Decky Loader, puis contrôlez les journaux du plugin.
- Jeu non lançable : ouvrez **Systèmes** et corrigez le premier prérequis bloquant affiché.
- GameSourceHub indisponible : la bibliothèque locale reste utilisable ; réessayez après le redémarrage du service.
- Manette sans focus : fermez tout dialogue Steam, rouvrez `/romdeck`, puis joignez le diagnostic à une issue.
