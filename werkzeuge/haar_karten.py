"""Haarkarten für den Figurenbaukasten (PERSONA, Stufe 3): Frisuren aus Strähnenkarten in drei Lagen.

Je Frisur (MakeHuman-Haarform, CC0) wachsen auf dem neutralen Kopf Leithaare (werkzeuge/mensch_bauen.py,
wachse_leithaare); entlang jedes Leithaars liegen Karten mit Strähnen aus dem Atlas (werkzeuge/haar_atlas.py):
  innen   breit und dicht (Atlas-Spalten 0–2), knapp über der Haarform
  Mitte   Strähnen mit Lücken (3–5), etwas darüber und leicht gedreht
  außen   lose Einzelhaare (6–7) an einem Teil der Leithaare, zur Spitze leicht abstehend
Die Karten liegen flach in Wuchsrichtung (Breite quer zur Haut), ihre Normalen sind die der Haarform (das Haar wird
als Volumen beleuchtet). Jede Ecke hängt am Körper (wie die Kleidung, werkzeuge/persona_kleidung.py) und folgt damit
jeder Kopfform; Knochen: Kopf. Je Ecke ist dazu das Leithaar und die Stelle darauf vermerkt (für die Physik).

Schreibt nach modelle/figuren/persona/:  haar.bin.gz (Anhänge, Fassung 2), haar.json (Frisuren)
Aufruf aus dem Projektordner:  python3 werkzeuge/haar_karten.py MH_DATA SYSTEM_ASSETS
"""
import gzip, json, random, struct, sys, zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mensch_bauen as mb  # noqa: E402
from persona_daten import schreibe_text  # noqa: E402
from persona_kleidung import Flaeche, MASSE  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona"
SPALTEN, REIHEN = 8, 2
# Lagen: (Abstand über der Haarform in m, Breite in m (von, bis), Atlas-Spalten, Anteil der Leithaare, Drehung, Abstehen)
LAGEN = [
    (0.0015, (0.026, 0.038), (0, 1, 2), 1.0, 0.0, 0.0),
    (0.0040, (0.014, 0.024), (3, 4, 5), 1.0, 0.08, 0.0),
    (0.0065, (0.010, 0.018), (6, 7), 0.35, 0.2, 0.008),
]
GLIEDER = 8


def neutraler_kopf(mh):
    """Neutraler Mann wie im Bauskript (Meter): Ecken, Boden, Maßstab, Gelenk-Hilfe."""
    v, vt, flaechen = mb.lies_obj(mh / "3dobjs" / "base.obj")
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    qnamen, qeltern, qwelt = mb.lies_quaternius()
    koerper_ids = sorted({i for g, e, _ in flaechen if g == "body" for i in e})
    vv, _, _ = mb.baue_koerper(mh, 1.0, 25, 0.5, 0.5, 0.5)
    boden = vv[koerper_ids, 1].min()
    J = {"kopf": lambda b: vv[skel["joints"][skel["bones"][b]["head"]]].mean(0),
         "schwanz": lambda b: vv[skel["joints"][skel["bones"][b]["tail"]]].mean(0), "boden": boden}
    s = (qwelt["pelvis"][1, 3] - qwelt["root"][1, 3]) / (mb.mh_ort("pelvis", J)[1] - boden)
    um = lambda q: (np.asarray(q) + np.array([0.0, -boden, 0.0])) * s
    return vv, flaechen, koerper_ids, um, s, um(mb.mh_ort("Head", J)), um(mb.mh_ort("neck_01", J))


def flussfeld(PH, tri_h, pvt, pf, kopf_mitte):
    """Gekämmte Richtung je Dreieck der Haarform: die Strähnen der MakeHuman-Textur laufen im Bild von oben nach unten
    (zum Haaransatz), also ist die Richtung die Ableitung der Lage nach der Bildhöhe. Über Nachbarn geglättet."""
    from scipy.spatial import cKDTree
    uv_tri = []
    for _, ecken, uvs in pf:
        for k in range(1, len(ecken) - 1):
            uv_tri.append((uvs[0], uvs[k], uvs[k + 1]))
    uv_tri = np.array(uv_tri)
    a, b, c = PH[tri_h[:, 0]], PH[tri_h[:, 1]], PH[tri_h[:, 2]]
    ta, tb, tc = pvt[uv_tri[:, 0]], pvt[uv_tri[:, 1]], pvt[uv_tri[:, 2]]
    e1, e2 = b - a, c - a
    du1, dv1 = (tb - ta)[:, 0], (tb - ta)[:, 1]
    du2, dv2 = (tc - ta)[:, 0], (tc - ta)[:, 1]
    det = du1 * dv2 - du2 * dv1
    det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    # dP/dv (OBJ: v nach oben), Bildhöhe nach unten: minus
    dpdv = (e2 * du1[:, None] - e1 * du2[:, None]) / det[:, None]
    fluss = -dpdv
    mitte = (a + b + c) / 3.0
    n = np.cross(e1, e2)
    n /= (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
    n[np.einsum("ij,ij->i", n, mitte - kopf_mitte) < 0] *= -1
    fluss -= n * np.einsum("ij,ij->i", fluss, n)[:, None]
    fluss /= (np.linalg.norm(fluss, axis=1)[:, None] + 1e-12)
    baum = cKDTree(mitte)
    for _ in range(3):           # glätten (die Textur hat Wirbel und Locken)
        _, nb = baum.query(mitte, k=8)
        g = fluss[nb].sum(1)
        g -= n * np.einsum("ij,ij->i", g, n)[:, None]
        fluss = g / (np.linalg.norm(g, axis=1)[:, None] + 1e-12)
    return mitte, n, fluss, baum


def wachse(PH, tri_h, pvt, pf, Vk, tri_k, kopf_mitte, gesicht, anzahl, lang, zufall_np):
    """Leithaare: Wurzeln auf der Kopfhaut unter der Haarform, Wuchs in der gekämmten Richtung (flussfeld) knapp
    über der Haarform, bis sie endet; nie in das Gesicht (gesicht: Punkt → True, wenn gesperrt)."""
    from scipy.spatial import cKDTree
    mitte, n_tri, fluss, baum = flussfeld(PH, tri_h, pvt, pf, kopf_mitte)
    baum_h = cKDTree(PH)
    nor_k = mb._ecken_normalen(Vk, tri_k, kopf_mitte)
    d, j = baum_h.query(Vk)
    bedeckt = (d < 0.045) & (np.einsum("ij,ij->i", PH[j] - Vk, nor_k) > -0.003)
    tri_b = np.array([t for t in tri_k if bedeckt[t].all()])
    wurzeln, nw, _ = mb.flaechen_punkte(Vk, tri_b, anzahl * 2, zufall_np)
    schritt = 0.003
    laenge_max = 0.7 if lang else 0.12
    haare = []
    for r in wurzeln:
        if len(haare) >= anzahl or gesicht(r):
            continue
        _, k = baum.query(r)
        p = mitte[k] + n_tri[k] * 0.0015 + (r - mitte[k]) - n_tri[k] * np.dot(r - mitte[k], n_tri[k])
        linie = [r, p.copy()]
        gelaufen = 0.0
        while gelaufen < laenge_max:
            dd, kk = baum.query(p, k=4)
            gw = 1.0 / (dd + 1e-4)
            f = (fluss[kk] * gw[:, None]).sum(0)
            if lang:
                f = f + np.array([0.0, -1.0, 0.0]) * 0.35
            nn = (n_tri[kk] * gw[:, None]).sum(0)
            nn /= (np.linalg.norm(nn) + 1e-9)
            f -= nn * np.dot(f, nn)
            f /= (np.linalg.norm(f) + 1e-9)
            q = p + f * schritt
            dq, kq = baum.query(q, k=4)
            gq = 1.0 / (dq + 1e-4)
            m_ = (mitte[kq] * gq[:, None]).sum(0) / gq.sum()
            seitlich = (q - m_) - nn * np.dot(q - m_, nn)
            if dq[0] > 0.02 or np.linalg.norm(seitlich) > 0.015 or gesicht(q):
                break
            q = m_ + seitlich + nn * 0.0015
            gelaufen += float(np.linalg.norm(q - p))
            p = q
            linie.append(p.copy())
        if gelaufen < 0.008:
            continue
        haare.append(np.array(linie))
    return haare


def karten_einer_frisur(PH, tri_h, leit, nor_fl, zufall):
    """Karten entlang der Leithaare: Ecken, Normalen, UV, Dreiecke, je Ecke (Leithaar, Stelle 0–1)."""
    from scipy.spatial import cKDTree
    baum = cKDTree(PH)
    P, N, UV, T, LH = [], [], [], [], []
    for lage, (abst, (b0, b1), spalten, anteil, dreh, absteh) in enumerate(LAGEN):
        for h, linie in enumerate(leit):
            if zufall.random() > anteil:
                continue
            linie = np.asarray(linie)
            # innere und mittlere Lage beginnen gut 1 cm vor der Wurzel (gegen die Wuchsrichtung, auf der Haarform):
            # so überlappen die Karten am Scheitel und am Wirbel, statt dort eine Lücke zu lassen
            if lage < 2 and len(linie) > 2:
                d0 = linie[2] - linie[1]
                d0 = d0 / (np.linalg.norm(d0) + 1e-9)
                vor = linie[1] - d0 * 0.012
                _, jv = baum.query(vor)
                vor = PH[jv] + nor_fl[jv] * 0.0015 + (vor - PH[jv]) - nor_fl[jv] * np.dot(vor - PH[jv], nor_fl[jv])
                linie = np.vstack([vor[None, :], linie[1:]])
            seg = np.linalg.norm(np.diff(linie, axis=0), axis=1)
            laenge = float(seg.sum())
            if laenge < 0.01:
                continue
            s_ = np.concatenate([[0.0], np.cumsum(seg)])
            ziele = np.linspace(0, s_[-1], GLIEDER + 1)
            mitte = np.stack([np.interp(ziele, s_, linie[:, a]) for a in range(3)], axis=1)
            breite = zufall.uniform(b0, b1) * (0.8 if laenge < 0.06 else 1.0)
            spalte = zufall.choice(spalten)
            reihe = 1 if laenge < 0.07 else 0
            winkel = zufall.uniform(-dreh, dreh)
            basis = len(P)
            for k in range(GLIEDER + 1):
                t = k / GLIEDER
                _, j = baum.query(mitte[k])
                n = nor_fl[j]
                d = (mitte[min(k + 1, GLIEDER)] - mitte[max(k - 1, 0)])
                d = d / (np.linalg.norm(d) + 1e-9)
                quer = np.cross(n, d)
                quer /= (np.linalg.norm(quer) + 1e-9)
                # leicht um die Wuchsrichtung gedreht (Lagen nicht alle flach), außen zur Spitze abstehend
                quer_d = quer * np.cos(winkel) + n * np.sin(winkel)
                p = mitte[k] + n * (abst + absteh * t * t)
                halb = breite * 0.5 * (1.0 - 0.35 * t)
                for sgn, u in ((-1, 0.0), (1, 1.0)):
                    P.append(p + quer_d * halb * sgn)
                    N.append(n)
                    UV.append(((spalte + 0.02 + 0.96 * u) / SPALTEN, (reihe + 0.005 + 0.99 * t) / REIHEN))
                    LH.append((h, t, lage))
            for k in range(GLIEDER):
                a = basis + 2 * k
                T += [(a, a + 2, a + 1), (a + 1, a + 2, a + 3)]
    return np.array(P), np.array(N), np.array(UV), np.array(T, dtype=np.int64), LH


def main():
    mh, sysa = Path(sys.argv[1]), Path(sys.argv[2])
    vv, flaechen, koerper_ids, um, s, kopf_gelenk, hals_gelenk = neutraler_kopf(mh)
    V = um(vv)
    tri_body = np.array(mb.dreiecke([e for g, e, _ in flaechen if g in ("body", "helper-hair")]))
    flaeche = Flaeche(V, tri_body)
    masse = {k: abs(vv[a][ax] - vv[b][ax]) for k, (a, b, ax) in MASSE.items()}
    kopf_ids = np.array([i for i in koerper_ids if V[i][1] > hals_gelenk[1] + 0.03])
    idx_ = {e: k for k, e in enumerate(kopf_ids)}
    tri_k = np.array([[idx_[a] for a in t] for t in mb.dreiecke([e for g, e, _ in flaechen if g == "body"]) if all(a in idx_ for a in t)])
    kopf_mitte = V[kopf_ids].mean(0)
    # Gesicht frei halten: unterhalb der Brauen (+1 cm) und vor den Ohren keine Haare
    pe_b, _, _, _, _ = mb.passe_proxy(sysa / "eyebrows" / "eyebrow001" / "eyebrow001.mhclo", vv)
    brauen = um(pe_b)
    brauen_y = float(brauen[:, 1].max()) + 0.01
    brauen_z = float(brauen[:, 2].min()) - 0.025
    gesicht = lambda q: q[1] < brauen_y and q[2] > brauen_z
    stuecke, info = [], {}
    for d in sorted((sysa / "hair").iterdir()):
        datei = d / f"{d.name}.mhclo"
        if not datei.exists():
            continue
        pe, bezug, pvt, pf, _ = mb.passe_proxy(datei, vv)
        PH = um(pe)
        tri_h = np.array(mb.dreiecke([e for _, e, _ in pf]))
        lang = d.name.startswith(("long", "braid", "ponytail", "bob", "afro"))
        zufall = random.Random(zlib.crc32(d.name.encode()))
        zufall_np = np.random.default_rng(zufall.randrange(1 << 30))
        leit = wachse(PH, tri_h, np.asarray(pvt), pf, V[kopf_ids], tri_k, kopf_mitte, gesicht, 380 if lang else 420,
                      lang, zufall_np)
        nor_h = mb._ecken_normalen(PH, tri_h, kopf_mitte)
        P, N, UV, T, LH = karten_einer_frisur(PH, tri_h, leit, nor_h, zufall)
        bindung = [flaeche.binde(p) for p in P]
        schl = f"haarkarten/{d.name}"
        stuecke.append((schl, P, N, UV, T, bindung, LH))
        info[schl] = {"frisur": d.name, "lang": lang, "leithaare": len(leit), "karten": len(T) // (GLIEDER * 2)}
        print(d.name, len(leit), "Leithaare,", len(T) // (GLIEDER * 2), "Karten,", len(P), "Ecken")
    with open(ZIEL / "haar.bin", "wb") as f:
        f.write(b"PRSA")
        f.write(struct.pack("<II", 2, len(stuecke)))
        for schl, P, N, UV, T, bindung, LH in stuecke:
            schreibe_text(f, schl)
            f.write(struct.pack("<I", len(P)))
            for idx, w, off in bindung:
                f.write(struct.pack("<3I3f3f", *[int(x) for x in idx], *[float(x) for x in w], *[float(x) for x in off / s]))
            for k in ("x", "y", "z"):
                a, b, _ = MASSE[k]
                f.write(struct.pack("<IIf", a, b, float(masse[k])))
            f.write(struct.pack("<I", len(P)))
            f.write(np.arange(len(P), dtype="<u4").tobytes())
            uv_obj = np.asarray(UV, np.float64).copy()
            uv_obj[:, 1] = 1.0 - uv_obj[:, 1]               # wie OBJ (v nach oben); die Anbindung dreht zurück
            f.write(uv_obj.astype("<f4").tobytes())
            f.write(struct.pack("<I", len(T)))
            f.write(T.astype("<u4").tobytes())
            # Knochen: nur der Kopf
            f.write(struct.pack("<I", 1))
            schreibe_text(f, "Head")
            for _ in range(len(P)):
                f.write(struct.pack("<4H4f", 0, 0, 0, 0, 1.0, 0.0, 0.0, 0.0))
            # Farben je Ecke: R Stelle auf dem Leithaar (0 Wurzel … 1 Spitze), G Nummer des Leithaars / 1000, B Lage
            # (0 innen, 0,5 Mitte, 1 außen)
            f.write(struct.pack("<B", 1))
            f.write(np.array([(t, h / 1000.0, lage / 2.0, 1.0) for h, t, lage in LH], "<f4").tobytes())
            f.write(struct.pack("<I", 0))
    (ZIEL / "haar.bin.gz").write_bytes(gzip.compress((ZIEL / "haar.bin").read_bytes(), 9))
    (ZIEL / "haar.bin").unlink()
    (ZIEL / "haar.json").write_text(json.dumps(info, indent=1))
    print(f"{len(stuecke)} Frisuren, {(ZIEL / 'haar.bin.gz').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
