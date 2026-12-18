#!/usr/bin/env python3
"""Fellfarben der Tiermodelle in die Textur umfärben (Tiere-Block, 18.12.2026).

Die Tönung im Spiel (tier.gd, TOENUNG) vervielfacht nur die Modellfarbe: Schwarz bleibt schwarz, Rosa wird dunkles
Rosa. So blieb die Kuh eine schwarzbunte Holsteinerin (eine Rasse des 19. Jahrhunderts), das Schwein ein rosiges
Mastschwein. Hier wird die Helligkeit des Fells auf einen Farbverlauf der Art abgebildet; der Haarstrich bleibt
erhalten (Verhältnis der Helligkeit zum weichgezeichneten Bild), Augen, Hörner, Nase, Klauen und Zähne bleiben
unberührt (Maske aus Sättigung, Farbton und Bildbereich).

    werkzeuge/tiere_umfaerben.py            # schreibt modelle/tiere/kuh_rotbunt.jpg und schwein_landschwein.jpg

Die Vorlagen (kuh_material_0_baseColor.jpg, schwein_Default_OBJ_baseColor.jpg) bleiben unverändert; tier.gd
(UMGEFAERBT) setzt die neuen Bilder ein.
"""
import colorsys
import os
import sys

import numpy as np
from PIL import Image

ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modelle", "tiere")


def _laden(name):
    return np.asarray(Image.open(os.path.join(ORDNER, name)).convert("RGB"), dtype=np.float32) / 255.0


def _speichern(bild, name):
    Image.fromarray((np.clip(bild, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)).save(
        os.path.join(ORDNER, name), quality=92)
    print("geschrieben:", name)


def _hsv(bild):
    mx = bild.max(axis=2)
    mn = bild.min(axis=2)
    s = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    r, g, b = bild[..., 0], bild[..., 1], bild[..., 2]
    d = np.maximum(mx - mn, 1e-4)
    h = np.where(mx == r, ((g - b) / d) % 6.0, np.where(mx == g, (b - r) / d + 2.0, (r - g) / d + 4.0)) / 6.0
    return h, s, mx


def _lum(bild):
    return bild[..., 0] * 0.3 + bild[..., 1] * 0.59 + bild[..., 2] * 0.11


def _box(feld, r):
    """Mittelwert über ein Quadrat mit Halbmesser r (Summentabelle, Rand fortgesetzt)."""
    p = np.pad(feld, r + 1, mode="edge")
    c = p.cumsum(0).cumsum(1)
    n = 2 * r + 1
    h, w = feld.shape
    s = c[n:n + h, n:n + w] - c[0:h, n:n + w] - c[n:n + h, 0:w] + c[0:h, 0:w]
    return s / float(n * n)


def _weich(feld, radius):
    """Weichgezeichnetes Graubild (dreifacher Kastenfilter ≈ Gauß), für den Haarstrich als Verhältnis."""
    r = max(1, int(round(radius)))
    for _ in range(3):
        feld = _box(feld.astype(np.float64), r)
    return feld.astype(np.float32)


def _glatt(maske, radius=2.0):
    return _weich(np.clip(maske, 0.0, 1.0), radius)


def kuh():
    """Rotbunt: die schwarzen Flecken werden kastanienrot, das Weiß cremefarben (rotbuntes Landvieh)."""
    bild = _laden("kuh_material_0_baseColor.jpg")
    hoehe, breite = bild.shape[:2]
    h, s, v = _hsv(bild)
    lum = _lum(bild)
    # Fell: wenig gesättigt (schwarz, weiß, grau); rosige Haut (Nase, Euter, Ohrinnen) bleibt
    fell = np.clip((0.26 - s) / 0.1, 0.0, 1.0)
    # Augen links oben, Hörner rechts oben (grünlich grauer Streifen) ausnehmen
    yy, xx = np.mgrid[0:hoehe, 0:breite] / np.array([hoehe, breite]).reshape(2, 1, 1)
    fell *= 1.0 - ((xx < 0.2) & (yy < 0.14))
    fell *= 1.0 - ((xx > 0.76) & (yy < 0.2))
    fell = _glatt(fell, 1.5)
    weich = np.maximum(_weich(lum, 6.0), 0.02)
    # Haarstrich aus dem kleinen Umfeld (2 Bildpunkte): mit dem großen entstanden helle Säume an den Fleckrändern
    strich = np.clip(lum / np.maximum(_weich(lum, 2.0), 0.02), 0.75, 1.3)[..., None]
    # Anteil Weiß aus der weichen Helligkeit: Fleckränder bleiben so weich wie im Vorbild
    t = np.clip((weich - 0.16) / (0.55 - 0.16), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t))[..., None]
    rot = np.array([0.32, 0.165, 0.09], dtype=np.float32)
    creme = np.array([0.80, 0.74, 0.64], dtype=np.float32)
    neu = (rot * (1.0 - t) + creme * t) * strich
    neu = bild * (1.0 - fell[..., None]) + neu * fell[..., None]
    _speichern(neu, "kuh_rotbunt.jpg")


def schwein():
    """Landschwein: dunkel graubraun statt rosig; die Schmutzflecken der Vorlage bleiben als dunklere Stellen."""
    bild = _laden("schwein_Default_OBJ_baseColor.jpg")
    h, s, v = _hsv(bild)
    lum = _lum(bild)
    # rosige bis rötliche Haut: Farbton Rot bis Orange, merklich gesättigt; Augen, Klauen, Zähne (grau) bleiben
    rosig = np.clip((s - 0.18) / 0.12, 0.0, 1.0) * ((h < 0.12) | (h > 0.95))
    rosig = _glatt(rosig, 1.5)
    weich = np.maximum(_weich(lum, 6.0), 0.02)
    strich = np.clip(lum / np.maximum(_weich(lum, 2.0), 0.02), 0.7, 1.4)[..., None]
    # Helligkeit relativ zur mittleren Haut: Schmutz dunkler, helle Stellen (Bauch) heller
    rel = np.clip(weich / np.median(weich[rosig > 0.5]), 0.4, 1.4)[..., None]
    grund = np.array([0.20, 0.155, 0.12], dtype=np.float32)
    neu = grund * rel * strich
    neu = bild * (1.0 - rosig[..., None]) + neu * rosig[..., None]
    _speichern(neu, "schwein_landschwein.jpg")


if __name__ == "__main__":
    was = sys.argv[1:] or ["kuh", "schwein"]
    for w in was:
        {"kuh": kuh, "schwein": schwein}[w]()
