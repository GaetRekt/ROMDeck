# Contribuer à ROMDeck

**Français** · [English](CONTRIBUTING.en.md)

Merci de contribuer à ROMDeck. Le projet privilégie les parcours réellement utilisables à la manette, les installations transactionnelles et les preuves reproductibles.

## Préparer l’environnement

```bash
npm ci --ignore-scripts
npm run check
```

Une modification de packaging doit aussi passer :

```bash
python3 scripts/package.py
python3 scripts/check_artifacts.py
```

## Règles de contribution

- Une pull request traite un problème cohérent et explique le comportement utilisateur obtenu.
- Ajoutez une régression automatisée pour chaque correction backend ou contrat RPC.
- Testez le focus et les actions A/B dans Game Mode pour toute modification d’interface.
- Les écritures doivent être atomiques, bornées et sans écrasement silencieux.
- N’ajoutez jamais de ROM, BIOS, firmware, clé, jeton, URL privée ou donnée runtime.
- N’affaiblissez pas les vérifications HTTPS, de chemin, taille, empreinte ou format pour faire passer un cas particulier.
- Gardez GameSourceHub optionnel : la bibliothèque locale doit continuer à fonctionner hors ligne.

## Signaler un problème

Ouvrez une issue sur le dépôt. Joignez la version ROMDeck, le système, l’émulateur, les étapes exactes et un diagnostic expurgé. Ne publiez pas de secrets ni le contenu de fichiers de clés.
