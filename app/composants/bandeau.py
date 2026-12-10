"""Règle provisoire (D-APP-02) et bandeau de décision en haut des pages de carte.

Règle : une zone est « au-dessus du seuil » un jour donné si la MDF J1 de son département est
≥ regle.mdf_j1_min ET si sa classe structurelle provisoire est ≥ regle.classe_min (app/config.yaml).
Déclencher le dispositif renforcé = au moins une zone au-dessus du seuil.

Arbre des KPI du 10/12/2026 : la MDF n'entre plus dans l'indice, c'est une référence de validation ;
le bandeau l'affiche comme « Référence officielle Météo-France ». La règle provisoire l'utilise encore,
en attendant l'indice validé (incohérence signalée, D-APP-13).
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
    if p.retro:
        ifm = ch.ifm_periode(p.debut, p.fin, dep)
        med = float(ifm["ifm"].median()) if not ifm.empty else None
        f = ch.feux()
        nf = int(((f["num_dep"] == dep) & (f["date"] >= p.debut) & (f["date"] <= p.fin)).sum())
    else:
        ifm = ch.ifm_jour(p.debut)
        ifm = ifm[ifm["num_dep"] == dep]
        med = float(ifm["ifm"].median()) if not ifm.empty else None
        nf = None
    return Etat(z, mdf_dispo,
                int(m["niveau_j1"].max()) if mdf_dispo else None,
                int(m["niveau_j2"].max()) if mdf_dispo else None,
                len(declenche), len(m), med, nf, saison)


def _f(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def afficher(dep: str, maille: str, p: Periode, e: Etat) -> None:
    cfg = ch.config()
    r = cfg["regle"]
    with st.container(border=True):
        st.caption(f"{ch.DEPARTEMENTS[dep]} · {p.libelle} · {cfg['mention_provisoire']}")
        regle, ref, meteo = st.columns([5, 4, 2])
        with regle:
            c = st.columns([3, 2])
            if not p.retro:
                if e.declencher is None:
                    c[0].metric("Déclencher le dispositif renforcé", "Indéterminé",
                                help="Pas de Météo des forêts ce jour : la règle provisoire ne s'applique pas.")
                else:
                    c[0].metric("Déclencher le dispositif renforcé", "OUI" if e.declencher else "NON",
                                help="Règle provisoire : au moins une zone au-dessus du seuil.")
            else:
                c[0].metric("Jours où l'on aurait déclenché", f"{e.jours_declenches} / {e.jours_mdf}",
                            help="Jours de la période où MDF J1 ≥ "
                                 f"{r['mdf_j1_min']} (sur les jours avec MDF publiée).")
            lib = ch.MAILLES[maille].lower()
            c[1].metric("Zones au-dessus du seuil", f"{e.n_au_dessus} / {len(e.zones)}",
                        help=f"{lib} de classe ≥ {r['classe_min']}, les jours où MDF J1 ≥ {r['mdf_j1_min']}.")
        with ref:
            st.markdown("**Référence officielle Météo-France** :gray[(Météo des forêts, hors calcul de l'indice)]")
            c = st.columns(2)
            c[0].metric("MDF J1" + (" (max.)" if p.retro else ""), "—" if e.j1 is None else str(e.j1),
                        help="Niveau Météo des forêts du département (1 à 4), publié la veille (J1).")
            c[1].metric("MDF J2" + (" (max.)" if p.retro else ""), "—" if e.j2 is None else str(e.j2),
                        help="Niveau annoncé l'avant-veille (J2).")
        with meteo:
            lib_ifm = "Danger météo du jour (IFM)" if not p.retro else "Danger météo (IFM, période)"
            if e.ifm_mediane is None:
                st.metric(lib_ifm, "—", help="Pas d'IFM à cette date (juin à septembre).")
            else:
                st.metric(lib_ifm, _f(e.ifm_mediane),
                          help="Sous-KPI d'entrée de l'indice. Médiane des communes du département"
                               + (" sur la période." if p.retro else "."))
        st.markdown(f":orange[:material/warning:] {cfg['mention_regle']}.")
        details = [f"Score structurel : saison {e.saison}"]
        if e.feux is not None:
            details.append(f"feux observés sur la période : {e.feux} (BDIFF, jusqu'à "
                           f"{ch.meta()['feux'][1]:%d/%m/%Y})")
        st.caption(" · ".join(details))
