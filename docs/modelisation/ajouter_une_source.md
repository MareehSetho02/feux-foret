# Ajouter une source à l'entrepôt

Une source s'ajoute par **une déclaration** (registre, contrat, éventuellement règle de survivance) et **un module**. Le reste du code ne change pas : le pipeline boucle sur le registre, les contrôles génériques s'appliquent d'office, le dictionnaire et le lignage se régénèrent. La preuve en est le test d'évolutivité (`python -m scripts.quality.evolutivite`, § 5).

## 1. Liste de contrôle (8 points)

| # | Étape | Fichier | Vérifié par |
| - | ----- | ------- | ----------- |
| 1 | **Statuer** sur la source : `intégrée`, `à ingérer` (avec le motif : compte, licence, volume), `écartée` ou `référence documentaire` | `config/sources.yaml` (`statut`, `motif`) | lecture du registre (`registre.py` refuse une entrée sans champ obligatoire) |
| 2 | **Déclarer** la source : producteur, licence, millésime, périmètre, indicateurs servis, `tables_silver`, `depend_de`, procédure Bronze ; **périodicité** : `periodicite`, `mode_chargement` (complet / incrémental), `marqueur_changement`, `fenetre_recouvrement`, `seuil_actualite`, `derniere_donnee` (requête), `rechargement_complet` pour une incrémentale (hypothèses au journal) ; années en `[début, courante]`, jamais de fin en dur ; secrets dans `.env.example` (jamais `.env`) | `config/sources.yaml`, `.env.example` | `python -m scripts.extract.bronze <CODE>` : fichiers horodatés et manifeste `sha256` ; `qualite.md` § Actualité : âge de la dernière donnée face au seuil |
| 3 | **Déclarer le contrat** de chaque table Silver : colonne source, colonne cible, type, unité, transformation, conflit, clé | `docs/modelisation/correspondance_colonnes.csv` | `Contexte.ecrire` refuse la table si une colonne manque, est en trop, a un autre type, ou si la clé est nulle ou en double |
| 4 | **Écrire le module** `scripts/transform/sources/<code>.py` (contrat § 2) ; source incrémentale : `debut = ctx.debut_fenetre(table)`, ne relire que la fenêtre, `ctx.ecrire(..., fenetre=("date", debut))` (modèle : `sim2.py`) | module | réconciliation lues = insérées + rejetées + hors périmètre + agrégées, sinon la table n'est pas écrite |
| 5 | **Brancher la survivance** si la source concurrence une source existante : une ligne par attribut, insérée à son rang (§ 4) | `docs/modelisation/regles_survivance.csv` | la colonne `<attribut>_source` montre la source retenue ; une table absente est ignorée et signalée |
| 6 | **Consolider puis modéliser** si la source apporte un nouveau fait ou un nouveau facteur : `creer()` dans `scripts/consolidation/` ; fait dans `etoile.py` avec son grain dans `GRAINS`, ou facteur dans `FACTEURS_DEF` / `FACTEURS_ORIGINE` (sans changer de schéma) | `scripts/consolidation/*.py`, `scripts/modele/etoile.py` | non-perte (`meta.non_perte`) ; contrôles génériques : grain, clés, intégrité, part de -1, couverture |
| 7 | **Documenter** chaque nouvelle colonne Gold et le responsable de chaque nouvelle table | `docs/gouvernance/definitions.csv`, `responsabilites.csv` | étape `gouvernance` : une colonne non documentée arrête le pipeline |
| 8 | **Tracer et prouver** : entrée D-CONSO au journal (statut, survivance, écarts), passage complet du pipeline, non-régression (tout écart Gold expliqué dans `ecarts_expliques.csv`) | `docs/cadrage/journal_de_decisions.md` | `python -m scripts.pipeline silver consolidation etoile marts qualite indicateurs non_regression gouvernance` → code 0 |

## 2. Contrat d'un module de source

Un module `scripts/transform/sources/<code>.py` (ou le nom donné par `module` dans le registre) expose :

- `DESCRIPTION` : une phrase ;
- `construire(ctx)`, où `ctx` est un `scripts.transform.cadre.Contexte` :
  - `ctx.fichier(motif)` / `ctx.fichiers(motif)` : dernier instantané Bronze du fichier (jamais `data/raw` modifié) ;
  - `ctx.deps_sql`, `ctx.emprise` : départements et emprise du registre (aucun département en dur) ;
  - `ctx.ecrire(table, sql, lues=…, hors_perimetre=…, rejets=…, agregees=…)` : seule façon d'écrire une table Silver. Elle vérifie le contrat, écrit les rejets motivés dans `rejet_<code>`, réconcilie les comptes et journalise dans `meta_chargement`.

Le module ne fait que lire et nettoyer sa source : conventions Silver (code INSEE au COG 2026 via `silver_passage_commune`, `num_dep` sur 2 caractères, heure de Paris, Lambert 93, m², `millesime` sur une couche statique). Il ne lit pas les tables d'une autre source, sauf les référentiels déclarés dans `depend_de`. Toute table produite doit figurer dans `tables_silver`, et inversement.

## 3. Règles d'évolution du schéma

| Changement | Règle |
| --- | --- |
| Nouveau millésime d'une source | S'ajoute à côté de l'ancien (colonne `millesime`), n'écrase pas. Une règle de survivance de niveau `jeu` choisit le millésime retenu pour tout le réseau. |
| Nouvelle colonne Silver | Ligne ajoutée au contrat ; la colonne est déclarée nouvelle par la non-régression et expliquée dans `ecarts_expliques.csv`. |
| Colonne renommée ou retypée | Nouvelle ligne de contrat (l'ancienne disparaît) ; jamais de renommage silencieux : entrée D-CONSO et écart expliqué. |
| Nouveau facteur communal | Une ligne dans `FACTEURS_DEF` et `FACTEURS_ORIGINE` (ou `SURVIVANTS`) : nouvelle ligne de `dim_facteur`, aucune colonne ajoutée à un fait. |
| Nouveau fait | Table `fct_*` avec `source_sk`, clés `*_sk` vers des dimensions conformes, grain déclaré dans `GRAINS` ; pas de jointure directe avec un autre fait. |
| Nouvel attribut de dimension | Type SCD déclaré dans `SCD_ATTRIBUTS` (0, 1 ou 2). |
| Suppression | Une table ou une colonne n'est retirée qu'avec une entrée D-CONSO et l'écart expliqué ; un mart `gold_*` garde son nom et ses colonnes. |
| Clés | Clé de substitution dérivée de la clé naturelle (md5), jamais d'un ordre de chargement ; ligne -1 dans toute dimension. |

## 4. Insérer une règle de survivance à son rang

Les règles d'un même attribut sont classées par `rang` (1 = prioritaire). Pour insérer une source au rang *k* : ajouter sa ligne avec `rang = k` et augmenter de 1 le rang des règles de rang ≥ *k* pour cet attribut. Niveau `valeur` : pour chaque clé, la première source de meilleur rang dont la valeur est renseignée l'emporte. Niveau `jeu` : la première source disponible l'emporte pour toutes les clés. Une source dont la table n'existe pas (à ingérer) est ignorée et signalée : c'est le cas de FILO (population, rang 3) et d'EWDS (indice de danger).

## 5. Test d'évolutivité

`python -m scripts.quality.evolutivite` ajoute **en mémoire** une source fictive DEMO (module `demo_evolutivite.py`, population RP 2023 recopiée, aucune donnée inventée) : déclaration au registre, contrat, règle de survivance population insérée au rang 2. Il reconstruit Silver (DEMO), le territoire, l'étoile et les marts, puis vérifie :

- que la source est prise en compte (table Silver, ligne `dim_source`, règle vue par la survivance) ;
- que les 17 tables `fct_*` et `gold_*` sont identiques (lignes, md5 des lignes, empreinte des colonnes), puisque GEOAPI au rang 1 couvre toutes les communes ;
- que les contrôles qualité passent ;

puis retire DEMO et vérifie que la base revient à son état initial. Dernier résultat : réussi (journal D-CONSO-117).
