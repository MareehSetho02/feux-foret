"""Document de visualisation : les graphiques de tous les sous-KPI dans un seul PDF.

    python -m analyses_kpi._commun.visualisation            # → analyses_kpi/visualisation.pdf
    python -m analyses_kpi._commun.visualisation --sortie autre.pdf

Ce que le script lit, sans changer de branche :
- les dossiers d'analyse de TOUTES les branches `kpi/*` (locales, sinon `origin/kpi/*`),
  par `git ls-tree` et `git show` ;
- pour la branche courante, les fichiers du répertoire de travail (analyses pas encore
  commitées comprises), qui remplacent alors la version commitée de cette branche.

Ce que le PDF contient :
- une page de garde : date, commit, branche courante, liste des sous-KPI et leur statut
  (ligne « Statut du sous-KPI » du README de leur branche) ;
- une section numérotée par sous-KPI, dans l'ordre de l'arbre (ORDRE) : hypothèse du README, puis
  pour chaque analyse la question, les chiffres clés de la fiche (rho, p-value, rapport,
  monotonie, sens par département, effectif minimal), le verdict (« en attente » tant
  qu'il n'est pas relu) avec sa justification, et tous ses graphiques ;
- des figures numérotées par section (Figure 1.1, 1.2… pour le premier sous-KPI) et des
  pages numérotées ; generer() renvoie l'index figure → page (utilisé par rapport_decision) ;
- sous chaque graphique, sa traçabilité : branche, commit, dossier.

Analyses annulées (absentes du PDF) : celles dont la justification de verdict commence
par le préfixe « [ANNULÉE] », par exemple :
    python -m analyses_kpi._commun.verdict <dossier> --verdict rejeté         --justification "[ANNULÉE] Analyse antérieure au commit du script, remplacée par <dossier>."
Le PDF est un fichier généré (ignoré par git).
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import re
import subprocess
import textwrap
from dataclasses import dataclass, field

import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mpimg  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

from analyses_kpi._commun.fiche import RACINE_DEPOT, RACINE_KPI  # noqa: E402

# Ordre de l'arbre de KPI (docs/sources/Arbre_KPI_SDIS33.pdf) et libellés
ORDRE = {
    "meteo_des_forets": "Météo des forêts",
    "fwi": "Fire Weather Index",
    "combustibles": "Combustibles",
    "routes": "Routes",
    "population": "Population",
    "interface_foret_habitation": "Interface forêt-habitation",
}
CLES = ["rho_spearman", "p_value", "rapport_classe_extreme", "monotonie", "effectif_min_classe"]
ANNULEE = "[ANNULÉE]"   # préfixe en tête de justification
A4 = (8.27, 11.69)


def _git(*args: str, binaire: bool = False):
    r = subprocess.run(["git", *args], cwd=RACINE_DEPOT, capture_output=True, check=False)
    if r.returncode:
        return None
    return r.stdout if binaire else r.stdout.decode("utf-8", errors="replace").strip()


@dataclass
class Source:
    """Une branche kpi/* lue par git, ou le répertoire de travail de la branche courante."""
    branche: str
    ref: str | None            # None : répertoire de travail
    commit: str

    def lister(self, dossier: str) -> list[str]:
        if self.ref is None:
            base = RACINE_DEPOT / dossier
            return sorted(p.relative_to(RACINE_DEPOT).as_posix() for p in base.rglob("*") if p.is_file()) \
                if base.exists() else []
        out = _git("ls-tree", "-r", "--name-only", self.ref, "--", dossier)
        return out.splitlines() if out else []

    def lire(self, chemin: str, binaire: bool = False):
        if self.ref is None:
            p = RACINE_DEPOT / chemin
            if not p.exists():
                return None
            return p.read_bytes() if binaire else p.read_text(encoding="utf-8")
        return _git("show", f"{self.ref}:{chemin}", binaire=binaire)


@dataclass
class Analyse:
    dossier: str
    source: Source
    fiche: str
    graphiques: list[tuple[str, str]] = field(default_factory=list)   # (chemin, légende)


def sources() -> dict[str, Source]:
    """Sous-KPI → source : branche locale kpi/<kpi>, sinon origin/kpi/<kpi> ; la branche
    courante est lue dans le répertoire de travail."""
    courante = _git("rev-parse", "--abbrev-ref", "HEAD") or ""
    locales = set((_git("for-each-ref", "--format=%(refname:short)", "refs/heads/kpi/") or "").split())
    distantes = set((_git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/kpi/") or "").split())
    out = {}
    for kpi in ORDRE:
        b = f"kpi/{kpi}"
        if b == courante:
            out[kpi] = Source(b, None, (_git("rev-parse", "--short", "HEAD") or "?") + " + non commité")
        elif b in locales:
            out[kpi] = Source(b, b, _git("rev-parse", "--short", b) or "?")
        elif f"origin/{b}" in distantes:
            out[kpi] = Source(f"origin/{b}", f"origin/{b}", _git("rev-parse", "--short", f"origin/{b}") or "?")
    return out


def _section(readme: str, titre: str) -> str:
    m = re.search(rf"^## \d+\. {titre}\s*$(.*?)(?=^## |\Z)", readme, re.M | re.S)
    return m.group(1).strip() if m else ""


def hypothese(readme: str) -> str:
    bloc = _section(readme, "Hypothèse")
    lignes = [l[1:].strip() for l in bloc.splitlines() if l.startswith(">")]
    return " ".join(lignes) or "(hypothèse absente du README)"


def statut(readme: str) -> str:
    m = re.search(r"\*\*Statut du sous-KPI\*\*\s*:\s*(.+)", readme)
    return m.group(1).strip() if m else "?"


def analyses(kpi: str, s: Source) -> list[Analyse]:
    racine = f"analyses_kpi/{kpi}/analyses"
    fichiers = s.lister(racine)
    dossiers = sorted({f.split("/")[3] for f in fichiers if f.count("/") >= 4 and f.endswith("/fiche.md")})
    out = []
    for d in dossiers:
        fiche = s.lire(f"{racine}/{d}/fiche.md") or ""
        if _justification(fiche).startswith(ANNULEE):
            continue
        legendes = dict(re.findall(r"!\[(.*?)\]\((.+?\.png)\)", fiche))
        legendes = {v: k for k, v in legendes.items()}
        pngs = sorted(f for f in fichiers if f.startswith(f"{racine}/{d}/") and f.endswith(".png"))
        ordre = [p for p in (f"{racine}/{d}/{n}" for n in legendes) if p in pngs]
        ordre += [p for p in pngs if p not in ordre]
        out.append(Analyse(d, s, fiche, [(p, legendes.get(p.rsplit("/", 1)[1], p.rsplit("/", 1)[1]))
                                         for p in ordre]))
    return out


def _justification(fiche: str) -> str:
    m = re.search(r"<!-- justification -->(.*?)<!-- /justification -->", fiche, re.S)
    return m.group(1).strip() if m else ""


def _chiffres(fiche: str) -> dict[str, str]:
    bloc = re.search(r"## Chiffres(.*?)(?=^## )", fiche, re.S | re.M)
    if not bloc:
        return {}
    lignes = re.findall(r"^\| (\S.*?) \| (.+?) \|$", bloc.group(1), re.M)
    # ni l'en-tête « Mesure | Valeur » ni la ligne de séparation du tableau
    return {k: v for k, v in lignes if k != "Mesure" and not re.fullmatch(r":?-+:?", k)}


def verdict(fiche: str) -> tuple[str, str, str]:
    """(verdict affiché, verdict proposé, justification) ; « en attente » si non relu."""
    propose = re.search(r"Verdict proposé par les critères communs : \*\*(.+?)\*\*", fiche)
    propose = propose.group(1) if propose else "?"
    j = _justification(fiche)
    if not j or j.startswith("_Verdict proposé, pas encore relu"):
        return "en attente", propose, ""
    v = re.search(r"- Verdict retenu : \*\*(.+?)\*\*", fiche)
    return (v.group(1) if v else "?"), propose, j


# ------------------------------------------------------------------ mise en page
class Document:
    """PdfPages numéroté : chaque page porte « page N » ; on garde l'index des figures."""

    def __init__(self, pdf, pied: str):
        self.pdf, self.pied, self.page, self.figures = pdf, pied, 0, []

    def sauver(self, fig):
        self.page += 1
        fig.text(0.5, 0.02, f"{self.pied} · page {self.page}", ha="center", fontsize=7, color="#6B7280")
        if self.pdf is not None:
            self.pdf.savefig(fig)
        plt.close(fig)


STYLES = {"titre": (18, "bold", 50, "sans-serif"), "sous-titre": (12, "bold", 80, "sans-serif"),
          "texte": (9.5, "normal", 105, "sans-serif"), "mono": (8.5, "normal", 110, "monospace")}


def _page_texte(doc: Document, lignes: list[tuple[str, str]]):
    """lignes : (style, texte), style ∈ titre, sous-titre, texte, mono."""
    fig = plt.figure(figsize=A4)
    y = 0.95
    for style, t in lignes:
        taille, poids, largeur, famille = STYLES[style]
        for ligne in (textwrap.wrap(t, largeur) or [""]):
            if y < 0.06:
                doc.sauver(fig)
                fig, y = plt.figure(figsize=A4), 0.95
            fig.text(0.07, y, ligne, fontsize=taille, fontweight=poids, family=famille, va="top")
            y -= taille / 11.69 / 72 * 1.55
        y -= 0.008
    doc.sauver(fig)


def _page_graphique(doc: Document, image: bytes, titre: str, trace: str):
    fig = plt.figure(figsize=A4)
    for i, l in enumerate(textwrap.wrap(titre, 80)):
        fig.text(0.07, 0.95 - i * 0.022, l, fontsize=11, fontweight="bold", va="top")
    ax = fig.add_axes((0.05, 0.12, 0.9, 0.76))
    ax.imshow(mpimg.imread(io.BytesIO(image), format="png"))
    ax.axis("off")
    for i, l in enumerate(textwrap.wrap(trace, 120)):
        fig.text(0.07, 0.08 - i * 0.015, l, fontsize=7.5, color="#374151", family="monospace")
    doc.sauver(fig)


def contenu() -> dict:
    """Sous-KPI → (source, README, analyses), dans l'ordre de l'arbre."""
    src = sources()
    out = {}
    for kpi in ORDRE:
        s = src.get(kpi)
        readme = (s.lire(f"analyses_kpi/{kpi}/README.md") if s else None) \
            or (RACINE_KPI / kpi / "README.md").read_text(encoding="utf-8")
        out[kpi] = (s, readme, analyses(kpi, s) if s else [])
    return out


def generer(sortie) -> list[dict]:
    """Écrit le PDF (sortie None : calcule seulement la mise en page) et renvoie l'index
    des figures : {kpi, section, dossier, fichier, numero, page, legende, branche, commit}."""
    c = contenu()
    commit = _git("rev-parse", "--short", "HEAD") or "?"
    courante = _git("rev-parse", "--abbrev-ref", "HEAD") or "?"
    pied = f"visualisation · {dt.datetime.now():%d/%m/%Y %H:%M} · commit {commit} ({courante})"
    pdf = PdfPages(sortie) if sortie else None
    doc = Document(pdf, pied)
    try:
        garde = [("titre", "Validation des sous-KPI"), ("titre", "Document de visualisation"),
                 ("texte", ""), ("texte", f"Généré le {dt.datetime.now():%d/%m/%Y à %H:%M} par "
                                          "python -m analyses_kpi._commun.visualisation"),
                 ("texte", f"Commit {commit}, branche courante {courante}"),
                 ("texte", "Analyses lues dans les branches kpi/* par git ; la branche courante est lue "
                           "dans le répertoire de travail (analyses non commitées comprises). "
                           "Analyses annulées (justification commençant par [ANNULÉE]) exclues."),
                 ("texte", ""), ("sous-titre", "Sous-KPI, dans l'ordre de l'arbre")]
        for n, (kpi, lib) in enumerate(ORDRE.items(), 1):
            s, readme, lst = c[kpi]
            br = s.branche + f" @ {s.commit}" if s else "pas de branche kpi/ (README de la base)"
            garde.append(("texte", f"{n}. {lib} : statut « {statut(readme)} » ; {len(lst)} analyse(s) ; {br}"))
        _page_texte(doc, garde)
        for n, (kpi, lib) in enumerate(ORDRE.items(), 1):
            s, readme, lst = c[kpi]
            lignes = [("titre", f"{n}. {lib}"), ("texte", f"Statut : {statut(readme)}"),
                      ("sous-titre", "Hypothèse"), ("texte", hypothese(readme))]
            if not lst:
                lignes.append(("texte", "Aucune analyse pour l'instant."))
                _page_texte(doc, lignes)
                continue
            f = 0
            for a in lst:
                v, propose, j = verdict(a.fiche)
                ch = _chiffres(a.fiche)
                q = re.search(r"## Question posée\s*(.*?)\s*## ", a.fiche, re.S)
                premiere = f + 1
                lignes += [("sous-titre", f"Analyse {a.dossier}"),
                           ("texte", f"Question : {q.group(1).strip() if q else '?'}"),
                           ("mono", "  ".join(f"{k}={ch[k]}" for k in CLES if k in ch)),
                           ("mono", "Sens par département : " + ("  ".join(
                               f"{k.removeprefix('rho_dep_')}: rho {w}" for k, w in ch.items()
                               if k.startswith("rho_dep_")) or "—")),
                           ("texte", f"Verdict : {v} (proposé par les critères : {propose})"),
                           ("texte", f"Justification : {j or '—'}"),
                           ("texte", f"Figures {n}.{premiere} à {n}.{premiere + len(a.graphiques) - 1} "
                                     "(pages suivantes)")]
                _page_texte(doc, lignes)
                lignes = [("titre", f"{n}. {lib} (suite)")]
                for chemin, leg in a.graphiques:
                    img = a.source.lire(chemin, binaire=True)
                    if not img:
                        continue
                    f += 1
                    numero = f"{n}.{f}"
                    _page_graphique(doc, img, f"Figure {numero} · {leg}",
                                    f"branche {a.source.branche} · commit {a.source.commit} · "
                                    f"dossier {chemin.rsplit('/', 1)[0]}")
                    doc.figures.append({"kpi": kpi, "section": n, "dossier": a.dossier,
                                        "fichier": chemin.rsplit("/", 1)[1], "numero": numero,
                                        "page": doc.page, "legende": leg,
                                        "branche": a.source.branche, "commit": a.source.commit})
    finally:
        if pdf is not None:
            pdf.close()
    return doc.figures


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--sortie", default=str(RACINE_KPI / "visualisation.pdf"))
    a = p.parse_args(argv)
    figures = generer(a.sortie)
    par_kpi = {k: sum(f["kpi"] == k for f in figures) for k in ORDRE}
    print(f"[visualisation] {a.sortie} : {len(figures)} figures (" +
          ", ".join(f"{k} {n}" for k, n in par_kpi.items()) + ")")


if __name__ == "__main__":
    from scripts.config import console_utf8

    console_utf8()
    main()
