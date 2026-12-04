"""Knochengewichte der Haut für hautnahe Anhänge (Haar, Kopfhaut, Bart): dieselbe Quelle wie der Körper im Bauskript
(MakeHuman default_weights.mhw, auf die Quaternius-Knochen gelegt, werkzeuge/mensch_bauen.py). Genutzt von
werkzeuge/haar_karten.py und werkzeuge/groom."""
import json

import mensch_bauen as mb


def haut_gewichte(mh):
    """Knochengewichte je Ecke des Grundkörpers wie im Bauskript (MakeHuman default_weights.mhw, auf die
    Quaternius-Knochen zusammengelegt): Liste von {Knochenname: Gewicht}."""
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    mh_eltern = {b: d["parent"] for b, d in skel["bones"].items() if d["parent"]}
    gw = json.loads((mh / "rigs" / "default_weights.mhw").read_text())["weights"]
    je_ecke = {}
    for b, liste in gw.items():
        q = mb.mh_zu_q(b, mh_eltern)
        for i, wt in liste:
            d = je_ecke.setdefault(int(i), {})
            d[q] = d.get(q, 0.0) + wt
    return je_ecke


def haut_knochen(bindung, haut_gew):
    """Gewichte je Ecke eines hautnahen Stücks: die der drei Ecken seines Bindungsdreiecks, baryzentrisch gemischt,
    höchstens vier Knochen. Ergibt (Knochentabelle, [(4 Nummern, 4 Gewichte)])."""
    tabelle, nummer, je = [], {}, []
    for idx, w, _ in bindung:
        d = {}
        for e, x in zip(idx, w):
            for q, g in haut_gew.get(int(e), {"Head": 1.0}).items():
                d[q] = d.get(q, 0.0) + float(x) * g
        p = sorted(d.items(), key=lambda kv: -kv[1])[:4]
        sm = sum(g for _, g in p) or 1.0
        for q, _ in p:
            if q not in nummer:
                nummer[q] = len(tabelle)
                tabelle.append(q)
        j4 = [nummer[q] for q, _ in p] + [0] * (4 - len(p))
        w4 = [g / sm for _, g in p] + [0.0] * (4 - len(p))
        je.append((tuple(j4), tuple(w4)))
    return tabelle, je
