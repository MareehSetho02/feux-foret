# Sous-KPI : population

## 1. Hypothèse

> Plus une commune accueille de monde en été (habitants et touristes), plus elle compte de départs de feu.

- **Place dans le KPI de pilotage** : facteur humain « pression de population et tourisme » (indicateur P4.2).
- **Mécanisme supposé** : plus de présence humaine près de la forêt, donc plus d'imprudences et d'occasions. L'état des lieux du 8/12 relie déjà les feux involontaires de particuliers à la capacité touristique (× 1,26).

## 2. Mesures

| Rôle | Mesure | Grain | Table | Colonnes |
| --- | --- | --- | --- | --- |
| KPI | Population légale | commune | `fct_facteur_commune` | facteur `population` |
| KPI | Hébergements touristiques | commune | `fct_facteur_commune` | facteurs `chambres_hotel`, `emplacements_camping`, `lits_autres_hebergements`, `residences_secondaires` |
| KPI | Capacité en lits, taux de fonction touristique, population estivale maximale | commune | `gold_commune_tourisme` | `capacite_touristique_lits`, `taux_fonction_touristique`, `population_estivale_max` |
| Cible | Départs de feu de juin à septembre | commune × saison | `gold_commune_saison` | `nb_feux`, `nb_involontaires_particulier` |
| Calendrier | Week-ends, jours fériés, vacances | jour | `dim_date` | `est_weekend`, `est_ferie`, vacances zone A |
| Normalisation | Surface boisée | commune | `fct_facteur_commune` | facteur `surface_foret_m2` |

## 3. Critères de verdict

Critères communs ([`_commun/criteres.py`](../_commun/criteres.py)). Critère propre : la population brute est corrélée à la taille de la commune ; tester aussi une densité (population / surface) ou la capacité touristique rapportée à la population.

## 4. Pièges connus

- Conversions en lits : hôtel × 2, camping × 3, résidence secondaire × 5 (conventions INSEE/CRT, hypothèse).
- Population et hébergements sont des photos (2023, 2025) appliquées à 2006-2025 ; aucune fréquentation journalière.
- Les villes très peuplées (Bordeaux) ont peu de forêt : l'effet population peut s'inverser si l'on ne contrôle pas le boisement.

## 5. Scripts

| Script | Ce qu'il teste | Paramètres utiles |
| --- | --- | --- |
| [`scripts/population_feux.py`](scripts/population_feux.py) | Feux et population présente par département et par mois, part des habitants et des feux selon la taille de la commune, carte densité et feux, taux par classe de densité | `--annees 2024 2025`, `--deps 33`, `--classes 5` |

## 6. Analyses

Journal automatique : [`analyses/INDEX.md`](analyses/INDEX.md).

- **Statut du sous-KPI** : analysé le 2026-12-10 (Mariam, verdict proposé « à creuser », à relire). Entre dans l'indice v1 comme variable `pop` (log2 des habitants 2026) : odds ratio 1,14 quand la population double, à autres facteurs égaux (IC 95 % 1,11 – 1,17 ; [odds-ratios.csv](../indice/analyses/2026-12-10_theo-saminadin_regression-logistique/odds-ratios.csv)).
