# meteo_des_forets · niveau-j2-feux

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-09 |
| Membre | Eslikdj0 |
| Sous-KPI | [meteo_des_forets](../../README.md) |
| Verdict | **à creuser** |
| Commit | `1c3449f` |
| Environnement | Python 3.12.0, DuckDB 2.0.1 |

## Question posée

Lance la même analyse sur J2 (paramètre d'échéance), compare à J1 et montre-moi le verdict proposé avant de l'enregistrer.

## Reproduire

```bash
python -m analyses_kpi.meteo_des_forets.scripts.niveau_feux --echeance J2 --question "Lance la même analyse sur J2 (paramètre d'échéance), compare à J1 et montre-moi le verdict proposé avant de l'enregistrer."
```

Paramètres : `question=Lance la même analyse sur J2 (paramètre d'échéance), compare à J1 et montre-moi le verdict proposé avant de l'enregistrer.`, `classes=5`, `echeance=J2`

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
| lignes | 278480 |
| feux | 244 |
| rho_spearman | 0.025 |
| p_value | 0.001 |
| rapport_classe_extreme | 2.51 |
| monotonie | 0.5 |
| classes | 3 |
| effectif_min_classe | 3093 |
| rho_dep_33 | 0.029 |
| rho_dep_40 | 0.038 |
| rho_dep_47 | 0.012 |
| monotonie_dep_33 | 0.5 |
| monotonie_dep_40 | 1.0 |
| monotonie_dep_47 | 0.5 |
| depjour_lignes | 708 |
| depjour_feux | 244 |
| depjour_rho_spearman | 0.303 |
| depjour_p_value | 0.001 |
| depjour_rapport_classe_extreme | 2.51 |
| depjour_monotonie | 0.5 |
| depjour_classes | 3 |
| depjour_effectif_min_classe | 7 |
| rho_mdf_memes_jours | 0.025 |
| ifm_lignes | 278480 |
| ifm_feux | 244 |
| ifm_rho_spearman | 0.022 |
| ifm_p_value | 0.001 |
| ifm_rapport_classe_extreme | 12.56 |
| ifm_monotonie | 1.0 |
| ifm_classes | 5 |
| ifm_effectif_min_classe | 55696 |

## Graphiques

### Feux par commune-jour selon le niveau MDF J2

![Feux par commune-jour selon le niveau MDF J2](taux-par-classe.png)

### Taux de feux par niveau MDF J2, département par département

![Taux de feux par niveau MDF J2, département par département](taux-par-niveau-departement.png)

### Comparaison : taux de feux par quintile d'IFM, mêmes commune-jours

![Comparaison : taux de feux par quintile d'IFM, mêmes commune-jours](comparaison-ifm-memes-jours.png)

## Tableaux

- [`taux-par-niveau.csv`](taux-par-niveau.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`taux-par-niveau-departement-jour.csv`](taux-par-niveau-departement-jour.csv)
- [`comparaison-ifm-taux-par-quintile.csv`](comparaison-ifm-taux-par-quintile.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 0.001 < 0.05 ; rapport classe extrême 2.51 ; monotonie 0.5 ; même sens que l'ensemble dans 100% des groupes ; grain département × jour : rho 0.303, p-value 0.001, rapport 2.51, monotonie 0.5, plus petite classe 7 département-jours)
- Verdict retenu : **à creuser**

<!-- justification -->
Entre les niveaux 1 et 2, J2 sépare aussi bien que J1 (taux × 5,4 contre × 5,1). La non-monotonie et le rapport de 2,5 viennent uniquement du niveau 3 (4 feux sur 7 département-jours, effectif trop faible). J2 ≥ 2 est utilisable en pré-alerte ; le niveau 3 reste à creuser, comme pour J1. 2 saisons seulement.

_Relu par Eslikdj0 le 2026-12-09._
<!-- /justification -->

## Limites

- Saisons où MDF et BDIFF coexistent : 2024, 2025 seulement (README § 4) : verdict « retenu » impossible sans réserve.
- Niveau départemental : toutes les communes d'un département ont le même niveau le même jour ; la p-value au grain commune × jour surestime l'indépendance. Le test est refait au grain département × jour (chiffres préfixés depjour_).
- Comparaison sur les mêmes commune-jours (278 480 lignes) : rho MDF 0.025 contre rho IFM 0.022 ; rapport classe extrême MDF 2.51 (3 niveaux) contre IFM 12.56 (5 quintiles). Les rapports ne portent pas sur le même nombre de classes ; information pour le choix du KPI de pilotage, sans effet sur le verdict.
- IFM approché depuis SIM2 sur la maille dominante de la commune, pas l'IFM officiel.
