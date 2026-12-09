"""Procédures d'obtention non génériques, appelées par le registre (bronze.fonction).

Chaque fonction reçoit l'entrée du registre et renvoie une liste de
(chemin, statut) pour le journal de chargement.
"""
from __future__ import annotations

import datetime as dt
import os
import re

from scripts import registre
from scripts.config import RAW, http_session


def _annees() -> tuple[int, int]:
    """Première année du registre ; dernière = année en cours : la fin de période vient de
    la donnée publiée, jamais d'une constante (D-CONSO-120)."""
    return registre.emprise()["annee_debut"], dt.date.today().year
from scripts.extract.ingest import ingest, manifeste, unpack


def _present(dossier, fichier):
    return any((RAW / dossier).glob(f"*/{fichier}.manifest.json"))


def bdiff(s, force=False):
    """Export filtré du portail BDIFF : la recherche est d'abord posée en
    session (formulaire GET), puis le zip de l'export est demandé."""
    dossier, fichier = s["bronze"]["dossier"], "bdiff_export.zip"
    deja = _present(dossier, fichier)
    sess = http_session()
    params = {
        "if[periodeAnnees][anneeDeb]": str(_annees()[0]),
        "if[periodeAnnees][anneeFin]": str(_annees()[1]),
        "if[deprts][value]": ",".join(registre.emprise()["departements"]),
        "if[submit]": "",
    }
    if not deja or force:
        r = sess.get("https://bdiff.agriculture.gouv.fr/incendies", params=params, timeout=60)
        r.raise_for_status()
    z = ingest(dossier, "https://bdiff.agriculture.gouv.fr/incendies/zip", fichier, s["licence"],
               session=sess, params=params, force=force)
    unpack(z)
    return [(z, "déjà présent" if deja and not force else "téléchargé")]


def wfs(s, force=False):
    """Extraction WFS 2.0 paginée (GeoJSON) sur la bbox de l'emprise."""
    w = s["bronze"]["wfs"]
    xmin, ymin, xmax, ymax = registre.emprise()["bbox_l93"]
    base = {"SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature",
            "TYPENAMES": w["couche"], "SRSNAME": w["srs"],
            "BBOX": f"{xmin},{ymin},{xmax},{ymax},{w['srs']}"}
    sess = http_session()
    r = sess.get(w["url"], params=dict(base, RESULTTYPE="hits"), timeout=120)
    r.raise_for_status()
    total = int(re.search(r'numberMatched="(\d+)"', r.text).group(1))
    out = []
    for i, start in enumerate(range(0, total, w["page"])):
        params = dict(base, OUTPUTFORMAT="application/json", COUNT=str(w["page"]),
                      STARTINDEX=str(start))
        fichier = f"{w['fichier']}_p{i + 1:03d}.geojson"
        deja = _present(s["bronze"]["dossier"], fichier)
        p = ingest(s["bronze"]["dossier"], w["url"], fichier, s["licence"], params=params,
                   force=force)
        out.append((p, "déjà présent" if deja and not force else "téléchargé"))
    print(f"  {s['code']} : {total} objets en {len(out)} page(s)")
    return out


def firms(s, force=False):
    """Points chauds FIRMS (API area, archive « SP »), saisons de feux, bbox de
    l'emprise. Non exécuté tant que FIRMS_MAP_KEY est vide (statut à ingérer).
    Fenêtres de 10 jours (maximum de l'API)."""
    key = os.environ["FIRMS_MAP_KEY"]
    xmin, ymin, xmax, ymax = (-1.6, 43.4, 1.0, 45.7)  # bbox WGS84 englobant 33/40/47 + marge
    out = []
    for produit, debut in (("VIIRS_SNPP_SP", 2012), ("MODIS_SP", _annees()[0])):
        for an in range(debut, _annees()[1] + 1):
            d = dt.date(an, 6, 1)
            while d <= dt.date(an, 9, 30):
                url = (f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{produit}/"
                       f"{xmin},{ymin},{xmax},{ymax}/10/{d.isoformat()}")
                fichier = f"firms_{produit}_{d.isoformat()}.csv"
                deja = _present(s["bronze"]["dossier"], fichier)
                # La clé ne doit figurer ni dans le manifeste ni dans le registre.
                p = ingest(s["bronze"]["dossier"], url, fichier, s["licence"], force=force,
                           url_trace=url.replace(key, "{FIRMS_MAP_KEY}"))
                out.append((p, "déjà présent" if deja and not force else "téléchargé"))
                d += dt.timedelta(days=10)
    return out


def ewds(s, force=False):
    """Indices canadiens (FWI et composantes) EWDS, par année, emprise + marge.
    Non exécuté tant que EWDS_API_URL / EWDS_API_KEY sont vides (statut à ingérer).
    Paramètres de requête à valider à la première exécution (jeu
    cems-fire-historical-v1, formulaire EWDS)."""
    import cdsapi  # dépendance chargée seulement si la clé est fournie

    c = cdsapi.Client(url=os.environ["EWDS_API_URL"], key=os.environ["EWDS_API_KEY"])
    out = []
    for an in range(_annees()[0], _annees()[1] + 1):
        fichier = f"ewds_fwi_{an}.nc"
        dest_dir = RAW / s["bronze"]["dossier"] / dt.datetime.now().strftime("%Y%m%d-%H%M")
        if _present(s["bronze"]["dossier"], fichier) and not force:
            out.append((next((RAW / s["bronze"]["dossier"]).glob(f"*/{fichier}")), "déjà présent"))
            continue
        dest_dir.mkdir(parents=True, exist_ok=True)
        c.retrieve("cems-fire-historical-v1", {
            "product_type": "reanalysis", "variable": ["fire_weather_index"],
            "dataset_type": "consolidated_dataset", "system_version": ["4_1"],
            "year": [str(an)], "month": [f"{m:02d}" for m in range(6, 10)],
            "day": [f"{d:02d}" for d in range(1, 32)], "grid": "0.25/0.25",
            "area": [45.7, -1.6, 43.4, 1.0], "data_format": "netcdf"}, str(dest_dir / fichier))
        manifeste(dest_dir / fichier, s["bronze"]["dossier"], "cdsapi:cems-fire-historical-v1",
                  {"annee": an, "mois": "06-09", "grille": "0.25"}, s["licence"])
        out.append((dest_dir / fichier, "téléchargé"))
    return out
