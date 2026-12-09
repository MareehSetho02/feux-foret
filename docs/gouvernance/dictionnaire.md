# Dictionnaire de données Gold

Généré par `python -m scripts.gouvernance.documenter` le 09/12/2026 à 23:10 depuis la base, le lignage relevé à l'exécution et les fichiers `definitions.csv` et `responsabilites.csv`. Ne pas modifier à la main.

34 tables, 366 colonnes. « Source et colonne » : colonne du fichier source, retrouvée par le contrat Silver dans les tables en amont ; « calculée » sinon.

### `dim_carreau`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (référentiels issus de sources ouvertes)
- Produite par : `etoile` ; lit : `dim_maille_meteo`, `silver_carreau_dfci`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `carreau_sk` | BIGINT | Clé de substitution du carreau DFCI | identifiant | calculée (voir règle) | md5 du code DFCI ; -1 si inconnu |
| `code_dfci` | VARCHAR | Code du carreau DFCI de 2 km | texte | DFCI « NOM » (silver_carreau_dfci) | tel que publié dans le carroyage DFCI |
| `maille_sk` | BIGINT | Clé de substitution de la maille météo | identifiant | calculée (voir règle) | md5 de la grille et de l'identifiant ; -1 si inconnue |
| `millesime` | VARCHAR | Édition de la donnée | texte | ADMIN « (registre) » (silver_admin_departement) | registre ou règle de survivance appliquée (D-CONSO-106) |
| `surface_m2` | DOUBLE | Surface | m² | SIM2 « LAMBX, LAMBY » (silver_maille_sim2) ; ADMIN « geometrie » (silver_admin_departement) ; DFCI « geom » (silver_carreau_dfci) |  |
| `centre` | GEOMETRY('EPSG:2154') | Centre géométrique de la maille ou du carreau | point Lambert 93 (EPSG:2154) | SIM2 « LAMBX, LAMBY » (silver_maille_sim2) ; DFCI « geom » (silver_carreau_dfci) |  |
| `geom` | GEOMETRY('EPSG:2154') | Géométrie de la maille ou du carreau | polygone Lambert 93 (EPSG:2154) | SIM2 « LAMBX, LAMBY » (silver_maille_sim2) ; ADMIN « geometrie » (silver_admin_departement) ; ADMIN « geometrie (département) » (silver_emprise) |  |

### `dim_cause`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (référentiels issus de sources ouvertes)
- Produite par : `etoile` ; lit : `silver_ref_cause`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `cause_sk` | BIGINT | Clé de substitution de la nature de cause | identifiant | calculée (voir règle) | md5 de la nature ; -1 si inconnue |
| `nature` | VARCHAR | Nature de la cause du feu | nomenclature BDIFF | BDIFF « ref_cause.csv : nature » (silver_ref_cause) | vide → « Inconnue » |
| `cause_groupe` | VARCHAR | Groupe de cause (humaine / naturelle / inconnue) | texte | BDIFF « ref_cause.csv : cause_groupe » (silver_ref_cause) | référentiel docs/modelisation/ref_cause.csv |
| `famille_causalite` | VARCHAR | Famille de facteurs associée à la cause | texte | BDIFF « ref_cause.csv : famille_causalite » (silver_ref_cause) | référentiel docs/modelisation/ref_cause.csv |

### `dim_commune`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (référentiels issus de sources ouvertes)
- Produite par : `etoile` ; lit : `dim_departement`, `int_commune`, `int_commune_version`, `silver_evenement_commune`, `silver_mouvement_commune`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `code_insee` | VARCHAR | Code INSEE de la commune pour cette version | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; RP « GEO » (silver_logement) | code historique de la table de passage COG |
| `code_insee_2026` | VARCHAR | Code INSEE de la commune au 1er janvier 2026 qui couvre cette version | code INSEE | calculée (voir règle) | table de passage COG 2003-2026 |
| `nom` | VARCHAR | Nom de la commune (type 1) | texte | GEOAPI « nom » (silver_commune) ; ADMIN « nom_officiel » (silver_admin_commune) ; ADMIN « nom_officiel » (silver_admin_departement) | nom officiel 2026 ; dernier libellé connu pour un code disparu |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; ADMIN « code_insee_du_departement » (silver_admin_commune) ; ADMIN « code_insee » (silver_admin_departement) |  |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `valide_du` | DATE | Début de validité de la version (incluse) | date | calculée (voir règle) | date d'effet COG |
| `valide_au` | DATE | Fin de validité de la version (exclue) | date | calculée (voir règle) | 9999-12-31 pour la version courante |
| `courante` | BOOLEAN | Vrai pour la version en vigueur de la commune | booléen | calculée (voir règle) | valide_au = 9999-12-31 |
| `num_version` | BIGINT | Numéro de version de la commune | entier | calculée (voir règle) | 1 pour la plus ancienne |
| `contour` | GEOMETRY('EPSG:2154') | Contour de la commune (version courante seulement) | polygone Lambert 93 (EPSG:2154) | calculée (voir règle) | survivance contour (D-CONSO-76) ; NULL pour une version passée |
| `point_interieur` | GEOMETRY('EPSG:2154') | Point garanti à l'intérieur du contour | point Lambert 93 (EPSG:2154) | calculée (voir règle) | ST_PointOnSurface |
| `contour_source` | VARCHAR | Source retenue pour le contour | code source | calculée (voir règle) | survivance (regles_survivance.csv) |
| `millesime_contour` | VARCHAR | Édition du contour communal | texte | calculée (voir règle) | registre ; NULL pour une version passée |

### `dim_date`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (référentiels issus de sources ouvertes)
- Produite par : `etoile` ; lit : `silver_jour_ferie`, `silver_vacances_scolaires`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `date_sk` | INTEGER | Clé de date | AAAAMMJJ | calculée (voir règle) | -1 si inconnue |
| `date` | DATE | Date du jour | date locale (Europe/Paris) | FERIES « date » (silver_jour_ferie) |  |
| `annee` | BIGINT | Année civile | année | calculée (voir règle) | extrait de date |
| `mois` | BIGINT | Mois | 1 à 12 | calculée (voir règle) |  |
| `jour` | BIGINT | Jour du mois | 1 à 31 | calculée (voir règle) |  |
| `jour_semaine` | BIGINT | Jour de la semaine ISO | 1 lundi à 7 dimanche | calculée (voir règle) |  |
| `semaine_iso` | BIGINT | Semaine ISO | 1 à 53 | calculée (voir règle) |  |
| `est_weekend` | BOOLEAN | Vrai le samedi ou le dimanche | booléen | calculée (voir règle) |  |
| `est_ferie` | BOOLEAN | Vrai un jour férié en France métropolitaine | booléen | calculée (voir règle) | source FERIES |
| `nom_ferie` | VARCHAR | Nom du jour férié | texte | calculée (voir règle) | plusieurs fêtes le même jour réunies |
| `vacances_zone_a` | BOOLEAN | Vrai un jour de vacances scolaires en zone A | booléen | calculée (voir règle) | NULL avant le 01/09/2017 (calendrier non publié) |
| `en_saison` | BOOLEAN | Vrai de juin à septembre | booléen | calculée (voir règle) | mois 6 à 9 |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |

### `dim_departement`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (référentiels issus de sources ouvertes)
- Produite par : `etoile` ; lit : `silver_admin_departement`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | ADMIN « code_insee » (silver_admin_departement) |  |
| `nom` | VARCHAR | Nom | texte | ADMIN « nom_officiel » (silver_admin_departement) |  |
| `code_region` | VARCHAR | Code INSEE de la région | code INSEE | ADMIN « code_insee_de_la_region » (silver_admin_departement) |  |

### `dim_facteur`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (référentiels issus de sources ouvertes)
- Produite par : `etoile` ; lit : —

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `facteur_sk` | BIGINT | Clé de substitution du facteur | identifiant | calculée (voir règle) | md5 du code ; -1 si inconnu |
| `code` | VARCHAR | Code du facteur explicatif | texte | calculée (voir règle) |  |
| `libelle` | VARCHAR | Libellé | texte | calculée (voir règle) |  |
| `unite` | VARCHAR | Unité du facteur | texte | calculée (voir règle) |  |
| `role` | VARCHAR | Rôle du facteur dans un ratio | numérateur / dénominateur / compte | calculée (voir règle) |  |
| `indicateur` | VARCHAR | Indicateur du cadrage auquel le facteur contribue | code | calculée (voir règle) |  |

### `dim_maille_meteo`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (référentiels issus de sources ouvertes)
- Produite par : `etoile` ; lit : `silver_maille_sim2`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `maille_sk` | BIGINT | Clé de substitution de la maille météo | identifiant | calculée (voir règle) | md5 de la grille et de l'identifiant ; -1 si inconnue |
| `grille` | VARCHAR | Grille météo de la maille | texte | calculée (voir règle) | SIM2 (EWDS à venir) |
| `id_maille` | VARCHAR | Identifiant de la maille météo | texte | SIM2 « LAMBX, LAMBY » (silver_maille_sim2) | « SIM2_<LAMBX>_<LAMBY> » |
| `pas_m` | INTEGER | Pas de la grille | m | calculée (voir règle) |  |
| `surface_m2` | DOUBLE | Surface | m² | SIM2 « LAMBX, LAMBY » (silver_maille_sim2) ; ADMIN « geometrie » (silver_admin_departement) |  |
| `centre` | GEOMETRY | Centre géométrique de la maille ou du carreau | point Lambert 93 (EPSG:2154) | SIM2 « LAMBX, LAMBY » (silver_maille_sim2) |  |
| `geom` | GEOMETRY | Géométrie de la maille ou du carreau | polygone Lambert 93 (EPSG:2154) | SIM2 « LAMBX, LAMBY » (silver_maille_sim2) ; ADMIN « geometrie » (silver_admin_departement) ; ADMIN « geometrie (département) » (silver_emprise) |  |

### `dim_source`

- Propriétaire : Responsable sources ; intendant : Responsable qualité et conformité
- Sensibilité : publique (état du registre des sources)
- Produite par : `etoile` ; lit : `meta_chargement`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `code` | VARCHAR | Code de la source dans le registre config/sources.yaml | texte | calculée (voir règle) |  |
| `libelle` | VARCHAR | Libellé | texte | calculée (voir règle) |  |
| `producteur` | VARCHAR | Producteur de la source | texte | calculée (voir règle) | registre |
| `perimetre` | VARCHAR | Périmètre de la source dans le registre | texte | calculée (voir règle) |  |
| `statut` | VARCHAR | Statut de la source dans le registre | intégrée / à ingérer / écartée / référence documentaire | calculée (voir règle) |  |
| `licence` | VARCHAR | Licence de réutilisation de la source | texte | calculée (voir règle) | registre |
| `millesime` | VARCHAR | Édition de la donnée | texte | calculée (voir règle) | registre ou règle de survivance appliquée (D-CONSO-106) |
| `fraicheur` | VARCHAR | Fréquence de mise à jour attendue de la source | texte | calculée (voir règle) | registre |
| `date_chargement` | DATE | Date du dernier chargement de la source | date | calculée (voir règle) | meta_chargement |

### `fct_commune_jour`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : commune_sk, date_sk (grille)
- Produite par : `etoile` ; lit : `dim_commune`, `dim_date`, `dim_departement`, `dim_source`, `fct_feu`, `fct_niveau_mdf`, `int_ifm_commune_jour`, `int_niveau_mdf_commune_jour`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `date_sk` | INTEGER | Clé de date | AAAAMMJJ | calculée (voir règle) | -1 si inconnue |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `niveau_source_sk` | BIGINT | Source retenue pour le niveau de danger | identifiant | calculée (voir règle) | survivance danger ; -1 si aucun niveau publié |
| `indice_source_sk` | BIGINT | Source retenue pour l'indice de danger continu | identifiant | calculée (voir règle) | survivance indice_danger ; -1 si aucune |
| `nb_feux` | BIGINT | Nombre de feux | feux | calculée (voir règle) | somme de fct_feu.nb_feux (1 par feu) |
| `surface_m2` | DOUBLE | Surface | m² | GEOAPI « surface » (silver_commune) ; BDIFF « Surface parcourue (m2) » (silver_feu) ; BDFORET « geom » (silver_foret) |  |
| `mdf_publie` | BOOLEAN | Vrai si un niveau Météo des forêts est publié ce jour pour le département | booléen | calculée (voir règle) |  |
| `niveau_mdf_j1` | INTEGER | Niveau Météo des forêts prévu à J+1 pour le département de la commune | 1 à 4 | calculée (voir règle) |  |
| `niveau_mdf_j2` | INTEGER | Niveau Météo des forêts prévu à J+2 pour le département de la commune | 1 à 4 | calculée (voir règle) |  |
| `ifm` | DOUBLE | Indice forêt météo (Fire Weather Index) approché | sans unité | calculée (voir règle) | Van Wagner 1987 sur SIM2 ; moyenne pondérée par la surface de la commune dans gold/fct_commune_jour (D-CONSO-81) |

### `fct_commune_saison`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : commune_sk, date_debut_saison_sk (grille)
- Produite par : `etoile` ; lit : `dim_cause`, `dim_commune`, `dim_date`, `dim_source`, `fct_feu`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `date_debut_saison_sk` | INTEGER | Clé de date du 1er juin de la saison | AAAAMMJJ | calculée (voir règle) |  |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `saison_non_publiee` | BOOLEAN | Vrai si la BDIFF n'est pas encore publiée pour la saison | booléen | calculée (voir règle) | saison > dernière année BDIFF |
| `nb_feux` | BIGINT | Nombre de feux | feux | calculée (voir règle) | somme de fct_feu.nb_feux (1 par feu) |
| `nb_feux_humains` | BIGINT | Feux de cause humaine | feux | calculée (voir règle) |  |
| `nb_malveillance` | BIGINT | Feux de malveillance | feux | calculée (voir règle) |  |
| `nb_accidentels` | BIGINT | Feux de cause accidentelle | feux | calculée (voir règle) |  |
| `nb_involontaires_particulier` | BIGINT | Feux involontaires causés par des particuliers | feux | calculée (voir règle) |  |
| `nb_feux_naturels` | BIGINT | Feux de cause naturelle | feux | calculée (voir règle) |  |
| `nb_cause_inconnue` | BIGINT | Feux de cause inconnue | feux | calculée (voir règle) |  |
| `surface_m2` | DOUBLE | Surface | m² | GEOAPI « surface » (silver_commune) ; BDIFF « Surface parcourue (m2) » (silver_feu) ; ADMIN « geometrie » (silver_admin_commune) |  |
| `surface_foret_m2` | DOUBLE | Surface boisée | m² | BDIFF « Surface forêt (m2) » (silver_feu) |  |

### `fct_detection_satellite`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : id_detection (transaction)
- Produite par : `etoile` ; lit : `dim_commune`, `dim_source`, `int_commune`, `int_detection_effis`, `silver_surface_brulee_effis`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `id_detection` | VARCHAR | Identifiant de la détection satellite | texte | calculée (voir règle) | « EFFIS\|<id> » |
| `date_sk` | INTEGER | Clé de date | AAAAMMJJ | calculée (voir règle) | -1 si inconnue |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `debut_utc` | TIMESTAMP | Début du feu détecté par satellite | UTC | EFFIS « FIREDATE » (silver_surface_brulee_effis) | EFFIS FIREDATE |
| `fin_utc` | TIMESTAMP | Fin du feu détecté par satellite | UTC | EFFIS « FINALDATE » (silver_surface_brulee_effis) | EFFIS FINALDATE ; NULL si non publiée |
| `statut_rapprochement` | VARCHAR | Résultat du rapprochement avec la BDIFF | texte | calculée (voir règle) | rapproché, revue, distinct, sans candidat (D-CONSO-86) |
| `id_feu_rapproche` | VARCHAR | Feu BDIFF rapproché du contour (attribut dégénéré) | texte | calculée (voir règle) | rapprochement BDIFF ↔ EFFIS (D-CONSO-86) ; NULL sans rapprochement |
| `score` | DOUBLE | Score de rapprochement BDIFF ↔ EFFIS | 0 à 1 | calculée (voir règle) | 0.4 proximité + 0.35 dates + 0.25 rapport des surfaces (D-CONSO-86) |
| `nb_detections` | INTEGER | Nombre de détections agrégées dans le contour | détections | calculée (voir règle) | 1 pour EFFIS |
| `surface_m2` | DOUBLE | Surface brûlée du contour EFFIS | m² | GEOAPI « surface » (silver_commune) ; BDIFF « Surface parcourue (m2) » (silver_feu) ; EFFIS « AREA_HA » (silver_surface_brulee_effis) | EFFIS AREA_HA × 10 000 |
| `surface_contour_m2` | DOUBLE | Surface du contour EFFIS | m² | EFFIS « geom » (silver_surface_brulee_effis) | ST_Area |

### `fct_facteur_commune`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : commune_sk, facteur_sk (grille)
- Produite par : `etoile` ; lit : `dim_commune`, `dim_facteur`, `dim_source`, `int_commune`, `int_foret_brulee_commune_effis`, `int_foret_commune_bdforet`, `int_foret_commune_clc`, `int_foret_commune_ocsge`, `int_old_commune`, `int_route_foret_commune`, `int_trafic_foret_commune_2019`, `silver_commune`, `silver_logement`, `silver_tourisme`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `facteur_sk` | BIGINT | Clé de substitution du facteur | identifiant | calculée (voir règle) | md5 du code ; -1 si inconnu |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `millesime` | VARCHAR | Édition de la donnée | texte | GEOAPI « (registre) » (silver_commune) ; BDFORET « (nom de l'archive) » (silver_foret) ; BDTOPO « (nom de l'archive) » (silver_route) | registre ou règle de survivance appliquée (D-CONSO-106) |
| `valeur` | DOUBLE | Valeur du facteur pour la commune | unité de dim_facteur | calculée (voir règle) |  |

### `fct_facteur_commune_saison`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : commune_sk, facteur_sk, date_debut_saison_sk (grille)
- Produite par : `etoile` ; lit : `dim_commune`, `dim_facteur`, `dim_source`, `fct_facteur_commune`, `int_foret_brulee_commune_saison_effis`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `facteur_sk` | BIGINT | Clé de substitution du facteur | identifiant | calculée (voir règle) | md5 du code ; -1 si inconnu |
| `date_debut_saison_sk` | INTEGER | Clé de date du 1er juin de la saison | AAAAMMJJ | calculée (voir règle) |  |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `millesime` | VARCHAR | Édition de la donnée | texte | GEOAPI « (registre) » (silver_commune) ; BDFORET « (nom de l'archive) » (silver_foret) ; BDTOPO « (nom de l'archive) » (silver_route) | registre ou règle de survivance appliquée (D-CONSO-106) |
| `valeur` | DOUBLE | Valeur du facteur pour la commune | unité de dim_facteur | calculée (voir règle) |  |

### `fct_feu`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : id_feu (transaction)
- Produite par : `etoile` ; lit : `dim_cause`, `dim_departement`, `dim_source`, `int_commune_version`, `silver_feu`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `id_feu` | VARCHAR | Identifiant BDIFF du feu | texte | BDIFF « Année + Numéro » (silver_feu) | « année-numéro » |
| `date_sk` | INTEGER | Clé de date | AAAAMMJJ | calculée (voir règle) | -1 si inconnue |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `cause_sk` | BIGINT | Clé de substitution de la nature de cause | identifiant | calculée (voir règle) | md5 de la nature ; -1 si inconnue |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `alerte_paris` | TIMESTAMP | Date et heure de première alerte du feu | heure de Paris | BDIFF « Date de première alerte » (silver_feu) | BDIFF « Date de première alerte » lue en heure locale |
| `certitude_cause` | INTEGER | Certitude de la cause déclarée | 1 à 3 | BDIFF « Nature, Précision de la donnée » (silver_feu) | 1 inconnue, 2 fiche partielle ou non valide, 3 déclarée et valide |
| `precision_surfaces` | VARCHAR | Précision des surfaces déclarées dans la BDIFF | texte | BDIFF « Précision des surfaces » (silver_feu) | vide → « Non renseignée » |
| `nb_feux` | INTEGER | Nombre de feux | feux | calculée (voir règle) | somme de fct_feu.nb_feux (1 par feu) |
| `surface_m2` | DOUBLE | Surface parcourue par le feu | m² | BDIFF « Surface parcourue (m2) » (silver_feu) ; ADMIN « geometrie » (silver_admin_departement) | BDIFF « Surface parcourue (m2) » |
| `surface_foret_m2` | DOUBLE | Surface de forêt parcourue par le feu | m² | BDIFF « Surface forêt (m2) » (silver_feu) | BDIFF « Surface forêt (m2) » |

### `fct_intervention_sdis`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : departement_sk, annee, nature_intervention, categorie_sdis (instantané)
- Produite par : `etoile` ; lit : `dim_departement`, `dim_source`, `silver_intervention_sdis`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `annee` | INTEGER | Année de l'observation | année | ISDIS « (nom du fichier) » (silver_intervention_sdis) |  |
| `date_sk` | INTEGER | Clé de date | AAAAMMJJ | calculée (voir règle) | -1 si inconnue |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `nature_intervention` | VARCHAR | Nature d'intervention des statistiques SDIS | texte | ISDIS « (en-têtes de mesure) » (silver_intervention_sdis) | tel que publié par ISDIS |
| `categorie_sdis` | VARCHAR | Catégorie du SDIS dans les statistiques nationales | texte | ISDIS « Catégorie / Catégorie A » (silver_intervention_sdis) | tel que publié par ISDIS |
| `nombre` | BIGINT | Nombre d'interventions | interventions | ISDIS « (valeurs de mesure) » (silver_intervention_sdis) |  |

### `fct_meteo_maille_jour`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : maille_sk, date_sk (grille)
- Produite par : `etoile` ; lit : `dim_maille_meteo`, `dim_source`, `int_ifm_maille_jour`, `silver_meteo_sim2`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `maille_sk` | BIGINT | Clé de substitution de la maille météo | identifiant | calculée (voir règle) | md5 de la grille et de l'identifiant ; -1 si inconnue |
| `date_sk` | INTEGER | Clé de date | AAAAMMJJ | calculée (voir règle) | -1 si inconnue |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `preliq_mm` | DOUBLE | Précipitations liquides | mm | SIM2 « PRELIQ » (silver_meteo_sim2) | SIM2 PRELIQ |
| `prenei_mm` | DOUBLE | Précipitations solides | mm | SIM2 « PRENEI » (silver_meteo_sim2) | SIM2 PRENEI |
| `t_moy_c` | DOUBLE | Température moyenne | °C | SIM2 « T » (silver_meteo_sim2) | SIM2 T |
| `tinf_h_c` | DOUBLE | Température minimale | °C | SIM2 « TINF_H » (silver_meteo_sim2) | SIM2 TINF_H |
| `tsup_h_c` | DOUBLE | Température maximale | °C | SIM2 « TSUP_H » (silver_meteo_sim2) | SIM2 TSUP_H |
| `ff_ms` | DOUBLE | Vitesse moyenne du vent à 10 m | m/s | SIM2 « FF » (silver_meteo_sim2) | SIM2 FF |
| `hu_pct` | DOUBLE | Humidité relative moyenne | % | SIM2 « HU » (silver_meteo_sim2) | SIM2 HU |
| `swi` | DOUBLE | Indice d'humidité des sols | sans unité | SIM2 « SWI » (silver_meteo_sim2) | SIM2 SWI |
| `sswi_10j` | DOUBLE | Indice standardisé d'humidité des sols sur 10 jours | sans unité | SIM2 « SSWI_10J » (silver_meteo_sim2) | SIM2 SSWI_10J |
| `etp_mm` | DOUBLE | Évapotranspiration potentielle | mm | SIM2 « ETP » (silver_meteo_sim2) | SIM2 ETP |
| `evap_mm` | DOUBLE | Évapotranspiration réelle | mm | SIM2 « EVAP » (silver_meteo_sim2) | SIM2 EVAP |
| `wg_racine` | DOUBLE | Contenu en eau de la zone racinaire | SIM2 | SIM2 « WG_RACINE » (silver_meteo_sim2) | SIM2 WG_RACINE |
| `ffmc` | DOUBLE | Indice d'humidité des combustibles légers (Fine Fuel Moisture Code) | sans unité | calculée (voir règle) | Van Wagner 1987 (D-CONSO-81) |
| `dmc` | DOUBLE | Indice d'humidité de l'humus (Duff Moisture Code) | sans unité | calculée (voir règle) | Van Wagner 1987 (D-CONSO-81) |
| `dc` | DOUBLE | Indice de sécheresse (Drought Code) de la méthode canadienne | sans unité | calculée (voir règle) | Van Wagner 1987 (D-CONSO-81) |
| `isi` | DOUBLE | Indice de propagation initiale (Initial Spread Index) | sans unité | calculée (voir règle) | Van Wagner 1987 (D-CONSO-81) |
| `bui` | DOUBLE | Indice d'accumulation (Buildup Index) de la méthode canadienne | sans unité | calculée (voir règle) | Van Wagner 1987 à partir de DMC et DC (D-CONSO-81) |
| `ifm` | DOUBLE | Indice forêt météo (Fire Weather Index) approché | sans unité | calculée (voir règle) | Van Wagner 1987 sur SIM2 ; moyenne pondérée par la surface de la commune dans gold/fct_commune_jour (D-CONSO-81) |

### `fct_niveau_mdf`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (faits issus de sources ouvertes ; un feu est localisé à la commune sans donnée personnelle)
- Grain : departement_sk, date_validite_sk, echeance (transaction)
- Produite par : `etoile` ; lit : `dim_departement`, `dim_source`, `silver_niveau_mdf`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `date_validite_sk` | INTEGER | Clé de date de validité du niveau MDF | AAAAMMJJ | calculée (voir règle) | date d'émission + 1 (J1) ou + 2 (J2) |
| `date_emission_sk` | INTEGER | Clé de date d'émission du niveau MDF | AAAAMMJJ | calculée (voir règle) |  |
| `echeance` | VARCHAR | Échéance de la prévision Météo des forêts | J1 ou J2 | MDF « niveau_j1 / niveau_j2 » (silver_niveau_mdf) |  |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `niveau` | INTEGER | Niveau de danger Météo des forêts | 1 faible à 4 très élevé | MDF « niveau_j1 / niveau_j2 » (silver_niveau_mdf) |  |

### `gold_commune_combustible`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (marts dérivés de l'étoile)
- Produite par : `marts` ; lit : `dim_commune`, `dim_facteur`, `fct_facteur_commune`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; TOUR « GEO » (silver_tourisme) |  |
| `surface_commune_ha` | DOUBLE | Surface de la commune | ha | calculée (voir règle) | aire du contour (D-CONSO-96) |
| `surface_foret_ha` | DOUBLE | Surface boisée sur pied | ha | calculée (voir règle) | BD Forêt coupée par édition (D-CONSO-89), moins la forêt brûlée depuis l'édition (masque EFFIS, D-CONSO-123 ; contours antérieurs au 1er juin de la saison dans gold_commune_combustible_saison, au 1er juin de la saison du score dans gold_commune_combustible) |
| `surface_coniferes_ha` | DOUBLE | Surface de forêt de conifères sur pied | ha | calculée (voir règle) | BD Forêt coupée par édition, moins les conifères brûlés depuis l'édition (masque EFFIS, D-CONSO-123 ; contours antérieurs au 1er juin de la saison dans gold_commune_combustible_saison, au 1er juin de la saison du score dans gold_commune_combustible) |
| `surface_pin_maritime_ha` | DOUBLE | Surface de pin maritime sur pied | ha | calculée (voir règle) | BD Forêt coupée par édition, moins le pin maritime brûlé depuis l'édition (masque EFFIS, D-CONSO-123 ; contours antérieurs au 1er juin de la saison dans gold_commune_combustible_saison, au 1er juin de la saison du score dans gold_commune_combustible) |
| `surface_lande_ha` | DOUBLE | Surface de lande | ha | calculée (voir règle) | BD Forêt coupée par édition |
| `surface_sans_couvert_ha` | DOUBLE | Surface de forêt sans couvert (coupe ou incendie) non brûlée depuis l'édition | ha | calculée (voir règle) | BD Forêt coupée par édition moins le masque EFFIS (au 1er juin de la saison pour gold_commune_combustible_saison ; D-CONSO-123) |
| `taux_boisement` | DOUBLE | Part de la commune couverte de forêt | fraction 0-1 | calculée (voir règle) | surface_foret_ha / surface_commune_ha |
| `part_coniferes` | DOUBLE | Part des conifères dans la forêt | fraction 0-1 | calculée (voir règle) | surface_coniferes_ha / surface_foret_ha |
| `part_sans_couvert` | DOUBLE | Part de forêt sans couvert | fraction 0-1 | calculée (voir règle) | surface_sans_couvert_ha / surface_foret_ha (deux surfaces sur pied ; D-CONSO-123) |
| `surface_foret_edition_ha` | DOUBLE | Surface boisée de l'édition BD Forêt (avant soustraction des feux) | ha | calculée (voir règle) | BD Forêt coupée par édition (D-CONSO-89) |
| `surface_foret_brulee_ha` | DOUBLE | Forêt brûlée depuis l'édition BD Forêt | ha | calculée (voir règle) | masque EFFIS : forêt BD Forêt incluse dans un contour EFFIS postérieur à l'édition et antérieur au 1er juin de la saison (saison du score dans gold_commune_combustible ; D-CONSO-123) |

### `gold_commune_combustible_saison`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (marts dérivés de l'étoile)
- Produite par : `marts` ; lit : `dim_commune`, `dim_facteur`, `fct_facteur_commune`, `fct_facteur_commune_saison`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; TOUR « GEO » (silver_tourisme) |  |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |
| `surface_foret_ha` | DOUBLE | Surface boisée sur pied | ha | calculée (voir règle) | BD Forêt coupée par édition (D-CONSO-89), moins la forêt brûlée depuis l'édition (masque EFFIS, D-CONSO-123 ; contours antérieurs au 1er juin de la saison dans gold_commune_combustible_saison, au 1er juin de la saison du score dans gold_commune_combustible) |
| `surface_coniferes_ha` | DOUBLE | Surface de forêt de conifères sur pied | ha | calculée (voir règle) | BD Forêt coupée par édition, moins les conifères brûlés depuis l'édition (masque EFFIS, D-CONSO-123 ; contours antérieurs au 1er juin de la saison dans gold_commune_combustible_saison, au 1er juin de la saison du score dans gold_commune_combustible) |
| `surface_pin_maritime_ha` | DOUBLE | Surface de pin maritime sur pied | ha | calculée (voir règle) | BD Forêt coupée par édition, moins le pin maritime brûlé depuis l'édition (masque EFFIS, D-CONSO-123 ; contours antérieurs au 1er juin de la saison dans gold_commune_combustible_saison, au 1er juin de la saison du score dans gold_commune_combustible) |
| `surface_lande_ha` | DOUBLE | Surface de lande | ha | calculée (voir règle) | BD Forêt coupée par édition |
| `surface_sans_couvert_ha` | DOUBLE | Surface de forêt sans couvert (coupe ou incendie) non brûlée depuis l'édition | ha | calculée (voir règle) | BD Forêt coupée par édition moins le masque EFFIS (au 1er juin de la saison pour gold_commune_combustible_saison ; D-CONSO-123) |
| `taux_boisement` | DOUBLE | Part de la commune couverte de forêt | fraction 0-1 | calculée (voir règle) | surface_foret_ha / surface_commune_ha |
| `part_coniferes` | DOUBLE | Part des conifères dans la forêt | fraction 0-1 | calculée (voir règle) | surface_coniferes_ha / surface_foret_ha |
| `part_sans_couvert` | DOUBLE | Part de forêt sans couvert | fraction 0-1 | calculée (voir règle) | surface_sans_couvert_ha / surface_foret_ha (deux surfaces sur pied ; D-CONSO-123) |
| `surface_foret_brulee_ha` | DOUBLE | Forêt brûlée depuis l'édition BD Forêt | ha | calculée (voir règle) | masque EFFIS : forêt BD Forêt incluse dans un contour EFFIS postérieur à l'édition et antérieur au 1er juin de la saison (saison du score dans gold_commune_combustible ; D-CONSO-123) |

### `gold_commune_jour`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (marts dérivés de l'étoile)
- Produite par : `marts` ; lit : `dim_commune`, `dim_date`, `fct_commune_jour`, `fct_feu`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; BDIFF « Code INSEE » (silver_feu) |  |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; BDIFF « Département » (silver_feu) ; MDF « num_dep » (silver_niveau_mdf) |  |
| `date` | DATE | Date du jour | date locale (Europe/Paris) | BDIFF « Date de première alerte » (silver_feu) ; FERIES « date » (silver_jour_ferie) |  |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |
| `niveau_j1` | INTEGER | Niveau Météo des forêts prévu à J+1 | 1 à 4 | calculée (voir règle) |  |
| `niveau_j2` | INTEGER | Niveau Météo des forêts prévu à J+2 | 1 à 4 | calculée (voir règle) |  |
| `nb_feux` | BIGINT | Nombre de feux | feux | calculée (voir règle) | somme de fct_feu.nb_feux (1 par feu) |

### `gold_commune_route`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (marts dérivés de l'étoile)
- Produite par : `marts` ; lit : `dim_commune`, `dim_facteur`, `fct_facteur_commune`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; TOUR « GEO » (silver_tourisme) |  |
| `km_routes_foret` | DOUBLE | Linéaire de routes revêtues en forêt | km | calculée (voir règle) | BD TOPO dans la zone forêt + 50 m (D-CONSO-82) |
| `km_chemins_foret` | DOUBLE | Linéaire de chemins carrossables en forêt | km | calculée (voir règle) | BD TOPO dans la zone forêt + 50 m (D-CONSO-82) |
| `km_sentiers_foret` | DOUBLE | Linéaire de sentiers en forêt | km | calculée (voir règle) | BD TOPO dans la zone forêt + 50 m (D-CONSO-82) |
| `densite_routes_km_km2_foret` | DOUBLE | Linéaire de routes revêtues en forêt par km² de forêt | km/km² | calculée (voir règle) | km_routes_foret / (surface_foret_ha / 100) |
| `vehicules_km_jour_foret` | DOUBLE | Trafic parcouru dans la zone forêt | véhicules·km/jour | calculée (voir règle) | TMJA × longueur dans la zone forêt + 50 m (D-CONSO-79) |

### `gold_commune_saison`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (marts dérivés de l'étoile)
- Produite par : `marts` ; lit : `dim_commune`, `fct_commune_saison`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; BDIFF « Code INSEE » (silver_feu) |  |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; BDIFF « Département » (silver_feu) ; ADMIN « code_insee_du_departement » (silver_admin_commune) |  |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |
| `nb_feux` | BIGINT | Nombre de feux | feux | calculée (voir règle) | somme de fct_feu.nb_feux (1 par feu) |
| `nb_feux_humains` | BIGINT | Feux de cause humaine | feux | calculée (voir règle) |  |
| `nb_malveillance` | BIGINT | Feux de malveillance | feux | calculée (voir règle) |  |
| `nb_accidentels` | BIGINT | Feux de cause accidentelle | feux | calculée (voir règle) |  |
| `nb_involontaires_particulier` | BIGINT | Feux involontaires causés par des particuliers | feux | calculée (voir règle) |  |
| `nb_feux_naturels` | BIGINT | Feux de cause naturelle | feux | calculée (voir règle) |  |
| `nb_cause_inconnue` | BIGINT | Feux de cause inconnue | feux | calculée (voir règle) |  |
| `saison_non_publiee` | BOOLEAN | Vrai si la BDIFF n'est pas encore publiée pour la saison | booléen | calculée (voir règle) | saison > dernière année BDIFF |
| `malveillance_5_saisons_prec` | HUGEINT | Feux de malveillance des 5 saisons précédentes | feux | calculée (voir règle) | fenêtre glissante sur les saisons antérieures |
| `malveillance_10_saisons_prec` | HUGEINT | Feux de malveillance des 10 saisons précédentes | feux | calculée (voir règle) | fenêtre glissante sur les saisons antérieures |
| `feux_5_saisons_prec` | HUGEINT | Feux des 5 saisons précédentes | feux | calculée (voir règle) | fenêtre glissante sur les saisons antérieures (aucune saison future) |
| `feux_10_saisons_prec` | HUGEINT | Feux des 10 saisons précédentes | feux | calculée (voir règle) | fenêtre glissante sur les saisons antérieures (aucune saison future) |
| `nb_saisons_dispo_5` | BIGINT | Nombre de saisons antérieures disponibles dans la fenêtre de 5 | saisons | calculée (voir règle) |  |

### `gold_commune_tourisme`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (marts dérivés de l'étoile)
- Produite par : `marts` ; lit : `dim_commune`, `dim_facteur`, `fct_facteur_commune`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; TOUR « GEO » (silver_tourisme) |  |
| `population_2026` | INTEGER | Population légale de la commune | habitants | calculée (voir règle) | survivance population (D-CONSO-75) |
| `chambres_hotel` | DOUBLE | Nombre de chambres d'hôtel | chambres | TOUR « OBS_VALUE (I551, PLACE) » (silver_tourisme) | INSEE capacité d'hébergement touristique |
| `emplacements_camping` | DOUBLE | Nombre d'emplacements de camping | emplacements | TOUR « OBS_VALUE (I553, PLACE) » (silver_tourisme) | INSEE capacité d'hébergement touristique |
| `lits_autres_hebergements` | DOUBLE | Lits des autres hébergements collectifs | lits | TOUR « OBS_VALUE (I552, BEDPLACE) » (silver_tourisme) | INSEE capacité d'hébergement touristique |
| `residences_secondaires` | DOUBLE | Nombre de résidences secondaires | logements | RP « OBS_VALUE (DWELLINGS_OCS_DW_SEC_DW_OCC) » (silver_logement) | INSEE recensement |
| `capacite_touristique_lits` | DOUBLE | Capacité d'accueil touristique en lits pondérés | lits | calculée (voir règle) | chambres d'hôtel × 2 + emplacements de camping × 3 + résidences secondaires × 5 + autres lits (D-CONSO-84) |
| `taux_fonction_touristique` | DOUBLE | Lits touristiques par habitant | lits/habitant | calculée (voir règle) | capacite_touristique_lits / population_2026 |
| `population_estivale_max` | DOUBLE | Population maximale en été | habitants | calculée (voir règle) | population_2026 + capacite_touristique_lits |

### `gold_evaluation_regles`

- Propriétaire : Chef·fe de projet ; intendant : Responsable qualité et conformité
- Sensibilité : interne (résultat non validé) (évaluation de règles d'alerte ; diffusion après validation avec le SDIS 33)
- Produite par : `indicateurs` ; lit : `gold_commune_combustible_saison`, `gold_commune_jour`, `gold_commune_route`, `gold_commune_saison`, `gold_commune_tourisme`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `regle` | VARCHAR | Règle de déclenchement évaluée | texte | calculée (voir règle) | scripts/analysis/indicateurs.py REGLES |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; BDIFF « Département » (silver_feu) ; MDF « num_dep » (silver_niveau_mdf) |  |
| `feux` | HUGEINT | Nombre de feux de saison sur la période évaluée | feux | calculée (voir règle) | dénominateur de rappel |
| `feux_couverts` | HUGEINT | Feux tombés un jour où la règle déclenche | feux | calculée (voir règle) | numérateur de rappel |
| `commune_jours` | BIGINT | Nombre de commune-jours de saison évalués | commune-jours | calculée (voir règle) | dénominateur de charge |
| `commune_jours_declenches` | BIGINT | Nombre de commune-jours où la règle déclenche une alerte | commune-jours | calculée (voir règle) | numérateur de charge ; dénominateur de part_fausses_alertes |
| `fausses_alertes` | BIGINT | Commune-jours déclenchés sans aucun feu | commune-jours | calculée (voir règle) | numérateur de part_fausses_alertes |
| `rappel` | DOUBLE | Part des feux couverts par la règle | fraction 0-1 | calculée (voir règle) | feux_couverts / feux |
| `charge` | DOUBLE | Part des commune-jours où la règle déclenche une alerte | fraction 0-1 | calculée (voir règle) | commune_jours_declenches / commune_jours (dénominateur stocké à côté) |
| `part_fausses_alertes` | DOUBLE | Part des alertes sans feu | fraction 0-1 | calculée (voir règle) | fausses_alertes / commune_jours_declenches |

### `gold_feu_cause`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (marts dérivés de l'étoile)
- Produite par : `marts` ; lit : `dim_cause`, `dim_commune`, `dim_date`, `dim_departement`, `fct_feu`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `id_feu` | VARCHAR | Identifiant BDIFF du feu | texte | BDIFF « Année + Numéro » (silver_feu) | « année-numéro » |
| `annee` | INTEGER | Année de l'observation | année | BDIFF « Année » (silver_feu) ; RP « TIME_PERIOD » (silver_logement) |  |
| `date` | DATE | Date du jour | date locale (Europe/Paris) | BDIFF « Date de première alerte » (silver_feu) ; FERIES « date » (silver_jour_ferie) |  |
| `en_saison` | BOOLEAN | Vrai de juin à septembre | booléen | BDIFF « Date de première alerte » (silver_feu) | mois 6 à 9 |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; BDIFF « Département » (silver_feu) ; ADMIN « code_insee_du_departement » (silver_admin_commune) |  |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; BDIFF « Code INSEE » (silver_feu) |  |
| `surface_m2` | DOUBLE | Surface | m² | GEOAPI « surface » (silver_commune) ; BDIFF « Surface parcourue (m2) » (silver_feu) ; ADMIN « geometrie » (silver_admin_commune) |  |
| `nature` | VARCHAR | Nature de la cause du feu | nomenclature BDIFF | BDIFF « Nature » (silver_feu) ; BDIFF « ref_cause.csv : nature » (silver_ref_cause) | vide → « Inconnue » |
| `cause_groupe` | VARCHAR | Groupe de cause (humaine / naturelle / inconnue) | texte | BDIFF « ref_cause.csv : cause_groupe » (silver_ref_cause) | référentiel docs/modelisation/ref_cause.csv |
| `famille_causalite` | VARCHAR | Famille de facteurs associée à la cause | texte | BDIFF « ref_cause.csv : famille_causalite » (silver_ref_cause) | référentiel docs/modelisation/ref_cause.csv |
| `certitude_cause` | INTEGER | Certitude de la cause déclarée | 1 à 3 | BDIFF « Nature, Précision de la donnée » (silver_feu) | 1 inconnue, 2 fiche partielle ou non valide, 3 déclarée et valide |
| `certitude_libelle` | VARCHAR | Libellé de la certitude de la cause | texte | calculée (voir règle) | libellé de certitude_cause |

### `gold_indice_causalite`

- Propriétaire : Chef·fe de projet ; intendant : Responsable qualité et conformité
- Sensibilité : interne (résultat non validé) (indice issu d'un modèle ; sensible aux colinéarités (D-CONSO-98) ; diffusion après validation avec le SDIS 33)
- Produite par : `indicateurs` ; lit : `gold_commune_combustible_saison`, `gold_commune_route`, `gold_commune_saison`, `gold_commune_tourisme`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; BDIFF « Code INSEE » (silver_feu) |  |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; BDIFF « Département » (silver_feu) ; BDFORET « (nom de l'archive) » (silver_foret) |  |
| `feux_attendus_saison` | DOUBLE | Nombre de feux attendus sur une saison | feux | calculée (voir règle) | prévision du modèle de Poisson (scripts/analysis/indicateurs.py) |
| `indice_causalite` | DOUBLE | Rang de la commune selon les feux attendus | fraction 0-1 | calculée (voir règle) | rang centile de feux_attendus_saison |
| `classe` | INTEGER | Classe de risque de l'indice de causalité | 1 à 5 | BDTOPO « nature » (silver_route) ; EFFIS « CLASS » (silver_surface_brulee_effis) | quintile du rang de feux_attendus_saison |
| `sous_indice_combustible` | DOUBLE | Rang de la contribution de la famille combustible | fraction 0-1 | calculée (voir règle) | rang centile |
| `sous_indice_routes_trafic` | DOUBLE | Rang de la contribution de la famille routes et trafic | fraction 0-1 | calculée (voir règle) | rang centile |
| `sous_indice_tourisme_population` | DOUBLE | Rang de la contribution de la famille tourisme et population | fraction 0-1 | calculée (voir règle) | rang centile |
| `sous_indice_malveillance` | DOUBLE | Rang de la contribution de la famille malveillance | fraction 0-1 | calculée (voir règle) | rang centile |
| `famille_dominante` | VARCHAR | Famille de facteurs dont la contribution au risque prévu est la plus forte | texte | calculée (voir règle) | argmax des contributions par famille du modèle de Poisson |

### `gold_mdf_jour`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (marts dérivés de l'étoile)
- Produite par : `marts` ; lit : `dim_date`, `dim_departement`, `fct_niveau_mdf`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | MDF « num_dep » (silver_niveau_mdf) ; ADMIN « code_insee » (silver_admin_departement) |  |
| `date` | DATE | Date du jour | date locale (Europe/Paris) | FERIES « date » (silver_jour_ferie) |  |
| `niveau_j1` | INTEGER | Niveau Météo des forêts prévu à J+1 | 1 à 4 | calculée (voir règle) |  |
| `niveau_j2` | INTEGER | Niveau Météo des forêts prévu à J+2 | 1 à 4 | calculée (voir règle) |  |
| `revision` | INTEGER | Écart entre les niveaux J1 et J2 pour la même date de validité | niveaux | calculée (voir règle) | niveau_j1 − niveau_j2 |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |

### `pont_carreau_commune`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (pont de surfaces)
- Grain : carreau_sk, commune_sk (pont)
- Produite par : `etoile` ; lit : `dim_carreau`, `dim_commune`, `dim_source`, `int_carreau_commune`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `carreau_sk` | BIGINT | Clé de substitution du carreau DFCI | identifiant | calculée (voir règle) | md5 du code DFCI ; -1 si inconnu |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `millesime_carreau` | VARCHAR | Édition du carroyage DFCI | texte | calculée (voir règle) | registre |
| `millesime_commune` | VARCHAR | Édition du contour communal | texte | calculée (voir règle) | registre |
| `surface_m2` | DOUBLE | Surface | m² | GEOAPI « surface » (silver_commune) ; BDFORET « geom » (silver_foret) ; SIM2 « LAMBX, LAMBY » (silver_maille_sim2) |  |
| `surface_foret_m2` | DOUBLE | Surface boisée | m² | calculée (voir règle) |  |

### `v_commune_courante`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (vues de l'étoile)
- Produite par : `etoile` ; lit : `dim_commune`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; RP « GEO » (silver_logement) |  |
| `code_insee_2026` | VARCHAR | Code INSEE de la commune au 1er janvier 2026 qui couvre cette version | code INSEE | calculée (voir règle) | table de passage COG 2003-2026 |
| `nom` | VARCHAR | Nom | texte | GEOAPI « nom » (silver_commune) ; ADMIN « nom_officiel » (silver_admin_commune) ; ADMIN « nom_officiel » (silver_admin_departement) |  |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; ADMIN « code_insee_du_departement » (silver_admin_commune) ; ADMIN « code_insee » (silver_admin_departement) |  |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `valide_du` | DATE | Début de validité de la version (incluse) | date | calculée (voir règle) | date d'effet COG |
| `valide_au` | DATE | Fin de validité de la version (exclue) | date | calculée (voir règle) | 9999-12-31 pour la version courante |
| `courante` | BOOLEAN | Vrai pour la version en vigueur de la commune | booléen | calculée (voir règle) | valide_au = 9999-12-31 |
| `num_version` | BIGINT | Numéro de version de la commune | entier | calculée (voir règle) | 1 pour la plus ancienne |
| `contour` | GEOMETRY('EPSG:2154') | Contour de la commune (version courante seulement) | polygone Lambert 93 (EPSG:2154) | calculée (voir règle) | survivance contour (D-CONSO-76) ; NULL pour une version passée |
| `point_interieur` | GEOMETRY('EPSG:2154') | Point garanti à l'intérieur du contour | point Lambert 93 (EPSG:2154) | calculée (voir règle) | ST_PointOnSurface |
| `contour_source` | VARCHAR | Source retenue pour le contour | code source | calculée (voir règle) | survivance (regles_survivance.csv) |
| `millesime_contour` | VARCHAR | Édition du contour communal | texte | calculée (voir règle) | registre ; NULL pour une version passée |

### `v_commune_jour`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (vues de l'étoile)
- Produite par : `etoile` ; lit : `dim_commune`, `dim_date`, `dim_departement`, `dim_source`, `fct_commune_jour`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `date` | DATE | Date du jour | date locale (Europe/Paris) | BDIFF « Date de première alerte » (silver_feu) ; FERIES « date » (silver_jour_ferie) |  |
| `annee` | BIGINT | Année de l'observation | année | BDIFF « Année » (silver_feu) ; RP « TIME_PERIOD » (silver_logement) |  |
| `mois` | BIGINT | Mois | 1 à 12 | calculée (voir règle) |  |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |
| `en_saison` | BOOLEAN | Vrai de juin à septembre | booléen | BDIFF « Date de première alerte » (silver_feu) | mois 6 à 9 |
| `jour_semaine` | BIGINT | Jour de la semaine ISO | 1 lundi à 7 dimanche | calculée (voir règle) |  |
| `est_weekend` | BOOLEAN | Vrai le samedi ou le dimanche | booléen | calculée (voir règle) |  |
| `est_ferie` | BOOLEAN | Vrai un jour férié en France métropolitaine | booléen | calculée (voir règle) | source FERIES |
| `vacances_zone_a` | BOOLEAN | Vrai un jour de vacances scolaires en zone A | booléen | calculée (voir règle) | NULL avant le 01/09/2017 (calendrier non publié) |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; BDIFF « Département » (silver_feu) ; MDF « num_dep » (silver_niveau_mdf) |  |
| `nom_departement` | VARCHAR | Nom du département | texte | calculée (voir règle) | dim_departement.nom |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; BDIFF « Code INSEE » (silver_feu) |  |
| `nom_commune` | VARCHAR | Nom de la commune | texte | calculée (voir règle) | dim_commune.nom (version de la commune à la date du fait) |
| `nb_feux` | BIGINT | Nombre de feux | feux | calculée (voir règle) | somme de fct_feu.nb_feux (1 par feu) |
| `surface_m2` | DOUBLE | Surface | m² | GEOAPI « surface » (silver_commune) ; BDIFF « Surface parcourue (m2) » (silver_feu) ; BDFORET « geom » (silver_foret) |  |
| `mdf_publie` | BOOLEAN | Vrai si un niveau Météo des forêts est publié ce jour pour le département | booléen | calculée (voir règle) |  |
| `niveau_mdf_j1` | INTEGER | Niveau Météo des forêts prévu à J+1 pour le département de la commune | 1 à 4 | calculée (voir règle) |  |
| `niveau_mdf_j2` | INTEGER | Niveau Météo des forêts prévu à J+2 pour le département de la commune | 1 à 4 | calculée (voir règle) |  |
| `ifm` | DOUBLE | Indice forêt météo (Fire Weather Index) approché | sans unité | calculée (voir règle) | Van Wagner 1987 sur SIM2 ; moyenne pondérée par la surface de la commune dans gold/fct_commune_jour (D-CONSO-81) |
| `source` | VARCHAR | Code au registre de la source de la mesure principale | code | calculée (voir règle) | dim_source.code : BDIFF (v_feu), source du niveau de danger (v_commune_jour), MDF (v_niveau_mdf) ; D-CONSO-125 |
| `statut_source` | VARCHAR | Statut au registre de la source de la mesure principale | intégrée / à ingérer / écartée / référence documentaire | calculée (voir règle) | dim_source.statut de la colonne source (D-CONSO-125) |
| `source_feux` | VARCHAR | Code au registre de la source des feux du jour | code | calculée (voir règle) | dim_source.code de fct_commune_jour.source_sk (BDIFF) |
| `source_indice` | VARCHAR | Code au registre de la source de l'indice de danger continu | code | calculée (voir règle) | dim_source.code de fct_commune_jour.indice_source_sk ; -1 « inconnu » si aucun indice |

### `v_detection_satellite_courante`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (vues de l'étoile)
- Produite par : `etoile` ; lit : `dim_commune`, `fct_detection_satellite`, `v_commune_courante`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `id_detection` | VARCHAR | Identifiant de la détection satellite | texte | calculée (voir règle) | « EFFIS\|<id> » |
| `date_sk` | INTEGER | Clé de date | AAAAMMJJ | calculée (voir règle) | -1 si inconnue |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `debut_utc` | TIMESTAMP | Début du feu détecté par satellite | UTC | EFFIS « FIREDATE » (silver_surface_brulee_effis) | EFFIS FIREDATE |
| `fin_utc` | TIMESTAMP | Fin du feu détecté par satellite | UTC | EFFIS « FINALDATE » (silver_surface_brulee_effis) | EFFIS FINALDATE ; NULL si non publiée |
| `statut_rapprochement` | VARCHAR | Résultat du rapprochement avec la BDIFF | texte | calculée (voir règle) | rapproché, revue, distinct, sans candidat (D-CONSO-86) |
| `id_feu_rapproche` | VARCHAR | Feu BDIFF rapproché du contour (attribut dégénéré) | texte | calculée (voir règle) | rapprochement BDIFF ↔ EFFIS (D-CONSO-86) ; NULL sans rapprochement |
| `score` | DOUBLE | Score de rapprochement BDIFF ↔ EFFIS | 0 à 1 | calculée (voir règle) | 0.4 proximité + 0.35 dates + 0.25 rapport des surfaces (D-CONSO-86) |
| `nb_detections` | INTEGER | Nombre de détections agrégées dans le contour | détections | calculée (voir règle) | 1 pour EFFIS |
| `surface_m2` | DOUBLE | Surface | m² | GEOAPI « surface » (silver_commune) ; BDIFF « Surface parcourue (m2) » (silver_feu) ; EFFIS « AREA_HA » (silver_surface_brulee_effis) |  |
| `surface_contour_m2` | DOUBLE | Surface du contour EFFIS | m² | EFFIS « geom » (silver_surface_brulee_effis) | ST_Area |
| `commune_courante_sk` | BIGINT | Version courante de la commune qui couvre aujourd'hui le lieu du fait | identifiant | calculée (voir règle) | via code_insee_2026 (D-CONSO-105) ; -1 si introuvable |

### `v_feu`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (vues de l'étoile)
- Produite par : `etoile` ; lit : `dim_cause`, `dim_commune`, `dim_date`, `dim_departement`, `dim_source`, `fct_commune_jour`, `fct_feu`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `id_feu` | VARCHAR | Identifiant BDIFF du feu | texte | BDIFF « Année + Numéro » (silver_feu) | « année-numéro » |
| `date` | DATE | Date du jour | date locale (Europe/Paris) | BDIFF « Date de première alerte » (silver_feu) ; FERIES « date » (silver_jour_ferie) |  |
| `annee` | BIGINT | Année de l'observation | année | BDIFF « Année » (silver_feu) ; RP « TIME_PERIOD » (silver_logement) |  |
| `mois` | BIGINT | Mois | 1 à 12 | calculée (voir règle) |  |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |
| `en_saison` | BOOLEAN | Vrai de juin à septembre | booléen | BDIFF « Date de première alerte » (silver_feu) | mois 6 à 9 |
| `alerte_paris` | TIMESTAMP | Date et heure de première alerte du feu | heure de Paris | BDIFF « Date de première alerte » (silver_feu) | BDIFF « Date de première alerte » lue en heure locale |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | GEOAPI « codeDepartement » (silver_commune) ; BDIFF « Département » (silver_feu) ; MDF « num_dep » (silver_niveau_mdf) |  |
| `nom_departement` | VARCHAR | Nom du département | texte | calculée (voir règle) | dim_departement.nom |
| `code_insee` | VARCHAR | Code INSEE de la commune (géographie 2026) | code INSEE | COG « CODGEO_2026 » (silver_passage_commune) ; GEOAPI « code » (silver_commune) ; BDIFF « Code INSEE » (silver_feu) |  |
| `code_insee_2026` | VARCHAR | Code INSEE de la commune au 1er janvier 2026 qui couvre cette version | code INSEE | calculée (voir règle) | table de passage COG 2003-2026 |
| `nom_commune` | VARCHAR | Nom de la commune | texte | calculée (voir règle) | dim_commune.nom (version de la commune à la date du fait) |
| `cause` | VARCHAR | Cause déclarée du feu (nature) | texte | calculée (voir règle) | dim_cause.nature |
| `cause_groupe` | VARCHAR | Groupe de cause (humaine / naturelle / inconnue) | texte | BDIFF « ref_cause.csv : cause_groupe » (silver_ref_cause) | référentiel docs/modelisation/ref_cause.csv |
| `famille_causalite` | VARCHAR | Famille de facteurs associée à la cause | texte | BDIFF « ref_cause.csv : famille_causalite » (silver_ref_cause) | référentiel docs/modelisation/ref_cause.csv |
| `certitude_cause` | INTEGER | Certitude de la cause déclarée | 1 à 3 | BDIFF « Nature, Précision de la donnée » (silver_feu) | 1 inconnue, 2 fiche partielle ou non valide, 3 déclarée et valide |
| `precision_surfaces` | VARCHAR | Précision des surfaces déclarées dans la BDIFF | texte | BDIFF « Précision des surfaces » (silver_feu) | vide → « Non renseignée » |
| `surface_m2` | DOUBLE | Surface | m² | GEOAPI « surface » (silver_commune) ; BDIFF « Surface parcourue (m2) » (silver_feu) ; BDFORET « geom » (silver_foret) |  |
| `surface_foret_m2` | DOUBLE | Surface boisée | m² | BDIFF « Surface forêt (m2) » (silver_feu) |  |
| `niveau_mdf_j1` | INTEGER | Niveau Météo des forêts prévu à J+1 pour le département de la commune | 1 à 4 | calculée (voir règle) |  |
| `niveau_mdf_j2` | INTEGER | Niveau Météo des forêts prévu à J+2 pour le département de la commune | 1 à 4 | calculée (voir règle) |  |
| `source` | VARCHAR | Code au registre de la source de la mesure principale | code | calculée (voir règle) | dim_source.code : BDIFF (v_feu), source du niveau de danger (v_commune_jour), MDF (v_niveau_mdf) ; D-CONSO-125 |
| `statut_source` | VARCHAR | Statut au registre de la source de la mesure principale | intégrée / à ingérer / écartée / référence documentaire | calculée (voir règle) | dim_source.statut de la colonne source (D-CONSO-125) |

### `v_feu_courante`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (vues de l'étoile)
- Produite par : `etoile` ; lit : `dim_commune`, `fct_feu`, `v_commune_courante`, `v_feu`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `id_feu` | VARCHAR | Identifiant BDIFF du feu | texte | BDIFF « Année + Numéro » (silver_feu) | « année-numéro » |
| `date_sk` | INTEGER | Clé de date | AAAAMMJJ | calculée (voir règle) | -1 si inconnue |
| `commune_sk` | BIGINT | Clé de substitution de la version de commune | identifiant | calculée (voir règle) | md5 du code INSEE et du début de validité ; -1 si inconnue |
| `departement_sk` | BIGINT | Clé de substitution du département | identifiant | calculée (voir règle) | md5 du numéro ; -1 si inconnu |
| `cause_sk` | BIGINT | Clé de substitution de la nature de cause | identifiant | calculée (voir règle) | md5 de la nature ; -1 si inconnue |
| `source_sk` | BIGINT | Source de la ligne | identifiant | calculée (voir règle) | clé de dim_source ; -1 si inconnue |
| `alerte_paris` | TIMESTAMP | Date et heure de première alerte du feu | heure de Paris | BDIFF « Date de première alerte » (silver_feu) | BDIFF « Date de première alerte » lue en heure locale |
| `certitude_cause` | INTEGER | Certitude de la cause déclarée | 1 à 3 | BDIFF « Nature, Précision de la donnée » (silver_feu) | 1 inconnue, 2 fiche partielle ou non valide, 3 déclarée et valide |
| `precision_surfaces` | VARCHAR | Précision des surfaces déclarées dans la BDIFF | texte | BDIFF « Précision des surfaces » (silver_feu) | vide → « Non renseignée » |
| `nb_feux` | INTEGER | Nombre de feux | feux | calculée (voir règle) | somme de fct_feu.nb_feux (1 par feu) |
| `surface_m2` | DOUBLE | Surface | m² | GEOAPI « surface » (silver_commune) ; BDIFF « Surface parcourue (m2) » (silver_feu) ; BDFORET « geom » (silver_foret) |  |
| `surface_foret_m2` | DOUBLE | Surface boisée | m² | BDIFF « Surface forêt (m2) » (silver_feu) |  |
| `commune_courante_sk` | BIGINT | Version courante de la commune qui couvre aujourd'hui le lieu du fait | identifiant | calculée (voir règle) | via code_insee_2026 (D-CONSO-105) ; -1 si introuvable |

### `v_niveau_mdf`

- Propriétaire : Responsable pipeline et modèle ; intendant : Responsable qualité et conformité
- Sensibilité : publique (données ouvertes) (vues de l'étoile)
- Produite par : `etoile` ; lit : `dim_date`, `dim_departement`, `dim_source`, `fct_niveau_mdf`

| Colonne | Type | Définition | Unité | Source et colonne | Règle |
| --- | --- | --- | --- | --- | --- |
| `num_dep` | VARCHAR | Numéro du département | 2 caractères | MDF « num_dep » (silver_niveau_mdf) ; ADMIN « code_insee » (silver_admin_departement) |  |
| `nom_departement` | VARCHAR | Nom du département | texte | calculée (voir règle) | dim_departement.nom |
| `date_validite` | DATE | Date de validité du niveau MDF | date | MDF « date » (silver_niveau_mdf) | dim_date.date de date_validite_sk |
| `date_emission` | DATE | Date d'émission du niveau MDF | date | MDF « date » (silver_niveau_mdf) | dim_date.date de date_emission_sk |
| `echeance` | VARCHAR | Échéance de la prévision Météo des forêts | J1 ou J2 | MDF « niveau_j1 / niveau_j2 » (silver_niveau_mdf) |  |
| `niveau` | INTEGER | Niveau de danger Météo des forêts | 1 faible à 4 très élevé | MDF « niveau_j1 / niveau_j2 » (silver_niveau_mdf) |  |
| `annee` | BIGINT | Année de l'observation | année | calculée (voir règle) |  |
| `mois` | BIGINT | Mois | 1 à 12 | calculée (voir règle) |  |
| `saison` | BIGINT | Année de la saison (juin à septembre) | année | calculée (voir règle) |  |
| `en_saison` | BOOLEAN | Vrai de juin à septembre | booléen | calculée (voir règle) | mois 6 à 9 |
| `source` | VARCHAR | Code au registre de la source de la mesure principale | code | calculée (voir règle) | dim_source.code : BDIFF (v_feu), source du niveau de danger (v_commune_jour), MDF (v_niveau_mdf) ; D-CONSO-125 |
| `statut_source` | VARCHAR | Statut au registre de la source de la mesure principale | intégrée / à ingérer / écartée / référence documentaire | calculée (voir règle) | dim_source.statut de la colonne source (D-CONSO-125) |

