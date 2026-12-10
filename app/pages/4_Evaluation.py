"""Évaluation avant / après : référence MDF J1 ≥ 2 (commune × jour) ; département × jour à calculer."""
import streamlit as st

from composants import chargement as ch

st.set_page_config(page_title="Évaluation", page_icon=":material/fact_check:", layout="wide")
ch.verifier_preparation()
st.title("Évaluation avant / après")
st.caption("Référence à battre par l'indice validé : la règle officielle MDF J1 ≥ 2. Source : "
           "docs/resultats/indicateurs.md § 4 (saisons 2024 et 2025, grain commune × jour).")

ev = ch.evaluation_reference()
ref = ev[ev["Règle"] == "MDF J1 ≥ 2"]
st.subheader("Référence MDF J1 ≥ 2 · commune × jour")
for _, r in ref.iterrows():
    with st.container(border=True):
        st.markdown(f"**{r['Dép.']} · {ch.DEPARTEMENTS.get(str(r['Dép.']), '')}** · {r['Feux']} feux")
        c = st.columns(3)
        c[0].metric("Rappel", f"{r['Rappel %']:.1f} %".replace(".", ","),
                    help="Part des feux tombés un jour déclenché.")
        c[1].metric("Charge", f"{r['Charge %']:.1f} %".replace(".", ","),
                    help="Part des communes-jours déclenchés (proportionnelle au coût).")
        c[2].metric("Fausses alertes", f"{r['Fausses alertes %']:.2f} %".replace(".", ","),
                    help="Part des déclenchements sans feu ; au-dessus de 99 % pour toute règle, car "
                         "l'événement est rare : rappel et charge sont plus parlants.")

st.subheader("Référence MDF J1 ≥ 2 · département × jour")
st.info("À calculer avec la même règle (étape prévue dans les recommandations d'ensemble du rapport de "
        "décision).", icon=":material/schedule:")

with st.expander("Toutes les règles évaluées dans indicateurs.md § 4"):
    st.caption("Attention : la « classe » de ce tableau est celle de l'indicateur de causalité "
               "(indicateurs.md § 3), pas le score structurel provisoire du tableau de bord.")
    st.dataframe(ev, hide_index=True)
