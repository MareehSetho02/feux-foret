"""Chargement des données préparées (data/app/, python -m scripts.app.preparer), avec cache.

Lecture seule : l'application ne se connecte jamais à data/warehouse/feux.duckdb.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

import pandas as pd
import pyarrow.dataset as ds
import streamlit as st
import yaml

RACINE = pathlib.Path(__file__).resolve().parents[2]
DONNEES = RACINE / "data" / "app"
CONFIG = RACINE / "app" / "config.yaml"
DEPARTEMENTS = {"33": "Gironde", "40": "Landes", "47": "Lot-et-Garonne"}
MAILLES = {"carreau": "Carreaux DFCI", "commune": "Communes"}


# fichiers écrits par scripts.app.preparer, surveillés pour vider le cache quand ils changent
SURVEILLES = ("meta.json", "indice.json", "analyses.json")


@st.cache_resource
def _etat_donnees() -> dict:
    """Date des données préparées vues par ce serveur (partagée entre les sessions)."""
    return {"date": None}


def verifier_preparation() -> None:
    """Arrête la page avec un message clair si data/app/ n'a pas été préparé ; vide le cache des
    données si scripts.app.preparer a été relancé depuis (D-APP-24), sans redémarrer le serveur."""
    if not (DONNEES / "meta.json").exists():
        st.error("Lancez d'abord `python -m scripts.app.preparer` (lecture seule de l'entrepôt).",
                 title="Données de l'application absentes")
        st.stop()
    date = max((DONNEES / f).stat().st_mtime for f in SURVEILLES if (DONNEES / f).exists())
    etat = _etat_donnees()
    if etat["date"] != date:
        # aussi à la première lecture : un serveur lancé avant cette vérification (ou dont le code a
        # été rechargé à chaud) peut garder en cache des données d'une préparation antérieure
        st.cache_data.clear()
        etat["date"] = date


@st.cache_data
def _config(date_modif: float) -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def config() -> dict:
    """app/config.yaml relu dès qu'il change : un changement de statut s'affiche au prochain affichage."""
    return _config(CONFIG.stat().st_mtime)


@st.cache_data
def meta() -> dict:
    m = json.loads((DONNEES / "meta.json").read_text(encoding="utf-8"))
    for k in ("mdf", "ifm", "feux", "indice"):
        m[k] = [dt.date.fromisoformat(x) for x in m[k]]
    return m


@st.cache_data
def _parquet(nom: str) -> pd.DataFrame:
    return pd.read_parquet(DONNEES / nom)


@st.cache_data
def contours(dep: str, maille: str) -> tuple[list[dict], list[float]]:
    """Entités GeoJSON (sans valeur d'indice) et centre [lon, lat] de la vue."""
    df = _parquet(f"contours/{dep}_{maille}.parquet")
    entites, lons, lats = [], [], []
    for r in df.itertuples():
        g = json.loads(r.geojson)
        entites.append({"type": "Feature", "geometry": g, "properties": {"id": r.id, "nom": r.nom}})
        anneaux = g["coordinates"] if g["type"] == "Polygon" else [a for p in g["coordinates"] for a in p]
        for a in anneaux[:1]:
            lons += [p[0] for p in a[::10]]
            lats += [p[1] for p in a[::10]]
    centre = [(min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2]
    return entites, centre


@st.cache_data
def couche(nom: str) -> dict:
    """Couche activable (EFFIS, OLD, forêt) en FeatureCollection."""
    df = _parquet(f"couches/{nom}.parquet")
    props = [c for c in df.columns if c != "geojson"]
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": json.loads(r["geojson"]),
         "properties": {c: str(r[c]) for c in props}} for _, r in df.iterrows()]}


@st.cache_data
def indice_cfg() -> dict:
    """Sorties de l'indice préparées (indice.json) : seuils, odds ratios, comparaison, chiffres, variables."""
    return json.loads((DONNEES / "indice.json").read_text(encoding="utf-8"))


def seuils() -> pd.DataFrame:
    """Options de seuil (seuils.csv), de la plus exigeante (5 %) à la plus large (20 %)."""
    return pd.DataFrame(indice_cfg()["seuils"]).sort_values("part_apprentissage").reset_index(drop=True)


def seuil_fixe() -> dict:
    """Seuil de déclenchement fixé (analyses_seuil, D-SEUIL-12) et son évaluation 2024-2025."""
    return indice_cfg()["seuil_fixe"]


def odds_ratios() -> pd.DataFrame:
    return pd.DataFrame(indice_cfg()["odds_ratios"]).set_index("variable")


# Classes de la carte (D-APP-27) : bornes = pistes de seuils.csv (20 %, 15 %, 10 %, 5 %) + le seuil choisi
# s'il n'en fait pas partie (seuil fixé 0,302). La classe est le nombre de bornes atteintes : une zone est
# donc en alerte exactement quand sa classe atteint celle du seuil choisi (couleur et contour concordent).
def bornes_classes(seuil: float | None = None) -> list[tuple[float, str]]:
    """(valeur, libellé) des bornes, croissantes ; le seuil choisi est ajouté s'il n'est pas une piste."""
    s = seuils()
    bornes = [(float(v), f"≥ {o.split(' ')[0]} % ({fmt(v, 2)})") for o, v in zip(s["option"], s["seuil_indice"])]
    if seuil is not None and all(abs(v - seuil) > 1e-12 for v, _ in bornes):
        bornes.append((float(seuil), f"≥ seuil choisi ({fmt(seuil, 3)})"))
    return sorted(bornes)


def libelles_classes(seuil: float | None = None) -> list[str]:
    b = bornes_classes(seuil)
    return [f"sous {fmt(b[0][0], 2)}"] + [lib for _, lib in b]


def classe(x: float, seuil: float | None = None) -> int | None:
    if x != x:   # NaN : pas d'indice
        return None
    return int(sum(x >= v for v, _ in bornes_classes(seuil)))


def fmt(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def fois_moyenne(x: float) -> str | None:
    """Indice lu par rapport à la moyenne des communes-jours de calibration (D-APP-32) : « × 6,2 ».
    None si data/app/ a été préparé avant l'ajout de cette moyenne."""
    moy = meta().get("indice_moyen")
    if not moy or x != x:
        return None
    r = x / moy
    return f"× {fmt(r, 1 if r < 10 else 0)}"


def lecture_indice(x: float, d: int = 2) -> str:
    """« 0,31 (× 6,2 la moyenne) », ou la valeur seule."""
    f = fois_moyenne(x)
    return fmt(x, d) + (f" ({f} la moyenne)" if f else "")


@st.cache_data
def sous_kpi_saison(saison: int) -> pd.DataFrame:
    """Entrées du modèle et rangs de toutes les communes pour une saison (bornée), indexées par code_insee."""
    s = _parquet("sous_kpi_commune.parquet")
    saison = min(max(saison, int(s["saison"].min())), int(s["saison"].max()))
    return s[s["saison"] == saison].set_index("code_insee")


def indice_dispo(d1: dt.date, d2: dt.date) -> bool:
    a, b = meta()["indice"]
    return d2 >= a and d1 <= b


@st.cache_data(max_entries=64)
def indice_jour(d: dt.date) -> pd.DataFrame:
    """Indice des communes un jour donné (lecture filtrée du Parquet trié par date)."""
    t = ds.dataset(DONNEES / "indice_commune_jour.parquet").to_table(filter=ds.field("date") == d)
    return t.to_pandas()


@st.cache_data(max_entries=16)
def indice_periode(d1: dt.date, d2: dt.date, communes: tuple[str, ...]) -> pd.DataFrame:
    """Indice des communes données, chaque jour d'une période (mode rétrospectif)."""
    t = ds.dataset(DONNEES / "indice_commune_jour.parquet").to_table(
        filter=(ds.field("date") >= d1) & (ds.field("date") <= d2) & ds.field("code_insee").isin(list(communes)))
    df = t.to_pandas()
    df["date"] = pd.to_datetime(df["date"]).dt.date
    return df


@st.cache_data
def noms() -> pd.DataFrame:
    """code_insee → nom, num_dep, pour les communes des trois départements."""
    return pd.concat([_parquet(f"contours/{d}_commune.parquet")[["id", "nom"]].assign(num_dep=d)
                      for d in DEPARTEMENTS]).rename(columns={"id": "code_insee"}).set_index("code_insee")


def zones_carreau() -> pd.DataFrame:
    """Carreau DFCI × commune recoupée (code_dfci, code_insee, num_dep, surface_m2)."""
    return _parquet("zones_carreau.parquet")


@st.cache_data
def communes_zones(dep: str, maille: str) -> pd.DataFrame:
    """Zones affichées et communes qui leur donnent leur valeur : id, code_insee, surface_m2.
    Commune : la commune elle-même ; carreau DFCI : toutes les communes qu'il recoupe."""
    if maille == "commune":
        c = _parquet(f"contours/{dep}_commune.parquet")
        return pd.DataFrame({"id": c["id"], "code_insee": c["id"], "surface_m2": 1.0})
    zc = zones_carreau()
    ids = set(zc.loc[zc["num_dep"] == dep, "code_dfci"])
    return zc[zc["code_dfci"].isin(ids)].rename(columns={"code_dfci": "id"})[["id", "code_insee", "surface_m2"]]


def zones(dep: str, maille: str, valeurs: pd.DataFrame, regle_carreau: str) -> pd.DataFrame:
    """Valeur de chaque zone : id, indice, commune_ref, nom_ref (+ colonnes de « valeurs »).
    valeurs : une ligne par commune (code_insee, indice, ...). Carreau : indice maximal des communes
    qu'il recoupe (« max ») ou indice de la commune qui en couvre la plus grande part (« surface »)."""
    m = communes_zones(dep, maille).merge(valeurs, on="code_insee", how="left")
    tri = ["indice", "surface_m2"] if regle_carreau == "max" else ["surface_m2", "indice"]
    ref = m.sort_values(tri, ascending=False, na_position="last").drop_duplicates("id")
    ref = ref.rename(columns={"code_insee": "commune_ref"})
    ref["nom_ref"] = ref["commune_ref"].map(noms()["nom"])
    return ref.drop(columns="surface_m2").reset_index(drop=True)


@st.cache_data
def sous_kpi(code_insee: str, saison: int) -> pd.Series | None:
    """Entrées du modèle pour une commune (saison bornée aux saisons de l'indice) et leurs rangs."""
    s = _parquet("sous_kpi_commune.parquet")
    saison = min(max(saison, int(s["saison"].min())), int(s["saison"].max()))
    r = s[(s["code_insee"] == code_insee) & (s["saison"] == saison)]
    return None if r.empty else r.iloc[0]


@st.cache_data
def mdf() -> pd.DataFrame:
    d = _parquet("mdf_jour.parquet")
    d["date"] = pd.to_datetime(d["date"]).dt.date
    return d


@st.cache_data(max_entries=64)
def ifm_jour(d: dt.date) -> pd.DataFrame:
    """IFM des communes un jour donné (lecture filtrée du Parquet trié par date)."""
    t = ds.dataset(DONNEES / "ifm_commune_jour.parquet").to_table(filter=ds.field("date") == d)
    return t.to_pandas()


@st.cache_data(max_entries=16)
def ifm_periode(d1: dt.date, d2: dt.date, dep: str) -> pd.DataFrame:
    """Médiane départementale de l'IFM par jour sur une période."""
    t = ds.dataset(DONNEES / "ifm_commune_jour.parquet").to_table(
        filter=(ds.field("date") >= d1) & (ds.field("date") <= d2)
        & (ds.field("num_dep") == dep)).to_pandas()
    return t.groupby("date", as_index=False)["ifm"].median()


@st.cache_data
def feux() -> pd.DataFrame:
    f = _parquet("feux.parquet")
    f["date"] = pd.to_datetime(f["date"]).dt.date
    return f


@st.cache_data
def points_communes() -> pd.DataFrame | None:
    """code_insee → lon, lat : point intérieur de la commune (ST_PointOnSurface), où la carte place ses
    feux (la BDIFF ne donne pas le lieu de départ). None si data/app/ a été préparé avant D-APP-37."""
    t = [_parquet(f"contours/{d}_commune.parquet") for d in DEPARTEMENTS]
    if any("lon" not in x.columns for x in t):
        return None
    return pd.concat(t)[["id", "lon", "lat"]].rename(columns={"id": "code_insee"}).set_index("code_insee")


@st.cache_data
def feux_commune(code_insee: str) -> pd.DataFrame:
    """Feux BDIFF d'une commune, du plus récent au plus ancien."""
    f = feux()
    return f[f["code_insee"] == code_insee].sort_values("date", ascending=False).reset_index(drop=True)


@st.cache_data
def rang_feux(dep: str) -> pd.Series:
    """Rang de chaque commune du département par nombre de feux BDIFF (1 = le plus de feux)."""
    f = feux()
    n = f[f["num_dep"] == dep].groupby("code_insee").size()
    return n.rank(method="min", ascending=False).astype(int)


@st.cache_data
def sources() -> pd.DataFrame:
    return _parquet("sources.parquet")


@st.cache_data
def evaluation_reference() -> pd.DataFrame:
    return _parquet("evaluation_reference.parquet")


@st.cache_data
def analyses() -> dict[str, list[dict]]:
    """Analyses de chaque élément de l'arbre, recopiées des INDEX.md (id → lignes)."""
    f = DONNEES / "analyses.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
