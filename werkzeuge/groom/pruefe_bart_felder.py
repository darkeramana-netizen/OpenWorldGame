"""Prüfung der Bartfelder (B1). Aufruf: python3 werkzeuge/groom/pruefe_bart_felder.py MH_DATA SYSTEM_ASSETS [name]
(Vorgabe bart_voll). Beendet sich mit Fehlercode, wenn eine Prüfung scheitert.

Geprüft werden die Fehler, die bei der Entwicklung aufgetreten sind: Haar im Mundinnenraum (er gehört zur Gruppe body),
Lippenrand zu groß und zackig (aus den Zielen statt aus dem Lippenrot), Bart auf den Schultern (sie liegen im selben
Winkel um die Mitte), zackige Linien (Projektion über Strahlen), Hals über den Normalen bis an die Unterlippe. Dazu
Fläche, Dichte, Anschluss an die Kotelette des Kopfhaars und die Wuchsrichtungen.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bart_felder import BartFelder  # noqa: E402
from felder import Felder, lade_beschreibung  # noqa: E402
from kopf import Kopf  # noqa: E402

fehler = []


def pruefe(bedingung, text):
    print(("OK    " if bedingung else "FEHLER") + " " + text)
    if not bedingung:
        fehler.append(text)


def main():
    mh, sysa = Path(sys.argv[1]), Path(sys.argv[2])
    name = sys.argv[3] if len(sys.argv) > 3 else "bart_voll"
    b = lade_beschreibung(name)
    k = Kopf(mh, sysa)
    f = BartFelder(k, b)
    bm = f.merkmale
    z = np.random.default_rng(11)
    p, n, t, _ = k.abtasten(f.dreiecke(), 4e5, z)
    d = f.dichte(p)
    flaeche = float((d > 0.05).sum() / 40.0)
    pruefe(150 <= flaeche <= 320, f"Bartfläche {flaeche:.0f} cm² (Vollbart mit Hals 150–320)")
    voll = d > 0.5
    dichte = b["haar"]["dichte_je_cm2"] * d[voll].mean()
    pruefe(50 <= dichte <= 150, f"mittlere Dichte in der Bartfläche {dichte:.0f} je cm² (50–150)")

    # kein Haar im Mundinnenraum, nicht auf den Schultern
    lz = float(f._lippen[:, 2].max())
    innen = k.mund_innen(bm["mund_y"], lz)
    pruefe(not innen[f.dreiecke()].any(), "kein Dreieck des Mundinnenraums in der Bartfläche")
    c = k.V[k.tri].mean(1)
    schulter = c[(np.abs(c[:, 0]) > 0.12) & (c[:, 1] > 1.40) & (c[:, 1] < 1.52)]
    pruefe((f.ansatz(schulter) < 0).all(), "kein Bart auf den Schultern")

    # Lippen frei: Orte im Lippenrot (Rötung über der Schwelle) liegen außerhalb, 2 mm außerhalb des Rands voll
    g, x0, y0, zelle, schwelle = f._lippen_feld
    vorn = p[(np.abs(p[:, 0]) < 0.03) & (np.abs(p[:, 1] - bm["mund_y"]) < 0.02)]
    ix = np.clip(((vorn[:, 0] - x0) / zelle).astype(int), 0, g.shape[0] - 1)
    iy = np.clip(((vorn[:, 1] - y0) / zelle).astype(int), 0, g.shape[1] - 1)
    rot = g[ix, iy] > schwelle + 0.25 * (f.lippe_schwelle[1] - schwelle)
    # nur die sichtbare Fläche: bis 2 mm hinter der vordersten Stelle der Rasterzelle (das Feld der Rötung ist die
    # Ansicht von vorn; tief in der Falte des Mundwinkels liegt verdeckte Haut)
    z_vorn = np.full(g.shape, -np.inf)
    np.maximum.at(z_vorn, (ix, iy), vorn[:, 2])
    rot &= vorn[:, 2] > z_vorn[ix, iy] - 0.002
    auf_lippe = f.dichte(vorn[rot])
    pruefe(auf_lippe.max() < 0.05, f"keine Dichte auf dem sichtbaren Lippenrot (höchstens {auf_lippe.max():.2f})")
    dl, _ = f.lippe_baum.query(vorn[:, :2])
    nah = (dl > 0.002) & (dl < 0.003) & (f._abstand_lippe(vorn) > 0) & (np.abs(vorn[:, 0]) < 0.012)
    pruefe(f.ansatz(vorn[nah]).min() > 0.0015,
           f"Bart reicht an den Lippenrand (2–3 mm daneben Ansatz ≥ {1000 * f.ansatz(vorn[nah]).min():.1f} mm)")
    breite = 2000 * np.abs(f.lippe_fein[:, 0]).max()
    hoehe = 1000 * (f.lippe_fein[:, 1].max() - f.lippe_fein[:, 1].min())
    pruefe(42 <= breite <= 54 and 13 <= hoehe <= 20,
           f"Lippen mit Rand {breite:.0f} × {hoehe:.0f} mm (Lippenrot 40–50 × 13–20, Mundwinkel 1,5 mm mehr)")

    # glatte Linien: kein Sprung über 1 mm zwischen Nachbarpunkten, Krümmung ohne Zacken
    # Grenze des Knicks je Schritt (0,5 bzw. 0,3 mm): Bartlinie 25°, Lippenrand 35° (Amorbogen in der Mitte). Schritte
    # bis 1,5 mm: Nach der Projektion auf die gewölbte Haut werden die 0,5 mm der Glättung etwas länger.
    for nm, L, grenze in (("Bartlinie", f.linie_fein, 25), ("Lippenrand", f.lippe_fein, 35)):
        schritt = np.linalg.norm(np.diff(L, axis=0), axis=1)
        e = np.diff(L, axis=0)
        e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
        knick = np.degrees(np.arccos(np.clip((e[1:] * e[:-1]).sum(1), -1, 1)))
        pruefe(schritt.max() < 0.0015 and np.percentile(knick, 99) < grenze,
               f"{nm} glatt (Schritt bis {1000 * schritt.max():.2f} mm, Knick 99 % {np.percentile(knick, 99):.0f}° < {grenze}°)")

    # Anschluss an die Kotelette des Kopfhaars (kurz_natur): kein Spalt
    kopf = Felder(k, lade_beschreibung("kurz_natur"))
    m = k.merkmale
    seite = p[(p[:, 0] < -0.06) & (np.abs(p[:, 1] - (m["ohr_mitte"][1] - 0.003)) < 0.003) &
              (p[:, 2] > m["ohr_mitte"][2] + 0.03) & (p[:, 2] < m["ohr_mitte"][2] + 0.045)]
    zusammen = np.clip(kopf.dichte(seite) + f.dichte(seite), 0, 1)
    pruefe(len(seite) > 5 and zusammen.min() > 0.4,
           f"kein Spalt zwischen Kotelette und Bart (Dichte zusammen ≥ {zusammen.min():.2f})")

    # Regionen und Richtungen
    g = f.regionen(p)
    v = f.richtung(p, n)
    for i, nm in enumerate(f.REGIONEN):
        anteil = float((g[voll, i] > 0.5).sum() / 40.0)
        print(f"       Region {nm}: {anteil:.0f} cm²")
    unterlippe = vorn[(np.abs(vorn[:, 0]) < 0.01) & (vorn[:, 1] < bm["unterlippe_y"] + 0.003) &
                      (vorn[:, 1] > bm["unterlippe_y"] - 0.002)]
    pruefe((f.regionen(unterlippe)[:, 3] < 0.2).all(), "unter der Unterlippe kein Hals (Kinn)")
    sch = voll & (g[:, 0] > 0.8) & (np.abs(p[:, 0]) < 0.004)
    pruefe(sch.sum() > 5 and (v[sch, 1] < -0.7).all(), "Schnurrbart in der Mitte nach unten")
    sch = voll & (g[:, 0] > 0.8) & (np.abs(p[:, 0]) > 0.015)
    pruefe(sch.sum() > 5 and (v[sch, 0] * np.sign(p[sch, 0]) > 0.3).all(), "Schnurrbart außen zur Seite")
    w = voll & (g[:, 2] > 0.8)
    pruefe((v[w, 1] < -0.5).mean() > 0.95, f"Wangen nach unten ({100 * (v[w, 1] < -0.5).mean():.0f} %)")
    h = voll & (g[:, 3] > 0.8)
    zum_kinn = (v[h] * (np.array([0.0, bm["kinn_unten_y"], bm["kinn_z"]]) - p[h])).sum(1) > 0
    pruefe(zum_kinn.mean() > 0.95, f"Hals zum Kinn ({100 * zum_kinn.mean():.0f} %)")

    print(f"{len(fehler)} Fehler")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
