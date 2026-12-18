"""Ordenswappen auf die Tunika der Burgwache setzen (statt des Adlers der Vorlage).

Aufruf: python3 werkzeuge/wappen_tunika.py <eingabe.png> <ausgabe.png>

1. Der Adler (Metallplakette auf dem Kettenbrustteil des Vorderteils) wird mit Kettengeflecht aus der gleichen
   Stelle des Rückenteils übermalt; der Versatz wird auf das Ringraster abgestimmt (Korrelation), die Ränder weich überblendet.
2. Darauf kommt das Ordenswappen (docs/01-lore-bibel.md, Abschnitt 3) als getriebene Messingplakette:
   schwarzer Schild mit goldenem Rand, schwarzer Turm mit erleuchtetem Fenster auf einem Berg, goldener
   achtstrahliger Stern, Schlüssel im Schildfuß.
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# Lage auf der 2048er Textur (Vorderteil, Kettenbrust links oben)
ADLER = (335, 490, 535, 705)        # x0, y0, x1, y1 der zu übermalenden Fläche
MITTE = (440, 600)                  # Mitte der Plakette
BREITE = 150                        # Breite der Plakette in Pixeln


def adler_entfernen(bild):
    x0, y0, x1, y1 = ADLER
    h, w = y1 - y0, x1 - x0
    rand = 24
    ziel = bild[y0 - rand:y1 + rand, x0 - rand:x1 + rand]
    # Versatz zum Rückenteil (gleiches Geflecht, gleiche Höhe), der das Ringraster am Rand am besten trifft
    maske = np.ones(ziel.shape[:2], bool)
    maske[rand:-rand, rand:-rand] = False
    beste, bester = None, -1e18
    for dy in range(-14, 15):
        for dx in range(940, 1060):
            q = bild[y0 - rand + dy:y1 + rand + dy, x0 - rand + dx:x1 + rand + dx]
            a, b = ziel[maske].mean(1), q[maske].mean(1)
            k = np.corrcoef(a, b)[0, 1]
            if k > bester:
                beste, bester = (dx, dy), k
    dx, dy = beste
    quelle = bild[y0 - rand + dy:y1 + rand + dy, x0 - rand + dx:x1 + rand + dx].copy()
    # weiche Überblendung: innen ganz die Quelle, zum Rand hin das Original
    yy, xx = np.mgrid[0:ziel.shape[0], 0:ziel.shape[1]]
    d = np.minimum.reduce([yy, xx, ziel.shape[0] - 1 - yy, ziel.shape[1] - 1 - xx]).astype(float)
    a = np.clip(d / rand, 0, 1)[..., None]
    bild[y0 - rand:y1 + rand, x0 - rand:x1 + rand] = ziel * (1 - a) + quelle * a
    print(f"Adler übermalt: Versatz {beste}, Korrelation {bester:.2f}")


def wappen_zeichnen(b):
    """Plakette in vierfacher Größe zeichnen: RGBA und Höhe (für das Treiben/Licht)."""
    s = 4
    W, H = b * s, int(b * 1.18) * s
    farbe = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hoehe = Image.new("L", (W, H), 0)
    f, h = ImageDraw.Draw(farbe), ImageDraw.Draw(hoehe)

    def schild(rein):
        # Spitzschild: oben gerade, unten zur Spitze gerundet
        pts = []
        for i in range(41):
            t = i / 40
            x = rein + t * (W - 2 * rein)
            pts.append((x, rein))
        for i in range(41):
            t = i / 40
            ang = t * np.pi / 2
            x = W - rein - (W / 2 - rein) * (1 - np.cos(ang)) ** 1.0
            y = rein + (H * 0.45 - rein) + (H - 2 * rein - (H * 0.45 - rein)) * np.sin(ang)
            pts.append((x, y))
        rechts = pts[41:]
        links = [(W - x, y) for x, y in reversed(rechts)]
        return pts[:41] + rechts + links

    messing = (176, 138, 62, 255)
    gold = (205, 168, 80, 255)
    schwarz = (22, 21, 20, 255)
    eisen = (52, 50, 48, 255)
    f.polygon(schild(0), fill=messing); h.polygon(schild(0), fill=150)
    f.polygon(schild(6 * s), fill=schwarz); h.polygon(schild(6 * s), fill=110)
    # Berg
    f.polygon([(W * 0.14, H * 0.74), (W * 0.5, H * 0.50), (W * 0.86, H * 0.74), (W * 0.7, H * 0.80), (W * 0.3, H * 0.80)],
              fill=(40, 37, 33, 255))
    h.polygon([(W * 0.14, H * 0.74), (W * 0.5, H * 0.50), (W * 0.86, H * 0.74), (W * 0.7, H * 0.80), (W * 0.3, H * 0.80)],
              fill=130)
    # Turm mit Zinnen
    tx0, tx1, ty0, ty1 = W * 0.38, W * 0.62, H * 0.30, H * 0.62
    f.rectangle([tx0, ty0, tx1, ty1], fill=eisen); h.rectangle([tx0, ty0, tx1, ty1], fill=160)
    zb = (tx1 - tx0) / 5
    for i in (0, 2, 4):
        r = [tx0 + i * zb, ty0 - zb * 0.9, tx0 + (i + 1) * zb, ty0]
        f.rectangle(r, fill=eisen); h.rectangle(r, fill=160)
    # erleuchtetes Fenster (Rundbogen)
    fx, fy, fw = W * 0.5, H * 0.43, (tx1 - tx0) * 0.22
    f.rectangle([fx - fw / 2, fy, fx + fw / 2, fy + fw * 1.5], fill=(236, 188, 82, 255))
    f.ellipse([fx - fw / 2, fy - fw / 2, fx + fw / 2, fy + fw / 2], fill=(236, 188, 82, 255))
    # achtstrahliger Stern über dem Turm
    sx, sy, ra, ri = W * 0.5, H * 0.15, W * 0.085, W * 0.035
    pts = [(sx + (ra if i % 2 == 0 else ri) * np.sin(i * np.pi / 8), sy - (ra if i % 2 == 0 else ri) * np.cos(i * np.pi / 8))
           for i in range(16)]
    f.polygon(pts, fill=gold); h.polygon(pts, fill=200)
    # Schlüssel im Schildfuß (waagerecht)
    ky, kx0, kx1, kd = H * 0.86, W * 0.36, W * 0.64, W * 0.022
    f.ellipse([kx0 - kd * 2.2, ky - kd * 2.2, kx0 + kd * 2.2, ky + kd * 2.2], outline=gold, width=int(kd * 1.2))
    h.ellipse([kx0 - kd * 2.2, ky - kd * 2.2, kx0 + kd * 2.2, ky + kd * 2.2], outline=190, width=int(kd * 1.2))
    for z in ([kx0 + kd * 2, ky - kd * 0.6, kx1, ky + kd * 0.6], [kx1 - kd * 3, ky, kx1 - kd * 2, ky + kd * 2.6],
              [kx1 - kd * 1.2, ky, kx1, ky + kd * 2.6]):
        f.rectangle(z, fill=gold); h.rectangle(z, fill=190)
    # in Plakettengröße bringen
    farbe = farbe.resize((W // s, H // s), Image.LANCZOS)
    hoehe = hoehe.filter(ImageFilter.GaussianBlur(s * 1.2)).resize((W // s, H // s), Image.LANCZOS)
    return np.asarray(farbe).astype(float), np.asarray(hoehe).astype(float)


def wappen_setzen(bild):
    farbe, hoehe = wappen_zeichnen(BREITE)
    hh, ww = farbe.shape[:2]
    # Licht von links oben über die Höhe (getriebenes Metall), dazu Abnutzung
    gy, gx = np.gradient(hoehe)
    licht = np.clip(1.0 + (-gx - gy) * 0.035, 0.55, 1.5)[..., None]
    rng = np.random.default_rng(7)
    rausch = Image.fromarray((rng.random((hh // 3 + 1, ww // 3 + 1)) * 255).astype("uint8")).resize((ww, hh), Image.BICUBIC)
    rausch = np.asarray(rausch).astype(float)[..., None] / 255.0
    rgb = farbe[..., :3] * licht * (0.7 + 0.35 * rausch)
    # Abnutzung: Messing matter und dunkler in den Vertiefungen, Email leicht grau berieben
    grau = rgb.mean(2, keepdims=True)
    rgb = rgb * 0.8 + grau * 0.2
    vertieft = np.clip((150 - hoehe) / 60, 0, 1)[..., None]
    rgb = rgb * (1 - 0.25 * vertieft) + 10 * rausch
    a = farbe[..., 3:4] / 255.0
    x0, y0 = MITTE[0] - ww // 2, MITTE[1] - hh // 2
    # Schlagschatten der Plakette aufs Geflecht
    schatten = np.asarray(Image.fromarray(farbe[..., 3].astype("uint8")).filter(ImageFilter.GaussianBlur(4))).astype(float) / 255.0
    ziel = bild[y0 + 3:y0 + 3 + hh, x0 + 3:x0 + 3 + ww]
    bild[y0 + 3:y0 + 3 + hh, x0 + 3:x0 + 3 + ww] = ziel * (1 - 0.55 * schatten[..., None])
    ziel = bild[y0:y0 + hh, x0:x0 + ww]
    bild[y0:y0 + hh, x0:x0 + ww] = ziel * (1 - a) + np.clip(rgb, 0, 255) * a


def main():
    bild = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float)
    adler_entfernen(bild)
    wappen_setzen(bild)
    Image.fromarray(np.clip(bild, 0, 255).astype("uint8")).save(sys.argv[2])


if __name__ == "__main__":
    main()
