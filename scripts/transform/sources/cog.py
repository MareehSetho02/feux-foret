"""COG (INSEE) : table de passage 2003-2026, événements et mouvements des communes."""
from __future__ import annotations

DESCRIPTION = "Codes communaux historiques ramenés au COG 2026, et dates des changements."
FEUILLES = {"Liste des fusions": "fusion", "Liste des scissions": "scission",
            "Liste des changements de code": "changement de code"}


def _xlsx(ctx):
    import openpyxl

    x = ctx.fichier("table_passage_geo2003_geo2026/*.xlsx")
    wb = openpyxl.load_workbook(x, read_only=True)
    out = {}
    for nom in ["Table de passage", *FEUILLES]:
        ws = wb[nom]
        ws.reset_dimensions()
        # 5 lignes de titre, une ligne de libellés, une ligne de codes de variables
        out[nom] = [r for i, r in enumerate(ws.iter_rows(values_only=True)) if i >= 6 and r and r[0]]
    return out


def construire(ctx):
    con, f = ctx.con, _xlsx(ctx)
    con.sql("CREATE OR REPLACE TEMP TABLE _tp (ini VARCHAR, cog VARCHAR)")
    con.executemany("INSERT INTO _tp VALUES (?, ?)", [r[:2] for r in f["Table de passage"]])
    # Scission : un code ancien → plusieurs codes 2026. On garde la commune qui
    # conserve le code d'origine (sinon le plus petit code) et on le signale.
    ctx.ecrire("silver_passage_commune", """
        SELECT ini AS code_insee_historique,
               arg_min(cog, CASE WHEN cog = ini THEN '0' ELSE cog END) AS code_insee,
               count(*) > 1 AS issu_scission
        FROM _tp GROUP BY ini""",
        lues="SELECT DISTINCT ini FROM _tp")

    con.sql("""CREATE OR REPLACE TEMP TABLE _ev (feuille VARCHAR, annee INTEGER, com_ini VARCHAR,
               com_fin VARCHAR, lib_ini VARCHAR, lib_fin VARCHAR)""")
    for nom, typ in FEUILLES.items():
        con.executemany("INSERT INTO _ev VALUES (?, ?, lpad(?::VARCHAR, 5, '0'), "
                        "lpad(?::VARCHAR, 5, '0'), ?, ?)",
                        [(typ, int(r[0]), str(r[1]), str(r[2]), r[3], r[4]) for r in f[nom]])
    # Mouvements (fichier CSV UTF-8) : date d'effet exacte.
    mvt = ctx.fichier("v_mvt_commune_2026.csv")
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _mvt AS
                SELECT * FROM read_csv('{mvt}', all_varchar=true)""")
    # coalesce : un code absent (NULL) rendrait le prédicat NULL, ni dedans ni dehors.
    dans = f"coalesce(left(com_ini, 2) IN ({ctx.deps_sql}) OR left(com_fin, 2) IN ({ctx.deps_sql}), false)"
    ctx.ecrire("silver_evenement_commune", f"""
        WITH ev AS (
            SELECT ev.*,
                   (SELECT min(m.DATE_EFF::DATE) FROM _mvt m
                    WHERE m.COM_AV = ev.com_ini AND m.COM_AP = ev.com_fin
                      AND year(m.DATE_EFF::DATE) BETWEEN ev.annee - 1 AND ev.annee) AS date_mvt
            FROM _ev ev WHERE {dans})
        SELECT feuille AS type_evenement, annee AS annee_cog, com_ini AS code_insee_initial,
               com_fin AS code_insee_final, lib_ini AS libelle_initial, lib_fin AS libelle_final,
               -- date d'effet : celle du fichier des mouvements (même paire de codes,
               -- année de modification ou précédente) ; à défaut le 1er janvier.
               coalesce(date_mvt, make_date(annee, 1, 1)) AS date_effet,
               CASE WHEN date_mvt IS NULL THEN 'table de passage (1er janvier)'
                    ELSE 'mouvements des communes (date exacte)' END AS origine_date
        FROM ev""",
        lues="SELECT * FROM _ev", hors_perimetre=ctx.compter(f"SELECT * FROM _ev WHERE NOT {dans}"))

    dans_m = f"coalesce(left(COM_AV, 2) IN ({ctx.deps_sql}) OR left(COM_AP, 2) IN ({ctx.deps_sql}), false)"
    ctx.ecrire("silver_mouvement_commune", f"""
        SELECT MOD AS code_mouvement, DATE_EFF::DATE AS date_effet, TYPECOM_AV AS type_commune_avant,
               COM_AV AS code_insee_avant, LIBELLE_AV AS libelle_avant,
               TYPECOM_AP AS type_commune_apres, COM_AP AS code_insee_apres,
               LIBELLE_AP AS libelle_apres,
               row_number() OVER (ORDER BY DATE_EFF, MOD, COM_AV, COM_AP, TYPECOM_AV, TYPECOM_AP)
                   AS id_mouvement
        FROM _mvt WHERE {dans_m}""",
        lues="SELECT * FROM _mvt", hors_perimetre=ctx.compter(f"SELECT * FROM _mvt WHERE NOT {dans_m}"))
