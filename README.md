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

## Résultat en bref

Le KPI de pilotage est un **indice de risque de départ de feu, par commune et par jour** de saison (1er juin – 30 septembre). C'est une régression logistique sur cinq sous-KPI : routes et chemins près de la forêt, végétation combustible, interface forêt-habitation, population et IFM du jour. Elle est apprise sur 2006-2023 et testée sur 2024-2025. Le **seuil de déclenchement retenu est 0,302** (indice ≥ 0,302, soit environ 0,3 % de probabilité de départ dans la commune ce jour-là ; D-SEUIL-12). La Météo des forêts n'entre pas dans le calcul : publiée seulement depuis 2024, elle sert de **référence de validation**. En 2024-2025, le seuil couvre 70,9 % des feux pour 11,5 % des communes-jours mobilisées, contre 52,9 % pour 17,9 % avec la règle MDF J1 ≥ 2.

- Arbre des KPI : [`docs/cadrage/arbre_kpi.md`](docs/cadrage/arbre_kpi.md)
- Indice : [`analyses_kpi/indice/`](analyses_kpi/indice/README.md) (journal § 8, D-INDICE) ; stocké dans `data/gold/gold_indice_risque.parquet`
- Seuil : [`analyses_seuil/`](analyses_seuil/README.md) (journal § 7, D-SEUIL)
- Tableau de bord Streamlit : [`app/`](app/) (journal § 9, D-APP ; [récapitulatif](docs/cadrage/recapitulatif_streamlit.md))
- Présentation finale : [`livrables/presentation-finale/feux-et-forets-presentation.pptx`](livrables/presentation-finale/feux-et-forets-presentation.pptx)

## Structure du dépôt

```
README.md
livrables/            Rendus datés (20/11) et présentation finale
  modelisation-pipeline-donnee/   Analyse de la commande, fiche d'identité des données, modèle de données
  datavisualisation-decisionnel/  Cadrage : sources prévisionnelles, stack technique, dépôt
  presentation-finale/            Présentation de soutenance et graphiques
docs/
  glossaire.md        Glossaire du projet
  cadrage/            Arbre des KPI, journal de décisions, récapitulatifs (consolidation, Streamlit)
  sources/            Indicateurs × données (catalogue des sources au § 1), revue critique
  modelisation/       UML, matrice en bus, correspondance des colonnes, règles de survivance
  gouvernance/        Dictionnaire, lignage, licences (générés), responsabilités, RGPD, licence de l'entrepôt
  resultats/          Rapports générés (qualité, recette, non-régression, indicateurs) et captures du tableau de bord
cours/                Supports et notes de cours (noms d'origine conservés)
config/sources.yaml   Registre déclaratif des sources
data/                 Provenance des données (README) ; raw/, silver/, gold/, warehouse/, app/ non versionnés
scripts/
  pipeline.py         Orchestrateur Bronze → Silver → consolidation → étoile → marts → qualité → indicateurs → non-régression → gouvernance
  extract/            Extraction depuis les API et portails (Bronze)
  transform/          Silver (nettoyage, alignement)
  consolidation/      Territoire, forêt, carreaux, météo (IFM), rapprochement BDIFF ↔ EFFIS
  modele/             Étoile, marts Gold, vues de filtrage
  quality/            Contrôles ISO 25012, recette, non-régression, plan de branche
  gouvernance/        Génération du dictionnaire, du lignage et des licences
  analysis/           Indicateurs descriptifs et règles de déclenchement (avant l'indice)
  app/                Préparation des données et captures du tableau de bord
  livrables/          Génération des tableaux et fiches
analyses_kpi/         Validation des sous-KPI (un dossier par sous-KPI, _commun, _modele) et calcul de l'indice (indice/)
analyses_seuil/       Choix du seuil de déclenchement (paramètres, fiches datées)
app/                  Tableau de bord Streamlit : Accueil, Départements, Méthode, Évaluation, Données
.claude/skills/       Skill Claude « valider-kpi » qui applique le protocole de analyses_kpi/
.github/              Modèle de pull request
```

## Ordre de lecture

1. [`analyse-de-la-commande.md`](livrables/modelisation-pipeline-donnee/analyse-de-la-commande.md) : les questions du SDIS.
2. [`docs/glossaire.md`](docs/glossaire.md) : les termes du projet.
3. [`docs/sources/indicateurs-x-donnees.md`](docs/sources/indicateurs-x-donnees.md) : le catalogue des sources et la correspondance entre indicateurs et données publiques ; [`revue-indicateurs.md`](docs/sources/revue-indicateurs.md) en est la revue critique.
4. [`fiche-identite-donnees.md`](livrables/modelisation-pipeline-donnee/fiche-identite-donnees.md) : la fiche d'identité des principales sources.
5. [`docs/cadrage/journal_de_decisions.md`](docs/cadrage/journal_de_decisions.md) : toutes les décisions, de la problématique au tableau de bord.
6. [`docs/modelisation/matrice_bus.md`](docs/modelisation/matrice_bus.md) et [`docs/cadrage/recapitulatif_consolidation.md`](docs/cadrage/recapitulatif_consolidation.md) : l'entrepôt construit (étoile, grains, consolidation).
7. [`docs/resultats/qualite.md`](docs/resultats/qualite.md), [`recette.md`](docs/resultats/recette.md) : qualité et tests de l'entrepôt.
8. [`docs/gouvernance/`](docs/gouvernance/dictionnaire.md) : dictionnaire, lignage, licences, [RGPD](docs/gouvernance/rgpd.md).
9. [`docs/cadrage/arbre_kpi.md`](docs/cadrage/arbre_kpi.md), puis [`analyses_kpi/indice/`](analyses_kpi/indice/README.md) et [`analyses_seuil/`](analyses_seuil/README.md) : le KPI, l'indice et le seuil.
10. [`docs/cadrage/recapitulatif_streamlit.md`](docs/cadrage/recapitulatif_streamlit.md) : le tableau de bord.

Les rendus du 20/11 ([`2026-11-20_modele-donnees.md`](livrables/modelisation-pipeline-donnee/2026-11-20_modele-donnees.md), [`2026-11-20_cadrage.md`](livrables/datavisualisation-decisionnel/2026-11-20_cadrage.md)) sont gardés tels quels : ils décrivent la conception de départ, pas l'état actuel.

## Livrables attendus et fichiers correspondants

Les consignes de l'UE01.A (supports de `cours/`) donnent des chemins ; le groupe en a gardé certains et en a choisi d'autres.

| Livrable attendu (cours) | Chemin demandé | Fichier du dépôt |
| --- | --- | --- |
| Analyse de la commande | `docs/analyse/commande-prenom-nom.md` | [`analyse-de-la-commande.md`](livrables/modelisation-pipeline-donnee/analyse-de-la-commande.md) (version collective) |
| Fiches de sources et inventaire | `docs/sources/fiche-*.md`, `inventaire.md` | [`fiche-identite-donnees.md`](livrables/modelisation-pipeline-donnee/fiche-identite-donnees.md) ; inventaire au § 1 de [`indicateurs-x-donnees.md`](docs/sources/indicateurs-x-donnees.md) ; registre [`config/sources.yaml`](config/sources.yaml) |
| Glossaire (8 termes au moins) | `docs/glossaire.md` | [`docs/glossaire.md`](docs/glossaire.md) |
| Matrice questions × sources | `docs/sources/matrice.md` | [`indicateurs-x-donnees.md`](docs/sources/indicateurs-x-donnees.md) |
| Journal des décisions | `docs/journal-des-decisions.md` | [`docs/cadrage/journal_de_decisions.md`](docs/cadrage/journal_de_decisions.md) |
| Qualité (C3, ISO 25012) | – | [`docs/resultats/qualite.md`](docs/resultats/qualite.md) |
| RGPD (C4) | – | [`docs/gouvernance/rgpd.md`](docs/gouvernance/rgpd.md) |
| Architecture en couches (C5), consolidation (C6) | – | [`recapitulatif_consolidation.md`](docs/cadrage/recapitulatif_consolidation.md), [`ajouter_une_source.md`](docs/modelisation/ajouter_une_source.md) |
| Étoile (C7), historisée et testée (C8) | dépôt du groupe | [`matrice_bus.md`](docs/modelisation/matrice_bus.md), [`recette.md`](docs/resultats/recette.md), [`non_regression.md`](docs/resultats/non_regression.md) |
| Gouvernance (C9) : dictionnaire, propriétaires, lignage, licences | – | [`docs/gouvernance/`](docs/gouvernance/dictionnaire.md), [`responsabilites.csv`](docs/gouvernance/responsabilites.csv), [licence de l'entrepôt](docs/gouvernance/licence_entrepot.md) |
| Soutenance | – | [`feux-et-forets-presentation.pptx`](livrables/presentation-finale/feux-et-forets-presentation.pptx) |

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
- [`docs/resultats/indicateurs.md`](docs/resultats/indicateurs.md) : indicateurs descriptifs et règles de déclenchement évaluées avant l'indice ;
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
| `scripts/analysis/indicateurs.py` | Analyse | Indicateur MDF, causes, évaluation de règles de déclenchement (`gold_evaluation_regles`). L'indice de risque est calculé à part, dans `analyses_kpi/indice/`. |
| `scripts/gouvernance/documenter.py` | Gouvernance | Régénère le dictionnaire, le lignage et les licences depuis `feux.duckdb` et le registre. |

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

## Tableau de bord

```bash
python -m analyses_kpi.indice.scripts.export_indice   # data/gold/gold_indice_risque.parquet (≈ 30 s)
python -m scripts.app.preparer                        # data/app/ depuis feux.duckdb, en lecture seule (≈ 45 s)
streamlit run app/Accueil.py
```

Cinq pages : **Accueil** (la Gironde, communes à renforcer le jour choisi), **Départements** (33, 40, 47, maille commune ou carreau DFCI, mode rétrospectif avec les feux observés), **Méthode** (ce qui fait monter le risque, l'indice et les sous-KPI), **Évaluation** (indice contre MDF J1 et IFM seul, 2024-2025) et **Données** (sources, fraîcheur, limites). Une commune est à renforcer quand son indice du jour est ≥ au seuil 0,302 ; un carreau prend l'indice maximal des communes qu'il recoupe. Détails : [`recapitulatif_streamlit.md`](docs/cadrage/recapitulatif_streamlit.md) ; captures dans [`docs/resultats/streamlit/`](docs/resultats/streamlit/) (`python -m scripts.app.captures --url <adresse>`).

## Autres scripts

| Commande | Rôle |
| --- | --- |
| `python3 scripts/extract/meteo_forets_api.py [--dep 33]` | Interroge l'API Météo des forêts. Les résultats sont écrits dans `data/raw/AAAAMMJJ-HHMM/`. |
| `python3 scripts/livrables/generer_tableau_super_bdd.py docs/sources/indicateurs-x-donnees.md livrables/tableau-super-bdd-sdis33.xlsx` | Génère le classeur de visualisation de la super BDD. |
| `python3 scripts/livrables/remplir_fiche.py <docx_source> <docx_sortie>` | Remplit la fiche d'identité Word pour la Météo des forêts. |

La provenance des fichiers de `data/raw/` est décrite dans [`data/README.md`](data/README.md).

## Conventions

**Fichiers** : noms en minuscules, avec des tirets, sans espaces ni accents. Pour déplacer un fichier, utiliser `git mv` afin de garder son historique. Les supports de `cours/` gardent leur nom d'origine.

**Branches** : `type/sujet-court`, par exemple `docs/uml-super-bdd`, ou `kpi/<sous-KPI>` pour la validation d'un sous-KPI (voir [`analyses_kpi/README.md`](analyses_kpi/README.md)). On part de `dev`, qui intègre le travail en cours ; `main` ne reçoit que `dev` à chaque rendu. Une branche vit peu de temps et elle est supprimée après le merge.

**Commits** : [Conventional Commits](https://www.conventionalcommits.org/fr/), rédigés en français, au format `type(scope): description à l'impératif` (72 caractères au plus). Un commit contient un seul changement logique.
- Types : `docs`, `feat`, `fix`, `data`, `refactor`, `chore`.
- Scopes : `cadrage`, `sources`, `uml`, `alignement`, `extract`, `transform`, `consolidation`, `modele`, `qualite`, `kpi`, `indice`, `seuil`, `app`, `gouvernance`, `livrables`.

**Pull requests** : vers `dev`, avec un titre au format des commits ; puis une PR `dev` → `main` pour chaque rendu. Chaque PR est relue par un autre membre de l'équipe, puis fusionnée par un commit de merge. Le modèle [`.github/pull_request_template.md`](.github/pull_request_template.md) contient la checklist. Après chaque rendu, on pose un tag (par exemple `livrable-2026-11-20`).

**Décisions** : tout choix qui change une donnée, une règle ou un résultat est écrit dans le [journal de décisions](docs/cadrage/journal_de_decisions.md), avec un identifiant (`D-CONSO-…`, `D-SEUIL-…`, `D-INDICE-…`, `D-APP-…`).
