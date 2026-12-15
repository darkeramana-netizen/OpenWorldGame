"""Körperbehaarung für den Figurenbaukasten (PERSONA, Menschenmodell M3): eine Maske im UV des MakeHuman-Körpers, in
der jedes einzelne Haar gezeichnet ist (wie Stoppeln und Kurzbart, B2, werkzeuge/groom/bart_haut.py), keine
Zusatzschicht. Der Hautshader (szenen/figuren/haut_groom.gdshader, koerperhaar_maske) mischt die Haarfarbe der Figur
ein.

Jedes Haar bekommt einen Rang (0 … 1). Der Shader zeigt nur Haare mit Rang unter der Behaarung der Figur
(PersonaBau.koerperhaar): Bei schwach behaarten Leuten sind es nur Unterarme, Unterschenkel, Achseln und Scham, bei
stark behaarten Männern kommen Brust, Bauch und zuletzt Schultern und Rücken dazu. Die Ränge sind je Gegend
verschoben (Unterschenkel früh, Rücken spät), innerhalb einer Gegend gleichverteilt: Die Dichte wächst stetig.

Gegenden, Dichten (Haare je cm² bei voller Behaarung), Längen und Wuchsrichtungen nach dem Bild des erwachsenen
Menschen: Unterschenkel und Unterarme (Streckseite) mit Haaren zum Fuß bzw. zur Hand, Oberschenkel vorn und außen,
Handrücken und Zehen kurz, Brust um das Brustbein und die Warzen, Bauch als Streifen vom Nabel zur Scham, Achseln
und Scham dicht, lang und gekräuselt. Frauen: Achseln, Scham, feiner und heller Flaum an Unterarmen und Beinen
(im 17. Jahrhundert unrasiert).

Schreibt modelle/figuren/persona/haut_koerperhaar.png (4096², RGBA): R Deckung Mann, G Rang Mann, B Deckung Frau,
A Rang Frau (Rang 1 = kein Haar).

Beim Mann laufen die Schamhaare über den Ansatz von Penis und Sack weiter: Die Wurzeln werden auch auf dem Netz der
Genitalien (werkzeuge/persona_genitalien.py) gezogen und in dessen eigenem Feld der Maske gezeichnet.

Aufruf aus dem Projektordner:  python3 werkzeuge/persona_koerperhaar.py MH_DATA SYSASSETS [vorschau.png]
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mensch_bauen as mb  # noqa: E402
from persona_muskeln import Segment, gelenke, landmarken, teilgewichte, glatt, fenster, gauss  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona" / "haut_koerperhaar.png"
GROESSE = 4096
UEBER = 2              # überabgetastet gezeichnet
K_UV_GENITAL = 0.5     # UV je Meter im Feld der Genitalien (persona_genitalien.K_UV)
SACK_V = 0.551         # UV-v, ab dem das Feld dem Sack gehört (persona_genitalien.SACK_URSPRUNG)
D_MAX = 70.0           # höchste Dichte (Haare je cm²) für das Ziehen der Wurzeln


def gegenden(P, N, gew, J, frau):
    """je Wurzel: Dichte (je cm²), Länge (m), Durchmesser (m), Rangversatz, Krause (1/m) und Wuchsrichtung (3D, noch
    nicht in die Haut gelegt). P, N links gespiegelt (x ≥ 0)."""
    n = len(P)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    dichte = np.zeros(n)
    laenge = np.full(n, 0.008)
    dm = np.full(n, 6e-5)
    rang0 = np.zeros(n)              # Rang = rang0 + (1 − rang0) · Zufall · spanne
    spanne = np.ones(n)
    krause = np.full(n, 30.0)
    richtung = np.zeros((n, 3))
    vorn = glatt(-0.1, 0.35, N[:, 2])
    hinten = glatt(-0.1, 0.35, -N[:, 2])

    def setze(w, d, L, durch, r0, sp, kr, ri):
        """Gegend mit Gewicht w (0 … 1) übernimmt dort, wo sie stärker ist als die bisherige"""
        nimm = w * d > dichte
        dichte[nimm] = (w * d)[nimm]
        laenge[nimm] = L if np.isscalar(L) else L[nimm]
        dm[nimm] = durch
        rang0[nimm] = r0
        spanne[nimm] = sp
        krause[nimm] = kr if np.isscalar(kr) else kr[nimm]
        richtung[nimm] = ri[nimm]

    m = 1.0 - frau
    g = gew
    # ---- Unterschenkel: dicht vorn und außen, Wade etwas weniger; Haare zum Fuß, leicht nach außen
    s = Segment(P, J["knie"], J["knoechel"])
    ab = np.asarray(J["knoechel"]) - np.asarray(J["knie"])
    ab = np.tile(ab / np.linalg.norm(ab), (n, 1)) + np.array([0.25, 0.0, 0.0])
    w = g[:, 4] * fenster(s.t, 0.05, 0.97, 0.04) * (1.0 - 0.75 * glatt(0.7, 0.97, s.t)) * \
        (0.75 + 0.25 * np.cos(np.radians(s.w - 30)))
    setze(w, 30 * m + 14 * frau, 0.014 * m + 0.007 * frau, 6.5e-5 * m + 3.5e-5 * frau, 0.0, 0.55, 25.0, ab)
    # ---- Oberschenkel: vorn und außen, innen und hinten wenig
    s = Segment(P, J["huefte"], J["knie"])
    ab = np.asarray(J["knie"]) - np.asarray(J["huefte"])
    ab = np.tile(ab / np.linalg.norm(ab), (n, 1)) + np.array([0.2, 0.0, 0.0])
    w = g[:, 3] * fenster(s.t, 0.12, 1.0, 0.08) * (0.35 + 0.65 * np.clip(np.cos(np.radians(s.w - 40)), 0, 1))
    setze(w, 16 * m + 6 * frau, 0.011 * m + 0.006 * frau, 6e-5 * m + 3e-5 * frau, 0.15, 0.7, 25.0, ab)
    # ---- Unterarm: Streckseite (außen, hinten) dicht, Beugeseite wenig; Haare zur Hand und zur Elle hin
    s = Segment(P, J["ellbogen"], J["handgelenk"])
    ab = np.asarray(J["handgelenk"]) - np.asarray(J["ellbogen"])
    ab = np.tile(ab / np.linalg.norm(ab), (n, 1)) + np.array([0.0, 0.0, -0.3])
    w = g[:, 2] * fenster(s.t, -0.05, 0.97, 0.1) * (0.25 + 0.75 * np.clip(np.cos(np.radians(s.w - 120)), 0, 1))
    setze(w, 26 * m + 12 * frau, 0.011 * m + 0.005 * frau, 6e-5 * m + 3e-5 * frau, 0.0, 0.6, 30.0, ab)
    # ---- Oberarm: wenig, außen
    s = Segment(P, J["schulter"], J["ellbogen"])
    ab = np.asarray(J["ellbogen"]) - np.asarray(J["schulter"])
    ab = np.tile(ab / np.linalg.norm(ab), (n, 1))
    w = g[:, 1] * fenster(s.t, 0.35, 1.1, 0.15) * (0.3 + 0.7 * np.clip(np.cos(np.radians(s.w - 110)), 0, 1))
    setze(w * m, 10, 0.009, 5e-5, 0.35, 0.65, 30.0, ab)
    # ---- Handrücken und Finger (Grundglieder), Fußrücken und Zehen: kurz, nur beim Mann deutlich
    hand_ab = np.tile(np.asarray(J["handgelenk"]) - np.asarray(J["ellbogen"]), (n, 1))
    rueck = glatt(0.0, 0.5, -N[:, 2] * 0.5 + N[:, 0] * 0.5)          # Handrücken zeigt in der A-Haltung nach außen
    setze(g[:, 6] * rueck * m, 10, 0.007, 5e-5, 0.2, 0.7, 40.0, hand_ab)
    fuss_vor = np.tile(np.array([0.0, 0.0, 1.0]), (n, 1))
    setze(g[:, 7] * glatt(0.2, 0.6, N[:, 1]) * m, 6, 0.006, 5e-5, 0.3, 0.6, 40.0, fuss_vor)

    # ---- Rumpf (nur der Rumpfanteil der Gewichte)
    r = g[:, 0]
    nabel, xiph, kehle = J["nabel"], J["xiphoid"], J["kehle"]
    warze_y = J["brust"][1]
    # Brust: um das Brustbein, über die Warzen hinaus; Haare oben nach außen, unten zur Mitte und nach unten
    brust = vorn * m * np.clip(
        gauss(x, 0.045) * fenster(y, xiph - 0.02, kehle - 0.03, 0.04)
        + 0.8 * gauss(np.hypot(x - J["brust"][0] * 0.95, (y - warze_y) * 0.9), 0.05), 0, 1)
    seit = np.clip((y - warze_y) / 0.08, -1.0, 1.0) * 0.6
    ri = np.stack([(seit + 0.1) * glatt(0.0, 0.035, x), -np.ones(n), np.zeros(n)], 1)
    setze(r * brust, 34, 0.022, 7e-5, 0.3, 0.7, 70.0, ri)
    # Bauch: Streifen vom Brustbein über den Nabel zur Scham, unter dem Nabel breiter
    breite = np.where(y < nabel, 0.035, 0.018)
    streifen = vorn * m * gauss(x, breite) * fenster(y, J["scham"] + 0.02, xiph, 0.03)
    ri = np.stack([-0.25 * np.ones(n), -np.ones(n), np.zeros(n)], 1)
    setze(r * streifen, 30, 0.02, 6.5e-5, 0.2, 0.7, 60.0, ri)
    # Scham: dicht, lang, gekräuselt (Rang früh: jeder Erwachsene)
    # Scham: dicht, lang, gekräuselt (Rang früh: jeder Erwachsene). Ein Dreieck mit flacher Oberkante, nach unten
    # schmaler; beim Mann etwas breiter und in die Leisten auslaufend
    unten = J["scham"] - 0.065
    halb = 0.02 + (0.05 + 0.015 * m) * np.clip((y - unten) / 0.09, 0, 1)
    scham = glatt(-0.1, 0.3, N[:, 2]) * fenster(y, unten, J["scham"] + 0.03, 0.03) * \
        (1.0 - glatt(halb - 0.012, halb + 0.012, x))
    ri = np.stack([-0.2 * np.ones(n), -np.ones(n), np.zeros(n)], 1)
    setze((r + g[:, 3]) * scham, 60 * m + 45 * frau, 0.03 * m + 0.026 * frau, 8e-5, 0.0, 0.2, 400.0, ri)
    # Achseln: dicht, lang, wirr (Rang früh)
    achsel = np.asarray(J["schulter"]) + np.array([-0.035, -0.07, 0.0])
    a = gauss(np.linalg.norm(P - achsel, axis=1), 0.03)
    setze(np.clip(a * 1.3, 0, 1), 50, 0.03 * m + 0.022 * frau, 8e-5, 0.0, 0.2, 250.0,
          np.tile(np.array([0.0, -1.0, 0.0]), (n, 1)))
    # Schultern und Rücken: spät (nur sehr behaarte Männer), Haare nach unten und zur Mitte
    ruecken = hinten * m * (0.4 + 0.6 * glatt(kehle - 0.15, kehle - 0.02, y)) * fenster(y, J["kreuz"], kehle + 0.02, 0.04)
    ri = np.stack([-0.5 * np.ones(n), -np.ones(n), np.zeros(n)], 1)
    setze(r * ruecken, 10, 0.014, 6e-5, 0.8, 1.0, 50.0, ri)
    # Gesäß und Kreuz: wenig
    setze(g[:, 3] * hinten * m * fenster(y, J["scham"] - 0.12, J["kreuz"], 0.03), 5, 0.01, 5e-5, 0.55, 0.9, 40.0,
          np.tile(np.array([0.3, -1.0, 0.0]), (n, 1)))
    return dichte, laenge, dm, rang0, spanne, krause, richtung


def haare(mh, geschlecht, zufall, genital=None):
    v, vt, flaechen = mb.baue_koerper(mh, geschlecht, 30.0, 0.5, 0.5, 0.5)
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    V = v * 0.1
    koerper = [(e, t) for g_, e, t in flaechen if g_ == "body"]
    ids = sorted({i for e, _ in koerper for i in e})
    J = gelenke(v, skel)
    J.update(landmarken(V, ids, J))
    gew_e = teilgewichte(mh, len(V))
    # Dreiecke mit Lage und UV
    A, B, C, UA, UB, UC = [], [], [], [], [], []
    for e, t in koerper:
        if min(t) < 0:
            continue
        for j in range(1, len(e) - 1):
            A.append(e[0]); B.append(e[j]); C.append(e[j + 1])
            UA.append(vt[t[0]]); UB.append(vt[t[j]]); UC.append(vt[t[j + 1]])
    A, B, C = map(np.array, (A, B, C))
    UA, UB, UC = (np.array(u, float) * np.array([1.0, -1.0]) + np.array([0.0, 1.0]) for u in (UA, UB, UC))
    pa, pb, pc = V[A], V[B], V[C]
    ga, gb, gc = gew_e[A], gew_e[B], gew_e[C]
    ids_a = np.array(ids)
    n_koerper = len(A)
    anschluss, im_sack = np.full(n_koerper, -1.0), np.zeros(n_koerper, bool)
    texel = float(np.sqrt(0.5 * np.linalg.norm(np.cross(pb - pa, pc - pa), axis=1).sum() /
                          (0.5 * np.abs((UB - UA)[:, 0] * (UC - UA)[:, 1] - (UB - UA)[:, 1] * (UC - UA)[:, 0])).sum())) \
        / GROESSE
    if geschlecht > 0.5 and genital is not None:
        # Netz der Genitalien (eigenes UV-Feld): die Schamhaare laufen über den Ansatz von Penis und Sack weiter,
        # statt an der Kante zur Haut abzubrechen; Gewichte der nächsten Körperecke
        g_kopf, gE, gF, gUV, g_haut = genital
        X = np.c_[g_kopf.V[ids_a], np.ones(len(ids_a))]
        T, *_ = np.linalg.lstsq(X, V[ids_a], rcond=None)            # Kopf-Raum → Körper hier (affin)
        gV = np.c_[gE, np.ones(len(gE))] @ T
        _, nb = cKDTree(V[ids_a]).query(gV)
        gG = gew_e[ids_a[nb]]
        pa, pb, pc = (np.concatenate([p_, gV[gF[:, k]]]) for k, p_ in enumerate((pa, pb, pc)))
        UA, UB, UC = (np.concatenate([u_, gUV[gF[:, k]]]) for k, u_ in enumerate((UA, UB, UC)))
        ga, gb, gc = (np.concatenate([g_, gG[gF[:, k]]]) for k, g_ in enumerate((ga, gb, gc)))
        anschluss = np.r_[np.full(n_koerper, -1.0), g_haut[gF].mean(1)]     # Abstand zur Haut je Dreieck (m)
        im_sack = np.r_[np.zeros(n_koerper, bool), gUV[gF].mean(1)[:, 1] > SACK_V]
    fl = 0.5 * np.linalg.norm(np.cross(pb - pa, pc - pa), axis=1)
    # Wurzeln gleichmäßig mit D_MAX ziehen, dann nach der Dichte der Gegend ausdünnen
    zahl = zufall.poisson(fl * 1e4 * D_MAX)
    tri = np.repeat(np.arange(len(pa)), zahl)
    r1, r2 = zufall.random(len(tri)), zufall.random(len(tri))
    s1 = np.sqrt(r1)
    b = np.stack([1 - s1, s1 * (1 - r2), s1 * r2], 1)
    P = b[:, :1] * pa[tri] + b[:, 1:2] * pb[tri] + b[:, 2:] * pc[tri]
    fn = np.cross(pb - pa, pc - pa)
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    N = fn[tri]
    G = b[:, :1] * ga[tri] + b[:, 1:2] * gb[tri] + b[:, 2:] * gc[tri]
    links = P.copy()
    Nl = N.copy()
    if len(pa) > n_koerper:
        # für die Gegend zählt auf den Genitalien die Ausrichtung der Haut darunter (die Wurzel des Penis zeigt oben
        # nach oben, gehört aber zur Scham)
        kn = np.zeros_like(V)
        for k_ in (A, B, C):
            np.add.at(kn, k_, fn[:n_koerper])
        kn /= np.maximum(np.linalg.norm(kn, axis=1, keepdims=True), 1e-12)
        gen = tri >= n_koerper
        Nl[gen] = kn[ids_a[cKDTree(V[ids_a]).query(P[gen])[1]]]
    rechts = P[:, 0] < 0
    links[rechts, 0] *= -1
    Nl[rechts, 0] *= -1
    dichte, laenge, dm, rang0, spanne, krause, ri = gegenden(links, Nl, G, J, 1.0 - geschlecht)
    ri[rechts, 0] *= -1
    # Genitalien: die Scham nur nahe am Ansatz (in 1,5 cm ausklingend), auf dem Sack dazu wenige kurze Haare
    gen = tri >= n_koerper
    if gen.any():
        he = anschluss[tri[gen]]
        dichte[gen] *= np.clip(1.25 - he / 0.024, 0.0, 1.0)
        sack = im_sack[tri[gen]]
        dichte[gen] += np.where(sack, 3.0 * np.clip(1.0 - he / 0.05, 0.2, 1.0), 0.0) * (geschlecht > 0.5)
        laenge[gen] = np.where(sack & (he > 0.012), 0.012, laenge[gen])
    behalten = zufall.random(len(P)) < dichte / D_MAX
    P, N, tri, ri = P[behalten], N[behalten], tri[behalten], ri[behalten]
    # Meter je Bildpunkt der Maske an der Wurzel: im Feld der Genitalien gilt ihr eigener Maßstab
    px = np.where(tri >= n_koerper, 1.0 / (K_UV_GENITAL * GROESSE), texel)
    laenge, dm, rang0, spanne, krause = (a_[behalten] for a_ in (laenge, dm, rang0, spanne, krause))
    k = len(P)
    # Richtung in die Haut legen, je Haar gestreut
    ri = ri - (ri * N).sum(1, keepdims=True) * N
    ri /= np.maximum(np.linalg.norm(ri, axis=1, keepdims=True), 1e-9)
    q = np.cross(N, ri)
    a = np.radians(zufall.normal(0.0, 14.0, k))
    ri = ri * np.cos(a)[:, None] + q * np.sin(a)[:, None]
    laenge = laenge * np.exp(zufall.normal(0.0, 0.3, k))
    winkel = np.radians(np.clip(zufall.normal(22.0, 8.0, k), 5, 60))       # Haare liegen flach an
    sichtbar = laenge * np.cos(winkel)
    rang = rang0 + (1.0 - rang0) * zufall.random(k) * spanne
    # 3D → UV je Dreieck (lineare Abbildung der Dreiecksebene)
    e1, e2 = (pb - pa)[tri], (pc - pa)[tri]
    f1, f2 = (UB - UA)[tri], (UC - UA)[tri]
    uv0 = b[behalten, :1] * UA[tri] + b[behalten, 1:2] * UB[tri] + b[behalten, 2:] * UC[tri]
    return dict(P=P, N=N, ri=ri, q=np.cross(N, ri), e1=e1, e2=e2, f1=f1, f2=f2, uv0=uv0, sichtbar=sichtbar,
                dm=dm, rang=rang, krause=krause * np.exp(zufall.normal(0, 0.4, k)) * np.sign(zufall.random(k) - 0.5),
                texel=texel, px=px, gen=tri >= n_koerper)


def nach_uv(h, d3):
    """3D-Vektoren in der Ebene der Wurzeldreiecke → UV (kleinste Quadrate in der Basis e1, e2)"""
    e1, e2 = h["e1"], h["e2"]
    a11 = (e1 * e1).sum(1); a12 = (e1 * e2).sum(1); a22 = (e2 * e2).sum(1)
    b1 = (d3 * e1).sum(1); b2 = (d3 * e2).sum(1)
    det = a11 * a22 - a12 * a12
    s = (a22 * b1 - a12 * b2) / det
    t = (a11 * b2 - a12 * b1) / det
    return s[:, None] * h["f1"] + t[:, None] * h["f2"]


def zufall_t(n):
    return np.random.default_rng(5).random(n)


def maske(h):
    """Deckung und Rang [G, G] (Rang 1 ohne Haar)"""
    G = GROESSE * UEBER
    schritte = 5
    # gekrümmte Striche in der Haut: die Richtung dreht mit der Krause um die Normale
    L = h["sichtbar"]
    p3 = np.zeros((len(L), 3))
    uv = [h["uv0"] * G]
    for s in range(1, schritte + 1):
        a = (h["krause"] * L * (s - 0.5) / schritte)[:, None]
        p3 = p3 + (h["ri"] * np.cos(a) + h["q"] * np.sin(a)) * (L / schritte)[:, None]
        uv.append(uv[0] + nach_uv(h, p3) * G)
    uv = np.stack(uv, 1)                            # [k, schritte + 1, 2]
    # Haare über UV-Nähte hinweg (Strich viel länger als erwartet) weglassen
    m_px = h["px"] / UEBER
    strich = np.linalg.norm(uv[:, -1] - uv[:, 0], axis=1) * m_px
    gut = (L > m_px) & (strich < np.where(h["gen"], 1.6, 3.0) * L)
    uv, dm, rg, m_px = uv[gut], h["dm"][gut], h["rang"][gut], m_px[gut]
    # entlang jedes Strichs etwa ein Punkt je Bildpunkt; jeder Punkt deckt dm/px des Bildpunkts, Deckungen addieren
    # sich (dichte Gegenden wie die Scham decken die Haut ganz), der Rang ist das Minimum im Bildpunkt
    seg = np.linalg.norm(np.diff(uv, axis=1), axis=2)                     # [k, schritte]
    n = np.maximum(np.ceil(seg * 1.5).astype(int), 1)
    hi = np.repeat(np.arange(len(uv)), n.sum(1))
    si = np.repeat(np.tile(np.arange(schritte), len(uv)), n.ravel())
    start = np.repeat(np.cumsum(n.ravel()) - n.ravel(), n.ravel())
    t = (np.arange(len(si)) - start + zufall_t(len(si))) / np.repeat(n.ravel(), n.ravel())
    pkt = uv[hi, si] + (uv[hi, si + 1] - uv[hi, si]) * t[:, None]
    ix = np.clip(pkt[:, 0].astype(int), 0, G - 1)
    iy = np.clip(pkt[:, 1].astype(int), 0, G - 1)
    lin = iy * G + ix
    gewicht = dm[hi] / m_px[hi] * np.repeat((seg / n).ravel(), n.ravel())       # Strichlänge je Punkt in Bildpunkten
    summe = np.bincount(lin, weights=gewicht, minlength=G * G).reshape(G, G)
    rang = np.ones(G * G)
    np.minimum.at(rang, lin, rg[hi])
    rang = rang.reshape(G, G)
    print("  gezeichnet", int(gut.sum()), "von", len(L), "Punkte", len(lin))
    deck = 1.0 - np.exp(-summe)                                         # überlappende Haare decken nicht doppelt
    d = deck.reshape(GROESSE, UEBER, GROESSE, UEBER).mean((1, 3)).astype(np.float32)
    r = rang.reshape(GROESSE, UEBER, GROESSE, UEBER).min((1, 3)).astype(np.float32)
    return d, auffuellen(r, d)


def auffuellen(r, d):
    """Rang zwischen den Haaren aus der Umgebung auffüllen: Die Mipmaps mitteln sonst den Rang mit der 1 der kahlen
    Stellen, und die Haare verschwänden in der Ferne. Gewichtetes Mittel auf groben Stufen, die feinste gewinnt."""
    w = (d > 0.01).astype(np.float32)
    voll = np.ones_like(r)
    gesetzt = np.zeros_like(r, bool)
    for stufe in (8, 32, 128):
        g = GROESSE // stufe
        sw = w.reshape(g, stufe, g, stufe).sum((1, 3))
        sr = (r * w).reshape(g, stufe, g, stufe).sum((1, 3))
        m = np.where(sw > 0, sr / np.maximum(sw, 1e-6), 1.0).astype(np.float32)
        hoch = np.asarray(Image.fromarray(m).resize((GROESSE, GROESSE), Image.BILINEAR))
        ok = np.asarray(Image.fromarray((sw > 0).astype(np.float32)).resize((GROESSE, GROESSE), Image.BILINEAR)) > 0.99
        neu = ok & ~gesetzt
        voll[neu] = hoch[neu]
        gesetzt |= ok
    return np.where(w > 0, r, voll)


def main():
    mh = Path(sys.argv[1])
    sysa = Path(sys.argv[2])
    import persona_genitalien as pg
    g_kopf, _, gE, gF, gUV, _, g_haut, _ = pg.bauen(mh, sysa)
    zufall = np.random.default_rng(17)
    kanaele = []
    for geschlecht in (1.0, 0.0):
        h = haare(mh, geschlecht, zufall, (g_kopf, gE, gF, gUV, g_haut))
        d, r = maske(h)
        print("Geschlecht", geschlecht, "Haare", len(h["P"]), "Texel %.3f mm" % (h["texel"] * 1000),
              "bedeckt %.2f %%" % (100 * float((d > 0.02).mean())))
        kanaele += [d, r]
    bild = (np.stack(kanaele, 2) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(bild, "RGBA").save(ZIEL, optimize=True)
    print("geschrieben:", ZIEL, round(ZIEL.stat().st_size / 1e6, 1), "MB")
    if len(sys.argv) > 3:
        Image.fromarray(bild[..., 0]).resize((2048, 2048)).save(sys.argv[3])


if __name__ == "__main__":
    main()
