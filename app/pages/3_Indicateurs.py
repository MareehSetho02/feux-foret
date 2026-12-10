"""Indicateurs selon l'arbre des KPI (docs/cadrage/arbre_kpi.md) et les analyses de dev : en tête,
l'indice de risque (KPI de pilotage, analyses_kpi/indice), puis les éléments groupés par branche de
l'arbre (champ « groupe » de app/config.yaml)."""
import re

import pandas as pd
import streamlit as st

from composants import chargement as ch

st.set_page_config(page_title="Indicateurs", page_icon=":material/insights:", layout="wide")
ch.verifier_preparation()
cfg = ch.config()
st.title("Indicateurs")
st.caption(f"Source : {cfg['source']}. Textes recopiés mot pour mot ; le groupe de chaque élément se change "
           "dans `app/config.yaml`.")

# KPI de pilotage : indice de risque (sorties de analyses_kpi/indice, lues par scripts.app.preparer)
ic, ij = cfg["indice"], ch.indice_cfg()
with st.container(border=True):
    st.subheader(ic["nom"])
    st.badge(ic["mention"], icon=":material/verified:", color="blue")
    st.markdown("\n".join(f"- **{t['titre']}** : {t['texte']}" for t in ic["textes"]))
    st.caption("Sources : " + " · ".join(sorted({f"`{t['source']}`" for t in ic["textes"]})))
    gauche, droite = st.columns(2)
    with gauche:
        st.markdown("**Variables du modèle**")
        variables = [[re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", c).replace("`", "") for c in l] for l in ij["variables"]]
        st.table(pd.DataFrame(variables, columns=["Variable", "Source", "Transformation"]).set_index("Variable"))
        st.caption(f"Source : `{ic['readme']}` (§ Modèle).")
    with droite:
        st.markdown("**Odds ratios (apprentissage 2006-2023)**")
        orr = ch.odds_ratios().reset_index()
        st.dataframe(orr[["libelle", "unite", "odds_ratio", "ic95_bas", "ic95_haut"]], hide_index=True,
                     column_config={"libelle": st.column_config.TextColumn("Variable", width="medium"),
                                    "unite": "Pour", "odds_ratio": st.column_config.NumberColumn("Odds ratio", format="%.4g"),
                                    "ic95_bas": st.column_config.NumberColumn("IC 95 % bas", format="%.4g"),
                                    "ic95_haut": st.column_config.NumberColumn("IC 95 % haut", format="%.4g")})
        st.caption(f"Source : `{ic['odds_ratios']}`.")
    with st.expander(f"Chiffres de la fiche ({len(ij['chiffres'])})"):
        st.dataframe(pd.DataFrame(ij["chiffres"], columns=["Mesure", "Valeur"]), hide_index=True)
        st.caption(f"Source : `{ic['fiche']}` (§ Chiffres).")
    if st.toggle(f"Afficher les graphiques ({len(ic['graphiques'])})", key="graph_indice"):
        cols = st.columns(2)
        for k, g in enumerate(ic["graphiques"]):
            chemin = ch.RACINE / g["fichier"]
            if not chemin.is_file():
                cols[k % 2].warning(f"Graphique absent : `{g['fichier']}`.")
                continue
            legende = g["legende"][0].upper() + g["legende"][1:]
            cols[k % 2].image(str(chemin), caption=legende, alt=legende)
        st.caption("Sources : " + " · ".join(sorted({f"`{g['source']}`" for g in ic["graphiques"]})))

groupes = cfg["groupes"]
par_groupe = {g: [i for i in cfg["indicateurs"] if i["groupe"] == g] for g in groupes}
inconnus = [i["id"] for i in cfg["indicateurs"] if i["groupe"] not in groupes]
if inconnus:
    st.warning(f"Groupe inconnu dans config.yaml pour : {', '.join(inconnus)}.", icon=":material/warning:")
choix = st.segmented_control("Groupe", list(groupes), default=list(groupes)[0], key="groupe_indicateurs",
                             persist_state="session", required=True,
                             format_func=lambda g: f"{groupes[g]} ({len(par_groupe[g])})")
toutes = ch.analyses()
for ind in par_groupe[choix]:
    with st.container(border=True):
        st.subheader(ind["nom"])
        if ind["groupe"] != "validation":
            st.badge(cfg["mention_provisoire"], icon=":material/pending:", color="orange")
        for m in ind.get("mentions", []):
            st.markdown(f":orange[:material/priority_high:] {m}")
        lignes = [(lib, ind[c]) for c, lib in (("definition", "Définition"), ("formule", "Formule"),
                                               ("grain", "Grain"), ("donnees", "Données")) if c in ind]
        st.markdown("\n".join(f"- **{lib}** : {v}" for lib, v in lignes))
        if "statut" in ind:
            st.markdown(f"**Statut du sous-KPI** : {ind['statut']}  \n"
                        f":gray[Source : `{ind['statut_source']}`]")
        an = toutes.get(ind["id"])
        if an is not None:
            df = pd.DataFrame(an)
            resume = df["verdict"].value_counts().to_dict()
            with st.expander(f"Analyses dans dev ({len(df)}) · " + ", ".join(f"{v} : {n}" for v, n in resume.items())):
                st.caption(f"Source : `{ind['index']}`")
                st.dataframe(df[["date", "membre", "sujet", "verdict", "commit", "fiche"]], hide_index=True,
                             column_config={"date": "Date", "membre": "Membre", "sujet": "Sujet",
                                            "verdict": "Verdict", "commit": "Commit",
                                            "fiche": st.column_config.TextColumn("Fiche", width="large")})
        graphiques = ind.get("graphiques", [])
        if graphiques and st.toggle(f"Afficher les graphiques ({len(graphiques)})", key=f"graph_{ind['id']}"):
            cols = st.columns(2)
            for k, g in enumerate(graphiques):
                chemin = ch.RACINE / g["fichier"]
                if not chemin.is_file():
                    cols[k % 2].warning(f"Graphique absent : `{g['fichier']}`.")
                    continue
                cols[k % 2].image(str(chemin), caption=g["legende"], alt=g["legende"])
            st.caption("Sources : " + " · ".join(sorted({f"`{g['source']}`" for g in graphiques})))

st.divider()
st.caption(f":material/remove_circle_outline: {cfg['retires']['texte']} Source : `{cfg['arbre']}`.")
