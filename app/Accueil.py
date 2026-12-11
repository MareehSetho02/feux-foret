"""Accueil : la Gironde, en carreaux DFCI (par défaut) ou en communes.

    streamlit run app/Accueil.py
"""
import streamlit as st

from composants import chargement as ch, vue_carte

st.set_page_config(page_title="Risque feux de forêt · Gironde", page_icon=":material/local_fire_department:",
                   layout="wide")
st.title("Risque de feux de forêt · Gironde")
st.caption("Où renforcer le dispositif aujourd'hui : indice de risque de départ de feu par commune et seuil de "
           "déclenchement fixé. " + ch.config()["indice"]["mention"] + ".")
vue_carte.afficher("33", cle="accueil")
