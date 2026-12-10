"""Trafic routier et départs de feu, par commune.

Deux usages :

    # tout le réseau national : trafic en zone forestière (facteur communal)
    python -m analyses_kpi.routes.scripts.trafic_feux --question "Le trafic a-t-il un impact ?"

    # une route précise : communes traversées par l'A64 et TMJA de la route
    python -m analyses_kpi.routes.scripts.trafic_feux --route A64 --deps 40 \\
        --question "Le trafic de l'A64 a-t-il un impact sur les départs de feu ?"

Cible : feux de juin à septembre par commune × saison publiée (période tirée de la donnée).
KPI : véhicules·km/jour en zone forestière (sans --route) ou TMJA moyen de la
route dans la commune, 0 si elle n'est pas traversée (avec --route).
Les classes comparent donc, avec --route, les communes non traversées (classe 0)
aux communes traversées par tranches de trafic.
"""
from __future__ import annotations

from analyses_kpi.routes.scripts import outils
from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "routes"


# --mesure → (facteur de fct_facteur_commune, conversion, libellé)
MESURES = {
    "trafic": ("vehicules_km_jour_foret", 1, "Trafic en zone forestière (véh·km/jour)"),
    "routes": ("longueur_routes_foret_m", 1e-3, "Routes revêtues à moins de 50 m de la forêt (km)"),
    "chemins": ("longueur_chemins_foret_m", 1e-3, "Chemins carrossables à moins de 50 m de la forêt (km)"),
    "sentiers": ("longueur_sentiers_foret_m", 1e-3, "Sentiers à moins de 50 m de la forêt (km)"),
}


def kpi_reseau(deps, mesure: str = "trafic", millesime: int = 2019):
    code, conv, libelle = MESURES[mesure]
    if mesure == "trafic" and millesime == 2024:
        # Le facteur communal porte le TMJA 2019 ; le millésime 2024 a sa propre table
        # (sans les autoroutes concédées).
        donnees.exiger("int_trafic_foret_commune_2024")
        t = donnees.requete("SELECT code_insee, vehicules_km_jour_foret AS kpi "
                            "FROM int_trafic_foret_commune_2024")
        f = donnees.communes(deps).merge(t, on="code_insee", how="left").fillna({"kpi": 0})
        return f, libelle.replace("(véh", "2024 (véh")
    f = donnees.facteurs(code, deps=deps)
    f["kpi"] = f[code] * conv
    return f, libelle


def kpi_route(route: str, millesime: int, deps):
    """TMJA moyen (pondéré par la longueur) des sections de la route dans chaque commune."""
    donnees.exiger("silver_tmja", "dim_commune")
    df = donnees.requete("""
        WITH t AS (
            SELECT * FROM silver_tmja
            WHERE millesime = $mill AND tmja IS NOT NULL
              AND regexp_replace(upper(route), '^([A-Z]+)0*', '\\1') = $route),
        i AS (
            SELECT c.code_insee, ST_Length(ST_Intersection(t.geom, c.contour)) AS m, t.tmja
            FROM t JOIN dim_commune c ON c.courante AND ST_Intersects(t.geom, c.contour))
        SELECT code_insee, sum(m * tmja) / nullif(sum(m), 0) AS kpi, sum(m) / 1000 AS km_route
        FROM i GROUP BY 1""", mill=millesime, route=route.upper().replace(" ", ""))
    if df.empty:
        raise SystemExit(f"Aucune section TMJA {millesime} pour la route {route} : vérifier le nom "
                         "(SELECT DISTINCT route FROM silver_tmja).")
    base = donnees.communes(deps)
    out = base.merge(df, on="code_insee", how="left").fillna({"kpi": 0, "km_route": 0})
    return out, f"TMJA {route} {millesime} (véh/jour)"


def main(argv=None):
    p = outils.parser(__doc__.splitlines()[0])
    p.add_argument("--route", default=None, help="Nom de la route TMJA, ex. A64, N10 (défaut : tout le réseau)")
    p.add_argument("--millesime", type=int, default=2019, choices=(2019, 2024),
                   help="Millésime TMJA (2024 ne couvre pas les autoroutes concédées)")
    p.add_argument("--mesure", choices=sorted(MESURES), default="trafic",
                   help="Sans --route : trafic (défaut), ou longueur de routes, chemins, sentiers en forêt")
    args = p.parse_args(argv)
    sujet = f"trafic-{args.route}" if args.route else (
        "trafic-reseau" if args.mesure == "trafic" else f"{args.mesure}-foret")
    a = fiche.Analyse(KPI, args, sujet_defaut=sujet)

    if args.route:
        k, libelle = kpi_route(args.route, args.millesime, args.deps)
        a.note("La route traverse peu de communes : vérifier l'effectif de chaque classe.")
    else:
        k, libelle = kpi_reseau(args.deps, args.mesure, args.millesime)
        if args.mesure == "trafic":
            a.note("Trafic connu sur le seul réseau national (TMJA) : les départementales forestières "
                   "n'ont pas de comptage public.")
        else:
            a.note("Longueur à moins de 50 m de la forêt (tampon : hypothèse D-CONSO-82), BD TOPO 2026.")
    saisons = outils.feux_commune_saison(args.deps, args.annee_debut, args.annee_fin)
    if saisons.empty:
        raise SystemExit("Aucune saison publiée dans la période demandée.")
    a0, a1 = int(saisons["saison"].min()), int(saisons["saison"].max())
    a.note(f"Couches statiques (trafic {args.millesime}, BD TOPO 2026, communes 2026) appliquées à toutes les saisons {a0}-{a1}.")
    # Surface de l'édition BD Forêt, pas la forêt « sur pied » : celle-ci retire la forêt
    # brûlée pendant la période étudiée et dépend donc des feux eux-mêmes (D-CONSO-123).
    foret = donnees.facteurs("surface_foret_m2", deps=args.deps)[["code_insee", "surface_foret_m2"]]
    df = (saisons.groupby(["code_insee", "num_dep"], as_index=False)
                 .agg(nb_feux=("nb_feux", "sum"), saisons=("saison", "nunique"))
                 .merge(k[["code_insee", "kpi"]], on="code_insee", how="inner")
                 .merge(foret, on="code_insee", how="left"))
    df["feux_par_saison"] = df["nb_feux"] / df["saisons"]
    # Critère propre au KPI (README § 3) : le lien doit tenir à surface boisée
    # comparable, sinon il ne mesure que la taille de la forêt.
    df["strate_foret"] = stats.classes(df["surface_foret_m2"].fillna(0), n=3).map(
        lambda c: {1: "T1 petite forêt", 2: "T2 forêt moyenne", 3: "T3 grande forêt"}[int(c)])

    r = stats.resume(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    st = stats.par_groupe(df, "strate_foret", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    verdict, raisons = criteres.verdict_propose(r, g)
    meme_sens = float(((st["rho_spearman"] > 0) == (r["rho_spearman"] > 0)).mean())
    raisons.append(f"même sens à surface boisée comparable dans {meme_sens:.0%} des strates")
    if verdict == "retenu" and meme_sens < criteres.SEUILS["part_groupes_min"]:
        verdict = "à creuser"
        raisons.append("lien non confirmé à surface boisée comparable : plafonné à « à creuser »")
    concernees = int((df["kpi"] > 0).sum())
    if concernees < 10:
        verdict = "à creuser"
        raisons.append(f"seulement {concernees} communes concernées : lien non testable sur l'historique, "
                       "plafonné à « à creuser »")
    t = stats.taux_par_classe(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")

    # Graphiques continus plutôt que des barres (choix de l'équipe pour les routes,
    # 2026-12-10) : la courbe montre la forme du lien, la concentration sa force,
    # la carte de chaleur s'il tient à surface boisée comparable.
    fig, _ = outils.courbe_risque(df, "kpi", "nb_feux", "saisons",
                                      f"Risque de feu selon {outils.minuscule(libelle)}",
                                      libelle, "Feux par commune et par saison")
    a.graphique(fig, "courbe_risque", f"Feux par commune-saison selon {libelle}, en courbe avec intervalle à 95 %")
    fig, _ = outils.concentration(df, "kpi", "nb_feux",
                                      f"Concentration des feux selon {outils.minuscule(libelle)}",
                                      libelle)
    a.graphique(fig, "concentration", f"Part cumulée des feux, communes triées par {libelle}")
    fig, _ = outils.chaleur_strates(df, "kpi", "nb_feux", "saisons", "strate_foret",
                                        "Le lien tient-il à surface boisée comparable ?", libelle,
                                        "Feux par commune-saison", n=4)
    a.graphique(fig, "chaleur_strates", f"Feux par commune-saison, classes de {libelle} × tiers de surface boisée")

    a.tableau(t, "taux_par_classe")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(st.reset_index(), "resume_par_strate_foret")
    a.chiffres(r)
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.chiffres({f"rho_{d}": v for d, v in st["rho_spearman"].items()})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    from scripts.config import console_utf8

    console_utf8()
    main()
