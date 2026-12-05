"""Strähnen aus dem Groom (PERSONA Haar, K3): Wurzeln streuen, Haare wachsen lassen, zu Büscheln ziehen.

Ein Haar der Strähnen steht für etwa dichte_je_cm2 / dargestellt_je_cm2 echte Haare (Referenz: 200 / 75). Alles in
Metern am neutralen Grundkörper (kopf.py), Felder aus felder.py.

1. Wurzeln: Follikeleinheiten als Blaues Rauschen (Mindestabstand), angenommen mit der Dichte; je Einheit 1–4
   Haare nach follikel_haare, im Verlauf am Ansatz fast nur Einzelhaare. Vor der Linie des Ansatzes stehen
   vereinzelte feine Vorläufer: Sie bilden die feine Unregelmäßigkeit des echten Haaransatzes.
2. Wachsen: Jedes Haar tritt im Wuchswinkel aus der Haut, dreht sich mit der Steifigkeit in die Wuchsrichtung des
   Felds unter ihm und hält eine Zielhöhe über der Haut (Volumen). Es dringt nicht in die Haut ein.
3. Büschel: Wurzeln in Gruppen von 3–7 mm; die Haare einer Gruppe laufen zur Spitze hin zusammen (Zug je Büschel
   verschieden). Leichte Welle (Krause) und wenige abstehende Haare.
"""
import numpy as np
from scipy.spatial import cKDTree

from felder import glatt

ART_NORMAL, ART_VORLAEUFER, ART_ABSTEHEND = 0, 1, 2
# gestrichenes Haar an der Stirn: so viel weiter hinter der Linie je Höhe über der Haut (kein Überhang, K6)
UEBERHANG = 0.7


def blaues_rauschen(p, abstand, zufall):
    """Auswahl aus den Kandidaten p mit Mindestabstand (gierig in zufälliger Reihenfolge); Indizes."""
    reihe = zufall.permutation(len(p))
    baum = cKDTree(p)
    nachbarn = baum.query_ball_point(p, abstand)
    frei = np.ones(len(p), bool)
    wahl = []
    for i in reihe:
        if frei[i]:
            wahl.append(i)
            frei[nachbarn[i]] = False
    return np.array(wahl, np.int64)


class Straehnen:
    """Ergebnis: wurzel (N × 3), normale (N × 3), punkte (N × K × 3), laenge (N), art (N), bueschel (N), einheit (N),
    staerke (N, relativer Durchmesser), ton (N, Farbabweichung)."""

    def __init__(self, kopf, felder, zufall, punkte_je_haar=12):
        self.kopf, self.f, self.z = kopf, felder, zufall
        self.b = felder.b
        self.K = punkte_je_haar
        self._haut_baum = cKDTree(felder._haut_p)
        self._haut_n = self._normalen_der_haut()
        self._wurzeln()
        self._wachsen()
        self._bueschel()
        self._welle()
        self._laenge_halten()

    def _normalen_der_haut(self):
        k = self.kopf
        _, j = k.baum.query(self.f._haut_p, k=3)
        ids = np.asarray(k.koerper_ids)[j]
        n = k.nor[ids].mean(1)
        return n / np.linalg.norm(n, axis=1, keepdims=True)

    def aus_dem_ohr(self, q):
        """Schiebt Punkte aus den Ohrmuscheln (Ellipsoid aus den Merkmalen mit 2 mm Rand, beide Seiten): Die Muschel ist
        zu dünn für die Höhe über der abgetasteten Haut (Vorder- und Rückseite liegen dicht beieinander)."""
        m = self.kopf.merkmale
        c = np.array([m["ohr_mitte"][0] + 0.001, m["ohr_mitte"][1], m["ohr_mitte"][2]])
        halb = np.array([0.013, m["ohr_halb"][0] + 0.002, m["ohr_halb"][1] + 0.002])
        for vz in (1.0, -1.0):
            cc = c * np.array([vz, 1.0, 1.0])
            r = (q - cc) / halb
            l = np.linalg.norm(r, axis=1)
            innen = l < 1.0
            if innen.any():
                # nach außen auf die Hülle, bevorzugt seitlich und nach oben (wie Haar, das auf dem Ohr aufliegt)
                rn = r[innen] / np.maximum(l[innen], 1e-6)[:, None]
                q[innen] = cc + rn * halb
        return q

    def haut(self, q):
        """Nächster Hautort (abgetastet, 0,7 mm Raster), Normale dort und Höhe über der Haut."""
        _, j = self._haut_baum.query(q)
        sp, sn = self.f._haut_p[j], self._haut_n[j]
        return sp, sn, np.einsum("ij,ij->i", q - sp, sn)

    # 1. Wurzeln -----------------------------------------------------------------------------------------------
    def _wurzeln(self):
        f, k, z, h = self.f, self.kopf, self.z, self.b["haar"]
        anteile = np.asarray(h["follikel_haare"], np.float64)
        je_einheit = float((np.arange(1, len(anteile) + 1) * anteile).sum())
        einheiten_je_m2 = h["dargestellt_je_cm2"] * 1e4 / je_einheit
        # Kandidaten dreifach dicht, Mindestabstand aus der Dichte der Einheiten (Blaues Rauschen)
        p, n, _, _ = k.abtasten(f.dreiecke(0.006), einheiten_je_m2 * 3.0, z)
        soll = len(p) / 3.0                                     # so viele Einheiten trägt die Fläche
        wahl = blaues_rauschen(p, 0.6 / np.sqrt(einheiten_je_m2), z)
        # das Blaue Rauschen liefert je nach Abstand mehr: zufällig auf die Sollzahl ausdünnen
        if len(wahl) > soll:
            wahl = wahl[z.random(len(wahl)) < soll / len(wahl)]
        p, n = p[wahl], n[wahl]
        s = f.ansatz(p)
        d = f.dichte(p)
        # Vorläufer vor der Linie: bis 4 mm davor, nach außen seltener
        vor = np.where(s < 0, 0.18 * (1.0 - glatt(0.0, 0.004, -s)), 0.0) * f.vorlaeufer_erlaubt(p)
        an = z.random(len(p)) < np.maximum(d, vor)
        # keine Wurzeln im Körper der Ohrmuschel (Ansatz der Muschel am Schädel): Die Haare würden sofort aus ihm
        # hinausgeschoben und dabei verzerrt
        an &= np.all(np.isclose(self.aus_dem_ohr(p.copy()), p), axis=1)
        p, n, s, d = p[an], n[an], s[an], d[an]
        vorlaeufer = s < 0
        # Haare je Einheit: im Verlauf fast nur Einzelhaare
        verlauf = f.im_verlauf(p)
        einzeln = self.b["haaransatz"]["einzelhaare_im_verlauf"]
        zahl = z.choice(len(anteile), size=len(p), p=anteile / anteile.sum()) + 1
        nur_eins = (z.random(len(p)) < verlauf * einzeln) | vorlaeufer
        zahl[nur_eins] = 1
        idx = np.repeat(np.arange(len(p)), zahl)
        # Haare einer Einheit treten dicht beieinander aus (0,2 mm)
        tang = z.normal(0, 0.0002, (len(idx), 3))
        nn = n[idx]
        tang -= np.einsum("ij,ij->i", tang, nn)[:, None] * nn
        self.wurzel = p[idx] + tang
        self.normale = nn
        self.einheit = idx
        self.art = np.where(vorlaeufer[idx], ART_VORLAEUFER, ART_NORMAL)
        abst = (z.random(len(idx)) < self.b["bueschel"]["abstehende_anteil"]) & (self.art == ART_NORMAL)
        self.art[abst] = ART_ABSTEHEND
        # Stärke: am Ansatz und bei Vorläufern feiner
        self.staerke = np.clip(1.0 - 0.45 * verlauf[idx] - 0.25 * vorlaeufer[idx] + z.normal(0, 0.08, len(idx)), 0.35, 1.2)
        # abstehende Haare: einzelne echte Haare, nicht ein Bündel aus dichte / dargestellt Haaren
        self.staerke[abst] = np.clip(self.staerke[abst] * 0.4, 0.3, 1.0)
        self.ton = z.normal(0, 1, len(idx))
        self.zahl_einheiten = len(p)

    # 2. Wachsen -----------------------------------------------------------------------------------------------
    def _wachsen(self):
        f, z, b = self.f, self.z, self.b
        W, N = self.wurzel, self.normale
        M = len(W)
        L = f.laenge(W) * np.clip(1.0 + b["laengen"]["streuung"] * z.normal(0, 1, M), 0.6, 1.4)
        L = np.where(self.art == ART_VORLAEUFER, L * z.uniform(0.25, 0.55, M), L)
        t = f.richtung(W, N)
        a = np.radians(f.wuchswinkel(W) + z.normal(0, 3.0, M))
        # Richtung je Haar leicht gestreut (zusätzlich zum glatten Rauschen des Felds)
        w = np.radians(z.normal(0, b["richtung"]["streuung"] * 0.6, M))
        q = np.cross(N, t)
        t = t * np.cos(w)[:, None] + q * np.sin(w)[:, None]
        abst = self.art == ART_ABSTEHEND
        a[abst] += np.radians(z.uniform(10, 25, abst.sum()))
        d = t * np.cos(a)[:, None] + N * np.sin(a)[:, None]
        # Zielhöhe über der Haut: nur die äußeren Haare erreichen das Volumen, innere liegen tiefer
        ziel_h = f.volumen(W) * z.uniform(0.25, 1.0, M) ** 0.7
        ziel_h = np.minimum(ziel_h, 0.7 * L * np.sin(np.maximum(a, np.radians(8))) + 0.002)
        ziel_h[abst] *= 1.6
        # am Wirbel liegen die Haare flacher (sie umkreisen die Mitte), sonst bleibt sie offen
        ziel_h *= 1.0 - 0.6 * f.wirbel_anteil(W)
        steif = b["volumen"]["steifigkeit"]
        schwere = b["volumen"].get("schwere", 0.0) * (1.0 - steif) * 2.0
        kappa = np.full(M, 0.08 + 0.35 * (1.0 - steif))
        kappa[abst] *= 0.6
        # am Wirbel folgen die Haare der Spirale (sie biegen sich mit ihr), sonst laufen sie geradeaus hinaus
        kappa += 0.45 * f.wirbel_anteil(W)
        seg = L / (self.K - 1)
        P = np.zeros((M, self.K, 3))
        P[:, 0] = W + N * 0.0001
        for i in range(1, self.K):
            u = i / (self.K - 1)
            sp, sn, h = self.haut(P[:, i - 1])
            fluss = f.richtung(sp, sn)
            # Ziel: der Fluss in der Haut, angehoben oder gesenkt zur Zielhöhe (die Höhe baut sich längs auf)
            soll_h = ziel_h * glatt(0.0, 0.55, u)
            # vorausschauend: die Höhe, zu der die jetzige Richtung in zwei Abschnitten führt (dämpft das
            # Überschießen, wenn das Haar steil austritt)
            h_voraus = h + 2.0 * seg * np.einsum("ij,ij->i", d, sn)
            heben = np.clip((soll_h - h_voraus) / np.maximum(seg * 2.0, 1e-4), -1.5, 1.0)
            # Schwere: zieht das Haar längs nach unten, an senkrechten Flächen (Stirn, Seiten) stärker als oben,
            # wo die Haut es trägt; steifes Haar gibt weniger nach
            unten = np.array([0.0, -1.0, 0.0]) - sn * (-sn[:, 1:2])
            ziel = fluss + sn * heben[:, None] + schwere * u * unten
            ziel /= np.linalg.norm(ziel, axis=1, keepdims=True)
            d = d + kappa[:, None] * (ziel - d)
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            neu = P[:, i - 1] + d * seg[:, None]
            # nicht in die Haut: mindestens 0,5 mm darüber
            sp2, sn2, h2 = self.haut(neu)
            zu_tief = h2 < 0.0005
            neu[zu_tief] += sn2[zu_tief] * (0.0005 - h2[zu_tief])[:, None]
            neu = self.aus_dem_ohr(neu)
            if f.gestrichen():
                neu = self._hinter_der_stirn(neu, ueberhang=True)
            d = neu - P[:, i - 1]
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            P[:, i] = neu
        self.punkte, self.laenge = P, L

    # 3. Büschel und Welle ------------------------------------------------------------------------------------
    def _bueschel(self):
        z, b = self.z, self.b["bueschel"]
        lo, hi = b["breite"]
        W = self.wurzel
        # Mittelpunkte der Büschel als Blaues Rauschen im Abstand der Büschelbreite (je Büschel verschieden über
        # das Rauschen der Auswahl); jedes Haar zum nächsten Mittelpunkt
        kand = W[z.choice(len(W), size=min(len(W), 60000), replace=False)]
        mitten = kand[blaues_rauschen(kand, 0.5 * (lo + hi), z)]
        _, self.bueschel = cKDTree(mitten).query(W)
        anzahl = len(mitten)
        zug = np.clip(z.normal(b["zug_zur_spitze"], b["zug_streuung"], anzahl), 0.0, 0.92)
        # Leithaar je Büschel: das normale Haar, dessen Wurzel dem Mittelpunkt am nächsten liegt
        P = self.punkte
        normal = self.art == ART_NORMAL
        d_mitte = np.linalg.norm(W - mitten[self.bueschel], axis=1) + np.where(normal, 0.0, 1.0)
        leit = np.full(anzahl, -1, np.int64)
        reihe = np.lexsort((d_mitte, self.bueschel))
        erste = np.unique(self.bueschel[reihe], return_index=True)
        leit[erste[0]] = reihe[erste[1]]
        # Zug zum Leithaar an gleicher Bogenlänge s (nicht an gleicher relativer Stelle): Seitlicher Zug ändert so
        # die Länge kaum. Jenseits seiner Länge wird das Leithaar geradeaus fortgesetzt.
        L = self.laenge
        u = np.linspace(0.0, 1.0, self.K)
        lh = leit[self.bueschel]
        s_rel = (u[None, :] * L[:, None]) / L[lh][:, None] * (self.K - 1)       # Stelle auf dem Leithaar (Index)
        i0 = np.clip(np.floor(s_rel).astype(np.int64), 0, self.K - 2)
        t = (s_rel - i0)[:, :, None]
        G = P[lh]
        ga, gb = np.take_along_axis(G, i0[:, :, None], 1), np.take_along_axis(G, i0[:, :, None] + 1, 1)
        ziel = ga + (gb - ga) * t
        # Zielkurve vom eigenen Wurzelort aus: anfangs parallel zum Leithaar, zur Spitze hin zu ihm hin
        ziel = ziel + (P[:, :1] - G[:, :1]) * (1.0 - u[None, :, None])
        g = zug[self.bueschel][:, None] * (u[None, :] ** 0.8)
        g[self.art == ART_VORLAEUFER] = 0.0
        g[self.art == ART_ABSTEHEND] *= 0.3
        g[np.arange(len(W)) == lh] = 0.0
        self.punkte = P + g[:, :, None] * (ziel - P)
        self.zug = zug
        self.zahl_bueschel = anzahl
        self.leithaar = leit

    def _laenge_halten(self, durchgaenge=6):
        """Länge und Kollision zusammen: abwechselnd Längenprojektion von der Wurzel zur Spitze (jeder Punkt im
        eigenen Abschnittsabstand zum vorigen, in Richtung seiner jetzigen Lage; "follow the leader") und Haut und
        Ohr. Büschelzug, Welle und Kollision dehnen oder stauchen sonst einzelne Haare; die Länge ist aber ein Feld
        der Beschreibung."""
        seg = (self.laenge / (self.K - 1))[:, None]
        for n in range(durchgaenge):
            self._aus_haut_und_ohr()
            P = self.punkte
            for i in range(1, self.K):
                d = P[:, i] - P[:, i - 1]
                d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
                P[:, i] = P[:, i - 1] + d * seg

    def _hinter_der_stirn(self, q, ueberhang=False):
        """Gestrichenes Haar bleibt hinter dem Stirnansatz (wie gekämmt): Punkte, die an Stirn oder Geheimratsecke
        vor die Linie geraten, werden in der Hautebene bis 1 mm hinter sie zurückgeschoben. Vorläufer stehen vor der
        Linie und bleiben, wo sie sind."""
        f = self.f
        M = len(self.wurzel)
        art = np.repeat(self.art, len(q) // M) if len(q) != M else self.art
        sp, sn, h = self.haut(q)
        s = f.ansatz(sp)
        # angehobenes Haar hängt sonst über die Linie (von vorn gesehen ragt es über Einbuchtungen der Stirnlinie,
        # K6): je mm Höhe 0,7 mm weiter hinter der Linie
        # (beim Wachsen, wo es die Richtung lenkt; danach nur noch 1 mm, sonst staucht es die Haare gegen die Länge)
        soll = 0.001 + (UEBERHANG if ueberhang else 0.0) * np.maximum(h, 0.0)
        vor = (s < soll) & (f.stirnbereich(sp) > 0.3) & (art != ART_VORLAEUFER)
        if vor.any():
            # nach innen: vor der Linie zu ihr hin, dahinter von ihr weg
            innen = f.zur_linie(sp[vor], sn[vor]) * np.where(s[vor] < 0.0, 1.0, -1.0)[:, None]
            q[vor] += innen * (soll[vor] - s[vor])[:, None]
        return q

    def _aus_haut_und_ohr(self):
        """Alle Punkte außer der Wurzel mindestens 0,5 mm über der Haut und außerhalb der Ohrmuscheln."""
        Q = self.punkte.reshape(-1, 3).copy()
        for _ in range(2):
            sp, sn, h = self.haut(Q)
            zu_tief = h < 0.0005
            Q[zu_tief] += sn[zu_tief] * (0.0005 - h[zu_tief])[:, None]
            Q = self.aus_dem_ohr(Q)
            if self.f.gestrichen():
                Q = self._hinter_der_stirn(Q)
        Q[np.arange(len(Q)) % self.K == 0] = self.punkte[:, 0]
        self.punkte = Q.reshape(self.punkte.shape)

    def _welle(self):
        z, h = self.z, self.b["haar"]
        A = h["krause"] * h["welle_laenge"]
        P = self.punkte
        d = np.gradient(P, axis=1)
        d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
        quer = np.cross(d, self.normale[:, None, :])
        quer /= np.maximum(np.linalg.norm(quer, axis=2, keepdims=True), 1e-9)
        s = np.linspace(0, 1, self.K)[None, :] * self.laenge[:, None]
        # die Haare eines Büschels wellen sich gemeinsam (Phase und Stärke je Büschel, je Haar nur wenig gestreut);
        # sonst streut die Welle die Spitzen und hebt das Zusammenlaufen wieder auf
        nb = self.zahl_bueschel
        phase = (z.uniform(0, 2 * np.pi, nb)[self.bueschel] + z.normal(0, 0.3, len(P)))[:, None]
        amp = A * (z.uniform(0.3, 1.0, nb)[self.bueschel] * z.uniform(0.85, 1.15, len(P)))[:, None] * \
            (s / np.maximum(self.laenge[:, None], 1e-6))
        self.punkte = P + quer * (amp * np.sin(2 * np.pi * s / h["welle_laenge"] + phase))[:, :, None]

    def breite(self):
        """Breite der Bänder (M × K): ein dargestelltes Haar steht für dichte / dargestellt echte Haare und ist so breit
        wie sie nebeneinander; Stärke je Haar, zur Spitze hin (u³) bis auf ein Drittel verjüngt."""
        h = self.b["haar"]
        b0 = h["durchmesser"] * h["dichte_je_cm2"] / h["dargestellt_je_cm2"]
        u = np.linspace(0.0, 1.0, self.K)
        return b0 * self.staerke[:, None] * (1.0 - (2.0 / 3.0) * u ** 3)[None, :]

    def deckung(self, orte, normalen, halb=0.003, pixel=0.00005, blick=None):
        """Deckung der Haut (0 … 1) als gerasterter Anteil: Je Ort ein Fleck von 2·halb Kantenlänge in der Hautebene;
        alle Abschnitte über ihm werden mit ihrer Bandbreite senkrecht auf die Ebene gelegt und gerastert. Überdecken
        sich Haare (Follikeleinheit, Büschel), zählt das wie in der Ansicht nur einmal. (Das frühere Maß
        1 − exp(−Länge·Breite) nahm unabhängig verteilte Haare an und überschätzte die Deckung deutlich.)
        blick: Richtung zum Betrachter (Einheitsvektor); dann wird längs des Blicks gelegt statt senkrecht zur Haut
        (Flecken, die vom Blick abgewandt sind, ergeben NaN)."""
        P = self.punkte
        B = self.breite()
        a, e = P[:, :-1].reshape(-1, 3), P[:, 1:].reshape(-1, 3)
        bb = (0.5 * (B[:, :-1] + B[:, 1:])).ravel()
        m = 0.5 * (a + e)
        baum = cKDTree(m)
        seg_max = float(np.linalg.norm(e - a, axis=1).max())
        zahl_px = int(round(2 * halb / pixel))
        aus = np.zeros(len(orte))
        for k in range(len(orte)):
            o, n = orte[k], normalen[k]
            if blick is not None:
                if n @ blick < 0.2:
                    aus[k] = np.nan
                    continue
                n = np.asarray(blick, np.float64)
            t1 = np.cross(n, [0.0, 1.0, 0.0] if abs(n[1]) < 0.9 else [1.0, 0.0, 0.0])
            t1 /= np.linalg.norm(t1)
            t2 = np.cross(n, t1)
            j = np.array(baum.query_ball_point(o, 0.04), np.int64)
            if len(j) == 0:
                continue
            ra, re = a[j] - o, e[j] - o
            ha, he = ra @ n, re @ n
            A2 = np.stack([ra @ t1, ra @ t2], 1)
            E2 = np.stack([re @ t1, re @ t2], 1)
            r = 0.5 * bb[j]
            nah = (np.abs(0.5 * (A2 + E2)).max(1) < halb + seg_max) & (np.maximum(ha, he) > -0.002)
            A2, E2, r = A2[nah], E2[nah], r[nah]
            # Abschnitte dicht abtasten (Schritt höchstens ein halbes Pixel), jeder Punkt deckt die Pixel in seinem
            # Radius (Nachbarschaft von 5 × 5 Pixeln)
            zahl = np.maximum(1, np.ceil(np.linalg.norm(E2 - A2, axis=1) / (0.5 * pixel)).astype(np.int64))
            i = np.repeat(np.arange(len(A2)), zahl + 1)
            t = (np.arange(len(i)) - np.repeat(np.cumsum(zahl + 1) - (zahl + 1), zahl + 1)) / np.repeat(zahl, zahl + 1)
            Q = A2[i] + (E2[i] - A2[i]) * t[:, None]
            rq = r[i]
            innen = np.abs(Q).max(1) < halb + 0.0003
            Q, rq = Q[innen], rq[innen]
            z0 = np.floor((Q + halb) / pixel).astype(np.int64)
            gedeckt = np.zeros((zahl_px, zahl_px), bool)
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    zx, zy = z0[:, 0] + dx, z0[:, 1] + dy
                    mitte = np.stack([zx, zy], 1) * pixel + 0.5 * pixel - halb
                    ok = (zx >= 0) & (zx < zahl_px) & (zy >= 0) & (zy < zahl_px) & \
                        (((mitte - Q) ** 2).sum(1) < rq * rq)
                    gedeckt[zy[ok], zx[ok]] = True
            aus[k] = gedeckt.mean()
        return aus

    # Kennzahlen --------------------------------------------------------------------------------------------
    def kennzahlen(self):
        P = self.punkte.reshape(-1, 3)
        _, _, h = self.haut(P)
        h = h.reshape(self.punkte.shape[:2])
        g = self.f.regionen(self.wurzel)
        aus = {"haare": int(len(self.wurzel)), "einheiten": int(self.zahl_einheiten), "bueschel": int(self.zahl_bueschel),
               "vorlaeufer": int((self.art == ART_VORLAEUFER).sum()), "abstehend": int((self.art == ART_ABSTEHEND).sum()),
               "unter_haut_mm": float(min(0.0, h.min()) * 1000)}
        for i, r in enumerate(self.f.REGIONEN):
            m = (g[:, i] > 0.8) & (self.art == ART_NORMAL)
            if m.sum() > 30:
                aus[f"hoehe_{r}_mm"] = [round(float(np.percentile(h[m].max(1), q)) * 1000, 1) for q in (50, 95)]
        return aus
