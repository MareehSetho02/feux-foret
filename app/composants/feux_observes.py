"""Feux observés (BDIFF) face à l'indice (D-APP-37, D-APP-38).

Saison rejouée (mode rétrospectif) : chaque feu de la période est confronté à l'indice de sa commune
le jour du feu ; il est « tombé un jour d'alerte » si cet indice est ≥ au seuil choisi, la même règle que
la page Évaluation (feux couverts). La BDIFF localise les feux à la commune : la carte place les feux
d'une commune sur un point intérieur de la commune, jamais sur un lieu de départ.

Fiche d'une zone : historique des feux de la commune sur toute la période BDIFF.
"""
from __future__ import annotations

import pandas as pd
import pydeck as pdk
import streamlit as st

from composants import chargement as ch

# Point blanc : tous les feux de la commune sont tombés un jour d'alerte ; point jaune : au moins un feu
# est tombé hors alerte (feu manqué par le seuil choisi). Couleurs claires cerclées de noir : lisibles sur
# les rouges foncés des communes en alerte comme sur les orangés clairs (le bleu nuit s'y perdait).
COUVERT = [255, 255, 255, 240]
MANQUE = [255, 214, 0, 250]
TRAIT = [10, 10, 10, 255]


def periode(dep: str, debut, fin, v: pd.DataFrame, seuil: float) -> pd.DataFrame:
    """Feux du département sur la période, avec l'indice de leur commune le jour du feu.

    v : indice commune × jour de la période (date, code_insee, indice). Colonnes rendues : id_feu, date,
    code_insee, surface_m2, cause_groupe, indice (NaN : jour hors indice), statut (alerte, hors_alerte,
    hors_indice)."""
    f = ch.feux()
    f = f[(f["num_dep"] == dep) & (f["date"] >= debut) & (f["date"] <= fin)]
    f = f.merge(v[["date", "code_insee", "indice"]], on=["date", "code_insee"], how="left")
    f["statut"] = "hors_indice"
    f.loc[f["indice"].notna(), "statut"] = "hors_alerte"
    f.loc[f["indice"] >= seuil, "statut"] = "alerte"
    return f.sort_values("date", ascending=False).reset_index(drop=True)


def resume(f: pd.DataFrame) -> tuple[int, int, int]:
    """(feux de la période, feux jugeables (jour couvert par l'indice), feux tombés un jour d'alerte)."""
    return len(f), int((f["statut"] != "hors_indice").sum()), int((f["statut"] == "alerte").sum())


def calque(f: pd.DataFrame) -> pdk.Layer | None:
    """Un point par commune ayant eu au moins un feu, taille selon le nombre de feux."""
    pts = ch.points_communes()
    if f.empty or pts is None:
        return None
    g = f.groupby("code_insee").agg(n=("id_feu", "size"), alerte=("statut", lambda s: int((s == "alerte").sum())),
                                    jugeables=("statut", lambda s: int((s != "hors_indice").sum())),
                                    surface=("surface_m2", "sum")).reset_index()
    g = g.join(pts, on="code_insee").dropna(subset=["lon"])
    noms = ch.noms()["nom"]
    donnees = [{"position": [r.lon, r.lat], "rayon": 700 + 500 * (r.n ** .5),
                "remplissage": COUVERT if r.jugeables and r.alerte == r.jugeables else MANQUE,
                "nom": noms.get(r.code_insee, r.code_insee),
                "alerte": f"{r.n} feu{'x' if r.n > 1 else ''}",
                "valeur": f"{r.alerte} / {r.jugeables} tombé{'s' if r.alerte > 1 else ''} un jour d'alerte"
                          + (f" ({r.n - r.jugeables} hors indice)" if r.n > r.jugeables else ""),
                "info": f"{ch.fmt(r.surface / 1e4, 1)} ha brûlés · point placé dans la commune : la BDIFF "
                        "ne donne pas le lieu de départ"} for r in g.itertuples()]
    return pdk.Layer("ScatterplotLayer", id="feux", data=donnees, pickable=True, stroked=True, filled=True,
                     get_position="position", get_radius="rayon", radius_min_pixels=4, radius_max_pixels=16,
                     get_fill_color="remplissage", get_line_color=TRAIT, line_width_min_pixels=1.5)


def legende(f: pd.DataFrame) -> None:
    if ch.points_communes() is None:
        st.caption(":orange[Feux non placés sur la carte : relancez `python -m scripts.app.preparer`.]")
        return
    st.caption("Points : communes où un feu a été observé sur la période (BDIFF), taille selon le nombre de feux. "
               "Blanc : tous ses feux sont tombés un jour où la commune était en alerte ; jaune : au moins un feu "
               "est tombé hors alerte. Le point est placé dans la commune, pas au lieu de départ.")


def bilan(f: pd.DataFrame) -> str:
    """Phrase du bandeau : feux de la période et part tombée un jour d'alerte."""
    n, j, a = resume(f)
    if n == 0:
        return "Aucun feu observé sur la période (BDIFF)."
    txt = f"**{n}** feu{'x' if n > 1 else ''} observé{'s' if n > 1 else ''} sur la période (BDIFF)"
    if j == 0:
        return txt + ", tous hors des jours couverts par l'indice."
    txt += (f", dont **{a} sur {j} ({ch.fmt(a / j * 100, 0)} %)** tombés une commune-jour en alerte au seuil "
            "choisi")
    return txt + (f" ; {n - j} hors des jours de l'indice." if n > j else ".")


STATUTS = {"alerte": "OUI", "hors_alerte": "NON", "hors_indice": "hors indice"}


def tableau(f: pd.DataFrame) -> None:
    """Dépliant sous la carte : les feux de la période, un par ligne."""
    n, j, a = resume(f)
    with st.expander(f"Feux de la période · {n}" + (f" · {a} / {j} tombés un jour d'alerte" if j else ""),
                     icon=":material/local_fire_department:"):
        if f.empty:
            st.caption("Aucun feu observé sur la période.")
            return
        t = pd.DataFrame({
            "Date": pd.to_datetime(f["date"]).dt.strftime("%d/%m/%Y"),
            "Commune": f["code_insee"].map(ch.noms()["nom"]).fillna(f["code_insee"]),
            "Surface (ha)": (f["surface_m2"] / 1e4).map(lambda x: "—" if x != x else ch.fmt(x, 2)),
            "Indice ce jour": f["indice"].map(lambda x: "—" if x != x else ch.fmt(x, 2)),
            "Alerte ce jour": f["statut"].map(STATUTS),
            "Cause": f["cause_groupe"].fillna("—")})
        st.dataframe(t, hide_index=True, height=min(38 + 35 * len(t), 360))
        st.caption("Alerte ce jour : indice de la commune le jour du feu ≥ au seuil choisi (même règle que la "
                   "page Évaluation). Hors indice : jour hors du 1er juin – 30 septembre.")


def historique(code: str, nom: str, dep: str) -> None:
    """Section de la fiche : feux de la commune sur toute la période BDIFF."""
    debut, fin = ch.meta()["feux"]
    f = ch.feux_commune(code)
    st.markdown(f"**Historique des feux** :gray[({nom}, BDIFF {debut:%Y}-{fin:%Y})]")
    if f.empty:
        st.caption(f"Aucun feu enregistré par la BDIFF dans cette commune de {debut:%Y} à {fin:%Y}.")
        return
    rang = ch.rang_feux(dep)
    total = int(ch.noms()["num_dep"].eq(dep).sum())
    # deux chiffres seulement : une date en « metric » était tronquée dans la colonne de la fiche
    c = st.columns(2)
    c[0].metric("Feux", ch.fmt(len(f), 0))
    sb = f["surface_m2"].sum() / 1e4
    c[1].metric("Surface brûlée", f"{ch.fmt(sb, 2 if sb < 1 else 1)} ha")
    d = f.iloc[0]
    st.markdown(f"Dernier feu : **{pd.Timestamp(d['date']):%d/%m/%Y}**, {ch.fmt(d['surface_m2'] / 1e4, 2)} ha, cause "
                f"{'non renseignée' if pd.isna(d['cause_groupe']) else d['cause_groupe']}.")
    if code in rang.index:
        r = int(rang[code])
        st.caption(f"{r}{'re' if r == 1 else 'e'} commune du département sur {total} pour le nombre de feux "
                   f"({debut:%Y}-{fin:%Y}).")
    t = f.head(5)
    st.dataframe(pd.DataFrame({"Date": pd.to_datetime(t["date"]).dt.strftime("%d/%m/%Y"),
                               "Surface (ha)": (t["surface_m2"] / 1e4).map(lambda x: ch.fmt(x, 2)),
                               "Cause": t["cause_groupe"].fillna("—")}), hide_index=True)
    if len(f) > 5:
        st.caption(f"Les 5 plus récents sur {len(f)}.")
