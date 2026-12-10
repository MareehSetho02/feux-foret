"""Accueil : la Gironde, en carreaux DFCI (par défaut) ou en communes.

    streamlit run app/Accueil.py
"""
import streamlit as st

from composants import vue_carte

st.set_page_config(page_title="Risque feux de forêt · Gironde", page_icon=":material/local_fire_department:",
                   layout="wide")
st.title("Risque de feux de forêt · Gironde")
st.caption("Tableau de bord provisoire : indicateurs, score et règle suivent le rapport de décision du "
           "10/12/2026, non encore validé en groupe.")
vue_carte.afficher("33", cle="accueil")
