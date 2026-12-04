"""Kopf des neutralen Grundkörpers für den Groom (PERSONA Haar, K2): Haut, Merkmale, Abtastung.

Alles in Metern wie im Bauskript (werkzeuge/mensch_bauen.py): Boden bei y = 0, Blick nach +z, die rechte Seite der
Figur bei −x. Die Haarhaube von MakeHuman (helper-hair) wird nicht benutzt: Der Groom hängt nur an der Haut (Gruppe
"body").

Merkmale (Kopf.merkmale), aus der Haut und den Brauen bestimmt:
  brauen_y      Oberkante der Brauen
  stirn_z       vorderster Punkt der Stirn über den Brauen
  scheitel_y    höchster Punkt des Kopfes
  ohr           Mitte der Ohrmuschel (rechts) und ihre Halbachsen (Höhe, Tiefe), aus dem Ohrenziel von MakeHuman
  mitte         Kopfmitte: auf der Höhe der Ohren, mittig zwischen Stirn und Hinterkopf
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mensch_bauen as mb  # noqa: E402
from persona_kleidung import Flaeche, MASSE  # noqa: E402


class Kopf:
    def __init__(self, mh: Path, sysa: Path):
        self.mh = mh
        v, vt, flaechen = mb.lies_obj(mh / "3dobjs" / "base.obj")
        skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
        _, _, qwelt = mb.lies_quaternius()
        self.koerper_ids = sorted({i for g, e, _ in flaechen if g == "body" for i in e})
        vv, _, _ = mb.baue_koerper(mh, 1.0, 25, 0.5, 0.5, 0.5)
        boden = vv[self.koerper_ids, 1].min()
        J = {"kopf": lambda b: vv[skel["joints"][skel["bones"][b]["head"]]].mean(0),
             "schwanz": lambda b: vv[skel["joints"][skel["bones"][b]["tail"]]].mean(0), "boden": boden}
        # Maßstab wie im Bauskript (Beckenhöhe wie bei Quaternius)
        self.s = (qwelt["pelvis"][1, 3] - qwelt["root"][1, 3]) / (mb.mh_ort("pelvis", J)[1] - boden)
        self.um = lambda q: (np.asarray(q) + np.array([0.0, -boden, 0.0])) * self.s
        self.V = self.um(vv)
        self.masse = {k: abs(vv[a][ax] - vv[b][ax]) for k, (a, b, ax) in MASSE.items()}
        self.kopf_gelenk = self.um(mb.mh_ort("Head", J))
        # Haut: Flächen der Gruppe body mit ihren UV (für Karten im UV-Raum der Haut, K5)
        self.vt = np.asarray(vt, np.float64)
        self.flaechen_haut = [(e, t) for g, e, t in flaechen if g == "body"]
        dreiecke, dreiecke_uv = [], []
        for e, t in self.flaechen_haut:
            for k in range(1, len(e) - 1):
                dreiecke.append((e[0], e[k], e[k + 1]))
                dreiecke_uv.append((t[0], t[k], t[k + 1]))
        self.tri = np.array(dreiecke, np.int64)
        self.tri_uv = np.array(dreiecke_uv, np.int64)
        self.mitte_grob = self.V[self.koerper_ids][self.V[self.koerper_ids, 1] > self.kopf_gelenk[1]].mean(0)
        self.nor = mb._ecken_normalen(self.V, self.tri, self.mitte_grob)
        self.flaeche = Flaeche(self.V, self.tri)
        self.baum = cKDTree(self.V[self.koerper_ids])
        self._merkmale(mh, sysa, vv)

    def _merkmale(self, mh: Path, sysa: Path, vv):
        V = self.V[self.koerper_ids]
        pe, _, _, _, _ = mb.passe_proxy(sysa / "eyebrows" / "eyebrow001" / "eyebrow001.mhclo", vv)
        brauen = self.um(pe)
        brauen_y = float(brauen[:, 1].max())
        kopf = V[V[:, 1] > self.kopf_gelenk[1] - 0.06]
        scheitel_y = float(kopf[:, 1].max())
        stirn = kopf[(kopf[:, 1] > brauen_y) & (np.abs(kopf[:, 0]) < 0.01)]
        stirn_z = float(stirn[:, 2].max())
        hinten_z = float(kopf[kopf[:, 1] > brauen_y, 2].min())
        # Ohrmuschel (rechts): die Ecken, die das Ziel "Ohren abstehend" von MakeHuman bewegt (mehr als 5 % der
        # größten Verschiebung); es bewegt nur die Muschel, nicht den Ansatz am Schädel. (Ein Schwellwert auf die
        # Breite des Kopfes erfasst auch den Schädel über dem Ohr und setzt das Ohr 1 cm zu hoch.)
        zeilen = [z.split() for z in (mh / "targets" / "ears" / "r-ear-flap-incr.target").read_text().splitlines()
                  if z and z[0].isdigit()]
        ids = np.array([int(z[0]) for z in zeilen])
        weg = np.linalg.norm(np.array([[float(x) for x in z[1:4]] for z in zeilen]), axis=1)
        ohr = self.V[ids[weg > 0.05 * weg.max()]]
        ohr_mitte = np.array([float(ohr[:, 0].min()) + 0.009, 0.5 * (ohr[:, 1].min() + ohr[:, 1].max()),
                              0.5 * (ohr[:, 2].min() + ohr[:, 2].max())])
        ohr_halb = np.array([0.5 * (ohr[:, 1].max() - ohr[:, 1].min()), 0.5 * (ohr[:, 2].max() - ohr[:, 2].min())])
        self.merkmale = {
            "brauen_y": brauen_y, "stirn_z": stirn_z, "hinten_z": hinten_z, "scheitel_y": scheitel_y,
            "ohr_mitte": ohr_mitte, "ohr_halb": ohr_halb, "ohr_oben_y": float(ohr[:, 1].max()),
            "ohr_unten_y": float(ohr[:, 1].min()),
            "mitte": np.array([0.0, float(ohr_mitte[1]), 0.5 * (stirn_z + hinten_z)]),
        }

    def kopfhaut_dreiecke(self):
        """Grobe Vorauswahl der Hautdreiecke, auf denen Haar wachsen könnte: Kopf oberhalb des Halses ohne Augen,
        Wangen und Nase. Die genaue Grenze setzt allein das Dichtefeld (felder.py); die Vorauswahl ist bewusst
        großzügig, damit sie den Haaransatz nirgends beschneidet."""
        m = self.merkmale
        c = self.V[self.tri].mean(1)
        hoch = c[:, 1] > m["ohr_unten_y"] - 0.04
        gesicht = (c[:, 2] > m["ohr_mitte"][2] + 0.07) & (c[:, 1] < m["brauen_y"] - 0.005)
        return np.nonzero(hoch & ~gesicht & (c[:, 1] < m["scheitel_y"] + 0.01))[0]

    def uv_inseln(self):
        """Nummer der UV-Insel je Hautdreieck (zusammenhängend über gemeinsame UV-Ecken). Die Gruppe body enthält
        neben der Haut auch den Mundinnenraum (eigene Insel); die Haut des Kopfes liegt auf einer Insel."""
        if not hasattr(self, "_inseln"):
            from scipy.sparse import coo_matrix
            from scipy.sparse.csgraph import connected_components
            n = len(self.tri_uv)
            ecken = self.tri_uv.ravel()
            zeilen = np.repeat(np.arange(n), 3)
            m = coo_matrix((np.ones(len(ecken)), (zeilen, ecken)), shape=(n, int(ecken.max()) + 1)).tocsr()
            _, self._inseln = connected_components(m @ m.T, directed=False)
        return self._inseln

    def mund_innen(self, mund_y, lippen_z):
        """Dreiecke des Mundinnenraums (eigene UV-Insel; Kopf und Hals liegen auf den Inseln von Kopf und Rumpf): die
        Insel des Dreiecks, das 4 cm hinter der Lippe in der Mitte des Mundes am nächsten liegt (näher an der Lippe
        liegen noch Dreiecke der Gesichtshaut: die Innenseite der Lippen gehört zur Insel des Kopfes)."""
        c = self.V[self.tri].mean(1)
        i = self.uv_inseln()
        j = np.argmin(np.linalg.norm(c - np.array([0.0, mund_y, lippen_z - 0.04]), axis=1))
        mitte = np.abs(c[:, 0]) < 0.01
        nase = np.nonzero(mitte)[0][np.argmax(c[mitte, 2])]
        assert i[j] != i[nase], "Mundinnenraum nicht gefunden (Insel des Gesichts)"
        return i == i[j]

    def abtasten(self, dreiecke, je_m2, zufall):
        """Gleichverteilte Punkte auf den Dreiecken (Anzahl nach Fläche): Orte, Normalen (glatt), Dreieck, Gewichte."""
        A = self.V[self.tri[dreiecke]]
        flaeche = 0.5 * np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1)
        n = int(round(flaeche.sum() * je_m2))
        wahl = zufall.choice(len(dreiecke), size=n, p=flaeche / flaeche.sum())
        r1, r2 = np.sqrt(zufall.random(n)), zufall.random(n)
        w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], axis=1)
        p = np.einsum("ij,ijk->ik", w, A[wahl])
        nn = np.einsum("ij,ijk->ik", w, self.nor[self.tri[dreiecke[wahl]]])
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        return p, nn, dreiecke[wahl], w

    def uv_von(self, dreiecke, w):
        """UV der Haut (wie OBJ, v nach oben) an Punkten auf Dreiecken (Dreiecksnummer, baryzentrische Gewichte)."""
        return np.einsum("ij,ijk->ik", w, self.vt[self.tri_uv[dreiecke]])

    def auf_haut(self, p):
        """Nächster Punkt der Haut (Ecke) und deren Normale: für das Wachsen über dem Kopf."""
        d, j = self.baum.query(p)
        ids = np.asarray(self.koerper_ids)[j]
        return self.V[ids], self.nor[ids], d

    def auf_haut_genau(self, p):
        """Nächster Punkt auf den Dreiecken der Haut (nicht nur an Ecken) und die geglättete Normale dort."""
        q, n = [], []
        for x in np.atleast_2d(p):
            ecken, w, off = self.flaeche.binde(x)
            q.append(x - off)
            nn = np.asarray(w) @ self.nor[list(ecken)]
            n.append(nn / np.linalg.norm(nn))
        return np.array(q), np.array(n)

