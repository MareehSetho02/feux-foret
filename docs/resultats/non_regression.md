# Non-régression des marts

Généré par `python -m scripts.quality.non_regression comparer` le 09/12/2026 à 11:04. Ne pas modifier à la main.

Référence : `docs/resultats/reference/gold_databreak.json` (capturée le 2026-12-09T11:04:03). Empreinte = nombre de lignes, nuls et sommes par colonne, md5 de l'ensemble des lignes (flottants arrondis à 6 décimales).

| Table | Lignes (réf.) | Lignes | Verdict | Colonnes en écart |
| --- | --- | --- | --- | --- |
| `gold_commune_combustible` | 1180 | 1180 | ✅ identique |  |
| `gold_commune_jour` | 280840 | 280840 | ✅ identique |  |
| `gold_commune_route` | 1180 | 1180 | ✅ identique |  |
| `gold_commune_saison` | 24780 | 24780 | ✅ identique |  |
| `gold_commune_tourisme` | 1180 | 1180 | ✅ identique |  |
| `gold_evaluation_regles` | 18 | 18 | ✅ identique |  |
| `gold_feu_cause` | 5948 | 5948 | ✅ identique |  |
| `gold_indice_causalite` | 1180 | 1180 | ✅ identique |  |
| `gold_mdf_jour` | 1122 | 1122 | ✅ identique |  |

0 table(s) en écart. Chaque écart est expliqué dans le journal de décisions (section « Consolidation de la base »).
