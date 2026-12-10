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


def verifier_preparation() -> None:
    """Arrête la page avec un message clair si data/app/ n'a pas été préparé."""
    if not (DONNEES / "meta.json").exists():
        st.error("Lancez d'abord `python -m scripts.app.preparer` (lecture seule de l'entrepôt).",
                 title="Données de l'application absentes")
        st.stop()


@st.cache_data
def _config(date_modif: float) -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def config() -> dict:
    """app/config.yaml relu dès qu'il change : un changement de statut s'affiche au prochain affichage."""
    return _config(CONFIG.stat().st_mtime)


@st.cache_data
def meta() -> dict:
    m = json.loads((DONNEES / "meta.json").read_text(encoding="utf-8"))
    for k in ("mdf", "ifm", "feux"):
        m[k] = [dt.date.fromisoformat(x) for x in m[k]]
    return m


@st.cache_data
def _parquet(nom: str) -> pd.DataFrame:
    return pd.read_parquet(DONNEES / nom)


@st.cache_data
def contours(dep: str, maille: str) -> tuple[list[dict], list[float]]:
    """Entités GeoJSON (sans propriétés de score) et centre [lon, lat] de la vue."""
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


def saison_de(d: dt.date) -> int:
    """Saison du score structurel pour une date : son année, bornée aux saisons préparées."""
    a, b = meta()["saisons_score"]
    return min(max(d.year, a), b)


@st.cache_data
def score_communes(saison: int) -> pd.DataFrame:
    s = _parquet("score_commune.parquet")
    return s[s["saison"] == saison].reset_index(drop=True)


@st.cache_data
def zones(dep: str, maille: str, saison: int, regle_carreau: str) -> pd.DataFrame:
    """Une ligne par zone affichée : id, classe, score, commune de référence (code_insee, nom)."""
    s = score_communes(saison)[["code_insee", "nom", "num_dep", "classe", "score"]]
    if maille == "commune":
        z = s[s["num_dep"] == dep].rename(columns={"code_insee": "id"})
        return z.assign(commune_ref=z["id"], nom_ref=z["nom"])[
            ["id", "classe", "score", "commune_ref", "nom_ref"]]
    zc = _parquet("zones_carreau.parquet")
    ids = set(zc.loc[zc["num_dep"] == dep, "code_dfci"])
    m = zc[zc["code_dfci"].isin(ids)].merge(s, on="code_insee", how="inner", suffixes=("", "_s"))
    tri = ["score", "surface_m2"] if regle_carreau == "max" else ["surface_m2", "score"]
    ref = m.sort_values(tri, ascending=False).drop_duplicates("code_dfci")
    return ref.rename(columns={"code_dfci": "id", "code_insee": "commune_ref", "nom": "nom_ref"})[
        ["id", "classe", "score", "commune_ref", "nom_ref"]].reset_index(drop=True)


@st.cache_data
def communes_du_carreau(code_dfci: str, saison: int) -> pd.DataFrame:
    zc = _parquet("zones_carreau.parquet")
    m = zc[zc["code_dfci"] == code_dfci].merge(score_communes(saison), on="code_insee", how="left",
                                               suffixes=("", "_s"))
    return m.sort_values("score", ascending=False)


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
def feux_commune_saison() -> pd.DataFrame:
    return _parquet("feux_commune_saison.parquet")


@st.cache_data
def sources() -> pd.DataFrame:
    return _parquet("sources.parquet")


@st.cache_data
def evaluation_reference() -> pd.DataFrame:
    return _parquet("evaluation_reference.parquet")


@st.cache_data
def figures() -> dict[str, dict]:
    """Index des figures recopiées : numéro → {legende, page, branche, commit, chemin}."""
    lst = json.loads((DONNEES / "figures.json").read_text(encoding="utf-8"))
    return {f["numero"]: {**f, "chemin": str(DONNEES / "figures" / f"{f['numero']}.png")} for f in lst}
