# Licence de diffusion de l'entrepôt

Décision D-DOC-04 du [journal](../cadrage/journal_de_decisions.md), **proposée, à valider en groupe**. Cours C9, diapositive 16 : « sous quelle licence diffuser son propre entrepôt ? À trancher, et à écrire dans le journal des décisions. »

## Proposition

| Élément | Licence |
| --- | --- |
| Code (`scripts/`, `analyses_kpi/`, `analyses_seuil/`, `app/`) | MIT (fichier [`LICENSE`](../../LICENSE)) |
| Données dérivées (Silver, Gold, `gold_indice_risque.parquet`, rapports générés) | **Licence Ouverte 2.0 (Etalab)** |
| Documentation (`docs/`, `livrables/`) | Licence Ouverte 2.0 (Etalab) |

## Raisons

- Toutes les sources intégrées sont sous Licence Ouverte (Etalab 2.0 ou fr-lo) ou sous des conditions de simple mention (BDIFF, EFFIS) : voir [`licences.md`](licences.md). La Licence Ouverte permet de combiner ces données et de rediffuser le résultat sous la même licence, en citant chaque source.
- Aucune source sous ODbL n'est intégrée : OpenStreetMap est resté « à ingérer » (D-CONSO-29). Une base dérivée d'OSM devrait être rediffusée sous ODbL (partage à l'identique).

## Mentions obligatoires lors d'une diffusion

- **BDIFF** : « Base de données sur les incendies de forêts en France (BDIFF), ministère de l'Agriculture », avec la date d'extraction.
- **EFFIS** : « © European Union, EFFIS » (à confirmer sur la page Data & services).
- **Météo-France** (SIM2, Météo des forêts), **IGN** (BD TOPO, BD Forêt, OCS GE, ADMIN EXPRESS, zonage OLD), **INSEE** (COG, populations, tourisme, logement), **SDES** (CLC), **ministère de l'Intérieur** (ISDIS), **ministère de la Transition écologique** (TMJA) : nom du producteur, nom du jeu et millésime, comme dans [`licences.md`](licences.md).

## À revoir si

- une source sous ODbL entre dans l'entrepôt (OSM, par exemple) : les tables qui en dérivent passent sous ODbL ;
- le SDIS 33 ajoute des données internes : leur diffusion dépend alors du SDIS, pas d'une licence ouverte.
