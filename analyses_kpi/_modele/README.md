# Sous-KPI : <nom>

> Modèle à copier pour un nouveau sous-KPI : `analyses_kpi/_modele/` → `analyses_kpi/<nom_du_kpi>/`
> (nom en minuscules, sans accent ni tiret, utilisable comme module Python).
> Remplir les sections 1 à 4 **avant** la première analyse, puis commiter.

## 1. Hypothèse

Une phrase testable, avec son sens attendu.

> Plus <KPI> est élevé, plus <cible> est élevé(e).

- **Place dans le KPI de pilotage** : quel facteur de l'indice de risque ce sous-KPI représente.
- **Mécanisme supposé** : pourquoi on s'attend à ce lien (une ou deux phrases).

## 2. Mesures

| Rôle | Mesure | Grain | Table de l'entrepôt | Colonnes |
| --- | --- | --- | --- | --- |
| KPI | … | commune / commune × jour | `fct_facteur_commune` (facteur `…`) | `valeur` |
| Cible | Départs de feu de juin à septembre | commune × saison | `gold_commune_saison` | `nb_feux` |
| Normalisation | … (surface, population…) | | | |

Lecture : `analyses_kpi/_commun/donnees.py` (`facteurs()`, `feux_commune_saison()`, `feux_commune_jour()`).
Définitions et unités : [`docs/gouvernance/dictionnaire.md`](../../docs/gouvernance/dictionnaire.md).

## 3. Critères de verdict

Fixés avant l'analyse. Par défaut, les critères communs de [`_commun/criteres.py`](../_commun/criteres.py) :

| Verdict | Condition |
| --- | --- |
| **retenu** | p-value < 0,05, rapport classe extrême ≥ 1,5, monotonie ≥ 0,75, même sens dans au moins 2 départements sur 3, chaque classe ≥ 10 lignes |
| **rejeté** | p-value ≥ 0,05 ou rapport classe extrême < 1,2 |
| **à creuser** | tous les autres cas |

Critères propres à ce KPI (plus stricts uniquement) : _aucun_.

## 4. Pièges connus

- …

## 5. Scripts

| Script | Ce qu'il teste | Paramètres utiles |
| --- | --- | --- |
| `scripts/<script>.py` | … | `--…` |

## 6. Analyses

Le journal des analyses est tenu automatiquement dans [`analyses/INDEX.md`](analyses/INDEX.md).
Synthèse à jour (à réécrire quand une analyse change la conclusion) :

- **Statut du sous-KPI** : non testé.
