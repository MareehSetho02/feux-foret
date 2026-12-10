"""Calcul des indicateurs et de l'indicateur de causalité.

1. Indicateur Météo des forêts (P3.1) : répartition des niveaux, révisions J1/J2,
   fréquence des feux par niveau.
2. Cause et degré de certitude (P1.2).
3. Indicateur de causalité par commune : il relie les départs de feu de chaque
   commune à quatre familles de facteurs :
      combustible (P3.2) · routes et trafic (P4.5) · tourisme et population (P4.2) ·
      antécédents de malveillance (P4.9)
   Méthode : régression de Poisson sur commune × saison (nombre de feux de juin
   à septembre), entraînée sur 2011-2019 et testée de 2020 à la dernière saison
   BDIFF publiée (validation
   temporelle : jamais de saison future dans l'apprentissage). On en tire :
      - l'apport de chaque famille (perte de pouvoir explicatif quand on la retire) ;
      - une matrice facteurs × causes (un modèle par type de cause) ;
      - l'indice de causalité de la saison à venir par commune (0-1), classe 1 à 5,
        avec un sous-indice par famille.
   C'est une association statistique, pas une preuve de causalité : le terme
   « causalité » désigne ici le lien entre facteurs et causes déclarées.
4. Évaluation de règles de déclenchement MDF × classe de causalité sur les
   saisons où MDF et BDIFF coexistent (déduites de la donnée).
   Aucune année de fin n'est fixée en dur : elle vient de la donnée (D-CONSO-120).

Sorties : tables gold_indice_causalite, gold_evaluation_regles (entrepôt +
Parquet) et rapport docs/resultats/indicateurs.md.

Usage : python -m scripts.analysis.indicateurs
"""
from __future__ import annotations

import datetime as dt

import numpy as np
from sklearn.linear_model import PoissonRegressor
from sklearn.preprocessing import StandardScaler

from scripts import meta
from scripts.config import GOLD, RESULTATS, connect, console_utf8

FAMILLES = {
    "combustible": ["l_surface_foret", "part_coniferes", "l_surface_lande", "part_sans_couvert"],
    "routes_trafic": ["l_km_routes_foret", "l_km_chemins_foret", "l_vehicules_km"],
    "tourisme_population": ["l_capacite_touristique", "l_taux_touristique", "l_population"],
    "malveillance": ["l_malveillance_5", "l_malveillance_10"],
}
CONTROLES = ["dep_40", "dep_47"]          # effets fixes département (pas un facteur)
FEATURES = [c for cols in FAMILLES.values() for c in cols] + CONTROLES
TRAIN = (2011, 2019)                      # 5 saisons d'antécédents disponibles dès 2011
TEST_DEBUT = 2020
P: dict = {}                              # période déduite de la donnée, rempli par periode()
CIBLES = {
    "toutes causes": "nb_feux",
    "humaines": "nb_feux_humains",
    "malveillance": "nb_malveillance",
    "accidentelle": "nb_accidentels",
    "involontaire (particulier)": "nb_involontaires_particulier",
    "naturelle": "nb_feux_naturels",
}

FRAME_SQL = """
SELECT s.code_insee, s.num_dep, s.saison, s.saison_non_publiee,
       s.nb_feux, s.nb_feux_humains, s.nb_malveillance, s.nb_accidentels,
       s.nb_involontaires_particulier, s.nb_feux_naturels,
       coalesce(s.feux_5_saisons_prec, 0)               AS feux_5,
       ln(1 + k.surface_foret_ha)                      AS l_surface_foret,
       coalesce(k.part_coniferes, 0)                    AS part_coniferes,
       ln(1 + k.surface_lande_ha)                       AS l_surface_lande,
       coalesce(k.part_sans_couvert, 0)                 AS part_sans_couvert,
       ln(1 + r.km_routes_foret)                        AS l_km_routes_foret,
       ln(1 + r.km_chemins_foret)                       AS l_km_chemins_foret,
       ln(1 + r.vehicules_km_jour_foret)                AS l_vehicules_km,
       ln(1 + t.capacite_touristique_lits)              AS l_capacite_touristique,
       ln(1 + coalesce(t.taux_fonction_touristique, 0)) AS l_taux_touristique,
       ln(1 + t.population_2026)                        AS l_population,
       ln(1 + coalesce(s.malveillance_5_saisons_prec, 0))  AS l_malveillance_5,
       ln(1 + coalesce(s.malveillance_10_saisons_prec, 0)) AS l_malveillance_10,
       (s.num_dep = '40')::INT AS dep_40, (s.num_dep = '47')::INT AS dep_47
FROM gold_commune_saison s
-- combustible daté par saison (D-CONSO-123) : forêt sur pied au 1er juin de la saison,
-- sans fuite du futur. La ligne de la saison en cours non publiée porte le score de la
-- saison suivante : sa forêt est celle du 1er juin de cette saison du score.
JOIN gold_commune_combustible_saison k
  ON k.code_insee = s.code_insee
 AND k.saison = CASE WHEN s.saison_non_publiee THEN s.saison + 1 ELSE s.saison END
JOIN gold_commune_route r ON r.code_insee = s.code_insee
JOIN gold_commune_tourisme t ON t.code_insee = s.code_insee
WHERE s.saison >= 2011
ORDER BY s.code_insee, s.saison
"""


# ----------------------------------------------------------------- utilitaires
def _cols(con, sql):
    rel = con.sql(sql)
    names = rel.columns
    rows = rel.fetchall()
    return {n: np.array([r[i] for r in rows]) for i, n in enumerate(names)}


def _d2(y, mu):
    """Part de déviance de Poisson expliquée (D², 1 = parfait, 0 = moyenne)."""
    y, mu = np.asarray(y, float), np.clip(np.asarray(mu, float), 1e-9, None)
    def dev(m):
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(y > 0, y * np.log(y / m), 0.0)
        return 2 * np.sum(t - (y - m))
    return 1 - dev(mu) / dev(np.full_like(y, y.mean()))


def _part_top(y, score, groups, q=0.2):
    """Part des feux tombés dans les q % de communes les mieux classées, saison par saison."""
    hit = tot = 0
    for g in np.unique(groups):
        m = groups == g
        k = max(1, int(round(q * m.sum())))
        top = np.argsort(-score[m], kind="stable")[:k]
        hit += y[m][top].sum()
        tot += y[m].sum()
    return hit / tot if tot else float("nan")


def _rank01(x):
    """Rang normalisé 0-1 (ex aequo : rang moyen)."""
    order = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[order] = np.arange(len(x))
    # ex aequo
    _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    sums = np.bincount(inv, weights=r)
    return (sums / cnt)[inv] / max(len(x) - 1, 1)


def _fit(X, y, alpha=1e-3):
    sc = StandardScaler().fit(X)
    m = PoissonRegressor(alpha=alpha, max_iter=1000).fit(sc.transform(X), y)
    return sc, m


def _predict(sc, m, X):
    return m.predict(sc.transform(X))


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def periode(con) -> dict:
    """Fin de période tirée de la donnée : dernière saison BDIFF publiée, saisons MDF."""
    der = con.sql("SELECT max(saison) FROM gold_commune_saison WHERE NOT saison_non_publiee").fetchall()[0][0]
    prem = con.sql("SELECT min(saison) FROM gold_commune_saison").fetchall()[0][0]
    mdf = [r[0] for r in con.sql("""SELECT DISTINCT saison FROM gold_mdf_jour WHERE niveau_j1 IS NOT NULL
                                    ORDER BY 1""").fetchall()]
    cible = con.sql("SELECT max(saison) FROM gold_commune_saison").fetchall()[0][0]
    return {"premiere": int(prem), "derniere": int(der), "cible": int(cible) + 1,
            "mdf": mdf, "eval": [a for a in mdf if a <= der]}


def _annees(xs) -> str:
    xs = [str(x) for x in xs]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " et " + xs[-1]


def _fmt(x, d=2):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.{d}f}".replace(",", " ")


# ------------------------------------------------------------- 1. MDF (P3.1)
def section_mdf(con):
    rep = con.sql("""
        SELECT num_dep, saison,
               count(*) FILTER (niveau_j1 = 1), count(*) FILTER (niveau_j1 = 2),
               count(*) FILTER (niveau_j1 = 3), count(*) FILTER (niveau_j1 = 4),
               count(niveau_j1),
               round(100 * avg((revision <> 0)::INT), 1)
        FROM gold_mdf_jour WHERE niveau_j1 IS NOT NULL
        GROUP BY ALL ORDER BY 1, 2
    """).fetchall()
    taux = con.sql("""
        SELECT niveau_j1, count(*) AS commune_jours, sum(nb_feux) AS feux,
               round(1000 * sum(nb_feux) / count(*), 2) AS feux_pour_1000
        FROM gold_commune_jour WHERE num_dep = '33' GROUP BY 1 ORDER BY 1
    """).fetchall()
    return "\n\n".join([
        "## 1. Indicateur Météo des forêts (P3.1)",
        f"Source : archives Météo des forêts {P['mdf'][0]}-{P['mdf'][-1]} (data.gouv.fr). Table : `gold_mdf_jour` "
        "(département × date de validité ; niveau J1, niveau J2 émis la veille, révision).",
        "### 1.1. Jours par niveau J1",
        _table(["Dép.", "Saison", "Niv. 1", "Niv. 2", "Niv. 3", "Niv. 4", "Jours",
                "% de jours où J1 ≠ J2 de la veille"], rep),
        f"### 1.2. Fréquence des feux selon le niveau J1 (Gironde, saisons {_annees(P['eval'])})",
        "Grain commune × jour (`gold_commune_jour`). C'est la mesure de base de tout seuil : "
        "plus le niveau est élevé, plus la fréquence doit l'être.",
        _table(["Niveau J1", "Communes-jours", "Feux", "Feux pour 1 000 communes-jours"], taux),
    ])


# -------------------------------------------------------- 2. causes (P1.2)
def section_causes(con):
    rows = con.sql("""
        SELECT *, round(100 * n / sum(n) OVER (PARTITION BY num_dep), 1) AS pct FROM (
            SELECT num_dep, nature, famille_causalite, count(*) AS n
            FROM gold_feu_cause WHERE en_saison GROUP BY ALL
        ) ORDER BY 1, n DESC, nature
    """).fetchall()
    cert = con.sql("""
        SELECT num_dep, certitude_cause, certitude_libelle, count(*) FROM gold_feu_cause
        GROUP BY ALL ORDER BY 1, 2 DESC
    """).fetchall()
    evol = con.sql("""
        SELECT annee, round(100 * avg((certitude_cause >= 2)::INT), 1)
        FROM gold_feu_cause WHERE num_dep = '33' GROUP BY 1 ORDER BY 1
    """).fetchall()
    return "\n\n".join([
        "## 2. Cause de chaque feu et degré de certitude (P1.2)",
        "Table : `gold_feu_cause` (une ligne par feu). La BDIFF publique n'a **pas** de champ "
        "de certitude : le degré est un proxy à 3 niveaux (3 = cause déclarée sur une fiche "
        "valide, 2 = cause déclarée sur une fiche « partielle ou non valide », 1 = inconnue). "
        "La famille de causalité relie chaque cause déclarée à la famille de facteurs qui "
        "peut l'expliquer (définitions officielles de la BDIFF).",
        f"### 2.1. Causes des feux de saison (juin à septembre, {P['premiere']}-{P['derniere']})",
        _table(["Dép.", "Cause", "Famille de causalité", "Feux", "%"], rows),
        "### 2.2. Degré de certitude (toute l'année)",
        _table(["Dép.", "Degré", "Libellé", "Feux"], cert),
        "### 2.3. Gironde : part des feux dont la cause est connue, par année (%)",
        _table(["Année", "% cause connue"], evol),
    ])


# --------------------------------------------- 3. indicateur de causalité
def section_causalite(con):
    d = _cols(con, FRAME_SQL)
    X = np.column_stack([d[f].astype(float) for f in FEATURES])
    X = np.nan_to_num(X)
    saison = d["saison"].astype(int)
    publie = ~d["saison_non_publiee"].astype(bool)
    tr = publie & (saison >= TRAIN[0]) & (saison <= TRAIN[1])
    te = publie & (saison >= TEST_DEBUT) & (saison <= P["derniere"])
    y = d["nb_feux"].astype(float)

    # 3.1 performance et apport de chaque famille
    sc, m = _fit(X[tr], y[tr])
    mu_te = _predict(sc, m, X[te])
    d2_full = _d2(y[te], mu_te)
    # référence naïve : feux des 5 saisons précédentes
    feux5 = d["feux_5"].astype(float)
    top_model = _part_top(y[te], mu_te, saison[te])
    top_hist = _part_top(y[te], feux5[te] + 1e-6 * mu_te, saison[te])
    perf = [
        ("Modèle complet (4 familles)", _fmt(d2_full, 3), _fmt(100 * top_model, 1)),
        ("Référence : feux des 5 saisons précédentes", "—", _fmt(100 * top_hist, 1)),
    ]
    apports = []
    for fam, cols in FAMILLES.items():
        keep = [i for i, f in enumerate(FEATURES) if f not in cols]
        s2, m2 = _fit(X[tr][:, keep], y[tr])
        d2_sans = _d2(y[te], _predict(s2, m2, X[te][:, keep]))
        only = [i for i, f in enumerate(FEATURES) if f in cols or f in CONTROLES]
        s3, m3 = _fit(X[tr][:, only], y[tr])
        d2_seule = _d2(y[te], _predict(s3, m3, X[te][:, only]))
        apports.append((fam, _fmt(d2_seule, 3), _fmt(d2_full - d2_sans, 3)))

    # 3.2 matrice facteurs × causes : rapport de taux pour +1 écart-type
    noms = [f for f in FEATURES if f not in CONTROLES]
    idx = [FEATURES.index(f) for f in noms]
    matrice = {}
    for lib, col in CIBLES.items():
        yc = d[col].astype(float)
        scc, mc = _fit(X[tr | te], yc[tr | te])
        matrice[lib] = np.exp(mc.coef_[idx])
    mat_rows = [[f] + [_fmt(matrice[c][i], 2) for c in CIBLES] for i, f in enumerate(noms)]

    # 3.3 indice de la saison à venir : réentraînement sur toutes les saisons publiées,
    # prévision sur la dernière ligne commune × saison (antécédents = 5 saisons précédentes).
    allp = publie & (saison >= TRAIN[0])
    scf, mf = _fit(X[allp], y[allp])
    cible = saison == int(saison.max())
    Xc = X[cible]
    mu_c = _predict(scf, mf, Xc)
    z = scf.transform(Xc)
    contrib = {fam: z[:, [FEATURES.index(c) for c in cols]] @ mf.coef_[[FEATURES.index(c) for c in cols]]
               for fam, cols in FAMILLES.items()}
    indice = _rank01(mu_c)
    classe = np.minimum(5, 1 + (indice * 5).astype(int))
    codes = d["code_insee"][cible]
    con.sql("CREATE OR REPLACE TABLE gold_indice_causalite (code_insee VARCHAR, num_dep VARCHAR, "
            "feux_attendus_saison DOUBLE, indice_causalite DOUBLE, classe INTEGER, "
            "sous_indice_combustible DOUBLE, sous_indice_routes_trafic DOUBLE, "
            "sous_indice_tourisme_population DOUBLE, sous_indice_malveillance DOUBLE, famille_dominante VARCHAR)")
    sous = {fam: _rank01(v) for fam, v in contrib.items()}
    dom = np.array(list(FAMILLES))[np.argmax(np.column_stack(list(contrib.values())), axis=1)]
    con.executemany("INSERT INTO gold_indice_causalite VALUES (?,?,?,?,?,?,?,?,?,?)", [
        (str(codes[i]), str(d["num_dep"][cible][i]), float(mu_c[i]), float(indice[i]), int(classe[i]),
         float(sous["combustible"][i]), float(sous["routes_trafic"][i]), float(sous["tourisme_population"][i]),
         float(sous["malveillance"][i]), str(dom[i])) for i in range(len(codes))])
    meta.lineage(con, "gold_indice_causalite", "gold", FRAME_SQL, "indicateurs")
    GOLD.mkdir(parents=True, exist_ok=True)
    con.sql(f"COPY gold_indice_causalite TO '{(GOLD / 'gold_indice_causalite').as_posix()}.parquet' (FORMAT parquet)")

    # Classes « hors échantillon » pour évaluer les règles sur les saisons MDF × BDIFF :
    # modèle entraîné jusqu'en 2019 seulement.
    ev = publie & np.isin(saison, P["eval"])
    mu_ev = _predict(sc, m, X[ev])
    cls_ev = np.zeros(ev.sum(), int)
    for s_ in P["eval"]:
        mm = saison[ev] == s_
        cls_ev[mm] = np.minimum(5, 1 + (_rank01(mu_ev[mm]) * 5).astype(int))
    con.sql("CREATE OR REPLACE TEMP TABLE _classe_eval (code_insee VARCHAR, saison INTEGER, classe INTEGER)")
    con.executemany("INSERT INTO _classe_eval VALUES (?,?,?)",
                    [(str(c), int(s_), int(k)) for c, s_, k in
                     zip(d["code_insee"][ev], saison[ev], cls_ev)])

    top = con.sql("""
        SELECT i.code_insee, c.nom, i.num_dep, round(i.feux_attendus_saison, 2), i.classe,
               i.famille_dominante
        FROM gold_indice_causalite i JOIN dim_commune c ON c.code_insee = i.code_insee AND c.courante
        WHERE i.num_dep = '33' ORDER BY i.feux_attendus_saison DESC, i.code_insee LIMIT 15
    """).fetchall()
    repart = con.sql("""
        SELECT num_dep, famille_dominante, count(*) FROM gold_indice_causalite
        WHERE classe >= 4 GROUP BY ALL ORDER BY 1, 3 DESC, 2
    """).fetchall()

    return "\n\n".join([
        "## 3. Indicateur de causalité",
        "Il relie les départs de feu de chaque commune à quatre familles de facteurs : "
        "**combustible** (P3.2, BD Forêt), **routes et trafic** (P4.5, BD TOPO et TMJA), "
        "**tourisme et population** (P4.2, INSEE : capacité touristique, taux de fonction touristique, population résidente) et **antécédents de malveillance** (P4.9, BDIFF). "
        f"Méthode : régression de Poisson sur commune × saison, apprentissage {TRAIN[0]}-{TRAIN[1]}, "
        f"test {TEST_DEBUT}-{P["derniere"]}. Les effets fixes département (40, 47) servent de contrôle. "
        "Le combustible est daté par saison : forêt sur pied au 1er juin de la saison (BD Forêt "
        "moins les contours EFFIS postérieurs à l'édition et antérieurs à cette date), et au "
        f"1er juin {P['cible']} pour l'indice {P['cible']} (D-CONSO-123). Aucune saison ne voit "
        "un feu postérieur à son début ; les saisons antérieures à l'édition BD Forêt de leur "
        "département gardent la forêt de l'édition (limite notée au journal).",
        "> Il s'agit d'une **association statistique**, pas d'une preuve de causalité : une "
        "commune touristique a plus de feux, mais le modèle ne dit pas que le tourisme en est "
        "la cause. Le lien causal est éclairé par la matrice 3.3, qui confronte les facteurs "
        "aux causes déclarées.",
        "### 3.1. Pouvoir prédictif sur les saisons de test",
        "D² = part de déviance expliquée (0 = pas mieux que la moyenne). « Top 20 % » = part "
        "des feux de la saison tombés dans les 20 % de communes classées les plus à risque.",
        _table(["Modèle", "D² (test)", "% des feux dans le top 20 %"], perf),
        "### 3.2. Apport de chaque famille de facteurs",
        "« Seule » : D² du modèle réduit à cette famille. « Perte si retirée » : baisse du D² "
        "du modèle complet sans cette famille (apport propre, une fois les autres connues).",
        _table(["Famille", "D² seule", "Perte de D² si retirée"], apports),
        "### 3.3. Matrice facteurs × causes déclarées",
        "Rapport de taux pour une hausse d'un écart-type du facteur, toutes choses égales par "
        "ailleurs (> 1 : plus de feux de cette cause ; < 1 : moins). Un modèle par type de "
        f"cause, sur {TRAIN[0]}-{P['derniere']}.",
        _table(["Facteur"] + list(CIBLES), mat_rows),
        f"### 3.4. Indice de causalité {P['cible']} (`gold_indice_causalite`)",
        f"Pour chaque commune : feux attendus par saison (modèle réentraîné sur {TRAIN[0]}-{P['derniere']}, "
        f"antécédents {P['cible'] - 6}-{P['cible'] - 2}), indice 0-1 (rang), classe 1 à 5 (quintiles), sous-indice "
        "0-1 par famille et famille dominante. Les 15 communes girondines les plus exposées :",
        _table(["Code", "Commune", "Dép.", "Feux attendus / saison", "Classe", "Famille dominante"], top),
        "Famille dominante des communes en classe 4 ou 5 :",
        _table(["Dép.", "Famille dominante", "Communes"], repart),
    ])


# ------------------------------------- 4. règles MDF × classe de causalité
REGLES = {
    "MDF J1 ≥ 2": "niveau_j1 >= 2",
    "MDF J1 ≥ 3": "niveau_j1 >= 3",
    "Classe ≥ 4 (tous les jours)": "classe >= 4",
    "MDF J1 ≥ 2 et classe ≥ 4": "niveau_j1 >= 2 AND classe >= 4",
    "MDF J1 ≥ 2 et classe ≥ 3": "niveau_j1 >= 2 AND classe >= 3",
    "MDF J1 ≥ 3, ou MDF J1 ≥ 2 et classe 5": "niveau_j1 >= 3 OR (niveau_j1 >= 2 AND classe = 5)",
}


def section_regles(con):
    unions = " UNION ALL ".join(
        f"""SELECT '{nom}' AS regle, j.num_dep,
                   sum(j.nb_feux) AS feux,
                   sum(j.nb_feux) FILTER ({cond}) AS feux_couverts,
                   count(*) AS commune_jours,
                   count(*) FILTER ({cond}) AS commune_jours_declenches,
                   count(*) FILTER (({cond}) AND j.nb_feux = 0) AS fausses_alertes
            FROM gold_commune_jour j JOIN _classe_eval e USING (code_insee, saison)
            GROUP BY j.num_dep""" for nom, cond in REGLES.items())
    con.sql(f"""
        CREATE OR REPLACE TABLE gold_evaluation_regles AS
        SELECT *, feux_couverts / feux AS rappel,
               commune_jours_declenches / commune_jours AS charge,
               fausses_alertes / nullif(commune_jours_declenches, 0) AS part_fausses_alertes
        FROM ({unions})
    """)
    # classes hors échantillon : modèle entraîné sur les tables de FRAME_SQL
    meta.lineage(con, "gold_evaluation_regles", "gold", "gold_commune_jour " + FRAME_SQL, "indicateurs")
    con.sql(f"COPY gold_evaluation_regles TO '{(GOLD / 'gold_evaluation_regles').as_posix()}.parquet' (FORMAT parquet)")
    rows = con.sql("""
        SELECT regle, num_dep, feux, coalesce(feux_couverts, 0), round(100 * rappel, 1),
               round(100 * charge, 1), round(100 * part_fausses_alertes, 2)
        FROM gold_evaluation_regles ORDER BY num_dep, rappel DESC, regle
    """).fetchall()
    return "\n\n".join([
        f"## 4. Première évaluation de règles de déclenchement ({_annees(P['eval'])})",
        "Grain commune × jour, saisons où MDF et BDIFF coexistent. La classe de causalité "
        f"utilisée ici vient du modèle entraîné jusqu'en {TRAIN[1]} : aucune information de {P['eval'][0]}-{P['eval'][-1]} "
        "n'a servi à la construire. **Rappel** = part des feux tombés un jour déclenché ; "
        "**charge** = part des communes-jours déclenchés (proportionnelle au coût) ; "
        "**fausses alertes** = part des déclenchements sans feu.",
        _table(["Règle", "Dép.", "Feux", "Feux couverts", "Rappel %", "Charge %",
                "Fausses alertes %"], rows),
        f"> {len(P['eval'])} saison(s) seulement : ces chiffres illustrent la méthode, "
        f"ils ne suffisent pas à fixer le seuil {P['cible']}. L'allongement de l'historique passe par "
        "un indice météo continu (SIM2), prévu dans la conception.",
    ])


def main():
    con = connect()
    P.update(periode(con))
    corps = [section_mdf(con), section_causes(con), section_causalite(con), section_regles(con)]
    con.close()
    RESULTATS.mkdir(parents=True, exist_ok=True)
    entete = [
        "# Résultats des indicateurs",
        "",
        f"Généré par `python -m scripts.analysis.indicateurs` le {dt.datetime.now():%d/%m/%Y à %H:%M}. "
        "Ne pas modifier à la main : relancer le pipeline.",
        "",
        "Périmètre : Gironde (33), Landes (40) et Lot-et-Garonne (47). Saison = juin à septembre.",
    ]
    (RESULTATS / "indicateurs.md").write_text("\n".join(entete) + "\n\n" + "\n\n".join(corps) + "\n",
                                              encoding="utf-8")
    print("Rapport : docs/resultats/indicateurs.md")


if __name__ == "__main__":
    console_utf8()
    main()
