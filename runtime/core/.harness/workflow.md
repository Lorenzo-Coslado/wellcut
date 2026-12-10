# Choisir la méthode

Le parent fixe le niveau au premier raisonnement. Un préfixe explicite `[n0]` à `[n4]` ou son alias dans le tableau précise l’intention. Si le risque découvert change la méthode, explique pourquoi. Les droits restent ceux de la session.

| Niveau | Quand l’utiliser | Preuve attendue |
|---|---|---|
| 0 · trivial, simple | Texte ou changement local évident | Vérifier le résultat au point d’usage. |
| 1 · cible | Cause incertaine dans un contrat limité | Observer le défaut, corriger la cause et tester la limite. |
| 2 · intermediaire | Fonctionnalité ou contrat partagé | Lister les critères, suivre les appelants, tester les deux côtés du contrat. |
| 3 · complexe | Décisions interdépendantes ou plusieurs périmètres | Écrire un plan court et ses dépendances, intégrer par tranche et faire évaluer les critères. |
| 4 · critique | Permissions, concurrence, données persistantes, migration irréversible | Fixer les invariants et le retour arrière, isoler les essais, faire une revue indépendante avant toute opération sensible. |

**Contexte.** Lis d’abord le guide du projet, le manifeste de paquets et le contrôle de CI applicable. Remonte depuis l’entrée réelle vers les définitions, réexports, appelants et tests. Confirme les symboles homonymes dans leur module. Pour une décision passée, cherche `python3 -B .harness/memory/search.py "termes"` et ouvre une note pertinente. Vérifie sa date et sa preuve.

**Méthode.** Si la cause reste incertaine, ouvre `.agents/skills/systematic-debugging/SKILL.md`. Si un test rouge peut départager deux comportements, utilise `.agents/skills/test-driven-development/SKILL.md`. Dans Claude, les copies sont sous `.claude/skills/`. Une seule procédure à la fois, quand elle apporte une preuve manquante. Ces chemins existent dans le profil core. Garde les conventions et la demande de l’utilisateur prioritaires.

**Délégation.** Donne à chaque sous-agent natif un résultat, un budget (une passe ou une durée), des critères d’arrêt et la liste de fichiers qu’il peut modifier. Parallélise uniquement des travaux indépendants. Pour plusieurs écrivains, utilise des worktrees distincts. Trois enfants simultanés au plus, profondeur un, ou les limites inférieures de la session. Le parent intègre, résout les conflits et vérifie. Arrête une piste si elle a livré sa preuve, duplique une autre ou exige un droit supplémentaire. Réserve OMX Team à un travail terminal durable et explicitement choisi.

**Revue.** Transmets au rôle `revue_diff` (Claude : `revue-diff`) la demande, le commit de base, les critères établis avant le code et les commandes de preuve. Conserve les justifications de l’auteur pour après la première évaluation. Le rôle Codex hérite des permissions du parent. Pour une revue critique, ouvre une autre session parente en lecture seule, sans connecteur d’écriture et sans secrets. Si le rôle manque, applique `.harness/revue.md` et indique qui a évalué.

**Reprise.** Pour une tâche longue ou interrompue, conserve un checkpoint ciblé selon `.harness/memory/README.md`. Confronte-le au diff actuel avant de reprendre. Pour clore, donne les preuves satisfaites et les limites, dont toute intervention requise.
