# Sous-KPI : interface forêt-habitation

## 1. Hypothèse

> Plus une commune a de terrains habités au contact de la forêt, plus elle compte de départs de feu, en particulier d'origine humaine involontaire.

- **Place dans le KPI de pilotage** : facteur humain « interface forêt-habitat » (indicateur P4.4).
- **Mécanisme supposé** : travaux, brûlages, barbecues et jardins au contact du combustible ; c'est aussi là que les obligations de débroussaillement s'appliquent.

## 2. Mesures

| Rôle | Mesure | Grain | Table | Colonnes |
| --- | --- | --- | --- | --- |
| KPI | Surface soumise aux obligations légales de débroussaillement (terrains à moins de 200 m des bois et landes) | commune | `fct_facteur_commune` | facteur `surface_old_m2` |
| KPI | Zonage OLD détaillé | zone | `silver_zone_old` | `surface_m2`, `date_integration`, `geom` |
| Croisement | Population, résidences secondaires | commune | `fct_facteur_commune` | facteurs `population`, `residences_secondaires` |
| Cible | Feux involontaires de particuliers, tous feux | commune × saison | `gold_commune_saison` | `nb_involontaires_particulier`, `nb_feux` |
| Normalisation | Surface de la commune, surface boisée | commune | `fct_facteur_commune` | `surface_commune_m2`, `surface_foret_m2` |

## 3. Critères de verdict

Critères communs ([`_commun/criteres.py`](../_commun/criteres.py)). Critère propre : comparer avec le seul taux de boisement. Si `surface_old_m2` n'apporte rien de plus que `surface_foret_m2` (même gradient), le verdict est « à creuser » : le KPI doublonnerait les combustibles.

## 4. Pièges connus

- Le zonage OLD mesure une **obligation**, pas la présence réelle de maisons ni la conformité du débroussaillement (aucune source publique de conformité).
- Le bâti (BD TOPO bâtiments) n'est pas ingéré : l'interface est approchée par le zonage OLD, faute de mieux. Un indicateur « bâtiments à moins de 200 m de la forêt » demanderait une nouvelle source (`docs/modelisation/ajouter_une_source.md`).
- Zonage 2026 appliqué à toutes les saisons.
- 56 % des causes sont inconnues : la cible « involontaires de particuliers » sous-estime la réalité.

## 5. Scripts

| Script | Ce qu'il teste | Paramètres utiles |
| --- | --- | --- |
| [`scripts/old_feux.py`](scripts/old_feux.py) | Surface soumise au débroussaillement (part ou surface) et feux par commune, comparée au boisement (critère § 3) | `--mesure part_old\|surface_old`, `--cible nb_feux\|nb_involontaires_particulier`, `--deps 33`, `--classes 5` |

## 6. Analyses

Journal automatique : [`analyses/INDEX.md`](analyses/INDEX.md).

- **Statut du sous-KPI** : analysé le 2026-12-10 (Mariam, verdict proposé « à creuser », à relire). Entre dans l'indice v1 comme variable `bat` (bâtiments d'habitation à moins de 200 m de la forêt, comptés par `indice/scripts/batiments_interface.py`, D-INDICE-6) : odds ratio 1,04 quand le nombre de bâtiments double, à autres facteurs égaux (IC 95 % 1,02 – 1,07 ; [odds-ratios.csv](../indice/analyses/2026-12-10_theo-saminadin_regression-logistique/odds-ratios.csv)).
