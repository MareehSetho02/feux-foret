"""Indicateurs groupés par statut (app/config.yaml), avec rôle, chiffres clés, recommandation et figures."""
import streamlit as st

from composants import chargement as ch

st.set_page_config(page_title="Indicateurs", page_icon=":material/insights:", layout="wide")
ch.verifier_preparation()
cfg = ch.config()
st.title("Indicateurs")
st.caption(f"{cfg['source']}. Chaque statut est provisoire et se change dans `app/config.yaml`.")

groupes = cfg["groupes"]
par_statut = {g: [i for i in cfg["indicateurs"] if i["statut"] == g] for g in groupes}
inconnus = [i["id"] for i in cfg["indicateurs"] if i["statut"] not in groupes]
if inconnus:
    st.warning(f"Statut inconnu dans config.yaml pour : {', '.join(inconnus)}.", icon=":material/warning:")
choix = st.segmented_control("Groupe", list(groupes), default="retenu", key="groupe_indicateurs",
                             persist_state="session", required=True,
                             format_func=lambda g: f"{groupes[g]} ({len(par_statut[g])})")
figs = ch.figures()
for ind in par_statut[choix]:
    with st.container(border=True):
        st.subheader(ind["nom"])
        st.badge(cfg["mention_provisoire"], icon=":material/pending:", color="orange")
        st.markdown(f"**Rôle** : {ind['role']}")
        for a in ind["analyses"]:
            st.markdown(f"- Analyse `{a['analyse']}` · **chiffres clés** : {a['chiffres']}  \n"
                        f"  **Recommandation** : {a['recommandation']}")
        nums = [f["numero"] for f in ind["figures"]]
        st.caption("Figures de visualisation.pdf : " + ", ".join(
            f"{f['numero']}" + (" (variante)" if f.get("variante") else "") for f in ind["figures"]))
        montrer = st.toggle("Afficher les figures", key=f"figs_{ind['id']}")
        if montrer:
            cols = st.columns(3)
            for k, n in enumerate(nums):
                f = figs.get(n)
                if f is None:
                    cols[k % 3].warning(f"Figure {n} absente : relancer scripts.app.preparer.")
                    continue
                cols[k % 3].image(f["chemin"], caption=f"Figure {n} · {f['legende']} (p. {f['page']})",
                                  alt=f"Figure {n} : {f['legende']}")
