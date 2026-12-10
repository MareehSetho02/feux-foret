# Récapitulatif : consolidation de la base `feux.duckdb`

Branche `feat/consolidation-bdd`. Mis à jour à la fin de chaque étape. Branche poussée sur origin, PR #6 ouverte vers `main`, pas encore fusionnée ; `data/raw` n'a jamais été modifié. Les décisions détaillées sont dans le [journal](journal_de_decisions.md) § 6 (D-CONSO-xx).

Dernière mise à jour : 2026-12-10, corrections de la relecture de la PR #6 (encodage des sorties, plan de la branche sans objet sur `main`).

## Plan de la branche

> **Archivé à la fusion dans main.** Ce plan décrit la branche de travail `feat/consolidation-bdd` jusqu'à sa fusion par la PR #6. Après la fusion, il ne décrit plus l'état courant de `main` : la recette affiche alors « plan de la branche : sans objet sur main » (D-CONSO-128).

Mis à jour dans chaque commit de la branche (D-CONSO-126). Contrôle sur la branche de travail : `python -m scripts.quality.plan_branche` après chaque commit ; la recette l'exécute aussi, sauf sur `main` et sur un commit de fusion.

- **Étape en cours** : aucune ; corrections de la relecture de la PR #6 faites (D-CONSO-127, D-CONSO-128), recette 12 / 12 ✅ lancée sortie redirigée sans `PYTHONIOENCODING`.
- **Dernier commit** : « test(recette): recette après la correction d'encodage, 12 vérifications conformes » (commit précédent : 3861a4a).
- **Étapes restantes** :
  1. push de `feat/consolidation-bdd` pour mettre à jour la PR #6 (branche poussée, PR #6 ouverte), sur accord de l'utilisateur ;
  2. fusion de la PR #6 dans `main`, **sur accord de l'utilisateur seulement** ;
  3. ré-extraction de la BDIFF dès publication de la saison 2026 (`python -m scripts.pipeline --source BDIFF`), puis recette.
- **Points bloqués** :
  - BDIFF 2026 non publiée (avertissement d'actualité) : la saison la plus extrême manque au modèle ; l'indice 2027 garde les antécédents 2021-2025 ;
  - EWDS et FIRMS « à ingérer » (compte requis, variables dans `.env.example`) ;
  - saisons antérieures à l'édition BD Forêt (2006-2016 en Gironde, 2006-2018 dans les Landes et le Lot-et-Garonne) : forêt d'une édition postérieure, aucune édition antérieure au registre (limite notée, D-CONSO-123) ;
  - densité de routes calculée sur la forêt d'édition (`int_zone_foret_commune`), pas sur la forêt sur pied.

## 0. Cadre fixé

| Point | Décision |
| --- | --- |
| Moteur | DuckDB 2.0.1 + extension spatial, Python (`python -m scripts.pipeline`), sans dbt |
| Couches | Bronze (fichiers bruts) → Silver (`silver_*`, une table par source) → consolidation (`int_*`) → étoile (`dim_*`, `fct_*`, `pont_*`) → marts `gold_*` |
| Grain des faits | Commune ; le carreau DFCI de 2 km passe par un pont ; un feu n'est jamais découpé |
| Périmètre | Départements 33, 40, 47 ; saison juin à septembre ; EPSG:2154 ; Europe/Paris ; surfaces en m² ; COG 2026 ; `num_dep` sur 2 caractères |
| Évolutivité | Ajouter une source = une déclaration dans `config/sources.yaml` + un module |
| Python | Environnement `.venv` du dépôt (`.venv/Scripts/python`) ; le `python` du PATH n'a ni duckdb ni yaml |

Réponses de l'utilisateur, à respecter :
- les `gold_*` restent des marts dérivés de l'étoile (mêmes noms, mêmes chiffres), avec un test de non-régression table par table ; « tout écart est expliqué dans le journal, jamais corrigé en silence » ;
- EWDS et FIRMS sont « à ingérer » (compte requis) ; `fct_detection_satellite` démarre avec EFFIS seul ; leurs variables sont dans `.env.example`, et `.env` n'est jamais commité ;
- SCD 2 à l'année, avec la date exacte pour une fusion COG hors 1er janvier (un seul cas : Mauvezin-sur-Gupie, 2003-02-03) ;
- archive complète en Bronze, Silver limité à l'emprise + 2 km ;
- la tolérance de non-perte forêt (1e-4) n'est pas modifiée.

## 1. Commits

| Commit | Étape |
| --- | --- |
| 08f5f6d | docs(triage) : statut de chaque source dans un registre unique (étape 1) |
| 2df9895 | feat(bronze) : extraction pilotée par le registre (étape 2) |
| 3aab9e9 | feat(silver) : une table par source, contrat de colonnes vérifié (étape 3) |
| 4b29f7d | feat(consolidation) : territoire, survivance, rapprochement, non-perte (étape 4) |
| 3879c8d | fix(consolidation) : chaque édition forestière coupée à son département, masque EFFIS prouvé |
| 09194b2 | feat(modele) : étoile, marts gold dérivés, non-régression expliquée (étape 5) |
| 41bf9d9 | feat(historisation) : SCD 2 contrôlé, territoire courant, millésimes (étape 6) |
| 0109c5f | feat(qualite) : contrôles génériques dérivés du schéma (étape 7) |
| 2faeab0 | feat(gouvernance) : dictionnaire, lignage et licences générés (étape 8) |
| bd97b34 | feat(evolutivite) : guide d'ajout d'une source, test d'évolutivité (étape 9) |
| 10fe80e | test(recette) : deux reconstructions complètes, base identique |
| 6fa7a02 | feat(periodicite) : chargement par périodicité, forêt sur pied, vues de filtrage (étape 10) |
| 4f0f3a6 | test(recette) : recette après l'étape 10, 9 vérifications conformes |
| de00ea9 | fix(combustible) : facteur daté par saison, sans fuite du futur (étape 10 bis) |
| 842a288 | test(recette) : recette après le combustible daté, 11 vérifications conformes |
| 6f6b5ec | docs(kpi) : arbre de KPI à jour, fausses alertes hors décision |
| 3861a4a | fix(console) : sorties UTF-8 sous Windows, plan de la branche sans objet sur main (relecture PR #6) |
| (ce commit) | test(recette) : recette après la correction d'encodage, 12 vérifications conformes |

## 2. Bronze (étape 2)

- `config/sources.yaml` : registre déclaratif unique (statut, licence, producteur, périmètre, tables Silver).
- `scripts/extract/bronze.py` + `ingest.py` :
  - téléchargement dans `<fichier>.part`, renommé seulement en cas de succès ; le `.part` est supprimé dans `finally` ;
  - curl `--retry 5 --retry-all-errors` ;
  - manifeste JSON (sha256, licence, `retrieved_at`) ; journal `meta_chargement` ;
  - code de sortie 1 en cas d'échec.
- Incident : un curl 18 avait laissé des fichiers tronqués sans manifeste. Ils ont été supprimés et l'écriture passe désormais par `.part` (D-CONSO-53).
- `.env.example` : MF_API_KEY, FIRMS_MAP_KEY, EWDS_API_URL, EWDS_API_KEY.
- `scripts/sources.py` (ancien) supprimé ; `pipeline.py` importe `bronze`.

## 3. Silver (étape 3)

- Contrat lu dans `docs/modelisation/correspondance_colonnes.csv` (193 lignes) et vérifié avant écriture : une colonne absente, un type différent ou une clé nulle ou en double empêche l'écriture de la table.
- Réconciliation : lues = insérées + rejetées + hors périmètre + agrégées ; écarts dans `rejet_<source>`.
- Particularités par source :
  - ADMIN : `silver_admin_commune`, `silver_admin_departement` (3 départements d'étude + voisins 17, 24, 32, 46, 64, 82 ; colonne `dans_etude`), `silver_emprise` (tampon) ;
  - DFCI : `.prj` lu comme EPSG:1671, réétiqueté 2154 (`ST_SetCRS`) ; 7 099 carreaux ;
  - OLD : IGNF:LAMB93 réétiqueté 2154 ; DEPT « 033 » ramené à 2 caractères ; 449 zones ;
  - CLC : 5 pages WFS réunies, doublons en rejet ; 14 246 polygones ;
  - OCS GE : 6 GPKG, géométrie `the_geom`, millésime vérifié contre le nom de fichier ; 2 623 714 polygones ;
  - BD Forêt : `id_foret`, `surface_m2 = ST_Area(ST_MakeValid(geom))` ;
  - BD TOPO : tronçons frontaliers dédoublonnés sur `cleabs` ; 61 346 copies en rejet (D-CONSO-58) ;
  - ISDIS : UNPIVOT fichier par fichier (évite un dépassement mémoire) ; séparateur de milliers « ? » accepté seulement sous la regex `^[0-9]{1,3}([?][0-9]{3})+$` ;
  - EFFIS : `CAST(FIREDATE AS TIMESTAMP)` pour les millisecondes (un feu réel de 3 202 ha était rejeté auparavant) ;
  - jours fériés : 2008-05-01 porte deux fêtes, agrégées ;
  - COG : fichier des mouvements lu en UTF-8 (pas en latin-1) ; prédicats protégés par `coalesce(…, false)` (129 lignes à code NULL révélées par la réconciliation).
- Rapport : `docs/resultats/non_regression_silver.md`.

## 4. Consolidation (étape 4 + correctif)

Ordre : territoire → forêt → réseau → carreaux → météo → rapprochement (`python -m scripts.consolidation.run [étapes]`). La table `meta_non_perte` (colonne `conforme`) prouve chaque répartition.

### 4.1 Forêt : non-perte

- Répartition générique `repartir()` avec ventilation du reste par motif : doublon d'édition voisine, hors contour – limite départementale, hors contour – littoral / estuaire, autre, écart numérique. Tolérance 1e-4.
- BD Forêt : 13 191 307 957 m² = 13 117 241 991 répartis + 74 065 967 rejetés. Détail des rejets :
  - doublon d'édition voisine 40 648 902 m² (33 : 15 618 597 ; 40 : 13 246 549 ; 47 : 11 783 756) ;
  - limite départementale 32 621 824 m² ;
  - littoral / estuaire 795 241 m² ;
  - autre 0 m².
- Recouvrement entre éditions, mesuré sur `silver_foret` (m²) :
  - débord interne : 33→40 8 896 644 ; 33→47 6 721 954 ; 40→33 8 613 216 ; 40→47 4 633 333 ; 47→33 6 740 713 ; 47→40 5 043 043 ;
  - vrai doublon : 33∩40 16 933 469 ; 33∩47 12 686 673 ; 40∩47 9 386 665 (total 39 006 807).
  - Correctif : chaque édition est coupée à son département (D-CONSO-89).
- OCS GE : 33 797 m² rejetés. CLC : 808 214 892 m² rejetés (marge de l'emprise, attendu). Masque EFFIS : 716 728 644 m² répartis, 1 120 390 m² rejetés.
- Vérifications : aucune géométrie invalide ; les contours communaux ne se chevauchent pas ; morceaux = `ST_Intersection` exacte.
- Erreur de ma part, signalée puis corrigée : j'avais annoncé un masque EFFIS de 71,8 km² au lieu de 716,7 km² (erreur de conversion). D-CONSO-74 est corrigée.

### 4.2 Entonnoir EFFIS (`docs/resultats/entonnoir_effis.md`)

Surfaces en km² : bronze 798,0 → silver 798,0 → postérieur à l'édition 779,8 → ∩ BD Forêt toutes formations 735,5 → ∩ formations « Forêt » 722,0 → masque 716,7. BDIFF « surface forêt » : 341,1. Gironde 2022 : 284,5 (EFFIS) contre 287,2 (BDIFF). Les étapes 1 à 3 sont ventilées par département du contour, les étapes 4 à 6 par département de la commune du morceau.

### 4.3 Survivance, hypothèses, rapprochement

- Les règles sont lues dans `docs/modelisation/regles_survivance.csv` (niveaux valeur et jeu ; colonne `<attribut>_source`). D-CONSO-75 à 80 : population, contour, forêt, routes, trafic, danger.
- Hypothèses :
  - IFM Van Wagner sur SIM2 (D-CONSO-81) ;
  - tampon forêt de 50 m (D-CONSO-82) ;
  - zonage OLD plutôt qu'un tampon de 200 m (D-CONSO-83) ;
  - poids touristiques (D-CONSO-84).
- Rapprochement BDIFF ↔ EFFIS (D-CONSO-86 à 88) :
  - score = 0,4 proximité + 0,35 dates + 0,25 rapport de surfaces ;
  - seuils 0,75 / 0,50, veto de surface 0,30 ;
  - blocage à 2 km + √surface et ±7 jours ;
  - affectation un pour un.
  - Résultat : 53 rapprochés, 4 en revue, 3 distincts, 69 sans candidat (dont 47 en 2026, BDIFF arrêtée en 2025). Le faux positif de Landiras (contour de 13 116 ha rapproché d'un feu de 6 ha) est corrigé par le veto.
- Carreau : non-perte forêt de 12 629 680 771,91 m².

## 5. Modèle dimensionnel (étape 5, commit 09194b2)

Fichiers : `scripts/modele/etoile.py`, `scripts/modele/marts.py`, `docs/modelisation/matrice_bus.md`, `docs/resultats/reference/ecarts_expliques.csv`, journal § 6.5 (D-CONSO-90 à 103).

| Table | Lignes | Grain |
| --- | --: | --- |
| `fct_feu` | 5 948 | un feu BDIFF (0 à `-1`) |
| `fct_niveau_mdf` | 2 226 | département × date de validité × échéance |
| `fct_meteo_maille_jour` | 3 621 360 | maille SIM2 × jour |
| `fct_detection_satellite` | 129 | un contour EFFIS (3 à `-1` : marge) |
| `fct_intervention_sdis` | 2 649 | département × année × nature × catégorie |
| `fct_facteur_commune` | 20 060 | commune 2026 × facteur (17 facteurs) |
| `fct_commune_saison` | 24 780 | commune 2026 × saison 2006-2026 |
| `fct_commune_jour` | 3 023 160 | commune 2026 × jour de saison (424 800 avec MDF publié) |
| `pont_carreau_commune` | 14 604 | intersection carreau × commune |
| dimensions | — | `dim_date` 8 036, `dim_commune` 1 203 (SCD 2), `dim_carreau` 7 100 (avec `maille_sk` ; 62 carreaux à `-1`), `dim_maille_meteo` 475, `dim_facteur` 18, `dim_source` 50, `dim_cause` 7, `dim_departement` 4 |

- Unicité de chaque clé de grain vérifiée.
- Chaque dimension a sa ligne `-1` ; `source_sk` est présent sur chaque fait.
- Numérateur et dénominateur sont stockés, jamais un ratio ; aucune jointure directe entre faits.
- `fct_feu` pointe vers la version de commune en vigueur (70 feux sur une version ancienne) ; les instantanés pointent vers le territoire 2026.
- Chiffres de référence retrouvés depuis l'étoile : 5 948 feux, dont 3 555 en Gironde ; MDF Gironde J1 2024 106/13/1, 2025 79/37/4, 2026 56/61/14.
- Toutes les non-pertes `fct_*` sont conformes.

Non-régression des marts (`docs/resultats/non_regression.md`) :
- identiques : `gold_mdf_jour`, `gold_feu_cause`, `gold_commune_saison`, `gold_commune_jour`, `gold_commune_tourisme` ;
- écarts expliqués (`ecarts_expliques.csv`) :
  - `gold_commune_combustible` (D-CONSO-96) :
    - surface commune 2 512 478,57 → 2 510 841,09 ha (contour ADMIN au lieu de la surface déclarée geo.api) ;
    - forêt 12 669,00 → 12 629,68 km² (coupe par édition −39,32 km²) ;
  - `gold_commune_route` (D-CONSO-97) :
    - routes 29 075,5 → 27 076,4 km (dédoublonnage −2 010,9 ; zone +11,8) ;
    - chemins 67 308,0 → 58 833,2 km ;
    - sentiers 4 169,5 → 3 991,5 km ;
    - véhicules·km 13 536 272 → 13 555 956 ;
  - `gold_indice_causalite` et `gold_evaluation_regles` (D-CONSO-98), par propagation : feux attendus 172,904 → 172,851 ; commune-jours déclenchés 229 821 → 230 080.
- Constat de sensibilité (D-CONSO-98) :
  - D² passe de 0,325 à 0,326 et le top 20 % reste à 79,0 ;
  - mais les coefficients par facteur bougent nettement, à cause de la colinéarité (`l_surface_foret` 1,45 → 1,08 ; `l_km_routes_foret` 1,35 → 1,58 ; `l_population` 1,32 → 1,16) ;
  - et la famille dominante de plusieurs communes du top passe de « combustible » à « routes_trafic ».
  - À rappeler dans toute restitution.
- Écarts Silver expliqués : D-CONSO-55, 58, 59, 60, 100.
- Écarts à `uml-super-bdd.md` : D-CONSO-101 (attributs Carreau sans source, tables non construites, `PassageCommune` remplacée par le SCD 2, fenêtre de rapprochement, EWDS en attente, fenêtres et parts calculées dans les marts).

Autres changements de l'étape 5 :
- `scripts/pipeline.py` : bronze → silver → consolidation → etoile → marts → qualite → indicateurs → non_regression ; chaque étape est une porte ;
- ancien `scripts/transform/gold.py` supprimé ;
- README mis à jour ;
- `indicateurs.py` joint `dim_commune` (courante) ;
- `non_regression.py` : registre des écarts expliqués, verdicts ✅ / 🟡 / ❌, sortie UTF-8 forcée (console Windows cp1252).

### 5.1 Incidents et corrections de l'étape 5

- `dim_carreau` relié à sa maille SIM2 par le centre du carreau (`maille_sk`) ; 62 carreaux de la marge littorale ou hors grille SIM2 sont à `-1`.
- Le premier passage complet du pipeline est resté bloqué plus de 1 h 40, avec 1,1 Go de mémoire libre sur 16. Silver avait fini en 4 minutes (14 h 28 → 14 h 32) ; le blocage venait de l'étape `réseau` de la consolidation : intersection de 923 709 tronçons avec les zones forêt communales, des multipolygones géants. Correction : zone découpée par le carroyage DFCI, qui donne des morceaux disjoints. L'étape passe de plus de 14 min à 2 min 19, avec un écart maximal par commune de 5,6·10⁻⁹ m (D-CONSO-102).
- `scripts.consolidation.run` ignorait silencieusement un nom d'étape mal saisi (`foret` au lieu de `forêt`) ; il le refuse désormais (code 2). Il effaçait aussi les preuves de non-perte des autres exécutions, ce qui n'est plus le cas (D-CONSO-103).
- Le rapport de non-régression tronquait la liste des colonnes en écart après 6. Il nomme désormais les colonnes non expliquées. Six colonnes cachées par cette troncature ont été ajoutées au registre : `taux_boisement`, `part_coniferes` et `part_sans_couvert` (D-CONSO-96) ; `pr_fin` et `concession` (D-CONSO-55) ; `part_pl_pct` (D-CONSO-60).
- `non_regression.py` force une sortie UTF-8 (la console Windows est en cp1252).
- Le passage complet consolidation → non-régression dure 8 min 12. La porte de non-régression a bien arrêté le pipeline sur un écart non expliqué avant la correction du registre.
- Résultat final : Gold 5 ✅ et 4 🟡 ; Silver 5 🟡 ; 0 ❌.

## 6. Historisation (étape 6)

Journal § 6.6 (D-CONSO-104 à 109) ; `docs/modelisation/matrice_bus.md` § 4.

- Contrôles bloquants ajoutés à `scripts/quality/controles.py`, tous à 0 :
  - ni chevauchement ni trou entre versions ;
  - au plus une version courante par code ;
  - courante ⇔ `valide_au` = 9999-12-31 ;
  - territoire courant = 1 180 communes ;
  - feu et détection rattachés à la version en vigueur à leur date ;
  - aucun feu perdu sur le territoire courant.
- `dim_commune` : 1 202 versions de 1 192 codes (1 192 en v1, 9 en v2, 1 en v3), dont 22 versions closes et 1 180 courantes.
- Vues `v_commune_courante`, `v_feu_courante`, `v_detection_satellite_courante` : 70 feux sur une version ancienne, tous retrouvés sur le territoire courant.
- Millésimes :
  - `dim_carreau.millesime` (2016) ;
  - `dim_commune.millesime_contour` (2026) et `contour_source` (ADMIN) ;
  - `pont_carreau_commune.millesime_carreau` et `millesime_commune` ;
  - `fct_facteur_commune.millesime` par ligne.
- Bug corrigé (D-CONSO-107) : le facteur trafic était étiqueté 2024 alors que sa valeur vient de 2019 (deux règles TMJA). Le millésime est désormais celui de la règle réellement appliquée.
- `meta_scd_attribut` : type SCD de 13 groupes d'attributs (0 figé, 1 écrasé, 2 versionné).
- Déterminisme (D-CONSO-109) : deux causes à égalité changeaient d'ordre d'une exécution à l'autre dans `indicateurs.md`. Des clés de tri secondaires corrigent le problème ; deux exécutions donnent maintenant des rapports identiques.
- Le commit de l'étape 5 contient une version d'`etoile.py` sans le code d'historisation, pour garder un commit par étape.

## 7. Qualité (étape 7)

Journal § 6.7 (D-CONSO-110 à 112).

- `scripts/quality/generiques.py` : contrôles dérivés du schéma, appliqués d'office à toute table `dim_*`, `fct_*`, `pont_*` :
  - dimension : clé unique, clé non nulle, ligne -1 présente ;
  - fait : grain déclaré (`etoile.GRAINS`) et unique ; grille complète pour les instantanés ;
  - chaque `*_sk` : non NULL, sans orpheline, part de -1 ≤ 5 % ;
  - couverture : aucune année manquante ;
  - une ligne de contrôle par entrée de `meta_non_perte`.
- Résultat : 192 contrôles (31 déclarés, dont les 23 d'origine et les 8 d'historisation ; 161 génériques), tous conformes.
- Les deux contrôles génériques ont révélé deux corrections :
  - `niveau_source_sk` et `indice_source_sk` étaient NULL sur 2 598 360 lignes ; ils valent désormais -1 (D-CONSO-112) ;
  - la part de -1 du niveau MDF n'est mesurée que sur les jours publiés, car le MDF n'existe que depuis 2024 (D-CONSO-111).
- Essai d'application automatique, sur une base en mémoire : une table `fct_nouveau` non déclarée déclenche 5 échecs (grain, NULL, deux orphelines, année manquante).
- `qualite.md` présente une synthèse par origine, puis une section par origine.

## 8. Gouvernance (étape 8)

Journal § 6.8 (D-CONSO-113 à 116). Fichiers générés dans `docs/gouvernance/` par `python -m scripts.gouvernance.documenter`, désormais étape `gouvernance` du pipeline.

- **`dictionnaire.md`** : 29 tables, 288 colonnes.
  - Par table : propriétaire, intendant, sensibilité, grain, producteur et tables lues.
  - Par colonne : type réel, définition, unité, source et colonne d'origine, règle.
  - L'origine est déduite automatiquement : tables Silver en amont × contrat Silver.
  - Une colonne non documentée arrête le pipeline. Au premier passage, 4 colonnes l'étaient, puis 0.
- **Entrées déclaratives :**
  - `definitions.csv` (166 définitions) ;
  - `responsabilites.csv` : par rôle de l'équipe, pas par personne. C'est une proposition à valider. Les indicateurs (`gold_indice_causalite`, `gold_evaluation_regles`) sont classés « interne (résultat non validé) ».
- **`lignage.md`** : relevé dans le SQL exécuté (schéma Mermaid et table complète). Trois défauts corrigés :
  - les tables temporaires coupaient le lignage (corrigé par `cadre.temp()`) ;
  - une collision de nom `_src` entre consolidation et étoile rendait EFFIS « amont » de tout (corrigé en rattachant chaque temporaire à sa connexion) ;
  - les préfixes `pont_` et `meta_` n'étaient pas détectés.
  - Le lignage des tables d'indicateurs est désormais enregistré.
- **`licences.md`** : licence, millésime, tables Silver et tables Gold dépendantes de chaque source intégrée. Les licences « à confirmer » du registre (ADMIN, EFFIS, FIRMS) sont reprises telles quelles.
- **`uml-super-bdd.md`** : encart « Implémentation » (classe de conception → table construite, statut).
- **`data/README.md`** : couches de l'entrepôt, documentation générée, registre qui fait foi.
- Passage complet consolidation → gouvernance : 8 min 40, exit 0, 192 contrôles conformes, non-régression sans écart non expliqué.

## 9. Nouvelles sources (étape 9)

Journal § 6.9 (D-CONSO-117 à 119).

- **Registre unique :** `config/sources.yaml`. Les champs obligatoires sont contrôlés par `registre.py`.
- **Guide `docs/modelisation/ajouter_une_source.md` :**
  - liste de contrôle en 8 points, chacun avec son fichier et le contrôle qui le vérifie ;
  - contrat d'un module (`DESCRIPTION`, `construire(ctx)`, écriture uniquement par `ctx.ecrire`) ;
  - règles d'évolution du schéma ;
  - insertion d'une règle de survivance à son rang.
- **Test `python -m scripts.quality.evolutivite` (environ 2 min) :**
  - source DEMO ajoutée en mémoire : registre, contrat, règle de population au rang 2 ;
  - module `scripts/transform/sources/demo_evolutivite.py` : recopie de la population RP, aucune donnée inventée ;
  - résultat : réussi. 17 / 17 tables `fct_*` et `gold_*` identiques, 192 contrôles conformes, base rendue identique après retrait.
- **Correction de l'empreinte de non-régression (D-CONSO-118).** Une même table lue deux fois donnait des sommes flottantes différentes au dernier chiffre (addition parallèle). L'identité repose désormais sur lignes + md5, et les sommes sont comparées à 10⁻⁹ près. Le premier essai du test était faussement en échec pour cette raison.

## 10. Recette (après l'étape 9, commit 10fe80e)

- `python -m scripts.quality.recette` : deux passages silver → gouvernance sans retéléchargement, en code 0 (20,8 et 26,9 min ; 48,9 min au total).
- 26 tables dim/fct/pont/gold d'empreinte identique ; 5 948 feux dont 3 555 en Gironde ; MDF Gironde 2024 106/13/1, 2025 79/37/4, 2026 56/61/14 ; 17 contrôles de non-perte conformes.
- Verdict généré : ❌ sur le seul `meta_chargement` (journal en ajout seul, il grossit à chaque passage). Défaut du contrôle, corrigé : journaux vérifiés en croissance, contrôle « aucune table résiduelle » ajouté. Il a révélé 4 tables `_foret_commune`, `_route_foret`, `_tmja_foret`, `_zone_foret` laissées par l'ancien `gold.py`, supprimées (D-CONSO-124).

## 11. Périodicité, actualité, combustible 2027, filtrage (étape 10)

Journal § 6.10 (D-CONSO-120 à 125).

- **Registre** : `periodicite`, `mode_chargement`, `marqueur_changement`, `fenetre_recouvrement`, `seuil_actualite`, `derniere_donnee` (requête) pour les 49 sources ; `rechargement_complet` pour les incrémentales ; `emprise.annee_debut: 2006`, années Bronze `[début, courante]`.
- **Plus d'années en dur** : `config.ANNEE_FIN` supprimé ; `etoile.periode()` (fin = dernière saison BDIFF), `etoile.bornes_calendrier()` (dim_date jusqu'au 31/12 de l'année qui suit la dernière donnée : 2027-12-31, inchangé) ; `indicateurs.periode()` (test 2020 → dernière saison publiée, évaluation = saisons MDF ∩ BDIFF, indice de la saison suivante) ; contrôle MDF « ≥ 20260901 » retiré.
- **Incrémental** (`cadre.debut_fenetre`, `ecrire(fenetre=…)`, `sim2.py`) : SIM2 relit 31 jours (depuis 2026-10-31 : 316 544 lignes lues, 15 168 insérées). **Preuve** : `silver_meteo_sim2` après incrémental = chargement complet (3 621 360 lignes, même md5). Complet annuel ou `--complet` / `FEUX_COMPLET=1` (`.env.example`).
- **Bronze `--actualiser`** : retéléchargement hors de `data/raw`, nouvel instantané seulement si le sha256 change (testé sur FERIES : « inchangé »). Incrémentales : fichiers des années de la fenêtre seulement.
- **Pipeline** : `--source` (répétable), `--frequence`, `--complet` ; Silver filtre aussi par `--frequence`. `meta_chargement` gagne `mode` et `date_max_donnee` (une ligne par source, fichier NULL).
- **Actualité** (`scripts/quality/actualite.py`) : un contrôle par source datée, avertissement. Résultat au 09/12/2026 : BDIFF 346 j > 180 (saison 2026 non publiée, ré-extraction inscrite, D-CONSO-121) ; SIM2 8 j > 7 (Bronze non actualisé ce jour) ; MDF 0 (hors saison). Seuil RP corrigé 1 095 → 1 640 après un faux signalement ; COG sans seuil (millésime absent des colonnes Silver).
- **Combustible 2027 (D-CONSO-123)** : preuve avant correction, `gold_commune_combustible.surface_foret_ha` = 12 629,68 km² = facteur brut ; masque EFFIS 716,73 km² (dont 411,26 km² sous les contours 2026) non soustrait. Correction : facteurs `surface_foret_nette_m2`, `surface_coniferes_nette_m2`, `surface_pin_maritime_nette_m2` (dim_facteur 18 → 21) ; masque ventilé par essence ; gold en forêt sur pied + colonnes `surface_foret_edition_ha`, `surface_foret_brulee_ha`. Effet : D² 0,326 → 0,325, top 20 % 79,0 → 78,4, règles ±1 feu. Écarts expliqués dans `ecarts_expliques.csv`. Limite : densité de routes toujours sur la forêt d'édition.
- **Vues (D-CONSO-125)** : `v_feu` (5 948), `v_commune_jour` (3 023 160), `v_niveau_mdf` (2 226), Parquet `data/gold/vues/` ; `filtrer()` → DataFrame (pandas ajouté) ; exemple au README, testé.
- **État** : 208 contrôles, 206 conformes, 2 avertissements d'actualité, 0 échec ; non-régression sans écart non expliqué ; gouvernance 0 colonne non documentée.
- **Incidents** : `fetchone()` absent de DuckDB et reste de `TEST` dans `indicateurs.py` (corrigés) ; non-régression arrêtée sur `rappel` (expliqué, D-CONSO-123) ; 16 colonnes de vues non documentées (ajoutées à `definitions.csv`).

## 12. Recette après l'étape 10

- `python -m scripts.quality.recette` : **9 / 9 vérifications ✅**, code 0 (passages de 18,1 et 22,4 min).
- 98 tables de même nombre de lignes ; `meta_chargement` en croissance (278 → 321) ; aucune table résiduelle ; 26 tables dim/fct/pont/gold d'empreinte identique ; 5 948 feux dont 3 555 en Gironde ; MDF Gironde inchangé ; 17 contrôles de non-perte conformes.

## 13. Combustible daté par saison (étape 10 bis, D-CONSO-123 révisé, D-CONSO-126)

- **Anachronisme corrigé** : le masque statique de l'étape 10 retirait les feux de 2026 dès les saisons 2011-2025 (fuite du futur). Désormais, forêt sur pied au 1er juin de S = BD Forêt − contours EFFIS postérieurs à l'édition et antérieurs au 1er juin de S ; score 2027 sur la forêt du 1er juin 2027.
- **Code** : `foret.masque_effis` (union par polygone et par « saison d'effet », incréments additifs dans `int_foret_brulee_commune_saison_effis` ; `int_foret_brulee_commune_effis` = leur somme, 716,73 km², inchangé) ; `etoile.fct_facteur_commune_saison` (nouveau fait, commune × facteur × saison 2006-2027, 5 facteurs, 129 800 lignes, grain déclaré en grille, non-perte du nombre de lignes et cohérence nulle avec `fct_facteur_commune` à la saison du score) ; `marts.commune_combustible_saison` (`gold_commune_combustible_saison`, 25 960 lignes) ; `indicateurs.FRAME_SQL` joint ce mart sur la saison (la ligne non publiée lit la saison du score).
- **Pourquoi un fait à part** : le grain de `fct_facteur_commune` (commune × facteur, grille complète) reste vrai pour ses 16 facteurs non datés ; une saison NULL aurait cassé le contrôle de grille.
- **Forêt sur pied (km²)** : 12 629,68 de 2006 à 2019 ; 12 625,20 en 2020 ; 12 616,26 en 2022 ; 12 320,15 en 2023 (feux 2022) ; 12 319,46 en 2026 ; 11 912,95 en 2027 (feux 2026).
- **Défaut de l'étape 10 trouvé et corrigé** : la forêt « sans couvert arboré » (sous-ensemble de la forêt) n'était pas retirée, d'où `part_sans_couvert` jusqu'à 21,7 (Saumos, forêt brûlée à 98,7 %). Premier essai du modèle daté : Saumos à 1 520 feux attendus (valeur hors du domaine appris). Facteur `surface_sans_couvert_nette_m2` ajouté (222,44 km² de forêt sans couvert brûlée) ; `part_sans_couvert` ≤ 1 (max 0,977).
- **Effet** (édition brute → étape 10 → daté) : D² 0,326 → 0,325 → **0,327** ; top 20 % 79,0 → 78,4 → **79,0** ; référence 5 saisons 72,3 → 72,0 ; RR `l_surface_foret` 1,08 → 1,30 → 1,20 ; feux attendus 2027 172,90 → 172,85 → 169,96. Règles (vs étape 10) : Gironde classe ≥ 4 108 → 107, J1 ≥ 2 et classe ≥ 3 76 → 75, J1 ≥ 2 et classe ≥ 4 69 → 68, J1 ≥ 3 ou classe 5 58 → 59 ; Landes J1 ≥ 3 ou classe 5 37 → 38 ; Lot-et-Garonne classe ≥ 4 8 → 9, J1 ≥ 2 et classe ≥ 4 3 → 4, J1 ≥ 3 ou classe 5 5 → 4. Somme du rappel revenue à la référence.
- **Documentation** : `ecarts_expliques.csv` (sans couvert, indice, règles, rappel), `definitions.csv` (forêt, conifères, pin, sans couvert, forêt brûlée : règle datée), `matrice_bus.md` (nouveau fait ; `fct_facteur_commune` 24 780 lignes), rapport `indicateurs.md` (méthode datée).
- **Recette** : deux vérifications ajoutées : « combustible daté sans fuite du futur » (la forêt brûlée d'une saison ne croît que s'il existe un contour EFFIS entre le 1er juin de S-1 et celui de S ; contrôle temporel indépendant de la géométrie) et « plan de la branche à jour » (`scripts/quality/plan_branche.py`).
- **Plan de la branche** : la section n'existait pas (le récapitulatif commençait par le cadre fixé) ; ajoutée en tête, avec son contrôle (D-CONSO-126).
- **État avant recette** : 225 contrôles qualité, 223 conformes, 2 avertissements d'actualité, 0 échec ; non-régression sans écart non expliqué ; gouvernance 0 colonne non documentée.

## 14. Recette après l'étape 10 bis

- `python -m scripts.quality.recette` : **11 / 11 vérifications ✅**, code 0 (passages de 19,0 et 23,1 min).
- 101 tables de même nombre de lignes (98 + `int_foret_brulee_commune_saison_effis`, `fct_facteur_commune_saison`, `gold_commune_combustible_saison`) ; `meta_chargement` en croissance (364 → 407) ; aucune table résiduelle ; 28 tables dim/fct/pont/gold d'empreinte identique ; 5 948 feux dont 3 555 en Gironde ; MDF Gironde 2024 106/13/1, 2025 79/37/4, 2026 56/61/14 ; 19 contrôles de non-perte conformes (17 + les deux de `fct_facteur_commune_saison`).
- Nouvelles vérifications : combustible daté sans fuite du futur (saisons 2006-2027, première forêt retirée en 2020) ; plan de la branche conforme.
- Rapports régénérés identiques au commit de00ea9 hors horodatage (indicateurs, qualité, non-régression, gouvernance).
- Fichier non suivi `docs/sources/Arbre_KPI_SDIS33.pdf` apparu pendant la recette : non créé par cette étape, laissé hors du commit de recette ; commité à part ensuite sur demande de l'utilisateur (arbre de KPI à jour, fausses alertes hors décision).

## 15. Corrections de la relecture de la PR #6 (2026-12-10, D-CONSO-127, D-CONSO-128)

- **Encodage** : une sortie redirigée vers un fichier est encodée en cp1252 sous Windows. Reproduction sans `PYTHONIOENCODING` : `python -m scripts.pipeline consolidation etoile marts > run.log` finit en **code 1** (`UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'`, export des vues `data/gold/vues/`). Correction : `scripts.config.console_utf8()` (stdout et stderr en UTF-8, `errors="replace"`) appelée au démarrage des 23 points d'entrée `python -m` de `scripts/` ; les 7 appels ponctuels à `sys.stdout.reconfigure` sont remplacés par elle. Les points d'entrée de `analyses_kpi/_commun` sont sur `feat/protocole-validation-kpi` : corrigés là, après fusion de cette branche.
- **Plan de la branche** : `plan_branche.sans_objet()` ; la recette n'applique `verifier()` que hors de `main` et hors d'un commit de fusion, et affiche sinon « plan de la branche : sans objet sur main ». La commande manuelle reste inchangée pour les branches de travail.
- **Recette** : nouvelle vérification « Sortie redirigée sans PYTHONIOENCODING » (étape `marts` en sous-processus, sortie vers un fichier, `PYTHONIOENCODING` et `PYTHONUTF8` retirés de l'environnement, code 0 attendu).
- **Vérification** : après correction, la même commande de reproduction finit en code 0 (sortie UTF-8 avec « → »). Recette complète, elle-même lancée sortie redirigée et sans `PYTHONIOENCODING` : **12 / 12 ✅**, code 0 (passages de 17,3 et 25,4 min) ; 101 tables de même nombre de lignes, `meta_chargement` 450 → 493, aucune table résiduelle, 28 empreintes identiques, 5 948 feux dont 3 555 en Gironde, MDF Gironde 2024 106/13/1, 2025 79/37/4, 2026 56/61/14, 19 contrôles de non-perte conformes, combustible daté sans fuite, plan conforme, sortie redirigée en code 0. Rapports régénérés identiques hors horodatage et âge des sources (+1 jour).

## 16. Reste à faire

- Fusion de la PR #6 dans `main`, sur accord de l'utilisateur seulement.
- Ré-extraction BDIFF dès publication de la saison 2026.
- L'évaluation avant / après (référence MDF J1 ≥ 2) se fait côté analyses de KPI (`analyses_kpi/`, rapport de décision), plus dans cette branche.
