"""Preuve du masque EFFIS : surface à chaque étape, par année et par département (km²).

Étapes :
1. bronze          : AREA_HA des contours du fichier brut qui touchent un département d'étude ;
2. silver_effis    : surface des mêmes contours dans silver_surface_brulee_effis ;
3. post_edition    : contours datés après l'édition BD Forêt de leur département ;
4. bdforet_toutes  : contour ∩ BD Forêt, toutes formations (forêts, landes, peupleraies…),
                     morceaux communaux (édition coupée à son département), contour
                     postérieur à l'édition du polygone ;
5. bdforet_foret   : idem, formations tfv ILIKE 'Forêt%' seulement (règle du masque) ;
6. masque          : int_foret_brulee_commune_effis (union : une forêt brûlée plusieurs fois
                     compte une fois), ventilé par année de premier passage du feu.
En regard : BDIFF « Surface forêt » (silver_feu.surface_foret_m2), même année et département.

Département : pour les étapes 1 à 3, celui qui porte la plus grande part du contour ;
pour les étapes 4 à 6, celui de la commune du morceau (comme le masque) ; pour la
BDIFF, celui de la fiche. Les sommes annuelles des étapes 4 et 5 comptent deux fois
une forêt touchée par deux contours d'une même année.

Usage : python -m scripts.consolidation.entonnoir_effis  →  docs/resultats/entonnoir_effis.md
"""
from __future__ import annotations

import glob

from scripts.config import RAW, ROOT, connect, console_utf8

SORTIE = ROOT / "docs" / "resultats" / "entonnoir_effis.md"
ETAPES = ["bronze", "silver_effis", "post_edition", "bdforet_toutes", "bdforet_foret", "masque", "bdiff_foret"]


def main():
    con = connect()
    shp = sorted(glob.glob(str(RAW / "effis" / "*" / "effis_modis_ba_poly" / "modis.ba.poly.shp")))[-1]
    dep = "silver_admin_departement dp ON dp.dans_etude AND ST_Intersects({g}, dp.geom)"
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _bronze AS
        WITH b AS (SELECT id, AREA_HA, try_cast(FIREDATE AS TIMESTAMP) AS t,
                          ST_Transform(geom, 'OGC:CRS84', 'EPSG:2154') AS g FROM ST_Read('{shp}'))
        SELECT b.id, year(b.t) AS annee, b.AREA_HA::DOUBLE * 1e4 AS m2,
               arg_max(dp.num_dep, ST_Area(ST_Intersection(b.g, dp.geom))) AS dep
        FROM b JOIN {dep.format(g='b.g')} GROUP BY ALL""")
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _silver AS
        SELECT e.id_effis, year(e.debut_utc) AS annee, CAST(e.debut_utc AS DATE) AS d, e.surface_m2 AS m2,
               e.geom, arg_max(dp.num_dep, ST_Area(ST_Intersection(e.geom, dp.geom))) AS dep
        FROM silver_surface_brulee_effis e JOIN {dep.format(g='e.geom')} GROUP BY ALL""")
    # Couples (morceau de forêt communal × contour postérieur à l'édition du morceau)
    con.sql("""CREATE OR REPLACE TEMP TABLE _paire AS
        SELECT f.cle, f.code_insee, left(f.code_insee, 2) AS dep, s.annee, s.geom AS g_effis,
               f.tfv ILIKE 'Forêt%' AS foret, ST_Area(ST_Intersection(s.geom, f.geom)) AS m2
        FROM _silver s JOIN int_foret_commune f
          ON ST_Intersects(s.geom, f.geom) AND s.d > f.date_edition""")
    # Masque par année de premier passage : aire brûlée cumulée jusqu'à l'année y,
    # moins l'aire cumulée jusqu'à l'année précédente (somme = masque exactement).
    con.sql("""CREATE OR REPLACE TEMP TABLE _premier AS
        WITH ans AS (SELECT DISTINCT cle, code_insee, annee FROM _paire WHERE foret),
        cum AS (
            SELECT a.cle, a.code_insee, a.annee,
                   ST_Area(ST_Intersection(f.geom, ST_Union_Agg(p.g_effis))) AS cumul
            FROM ans a
            JOIN _paire p ON p.foret AND p.cle = a.cle AND p.code_insee = a.code_insee
                         AND p.annee <= a.annee
            JOIN int_foret_commune f ON f.cle = a.cle AND f.code_insee = a.code_insee
            GROUP BY a.cle, a.code_insee, a.annee, f.geom)
        SELECT annee, left(code_insee, 2) AS dep,
               cumul - coalesce(lag(cumul) OVER (PARTITION BY cle, code_insee ORDER BY annee), 0) AS m2
        FROM cum""")
    con.sql("""CREATE OR REPLACE TEMP TABLE _etapes AS
        WITH ed AS (SELECT num_dep AS dep, max(date_edition) AS ed FROM silver_foret GROUP BY 1)
        SELECT annee, dep, 'bronze' AS etape, sum(m2) AS m2 FROM _bronze GROUP BY ALL
        UNION ALL SELECT annee, dep, 'silver_effis', sum(m2) FROM _silver GROUP BY ALL
        UNION ALL SELECT s.annee, s.dep, 'post_edition', sum(s.m2) FROM _silver s JOIN ed USING (dep)
                  WHERE s.d > ed.ed GROUP BY ALL
        UNION ALL SELECT annee, dep, 'bdforet_toutes', sum(m2) FROM _paire GROUP BY ALL
        UNION ALL SELECT annee, dep, 'bdforet_foret', sum(m2) FROM _paire WHERE foret GROUP BY ALL
        UNION ALL SELECT annee, dep, 'masque', sum(m2) FROM _premier GROUP BY ALL
        UNION ALL SELECT annee, num_dep, 'bdiff_foret', sum(surface_foret_m2) FROM silver_feu
                  WHERE annee >= 2016 GROUP BY ALL""")
    rows = con.sql(f"""PIVOT _etapes ON etape IN ({', '.join(repr(e) for e in ETAPES)})
                       USING sum(m2) / 1e6 GROUP BY annee, dep ORDER BY annee, dep""").fetchall()
    masque = con.sql("""SELECT sum(surface_foret_brulee_m2) / 1e6 FROM int_foret_brulee_commune_effis""").fetchall()[0][0]
    con.close()

    f = lambda x: "—" if x is None else f"{x:,.1f}".replace(",", " ")
    titres = ["Bronze", "silver_effis", "Postérieur à l'édition", "∩ BD Forêt toutes formations",
              "∩ formations « Forêt »", "Masque (union, 1er passage)", "BDIFF « Surface forêt »"]
    lignes = ["# Entonnoir du masque EFFIS", "",
              "Généré par `python -m scripts.consolidation.entonnoir_effis`. Surfaces en km² ; "
              "méthode et attribution du département en tête du script. EFFIS commence le "
              "2016-02-07 ; la BDIFF s'arrête en 2025.", "",
              "| Année | Dép. | " + " | ".join(titres) + " |",
              "|---|---|" + "---|" * len(titres)]
    tot = [0.0] * len(ETAPES)
    for r in rows:
        a, d, vals = r[0], r[1], r[2:]
        lignes.append(f"| {a} | {d} | " + " | ".join(f(v) for v in vals) + " |")
        for i, v in enumerate(vals):
            tot[i] += v or 0
    lignes.append("| **Total** | | " + " | ".join(f"**{f(v)}**" for v in tot) + " |")
    lignes += ["", f"Contrôle : somme annuelle du masque {f(tot[5])} km² = "
               f"`sum(int_foret_brulee_commune_effis.surface_foret_brulee_m2)` {f(masque)} km².", ""]
    SORTIE.write_text("\n".join(lignes), encoding="utf-8")
    print("\n".join(lignes))


if __name__ == "__main__":
    console_utf8()
    main()
