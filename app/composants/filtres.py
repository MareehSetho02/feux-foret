"""Filtres partagés : mode de date (opérationnel / rétrospectif), seuil de l'indice, département,
maille, couches.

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


@dataclass
class Seuil:
    option: str          # seuil_fixe.option ou colonne « option » de seuils.csv
    valeur: float        # valeur de l'indice (0-100)
    part: float          # part des communes-jours d'apprentissage en alerte
    fixe: bool = False   # seuil fixé (analyses_seuil, D-SEUIL-12)


def _dernier_jour_indice() -> None:
    st.session_state["date_jour"] = ch.meta()["indice"][1]


def jour_defaut() -> dt.date:
    """Jour affiché à l'ouverture en mode opérationnel (vue_defaut.jour de app/config.yaml, D-APP-26) :
    une date JJ/MM/AAAA, « dernier » (dernier jour couvert par l'indice) ou « demain »."""
    v = str(ch.config().get("vue_defaut", {}).get("jour", "demain")).strip()
    if v == "dernier":
        return ch.meta()["indice"][1]
    if v == "demain":
        return dt.date.today() + dt.timedelta(days=1)
    return dt.datetime.strptime(v, "%d/%m/%Y").date()


def periode() -> Periode:
    """Interrupteur opérationnel / rétrospectif et choix de la date ou de la période."""
    m = ch.meta()
    retro = st.toggle("Mode rétrospectif (une période)", key="mode_retro", persist_state="session",
                      help="Désactivé : mode opérationnel, un jour (jour d'ouverture : vue_defaut.jour de app/config.yaml).")
    if not retro:
        demain = dt.date.today() + dt.timedelta(days=1)
        d = st.date_input("Jour", value=jour_defaut(), min_value=m["ifm"][0], max_value=max(demain, m["mdf"][1]),
                          key="date_jour", persist_state="session", format="DD/MM/YYYY")
        st.button("Dernier jour disponible", on_click=_dernier_jour_indice, icon=":material/history:",
                  width="stretch", help="Dernier jour couvert par l'indice de risque.")
        p = Periode(False, d, d)
    else:
        a = m["indice"][1].year
        valeur = (dt.date(a, 6, 1), m["indice"][1])
        r = st.date_input("Période", value=valeur, min_value=m["indice"][0], max_value=m["indice"][1],
                          key="date_periode", persist_state="session", format="DD/MM/YYYY")
        debut, fin = (r[0], r[1]) if isinstance(r, tuple) and len(r) == 2 else (r[0], r[0]) \
            if isinstance(r, tuple) else (r, r)
        p = Periode(True, debut, fin)
    disponibilite(p)
    return p


def disponibilite(p: Periode) -> None:
    """Indique ce qui existe pour la date ou la période ; l'indice manquant rend la décision indéterminée."""
    m = ch.meta()
    st.caption(f"Indice : {m['indice'][0]:%d/%m/%Y} → {m['indice'][1]:%d/%m/%Y} (1er juin – 30 septembre) · "
               f"MDF (référence) : {m['mdf'][0]:%d/%m/%Y} → {m['mdf'][1]:%d/%m/%Y}")
    if p.debut > m["indice"][1]:
        st.warning(f"Indéterminé : indice disponible jusqu'au {m['indice'][1]:%d/%m/%Y}.", icon=":material/block:")
    elif not ch.indice_dispo(p.debut, p.fin) or not _en_saison(p):
        st.warning("Pas d'indice à cette date : il est calculé du 1er juin au 30 septembre, de "
                   f"{m['indice'][0]:%Y} à {m['indice'][1]:%Y}.", icon=":material/block:")


def _en_saison(p: Periode) -> bool:
    if p.retro:
        return True
    return 6 <= p.debut.month <= 9


def seuil() -> Seuil:
    """Seuil de déclenchement : le seuil fixé (analyses_seuil, par défaut) ou une des pistes de
    seuils.csv (défaut : app/config.yaml)."""
    s = ch.seuils().set_index("option")
    cfg = ch.config()["indice"]
    if "seuil_fixe" not in ch.indice_cfg():
        st.error("Données préparées avant l'ajout du seuil fixé : relancez `python -m scripts.app.preparer`, "
                 "puis rechargez la page.", title="Données de l'application à mettre à jour")
        st.stop()
    sf, fixe = cfg["seuil_fixe"], ch.seuil_fixe()
    options = [sf["option"], *s.index]
    defaut = cfg["seuil_defaut"] if cfg["seuil_defaut"] in options else options[0]
    if st.session_state.get("seuil") not in (None, *options):   # valeur gardée d'une version antérieure
        del st.session_state["seuil"]

    def libelle(o: str) -> str:
        if o == sf["option"]:
            return f"Fixé · {ch.fmt(fixe['seuil'], 3)}"
        return f"{o.split(' ')[0]} % · {ch.fmt(s.loc[o, 'seuil_indice'], 2)}"

    o = st.segmented_control("Seuil de déclenchement", options, default=defaut, key="seuil",
                             persist_state="session", required=True, format_func=libelle,
                             help="« Fixé » : seuil retenu par le calcul du seuil (analyses_seuil), le plus haut "
                                  f"qui couvre au moins {ch.fmt(fixe['parametre'] * 100, 0)} % des feux de "
                                  "2006-2023. Les autres options sont les pistes de l'indice (seuils.csv) : part "
                                  "des communes-jours d'apprentissage mises en alerte, et valeur de l'indice.")
    if o == sf["option"]:
        st.caption(f":orange[:material/gavel:] {sf['mention'][0].upper() + sf['mention'][1:]}.")
        return Seuil(o, float(fixe["seuil"]), float(fixe["calibration"]["charge"]), fixe=True)
    st.caption(f":orange[:material/gavel:] {cfg['mention_seuil'][0].upper() + cfg['mention_seuil'][1:]}.")
    return Seuil(o, float(s.loc[o, "seuil_indice"]), float(s.loc[o, "part_apprentissage"]))


def departement() -> str:
    return st.segmented_control("Département", list(ch.DEPARTEMENTS), default="33", key="departement",
                                persist_state="session", format_func=lambda d: f"{d} · {ch.DEPARTEMENTS[d]}",
                                required=True)


def maille(cle: str = "maille") -> str:
    defaut = ch.config().get("vue_defaut", {}).get("maille", "carreau")
    return st.segmented_control("Maille", list(ch.MAILLES), default=defaut if defaut in ch.MAILLES else "carreau",
                                key=cle,
                                persist_state="session", format_func=ch.MAILLES.get, required=True)


def feux_observes(p: Periode) -> bool:
    """Mode rétrospectif : afficher les feux observés de la période sur la carte (D-APP-37)."""
    if not p.retro:
        return False
    return st.toggle("Feux observés (BDIFF)", value=True, key="feux_observes", persist_state="session",
                     help="Rejoue la période : communes où un feu a été observé, et si ce jour-là la commune "
                          "était en alerte au seuil choisi.")


def couches() -> list[str]:
    return st.pills("Couches", list(COUCHES), selection_mode="multi", default=[], key="couches",
                    persist_state="session", format_func=COUCHES.get)
