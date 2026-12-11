"""Méthode (ex-page Indicateurs, D-APP-33) : ce qui fait monter le risque, puis l'indice de risque
(KPI de pilotage, analyses_kpi/indice) et les éléments de l'arbre des KPI groupés par branche (champ
« groupe » de app/config.yaml). Le détail technique (variables, odds ratios, analyses) est replié."""
import re

import pandas as pd
import streamlit as st

from composants import chargement as ch

st.set_page_config(page_title="Méthode", page_icon=":material/insights:", layout="wide")
ch.verifier_preparation()
cfg = ch.config()
st.title("Méthode")
st.caption("Comment l'indice de risque est construit, et sur quoi il repose.")

# Lecture des odds ratios en phrases, pour le client (D-APP-33)
orr_l = ch.odds_ratios()
with st.container(border=True):
    st.subheader("Ce qui fait monter le risque")
    phrases = []
    for var in [*cfg["indice"]["sous_kpi"], cfg["indice"]["meteo"]]:
        o = orr_l.loc[var]
        quand = "quand la valeur double" if str(o["unite"]).startswith("×") else f"pour {str(o['unite']).lstrip('+ ')} de plus"
        phrases.append(f"- **{o['libelle']}** : risque × {ch.fmt(o['odds_ratio'], 2)} {quand}")
    st.markdown("\n".join(phrases))
    st.caption("Toutes choses égales par ailleurs, pour une commune moyenne (odds ratios appris sur 2006-2023). "
               "Le risque du jour combine ces facteurs de la commune et la météo du jour (IFM).")

# KPI de pilotage : indice de risque (sorties de analyses_kpi/indice, lues par scripts.app.preparer)
ic, ij = cfg["indice"], ch.indice_cfg()
with st.container(border=True):
    st.subheader(ic["nom"])
    st.badge(ic["mention"], icon=":material/verified:", color="blue")
    fx = ch.seuil_fixe()
    st.markdown("\n".join(f"- **{t['titre']}** : {t['texte']}" for t in ic["textes"])
                + f"\n- **Seuil de déclenchement** : indice ≥ {ch.fmt(fx['seuil'], 3)}, le plus haut qui couvre au moins "
                  f"{ch.fmt(fx['parametre'] * 100, 0)} % des feux de 2006-2023 ({ic['seuil_fixe']['mention']}) ; "
                  f"en 2024-2025, {ch.fmt(fx['evaluation']['rappel'] * 100, 1)} % des feux couverts pour "
                  f"{ch.fmt(fx['evaluation']['charge'] * 100, 1)} % des communes-jours en alerte.")
    st.caption("Sources : " + " · ".join(sorted({f"`{t['source']}`" for t in ic["textes"]})))
    detail = st.expander("Détail du modèle : variables, odds ratios, chiffres, graphiques")
    gauche, droite = detail.columns(2)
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
    with detail:
        st.markdown(f"**Chiffres de la fiche ({len(ij['chiffres'])})**")
        st.dataframe(pd.DataFrame(ij["chiffres"], columns=["Mesure", "Valeur"]), hide_index=True)
        st.caption(f"Source : `{ic['fiche']}` (§ Chiffres).")
    if detail.toggle(f"Afficher les graphiques ({len(ic['graphiques'])})", key="graph_indice"):
        cols = detail.columns(2)
        for k, g in enumerate(ic["graphiques"]):
            chemin = ch.RACINE / g["fichier"]
            if not chemin.is_file():
                cols[k % 2].warning(f"Graphique absent : `{g['fichier']}`.")
                continue
            legende = g["legende"][0].upper() + g["legende"][1:]
            cols[k % 2].image(str(chemin), caption=legende, alt=legende)
        detail.caption("Sources : " + " · ".join(sorted({f"`{g['source']}`" for g in ic["graphiques"]})))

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
            st.badge(cfg["mention_provisoire"], icon=":material/verified:", color="blue")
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
                st.dataframe(df[["date", "membre", "sujet", "verdict", "fiche"]], hide_index=True,
                             column_config={"date": "Date", "membre": "Membre", "sujet": "Sujet",
                                            "verdict": "Verdict",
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
