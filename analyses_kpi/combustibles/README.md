# Sous-KPI : combustibles

## 1. Hypothèse

> Plus une commune porte de végétation inflammable (forêt, conifères, pin maritime, landes, coupes récentes), plus elle compte de départs de feu.

- **Place dans le KPI de pilotage** : facteur naturel « type et quantité de combustible » (indicateur P3.2).
- **Mécanisme supposé** : les résineux et les landes brûlent plus facilement ; une forêt sans couvert (coupe rase, brûlis) laisse un combustible fin et sec.

## 2. Mesures

| Rôle | Mesure | Grain | Table | Colonnes |
| --- | --- | --- | --- | --- |
| KPI | Surfaces de forêt, conifères, pin maritime, landes, forêt sans couvert | commune | `fct_facteur_commune` | facteurs `surface_foret_m2`, `surface_coniferes_m2`, `surface_pin_maritime_m2`, `surface_lande_m2`, `surface_sans_couvert_m2` |
| KPI | Forêt brûlée depuis l'édition BD Forêt (masque EFFIS) | commune | `fct_facteur_commune` | facteur `surface_foret_brulee_m2` |
| KPI | Taux de boisement, part de conifères, part sans couvert | commune | `gold_commune_combustible` | `taux_boisement`, `part_coniferes`, `part_sans_couvert` |
| KPI | Candidats forêt par source (BD Forêt, OCS GE, CLC) | commune | `int_foret_commune_bdforet`, `int_foret_commune_ocsge`, `int_foret_commune_clc` | surfaces |
| Cible | Départs de feu de juin à septembre | commune × saison | `gold_commune_saison` | `nb_feux`, `nb_feux_naturels` |
| Normalisation | Surface de la commune | commune | `fct_facteur_commune` | facteur `surface_commune_m2` |

## 3. Critères de verdict

Critères communs ([`_commun/criteres.py`](../_commun/criteres.py)). Critère propre : tester des **parts** (surface / surface de la commune, ou / surface boisée) et pas seulement des surfaces brutes, qui mesurent surtout la taille de la commune.

## 4. Pièges connus

- BD Forêt V2 date de 2017-2018 : elle ignore les feux de 2022 (d'où le masque EFFIS) et est appliquée à 2006-2025.
- **Sous-bois et biomasse** : aucune source publique exploitable. « Forêt sans couvert » n'est qu'un proxy des coupes récentes.
- Feux et forêt brûlée : une commune qui a beaucoup brûlé a moins de forêt **après** le feu. Ne pas expliquer les feux d'avant 2022 par le masque post-2022.
- Chaque édition forestière est coupée à son département (D-CONSO, commit 3879c8d).

## 5. Scripts

Aucun pour l'instant. Le premier script se calque sur [`routes/scripts/trafic_feux.py`](../routes/scripts/trafic_feux.py) avec `donnees.facteurs("surface_foret_m2", "surface_commune_m2", …)`.

## 6. Analyses

Journal automatique : [`analyses/INDEX.md`](analyses/INDEX.md).

- **Statut du sous-KPI** : non testé.
