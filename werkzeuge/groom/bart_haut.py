"""Stoppeln und Kurzbart im Hautmaterial (PERSONA Bart, B2): Maske im UV-Raum der Haut, keine Zusatzschicht.

Die Maske sagt je Hautpixel, wie stark die Bartfarbe der Figur in die Haut gemischt wird (haut_groom.gdshader,
bart_maske; die Farbe setzt das Material je Figur, die Maske gilt für alle Haarfarben). Gezeichnet wird jedes echte
Haar (dichte_je_cm2 × Dichte der Bartfelder, B1), kein gleichmäßiger Farbschleier:

- Schaft über der Haut: von der Wurzel in Wuchsrichtung (bart_felder.richtung), so lang, wie das Haar flach
  gesehen erscheint (Länge × cos Wuchswinkel), so breit wie das Haar (durchmesser). Je Haar streut die Länge
  (laengen.streuung) und die Richtung ein wenig.
- Schaft unter der Haut: Haar und Wurzelscheide liegen schräg in der Haut und scheinen durch (der bläuliche
  Schatten frisch rasierter Haut). Ein Stück von 1–1,5 mm hinter der Wurzel, schwach (haut.unter) und weich
  (Streuung in der Haut).
- Schatten: Längere Haare stehen ab, werfen Schatten auf die Haut und verdecken sie schräg gesehen. Weich um die
  Schäfte (haut.schatten, haut.schatten_weich), nicht als gleichmäßiger Schleier.
- Haare, die flach gezeichnet auf dem Lippenrot lägen, enden davor (haut.lippe_ueberhang).

Ergebnis: Graustufenbild groesse² (Zeile 0 oben wie in Godot), 0 = Haut unverändert, 1 = Bartfarbe.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

from ausgabe import raster_uv



class BartHaut:
    def __init__(self, felder, zufall, groesse=4096):
        self.f, self.z, self.G = felder, zufall, groesse
        self.kopf, self.b = felder.kopf, felder.b
        self.dreiecke = felder.dreiecke()
        self.zahl_haare = 0

    def haare(self):
        """Wurzel, Normale, Richtung in der Haut und sichtbare Länge (flach) jedes echten Haars."""
        f, z, h = self.f, self.z, self.b["haar"]
        p, n, t, w = self.kopf.abtasten(self.dreiecke, h["dichte_je_cm2"] * 1e4, z)
        behalten = z.random(len(p)) < f.dichte(p)
        p, n, self._t, self._w = p[behalten], n[behalten], t[behalten], w[behalten]
        d = f.richtung(p, n)
        # je Haar leicht gedreht (die Felder streuen über Zentimeter, die Haare einzeln)
        q = np.cross(n, d)
        a = np.radians(z.normal(0.0, 6.0, len(p)))
        d = d * np.cos(a)[:, None] + q * np.sin(a)[:, None]
        streu = self.b["laengen"].get("streuung", 0.2)
        laenge = f.laenge(p) * np.exp(z.normal(0.0, streu, len(p)))
        winkel = np.radians(f.wuchswinkel(p) + z.normal(0.0, 5.0, len(p)))
        sichtbar = laenge * np.cos(winkel)
        # unter Karten (Vollbart, B3) nur das erste Stück an der Wurzel; den Rest zeigen die Karten
        sichtbar = np.minimum(sichtbar, self.b.get("haut", {}).get("sichtbar_max", np.inf))
        # flach gezeichnet liegt ein Haar, das zum Mund wächst, auf dem Lippenrot; in Wahrheit steht es ab und endet
        # davor (oder hängt ein wenig über: haut.lippe_ueberhang). Solche Haare enden an der Lippe.
        ueberhang = self.b.get("haut", {}).get("lippe_ueberhang", 0.0)
        anteil = np.ones(len(p))
        for t in np.linspace(1.0, 0.0, 11)[:-1]:
            frei = f._abstand_lippe(p + d * (sichtbar * t)[:, None]) > -ueberhang
            anteil = np.where(~frei, t - 0.1, anteil)
        return p, n, d, sichtbar * np.clip(anteil, 0.0, 1.0)

    def _uv_strich(self, d):
        """UV (Pixel) der Wurzel und Versatz im UV für Vektoren d in der Hautebene: über die Abbildung des Dreiecks der
        Wurzel (nicht über den nächsten Hautpunkt am Ende, der in Falten an Lippe und Nase springen kann)."""
        k = self.kopf
        V = k.V[k.tri[self._t]]
        T = k.vt[k.tri_uv[self._t]]
        e1, e2 = V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]
        # d = a·e1 + b·e2 (kleinste Quadrate in der Ebene des Dreiecks)
        g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
        r1, r2 = (d * e1).sum(1), (d * e2).sum(1)
        det = np.maximum(g11 * g22 - g12 * g12, 1e-20)
        a, b = (g22 * r1 - g12 * r2) / det, (g11 * r2 - g12 * r1) / det
        duv = a[:, None] * (T[:, 1] - T[:, 0]) + b[:, None] * (T[:, 2] - T[:, 0])
        uv = k.uv_von(self._t, self._w)
        wurzel = np.stack([uv[:, 0], 1.0 - uv[:, 1]], 1) * self.G
        return wurzel, np.stack([duv[:, 0], -duv[:, 1]], 1) * self.G

    def _vor_der_lippe(self, uw, duv, sichtbar, schritte=16):
        """Haare enden auch im UV vor dem Lippenrot: Der Strich wird über das Dreieck der Wurzel gerade ins UV
        verlängert; an den stark gewölbten Lippen weicht das vom Strich auf der Haut ab. Raster der Lippe im UV, je
        Haar bis zum ersten Pixel darauf."""
        f, k = self.f, self.kopf
        ueberhang = self.b.get("haut", {}).get("lippe_ueberhang", 0.0)
        bm = f.merkmale
        c = k.V[k.tri].mean(1)
        nah = np.nonzero((np.abs(c[:, 0]) < 0.04) & (np.abs(c[:, 1] - bm["mund_y"]) < 0.03))[0]
        lippe, drin = raster_uv(k, nah, self.G, lambda p, n: (f._abstand_lippe(p) < -ueberhang)[:, None].astype(np.float32))
        lippe = (lippe[..., 0] > 0.5) & drin
        anteil = np.ones(len(uw))
        for t in np.linspace(1.0, 0.0, schritte + 1)[:-1]:
            q = uw + duv * (sichtbar * t)[:, None]
            x = np.clip(q[:, 0].astype(int), 0, self.G - 1)
            y = np.clip(q[:, 1].astype(int), 0, self.G - 1)
            anteil = np.where(lippe[y, x], t - 1.0 / schritte, anteil)
        return sichtbar * np.clip(anteil, 0.0, 1.0)

    def _striche(self, ua, ue, hell, breite, ueber):
        """Linien von ua nach ue (Pixel) als Deckung 0 … 1 im überabgetasteten Bild."""
        S = self.G * ueber
        bild = Image.new("L", (S, S), 0)
        zeichne = ImageDraw.Draw(bild)
        for (x0, y0), (x1, y1), v in zip(ua * ueber, ue * ueber, hell):
            zeichne.line([(float(x0), float(y0)), (float(x1), float(y1))], fill=int(v), width=breite)
        return np.asarray(bild, np.float32) / 255.0

    def maske(self, ueber=2):
        hb = self.b.get("haut", {})
        p, n, d, sichtbar = self.haare()
        self.zahl_haare = len(p)
        uw, duv = self._uv_strich(d)
        sichtbar = self._vor_der_lippe(uw, duv, sichtbar)
        # Pixel je mm (überabgetastet): Länge des Versatzes je Meter Richtung (d hat Länge 1)
        px_mm = float(np.median(np.linalg.norm(duv, axis=1))) * ueber / 1000.0
        # über der Haut: Schaft so breit wie das Haar (bei 0,12 mm je Pixel eine Linie von 1 Pixel, Deckung nach Breite)
        dm = 1000.0 * self.b["haar"]["durchmesser"]
        breite = max(1, int(round(dm * px_mm)))
        hell = np.full(len(p), 255.0 * min(1.0, dm * px_mm / breite))
        ueber_haut = self._striche(uw, uw + duv * sichtbar[:, None], hell, breite, ueber)
        # unter der Haut: hinter der Wurzel, schwach und in der Haut gestreut
        tief = self.z.uniform(*hb.get("unter_laenge", [0.001, 0.0015]), len(p))
        hell_u = np.full(len(p), 255.0 * hb.get("unter", 0.25))
        unter = self._striche(uw - duv * tief[:, None], uw, hell_u, max(1, int(round(0.2 * px_mm))), ueber)
        unter = gaussian_filter(unter, 1000.0 * hb.get("unter_weich", 0.00015) * px_mm)
        # Schatten der abstehenden Haare auf der Haut (und die Haare selbst, schräg gesehen): weich um die Schäfte,
        # nach haut.schatten; folgt den Haaren, kein gleichmäßiger Schleier
        schatten = hb.get("schatten", 0.0) * gaussian_filter(np.clip(ueber_haut, 0, 1),
                                                             1000.0 * hb.get("schatten_weich", 0.0003) * px_mm)
        a = 1.0 - (1.0 - np.clip(ueber_haut, 0, 1)) * (1.0 - np.clip(unter, 0, 1)) * (1.0 - np.clip(schatten, 0, 1))
        return a.reshape(self.G, ueber, self.G, ueber).mean((1, 3))

    def speichere(self, pfad):
        a = self.maske()
        Image.fromarray(np.round(255 * np.clip(a, 0, 1)).astype(np.uint8), "L").save(pfad, optimize=True)
        return a
