# Sous-KPI : routes

## 1. Hypothèse

> Plus une commune a de routes et de trafic au contact de la forêt, plus elle compte de départs de feu.

- **Place dans le KPI de pilotage** : facteur humain « infrastructures et trafic » (indicateur P4.5).
- **Mécanisme supposé** : mégots, échappements, étincelles et accidents de véhicules ; les routes donnent aussi accès à la forêt (malveillance). L'état des lieux du 8/12 relie déjà les feux accidentels aux chemins (× 1,51) et aux routes (× 1,26) en forêt.

## 2. Mesures

| Rôle | Mesure | Grain | Table | Colonnes |
| --- | --- | --- | --- | --- |
| KPI | Trafic en zone forestière | commune | `fct_facteur_commune` | facteur `vehicules_km_jour_foret` (véh·km/jour) |
| KPI | Routes revêtues, chemins, sentiers à moins de 50 m de la forêt | commune | `fct_facteur_commune` | facteurs `longueur_routes_foret_m`, `longueur_chemins_foret_m`, `longueur_sentiers_foret_m` |
| KPI | Trafic d'une route nommée (A64, A63, N10…) | section de route | `silver_tmja` | `route`, `tmja`, `millesime`, `geom` |
| KPI | Densité de routes en forêt | commune | `gold_commune_route` | `densite_routes_km_km2_foret` |
| Cible | Départs de feu de juin à septembre | commune × saison | `gold_commune_saison` | `nb_feux`, `nb_accidentels`, `nb_malveillance` |
| Normalisation | Surface boisée | commune | `fct_facteur_commune` | facteur `surface_foret_m2` |

## 3. Critères de verdict

Critères communs ([`_commun/criteres.py`](../_commun/criteres.py)). Critère propre : le lien doit aussi apparaître **à surface boisée comparable** (contrôle par classes de `surface_foret_m2`), sinon le verdict est au mieux « à creuser » : une grande commune boisée a à la fois plus de routes et plus de feux.

## 4. Pièges connus

- Le trafic (TMJA) ne couvre que le **réseau national**. Les départementales forestières n'ont pas de comptage public.
- TMJA **2019** par défaut : le millésime 2024 ne couvre pas les autoroutes concédées (38 tronçons contre 136).
- `silver_tmja.route` est au format `A0064` : les scripts comparent sans les zéros (`A64`).
- Le tampon de 50 m autour de la forêt est une hypothèse (D-CONSO, à valider avec le SDIS 33).
- Couches statiques (BD TOPO 2026, TMJA 2019) appliquées à toutes les saisons 2006-2025.
- Une route nommée traverse peu de communes : regarder l'effectif de chaque classe (`effectif_min_classe`).

## 5. Scripts

| Script | Ce qu'il teste | Paramètres utiles |
| --- | --- | --- |
| [`scripts/trafic_feux.py`](scripts/trafic_feux.py) | Trafic en zone forestière (ou TMJA d'une route) et feux par commune-saison | `--mesure trafic\|routes\|chemins\|sentiers`, `--route A64`, `--millesime 2019\|2024`, `--deps 33`, `--classes 5` |
| [`scripts/carte_routes.py`](scripts/carte_routes.py) | Cartes des routes en forêt par commune et par carreau DFCI, feux par commune | `--sortie`, `--tolerance 100` |

**Graphiques.** Pour les routes, l'équipe a choisi le 2026-12-10 des graphiques continus à la place des barres par classe : courbe de risque avec intervalle à 95 % (`outils.courbe_risque`), courbe de concentration des feux (`outils.concentration`) et carte de chaleur classes du KPI × tiers de surface boisée (`outils.chaleur_strates`). Le tableau `taux-par-classe.csv` reste produit : les critères de verdict ne changent pas. Ces graphiques et la période d'étude (`--annee-debut`, `--annee-fin`) vivent dans [`scripts/outils.py`](scripts/outils.py) : la base `_commun` ne change pas dans une branche de sous-KPI.

## 6. Analyses

Journal automatique : [`analyses/INDEX.md`](analyses/INDEX.md).

- **Statut du sous-KPI** : premières analyses le 2026-12-09 (trafic, routes, chemins, sentiers en forêt, A63, A64) ; verdicts proposés, à relire par l'équipe. Entre dans l'indice v1 comme variable `voies` (routes revêtues + chemins carrossables à moins de 50 m de la forêt, sentiers exclus) : odds ratio 1,98 quand la longueur double, avec une interaction voies × végétation (D-INDICE-8).
