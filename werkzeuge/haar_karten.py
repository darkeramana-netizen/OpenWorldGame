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
    # Stützstellen: je Dreieck so viele, dass sie höchstens etwa 8 mm auseinanderliegen (große Dreiecke am Scheitel
    # langer Frisuren hatten sonst über 2 cm Abstand, die Leithaare brachen dort sofort ab: kahler Oberkopf)
    kante = np.maximum.reduce([np.linalg.norm(e1, axis=1), np.linalg.norm(e2, axis=1), np.linalg.norm(c - b, axis=1)])
    stufen = np.clip(np.ceil(kante / 0.008).astype(int), 1, 12)
    orte, nn, ff, uvs = [], [], [], []
    for st in np.unique(stufen):
        sel = np.where(stufen == st)[0]
        gew = [((i + 1 / 3) / st, (j + 1 / 3) / st) for i in range(st) for j in range(st - i)]
        for g1, g2 in gew:
            g0 = 1.0 - g1 - g2
            orte.append(a[sel] * g0 + b[sel] * g1 + c[sel] * g2)
            uvs.append(ta[sel] * g0 + tb[sel] * g1 + tc[sel] * g2)
            nn.append(n[sel])
            ff.append(fluss[sel])
    mitte, n, fluss, uv = np.vstack(orte), np.vstack(nn), np.vstack(ff), np.vstack(uvs)
    if deckung is not None:
        hoehe, breite = deckung.shape
        px = np.clip((uv[:, 0] % 1.0) * breite, 0, breite - 1).astype(int)
        py = np.clip((1.0 - uv[:, 1] % 1.0) * hoehe, 0, hoehe - 1).astype(int)
        gut = deckung[py, px] > 0.3
        mitte, n, fluss = mitte[gut], n[gut], fluss[gut]
    baum = cKDTree(mitte)
    for _ in range(3):           # glätten (die Textur hat Wirbel und Locken)
        _, nb = baum.query(mitte, k=8)
        g = fluss[nb].sum(1)
        g -= n * np.einsum("ij,ij->i", g, n)[:, None]
        fluss = g / (np.linalg.norm(g, axis=1)[:, None] + 1e-12)
    return mitte, n, fluss, baum


def wachse(PH, tri_h, pvt, pf, Vk, tri_k, kopf_mitte, gesicht, anzahl, lang, zufall_np, deckung=None, unten=None,
           fuell=0):
    """Leithaare: Wurzeln auf der Kopfhaut unter der Haarform, Wuchs in der gekämmten Richtung (flussfeld) knapp
    über der Haarform, bis sie endet; nie in das Gesicht (gesicht: Punkt → True, wenn gesperrt); unten: Höhe, bei der
    die Haare enden (Zopf: das Haar ist ab dem Nacken geflochten, das zeigt die Haarform selbst).
    fuell: so viele weitere Wurzeln, gleichmäßig auf der bedeckten Kopfhaut (für Füllsträhnen).
    Gibt (Leithaare, Füllwurzeln) zurück."""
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
    fw, _, _ = mb.flaechen_punkte(Vk, tri_b, max(fuell, 1) * 2, zufall_np)
    fw = np.array([w for w in fw if not gesicht(w)][:fuell]).reshape(-1, 3)
    return haare, fw


# Bart: schmalere Karten, dicht an der Haut
BART_LAGEN = [
    (0.0008, (0.0028, 0.0045), (0, 1, 2), 1.0, 0.25, 0.0),
    (0.0020, (0.0022, 0.0035), (3, 4, 5), 1.0, 0.4, 0.0),
    (0.0032, (0.002, 0.0035), (6, 7), 0.2, 0.35, 0.001),    # wenige lose Haare (viele zerfallen in Pünktchen)
]


def fuellstraehnen(leit, wurzeln, PH, nor_fl, sperre=None, versatz_max=0.02):
    """Füllsträhnen zwischen den Leithaaren (nur für die Darstellung): Jede beginnt an ihrer Wurzel (gleichmäßig auf
    der Kopfhaut verteilt) und folgt dem Leithaar mit der nächsten Wurzel, mit dem Versatz der Wurzeln (in der Fläche),
    der zur Spitze kleiner wird (Strähnen laufen wie Büschel zusammen); sie bewegt sich mit ihm (keine zusätzliche
    Physik). sperre: Punkt → True, wenn gesperrt (Gesicht); dort endet sie, ebenso wo sie sich mehr als 1,5 cm von der
    Haarform entfernt (sonst hingen z. B. am Ohr Strähnen als Koteletten herab). Wurzeln weiter als versatz_max vom
    nächsten Leithaar bleiben leer.
    Gibt (Linien, Leithaar je Linie, Stellen je Linie) zurück, die Leithaare selbst zuerst. Stellen: je Punkt der Linie
    die Stelle auf ihrem Leithaar (0 Wurzel … 1 Spitze, nach Länge); eine gekürzte Füllsträhne endet so nicht bei 1,
    sondern dort, wo sie am Leithaar endet (sonst folgte ihr Ende in der Bewegung der Spitze des Leithaars)."""
    from scipy.spatial import cKDTree
    baum = cKDTree(PH)
    linien, zu = [np.asarray(l_) for l_ in leit], list(range(len(leit)))
    stellen = [stellen_auf(l_) for l_ in linien]
    if len(leit) == 0 or len(wurzeln) == 0:
        return linien, zu, stellen
    baum_w = cKDTree(np.array([np.asarray(l_)[0] for l_ in leit]))
    _, naechst = baum_w.query(wurzeln)
    for w, h in zip(wurzeln, naechst):
        l_ = np.asarray(leit[h])
        if len(l_) < 3:
            continue
        _, jj = baum.query(l_)
        nn = nor_fl[jj]
        o = w - l_[0]
        if np.linalg.norm(o) > versatz_max:
            continue
        ok = o[None, :] - nn * (nn @ o)[:, None]
        t = np.linspace(0.0, 1.0, len(l_))
        q = l_ + ok * (1.0 - 0.6 * t)[:, None]
        q[0] = w
        abst_f, _ = baum.query(q)
        weg = [k for k in range(2, len(q)) if abst_f[k] > 0.015]
        if weg:
            q = q[:weg[0]]
        if sperre is not None:
            gesperrt = [k for k in range(1, len(q)) if sperre(q[k])]
            if gesperrt:
                q = q[:gesperrt[0]]
        if len(q) >= 3:
            linien.append(q)
            zu.append(int(h))
            stellen.append(stellen[h][:len(q)])
    return linien, zu, stellen


def stellen_auf(linie):
    """Stelle jedes Punkts auf der Linie nach Länge (0 … 1)."""
    seg = np.linalg.norm(np.diff(np.asarray(linie), axis=0), axis=1)
    s_ = np.concatenate([[0.0], np.cumsum(seg)])
    return s_ / max(float(s_[-1]), 1e-9)


# je Lage zusätzliche zufällige Anhebung einer Karte (m): Strähnen liegen nicht alle gleich hoch, so entsteht Volumen
# mit Schatten zwischen den Strähnen statt einer glatten Kappe
HUB = (0.0, 0.003, 0.005)


def karten_einer_frisur(PH, tri_h, leit, nor_fl, zufall, lagen=None, vorlauf=0.012, spitze=0.35, woelbung=0.0,
                        hub=(0.0, 0.0, 0.0), zuordnung=None, breite_faktor=1.0, stellen=None):
    """Karten entlang der Leithaare: Ecken, Normalen, UV, Dreiecke, je Ecke (Leithaar, Stelle 0–1).
    spitze: um diesen Anteil wird die Karte zur Spitze schmaler (Bart stärker: kurze Karten wirken sonst eckig).
    woelbung: Querschnitt gewölbt (Mitte um diesen Anteil der Breite angehoben, drei Ecken je Glied) wie ein Büschel;
    0 für flache Karten (Bart). hub: je Lage zufällige Anhebung der ganzen Karte bis zu diesem Wert.
    zuordnung: Leithaar je Linie (Füllsträhnen folgen einem Leithaar), sonst die Nummer der Linie; breite_faktor:
    Kartenbreite (schmaler, wenn Füllsträhnen die Fläche mit decken); stellen: je Linie und Punkt die Stelle auf dem
    Leithaar (für die Physik; sonst die Stelle auf der Linie selbst).
    Die Zahl der Karten steht danach in karten_einer_frisur.zahl."""
    karten_einer_frisur.zahl = 0
    from scipy.spatial import cKDTree
    baum = cKDTree(PH)
    P, N, UV, T, LH = [], [], [], [], []
    for lage, (abst, (b0, b1), spalten, anteil, dreh, absteh) in enumerate(lagen or LAGEN):
        for nr, linie in enumerate(leit):
            if zufall.random() > anteil:
                continue
            h = zuordnung[nr] if zuordnung is not None else nr
            linie = np.asarray(linie)
            st = np.asarray(stellen[nr]) if stellen is not None else stellen_auf(linie)
            # innere und mittlere Lage beginnen gut 1 cm vor der Wurzel (gegen die Wuchsrichtung, auf der Haarform):
            # so überlappen die Karten am Scheitel und am Wirbel, statt dort eine Lücke zu lassen
            # Liegt die Haarform weit über der Wurzel (Scheitel langer Frisuren, bis 4 cm), beginnt die Karte an der
            # Wurzel selbst und steigt zur Haarform auf, mit etwas Vorlauf über den Scheitel (sonst ein kahler Streifen)
            sprung = float(np.linalg.norm(linie[1] - linie[0])) if len(linie) > 2 else 0.0
            if lage < 2 and sprung > 0.008:
                d0 = linie[1] - linie[0]
                d0 = d0 / (np.linalg.norm(d0) + 1e-9)
                linie = np.vstack([(linie[0] - d0 * 0.006)[None, :], linie[0][None, :], linie[1:]])
                st = np.concatenate([[0.0], st])
            elif lage < 2 and len(linie) > 2:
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
            # Glieder bei langen Strähnen zur Wurzel dichter (dort biegt sich das Haar um den Kopf; gleich lange Glieder
            # von 8 cm schnitten durch die Haarform), unten, wo es gerade hängt, länger
            exp_ = 1.0 + float(np.clip((laenge - 0.15) / 0.3, 0.0, 1.0))
            ziele = s_[-1] * np.linspace(0.0, 1.0, GLIEDER + 1) ** exp_
            mitte = np.stack([np.interp(ziele, s_, linie[:, a]) for a in range(3)], axis=1)
            stelle = np.interp(ziele, s_, st)          # Stelle auf dem Leithaar je Glied (Physik)
            breite = zufall.uniform(b0, b1) * (0.8 if laenge < 0.06 else 1.0) * breite_faktor
            spalte = zufall.choice(spalten)
            reihe = 1 if laenge < 0.07 else 0
            # Im Atlas beginnen die Haare gestaffelt (bis 14 % der Kartenlänge): bei langen Karten so viel davon
            # überspringen, dass die Staffelung etwa 1,5 cm lang bleibt (sonst bis 9 cm fast durchsichtig: kahler Scheitel)
            v0 = max(0.0, 0.14 - 0.015 / laenge) if reihe == 0 else 0.0
            winkel = zufall.uniform(-dreh, dreh)
            heben = zufall.uniform(0.0, hub[min(lage, len(hub) - 1)])
            spalten_u = ((-1, 0.0), (0, 0.5), (1, 1.0)) if woelbung > 0 else ((-1, 0.0), (1, 1.0))
            je = len(spalten_u)
            karten_einer_frisur.zahl += 1
            basis = len(P)
            for k in range(GLIEDER + 1):
                t = float(ziele[k] / max(s_[-1], 1e-9))       # Stelle auf der Strähne (Länge), auch für die Physik
                _, j = baum.query(mitte[k])
                n = nor_fl[j]
                d = (mitte[min(k + 1, GLIEDER)] - mitte[max(k - 1, 0)])
                d = d / (np.linalg.norm(d) + 1e-9)
                quer = np.cross(n, d)
                quer /= (np.linalg.norm(quer) + 1e-9)
                # leicht um die Wuchsrichtung gedreht (Lagen nicht alle flach), außen zur Spitze abstehend
                quer_d = quer * np.cos(winkel) + n * np.sin(winkel)
                p = mitte[k] + n * (abst + absteh * t * t + heben * min(1.0, t * 3.0))
                halb = breite * 0.5 * (1.0 - spitze * t)
                for sgn, u in spalten_u:
                    P.append(p + quer_d * halb * sgn + n * (breite * woelbung * (1 - sgn * sgn)))
                    N.append(n)
                    # kurze Karten (zweite Reihe des Atlas) haben Strähnen nur auf gut 60 % der Länge: nur diesen Teil
                    UV.append(((spalte + 0.02 + 0.96 * u) / SPALTEN, (reihe + 0.005 + v0 + ((0.62 if reihe == 1 else 0.99) - v0) * t) / REIHEN))
                    LH.append((h, float(stelle[k]), lage))
            for k in range(GLIEDER):
                for q in range(je - 1):
                    a = basis + je * k + q
                    T += [(a, a + je, a + 1), (a + 1, a + je, a + je + 1)]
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
    # seitlich nur so breit wie die Brauen: langes Haar fällt neben dem Gesicht herab (vorher endete es dort schon auf
    # Augenhöhe, darunter sah man nur die glatte Haarform)
    brauen_x = float(np.abs(brauen[:, 0] - kopf_mitte[0]).max()) + 0.004
    gesicht = lambda q: q[1] < brauen_y and q[2] > brauen_z and abs(q[0] - kopf_mitte[0]) < brauen_x
    # kurzes Haar: endet gut 2 cm über den Brauen (sonst hängen einzelne Strähnen als Spitze in die Stirn)
    stirn = lambda q: q[1] < brauen_y + 0.02 and q[2] > brauen_z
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
        leit, fuell_w = wachse(PH, tri_h, np.asarray(pvt), pf, V[kopf_ids], tri_k, kopf_mitte, gesicht if lang else stirn,
                               380 if lang else 420, lang, zufall_np, deckung,
                               unten=float(kopf_gelenk[1]) if d.name.startswith("braid") else None,
                               fuell=760 if lang else 420)
        nor_h = mb._ecken_normalen(PH, tri_h, kopf_mitte)
        print(d.name, "Leithaare: mittlere Länge %.1f cm, längstes %.1f cm" % (
            100 * np.mean([np.linalg.norm(np.diff(l_, axis=0), axis=1).sum() for l_ in leit]),
            100 * max(np.linalg.norm(np.diff(l_, axis=0), axis=1).sum() for l_ in leit)))
        # Füllsträhnen: langes Haar doppelt, kurzes einfach so viele wie Leithaare (decken den Oberkopf, der sonst nur
        # die glatte Haarform zeigt)
        linien, zuordnung, stellen = fuellstraehnen(leit, fuell_w, PH, nor_h, gesicht if lang else stirn, 0.03 if lang else 0.012)
        P, N, UV, T, LH = karten_einer_frisur(PH, tri_h, linien, nor_h, zufall, woelbung=0.15, hub=HUB,
                                              zuordnung=zuordnung, breite_faktor=0.65 if lang else 0.75, stellen=stellen)
        bindung = [flaeche.binde(p) for p in P]
        schl = f"haarkarten/{d.name}"
        stuecke.append((schl, P, N, UV, T, bindung, LH))
        info[schl] = {"frisur": d.name, "lang": lang, "leithaare": len(leit), "straehnen": len(linien),
                      "karten": karten_einer_frisur.zahl}
        print(d.name, len(leit), "Leithaare,", karten_einer_frisur.zahl, "Karten,", len(P), "Ecken")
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
        wz, nw, wahl = mb.flaechen_punkte(V, tri_b, anzahl * 8, zufall_np)
        mw = np.clip((bart[tri_b].mean(1)[wahl] - schwelle * 0.6) / (schwelle * 0.8), 0, 1)
        # sonst jede vierte Wurzel (die vierfache Zahl dient nur dem dichteren Schnurrbart)
        sonst = ~((wz[:, 1] > mund_y) & (wz[:, 2] > kopf_mitte[2] + 0.04))
        halb = zufall_np.random(len(wz)) < 0.25
        if art != "voll":            # kurzer Bart: über der Lippe nur doppelt so dicht (sonst ein dunkler Block)
            sonst = sonst | (zufall_np.random(len(wz)) < 0.5)
        weg = sonst & ~halb
        wz, nw, mw = wz[~weg], nw[~weg], mw[~weg]
        # über dem Mund (Schnurrbart) dichter: dort ist die Maske schmal und schwach, sonst bleiben nur Flecken
        oben = (wz[:, 1] > mund_y) & (wz[:, 2] > kopf_mitte[2] + 0.04) & (mw > 0.05)
        behalten = zufall_np.random(len(wz)) < np.where(oben, 0.9 if art == "voll" else 0.45, mw * mw * (3 - 2 * mw) * 0.6)
        wz, nw, mw = wz[behalten], nw[behalten], mw[behalten]
        nw[np.einsum("ij,ij->i", nw, wz - kopf_mitte) < 0] *= -1
        hoch = wz[:, 1].max()
        leit_b = []
        for r, n, m_ in zip(wz, nw, mw):
            # vorn am Kinn länger, unter dem Kinn und an den Wangen kürzer, am Rand kürzer
            kinn = np.clip((r[2] - kopf_mitte[2] - 0.03) / 0.06, 0, 1) * np.clip((hoch - r[1]) / 0.06, 0, 1)
            # zum Rand der Bartfläche kürzer (weicher Übergang zur Haut statt harter Kante)
            L = zufall.uniform(l0, l1) * (1.0 + 0.8 * kinn) * (0.3 + 0.7 * m_) * (0.5 if n[1] < -0.4 else 1.0)
            d = np.array([0.0, -1.0, 0.3])
            # Schnurrbart (über dem Mund, vorn): kurz und zur Seite nach außen, nicht über die Lippen
            if r[1] > mund_y and r[2] > kopf_mitte[2] + 0.04:
                L *= 0.85
                d = np.array([np.sign(r[0] - kopf_mitte[0] + 1e-6) * 0.35, -0.9, 0.25])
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
        P, N, UV, T, LH = karten_einer_frisur(V[koerper_ids], None, leit_b, nor_body[koerper_ids], zufall, BART_LAGEN, 0.003, 0.7)
        bindung = [flaeche.binde(p) for p in P]
        schl = f"bartkarten/{art}"
        stuecke.append((schl, P, N, UV, T, bindung, LH))
        info[schl] = {"bart": art, "leithaare": len(leit_b), "karten": karten_einer_frisur.zahl}
        print("Bart", art, len(leit_b), "Leithaare,", karten_einer_frisur.zahl, "Karten")
    # Bartschatten: dünne Schicht 0,4 mm über der Haut der Bartfläche; Deckung je Ecke aus der Bartmaske (Alpha der
    # Eckfarbe, weich zum Rand); tönt die Haut unter dem Bart dunkler, keine helle Haut zwischen den Karten
    fl_s = [(e, t) for e, t in koerper_fl if bart[e].mean() > 0.015]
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

    # Bartmaske für den Schatten über die Nachbarn geglättet: weicher, breiter Übergang zur Haut statt harter Kante
    glatt = np.asarray(bart, np.float64).copy()
    nachbarn = [[] for _ in range(len(V))]
    for a_, b_, c_ in tri_body:
        nachbarn[a_] += [b_, c_]
        nachbarn[b_] += [a_, c_]
        nachbarn[c_] += [a_, b_]
    for _ in range(6):
        neu_g = glatt.copy()
        for i in set(int(e) for e in quelle_s):
            if nachbarn[i]:
                neu_g[i] = 0.5 * glatt[i] + 0.5 * float(np.mean(glatt[nachbarn[i]]))
        glatt = neu_g

    # Abstand (in Kanten) zum Rand der Schicht: dort läuft die Deckung auf null aus, sonst bleibt eine harte, gezackte
    # Kante entlang der Dreiecke
    from collections import Counter, deque
    kanten = Counter()
    for ecken, _ in fl_s:
        for k in range(len(ecken)):
            kanten[tuple(sorted((ecken[k], ecken[(k + 1) % len(ecken)])))] += 1
    nb_s = {}
    for (a_, b_), _ in kanten.items():
        nb_s.setdefault(a_, set()).add(b_)
        nb_s.setdefault(b_, set()).add(a_)
    rand_abst = {e: 0 for (a_, b_), z in kanten.items() if z == 1 for e in (a_, b_)}
    schlange = deque(rand_abst)
    while schlange:
        e = schlange.popleft()
        for f in nb_s[e]:
            if f not in rand_abst:
                rand_abst[f] = rand_abst[e] + 1
                schlange.append(f)

    def schatten_alpha(e):
        g = float(np.clip((glatt[e] - 0.03) / 0.35, 0, 1))
        a = g * g * (3 - 2 * g)
        # über der Oberlippe dichter getönt (dort ist die Maske schwach, der Schnurrbart sonst strichig)
        if V[e][1] > mund_y and V[e][2] > kopf_mitte[2] + 0.04 and bart[e] > 0.04:
            g2 = float(np.clip((glatt[e] - 0.02) / 0.08, 0, 1))
            a = max(a, g2 * g2 * (3 - 2 * g2))
            # die Oberlippe ist schmal (Rand an Nase und Lippe): kürzer ausblenden als an den Wangen
            r = min(1.0, rand_abst.get(e, 9) / 2.0)
            return a * r * (2 - r)
        r = min(1.0, rand_abst.get(e, 9) / 3.0)
        return a * r * r * (3 - 2 * r)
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
            # Daten je Ecke (Kennung 2: in voller Genauigkeit, die Engine gibt sie als CUSTOM0 mit, denn Eckfarben
            # haben nur 8 Bit): x Stelle auf dem Leithaar (0 Wurzel … 1 Spitze), y Nummer des Leithaars, z Lage
            # (0 innen, 0,5 Mitte, 1 außen), w 1. Reine Farbteile (nur Einträge ("farbe", r, g, b, a), z. B. der
            # Bartschatten) bleiben Kennung 1.
            nur_farbe = all(e[0] == "farbe" for e in LH)
            f.write(struct.pack("<B", 1 if nur_farbe else 2))
            f.write(np.array([e[1:] if e[0] == "farbe" else (e[1], float(e[0]), e[2] / 2.0, 1.0) for e in LH],
                             "<f4").tobytes())
            f.write(struct.pack("<I", 0))
    (ZIEL / "haar.bin.gz").write_bytes(gzip.compress((ZIEL / "haar.bin").read_bytes(), 9))
    (ZIEL / "haar.bin").unlink()
    (ZIEL / "haar.json").write_text(json.dumps(info, indent=1))
    print(f"{len(stuecke)} Frisuren, {(ZIEL / 'haar.bin.gz').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
