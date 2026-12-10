# Récapitulatif : tableau de bord Streamlit (branche `feat/streamlit`)

## Plan de la branche

Mis à jour dans chaque commit de la branche (D-CONSO-126, D-APP-01). Contrôle : `python -m scripts.quality.plan_branche` après chaque commit.

- **Étape en cours** : aucune ; `dev` fusionné après la PR #14 (sans rebase, la PR est ouverte), bandeau, Indicateurs et Évaluation alignés sur l'arbre des KPI du 10/12/2026 (D-APP-11 à D-APP-14), captures refaites.
- **Dernier commit** : « feat(app): tableau de bord aligné sur l'arbre des KPI et les analyses de dev » (commit précédent : 586e5f4, fusion de `origin/dev`).
- **Étapes restantes** :
  1. push normal de `feat/streamlit` (mise à jour de la PR vers `dev`), **sur accord de l'utilisateur** ;
  2. après la décision du groupe : indice et seuil validés à la place du score et de la règle provisoires (`app/config.yaml`, `scripts/app/preparer.py`), captures refaites (`python -m scripts.app.captures`) ;
  3. évaluation : IFM seul, indice validé et grain département × jour, à calculer.
- **Points bloqués** :
  - score et règle **provisoires** : ils attendent l'indice validé ; la règle utilise encore la MDF, devenue référence de validation dans l'arbre (D-APP-13) ;
  - population et interface forêt-habitation : retenues dans l'arbre, statut « non testé », analyse « à creuser » : à confirmer en groupe ; interface sans table gold ;
  - évaluation au grain département × jour : emplacement prévu, pas encore calculée ;
  - BDIFF 2026 non publiée : l'historique des feux s'arrête en 2025 (D-CONSO-121).

## 1. Objet

Tableau de bord du risque de feux de forêt pour deux publics :

- **décideur du SDIS 33** : bandeau « Déclencher le dispositif renforcé : OUI / NON » et carte d'un département, en lecture simple ;
- **équipe et jury** : pages analytiques (indicateurs, évaluation, données).

Les pages Indicateurs et Évaluation suivent l'**arbre des KPI du 10/12/2026** (`docs/cadrage/arbre_kpi.md`) et les analyses présentes dans `dev` : chaque texte est recopié mot pour mot de son fichier source, cité dans `app/config.yaml` (D-APP-11, D-APP-12). Le score structurel et la règle de déclenchement restent **provisoires** (D-APP-02, D-APP-03) et portent la mention « Provisoire, à valider en groupe ».

## 2. Lancer

```bash
pip install -r requirements.txt
python -m scripts.app.preparer        # data/app/ depuis feux.duckdb (lecture seule), ≈ 25 s
streamlit run app/Accueil.py
```

`python -m scripts.app.preparer --sans-couches` saute les couches EFFIS, OLD et forêt. La préparation vérifie aussi `app/config.yaml` contre le dépôt (textes cités, graphiques présents) et s'arrête sinon (D-APP-12). Les données préparées (`data/app/`, ≈ 25 Mo) ne sont pas versionnées.

## 3. Structure

| Fichier | Rôle |
| --- | --- |
| `app/config.yaml` | Source, mentions, règle et score provisoires, écart score / arbre, groupes de l'arbre, éléments (définition, formule, grain, données, statut, INDEX.md, graphiques, chacun avec son fichier source), éléments retirés, protocole d'évaluation, limites |
| `app/Accueil.py` | La Gironde en grand, carreaux DFCI par défaut |
| `app/pages/2_Departements.py` | Choix du département (33, 40, 47) et de la maille |
| `app/pages/3_Indicateurs.py` | Éléments de l'arbre groupés par branche (propension locale, danger météo, référence de validation) : définition, formule, grain, données, statut, analyses de dev ; graphiques à la demande |
| `app/pages/4_Evaluation.py` | Protocole de validation de l'arbre ; référence MDF J1 ≥ 2 au grain commune × jour (`docs/resultats/indicateurs.md` § 4) ; IFM seul, indice validé et grain département × jour à calculer |
| `app/pages/5_Donnees.py` | Sources, fraîcheur (registre et `meta_chargement`), limites connues |
| `app/composants/` | `chargement` (données en cache), `filtres`, `bandeau`, `carte`, `vue_carte` (filtres + bandeau + carte + détail) |
| `scripts/app/preparer.py` | Prépare `data/app/` : contours WGS84 simplifiés, score provisoire, MDF, IFM, feux, couches, sources, évaluation ; vérifie `config.yaml` et recopie les INDEX.md (`analyses.json`) |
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
| 2. Bandeau, deux modes, règle provisoire | Le 12/08/2025 en Gironde : OUI, MDF J1 2, J2 2, IFM médiane 10,7 (affiché « Danger météo du jour (IFM) », sans seuil depuis D-APP-14) ; MDF sous « Référence officielle Météo-France ». Le 10/07/2024 : NON, J1 1, IFM 0,6. Demain (11/12/2026) : « Indéterminé », avertissements MDF et IFM. Rétrospectif, Landes, 01/06–30/09/2025 : 20 jours déclenchés sur 119, MDF J1 max. 3, 89 feux observés |
| 3. Changement de département ou de maille | 0,3 à 0,5 s côté serveur ; 1,5 s avec les trois couches activées. Le dessin de la carte dans le navigateur s'y ajoute (WebGL) |
| 4. Groupe changé dans `config.yaml` | `population` passé de `propension` à `meteo` : « propension locale » passe de 4 à 3 éléments, « danger météo » de 1 à 2, au rechargement suivant, sans redémarrage. Fichier rétabli ensuite (identique, `cmp`) |
| 5. Captures | 11 captures dans `docs/resultats/streamlit/` (01 à 04 accueil, 05 et 06 départements, 07 à 09 indicateurs par groupe, 10 évaluation, 11 données), par `python -m scripts.app.captures` (D-APP-09) |

Les chiffres de la page Évaluation sont identiques au tableau de `docs/resultats/indicateurs.md` § 4 (18 lignes). Les textes et les 28 graphiques de `app/config.yaml` sont vérifiés contre le dépôt par `scripts/app/preparer.py` ; un essai avec une légende modifiée et un graphique absent arrête bien la préparation, avec les deux défauts listés.

## 6. Points d'attention

- **Règle « commune la plus risquée » pour les carreaux** : un carreau qui touche une seule commune de classe ≥ 4 passe au-dessus du seuil. Un jour de MDF J1 ≥ 2, une grande part des carreaux est donc au-dessus du seuil (2 077 sur 2 805 en Gironde le 12/08/2025, contre 189 communes sur 534). C'est la règle demandée ; la variante `carreau: surface` est prévue dans `config.yaml`.
- **Routes** : la longueur de routes près de la forêt vient de la BD TOPO 2026 et de la forêt d'édition, la même pour toutes les saisons ; seul le combustible est daté par saison (D-CONSO-123).
- **Évaluation** : la colonne « classe » du tableau de référence est celle de l'indicateur de causalité (`docs/resultats/indicateurs.md`), pas le score structurel provisoire de l'application.
- **Fraîcheur** : « Dernier passage » est le dernier passage du pipeline (reconstruction), pas un nouveau téléchargement.
- **Règle et arbre** : la règle provisoire utilise la MDF J1, alors que l'arbre en fait une référence de validation hors calcul ; le bandeau le dit (D-APP-13).
- **Score et arbre** : le score provisoire (boisement, conifères, routes revêtues) ne suit pas les définitions de l'arbre (forêt + landes ; routes revêtues + chemins carrossables) ; écart affiché en tête de la page Indicateurs.
- **Limites connues** (page Données) : liste inchangée depuis D-APP-04.
