# Triage du catalogue des sources

Généré par `python -m scripts.gouvernance.triage` depuis le registre [`config/sources.yaml`](../../config/sources.yaml). Ne pas modifier à la main : on modifie le registre, puis on régénère.

Règle (C2, C9) : une source sans indicateur servi, sans géolocalisation exploitable ou à licence incompatible est `écartée`, avec son motif. Chaque statut est tracé dans le journal de décisions (`D-CONSO-xx`).

| Statut | Nombre |
| --- | --- |
| intégrée | 19 |
| à ingérer | 10 |
| référence documentaire | 3 |
| écartée | 17 |
| **Total** | **49** |

## Sources du défi (§ 1.1)

| Code | Statut | Motif | Grain natif | Clé de jointure | Licence | Fraîcheur | Indicateurs servis | Tables silver |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ADMIN | intégrée | Source retenue. | commune ; département | code INSEE ; numéro de département | Licence Ouverte 2.0 (IGN ; API data.gouv indisponible le 09/12/2026, à confirmer) | COG 2026 | jointure communale, contours | `silver_admin_commune`, `silver_admin_departement`, `silver_emprise` |
| BDFORET | intégrée | Source retenue. | polygone d'au moins 0,5 ha | géométrie | Licence Ouverte / Open Licence 2.0 (Etalab, IGN) | 33 : 10/05/2017 ; 40 et 47 : 01/10/2018 (antérieures aux feux de 2022) | P1.1, P3.2, P4.1 | `silver_foret` |
| BDIFF | intégrée | Source retenue. | 1 feu de forêt localisé à la commune | Code INSEE + Date de première alerte | Conditions BDIFF : citer la source et la date d'extraction | 2006 à 2025 | P1.1, P1.2, P2.6, P3.4, P4.9 | `silver_feu` |
| BDTOPO | intégrée | Source retenue. | objet vectoriel (tronçon de route) | géométrie ; insee_commune_gauche / _droite | Licence Ouverte / Open Licence 2.0 (Etalab, IGN) | édition du 15/09/2026 | P4.1, P4.5, P5.1, P5.3, P5.4 | `silver_route` |
| CLC | intégrée | Source retenue. | polygone d'au moins 25 ha | géométrie | Licence Ouverte / Open Licence (fr-lo) | millésime 2018 | P3.2 | `silver_clc` |
| DFCI | intégrée | Source retenue. | carreau de 2 km × 2 km | identifiant à 6 caractères (ex. KD42F7) | Licence Ouverte / Open Licence (fr-lo) | publication du 07/06/2016 | P5.3, P5.4, cartographie au carreau | `silver_carreau_dfci` |
| EFFIS | intégrée | Source retenue. | 1 surface brûlée cartographiée (≈ 30 ha et plus) | géométrie + FIREDATE | Réutilisation avec mention « © European Union, EFFIS » (politique de réutilisation de la Commission) : à confirmer sur la page Data & services | 2000 à aujourd'hui | P1.1, P3.2 | `silver_surface_brulee_effis` |
| ISDIS | intégrée | Source retenue. | département × année | Numéro (département) + Année | Licence Ouverte / Open Licence (fr-lo) | 2008 à 2024 | P5.2, P5.6 | `silver_intervention_sdis` |
| MDF | intégrée | Source retenue. | département × jour d'émission × échéance (J1, J2) | num_dep + date (+1 jour pour J1, +2 pour J2) | Licence Ouverte / Open Licence 2.0 (Etalab) | saisons 2024, 2025, 2026 | P1.3, P3.1 | `silver_niveau_mdf` |
| OCSGE | intégrée | Source retenue. | polygone (couverture × usage) | géométrie | Licence Ouverte / Open Licence 2.0 (Etalab, IGN) | 33 et 40 : 2018, 2021, 2024 ; 47 : 2017, 2021, 2024 (premier et dernier millésimes chargés) | P3.2, P4.1 | `silver_ocsge` |
| OLD | intégrée | Source retenue. | zone soumise aux OLD (massif + tampon de 200 m) | géométrie ; numéro de département | Licence Ouverte / Open Licence 2.0 (Etalab, IGN) | édition du 01/03/2026 | P4.1 | `silver_zone_old` |
| SIM2 | intégrée | Source retenue. | maille 8 km × jour | LAMBX, LAMBY (Lambert II étendu, hm) + DATE (AAAAMMJJ) | Licence Ouverte / Open Licence 2.0 (Etalab) | 1958 à aujourd'hui ; chargé 2006 à 2026 | P1.3, P3.1 | `silver_maille_sim2`, `silver_meteo_sim2` |
| TMJA | intégrée | Source retenue. | section de route nationale × année | route + prD/prF ; géométrie | Licence Ouverte / Open Licence (fr-lo) | millésimes 2019 et 2024 | P4.5 | `silver_tmja` |
| ARTIF | à ingérer | Non prioritaire aujourd'hui (P4.1 en complément de la BD TOPO et des OLD). | commune × période | code INSEE | Licence Ouverte 2.0 | 2009 à 2023 (fichiers fonciers) | P4.1 | aucun |
| EWDS | à ingérer | Compte requis : l'API EWDS (cdsapi) demande une clé (variables EWDS_API_URL, EWDS_API_KEY, vides pour l'instant). | grille 0,25° × jour | latitude, longitude + date | CC-BY 4.0 (catalogue) | 1940 à aujourd'hui | P3.1 | `silver_meteo_ewds` |
| FIRMS | à ingérer | Compte requis : l'API FIRMS demande une clé MAP_KEY (variable FIRMS_MAP_KEY, vide pour l'instant). | 1 détection (point de 375 m à 1 km) | latitude, longitude + acq_date (UTC) | NASA : données libres, citation demandée (à confirmer sur la page FIRMS) | 2000 (MODIS), 2012 (VIIRS) à aujourd'hui | P1.1 | `silver_detection_firms` |
| FORPUB | à ingérer | Non prioritaire aujourd'hui (P3.2, P4.3 en complément) ; WFS ONF disponible. | forêt ou parcelle publique | géométrie | Licence Ouverte 2.0 | état actuel | P3.2, P4.3 | aucun |
| LIDAR | à ingérer | Volume : dalles de 50 cm sur trois départements ; à agréger hors pipeline (hauteur de végétation par carreau) avant ingestion. | pixel 50 cm | géométrie | Licence Ouverte 2.0 | 2021 à aujourd'hui | P3.2, P3.3 | aucun |
| OSM | à ingérer | Volume (PBF national de plusieurs Go) et licence ODbL à partage à l'identique : extrait régional et décision de licence de l'entrepôt à prendre avant ingestion. | objet (nœud, chemin) avec tags | géométrie | ODbL (odc-odbl) | état actuel | P4.3, P4.5, P5.1, P5.3, P5.4 | aucun |
| PRS | à ingérer | Non prioritaire aujourd'hui (P5.1) ; licence non précisée sur data.gouv, à confirmer avant ingestion. | point | géométrie | non précisée (notspecified) | état actuel | P5.1 | aucun |
| DOC | référence documentaire | Documents (doctrine, seuils prévus) : règles à saisir à la main, sans géolocalisation ni série. | document | aucune | documents publics | version en vigueur | P1.3, P2.4 | aucun |
| SNSDIS | référence documentaire | Rapports PDF : chiffres (budget, effectifs) à reporter à la main comme paramètres, pas de table exploitable. | SDIS × année | département + année | à vérifier (publication officielle) | éditions 2014 à 2025 | P5.5 | aucun |
| AROME | écartée | Prévisions sans archive : aucun historique pour caler un seuil. À reconsidérer pour le calcul opérationnel de 2027. | maille 1,3 km × heure | latitude, longitude + heure | Licence Ouverte 2.0 (à vérifier, API data.gouv indisponible) | prévisions récentes | aucun | aucun |
| ARPEGE | écartée | Prévisions sans archive, maille de 11 km : aucun historique pour caler un seuil. | maille 11 km × heure | latitude, longitude + heure | Licence Ouverte 2.0 (à vérifier, API data.gouv indisponible) | prévisions récentes | aucun | aucun |
| BDORTHO | écartée | Aucun indicateur servi : orthophotographie (pixel de 20 cm) sans traitement d'image prévu. | pixel 20 cm | géométrie | Licence Ouverte 2.0 | millésimes successifs | aucun | aucun |
| EGM | écartée | Aucun indicateur servi : échelle 1/1 000 000 trop grossière. | objet à petite échelle | géométrie | à vérifier (API data.gouv indisponible) | annuelle | aucun | aucun |
| ERA5 | écartée | Aucun indicateur servi : pas de variable de foudre dans « ERA5 single levels » ; le FWI dérivé d'ERA5 est déjà publié par EWDS. | maille 0,25° × heure | latitude, longitude + heure | Licence Copernicus (compte requis) | 1940 à aujourd'hui | aucun | aucun |
| FEST | écartée | Référence 2019 sans dates exactes de déroulement : inutilisable au grain jour. | 1 festival | code INSEE ; géocodage xy | Licence Ouverte 2.0 | référence 2019 | aucun | aucun |
| GASPAR | écartée | Aucun indicateur servi (P4.7 fusionné dans P4.1) ; grain communal redondant avec les OLD et la BD Forêt. | commune × risque ou procédure | code INSEE | Licence Ouverte (fr-lo) | mise à jour continue | aucun | aucun |
| GEOFLA | écartée | Remplacée par ADMIN EXPRESS COG (contours) et la table de passage du COG (historique des codes) ; dernière édition 2016. | commune | code INSEE | Licence Ouverte (fr-lo) | 1997 à 2016 | aucun | aucun |
| ONFNAT | écartée | Aucun indicateur servi. | observation | géométrie | Licence Ouverte 2.0 | variable | aucun | aucun |
| PYRO | écartée | Aucune géolocalisation exploitable (images annotées) ; P2.1 écarté. | 1 image | aucune | Licence Ouverte 2.0 | 2024 | aucun | aucun |
| R500 | écartée | Doublon simplifié de la BD TOPO (réseau principal seulement). | tronçon du réseau principal | géométrie | à vérifier (API data.gouv indisponible) | dernier millésime | aucun | aucun |
| RESBIO | écartée | Aucun indicateur servi ; licence non précisée sur data.gouv. | réserve | géométrie | non précisée (notspecified) | état actuel | aucun | aucun |
| RPG | écartée | P4.6 écarté : les causes « travaux » ne font que 3,4 % des feux d'été en Gironde. | parcelle × année | géométrie + année | Licence Ouverte 2.0 | 2007 à aujourd'hui | aucun | aucun |
| S1 | écartée | Traitement d'images radar trop lourd pour l'apport attendu (coupes, P4.6 écarté). | pixel 10 m × passage | géométrie + date | Licence Ouverte (fr-lo) | 2014 à aujourd'hui | aucun | aucun |

## Sources hors défi (§ 1.2)

| Code | Statut | Motif | Grain natif | Clé de jointure | Licence | Fraîcheur | Indicateurs servis | Tables silver |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COG | intégrée | Source retenue. | code commune ayant existé depuis 2003 ; mouvement de commune | code INSEE | Licence Ouverte / Open Licence 2.0 (Etalab) | géographie au 01/01/2026 | jointure communale, historisation | `silver_passage_commune`, `silver_evenement_commune`, `silver_mouvement_commune` |
| RP | intégrée | Source retenue. | commune × année | code INSEE | Licence Ouverte / Open Licence 2.0 (Etalab) | millésime 2023 | P4.2 | `silver_logement` |
| TOUR | intégrée | Source retenue. | commune × année | code INSEE (géographie 2025) | Licence Ouverte / Open Licence 2.0 (Etalab) | millésime 2025 | P4.2 | `silver_tourisme` |
| BALANCES | à ingérer | Paramètre budgétaire (P5.5) sans lien avec le grain du seuil ; à charger quand l'analyse de coût sera lancée. | établissement × compte × exercice | SIREN du SDIS + exercice | Licence Ouverte 2.0 | 2010 à aujourd'hui | P2.3, P5.5 | aucun |
| BDALTI | à ingérer | Non prioritaire aujourd'hui (P3.3, poids attendu faible dans les Landes de Gascogne) ; raster à agréger par carreau. | pixel 25 m | géométrie | Licence Ouverte 2.0 (IGN) | stable | P3.2, P3.3 | aucun |
| FILO | à ingérer | Non prioritaire aujourd'hui : la population communale vient de geo.api et du RP ; Filosofi garde son rang 3 dans la règle de survivance de la population. | carreau de 200 m | identifiant de carreau ; géométrie | Licence Ouverte 2.0 (INSEE) | 2019 | P4.2 | aucun |
| SPV | référence documentaire | Texte réglementaire : barème à reporter comme paramètre de coût (P2.3), sans géolocalisation ni série. | grade × date d'effet | grade | texte officiel (réutilisation libre) | révisions successives | P2.3 | aucun |
| BLITZ | écartée | Licence incompatible : données brutes réservées aux participants, usage pour l'analyse de risque et l'alerte exclu. | 1 impact (point, heure) | latitude, longitude + heure | conditions d'usage restrictives | archives réservées | aucun | aucun |
| CARBU | écartée | Aucun lien avec le seuil : grain station × relevé ; une hypothèse de prix suffit comme paramètre de coût (P2.3). | station × relevé | code postal ; coordonnées | à vérifier (API data.gouv sans licence renvoyée) | historique annuel | aucun | aucun |
| SUFOSAT | écartée | Aucune diffusion publique des cartes ; article sous licence CC BY-NC-ND. | pixel ou polygone × date | géométrie + date | CC BY-NC-ND (article), données non diffusées | 2018 à aujourd'hui (à vérifier) | aucun | aucun |

## Référentiels propres à l'entrepôt

| Code | Statut | Motif | Grain natif | Clé de jointure | Licence | Fraîcheur | Indicateurs servis | Tables silver |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CALSCOL | intégrée | Source retenue. | période de vacances × zone × population | dates + zone | Licence Ouverte / Open Licence 2.0 (Etalab) | années scolaires 2017-2018 et suivantes (zone A, Bordeaux) | dim_date (vacances zone A) | `silver_vacances_scolaires` |
| FERIES | intégrée | Source retenue. | jour férié | date | Licence Ouverte / Open Licence 2.0 (Etalab) | 2006 à 2031 | dim_date (jours fériés) | `silver_jour_ferie` |
| GEOAPI | intégrée | Source retenue. | commune | code INSEE | Licence Ouverte / Open Licence 2.0 (Etalab) | COG 2026, population légale en vigueur | P4.2, jointure communale | `silver_commune` |
