"""Rote Flächen eines Kleidungsbildes in einen anderen Ton umfärben (Schattierung und Webstruktur bleiben).

Aufruf: python3 werkzeuge/umfaerben.py <eingabe.png> <ausgabe.png> <rrggbb> [dunkel|alle [glatt]]

Pixel mit rotem Farbton (bis 20° um Rot) und Sättigung über 0,3 bekommen den Zielton, skaliert mit ihrer Helligkeit
relativ zum Mittel der umgefärbten Fläche; alles andere (Borten, Futter, Hintergrund) bleibt. Für Stücke der
MakeHuman-Community, deren kräftiges Rot nicht zu einfachen Leuten passt (Rückmeldung 18.12.2026: „Die rote Farbe
ist schon krass“): Kleid der Bürgerin, Fischerpullover. Mit "dunkel" werden stattdessen fast schwarze Flächen
(Helligkeit unter 0,3) umgefärbt: die schwarzen Streifen der hellen Tunika wurden zur braunen Borte (sie sah sonst
aus wie ein Matrosenhemd). Mit "alle" werden alle ungesättigten, nicht schwarzen Flächen (Sättigung unter 0,35)
umgefärbt: weißer Gürtelmantel und hellblaue lange Jacke werden zu dunklen Amtsröcken (Rückmeldung 18.12.2026:
„Gehobene Männerkleidung“); die Goldschnalle bleibt, fast schwarzer Hintergrund wird im Zielton gefüllt. Die Helligkeit wird dabei auf das Mittel der
Umgebung (etwa 30 Bildpunkte) bezogen: die Vorlagen haben je Stoffbahn andere Grundhelligkeit, dunkel eingefärbt
sahen die Bahnen sonst wie aufgenähte Streifen aus. Mit "glatt" (nach "alle") wird das feine Strickbild zusätzlich
weichgezeichnet; die lange Jacke wirkt so als Tuch, und das Maschenbild flimmerte nicht mehr.
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def umfaerben(bild, ziel, dunkel=False, alle=False, glatt=False):
    rgb = bild[..., :3]
    mx, mn = rgb.max(2), rgb.min(2)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    if alle:
        rot = (mx > 0.1) & (s < 0.35)
        f = rot.astype(np.float64)
        umgebung = gaussian_filter(mx * f, 30) / np.maximum(gaussian_filter(f, 30), 1e-3)
        hell = mx / np.maximum(umgebung, 0.05)
        # fast schwarze Stellen (Hintergrund, Löcher im Bild) im Zielton füllen: an den Nähten mischt die Filterung
        # sie sonst als dunkle Flecken ein
        schwarz = mx <= 0.1
        hell = np.where(schwarz, 1.0, hell)
        rot = rot | schwarz
        if glatt:
            hell = 1.0 + 0.35 * (gaussian_filter(hell, 2.0) - 1.0)
    elif dunkel:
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
    art = sys.argv[4] if len(sys.argv) > 4 else ""
    glatt = len(sys.argv) > 5 and sys.argv[5] == "glatt"
    aus, n = umfaerben(bild, ziel, art == "dunkel", art == "alle", glatt)
    Image.fromarray((aus * 255).round().astype(np.uint8)).save(sys.argv[2], optimize=True)
    print(f"{n} Pixel umgefärbt: {sys.argv[2]}")


if __name__ == "__main__":
    main()
