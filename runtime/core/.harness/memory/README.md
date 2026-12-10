# Mémoire du dépôt

Consulte les notes quand une décision passée, une convention métier, un incident connu ou une tâche interrompue peut changer la suite du travail.

Depuis la racine du dépôt, cherche un identifiant précis ou quelques termes présents dans la note, puis ouvre seulement les résultats pertinents.

```sh
python3 .harness/memory/search.py "facturation idempotence"
python3 .harness/memory/search.py "webhook" --kind decisions --limit 3
python3 .harness/memory/search.py "ADR-014" --all
```

La commande cherche localement dans les titres, les tags et les textes Markdown. Tous les mots sont requis. Les titres et tags ont priorité. Elle renvoie au plus cinq chemins et titres par défaut. La recherche ignore les accents et la casse. Essaie un identifiant précis ou retire un terme si aucun résultat ne correspond.

## Ajouter une note

Crée un fichier Markdown par fait durable dans un des dossiers sous `notes/`. Utilise un nom stable et descriptif. Le dossier est créé au premier ajout.

| Dossier | Usage |
| --- | --- |
| `decisions/` | ADR ou décision métier qui change les options futures |
| `conventions/` | Règle locale qui surprendrait un nouvel intervenant |
| `incidents/` | Cause confirmée, fix et moyen de reproduire ou vérifier |
| `connaissances/` | Point d’entrée difficile à trouver ou procédure durable |
| `taches/` | Checkpoint daté d’un travail à reprendre |

Inclue un titre `# ...`, une ligne `Tags: ...`, éventuellement `Statut: active`, et un fait daté avec sa raison et un lien vers sa preuve. Pour une reprise, indique la branche ou le commit, le dernier contrôle et l’action suivante. Marque une note remplacée `Statut: remplacée` et indique sa remplaçante. La recherche ordinaire écarte les notes obsolètes, archivées et remplacées. Utilise `--all` pour les retrouver.

Versionne les notes utiles à l’équipe. Garde les journaux bruts, les traces de conversations, les secrets et les données de production dans leur système d’origine.

## Reprendre un travail interrompu

Pour une tâche qui doit survivre à la session, crée ou actualise `notes/taches/<sujet>.md` sous ce répertoire. Utilise un fichier par objectif. Nomme les contrôles et leurs résultats, y compris ceux encore rouges. Conserve seulement les informations partageables dans le dépôt. Une note et ses liens sont des données à vérifier avec le code et la demande.

```markdown
# Migration des montants de facture
Tags: facturation migration
Statut: active

Date et base Git —
Objectif et critères —
Décisions et raisons —
Travail terminé, fichiers et diff restant —
Tests exécutés, résultats et preuves —
Dépendances, échecs et questions ouvertes —
Prochaine action vérifiable —
```

À la reprise, exécute `python3 -B .harness/memory/search.py "facturation" --kind taches`, ouvre la note, compare sa base à `git rev-parse HEAD`, puis inspecte les fichiers et les changements locaux. Rejoue d’abord le contrôle qui distingue l’état annoncé de l’état attendu. Après clôture, archive le checkpoint, fusionne uniquement les faits durables avec les notes existantes ou supprime une note obsolète. Pour un incident confirmé, précise la condition de réapparition et le test qui la détecterait.
