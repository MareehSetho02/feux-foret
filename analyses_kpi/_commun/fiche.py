"""Fiche d'analyse : le compte rendu commun à toutes les vérifications de KPI.

Usage type dans un script de KPI :

    from analyses_kpi._commun import fiche
    p = fiche.parser("Trafic en zone forestière et départs de feu")
    p.add_argument("--route", default=None)
    args = p.parse_args()
    a = fiche.Analyse("routes", args)              # crée le dossier daté
    ...
    a.graphique(fig, "taux_par_classe", "Feux par commune-saison selon le trafic")
    a.tableau(t, "taux_par_classe")
    a.chiffres(r)
    a.conclure(verdict, raisons, justification="…")  # écrit fiche.md + INDEX.md

Ce que la fiche garantit, pour chaque analyse :
    - reproductible : commande exacte, paramètres, commit, versions, graine ;
    - traçable : tables lues et leur nombre de lignes, date, auteur ;
    - uniforme : mêmes rubriques, mêmes graphiques obligatoires, même verdict.
"""
from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import platform
import re
import subprocess
import sys
import unicodedata

from analyses_kpi._commun import criteres, donnees, graphiques

RACINE_KPI = pathlib.Path(__file__).resolve().parents[1]
RACINE_DEPOT = RACINE_KPI.parent


def slug(texte: str) -> str:
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:60] or "analyse"


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=RACINE_DEPOT, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def parser(description: str) -> argparse.ArgumentParser:
    """Arguments communs à tous les scripts de KPI.

    Met aussi les sorties en UTF-8 (scripts.config.console_utf8, D-CONSO-127) : chaque script
    de KPI appelle parser() au démarrage, une sortie redirigée ne plante donc plus sous Windows."""
    from scripts.config import console_utf8

    console_utf8()
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--membre", default=None,
                   help="Auteur de l'analyse (par défaut : git config user.name)")
    p.add_argument("--sujet", default=None, help="Libellé court du dossier d'analyse")
    p.add_argument("--question", default=None,
                   help="La demande telle que formulée par le membre (recopiée dans la fiche)")
    p.add_argument("--deps", nargs="+", default=None,
                   help="Départements (défaut : 33 40 47)")
    p.add_argument("--classes", type=int, default=5, help="Nombre de classes du KPI (défaut 5)")
    p.add_argument("--annee-debut", type=int, default=None,
                   help="Première saison étudiée (défaut : début de l'emprise du registre)")
    p.add_argument("--annee-fin", type=int, default=None,
                   help="Dernière saison étudiée (défaut : dernière saison publiée)")
    return p


class Analyse:
    def __init__(self, kpi: str, args: argparse.Namespace, sujet_defaut: str | None = None):
        self.kpi = kpi
        self.args = args
        self.dossier_kpi = RACINE_KPI / kpi
        if not (self.dossier_kpi / "README.md").exists():
            raise FileNotFoundError(f"KPI inconnu : {kpi} (pas de {self.dossier_kpi}/README.md)")
        self.membre = args.membre or _git("config", "user.name") or "anonyme"
        self.sujet = args.sujet or sujet_defaut or "analyse"
        self.date = dt.date.today().isoformat()
        base = self.dossier_kpi / "analyses" / f"{self.date}_{slug(self.membre)}_{slug(self.sujet)}"
        dossier, n = base, 2
        while dossier.exists():              # jamais d'écrasement d'une analyse passée
            dossier = base.with_name(f"{base.name}-{n}")
            n += 1
        dossier.mkdir(parents=True)
        self.dossier = dossier
        self._graphiques: list[tuple[str, str]] = []
        self._tableaux: list[str] = []
        self._chiffres: dict = {}
        self._notes: list[str] = []
        commit = _git("rev-parse", "--short", "HEAD") or "inconnu"
        modifie = bool(_git("status", "--porcelain", "--", "scripts", "analyses_kpi/_commun",
                            f"analyses_kpi/{kpi}/scripts"))
        self.commit = commit + (" (+ modifications non commitées)" if modifie else "")
        print(f"[analyse] {self.dossier.relative_to(RACINE_DEPOT)}")

    # ------------------------------------------------------------ sorties
    def pied(self) -> str:
        tables = ", ".join(donnees.tables_lues()) or "—"
        return f"Données : {tables} · commit {self.commit.split()[0]} · {self.date} · {self.membre}"

    def graphique(self, fig, nom: str, legende: str):
        """Enregistre un PNG (pied de page de traçabilité ajouté) et le cite dans la fiche."""
        graphiques.pied_de_page(fig, self.pied())
        fichier = f"{slug(nom)}.png"
        fig.savefig(self.dossier / fichier, dpi=graphiques.DPI)
        graphiques.fermer(fig)
        self._graphiques.append((fichier, legende))

    def tableau(self, df, nom: str):
        """Enregistre un tableau AGRÉGÉ (jamais les données ligne à ligne) en CSV."""
        fichier = f"{slug(nom)}.csv"
        df.to_csv(self.dossier / fichier, index=False)
        self._tableaux.append(fichier)

    def chiffres(self, d: dict, prefixe: str = ""):
        self._chiffres.update({f"{prefixe}{k}": v for k, v in d.items()})

    def note(self, texte: str):
        """Limite, biais ou piège rencontré pendant l'analyse."""
        self._notes.append(texte)

    # ------------------------------------------------------------ conclusion
    def conclure(self, verdict_auto: str, raisons: list[str], verdict: str | None = None,
                 justification: str = ""):
        """Écrit fiche.md et ajoute une ligne à l'INDEX du KPI.

        verdict_auto : verdict proposé par criteres.verdict_propose().
        verdict      : verdict retenu par l'analyste (défaut : le verdict proposé).
                       S'il diffère, la justification est obligatoire.
        """
        verdict = verdict or verdict_auto
        if verdict not in criteres.VERDICTS:
            raise ValueError(f"Verdict : un de {criteres.VERDICTS}")
        if verdict != verdict_auto and not justification:
            raise ValueError("Verdict différent du verdict proposé : justification obligatoire.")
        if not self._graphiques:
            raise ValueError("Une fiche sans graphique n'est pas recevable : ajoutez au moins "
                             "le graphique des taux par classe.")
        commande = "python -m " + _module(sys.argv[0]) + " " + " ".join(_quote(a) for a in sys.argv[1:])
        params = {k: v for k, v in vars(self.args).items() if v is not None}
        try:
            import duckdb
            v_duckdb = duckdb.__version__
        except ImportError:
            v_duckdb = "?"
        l = [
            f"# {self.kpi} · {self.sujet}",
            "",
            "| Rubrique | Valeur |",
            "| --- | --- |",
            f"| Date | {self.date} |",
            f"| Membre | {self.membre} |",
            f"| Sous-KPI | [{self.kpi}](../../README.md) |",
            f"| Verdict | **{verdict}** |",
            f"| Commit | `{self.commit}` |",
            f"| Environnement | Python {platform.python_version()}, DuckDB {v_duckdb} |",
            "",
            "## Question posée",
            "",
            (self.args.question or "_(non précisée : passer --question)_"),
            "",
            "## Reproduire",
            "",
            "```bash",
            commande.strip(),
            "```",
            "",
            "Paramètres : " + ", ".join(f"`{k}={v}`" for k, v in params.items()),
            "",
            "## Données lues",
            "",
            "| Table | Lignes |",
            "| --- | --: |",
            *[f"| `{t}` | {n:,} |".replace(",", " ") for t, n in donnees.tables_lues().items()],
            "",
            "## Chiffres",
            "",
            "| Mesure | Valeur |",
            "| --- | --: |",
            *[f"| {k} | {v} |" for k, v in self._chiffres.items()],
            "",
            "## Graphiques",
            "",
            *[f"### {leg}\n\n![{leg}]({f})\n" for f, leg in self._graphiques],
        ]
        if self._tableaux:
            l += ["## Tableaux", "", *[f"- [`{t}`]({t})" for t in self._tableaux], ""]
        l += [
            "## Verdict",
            "",
            f"- Verdict proposé par les critères communs : **{verdict_auto}** ({' ; '.join(raisons)})",
            f"- Verdict retenu : **{verdict}**",
            "",
            "<!-- justification -->",
            justification or "_Verdict proposé, pas encore relu. Confirmer ou corriger avec "
                             "`python -m analyses_kpi._commun.verdict`._",
            "<!-- /justification -->",
            "",
            "## Limites",
            "",
            *([f"- {n}" for n in self._notes] or ["- _Aucune notée._"]),
            "",
        ]
        (self.dossier / "fiche.md").write_text("\n".join(l), encoding="utf-8")
        self._indexer(verdict)
        print(f"[analyse] fiche écrite : {(self.dossier / 'fiche.md').relative_to(RACINE_DEPOT)}"
              f" · verdict {verdict}")

    def _indexer(self, verdict: str):
        index = self.dossier_kpi / "analyses" / "INDEX.md"
        if not index.exists():
            index.write_text(
                f"# Analyses du KPI {self.kpi}\n\nUne ligne par analyse, ajoutée automatiquement "
                "par `fiche.Analyse.conclure()`. Ne pas éditer à la main.\n\n"
                "| Date | Membre | Sujet | Verdict | Commit | Fiche |\n| --- | --- | --- | --- | --- | --- |\n",
                encoding="utf-8")
        with index.open("a", encoding="utf-8") as f:
            f.write(f"| {self.date} | {self.membre} | {self.sujet} | {verdict} | "
                    f"`{self.commit.split()[0]}` | [fiche]({self.dossier.name}/fiche.md) |\n")


def _module(chemin: str) -> str:
    p = pathlib.Path(chemin).resolve()
    try:
        rel = p.relative_to(RACINE_DEPOT).with_suffix("")
        return ".".join(rel.parts)
    except ValueError:
        return chemin


def _quote(a: str) -> str:
    return f'"{a}"' if (" " in a or not a) else a
