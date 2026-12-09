"""Vues dénormalisées de filtrage (faits + libellés des dimensions) et fonction filtrer().

- v_feu          : un feu (fct_feu) avec date, commune, département, cause, source, et le
                   niveau MDF J1 publié ce jour-là pour sa commune (NULL hors saison ou
                   avant la publication MDF) ;
- v_commune_jour : une commune un jour de saison (fct_commune_jour) avec ses libellés ;
- v_niveau_mdf   : un niveau MDF publié (fct_niveau_mdf) avec département et dates.

Chaque vue porte `source` (code du registre) et `statut_source` (statut de la source au
registre : intégrée, à ingérer…) de sa mesure principale : la BDIFF pour v_feu, la source
du niveau de danger (MDF publié, sinon -1 « inconnu ») pour v_commune_jour, MDF pour
v_niveau_mdf. Les vues sont exportées en Parquet (data/gold/vues/) pour Power BI.

Usage :
    python -m scripts.modele.vues                    # (re)crée les vues et les exporte
    from scripts.modele.vues import filtrer
    df = filtrer("v_feu", num_dep="33", saison=2025, cause="Malveillance")
"""
from __future__ import annotations

import sys

from scripts import meta
from scripts.config import GOLD, connect

VUES = {
    "v_feu": """
        SELECT x.id_feu, d.date, d.annee, d.mois, d.saison, d.en_saison, x.alerte_paris,
               dp.num_dep, dp.nom AS nom_departement,
               c.code_insee, c.code_insee_2026, c.nom AS nom_commune,
               k.nature AS cause, k.cause_groupe, k.famille_causalite, x.certitude_cause,
               x.precision_surfaces, x.surface_m2, x.surface_foret_m2,
               j.niveau_mdf_j1, j.niveau_mdf_j2,
               s.code AS source, s.statut AS statut_source
        FROM fct_feu x
        JOIN dim_date d USING (date_sk)
        JOIN dim_commune c USING (commune_sk)
        JOIN dim_departement dp ON dp.departement_sk = x.departement_sk
        JOIN dim_cause k USING (cause_sk)
        JOIN dim_source s USING (source_sk)
        LEFT JOIN dim_commune cc ON cc.code_insee = c.code_insee_2026 AND cc.courante
        LEFT JOIN fct_commune_jour j ON j.commune_sk = cc.commune_sk AND j.date_sk = x.date_sk""",
    "v_commune_jour": """
        SELECT d.date, d.annee, d.mois, d.saison, d.en_saison, d.jour_semaine, d.est_weekend,
               d.est_ferie, d.vacances_zone_a,
               c.num_dep, dp.nom AS nom_departement, c.code_insee, c.nom AS nom_commune,
               j.nb_feux, j.surface_m2, j.mdf_publie, j.niveau_mdf_j1, j.niveau_mdf_j2, j.ifm,
               ns.code AS source, ns.statut AS statut_source,
               s.code AS source_feux, isrc.code AS source_indice
        FROM fct_commune_jour j
        JOIN dim_date d USING (date_sk)
        JOIN dim_commune c USING (commune_sk)
        JOIN dim_departement dp ON dp.departement_sk = c.departement_sk
        JOIN dim_source s ON s.source_sk = j.source_sk
        JOIN dim_source ns ON ns.source_sk = j.niveau_source_sk
        JOIN dim_source isrc ON isrc.source_sk = j.indice_source_sk""",
    "v_niveau_mdf": """
        SELECT dp.num_dep, dp.nom AS nom_departement, dv.date AS date_validite,
               de.date AS date_emission, m.echeance, m.niveau,
               dv.annee, dv.mois, dv.saison, dv.en_saison,
               s.code AS source, s.statut AS statut_source
        FROM fct_niveau_mdf m
        JOIN dim_departement dp USING (departement_sk)
        JOIN dim_date dv ON dv.date_sk = m.date_validite_sk
        JOIN dim_date de ON de.date_sk = m.date_emission_sk
        JOIN dim_source s USING (source_sk)""",
}
# colonne de date et de niveau de chaque vue (pour filtrer)
DATE = {"v_feu": "date", "v_commune_jour": "date", "v_niveau_mdf": "date_validite"}
NIVEAU = {"v_feu": "niveau_mdf_j1", "v_commune_jour": "niveau_mdf_j1", "v_niveau_mdf": "niveau"}
DOSSIER = GOLD / "vues"


def creer_vues(con):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for nom, sql in VUES.items():
        con.sql(f"CREATE OR REPLACE VIEW {nom} AS {sql}")
        meta.lineage(con, nom, "gold", sql, "vues")
        con.sql(f"COPY (SELECT * FROM {nom}) TO '{(DOSSIER / nom).as_posix()}.parquet' (FORMAT parquet)")
        n = con.sql(f"SELECT count(*) FROM {nom}").fetchall()[0][0]
        print(f"  {nom:<16} {n:>12,} lignes → data/gold/vues/{nom}.parquet")


def _liste(v):
    return list(v) if isinstance(v, (list, tuple, set)) else [v]


def filtrer(table: str, num_dep=None, saison=None, date_debut=None, date_fin=None, cause=None,
            niveau_mdf_min=None, statut_source=None, con=None):
    """Lignes d'une vue de filtrage, en DataFrame pandas.

    table          : "v_feu", "v_commune_jour" ou "v_niveau_mdf" (le préfixe v_ est facultatif)
    num_dep        : "33" ou liste ["33", "40"]
    saison         : année de saison (juin à septembre) ou liste d'années
    date_debut/fin : bornes incluses (date ou "AAAA-MM-JJ")
    cause          : nature, groupe (Humaine, Naturelle, Inconnue) ou famille de causalité,
                     sans tenir compte de la casse (v_feu seulement)
    niveau_mdf_min : niveau MDF J1 minimal (1 à 4) ; écarte les lignes sans niveau publié
    statut_source  : statut de la source au registre (« intégrée »…)
    """
    nom = table if table.startswith("v_") else f"v_{table}"
    if nom not in VUES:
        raise ValueError(f"vue inconnue : {table} (choix : {', '.join(VUES)})")
    where, params = [], []
    if num_dep is not None:
        dep = [str(d).zfill(2) for d in _liste(num_dep)]
        where.append(f"num_dep IN ({', '.join('?' * len(dep))})")
        params += dep
    if saison is not None:
        s = [int(x) for x in _liste(saison)]
        where.append(f"saison IN ({', '.join('?' * len(s))})")
        params += s
    if date_debut is not None:
        where.append(f"{DATE[nom]} >= ?::DATE")
        params.append(str(date_debut))
    if date_fin is not None:
        where.append(f"{DATE[nom]} <= ?::DATE")
        params.append(str(date_fin))
    if cause is not None:
        if nom != "v_feu":
            raise ValueError("le filtre cause ne s'applique qu'à v_feu")
        c = [str(x).lower() for x in _liste(cause)]
        ph = ", ".join("?" * len(c))
        where.append(f"(lower(cause) IN ({ph}) OR lower(cause_groupe) IN ({ph}) "
                     f"OR lower(famille_causalite) IN ({ph}))")
        params += c * 3
    if niveau_mdf_min is not None:
        where.append(f"{NIVEAU[nom]} >= ?")
        params.append(int(niveau_mdf_min))
    if statut_source is not None:
        st = [str(x) for x in _liste(statut_source)]
        where.append(f"statut_source IN ({', '.join('?' * len(st))})")
        params += st
    sql = f"SELECT * FROM {nom}" + (" WHERE " + " AND ".join(where) if where else "")
    sql += f" ORDER BY {DATE[nom]}"
    propre = con is None
    con = con or connect(read_only=True)
    try:
        return con.execute(sql, params).df()
    finally:
        if propre:
            con.close()


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    con = connect()
    creer_vues(con)
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
