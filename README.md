# Clôture environnementale des chantiers

Prototype personnel réalisé pour une candidature Data Analyst auprès de VINCI Construction SI. Les chantiers, les données et les facteurs d’émission sont fictifs.

À l’arrêté du 6 novembre 2026, une équipe doit décider quelles déclarations d’octobre relancer, corriger ou intégrer à la consolidation. Le rapport Power BI expose les actions, le calcul des indicateurs et l’historique des corrections. Un pipeline SQLite permet de rejouer la décision à une autre date.

[Lire le rapport illustré de quatre pages](Rapport-VINCI-Cloture-environnementale.pdf) · [Ouvrir ou télécharger le fichier Power BI](Cloture.pbix)

## Les trois vues Power BI

### Clôture du mois

![Vue Clôture dans Power BI. Huit déclarations attendues, sept reçues et cinq exploitables.](docs/apercus/cloture.png)

### Performance environnementale

![Vue Environnement. Comparaison des émissions et du budget sur les cinq mêmes chantiers.](docs/apercus/environnement.png)

### Historique de Canal Nord

![Vue Historique filtrée sur octobre et Canal Nord. La version corrigée de 8 tonnes et la version initiale de 9 tonnes restent visibles.](docs/apercus/historique.png)

## Démarrage sous Windows

Extraire l’archive dans un dossier local au chemin court, puis ouvrir le dossier `cloture-chantiers`. Pour lire le rapport interactif, ouvrir `Cloture.pbix` dans une version récente de **Power BI Desktop**, disponible gratuitement. Pour rejouer le calcul SQL, installer **Python 3.11 ou plus récent** avec l’option d’ajout au `PATH`. Les scripts utilisent la bibliothèque standard de Python et fonctionnent sans compte cloud ni dépendance `pip`. [Power BI Desktop](https://learn.microsoft.com/fr-fr/power-bi/fundamentals/desktop-get-the-desktop) · [Python pour Windows](https://www.python.org/downloads/windows/)

Depuis la racine du projet, ouvrir PowerShell et exécuter ces commandes.

```powershell
python --version
python -B .\construire.py
python -B -m unittest discover -s tests -v
Get-Content -Encoding UTF8 .\resultats\synthese.md
```

Le script écrit `suivi.csv`, `versions.csv`, `actions.csv` et `synthese.md` dans `resultats/`. Il régénère aussi le modèle du projet éditable `powerbi/Power BI Lionel.pbip` à partir des résultats SQL. Fermer le projet PBIP avant de relancer le script, puis le rouvrir. Au premier chargement, dans le projet PBIP, cliquer d’abord sur **Actualiser maintenant** dans le bandeau **Certaines tables ont des données incomplètes ou aucune donnée**. Si l’application affiche une erreur de référence cyclique lors du chargement, ouvrir **Transformer les données**, cliquer sur **Fermer et appliquer**, puis refaire l’actualisation. Le `.pbix` contient l’arrêté de démo déjà chargé. [Documentation du format PBIP](https://learn.microsoft.com/fr-fr/power-bi/developer/projects/projects-overview)

### Résultat attendu

| Indicateur · octobre 2026 | Arrêté au 6 novembre |
| --- | ---: |
| Déclarations attendues | 8 |
| Déclarations reçues | 7 |
| Déclarations exploitables | 5 sur 8, soit 62,5 % |
| Premiers dépôts à temps | 6 sur 8 |
| Émissions et budget sur les cinq mêmes chantiers | 53,0 contre 52,0 t CO₂e |
| Déchets valorisés | 72,0 % |

Pour vérifier l’effet des corrections sans modifier le rapport livré, rejouer le même mois dans un autre dossier. Le 10 novembre, les huit déclarations sont exploitables.

```powershell
python -B .\construire.py --mois 2026-10 --arrete 2026-11-10 --sortie .\resultats\10-novembre --sans-bi
Get-Content -Encoding UTF8 .\resultats\10-novembre\synthese.md
```

## Démo en trois minutes

| Temps | À montrer | À expliquer |
| --- | --- | --- |
| 0:00–1:00 | **Clôture**. Lire les quatre cartes et cliquer sur `Non reçu` dans le graphique. | Sept dépôts sont arrivés, cinq sont exploitables. Horizon doit être relancé. En effaçant la sélection, on retrouve aussi Falaises et Grand Parc à corriger. |
| 1:00–2:00 | **Environnement**. Lire les cartes, puis repérer Belvédère dans le tableau. | Les cinq chantiers exploitables représentent 53 t CO₂e pour 52 t de budget comparable. Belvédère contribue à hauteur de +3 t. Le taux de valorisation agrégé est de 72 %. |
| 2:00–3:00 | **Historique**. Choisir `2026-10` puis `Canal Nord`. Montrer les deux versions et ouvrir le compte rendu simulé. | La correction ramène Canal Nord de 9 à 8 t CO₂e. La version initiale reste consultable. Le plan d’action attribue chaque suivi à un référent. |

[Compte rendu simulé, plan de pilote et pitch en anglais](docs/pilotage.md)

## Ce que contient le dépôt

| Emplacement | Contenu |
| --- | --- |
| `powerbi/` | Projet Power BI éditable avec trois pages, ses sources PBIR et son modèle sémantique |
| `Cloture.pbix` | Copie Power BI prête à ouvrir sur l’arrêté de démo |
| `sql/` et `donnees/` | Contrôles, sélection de la dernière version reçue et quatre sources fictives |
| `docs/` | [Dictionnaire des données et calculs](docs/donnees.md) et [pilotage métier](docs/pilotage.md) |
| `kit-vierge/` | [Projet BI vierge, CSV à en-têtes et trame de réunion](kit-vierge/README.md) |

## Périmètre du pilote

L’arrêté et la recette fonctionnent en local. Le déploiement dans Power BI Service, la connexion à une collecte réelle et le flux Power Automate proposé dans le plan de pilote demandent des accès Microsoft et une validation dans l’environnement cible. Le CO₂e chiffré ici couvre le diesel et l’électricité simulés. Les facteurs sont pédagogiques.
