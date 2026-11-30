# Kit vierge

- `powerbi/Power BI Lionel.pbip` ouvre le projet vierge d’origine avec son canevas vide, son dossier de rapport et son dossier de modèle sémantique.
- `donnees/` contient les quatre fichiers d’entrée avec leurs seuls en-têtes. Leur contrat figure dans [le dictionnaire](../docs/donnees.md).
- `pilotage/` contient une trame de réunion et de suivi des actions à renseigner.

Depuis la racine du projet, cette commande vérifie que le jeu d’entrée vide est exécutable et écrit ses fichiers dans un dossier dédié.

```powershell
python .\construire.py --source .\kit-vierge\donnees --sortie .\resultats\vierge --sans-bi
```

Pour jouer ton propre scénario, remplis une copie des quatre CSV. Lance ensuite `construire.py` avec `--source`, `--mois` et `--arrete` adaptés. Avec `--sans-bi`, seuls les exports sont écrits. Sinon le script régénère les données intégrées du rapport principal dans `powerbi/`. Le canevas vierge reste disponible pour construire tes propres visuels.
