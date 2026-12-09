# fwi · ifm-feux

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-09 |
| Membre | Eslikdj0 |
| Sous-KPI | [fwi](../../README.md) |
| Verdict | **retenu** |
| Commit | `93daac7` |
| Environnement | Python 3.12.0, DuckDB 2.0.1 |

## Question posée

Ensuite : commit, régénération de visualisation.pdf, puis passage au FWI selon le protocole, en m'attendant pour le verdict.

## Reproduire

```bash
python -m analyses_kpi.fwi.scripts.ifm_feux --question "Ensuite : commit, régénération de visualisation.pdf, puis passage au FWI selon le protocole, en m'attendant pour le verdict."
```

Paramètres : `question=Ensuite : commit, régénération de visualisation.pdf, puis passage au FWI selon le protocole, en m'attendant pour le verdict.`, `classes=5`, `indice=ifm`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_commune_jour` | 3 023 160 |
| `dim_commune` | 1 203 |
| `dim_date` | 8 036 |
| `gold_feu_cause` | 5 948 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 2879200 |
| feux | 3925 |
| rho_spearman | 0.018 |
| p_value | 0.001 |
| rapport_classe_extreme | 4.91 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 575840 |
| rho_dep_33 | 0.024 |
| rho_dep_40 | 0.018 |
| rho_dep_47 | 0.013 |
| rapport_dep_33 | 6.25 |
| rapport_dep_40 | 3.51 |
| rapport_dep_47 | 8.5 |
| monotonie_dep_33 | 1.0 |
| monotonie_dep_40 | 1.0 |
| monotonie_dep_47 | 1.0 |
| part_saisons_meme_sens | 1.0 |
| part_saisons_monotonie_1 | 0.35 |

## Graphiques

### Feux par commune-jour selon les quintiles de l'IFM (SIM2)

![Feux par commune-jour selon les quintiles de l'IFM (SIM2)](taux-par-classe.png)

### Taux de feux par quintile d'IFM (SIM2), département par département

![Taux de feux par quintile d'IFM (SIM2), département par département](taux-par-classe-departement.png)

### Rapport classe extrême par saison (orange : monotonie 1 ; gris : gradient irrégulier ; tirets : seuil 3)

![Rapport classe extrême par saison (orange : monotonie 1 ; gris : gradient irrégulier ; tirets : seuil 3)](stabilite-par-saison.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-saison.csv`](resume-par-saison.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 4.91 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; critère durci (rapport ≥ 3 et monotonie = 1) tenu dans 33 oui, 40 oui, 47 oui ; stabilité : même sens dans 100% des saisons, gradient parfait (monotonie 1) dans 35% des saisons)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- IFM approché (formules canadiennes sur SIM2, maille 8 km), pas l'IFM officiel EWDS/EFFIS ; saisons 2006-2025, juin à septembre.
- Jours successifs corrélés : la p-value par permutation est optimiste ; le verdict s'appuie sur la stabilité par département et par saison.
