# Journal de décisions – Projet Feux et Forêts

## 1. Question de départ

À partir de quel niveau de la Météo des forêts devons-nous déclencher le dispositif renforcé (patrouilles, guet, etc.) ?

## 2. Réflexions autour de la problématique

- Pour l’été 2027, à partir de quel niveau de danger et sur quelles zones le SDIS 33 doit-il déclencher son dispositif renforcé afin d’optimiser les moyens humains et financiers ?
- Comment calculer un indice permettant d’identifier efficacement les journées présentant le plus grand risque de départs de feu ?
- Comment fixer un seuil local de déclenchement du dispositif renforcé, précis et fiable, permettant un déploiement efficient des moyens tout en minimisant les fausses alertes ?
- Comment le seuil de déclenchement du dispositif peut-il prendre en compte les facteurs naturels et humains ?

**Point d’attention :** chaque seuil doit être adapté localement, avec une précision par zone au sein du département.

## 3. Reformulation de la problématique

**Quel seuil d’un indice de risque, calculé par zone à partir de facteurs naturels et humains, permettrait au SDIS 33 de déclencher son dispositif renforcé à l’été 2027 afin d’assurer un déploiement efficient des moyens, tout en limitant les fausses alertes ?**

## 4. Réflexion autour des KPI

### KPI pilote

- Indice de risque variable avec un seuil fixe.

### Sous-KPI et facteurs à étudier

**Facteurs météorologiques et naturels :**

- Météo des forêts (MDF) : J+1 ou J+2 ? Uniquement la MDF ?
- Taux de sécheresse.
- Taux de déboisement.
- Types de combustibles : essences, sous-bois, biomasse, coupes récentes.

**Facteurs humains :**

- Taux de conformité du débroussaillement, avec un seuil à définir.
- Infrastructures susceptibles de générer des départs de feu.
- Trafic routier.
- Antécédents de malveillance.
- Impact des activités humaines.

**Historique des feux :**

- Cause de chaque feu, associée à un degré de certitude.

### Pistes de réflexion

- Identifier l’ensemble des facteurs susceptibles d’influencer les départs de feu.
- Évaluer la pertinence des moyens d’action.
- Formuler des recommandations.

## 5. Prochaines étapes

- [ ] Revoir la problématique selon la méthode SMART.
- [ ] Terminer l’atelier KPI.
- [ ] Identifier et définir les KPI.
- [ ] Définir les seuils.
- [ ] Travailler sur le retour sur investissement (ROI).
- [ ] Réaliser les visualisations.
- [ ] Évaluer les moyens d’action.
- [ ] Formuler des recommandations.

## 6. Consolidation de la base

Cette section trace chaque choix structurant de la consolidation de l'entrepôt `data/warehouse/feux.duckdb` (branche `feat/consolidation-bdd`). Une entrée par décision, au format :

- **Couche** : Bronze, Silver, Gold ou Modèle.
- **Preuve** : une requête, un comptage ou un contrôle, que l'on peut rejouer.

Les références sont : le registre [`config/sources.yaml`](../../config/sources.yaml), le [triage](../modelisation/triage_sources.md), la [table de correspondance](../modelisation/correspondance_colonnes.csv), les [règles de survivance](../modelisation/regles_survivance.csv), la [matrice en bus](../modelisation/matrice_bus.md), le [dictionnaire](../modelisation/dictionnaire.md) et les rapports [`qualite.md`](../resultats/qualite.md) et [`non_regression.md`](../resultats/non_regression.md).

### 6.1. Statut de chaque source du catalogue

| ID | Date | Couche | Décision | Alternatives écartées | Raison | Impact | Preuve |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D-CONSO-01 | 2026-12-09 | Bronze | BDIFF : statut **intégrée** | aucune : seule base historique des feux | Source du défi retenue ; indicateurs servis : P1.1, P1.2, P2.6, P3.4, P4.9. | fct_feu, cible de l'évaluation des seuils | 5 948 fiches chargées (contrôle « Complétude » de qualite.md) |
| D-CONSO-02 | 2026-12-09 | Bronze | ISDIS : statut **intégrée** | écarter (grain département × année) | Source du défi retenue ; indicateurs servis : P5.2, P5.6. | fait annuel de contexte et contrôle de cohérence avec la BDIFF | 17 fichiers annuels 2008-2024 (manifestes data/raw/isdis) |
| D-CONSO-03 | 2026-12-09 | Bronze | FIRMS : statut **à ingérer** | intégrer sans clé (impossible) | Compte requis : l'API FIRMS demande une clé MAP_KEY (variable FIRMS_MAP_KEY, vide pour l'instant). | fct_detection_satellite démarre avec EFFIS seul | FIRMS_MAP_KEY vide dans .env.example ; meta_chargement statut « en attente » |
| D-CONSO-04 | 2026-12-09 | Bronze | EFFIS : statut **intégrée** | attendre FIRMS | Source du défi retenue ; indicateurs servis : P1.1, P3.2. | surfaces brûlées, masque du combustible, résolution d'entités | WFS modis.ba.poly : HTTP 200, archive de 200 Mo (09/12/2026) |
| D-CONSO-05 | 2026-12-09 | Bronze | EWDS : statut **à ingérer** | intégrer sans clé (impossible) | Compte requis : l'API EWDS (cdsapi) demande une clé (variables EWDS_API_URL, EWDS_API_KEY, vides pour l'instant). | indice continu : SIM2 seul pour l'instant | EWDS_API_URL / EWDS_API_KEY vides ; meta_chargement « en attente » |
| D-CONSO-06 | 2026-12-09 | Bronze | MDF : statut **intégrée** | aucune | Source du défi retenue ; indicateurs servis : P1.3, P3.1. | fct_niveau_mdf | 2 226 niveaux (silver_niveau_mdf), 106/13/1, 79/37/4, 56/61/14 en Gironde |
| D-CONSO-07 | 2026-12-09 | Bronze | AROME : statut **écartée** | archiver les prévisions dès 2027 | Prévisions sans archive : aucun historique pour caler un seuil. À reconsidérer pour le calcul opérationnel de 2027. | aucun | catalogue § 4 : « aucun indicateur historique » |
| D-CONSO-08 | 2026-12-09 | Bronze | ARPEGE : statut **écartée** | archiver les prévisions dès 2027 | Prévisions sans archive, maille de 11 km : aucun historique pour caler un seuil. | aucun | catalogue § 4 |
| D-CONSO-09 | 2026-12-09 | Bronze | ERA5 : statut **écartée** | intégrer ERA5 brut | Aucun indicateur servi : pas de variable de foudre dans « ERA5 single levels » ; le FWI dérivé d'ERA5 est déjà publié par EWDS. | aucun | catalogue § 4 : pas de variable de foudre |
| D-CONSO-10 | 2026-12-09 | Bronze | SIM2 : statut **intégrée** | EWDS seul (31 km, compte requis) | Source du défi retenue ; indicateurs servis : P1.3, P3.1. | fct_meteo_maille_jour, IFM approché depuis 2006 | 21 fichiers QUOT_SIM2_2006..2026 (data.gouv API : licence lov2) |
| D-CONSO-11 | 2026-12-09 | Bronze | SNSDIS : statut **référence documentaire** | ressaisir les tableaux en CSV | Rapports PDF : chiffres (budget, effectifs) à reporter à la main comme paramètres, pas de table exploitable. | paramètre budgétaire hors base | format PDF (catalogue § 1.1) |
| D-CONSO-12 | 2026-12-09 | Bronze | PYRO : statut **écartée** | intégrer les métadonnées d'images | Aucune géolocalisation exploitable (images annotées) ; P2.1 écarté. | aucun | catalogue § 1.1 : clé de jointure « aucune » |
| D-CONSO-13 | 2026-12-09 | Bronze | DOC : statut **référence documentaire** | aucune | Documents (doctrine, seuils prévus) : règles à saisir à la main, sans géolocalisation ni série. | règles saisies à la main | catalogue § 4 : « documentaire » |
| D-CONSO-14 | 2026-12-09 | Bronze | BDTOPO : statut **intégrée** | OSM, ROUTE 500 | Source du défi retenue ; indicateurs servis : P4.1, P4.5, P5.1, P5.3, P5.4. | routes en zone forestière | 985 055 tronçons (silver_route) |
| D-CONSO-15 | 2026-12-09 | Bronze | BDORTHO : statut **écartée** | traitement d'image | Aucun indicateur servi : orthophotographie (pixel de 20 cm) sans traitement d'image prévu. | aucun | catalogue § 4 : aucun indicateur |
| D-CONSO-16 | 2026-12-09 | Bronze | LIDAR : statut **à ingérer** | ingérer les dalles brutes | Volume : dalles de 50 cm sur trois départements ; à agréger hors pipeline (hauteur de végétation par carreau) avant ingestion. | hauteur de végétation absente | catalogue § 4 : « conditionnel, volume » |
| D-CONSO-17 | 2026-12-09 | Bronze | FORPUB : statut **à ingérer** | intégrer aujourd'hui | Non prioritaire aujourd'hui (P3.2, P4.3 en complément) ; WFS ONF disponible. | aucun pour l'instant | catalogue § 4 : « optionnel » |
| D-CONSO-18 | 2026-12-09 | Bronze | BDFORET : statut **intégrée** | OCS GE seule | Source du défi retenue ; indicateurs servis : P1.1, P3.2, P4.1. | combustible, carreau_commune | 121 983 polygones (silver_foret) |
| D-CONSO-19 | 2026-12-09 | Bronze | CLC : statut **intégrée** | rester écartée comme dans le catalogue § 4 | Source du défi retenue ; indicateurs servis : P3.2. | dernier rang de la survivance de l'occupation forestière | WFS LANDCOVER.CLC18_FR : 275 380 objets en France (RESULTTYPE=hits) |
| D-CONSO-20 | 2026-12-09 | Bronze | RPG : statut **écartée** | intégrer | P4.6 écarté : les causes « travaux » ne font que 3,4 % des feux d'été en Gironde. | aucun | catalogue § 4 : 3,4 % des feux d'été |
| D-CONSO-21 | 2026-12-09 | Bronze | RESBIO : statut **écartée** | intégrer | Aucun indicateur servi ; licence non précisée sur data.gouv. | aucun | API data.gouv : licence notspecified |
| D-CONSO-22 | 2026-12-09 | Bronze | ARTIF : statut **à ingérer** | intégrer aujourd'hui | Non prioritaire aujourd'hui (P4.1 en complément de la BD TOPO et des OLD). | aucun pour l'instant | catalogue § 4 : « optionnel » |
| D-CONSO-23 | 2026-12-09 | Bronze | ONFNAT : statut **écartée** | intégrer | Aucun indicateur servi. | aucun | catalogue § 4 |
| D-CONSO-24 | 2026-12-09 | Bronze | OCSGE : statut **intégrée** | un seul millésime | Source du défi retenue ; indicateurs servis : P3.2, P4.1. | survivance de l'occupation forestière (rang 2), millésime 2024 postérieur aux feux de 2022 | Géoplateforme : 3 millésimes par département (OCS-GE_2-0) |
| D-CONSO-25 | 2026-12-09 | Bronze | DFCI : statut **intégrée** | carroyage recalculé | Source du défi retenue ; indicateurs servis : P5.3, P5.4, cartographie au carreau. | dim_carreau, carreau_commune | data.gouv : CARRO_DFCI_2x2_L93.7z, 7,7 Mo |
| D-CONSO-26 | 2026-12-09 | Bronze | PRS : statut **à ingérer** | intégrer aujourd'hui | Non prioritaire aujourd'hui (P5.1) ; licence non précisée sur data.gouv, à confirmer avant ingestion. | aucun pour l'instant | API data.gouv : licence notspecified |
| D-CONSO-27 | 2026-12-09 | Bronze | ADMIN : statut **intégrée** | geo.api seul | Source du défi retenue ; indicateurs servis : jointure communale, contours. | contours officiels, départements, emprise | Géoplateforme : ADMIN-EXPRESS-COG_4-0 GPKG 2026, 238 Mo |
| D-CONSO-28 | 2026-12-09 | Bronze | GEOFLA : statut **écartée** | garder pour l'historique des contours | Remplacée par ADMIN EXPRESS COG (contours) et la table de passage du COG (historique des codes) ; dernière édition 2016. | aucun | dernière édition 2016 (catalogue § 1.1) |
| D-CONSO-29 | 2026-12-09 | Bronze | OSM : statut **à ingérer** | extrait Geofabrik aujourd'hui | Volume (PBF national de plusieurs Go) et licence ODbL à partage à l'identique : extrait régional et décision de licence de l'entrepôt à prendre avant ingestion. | routes et points d'entrée hors BD TOPO absents | API data.gouv : licence odc-odbl |
| D-CONSO-30 | 2026-12-09 | Bronze | EGM : statut **écartée** | intégrer | Aucun indicateur servi : échelle 1/1 000 000 trop grossière. | aucun | catalogue § 4 |
| D-CONSO-31 | 2026-12-09 | Bronze | S1 : statut **écartée** | intégrer | Traitement d'images radar trop lourd pour l'apport attendu (coupes, P4.6 écarté). | aucun | catalogue § 4 |
| D-CONSO-32 | 2026-12-09 | Bronze | TMJA : statut **intégrée** | 2024 seul | Source du défi retenue ; indicateurs servis : P4.5. | trafic en zone forestière | 136 sections 2019, 38 en 2024 (silver_tmja) |
| D-CONSO-33 | 2026-12-09 | Bronze | R500 : statut **écartée** | intégrer | Doublon simplifié de la BD TOPO (réseau principal seulement). | aucun | catalogue § 4 : doublon de la BD TOPO |
| D-CONSO-34 | 2026-12-09 | Bronze | OLD : statut **intégrée** | version complète (590 Mo) | Source du défi retenue ; indicateurs servis : P4.1. | interface forêt-habitat (P4.1) | Géoplateforme : DEBROUSSAILLEMENT LIGHT GPKG 2026-03-01, 77 Mo |
| D-CONSO-35 | 2026-12-09 | Bronze | GASPAR : statut **écartée** | intégrer | Aucun indicateur servi (P4.7 fusionné dans P4.1) ; grain communal redondant avec les OLD et la BD Forêt. | aucun | catalogue § 4 |
| D-CONSO-36 | 2026-12-09 | Bronze | FEST : statut **écartée** | intégrer | Référence 2019 sans dates exactes de déroulement : inutilisable au grain jour. | aucun | catalogue § 4 : référence 2019 |
| D-CONSO-37 | 2026-12-09 | Bronze | BDALTI : statut **à ingérer** | intégrer aujourd'hui | Non prioritaire aujourd'hui (P3.3, poids attendu faible dans les Landes de Gascogne) ; raster à agréger par carreau. | pente absente | catalogue § 4 : « coût faible, poids attendu faible » |
| D-CONSO-38 | 2026-12-09 | Bronze | FILO : statut **à ingérer** | intégrer aujourd'hui | Non prioritaire aujourd'hui : la population communale vient de geo.api et du RP ; Filosofi garde son rang 3 dans la règle de survivance de la population. | aucun pour l'instant | rang 3 de regles_survivance.csv (population) |
| D-CONSO-39 | 2026-12-09 | Bronze | TOUR : statut **intégrée** | aucune | Source hors défi retenue ; indicateurs servis : P4.2. | capacité touristique | 1 180 communes (silver_tourisme) |
| D-CONSO-40 | 2026-12-09 | Bronze | RP : statut **intégrée** | aucune | Source hors défi retenue ; indicateurs servis : P4.2. | résidences secondaires, population 2023 | 1 180 communes (silver_logement) |
| D-CONSO-41 | 2026-12-09 | Bronze | BALANCES : statut **à ingérer** | intégrer aujourd'hui | Paramètre budgétaire (P5.5) sans lien avec le grain du seuil ; à charger quand l'analyse de coût sera lancée. | aucun pour l'instant | catalogue § 4 : « optionnel » |
| D-CONSO-42 | 2026-12-09 | Bronze | CARBU : statut **écartée** | intégrer | Aucun lien avec le seuil : grain station × relevé ; une hypothèse de prix suffit comme paramètre de coût (P2.3). | aucun | grain station × relevé (catalogue § 1.2) |
| D-CONSO-43 | 2026-12-09 | Bronze | SPV : statut **référence documentaire** | saisir le barème en table | Texte réglementaire : barème à reporter comme paramètre de coût (P2.3), sans géolocalisation ni série. | paramètre de coût hors base | format texte (Légifrance) |
| D-CONSO-44 | 2026-12-09 | Bronze | SUFOSAT : statut **écartée** | demander aux auteurs | Aucune diffusion publique des cartes ; article sous licence CC BY-NC-ND. | aucun | catalogue § 1.2 : aucune plateforme de diffusion |
| D-CONSO-45 | 2026-12-09 | Bronze | BLITZ : statut **écartée** | intégrer l'archive limaps | Licence incompatible : données brutes réservées aux participants, usage pour l'analyse de risque et l'alerte exclu. | aucun | conditions d'usage Blitzortung (catalogue § 1.2) |
| D-CONSO-46 | 2026-12-09 | Bronze | COG : statut **intégrée** | aucune | Source hors défi retenue ; indicateurs servis : jointure communale, historisation. | passage au COG 2026, SCD 2 de dim_commune | 36 714 codes historiques (silver_passage_commune) |
| D-CONSO-47 | 2026-12-09 | Bronze | GEOAPI : statut **intégrée** | ADMIN seul | Référentiel nécessaire à l'entrepôt ; indicateurs servis : P4.2, jointure communale. | rang 1 de la population | 1 180 communes (silver_commune) |
| D-CONSO-48 | 2026-12-09 | Bronze | CALSCOL : statut **intégrée** | imputer les vacances antérieures | Référentiel nécessaire à l'entrepôt ; indicateurs servis : dim_date (vacances zone A). | dim_date.vacances_zone_a (NULL avant septembre 2017) | export data.education.gouv.fr : zone A (Bordeaux) à partir de 2017-2018 |
| D-CONSO-49 | 2026-12-09 | Bronze | FERIES : statut **intégrée** | calculer les fériés (Pâques) | Référentiel nécessaire à l'entrepôt ; indicateurs servis : dim_date (jours fériés). | dim_date.est_ferie | CSV Etalab 2006-2031 |
| D-CONSO-50 | 2026-12-09 | Bronze | CLC passe de « écartée » (catalogue § 4, revue du 20/11/2026) à « intégrée », au dernier rang de la survivance de l'occupation forestière | Garder CLC écartée | La consolidation demande une règle de survivance de l'occupation forestière avec BD Forêt, OCS GE et CLC : CLC sert de repli homogène (25 ha) et de contrôle de cohérence, jamais de source principale | Catalogue § 4 mis à jour ; aucun indicateur ne lit CLC en priorité | `regles_survivance.csv`, attribut `surface_foret_m2`, rang 3 |
| D-CONSO-51 | 2026-12-09 | Bronze | Trois référentiels hors catalogue sont déclarés au registre, avec le périmètre « entrepôt » : GEOAPI (communes, déjà utilisé sous le nom `communes`), CALSCOL (vacances scolaires) et FERIES (jours fériés) | Calculer les fériés et les vacances dans le code | `dim_date` doit porter les jours fériés et les vacances de la zone A (C7) : ces attributs viennent d'une source publiée, tracée et licenciée, pas d'un calcul caché | Fiches ajoutées au catalogue § 1.2 | `config/sources.yaml`, périmètre `entrepôt` |
