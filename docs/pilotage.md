# Pilotage de la clôture environnementale

## Cadrage métier

**Décision attendue au point de clôture** · déterminer quels chantiers relancer ou corriger, puis analyser les écarts carbone sur le périmètre exploitable.

En atelier, je ferais valider trois règles avec le métier. Une déclaration déposée peut encore être inexploitable. La comparaison au budget doit porter sur les mêmes chantiers. La première date de réception sert au suivi des délais, les versions successives servent au calcul et à l’audit.

| Acteur | Rôle dans le pilote |
| --- | --- |
| Référent environnement | Valide les définitions et les seuils de publication |
| Référents chantier | Déposent, corrigent et confirment la clôture des actions |
| Data Analyst | Anime le point de suivi, tient le registre, vérifie les indicateurs et maintient le rapport |
| Data Engineer | Valide le contrat de données, la reprise sur erreur et l’archivage des références |
| Responsable produit Data | Arbitre le périmètre et la mise en service |

## Plan pilote

| Quand | Travail | Critère de passage |
| --- | --- | --- |
| Semaine 1 | Atelier métier et revue des fichiers avec un référent terrain | Règles de réception, validité, écart et correction approuvées avec un exemple par cas |
| Semaine 2 | Construire l’import, la recette SQL et la première vue BI | Le total de référence est reproduit et chaque anomalie mène à une action |
| Semaine 3 | Tester un arrêté et jouer un rejeu avec deux régions pilotes | Deux référents arrivent à identifier leur action et à retrouver l’historique |
| Semaine 4 | Animer la revue, corriger les irritants et statuer sur le déploiement | Responsables nommés, mode d’emploi validé et décision consignée |

## Point de suivi simulé · 6 novembre 2026

| Chantier | Fait constaté | Décision proposée | Responsable | Cible de suivi |
| --- | --- | --- | --- | --- |
| Horizon | Aucun dépôt au lendemain de l’échéance | Confirmer la réception du formulaire et relancer | Référent Horizon | 8 nov. |
| Falaises | Quantité valorisée supérieure au total | Contrôler les bordereaux et déposer une version corrigée | Référent Falaises | 9 nov. |
| Grand Parc | Électricité manquante | Compléter le relevé et déposer une version corrigée | Référent Grand Parc | 7 nov. |
| Belvédère | +3,0 t CO₂e au-dessus du budget | Vérifier litres et activité avant d’expliquer l’écart | Référent Belvédère | Point suivant |
| Estuaire | +1,0 t CO₂e au-dessus du budget, dépôt tardif | Examiner le dépassement et confirmer le calendrier du prochain dépôt | Référent Estuaire | Point suivant |

**Point à arbitrer** · à 62,5 % de couverture exploitable, présenter les 53 t comme résultat provisoire sur cinq chantiers. À titre d’hypothèse de pilote, le référent environnement peut tester un seuil de publication à 90 % et décider d’une exception motivée. Au point suivant, rejouer l’arrêté du 10 novembre pour vérifier que les trois cas de collecte ont été résolus.

## Risques, adoption et expérimentation

| Risque | Mesure proposée |
| --- | --- |
| Les chantiers confondent dépôt et validation | Montrer les trois statuts au lancement et mettre un motif à côté de chaque rejet |
| Le réseau interprète la baisse des émissions comme une amélioration | Afficher la couverture et rappeler que le nombre de sites exploitables varie selon le mois |
| Les unités ou facteurs changent en cours de suivi | Versionner le référentiel et figer le fichier utilisé à chaque arrêté |
| Les notifications ajoutent du bruit | Faire valider un lot unique de relances par le référent environnement avant tout envoi |

Le pilote teste une idée simple. Le pipeline fournit une file d’actions triée et reproductible à partir des quatre sources. Deux référents compareront ce flux à leur revue manuelle sur le même arrêté. Mesurer le temps de tri, les actions manquées et les relances injustifiées. Le scénario local confirme que cinq actions sortent à l’arrêté du 6 novembre. Les gains de temps restent à mesurer auprès de vrais utilisateurs. Si le pilote est concluant, l’étape suivante consiste à tester un flux Power Automate qui crée des tâches depuis `actions.csv` après validation humaine. Cette intégration est proposée pour le pilote et reste à tester dans un environnement Microsoft disposant des accès nécessaires.

## English interview pitch

“I built a monthly environmental close prototype that helps an operations team decide which sites to follow up with before consolidating emissions. The October snapshot has eight expected submissions, seven received and five usable. The dashboard compares 53 tonnes of carbon dioxide equivalent with a 52-tonne budget for those same five sites. On the audit page, I can show how a corrected declaration changes the reported figure while preserving both versions.”
