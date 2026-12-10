"""Couche Bronze : téléchargement piloté par le registre (config/sources.yaml).

Pour chaque source dont le statut est « intégrée » (ou « à ingérer » avec ses
variables d'environnement renseignées), la procédure déclarée est exécutée :
- `fichiers` : téléchargements HTTP génériques ({annee}, {dep} développés) ;
- `wfs`      : extraction WFS paginée sur la bbox de l'emprise ;
- `fonction` : procédure particulière (module:fonction).

Règles (C5) : Bronze ne transforme rien ; chaque fichier a son manifeste
(url, paramètres, sha256, licence, retrieved_at) et une ligne dans
data/raw/_registre.jsonl ; relancer ne retélécharge rien (sauf --force) ;
chaque fichier, téléchargé ou réutilisé, laisse une ligne dans meta_chargement.

Usage :
    python -m scripts.extract.bronze                 # toutes les sources
    python -m scripts.extract.bronze SIM2 EFFIS      # sources choisies
    python -m scripts.extract.bronze --force MDF
    python -m scripts.extract.bronze --actualiser SIM2   # nouvel instantané si le sha256 change

Actualisation (--actualiser, utilisée par `pipeline --source/--frequence`) : une source
incrémentale ne retélécharge que les fichiers des années de sa fenêtre de recouvrement ;
une source complète retélécharge tous ses fichiers. Un instantané n'est gardé que si
son sha256 diffère du précédent (marqueur de changement, D-CONSO-120).
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib
import json
import os

from scripts import meta, registre
from scripts.config import connect, console_utf8
from scripts.extract.ingest import ingest, unpack


def charger_env():
    """Charge le fichier .env (non versionné) s'il existe, sans dépendance."""
    from scripts.config import ROOT

    f = ROOT / ".env"
    if not f.exists():
        return
    for ligne in f.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            k, v = ligne.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def _developper(spec: dict, emprise: dict) -> list[dict]:
    """Développe {annee} et {dep} d'une déclaration de fichier."""
    items = [dict(spec)]
    if "annees" in spec:
        a, b = spec["annees"]
        if b == "courante":   # fin de période : la dernière année publiée (D-CONSO-120)
            b = dt.date.today().year
        items = [dict(spec, _annee=str(y)) for y in range(a, b + 1)]
    if spec.get("departements"):
        items = [dict(i, _dep=d) for i in items for d in emprise["departements"]]
    out = []
    for i in items:
        sub = {"annee": i.get("_annee", ""), "dep": i.get("_dep", "")}
        f = lambda v: v.format(**sub) if isinstance(v, str) else v  # noqa: E731
        params = {k: f(v) for k, v in i["params"].items()} if i.get("params") else None
        out.append({"url": f(i["url"]), "fichier": f(i["fichier"]), "params": params,
                    "annee": int(i["_annee"]) if i.get("_annee") else None,
                    "decompresser": i.get("decompresser", False), "membres": i.get("membres")})
    return out


def _manifeste(path):
    m = path.parent / f"{path.name}.manifest.json"
    return json.loads(m.read_text(encoding="utf-8")) if m.exists() else {}


def _a_actualiser(s: dict, f: dict) -> bool:
    """Fichier à retélécharger en actualisation : tous pour une source complète, ceux des
    années de la fenêtre de recouvrement pour une source incrémentale."""
    if s.get("mode_chargement") != "incrémental" or f["annee"] is None:
        return True
    debut = dt.date.today() - dt.timedelta(days=int(s.get("fenetre_recouvrement") or 0))
    return f["annee"] >= debut.year


def extraire(con, s: dict, force: bool = False, actualiser: bool = False) -> list:
    b = s.get("bronze") or {}
    manquantes = [v for v in b.get("env", []) if not os.environ.get(v)]
    if manquantes:
        meta.chargement(con, "bronze", s["code"], statut="en attente",
                        message=f"variables absentes : {', '.join(manquantes)}")
        print(f"  … {s['code']} : en attente ({', '.join(manquantes)} absente(s) de .env)")
        return []
    chemins = []
    if "fichiers" in b:
        for f in _developper_tout(b["fichiers"]):
            avant = _deja(s, b, f)
            maj = actualiser and avant and _a_actualiser(s, f)
            p = ingest(b["dossier"], f["url"], f["fichier"], s["licence"], params=f["params"],
                       force=force, si_change=maj)
            if f["decompresser"]:
                unpack(p, members=f["membres"])
            chemins.append((p, "téléchargé" if force or not avant else
                            ("actualisé" if maj else "déjà présent")))
    if "wfs" in b:
        from scripts.extract.speciaux import wfs

        chemins += wfs(s, force=force or actualiser)
    if "fonction" in b:
        mod, fn = b["fonction"].split(":")
        chemins += getattr(importlib.import_module(mod), fn)(s, force=force or actualiser) or []
    for p, statut in chemins:
        m = _manifeste(p)
        meta.chargement(con, "bronze", s["code"], p.name, sha256=m.get("sha256"),
                        octets=m.get("bytes"), statut=statut,
                        message=f"retrieved_at={m.get('retrieved_at')}")
    return chemins


def _developper_tout(specs):
    em = registre.emprise()
    return [f for spec in specs for f in _developper(spec, em)]


def _deja(s, b, f) -> bool:
    from scripts.config import RAW

    for m in (RAW / b["dossier"]).glob(f"*/{f['fichier']}.manifest.json"):
        meta_ = json.loads(m.read_text(encoding="utf-8"))
        if meta_["url"] == f["url"] and meta_.get("params") == f["params"]:
            return True
    return False


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("sources", nargs="*", help="codes du registre (défaut : toutes)")
    p.add_argument("--force", action="store_true", help="retélécharger même si présent")
    p.add_argument("--actualiser", action="store_true",
                   help="retélécharger et garder un nouvel instantané seulement s'il a changé")
    p.add_argument("--frequence", help="seulement les sources de cette périodicité")
    a = p.parse_args(argv)
    charger_env()
    tout = {s["code"]: s for s in registre.sources()}
    if bad := set(a.sources) - set(tout):
        p.error(f"sources inconnues : {', '.join(sorted(bad))}")
    choix = [tout[c] for c in a.sources] if a.sources else list(tout.values())
    if a.frequence:
        choix = [s for s in choix if s.get("periodicite") == a.frequence]
    con = connect()
    meta.preparer(con)
    echecs = []
    for s in choix:
        if not s.get("bronze"):
            continue
        if s["statut"] != "intégrée" and not (s["statut"] == "à ingérer" and s["bronze"].get("env")):
            continue
        print(f"[bronze] {s['code']}")
        try:
            extraire(con, s, force=a.force, actualiser=a.actualiser)
        except Exception as e:  # une source inaccessible n'arrête pas les autres
            echecs.append(s["code"])
            meta.chargement(con, "bronze", s["code"], statut="échec", message=str(e)[:500])
            print(f"  ! {s['code']} : échec ({e})")
    con.close()
    if echecs:
        print(f"Sources en échec (voir meta_chargement) : {', '.join(echecs)}")
    return 1 if echecs else 0


if __name__ == "__main__":
    console_utf8()
    raise SystemExit(main())
