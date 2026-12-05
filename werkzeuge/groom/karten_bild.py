"""Karten aus den Strähnen bauen und für die Sichtprüfung ablegen (K4).

Aufruf: python3 werkzeuge/groom/karten_bild.py MH_DATA SYSTEM_ASSETS <name> <ziel> [saat]
Ergebnis in <ziel>: karten.bin.gz (Anhang "groomprobe/karten"), karten_farbe.png, karten_daten.png, karten.json.
Ansicht mit werkzeuge/groom/felder_probe.gd (KARTEN = 1).
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ausgabe import schreibe  # noqa: E402
from felder import lade_beschreibung  # noqa: E402
from felder_bild import felder_zu  # noqa: E402
from karten import Karten  # noqa: E402
from kopf import Kopf  # noqa: E402
from straehnen import Straehnen  # noqa: E402


def main():
    mh, sysa, name, ziel = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    saat = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    ziel.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    kopf = Kopf(mh, sysa)
    f = felder_zu(kopf, lade_beschreibung(name))   # Kopfhaar oder Bart
    st = Straehnen(kopf, f, np.random.default_rng(saat))
    t1 = time.time()
    k = Karten(st, np.random.default_rng(saat + 1))
    t2 = time.time()
    farbe, daten = k.backen()
    t3 = time.time()
    Image.fromarray(farbe, "RGBA").save(ziel / "karten_farbe.png")
    Image.fromarray(daten, "RGBA").save(ziel / "karten_daten.png")
    schreibe(ziel / "karten.bin.gz", [k.stueck("groomprobe/karten")], kopf)
    kz = k.kennzahlen()
    kz["zeit_s"] = {"straehnen": round(t1 - t0, 1), "karten": round(t2 - t1, 1), "backen": round(t3 - t2, 1),
                    "ausgabe": round(time.time() - t3, 1)}
    (ziel / "karten.json").write_text(json.dumps(kz, indent=1))
    print(json.dumps(kz))


if __name__ == "__main__":
    main()
