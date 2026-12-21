# Premier lancement (une seule fois)

But : écrire `.claude/skills/petit-bug/carte.md`, 60 lignes maximum, pour ne plus jamais réexplorer le projet.

1. Lister les dossiers sur 2 niveaux, sans `.git`, dépendances ni fichiers compilés.
2. Lire seulement le README, le CLAUDE.md et le fichier de build s'ils existent.
3. Relever les 10 plus gros fichiers de code et leur nombre de lignes.
4. Trouver les commandes de compilation, de test et de lecture des journaux. Ne pas les inventer : écrire « à préciser » et demander en une seule question.
5. Écrire `carte.md` sur ce modèle :

```markdown
# Carte du projet
## Commandes
- Compiler : 
- Tester : 
- Journaux (dernières erreurs seulement) : 
- Copie de développement : 
## Où chercher
| Sujet | Dossier ou fichier |
|---|---|
| Combat | |
| Sorts | |
| Monstres et IA | |
| Cartes et déplacements | |
| PNJ et quêtes | |
| Objets, échanges, banque | |
| Connexion et comptes | |
| Messages reçus / envoyés | |
| Interface du client | |
## Gros fichiers (ne jamais lire en entier)
## Symptôme → cause
| Symptôme | Fichier et fonction | Cause |
|---|---|---|
## Pièges
```

6. Si `bugs.md` n'existe pas à la racine du projet, le créer :

```markdown
# Bugs à traiter
<!-- - [zone | perso | carte] ce que je fais -> ce qui se passe (attendu : ...) -->
```

Ne jamais mettre de mot de passe, d'adresse de serveur ni de donnée de joueur dans `carte.md`. Le garder dans git pour toute l'équipe.
