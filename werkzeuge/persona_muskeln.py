"""Muskelrelief für den Figurenbaukasten (PERSONA, Menschenmodell M2): eine Höhenkarte im UV des MakeHuman-Körpers,
die der Hautshader (szenen/figuren/haut_groom.gdshader) als Relief einmischt, je Figur nach Muskeln, Fett und
Geschlecht (PersonaBau.muskelrelief). Die Geometrie des Grundkörpers (rund 13 000 Ecken) trägt die großen Formen;
Furchen zwischen den Muskeln (Bauchmuskeln, Brustrand, Deltamuskel, Schienbein …) sind dafür zu fein.

Die Muskeln sind hier als Formen auf dem Körper beschrieben (eigene Arbeit nach anatomischen Vorlagen, CC0): am Rumpf
in Metern (Breite |x|, Höhe y; vorn und hinten getrennt), an Armen und Beinen in Segmentkoordinaten zwischen zwei
Gelenken (t längs, Winkel um die Achse: 0° vorn, +90° außen, ±180° hinten, −90° innen). Jeder Bildpunkt der Karte
bekommt seine Lage auf dem Körper (Rasterung der Dreiecke im UV), daraus die Höhe. Weil die Höhe aus der Lage kommt,
ist sie über die Nähte des UV hinweg stetig.

Schreibt modelle/figuren/persona/haut_muskeln.png (2048 px, RGB, 0,5 = keine Höhe, ±1 = ±H_MAX):
  R  Mann (Körper geschlecht 1)   G  Frau (geschlecht 0)   B  0
H_MAX steht in haut_groom.gdshader (MUSKEL_H) und hier.

Aufruf aus dem Projektordner:  python3 werkzeuge/persona_muskeln.py MH_DATA [vorschau.png]
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mensch_bauen as mb  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona" / "haut_muskeln.png"
GROESSE = 2048
H_MAX = 0.006          # m: ±6 mm


# ---------------------------------------------------------------- Rasterung

def raster(flaechen, vt, werte, g):
    """Werte je Ecke [n, k] linear über die Dreiecke ins UV [g, g, k]; dazu die Abdeckung [g, g]."""
    k = werte.shape[1]
    aus = np.zeros((g, g, k), np.float32)
    deckt = np.zeros((g, g), bool)
    for ecken, uvs in flaechen:
        if len(ecken) < 3 or min(uvs) < 0:
            continue
        for j in range(1, len(ecken) - 1):
            e = (ecken[0], ecken[j], ecken[j + 1])
            p = np.array([[vt[uvs[0]][0], 1 - vt[uvs[0]][1]], [vt[uvs[j]][0], 1 - vt[uvs[j]][1]],
                          [vt[uvs[j + 1]][0], 1 - vt[uvs[j + 1]][1]]]) * g - 0.5
            x0, y0 = np.floor(p.min(0)).astype(int)
            x1, y1 = np.ceil(p.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0)
            x1, y1 = min(x1, g - 1), min(y1, g - 1)
            if x1 < x0 or y1 < y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            a, b, c = p
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-12:
                continue
            l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d
            l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
            l3 = 1 - l1 - l2
            # etwas über den Rand (halber Bildpunkt), damit keine Lücken an den Kanten bleiben
            r = 0.5 / max(np.abs(p[:, 0] - p[:, 0].mean()).max() + np.abs(p[:, 1] - p[:, 1].mean()).max(), 1.0)
            innen = (l1 >= -r) & (l2 >= -r) & (l3 >= -r)
            if not innen.any():
                continue
            w = np.stack([l1, l2, l3], -1)[innen]
            w = np.clip(w, 0, None)
            w /= w.sum(1, keepdims=True)
            aus[ys[innen], xs[innen]] = w @ werte[list(e)]
            deckt[ys[innen], xs[innen]] = True
    return aus, deckt


def weich(bild, sigma):
    """Gaußsche Unschärfe (getrennt in x und y)"""
    r = int(3 * sigma + 0.5)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    aus = np.apply_along_axis(lambda z: np.convolve(z, k, "same"), 0, bild)
    return np.apply_along_axis(lambda z: np.convolve(z, k, "same"), 1, aus)


def ausdehnen(bild, deckt, schritte=12):
    """Werte über den Rand der Inseln hinaus fortsetzen (Mipmaps und Filter ziehen sonst Grau herein)."""
    bild = bild.copy()
    deckt = deckt.copy()
    for _ in range(schritte):
        summe = np.zeros_like(bild)
        anzahl = np.zeros(deckt.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            s = np.roll(np.roll(bild, dy, 0), dx, 1)
            d = np.roll(np.roll(deckt, dy, 0), dx, 1)
            summe += s * d[..., None]
            anzahl += d
        neu = (~deckt) & (anzahl > 0)
        bild[neu] = summe[neu] / anzahl[neu][:, None]
        deckt |= neu
    return bild


# ---------------------------------------------------------------- Bausteine

def glatt(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fenster(x, a, b, rand):
    """1 zwischen a und b, weich auslaufend über rand"""
    return glatt(a - rand, a + rand, x) * (1.0 - glatt(b - rand, b + rand, x))


def gauss(d, w):
    return np.exp(-(d / w) ** 2)


def abstand_linie(px, py, punkte):
    """Abstand der Punkte (px, py) zu einem Linienzug [(x, y), …] und Lage längs (0 … 1)"""
    best = np.full(px.shape, 1e9)
    laenge_bis = 0.0
    lage = np.zeros(px.shape)
    gesamt = sum(np.hypot(punkte[i + 1][0] - punkte[i][0], punkte[i + 1][1] - punkte[i][1]) for i in range(len(punkte) - 1))
    for i in range(len(punkte) - 1):
        ax, ay = punkte[i]
        bx, by = punkte[i + 1]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / l2, 0, 1)
        d = np.hypot(px - ax - t * dx, py - ay - t * dy)
        besser = d < best
        best = np.where(besser, d, best)
        lage = np.where(besser, (laenge_bis + t * np.sqrt(l2)) / gesamt, lage)
        laenge_bis += np.sqrt(l2)
    return best, lage


def furche(px, py, punkte, breite, tiefe, enden=0.08):
    """Rinne entlang eines Linienzugs (tiefe in m, negativ = vertieft), an den Enden auslaufend"""
    d, s = abstand_linie(px, py, punkte)
    return tiefe * gauss(d, breite) * fenster(s, 0.0, 1.0, enden)


def wulst(px, py, mx, my, rx, ry, hoehe):
    """weicher Buckel (Ellipse mit Halbachsen rx, ry)"""
    r = np.hypot((px - mx) / rx, (py - my) / ry)
    return hoehe * np.clip(1.0 - r * r, 0, 1) ** 2


class Segment:
    """Koordinaten an einem Glied: t längs von a nach b (0 … 1), Winkel um die Achse in Grad (0 vorn, +90 außen),
    Abstand von der Achse"""

    def __init__(self, P, a, b):
        a, b = np.asarray(a), np.asarray(b)
        d = b - a
        L = np.linalg.norm(d)
        d = d / L
        vorn = np.array([0.0, 0.0, 1.0]) - d[2] * d
        vorn /= np.linalg.norm(vorn)
        aussen = np.cross(d, vorn)
        if aussen[0] < 0:
            aussen = -aussen
        q = P - a
        self.t = q @ d / L
        r = q - np.outer(q @ d, d)
        self.w = np.degrees(np.arctan2(r @ aussen, r @ vorn))
        self.r = np.linalg.norm(r, axis=1)

    def winkel(self, mitte, breite):
        """Gewicht nach Winkelabstand (cos-Fenster)"""
        d = (self.w - mitte + 180.0) % 360.0 - 180.0
        return np.clip(np.cos(np.radians(d) * 90.0 / breite), 0, 1) * (np.abs(d) < breite)

    def buckel(self, t0, t1, mitte, breite, hoehe, rand=0.08):
        # längs ein Sinusbogen (Muskelbauch), quer das Winkelfenster
        s = np.clip((self.t - t0) / (t1 - t0), 0, 1)
        return hoehe * np.sin(np.pi * s) ** 1.5 * self.winkel(mitte, breite) * fenster(self.t, t0, t1, rand)

    def rinne(self, t0, t1, mitte, breite_grad, tiefe):
        d = (self.w - mitte + 180.0) % 360.0 - 180.0
        return tiefe * gauss(d, breite_grad) * fenster(self.t, t0, t1, 0.06)

    def schraeg(self, t0, w0, t1, w1, breite_grad, tiefe):
        """Rinne, die längs von Winkel w0 (bei t0) nach w1 (bei t1) wandert"""
        s = np.clip((self.t - t0) / (t1 - t0), 0, 1)
        m = w0 + (w1 - w0) * s
        d = (self.w - m + 180.0) % 360.0 - 180.0
        return tiefe * gauss(d, breite_grad) * fenster(self.t, t0, t1, 0.05)


# ---------------------------------------------------------------- Anatomie

def relief(P, N, gew, J, frau):
    """Höhe (m) je Punkt. P, N: Lage und Normale (Meter, MakeHuman-Achsen: y oben, +z vorn), Spiegelung auf links
    (x ≥ 0) schon gemacht. gew: Gewichte der Körperteile je Punkt (rumpf, oberarm, unterarm, oberschenkel,
    unterschenkel, kopf, hand, fuss). J: Gelenke (links). frau: 0 Mann, 1 Frau"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    vorn = glatt(-0.1, 0.35, N[:, 2])            # Vorderseite
    hinten = glatt(-0.1, 0.35, -N[:, 2])
    seite = 1.0 - np.abs(N[:, 2])
    h = np.zeros(len(P))
    m = 1.0 - frau          # nur beim Mann (Brust, Bauch in Feldern)
    k = 1.0 - 0.45 * frau   # bei der Frau weicher

    # ---- Rumpf vorn
    hr = np.zeros(len(P))
    nabel, xiph, kehle = J["nabel"], J["xiphoid"], J["kehle"]
    # Brustbein: Rinne in der Mitte zwischen den Brustmuskeln
    hr += furche(x, y, [(0.0, xiph + 0.02), (0.0, kehle - 0.05)], 0.012, -0.0025 * k) * vorn
    # großer Brustmuskel: Wölbung und unterer Rand (beim Mann eine deutliche Kante, bei der Frau unter der Brust)
    pec = wulst(x, y, 0.075, xiph + 0.055, 0.09, 0.075, 0.0045) * vorn * m
    hr += pec
    hr += furche(x, y, [(0.012, xiph + 0.005), (0.06, xiph - 0.012), (0.105, xiph - 0.008), (0.145, xiph + 0.02),
                        (0.165, xiph + 0.06)], 0.013, -0.0045) * vorn * m
    # Schlüsselbein als Grat, darüber die Grube
    hr += furche(x, y, [(0.022, kehle - 0.012), (0.08, kehle - 0.005), (0.14, kehle + 0.008)], 0.008, 0.0015 * k) * \
        glatt(-0.2, 0.3, N[:, 2])
    hr += furche(x, y, [(0.035, kehle + 0.012), (0.075, kehle + 0.02), (0.12, kehle + 0.028)], 0.012, -0.002 * k) * \
        glatt(-0.3, 0.3, N[:, 2]) * glatt(0.02, 0.035, x)
    # gerader Bauchmuskel: Mittellinie (Linea alba), seitliche Rinne (Linea semilunaris), drei Zwischensehnen
    hr += furche(x, y, [(0.0, nabel - 0.07), (0.0, xiph + 0.01)], 0.009, -0.0018 * k) * vorn
    hr += furche(x, y, [(0.08, xiph - 0.01), (0.078, nabel + 0.04), (0.066, nabel - 0.03), (0.035, nabel - 0.12)],
                 0.015, -0.0022 * k) * vorn
    for i, (hy, tiefe) in enumerate(((nabel + 0.02, -0.0012), (nabel + 0.085, -0.0016), (xiph - 0.035, -0.0015))):
        hr += furche(x, y, [(0.004, hy - 0.004), (0.035, hy), (0.07, hy + 0.008)], 0.009, tiefe) * vorn * m
        # die Felder dazwischen gewölbt
        hr += wulst(x, y, 0.038, hy + 0.033, 0.036, 0.032, 0.0014) * vorn * m * (i < 2)
    hr += wulst(x, y, 0.035, nabel - 0.045, 0.035, 0.045, 0.0010) * vorn * m
    # Leistenband und Beckenkamm („V“): von der Hüftspitze schräg zur Scham, darüber die schrägen Bauchmuskeln
    asis = J["asis"]
    hr += furche(x, y, [(asis[0] + 0.01, asis[1] + 0.03), (asis[0] - 0.02, asis[1] - 0.02), (0.06, J["scham"] + 0.03),
                        (0.03, J["scham"])], 0.012, -0.0035 * k) * glatt(-0.4, 0.2, N[:, 2])
    hr += wulst(x, y, asis[0] + 0.005, asis[1] + 0.06, 0.04, 0.06, 0.0018 * k) * (1 - hinten)
    # vorderer Sägemuskel: Finger an den seitlichen Rippen unter der Achsel (vorn-seitlich)
    for i in range(4):
        my = xiph + 0.035 - i * 0.03
        hr += wulst(x, y, 0.135 - i * 0.004, my, 0.02, 0.013, 0.0008) * seite * glatt(0.0, 0.4, N[:, 0]) * m

    # ---- Rumpf hinten
    # Wirbelsäule: Rinne zwischen den Rückenstreckern, die als zwei Stränge im Kreuz hervortreten
    hr += furche(x, y, [(0.0, J["kreuz"] - 0.02), (0.0, kehle + 0.02)], 0.013, -0.0038 * k) * hinten
    hr += wulst(x, y, 0.035, J["kreuz"] + 0.11, 0.028, 0.14, 0.0035 * k) * hinten
    # Grübchen über dem Kreuzbein
    hr += wulst(x, y, 0.03, J["kreuz"] + 0.005, 0.012, 0.012, -0.002) * hinten
    # Schulterblatt: Gräte (oben, schräg), Innenrand, unterer Winkel; Untergrätenmuskel als Wölbung
    sb = J["schulterblatt"]          # (x, y) Mitte des Schulterblatts
    hr += furche(x, y, [(sb[0] - 0.045, sb[1] + 0.05), (sb[0] + 0.02, sb[1] + 0.065), (sb[0] + 0.07, sb[1] + 0.07)],
                 0.014, 0.0022 * k) * hinten
    hr += furche(x, y, [(sb[0] - 0.045, sb[1] + 0.045), (sb[0] - 0.04, sb[1] - 0.03), (sb[0] - 0.01, sb[1] - 0.085)],
                 0.018, -0.0022 * k) * hinten
    hr += wulst(x, y, sb[0] + 0.01, sb[1], 0.045, 0.05, 0.0028 * k) * hinten
    # großer Rückenmuskel: Rand von der Achsel schräg nach innen unten, Trapez unterer Rand
    hr += furche(x, y, [(0.165, xiph + 0.07), (0.14, xiph - 0.02), (0.10, nabel + 0.02)], 0.024, -0.0014 * k) * hinten
    hr += wulst(x, y, 0.11, xiph + 0.02, 0.05, 0.08, 0.003 * k) * hinten
    hr += furche(x, y, [(0.0, xiph - 0.02), (0.05, xiph + 0.05), (0.09, sb[1] + 0.06)], 0.02, -0.0007 * k) * hinten
    # Achselhöhle frei lassen (dort stoßen Rumpf und Arm aneinander, das Relief gäbe harte Kanten)
    achsel = np.asarray(J["schulter"]) + np.array([-0.035, -0.075, 0.0])
    frei = glatt(0.03, 0.075, np.linalg.norm(P - achsel, axis=1))
    h += hr * gew[:, 0] * frei

    # ---- Hals (am Rumpf und am Kopf gewichtet): Kopfwender vom Warzenfortsatz zum Brustbein, Grube dazwischen
    hk = np.zeros(len(P))
    hk += furche(x, y, [(0.052, J["ohr"] - 0.04), (0.035, kehle + 0.06), (0.014, kehle + 0.005)],
                 0.010, 0.0022 * k) * glatt(-0.4, 0.3, N[:, 2]) * fenster(y, kehle - 0.01, J["ohr"], 0.02)
    hk += wulst(x, y, 0.0, kehle + 0.005, 0.014, 0.012, -0.0022) * vorn
    h += hk * (gew[:, 0] + gew[:, 5]) * glatt(J["kinn"] + 0.01, J["kinn"] - 0.02, y)

    # ---- Oberarm (Schulter → Ellbogen)
    s = Segment(P, J["schulter"], J["ellbogen"])
    ha = np.zeros(len(P))
    ha += s.buckel(-0.15, 0.5, 90.0, 150.0, 0.0028 * k)                   # Deltamuskel
    ha += s.schraeg(0.15, -40.0, 0.5, 80.0, 20.0, -0.0016 * k)           # Vorderrand des Deltamuskels
    ha += s.schraeg(0.15, 175.0, 0.5, 100.0, 20.0, -0.0012 * k)          # Hinterrand
    ha += s.buckel(0.35, 0.92, -10.0, 60.0, 0.003 * k)                   # Bizeps
    ha += s.buckel(0.3, 0.85, 175.0, 70.0, 0.0025 * k)                   # Trizeps
    ha += s.rinne(0.45, 0.9, 170.0, 14.0, -0.0010 * k)                   # Trizeps: Sehnenplatte (Hufeisen)
    ha += s.rinne(0.45, 0.92, 85.0, 18.0, -0.0014 * k)                   # zwischen Bizeps und Trizeps außen
    ha += s.rinne(0.3, 0.92, -95.0, 20.0, -0.0016 * k)                   # innen
    h += ha * gew[:, 1] * frei

    # ---- Unterarm (Ellbogen → Handgelenk)
    s = Segment(P, J["ellbogen"], J["handgelenk"])
    hu = np.zeros(len(P))
    hu += s.buckel(-0.05, 0.55, 45.0, 60.0, 0.0028 * k)                  # Oberarmspeichenmuskel, Strecker
    hu += s.buckel(0.0, 0.5, -70.0, 60.0, 0.002 * k)                     # Beuger
    hu += s.rinne(0.05, 0.95, 170.0, 12.0, -0.0010 * k)                  # Elle (Kante hinten)
    hu += s.rinne(0.5, 0.95, 0.0, 30.0, -0.0006 * k)                     # Sehnen zum Handgelenk flacher
    h += hu * gew[:, 2]

    # ---- Oberschenkel (Hüfte → Knie)
    s = Segment(P, J["huefte"], J["knie"])
    ho = np.zeros(len(P))
    ho += s.buckel(0.15, 0.85, 5.0, 40.0, 0.0022 * k)                    # gerader Schenkelmuskel
    ho += s.buckel(0.25, 0.9, 70.0, 50.0, 0.0025 * k)                    # äußerer Schenkelmuskel
    ho += s.buckel(0.62, 1.0, -45.0, 40.0, 0.0032 * k)                   # innerer: „Träne“ über dem Knie
    ho += s.rinne(0.25, 0.85, 35.0, 10.0, -0.0014 * k)                   # zwischen gerade und außen
    ho += s.rinne(0.2, 0.9, 100.0, 10.0, -0.0014 * k)                    # Iliotibialband
    ho += s.schraeg(0.05, 20.0, 0.95, -110.0, 10.0, -0.0014 * k)         # Schneidermuskel
    ho += s.buckel(0.1, 0.9, -110.0, 40.0, 0.0012 * k)                   # Adduktoren
    ho += s.buckel(0.25, 0.9, 175.0, 60.0, 0.002 * k)                    # Beuger hinten
    ho += s.rinne(0.45, 0.95, 178.0, 12.0, -0.0010 * k)
    # Kniescheibe mit Gruben daneben
    ho += s.buckel(0.95, 1.12, 0.0, 30.0, 0.0022)
    ho += s.buckel(0.97, 1.1, 40.0, 15.0, -0.0014) + s.buckel(0.97, 1.1, -40.0, 15.0, -0.0014)
    h += ho * gew[:, 3]

    # ---- Unterschenkel (Knie → Knöchel)
    s = Segment(P, J["knie"], J["knoechel"])
    hw = np.zeros(len(P))
    hw += s.buckel(0.08, 0.55, -150.0, 40.0, 0.0035 * k)                 # Wadenmuskel innen (tiefer)
    hw += s.buckel(0.06, 0.45, 150.0, 40.0, 0.003 * k)                   # außen
    hw += s.rinne(0.05, 0.42, 180.0, 12.0, -0.0012 * k)
    hw += s.buckel(0.4, 0.8, 180.0, 80.0, 0.0012 * k)                    # Schollenmuskel
    hw += s.rinne(0.1, 0.9, -12.0, 12.0, 0.0010)                         # Schienbeinkante
    hw += s.buckel(0.08, 0.6, 35.0, 30.0, 0.0018 * k)                    # vorderer Schienbeinmuskel
    hw += s.buckel(0.82, 0.98, 180.0, 18.0, 0.0010)                      # Achillessehne
    hw += s.buckel(0.8, 0.98, 140.0, 20.0, -0.0014) + s.buckel(0.8, 0.98, -140.0, 20.0, -0.0014)
    h += hw * gew[:, 4]
    return h


def gelenke(v, skel):
    g = lambda n: v[skel["joints"][n]].mean(0) * 0.1
    kopf = lambda b: g(skel["bones"][b]["head"])
    schw = lambda b: g(skel["bones"][b]["tail"])
    return {"schulter": kopf("upperarm01.L"), "ellbogen": kopf("lowerarm01.L"), "handgelenk": kopf("wrist.L"),
            "huefte": kopf("upperleg01.L"), "knie": kopf("lowerleg01.L"), "knoechel": kopf("foot.L"),
            "brust": schw("breast.L"), "becken": kopf("spine05"), "hals": kopf("neck01"), "kopf": kopf("head")}


def landmarken(V, ids, J):
    """Punkte des Rumpfs aus der Form: Kehle (Grube über dem Brustbein), Schwertfortsatz, Nabel, Scham, Hüftspitze,
    Kreuz, Schulterblatt, Ohr, Kinn"""
    vb = V[ids]
    mitte = np.abs(vb[:, 0]) < 0.006
    vorn = mitte & (vb[:, 2] > 0.04)
    def tiefe_vorn(y):
        s = vorn & (np.abs(vb[:, 1] - y) < 0.006)
        return vb[s, 2].max() if s.any() else np.nan
    hy = J["hals"][1]
    ys = np.arange(hy - 0.12, hy + 0.02, 0.004)
    kehle = float(ys[np.nanargmin([tiefe_vorn(y) for y in ys])])
    # Nabel: Einziehung vorn zwischen Becken und Brust
    ys = np.arange(J["becken"][1] + 0.08, J["becken"][1] + 0.25, 0.004)
    t = np.array([tiefe_vorn(y) for y in ys])
    glatt_ = np.convolve(np.nan_to_num(t, nan=np.nanmean(t)), np.ones(9) / 9, "same")
    nabel = float(ys[4:-4][np.argmin((t - glatt_)[4:-4])])
    xiph = J["brust"][1] - 0.025           # Schwertfortsatz etwa auf Höhe unter der Brustwarze
    scham = J["becken"][1] - 0.07
    # Hüftspitze: vorderster Punkt des Beckens seitlich
    s = (np.abs(vb[:, 1] - (J["huefte"][1] + 0.07)) < 0.015) & (vb[:, 0] > 0.06) & (vb[:, 0] < 0.16) & (vb[:, 2] > 0)
    asis = (float(np.median(vb[s, 0])) if s.any() else 0.11, J["huefte"][1] + 0.07)
    return {"kehle": kehle, "nabel": nabel, "xiphoid": xiph, "scham": scham, "asis": asis,
            "kreuz": J["becken"][1] + 0.03, "schulterblatt": (0.085, J["brust"][1] + 0.04),
            "ohr": J["kopf"][1] + 0.01, "kinn": J["kopf"][1] - 0.035}


TEILE = {   # MakeHuman-Knochen → Körperteil (Spalte in gew)
    "rumpf": ("spine", "pelvis", "clavicle", "shoulder01", "breast", "root", "neck"),
    "oberarm": ("upperarm",), "unterarm": ("lowerarm",), "oberschenkel": ("upperleg",),
    "unterschenkel": ("lowerleg",), "kopf": ("head", "jaw", "eye", "tongue", "special", "levator", "oris", "orbicularis",
                                             "temporalis", "risorius", "mandible", "nose", "cheek", "ear"),
    "hand": ("wrist", "finger", "metacarpal", "thumb"), "fuss": ("foot", "toe", "ankle"),
}


def teilgewichte(mh, n):
    gw = json.loads((mh / "rigs" / "default_weights.mhw").read_text())["weights"]
    gew = np.zeros((n, len(TEILE)), np.float32)
    namen = list(TEILE)
    for b, liste in gw.items():
        k = next((i for i, t in enumerate(namen) if any(b.startswith(p) for p in TEILE[t])), 0)
        for i, w in liste:
            gew[i, k] += w
    s = gew.sum(1, keepdims=True)
    return gew / np.where(s > 0, s, 1)


def karte(mh, geschlecht):
    v, vt, flaechen = mb.baue_koerper(mh, geschlecht, 25.0, 0.5, 0.5, 0.5)
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    V = v * 0.1
    koerper = [(e, t) for g_, e, t in flaechen if g_ == "body"]
    ids = sorted({i for e, _ in koerper for i in e})
    # Normalen je Ecke
    N = np.zeros_like(V)
    for e, _ in koerper:
        for j in range(1, len(e) - 1):
            a, b, c = V[e[0]], V[e[j]], V[e[j + 1]]
            fn = np.cross(b - a, c - a)
            for i in (e[0], e[j], e[j + 1]):
                N[i] += fn
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    gew = teilgewichte(mh, len(V))
    J = gelenke(v, skel)
    J.update(landmarken(V, ids, J))
    werte = np.concatenate([V, N, gew], axis=1)
    r, deckt = raster(koerper, vt, werte, GROESSE)
    P = r[deckt][:, :3].astype(np.float64)
    Nn = r[deckt][:, 3:6]
    Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
    G = r[deckt][:, 6:]
    # rechts auf links spiegeln
    rechts = P[:, 0] < 0
    P[rechts, 0] *= -1
    Nn[rechts, 0] *= -1
    h = relief(P, Nn, G, J, 1.0 - geschlecht)
    bild = np.zeros((GROESSE, GROESSE, 1), np.float32)
    bild[deckt, 0] = h
    bild = ausdehnen(bild, deckt)[..., 0]
    # leicht weichzeichnen (gegen Treppen an den Dreieckskanten der Gewichte)
    return weich(bild, 1.5), J


def main():
    mh = Path(sys.argv[1])
    kanal = []
    for geschlecht in (1.0, 0.0):
        h, J = karte(mh, geschlecht)
        print("Geschlecht", geschlecht, "Höhe mm", round(float(h.min() * 1000), 2), "…", round(float(h.max() * 1000), 2),
              {k: (np.round(v_, 3).tolist() if hasattr(v_, "__len__") else round(v_, 3)) for k, v_ in J.items()
               if k in ("kehle", "nabel", "xiphoid", "asis")})
        kanal.append(np.clip(0.5 + 0.5 * h / H_MAX, 0, 1))
    kanal.append(np.full_like(kanal[0], 0.5))
    bild = (np.stack(kanal, 2) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(bild, "RGB").save(ZIEL, optimize=True)
    print("geschrieben:", ZIEL)
    if len(sys.argv) > 2:
        Image.fromarray(bild[..., 0]).resize((1024, 1024)).save(sys.argv[2])


if __name__ == "__main__":
    main()
