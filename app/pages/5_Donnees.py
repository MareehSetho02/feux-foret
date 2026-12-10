"""Sources, fraîcheur (registre config/sources.yaml et meta_chargement) et limites connues."""
import datetime as dt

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
src["age_jours"] = src["derniere_donnee"].map(lambda d: (auj - d.date()).days if d is not None and d == d else None)
src["a_jour"] = src.apply(lambda r: None if r["age_jours"] is None or r["seuil_actualite"] != r["seuil_actualite"]
                          else r["age_jours"] <= r["seuil_actualite"], axis=1)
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
