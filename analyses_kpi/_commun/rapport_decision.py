"""Rapport de décision : une section par analyse, de quoi trancher en groupe.

    python -m analyses_kpi._commun.rapport_decision
    → analyses_kpi/rapport_decision.md et analyses_kpi/rapport_decision.pdf (fichiers générés)
      (régénère aussi analyses_kpi/visualisation.pdf, dont il cite les figures et les pages)

Sources, lues comme visualisation.py (toutes les branches kpi/* par git, plus le
répertoire de travail de la branche courante) :
- FAITS, extraits automatiquement : fiche.md de chaque analyse (question, données lues,
  paramètres, tous les chiffres, verdict proposé et ses raisons, limites) et ses CSV
  (taux de feux par classe et tableaux agrégés) ; numéros de figure et pages de
  visualisation.pdf ; critères communs (_commun/criteres.py) évalués un par un.
- INTERPRÉTATION, écrite à la main par analyse dans analyses_kpi/<kpi>/decision/<dossier>.md
  (sur la branche du sous-KPI), sections « ## » : Hypothèse et question ; Ce que montrent
  les chiffres et les graphiques ; Leviers de décision ; Recommandation ; Réserves ;
  Questions à trancher ; Décision à prendre (synthèse) ; Recommandation (synthèse).
- Points transversaux et recommandations d'ensemble : analyses_kpi/decision_transversale.md
  (base), sections « ## Points transversaux » et « ## Recommandations d'ensemble ».

Rien n'est recopié à la main : dans les textes, les chiffres et les figures sont cités par
des balises remplacées à partir des fiches, et une balise inconnue arrête le script :
    {{rho_spearman}}                          chiffre de la fiche de l'analyse
    {{<dossier>:rho_spearman}}                chiffre de la fiche d'une autre analyse
    {{taux:3}}                                taux de la classe 3, « X feux pour 10 000 … »
    {{csv:<fichier.csv>:<ligne>:<colonne>}}   cellule d'un CSV de l'analyse (1re colonne = clé)
    {{fig:<fichier.png>}} ou {{fig:<dossier>/<fichier.png>}}   « Figure n.m (p. P) »
    {{…|%}}                                   proportion (0-1) affichée en pourcentage
Les recommandations sont toujours présentées à part, avec la mention « Proposition, à
valider en groupe ».
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import re
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

from analyses_kpi._commun import criteres  # noqa: E402
from analyses_kpi._commun import visualisation as V  # noqa: E402
from analyses_kpi._commun.fiche import RACINE_KPI  # noqa: E402

UNITE = {"meteo_des_forets": "communes-jours", "fwi": "communes-jours"}   # sinon communes-saisons
PROPOSITION = "Proposition, à valider en groupe"
SAUT = "<!-- page -->"

COMMENT_LIRE = [
    ("rho (rho_spearman)", "Mesure si les communes (ou les jours) où le KPI est haut sont aussi celles où il y a "
     "plus de feux, de −1 à +1.", "Positif et stable : le lien va dans le sens attendu. Au grain commune × jour, il "
     "reste toujours petit (0,02) car presque tous les commune-jours ont 0 feu : c'est son signe et sa stabilité "
     "qui comptent.", "Proche de 0 ou de signe changeant : pas de lien."),
    ("p-value", "Probabilité d'obtenir un lien aussi fort par pur hasard (test par permutation).",
     "Moins de 0,05 : le lien n'est probablement pas dû au hasard.",
     "0,05 ou plus : le lien peut être un hasard. Attention : des jours qui se suivent se ressemblent, la p-value "
     "est alors trop optimiste."),
    ("rapport entre classes extrêmes", "Taux de feux de la classe la plus exposée divisé par celui de la moins "
     "exposée.", "1,5 ou plus : la classe haute a au moins 50 % de feux en plus (critère « retenu »).",
     "Moins de 1,2 : écart trop faible pour peser dans un indice (critère « rejeté »)."),
    ("monotonie", "Part des marches d'une classe à la suivante où le taux monte (1 = escalier parfait).",
     "0,75 ou plus : le taux monte presque à chaque classe.", "Moins de 0,75 : le taux monte et descend, "
     "le lien n'est pas régulier."),
    ("sens par département", "Le même calcul fait séparément en Gironde (33), dans les Landes (40) et en "
     "Lot-et-Garonne (47).", "Même sens dans au moins 2 départements sur 3.",
     "Sens opposé dans 2 départements : le lien moyen cache des situations contraires."),
    ("effectif minimal", "Nombre de lignes de la plus petite classe.", "10 ou plus.",
     "Moins de 10 : la classe est trop petite pour conclure, verdict plafonné à « à creuser »."),
    ("grain département × jour", "Le même test refait sur un département-jour par ligne, quand le KPI est "
     "départemental (Météo des forêts) : toutes les communes d'un département ont alors la même valeur.",
     "Le lien tient aussi à ce grain, avec au moins 10 département-jours par classe.",
     "Le lien disparaît ou une classe compte moins de 10 département-jours : la conclusion commune × jour "
     "surestime la preuve."),
]


# ------------------------------------------------------------------ lecture
def _sections(texte: str) -> dict[str, str]:
    out, cle = {}, None
    for l in (texte or "").splitlines():
        m = re.match(r"^## (.+?)\s*$", l)
        if m:
            cle = m.group(1)
            out[cle] = []
        elif cle:
            out[cle].append(l)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def _raisons(fiche: str) -> list[str]:
    m = re.search(r"Verdict proposé par les critères communs : \*\*.+?\*\* \((.*)\)\s*$", fiche, re.M)
    return [r.strip() for r in m.group(1).split(" ; ")] if m else []


def _limites(fiche: str) -> list[str]:
    m = re.search(r"## Limites\s*(.*)$", fiche, re.S)
    return [l[2:].strip() for l in (m.group(1) if m else "").splitlines() if l.startswith("- ")]


def _donnees(fiche: str) -> tuple[str, str]:
    m = re.search(r"## Données lues\s*(.*?)\n## ", fiche, re.S)
    p = re.search(r"^Paramètres : (.*)$", fiche, re.M)
    c = re.search(r"```bash\s*(.*?)\s*```", fiche, re.S)
    return (m.group(1).strip() if m else ""), (p.group(1) if p else "") + (f"\n\nCommande : `{c.group(1)}`" if c else "")


def _csvs(a: V.Analyse) -> dict[str, pd.DataFrame]:
    out = {}
    for nom in re.findall(r"- \[`(.+?\.csv)`\]", a.fiche):
        brut = a.source.lire(f"analyses_kpi/{a.kpi}/analyses/{a.dossier}/{nom}")
        if brut:
            out[nom] = pd.read_csv(io.StringIO(brut), dtype={0: str})
    return out


def _table_taux(csvs: dict) -> tuple[str, pd.DataFrame] | tuple[None, None]:
    for nom, df in csvs.items():
        if {"classe", "lignes", "feux", "taux"} <= set(df.columns):
            return nom, df
    return None, None


def _f(x, d=3) -> str:
    """Nombre en français."""
    if isinstance(x, str):
        try:
            x = float(x)
        except ValueError:
            return x
    if x != x:
        return "–"
    if x == float("inf"):
        return "infini"
    if float(x).is_integer() and abs(x) >= 1:
        return f"{int(x):,}".replace(",", " ")
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",").rstrip("0").rstrip(",")


# ------------------------------------------------------------------ balises
class Balises:
    def __init__(self, analyses: dict, figures: list[dict]):
        self.analyses, self.figures = analyses, figures   # dossier → dict(a, ch, csvs, unite)

    def fig(self, dossier: str, fichier: str) -> str:
        for f in self.figures:
            if f["dossier"] == dossier and f["fichier"] == fichier:
                return f"Figure {f['numero']} (p. {f['page']})"
        raise KeyError(f"figure absente de visualisation.pdf : {dossier}/{fichier}")

    def remplacer(self, texte: str, dossier: str | None) -> str:
        def un(m):
            b, _, filtre = m.group(1).strip().partition("|")
            v = brut(b)
            if filtre == "%":
                return f"{_f(100 * float(v), 1)} %"
            if filtre:
                raise KeyError(f"filtre inconnu : {filtre}")
            return _f(v)

        def brut(b):
            if b.startswith("fig:"):
                ref = b[4:]
                d, f = ref.rsplit("/", 1) if "/" in ref else (dossier, ref)
                return self.fig(d, f)
            if b.startswith("taux:"):
                info = self.analyses[dossier]
                t = info["taux"]
                ligne = t[t["classe"].astype(str) == b[5:]]
                if ligne.empty:
                    raise KeyError(f"classe {b[5:]} absente du taux de {dossier}")
                return f"{_f(float(ligne['taux'].iloc[0]) * 1e4, 1)} feux pour 10 000 {info['unite']}"
            if b.startswith("csv:"):
                _, nom, cle, col = b.split(":", 3)
                df = self.analyses[dossier]["csvs"][nom]
                ligne = df[df.iloc[:, 0].astype(str) == cle]
                if ligne.empty or col not in df.columns:
                    raise KeyError(f"cellule absente : {dossier}/{nom} [{cle}, {col}]")
                return ligne[col].iloc[0]
            d, cle = b.split(":", 1) if ":" in b else (dossier, b)
            ch = self.analyses[d]["ch"]
            if cle not in ch:
                raise KeyError(f"chiffre absent de la fiche {d} : {cle}")
            return ch[cle]
        return re.sub(r"\{\{(.+?)\}\}", un, texte or "")


# ------------------------------------------------------------------ critères
def critere_par_critere(ch: dict) -> list[list[str]]:
    s = criteres.SEUILS
    lignes = []

    def v(k):
        try:
            return float(ch[k])
        except (KeyError, ValueError):
            return float("nan")
    p, rap, mono, eff, rho = v("p_value"), v("rapport_classe_extreme"), v("monotonie"), \
        v("effectif_min_classe"), v("rho_spearman")
    deps = {k.removeprefix("rho_dep_"): float(w) for k, w in ch.items() if k.startswith("rho_dep_")}
    lignes.append(["p-value < 0,05", _f(p, 4), "passe" if p < s["p_value_max"] else "échoue (→ rejeté)"])
    lignes.append(["rapport ≥ 1,2 (sinon rejeté)", _f(rap, 2), "passe" if rap >= s["rapport_rejet_max"] else "échoue (→ rejeté)"])
    lignes.append(["rapport ≥ 1,5 (pour retenu)", _f(rap, 2), "passe" if rap >= s["rapport_retenu_min"] else "échoue (→ au mieux à creuser)"])
    lignes.append(["monotonie ≥ 0,75 (pour retenu)", _f(mono, 2), "passe" if mono >= s["monotonie_min"] else "échoue (→ au mieux à creuser)"])
    if deps:
        meme = sum((r > 0) == (rho > 0) for r in deps.values())
        lignes.append(["même sens dans ≥ 2 départements sur 3",
                       ", ".join(f"{d} : {_f(r)}" for d, r in deps.items()),
                       "passe" if meme / len(deps) >= s["part_groupes_min"] else "échoue (→ au mieux à creuser)"])
    lignes.append(["effectif de chaque classe ≥ 10", _f(eff), "passe" if eff >= s["effectif_classe_min"] else "échoue (→ au mieux à creuser)"])
    return lignes


# ------------------------------------------------------------------ markdown
def _tableau(entetes: list[str], lignes: list[list]) -> str:
    esc = lambda x: str(x).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    out = ["| " + " | ".join(entetes) + " |", "| " + " | ".join("---" for _ in entetes) + " |"]
    out += ["| " + " | ".join(esc(c) for c in l) + " |" for l in lignes]
    return "\n".join(out)


def _encadre(titre: str, texte: str) -> str:
    corps = [f"> **{titre}** · _{PROPOSITION}_", ">"]
    corps += [f"> {l}" if l else ">" for l in texte.splitlines()]
    return "\n".join(corps)


def construire() -> tuple[str, list[dict]]:
    figures = V.generer(str(RACINE_KPI / "visualisation.pdf"))
    c = V.contenu()
    infos, ordre = {}, []
    for n, (kpi, lib) in enumerate(V.ORDRE.items(), 1):
        s, readme, lst = c[kpi]
        for a in lst:
            a.kpi = kpi
            csvs = _csvs(a)
            nom_t, t = _table_taux(csvs)
            dec = s.lire(f"analyses_kpi/{kpi}/decision/{a.dossier}.md") if s else None
            infos[a.dossier] = {"a": a, "kpi": kpi, "lib": lib, "n": n, "readme": readme,
                                "ch": V._chiffres(a.fiche), "csvs": csvs, "nom_taux": nom_t, "taux": t,
                                "unite": UNITE.get(kpi, "communes-saisons"), "dec": _sections(dec or ""),
                                "dec_existe": dec is not None}
            ordre.append(a.dossier)
    B = Balises(infos, figures)
    figs = lambda d: [f for f in figures if f["dossier"] == d]  # noqa: E731
    commit = V._git("rev-parse", "--short", "HEAD") or "?"
    md = [f"# Rapport de décision · validation des sous-KPI", "",
          f"Généré le {dt.datetime.now():%d/%m/%Y à %H:%M} par `python -m analyses_kpi._commun.rapport_decision` "
          f"(commit {commit}). Aucun verdict n'a encore été confirmé : chaque analyse porte le verdict "
          "**proposé** par les critères communs, « pas encore relu ». Les figures citées renvoient à "
          "`analyses_kpi/visualisation.pdf` (numéro de figure et page). Les recommandations sont des "
          f"propositions, présentées à part avec la mention « {PROPOSITION} ».", "", SAUT, "",
          "## Comment lire ce rapport", "",
          "Chaque analyse découpe le KPI en classes (quintiles, ou niveaux pour la Météo des forêts) et "
          "compare le taux de feux d'une classe à l'autre. Le taux est donné en clair : « X feux pour 10 000 "
          "communes-jours » (ou communes-saisons) veut dire que, sur 10 000 couples commune × jour de cette "
          "classe, on a compté X départs de feu en moyenne.", "",
          _tableau(["Mesure", "Ce que c'est", "Bonne valeur", "Mauvaise valeur"], COMMENT_LIRE), "",
          "Verdicts proposés : **retenu** si tous les critères passent ; **rejeté** si p-value ≥ 0,05 ou "
          "rapport < 1,2 ; **à creuser** dans les autres cas. Certains sous-KPI durcissent ces critères "
          "(indiqué dans leur section).", "", SAUT, "",
          "## Tableau de synthèse", ""]
    synth = []
    for d in ordre:
        i = infos[d]
        ch = i["ch"]
        cles = "rho " + _f(ch.get("rho_spearman")) + " ; p " + _f(ch.get("p_value"), 4) + " ; rapport " + \
            _f(ch.get("rapport_classe_extreme"), 2) + " ; monotonie " + _f(ch.get("monotonie"), 2)
        propose = V.verdict(i["a"].fiche)[1]
        synth.append([f"{i['n']}. {i['lib']} · `{d}`", propose, cles,
                      B.remplacer(i["dec"].get("Décision à prendre (synthèse)", "_à rédiger_"), d),
                      B.remplacer(i["dec"].get("Recommandation (synthèse)", "_à rédiger_"), d)
                      + f" ({PROPOSITION.lower()})",
                      ", ".join(f"{f['numero']} (p. {f['page']})" for f in figs(d))])
    for kpi, lib in V.ORDRE.items():
        if not c[kpi][2]:
            synth.append([f"{list(V.ORDRE).index(kpi) + 1}. {lib}", "pas encore analysé", "–", "–", "–", "–"])
    md += [_tableau(["Sous-KPI · analyse", "Verdict proposé", "Chiffres clés", "Décision à prendre",
                     "Recommandation", "Figures (visualisation.pdf)"], synth), ""]

    for d in ordre:
        i = infos[d]
        a, ch, dec = i["a"], i["ch"], i["dec"]
        q = re.search(r"## Question posée\s*(.*?)\s*## ", a.fiche, re.S)
        md += [SAUT, "", f"## {i['n']}. {i['lib']} · analyse `{d}`", "",
               f"Fiche : `analyses_kpi/{i['kpi']}/analyses/{d}/fiche.md` (branche {a.source.branche}, "
               f"commit {a.source.commit}). Verdict proposé par les critères : **{V.verdict(a.fiche)[1]}**, "
               "pas encore relu.", ""]
        if not i["dec_existe"]:
            md += [f"_Interprétation pas encore rédigée (`analyses_kpi/{i['kpi']}/decision/{d}.md`)._", ""]
        md += ["### 1. Hypothèse et question", "", B.remplacer(dec.get("Hypothèse et question", ""), d), "",
               f"- Hypothèse du README : {V.hypothese(i['readme'])}",
               f"- Question posée (fiche) : {q.group(1).strip() if q else '?'}", ""]
        tables, params = _donnees(a.fiche)
        md += ["### 2. Données utilisées et période", "", B.remplacer(dec.get("Données et période", ""), d), "",
               tables, "", f"Paramètres : {params}", ""]
        md += ["### 3. Statistiques (toutes celles de la fiche)", "",
               _tableau(["Mesure", "Valeur"], [[k, _f(v, 4)] for k, v in ch.items()]), ""]
        if i["taux"] is not None:
            t = i["taux"]
            expo = "exposition" in t.columns and not (t["exposition"] == t["lignes"]).all()
            md += [f"Taux de feux par classe (`{i['nom_taux']}`) :", "",
                   _tableau(["Classe", "KPI de … à …", "Lignes"] + (["Exposition"] if expo else []) +
                            ["Feux", "Part des feux", f"Feux pour 10 000 {i['unite']}"],
                            [[r["classe"], f"{_f(r['kpi_min'])} – {_f(r['kpi_max'])}", _f(r["lignes"])]
                             + ([_f(r["exposition"])] if expo else [])
                             + [_f(r["feux"]), f"{_f(100 * r['part_feux'], 1)} %", _f(1e4 * r["taux"], 1)]
                             for _, r in t.iterrows()]), ""]
        for nom, df in i["csvs"].items():
            if nom == i["nom_taux"]:
                continue
            md += [f"Tableau `{nom}` :", "",
                   _tableau(list(df.columns), [[_f(x, 4) if not isinstance(x, str) else x for x in r]
                                               for r in df.itertuples(index=False)]), ""]
        md += ["### 4. Ce que montrent les chiffres et les graphiques", "",
               B.remplacer(dec.get("Ce que montrent les chiffres et les graphiques", "_à rédiger_"), d), ""]
        md += ["### 5. Verdict proposé, critère par critère", "",
               _tableau(["Critère commun", "Valeur", "Résultat"], critere_par_critere(ch)), "",
               "Raisons écrites dans la fiche (critères communs, critères propres du README et contrôles "
               "de robustesse) :", ""] + [f"- {r}" for r in _raisons(a.fiche)] + [""]
        md += ["### 6. Leviers de décision", "",
               B.remplacer(dec.get("Leviers de décision", "_à rédiger_"), d), ""]
        md += ["### 7. Recommandation", "",
               _encadre("Recommandation", B.remplacer(dec.get("Recommandation", "_à rédiger_"), d)), ""]
        md += ["### 8. Réserves et pièges", "", B.remplacer(dec.get("Réserves", ""), d), "",
               "Limites notées dans la fiche :", ""] + [f"- {l}" for l in _limites(a.fiche)] + [""]
        md += ["### 9. Questions à trancher en groupe", "",
               B.remplacer(dec.get("Questions à trancher", "_à rédiger_"), d), ""]
        md += ["### 10. Références dans visualisation.pdf", "",
               _tableau(["Figure", "Page", "Légende", "Fichier"],
                        [[f["numero"], f["page"], f["legende"], f["fichier"]] for f in figs(d)]), ""]

    trans = _sections(_transversale())
    md += [SAUT, "", "## Points transversaux", "",
           B.remplacer(trans.get("Points transversaux", "_À rédiger quand toutes les analyses seront faites._"), None),
           "", SAUT, "", "## Recommandations d'ensemble", "",
           _encadre("Recommandations d'ensemble",
                    B.remplacer(trans.get("Recommandations d'ensemble",
                                          "_À rédiger quand toutes les analyses seront faites._"), None)), ""]
    return "\n".join(md), figures


def _transversale() -> str:
    p = RACINE_KPI / "decision_transversale.md"
    if p.exists():
        return p.read_text(encoding="utf-8")
    return V._git("show", "feat/protocole-validation-kpi:analyses_kpi/decision_transversale.md") or ""


# ------------------------------------------------------------------ PDF
def _nu(t: str) -> str:
    return re.sub(r"\*\*|`|(?<!\w)_(?=\S)|(?<=\S)_(?!\w)", "", t).replace("\\|", "|")


def pdf_depuis_md(md: str, sortie):
    pied = f"rapport de décision · {dt.datetime.now():%d/%m/%Y %H:%M}"
    doc = V.Document(PdfPages(sortie), pied)
    st = {"h1": (16, "bold", 62, "#111827"), "h2": (13, "bold", 78, "#111827"), "h3": (10.5, "bold", 95, "#C2410C"),
          "p": (8.5, "normal", 118, "#111827"), "li": (8.5, "normal", 112, "#111827"),
          "q": (8.5, "normal", 108, "#78350F"), "mono": (6.6, "normal", 150, "#111827")}
    etat = {"fig": None, "y": 0.0}

    def nouvelle():
        if etat["fig"] is not None:
            doc.sauver(etat["fig"])
        etat["fig"], etat["y"] = plt.figure(figsize=V.A4), 0.955

    def ecrire(t: str, style: str, retrait=0.0, famille="sans-serif"):
        taille, poids, larg, coul = st[style]
        for l in (textwrap.wrap(t, larg) if style != "mono" else [t]) or [""]:
            if etat["y"] < 0.06:
                nouvelle()
            etat["fig"].text(0.06 + retrait, etat["y"], l, fontsize=taille, fontweight=poids, color=coul,
                             va="top", family=famille)
            etat["y"] -= taille / 11.69 / 72 * 1.45

    def tableau(lignes: list[list[str]]):
        lignes = [[_nu(c) for c in l] for l in lignes]
        larg = [max(len(l[j]) for l in lignes) for j in range(len(lignes[0]))]
        if sum(larg) + 3 * len(larg) <= 150:
            for k, l in enumerate(lignes):
                ecrire(" | ".join(c.ljust(w) for c, w in zip(l, larg)), "mono", famille="monospace")
                if k == 0:
                    ecrire("-+-".join("-" * w for w in larg), "mono", famille="monospace")
        else:   # tableau trop large : une fiche par ligne
            for l in lignes[1:]:
                ecrire("• " + l[0], "li")
                for h, c in zip(lignes[0][1:], l[1:]):
                    ecrire(f"{h} : {c}", "li", retrait=0.025)
                etat["y"] -= 0.004
        etat["y"] -= 0.006

    nouvelle()
    bloc, para = [], []

    def vider_para():
        if para:
            ecrire(_nu(" ".join(para)), "p")
            etat["y"] -= 0.005
            para.clear()

    for l in md.splitlines() + [""]:
        if l.startswith("|"):
            vider_para()
            if not re.match(r"^\|\s*-", l):
                bloc.append([c.strip() for c in re.split(r"(?<!\\)\|", l.strip())[1:-1]])
            continue
        if bloc:
            tableau(bloc)
            bloc = []
        if l.strip() == SAUT:
            vider_para()
            if etat["y"] < 0.95:
                nouvelle()
        elif l.startswith("# "):
            vider_para(); ecrire(_nu(l[2:]), "h1"); etat["y"] -= 0.01  # noqa: E702
        elif l.startswith("## "):
            vider_para(); etat["y"] -= 0.006; ecrire(_nu(l[3:]), "h2"); etat["y"] -= 0.006  # noqa: E702
        elif l.startswith("### "):
            vider_para(); etat["y"] -= 0.004; ecrire(_nu(l[4:]), "h3")  # noqa: E702
        elif l.startswith(">"):
            vider_para(); ecrire("┃ " + _nu(l[1:].strip()), "q", retrait=0.01)  # noqa: E702
        elif re.match(r"^\s*[-*] ", l):
            vider_para(); ecrire("• " + _nu(re.sub(r"^\s*[-*] ", "", l)), "li", retrait=0.012)  # noqa: E702
        elif re.match(r"^\s*\d+\. ", l):
            vider_para(); ecrire(_nu(l.strip()), "li", retrait=0.012)  # noqa: E702
        elif not l.strip():
            vider_para()
        else:
            para.append(l.strip())
    doc.sauver(etat["fig"])
    doc.pdf.close()
    return doc.page


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.parse_args(argv)
    md, figures = construire()
    (RACINE_KPI / "rapport_decision.md").write_text(md, encoding="utf-8")
    pages = pdf_depuis_md(md, str(RACINE_KPI / "rapport_decision.pdf"))
    print(f"[rapport] analyses_kpi/rapport_decision.md, analyses_kpi/rapport_decision.pdf ({pages} pages) ; "
          f"visualisation.pdf : {len(figures)} figures")


if __name__ == "__main__":
    from scripts.config import console_utf8

    console_utf8()
    main()
