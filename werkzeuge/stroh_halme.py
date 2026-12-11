#!/usr/bin/env python3
"""Kachelbare Textur aus verstreuten Strohhalmen (Draufsicht, mit Alpha) für das Stroh am Boden (Art 29 in
szenen/welt/ausstattung.gd). Selbst erzeugt, keine fremde Vorlage.

Eine Kachel ist 1 m breit (1024 px, also etwa 1 mm je Pixel). Halme sind 6 bis 22 cm lang, 4 bis 7 mm breit (etwas kräftiger als echt, damit sie auf Entfernung tragen), leicht
gebogen, hohl (die Mitte etwas heller: Glanzlicht der runden Halme), an den Knoten dunkler. Die Farbe reicht von frischem
Goldgelb über blasses Graugelb bis zu altem, nassem Braungrau, wie Stroh, das schon ein paar Tage im Hof liegt.
Der Alphakanal fällt am Rand des Halms weich ab, damit die Kanten mit Alpha-Schwelle und MSAA sauber bleiben und die
Halme in der Ferne nicht so schnell zerfallen.

Aufruf: python3 werkzeuge/stroh_halme.py  →  texturen/stroh_halme_dicht.png, texturen/stroh_halme_locker.png
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

GROESSE = 1024
UEBER = 2              # Überabtastung beim Zeichnen
ZIEL = os.path.join(os.path.dirname(__file__), "..", "texturen")

FARBEN = [             # (Farbe sRGB, Gewicht)
    ((206, 166, 88), 4),    # frisch, goldgelb
    ((188, 150, 84), 4),
    ((170, 145, 98), 3),    # blass
    ((150, 132, 98), 2),    # vergraut
    ((118, 100, 72), 1),    # alt, nass
]


def _farbe(z):
    gesamt = sum(g for _, g in FARBEN)
    w = z.uniform(0, gesamt)
    for f, g in FARBEN:
        w -= g
        if w <= 0:
            break
    s = z.uniform(0.88, 1.08)
    return tuple(int(min(255, c * s)) for c in f)


def kachel(anzahl, saat):
    z = random.Random(saat)
    n = GROESSE * UEBER
    farbe = Image.new("RGB", (n, n), (0, 0, 0))
    alpha = Image.new("L", (n, n), 0)
    df, da = ImageDraw.Draw(farbe), ImageDraw.Draw(alpha)
    for _ in range(anzahl):
        laenge = z.uniform(0.06, 0.22) * n
        breite = z.uniform(4.0, 7.0) * UEBER
        x0, y0 = z.uniform(0, n), z.uniform(0, n)
        w = z.uniform(0, math.tau)
        bieg = z.uniform(-0.6, 0.6) / laenge
        f = _farbe(z)
        punkte = []
        schritte = max(4, int(laenge / (6 * UEBER)))
        x, y = x0, y0
        for k in range(schritte + 1):
            punkte.append((x, y))
            w += bieg * laenge / schritte
            x += math.cos(w) * laenge / schritte
            y += math.sin(w) * laenge / schritte
        knoten = z.random() < 0.5
        # eigener Wert je Halm im Alpha: Mit der Eckenfarbe der Strohflecken (zum Rand hin schwächer) fallen die Halme
        # zum Rand einzeln aus, statt an einer harten Kante zu enden
        wert = z.uniform(0.5, 1.0)
        # in alle neun Lagen zeichnen, damit die Kachel nahtlos ist
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                p = [(px + ox, py + oy) for px, py in punkte]
                if max(q[0] for q in p) < 0 or min(q[0] for q in p) > n or max(q[1] for q in p) < 0 or min(q[1] for q in p) > n:
                    continue
                # Schatten unter dem Halm (etwas versetzt, dunkel), dann der Halm, dann das Glanzlicht in der Mitte
                df.line([(a + 1.5 * UEBER, b + 1.5 * UEBER) for a, b in p], fill=tuple(int(c * 0.45) for c in f),
                        width=int(breite + 2 * UEBER))
                da.line([(a + 1.5 * UEBER, b + 1.5 * UEBER) for a, b in p], fill=int(150 * wert), width=int(breite + 2 * UEBER))
                df.line(p, fill=f, width=int(breite))
                da.line(p, fill=int(255 * wert), width=int(breite))
                hell = tuple(int(min(255, c * 1.18 + 12)) for c in f)
                df.line(p, fill=hell, width=max(1, int(breite * 0.3)))
                if knoten:
                    k = z.randint(1, len(p) - 2) if len(p) > 2 else 0
                    kx, ky = p[k]
                    r = breite * 0.6
                    df.ellipse([kx - r, ky - r, kx + r, ky + r], fill=tuple(int(c * 0.7) for c in f))
    farbe = farbe.resize((GROESSE, GROESSE), Image.LANCZOS)
    alpha = alpha.resize((GROESSE, GROESSE), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    # Farbe unter den durchsichtigen Stellen auffüllen (sonst bluten schwarze Säume in die Mipmaps)
    fa = np.asarray(farbe).astype(np.float32)
    aa = np.asarray(alpha).astype(np.float32) / 255.0
    mittel = (fa * aa[..., None]).sum((0, 1)) / max(aa.sum(), 1.0)
    fa = fa * np.minimum(aa * 3.0, 1.0)[..., None] + mittel * (1.0 - np.minimum(aa * 3.0, 1.0))[..., None]
    rgba = np.dstack([fa, aa * 255.0]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


if __name__ == "__main__":
    for name, anzahl, saat in (("dicht", 1700, 29), ("locker", 600, 30)):
        pfad = os.path.join(ZIEL, f"stroh_halme_{name}.png")
        kachel(anzahl, saat).save(pfad, optimize=True)
        print(pfad)
