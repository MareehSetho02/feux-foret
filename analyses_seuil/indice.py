"""Contrat de l'indice de risque et chargement des données du calcul du seuil.

CONTRAT (ce que l'indice de pilotage doit fournir pour être branché ici)
    Une ligne par commune × jour de saison (juin à septembre), colonnes :
        code_insee  VARCHAR  code commune 2026 (celui de dim_commune courante)
        date        DATE
        indice      DOUBLE   entre 0 et 100 (plus haut = plus de risque)
    Clé unique (code_insee, date). Doit couvrir les saisons de calibration ET
    d'évaluation (parametres.yaml), sans valeur manquante.
    Sources acceptées par --indice :
        table:<nom>          table de l'entrepôt (ex. table:gold_indice_risque_jour)
        fichier:<chemin>     fichier Parquet au même format
        ifm                  indice PROVISOIRE : IFM converti en 0-100 (voir ifm_0_100)

L'indice provisoire ne sert qu'à faire tourner la chaîne en attendant l'indice de
pilotage : ses résultats ne fixent pas le seuil 2027.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from analyses_kpi._commun import donnees


def ifm_0_100(df: pd.DataFrame, calibration: tuple[int, int]) -> pd.Series:
    """IFM → 0-100 par rang : part des commune-jours de CALIBRATION dont l'IFM est
    inférieur ou égal (fonction de répartition). Les bornes viennent de la seule
    calibration : aucune information de l'évaluation ne sert à construire l'échelle."""
    ref = np.sort(df.loc[df["saison"].between(*calibration), "ifm"].dropna().to_numpy())
    if not len(ref):
        raise SystemExit("Aucun IFM sur la période de calibration.")
    return pd.Series(100 * np.searchsorted(ref, df["ifm"].to_numpy(), side="right") / len(ref), index=df.index)


def _lire(source: str) -> pd.DataFrame:
    genre, _, valeur = source.partition(":")
    if genre == "table":
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", valeur):
            raise SystemExit(f"Nom de table invalide : {valeur!r}")
        donnees.exiger(valeur)
        return donnees.requete(f"SELECT code_insee, date, indice FROM {valeur}")
    if genre == "fichier":
        chemin = Path(valeur)
        if not chemin.exists():
            raise SystemExit(f"Fichier d'indice introuvable : {chemin}")
        # lu par DuckDB (dépendance du projet), sans exiger pyarrow
        return donnees.requete("SELECT * FROM read_parquet($chemin)", chemin=chemin.as_posix())
    raise SystemExit(f"Source d'indice inconnue : {source!r} (ifm, table:<nom>, fichier:<chemin>)")


def verifier(ix: pd.DataFrame) -> list[str]:
    """Vérifie le contrat ; renvoie les problèmes (liste vide = conforme)."""
    pb = []
    manque = {"code_insee", "date", "indice"} - set(ix.columns)
    if manque:
        return [f"colonnes absentes : {', '.join(sorted(manque))}"]
    if ix["indice"].isna().any():
        pb.append(f"{int(ix['indice'].isna().sum())} valeurs d'indice manquantes")
    hors = ~ix["indice"].dropna().between(0, 100)
    if hors.any():
        pb.append(f"{int(hors.sum())} valeurs hors de 0-100")
    dbl = ix.duplicated(["code_insee", "date"]).sum()
    if dbl:
        pb.append(f"{int(dbl)} doublons commune × jour")
    return pb


def charger(source: str, deps, periodes: dict) -> tuple[pd.DataFrame, list[str]]:
    """Base du calcul : commune × jour de saison des deux périodes, avec feux,
    niveau MDF et indice. Renvoie (base, notes)."""
    a0 = min(periodes["calibration"][0], periodes["evaluation"][0])
    a1 = max(periodes["calibration"][1], periodes["evaluation"][1])
    df = donnees.feux_commune_jour(deps, annee_debut=a0, annee_fin=a1)
    df["date"] = pd.to_datetime(df["date"])
    notes = []
    if source == "ifm":
        df["indice"] = ifm_0_100(df, tuple(periodes["calibration"]))
        df.loc[df["ifm"].isna(), "indice"] = np.nan
        notes.append("Indice PROVISOIRE : IFM converti en 0-100 par rang sur la calibration. Il sert à "
                     "tester la chaîne ; le seuil 2027 se fixe sur l'indice de pilotage.")
    else:
        ix = _lire(source)
        ix["date"] = pd.to_datetime(ix["date"])
        ix["code_insee"] = ix["code_insee"].astype(str)
        pb = verifier(ix)
        if pb:
            raise SystemExit("Indice non conforme au contrat : " + " ; ".join(pb))
        df = df.merge(ix, on=["code_insee", "date"], how="left")
    sans = int(df["indice"].isna().sum())
    if sans:
        notes.append(f"{sans:,} commune-jours sans indice, écartés ({int(df.loc[df['indice'].isna(), 'nb_feux'].sum())} feux)."
                     .replace(",", " "))
    df = df[df["indice"].notna()].copy()
    df["periode"] = np.select(
        [df["saison"].between(*periodes["calibration"]), df["saison"].between(*periodes["evaluation"])],
        ["calibration", "evaluation"], default="hors")
    return df[df["periode"] != "hors"].reset_index(drop=True), notes
