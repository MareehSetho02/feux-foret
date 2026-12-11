"""Vue partagée des pages de carte : filtres (barre latérale), bandeau, carte, détail au clic."""
from __future__ import annotations

import streamlit as st

from composants import bandeau, carte, chargement as ch, filtres, liste


def afficher(dep: str | None, cle: str) -> None:
    """dep None : choix du département dans la barre latérale (page Départements)."""
    ch.verifier_preparation()
    with st.sidebar:
        st.header("Filtres")
        p = filtres.periode()
        seuil = filtres.seuil()
        if dep is None:
            dep = filtres.departement()
        maille = filtres.maille()
        couches = filtres.couches()
    e = bandeau.calculer(dep, maille, p, seuil)
    bandeau.afficher(dep, maille, p, e)
    gauche, droite = st.columns([3, 2])
    with gauche:
        zone = carte.afficher(dep, maille, p, e, couches, cle=f"carte_{cle}_{dep}_{maille}")
    with droite:
        # D-APP-31 : la liste des communes à renforcer occupe la colonne ; la fiche d'une zone cliquée
        # la remplace, la liste restant accessible dans un dépliant
        if zone:
            with st.expander("Communes à renforcer"):
                liste.afficher(dep, p, e)
            carte.detail(zone, maille, e, p)
        else:
            liste.afficher(dep, p, e)
