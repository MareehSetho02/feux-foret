# Récapitulatif : tableau de bord Streamlit (branche `feat/streamlit`)

## Plan de la branche

Mis à jour dans chaque commit de la branche (D-CONSO-126, D-APP-01). Contrôle : `python -m scripts.quality.plan_branche` après chaque commit.

- **Étape en cours** : étape 1, outillage (maintien d'éveil, plan de la branche propre à chaque branche).
- **Dernier commit** : « chore(outils): maintien d'éveil et plan de la branche propre à chaque branche » (premier commit de la branche, créée depuis 81579df de `feat/protocole-validation-kpi`).
- **Étapes restantes** :
  1. configuration des indicateurs (`app/config.yaml`) et préparation des données (`scripts/app/preparer.py`, `data/app/`) ;
  2. application (`app/`) : accueil, départements, indicateurs, évaluation, données ;
  3. captures d'écran de chaque page (`docs/resultats/streamlit/`) ;
  4. push de `feat/streamlit`, **sur accord de l'utilisateur seulement** ;
  5. après la décision du groupe : statuts, indice et seuil validés dans `app/config.yaml`, puis grain département × jour de l'évaluation.
- **Points bloqués** :
  - indicateurs, score et règle **provisoires** : ils attendent la décision du groupe sur le rapport de décision du 10/12/2026 ;
  - évaluation au grain département × jour : emplacement prévu, pas encore calculée ;
  - BDIFF 2026 non publiée : l'historique des feux s'arrête en 2025 (D-CONSO-121).

## 1. Objet

Tableau de bord du risque de feux de forêt pour deux publics :

- **décideur du SDIS 33** : bandeau « Déclencher le dispositif renforcé : OUI / NON » et carte d'un département, en lecture simple ;
- **équipe et jury** : pages analytiques (indicateurs, évaluation, données).

Tout ce qui est affiché comme indicateur, score ou règle suit le **rapport de décision du 10/12/2026, proposition non validée** (`analyses_kpi/rapport_decision.md`), et porte la mention « Provisoire, à valider en groupe ». Après la décision du groupe, seul `app/config.yaml` change.

## 2. Lancer

```bash
pip install -r requirements.txt
python -m scripts.app.preparer        # data/app/ depuis feux.duckdb (lecture seule), ≈ 25 s
streamlit run app/Accueil.py
```

`python -m scripts.app.preparer --sans-figures` saute la copie des graphiques des branches `kpi/*` ; `--sans-couches` saute les couches EFFIS, OLD et forêt. Les données préparées (`data/app/`, ≈ 25 Mo) ne sont pas versionnées.

## 3. Structure

| Fichier | Rôle |
| --- | --- |
| `app/config.yaml` | Seul fichier à modifier après la décision : source, mention provisoire, règle, score, seuil IFM, groupes, indicateurs (rôle, statut, chiffres clés, recommandation, figures), limites |
| `app/Accueil.py` | La Gironde en grand, carreaux DFCI par défaut |
| `app/pages/2_Departements.py` | Choix du département (33, 40, 47) et de la maille |
| `app/pages/3_Indicateurs.py` | Indicateurs groupés par statut, avec rôle, chiffres clés, recommandation et numéros de figure ; figures à la demande |
| `app/pages/4_Evaluation.py` | Référence MDF J1 ≥ 2 au grain commune × jour (`docs/resultats/indicateurs.md` § 4) ; grain département × jour prévu |
| `app/pages/5_Donnees.py` | Sources, fraîcheur (registre et `meta_chargement`), limites connues |
| `app/composants/` | `chargement` (données en cache), `filtres`, `bandeau`, `carte`, `vue_carte` (filtres + bandeau + carte + détail) |
| `scripts/app/preparer.py` | Prépare `data/app/` : contours WGS84 simplifiés, score provisoire, MDF, IFM, feux, couches, sources, évaluation, figures |
| `scripts/app/captures.py` | Captures d'écran de chaque page (Playwright) |
| `scripts/outils/eveil.py` | Empêche la mise en veille pendant une tâche longue |

## 4. Règle et score provisoires

- **Score structurel provisoire** (D-APP-03) : par commune et par saison, moyenne des rangs (0-1) du taux de boisement, de la part de conifères (forêt sur pied au 1er juin de la saison) et de la longueur de routes revêtues à moins de 50 m de la forêt, sur les communes des trois départements ; classes 1 à 5 par quintiles. La saison est l'année de la date choisie, bornée aux saisons préparées (2006 à 2027).
- **Zone au-dessus du seuil** (D-APP-02) : MDF J1 du département ≥ 2 **et** classe ≥ 4 (`regle.mdf_j1_min`, `regle.classe_min`).
- **Carreau DFCI** : classe de la commune la plus risquée qu'il recoupe (`regle.carreau: max`) ; variante : commune qui en couvre la plus grande part (`surface`).
- **Déclencher** : OUI s'il existe au moins une zone au-dessus du seuil ; « Indéterminé » sans MDF publiée.

## 5. Vérifications (critères d'acceptation)

Serveur lancé en local, pages pilotées par l'API agent de Streamlit et par Playwright.

| Critère | Résultat |
| --- | --- |
| 1. Démarrage, 3 départements aux 2 mailles | Les 5 pages se chargent sans exception. Le 12/08/2025 : Gironde 2 077 / 2 805 carreaux et 189 / 534 communes au-dessus du seuil ; Landes 2 319 / 2 518 et 206 / 327 ; Lot-et-Garonne 702 / 1 490 et 77 / 319 |
| 2. Bandeau, deux modes, règle provisoire | Le 12/08/2025 en Gironde : OUI, MDF J1 2, J2 2, IFM médiane 10,7 (62,7 % des communes ≥ 9,68). Le 10/07/2024 : NON, J1 1, IFM 0,6. Demain (11/12/2026) : « Indéterminé », avertissements MDF et IFM. Rétrospectif, Landes, 01/06–30/09/2025 : 20 jours déclenchés sur 119, MDF J1 max. 3, 89 feux observés |
| 3. Changement de département ou de maille | 0,3 à 0,5 s côté serveur ; 1,5 s avec les trois couches activées. Le dessin de la carte dans le navigateur s'y ajoute (WebGL) |
| 4. Statut changé dans `config.yaml` | `densite_population` passé de `ecarte` à `en_attente` : le groupe « En attente » passe de 4 à 5 indicateurs, « Écartés » de 1 à 0, au rechargement suivant, sans redémarrage. Fichier rétabli ensuite |
| 5. Captures | `docs/resultats/streamlit/`, une ou plusieurs par page |

Les chiffres de la page Évaluation sont identiques au tableau de `docs/resultats/indicateurs.md` § 4 (18 lignes). Les 39 numéros de figure de `app/config.yaml` sont vérifiés contre l'index de `visualisation.pdf` par `scripts/app/preparer.py` (arrêt en cas d'écart).

## 6. Points d'attention

- **Règle « commune la plus risquée » pour les carreaux** : un carreau qui touche une seule commune de classe ≥ 4 passe au-dessus du seuil. Un jour de MDF J1 ≥ 2, une grande part des carreaux est donc au-dessus du seuil (2 077 sur 2 805 en Gironde le 12/08/2025, contre 189 communes sur 534). C'est la règle demandée ; la variante `carreau: surface` est prévue dans `config.yaml`.
- **Routes** : la longueur de routes près de la forêt vient de la BD TOPO 2026 et de la forêt d'édition, la même pour toutes les saisons ; seul le combustible est daté par saison (D-CONSO-123).
- **Évaluation** : la colonne « classe » du tableau de référence est celle de l'indicateur de causalité (`docs/resultats/indicateurs.md`), pas le score structurel provisoire de l'application.
- **Fraîcheur** : « Dernier passage » est le dernier passage du pipeline (reconstruction), pas un nouveau téléchargement.
- **Branches `kpi/*`** : elles n'ont pas encore fusionné la base `feat/protocole-validation-kpi` qui porte la correction d'encodage (D-CONSO-127).
