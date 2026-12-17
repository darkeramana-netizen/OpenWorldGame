"""Kleidung aus Schnittmustern, in Blender gefallen (werkzeuge/stoff_blender.py).

Statt eine Bahn in ihre Lage zu rechnen und zu glätten (sah aus wie eine Abdeckplane, Rückmeldung 16.12.2026),
wird hier der Stoff wie beim Schneider zugeschnitten und fällt dann mit Blenders Stoffsimulation auf den Körper in der
Standhaltung:

* Wappenrock: eine Stoffbahn vorn und eine hinten, an den Schultern zusammengenäht (die Ecken dort sind dieselben),
  mit Halsausschnitt, seitlich offen; am Gürtel gerafft und dort festgehalten. Die Ruheform ist das flache
  Schnittmuster: Über und unter dem Gürtel wirft der Stoff seine Falten selbst.
* Umhang: ein Halbkreis, der Kragen gerafft an einen Ring um den Hals (hinten und an den Seiten), über die Schultern
  geworfen; er beginnt hinter den Armen und fällt von dort.

Gitter: Zeilen von oben nach unten, Spalten von links (-x) nach rechts (+x); so passen sie zu den Bahnen in
mensch_bauen.py (Gewichte, Kettenknochen, Dreiecke). Blender (GPL) ist nur Werkzeug; die Ergebnisse gehören dem Spiel.
"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HIER = Path(__file__).resolve().parent

# Stoffwerte für Blender: Masse je Ecke, Zug, Druck, Scherung, Biegung, Dämpfung, Reibung, Dicke, Güte, Luftdämpfung.
# Schwere Wolle (Wappenrock, Umhang): in Blenders Maß zwischen Baumwolle und Jeans. Biegung: mit 0,1/0,3 warf der
# Umhang viele dünne Grate wie Folie; mit 1/6 breite, ruhige Falten (Vergleich 16.12.2026). Viel Luftdämpfung: Es geht um die Ruhelage,
# ohne sie schwang der Umhang nach 200 Bildern noch schräg nach hinten aus. Die Luftdämpfung ist in Blender 4.0
# gedeckelt; deshalb zusätzlich Etappen zu 12 Bildern, nach denen die Geschwindigkeit null wird (sonst pendelte der
# Umhang zur Seite und wickelte sich um sich selbst).
WOLLE_WAPPENROCK = [0.5, 30.0, 30.0, 10.0, 1.0, 5.0, 5.0, 0.004, 8, 5.0, 12]
WOLLE_UMHANG = [0.5, 200.0, 200.0, 30.0, 6.0, 5.0, 5.0, 0.005, 12, 8.0, 12, 0.0015]


def blender_pfad():
    pfad = os.environ.get("BLENDER") or shutil.which("blender")
    if not pfad:
        raise RuntimeError("Blender fehlt (frei, GPL): apt-get install blender python3-numpy, oder BLENDER=<Pfad>")
    return pfad


def blender_fallen(auftrag, bilder):
    """Auftrag (Schlüssel wie in stoff_blender.py) in Blender fallen lassen; gibt {stoff_<n>_p: Ecken} zurück.
    STOFF_CACHE=<Ordner> (Fehlersuche): Ergebnisse nach dem Inhalt des Auftrags und der beiden Skripte aufheben und bei
    gleichem Auftrag wiederverwenden (eine Wache fällt sonst je Bau rund eine Viertelstunde)."""
    if os.environ.get("STOFF_AUFTRAG"):              # Fehlersuche: Auftrag aufheben
        np.savez(os.environ["STOFF_AUFTRAG"], bilder=np.array(int(bilder)), **auftrag)
    cache = None
    if os.environ.get("STOFF_CACHE"):
        import hashlib
        h = hashlib.sha256(str(int(bilder)).encode())
        for k in sorted(auftrag):
            h.update(k.encode()); h.update(np.ascontiguousarray(auftrag[k]).tobytes())
        for skript in ("stoff_blender.py",):
            h.update((HIER / skript).read_bytes())
        cache = Path(os.environ["STOFF_CACHE"]) / (h.hexdigest()[:24] + ".npz")
        if cache.exists():
            return dict(np.load(cache))
    with tempfile.TemporaryDirectory() as tmp:
        ein, aus = Path(tmp) / "auftrag.npz", Path(tmp) / "ergebnis.npz"
        np.savez(ein, bilder=np.array(int(bilder)), **auftrag)
        lauf = subprocess.run([blender_pfad(), "-b", "--factory-startup", "--python", str(HIER / "stoff_blender.py"),
                               "--", str(ein), str(aus)], capture_output=True, text=True)
        if lauf.returncode != 0 or not aus.exists():
            raise RuntimeError("Blender-Stoff fehlgeschlagen:\n" + lauf.stdout[-3000:] + lauf.stderr[-3000:])
        erg = dict(np.load(aus))
    for k, v in erg.items():
        if not np.isfinite(v).all():
            raise RuntimeError(f"Blender-Stoff: {k} enthält ungültige Werte (Simulation explodiert)")
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        np.savez(cache, **erg)
    return erg


def kollider(auftrag, nr, punkte, dreiecke, abstand):
    """Starrer Körper für Blender (Dreiecke im Uhrzeigersinn wie in Godot; stoff_blender dreht sie um)."""
    auftrag[f"kollider_{nr}_p"] = np.asarray(punkte, float)
    auftrag[f"kollider_{nr}_t"] = np.asarray(dreiecke, int)
    auftrag[f"kollider_{nr}_abstand"] = np.array(float(abstand))


class Rumpf:
    """Maße des Rumpfs in der Standhaltung: Achse, Gürtel, Schultern, Hülle je Richtung und Höhe."""

    def __init__(self, rumpf, alle, arme, guertel_y, schulter_y, achse):
        self.rumpf, self.alle, self.arme = rumpf, alle, arme
        self.hx, self.hz = achse
        self.guertel_y, self.schulter_y = guertel_y, schulter_y
        self.w_a = np.arctan2(alle[:, 0] - self.hx, alle[:, 2] - self.hz)
        self.r_a = np.hypot(alle[:, 0] - self.hx, alle[:, 2] - self.hz)
        self.baum_xy = cKDTree(rumpf[:, [0, 1]])

    def huelle(self, phi, y, dy=0.03, dphi=0.1):
        """größter Abstand von der Achse in Richtung phi (0 vorn = +z) auf Höhe y"""
        sel = (np.abs(np.angle(np.exp(1j * (self.w_a - phi)))) < dphi) & (np.abs(self.alle[:, 1] - y) < dy)
        return float(self.r_a[sel].max()) if sel.any() else 0.0

    def profil(self, x, y, seite, luft=0.02):
        """vorderste (seite 1) bzw. hinterste (-1) Stelle des Rumpfs bei (x, y), mit Luft"""
        idx = self.baum_xy.query_ball_point([x, y], 0.03)
        if not idx:
            return None
        z = self.rumpf[idx, 2]
        return float(z.max() + luft) if seite > 0 else float(z.min() - luft)

    def arm_hinten(self, y):
        sel = np.abs(self.arme[:, 1] - y) < 0.05
        return float(self.arme[sel, 2].min() - 0.03) if sel.any() else self.hz - 0.05


def wappenrock(rumpf, guertel, breite=0.36, saum_y=0.45, masche=0.02, halsloch=(0.11, 0.11, 0.07), raffung=1.0,
               band=1):
    """Wappenrock aus zwei Bahnen (vorn, hinten), an den Schultern vernäht.

    rumpf: Rumpf; guertel: Punkte des Gürtels im Stand (Höhe und Innenmaß je Richtung, er ist mit dem Becken geneigt).
    halsloch: halbe Breite, Tiefe vorn, Tiefe hinten. raffung: Stoffbreite je Länge des Gürtelbogens, auf den die
    Gürtelreihe jeder Bahn gelegt wird (1 = glatt, größer = gerafft). Als fester Winkel um die Taille schob er die Bahn
    bei schmaler Taille (Frau) auf zwei Drittel zusammen; der Stoff knüllte zwischen den Brüsten. band: Reihen über
    und unter der Gürtelreihe, die der Gürtel mitklemmt.
    Gibt (stoff, zerlegen, gz) zurück: stoff = Schlüssel für den Auftrag ohne Nummer (p, ruhe, f, fest),
    zerlegen(ecken) -> (vorn, hinten) als Gitter [Zeilen, Spalten, 3], gz = Gürtelzeile.
    """
    hx, hz = rumpf.hx, rumpf.hz
    spalten = int(round(breite / masche)) + 1
    xs = np.linspace(-breite / 2, breite / 2, spalten)
    oben_y = rumpf.schulter_y + 0.015
    # Kasten um den Rumpf über dem Gürtel: vorn und hinten lotrecht vor der weitesten Stelle (Brust, Schulterblätter)
    hoehen = np.arange(rumpf.guertel_y, oben_y, 0.03)
    zf = max(rumpf.profil(hx + x, y, 1) or -9 for x in xs for y in hoehen)
    zb = min(rumpf.profil(hx + x, y, -1) or 9 for x in xs for y in hoehen)
    z_first = 0.5 * (zf + zb)                      # Schulternaht auf dem First
    # Länge der Bahn vom First bis zum Saum, bis zum Gürtel
    platte = {1: zf - z_first, -1: z_first - zb}
    L = {s: platte[s] + (oben_y - saum_y) for s in (1, -1)}
    s_g = {s: platte[s] + (oben_y - rumpf.guertel_y) for s in (1, -1)}
    zeilen_o = max(4, int(round(max(s_g.values()) / masche)))
    zeilen_u = max(4, int(round((rumpf.guertel_y - saum_y) / masche)))
    zeilen = zeilen_o + zeilen_u + 1
    gz = zeilen_o

    def tiefe(x, seite):
        a, t = halsloch[0], (halsloch[1] if seite > 0 else halsloch[2])
        return t * np.sqrt(max(0.0, 1 - (x / a) ** 2)) if abs(x) < a else 0.0

    def lage(x, s, seite):
        """Anfangslage im Stand: über den First, lotrecht vor der Brust, unten dem Schoß folgend."""
        if s <= platte[seite]:
            return np.array([hx + x, oben_y, z_first + seite * s])
        y = oben_y - (s - platte[seite])
        z_oben = zf if seite > 0 else zb
        zz = [v for v in (rumpf.profil(hx + x, yy, seite) for yy in
                          np.arange(min(y, rumpf.guertel_y - 0.06), rumpf.guertel_y - 0.05, 0.03)) if v is not None]
        z_unten = (max(zz) if seite > 0 else min(zz)) if zz else z_oben
        a = np.clip((y - (rumpf.guertel_y - 0.20)) / 0.25, 0, 1)
        a = a * a * (3 - 2 * a)
        return np.array([hx + x, y, a * z_oben + (1 - a) * z_unten])

    gw = np.arctan2(guertel[:, 0] - hx, guertel[:, 2] - hz)
    gr = np.hypot(guertel[:, 0] - hx, guertel[:, 2] - hz)

    def guertel_punkt(phi):
        sel = np.abs(np.angle(np.exp(1j * (gw - phi)))) < 0.12
        r = np.percentile(gr[sel], 30) - 0.004
        return np.array([hx + r * np.sin(phi), float(np.mean(guertel[sel, 1])), hz + r * np.cos(phi)])

    def bogen_winkel(mitte):
        """Winkel um die Achse je Bogenlänge entlang des Gürtels, von der Mitte der Bahn aus (beide Richtungen)."""
        phis = mitte + np.linspace(-np.pi / 2, np.pi / 2, 181)
        q = np.array([guertel_punkt(f) for f in phis])
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(q[:, [0, 2]], axis=0), axis=1))])
        return lambda laenge: float(np.interp(s[90] + laenge, s, phis))

    gitter, ruhe = {}, {}
    for seite in (1, -1):
        G = np.zeros((zeilen, spalten, 3)); R = np.zeros_like(G)
        winkel = bogen_winkel(0.0 if seite > 0 else np.pi)
        for c, x in enumerate(xs):
            s_oben = tiefe(x, seite)
            s_werte = np.concatenate([np.linspace(s_oben, s_g[seite], zeilen_o + 1),
                                      np.linspace(s_g[seite], L[seite], zeilen_u + 1)[1:]])
            for r, s in enumerate(s_werte):
                G[r, c] = lage(x, s, seite)
                R[r, c] = [x, -seite * s, 0.0]         # flach: vorn nach -y, hinten nach +y aufgeklappt
            # Gürtelreihe gerafft unter den Gürtel, Nachbarreihen weich mitgezogen (sonst Sprünge in der Anfangslage)
            u = c / (spalten - 1) - 0.5
            ziel = guertel_punkt(winkel(seite * u * breite / raffung))
            delta = ziel - G[gz, c]
            dy = np.abs(G[:, c, 1] - G[gz, c, 1])
            # unter dem Gürtel länger auslaufend: Nach 10 cm knickte die Seitenkante von der Gürtelrundung in die
            # gerade Bahn und stand unter dem Gürtel als Zipfel ab (Rückmeldung 17.12.2026)
            weite_g = np.where(np.arange(zeilen) > gz, 0.20, 0.10)
            g = 0.5 + 0.5 * np.cos(np.pi * np.minimum(1.0, dy / weite_g))
            G[:, c] += g[:, None] * delta[None, :]
            # Der Gürtel klemmt ein Band, nicht eine Linie: die Reihen darüber und darunter liegen ebenfalls unter ihm
            for k in range(1, band + 1):
                for r in (gz - k, gz + k):
                    G[r, c] = ziel + np.array([0.0, (gz - r) * masche, 0.0])
        gitter[seite], ruhe[seite] = G, R

    # ein Netz: vorn alle Ecken, hinten alle außer der Schulternaht (dort dieselben Ecken wie vorn)
    nv = zeilen * spalten
    naht = np.array([abs(x) >= halsloch[0] for x in xs])
    nummer_h = np.full((zeilen, spalten), -1)
    weiter = nv
    for r in range(zeilen):
        for c in range(spalten):
            if r == 0 and naht[c]:
                nummer_h[r, c] = c                       # vordere Ecke r=0, c
            else:
                nummer_h[r, c] = weiter
                weiter += 1
    nummer_v = np.arange(nv).reshape(zeilen, spalten)
    P = np.zeros((weiter, 3)); RU = np.zeros((weiter, 3))
    P[:nv] = gitter[1].reshape(-1, 3); RU[:nv] = ruhe[1].reshape(-1, 3)
    eigen = nummer_h >= nv
    P[nummer_h[eigen]] = gitter[-1][eigen]; RU[nummer_h[eigen]] = ruhe[-1][eigen]
    # an der Naht beide Lagen gemittelt (vorn und hinten liegen dort ohnehin gleich auf dem First)
    P[np.flatnonzero(naht)] = 0.5 * (gitter[1][0, naht] + gitter[-1][0, naht])
    # hinten gegenläufig umlaufen: aufgeklappt liegt die hintere Bahn gespiegelt (Zeilen laufen nach +y), sonst
    # zeigen die Flächen an der Schulternaht gegeneinander, die Biegefedern kämpfen, und die vordere Bahn knüllte hoch
    flaechen = []
    for num, gegen in ((nummer_v, False), (nummer_h, True)):
        for r in range(zeilen - 1):
            for c in range(spalten - 1):
                q = [num[r, c], num[r, c + 1], num[r + 1, c + 1], num[r + 1, c]]
                flaechen.append(q[::-1] if gegen else q)
    fest = np.zeros(weiter)
    for r in range(gz - band, gz + band + 1):
        fest[nummer_v[r]] = 1.0
        fest[nummer_h[r]] = 1.0

    def zerlegen(ecken):
        return ecken[nummer_v], ecken[nummer_h]

    return {"p": P, "ruhe": RU, "f": np.array(flaechen), "fest": fest}, zerlegen, gz


def umhang(rumpf, saum_y, raffung=1.0, spalten=97, zeilen=48, phimax=np.radians(115), oeffnung=np.pi, fibel=(4, 7),
           zugabe=1.1, senkung=0.0):
    """Halbkreis-Umhang: Kragen leicht gerafft (Kragenkante = raffung × Ring) an einen Ring um den Hals, der phimax zu beiden
    Seiten der Rückenmitte reicht; Länge von der Schulter bis saum_y. Die Anfangslage ist der auf einen Kegel gerollte
    Halbkreis, unterhalb der Schultern hinter die Arme gelegt.

    senkung: so weit liegt der Ring vorn tiefer als im Nacken (Halsgrube und Schlüsselbeine liegen 5–7 cm unter dem
    siebten Halswirbel). Ein Kragen, der weit nach vorn reicht (Tasselmantel), stand auf Schulterhöhe sonst neben dem
    Hals hoch wie eine Flosse (Wache, 17.12.2026).

    Gibt (stoff, zerlegen) zurück; zerlegen(ecken) -> Gitter [Zeilen, Spalten, 3] (Zeile 0 = Kragen; Spalten von der
    linken Kante (-x) zur rechten)."""
    hx, hz = rumpf.hx, rumpf.hz
    ring_y = rumpf.schulter_y + 0.025
    # Länge nach dem Weg über den Rücken: vom Ring in der Rückenmitte über Schulterblätter und Gesäß, unter der
    # hintersten Stelle lotrecht bis zum Saum. Mit der bloßen Höhe (ring_y - saum_y) endete der Umhang an der Hüfte,
    # sobald er nicht mehr um 10–15 % gedehnt hing (Wache 17.12.2026).
    ys = np.arange(ring_y, saum_y, -0.01)
    zs = [rumpf.profil(hx, y, -1) for y in ys]
    zs = np.array([z if z is not None else np.nan for z in zs])
    zs = np.fmin.accumulate(np.nan_to_num(zs, nan=np.inf))
    zs[~np.isfinite(zs)] = hz
    # Zugabe für den Faltenwurf: frei hängend legt sich der Umhang über Rücken und Gesäß in Falten und endete ohne sie
    # rund 10 cm über dem Saum (gemessen an der Wache)
    laenge = float(np.sum(np.hypot(np.diff(ys), np.diff(zs)))) * zugabe
    # Kragen nach dem Ring bemessen: Mit fester Kragenlänge (π·0,20 m) wurde die Kante 1,6-fach auf den rund 40 cm
    # langen Ring gerafft und stand als stachlige Krause über den Schultern (Wache, 17.12.2026)
    # Der Ring als glatte Kurve: die Hülle ist stufig (größter Abstand je Winkelfenster), die Ringkanten lagen zwischen
    # 0,5 und 32 mm bei 4 mm im Schnitt, und der Stoff darunter riss zu Zacken auf (Schulterkante, Wache 17.12.2026).
    # Geglättet wird zur oberen Hülle hin (der Ring darf nicht in den Hals), die Spalten liegen in gleichen Abständen.
    ring_phi = np.pi - phimax + np.linspace(0, 1, 361) * 2 * phimax

    def ring_hoehe(f):
        return ring_y - senkung * np.clip(np.cos(f), 0.0, 1.0) ** 1.5

    ring_r = np.array([rumpf.huelle(f, ring_hoehe(f), 0.02, 0.15) for f in ring_phi]) + 0.012
    glatt = ring_r.copy()
    fenster = np.ones(21) / 21
    for _ in range(4):
        glatt = np.convolve(np.pad(np.maximum(glatt, ring_r), 10, mode="edge"), fenster, mode="valid")
    ring = np.column_stack([glatt * np.sin(ring_phi), glatt * np.cos(ring_phi)])
    bogen = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    spalte_phi = np.interp(np.linspace(0, bogen[-1], spalten), bogen, ring_phi)
    spalte_r = np.interp(spalte_phi, ring_phi, glatt)
    kragen = raffung * bogen[-1] / oeffnung
    rho = kragen + np.linspace(0, laenge, zeilen)
    th = np.linspace(0, oeffnung, spalten)
    W = 2 * phimax
    k = oeffnung / W
    U = np.zeros((zeilen, spalten, 3)); RU = np.zeros_like(U); fest = np.zeros((zeilen, spalten))
    for j, t in enumerate(th):
        phi, r_ring = spalte_phi[j], spalte_r[j]     # Richtung um die Achse: 0 vorn (+z), π hinten
        for i, rh in enumerate(rho):
            RU[i, j] = [rh * np.cos(t), rh * np.sin(t), 0.0]
            rr = k * rh
            yy = ring_hoehe(phi) - (rh - kragen) * np.sqrt(1 - k * k)
            rr = max(rr, rumpf.huelle(phi, yy, 0.03, 0.12) + 0.04)
            if i == 0:
                rr = r_ring; fest[i, j] = 1.0
            elif i < 4:
                a = i / 4
                rr = (1 - a) * r_ring + a * rr
            q = np.array([hx + rr * np.sin(phi), yy, hz + rr * np.cos(phi)])
            g = np.clip((rumpf.schulter_y - 0.03 - yy) / 0.25, 0, 1) * np.clip((abs(q[0] - hx) - 0.08) / 0.06, 0, 1)
            if g > 0 and i > 0:
                q[2] = min(q[2], (1 - g) * q[2] + g * rumpf.arm_hinten(yy))
                ph = np.arctan2(q[0] - hx, q[2] - hz); rq = np.hypot(q[0] - hx, q[2] - hz)
                rq = max(rq, rumpf.huelle(ph, yy, 0.03, 0.12) + 0.03)
                q = np.array([hx + rq * np.sin(ph), yy, hz + rq * np.cos(ph)])
            U[i, j] = q
    # Schnitt an die Schultern angepasst: Ein Kreisringausschnitt wird nach unten nur linear weiter, über die Schultern
    # braucht der Stoff aber viel mehr Weite; die Reihen dort hingen auf das 1,3- bis 2,2-fache gedehnt und rissen an
    # der Schulterkante zu Zacken auf (Wache 17.12.2026). Jede Reihe bekommt im flachen Schnitt mindestens die Weite
    # ihres Wegs um Schultern und Rücken (Anfangslage); der Schnitt bleibt eben, die Seitenkanten werden geschwungen.
    weg = np.linalg.norm(np.diff(U, axis=1), axis=2).sum(axis=1)
    winkel = np.maximum(oeffnung, weg / rho)
    # Die Spalten folgen dabei der Bogenlänge der Anfangslage: über der Schulterwölbung liegen die Maschen der
    # Anfangslage nicht gleich weit auseinander, ein gleichmäßig geteilter Schnitt wäre dort örtlich gedehnt.
    tt = np.zeros((len(rho), spalten))
    for i in range(len(rho)):
        d = np.linalg.norm(np.diff(U[i], axis=0), axis=1)
        d = np.maximum(d, 0.3 * d.mean())                  # zusammengeschobene Maschen nicht zu Nullstücken machen
        anteil = np.concatenate([[0.0], np.cumsum(d)]) / d.sum()
        # nur wo der Schnitt über den Kegel hinaus weiter werden muss (Schultern); darunter gleichmäßig teilen, sonst
        # erbte der Saum die Lücken der Anfangslage zwischen den Beinen (Frau: eine Masche 13 cm breit)
        w = np.clip((weg[i] / rho[i] / oeffnung - 1.0) / 0.2, 0.0, 1.0)
        anteil = w * anteil + (1.0 - w) * np.linspace(0.0, 1.0, spalten)
        tt[i] = (oeffnung - winkel[i]) / 2 + anteil * winkel[i]
    # Von Reihe zu Reihe ändern sich Weite und Teilung sprunghaft (Wache: 193° auf 278° in einer Reihe); die Spalten
    # liefen dann bis 15 cm schräg und die Maschen würden zu langen Splittern. Darum die Winkel über die Reihen
    # glätten, die Kragenreihe bleibt wie sie ist.
    for _ in range(6):
        tt[1:-1] = 0.25 * tt[:-2] + 0.5 * tt[1:-1] + 0.25 * tt[2:]
    for i, rh in enumerate(rho):
        RU[i] = np.column_stack([rh * np.cos(tt[i]), rh * np.sin(tt[i]), np.zeros(spalten)])
    U = entspannen(U, RU, rumpf.alle, zeilen_max=1.0)
    # Fibeln: die vorderen Kanten auf beiden Schultern festhalten. Nur am Kragen gehalten rutscht der Umhang über die
    # Schulter, die in der Standhaltung ein wenig weiter vorsteht (Probe 16.12.2026: immer zur selben Seite, gespiegelt
    # zur anderen).
    baum = cKDTree(rumpf.alle)

    def auflegen(i, j, w):
        """Ecke (i, j) mit dem Anteil w auf 8 mm über den Körper legen."""
        d, n = baum.query(U[i, j])
        if d > 0.008:
            U[i, j] += w * (rumpf.alle[n] + (U[i, j] - rumpf.alle[n]) / d * 0.008 - U[i, j])

    if fibel:
        fs, fz = fibel
        fest[:fz, :fs] = 1.0
        fest[:fz, -fs:] = 1.0
        # Die gehaltenen Ecken auf die Schulter legen: aus entspannen lagen sie 2–3,5 cm über dem Körper, der Stoff
        # daneben fiel auf ihn, und die Ecken standen hoch (Rückmeldung 16.12.2026). Zum Rand hin weich auslaufen.
        for i in range(1, fz + 3):
            for k in range(fs + 3):
                w = min(1.0, (fz + 3 - i) / 3) * min(1.0, (fs + 3 - k) / 3)
                for j in (k, spalten - 1 - k):
                    auflegen(i, j, w)
    # Spalten für das Spiel von -x nach +x
    umkehren = U[0, 0, 0] > U[0, -1, 0]
    idx = np.arange(zeilen * spalten).reshape(zeilen, spalten)
    f = [[idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]] for i in range(zeilen - 1)
         for j in range(spalten - 1)]

    def zerlegen(ecken):
        g = ecken.reshape(zeilen, spalten, 3)
        return g[:, ::-1] if umkehren else g

    return {"p": U.reshape(-1, 3), "ruhe": RU.reshape(-1, 3), "f": np.array(f), "fest": fest.ravel()}, zerlegen


def entspannen(U, RU, koerper, zeilen_max=1.1, spalten_max=1.3, luft=0.02, runden=40):
    """Anfangslage eines Gitters (Zeile 0 fest) so verschieben, dass keine Kante weit über ihre Ruhelänge gedehnt ist:
    Zeilen von oben nach unten auf höchstens zeilen_max der Ruhelänge an die Zeile darüber ziehen, Nachbarn in der
    Zeile auf spalten_max zueinander ziehen, dann aus dem Körper schieben (luft zum nächsten Körperpunkt). Blender
    holt starke Dehnung nicht mehr heraus: Wo der Umhang vorn an der Schulter hinter die Arme sprang (bis 8-fach),
    blieben Kanten bis 14 cm statt 2,7 cm (Test test_persona, 16.12.2026)."""
    from scipy.spatial import cKDTree
    U = U.copy()
    lz = np.linalg.norm(np.diff(RU, axis=0), axis=2)
    ls = np.linalg.norm(np.diff(RU, axis=1), axis=2)
    baum = cKDTree(koerper)
    for _ in range(runden):
        for i in range(1, len(U)):
            d = U[i] - U[i - 1]
            L = np.linalg.norm(d, axis=1)
            zu = L > zeilen_max * lz[i - 1]
            U[i, zu] = U[i - 1, zu] + d[zu] / L[zu, None] * (zeilen_max * lz[i - 1, zu])[:, None]
        d = U[1:, 1:] - U[1:, :-1]
        L = np.linalg.norm(d, axis=2)
        ueber = np.maximum(L - spalten_max * ls[1:], 0.0) / np.maximum(L, 1e-9)
        k = d * (0.5 * ueber)[..., None]
        U[1:, :-1] += k
        U[1:, 1:] -= k
        q = U[1:].reshape(-1, 3)
        dist, j = baum.query(q)
        innen = dist < luft
        if innen.any():
            r = q[innen] - koerper[j[innen]]
            q[innen] = koerper[j[innen]] + r / np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-9) * luft
            U[1:] = q.reshape(U[1:].shape)
    return U


def eintragen(auftrag, nr, stoff, werte):
    for k, v in stoff.items():
        auftrag[f"stoff_{nr}_{k}"] = v
    auftrag[f"stoff_{nr}_werte"] = np.array(werte, float)
