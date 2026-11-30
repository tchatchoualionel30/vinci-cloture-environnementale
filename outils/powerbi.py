"""Projette les résultats SQL dans un modèle import Power BI autonome."""

import json
from uuid import NAMESPACE_URL, uuid5


NOM_PROJET = "Power BI Lionel"
TABLES = {
    "Chantiers": [
        ("chantier_id", "ID chantier", "string"), ("chantier", "Chantier", "string"),
        ("region", "Région", "string"), ("responsable", "Responsable", "string"),
    ],
    "Périodes": [("mois", "Mois", "string")],
    "Suivi": [
        ("mois", "Mois", "string"), ("chantier_id", "ID chantier", "string"),
        ("echeance", "Échéance", "string"), ("version", "Version retenue", "int64"),
        ("premiere_reception", "Première réception", "string"), ("statut", "Statut", "string"),
        ("anomalie", "Anomalie", "string"), ("co2_kg", "CO2e kg", "double"),
        ("budget_comparable_kg", "Budget comparable kg", "int64"), ("dechets_kg", "Déchets kg", "int64"),
        ("valorises_kg", "Valorisés kg", "int64"), ("focus", "Mois de clôture", "boolean"),
        ("recu_a_temps", "Dépôt à temps", "int64"), ("retard", "Retard", "int64"),
        ("action", "Action", "string"), ("priorite", "Priorité", "int64"),
    ],
    "Versions": [
        ("mois", "Mois", "string"), ("chantier_id", "ID chantier", "string"),
        ("version", "Version", "int64"), ("recu_le", "Reçue le", "string"),
        ("anomalie", "Anomalie", "string"), ("co2_kg", "CO2e kg", "double"),
        ("statut", "Statut", "string"),
    ],
    "Arrêté": [("cycle", "Périmètre", "string")],
}

MESURES = {
    "Arrêté actif": ("SELECTEDVALUE('Arrêté'[Périmètre])", ""),
    "Attendus": ("COALESCE(COUNTROWS('Suivi'), 0)", "0"),
    "Reçus": ("COALESCE(COUNT('Suivi'[Version retenue]), 0)", "0"),
    "Exploitables": ("CALCULATE([Attendus], KEEPFILTERS('Suivi'[Statut] = \"Exploitable\"))", "0"),
    "Dépôts à temps": ("COALESCE(SUM('Suivi'[Dépôt à temps]), 0)", "0"),
    "Taux exploitable": ("DIVIDE([Exploitables], [Attendus])", "0.0%"),
    "CO₂e (t)": ("DIVIDE(SUM('Suivi'[CO2e kg]), 1000)", "0.0"),
    "Budget comparable (t)": ("DIVIDE(SUM('Suivi'[Budget comparable kg]), 1000)", "0.0"),
    "Écart CO₂e (t)": ("IF(NOT ISBLANK([CO₂e (t)]), [CO₂e (t)] - [Budget comparable (t)])", "+0.0;-0.0;0.0"),
    "Taux de valorisation": ("DIVIDE(SUM('Suivi'[Valorisés kg]), SUM('Suivi'[Déchets kg]))", "0.0%"),
    "CO₂e du mois (t)": ("CALCULATE([CO₂e (t)], 'Suivi'[Mois de clôture] = TRUE())", "0.0"),
    "Budget du mois (t)": ("CALCULATE([Budget comparable (t)], 'Suivi'[Mois de clôture] = TRUE())", "0.0"),
    "Écart du mois (t)": ("CALCULATE([Écart CO₂e (t)], 'Suivi'[Mois de clôture] = TRUE())", "+0.0;-0.0;0.0"),
    "Valorisation du mois": ("CALCULATE([Taux de valorisation], 'Suivi'[Mois de clôture] = TRUE())", "0.0%"),
}

TYPES_M = {"string": "nullable text", "int64": "nullable number", "double": "nullable number",
           "boolean": "nullable logical"}


def balise(nom):
    return str(uuid5(NAMESPACE_URL, f"urn:cloture-chantiers:{nom}"))


def chaine_m(texte):
    corps = texte.replace("#(", "#(#)(").replace('"', '""')
    corps = corps.replace("\r", "#(cr)").replace("\n", "#(lf)").replace("\t", "#(tab)")
    return f'"{corps}"'


def litteral_m(valeur, type_colonne):
    if valeur is None:
        return "null"
    if type_colonne == "boolean":
        return "true" if valeur else "false"
    if type_colonne == "string":
        return chaine_m(valeur)
    return str(valeur)


def partition(nom, colonnes, lignes):
    types = ", ".join(f'#{chaine_m(libelle)} = {TYPES_M[type_colonne]}'
                      for _, libelle, type_colonne in colonnes)
    valeurs = [
        "        {" + ", ".join(litteral_m(ligne[cle], type_colonne) for cle, _, type_colonne in colonnes) + "}"
        for ligne in lignes
    ]
    conversions = [f"{{{chaine_m(libelle)}, Int64.Type}}" for _, libelle, type_colonne in colonnes
                   if type_colonne == "int64"]
    expression = ["let", f"    Source = #table(type table [{types}], {{"]
    expression += [valeur + "," for valeur in valeurs[:-1]] + valeurs[-1:]
    expression.append("    })" + ("," if conversions else ""))
    if conversions:
        expression.append("    Typée = Table.TransformColumnTypes(Source, {" + ", ".join(conversions) + "})")
    expression += ["in", "    Typée" if conversions else "    Source"]
    return {"name": nom, "mode": "import", "source": {"type": "m", "expression": expression}}


def construire_table(nom, colonnes, lignes):
    modele = {
        "name": nom, "lineageTag": balise(nom),
        "columns": [
            {"name": libelle, "dataType": type_colonne, "sourceColumn": libelle, "summarizeBy": "none",
             "lineageTag": balise(f"{nom}.{libelle}")}
            for _, libelle, type_colonne in colonnes
        ],
        "partitions": [partition(nom, colonnes, lignes)],
        "annotations": [{"name": "PBI_ResultType", "value": "Table"}],
    }
    if nom == "Suivi":
        modele["measures"] = [
            {"name": nom_mesure, "expression": expression, "formatString": format_mesure,
             "lineageTag": balise(f"mesure.{nom_mesure}")}
            for nom_mesure, (expression, format_mesure) in MESURES.items()
        ]
    return modele


def ecrire_modele(dossier, tables, mois=None, arrete=None):
    perimetre = f"{mois} · {arrete[8:]}/{arrete[5:7]}/{arrete[:4]}" if mois else "Modèle à alimenter"
    relations = []
    for fait in ("Suivi", "Versions"):
        for dimension, colonne in (("Chantiers", "ID chantier"), ("Périodes", "Mois")):
            relations.append({"name": balise(f"{fait}.{dimension}"), "fromTable": fait, "fromColumn": colonne,
                              "toTable": dimension, "toColumn": colonne})
    modele = {
        "name": "Model", "compatibilityLevel": 1567,
        "model": {
            "culture": "fr-FR", "sourceQueryCulture": "fr-FR", "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "discourageImplicitMeasures": True, "dataAccessOptions": {},
            "tables": [construire_table(nom, colonnes, tables.get(nom, [{"cycle": perimetre}]))
                       for nom, colonnes in TABLES.items()],
            "relationships": relations,
            "annotations": [
                {"name": "PBI_QueryOrder", "value": json.dumps(list(TABLES), ensure_ascii=False)},
                {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
            ],
        },
    }
    chemin = dossier / f"{NOM_PROJET}.SemanticModel" / "model.bim"
    chemin.write_text(json.dumps(modele, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
