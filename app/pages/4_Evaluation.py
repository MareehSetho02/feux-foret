"""Évaluation : protocole de validation de l'arbre des KPI ; comparaison de l'indice à la MDF J1 et à
l'IFM seul à part d'alertes égale (comparaison-meme-part-alertes.csv), seuil fixé (analyses_seuil,
D-SEUIL-12) et seuils candidats (seuils.csv), lus tels quels."""
import pandas as pd
import streamlit as st

from composants import chargement as ch

st.set_page_config(page_title="Évaluation", page_icon=":material/fact_check:", layout="wide")
ch.verifier_preparation()
cfg = ch.config()
ev_cfg, ic, ij = cfg["evaluation"], cfg["indice"], ch.indice_cfg()
st.title("Évaluation")
st.caption(f"Protocole de validation recopié de `{cfg['arbre']}` (arbre des KPI du 10/12/2026). "
           f"{ic['mention']}.")
with st.container(border=True):
    st.markdown(ev_cfg["protocole"])
    st.markdown(ev_cfg["criteres"])

PCT = {"part_alerte": "Part en alerte", "rappel": "Feux détectés (rappel)", "fausses_alertes": "Fausses alertes"}
FMT = {"Part en alerte": "%.1f %%", "Feux détectés (rappel)": "%.1f %%", "Fausses alertes": "%.2f %%"}


def _pourcents(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    for c in PCT:
        d[c] = d[c] * 100
    return d.rename(columns=PCT)


comp = pd.DataFrame(ij["comparaison"])
comp["perimetre"] = comp["reference"].str.split(" · ").str[1].fillna("ensemble")
comp["ref"] = comp["reference"].str.split(" · ").str[0]
st.subheader("Indice, MDF J1 et IFM seul à part d'alertes égale · 2024-2025, commune × jour")
st.caption(f"Source : `{ic['comparaison']}`. Chaque bloc met en alerte la même part de communes-jours que la "
           "MDF J1 au niveau indiqué ; les trois règles y sont comparées.")
for ref in comp["ref"].unique():
    with st.container(border=True):
        st.markdown(f"**À part d'alertes égale à « {ref} »**")
        tout = comp[(comp["ref"] == ref) & (comp["perimetre"] == "ensemble")].set_index("regle")
        st.caption(f"Ensemble des trois départements : {ch.fmt(tout['part_alerte'].iloc[0] * 100, 1)} % des "
                   f"communes-jours en alerte ({ch.fmt(tout['communes_jours_alerte'].iloc[0], 0)} communes-jours).")
        cols = st.columns(len(ev_cfg["references"]))
        for col, regle in zip(cols, ev_cfg["references"]):
            r = tout.loc[regle]
            with col.container(border=True):
                st.markdown(f"**{regle}**")
                c = st.columns(2)
                c[0].metric("Feux détectés", f"{ch.fmt(r['rappel'] * 100, 0)} %",
                            help=f"{int(r['feux_detectes'])} feux tombés une commune-jour en alerte.")
                c[1].metric("Fausses alertes", f"{ch.fmt(r['fausses_alertes'] * 100, 2)} %",
                            help="Part des communes-jours en alerte sans départ de feu ; au-dessus de 99 % pour "
                                 "toute règle, car l'événement est rare.")
        par_dep = comp[(comp["ref"] == ref) & (comp["perimetre"] != "ensemble")]
        st.markdown("Par département")
        st.dataframe(_pourcents(par_dep)[["perimetre", "regle", *PCT.values(), "communes_jours_alerte",
                                          "feux_detectes"]], hide_index=True,
                     column_config={"perimetre": "Département", "regle": "Règle",
                                    **{k: st.column_config.NumberColumn(k, format=f) for k, f in FMT.items()},
                                    "communes_jours_alerte": "Communes-jours en alerte",
                                    "feux_detectes": "Feux détectés"})

sf, fx = ic["seuil_fixe"], ch.seuil_fixe()
st.subheader(f"Seuil de déclenchement fixé · indice ≥ {ch.fmt(fx['seuil'], 3)}")
st.caption(f"Source : `{sf['fiche']}` (calcul du seuil, `analyses_seuil/`). Seuil choisi sur 2006-2023 par le "
           f"critère principal : le plus haut qui couvre au moins {ch.fmt(fx['parametre'] * 100, 0)} % des feux ; "
           f"appliqué tel quel à 2024-2025, jamais vues pendant le choix. :orange[{sf['mention'][0].upper()}"
           f"{sf['mention'][1:]}.]")
ici = {r["regle"]: r for r in fx["intervalles"]}
with st.container(border=True):
    ev, ca = fx["evaluation"], fx["calibration"]
    c = st.columns(4)
    c[0].metric("Feux couverts · 2024-2025", f"{ch.fmt(ev['rappel'] * 100, 1)} %",
                help=f"{int(ev['feux_couverts'])} feux tombés une commune-jour en alerte, "
                     f"{int(ev['feux_manques'])} manqués. Intervalle à 90 % (rééchantillonnage des jours) : "
                     f"{ch.fmt(ici['indice']['rappel_bas'] * 100, 1)} – {ch.fmt(ici['indice']['rappel_haut'] * 100, 1)} %.")
    c[1].metric("Communes-jours en alerte · 2024-2025", f"{ch.fmt(ev['charge'] * 100, 1)} %",
                help=f"{ch.fmt(ev['declenches'], 0)} communes-jours déclenchés.")
    c[2].metric("Feux pour 1 000 alertes", ch.fmt(ev["feux_pour_1000"], 2))
    c[3].metric("Calibration 2006-2023", f"{ch.fmt(ca['rappel'] * 100, 1)} %",
                help=f"Feux couverts en calibration, pour {ch.fmt(ca['charge'] * 100, 1)} % des communes-jours "
                     "en alerte : le seuil tient hors échantillon.")
    st.markdown("**Évaluation 2024-2025, contre MDF J1 ≥ 2** (tableau de la fiche)")
    st.dataframe(pd.DataFrame(fx["tableau_evaluation"], columns=["Grain", "Règle", "Feux couverts", "IC",
                                                                 "Mobilisation", "Feux pour 1 000 déclenchés"]),
                 hide_index=True)
    st.markdown("**Par département** : seuil commun, seuil local (adaptation locale, non retenu) et MDF J1 ≥ 2")
    dep = pd.DataFrame(fx["departements"])
    for col in [k for k in dep.columns if k.startswith(("rappel", "charge"))]:
        dep[col] = dep[col] * 100
    pc = lambda t: st.column_config.NumberColumn(t, format="%.1f %%")
    st.dataframe(dep, hide_index=True, column_config={
        "dep": "Département", "seuil_local": st.column_config.NumberColumn("Seuil local", format="%.3f"),
        "feux_eval": "Feux (2024-2025)",
        "rappel_seuil_commun": pc("Feux couverts, seuil commun"), "charge_seuil_commun": pc("Mobilisation, seuil commun"),
        "rappel_seuil_local": pc("Feux couverts, seuil local"), "charge_seuil_local": pc("Mobilisation, seuil local"),
        "rappel_mdf": pc("Feux couverts, MDF J1 ≥ 2"), "charge_mdf": pc("Mobilisation, MDF J1 ≥ 2")},
        column_order=["dep", "feux_eval", "rappel_seuil_commun", "charge_seuil_commun", "seuil_local",
                      "rappel_seuil_local", "charge_seuil_local", "rappel_mdf", "charge_mdf"])
    g = sf["graphique"]
    st.image(str(ch.RACINE / g["fichier"]), caption=g["legende"], alt=g["legende"], width=720)

st.subheader("Seuils candidats de l'indice · 2024-2025")
st.caption(f"Source : `{ic['seuils']}`. Le seuil met en alerte la part indiquée des communes-jours "
           f"d'apprentissage (2006-2023) ; {ic['mention_seuil']}.")
s = ch.seuils()
st.dataframe(_pourcents(s.assign(part_apprentissage=s["part_apprentissage"] * 100, rappel_33=s["rappel_33"] * 100,
                                 part_alerte_33=s["part_alerte_33"] * 100))[
    ["option", "seuil_indice", "part_apprentissage", *PCT.values(), "communes_jours_alerte", "feux_detectes",
     "part_alerte_33", "rappel_33", "communes_jours_alerte_33_par_jour"]], hide_index=True,
    column_config={"option": "Option", "seuil_indice": st.column_config.NumberColumn("Seuil (indice)", format="%.3f"),
                   "part_apprentissage": st.column_config.NumberColumn("Part en alerte, apprentissage",
                                                                       format="%.0f %%"),
                   **{k: st.column_config.NumberColumn(k, format=f) for k, f in FMT.items()},
                   "communes_jours_alerte": "Communes-jours en alerte", "feux_detectes": "Feux détectés",
                   "part_alerte_33": st.column_config.NumberColumn("Part en alerte, Gironde", format="%.1f %%"),
                   "rappel_33": st.column_config.NumberColumn("Feux détectés, Gironde", format="%.1f %%"),
                   "communes_jours_alerte_33_par_jour": st.column_config.NumberColumn(
                       "Communes en alerte par jour, Gironde", format="%.1f")})

with st.expander("Règles évaluées dans indicateurs.md § 4 (avant l'indice)"):
    st.caption("Source : docs/resultats/indicateurs.md § 4. La « classe » de ce tableau est celle de "
               "l'indicateur de causalité (indicateurs.md § 3).")
    st.dataframe(ch.evaluation_reference(), hide_index=True)
