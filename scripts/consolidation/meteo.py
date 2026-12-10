"""Danger météo : IFM approché (SIM2), maille dominante des communes, candidats.

IFM (indice forêt météo = FWI canadien, Van Wagner 1987). Approximation
documentée (journal) : le calcul officiel utilise les observations de midi ;
SIM2 ne fournit que des valeurs journalières. On prend :
    température   = TSUP_H (maximum, proche de l'après-midi)
    humidité      = HU (moyenne journalière, supérieure à l'humidité de midi)
    vent          = FF × 3,6 (km/h, moyenne journalière à 10 m)
    pluie         = PRELIQ (cumul 06-06 UTC)
Démarrage à froid chaque année le 1er mars (FFMC 85, DMC 6, DC 15, valeurs
standard), calcul jusqu'au 30 septembre. L'IFM obtenu est un indice continu, pas
un niveau MDF : il n'est jamais substitué au niveau (règle de survivance).
"""
from __future__ import annotations

import numpy as np

from scripts.consolidation.cadre import creer
from scripts.config import connect, console_utf8

LE = [6.5, 7.5, 9.0, 12.8, 13.9, 13.9, 12.4, 10.9, 9.4, 8.0, 7.0, 6.0]   # DMC, ~46° N
LF = [-1.6, -1.6, -1.6, 0.9, 3.8, 5.8, 6.4, 5.0, 2.4, 0.4, -1.6, -1.6]   # DC
DEPART = (85.0, 6.0, 15.0)


def _ffmc(f0, t, h, w, r):
    mo = 147.2 * (101 - f0) / (59.5 + f0)
    rf = np.maximum(r - 0.5, 1e-9)
    pluie = r > 0.5
    mr = mo + 42.5 * rf * np.exp(-100 / (251 - mo)) * (1 - np.exp(-6.93 / rf))
    mr = np.where(mo > 150, mr + 0.0015 * (mo - 150) ** 2 * np.sqrt(rf), mr)
    mo = np.where(pluie, np.minimum(mr, 250), mo)
    ed = 0.942 * h ** 0.679 + 11 * np.exp((h - 100) / 10) + 0.18 * (21.1 - t) * (1 - np.exp(-0.115 * h))
    ew = 0.618 * h ** 0.753 + 10 * np.exp((h - 100) / 10) + 0.18 * (21.1 - t) * (1 - np.exp(-0.115 * h))
    ko = 0.424 * (1 - (h / 100) ** 1.7) + 0.0694 * np.sqrt(w) * (1 - (h / 100) ** 8)
    kd = ko * 0.581 * np.exp(0.0365 * t)
    k1 = 0.424 * (1 - ((100 - h) / 100) ** 1.7) + 0.0694 * np.sqrt(w) * (1 - ((100 - h) / 100) ** 8)
    kw = k1 * 0.581 * np.exp(0.0365 * t)
    m = np.where(mo > ed, ed + (mo - ed) * 10 ** (-kd),
                 np.where(mo < ew, ew - (ew - mo) * 10 ** (-kw), mo))
    return np.clip(59.5 * (250 - m) / (147.2 + m), 0, 101)


def _dmc(p0, t, h, r, mois):
    t = np.maximum(t, -1.1)
    k = 1.894 * (t + 1.1) * (100 - h) * LE[mois - 1] * 1e-6
    re = 0.92 * r - 1.27
    mo = 20 + np.exp(5.6348 - p0 / 43.43)
    b = np.where(p0 <= 33, 100 / (0.5 + 0.3 * p0),
                 np.where(p0 <= 65, 14 - 1.3 * np.log(np.maximum(p0, 1e-9)),
                          6.2 * np.log(np.maximum(p0, 1e-9)) - 17.2))
    mr = mo + 1000 * re / (48.77 + b * re)
    pr = np.maximum(244.72 - 43.43 * np.log(np.maximum(mr - 20, 1e-9)), 0)
    p = np.where(r > 1.5, pr, p0)
    return np.maximum(p + 100 * k, 0)


def _dc(d0, t, r, mois):
    t = np.maximum(t, -2.8)
    pe = np.maximum((0.36 * (t + 2.8) + LF[mois - 1]) / 2, 0)
    rd = 0.83 * r - 1.27
    qr = 800 * np.exp(-d0 / 400) + 3.937 * rd
    dr = np.maximum(400 * np.log(800 / np.maximum(qr, 1e-9)), 0)
    d = np.where(r > 2.8, dr, d0)
    return np.maximum(d + pe, 0)


def _isi_bui_fwi(f, p, d, w):
    m = 147.2 * (101 - f) / (59.5 + f)
    isi = 0.208 * np.exp(0.05039 * w) * 91.9 * np.exp(-0.1386 * m) * (1 + m ** 5.31 / 4.93e7)
    with np.errstate(divide="ignore", invalid="ignore"):
        bui = np.where(p <= 0.4 * d, 0.8 * p * d / (p + 0.4 * d),
                       p - (1 - 0.8 * d / (p + 0.4 * d)) * (0.92 + (0.0114 * p) ** 1.7))
    bui = np.nan_to_num(np.maximum(bui, 0))
    fd = np.where(bui <= 80, 0.626 * bui ** 0.809 + 2, 1000 / (25 + 108.64 * np.exp(-0.023 * bui)))
    b = 0.1 * isi * fd
    with np.errstate(divide="ignore", invalid="ignore"):
        fwi = np.where(b > 1, np.exp(2.72 * (0.434 * np.log(np.maximum(b, 1e-9))) ** 0.647), b)
    return isi, bui, fwi


def ifm(con):
    rel = con.sql("""SELECT id_maille, date, tsup_h_c, hu_pct, ff_ms, preliq_mm FROM silver_meteo_sim2
                     WHERE month(date) BETWEEN 3 AND 9 ORDER BY date, id_maille""")
    cols = rel.fetchnumpy()
    mailles = np.unique(cols["id_maille"])
    code = np.searchsorted(mailles, cols["id_maille"])      # indice de maille de chaque ligne
    dates = cols["date"].astype("datetime64[D]")
    jours, debut = np.unique(dates, return_index=True)       # données triées par date
    fin = np.append(debut[1:], len(dates))
    out, etat, annee = [], None, None
    for jour, a, b in zip(jours, debut, fin):
        sel = slice(a, b)
        j = jour.astype(object)
        if j.year != annee:   # démarrage à froid au premier jour de chaque saison (1er mars)
            etat, annee = np.tile(np.array(DEPART), (len(mailles), 1)), j.year
        ii = code[sel]
        t = cols["tsup_h_c"][sel].astype(float)
        h = np.clip(cols["hu_pct"][sel].astype(float), 0, 100)
        w = cols["ff_ms"][sel].astype(float) * 3.6
        r = np.maximum(cols["preliq_mm"][sel].astype(float), 0)
        f = _ffmc(etat[ii, 0], t, h, w, r)
        p = _dmc(etat[ii, 1], t, h, r, j.month)
        d = _dc(etat[ii, 2], t, r, j.month)
        isi, bui, fwi = _isi_bui_fwi(f, p, d, w)
        etat[ii, 0], etat[ii, 1], etat[ii, 2] = f, p, d
        out.append((mailles[ii], np.full(len(ii), jour), f, p, d, isi, bui, fwi))
    ids = np.concatenate([o[0] for o in out])
    # jours depuis 1970 : DuckDB n'enregistre pas un tableau numpy datetime64[D]
    res = {"id_maille": ids, "jour": np.concatenate([o[1] for o in out]).astype("int64")}
    for k, n in enumerate(("ffmc", "dmc", "dc", "isi", "bui", "ifm"), start=2):
        res[n] = np.concatenate([o[k] for o in out])
    con.register("_ifm_np", res)
    creer(con, "int_ifm_maille_jour", """
        SELECT id_maille::VARCHAR AS id_maille, DATE '1970-01-01' + jour::INTEGER AS date,
               ffmc, dmc, dc, isi, bui, ifm
        FROM _ifm_np""", "meteo")
    con.unregister("_ifm_np")


def maille_dominante(con):
    # Maille où se trouve la plus grande surface boisée de la commune ; à défaut
    # (commune sans forêt), la plus grande part de son territoire.
    creer(con, "int_commune_maille", """
        WITH f AS (
            SELECT fc.code_insee, m.id_maille, sum(ST_Area(ST_Intersection(fc.geom, m.geom))) AS m2_foret
            FROM int_foret_commune fc JOIN silver_maille_sim2 m ON ST_Intersects(fc.geom, m.geom)
            WHERE fc.tfv ILIKE 'Forêt%' GROUP BY ALL),
        t AS (
            SELECT c.code_insee, m.id_maille, ST_Area(ST_Intersection(c.contour, m.geom)) AS m2
            FROM int_commune c JOIN silver_maille_sim2 m ON ST_Intersects(c.contour, m.geom)),
        s AS (SELECT t.*, coalesce(f.m2_foret, 0) AS m2_foret FROM t LEFT JOIN f USING (code_insee, id_maille))
        SELECT code_insee, arg_max(id_maille, (m2_foret, m2)) AS id_maille,
               max(m2_foret) > 0 AS selon_foret, count(*) AS nb_mailles
        FROM s GROUP BY code_insee""", "meteo")


def candidats(con):
    creer(con, "int_ifm_commune_jour", """
        SELECT cm.code_insee, i.date, i.ifm FROM int_commune_maille cm
        JOIN int_ifm_maille_jour i USING (id_maille)""", "meteo")
    creer(con, "int_niveau_mdf_commune_jour", """
        WITH j AS (
            SELECT num_dep, date_validite AS date,
                   max(niveau) FILTER (echeance = 'J1') AS niveau_j1,
                   max(niveau) FILTER (echeance = 'J2') AS niveau_j2
            FROM silver_niveau_mdf GROUP BY ALL)
        SELECT c.code_insee, j.date, j.niveau_j1, j.niveau_j2
        FROM int_commune c JOIN j USING (num_dep)""", "meteo")


def main():
    con = connect()
    ifm(con)
    maille_dominante(con)
    candidats(con)
    con.close()


if __name__ == "__main__":
    console_utf8()
    main()
