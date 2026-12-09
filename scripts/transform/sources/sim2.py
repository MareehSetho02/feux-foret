"""SIM2 (Safran-Isba) : météo quotidienne à la maille de 8 km, emprise + 2 km."""
from __future__ import annotations

import re

DESCRIPTION = "Mailles SIM2 de l'emprise (Lambert 93) et variables quotidiennes depuis 2006."
DEMI_MAILLE_M = 4000  # maille de 8 km centrée sur (LAMBX, LAMBY)


def _lecture(f: str) -> str:
    return (f"SELECT * FROM read_csv('{f}', delim=';', header=true, "
            f"columns={{'LAMBX':'INTEGER','LAMBY':'INTEGER','DATE':'VARCHAR','PRENEI':'DOUBLE',"
            f"'PRELIQ':'DOUBLE','T':'DOUBLE','FF':'DOUBLE','Q':'DOUBLE','DLI':'DOUBLE',"
            f"'SSI':'DOUBLE','HU':'DOUBLE','EVAP':'DOUBLE','ETP':'DOUBLE','PE':'DOUBLE',"
            f"'SWI':'DOUBLE','SSWI_10J':'DOUBLE','DRAINC':'DOUBLE','RUNC':'DOUBLE',"
            f"'RESR_NEIGE':'DOUBLE','RESR_NEIGE6':'DOUBLE','HTEURNEIGE':'DOUBLE',"
            f"'HTEURNEIGE6':'DOUBLE','HTEURNEIGEX':'DOUBLE','SNOW_FRAC':'DOUBLE',"
            f"'ECOULEMENT':'DOUBLE','WG_RACINE':'DOUBLE','WGI_RACINE':'DOUBLE',"
            f"'TINF_H':'DOUBLE','TSUP_H':'DOUBLE'}})")


def construire(ctx):
    con = ctx.con
    fichiers = ctx.fichiers("QUOT_SIM2_*.csv.gz")
    # Grille fixe : les mailles sont lues sur le dernier fichier. Coordonnées en
    # hectomètres, Lambert II étendu (EPSG:27572) → mètres → Lambert 93.
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _grille AS
        SELECT DISTINCT LAMBX, LAMBY FROM ({_lecture(fichiers[-1])})""")
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _maille AS
        SELECT LAMBX, LAMBY,
               ST_Transform(ST_Point(LAMBX * 100.0, LAMBY * 100.0), 'EPSG:27572', 'EPSG:2154') AS centre,
               ST_Transform(ST_MakeEnvelope(LAMBX * 100.0 - {DEMI_MAILLE_M}, LAMBY * 100.0 - {DEMI_MAILLE_M},
                                            LAMBX * 100.0 + {DEMI_MAILLE_M}, LAMBY * 100.0 + {DEMI_MAILLE_M}),
                            'EPSG:27572', 'EPSG:2154') AS geom
        FROM _grille""")
    dans = "ST_Intersects(geom, (SELECT geom FROM silver_emprise))"
    ctx.ecrire("silver_maille_sim2", f"""
        SELECT 'SIM2_' || LAMBX || '_' || LAMBY AS id_maille, LAMBX AS lambx_hm, LAMBY AS lamby_hm,
               ST_X(centre) AS x_l93, ST_Y(centre) AS y_l93, centre, geom,
               ST_Area(geom) AS surface_m2
        FROM _maille WHERE {dans}""",
        lues="SELECT * FROM _maille",
        hors_perimetre=ctx.compter(f"SELECT * FROM _maille WHERE NOT {dans}"))

    valide = "try_strptime(DATE, '%Y%m%d') IS NOT NULL"
    # Incrémental (registre) : seuls les fichiers des années de la fenêtre de
    # recouvrement sont relus ; rechargement complet annuel ou forcé (--complet).
    debut = ctx.debut_fenetre("silver_meteo_sim2")
    if debut:
        fichiers = [f for f in fichiers if int(re.search(r"(\d{4})\.csv", f)[1]) >= debut.year]
        dans_fenetre = f"(NOT ({valide}) OR try_strptime(DATE, '%Y%m%d')::DATE >= DATE '{debut}')"
        union = " UNION ALL ".join(f"SELECT * FROM ({_lecture(f)}) WHERE {dans_fenetre}" for f in fichiers)
        lues = ctx.compter(union)
    else:
        lues = sum(ctx.lignes_bronze(f, _lecture(f)) for f in fichiers)
        union = " UNION ALL ".join(_lecture(f) for f in fichiers)
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _sim2 AS
        SELECT s.* FROM ({union}) s
        SEMI JOIN silver_maille_sim2 m ON m.lambx_hm = s.LAMBX AND m.lamby_hm = s.LAMBY""")
    # Doublons (maille, date) éventuels d'un fichier à l'autre : le fichier le plus
    # récent fait foi, les autres lignes vont en rejet.
    ctx.ecrire("silver_meteo_sim2", f"""
        SELECT 'SIM2_' || LAMBX || '_' || LAMBY AS id_maille,
               strptime(DATE, '%Y%m%d')::DATE AS date,
               PRELIQ AS preliq_mm, PRENEI AS prenei_mm, T AS t_moy_c, TINF_H AS tinf_h_c,
               TSUP_H AS tsup_h_c, FF AS ff_ms, HU AS hu_pct, SWI AS swi, SSWI_10J AS sswi_10j,
               ETP AS etp_mm, EVAP AS evap_mm, WG_RACINE AS wg_racine
        FROM _sim2 WHERE {valide}""",
        fenetre=("date", debut) if debut else None,
        lues=lues, hors_perimetre=lues - ctx.compter("SELECT * FROM _sim2"),
        rejets=f"""SELECT 'date illisible' AS motif, LAMBX || '|' || LAMBY || '|' || DATE AS cle,
                          NULL AS contenu FROM _sim2 WHERE NOT ({valide})""")
