#!/usr/bin/env python3
"""Kleidung im Stand messen (Rückmeldung 16.12.2026: Wache „verbuggt“, nach Augenmaß nicht zu beurteilen).

Liest die Ausgabe von stand_ausgabe.gd (Körper und Kleidung in der Standhaltung) und misst je Kleidungsstück
  - Luft: Abstand zur nächsten darunterliegenden Lage (Körper oder Kleidung), Mittel und 90 %, getrennt nach Höhe;
  - Durchstiche: Ecken einer inneren Lage, die außen vor einer äußeren Lage liegen, wo diese sie bedecken sollte
    (Kittel durchs Kettenhemd, Waffenrock durch den Umhang).
Aufruf: python3 stand_messen.py <stand.json> [--grenzen]  (mit --grenzen Rückgabewert 1, wenn eine Grenze verletzt ist)
"""
import json, sys
import numpy as np
from scipy.spatial import cKDTree

# Lagen von innen nach außen (gleiche Stufe: nebeneinander, nicht übereinander)
STUFE = {"Koerper": 0, "Koerper_voll": 0, "Kittel": 1, "Beinlinge": 1, "Schuhe": 2, "Kettenhemd": 2, "Kettenhemd_rock": 2,
         "Wappenrock": 3, "Wappenrock_hinten": 3, "Guertel": 4, "Umhang": 5}
EINLAGIG = {"Wappenrock", "Wappenrock_hinten", "Umhang"}
# Lagen nur am Rumpf: Arme hängen außen daran (Ärmel und Hände außen am Gürtel sind kein Durchstich)
NUR_RUMPF = {"Guertel", "Wappenrock", "Wappenrock_hinten", "Kettenhemd_rock"}
BAND = {"Guertel"}   # schmale Bänder um den Leib: als äußere Lage zählen nur ihre Seitenflächen
ARM_X = 0.25   # in der Bindlage (A-Haltung) liegen Arme seitlich weiter außen, die Hüfte reicht bis 0,22 m


def lies(pfad):
    d = json.loads(open(pfad).read())
    f = {}
    for n, x in d["flaechen"].items():
        f[n] = {"p": np.array(x["stand"], float).reshape(-1, 3), "b": np.array(x["bind"], float).reshape(-1, 3),
                "d": np.array(x["dreiecke"], int).reshape(-1, 3)}
    return f, d["knochen"]


def proben(p, d, abstand=0.006):
    """Punkte auf den Dreiecken (etwa alle abstand Meter) mit Flächennormalen."""
    a, b, c = p[d[:, 0]], p[d[:, 1]], p[d[:, 2]]
    n = np.cross(b - a, c - a)
    fl = np.linalg.norm(n, axis=1) * 0.5
    n = -n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)     # Godot: Vorderseite im Uhrzeigersinn
    anz = np.clip((fl / (abstand * abstand)).astype(int), 1, 200)
    idx = np.repeat(np.arange(len(d)), anz)
    rng = np.random.default_rng(1)
    u, v = rng.random(len(idx)), rng.random(len(idx))
    aus = u + v > 1
    u[aus], v[aus] = 1 - u[aus], 1 - v[aus]
    q = a[idx] + (b[idx] - a[idx]) * u[:, None] + (c[idx] - a[idx]) * v[:, None]
    return q, n[idx], idx


def nach_aussen(q, n, haut_baum, haut_n):
    """Normalen einer Lage nach außen richten: wie die Hautnormale des nächsten Körperpunkts (Stoff ist zweiseitig,
    die Wicklung zählt nicht; von der Rumpfachse aus gerichtet lagen sie an Armen und Beinen falsch)."""
    _, j = haut_baum.query(q)
    s = np.sign(np.einsum("ij,ij->i", n, haut_n[j]))
    s[s == 0] = 1
    return n * s[:, None]


def messen(f):
    koerper = f["Koerper_voll"]["p"]
    rumpf = koerper[(koerper[:, 1] > 0.9) & (koerper[:, 1] < 1.45)]
    achse = np.array([np.median(rumpf[:, 0]), np.median(rumpf[:, 2])])
    haut_q, haut_n, _ = proben(f["Koerper_voll"]["p"], f["Koerper_voll"]["d"])
    haut_baum = cKDTree(haut_q)
    lagen = {}
    for n, x in f.items():
        if n not in STUFE:
            continue
        q, nn, idx = proben(x["p"], x["d"])
        # einlagige Bahnen sind zweiseitig und verschieden gewickelt (die hintere umgekehrt): Normalen nach außen,
        # sonst zählte die hintere Bahn innen am Gürtel als Durchstich. Teile mit Dicke (Kittel, Kettenhemd, Gürtel)
        # behalten die Wicklung: ihre Innenfläche zeigt nach innen und zählt so nicht (dahinter ist nichts zu sehen).
        if n in EINLAGIG:
            nn = nach_aussen(q, nn, haut_baum, haut_n)
        arm = np.abs(x["b"][x["d"][idx]].mean(axis=1)[:, 0]) > ARM_X
        if n in BAND:
            # nur die Seitenflächen: Ober- und Unterkante eines Bands sind 4 mm schmal; Stoff, der über ihnen liegt
            # (Falten des gerafften Rocks auf dem Gürtel), stand „vor“ ihnen und zählte als Durchstich (Wache 16.12.2026)
            seite = np.abs(nn[:, 1]) < 0.7
            q, nn, idx, arm = q[seite], nn[seite], idx[seite], arm[seite]
        lagen[n] = (q, nn, cKDTree(q), arm)
    ergebnis = {}
    for n, x in f.items():
        if n not in STUFE or STUFE[n] == 0:
            continue
        p = x["p"]
        unter = [m for m in lagen if STUFE[m] < STUFE[n] and m != "Koerper"]   # Luft zum ganzen Körper
        # Luft zur nächsten darunterliegenden Lage (kleinster Abstand über alle inneren Lagen)
        luft = np.full(len(p), 9.0)
        for m in unter:
            dd, _ = lagen[m][2].query(p)
            luft = np.minimum(luft, dd)
        ergebnis[n] = {"luft": luft, "y": p[:, 1]}
    # Durchstiche: innere Probe liegt vor (außerhalb) der äußeren Lage, die direkt darüber liegt
    stiche = {}
    for aussen in lagen:
        for innen in lagen:
            # sichtbar ist nur der ausgeschnittene Körper
            if STUFE[innen] >= STUFE[aussen] or innen == "Koerper_voll":
                continue
            qa, na, ta = lagen[aussen][:3]
            qi, ni = lagen[innen][0], lagen[innen][1]
            dd, j = ta.query(qi)
            # nur dort, wo die äußere Lage die innere bedeckt und gleich ausgerichtet ist (nicht an Säumen und Kanten)
            nah = (dd < 0.03) & (np.einsum("ij,ij->i", ni, na[j]) > 0.7)
            if aussen in NUR_RUMPF:
                nah &= ~lagen[innen][3]
            s = np.einsum("ij,ij->i", qi - qa[j], na[j])
            durch = nah & (s > 0.002)
            if nah.sum() > 0:
                stiche[(innen, aussen)] = (int(durch.sum()), int(nah.sum()), qi[durch])
    return ergebnis, stiche


def bericht(ergebnis, stiche):
    zeilen = []
    for n, e in ergebnis.items():
        y, l = e["y"], e["luft"]
        teile = []
        for name, (lo, hi) in (("Schulter", (1.30, 1.50)), ("Rücken/Brust", (1.05, 1.30)), ("Hüfte", (0.85, 1.05)),
                               ("Schenkel", (0.45, 0.85)), ("unten", (-1, 0.45))):
            m = (y >= lo) & (y < hi)
            if m.sum() > 5:
                teile.append(f"{name} {np.median(l[m]) * 100:.1f}/{np.percentile(l[m], 90) * 100:.1f}")
        zeilen.append(f"  {n:18s} Luft cm (Mittel/90%): " + ", ".join(teile))
    zeilen.append("  Durchstiche (innen vor außen, Anteil der bedeckten Proben):")
    for (i, a), (d, g, _) in sorted(stiche.items(), key=lambda t: -t[1][0] / max(t[1][1], 1)):
        if d:
            zeilen.append(f"    {i:18s} durch {a:18s} {d:6d} / {g:6d} = {100 * d / g:5.2f} %")
    return "\n".join(zeilen)


# Grenzen (--grenzen): Durchstiche zwischen Kleidungsstücken (nicht Haut, Beinlinge und Schuhe: die liegen dicht und
# werden anders geprüft), nur wo genug Proben bedeckt sind; Luft des Waffenrocks über Brust und Bauch (der Ballon der
# Frau stand im Mittel 5,5 cm ab, angelegt 3,6 cm)
GRENZE_STICH = 0.05
GRENZE_STICH_PROBEN = 50
GRENZE_LUFT = {("Wappenrock", "Rücken/Brust"): 0.05}


def grenzen(ergebnis, stiche):
    """Liste der verletzten Grenzen (Text je Verletzung)."""
    aus = []
    for (i, a), (d, g, _) in stiche.items():
        if i in ("Koerper", "Beinlinge", "Schuhe") or a in ("Beinlinge", "Schuhe") or g < GRENZE_STICH_PROBEN:
            continue
        if d / g > GRENZE_STICH:
            aus.append(f"{i} durch {a}: {100 * d / g:.1f} % (Grenze {100 * GRENZE_STICH:.0f} %)")
    bereiche = {"Rücken/Brust": (1.05, 1.30)}
    for (n, b), grenze in GRENZE_LUFT.items():
        if n in ergebnis:
            y, l = ergebnis[n]["y"], ergebnis[n]["luft"]
            m = (y >= bereiche[b][0]) & (y < bereiche[b][1])
            if m.sum() > 5 and np.median(l[m]) > grenze:
                aus.append(f"{n} {b}: Luft im Mittel {np.median(l[m]) * 100:.1f} cm (Grenze {grenze * 100:.0f} cm)")
    return aus


if __name__ == "__main__":
    f, _ = lies(sys.argv[1])
    e, s = messen(f)
    print(bericht(e, s))
    if "--grenzen" in sys.argv:
        verletzt = grenzen(e, s)
        for v in verletzt:
            print("GRENZE VERLETZT:", v)
        sys.exit(1 if verletzt else 0)
