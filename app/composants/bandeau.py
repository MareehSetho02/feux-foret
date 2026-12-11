"""KPI de décision (D-APP-15, D-APP-16) : bandeau en haut des pages de carte.

Une zone est « en alerte » si son indice de risque du jour (analyses_kpi/indice, PR #16) est ≥ au
seuil choisi (par défaut le seuil fixé par analyses_seuil, 0,302 ; sinon une piste de seuils.csv). Déclencher le dispositif renforcé =
au moins une zone en alerte. Carreau DFCI : indice maximal des communes qu'il recoupe
(indice.carreau dans app/config.yaml). L'indice couvre 2006-2025 : sans IFM futur, la décision de
demain est « Indéterminée ». La Météo des forêts reste affichée comme référence, hors indice.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from composants import chargement as ch
from composants.filtres import Periode, Seuil, _en_saison


@dataclass
class Etat:
    zones: pd.DataFrame          # id, indice, commune_ref, nom_ref, en_alerte (+ rétro : jours_alerte, date_max)
    dispo: bool                  # indice disponible pour la date ou la période
    seuil: Seuil
    dep_max: dict | None         # indice maximal du département : valeur, code_insee, nom, date
    jours_declenches: int        # rétrospectif : jours où au moins une zone est en alerte
    jours_indice: int            # rétrospectif : jours de la période couverts par l'indice
    j1: int | None               # MDF (référence) : niveau du jour ; rétrospectif : niveau maximal
    j2: int | None
    feux: int | None             # rétrospectif : feux observés (BDIFF) dans le département
    communes: pd.DataFrame       # valeur de chaque commune : code_insee, indice (+ rétro : date_max, jours_alerte)

    @property
    def n_alerte(self) -> int:
        return int(self.zones["en_alerte"].sum())

    @property
    def declencher(self) -> bool | None:
        return self.n_alerte > 0 if self.dispo else None


def n_communes_alerte(dep: str, e: Etat) -> int:
    """Communes du département dont l'indice (du jour, ou maximal de la période) est ≥ au seuil."""
    c = e.communes
    if c.empty:
        return 0
    dep_c = c["code_insee"].map(ch.noms()["num_dep"]) == dep
    return int((dep_c & (c["indice"].fillna(-1) >= e.seuil.valeur)).sum())


def calculer(dep: str, maille: str, p: Periode, s: Seuil) -> Etat:
    regle = ch.config()["indice"]["carreau"]
    cz = ch.communes_zones(dep, maille)
    dispo = ch.indice_dispo(p.debut, p.fin) and _en_saison(p)
    jours_declenches = jours_indice = 0
    if not p.retro:
        v = ch.indice_jour(p.debut) if dispo else pd.DataFrame(columns=["date", "code_insee", "num_dep", "indice"])
        dispo = dispo and not v.empty
        par_c = v[["code_insee", "indice"]]
        z = ch.zones(dep, maille, par_c, regle)
        d = v[v["num_dep"] == dep]
        dep_max = None if d.empty else d.loc[d["indice"].idxmax()].to_dict()
    else:
        v = ch.indice_periode(p.debut, p.fin, tuple(sorted(set(cz["code_insee"])))) if dispo else \
            pd.DataFrame(columns=["date", "code_insee", "num_dep", "indice"])
        dispo = dispo and not v.empty
        # par commune : indice maximal de la période, son jour, jours en alerte
        par_c = (v.sort_values("indice", ascending=False).drop_duplicates("code_insee")
                 [["code_insee", "indice", "date"]].rename(columns={"date": "date_max"}))
        alertes = v[v["indice"] >= s.valeur]
        par_c["jours_alerte"] = par_c["code_insee"].map(alertes.groupby("code_insee").size()).fillna(0).astype(int)
        z = ch.zones(dep, maille, par_c, regle)
        if regle == "max":   # carreau : jours où au moins une commune qu'il recoupe est en alerte
            jz = alertes.merge(cz, on="code_insee").groupby("id")["date"].nunique()
            z["jours_alerte"] = z["id"].map(jz).fillna(0)
        z["jours_alerte"] = z["jours_alerte"].fillna(0).astype(int)
        # communes qui donnent leur valeur aux zones : toutes (« max ») ou celles de référence (« surface »)
        utiles = set(cz["code_insee"]) if regle == "max" else set(z["commune_ref"])
        jours_declenches = alertes.loc[alertes["code_insee"].isin(utiles), "date"].nunique()
        jours_indice = int(v["date"].nunique())
        d = v[v["num_dep"] == dep]
        dep_max = None if d.empty else d.loc[d["indice"].idxmax()].to_dict()
    z["en_alerte"] = z["indice"].fillna(-1) >= s.valeur
    if dep_max:
        dep_max["nom"] = ch.noms()["nom"].get(dep_max["code_insee"], dep_max["code_insee"])
    m = ch.mdf()
    m = m[(m["num_dep"] == dep) & (m["date"] >= p.debut) & (m["date"] <= p.fin)]
    nf = None
    if p.retro:
        f = ch.feux()
        nf = int(((f["num_dep"] == dep) & (f["date"] >= p.debut) & (f["date"] <= p.fin)).sum())
    return Etat(z, dispo, s, dep_max, int(jours_declenches), jours_indice,
                int(m["niveau_j1"].max()) if not m.empty else None,
                int(m["niveau_j2"].max()) if not m.empty else None, nf, par_c)


def afficher(dep: str, maille: str, p: Periode, e: Etat) -> None:
    cfg = ch.config()["indice"]
    fin = ch.meta()["indice"][1]
    with st.container(border=True):
        st.caption(f"{ch.DEPARTEMENTS[dep]} · {p.libelle} · {cfg['nom']}")
        # D-APP-31 : en tête, le « où » (communes à renforcer) ; la décision départementale OUI / NON,
        # vraie presque tous les jours de saison au seuil fixé, passe en troisième position
        nb, mx, dec, ref = st.columns([2, 3, 2, 3])
        n_com = n_communes_alerte(dep, e)
        total = int(ch.noms()["num_dep"].eq(dep).sum())
        nb.metric("Communes en alerte" if p.retro else "Communes à renforcer",
                  f"{n_com} / {total}" if e.dispo else "—",
                  help=f"Communes du département dont l'indice est ≥ {ch.fmt(e.seuil.valeur, 3)}"
                       + (" au moins un jour de la période." if p.retro else " ce jour-là. Liste à droite de la carte."))
        if e.dep_max:
            q = e.dep_max
            f = ch.fois_moyenne(q["indice"])
            mx.metric(f"Risque maximal · {q['nom']}", f"{f} la moyenne" if f else ch.fmt(q["indice"], 2),
                      help=f"Indice {ch.fmt(q['indice'], 2)} ({q['code_insee']})"
                           + (f", le {pd.Timestamp(q['date']):%d/%m/%Y}" if p.retro else "")
                           + ". Indice = probabilité de départ de feu × 100 ; « × N la moyenne » : rapporté à "
                             "l'indice moyen d'une commune-jour de 2006-2023.")
        else:
            mx.metric("Risque maximal", "—", help="Pas d'indice pour cette date.")
        if not p.retro:
            if e.declencher is None:
                dec.metric("Dispositif renforcé", "Indéterminé",
                           help=f"Indice disponible jusqu'au {fin:%d/%m/%Y} (1er juin – 30 septembre) : "
                                "sans IFM futur, pas d'indice pour cette date.")
            else:
                dec.metric("Dispositif renforcé", "OUI" if e.declencher else "NON",
                           help="OUI si au moins une commune (ou un carreau) a un indice du jour ≥ au seuil choisi.")
        else:
            dec.metric("Jours de déclenchement", f"{e.jours_declenches} / {e.jours_indice}",
                       help="Jours de la période où au moins une zone a un indice ≥ au seuil choisi "
                            "(sur les jours couverts par l'indice).")
        with ref:
            st.markdown("**Référence Météo-France** :gray[(Météo des forêts, n'entre pas dans l'indice)]")
            c = st.columns(2)
            c[0].metric("MDF J1" + (" (max.)" if p.retro else ""), "—" if e.j1 is None else str(e.j1),
                        help="Niveau Météo des forêts du département (1 à 4), publié la veille (J1).")
            c[1].metric("MDF J2" + (" (max.)" if p.retro else ""), "—" if e.j2 is None else str(e.j2),
                        help="Niveau annoncé l'avant-veille (J2).")
        if e.seuil.fixe:
            fx = ch.seuil_fixe()
            st.markdown(f"Seuil fixé : **{ch.fmt(e.seuil.valeur, 3)}** (le plus haut qui couvre au moins "
                        f"{ch.fmt(fx['parametre'] * 100, 0)} % des feux de 2006-2023 ; en 2024-2025 : "
                        f"{ch.fmt(fx['evaluation']['rappel'] * 100, 1)} % des feux couverts pour "
                        f"{ch.fmt(fx['evaluation']['charge'] * 100, 1)} % des communes-jours en alerte), "
                        f":orange[{cfg['seuil_fixe']['mention']}].")
        else:
            st.markdown(f"Seuil : **{ch.fmt(e.seuil.valeur, 2)}** (option {e.seuil.option.split(' ')[0]} % : "
                        f"{ch.fmt(e.seuil.part * 100, 0)} % des communes-jours d'apprentissage en alerte), "
                        f":orange[{cfg['mention_seuil']}].")
        details = [f":material/verified: {cfg['mention']}"]
        if maille == "carreau" and e.dispo:
            details.append(f"carte : {e.n_alerte} carreaux DFCI sur {len(e.zones)} en alerte"
                           + (" (indice maximal des communes recoupées)" if cfg["carreau"] == "max" else ""))
        if e.feux is not None:
            details.append(f"feux observés sur la période : {e.feux} (BDIFF, jusqu'à "
                           f"{ch.meta()['feux'][1]:%d/%m/%Y})")
        st.caption(" · ".join(details))
