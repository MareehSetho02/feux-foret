"""Prépare data/app/ pour le tableau de bord Streamlit (app/), en lecture seule sur l'entrepôt.

    python -m scripts.app.preparer            # tout
    python -m scripts.app.preparer --sans-couches

Écrit (data/app/, non versionné) :
    contours/{dep}_{commune|carreau}.parquet   id, nom, geojson (WGS84, simplifié)
    zones_carreau.parquet                      carreau × département × commune recoupée (surface)
    score_commune.parquet                      score structurel provisoire par commune et saison (D-APP-03)
    mdf_jour.parquet, ifm_commune_jour.parquet, feux.parquet, feux_commune_saison.parquet
    couches/{effis,old_{dep},foret_{dep}}.parquet   couches activables (WGS84, simplifiées)
    sources.parquet                            registre + fraîcheur (meta_chargement)
    evaluation_reference.parquet               docs/resultats/indicateurs.md § 4
    analyses.json                              tableaux INDEX.md des analyses citées dans app/config.yaml
    meta.json                                  périodes couvertes, commit, date de préparation
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys

import pandas as pd
import yaml

from scripts.config import ROOT, connect, console_utf8
from scripts.outils.eveil import garder_eveille

SORTIE = ROOT / "data" / "app"
CONFIG = ROOT / "app" / "config.yaml"
DEPS = ("33", "40", "47")
VERS_WGS84 = "ST_Transform({g}, 'EPSG:2154', 'EPSG:4326', always_xy := true)"
# tolérances de simplification (m, Lambert 93) : lisibles à l'échelle d'un département
TOL = {"commune": 30, "old": 25, "foret": 80, "effis": 20}


def _geojson(geom: str, tol: int) -> str:
    return f"ST_AsGeoJSON({VERS_WGS84.format(g=f'ST_SimplifyPreserveTopology({geom}, {tol})')})"


def _ecrire(df: pd.DataFrame, nom: str) -> None:
    chemin = SORTIE / nom
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(chemin, index=False)
    print(f"  {nom:<40} {len(df):>10,} lignes")


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8").stdout.strip()


def contours(con) -> None:
    """Communes courantes et carreaux DFCI par département, en WGS84."""
    for dep in DEPS:
        com = con.sql(f"""
            SELECT code_insee AS id, nom, {_geojson('contour', TOL['commune'])} AS geojson
            FROM dim_commune WHERE courante AND num_dep = '{dep}' ORDER BY 1""").df()
        _ecrire(com, f"contours/{dep}_commune.parquet")
        car = con.sql(f"""
            WITH c AS (SELECT DISTINCT p.carreau_sk FROM pont_carreau_commune p
                       JOIN dim_commune m USING (commune_sk) WHERE m.courante AND m.num_dep = '{dep}')
            SELECT d.code_dfci AS id, d.code_dfci AS nom,
                   ST_AsGeoJSON({VERS_WGS84.format(g='d.geom')}) AS geojson
            FROM dim_carreau d JOIN c USING (carreau_sk) ORDER BY 1""").df()
        _ecrire(car, f"contours/{dep}_carreau.parquet")
    # carreau → communes recoupées (toutes, y compris d'un autre département), avec la surface commune
    zc = con.sql("""
        SELECT DISTINCT d.code_dfci, m.code_insee, m.num_dep, p.surface_m2
        FROM pont_carreau_commune p JOIN dim_carreau d USING (carreau_sk)
        JOIN dim_commune m USING (commune_sk) WHERE m.courante""").df()
    _ecrire(zc, "zones_carreau.parquet")


def score(con) -> None:
    """Score structurel provisoire (D-APP-03) : moyenne des rangs (0-1) du taux de boisement,
    de la part de conifères (forêt sur pied au 1er juin de la saison) et de la longueur de routes
    revêtues à moins de 50 m de la forêt ; classes 1 à 5 par quintiles du score, chaque saison,
    sur les communes des trois départements."""
    k = con.sql("""
        SELECT k.code_insee, k.saison, k.taux_boisement, coalesce(k.part_coniferes, 0) AS part_coniferes
        FROM gold_commune_combustible_saison k""").df()
    r = con.sql("""
        SELECT c.code_insee, x.valeur AS longueur_routes_foret
        FROM fct_facteur_commune x JOIN dim_facteur f USING (facteur_sk)
        JOIN dim_commune c USING (commune_sk)
        WHERE c.courante AND f.code = 'longueur_routes_foret_m'""").df()
    com = con.sql("SELECT code_insee, nom, num_dep FROM dim_commune WHERE courante AND commune_sk <> -1").df()
    df = k.merge(r, on="code_insee", how="left").merge(com, on="code_insee", how="inner")
    df["longueur_routes_foret"] = df["longueur_routes_foret"].fillna(0)
    n_classes = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["score"]["classes"]
    sorties = []
    for _, g in df.groupby("saison"):
        g = g.copy()
        for col in ("taux_boisement", "part_coniferes", "longueur_routes_foret"):
            g[f"rang_{col}"] = (g[col].rank(method="average") - 1) / (len(g) - 1)
        g["score"] = g[[c for c in g.columns if c.startswith("rang_")]].mean(axis=1)
        g["classe"] = pd.qcut(g["score"].rank(method="first"), n_classes, labels=False) + 1
        sorties.append(g)
    out = pd.concat(sorties, ignore_index=True)
    _ecrire(out, "score_commune.parquet")


def meteo_feux(con) -> None:
    _ecrire(con.sql("SELECT num_dep, date, niveau_j1, niveau_j2 FROM gold_mdf_jour ORDER BY date, num_dep").df(),
            "mdf_jour.parquet")
    ifm = con.sql("""
        SELECT d.date, c.code_insee, c.num_dep, f.ifm
        FROM fct_commune_jour f JOIN dim_date d USING (date_sk) JOIN dim_commune c USING (commune_sk)
        WHERE f.ifm IS NOT NULL ORDER BY d.date, c.code_insee""").df()
    chemin = SORTIE / "ifm_commune_jour.parquet"
    ifm.to_parquet(chemin, index=False, row_group_size=50_000)   # lecture d'un jour par filtre de date
    print(f"  {'ifm_commune_jour.parquet':<40} {len(ifm):>10,} lignes")
    _ecrire(con.sql("""SELECT id_feu, date, annee, code_insee, num_dep, surface_m2, cause_groupe
                       FROM gold_feu_cause ORDER BY date""").df(), "feux.parquet")
    _ecrire(con.sql("""SELECT code_insee, num_dep, saison, nb_feux FROM gold_commune_saison
                       WHERE NOT saison_non_publiee""").df(), "feux_commune_saison.parquet")


def couches(con) -> None:
    _ecrire(con.sql(f"""
        SELECT id_effis AS id, coalesce(commune_libelle, '') AS nom, CAST(debut_utc AS DATE) AS debut,
               surface_m2, {_geojson('geom', TOL['effis'])} AS geojson
        FROM silver_surface_brulee_effis""").df(), "couches/effis.parquet")
    for dep in DEPS:
        _ecrire(con.sql(f"""
            SELECT id_zone_old AS id, source_zonage AS nom, {_geojson('geom', TOL['old'])} AS geojson
            FROM silver_zone_old WHERE num_dep = '{dep}'""").df(), f"couches/old_{dep}.parquet")
        _ecrire(con.sql(f"""
            SELECT f.code_insee AS id, c.nom, {_geojson('f.geom', TOL['foret'])} AS geojson
            FROM int_zone_foret_commune f JOIN dim_commune c ON c.courante AND c.code_insee = f.code_insee
            WHERE c.num_dep = '{dep}'""").df(), f"couches/foret_{dep}.parquet")


def sources_fraicheur(con) -> None:
    reg = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    lignes = [{k: s.get(k) for k in ("code", "libelle", "producteur", "statut", "periodicite",
                                     "seuil_actualite", "licence", "fraicheur", "motif")} for s in reg]
    df = pd.DataFrame(lignes)
    m = con.sql("""
        SELECT source AS code, max(horodatage) AS dernier_chargement, max(date_max_donnee) AS derniere_donnee
        FROM meta_chargement WHERE statut = 'succès' GROUP BY 1""").df()
    df = df.merge(m, on="code", how="left")
    df["seuil_actualite"] = pd.to_numeric(df["seuil_actualite"], errors="coerce")
    _ecrire(df, "sources.parquet")


def evaluation() -> None:
    """Tableau § 4 de docs/resultats/indicateurs.md (règles évaluées, commune × jour, 2024-2025)."""
    texte = (ROOT / "docs" / "resultats" / "indicateurs.md").read_text(encoding="utf-8")
    bloc = re.search(r"^## 4\..*?(?=^## |\Z)", texte, re.S | re.M).group(0)
    lignes = [l for l in bloc.splitlines() if l.startswith("|")]
    entete = [c.strip() for c in lignes[0].strip("|").split("|")]
    rows = [[c.strip() for c in l.strip("|").split("|")] for l in lignes[2:]]
    df = pd.DataFrame(rows, columns=entete)
    for c in entete[2:]:
        df[c] = pd.to_numeric(df[c])
    _ecrire(df, "evaluation_reference.parquet")


def _lire(chemin: str) -> str:
    f = ROOT / chemin
    return f.read_text(encoding="utf-8") if f.is_file() else ""


def _index(chemin: str) -> list[dict]:
    """Tableau d'un INDEX.md d'analyses : date, membre, sujet, verdict, commit, fiche (chemin du dépôt)."""
    dossier = pathlib.PurePosixPath(chemin).parent
    lignes = [l for l in _lire(chemin).splitlines() if l.startswith("|")][2:]
    sortie = []
    for l in lignes:
        c = [x.strip() for x in l.strip("|").split("|")]
        lien = re.search(r"\(([^)]+)\)", c[5])
        sortie.append({"date": c[0], "membre": c[1], "sujet": c[2], "verdict": c[3], "commit": c[4].strip("`"),
                       "fiche": str(dossier / lien.group(1)) if lien else ""})
    return sortie


def contenu() -> None:
    """Vérifie que chaque texte de app/config.yaml figure mot pour mot dans son fichier source et que
    chaque graphique cité existe dans le dépôt (arrêt sinon, D-APP-12) ; recopie les INDEX.md."""
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    arbre = _lire(cfg["arbre"])
    defauts, analyses, n_graph = [], {}, 0

    def cite(texte: str, source: str, quoi: str) -> None:
        if texte not in _lire(source):
            defauts.append(f"{quoi} : texte absent de {source} : « {texte[:70]}… »")

    if not arbre:
        defauts.append(f"arbre introuvable : {cfg['arbre']}")
    for ind in cfg["indicateurs"]:
        if ind["groupe"] not in cfg["groupes"]:
            defauts.append(f"{ind['id']} : groupe inconnu « {ind['groupe']} »")
        for champ in ("definition", "formule", "grain", "donnees"):
            if champ in ind:
                cite(ind[champ], cfg["arbre"], f"{ind['id']}.{champ}")
        if "statut" in ind:
            cite(f"**Statut du sous-KPI** : {ind['statut']}", ind["statut_source"], f"{ind['id']}.statut")
        if "index" in ind:
            analyses[ind["id"]] = _index(ind["index"])
            if not analyses[ind["id"]]:
                defauts.append(f"{ind['id']} : aucune analyse lue dans {ind['index']}")
        for g in ind.get("graphiques", []):
            n_graph += 1
            if not (ROOT / g["fichier"]).is_file():
                defauts.append(f"{ind['id']} : graphique absent du dépôt : {g['fichier']}")
            cite(g["legende"], g["source"], f"{ind['id']} légende")
    cite(cfg["retires"]["citation"], cfg["arbre"], "retires")
    for champ in ("protocole", "criteres"):
        cite(cfg["evaluation"][champ], cfg["arbre"], f"evaluation.{champ}")
    if defauts:
        raise SystemExit("app/config.yaml ne correspond plus au dépôt :\n  " + "\n  ".join(defauts))
    (SORTIE / "analyses.json").write_text(json.dumps(analyses, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {'analyses.json':<40} {sum(map(len, analyses.values())):>10} analyses "
          f"({n_graph} graphiques et textes vérifiés)")


def meta(con) -> None:
    def bornes(sql):
        a, b = con.sql(sql).fetchall()[0]
        return [str(a), str(b)]
    m = {
        "prepare_le": dt.datetime.now().isoformat(timespec="seconds"),
        "commit": _git("rev-parse", "--short", "HEAD"),
        "branche": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "mdf": bornes("SELECT min(date), max(date) FROM gold_mdf_jour"),
        "ifm": bornes("""SELECT min(d.date), max(d.date) FROM fct_commune_jour f JOIN dim_date d USING (date_sk)
                         WHERE f.ifm IS NOT NULL"""),
        "feux": bornes("SELECT min(date), max(date) FROM gold_feu_cause"),
        "saisons_score": [int(x) for x in con.sql(
            "SELECT min(saison), max(saison) FROM gold_commune_combustible_saison").fetchall()[0]],
    }
    (SORTIE / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  meta.json : {m}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sans-couches", action="store_true", help="ne pas refaire les couches EFFIS, OLD, forêt")
    a = p.parse_args(argv)
    SORTIE.mkdir(parents=True, exist_ok=True)
    with garder_eveille():
        con = connect(read_only=True)
        contours(con)
        score(con)
        meteo_feux(con)
        if not a.sans_couches:
            couches(con)
        sources_fraicheur(con)
        meta(con)
        con.close()
        evaluation()
        contenu()
    return 0


if __name__ == "__main__":
    console_utf8()
    sys.exit(main())
