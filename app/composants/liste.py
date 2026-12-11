"""Communes à renforcer (D-APP-31) : la réponse au « où » du SDIS, à côté de la carte.

Mode opérationnel : communes du département dont l'indice du jour est ≥ au seuil choisi, de la plus
risquée à la moins risquée. Mode rétrospectif : communes en alerte au moins un jour de la période,
triées par nombre de jours en alerte. Pour chaque commune : indice lu « × N la moyenne », IFM du jour,
et le sous-KPI où elle est la mieux classée parmi les communes du modèle (facteur le plus marquant).
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from composants import chargement as ch
from composants.bandeau import Etat
from composants.filtres import Periode


def communes_alerte(dep: str, p: Periode, e: Etat) -> pd.DataFrame:
    """Communes du département en alerte, triées (opérationnel : indice ; rétrospectif : jours en alerte)."""
    c = e.communes.copy()
    c["num_dep"] = c["code_insee"].map(ch.noms()["num_dep"])
    c = c[(c["num_dep"] == dep) & (c["indice"].fillna(-1) >= e.seuil.valeur)]
    c["nom"] = c["code_insee"].map(ch.noms()["nom"])
    tri = ["jours_alerte", "indice"] if p.retro else ["indice"]
    return c.sort_values(tri, ascending=False).reset_index(drop=True)


def _facteur(code: str, sk: pd.DataFrame, libelles: dict[str, str]) -> str:
    """Sous-KPI où la commune a le meilleur rang (1 = valeur la plus forte), « Voies en forêt (15e / 1 180) »."""
    if code not in sk.index:
        return "—"
    r = sk.loc[code]
    col = min(libelles, key=lambda c: r[f"rang_{c}"])
    return f"{libelles[col]} · {int(r[f'rang_{col}'])}e"


def afficher(dep: str, p: Periode, e: Etat) -> None:
    cfg = ch.config()["indice"]
    t = communes_alerte(dep, p, e)
    total = int(ch.noms()["num_dep"].eq(dep).sum())
    titre = "Communes en alerte sur la période" if p.retro else "Communes à renforcer"
    st.markdown(f"#### {titre} · {len(t)} / {total}")
    if not e.dispo:
        st.caption("Pas d'indice pour cette date.")
        return
    if t.empty:
        st.success("Aucune commune au-dessus du seuil.", icon=":material/check_circle:")
        return
    orr = ch.odds_ratios()
    libelles = {v["colonne"]: v.get("court", orr.loc[var, "libelle"].split(" (")[0]) for var, v in cfg["sous_kpi"].items()}
    sk = ch.sous_kpi_saison((p.fin if p.retro else p.debut).year)
    t["facteur"] = [_facteur(c, sk, libelles) for c in t["code_insee"]]
    # indice et « × N la moyenne » dans une seule colonne (place pour le facteur marquant, D-APP-36)
    t["indice"] = t["indice"].map(lambda x: ch.fmt(x, 2) + (f" ({ch.fois_moyenne(x)})" if ch.fois_moyenne(x) else ""))
    cols = {"nom": "Commune", "indice": "Indice max. (× moy.)" if p.retro else "Indice (× moy.)"}
    if p.retro:
        cols["jours_alerte"] = "Jours en alerte"
        if e.feux is not None:   # feux observés de la période dans la commune (D-APP-37)
            t["feux"] = t["code_insee"].map(e.feux.groupby("code_insee").size()).fillna(0).astype(int)
            cols["feux"] = "Feux"
    else:
        ifm = ch.ifm_jour(p.debut).set_index("code_insee")["ifm"]
        t["ifm"] = t["code_insee"].map(ifm).map(lambda x: "—" if x != x else ch.fmt(x, 1))
        cols["ifm"] = "IFM du jour"
    cols["facteur"] = "Facteur marquant"
    st.dataframe(t[list(cols)].rename(columns=cols), hide_index=True, height=min(38 + 35 * len(t), 420),
                 column_config={"Commune": st.column_config.TextColumn(width="medium"),
                                cols["indice"]: st.column_config.TextColumn(
                                    help="Entre parenthèses : indice rapporté à l'indice moyen d'une commune-jour "
                                         "de 2006-2023."),
                                "Facteur marquant": st.column_config.TextColumn(width="medium")})
    st.caption(f"Facteur marquant : sous-KPI où la commune est la mieux classée parmi les "
               f"{ch.fmt(len(sk), 0)} communes du modèle (1re = valeur la plus forte). Cliquez une zone de la carte "
               "pour sa fiche complète.")
