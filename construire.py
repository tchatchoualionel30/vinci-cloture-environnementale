"""Rejoue un arrêté à partir de fichiers CSV et prépare la démo locale."""

import argparse
import csv
from datetime import date
from pathlib import Path
import sqlite3

from outils.powerbi import ecrire_modele


RACINE = Path(__file__).resolve().parent
MOIS_DEMO = "2026-10"
ARRETE_DEMO = "2026-11-06"
ENTREES = {
    "chantiers": ("chantier", "chantier_id chantier region responsable"),
    "facteurs": ("facteur", "mois diesel_g_par_l electricite_g_par_kwh"),
    "echeances": ("echeance", "mois chantier_id echeance budget_kg_co2e"),
    "declarations": (
        "declaration",
        "mois chantier_id version recu_le diesel_l electricite_kwh dechets_kg valorises_kg",
    ),
}
QUANTITES = {"diesel_l", "electricite_kwh", "dechets_kg", "valorises_kg"}
ENTIERS = QUANTITES | {"version", "diesel_g_par_l", "electricite_g_par_kwh", "budget_kg_co2e"}


def date_iso(texte):
    valeur = date.fromisoformat(texte)
    if valeur.isoformat() != texte:
        raise ValueError(f"Format de date attendu AAAA-MM-JJ pour {texte!r}.")
    return valeur


def convertir(colonne, valeur):
    if valeur is None:
        raise ValueError(f"colonne manquante {colonne}")
    valeur = valeur.strip()
    if colonne in QUANTITES and not valeur:
        return None
    if not valeur:
        raise ValueError(f"champ vide {colonne}")
    if colonne in ENTIERS:
        return int(valeur)
    if colonne in {"recu_le", "echeance"}:
        date_iso(valeur)
    if colonne == "mois":
        date_iso(valeur + "-01")
    return valeur


def charger(connexion, source):
    for fichier, (table, contrat) in ENTREES.items():
        colonnes = contrat.split()
        chemin = source / f"{fichier}.csv"
        parametres = ", ".join("?" for _ in colonnes)
        with chemin.open(encoding="utf-8-sig", newline="") as flux:
            lecteur = csv.DictReader(flux)
            if lecteur.fieldnames != colonnes:
                raise ValueError(f"{chemin.name} : en-têtes attendus {', '.join(colonnes)}")
            for ligne in lecteur:
                try:
                    if None in ligne:
                        raise ValueError("colonnes en trop")
                    valeurs = [convertir(colonne, ligne[colonne]) for colonne in colonnes]
                    connexion.execute(f"INSERT INTO {table} VALUES ({parametres})", valeurs)
                except (ValueError, sqlite3.IntegrityError, OverflowError) as erreur:
                    raise ValueError(f"{chemin.name}:{lecteur.line_num} : {erreur}") from erreur

    versions_inversees = connexion.execute("""
        WITH versions AS (
            SELECT *, lag(recu_le) OVER (
                PARTITION BY mois, chantier_id ORDER BY version
            ) AS reception_precedente
            FROM declaration
        )
        SELECT mois, chantier_id, version FROM versions
        WHERE reception_precedente > recu_le
    """).fetchone()
    if versions_inversees:
        raise ValueError(f"Versions dans le désordre des dates de réception : {tuple(versions_inversees)}")


def calculer(source, mois, arrete):
    if date_iso(mois + "-01") > date_iso(arrete):
        raise ValueError("La date d’arrêté doit être au moins égale au début du mois.")
    with sqlite3.connect(":memory:") as connexion:
        connexion.row_factory = sqlite3.Row
        connexion.executescript((RACINE / "sql" / "modele.sql").read_text(encoding="utf-8"))
        charger(connexion, source)
        parametres = {"mois": mois, "arrete": arrete}
        requetes = {
            "Chantiers": "SELECT * FROM chantier ORDER BY chantier_id",
            "Périodes": "SELECT DISTINCT mois FROM echeance WHERE mois <= :mois ORDER BY mois",
            "Suivi": (RACINE / "sql" / "suivi.sql").read_text(encoding="utf-8"),
            "Versions": """
                SELECT mois, chantier_id, version, recu_le, anomalie,
                    CASE WHEN anomalie IS NULL THEN co2_kg_brut END AS co2_kg,
                    CASE WHEN anomalie IS NULL THEN 'Exploitable' ELSE 'À corriger' END AS statut
                FROM declaration_controlee
                WHERE mois <= :mois AND recu_le <= :arrete
                ORDER BY mois, chantier_id, version DESC
            """,
        }
        return {
            table: [dict(ligne) for ligne in connexion.execute(requete, parametres)]
            for table, requete in requetes.items()
        }


def calcul_indicateurs(lignes):
    valides = [ligne for ligne in lignes if ligne["statut"] == "Exploitable"]
    dechets = sum(ligne["dechets_kg"] for ligne in valides)
    return {
        "attendues": len(lignes),
        "recues": sum(ligne["version"] is not None for ligne in lignes),
        "exploitables": len(valides),
        "a_temps": sum(ligne["recu_a_temps"] for ligne in lignes),
        "co2_t": sum(ligne["co2_kg"] for ligne in valides) / 1000 if valides else None,
        "budget_t": sum(ligne["budget_comparable_kg"] for ligne in valides) / 1000 if valides else None,
        "valorisation": sum(ligne["valorises_kg"] for ligne in valides) / dechets if dechets else None,
    }


def nombre(valeur, unite="", decimales=1):
    return "—" if valeur is None else f"{valeur:.{decimales}f}".replace(".", ",") + unite


def ecrire_csv(chemin, colonnes, lignes):
    with chemin.open("w", newline="", encoding="utf-8-sig") as flux:
        ecrivain = csv.writer(flux, delimiter=";")
        ecrivain.writerow(colonnes)
        ecrivain.writerows(lignes)


def exporter(tables, mois, arrete, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    chantiers = {ligne["chantier_id"]: ligne for ligne in tables["Chantiers"]}
    focus = [ligne for ligne in tables["Suivi"] if ligne["focus"]]
    stats = calcul_indicateurs(focus)
    suivi = []
    relances = []
    for ligne in tables["Suivi"]:
        chantier = chantiers[ligne["chantier_id"]]
        details = (ligne["statut"], ligne["anomalie"], ligne["action"])
        suivi.append((ligne["mois"], ligne["chantier_id"], chantier["chantier"], chantier["region"],
                      ligne["echeance"], ligne["premiere_reception"], ligne["version"], *details,
                      ligne["co2_kg"], ligne["budget_comparable_kg"], ligne["dechets_kg"], ligne["valorises_kg"]))
        if ligne["focus"] and ligne["action"] not in {"Aucune action", "Attendre l’échéance"}:
            relances.append((ligne["priorite"], ligne["chantier_id"], chantier["chantier"], chantier["responsable"],
                             *details, ligne["echeance"]))

    ecrire_csv(dossier / "suivi.csv", (
        "mois", "id", "chantier", "region", "echeance", "premiere_reception", "version", "statut",
        "anomalie", "action", "co2_kg", "budget_comparable_kg", "dechets_kg", "valorises_kg",
    ), suivi)
    ecrire_csv(dossier / "actions.csv", (
        "priorite", "id", "chantier", "responsable", "statut", "anomalie", "action", "echeance",
    ), relances)
    ecrire_csv(dossier / "versions.csv", ("mois", "id", "version", "recu_le", "anomalie", "co2_kg", "statut"), (
        tuple(ligne.values()) for ligne in tables["Versions"]
    ))

    valorisation = stats["valorisation"]
    synthese = [
        f"# Clôture {mois} · arrêté au {arrete}", "", "Données et facteurs fictifs.", "",
        f"- Déclarations reçues **{stats['recues']}/{stats['attendues']}**",
        f"- Déclarations exploitables **{stats['exploitables']}/{stats['attendues']}**",
        f"- Premiers dépôts à temps **{stats['a_temps']}/{stats['attendues']}**",
        f"- Émissions **{nombre(stats['co2_t'], ' t CO₂e')}** pour **{nombre(stats['budget_t'], ' t CO₂e')}** de budget comparable",
        f"- Valorisation des déchets **{nombre(None if valorisation is None else valorisation * 100, ' %')}**",
        "", "## Actions à suivre", "",
    ]
    for _, _, chantier, responsable, _, anomalie, action, _ in relances:
        motif = f" ({anomalie})" if anomalie else ""
        synthese.append(f"- **{chantier}** · {action}{motif} · {responsable}")
    if not relances:
        synthese.append("Aucune action prioritaire pour cet arrêté.")
    (dossier / "synthese.md").write_text("\n".join(synthese) + "\n", encoding="utf-8")
    return stats


def main():
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--mois", default=MOIS_DEMO)
    analyseur.add_argument("--arrete", default=ARRETE_DEMO)
    analyseur.add_argument("--source", type=Path, default=RACINE / "donnees")
    analyseur.add_argument("--sortie", type=Path, default=RACINE / "resultats")
    analyseur.add_argument("--sans-bi", action="store_true", help="Ne régénère que les exports tabulaires.")
    args = analyseur.parse_args()
    try:
        tables = calculer(args.source, args.mois, args.arrete)
        stats = exporter(tables, args.mois, args.arrete, args.sortie)
        if not args.sans_bi:
            ecrire_modele(RACINE / "powerbi", tables, args.mois, args.arrete)
    except (ValueError, OSError, sqlite3.Error) as erreur:
        analyseur.exit(1, f"Erreur : {erreur}\n")
    print(f"{args.mois} au {args.arrete} : {stats['recues']}/{stats['attendues']} reçues, "
          f"{stats['exploitables']}/{stats['attendues']} exploitables, {nombre(stats['co2_t'], ' t CO2e')}.")
    print(f"Exports : {args.sortie.resolve()}")


if __name__ == "__main__":
    main()
