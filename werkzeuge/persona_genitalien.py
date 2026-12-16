"""Männliche Genitalien für den Figurenbaukasten (PERSONA, Menschenmodell M4): eigenes Netz als Anhang am Grundkörper.

MakeHuman hat an dieser Stelle nur ein Hilfsgerüst (helper-genital); die Genitalmodelle dazu waren Beiträge Dritter
und gehören nicht zu den freien Systemdateien. Darum hier eigene Arbeit (CC0):

  Form       Implizite Fläche (Abstandsfeld): Penis im Ruhezustand als gebogener Schlauch von der Wurzel unter dem
             Schambein nach vorn unten hängend, Eichel unter der Vorhaut (17. Jahrhundert, nicht beschnitten) mit
             Kranz und Öffnung angedeutet, Naht an der Unterseite; Hodensack aus zwei Hoden (der linke hängt tiefer)
             mit Mittelnaht und feinen Querfalten, oben am Damm angewachsen. Das Feld der Haut wird weich
             hinzugenommen (geglättete Vereinigung), so wachsen Penis und Sack mit einer Kehle aus dem Körper.
             Marching Cubes (scikit-image, nur Werkzeug) auf 2,1 mm, Taubin-Glättung; Teile tief im Körper fallen weg.
  Maße       Mittelwerte Erwachsener im Ruhezustand (Penislänge rund 9 cm, Umfang rund 9,5 cm; Hoden rund
             4,5 × 3 × 2,5 cm), am neutralen Mann; der Anhang skaliert mit den Körpermaßen.
  Haut       UV in einem leeren, gleichfarbigen FELD der Hauttextur (Penis entlang der Mittellinie, Sack zylindrisch
             abgewickelt; Nähte mit verdoppelten Ecken). Feines (Falten, Vene, Eichel, Raphe, Tönung) trägt die
             eigene Detailtextur genital_haut.png (RGB Tönung, A Höhe), im Hautshader über genital_tex/genital_feld.
             Eckfarbe R = Stärke der Details (zur Haut hin 0), A = Körperhaar erlaubt (Schamhaar aus
             persona_koerperhaar.py läuft auf Wurzel und Sack weiter).
  Knochen    Bindung an einen Ankerfleck der Schamhaut (Beckengewicht); nahe der Haut deren Gewichte, weiter außen
             Becken, die Seiten des Sacks zum Teil am Oberschenkel.
  Frau       Kein eigenes Netz: vulva_haut.png legt Schamspalte und Schamlippen als Tönung und Höhe in das UV des
             Körpers (VULVA_FELD), im selben Shaderzweig.

Schreibt modelle/figuren/persona/genital.bin.gz (Anhang "genital/mann", Format wie werkzeuge/groom/ausgabe.py),
genital_haut.png, vulva_haut.png und genital.json (Felder und Höhen für den Shader).
Aufruf aus dem Projektordner:  python3 werkzeuge/persona_genitalien.py MH_DATA SYSASSETS
"""
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "groom"))
from kopf import Kopf  # noqa: E402
from ausgabe import naechste_punkte, _Puffer  # noqa: E402
from persona_daten import schreibe_text  # noqa: E402
from persona_gewichte import haut_gewichte, haut_knochen  # noqa: E402
from persona_kleidung import MASSE  # noqa: E402
import gzip  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona" / "genital.bin.gz"
SCHRITT = 0.0021            # Gitter (m); das Feine trägt die Detailtextur
R_PENIS = 0.0155            # Abwicklung des Schafts (m)
R_SACK = 0.030              # Abwicklung des Sacks (m)
SACK_ACHSE_Z = 0.075
SACK_OBEN = 0.905
K_UV = 0.5                  # UV je Meter in den Abwicklungen
# Feld der Genitalien in der Hauttextur (Godot-UV): ein leerer Bereich links, dort ist die Textur einfarbig in der
# mittleren Hautfarbe (bei allen MakeHuman-Häuten); Penis oben, Sack darunter
FELD = (0.012, 0.485, 0.096, 0.135)
PENIS_URSPRUNG = (0.012, 0.487)
SACK_URSPRUNG = (0.012, 0.551)
TEX = 1024                  # Detailtextur (genital_haut.png)
H_MAX = 0.0018              # Höhe der Detailtextur bei Alpha 0 bzw. 1 (m)


def smin(a, b, k):
    """geglättete Vereinigung zweier Abstandsfelder (polynomial, Quílez)"""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def bezier(p, t):
    p = [np.asarray(q, float) for q in p]
    return ((1 - t) ** 3)[:, None] * p[0] + (3 * (1 - t) ** 2 * t)[:, None] * p[1] + \
        (3 * (1 - t) * t ** 2)[:, None] * p[2] + (t ** 3)[:, None] * p[3]


def abstand_kurve(X, K, r):
    """Abstand der Punkte X zu einem Schlauch um die Polylinie K mit Radius r je Stützpunkt; dazu Lage t (0 … 1)
    und Winkel um die Kurve (0 vorn, für die Naht an der Unterseite)"""
    best = np.full(len(X), np.inf)
    lage = np.zeros(len(X))
    fuss = np.zeros_like(X)
    n = len(K) - 1
    for i in range(n):
        a, b = K[i], K[i + 1]
        ab = b - a
        s = np.clip(((X - a) @ ab) / (ab @ ab), 0.0, 1.0)
        q = a + s[:, None] * ab
        rr = r[i] + (r[i + 1] - r[i]) * s
        d = np.linalg.norm(X - q, axis=1) - rr
        m = d < best
        best[m], lage[m], fuss[m] = d[m], ((i + s) / n)[m], q[m]
    return best, lage, fuss


class Form:
    def __init__(self, kopf):
        V = kopf.V[kopf.koerper_ids]
        mitte = np.abs(V[:, 0]) < 0.015
        self.schritt_y = float(V[mitte, 1].min())

        baum = cKDTree(kopf.V[kopf.tri].mean(1))

        def vorn(y):
            """vorderste Hautstelle der Mitte auf der Höhe y (das Netz ist dort grob: über den Abstand zur Haut)"""
            z = np.arange(0.20, 0.0, -0.0005)
            d = haut_abstand(kopf, np.stack([np.zeros_like(z), np.full_like(z, y), z], 1), baum)
            i = int(np.argmax(d <= 0))
            return float(z[i])
        self.vorn = vorn
        y0 = self.schritt_y
        # Penis: Wurzel unter dem Schambein, etwas in die Haut gesenkt; hängt nach vorn unten über den Sack
        # (tief genug in der Haut, dass sie auch bei gekipptem Becken in der Haltung nicht heraustritt)
        w = np.array([0.0, y0 + 0.052, vorn(y0 + 0.050) - 0.026])
        self.kurve = bezier([w, w + [0, -0.010, 0.042], w + [0, -0.060, 0.050], w + [0, -0.096, 0.043]],
                            np.linspace(0.0, 1.0, 48))
        t = np.linspace(0.0, 1.0, 48)
        # Schaft zur Mitte etwas schlanker, Eichel unter der Vorhaut deutlich dicker (Kranz bei t 0,8), die Vorhaut
        # läuft vor der Eichel kegelig zu einer kleinen Kuppe zusammen (vorher ein gleich dicker Schlauch)
        r = 0.0146 - 0.0006 * np.exp(-((t - 0.45) / 0.2) ** 2)
        r += 0.0030 * np.exp(-((t - 0.85) / 0.06) ** 2)                    # Eichel
        r -= 0.0012 * np.exp(-((t - 0.74) / 0.022) ** 2)                   # Furche hinter dem Kranz
        r *= np.where(t > 0.9, np.clip(1.0 - ((t - 0.9) / 0.11) ** 1.6, 0.18, 1.0), 1.0)   # Vorhaut läuft zu
        r *= 1.0 + 0.22 * np.clip(1.0 - t / 0.12, 0.0, 1.0) ** 2           # Wurzel weitet sich zur Haut hin
        self.radius = r
        self.spitze = self.kurve[-1]
        # Hoden (der linke, +x, hängt tiefer) und der Sack darüber
        # Ein Beutel, kein Kugelpaar (Rückmeldung 16.12.2026): der Sack hängt birnenförmig, oben am Damm schmal
        # angewachsen, unten breit; die Hoden (rund 4,5 × 3 × 2,5 cm, der linke tiefer) liegen darin und zeichnen sich
        # nur als zwei weiche Wölbungen ab. Er sitzt zwischen den Schenkeln hinter dem Penis, der vorn über ihm hängt.
        self.hoden = [(np.array([0.0165, y0 - 0.024, 0.080]), np.array([0.0185, 0.025, 0.020])),
                      (np.array([-0.0160, y0 - 0.014, 0.079]), np.array([0.0180, 0.024, 0.0195]))]
        self.sack = (np.array([0.0, y0 - 0.016, 0.077]), np.array([0.031, 0.034, 0.026]))
        self.hals = (np.array([0.0, y0 + 0.010, 0.068]), np.array([0.019, 0.026, 0.020]))

    @staticmethod
    def ellipsoid(X, c, a):
        """Näherung des Abstands zu einem Ellipsoid (Quílez)"""
        q = (X - c) / a
        k0 = np.linalg.norm(q, axis=1)
        k1 = np.linalg.norm(q / a, axis=1)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)

    def penis(self, X):
        return abstand_kurve(X, self.kurve, self.radius)[0]

    def penis_karte(self, X):
        """Abwicklung um den Schaft: u = Winkel × Radius (0 oben/vorn, Naht unten bei ±π r), v = Länge (m)"""
        # Lage auf der Kurve aus der reinen Projektion (mit dem veränderlichen Radius sprünge t am Kranz und an der
        # Wurzel zum dickeren Abschnitt, die Abwicklung risse dort)
        d, t, fuss = abstand_kurve(X, self.kurve, np.zeros(len(self.kurve)))
        i = np.clip((t * (len(self.kurve) - 1)).astype(int), 0, len(self.kurve) - 2)
        T = self.kurve[i + 1] - self.kurve[i]
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        D = np.array([0.0, 0.0, 1.0]) - (T[:, 2:3]) * T          # Rücken des Penis: von Sack und Körper weg
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        L = np.cross(T, D)
        r = X - fuss
        phi = np.arctan2((r * L).sum(1), (r * D).sum(1))
        laenge = np.linalg.norm(np.diff(self.kurve, axis=0), axis=1).sum()
        # über das Ende hinaus (Kuppe der Vorhaut) läuft v in Richtung der Kurve weiter, die Öffnung liegt so mittig
        ende = self.kurve[-1] - self.kurve[-2]
        ende /= np.linalg.norm(ende)
        weiter = np.where(t >= 1.0 - 1e-9, np.maximum((X - self.kurve[-1]) @ ende, 0.0), 0.0)
        return phi * R_PENIS, t * laenge + weiter

    def hodensack(self, X, zufall_phase=None):
        d = smin(self.ellipsoid(X, *self.sack), self.ellipsoid(X, *self.hals), 0.015)
        for c, a in self.hoden:
            d = smin(d, self.ellipsoid(X, c, a) + 0.002, 0.016)
        return d

    def sack_karte(self, X):
        """Abwicklung um eine senkrechte Achse durch den Sack: u = Winkel × R_SACK (0 vorn), v = Abstand von oben (m)"""
        th = np.arctan2(X[:, 0], X[:, 2] - SACK_ACHSE_Z)
        return th * R_SACK, SACK_OBEN - X[:, 1]


def haut_normalen(kopf):
    """Ecknormalen der Haut nach der Umlaufrichtung, nach außen (am Bauch vorn +z)"""
    import mensch_bauen as mb
    n = mb.normalen(kopf.V, kopf.tri)
    ids = np.array(kopf.koerper_ids)
    bauch = ids[np.argmax(kopf.V[ids, 2])]
    return n if n[bauch, 2] > 0 else -n


def haut_abstand(kopf, X, baum, kandidaten=8):
    """vorzeichenbehafteter Abstand zur Haut (außen positiv): nächster Punkt, Vorzeichen über die Ecknormalen"""
    if not hasattr(kopf, "nor_aussen"):
        kopf.nor_aussen = haut_normalen(kopf)
    _, kand = baum.query(X, k=kandidaten)
    A, B, C = kopf.V[kopf.tri[:, 0]], kopf.V[kopf.tri[:, 1]], kopf.V[kopf.tri[:, 2]]
    beste = np.full(len(X), np.inf)
    zeichen = np.ones(len(X))
    for j in range(kandidaten):
        t = kand[:, j]
        Q, W = naechste_punkte(A[t], B[t], C[t], X)
        d = np.linalg.norm(X - Q, axis=1)
        m = d < beste
        T = kopf.tri[t]
        N = kopf.nor_aussen
        n = W[:, :1] * N[T[:, 0]] + W[:, 1:2] * N[T[:, 1]] + W[:, 2:] * N[T[:, 2]]
        beste[m] = d[m]
        zeichen[m] = np.where(((X - Q) * n).sum(1) >= 0, 1.0, -1.0)[m]
    return beste * zeichen


def netz(kopf, form, zufall):
    lo = np.array([-0.055, form.schritt_y - 0.065, 0.010])
    hi = np.array([0.055, form.schritt_y + 0.075, 0.175])
    n = np.ceil((hi - lo) / SCHRITT).astype(int) + 1
    gx, gy, gz = (lo[i] + np.arange(n[i]) * SCHRITT for i in range(3))
    X = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1).reshape(-1, 3)
    phase = zufall.uniform(0, 6.28, 2)
    org = smin(form.penis(X), form.hodensack(X, phase) + 0.0004, 0.0015)   # Furche zwischen Penis und Sack
    ecken, flaechen, _, _ = marching_cubes(org.reshape(n), 0.0, spacing=(SCHRITT,) * 3)
    ecken += lo
    # Teile tief im Körper fallen weg (unsichtbar); die Wurzeln von Penis und Sack stecken in der Haut, die Kante
    # dazwischen ist die natürliche Falte (am Penis unter dem Schamhaar, der Sack zwischen den Schenkeln)
    baum = cKDTree(kopf.V[kopf.tri].mean(1))
    haut_e = haut_abstand(kopf, ecken, baum)
    behalten = (haut_e[flaechen] > -0.030).any(1)
    flaechen = flaechen[behalten]
    benutzt = np.unique(flaechen)
    neu = -np.ones(len(ecken), int)
    neu[benutzt] = np.arange(len(benutzt))
    ecken, flaechen, haut_e = ecken[benutzt], neu[flaechen], haut_e[benutzt]
    return ecken, flaechen, haut_e


def ecken_normalen(E, F):
    fn = np.cross(E[F[:, 1]] - E[F[:, 0]], E[F[:, 2]] - E[F[:, 0]])
    n = np.zeros_like(E)
    for k in range(3):
        np.add.at(n, F[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def glaetten(E, F, fest, schritte=4, l=0.5):
    """Laplace-Glättung (Taubin, ohne Schrumpfen); feste Ecken bleiben"""
    nach = [set() for _ in range(len(E))]
    for a, b, c in F:
        nach[a].update((b, c)); nach[b].update((a, c)); nach[c].update((a, b))
    idx = [np.array(sorted(s), int) for s in nach]
    for _ in range(schritte):
        for f in (l, -0.53):
            m = np.array([E[i].mean(0) if len(i) else E[k] for k, i in enumerate(idx)])
            E = np.where(fest[:, None], E, E + f * (m - E))
    return E


def uv_und_farben(form, E, F, haut_e):
    """UV je Ecke: Penis und Sack in eigenen Abwicklungen (K_UV je Meter) im FELD der Hauttextur. Jedes Dreieck gehört
    ganz zu einer Abwicklung (Mehrheit seiner Ecken); an der Grenze und an der Naht der Abwicklung (Winkel ±π, hinten)
    werden die Ecken verdoppelt, sonst spannte ein Dreieck die Textur über das ganze Feld. Eckfarbe R: Stärke der
    Detailtextur (am Rand zur Haut 0, damit die Farbe in die Haut übergeht), A: Körperhaar zugelassen (1).
    Ergibt (Ecken, Dreiecke, UV, Eckfarben, Abstand zur Haut) mit den verdoppelten Ecken."""
    ist_penis = form.penis(E) < form.hodensack(E)
    u, v = form.penis_karte(E)
    uv_p = np.stack([PENIS_URSPRUNG[0] + (u + np.pi * R_PENIS) * K_UV, PENIS_URSPRUNG[1] + v * K_UV], 1)
    u, v = form.sack_karte(E)
    uv_s = np.stack([SACK_URSPRUNG[0] + (u + np.pi * R_SACK) * K_UV, SACK_URSPRUNG[1] + v * K_UV], 1)
    penis_f = ist_penis[F].sum(1) >= 2
    ecke_uv = np.where(penis_f[:, None, None], uv_p[F], uv_s[F])                  # [Dreiecke, 3, 2]
    breite = np.where(penis_f, 2 * np.pi * R_PENIS * K_UV, 2 * np.pi * R_SACK * K_UV)
    u = ecke_uv[:, :, 0]
    ueber = (u.max(1) - u.min(1)) > 0.5 * breite                                  # Dreieck über der Naht
    mitte = 0.5 * (u.max(1) + u.min(1))
    u[:] = np.where(ueber[:, None] & (u < mitte[:, None]), u + breite[:, None], u)
    # je (Ecke, UV) eine neue Ecke
    schluessel = np.c_[F.reshape(-1), np.round(ecke_uv.reshape(-1, 2) * 1e7).astype(np.int64)]
    einzeln, rueck = np.unique(schluessel, axis=0, return_inverse=True)
    rueck = rueck.reshape(-1)
    alt = einzeln[:, 0]
    UV = np.zeros((len(einzeln), 2))
    UV[rueck] = ecke_uv.reshape(-1, 2)
    F2 = rueck.reshape(-1, 3)
    E2, haut2 = E[alt], haut_e[alt]
    farbe = np.ones((len(E2), 4))
    farbe[:, 0] = np.clip(haut2 / 0.012, 0.0, 1.0)   # über gut 1 cm in die Haut auslaufend (vorher 2 mm: harte Kante)
    farbe[:, 3] = 1.0          # Körperhaar zugelassen: die Maske hat im FELD die Schamhaare über den Ansatz
    print("UV-Nähte:", len(E2) - len(E), "Ecken verdoppelt")
    return E2, F2, UV, farbe, haut2


def rauschen(u, v, zellen, zufall):
    """weiches Wertrauschen auf einem Gitter (Zellgröße in m)"""
    g = zufall.random((64, 64))
    x, y = u / zellen, v / zellen
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    w = lambda a, b: g[a % 64, b % 64]
    return (w(i, j) * (1 - fx) + w(i + 1, j) * fx) * (1 - fy) + (w(i, j + 1) * (1 - fx) + w(i + 1, j + 1) * fx) * fy


def detailtextur(form, zufall):
    """genital_haut.png über dem FELD: RGB Tönung (mal Hautfarbe), A Höhe (0,5 = 0, ±1 = ±H_MAX).
    Sack: Querfalten der Tunica dartos, wellig und verzweigt, an der Mittelnaht dichter, unten gestrafft; Mittelnaht als
    feiner Grat, dunkler. Penis: Schaft glatt mit Rückenvene und weichen Querfalten, die Vorhaut vorn in Falten zur
    Öffnung zusammengezogen, Öffnung als dunkle Vertiefung, Naht unten."""
    x0, y0, w, h = FELD
    jj, ii = np.meshgrid(np.arange(TEX), np.arange(TEX))
    U = x0 + (jj + 0.5) / TEX * w
    V = y0 + (ii + 0.5) / TEX * h
    farbe = np.ones((TEX, TEX, 3))
    hoehe = np.zeros((TEX, TEX))
    # --- Penis
    pu = (U - PENIS_URSPRUNG[0]) / K_UV - np.pi * R_PENIS          # Bogen um den Schaft (m), 0 oben
    pv = (V - PENIS_URSPRUNG[1]) / K_UV                            # Länge ab Wurzel (m)
    laenge = np.linalg.norm(np.diff(form.kurve, axis=0), axis=1).sum()
    tp = pv / laenge
    im_penis = (V < SACK_URSPRUNG[1] - 0.002)
    lauf = 0.009 * (rauschen(np.full_like(pv, 0.11), pv, 0.022, zufall) - 0.5) + 0.002   # Rückenvene schlängelt sich
    vene = np.exp(-((pu - lauf) / 0.0016) ** 2) * (0.5 + 0.7 * rauschen(pu, pv + 0.2, 0.015, zufall)) * \
        np.clip((tp - 0.12) / 0.1, 0, 1) * np.clip((0.78 - tp) / 0.1, 0, 1)
    # Querfalten der Schafthaut: unregelmäßig gewellt, mal tiefer, mal fast verstrichen, teils schräg
    quer = np.sin(2 * np.pi * (pv / 0.0055 + 1.4 * rauschen(pu, pv, 0.012, zufall) + 0.5 * rauschen(pu, pv, 0.005, zufall)
                               + 0.25 * pu / 0.009)) * 0.5 + 0.5
    quer = quer ** 1.5 * (0.35 + 0.9 * rauschen(pu + 0.3, pv, 0.009, zufall))
    vorhaut = np.clip((tp - 0.80) / 0.08, 0, 1)
    spitze = np.clip((pv - laenge + 0.002) / 0.006, 0, 1)           # Kuppe: Falten laufen zur Öffnung
    winkel = pu / R_PENIS
    falten_spitze = (0.5 + 0.5 * np.sin(winkel * 7 + 2.0 * rauschen(pu, pv, 0.004, zufall))) * spitze
    oeffnung = np.clip((pv - laenge - 0.0070) / 0.0020, 0, 1)
    naht = np.exp(-((np.abs(pu) - np.pi * R_PENIS) / 0.0012) ** 2)
    hp = 0.35 * vene + 0.12 * quer * (1 - vorhaut) + 0.35 * quer * vorhaut * (1 - spitze) \
        + 0.5 * falten_spitze - 1.0 * oeffnung + 0.25 * naht
    fleck_p = rauschen(pu + 0.7, pv, 0.007, zufall)
    # deutlich dunkler und brauner als die Haut ringsum: dem Netz fehlt die Bräune der Wettermaske (ihr Feld im UV ist
    # leer), es wirkte sonst hell und rosig (Rückmeldung 16.12.2026)
    tp_farbe = np.stack([0.70 - 0.07 * vorhaut + 0.04 * fleck_p, 0.51 - 0.06 * vorhaut + 0.03 * fleck_p,
                         0.42 - 0.04 * vorhaut + 0.03 * fleck_p], -1)
    tp_farbe *= (1.0 - 0.10 * (1 - quer) * vorhaut - 0.35 * oeffnung - 0.08 * naht)[..., None]
    tp_farbe *= (1.0 - 0.06 * vene)[..., None] * np.array([0.97, 0.97, 1.03])
    # --- Sack
    su = (U - SACK_URSPRUNG[0]) / K_UV - np.pi * R_SACK            # Bogen um die Achse (m), 0 vorn
    sv = (V - SACK_URSPRUNG[1]) / K_UV                             # Abstand von oben (m)
    phase = sv / 0.0042 + 0.9 * rauschen(su, sv, 0.010, zufall) + 0.35 * rauschen(su, sv, 0.004, zufall) \
        + 0.25 * np.abs(su) / 0.006
    falte = np.abs(np.sin(np.pi * phase)) ** 0.6                  # breite Rücken, schmale Täler
    huelle = (0.55 + 0.45 * np.exp(-(su / 0.03) ** 2)) * np.clip((0.10 - sv) / 0.04, 0.25, 1.0)
    raphe = np.exp(-(su / 0.0010) ** 2)
    hs = (falte - 0.6) * 1.2 * huelle * (0.6 + 0.6 * rauschen(su + 0.5, sv, 0.008, zufall)) + 0.45 * raphe
    flecken = rauschen(su, sv, 0.006, zufall)
    ts = np.stack([0.62 + 0.05 * flecken, 0.45 + 0.04 * flecken, 0.36 + 0.03 * flecken], -1)
    ts *= (1.0 - 0.16 * (1 - falte) * huelle - 0.12 * raphe)[..., None]
    hoehe = np.where(im_penis, hp, hs)
    farbe = np.where(im_penis[..., None], tp_farbe, ts)
    from PIL import Image
    bild = np.concatenate([np.clip(farbe, 0, 1), np.clip(0.5 + 0.5 * hoehe, 0, 1)[..., None]], -1)
    return Image.fromarray((bild * 255 + 0.5).astype(np.uint8), "RGBA")


def anker_flaechen(kopf, form, gew_haut):
    """Dreiecke der Haut, an denen die Genitalien angewachsen sind: Schamhügel und Damm um die Mitte, überwiegend am
    Becken gewichtet (nicht die Innenseiten der Schenkel)"""
    fl = kopf.flaeche
    M = fl.V[fl.tri].mean(1)
    y0 = form.schritt_y
    box = (np.abs(M[:, 0]) < 0.06) & (M[:, 1] > y0 - 0.04) & (M[:, 1] < y0 + 0.10) & (M[:, 2] > 0.0)
    becken = np.array([[gew_haut.get(int(e), {}).get("pelvis", 0.0) for e in tr] for tr in fl.tri]).min(1)
    return np.where(box & (becken >= 0.5))[0]


def naechster_anker(kopf, anker, P):
    """nächster Punkt auf den Ankerdreiecken: (Dreieck, baryzentrische Gewichte, Punkt, Abstand) je Punkt"""
    fl = kopf.flaeche
    beste_d = np.full(len(P), np.inf)
    beste_t = np.zeros(len(P), np.int64)
    beste_w = np.zeros((len(P), 3))
    beste_q = np.zeros((len(P), 3))
    for t in anker:
        a, b, c = (np.broadcast_to(fl.V[fl.tri[t, k]], P.shape) for k in range(3))
        Q, W = naechste_punkte(a, b, c, P)
        d = np.linalg.norm(P - Q, axis=1)
        m = d < beste_d
        beste_d[m], beste_t[m], beste_w[m], beste_q[m] = d[m], t, W[m], Q[m]
    return beste_t, beste_w, beste_q, beste_d


def bindung(kopf, form, E, gew_haut):
    """Bindung an die Haut und Starrheit je Ecke. Die nächste Hautstelle taugt nicht: zwischen den Schenkeln springt
    sie in der Mitte von links nach rechts, das Netz risse bei jeder Körperform entlang dieser Linie auf. Darum binden
    alle Ecken an den Ankerfleck (Schamhügel, Damm), und mit dem Abstand zu ihm wandert die Bindestelle stetig zu
    einem gemeinsamen Punkt an der Penis-Wurzel: weiter außen bewegt sich das Organ als Ganzes mit dem Becken."""
    fl = kopf.flaeche
    anker = anker_flaechen(kopf, form, gew_haut)
    _, _, q_eigen, d = naechster_anker(kopf, anker, E)
    _, _, q_mitte, _ = naechster_anker(kopf, anker, form.kurve[:1])
    s = np.clip((d - 0.002) / 0.012, 0.0, 1.0)
    s = s * s * (3.0 - 2.0 * s)
    q = q_eigen * (1.0 - s[:, None]) + q_mitte * s[:, None]
    t, W, Q, _ = naechster_anker(kopf, anker, q)
    # die Seiten des Sacks liegen zwischen den Schenkeln und gehen anteilig mit ihnen (sonst drücken sich beim
    # Schließen der Beine die Innenseiten durch); weich über die Grenze zum Penis und die Mitte
    sack = np.clip(0.5 + (form.penis(E) - form.hodensack(E)) / 0.006, 0.0, 1.0)
    nah_penis = np.clip((form.penis(E) - 0.004) / 0.020, 0.0, 1.0) ** 2            # hinter dem Penis mit dem Becken
    seite = 0.6 * s * sack * nah_penis * np.clip((np.abs(E[:, 0]) - 0.004) / 0.026, 0.0, 1.0) ** 2
    links, rechts = seite * (E[:, 0] > 0), seite * (E[:, 0] < 0)
    # Lage ebenso: dort statt des Ankerdreiecks dessen stärkste Ecke und je Seite eine feste Ecke innen am Schenkel
    # (drei Plätze der Bindung; bei jeder Körperform liegt der Sack so zwischen den Schenkeln statt in ihnen)
    ecken, gew = fl.tri[t].copy(), W.copy()
    schenkel = [schenkel_ecke(kopf, gew_haut, c, b) for (c, _), b in zip(form.hoden, ("thigh_l", "thigh_r"))]
    m = seite > 0
    staerkste = ecken[m, np.argmax(W[m], axis=1)]
    ecken[m] = np.stack([staerkste, np.full(m.sum(), schenkel[0]), np.full(m.sum(), schenkel[1])], 1)
    gew[m] = np.stack([1.0 - links[m] - rechts[m], links[m], rechts[m]], 1)
    lage = (fl.V[ecken] * gew[:, :, None]).sum(1)
    return ecken, gew, E - lage, s, links, rechts


def schenkel_ecke(kopf, gew_haut, hoden, knochen):
    """Ecke der Haut innen am Schenkel neben einem Hoden (fast nur am Schenkelknochen gewichtet)"""
    fl = kopf.flaeche
    kand = [i for i in range(len(fl.V)) if gew_haut.get(i, {}).get(knochen, 0.0) > 0.85]
    d = np.linalg.norm(fl.V[kand] - hoden, axis=1)
    return kand[int(np.argmin(d))]


def schreibe(pfad, kopf, name, E, UV, T, farben, gew_haut, bindung_):
    """Anhang im Format PRSA Fassung 2 (wie werkzeuge/groom/ausgabe.schreibe), Knochen gemischt: am Ankerfleck dessen
    Gewichte, mit dem Abstand zu ihm starr am Becken (bindung_ aus bindung())"""
    Eb, Wb, Ob, starr, links, rechts = bindung_
    tab, je = haut_knochen(list(zip(Eb, Wb, Ob)), gew_haut)
    for k in ("pelvis", "thigh_l", "thigh_r"):
        if k not in tab:
            tab.append(k)
    ib, il, ir = tab.index("pelvis"), tab.index("thigh_l"), tab.index("thigh_r")
    neu = []
    for (j4, w4), s, kl, kr in zip(je, starr, links, rechts):
        d = {}
        for j, w in zip(j4, w4):
            if w > 0:
                d[j] = d.get(j, 0.0) + w * (1.0 - s)
        d[ib] = d.get(ib, 0.0) + s * (1.0 - kl - kr)
        d[il] = d.get(il, 0.0) + s * kl
        d[ir] = d.get(ir, 0.0) + s * kr
        p = sorted(d.items(), key=lambda kv: -kv[1])[:4]
        sm = sum(w for _, w in p) or 1.0
        neu.append(([j for j, _ in p] + [0] * (4 - len(p)), [w / sm for _, w in p] + [0.0] * (4 - len(p))))
    f = _Puffer()
    schreibe_text(f, name)
    f.write(struct.pack("<I", len(E)))
    bd = np.zeros(len(E), dtype=[("e", "<u4", 3), ("w", "<f4", 3), ("o", "<f4", 3)])
    bd["e"], bd["w"], bd["o"] = Eb, Wb, Ob / kopf.s
    f.write(bd.tobytes())
    for k in ("x", "y", "z"):
        a, b, _ = MASSE[k]
        f.write(struct.pack("<IIf", a, b, float(kopf.masse[k])))
    f.write(struct.pack("<I", len(E)))
    f.write(np.arange(len(E), dtype="<u4").tobytes())
    uv = UV.copy()
    uv[:, 1] = 1.0 - uv[:, 1]
    f.write(uv.astype("<f4").tobytes())
    f.write(struct.pack("<I", len(T)))
    f.write(np.asarray(T, "<u4").tobytes())
    f.write(struct.pack("<I", len(tab)))
    for n in tab:
        schreibe_text(f, n)
    kn = np.zeros(len(E), dtype=[("j", "<u2", 4), ("w", "<f4", 4)])
    kn["j"] = [j for j, _ in neu]
    kn["w"] = [w for _, w in neu]
    f.write(kn.tobytes())
    f.write(struct.pack("<B", 1))
    f.write(farben.astype("<f4").tobytes())
    f.write(struct.pack("<I", 0))
    pfad.write_bytes(gzip.compress(b"PRSA" + struct.pack("<II", 2, 1) + f.daten(), 9))


def bauen(mh, sysa):
    """das fertige Netz: (kopf, form, Ecken, Dreiecke, UV, Eckfarben, Abstand zur Haut, Zufall); auch für die
    Körperbehaarung (werkzeuge/persona_koerperhaar.py zieht die Schamhaare über den Ansatz weiter)"""
    kopf = Kopf(mh, sysa)
    form = Form(kopf)
    zufall = np.random.default_rng(4)
    E, F, haut_e = netz(kopf, form, zufall)
    print("Marching Cubes:", len(E), "Ecken,", len(F), "Dreiecke")
    baum = cKDTree(kopf.V[kopf.tri].mean(1))
    haut_e = haut_abstand(kopf, E, baum)
    E = glaetten(E, F, haut_e < 0.0004, schritte=3)
    haut_e = haut_abstand(kopf, E, baum)
    E, F, UV, farben, haut_e = uv_und_farben(form, E, F, haut_e)
    return kopf, form, E, F, UV, farben, haut_e, zufall


VULVA_FELD = (0.330, 0.530, 0.100, 0.110)    # Rechteck im UV des Körpers (Godot-UV) um die vordere Schamgegend
VULVA_TEX = (512, 563)
VULVA_H = 0.0035            # Höhe der Vulva-Textur bei Alpha 0 bzw. 1 (m)


def vulva(kopf, mh, zufall):
    """vulva_haut.png über VULVA_FELD im UV des Körpers (Frauen; kein eigenes Netz): Schamspalte als Rinne in der
    Mitte vom unteren Rand des Schamhügels nach hinten unter den Schritt, große Schamlippen als weiche Wülste
    beiderseits, zur Spalte hin dunkler und röter getönt. RGB Tönung (außerhalb 1), A Höhe (außerhalb 0,5).
    Jeder Bildpunkt bekommt seinen Ort am weiblichen Grundkörper über die Dreiecke des UV (Schwerpunktkoordinaten)."""
    import mensch_bauen as mb
    vv, _, _ = mb.baue_koerper(mh, 0.0, 25, 0.5, 0.5, 0.5)
    boden = vv[kopf.koerper_ids, 1].min()
    V = (vv - np.array([0.0, boden, 0.0])) * kopf.s
    ids = np.array(kopf.koerper_ids)
    y0 = float(V[ids][np.abs(V[ids, 0]) < 0.015, 1].min())
    W, H = VULVA_TEX
    x0, v0, w, h = VULVA_FELD
    pos = np.full((H, W, 3), np.nan)
    uvg = kopf.vt[kopf.tri_uv] * np.array([1.0, -1.0]) + np.array([0.0, 1.0])     # Godot-UV je Dreiecksecke
    px = (uvg[:, :, 0] - x0) / w * W - 0.5
    py = (uvg[:, :, 1] - v0) / h * H - 0.5
    c = V[kopf.tri].mean(1)
    nah = (np.abs(c[:, 0]) < 0.05) & (np.abs(c[:, 1] - y0) < 0.09) & (c[:, 2] > 0.0) & \
        (px.max(1) > -1) & (px.min(1) < W) & (py.max(1) > -1) & (py.min(1) < H)
    for t in np.where(nah)[0]:
        a, b, cc = np.stack([px[t], py[t]], 1)
        lo = np.floor(np.minimum(np.minimum(a, b), cc)).astype(int)
        hi = np.ceil(np.maximum(np.maximum(a, b), cc)).astype(int)
        gx, gy = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], W - 1) + 1),
                             np.arange(max(lo[1], 0), min(hi[1], H - 1) + 1))
        q = np.stack([gx.ravel(), gy.ravel()], 1).astype(float)
        m = np.array([[b[0] - a[0], cc[0] - a[0]], [b[1] - a[1], cc[1] - a[1]]])
        if abs(np.linalg.det(m)) < 1e-9:
            continue
        l12 = np.linalg.solve(m, (q - a).T).T
        l0 = 1.0 - l12.sum(1)
        drin = (l0 >= -1e-3) & (l12[:, 0] >= -1e-3) & (l12[:, 1] >= -1e-3)
        P = l0[drin, None] * V[kopf.tri[t, 0]] + l12[drin, :1] * V[kopf.tri[t, 1]] + l12[drin, 1:] * V[kopf.tri[t, 2]]
        pos[q[drin, 1].astype(int), q[drin, 0].astype(int)] = P
    gueltig = ~np.isnan(pos[..., 0])
    X, Y, Z = (np.nan_to_num(pos[..., k]) for k in range(3))
    # Lage längs der Spalte: von ihrem vorderen Ende (Höhe oben) nach unten und hinten; Abstand von der Mitte
    oben = y0 + 0.032
    laengs = np.clip((oben - Y) / 0.040, 0.0, 1.0)                    # 0 am vorderen Ende, 1 unter dem Schritt
    ende = np.clip((oben - Y) / 0.006, 0.0, 1.0)                       # Spalte beginnt weich
    breite = 0.0018 + 0.0012 * np.sin(np.pi * laengs)
    wellig = 0.0006 * (rauschen(np.full_like(Y, 0.3), Y, 0.010, zufall) - 0.5)
    xm = X - wellig
    spalte = np.exp(-(xm / breite) ** 2) * ende
    lippe = np.exp(-((np.abs(xm) - 0.0085 - 0.002 * np.sin(np.pi * laengs)) / 0.0065) ** 2) * \
        np.clip((oben + 0.008 - Y) / 0.020, 0.0, 1.0)
    rand = np.clip(1.0 - np.abs(xm) / 0.030, 0.0, 1.0) * np.clip((oben + 0.022 - Y) / 0.02, 0.0, 1.0)
    hoehe = (0.55 * lippe - 1.0 * spalte) * rand * gueltig
    ton = np.stack([1.0 - 0.14 * lippe - 0.42 * spalte, 1.0 - 0.26 * lippe - 0.58 * spalte,
                    1.0 - 0.23 * lippe - 0.54 * spalte], -1)
    ton = 1.0 - (1.0 - ton) * (rand * gueltig)[..., None]
    from PIL import Image
    bild = np.concatenate([np.clip(ton, 0, 1), np.clip(0.5 + 0.5 * hoehe, 0, 1)[..., None]], -1)
    print("Vulva:", int(gueltig.sum()), "Bildpunkte mit Ort, Schritt bei y", round(y0, 3))
    return Image.fromarray((bild * 255 + 0.5).astype(np.uint8), "RGBA")


def main():
    mh, sysa = Path(sys.argv[1]), Path(sys.argv[2])
    kopf, form, E, F, UV, farben, haut_e, zufall = bauen(mh, sysa)
    gew = haut_gewichte(mh)
    schreibe(ZIEL, kopf, "genital/mann", E, UV, F, farben, gew, bindung(kopf, form, E, gew))
    detailtextur(form, zufall).save(ZIEL.parent / "genital_haut.png", optimize=True)
    import json
    vulva(kopf, mh, np.random.default_rng(9)).save(ZIEL.parent / "vulva_haut.png", optimize=True)
    (ZIEL.parent / "genital.json").write_text(json.dumps(
        {"genital/mann": {"textur": "genital_haut.png", "feld": list(FELD), "hoehe": H_MAX},
         "genital/frau": {"textur": "vulva_haut.png", "feld": list(VULVA_FELD), "hoehe": VULVA_H}}, indent=1))
    print("geschrieben:", ZIEL, len(E), "Ecken,", len(F), "Dreiecke; Ausdehnung", np.round(E.min(0), 3),
          np.round(E.max(0), 3))
    if len(sys.argv) > 3:
        np.savez(sys.argv[3], E=E, F=F)


if __name__ == "__main__":
    main()
