# meteo_des_forets · niveau-j1-feux

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-09 |
| Membre | Eslikdj0 |
| Sous-KPI | [meteo_des_forets](../../README.md) |
| Verdict | **retenu** |
| Commit | `ec4ad77` |
| Environnement | Python 3.12.0, DuckDB 2.0.1 |

## Question posée

Lance la vérification des indicateurs en suivant exactement le protocole de Théo (analyses_kpi/README.md et skill valider-kpi), un sous-KPI à la fois, chacun sur sa branche kpi/<dossier>, dans cet ordre : meteo_des_forets, fwi, combustibles, routes, population, interface_foret_habitation.

## Reproduire

```bash
python -m analyses_kpi.meteo_des_forets.scripts.niveau_feux --question "Lance la vérification des indicateurs en suivant exactement le protocole de Théo (analyses_kpi/README.md et skill valider-kpi), un sous-KPI à la fois, chacun sur sa branche kpi/<dossier>, dans cet ordre : meteo_des_forets, fwi, combustibles, routes, population, interface_foret_habitation."
```

Paramètres : `question=Lance la vérification des indicateurs en suivant exactement le protocole de Théo (analyses_kpi/README.md et skill valider-kpi), un sous-KPI à la fois, chacun sur sa branche kpi/<dossier>, dans cet ordre : meteo_des_forets, fwi, combustibles, routes, population, interface_foret_habitation.`, `classes=5`, `echeance=J1`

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
| monotonie_dep_33 | 1.0 |
| monotonie_dep_40 | 1.0 |
| monotonie_dep_47 | 1.0 |
| depjour_lignes | 714 |
| depjour_feux | 244 |
| depjour_rho_spearman | 0.317 |
| depjour_p_value | 0.001 |
| depjour_rapport_classe_extreme | 5.68 |
| depjour_monotonie | 1.0 |
| depjour_classes | 3 |
| depjour_effectif_min_classe | 11 |
| rho_mdf_memes_jours | 0.025 |
| ifm_lignes | 280840 |
| ifm_feux | 244 |
| ifm_rho_spearman | 0.022 |
| ifm_p_value | 0.001 |
| ifm_rapport_classe_extreme | 12.78 |
| ifm_monotonie | 1.0 |
| ifm_classes | 5 |
| ifm_effectif_min_classe | 56168 |

## Graphiques

### Feux par commune-jour selon le niveau MDF J1

![Feux par commune-jour selon le niveau MDF J1](taux-par-classe.png)

### Taux de feux par niveau MDF J1, département par département

![Taux de feux par niveau MDF J1, département par département](taux-par-niveau-departement.png)

### Comparaison : taux de feux par quintile d'IFM, mêmes commune-jours

![Comparaison : taux de feux par quintile d'IFM, mêmes commune-jours](comparaison-ifm-memes-jours.png)

## Tableaux

- [`taux-par-niveau.csv`](taux-par-niveau.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`taux-par-niveau-departement-jour.csv`](taux-par-niveau-departement-jour.csv)
- [`comparaison-ifm-taux-par-quintile.csv`](comparaison-ifm-taux-par-quintile.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 5.68 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; grain département × jour : rho 0.317, p-value 0.001, rapport 5.68, monotonie 1.0, plus petite classe 11 département-jours)
- Verdict retenu : **retenu**

<!-- justification -->
Gradient régulier dans les 3 départements (monotonie 1,0), rapport 5,7 entre niveaux 3 et 1, confirmé au grain département × jour (rho 0,32). Réserves : 2 saisons seulement (2024-2025), saut porté surtout par le passage du niveau 1 au niveau 2, niveau 3 sur 11 département-jours, niveau 4 jamais atteint ; l'IFM des mêmes jours sépare au moins aussi bien. Utile surtout pour distinguer le niveau 1 des niveaux ≥ 2, ce qui conforte la règle de référence J1 ≥ 2. Rien de fiable sur un seuil au niveau 3 avec 2 saisons.

_Relu par Eslikdj0 le 2026-12-09._
<!-- /justification -->

## Limites

- Saisons où MDF et BDIFF coexistent : 2024, 2025 seulement (README § 4) : verdict « retenu » impossible sans réserve.
- Niveau départemental : toutes les communes d'un département ont le même niveau le même jour ; la p-value au grain commune × jour surestime l'indépendance. Le test est refait au grain département × jour (chiffres préfixés depjour_).
- Comparaison sur les mêmes commune-jours (280 840 lignes) : rho MDF 0.025 contre rho IFM 0.022 ; rapport classe extrême MDF 5.68 (3 niveaux) contre IFM 12.78 (5 quintiles). Les rapports ne portent pas sur le même nombre de classes ; information pour le choix du KPI de pilotage, sans effet sur le verdict.
- IFM approché depuis SIM2 sur la maille dominante de la commune, pas l'IFM officiel.
