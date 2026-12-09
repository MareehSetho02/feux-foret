"""Contrôles qualité exécutables (ISO/IEC 25012 : exigence → mesure → seuil).

Chaque contrôle renvoie une valeur mesurée et la compare à un seuil
d'acceptation. Un contrôle « bloquant » en échec arrête le pipeline (code de
sortie 1) ; un « avertissement » est seulement signalé dans le rapport.

Le rapport est écrit dans docs/resultats/qualite.md : chaque chiffre cité dans
les livrables doit pouvoir s'y retrouver.

Usage : python -m scripts.quality.controles
"""
from __future__ import annotations

import datetime as dt
import sys
from dataclasses import dataclass

from scripts.config import RESULTATS, connect
from scripts.quality import actualite, generiques


@dataclass
class Controle:
    table: str
    caracteristique: str   # caractéristique ISO 25012
    exigence: str
    sql: str               # renvoie une seule valeur numérique
    ok: str                # expression Python sur `v`
    bloquant: bool = True


C = Controle
CONTROLES = [
    # --- BDIFF
    C("silver_feu", "Complétude", "Toutes les fiches annoncées par l'export sont chargées (5 948)",
      "SELECT count(*) FROM silver_feu", "v == 5948"),
    C("silver_feu", "Exactitude (syntaxe)", "id_feu (année + numéro) est unique",
      "SELECT count(*) - count(DISTINCT id_feu) FROM silver_feu", "v == 0"),
    C("silver_feu", "Cohérence", "Chaque code INSEE est retrouvé dans le référentiel communal 2026",
      "SELECT count(*) FROM silver_feu f ANTI JOIN silver_commune c USING (code_insee)", "v == 0"),
    C("silver_feu", "Cohérence", "Surface forêt ≤ surface parcourue",
      "SELECT count(*) FROM silver_feu WHERE surface_foret_m2 > surface_m2", "v == 0"),
    C("silver_feu", "Complétude", "Date d'alerte renseignée et lisible",
      "SELECT count(*) FROM silver_feu WHERE alerte_paris IS NULL", "v == 0"),
    C("silver_feu", "Complétude", "Part des causes inconnues (%) — limite connue, seuil d'alerte 60 %",
      "SELECT round(100 * avg((nature = 'Inconnue')::INT), 1) FROM silver_feu", "v <= 60",
      bloquant=False),
    C("silver_feu", "Crédibilité", "Fiches « partielles ou non valides »",
      "SELECT count(*) FROM silver_feu WHERE certitude_cause = 2 OR precision_donnee IS NOT NULL",
      "v <= 20", bloquant=False),
    C("silver_feu", "Cohérence", "Feux rattachés à une commune issue d'une scission (ambiguïté)",
      "SELECT count(*) FROM silver_feu WHERE commune_issue_scission", "v <= 10", bloquant=False),
    # --- Météo des forêts
    C("silver_niveau_mdf", "Exactitude", "Niveau compris entre 1 et 4",
      "SELECT count(*) FROM silver_niveau_mdf WHERE niveau NOT BETWEEN 1 AND 4", "v == 0"),
    C("silver_niveau_mdf", "Exactitude (syntaxe)", "Clé (département, date de validité, échéance) unique",
      "SELECT count(*) - count(DISTINCT (num_dep, date_validite, echeance)) FROM silver_niveau_mdf",
      "v == 0"),
    C("silver_niveau_mdf", "Complétude", "3 départements présents chaque jour d'émission",
      "SELECT count(*) FROM (SELECT date_emission FROM silver_niveau_mdf WHERE echeance = 'J1' "
      "GROUP BY 1 HAVING count(DISTINCT num_dep) <> 3)", "v == 0"),
    # --- Référentiels
    C("silver_commune", "Complétude", "Communes 2026 des 3 départements (≈ 1 180)",
      "SELECT count(*) FROM silver_commune", "1150 <= v <= 1210"),
    C("silver_commune", "Exactitude", "Géométries valides",
      "SELECT count(*) FROM silver_commune WHERE NOT ST_IsValid(geom)", "v == 0", bloquant=False),
    C("silver_tourisme", "Cohérence", "Codes tourisme retrouvés dans le référentiel 2026",
      "SELECT count(*) FROM silver_tourisme ANTI JOIN silver_commune USING (code_insee)", "v == 0"),
    C("silver_logement", "Complétude", "Population 2023 renseignée pour chaque commune",
      "SELECT count(*) FROM silver_commune c ANTI JOIN "
      "(SELECT * FROM silver_logement WHERE population IS NOT NULL) USING (code_insee)", "v <= 5",
      bloquant=False),
    C("silver_tmja", "Complétude", "Tronçons TMJA avec trafic renseigné (%)",
      "SELECT round(100 * avg((tmja IS NOT NULL)::INT), 1) FROM silver_tmja", "v >= 80",
      bloquant=False),
    # --- Couches spatiales (si chargées)
    C("silver_foret", "Complétude", "Polygones BD Forêt chargés pour 33, 40 et 47",
      "SELECT count(DISTINCT num_dep) FROM silver_foret", "v == 3"),
    C("silver_route", "Complétude", "Tronçons BD TOPO chargés pour 33, 40 et 47",
      "SELECT count(DISTINCT num_dep) FROM silver_route", "v == 3"),
    C("gold_commune_combustible", "Cohérence", "Taux de boisement ≤ 1,05 (tolérance de géométrie)",
      "SELECT count(*) FROM gold_commune_combustible WHERE taux_boisement > 1.05", "v == 0"),
    # --- Gold
    C("gold_commune_saison", "Exactitude", "Antécédents : aucune saison future utilisée "
      "(1re saison sans antécédent)",
      f"SELECT count(*) FROM gold_commune_saison WHERE saison = 2006 AND feux_5_saisons_prec IS NOT NULL",
      "v == 0"),
    C("gold_commune_saison", "Cohérence", "Feux de saison : total = feux juin-septembre de la BDIFF",
      "SELECT (SELECT sum(nb_feux) FROM gold_commune_saison) - "
      "(SELECT count(*) FROM silver_feu WHERE en_saison)", "v == 0"),
    C("gold_commune_jour", "Cohérence", "Commune-jours sans niveau MDF J1",
      "SELECT count(*) FROM gold_commune_jour WHERE niveau_j1 IS NULL", "v <= 1500",
      bloquant=False),
    # --- Historisation (C8) : SCD 2 de dim_commune, validité [valide_du, valide_au[
    C("dim_commune", "Cohérence", "SCD 2 : aucun chevauchement entre deux versions d'un même code",
      "SELECT count(*) FROM dim_commune a JOIN dim_commune b ON a.code_insee = b.code_insee "
      "AND a.commune_sk < b.commune_sk AND a.valide_du < b.valide_au AND b.valide_du < a.valide_au",
      "v == 0"),
    C("dim_commune", "Cohérence", "SCD 2 : aucun trou entre deux versions successives d'un même code",
      "SELECT count(*) FROM (SELECT valide_au, lead(valide_du) OVER (PARTITION BY code_insee "
      "ORDER BY valide_du) AS suivante FROM dim_commune) WHERE suivante IS NOT NULL "
      "AND suivante <> valide_au", "v == 0"),
    C("dim_commune", "Cohérence", "SCD 2 : au plus une version courante par code",
      "SELECT count(*) FROM (SELECT code_insee FROM dim_commune GROUP BY 1 "
      "HAVING count(*) FILTER (courante) > 1)", "v == 0"),
    C("dim_commune", "Cohérence", "SCD 2 : version courante ⇔ valide_au = 9999-12-31",
      "SELECT count(*) FROM dim_commune WHERE courante <> (valide_au = DATE '9999-12-31')", "v == 0"),
    C("dim_commune", "Complétude", "Territoire courant = communes 2026 de l'emprise",
      "SELECT (SELECT count(*) FROM v_commune_courante) - (SELECT count(*) FROM int_commune)", "v == 0"),
    C("fct_feu", "Cohérence", "Chaque feu pointe vers la version de commune en vigueur à sa date",
      "SELECT count(*) FROM fct_feu f JOIN dim_commune c USING (commune_sk) "
      "JOIN dim_date d USING (date_sk) WHERE f.commune_sk <> -1 "
      "AND NOT (d.date >= c.valide_du AND d.date < c.valide_au)", "v == 0"),
    C("fct_detection_satellite", "Cohérence", "Chaque détection pointe vers la version en vigueur à sa date",
      "SELECT count(*) FROM fct_detection_satellite f JOIN dim_commune c USING (commune_sk) "
      "JOIN dim_date d USING (date_sk) WHERE f.commune_sk <> -1 "
      "AND NOT (d.date >= c.valide_du AND d.date < c.valide_au)", "v == 0"),
    C("v_feu_courante", "Complétude", "Chaque feu se retrouve sur le territoire courant",
      "SELECT count(*) FROM v_feu_courante WHERE commune_courante_sk = -1", "v == 0"),
]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows cp1252
    con = connect(read_only=True)
    tables = {r[0] for r in con.sql("SHOW TABLES").fetchall()}
    lignes, echecs = [], 0
    tous = ([(c, "déclaré") for c in CONTROLES] + [(c, "générique") for c in generiques.controles(con, C)]
            + [(c, "actualité") for c in actualite.controles(con, C)])
    for c, origine in tous:
        if c.table not in tables:
            lignes.append((c, origine, None, "non exécuté (table absente)"))
            continue
        v = con.sql(c.sql).fetchall()[0][0]
        ok = eval(c.ok, {}, {"v": v})  # noqa: S307 (expressions internes au dépôt)
        statut = "✅ conforme" if ok else ("❌ ÉCHEC bloquant" if c.bloquant else "⚠️ avertissement")
        echecs += (not ok) and c.bloquant
        lignes.append((c, origine, v, statut))
    con.close()

    RESULTATS.mkdir(parents=True, exist_ok=True)
    md = [
        "# Rapport de contrôle qualité",
        "",
        f"Généré par `python -m scripts.quality.controles` le "
        f"{dt.datetime.now():%d/%m/%Y à %H:%M}. Ne pas modifier à la main.",
        "",
        "Chaque ligne est une exigence mesurable au sens d'ISO/IEC 25012 : une "
        "caractéristique, une mesure SQL et un seuil d'acceptation. Un échec bloquant "
        "arrête le pipeline.",
        "",
        "Deux origines : les contrôles **déclarés** un par un dans `scripts/quality/controles.py`, "
        "et les contrôles **génériques** dérivés du schéma par `scripts/quality/generiques.py` "
        "(clés, grain, intégrité référentielle, part de -1, couverture temporelle, grille "
        "complète, non-perte), appliqués d'office à toute table `dim_*`, `fct_*`, `pont_*`. "
        "Les contrôles d'**actualité** viennent du registre (`seuil_actualite`, "
        "`scripts/quality/actualite.py`) : âge de la dernière donnée de chaque source, "
        "signalé au-delà du seuil (avertissement).",
        "",
        "| Origine | Contrôles | Conformes | Avertissements | Échecs bloquants | Non exécutés |",
        "| --- | --: | --: | --: | --: | --: |",
    ]
    for o in ("déclaré", "générique", "actualité"):
        sel = [st for _, oo, _, st in lignes if oo == o]
        md.append(f"| {o} | {len(sel)} | {sum('conforme' in x for x in sel)} | "
                  f"{sum('avertissement' in x for x in sel)} | {sum('ÉCHEC' in x for x in sel)} | "
                  f"{sum('non exécuté' in x for x in sel)} |")
    for o, titre in (("déclaré", "Contrôles déclarés"), ("générique", "Contrôles génériques"),
                     ("actualité", "Actualité des sources (registre)")):
        md += ["", f"## {titre}", "",
               "| Table | Caractéristique | Exigence | Mesure | Seuil | Statut |",
               "| --- | --- | --- | --- | --- | --- |"]
        md += [f"| `{c.table}` | {c.caracteristique} | {c.exigence} | "
               f"{'—' if v is None else v} | `{c.ok}` | {statut} |"
               for c, oo, v, statut in lignes if oo == o]
    (RESULTATS / "qualite.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for c, _, v, statut in lignes:
        if "conforme" not in statut:
            print(f"{statut:<22} {c.table:<26} {c.exigence[:60]:<60} {v}")
    print(f"{len(lignes)} contrôles, {sum('conforme' in x[3] for x in lignes)} conformes, "
          f"{echecs} échec(s) bloquant(s). Rapport : docs/resultats/qualite.md")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
