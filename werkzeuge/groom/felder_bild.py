"""Sichtprüfung der Groom-Felder (K2): Karten im UV-Raum der Haut und Nadeln für Wuchsrichtung und Wuchswinkel.

Aufruf: python3 werkzeuge/groom/felder_bild.py MH_DATA SYSTEM_ASSETS <name> <ziel>
Ergebnisse in <ziel> (nicht im Spiel; werkzeuge/groom/felder_probe.gd zeigt sie auf dem Kopf):
  dichte.png    Haardichte (Haarfarbe, Deckung = Dichte) mit Höhenlinien des Abstands zum Ansatz alle 5 mm
  regionen.png  Regionen in Farben (Stirn rot, Oberkopf gelb, Wirbel weiß, Seiten grün, über dem Ohr türkis,
                Hinterkopf blau, Nacken violett)
  laenge.png    Länge von 1 cm (blau) bis 5 cm (rot)
  nadeln.bin.gz Anhang "groomprobe/nadeln": je Wurzel eine Nadel (8 mm) in Wuchsrichtung und Wuchswinkel,
                dunkel an der Wurzel, hell an der Spitze
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ausgabe import Stueck, raender_fuellen, raster_uv, schreibe  # noqa: E402
from felder import Felder, glatt, lade_beschreibung  # noqa: E402
from kopf import Kopf  # noqa: E402

GROESSE = 2048
FARBEN = np.array([[0.9, 0.15, 0.1], [0.95, 0.85, 0.1], [1, 1, 1], [0.15, 0.75, 0.2], [0.1, 0.8, 0.8],
                   [0.15, 0.3, 0.95], [0.65, 0.2, 0.85]])


def bild(rgba, maske, pfad):
    a = (np.clip(rgba, 0, 1) * 255).astype(np.uint8)
    a[~maske] = 0
    Image.fromarray(a, "RGBA").save(pfad)


def rampe(t):
    t = np.clip(t, 0, 1)[:, None]
    return (1 - t) * np.array([0.1, 0.3, 1.0]) + t * np.array([1.0, 0.15, 0.05]) + \
        (4 * t * (1 - t)) * np.array([0.2, 0.6, -0.2])


def nadeln(kopf, felder, zufall):
    d = felder.dreiecke()
    p, n, _, _ = kopf.abtasten(d, 1.6e4, zufall)            # 1,6 je cm²
    drin = felder.dichte(p) > zufall.random(len(p))
    p, n = p[drin], n[drin]
    t = felder.richtung(p, n)
    a = np.radians(felder.wuchswinkel(p))
    h = t * np.cos(a)[:, None] + n * np.sin(a)[:, None]
    quer = np.cross(n, t)
    L, b = 0.010, 0.0007
    P, F, T = [], [], []
    for i in range(len(p)):
        w = p[i] + n[i] * 0.0003
        s = w + h[i] * L
        k = len(P)
        P += [w - quer[i] * b, w + quer[i] * b, s]
        F += [(0.08, 0.05, 0.03, 1), (0.08, 0.05, 0.03, 1), (1.0, 0.95, 0.6, 1)]
        T += [(k, k + 1, k + 2), (k, k + 2, k + 1)]
    return Stueck("groomprobe/nadeln", np.array(P), np.zeros((len(P), 2)), np.array(T), np.array(F), farben=True), len(p)


def main():
    mh, sysa, name, ziel = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    ziel.mkdir(parents=True, exist_ok=True)
    kopf = Kopf(mh, sysa)
    f = Felder(kopf, lade_beschreibung(name))
    dreiecke = f.dreiecke()
    farbe = np.array([0.16, 0.1, 0.06])

    def dichte(p, n):
        s = f.ansatz(p)
        d = f.dichte(p)
        linie = np.abs(((s * 1000.0 + 2.5) % 5.0) - 2.5) < 0.25          # Höhenlinien alle 5 mm
        linie &=(s > -0.0125) & (s < 0.0175)
        rgb = np.where(linie[:, None], np.array([1.0, 0.9, 0.2]), farbe)
        a = np.where(linie, 1.0, 0.92 * d)
        null = np.abs(s) < 0.0003                                       # die Linie des Ansatzes selbst
        rgb = np.where(null[:, None], np.array([1.0, 0.1, 0.1]), rgb)
        a = np.where(null, 1.0, a)
        return np.concatenate([rgb, a[:, None]], 1)

    def regionen(p, n):
        g = f.regionen(p)
        return np.concatenate([g @ FARBEN, (0.85 * glatt(0.0, 0.002, f.ansatz(p) + 0.001))[:, None]], 1)

    def laenge(p, n):
        t = (f.laenge(p) - 0.01) / 0.04
        return np.concatenate([rampe(t), (0.9 * glatt(0.0, 0.002, f.ansatz(p) + 0.001))[:, None]], 1)

    for nm, fn in (("dichte", dichte), ("regionen", regionen), ("laenge", laenge)):
        b, m = raster_uv(kopf, dreiecke, GROESSE, fn)
        bild(*raender_fuellen(b, m), ziel / f"{nm}.png")
    st, anzahl = nadeln(kopf, f, np.random.default_rng(3))
    schreibe(ziel / "nadeln.bin.gz", [st], kopf)
    print(f"Felder {name}: {anzahl} Nadeln, Wirbel {np.round(f.wirbel, 4).tolist()}")


if __name__ == "__main__":
    main()
