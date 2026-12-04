"""Groom-Frisuren für das Spiel bauen (PERSONA Haar, K7).

Aufruf: python3 werkzeuge/groom/frisur_bauen.py MH_DATA SYSTEM_ASSETS [name …]
Ohne Namen: alle Beschreibungen in modelle/figuren/persona/groom/*.json.

Je Frisur: Strähnen (K3) → Karten (K4) mit gebackenem Atlas → Kopfhautmaske im UV der Haut (K5). Ergebnis in
modelle/figuren/persona/:
  groom.bin.gz                 Anhänge "haarkarten/<name>" (Format wie haar.bin.gz, folgen jeder Form des Körpers)
  groom.json                   je Anhang: Atlas, Kopfhautmaske, Werte des Haarshaders (aus "darstellung", K6)
  groom/<name>_farbe.png       Atlas Helligkeit und Deckung
  groom/<name>_daten.png       Atlas Neigung, Stelle, Zufall
  groom/<name>_kopfhaut.png    Maske der Kopfhaut (Graustufen, UV der Haut)
Die alten Frisuren (haar.bin.gz, werkzeuge/haar_karten.py) bleiben unverändert daneben.
"""
import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ausgabe import schreibe  # noqa: E402
from felder import Felder, lade_beschreibung  # noqa: E402
from karten import Karten  # noqa: E402
from kopf import Kopf  # noqa: E402
from kopfhaut import Kopfhaut  # noqa: E402
from straehnen import Straehnen  # noqa: E402

PERSONA = Path(__file__).resolve().parents[2] / "modelle" / "figuren" / "persona"
SAAT = 5


def baue(kopf, name):
    t0 = time.time()
    b = lade_beschreibung(name)
    f = Felder(kopf, b)
    st = Straehnen(kopf, f, np.random.default_rng(SAAT))
    k = Karten(st, np.random.default_rng(SAAT + 1))
    farbe, daten = k.backen()
    Image.fromarray(farbe, "RGBA").save(PERSONA / "groom" / f"{name}_farbe.png", optimize=True)
    Image.fromarray(daten, "RGBA").save(PERSONA / "groom" / f"{name}_daten.png", optimize=True)
    kh = Kopfhaut(st, np.random.default_rng(SAAT + 2))
    kh.speichere(PERSONA / "groom" / f"{name}_kopfhaut.png")
    stueck = k.stueck("haarkarten/" + name)
    darstellung = {s: w for s, w in b.get("darstellung", {}).items() if not s.startswith("_")}
    info = {"frisur": name, "groom": True, "geschlecht": b.get("geschlecht", ""),
            "farbe": f"groom/{name}_farbe.png", "daten": f"groom/{name}_daten.png",
            "kopfhaut_maske": f"groom/{name}_kopfhaut.png", "darstellung": darstellung,
            "kennzahlen": k.kennzahlen() | {"echte_haare_kopfhaut": kh.zahl_haare,
                                            "zeit_s": round(time.time() - t0, 1)}}
    return stueck, info


def main():
    mh, sysa = Path(sys.argv[1]), Path(sys.argv[2])
    # ohne Namen: alle Frisuren (Bärte haben "art": "bart" und eigene Felder, bart_felder.py)
    namen = sys.argv[3:] or sorted(p.stem for p in (PERSONA / "groom").glob("*.json")
                                   if json.loads(p.read_text()).get("art") != "bart")
    kopf = Kopf(mh, sysa)
    stuecke, info = [], {}
    for name in namen:
        s, i = baue(kopf, name)
        stuecke.append(s)
        info["haarkarten/" + name] = i
        print(name, json.dumps(i["kennzahlen"]))
    roh = PERSONA / "groom.bin.gz"
    schreibe(roh, stuecke, kopf)
    # gzip ohne Zeitstempel: gleiche Eingabe, gleiche Datei (sonst ändert jeder Lauf das Repository)
    daten = gzip.decompress(roh.read_bytes())
    roh.write_bytes(gzip.compress(daten, 9, mtime=0))
    (PERSONA / "groom.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
    print(f"{len(stuecke)} Groom-Frisuren, {roh.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
