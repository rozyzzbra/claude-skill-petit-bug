# Skill Claude Code « petit-bug »

Pour corriger les petits bugs et faire les petites modifications d'un serveur de jeu en dépensant moins de tokens. Elle ne dépend pas d'un émulateur particulier.

## Pourquoi
Lire en entier un fichier de plusieurs milliers de lignes coûte souvent plus cher que la correction. La skill fait chercher d'abord, lire une seule fonction, corriger au plus petit et vérifier une fois par lot.

Mesuré sur un serveur Java réel, en taille de texte lue (pas en tokens facturés) :

| Fichier | En entier | Liste des fonctions (150 premières) | Fonction médiane |
|---|---|---|---|
| 7 700 lignes | 351 Ko | 3,8 Ko | 0,9 Ko |
| 6 000 lignes | 300 Ko | 3,4 Ko | 0,2 Ko |
| 6 400 lignes | 258 Ko | 3,4 Ko | 0,2 Ko |

## Installation
1. Copier le dossier `.claude/skills/petit-bug/` dans le même emplacement de votre projet.
2. Avoir Python 3.8 ou plus récent. Aucune dépendance.
3. Ouvrir une nouvelle session Claude Code et écrire `/petit-bug`. Au premier lancement, Claude écrit `carte.md`, un résumé de votre projet.
4. Relire `carte.md`, le compléter, puis l'ajouter à git : toute l'équipe en profite.

## Utilisation
- Un bug : `/petit-bug le PNJ de la carte 7411 ne répond pas au clic`
- Plusieurs : les noter dans `bugs.md` à la racine du projet, puis écrire « traite les bugs ».

```
- [combat | perso Test | carte 7411] je passe mon tour -> le combat se bloque (attendu : tour suivant)
```

Pour dépenser encore moins : une nouvelle session par lot de bugs, et des signalements précis (où, étapes, résultat, attendu).

## Le script seul
```
python3 fonction.py src/Combat.java finDuTour      une fonction
python3 fonction.py src finDuTour                  la même, cherchée dans un dossier
python3 fonction.py src/Combat.java:1520           la fonction autour d'une ligne
python3 fonction.py --plan src/Combat.java tour    la liste des fonctions contenant « tour »
```

Langages : Java, JavaScript, TypeScript, ActionScript, C#, PHP, Go, Rust, Kotlin, C, C++, Python et Lua. L'analyse est volontairement simple : une écriture inhabituelle peut lui échapper, et un fichier minifié ne donne rien d'utile. Dans ce cas, la skill revient à une lecture par tranches.

## Sécurité
La skill demande à Claude de travailler sur une copie de développement et de ne rien mettre en ligne sans accord. Ce sont des consignes, pas un verrou : réglez aussi les permissions de Claude Code et n'y laissez pas d'accès direct à la production.
