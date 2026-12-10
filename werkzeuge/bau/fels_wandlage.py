"""Lage eines Felswand-Scans als aufrechte Wandplatte (für die Fels-Haut, szenen/welt/felssockel.gd).

Die Felswand-Scans von Poly Haven liegen nicht aufrecht: Ihre Front (die Flächennormale, über alle Dreiecke
gemittelt) zeigt 30–45° nach oben und einige Grad zur Seite. Aufrecht vor eine Wand gestellt, ragte ihr Fuß dann als
Brett heraus (Mängelliste M17, „Regalbretter“). Hier wird die Drehung bestimmt, die die Front waagrecht nach +z
stellt, so wie felsen.gd sie anwendet (erst um x kippen, dann um y drehen), und in dieser Lage gemessen:
Breite, Höhe, Mitte in x, Unterkante und wo die Front liegt (gewichteter Median der Tiefe der nach vorn weisenden
Flächen). Alle Maße in Metern des Scans (Größe 1).
"""
import json
import math
from pathlib import Path

import numpy as np

PROJEKT = Path(__file__).resolve().parents[2]


def _lies(pfad: Path):
    g = json.loads(pfad.read_text())
    daten = pfad.with_suffix(".bin").read_bytes()

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        typ = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a["componentType"]]
        anfang = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        werte = np.frombuffer(daten, typ, a["count"] * n, anfang)
        return werte.reshape(-1, n) if n > 1 else werte

    teil = g["meshes"][0]["primitives"][0]
    return acc(teil["attributes"]["POSITION"]).astype(float), acc(teil["indices"]).astype(int).reshape(-1, 3)


def _dreh_x(w):
    c, s = math.cos(w), math.sin(w)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _dreh_y(w):
    c, s = math.cos(w), math.sin(w)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def wandlage(res_pfad: str) -> dict:
    """Für felsen.gd: neigung (Grad, Feld 5 eines Stücks), gier (Grad, zur Gier der Wand addieren), dazu
    mitte_x, unten_y, front_z, breite, hoehe in aufrechter Lage."""
    p, idx = _lies(PROJEKT / res_pfad.removeprefix("res://"))
    a, b, c = p[idx[:, 0]], p[idx[:, 1]], p[idx[:, 2]]
    n = np.cross(b - a, c - a)
    s = n.sum(0)
    s /= np.linalg.norm(s)
    # felsen.gd: Basis(UP, gier) * Basis(RIGHT, -neigung). Erst so kippen, dass die Front waagrecht liegt ...
    kipp = math.atan2(s[1], math.hypot(s[0], s[2]))
    rx = _dreh_x(kipp)
    s2 = rx @ s
    # ... dann um y, bis sie nach +z zeigt
    dreh = -math.atan2(s2[0], s2[2])
    r = _dreh_y(dreh) @ rx
    q = p @ r.T
    lo, hi = q.min(0), q.max(0)
    mitten = ((a + b + c) / 3.0) @ r.T
    nn = n @ r.T
    vorn = nn[:, 2] > 0.0
    gewicht = np.linalg.norm(nn[vorn], axis=1)
    tiefe = mitten[vorn, 2]
    ordnung = np.argsort(tiefe)
    summe = np.cumsum(gewicht[ordnung]) / gewicht.sum()
    front = float(tiefe[ordnung][np.searchsorted(summe, 0.5)])
    return {"neigung": -math.degrees(kipp), "gier": math.degrees(dreh), "mitte_x": float((lo[0] + hi[0]) / 2),
            "unten_y": float(lo[1]), "front_z": front, "breite": float(hi[0] - lo[0]), "hoehe": float(hi[1] - lo[1])}


if __name__ == "__main__":
    import sys
    for pfad in sys.argv[1:]:
        print(pfad, {k: round(v, 3) for k, v in wandlage(pfad).items()})
