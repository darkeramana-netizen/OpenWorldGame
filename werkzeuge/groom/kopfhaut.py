"""Kopfhaut im Hautmaterial (PERSONA Haar, K5): Maske im UV-Raum der Haut, keine Zusatzschicht.

Die Maske sagt je Hautpixel, wie stark die Haarfarbe der Figur in die Haut gemischt wird (Detail des Hautmaterials,
Mischung nach der Maske; die Farbe setzt das Material je Figur, die Maske gilt für alle Haarfarben):

- Wurzeln: Jedes echte Haar (dichte / dargestellt je Strähne, um die Wurzel gestreut) tritt flach aus der Haut. Das
  Stück zwischen Austritt und Karte (0,6–1,5 mm, in Wuchsrichtung) sieht man am Ansatz und zwischen den Karten; es wird
  als feiner Schaft (0,07 mm) in die Maske gezeichnet.
- Vorläufer: die feinen Haare vor dem Ansatz (K3) liegen flach auf und werden ganz in der Haut gezeichnet (2–4 mm,
  je Strähne ein Haar, halbe Deckung: Flaum).
- Schatten: eine dezente Grundtönung nach der Dichte (Haut unter dichtem Haar liegt im Schatten der Haare und ist von
  den Haarstümpfen getönt). Nach der Sichtprüfung (4.12.) bleibt die Haut fast ungetönt: Standard 10 %.

Ergebnis: Graustufenbild groesse² (Zeile 0 oben wie in Godot), 0 = Haut unverändert, 1 = Haarfarbe.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from ausgabe import naechste_punkte, raender_fuellen, raster_uv
from straehnen import ART_VORLAEUFER


class Kopfhaut:
    def __init__(self, st, zufall, groesse=4096, schatten=0.10, wurzel=0.85):
        self.st, self.z, self.G = st, zufall, groesse
        self.schatten, self.wurzel = schatten, wurzel
        self.f, self.kopf = st.f, st.kopf
        self.dreiecke = self.f.dreiecke()
        k = self.kopf
        V = k.V[k.tri[self.dreiecke]]
        self._A, self._B, self._C = V[:, 0], V[:, 1], V[:, 2]
        self._baum = cKDTree(V.mean(1))

    def uv(self, p, kandidaten=8):
        """UV der Haut (Pixel, Zeile 0 oben) an Punkten nahe der Kopfhaut."""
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

    def wurzeln(self, ueber=2):
        """Schäfte der echten Haare als Deckung (0 … 1), groesse²."""
        st, z, h = self.st, self.z, self.b_haar()
        je = h["dichte_je_cm2"] / h["dargestellt_je_cm2"]
        zahl = np.floor(je + z.random(len(st.wurzel))).astype(np.int64)
        # Vorläufer: je Strähne ein einzelnes feines Haar (mehrere parallel wirkten als grauer Strich, K6)
        zahl[st.art == ART_VORLAEUFER] = 1
        i = np.repeat(np.arange(len(st.wurzel)), zahl)
        n = st.normale[i]
        # Wurzeln der echten Haare um die Wurzel der Strähne (0,25 mm), in der Hautebene
        streu = z.normal(0.0, 0.00025, (len(i), 3))
        streu -= np.einsum("ij,ij->i", streu, n)[:, None] * n
        w = st.wurzel[i] + streu
        # Richtung des Austritts: erstes Stück der Strähne, in die Hautebene gelegt, je Haar leicht gedreht
        d = st.punkte[i, 1] - st.punkte[i, 0]
        d -= np.einsum("ij,ij->i", d, n)[:, None] * n
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        q = np.cross(n, d)
        a = np.radians(z.normal(0.0, 8.0, len(i)))
        d = d * np.cos(a)[:, None] + q * np.sin(a)[:, None]
        laenge = z.uniform(0.0006, 0.0015, len(i))
        # Vorläufer vor dem Ansatz: feine, kurze Haare, die flach auf der Haut liegen (keine Karte, K4); ganz in der
        # Haut gezeichnet, 2–4 mm lang
        vor = st.art[i] == ART_VORLAEUFER
        laenge[vor] = z.uniform(0.002, 0.004, vor.sum())
        e = w + d * laenge[:, None]
        uw, tw = self.uv(w)
        ue, te = self.uv(e)
        # über eine UV-Naht hinweg nicht zeichnen (Endpunkte auf verschiedenen Inseln liegen weit auseinander)
        px_je_m = np.linalg.norm(ue - uw, axis=1) / laenge
        gut = px_je_m < 3.0 * np.median(px_je_m)
        S = self.G * ueber
        bild = Image.new("L", (S, S), 0)
        zeichne = ImageDraw.Draw(bild)
        # Schaft 0,07 mm: bei 0,1 mm je Pixel (Überabtastung 2) eine Linie von 1 Pixel mit Deckung 0,7
        px_mm = float(np.median(px_je_m)) * ueber / 1000.0
        hell = int(round(255 * min(1.0, 0.07 * px_mm)))
        # Vorläufer sind Flaumhaar: dünner (etwa 0,03 mm) und heller als das Haar, halbe Deckung
        for (x0, y0), (x1, y1), v in zip(uw[gut] * ueber, ue[gut] * ueber, vor[gut]):
            zeichne.line([(float(x0), float(y0)), (float(x1), float(y1))], fill=hell // 2 if v else hell, width=1)
        a = np.asarray(bild, np.float32) / 255.0
        self.zahl_haare = int(gut.sum())
        return a.reshape(self.G, ueber, self.G, ueber).mean((1, 3))

    def b_haar(self):
        return self.st.b["haar"]

    def maske(self):
        f = self.f
        dichte, m = raster_uv(self.kopf, self.dreiecke, self.G, lambda p, n: f.dichte(p)[:, None])
        dichte, m = raender_fuellen(dichte, m, breite=32)
        grund = gaussian_filter(dichte[..., 0], 2.0)
        w = self.wurzeln()
        return np.clip(self.schatten * grund + self.wurzel * w, 0.0, 1.0)

    def speichere(self, pfad):
        a = self.maske()
        Image.fromarray(np.round(255 * a).astype(np.uint8), "L").save(pfad, optimize=True)
        return a
