WITH visibles AS (
    SELECT *,
        row_number() OVER (
            PARTITION BY mois, chantier_id ORDER BY version DESC
        ) AS rang,
        min(recu_le) OVER (PARTITION BY mois, chantier_id) AS premiere_reception
    FROM declaration_controlee
    WHERE recu_le <= :arrete
), qualite AS (
    SELECT e.mois, e.chantier_id, e.echeance, e.budget_kg_co2e,
        v.version, v.premiere_reception,
        CASE WHEN v.version IS NULL THEN 'Non reçu'
            WHEN v.anomalie IS NOT NULL THEN 'À corriger'
            ELSE 'Exploitable' END AS statut,
        v.anomalie,
        CASE WHEN v.anomalie IS NULL THEN v.co2_kg_brut END AS co2_kg,
        CASE WHEN v.anomalie IS NULL THEN v.dechets_kg END AS dechets_kg,
        CASE WHEN v.anomalie IS NULL THEN v.valorises_kg END AS valorises_kg,
        e.mois = :mois AS focus
    FROM echeance AS e
    LEFT JOIN visibles AS v ON v.mois = e.mois AND v.chantier_id = e.chantier_id AND v.rang = 1
    WHERE e.mois <= :mois
)
SELECT *,
    CASE WHEN statut = 'Exploitable' THEN budget_kg_co2e END AS budget_comparable_kg,
    CASE WHEN premiere_reception IS NOT NULL AND premiere_reception <= echeance THEN 1 ELSE 0 END AS recu_a_temps,
    CASE WHEN premiere_reception > echeance OR (version IS NULL AND echeance < :arrete)
        THEN 1 ELSE 0 END AS retard,
    CASE WHEN statut = 'Non reçu' AND echeance < :arrete THEN 'Relancer la collecte'
        WHEN statut = 'Non reçu' THEN 'Attendre l’échéance'
        WHEN statut = 'À corriger' THEN 'Corriger la déclaration'
        WHEN co2_kg > budget_kg_co2e THEN 'Analyser le dépassement'
        ELSE 'Aucune action' END AS action,
    CASE WHEN statut = 'Non reçu' AND echeance < :arrete THEN 1
        WHEN statut = 'À corriger' THEN 2
        WHEN co2_kg > budget_kg_co2e THEN 3
        ELSE 4 END AS priorite
FROM qualite
ORDER BY mois, priorite, chantier_id;
