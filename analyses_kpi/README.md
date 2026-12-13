# Validation des sous-KPI

Notre KPI de pilotage est un **indice de risque** calculé à partir de sous-KPI. Ce dossier sert à justifier la place de chacun : on revient dans l'historique (depuis 2006, jusqu'à la dernière saison BDIFF publiée) et on vérifie, graphiques à l'appui, que le sous-KPI est bien lié aux départs de feu.

> **État au 13/12/2026.** Les cinq sous-KPI d'entrée de l'[arbre](../docs/cadrage/arbre_kpi.md) (routes, combustibles, interface forêt-habitation, population, IFM) sont assemblés dans l'indice de risque, dossier [`indice/`](indice/README.md) : régression logistique par commune et par jour, seuil 0,302 ([`analyses_seuil/`](../analyses_seuil/README.md)). La **Météo des forêts** n'est plus un sous-KPI d'entrée : elle sert de **référence de validation** (2024-2025). Son dossier et ses analyses restent pour cette comparaison.

Plusieurs membres de l'équipe font ces vérifications. Le protocole ci-dessous garantit qu'elles sont **uniformes** (mêmes calculs, mêmes graphiques, même fiche), **reproductibles** (une commande refait l'analyse à l'identique) et **traçables** (qui, quand, sur quel commit, avec quelles données, pour quel verdict).

Claude suit ce protocole grâce au skill [`valider-kpi`](../.claude/skills/valider-kpi/SKILL.md) : il suffit de lui décrire l'analyse voulue (voir les [exemples](#exemples-de-requêtes)).

## Organisation

```
analyses_kpi/
├── README.md                      ce fichier : le protocole
├── _commun/                       briques partagées, jamais recopiées dans un KPI
│   ├── donnees.py                 lecture seule de l'entrepôt, cibles « feux » communes, facteurs
│   ├── stats.py                   taux par classe, corrélation de rang, résumé du verdict
│   ├── criteres.py                seuils de verdict par défaut, fixés avant l'analyse
│   ├── graphiques.py              style commun, graphique obligatoire des taux par classe
│   ├── fiche.py                   dossier daté, fiche.md, INDEX.md du KPI
│   └── verdict.py                 confirmer ou corriger un verdict après relecture
├── _modele/                       dossier vierge à copier pour un nouveau sous-KPI
└── <sous-KPI>/                    un dossier par sous-KPI
    ├── README.md                  hypothèse, mesures, critères, pièges, scripts, statut
    ├── scripts/                   scripts dédiés au KPI, paramétrables
    └── analyses/
        ├── INDEX.md               journal automatique des analyses
        └── <date>_<membre>_<sujet>/
            ├── fiche.md           compte rendu au format commun
            ├── *.png              graphiques (pied de page de traçabilité)
            └── *.csv              tableaux agrégés
```

| Sous-KPI | Dossier | Grain de test | Données principales |
| --- | --- | --- | --- |
| Combustibles | [`combustibles/`](combustibles/README.md) | commune × saison | BD Forêt, OCS GE, CLC, masque EFFIS |
| Routes | [`routes/`](routes/README.md) | commune × saison | BD TOPO, TMJA (trafic) |
| Interface forêt-habitation | [`interface_foret_habitation/`](interface_foret_habitation/README.md) | commune × saison | zonage OLD |
| Population | [`population/`](population/README.md) | commune × saison | population légale, hébergements touristiques |
| Fire Weather Index | [`fwi/`](fwi/README.md) | commune × jour | IFM calculé depuis SIM2 |
| Météo des forêts (référence de validation, hors indice) | [`meteo_des_forets/`](meteo_des_forets/README.md) | commune × jour | niveaux MDF publiés (2024-2025) |
| Indice de risque (KPI de pilotage, assemble les cinq sous-KPI) | [`indice/`](indice/README.md) | commune × jour | sorties des cinq sous-KPI, BDIFF |

## Le protocole, en 8 étapes

0. **Se placer sur la branche du sous-KPI** `kpi/<dossier>` (voir [Branches](#une-branche-par-sous-kpi)). On la crée depuis la branche de base si elle n'existe pas encore.
1. **Lire le README du sous-KPI.** L'hypothèse et les critères de verdict sont écrits **avant** l'analyse. On ne les change pas après avoir vu les résultats. Pour durcir un critère, on modifie le README et on commite ce changement à part, avant de lancer l'analyse.
2. **Vérifier ce qui existe.** `analyses/INDEX.md` liste les analyses déjà faites, et `scripts/` les scripts disponibles. On réutilise un script existant avec ses paramètres (`--route`, `--deps`, `--classes`…) plutôt que d'en écrire un nouveau.
3. **Écrire un script seulement si nécessaire**, dans `<sous-KPI>/scripts/`, en s'appuyant sur `_commun` (voir [`routes/scripts/trafic_feux.py`](routes/scripts/trafic_feux.py)). Un script est paramétrable : la même demande, sur une autre route ou un autre département, ne justifie pas un nouveau script. Une brique utile à plusieurs KPI va dans `_commun`.
4. **Lancer le script** depuis la racine du dépôt, avec la demande recopiée dans `--question` :
   ```bash
   .venv/Scripts/python -m analyses_kpi.routes.scripts.trafic_feux --route A64 \
       --question "Le trafic de l'A64 a-t-il un impact sur les départs de feu ?"
   ```
   Le script crée `analyses/<date>_<membre>_<sujet>/` avec les graphiques, les tableaux et la `fiche.md`. Il ajoute aussi une ligne à `INDEX.md`. Une analyse passée n'est jamais écrasée.
5. **Regarder les graphiques.** Au minimum, le taux de feux par classe du KPI, plus un graphique adapté à la question (nuage, série, carte…). Une fiche sans graphique est refusée par `fiche.py`.
6. **Confirmer ou corriger le verdict** proposé par les critères : `retenu`, `rejeté` ou `à creuser`. Un verdict différent du verdict proposé doit être justifié.
   ```bash
   .venv/Scripts/python -m analyses_kpi._commun.verdict analyses_kpi/routes/analyses/<dossier> \
       --verdict "à creuser" --justification "Gradient net en Gironde, absent dans les Landes."
   ```
7. **Commiter sur la branche du sous-KPI** le dossier d'analyse, et le script s'il est nouveau, puis mettre à jour la ligne « Statut du sous-KPI » du README quand la conclusion change.

## Une branche par sous-KPI

| Sous-KPI | Branche |
| --- | --- |
| Combustibles | `kpi/combustibles` |
| Routes | `kpi/routes` |
| Interface forêt-habitation | `kpi/interface_foret_habitation` |
| Population | `kpi/population` |
| Fire Weather Index | `kpi/fwi` |
| Météo des forêts | `kpi/meteo_des_forets` |

- **Branche de base** : `dev` (le protocole est fusionné dans `dev` puis dans `main`). Chaque branche `kpi/*` en part ; les branches `kpi/*` des six dossiers ont été fusionnées dans `dev`.
- **Tout le travail d'un sous-KPI** se fait sur sa branche : scripts, analyses, README. Les membres qui travaillent sur le même sous-KPI partagent la même branche (`git pull --ff-only` avant de commencer).
- **Pas de mélange** : une analyse ne se commite jamais sur la branche d'un autre sous-KPI, ni directement sur la base.
- **Briques communes** : une modification de `_commun/` fait l'objet d'un commit à part, reporté sur la base par une pull request pour que toutes les branches `kpi/*` la récupèrent (`git merge <base>`).
- **Fin de validation** : quand le statut d'un sous-KPI est arrêté, sa branche est fusionnée dans la base par une pull request.

Le skill `valider-kpi` applique ces règles : il vérifie qu'il n'y a pas de travail non commité, bascule sur `kpi/<dossier>` (ou la crée), et ne pousse jamais sans accord.

## Les mesures communes

Chaque fiche porte les mêmes chiffres, calculés par `_commun/stats.py` :

| Mesure | Sens |
| --- | --- |
| `rho_spearman`, `p_value` | Corrélation de rang entre le KPI et les feux, avec une p-value par permutation (graine fixe) |
| `rapport_classe_extreme` | Taux de feux de la classe la plus exposée ÷ classe la moins exposée |
| `monotonie` | Part des marches entre classes voisines qui vont dans le sens attendu (1 = gradient régulier) |
| `effectif_min_classe` | Nombre de lignes de la plus petite classe (en dessous de 10, on ne conclut pas) |
| `rho_dep_33/40/47` | Le même lien, département par département : il doit tenir partout, pas seulement en moyenne |

Critères par défaut ([`_commun/criteres.py`](_commun/criteres.py), à valider par l'équipe) :

| Verdict | Condition |
| --- | --- |
| **retenu** | p-value < 0,05, rapport ≥ 1,5, monotonie ≥ 0,75, même sens dans au moins 2 départements sur 3, chaque classe ≥ 10 lignes |
| **rejeté** | p-value ≥ 0,05 ou rapport < 1,2 |
| **à creuser** | tous les autres cas |

Les cibles sont communes à tous : `donnees.feux_commune_saison()` (commune × saison, juin à septembre, saisons publiées) pour les facteurs fixes, et `donnees.feux_commune_jour()` (commune × jour) pour les facteurs quotidiens (IFM, MDF).

## Exemples de requêtes

Les demandes se font en langage courant dans une session Claude ouverte sur le dépôt. Claude lit ce protocole et le README du sous-KPI, puis réutilise un script ou en crée un.

**Tester un sous-KPI dans son ensemble**
- « Je veux valider le KPI routes : est-ce que le trafic en zone forestière a un impact sur le nombre de départs de feu ? »
- « Analyse le KPI combustibles : la part de pin maritime dans la commune est-elle liée aux départs de feu ? »
- « Vérifie si l'IFM sépare bien les jours avec et sans feu, saison par saison. »

**Zoomer sur un cas précis**
- « Je veux analyser le KPI trafic, et afficher en particulier le trafic par rapport au nombre de feux sur l'A64. »
- « Même analyse que la dernière fiche routes, mais seulement en Gironde. »
- « Compare les communes traversées par l'A63 et les autres communes des Landes. »

**Croiser ou comparer**
- « Pour la Météo des forêts, compare le taux de feux par niveau J1 avec l'IFM sur les mêmes jours de 2024 et 2025. »
- « Est-ce que le KPI interface forêt-habitation apporte quelque chose en plus du simple taux de boisement ? »
- « Population : distingue les communes touristiques du littoral et celles de l'intérieur. »
- « Refais l'analyse combustibles avec des déciles au lieu de quintiles. »

**Suivre l'avancement**
- « Fais le point sur les analyses du KPI population : qu'est-ce qui a été testé, avec quel verdict ? »
- « Quels sous-KPI n'ont encore aucune analyse ? »
- « Relis la dernière fiche FWI et dis-moi si le verdict est cohérent avec les graphiques. »

**Ce que le protocole refuse**
- Modifier un critère de verdict après avoir vu les résultats.
- Écrire dans l'entrepôt ou toucher au pipeline (`scripts/`) depuis une analyse : si une donnée manque, on la demande par le guide [`ajouter_une_source.md`](../docs/modelisation/ajouter_une_source.md).
- Produire une conclusion sans fiche ni graphique.

## Prérequis

- L'entrepôt `data/warehouse/feux.duckdb` doit être construit : `python -m scripts.pipeline`.
- L'environnement Python du dépôt (`.venv`), avec `requirements.txt` (dont `matplotlib` et `pandas`).
- Pour tester sur une autre copie de l'entrepôt, définir la variable `FEUX_WAREHOUSE`.
