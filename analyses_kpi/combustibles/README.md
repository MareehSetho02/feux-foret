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
| KPI | Forêt, conifères et pin maritime **sur pied** (édition − forêt brûlée depuis, masque EFFIS) | commune | `fct_facteur_commune` | facteurs `surface_foret_nette_m2`, `surface_coniferes_nette_m2`, `surface_pin_maritime_nette_m2` |
| KPI | Taux de boisement, part de conifères, part sans couvert (calculés **sur pied**) ; surface de l'édition et part brûlée | commune | `gold_commune_combustible` | `taux_boisement`, `part_coniferes`, `part_sans_couvert`, `surface_foret_edition_ha`, `surface_foret_brulee_ha` |
| KPI | Candidats forêt par source (BD Forêt, OCS GE, CLC) | commune | `int_foret_commune_bdforet`, `int_foret_commune_ocsge`, `int_foret_commune_clc` | surfaces |
| Cible | Départs de feu de juin à septembre | commune × saison | `gold_commune_saison` | `nb_feux`, `nb_feux_naturels` |
| Normalisation | Surface de la commune | commune | `fct_facteur_commune` | facteur `surface_commune_m2` |

## 3. Critères de verdict

Critères communs ([`_commun/criteres.py`](../_commun/criteres.py)). Critère propre : tester des **parts** (surface / surface de la commune, ou / surface boisée) et pas seulement des surfaces brutes, qui mesurent surtout la taille de la commune.

## 4. Pièges connus

- BD Forêt V2 date de 2017-2018 : elle ignore les feux de 2022 (d'où le masque EFFIS) et est appliquée à 2006-2025.
- **Sous-bois et biomasse** : aucune source publique exploitable. « Forêt sans couvert » n'est qu'un proxy des coupes récentes.
- **Édition ou sur pied ? (D-CONSO-123)** Les facteurs « sur pied » (`*_nette_m2`, et les taux de `gold_commune_combustible`) retirent toute la forêt brûlée depuis l'édition, y compris les feux de 2022 et de 2026 (716,7 km² au total, dont 411,3 km² en 2026). C'est la bonne mesure pour l'indice **2027**, mais pas pour expliquer les feux passés : une commune qui a beaucoup brûlé paraît moins boisée **à cause** de ses feux, ce qui fausse le lien. Pour tester l'historique 2006-2025, utiliser les surfaces de l'édition (`surface_foret_m2`, `surface_coniferes_m2`, `surface_pin_maritime_m2`, ou `surface_foret_edition_ha`), et refaire le test avec les surfaces sur pied seulement à titre de contrôle.
- Chaque édition forestière est coupée à son département (D-CONSO, commit 3879c8d).

## 5. Scripts

| Script | Ce qu'il teste | Paramètres utiles |
| --- | --- | --- |
| [`scripts/combustible_feux.py`](scripts/combustible_feux.py) | Une part de combustible (forêt de l'édition BD Forêt) et feux par commune-saison, contrôle à taille comparable | `--mesure taux_boisement\|part_coniferes\|part_pin_maritime\|taux_lande\|part_sans_couvert`, `--sur-pied` (contrôle), `--deps`, `--classes` |
| [`scripts/justification_vegetation.py`](scripts/justification_vegetation.py) | Six graphiques qui justifient le taux de végétation combustible (forêt + landes / commune) | `--annee-debut`, `--annee-fin`, `--deps` |
| [`scripts/outils.py`](scripts/outils.py) | Période d'étude et graphiques continus propres au KPI (la base `_commun` ne change pas dans une branche de sous-KPI) | — |

## 6. Analyses

Journal automatique : [`analyses/INDEX.md`](analyses/INDEX.md).

- **Statut du sous-KPI** : premières analyses le 2026-12-09 (6 fiches dans `analyses/`, voir `INDEX.md`). Verdicts proposés, à relire par l'équipe. Entre dans l'indice v1 comme variable `veg` ((forêt + landes) / surface, forêt de l'édition BD Forêt, D-INDICE-5) : odds ratio 1,16 par 10 points de végétation.
