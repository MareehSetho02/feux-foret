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
```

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
| `scripts/modele/marts.py` | Gold (marts) | Tables `gold_*` dérivées de l'étoile : commune, commune × saison, commune × jour. |
| `scripts/quality/controles.py` | Qualité | Contrôles bloquants ou avertissements ; arrête le pipeline en cas d'échec. |
| `scripts/quality/non_regression.py` | Qualité | Compare chaque table `gold_*` à l'empreinte de la base précédente ; tout écart doit figurer dans `docs/resultats/reference/ecarts_expliques.csv`. |
| `scripts/analysis/indicateurs.py` | Analyse | Indicateur MDF, causes, indicateur de causalité, évaluation de règles de déclenchement. |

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
