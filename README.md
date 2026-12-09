# Feux de forêt : entrepôt de données pour le SDIS 33

- **Projet** : `feux-foret`, entrepôt de données sur les feux de forêt pour le SDIS 33
- **Région** : Nouvelle-Aquitaine, département de la Gironde (33). Les Landes (40) et le Lot-et-Garonne (47) servent de points de comparaison au sein du massif landais.

Projet du bloc « Qualité et modélisation des données » (HETIC, M2). L'objectif est de construire un entrepôt de données sur les feux de forêt pour le SDIS de la Gironde, organisé en couches Bronze, Silver et Gold. Il doit aider à fixer le seuil de déclenchement du dispositif renforcé pour l'été 2027.

## Équipe

| Rôle | Membre |
| --- | --- |
| Chef·fe de projet | Mariam SETHO |
| Responsable sources | Dris MOUSSAOUI |
| Responsable qualité et conformité | Esli KADJO |
| Responsable pipeline et modèle | Théo SAMINADIN |

## Structure du dépôt

```
README.md
livrables/            Rendus (ajoutés par leurs branches docs/…)
  modelisation-pipeline-donnee/   Analyse de la commande, fiche d'identité des données, modèle de données
  datavisualisation-decisionnel/  Cadrage : sources prévisionnelles, stack technique, dépôt
docs/
  sources/            Indicateurs × données (catalogue des sources au § 1), revue critique
  modelisation/       UML de la super BDD, règles d'alignement
  resultats/          Rapports générés par le pipeline (qualité, indicateurs, état des lieux)
cours/                Supports et notes de cours (noms d'origine conservés)
data/                 Provenance des données (README) ; raw/, silver/, gold/, warehouse/ non versionnés
scripts/
  pipeline.py         Orchestrateur Bronze → Silver → consolidation → étoile → marts → qualité → indicateurs → non-régression
  extract/            Extraction depuis les API et portails (Bronze)
  transform/          Silver (nettoyage, alignement) et Gold (tables d'analyse)
  quality/            Contrôles qualité ISO 25012
  analysis/           Indicateurs et indicateur de causalité
  livrables/          Génération des tableaux et fiches
analyses_kpi/         Validation des sous-KPI : protocole, un dossier par sous-KPI, fiches d'analyse
.claude/skills/       Skill Claude « valider-kpi » qui applique ce protocole
.github/              Modèle de pull request
```

Ce schéma décrit l'organisation cible. Les livrables sont ajoutés par leurs propres branches.

## Ordre de lecture

1. [`analyse-de-la-commande.md`](livrables/modelisation-pipeline-donnee/analyse-de-la-commande.md) : les questions du SDIS.
2. [`docs/sources/indicateurs-x-donnees.md`](docs/sources/indicateurs-x-donnees.md) : le catalogue des sources et la correspondance entre indicateurs et données publiques.
3. [`docs/sources/revue-indicateurs.md`](docs/sources/revue-indicateurs.md) : la revue critique du document précédent.
4. [`fiche-identite-donnees.md`](livrables/modelisation-pipeline-donnee/fiche-identite-donnees.md) : la fiche d'identité des principales sources.
5. [`2026-11-20_modele-donnees.md`](livrables/modelisation-pipeline-donnee/2026-11-20_modele-donnees.md) : le modèle de données (UML, transformations, alignement).
6. [`2026-11-20_cadrage.md`](livrables/datavisualisation-decisionnel/2026-11-20_cadrage.md) : le cadrage (sources prévisionnelles, stack technique, dépôt GitHub).

## Installation

Python 3.12 ou plus récent.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # puis renseigner MF_API_KEY
```

Le fichier `.env` contient une clé d'API : il ne doit jamais être commité.

## Pipeline de données

```bash
pip install -r requirements.txt
python -m scripts.pipeline                 # toutes les étapes, dans l'ordre
python -m scripts.pipeline silver consolidation etoile marts qualite indicateurs non_regression   # sans retélécharger
python -m scripts.pipeline --frequence quotidienne      # actualise les sources quotidiennes (SIM2, MDF)
python -m scripts.pipeline --source BDIFF               # ré-extraction d'une source (saison 2026 dès publication)
python -m scripts.pipeline --source SIM2 --complet      # rechargement complet d'une source incrémentale
```

Périodicité : chaque source déclare au registre (`config/sources.yaml`) sa `periodicite`, son `mode_chargement` (complet ou incrémental avec `fenetre_recouvrement`), son `marqueur_changement` et son `seuil_actualite`. Aucune année de fin n'est fixée en dur : elle vient de la donnée disponible. La dernière date de donnée de chaque source est enregistrée dans `meta_chargement` ; `qualite.md` signale toute source au-delà de son seuil.

Un premier lancement télécharge environ 1,4 Go (BD TOPO surtout) et prend une dizaine de minutes. Les données ne sont pas versionnées ; les rapports générés le sont :
- [`docs/resultats/qualite.md`](docs/resultats/qualite.md) : contrôles qualité ISO 25012, avec mesure et seuil ;
- [`docs/resultats/indicateurs.md`](docs/resultats/indicateurs.md) : résultats des indicateurs et de l'indicateur de causalité ;
- [`docs/resultats/etat-des-lieux.md`](docs/resultats/etat-des-lieux.md) : ce qui est construit, ce qui manque, les écarts à la conception.

| Module | Couche | Rôle |
| --- | --- | --- |
| `config/sources.yaml` + `scripts/extract/bronze.py` | Bronze | Registre déclaratif des sources ; téléchargement horodaté et idempotent, manifeste (`sha256`, licence, `retrieved_at`), journal `meta_chargement`. |
| `scripts/transform/sources/<code>.py` | Silver | Un module par source, contrat de colonnes vérifié avant écriture (`docs/modelisation/correspondance_colonnes.csv`). |
| `scripts/transform/silver.py` | Silver | Une table propre par source : codes INSEE au COG 2026, Lambert 93, heure de Paris. |
| `scripts/consolidation/run.py` | Consolidation | Territoire, répartition forêt et réseau par commune, carreaux, météo (IFM), rapprochement BDIFF ↔ EFFIS ; non-perte prouvée (`meta_non_perte`). |
| `scripts/modele/etoile.py` | Gold (étoile) | Dimensions `dim_*`, faits `fct_*`, pont carreau × commune ; grains dans `docs/modelisation/matrice_bus.md`. |
| `scripts/modele/marts.py` | Gold (marts) | Tables `gold_*` dérivées de l'étoile : commune, commune × saison, commune × jour ; combustible daté par saison (`gold_commune_combustible_saison` : forêt sur pied au 1er juin, sans fuite du futur). |
| `scripts/modele/vues.py` | Gold (vues) | Vues dénormalisées `v_feu`, `v_commune_jour`, `v_niveau_mdf` (faits + libellés), exportées en Parquet pour Power BI (`data/gold/vues/`), et fonction `filtrer()`. |
| `scripts/quality/controles.py` | Qualité | Contrôles bloquants ou avertissements ; arrête le pipeline en cas d'échec. |
| `scripts/quality/non_regression.py` | Qualité | Compare chaque table `gold_*` à l'empreinte de la base précédente ; tout écart doit figurer dans `docs/resultats/reference/ecarts_expliques.csv`. |
| `scripts/quality/recette.py`, `scripts/quality/plan_branche.py` | Qualité | Recette (deux reconstructions identiques, chiffres de référence, combustible sans fuite du futur) ; contrôle du plan de la branche en tête du récapitulatif, à lancer après chaque commit. |
| `scripts/analysis/indicateurs.py` | Analyse | Indicateur MDF, causes, indicateur de causalité, évaluation de règles de déclenchement. |

### Filtrer l'entrepôt

`filtrer(table, num_dep, saison, date_debut, date_fin, cause, niveau_mdf_min, statut_source)` renvoie un DataFrame pandas lu dans une des trois vues de filtrage ; chaque argument est facultatif et accepte une valeur ou une liste.

```python
from scripts.modele.vues import filtrer

# Feux de malveillance en Gironde, saisons 2024 et 2025 (MDF publié depuis 2024), un jour de danger MDF ≥ 3
feux = filtrer("v_feu", num_dep="33", saison=[2024, 2025], cause="Malveillance", niveau_mdf_min=3)

# Communes-jours des Landes en août 2025, niveau MDF publié par une source intégrée
jours = filtrer("v_commune_jour", num_dep="40", date_debut="2025-08-01", date_fin="2025-08-31",
                statut_source="intégrée")
print(jours.groupby("niveau_mdf_j1")["nb_feux"].sum())
```

Dans Power BI, les mêmes vues se chargent depuis `data/gold/vues/v_feu.parquet`, `v_commune_jour.parquet` et `v_niveau_mdf.parquet`.

## Autres scripts

| Commande | Rôle |
| --- | --- |
| `python3 scripts/extract/meteo_forets_api.py [--dep 33]` | Interroge l'API Météo des forêts. Les résultats sont écrits dans `data/raw/AAAAMMJJ-HHMM/`. |
| `python3 scripts/livrables/generer_tableau_super_bdd.py docs/sources/indicateurs-x-donnees.md livrables/tableau-super-bdd-sdis33.xlsx` | Génère le classeur de visualisation de la super BDD. |
| `python3 scripts/livrables/remplir_fiche.py <docx_source> <docx_sortie>` | Remplit la fiche d'identité Word pour la Météo des forêts. |

La provenance des fichiers de `data/raw/` est décrite dans [`data/README.md`](data/README.md).

## Conventions

**Fichiers** : noms en minuscules, avec des tirets, sans espaces ni accents. Pour déplacer un fichier, utiliser `git mv` afin de garder son historique. Les supports de `cours/` gardent leur nom d'origine.

**Branches** : `type/sujet-court`, par exemple `docs/uml-super-bdd`. On crée une branche par livrable ou par partie, à partir de `main`. Elle vit peu de temps et elle est supprimée après le merge.

**Commits** : [Conventional Commits](https://www.conventionalcommits.org/fr/), rédigés en français, au format `type(scope): description à l'impératif` (72 caractères au plus). Un commit contient un seul changement logique.
- Types : `docs`, `feat`, `fix`, `data`, `refactor`, `chore`.
- Scopes : `cadrage`, `sources`, `uml`, `alignement`, `extract`, `transform`, `livrables`.

**Pull requests** : vers `main`, avec un titre au format des commits. Chaque PR est relue par un autre membre de l'équipe, puis fusionnée en « Squash and merge ». Le modèle [`.github/pull_request_template.md`](.github/pull_request_template.md) contient la checklist. Après chaque rendu, on pose un tag (par exemple `livrable-2026-11-20`).
