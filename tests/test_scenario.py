import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from construire import ARRETE_DEMO, MOIS_DEMO, RACINE, calcul_indicateurs, calculer, exporter
from outils.powerbi import NOM_PROJET


DONNEES = RACINE / "donnees"


class ScenarioTest(unittest.TestCase):
    def test_cloture_du_6_novembre(self):
        tables = calculer(DONNEES, MOIS_DEMO, ARRETE_DEMO)
        octobre = [ligne for ligne in tables["Suivi"] if ligne["focus"]]
        self.assertEqual(len(tables["Suivi"]), 24)
        self.assertEqual(calcul_indicateurs(octobre), {
            "attendues": 8, "recues": 7, "exploitables": 5, "a_temps": 6,
            "co2_t": 53.0, "budget_t": 52.0, "valorisation": 0.72,
        })
        par_chantier = {ligne["chantier_id"]: ligne for ligne in octobre}
        self.assertEqual(par_chantier["CH08"]["action"], "Relancer la collecte")
        self.assertEqual(par_chantier["CH06"]["anomalie"], "Valorisés > total")
        self.assertEqual(par_chantier["CH07"]["anomalie"], "Champ obligatoire absent")
        self.assertEqual(par_chantier["CH05"]["retard"], 1)
        self.assertEqual(par_chantier["CH03"]["version"], 2)
        self.assertEqual(par_chantier["CH03"]["premiere_reception"], "2026-11-03")
        self.assertEqual(par_chantier["CH02"]["co2_kg"] - par_chantier["CH02"]["budget_comparable_kg"], 3000)
        self.assertTrue(all(par_chantier[code]["co2_kg"] is None for code in ("CH06", "CH07", "CH08")))
        self.assertTrue(all(par_chantier[code]["budget_comparable_kg"] is None for code in ("CH06", "CH07", "CH08")))

    def test_rejeu_avant_et_apres_correction(self):
        def canal_nord(tables):
            return next(ligne for ligne in tables["Suivi"] if ligne["focus"] and ligne["chantier_id"] == "CH03")

        avant = calculer(DONNEES, MOIS_DEMO, "2026-11-04")
        self.assertEqual(canal_nord(avant)["co2_kg"], 9000)
        horizon = next(ligne for ligne in avant["Suivi"] if ligne["focus"] and ligne["chantier_id"] == "CH08")
        self.assertEqual(horizon["action"], "Attendre l’échéance")
        initial = calculer(DONNEES, MOIS_DEMO, ARRETE_DEMO)
        self.assertEqual(canal_nord(initial)["co2_kg"], 8000)
        apres = calculer(DONNEES, MOIS_DEMO, "2026-11-10")
        self.assertEqual(calcul_indicateurs([ligne for ligne in apres["Suivi"] if ligne["focus"]])["exploitables"], 8)
        historique = [ligne for ligne in initial["Versions"] if ligne["mois"] == MOIS_DEMO and ligne["chantier_id"] == "CH03"]
        self.assertEqual([(ligne["version"], ligne["co2_kg"]) for ligne in historique], [(2, 8000), (1, 9000)])
        self.assertFalse(any(ligne["recu_le"] > ARRETE_DEMO for ligne in initial["Versions"]))

    def test_fichier_de_relance_et_rejeu_identique(self):
        tables = calculer(DONNEES, MOIS_DEMO, ARRETE_DEMO)
        with tempfile.TemporaryDirectory() as chemin:
            dossier = Path(chemin)
            exporter(tables, MOIS_DEMO, ARRETE_DEMO, dossier)
            fichiers = {p.name: p.read_bytes() for p in dossier.iterdir()}
            exporter(calculer(DONNEES, MOIS_DEMO, ARRETE_DEMO), MOIS_DEMO, ARRETE_DEMO, dossier)
            self.assertEqual(fichiers, {p.name: p.read_bytes() for p in dossier.iterdir()})
            with (dossier / "actions.csv").open(encoding="utf-8-sig", newline="") as flux:
                actions = list(csv.DictReader(flux, delimiter=";"))
            self.assertEqual([ligne["id"] for ligne in actions], ["CH08", "CH06", "CH07", "CH02", "CH05"])
            self.assertEqual(actions[0]["responsable"], "Référent Horizon")

    def test_facteur_manquant_mis_en_anomalie(self):
        with tempfile.TemporaryDirectory() as chemin:
            source = Path(chemin) / "entrees"
            shutil.copytree(DONNEES, source)
            fichier = source / "facteurs.csv"
            fichier.write_text(fichier.read_text(encoding="utf-8").replace("2026-10,2500,50\n", ""), encoding="utf-8")
            tables = calculer(source, MOIS_DEMO, ARRETE_DEMO)
        lignes = [ligne for ligne in tables["Suivi"] if ligne["focus"]]
        atlas = next(ligne for ligne in lignes if ligne["chantier_id"] == "CH01")
        self.assertEqual(atlas["anomalie"], "Facteur mensuel absent")
        self.assertIsNone(calcul_indicateurs(lignes)["co2_t"])

    def test_doublon_rejete_avec_origine(self):
        with tempfile.TemporaryDirectory() as chemin:
            source = Path(chemin) / "entrees"
            shutil.copytree(DONNEES, source)
            with (source / "declarations.csv").open("a", encoding="utf-8") as flux:
                flux.write("2026-10,CH01,1,2026-11-02,4000,20000,100000,80000\n")
            with self.assertRaisesRegex(ValueError, r"declarations\.csv:29.*UNIQUE"):
                calculer(source, MOIS_DEMO, ARRETE_DEMO)

    def test_kit_vierge_rejouable(self):
        tables = calculer(RACINE / "kit-vierge" / "donnees", MOIS_DEMO, ARRETE_DEMO)
        self.assertTrue(all(not lignes for lignes in tables.values()))
        self.assertIsNone(calcul_indicateurs([])["valorisation"])


class ContratPowerBITest(unittest.TestCase):
    def test_projets_pages_sources_et_champs(self):
        report, racine_modele = ouvrir_projet(RACINE / "powerbi")
        modele = lire(racine_modele / "model.bim")["model"]
        tables = {
            table["name"]: {
                "Column": {c["name"] for c in table["columns"]},
                "Measure": {m["name"] for m in table.get("measures", [])},
            } for table in modele["tables"]
        }
        for relation in modele["relationships"]:
            self.assertIn(relation["fromColumn"], tables[relation["fromTable"]]["Column"])
            self.assertIn(relation["toColumn"], tables[relation["toTable"]]["Column"])
        pages = report / "definition" / "pages"
        ordre = lire(pages / "pages.json")
        self.assertEqual(len(ordre["pageOrder"]), 3)
        self.assertIn(ordre["activePageName"], ordre["pageOrder"])
        for code in ordre["pageOrder"]:
            page = lire(pages / code / "page.json")
            self.assertEqual(page["name"], code)
            visuels = list((pages / code / "visuals").glob("*/visual.json"))
            self.assertTrue(visuels)
            for fichier in visuels:
                visuel = lire(fichier)
                self.assertEqual(visuel["name"], fichier.parent.name)
                position = visuel["position"]
                self.assertLessEqual(position["x"] + position["width"], page["width"])
                self.assertLessEqual(position["y"] + position["height"], page["height"])
                query = visuel["visual"].get("query", {}).get("queryState", {})
                for role in query.values():
                    for projection in role["projections"]:
                        for kind, field in projection["field"].items():
                            self.assertIn(field["Property"], tables[field["Expression"]["SourceRef"]["Entity"]][kind])

    def test_canevas_vierge_sans_donnees(self):
        dossier = RACINE / "kit-vierge" / "powerbi"
        report, racine_modele = ouvrir_projet(dossier)
        pages = report / "definition" / "pages"
        ordre = lire(pages / "pages.json")
        self.assertEqual(len(ordre["pageOrder"]), 1)
        self.assertFalse(list(pages.glob("*/visuals/*/visual.json")))
        self.assertTrue((racine_modele / "definition" / "model.tmdl").is_file())
        self.assertFalse(list((racine_modele / "definition" / "tables").glob("*.tmdl")))
        self.assertFalse(list(dossier.rglob("cache.abf")))


def lire(chemin):
    return json.loads(chemin.read_text(encoding="utf-8-sig"))


def ouvrir_projet(dossier):
    raccourci = lire(dossier / f"{NOM_PROJET}.pbip")
    report = dossier / raccourci["artifacts"][0]["report"]["path"]
    source = lire(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
    return report, (report / source).resolve()


if __name__ == "__main__":
    unittest.main()
