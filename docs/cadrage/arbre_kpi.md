# Arbre des KPI – déclenchement du dispositif renforcé (SDIS 33, été 2027)

Mis à jour le 2026-12-10. Ce fichier est la référence de l'arbre des KPI. Il remplace le PDF `docs/sources/Arbre_KPI_SDIS33.pdf` (version du 09/12/2026), supprimé.

## KPI de pilotage

**Indice de risque de départ de feu, calculé par commune et par carreau DFCI (2 km), avec un seuil de déclenchement du dispositif renforcé pour le SDIS 33 à l'été 2027.**

L'indice combine cinq sous-KPI d'entrée : quatre décrivent la propension locale au départ de feu (facteurs humains et territoriaux), un décrit le danger météo du jour (IFM). Il est appris sur 2006-2023.

La Météo des forêts n'entre pas dans le calcul : elle n'existe que depuis 2024. Elle sert de **référence de validation**, avec l'IFM seul : sur 2024-2025, les mêmes jours et avec la même part d'alertes, l'indice doit détecter plus de feux avec moins de fausses alertes que ces deux références.

## Arbre

```mermaid
flowchart TD
    KPI["<b>KPI de pilotage</b><br/>Indice de risque par commune et par carreau<br/>+ seuil de déclenchement (SDIS 33, été 2027)"]

    KPI --> TERR["<b>Propension locale au départ</b><br/>facteurs humains et territoriaux"]
    KPI --> METEO["<b>Danger météo</b>"]
    KPI -.-> VALID["<b>Référence de validation</b> (hors calcul)<br/>2024-2025, mêmes jours, même part d'alertes"]

    TERR --> ROUTES["<b>Routes et trafic</b><br/>km de routes revêtues et de chemins<br/>carrossables à moins de 50 m de la forêt"]
    TERR --> COMB["<b>Combustibles</b><br/>(forêt + landes) / surface de la commune"]
    TERR --> IFH["<b>Interface forêt-habitation</b><br/>bâtiments d'habitation<br/>à moins de 200 m de la forêt"]
    TERR --> POP["<b>Population</b><br/>habitants de la commune"]

    METEO --> IFM["<b>IFM (FWI)</b><br/>indice continu, chaque jour, par commune"]

    VALID --> MDF["<b>Météo des forêts</b><br/>niveau 1 à 4, département, J1 et J2<br/>(depuis 2024)"]
    VALID --> IFMREF["<b>IFM seul</b><br/>même indice, utilisé sans les autres sous-KPI"]
    VALID --> EVAL["<b>Critères de comparaison</b><br/>feux détectés, fausses alertes<br/>(déclenchement sans départ de feu)"]

    classDef pilote fill:#f0eee6,stroke:#555,color:#222
    classDef terr fill:#ecebfb,stroke:#5a4fcf,color:#2d2670
    classDef meteo fill:#e3f4ec,stroke:#2e8b57,color:#1b4d33
    classDef eval fill:#fbe9e4,stroke:#b5482f,color:#6b2414
    class KPI pilote
    class TERR,ROUTES,COMB,IFH,POP terr
    class METEO,IFM meteo
    class VALID,MDF,IFMREF,EVAL eval
```

## Définitions des sous-KPI d'entrée

| Sous-KPI | Définition | Formule | Grain | Données et table existante |
| --- | --- | --- | --- | --- |
| **Routes et trafic** | Kilomètres de routes revêtues et de chemins carrossables à moins de 50 m de la forêt, par commune. | `km_routes_foret + km_chemins_foret` (les sentiers sont exclus) | commune | BD TOPO, couche `troncon_de_route`, zone forêt + 50 m (D-CONSO-82). Table `gold_commune_route`. |
| **Combustibles** | Taux de végétation combustible : (surface de forêt + surface de landes) / surface de la commune. | `(surface_foret_ha + surface_lande_ha) / surface_commune_ha` | commune (par saison, forêt sur pied) | BD Forêt V2, couche `FORMATION_VEGETALE`, moins la forêt brûlée depuis l'édition (D-CONSO-123). Tables `gold_commune_combustible` et `gold_commune_combustible_saison`. |
| **Interface forêt-habitation** | Nombre de bâtiments d'habitation à moins de 200 m de la forêt. | nombre de bâtiments d'habitation dans la zone des OLD (200 m) | commune | BD TOPO, couche `batiment` ; zonage OLD (D-CONSO-83, `int_old_commune`) ; Pas encore de table gold. |
| **Population** | Nombre d'habitants par commune. | `population_2026` | commune | Population légale (survivance D-CONSO-75), colonne `population_2026` de `gold_commune_tourisme`. |
| **IFM (FWI)** | Indice forêt météo : indicateur continu du danger météo de départ de feu, calculé chaque jour pour chaque commune. Il part de la météo locale (température, humidité, vent, pluie) relevée sur une maille de 8 km. Plus il est élevé, plus la végétation est sèche et inflammable. | Van Wagner 1987 sur SIM2, moyenne pondérée par la surface de la commune (D-CONSO-81) | commune × jour | Météo-France SIM2 (maille 8 km). Colonne `ifm` de `fct_commune_jour` et `gold_commune_jour`. |

## Référence de validation (hors calcul)

| Référence | Définition | Grain | Données et table existante |
| --- | --- | --- | --- |
| **Météo des forêts** | Niveau officiel de danger feu de forêt publié par Météo-France, de 1 (faible) à 4 (très élevé). Il vaut pour tout le département et est annoncé la veille (J1) et l'avant-veille (J2). Publiée depuis 2024 seulement, elle ne peut pas servir à l'apprentissage (2006-2023). | département × jour | Archives Météo des forêts (data.gouv.fr). Tables `fct_niveau_mdf`, `gold_mdf_jour`. |
| **IFM seul** | Le sous-KPI IFM utilisé seul comme règle de déclenchement, sans les facteurs territoriaux. Il mesure ce que ces facteurs apportent. | commune × jour | Colonne `ifm` de `fct_commune_jour`. |

**Protocole** : sur 2024-2025, les mêmes jours et avec la même part d'alertes (même nombre de déclenchements), on compare l'indice à chaque référence.

**Critères** : feux détectés (part des départs de feu couverts par un déclenchement) et **fausses alertes** (part des déclenchements suivis d'aucun départ de feu). L'indice doit faire mieux sur les deux. Table `gold_evaluation_regles`.

## Points ouverts

- **Grain carreau** : les définitions sont données par commune. Le passage au carreau DFCI (2 km) reste à décrire pour chaque sous-KPI.

## Changements par rapport à la version du 09/12/2026

- « Indicateur de causalité » remplacé par quatre sous-KPI définis : routes et trafic, combustibles, interface forêt-habitation, population.
- IFM ajouté comme indicateur de danger météo, seul sous-KPI météo d'entrée.
- **Météo des forêts** sortie du calcul : elle devient, avec l'IFM seul, la référence de validation sur 2024-2025.
- **Malveillance** et **cause du feu avec certitude** retirées de l'arbre.
- Fausses alertes gardées hors décision, comme critère de comparaison avec les références.
