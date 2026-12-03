"""Strähnenatlas für Haar- und Bartkarten (Figurenbaukasten, Stufe 3; selbst erzeugt, CC0).

Jede Karte im Atlas zeigt viele einzelne Haare, gezeichnet in doppelter Auflösung und dann verkleinert (weiche Kanten):
Haare laufen von der Wurzel (oben, v = 0) zur Spitze, in Büscheln, die zur Spitze hin zusammenlaufen, mit leichter
Wellung, auslaufender Breite und verschiedener Länge. Zwei Texturen:
  haar_farbe.png  RGB: Helligkeit je Haar (Grau, das Material färbt), zur Wurzel dunkler; A: Deckung
  haar_daten.png  R, G: Wuchsrichtung in der Karte (0,5 = gerade), B: Wurzel (0) bis Spitze (1), A: Zufall je Haar
Kartenarten (Spalten im Atlas, je 512 × 2048 Pixel, zwei Reihen):
  0–2 dichte Büschel (innere Lage), 3–5 Strähnen mit Lücken (mittlere Lage), 6–7 lose Einzelhaare (äußere Lage),
  zweite Reihe: dasselbe kürzer und feiner (Bart, Brauen, kurzes Haar).

Aufruf aus dem Projektordner:  python3 werkzeuge/haar_atlas.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona" / "haar"
S = 2                     # Überabtastung
B, H = 512, 2048          # eine Karte (Zielgröße)
SPALTEN, REIHEN = 8, 2


def karte(art, kurz, zufall):
    """Eine Karte: gibt (Deckung, Helligkeit, Richtung x, Richtung y, Wurzel-Spitze, Zufall) in Zielgröße zurück."""
    b, h = B * S, H * S
    deck = Image.new("L", (b, h), 0)
    hell = Image.new("L", (b, h), 0)
    rx = Image.new("L", (b, h), 0)        # (Hintergrund 0: nach dem Verkleinern durch die Deckung geteilt)
    ry = Image.new("L", (b, h), 0)
    ts = Image.new("L", (b, h), 0)
    zf = Image.new("L", (b, h), 0)
    zd, zh, zrx, zry, zts, zzf = (ImageDraw.Draw(i) for i in (deck, hell, rx, ry, ts, zf))
    if art <= 2:            # dichte Büschel: viele Haare in mehreren Büscheln, die zur Spitze zusammenlaufen
        buschel, haare_je, streu, lauf = 7, 115, 0.055, 0.45
    elif art <= 5:          # Strähnen: schmale Büschel mit Lücken
        buschel, haare_je, streu, lauf = 6 + art % 2, 75, 0.035, 0.65
    else:                   # lose Einzelhaare
        buschel, haare_je, streu, lauf = 1, 45, 0.4, 0.0
    laenge_max = h * (0.97 if not kurz else 0.6)
    haare = []
    for k in range(buschel):
        mitte = b * (0.5 if buschel == 1 else 0.12 + 0.76 * (k + zufall.uniform(0.3, 0.7)) / buschel)
        b_ende = mitte + zufall.uniform(-0.08, 0.08) * b                    # wohin das Büschel zur Spitze läuft
        welle_a = zufall.uniform(0.0, 0.025) * b
        welle_f = zufall.uniform(1.5, 3.5)
        welle_p = zufall.uniform(0, 6.28)
        laenge_b = laenge_max * zufall.uniform(0.75, 1.0)
        for _ in range(haare_je):
            x0 = mitte + zufall.gauss(0.0, streu * b)
            if not (0.03 * b < x0 < 0.97 * b):
                continue
            # zu den Seiten der Karte ausdünnen (sonst zeichnet sich die Karte als Rechteck ab)
            rand = min(x0, b - x0) / (0.2 * b)
            if rand < 1.0 and zufall.random() > rand * rand * (3 - 2 * rand):
                continue
            # Wurzeln versetzt (keine gerade Wurzelkante): jedes Haar beginnt etwas tiefer in der Karte
            start = zufall.uniform(0.0, 0.14 if not kurz else 0.2) * h * (0.6 if kurz else 1.0)
            laenge = laenge_b * min(1.0, abs(zufall.gauss(0.85, 0.15)))
            laenge = min(laenge, laenge_max - start)
            dicke = zufall.uniform(1.1, 2.0) * S * (0.8 if kurz else 1.0)
            # Tiefe in der Karte (0 hinten … 1 vorn): hintere Haare liegen im Schatten der vorderen, dunkler; so
            # entstehen dunkle Zwischenräume und Tiefe statt einer gleichmäßig gestrichenen Fläche
            tiefe = zufall.random()
            grau = (0.3 + 0.7 * tiefe ** 0.8) * zufall.uniform(0.85, 1.0)
            r = zufall.random()
            eigene_welle = zufall.uniform(-0.015, 0.015) * b
            n = 24
            pkt = []
            for i in range(n + 1):
                t = i / n
                zu = lauf * t ** 1.5                                          # zur Spitze ins Büschel
                x = x0 + (b_ende - x0) * zu + welle_a * np.sin(welle_f * t * 6.28 + welle_p) * t + eigene_welle * t * t
                pkt.append((x, start + t * laenge))
            haare.append((tiefe, pkt, dicke, grau, r, start, laenge))
    haare.sort(key=lambda e: e[0])
    for tiefe, pkt, dicke, grau, r, start, laenge in haare:
            n = len(pkt) - 1
            for i in range(n):
                t = (i + 0.5) / n
                w = max(1, int(round(dicke * (1.0 - 0.75 * t ** 1.5))))
                a, c = pkt[i], pkt[i + 1]
                d = np.array(c) - np.array(a)
                d = d / (np.linalg.norm(d) + 1e-9)
                # an der Wurzel weich einblenden (sonst beginnt jede Karte mit einer Kante), zur Spitze auslaufen
                ein = min(1.0, t / 0.07) if not kurz else min(1.0, t / 0.12)
                zd.line([a, c], fill=int(255 * ein * (1.0 - max(0.0, t - 0.8) / 0.2 * 0.7)), width=w)
                zh.line([a, c], fill=int(255 * grau * (0.8 + 0.2 * min(1.0, t / 0.3))), width=w)    # Wurzel etwas dunkler
                zrx.line([a, c], fill=int(128 + 127 * d[0]), width=w)
                zry.line([a, c], fill=int(128 + 127 * d[1]), width=w)
                zts.line([a, c], fill=int(255 * (start + t * laenge) / laenge_max), width=w)
                zzf.line([a, c], fill=int(255 * r), width=w)
    klein = lambda im: np.asarray(im.resize((B, H), Image.BOX), np.float32) / 255.0
    return [klein(i) for i in (deck, hell, rx, ry, ts, zf)]


def ausbluten_feld(wert, deckung, schritte=12):
    """Werte in die Lücken fortsetzen (keine Säume an den Haarkanten bei Mipmaps)."""
    w = wert.copy()
    gueltig = deckung > 0.02
    for _ in range(schritte):
        if gueltig.all():
            break
        summe = np.zeros_like(w)
        zahl = np.zeros_like(w)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            summe += np.roll(np.roll(np.where(gueltig, w, 0.0), dy, 0), dx, 1)
            zahl += np.roll(np.roll(gueltig.astype(np.float32), dy, 0), dx, 1)
        neu = (~gueltig) & (zahl > 0)
        w[neu] = summe[neu] / zahl[neu]
        gueltig = gueltig | neu
    w[~gueltig] = wert[~gueltig].mean() if gueltig.any() else 0.5
    return w


def main():
    import random
    zufall = random.Random(1750)
    ZIEL.mkdir(parents=True, exist_ok=True)
    farbe = np.zeros((H * REIHEN, B * SPALTEN, 4), np.float32)
    daten = np.zeros((H * REIHEN, B * SPALTEN, 4), np.float32)
    for reihe in range(REIHEN):
        for sp in range(SPALTEN):
            deck, hell, rx, ry, ts, zf = karte(sp, reihe == 1, zufall)
            y0, x0 = reihe * H, sp * B
            # Helligkeit und Daten sind dort, wo ein Haar liegt, durch die Deckung gewichtet: zurückrechnen, dann ausbluten
            g = np.maximum(deck, 1e-3)
            hell_n = ausbluten_feld(np.clip(hell / g, 0, 1), deck)
            # alle Karten gleich hell im Mittel der gedeckten Fläche (sonst fallen einzelne Karten als Flecken auf)
            gedeckt = deck > 0.3
            if gedeckt.any():
                hell_n = np.clip(hell_n * (0.78 / max(float(hell_n[gedeckt].mean()), 1e-3)), 0, 1)
            farbe[y0:y0 + H, x0:x0 + B] = np.dstack([hell_n, hell_n, hell_n, deck])
            daten[y0:y0 + H, x0:x0 + B] = np.dstack([ausbluten_feld(np.clip(rx / g, 0, 1), deck),
                                                    ausbluten_feld(np.clip(ry / g, 0, 1), deck),
                                                    ausbluten_feld(np.clip(ts / g, 0, 1), deck),
                                                    ausbluten_feld(np.clip(zf / g, 0, 1), deck)])
            print("Karte", reihe, sp, "Deckung %.2f" % deck.mean())
    Image.fromarray((farbe * 255).clip(0, 255).astype(np.uint8), "RGBA").save(ZIEL / "haar_farbe.png", optimize=True)
    Image.fromarray((daten * 255).clip(0, 255).astype(np.uint8), "RGBA").save(ZIEL / "haar_daten.png", optimize=True)


if __name__ == "__main__":
    main()
