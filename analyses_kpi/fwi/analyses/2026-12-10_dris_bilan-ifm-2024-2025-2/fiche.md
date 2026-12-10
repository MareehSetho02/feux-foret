# fwi · bilan-ifm-2024-2025

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Dris |
| Sous-KPI | [fwi](../../README.md) |
| Verdict | **retenu** |
| Commit | `dfef44e` |
| Environnement | Python 3.12.7, DuckDB 2.0.1 |

## Question posée

fait moi une analyse des KPI : - IFM - météo des forêts. fait le sur les années 2024 à 2025. utilise tout type de graphique qui te semble pertinant pour justfier ces graphique. utilise des graphe plus factuel et simple a comprendre tout en resstant pertinent

## Reproduire

```bash
python -m analyses_kpi.fwi.scripts.bilan_saisons --annees 2024 2025 --question "fait moi une analyse des KPI : - IFM - météo des forêts. fait le sur les années 2024 à 2025. utilise tout type de graphique qui te semble pertinant pour justfier ces graphique. utilise des graphe plus factuel et simple a comprendre tout en resstant pertinent"
```

Paramètres : `question=fait moi une analyse des KPI : - IFM - météo des forêts. fait le sur les années 2024 à 2025. utilise tout type de graphique qui te semble pertinant pour justfier ces graphique. utilise des graphe plus factuel et simple a comprendre tout en resstant pertinent`, `classes=5`, `annees=[2024, 2025]`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_commune_jour` | 3 023 160 |
| `dim_commune` | 1 203 |
| `dim_date` | 8 036 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 287920 |
| feux | 245 |
| rho_spearman | 0.022 |
| p_value | 0.001 |
| rapport_classe_extreme | 12.89 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 57584 |
| rho_dep_33 | 0.023 |
| rho_dep_40 | 0.033 |
| rho_dep_47 | 0.013 |
| rapport_dep_33 | 11.5 |
| rapport_dep_40 | 21.67 |
| rapport_dep_47 | inf |
| monotonie_dep_33 | 1.0 |
| monotonie_dep_40 | 1.0 |
| monotonie_dep_47 | 0.75 |
| rapport_saison_2024 | 5.67 |
| rapport_saison_2025 | 12.43 |
| monotonie_saison_2024 | 1.0 |
| monotonie_saison_2025 | 1.0 |
| feux_pour_1000_classe_1 | 0.16 |
| feux_pour_1000_classe_2 | 0.31 |
| feux_pour_1000_classe_3 | 0.61 |
| feux_pour_1000_classe_4 | 1.16 |
| feux_pour_1000_classe_5 | 2.01 |

## Graphiques

### Feux pour 1 000 communes-jours par quintile d'IFM (étiquette du haut : part des feux)

![Feux pour 1 000 communes-jours par quintile d'IFM (étiquette du haut : part des feux)](taux-par-classe.png)

### IFM des commune-jours avec et sans feu (boîte : moitié centrale ; moustaches : 10e-90e centile)

![IFM des commune-jours avec et sans feu (boîte : moitié centrale ; moustaches : 10e-90e centile)](ifm-jours-avec-sans-feu.png)

### IFM moyen des communes et nombre de départs de feu, mois par mois

![IFM moyen des communes et nombre de départs de feu, mois par mois](mois-par-mois.png)

### IFM moyen des communes chaque jour ; points = jours avec au moins un feu

![IFM moyen des communes chaque jour ; points = jours avec au moins un feu](chronologie-ifm-feux.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-saison.csv`](resume-par-saison.csv)
- [`ifm-feux-par-mois.csv`](ifm-feux-par-mois.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 0.001 < 0.05 ; rapport classe extrême 12.89 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; critère durci (rapport ≥ 3 et monotonie = 1) tenu dans 33 oui, 40 oui, 47 non ; critère durci non tenu dans chaque département : plafonné à « à creuser »)
- Verdict retenu : **retenu**

<!-- justification -->
Retenu par le membre, contre le verdict proposé « à creuser ». Les graphiques montrent un gradient régulier : de 0,16 à 2,0 feux pour 1 000 communes-jours du 1er au 5e quintile (×12,9), monotone dans les 2 saisons ; IFM médian deux fois plus haut les jours avec feu. Le critère durci tient en Gironde et dans les Landes ; il échoue seulement en Lot-et-Garonne, sur 12 feux (une marche inversée, monotonie 0,75), effectif trop faible pour infirmer le lien. Réserve : IFM approché sur SIM2, 2 saisons.

_Relu par Dris le 2026-12-10 (différent du verdict proposé « à creuser »)._
<!-- /justification -->

## Limites

- IFM approché (formules canadiennes sur SIM2, maille 8 km), pas l'IFM officiel EWDS/EFFIS ; saisons 2024, 2025, juin à septembre. Quintiles calculés sur ces seules saisons : leurs bornes ne valent pas seuils officiels.
- IFM calculé sur la météo observée du jour, alors que la MDF est une prévision de la veille : comparaison favorable à l'IFM.
- Jours successifs corrélés : la p-value par permutation est optimiste ; le verdict s'appuie sur la stabilité par département et par saison.
