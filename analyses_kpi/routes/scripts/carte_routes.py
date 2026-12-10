"""Cartes du KPI routes : par commune et par carreau DFCI (2 km).

    python -m analyses_kpi.routes.scripts.carte_routes [--sortie DOSSIER] [--tolerance 100]

Produit, dans analyses_kpi/routes/cartes/<date>/ par défaut :
  - carte_communes.png : densité de routes en forêt et feux par saison, par commune ;
  - carte_carreaux.png : densité de routes en forêt, par carreau DFCI ;
  - donnees_carte.json : les deux couches (Lambert 93, en mètres) pour une carte interactive.

Les longueurs en forêt par carreau suivent la même règle que le facteur communal
int_route_foret_commune : tronçons BD TOPO coupés par la zone forestière de chaque
commune (int_zone_foret_commune), puis par le carreau. Le trafic croise les sections
TMJA du même millésime que le facteur communal (2019) avec ces mêmes morceaux de forêt.

Les feux n'ont pas de carreau DFCI dans la base (BDIFF y est rattaché à la commune) :
la couche carreaux ne porte donc pas de feux.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.colors import LogNorm
from matplotlib.patches import Polygon

from analyses_kpi.routes.scripts import outils
from analyses_kpi._commun import donnees, graphiques

ICI = Path(__file__).resolve().parents[1]

# Mêmes regroupements que le facteur communal (int_route_foret_commune).
CATEGORIES = """CASE
    WHEN r.nature IN ('Chemin', 'Route empierrée') THEN 'chemins'
    WHEN r.nature IN ('Sentier', 'Escalier') THEN 'sentiers'
    ELSE 'routes' END"""


def morceaux_foret_sql() -> str:
    return """morceau AS (
        SELECT k.code_dfci, z.code_insee, ST_Intersection(z.geom, k.geom) AS geom
        FROM int_zone_foret_commune z JOIN dim_carreau k ON ST_Intersects(z.geom, k.geom))"""


def carreaux() -> pd.DataFrame:
    donnees.exiger("dim_carreau", "int_zone_foret_commune", "silver_route", "silver_tmja")
    geo = donnees.requete("""
        SELECT code_dfci, ST_AsGeoJSON(geom) AS geojson, surface_m2 FROM dim_carreau
        WHERE geom IS NOT NULL AND code_dfci <> '-1'""")  # membre inconnu exclu
    lon = donnees.requete(f"""
        WITH {morceaux_foret_sql()}
        SELECT m.code_dfci, {CATEGORIES} AS cat, sum(ST_Length(ST_Intersection(r.geom, m.geom))) / 1e3 AS km
        FROM silver_route r JOIN morceau m ON ST_Intersects(r.geom, m.geom)
        GROUP BY 1, 2""")
    lon = lon.pivot_table(index="code_dfci", columns="cat", values="km", fill_value=0)
    lon.columns = [f"km_{c}" for c in lon.columns]
    foret = donnees.requete(f"""
        WITH {morceaux_foret_sql()}
        SELECT code_dfci, sum(ST_Area(geom)) / 1e6 AS foret_km2 FROM morceau GROUP BY 1""")
    trafic = donnees.requete(f"""
        WITH {morceaux_foret_sql()},
        t AS (SELECT geom, tmja FROM silver_tmja WHERE millesime = 2019 AND tmja IS NOT NULL)
        SELECT m.code_dfci, sum(ST_Length(ST_Intersection(t.geom, m.geom)) / 1e3 * t.tmja) AS vkm
        FROM t JOIN morceau m ON ST_Intersects(t.geom, m.geom) GROUP BY 1""")
    df = (geo.merge(foret, on="code_dfci", how="left")
             .merge(lon.reset_index(), on="code_dfci", how="left")
             .merge(trafic, on="code_dfci", how="left"))
    return df.fillna({c: 0 for c in df.columns if c not in ("code_dfci", "geojson")})


def communes(tolerance: float) -> pd.DataFrame:
    donnees.exiger("dim_commune")
    geo = donnees.requete("""
        SELECT code_insee, nom, num_dep,
               ST_AsGeoJSON(ST_SimplifyPreserveTopology(contour, $tol)) AS geojson
        FROM dim_commune WHERE courante AND num_dep <> '-1'""", tol=tolerance)
    f = donnees.facteurs("longueur_routes_foret_m", "longueur_chemins_foret_m",
                         "longueur_sentiers_foret_m", "vehicules_km_jour_foret", "surface_foret_m2")
    f = f.assign(km_routes=f["longueur_routes_foret_m"] / 1e3,
                 km_chemins=f["longueur_chemins_foret_m"] / 1e3,
                 km_sentiers=f["longueur_sentiers_foret_m"] / 1e3,
                 vkm=f["vehicules_km_jour_foret"], foret_km2=f["surface_foret_m2"] / 1e6)
    s = outils.feux_commune_saison()
    feux = s.groupby("code_insee", as_index=False).agg(feux=("nb_feux", "sum"), saisons=("saison", "nunique"))
    df = (geo.merge(f[["code_insee", "km_routes", "km_chemins", "km_sentiers", "vkm", "foret_km2"]],
                    on="code_insee", how="left")
             .merge(feux, on="code_insee", how="left"))
    df["feux_par_saison"] = df["feux"] / df["saisons"]
    return df, (int(s["saison"].min()), int(s["saison"].max()))


def anneaux(geojson: str):
    g = json.loads(geojson)
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    return [p[0] for p in polys]  # anneaux extérieurs, suffisants à cette échelle


def densite(km, foret):
    return (km / foret).where(foret > 0.05)


def tracer(ax, patches, valeurs, titre, unite, cmap="YlOrRd", log=False):
    coll = PatchCollection(patches, cmap=cmap, linewidths=0.1, edgecolors="#ffffff")
    v = valeurs.to_numpy()
    coll.set_array(v)
    if log:
        pos = v[(v > 0) & ~pd.isna(v)]
        coll.set_norm(LogNorm(vmin=max(pos.min(), 1e-3), vmax=pos.max()))
    coll.set_clim(*(coll.norm.vmin, coll.norm.vmax) if log else (0, pd.Series(v).quantile(0.98)))
    ax.add_collection(coll)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(titre, fontsize=12, loc="left")
    plt.colorbar(coll, ax=ax, shrink=0.6, label=unite)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sortie", type=Path, default=None)
    p.add_argument("--tolerance", type=float, default=100, help="Simplification des contours (m)")
    args = p.parse_args(argv)
    sortie = args.sortie or ICI / "cartes" / dt.date.today().isoformat()
    sortie.mkdir(parents=True, exist_ok=True)

    k = carreaux()
    c, (a0, a1) = communes(args.tolerance)
    c["densite_routes"] = densite(c["km_routes"], c["foret_km2"])
    k["densite_routes"] = densite(k["km_routes"], k["foret_km2"])

    def couche(df, col):
        polys = [Polygon(r, closed=True) for g in df["geojson"] for r in anneaux(g)]
        vals = pd.Series([v for g, v in zip(df["geojson"], df[col]) for _ in anneaux(g)])
        return polys, vals

    fig, axes = plt.subplots(1, 3, figsize=(20, 8))
    tracer(axes[0], *couche(c, "km_routes"), "Routes en forêt (KPI testé)", "km de route en forêt", log=True)
    tracer(axes[1], *couche(c, "densite_routes"), "Densité de routes en forêt", "km de route par km² de forêt")
    tracer(axes[2], *couche(c, "feux_par_saison"), f"Feux par saison ({a0}-{a1})", "feux par saison",
           cmap="Reds")
    graphiques.pied_de_page(fig, "Données : dim_commune, fct_facteur_commune, gold_commune_saison")
    fig.savefig(sortie / "carte_communes.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 9))
    tracer(ax, *couche(k, "densite_routes"), "Routes en forêt par carreau DFCI (2 km)", "km de route par km² de forêt")
    graphiques.pied_de_page(fig, "Données : dim_carreau, int_zone_foret_commune, silver_route (BD TOPO)")
    fig.savefig(sortie / "carte_carreaux.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    arrondi = lambda x: None if pd.isna(x) else round(float(x), 3)  # noqa: E731
    data = {
        "periode": [a0, a1],
        "communes": [{
            "code": r.code_insee, "nom": r.nom, "dep": r.num_dep,
            "anneaux": [[[round(x), round(y)] for x, y in a] for a in anneaux(r.geojson)],
            **{f: arrondi(getattr(r, f)) for f in ("km_routes", "km_chemins", "km_sentiers", "vkm",
                                                   "foret_km2", "feux", "saisons", "feux_par_saison")},
        } for r in c.itertuples()],
        "carreaux": [{
            "code": r.code_dfci, "anneau": [[round(x), round(y)] for x, y in anneaux(r.geojson)[0][:-1]],
            **{f: arrondi(getattr(r, f)) for f in ("km_routes", "km_chemins", "km_sentiers", "vkm", "foret_km2")},
        } for r in k.itertuples()],
    }
    (sortie / "donnees_carte.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                                               encoding="utf-8")
    print(f"{len(c)} communes, {len(k)} carreaux -> {sortie}")


if __name__ == "__main__":
    main()
