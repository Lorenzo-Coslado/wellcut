# Revue indépendante

Repars de la demande, de la base Git et des critères fournis. Examine chacun des changements, y compris les ajouts utiles non suivis. Retrouve les points d’entrée et les appelants. Vérifie le respect des frontières du projet, le comportement en échec, la concurrence et les risques de données ou de permissions qu’introduit le diff.

Pour chaque critère, associe une observation reproductible ou signale l’absence de preuve. Recherche les tests affaiblis, les mocks qui cachent le défaut et les comportements encore possibles malgré le vert. Relève les abstractions, dépendances ou modifications que les critères ne justifient pas. L’implémenteur corrige dans son propre checkout.

Rapporte les défauts dans l’ordre de gravité avec fichier, ligne, scénario observable et contrôle pertinent. Si aucun défaut bloquant ne ressort, indique les comportements examinés et les limites. Transmets les contrôles qui exigent des écritures à un exécuteur isolé. Le verdict final relève du parent.
