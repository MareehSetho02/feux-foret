# Non-régression des marts

Généré par `python -m scripts.quality.non_regression comparer` le 09/12/2026 à 19:43. Ne pas modifier à la main.

Référence : `docs/resultats/reference/gold_databreak.json` (capturée le 2026-12-09T11:04:03). Empreinte = nombre de lignes, nuls et sommes par colonne, md5 de l'ensemble des lignes (flottants arrondis à 6 décimales).

| Table | Lignes (réf.) | Lignes | Verdict | Colonnes en écart |
| --- | --- | --- | --- | --- |
| `gold_commune_combustible` | 1180 | 1180 | 🟡 écart expliqué (D-CONSO-123, D-CONSO-96, D-CONSO-96 + D-CONSO-123) | `surface_commune_ha` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 2512478.57} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 2510841.094519}<br>`surface_foret_ha` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 1266900.254095} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 1191295.212784}<br>`surface_coniferes_ha` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 574553.857534} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 527993.697751}<br>`surface_pin_maritime_ha` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 564908.019719} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 518766.106561}<br>`surface_lande_ha` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 30331.696648} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 30295.393032}<br>`surface_sans_couvert_ha` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 312096.875851} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 311280.162727} … |
| `gold_commune_jour` | 280840 | 280840 | ✅ identique |  |
| `gold_commune_route` | 1180 | 1180 | 🟡 écart expliqué (D-CONSO-97) | `km_routes_foret` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 29075.50596} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 27076.414188}<br>`km_chemins_foret` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 67308.049409} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 58833.170748}<br>`km_sentiers_foret` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 4169.487519} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 3991.454801}<br>`densite_routes_km_km2_foret` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 7612.49992} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 7282.887028}<br>`vehicules_km_jour_foret` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 13536272.290945} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 13555956.482768} |
| `gold_commune_saison` | 24780 | 24780 | ✅ identique |  |
| `gold_commune_tourisme` | 1180 | 1180 | ✅ identique |  |
| `gold_evaluation_regles` | 18 | 18 | 🟡 écart expliqué (D-CONSO-98 + D-CONSO-123) | `commune_jours_declenches` : {'type': 'BIGINT', 'nuls': 0, 'somme': 229821.0} → {'type': 'BIGINT', 'nuls': 0, 'somme': 230029.0}<br>`fausses_alertes` : {'type': 'BIGINT', 'nuls': 0, 'somme': 229164.0} → {'type': 'BIGINT', 'nuls': 0, 'somme': 229372.0}<br>`rappel` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 8.439539} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 8.36243}<br>`charge` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 2.336995} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 2.33263}<br>`part_fausses_alertes` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 17.920769} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 17.920722} |
| `gold_feu_cause` | 5948 | 5948 | ✅ identique |  |
| `gold_indice_causalite` | 1180 | 1180 | 🟡 écart expliqué (D-CONSO-98 + D-CONSO-123) | `feux_attendus_saison` : {'type': 'DOUBLE', 'nuls': 0, 'somme': 172.903635} → {'type': 'DOUBLE', 'nuls': 0, 'somme': 172.917295} |
| `gold_mdf_jour` | 1122 | 1122 | ✅ identique |  |

0 table(s) en écart non expliqué. Un écart est expliqué quand chaque colonne en écart figure dans `docs/resultats/reference/ecarts_expliques.csv` avec l'entrée du journal de décisions qui le justifie.
