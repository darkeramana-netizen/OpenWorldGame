"""Prüfung der Bartmasken in der Haut (B2). Aufruf: python3 werkzeuge/groom/pruefe_bart_haut.py MH_DATA SYSTEM_ASSETS
Liest die gebauten Masken (modelle/figuren/persona/groom/<name>_haut.png, frisur_bauen.py) und beendet sich mit
Fehlercode, wenn eine Prüfung scheitert.

Geprüft werden die Fehler aus der Entwicklung: Striche quer über die Lippen (Ende eines Haars über den nächsten
Hautpunkt in einer Falte), Haare flach auf dem Lippenrot, Deckung zu gering (Kurzbart wirkte hautfarben), dazu
Bart nur in der Bartfläche (nicht auf Nase, Stirn, Schultern) und kein gleichmäßiger Schleier (einzelne Haare).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bart_felder import BartFelder  # noqa: E402
from felder import lade_beschreibung  # noqa: E402
from kopf import Kopf  # noqa: E402

GROOM = Path(__file__).resolve().parents[2] / "modelle" / "figuren" / "persona" / "groom"
# Deckung am Kinn (gemittelt über etwa 4 mm): Stoppeln einzelne Haare, Kurzbart deckt die Haut weitgehend
# Vollbart (B3): in der Haut nur die Wurzeln, die Karten liegen darüber
KINN = {"bart_stoppeln": (0.1, 0.4), "bart_kurz": (0.6, 0.95), "bart_voll": (0.05, 0.3)}
fehler = []


def pruefe(bedingung, text):
    print(("OK    " if bedingung else "FEHLER") + " " + text)
    if not bedingung:
        fehler.append(text)


def main():
    k = Kopf(Path(sys.argv[1]), Path(sys.argv[2]))
    for name, (lo, hi) in KINN.items():
        print(name)
        f = BartFelder(k, lade_beschreibung(name))
        bm = f.merkmale
        roh = np.asarray(Image.open(GROOM / f"{name}_haut.png"), np.float32) / 255.0
        G = roh.shape[0]
        mittel = uniform_filter(roh, 15)

        def lies(bild, t, w):
            uv = k.uv_von(t, w)
            return bild[np.clip(((1 - uv[:, 1]) * G).astype(int), 0, G - 1), np.clip((uv[:, 0] * G).astype(int), 0, G - 1)]

        # Deckung je Region
        p, n, t, w = k.abtasten(f.dreiecke(), 2e5, np.random.default_rng(3))
        g, d = f.regionen(p), f.dichte(p)
        m = lies(mittel, t, w)
        kinn = (g[:, 1] > 0.8) & (d > 0.8)
        pruefe(lo <= m[kinn].mean() <= hi, f"Deckung am Kinn {m[kinn].mean():.2f} ({lo}–{hi})")
        # keine Deckung außerhalb des Barts (2 mm Spiel für Haare, die über die Linie wachsen)
        aussen = f.ansatz(p) < -0.004
        pruefe(lies(roh, t[aussen], w[aussen]).max() < 0.05,
               f"außerhalb der Bartlinie (4 mm) kein Bart (höchstens {lies(roh, t[aussen], w[aussen]).max():.2f})")
        # Lippenrot frei: mitten auf den Lippen (2 mm innerhalb des Rands) kein Strich
        q, _, tq, wq = k.abtasten(np.arange(len(k.tri)), 2e6, np.random.default_rng(4))
        lippe = (np.abs(q[:, 0]) < 0.03) & (np.abs(q[:, 1] - bm["mund_y"]) < 0.02) & (f._abstand_lippe(q) < -0.002)
        lippe &= q[:, 2] > f._lippen[:, 2].max() - 0.01
        auf = lies(roh, tq[lippe], wq[lippe])
        pruefe(lippe.sum() > 100 and (auf > 0.1).mean() < 0.002,
               f"Lippenrot frei: {100 * (auf > 0.1).mean():.2f} % von {lippe.sum()} Orten mit Strich (< 0,2 %)")
        # einzelne Haare, kein Schleier: Die Deckung schwankt von Pixel zu Pixel stark (zwischen Haar und Haut);
        # ein gleichmäßiger Farbschleier schwankte kaum. Gemessen am Höchstwert für diese mittlere Deckung m (nur
        # Haar oder nur Haut: Schwankung/Mittel = √((1 − m)/m))
        voll = lies(roh, t[kinn], w[kinn])
        mv = max(voll.mean(), 1e-6)
        schwankung = voll.std() / mv / np.sqrt(max(1.0 - mv, 1e-6) / mv)
        pruefe(schwankung > 0.4 or name == "bart_voll", f"Haare einzeln, kein Schleier: Schwankung am Kinn {schwankung:.2f} des Höchstwerts (> 0,4)")
    print(f"{len(fehler)} Fehler")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
