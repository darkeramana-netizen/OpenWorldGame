#!/usr/bin/env python3
"""Merkmalskarte für Stein-, Pflaster- und Mauertexturen (Stilvorgabe: übermalt statt nur fotografiert).

Aus der Höhenkarte einer Textur (texturen/<name>_hoehe.jpg) entsteht texturen/<name>_merkmale.png:

  R  Zufallswert je Stein (0–1): Der Steinshader hellt jeden Stein für sich auf oder dunkelt ihn ab, so wie ein
     Maler jeden Stein einzeln anlegt (Witcher-3-Mauern, Novigrader Pflaster). Fugen bekommen den Wert des nächsten
     Steins, damit beim Filtern keine Ränder entstehen.
  G  zweiter Zufallswert je Stein: wärmer oder kühler.
  B  Kante und Höhlung (0,5 neutral): über 0,5 erhabene Kanten und Buckel (werden heller, wie abgegriffen und
     ausgeblichen), darunter Vertiefungen (werden dunkler, Schmutz sammelt sich).

Die Karte ist nahtlos kachelbar wie die Textur: Die Steine werden auf einer 3×3-Kachelung gesucht, der Zufallswert
eines Steins hängt nur von seinem Schwerpunkt modulo Kachelgröße ab, so haben die Hälften eines Steins am Rand
denselben Wert.

Aufruf: python3 werkzeuge/stein_merkmale.py quader bruchstein pflaster platten …
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

WURZEL = Path(__file__).resolve().parent.parent
GROESSE = 1024
# je Textur: Breite des örtlichen Mittels (Bruchteil der Kachel) und Anteil, der als Fuge gilt (Perzentil). Kleine
# Mauersteine in Lagen brauchen ein engeres Mittel als großes Pflaster, sonst verschmelzen sie zu Gruppen.
EINSTELLUNG = {"quader": (120.0, 50.0), "bruchstein": (120.0, 50.0)}
STANDARD = (40.0, 38.0)


def _hash(x: np.ndarray, y: np.ndarray, salz: float) -> np.ndarray:
    v = np.sin(x * 12.9898 + y * 78.233 + salz * 37.719) * 43758.5453
    return v - np.floor(v)


def berechne(h: np.ndarray, breite: float = STANDARD[0], fugen: float = STANDARD[1]):
    """Merkmale aus einer Höhenkarte (2D, 0–1, quadratisch, kachelbar): Rückgabe (r, g, b) wie oben beschrieben"""
    n = h.shape[0]
    # großflächige Neigung der Aufnahme entfernen, dann Steine = über dem örtlichen Mittel
    grob = ndimage.gaussian_filter(h, n / breite, mode="wrap")
    fein = ndimage.gaussian_filter(h, 1.2, mode="wrap")
    rel = fein - grob
    steine = rel > np.percentile(rel, fugen)
    # Die Fugen bilden ein Netz, Steine hängen über schmale Brücken zusammen: Kerne durch Abtragen suchen (so weit,
    # dass möglichst viele getrennte Kerne entstehen), dann jedem Bildpunkt den nächsten Kern geben
    kachel_steine = np.tile(steine, (3, 3))
    beste = None
    for schritte in range(1, 14):
        kern = ndimage.binary_erosion(kachel_steine, iterations=schritte)
        m, a = ndimage.label(kern)
        groesse = np.bincount(m.ravel())
        gueltig = int(np.count_nonzero(groesse[1:] >= 12))
        if beste is None or gueltig > beste[0]:
            beste = (gueltig, m, groesse)
    _, marken, groesse = beste
    marken[groesse[marken] < 12] = 0
    marken, anzahl = ndimage.label(marken > 0)
    # Schwerpunkt je Stein (in der Kachelung), daraus der Zufallswert über den Rest modulo Kachelgröße
    idx = np.arange(1, anzahl + 1)
    sp = np.array(ndimage.center_of_mass(np.ones_like(marken, dtype=np.float32), marken, idx), dtype=np.float64)
    sy = np.round(np.mod(sp[:, 0], n) / 4.0)
    sx = np.round(np.mod(sp[:, 1], n) / 4.0)
    w1 = np.concatenate([[0.5], _hash(sx, sy, 1.0)])
    w2 = np.concatenate([[0.5], _hash(sx, sy, 2.0)])
    # Fugen: Wert des nächsten Steins
    _, (iy, ix) = ndimage.distance_transform_edt(marken == 0, return_indices=True)
    voll = marken[iy, ix]
    mitte = voll[n:2 * n, n:2 * n]
    r = w1[mitte]
    g = w2[mitte]

    # Kante und Höhlung aus der Krümmung der Höhenkarte (negativer Laplace: Buckel und Kanten positiv)
    glatt = ndimage.gaussian_filter(h, 2.0, mode="wrap")
    lap = ndimage.laplace(glatt, mode="wrap")
    k = -lap / (np.percentile(np.abs(lap), 98.0) + 1e-6)
    # dazu, wie tief eine Stelle gegenüber ihrer Umgebung liegt (breite Höhlung)
    tief = (glatt - ndimage.gaussian_filter(h, 10.0, mode="wrap"))
    tief = tief / (np.percentile(np.abs(tief), 98.0) + 1e-6)
    b = np.clip(0.5 + 0.3 * k + 0.2 * tief, 0.0, 1.0)

    return r, g, b, anzahl // 9


def merkmale(name: str) -> Path:
    quelle = WURZEL / "texturen" / f"{name}_hoehe.jpg"
    h = np.asarray(Image.open(quelle).convert("L").resize((GROESSE, GROESSE), Image.LANCZOS), dtype=np.float32) / 255.0
    r, g, b, anzahl = berechne(h, *EINSTELLUNG.get(name, STANDARD))
    bild = np.stack([r, g, b], axis=-1)
    ziel = WURZEL / "texturen" / f"{name}_merkmale.png"
    Image.fromarray(np.clip(bild * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB").save(ziel, optimize=True)
    print(f"{ziel.relative_to(WURZEL)}: {anzahl} Steine je Kachel")
    return ziel


if __name__ == "__main__":
    for a in sys.argv[1:] or ["quader", "bruchstein", "pflaster", "platten"]:
        merkmale(a)
