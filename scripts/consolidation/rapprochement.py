"""Résolution d'entités BDIFF ↔ EFFIS (↔ FIRMS quand la source sera intégrée).

Ce sont trois objets différents : un feu déclaré (BDIFF, commune + date
d'alerte), une surface brûlée cartographiée (EFFIS, contour ≥ 30 ha environ),
un point chaud (FIRMS). On ne fusionne pas les objets : on relie une surface
EFFIS au feu BDIFF qui l'a probablement produite.

1. Blocage : contour EFFIS à moins de 2 km + √(surface BDIFF) de la commune du
   feu (territoire 2026 ; un grand feu s'étend loin de sa commune de départ, son
   étendue suit la racine de sa surface), écart de dates ≤ 7 jours.
2. Score (0 à 1) = 0,40 × proximité + 0,35 × dates + 0,25 × surfaces :
   proximité 1 si le contour touche la commune, 0,5 s'il est à moins de 2 km ;
   dates 1 (même jour), 0,8 (1 jour), 0,5 (2-3 jours), 0,2 (4-7 jours) ;
   surfaces = min / max des deux surfaces.
3. Veto de surface : un rapport de surfaces < RATIO_MIN n'est jamais rapproché
   automatiquement (au mieux revue manuelle) ; sans lui, proximité + date
   (0,75) suffisaient à relier un contour de 13 116 ha à un feu de 6 ha.
   Affectation un pour un : paires éligibles d'abord, puis score décroissant.
4. Deux seuils (C6) : ≥ SEUIL_HAUT rapprochement automatique ; entre les deux,
   revue manuelle ; < SEUIL_BAS distincts. Le faux positif coûte plus cher ici :
   relier un contour au mauvais feu fausserait la part des grands feux vus par
   satellite et la surface d'un feu, alors qu'un faux négatif laisse le feu
   compté (par la BDIFF) et le contour visible en revue. D'où un seuil haut
   strict et des non-rapprochés mesurés.
"""
from __future__ import annotations

from scripts import meta
from scripts.consolidation.cadre import creer, valeur
from scripts.config import connect

SEUIL_HAUT, SEUIL_BAS = 0.75, 0.50
RATIO_MIN = 0.30
DISTANCE_M, FENETRE_J = 2000, 7
POIDS = {"proximite": 0.40, "dates": 0.35, "surfaces": 0.25}


def effis(con):
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _cand AS
        SELECT e.id_effis, f.id_feu,
               CASE WHEN ST_Intersects(e.geom, c.contour) THEN 1.0 ELSE 0.5 END AS s_proximite,
               abs(datediff('day', f.date, CAST(e.debut_utc AS DATE))) AS ecart_j,
               CASE WHEN ecart_j = 0 THEN 1.0 WHEN ecart_j = 1 THEN 0.8
                    WHEN ecart_j <= 3 THEN 0.5 ELSE 0.2 END AS s_dates,
               CASE WHEN coalesce(f.surface_m2, 0) > 0 AND e.surface_m2 > 0
                    THEN least(f.surface_m2, e.surface_m2) / greatest(f.surface_m2, e.surface_m2)
                    ELSE 0 END AS s_surfaces,
               f.surface_m2 AS surface_bdiff_m2, e.surface_m2 AS surface_effis_m2
        FROM silver_surface_brulee_effis e
        JOIN silver_feu f
          ON abs(datediff('day', f.date, CAST(e.debut_utc AS DATE))) <= {FENETRE_J}
        JOIN int_commune c ON c.code_insee = f.code_insee
                          AND ST_DWithin(e.geom, c.contour,
                                         {DISTANCE_M} + sqrt(coalesce(f.surface_m2, 0)))""")
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _cand2 AS
        SELECT *, round({POIDS['proximite']} * s_proximite + {POIDS['dates']} * s_dates
                        + {POIDS['surfaces']} * s_surfaces, 4) AS score
        FROM _cand""")
    # Affectation un pour un par score décroissant (glouton, déterministe).
    paires = con.sql(f"SELECT id_effis, id_feu FROM _cand2 "
                     f"ORDER BY s_surfaces >= {RATIO_MIN} DESC, score DESC, id_effis, id_feu").fetchall()
    pris_e, pris_f, retenues = set(), set(), []
    for e, f in paires:
        if e not in pris_e and f not in pris_f:
            pris_e.add(e)
            pris_f.add(f)
            retenues.append((e, f))
    con.sql("CREATE OR REPLACE TEMP TABLE _retenue (id_effis VARCHAR, id_feu VARCHAR)")
    if retenues:
        con.executemany("INSERT INTO _retenue VALUES (?, ?)", retenues)
    creer(con, "int_rapprochement_feu_effis", f"""
        SELECT c.*, (r.id_effis IS NOT NULL) AS affectee,
               CASE WHEN r.id_effis IS NULL THEN 'candidat non retenu (un pour un)'
                    WHEN c.score >= {SEUIL_HAUT} AND c.s_surfaces >= {RATIO_MIN} THEN 'rapproché'
                    WHEN c.score >= {SEUIL_BAS} THEN 'revue manuelle'
                    ELSE 'distinct' END AS decision
        FROM _cand2 c LEFT JOIN _retenue r USING (id_effis, id_feu)""", "rapprochement")
    # Une ligne par contour EFFIS, avec son statut : aucun contour ne disparaît.
    creer(con, "int_detection_effis", """
        SELECT e.id_effis, r.id_feu, r.score,
               coalesce(r.decision, 'aucun feu BDIFF candidat') AS statut_rapprochement
        FROM silver_surface_brulee_effis e
        LEFT JOIN (SELECT * FROM int_rapprochement_feu_effis WHERE affectee) r USING (id_effis)""",
          "rapprochement")
    con.sql("""CREATE OR REPLACE TABLE rejet_rapprochement_effis AS
        SELECT 'EFFIS' AS source, 'int_detection_effis' AS table_cible,
               statut_rapprochement AS motif, id_effis AS cle,
               'meilleur feu : ' || coalesce(id_feu, '∅') || ' ; score ' || coalesce(score::VARCHAR, '∅')
                   AS contenu
        FROM int_detection_effis WHERE statut_rapprochement <> 'rapproché'""")
    avant = valeur(con, "SELECT count(*) FROM silver_surface_brulee_effis")
    rap = valeur(con, "SELECT count(*) FROM int_detection_effis WHERE statut_rapprochement = 'rapproché'")
    rej = valeur(con, "SELECT count(*) FROM rejet_rapprochement_effis")
    meta.non_perte(con, "rapprochement BDIFF-EFFIS", "contours EFFIS", avant, rap, rej)
    surf = valeur(con, "SELECT sum(surface_m2) FROM silver_surface_brulee_effis")
    surf_r = valeur(con, """SELECT sum(e.surface_m2) FROM silver_surface_brulee_effis e
                            JOIN int_detection_effis d USING (id_effis)
                            WHERE d.statut_rapprochement = 'rapproché'""")
    surf_j = valeur(con, """SELECT sum(e.surface_m2) FROM silver_surface_brulee_effis e
                            JOIN rejet_rapprochement_effis r ON r.cle = e.id_effis""")
    meta.non_perte(con, "rapprochement BDIFF-EFFIS", "surface EFFIS (m²)", surf, surf_r, surf_j)


def main():
    con = connect()
    effis(con)
    con.close()


if __name__ == "__main__":
    main()
