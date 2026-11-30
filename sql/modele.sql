PRAGMA foreign_keys = ON;

CREATE TABLE chantier (
    chantier_id TEXT PRIMARY KEY NOT NULL,
    chantier TEXT NOT NULL UNIQUE,
    region TEXT NOT NULL,
    responsable TEXT NOT NULL
) STRICT;

CREATE TABLE facteur (
    mois TEXT PRIMARY KEY NOT NULL,
    diesel_g_par_l INTEGER NOT NULL CHECK (diesel_g_par_l > 0),
    electricite_g_par_kwh INTEGER NOT NULL CHECK (electricite_g_par_kwh > 0)
) STRICT;

CREATE TABLE echeance (
    mois TEXT NOT NULL,
    chantier_id TEXT NOT NULL REFERENCES chantier(chantier_id),
    echeance TEXT NOT NULL,
    budget_kg_co2e INTEGER NOT NULL CHECK (budget_kg_co2e >= 0),
    PRIMARY KEY (mois, chantier_id)
) STRICT;

CREATE TABLE declaration (
    mois TEXT NOT NULL,
    chantier_id TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version > 0),
    recu_le TEXT NOT NULL,
    diesel_l INTEGER,
    electricite_kwh INTEGER,
    dechets_kg INTEGER,
    valorises_kg INTEGER,
    PRIMARY KEY (mois, chantier_id, version),
    FOREIGN KEY (mois, chantier_id) REFERENCES echeance(mois, chantier_id)
) STRICT;

CREATE VIEW declaration_controlee AS
SELECT
    d.*,
    CASE
        WHEN min(d.diesel_l, d.electricite_kwh, d.dechets_kg, d.valorises_kg) IS NULL
            THEN 'Champ obligatoire absent'
        WHEN min(d.diesel_l, d.electricite_kwh, d.dechets_kg, d.valorises_kg) < 0
            THEN 'Quantité négative'
        WHEN d.valorises_kg > d.dechets_kg THEN 'Valorisés > total'
        WHEN f.mois IS NULL THEN 'Facteur mensuel absent'
    END AS anomalie,
    (d.diesel_l * f.diesel_g_par_l + d.electricite_kwh * f.electricite_g_par_kwh)
        / 1000.0 AS co2_kg_brut
FROM declaration AS d
LEFT JOIN facteur AS f USING (mois);
