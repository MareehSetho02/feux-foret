"""Prépare data/app/ pour le tableau de bord Streamlit (app/), en lecture seule sur l'entrepôt.

    python -m scripts.app.preparer            # tout
    python -m scripts.app.preparer --sans-couches

Écrit (data/app/, non versionné) :
    contours/{dep}_{commune|carreau}.parquet   id, nom, geojson (WGS84, simplifié) ; communes : lon, lat
                                               (point intérieur, où l'app place les feux de la commune)
    zones_carreau.parquet                      carreau × département × commune recoupée (surface)
    indice_commune_jour.parquet                indice de risque (gold_indice_risque, PR #16) + département
    sous_kpi_commune.parquet                   entrées du modèle par commune et saison, et leur rang
    indice.json                                seuils, seuil fixé (analyses_seuil), odds ratios, comparaison, textes et chiffres de la fiche
    mdf_jour.parquet, ifm_commune_jour.parquet, feux.parquet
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
            SELECT code_insee AS id, nom, {_geojson('contour', TOL['commune'])} AS geojson,
                   ST_X(pt) AS lon, ST_Y(pt) AS lat
            FROM (SELECT *, {VERS_WGS84.format(g='ST_PointOnSurface(contour)')} AS pt FROM dim_commune)
            WHERE courante AND num_dep = '{dep}' ORDER BY 1""").df()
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


def indice(con) -> None:
    """Indice de risque commune × jour (data/gold/gold_indice_risque.parquet, PR #16), recopié tel quel
    avec le département de la commune, trié par date (lecture d'un jour par filtre de date)."""
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["indice"]
    src = ROOT / cfg["parquet"]
    if not src.is_file():
        raise SystemExit(f"{cfg['parquet']} absent : lancer d'abord "
                         "python -m analyses_kpi.indice.scripts.export_indice")
    chemin = SORTIE / "indice_commune_jour.parquet"
    n_src = con.sql(f"SELECT count(*) FROM read_parquet('{src.as_posix()}')").fetchall()[0][0]
    con.sql(f"""
        COPY (SELECT i.date, i.code_insee, c.num_dep, i.indice
              FROM read_parquet('{src.as_posix()}') i
              JOIN dim_commune c ON c.courante AND c.commune_sk <> -1 AND c.code_insee = i.code_insee
              ORDER BY i.date, i.code_insee)
        TO '{chemin.as_posix()}' (FORMAT parquet, ROW_GROUP_SIZE 50000)""")
    n = con.sql(f"SELECT count(*) FROM read_parquet('{chemin.as_posix()}')").fetchall()[0][0]
    if n != n_src:
        raise SystemExit(f"indice : {n_src - n} communes-jours sans commune courante dans dim_commune")
    print(f"  {'indice_commune_jour.parquet':<40} {n:>10,} lignes")


def sous_kpi() -> None:
    """Valeurs des sous-KPI de chaque commune, telles que le modèle les lit
    (regression_logistique.table_commune_jour, lecture seule), et leur rang parmi les communes."""
    from analyses_kpi.indice.scripts.regression_logistique import table_commune_jour
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["indice"]["sous_kpi"]
    cols = [v["colonne"] for v in cfg.values()]
    d = table_commune_jour(None)
    d = d[["code_insee", "saison", *cols]].drop_duplicates(["code_insee", "saison"])
    sorties = []
    for _, g in d.groupby("saison"):
        g = g.copy()
        g["n_communes"] = len(g)
        for c in cols:   # rang 1 = valeur la plus forte parmi les communes, cette saison
            g[f"rang_{c}"] = g[c].rank(method="min", ascending=False).astype(int)
        sorties.append(g)
    _ecrire(pd.concat(sorties, ignore_index=True), "sous_kpi_commune.parquet")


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


def _espaces(t: str) -> str:
    """Texte aux blancs normalisés (un texte cité peut être coupé sur deux lignes dans sa source)."""
    return " ".join(t.split())


def _tableau_md(texte: str, apres: str) -> list[list[str]]:
    """Premier tableau Markdown qui suit la ligne contenant « apres » (lignes de données seulement)."""
    lignes = texte.splitlines()
    i = next(k for k, l in enumerate(lignes) if apres in l)
    t = []
    for l in lignes[i + 1:]:
        l = l.strip()
        if l.startswith("|"):
            t.append([c.strip() for c in l.strip("|").split("|")])
        elif t:
            break
    return t[2:]


def contenu_indice() -> None:
    """Sorties de l'indice (analyses_kpi/indice, lecture seule) → indice.json, avec contrôles :
    verdict de la fiche, colonnes des CSV, option de seuil par défaut, textes cités et graphiques."""
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    ic = cfg["indice"]
    defauts = []
    fiche, readme = _lire(ic["fiche"]), _lire(ic["readme"])
    if ic["verdict_attendu"] not in fiche:
        defauts.append(f"verdict « {ic['verdict_attendu']} » absent de {ic['fiche']} : revoir indice.mention")
    lus = {}
    attendu = {"seuils": {"option", "part_apprentissage", "seuil_indice", "part_alerte", "rappel",
                          "fausses_alertes", "communes_jours_alerte", "feux_detectes"},
               "odds_ratios": {"variable", "libelle", "unite", "odds_ratio", "ic95_bas", "ic95_haut", "p_value"},
               "comparaison": {"reference", "regle", "part_alerte", "rappel", "fausses_alertes",
                               "communes_jours_alerte", "feux_detectes"}}
    for cle, cols in attendu.items():
        f = ROOT / ic[cle]
        if not f.is_file():
            defauts.append(f"{cle} : fichier absent : {ic[cle]}")
            continue
        df = pd.read_csv(f, encoding="utf-8")
        if not cols <= set(df.columns):
            defauts.append(f"{cle} : colonnes manquantes dans {ic[cle]} : {sorted(cols - set(df.columns))}")
        lus[cle] = df
    if "seuils" in lus and ic["seuil_defaut"] not in {*lus["seuils"]["option"], ic["seuil_fixe"]["option"]}:
        defauts.append(f"option de seuil par défaut « {ic['seuil_defaut']} » absente de {ic['seuils']} "
                       "et différente de seuil_fixe.option")
    fixe = _seuil_fixe(ic["seuil_fixe"], defauts)
    if "odds_ratios" in lus:
        manquantes = ({*ic["sous_kpi"], ic["meteo"], ic["interaction"]} - set(lus["odds_ratios"]["variable"]))
        if manquantes:
            defauts.append(f"variables absentes de {ic['odds_ratios']} : {sorted(manquantes)}")
    if "comparaison" in lus and set(cfg["evaluation"]["references"]) != set(lus["comparaison"]["regle"]):
        defauts.append(f"règles de {ic['comparaison']} différentes de evaluation.references")
    for t in ic["textes"]:
        if _espaces(t["texte"]) not in _espaces(_lire(t["source"])):
            defauts.append(f"indice.textes « {t['titre']} » : texte absent de {t['source']}")
    for g in ic["graphiques"]:
        if not (ROOT / g["fichier"]).is_file():
            defauts.append(f"indice : graphique absent du dépôt : {g['fichier']}")
        if _espaces(g["legende"]) not in _espaces(_lire(g["source"])):
            defauts.append(f"indice légende : texte absent de {g['source']} : « {g['legende'][:60]}… »")
    for l in cfg.get("limites_indice", []):
        if _espaces(l) not in _espaces(fiche):
            defauts.append(f"limites_indice : texte absent de {ic['fiche']} : « {l[:60]}… »")
    if defauts:
        raise SystemExit("Sorties de l'indice non conformes à app/config.yaml :\n  " + "\n  ".join(defauts))
    sortie = {k: df.to_dict(orient="records") for k, df in lus.items()}
    sortie["seuil_fixe"] = fixe
    sortie["chiffres"] = _tableau_md(fiche, "## Chiffres")
    sortie["variables"] = _tableau_md(readme, "**Entrées**")
    (SORTIE / "indice.json").write_text(json.dumps(sortie, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {'indice.json':<40} {len(lus['seuils'])} seuils, {len(lus['odds_ratios'])} odds ratios, "
          f"{len(lus['comparaison'])} comparaisons, {len(sortie['chiffres'])} chiffres de la fiche "
          f"({len(ic['graphiques'])} graphiques et {len(ic['textes'])} textes vérifiés), "
          f"seuil fixé {fixe['seuil']} ({fixe['critere']} = {fixe['parametre']})")


def _seuil_fixe(sf: dict, defauts: list[str]) -> dict | None:
    """Seuil fixé (analyses_seuil) : ligne du critère principal de parametres.yaml dans
    seuils-par-critere.csv, contrôlée contre le « Seuil proposé » de la fiche ; chiffres de
    l'évaluation 2024-2025 à ce seuil (courbe-evaluation.csv, intervalles, départements)."""
    n0 = len(defauts)
    fichiers = {k: ROOT / sf[k] for k in ("fiche", "parametres", "criteres", "evaluation", "intervalles",
                                          "departements")}
    for k, f in fichiers.items():
        if not f.is_file():
            defauts.append(f"seuil_fixe.{k} : fichier absent : {sf[k]}")
    if not (ROOT / sf["graphique"]["fichier"]).is_file():
        defauts.append(f"seuil_fixe : graphique absent du dépôt : {sf['graphique']['fichier']}")
    if len(defauts) > n0:
        return None
    fiche = _lire(sf["fiche"])
    if _espaces(sf["graphique"]["legende"]) not in _espaces(fiche):
        defauts.append(f"seuil_fixe : légende absente de {sf['fiche']}")
    principal = yaml.safe_load(fichiers["parametres"].read_text(encoding="utf-8"))["critere_principal"]
    crit = pd.read_csv(fichiers["criteres"], encoding="utf-8")
    ligne = crit[(crit["critere"] == principal["nom"])
                 & (pd.to_numeric(crit["parametre"], errors="coerce") == float(principal["valeur"]))]
    if len(ligne) != 1:
        defauts.append(f"seuil_fixe : critère principal {principal} absent de {sf['criteres']}")
        return None
    c = ligne.iloc[0]
    seuil = float(c["seuil"])
    texte = f"{seuil:g}".replace(".", ",")
    if f"| Seuil proposé | **{texte}**" not in fiche:
        defauts.append(f"seuil_fixe : la fiche {sf['fiche']} ne propose pas le seuil {texte}")
    ev = pd.read_csv(fichiers["evaluation"], encoding="utf-8")
    e = ev[ev["seuil"] == seuil]
    if len(e) != 1:
        defauts.append(f"seuil_fixe : seuil {seuil} absent de {sf['evaluation']}")
        return None
    e = e.iloc[0]
    ic = pd.read_csv(fichiers["intervalles"], encoding="utf-8").set_index("regle")
    if not {"indice", "mdf"} <= set(ic.index):
        defauts.append(f"seuil_fixe : règles « indice » et « mdf » attendues dans {sf['intervalles']}")
        return None
    return {
        "seuil": seuil, "critere": principal["nom"], "parametre": float(principal["valeur"]),
        "calibration": {"rappel": float(c["rappel"]), "charge": float(c["charge"])},
        "evaluation": {k: float(e[k]) for k in ("rappel", "charge", "feux_couverts", "declenches",
                                                "feux_pour_1000", "feux_manques")},
        "intervalles": ic.reset_index().to_dict(orient="records"),
        "tableau_evaluation": _tableau_md(fiche, "## Évaluation 2024-2025"),
        "departements": pd.read_csv(fichiers["departements"], encoding="utf-8",
                                    dtype={"dep": str}).to_dict(orient="records"),
    }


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
        if _espaces(texte) not in _espaces(_lire(source)):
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
        "indice": bornes(f"SELECT min(date), max(date) FROM read_parquet('{(SORTIE / 'indice_commune_jour.parquet').as_posix()}')"),
    }
    # référence de lecture de l'indice (D-APP-32) : indice moyen des communes-jours de calibration
    # (analyses_seuil/parametres.yaml, périodes.calibration, 2006-2023) ; l'application affiche « × N la moyenne »
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["indice"]["seuil_fixe"]
    a, b = yaml.safe_load((ROOT / cfg["parametres"]).read_text(encoding="utf-8"))["periodes"]["calibration"]
    m["indice_moyen"] = float(con.sql(
        f"SELECT avg(indice) FROM read_parquet('{(SORTIE / 'indice_commune_jour.parquet').as_posix()}') "
        f"WHERE year(date) BETWEEN {int(a)} AND {int(b)}").fetchall()[0][0])
    m["indice_moyen_periode"] = [int(a), int(b)]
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
        indice(con)
        meteo_feux(con)
        if not a.sans_couches:
            couches(con)
        sources_fraicheur(con)
        meta(con)
        con.close()
        sous_kpi()
        evaluation()
        contenu()
        contenu_indice()
    return 0


if __name__ == "__main__":
    console_utf8()
    sys.exit(main())
