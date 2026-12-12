# meteo_des_forets · bilan-j1-2024-2025

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Dris |
| Sous-KPI | [meteo_des_forets](../../README.md) |
| Verdict | **retenu** |
| Commit | `ff2b4b6` |
| Environnement | Python 3.12.7, DuckDB 2.0.1 |

## Question posée

fait moi une analyse des KPI : - IFM - météo des forêts. fait le sur les années 2024 à 2025. utilise tout type de graphique qui te semble pertinant pour justfier ces graphique. utilise des graphe plus factuel et simple a comprendre tout en resstant pertinent

## Reproduire

```bash
python -m analyses_kpi.meteo_des_forets.scripts.bilan_saisons --annees 2024 2025 --question "fait moi une analyse des KPI : - IFM - météo des forêts. fait le sur les années 2024 à 2025. utilise tout type de graphique qui te semble pertinant pour justfier ces graphique. utilise des graphe plus factuel et simple a comprendre tout en resstant pertinent"
```

Paramètres : `question=fait moi une analyse des KPI : - IFM - météo des forêts. fait le sur les années 2024 à 2025. utilise tout type de graphique qui te semble pertinant pour justfier ces graphique. utilise des graphe plus factuel et simple a comprendre tout en resstant pertinent`, `classes=5`, `echeance=J1`, `annees=[2024, 2025]`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_commune_jour` | 3 023 160 |
| `dim_commune` | 1 203 |
| `dim_date` | 8 036 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 280840 |
| feux | 244 |
| rho_spearman | 0.025 |
| p_value | 0.001 |
| rapport_classe_extreme | 5.68 |
| monotonie | 1.0 |
| classes | 3 |
| effectif_min_classe | 4592 |
| rho_dep_33 | 0.028 |
| rho_dep_40 | 0.037 |
| rho_dep_47 | 0.013 |
| rapport_dep_33 | 6.1 |
| rapport_dep_40 | 10.5 |
| rapport_dep_47 | 15.52 |
| rho_saison_2024 | 0.008 |
| rho_saison_2025 | 0.025 |
| feux_pour_1000_niveau_1 | 0.5 |
| feux_pour_1000_niveau_2 | 2.54 |
| feux_pour_1000_niveau_3 | 2.83 |
| rho_ifm_memes_jours | 0.022 |
| rapport_ifm_memes_jours | 12.78 |

## Graphiques

### Feux pour 1 000 communes-jours selon le niveau MDF J1 (étiquette du haut : part des feux)

![Feux pour 1 000 communes-jours selon le niveau MDF J1 (étiquette du haut : part des feux)](taux-par-classe.png)

### Part des commune-jours et part des feux à chaque niveau : un niveau utile porte plus de feux que de jours

![Part des commune-jours et part des feux à chaque niveau : un niveau utile porte plus de feux que de jours](part-jours-part-feux.png)

### Département-jours à chaque niveau MDF J1, saison par saison

![Département-jours à chaque niveau MDF J1, saison par saison](jours-par-niveau-saison.png)

### Calendrier : une ligne par département, couleur = niveau du jour, point = départs de feu

![Calendrier : une ligne par département, couleur = niveau du jour, point = départs de feu](calendrier-niveau-feux.png)

## Tableaux

- [`taux-par-niveau.csv`](taux-par-niveau.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-saison.csv`](resume-par-saison.csv)
- [`jours-par-niveau-saison.csv`](jours-par-niveau-saison.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 5.68 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes)
- Verdict retenu : **retenu**

<!-- justification -->
Confirmé après lecture des graphiques : 0,5 feu pour 1 000 communes-jours au niveau 1 contre 2,5 au niveau 2 ; le niveau 2 porte 48 % des feux pour 16 % des jours ; même sens dans les 3 départements et les 2 saisons. Réserve : 2 saisons seulement, niveau 3 (2 % des jours, 13 feux) à confirmer.

_Relu par Dris le 2026-12-10._
<!-- /justification -->

## Limites

- Saisons étudiées : 2024, 2025 (du 04/06 au 30/09, jours où la MDF est publiée). 1 feu(x) tombé(s) un jour sans niveau publié (début de saison) sont hors analyse.
- Deux saisons seulement, dont une calme (README § 4) : verdict « retenu » impossible sans réserve.
- Niveau départemental : toutes les communes d'un département ont le même niveau le même jour ; la p-value au grain commune × jour surestime l'indépendance (voir niveau_feux.py, grain département × jour).
- Comparaison sur les mêmes commune-jours : rho MDF 0.025 contre rho IFM 0.022 ; rapport classe extrême MDF 5.68 (3 niveaux) contre IFM 12.78 (5 quintiles). Nombres de classes différents : information, sans effet sur le verdict.
