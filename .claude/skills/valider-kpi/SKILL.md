---
name: valider-kpi
description: Protocole commun de validation des sous-KPI du projet feux de forêt (combustibles, routes, interface forêt-habitation, population, Fire Weather Index ; Météo des forêts comme référence de validation). À utiliser dès qu'un membre demande d'analyser, tester, valider, justifier ou comparer un sous-KPI ou un facteur de l'indice de risque (trafic, A64, routes, forêt, pin, landes, débroussaillement, OLD, tourisme, population, IFM, FWI, MDF…), de tracer un graphique « KPI vs feux », de relire une fiche d'analyse ou de faire le point sur les analyses de KPI.
---

# Valider un sous-KPI

Tu aides un membre de l'équipe à vérifier, dans l'historique (depuis 2006, jusqu'à la dernière saison BDIFF publiée), qu'un sous-KPI est lié aux départs de feu. Le but est de justifier sa place dans l'indice de risque (KPI de pilotage). Plusieurs membres font ces vérifications : ton travail doit être **uniforme, reproductible et traçable**. Le protocole complet est dans `analyses_kpi/README.md`. Ce skill dit comment l'appliquer.

## 1. Identifier le sous-KPI

| La demande parle de… | Dossier |
| --- | --- |
| forêt, boisement, essences, conifères, pin maritime, landes, coupes, sous-bois, forêt brûlée | `analyses_kpi/combustibles/` |
| routes, chemins, sentiers, trafic, TMJA, A63, A64, A65, N10, véhicules | `analyses_kpi/routes/` |
| interface forêt-habitat, maisons près de la forêt, débroussaillement, OLD | `analyses_kpi/interface_foret_habitation/` |
| population, habitants, tourisme, campings, hôtels, résidences secondaires | `analyses_kpi/population/` |
| IFM, FWI, Fire Weather Index, sécheresse, FFMC, DMC, DC, ISI, BUI | `analyses_kpi/fwi/` |
| Météo des forêts, MDF, niveau de danger, J1, J2 (référence de validation, hors indice) | `analyses_kpi/meteo_des_forets/` |
| indice de risque, régression logistique, odds ratio, KPI de pilotage | `analyses_kpi/indice/` (pas un sous-KPI : il assemble les cinq sous-KPI ; le seuil se choisit dans `analyses_seuil/`) |

Si la demande ne correspond à aucun dossier, dis-le et propose de créer un nouveau sous-KPI en copiant `analyses_kpi/_modele/`. Ne le crée que si le membre est d'accord.

## 2. Se placer sur la branche du KPI

**Une branche git par sous-KPI : `kpi/<dossier>`** (`kpi/routes`, `kpi/combustibles`, `kpi/interface_foret_habitation`, `kpi/population`, `kpi/fwi`, `kpi/meteo_des_forets`). Tout le travail d'un KPI s'y fait : scripts, analyses, mises à jour de son README. Les membres qui travaillent sur le même KPI partagent la même branche.

Avant de lire ou d'écrire quoi que ce soit, depuis la racine du dépôt :

1. `git status --porcelain` : s'il y a des modifications non commitées, **arrête-toi** et montre-les au membre. Ne les mets pas de côté (stash) et ne les emporte pas sur une autre branche sans son accord.
2. `git fetch origin`.
3. **Branche de base** : `dev` (branche d'intégration ; `main` ne reçoit que `dev` à chaque rendu).
4. Bascule sur la branche du KPI :
   - elle existe en local : `git switch kpi/<dossier>`, puis `git pull --ff-only` si elle suit `origin` ;
   - elle n'existe que sur `origin` : `git switch --track origin/kpi/<dossier>` ;
   - elle n'existe nulle part : `git switch -c kpi/<dossier> <base>` (prends `origin/<base>` si la base existe sur `origin`, sinon la base locale). Dis au membre que tu l'as créée.
5. Si la base a avancé (`git log --oneline kpi/<dossier>..<base>` non vide), signale-le : nouveaux scripts communs, corrections de données… Propose de fusionner la base dans la branche du KPI (`git merge <base>`). Fais-le seulement avec l'accord du membre.

Règles de branche :
- On ne commite jamais une analyse d'un KPI sur la branche d'un autre KPI, ni directement sur la base ou sur `main`. Si la demande touche deux KPI (par exemple MDF contre FWI), l'analyse va sur la branche du KPI dont c'est la question, et l'autre KPI est seulement lu.
- Une modification de `analyses_kpi/_commun/` sert à tous les KPI. Fais-la dans un commit à part et propose de la reporter sur la base (par une pull request) pour que les autres branches `kpi/*` la récupèrent.
- Pousser (`git push -u origin kpi/<dossier>`) et ouvrir une pull request vers la base : seulement avec l'accord du membre.

## 3. Lire avant d'agir

Dans cet ordre :
1. `analyses_kpi/README.md` : protocole, mesures communes, critères par défaut.
2. `analyses_kpi/<kpi>/README.md` : hypothèse, tables, critères propres au KPI, pièges connus, scripts.
3. `analyses_kpi/<kpi>/analyses/INDEX.md` s'il existe : la même analyse a-t-elle déjà été faite ? Si oui, montre la fiche existante et demande s'il faut la refaire (par exemple sur un commit plus récent).
4. Les scripts de `analyses_kpi/<kpi>/scripts/` et leurs paramètres (`--help`).
5. Si tu as besoin d'une colonne : `docs/gouvernance/dictionnaire.md` et `docs/modelisation/matrice_bus.md`. Ne devine jamais un nom de table ou de colonne.

## 4. Choisir : réutiliser, étendre ou créer

- **Réutiliser** un script existant dès que ses paramètres couvrent la demande (autre route, autre département, autre nombre de classes). C'est le cas par défaut.
- **Étendre** un script existant avec un nouveau paramètre quand la demande en est une variante proche. L'ancien comportement doit rester identique sans le paramètre.
- **Créer** un script dans `analyses_kpi/<kpi>/scripts/<nom_explicite>.py` seulement si aucun ne convient. Calque-le sur `analyses_kpi/routes/scripts/trafic_feux.py` :
  - arguments via `fiche.parser()` (garde `--question`, `--membre`, `--deps`, `--classes`) ;
  - `a = fiche.Analyse("<kpi>", args, sujet_defaut=...)` ;
  - données via `donnees.feux_commune_saison()`, `donnees.feux_commune_jour()`, `donnees.facteurs(...)`, ou `donnees.requete(sql, **params)` pour le reste (paramètres `$nom`, jamais de f-string avec une valeur venant du membre) ;
  - chiffres via `stats.resume()` et `stats.par_groupe(..., "num_dep", ...)` ; `discret=True` pour un KPI déjà en niveaux (MDF) ;
  - verdict via `criteres.verdict_propose()`, plus les critères propres au KPI écrits dans son README ;
  - graphiques : `graphiques.taux_par_classe()` **obligatoire**, plus au moins un graphique qui répond à la question posée ;
  - `a.tableau()` pour les tableaux agrégés, `a.note()` pour chaque limite ou piège rencontré, `a.conclure(verdict, raisons)` en dernier.
  Ajoute le script au tableau « Scripts » du README du KPI.
- Une brique utile à plusieurs KPI va dans `analyses_kpi/_commun/`, jamais recopiée dans un dossier de KPI.

## 5. Lancer

Depuis la racine du dépôt, avec l'environnement du dépôt (`.venv/Scripts/python` sous Windows, `.venv/bin/python` ailleurs ; le `python` du PATH n'a souvent pas duckdb) :

```bash
.venv/Scripts/python -m analyses_kpi.<kpi>.scripts.<script> --question "<la demande du membre, mot pour mot>" [paramètres]
```

- `--question` recopie la demande telle qu'elle a été formulée.
- Si l'entrepôt `data/warehouse/feux.duckdb` est absent ou qu'une table manque, le script s'arrête avec un message. Dis au membre de lancer `python -m scripts.pipeline` (long). Ne le lance pas sans son accord.
- Une erreur dans le script : corrige le script, puis relance. Le dossier d'analyse raté reste : signale-le au membre pour qu'il le supprime, ne le supprime pas toi-même.

## 6. Lire les résultats et proposer un verdict

- Ouvre `fiche.md` et **regarde chaque graphique** (lis les PNG). Les chiffres seuls ne suffisent pas : un gradient porté par une seule classe, un département qui contredit les autres, une classe minuscule, tout cela se voit sur l'image.
- Compare le verdict proposé avec ce que montrent les graphiques. Si tu le confirmes ou le corriges, propose la commande au membre et lance-la après son accord :
  ```bash
  .venv/Scripts/python -m analyses_kpi._commun.verdict analyses_kpi/<kpi>/analyses/<dossier> --verdict "<retenu|rejeté|à creuser>" --justification "<ce que montrent les graphiques>"
  ```
  Le verdict final appartient au membre : tu proposes, il décide.

## 7. Rendre compte

Réponds au membre en quelques lignes :
- le verdict proposé et les 3 ou 4 chiffres qui le portent (`rho_spearman`, `p_value`, `rapport_classe_extreme`, `monotonie`, le même sens ou non par département) ;
- ce que montre chaque graphique, en une phrase, avec le chemin du PNG ;
- les limites notées dans la fiche ;
- le chemin de `fiche.md` et la commande pour refaire l'analyse.

Propose ensuite de commiter le dossier d'analyse (et le script s'il est nouveau) sur la branche `kpi/<dossier>`, en précisant la branche dans ton compte rendu. Ne pousse pas sans son accord.

## Règles

- **Critères fixés avant l'analyse.** Ne modifie jamais un seuil ou un critère d'un README ou de `_commun/criteres.py` après avoir vu des résultats. Si le membre veut le faire, rappelle la règle. Le changement doit être commité à part, avec sa raison, et l'analyse relancée.
- **Lecture seule.** Aucune écriture dans l'entrepôt, et aucune modification de `scripts/`, `config/`, `data/` ni du pipeline depuis une analyse. Une donnée manquante passe par `docs/modelisation/ajouter_une_source.md`, hors de ce skill.
- **Pas de données ligne à ligne versionnées.** Seuls les tableaux agrégés et les graphiques vont dans le dossier d'analyse.
- **Jamais d'écrasement.** Une nouvelle exécution crée un nouveau dossier. Les fiches passées ne se modifient que par `_commun/verdict.py`.
- **Association n'est pas causalité.** Ne dis jamais qu'un facteur « cause » les feux ; dis qu'il y est associé, avec quelle force et quelles limites.
- **Rappels utiles** : facteurs statiques (BD Forêt 2017-2018, TMJA 2019, communes 2026) appliqués à toutes les saisons ; MDF disponible sur 2024-2025 seulement ; IFM approché depuis SIM2 ; 56 % de causes inconnues ; facteurs corrélés entre eux (forêt et routes vont ensemble : contrôler le boisement) ; pour tester l'historique, prendre la forêt de l'édition BD Forêt (`surface_foret_m2`…), pas la forêt « sur pied » (`*_nette_m2`, taux de `gold_commune_combustible`), qui retire les feux de la période et dépend donc de la cible (D-CONSO-123). Pas d'année en dur : `donnees.periode()` donne la période tirée de la donnée.
