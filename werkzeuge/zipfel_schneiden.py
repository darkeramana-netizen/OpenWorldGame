"""Herabhängende Zipfel aus einem MakeHuman-Kleidungsstück schneiden (Flächen in der .obj entfernen).

Aufruf: python3 werkzeuge/zipfel_schneiden.py <MH_DATA> <stueck.mhclo> [grenze_dm [armanteil]]

Ecken, die überwiegend an Armecken des Grundkörpers hängen und weiter als grenze_dm (MakeHuman-Einheiten,
Dezimeter; Vorgabe 0.6 = 6 cm) davon versetzt sind, gehören zu lang herabhängenden Ärmelzipfeln. Beim Senken der Arme
in die Standhaltung und beim Gehen wurden diese über die großen Versätze bis 25 cm gedehnt (Kleid der Bürgerin,
18.12.2026, Dreieckskanten bis 21 cm). Alle Flächen, die eine solche Ecke berühren, entfallen; die Ecken bleiben
(die Reihenfolge muss zur .mhclo passen). Die ursprüngliche .obj bleibt als <name>.obj.orig daneben.
armanteil (Vorgabe 0.5): ab welchem Anteil der Armknochen eine Ecke als Ärmel gilt. Beim Kleid der Bürgerin hängen die
unteren Lappen der Hängeärmel zum Teil an Rumpfecken (Anteil 0,3–0,5); im Sitzen mit den Händen auf der Bank standen
sie zerfetzt hinter den Ellbogen ab (18.12.2026), daher dort 0.3.
"""
import json, shutil, sys
from pathlib import Path

import numpy as np


def zipfel_ecken(mh, mhclo, grenze, anteil=0.5):
    zeilen = open(mhclo, encoding="utf-8", errors="replace").read().split("\n")
    start = next(k for k, z in enumerate(zeilen) if z.strip() == "verts 0")
    refs = []
    for z in zeilen[start + 1:]:
        t = z.split()
        if len(t) == 9:
            refs.append([float(x) for x in t])
        elif len(t) == 1 and t[0].isdigit():
            refs.append([int(t[0]), 0, 0, 1, 0, 0, 0, 0, 0])
        else:
            break
    r = np.array(refs)
    gew = json.loads((Path(mh) / "rigs" / "default_weights.mhw").read_text())["weights"]
    arm = np.zeros(int(r[:, :3].max()) + 1)
    for knochen, liste in gew.items():
        if knochen.startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "hand")):
            for i, w in liste:
                if i < len(arm):
                    arm[i] += w
    armanteil = (arm[r[:, :3].astype(int)] * r[:, 3:6]).sum(1)
    versatz = np.linalg.norm(r[:, 6:9], axis=1)
    return np.flatnonzero((armanteil > anteil) & (versatz > grenze))


def main():
    mh, mhclo = sys.argv[1], Path(sys.argv[2])
    grenze = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
    anteil = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
    obj = mhclo.parent / next(z.split()[1] for z in open(mhclo, encoding="utf-8", errors="replace")
                              if z.startswith("obj_file"))
    orig = obj.with_suffix(".obj.orig")
    if not orig.exists():
        shutil.copy(obj, orig)
    weg = set(int(i) for i in zipfel_ecken(mh, mhclo, grenze, anteil))
    aus, n_weg = [], 0
    for z in open(orig, encoding="utf-8", errors="replace"):
        if z.startswith("f "):
            ecken = [int(t.split("/")[0]) - 1 for t in z.split()[1:]]
            if any(e in weg for e in ecken):
                n_weg += 1
                continue
        aus.append(z)
    obj.write_text("".join(aus))
    print(f"{len(weg)} Zipfelecken, {n_weg} Flächen entfernt: {obj}")


if __name__ == "__main__":
    main()
