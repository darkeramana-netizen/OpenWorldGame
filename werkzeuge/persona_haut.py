"""Hautzonen für den Figurenbaukasten (PERSONA): eine Maske im UV des MakeHuman-Körpers, die der Hautshader
(szenen/figuren/haut_groom.gdshader) mit den Werten jeder Figur färbt: Bräune, Röte, Glanz, Schmutz an den Händen.

Die Zonen kommen aus werkzeuge/mensch_bauen.py (haut_zonen), gerechnet auf einem neutralen Körper (Mann, 25 Jahre,
alles mittel); das UV ist für alle Körperformen gleich.

Schreibt modelle/figuren/persona/haut_zonen.png (1024 px, RGBA):
  R  Sonne: Gesicht, Hals, Hände, halb die Unterarme (Bräune, Wetter)
  G  Röte: Nase, Wangen, Ohren
  B  Glanz: Stirn, Nase, Lippen (Haut dort fettiger, glatter)
  A  Hände (Schmutz, Schwielen)

Aufruf aus dem Projektordner:  python3 werkzeuge/persona_haut.py MH_DATA
MH_DATA: Ordner makehuman/data aus dem MakeHuman-Repository (CC0).
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mensch_bauen as mb  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona" / "haut_zonen.png"


def main():
    mh = Path(sys.argv[1])
    v, vt, flaechen = mb.baue_koerper(mh, 1.0, 25.0, 0.5, 0.5, 0.5)
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    gelenk = lambda n: v[skel["joints"][n]].mean(0)
    koerper_ids = sorted({e for g, ecken, _ in flaechen if g == "body" for e in ecken})
    boden = v[koerper_ids, 1].min()
    J = {"kopf": lambda b: gelenk(skel["bones"][b]["head"]), "schwanz": lambda b: gelenk(skel["bones"][b]["tail"]),
         "boden": boden}
    # Maßstab wie mensch_bauen.py: das Becken so hoch wie bei Quaternius
    _, _, qwelt = mb.lies_quaternius()
    s = (qwelt["pelvis"][1, 3] - qwelt["root"][1, 3]) / (mb.mh_ort("pelvis", J)[1] - boden)
    um = lambda p: (np.asarray(p) + np.array([0.0, -boden, 0.0])) * s
    V = um(v)
    kopf = um(mb.mh_ort("Head", J))
    z, _ = mb.haut_zonen([(e, t) for g_, e, t in flaechen if g_ == "body"], vt, V, kopf, 1024)
    glanz = np.maximum(z["glanz"], z["lippen"])
    bild = np.stack([z["sonne"], z["rot"], glanz, z["haende"]], axis=2)
    Image.fromarray((np.clip(bild, 0, 1) * 255).astype(np.uint8), "RGBA").save(ZIEL, optimize=True)
    print("geschrieben:", ZIEL, "Anteile:", [round(float((bild[..., k] > 0.5).mean()), 3) for k in range(4)])


if __name__ == "__main__":
    main()
