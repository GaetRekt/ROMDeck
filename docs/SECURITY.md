# Politique de sécurité

**Français** · [English](SECURITY.en.md)

## Versions prises en charge

ROMDeck est en alpha : seule la dernière release reçoit des correctifs de sécurité. Une version antérieure peut être utilisée pour diagnostiquer une régression, pas comme branche maintenue.

## Signaler une vulnérabilité

N’ouvrez pas d’issue publique pour une vulnérabilité exploitable. Utilisez le canal privé de sécurité du dépôt en indiquant :

- la version et le commit concernés ;
- les préconditions et l’impact ;
- une reproduction minimale sans contenu protégé ;
- toute proposition de correction ou de test.

Ne transmettez jamais de ROM, BIOS, firmware, `prod.keys`, jeton ou identifiant. Utilisez des fixtures synthétiques.

## Périmètre prioritaire

Les traversées de chemin, extractions d’archives, redirections réseau, fuites de secrets, écrasements de fichiers, exécutions de commandes et contournements de confirmation sont prioritaires. Nous accusons réception dès que possible, validons la reproduction en privé et publions le correctif avec un avis adapté à l’impact.
