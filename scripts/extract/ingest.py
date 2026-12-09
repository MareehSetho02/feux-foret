"""Ingestion Bronze : copie brute horodatée, empreinte et manifeste.

Règles :
1. immuable : un fichier brut n'est jamais modifié, on en crée un nouveau ;
2. horodaté : data/raw/<source>/<AAAAMMJJ-HHMM>/<fichier> ;
3. tracé : <fichier>.manifest.json (url, date, taille, sha256, licence) et une
   ligne dans data/raw/_registre.jsonl ;
4. idempotent : si l'URL a déjà été téléchargée, on réutilise le fichier
   (sauf force=True) ;
5. actualisation (si_change=True) : le fichier est retéléchargé hors de data/raw ;
   un nouvel instantané n'est créé que si son sha256 diffère du dernier (marqueur de
   changement du registre), sinon le dernier instantané est réutilisé.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
import subprocess
import pathlib
import tempfile
import zipfile

from scripts.config import RAW, http_session

_STAMP = dt.datetime.now().strftime("%Y%m%d-%H%M")


def _manifests(source: str):
    return sorted((RAW / source).glob("*/*.manifest.json"))


def latest(source: str, fname: str) -> pathlib.Path:
    """Chemin du plus récent instantané Bronze d'un fichier."""
    hits = sorted((RAW / source).glob(f"*/{fname}"))
    if not hits:
        raise FileNotFoundError(f"Bronze absent : {source}/{fname} (lancer l'extraction)")
    return hits[-1]


def ingest(source: str, url: str, fname: str, licence: str, *, session=None,
           params: dict | None = None, force: bool = False,
           url_trace: str | None = None, si_change: bool = False) -> pathlib.Path:
    """Télécharge `url` dans Bronze. `url_trace` remplace l'URL dans le manifeste
    et le registre quand elle contient un secret (clé d'API)."""
    trace = url_trace or url
    if not force and not si_change:
        for m in reversed(_manifests(source)):
            meta = json.loads(m.read_text(encoding="utf-8"))
            if meta["url"] == trace and meta.get("params") == params and meta["file"] == fname:
                path = m.parent / fname
                if path.exists():
                    print(f"  = {source}/{fname} déjà présent ({m.parent.name})")
                    return path
    precedent = None
    if si_change:
        for m in reversed(_manifests(source)):
            meta = json.loads(m.read_text(encoding="utf-8"))
            if meta["url"] == trace and meta.get("params") == params and meta["file"] == fname \
                    and (m.parent / fname).exists():
                precedent = (m.parent / fname, meta["sha256"])
                break
    if precedent:
        # actualisation : téléchargement hors de data/raw, comparaison d'empreinte
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="feux_bronze_"))
        _telecharger(url, tmp / fname, session, params)
        if _sha256(tmp / fname) == precedent[1]:
            shutil.rmtree(tmp, ignore_errors=True)
            print(f"  = {source}/{fname} inchangé (sha256 identique, {precedent[0].parent.name})")
            return precedent[0]
        out = RAW / source / _STAMP
        out.mkdir(parents=True, exist_ok=True)
        shutil.move(str(tmp / fname), out / fname)
        shutil.rmtree(tmp, ignore_errors=True)
        return manifeste(out / fname, source, trace, params, licence)
    out = RAW / source / _STAMP
    out.mkdir(parents=True, exist_ok=True)
    path = out / fname
    _telecharger(url, path, session, params)
    return manifeste(path, source, trace, params, licence)


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _telecharger(url: str, path: pathlib.Path, session, params):
    out = path.parent
    fname = path.name
    # Écriture dans un .part renommé à la fin : un téléchargement interrompu
    # ne laisse jamais un fichier tronqué pris pour un instantané Bronze.
    part = out / f"{fname}.part"
    curl = shutil.which("curl")
    try:
        if curl and session is None and params is None:
            # Gros fichiers : curl est ~100 fois plus rapide ici que la boucle
            # requests (mesuré sur data.geopf.fr : 19 Mo/s contre 0,15 Mo/s).
            subprocess.run([curl, "-sSfL", "--retry", "5", "--retry-all-errors",
                            "-o", str(part), url], check=True)
        else:
            s = session or http_session()
            with s.get(url, params=params, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(part, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)


def manifeste(path: pathlib.Path, source: str, url: str, params, licence: str) -> pathlib.Path:
    """Écrit le manifeste d'un fichier Bronze et sa ligne dans le registre global."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    meta = {
        "source": source, "url": url, "params": params, "file": path.name,
        "bytes": path.stat().st_size, "sha256": h.hexdigest(), "licence": licence,
        "retrieved_at": dt.datetime.now().isoformat(timespec="seconds"),
    }
    (path.parent / f"{path.name}.manifest.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(RAW / "_registre.jsonl", "a", encoding="utf-8") as reg:
        reg.write(json.dumps(meta, ensure_ascii=False) + "\n")
    print(f"  + {source}/{path.name} : {meta['bytes'] / 1e6:.1f} Mo")
    return path


def unpack(archive: pathlib.Path, members: list[str] | None = None) -> pathlib.Path:
    """Décompresse une archive à côté d'elle (extraction ≠ modification).

    `members` filtre les fichiers à extraire (sous-chaîne du chemin), utile
    pour ne sortir qu'une couche d'une grosse archive 7z.
    """
    dest = archive.parent / archive.stem
    if dest.exists() and any(dest.rglob("*")):
        return dest
    dest.mkdir(exist_ok=True)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            names = [n for n in z.namelist() if not members or any(m in n for m in members)]
            z.extractall(dest, members=names)
    elif archive.suffix == ".7z":
        import py7zr

        with py7zr.SevenZipFile(archive) as z:
            names = [n for n in z.getnames() if not members or any(m in n for m in members)]
            z.extract(path=dest, targets=names)
    else:
        raise ValueError(f"Archive non gérée : {archive}")
    return dest
