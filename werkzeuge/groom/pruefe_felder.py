"""Prüfung der Groom-Felder (K2) an der Referenzfrisur. Aufruf: python3 werkzeuge/groom/pruefe_felder.py MH_DATA
SYSTEM_ASSETS [name]. Beendet sich mit Fehlercode, wenn eine Prüfung scheitert.

Geprüft werden die Abnahmewerte aus docs/persona-groom.md (K1) und die Fehler, die bei der Entwicklung aufgetreten
sind: kahler Streifen in der hinteren Mitte (Orte genau bei φ = ±180° auf der Kante des Vielecks), Ohr zu hoch
(Schädel über dem Ohr als Muschel erkannt), Drehsinn des Wirbels.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from felder import Felder, lade_beschreibung  # noqa: E402
from kopf import Kopf  # noqa: E402

fehler = []


def pruefe(bedingung, text):
    print(("OK    " if bedingung else "FEHLER") + " " + text)
    if not bedingung:
        fehler.append(text)


def main():
    mh, sysa = Path(sys.argv[1]), Path(sys.argv[2])
    name = sys.argv[3] if len(sys.argv) > 3 else "kurz_natur"
    b = lade_beschreibung(name)
    k = Kopf(mh, sysa)
    f = Felder(k, b)
    m = k.merkmale
    z = np.random.default_rng(11)
    p, n, _, _ = k.abtasten(f.dreiecke(), 4e5, z)
    d = f.dichte(p)
    flaeche = float(d.sum() / 40.0)
    pruefe(500 <= flaeche <= 650, f"behaarte Fläche {flaeche:.0f} cm² (Kopfhaut des Mannes 500–650)")

    # hintere Mitte (Naht der UV, x = 0): volle Dichte
    H = f._haut_p
    mitte = H[(np.abs(H[:, 0]) < 0.0005) & (H[:, 2] < 0) & (H[:, 1] > m["ohr_oben_y"])]
    mitte = np.concatenate([mitte, mitte * np.array([0.0, 1.0, 1.0])])        # auch genau x = 0
    pruefe(f.dichte(mitte).min() > 0.99, f"volle Dichte in der hinteren Mitte (min {f.dichte(mitte).min():.2f})")

    # Ohr: auf der Muschel kein Haar, wenige mm über ihr beginnt es
    ohr_y = m["ohr_oben_y"]
    pruefe(1.67 < ohr_y < 1.69 and 1.62 < m["ohr_unten_y"] < 1.635,
           f"Ohrmuschel y {m['ohr_unten_y']:.3f}–{ohr_y:.3f} (Grundkörper 1,626–1,684)")
    ueber = H[(H[:, 0] < -0.05) & (np.abs(H[:, 2] - m["ohr_mitte"][2]) < 0.002)]
    ueber = ueber[np.argsort(ueber[:, 1])]
    beginn = ueber[f.dichte(ueber) > 0.5][:, 1]
    beginn = beginn[beginn > ohr_y - 0.01].min()
    pruefe(0.002 < beginn - ohr_y < 0.015, f"Haar über dem Ohr ab {1000 * (beginn - ohr_y):.1f} mm über der Muschel")

    # Stirn: Ansatz in der Mitte bei stirn_hoehe_ueber_brauen (± Verlauf und Unregelmäßigkeit)
    stirn = H[(np.abs(H[:, 0]) < 0.002) & (H[:, 2] > m["mitte"][2])]
    stirn = stirn[np.argsort(stirn[:, 1])]
    s = f.ansatz(stirn)
    y0 = stirn[np.argmax(s > 0), 1] - m["brauen_y"]
    soll = b["haaransatz"]["stirn_hoehe_ueber_brauen"]
    pruefe(abs(y0 - soll) < 0.006, f"Stirnansatz {100 * y0:.1f} cm über den Brauen (Vorgabe {100 * soll:.0f})")

    # Kotelette: vor dem Ohr auf halber Ohrhöhe Haar, 1 cm tiefer keines
    vor_ohr = lambda y: H[(H[:, 0] < -0.05) & (np.abs(H[:, 1] - y) < 0.0015) &
                          (np.abs(H[:, 2] - (m["ohr_mitte"][2] + m["ohr_halb"][1] + 0.015)) < 0.003)]
    oben, unten = vor_ohr(m["ohr_mitte"][1] + 0.005), vor_ohr(m["ohr_mitte"][1] - 0.012)
    pruefe(f.dichte(oben).mean() > 0.5 and f.dichte(unten).max() < 0.05,
           f"Kotelette bis zur Ohrmitte (Dichte darüber {f.dichte(oben).mean():.2f}, darunter {f.dichte(unten).max():.2f})")

    # Nacken: Haargrenze in der Mitte unter dem Ohransatz
    nacken = H[(np.abs(H[:, 0]) < 0.002) & (H[:, 2] < m["mitte"][2]) & (H[:, 1] < m["ohr_oben_y"])]
    nacken = nacken[np.argsort(nacken[:, 1])]
    yn = nacken[np.argmax(f.ansatz(nacken) > 0), 1]
    pruefe(m["ohr_unten_y"] - 0.02 < yn < m["ohr_unten_y"],
           f"Nackenlinie {1000 * (m['ohr_unten_y'] - yn):.0f} mm unter dem Ohransatz")

    # Seiten gleich (bis auf die Unregelmäßigkeit)
    li, re = d[p[:, 0] > 0.005].sum(), d[p[:, 0] < -0.005].sum()
    pruefe(abs(li - re) / (li + re) < 0.03, f"links und rechts gleich viel Haar ({li / re:.3f})")

    # Wirbel: Drehsinn (von außen gesehen, rechte Hand: n · (r × v) > 0 gegen den Uhrzeiger)
    ring = p[(np.linalg.norm(p - f.wirbel, axis=1) > 0.008) & (np.linalg.norm(p - f.wirbel, axis=1) < 0.025)]
    rn = n[(np.linalg.norm(p - f.wirbel, axis=1) > 0.008) & (np.linalg.norm(p - f.wirbel, axis=1) < 0.025)]
    v = f.richtung(ring, rn)
    dreh = np.mean(np.sum(rn * np.cross(ring - f.wirbel, v), axis=1) / np.linalg.norm(ring - f.wirbel, axis=1))
    soll_dreh = -1 if b["richtung"]["wirbel"]["drehsinn"] == "uhrzeiger" else 1
    pruefe(np.sign(dreh) == soll_dreh and abs(dreh) > 0.5, f"Wirbel dreht {b['richtung']['wirbel']['drehsinn']} ({dreh:+.2f})")
    pruefe(f.wirbel[0] < -0.005 and f.wirbel[2] < m["mitte"][2] - 0.03, "Wirbel hinten oben rechts")

    # Längen je Region im Rahmen der Beschreibung (Kern der Region, ohne Verlauf am Ansatz)
    g = f.regionen(p)
    L = f.laenge(p)
    voll = d > 0.99
    for i, r in enumerate(f.REGIONEN):
        if r not in b["laengen"]:
            continue
        kern = voll & (g[:, i] > 0.9)
        lo, hi = b["laengen"][r]
        if kern.sum() < 20:
            continue
        q = np.percentile(L[kern], [2, 98])
        pruefe(lo - 0.002 <= q[0] and q[1] <= hi + 0.002, f"Länge {r} {100 * q[0]:.1f}–{100 * q[1]:.1f} cm (Vorgabe {100 * lo:.1f}–{100 * hi:.1f})")

    # Richtung: Einheitsvektoren in der Hautebene; Seiten nach unten, Stirn nach vorn (Pony) oder zur Seite
    v = f.richtung(p, n)
    pruefe(np.allclose(np.linalg.norm(v, axis=1), 1, atol=1e-6) and np.abs(np.sum(v * n, axis=1)).max() < 1e-6,
           "Wuchsrichtung tangential und normiert")
    pruefe(v[voll & (g[:, 3] > 0.9), 1].mean() < -0.5, "Seiten wachsen nach unten")
    if b["richtung"]["stirn"].startswith("hoch"):
        vs = v[voll & (g[:, 0] > 0.9)]
        pruefe(vs[:, 2].mean() < 0.0 and np.abs(vs[:, 0]).mean() > 0.5, "Stirn hochgestrichen: zur Seite und zurück")
    else:
        pruefe(v[voll & (g[:, 0] > 0.9), 2].mean() > 0.4, "Stirn wächst nach vorn")
    w = f.wuchswinkel(p)
    pruefe(w.min() >= 9.9 and w.max() <= 30.1, f"Wuchswinkel {w.min():.0f}–{w.max():.0f}°")

    print(f"{len(fehler)} Fehler" if fehler else "alle Prüfungen bestanden")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
