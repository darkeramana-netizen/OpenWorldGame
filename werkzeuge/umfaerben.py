"""Rote Flächen eines Kleidungsbildes in einen anderen Ton umfärben (Schattierung und Webstruktur bleiben).

Aufruf: python3 werkzeuge/umfaerben.py <eingabe.png> <ausgabe.png> <rrggbb> [dunkel]

Pixel mit rotem Farbton (bis 20° um Rot) und Sättigung über 0,3 bekommen den Zielton, skaliert mit ihrer Helligkeit
relativ zum Mittel der umgefärbten Fläche; alles andere (Borten, Futter, Hintergrund) bleibt. Für Stücke der
MakeHuman-Community, deren kräftiges Rot nicht zu einfachen Leuten passt (Rückmeldung 18.12.2026: „Die rote Farbe
ist schon krass“): Kleid der Bürgerin, Fischerpullover. Mit "dunkel" werden stattdessen fast schwarze Flächen
(Helligkeit unter 0,3) umgefärbt: die schwarzen Streifen der hellen Tunika wurden zur braunen Borte (sie sah sonst
aus wie ein Matrosenhemd).
"""
import sys

import numpy as np
from PIL import Image


def umfaerben(bild, ziel, dunkel=False):
    rgb = bild[..., :3]
    mx, mn = rgb.max(2), rgb.min(2)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    if dunkel:
        rot = mx < 0.3
        hell = 0.6 + mx       # Schwarz trägt kaum Schattierung: gleichmäßiger Ton mit leichter Struktur
    else:
        rot = (r >= mx) & (s > 0.3) & (np.abs(g - b) < 0.35 * (mx - mn) + 0.02)
        hell = mx
    mittel = np.median(hell[rot]) if rot.any() else 1.0
    neu = np.clip(np.asarray(ziel)[None, None, :] * (hell / mittel)[..., None], 0, 1)
    aus = bild.copy()
    aus[..., :3] = np.where(rot[..., None], neu, rgb)
    return aus, int(rot.sum())


def main():
    bild = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).astype(np.float64) / 255.0
    ziel = [int(sys.argv[3][i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    aus, n = umfaerben(bild, ziel, len(sys.argv) > 4 and sys.argv[4] == "dunkel")
    Image.fromarray((aus * 255).round().astype(np.uint8)).save(sys.argv[2], optimize=True)
    print(f"{n} Pixel umgefärbt: {sys.argv[2]}")


if __name__ == "__main__":
    main()
