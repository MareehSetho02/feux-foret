"""Modèle dimensionnel (C7) : dimensions conformes et tables de faits.

Lit uniquement les tables int_* de la consolidation, les silver_* de référence
(dates, causes, sources) et le registre. Règles :
- une ligne « -1 Inconnu » dans chaque dimension ; une clé introuvable vaut -1 ;
- clés de substitution *_sk stables : dérivées de la clé naturelle (md5), jamais
  d'un ordre de chargement ; la clé de date est AAAAMMJJ ;
- numérateur et dénominateur stockés, jamais un ratio ;
- source_sk sur chaque ligne de fait ;
- aucune jointure directe entre faits (les marts passent par les dimensions).
Grain de chaque table : docs/modelisation/matrice_bus.md. Historisation (C8) : type SCD
de chaque attribut dans meta_scd_attribut ; vues du territoire courant v_*_courante.

Usage : python -m scripts.modele.etoile
"""
from __future__ import annotations

from scripts import meta, registre
from scripts.config import connect, console_utf8
from scripts.consolidation import survivance
from scripts.consolidation.cadre import creer, existe, temp, valeur

FIN_OUVERTE = "9999-12-31"


def sk(nature: str, cle: str) -> str:
    """Expression SQL d'une clé de substitution stable (BIGINT positif)."""
    return f"('0x' || left(md5('{nature}|' || ({cle})), 15))::BIGINT"


def millesime(code: str) -> str:
    """Millésime déclaré au registre, en littéral SQL (couches statiques)."""
    m = registre.source(code).get("millesime")
    return "NULL::VARCHAR" if m is None else "'" + str(m).replace("'", "''") + "'"


def date_sk(expr: str) -> str:
    return f"coalesce(CAST(strftime({expr}, '%Y%m%d') AS INTEGER), -1)"


def periode(con) -> tuple[int, int]:
    """Saisons couvertes : de la première année du registre à la dernière saison de feux
    publiée par la BDIFF. Aucune année n'est fixée en dur (D-CONSO-120)."""
    return registre.emprise()["annee_debut"], int(valeur(con, "SELECT max(year(date)) FROM silver_feu"))


def bornes_calendrier(con) -> tuple[str, str]:
    """dim_date : du 1er janvier de la première année au 31 décembre qui suit la dernière
    date de donnée (feux, météo, MDF), pour qu'une saison en cours ait toujours ses dates."""
    a0 = registre.emprise()["annee_debut"]
    fin = valeur(con, """SELECT max(d) FROM (SELECT max(date) AS d FROM silver_feu
        UNION ALL SELECT max(date) FROM silver_meteo_sim2
        UNION ALL SELECT max(date_validite) FROM silver_niveau_mdf)""")
    return f"{a0}-01-01", f"{fin.year + 1}-12-31"


# ============================================================== dimensions
def dim_date(con):
    date_min, date_max = bornes_calendrier(con)
    temp(con, "_vac", """SELECT date_debut, date_reprise, description FROM silver_vacances_scolaires
        WHERE population IN ('-', 'Élèves')""")
    # couverture : à partir du 1er septembre de la première année scolaire publiée
    debut_cal = valeur(con, "SELECT min(left(annee_scolaire, 4)) || '-09-01' FROM silver_vacances_scolaires")
    creer(con, "dim_date", f"""
        WITH j AS (SELECT CAST(range AS DATE) AS date
                   FROM range(DATE '{date_min}', DATE '{date_max}' + 1, INTERVAL 1 DAY))
        SELECT CAST(strftime(j.date, '%Y%m%d') AS INTEGER) AS date_sk, j.date,
               year(j.date) AS annee, month(j.date) AS mois, day(j.date) AS jour,
               isodow(j.date) AS jour_semaine, weekofyear(j.date) AS semaine_iso,
               isodow(j.date) >= 6 AS est_weekend,
               f.date IS NOT NULL AS est_ferie, f.nom AS nom_ferie,
               -- vacances de la zone A (académie de Bordeaux) : NULL avant le premier
               -- calendrier publié (pas d'imputation)
               CASE WHEN j.date < DATE '{debut_cal}' THEN NULL
                    ELSE EXISTS (SELECT 1 FROM _vac v WHERE j.date >= v.date_debut
                                 AND j.date < v.date_reprise) END AS vacances_zone_a,
               month(j.date) BETWEEN 6 AND 9 AS en_saison,
               CASE WHEN month(j.date) BETWEEN 6 AND 9 THEN year(j.date) END AS saison
        FROM j LEFT JOIN silver_jour_ferie f USING (date)
        UNION ALL
        SELECT -1, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'Inconnu', NULL, NULL, NULL""",
          "etoile", couche="gold")


def dim_departement(con):
    creer(con, "dim_departement", f"""
        SELECT {sk('departement', 'num_dep')} AS departement_sk, num_dep, nom, code_region
        FROM silver_admin_departement WHERE dans_etude
        UNION ALL SELECT -1, '-1', 'Inconnu', NULL""", "etoile", couche="gold")


def dim_commune(con):
    """Versions de communes (SCD 2). Le nom est de type 1 : nom officiel 2026 pour
    un code en vigueur, dernier libellé connu pour un code disparu. Le contour
    n'est connu que pour la version courante (ADMIN EXPRESS 2026) : NULL pour les
    versions passées (anachronisme évité, voir journal)."""
    creer(con, "dim_commune", f"""
        WITH lib AS (   -- dernier libellé connu d'un code disparu
            SELECT code, arg_max(libelle, d) AS nom FROM (
                SELECT code_insee_avant AS code, libelle_avant AS libelle, date_effet AS d
                FROM silver_mouvement_commune
                UNION ALL
                SELECT code_insee_initial, libelle_initial, date_effet FROM silver_evenement_commune)
            GROUP BY 1)
        SELECT v.commune_sk, v.code_insee, v.code_insee_2026, coalesce(c.nom, lib.nom) AS nom,
               v.num_dep, d.departement_sk, v.valide_du, v.valide_au, v.courante, v.num_version,
               CASE WHEN v.courante THEN c.contour END AS contour,
               CASE WHEN v.courante THEN c.point_interieur END AS point_interieur,
               CASE WHEN v.courante THEN c.contour_source END AS contour_source,
               CASE WHEN v.courante THEN {millesime('ADMIN')} END AS millesime_contour
        FROM int_commune_version v
        LEFT JOIN int_commune c ON c.code_insee = v.code_insee
        LEFT JOIN lib ON lib.code = v.code_insee
        LEFT JOIN dim_departement d ON d.num_dep = v.num_dep
        UNION ALL
        SELECT -1, '-1', '-1', 'Inconnue', '-1', -1, DATE '0001-01-01', DATE '{FIN_OUVERTE}',
               true, 1, NULL, NULL, NULL, NULL""", "etoile", couche="gold")


def dim_cause(con):
    creer(con, "dim_cause", f"""
        SELECT {sk('cause', 'nature')} AS cause_sk, nature, cause_groupe, famille_causalite
        FROM silver_ref_cause
        UNION ALL SELECT -1, 'Inconnu', 'Inconnu', 'non renseignée'""", "etoile", couche="gold")


def dim_carreau(con):
    # Maille SIM2 qui contient le centroïde du carreau (lien prévu par uml-super-bdd.md)
    creer(con, "dim_carreau", f"""
        SELECT {sk('carreau', 'k.code_dfci')} AS carreau_sk, k.code_dfci,
               coalesce(min(m.maille_sk), -1) AS maille_sk, {millesime('DFCI')} AS millesime,
               k.surface_m2, k.centre, k.geom
        FROM silver_carreau_dfci k
        LEFT JOIN dim_maille_meteo m ON m.grille = 'SIM2' AND ST_Within(k.centre, m.geom)
        GROUP BY k.code_dfci, k.surface_m2, k.centre, k.geom
        UNION ALL SELECT -1, '-1', -1, NULL, NULL, NULL, NULL""", "etoile", couche="gold")


def dim_maille_meteo(con):
    creer(con, "dim_maille_meteo", f"""
        SELECT {sk('maille', "'SIM2|' || id_maille")} AS maille_sk, 'SIM2' AS grille,
               id_maille::VARCHAR AS id_maille, 8000 AS pas_m, surface_m2, centre, geom
        FROM silver_maille_sim2
        UNION ALL SELECT -1, 'Inconnue', '-1', NULL, NULL, NULL, NULL""", "etoile", couche="gold")


def dim_facteur(con):
    con.sql("CREATE OR REPLACE TEMP TABLE _facteur (code VARCHAR, libelle VARCHAR, unite VARCHAR, "
            "role VARCHAR, indicateur VARCHAR)")
    con.executemany("INSERT INTO _facteur VALUES (?, ?, ?, ?, ?)", FACTEURS_DEF)
    creer(con, "dim_facteur", f"""
        SELECT {sk('facteur', 'code')} AS facteur_sk, code, libelle, unite, role, indicateur
        FROM _facteur
        UNION ALL SELECT -1, '-1', 'Inconnu', NULL, NULL, NULL""", "etoile", couche="gold")


def dim_source(con):
    con.sql("""CREATE OR REPLACE TEMP TABLE _src (code VARCHAR, libelle VARCHAR, producteur VARCHAR,
               perimetre VARCHAR, statut VARCHAR, licence VARCHAR, millesime VARCHAR, fraicheur VARCHAR)""")
    con.executemany("INSERT INTO _src VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (s["code"], s["libelle"], s["producteur"], s.get("perimetre"), s["statut"], s.get("licence"),
         None if s.get("millesime") is None else str(s["millesime"]), s.get("fraicheur"))
        for s in registre.sources()])
    creer(con, "dim_source", f"""
        WITH charge AS (SELECT source, max(horodatage) AS h FROM meta_chargement
                        WHERE statut NOT LIKE 'échec%' AND couche = 'silver' GROUP BY 1)
        SELECT {sk('source', 's.code')} AS source_sk, s.code, s.libelle, s.producteur, s.perimetre,
               s.statut, s.licence, s.millesime, s.fraicheur, CAST(c.h AS DATE) AS date_chargement
        FROM _src s LEFT JOIN charge c ON c.source = s.code
        UNION ALL SELECT -1, '-1', 'Inconnue', NULL, NULL, NULL, NULL, NULL, NULL, NULL""",
          "etoile", couche="gold")


# ============================================================== faits
def src(code: str) -> str:
    return f"(SELECT source_sk FROM dim_source WHERE code = '{code}')"


def fct_feu(con):
    """Un feu déclaré à la BDIFF. Commune : version en vigueur à la date du feu,
    pour le code de la fiche ; à défaut, pour son code 2026 ; à défaut -1."""
    creer(con, "fct_feu", f"""
        SELECT f.id_feu,
               {date_sk('f.date')} AS date_sk,
               coalesce(v1.commune_sk, v2.commune_sk, -1) AS commune_sk,
               coalesce(d.departement_sk, -1) AS departement_sk,
               coalesce(c.cause_sk, -1) AS cause_sk,
               {src('BDIFF')} AS source_sk,
               f.alerte_paris, f.certitude_cause, f.precision_surfaces,
               1 AS nb_feux, f.surface_m2, f.surface_foret_m2
        FROM silver_feu f
        LEFT JOIN int_commune_version v1
               ON v1.code_insee = f.code_insee_source AND f.date >= v1.valide_du AND f.date < v1.valide_au
        LEFT JOIN int_commune_version v2
               ON v2.code_insee = f.code_insee AND f.date >= v2.valide_du AND f.date < v2.valide_au
        LEFT JOIN dim_departement d ON d.num_dep = f.num_dep
        LEFT JOIN dim_cause c ON c.nature = f.nature""", "etoile", couche="gold")
    meta.non_perte(con, "fct_feu", "feux", valeur(con, "SELECT count(*) FROM silver_feu"),
                   valeur(con, "SELECT count(*) FROM fct_feu"), 0, tolerance=0)
    meta.non_perte(con, "fct_feu", "surface (m²)", valeur(con, "SELECT sum(surface_m2) FROM silver_feu"),
                   valeur(con, "SELECT sum(surface_m2) FROM fct_feu"), 0)


def fct_niveau_mdf(con):
    creer(con, "fct_niveau_mdf", f"""
        SELECT coalesce(d.departement_sk, -1) AS departement_sk,
               {date_sk('m.date_validite')} AS date_validite_sk,
               {date_sk('m.date_emission')} AS date_emission_sk,
               m.echeance, {src('MDF')} AS source_sk, m.niveau
        FROM silver_niveau_mdf m LEFT JOIN dim_departement d USING (num_dep)""", "etoile", couche="gold")
    meta.non_perte(con, "fct_niveau_mdf", "niveaux publiés", valeur(con, "SELECT count(*) FROM silver_niveau_mdf"),
                   valeur(con, "SELECT count(*) FROM fct_niveau_mdf"), 0, tolerance=0)


def fct_meteo_maille_jour(con):
    """Une maille SIM2 un jour : variables SIM2 et IFM approché (mars-septembre)."""
    creer(con, "fct_meteo_maille_jour", f"""
        SELECT coalesce(m.maille_sk, -1) AS maille_sk, {date_sk('s.date')} AS date_sk,
               {src('SIM2')} AS source_sk,
               s.preliq_mm, s.prenei_mm, s.t_moy_c, s.tinf_h_c, s.tsup_h_c, s.ff_ms, s.hu_pct,
               s.swi, s.sswi_10j, s.etp_mm, s.evap_mm, s.wg_racine,
               i.ffmc, i.dmc, i.dc, i.isi, i.bui, i.ifm
        FROM silver_meteo_sim2 s
        LEFT JOIN dim_maille_meteo m ON m.grille = 'SIM2' AND m.id_maille = s.id_maille::VARCHAR
        LEFT JOIN int_ifm_maille_jour i ON i.id_maille = s.id_maille::VARCHAR AND i.date = s.date""",
          "etoile", couche="gold")
    meta.non_perte(con, "fct_meteo_maille_jour", "maille-jours",
                   valeur(con, "SELECT count(*) FROM silver_meteo_sim2"),
                   valeur(con, "SELECT count(*) FROM fct_meteo_maille_jour"), 0, tolerance=0)


def fct_detection_satellite(con):
    """Un contour de surface brûlée EFFIS (FIRMS s'y ajoutera, source_sk distinct).
    Commune : celle qui porte la plus grande part du contour (territoire 2026)."""
    creer(con, "fct_detection_satellite", f"""
        WITH part AS (
            SELECT e.id_effis, arg_max(c.code_insee, ST_Area(ST_Intersection(e.geom, c.contour))) AS code_insee
            FROM silver_surface_brulee_effis e JOIN int_commune c ON ST_Intersects(e.geom, c.contour)
            GROUP BY 1)
        SELECT 'EFFIS|' || e.id_effis AS id_detection, {date_sk('CAST(e.debut_utc AS DATE)')} AS date_sk,
               coalesce(dc.commune_sk, -1) AS commune_sk, coalesce(dc.departement_sk, -1) AS departement_sk,
               {src('EFFIS')} AS source_sk,
               e.debut_utc, e.fin_utc, d.statut_rapprochement, d.id_feu AS id_feu_rapproche, d.score,
               1 AS nb_detections, e.surface_m2, e.surface_contour_m2
        FROM silver_surface_brulee_effis e
        JOIN int_detection_effis d USING (id_effis)
        LEFT JOIN part p USING (id_effis)
        LEFT JOIN dim_commune dc ON dc.code_insee = p.code_insee AND dc.courante""", "etoile", couche="gold")
    meta.non_perte(con, "fct_detection_satellite", "contours EFFIS",
                   valeur(con, "SELECT count(*) FROM silver_surface_brulee_effis"),
                   valeur(con, "SELECT count(*) FROM fct_detection_satellite"), 0, tolerance=0)


def fct_intervention_sdis(con):
    creer(con, "fct_intervention_sdis", f"""
        SELECT coalesce(d.departement_sk, -1) AS departement_sk, i.annee,
               {date_sk("make_date(i.annee, 1, 1)")} AS date_sk, {src('ISDIS')} AS source_sk,
               i.nature_intervention, i.categorie_sdis, i.nombre
        FROM silver_intervention_sdis i LEFT JOIN dim_departement d USING (num_dep)""", "etoile", couche="gold")


# Facteurs d'exposition par commune (format long) : code, libellé, unité, rôle, indicateur.
FACTEURS_DEF = [
    ("surface_commune_m2", "Surface de la commune (contour survivant)", "m²", "dénominateur", "P3.2"),
    ("population", "Population légale (survivante)", "habitants", "dénominateur", "P4.2"),
    ("surface_foret_m2", "Surface boisée (formations « Forêt… »)", "m²", "numérateur", "P3.2"),
    ("surface_coniferes_m2", "Surface de forêt de conifères", "m²", "numérateur", "P3.2"),
    ("surface_pin_maritime_m2", "Surface de pin maritime", "m²", "numérateur", "P3.2"),
    ("surface_lande_m2", "Surface de landes", "m²", "numérateur", "P3.2"),
    ("surface_sans_couvert_m2", "Surface de forêt sans couvert arboré (coupes, brûlis)", "m²", "numérateur", "P3.2"),
    ("surface_foret_brulee_m2", "Forêt brûlée depuis l'édition BD Forêt (masque EFFIS)", "m²", "numérateur", "P3.2"),
    ("surface_foret_nette_m2", "Forêt sur pied : surface boisée − forêt brûlée depuis l'édition (masque EFFIS)",
     "m²", "numérateur", "P3.2"),
    ("surface_coniferes_nette_m2", "Conifères sur pied : conifères − conifères brûlés (masque EFFIS)",
     "m²", "numérateur", "P3.2"),
    ("surface_pin_maritime_nette_m2", "Pin maritime sur pied : pin maritime − pin brûlé (masque EFFIS)",
     "m²", "numérateur", "P3.2"),
    ("surface_sans_couvert_nette_m2", "Forêt sans couvert arboré non brûlée : sans couvert − sans couvert brûlé "
     "(masque EFFIS ; sous-ensemble de la forêt)", "m²", "numérateur", "P3.2"),
    ("longueur_routes_foret_m", "Routes revêtues à moins de 50 m de la forêt", "m", "numérateur", "P4.5"),
    ("longueur_chemins_foret_m", "Chemins carrossables à moins de 50 m de la forêt", "m", "numérateur", "P4.5"),
    ("longueur_sentiers_foret_m", "Sentiers à moins de 50 m de la forêt", "m", "numérateur", "P4.5"),
    ("vehicules_km_jour_foret", "Trafic en zone forestière", "véhicules·km/jour", "numérateur", "P4.5"),
    ("surface_old_m2", "Surface soumise aux obligations de débroussaillement", "m²", "numérateur", "P4.4"),
    ("chambres_hotel", "Chambres d'hôtel", "chambres", "compte", "P4.2"),
    ("emplacements_camping", "Emplacements de camping", "emplacements", "compte", "P4.2"),
    ("lits_autres_hebergements", "Lits des autres hébergements collectifs", "lits", "compte", "P4.2"),
    ("residences_secondaires", "Résidences secondaires", "logements", "compte", "P4.2"),
]

# facteur → (table, colonne, code source fixe ou None si choisi par la survivance, millésime)
FACTEURS_ORIGINE = {
    "surface_commune_m2": ("int_commune", "surface_m2", "contour_source", "2026"),
    "surface_coniferes_m2": ("int_foret_commune_bdforet", "surface_coniferes_m2", "BDFORET", "millesime"),
    "surface_pin_maritime_m2": ("int_foret_commune_bdforet", "surface_pin_maritime_m2", "BDFORET", "millesime"),
    "surface_lande_m2": ("int_foret_commune_bdforet", "surface_lande_m2", "BDFORET", "millesime"),
    "surface_sans_couvert_m2": ("int_foret_commune_bdforet", "surface_sans_couvert_m2", "BDFORET", "millesime"),
    "longueur_chemins_foret_m": ("int_route_foret_commune", "longueur_chemins_foret_m", "BDTOPO", "millesime"),
    "longueur_sentiers_foret_m": ("int_route_foret_commune", "longueur_sentiers_foret_m", "BDTOPO", "millesime"),
    "surface_old_m2": ("int_old_commune", "surface_old_m2", "OLD", "millesime"),
    "chambres_hotel": ("silver_tourisme", "chambres_hotel", "TOUR", "millesime"),
    "emplacements_camping": ("silver_tourisme", "emplacements_camping", "TOUR", "millesime"),
    "lits_autres_hebergements": ("silver_tourisme", "lits_autres_hebergements", "TOUR", "millesime"),
    "residences_secondaires": ("silver_logement", "residences_secondaires", "RP", "annee"),
}
SURVIVANTS = ["population", "surface_foret_m2", "surface_foret_brulee_m2",
              "longueur_routes_foret_m", "vehicules_km_jour_foret"]


def fct_facteur_commune(con):
    """Une valeur d'un facteur d'exposition pour une commune 2026 et un millésime.
    Les attributs à plusieurs sources passent par la survivance (source retenue
    tracée) ; les autres ont une source unique."""
    base = "SELECT code_insee FROM int_commune"
    temp(con, "_surv", f"{survivance.appliquer(con, 'commune', base, SURVIVANTS)}")
    parts = []
    for f in SURVIVANTS:
        parts.append(f"""SELECT code_insee, '{f}' AS facteur, {f}_source AS source_code,
                                NULL::VARCHAR AS millesime, {f}::DOUBLE AS valeur FROM _surv""")
    for f, (table, col, source, mill) in FACTEURS_ORIGINE.items():
        source_expr = source if source.endswith("_source") else f"'{source}'"
        mill_expr = f"'{mill}'" if mill.isdigit() else f"{mill}::VARCHAR"
        parts.append(f"""SELECT code_insee, '{f}', {source_expr}, {mill_expr}, {col}::DOUBLE
                         FROM {table} WHERE code_insee IN (SELECT code_insee FROM int_commune)""")
    # Forêt sur pied au 1er juin de la saison du score (D-CONSO-123) : la forêt brûlée
    # du masque EFFIS (tous les contours postérieurs à l'édition BD Forêt) est soustraite quand la surface survivante vient de la BD Forêt ;
    # une surface OCS GE ou CLC, d'une autre géométrie, est gardée telle quelle (source
    # tracée). Conifères et pin maritime (BD Forêt seule) : soustraction par essence.
    brule = "int_foret_brulee_commune_effis"
    if existe(con, brule):
        mill = f"'forêt sur pied au 1er juin {saison_score(con)}'"
        parts.append(f"""SELECT s.code_insee, 'surface_foret_nette_m2', s.surface_foret_m2_source, {mill},
                CASE WHEN s.surface_foret_m2_source = 'BDFORET'
                     THEN greatest(s.surface_foret_m2 - b.surface_foret_brulee_m2, 0)
                     ELSE s.surface_foret_m2 END::DOUBLE
            FROM _surv s JOIN {brule} b USING (code_insee)""")
        for f in ("coniferes", "pin_maritime", "sans_couvert"):
            parts.append(f"""SELECT k.code_insee, 'surface_{f}_nette_m2', 'BDFORET', {mill},
                    greatest(k.surface_{f}_m2 - b.surface_{f}_brulee_m2, 0)::DOUBLE
                FROM int_foret_commune_bdforet k JOIN {brule} b USING (code_insee)
                WHERE k.code_insee IN (SELECT code_insee FROM int_commune)""")
    else:   # pas de masque : la forêt sur pied est la forêt de l'édition
        parts.append("""SELECT code_insee, 'surface_foret_nette_m2', surface_foret_m2_source, NULL,
                                surface_foret_m2::DOUBLE FROM _surv""")
        for f in ("coniferes", "pin_maritime", "sans_couvert"):
            parts.append(f"""SELECT code_insee, 'surface_{f}_nette_m2', 'BDFORET', NULL,
                    surface_{f}_m2::DOUBLE FROM int_foret_commune_bdforet
                WHERE code_insee IN (SELECT code_insee FROM int_commune)""")
    temp(con, "_fac", f"{' UNION ALL '.join(parts)}")
    # millésime des valeurs survivantes : celui de la règle effectivement appliquée, soit la
    # règle de meilleur rang de cette source dont la table existe (une source peut avoir
    # plusieurs règles, une par millésime : TMJA 2019 au rang 1, TMJA 2024 au rang 2)
    regles = {}
    for r in sorted(survivance.regles(), key=lambda r: r["rang"]):
        if existe(con, r["table"]):
            regles.setdefault((r["attribut"], r["source"]), r["millesime"])
    con.sql("CREATE OR REPLACE TEMP TABLE _mill (facteur VARCHAR, source_code VARCHAR, millesime VARCHAR)")
    con.executemany("INSERT INTO _mill VALUES (?, ?, ?)", [(a, s, m) for (a, s), m in regles.items()])
    creer(con, "fct_facteur_commune", """
        SELECT coalesce(c.commune_sk, -1) AS commune_sk, coalesce(fa.facteur_sk, -1) AS facteur_sk,
               coalesce(s.source_sk, -1) AS source_sk,
               coalesce(x.millesime, m.millesime) AS millesime, x.valeur
        FROM _fac x
        LEFT JOIN _mill m ON m.facteur = x.facteur AND m.source_code = x.source_code
        LEFT JOIN dim_commune c ON c.code_insee = x.code_insee AND c.courante
        LEFT JOIN dim_facteur fa ON fa.code = x.facteur
        LEFT JOIN dim_source s ON s.code = x.source_code""", "etoile", couche="gold")
    attendu = valeur(con, "SELECT count(*) FROM int_commune") * len(FACTEURS_DEF)
    meta.non_perte(con, "fct_facteur_commune", "commune × facteur", attendu,
                   valeur(con, "SELECT count(*) FROM fct_facteur_commune"), 0, tolerance=0)


def fct_commune_saison(con):
    """Une commune du territoire 2026 une saison (juin-septembre, de la première saison à la saison en cours)."""
    a0, a1 = periode(con)
    creer(con, "fct_commune_saison", f"""
        WITH grille AS (SELECT c.commune_sk, c.code_insee, s.range AS saison
                        FROM dim_commune c, range({a0}, {a1} + 2) s WHERE c.courante AND c.commune_sk <> -1),
        f AS (SELECT c.code_insee_2026 AS code_insee, d.annee AS saison, count(*) AS nb_feux,
                     count(*) FILTER (k.cause_groupe = 'Humaine') AS nb_feux_humains,
                     count(*) FILTER (k.nature = 'Malveillance') AS nb_malveillance,
                     count(*) FILTER (k.nature = 'Accidentelle') AS nb_accidentels,
                     count(*) FILTER (k.nature = 'Involontaire (particulier)') AS nb_involontaires_particulier,
                     count(*) FILTER (k.cause_groupe = 'Naturelle') AS nb_feux_naturels,
                     count(*) FILTER (k.cause_groupe = 'Inconnue') AS nb_cause_inconnue,
                     sum(x.surface_m2) AS surface_m2, sum(x.surface_foret_m2) AS surface_foret_m2
              FROM fct_feu x JOIN dim_date d USING (date_sk) JOIN dim_commune c USING (commune_sk)
              JOIN dim_cause k USING (cause_sk)
              WHERE d.en_saison GROUP BY ALL)
        SELECT g.commune_sk, {date_sk("make_date(g.saison, 6, 1)")} AS date_debut_saison_sk,
               g.saison, {src('BDIFF')} AS source_sk,
               g.saison > {a1} AS saison_non_publiee,
               coalesce(f.nb_feux, 0) AS nb_feux, coalesce(f.nb_feux_humains, 0) AS nb_feux_humains,
               coalesce(f.nb_malveillance, 0) AS nb_malveillance,
               coalesce(f.nb_accidentels, 0) AS nb_accidentels,
               coalesce(f.nb_involontaires_particulier, 0) AS nb_involontaires_particulier,
               coalesce(f.nb_feux_naturels, 0) AS nb_feux_naturels,
               coalesce(f.nb_cause_inconnue, 0) AS nb_cause_inconnue,
               coalesce(f.surface_m2, 0) AS surface_m2, coalesce(f.surface_foret_m2, 0) AS surface_foret_m2
        FROM grille g LEFT JOIN f USING (code_insee, saison)""", "etoile", couche="gold")
    meta.non_perte(con, "fct_commune_saison", "feux de saison",
                   valeur(con, "SELECT count(*) FROM fct_feu JOIN dim_date USING (date_sk) WHERE en_saison"),
                   valeur(con, "SELECT sum(nb_feux) FROM fct_commune_saison"), 0, tolerance=0)


FACTEURS_SAISON = ["surface_foret_brulee_m2", "surface_foret_nette_m2", "surface_coniferes_nette_m2",
                   "surface_pin_maritime_nette_m2", "surface_sans_couvert_nette_m2"]


def saison_score(con) -> int:
    """Saison du score : celle qui suit la dernière ligne de fct_commune_saison (saison
    en cours non publiée), soit la dernière saison BDIFF + 2."""
    return periode(con)[1] + 2


def fct_facteur_commune_saison(con):
    """Facteur combustible daté par saison (C8, version en vigueur à la date ; D-CONSO-123) :
    une commune 2026 × un facteur × une saison S, valeur au 1er juin de S. Forêt sur pied
    au 1er juin de S = forêt de l'édition BD Forêt − forêt couverte par les contours EFFIS
    postérieurs à l'édition et antérieurs au 1er juin de S. Saisons : de la première saison
    à la saison du score (aucune fuite du futur : une saison d'apprentissage ou de test ne
    voit que les feux déjà connus à son 1er juin). Même règle de source que
    fct_facteur_commune : soustraction quand la forêt survivante vient de la BD Forêt."""
    a0, s1 = periode(con)[0], saison_score(con)
    brule = "int_foret_brulee_commune_saison_effis"
    if existe(con, brule):
        cumul = f"""SELECT g.code_insee, g.saison,
                           coalesce(sum(b.surface_foret_brulee_m2), 0) AS foret,
                           coalesce(sum(b.surface_coniferes_brulee_m2), 0) AS coniferes,
                           coalesce(sum(b.surface_pin_maritime_brulee_m2), 0) AS pin_maritime,
                           coalesce(sum(b.surface_sans_couvert_brulee_m2), 0) AS sans_couvert
                    FROM _g g LEFT JOIN {brule} b ON b.code_insee = g.code_insee AND b.saison_effet <= g.saison
                    GROUP BY ALL"""
    else:
        cumul = ("SELECT code_insee, saison, 0.0 AS foret, 0.0 AS coniferes, 0.0 AS pin_maritime, "
                 "0.0 AS sans_couvert FROM _g")
    temp(con, "_g", f"""SELECT c.code_insee, s.range AS saison FROM int_commune c, range({a0}, {s1} + 1) s""")
    temp(con, "_cumul", cumul)
    temp(con, "_fs", """
        WITH e AS (SELECT c.code_insee,
                          max(x.valeur) FILTER (fa.code = 'surface_foret_m2') AS foret,
                          max(x.valeur) FILTER (fa.code = 'surface_coniferes_m2') AS coniferes,
                          max(x.valeur) FILTER (fa.code = 'surface_pin_maritime_m2') AS pin_maritime,
                          max(x.valeur) FILTER (fa.code = 'surface_sans_couvert_m2') AS sans_couvert,
                          max(s.code) FILTER (fa.code = 'surface_foret_m2') AS source_foret
                   FROM fct_facteur_commune x JOIN dim_commune c USING (commune_sk)
                   JOIN dim_facteur fa USING (facteur_sk) LEFT JOIN dim_source s USING (source_sk)
                   WHERE c.courante GROUP BY 1)
        SELECT k.code_insee, k.saison, 'surface_foret_brulee_m2' AS facteur, 'EFFIS' AS source_code,
               k.foret AS valeur FROM _cumul k
        UNION ALL
        SELECT k.code_insee, k.saison, 'surface_foret_nette_m2', e.source_foret,
               CASE WHEN e.source_foret = 'BDFORET' THEN greatest(e.foret - k.foret, 0) ELSE e.foret END
        FROM _cumul k JOIN e USING (code_insee)
        UNION ALL
        SELECT k.code_insee, k.saison, 'surface_coniferes_nette_m2', 'BDFORET', greatest(e.coniferes - k.coniferes, 0)
        FROM _cumul k JOIN e USING (code_insee)
        UNION ALL
        SELECT k.code_insee, k.saison, 'surface_pin_maritime_nette_m2', 'BDFORET',
               greatest(e.pin_maritime - k.pin_maritime, 0)
        FROM _cumul k JOIN e USING (code_insee)
        UNION ALL
        SELECT k.code_insee, k.saison, 'surface_sans_couvert_nette_m2', 'BDFORET',
               greatest(e.sans_couvert - k.sans_couvert, 0)
        FROM _cumul k JOIN e USING (code_insee)""")
    creer(con, "fct_facteur_commune_saison", f"""
        SELECT coalesce(c.commune_sk, -1) AS commune_sk, coalesce(fa.facteur_sk, -1) AS facteur_sk,
               {date_sk("make_date(x.saison, 6, 1)")} AS date_debut_saison_sk,
               CAST(x.saison AS BIGINT) AS saison, coalesce(s.source_sk, -1) AS source_sk,
               'forêt sur pied au 1er juin ' || x.saison AS millesime, x.valeur::DOUBLE AS valeur
        FROM _fs x
        LEFT JOIN dim_commune c ON c.code_insee = x.code_insee AND c.courante
        LEFT JOIN dim_facteur fa ON fa.code = x.facteur
        LEFT JOIN dim_source s ON s.code = x.source_code""", "etoile", couche="gold")
    attendu = valeur(con, "SELECT count(*) FROM int_commune") * len(FACTEURS_SAISON) * (s1 - a0 + 1)
    meta.non_perte(con, "fct_facteur_commune_saison", "commune × facteur × saison", attendu,
                   valeur(con, "SELECT count(*) FROM fct_facteur_commune_saison"), 0, tolerance=0)
    # cohérence : à la saison du score, la forêt sur pied est celle de fct_facteur_commune
    # (tous les contours connus sont antérieurs à son 1er juin)
    ecart = valeur(con, f"""SELECT coalesce(sum(abs(a.valeur - b.valeur)), 0)
        FROM fct_facteur_commune_saison a JOIN fct_facteur_commune b USING (commune_sk, facteur_sk)
        WHERE a.saison = {s1}""")
    meta.non_perte(con, "fct_facteur_commune_saison", f"écart à fct_facteur_commune (saison {s1}, m²)",
                   0, ecart, 0, tolerance=1e-4)


def fct_commune_jour(con):
    """Une commune du territoire 2026 un jour de saison (instantané périodique) :
    feux du jour, niveau MDF publié (J1, J2) et indice continu survivants."""
    a0, a1 = periode(con)
    base = f"""SELECT c.code_insee, d.date FROM dim_commune c, dim_date d
               WHERE c.courante AND c.commune_sk <> -1 AND d.en_saison AND d.annee BETWEEN {a0} AND {a1} + 1"""
    temp(con, "_cj", f"{survivance.appliquer(con, 'commune_jour', base)}")
    creer(con, "fct_commune_jour", f"""
        WITH f AS (SELECT c.code_insee_2026 AS code_insee, d.date, count(*) AS nb_feux,
                          sum(x.surface_m2) AS surface_m2
                   FROM fct_feu x JOIN dim_date d USING (date_sk) JOIN dim_commune c USING (commune_sk)
                   GROUP BY ALL),
        publie AS (SELECT DISTINCT dp.num_dep, d.date
                   FROM fct_niveau_mdf m JOIN dim_departement dp USING (departement_sk)
                   JOIN dim_date d ON d.date_sk = m.date_validite_sk)
        SELECT c.commune_sk, {date_sk('j.date')} AS date_sk, {src('BDIFF')} AS source_sk,
               coalesce(ns.source_sk, -1) AS niveau_source_sk, coalesce(isrc.source_sk, -1) AS indice_source_sk,
               coalesce(f.nb_feux, 0) AS nb_feux, coalesce(f.surface_m2, 0) AS surface_m2,
               p.date IS NOT NULL AS mdf_publie,
               j.niveau_danger AS niveau_mdf_j1, n2.niveau_j2 AS niveau_mdf_j2,
               j.indice_danger AS ifm
        FROM _cj j
        JOIN dim_commune c ON c.code_insee = j.code_insee AND c.courante
        LEFT JOIN f ON f.code_insee = j.code_insee AND f.date = j.date
        LEFT JOIN publie p ON p.num_dep = c.num_dep AND p.date = j.date
        LEFT JOIN int_niveau_mdf_commune_jour n2 ON n2.code_insee = j.code_insee AND n2.date = j.date
        LEFT JOIN dim_source ns ON ns.code = j.niveau_danger_source
        LEFT JOIN dim_source isrc ON isrc.code = j.indice_danger_source""", "etoile", couche="gold")
    meta.non_perte(con, "fct_commune_jour", f"feux en saison {a0}-{a1 + 1}",
                   valeur(con, f"SELECT count(*) FROM fct_feu JOIN dim_date USING (date_sk) "
                               f"WHERE en_saison AND annee BETWEEN {a0} AND {a1} + 1"),
                   valeur(con, "SELECT sum(nb_feux) FROM fct_commune_jour"), 0, tolerance=0)


def pont_carreau_commune(con):
    creer(con, "pont_carreau_commune", f"""
        SELECT coalesce(k.carreau_sk, -1) AS carreau_sk, coalesce(c.commune_sk, -1) AS commune_sk,
               {src('DFCI')} AS source_sk, {millesime('DFCI')} AS millesime_carreau,
               {millesime('ADMIN')} AS millesime_commune, x.surface_m2, x.surface_foret_m2
        FROM int_carreau_commune x
        LEFT JOIN dim_carreau k ON k.code_dfci = x.code_dfci
        LEFT JOIN dim_commune c ON c.code_insee = x.code_insee AND c.courante""", "etoile", couche="gold")


# ============================================================== historisation (C8)

# Type SCD de chaque attribut des dimensions : 0 = figé, 1 = écrasé, 2 = versionné.
SCD_ATTRIBUTS = [
    ("dim_commune", "code_insee", 0, "clé naturelle d'une version ; un changement de code crée une autre commune"),
    ("dim_commune", "valide_du, valide_au", 2, "période de validité [du, au[ ; fusion, scission ou rétablissement = nouvelle version"),
    ("dim_commune", "num_dep", 0, "porté par le code INSEE"),
    ("dim_commune", "code_insee_2026", 1, "rattachement au territoire courant, réécrit à chaque COG"),
    ("dim_commune", "nom", 1, "nom officiel courant ; dernier libellé connu pour un code disparu (D-CONSO-56)"),
    ("dim_commune", "contour, point_interieur", 1, "contour ADMIN EXPRESS courant, version courante seulement"),
    ("dim_departement", "nom, code_region", 1, "libellés courants"),
    ("dim_cause", "cause_groupe, famille_causalite", 1, "nomenclature BDIFF courante"),
    ("dim_carreau", "geom, maille_sk", 0, "carroyage DFCI figé (millésime 2016) ; un nouveau carroyage = nouvelles clés"),
    ("dim_maille_meteo", "geom", 0, "grille SAFRAN figée"),
    ("dim_facteur", "libelle, unite, role", 1, "définition courante ; la valeur datée est dans fct_facteur_commune.millesime"),
    ("dim_source", "statut, licence, millesime, date_chargement", 1, "état courant du registre ; l'historique des chargements est dans meta_chargement"),
    ("dim_date", "*", 0, "calendrier"),
]


def historisation(con):
    con.sql("CREATE OR REPLACE TEMP TABLE _scd (table_dim VARCHAR, attribut VARCHAR, type_scd INTEGER, regle VARCHAR)")
    con.executemany("INSERT INTO _scd VALUES (?, ?, ?, ?)", SCD_ATTRIBUTS)
    creer(con, "meta_scd_attribut", "SELECT * FROM _scd", "etoile", couche="meta")
    # Territoire courant : versions en vigueur seulement
    con.sql("""CREATE OR REPLACE VIEW v_commune_courante AS
        SELECT * FROM dim_commune WHERE courante AND commune_sk <> -1""")
    # Faits transactionnels ramenés au territoire courant (la version d'origine reste dans commune_sk)
    for fait in ("fct_feu", "fct_detection_satellite"):
        con.sql(f"""CREATE OR REPLACE VIEW v_{fait.removeprefix('fct_')}_courante AS
            SELECT f.*, coalesce(cc.commune_sk, -1) AS commune_courante_sk
            FROM {fait} f
            JOIN dim_commune c USING (commune_sk)
            LEFT JOIN v_commune_courante cc ON cc.code_insee = c.code_insee_2026""")
    print("  vues v_commune_courante, v_feu_courante, v_detection_satellite_courante")


# Grain déclaré de chaque fait ou pont (docs/modelisation/matrice_bus.md) : colonnes de la
# clé et type. Lu par les contrôles génériques (scripts/quality/generiques.py) : un fait
# non déclaré ici fait échouer la qualité. « grille » : instantané périodique dont toutes
# les combinaisons (entité × date) doivent exister.
GRAINS = {
    "fct_feu": (["id_feu"], "transaction"),
    "fct_niveau_mdf": (["departement_sk", "date_validite_sk", "echeance"], "transaction"),
    "fct_meteo_maille_jour": (["maille_sk", "date_sk"], "grille"),
    "fct_detection_satellite": (["id_detection"], "transaction"),
    "fct_intervention_sdis": (["departement_sk", "annee", "nature_intervention", "categorie_sdis"],
                              "instantané"),
    "fct_facteur_commune": (["commune_sk", "facteur_sk"], "grille"),
    "fct_commune_saison": (["commune_sk", "date_debut_saison_sk"], "grille"),
    "fct_facteur_commune_saison": (["commune_sk", "facteur_sk", "date_debut_saison_sk"], "grille"),
    "fct_commune_jour": (["commune_sk", "date_sk"], "grille"),
    "pont_carreau_commune": (["carreau_sk", "commune_sk"], "pont"),
}


DIMENSIONS = [dim_date, dim_departement, dim_commune, dim_cause, dim_maille_meteo, dim_carreau,
              dim_facteur, dim_source]
FAITS = [fct_feu, fct_niveau_mdf, fct_meteo_maille_jour, fct_detection_satellite, fct_intervention_sdis,
         fct_facteur_commune, fct_commune_saison, fct_facteur_commune_saison, fct_commune_jour, pont_carreau_commune,
         historisation]


def main(argv=None) -> int:
    con = connect()
    meta.preparer(con)
    for f in DIMENSIONS + FAITS:
        print(f"[étoile] {f.__name__}")
        f(con)
    ecarts = valeur(con, f"SELECT count(*) FROM meta_non_perte WHERE run_id = '{meta.RUN_ID}' "
                         "AND etape LIKE 'fct_%' AND NOT conforme")
    con.close()
    return 1 if ecarts else 0


if __name__ == "__main__":
    console_utf8()
    raise SystemExit(main())
