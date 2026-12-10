"""Carte d'un département (pydeck) : zones colorées par classe structurelle provisoire, zones
au-dessus du seuil cerclées, couches activables, détail de la zone au clic."""
from __future__ import annotations

import pandas as pd
import pydeck as pdk
import streamlit as st

from composants import chargement as ch
from composants.bandeau import Etat
from composants.filtres import Periode

# classes 1 à 5 : orangés séquentiels, du plus clair au plus foncé
COULEURS = {1: [254, 240, 217], 2: [253, 204, 138], 3: [252, 141, 89], 4: [227, 74, 51], 5: [179, 0, 0]}
COULEURS_COUCHES = {"effis": ([0, 0, 0, 0], [40, 40, 40, 230]), "old": ([37, 99, 235, 45], [37, 99, 235, 160]),
                    "foret": ([22, 120, 60, 70], [22, 120, 60, 0])}


def _entites(dep: str, maille: str, e: Etat, j1: int | None) -> tuple[dict, list[float]]:
    entites, centre = ch.contours(dep, maille)
    z = e.zones.set_index("id")
    mdf = "Référence Météo-France, MDF J1 du département : " + ("non publiée" if j1 is None else str(j1))
    out = []
    for f in entites:
        i = f["properties"]["id"]
        if i not in z.index:
            continue
        r = z.loc[i]
        classe = int(r["classe"])
        au_dessus = bool(r["au_dessus"])
        ref = "" if maille == "commune" else f" · commune la plus risquée retenue : {r['nom_ref']}"
        out.append({**f, "properties": {
            "id": i, "nom": f["properties"]["nom"], "classe": classe,
            "seuil": "au-dessus du seuil" if au_dessus else "sous le seuil",
            "remplissage": COULEURS[classe] + [215 if au_dessus else 150], "au_dessus": au_dessus,
            "info": f"{mdf} (la même pour tout le département) ; ce qui distingue les zones, c'est le "
                    f"score structurel{ref}"}})
    return {"type": "FeatureCollection", "features": out}, centre


def afficher(dep: str, maille: str, p: Periode, e: Etat, couches: list[str], cle: str) -> str | None:
    """Dessine la carte ; renvoie l'identifiant de la zone cliquée, ou None."""
    donnees, centre = _entites(dep, maille, e, e.j1)
    # Épaisseur fixe en mètres + minimum en pixels : avec line_width_units="pixels", les traits
    # recouvraient toute la carte (rendu gris uniforme, D-APP-06). Le contour des zones au-dessus
    # du seuil est donc un calque à part, non cliquable.
    seuil = {**donnees, "features": [f for f in donnees["features"] if f["properties"]["au_dessus"]]}
    calques = [pdk.Layer("GeoJsonLayer", id="zones", data=donnees, pickable=True, stroked=True, filled=True,
                         get_fill_color="properties.remplissage", get_line_color=[110, 110, 110, 110],
                         get_line_width=1, line_width_min_pixels=0.5, auto_highlight=True),
               pdk.Layer("GeoJsonLayer", id="seuil", data=seuil, pickable=False, stroked=True, filled=False,
                         get_line_color=[15, 15, 15, 255], get_line_width=1, line_width_min_pixels=2.5)]
    for c in couches:
        nom = "effis" if c == "effis" else f"{c}_{dep}"
        rempl, trait = COULEURS_COUCHES[c]
        calques.append(pdk.Layer("GeoJsonLayer", id=f"couche_{c}", data=ch.couche(nom), pickable=False,
                                 stroked=c == "effis", filled=True, get_fill_color=rempl, get_line_color=trait,
                                 get_line_width=1, line_width_min_pixels=1.5))
    deck = pdk.Deck(layers=calques, initial_view_state=pdk.ViewState(longitude=centre[0], latitude=centre[1],
                                                                       zoom=7.6, pitch=0),
                    tooltip={"html": "<b>{nom}</b><br/>Classe structurelle provisoire : {classe} ({seuil})"
                                     "<br/><small>{info}</small>",
                             "style": {"fontSize": "12px", "maxWidth": "340px"}})
    ev = st.pydeck_chart(deck, height=620, on_select="rerun", selection_mode="single-object", key=cle,
                         alt=f"Carte du département {dep} par {ch.MAILLES[maille].lower()}, colorée par classe "
                             "structurelle provisoire ; zones au-dessus du seuil cerclées de noir")
    legende(e)
    objets = ev.selection.objects.get("zones", []) if ev else []
    if objets:
        o = objets[0]
        return (o.get("properties") or o).get("id")
    return None


def legende(e: Etat) -> None:
    r = ch.config()["regle"]
    cl = " · ".join(f"classe {k}" for k in COULEURS)
    st.caption(f"Couleur : classe du score structurel provisoire, de 1 (clair) à 5 (foncé) — {cl}. "
               f"Contour noir épais : zone au-dessus du seuil (MDF J1 ≥ {r['mdf_j1_min']} et classe ≥ "
               f"{r['classe_min']}). Carreau DFCI : classe de la commune "
               + ("la plus risquée qu'il recoupe." if r["carreau"] == "max" else "qui en couvre la plus grande part."))


def detail(zone: str, maille: str, e: Etat) -> None:
    """Sous-indices et historique des feux de la zone cliquée (jamais de point de départ de feu)."""
    z = e.zones.set_index("id").loc[zone]
    s = ch.score_communes(e.saison).set_index("code_insee")
    cfg = ch.config()
    with st.container(border=True):
        if maille == "commune":
            st.subheader(f"{z['nom_ref']} ({zone})")
            codes = [zone]
        else:
            st.subheader(f"Carreau DFCI {zone}")
            com = ch.communes_du_carreau(zone, e.saison)
            st.caption(f"Classe retenue : {int(z['classe'])}, celle de {z['nom_ref']} "
                       f"({'commune la plus risquée' if cfg['regle']['carreau'] == 'max' else 'plus grande part'}).")
            t = com[["code_insee", "nom", "classe", "score", "surface_m2"]].assign(
                surface_m2=lambda d: d["surface_m2"] / 1e4)
            st.dataframe(t.rename(columns={"code_insee": "Commune", "nom": "Nom", "classe": "Classe",
                                           "score": "Score", "surface_m2": "Surface (ha)"}), hide_index=True,
                         column_config={"Score": st.column_config.NumberColumn(format="%.3f"),
                                        "Surface (ha)": st.column_config.NumberColumn(
                                            format="%.0f", help="Surface de la commune dans le carreau")})
            codes = list(com["code_insee"])
        ref = z["commune_ref"]
        if ref in s.index:
            r = s.loc[ref]
            comp = cfg["score"]["composantes"]
            st.markdown(f"**Sous-indices de {r['nom']}**, saison {e.saison} (rang de 0 à 1 parmi les communes "
                        f"des trois départements) · score {r['score']:.3f} · classe {int(r['classe'])}")
            st.dataframe(pd.DataFrame({
                "Composante": list(comp.values()),
                "Valeur": [f"{r['taux_boisement']:.1%}", f"{r['part_coniferes']:.1%}",
                           f"{r['longueur_routes_foret'] / 1000:.1f} km"],
                "Rang (0-1)": [r[f"rang_{k}"] for k in comp]}), hide_index=True,
                column_config={"Composante": st.column_config.TextColumn(width="medium"),
                               "Valeur": st.column_config.TextColumn(width="small"),
                               "Rang (0-1)": st.column_config.ProgressColumn(min_value=0, max_value=1,
                                                                            format="%.2f", width="small")})
        h = ch.feux_commune_saison()
        h = h[h["code_insee"].isin(codes)].groupby("saison", as_index=False)["nb_feux"].sum()
        st.markdown("**Feux de juin à septembre par saison** (BDIFF, "
                    + ("commune" if maille == "commune" else "communes recoupées par le carreau") + ")")
        if h["nb_feux"].sum() == 0:
            st.caption("Aucun feu enregistré de 2006 à 2025.")
        else:
            st.bar_chart(h, x="saison", y="nb_feux", x_label="Saison", y_label="Feux", height=220)
        st.caption("La BDIFF localise les feux à la commune : aucun point de départ n'est affiché.")
