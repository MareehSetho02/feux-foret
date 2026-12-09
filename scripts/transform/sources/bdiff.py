"""BDIFF : une ligne par feu de forêt, code INSEE ramené au COG 2026."""
from __future__ import annotations

from scripts.config import ROOT

DESCRIPTION = "Feux de forêt 2006-2025 (33, 40, 47), heure de Paris, surfaces en m²."
REF_CAUSE = ROOT / "docs" / "modelisation" / "ref_cause.csv"


def construire(ctx):
    f = ctx.fichier("bdiff_export/Incendies.csv")
    # 3 lignes de métadonnées avant l'en-tête ; le détecteur de dialecte échoue
    # sur ces lignes, d'où strict_mode=false. Les 24 champs sont contrôlés en qualité.
    src = (f"SELECT * FROM read_csv('{f}', delim=';', skip=3, header=true, all_varchar=true, "
           f"strict_mode=false)")
    ctx.ecrire("silver_feu", f"""
        SELECT
            "Année" || '-' || "Numéro"                                  AS id_feu,
            "Année"::INTEGER                                            AS annee,
            lpad("Département", 2, '0')                                 AS num_dep,
            lpad("Code INSEE", 5, '0')                                  AS code_insee_source,
            coalesce(p.code_insee, lpad("Code INSEE", 5, '0'))          AS code_insee,
            coalesce(p.issu_scission, false)                            AS commune_issue_scission,
            strptime("Date de première alerte", '%Y-%m-%d %H:%M:%S')    AS alerte_paris,
            CAST(alerte_paris AS DATE)                                  AS date,
            month(alerte_paris) IN (6, 7, 8, 9)                         AS en_saison,
            "Surface parcourue (m2)"::DOUBLE                            AS surface_m2,
            "Surface forêt (m2)"::DOUBLE                                AS surface_foret_m2,
            coalesce(nullif("Précision des surfaces", ''), 'Non renseignée') AS precision_surfaces,
            coalesce(nullif("Nature", ''), 'Inconnue')                  AS nature,
            -- Degré de certitude (proxy) : la BDIFF publique n'a pas de champ de
            -- certitude. 3 = cause déclarée et fiche valide ; 2 = cause déclarée
            -- mais fiche « partielle ou non valide » ; 1 = inconnue.
            CASE WHEN nullif("Nature", '') IS NULL THEN 1
                 WHEN "Précision de la donnée" ILIKE '%partielle%' THEN 2
                 ELSE 3 END                                             AS certitude_cause,
            nullif("Précision de la donnée", '')                        AS precision_donnee
        FROM ({src}) src
        LEFT JOIN silver_passage_commune p
               ON p.code_insee_historique = lpad(src."Code INSEE", 5, '0')""", lues=src)

    # Nomenclature des causes : table de correspondance versionnée (C6), pas un
    # CASE WHEN caché. Les natures présentes dans les feux et absentes de la
    # table sont rejetées avec leur motif.
    ref = f"SELECT * FROM read_csv('{REF_CAUSE.as_posix()}', header=true, all_varchar=true)"
    ctx.ecrire("silver_ref_cause", f"SELECT nature, cause_groupe, famille_causalite FROM ({ref})",
               lues=ref)
    orphelines = ctx.compter("SELECT nature FROM silver_feu ANTI JOIN silver_ref_cause USING (nature)")
    if orphelines:
        raise ValueError(f"{orphelines} feux ont une nature absente de ref_cause.csv")
