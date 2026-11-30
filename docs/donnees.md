# Données et règles de calcul

Les données, les chantiers, les budgets, les référents et les facteurs d’émission sont fictifs. Le CO₂e couvre le diesel et l’électricité du scénario.

## Entrées

Les quatre CSV utilisent la virgule, le codage UTF-8, des dates `AAAA-MM-JJ` et des mois `AAAA-MM`. Les champs de quantité acceptent un entier dans l’unité indiquée. Une cellule vide signifie que la quantité manque. Une quantité mesurée de zéro s’écrit `0`.

| Fichier | Grain | Champs |
| --- | --- | --- |
| `chantiers.csv` | Un chantier | `chantier_id`, libellé `chantier`, `region`, rôle `responsable` |
| `echeances.csv` | Un chantier et un mois attendus | `mois`, `chantier_id`, `echeance` inclusive, `budget_kg_co2e` |
| `declarations.csv` | Une version par chantier et par mois | Clé du chantier et du mois, `version` croissante, `recu_le`, `diesel_l`, `electricite_kwh`, `dechets_kg`, `valorises_kg` |
| `facteurs.csv` | Un mois | `mois`, `diesel_g_par_l`, `electricite_g_par_kwh` |

Les identifiants, les budgets et les dates sont obligatoires dans leurs fichiers respectifs. SQLite rejette les clés en double et les déclarations sans échéance correspondante. Une version supérieure doit avoir une date de réception égale ou postérieure à la précédente.

## Règles métier

| Indicateur | Règle |
| --- | --- |
| Attendu | Une ligne du calendrier d’échéances pour chaque chantier concerné |
| Reçu | Au moins une version reçue à la date d’arrêté, journée incluse |
| Dépôt à temps | Première version reçue au plus tard le jour de l’échéance, même si elle nécessite une correction |
| Exploitable | Dernière version reçue à la date d’arrêté, quatre quantités renseignées et positives ou nulles, déchets valorisés au plus égaux au total, facteurs présents |
| Taux exploitable | Déclarations exploitables divisées par les attendues |
| Émissions | `(litres × g/L + kWh × g/kWh) ÷ 1 000 000` en tonnes de CO₂e pour les données exploitables |
| Budget comparable | Somme des budgets des seuls chantiers dont la déclaration est exploitable |
| Écart au budget | Émissions moins budget comparable, exprimées en tonnes |
| Taux de valorisation | Somme des kg valorisés divisée par la somme des kg de déchets des déclarations exploitables. Résultat vide si le dénominateur vaut zéro. |

Une déclaration non reçue devient en retard le lendemain de son échéance. Une déclaration reçue hors délai peut être exploitable. Le dernier dépôt invalide remplace l’ancien dans le suivi jusqu’à correction. L’historique conserve toutes les versions reçues au jour de l’arrêté. La version retenue est unique par chantier et par mois. Un classement donne la priorité au dépôt manquant hors délai, puis à la correction, puis au dépassement de budget. L’export `actions.csv` indique le rôle à contacter.

## Modèle Power BI

`Chantiers` et `Périodes` filtrent `Suivi` et `Versions` par des relations un-à-plusieurs. `Suivi` a une ligne par chantier et mois attendu. `Versions` a une ligne par dépôt reçu à l’arrêté. Une table `Arrêté` porte le contexte d’exécution. Les calculs de validité et de comparabilité sont réalisés dans SQLite. Les mesures DAX agrègent les résultats selon les filtres du rapport.

L’arrêté fige la visibilité des dépôts. Les fichiers de référence doivent également être conservés tels qu’à la date de clôture pour reproduire un ancien calcul si les facteurs ou budgets sont révisés ultérieurement.
