"""Karten aus den Strähnen (PERSONA Haar, K4): Büschelkarten entlang der Strähnen, Texturen aus echten Haaren gebacken.

1. Bündeln: Die Haare jedes Büschels (K3) werden nach Wurzel und Mitte in Gruppen zu etwa haare_je_karte dargestellten
   Haaren geteilt (k-Means je Büschel). Vorläufer und abstehende Haare bekommen je eine eigene, schmale Karte.
2. Karte: Mittelkurve = Mittel der Haare an gleicher Stelle; die Karte liegt flach zur Haut (quer = Faser × Normale
   der Haut), so breit wie die Haare quer gestreut sind (95. Perzentil, geglättet), zur Spitze hin so schmal, wie die
   Haare zusammenlaufen. 4–9 Glieder je nach Länge.
3. Kacheln: Die Karten werden nach Länge, Haarzahl, Breite und Zusammenlauf in KACHELN Gruppen geteilt; je Gruppe wird
   die Karte nahe der Mitte als Vorbild gebacken: Jedes ihrer dargestellten Haare wird zu dichte / dargestellt echten
   Haaren (Durchmesser aus der Beschreibung, zur Spitze verjüngt), in der Lage, die sie in der Karte haben (quer und
   längs). Tiefer liegende Haare werden zuerst und dunkler gezeichnet. Jede Karte nimmt die Kachel ihrer Gruppe, zur
   Hälfte gespiegelt.
4. Atlas im Format des bestehenden Haarshaders (szenen/figuren/haar_karten.gdshader):
     <name>_farbe.png  RGB Helligkeit (Grau, das Material färbt), A Deckung
     <name>_daten.png  R Neigung der Faser in der Karte (0,5 gerade), G 0,5, B Wurzel 0 … Spitze 1, A Zufall je Haar
   Daten je Ecke (CUSTOM0): x Stelle 0 Wurzel … 1 Spitze, y Büschel (Ton je Strähne im Shader), z Lage (0 an der
   Haut … 1 außen), w 1 + Tiefe im Haar (Selbstverschattung).
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy.cluster.vq import kmeans2
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

from ausgabe import Stueck
from straehnen import ART_ABSTEHEND, ART_NORMAL, UEBERHANG

ATLAS = 4096
KACHEL_B, KACHEL_H = 128, 1024
SPALTEN, REIHEN = ATLAS // KACHEL_B, ATLAS // KACHEL_H
KACHELN = SPALTEN * REIHEN
RAND_X, RAND_Y = 2, 8               # Pixel ohne Haar am Rand der Kachel (Filter und Mipmaps)
UEBER = 2                           # Überabtastung beim Backen


def _glaetten(x, mal=2):
    for _ in range(mal):
        y = x.copy()
        y[1:-1] = 0.25 * x[:-2] + 0.5 * x[1:-1] + 0.25 * x[2:]
        x = y
    return x


class Karten:
    def __init__(self, st, zufall, haare_je_karte=7):
        self.st, self.z = st, zufall
        self.b = st.b
        self._buendeln(haare_je_karte)
        self._formen()
        self._gruppieren()

    # 1. Bündeln ---------------------------------------------------------------------------------------------------
    def _buendeln(self, je):
        st, z = self.st, self.z
        P = st.punkte
        K = P.shape[1]
        gruppen = []
        normal = st.art == ART_NORMAL
        # abstehende Haare je eine schmale Karte; Vorläufer vor dem Ansatz sind feine, kurze Haare, die flach auf der
        # Haut liegen: Sie gehören in die Kopfhaut (kopfhaut.py), als Karten wären sie dicke Striche auf der Stirn
        for i in np.nonzero(st.art == ART_ABSTEHEND)[0]:
            gruppen.append(np.array([i]))
        idx = np.nonzero(normal)[0]
        reihe = np.argsort(st.bueschel[idx], kind="stable")
        idx = idx[reihe]
        grenzen = np.nonzero(np.diff(st.bueschel[idx]))[0] + 1
        for g in np.split(idx, grenzen):
            k = max(1, int(round(len(g) / je)))
            if k == 1:
                gruppen.append(g)
                continue
            merkmal = np.concatenate([P[g, 0], P[g, K // 2]], 1)
            _, lab = kmeans2(merkmal, k, minit="++", seed=z, iter=20)
            for j in range(k):
                m = g[lab == j]
                if len(m):
                    gruppen.append(m)
        self.mitglieder = gruppen

    # 2. Form der Karten ---------------------------------------------------------------------------------------------
    def _formen(self):
        st = self.st
        P = st.punkte
        K = P.shape[1]
        breite_haar = st.breite()
        self.mitte, self.quer, self.halb, self.laenge, self.normale = [], [], [], [], []
        self.zahl = np.array([len(m) for m in self.mitglieder])
        for m in self.mitglieder:
            C = P[m].mean(0)
            _, sn, _ = st.haut(C)
            d = np.gradient(C, axis=0)
            d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
            q = np.cross(d, sn)
            q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
            seitlich = np.einsum("hkj,kj->hk", P[m] - C[None], q)                 # Haare × Punkte
            b = np.percentile(np.abs(seitlich), 95, axis=0) if len(m) > 2 else np.abs(seitlich).max(0)
            b = _glaetten(b + 0.6 * breite_haar[m].max(0) + 0.0002)
            self.mitte.append(C)
            self.quer.append(q)
            self.halb.append(np.maximum(b, 0.0004))
            self.normale.append(np.cross(q, d))
            self.laenge.append(float(st.laenge[m].mean()))
        self.laenge = np.array(self.laenge)
        self.halb_mittel = np.array([h.mean() for h in self.halb])
        self.zusammen = np.array([h[-1] / h[0] for h in self.halb])
        self.anzahl = len(self.mitglieder)

    # 3. Gruppen für die Kacheln -------------------------------------------------------------------------------------
    def _gruppieren(self):
        f = np.stack([np.log(self.laenge), np.log(self.zahl), np.log(self.halb_mittel), self.zusammen], 1)
        f = (f - f.mean(0)) / np.maximum(f.std(0), 1e-9)
        mitte, lab = kmeans2(f, KACHELN, minit="++", seed=self.z, iter=30)
        # leere Gruppen bekommen keine Kachel; jede Karte zur nächsten belegten Gruppe
        belegt = np.unique(lab)
        _, j = cKDTree(mitte[belegt]).query(f)
        self.kachel = j                                         # Nummer der Kachel (0 … belegt − 1)
        self.vorbild = np.array([np.nonzero(j == k)[0][np.argmin(np.linalg.norm(f[j == k] - mitte[belegt[k]], axis=1))]
                                 for k in range(len(belegt))])
        self.spiegel = self.z.random(self.anzahl) < 0.5

    # 4. Backen ------------------------------------------------------------------------------------------------------
    def backen(self):
        """Gibt (farbe, daten) als uint8-Bilder ATLAS × ATLAS × 4 zurück."""
        farbe = np.zeros((ATLAS, ATLAS, 4), np.uint8)
        daten = np.zeros((ATLAS, ATLAS, 4), np.uint8)
        daten[..., 0] = daten[..., 1] = 128
        for k, c in enumerate(self.vorbild):
            fk, dk = self._kachel(c)
            x0, y0 = (k % SPALTEN) * KACHEL_B, (k // SPALTEN) * KACHEL_H
            farbe[y0:y0 + KACHEL_H, x0:x0 + KACHEL_B] = fk
            daten[y0:y0 + KACHEL_H, x0:x0 + KACHEL_B] = dk
        return farbe, daten

    def _kachel(self, c):
        st, z, h = self.st, self.z, self.b["haar"]
        m = self.mitglieder[c]
        C, q, b, n = self.mitte[c], self.quer[c], self.halb[c], self.normale[c]
        K = C.shape[0]
        L = self.laenge[c]
        W, H = KACHEL_B * UEBER, KACHEL_H * UEBER
        u_karte = np.linspace(0.0, 1.0, K)
        # Bilder: Helligkeit, Neigung, Stelle, Zufall (vormultipliziert mit der Deckung) und Deckung
        ebenen = [Image.new("L", (W, H), 0) for _ in range(5)]
        zeichner = [ImageDraw.Draw(e) for e in ebenen]
        je_haar = h["dichte_je_cm2"] / h["dargestellt_je_cm2"]
        haare = []
        for i in m:
            Ph = st.punkte[i]
            seit = np.einsum("kj,kj->k", Ph - C, q)
            hoch = np.einsum("kj,kj->k", Ph - C, n)
            u_h = u_karte * st.laenge[i] / L
            for _ in range(int(je_haar) + (z.random() < je_haar % 1)):
                # die echten Haare eines dargestellten liegen im Band nebeneinander und laufen zur Spitze leicht
                # auseinander oder zusammen (sonst parallele Doppellinien)
                versatz = z.normal(0.0, 0.5 * st.breite()[i, 0]) + z.normal(0.0, 0.0004) * u_karte ** 1.5
                kuerzer = z.uniform(0.88, 1.0)
                haare.append((float(hoch.mean() + z.normal(0, 0.0003)), seit + versatz, u_h * kuerzer, st.staerke[i]))
        haare.sort(key=lambda e: e[0])
        hoehen = np.array([e[0] for e in haare])
        h_lo, h_hi = hoehen.min(), max(hoehen.max(), hoehen.min() + 1e-6)
        for hoch, seit, u_h, staerke in haare:
            # tiefer liegende Haare der Karte etwas dunkler; die Verschattung im Großen (Lage, Tiefe) macht der Shader,
            # hier nur das, was innerhalb der Karte liegt (K6: früher 0,45–0,95, am Ansatz dann fast schwarz)
            ton = z.uniform(0.75, 1.0) * (0.85 + 0.15 * (hoch - h_lo) / (h_hi - h_lo))
            zufall = z.uniform(0.05, 1.0)
            phase = z.uniform(0, 6.28)
            # die echten Haare treten nicht auf einer Linie aus: Beginn je Haar gestaffelt und weich eingeblendet
            # (K6: sonst endet jede Karte am Ansatz mit einer geraden Kante, Kämme aus parallelen Strichen)
            beginn = min(0.2, abs(z.normal(0.0, 0.07)))
            # Punkte der Kachel: quer aus dem seitlichen Abstand / halber Breite an dieser Stelle der Karte
            u_c = np.clip(u_h, 0.0, 1.0)
            b_an = np.interp(u_c, u_karte, b)
            w = np.clip(seit / b_an, -1.2, 1.2)
            x = RAND_X * UEBER + (0.5 + 0.5 * w) * (W - 2 * RAND_X * UEBER)
            y = RAND_Y * UEBER + u_c * (H - 2 * RAND_Y * UEBER)
            # fein unterteilt (Linien zwischen 12 Punkten wären eckig)
            t = np.linspace(0, 1, 64)
            ti = t * (K - 1)
            xs, ys = CubicSpline(np.arange(K), x)(ti), np.interp(ti, np.arange(K), y)
            us = np.interp(ti, np.arange(K), u_c)
            bs = np.interp(us, u_karte, b)
            # Neigung: seitlich je Länge (physikalisch), Faser zur Achse der Karte
            dw = np.gradient(CubicSpline(np.arange(K), seit)(ti))
            ds = np.gradient(us) * L
            neig = np.clip(dw / np.maximum(np.abs(ds), 1e-6), -1.0, 1.0)
            for k in range(len(t) - 1):
                if ys[k + 1] - ys[k] < 1e-6 and abs(xs[k + 1] - xs[k]) < 1e-6:
                    continue
                s = us[k]
                if s < beginn:
                    continue
                d_echt = h["durchmesser"] * staerke * (1.0 - 0.6 * max(0.0, (s - 0.6) / 0.4) ** 2)
                px = max(1, int(round(d_echt / (2.0 * bs[k]) * (W - 2 * RAND_X * UEBER))))
                hell = ton * (0.8 + 0.2 * min(1.0, s / 0.2)) * (1.0 + 0.08 * np.sin(phase + 9.0 * s))
                deck = min(1.0, 0.35 + (s - beginn) / 0.04)
                # vormultipliziert mit der Deckung (klein() teilt durch die Summe der Deckung)
                werte = (hell * deck, (0.5 + 0.5 * neig[k]) * deck, s * deck, zufall * deck, deck)
                strecke = [(float(xs[k]), float(ys[k])), (float(xs[k + 1]), float(ys[k + 1]))]
                for e, v in zip(zeichner, werte):
                    e.line(strecke, fill=int(round(255 * float(np.clip(v, 0, 1)))), width=px)
        A = [np.asarray(e, np.float32) / 255.0 for e in ebenen]
        dk = A[4].reshape(KACHEL_H, UEBER, KACHEL_B, UEBER).mean((1, 3))

        def klein(a):
            s = a.reshape(KACHEL_H, UEBER, KACHEL_B, UEBER).sum((1, 3))
            n = A[4].reshape(KACHEL_H, UEBER, KACHEL_B, UEBER).sum((1, 3))
            return np.where(n > 0, s / np.maximum(n, 1e-6), 0.0)

        hell, neig, stelle, zuf = klein(A[0]), klein(A[1]), klein(A[2]), klein(A[3])
        fk = np.zeros((KACHEL_H, KACHEL_B, 4), np.uint8)
        fk[..., 0] = fk[..., 1] = fk[..., 2] = np.round(255 * hell)
        fk[..., 3] = np.round(255 * dk)
        d = np.zeros((KACHEL_H, KACHEL_B, 4), np.uint8)
        d[..., 0] = np.round(255 * np.where(dk > 0, neig, 0.5))
        d[..., 1] = 128
        d[..., 2] = np.round(255 * stelle)
        d[..., 3] = np.round(255 * zuf)
        # Farbe unter der Deckung fortsetzen (Mipmaps mischen sonst Schwarz in die Ränder der Haare)
        from scipy.ndimage import distance_transform_edt
        leer = dk < 1e-3
        if leer.any() and (~leer).any():
            _, (iy, ix) = distance_transform_edt(leer, return_indices=True)
            fk[..., :3] = fk[iy, ix, :3]
            d[..., 0] = d[iy, ix, 0]
        return fk, d

    # 5. Geometrie ---------------------------------------------------------------------------------------------------
    def stueck(self, name):
        st = self.st
        P_alle = st.punkte.reshape(-1, 3)
        baum = cKDTree(P_alle)
        mitte_kopf = st.kopf.merkmale["mitte"]
        E, UV, T, D = [], [], [], []
        basis = 0
        for c in range(self.anzahl):
            C, q, b = self.mitte[c], self.quer[c], self.halb[c]
            K = C.shape[0]
            glieder = int(np.clip(round(self.laenge[c] / 0.005) + 1, 4, 9))
            u = np.linspace(0.0, 1.0, glieder)
            iu = u * (K - 1)
            Cg = np.stack([np.interp(iu, np.arange(K), C[:, a]) for a in range(3)], 1)
            qg = np.stack([np.interp(iu, np.arange(K), q[:, a]) for a in range(3)], 1)
            qg /= np.linalg.norm(qg, axis=1, keepdims=True)
            bg = np.interp(iu, np.arange(K), b)
            k = self.kachel[c]
            x0, y0 = (k % SPALTEN) * KACHEL_B, (k // SPALTEN) * KACHEL_H
            ul, ur = (x0 + RAND_X) / ATLAS, (x0 + KACHEL_B - RAND_X) / ATLAS
            if self.spiegel[c]:
                ul, ur = ur, ul
            v = (y0 + RAND_Y + u * (KACHEL_H - 2 * RAND_Y)) / ATLAS
            ecken = np.stack([Cg - qg * bg[:, None], Cg + qg * bg[:, None]], 1).reshape(-1, 3)
            uv = np.stack([np.stack([np.full(glieder, ul), v], 1), np.stack([np.full(glieder, ur), v], 1)], 1).reshape(-1, 2)
            i = basis + 2 * np.arange(glieder - 1)
            # Wicklung so, dass die Normale (die Engine rechnet sie aus den Dreiecken) nach außen zeigt: quer × Faser
            T.append(np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i + 1, i + 3, i + 2], 1)]))
            E.append(ecken)
            UV.append(uv)
            basis += len(ecken)
            m = self.mitglieder[c]
            bueschel = float(st.bueschel[m[0]])
            D.append(np.stack([np.repeat(u, 2), np.full(2 * glieder, bueschel), np.zeros(2 * glieder),
                               np.ones(2 * glieder)], 1))
        E, UV, T, D = np.concatenate(E), np.concatenate(UV), np.concatenate(T), np.concatenate(D)
        # Karten nicht unter der Haut (die Mitte der Haare liegt auf gewölbter Haut etwas tiefer als die Haare)
        sp, sn, hh = st.haut(E)
        zu_tief = hh < 0.0004
        E[zu_tief] += sn[zu_tief] * (0.0004 - hh[zu_tief])[:, None]
        # Gestrichen: auch die Karte bleibt hinter dem Stirnansatz wie ihre Haare (sie ist breiter als die Haare und
        # ragte über Einbuchtungen der Linie, K6); Ecken davor in der Hautebene hinter die Linie
        # (1 mm und 0,7 mm je mm Höhe wie die Strähnen)
        if st.f.gestrichen():
            for _ in range(2):
                sp, sn, hh = st.haut(E)
                a = st.f.ansatz(sp)
                soll = 0.001 + UEBERHANG * np.maximum(hh, 0.0)
                vor = (a < soll) & (st.f.stirnbereich(sp) > 0.3)
                innen = st.f.zur_linie(sp[vor], sn[vor]) * np.where(a[vor] < 0.0, 1.0, -1.0)[:, None]
                E[vor] += innen * (soll[vor] - a[vor])[:, None]
        # Lage: Höhe über der Haut im Verhältnis zur Zielhöhe der Region (0 an der Haut … 1 außen)
        _, _, hh = st.haut(E)
        ziel = np.maximum(st.f.volumen(sp), 0.004)
        D[:, 2] = np.clip(hh / ziel, 0.0, 1.0)
        # Tiefe: Haarpunkte auf dem Weg nach außen (8 Schritte zu 4 mm), am 95. Perzentil auf 1 gesetzt
        aus = E - mitte_kopf
        aus /= np.linalg.norm(aus, axis=1, keepdims=True)
        zahl = np.zeros(len(E))
        for s in range(1, 9):
            zahl += baum.query_ball_point(E + aus * (0.004 * s), 0.004, return_length=True)
        D[:, 3] = 1.0 + np.clip(zahl / max(np.percentile(zahl, 95), 1.0), 0.0, 1.0)
        # Lage (Schatten im Shader): flach liegendes Haar, über dem kein anderes liegt (Ansatz, Schläfe), ist trotz
        # geringer Höhe unverdeckt (K6: am Ansatz sonst dunkle Keile)
        D[:, 2] = np.maximum(D[:, 2], 1.0 - (D[:, 3] - 1.0))
        self.ecken, self.dreiecke = len(E), len(T)
        self.lage_mittel = float(D[:, 2].mean())
        self.tiefe_anteile = [float(((D[:, 3] - 1) < 0.1).mean()), float(((D[:, 3] - 1) > 0.4).mean())]
        # Normalen wie die Engine (Summe der Flächennormalen je Ecke): zeigen sie nach außen (vom Kopf weg)?
        Fn = np.cross(E[T[:, 1]] - E[T[:, 0]], E[T[:, 2]] - E[T[:, 0]])
        N = np.zeros_like(E)
        for k in range(3):
            np.add.at(N, T[:, k], Fn)
        self.normale_aussen = float((np.einsum("ij,ij->i", N, E - mitte_kopf) > 0).mean())
        # Stirnlinie (gestrichen): Kartenecken mehr als 2 mm vor dem Ansatz an Stirn und Schläfenecke
        self.ecken_vor_stirn = 0
        if st.f.gestrichen():
            sp2, _, _ = st.haut(E)
            vor = (st.f.ansatz(sp2) < -0.002) & (st.f.stirnbereich(sp2) > 0.3)
            self.ecken_vor_stirn = int(vor.sum())
        return Stueck(name, E, UV, T, D)

    def kennzahlen(self):
        return {"karten": int(self.anzahl), "kacheln": int(len(self.vorbild)),
                "haare_je_karte": [float(np.percentile(self.zahl, q)) for q in (10, 50, 90)],
                "breite_mm": [round(float(np.percentile(2000 * self.halb_mittel, q)), 2) for q in (10, 50, 90)],
                "ecken": int(getattr(self, "ecken", 0)), "dreiecke": int(getattr(self, "dreiecke", 0)),
                "lage_mittel": round(getattr(self, "lage_mittel", 0.0), 3),
                "tiefe_aussen_tief": [round(x, 3) for x in getattr(self, "tiefe_anteile", [0, 0])],
                "normale_aussen": round(getattr(self, "normale_aussen", 0.0), 4),
                "ecken_vor_stirn": getattr(self, "ecken_vor_stirn", -1)}
