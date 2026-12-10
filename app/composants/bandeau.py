"""Règle provisoire (D-APP-02) et bandeau de décision en haut des pages de carte.

Règle : une zone est « au-dessus du seuil » un jour donné si la MDF J1 de son département est
≥ regle.mdf_j1_min ET si sa classe structurelle provisoire est ≥ regle.classe_min (app/config.yaml).
Déclencher le dispositif renforcé = au moins une zone au-dessus du seuil.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from composants import chargement as ch
from composants.filtres import Periode


@dataclass
class Etat:
    zones: pd.DataFrame          # id, classe, score, commune_ref, nom_ref, au_dessus
    mdf_dispo: bool
    j1: int | None               # opérationnel : niveau du jour ; rétrospectif : niveau maximal
    j2: int | None
    jours_declenches: int        # rétrospectif : jours où MDF J1 ≥ seuil
    jours_mdf: int
    ifm_mediane: float | None
    ifm_part_seuil: float | None
    feux: int | None             # rétrospectif : feux observés (BDIFF) dans le département
    saison: int

    @property
    def n_au_dessus(self) -> int:
        return int(self.zones["au_dessus"].sum())

    @property
    def declencher(self) -> bool | None:
        return None if not self.mdf_dispo else self.n_au_dessus > 0


def calculer(dep: str, maille: str, p: Periode) -> Etat:
    cfg = ch.config()
    r = cfg["regle"]
    saison = ch.saison_de(p.fin)
    z = ch.zones(dep, maille, saison, r["carreau"]).copy()
    m = ch.mdf()
    m = m[(m["num_dep"] == dep) & (m["date"] >= p.debut) & (m["date"] <= p.fin)]
    mdf_dispo = not m.empty
    declenche = m[m["niveau_j1"] >= r["mdf_j1_min"]]
    z["au_dessus"] = (not declenche.empty) & (z["classe"] >= r["classe_min"])
    seuil = cfg["ifm_seuil"]
    if p.retro:
        ifm = ch.ifm_periode(p.debut, p.fin, dep)
        med = float(ifm["ifm"].median()) if not ifm.empty else None
        part = float((ifm["ifm"] >= seuil).mean()) if not ifm.empty else None
        f = ch.feux()
        nf = int(((f["num_dep"] == dep) & (f["date"] >= p.debut) & (f["date"] <= p.fin)).sum())
    else:
        ifm = ch.ifm_jour(p.debut)
        ifm = ifm[ifm["num_dep"] == dep]
        med = float(ifm["ifm"].median()) if not ifm.empty else None
        part = float((ifm["ifm"] >= seuil).mean()) if not ifm.empty else None
        nf = None
    return Etat(z, mdf_dispo,
                int(m["niveau_j1"].max()) if mdf_dispo else None,
                int(m["niveau_j2"].max()) if mdf_dispo else None,
                len(declenche), len(m), med, part, nf, saison)


def _f(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def afficher(dep: str, maille: str, p: Periode, e: Etat) -> None:
    cfg = ch.config()
    r = cfg["regle"]
    with st.container(border=True):
        st.caption(f"{ch.DEPARTEMENTS[dep]} · {p.libelle} · règle provisoire « {r['libelle']} » · "
                   f"{cfg['mention_provisoire']}")
        cols = st.columns(5)
        if not p.retro:
            if e.declencher is None:
                cols[0].metric("Déclencher le dispositif renforcé", "Indéterminé",
                               help="Pas de Météo des forêts ce jour : la règle ne s'applique pas.")
            else:
                cols[0].metric("Déclencher le dispositif renforcé", "OUI" if e.declencher else "NON",
                               help="Règle provisoire : au moins une zone au-dessus du seuil.")
        else:
            cols[0].metric("Jours où l'on aurait déclenché", f"{e.jours_declenches} / {e.jours_mdf}",
                           help="Jours de la période où MDF J1 ≥ "
                                f"{r['mdf_j1_min']} (sur les jours avec MDF publiée).")
        lib = ch.MAILLES[maille].lower()
        cols[1].metric("Zones au-dessus du seuil", f"{e.n_au_dessus} / {len(e.zones)}",
                       help=f"{lib} de classe ≥ {r['classe_min']}, les jours où MDF J1 ≥ {r['mdf_j1_min']}.")
        cols[2].metric("MDF J1" + (" (max.)" if p.retro else ""), "—" if e.j1 is None else str(e.j1),
                       help="Niveau Météo des forêts du département, publié la veille (J1).")
        cols[3].metric("MDF J2" + (" (max.)" if p.retro else ""), "—" if e.j2 is None else str(e.j2),
                       help="Niveau prévu à deux jours : pré-alerte.")
        if e.ifm_mediane is None:
            cols[4].metric("IFM (médiane)", "—", help="Pas d'IFM à cette date (juin à septembre).")
        else:
            cols[4].metric("IFM (médiane)", _f(e.ifm_mediane),
                           help=f"Médiane des communes du département ; part ≥ {_f(cfg['ifm_seuil'], 2)} "
                                "(pré-alerte provisoire).")
        details = [f"Score structurel : saison {e.saison}"]
        if e.ifm_part_seuil is not None:
            details.append(f"IFM ≥ {_f(cfg['ifm_seuil'], 2)} : {_f(100 * e.ifm_part_seuil)} % des "
                           + ("communes" if not p.retro else "jours (médiane départementale)"))
        if e.feux is not None:
            details.append(f"feux observés sur la période : {e.feux} (BDIFF, jusqu'à "
                           f"{ch.meta()['feux'][1]:%d/%m/%Y})")
        st.caption(" · ".join(details))
