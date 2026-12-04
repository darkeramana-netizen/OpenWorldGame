"""Haarkarten für den Figurenbaukasten (PERSONA, Stufe 3): Frisuren aus Strähnenkarten in drei Lagen.

Je Frisur (MakeHuman-Haarform, CC0) wachsen auf dem neutralen Kopf Leithaare (werkzeuge/mensch_bauen.py,
wachse_leithaare); entlang jedes Leithaars liegen Karten mit Strähnen aus dem Atlas (werkzeuge/haar_atlas.py):
  innen   breit und dicht (Atlas-Spalten 0–2), knapp über der Haarform
  Mitte   Strähnen mit Lücken (3–5), etwas darüber und leicht gedreht
  außen   lose Einzelhaare (6–7) an einem Teil der Leithaare, zur Spitze leicht abstehend
Die Karten liegen flach in Wuchsrichtung (Breite quer zur Haut), ihre Normalen sind die der Haarform (das Haar wird
als Volumen beleuchtet). Jede Ecke hängt am Körper (wie die Kleidung, werkzeuge/persona_kleidung.py) und folgt damit
jeder Kopfform; Knochen: Kopf. Je Ecke ist dazu das Leithaar und die Stelle darauf vermerkt (für die Physik).

Schreibt nach modelle/figuren/persona/:  haar.bin.gz (Anhänge, Fassung 2), haar.json (Frisuren)
Aufruf aus dem Projektordner:  python3 werkzeuge/haar_karten.py MH_DATA SYSTEM_ASSETS
"""
import gzip, json, os, random, struct, sys, zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mensch_bauen as mb  # noqa: E402
from persona_daten import schreibe_text  # noqa: E402
from persona_kleidung import Flaeche, MASSE  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona"
# Atlas (werkzeuge/haar_atlas.py): 8 Spalten; Reihen (Anfang, Höhe als Anteil der Texturhöhe): 0 lang, 1 kurz,
# 2 kraus (Bart)
SPALTEN = 8
REIHEN = ((0.0, 0.5), (0.5, 0.25), (0.75, 0.25))
# Lagen: (Abstand über der Haarform in m, Breite in m (von, bis), Atlas-Spalten, Anteil der Leithaare, Drehung, Abstehen)
LAGEN = [
    (0.0015, (0.026, 0.038), (0, 1, 2), 1.0, 0.0, 0.0),
    (0.0040, (0.014, 0.024), (3, 4, 5), 1.0, 0.08, 0.0),
    (0.0065, (0.010, 0.018), (6, 7), 0.35, 0.2, 0.008),
]
GLIEDER = 8
# Haaransatz (2.3): Breite des Bands, in dem die Wurzeldichte zur Haargrenze ausläuft; Flaum dort (je Frisur so viele
# feine, kurze Haare; Lage wie LAGEN: dünn, dicht an der Haut, lose Einzelhaare des Atlas)
ANSATZ_BAND = 0.012
# Strähnen, die an der Stirn- oder Gesichtssperre bis auf wenige Zentimeter gekürzt wurden, bekommen keine Karte
# (2.5): auf so kurzen Karten liegen dunkle Wurzel und Spitze aufeinander, sie standen als dunkle Büschel am Pony;
# den Ansatz bilden Flaum und die längeren Strähnen
MINDEST_STRAEHNE = 0.025
FLAUM_ANZAHL = 450
FLAUM_LAGEN = [(0.0006, (0.0016, 0.0028), (6, 7), 1.0, 0.35, 0.0015)]


def neutraler_kopf(mh):
    """Neutraler Mann wie im Bauskript (Meter): Ecken, Boden, Maßstab, Gelenk-Hilfe."""
    v, vt, flaechen = mb.lies_obj(mh / "3dobjs" / "base.obj")
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    qnamen, qeltern, qwelt = mb.lies_quaternius()
    koerper_ids = sorted({i for g, e, _ in flaechen if g == "body" for i in e})
    vv, _, _ = mb.baue_koerper(mh, 1.0, 25, 0.5, 0.5, 0.5)
    boden = vv[koerper_ids, 1].min()
    J = {"kopf": lambda b: vv[skel["joints"][skel["bones"][b]["head"]]].mean(0),
         "schwanz": lambda b: vv[skel["joints"][skel["bones"][b]["tail"]]].mean(0), "boden": boden}
    s = (qwelt["pelvis"][1, 3] - qwelt["root"][1, 3]) / (mb.mh_ort("pelvis", J)[1] - boden)
    um = lambda q: (np.asarray(q) + np.array([0.0, -boden, 0.0])) * s
    return vv, flaechen, koerper_ids, um, s, um(mb.mh_ort("Head", J)), um(mb.mh_ort("neck_01", J))


def flussfeld(PH, tri_h, pvt, pf, kopf_mitte, deckung=None):
    """Gekämmte Richtung je Dreieck der Haarform: die Strähnen der MakeHuman-Textur laufen im Bild von oben nach unten
    (zum Haaransatz), also ist die Richtung die Ableitung der Lage nach der Bildhöhe. Über Nachbarn geglättet.
    deckung (Alpha der Textur, Bild): Dreiecke, wo die Textur kaum deckt (lose Flächen, die nur mit der Textur wie Haar
    aussehen), zählen nicht zur Haarform."""
    from scipy.spatial import cKDTree
    uv_tri = []
    for _, ecken, uvs in pf:
        for k in range(1, len(ecken) - 1):
            uv_tri.append((uvs[0], uvs[k], uvs[k + 1]))
    uv_tri = np.array(uv_tri)
    a, b, c = PH[tri_h[:, 0]], PH[tri_h[:, 1]], PH[tri_h[:, 2]]
    ta, tb, tc = pvt[uv_tri[:, 0]], pvt[uv_tri[:, 1]], pvt[uv_tri[:, 2]]
    e1, e2 = b - a, c - a
    du1, dv1 = (tb - ta)[:, 0], (tb - ta)[:, 1]
    du2, dv2 = (tc - ta)[:, 0], (tc - ta)[:, 1]
    det = du1 * dv2 - du2 * dv1
    det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    # dP/dv (OBJ: v nach oben), Bildhöhe nach unten: minus
    dpdv = (e2 * du1[:, None] - e1 * du2[:, None]) / det[:, None]
    fluss = -dpdv
    mitte = (a + b + c) / 3.0
    n = np.cross(e1, e2)
    n /= (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
    n[np.einsum("ij,ij->i", n, mitte - kopf_mitte) < 0] *= -1
    fluss -= n * np.einsum("ij,ij->i", fluss, n)[:, None]
    fluss /= (np.linalg.norm(fluss, axis=1)[:, None] + 1e-12)
    # Stützstellen: je Dreieck so viele, dass sie höchstens etwa 8 mm auseinanderliegen (große Dreiecke am Scheitel
    # langer Frisuren hatten sonst über 2 cm Abstand, die Leithaare brachen dort sofort ab: kahler Oberkopf)
    kante = np.maximum.reduce([np.linalg.norm(e1, axis=1), np.linalg.norm(e2, axis=1), np.linalg.norm(c - b, axis=1)])
    stufen = np.clip(np.ceil(kante / 0.008).astype(int), 1, 12)
    orte, nn, ff, uvs = [], [], [], []
    for st in np.unique(stufen):
        sel = np.where(stufen == st)[0]
        gew = [((i + 1 / 3) / st, (j + 1 / 3) / st) for i in range(st) for j in range(st - i)]
        for g1, g2 in gew:
            g0 = 1.0 - g1 - g2
            orte.append(a[sel] * g0 + b[sel] * g1 + c[sel] * g2)
            uvs.append(ta[sel] * g0 + tb[sel] * g1 + tc[sel] * g2)
            nn.append(n[sel])
            ff.append(fluss[sel])
    mitte, n, fluss, uv = np.vstack(orte), np.vstack(nn), np.vstack(ff), np.vstack(uvs)
    if deckung is not None:
        hoehe, breite = deckung.shape
        px = np.clip((uv[:, 0] % 1.0) * breite, 0, breite - 1).astype(int)
        py = np.clip((1.0 - uv[:, 1] % 1.0) * hoehe, 0, hoehe - 1).astype(int)
        gut = deckung[py, px] > 0.3
        mitte, n, fluss = mitte[gut], n[gut], fluss[gut]
    baum = cKDTree(mitte)
    for _ in range(3):           # glätten (die Textur hat Wirbel und Locken)
        _, nb = baum.query(mitte, k=8)
        g = fluss[nb].sum(1)
        g -= n * np.einsum("ij,ij->i", g, n)[:, None]
        fluss = g / (np.linalg.norm(g, axis=1)[:, None] + 1e-12)
    return mitte, n, fluss, baum


RICHTUNG_RAUSCHEN = 0.12     # Bogenmaß (rund 7°)


class Kamm:
    """Kämmt Haare über die Haarform: Gekämmte Richtung je Stelle (flussfeld), Wuchs knapp über der Haarform, bis sie
    endet; nie in das Gesicht (gesicht: Punkt → True, wenn gesperrt); unten: Höhe, bei der die Haare enden (Zopf: das
    Haar ist ab dem Nacken geflochten, das zeigt die Haarform selbst). Langes Haar fällt zusätzlich nach unten."""

    def __init__(self, PH, tri_h, pvt, pf, kopf_mitte, gesicht, lang, zufall_np, deckung=None, unten=None):
        self.mitte, self.n_tri, self.fluss, self.baum = flussfeld(PH, tri_h, pvt, pf, kopf_mitte, deckung)
        self.gesicht, self.lang, self.zufall_np, self.unten = gesicht, lang, zufall_np, unten
        self.schritt = 0.003

    def wachse(self, r, laenge_max, hub=0.0015, rauschen=RICHTUNG_RAUSCHEN):
        """Ein Haar ab r (Wurzel auf der Kopfhaut, oder ein Punkt auf der Haarform): Linie und gelaufene Länge.
        rauschen: größte Abweichung von der gekämmten Richtung (Bogenmaß), langsam längs des Haars wechselnd (gekämmtes
        Haar läuft nie ganz parallel)."""
        mitte, n_tri, fluss, baum, schritt = self.mitte, self.n_tri, self.fluss, self.baum, self.schritt
        z = self.zufall_np
        wellen = [(z.uniform(0.5, 1.0) / f_, z.uniform(4.0, 9.0) * f_, z.uniform(0, 6.28)) for f_ in (1.0, 2.3)]
        _, k = baum.query(r)
        p = mitte[k] + n_tri[k] * hub + (r - mitte[k]) - n_tri[k] * np.dot(r - mitte[k], n_tri[k])
        linie = [r, p.copy()]
        gelaufen = 0.0
        while gelaufen < laenge_max:
            dd, kk = baum.query(p, k=4)
            gw = 1.0 / (dd + 1e-4)
            f = (fluss[kk] * gw[:, None]).sum(0)
            if self.lang:
                f = f + np.array([0.0, -1.0, 0.0]) * 0.35
            nn = (n_tri[kk] * gw[:, None]).sum(0)
            nn /= (np.linalg.norm(nn) + 1e-9)
            f -= nn * np.dot(f, nn)
            f /= (np.linalg.norm(f) + 1e-9)
            if rauschen > 0.0:
                w_ = rauschen * sum(a_ * np.sin(k_ * gelaufen * 6.28 + p_) for a_, k_, p_ in wellen)    # Wellen 5–25 cm
                quer = np.cross(nn, f)
                f = f * np.cos(w_) + quer * np.sin(w_)
            q = p + f * schritt
            dq, kq = baum.query(q, k=4)
            gq = 1.0 / (dq + 1e-4)
            m_ = (mitte[kq] * gq[:, None]).sum(0) / gq.sum()
            seitlich = (q - m_) - nn * np.dot(q - m_, nn)
            if self.gesicht(q):
                # an der Sperre (Gesicht, Stirn) nicht alle auf derselben Linie enden lassen: zufällig 0,3–2,5 cm
                # früher (sonst schneidet die Reihe der Spitzen eine gerade Kante über die Stirn)
                kuerzer = int(self.zufall_np.uniform(0.003, 0.025) / schritt)
                if len(linie) - kuerzer >= 3:
                    del linie[len(linie) - kuerzer:]
                    gelaufen = max(0.0, gelaufen - kuerzer * schritt)
                break
            if dq[0] > 0.02 or np.linalg.norm(seitlich) > 0.015 or (self.unten is not None and q[1] < self.unten):
                break
            q = m_ + seitlich + nn * hub
            gelaufen += float(np.linalg.norm(q - p))
            p = q
            linie.append(p.copy())
        return np.array(linie), gelaufen


def wachse(kamm, PH, Vk, tri_k, kopf_mitte, anzahl, lang, zufall_np, fuell=0, dichte=None, flaum=0,
           flaum_laenge=(0.01, 0.025)):
    """Leithaare: Wurzeln auf der Kopfhaut unter der Haarform, gekämmt mit kamm (Kamm).
    fuell: so viele weitere Wurzeln, gleichmäßig auf der bedeckten Kopfhaut (für Füllsträhnen).
    dichte: Punkt → 0 … 1, Wurzeldichte am Haaransatz (läuft zur Haargrenze aus, siehe haargrenze); Wurzeln werden mit
    dieser Wahrscheinlichkeit behalten.
    flaum: so viele kurze, feine Haare (Länge flaum_laenge) im Band vor der Haargrenze, dort, wo die Dichte ausläuft.
    Gibt (Leithaare, Füllwurzeln, Flaumhaare) zurück."""
    from scipy.spatial import cKDTree
    gesicht = kamm.gesicht
    baum_h = cKDTree(PH)
    nor_k = mb._ecken_normalen(Vk, tri_k, kopf_mitte)
    d, j = baum_h.query(Vk)
    bedeckt = (d < 0.045) & (np.einsum("ij,ij->i", PH[j] - Vk, nor_k) > -0.003)
    tri_b = np.array([t for t in tri_k if bedeckt[t].all()])
    behalten = (lambda r: True) if dichte is None else (lambda r: zufall_np.random() < dichte(r))
    wachse_eins = kamm.wachse

    wurzeln, nw, _ = mb.flaechen_punkte(Vk, tri_b, anzahl * 3, zufall_np)
    haare = []
    for r in wurzeln:
        if len(haare) >= anzahl or gesicht(r) or not behalten(r):
            continue
        linie, gelaufen = wachse_eins(r, 0.7 if lang else 0.12)
        if gelaufen >= 0.008:
            haare.append(linie)
    fw, _, _ = mb.flaechen_punkte(Vk, tri_b, max(fuell, 1) * 3, zufall_np)
    fw = np.array([w for w in fw if not gesicht(w) and behalten(w)][:fuell]).reshape(-1, 3)
    # Flaum: im Band, in dem die Dichte ausläuft, kurze feine Haare dicht an der Haut (der Haaransatz endet nicht mit
    # einer Kante, sondern mit immer weniger und immer kürzeren Haaren)
    flaum_h = []
    if flaum > 0 and dichte is not None:
        fl_w, _, _ = mb.flaechen_punkte(Vk, tri_b, flaum * 40, zufall_np)
        for r in fl_w:
            if len(flaum_h) >= flaum or gesicht(r):
                continue
            g = dichte(r)
            if g <= 0.0 or g >= 1.0 or zufall_np.random() > 4.0 * g * (1.0 - g) + 0.05:
                continue
            linie, gelaufen = wachse_eins(r, zufall_np.uniform(*flaum_laenge) * (0.5 + 0.5 * g), hub=0.0006)
            if gelaufen >= 0.004:
                flaum_h.append(linie)
    return haare, fw, flaum_h


def haargrenze(PH, Vk, tri_k, kopf_mitte, sperre, saat, band=0.012, tri_h=None, pvt=None, pf=None, deckung=None):
    """Haaransatz (Phase 2.3): Abstand jedes Kopfhautpunkts zur Haargrenze (0 außerhalb des Haars), die Grenze durch
    ein festes Rauschen je Frisur um bis zu 4 mm unregelmäßig (keine gezeichnete Linie). Bedeckt ist die Kopfhaut wie
    in wachse (unter der Haarform), ohne die gesperrten Teile (Gesicht, Stirn). Gibt (Abstand je Kopfpunkt,
    Dichte(Punkt) → 0 … 1) zurück; die Dichte steigt über band von der Grenze an weich auf 1."""
    from scipy.spatial import cKDTree
    nor_k = mb._ecken_normalen(Vk, tri_k, kopf_mitte)
    # Haarform nur, wo ihre Textur deckt (die Formen von MakeHuman reichen stellenweise als durchsichtige Fläche weit in
    # die Stirn; dort wuchsen sonst einzelne Strähnen als Insel vor der Haargrenze)
    form = PH if tri_h is None else flussfeld(PH, tri_h, pvt, pf, kopf_mitte, deckung)[0]
    d, j = cKDTree(form).query(Vk)
    bedeckt = (d < 0.045) & (np.einsum("ij,ij->i", form[j] - Vk, nor_k) > -0.003)
    bedeckt &= np.array([not sperre(v) for v in Vk])
    zufall = np.random.default_rng(saat)
    wellen = [(zufall.normal(size=3) * zufall.uniform(60, 160), zufall.uniform(0, 6.28), zufall.uniform(0.5, 1.0))
              for _ in range(5)]

    def rausch(p):
        return sum(a * np.sin(np.dot(k, p) + ph) for k, ph, a in wellen) / sum(a for _, _, a in wellen)

    frei = Vk[~bedeckt]
    abst = cKDTree(frei).query(Vk)[0] if len(frei) else np.full(len(Vk), 1.0)
    abst = np.where(bedeckt, abst + 0.004 * np.array([rausch(v) for v in Vk]), 0.0)
    abst = np.maximum(abst, 0.0)
    baum_k = cKDTree(Vk)

    def dichte(p):
        dd, kk = baum_k.query(p, k=3)
        w = 1.0 / (dd + 1e-4)
        a = float((abst[kk] * w).sum() / w.sum())
        g = min(1.0, a / band)
        return g * g * (3.0 - 2.0 * g)
    return abst, dichte, d


# Bart: schmalere Karten, dicht an der Haut
BART_LAGEN = [
    (0.0008, (0.0022, 0.0036), (0, 1, 2), 1.0, 0.25, 0.0),
    (0.0020, (0.0022, 0.0035), (3, 4, 5), 1.0, 0.4, 0.0),
    (0.0032, (0.002, 0.0035), (6, 7), 0.2, 0.35, 0.001),    # wenige lose Haare (viele zerfallen in Pünktchen)
]


# Bart: Streuung der Wuchsrichtung je Haar und Krümmung je Schritt (Bogenmaß)
BART_STREUUNG = 0.35
BART_KRUEMMUNG = 0.12


def fuellstraehnen(leit, wurzeln, PH, nor_fl, sperre=None, versatz_max=0.02, buendel=0.6):
    """Füllsträhnen zwischen den Leithaaren (nur für die Darstellung, 2.5): Jede beginnt an ihrer Wurzel (gleichmäßig
    auf der Kopfhaut verteilt). Ihr Verlauf ist aus den bis zu drei Leithaaren mit den nächsten Wurzeln gemischt
    (Gewicht nach dem Abstand der Wurzeln, beide Linien nach ihrer Länge gleich unterteilt), mit dem Versatz der eigenen
    Wurzel; so laufen benachbarte Strähnen gleich und kreuzen sich nicht (vorher folgte jede einem einzigen Leithaar,
    Nachbarn mit verschiedenem Leithaar liefen schräg übereinander und bildeten Treppen). Zur Spitze hin läuft sie zum
    nächsten Leithaar zusammen (buendel: Anteil an der Spitze; Büschel). In der Bewegung folgt sie dem nächsten
    Leithaar (keine zusätzliche Physik). sperre: Punkt → True, wenn gesperrt (Gesicht); dort endet sie, ebenso wo sie
    sich mehr als 1,5 cm von der Haarform entfernt (sonst hingen z. B. am Ohr Strähnen als Koteletten herab). Wurzeln
    weiter als versatz_max vom nächsten Leithaar bleiben leer.
    Gibt (Linien, Leithaar je Linie, Stellen je Linie) zurück, die Leithaare selbst zuerst. Stellen: je Punkt der Linie
    die Stelle auf ihrem Leithaar (0 Wurzel … 1 Spitze, nach Länge); eine gekürzte Füllsträhne endet so nicht bei 1,
    sondern dort, wo sie am Leithaar endet (sonst folgte ihr Ende in der Bewegung der Spitze des Leithaars)."""
    from scipy.spatial import cKDTree
    baum = cKDTree(PH)
    linien, zu = [np.asarray(l_) for l_ in leit], list(range(len(leit)))
    stellen = [stellen_auf(l_) for l_ in linien]
    if len(leit) == 0 or len(wurzeln) == 0:
        return linien, zu, stellen
    def gleich(k, t):
        """Teil von Leithaar k auf der Haarform (ab Punkt 1; Punkt 0 ist die Wurzel, bei langen Frisuren bis 4 cm
        darunter) nach seiner Länge an den Stellen t, und seine Höhe über der Haarform dort."""
        auf = linien[k][1:]
        gl = np.stack([np.interp(t, stellen_auf(auf), auf[:, a]) for a in range(3)], axis=1)
        _, jg = baum.query(gl)
        return gl, np.einsum("ij,ij->i", gl - PH[jg], nor_fl[jg])

    baum_w = cKDTree(np.array([l_[0] for l_ in linien]))
    dd, nn_ = baum_w.query(wurzeln, k=min(3, len(leit)))
    dd, nn_ = np.atleast_2d(dd), np.atleast_2d(nn_)
    zufall = np.random.default_rng(len(leit) * 7 + len(wurzeln))
    for w, d3, h3 in zip(wurzeln, dd, nn_):
        h = int(h3[0])
        if len(linien[h]) < 3 or d3[0] > versatz_max:
            continue
        nutz = [k for k in range(len(h3)) if d3[k] <= versatz_max * 1.6 and len(linien[h3[k]]) >= 3]
        g = np.array([1.0 / (d3[k] ** 2 + 1e-6) for k in nutz])
        g /= g.sum()
        # so fein unterteilt wie das nächste Leithaar (etwa 3 mm; das Kürzen an der Sperre zählt in Punkten); gemischt
        # wird der Teil auf der Haarform, mit dem Versatz der eigenen Wurzel gegen die gemischten Wurzeln
        t = np.linspace(0.0, 1.0, len(linien[h]) - 1)
        gl = [gleich(int(h3[k]), t) for k in nutz]
        wurzel_mix = sum(g_ * linien[int(h3[k])][0] for g_, k in zip(g, nutz))
        q = sum(g_ * l_ for g_, (l_, _) in zip(g, gl)) + (w - wurzel_mix)
        # zur Spitze zum nächsten Leithaar (Büschel)
        b = buendel * zufall.uniform(0.6, 1.2)
        q = q + (gl[0][0] - q) * b * (t ** 1.5)[:, None]          # gl[0]: das nächste Leithaar (h)
        # auf die Höhe der Leithaare über der Haarform zurück (die Mischung liegt sonst innen)
        _, jj = baum.query(q)
        n_q = nor_fl[jj]
        soll = sum(g_ * hoehe_ for g_, (_, hoehe_) in zip(g, gl))
        ist = np.einsum("ij,ij->i", q - PH[jj], n_q)
        q = q + n_q * (soll - ist)[:, None]
        q = np.vstack([w[None, :], q])
        st_h = np.concatenate([[0.0], np.interp(t, stellen_auf(linien[h][1:]), stellen[h][1:])])
        abst_f, _ = baum.query(q)
        weg = [k for k in range(2, len(q)) if abst_f[k] > 0.015]
        if weg:
            q = q[:weg[0]]
        if sperre is not None:
            gesperrt = [k for k in range(1, len(q)) if sperre(q[k])]
            if gesperrt:
                # wie in wachse: an der Sperre zufällig früher enden (keine gerade Kante aus Spitzen)
                # (bleiben keine drei Punkte vor der Sperre, entfällt die Strähne: sonst läge ein Rest im Gesicht)
                q = q[:gesperrt[0] - int(zufall.integers(1, 9))]
        if len(q) >= 3:
            linien.append(q)
            zu.append(h)
            stellen.append(st_h[:len(q)].copy())
    return linien, zu, stellen


def straehne_punkte(linie, abstand=0.003):
    """Punkte entlang einer Linie, höchstens abstand auseinander."""
    linie = np.asarray(linie)
    seg = np.linalg.norm(np.diff(linie, axis=0), axis=1)
    s_ = np.concatenate([[0.0], np.cumsum(seg)])
    ziele = np.linspace(0.0, s_[-1], max(2, int(s_[-1] / abstand) + 1))
    return np.stack([np.interp(ziele, s_, linie[:, a]) for a in range(3)], axis=1)


LUECKE_RADIUS = 0.006          # eine Stelle der Haarform gilt als bedeckt, wenn eine Strähne so nah vorbeiläuft
LUECKEN_HOECHSTENS = 900


def luecken_fuellen(kamm, leit, linien, zuordnung, stellen, lang):
    """Lücken über der Haarform füllen (2.5): Die Leit- und Füllsträhnen wachsen von der Kopfhaut aus in Kämmrichtung;
    wo die Haare auseinanderlaufen (Wirbel, Scheitel), kreuzt keine die Mitte, dort sah man die glatte Haarform. Die
    sichtbare Haarform (Stützstellen des Kamms) wird abgetastet; jede Stelle ohne Strähne näher als LUECKE_RADIUS
    bekommt eine Strähne, die dort auf der Haarform beginnt und gekämmt weiterläuft (Karten beginnen gut 1 cm davor,
    siehe karten_einer_frisur, und ihre Wurzeln im Atlas laufen weich ein). Jede folgt in der Bewegung dem Leithaar mit
    dem nächsten Punkt, an der Stelle des jeweils nächsten Punkts darauf. Hängt an linien, zuordnung und stellen an."""
    from scipy.spatial import cKDTree
    orte = kamm.mitte
    baum = cKDTree(orte)
    bedeckt = np.zeros(len(orte), bool)

    def decke(linie):
        for treffer in baum.query_ball_point(straehne_punkte(linie), LUECKE_RADIUS):
            bedeckt[treffer] = True

    for l_ in linien:
        decke(l_)
    lp, lh, ls = [], [], []
    for h, l_ in enumerate(leit):
        l_ = np.asarray(l_)
        lp.append(l_)
        lh += [h] * len(l_)
        ls.append(stellen_auf(l_))
    baum_l = cKDTree(np.vstack(lp))
    lh = np.array(lh)
    zufall = kamm.zufall_np
    neu = 0
    for i in zufall.permutation(len(orte)):
        if bedeckt[i] or neu >= LUECKEN_HOECHSTENS:
            continue
        laenge = zufall.uniform(0.08, 0.25) if lang else zufall.uniform(0.03, 0.07)
        linie, gelaufen = kamm.wachse(orte[i].copy(), laenge)
        bedeckt[i] = True
        if gelaufen < 0.01:
            continue
        _, k = baum_l.query(linie[0])
        h = int(lh[k])
        g = np.asarray(leit[h])
        _, kk = cKDTree(g).query(linie)
        linien.append(linie)
        zuordnung.append(h)
        stellen.append(ls[h][kk])
        decke(linie)
        neu += 1
    return neu


def flaum_zuordnen(flaum_h, leit):
    """Jedes Flaumhaar folgt dem Leithaar mit der nächsten Wurzel; Stelle auf dem Leithaar nach der eigenen Länge
    (Flaum liegt am Anfang des Leithaars). Gibt (Leithaar je Linie, Stellen je Linie) zurück."""
    from scipy.spatial import cKDTree
    baum_w = cKDTree(np.array([np.asarray(l_)[0] for l_ in leit]))
    zu, st = [], []
    for l_ in flaum_h:
        _, h = baum_w.query(np.asarray(l_)[0])
        seg = np.linalg.norm(np.diff(np.asarray(l_), axis=0), axis=1)
        s_ = np.concatenate([[0.0], np.cumsum(seg)])
        lang_h = float(np.linalg.norm(np.diff(np.asarray(leit[h]), axis=0), axis=1).sum())
        zu.append(int(h))
        st.append(np.clip(s_ / max(lang_h, 1e-6), 0.0, 1.0))
    return zu, st


def stellen_auf(linie):
    """Stelle jedes Punkts auf der Linie nach Länge (0 … 1)."""
    seg = np.linalg.norm(np.diff(np.asarray(linie), axis=0), axis=1)
    s_ = np.concatenate([[0.0], np.cumsum(seg)])
    return s_ / max(float(s_[-1]), 1e-9)


# je Lage zusätzliche zufällige Anhebung einer Karte (m): Strähnen liegen nicht alle gleich hoch, so entsteht Volumen
# mit Schatten zwischen den Strähnen statt einer glatten Kappe
HUB = (0.0, 0.003, 0.005)


def karten_einer_frisur(PH, tri_h, leit, nor_fl, zufall, lagen=None, vorlauf=0.012, spitze=0.35, woelbung=0.0,
                        hub=(0.0, 0.0, 0.0), zuordnung=None, breite_faktor=1.0, stellen=None, dichte=None,
                        reihe_kurz=1, mindest=0.003, wurzel=0.0):
    """Karten entlang der Leithaare: Ecken, Normalen, UV, Dreiecke, je Ecke (Leithaar, Stelle 0–1).
    spitze: um diesen Anteil wird die Karte zur Spitze schmaler (Bart stärker: kurze Karten wirken sonst eckig).
    woelbung: Querschnitt gewölbt (Mitte um diesen Anteil der Breite angehoben, drei Ecken je Glied) wie ein Büschel;
    0 für flache Karten (Bart). hub: je Lage zufällige Anhebung der ganzen Karte bis zu diesem Wert.
    zuordnung: Leithaar je Linie (Füllsträhnen folgen einem Leithaar), sonst die Nummer der Linie; breite_faktor:
    Kartenbreite (schmaler, wenn Füllsträhnen die Fläche mit decken); stellen: je Linie und Punkt die Stelle auf dem
    Leithaar (für die Physik; sonst die Stelle auf der Linie selbst); dichte: Punkt → 0 … 1, Wurzeldichte am Haaransatz:
    Karten mit Wurzeln vor der Haargrenze sind schmaler, haben keinen Vorlauf und laufen an der Wurzel weich ein.
    reihe_kurz: Atlasreihe für Karten unter 7 cm (1 kurz, 2 kraus für den Bart).
    mindest: kürzere Linien bekommen keine Karte.
    wurzel: um diesen Anteil ist die Karte an der Wurzel schmaler (weitet sich bis 30 % der Länge; Bart: sonst beginnt
    jede Karte mit einer geraden, stumpfen Kante wie ein Streichholz).
    Die Zahl der Karten steht danach in karten_einer_frisur.zahl."""
    karten_einer_frisur.zahl = 0
    from scipy.spatial import cKDTree
    baum = cKDTree(PH)
    P, N, UV, T, LH = [], [], [], [], []
    for lage, (abst, (b0, b1), spalten, anteil, dreh, absteh) in enumerate(lagen or LAGEN):
        for nr, linie in enumerate(leit):
            if zufall.random() > anteil:
                continue
            h = zuordnung[nr] if zuordnung is not None else nr
            linie = np.asarray(linie)
            st = np.asarray(stellen[nr]) if stellen is not None else stellen_auf(linie)
            g0 = 1.0 if dichte is None else dichte(linie[0])
            # innere und mittlere Lage beginnen gut 1 cm vor der Wurzel (gegen die Wuchsrichtung, auf der Haarform):
            # so überlappen die Karten am Scheitel und am Wirbel, statt dort eine Lücke zu lassen
            # Liegt die Haarform weit über der Wurzel (Scheitel langer Frisuren, bis 4 cm), beginnt die Karte an der
            # Wurzel selbst und steigt zur Haarform auf, mit etwas Vorlauf über den Scheitel (sonst ein kahler Streifen)
            sprung = float(np.linalg.norm(linie[1] - linie[0])) if len(linie) > 2 else 0.0
            if g0 < 0.95:
                pass                       # am Haaransatz: Karte beginnt an der Wurzel (kein Vorlauf über die Stirn)
            elif lage < 2 and sprung > 0.008:
                d0 = linie[1] - linie[0]
                d0 = d0 / (np.linalg.norm(d0) + 1e-9)
                linie = np.vstack([(linie[0] - d0 * 0.006)[None, :], linie[0][None, :], linie[1:]])
                st = np.concatenate([[0.0], st])
            elif lage < 2 and len(linie) > 2:
                d0 = linie[2] - linie[1]
                d0 = d0 / (np.linalg.norm(d0) + 1e-9)
                vor = linie[1] - d0 * vorlauf
                _, jv = baum.query(vor)
                vor = PH[jv] + nor_fl[jv] * 0.0015 + (vor - PH[jv]) - nor_fl[jv] * np.dot(vor - PH[jv], nor_fl[jv])
                linie = np.vstack([vor[None, :], linie[1:]])
            seg = np.linalg.norm(np.diff(linie, axis=0), axis=1)
            laenge = float(seg.sum())
            if laenge < mindest:
                continue
            s_ = np.concatenate([[0.0], np.cumsum(seg)])
            # Glieder bei langen Strähnen zur Wurzel dichter (dort biegt sich das Haar um den Kopf; gleich lange Glieder
            # von 8 cm schnitten durch die Haarform), unten, wo es gerade hängt, länger
            exp_ = 1.0 + float(np.clip((laenge - 0.15) / 0.3, 0.0, 1.0))
            ziele = s_[-1] * np.linspace(0.0, 1.0, GLIEDER + 1) ** exp_
            mitte = np.stack([np.interp(ziele, s_, linie[:, a]) for a in range(3)], axis=1)
            stelle = np.interp(ziele, s_, st)          # Stelle auf dem Leithaar je Glied (Physik)
            breite = zufall.uniform(b0, b1) * (0.8 if laenge < 0.06 else 1.0) * breite_faktor * (0.55 + 0.45 * g0)
            spalte = zufall.choice(spalten)
            reihe = reihe_kurz if laenge < 0.07 else 0
            # Im Atlas beginnen die Haare gestaffelt (bis 14 % der Kartenlänge): bei langen Karten so viel davon
            # überspringen, dass die Staffelung etwa 1,5 cm lang bleibt (sonst bis 9 cm fast durchsichtig: kahler Scheitel)
            v0 = max(0.0, 0.14 - 0.015 / laenge) if reihe == 0 else 0.0
            v0 *= g0                       # am Haaransatz die gestaffelten Wurzeln des Atlas zeigen (weicher Beginn)
            winkel = zufall.uniform(-dreh, dreh)
            # einzelne Strähnen der äußeren Lage stehen deutlich weiter ab (Silhouette nicht wie geschnitten)
            absteh_k = absteh * (zufall.uniform(2.5, 4.0) if absteh > 0 and zufall.random() < 0.12 else 1.0)
            heben = zufall.uniform(0.0, hub[min(lage, len(hub) - 1)])
            spalten_u = ((-1, 0.0), (0, 0.5), (1, 1.0)) if woelbung > 0 else ((-1, 0.0), (1, 1.0))
            je = len(spalten_u)
            karten_einer_frisur.zahl += 1
            basis = len(P)
            for k in range(GLIEDER + 1):
                t = float(ziele[k] / max(s_[-1], 1e-9))       # Stelle auf der Strähne (Länge), auch für die Physik
                _, j = baum.query(mitte[k])
                n = nor_fl[j]
                d = (mitte[min(k + 1, GLIEDER)] - mitte[max(k - 1, 0)])
                d = d / (np.linalg.norm(d) + 1e-9)
                quer = np.cross(n, d)
                quer /= (np.linalg.norm(quer) + 1e-9)
                # leicht um die Wuchsrichtung gedreht (Lagen nicht alle flach), außen zur Spitze abstehend
                quer_d = quer * np.cos(winkel) + n * np.sin(winkel)
                p = mitte[k] + n * (abst + absteh_k * t * t + heben * min(1.0, t * 3.0))
                halb = breite * 0.5 * (1.0 - spitze * t) * (1.0 - wurzel * (1.0 - min(1.0, t / 0.3)))
                for sgn, u in spalten_u:
                    P.append(p + quer_d * halb * sgn + n * (breite * woelbung * (1 - sgn * sgn)))
                    N.append(n)
                    r0, rh = REIHEN[reihe]
                    UV.append(((spalte + 0.02 + 0.96 * u) / SPALTEN, r0 + rh * (0.005 + v0 + (0.99 - v0) * t)))
                    LH.append((h, float(stelle[k]), lage))
            for k in range(GLIEDER):
                for q in range(je - 1):
                    a = basis + je * k + q
                    T += [(a, a + je, a + 1), (a + 1, a + je, a + je + 1)]
    return np.array(P), np.array(N), np.array(UV), np.array(T, dtype=np.int64), LH


TIEFE_VOLL = 0.03       # ab 3 cm unter der äußeren Hülle des Haars gilt eine Ecke als ganz innen


def tiefe_im_volumen(P, mitte):
    """Tiefe jeder Ecke unter der äußeren Hülle der Frisur (0 außen … 1 tief): je Richtung vom Kopf aus (Raster
    48 × 24 über Länge und Breite) der größte Abstand der Ecken, über die Nachbarn geglättet; die Tiefe ist der Abstand
    zu dieser Hülle. Vorgebacken für die Selbstverschattung (Licht dringt nur wenige Zentimeter ins Haar)."""
    from scipy.ndimage import maximum_filter, uniform_filter
    q = np.asarray(P, np.float64) - mitte
    r = np.linalg.norm(q, axis=1) + 1e-9
    laenge = np.arctan2(q[:, 0], q[:, 2])
    breite = np.arcsin(np.clip(q[:, 1] / r, -1, 1))
    NL, NB = 48, 24
    il = np.clip(((laenge + np.pi) / (2 * np.pi) * NL).astype(int), 0, NL - 1)
    ib = np.clip(((breite + np.pi / 2) / np.pi * NB).astype(int), 0, NB - 1)
    huelle = np.zeros((NB, NL))
    np.maximum.at(huelle, (ib, il), r)
    huelle = maximum_filter(huelle, size=3, mode=("nearest", "wrap"))
    huelle = uniform_filter(huelle, size=3, mode=("nearest", "wrap"))
    return np.clip((huelle[ib, il] - r) / TIEFE_VOLL, 0.0, 1.0)


def haut_gewichte(mh):
    """Knochengewichte je Ecke des Grundkörpers wie im Bauskript (MakeHuman default_weights.mhw, auf die
    Quaternius-Knochen zusammengelegt): Liste von {Knochenname: Gewicht}."""
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    mh_eltern = {b: d["parent"] for b, d in skel["bones"].items() if d["parent"]}
    gw = json.loads((mh / "rigs" / "default_weights.mhw").read_text())["weights"]
    je_ecke = {}
    for b, liste in gw.items():
        q = mb.mh_zu_q(b, mh_eltern)
        for i, wt in liste:
            d = je_ecke.setdefault(int(i), {})
            d[q] = d.get(q, 0.0) + wt
    return je_ecke


def haut_knochen(bindung, haut_gew):
    """Gewichte je Ecke eines hautnahen Stücks: die der drei Ecken seines Bindungsdreiecks, baryzentrisch gemischt,
    höchstens vier Knochen. Ergibt (Knochentabelle, [(4 Nummern, 4 Gewichte)])."""
    tabelle, nummer, je = [], {}, []
    for idx, w, _ in bindung:
        d = {}
        for e, x in zip(idx, w):
            for q, g in haut_gew.get(int(e), {"Head": 1.0}).items():
                d[q] = d.get(q, 0.0) + float(x) * g
        p = sorted(d.items(), key=lambda kv: -kv[1])[:4]
        sm = sum(g for _, g in p) or 1.0
        for q, _ in p:
            if q not in nummer:
                nummer[q] = len(tabelle)
                tabelle.append(q)
        j4 = [nummer[q] for q, _ in p] + [0] * (4 - len(p))
        w4 = [g / sm for _, g in p] + [0.0] * (4 - len(p))
        je.append((tuple(j4), tuple(w4)))
    return tabelle, je


def main():
    mh, sysa = Path(sys.argv[1]), Path(sys.argv[2])
    haut_gew = haut_gewichte(mh)
    vv, flaechen, koerper_ids, um, s, kopf_gelenk, hals_gelenk = neutraler_kopf(mh)
    V = um(vv)
    tri_body = np.array(mb.dreiecke([e for g, e, _ in flaechen if g in ("body", "helper-hair")]))
    flaeche = Flaeche(V, tri_body)
    masse = {k: abs(vv[a][ax] - vv[b][ax]) for k, (a, b, ax) in MASSE.items()}
    kopf_ids = np.array([i for i in koerper_ids if V[i][1] > hals_gelenk[1] + 0.03])
    idx_ = {e: k for k, e in enumerate(kopf_ids)}
    tri_k = np.array([[idx_[a] for a in t] for t in mb.dreiecke([e for g, e, _ in flaechen if g == "body"]) if all(a in idx_ for a in t)])
    kopf_mitte = V[kopf_ids].mean(0)
    # Gesicht frei halten: unterhalb der Brauen (+1 cm) und vor den Ohren keine Haare
    pe_b, _, _, _, _ = mb.passe_proxy(sysa / "eyebrows" / "eyebrow001" / "eyebrow001.mhclo", vv)
    brauen = um(pe_b)
    brauen_y = float(brauen[:, 1].max()) + 0.01
    brauen_z = float(brauen[:, 2].min()) - 0.025
    # seitlich nur so breit wie die Brauen: langes Haar fällt neben dem Gesicht herab (vorher endete es dort schon auf
    # Augenhöhe, darunter sah man nur die glatte Haarform)
    brauen_x = float(np.abs(brauen[:, 0] - kopf_mitte[0]).max()) + 0.004
    gesicht = lambda q: q[1] < brauen_y and q[2] > brauen_z and abs(q[0] - kopf_mitte[0]) < brauen_x
    # kurzes Haar: endet gut 2 cm über den Brauen (sonst hängen einzelne Strähnen als Spitze in die Stirn)
    stirn = lambda q: q[1] < brauen_y + 0.02 and q[2] > brauen_z
    # Körperflächen (Kopfhaut-Schicht, Bart) und Kopf für den Haaransatz
    from scipy.spatial import cKDTree
    koerper_fl = [(e, t) for g, e, t in flaechen if g == "body"]
    _, vt_all, _ = mb.lies_obj(mh / "3dobjs" / "base.obj")
    tri_body = np.array(mb.dreiecke([e for e, _ in koerper_fl]))
    nor_body = mb._ecken_normalen(V, tri_body, kopf_mitte)
    # Schichten auf der Haut (Kopfhaut, Bart, Bartschatten) nur an die Haut binden: an die nächste Fläche einschließlich
    # der Haar-Hilfshülle gebunden, hingen Ecken am Nacken an der Hülle, die sich anders verformt (Fläche frei in der
    # Luft hinter dem Hals)
    flaeche_haut = Flaeche(V, tri_body)
    baum_kopf = cKDTree(V[kopf_ids])
    nor_kopf = mb._ecken_normalen(V[kopf_ids], tri_k, kopf_mitte)
    stuecke, info = [], {}
    for d in sorted((sysa / "hair").iterdir()):
        datei = d / f"{d.name}.mhclo"
        if not datei.exists():
            continue
        pe, bezug, pvt, pf, _ = mb.passe_proxy(datei, vv)
        PH = um(pe)
        tri_h = np.array(mb.dreiecke([e for _, e, _ in pf]))
        lang = d.name.startswith(("long", "braid", "ponytail", "bob", "afro"))
        zufall = random.Random(zlib.crc32(d.name.encode()))
        zufall_np = np.random.default_rng(zufall.randrange(1 << 30))
        from PIL import Image
        hm_h = mb.lies_material(d / f"{d.name}.mhmat")
        tex = d / hm_h.get("diffuseTexture", f"{d.name}_diffuse.png")
        deckung = np.asarray(Image.open(tex).convert("RGBA"), np.float32)[:, :, 3] / 255.0 if tex.exists() else None
        sperre = gesicht if lang else stirn
        abst_k, dichte, form_abst = haargrenze(PH, V[kopf_ids], tri_k, kopf_mitte, sperre, zlib.crc32(d.name.encode()),
                                               tri_h=tri_h, pvt=np.asarray(pvt), pf=pf, deckung=deckung)
        kamm = Kamm(PH, tri_h, np.asarray(pvt), pf, kopf_mitte, sperre, lang, zufall_np, deckung,
                    unten=float(kopf_gelenk[1]) if d.name.startswith("braid") else None)
        leit, fuell_w, flaum_h = wachse(kamm, PH, V[kopf_ids], tri_k, kopf_mitte, 380 if lang else 420, lang, zufall_np,
                                        fuell=760 if lang else 420, dichte=dichte, flaum=FLAUM_ANZAHL,
                                        flaum_laenge=(0.012, 0.03) if lang else (0.006, 0.016))
        nor_h = mb._ecken_normalen(PH, tri_h, kopf_mitte)
        print(d.name, "Leithaare: mittlere Länge %.1f cm, längstes %.1f cm" % (
            100 * np.mean([np.linalg.norm(np.diff(l_, axis=0), axis=1).sum() for l_ in leit]),
            100 * max(np.linalg.norm(np.diff(l_, axis=0), axis=1).sum() for l_ in leit)))
        # Füllsträhnen: langes Haar doppelt, kurzes einfach so viele wie Leithaare (decken den Oberkopf, der sonst nur
        # die glatte Haarform zeigt)
        linien, zuordnung, stellen = fuellstraehnen(leit, fuell_w, PH, nor_h, gesicht if lang else stirn, 0.03 if lang else 0.012)
        # Lücken (2.5): wo über der sichtbaren Haarform keine Strähne liegt (Wirbel, Scheitel), weitere Strähnen
        zahl_vorher = len(linien)
        luecken_fuellen(kamm, leit, linien, zuordnung, stellen, lang)
        zahl_luecken = len(linien) - zahl_vorher
        P, N, UV, T, LH = karten_einer_frisur(PH, tri_h, linien, nor_h, zufall, woelbung=0.15, hub=HUB,
                                              zuordnung=zuordnung, breite_faktor=0.65 if lang else 0.75, stellen=stellen,
                                              dichte=dichte, mindest=MINDEST_STRAEHNE)
        zahl_karten = karten_einer_frisur.zahl
        # Flaum am Haaransatz (2.3): feine kurze Haare, jedes folgt dem Leithaar mit der nächsten Wurzel
        if flaum_h:
            zu_f, st_f = flaum_zuordnen(flaum_h, leit)
            Pf, Nf, UVf, Tf, LHf = karten_einer_frisur(PH, tri_h, flaum_h, nor_h, zufall, FLAUM_LAGEN, vorlauf=0.0,
                                                       spitze=0.6, zuordnung=zu_f, stellen=st_f)
            T = np.vstack([T, Tf + len(P)])
            P, N, UV = np.vstack([P, Pf]), np.vstack([N, Nf]), np.vstack([UV, UVf])
            LH = LH + [(h_, t_, 2) for h_, t_, _ in LHf]       # als äußere Lage (hell, nicht im Schatten)
            zahl_karten += karten_einer_frisur.zahl
        # Tiefe im Haarvolumen (2.6) je Ecke für die Selbstverschattung im Shader
        tiefe = tiefe_im_volumen(P, kopf_mitte)
        LH = [(h_, t_, l_, float(z_)) for (h_, t_, l_), z_ in zip(LH, tiefe)]
        bindung = [flaeche.binde(p) for p in P]
        schl = f"haarkarten/{d.name}"
        stuecke.append((schl, P, N, UV, T, bindung, LH))
        info[schl] = {"frisur": d.name, "lang": lang, "leithaare": len(leit), "straehnen": len(linien),
                      "karten": zahl_karten, "flaum": len(flaum_h),
                      "luecken": zahl_luecken}
        print(d.name, len(leit), "Leithaare,", zahl_karten, "Karten (davon", len(flaum_h), "Flaum,", zahl_luecken,
              "Lückensträhnen),", len(P), "Ecken")
        # Haarform unter den Karten (die Haarform von MakeHuman) mit Leithaar und Stelle je Ecke: sie bewegt sich mit
        # den Karten (sonst bliebe z. B. der feste Schweif des Pferdeschwanzes im Wind stehen). Ecken weiter als 3 cm
        # von jedem Leithaar bleiben am Kopf (Stelle 0).
        from scipy.spatial import cKDTree as _Baum
        lp, lh = [], []
        for h, linie in enumerate(leit):
            linie = np.asarray(linie)
            seg = np.linalg.norm(np.diff(linie, axis=0), axis=1)
            s_ = np.concatenate([[0.0], np.cumsum(seg)])
            for k in range(len(linie)):
                lp.append(linie[k])
                lh.append((h, s_[k] / max(s_[-1], 1e-6)))
        baum_l = _Baum(np.array(lp))
        paare, quelle_f, uv_f, tri_f = {}, [], [], []
        for _, ecken, uvs in pf:
            ids = []
            for e, t in zip(ecken, uvs):
                if (e, t) not in paare:
                    paare[(e, t)] = len(quelle_f)
                    quelle_f.append(e)
                    uv_f.append((pvt[t][0], 1.0 - pvt[t][1]))
                ids.append(paare[(e, t)])
            for k in range(1, len(ids) - 1):
                tri_f.append((ids[0], ids[k], ids[k + 1]))
        P_f = PH[quelle_f].copy()
        # Am Haaransatz sinkt die Haarform auf die Haut (2.3): Dort, wo die Wurzeldichte ausläuft, liegt sonst ihre
        # Kante als Stufe über der Stirn; abgesenkt verschwindet sie hinter der Haut (sie wird ohnehin einige
        # Millimeter zurückversetzt gezeichnet), und es bleiben Kopfhaut-Tönung, Flaum und Karten
        da, ja = baum_kopf.query(P_f)
        for i in range(len(P_f)):
            if da[i] > 0.015 or (lang and P_f[i][1] < brauen_y + 0.02):     # (langes Haar: Seiten bleiben, s. u.)
                continue
            g = min(1.0, abst_k[ja[i]] / ANSATZ_BAND)
            g = g * g * (3.0 - 2.0 * g)
            n_ = nor_kopf[ja[i]]
            auf_haut = P_f[i] - n_ * np.dot(P_f[i] - V[kopf_ids][ja[i]], n_) + n_ * 0.0002
            P_f[i] = auf_haut + (P_f[i] - auf_haut) * g
        abst, naechst = baum_l.query(P_f)
        # Deckung der Haarform je Ecke (2.3; Daten z, im Shader mal Alpha): Sie ist nur Unterlage unter den Karten.
        # Wo keine Karte in der Nähe liegt (z. B. der Pony der Haarform weiter über der Stirn als die gekürzten
        # Strähnen), läuft sie aus; sonst bliebe sie dort als flacher, gezackter Block stehen
        dk, _ = _Baum(P).query(P_f)
        deck_f = np.clip((0.025 - dk) / 0.013, 0.0, 1.0)
        deck_f = deck_f * deck_f * (3.0 - 2.0 * deck_f)
        # und am Haaransatz: Dort werden die Karten schmal und licht, zwischen ihnen soll Kopfhaut zu sehen sein, nicht die
        # flache Form; sie setzt erst etwa 3 cm hinter der Haargrenze ein (nur dicht über der Haut, nicht bei
        # herabhängendem Haar)
        # (kurzes Haar: auch der Pony, der bis 4 cm von der Stirn absteht)
        for i in range(len(P_f)):
            # (langes Haar nur über der Stirn: an den Seiten fällt es von weiter oben herab, die Form bleibt dort)
            if da[i] < (0.02 if lang else 0.04) and (not lang or P_f[i][1] > brauen_y + 0.02):
                ga = float(np.clip((abst_k[ja[i]] - 0.015) / 0.02, 0.0, 1.0))
                deck_f[i] *= ga * ga * (3.0 - 2.0 * ga)
        LH_f = [(lh[j][0], lh[j][1] if a < 0.03 else 0.0, 2.0 * float(df)) for a, j, df in zip(abst, naechst, deck_f)]
        schl_f = f"haarform/{d.name}"
        stuecke.append((schl_f, P_f, nor_h[quelle_f], np.array(uv_f), np.array(tri_f, dtype=np.int64),
                        [flaeche.binde(p) for p in P_f], LH_f))
        info[schl_f] = {"frisur": d.name, "haarform": True}
        # Kopfhaut (2.3): dünne Schicht über der Haut unter dem Haar, in der Haarfarbe getönt (Haarstoppeln, Schatten
        # der Haare), zur Haargrenze weich auslaufend; nur wo die Haarform dicht über der Haut liegt (nicht an Ohren
        # und Wangen neben herabfallendem Haar)
        ton_k = {}
        for k_, e in enumerate(kopf_ids):
            if abst_k[k_] <= 0.0:
                continue
            g = min(1.0, abst_k[k_] / 0.025)       # breiter als die Wurzeldichte: keine sichtbare Kante der Tönung
            nah_form = float(np.clip((0.045 - form_abst[k_]) / 0.015, 0.0, 1.0))
            ton_k[int(e)] = g * g * (3.0 - 2.0 * g) * nah_form
        fl_k = [(ecken, uvs) for ecken, uvs in koerper_fl if any(ton_k.get(int(e), 0.0) > 0.0 for e in ecken)
                and all(int(e) in idx_ for e in ecken)]
        paare, quelle_k, uv_k, tri_kh = {}, [], [], []
        for ecken, uvs in fl_k:
            ids = []
            for e, t in zip(ecken, uvs):
                if (e, t) not in paare:
                    paare[(e, t)] = len(quelle_k)
                    quelle_k.append(e)
                    uv_k.append((vt_all[t][0], 1.0 - vt_all[t][1]))
                ids.append(paare[(e, t)])
            for k in range(1, len(ids) - 1):
                tri_kh.append((ids[0], ids[k], ids[k + 1]))
        if tri_kh:
            P_k = V[quelle_k] + nor_body[quelle_k] * 0.0003
            schl_k = f"kopfhaut/{d.name}"
            stuecke.append((schl_k, P_k, nor_body[quelle_k], np.array(uv_k), np.array(tri_kh, dtype=np.int64),
                            [flaeche_haut.binde(p) for p in P_k],
                            [("farbe", 1.0, 1.0, 1.0, ton_k.get(int(e), 0.0)) for e in quelle_k]))
            info[schl_k] = {"frisur": d.name, "kopfhaut": True}
    # Bart: Bartmaske der Haut (werkzeuge/mensch_bauen.py, bearbeite_haut) je Körperecke
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        hm = mb.lies_material(sysa / "skins" / "young_caucasian_male" / "young_caucasian_male.mhmat")
        _, masken = mb.bearbeite_haut(sysa / "skins" / "young_caucasian_male" / hm["diffuseTexture"], Path(tmp),
                                      koerper_fl, vt_all, V, kopf_gelenk, True, random.Random(1), {"bart": "0.5"})
    bart = masken["bart"]
    # Höhe des Mundes: die tiefste Ecke der Oberlippe ist etwa der Mundspalt (Mitte des Gesichts, vorn)
    vorn_mitte = [i for i in koerper_ids if abs(V[i][0] - kopf_mitte[0]) < 0.01 and V[i][2] > kopf_mitte[2] + 0.05
                  and abs(V[i][1] - kopf_gelenk[1]) < 0.12]
    nase_spitze = max(vorn_mitte, key=lambda i: V[i][2])
    mund_y = float(V[nase_spitze][1]) - 0.032
    baum_k = cKDTree(V[koerper_ids])
    ids_k = np.array(koerper_ids)
    for art, schwelle, anzahl, l0, l1 in (("voll", 0.25, 2400, 0.012, 0.024), ("kurz", 0.4, 2200, 0.004, 0.008)):
        tri_b = np.array([t for t in tri_body if bart[t].mean() > schwelle * 0.6])
        zufall = random.Random(zlib.crc32(art.encode()))
        zufall_np = np.random.default_rng(zufall.randrange(1 << 30))
        wz, nw, wahl = mb.flaechen_punkte(V, tri_b, anzahl * 8, zufall_np)
        mw = np.clip((bart[tri_b].mean(1)[wahl] - schwelle * 0.6) / (schwelle * 0.8), 0, 1)
        # sonst jede vierte Wurzel (die vierfache Zahl dient nur dem dichteren Schnurrbart)
        sonst = ~((wz[:, 1] > mund_y) & (wz[:, 2] > kopf_mitte[2] + 0.04))
        halb = zufall_np.random(len(wz)) < 0.25
        if art != "voll":            # kurzer Bart: über der Lippe nur doppelt so dicht (sonst ein dunkler Block)
            sonst = sonst | (zufall_np.random(len(wz)) < 0.5)
        weg = sonst & ~halb
        wz, nw, mw = wz[~weg], nw[~weg], mw[~weg]
        # über dem Mund (Schnurrbart) dichter: dort ist die Maske schmal und schwach, sonst bleiben nur Flecken
        oben = (wz[:, 1] > mund_y) & (wz[:, 2] > kopf_mitte[2] + 0.04) & (mw > 0.05)
        behalten = zufall_np.random(len(wz)) < np.where(oben, 0.9 if art == "voll" else 0.45, mw * mw * (3 - 2 * mw) * 0.6)
        wz, nw, mw = wz[behalten], nw[behalten], mw[behalten]
        nw[np.einsum("ij,ij->i", nw, wz - kopf_mitte) < 0] *= -1
        hoch = wz[:, 1].max()
        leit_b = []
        for r, n, m_ in zip(wz, nw, mw):
            # vorn am Kinn länger, unter dem Kinn und an den Wangen kürzer, am Rand kürzer
            kinn = np.clip((r[2] - kopf_mitte[2] - 0.03) / 0.06, 0, 1) * np.clip((hoch - r[1]) / 0.06, 0, 1)
            # zum Rand der Bartfläche kürzer (weicher Übergang zur Haut statt harter Kante)
            L = zufall.uniform(l0, l1) * (1.0 + 0.8 * kinn) * (0.3 + 0.7 * m_) * (0.5 if n[1] < -0.4 else 1.0)
            d = np.array([0.0, -1.0, 0.15])
            # Schnurrbart (über dem Mund, vorn): kurz und zur Seite nach außen, nicht über die Lippen
            if r[1] > mund_y and r[2] > kopf_mitte[2] + 0.04:
                L *= 0.85
                d = np.array([np.sign(r[0] - kopf_mitte[0] + 1e-6) * 0.35, -0.9, 0.15])
            # jedes Barthaar wächst etwas anders und krümmt sich (Bart ist nicht gekämmt): Richtung um die Normale
            # gedreht, je Schritt weiter gekrümmt
            winkel0 = zufall.gauss(0.0, BART_STREUUNG)
            kruemmung = zufall.uniform(-BART_KRUEMMUNG, BART_KRUEMMUNG)
            linie = [r]
            p = r.copy()
            for schritt_b in range(6):
                _, j = baum_k.query(p)
                nn = nor_body[ids_k[j]]
                dd = d - nn * np.dot(d, nn)
                dd /= (np.linalg.norm(dd) + 1e-9)
                w_ = winkel0 + kruemmung * schritt_b
                dd = dd * np.cos(w_) + np.cross(nn, dd) * np.sin(w_)
                p = p + dd * (L / 6)
                _, j = baum_k.query(p)
                q = V[ids_k[j]]
                nn = nor_body[ids_k[j]]
                p = q + (p - q) - nn * np.dot(p - q, nn) + nn * 0.001
                linie.append(p.copy())
            leit_b.append(np.array(linie))
        P, N, UV, T, LH = karten_einer_frisur(V[koerper_ids], None, leit_b, nor_body[koerper_ids], zufall, BART_LAGEN, 0.003, 0.7,
                                              reihe_kurz=2, wurzel=0.5)
        bindung = [flaeche_haut.binde(p) for p in P]
        schl = f"bartkarten/{art}"
        stuecke.append((schl, P, N, UV, T, bindung, LH))
        info[schl] = {"bart": art, "leithaare": len(leit_b), "karten": karten_einer_frisur.zahl}
        print("Bart", art, len(leit_b), "Leithaare,", karten_einer_frisur.zahl, "Karten")
    # Bartschatten: dünne Schicht 0,4 mm über der Haut der Bartfläche; Deckung je Ecke aus der Bartmaske (Alpha der
    # Eckfarbe, weich zum Rand); tönt die Haut unter dem Bart dunkler, keine helle Haut zwischen den Karten
    fl_s = [(e, t) for e, t in koerper_fl if bart[e].mean() > 0.015]
    paare, quelle_s, uv_s, tri_s = {}, [], [], []
    for ecken, uvs in fl_s:
        ids = []
        for e, t in zip(ecken, uvs):
            if (e, t) not in paare:
                paare[(e, t)] = len(quelle_s)
                quelle_s.append(e)
                uv_s.append((vt_all[t][0], 1.0 - vt_all[t][1]))
            ids.append(paare[(e, t)])
        for k in range(1, len(ids) - 1):
            tri_s.append((ids[0], ids[k], ids[k + 1]))
    P_s = V[quelle_s] + nor_body[quelle_s] * 0.0004

    # Bartmaske für den Schatten über die Nachbarn geglättet: weicher, breiter Übergang zur Haut statt harter Kante
    glatt = np.asarray(bart, np.float64).copy()
    nachbarn = [[] for _ in range(len(V))]
    for a_, b_, c_ in tri_body:
        nachbarn[a_] += [b_, c_]
        nachbarn[b_] += [a_, c_]
        nachbarn[c_] += [a_, b_]
    for _ in range(6):
        neu_g = glatt.copy()
        for i in set(int(e) for e in quelle_s):
            if nachbarn[i]:
                neu_g[i] = 0.5 * glatt[i] + 0.5 * float(np.mean(glatt[nachbarn[i]]))
        glatt = neu_g

    # Abstand (in Kanten) zum Rand der Schicht: dort läuft die Deckung auf null aus, sonst bleibt eine harte, gezackte
    # Kante entlang der Dreiecke
    from collections import Counter, deque
    kanten = Counter()
    for ecken, _ in fl_s:
        for k in range(len(ecken)):
            kanten[tuple(sorted((ecken[k], ecken[(k + 1) % len(ecken)])))] += 1
    nb_s = {}
    for (a_, b_), _ in kanten.items():
        nb_s.setdefault(a_, set()).add(b_)
        nb_s.setdefault(b_, set()).add(a_)
    rand_abst = {e: 0 for (a_, b_), z in kanten.items() if z == 1 for e in (a_, b_)}
    schlange = deque(rand_abst)
    while schlange:
        e = schlange.popleft()
        for f in nb_s[e]:
            if f not in rand_abst:
                rand_abst[f] = rand_abst[e] + 1
                schlange.append(f)

    def schatten_alpha(e):
        g = float(np.clip((glatt[e] - 0.03) / 0.35, 0, 1))
        a = g * g * (3 - 2 * g)
        # über der Oberlippe dichter getönt (dort ist die Maske schwach, der Schnurrbart sonst strichig)
        if V[e][1] > mund_y and V[e][2] > kopf_mitte[2] + 0.04 and bart[e] > 0.04:
            g2 = float(np.clip((glatt[e] - 0.02) / 0.08, 0, 1))
            a = max(a, g2 * g2 * (3 - 2 * g2))
            # die Oberlippe ist schmal (Rand an Nase und Lippe): kürzer ausblenden als an den Wangen
            r = min(1.0, rand_abst.get(e, 9) / 2.0)
            return a * r * (2 - r)
        r = min(1.0, rand_abst.get(e, 9) / 3.0)
        return a * r * r * (3 - 2 * r)
    stuecke.append(("bartschatten/haut", P_s, nor_body[quelle_s], np.array(uv_s), np.array(tri_s, dtype=np.int64),
                    [flaeche_haut.binde(p) for p in P_s],
                    [("farbe", 1.0, 1.0, 1.0, schatten_alpha(e)) for e in quelle_s]))
    info["bartschatten/haut"] = {"schatten": True}
    with open(ZIEL / "haar.bin", "wb") as f:
        f.write(b"PRSA")
        f.write(struct.pack("<II", 2, len(stuecke)))
        for schl, P, N, UV, T, bindung, LH in stuecke:
            schreibe_text(f, schl)
            f.write(struct.pack("<I", len(P)))
            for idx, w, off in bindung:
                f.write(struct.pack("<3I3f3f", *[int(x) for x in idx], *[float(x) for x in w], *[float(x) for x in off / s]))
            for k in ("x", "y", "z"):
                a, b, _ = MASSE[k]
                f.write(struct.pack("<IIf", a, b, float(masse[k])))
            f.write(struct.pack("<I", len(P)))
            f.write(np.arange(len(P), dtype="<u4").tobytes())
            uv_obj = np.asarray(UV, np.float64).copy()
            uv_obj[:, 1] = 1.0 - uv_obj[:, 1]               # wie OBJ (v nach oben); die Anbindung dreht zurück
            f.write(uv_obj.astype("<f4").tobytes())
            f.write(struct.pack("<I", len(T)))
            f.write(T.astype("<u4").tobytes())
            # Knochen: Haar und Haarform starr am Kopf; die hautnahen Schichten (Kopfhaut, Bartschatten, Bartkarten)
            # mit den Gewichten der Haut unter ihnen, sonst stehen sie am Hals und hinter dem Kiefer von der Haut ab,
            # wenn sich der Hals biegt (die Haut dort hängt anteilig am Halsknochen)
            if schl.split("/")[0] in ("kopfhaut", "bartschatten", "bartkarten"):
                tabelle, je = haut_knochen(bindung, haut_gew)
            else:
                tabelle, je = ["Head"], [((0, 0, 0, 0), (1.0, 0.0, 0.0, 0.0))] * len(P)
            f.write(struct.pack("<I", len(tabelle)))
            for n in tabelle:
                schreibe_text(f, n)
            for j4, w4 in je:
                f.write(struct.pack("<4H4f", *j4, *w4))
            # Daten je Ecke (Kennung 2: in voller Genauigkeit, die Engine gibt sie als CUSTOM0 mit, denn Eckfarben
            # haben nur 8 Bit): x Stelle auf dem Leithaar (0 Wurzel … 1 Spitze), y Nummer des Leithaars, z Lage
            # (0 innen, 0,5 Mitte, 1 außen), w 1 + Tiefe im Haarvolumen (0 außen … 1 tief, 2.6; w ≥ 1 heißt gültige
            # Daten). Reine Farbteile (nur Einträge ("farbe", r, g, b, a), z. B. der
            # Bartschatten) bleiben Kennung 1.
            nur_farbe = all(e[0] == "farbe" for e in LH)
            f.write(struct.pack("<B", 1 if nur_farbe else 2))
            f.write(np.array([e[1:] if e[0] == "farbe" else (e[1], float(e[0]), e[2] / 2.0, 1.0 + (e[3] if len(e) > 3 else 0.0))
                              for e in LH],
                             "<f4").tobytes())
            f.write(struct.pack("<I", 0))
    (ZIEL / "haar.bin.gz").write_bytes(gzip.compress((ZIEL / "haar.bin").read_bytes(), 9))
    (ZIEL / "haar.bin").unlink()
    (ZIEL / "haar.json").write_text(json.dumps(info, indent=1))
    print(f"{len(stuecke)} Frisuren, {(ZIEL / 'haar.bin.gz').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
