"""Vue partagée des pages de carte : filtres (barre latérale), bandeau, carte, détail au clic."""
from __future__ import annotations

import streamlit as st

from composants import bandeau, carte, chargement as ch, filtres


def afficher(dep: str | None, cle: str) -> None:
    """dep None : choix du département dans la barre latérale (page Départements)."""
    ch.verifier_preparation()
    with st.sidebar:
        st.header("Filtres")
        p = filtres.periode()
        if dep is None:
            dep = filtres.departement()
        maille = filtres.maille()
        couches = filtres.couches()
    e = bandeau.calculer(dep, maille, p)
    bandeau.afficher(dep, maille, p, e)
    gauche, droite = st.columns([3, 2])
    with gauche:
        zone = carte.afficher(dep, maille, p, e, couches, cle=f"carte_{cle}_{dep}_{maille}")
    with droite:
        if zone:
            carte.detail(zone, maille, e)
        else:
            st.info("Cliquez une zone de la carte pour voir ses sous-indices et l'historique de ses feux.",
                    icon=":material/touch_app:")
        st.caption(ch.config()["source"] + ". Score structurel et règle provisoires, remplacés par l'indice "
                   "et le seuil validés en groupe.")
