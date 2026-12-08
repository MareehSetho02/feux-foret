"""Extraction Bronze de chaque source retenue pour les indicateurs.

Usage :
    python -m scripts.extract.sources              # toutes les sources
    python -m scripts.extract.sources bdiff mdf    # sources choisies
    python -m scripts.extract.sources --force bdiff

Indicateurs servis (codes de docs/sources/indicateurs-x-donnees.md) :
    mdf        P3.1  indice Météo des forêts (archives data.gouv)
    bdiff      P1.2  cause et certitude ; P4.9 antécédents de malveillance ; cible
    cog        référentiel : codes INSEE historiques → millésime 2026
    communes   référentiel : contours, centre, population (geo.api.gouv.fr)
    bdforet    P3.2  type de combustible (BD Forêt V2, IGN)
    bdtopo     P4.5  infrastructures routières (BD TOPO v3, IGN)
    tmja       P4.5  trafic sur le réseau national
    tourisme   P4.2  capacité d'hébergement touristique (INSEE)
    logement   P4.2  résidences secondaires et population (INSEE, comparateur)
"""
from __future__ import annotations

import argparse

from scripts.config import ANNEE_DEBUT, ANNEE_FIN, DEPARTEMENTS, http_session
from scripts.extract.ingest import ingest, unpack

ETALAB = "Licence Ouverte / Open Licence 2.0 (Etalab)"
GEOPF = "https://data.geopf.fr/telechargement/download"


def mdf(force=False):
    base = "https://meteofrance.s3.sbg.io.cloud.ovh.net/data/BULLETIN/MDF"
    for an in (2024, 2025, 2026):
        ingest("mdf", f"{base}/mdf_{an}.csv.gz", f"mdf_{an}.csv.gz", ETALAB, force=force)


def bdiff(force=False):
    """Export filtré du portail BDIFF : il faut d'abord poser la recherche en
    session (formulaire GET), puis demander le zip de l'export."""
    s = http_session()
    params = {
        "if[periodeAnnees][anneeDeb]": str(ANNEE_DEBUT),
        "if[periodeAnnees][anneeFin]": str(ANNEE_FIN),
        "if[deprts][value]": ",".join(DEPARTEMENTS),
        "if[submit]": "",
    }
    r = s.get("https://bdiff.agriculture.gouv.fr/incendies", params=params, timeout=60)
    r.raise_for_status()
    z = ingest("bdiff", "https://bdiff.agriculture.gouv.fr/incendies/zip", "bdiff_export.zip",
               "Conditions BDIFF : citer la source et la date d'extraction", session=s,
               params=params, force=force)
    unpack(z)


def cog(force=False):
    url = ("https://www.insee.fr/fr/statistiques/fichier/7671867/"
           "table_passage_geo2003_geo2026.zip")
    unpack(ingest("cog", url, "table_passage_geo2003_geo2026.zip", ETALAB, force=force))


def communes(force=False):
    for dep in DEPARTEMENTS:
        ingest("communes", "https://geo.api.gouv.fr/communes", f"communes_{dep}.json",
               ETALAB + " (geo.api.gouv.fr : ADMIN EXPRESS COG IGN, INSEE)",
               params={"codeDepartement": dep, "format": "json",
                       "fields": "nom,code,codeDepartement,population,surface,centre,contour"},
               force=force)


BDFORET = {"33": "BDFORET_2-0__SHP_LAMB93_D033_2017-05-10",
           "40": "BDFORET_2-0__SHP_LAMB93_D040_2018-10-01",
           "47": "BDFORET_2-0__SHP_LAMB93_D047_2018-10-01"}


def bdforet(force=False):
    for dep, pkg in BDFORET.items():
        a = ingest("bdforet", f"{GEOPF}/BDFORET/{pkg}/{pkg}.7z", f"{pkg}.7z",
                   ETALAB + " (IGN)", force=force)
        unpack(a, members=["FORMATION_VEGETALE"])


BDTOPO_EDITION = "2026-09-15"


def bdtopo(force=False):
    for dep in DEPARTEMENTS:
        pkg = f"BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_D0{dep}_{BDTOPO_EDITION}"
        a = ingest("bdtopo", f"{GEOPF}/BDTOPO/{pkg}/{pkg}.7z", f"{pkg}.7z",
                   ETALAB + " (IGN)", force=force)
        unpack(a, members=[".gpkg"])


def tmja(force=False):
    url = ("https://static.data.gouv.fr/resources/trafic-moyen-journalier-annuel-sur-le-"
           "reseau-routier-national/20250818-100425/tmja-rrnc-2024-shp.zip")
    unpack(ingest("tmja", url, "tmja-rrnc-2024-shp.zip", ETALAB, force=force))
    # 2024 ne couvre que le réseau non concédé (38 tronçons en 33/40/47) ;
    # 2019 couvre aussi les autoroutes concédées (A10, A62, A63, A65…) :
    # c'est le millésime retenu en Silver.
    url = ("https://static.data.gouv.fr/resources/trafic-moyen-journalier-annuel-sur-le-"
           "reseau-routier-national/20211222-170254/tmja2019-shp.zip")
    unpack(ingest("tmja", url, "tmja2019-shp.zip", ETALAB, force=force))


def tourisme(force=False):
    url = "https://www.insee.fr/fr/statistiques/fichier/2021703/DS_TOUR_CAP_CSV_2025_geo25.zip"
    unpack(ingest("tourisme", url, "DS_TOUR_CAP_CSV_2025_geo25.zip", ETALAB, force=force))


def logement(force=False):
    url = "https://www.insee.fr/fr/statistiques/fichier/2521169/comparateur.parquet"
    ingest("logement", url, "comparateur.parquet", ETALAB, force=force)


SOURCES = {f.__name__: f for f in (mdf, bdiff, cog, communes, bdforet, bdtopo, tmja,
                                   tourisme, logement)}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("sources", nargs="*", help=f"parmi : {', '.join(SOURCES)}")
    p.add_argument("--force", action="store_true", help="retélécharger même si présent")
    a = p.parse_args(argv)
    if bad := set(a.sources) - set(SOURCES):
        p.error(f"sources inconnues : {', '.join(sorted(bad))}")
    for name in a.sources or SOURCES:
        print(f"[bronze] {name}")
        SOURCES[name](force=a.force)


if __name__ == "__main__":
    main()
