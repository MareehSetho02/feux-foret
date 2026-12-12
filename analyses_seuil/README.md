# Calcul du seuil de déclenchement

**Question** : à partir de quelle valeur de l'indice de risque (KPI de pilotage, 0 à 100) le SDIS 33 doit-il déclencher son dispositif renforcé, pour couvrir assez de départs de feu sans mobiliser trop de communes-jours ?

Une commande donne le seuil, son évaluation et la fiche qui les justifie, pour tout indice au format ci-dessous. L'indice de pilotage est celui de [`analyses_kpi/indice`](../analyses_kpi/indice/README.md) (régression logistique sur les 5 sous-KPI, probabilité de départ × 100), exporté en `data/gold/gold_indice_risque.parquet`. Un indice **provisoire** (l'IFM converti en 0-100) reste disponible pour comparaison ; il ne fixe pas le seuil 2027.

## 1. Contrat de l'indice (à respecter par l'indice de pilotage)

| Colonne | Type | Contenu |
| --- | --- | --- |
| `code_insee` | texte | code commune 2026 (celui de `dim_commune` courante) |
| `date` | date | jour de saison (juin à septembre) |
| `indice` | nombre | entre 0 et 100, plus haut = plus de risque |

- Une ligne par commune × jour, clé `(code_insee, date)` unique, aucune valeur manquante.
- Couvrir **toutes les saisons 2006-2025** : 2006-2023 pour choisir le seuil, 2024-2025 pour l'évaluer.
- **Sans fuite du futur** : la valeur d'un jour ne doit utiliser que de l'information disponible avant ce jour (comme le combustible daté par saison, D-CONSO-123). Un indice entraîné sur 2024-2025 fausserait l'évaluation.
- Fourni comme table de l'entrepôt (`--indice table:<nom>`) ou fichier Parquet (`--indice fichier:<chemin>`). Le contrat est vérifié avant tout calcul (`indice.verifier`).

## 2. Démarche

| Étape | Ce qui est fait | Sur quelles saisons |
| --- | --- | --- |
| Calibration | Pour chaque seuil de la grille (par défaut un seuil à chaque millième de la distribution de l'indice en calibration, quelle que soit son échelle) : part des feux couverts (rappel), part des communes-jours mobilisés (charge), fausses alertes. Choix du seuil selon chaque critère. | 2006-2023 |
| Évaluation | Le seuil choisi est appliqué tel quel à des saisons jamais vues, et comparé à la règle officielle **MDF J1 ≥ 2** sur les mêmes jours, avec un intervalle de confiance (rééchantillonnage des jours). | 2024-2025 |
| Deux grains | commune × jour (grain d'évaluation du projet) et département × jour (indice moyen du département, référence demandée par la décision transversale). | les deux |
| Local | Seuil recalculé département par département, comparé au seuil commun. | les deux |
| Stabilité | Rappel et charge au seuil choisi, saison par saison. | 2006-2025 |

Un feu compte comme **couvert** si sa commune est déclenchée ce jour-là (la BDIFF ne localise les feux qu'à la commune).

## 3. Critères de choix ([`parametres.yaml`](parametres.yaml))

Fixés **avant** de lire les résultats ; les changer = un commit à part, avec sa raison, puis relancer.

| Critère | Règle | Lecture |
| --- | --- | --- |
| `rappel_cible` (**principal**, 0,7) | seuil le plus haut qui couvre au moins 70 % des feux | formulation du projet : limiter les fausses alertes sous une contrainte de détection |
| `charge_max` | seuil le plus bas qui mobilise au plus X % des communes-jours | contrainte de budget |
| `cout_k` | seuil qui minimise *communes-jours déclenchés + k × feux non couverts* | k = combien de communes-jours de dispositif « vaut » un feu manqué ; revient à déclencher une commune-jour quand sa probabilité de feu dépasse 1/k. Hypothèse de scénario, pas une donnée mesurée |
| `youden` | seuil qui maximise rappel − charge | repère neutre, sans paramètre |

**À décider en groupe** : la valeur du rappel cible, les scénarios de k, le critère principal, l'agrégation au département (`moyenne`, `max`, `p90`), et le choix final entre un seuil commun et un seuil par département.

## 4. Lancer

Depuis la racine du dépôt, avec l'environnement du dépôt :

```bash
# indice de pilotage (le Parquet n'est pas versionné : le régénérer d'abord)
.venv/Scripts/python -m analyses_kpi.indice.scripts.export_indice
.venv/Scripts/python -m analyses_seuil.calculer --indice fichier:data/gold/gold_indice_risque.parquet --question "<la demande>"

.venv/Scripts/python -m analyses_seuil.calculer --question "<la demande>"                     # indice provisoire (IFM)
.venv/Scripts/python -m analyses_seuil.calculer --indice table:<table_de_l_indice> --question "<la demande>"
```

Options : `--deps 33`, `--parametres <autre.yaml>`, `--sujet`, `--membre`, `--note "<limite propre à l'indice>"` (répétable, ajoutée à la fiche).

## 5. Sorties

`analyses/<date>_<membre>_<sujet>/` (jamais écrasé) et une ligne dans [`analyses/INDEX.md`](analyses/INDEX.md) :

| Fichier | Contenu |
| --- | --- |
| `fiche.md` | paramètres, seuil par critère, évaluation contre la MDF, seuils par département, limites, commande pour refaire |
| `seuil-rappel-charge.png` | feux couverts et communes-jours mobilisés pour chaque seuil (calibration) |
| `arbitrage.png` | feux couverts contre mobilisation, calibration et évaluation, avec le point MDF J1 ≥ 2 |
| `cout-par-scenario.png` | coût total selon le seuil, un trait par scénario de k |
| `evaluation-contre-mdf.png` | évaluation 2024-2025 au seuil proposé contre MDF J1 ≥ 2, aux deux grains |
| `stabilite-par-saison.png` | rappel et charge au seuil proposé, chaque saison |
| `*.csv` | courbes complètes, seuils par critère et par département, intervalles |

## 6. Fichiers

| Fichier | Rôle |
| --- | --- |
| [`indice.py`](indice.py) | contrat, vérification, chargement ; indice provisoire IFM 0-100 (échelle tirée de la seule calibration) |
| [`evaluation.py`](evaluation.py) | mesures d'une règle, courbe sur tous les seuils, choix selon les critères, intervalles par rééchantillonnage des jours |
| [`calculer.py`](calculer.py) | la commande : calcul, graphiques, fiche |
| [`parametres.yaml`](parametres.yaml) | hypothèses du calcul |

Lecture seule de l'entrepôt, par les briques de `analyses_kpi/_commun` (mêmes cibles « feux » que les sous-KPI).

## 7. Limites connues

- Deux saisons d'évaluation seulement, dont 2024 très calme : l'intervalle de confiance est large.
- La part de fausses alertes reste proche de 100 % à tout seuil au grain commune × jour, parce qu'un feu dans une commune un jour donné est rare. Elle sert à comparer des règles, pas à juger une règle seule.
- La règle MDF n'existe que depuis 2024 : on ne peut pas la comparer à l'indice sur la calibration.
