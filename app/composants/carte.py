"""Carte d'un département (pydeck) : zones colorées selon le seuil de l'indice dépassé, zones en
alerte cerclées de noir, couches activables ; fiche de la zone cliquée selon l'arbre des KPI."""
from __future__ import annotations

import pandas as pd
import pydeck as pdk
import streamlit as st

from composants import chargement as ch, feux_observes
from composants.bandeau import Etat
from composants.filtres import Periode

# Classes (chargement.bornes_classes) : orangés séquentiels, 5 classes (seuil choisi = une piste de seuils.csv)
# ou 6 (seuil fixé ajouté comme borne) ; gris sans indice
PALETTE = {5: [[254, 240, 217], [253, 204, 138], [252, 141, 89], [227, 74, 51], [179, 0, 0]],
           6: [[254, 240, 217], [253, 212, 158], [253, 187, 132], [252, 141, 89], [227, 74, 51], [179, 0, 0]]}
SANS_INDICE = [200, 200, 200]
COULEURS_COUCHES = {"effis": ([0, 0, 0, 0], [40, 40, 40, 230]), "old": ([37, 99, 235, 45], [37, 99, 235, 160]),
                    "foret": ([22, 120, 60, 70], [22, 120, 60, 0])}


def _entites(dep: str, maille: str, e: Etat, p: Periode) -> tuple[dict, list[float]]:
    entites, centre = ch.contours(dep, maille)
    z = e.zones.set_index("id")
    libelles = ch.libelles_classes(e.seuil.valeur)
    couleurs = PALETTE[len(libelles)]
    out = []
    for f in entites:
        i = f["properties"]["id"]
        if i not in z.index:
            continue
        r = z.loc[i]
        k = ch.classe(r["indice"], e.seuil.valeur)
        alerte = bool(r["en_alerte"])
        if k is None:
            valeur, info = "pas d'indice", ""
        else:
            valeur = (f"{'indice maximal' if p.retro else 'indice'} {ch.lecture_indice(r['indice'])} · "
                      f"classe {libelles[k]}")
            info = "" if maille == "commune" else f"valeur de {r['nom_ref']} ({r['commune_ref']})"
            if p.retro:
                info = (info + " · " if info else "") + f"{int(r['jours_alerte'])} jours en alerte"
        out.append({**f, "properties": {
            "id": i, "nom": f["properties"]["nom"], "valeur": valeur,
            "alerte": "EN ALERTE" if alerte else ("sous le seuil" if k is not None else ""),
            "remplissage": (SANS_INDICE if k is None else couleurs[k]) + [215 if alerte else 150],
            "en_alerte": alerte, "info": info}})
    return {"type": "FeatureCollection", "features": out}, centre


def afficher(dep: str, maille: str, p: Periode, e: Etat, couches: list[str], cle: str,
             feux: pd.DataFrame | None = None) -> str | None:
    """Dessine la carte (feux : feux observés de la période, en points) ; renvoie l'identifiant de la
    zone cliquée, ou None."""
    donnees, centre = _entites(dep, maille, e, p)
    # Épaisseur fixe en mètres + minimum en pixels : avec line_width_units="pixels", les traits
    # recouvraient toute la carte (rendu gris uniforme, D-APP-06). Le contour des zones en alerte
    # est donc un calque à part, non cliquable.
    alerte = {**donnees, "features": [f for f in donnees["features"] if f["properties"]["en_alerte"]]}
    calques = [pdk.Layer("GeoJsonLayer", id="zones", data=donnees, pickable=True, stroked=True, filled=True,
                         get_fill_color="properties.remplissage", get_line_color=[110, 110, 110, 110],
                         get_line_width=1, line_width_min_pixels=0.5, auto_highlight=True),
               pdk.Layer("GeoJsonLayer", id="alerte", data=alerte, pickable=False, stroked=True, filled=False,
                         get_line_color=[15, 15, 15, 255], get_line_width=1, line_width_min_pixels=2.5)]
    for c in couches:
        nom = "effis" if c == "effis" else f"{c}_{dep}"
        rempl, trait = COULEURS_COUCHES[c]
        calques.append(pdk.Layer("GeoJsonLayer", id=f"couche_{c}", data=ch.couche(nom), pickable=False,
                                 stroked=c == "effis", filled=True, get_fill_color=rempl, get_line_color=trait,
                                 get_line_width=1, line_width_min_pixels=1.5))
    if feux is not None:   # au-dessus des couches, pour rester lisible
        c = feux_observes.calque(feux)
        if c is not None:
            calques.append(c)
    deck = pdk.Deck(layers=calques, initial_view_state=pdk.ViewState(longitude=centre[0], latitude=centre[1],
                                                                       zoom=7.6, pitch=0),
                    tooltip={"html": "<b>{nom}</b> <b>{alerte}</b><br/>{valeur}<br/><small>{info}</small>",
                             "style": {"fontSize": "12px", "maxWidth": "340px"}})
    ev = st.pydeck_chart(deck, height=620, on_select="rerun", selection_mode="single-object", key=cle,
                         alt=f"Carte du département {dep} par {ch.MAILLES[maille].lower()}, colorée selon le seuil "
                             "de l'indice de risque dépassé ; zones en alerte cerclées de noir")
    legende(e, p)
    objets = ev.selection.objects.get("zones", []) if ev else []
    if objets:
        o = objets[0]
        return (o.get("properties") or o).get("id")
    return None


def legende(e: Etat, p: Periode) -> None:
    cfg = ch.config()["indice"]
    cl = " · ".join(f"{k + 1}. {lib}" for k, lib in enumerate(ch.libelles_classes(e.seuil.valeur)))
    st.caption(f"Couleur : {'indice maximal de la période' if p.retro else 'indice du jour'}, selon le seuil "
               f"dépassé, du plus clair au plus foncé : {cl} ; gris : pas d'indice. Contour noir épais : zone en "
               f"alerte (indice ≥ {ch.fmt(e.seuil.valeur, 3 if e.seuil.fixe else 2)}, seuil choisi). Carreau DFCI : "
               + ("indice maximal des communes qu'il recoupe." if cfg["carreau"] == "max"
                  else "indice de la commune qui en couvre la plus grande part."))


def _valeur(x: float, fmt: str) -> str:
    if x != x:
        return "—"
    if fmt == "km":
        return f"{ch.fmt(x, 1)} km"
    if fmt == "pct":
        return f"{ch.fmt(x * 100, 1)} %"
    return ch.fmt(x, 0)


def _moy(x: float) -> str:
    f = ch.fois_moyenne(x)
    return f"{f} l'indice moyen d'une commune-jour de 2006-2023." if f else ""


def _or(o: pd.Series) -> str:
    return f"{ch.fmt(o['odds_ratio'], 2)} ({o['unite']})"


def detail(zone: str, maille: str, e: Etat, p: Periode) -> None:
    """Fiche de la zone cliquée, structurée comme l'arbre des KPI (jamais de point de départ de feu)."""
    cfg = ch.config()["indice"]
    z = e.zones.set_index("id").loc[zone]
    ref, nom_ref = z["commune_ref"], z["nom_ref"]
    dep_ref = ch.noms()["num_dep"].get(ref)
    orr = ch.odds_ratios()
    with st.container(border=True):
        if maille == "commune":
            st.subheader(f"{nom_ref} ({zone})")
        else:
            st.subheader(f"Carreau DFCI {zone}")
            regle = ("indice maximal des communes qu'il recoupe" if cfg["carreau"] == "max"
                     else "commune qui en couvre la plus grande part")
            st.markdown(f"Valeur du carreau donnée par **{nom_ref}** ({ref}) : {regle}.")
            _communes_carreau(zone, e, p)

        # Niveau 1 : KPI de décision
        st.markdown("**KPI de décision**")
        c = st.columns(2) + st.columns(2) if p.retro else st.columns(3)
        if z["indice"] != z["indice"]:
            c[0].metric("Indice maximal" if p.retro else "Indice du jour", "—", help="Pas d'indice pour cette date.")
        elif p.retro:
            c[0].metric("Indice maximal", ch.fmt(z["indice"], 2),
                        help=f"Le {pd.Timestamp(z['date_max']):%d/%m/%Y}, {nom_ref}. {_moy(z['indice'])}")
        else:
            c[0].metric("Indice du jour", ch.fmt(z["indice"], 2),
                        help=f"Probabilité de départ de feu × 100. {_moy(z['indice'])}")
        f = ch.fois_moyenne(z["indice"])
        if f:
            st.markdown(f"Risque **{f} la moyenne** d'une commune-jour de 2006-2023.")
        c[1].metric("Seuil choisi", ch.fmt(e.seuil.valeur, 3 if e.seuil.fixe else 2),
                    help=f"Option {e.seuil.option} ; "
                         f"{cfg['seuil_fixe']['mention'] if e.seuil.fixe else cfg['mention_seuil']}.")
        c[2].metric("En alerte", "—" if z["indice"] != z["indice"] else ("OUI" if z["en_alerte"] else "NON"),
                    help="Au moins un jour de la période." if p.retro else None)
        if p.retro:
            c[3].metric("Jours en alerte", f"{int(z['jours_alerte'])} / {e.jours_indice}",
                        help="Jours de la période où l'indice de la zone est ≥ au seuil choisi.")

        # Niveau 2a : propension locale (entrées du modèle)
        annee = (p.fin if p.retro else p.debut).year
        s = ch.sous_kpi(ref, annee)
        st.markdown(f"**Propension locale au départ** :gray[({nom_ref}, sous-KPI tels que le modèle les lit"
                    + (f", saison {int(s['saison'])}" if s is not None else "") + ")]")
        if s is None:
            st.caption("Commune absente des entrées du modèle.")
        else:
            lignes = []
            for var, v in cfg["sous_kpi"].items():
                o = orr.loc[var]
                col = v["colonne"]
                lignes.append({"Sous-KPI": o["libelle"], "Valeur": _valeur(s[col], v["format"]),
                               "Odds ratio": _or(o), "Rang": f"{int(s[f'rang_{col}'])} / {int(s['n_communes'])}"})
            st.table(pd.DataFrame(lignes).set_index("Sous-KPI"))
            st.caption("Rang parmi les communes du modèle (1 = valeur la plus forte).")
            oi = orr.loc[cfg["interaction"]]
            st.caption(f"{oi['libelle']} : odds ratio {ch.fmt(oi['odds_ratio'], 2)} ({oi['unite']}, "
                       "effet-voies-selon-vegetation.csv). Odds ratios appris sur 2006-2023 (odds-ratios.csv).")

        # Niveau 2b : danger météo
        jour = (pd.Timestamp(z["date_max"]).date() if p.retro and z["indice"] == z["indice"] else p.debut)
        ifm = ch.ifm_jour(jour)
        ifm = ifm.loc[ifm["code_insee"] == ref, "ifm"]
        om = orr.loc[cfg["meteo"]]
        st.markdown("**Danger météo**")
        c = st.columns(2)
        c[0].metric(f"IFM du {jour:%d/%m/%Y}", "—" if ifm.empty else ch.fmt(float(ifm.iloc[0]), 1),
                    help=f"{nom_ref}" + (" ; jour de l'indice maximal de la période." if p.retro else "."))
        c[1].metric("Odds ratio de l'IFM", ch.fmt(om["odds_ratio"], 2), help=om["unite"])

        # Niveau 2c : référence de validation (hors calcul)
        m = ch.mdf()
        m = m[(m["num_dep"] == dep_ref) & (m["date"] >= p.debut) & (m["date"] <= p.fin)]
        st.markdown(f"**Référence de validation** :gray[(Météo des forêts du département {dep_ref}, "
                    "n'entre pas dans l'indice)]")
        c = st.columns(2)
        suf = " (max.)" if p.retro else ""
        c[0].metric("MDF J1" + suf, "—" if m.empty else str(int(m["niveau_j1"].max())))
        c[1].metric("MDF J2" + suf, "—" if m.empty else str(int(m["niveau_j2"].max())))

        # Niveau 3 : historique des feux de la commune (D-APP-38)
        feux_observes.historique(ref, nom_ref, dep_ref or zone[:2])
        st.caption(f"{cfg['mention']}. La BDIFF localise les feux à la commune : aucun point de départ n'est affiché.")


def _communes_carreau(zone: str, e: Etat, p: Periode) -> None:
    """Communes recoupées par un carreau, avec leur indice ; la commune de référence en tête."""
    zc = ch.zones_carreau()
    t = zc[zc["code_dfci"] == zone][["code_insee", "surface_m2"]].merge(e.communes, on="code_insee", how="left")
    t["nom"] = t["code_insee"].map(ch.noms()["nom"])
    t = t.sort_values(["indice", "surface_m2"], ascending=False, na_position="last")
    cols = {"code_insee": "Commune", "nom": "Nom", "indice": "Indice max." if p.retro else "Indice",
            "surface_m2": "Surface (ha)"}
    if p.retro:
        cols["jours_alerte"] = "Jours en alerte"
    # nombres mis en texte à la française (virgule décimale, D-APP-28) : les formats printf de
    # NumberColumn affichent un point
    t = t.assign(indice=t["indice"].map(lambda x: "—" if x != x else ch.fmt(x, 2)),
                 surface_m2=(t["surface_m2"] / 1e4).map(lambda x: ch.fmt(x, 0)))
    st.dataframe(t[list(cols)].rename(columns=cols), hide_index=True,
                 column_config={"Surface (ha)": st.column_config.TextColumn(
                     help="Surface de la commune dans le carreau")})
