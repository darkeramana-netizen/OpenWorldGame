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


def flussfeld(PH, tri_h, pvt, pf, kopf_mitte, deckung=None):
    """Gekämmte Richtung je Dreieck der Haarform: die Strähnen der MakeHuman-Textur laufen im Bild von oben nach unten
    (zum Haaransatz), also ist die Richtung die Ableitung der Lage nach der Bildhöhe. Über Nachbarn geglättet.
    deckung (Alpha der Textur, Bild): Dreiecke, wo die Textur kaum deckt (lose Flächen, die nur mit der Textur wie Haar
    aussehen), zählen nicht zur Haarform."""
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
    if deckung is not None:
        hoehe, breite = deckung.shape
        werte = []
        for g in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
            uv = ta * g[0] + tb * g[1] + tc * g[2]
            px = np.clip((uv[:, 0] % 1.0) * breite, 0, breite - 1).astype(int)
            py = np.clip((1.0 - uv[:, 1] % 1.0) * hoehe, 0, hoehe - 1).astype(int)
            werte.append(deckung[py, px])
        gut = np.mean(werte, axis=0) > 0.3
        mitte, n, fluss = mitte[gut], n[gut], fluss[gut]
    baum = cKDTree(mitte)
    for _ in range(3):           # glätten (die Textur hat Wirbel und Locken)
        _, nb = baum.query(mitte, k=8)
        g = fluss[nb].sum(1)
        g -= n * np.einsum("ij,ij->i", g, n)[:, None]
        fluss = g / (np.linalg.norm(g, axis=1)[:, None] + 1e-12)
    return mitte, n, fluss, baum


def wachse(PH, tri_h, pvt, pf, Vk, tri_k, kopf_mitte, gesicht, anzahl, lang, zufall_np, deckung=None, unten=None):
    """Leithaare: Wurzeln auf der Kopfhaut unter der Haarform, Wuchs in der gekämmten Richtung (flussfeld) knapp
    über der Haarform, bis sie endet; nie in das Gesicht (gesicht: Punkt → True, wenn gesperrt); unten: Höhe, bei der
    die Haare enden (Zopf: das Haar ist ab dem Nacken geflochten, das zeigt die Haarform selbst)."""
    from scipy.spatial import cKDTree
    mitte, n_tri, fluss, baum = flussfeld(PH, tri_h, pvt, pf, kopf_mitte, deckung)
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
            if dq[0] > 0.02 or np.linalg.norm(seitlich) > 0.015 or gesicht(q) or (unten is not None and q[1] < unten):
                break
            q = m_ + seitlich + nn * 0.0015
            gelaufen += float(np.linalg.norm(q - p))
            p = q
            linie.append(p.copy())
        if gelaufen < 0.008:
            continue
        haare.append(np.array(linie))
    return haare


# Bart: schmalere Karten, dicht an der Haut
BART_LAGEN = [
    (0.0008, (0.004, 0.007), (0, 1, 2), 1.0, 0.0, 0.0),
    (0.0020, (0.003, 0.005), (3, 4, 5), 1.0, 0.15, 0.0),
    (0.0032, (0.002, 0.0035), (6, 7), 0.5, 0.35, 0.002),
]


def karten_einer_frisur(PH, tri_h, leit, nor_fl, zufall, lagen=None, vorlauf=0.012):
    """Karten entlang der Leithaare: Ecken, Normalen, UV, Dreiecke, je Ecke (Leithaar, Stelle 0–1)."""
    from scipy.spatial import cKDTree
    baum = cKDTree(PH)
    P, N, UV, T, LH = [], [], [], [], []
    for lage, (abst, (b0, b1), spalten, anteil, dreh, absteh) in enumerate(lagen or LAGEN):
        for h, linie in enumerate(leit):
            if zufall.random() > anteil:
                continue
            linie = np.asarray(linie)
            # innere und mittlere Lage beginnen gut 1 cm vor der Wurzel (gegen die Wuchsrichtung, auf der Haarform):
            # so überlappen die Karten am Scheitel und am Wirbel, statt dort eine Lücke zu lassen
            if lage < 2 and len(linie) > 2:
                d0 = linie[2] - linie[1]
                d0 = d0 / (np.linalg.norm(d0) + 1e-9)
                vor = linie[1] - d0 * vorlauf
                _, jv = baum.query(vor)
                vor = PH[jv] + nor_fl[jv] * 0.0015 + (vor - PH[jv]) - nor_fl[jv] * np.dot(vor - PH[jv], nor_fl[jv])
                linie = np.vstack([vor[None, :], linie[1:]])
            seg = np.linalg.norm(np.diff(linie, axis=0), axis=1)
            laenge = float(seg.sum())
            if laenge < 0.003:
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
                    # kurze Karten (zweite Reihe des Atlas) haben Strähnen nur auf gut 60 % der Länge: nur diesen Teil
                    UV.append(((spalte + 0.02 + 0.96 * u) / SPALTEN, (reihe + 0.005 + (0.62 if reihe == 1 else 0.99) * t) / REIHEN))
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
        from PIL import Image
        hm_h = mb.lies_material(d / f"{d.name}.mhmat")
        tex = d / hm_h.get("diffuseTexture", f"{d.name}_diffuse.png")
        deckung = np.asarray(Image.open(tex).convert("RGBA"), np.float32)[:, :, 3] / 255.0 if tex.exists() else None
        leit = wachse(PH, tri_h, np.asarray(pvt), pf, V[kopf_ids], tri_k, kopf_mitte, gesicht, 380 if lang else 420,
                      lang, zufall_np, deckung, unten=float(kopf_gelenk[1]) if d.name.startswith("braid") else None)
        nor_h = mb._ecken_normalen(PH, tri_h, kopf_mitte)
        P, N, UV, T, LH = karten_einer_frisur(PH, tri_h, leit, nor_h, zufall)
        bindung = [flaeche.binde(p) for p in P]
        schl = f"haarkarten/{d.name}"
        stuecke.append((schl, P, N, UV, T, bindung, LH))
        info[schl] = {"frisur": d.name, "lang": lang, "leithaare": len(leit), "karten": len(T) // (GLIEDER * 2)}
        print(d.name, len(leit), "Leithaare,", len(T) // (GLIEDER * 2), "Karten,", len(P), "Ecken")
        # Haarform unter den Karten (die Haarform von MakeHuman) mit Leithaar und Stelle je Ecke: sie bewegt sich mit
        # den Karten (sonst bliebe z. B. der feste Schweif des Pferdeschwanzes im Wind stehen). Ecken weiter als 3 cm
        # von jedem Leithaar bleiben am Kopf (Stelle 0).
        from scipy.spatial import cKDTree as _Baum
        lp, lh = [], []
        for h, linie in enumerate(leit):
            linie = np.asarray(linie)
            seg = np.linalg.norm(np.diff(linie, axis=0), axis=1)
            s_ = np.concatenate([[0.0], np.cumsum(seg)])
            for k in range(len(linie)):
                lp.append(linie[k])
                lh.append((h, s_[k] / max(s_[-1], 1e-6)))
        baum_l = _Baum(np.array(lp))
        paare, quelle_f, uv_f, tri_f = {}, [], [], []
        for _, ecken, uvs in pf:
            ids = []
            for e, t in zip(ecken, uvs):
                if (e, t) not in paare:
                    paare[(e, t)] = len(quelle_f)
                    quelle_f.append(e)
                    uv_f.append((pvt[t][0], 1.0 - pvt[t][1]))
                ids.append(paare[(e, t)])
            for k in range(1, len(ids) - 1):
                tri_f.append((ids[0], ids[k], ids[k + 1]))
        P_f = PH[quelle_f]
        abst, naechst = baum_l.query(P_f)
        LH_f = [(lh[j][0], lh[j][1] if a < 0.03 else 0.0, 0) for a, j in zip(abst, naechst)]
        schl_f = f"haarform/{d.name}"
        stuecke.append((schl_f, P_f, nor_h[quelle_f], np.array(uv_f), np.array(tri_f, dtype=np.int64),
                        [flaeche.binde(p) for p in P_f], LH_f))
        info[schl_f] = {"frisur": d.name, "haarform": True}
    # Bart: Bartmaske der Haut (werkzeuge/mensch_bauen.py, bearbeite_haut) je Körperecke
    import tempfile
    from scipy.spatial import cKDTree
    koerper_fl = [(e, t) for g, e, t in flaechen if g == "body"]
    _, vt_all, _ = mb.lies_obj(mh / "3dobjs" / "base.obj")
    with tempfile.TemporaryDirectory() as tmp:
        hm = mb.lies_material(sysa / "skins" / "young_caucasian_male" / "young_caucasian_male.mhmat")
        _, masken = mb.bearbeite_haut(sysa / "skins" / "young_caucasian_male" / hm["diffuseTexture"], Path(tmp),
                                      koerper_fl, vt_all, V, kopf_gelenk, True, random.Random(1), {"bart": "0.5"})
    bart = masken["bart"]
    # Höhe des Mundes: die tiefste Ecke der Oberlippe ist etwa der Mundspalt (Mitte des Gesichts, vorn)
    vorn_mitte = [i for i in koerper_ids if abs(V[i][0] - kopf_mitte[0]) < 0.01 and V[i][2] > kopf_mitte[2] + 0.05
                  and abs(V[i][1] - kopf_gelenk[1]) < 0.12]
    nase_spitze = max(vorn_mitte, key=lambda i: V[i][2])
    mund_y = float(V[nase_spitze][1]) - 0.032
    tri_body = np.array(mb.dreiecke([e for e, _ in koerper_fl]))
    nor_body = mb._ecken_normalen(V, tri_body, kopf_mitte)
    baum_k = cKDTree(V[koerper_ids])
    ids_k = np.array(koerper_ids)
    for art, schwelle, anzahl, l0, l1 in (("voll", 0.25, 2400, 0.012, 0.024), ("kurz", 0.4, 2200, 0.004, 0.008)):
        tri_b = np.array([t for t in tri_body if bart[t].mean() > schwelle * 0.6])
        zufall = random.Random(zlib.crc32(art.encode()))
        zufall_np = np.random.default_rng(zufall.randrange(1 << 30))
        wz, nw, wahl = mb.flaechen_punkte(V, tri_b, anzahl * 4, zufall_np)
        mw = np.clip((bart[tri_b].mean(1)[wahl] - schwelle * 0.6) / (schwelle * 0.8), 0, 1)
        # sonst jede zweite Wurzel (die doppelte Zahl dient nur dem dichteren Schnurrbart)
        sonst = ~((wz[:, 1] > mund_y) & (wz[:, 2] > kopf_mitte[2] + 0.04))
        halb = zufall_np.random(len(wz)) < 0.5
        if art != "voll":            # kurzer Bart: über der Lippe nicht dichter als sonst (sonst ein dunkler Block)
            sonst = np.ones(len(wz), bool)
        weg = sonst & ~halb
        wz, nw, mw = wz[~weg], nw[~weg], mw[~weg]
        # über dem Mund (Schnurrbart) dichter: dort ist die Maske schmal und schwach, sonst bleiben nur Flecken
        oben = (wz[:, 1] > mund_y) & (wz[:, 2] > kopf_mitte[2] + 0.04) & (mw > 0.05)
        behalten = zufall_np.random(len(wz)) < np.where(oben, 0.9 if art == "voll" else 0.45, mw * mw * (3 - 2 * mw) * 0.6)
        mw = np.where(oben, np.maximum(mw, 0.7), mw)
        wz, nw, mw = wz[behalten], nw[behalten], mw[behalten]
        nw[np.einsum("ij,ij->i", nw, wz - kopf_mitte) < 0] *= -1
        hoch = wz[:, 1].max()
        leit_b = []
        for r, n, m_ in zip(wz, nw, mw):
            # vorn am Kinn länger, unter dem Kinn und an den Wangen kürzer, am Rand kürzer
            kinn = np.clip((r[2] - kopf_mitte[2] - 0.03) / 0.06, 0, 1) * np.clip((hoch - r[1]) / 0.06, 0, 1)
            L = zufall.uniform(l0, l1) * (1.0 + 0.8 * kinn) * (0.6 + 0.4 * m_) * (0.5 if n[1] < -0.4 else 1.0)
            d = np.array([0.0, -1.0, 0.3])
            # Schnurrbart (über dem Mund, vorn): kurz und zur Seite nach außen, nicht über die Lippen
            if r[1] > mund_y and r[2] > kopf_mitte[2] + 0.04:
                L *= 0.75
                d = np.array([np.sign(r[0] - kopf_mitte[0] + 1e-6) * 0.55, -0.8, 0.25])
            linie = [r]
            p = r.copy()
            for _ in range(6):
                _, j = baum_k.query(p)
                nn = nor_body[ids_k[j]]
                dd = d - nn * np.dot(d, nn)
                dd /= (np.linalg.norm(dd) + 1e-9)
                p = p + dd * (L / 6)
                _, j = baum_k.query(p)
                q = V[ids_k[j]]
                nn = nor_body[ids_k[j]]
                p = q + (p - q) - nn * np.dot(p - q, nn) + nn * 0.001
                linie.append(p.copy())
            leit_b.append(np.array(linie))
        P, N, UV, T, LH = karten_einer_frisur(V[koerper_ids], None, leit_b, nor_body[koerper_ids], zufall, BART_LAGEN, 0.003)
        bindung = [flaeche.binde(p) for p in P]
        schl = f"bartkarten/{art}"
        stuecke.append((schl, P, N, UV, T, bindung, LH))
        info[schl] = {"bart": art, "leithaare": len(leit_b), "karten": len(T) // (GLIEDER * 2)}
        print("Bart", art, len(leit_b), "Leithaare,", len(T) // (GLIEDER * 2), "Karten")
    # Bartschatten: dünne Schicht 0,4 mm über der Haut der Bartfläche; Deckung je Ecke aus der Bartmaske (Alpha der
    # Eckfarbe, weich zum Rand); tönt die Haut unter dem Bart dunkler, keine helle Haut zwischen den Karten
    fl_s = [(e, t) for e, t in koerper_fl if bart[e].mean() > 0.03]
    paare, quelle_s, uv_s, tri_s = {}, [], [], []
    for ecken, uvs in fl_s:
        ids = []
        for e, t in zip(ecken, uvs):
            if (e, t) not in paare:
                paare[(e, t)] = len(quelle_s)
                quelle_s.append(e)
                uv_s.append((vt_all[t][0], 1.0 - vt_all[t][1]))
            ids.append(paare[(e, t)])
        for k in range(1, len(ids) - 1):
            tri_s.append((ids[0], ids[k], ids[k + 1]))
    P_s = V[quelle_s] + nor_body[quelle_s] * 0.0004

    def schatten_alpha(e):
        a = float(np.clip(bart[e] * 2.0, 0, 1) ** 0.8)
        # über der Oberlippe dichter getönt (dort ist die Maske schwach, der Schnurrbart sonst strichig)
        if V[e][1] > mund_y and V[e][2] > kopf_mitte[2] + 0.04 and bart[e] > 0.04:
            a = max(a, 0.5 * float(np.clip((bart[e] - 0.04) / 0.1, 0, 1)))
        return a
    stuecke.append(("bartschatten/haut", P_s, nor_body[quelle_s], np.array(uv_s), np.array(tri_s, dtype=np.int64),
                    [flaeche.binde(p) for p in P_s],
                    [("farbe", 1.0, 1.0, 1.0, schatten_alpha(e)) for e in quelle_s]))
    info["bartschatten/haut"] = {"schatten": True}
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
            # (0 innen, 0,5 Mitte, 1 außen); Einträge ("farbe", r, g, b, a) werden unverändert geschrieben
            f.write(struct.pack("<B", 1))
            f.write(np.array([e[1:] if e[0] == "farbe" else (e[1], e[0] / 1000.0, e[2] / 2.0, 1.0) for e in LH],
                             "<f4").tobytes())
            f.write(struct.pack("<I", 0))
    (ZIEL / "haar.bin.gz").write_bytes(gzip.compress((ZIEL / "haar.bin").read_bytes(), 9))
    (ZIEL / "haar.bin").unlink()
    (ZIEL / "haar.json").write_text(json.dumps(info, indent=1))
    print(f"{len(stuecke)} Frisuren, {(ZIEL / 'haar.bin.gz').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
