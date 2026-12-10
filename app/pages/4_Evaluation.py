"""Évaluation : protocole de validation de l'arbre des KPI ; référence MDF J1 ≥ 2 (commune × jour) déjà
calculée ; IFM seul, indice validé et grain département × jour à calculer."""
import streamlit as st

from composants import chargement as ch

st.set_page_config(page_title="Évaluation", page_icon=":material/fact_check:", layout="wide")
ch.verifier_preparation()
cfg = ch.config()
ev_cfg = cfg["evaluation"]
st.title("Évaluation")
st.caption(f"Protocole de validation recopié de `{cfg['arbre']}` (arbre des KPI du 10/12/2026).")
with st.container(border=True):
    st.markdown(ev_cfg["protocole"])
    st.markdown(ev_cfg["criteres"])

ev = ch.evaluation_reference()
ref = ev[ev["Règle"] == "MDF J1 ≥ 2"]
st.subheader("Référence Météo des forêts : MDF J1 ≥ 2 · commune × jour")
st.caption("Source : docs/resultats/indicateurs.md § 4 (saisons 2024 et 2025, grain commune × jour).")
for _, r in ref.iterrows():
    with st.container(border=True):
        st.markdown(f"**{r['Dép.']} · {ch.DEPARTEMENTS.get(str(r['Dép.']), '')}** · {r['Feux']} feux")
        c = st.columns(3)
        c[0].metric("Rappel (feux détectés)", f"{r['Rappel %']:.1f} %".replace(".", ","),
                    help="Part des feux tombés un jour déclenché.")
        c[1].metric("Charge", f"{r['Charge %']:.1f} %".replace(".", ","),
                    help="Part des communes-jours déclenchés : c'est la « part d'alertes » à égaliser "
                         "entre l'indice et les références.")
        c[2].metric("Fausses alertes", f"{r['Fausses alertes %']:.2f} %".replace(".", ","),
                    help="Part des déclenchements sans feu ; au-dessus de 99 % pour toute règle, car "
                         "l'événement est rare.")

st.subheader("À calculer")
cols = st.columns(len(ev_cfg["a_calculer"]) + 1)
for col, nom in zip(cols, ev_cfg["a_calculer"]):
    with col.container(border=True):
        st.markdown(f"**{nom}**")
        st.badge("À calculer", icon=":material/schedule:", color="gray")
        st.caption("Mêmes jours (2024-2025), même part d'alertes que la référence ; feux détectés et "
                   "fausses alertes.")
with cols[-1].container(border=True):
    st.markdown("**Référence MDF J1 ≥ 2 · département × jour**")
    st.badge("À calculer", icon=":material/schedule:", color="gray")
    st.caption("Même règle, au grain de publication de la Météo des forêts.")

with st.expander("Toutes les règles évaluées dans indicateurs.md § 4"):
    st.caption("Attention : la « classe » de ce tableau est celle de l'indicateur de causalité "
               "(indicateurs.md § 3), pas le score structurel provisoire du tableau de bord.")
    st.dataframe(ev, hide_index=True)
