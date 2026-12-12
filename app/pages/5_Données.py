"""Sources, fraîcheur (registre config/sources.yaml et meta_chargement) et limites connues."""
import datetime as dt

import pandas as pd
import streamlit as st

from composants import chargement as ch

st.set_page_config(page_title="Données", page_icon=":material/database:", layout="wide")
ch.verifier_preparation()
st.title("Données")
m = ch.meta()
st.caption(f"Données préparées le {m['prepare_le'][:16].replace('T', ' à ')} (commit {m['commit']}, "
           f"branche {m['branche']}) par `python -m scripts.app.preparer`, en lecture seule de l'entrepôt.")

src = ch.sources()
src = src[src["statut"] == "intégrée"].copy()
auj = dt.date.today()
# valeurs manquantes typées (NaT, <NA>) : affichées vides au lieu de « None » (D-APP-28)
src["derniere_donnee"] = pd.to_datetime(src["derniere_donnee"], errors="coerce")
src["age_jours"] = pd.array([None if pd.isna(d) else (auj - d.date()).days for d in src["derniere_donnee"]],
                            dtype="Int64")
src["seuil_actualite"] = pd.array(src["seuil_actualite"].round(), dtype="Int64")
src["a_jour"] = pd.array([None if pd.isna(a) or pd.isna(s) else bool(a <= s)
                          for a, s in zip(src["age_jours"], src["seuil_actualite"])], dtype="boolean")
st.subheader("Sources intégrées et fraîcheur")
st.caption("« Dernière donnée » : date la plus récente couverte par la source. « Dernier passage » : dernier "
           "passage du pipeline (reconstruction), pas un nouveau téléchargement. Seuil : hypothèse du registre.")
st.dataframe(src[["code", "a_jour", "derniere_donnee", "age_jours", "seuil_actualite", "periodicite",
                  "libelle", "producteur", "dernier_chargement", "licence"]], hide_index=True,
             column_config={"code": "Source", "libelle": "Libellé", "producteur": "Producteur",
                            "periodicite": "Périodicité",
                            "derniere_donnee": st.column_config.DateColumn("Dernière donnée", format="DD/MM/YYYY"),
                            "age_jours": "Âge (jours)", "seuil_actualite": "Seuil (jours)",
                            "a_jour": st.column_config.CheckboxColumn("À jour"),
                            "dernier_chargement": st.column_config.DatetimeColumn("Dernier passage",
                                                                                  format="DD/MM/YYYY HH:mm"),
                            "licence": "Licence"})
st.subheader("Limites connues")
for l in ch.config()["limites"]:
    st.markdown(f"- {l}")
st.markdown(f"**Limites de l'indice** :gray[(recopiées de `{ch.config()['indice']['fiche']}`)]")
for l in ch.config()["limites_indice"]:
    st.markdown(f"- {l}")
with st.expander("Sources non intégrées (registre)"):
    autres = ch.sources()
    st.dataframe(autres[autres["statut"] != "intégrée"][["code", "libelle", "statut", "motif"]], hide_index=True)
