"""Strähnenatlas für Haar- und Bartkarten (PERSONA Haar 2.4; selbst erzeugt, CC0).

Jede Karte im Atlas zeigt viele einzelne Haare. Sie werden in doppelter Auflösung gezeichnet und dann verkleinert
(weiche Kanten). Die Haare laufen von der Wurzel (oben in der Karte) zur Spitze und sind zu Büscheln gruppiert, die zur
Spitze hin zusammenlaufen. Echtes Haar wirkt nicht wie eine gestrichene Fläche, weil es aus solchen Büscheln besteht
und weil in deren Zwischenräumen, im Schatten der Nachbarn, dunkleres Haar liegt. Das zeichnet der Atlas nach:
  - Tiefe je Haar: hintere Haare sind dunkler (Schatten der vorderen).
  - Verschattung im Büschel: Haare am Büschelrand sind dunkler als in der Mitte, Zwischenräume bleiben dunkel.
  - Helligkeit längs des Haars: Sie schwankt langsam, das Haar ist gedreht und das Licht wechselt.
  - Ton je Büschel: Jedes Büschel ist etwas heller oder dunkler als die anderen.
Zwei Texturen (4096 × 4096):
  haar_farbe.png  RGB: Helligkeit je Haar (Grau, das Material färbt); A: Deckung
  haar_daten.png  R, G: Wuchsrichtung in der Karte (0,5 = gerade); B: Wurzel (0) bis Spitze (1); A: Zufall je Haar
                  (der Shader verschiebt damit Ton und Glanz je Haar)
Aufteilung: 8 Spalten zu 512 Pixel, drei Reihen (REIHEN: Anfang und Höhe als Anteil der Texturhöhe):
  Reihe 0 lang (2048 Pixel hoch), Reihe 1 kurz (1024), Reihe 2 kraus (1024; Bart, Locken).
Kartenarten (Spalten; Lagen in werkzeuge/haar_karten.py: innen 0–2, Mitte 3–5, außen 6–7):
  0 dicht, breite Büschel        1 dicht, schmale Büschel     2 dicht, gemischt, leicht wellig
  3 feine Strähnen mit Lücken    4 mittlere Strähnen, Spitzen aufgespalten   5 Strähnen, wellig
  6 lose Einzelhaare             7 Abstehhaare (laufen aus der Strähne, gebogen, krisselig)
In Reihe 2 sind alle Haare kraus (kurze, unregelmäßige Wellen). Spalte 7 zeigt dort Locken (Spiralen).

Aufruf aus dem Projektordner:  python3 werkzeuge/haar_atlas.py
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona" / "haar"
S = 2                                   # Überabtastung
B = 512                                 # Breite einer Karte (Zielgröße)
GESAMT_H = 4096
SPALTEN = 8
REIHEN = ((0.0, 0.5), (0.5, 0.25), (0.75, 0.25))     # (Anfang, Höhe) je Reihe als Anteil der Texturhöhe

# Kartenarten: Büschel (Anzahl, Breite als Anteil der Karte), Haare je Büschel, Lauf zur Spitze ins Büschel,
# Wellung (Amplitude als Anteil der Karte, Wellen auf der Länge), Abstehen (Anteil der Haare), Spitzen aufspalten
ARTEN = {
    0: dict(buschel=4, streu=0.075, haare=230, lauf=0.40, welle=(0.006, 1.5), absteh=0.00, spalt=0.0),
    1: dict(buschel=9, streu=0.030, haare=105, lauf=0.55, welle=(0.006, 2.0), absteh=0.00, spalt=0.0),
    2: dict(buschel=6, streu=0.050, haare=150, lauf=0.45, welle=(0.020, 2.5), absteh=0.00, spalt=0.0),
    3: dict(buschel=10, streu=0.016, haare=38, lauf=0.70, welle=(0.008, 2.0), absteh=0.02, spalt=0.0),
    4: dict(buschel=6, streu=0.030, haare=70, lauf=0.65, welle=(0.010, 2.0), absteh=0.03, spalt=0.5),
    5: dict(buschel=6, streu=0.032, haare=70, lauf=0.60, welle=(0.030, 3.0), absteh=0.03, spalt=0.2),
    6: dict(buschel=1, streu=0.30, haare=55, lauf=0.0, welle=(0.012, 2.0), absteh=0.0, spalt=0.0),
    7: dict(buschel=1, streu=0.25, haare=40, lauf=0.0, welle=(0.010, 2.0), absteh=1.0, spalt=0.0),
}


def glatt_rauschen(zufall, n, staerke):
    """Langsames Rauschen über n Punkte (Summe weniger Sinuswellen), Mittel 0."""
    t = np.linspace(0.0, 1.0, n)
    w = np.zeros(n)
    for f in (1.3, 2.9, 5.1):
        w += math.sin(zufall.uniform(0, 6.28)) * np.sin(t * f * 6.28 + zufall.uniform(0, 6.28)) / f
    return w * staerke


def haar_bahn(zufall, art, reihe, x0, start, laenge, b, h, bu, kraus):
    """Punkte eines Haars (Zeichenraum) und Helligkeitsfaktor je Punkt (Drehung, Spirale)."""
    p = ARTEN[art]
    locke = reihe == 2 and art == 7
    n = 160 if (kraus or locke) else 40
    t = np.linspace(0.0, 1.0, n + 1)
    x_ende = bu["ende"] + (x0 - bu["mitte"]) * (1.0 - p["lauf"])      # zur Spitze ins Büschel
    zu = t ** 1.5
    x = x0 + (x_ende - x0) * zu
    welle_a, welle_f = p["welle"]
    x = x + bu["welle_a"] * np.sin(bu["welle_f"] * t * 6.28 + bu["welle_p"]) * np.minimum(1.0, t * 4.0)
    x = x + glatt_rauschen(zufall, n + 1, 0.012 * b) * t                # eigener leichter Lauf
    y = start + t * laenge
    hell = 1.0 + glatt_rauschen(zufall, n + 1, 0.10)                     # Drehung des Haars: Helligkeit schwankt
    if kraus and not locke:      # krauses Haar (Bart): kurze, unregelmäßige Wellen in beide Richtungen
        f = zufall.uniform(3.5, 6.0) * (laenge / (0.6 * h))
        amp = zufall.uniform(0.008, 0.02) * b
        phase = zufall.uniform(0, 6.28)
        x = x + amp * np.sin(f * t * 6.28 + phase + 0.8 * np.sin(2.3 * f * t * 6.28))
        y = y + 0.3 * amp * np.cos(f * t * 6.28 + phase)
    if locke:                    # Spirale, von vorn gesehen: Sinus quer, vorn hell, hinten dunkel
        windungen = zufall.uniform(3.0, 5.0)
        r = zufall.uniform(0.02, 0.035) * b * (0.6 + 0.4 * t)
        phi = windungen * t * 6.28 + zufall.uniform(0, 6.28)
        x = x0 + r * np.sin(phi) + (x_ende - x0) * 0.3 * zu
        hell = hell * (0.75 + 0.25 * np.cos(phi))
    if p["absteh"] > 0 and zufall.random() < p["absteh"]:
        # Abstehhaar: verlässt ab einer zufälligen Stelle die Strähne in einem Bogen, leicht krisselig
        t0 = zufall.uniform(0.15, 0.6)
        seite = zufall.choice((-1.0, 1.0))
        weg = np.clip(t - t0, 0.0, None)
        x = x + seite * zufall.uniform(0.15, 0.5) * b * weg ** 1.6
        y = y - zufall.uniform(0.0, 0.15) * laenge * weg ** 2
        x = x + zufall.uniform(0.002, 0.006) * b * np.sin(t * zufall.uniform(20, 40) + zufall.uniform(0, 6.28)) * (weg > 0)
    return np.stack([x, y], axis=1), hell


def karte(art, reihe, zufall):
    """Eine Karte: gibt (Deckung, Helligkeit, Richtung x, Richtung y, Wurzel-Spitze, Zufall) in Zielgröße zurück."""
    hoehe = int(GESAMT_H * REIHEN[reihe][1])
    b, h = B * S, hoehe * S
    bilder = [Image.new("L", (b, h), 0) for _ in range(6)]
    zd, zh, zrx, zry, zts, zzf = (ImageDraw.Draw(i) for i in bilder)
    p = ARTEN[art]
    kurz = reihe > 0
    kraus = reihe == 2
    laenge_max = h * 0.97
    haare = []
    zahl = p["buschel"]
    for k in range(zahl):
        mitte = b * (0.5 if zahl == 1 else 0.10 + 0.80 * (k + zufall.uniform(0.25, 0.75)) / zahl)
        if art == 2:             # gemischt: breite und schmale Büschel nebeneinander
            streu = p["streu"] * zufall.choice((0.5, 1.0, 1.6))
        else:
            streu = p["streu"] * zufall.uniform(0.8, 1.2)
        # Wellen je Länge gleich: kurze Karten zeigen nur einen Teil der Wellen (sonst wäre kurzes Haar kraus)
        bu = dict(mitte=mitte, ende=mitte + zufall.uniform(-0.06, 0.06) * b,
                  welle_a=p["welle"][0] * b * zufall.uniform(0.6, 1.4) * (0.6 if kurz else 1.0),
                  welle_f=p["welle"][1] * zufall.uniform(0.7, 1.3) * (0.5 if kurz else 1.0),
                  welle_p=zufall.uniform(0, 6.28),
                  ton=zufall.uniform(0.82, 1.12))
        laenge_b = laenge_max * zufall.uniform(0.75, 1.0)
        haare_je = int(p["haare"] * (0.8 if kurz else 1.0))
        for _ in range(haare_je):
            # dichte Arten: Wurzeln breiter verteilt als die Spitzen (deckt am Ansatz, Büschel bilden sich zur Spitze)
            versatz = zufall.gauss(0.0, streu * b * (1.5 if art <= 2 else 1.0))
            x0 = mitte + versatz
            if not (0.03 * b < x0 < 0.97 * b):
                continue
            # zu den Seiten der Karte ausdünnen (sonst zeichnet sich die Karte als Rechteck ab)
            rand = min(x0, b - x0) / (0.2 * b)
            if rand < 1.0 and zufall.random() > rand * rand * (3 - 2 * rand):
                continue
            # Wurzeln versetzt (keine gerade Wurzelkante): jedes Haar beginnt etwas tiefer in der Karte
            start = zufall.uniform(0.0, 0.14 if not kurz else 0.12) * h
            laenge = laenge_b * min(1.0, abs(zufall.gauss(0.85, 0.15)))
            if p["spalt"] > 0 and zufall.random() < p["spalt"]:
                laenge *= zufall.uniform(0.6, 0.9)          # aufgespaltene Spitzen: Teil der Haare endet früher
            laenge = min(laenge, laenge_max - start)
            dicke = zufall.uniform(1.0, 1.9) * S * (0.85 if kurz else 1.0) * (1.2 if kraus else 1.0)
            # Tiefe (0 hinten … 1 vorn) und Lage im Büschel (Rand dunkler, Verschattung durch die Nachbarn)
            tiefe = zufall.random()
            im_buschel = min(1.0, abs(versatz) / (2.2 * streu * b + 1e-6))
            grau = (0.32 + 0.68 * tiefe ** 0.8) * (1.0 - 0.35 * im_buschel ** 2) * bu["ton"] * zufall.uniform(0.9, 1.0)
            pkt, hell = haar_bahn(zufall, art, reihe, x0, start, laenge, b, h, bu, kraus)
            haare.append((tiefe, pkt, hell, dicke, grau, zufall.random(), start, laenge))
    haare.sort(key=lambda e: e[0])
    for tiefe, pkt, hell, dicke, grau, r, start, laenge in haare:
        n = len(pkt) - 1
        for i in range(n):
            t = (i + 0.5) / n
            w = max(1, int(round(dicke * (1.0 - 0.75 * t ** 1.5))))
            a, c = tuple(pkt[i]), tuple(pkt[i + 1])
            d = pkt[i + 1] - pkt[i]
            d = d / (np.linalg.norm(d) + 1e-9)
            # an der Wurzel weich einblenden (sonst beginnt jede Karte mit einer Kante), zur Spitze auslaufen
            ein = min(1.0, t / (0.12 if kurz else 0.07))
            zd.line([a, c], fill=int(255 * ein * (1.0 - max(0.0, t - 0.8) / 0.2 * 0.7)), width=w)
            g = grau * float(hell[i]) * (0.8 + 0.2 * min(1.0, t / 0.3))               # Wurzel etwas dunkler
            zh.line([a, c], fill=int(255 * min(1.0, g)), width=w)
            zrx.line([a, c], fill=int(128 + 127 * d[0]), width=w)
            zry.line([a, c], fill=int(128 + 127 * d[1]), width=w)
            zts.line([a, c], fill=int(255 * min(1.0, (start + t * laenge) / laenge_max)), width=w)
            zzf.line([a, c], fill=int(255 * r), width=w)
    klein = lambda im: np.asarray(im.resize((B, hoehe), Image.BOX), np.float32) / 255.0
    return [klein(i) for i in bilder]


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
    zufall = random.Random(1750)
    ZIEL.mkdir(parents=True, exist_ok=True)
    farbe = np.zeros((GESAMT_H, B * SPALTEN, 4), np.float32)
    daten = np.zeros((GESAMT_H, B * SPALTEN, 4), np.float32)
    for reihe, (anfang, _) in enumerate(REIHEN):
        for sp in range(SPALTEN):
            deck, hell, rx, ry, ts, zf = karte(sp, reihe, zufall)
            y0, x0 = int(anfang * GESAMT_H), sp * B
            y1 = y0 + deck.shape[0]
            # Helligkeit und Daten sind dort, wo ein Haar liegt, durch die Deckung gewichtet: zurückrechnen, dann ausbluten
            g = np.maximum(deck, 1e-3)
            hell_n = ausbluten_feld(np.clip(hell / g, 0, 1), deck)
            # alle Karten gleich hell im Mittel der gedeckten Fläche (sonst fallen einzelne Karten als Flecken auf)
            gedeckt = deck > 0.3
            if gedeckt.any():
                hell_n = np.clip(hell_n * (0.74 / max(float(hell_n[gedeckt].mean()), 1e-3)), 0, 1)
            farbe[y0:y1, x0:x0 + B] = np.dstack([hell_n, hell_n, hell_n, deck])
            daten[y0:y1, x0:x0 + B] = np.dstack([ausbluten_feld(np.clip(rx / g, 0, 1), deck),
                                                ausbluten_feld(np.clip(ry / g, 0, 1), deck),
                                                ausbluten_feld(np.clip(ts / g, 0, 1), deck),
                                                ausbluten_feld(np.clip(zf / g, 0, 1), deck)])
            print("Karte", reihe, sp, "Deckung %.2f" % deck.mean())
    Image.fromarray((farbe * 255).clip(0, 255).astype(np.uint8), "RGBA").save(ZIEL / "haar_farbe.png", optimize=True)
    Image.fromarray((daten * 255).clip(0, 255).astype(np.uint8), "RGBA").save(ZIEL / "haar_daten.png", optimize=True)


if __name__ == "__main__":
    main()
