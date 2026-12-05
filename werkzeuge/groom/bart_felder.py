"""Felder des Barts im Gesicht (PERSONA Bart, B1): Bartlinie, Dichte, Länge, Wuchsrichtung, Wuchswinkel.

Gleiche Schnittstelle wie die Felder des Kopfhaars (felder.py): Funktionen beliebiger Orte auf der Haut, keine Werte
je Ecke. Die Bartfläche ist ein vorzeichenbehafteter Abstand zu glatten Linien aus Merkmalen des Gesichts:

- Außenlinie: unter der Nase (Oberkante des Schnurrbarts), an der Nasolabialfalte vorbei zum Mundwinkel, dann als
  Wangenlinie schräg hinauf unter das Jochbein bis an die Kotelette des Kopfhaars, vor dem Ohr hinab zum
  Kieferwinkel und als Halslinie unter dem Kiefer zur Kehle (etwa 3,5 cm unter dem Kinn).
- Lippen: der Lippenrand (Lippenrot) bleibt frei; der Bart reicht bis an den Rand.

Lage im Gesicht: Azimut φ und Höhe θ um einen Punkt im Unterkiefer (self.mitte, 2 cm hinter der Wange auf Höhe des
Mundes). Von dort ist das Gesicht unterhalb der Nase einschließlich der Unterseite des Kiefers sternförmig: Jeder
Hautort hat eine eigene Richtung (anders als um die Kopfmitte, wo Kinn und Unterseite des Kiefers in dieselbe
Richtung fallen).

Merkmale (aus den Zielen von MakeHuman, wie das Ohr in kopf.py): Lippen (Ziele für das Volumen der Ober- und
Unterlippe), Nase (Philtrum), Kinn (Ziel „Kinn vorstehend“), Kiefer (Ziel „Kieferknochen“).

Regionen (weiche Gewichte, Summe 1): schnurrbart, kinn, wangen, hals, kotelette.
"""
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from ausgabe import naechste_punkte
from felder import Rauschen, glatt, im_vieleck


# Haut für den Lippenrand (alle Häute von MakeHuman teilen das UV)
LIPPEN_HAUT = Path(__file__).resolve().parents[2] / "modelle" / "figuren" / "persona" / "haeute" / "young_caucasian_male.jpg"


class BartFelder:
    REGIONEN = ("schnurrbart", "kinn", "wangen", "hals", "kotelette")

    def __init__(self, kopf, beschreibung: dict, saat=17):
        self.kopf, self.b = kopf, beschreibung
        self.saat = saat
        self._merkmale()
        self._linien_bauen()
        bl = self.b["bartlinie"]
        self.unregelmaessig = bl["unregelmaessig"]
        self.r_ansatz_fein = Rauschen(saat + 1, 0.010)
        self.r_ansatz_grob = Rauschen(saat + 2, 0.025)
        self.r_verlauf = Rauschen(saat + 3, 0.02)
        self.r_laenge = Rauschen(saat + 4, 0.03)
        self.r_richtung = Rauschen(saat + 5, 0.02)
        self.r_flecken = Rauschen(saat + 6, 0.02)
        self.r_volumen = Rauschen(saat + 7, 0.03)

    # Merkmale des Gesichts ----------------------------------------------------------------------------------------
    def _ziel_ids(self, name, anteil=0.2):
        """Ecken, die ein Ziel von MakeHuman um mehr als anteil der größten Verschiebung bewegt."""
        mh = self.kopf.mh
        zeilen = [z.split() for z in (mh / "targets" / name).read_text().splitlines() if z and z[0].isdigit()]
        ids = np.array([int(z[0]) for z in zeilen])
        weg = np.linalg.norm(np.array([[float(x) for x in z[1:4]] for z in zeilen]), axis=1)
        return ids[weg > anteil * weg.max()]

    def _ziel(self, name, anteil=0.2):
        """Orte dieser Ecken am Grundkörper (m)."""
        return self.kopf.V[self._ziel_ids(name, anteil)]

    def _merkmale(self):
        k, m = self.kopf, self.kopf.merkmale
        oben = self._ziel("mouth/mouth-upperlip-volume-incr.target")
        unten = self._ziel("mouth/mouth-lowerlip-volume-incr.target")
        lippen = np.concatenate([oben, unten])
        philtrum = self._ziel("mouth/mouth-philtrum-volume-incr.target")
        kinn = self._ziel("chin/chin-prominent-incr.target")
        # Kieferwinkel (rechts): 3 cm unter dem Ohrläppchen, knapp vor der Ohrmitte (das Ziel "Kieferknochen" von
        # MakeHuman reicht nicht bis an den Winkel); x aus der Haut
        mund_y = float(0.5 * (oben[:, 1].min() + unten[:, 1].max()))
        self.merkmale = {
            "nase_unten_y": float(philtrum[:, 1].max()),
            "mund_y": mund_y,
            "mundwinkel_x": float(np.abs(lippen[:, 0]).max()),
            "oberlippe_y": float(oben[:, 1].max()),
            "unterlippe_y": float(unten[:, 1].min()),
            "kinn_unten_y": float(kinn[:, 1].min()),
            "kinn_z": float(kinn[:, 2].max()),
            "kieferwinkel": None,
        }
        self._lippen = lippen
        # Mitte der Lage: im Unterkiefer, auf Höhe des Mundes, 2 cm vor der Ohrmitte
        self.mitte = np.array([0.0, mund_y - 0.005, float(m["ohr_mitte"][2]) + 0.02])
        # dicht abgetastete Haut des Untergesichts und Halses (Hilfe für Stützpunkte und Strahlen), 200 je cm²
        c = k.V[k.tri].mean(1)
        # nur Haut, nicht der Mundinnenraum (gehört ebenfalls zur Gruppe body, eigene UV-Insel)
        self._insel = ~k.mund_innen(mund_y, float(lippen[:, 2].max()))
        # ohne die Ohrmuscheln (Ziel "Ohren abstehend" wie in kopf.py): kein Bart darauf, und die Projektion der
        # Linie vor dem Ohr sprang sonst auf das Ohrläppchen
        ohr = np.zeros(len(k.V), bool)
        for seite in ("r", "l"):
            ohr[self._ziel_ids(f"ears/{seite}-ear-flap-incr.target", 0.05)] = True
        self._insel &= ~ohr[k.tri].any(1)
        nah = (c[:, 1] > self.merkmale["kinn_unten_y"] - 0.09) & (c[:, 1] < m["brauen_y"]) & \
              (c[:, 2] > m["ohr_mitte"][2] - 0.05) & self._insel
        nah &= (np.abs(c[:, 0]) < 0.08) & (c[:, 1] > self.merkmale["kinn_unten_y"] - 0.07)
        self._haut_p, _, _, _ = k.abtasten(np.nonzero(nah)[0], 2e6, np.random.default_rng(self.saat))
        # Dreiecke für die genaue Projektion auf die Haut (nächster Punkt, nicht Strahl: die Strahlen mitteln über
        # Abtastpunkte und machten die geglätteten Linien wieder zackig)
        V = k.V[k.tri[np.nonzero(nah)[0]]]
        self._A, self._B, self._C = V[:, 0], V[:, 1], V[:, 2]
        self._dreieck_baum = cKDTree(V.mean(1))
        self.merkmale["kieferwinkel"] = self._seite(m["ohr_unten_y"] - 0.03, m["ohr_mitte"][2] + 0.005)

    def lage(self, p):
        d = np.asarray(p) - self.mitte
        phi = np.degrees(np.arctan2(d[..., 0], d[..., 2]))
        theta = np.degrees(np.arctan2(d[..., 1], np.hypot(d[..., 0], d[..., 2])))
        return phi, theta

    def _auf_haut(self, p):
        """Punkt der Haut in Richtung p von der Mitte aus (Strahl gegen die abgetasteten Hautorte, äußerster
        Treffer)."""
        r = np.asarray(p) - self.mitte
        r = r / np.linalg.norm(r, axis=1, keepdims=True)
        q = self._haut_p - self.mitte
        qn = q / np.linalg.norm(q, axis=1, keepdims=True)
        aus = []
        for u in r:
            kk = np.argpartition(-(qn @ u), 10)[:10]
            aus.append(self.mitte + u * np.linalg.norm(q[kk], axis=1).mean())
        return np.array(aus)

    def _auf_haut_nah(self, p, kandidaten=8):
        """Nächster Punkt auf den Hautdreiecken (glatt: eine glatte Linie bleibt glatt)."""
        p = np.asarray(p)
        _, kand = self._dreieck_baum.query(p, k=kandidaten)
        beste = np.full(len(p), np.inf)
        aus = p.copy()
        for j in range(kandidaten):
            t = kand[:, j]
            Q, _ = naechste_punkte(self._A[t], self._B[t], self._C[t], p)
            d = np.linalg.norm(Q - p, axis=1)
            m = d < beste
            beste[m], aus[m] = d[m], Q[m]
        return aus

    def _vorn(self, x, y):
        """Hautpunkt vorn an Breite x (rechts negativ) und Höhe y: unter den Orten der vorderen Fläche (bis 3 mm hinter
        der vordersten) der nächste in (x, y). Nicht einfach der vorderste: Wo sich die Haut wegdreht (Unterkante der
        Unterlippe), läge er bis 1,5 mm höher."""
        H = self._haut_p
        a = np.hypot(H[:, 0] - x, H[:, 1] - y)
        nah = a < 0.0015
        H, a = H[nah], a[nah]
        vorn = H[:, 2] > H[:, 2].max() - 0.003
        return H[vorn][np.argmin(a[vorn])]

    def _seite(self, y, z):
        """Hautpunkt der rechten Seite auf Höhe y und Tiefe z (der nächste auf der äußeren Fläche)."""
        H = self._haut_p[self._haut_p[:, 0] < -0.01]
        a = np.hypot(H[:, 1] - y, H[:, 2] - z)
        nah = a < 0.0015
        H, a = H[nah], a[nah]
        aussen = H[:, 0] < H[:, 0].min() + 0.003
        return H[aussen][np.argmin(a[aussen])]

    def _unten(self, x, z):
        """Hautpunkt an der Unterseite von Kiefer und Kinn an Breite x und Tiefe z (der unterste über dem Hals:
        der Strahl von unten trifft die Unterseite, nicht die Brust)."""
        H = self._haut_p
        nah = H[(np.hypot(H[:, 0] - x, H[:, 2] - z) < 0.0015) & (H[:, 1] < self.merkmale["mund_y"])]
        return nah[np.argmin(nah[:, 1])]

    # Linien -------------------------------------------------------------------------------------------------------
    @staticmethod
    def _glaetten(P, schritt=0.0005, sigma=4.0, geschlossen=False):
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        t = np.arange(0, s[-1], schritt)
        L = np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1)
        r = int(3 * sigma)
        ker = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
        ker /= ker.sum()
        Lp = np.concatenate([L[-r:], L, L[:r]]) if geschlossen else \
            np.concatenate([np.repeat(L[:1], r, 0), L, np.repeat(L[-1:], r, 0)])
        return np.stack([np.convolve(Lp[:, i], ker, "valid") for i in range(3)], 1)

    def _linien_bauen(self):
        k, m, bm, bl = self.kopf, self.kopf.merkmale, self.merkmale, self.b["bartlinie"]
        nase_y, mund_x = bm["nase_unten_y"], bm["mundwinkel_x"]
        kw = bm["kieferwinkel"]
        oy, oz = m["ohr_mitte"][1], m["ohr_mitte"][2]
        ohr_vorn = oz + m["ohr_halb"][1] + 0.005
        # Unterkante der Kotelette des Kopfhaars (felder.py: von 2,5 cm vor dem Ohr, 4 mm über der Ohrmitte, schräg
        # zurück bis 6 mm vor dem Ohr auf Höhe der Ohrmitte). Der Bart überlappt sie auf ganzer Breite um
        # kotelette_ueberlappung, damit kein Spalt bleibt.
        ue = bl["kotelette_ueberlappung"]
        sn = nase_y - bl["schnurrbart_unter_nase"]
        wange_mw = bm["oberlippe_y"] + bl["wange_ueber_mundwinkel"]
        wange_mitte = kw[1] + bl["wange_mitte_ueber_kiefer"]
        hals_kinn = bm["kinn_unten_y"] - bl["hals_unter_kinn"]
        punkte = [
            self._vorn(0.0, sn),
            self._vorn(-0.008, sn + 0.0005),
            self._vorn(-0.016, sn - 0.001),                       # unter dem Nasenflügel
            self._vorn(-(mund_x + 0.004), bm["oberlippe_y"] + 0.006),   # an der Nasolabialfalte hinab
            self._vorn(-(mund_x + 0.012), wange_mw),              # über dem Mundwinkel auf die Wange
            self._seite(wange_mitte, oz + 0.075),                 # Wangenlinie schräg hinauf
            self._seite(oy - 0.004 - bl["wange_unter_jochbein"], ohr_vorn + 0.034),   # vor die Kotelette
            self._seite(oy + 0.004 + ue, ohr_vorn + 0.029),       # an ihrer Vorderkante hinauf
            self._seite(oy + ue, ohr_vorn + bl["vor_dem_ohr"]),   # über ihre Unterkante zurück bis vor das Ohr
            self._seite(oy - 0.012, ohr_vorn + bl["vor_dem_ohr"]),   # vor dem Ohr hinab
            self._seite(m["ohr_unten_y"] - 0.006, ohr_vorn + bl["vor_dem_ohr"] + 0.002),   # vor dem Ohrläppchen
            self._seite(kw[1] + 0.012, kw[2] - 0.006),           # unter dem Ohrläppchen hinter den Kieferwinkel
        ]
        # Halslinie: vom Hals unter dem Kieferwinkel unter dem Kiefer entlang zur Kehle (hals_unter_kinn unter dem
        # Kinn); Strahlen von der Mitte schräg nach unten treffen die Unterseite des Kiefers bzw. den Hals
        a = kw + np.array([0.004, -bl["hals_unter_kieferwinkel"], -0.004])
        e = np.array([0.0, hals_kinn, bm["kinn_z"] - 0.06])
        for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            q = a + (e - a) * t
            q[0] = a[0] * np.cos(0.5 * np.pi * t)                  # zur Mitte im Bogen
            punkte.append(self._auf_haut(q[None])[0])
        P = np.array(punkte)
        P[0, 0] = P[-1, 0] = 0.0        # Enden genau in der Mitte
        self.stuetzen = P
        # als geschlossene Linie glätten (rechte Hälfte und ihr Spiegelbild): so laufen die Enden ohne Knick und
        # Sprung über die Mitte
        voll = np.concatenate([P[::-1] * np.array([-1.0, 1.0, 1.0]), P[1:-1]])
        L = self._glaetten(np.concatenate([voll, voll[:1]]), sigma=5.0, geschlossen=True)
        L = self._auf_haut_nah(L)
        self.linie_fein = L
        self.linie_baum = cKDTree(self.linie_fein)
        phi, theta = self.lage(self.linie_fein)
        self._bartseite = np.stack([phi, theta], 1)

        # Lippenrand: Grenze des Lippenrots in der Hauttextur (die Ziele für das Lippenvolumen bewegen auch Haut
        # unter der Unterlippe und sind als Grenze zu groß und zackig)
        R = self._lippenrand(bl["lippenrand"])
        L = self._glaetten(np.concatenate([R, R[:1]]), schritt=0.0003, sigma=3.0, geschlossen=True)
        self.lippe_fein = self._auf_haut_nah(L)
        # Abstand zum Lippenrand in der Ansicht von vorn (x, y), wie das Lippenrot bestimmt wurde: In der Falte des
        # Mundwinkels liegt sichtbare Haut mehrere mm hinter dem Ring, im Raum gemessen läge sie außerhalb
        self.lippe_baum = cKDTree(self.lippe_fein[:, :2])
        self._lippen_z = float(self._lippen[:, 2].max())

    def _lippenrand(self, rand, schritt_grad=1.5):
        """Rand des Lippenrots als Ring von Hautpunkten (vorn, um den Mund). Alle Häute von MakeHuman teilen das UV;
        die Lippen sind in jeder rot abgesetzt. Rötung R − (G + B)/2 je Hautort aus der Textur, gemittelt in einem
        Raster von 0,25 mm in (x, y), geglättet; Schwelle mittig zwischen Haut (1–2 cm um den Mund) und Lippe (Kern
        der Lippenziele). Je Richtung um die Mundmitte von außen nach innen bis zum ersten Lippenrot (der dunkle
        Mundspalt in der Mitte stört so nicht), dann rand (m) nach außen."""
        from PIL import Image
        from scipy.ndimage import gaussian_filter
        k, bm = self.kopf, self.merkmale
        bild = np.asarray(Image.open(LIPPEN_HAUT).convert("RGB"), np.float32) / 255.0
        H, W = bild.shape[:2]
        c = k.V[k.tri].mean(1)
        lz = float(self._lippen[:, 2].max())
        d = np.nonzero((np.abs(c[:, 0]) < 0.045) & (np.abs(c[:, 1] - bm["mund_y"]) < 0.035) & (c[:, 2] > lz - 0.035) &
                       self._insel)[0]
        p, _, t, w = k.abtasten(d, 4e6, np.random.default_rng(self.saat + 9))
        uv = k.uv_von(t, w)
        px = np.clip((uv[:, 0] * W).astype(int), 0, W - 1)
        py = np.clip(((1.0 - uv[:, 1]) * H).astype(int), 0, H - 1)
        f = bild[py, px]
        rot = f[:, 0] - 0.5 * (f[:, 1] + f[:, 2])
        # vorderste Fläche je Rasterzelle (Haut, nicht die Innenseite der Lippe dahinter)
        zelle = 0.00025
        x0, y0 = -0.045, bm["mund_y"] - 0.035
        n = int(round(0.09 / zelle)), int(round(0.07 / zelle))
        ix = np.clip(((p[:, 0] - x0) / zelle).astype(int), 0, n[0] - 1)
        iy = np.clip(((p[:, 1] - y0) / zelle).astype(int), 0, n[1] - 1)
        z_max = np.full(n, -np.inf)
        np.maximum.at(z_max, (ix, iy), p[:, 2])
        vorn = p[:, 2] > z_max[ix, iy] - 0.003
        summe, zahl = np.zeros(n), np.zeros(n)
        np.add.at(summe, (ix[vorn], iy[vorn]), rot[vorn])
        np.add.at(zahl, (ix[vorn], iy[vorn]), 1.0)
        g = gaussian_filter(summe, 2.0) / np.maximum(gaussian_filter(zahl, 2.0), 1e-9)
        # Schwelle
        kern = self._ziel("mouth/mouth-upperlip-volume-incr.target", 0.6)
        r_lippe = np.median(g[((kern[:, 0] - x0) / zelle).astype(int), ((kern[:, 1] - y0) / zelle).astype(int)])
        abst = np.hypot(p[:, 0] / 1.6, p[:, 1] - bm["mund_y"])
        r_haut = np.median(rot[vorn & (abst > 0.02) & (abst < 0.03)])
        schwelle = 0.5 * (r_lippe + r_haut)
        self.lippe_schwelle = (float(r_haut), float(r_lippe))
        ring = []
        self._lippen_feld = (g, x0, y0, zelle, schwelle)
        # Start auf einer Ellipse um den Mund (Mundwinkel + 8 mm, 1,6 cm hoch): weiter außen liegen die rötlichen
        # Nasenlöcher
        ax, ay = bm["mundwinkel_x"] + 0.008, 0.016
        for a in np.radians(np.arange(0.0, 360.0, schritt_grad)):
            u = np.array([np.cos(a), np.sin(a)])
            r0 = 1.0 / np.hypot(u[0] / ax, u[1] / ay)
            for r in np.arange(r0, 0.002, -zelle):
                x, y = u[0] * r, bm["mund_y"] + u[1] * r
                if g[int((x - x0) / zelle), int((y - y0) / zelle)] > schwelle:
                    break
            # Mundwinkel: 1,5 mm mehr Rand (die Falte im Winkel bleibt frei; die Glättung rundet die Spitze ab)
            winkel = min(abs(a), abs(a - np.pi), abs(a - 2 * np.pi))
            ring.append(r + rand + 0.0015 * np.exp(-(winkel / np.radians(12.0)) ** 2))
        ring = np.array(ring)
        # über die Richtung nur leicht glätten (zyklisch): stärker rundete es die Mundwinkel ab; die Zacken der
        # Abtastung glättet danach die Linie (_glaetten)
        ker = np.exp(-0.5 * (np.arange(-4, 5) / 1.0) ** 2)
        ker /= ker.sum()
        ring = np.convolve(np.concatenate([ring[-4:], ring, ring[:4]]), ker, "valid")
        aa = np.radians(np.arange(0.0, 360.0, schritt_grad))
        return np.array([self._vorn(np.cos(a) * r, bm["mund_y"] + np.sin(a) * r) for a, r in zip(aa, ring)])

    # Bartlinie ----------------------------------------------------------------------------------------------------
    REICHWEITE = 0.11   # Lage um die Mitte gilt nur für das Gesicht: Schultern liegen im selben Winkel, aber weiter weg

    def _abstand_aussen(self, p):
        d, _ = self.linie_baum.query(p)
        phi, theta = self.lage(p)
        drin = im_vieleck(self._bartseite, phi, theta) & (np.linalg.norm(p - self.mitte, axis=1) < self.REICHWEITE)
        return np.where(drin, 1.0, -1.0) * d

    def _abstand_lippe(self, p):
        """Abstand zum Lippenrand in (x, y), innen negativ; nur vorn am Mund (weiter hinten liegt keine Lippe)."""
        p = np.asarray(p)
        d, _ = self.lippe_baum.query(p[:, :2])
        innen = im_vieleck(self.lippe_fein[:, :2], p[:, 0], p[:, 1]) & (p[:, 2] > self._lippen_z - 0.03)
        return np.where(innen, -1.0, 1.0) * d

    def ansatz(self, p):
        """Vorzeichenbehafteter Abstand (m) zur Bartlinie: > 0 im Bart, < 0 außerhalb (auch auf den Lippen)."""
        p = np.asarray(p)
        a = self._abstand_aussen(p)
        u = self.unregelmaessig * (0.25 * self.r_ansatz_fein(p) + 0.45 * self.r_ansatz_grob(p))
        # der Lippenrand ist scharf (keine Unregelmäßigkeit)
        return np.minimum(a + u, self._abstand_lippe(p))

    def dreiecke(self, rand=0.02):
        k, m, bm = self.kopf, self.kopf.merkmale, self.merkmale
        c = k.V[k.tri].mean(1)
        d = np.nonzero((c[:, 1] > bm["kinn_unten_y"] - 0.09) & (c[:, 1] < m["ohr_mitte"][1] + 0.02) &
                       (c[:, 2] > m["ohr_mitte"][2] - 0.04) & self._insel)[0]
        s = self.ansatz(k.V[k.tri[d]].reshape(-1, 3)).reshape(-1, 3).max(1)
        return d[s > -rand]

    def _verlauf_breite(self, p):
        """Breite des Verlaufs: an der Wange weich, am Hals breiter, unter der Nase und am Lippenrand scharf."""
        bl = self.b["bartlinie"]
        g = self.regionen(p)
        t = 0.5 + 0.5 * np.clip(self.r_verlauf(p), -1, 1)

        def mix(w):
            return w[0] + (w[1] - w[0]) * t
        # an der Kotelette halb so breit (wie beim Kopfhaar: dort schließt der Bart an die Kotelette an)
        aussen = (g[:, 0] * mix(bl["verlauf_schnurrbart"]) + (g[:, 1] + g[:, 2]) * mix(bl["verlauf_wange"]) +
                  g[:, 3] * mix(bl["verlauf_hals"]) + g[:, 4] * 0.5 * mix(bl["verlauf_wange"]))
        dl, _ = self.lippe_baum.query(np.asarray(p)[:, :2])
        da, _ = self.linie_baum.query(p)
        an_lippe = dl < da
        return np.where(an_lippe, mix(bl["verlauf_lippe"]), aussen)

    def dichte(self, p):
        """Anteil von dichte_je_cm2 (0 … 1): Verlauf an der Linie, Dichte je Region, Flecken auf den Wangen und die
        dünneren Stellen unter den Mundwinkeln und neben dem Kinnbart."""
        p = np.asarray(p)
        d = self.b["dichte"]
        bm = self.merkmale
        g = self.regionen(p)
        v = g @ np.array([d[n] for n in self.REGIONEN])
        v = v * (1.0 - d["flecken"] * g[:, 2] * np.clip(0.5 + 0.7 * self.r_flecken(p), 0, 1))
        # unter den Mundwinkeln (Verbindung von Schnurrbart und Kinn) und neben dem Kinnbart unter der Unterlippe
        x, y = np.abs(p[:, 0]), p[:, 1]
        mw = np.exp(-0.5 * (((x - bm["mundwinkel_x"] - 0.002) / 0.006) ** 2 + ((y - bm["mund_y"] + 0.008) / 0.008) ** 2))
        ul = np.exp(-0.5 * (((x - 0.012) / 0.005) ** 2 + ((y - bm["unterlippe_y"] + 0.007) / 0.004) ** 2))
        v = v * (1.0 - d["mundwinkel_luecke"] * mw) * (1.0 - d["unterlippe_luecke"] * ul)
        return glatt(0.0, self._verlauf_breite(p), self.ansatz(p)) * v

    def im_verlauf(self, p):
        return 1.0 - glatt(0.0, self._verlauf_breite(p) * 1.3, self.ansatz(p))

    # Regionen -----------------------------------------------------------------------------------------------------
    def regionen(self, p):
        """Weiche Gewichte (M × 5): schnurrbart, kinn, wangen, hals, kotelette."""
        p = np.asarray(p)
        m, bm = self.kopf.merkmale, self.merkmale
        x, y = np.abs(p[:, 0]), p[:, 1]
        kw = bm["kieferwinkel"]
        # Hals: Unterseite von Kiefer und Kinn (Normale nach unten) und darunter
        # Hals: unter der Kante des Unterkiefers (von der Kinnspitze vorn zum Kieferwinkel an der Seite ansteigend).
        # Nicht über die Normale: Auch die Unterseite der Unterlippe und Falten am Kinn zeigen nach unten.
        kante = bm["kinn_unten_y"] + (kw[1] - bm["kinn_unten_y"]) * np.clip(x / abs(kw[0]), 0, 1) ** 1.5
        hals = 1.0 - glatt(kante - 0.012, kante + 0.002, y)
        # vorn: innerhalb der Kinnbreite
        vorn = 1.0 - glatt(bm["mundwinkel_x"] + 0.004, bm["mundwinkel_x"] + 0.016, x)
        schnurr = vorn * glatt(bm["mund_y"] - 0.002, bm["mund_y"] + 0.003, y)
        kinn = vorn * (1.0 - glatt(bm["mund_y"] - 0.002, bm["mund_y"] + 0.003, y))
        seite = 1.0 - vorn
        kot = seite * glatt(m["ohr_mitte"][1] - 0.03, m["ohr_mitte"][1] - 0.01, y) * \
            glatt(0.04, 0.06, np.abs(p[:, 0]))
        wangen = seite * (1.0 - kot)
        g = np.stack([schnurr, kinn, wangen, np.zeros_like(y), kot], 1) * (1.0 - hals[:, None])
        g[:, 3] = hals
        return g / np.maximum(g.sum(1, keepdims=True), 1e-9)

    # Länge, Richtung, Wuchswinkel ---------------------------------------------------------------------------------
    def laenge(self, p):
        L = self.b["laengen"]
        g = self.regionen(p)
        t = 0.5 + 0.5 * np.clip(self.r_laenge(p), -1, 1)
        lo = np.array([L[n][0] for n in self.REGIONEN])
        hi = np.array([L[n][1] for n in self.REGIONEN])
        L_ = (g @ lo + (g @ (hi - lo)) * t) * (1.0 - 0.5 * self.im_verlauf(p))
        # Schnurrbart: hängt höchstens laengen.ueber_lippe über den Lippenrand (sonst stößt er an die Unterlippe und
        # wird von ihr abgeknickt, B3)
        grenze = np.maximum(self._abstand_lippe(p), 0.0) + L.get("ueber_lippe", 0.003)
        return L_ * (1.0 - g[:, 0]) + np.minimum(L_, grenze) * g[:, 0]

    @staticmethod
    def _tangential(v, n):
        v = v - (v * n).sum(1, keepdims=True) * n
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)

    def richtung(self, p, n):
        """Wuchsrichtung in der Hautebene: Schnurrbart nach unten und zur Seite (in der Mitte senkrecht, außen
        schräg), Kinn nach unten, Wangen nach unten und leicht nach vorn, Kotelette nach unten, Hals nach oben zum
        Kinn (zum_kinn) oder nach unten."""
        p, n = np.asarray(p), np.asarray(n)
        bm = self.merkmale
        g = self.regionen(p)
        sx = np.sign(p[:, 0])
        aussen = np.clip(np.abs(p[:, 0]) / bm["mundwinkel_x"], 0, 1)
        eins = np.ones(len(p))
        null = np.zeros(len(p))
        schnurr = np.stack([sx * (0.25 + 0.9 * aussen), -eins, null], 1)
        # Kinn nach unten, außen etwas zur Seite (sonst laufen die Haare unter dem Kinn zu einer Spitze zusammen)
        kinn = np.stack([sx * (0.1 + 0.5 * aussen), -eins, 0.05 * eins], 1)
        wangen = np.stack([null, -eins, 0.3 * eins], 1)
        kot = np.stack([null, -eins, 0.05 * eins], 1)
        if self.b["richtung"]["hals"] == "zum_kinn":
            # zur Kinnspitze hin (auf der Unterseite nach vorn, am Hals nach oben)
            ziel = np.array([0.0, bm["kinn_unten_y"], bm["kinn_z"]])
            hals = ziel - p
            hals[:, 0] *= 0.5
        else:
            hals = np.stack([null, -eins, null], 1)
        v = np.zeros_like(p)
        for i, z in enumerate((schnurr, kinn, wangen, hals, kot)):
            v += g[:, i:i + 1] * self._tangential(z, n)
        v = self._tangential(v, n)
        w = np.radians(self.b["richtung"]["streuung"]) * self.r_richtung(p)
        q = np.cross(n, v)
        return v * np.cos(w)[:, None] + q * np.sin(w)[:, None]

    def wuchswinkel(self, p):
        ww = self.b["richtung"]["wuchswinkel"]
        return self.regionen(p) @ np.array([ww[n] for n in self.REGIONEN], np.float64)

    # Für Strähnen und Karten (B3, wie K3/K4 beim Kopfhaar) ----------------------------------------------------------
    def volumen(self, p):
        """Angestrebter Abstand der äußeren Haare von der Haut (m) je Region (volumen.abstand)."""
        A = self.b["volumen"]["abstand"]
        g = self.regionen(p)
        lo = np.array([A[n][0] for n in self.REGIONEN])
        hi = np.array([A[n][1] for n in self.REGIONEN])
        t = 0.5 + 0.5 * np.clip(self.r_volumen(p), -1, 1)
        return (g @ lo + (g @ (hi - lo)) * t) * (1.0 - 0.6 * self.im_verlauf(p))

    def vorlaeufer_erlaubt(self, p):
        """Vorläufer vor der Bartlinie nur außen (Wange, Hals), nicht auf dem Lippenrot: mindestens 2 mm davon."""
        return glatt(0.002, 0.004, self._abstand_lippe(p))

    def wirbel_anteil(self, p):
        """Kein Wirbel im Bart."""
        return np.zeros(len(p))

    def gestrichen(self):
        """Kein gestrichenes Haar an einer Stirnlinie."""
        return False
