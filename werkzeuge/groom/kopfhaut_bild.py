"""Kopfhautmaske für das Hautmaterial bauen (K5).

Aufruf: python3 werkzeuge/groom/kopfhaut_bild.py MH_DATA SYSTEM_ASSETS <name> <ziel> [saat]
Ergebnis: <ziel>/kopfhaut.png (Graustufen 4096², UV der Haut). Ansicht mit werkzeuge/groom/felder_probe.gd
(KOPFHAUT = 1, dazu KARTEN = 1).
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from felder import Felder, lade_beschreibung  # noqa: E402
from kopf import Kopf  # noqa: E402
from kopfhaut import Kopfhaut  # noqa: E402
from straehnen import Straehnen  # noqa: E402


def main():
    mh, sysa, name, ziel = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    saat = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    ziel.mkdir(parents=True, exist_ok=True)
    kopf = Kopf(mh, sysa)
    f = Felder(kopf, lade_beschreibung(name))
    st = Straehnen(kopf, f, np.random.default_rng(saat))
    t = time.time()
    kh = Kopfhaut(st, np.random.default_rng(saat + 2))
    a = kh.speichere(ziel / "kopfhaut.png")
    kz = {"echte_haare": kh.zahl_haare, "zeit_s": round(time.time() - t, 1),
          "maske_mittel_im_haar": round(float(a[a > 0.01].mean()), 3)}
    (ziel / "kopfhaut.json").write_text(json.dumps(kz, indent=1))
    print(json.dumps(kz))


if __name__ == "__main__":
    main()
