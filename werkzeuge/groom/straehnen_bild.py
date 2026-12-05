"""Sichtprüfung der Strähnen (K3): jedes Haar als schmales Band, als Anhang "groomprobe/straehnen".

Aufruf: python3 werkzeuge/groom/straehnen_bild.py MH_DATA SYSTEM_ASSETS <name> <ziel> [saat]
Ergebnis: <ziel>/straehnen.bin.gz und <ziel>/straehnen.json (Kennzahlen). Ansicht mit
werkzeuge/groom/felder_probe.gd (STRAEHNEN = 1).

Das Band liegt quer zur Haut (Breite in der Hautebene), Breite aus Straehnen.breite (wie im Deckungsmaß): Ein
dargestelltes Haar steht für dichte / dargestellt echte Haare (Referenz 2,7), es ist deshalb etwa 0,19 mm breit statt
0,07 mm und läuft erst nahe der Spitze auf ein Drittel aus. Farbe: Wurzel dunkler, Spitze heller, je Haar gestreut.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ausgabe import Stueck, schreibe  # noqa: E402
from felder import lade_beschreibung  # noqa: E402
from felder_bild import felder_zu  # noqa: E402
from kopf import Kopf  # noqa: E402
from straehnen import Straehnen  # noqa: E402


def baender(st):
    P = st.punkte
    M, K, _ = P.shape
    d = np.gradient(P, axis=1)
    d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
    quer = np.cross(d, st.normale[:, None, :])
    quer /= np.maximum(np.linalg.norm(quer, axis=2, keepdims=True), 1e-9)
    u = np.linspace(0, 1, K)
    b = st.breite()[:, :, None]
    links, rechts = P - quer * b * 0.5, P + quer * b * 0.5
    E = np.stack([links, rechts], 2).reshape(-1, 3)                     # Haar, Punkt, Seite
    i = (np.arange(M)[:, None] * K + np.arange(K - 1)[None, :]).ravel() * 2
    T = np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i + 1, i + 3, i + 2], 1)])
    wurzel = np.array([0.075, 0.048, 0.03])
    spitze = np.array([0.115, 0.075, 0.045])
    ton = np.clip(1.0 + 0.12 * st.ton, 0.75, 1.3)[:, None, None]
    F = (wurzel + (spitze - wurzel) * (u ** 0.8)[:, None])[None] * ton
    F = np.repeat(np.concatenate([F, np.ones((M, K, 1))], 2)[:, :, None, :], 2, axis=2).reshape(-1, 4)
    return Stueck("groomprobe/straehnen", E, np.zeros((len(E), 2)), T, F, farben=True)


def main():
    mh, sysa, name, ziel = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    saat = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    ziel.mkdir(parents=True, exist_ok=True)
    kopf = Kopf(mh, sysa)
    f = felder_zu(kopf, lade_beschreibung(name))   # Kopfhaar oder Bart
    st = Straehnen(kopf, f, np.random.default_rng(saat))
    schreibe(ziel / "straehnen.bin.gz", [baender(st)], kopf)
    k = st.kennzahlen()
    (ziel / "straehnen.json").write_text(json.dumps(k, indent=1))
    print(json.dumps(k))


if __name__ == "__main__":
    main()
