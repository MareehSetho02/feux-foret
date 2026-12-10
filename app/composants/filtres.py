"""Filtres partagés : mode de date (opérationnel / rétrospectif), département, maille, couches.

Les valeurs sont gardées d'une page à l'autre (persist_state="session").
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import streamlit as st

from composants import chargement as ch

COUCHES = {"effis": "Surfaces brûlées (EFFIS)", "old": "Zonage OLD", "foret": "Forêt"}


@dataclass
class Periode:
    retro: bool
    debut: dt.date
    fin: dt.date

    @property
    def libelle(self) -> str:
        if not self.retro:
            return f"le {self.debut:%d/%m/%Y}"
        return f"du {self.debut:%d/%m/%Y} au {self.fin:%d/%m/%Y}"


def _dernier_jour_mdf() -> None:
    st.session_state["date_jour"] = ch.meta()["mdf"][1]


def periode() -> Periode:
    """Interrupteur opérationnel / rétrospectif et choix de la date ou de la période."""
    m = ch.meta()
    retro = st.toggle("Mode rétrospectif (une période)", key="mode_retro", persist_state="session",
                      help="Désactivé : mode opérationnel, un jour (demain par défaut).")
    if not retro:
        demain = dt.date.today() + dt.timedelta(days=1)
        d = st.date_input("Jour", value=demain, min_value=m["ifm"][0], max_value=max(demain, m["mdf"][1]),
                          key="date_jour", persist_state="session", format="DD/MM/YYYY")
        st.button("Dernier jour avec MDF", on_click=_dernier_jour_mdf, icon=":material/history:",
                  width="stretch")
        p = Periode(False, d, d)
    else:
        a = m["feux"][1].year
        valeur = (dt.date(a, 6, 1), dt.date(a, 9, 30))
        r = st.date_input("Période", value=valeur, min_value=m["ifm"][0], max_value=m["mdf"][1],
                          key="date_periode", persist_state="session", format="DD/MM/YYYY")
        debut, fin = (r[0], r[1]) if isinstance(r, tuple) and len(r) == 2 else (r[0], r[0]) \
            if isinstance(r, tuple) else (r, r)
        p = Periode(True, debut, fin)
    disponibilite(p)
    return p


def disponibilite(p: Periode) -> None:
    """Indique ce qui existe pour la date ou la période ; ce qui manque est désactivé ailleurs."""
    m = ch.meta()
    st.caption(f"MDF : {m['mdf'][0]:%d/%m/%Y} → {m['mdf'][1]:%d/%m/%Y} (campagnes de publication) · "
               f"IFM : {m['ifm'][0]:%d/%m/%Y} → {m['ifm'][1]:%d/%m/%Y} (juin à septembre)")
    if p.fin < m["mdf"][0] or p.debut > m["mdf"][1]:
        st.warning("Pas de Météo des forêts à cette date : la règle de déclenchement est désactivée.",
                   icon=":material/block:")
    if p.fin < m["ifm"][0] or p.debut > m["ifm"][1] or not _en_saison(p):
        st.warning("Pas d'IFM à cette date (calculé de juin à septembre).", icon=":material/block:")


def _en_saison(p: Periode) -> bool:
    if p.retro:
        return True
    return 6 <= p.debut.month <= 9


def departement() -> str:
    return st.segmented_control("Département", list(ch.DEPARTEMENTS), default="33", key="departement",
                                persist_state="session", format_func=lambda d: f"{d} · {ch.DEPARTEMENTS[d]}",
                                required=True)


def maille(cle: str = "maille") -> str:
    return st.segmented_control("Maille", list(ch.MAILLES), default="carreau", key=cle,
                                persist_state="session", format_func=ch.MAILLES.get, required=True)


def couches() -> list[str]:
    return st.pills("Couches", list(COUCHES), selection_mode="multi", default=[], key="couches",
                    persist_state="session", format_func=COUCHES.get)
