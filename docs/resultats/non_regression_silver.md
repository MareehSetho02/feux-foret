# Non-régression des marts

Généré par `python -m scripts.quality.non_regression comparer` le 09/12/2026 à 16:50. Ne pas modifier à la main.

Référence : `docs/resultats/reference/silver_databreak.json` (capturée le 2026-12-09T11:04:05). Empreinte = nombre de lignes, nuls et sommes par colonne, md5 de l'ensemble des lignes (flottants arrondis à 6 décimales).

| Table | Lignes (réf.) | Lignes | Verdict | Colonnes en écart |
| --- | --- | --- | --- | --- |
| `silver_commune` | 1180 | 1180 | 🟡 écart expliqué (D-CONSO-59) | `surface_ha` absente<br>`surface_m2` nouvelle<br>`millesime` nouvelle |
| `silver_feu` | 5948 | 5948 | ✅ identique |  |
| `silver_foret` | 121983 | 121983 | 🟡 écart expliqué (D-CONSO-100, D-CONSO-59) | `surface_ha` absente<br>`id_foret` nouvelle<br>`surface_m2` nouvelle<br>`millesime` nouvelle<br>`date_edition` nouvelle |
| `silver_logement` | 1180 | 1180 | ✅ identique |  |
| `silver_niveau_mdf` | 2226 | 2226 | ✅ identique |  |
| `silver_passage_commune` | 36714 | 36714 | ✅ identique |  |
| `silver_ref_cause` | 6 | 6 | ✅ identique |  |
| `silver_route` | 985055 | 923709 | 🟡 écart expliqué (D-CONSO-58, D-CONSO-59) | `insee_commune_gauche` : {'type': 'VARCHAR', 'nuls': 13469, 'distincts': 1482} → {'type': 'VARCHAR', 'nuls': 12202, 'distincts': 1482}<br>`insee_commune_droite` : {'type': 'VARCHAR', 'nuls': 13488, 'distincts': 1483} → {'type': 'VARCHAR', 'nuls': 12221, 'distincts': 1483}<br>`longueur_m` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 161150276.558189} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 147811885.962651}<br>`millesime` nouvelle |
| `silver_tmja` | 136 | 174 | 🟡 écart expliqué (D-CONSO-55, D-CONSO-60) | `tmja` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 4277714.0} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 5506339.0}<br>`ratio_pl` absente<br>`annee_mesure` : {'type': 'BIGINT', 'nuls': 0, 'somme': 238242.0} → {'type': 'INTEGER', 'nuls': 0, 'somme': 315154.0}<br>`longueur_m` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 804240.992799} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 1157004.534269}<br>`millesime` nouvelle<br>`pr_debut` nouvelle … |
| `silver_tourisme` | 1180 | 1180 | 🟡 écart expliqué (D-CONSO-59) | `millesime` nouvelle |

0 table(s) en écart non expliqué. Un écart est expliqué quand chaque colonne en écart figure dans `docs/resultats/reference/ecarts_expliques.csv` avec l'entrée du journal de décisions qui le justifie.
