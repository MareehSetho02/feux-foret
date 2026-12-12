"""Départements : choix du département (33, 40, 47) et de la maille."""
import streamlit as st

from composants import vue_carte

st.set_page_config(page_title="Départements", page_icon=":material/map:", layout="wide")
st.title("Départements")
vue_carte.afficher(None, cle="departements")
