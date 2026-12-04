"""Prüfung der Strähnen (K3) an der Referenzfrisur. Aufruf: python3 werkzeuge/groom/pruefe_straehnen.py MH_DATA
SYSTEM_ASSETS [name]. Beendet sich mit Fehlercode, wenn eine Prüfung scheitert.

Deckung: gerasterter Anteil der Haut unter den Bändern (straehnen.Straehnen.deckung; Breite = echte Haare je
dargestelltes Haar × Durchmesser), je Fleck von 6 mm. Höhe: größter Abstand eines Haars von der Haut (Volumen, Abnahmekriterium).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from felder import Felder, lade_beschreibung  # noqa: E402
from kopf import Kopf  # noqa: E402
from straehnen import ART_NORMAL, ART_VORLAEUFER, Straehnen  # noqa: E402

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
    s = Straehnen(k, f, np.random.default_rng(5))
    kz = s.kennzahlen()
    flaeche = float(f.dichte(k.abtasten(f.dreiecke(), 4e5, np.random.default_rng(1))[0]).sum() / 40.0)
    soll = b["haar"]["dargestellt_je_cm2"] * flaeche
    pruefe(abs(kz["haare"] - soll) / soll < 0.1, f"{kz['haare']} Haare (Soll {soll:.0f} aus {flaeche:.0f} cm²)")
    anteile = np.bincount(np.bincount(s.einheit), minlength=5)[1:5] / s.zahl_einheiten
    pruefe(0.5 < anteile[0] < 0.75, f"Follikeleinheiten 1–4 Haare: {np.round(anteile, 2).tolist()}")
    pruefe(kz["vorlaeufer"] > 50, f"{kz['vorlaeufer']} Vorläufer vor dem Ansatz")
    v = s.wurzel[s.art == ART_VORLAEUFER]
    pruefe(f.ansatz(v).min() > -0.0045 if len(v) else True, "Vorläufer höchstens 4 mm vor der Linie")

    # nicht in der Haut und nicht in den Ohren
    P = s.punkte[:, 1:].reshape(-1, 3)
    _, _, h = s.haut(P)
    pruefe((h < -0.001).mean() < 0.001, f"Punkte mehr als 1 mm unter der Haut: {(h < -0.001).sum()} von {len(h)}")
    tiefe = np.linalg.norm(s.aus_dem_ohr(P.copy()) - P, axis=1)
    pruefe(tiefe.max() < 0.0015, f"kein Haar in den Ohrmuscheln (höchstens {1000 * tiefe.max():.2f} mm im Rand von 2 mm)")

    # Länge der Kurven wie im Feld (± Streuung)
    lk = np.linalg.norm(np.diff(s.punkte, axis=1), axis=2).sum(1)
    abw = np.abs(lk / s.laenge - 1)
    pruefe(np.percentile(abw, 99.9) < 0.05, f"Kurvenlänge wie im Feld: 99,9 % weichen weniger als {100 * np.percentile(abw, 99.9):.1f} % ab")

    # Stirn: ohne Pony fallen die Spitzen nicht über die Stirn (Haut vor der Linie, oberhalb der Brauen)
    if b["richtung"]["stirn"].startswith("hoch"):
        sp, _, _ = s.haut(s.punkte[:, -1])
        m = k.merkmale
        ueber = (f.ansatz(sp) < -0.003) & (sp[:, 2] > 0.04) & (sp[:, 1] > m["brauen_y"] + 0.01)
        pruefe(ueber.mean() < 0.003, f"kein Pony: {100 * ueber.mean():.2f} % der Spitzen mehr als 3 mm vor dem Ansatz auf der Stirn")
        # auch kein Haar, das unterwegs (an der Schläfenecke) über die Linie auf die Stirn fällt: alle Punkte
        P = s.punkte[s.art != ART_VORLAEUFER]
        q, _, _ = s.haut(P.reshape(-1, 3))
        vor = ((f.ansatz(q) < -0.003) & (q[:, 1] > m["brauen_y"] + 0.005) & (q[:, 2] > 0.0)).reshape(len(P), -1)
        pruefe(vor.any(1).sum() <= 10, f"Stirn und Schläfenecke frei: {vor.any(1).sum()} Haare mehr als 3 mm vor dem Ansatz")

    # Volumen: Höhe der äußeren Haare je Region
    V = b["volumen"]
    for r, (lo, hi) in (("oberkopf", V["abstand_oberkopf"]), ("seiten", V["abstand_seiten"]),
                        ("nacken", V["abstand_nacken"]), ("stirn", V.get("abstand_stirn", V["abstand_seiten"]))):
        q = kz.get(f"hoehe_{r}_mm")
        if q is None:
            continue
        pruefe(1000 * lo * 0.6 <= q[1] <= 1000 * hi * 1.25,
               f"Höhe {r}: 95 % unter {q[1]} mm (Vorgabe {1000 * lo:.0f}–{1000 * hi:.0f} mm)")

    # Deckung der Kopfhaut (voll behaart)
    o, on, _, _ = k.abtasten(f.dreiecke(0.0), 1e4, np.random.default_rng(1))
    voll = f.dichte(o) > 0.99
    o, on = o[voll], on[voll]
    c = s.deckung(o, on)
    g = f.regionen(o)
    pruefe(np.median(c) > 0.95, f"Deckung gesamt: Median {np.median(c):.3f}, 10 % unter {np.percentile(c, 10):.3f} ({len(o)} Flecken)")
    for i, r in enumerate(f.REGIONEN):
        m = g[:, i] > 0.6
        if m.sum() < 10:
            continue
        # kurzes Haar deckt weniger (Deckung wächst mit Länge × Dichte × Breite): über dem Ohr und im Nacken
        # (1–2,2 cm) zeigt sich auch beim echten Haar etwas Kopfhaut, die Tönung der Kopfhaut (K5) deckt den Rest;
        # am Wirbel ist die Mitte offen
        grenze = {"wirbel": 0.75, "ueber_ohr": 0.85, "nacken": 0.9}.get(r, 0.93)
        pruefe(np.median(c[m]) > grenze, f"Deckung {r}: Median {np.median(c[m]):.3f} (mindestens {grenze})")

    # Büschel: die Haare eines Büschels laufen zur Spitze zusammen (Streuung quer zur Richtung des Büschels)
    norm = s.art == ART_NORMAL
    zahl = np.bincount(s.bueschel[norm], minlength=s.zahl_bueschel)
    streu = []
    for j in (0, -1):
        mitte = np.zeros((s.zahl_bueschel, 3))
        np.add.at(mitte, s.bueschel[norm], s.punkte[norm, j])
        mitte /= np.maximum(zahl, 1)[:, None]
        rich = np.zeros((s.zahl_bueschel, 3))
        np.add.at(rich, s.bueschel[norm], s.punkte[norm, -1] - s.punkte[norm, 0])
        rich /= np.maximum(np.linalg.norm(rich, axis=1, keepdims=True), 1e-9)
        a = s.punkte[norm, j] - mitte[s.bueschel[norm]]
        r = rich[s.bueschel[norm]]
        quer = np.linalg.norm(a - np.sum(a * r, axis=1, keepdims=True) * r, axis=1)
        streu.append(np.bincount(s.bueschel[norm], weights=quer, minlength=s.zahl_bueschel) / np.maximum(zahl, 1))
    stark = (s.zug > 0.5) & (zahl > 5)
    v = np.median(streu[1][stark] / np.maximum(streu[0][stark], 1e-6))
    # ohne Zug laufen kurze Haare auseinander (Spitze etwa doppelt so weit gestreut wie die Wurzel)
    pruefe(v < 1.25, f"Büschel laufen zusammen: Streuung quer an der Spitze / Wurzel {v:.2f} (ohne Zug etwa 2)")

    print(f"{len(fehler)} Fehler" if fehler else "alle Prüfungen bestanden")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
