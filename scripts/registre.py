"""Lecture du registre déclaratif des sources (config/sources.yaml).

Le registre est la seule liste des sources : le pipeline boucle dessus, aucune
source n'est appelée en dur. Ajouter une source = ajouter une entrée ici, puis
son module silver (docs/modelisation/ajouter_une_source.md).
"""
from __future__ import annotations

import functools

import yaml

from scripts.config import ROOT

REGISTRE = ROOT / "config" / "sources.yaml"
STATUTS = ("intégrée", "à ingérer", "référence documentaire", "écartée")
CHAMPS_OBLIGATOIRES = ("code", "libelle", "producteur", "perimetre", "statut", "licence",
                       "format", "grain_natif", "cle_jointure", "projection", "frequence_maj",
                       "fraicheur", "indicateurs")


@functools.lru_cache(maxsize=1)
def _charger() -> dict:
    doc = yaml.safe_load(REGISTRE.read_text(encoding="utf-8"))
    codes = set()
    for s in doc["sources"]:
        manque = [c for c in CHAMPS_OBLIGATOIRES if c not in s]
        if manque:
            raise ValueError(f"Registre : {s.get('code')} sans {', '.join(manque)}")
        if s["statut"] not in STATUTS:
            raise ValueError(f"Registre : statut inconnu pour {s['code']} : {s['statut']}")
        if s["statut"] != "intégrée" and not s.get("motif"):
            raise ValueError(f"Registre : {s['code']} ({s['statut']}) sans motif")
        if s["code"] in codes:
            raise ValueError(f"Registre : code en double {s['code']}")
        codes.add(s["code"])
        s.setdefault("tables_silver", [])
        s.setdefault("depend_de", [])
    return doc


def emprise() -> dict:
    return _charger()["emprise"]


def sources() -> list[dict]:
    return _charger()["sources"]


def source(code: str) -> dict:
    for s in sources():
        if s["code"] == code:
            return s
    raise KeyError(code)


def module(s: dict) -> str:
    """Nom du module silver de la source (scripts/transform/sources/<module>.py)."""
    return s.get("module", s["code"].lower())


def integrees() -> list[dict]:
    """Sources intégrées, dans l'ordre de leurs dépendances (tri topologique)."""
    todo = {s["code"]: s for s in sources() if s["statut"] == "intégrée"}
    fait, ordre = set(), []

    def visiter(code, pile=()):
        if code in fait:
            return
        if code in pile:
            raise ValueError(f"Dépendance circulaire : {' → '.join(pile + (code,))}")
        s = todo.get(code)
        if s is None:
            raise ValueError(f"Dépendance vers une source non intégrée : {code}")
        for d in s["depend_de"]:
            visiter(d, pile + (code,))
        fait.add(code)
        ordre.append(s)

    for code in todo:
        visiter(code)
    return ordre
