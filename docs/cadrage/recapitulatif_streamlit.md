# Récapitulatif : tableau de bord Streamlit (branche `feat/streamlit`)

## Plan de la branche

Mis à jour dans chaque commit de la branche (D-CONSO-126, D-APP-01). Contrôle : `python -m scripts.quality.plan_branche` après chaque commit.

- **Étape en cours** : interface recentrée sur le SDIS 33 sur `feat/streamlit-sdis` (D-APP-31 à D-APP-36) ; priorité 2 de l'audit, points 2 et 3 : saison rejouée avec les feux observés (D-APP-37) et historique des feux dans la fiche (D-APP-38).
- **Dernier commit** : « fix(app): points des feux lisibles, capture de l'historique en fiche » (commit précédent : 84d2338, saison rejouée et historique des feux).
- **Étapes restantes** :
  1. re-préparer les données (`indice_moyen`, points des communes `lon`, `lat`), refaire les captures (`python -m scripts.app.captures`), puis pousser avec l'accord de Théo ;
  1 ter. passage sur `dev` : statuts des README de `analyses_kpi/<kpi>/` (« non testé », « à relire »), puis `statut` de `config.yaml` (D-APP-36) ;
  1 bis. priorité 2 de l'audit, reste : curseur de seuil (`courbe-evaluation.csv`) ; règle `surface` des carreaux (abandon proposé : la règle `max` reste) ;
  2. si le groupe change de seuil, seul `app/config.yaml` change (`seuil_fixe`, `seuil_defaut`) ;
  3. évaluation au grain département × jour, quand un fichier de `dev` la fournira.
- **Points bloqués** :
  - indice v1 et seuil fixé validés en groupe (D-APP-23) ; le seuil reste à présenter au SDIS ;
  - au seuil fixé 0,302, 23 communes de Gironde et 23 des Landes sont en alerte chaque jour de 2025 (18 et 14 au seuil 10 %) : la décision départementale est OUI les 122 jours de 2025 dans ces deux départements, 110 jours sur 122 en Lot-et-Garonne (D-APP-16, D-APP-20) ;
  - l'indice s'arrête au 30/09/2025 : sans IFM futur, la décision de demain est « Indéterminée » ;
  - BDIFF 2026 non publiée : l'historique des feux s'arrête en 2025 (D-CONSO-121).

## 1. Objet

Tableau de bord du risque de feux de forêt pour deux publics :

- **décideur du SDIS 33** : bandeau « Déclencher le dispositif renforcé : OUI / NON » et carte d'un département, en lecture simple ;
- **équipe et jury** : pages analytiques (indicateurs, évaluation, données).

Le KPI de pilotage est l'**indice de risque de départ de feu** par commune et par jour (`analyses_kpi/indice`, PR #16), affiché tel quel, jamais recalculé : `data/gold/gold_indice_risque.parquet`, seuils, odds ratios et comparaison de la fiche du 10/12/2026. Chaque page porte la mention « Indice v1 du 10/12/2026, verdict retenu, validé en groupe » (D-APP-23). Les pages Indicateurs et Évaluation suivent l'**arbre des KPI du 10/12/2026** (`docs/cadrage/arbre_kpi.md`) et les analyses présentes dans `dev` : chaque texte est recopié mot pour mot de son fichier source, cité dans `app/config.yaml` (D-APP-11, D-APP-12, D-APP-15).

## 2. Lancer

```bash
pip install -r requirements.txt
python -m analyses_kpi.indice.scripts.export_indice   # data/gold/gold_indice_risque.parquet, ≈ 30 s
python -m scripts.app.preparer        # data/app/ depuis feux.duckdb (lecture seule), ≈ 45 s
streamlit run app/Accueil.py
```

`python -m scripts.app.preparer --sans-couches` saute les couches EFFIS, OLD et forêt. La préparation vérifie aussi `app/config.yaml` contre le dépôt (textes cités, graphiques présents, verdict de la fiche, colonnes des CSV de l'indice) et s'arrête sinon (D-APP-12, D-APP-15). Les données préparées (`data/app/`, non versionnées) se régénèrent.

## 3. Structure

| Fichier | Rôle |
| --- | --- |
| `app/config.yaml` | Source, mentions, indice (fichiers de `analyses_kpi/indice`, seuil par défaut, règle des carreaux, sous-KPI de la fiche, textes et graphiques cités), groupes de l'arbre, éléments (définition, formule, grain, données, statut, INDEX.md, graphiques), éléments retirés, protocole d'évaluation, limites |
| `app/Accueil.py` | La Gironde en grand, carreaux DFCI par défaut |
| `app/pages/2_Départements.py` | Choix du département (33, 40, 47) et de la maille |
| `app/pages/3_Méthode.py` | « Ce qui fait monter le risque » (odds ratios en phrases), l'indice de risque (textes, seuil fixé ; détail du modèle replié) ; puis les éléments de l'arbre groupés par branche (D-APP-33) |
| `app/pages/4_Évaluation.py` | Protocole de l'arbre ; indice, MDF J1 et IFM seul à part d'alertes égale (ensemble et par département) ; seuil fixé (évaluation 2024-2025 contre MDF J1 ≥ 2, par département) ; seuils candidats |
| `app/pages/5_Données.py` | Sources, fraîcheur (registre et `meta_chargement`), limites connues et limites de l'indice |
| `app/composants/` | `chargement` (données en cache, classes et zones), `filtres` (date, seuil, département, maille, couches), `bandeau` (KPI de décision), `carte` (carte et fiche d'une zone), `liste` (communes à renforcer), `feux_observes` (saison rejouée, historique des feux), `vue_carte` |
| `scripts/app/preparer.py` | Prépare `data/app/` : contours, indice commune × jour, entrées du modèle par commune et leurs rangs, MDF, IFM, feux, couches, sources ; vérifie `config.yaml` et les sorties de l'indice (`indice.json`) |
| `scripts/app/captures.py` | Captures d'écran de chaque page, fiches d'un carreau et d'une commune comprises (Playwright) |
| `scripts/outils/eveil.py` | Empêche la mise en veille pendant une tâche longue |

## 4. Indice, seuil et décision

- **Indice** (D-APP-15) : probabilité de départ de feu × 100, par commune et par jour de saison (1er juin – 30 septembre), 2006-2025 ; régression logistique apprise sur 2006-2023 (2024-2025 : prévisions hors échantillon).
- **Zone en alerte** (D-APP-16, D-APP-20) : indice du jour ≥ au seuil choisi. Par défaut, le **seuil fixé 0,302** de `analyses_seuil` (D-SEUIL-12 : le plus haut qui couvre au moins 70 % des feux de 2006-2023 ; en 2024-2025, 70,9 % des feux couverts pour 11,5 % des communes-jours en alerte, contre 52,9 % / 17,9 % pour MDF J1 ≥ 2), « à valider en groupe ». En alternative, les 4 pistes de `seuils.csv` (5 % : 0,64 ; 10 % : 0,36 ; 15 % : 0,22 ; 20 % : 0,14 ; part des communes-jours d'apprentissage mises en alerte).
- **Déclencher** : OUI s'il existe au moins une zone en alerte ; « Indéterminé » sans indice (après le 30/09/2025 ou hors saison), avec le bouton « Dernier jour disponible ». En rétrospectif : jours où l'on aurait déclenché, zones en alerte au moins un jour, indice maximal de la période.
- **Carte** : 5 classes selon le seuil dépassé (sous 20 %, ≥ 20 %, ≥ 15 %, ≥ 10 %, ≥ 5 %), zones en alerte cerclées de noir. **Carreau DFCI** : indice maximal des communes qu'il recoupe (`indice.carreau: max`) ; variante `surface`.
- **Fiche d'une zone** (D-APP-17) : niveau 1, KPI de décision ; niveau 2, propension locale (4 sous-KPI tels que le modèle les lit, odds ratio, rang parmi 1 180 communes), danger météo (IFM et son odds ratio), référence de validation (MDF J1 et J2, hors indice). Pour un carreau, la commune qui lui donne sa valeur.

## 5. Vérifications (critères d'acceptation)

Serveur lancé en local, pages pilotées par `streamlit.testing` et par Playwright.

| Critère | Résultat |
| --- | --- |
| 1. Préparation | `python -m scripts.app.preparer` : indice 2 879 200 communes-jours (2006-06-01 → 2025-09-30), entrées du modèle 23 600 lignes, 4 seuils, 7 odds ratios, 24 comparaisons, 22 chiffres de la fiche ; 31 analyses, 34 graphiques et tous les textes vérifiés |
| 2. Bandeau, deux modes | Le 12/08/2025 en Gironde : OUI, 75 / 534 communes en alerte au seuil 10 % (51, 107 et 144 aux seuils 5, 15 et 20 %), 1 557 / 2 805 carreaux, indice maximal 4,17 (Lacanau), MDF J1 2 et J2 2 en référence. Demain (11/12/2026) : « Indéterminé : indice disponible jusqu'au 30/09/2025 ». Rétrospectif Gironde 2025 : 122 jours déclenchés sur 122, 203 / 534 communes, maximum 6,51 (La Teste-de-Buch) |
| 3. Fiche d'une zone | Commune et carreau, deux modes : niveaux 1 et 2 affichés ; Lacanau le 12/08/2025 : voies 985,3 km (rang 1 / 1 180), végétation 84,2 %, 5 549 habitations en zone OLD, 5 739 habitants, IFM 15,9 |
| 4. Évaluation | Rappels à part d'alertes égale à MDF J1 ≥ 2 : MDF 53 %, IFM seul 44 %, indice 81 %, identiques à la fiche |
| 5. Pages | Les 5 pages se chargent sans exception |
| 6. Captures | 15 captures dans `docs/resultats/streamlit/` (01 accueil, 02 carreaux, 03 fiche d'un carreau, 04 fiche d'une commune, 04b historique des feux en fiche, 05 départements et couches, 06 rétrospectif avec feux observés, 06b feux de la période, 07 à 10 méthode, 11 évaluation, 12 données), par `python -m scripts.app.captures` |

## 6. Points d'attention

- **Décision départementale** : au seuil fixé 0,302, 23 communes de Gironde et 23 des Landes sont en alerte chacun des 122 jours de 2025 ; au seuil 10 %, 18 communes de Gironde et 14 des Landes ont un indice au-dessus du seuil chacun des 122 jours de 2025 (Morcenx-la-Nouvelle ne descend pas sous 0,52) : « au moins une zone en alerte » donne OUI tous les jours. Le seuil, ou la règle de passage de la commune au département, reste à arbitrer.
- **Règle « indice maximal » pour les carreaux** : un carreau qui touche une seule commune en alerte est en alerte (1 557 carreaux sur 2 805 en Gironde le 12/08/2025, contre 75 communes sur 534). C'est la règle demandée ; la variante `carreau: surface` est prévue dans `config.yaml`.
- **Seuil de `analyses_seuil`** (PR #17, 0,302) : seuil par défaut depuis D-APP-20. Le 12/08/2025 en Gironde, 83 communes sur 534 sont en alerte (75 au seuil 10 %). La carte garde ses 5 classes tirées de `seuils.csv` : 0,302 tombe entre les pistes 10 % (0,36) et 15 % (0,22), les zones en alerte restent cerclées selon le seuil choisi.
- **Fuite du futur** (fiche) : routes, population et zonage OLD figés à 2026 pour toutes les saisons ; forêt de l'édition BD Forêt.
- **Évaluation** : l'ancien tableau `docs/resultats/indicateurs.md` § 4 reste dans un dépliant ; sa « classe » est celle de l'indicateur de causalité.
- **Fraîcheur** : « Dernier passage » est le dernier passage du pipeline (reconstruction), pas un nouveau téléchargement.
