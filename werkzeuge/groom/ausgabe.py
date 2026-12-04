"""Ausgabe des Groom (PERSONA Haar): Anhänge im bestehenden Format (PRSA, Fassung 2) und Bilder im UV-Raum der Haut.

Das Format liest PersonaKoerper.lade_anhaenge (custodum-engine, persona/koerper.cpp) unverändert:
  "PRSA", Fassung 2, Anzahl der Stücke; je Stück:
    Name; Ecken mit Bindung an die Haut (3 Ecken, 3 Gewichte, Versatz / Maßstab); Maße (x, y, z) des Grundkörpers;
    Zeichenreihenfolge; UV (wie OBJ, v nach oben); Dreiecke; Knochentafel und 4 Knochen mit Gewichten je Ecke;
    Kennung der Eckdaten (1 Farben → COLOR, 2 genaue Daten → CUSTOM0) mit 4 Zahlen je Ecke; 0 Zusätze.
"""
import gzip
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from persona_daten import schreibe_text  # noqa: E402
from persona_gewichte import haut_knochen  # noqa: E402
from persona_kleidung import MASSE  # noqa: E402


class Stueck:
    """Ein Anhang: Ecken P (Meter, Grundkörper), UV (v nach unten wie in Godot), Dreiecke T, Eckdaten (N × 4).

    farben: True → Kennung 1 (Eckfarben), sonst Kennung 2 (genaue Daten für den Shader).
    an_haut: True → Knochen nach den Gewichten der Haut unter dem Stück, sonst starr am Kopf."""

    def __init__(self, name, P, UV, T, daten, farben=False, an_haut=False):
        self.name, self.P, self.UV, self.T = name, np.asarray(P, np.float64), np.asarray(UV, np.float64), np.asarray(T)
        self.daten, self.farben, self.an_haut = np.asarray(daten, np.float32), farben, an_haut
        assert len(self.P) == len(self.UV) == len(self.daten) and self.daten.shape[1] == 4


def naechste_punkte(A, B, C, P):
    """Nächste Punkte auf den Dreiecken (A, B, C je M × 3) zu den Punkten P (M × 3), mit baryzentrischen Gewichten;
    vektorisiert nach Ericson (Real-Time Collision Detection, wie persona_kleidung.naechster_punkt_dreieck)."""
    ab, ac, ap = B - A, C - A, P - A
    e = lambda x, y: np.einsum("ij,ij->i", x, y)
    d1, d2 = e(ab, ap), e(ac, ap)
    bp = P - B
    d3, d4 = e(ab, bp), e(ac, bp)
    cp = P - C
    d5, d6 = e(ab, cp), e(ac, cp)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = 1.0 / np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v, w = vb * den, vc * den
    W = np.stack([1 - v - w, v, w], 1)                                   # innen
    sicher = lambda z, n: z / np.where(np.abs(n) < 1e-30, 1e-30, n)
    fall = [
        ((d1 <= 0) & (d2 <= 0), lambda: np.stack([np.ones_like(d1), 0 * d1, 0 * d1], 1)),
        ((d3 >= 0) & (d4 <= d3), lambda: np.stack([0 * d1, np.ones_like(d1), 0 * d1], 1)),
        ((vc <= 0) & (d1 >= 0) & (d3 <= 0), lambda: (lambda t: np.stack([1 - t, t, 0 * t], 1))(sicher(d1, d1 - d3))),
        ((d6 >= 0) & (d5 <= d6), lambda: np.stack([0 * d1, 0 * d1, np.ones_like(d1)], 1)),
        ((vb <= 0) & (d2 >= 0) & (d6 <= 0), lambda: (lambda t: np.stack([1 - t, 0 * t, t], 1))(sicher(d2, d2 - d6))),
        ((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0),
         lambda: (lambda t: np.stack([0 * t, 1 - t, t], 1))(sicher(d4 - d3, (d4 - d3) + (d5 - d6)))),
    ]
    frei = np.ones(len(P), bool)
    for bed, gew in fall:
        m = bed & frei
        if m.any():
            W[m] = gew()[m]
        frei &= ~bed
    Q = W[:, :1] * A + W[:, 1:2] * B + W[:, 2:] * C
    return Q, W


class HautUV:
    """UV der Haut in Pixeln (Zeile 0 oben wie in Godot) an Punkten nahe der Haut: nächster Punkt auf den gegebenen
    Dreiecken (Kopfhaut K5, Bart B2)."""

    def __init__(self, kopf, dreiecke, groesse):
        from scipy.spatial import cKDTree
        self.kopf, self.dreiecke, self.G = kopf, np.asarray(dreiecke), groesse
        V = kopf.V[kopf.tri[self.dreiecke]]
        self._A, self._B, self._C = V[:, 0], V[:, 1], V[:, 2]
        self._baum = cKDTree(V.mean(1))

    def __call__(self, p, kandidaten=8):
        _, kand = self._baum.query(p, k=kandidaten)
        beste = np.full(len(p), np.inf)
        bt = np.zeros(len(p), np.int64)
        bw = np.zeros((len(p), 3))
        for j in range(kandidaten):
            t = kand[:, j]
            Q, W = naechste_punkte(self._A[t], self._B[t], self._C[t], p)
            d = np.linalg.norm(Q - p, axis=1)
            m = d < beste
            beste[m], bt[m], bw[m] = d[m], t[m], W[m]
        uv = self.kopf.uv_von(self.dreiecke[bt], bw)
        return np.stack([uv[:, 0] * self.G, (1.0 - uv[:, 1]) * self.G], 1), self.dreiecke[bt]


def binde_viele(kopf, P, kandidaten=10):
    """Bindung vieler Punkte an die Haut (wie Flaeche.binde, aber vektorisiert): (Ecken, Gewichte, Versatz) je Punkt."""
    P = np.asarray(P, np.float64)
    fl = kopf.flaeche
    _, kand = fl.baum.query(P, k=kandidaten)
    beste_d = np.full(len(P), np.inf)
    beste_t = np.zeros(len(P), np.int64)
    beste_w = np.zeros((len(P), 3))
    beste_q = np.zeros((len(P), 3))
    for j in range(kandidaten):
        t = kand[:, j]
        T = fl.tri[t]
        Q, W = naechste_punkte(fl.V[T[:, 0]], fl.V[T[:, 1]], fl.V[T[:, 2]], P)
        d = np.linalg.norm(P - Q, axis=1)
        m = d < beste_d
        beste_d[m], beste_t[m], beste_w[m], beste_q[m] = d[m], t[m], W[m], Q[m]
    return fl.tri[beste_t], beste_w, P - beste_q


def schreibe(pfad: Path, stuecke, kopf, haut_gew=None):
    """Schreibt die Stücke gepackt nach pfad (…bin.gz). Die Bindung an die Haut rechnet binde_viele."""
    teile = [b"PRSA", struct.pack("<II", 2, len(stuecke))]
    for st in stuecke:
        E, W, O = binde_viele(kopf, st.P)
        bindung = list(zip(E, W, O))
        f = _Puffer()
        schreibe_text(f, st.name)
        f.write(struct.pack("<I", len(st.P)))
        bd = np.zeros(len(st.P), dtype=[("e", "<u4", 3), ("w", "<f4", 3), ("o", "<f4", 3)])
        bd["e"], bd["w"], bd["o"] = E, W, O / kopf.s
        f.write(bd.tobytes())
        for k in ("x", "y", "z"):
            a, b, _ = MASSE[k]
            f.write(struct.pack("<IIf", a, b, float(kopf.masse[k])))
        f.write(struct.pack("<I", len(st.P)))
        f.write(np.arange(len(st.P), dtype="<u4").tobytes())
        uv = st.UV.copy()
        uv[:, 1] = 1.0 - uv[:, 1]
        f.write(uv.astype("<f4").tobytes())
        f.write(struct.pack("<I", len(st.T)))
        f.write(np.asarray(st.T, "<u4").tobytes())
        if st.an_haut:
            tabelle, je = haut_knochen(bindung, haut_gew)
        else:
            tabelle, je = ["Head"], [((0, 0, 0, 0), (1.0, 0.0, 0.0, 0.0))] * len(st.P)
        f.write(struct.pack("<I", len(tabelle)))
        for n in tabelle:
            schreibe_text(f, n)
        kn = np.zeros(len(st.P), dtype=[("j", "<u2", 4), ("w", "<f4", 4)])
        kn["j"] = [j4 for j4, _ in je]
        kn["w"] = [w4 for _, w4 in je]
        f.write(kn.tobytes())
        f.write(struct.pack("<B", 1 if st.farben else 2))
        f.write(st.daten.astype("<f4").tobytes())
        f.write(struct.pack("<I", 0))
        teile.append(f.daten())
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_bytes(gzip.compress(b"".join(teile), 9))


class _Puffer:
    def __init__(self):
        self.teile = []

    def write(self, b):
        self.teile.append(b)

    def daten(self):
        return b"".join(self.teile)


def raster_uv(kopf, dreiecke, groesse, wert):
    """Rastert eine Funktion der Hautorte in den UV-Raum der Haut (Bild groesse², Zeile 0 oben wie in Godot).

    wert(p, n) → (M × K) für Orte p und Normalen n (M × 3). Gibt (Bild groesse × groesse × K, Maske) zurück."""
    maske = np.zeros((groesse, groesse), bool)
    PX, PY, PP, NN = [], [], [], []
    for t in dreiecke:
        uv = kopf.vt[kopf.tri_uv[t]] * groesse
        uv[:, 1] = groesse - uv[:, 1]
        x0, y0 = np.floor(uv.min(0)).astype(int)
        x1, y1 = np.ceil(uv.max(0)).astype(int)
        xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, groesse)), np.arange(max(y0, 0), min(y1 + 1, groesse)))
        q = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
        a, b, c = uv
        m = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
        if abs(np.linalg.det(m)) < 1e-12:
            continue
        vw = np.linalg.solve(m, (q - a).T).T
        w = np.stack([1 - vw.sum(1), vw[:, 0], vw[:, 1]], 1)
        drin = (w > -0.02).all(1)
        if not drin.any():
            continue
        w = np.clip(w[drin], 0, None)
        w /= w.sum(1, keepdims=True)
        n = w @ kopf.nor[kopf.tri[t]]
        PX.append(q[drin, 0].astype(int))
        PY.append(q[drin, 1].astype(int))
        PP.append(w @ kopf.V[kopf.tri[t]])
        NN.append(n / np.linalg.norm(n, axis=1, keepdims=True))
    px, py = np.concatenate(PX), np.concatenate(PY)
    v = wert(np.concatenate(PP), np.concatenate(NN))
    bild = np.zeros((groesse, groesse, v.shape[1]), np.float32)
    bild[py, px] = v
    maske[py, px] = True
    return bild, maske


def raender_fuellen(bild, maske, breite=64):
    """Füllt außerhalb der UV-Inseln bis breite Pixel mit dem nächsten Wert der Insel, damit Filter und Mipmaps an
    den Nähten der Haut (z. B. der Hinterkopfmitte) keine fremden Werte einmischen. Gibt (Bild, erweiterte Maske)."""
    from scipy.ndimage import distance_transform_edt
    d, (iy, ix) = distance_transform_edt(~maske, return_indices=True)
    neu = bild[iy, ix]
    m = d <= breite
    neu[~m] = 0
    return neu, m
