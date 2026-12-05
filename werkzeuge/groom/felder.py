"""Felder auf der Kopfhaut (PERSONA Haar, K2): Haaransatz, Dichte, Länge, Wuchsrichtung, Wuchswinkel, Volumen.

Alle Felder sind Funktionen beliebiger Orte auf der Haut (nicht Werte je Ecke des Netzes): Der Haaransatz ist ein
vorzeichenbehafteter Abstand zu einer glatten Linie, die aus den Merkmalen des Kopfes (kopf.py) und den Werten der
Beschreibung entsteht. So hängt seine Form nicht vom Eckenabstand des Netzes ab (Ursache 2 der Analyse: gezackter
Ansatz aus Ecken der Haube).

Lage am Kopf: Azimut φ um die senkrechte Achse durch die Kopfmitte (0 vorn, positiv zur linken Seite der Figur
(+x), ±180° hinten) und Höhe θ über der waagerechten Ebene durch die Kopfmitte (Grad, auf der Kugel um die Mitte).
Die Linie des Haaransatzes ist eine Funktion θ_g(φ): Sie läuft einmal um den Kopf (Stirn, Schläfe, Kotelette, um das
Ohr, Nacken). Haar wächst, wo θ > θ_g(φ).

Die Regionen (Stirn, Oberkopf, Wirbel, Seiten, über dem Ohr, Hinterkopf, Nacken) sind weiche Gewichte, die sich zu 1
ergänzen; Länge, Wuchswinkel und Volumen mischen ihre Werte damit. Es gibt keine harten Grenzen.
"""
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def glatt(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def im_vieleck(ecken, x, y):
    """Gerade-ungerade-Regel: liegen die Punkte (x, y) im geschlossenen Vieleck (N × 2)?"""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    drin = np.zeros(x.shape, bool)
    a, b = ecken, np.roll(ecken, -1, axis=0)
    for (xa, ya), (xb, yb) in zip(a, b):
        kreuzt = (ya > y) != (yb > y)
        if not kreuzt.any():
            continue
        xs = xa + (y - ya) * (xb - xa) / ((yb - ya) if yb != ya else 1e-12)
        drin ^= kreuzt & (x < xs)
    return drin


class Rauschen:
    """Glattes Rauschen im Raum: Summe zufälliger ebener Wellen (deterministisch je Saat), Werte etwa in [−1, 1]."""

    def __init__(self, saat, wellenlaenge, anzahl=12):
        z = np.random.default_rng(saat)
        r = z.normal(size=(anzahl, 3))
        self.k = r / np.linalg.norm(r, axis=1, keepdims=True) * (2 * np.pi / wellenlaenge) * z.uniform(0.7, 1.3, anzahl)[:, None]
        self.ph = z.uniform(0, 2 * np.pi, anzahl)
        self.norm = np.sqrt(2.0 / anzahl)

    def __call__(self, p):
        return np.sin(np.asarray(p) @ self.k.T + self.ph).sum(-1) * self.norm


class Felder:
    def __init__(self, kopf, beschreibung: dict, saat=7):
        self.kopf, self.b = kopf, beschreibung
        m = kopf.merkmale
        self.mitte = m["mitte"]
        self.saat = saat
        self._linie_bauen()
        self._wirbel_bauen()
        ha = self.b["haaransatz"]
        self.r_ansatz_fein = Rauschen(saat + 1, 0.012)
        self.r_ansatz_grob = Rauschen(saat + 2, 0.03)
        self.r_verlauf = Rauschen(saat + 3, 0.025)
        self.r_laenge = Rauschen(saat + 4, 0.04)
        self.r_richtung = Rauschen(saat + 5, 0.03)
        self.r_volumen = Rauschen(saat + 6, 0.05)
        self.unregelmaessig = ha["unregelmaessig"]

    # Lage am Kopf ------------------------------------------------------------------------------------------------
    def lage(self, p):
        d = np.asarray(p) - self.mitte
        phi = np.degrees(np.arctan2(d[..., 0], d[..., 2]))
        theta = np.degrees(np.arctan2(d[..., 1], np.hypot(d[..., 0], d[..., 2])))
        return phi, theta

    def _richtung_zu(self, phi, theta):
        f, t = np.radians(phi), np.radians(theta)
        return np.stack([np.sin(f) * np.cos(t), np.sin(t), np.cos(f) * np.cos(t)], -1)

    def _auf_haut(self, richtungen, innen=False):
        """Punkte der Haut in Richtung r von der Kopfmitte aus (Strahl gegen die abgetasteten Kopfhautorte).
        innen: der innere Treffer (Kopfhaut statt Ohrmuschel, wenn der Strahl beide trifft)."""
        r = richtungen / np.linalg.norm(richtungen, axis=1, keepdims=True)
        q = self._haut_p - self.mitte
        qn = q / np.linalg.norm(q, axis=1, keepdims=True)
        aus = []
        for u in r:
            c = qn @ u
            k = np.argpartition(-c, 12)[:12]
            r_k = np.linalg.norm(q[k], axis=1)
            aus.append(self.mitte + u * (np.percentile(r_k, 15) if innen else r_k.mean()))
        return np.array(aus)

    # Haaransatz ---------------------------------------------------------------------------------------------------
    def _linie_bauen(self):
        """Linie des Haaransatzes: Stützpunkte auf der Haut aus den Merkmalen (rechte Seite, für links gespiegelt),
        auf der Haut fein abgetastet und geglättet.

        Verlauf von der Stirnmitte nach hinten: Stirn, Geheimratsecke, Schläfenbucht, Schläfenspitze (springt nach
        vorn vor), Kotelette bis zur Ohrmitte, um das Ohr, hinter dem Ohr hinab, Nackenlinie. Weil die Schläfenspitze
        nach vorn vorspringt, ist die Linie keine Funktion θ(φ): Die Haarseite bestimmt ein geschlossenes Vieleck in
        (φ, θ), das über den Scheitel schließt."""
        k, m, ha = self.kopf, self.kopf.merkmale, self.b["haaransatz"]
        zufall = np.random.default_rng(self.saat)
        # dicht abgetastete Haut des Kopfes (für Strahlen von der Mitte aus): 200 Punkte je cm²
        self._haut_p, _, _, _ = k.abtasten(np.nonzero(self._kopfnahe())[0], 2e6, zufall)
        H = self._haut_p
        rechts = H[H[:, 0] < -0.005]

        def seite(y, z):
            """Hautpunkt der rechten Seite auf Höhe y und Tiefe z (der äußerste, nicht im Kopf)."""
            nah = rechts[np.hypot(rechts[:, 1] - y, rechts[:, 2] - z) < 0.002]
            return nah[np.argmin(nah[:, 0])]

        def vorn(x, y):
            """Hautpunkt vorn (Stirn) an Breite x (rechts negativ) und Höhe y."""
            v = H[H[:, 2] > self.mitte[2]]
            nah = v[np.hypot(v[:, 0] - x, v[:, 1] - y) < 0.002]
            return nah[np.argmax(nah[:, 2])]

        oy, oz = m["ohr_mitte"][1], m["ohr_mitte"][2]
        hy, hz = m["ohr_halb"][0] + 0.005, m["ohr_halb"][1] + 0.005     # Ohrmuschel mit 5 mm Rand ohne Haar
        x_ohr = abs(m["ohr_mitte"][0])
        ohr_vorn = oz + hz
        stirn_y = m["brauen_y"] + ha["stirn_hoehe_ueber_brauen"]
        rueck = 0.04 * ha["geheimratsecken"]                    # Geheimratsecke: bis 4 cm Rücksprung bei 1
        by = m["brauen_y"]
        kot_y = oy if ha["koteletten_bis"] == "ohr_mitte" else m["ohr_unten_y"]
        punkte = [
            vorn(0.0, stirn_y),
            vorn(-0.022, stirn_y + 0.002),
            vorn(-0.040, stirn_y + 0.4 * rueck),
            vorn(-0.048, stirn_y + rueck),                     # Spitze der Geheimratsecke
            seite(by + 0.052, ohr_vorn + 0.026),               # Schläfenbucht
            seite(by + 0.030, ohr_vorn + 0.026 + ha["schlaefen_tiefe"]),   # Schläfenspitze
            # Vorderkante der Kotelette: fast senkrecht unter der Schläfenspitze, nach unten leicht zurück
            seite(by + 0.002, ohr_vorn + 0.030),
            seite(kot_y + 0.004, ohr_vorn + 0.025),
            seite(kot_y, ohr_vorn + 0.006),                    # Unterkante der Kotelette
        ]
        # um das Ohr (oberer Rand der Ellipse mit Rand), von vorn nach hinten; Strahlen von der Mitte durch die
        # Ellipse treffen die Kopfhaut hinter der Muschel (der innerste Treffer, nicht die Muschel)
        for w in np.linspace(0.0, np.pi, 17):
            u = np.array([-x_ohr, oy + hy * np.sin(w), oz + hz * np.cos(w)]) - self.mitte
            punkte.append(self._auf_haut(u[None], innen=True)[0])
        nacken_y = m["ohr_unten_y"] - ha["nacken_hoehe_unter_ohr"]
        punkte += [
            seite(oy - 0.014, oz - hz - 0.002),                # hinter dem Ohr hinab
            seite(nacken_y + 0.006, oz - hz - 0.012),
        ]
        for x in (-0.045, -0.025, 0.0):                         # Nackenlinie, zur Mitte leicht tiefer
            hn = H[(H[:, 2] < self.mitte[2]) & (np.abs(H[:, 0] - x) < 0.002) &
                   (np.abs(H[:, 1] - (nacken_y - 0.004 * (1 - abs(x) / 0.045))) < 0.002)]
            punkte.append(hn[np.argmin(hn[:, 2])])
        P = np.array(punkte)
        self.stuetzen = P
        # fein abtasten (0,5 mm) und glätten (Gauß, 2,5 mm), Enden fest; dann spiegeln
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        s_lauf = np.concatenate([[0], np.cumsum(seg)])
        t = np.arange(0, s_lauf[-1], 0.0005)
        L = np.stack([np.interp(t, s_lauf, P[:, i]) for i in range(3)], 1)
        ker = np.exp(-0.5 * (np.arange(-15, 16) / 5.0) ** 2)
        ker /= ker.sum()
        Lp = np.concatenate([np.repeat(L[:1], 15, 0), L, np.repeat(L[-1:], 15, 0)])
        L = np.stack([np.convolve(Lp[:, i], ker, "valid") for i in range(3)], 1)
        L[:, 0] = np.minimum(L[:, 0], 0.0)
        L = self._auf_haut(L - self.mitte, innen=True)
        L[0, 0] = L[-1, 0] = 0.0
        spiegel = L[::-1] * np.array([-1.0, 1.0, 1.0])
        self.linie_fein = np.concatenate([spiegel, L[1:]])     # von hinten links über die Stirn nach hinten rechts
        self.linie_baum = cKDTree(self.linie_fein)
        phi, theta = self.lage(self.linie_fein)
        phi[0], phi[-1] = 180.0, -180.0
        # über ±180° hinaus fortsetzen und erst dort über den Scheitel schließen: Orte genau in der hinteren Mitte
        # (x = 0, φ = ±180°) lägen sonst auf der Kante des Vielecks und zählten als außen
        self._haarseite = np.concatenate([[[190.0, theta[0]]], np.stack([phi, theta], 1),
                                          [[-190.0, theta[-1]], [-190.0, 91.0], [190.0, 91.0]]])

    def _kopfnahe(self):
        c = self.kopf.V[self.kopf.tri].mean(1)
        return c[:, 1] > self.kopf.merkmale["ohr_unten_y"] - 0.06

    def ansatz(self, p):
        """Vorzeichenbehafteter Abstand (m) zum Haaransatz: > 0 im Haar, < 0 außerhalb; mit Unregelmäßigkeit."""
        p = np.asarray(p)
        d, _ = self.linie_baum.query(p)
        phi, theta = self.lage(p)
        vz = np.where(im_vieleck(self._haarseite, phi, theta), 1.0, -1.0)
        # Unregelmäßigkeit der Linie über 1–3 cm; die feine (einzelne Haare vor der Linie) entsteht beim Streuen
        # der Wurzeln (K3), nicht im Feld
        u = self.unregelmaessig * (0.25 * self.r_ansatz_fein(p) + 0.45 * self.r_ansatz_grob(p))
        return vz * d + u

    def dreiecke(self, rand=0.02):
        """Hautdreiecke mit Haar oder höchstens rand (m) vor dem Haaransatz (für Abtastung und Karten)."""
        k = self.kopf
        d = k.kopfhaut_dreiecke()
        s = self.ansatz(k.V[k.tri[d]].reshape(-1, 3)).reshape(-1, 3).max(1)
        return d[s > -rand]

    def verlauf_breite(self, p):
        """Breite des Verlaufs am Ansatz: an Stirn und Schläfen der volle Wert aus der Beschreibung, an Koteletten,
        um das Ohr und im Nacken halb so breit (dort ist der Übergang zur Haut schärfer)."""
        a, b = self.b["haaransatz"]["verlauf"]
        g = self.regionen(p)
        vorn = g[:, 0] + g[:, 1] + g[:, 2]
        return (a + (b - a) * (0.5 + 0.5 * np.clip(self.r_verlauf(p), -1, 1))) * (0.5 + 0.5 * vorn)

    def dichte(self, p):
        """Anteil der vollen Dichte (0 … 1): über die Breite des Verlaufs vom Ansatz ins Haar zunehmend."""
        s = self.ansatz(p)
        return glatt(0.0, self.verlauf_breite(p), s)

    def im_verlauf(self, p):
        """1 im Verlauf am Ansatz (dort fast nur Einzelhaare, fein und kürzer), 0 im vollen Haar."""
        s = self.ansatz(p)
        return 1.0 - glatt(0.0, self.verlauf_breite(p) * 1.3, s)

    # Regionen -----------------------------------------------------------------------------------------------------
    def regionen(self, p):
        """Weiche Gewichte (M × 7) der Regionen stirn, oberkopf, wirbel, seiten, ueber_ohr, hinterkopf, nacken."""
        m = self.kopf.merkmale
        p = np.asarray(p)
        phi, theta = self.lage(p)
        a = np.abs(phi)
        y = p[:, 1]
        oben = glatt(m["ohr_oben_y"] + 0.01, m["ohr_oben_y"] + 0.05, y)      # über der Seitenlinie: Oberkopf
        vorn = 1.0 - glatt(35.0, 60.0, a)
        stirn = oben * vorn * (1.0 - glatt(m["brauen_y"] + 0.075, m["brauen_y"] + 0.10, y))
        wirbel = 1.0 - glatt(0.012, 0.035, np.linalg.norm(p - self.wirbel, axis=1))
        ohr = m["ohr_mitte"]
        ohr_l = np.array([abs(ohr[0]), ohr[1], ohr[2]])
        p_l = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        ueber_ohr = (1.0 - oben) * (1.0 - glatt(0.03, 0.05, np.linalg.norm(p_l - ohr_l, axis=1)))
        hinten = glatt(110.0, 140.0, a)
        nacken = (1.0 - oben) * hinten * (1.0 - glatt(m["ohr_unten_y"] + 0.005, m["ohr_unten_y"] + 0.03, y))
        hinterkopf = (1.0 - oben) * hinten * (1.0 - nacken)
        seiten = (1.0 - oben) * (1.0 - hinten) * (1.0 - ueber_ohr)
        oberkopf = oben * (1.0 - vorn * (1.0 - glatt(m["brauen_y"] + 0.075, m["brauen_y"] + 0.10, y)))
        g = np.stack([stirn, oberkopf, np.zeros_like(y), seiten, ueber_ohr, hinterkopf, nacken], 1)
        g = g / np.maximum(g.sum(1, keepdims=True), 1e-9)
        g = g * (1.0 - wirbel[:, None])
        g[:, 2] = wirbel
        return g

    REGIONEN = ("stirn", "oberkopf", "wirbel", "seiten", "ueber_ohr", "hinterkopf", "nacken")

    # Länge --------------------------------------------------------------------------------------------------------
    def laenge(self, p):
        """Mittlere Haarlänge (m) am Ort; die Streuung je Haar (±streuung) kommt beim Wachsen (K3) dazu. Innerhalb
        des Bereichs einer Region wechselt die Länge langsam (Rauschen über 4 cm), am Ansatz sind die Haare kürzer."""
        L = self.b["laengen"]
        werte = {n: L[n] for n in ("stirn", "oberkopf", "wirbel", "seiten", "ueber_ohr", "nacken")}
        werte["hinterkopf"] = [0.5 * (L["seiten"][0] + L["oberkopf"][0]), 0.5 * (L["seiten"][1] + L["oberkopf"][0])]
        g = self.regionen(p)
        t = 0.5 + 0.5 * np.clip(self.r_laenge(p), -1, 1)
        lo = np.array([werte[n][0] for n in self.REGIONEN])
        hi = np.array([werte[n][1] for n in self.REGIONEN])
        l = g @ lo + (g @ (hi - lo)) * t
        return l * (1.0 - 0.45 * self.im_verlauf(p))

    # Richtung -----------------------------------------------------------------------------------------------------
    def _wirbel_bauen(self):
        """Ort des Wirbels auf der Haut: am Hinterkopf oben, versetzt zur rechten Seite der Figur (−x)."""
        k, w = self.kopf, self.b["richtung"]["wirbel"]
        # Hinterkopf oben: auf 60° Höhe hinter der Mitte (Scheitelbereich hinten), dann seitlich versetzen
        u = self._richtung_zu(np.array([180.0]), np.array([60.0]))[0]
        p = self._auf_haut(u[None])[0]
        p = p + np.array([-w["versatz_rechts"], 0.0, 0.0])
        q, _ = k.auf_haut_genau(p)
        self.wirbel = q[0]
        self.wirbel_drehsinn = -1.0 if w["drehsinn"] == "uhrzeiger" else 1.0

    def _tangential(self, v, n):
        v = v - (v * n).sum(1, keepdims=True) * n
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)

    def richtung(self, p, n):
        """Wuchsrichtung in der Hautebene (Einheitsvektor, M × 3). Um den Wirbel strahlen die Haare aus und drehen
        sich im Drehsinn (von außen auf die Kopfhaut gesehen); sonst folgen sie den Regionen: Stirn nach vorn und
        leicht zur Seite (Pony, "vorn_leicht_zur_seite") oder hochgestrichen zur Seite ("hoch_zur_seite", die Spitzen
        bleiben hinter dem Ansatz), Oberkopf nach vorn, Seiten nach unten-hinten, Hinterkopf und Nacken nach unten."""
        p, n = np.asarray(p), np.asarray(n)
        g = self.regionen(p)
        seite = 1.0 if self.b["richtung"]["stirn"].endswith("seite") else 0.0
        # Seite, zu der die Stirnhaare fallen: dem Drehsinn des Wirbels entgegen (bei Uhrzeigersinn zur linken
        # Seite der Figur, +x), die übliche Folge des Wirbels auf den Oberkopf
        s = -self.wirbel_drehsinn * seite
        vorn = np.array([0.0, 0.0, 1.0])
        if self.b["richtung"]["stirn"].startswith("hoch"):
            # gestrichen: am Ansatz hoch, dann quer zur Seite und leicht zurück; der Oberkopf biegt vorn schon zur
            # Seite, damit seine Spitzen nicht über die Stirn fallen
            stirn_ziel = np.array([1.0 * s, 0.0, -0.45])
            ober_ziel = vorn + np.array([0.55 * s, 0.0, -0.2])
        else:
            stirn_ziel = vorn + np.array([0.3 * s, -0.15, 0.0])
            ober_ziel = vorn + np.array([0.15 * s, 0.0, 0.0])
        ziele = {
            "stirn": np.broadcast_to(stirn_ziel, p.shape),
            "oberkopf": np.broadcast_to(ober_ziel, p.shape),
            "seiten": np.broadcast_to(np.array([0.0, -1.0, -0.55]), p.shape),
            "ueber_ohr": np.broadcast_to(np.array([0.0, -0.6, -1.0]), p.shape),
            "hinterkopf": np.broadcast_to(np.array([0.0, -1.0, 0.0]), p.shape),
            # im Nacken laufen die Haare leicht zur Mitte zusammen
            "nacken": np.stack([-np.sign(p[:, 0]) * 0.25, -np.ones(len(p)), np.zeros(len(p))], 1),
        }
        # Oberkopf: vom Wirbel weg (die Haare des Oberkopfs wachsen vom Wirbel nach vorn)
        weg = p - self.wirbel
        ziele["oberkopf"] = 0.55 * self._tangential(weg, n) + 0.45 * self._tangential(ziele["oberkopf"], n)
        # Wirbel: radial nach außen, um die Normale gedreht (Drehwinkel nimmt nach außen ab)
        r = np.linalg.norm(weg, axis=1)
        radial = self._tangential(weg, n)
        quer = np.cross(n, radial) * self.wirbel_drehsinn
        # nahe der Mitte fast tangential (die Haare umkreisen den Wirbel und decken ihn), nach außen radial
        alpha = np.radians(80.0) * (1.0 - glatt(0.004, 0.06, r))
        ziele["wirbel"] = radial * np.cos(alpha)[:, None] + quer * np.sin(alpha)[:, None]
        v = np.zeros_like(p)
        for i, name in enumerate(self.REGIONEN):
            v += g[:, i:i + 1] * self._tangential(np.asarray(ziele[name], np.float64), n)
        v = self._tangential(v, n)
        if self.b["richtung"]["stirn"].startswith("hoch"):
            v = self._vom_stirnansatz_weg(p, n, v)
        # Streuung: glatte Drehung um die Normale
        w = np.radians(self.b["richtung"]["streuung"]) * self.r_richtung(p)
        q = np.cross(n, v)
        return v * np.cos(w)[:, None] + q * np.sin(w)[:, None]

    def vorlaeufer_erlaubt(self, p):
        """Wo vor der Linie feine Vorläufer stehen dürfen (0 … 1): am Kopf überall."""
        return np.ones(len(p))

    def wirbel_anteil(self, p):
        """Gewicht des Wirbels (0 … 1): Dort liegen die Haare flacher und folgen der Spirale (straehnen.py)."""
        return self.regionen(p)[:, 2]

    def gestrichen(self):
        """Stirn hochgestrichen (kein Pony): Haar bleibt hinter dem Stirnansatz (straehnen.py hält es dort)."""
        return self.b["richtung"]["stirn"].startswith("hoch")

    def stirnbereich(self, p):
        """Gewicht 0 … 1 für Stirn und Geheimratsecken (über den Brauen, vorn); dort fällt gestrichenes Haar nicht
        über die Linie, an Seiten und Nacken dagegen schon (Kotelette, Nacken)."""
        m = self.kopf.merkmale
        # ab Brauenhöhe (Oberkante des Ohrs liegt ebenso hoch): darunter beginnt die Kotelette. (K6: ab 15 mm über
        # den Brauen fiel Haar an der Schläfenecke bis 14 mm über die Linie auf die Stirn.)
        return glatt(m["brauen_y"] - 0.002, m["brauen_y"] + 0.008, p[:, 1]) * glatt(0.0, 0.03, p[:, 2])

    def zur_linie(self, p, n):
        """Einheitsvektor in der Hautebene zum nächsten Punkt der Ansatzlinie."""
        _, j = self.linie_baum.query(p)
        return self._tangential(self.linie_fein[j] - p, n)

    def _vom_stirnansatz_weg(self, p, n, v):
        """Gestrichen (kein Pony): nahe dem Ansatz an Stirn und Geheimratsecken zeigt das Haar nicht über die Linie
        hinaus; der Anteil zur Linie hin wird entfernt, das Haar läuft längs der Linie oder zurück (bis 3,5 cm hinter
        ihr, nach innen auslaufend). An Seiten und Nacken fällt das Haar dagegen über die Linie (Kotelette, Nacken)."""
        zur_linie = self.zur_linie(p, n)
        w = (1.0 - glatt(0.012, 0.035, self.ansatz(p))) * self.stirnbereich(p)
        hin = np.maximum(0.0, (v * zur_linie).sum(1))
        v = v - (w * hin)[:, None] * zur_linie
        return self._tangential(v, n)

    def wuchswinkel(self, p):
        """Winkel des Haars zur Haut (Grad) am Austritt."""
        ww = self.b["richtung"]["wuchswinkel"]
        werte = np.array([ww["stirn"], ww["oberkopf"], ww["wirbel"], ww["seiten"], ww["seiten"],
                          0.5 * (ww["seiten"] + ww["nacken"]), ww["nacken"]], np.float64)
        return self.regionen(p) @ werte

    def volumen(self, p):
        """Angestrebter Abstand der äußeren Haare von der Haut (m), für das Kämmen in K3."""
        V = self.b["volumen"]
        stirn = V.get("abstand_stirn", V["abstand_seiten"])
        lo = np.array([stirn[0]] + [V["abstand_oberkopf"][0]] * 2 + [V["abstand_seiten"][0]] * 2 +
                      [V["abstand_seiten"][0], V["abstand_nacken"][0]])
        hi = np.array([stirn[1]] + [V["abstand_oberkopf"][1]] * 2 + [V["abstand_seiten"][1]] * 2 +
                      [V["abstand_seiten"][1], V["abstand_nacken"][1]])
        g = self.regionen(p)
        t = 0.5 + 0.5 * np.clip(self.r_volumen(p), -1, 1)
        return g @ lo + (g @ (hi - lo)) * t


def _vereinen(basis: dict, eigen: dict) -> dict:
    aus = dict(basis)
    for s, w in eigen.items():
        aus[s] = _vereinen(aus[s], w) if isinstance(w, dict) and isinstance(aus.get(s), dict) else w
    return aus


def lade_beschreibung(name: str) -> dict:
    """Beschreibung aus modelle/figuren/persona/groom/<name>.json; mit "basis": "<name>" erbt sie von einer anderen
    Beschreibung und überschreibt nur, was sie selbst angibt (Abschnitte werden vereint, Listen ersetzt)."""
    p = Path(__file__).resolve().parents[2] / "modelle" / "figuren" / "persona" / "groom" / f"{name}.json"
    b = json.loads(p.read_text())
    if "basis" in b:
        b = _vereinen(lade_beschreibung(b.pop("basis")), b)
    return b
