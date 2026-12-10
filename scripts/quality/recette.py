"""Recette de la base consolidée.

1. Deux reconstructions complètes sans retéléchargement (silver → gouvernance) : chaque
   passage doit finir en code 0 (non-perte, qualité, non-régression, gouvernance).
2. Les deux reconstructions sont identiques : nombre de lignes de chaque table, et
   empreinte (lignes, md5 des lignes, colonnes) de chaque table dim_*, fct_*, pont_*, gold_*.
3. Chiffres de référence retrouvés depuis la base : 5 948 feux dont 3 555 en Gironde ;
   jours par niveau J1 en Gironde sur la campagne de publication MDF (gold_mdf_jour) :
   2024 106/13/1, 2025 79/37/4, 2026 56/61/14.
4. Tous les contrôles de non-perte conformes.
5. Combustible daté sans fuite du futur (D-CONSO-123) : la forêt brûlée retenue pour la
   saison S ne croît que d'une saison à l'autre, et seulement s'il existe un contour
   EFFIS daté entre le 1er juin de S-1 et le 1er juin de S (contrôle temporel
   indépendant du calcul géométrique) ; elle est nulle avant le premier contour.
6. Plan de la branche en tête du récapitulatif, à jour du dernier commit (D-CONSO-126) ;
   sans objet sur main et sur un commit de fusion (affiché, pas compté en échec).
7. Sortie redirigée sans PYTHONIOENCODING : une étape courte du pipeline (marts, qui écrit
   des caractères hors cp1252), lancée en sous-processus, sortie vers un fichier et
   PYTHONIOENCODING / PYTHONUTF8 retirés de l'environnement, finit en code 0.

Rapport : docs/resultats/recette.md. Usage : python -m scripts.quality.recette (≈ 25 min).
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
import tempfile
import time

from scripts import pipeline
from scripts.config import RESULTATS, ROOT, connect, console_utf8
from scripts.quality import plan_branche
from scripts.quality.non_regression import empreinte, identiques

ETAPES = ["silver", "consolidation", "etoile", "marts", "qualite", "indicateurs", "non_regression",
          "gouvernance"]
REF_FEUX = (5948, 3555)
REF_MDF = {2024: (106, 13, 1), 2025: (79, 37, 4), 2026: (56, 61, 14)}
# journaux en ajout seul : ils grossissent à chaque passage, c'est leur rôle (D-CONSO-124)
JOURNAUX = ("meta_chargement",)


def _etat():
    con = connect(read_only=True)
    tables = sorted(r[0] for r in con.sql(
        "SELECT table_name FROM information_schema.tables WHERE table_type = 'BASE TABLE'").fetchall())
    comptes = {t: con.sql(f"SELECT count(*) FROM {t}").fetchall()[0][0] for t in tables}
    empr = {t: empreinte(con, t) for t in tables if t.startswith(("dim_", "fct_", "pont_", "gold_"))}
    feux = con.sql("SELECT count(*), count(*) FILTER (p.num_dep = '33') FROM fct_feu "
                   "JOIN dim_departement p USING (departement_sk)").fetchall()[0]
    mdf = {a: tuple(n) for a, *n in con.sql(
        "SELECT saison, count(*) FILTER (niveau_j1 = 1), count(*) FILTER (niveau_j1 = 2), "
        "count(*) FILTER (niveau_j1 = 3) FROM gold_mdf_jour WHERE num_dep = '33' "
        "GROUP BY 1 ORDER BY 1").fetchall()}
    non_perte = con.sql("SELECT count(*), count(*) FILTER (NOT conforme) FROM meta_non_perte").fetchall()[0]
    con.close()
    return {"comptes": comptes, "empreintes": empr, "feux": feux, "mdf": mdf, "non_perte": non_perte}


def _sans_fuite() -> tuple[bool, str]:
    """Forêt brûlée par saison (fct_facteur_commune_saison) confrontée aux dates des contours."""
    con = connect()
    brule = dict(con.sql("""SELECT f.saison, sum(f.valeur) FROM fct_facteur_commune_saison f
        JOIN dim_facteur fa USING (facteur_sk) WHERE fa.code = 'surface_foret_brulee_m2'
        GROUP BY 1 ORDER BY 1""").fetchall())
    dates = [r[0] for r in con.sql(
        "SELECT CAST(debut_utc AS DATE) FROM silver_surface_brulee_effis").fetchall()]
    con.close()
    defauts = []
    for s_ in sorted(brule):
        prec = brule.get(s_ - 1, 0.0)
        nouveau = any(dt.date(s_ - 1, 6, 1) <= d < dt.date(s_, 6, 1) for d in dates)
        if brule[s_] < prec - 1e-3:
            defauts.append(f"{s_} décroît")
        if brule[s_] > prec + 1e-3 and not nouveau:
            defauts.append(f"{s_} croît sans contour antérieur à son 1er juin")
    premiere = min((s_ for s_, v in brule.items() if v > 1e-3), default=None)
    return not defauts, (f"saisons {min(brule)}-{max(brule)}, première forêt retirée en {premiere}"
                         + (f" ; {', '.join(defauts)}" if defauts else ""))


def _sortie_redirigee() -> tuple[bool, str]:
    """Étape marts en sous-processus, sortie vers un fichier, sans réglage d'encodage."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    with tempfile.TemporaryFile() as sortie:
        code = subprocess.run([sys.executable, "-m", "scripts.pipeline", "marts"], cwd=ROOT, env=env,
                              stdout=sortie, stderr=subprocess.STDOUT).returncode
        sortie.seek(0)
        brut = sortie.read()
    hors_cp1252 = "→".encode("utf-8") in brut
    return code == 0, (f"python -m scripts.pipeline marts > fichier : code {code}"
                       + (", sortie UTF-8 avec « → »" if hors_cp1252 else ""))


def main() -> int:
    console_utf8()
    passages, etats = [], []
    for i in (1, 2):
        t0 = time.time()
        code = pipeline.main(ETAPES)
        passages.append((i, code, round((time.time() - t0) / 60, 1)))
        etats.append(_etat())
    a, b = etats
    diff_comptes = sorted(t for t in set(a["comptes"]) | set(b["comptes"])
                          if t not in JOURNAUX and a["comptes"].get(t) != b["comptes"].get(t))
    journaux_ok = all(b["comptes"].get(t, 0) > a["comptes"].get(t, 0) for t in JOURNAUX)
    residus = sorted(t for t in b["comptes"] if t.startswith("_"))
    fuite_ok, fuite_detail = _sans_fuite()
    plan_hs = plan_branche.sans_objet()
    plan = [] if plan_hs else plan_branche.verifier()
    redirige_ok, redirige_detail = _sortie_redirigee()
    diff_empr = sorted(t for t in a["empreintes"]
                       if t not in b["empreintes"] or not identiques(a["empreintes"][t], b["empreintes"][t]))
    verifs = [
        ("Passage 1 terminé en code 0", passages[0][1] == 0, f"code {passages[0][1]}, {passages[0][2]} min"),
        ("Passage 2 terminé en code 0", passages[1][1] == 0, f"code {passages[1][1]}, {passages[1][2]} min"),
        ("Même nombre de lignes dans chaque table (hors journaux)", not diff_comptes,
         f"{len(a['comptes']) - len(JOURNAUX)} tables" + (f" ; différentes : {', '.join(diff_comptes)}" if diff_comptes else "")),
        ("Journaux en ajout seul : le passage 2 ajoute ses lignes", journaux_ok,
         " ; ".join(f"{t} {a['comptes'].get(t)} → {b['comptes'].get(t)}" for t in JOURNAUX)),
        ("Aucune table résiduelle (nom en _…, hors tables temporaires)", not residus,
         ", ".join(residus) or "aucune"),
        ("Empreintes dim_*, fct_*, pont_*, gold_* identiques", not diff_empr,
         f"{len(a['empreintes'])} tables" + (f" ; différentes : {', '.join(diff_empr)}" if diff_empr else "")),
        ("Feux : 5 948 dont 3 555 en Gironde", tuple(b["feux"]) == REF_FEUX, f"{b['feux'][0]} dont {b['feux'][1]}"),
        ("MDF Gironde, jours par niveau J1 (campagne de publication)",
         all(b["mdf"].get(k) == v for k, v in REF_MDF.items()),
         " ; ".join(f"{k} : {'/'.join(map(str, b['mdf'].get(k, ())))}" for k in REF_MDF)),
        ("Non-perte : tous les contrôles conformes", b["non_perte"][1] == 0,
         f"{b['non_perte'][0]} contrôles, {b['non_perte'][1]} en écart"),
        ("Combustible daté sans fuite du futur", fuite_ok, fuite_detail),
        ("Plan de la branche en tête du récapitulatif, à jour du dernier commit", not plan,
         f"plan de la branche : {plan_hs}" if plan_hs else ("; ".join(plan) or "conforme")),
        ("Sortie redirigée sans PYTHONIOENCODING", redirige_ok, redirige_detail),
    ]
    md = ["# Recette de la base consolidée", "",
          f"Générée par `python -m scripts.quality.recette` le {dt.datetime.now():%d/%m/%Y à %H:%M}. "
          "Deux reconstructions complètes sans retéléchargement (étapes : "
          + ", ".join(ETAPES) + ").", "",
          "| Vérification | Résultat | Détail |", "| --- | --- | --- |"]
    md += [f"| {n} | {'✅' if ok else '❌'} | {d} |" for n, ok, d in verifs]
    md += ["", "## Nombre de lignes par table (passage 2)", "", "| Table | Lignes |", "| --- | --: |"]
    md += [f"| `{t}` | {n:,} |".replace(",", " ") for t, n in b["comptes"].items()]
    (RESULTATS / "recette.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for n, ok, d in verifs:
        print(f"{'✅' if ok else '❌'} {n} : {d}")
    return 0 if all(ok for _, ok, _ in verifs) else 1


if __name__ == "__main__":
    console_utf8()
    sys.exit(main())
