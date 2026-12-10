"""Accueil : la Gironde, en carreaux DFCI (par défaut) ou en communes.

    streamlit run app/Accueil.py
"""
import streamlit as st

from composants import vue_carte

st.set_page_config(page_title="Risque feux de forêt · Gironde", page_icon=":material/local_fire_department:",
                   layout="wide")
st.title("Risque de feux de forêt · Gironde")
st.caption("Tableau de bord provisoire : indicateurs selon l'arbre des KPI du 10/12/2026 "
           "(docs/cadrage/arbre_kpi.md) ; score et règle provisoires, en attente de l'indice validé en groupe.")
vue_carte.afficher("33", cle="accueil")
