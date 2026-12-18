"""Baut realistische Menschen aus dem MakeHuman-Grundkörper (CC0) für szenen/figuren/figur.gd.

Quelle: MakeHuman 1.x (https://github.com/makehumancommunity/makehuman, Ordner makehuman/data: base.obj, Ziele in
targets/macrodetails, Skelett rigs/default.mhskel mit default_weights.mhw) und die MakeHuman-Systemassets
(makehuman_system_assets_cc0.zip von files.makehumancommunity.org: Haut, Haare, Augen, Brauen, Wimpern). Alles CC0.

Ablauf:
  1. Grundkörper laden (Dezimeter, A-Haltung), Makro-Ziele wie in MakeHuman mischen (Geschlecht, Alter, Muskeln,
     Gewicht, Größe, Herkunft).
  2. Haare, Augen, Brauen und Wimpern als Proxies anpassen (.mhclo: jede Ecke hängt an drei Ecken des Körpers).
  3. Kleidung aus der Hilfsgeometrie des Grundkörpers schneiden (Strumpfhose, Rock) – Kittel, Beinlinge, Gürtel, Schuhe;
     die Haut darunter fällt weg.
  4. An das Skelett der Quaternius-Figuren binden (65 Knochen wie modelle/figuren/Superhero_Male_FullBody.gltf), damit
     die vorhandenen Animationen (modelle/figuren/animationen.glb) laufen: Die Knochen behalten Ausrichtung und
     Ruhelage (T-Haltung) der Quaternius-Figur, ihre Längen kommen vom MakeHuman-Körper. Die Bindungsmatrizen
     beschreiben die A-Haltung des Körpers; die Gewichte kommen aus dem MakeHuman-Skelett (163 Knochen, auf die 65
     Quaternius-Knochen zusammengelegt). Der Körper wird so skaliert, dass das Becken so hoch sitzt wie bei Quaternius.
  5. Als glTF nach modelle/figuren/menschen/<name>/ schreiben.

Aufruf aus dem Projektordner (braucht numpy, Pillow):
    python3 werkzeuge/mensch_bauen.py MH_DATA SYSTEM_ASSETS name [geschlecht=1 alter=25 muskeln=0.5 gewicht=0.5
                                      groesse=0.5 haut=young_caucasian_male haare=short02 augen=brown brauen=eyebrow001]
MH_DATA: Ordner makehuman/data aus dem MakeHuman-Repository, SYSTEM_ASSETS: entpacktes Systemasset-Paket.
Weitere Angaben: kleidung=kittel|kleid|keine, ueber=schuerze|lederschuerze|wappenrock, panzer=kettenhemd,
umhang=1 (Wollumhang über dem Rücken, Farbe umhangfarbe=r,g,b), kittelfarbe, flicken, bart_art.
Beschaffen (beides CC0): git clone --depth 1 --filter=blob:none --sparse
https://github.com/makehumancommunity/makehuman.git, dann git sparse-checkout set makehuman/data/3dobjs
makehuman/data/targets/macrodetails makehuman/data/rigs; Systemassets: makehuman_system_assets_cc0.zip von
https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/ entpacken.
"""
import json, os, sys, shutil
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
try:
    import meshoptimizer as mo
except ImportError:
    mo = None

REPO = Path(__file__).resolve().parent.parent
Q_KOERPER = REPO / "modelle" / "figuren" / "Superhero_Male_FullBody.gltf"


# ---------- MakeHuman lesen ----------

def lies_obj(datei):
    """Ecken, UV, Flächen (Liste von (Gruppe, [Ecken], [UV])) einer OBJ-Datei."""
    v, vt, f = [], [], []
    gruppe = ""
    for z in open(datei, encoding="utf-8", errors="replace"):
        t = z.split()
        if not t:
            continue
        if t[0] == "v":
            v.append([float(x) for x in t[1:4]])
        elif t[0] == "vt":
            vt.append([float(x) for x in t[1:3]])
        elif t[0] == "g":
            gruppe = t[1] if len(t) > 1 else ""
        elif t[0] == "f":
            ecken = [int(x.split("/")[0]) - 1 for x in t[1:]]
            uvs = [int(x.split("/")[1]) - 1 if "/" in x and x.split("/")[1] else -1 for x in t[1:]]
            f.append((gruppe, ecken, uvs))
    return np.array(v, np.float64), np.array(vt, np.float64), f


def lies_ziel(datei):
    idx, d = [], []
    for z in open(datei, encoding="utf-8", errors="replace"):
        if z.startswith("#") or not z.strip():
            continue
        t = z.split()
        idx.append(int(t[0])); d.append([float(x) for x in t[1:4]])
    return np.array(idx, dtype=np.int64), np.array(d, dtype=np.float64).reshape(-1, 3)


def makro_gewichte(geschlecht, alter_jahre, muskeln, gewicht):
    """Gewichte der Makro-Ziele wie in MakeHuman (apps/humanmodifier.py, MacroModifier)."""
    g = {"female": 1.0 - geschlecht, "male": geschlecht}
    if alter_jahre < 25:
        a = 0.1875 + (alter_jahre - 11) / (25 - 11) * (0.5 - 0.1875) if alter_jahre >= 11 else (alter_jahre - 1) / 10 * 0.1875
    else:
        a = 0.5 + (alter_jahre - 25) / (90 - 25) * 0.5
    a = min(max(a, 0.0), 1.0)
    if a < 0.1875:
        al = {"baby": (0.1875 - a) / 0.1875, "child": a / 0.1875}
    elif a < 0.5:
        c = (0.5 - a) / (0.5 - 0.1875)
        al = {"child": c, "young": 1.0 - c}
    else:
        al = {"young": (1.0 - a) / 0.5, "old": (a - 0.5) / 0.5}
    def drei(x, namen):
        if x < 0.5:
            return {namen[0]: (0.5 - x) * 2.0, namen[1]: 1.0 - (0.5 - x) * 2.0}
        return {namen[1]: 1.0 - (x - 0.5) * 2.0, namen[2]: (x - 0.5) * 2.0}
    mu = drei(muskeln, ("minmuscle", "averagemuscle", "maxmuscle"))
    ge = drei(gewicht, ("minweight", "averageweight", "maxweight"))
    return g, al, mu, ge


def baue_koerper(mh, geschlecht, alter, muskeln, gewicht, groesse, herkunft="caucasian"):
    v, vt, f = lies_obj(mh / "3dobjs" / "base.obj")
    g, al, mu, ge = makro_gewichte(geschlecht, alter, muskeln, gewicht)
    ziele = mh / "targets" / "macrodetails"
    neu = v.copy()
    def addiere(datei, w):
        if w <= 1e-4 or not datei.exists():
            return
        i, d = lies_ziel(datei)
        neu[i] += d * w
    for gn, gw in g.items():
        for an, aw in al.items():
            addiere(ziele / f"{herkunft}-{gn}-{an}.target", gw * aw)
            for mn, mw in mu.items():
                for wn, ww in ge.items():
                    addiere(ziele / f"universal-{gn}-{an}-{mn}-{wn}.target", gw * aw * mw * ww)
                    if groesse != 0.5:
                        hn = "maxheight" if groesse > 0.5 else "minheight"
                        addiere(ziele / "height" / f"{gn}-{an}-{mn}-{wn}-{hn}.target",
                                gw * aw * mw * ww * abs(groesse - 0.5) * 2.0)
    return neu, vt, f


def backe_stoff(obj, massstab, normal_mh, stoff_stamm, ziel, stamm, kachel_m=0.27):
    """Stoff in wahrer Größe in die Texturkoordinaten eines MakeHuman-Kleidungsstücks backen.

    Die Dichte (Meter je UV-Einheit) kommt aus dem Verhältnis von Fläche im Raum zu Fläche im UV. Die Farbe des
    Stoffs wird grau (Ton gibt das Material) und auf mittlere Helligkeit 0.78 gebracht; die Normalkarte des Stücks
    (Falten, Nähte) wird mit dem Gewebe zusammengelegt (Whiteout). Gibt die Dateinamen (neben dem glTF) zurück."""
    v, vt, fl = lies_obj(obj)
    a3 = auv = 0.0
    for _, e, t in fl:
        if len(t) < 3 or min(t) < 0:
            continue
        for i in range(1, len(e) - 1):
            p0, p1, p2 = v[e[0]], v[e[i]], v[e[i + 1]]
            u0, u1, u2 = vt[t[0]], vt[t[i]], vt[t[i + 1]]
            a3 += 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0))
            auv += 0.5 * abs((u1[0] - u0[0]) * (u2[1] - u0[1]) - (u2[0] - u0[0]) * (u1[1] - u0[1]))
    m_je_uv = np.sqrt(a3 / max(auv, 1e-9)) * massstab
    # Bildgröße nach der Fläche des Stücks (etwa 1300 Pixel je Meter): Schuhe 512, Hemd und Rock 2048
    flaeche_m2 = a3 * massstab * massstab
    groesse = int(np.clip(2 ** round(np.log2(max(np.sqrt(flaeche_m2) * 1300, 1))), 512, 2048))
    kachel_px = max(16, int(round(groesse * kachel_m / m_je_uv)))

    def gekachelt(datei, modus):
        im = Image.open(datei).convert(modus).resize((kachel_px, kachel_px), Image.LANCZOS)
        a = np.asarray(im, np.float32) / 255.0
        n = groesse // kachel_px + 2
        a = np.tile(a, (n, n, 1) if a.ndim == 3 else (n, n))
        return a[:groesse, :groesse]

    farbe = gekachelt(Path(f"{stoff_stamm}_farbe.jpg"), "RGB")
    grau = farbe @ np.array([0.3, 0.59, 0.11], np.float32)
    grau = np.clip(grau * (0.78 / max(float(grau.mean()), 1e-3)), 0, 1)
    farb_name = f"{stamm}_stoff_farbe.jpg"
    Image.fromarray((np.repeat(grau[..., None], 3, 2) * 255).astype(np.uint8)).save(ziel / farb_name, quality=90)
    gewebe = gekachelt(Path(f"{stoff_stamm}_normal.jpg"), "RGB") * 2.0 - 1.0
    if normal_mh is not None and normal_mh.exists():
        falten = np.asarray(Image.open(normal_mh).convert("RGB").resize((groesse, groesse), Image.LANCZOS),
                            np.float32) / 255.0 * 2.0 - 1.0
        n = np.dstack([falten[..., 0] + gewebe[..., 0], falten[..., 1] + gewebe[..., 1], falten[..., 2] * gewebe[..., 2]])
    else:
        n = gewebe
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6
    normal_name = f"{stamm}_stoff_normal.jpg"
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(ziel / normal_name, quality=92)
    return farb_name, normal_name


def geschlossene_schale(obj, anteil=0.9):
    """Wahr, wenn fast jede Fläche des OBJ eine gegenläufige Partnerfläche dicht dahinter hat und dabei nach außen zeigt,
    das Stück also als Stoff mit Dicke (Außen- und Innenschale) modelliert ist."""
    from scipy.spatial import cKDTree
    v = np.array([[float(x) for x in z.split()[1:4]] for z in open(obj, errors="replace") if z.startswith("v ")])
    fl_ganz = [[int(a.split("/")[0]) - 1 for a in z.split()[1:]] for z in open(obj, errors="replace")
               if z.startswith("f ")]
    if not fl_ganz:
        return False
    fl = np.array([f[:3] for f in fl_ganz])
    c = np.array([v[f].mean(0) for f in fl_ganz])
    n = np.cross(v[fl[:, 1]] - v[fl[:, 0]], v[fl[:, 2]] - v[fl[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    d_, i_ = cKDTree(c).query(c, k=8, distance_upper_bound=0.04)      # MakeHuman-Einheiten: dm, also 4 mm
    aussen = np.zeros(len(fl), bool)
    for k in range(1, 8):
        ok = np.isfinite(d_[:, k])
        j = np.where(ok, i_[:, k], 0)
        aussen |= ok & (np.einsum("ij,ij->i", n, n[j]) < -0.6) & (np.einsum("ij,ij->i", c - c[j], n) > 0)
    return aussen.mean() >= anteil


def glatte_schnittkante(p, flaechen_alle, flaechen_bleiben, schritte=12, hoechstens=0.15):
    """Glättet die Kante, die das Weglassen bedeckter Flächen hinterlässt: sie folgt sonst dem groben Netz des Stücks in
    Treppen und Zacken (Halsausschnitt des Hemds, Saum unter der Weste; M5, 15.12.2026). Nur Ecken auf Schnittkanten
    (Kanten, die vorher innen lagen, jetzt am Rand) wandern, entlang der Kante (Taubin: abwechselnd glätten und
    zurückdehnen, die Schleife zieht sich nicht zusammen), höchstens um hoechstens (MakeHuman-Einheiten).
    Eigene Ränder des Stücks (Saum, Ärmelende) bleiben, wie sie sind. Gibt die neuen Ecken zurück."""
    def kanten(fl):
        z = {}
        for f in fl:
            for a, b in zip(f, list(f[1:]) + [f[0]]):
                k = (min(a, b), max(a, b))
                z[k] = z.get(k, 0) + 1
        return z
    k_alle, k_bleib = kanten(flaechen_alle), kanten(flaechen_bleiben)
    schnitt = [k for k, c in k_bleib.items() if c == 1 and k_alle.get(k, 0) > 1]
    if not schnitt:
        return p
    nachbarn = {}
    for a, b in schnitt:
        nachbarn.setdefault(a, []).append(b)
        nachbarn.setdefault(b, []).append(a)
    # nur Ecken mitten auf einer Kante (zwei Nachbarn); Enden und Kreuzungen bleiben fest
    idx = np.array([e for e, nb in nachbarn.items() if len(nb) == 2], np.int64)
    if not len(idx):
        return p
    n1 = np.array([nachbarn[e][0] for e in idx])
    n2 = np.array([nachbarn[e][1] for e in idx])
    q, start = p.copy(), p[idx].copy()
    for s_ in range(2 * schritte):
        f_ = 0.5 if s_ % 2 == 0 else -0.53
        q[idx] += f_ * (0.5 * (q[n1] + q[n2]) - q[idx])
    weg = q[idx] - start
    lang = np.linalg.norm(weg, axis=1)
    q[idx] = start + weg * np.minimum(1.0, hoechstens / np.maximum(lang, 1e-9))[:, None]
    return q


def kanten_zahl(tri):
    """Kante (a, b) mit a < b → Zahl der Dreiecke daran (1: Randkante)"""
    z = {}
    for f in tri:
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            k = (min(a, b), max(a, b))
            z[k] = z.get(k, 0) + 1
    return z


def inseln_weg(tri, bedeckt):
    """Nach dem Wegschneiden: was von einem Stück als kleine Insel übrig bleibt (unter 60 Ecken oder 3 % des Rests) und
    an den Schnitt grenzt, fällt mit weg (Fetzen des Stehkragens neben dem Kinn, Zacken am Ausschnitt; M5,
    15.12.2026). Eigene Teile eines Stücks (Taschenklappen, Schnüre) berühren keinen Schnitt und bleiben."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    bedeckt = np.asarray(bedeckt, bool).copy()
    if len(tri) == 0 or not bedeckt.any():
        return bedeckt
    weg_f = bedeckt[tri].all(axis=1)
    bleibt = tri[~weg_f]
    if not len(bleibt):
        return bedeckt
    am_schnitt = np.zeros(len(bedeckt), bool)
    am_schnitt[tri[weg_f].ravel()] = True
    a_ = np.concatenate([bleibt[:, 0], bleibt[:, 1], bleibt[:, 2]])
    b_ = np.concatenate([bleibt[:, 1], bleibt[:, 2], bleibt[:, 0]])
    g_ = coo_matrix((np.ones(len(a_)), (a_, b_)), shape=(len(bedeckt), len(bedeckt)))
    _, lab = connected_components(g_, directed=False)
    lab_f = lab[bleibt[:, 0]]
    groesse = np.bincount(lab_f)
    for c in np.unique(lab_f):
        ecken_c = np.unique(bleibt[lab_f == c])
        if groesse[c] < max(60, 0.03 * len(bleibt)) and am_schnitt[ecken_c].any():
            bedeckt[ecken_c] = True
    return bedeckt


def lege_lagen(stuecke, haut, meter, haut_tri=None, arm_haut=None, hals_haut=None, schulter_haut=None, lose=None,
               frei_paare=()):
    """Kleidungsstücke in Lagen: die Reihenfolge ist von innen nach außen (Hemd, Hose, Weste).
    Abstände zur Haut werden entlang der Hautnormalen gemessen (der Abstand zur nächsten Hautecke ist bei Ecken im
    Abstand von 1-2 cm zu groß, die Hose lag dann unter der Haut; 11.12.2026). Jedes Stück hält über jeder Hautstelle
    mindestens 6 mm plus 5 mm je Lage darunter Abstand, auf seiner ganzen Fläche (dicht abgetastet, nicht nur an den
    Ecken: grobe Stücke wie die Wollhose hängen zwischen den Ecken durch). Dann wird von außen nach innen jedes
    innere Stück, wo es nicht 5 mm unter einem äußeren liegt, zur Haut hin darunter geschoben, nur wo das äußere Stück
    über derselben Haut liegt (Fußpunkte bis 2.5 cm auseinander; Ärmel jenseits des Armlochs einer Weste bleiben).
    Unter die Haut geht dabei nichts mehr.
    Ecken, die sicher bedeckt sind (alle Abtastpunkte ihrer Dreiecke höchstens 5 mm neben einem Fußpunkt eines
    äußeren Stücks), werden gemeldet: Flächen nur aus solchen Ecken lässt das Bauskript weg (sie sind nie zu sehen
    und stießen beim Bewegen durch). meter: MakeHuman-Einheiten je Meter; haut_tri: Dreiecke der Haut (Normalen);
    arm_haut: Maske der Hautecken an den Armen (dort keine Prüfung gegen die äußere Fläche, siehe unten);
    hals_haut: Maske der Hautecken an Hals und Kopf: bis 6 cm davon verliert ein Stück unter einem anderen die Flächen,
    die vor oder knapp hinter dem äußeren liegen (der Stehkragen des Hemds stand sonst durch den Ausschnitt der Weste).
    schulter_haut: Maske der Hautecken an Armen und Schlüsselbein: dort liegen weite Ärmel enger an (siehe unten).
    lose: je Stück, ob es lose hängt (Schürze): darunter wird geschoben, aber nichts weggelassen (die Träger schwingen
    und verrutschen gegen das Hemd; neben ihnen fehlte sonst Stoff, man sah Haut).
    frei_paare: Paare (innen, außen), bei denen das äußere Stück das innere weder verdeckt noch an seine Fläche
    drückt: Beinkleider unter Kutte, Kleid oder Rock. Der lange Rock hebt sich beim Sitzen und Knien von den Beinen
    ab, die Hose darunter war als verdeckt weggeschnitten und an die Rockfläche gezogen (Zacken), man sah nackte
    Schenkel (Mönch, 18.12.2026).
    stuecke: Ergebnisse von passe_proxy; gibt die Ecken je Stück und je Stück die Maske der bedeckten Ecken zurück."""
    baum_haut = cKDTree(haut)
    if haut_tri is not None and len(haut_tri):
        n_haut = normalen(np.asarray(haut, np.float64), np.asarray(haut_tri, np.int64))
    else:
        n_haut = None

    def abstand(x):
        """Abstand über der Haut (entlang der Normalen der nächsten Hautecke) und deren Nummer."""
        d, h = baum_haut.query(x)
        if n_haut is None:
            return d, h
        return np.einsum("ij,ij->i", x - haut[h], n_haut[h]), h

    def nach_aussen(x, h):
        if n_haut is not None:
            return n_haut[h]
        r = x - haut[h]
        return r / np.maximum(np.linalg.norm(r, axis=1), 1e-9)[:, None]
    ecken = [np.array(st[0], np.float64) for st in stuecke]
    dreiecke_je = [np.array(dreiecke([e for _, e, _ in st[3]]), np.int64) for st in stuecke]
    gitter = np.array([(a, b, 6 - a - b) for a in range(7) for b in range(7 - a)], np.float64) / 6.0

    def abgetastet(q, tri):
        if len(tri) == 0:
            return q
        return np.einsum("ck,tkd->tcd", gitter, q[tri]).reshape(-1, 3)
    lage, reich, sicher, mindest = 0.005 * meter, 0.025 * meter, 0.005 * meter, 0.006 * meter
    n = len(ecken)
    # Ärmel anliegender: das Leinenhemd des Bestands hat Ballonärmel, Männer und Frauen wirkten darin massig und
    # breitschultrig (Rückmeldung 11.12.2026 "Körperbau passt überhaupt nicht"; der Körper darunter ist schlank).
    # Abstand über der Haut von Arm und Schulter (schulter_haut) über 1.2 cm wird auf ein Drittel gestaucht; zum Rumpf
    # hin (Anteil dieser Haut unter den nächsten Hautecken) weich auslaufend, damit keine Stufe entsteht.
    if schulter_haut is not None:
        frei, stauch = 0.012 * meter, 0.35
        for k in range(n):
            if not len(ecken[k]):
                continue
            d_, h_ = abstand(ecken[k])
            _, nachbarn = baum_haut.query(ecken[k], k=12)
            anteil = schulter_haut[nachbarn].mean(axis=1)
            neu_d = np.where(d_ > frei, frei + (d_ - frei) * stauch, d_)
            ecken[k] = ecken[k] - nach_aussen(ecken[k], h_) * ((d_ - neu_d) * anteil)[:, None]
    # Aufliegen: Stoff schwebt nicht über Flächen, deren Haut nach oben zeigt (Schulterhöhe, Nacken, Oberseite der
    # Brust), er liegt dort auf. Die Schnitte des Bestands halten überall 1-2 cm Abstand; auf den Schultern wirkte
    # das Hemd so wie gepolstert, bei schlanken Frauen breitschultrig (M5, 15.12.2026). Abstand über dem
    # Mindestabstand auf ein Fünftel, je nach Neigung der Haut (Normale 15° bis 50° über der Waagrechten),
    # über die Nachbarn weich auslaufend; den Abstand je Lage stellt heben() danach wieder her.
    # Nur am Oberkörper (ab 60-70 % der Körperhöhe): auf den Fußrücken zeigt die Haut auch nach oben, der Rocksaum
    # darüber wurde in Zacken zu den Füßen gezogen (Kanten bis 20 cm, M6 16.12.2026).
    if n_haut is not None:
        h_rel = (haut[:, 1] - haut[:, 1].min()) / max(float(np.ptp(haut[:, 1])), 1e-9)
        neigung = np.clip((n_haut[:, 1] - 0.25) / 0.5, 0.0, 1.0) * np.clip((h_rel - 0.6) / 0.1, 0.0, 1.0)
        for k in range(n):
            if not len(ecken[k]):
                continue
            d_, h_ = abstand(ecken[k])
            _, nachbarn = baum_haut.query(ecken[k], k=12)
            a_ = neigung[nachbarn].mean(axis=1) * 0.8
            neu_d = np.where(d_ > mindest, d_ - (d_ - mindest) * a_, d_)
            ecken[k] = ecken[k] - nach_aussen(ecken[k], h_) * (d_ - neu_d)[:, None]
    # Fußpunkte der Abtastpunkte je Stück (in der Ausgangslage; geschoben wird zur Haut hin, die Fußpunkte bleiben)
    fuss = [baum_haut.query(abgetastet(ecken[k], dreiecke_je[k]))[1] if len(ecken[k]) else np.zeros(0, np.int64)
            for k in range(n)]

    def heben(k, soll_je_probe):
        """Dreiecke des Stücks k, deren Abtastpunkte unter ihrem Sollabstand liegen, als Ganzes nach außen heben."""
        tri = dreiecke_je[k]
        p = ecken[k]
        if len(tri) == 0:
            return
        soll = soll_je_probe.reshape(len(tri), -1)
        # höchstens 3 cm je Ecke insgesamt: In der Achsel (zwischen Arm und Rumpf) zeigt die Normale der nächsten
        # Hautecke nicht vom Körper weg, Abtastpunkte großer Dreiecke (weite Ärmel der Kutte) lagen dort scheinbar
        # tief unter der Haut, und die Ecken flogen bis 18 cm hinaus (Zacken an den Schultern, M5 15.12.2026)
        rest = np.full(len(p), 0.03 * meter)
        for _ in range(4):
            d_s, _ = abstand(abgetastet(p, tri))
            fehl = np.maximum(soll - d_s.reshape(len(tri), -1), 0.0).max(axis=1)
            if not (fehl > 1e-4 * meter).any():
                break
            hub = np.zeros(len(p))
            np.maximum.at(hub, tri.ravel(), np.repeat(fehl, 3))
            hub = np.minimum(hub, rest)
            rest -= hub
            _, h_e = abstand(p)
            p += nach_aussen(p, h_e) * hub[:, None]

    # Lagen darunter je Abtastpunkt zählen und jedes Stück auf seinen Mindestabstand heben
    unter_je = []
    for k in range(n):
        zahl = np.zeros(len(fuss[k]))
        for i in range(k):
            if len(fuss[i]) and len(fuss[k]):
                nah, _ = cKDTree(haut[fuss[i]]).query(haut[fuss[k]], distance_upper_bound=reich)
                zahl += np.isfinite(nah)
        unter_je.append(zahl)
        heben(k, mindest + lage * zahl)
    bedeckt = [np.zeros(len(e), bool) for e in ecken]
    unter_aermel = [np.zeros(len(e), bool) for e in ecken]     # bedeckt von einem Stück mit Ärmeln (siehe unten)
    # von außen nach innen: ein Stück wird erst geschoben, wenn alle Stücke darüber ihre endgültige Lage haben
    for i in range(n - 2, -1, -1):
        p = ecken[i]
        vorher = p.copy()
        tri = dreiecke_je[i]
        probe_bedeckt = np.zeros(len(fuss[i]), bool)
        for j in range(i + 1, n):
            q = abgetastet(ecken[j], dreiecke_je[j])
            if len(q) == 0 or len(p) == 0:
                continue
            d_q, _ = abstand(q)
            h_q = fuss[j]
            d_p, h_p = abstand(p)
            baum_q = cKDTree(haut[h_q])
            nah, k = baum_q.query(haut[h_p], distance_upper_bound=reich)
            frei = (i, j) in frei_paare
            deckt = (lose is None or not lose[j]) and not frei
            if deckt:
                bedeckt[i] |= nah < sicher
                if arm_haut is not None and len(h_q) and arm_haut[h_q].mean() > 0.15:
                    unter_aermel[i] |= nah < sicher
            if len(fuss[i]) and deckt:
                probe_bedeckt |= baum_q.query(haut[fuss[i]], distance_upper_bound=sicher)[0] < sicher
            treffer = np.isfinite(nah)
            if not treffer.any():
                continue
            soll = np.maximum(d_q[k[treffer]] - lage, mindest)
            zu_weit = d_p[treffer] > soll
            idx = np.flatnonzero(treffer)[zu_weit]
            p[idx] -= nach_aussen(p[idx], h_p[idx]) * (d_p[idx] - soll[zu_weit])[:, None]
            # dazu unmittelbar gegen die Fläche des äußeren Stücks: wo eine Ecke vor ihr liegt (bis 5 cm entfernt,
            # über einem Abtastpunkt, höchstens 2.5 cm seitlich daneben), geht sie 5 mm hinter sie; nicht an den
            # Armen, dort zöge es die Ärmel am Armloch der Weste ein. Am Hals stimmen die Fußpunkte nicht
            # überein (der Stehkragen des Hemds steht über dem Hals, die Weste liegt auf der Schulter)
            if n_haut is not None and len(dreiecke_je[j]) and not frei:
                n_q = abgetastet(normalen(ecken[j], dreiecke_je[j]), dreiecke_je[j])
                n_q /= np.maximum(np.linalg.norm(n_q, axis=1), 1e-9)[:, None]
                n_q *= np.sign(np.einsum("ij,ij->i", n_q, n_haut[h_q]) + 1e-9)[:, None]
                abst3, kk = cKDTree(q).query(p, distance_upper_bound=0.05 * meter)
                ok = np.flatnonzero(np.isfinite(abst3))
                if len(ok):
                    v_ = p[ok] - q[kk[ok]]
                    nn = n_q[kk[ok]]
                    s_ = np.einsum("ij,ij->i", v_, nn)
                    seitlich = np.linalg.norm(v_ - nn * s_[:, None], axis=1)
                    m_ = (s_ > -lage) & (seitlich < 0.025 * meter)
                    if arm_haut is not None and not (len(h_q) and arm_haut[h_q].mean() > 0.15):
                        # an den Armen nur, was genau unter dem äußeren Stück liegt (Ärmelkopf unter dem Armloch
                        # der Weste); daneben bleibt der Ärmel, wie er ist. Hat das äußere Stück selbst Ärmel (mehr
                        # als 15 % seiner Fußpunkte auf der Armhaut: Mantel, Jacke), gibt es kein Armloch, und alles
                        # darunter geht hinter seine Fläche; der Pullover stach sonst an Achsel und Schulterblatt
                        # durch den Amtsrock (18.12.2026)
                        m_ &= ~arm_haut[h_p[ok]] | (seitlich < 0.010 * meter)
                    p[ok[m_]] -= nn[m_] * (s_[m_] + lage)[:, None]
        # Verschiebung ausbreiten: Ecken neben geschobenen Ecken gehen mit, nach außen abnehmend. Sonst stehen am
        # Rand eines äußeren Stücks einzelne Ecken über und das innere stößt ausgefranst hindurch (Hemd am Hals-
        # und Armausschnitt der Weste)
        if len(tri):
            d = p - vorher
            nachbar_summe = np.zeros_like(d)
            nachbar_zahl = np.zeros(len(d))
            for _ in range(6):
                nachbar_summe[:] = 0
                nachbar_zahl[:] = 0
                for a, b2 in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
                    np.add.at(nachbar_summe, tri[:, a], d[tri[:, b2]])
                    np.add.at(nachbar_zahl, tri[:, a], 1)
                glatt = nachbar_summe / np.maximum(nachbar_zahl, 1)[:, None]
                d = np.where((np.linalg.norm(glatt, axis=1) > np.linalg.norm(d, axis=1))[:, None], glatt, d)
            p[:] = vorher + d
            # nichts unter den Mindestabstand (auch zwischen den Ecken)
            heben(i, mindest + lage * unter_je[i])
            # weggeschnitten wird nur ein Dreieck, das ganz bedeckt ist (die groben Dreiecke der Wollhose reichen
            # sonst mit allen drei Ecken unter der Weste noch Zentimeter unter deren Saum)
            if len(fuss[i]):
                teilweise = ~probe_bedeckt.reshape(len(tri), -1).all(axis=1)
                bedeckt[i][tri[teilweise].ravel()] = False
    # Nahe den Armen (bis 5 cm von deren Haut) nichts wegschneiden: in der Achsel verschieben sich Arm und Rumpf beim
    # Senken der Arme gegeneinander, unter dem Armloch der Weste klaffte sonst ein Loch bis auf die Haut (M5)
    if arm_haut is not None and arm_haut.any():
        nahe_arm = cKDTree(haut[arm_haut]).query(haut, distance_upper_bound=0.05 * meter)[0] < 0.05 * meter
        for i in range(n):
            if len(ecken[i]) and bedeckt[i].any():
                _, h_i = abstand(ecken[i])
                # unter einem Stück mit Ärmeln (Mantel) gibt es kein Armloch: dort wird auch nahe den Armen
                # weggeschnitten; der Pullover stach sonst an Achsel und Schulterblatt durch den Amtsrock (18.12.2026)
                bedeckt[i] &= ~nahe_arm[h_i] | unter_aermel[i]
    # Rand der verdeckten Fläche drei Ringe nach innen ziehen: dort wird nur untergeschoben, nicht weggeschnitten,
    # sonst bleiben am Kragen ausgefranste Reste stehen (11.12.2026)
    for i in range(n):
        tri = dreiecke_je[i]
        if len(tri) == 0 or not bedeckt[i].any():
            continue
        for _ in range(3):
            frei = ~bedeckt[i][tri].all(axis=1)
            weg = np.zeros(len(ecken[i]), bool)
            weg[tri[frei].ravel()] = True
            bedeckt[i] &= ~weg
    # was danach noch vor der Fläche eines äußeren Stücks liegt (über ihr, höchstens 8 mm seitlich, bis 4 cm weit;
    # nur am Hals), fällt weg: dahinter ist das äußere Stück, die Reste stachen sonst als Fetzen hindurch
    # (Stehkragen des Hemds an den Schultern der Weste)
    if n_haut is not None and hals_haut is not None and hals_haut.any():
        am_hals = cKDTree(haut[hals_haut]).query(haut, distance_upper_bound=0.06 * meter)[0] < 0.06 * meter
        for i in range(n - 1):
            p = ecken[i]
            if len(p) == 0:
                continue
            _, h_p = abstand(p)
            for j in range(i + 1, n):
                if len(dreiecke_je[j]) == 0 or (lose is not None and lose[j]) or (i, j) in frei_paare:
                    continue
                q = abgetastet(ecken[j], dreiecke_je[j])
                n_q = abgetastet(normalen(ecken[j], dreiecke_je[j]), dreiecke_je[j])
                n_q /= np.maximum(np.linalg.norm(n_q, axis=1), 1e-9)[:, None]
                n_q *= np.sign(np.einsum("ij,ij->i", n_q, n_haut[fuss[j]]) + 1e-9)[:, None]
                # Der Rand des äußeren Stücks (zwei Ringe) deckt nicht: unter dem Saum kommt das innere hervor. Die
                # Kutte wurde sonst unter dem kurzen Halsteil der Kapuze bis auf die Haut ausgeschnitten (Mönch,
                # Rückmeldung 16.12.2026)
                tri_j = dreiecke_je[j]
                rand = np.zeros(len(ecken[j]), bool)
                rand[np.array([k_ for k_, c_ in kanten_zahl(tri_j).items() if c_ == 1], np.int64).ravel()] = True
                for _ in range(2):
                    rand[tri_j[rand[tri_j].any(axis=1)].ravel()] = True
                innen_q = np.repeat(~rand[tri_j].any(axis=1), len(q) // len(tri_j))
                if not innen_q.any():
                    continue
                q, n_q = q[innen_q], n_q[innen_q]
                abst3, kk = cKDTree(q).query(p, distance_upper_bound=0.04 * meter)
                ok = np.flatnonzero(np.isfinite(abst3))
                if len(ok) == 0:
                    continue
                v_ = p[ok] - q[kk[ok]]
                nn = n_q[kk[ok]]
                s_ = np.einsum("ij,ij->i", v_, nn)
                seitlich = np.linalg.norm(v_ - nn * s_[:, None], axis=1)
                # nur um den Hals (bis 6 cm von dessen Haut): an Armen und Achseln liegt der Ärmel neben dem Armloch
                # der Weste, nicht über ihr
                # (auch knapp dahinter, bis 1 cm: in anderer Haltung und auf anderem Körper kämen sie hervor)
                vorn = (s_ > -2 * lage) & (seitlich < 0.008 * meter) & am_hals[h_p[ok]]
                # mit den Dreiecken darum (die Fetzen bestehen aus Dreiecken mit Ecken vor und hinter der Weste)
                weg = np.zeros(len(p), bool)
                weg[ok[vorn]] = True
                tri = dreiecke_je[i]
                if len(tri):
                    weg[tri[weg[tri].any(axis=1)].ravel()] = True
                bedeckt[i] |= weg
    # Inseln nach dem Wegschneiden (Fetzen des Stehkragens neben dem Kinn, Zacken am Ausschnitt; M5, 15.12.2026)
    for i in range(n):
        bedeckt[i] = inseln_weg(dreiecke_je[i], bedeckt[i])
    return ecken, bedeckt


def mh_verdeckt(mhclo):
    """Ecken des Grundkörpers, die ein MakeHuman-Kleidungsstück verdeckt (Block delete_verts: Zahlen und Bereiche
    "a - b" über mehrere Zeilen)."""
    weg = set()
    im_block = False
    for z in open(mhclo, encoding="utf-8", errors="replace"):
        t = z.split()
        if not t or z.startswith("#"):
            continue
        if t[0] == "delete_verts":
            im_block = True
            t = t[1:]
        elif im_block and not t[0].lstrip("-").isdigit():
            im_block = False
        if not im_block:
            continue
        k = 0
        while k < len(t):
            if k + 2 < len(t) and t[k + 1] == "-":
                weg.update(range(int(t[k]), int(t[k + 2]) + 1))
                k += 3
            else:
                if t[k].isdigit():
                    weg.add(int(t[k]))
                k += 1
    return weg


def passe_proxy(mhclo, koerper):
    """Ecken eines Proxies (Haare, Augen, Brauen …) auf den Körper setzen; gibt Ecken, Bezug (3 Ecken + Gewichte),
    OBJ und Material zurück."""
    kopf = {}
    bezug = []
    in_verts = False
    for z in open(mhclo, encoding="utf-8", errors="replace"):
        t = z.split()
        if not t or z.startswith("#"):
            continue
        if t[0] == "verts":
            in_verts = True
            continue
        if in_verts:
            if len(t) == 1 and t[0].lstrip("-").isdigit():
                bezug.append(([int(t[0])] * 3, [1.0, 0.0, 0.0], [0.0, 0.0, 0.0]))
                continue
            if len(t) == 9:
                bezug.append(([int(x) for x in t[:3]], [float(x) for x in t[3:6]], [float(x) for x in t[6:9]]))
                continue
            if t[0] in ("delete_verts", "weights", "vertexboneweights_file"):   # sonst Kopfzeilen mitten im Block
                in_verts = False
        kopf.setdefault(t[0], []).append(t[1:])
    skal = []
    for k, achse in (("x_scale", 0), ("y_scale", 1), ("z_scale", 2)):
        if k in kopf:
            a, b, d = kopf[k][0]
            skal.append(abs(koerper[int(a)][achse] - koerper[int(b)][achse]) / float(d))
        else:
            skal.append(1.0)
    skal = np.array(skal)
    ecken = np.array([sum(w * koerper[i] for i, w in zip(ix, ws)) + np.array(off) * skal for ix, ws, off in bezug])
    v, vt, f = lies_obj(mhclo.parent / kopf["obj_file"][0][0])
    mat = kopf.get("material", [[None]])[0][0]
    return ecken, bezug, vt, f, (mhclo.parent / mat) if mat else None


ROCK_WOERTER = ("skirt", "robe", "apron", "dress", "coat", "cardigan")


def beine_unter_rock(eintraege):
    """Paare (Beinkleid, langes Stück darüber) für lege_lagen(frei_paare): Hosen unter Kutte, Kleid, Rock, Mantel."""
    stamm = [Path(x.split("|")[0]).stem.lower() for x in eintraege]
    return {(i, j) for i, a in enumerate(stamm) for j, b in enumerate(stamm)
            if i < j and any(w in a for w in ("pants", "trouser")) and any(w in b for w in ROCK_WOERTER)}


def rolle_aus(eintrag):
    """Rolle eines mhkleid-Eintrags (pfad|stoff|rrggbb|rolle[|ersatzbild]): das vierte Feld, nicht das letzte (seit
    dem Ersatzbild als fünftem Feld wäre das letzte der Bildname)."""
    teile = eintrag.split("|")
    return teile[3] if len(teile) > 3 else ""


def lies_material(datei):
    m = {}
    if datei is None or not Path(datei).exists():
        return m
    for z in open(datei, encoding="utf-8", errors="replace"):
        t = z.split(None, 1)
        if len(t) == 2 and not z.startswith("#"):
            m[t[0]] = t[1].strip()
    return m


# ---------- Quaternius-Skelett ----------

# Teilknochen (PERSONA, 12.12.2026, docs/persona-analyse.md U2): MakeHuman teilt Schulter, Ober- und Unterarm in mehrere
# Knochen, das Animationsskelett nicht. Zusammengelegt verdrehte sich die Haut des ganzen Unterarms mit der Hand, und
# die Schulterkappe fiel ein, wenn der Arm sank. Eingeschaltet (Umgebung PERSONA_TEILKNOCHEN=1; persona_daten.py und
# persona_kleidung.py) bekommt das Skelett je Seite drei Knochen neben dem Hauptknochen (gleicher Elternknochen, gleiche
# Lage und Bindung), auf die die Gewichte dieser MakeHuman-Knochen gehen. Im Spiel leitet PULSE (PulseTeilknochen) sie
# je Bild anteilig aus dem Hauptknochen ab (szenen/figuren/persona_bau.gd, TEILKNOCHEN).
# Teilknochen → (Hauptknochen ohne Seite, MakeHuman-Knochen ohne Seite)
TEILE = {"clavicle_schulter": ("upperarm", "shoulder01"), "upperarm_oben": ("upperarm", "upperarm01"),
         "lowerarm_oben": ("lowerarm", "lowerarm01")}
TEIL_AN = os.environ.get("PERSONA_TEILKNOCHEN", "") == "1"


def teilknochen():
    """Teilknochen → Hauptknochen (mit Seite), leer wenn ausgeschaltet."""
    if not TEIL_AN:
        return {}
    return {f"{t}_{s}": f"{q}_{s}" for t, (q, _) in TEILE.items() for s in "lr"}


# Wohin ein Teilknochen zusammengelegt wird, wenn eine Ecke mehr als vier Knochen hätte: in den Knochen, auf den sein
# MakeHuman-Knochen ohne Teilknochen fiel (shoulder01 → Schlüsselbein, upperarm01 → Oberarm, lowerarm01 → Unterarm)
TEIL_ZIEL = {"clavicle_schulter": "clavicle", "upperarm_oben": "upperarm", "lowerarm_oben": "lowerarm"}


def zusammenlegen(d, namen=None, idx=None):
    """Gewichte einer Ecke (Knochen → Gewicht) für das Kürzen auf vier Knochen vorbereiten: Hat die Ecke mehr als vier,
    gehen Teilknochen in ihren alten Knochen auf (TEIL_ZIEL), erst die, deren Ziel schon an der Ecke hängt, jeweils die
    kleinsten zuerst. Schlimmstenfalls ergibt das genau die Gewichte ohne Teilknochen. Am Trapez kommen sonst bis zu
    sieben Knochen zusammen (Hals, Brust, Schlüsselbein, Schulter, Oberarm), und das Abschneiden ließ dort eine Falte
    stehen. namen/idx: bei Knochennummern statt Namen (Nummer → Name, Name → Nummer)."""
    if len(d) <= 4 or not TEIL_AN:
        return d
    d = dict(d)
    name = (lambda k: namen[k] if 0 <= k < len(namen) else "") if namen is not None else (lambda k: k)
    schluessel = (lambda n: idx.get(n)) if idx is not None else (lambda n: n)

    def ziel(k):
        n = name(k)
        if not isinstance(n, str) or n[:-2] not in TEIL_ZIEL:
            return None
        return schluessel(TEIL_ZIEL[n[:-2]] + n[-2:])

    for nur_vorhandene in (True, False):
        for k in sorted(d, key=lambda k_: d[k_]):
            if len(d) <= 4:
                return d
            z = ziel(k)
            if k not in d or z is None or (nur_vorhandene and z not in d):
                continue
            d[z] = d.get(z, 0.0) + d.pop(k)
    return d


def lies_quaternius():
    namen, eltern, welt = _lies_quaternius()
    for t, q in teilknochen().items():
        namen.append(t)
        eltern[t] = eltern[q]
        welt[t] = welt[q].copy()
    return namen, eltern, welt


def _lies_quaternius():
    g = json.loads(Q_KOERPER.read_text())
    roh = (Q_KOERPER.parent / g["buffers"][0]["uri"]).read_bytes()
    sk = g["skins"][0]
    a = g["accessors"][sk["inverseBindMatrices"]]
    bv = g["bufferViews"][a["bufferView"]]
    ibm = np.frombuffer(roh, np.float32, a["count"] * 16, bv.get("byteOffset", 0) + a.get("byteOffset", 0))
    ibm = ibm.reshape(-1, 4, 4).transpose(0, 2, 1).astype(np.float64)
    namen = [g["nodes"][j]["name"] for j in sk["joints"]]
    eltern = {}
    for j in sk["joints"]:
        for c in g["nodes"][j].get("children", []):
            eltern[g["nodes"][c]["name"]] = g["nodes"][j]["name"]
    welt = {n: np.linalg.inv(m) for n, m in zip(namen, ibm)}
    return namen, eltern, welt


# Quaternius-Knochen → MakeHuman-Gelenk (Kopf eines MH-Knochens, oder ("tail", Knochen), oder Mittel mehrerer)
def mh_ort(qname, J):
    if qname in teilknochen():
        return mh_ort(teilknochen()[qname], J)
    s = "L" if qname.endswith("_l") else "R"
    basis = qname[:-2] if qname.endswith(("_l", "_r")) else qname
    finger = {"thumb": 1, "index": 2, "middle": 3, "ring": 4, "pinky": 5}
    feste = {"spine_01": "spine04", "spine_02": "spine03", "spine_03": "spine02", "neck_01": "neck01", "Head": "head",
             "clavicle": "clavicle.%s", "upperarm": "upperarm01.%s", "lowerarm": "lowerarm01.%s", "hand": "wrist.%s",
             "thigh": "upperleg01.%s", "calf": "lowerleg01.%s", "foot": "foot.%s"}
    if basis in feste:
        return J["kopf"](feste[basis] % s if "%s" in feste[basis] else feste[basis])
    if basis == "pelvis":
        return (J["kopf"]("upperleg01.L") + J["kopf"]("upperleg01.R")) / 2.0 - np.array([0, 0.03, 0])
    if basis == "root":
        p = (J["kopf"]("upperleg01.L") + J["kopf"]("upperleg01.R")) / 2.0
        return np.array([0.0, J["boden"], p[2]])
    if basis == "ball":
        return np.mean([J["kopf"](f"toe{i}-1.{s}") for i in range(1, 6)], axis=0)
    if basis == "ball_leaf":
        return np.mean([J["schwanz"](f"toe{i}-1.{s}") for i in range(1, 6)], axis=0)
    teile = basis.split("_")
    if teile[0] in finger:
        n = int(teile[1])
        fi = finger[teile[0]]
        if n <= 3:
            return J["kopf"](f"finger{fi}-{n}.{s}")
        return J["schwanz"](f"finger{fi}-3.{s}")
    raise KeyError(qname)


def mh_zu_q(mhname, mh_eltern):
    """Auf welchen Quaternius-Knochen fällt das Gewicht eines MakeHuman-Knochens?"""
    s = "_l" if mhname.endswith(".L") else "_r"
    b = mhname.split(".")[0]
    feste = {"root": "pelvis", "spine05": "pelvis", "pelvis": "pelvis", "spine04": "spine_01", "spine03": "spine_02",
             "spine02": "spine_03", "spine01": "spine_03", "breast": "spine_03", "neck01": "neck_01",
             "neck02": "neck_01", "neck03": "neck_01", "head": "Head", "clavicle": "clavicle", "shoulder01": "clavicle",
             "upperarm01": "upperarm", "upperarm02": "upperarm", "lowerarm01": "lowerarm", "lowerarm02": "lowerarm",
             "wrist": "hand", "upperleg01": "thigh", "upperleg02": "thigh", "lowerleg01": "calf", "lowerleg02": "calf",
             "foot": "foot"}
    if TEIL_AN:
        for t, (_, mhb) in TEILE.items():
            if b == mhb:
                return t + s
    if b in feste:
        q = feste[b]
        return q if q in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head") else q + s
    if b.startswith("metacarpal"):
        return "hand" + s
    if b.startswith("finger"):
        fi, n = b[6:].split("-")
        name = {"1": "thumb", "2": "index", "3": "middle", "4": "ring", "5": "pinky"}[fi]
        return f"{name}_0{n}{s}"
    if b.startswith("toe"):
        return "ball" + s
    e = mh_eltern.get(mhname)
    return mh_zu_q(e, mh_eltern) if e else "pelvis"


def drehung_von_zu(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    v = np.cross(a, b); c = float(np.dot(a, b))
    if c < -0.9999:
        achse = np.cross(a, [1, 0, 0]) if abs(a[0]) < 0.9 else np.cross(a, [0, 1, 0])
        achse /= np.linalg.norm(achse)
        return 2 * np.outer(achse, achse) - np.eye(3)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1.0 + c)


# Hauptkind je Knochen (für die Richtung)
def hauptkind(q, kinder):
    k = kinder.get(q, [])
    if not k:
        return None
    for bevorzugt in ("spine_01", "spine_02", "spine_03", "neck_01", "Head", "upperarm", "lowerarm", "hand", "middle_01",
                      "calf", "foot", "ball", "ball_leaf"):
        for c in k:
            if c.startswith(bevorzugt):
                return c
    return k[0]


def quaternion(rq):
    tr = np.trace(rq)
    if tr > 0:
        sq = np.sqrt(tr + 1.0) * 2
        return [(rq[2, 1] - rq[1, 2]) / sq, (rq[0, 2] - rq[2, 0]) / sq, (rq[1, 0] - rq[0, 1]) / sq, 0.25 * sq]
    i = int(np.argmax(np.diag(rq)))
    j_, k_ = (i + 1) % 3, (i + 2) % 3
    sq = np.sqrt(1.0 + rq[i, i] - rq[j_, j_] - rq[k_, k_]) * 2
    qq = [0.0, 0.0, 0.0]
    qq[i] = 0.25 * sq; qq[j_] = (rq[j_, i] + rq[i, j_]) / sq; qq[k_] = (rq[k_, i] + rq[i, k_]) / sq
    return qq + [(rq[k_, j_] - rq[j_, k_]) / sq]


def rock_ketten(V, rock_ids, mitte, oben, unten, ketten=12, glieder=4):
    """Knochenketten für einen Rock (Federknochen, SpringBoneSimulator3D in figur.gd): ketten Ketten rund um die
    Hüfte, je glieder Gelenke von der Taille (oben) bis zum Saum (unten), auf der Rockfläche. Gibt die Gelenkorte
    [kette][glied] zurück."""
    p = V[rock_ids]
    winkel = np.arctan2(p[:, 0] - mitte[0], p[:, 2] - mitte[2])
    orte = []
    for c in range(ketten):
        w = -np.pi + (c + 0.5) * 2 * np.pi / ketten
        dw = np.abs((winkel - w + np.pi) % (2 * np.pi) - np.pi)
        kette = []
        for k in range(glieder):
            y = oben + (unten - oben) * k / (glieder - 1)
            sel = (dw < np.pi / ketten * 1.5) & (np.abs(p[:, 1] - y) < 0.06)
            if sel.sum() == 0:
                sel = dw < np.pi / ketten * 1.5
            rr = np.median(np.hypot(p[sel, 0] - mitte[0], p[sel, 2] - mitte[2]))
            kette.append(np.array([mitte[0] + np.sin(w) * rr, y, mitte[2] + np.cos(w) * rr]))
        orte.append(kette)
    return orte


def verschleiss(pos, nor, art, zufall):
    """Gebrauchsspuren als Eckfarbe (multipliziert die Stofffarbe): Schmutz am Saum und an den Knien, fleckige
    Stellen, an Schultern ausgeblichen; Leder: hellere Scheuerstellen. art: "stoff", "leder".
    Alpha: Nähe zum Boden (1 am Boden, 0 ab Kniehöhe; bei Leder ab 15 cm) für den Saumdreck im Kleidungsshader
    (szenen/figuren/kleidung_kern.gdshaderinc); die Eckfarbe reist mit dem Stoff, auch wenn CLOTH ihn in
    Weltkoordinaten rechnet."""
    rng = np.random.default_rng(zufall.randint(0, 1 << 30))
    def wellen(freq, n=6):
        w = np.zeros(len(pos))
        for _ in range(n):
            d = rng.normal(size=3); d /= np.linalg.norm(d)
            w += np.sin(pos @ d * freq * rng.uniform(0.7, 1.3) + rng.uniform(0, 6.3))
        return w / n
    y = pos[:, 1]
    hell = np.ones(len(pos))
    if art == "leder":
        hell *= 1.0 + 0.18 * np.clip(wellen(14.0) * 2.0 - 0.6, 0, 1)        # abgescheuert
        hell *= 1.0 + 0.12 * np.clip((0.06 - y) / 0.06, 0, 1)                  # Staub an den Sohlen
        farbe = np.stack([hell, hell * 0.97, hell * 0.93], axis=1)
        boden = np.clip((0.15 - y) / 0.15, 0, 1)
        return np.clip(np.column_stack([farbe, boden]), 0, 2)
    saum = np.clip((0.4 - y) / 0.35, 0, 1) ** 1.5                              # Straßenstaub und Dreck unten
    flecken = np.clip(wellen(9.0) * 2.2 - 1.0, 0, 1) * zufall.uniform(0.3, 0.8)
    knie = np.clip(1.0 - np.abs(y - 0.5) / 0.08, 0, 1) * (nor[:, 2] > 0.3)
    sonne = np.clip(nor[:, 1], 0, 1) * np.clip((y - 1.2) / 0.2, 0, 1)        # Schultern und Rücken oben
    fleckig = 1.0 + 0.09 * wellen(4.0) + 0.04 * wellen(11.0)                     # ungleichmäßig gefärbt
    # (den eigentlichen Dreck malt der Kleidungsshader aus dem Alpha; hier nur ein leichtes Nachdunkeln)
    dunkel = (1.0 - 0.15 * saum * zufall.uniform(0.6, 1.0)) * (1.0 - 0.22 * flecken) * (1.0 - 0.15 * knie)
    r_ = dunkel * fleckig * (1.0 + 0.12 * sonne)
    farbe = np.stack([r_ * (1.0 - 0.03 * saum), r_ * (1.0 - 0.06 * saum), r_ * (1.0 - 0.1 * saum)], axis=1)
    boden = np.clip((0.5 - y) / 0.45, 0, 1) ** 1.2
    return np.clip(np.column_stack([farbe, boden]), 0, 2)


def verdeckungs_gitter(punkte, zelle=0.015):
    """Belegte Zellen (Würfel von zelle Metern) aller Flächen der Figur (Körper und jede Lage Kleidung) für
    verdeckung(). Gibt (Ursprung, Zellgröße, Gitter) zurück."""
    P = np.vstack(punkte)
    lo = P.min(0) - 0.25
    dims = np.ceil((P.max(0) + 0.25 - lo) / zelle).astype(int) + 1
    g = np.zeros(dims, bool)
    i = ((P - lo) / zelle).astype(int)
    g[i[:, 0], i[:, 1], i[:, 2]] = True
    return lo, zelle, g


def verdeckung(pos, nor, gitter, weite=0.14):
    """Umgebungsverdeckung je Ecke (0 frei, 1 ganz verdeckt): Strahlen über die Halbkugel der Normalen durch das
    Gitter aus verdeckungs_gitter, Treffer in der Nähe zählen mehr. Gibt Falten, Lagen übereinander (Hemd unter
    der Schürze, Kragen, Achseln, Rock unter dem Mieder) die Schatten, die das Licht im Spiel so fein nicht zeichnet;
    ohne sie wirkte Kleidung flach wie eine Textur (X4d, Rückmeldung 12.12.2026)."""
    lo, zelle, g = gitter
    n = nor / np.maximum(np.linalg.norm(nor, axis=1), 1e-9)[:, None]
    hilf = np.where(np.abs(n[:, 1:2]) < 0.9, np.array([[0.0, 1.0, 0.0]]), np.array([[1.0, 0.0, 0.0]]))
    t = np.cross(n, hilf); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    b = np.cross(n, t)
    richtungen = [(0.0, 0.0)] + [(th, ph) for th in (0.45, 0.9, 1.25) for ph in np.arange(6) * np.pi / 3 + th]
    schritte = np.arange(0.022, weite, zelle * 0.8)
    summe = np.zeros(len(pos))
    for th, ph in richtungen:
        d = n * np.cos(th) + (t * np.cos(ph) + b * np.sin(ph)) * np.sin(th)
        treffer = np.zeros(len(pos))
        offen = np.ones(len(pos), bool)
        for st in schritte:
            q = ((pos + d * st - lo) / zelle).astype(int)
            q = np.clip(q, 0, np.array(g.shape) - 1)
            h = g[q[:, 0], q[:, 1], q[:, 2]] & offen
            treffer[h] = 1.0 - (st / weite) ** 0.7
            offen &= ~h
        summe += treffer * np.cos(th)
    return np.clip(summe / sum(np.cos(th) for th, _ in richtungen), 0.0, 1.0)


def bahn_flaeche(oberflaeche, mitte_z, seite, y_oben, y_unten, b_oben, b_unten, haengt_ab, spalten, zeilen,
                 abstand, falten):
    """Gitter einer Stoffbahn vor (seite 1) oder hinter (seite -1) dem Körper: oberhalb von haengt_ab liegt sie am
    Körper an, darunter hängt sie lotrecht vom Gürtel; leichte Falten. Gibt Ecken [zeilen, spalten, 3]."""
    from scipy.spatial import cKDTree
    s_ = oberflaeche[(oberflaeche[:, 2] - mitte_z) * seite > 0]
    baum = cKDTree(s_[:, :2])
    g = np.zeros((zeilen, spalten, 3))
    for zi in range(zeilen):
        y = y_oben + (y_unten - y_oben) * zi / (zeilen - 1)
        b = b_oben + (b_unten - b_oben) * zi / (zeilen - 1)
        for si in range(spalten):
            x = -b / 2 + b * si / (spalten - 1)
            idx = baum.query_ball_point([x, y], 0.05)
            if not idx:
                idx = [baum.query([x, y])[1]]
            zs = s_[idx, 2]
            z = (zs.max() if seite > 0 else zs.min()) + seite * abstand
            g[zi, si] = (x, y, z)
    # unterhalb des Gürtels lotrecht: nie näher am Körper als am Gürtel
    guertel_zeile = min(range(zeilen), key=lambda zi: abs(g[zi, 0, 1] - haengt_ab))
    for zi in range(guertel_zeile + 1, zeilen):
        t = (haengt_ab - g[zi, 0, 1]) / max(haengt_ab - y_unten, 0.05)
        g[zi, :, 2] = seite * np.maximum(seite * g[zi, :, 2], seite * g[guertel_zeile, :, 2]) + \
            seite * falten * t * np.sin(g[zi, :, 0] / 0.09 * 2 * np.pi)
    return g, guertel_zeile


def drapiere(g, breiten, fest, kollisionen, bogen_bis=0, bogen_faktor=1.0, anliegen=None, anliegen_off=0.0, schritte=160,
             iterationen=10, biegung=0.35, daempfung=0.97, je_spalte=False, aussen=None, bogen_senkrecht=False):
    """Legt eine Stoffbahn mit Schwerkraft auf den Körper (Position Based Dynamics), statt sie geometrisch zu setzen:
    So fällt sie, wie Stoff fällt, und überschüssige Weite wirft von selbst Falten.

    g [zeilen, spalten, 3]: Anfangslage. breiten [zeilen]: Breite des Schnittmusters je Zeile (m); die Längen der
    Federn kommen aus dem Muster (waagrecht breiten; senkrecht bis zur Zeile bogen_bis die Bogenlänge der Mittelspalte
    von g, wo der Stoff dem Körper folgt, darunter der Höhenunterschied, damit der Saum bleibt, wo er geplant ist). fest: Maske [zeilen, spalten] der angehefteten Ecken. kollisionen: Liste
    von Schichten (Punkte, Normalen nach außen, Abstand), von innen nach außen; jede wird für sich geprüft (zusammen
    sah ein Punkt zwischen Körper und Waffenrock nur den Körper und blieb innen). anliegen: Maske der Ecken, die genau
    auf der ersten Schicht anliegen, auf ihrer Höhe (Gürtel; sonst rutschte er unter der Last zur Hüfte).
    je_spalte: alle Längen aus der Anfangslage g selbst (Umhang: die Spalten sind verschieden lang, vorn über der Schulter
    länger als hinten; ein ebenes Schnittmuster aus Breite und Mittelspalte passte nicht und zog ihn zusammen), die
    waagrechten mal breiten / Länge der Reihe in g (Weite für Falten).
    aussen: Funktion (Punkte, frei) → Punkte, die zusätzlich jede Ecke außen um alles darunter hält (Umhang: Hülle).
    Gibt die neue Lage [zeilen, spalten, 3] zurück."""
    from scipy.spatial import cKDTree
    Z, S, _ = g.shape
    x = g.reshape(-1, 3).astype(float).copy()
    alt = x.copy()
    fest_f = fest.reshape(-1)
    anker = x[fest_f].copy()
    # Schnittmuster: u waagrecht, v senkrecht
    schritt_v = np.where(np.arange(Z - 1) < bogen_bis, bogen_faktor * np.linalg.norm(np.diff(g[:, S // 2], axis=0), axis=1),
                         np.abs(np.diff(g[:, S // 2, 1])))
    v_mitte = np.concatenate([[0.0], np.cumsum(schritt_v)])
    y_an = x[:, 1].copy()
    u = (np.arange(S)[None, :] - (S - 1) / 2) / (S - 1) * np.asarray(breiten)[:, None]
    if je_spalte:
        v_spalten = np.concatenate([np.zeros((1, S)), np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2), axis=0)])
    else:
        v_spalten = np.repeat(v_mitte[:, None], S, axis=1)
    P = np.stack([u, v_spalten], axis=-1).reshape(-1, 2)
    idx = np.arange(Z * S).reshape(Z, S)
    a_l, b_l, k_l = [], [], []
    for a_, b_, k_ in ((idx[:, :-1], idx[:, 1:], 1.0), (idx[:-1, :], idx[1:, :], 1.0),
                       (idx[:-1, :-1], idx[1:, 1:], 0.5), (idx[:-1, 1:], idx[1:, :-1], 0.5),
                       (idx[:, :-2], idx[:, 2:], biegung), (idx[:-2, :], idx[2:, :], biegung)):
        a_l.append(a_.ravel()); b_l.append(b_.ravel()); k_l.append(np.full(a_.size, k_))
    A, B, K = np.concatenate(a_l), np.concatenate(b_l), np.concatenate(k_l)
    rest = np.linalg.norm(P[A] - P[B], axis=1)
    if je_spalte:
        g0 = g.reshape(-1, 3)
        reihe_l = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(axis=1)
        f_ = np.asarray(breiten) / np.maximum(reihe_l, 1e-6)            # Weite je Reihe
        zA, sA = np.divmod(A, S); zB, sB = np.divmod(B, S)
        d_ = g0[B] - g0[A]
        # Anteil in Richtung der Reihe (zwischen den Spalten) wird geweitet, der Rest bleibt
        quer = g[zA, np.minimum(sA + 1, S - 1)] - g[zA, np.maximum(sA - 1, 0)]
        quer /= np.linalg.norm(quer, axis=1, keepdims=True) + 1e-12
        h_ = np.einsum("ij,ij->i", d_, quer)
        rest_q = d_ - h_[:, None] * quer
        fm = 0.5 * (f_[zA] + f_[zB])
        rest = np.sqrt((h_ * fm) ** 2 + np.einsum("ij,ij->i", rest_q, rest_q))
        if bogen_bis > 0:
            # bis zur Zeile bogen_bis leicht gespannt (Waffenrock bis zum Gürtel: der Überschuss der außen angelegten
            # Anfangslage sammelte sich sonst über dem Gürtel zu einem Bausch)
            # (bogen_senkrecht: nur zwischen den Reihen; waagrecht gespannt zog es die Raffung über dem Gürtel glatt)
            rest[(zA <= bogen_bis) & (zB <= bogen_bis) & ((zA != zB) | (not bogen_senkrecht))] *= bogen_faktor
    w = (~fest_f).astype(float)
    baeume = [(cKDTree(kp_), kp_, kn_, ko_) for kp_, kn_, ko_ in kollisionen]
    an_f = anliegen.reshape(-1) if anliegen is not None else np.zeros(len(x), bool)
    schwer = np.array([0.0, -9.81, 0.0]) * (1.0 / 60.0) ** 2

    def kollision(x_):
        for nr_, (baum, kp, kn, koff) in enumerate(baeume):
            _, j = baum.query(x_, k=3)
            p_, n_, o_ = kp[j].mean(axis=1), kn[j].mean(axis=1), koff[j].mean(axis=1)
            n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-9
            d_ = np.einsum("ij,ij->i", x_ - p_, n_)
            # nur nahe der Schicht: sonst schob die vordere Bahn des Waffenrocks Punkte des Umhangs neben dem Körper
            # durch ihn hindurch nach vorn
            nah_ = np.linalg.norm(x_ - p_, axis=1) < o_ + 0.06
            rein = (d_ < o_) & nah_ & ~fest_f
            x_[rein] += (o_[rein] - d_[rein])[:, None] * n_[rein]
            if nr_ == 0 and an_f.any():
                x_[an_f] = p_[an_f] + n_[an_f] * anliegen_off
                x_[an_f, 1] = y_an[an_f]
        if aussen is not None:
            x_ = aussen(x_, ~fest_f)
        return x_

    for _ in range(schritte):
        vel = (x - alt) * daempfung
        alt = x.copy()
        x = x + vel + schwer * w[:, None]
        for _ in range(iterationen):
            d = x[B] - x[A]
            l = np.linalg.norm(d, axis=1) + 1e-12
            ws = w[A] + w[B]
            f = np.where(ws > 0, (l - rest) / l / np.maximum(ws, 1e-9), 0.0) * K
            korr = np.zeros_like(x); zahl = np.zeros(len(x))
            np.add.at(korr, A, (f * w[A])[:, None] * d)
            np.add.at(korr, B, -(f * w[B])[:, None] * d)
            np.add.at(zahl, A, K); np.add.at(zahl, B, K)
            x += korr / np.maximum(zahl, 1.0)[:, None] * 1.5
            x[fest_f] = anker
            x = kollision(x)
    # Dehnung begrenzen: Wolle und Leinen geben kaum nach, die weichen Federn hatten sich unter der Schwerkraft
    # gelängt (Säume zu tief). Nur Kanten über ihrer Länge werden gekürzt, ohne Schwerkraft.
    for _ in range(60):
        d = x[B] - x[A]
        l = np.linalg.norm(d, axis=1) + 1e-12
        ws = w[A] + w[B]
        f = np.where((ws > 0) & (l > rest * 1.01) & (K >= 1.0), (l - rest) / l / np.maximum(ws, 1e-9), 0.0)
        korr = np.zeros_like(x); zahl = np.zeros(len(x))
        np.add.at(korr, A, (f * w[A])[:, None] * d)
        np.add.at(korr, B, -(f * w[B])[:, None] * d)
        np.add.at(zahl, A, (f != 0)); np.add.at(zahl, B, (f != 0))
        x += korr / np.maximum(zahl, 1.0)[:, None]
        x[fest_f] = anker
        x = kollision(x)
    # zum Schluss jede Spalte von oben nach unten genau auf ihre Länge (die Jacobi-Schritte geben unter der Last
    # nach; die Ecken eines weiten Schnitts hingen sonst bis zum Boden)
    rest_v = np.diff(v_spalten, axis=0)
    for _ in range(4):
        xg = x.reshape(Z, S, 3)
        for zi in range(1, Z):
            d = xg[zi] - xg[zi - 1]
            l = np.linalg.norm(d, axis=1) + 1e-12
            zu_lang = (l > rest_v[zi - 1]) & ~fest[zi]
            xg[zi, zu_lang] = xg[zi - 1, zu_lang] + d[zu_lang] / l[zu_lang, None] * rest_v[zi - 1, zu_lang, None]
        x = kollision(xg.reshape(-1, 3))
    return x.reshape(Z, S, 3)


def kollider(pos, nor, off, mitte_z):
    """Kollisionspunkte mit Normalen, die vom Körper weg zeigen: zeigen sie überwiegend zur Körperachse, werden alle
    umgedreht (einzeln umdrehen ginge zwischen den Beinen schief)."""
    r = pos - np.array([0.0, 0.0, mitte_z])
    r[:, 1] = 0.0
    nor = nor.copy()
    if np.mean(np.einsum("ij,ij->i", nor, r)) < 0:
        nor *= -1
    return pos, nor, np.broadcast_to(np.asarray(off, float), (len(pos),)).copy()


ARMKNOCHEN = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky", "clavicle_schulter")


def ohne_armknochen(jw, namen, ersatz):
    """Gewichte einer Ecke (Knochen, Gewichte) ohne Arm- und Teilknochen, neu verteilt; ersatz, wenn nichts bleibt.
    Für Stoff, der im Stand drapiert und in die Bindung zurückgerechnet wird (Umhang, Waffenrock): Rumpfecken neben
    der Achsel tragen Anteile des Oberarms; der hängt im Stand weit anders als in der Bindung (A-Haltung). Mit ihm
    zurückgerechnet zerriss der Stoff in der Bindung (Waffenrock hinten Kanten bis 40 cm), und die Normalen, die der Kern
    dort berechnet, gaben nach dem Skinnen Lichtkanten wie Stufen (Umhang der Wache, 16.12.2026)."""
    d_ = {j: w for j, w in zip(*jw) if w > 0 and not namen[j].startswith(ARMKNOCHEN)}
    if not d_:
        return ([ersatz, 0, 0, 0], [1.0, 0.0, 0.0, 0.0])
    sm_ = sum(d_.values())
    k_ = sorted(d_.items(), key=lambda kv: -kv[1])[:4]
    return ([j for j, _ in k_] + [0] * (4 - len(k_)), [w / sm_ for _, w in k_] + [0.0] * (4 - len(k_)))


def huelle_radial(punkte, abstaende, mitte_xz, y_min, y_max, winkel_schritt=np.radians(3.0), hoehe_schritt=0.02,
                  haengend=False, quer=False):
    """Außenhülle um eine lotrechte Achse: je Winkel und Höhe der größte Abstand der Punkte (plus ihrem Abstand) von
    der Achse, über die Nachbarfelder ausgeweitet. Gibt eine Funktion (Punkte, frei) → Punkte zurück, die freie Punkte
    innerhalb der Hülle waagrecht auf sie hinausschiebt. Für Stoff, der außen um alles fällt (Umhang): Kollision über
    Flächennormalen war bei gefalteten Lagen darunter unzuverlässig und schob ihn durcheinander.
    haengend: je Winkel wie eine von oben hängende Schnur (nach unten nie enger, von Anlage zu Anlage gerade): Stoff legt
    sich nicht in jede Einbuchtung unter dem Arm oder über der Hand (dort standen Stufen)."""
    nw = int(np.ceil(2 * np.pi / winkel_schritt))
    nh = int(np.ceil((y_max - y_min) / hoehe_schritt)) + 1
    karte = np.zeros((nh, nw))
    dx, dz = punkte[:, 0] - mitte_xz[0], punkte[:, 2] - mitte_xz[1]
    wi = ((np.arctan2(dx, -dz) + np.pi) / winkel_schritt).astype(int) % nw
    hi = np.clip(((punkte[:, 1] - y_min) / hoehe_schritt).astype(int), 0, nh - 1)
    np.maximum.at(karte, (hi, wi), np.hypot(dx, dz) + abstaende)
    for _ in range(1):          # Lücken zwischen den Punkten schließen
        k_ = karte.copy()
        for a_, b_ in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k_ = np.maximum(k_, np.roll(np.roll(karte, a_, 0), b_, 1))
        karte = k_
    winkel = (np.arange(nw) + 0.5) * winkel_schritt - np.pi

    def quer_spannen():
        # je Höhe waagrecht gespannt: der Schnitt ist die konvexe Hülle (Stoff liegt über der Mulde zwischen Arm und
        # Rücken, nicht in ihr; einzeln hängende Spalten sprangen dort zickzack aus und ein, Wache 16.12.2026)
        from scipy.spatial import ConvexHull
        for h_ in range(nh):
            belegt = np.flatnonzero(karte[h_] > 0)
            if len(belegt) < 3:
                continue
            q = np.column_stack([np.sin(winkel[belegt]), -np.cos(winkel[belegt])]) * karte[h_, belegt][:, None]
            try:
                ecken = q[ConvexHull(q).vertices]
            except Exception:
                continue
            # Strahl vom Mittelpunkt je Winkel mit den Kanten der Hülle schneiden
            a_ = ecken
            b_ = np.roll(ecken, -1, 0)
            for w_ in belegt:
                d_ = np.array([np.sin(winkel[w_]), -np.cos(winkel[w_])])
                e_ = b_ - a_
                nenner = d_[0] * e_[:, 1] - d_[1] * e_[:, 0]
                ok = np.abs(nenner) > 1e-12
                t_ = np.where(ok, (a_[:, 0] * e_[:, 1] - a_[:, 1] * e_[:, 0]) / np.where(ok, nenner, 1), -1)
                u_ = np.where(ok, (a_[:, 0] * d_[1] - a_[:, 1] * d_[0]) / np.where(ok, nenner, 1), -1)
                treffer = t_[(t_ > 0) & (u_ >= -1e-9) & (u_ <= 1 + 1e-9)]
                if len(treffer):
                    karte[h_, w_] = max(karte[h_, w_], float(treffer.max()))

    def senkrecht_haengen():
        for w_ in range(nw):
            sp = karte[:, w_]
            belegt = np.flatnonzero(sp > 0)
            if not len(belegt):
                continue
            neu = sp.copy()
            h0 = belegt[-1]; r0 = sp[h0]
            while True:
                tiefer = np.arange(h0)
                tiefer = tiefer[sp[tiefer] > 0]
                if not len(tiefer):
                    neu[:h0] = r0
                    break
                steig = (sp[tiefer] - r0) / (h0 - tiefer)
                k = int(np.argmax(steig))
                if steig[k] <= 0:
                    neu[:h0] = r0
                    break
                h1 = tiefer[k]
                neu[h1:h0 + 1] = r0 + (sp[h1] - r0) * (h0 - np.arange(h1, h0 + 1)) / (h0 - h1)
                h0, r0 = h1, sp[h1]
            karte[:, w_] = neu

    if haengend:
        senkrecht_haengen()
        if quer:
            for _ in range(2):
                quer_spannen()
                senkrecht_haengen()

    def radius(phi, y):
        """Radius der Hülle im Winkel phi (0 = hinten, wie oben) auf Höhe y."""
        w_ = int((phi + np.pi) / winkel_schritt) % nw
        return float(karte[int(np.clip((y - y_min) / hoehe_schritt, 0, nh - 1)), w_])

    def schieben(x, frei):
        dx_, dz_ = x[:, 0] - mitte_xz[0], x[:, 2] - mitte_xz[1]
        r_ = np.hypot(dx_, dz_)
        w_ = ((np.arctan2(dx_, -dz_) + np.pi) / winkel_schritt).astype(int) % nw
        h_ = np.clip(((x[:, 1] - y_min) / hoehe_schritt).astype(int), 0, nh - 1)
        soll = karte[h_, w_]
        rein = frei & (r_ < soll) & (r_ > 1e-6)
        f_ = soll[rein] / r_[rein]
        x = x.copy()
        x[rein, 0] = mitte_xz[0] + dx_[rein] * f_
        x[rein, 2] = mitte_xz[1] + dz_[rein] * f_
        return x
    schieben.radius = radius
    return schieben


def umhang_im_stand(P_ober, P_alles, hals, spalten, zeilen, y_unten, phi_max, ab_oben, ab_seite, falten=0.03,
                    seed=17, huelle=None):
    # ab_oben, ab_seite: Abstand je Punkt (Arrays zu P_ober, P_alles)
    """Anfangslage eines Umhangs in der Standhaltung (Rückmeldung 16.12.2026: der Umhang hing an einer Linie hinter dem
    Nacken, stand 5 cm vom Rücken ab und lag nicht auf den Schultern). Spalten im Winkel phi um den Halsansatz
    (0 = Mitte hinten, ±phi_max bis vor die Schultern, dort ist er vorn geschlossen). Jede Spalte ist ein Schnitt durch
    den Umhang: vom Kragen am Hals über die Oberkante von Schulter und Arm nach außen (ab_oben darüber), von der
    Schulterkante lotrecht bis y_unten, außen um alles darunter (ab_seite). Gleichmäßig nach Bogenlänge verteilt.
    P_ober: Punkte (Rumpf, Arme, ohne Kopf; Waffenrock, Gürtel) für die Oberkante; die Oberkante ist die Hülle der
    Kugeln mit ihrem Abstand um jeden Punkt (Abstand senkrecht zur Fläche, auch auf den schrägen Schultern; lotrecht
    gemessen stach das Kettenhemd am Trapezmuskel durch). P_alles: alles, worüber er fällt (mit Waffenrock).
    hals: Halsansatz (3,). Gibt (Gitter [zeilen, spalten, 3], Reihe der Schulterkante je Spalte) zurück."""
    from scipy.spatial import cKDTree
    hx, hy, hz = hals
    baum_o = cKDTree(P_ober[:, [0, 2]])
    w_a = np.arctan2(P_alles[:, 0] - hx, -(P_alles[:, 2] - hz))
    r_a = np.hypot(P_alles[:, 0] - hx, P_alles[:, 2] - hz)
    band = (P_ober[:, 1] > hy - 0.05) & (P_ober[:, 1] < hy + 0.02)
    w_h = np.arctan2(P_ober[band, 0] - hx, -(P_ober[band, 2] - hz))
    r_h = np.hypot(P_ober[band, 0] - hx, P_ober[band, 2] - hz)
    zufall = np.random.default_rng(seed)
    phase = zufall.uniform(0, 2 * np.pi, 3)
    g = np.zeros((zeilen, spalten, 3))
    kante = np.zeros(spalten, int)
    phis = np.linspace(-phi_max, phi_max, spalten)
    # Schulterkante je Spalte: Nachbarn dürfen nicht weit auseinander liegen. Vorn endete die äußerste Spalte schon am
    # Schlüsselbein (die Brust fällt steil ab), die nächste lief über die Schulter bis zum Arm: 15 cm lange Kanten und ein
    # Zipfel vorn an der Schulter (Wache 16.12.2026). Erst ohne Vorgabe rechnen, dann jede Spalte mindestens bis zur
    # Kante der Nachbarn weniger 3 cm je Spalte führen.
    r_kante = np.zeros(spalten)
    for durchgang in range(2):
        if durchgang:
            r_mind = np.array([max(r_kante[k] - 0.03 * abs(k - c) for k in range(spalten)) for c in range(spalten)])
            if huelle is not None:
                # wenigstens bis an die Hülle, auf die der hängende Teil darunter kommt (vorn fällt die Brust steil ab,
                # die Kante lag dicht am Hals, und die Reihe darunter sprang 11 cm hinaus vor den Oberarm)
                r_mind = np.maximum(r_mind, [huelle.radius(phi, y_k - 0.04) for phi, y_k in zip(phis, y_kante)])
        else:
            r_mind = np.zeros(spalten)
        g, kante, r_kante, y_kante = _umhang_spalten(phis, r_mind, g, kante, r_kante, hx, hy, hz, baum_o, P_ober,
                                                     P_alles, w_a, r_a, w_h, r_h, ab_oben, ab_seite, y_unten, zeilen,
                                                     falten, phase)
    # Ausreißer zwischen Nachbarspalten: Vorn an der Schulter spannte sich eine Spalte waagrecht über den
    # abgespreizten Arm, die nächste folgte ihm hinab; dazwischen standen Vierecke bis 12 cm lang (Zacken an der
    # Schulterecke, Wache 16.12.2026). Ecken an Kanten über dem 1,8-fachen ihrer Zeile zum Mittel der Nachbarn ziehen
    # (vor dem Fallen; der Kragen bleibt), bis keine mehr übersteht.
    zeilen_, spalten_ = g.shape[:2]
    q_mitte = np.median(np.linalg.norm(np.diff(g, axis=1), axis=2), axis=1)
    l_mitte = np.median(np.linalg.norm(np.diff(g, axis=0), axis=2), axis=1)
    for _ in range(60):
        du_ = np.linalg.norm(np.diff(g, axis=1), axis=2) > 1.8 * q_mitte[:, None]
        dv_ = np.linalg.norm(np.diff(g, axis=0), axis=2) > 1.8 * l_mitte[:, None]
        lang_ = np.zeros((zeilen_, spalten_), bool)
        lang_[:, :-1] |= du_; lang_[:, 1:] |= du_; lang_[:-1] |= dv_; lang_[1:] |= dv_
        lang_[:2] = False
        if not lang_.any():
            break
        q_ = np.pad(g, ((1, 1), (1, 1), (0, 0)), mode="edge")
        m_ = 0.25 * (q_[:-2, 1:-1] + q_[2:, 1:-1] + q_[1:-1, :-2] + q_[1:-1, 2:])
        g = np.where(lang_[:, :, None], m_, g)
    return g, kante


def _umhang_spalten(phis, r_mind, g, kante, r_kante, hx, hy, hz, baum_o, P_ober, P_alles, w_a, r_a, w_h, r_h, ab_oben,
                    ab_seite, y_unten, zeilen, falten, phase):
    """Die Schnitte der Spalten für umhang_im_stand (r_mind: Schulterkante mindestens so weit außen)."""
    g = g.copy(); kante = kante.copy(); r_kante = r_kante.copy(); y_kante = np.zeros(len(phis))

    def oberkante_d(d, r_):
        q_ = np.array([hx, hz]) + d * r_
        idx_ = baum_o.query_ball_point(q_, float(ab_oben.max()))
        if not idx_:
            return None
        d2_ = np.sum((P_ober[idx_][:, [0, 2]] - q_) ** 2, axis=1)
        hk_ = P_ober[idx_, 1] + np.sqrt(np.maximum(ab_oben[idx_] ** 2 - d2_, 0.0))
        hk_[d2_ > ab_oben[idx_] ** 2] = -9.0
        return hk_.max() if hk_.max() > -1.0 else None

    # Kragen dicht am Hals, mit vollem Abstand über allem darunter (am Trapezmuskel stach sonst das Kettenhemd durch).
    # Früher rückte er nach außen, wo darunter etwas höher stand (angehoben stand er in Zacken hoch); seit der
    # Waffenrock eine zum Hals steigende Schulternaht hat, lag der Kragen so 5 cm unter ihr, und die Schulterteile
    # standen über dem Umhang (Frau, 16.12.2026). Jetzt wird er gehoben und die Höhe über die Spalten geglättet
    # (gleitendes Maximum, dann Mittel): so folgt er der Halslinie ohne Zacken.
    r_kr = np.zeros(len(phis)); y_kr = np.zeros(len(phis))
    for si, phi in enumerate(phis):
        d = np.array([np.sin(phi), -np.cos(phi)])
        nahe = np.abs(np.angle(np.exp(1j * (w_h - phi)))) < 0.25
        r_kr[si] = (np.percentile(r_h[nahe], 90) if nahe.any() else 0.07) + 0.02
        y_kr[si] = hy - 0.01 - 0.05 * (1.0 - np.cos(phi)) / 2.0                 # vorn tiefer (Schlüsselbein)
        h_k = oberkante_d(d, r_kr[si])
        if h_k is not None:
            y_kr[si] = max(y_kr[si], h_k)
    y_kr = np.array([y_kr[max(c - 2, 0):c + 3].max() for c in range(len(phis))])
    for _ in range(3):
        y_kr[1:-1] = 0.25 * y_kr[:-2] + 0.5 * y_kr[1:-1] + 0.25 * y_kr[2:]
    for si, phi in enumerate(phis):
        d = np.array([np.sin(phi), -np.cos(phi)])          # Richtung in (x, z)
        r, y = r_kr[si], y_kr[si]

        def oberkante(r_, d=d):
            return oberkante_d(d, r_)
        profil = [(r, y)]
        # über Schulter und Arm nach außen, solange etwas darunter ist (der letzte Punkt ist die Schulterkante)
        while r < 0.45:
            r += 0.01
            h = oberkante(r)
            if h is None:
                if r < r_mind[si]:                           # noch bis zur Kante der Nachbarn: mit ihnen weiter
                    profil.append((r, profil[-1][1]))
                    continue
                break
            if h < profil[-1][1] - 0.10 and r >= r_mind[si]:   # fällt steil ab: Schulterkante
                break
            if r < r_mind[si] and h < profil[-1][1] - 0.10:
                # über die Mulde vor der Schulter gespannt (die Brust fällt dort steil ab): kaum fallend
                profil.append((r, profil[-1][1] - 0.003))
            else:
                profil.append((r, min(h, profil[-1][1])))
        ie = len(profil) - 1
        r_kante[si], y_kante[si] = profil[-1]
        r_e, y_e = profil[-1]
        # Von der Schulterkante fällt der Stoff wie an einer Schnur: lotrecht, bis etwas weiter außen steht
        # (Schulterblatt, Gesäß, Waffenrock, Arm); von Anlage zu Anlage gerade, unter der letzten wieder lotrecht. Das ist
        # die äußere Hülle im Schnitt der Spalte (vorher stand er überall so weit ab wie die weiteste Stelle).
        unter = (P_alles[:, 1] < y_e) & (P_alles[:, 1] > y_unten) & \
            (np.abs(np.angle(np.exp(1j * (w_a - phi)))) < 0.12)
        qy, qr = P_alles[unter, 1], r_a[unter] + ab_seite[unter]
        ry, rr_ = y_e, r_e
        while len(qy):
            tiefer = qy < ry - 0.01
            if not tiefer.any():
                break
            steig = (qr[tiefer] - rr_) / (ry - qy[tiefer])
            k = int(np.argmax(steig))
            if steig[k] <= 0:
                break
            ry, rr_ = float(qy[tiefer][k]), float(qr[tiefer][k])
            profil.append((rr_, ry))
            qy, qr = qy[tiefer], qr[tiefer]
        profil.append((profil[-1][0], y_unten))
        pr = np.array(profil)
        bl = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(pr[:, 0]), np.diff(pr[:, 1])))])
        # oben dichter (über Schulter und Schulterkante knickt der Schnitt; grobe Reihen schnitten die Ecke ab, und der
        # Waffenrock stach dort durch)
        t = bl[-1] * np.linspace(0, 1, zeilen) ** 1.35
        rr = np.interp(t, bl, pr[:, 0])
        yy = np.interp(t, bl, pr[:, 1])
        kante[si] = int(np.searchsorted(t, bl[ie]))
        # Falten im hängenden Teil: nach außen, unten tiefer
        tiefe = np.clip((y_e - yy) / max(y_e - y_unten, 0.1), 0.0, 1.0)
        s_ = phi * 0.3
        # Falten von gut 15 cm Breite (schwerer Wollstoff); die kürzere Welle lag nahe am Spaltenabstand und gab Zickzack
        # und kantige Lappen an den Seiten (Wache 16.12.2026)
        welle = 0.5 + 0.5 * (0.8 * np.sin(s_ / 0.15 * 2 * np.pi + phase[0]) + 0.2 * np.sin(s_ / 0.11 * 2 * np.pi + phase[1]))
        rr = rr + falten * tiefe * welle
        g[:, si, 0] = hx + d[0] * rr
        g[:, si, 2] = hz + d[1] * rr
        g[:, si, 1] = yy
    return g, kante, r_kante, y_kante


# ---------- glTF schreiben ----------

class Gltf:
    def __init__(self):
        self.bin = bytearray(); self.views = []; self.accs = []; self.g = {"asset": {"version": "2.0",
            "generator": "sorrowland mensch_bauen.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [],
            "meshes": [], "materials": [], "textures": [], "images": [], "samplers": [{"magFilter": 9729,
            "minFilter": 9987}], "skins": []}

    def acc(self, arr, komp, typ, ziel=None, minmax=False):
        while len(self.bin) % 4:
            self.bin += b"\0"
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[komp]
        daten = np.ascontiguousarray(arr.astype(dt)).tobytes()
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(daten)}
        if ziel:
            v["target"] = ziel
        self.views.append(v); self.bin += daten
        a = {"bufferView": len(self.views) - 1, "componentType": komp, "count": int(arr.shape[0]), "type": typ}
        if minmax:
            a["min"] = arr.min(0).tolist(); a["max"] = arr.max(0).tolist()
        self.accs.append(a)
        return len(self.accs) - 1

    def textur(self, uri):
        self.g["images"].append({"uri": uri})
        self.g["textures"].append({"source": len(self.g["images"]) - 1, "sampler": 0})
        return len(self.g["textures"]) - 1

    def material(self, name, farb_uri=None, farbe=(1, 1, 1, 1), rau=0.8, alpha=None, doppelt=False, normal_uri=None,
                 rau_uri=None):
        m = {"name": name, "pbrMetallicRoughness": {"baseColorFactor": list(farbe), "metallicFactor": 0.0,
                                                    "roughnessFactor": rau}, "doubleSided": doppelt}
        if farb_uri:
            m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": self.textur(farb_uri)}
        if normal_uri:
            m["normalTexture"] = {"index": self.textur(normal_uri)}
        if rau_uri:      # Rauheit im Grünkanal; der Faktor skaliert sie (glTF)
            m["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {"index": self.textur(rau_uri)}
        if alpha == "MASK":
            m["alphaMode"] = "MASK"; m["alphaCutoff"] = 0.4
        elif alpha == "BLEND":
            m["alphaMode"] = "BLEND"
        self.g["materials"].append(m)
        return len(self.g["materials"]) - 1

    def schreibe(self, datei):
        name = datei.with_suffix(".bin").name
        (datei.parent / name).write_bytes(self.bin)
        self.g["buffers"] = [{"uri": name, "byteLength": len(self.bin)}]
        self.g["bufferViews"] = self.views; self.g["accessors"] = self.accs
        datei.write_text(json.dumps(self.g))


def dreiecke(flaechen):
    out = []
    for ecken in flaechen:
        for i in range(1, len(ecken) - 1):
            out.append((ecken[0], ecken[i], ecken[i + 1]))
    return out


def normalen(pos, tri):
    n = np.zeros_like(pos)
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, tri[:, k], fn)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def zerlege_nach_uv(ecken_pos, uv, flaechen, gewichte_je_ecke):
    """OBJ-Flächen (Ecke + UV getrennt indiziert) in glTF-Ecken (je Paar eine) umwandeln."""
    paare = {}
    pos, tex, jw, tri = [], [], [], []
    for ecken, uvs in flaechen:
        ids = []
        for e, t in zip(ecken, uvs):
            k = (e, t)
            if k not in paare:
                paare[k] = len(pos)
                pos.append(ecken_pos[e]); tex.append(uv[t] if t >= 0 else (0.0, 0.0)); jw.append(gewichte_je_ecke[e])
            ids.append(paare[k])
        tri.extend(dreiecke([ids]))
    return np.array(pos), np.array(tex), jw, np.array(tri)


# ---------- Haut: Vielfalt, Poren, Glanz ----------

def uv_maske(groesse, flaechen, vt, wert_je_ecke, unschaerfe):
    """Malt einen Wert je Körperecke in die UV-Karte (je Dreieck der Mittelwert) und weicht ihn auf."""
    from PIL import ImageDraw, ImageFilter
    klein = groesse // 4
    im = Image.new("L", (klein, klein), 0)
    zeichner = ImageDraw.Draw(im)
    for ecken, uvs in flaechen:
        w = float(np.mean([wert_je_ecke[e] for e in ecken]))
        if w <= 0.002:
            continue
        punkte = [(vt[t][0] * klein, (1.0 - vt[t][1]) * klein) for t in uvs if t >= 0]
        if len(punkte) >= 3:
            zeichner.polygon(punkte, fill=int(min(w, 1.0) * 255))
    im = im.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(unschaerfe))
    return np.asarray(im.resize((groesse, groesse), Image.BILINEAR), np.float32) / 255.0


def haut_zonen(flaechen, vt, V, kopf, g=1024):
    """Zonen der Haut als Masken im UV des MakeHuman-Körpers (V in Metern, A-Haltung, kopf: Kopfgelenk): Sonne
    (Gesicht, Hals, Hände, halb die Unterarme), Röte (Nase, Wangen, Ohren), Bart, Hände, Glanz (Nase, Stirn, Lippen),
    Lippen, Gesicht, Hals (Kinn bis Halsansatz) und der untere Teil des Gesichts. Gibt ein Wörterbuch der Masken
    [g, g] und die Bartwerte je Ecke. Genutzt von bearbeite_haut und werkzeuge/persona_haut.py."""
    hx, hy, hz = kopf
    n = len(V)
    vorn = np.clip((V[:, 2] - hz - 0.02) / 0.06, 0, 1)                       # Gesichtsseite des Kopfes
    am_kopf = (V[:, 1] > hy - 0.03).astype(np.float32)
    gesicht = am_kopf * vorn
    hals = ((V[:, 1] > hy - 0.16) & (V[:, 1] <= hy - 0.03)).astype(np.float32)
    haende = np.zeros(n, np.float32)
    ids_arm = {i for ecken, _ in flaechen for i in ecken}
    # Hände: weit außen und unterhalb der Hüfte in der A-Haltung
    haende[(np.abs(V[:, 0]) > 0.33) & (V[:, 1] < 1.05)] = 1.0
    unterarm = ((np.abs(V[:, 0]) > 0.25) & (V[:, 1] < 1.2)).astype(np.float32)
    # Gesichtspunkte aus der Form: die Nasenspitze ist der vorderste Punkt in der Mitte des Kopfes
    mittig = (np.abs(V[:, 0] - hx) < 0.015) & (V[:, 1] > hy) & (V[:, 1] < hy + 0.3)
    nase_y = float(V[mittig][np.argmax(V[mittig][:, 2]), 1])
    mund_y = nase_y - 0.035
    kinn_y = nase_y - 0.075
    # Kopf: vom Kinn (mit dem Bereich unter dem Kinn) aufwärts; das Kopfgelenk sitzt bei MakeHuman auf Nasenhöhe
    am_kopf = (V[:, 1] > kinn_y - 0.05).astype(np.float32)
    gesicht = am_kopf * vorn
    nase = gesicht * np.clip(1.0 - np.hypot(V[:, 0] - hx, (V[:, 1] - (nase_y + 0.005)) * 0.8) / 0.03, 0, 1)
    wangen = gesicht * np.clip(1.0 - np.abs(np.abs(V[:, 0] - hx) - 0.045) / 0.025, 0, 1) * \
        np.clip(1.0 - np.abs(V[:, 1] - (nase_y - 0.012)) / 0.03, 0, 1)
    ohren = am_kopf * np.clip((np.abs(V[:, 0] - hx) - 0.065) / 0.01, 0, 1) * np.clip(1 - np.abs(V[:, 1] - nase_y) / 0.04, 0, 1)
    # Bart: Kinn, Kieferlinie bis zu den Ohren, unter dem Kinn; oben bis knapp unter die Wangenknochen
    seitlich = np.clip(1.0 - (np.abs(V[:, 0] - hx) - 0.055) / 0.02, 0, 1)
    bart = am_kopf * np.clip((V[:, 2] - hz + 0.02) / 0.04, 0, 1) * seitlich * \
        np.clip(((nase_y - 0.03) - V[:, 1]) / 0.015, 0, 1) * np.clip((V[:, 1] - (kinn_y - 0.035)) / 0.015, 0, 1)
    am_kopf_ = am_kopf
    oberlippe = gesicht * np.clip(1.0 - np.abs(V[:, 1] - (mund_y + 0.014)) / 0.007, 0, 1) * \
        np.clip(1.0 - np.abs(V[:, 0] - hx) / 0.03, 0, 1)
    lippen = gesicht * np.clip(1.0 - np.abs(V[:, 1] - mund_y) / 0.007, 0, 1) * np.clip(1.0 - np.abs(V[:, 0] - hx) / 0.026, 0, 1)
    stirn = gesicht * np.clip((V[:, 1] - (nase_y + 0.05)) / 0.03, 0, 1) * np.clip(1.0 - np.abs(V[:, 0] - hx) / 0.06, 0, 1)
    m = lambda w, b: uv_maske(g, flaechen, vt, w, b)
    # Hals vom Kinn bis zum Halsansatz: in der MakeHuman-Haut liegt er auf dem Körper (blass), das Gesicht auf der
    # Kopffläche (dunkler); ohne Angleichen leuchtet unter dem Kinn eine helle Stelle
    hals = (np.clip((V[:, 1] - (kinn_y - 0.17)) / 0.05, 0, 1) * np.clip((kinn_y + 0.01 - V[:, 1]) / 0.02, 0, 1)
            ).astype(np.float32) * (1.0 - vorn)          # auch die Kehle unter dem Kinn (sie liegt auf der Kopffläche)
    M_hals = m(hals, 6)
    M_sonne = m(np.maximum.reduce([gesicht, hals, haende, unterarm * 0.5]), 6)
    M_rot = m(np.maximum.reduce([nase, wangen * 0.8, ohren]), 5)
    bart = np.maximum(bart, oberlippe) * (1.0 - np.clip(lippen * 2.5, 0, 1))      # die Lippen bleiben frei
    M_bart = m(bart, 3)
    M_haende = m(haende, 4)
    M_glanz = m(np.maximum.reduce([nase, stirn, lippen]), 4)
    M_lippen = m(lippen, 2)
    M_gesicht = m(gesicht, 4)
    M_g = m(gesicht * np.clip((kinn_y + 0.06 - V[:, 1]) / 0.03, 0, 1), 4)       # unterer Teil des Gesichts
    return {"sonne": M_sonne, "rot": M_rot, "bart": M_bart, "haende": M_haende, "glanz": M_glanz,
            "lippen": M_lippen, "gesicht": M_gesicht, "hals": M_hals, "unten": M_g}, bart


def bearbeite_haut(farbe_bild, ziel, flaechen, vt, V, kopf, maenner, zufall, opt):
    """Aus der MakeHuman-Haut eine eigene je Figur: Bräune an Gesicht, Hals und Händen, Röte an Nase, Wangen und
    Ohren, Bartschatten, Sommersprossen oder Flecken, Schmutz an den Händen; dazu Normalkarte (Poren, Falten aus der
    Farbe und feinem Rauschen) und Rauheit (Stirn, Nase, Lippen glänzen). Schreibt haut.jpg, haut_normal.png,
    haut_rau.png."""
    from PIL import ImageFilter
    g = 1024
    a = np.asarray(Image.open(farbe_bild).convert("RGB").resize((g, g), Image.LANCZOS), np.float32) / 255.0
    z, bart = haut_zonen(flaechen, vt, V, kopf, g)
    M_hals, M_sonne, M_rot, M_bart, M_haende = z["hals"], z["sonne"], z["rot"], z["bart"], z["haende"]
    M_glanz, M_lippen, M_gesicht = z["glanz"], z["lippen"], z["gesicht"]

    braeune = float(opt.get("braeune", zufall.uniform(0.1, 0.6)))
    roete = float(opt.get("roete", zufall.uniform(0.1, 0.55)))
    bartschatten = float(opt.get("bart", zufall.uniform(0.3, 0.9) if maenner else 0.0))
    sprossen = float(opt.get("sommersprossen", zufall.choice([0.0, 0.0, 0.0, 0.5, 0.9])))
    schmutz = float(opt.get("schmutz", zufall.uniform(0.0, 0.6)))
    ton = np.array([float(x) for x in opt.get("hautton", "%.3f,%.3f,%.3f" % tuple(
        np.array([1.0, 1.0, 1.0]) + zufall.uniform(-0.06, 0.04) + np.array([0.0, zufall.uniform(-0.03, 0.01), zufall.uniform(-0.05, 0.0)]))).split(",")])

    rng = np.random.default_rng(zufall.randint(0, 1 << 30))
    def rauschen(skala, glatt):
        z = rng.random((g // skala + 2, g // skala + 2)).astype(np.float32)
        im = Image.fromarray((z * 255).astype(np.uint8)).resize((g, g), Image.BICUBIC)
        if glatt:
            im = im.filter(ImageFilter.GaussianBlur(glatt))
        return np.asarray(im, np.float32) / 255.0
    fleckig = rauschen(24, 6)                                           # ungleichmäßige Bräune
    a = a * ton
    M_g = z["unten"]
    if (M_g > 0.5).any() and ((M_hals > 0.5) & (M_g < 0.05)).any():
        verh = a[M_g > 0.5].mean(0) / np.maximum(a[(M_hals > 0.5) & (M_g < 0.05)].mean(0), 1e-3)
        verh = np.clip(verh, 0.6, 1.05)
        a = a * (1.0 - M_hals[..., None]) + a * verh * M_hals[..., None]
    sonne = M_sonne[..., None] * braeune * (0.75 + 0.5 * fleckig[..., None])
    a = a * (1.0 - sonne) + a * np.array([0.9, 0.8, 0.72]) * sonne       # gebräunt: etwas dunkler, wärmer
    rot = M_rot[..., None] * roete
    a = a * (1.0 - rot * 0.5) + np.array([0.75, 0.32, 0.28]) * a.mean(axis=2, keepdims=True) * 1.6 * rot * 0.5
    if bartschatten > 0:
        stoppeln = rauschen(1, 0) > (0.55 - 0.25 * bartschatten)
        b = M_bart[..., None] * bartschatten * (0.55 + 0.45 * stoppeln[..., None])
        a = a * (1.0 - b * 0.4) + np.array([0.2, 0.19, 0.19]) * b * 0.4
    if sprossen > 0:
        punkte = (rauschen(3, 0) > 0.86).astype(np.float32)
        punkte = np.asarray(Image.fromarray((punkte * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
        f = (np.maximum(M_gesicht, M_sonne * 0.5) * punkte * sprossen)[..., None]
        a = a * (1.0 - f * 0.45) + a * np.array([0.7, 0.48, 0.32]) * f * 0.45
    if schmutz > 0:
        dreck = M_haende[..., None] * schmutz * (0.5 + 0.5 * rauschen(16, 3)[..., None])
        a = a * (1.0 - dreck * 0.5) + np.array([0.22, 0.18, 0.13]) * dreck * 0.5
    a = a * (1.0 + (M_lippen[..., None] * np.array([0.08, -0.05, -0.03])))
    # feine Unregelmäßigkeit überall (Haut ist nie gleichmäßig)
    a = a * (0.96 + 0.08 * rauschen(6, 1.5)[..., None])
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(ziel / "haut.jpg", quality=92)

    # Normalkarte: Hochpass der Helligkeit (Falten, Poren der Vorlage) plus feine Poren
    hell = a.mean(axis=2)
    weich = np.asarray(Image.fromarray((hell * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    # Falten der Vorlage schwach, Poren fein (ein Bildpunkt sind etwa 2 mm im Gesicht)
    hoehe = (hell - weich) * 0.6 + (rauschen(1, 0.4) - 0.5) * 0.05
    dx = np.roll(hoehe, -1, 1) - np.roll(hoehe, 1, 1)
    dy = np.roll(hoehe, -1, 0) - np.roll(hoehe, 1, 0)
    staerke = 1.0
    nrm = np.stack([-dx * staerke, dy * staerke, np.ones_like(dx)], axis=2)
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(ziel / "haut_normal.png", optimize=True)
    # Rauheit (glTF: G-Kanal), Metall 0
    rau = 0.62 - 0.2 * M_glanz - 0.12 * M_lippen + 0.06 * (rauschen(4, 1) - 0.5) + 0.1 * (M_haende * schmutz)
    mr = np.zeros((g, g, 3), np.float32); mr[..., 1] = np.clip(rau, 0.25, 0.9)
    Image.fromarray((mr * 255).astype(np.uint8)).save(ziel / "haut_rau.png", optimize=True)
    return {"braeune": round(braeune, 2), "roete": round(roete, 2), "bart": round(bartschatten, 2),
            "sommersprossen": sprossen, "schmutz": round(schmutz, 2)}, {"bart": bart}


# ---------- Selbst gezeichnete Texturen: Barthaar, Kettengeflecht ----------

def zeichne_barthaar(datei, zufall):
    """Kachel aus vielen kurzen, leicht gebogenen Haaren (weiß, die Figur färbt), Alpha zwischen den Haaren."""
    from PIL import ImageDraw, ImageFilter
    g = 512
    im = Image.new("RGBA", (g, g), (255, 255, 255, 0))
    z = ImageDraw.Draw(im)
    for _ in range(9000):
        x, y = zufall.uniform(0, g), zufall.uniform(0, g)
        laenge = zufall.uniform(10, 34)
        w = zufall.gauss(1.57, 0.35)             # meist nach unten
        hell = int(zufall.uniform(150, 255))
        punkte = []
        for k in range(5):
            t = k / 4
            punkte.append((x + np.cos(w + 0.3 * t * zufall.uniform(-1, 1)) * laenge * t, y + np.sin(w) * laenge * t))
        for dx in (-g, 0, g):                    # kachelbar
            for dy in (-g, 0, g):
                z.line([(px + dx, py + dy) for px, py in punkte], fill=(hell, hell, hell, int(zufall.uniform(150, 255))),
                       width=2)
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(datei, optimize=True)


def ausbluten(im, schritte=24):
    """Farbe in die durchsichtigen Bereiche eines RGBA-Bilds ausbluten (sonst ziehen Mipmaps und Filter die Farbe
    dort, meist Weiß, an die Ränder: helle Säume und Flecken an Haaren und Brauen)."""
    from PIL import ImageFilter
    a = np.asarray(im.convert("RGBA"), np.float32)
    rgb, al = a[..., :3].copy(), a[..., 3]
    gueltig = (al > 8).astype(np.float32)
    summe = rgb * gueltig[..., None]
    for _ in range(schritte):
        if gueltig.min() > 0:
            break
        # Mittel der gültigen Nachbarn in die ungültigen Pixel
        nb = np.zeros_like(summe); ng = np.zeros_like(gueltig)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            nb += np.roll(np.roll(summe, dy, 0), dx, 1)
            ng += np.roll(np.roll(gueltig, dy, 0), dx, 1)
        neu = (gueltig == 0) & (ng > 0)
        summe[neu] = nb[neu] / ng[neu][:, None]
        gueltig[neu] = 1.0
    if gueltig.min() == 0:
        mittel = summe[gueltig > 0].mean(0) if (gueltig > 0).any() else np.array([128.0, 128.0, 128.0])
        summe[gueltig == 0] = mittel
    out = np.dstack([np.where(al[..., None] > 8, rgb, summe), al]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def zeichne_haarstraehnen(datei, zufall, spalten=4):
    """Atlas für Haar- und Bartkarten (selbst gezeichnet, CC0): spalten nebeneinanderliegende Karten. Jede Karte
    hält einige Büschel (Strähnen) mit Lücken dazwischen, jedes aus vielen feinen Haaren; zur Spitze hin laufen die
    Büschel einzeln und durchsichtig aus. Der Rand der Karte bleibt frei (die Karte darf nicht als Rechteck zu sehen
    sein). Weiß mit leichten Unterschieden, die Figur färbt; an der Wurzel dunkler (Schatten im Haar)."""
    from PIL import ImageDraw, ImageFilter
    b, h = 1024, 1024
    breite = b // spalten
    farbe = np.zeros((h, b, 3), np.float32); alpha = np.zeros((h, b), np.float32)
    for sp in range(spalten):
        im = Image.new("L", (breite, h), 0)
        hell_im = Image.new("L", (breite, h), 0)
        z = ImageDraw.Draw(im); zh = ImageDraw.Draw(hell_im)
        buschel = 3 + sp % 3
        for bi in range(buschel):
            mitte = breite * (0.2 + 0.6 * (bi + zufall.uniform(0.25, 0.75)) / buschel)
            halb = breite * zufall.uniform(0.06, 0.1)
            ende = h * zufall.uniform(0.6, 0.98)          # Büschel enden verschieden
            schwung = zufall.uniform(-0.08, 0.08) * breite
            for _ in range(int(55 * halb / (breite * 0.08))):
                x0 = mitte + zufall.gauss(0.0, halb * 0.5)
                laenge = ende * zufall.uniform(0.7, 1.0)
                dicke = 2 if zufall.random() < 0.7 else 3
                hell = zufall.uniform(0.7, 1.0)
                punkte = []
                for k in range(12):
                    t = k / 11
                    x = x0 + schwung * t * t + (mitte - x0) * 0.55 * t      # zur Spitze hin zusammen
                    punkte.append((x, t * laenge))
                for k in range(11):
                    t = k / 11
                    deckung = int(255 * (1.0 - max(0.0, t - 0.45) / 0.55))
                    z.line([punkte[k], punkte[k + 1]], fill=deckung, width=dicke if t < 0.6 else max(1, dicke - 1))
                    zh.line([punkte[k], punkte[k + 1]], fill=int(255 * hell), width=dicke)
        # einzelne lose Haare zwischen den Büscheln
        for _ in range(25):
            x0 = zufall.uniform(breite * 0.15, breite * 0.85)
            laenge = h * zufall.uniform(0.3, 0.8)
            z.line([(x0, 0), (x0 + zufall.uniform(-10, 10), laenge)], fill=int(zufall.uniform(120, 220)), width=1)
            zh.line([(x0, 0), (x0, laenge)], fill=230, width=1)
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0
        hl = np.asarray(hell_im.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0
        y = np.linspace(0, 1, h)[:, None]
        wurzel = 0.65 + 0.35 * np.clip(y / 0.3, 0, 1)
        ton = np.where(a > 0.02, hl / np.maximum(a, 1e-3), 0.85).clip(0.6, 1.0) * wurzel
        farbe[:, sp * breite:(sp + 1) * breite] = ton[..., None]
        alpha[:, sp * breite:(sp + 1) * breite] = np.clip(a, 0, 1)
    bild = np.dstack([farbe * 255, alpha * 255]).clip(0, 255).astype(np.uint8)
    ausbluten(Image.fromarray(bild, "RGBA")).save(datei, optimize=True)


def baue_karten(wurzeln, normalen_w, richtungen, laengen, breiten, flaeche_pts, flaeche_nor, schwerkraft, abstand,
                spalten, zufall, abstehen=0.0, glieder=4, rand_max=0.012):
    """Haarkarten: je Wurzel ein schmaler Streifen aus glieder Abschnitten, der der Fläche (flaeche_pts mit Normalen)
    im Abstand abstand folgt und sich mit schwerkraft (0 … 1) nach unten neigt. Die Kartenebene liegt in der Fläche
    (Strähnen liegen auf), die Normalen sind die der Fläche (weich wie ein Volumen beleuchtet). abstehen: Anteil der
    Karten, die mit der Spitze leicht abstehen (lockere Silhouette).
    Gibt Ecken, Normalen, UV, Dreiecke und je Ecke den Index der Wurzel zurück."""
    from scipy.spatial import cKDTree
    baum = cKDTree(flaeche_pts)
    unten = np.array([0.0, -1.0, 0.0])
    P, N, UV, T, W = [], [], [], [], []
    for i in range(len(wurzeln)):
        p = wurzeln[i].copy(); n = normalen_w[i]; d = richtungen[i]
        L = laengen[i]; b = breiten[i]
        spalte = zufall.randrange(spalten)
        steht_ab = zufall.random() < abstehen
        punkte, nor_ = [], []
        for k in range(glieder + 1):
            if k > 0:
                # Richtung: zur Fläche tangential, mit Schwerkraft nach unten
                d = d + unten * schwerkraft * (1.0 / glieder) * 2.0
                d = d - n * np.dot(d, n)
                d /= (np.linalg.norm(d) + 1e-9)
                p = p + d * (L / glieder)
                abst_, j = baum.query(p)
                n_neu = flaeche_nor[j]
                # über den Rand der Fläche hinaus (Stirn, Nacken, Schläfe): die Karte endet hier
                seitlich = (p - flaeche_pts[j]) - n_neu * np.dot(p - flaeche_pts[j], n_neu)
                if np.linalg.norm(seitlich) > rand_max:
                    p = punkte[-1] + d * (L / glieder) * 0.3
                    for _k in range(k, glieder + 1):
                        punkte.append(p.copy()); nor_.append(n.copy())
                        p = p + d * 0.0005
                    break
                # auf den Abstand über der Fläche bringen (nicht hinein, nicht weit weg)
                hoehe = np.dot(p - flaeche_pts[j], n_neu)
                ziel = abstand * (1.0 + 0.3 * k / glieder) + (0.008 * (k / glieder) ** 2 if steht_ab else 0.0)
                p = p + n_neu * (ziel - hoehe) * (0.9 if hoehe < ziel else 0.5)
                n = n_neu
            punkte.append(p.copy()); nor_.append(n.copy())
        punkte = punkte[:glieder + 1]; nor_ = nor_[:glieder + 1]
        basis = len(P)
        for k in range(glieder + 1):
            t = k / glieder
            if k < glieder:
                dk = punkte[k + 1] - punkte[k]
            else:
                dk = punkte[k] - punkte[k - 1]
            seite = np.cross(nor_[k], dk); seite /= (np.linalg.norm(seite) + 1e-9)
            halb = b * 0.5 * (1.0 - 0.45 * t)
            for sgn, u in ((-1, 0.0), (1, 1.0)):
                P.append(punkte[k] + seite * halb * sgn)
                N.append(nor_[k])
                UV.append(((spalte + 0.03 + 0.94 * u) / spalten, 0.01 + 0.98 * t))
                W.append(i)
        for k in range(glieder):
            a = basis + 2 * k
            T += [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
    return np.array(P), np.array(N), np.array(UV), np.array(T, dtype=np.int64), np.array(W)


def _ecken_normalen(pos, tri, mitte):
    """Normalen je Ecke (gemittelt), nach außen gerichtet (von mitte weg)."""
    n = normalen(pos, tri)
    innen = np.einsum("ij,ij->i", n, pos - mitte) < 0
    n[innen] *= -1
    return n


def flaechen_punkte(pos, tri, anzahl, zufall_np):
    """Zufällige Punkte auf einer Dreiecksfläche (nach Fläche gewichtet) mit Normalen und dem Dreieck."""
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    kreuz = np.cross(b - a, c - a)
    fl = np.linalg.norm(kreuz, axis=1)
    wahl = zufall_np.choice(len(tri), size=anzahl, p=fl / fl.sum())
    r1 = np.sqrt(zufall_np.random(anzahl)); r2 = zufall_np.random(anzahl)
    pts = a[wahl] * (1 - r1)[:, None] + b[wahl] * (r1 * (1 - r2))[:, None] + c[wahl] * (r1 * r2)[:, None]
    nor = kreuz[wahl] / (fl[wahl][:, None] + 1e-12)
    return pts, nor, wahl


def wachse_leithaare(PH, tri_h, kopf_ids, Vk, tri_k, kopf_mitte, anzahl, punkte, lang, zufall_np):
    """Leithaare für das Strähnenhaar (CLOTH, Stufe 3): Wurzeln auf der Kopfhaut unter der Haarform von MakeHuman
    (PH, tri_h), jedes Haar wächst entlang der Außenseite der Haarform (1,5 mm darüber) vom Wirbel aus, bis die Form
    endet, und wird auf punkte gleich lange Glieder verteilt. Gibt eine Liste von Punktreihen zurück."""
    from scipy.spatial import cKDTree
    nor_h = _ecken_normalen(PH, tri_h, kopf_mitte)
    baum_h = cKDTree(PH)
    # Kopfhaut unter der Haarform: Ecken des Kopfes, über denen (außen) die Haarform liegt
    nor_k = _ecken_normalen(Vk, tri_k, kopf_mitte)
    d, j = baum_h.query(Vk)
    ueber = np.einsum("ij,ij->i", PH[j] - Vk, nor_k) > -0.003
    bedeckt = (d < 0.045) & ueber
    tri_b = np.array([t for t in tri_k if bedeckt[t].all()])
    if len(tri_b) == 0:
        return []
    wurzeln, nw, _ = flaechen_punkte(Vk, tri_b, anzahl, zufall_np)
    aussen = np.einsum("ij,ij->i", nw, wurzeln - kopf_mitte) < 0
    nw[aussen] *= -1
    wirbel = kopf_mitte + np.array([0.0, 0.085, -0.045])
    unten = np.array([0.0, -1.0, 0.0])
    schritt = 0.003
    laenge_max = 0.7 if lang else 0.13
    haare = []
    for r, n in zip(wurzeln, nw):
        linie = [r - n * 0.001]
        # erst hinaus bis knapp unter die Außenseite der Haarform
        _, k = baum_h.query(r)
        ziel = PH[k] + nor_h[k] * 0.0015
        if np.dot(ziel - r, n) > 0.002:
            linie.append(ziel)
        p = linie[-1].copy()
        d0 = p - wirbel
        d0 -= nor_h[k] * np.dot(d0, nor_h[k])
        richt = d0 / (np.linalg.norm(d0) + 1e-9)
        gelaufen = 0.0
        while gelaufen < laenge_max:
            richt = richt + unten * (0.08 if lang else 0.02)
            q = p + richt / (np.linalg.norm(richt) + 1e-9) * schritt
            # Fläche der Haarform hier: Mittel der vier nächsten Ecken (ihr Gitter ist grob, Ecken liegen 1 bis 2 cm
            # auseinander)
            dd, kk = baum_h.query(q, k=4)
            gw = 1.0 / (dd + 1e-4)
            mitte_f = (PH[kk] * gw[:, None]).sum(0) / gw.sum()
            n_ = (nor_h[kk] * gw[:, None]).sum(0); n_ /= (np.linalg.norm(n_) + 1e-9)
            k = kk[0]
            seitlich = (q - mitte_f) - n_ * np.dot(q - mitte_f, n_)
            if dd[0] > 0.025 or np.linalg.norm(seitlich) > 0.018:     # die Haarform endet hier
                break
            # kurzes Haar: an den Schläfen (vordere Kopfhälfte) nicht tiefer als bis zum Ohransatz
            if not lang and q[2] > kopf_mitte[2] - 0.015 and q[1] < kopf_mitte[1] + 0.025:
                break
            q = mitte_f + seitlich + n_ * 0.0015      # knapp außerhalb: die Haarform bleibt als dunkle Unterlage
            richt = q - p
            richt -= n_ * np.dot(richt, n_)
            richt /= (np.linalg.norm(richt) + 1e-9)
            gelaufen += np.linalg.norm(q - p)
            p = q
            linie.append(p.copy())
        if gelaufen < 0.012:                          # am Rand: wenigstens 1,2 cm in Wuchsrichtung
            for _ in range(4):
                p = p + richt * schritt
                linie.append(p.copy())
        # gleich lange Glieder
        linie = np.array(linie)
        seg = np.linalg.norm(np.diff(linie, axis=0), axis=1)
        s_ = np.concatenate([[0.0], np.cumsum(seg)])
        ziele = np.linspace(0.0, s_[-1], punkte)
        haare.append(np.stack([np.interp(ziele, s_, linie[:, a]) for a in range(3)], axis=1))
    return haare


def zeichne_kettengeflecht(farbe_datei, normal_datei):
    """Kachel aus versetzten Ringen (8 x 8): Farbe mit Lücken (Alpha), Normalkarte aus der Ringhöhe."""
    g, n = 256, 8
    yy, xx = np.mgrid[0:g, 0:g].astype(np.float32)
    hoehe = np.zeros((g, g), np.float32)
    zelle = g / n
    for zi in range(-1, n + 1):
        for si in range(-1, n + 1):
            cx = (si + 0.5 * (zi % 2)) * zelle
            cy = zi * zelle * 0.9
            d = np.hypot(xx - cx, (yy - cy) * 1.15)
            ring = np.clip(1.0 - np.abs(d - zelle * 0.42) / (zelle * 0.13), 0, 1)
            hoehe = np.maximum(hoehe, ring * (0.7 + 0.3 * np.cos((xx - cx) / zelle * 2.0)))
    alpha = (hoehe > 0.08).astype(np.float32)
    hell = 0.35 + 0.55 * hoehe
    rgba = np.stack([hell * 0.78, hell * 0.79, hell * 0.82, alpha], axis=2)
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA").save(farbe_datei, optimize=True)
    dx = np.roll(hoehe, -1, 1) - np.roll(hoehe, 1, 1)
    dy = np.roll(hoehe, -1, 0) - np.roll(hoehe, 1, 0)
    nrm = np.stack([-dx * 3, dy * 3, np.ones_like(dx)], axis=2)
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(normal_datei, optimize=True)


# ---------- Stoffe (Poly Haven, CC0) ----------

# Stoffe von Poly Haven (CC0): Name → (Bestand, Mindestkontrast der entsättigten Farbe; None: Farbe bleibt)
STOFFE = {"kittel": ("rough_linen", 14.0), "beinlinge": ("poly_wool_herringbone", 12.0),
          "umhang": ("caban", 12.0), "leder": ("brown_leather", None)}


def lade_stoffe(ordner):
    """Farb-, Normal- und Rauheitskarte (1k) je Stoff. Die Farbe wird entsättigt (die Figur färbt mit
    baseColorFactor) und hat dabei einen Mindestkontrast (Standardabweichung in Grauwerten), damit Gewebe und
    Unregelmäßigkeiten nah sichtbar bleiben; die Rauheit liegt im Grünkanal (glTF metallicRoughness)."""
    import urllib.request
    ordner.mkdir(parents=True, exist_ok=True)
    kopf = {"User-Agent": "sorrowland-werkzeuge/1.0"}
    for name, (ph, kontrast) in STOFFE.items():
        if (ordner / f"{name}_rau.jpg").exists():
            continue
        info = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{ph}", headers=kopf)).read())
        for art, ziel in (("Diffuse", "farbe"), ("nor_gl", "normal"), ("Rough", "rau")):
            url = info[art]["1k"]["jpg"]["url"]
            daten = urllib.request.urlopen(urllib.request.Request(url, headers=kopf)).read()
            (ordner / f"{name}_{ziel}.jpg").write_bytes(daten)
        im = Image.open(ordner / f"{name}_rau.jpg").convert("L")
        r = np.asarray(im, np.float32)
        rgb = np.stack([np.zeros_like(r), r, np.zeros_like(r)], axis=2)
        Image.fromarray(rgb.astype(np.uint8)).save(ordner / f"{name}_rau.jpg", quality=92)
        if kontrast is not None:   # Leder behält sein Braun
            im = Image.open(ordner / f"{name}_farbe.jpg").convert("RGB")
            a = np.asarray(im, np.float32)
            grau = a.mean(axis=2, keepdims=True)
            grau = grau / max(1.0, grau.mean()) * 170.0          # mittleres Grau, Muster bleibt
            sd = float(grau.std())
            if sd < kontrast:
                grau = 170.0 + (grau - 170.0) * (kontrast / max(sd, 0.5))
            Image.fromarray(np.clip(np.repeat(grau, 3, axis=2), 0, 255).astype(np.uint8)).save(ordner / f"{name}_farbe.jpg", quality=90)


SCHUH_RAND = 0.1      # Oberkante der Schuhe (knapp über dem Knöchel)


def wendeschuhe(V, ids, ecken_jw, mitte_x):
    """Wendeschuhe (13./14. Jh.) als eigenes Netz über einem Leisten aus den Fußmaßen. Bisher war es die konvexe
    Hülle des Fußes, gerundet: ein glänzender Klumpen ohne Sohle und Spitze (Rückmeldung 16.12.2026).
    Je Seite: Achse Ferse–Zehen aus den Fußecken in Bodennähe; je Station längs der Achse Breite, Mitte und Höhe des
    Fußes (plus Leder). Daraus
      Oberleder: Querschnitte (unten flach, oben rund), Ferse halbrund, Spitze 1,5 cm über die Zehen hinaus
                 leicht spitz zulaufend; hinten und an den Seiten bis unter den Knöchel, vorn der Einschlupf
                 bis zum Rist (offen; Kante mit Lederdicke durch saum_rand),
      Sohle:     5 mm dick, 1,5 mm über das Oberleder hinaus, mit scharfen Kanten (eigene Ecken je Fläche),
      Riemen:    über den Rist vor dem Knöchel (Knebel- oder Schnallenriemen der Zeit).
    Gewichte: von der nächsten Fußecke, über Nachbarn im Raum geglättet (der Schuh biegt sich als Ganzes).
    Rückgabe: Ecken, Flächen, Gewichte je Ecke, Helligkeit je Ecke (Sohle und Riemen dunkler, Eckfarbe)."""
    from scipy.spatial import cKDTree
    alle_pos, alle_fl, alle_ton = [], [], []
    basis = 0

    def glatt(x, n=2):
        for _ in range(n):
            x = np.concatenate([[x[0]], (x[:-2] + 2 * x[1:-1] + x[2:]) / 4, [x[-1]]])
        return x

    for seite in (-1, 1):
        s_ids = [i for i in ids if (V[i][0] - mitte_x) * seite > 0]
        if len(s_ids) < 8:
            continue
        P = V[s_ids]
        y0 = float(P[:, 1].min())
        unten = P[P[:, 1] < y0 + 0.03][:, [0, 2]]
        m_ = unten.mean(0)
        _, _, vt = np.linalg.svd(unten - m_)
        d = vt[0] if vt[0][1] > 0 else -vt[0]          # zu den Zehen (+z)
        e = np.array([d[1], -d[0]])                     # quer (Hand: rechts von der Laufrichtung)
        tief = P[P[:, 1] < SCHUH_RAND]
        u_p = (tief[:, [0, 2]] - m_) @ d
        v_p = (tief[:, [0, 2]] - m_) @ e
        u0, u1 = u_p.min(), u_p.max()
        L = u1 - u0
        # Stationen: 4 mm hinter der Ferse bis 15 mm vor den Zehen, an den Enden dichter (die Rundungen von Ferse
        # und Spitze waren sonst an der Sohlenkante stufig)
        N = 56
        us = u0 - 0.004 + (L + 0.019) * (0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, N)))
        vmin, vmax, ytop = np.full(N, np.nan), np.full(N, np.nan), np.full(N, np.nan)
        wo_min, wo_max = np.full(N, np.nan), np.full(N, np.nan)     # ganze Höhe (Knöchel)
        for k, u in enumerate(us):
            sel = np.abs(u_p - min(max(u, u0 + 0.004), u1 - 0.004)) < 0.008
            sel_u = sel & (tief[:, 1] < y0 + 0.04)                     # Fuß am Boden: Grundriss der Sohle
            if sel.any():
                wo_min[k], wo_max[k], ytop[k] = v_p[sel].min(), v_p[sel].max(), tief[sel, 1].max()
            if sel_u.any():
                vmin[k], vmax[k] = v_p[sel_u].min(), v_p[sel_u].max()
        for a in (vmin, vmax, ytop, wo_min, wo_max):
            ok = ~np.isnan(a)
            a[:] = glatt(np.interp(us, us[ok], a[ok]))
        c = (vmin + vmax) / 2
        W = (vmax - vmin) / 2 + 0.004
        # oben (am Rand) so weit, dass der Knöchel Platz hat, auf die Mitte unten bezogen
        W_o = glatt(np.maximum(wo_max - c, c - wo_min) + 0.005, 4)
        # Grundriss: Ferse rund (Radius ihrer halben Breite), Spitze über die letzten 5 cm elliptisch, leicht spitz
        rf = float(np.clip(np.mean(W[(us > u0 + 0.03) & (us < u0 + 0.05)]), 0.025, 0.05))   # Ferse halbrund
        t_f = np.clip((us[0] + rf - us) / rf, 0, 1)
        W *= np.sqrt(np.clip(1 - t_f ** 2, 0, 1))
        a_s = u1 + 0.015 - 0.055
        t_s = np.clip((us - a_s) / (us[-1] - a_s), 0, 1)
        W *= np.clip(1 - t_s ** 2.2, 0, 1) ** 0.6
        W = np.maximum(W, 0.0015)
        W_o = np.maximum(W_o * np.sqrt(np.clip(1 - t_f ** 2, 0, 1)), W)   # die Ferse hinten auch oben rund
        H = np.maximum(ytop + 0.006, y0 + 0.03)
        H = H - (H - (y0 + 0.026)) * t_s ** 3               # Spitze flacher auslaufend
        H = y0 + 0.001 + (H - y0 - 0.001) * np.sqrt(np.clip(1 - t_s ** 6, 0.05, 1))   # vorn rund, keine Klinge
        # Einschlupf: hinten 8,5 cm über dem Boden, an den Seiten 7,5, vorn bis an den Rist
        u_th = u0 + 0.52 * L
        rand = y0 + np.interp(us, [us[0], u0 + 0.25 * L, u_th - 0.03], [0.085, 0.075, 0.07])
        uebergang = np.clip((us - (u_th - 0.03)) / 0.03, 0, 1)
        rand = np.where(us <= u_th, rand * (1 - uebergang) + (H - 0.002) * uebergang, np.inf)
        # Im Einschlupf steile Wände bis zum Rand (Querschnitt hoch angesetzt, oben offen); zum Rist hin auf H
        H_r = np.where(us <= u_th, H + (np.maximum(H, y0 + 0.16) - H) * (1 - uebergang), H)
        yb = y0 + 0.001

        def punkt(k, a_, w_=None, h_=None):
            """Querschnitt bei Station k, Winkel a_ (0 außen, π/2 oben, π innen, 3π/2 unten)"""
            w_u = W[k] if w_ is None else w_
            h_ = H_r[k] if h_ is None else h_
            ca, sa = np.cos(a_), np.sin(a_)
            if sa >= 0:
                y = yb + (h_ - yb) * sa ** (2 / 2.2)
                # zur Kante des Einschlupfs hin auf die Knöchelbreite (sonst drückte der Knöchel durch)
                w_o = w_u + (W_o[k] - W[k]) if np.isfinite(rand[k]) else w_u
                t_ = np.clip((y - yb) / max(min(rand[k], h_) - yb, 1e-4), 0, 1) if np.isfinite(rand[k]) else 0.0
                v = (w_u + (w_o - w_u) * t_ ** 1.5) * np.sign(ca) * abs(ca) ** (2 / 2.4)
            else:
                v = w_u * np.sign(ca) * abs(ca) ** (2 / 10)
                y = yb - 0.002 * abs(sa) ** (2 / 10)
            xz = m_ + d * us[k] + e * (c[k] + v)
            return np.array([xz[0], y, xz[1]])

        # Je Station ein Bogen von oben außen über die Sohle nach oben innen (RING Ecken, im Uhrzeigersinn von
        # vorn gesehen). Geschlossen (vor dem Einschlupf): ganzer Umlauf von der Mitte oben. Offen: von der Kante
        # außen bis zur Kante innen, die Lücke oben ist der Einschlupf; seine Kante liegt genau auf dem Rand.
        RING = 36
        offen_k = np.isfinite(rand)
        netz = np.zeros((N, RING, 3))
        for k in range(N):
            if offen_k[k]:
                q_ = np.clip((rand[k] - yb) / max(H_r[k] - yb, 1e-4), 0, 1) ** (2.2 / 2)
                a_o = np.arcsin(min(q_, 1.0))
                winkel = a_o - (np.pi + 2 * a_o) * np.arange(RING) / (RING - 1)
            else:
                winkel = np.pi / 2 - 2 * np.pi * np.arange(RING) / RING
            netz[k] = [punkt(k, a_) for a_ in winkel]
            if offen_k[k]:
                netz[k, [0, -1], 1] = rand[k]
        pos_o = netz.reshape(-1, 3)
        fl_o = []
        idx = lambda k, r: k * RING + r % RING
        for k in range(N - 1):
            for r in range(RING):
                if r == RING - 1 and (offen_k[k] or offen_k[k + 1]):
                    continue                       # Einschlupf
                fl_o.append([idx(k, r), idx(k + 1, r), idx(k + 1, r + 1), idx(k, r + 1)])
        # Kappen an Ferse und Spitze (Fächer zur Mitte des Rings; offen: zur Mitte der Lücke oben, sonst liefe der
        # Rand des Einschlupfs als Schlitz die Ferse hinab)
        kappen = []
        for k in (0, N - 1):
            mitte = len(pos_o)
            pos_o = np.vstack([pos_o, (netz[k][0] + netz[k][-1]) / 2 if offen_k[k] else netz[k].mean(0)])
            for r in range(RING):
                if r == RING - 1 and offen_k[k]:
                    continue
                kappen.append([mitte, idx(k, r), idx(k, r + 1)])

        ton_o = np.ones(len(pos_o))
        # Rand des Einschlupfs eingefasst (dunkler Lederstreifen, 6 mm)
        for k in range(N):
            if np.isfinite(rand[k]):
                ton_o[k * RING:(k + 1) * RING] *= np.where(netz[k, :, 1] > rand[k] - 0.006, 0.72, 1.0)
        ton_o[:N * RING] *= np.where(pos_o[:N * RING, 1] < y0 + 0.008, 0.85, 1.0)   # über der Sohle angeschmutzt
        # Sohle: oben (y0+1 mm), Seitenwand, unten (y0-4 mm), je mit eigenen Ecken (scharfe Kanten)
        RAND_S = 28
        ws = W + 0.0015
        # Umriss: je Station die beiden Außenpunkte; als geschlossene Linie Ferse → außen → Spitze → innen
        aussen = [m_ + d * us[k] + e * (c[k] + ws[k]) for k in range(N)]
        innen_l = [m_ + d * us[k] + e * (c[k] - ws[k]) for k in range(N)]
        umriss = np.array(aussen + innen_l[::-1])
        U_ = len(umriss)
        y_o, y_u = y0 + 0.001, y0 - 0.004
        s_pos, s_fl = [], []
        o_ = len(pos_o)
        # Deckfläche und Bodenfläche: Streifen zwischen außen und innen je Station
        for y_, umk in ((y_o, False), (y_u, True)):
            b0 = o_ + len(s_pos)
            for k in range(N):
                s_pos.append([aussen[k][0], y_, aussen[k][1]])
                s_pos.append([innen_l[k][0], y_, innen_l[k][1]])
            for k in range(N - 1):
                f_ = [b0 + 2 * k, b0 + 2 * k + 1, b0 + 2 * k + 3, b0 + 2 * k + 2]
                s_fl.append(f_[::-1] if umk else f_)
        b0 = o_ + len(s_pos)
        for j in range(U_):
            s_pos.append([umriss[j][0], y_o, umriss[j][1]])
            s_pos.append([umriss[j][0], y_u, umriss[j][1]])
        for j in range(U_):
            j2 = (j + 1) % U_
            s_fl.append([b0 + 2 * j, b0 + 2 * j + 1, b0 + 2 * j2 + 1, b0 + 2 * j2])
        pos_s = np.array(s_pos)
        ton_s = np.full(len(pos_s), 0.5)
        # Riemen über den Rist: Band knapp 2 cm breit am Ende des Einschlupfs, über dem Fuß (nur wo der Fuß dort
        # nicht höher als 1,5 cm über dem Rand steht; sonst liefe er das Schienbein hinauf)
        r_pos, r_fl = [], []
        b_r = o_ + len(pos_s)
        ks = [k for k in range(N) if u_th - 0.026 <= us[k] <= u_th - 0.006 and ytop[k] < rand[k] + 0.015]
        if len(ks) >= 2:
            BOG = 18
            for k in ks:
                h_k = ytop[k] + 0.005
                for j in range(BOG + 1):
                    a_ = np.radians(25) + (np.pi - 2 * np.radians(25)) * j / BOG
                    q = punkt(k, a_, W[k] + 0.0025, max(h_k, rand[k] + 0.004))
                    q[1] = min(q[1], max(h_k, rand[k] + 0.004))
                    r_pos.append(q)
            for a in range(len(ks) - 1):
                for j in range(BOG):
                    r_fl.append([b_r + a * (BOG + 1) + j, b_r + (a + 1) * (BOG + 1) + j,
                                 b_r + (a + 1) * (BOG + 1) + j + 1, b_r + a * (BOG + 1) + j + 1])
        pos_r = np.array(r_pos).reshape(-1, 3)
        ton_r = np.full(len(pos_r), 0.62)
        pos = np.vstack([pos_o, pos_s, pos_r])
        fl = fl_o + s_fl + r_fl
        ton = np.concatenate([ton_o, ton_s, ton_r])
        # Umlauf je Teil nach außen (vom Schwerpunkt des Schuhs weg)
        schwer = pos_o.mean(0)
        for von, bis in ((0, len(fl_o)), (len(fl_o), len(fl_o) + len(s_fl)), (len(fl_o) + len(s_fl), len(fl))):
            if bis <= von:
                continue
            t_ = np.array(dreiecke(fl[von:bis]))
            a, b, c3 = pos[t_[:, 0]], pos[t_[:, 1]], pos[t_[:, 2]]
            fn = np.cross(b - a, c3 - a)
            r_ = (a + b + c3) / 3 - schwer
            r_[:, 1] *= 0.3
            if np.sum(np.einsum("ij,ij->i", fn, r_)) < 0:
                fl[von:bis] = [f_[::-1] for f_ in fl[von:bis]]
        # Kappendreiecke einzeln nach außen (längs der Achse weg von der Schuhmitte): im Spiel werden Rückseiten
        # weggeschnitten, an der Ferse klaffte sonst ein Spalt
        mitte_s = pos_o[:N * RING].mean(0)
        for f_ in kappen:
            a3, b3, c3 = pos[f_[0]], pos[f_[1]], pos[f_[2]]
            fl.append(f_[::-1] if np.dot(np.cross(b3 - a3, c3 - a3), (a3 + b3 + c3) / 3 - mitte_s) < 0 else f_)
        alle_pos.append(pos)
        alle_fl += [[i + basis for i in f_] for f_ in fl]
        alle_ton.append(ton)
        basis += len(pos)
    pos = np.vstack(alle_pos)
    # Gewichte: nächste Fußecke, dann über die 10 nächsten Schuhecken geglättet
    baum = cKDTree(V[ids])
    _, naechste = baum.query(pos)
    dicht = [{j: w_ for j, w_ in zip(*ecken_jw[ids[n_]]) if w_ > 0} for n_ in naechste]
    _, nb = cKDTree(pos).query(pos, k=10)
    for _ in range(6):
        neu_d = []
        for i in range(len(pos)):
            d_ = {}
            for n_ in nb[i]:
                for j, w_ in dicht[n_].items():
                    d_[j] = d_.get(j, 0.0) + w_ / len(nb[i])
            neu_d.append(d_)
        dicht = neu_d
    jw = []
    for d_ in dicht:
        p_ = sorted(d_.items(), key=lambda kv: -kv[1])[:4]
        sm = sum(x for _, x in p_)
        jw.append(([j for j, _ in p_] + [0] * (4 - len(p_)), [x / sm for _, x in p_] + [0.0] * (4 - len(p_))))
    return pos, alle_fl, jw, np.concatenate(alle_ton)


def zerlege_kasten(pos_alle, nor_alle, flaechen, gewichte_je_ecke, kachel):
    """Flächen mit Kastenprojektion (je Fläche die Achse ihrer Normale; kachel: Wiederholungen je Meter);
    die Normalen bleiben glatt (nor_alle)."""
    paare = {}
    pos, nor, tex, jw, tri = [], [], [], [], []
    for ecken in flaechen:
        p = pos_alle[ecken]
        fn = np.cross(p[1] - p[0], p[2] - p[0])
        a = int(np.argmax(np.abs(fn)))
        ids = []
        for e in ecken:
            k = (e, a)
            if k not in paare:
                paare[k] = len(pos)
                q = pos_alle[e]
                pos.append(q); nor.append(nor_alle[e]); jw.append(gewichte_je_ecke[e])
                tex.append((q[(a + 1) % 3] * kachel, q[(a + 2) % 3] * kachel))
            ids.append(paare[k])
        tri.extend(dreiecke([ids]))
    return np.array(pos), np.array(nor), np.array(tex), jw, np.array(tri)


SAUM_DICKE = {"stoff": 0.004, "leder": 0.003}     # sichtbare Dicke an offenen Kanten (Meter)


def saum_rand(pos, nor, tex, jw, tri, farben, dicke):
    """Stoffdicke: An jeder offenen Kante (Saum, Ärmel, Halsausschnitt, Bahnränder) ein schmaler Streifen von der Kante
    um dicke nach innen (gegen die Normale). Ohne ihn endet die Fläche messerscharf, und Kleidung wirkt wie auf den
    Körper gemalt. Ecken an gleicher Stelle (Nähte der Texturkoordinaten) zählen als eine; der echte Stoff (CLOTH)
    verschweißt den Streifen über die gleichen Orte mit der Kante. Die Streifenecken bekommen die Normale nach außen
    (weg von der Fläche), damit die Kante im Licht als eigene Fläche erscheint."""
    schl = np.round(pos / 1e-5).astype(np.int64)
    _, gleich = np.unique(schl, axis=0, return_inverse=True)
    gleich = gleich.ravel()
    kanten = {}
    for t, (a, b, c) in enumerate(tri):
        for u, v in ((a, b), (b, c), (c, a)):
            k = (min(gleich[u], gleich[v]), max(gleich[u], gleich[v]))
            kanten.setdefault(k, []).append((u, v, t))
    offen = [e[0] for e in kanten.values() if len(e) == 1]
    if not offen:
        return pos, nor, tex, jw, tri, farben
    P, N, T, J, F, D = [pos], [nor], [tex], list(jw), [farben] if farben is not None else None, []
    n0 = len(pos)
    neu_p, neu_n, neu_t, neu_f = [], [], [], []
    ecke = {}

    def hole(i, aussen, innen):
        k = (int(gleich[i]), innen)
        if k in ecke:
            j = ecke[k]
            neu_n[j - n0] = neu_n[j - n0] + aussen
            return j
        j = n0 + len(neu_p)
        ecke[k] = j
        neu_p.append(pos[i] - nor[i] * dicke if innen else pos[i].copy())
        neu_n.append(aussen.copy())
        neu_t.append(tex[i])
        J.append(jw[i])
        if farben is not None:
            neu_f.append(farben[i])
        return j
    for u, v, t in offen:
        mitte = pos[tri[t]].mean(0)
        kante = pos[v] - pos[u]
        aussen = (pos[u] + pos[v]) * 0.5 - mitte
        n_k = nor[u] + nor[v]
        aussen = aussen - n_k * (aussen @ n_k) / max(n_k @ n_k, 1e-12)
        aussen /= max(np.linalg.norm(aussen), 1e-9)
        a0, b0 = hole(u, aussen, False), hole(v, aussen, False)
        a1, b1 = hole(u, aussen, True), hole(v, aussen, True)
        # Umlauf wie die Fläche (u→v im Dreieck): Streifen zeigt mit seiner Vorderseite nach außen
        D += [(a0, a1, b0), (b0, a1, b1)] if np.cross(kante, n_k) @ aussen >= 0 else [(a0, b0, a1), (b0, b1, a1)]
    nn = np.array(neu_n)
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    pos2 = np.concatenate([pos, np.array(neu_p)])
    nor2 = np.concatenate([nor, nn])
    tex2 = np.concatenate([tex, np.array(neu_t)])
    tri2 = np.concatenate([tri, np.array(D, dtype=tri.dtype)])
    far2 = np.concatenate([farben, np.array(neu_f)]) if farben is not None else None
    return pos2, nor2, tex2, J, tri2, far2


# ---------- Hauptteil ----------

def rohr(pfad, radius, seiten=8):
    """Schlauch um einen Linienzug (Schnur, Nadel): Ecken (pos, nor, tex, tri); die Enden offen (sie stecken im Stoff
    bzw. in der Fibel). Der Querschnitt wird mit dem Pfad mitgeführt (paralleler Transport, ohne Verdrillen)."""
    pfad = np.asarray(pfad, float)
    n = len(pfad)
    tang = np.gradient(pfad, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-12
    hilf = np.array([0.0, 1.0, 0.0]) if abs(tang[0, 1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(tang[0], hilf); u /= np.linalg.norm(u)
    pos, nor, tex = [], [], []
    laenge = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pfad, axis=0), axis=1))])
    for i in range(n):
        if i:
            u = u - tang[i] * (u @ tang[i]); u /= np.linalg.norm(u) + 1e-12
        v = np.cross(tang[i], u)
        for s in range(seiten + 1):
            w = 2 * np.pi * s / seiten
            r = np.cos(w) * u + np.sin(w) * v
            pos.append(pfad[i] + radius * r); nor.append(r); tex.append((s / seiten, laenge[i] / (2 * np.pi * radius)))
    tri = []
    for i in range(n - 1):
        for s in range(seiten):
            a = i * (seiten + 1) + s; b = a + 1; c = a + seiten + 1; d = c + 1
            tri += [(a, c, b), (b, c, d)]
    return np.array(pos), np.array(nor), np.array(tex), np.array(tri)


def ring_koerper(mitte, normale, radius, dicke, seiten=24, quer=8):
    """Ring (Torus) um mitte in der Ebene mit der Normale normale: der Rahmen einer Ringfibel."""
    normale = np.asarray(normale, float) / np.linalg.norm(normale)
    hilf = np.array([0.0, 1.0, 0.0]) if abs(normale[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    a = np.cross(normale, hilf); a /= np.linalg.norm(a)
    b = np.cross(normale, a)
    pfad = [mitte + radius * (np.cos(w) * a + np.sin(w) * b) for w in np.linspace(0, 2 * np.pi, seiten + 1)]
    return rohr(pfad, dicke, quer)


def scheibe(mitte, normale, radius, dicke, seiten=20):
    """Flache runde Scheibe (Tassel) mit gerundetem Rand: Deckel vorn, Rand, Rückseite; mitte ist die Rückseite."""
    normale = np.asarray(normale, float) / np.linalg.norm(normale)
    hilf = np.array([0.0, 1.0, 0.0]) if abs(normale[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    a = np.cross(normale, hilf); a /= np.linalg.norm(a)
    b = np.cross(normale, a)
    # Profil (Abstand von der Achse, Höhe über der Rückseite, Normale in der Profilebene): leicht gewölbt
    profil = [(0.0, dicke * 1.25, (0.0, 1.0)), (radius * 0.55, dicke * 1.15, (0.15, 1.0)),
              (radius * 0.92, dicke, (0.6, 0.8)), (radius, dicke * 0.5, (1.0, 0.0)), (radius * 0.92, 0.0, (0.6, -0.8)),
              (0.0, 0.0, (0.0, -1.0))]
    pos, nor, tex = [], [], []
    for r_, h_, (nr_, nh_) in profil:
        for s in range(seiten + 1):
            w = 2 * np.pi * s / seiten
            rad = np.cos(w) * a + np.sin(w) * b
            pos.append(mitte + r_ * rad + h_ * normale)
            n_ = nr_ * rad + nh_ * normale
            nor.append(n_ / np.linalg.norm(n_)); tex.append((0.5 + 0.5 * np.cos(w) * r_ / radius,
                                                             0.5 + 0.5 * np.sin(w) * r_ / radius))
    tri = []
    for k in range(len(profil) - 1):
        for s in range(seiten):
            p0 = k * (seiten + 1) + s; p1 = p0 + 1; q0 = p0 + seiten + 1; q1 = q0 + 1
            tri += [(p0, p1, q0), (p1, q1, q0)]
    return np.array(pos), np.array(nor), np.array(tex), np.array(tri)


def gewichte_mischen(liste):
    """[(Anteil, (Knochen[4], Gewichte[4])), …] → die vier stärksten Knochen, normiert."""
    d = {}
    for f_, (j_, w_) in liste:
        for jv, wv in zip(j_, w_):
            if wv > 0:
                d[int(jv)] = d.get(int(jv), 0.0) + f_ * float(wv)
    p_ = sorted(d.items(), key=lambda kv: -kv[1])[:4]
    sm = sum(x for _, x in p_) or 1.0
    return ([j for j, _ in p_] + [0] * (4 - len(p_)), [x / sm for _, x in p_] + [0.0] * (4 - len(p_)))


def main():
    mh, sysa, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    opt = dict(a.split("=", 1) for a in sys.argv[4:])
    geschlecht = float(opt.get("geschlecht", 1.0)); alter = float(opt.get("alter", 25))
    muskeln = float(opt.get("muskeln", 0.5)); gewicht = float(opt.get("gewicht", 0.5))
    groesse = float(opt.get("groesse", 0.5))
    w = geschlecht < 0.5
    haut = opt.get("haut", "young_caucasian_female" if w else "young_caucasian_male")
    haare = opt.get("haare", "bob02" if w else "short02")
    augen = opt.get("augen", "brownlight"); brauen = opt.get("brauen", "eyebrow001")
    ziel = REPO / "modelle" / "figuren" / "menschen" / name
    ziel.mkdir(parents=True, exist_ok=True)

    v, vt, flaechen = baue_koerper(mh, geschlecht, alter, muskeln, gewicht, groesse)
    # Skelett und Gewichte von MakeHuman
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    mh_eltern = {b: d["parent"] for b, d in skel["bones"].items() if d["parent"]}
    gelenk = lambda n: v[skel["joints"][n]].mean(0)
    koerper_ids = sorted({e for g, ecken, _ in flaechen if g == "body" for e in ecken})
    boden = v[koerper_ids, 1].min()
    J = {"kopf": lambda b: gelenk(skel["bones"][b]["head"]), "schwanz": lambda b: gelenk(skel["bones"][b]["tail"]),
         "boden": boden}
    gw = json.loads((mh / "rigs" / "default_weights.mhw").read_text())["weights"]

    qnamen, qeltern, qwelt = lies_quaternius()
    qidx = {n: i for i, n in enumerate(qnamen)}
    # Maßstab: das Becken so hoch wie bei Quaternius (die Animationen setzen die Beckenhöhe)
    mh_becken = mh_ort("pelvis", J)
    s = (qwelt["pelvis"][1, 3] - qwelt["root"][1, 3]) / (mh_becken[1] - boden)
    verschiebe = np.array([0.0, -boden, 0.0])
    um = lambda p: (np.asarray(p) + verschiebe) * s
    V = um(v)
    MHP = {q: um(mh_ort(q, J)) for q in qnamen}

    # Gewichte je Körperecke auf die Quaternius-Knochen zusammenlegen
    je_ecke = [dict() for _ in range(len(v))]
    for b, liste in gw.items():
        q = mh_zu_q(b, mh_eltern)
        for i, wt in liste:
            je_ecke[i][q] = je_ecke[i].get(q, 0.0) + wt
    def vier(d):
        p = sorted(zusammenlegen(d).items(), key=lambda kv: -kv[1])[:4]
        sm = sum(x for _, x in p) or 1.0
        j = [qidx[k] for k, _ in p] + [0] * (4 - len(p))
        ww = [x / sm for _, x in p] + [0.0] * (4 - len(p))
        return j, ww
    ecken_jw = [vier(d) if d else ([qidx["pelvis"], 0, 0, 0], [1.0, 0, 0, 0]) for d in je_ecke]

    # Knochen: Drehungen der Ruhelage wie Quaternius (T-Haltung), Lagen vom MakeHuman-Körper; Bindung in der A-Haltung
    kinder = {}
    for n in qnamen:
        if n in qeltern:
            kinder.setdefault(qeltern[n], []).append(n)
    R = {n: qwelt[n][:3, :3] / np.linalg.norm(qwelt[n][:3, :3], axis=0) for n in qnamen}
    QP = {n: qwelt[n][:3, 3] for n in qnamen}
    korrektur = {}
    teil_ = teilknochen()
    for n in qnamen:
        k = hauptkind(n, kinder)
        if n in teil_:
            korrektur[n] = korrektur[teil_[n]]       # Bindung wie der Hauptknochen
        elif n in ("root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"):
            korrektur[n] = np.eye(3)      # Rumpf, Hals, Kopf: in A- und T-Haltung gleich
        elif k is None:
            korrektur[n] = korrektur[qeltern[n]]
        else:
            korrektur[n] = drehung_von_zu(QP[k] - QP[n], MHP[k] - MHP[n])
    for n in qnamen:   # Blätter erst nach den Eltern
        if hauptkind(n, kinder) is None and n not in ("root", "Head") and n not in teil_:
            korrektur[n] = korrektur[qeltern[n]]
    # Ruhelage: jeder Knochen sitzt gegenüber seinem Elternknochen wie in der Bindung (Versatz im Raum des Eltern-
    # knochens gleich; für das Hauptkind die Richtung von Quaternius mit der Länge des Körpers). Sonst verschiebt das
    # Skinning Hals, Schlüsselbeine und Oberschenkel gegen den Rumpf (Rückmeldung 13.12.2026; wie PERSONA im Kern).
    pos_t = {}
    for n in qnamen:
        e = qeltern.get(n)
        if e is None:
            pos_t[n] = QP[n].copy()
        elif n == "pelvis":
            pos_t[n] = pos_t[e] + (QP[n] - QP[e])
        else:
            pos_t[n] = pos_t[e] + korrektur[e].T @ (MHP[n] - MHP[e])

    # Federknochen für den Rock (Kittelrock oder Kleid): eigene Ketten am Becken, die Rockecken hängen an ihnen
    kleidung = opt.get("kleidung", "kittel")
    zusatz = []        # (Name, Eltern, Bindung 4x4)
    rock_ids = sorted({e for g_, ecken, _ in flaechen if g_ == "helper-skirt" for e in ecken})
    if kleidung != "keine" and rock_ids:
        taille_ = MHP["spine_01"][1]
        lang_ = 0.5 if kleidung == "kittel" else 0.1
        # A-Linie: zum Saum hin weiter (echte Kleider und Kittel sind unten weit, sonst tritt das Bein vorn heraus)
        huefte_ = MHP["thigh_l"][1]
        # Der Schoß des Kettenhemds (Haubert bis zum Knie) hängt schwer und eng; als weite A-Linie stand er im Stand
        # 8–12 cm von den Schenkeln ab, und der Waffenrock lag als Brett darüber (Rückmeldung 16.12.2026)
        weite_ = 0.6 if kleidung == "kleid" else (0.15 if opt.get("panzer", "") == "kettenhemd" else 0.4)
        mx_, mz_ = MHP["pelvis"][0], MHP["pelvis"][2]
        for i in rock_ids:
            t_ = min(max((huefte_ - V[i][1]) / max(huefte_ - lang_, 0.1), 0.0), 1.0)
            f_ = 1.0 + weite_ * t_ ** 1.3
            # Falten: der Stoff wirft zum Saum hin Wellen rund um den Körper
            f_ *= 1.0 + 0.05 * t_ * np.sin(np.arctan2(V[i][0] - mx_, V[i][2] - mz_) * (13 if kleidung == "kleid" else 10))
            V[i][0] = mx_ + (V[i][0] - mx_) * f_
            V[i][2] = mz_ + (V[i][2] - mz_) * f_
        orte = rock_ketten(V, rock_ids, MHP["pelvis"], taille_ - 0.035, lang_ + 0.02)
        for c, kette in enumerate(orte):
            for k, ort in enumerate(kette):
                runter = (kette[k + 1] - ort) if k + 1 < len(kette) else (ort - kette[k - 1])
                yb = runter / np.linalg.norm(runter)
                xb = np.cross(yb, [0.0, 1.0, 0.0]); xb = xb / (np.linalg.norm(xb) + 1e-9)
                zb = np.cross(xb, yb)
                b = np.eye(4); b[:3, 0] = xb; b[:3, 1] = yb; b[:3, 2] = zb; b[:3, 3] = ort
                zusatz.append((f"rock_{c}_{k}", "pelvis" if k == 0 else f"rock_{c}_{k - 1}", b))
        # Rockecken: zwischen den beiden nächsten Ketten (Winkel) und den beiden nächsten Gliedern (Höhe)
        ketten_n, glieder_n = len(orte), len(orte[0])
        basis_ = len(qnamen)
        mitte_ = MHP["pelvis"]
        for i in rock_ids:
            q = V[i]
            wi = np.arctan2(q[0] - mitte_[0], q[2] - mitte_[2])
            cf = (wi + np.pi) / (2 * np.pi) * ketten_n - 0.5
            c0 = int(np.floor(cf)) % ketten_n; c1 = (c0 + 1) % ketten_n; fc = cf - np.floor(cf)
            t = (q[1] - (taille_ - 0.035)) / ((lang_ + 0.02) - (taille_ - 0.035)) * (glieder_n - 1)
            t = min(max(t, 0.0), glieder_n - 1.001)
            k0 = int(t); fk = t - k0
            # das Stück zwischen Glied k0 und k0+1 dreht sich mit Glied k0; zum nächsten Glied hin weich überblenden
            gk = {k0: 1.0 - 0.5 * fk, min(k0 + 1, glieder_n - 1): 0.5 * fk}
            d = {}
            # vorn und hinten (dort schwingen die Beine durch) folgt der Stoff stärker den Beinen, seitlich freier
            BEIN_ANTEIL = 0.55 + 0.3 * abs(np.cos(wi))
            # am Bund folgt der Stoff nur dem Becken (sonst reißt er beim Gehen unter dem Gürtel auf), zur Hüfte hin
            # wächst der Anteil der Beine
            tb = min(max((taille_ - 0.035 - q[1]) / max(taille_ - 0.035 - (huefte_ - 0.08), 0.05), 0.0), 1.0)
            BEIN_ANTEIL *= tb * tb * (3.0 - 2.0 * tb)
            for c, wc in ((c0, 1.0 - fc), (c1, fc)):
                for k, wk in gk.items():
                    j = basis_ + c * glieder_n + k
                    d[j] = d.get(j, 0.0) + wc * wk * (1.0 - BEIN_ANTEIL)
            # ein Teil folgt den Beinen (Gewichte aus MakeHuman), sonst liefe das ausschreitende Bein durch den Stoff
            for j, wv in zip(*ecken_jw[i]):
                if wv > 0:
                    d[j] = d.get(j, 0.0) + wv * BEIN_ANTEIL
            p_ = sorted(d.items(), key=lambda kv: -kv[1])[:4]
            sm = sum(x for _, x in p_)
            ecken_jw[i] = ([j for j, _ in p_] + [0] * (4 - len(p_)), [x / sm for _, x in p_] + [0.0] * (4 - len(p_)))
    # Standhaltung (stand=<datei.json> von werkzeuge/stand_ausgabe.gd): Skinning-Matrizen der Knochen, wie die Figur im
    # Spiel und auf Bildern steht. Waffenrock und Umhang werden dann in dieser Haltung gefallen (mit hängenden Armen,
    # dem Spielbein vorn) und zurück in die Bindung gerechnet. In der Bindung gefallen (A-Haltung, Arme schräg, weiter
    # Kettenhemdschoß) behielten sie im Stand die Abstände der Bindung: der Umhang stand 5 cm über dem Rücken, der
    # Waffenrock unten 15 cm vor den Schenkeln (Rückmeldung 16.12.2026, Messung werkzeuge/stand_messen.py).
    stand_k = json.loads(Path(opt["stand"]).read_text())["knochen"] if opt.get("stand") else None

    # Wadenknochen langer Stücke (Kleid, Rock, Kutte, Mantel): je Seite am Becken auf Kniehöhe, im Spiel dreht er sich
    # wie der Unterschenkel in der Welt (figur.gd, RockWade), bleibt aber am Becken. Der hintere Rock unterhalb des Knies
    # hängt daran: Beim Knien liegt das Schienbein des abgesetzten Beins waagrecht nach hinten, und der Rock legt sich
    # darüber, statt senkrecht vom Becken zu fallen (das Bein kam hinten heraus, Kleid, 18.12.2026). Beim Sitzen steht
    # der Unterschenkel wie im Stand, der Rock bleibt hinten; mit den Gewichten der Wade wanderte er mit ihr unter die
    # Knie, und zwischen den Beinen sah man seine Innenseite.
    if any(any(w in Path(x.split("|")[0]).stem.lower() for w in ROCK_WOERTER)
           for x in opt.get("mhkleid", "").split(",") if x):
        for s_ in ("_l", "_r"):
            b_w = np.eye(4)
            b_w[:3, 3] = MHP["calf" + s_]
            zusatz.append(("wade_rock" + s_, "pelvis", b_w))
    umhang_lotrecht = {}   # Kettenknochen des Umhangs → Verschiebung im Stand (wie PersonaBau.umhang_lotrecht)

    def stand_matrizen():
        """Je Knochen (qnamen + zusatz, in dieser Reihenfolge) die 3x4-Matrix Bindung → Stand. Kettenknochen (Rock,
        Waffenrock) haben im Stand keine eigene Bewegung: Sie folgen starr ihrer Wurzel (Becken). Die Ketten des Umhangs
        hängen lotrecht wie in der Bindung (persona_bau.gd, umhang_lotrecht): ohne Drehung, nur um den Weg ihrer Wurzel
        verschoben. Starr gerechnet stand der Umhang im Spiel unten bis 4 cm anders als beim Bau gegen den Wappenrock
        gelegt, und der Rock stach durch (Stand-Messung 16.12.2026)."""
        namen_ = qnamen + [z[0] for z in zusatz]
        eltern_ = {z[0]: z[1] for z in zusatz}
        m_ = np.zeros((len(namen_), 3, 4))
        for j_, n_ in enumerate(namen_):
            if n_ in umhang_lotrecht:
                m_[j_] = np.column_stack([np.eye(3), umhang_lotrecht[n_]])
                continue
            while n_ in eltern_:
                n_ = eltern_[n_]
            m_[j_] = np.array(stand_k[n_], float).reshape(3, 4)
        return m_

    def skin_matrizen(jw_liste):
        """Je Ecke die gewichtete Summe der Matrizen (lineares Skinning) [N, 3, 4]."""
        m_ = stand_matrizen()
        j_ = np.array([jw[0] for jw in jw_liste], int)
        w_ = np.array([jw[1] for jw in jw_liste], float)
        return np.einsum("nk,nkab->nab", w_, m_[j_])

    def posieren(p, jw_liste):
        m_ = skin_matrizen(jw_liste)
        return np.einsum("nab,nb->na", m_[:, :, :3], p) + m_[:, :, 3]

    def entposieren(p, jw_liste):
        m_ = skin_matrizen(jw_liste)
        return np.linalg.solve(m_[:, :, :3], (p - m_[:, :, 3])[:, :, None])[:, :, 0]

    if stand_k is not None and os.environ.get("STAND_PRUEFEN"):
        # Abgleich mit dem Körper aus Godot (Koerper_voll in derselben Datei): gleiche Form und Haltung?
        gd_ = json.loads(Path(opt["stand"]).read_text())["flaechen"]["Koerper_voll"]
        gb_ = np.array(gd_["bind"]).reshape(-1, 3); gs_ = np.array(gd_["stand"]).reshape(-1, 3)
        kp_ = list(koerper_ids)
        d_b, _ = cKDTree(gb_).query(V[kp_])
        d_s, _ = cKDTree(gs_).query(posieren(V[kp_], [ecken_jw[i] for i in kp_]))
        print(f"Stand-Abgleich: Bindung {np.median(d_b) * 1000:.2f}/{np.percentile(d_b, 99) * 1000:.2f} mm, "
              f"Stand {np.median(d_s) * 1000:.2f}/{np.percentile(d_s, 99) * 1000:.2f} mm (Mittel/99 %)")
        sys.exit(0)

    def arme_abspreizen():
        """Mit dickem Rock (Kettenhemdschoß, Kittelrock) hängen die Arme leicht abgespreizt, die Hände liegen außen auf
        dem Stoff. In der Präsentationshaltung lagen sie an den Schenkeln, und der Schoß schnitt durch Hand und
        Unterarm (Wache, Rückmeldung 16.12.2026). Sucht den kleinsten Winkel (um die Vorwärtsachse am Schultergelenk,
        beide Seiten gleich), bei dem Unterarme und Hände außen um den Rock samt Stoffdicke liegen, dreht die
        Standmatrizen der Armknochen damit (den Schulterteilknochen zur Hälfte, wie PulseTeilknochen mit Anteil 0,5)
        und gibt ihn zurück. Im Spiel setzt PulseStand denselben Winkel (Profil arm_ab, persona_bau.gd)."""
        rock_l = list(rock_ids)
        jw_r = [ecken_jw[i] for i in rock_l]
        p_r = posieren(V[rock_l], jw_r)
        fl_r = np.array(dreiecke([e for g_, e, _ in flaechen if g_ == "helper-skirt"]))
        n_r = normalen(V, fl_r)[rock_l]
        n_r = np.einsum("nab,nb->na", skin_matrizen(jw_r)[:, :, :3], n_r)
        n_r /= np.linalg.norm(n_r, axis=1, keepdims=True) + 1e-12
        mitte_r = np.median(p_r[:, [0, 2]], axis=0)
        rad_ = p_r[:, [0, 2]] - mitte_r
        if np.mean(n_r[:, 0] * rad_[:, 0] + n_r[:, 2] * rad_[:, 1]) < 0:
            n_r = -n_r
        y_b = V[rock_l, 1]
        if opt.get("panzer", "") == "kettenhemd":
            # wie der Schoß des Kettenhemds über dem Rock liegt (stueck ... "Kettenhemd_rock"), dazu Geflecht und Spiel
            dicke = 0.011 + 0.022 * np.clip((y_b - (taille_ - 0.14)) / 0.10, 0.0, 1.0) + 0.012
        else:
            dicke = np.full(len(rock_l), 0.006 + 0.010)
        aussen_r = p_r + n_r * dicke[:, None]
        baum_r = cKDTree(aussen_r)
        unter_j = {qidx[n] for n in qnamen if n.startswith(("lowerarm", "hand", "thumb", "index", "middle", "ring",
                                                            "pinky"))}
        hand_ids = [i for i in koerper_ids
                    if sum(w_ for j_, w_ in zip(*ecken_jw[i]) if j_ in unter_j) > 0.5]
        if not hand_ids:
            return 0.0
        p_h = posieren(V[hand_ids], [ecken_jw[i] for i in hand_ids])
        y_lo, y_hi = aussen_r[:, 1].min(), aussen_r[:, 1].max()
        winkel = 0.0
        for seite_ in ("l", "r"):
            m_s = np.array(stand_k["upperarm_" + seite_], float).reshape(3, 4)
            s_ = m_s[:, :3] @ MHP["upperarm_" + seite_] + m_s[:, 3]
            auf_ = np.sign(s_[0] - mitte_r[0])
            ph_ = p_h[(np.sign(p_h[:, 0] - mitte_r[0]) == auf_) & (p_h[:, 1] > y_lo) & (p_h[:, 1] < y_hi)]
            if not len(ph_):
                continue
            for a_ in np.arange(0.0, 0.2001, 0.005):
                c_, sn_ = np.cos(auf_ * a_), np.sin(auf_ * a_)
                rz_ = np.array([[c_, -sn_, 0.0], [sn_, c_, 0.0], [0.0, 0.0, 1.0]])
                q_ = (ph_ - s_) @ rz_.T + s_
                _, j_ = baum_r.query(q_, k=3)
                n_ = n_r[j_].mean(axis=1)
                d_ = np.einsum("ij,ij->i", q_ - aussen_r[j_].mean(axis=1), n_)
                nah_ = np.linalg.norm(q_ - aussen_r[j_].mean(axis=1), axis=1) < 0.05
                if (nah_ & (d_ < 0)).sum() <= 0.01 * len(q_):
                    break
            winkel = max(winkel, float(a_))
        if winkel <= 0.0:
            return 0.0
        for seite_ in ("l", "r"):
            m_s = np.array(stand_k["upperarm_" + seite_], float).reshape(3, 4)
            s_ = m_s[:, :3] @ MHP["upperarm_" + seite_] + m_s[:, 3]
            auf_ = np.sign(s_[0] - mitte_r[0])
            for n_k in list(stand_k):
                if not n_k.endswith("_" + seite_):
                    continue
                if n_k.startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")):
                    a_ = winkel
                elif n_k.startswith("clavicle_schulter"):
                    a_ = 0.5 * winkel
                else:
                    continue
                c_, sn_ = np.cos(auf_ * a_), np.sin(auf_ * a_)
                rz_ = np.array([[c_, -sn_, 0.0], [sn_, c_, 0.0], [0.0, 0.0, 1.0]])
                m_ = np.array(stand_k[n_k], float).reshape(3, 4)
                neu_ = np.zeros((3, 4))
                neu_[:, :3] = rz_ @ m_[:, :3]
                neu_[:, 3] = rz_ @ (m_[:, 3] - s_) + s_
                stand_k[n_k] = neu_.reshape(-1).tolist()
        return winkel

    arm_ab = 0.0
    if stand_k is not None and kleidung != "keine" and rock_ids:
        arm_ab = arme_abspreizen()
        print(f"Arme abgespreizt: {np.degrees(arm_ab):.1f}° (Hände außen am Rock)")

    def blender_wache(mit_umhang, saum_y):
        """Wappenrock (und Umhang) im Stand aus Schnittmustern in Blender fallen lassen (werkzeuge/stoff_schnitt.py).
        Bisher wurden die Bahnen in ihre Lage gerechnet und geglättet: Sie standen wie Abdeckplanen um den Körper
        (Rückmeldung 16.12.2026). Kollision: Rumpf mit Kittel und Kettenhemd 4 cm, Arme 2,5 cm (je Arm ein Körper,
        sonst zeigen ihre Innenseiten zur Mitte und Blender hielte den Stoff auf der falschen Seite), Kopf und Hals
        1 cm, Kettenhemdschoß 2 cm. Gibt {"wvorn", "whinten", "gz", ["umhang", "kante"]} im Stand zurück."""
        import stoff_schnitt as ss
        Vp = posieren(V, ecken_jw)
        hals_y = MHP["neck_01"][1]
        armj = {qidx[n] for n in qnamen if n.startswith(ARMKNOCHEN)}

        def arm_seite(i_):
            j_, w_ = ecken_jw[i_]
            if sum(wv for jv, wv in zip(j_, w_) if jv in armj) <= 0.5:
                return 0
            return 1 if V[i_][0] > MHP["pelvis"][0] else -1
        seite_von = {i: arm_seite(i) for i in koerper_ids}
        koerper_fl = [e for g_, e, _ in flaechen if g_ == "body"]
        gruppen = {"rumpf": [], "arm_l": [], "arm_r": [], "kopf": []}
        for e in koerper_fl:
            s_ = [seite_von[i] for i in e]
            if all(x == 1 for x in s_):
                gruppen["arm_l"].append(e)
            elif all(x == -1 for x in s_):
                gruppen["arm_r"].append(e)
            elif max(V[i][1] for i in e) > hals_y - 0.03:
                # Hals ab seinem Ansatz dünn: mit den 4 cm des Rumpfs war er 10 cm dick und steckte im Halsausschnitt
                # des Wappenrocks; der Stoff wurde vorn bis über das Kinn geschoben
                gruppen["kopf"].append(e)
            elif not any(s_) and min(V[i][1] for i in e) > MHP["thigh_l"][1] - 0.25:
                gruppen["rumpf"].append(e)
        auftrag = {}
        tri_alle = np.array(dreiecke(koerper_fl + [e for g_, e, _ in flaechen if g_ == "helper-skirt"]))
        Np = normalen(Vp, tri_alle)
        zp = float(np.median(Vp[[i for i in koerper_ids if seite_von[i] == 0], 2]))
        dicke = {"rumpf": 0.04, "arm_l": 0.025, "arm_r": 0.025, "kopf": 0.01}
        punkte = {}
        for nr, (name_, fl_) in enumerate(gruppen.items()):
            tri_ = np.array(dreiecke(fl_))
            ids_ = np.unique(tri_)                # nur benutzte Ecken mitschicken
            neu_ = np.full(len(Vp), -1); neu_[ids_] = np.arange(len(ids_))
            p_, n_, _ = kollider(Vp[ids_], Np[ids_], 0.0, zp)
            if name_ in ("rumpf", "kopf"):
                # Rumpf (4 cm) und Hals (1 cm) gehen ineinander über: Mit dem Sprung stand die offene Oberkante der
                # Rumpfhaut am Halsansatz 3 cm vor wie ein Sims, der Kragen des Umhangs wurde darüber nach oben
                # geschoben und stand hinter dem Hals hoch (Rückmeldung 17.12.2026). Über die letzten 6 cm zum Hals hin
                # dünner.
                t_ = np.clip((hals_y - 0.03 - V[ids_, 1]) / 0.06, 0.0, 1.0)
                punkte[name_] = p_ + n_ * (dicke["kopf"] + (dicke["rumpf"] - dicke["kopf"]) * t_)[:, None]
                if name_ == "rumpf":
                    voll_rumpf = p_ + n_ * dicke["rumpf"]   # für die Schulterhöhe (Lage von Wappenrock und Umhang)
            else:
                punkte[name_] = p_ + n_ * dicke[name_]
            # die versetzte Fläche selbst als Körper mit dünner Haut: eine dicke Kollisionshaut (thickness_outer 4 cm)
            # schob den Stoff an Hals und Achsel, wo sich die Häute überlagern, nach oben über das Kinn
            ss.kollider(auftrag, nr, punkte[name_], neu_[tri_], 0.005)
        rock_fl = [e for g_, e, _ in flaechen if g_ == "helper-skirt"]
        rock_p = np.zeros((0, 3))
        if rock_fl:
            tri_ = np.array(dreiecke(rock_fl)); ids_ = np.unique(tri_)
            neu_ = np.full(len(Vp), -1); neu_[ids_] = np.arange(len(ids_))
            p_, n_, _ = kollider(Vp[ids_], Np[ids_], 0.0, zp)
            rock_p = p_ + n_ * 0.02
            ss.kollider(auftrag, len(gruppen), rock_p, neu_[tri_], 0.005)
        arme = np.vstack([punkte["arm_l"], punkte["arm_r"]])
        # Hals und Kopf gehören dazu: um sie liegt der Kragenring des Umhangs (ohne sie lag er im Hals)
        rumpf = np.vstack([punkte["rumpf"], punkte["kopf"], rock_p])
        achse = np.median(rumpf[(rumpf[:, 1] > MHP["spine_01"][1]) & (rumpf[:, 1] < MHP["spine_03"][1])][:, [0, 2]],
                          axis=0)
        # Schulterhöhe mit der vollen Dicke des Rumpfs (Kittel und Kettenhemd liegen dort), nicht mit der zum Hals
        # hin verjüngten Kollisionshaut: sonst sänken Wappenrock und Umhang mit ab
        band = np.abs(voll_rumpf[:, 0] - achse[0])
        schulter_y = float(voll_rumpf[(band > 0.10) & (band < 0.22), 1].max())
        # Gürtel: wie das Stück „Guertel“ (unten) um die Taille, 6,2 cm über dem Körper, mit dem Becken geneigt
        g_ids = [i for i in koerper_ids if seite_von[i] == 0 and abs(V[i][1] - MHP["spine_01"][1]) < 0.025]
        p_, n_, _ = kollider(Vp[g_ids], Np[g_ids], 0.0, zp)
        guertel = p_ + n_ * 0.062
        rumpf_m = ss.Rumpf(rumpf, np.vstack([rumpf, arme]), arme, float(np.median(guertel[:, 1])), schulter_y, achse)
        stoff_w, zerlegen_w, gz_w = ss.wappenrock(rumpf_m, guertel, saum_y=saum_y)
        ss.eintragen(auftrag, 0, stoff_w, ss.WOLLE_WAPPENROCK)
        if mit_umhang:
            stoff_u, zerlegen_u = ss.umhang(rumpf_m, MHP["calf_l"][1] - 0.05, phimax=np.radians(float(os.environ.get("UMHANG_PHI", "145"))), oeffnung=np.radians(120),
                                          senkung=float(os.environ.get("UMHANG_SENKUNG", "0.06")))
            ss.eintragen(auftrag, 1, stoff_u, ss.WOLLE_UMHANG)
        erg = ss.blender_fallen(auftrag, 250)
        vorn, hinten = zerlegen_w(erg["stoff_0_p"])
        aus = {"wvorn": vorn, "whinten": hinten, "gz": gz_w}
        if mit_umhang:
            g_u = zerlegen_u(erg["stoff_1_p"])
            # auf Schultern und Rücken (folgt dem Körper): bis 12 cm unter die Schulter, mindestens der Kragen
            kante = np.array([max(1, int(np.sum(g_u[:, c, 1] > schulter_y - 0.12)) - 1) for c in range(g_u.shape[1])])
            aus["umhang"], aus["kante"] = g_u, kante
        print(f"Blender-Stoff: Wappenrock {vorn.shape[0]}x{vorn.shape[1]} (Gürtelzeile {gz_w})"
              + (f", Umhang {aus['umhang'].shape[0]}x{aus['umhang'].shape[1]}" if mit_umhang else ""))
        return aus

    # Überkleidung als schwingende Stoffbahnen: Schürze (Leinen), Lederschürze (Schmied), Wappenrock (vorn und hinten)
    ueber = opt.get("ueber", "")
    bahnen = []        # (Teilname, Materialschlüssel, Gitter, Gewichte je Ecke)
    stand_gitter = {}  # gefallene Bahnen in der Standhaltung (für den Umhang)
    verdecker = []     # (Seite, unten, oben, halbe Breite oben, unten): dahinter fällt der Rock weg
    stoff_bl = None    # Wache: Wappenrock und Umhang aus Blender (blender_wache)
    if ueber and kleidung != "keine" and rock_ids:
        tights_ids = sorted({e for g_, ecken, _ in flaechen if g_ == "helper-tights" for e in ecken})
        oberflaeche = np.vstack([V[[i for i in tights_ids if V[i][1] > taille_ - 0.05]], V[rock_ids]])
        ober_ids = [i for i in tights_ids if V[i][1] > taille_ - 0.05] + list(rock_ids)
        baum_o = cKDTree(oberflaeche)
        unten_ = lang_ + 0.03
        plaene = {"schuerze": [("Schuerze", "schuerze", 1, taille_ + 0.01, max(unten_ - 0.06, 0.3), 0.34, 0.44)],
                  "lederschuerze": [("Lederschuerze", "lederschuerze", 1, taille_ + 0.33, 0.42, 0.3, 0.44)],
                  # Wappenrock bis zur Wadenmitte (13./14. Jh.), unten nicht breiter als die Hüfte samt Kettenhemd
                  "wappenrock": [("Wappenrock", "wvorn", 1, MHP["neck_01"][1] - 0.06, 0.34, 0.36, 0.4),
                                 ("Wappenrock_hinten", "whinten", -1, MHP["neck_01"][1] - 0.06, 0.34, 0.36, 0.4)]}[ueber]
        # Kollision für die Bahnen, die gefallen werden (Waffenrock, Umhang): Haut ohne Arme 4 cm (Hemd und
        # Kettenhemd liegen darunter), Rock und Kettenhemdschoß 2 cm
        arm_j = {qidx[n] for n in qnamen if n.startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle",
                                                            "ring", "pinky"))}
        def am_arm(i_):
            j_, w_ = ecken_jw[i_]
            return sum(wv for jv, wv in zip(j_, w_) if jv in arm_j) > 0.5
        N_alle = normalen(V, np.array(dreiecke([ecken for _, ecken, _ in flaechen])))
        rumpf_ids = [i for i in koerper_ids if not am_arm(i) and V[i][1] < MHP["neck_01"][1] + 0.02]
        k_haut = kollider(V[rumpf_ids], N_alle[rumpf_ids], 0.04, MHP["pelvis"][2])
        k_rock = kollider(V[rock_ids], N_alle[rock_ids], 0.02, MHP["pelvis"][2])
        stoff_kollision = [k_haut, k_rock]
        if stand_k is not None:
            # im Stand: Körper und Kettenhemdschoß in der Standhaltung; die Arme hängen jetzt neben dem Rumpf und zählen
            # mit (2 cm), damit die Bahnen nicht in Hände und Unterarme fallen
            Vp_ = posieren(V, ecken_jw)
            Np_ = normalen(Vp_, np.array(dreiecke([ecken for _, ecken, _ in flaechen])))
            zp_ = float(np.median(Vp_[rumpf_ids, 2]))
            arm_ids_ = [i for i in koerper_ids if am_arm(i) and V[i][1] < MHP["neck_01"][1]]
            stoff_kollision = [kollider(Vp_[rumpf_ids], Np_[rumpf_ids], 0.04, zp_),
                               kollider(Vp_[rock_ids], Np_[rock_ids], 0.02, zp_),
                               kollider(Vp_[arm_ids_], Np_[arm_ids_], 0.02, zp_)]
            # die Normalen der Arme zeigen vom Arm weg, nicht vom Rumpf: wie gerechnet lassen (nur gleich ausgerichtet
            # wie die des Rumpfs, falls kollider jene umgedreht hat)
            dreh_ = 1.0 if float(stoff_kollision[0][1][0] @ Np_[rumpf_ids[0]]) > 0 else -1.0
            stoff_kollision[2] = (stoff_kollision[2][0], Np_[arm_ids_] * dreh_, stoff_kollision[2][2])
            baum_op = cKDTree(Vp_[ober_ids])
        # Wache: Wappenrock (und Umhang) aus Schnittmustern in Blender (PERSONA_BLENDER=0: alte gerechnete Bahnen)
        if stand_k is not None and ueber == "wappenrock" and os.environ.get("PERSONA_BLENDER", "1") != "0":
            stoff_bl = blender_wache(opt.get("umhang", "0") == "1", plaene[0][4])

        def waffenrock_schnitt(g, gz, seite, k_rumpf, abstand=0.042, loch_x=0.10, loch_z=0.09):
            """Obere Kante des Waffenrocks im Stand wie geschnitten: ein Halsloch (Ellipse um den Hals) und daneben bis
            zur Schulterecke die Schulternaht auf dem First der Schulter, wo vorderes und hinteres Teil gleich liegen.
            Vorher lag die Kante waagrecht auf der Brust; mit den sinkenden Schultern sackte sie an den Ecken ab, und
            dort sah das Kettenhemd in Kerben hervor (Rückmeldung 16.12.2026, Nahbilder). Die Zeilen bis zum Gürtel
            werden je Spalte gleichmäßig zwischen Naht und Gürtel neu verteilt und außen auf den Rumpf gelegt."""
            kp_, kn_, _ = k_rumpf
            flaeche_ = kp_ + kn_ * abstand
            m_h = stand_matrizen()[qnamen.index("neck_01")]
            hals_ = m_h[:, :3] @ MHP["neck_01"] + m_h[:, 3]
            dx_, dz_ = flaeche_[:, 0] - hals_[0], flaeche_[:, 2] - hals_[2]
            ausser_ = ((dx_ / loch_x) ** 2 + (dz_ / loch_z) ** 2 >= 1.0) & (flaeche_[:, 1] < hals_[1] + 0.05)
            S_ = g.shape[1]
            oben_ = g[0].copy()
            for si in range(S_):
                x_ = g[0, si, 0]
                wahl_ = ausser_ & (np.abs(flaeche_[:, 0] - x_) < 0.01)
                if abs(x_ - hals_[0]) < loch_x:       # am Halsloch: nur die eigene Seite (vorn oder hinten)
                    wahl_ &= seite * dz_ > 0
                if wahl_.any():
                    oben_[si] = flaeche_[np.argmax(np.where(wahl_, flaeche_[:, 1], -9.0))]
            # die Wahl je Spalte ist unruhig: die Höhe leicht glätten (Enden bleiben)
            for _ in range(2):
                oben_[1:-1, 1] = 0.25 * oben_[:-2, 1] + 0.5 * oben_[1:-1, 1] + 0.25 * oben_[2:, 1]
            baum_ = cKDTree(flaeche_)

            def aussen_legen(p_):
                for _ in range(3):
                    _, j_ = baum_.query(p_, k=3)
                    q_, n_ = flaeche_[j_].mean(axis=1), kn_[j_].mean(axis=1)
                    n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-12
                    d_ = np.einsum("ij,ij->i", p_ - q_, n_)
                    p_ = p_ - np.minimum(d_, 0.0)[:, None] * n_
                return p_

            oben_ = aussen_legen(oben_)
            for si in range(S_):
                kette_ = [oben_[si]] + [g[r, si] for r in range(gz + 1) if g[r, si, 1] < oben_[si, 1] - 0.01]
                for _ in range(2):                    # verteilen, außen anlegen, noch einmal verteilen
                    P_ = np.array(kette_)
                    s_ = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))])
                    t_ = np.linspace(0.0, s_[-1], gz + 1)
                    neu_ = np.column_stack([np.interp(t_, s_, P_[:, d]) for d in range(3)])
                    neu_[1:-1] = aussen_legen(neu_[1:-1])
                    kette_ = list(neu_)
                g[:gz + 1, si] = neu_
            return g

        def guertel_reihe(g, gz, seite, k_rumpf, abstand=0.045):
            """Gürtelreihe des Waffenrocks (im Stand, vor dem Schnitt) mit ihrer Stoffbreite um die vordere bzw. hintere
            Hälfte der Taille legen, abstand über der Haut (wie drapiere sie anlegt). Vorher zog drapiere sie erst beim
            Fallen auf die nächsten Hautpunkte: Sie staute sich seitlich ungleich, und die Reihen darüber standen als
            Ballon bis 10 cm neben der Taille (Frau, 16.12.2026)."""
            kp_, kn_, _ = k_rumpf
            y_g = float(g[gz, :, 1].mean())
            m_ = np.abs(kp_[:, 1] - y_g) < 0.012
            q_ = kp_[m_] + kn_[m_] / (np.linalg.norm(kn_[m_], axis=1, keepdims=True) + 1e-12) * abstand
            th_ = np.arctan2(q_[:, 0], seite * (q_[:, 2] - zp_))
            r_ = np.hypot(q_[:, 0], q_[:, 2] - zp_)
            fach = np.linspace(-np.pi, np.pi, 73)
            r_f = np.zeros(72)
            for b_ in range(72):
                w_ = (th_ >= fach[b_]) & (th_ < fach[b_ + 1])
                r_f[b_] = r_[w_].max() if w_.any() else 0.0
            leer = r_f == 0
            if leer.all():
                return g
            mitten_ = 0.5 * (fach[:-1] + fach[1:])
            r_f[leer] = np.interp(mitten_[leer], mitten_[~leer], r_f[~leer], period=2 * np.pi)
            for _ in range(3):
                r_f = 0.25 * np.roll(r_f, 1) + 0.5 * r_f + 0.25 * np.roll(r_f, -1)
            th_f = np.linspace(-np.pi, np.pi, 721)
            r_k = np.interp(th_f, mitten_, r_f, period=2 * np.pi)
            kontur = np.column_stack([r_k * np.sin(th_f), np.full(721, y_g), zp_ + seite * r_k * np.cos(th_f)])
            s_k = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(kontur, axis=0), axis=1))])
            s_k -= np.interp(0.0, th_f, s_k)
            L_g = np.linalg.norm(np.diff(g[gz], axis=0), axis=1).sum()
            L_g = min(L_g, 0.48 * s_k[-1] - 0.48 * s_k[0])        # höchstens fast die halbe Taille
            t_ = np.linspace(-L_g / 2, L_g / 2, g.shape[1])
            neu_ = np.column_stack([np.interp(t_, s_k, kontur[:, d]) for d in range(3)])
            if neu_[0, 0] > neu_[-1, 0]:
                neu_ = neu_[::-1]
            if (g[gz, 0, 0] > g[gz, -1, 0]) != (neu_[0, 0] > neu_[-1, 0]):
                neu_ = neu_[::-1]
            g[gz] = neu_
            return g

        def waffenrock_raffen(g, gz, seite, k_rumpf, abstand=0.042, welle=0.07):
            """Von der Brust zum Gürtel (im Stand, nach dem Schnitt): Stoff überbrückt die Taille wie ein Zelt, er
            liegt nicht in ihr. Der Schnitt legte die Reihen dort tief um die Seiten der Taille; beim Fallen spannten
            sich die Seitenkanten gerade zwischen Schulter und Gürtel, die zu langen Reihen wichen seitlich als glatter
            Ballon bis 10 cm neben die Taille aus (Frau, Rückmeldung 16.12.2026). Jetzt liegt jede Reihe zwischen
            Brust (vorn) bzw. Schulterblättern (hinten) und Gürtel auf der Überblendung beider Reihen, außen um die
            Haut gehalten. Die Bahn ist gerade geschnitten (so weit wie über der Brust): Was sie weiter ist als dieses
            Zelt, geht in senkrechte Falten nach außen, die zum Gürtel hin tiefer werden (der Gürtel rafft sie).
            drapiere(je_spalte) nimmt die Längen aus dieser Lage und behält die Falten."""
            S_ = g.shape[1]
            mitte_ = S_ // 2
            r0 = 1 + int(np.argmax(seite * g[1:gz, mitte_, 2]))
            L_ = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(axis=1)
            achse_ = np.array([0.0, zp_])
            kp_, kn_, _ = k_rumpf
            kn_ = kn_ / (np.linalg.norm(kn_, axis=1, keepdims=True) + 1e-12)
            baum_k = cKDTree(kp_)

            def aussen_halten(q_):
                for _ in range(3):
                    _, j_ = baum_k.query(q_, k=3)
                    p_, n_ = kp_[j_].mean(axis=1), kn_[j_].mean(axis=1)
                    n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-12
                    d_ = np.einsum("ij,ij->i", q_ - p_, n_)
                    q_ = q_ + n_ * np.maximum(abstand - d_, 0.0)[:, None]
                return q_

            L_bahn = L_[r0]
            for zi in range(r0 + 1, gz):
                t_ = (zi - r0) / (gz - r0)
                zelt = aussen_halten(g[r0] * (1.0 - t_) + g[gz] * t_)
                zelt[:, 1] = g[zi, :, 1]
                s_ = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(zelt, axis=0), axis=1))])
                F_ = s_[-1]
                t_s = np.linspace(0.0, F_, S_)
                flach = np.column_stack([np.interp(t_s, s_, zelt[:, d]) for d in range(3)])
                ziel_ = max(L_bahn, F_)
                if ziel_ <= F_ + 0.003:
                    g[zi] = flach
                    continue
                tang = np.gradient(flach, axis=0)
                n_ = np.cross(tang, [0.0, 1.0, 0.0]); n_[:, 1] = 0.0
                n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-12
                r_ = flach[:, [0, 2]] - achse_
                n_ *= np.where(n_[:, 0] * r_[:, 0] + n_[:, 2] * r_[:, 1] < 0, -1.0, 1.0)[:, None]
                anz_ = max(1, int(round(F_ / welle)))
                form_ = 0.5 - 0.5 * np.cos(2 * np.pi * anz_ * t_s / F_)
                lo_, hi_ = 0.0, 0.1                   # Faltentiefe so, dass die Reihe ihre Stofflänge hat
                for _ in range(40):
                    a_ = 0.5 * (lo_ + hi_)
                    q_ = flach + n_ * (a_ * form_)[:, None]
                    if np.linalg.norm(np.diff(q_, axis=0), axis=1).sum() < ziel_:
                        lo_ = a_
                    else:
                        hi_ = a_
                g[zi] = flach + n_ * (lo_ * form_)[:, None]
            return g

        for teilname, praefix, seite, y_o, y_u, b_o, b_u in plaene:
            spalten, zeilen, ketten, glieder = 9, 14, 4, 4
            ROCK_ANTEIL = 0.8
            faellt = praefix.startswith("w")
            if faellt:
                # Waffenrock: feiner, im Schnitt weiter als der Körper (oben über die Schultern, unten weit), am Gürtel
                # gerafft; er wird gefallen, statt als Platte zu stehen (Rückmeldung 16.12.2026 „sieht schrecklich aus“)
                # 29 Spalten (1,5 cm): fein genug für die Raffung über dem Gürtel
                spalten, zeilen = 29 if stand_k is not None else 15, 26
                b_o, b_u = b_o * 1.0, b_u * 1.4
            if faellt and stoff_bl is not None:
                g, gz = stoff_bl[praefix], stoff_bl["gz"]
                zeilen, spalten = g.shape[:2]
            else:
                g, gz = bahn_flaeche(oberflaeche, MHP["pelvis"][2], seite, y_o, y_u, b_o, b_u, taille_, spalten,
                                     zeilen, 0.045 if praefix == "lederschuerze" else 0.04, 0.012)
            if faellt and stoff_bl is not None:
                pass                          # schon im Stand gefallen
            elif faellt:
                for zi in range(gz + 1, zeilen):     # Anstoß für die Falten
                    g[zi, :, 2] += seite * 0.02 * np.sin(g[zi, :, 0] / 0.08 * 2 * np.pi)
                fest_ = np.zeros((zeilen, spalten), bool); fest_[0] = True
                guertel_ = np.zeros((zeilen, spalten), bool); guertel_[gz] = True
                if stand_k is not None:
                    # in die Standhaltung (mit dem Körper darunter), dort fallen lassen
                    jw_ = [ecken_jw[ober_ids[baum_o.query(q_)[1]]] for q_ in g.reshape(-1, 3)]
                    g = posieren(g.reshape(-1, 3), jw_).reshape(g.shape)
                    # Schnitt: Halsloch und Schulternaht (die feste obere Kante liegt auf dem Kettenhemd)
                    g = guertel_reihe(g, gz, seite, stoff_kollision[0])
                    g = waffenrock_schnitt(g, gz, seite, stoff_kollision[0])
                    g = waffenrock_raffen(g, gz, seite, stoff_kollision[0])
                    reihe_l_ = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(axis=1)
                    breiten_ = np.linspace(b_o, b_u, zeilen)
                    # über dem Gürtel so weit, wie er liegt (die Taille ist enger als Brust und Saum: mit der Weite des
                    # Saums bauschte er bei der Frau über dem Gürtel), darunter weit für die Falten
                    breiten_[:gz + 1] = reihe_l_[:gz + 1]
                    # 30 Iterationen: mit 10 gaben die Federn unter der harten Kollision nach, die Reihe über der Brust
                    # dehnte sich um 12 % und stand seitlich ab
                    g = drapiere(g, breiten_, fest_, stoff_kollision, anliegen=guertel_, anliegen_off=0.045,
                                 je_spalte=True, bogen_bis=gz, bogen_faktor=0.96, iterationen=30)
                else:
                    g = drapiere(g, np.linspace(b_o, b_u, zeilen), fest_, stoff_kollision, bogen_bis=gz,
                                 bogen_faktor=0.96, anliegen=guertel_, anliegen_off=0.045)
            gs_ = g.copy()                    # Lage, in der die Gewichte gesucht werden (im Stand: die Standhaltung)
            baum_g = baum_op if stand_k is not None and faellt else baum_o
            # Ketten: an 4 Spalten, Glieder von der Gürtelzeile bis zum Saum (Lage erst nach dem Zurückrechnen)
            reihen = [gz + int(round((zeilen - 1 - gz) * k / (glieder - 1))) for k in range(glieder)]
            spalten_k = [int(round((spalten - 1) * c / (ketten - 1))) for c in range(ketten)]
            erster = len(qnamen) + len(zusatz)
            for c, sk in enumerate(spalten_k):
                for k, zr in enumerate(reihen):
                    zusatz.append((f"{praefix}_{c}_{k}", "pelvis" if k == 0 else f"{praefix}_{c}_{k - 1}", None))
            gewichte = []
            for zi in range(zeilen):
                for si in range(spalten):
                    _, naechste = baum_g.query(gs_[zi, si])
                    unter = ecken_jw[ober_ids[naechste]]
                    if stand_k is not None and faellt:
                        unter = ohne_armknochen(unter, qnamen + [z[0] for z in zusatz], qnamen.index("spine_03"))
                    if zi <= gz:              # oberhalb des Gürtels: liegt an, folgt dem Körper
                        gewichte.append(unter)
                        continue
                    cf = si / (spalten - 1) * (ketten - 1)
                    c0 = min(int(cf), ketten - 2); fc = cf - c0
                    tf = (zi - gz) / (zeilen - 1 - gz) * (glieder - 1)
                    k0 = min(int(tf), glieder - 1); fk = tf - k0
                    gk = {k0: 1.0 - 0.5 * fk, min(k0 + 1, glieder - 1): 0.5 * fk}
                    d = {}
                    # Wappenrock: die Seitenkanten folgen ganz dem Rock darunter (wie eine Seitennaht bis zur Hüfte),
                    # nur die Mitte schwingt frei; sonst stehen vorn und hinten zwei lose Bahnen seitlich ab
                    rand_ = abs(si - (spalten - 1) / 2) / ((spalten - 1) / 2)
                    ra_ = ROCK_ANTEIL + (1.0 - ROCK_ANTEIL) * rand_ ** 2 if praefix.startswith("w") else ROCK_ANTEIL
                    for c, wc in ((c0, 1.0 - fc), (c0 + 1, fc)):
                        for k, wk in gk.items():
                            j = erster + c * glieder + k
                            if 1.0 - ra_ > 1e-6:
                                d[j] = d.get(j, 0.0) + wc * wk * (1.0 - ra_)
                    for j, wv in zip(*unter):    # der größte Teil folgt dem Rock darunter (und damit den Beinen)
                        if wv > 0:
                            d[j] = d.get(j, 0.0) + wv * ra_
                    p_ = sorted(d.items(), key=lambda kv: -kv[1])[:4]
                    sm = sum(x for _, x in p_)
                    gewichte.append(([j for j, _ in p_] + [0] * (4 - len(p_)), [x / sm for _, x in p_] + [0.0] * (4 - len(p_))))
            if stand_k is not None and faellt:
                stand_gitter[praefix] = g.copy()
                # zurück in die Bindung: mit genau den Gewichten, mit denen die Figur sie wieder in den Stand bringt
                g = entposieren(g.reshape(-1, 3), gewichte).reshape(g.shape)
            for c, sk in enumerate(spalten_k):
                for k, zr in enumerate(reihen):
                    ort = g[zr, sk]
                    runter = (g[reihen[k + 1], sk] - ort) if k + 1 < glieder else (ort - g[reihen[k - 1], sk])
                    yb = runter / np.linalg.norm(runter)
                    xb = np.cross(yb, [0.0, 0.0, 1.0]); xb /= (np.linalg.norm(xb) + 1e-9)
                    zb = np.cross(xb, yb)
                    b = np.eye(4); b[:3, 0] = xb; b[:3, 1] = yb; b[:3, 2] = zb; b[:3, 3] = ort
                    i_ = erster - len(qnamen) + c * glieder + k
                    zusatz[i_] = (zusatz[i_][0], zusatz[i_][1], b)
            bahnen.append((teilname, praefix, g, gewichte))
            verdecker.append((seite, y_u + 0.03, taille_, b_o / 2 - 0.03,
                              (b_u / 1.4 if faellt else b_u) / 2 - 0.03))
    # Umhang (umhang=1): Wollbahn über dem Rücken, von Schulter zu Schulter, unten weiter, bis zur Wadenmitte. Oben
    # liegt sie auf Schultern und Rücken (folgt dem Körper), darunter hängt sie lotrecht und schwingt an eigenen Ketten
    # (umhang_<Kette>_<Glied>, Wurzel spine_03); nah rechnet ihn das Engine-Modul CLOTH als echten Stoff (figur.gd).
    if opt.get("umhang", "0") == "1":
        tights_u = sorted({e for g_, ecken, _ in flaechen if g_ == "helper-tights" for e in ecken})
        quellen_u = list(koerper_ids) + tights_u + list(rock_ids)
        teile_u = [V[quellen_u]] + [g_.reshape(-1, 3) for _, pf_, g_, _ in bahnen if pf_ == "whinten"]
        oberflaeche_u = np.vstack(teile_u)
        # oben nur bis an die Schulterecke: weiter über die Oberarme gelegt, klappte die Bahn mit den sinkenden Armen
        # zu Falten und Flügeln auf (Rückmeldung 16.12.2026)
        schulter_b = abs(MHP["upperarm_l"][0] - MHP["upperarm_r"][0]) + 0.10
        y_o = MHP["neck_01"][1] - 0.03
        y_u = (MHP["calf_l"][1] + MHP["foot_l"][1]) / 2 - 0.02     # etwas länger als der Waffenrock
        haengt = MHP["spine_03"][1] - 0.08
        spalten, zeilen, ketten, glieder = 29, 28, 5, 4
        UMHANG_KOERPER = 0.25     # Anteil, mit dem der hängende Teil dem Körper (Beine) folgt; der Rest an den Ketten
        g, gz = bahn_flaeche(oberflaeche_u, MHP["pelvis"][2], -1, y_o, y_u, schulter_b, schulter_b * 1.4, haengt,
                             spalten, zeilen, 0.04, 0.0)    # 4 cm: Hemd, Kettenhemd, Waffenrock darunter
        # Der hängende Teil fällt wie ein Vorhang: jede senkrechte Spalte liegt in einem festen Winkel um die
        # Körperachse; ihr Abstand geht vom Ansatz am Rücken auf höchstens die Rumpfweite über, und sie legt sich über
        # alles, was weiter oben oder auf ihrer Höhe vorsteht (Gesäß, Kettenhemd, Waffenrock). Unten reicht
        # der Bogen bis 75° um die Mitte, die Kanten bleiben hinter den hängenden Armen. Breite steckt in weichen,
        # nach unten tieferen Falten, die nur nach außen gehen (kein Einschnitt in den Körper). Vorher: Trapezbahn wie
        # ein Brett, danach ein fester Kreisbogen, der unten weit abstand und Zacken in der Silhouette hatte
        # (Rückmeldung 16.12.2026 „Umhang sieht komisch aus“).
        zc_u = float(MHP["pelvis"][2])
        # ohne Arme und Hände: In der Bindung (A-Haltung) hängen sie schräg neben dem Rumpf in der Höhe des Umhangs
        # und drückten seine Seiten weit nach außen
        arm_j = {qidx[n] for n in qnamen if any(n.startswith(a) for a in ("upperarm", "lowerarm", "hand", "thumb",
                                                                          "index", "middle", "ring", "pinky"))}
        def am_arm(i_):
            j_, w_ = ecken_jw[i_]
            return sum(wv for jv, wv in zip(j_, w_) if jv in arm_j) > 0.5
        ohne_arm = np.ones(len(oberflaeche_u), bool)
        ohne_arm[:len(quellen_u)] = [not am_arm(i_) for i_ in quellen_u]
        drape_u = oberflaeche_u[ohne_arm]
        th_p = np.arctan2(drape_u[:, 0], -(drape_u[:, 2] - zc_u))
        r_p = np.hypot(drape_u[:, 0], drape_u[:, 2] - zc_u)
        th_0 = np.arctan2(g[gz, :, 0], -(g[gz, :, 2] - zc_u))
        r_start = np.hypot(g[gz, :, 0], g[gz, :, 2] - zc_u)
        # Weiter als der Rumpf (ohne Arme) plus Spielraum fällt er nicht: In der Bindung stehen die Schultern mit den
        # waagrechten Armen hoch und breit; mit hängenden Armen stand der Umhang unten dann stufig breiter als oben.
        # Grenze aus dem Körper allein: Der Saum des Kettenhemds steht in der Bindung weit ab (er hängt erst im Stand an
        # seinen Ketten) und drückte den Umhang unten seitlich auf über 60 cm Breite
        k_ = V[list(koerper_ids)]
        k_ = k_[ohne_arm[:len(koerper_ids)] & (k_[:, 1] < haengt) & (k_[:, 1] > y_u)]
        r_grenze = (float(np.percentile(np.hypot(k_[:, 0], k_[:, 2] - zc_u), 99)) + 0.05 if len(k_)
                    else float(r_start.max()))
        # aber außen um den (schon gefallenen) Waffenrock hinten
        for _, pf_, g_, _ in bahnen:
            if pf_ == "whinten":
                gw_ = g_.reshape(-1, 3)
                gw_ = gw_[gw_[:, 1] < haengt]
                if len(gw_):
                    r_grenze = max(r_grenze, float(np.percentile(np.hypot(gw_[:, 0], gw_[:, 2] - zc_u), 99)) + 0.03)
        r_ende = np.minimum(r_start, r_grenze)
        r_koerper = np.zeros(spalten)
        th_ziel = np.linspace(-1.0, 1.0, spalten) * np.radians(75.0)
        zufall_u = np.random.default_rng(17)
        phase_u = zufall_u.uniform(0, 2 * np.pi, 3)
        for zi in range(gz + 1, zeilen):
            t_ = (zi - gz) / (zeilen - 1 - gz)
            u_ = min(1.0, t_ * 2.5)
            u_ = u_ * u_ * (3.0 - 2.0 * u_)
            th = th_0 * (1.0 - u_) + th_ziel * u_
            y_r = float(g[zi, :, 1].mean())
            band = np.abs(drape_u[:, 1] - y_r) < 0.04
            r_k = np.zeros(spalten)
            for si in range(spalten):
                m_ = band & (np.abs(np.angle(np.exp(1j * (th_p - th[si])))) < 0.10)
                if m_.any():
                    r_k[si] = r_p[m_].max() + 0.035
            r_koerper = np.maximum(r_koerper, r_k)
            r_neu = np.minimum(np.maximum(r_start * (1.0 - u_) + r_ende * u_, r_koerper),
                               np.maximum(r_start * (1.0 - u_) + r_grenze * u_, r_ende))
            for _ in range(2):                    # glätten, damit die Kante nicht den Körperzacken folgt
                r_neu[1:-1] = np.maximum(r_neu[1:-1], 0.25 * r_neu[:-2] + 0.5 * r_neu[1:-1] + 0.25 * r_neu[2:])
            s_ = th * float(r_neu.mean())         # Bogenlänge um die Mitte
            rand_ab = np.clip((th_ziel[-1] * float(r_neu.mean()) - np.abs(s_)) / 0.10, 0.2, 1.0)
            welle = 0.5 + 0.5 * (0.75 * np.sin(s_ / 0.15 * 2 * np.pi + phase_u[0])
                                 + 0.25 * np.sin(s_ / 0.07 * 2 * np.pi + phase_u[1]))
            r_f = r_neu + (0.004 + 0.030 * t_) * welle * rand_ab
            g[zi, :, 0] = r_f * np.sin(th)
            g[zi, :, 2] = zc_u - r_f * np.cos(th)
        # Dann gefallen (drapiere): oben an den Schultern angeheftet, sonst Schwerkraft und Kollision mit Rumpf,
        # Waffenrock, Kettenhemdschoß und den Armen, wie sie im Stand hängen (Säulen neben dem Rumpf; in der Bindung
        # stehen sie schräg ab). Der Schnitt wird nach unten weiter als der Platz um den Körper: die Weite wirft Falten.
        N_u = normalen(V, np.array(dreiecke([ecken for _, ecken, _ in flaechen])))
        rumpf_k = [i for i in koerper_ids if not am_arm(i) and V[i][1] < MHP["neck_01"][1] + 0.02]
        ohne_arm_q = [q_ for q_, o_ in zip(quellen_u, ohne_arm[:len(quellen_u)]) if o_]
        laenge0 = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(axis=1)     # Schnitt aus der Lage in der Bindung
        if stand_k is not None:
            # im Stand fallen lassen (wie den Waffenrock): Körper mit hängenden Armen, der gefallene Waffenrock, der
            # Kettenhemdschoß; die Bahn kommt mit dem Rumpf darunter in die Standhaltung
            Vp_ = posieren(V, ecken_jw)
            Np_ = normalen(Vp_, np.array(dreiecke([ecken for _, ecken, _ in flaechen])))
            zc_p = float(np.median(Vp_[rumpf_k, 2]))
            baum_rb = cKDTree(V[ohne_arm_q])
            g = posieren(g.reshape(-1, 3), [ecken_jw[ohne_arm_q[baum_rb.query(q_)[1]]] for q_ in g.reshape(-1, 3)]
                         ).reshape(g.shape)
            teile_k = [kollider(Vp_[rumpf_k], Np_[rumpf_k], 0.04, zc_p)]
            dreh_ = 1.0 if float(teile_k[0][1][0] @ Np_[rumpf_k[0]]) > 0 else -1.0
            arm_k = [i for i in koerper_ids if am_arm(i) and V[i][1] < MHP["neck_01"][1]]
            teile_k.append((Vp_[arm_k], Np_[arm_k] * dreh_, np.full(len(arm_k), 0.025)))
            if rock_ids:
                teile_k.append(kollider(Vp_[rock_ids], Np_[rock_ids], 0.03, zc_p))
            zc_u = zc_p
            if stoff_bl is not None and "umhang" in stoff_bl:
                # aus dem Schnittmuster in Blender gefallen (blender_wache): Kragen am Hals, über die Schultern
                g, kante_u = stoff_bl["umhang"].copy(), stoff_bl["kante"]
                zeilen, spalten = g.shape[:2]
                gz = int(np.median(kante_u))
                laenge0 = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(axis=1)
            else:
                # neue Anfangslage: Kragen um den Hals, über die Schultern, von der Schulterkante lotrecht
                j_hals = qidx["neck_01"]
                hals_p = posieren(np.array([MHP["neck_01"]]), [([j_hals, 0, 0, 0], [1.0, 0, 0, 0])])[0]
                k_ids = [i for i in koerper_ids if Vp_[i][1] < hals_p[1] + 0.03]
                # was darunter liegt, mit seinem Abstand: Körper mit Armen 3,5 cm (Kittel, Kettenhemd), Waffenrock dicht
                # abgetastet 1,5 cm, Gürtel (6,2 cm über dem Körper, wo der Waffenrock gerafft ist) 8 cm, Kettenhemdschoß 3 cm
                lagen_u = [(Vp_[k_ids], 0.035)]
                for pf_ in ("wvorn", "whinten"):
                    if pf_ in stand_gitter:
                        gg_ = stand_gitter[pf_]
                        fein_ = (gg_[:-1, :-1] + gg_[1:, :-1] + gg_[:-1, 1:] + gg_[1:, 1:]) / 4.0
                        lagen_u += [(gg_.reshape(-1, 3), 0.022), (fein_.reshape(-1, 3), 0.022)]
                # am Oberkörper mehr: Kittel und Kettenhemd stehen dort bis 3,9 cm (90 %, stand_messen.py)
                lagen_u[0] = (Vp_[k_ids], np.where(Vp_[k_ids, 1] > hals_p[1] - 0.25, 0.045, 0.035))
                if ueber == "wappenrock":
                    guertel_ids = [i for i in koerper_ids if abs(V[i][1] - MHP["spine_01"][1]) < 0.03 and not am_arm(i)]
                    lagen_u.append((Vp_[guertel_ids], 0.08))
                if rock_ids:
                    lagen_u.append((Vp_[rock_ids], 0.03))
                p_u = np.vstack([a_ for a_, _ in lagen_u])
                ab_u = np.concatenate([np.broadcast_to(np.asarray(o_, float), (len(a_),)) for a_, o_ in lagen_u])
                spalten = 49
                huelle_u = huelle_radial(p_u, ab_u, hals_p[[0, 2]], y_u - 0.1, hals_p[1] + 0.1, haengend=True, quer=True)
                g, kante_u = umhang_im_stand(p_u, p_u, hals_p, spalten, zeilen, y_u, np.radians(112), ab_u, ab_u + 0.01,
                                             huelle=huelle_u)
                gz = int(np.median(kante_u))
                laenge0 = np.linalg.norm(np.diff(g, axis=1), axis=2).sum(axis=1)
        else:
            teile_k = [kollider(V[rumpf_k], N_u[rumpf_k], 0.04, zc_u)]
        # der Rock (Kettenhemdschoß) zählt nicht: In der Bindung steht er als A-Linie weit ab, im Stand hängt er an
        # seinen Ketten; der Umhang stand sonst unten schräg weit hinter den Beinen (bei der Frau mit breiter Hüfte)
        for _, pf_, g_, _ in bahnen:
            # im Stand nur die hintere Bahn: Die vordere zog die vorderen Kanten des Umhangs an den Schultern durch den
            # Körper nach vorn, und er fiel zur Seite zusammen
            if pf_ == "whinten" or pf_ == "wvorn" and stand_k is None:
                g_ = stand_gitter.get(pf_, g_) if stand_k is not None else g_
                zz_, ss_ = g_.shape[:2]
                tri_ = np.array([(zi_ * ss_ + si_, zi_ * ss_ + si_ + 1, (zi_ + 1) * ss_ + si_) for zi_ in range(zz_ - 1)
                                 for si_ in range(ss_ - 1)] + [(zi_ * ss_ + si_ + 1, (zi_ + 1) * ss_ + si_ + 1,
                                 (zi_ + 1) * ss_ + si_) for zi_ in range(zz_ - 1) for si_ in range(ss_ - 1)])
                pg_ = g_.reshape(-1, 3)
                ng_ = normalen(pg_, tri_)
                # dicht auf den Dreiecken (nur an den Ecken lagen die Falten des Umhangs zwischen ihnen im Waffenrock)
                bary = np.array([(a_, b_, 1 - a_ - b_) for a_ in np.linspace(0, 1, 5) for b_ in np.linspace(0, 1, 5)
                                 if a_ + b_ <= 1.0 + 1e-9])
                pd_ = np.einsum("kj,tjc->tkc", bary, pg_[tri_]).reshape(-1, 3)
                nd_ = np.einsum("kj,tjc->tkc", bary, ng_[tri_]).reshape(-1, 3)
                nd_ /= np.linalg.norm(nd_, axis=1, keepdims=True) + 1e-9
                teile_k.append(kollider(pd_, nd_, 0.02, zc_u))
        winkel_a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        for arm_ in (("upperarm_l", "upperarm_r") if stand_k is None else ()):
            a0 = MHP[arm_]
            hoehen = np.linspace(a0[1] - 0.05, a0[1] - 0.62, 20)
            ring = np.stack([np.cos(winkel_a), np.zeros_like(winkel_a), np.sin(winkel_a)], axis=1)
            pa = np.concatenate([np.array([a0[0], h_, a0[2]]) + 0.06 * ring for h_ in hoehen])
            na = np.tile(ring, (len(hoehen), 1))
            teile_k.append((pa, na, np.full(len(pa), 0.025)))
        t_z = np.clip((np.arange(zeilen) - gz) / max(zeilen - 1 - gz, 1), 0.0, 1.0)
        fest_u = np.zeros((zeilen, spalten), bool); fest_u[:2] = True
        if stand_k is not None:
            # über den Schultern liegt er schon auf (Oberkante); er fällt von der Schulterkante an. Frei rutschte er
            # ohne Reibung seitlich von den Schultern.
            fest_u = np.arange(zeilen)[:, None] <= kante_u[None, :]
            if os.environ.get("UMHANG_KOLL") is not None:     # Fehlersuche: nur diese Schichten
                teile_k = [teile_k[int(i_)] for i_ in os.environ["UMHANG_KOLL"].split(",") if i_]
            if not os.environ.get("UMHANG_ROH") and stoff_bl is None:
                g = drapiere(g, laenge0 * (1.0 + 0.3 * t_z ** 1.3), fest_u, [], biegung=0.5, je_spalte=True,
                             schritte=240, aussen=huelle_u)
                # Glätten unter der Schulterauflage: Die Schulterkante liegt je Spalte in einer anderen Reihe; wo eine
                # Spalte noch fest auf der Schulter lag und die nächste schon fiel, scherten die Vierecke zu Lappen
                # (Wache 16.12.2026). Nachbarn mitteln, danach wieder auf die Hülle hinaus.
                kante_min = np.array([kante_u[max(c - 2, 0):c + 3].min() for c in range(spalten)])
                frei_g = (np.arange(zeilen)[:, None] >= kante_min[None, :]).ravel()
                for _ in range(6):
                    m_ = g.copy()
                    m_[1:-1] = 0.5 * g[1:-1] + 0.125 * (g[:-2] + g[2:]) + 0.125 * (
                        np.concatenate([g[1:-1, :1], g[1:-1, :-1]], 1) + np.concatenate([g[1:-1, 1:], g[1:-1, -1:]], 1))
                    m_[-1] = 0.5 * g[-1] + 0.25 * (np.concatenate([g[-1, :1], g[-1, :-1]]) +
                                                   np.concatenate([g[-1, 1:], g[-1, -1:]]))
                    x_ = np.where(frei_g[:, None], m_.reshape(-1, 3), g.reshape(-1, 3))
                    g = huelle_u(x_, frei_g).reshape(zeilen, spalten, 3)
        else:
            g = drapiere(g, laenge0 * (1.0 + 0.4 * t_z ** 1.3), fest_u, teile_k, bogen_bis=gz, biegung=0.5)
        gz_s = kante_u if stand_k is not None else np.full(spalten, gz)
        reihen = [gz + int(round((zeilen - 1 - gz) * k / (glieder - 1))) for k in range(glieder)]
        spalten_k = [int(round((spalten - 1) * c / (ketten - 1))) for c in range(ketten)]
        erster = len(qnamen) + len(zusatz)
        for c, sk in enumerate(spalten_k):          # Lage erst nach dem Zurückrechnen
            for k, zr in enumerate(reihen):
                zusatz.append((f"umhang_{c}_{k}", "spine_03" if k == 0 else f"umhang_{c}_{k - 1}", None))
        # Der hängende Teil folgt dem Körper ohne Arme (sonst zöge jede Armbewegung die Bahn mit); gleich unter dem
        # haftenden Teil überwiegt der Körper noch und gibt über fünf Reihen an die Ketten ab, sonst stand dort eine
        # Kante, wo der obere Teil mit den sinkenden Schultern nach innen ging und der untere stehen blieb.
        baum_rumpf = cKDTree(Vp_[ohne_arm_q] if stand_k is not None else V[ohne_arm_q])
        alle_n_ = qnamen + [z[0] for z in zusatz]

        def ohne_armknochen_u(jw):
            # der Umhang hängt an Schultern und Rücken, nicht an den Armen
            return ohne_armknochen(jw, alle_n_, qnamen.index("spine_03"))
        gewichte = []
        for zi in range(zeilen):
            for si in range(spalten):
                if zi <= gz_s[si]:            # auf Schultern und Rücken: folgt dem Körper
                    # nur dem Rumpf (bis zum Schlüsselbein), nicht den Oberarmen: an sie gebunden, knitterte die Bahn
                    # neben den Achseln beim Senken der Arme zusammen, und die Ecke auf der Schulter stand als Zipfel ab
                    _, naechste = baum_rumpf.query(g[zi, si])
                    unter = ohne_armknochen_u(ecken_jw[ohne_arm_q[naechste]])
                    gewichte.append(unter)
                    continue
                _, naechste = baum_rumpf.query(g[zi, si])
                unter = ohne_armknochen_u(ecken_jw[ohne_arm_q[naechste]])
                anteil_k = UMHANG_KOERPER + (1.0 - UMHANG_KOERPER) * max(0.0, 1.0 - (zi - gz_s[si]) / 5.0)
                cf = si / (spalten - 1) * (ketten - 1)
                c0 = min(int(cf), ketten - 2); fc = cf - c0
                tf = max(0.0, (zi - gz) / (zeilen - 1 - gz) * (glieder - 1))
                k0 = min(int(tf), glieder - 1); fk = tf - k0
                gk = {k0: 1.0 - 0.5 * fk, min(k0 + 1, glieder - 1): 0.5 * fk}
                d = {}
                for c, wc in ((c0, 1.0 - fc), (c0 + 1, fc)):
                    for k, wk in gk.items():
                        j = erster + c * glieder + k
                        d[j] = d.get(j, 0.0) + wc * wk * (1.0 - anteil_k)
                for j, wv in zip(*unter):
                    if wv > 0:
                        d[j] = d.get(j, 0.0) + wv * anteil_k
                p_ = sorted(d.items(), key=lambda kv: -kv[1])[:4]
                sm = sum(x for _, x in p_)
                gewichte.append(([j for j, _ in p_] + [0] * (4 - len(p_)), [x / sm for _, x in p_] + [0.0] * (4 - len(p_))))
        # Gewichte des hängenden Teils über das Gitter glätten: Mit der nächsten Hautecke folgte die Bahn an der
        # Rückenmitte links dem linken, rechts dem rechten Bein; in der Bindung (Beine weiter gespreizt) riss der Saum
        # dort auf Kanten bis 17 cm auf (test_persona, 16.12.2026). Geglättet geht der Wechsel über die Breite.
        n_kn = len(qnamen) + len(zusatz)
        dicht = np.zeros((zeilen, spalten, n_kn))
        for idx_, (j_, w_) in enumerate(gewichte):
            for jv, wv in zip(j_, w_):
                dicht[idx_ // spalten, idx_ % spalten, jv] += wv
        haengt_ = np.arange(zeilen)[:, None] > np.asarray(gz_s)[None, :]
        for _ in range(12):
            q_ = np.pad(dicht, ((0, 0), (1, 1), (0, 0)), mode="edge")
            dicht = np.where(haengt_[:, :, None], 0.5 * dicht + 0.25 * (q_[:, :-2] + q_[:, 2:]), dicht)
        for zi in range(zeilen):
            for si in range(spalten):
                if not haengt_[zi, si]:
                    continue
                w_ = dicht[zi, si]
                j_ = np.argsort(-w_)[:4]
                sm = w_[j_].sum()
                gewichte[zi * spalten + si] = ([int(j) for j in j_], [float(x / sm) for x in w_[j_]])
        if stand_k is not None:
            stand_gitter["umhang"] = g.copy()
            # Ketten lotrecht (stand_matrizen): Ihre Verschiebung hängt an der Lage der Wurzel in der Bindung, die erst
            # aus dem Zurückrechnen folgt; wenige Durchgänge (die Wurzelreihe hängt zum größten Teil am Körper)
            g_s = g.copy()
            m_sp = stand_matrizen()[qnamen.index("spine_03")]
            for _ in range(4):
                g = entposieren(g_s.reshape(-1, 3), gewichte).reshape(g.shape)
                for c, sk in enumerate(spalten_k):
                    ort = g[reihen[0], sk]
                    t_ = m_sp[:, :3] @ ort + m_sp[:, 3] - ort
                    for k in range(glieder):
                        umhang_lotrecht[f"umhang_{c}_{k}"] = t_
        for c, sk in enumerate(spalten_k):
            for k, zr in enumerate(reihen):
                ort = g[zr, sk]
                runter = (g[reihen[k + 1], sk] - ort) if k + 1 < glieder else (ort - g[reihen[k - 1], sk])
                yb = runter / np.linalg.norm(runter)
                xb = np.cross(yb, [0.0, 0.0, 1.0]); xb /= (np.linalg.norm(xb) + 1e-9)
                zb = np.cross(xb, yb)
                b = np.eye(4); b[:3, 0] = xb; b[:3, 1] = yb; b[:3, 2] = zb; b[:3, 3] = ort
                i_ = erster - len(qnamen) + c * glieder + k
                zusatz[i_] = (zusatz[i_][0], zusatz[i_][1], b)
        bahnen.append(("Umhang", "umhang", g, gewichte))
        if stand_k is not None and os.environ.get("STAND_ABLAGE"):
            # zum Ansehen ohne Godot (werkzeuge/stand_messen.py --bild): Körper und Bahnen im Stand
            np.savez(os.environ["STAND_ABLAGE"], koerper=Vp_[list(koerper_ids)],
                     **{k_: v_ for k_, v_ in stand_gitter.items()})
    alle = qnamen + [z[0] for z in zusatz]

    import random as _random
    import zlib
    zufall_ = _random.Random(zlib.crc32(name.encode()))
    gl = Gltf()
    knoten_von = {}
    gl.g["nodes"].append({"name": "Armature", "children": []})
    def welt_t(n):
        m = np.eye(4); m[:3, :3] = R[n]; m[:3, 3] = pos_t[n]; return m
    for n in qnamen:
        e = qeltern.get(n)
        lokal = np.linalg.inv(welt_t(e)) @ welt_t(n) if e else welt_t(n)
        rq = lokal[:3, :3]
        # Drehung als Quaternion (x, y, z, w)
        tr = np.trace(rq)
        if tr > 0:
            sq = np.sqrt(tr + 1.0) * 2; qw = 0.25 * sq
            qx = (rq[2, 1] - rq[1, 2]) / sq; qy = (rq[0, 2] - rq[2, 0]) / sq; qz = (rq[1, 0] - rq[0, 1]) / sq
        else:
            i = int(np.argmax(np.diag(rq)))
            j_, k_ = (i + 1) % 3, (i + 2) % 3
            sq = np.sqrt(1.0 + rq[i, i] - rq[j_, j_] - rq[k_, k_]) * 2
            qq = [0.0, 0.0, 0.0]
            qq[i] = 0.25 * sq; qq[j_] = (rq[j_, i] + rq[i, j_]) / sq; qq[k_] = (rq[k_, i] + rq[i, k_]) / sq
            qw = (rq[k_, j_] - rq[j_, k_]) / sq
            qx, qy, qz = qq
        gl.g["nodes"].append({"name": n, "translation": lokal[:3, 3].tolist(), "rotation": [qx, qy, qz, qw]})
        knoten_von[n] = len(gl.g["nodes"]) - 1
    for n in qnamen:
        e = qeltern.get(n)
        if e:
            gl.g["nodes"][knoten_von[e]].setdefault("children", []).append(knoten_von[n])
        else:
            gl.g["nodes"][0]["children"].append(knoten_von[n])
    ibm = []
    bindung = {}
    for n in qnamen:
        b = np.eye(4); b[:3, :3] = korrektur[n] @ R[n]; b[:3, 3] = MHP[n]
        bindung[n] = b
        ibm.append(np.linalg.inv(b).T.reshape(-1))
    # Zusatzknochen: in der Ruhelage so zum Eltern wie in der Bindung
    ruhe = {n: welt_t(n) for n in qnamen}
    for n, e, b in zusatz:
        ruhe[n] = ruhe[e] @ np.linalg.inv(bindung[e]) @ b
        bindung[n] = b
        lokal = np.linalg.inv(ruhe[e]) @ ruhe[n]
        gl.g["nodes"].append({"name": n, "translation": lokal[:3, 3].tolist(), "rotation": quaternion(lokal[:3, :3])})
        knoten_von[n] = len(gl.g["nodes"]) - 1
        gl.g["nodes"][knoten_von[e]].setdefault("children", []).append(knoten_von[n])
        ibm.append(np.linalg.inv(b).T.reshape(-1))
    gl.g["skins"].append({"joints": [knoten_von[n] for n in alle], "skeleton": knoten_von["root"],
                          "inverseBindMatrices": gl.acc(np.array(ibm), 5126, "MAT4")})

    verdeckungs_daten = []    # Gitter für verdeckung(): Körper, mit MakeHuman-Kleidung auch alle Lagen
    FERN_ANTEIL = 0.22        # ferne Fassung (ab 20 m in figur.gd): etwa ein Fünftel der Dreiecke
    def teil(teilname, pos, tex, jw, tri, mat, nor=None, abnutzung=None, fern=True, saum=True, ton=None):
        """ton: Helligkeit je Ecke (multipliziert die Eckfarbe; Schuhe: Sohle, Riemen und Einfassung dunkler)"""
        if nor is None:
            nor = normalen(pos, tri)
        farben = verschleiss(pos, nor, abnutzung, zufall_) if abnutzung else None
        if farben is not None and ton is not None:
            farben[:, :3] *= np.asarray(ton)[:, None]
        if farben is not None and verdeckungs_daten:
            vd = verdeckung(pos, nor, verdeckungs_daten[0])
            farben[:, :3] *= (1.0 - 0.62 * vd)[:, None]
        if farben is not None and gl.g["materials"][mat].get("alphaMode") == "MASK":
            farben[:, 3] = 1.0      # durchbrochenes Material (Kettengeflecht): das Alpha der Eckfarbe schnitte es weg
        if abnutzung in ("stoff", "leder") and saum:     # Kleidung: nah mit Stoffdicke an jeder offenen Kante
            p2, n2, t2, j2, tr2, f2 = saum_rand(pos, nor, tex, jw, tri, farben, SAUM_DICKE[abnutzung])
            _teil_schreiben(teilname, p2, t2, j2, tr2, mat, n2, f2)
        else:
            _teil_schreiben(teilname, pos, tex, jw, tri, mat, nor, farben)
        if fern and mo is not None and len(tri) > 300 and teilname not in ("Augen", "Brauen", "Wimpern"):
            flach = tri.astype(np.uint32).ravel()
            ziel_n = int(len(flach) * FERN_ANTEIL) // 3 * 3
            neu = np.zeros(len(flach), dtype=np.uint32)
            n = mo.simplify(neu, flach, np.ascontiguousarray(pos.astype(np.float32)), len(flach), len(pos), 12, ziel_n, 0.02)
            if n > ziel_n * 1.5:
                grob = np.zeros(len(flach), dtype=np.uint32)
                m_ = mo.simplify_sloppy(grob, flach, np.ascontiguousarray(pos.astype(np.float32)), len(flach), len(pos), 12, ziel_n, 0.1)
                if 0 < m_ < n:
                    neu, n = grob, m_
            neu = neu[:n]
            if n >= 3:
                benutzt, idx = np.unique(neu, return_inverse=True)
                _teil_schreiben(teilname + "_fern", pos[benutzt], tex[benutzt], [jw[i] for i in benutzt],
                                idx.reshape(-1, 3), mat, nor[benutzt], None if farben is None else farben[benutzt])

    def _teil_schreiben(teilname, pos, tex, jw, tri, mat, nor, farben):
        j = np.array([x[0] for x in jw]); wt = np.array([x[1] for x in jw])
        extra = {}
        if farben is not None:
            extra["COLOR_0"] = gl.acc(farben, 5126, "VEC4", 34962)
        prim = {"attributes": {**extra, "POSITION": gl.acc(pos, 5126, "VEC3", 34962, True), "NORMAL": gl.acc(nor, 5126, "VEC3", 34962),
                               "TEXCOORD_0": gl.acc(np.column_stack([tex[:, 0], 1.0 - tex[:, 1]]), 5126, "VEC2", 34962),
                               "JOINTS_0": gl.acc(j, 5123, "VEC4", 34962), "WEIGHTS_0": gl.acc(wt, 5126, "VEC4", 34962)},
                "indices": gl.acc(tri.reshape(-1), 5125, "SCALAR", 34963), "material": mat}
        gl.g["meshes"].append({"name": teilname, "primitives": [prim]})
        gl.g["nodes"].append({"name": teilname, "mesh": len(gl.g["meshes"]) - 1, "skin": 0})
        gl.g["nodes"][0]["children"].append(len(gl.g["nodes"]) - 1)

    def bild(quelle, zielname, groesse=1024):
        im = Image.open(quelle)
        if max(im.size) > groesse:
            im = im.resize((groesse, groesse), Image.LANCZOS)
        if zielname.endswith(".jpg"):
            im.convert("RGB").save(ziel / zielname, quality=90)
        else:
            if im.mode in ("RGBA", "LA", "P") and "normal" not in zielname:
                im = ausbluten(im)            # keine hellen Säume aus den durchsichtigen Bereichen
            im.save(ziel / zielname, optimize=True)
        return zielname

    # Haut
    hm = lies_material(sysa / "skins" / haut / f"{haut}.mhmat")
    haut_info, haut_masken = bearbeite_haut(sysa / "skins" / haut / hm["diffuseTexture"], ziel,
                               [(e, t) for g_, e, t in flaechen if g_ == "body"], vt, V, MHP["Head"], not w, zufall_, opt)
    m_haut = gl.material("Haut", "haut.jpg", rau=1.0, normal_uri="haut_normal.png")
    gl.g["materials"][m_haut]["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {"index": gl.textur("haut_rau.png")}
    koerper_fl = [(e, t) for g_, e, t in flaechen if g_ == "body"]

    # Kleidung aus der Hilfsgeometrie: Kittel (Rumpf, Arme, Rock bis zum Knie), Beinlinge, Gürtel, Schuhe
    haut_bedeckt = []        # Ecken des Grundkörpers, deren Haut unter der Kleidung entfällt (für den Figurenbaukasten)
    if kleidung != "keine":
        stoffe = REPO / "modelle" / "figuren" / "menschen" / "stoffe"
        lade_stoffe(stoffe)
        rel = lambda n: f"../stoffe/{n}"
        farbe_kittel = [float(x) for x in opt.get("kittelfarbe", "0.42,0.34,0.24").split(",")] + [1.0]
        farbe_bein = [float(x) for x in opt.get("beinfarbe", "0.2,0.18,0.16").split(",")] + [1.0]
        m_kittel = gl.material("Kittel", rel("kittel_farbe.jpg"), farbe_kittel, rau=0.95, normal_uri=rel("kittel_normal.jpg"), rau_uri=rel("kittel_rau.jpg"),
                               doppelt=True)
        m_bein = gl.material("Beinlinge", rel("beinlinge_farbe.jpg"), farbe_bein, rau=0.95, normal_uri=rel("beinlinge_normal.jpg"), rau_uri=rel("beinlinge_rau.jpg"))
        m_leder = gl.material("Leder", rel("leder_farbe.jpg"), (0.75, 0.62, 0.5, 1.0), rau=0.7, normal_uri=rel("leder_normal.jpg"), rau_uri=rel("leder_rau.jpg"))
        haupt = lambda i: alle[ecken_jw[i][0][0]]                 # Knochen mit dem größten Gewicht
        hand = lambda i: sum(ww for jj, ww in zip(*ecken_jw[i]) if alle[jj].startswith(("hand", "thumb", "index",
                                                                                          "middle", "ring", "pinky")))
        oben_k = ("spine", "clavicle", "upperarm", "lowerarm")
        unten_k = ("thigh", "calf", "foot", "ball")
        taille = MHP["spine_01"][1]
        hals = MHP["neck_01"][1] + 0.005          # runder Halsausschnitt eng am Hals, auf fester Höhe
        rock_lang = 0.5 if kleidung == "kittel" else 0.1     # Kittel bis zum Knie, Kleid bis zum Knöchel
        def ist_oben_roh(i):
            h = haupt(i)
            # beim Kleid reicht das Oberteil auch über Gesäß und Hüfte (dort fehlen die Beinlinge, sonst Haut am Bund)
            becken = h == "pelvis" or (kleidung == "kleid" and h.startswith("thigh"))
            return (h.startswith(oben_k + ("neck",)) or (becken and V[i][1] > taille - 0.13)) and hand(i) < 0.25
        def ist_oben(i):
            return ist_oben_roh(i) and V[i][1] < hals
        def ist_unten(i):
            h = haupt(i)
            # Beinlinge bis zur Taille: der Rock schwingt (Federknochen) und weicht den Beinen aus
            if kleidung == "kleid" and V[i][1] > rock_lang + 0.2:   # unter dem langen Kleid unsichtbar
                return False
            # bis in den Schuh hinein (sonst bliebe am Knöchel ein Streifen Haut)
            return (h.startswith(("thigh", "calf")) and V[i][1] > SCHUH_RAND - 0.035) or \
                (h == "pelvis" and V[i][1] <= taille + 0.02) or (ist_schuh(i) and V[i][1] > SCHUH_RAND - 0.035)
        def ist_schuh(i):
            # nach Höhe statt nach Knochen: so wird der Rand eine gerade Linie (wendeschuhe schneidet bei SCHUH_RAND)
            return haupt(i).startswith(("foot", "ball", "calf")) and V[i][1] < SCHUH_RAND + 0.025
        hose_fl = [(e, t) for g_, e, t in flaechen if g_ == "helper-tights"]
        # Übergang bis zum Stoffmodul (docs/technik-weg.md): unter dem Kittel die Oberschenkel 1,5 cm schmaler, damit
        # sie beim Gehen nicht durch den Rock stechen; unter dem Saum unverändert
        if kleidung == "kittel":
            bein_ids = [i for i in sorted({i for g_, e, _ in flaechen if g_ in ("body", "helper-tights") for i in e})
                        if haupt(i).startswith(("thigh", "pelvis")) and rock_lang + 0.06 < V[i][1] < taille - 0.06]
            if bein_ids:
                tri_bein = np.array(dreiecke([e for g_, e, _ in flaechen if g_ in ("body", "helper-tights")]))
                n_bein = normalen(V, tri_bein)
                for i in bein_ids:
                    t_ = min((V[i][1] - (rock_lang + 0.06)) / 0.08, 1.0)
                    V[i] -= n_bein[i] * 0.015 * t_
        # im Schuh liegt der Beinling enger am Bein (sonst sticht er am Knöchel durch das Leder)
        hose_ids = sorted({i for e, _ in hose_fl for i in e if V[i][1] < SCHUH_RAND + 0.01})
        if hose_ids:
            tri_h = np.array(dreiecke([e for e, _ in hose_fl]))
            n_h = normalen(V, tri_h)
            for i in hose_ids:
                t_ = min(max((SCHUH_RAND + 0.01 - V[i][1]) / 0.025, 0.0), 1.0)
                V[i] -= n_h[i] * 0.012 * t_
        rock_fl = [(e, t) for g_, e, t in flaechen if g_ == "helper-skirt"]
        lagen_ = {}        # Teilname → (Lage der Ecken, Normalen, Ecken): darauf baut eine äußere Lage auf
        def stueck(fl, wahl, abstand, mat, teilname, uv_mal, deckel=None, band=None, fern=True, lose=0, unterkante=None,
                   weit=0, abstand_von=None, schnitte=(), ueber=None, ueber_abstand=0.0, abstand_je=None):
            sel = [(e, t) for e, t in fl if all(wahl(i) for i in e)]
            if unterkante is not None:   # Flächen bis knapp unter die Kante, die Ecken darunter auf die Kante ziehen
                sel = [(e, t) for e, t in fl if all(wahl(i) for i in e) and max(V[i][1] - unterkante(V[i]) for i in e) > 0]
            # Schnitte (Ärmelsaum): Ebene (Punkt, Richtung) je Knochengruppe; Flächen, die ganz jenseits liegen, fallen
            # weg, Ecken jenseits kommen auf die Ebene: ein gerader Saum statt der Zacken der Körperflächen
            def jenseits(i):
                for praefixe, p_, d_ in schnitte:
                    if haupt(i).startswith(praefixe) and float((V[i] - p_) @ d_) > 0:
                        return float((V[i] - p_) @ d_), d_
                return 0.0, None
            if schnitte:
                sel = [(e, t) for e, t in sel if min(jenseits(i)[0] for i in e) <= 0]
            if deckel is not None:   # Flächen bis knapp über die Kante, die Ecken darüber auf die Kante ziehen (glatter Saum)
                sel = [(e, t) for e, t in sel if min(V[i][1] for i in e) < deckel]
            if band is not None:     # Ring: alle Flächen, die das Band schneiden, in der Höhe auf das Band drücken
                sel = [(e, t) for e, t in sel if min(V[i][1] for i in e) < band[1] and max(V[i][1] for i in e) > band[0]]
            if not sel:
                return set()
            ecken_ids = sorted({i for e, _ in sel for i in e})
            tri_g = np.array(dreiecke([e for e, _ in sel]))
            n_g = normalen(V, tri_g)          # glatt über die gemeinsamen Ecken
            verschoben = V.copy()
            if abstand_je is not None:
                verschoben[ecken_ids] += n_g[ecken_ids] * np.array([abstand_je(i_) for i_ in ecken_ids])[:, None]
            else:
                verschoben[ecken_ids] += n_g[ecken_ids] * abstand
            if lose:
                # loser Stoff: Er spannt sich über Senken (zwischen Brust und Bauch, Rückenrinne, Taille), statt jeder
                # Form des Körpers zu folgen. Ecken wandern nur nach außen, zum Mittel ihrer Nachbarn hin.
                nachbarn = {}
                for e, _ in sel:
                    for k_, a_ in enumerate(e):
                        b_ = e[(k_ + 1) % len(e)]
                        nachbarn.setdefault(a_, set()).add(b_)
                        nachbarn.setdefault(b_, set()).add(a_)
                for _ in range(lose):
                    neu_ = verschoben.copy()
                    for i_ in ecken_ids:
                        m_ = verschoben[list(nachbarn[i_])].mean(0)
                        neu_[i_] = verschoben[i_] + n_g[i_] * max(0.0, float((m_ - verschoben[i_]) @ n_g[i_]))
                    verschoben = neu_
            if deckel is not None:
                # auf die Kante ziehen; wo die Fläche schräg liegt (Trapezmuskel im Nacken), sänke die Ecke dabei in
                # den Körper: um die Eindringtiefe (Absenkung mal Steigung) nach außen schieben
                tief = np.maximum(verschoben[ecken_ids, 1] - deckel, 0.0)
                verschoben[ecken_ids, 1] -= tief
                verschoben[ecken_ids] += n_g[ecken_ids] * (tief * np.clip(n_g[ecken_ids, 1], 0, 1))[:, None]
                # Ausschnitt als ruhige Linie: Die Flächen enden auf verschiedenen Höhen (Zacken im Nacken); die Höhe
                # jeder Ecke am Rand wird über ihre Nachbarn am Rand (3 cm waagerecht) gemittelt
                zaehl = {}
                for e, _ in sel:
                    for k_, a_ in enumerate(e):
                        kk = tuple(sorted((a_, e[(k_ + 1) % len(e)])))
                        zaehl[kk] = zaehl.get(kk, 0) + 1
                rand = sorted({i_ for kk, z_ in zaehl.items() if z_ == 1 for i_ in kk
                               if verschoben[i_][1] > deckel - 0.06})
                if rand:
                    rp = verschoben[rand]
                    for _ in range(4):
                        d_ = np.linalg.norm(rp[:, None, [0, 2]] - rp[None, :, [0, 2]], axis=2)
                        gew = np.exp(-(d_ / 0.03) ** 2)
                        rp[:, 1] = (gew @ rp[:, 1]) / gew.sum(1)
                    verschoben[rand, 1] = rp[:, 1]
            if unterkante is not None:
                # auf die Kante heben (wie der Deckel, nur von unten); die Kante selbst über ihre Nachbarn geglättet
                linie = np.array([unterkante(V[i]) for i in ecken_ids])
                hoch = np.maximum(linie - verschoben[ecken_ids, 1], 0.0)
                verschoben[ecken_ids, 1] += hoch
                verschoben[ecken_ids] += n_g[ecken_ids] * (hoch * np.clip(-n_g[ecken_ids, 1], 0, 1))[:, None]
            if band is not None:
                verschoben[ecken_ids, 1] = np.clip(verschoben[ecken_ids, 1], band[0], band[1])
            gezogen = set()
            if schnitte:
                for i_ in ecken_ids:
                    tiefe_, d_ = jenseits(i_)
                    if d_ is not None:
                        verschoben[i_] -= d_ * tiefe_
                        gezogen.add(i_)
            if weit:
                # weit geschnittener Stoff (11.12.2026, Rückmeldung: Kleidung sieht nicht nach Kleidung aus): Er glättet
                # sich über den Körper (Mittel der Nachbarn, in alle Richtungen), bleibt aber überall mindestens um den
                # Abstand außen. So spannt er von Brust und Schulterblättern herab, statt Muskeln und Brust nachzuzeichnen.
                nachbarn = {}
                for e, _ in sel:
                    for k_, a_ in enumerate(e):
                        b_ = e[(k_ + 1) % len(e)]
                        nachbarn.setdefault(a_, set()).add(b_)
                        nachbarn.setdefault(b_, set()).add(a_)
                # der Rand (Ausschnitt, Säume) bleibt, wo er ist; geglättet wird die Fläche dazwischen
                kanten_z = {}
                for e, _ in sel:
                    for k_, a_ in enumerate(e):
                        kk = tuple(sorted((a_, e[(k_ + 1) % len(e)])))
                        kanten_z[kk] = kanten_z.get(kk, 0) + 1
                rand_ = {i_ for kk, z_ in kanten_z.items() if z_ == 1 for i_ in kk}
                frei_ = [i_ for i_ in ecken_ids if i_ not in gezogen and i_ not in rand_]
                nb_ = [list(nachbarn[i_]) for i_ in frei_]
                mindest = np.array([abstand_von(i_) if abstand_von else abstand for i_ in frei_])
                basis_ = V[frei_]
                nf_ = n_g[frei_]
                for _ in range(weit):
                    mittel_ = np.array([verschoben[nb].mean(0) for nb in nb_])
                    neu_ = verschoben[frei_] * 0.5 + mittel_ * 0.5
                    aussen = np.einsum("ij,ij->i", neu_ - basis_, nf_)
                    neu_ += nf_ * np.maximum(mindest - aussen, 0.0)[:, None]
                    verschoben[frei_] = neu_
                # der Rand bekommt das Spiel ebenfalls (sonst läge der Saum enger als der Stoff darüber)
                for i_ in rand_ - gezogen:
                    mind_ = abstand_von(i_) if abstand_von else abstand
                    aussen_ = float((verschoben[i_] - V[i_]) @ n_g[i_])
                    if aussen_ < mind_:
                        verschoben[i_] += n_g[i_] * (mind_ - aussen_)
            if ueber is not None:
                # über einer anderen Lage (Kettenhemd über dem Kittel): überall mindestens ueber_abstand außen auf ihr.
                # Mit eigenem Abstand vom Körper stach der geglättete Kittel in Senken (Brustbein, Achseln, Rückenrinne)
                # als graue Flecken durch das Geflecht (Rückmeldung 16.12.2026).
                lage_u, n_u, ids_u = lagen_[ueber]
                for i_ in ecken_ids:
                    if i_ in ids_u:
                        soll_ = float((lage_u[i_] - V[i_]) @ n_g[i_]) + ueber_abstand
                        ist_ = float((verschoben[i_] - V[i_]) @ n_g[i_])
                        if ist_ < soll_:
                            verschoben[i_] += n_g[i_] * (soll_ - ist_)
            lagen_[teilname] = (verschoben.copy(), n_g.copy(), set(ecken_ids))
            if lose or weit or ueber is not None:
                n_g = normalen(verschoben, tri_g)
            pos, nor, tex, jw, tri = zerlege_kasten(verschoben, n_g, [e for e, _ in sel], ecken_jw, uv_mal)
            teil(teilname, pos, tex, jw, tri, mat, nor, "leder" if mat == m_leder else "stoff", fern=fern)
            return set(ecken_ids) - gezogen
        # Ärmelsaum gerade, gut 4 cm vor dem Handgelenk (vorher folgte er den Zacken der Körperflächen)
        aermel_schnitte = []
        for seite_ in ("l", "r"):
            d_arm = MHP["hand_" + seite_] - MHP["lowerarm_" + seite_]
            d_arm = d_arm / np.linalg.norm(d_arm)
            aermel_schnitte.append((("lowerarm_" + seite_, "hand_" + seite_), MHP["hand_" + seite_] - d_arm * 0.045, d_arm))
        # Kettenärmel 2,5 cm länger als der Kittelärmel (der bleibt darunter verborgen), ebenso gerade abgeschnitten:
        # ohne Schnitt folgte sein Ende den Zacken der Körperflächen und stand als Trichter vom Handgelenk ab
        # (Rückmeldung 17.12.2026)
        ketten_schnitte = [(g_, p_ + d_ * 0.025, d_) for g_, p_, d_ in aermel_schnitte]

        def vor_handgelenk(i):
            """Abstand einer Unterarmecke vor dem Handgelenk entlang des Arms (sonst unendlich)."""
            h_ = haupt(i)
            if not h_.startswith("lowerarm_"):
                return np.inf
            s_ = h_[-1]
            d_ = MHP["hand_" + s_] - MHP["lowerarm_" + s_]
            return float((MHP["hand_" + s_] - V[i]) @ (d_ / np.linalg.norm(d_)))

        def aermel_eng(weit_, eng_):
            """Spiel über dem Unterarm: zum Handgelenk hin (letzte 10 cm) enger, der Ärmel schließt dort."""
            def f(i):
                s_ = vor_handgelenk(i)
                return weit_ if s_ >= 0.10 else eng_ + (weit_ - eng_) * max(s_, 0.0) / 0.10
            return f
        # weit: am Rumpf 1,8 cm Spiel über dem Körper, an den Armen 1,4 cm; unten eine gerade Kante knapp unter dem Gürtel
        # (tiefer stach der Rockstoff, den die Beinkapseln an der Hüfte nach außen schieben, zackig hindurch)
        rumpf_k = ("spine", "pelvis", "thigh", "neck", "clavicle")
        # (auch die Hüfte über der Kante, wo die Oberschenkel das größte Gewicht haben: sonst endet der Kittel seitlich
        # höher als vorn, und unter dem Gürtel bleibt ein gezackter Lappen)
        def kittel_wahl(i):
            return ist_oben_roh(i) or (haupt(i).startswith("thigh") and V[i][1] > taille - 0.16 and hand(i) < 0.25)
        # Unter dem Kettenhemd endet der Kittelärmel 6 cm früher: dort sieht man ihn nicht, und sein Saum ragte als
        # graue Lasche unter dem Kettenärmel hervor (Rückmeldung 17.12.2026)
        kittel_schnitte = ([(g_, p_ - d_ * 0.06, d_) for g_, p_, d_ in aermel_schnitte]
                           if opt.get("panzer", "") == "kettenhemd" else aermel_schnitte)
        oben_ids = stueck(hose_fl, kittel_wahl, 0.011, m_kittel, "Kittel", 3.0, deckel=hals, weit=40,
                          abstand_von=lambda i: 0.018 if haupt(i).startswith(rumpf_k) else aermel_eng(0.014, 0.007)(i),
                          schnitte=kittel_schnitte, unterkante=lambda q: taille - 0.06)
        oben_ids = {i for i in oben_ids if V[i][1] < hals}
        # Gugel (gugel=1): Schulterkragen aus Wolle über dem Kittel, mit dem Halsteil der zurückgeschlagenen Kapuze;
        # vorn und hinten in einem flachen Zipfel länger, über den Armen bis knapp unter die Schulter. Das Alltagsstück
        # der Bauern und Knechte im 13./14. Jahrhundert (zweite Lage über dem Kittel, Musterecke Menschen).
        if opt.get("gugel", "0") == "1":
            gugelfarbe = [float(x) for x in opt.get("gugelfarbe", "0.3,0.24,0.17").split(",")] + [1.0]
            m_gugel = gl.material("Gugel", rel("umhang_farbe.jpg"), tuple(gugelfarbe), rau=0.95,
                                  normal_uri=rel("umhang_normal.jpg"), rau_uri=rel("umhang_rau.jpg"), doppelt=True)
            mitte_x = MHP["pelvis"][0]
            y_kante = (MHP["spine_03"][1] + MHP["neck_01"][1]) / 2 - 0.075
            def gugel_kante(q):
                return y_kante - 0.07 * max(0.0, 1.0 - abs(q[0] - mitte_x) / 0.17) ** 1.5
            stueck(hose_fl, ist_oben_roh, 0.026, m_gugel, "Gugel", 3.0, deckel=hals + 0.05, weit=40,
                   abstand_von=lambda i: 0.034, unterkante=gugel_kante)
        def hinter_bahn(i):
            q = V[i]
            for seite_, unten, oben, b_oben, b_unten in verdecker:
                if (q[2] - MHP["pelvis"][2]) * seite_ > 0 and unten < q[1] < oben:
                    t = (oben - q[1]) / max(oben - unten, 0.01)
                    if abs(q[0]) < b_oben + (b_unten - b_oben) * t:
                        return True
            return False
        panzer = opt.get("panzer", "")
        if panzer == "kettenhemd":
            if not (stoffe / "kette_farbe.png").exists():
                zeichne_kettengeflecht(stoffe / "kette_farbe.png", stoffe / "kette_normal.png")
            m_kette = gl.material("Kettenhemd", rel("kette_farbe.png"), (0.85, 0.86, 0.9, 1.0), rau=0.45,
                                  normal_uri=rel("kette_normal.png"), alpha="MASK", doppelt=True)
            gl.g["materials"][m_kette]["pbrMetallicRoughness"]["metallicFactor"] = 0.85
            # Das Kettenhemd reicht wie ein Haubert des 13./14. Jahrhunderts bis zum Knie. Früher endete es mitten am
            # Oberschenkel, darunter hing ein schmaler Kittelstreifen, der sich wie ein Schlauch um das Bein legte.
            KETTE_UNTEN = rock_lang
            # Der Schoß ganz, auch hinter den Bahnen des Waffenrocks: Der fällt in Falten und gibt an den Seiten und
            # zwischen den Falten den Blick frei; die Aussparung zeigte dort Löcher bis auf den Hintergrund. Oben, wo der
            # Kittel endet, liegt er über dessen Saum (sonst stach der Kittel am Bund durch).
            stueck(rock_fl, lambda i: KETTE_UNTEN <= V[i][1] <= taille - 0.035, 0.011,
                   m_kette, "Kettenhemd_rock", 9.0,
                   abstand_je=lambda i: 0.011 + 0.022 * min(max((V[i][1] - (taille - 0.14)) / 0.10, 0.0), 1.0))
            stueck(hose_fl, lambda i: ist_oben_roh(i) and V[i][1] < hals - 0.01, 0.02, m_kette, "Kettenhemd", 9.0,
                   ueber="Kittel", ueber_abstand=0.007, schnitte=ketten_schnitte,
                   abstand_je=lambda i: 0.02 if haupt(i).startswith(rumpf_k) else aermel_eng(0.02, 0.012)(i))
        else:
            z0 = zufall_.getstate()
            stueck(rock_fl, lambda i: rock_lang <= V[i][1] <= taille - 0.035 and not hinter_bahn(i), 0.006, m_kittel,
                   "Kittelrock", 3.0)
            if verdecker:
                # Echter Stoff (figur.gd, nah): Rock und Bahn bewegen sich getrennt, die Aussparung hinter der Bahn
                # würde aufklaffen. Dafür ein voller Rock ohne Aussparung (unsichtbar, nur Quelle des Stoffs).
                z1 = zufall_.getstate()
                zufall_.setstate(z0)
                stueck(rock_fl, lambda i: rock_lang <= V[i][1] <= taille - 0.035, 0.006, m_kittel, "Kittelrock_voll",
                       3.0, fern=False)
                zufall_.setstate(z1)
        # Flicken: kleine Stücke in anderem Ton an Ellbogen und Rock
        flicken = int(opt.get("flicken", zufall_.choice([0, 1, 1, 2, 3])))
        if flicken and panzer == "":
            ton = [c * zufall_.uniform(0.75, 1.25) for c in farbe_kittel[:3]] + [1.0]
            m_flicken = gl.material("Flicken", rel("beinlinge_farbe.jpg"), ton, rau=0.95,
                                    normal_uri=rel("beinlinge_normal.jpg"), rau_uri=rel("beinlinge_rau.jpg"), doppelt=True)
            orte_f = [MHP["lowerarm_l"], MHP["lowerarm_r"]]
            for _ in range(3):
                wf = zufall_.uniform(-np.pi, np.pi)
                orte_f.append(MHP["pelvis"] + np.array([np.sin(wf) * 0.2, -0.25 - zufall_.uniform(0, 0.15), np.cos(wf) * 0.2]))
            zufall_.shuffle(orte_f)
            for nr, ort in enumerate(orte_f[:flicken]):
                fl_ = hose_fl if ort[1] > taille else rock_fl
                abst = 0.015 if ort[1] > taille else 0.01
                naechste = min(((e, t) for e, t in fl_), key=lambda f_: np.linalg.norm(V[f_[0]].mean(0) - ort))
                mitte_f = V[naechste[0]].mean(0)
                stueck(fl_, lambda i, m_=mitte_f: np.linalg.norm(V[i] - m_) < 0.06 and not hinter_bahn(i), abst,
                       m_flicken, f"Flicken{nr}", 3.0)
        unten_ids = stueck(hose_fl, ist_unten, 0.003, m_bein, "Beinlinge", 3.0)
        arm = lambda i: haupt(i).startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky"))
        # über dem Waffenrock (der dort am Gürtel 4,5 cm über dem Körper gerafft liegt), sonst über dem Kettenhemd
        stueck(hose_fl, lambda i: not arm(i) and abs(V[i][1] - taille) < 0.15,
               0.062 if opt.get("ueber", "") == "wappenrock" else 0.03, m_leder, "Guertel", 4.0,
               band=(taille - 0.025, taille + 0.025))
        schuh_ids = [i for i in koerper_ids if ist_schuh(i)]
        schuh_fl = [(e, t) for g_, e, t in flaechen if g_ == "body" and all(ist_schuh(i) for i in e)
                    and min(V[i][1] for i in e) < SCHUH_RAND]
        if schuh_fl:
            pos_s, fl_s, jw_s, ton_s = wendeschuhe(V, sorted({i for e, _ in schuh_fl for i in e}), ecken_jw,
                                                   MHP["pelvis"][0])
            n_s = normalen(pos_s, np.array(dreiecke(fl_s)))
            # matt (rau 1,0 mal Rauheitsbild im Mittel 0,66): mit 0,62 glänzte das Leder wie lackiert (16.12.2026)
            m_schuh = gl.material("Schuhleder", rel("leder_farbe.jpg"), (0.33, 0.24, 0.17, 1.0), rau=1.0,
                                  normal_uri=rel("leder_normal.jpg"), rau_uri=rel("leder_rau.jpg"))
            pos, nor, tex, jw, tri = zerlege_kasten(pos_s, n_s, fl_s, jw_s, 4.0)
            _, wo_ = cKDTree(pos_s).query(pos)
            teil("Schuhe", pos, tex, jw, tri, m_schuh, nor, "leder", ton=ton_s[wo_])
        def ueber_kettenhemd(g, gewichte, mind=0.012):
            """Waffenrock über das fertige Kettenhemd heben (im Stand, wenn dort gefallen; dann zurück in die Bindung).
            Gefallen wird er nur gegen die Haut mit 4 cm Abstand; das Geflecht steht an den Brustseiten und unter den
            Achseln bis 3,9 cm ab und stach an den oberen Ecken fleckig durch (Rückmeldung 16.12.2026, Nahbilder)."""
            pk, nk = lage_posiert("Kettenhemd")
            return heben_ueber(g, gewichte, pk, nk, mind)

        def lage_posiert(name_):
            """Ecken und Normalen eines fertigen Stücks (lagen_), im Stand posiert."""
            lage_k, n_k, ids_k = lagen_[name_]
            ids_k = np.array(sorted(ids_k))
            pk, nk = lage_k[ids_k], n_k[ids_k]
            if stand_k is not None:
                jw_k = [ecken_jw[i] for i in ids_k]
                nk = np.einsum("nab,nb->na", skin_matrizen(jw_k)[:, :, :3], nk)
                pk = posieren(pk, jw_k)
            return pk, nk

        def unter_guertel(g, gewichte, mind=0.012):
            """Waffenrock unter den Gürtel ziehen: Der Gürtel liegt fest um den Leib über dem Rock und rafft ihn. Mit
            der Hüfte im Standbein gekippt (PULSE, PulseStand) stand der Rock an Seite und Rücken bis 3 cm über den
            Gürtel hinaus und stach durch (stand_messen.py, Wache 16.12.2026). Wo die Bahn näher als mind unter dem
            Gürtel oder außen liegt, wird sie entlang dessen Normale hineingezogen, sanft auslaufend."""
            pk, nk = lage_posiert("Guertel")
            gp = g.reshape(-1, 3)
            if stand_k is not None:
                gp = posieren(gp, gewichte)
            nk = nk / (np.linalg.norm(nk, axis=1, keepdims=True) + 1e-12)
            _, j_ = cKDTree(pk).query(gp, k=4)
            p_ = pk[j_].mean(axis=1)
            n_ = nk[j_].mean(axis=1); n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-12
            d_ = np.einsum("ij,ij->i", gp - p_, n_)
            seit_ = np.linalg.norm((gp - p_) - d_[:, None] * n_, axis=1)    # neben dem Gürtel (in seiner Fläche)
            # Neben dem Gürtel (über und unter ihm) darf der Stoff je cm Abstand 1 cm weiter hinaus: Nur im Gürtel selbst
            # gezogen, bauschte der in Blender gefallene Rock über der Oberkante bis 3 cm über den Gürtel (Wache, Stand-
            # Messung 16.12.2026: 33 % der Proben an der Rückbahn)
            senken = np.where(seit_ < 0.06, np.maximum(d_ + mind - np.maximum(seit_ - 0.015, 0.0), 0.0),
                              0.0).reshape(g.shape[:2])
            for _ in range(2):
                q_ = np.pad(senken, 1, mode="edge")
                senken = np.maximum(senken, 0.5 * (q_[:-2, 1:-1] + q_[2:, 1:-1] + q_[1:-1, :-2] + q_[1:-1, 2:]) / 2)
            gp = gp - n_ * senken.reshape(-1)[:, None]
            if stand_k is not None:
                gp = entposieren(gp, gewichte)
            return gp.reshape(g.shape)

        def gitter_lage(g, gewichte, mitte_xz):
            """Ecken und nach außen gerichtete Normalen einer Bahn (im Stand posiert), als Lage für heben_ueber."""
            gp = posieren(g.reshape(-1, 3), gewichte).reshape(g.shape) if stand_k is not None else g
            du = np.gradient(gp, axis=1); dv = np.gradient(gp, axis=0)
            n_ = np.cross(du, dv).reshape(-1, 3)
            r_ = gp.reshape(-1, 3).copy(); r_[:, 1] = 0.0; r_[:, [0, 2]] -= mitte_xz
            n_ *= np.where(np.einsum("ij,ij->i", n_, r_) < 0, -1.0, 1.0)[:, None]
            return gp.reshape(-1, 3), n_

        def heben_ueber(g, gewichte, pk, nk, mind):
            """Bahn g dort, wo sie näher als mind über der Lage (pk, nk; im Stand posiert) liegt, entlang deren Normale
            hinausheben; sanft auslaufend, im Stand gerechnet und zurück in die Bindung."""
            gp = g.reshape(-1, 3)
            if stand_k is not None:
                gp = posieren(gp, gewichte)
            nk = nk / (np.linalg.norm(nk, axis=1, keepdims=True) + 1e-12)
            _, j_ = cKDTree(pk).query(gp, k=4)
            p_ = pk[j_].mean(axis=1)
            n_ = nk[j_].mean(axis=1); n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-12
            d_ = np.einsum("ij,ij->i", gp - p_, n_)
            nah_ = np.linalg.norm(gp - p_, axis=1) < 0.05
            heben = np.where(nah_, np.maximum(mind - d_, 0.0), 0.0).reshape(g.shape[:2])
            # sanft auslaufen lassen (sonst Beulen an einzelnen Ecken): zweimal mit dem Mittel der Nachbarn erweitern
            for _ in range(2):
                q_ = np.pad(heben, 1, mode="edge")
                heben = np.maximum(heben, 0.5 * (q_[:-2, 1:-1] + q_[2:, 1:-1] + q_[1:-1, :-2] + q_[1:-1, 2:]) / 2)
            gp = gp + n_ * heben.reshape(-1)[:, None]
            if stand_k is not None:
                gp = entposieren(gp, gewichte)
            return gp.reshape(g.shape)
        # Überkleidung (schwingende Bahnen)
        if bahnen:
            m_schuerze = gl.material("Schuerze", rel("kittel_farbe.jpg"), (0.8, 0.77, 0.68, 1.0), rau=0.95,
                                     normal_uri=rel("kittel_normal.jpg"), rau_uri=rel("kittel_rau.jpg"), doppelt=True)
            m_wappen = gl.material("Wappen", rel("kittel_farbe.jpg"), (0.55, 0.1, 0.08, 1.0), rau=0.9,
                                   normal_uri=rel("kittel_normal.jpg"), rau_uri=rel("kittel_rau.jpg"), doppelt=True)
            m_lederbahn = gl.material("Lederbahn", rel("leder_farbe.jpg"), (0.7, 0.58, 0.46, 1.0), rau=0.75,
                                      normal_uri=rel("leder_normal.jpg"), rau_uri=rel("leder_rau.jpg"), doppelt=True)
            m_umhang = None
            if any(pf_ == "umhang" for _, pf_, _, _ in bahnen):
                umhangfarbe = [float(x) for x in opt.get("umhangfarbe", "0.07,0.08,0.13").split(",")] + [1.0]
                m_umhang = gl.material("Umhang", rel("umhang_farbe.jpg"), tuple(umhangfarbe), rau=0.95,
                                       normal_uri=rel("umhang_normal.jpg"), rau_uri=rel("umhang_rau.jpg"), doppelt=True)
            waffenrock_lagen = []
            umhang_fertig = None

            def mantelschliesse(g_u, jw_u):
                """Verschluss des Umhangs wie beim Tasselmantel des 13. Jahrhunderts (Rückmeldung 17.12.2026: „der
                Umhang liegt nur lose auf der Schulter, sprich der ist mit nichts verbunden“): an beiden Vorderkanten
                eine Bronzescheibe (Tassel), von ihnen je eine Lederschnur zu einer Ringfibel vorn am Halsausschnitt
                des Waffenrocks. Bauweise wie bei Einar (Blender Studio, docs/maengel-drachenstein.md): eigene Teile,
                die die Häutung des Stücks darunter an ihrer Stelle übernehmen (Gegenstück zu „Surface Deform“): die
                Scheiben die des Umhangs, die Fibel die des Waffenrocks, die Schnüre gehen dazwischen über. Gebaut im
                Stand, dann in die Bindung zurückgerechnet."""
                zeilen_u, spalten_u = g_u.shape[:2]
                gp_u = posieren(g_u.reshape(-1, 3), jw_u).reshape(g_u.shape)
                j_h = qidx["neck_01"]
                hals_s = posieren(np.array([MHP["neck_01"]]), [([j_h, 0, 0, 0], [1.0, 0, 0, 0])])[0]
                # Flächen, über denen die Schnüre liegen (im Stand, Normalen nach außen): Waffenrock, Kettenhemd, Hals
                alle_w = np.vstack([gitter_lage(gw_, jw_, np.zeros(2))[0] for gw_, jw_ in waffenrock_lagen])
                mitte_w = np.median(alle_w[:, [0, 2]], axis=0)
                lagen_s = [gitter_lage(gw_, jw_, mitte_w) for gw_, jw_ in waffenrock_lagen]
                flaechen_p = [a_ for a_, _ in lagen_s]; flaechen_n = [n_ for _, n_ in lagen_s]
                if "Kettenhemd" in lagen_:
                    pk_, nk_ = lage_posiert("Kettenhemd"); flaechen_p.append(pk_); flaechen_n.append(nk_)
                hals_ids = [i for i in koerper_ids if abs(V[i][1] - MHP["neck_01"][1]) < 0.06]
                hp_ = posieren(V[hals_ids], [ecken_jw[i] for i in hals_ids])
                hn_ = hp_ - hals_s; hn_[:, 1] = 0.0
                flaechen_p.append(hp_); flaechen_n.append(hn_)
                fp_ = np.vstack(flaechen_p); fn_ = np.vstack(flaechen_n)
                fn_ /= np.linalg.norm(fn_, axis=1, keepdims=True) + 1e-12
                baum_f = cKDTree(fp_)

                def hinaus(p_, mind):
                    for _ in range(4):
                        _, j_ = baum_f.query(p_, k=6)
                        q_ = fp_[j_].mean(axis=1); n_ = fn_[j_].mean(axis=1)
                        n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-12
                        d_ = np.einsum("ij,ij->i", p_ - q_, n_)
                        p_ = p_ + np.maximum(mind - d_, 0.0)[:, None] * n_
                    return p_
                # Fibel: vorn mittig am Halsausschnitt des Waffenrocks, 3 cm unter seiner Oberkante
                gw_v, jw_v = waffenrock_lagen[0]
                gp_v = posieren(gw_v.reshape(-1, 3), jw_v).reshape(gw_v.shape)
                if gp_v[:, :, 2].mean() < hals_s[2]:            # die vordere Bahn suchen
                    gw_v, jw_v = waffenrock_lagen[-1]
                    gp_v = posieren(gw_v.reshape(-1, 3), jw_v).reshape(gw_v.shape)
                sp_m = int(np.argmin(np.abs(gp_v[0, :, 0] - hals_s[0])))
                zr_m = next((r_ for r_ in range(gp_v.shape[0]) if gp_v[r_, sp_m, 1] < gp_v[0, sp_m, 1] - 0.03), 1)
                i_f = zr_m * gp_v.shape[1] + sp_m
                ort_f = gp_v[zr_m, sp_m]
                n_f = (gitter_lage(gw_v, jw_v, mitte_w)[1])[i_f]; n_f = n_f / np.linalg.norm(n_f)
                RING_R, RING_D = 0.019, 0.0032
                mitte_f = ort_f + n_f * (0.004 + RING_D)
                w_fibel = jw_v[i_f]
                # Tasseln: an beiden Vorderkanten des Umhangs, 5 cm unter dem Hals, 4 Spalten von der Kante
                teile_s = []     # (Name, Ecken, Normalen, UV, Dreiecke, Gewichte je Ecke, Material)
                schnur_enden = []
                flach_u = gp_u.reshape(-1, 3)
                baum_u = cKDTree(flach_u[:, :2])

                def verdeckt(p_):
                    """Liegt vor p_ (von vorn gesehen, +z) noch Umhang? Dann sähe man die Scheibe nicht."""
                    j_ = baum_u.query_ball_point(p_[:2], 0.025)
                    q_ = flach_u[j_]
                    return bool(np.any((q_[:, 2] > p_[2] + 0.006) & (np.linalg.norm(q_ - p_, axis=1) > 0.012)))
                # an der Vorderkante (bis 10 Spalten nach innen), 3 bis 9 cm unter dem Hals, wo kein Umhang mehr davor
                # liegt (an der einen Schulter fällt die Kante als Falte nach vorn); beide Seiten in gleicher Höhe und
                # gleichem Abstand von der Mitte (gespiegelt), sonst hing die Schnur schief
                kandidaten = {1: [], -1: []}
                for seite_k in (1, -1):
                    for zr_ in range(3, min(16, zeilen_u - 3)):
                        for k_ in range(3, 11):
                            kc_ = k_ if seite_k == 1 else spalten_u - 1 - k_
                            p_ = gp_u[zr_, kc_]
                            if abs(p_[1] - (hals_s[1] - 0.06)) <= 0.03 and not verdeckt(p_):
                                kandidaten[seite_k].append((zr_, kc_))
                for seite_k in (1, -1):
                    if not kandidaten[seite_k]:
                        kandidaten[seite_k] = [(4, 4 if seite_k == 1 else spalten_u - 5)]

                def paar_wert(a_, b_):
                    pa_, pb_ = gp_u[a_], gp_u[b_]
                    spiegel = abs(abs(pa_[0] - hals_s[0]) - abs(pb_[0] - hals_s[0])) + abs(pa_[1] - pb_[1])
                    return 2.0 * spiegel - 0.5 * (pa_[2] + pb_[2]) + 0.3 * (abs(pa_[0] - hals_s[0]) + abs(pb_[0] - hals_s[0]))
                paar = min(((a_, b_) for a_ in kandidaten[1] for b_ in kandidaten[-1]), key=lambda ab: paar_wert(*ab))
                for zr, kc in paar:
                    # Normale über ±3 Spalten und ±2 Reihen (die Kante ist in Falten gelegt, nah daneben springt sie)
                    du = gp_u[zr, min(kc + 3, spalten_u - 1)] - gp_u[zr, max(kc - 3, 0)]
                    dv = gp_u[zr + 2, kc] - gp_u[zr - 2, kc]
                    n_t = np.cross(du, dv); n_t /= np.linalg.norm(n_t) + 1e-12
                    innen = hals_s - np.array([0.0, 0.10, 0.0])
                    if n_t @ (gp_u[zr, kc] - innen) < 0:
                        n_t = -n_t
                    # auf den Stoff, nicht darunter: über alle Umhangecken im Umkreis der Scheibe hinaus
                    nah_u = gp_u.reshape(-1, 3)
                    nah_u = nah_u[np.linalg.norm(nah_u - gp_u[zr, kc], axis=1) < 0.03]
                    ort_t = gp_u[zr, kc] + n_t * (max(0.0, float(((nah_u - gp_u[zr, kc]) @ n_t).max())) + 0.003)
                    w_t = jw_u[zr * spalten_u + kc]
                    p_, nn_, uv_, tr_ = scheibe(ort_t, n_t, 0.02, 0.004)
                    teile_s.append((p_, uv_, tr_, [w_t] * len(p_), "bronze"))
                    schnur_enden.append((ort_t + n_t * 0.005, w_t))
                # Schnüre von den Tasseln zum Ring der Fibel (je an dessen zugewandte Seite)
                for anf, w_t in schnur_enden:
                    r_ = anf - mitte_f; r_ -= n_f * (r_ @ n_f); r_ /= np.linalg.norm(r_) + 1e-12
                    ende = mitte_f + r_ * RING_R
                    st_ = np.linspace(0.0, 1.0, 24)
                    kontroll = 0.5 * (anf + ende) + 0.015 * n_f
                    pfad = ((1 - st_) ** 2)[:, None] * anf + (2 * (1 - st_) * st_)[:, None] * kontroll + (st_ ** 2)[:, None] * ende
                    pfad[2:-2] = hinaus(pfad[2:-2], 0.011)
                    for _ in range(6):
                        pfad[1:-1] = 0.25 * pfad[:-2] + 0.5 * pfad[1:-1] + 0.25 * pfad[2:]
                        pfad[2:-2] = hinaus(pfad[2:-2], 0.011)
                    p_, nn_, uv_, tr_ = rohr(pfad, 0.003, 8)
                    je = np.repeat(st_, 9)
                    teile_s.append((p_, uv_, tr_, [gewichte_mischen([(1 - s_, w_t), (s_, w_fibel)]) for s_ in je],
                                    "schnur"))
                # Ringfibel: Ring und Nadel quer darüber
                p_, nn_, uv_, tr_ = ring_koerper(mitte_f, n_f, RING_R, RING_D)
                teile_s.append((p_, uv_, tr_, [w_fibel] * len(p_), "bronze"))
                quer_ = np.cross(n_f, [0.0, 1.0, 0.0]); quer_ /= np.linalg.norm(quer_) + 1e-12
                quer_ = quer_ * np.cos(0.35) + np.array([0.0, 1.0, 0.0]) * np.sin(0.35)
                nadel = [mitte_f + n_f * RING_D * 1.2 + quer_ * s_ for s_ in np.linspace(-RING_R * 1.05, RING_R * 1.05, 6)]
                p_, nn_, uv_, tr_ = rohr(nadel, 0.0017, 6)
                teile_s.append((p_, uv_, tr_, [w_fibel] * len(p_), "bronze"))
                m_bronze = gl.material("Bronze", None, (0.62, 0.45, 0.26, 1.0), rau=0.4)
                gl.g["materials"][m_bronze]["pbrMetallicRoughness"]["metallicFactor"] = 1.0
                m_schnur = gl.material("Schnur", rel("leder_farbe.jpg"), (0.32, 0.22, 0.15, 1.0), rau=0.85,
                                       normal_uri=rel("leder_normal.jpg"))
                for art_, name_t, mat_t in (("bronze", "Fibel", m_bronze), ("schnur", "Mantelschnur", m_schnur)):
                    P_, UV_, T_, W_ = [], [], [], []
                    for p_, uv_, tr_, w_, a_ in teile_s:
                        if a_ != art_:
                            continue
                        T_.append(tr_ + sum(len(x) for x in P_)); P_.append(p_); UV_.append(uv_); W_ += w_
                    P_ = entposieren(np.vstack(P_), W_)
                    T_ = np.vstack(T_)
                    teil(name_t, P_, np.vstack(UV_), W_, T_, mat_t, None, None, fern=False)
                print(f"Mantelschließe: Fibel bei {np.round(mitte_f, 3)}, Tasseln bei "
                      f"{[np.round(e_[0], 3).tolist() for e_ in schnur_enden]}")

            for teilname, praefix, g, gewichte in bahnen:
                zeilen, spalten = g.shape[:2]
                if praefix in ("wvorn", "whinten") and "Kettenhemd" in lagen_:
                    g = ueber_kettenhemd(g, gewichte)
                if praefix in ("wvorn", "whinten") and "Guertel" in lagen_:
                    g = unter_guertel(g, gewichte)
                if praefix in ("wvorn", "whinten"):
                    waffenrock_lagen.append((g, gewichte))
                if praefix == "umhang" and waffenrock_lagen:
                    # der Umhang wurde gegen den Waffenrock gefallen, bevor dieser über das Kettenhemd gehoben war:
                    # an der Schulter stach er danach bis 1,4 cm durch (stand_messen.py, Wache 16.12.2026)
                    alle_w = np.vstack([gitter_lage(gw_, jw_, np.zeros(2))[0] for gw_, jw_ in waffenrock_lagen])
                    mitte_w = np.median(alle_w[:, [0, 2]], axis=0)
                    lagen_w = [gitter_lage(gw_, jw_, mitte_w) for gw_, jw_ in waffenrock_lagen]
                    g = heben_ueber(g, gewichte, np.vstack([a_ for a_, _ in lagen_w]),
                                    np.vstack([n_ for _, n_ in lagen_w]), 0.015)
                if praefix == "umhang" and "Kettenhemd" in lagen_:
                    # über das Kettenhemd: mit abgespreizten Armen (arme_abspreizen) drückte der Ellbogen im Ärmel
                    # seitlich durch den Umhang; 2,5 cm, damit es auch auf kräftigeren Armen hält (PERSONA-Regler)
                    g = heben_ueber(g, gewichte, *lage_posiert("Kettenhemd"), 0.025)
                if praefix == "umhang" and "Guertel" in lagen_:
                    # über den Gürtel (am Rücken stach er bei gekippter Hüfte durch den Umhang)
                    g = heben_ueber(g, gewichte, *lage_posiert("Guertel"), 0.022)
                if praefix == "umhang":
                    umhang_fertig = (g, gewichte)
                pos = g.reshape(-1, 3)
                tex = np.column_stack([pos[:, 0] * 2.5, pos[:, 1] * 2.5])
                tri = []
                for zi in range(zeilen - 1):
                    for si in range(spalten - 1):
                        a_ = zi * spalten + si; b_ = a_ + 1; c_ = a_ + spalten; d_ = c_ + 1
                        # Vorderseite nach außen: vorn (+z) gegen, hinten (-z) mit dem Uhrzeigersinn der Zeilen
                        tri += [(a_, c_, b_), (b_, c_, d_)] if praefix not in ("whinten", "umhang") else [(a_, b_, c_), (b_, d_, c_)]
                tri = np.array(tri)
                mat = m_lederbahn if praefix == "lederschuerze" else m_wappen if praefix.startswith("w") else \
                    m_umhang if praefix == "umhang" else m_schuerze
                teil(teilname, pos, tex, gewichte, tri, mat, None, "leder" if mat == m_lederbahn else "stoff")
            if umhang_fertig is not None and waffenrock_lagen and stand_k is not None:
                mantelschliesse(*umhang_fertig)
        # Haut unter der Kleidung weglassen: Ecken nahe an benutztem Stoff
        bedeckt_von = np.array(sorted(oben_ids | unten_ids)) if (oben_ids | unten_ids) else np.zeros(0, int)
        bedeckt = set(schuh_ids)
        if len(bedeckt_von):
            # nur Haut, die selbst zum Kleiderbereich gehört und Stoff dicht über sich hat (sonst Löcher am Saum)
            baum = cKDTree(V[bedeckt_von])
            d, _ = baum.query(V[koerper_ids])
            unter = lambda i: (ist_oben(i) and hand(i) < 0.12 and V[i][1] < hals - 0.012) or ist_unten(i)
            bedeckt |= {i for i, dd in zip(koerper_ids, d) if dd < 0.025 and unter(i)}
        # Beine und Becken unter dem Rock weglassen (sonst stechen sie beim Gehen durch den Stoff)
        if kleidung == "kleid":
            bedeckt |= {i for i in koerper_ids if (haupt(i).startswith(("thigh", "calf")) or haupt(i) == "pelvis")
                        and rock_lang + 0.2 < V[i][1] < MHP["thigh_l"][1] - 0.04}   # Gesäß und Hüfte bleiben (kein Durchblick am Bund)
        koerper_fl = [(e, t) for e, t in koerper_fl if not all(i in bedeckt for i in e)]
        haut_bedeckt = sorted(int(i) for i in bedeckt)
    # Haut unter MakeHuman-Kleidungsstücken (mhkleid): deren Liste delete_verts nennt die verdeckten Ecken
    mh_weg = set()
    hals_ecken = [i for i in koerper_ids
                  if qnamen[ecken_jw[i][0][int(np.argmax(ecken_jw[i][1]))]].lower().startswith(("neck", "head"))]
    for mh_pfad in [x for x in opt.get("mhkleid", "").split(",") if x]:
        weg_i = mh_verdeckt(Path(mh_pfad.split("|")[0]))
        if rolle_aus(mh_pfad) == "Hemd" and weg_i and hals_ecken:
            # dem Hemd fehlt der Stehkragen (siehe unten): die Haut am Halsansatz (bis 5 cm vom Hals) ist zu sehen,
            # sonst sah man durch Löcher neben dem Hals in das Hemd hinein (Magd, M5 15.12.2026)
            liste = sorted(weg_i)
            d_hals = cKDTree(V[hals_ecken]).query(V[liste])[0]
            weg_i = {i for i, dd in zip(liste, d_hals) if dd >= 0.05}
        mh_weg |= weg_i
    if mh_weg:
        koerper_fl = [(e, t) for e, t in koerper_fl if not all(i in mh_weg for i in e)]
        haut_bedeckt = sorted(set(haut_bedeckt) | {int(i) for i in mh_weg if i in set(koerper_ids)})
    pos, tex, jw, tri = zerlege_nach_uv(V, vt, koerper_fl, ecken_jw)
    teil("Koerper", pos, tex, jw, tri, m_haut)
    verdeckungs_daten.append(verdeckungs_gitter([V[koerper_ids]]))
    straehnen_info = {}
    # (für Haar- und Bartkarten) fester Zufall je Name und die Mitte des Kopfes
    zufall_np = np.random.default_rng(zlib.crc32(name.encode()) ^ 0x5bd1e995)
    kopf_ids_ = [i for i in koerper_ids if V[i][1] > MHP["Head"][1] + 0.02]
    kopf_mitte = V[kopf_ids_].mean(0) if kopf_ids_ else MHP["Head"] + np.array([0.0, 0.09, 0.0])
    def karten_gewichte(punkte, quell_pts, quell_jw):
        _, j = cKDTree(quell_pts).query(punkte)
        return [quell_jw[k] for k in j]

    def karten_teil(teilname, P, N, UV, T, Wi, wurzel_jw, mat):
        jw_ = [wurzel_jw[k] for k in Wi]
        teil(teilname, P, UV, jw_, T, mat, N, fern=False)

    # Bart: zwei Schichten über Kinn, Wangen und Oberlippe mit selbst gezeichnetem Barthaar
    bart_art = opt.get("bart_art", "keiner" if w else zufall_.choice(["keiner", "kurz", "voll"]))
    if bart_art != "keiner":
        stoffe_b = REPO / "modelle" / "figuren" / "menschen" / "stoffe"
        stoffe_b.mkdir(parents=True, exist_ok=True)
        if not (stoffe_b / "barthaar.png").exists():
            zeichne_barthaar(stoffe_b / "barthaar.png", _random.Random(7))
        hm_ = lies_material(sysa / "hair" / haare / f"{haare}.mhmat") if haare != "keine" else {}
        ton_b = (0.25, 0.18, 0.12)
        if hm_.get("diffuseTexture"):
            hb = np.asarray(Image.open(sysa / "hair" / haare / hm_["diffuseTexture"]).convert("RGBA").resize((128, 128)), np.float32) / 255
            gw_ = hb[..., 3:4]
            # Mittel der Haartextur (sRGB) in lineare Farbe (der glTF-Farbfaktor ist linear; sonst wurde der Bart grau
            # statt in der Haarfarbe), etwas dunkler: Barthaar steht dichter
            ton_b = tuple(float(x) ** 2.2 * 0.85 for x in (hb[..., :3] * gw_).sum((0, 1)) / max(float(gw_.sum()), 1.0))
            ton_b = tuple(max(x, y) for x, y in zip(ton_b, (0.028, 0.02, 0.014)))
        m_bart = gl.material("Bart", "../stoffe/barthaar.png", tuple(ton_b) + (1.0,), rau=0.8, alpha="MASK", doppelt=True)
        maske_b = haut_masken["bart"]
        schwelle = 0.25 if bart_art == "voll" else 0.45
        # Grundschicht nur im Inneren der Bartfläche (die Karten geben die Kante)
        karten = opt.get("karten", "0") == "1"      # Haar- und Bartkarten (Versuch 2.12.2026, verworfen: wirkten wie Teer)
        bart_fl = [e for g_, e, _ in flaechen if g_ == "body" and all(maske_b[i] > (min(schwelle * 1.6, 0.7) if karten else schwelle) for i in e)]
        if bart_fl:
            ids_b = sorted({i for e in bart_fl for i in e})
            tri_b = np.array(dreiecke(bart_fl))
            n_b = normalen(V, tri_b)
            for schicht, abst in enumerate([0.0015] if karten else ([0.002, 0.006] if bart_art == "voll" else [0.0015])):
                vb = V.copy(); vb[ids_b] += n_b[ids_b] * abst
                pos, nor, tex, jw, tri = zerlege_kasten(vb, n_b, bart_fl, ecken_jw, 12.0)
                teil(f"Bart{schicht}", pos, tex, jw, tri, m_bart, nor, fern=False)
            # Bart aus Strähnen (CLOTH, Stufe 3): Leithaare auf der Bartfläche, am Rand dünner, vorn am Kinn am
            # längsten; sie wachsen nach unten und stehen etwas ab. figur.gd zeigt dann nah die Strähnen statt der
            # Bartschichten (die bleiben für die Ferne).
            if opt.get("straehnen", "1") == "1":
                weich_fl = [e for g_, e, _ in flaechen if g_ == "body" and all(maske_b[i] > schwelle * 0.6 for i in e)]
                tri_w = np.array(dreiecke(weich_fl))
                n_ecken = _ecken_normalen(V, np.array(dreiecke([e for g_, e, _ in flaechen if g_ == "body"])), kopf_mitte)
                wz, nw_b, wahl_b = flaechen_punkte(V, tri_w, 900 if bart_art == "voll" else 700, zufall_np)
                mw = np.clip((maske_b[tri_w].mean(1)[wahl_b] - schwelle * 0.6) / (schwelle * 0.8), 0, 1)
                behalten = zufall_np.random(len(wz)) < mw * mw * (3 - 2 * mw) * 0.6
                wz, nw_b, mw = wz[behalten], nw_b[behalten], mw[behalten]
                aussen_b = np.einsum("ij,ij->i", nw_b, wz - kopf_mitte) < 0
                nw_b[aussen_b] *= -1
                kinn = np.clip((wz[:, 2] - kopf_mitte[2] - 0.03) / 0.06, 0, 1) * np.clip((wz[:, 1].max() - wz[:, 1]) / 0.06, 0, 1)
                if bart_art == "voll":
                    laengen_b = zufall_np.uniform(0.010, 0.016, len(wz)) * (1.0 + 1.0 * kinn) * (0.6 + 0.4 * mw)
                else:
                    laengen_b = zufall_np.uniform(0.004, 0.007, len(wz)) * (0.7 + 0.3 * mw)
                laengen_b *= np.where(nw_b[:, 1] < -0.4, 0.5, 1.0)         # unter dem Kinn kurz
                P_B = 4
                bart_leit = []
                for r, n, L in zip(wz, nw_b, laengen_b):
                    d = np.array([0.0, -1.0, 0.3]); d -= n * np.dot(d, n); d /= (np.linalg.norm(d) + 1e-9)
                    pkt = [r - n * 0.0005 + d * L * (k / (P_B - 1)) + n * L * 0.45 * np.sin(np.pi * 0.5 * k / (P_B - 1))
                           for k in range(P_B)]
                    bart_leit.append(np.array(pkt))
                if bart_leit:
                    inv_k = np.linalg.inv(bindung["Head"])
                    alle_b = np.vstack(bart_leit)
                    lok_b = (inv_k[:3, :3] @ alle_b.T).T + inv_k[:3, 3]
                    (ziel / "bart.bin").write_bytes(lok_b.astype("<f4").tobytes())
                    straehnen_info["bart"] = {"punkte": P_B, "anzahl": len(bart_leit),
                                              "farbe": [round(float(x), 4) for x in ton_b]}
            if karten:
                # Bartkarten: kurze Büschel, die vom Kinn, den Wangen und der Oberlippe nach unten wachsen; am Kinn am
                # längsten. Wurzeln etwas über den Rand der Grundschicht hinaus (weiche Kante statt Schnitt)
                if not (stoffe_b / "haarstraehnen.png").exists():
                    zeichne_haarstraehnen(stoffe_b / "haarstraehnen.png", _random.Random(11))
                weich_fl = [e for g_, e, _ in flaechen if g_ == "body" and all(maske_b[i] > schwelle * 0.6 for i in e)]
                tri_w = np.array(dreiecke(weich_fl))
                anzahl_b = 1700 if bart_art == "voll" else 900
                wz, nw_b, wahl_b = flaechen_punkte(V, tri_w, anzahl_b * 2, zufall_np)
                # am Rand der Bartfläche dünner (weiche Kante): Wurzeln nach dem Maskenwert behalten
                mw = np.clip((maske_b[tri_w].mean(1)[wahl_b] - schwelle * 0.6) / (schwelle * 0.8), 0, 1)
                behalten = zufall_np.random(len(wz)) < mw * mw * (3 - 2 * mw) * 0.5
                wz, nw_b, mw = wz[behalten], nw_b[behalten], mw[behalten]
                anzahl_b = len(wz)
                aussen_b = np.einsum("ij,ij->i", nw_b, wz - kopf_mitte) < 0
                nw_b[aussen_b] *= -1
                d_b = np.tile([0.0, -1.0, 0.25], (anzahl_b, 1))
                d_b -= nw_b * np.einsum("ij,ij->i", d_b, nw_b)[:, None]
                d_b /= np.linalg.norm(d_b, axis=1)[:, None] + 1e-9
                # vorn am Kinn am längsten, unter dem Kinn und an den Wangen kürzer
                kinn = np.clip((wz[:, 2] - kopf_mitte[2] - 0.03) / 0.06, 0.0, 1.0) * np.clip((wz[:, 1].max() - wz[:, 1]) / 0.06, 0.0, 1.0)
                if bart_art == "voll":
                    laengen_b = zufall_np.uniform(0.012, 0.022, anzahl_b) * (1.0 + 1.2 * kinn)
                else:
                    laengen_b = zufall_np.uniform(0.006, 0.011, anzahl_b) * (1.0 + 0.5 * kinn)
                laengen_b *= 0.6 + 0.4 * mw
                laengen_b *= np.where(nw_b[:, 1] < -0.4, 0.45, 1.0)     # unter dem Kinn kurz (hängt sonst wie ein Vorhang)
                breiten_b = zufall_np.uniform(0.006, 0.010, anzahl_b)
                P, N, UV, T, Wi = baue_karten(wz, nw_b, d_b, laengen_b, breiten_b, V[koerper_ids],
                                              _ecken_normalen(V, np.array(dreiecke([e for g_, e, _ in flaechen if g_ == "body"])), kopf_mitte)[koerper_ids],
                                              0.35, 0.0015, 4, zufall_, abstehen=0.25, glieder=3)
                m_bk = gl.material("Bartkarten", "../stoffe/haarstraehnen.png", tuple(ton_b) + (1.0,), rau=0.7,
                                   alpha="MASK", doppelt=True)
                karten_teil("Bartkarten", P, N, UV, T, Wi, karten_gewichte(wz, V, ecken_jw), m_bk)
    # Haar- und Bartkarten (Figuren-Neubau, 2.12.2026): schmale Streifen mit selbst gezeichneten Strähnen
    # (stoffe/haarstraehnen.png), die auf der Haarhülle bzw. der Bartfläche wurzeln und dem Wuchs folgen. Die Hülle
    # bleibt darunter (dicht, keine Kopfhaut zu sehen); die Karten geben Strähnen, Glanz entlang des Haars und eine
    # lockere Silhouette. Nur nah (figur.gd: bis 20 m).
    stoffe_k = REPO / "modelle" / "figuren" / "menschen" / "stoffe"
    stoffe_k.mkdir(parents=True, exist_ok=True)
    if not (stoffe_k / "haarstraehnen.png").exists():
        zeichne_haarstraehnen(stoffe_k / "haarstraehnen.png", _random.Random(11))

    def haarton(hm_):
        ton = (0.25, 0.18, 0.12)
        if hm_.get("diffuseTexture"):
            hb = np.asarray(Image.open(sysa / "hair" / haare / hm_["diffuseTexture"]).convert("RGBA").resize((128, 128)), np.float32) / 255
            gw_ = hb[..., 3:4]
            ton = tuple(float(x) ** 2.2 for x in (hb[..., :3] * gw_).sum((0, 1)) / max(float(gw_.sum()), 1.0))
        # auch schwarzes Haar ist im Licht dunkelbraun, nie ganz schwarz (sonst ein Block ohne Strähnen)
        return tuple(max(x, y) for x, y in zip(ton, (0.03, 0.022, 0.016)))

    def haarkarten(erg, haare_, hm_):
        PH, pjw, pfl = erg
        tri = np.array(dreiecke(pfl))
        lang = haare_.startswith(("long", "braid", "ponytail", "bob", "afro"))
        anzahl = 1900 if lang else 1500
        wurzeln, nw, wahl = flaechen_punkte(PH, tri, anzahl, zufall_np)
        aussen_w = np.einsum("ij,ij->i", nw, wurzeln - kopf_mitte) < 0
        nw[aussen_w] *= -1
        # Wuchs vom Wirbel (oben am Hinterkopf) nach außen
        wirbel = kopf_mitte + np.array([0.0, 0.085, -0.045])
        d0 = wurzeln - wirbel
        d0 -= nw * np.einsum("ij,ij->i", d0, nw)[:, None]
        d0 /= np.linalg.norm(d0, axis=1)[:, None] + 1e-9
        if lang:
            laengen = zufall_np.uniform(0.07, 0.15, anzahl); breiten = zufall_np.uniform(0.014, 0.022, anzahl); g_ = 0.55
        else:
            laengen = zufall_np.uniform(0.03, 0.055, anzahl); breiten = zufall_np.uniform(0.011, 0.017, anzahl); g_ = 0.12
        P, N, UV, T, Wi = baue_karten(wurzeln, nw, d0, laengen, breiten, PH, _ecken_normalen(PH, tri, kopf_mitte), g_,
                                      0.002, 4, zufall_, abstehen=0.08 if lang else 0.015,
                                      rand_max=0.015 if lang else 0.003)
        ton = haarton(hm_)
        m_k = gl.material("Haarkarten", "../stoffe/haarstraehnen.png", tuple(x * 0.95 for x in ton) + (1.0,), rau=0.55,
                          alpha="MASK", doppelt=True)
        karten_teil("Haarkarten", P, N, UV, T, Wi, karten_gewichte(wurzeln, PH, pjw), m_k)

    # Proxies: Augen, Brauen, Wimpern, Haare (jede Ecke erbt die Gewichte ihrer drei Bezugsecken)
    # Röcke, Kutten und Schürzen hängen zwischen den Beinen: an beiden Beinen, nach der Seite gewichtet (nicht am Fuß),
    # sonst reißt der Stoff beim Sitzen, Knien und Ausschreiten zwischen den Beinen auseinander (Rückmeldung
    # 11.12.2026: Rock zerknüllt, Beine kommen durch)
    PAARE = {"thigh_l": ("thigh_l", "thigh_r"), "thigh_r": ("thigh_l", "thigh_r"),
             "calf_l": ("calf_l", "calf_r"), "calf_r": ("calf_l", "calf_r"),
             "foot_l": ("calf_l", "calf_r"), "foot_r": ("calf_l", "calf_r"),
             "ball_l": ("calf_l", "calf_r"), "ball_r": ("calf_l", "calf_r")}

    def proxy(datei, teilname, mat, ecken=None, bedeckt=None, rock=False, abnutzung=None, haut_gew=False):
        if not datei.exists():
            print("fehlt:", datei); return
        pe, bezug, pvt, pf, _ = passe_proxy(datei, v)
        if ecken is not None:
            pe = ecken
        if bedeckt is not None:     # Flächen unter einer äußeren Lage (lege_lagen) weglassen
            pf_alle = pf
            pf = [f for f in pf if not all(bedeckt[i] for i in f[1])]
            if len(pf) < len(pf_alle):
                pe = glatte_schnittkante(np.array(pe, np.float64), [f[1] for f in pf_alle], [f[1] for f in pf],
                                         hoechstens=0.015 / s)
        pjw = []
        if rock:
            # Anteil des linken Beins je Ecke aus der Lage quer zum Körper: außen ganz am eigenen Bein, in der Mitte
            # halb und halb (weicher Übergang über ±12 cm)
            quer = um(pe)[:, 0]
            links_x, rechts_x = MHP["thigh_l"][0], MHP["thigh_r"][0]
            mitte_x = 0.5 * (links_x + rechts_x)
            t_ = np.clip(0.5 + (quer - mitte_x) / 0.24 * np.sign(links_x - rechts_x), 0.0, 1.0)
            anteil_links = t_ * t_ * (3 - 2 * t_)
            # Anteil der Beine nach der Lage vorn/hinten: vorn folgt der Stoff den Schenkeln (im Sitzen liegt er auf
            # dem Schoß und fällt von den Knien), hinter der Beinachse überwiegend dem Becken. Mit vollen Beingewichten
            # drehte sich der hintere Rock beim Sitzen mit den Schenkeln nach oben und stand flach nach hinten ab,
            # beim Knien bauschte er sich über der Wade des hinteren Beins (Kleid, Magd; 18.12.2026)
            vorn_ = np.sign(MHP["ball_l"][2] - MHP["foot_l"][2]) or 1.0
            tiefe_ = (um(pe)[:, 2] - 0.5 * (MHP["thigh_l"][2] + MHP["thigh_r"][2])) * vorn_
            t2_ = np.clip((tiefe_ + 0.05) / 0.10, 0.0, 1.0)
            bein_anteil = 0.3 + 0.7 * t2_ * t2_ * (3 - 2 * t2_)
            # hinter der Beinachse unterhalb des Knies: an den Wadenknochen (siehe oben, wade_rock)
            knie_y = 0.5 * (MHP["calf_l"][1] + MHP["calf_r"][1])
            # Die Grenze liegt 4 cm vor der Beinachse, damit auch die Seiten des Rocks mitgehen; mit der Grenze auf der
            # Achse blieb seitlich ein Spalt, durch den beim Knien das Schienbein des hinteren Beins zu sehen war.
            t4_ = np.clip((tiefe_ + 0.01) / 0.10, 0.0, 1.0)
            t3_ = np.clip((knie_y + 0.12 - um(pe)[:, 1]) / 0.16, 0.0, 1.0)
            zur_wade = (1.0 - t4_ * t4_ * (3 - 2 * t4_)) * t3_ * t3_ * (3 - 2 * t3_)
            namen_z = [z[0] for z in zusatz]
            if "wade_rock_l" not in namen_z:
                zur_wade[:] = 0.0
            else:
                wade_j = (len(qnamen) + namen_z.index("wade_rock_l"), len(qnamen) + namen_z.index("wade_rock_r"))
        for ecke_nr, (ix, ws, _) in enumerate(bezug):
            d = {}
            for i, wv in zip(ix, ws):
                for jj, ww in zip(*ecken_jw[i]):
                    if ww > 0:
                        d[jj] = d.get(jj, 0.0) + ww * abs(wv)
            if rock:
                d2 = {}
                for jj, ww in d.items():
                    paar = PAARE.get(qnamen[jj])
                    if paar and all(n in qidx for n in paar):
                        a_l = float(anteil_links[ecke_nr])
                        b_ = float(bein_anteil[ecke_nr])
                        for n, a in zip(paar, (a_l, 1.0 - a_l)):
                            d2[qidx[n]] = d2.get(qidx[n], 0.0) + ww * a * b_
                        d2[qidx["pelvis"]] = d2.get(qidx["pelvis"], 0.0) + ww * (1.0 - b_)
                    else:
                        d2[jj] = d2.get(jj, 0.0) + ww
                d = d2
                u_ = float(zur_wade[ecke_nr])
                if u_ > 0:
                    sm_d = sum(d.values()) or 1.0
                    d = {jj: ww / sm_d * (1.0 - u_) for jj, ww in d.items()}
                    a_l = float(anteil_links[ecke_nr])
                    for j_w, a_w in zip(wade_j, (a_l, 1.0 - a_l)):
                        if a_w > 0:
                            d[j_w] = d.get(j_w, 0.0) + u_ * a_w
            p = sorted(zusammenlegen(d, qnamen, qidx).items(), key=lambda kv: -kv[1])[:4]
            sm = sum(x for _, x in p) or 1.0
            pjw.append(([k for k, _ in p] + [0] * (4 - len(p)), [x / sm for _, x in p] + [0.0] * (4 - len(p))))
        if haut_gew and len(pjw):
            # Anliegende Kleidung (Hemd, Weste, Mieder): Gewichte von der Haut unter der endgültigen Lage, nicht von
            # den Bezugsecken des Schnitts. Die Schnitte binden jede Ecke an Ecken, die der Zeichner wählte; Weste und
            # Hemd hingen an der Schulter so an verschiedenen Hautstellen, beim Senken der Arme blieb die Kante der
            # Weste waagrecht stehen und der Ärmel stieß hindurch (M5, 15.12.2026). Je Ecke die nächsten Hautecken,
            # deren Normale zu ihr zeigt (an der Achsel nicht der Oberarm für die Seite der Weste), dann 2 cm geglättet.
            P_ = um(pe)
            H_ = um(v[koerper_ids])
            n_h = normalen(np.asarray(H_, np.float64), np.asarray(haut_tri, np.int64))
            abst_, kand_ = cKDTree(H_).query(P_, k=16)
            vor_ = np.einsum("ekd,ekd->ek", P_[:, None, :] - H_[kand_], n_h[kand_]) > -0.004
            gew_ = np.where(vor_, 1.0 / np.maximum(abst_, 0.003) ** 2, 0.0)
            gew_[np.arange(len(P_)), np.argmax(vor_, axis=1)] += 1e-6      # mindestens eine
            gew_ *= (np.argsort(np.argsort(-gew_, axis=1), axis=1) < 6)
            gew_ /= gew_.sum(axis=1, keepdims=True)
            dicht = np.zeros((len(P_), len(qnamen)))
            for kk_ in range(kand_.shape[1]):
                for e_ in np.flatnonzero(gew_[:, kk_] > 0):
                    js_, ws_ = ecken_jw[koerper_ids[kand_[e_, kk_]]]
                    for j_, w_ in zip(js_, ws_):
                        dicht[e_, j_] += gew_[e_, kk_] * w_
            paare_ = cKDTree(P_).query_pairs(0.02, output_type="ndarray")
            if len(paare_):
                g_ = np.clip(1.0 - np.linalg.norm(P_[paare_[:, 0]] - P_[paare_[:, 1]], axis=1) / 0.02, 0.0, 1.0)
                glatt = dicht.copy()
                np.add.at(glatt, paare_[:, 0], g_[:, None] * dicht[paare_[:, 1]])
                np.add.at(glatt, paare_[:, 1], g_[:, None] * dicht[paare_[:, 0]])
                dicht = glatt
            pjw = []
            for zeile_ in dicht:
                d_ = zusammenlegen({int(j): float(w) for j, w in enumerate(zeile_) if w > 0}, qnamen, qidx)
                p_ = sorted(d_.items(), key=lambda kv: -kv[1])[:4]
                sm_ = sum(x for _, x in p_) or 1.0
                pjw.append(([k for k, _ in p_] + [0] * (4 - len(p_)), [x / sm_ for _, x in p_] + [0.0] * (4 - len(p_))))
        if rock and len(pjw):
            # Gewichte räumlich glätten (3 cm): Rüschen und Falten sind übereinanderliegende Lappen, die ihre Gewichte
            # von verschiedenen Hautstellen erben; in anderer Beinstellung klafften sie auseinander, man sah den Rock
            # durch den Schürzensaum (Magd, 11.12.2026)
            P_ = um(pe)
            dicht = np.zeros((len(pjw), len(qnamen) + len(zusatz)))
            for e_, (js_, ws_) in enumerate(pjw):
                for j_, w_ in zip(js_, ws_):
                    dicht[e_, j_] += w_
            paare_ = cKDTree(P_).query_pairs(0.03, output_type="ndarray")
            g_ = np.clip(1.0 - np.linalg.norm(P_[paare_[:, 0]] - P_[paare_[:, 1]], axis=1) / 0.03, 0.0, 1.0)
            glatt = dicht.copy()
            np.add.at(glatt, paare_[:, 0], g_[:, None] * dicht[paare_[:, 1]])
            np.add.at(glatt, paare_[:, 1], g_[:, None] * dicht[paare_[:, 0]])
            pjw = []
            for zeile_ in glatt:
                beste_ = np.argsort(-zeile_)[:4]
                w4 = np.where(zeile_[beste_] > 0, zeile_[beste_], 0.0)
                pjw.append(([int(j) if w > 0 else 0 for j, w in zip(beste_, w4)], list(w4 / (w4.sum() or 1.0))))
        pos, tex, jw, tri = zerlege_nach_uv(um(pe), pvt, [(e, t) for _, e, t in pf], pjw)
        # Kleidung aus dem MakeHuman-Bestand: Saumdreck und Flecken wie die gebauten Stücke (Eckfarben), die Schnitte
        # haben ihre Stoffdicke schon selbst
        teil(teilname, pos, tex, jw, tri, mat, abnutzung=abnutzung, saum=False)
        return um(pe), pjw, [e for _, e, _ in pf]

    am = lies_material(sysa / "eyes" / "materials" / f"{augen}.mhmat")
    m_augen = gl.material("Augen", bild(sysa / "eyes" / "materials" / am["diffuseTexture"], "augen.png", 512), rau=0.15)
    proxy(sysa / "eyes" / "low-poly" / "low-poly.mhclo", "Augen", m_augen)
    bm = lies_material(sysa / "eyebrows" / brauen / f"{brauen}.mhmat")
    m_brauen = gl.material("Brauen", bild(sysa / "eyebrows" / brauen / bm["diffuseTexture"], "brauen.png", 512),
                           alpha="MASK", doppelt=True, rau=0.9)
    proxy(sysa / "eyebrows" / brauen / f"{brauen}.mhclo", "Brauen", m_brauen)
    wm = lies_material(sysa / "eyelashes" / "eyelashes01" / "eyelashes01.mhmat")
    m_wimpern = gl.material("Wimpern", bild(sysa / "eyelashes" / "eyelashes01" / wm["diffuseTexture"], "wimpern.png", 256),
                            alpha="MASK", doppelt=True, rau=0.9)
    proxy(sysa / "eyelashes" / "eyelashes01" / "eyelashes01.mhclo", "Wimpern", m_wimpern)
    if haare != "keine":
        hm2 = lies_material(sysa / "hair" / haare / f"{haare}.mhmat")
        normal_h = hm2.get("normalmapTexture") or ("%s_normal.png" % haare if (sysa / "hair" / haare / f"{haare}_normal.png").exists() else None)
        m_haare = gl.material("Haare", bild(sysa / "hair" / haare / hm2["diffuseTexture"], "haare.png", 1024),
                              alpha="MASK", doppelt=True, rau=0.6,
                              normal_uri=bild(sysa / "hair" / haare / normal_h, "haare_normal.png", 1024) if normal_h else None)
        erg_h = proxy(sysa / "hair" / haare / f"{haare}.mhclo", "Haare", m_haare)
        if erg_h is not None and opt.get("karten", "0") == "1":
            haarkarten(erg_h, haare, hm2)
        if erg_h is not None and opt.get("straehnen", "1") == "1":
            PH_, _, pfl_ = erg_h
            tri_h_ = np.array(dreiecke(pfl_))
            kopf_ecken = np.array([i for i in koerper_ids if V[i][1] > MHP["neck_01"][1] + 0.03])
            idx_ = {e: k for k, e in enumerate(kopf_ecken)}
            tri_k_ = np.array([[idx_[a] for a in t] for t in dreiecke([e for g_, e, _ in flaechen if g_ == "body"])
                               if all(a in idx_ for a in t)])
            lang_ = haare.startswith(("long", "braid", "ponytail", "bob", "afro"))
            punkte_ = 12 if lang_ else 6
            leit = wachse_leithaare(PH_, tri_h_, kopf_ecken, V[kopf_ecken], tri_k_, kopf_mitte, 320 if lang_ else 260,
                                    punkte_, lang_, zufall_np)
            if leit:
                inv_kopf = np.linalg.inv(bindung["Head"])
                alle_p = np.vstack(leit)
                lokal = (inv_kopf[:3, :3] @ alle_p.T).T + inv_kopf[:3, 3]
                (ziel / "leithaare.bin").write_bytes(lokal.astype("<f4").tobytes())
                km = inv_kopf[:3, :3] @ kopf_mitte + inv_kopf[:3, 3]
                straehnen_info.update({"punkte": punkte_, "anzahl": len(leit), "lang": lang_,
                                       "kopf_mitte": [round(float(x), 4) for x in km],
                                       "kopf_radius": round(float(np.linalg.norm(V[kopf_ecken] - kopf_mitte, axis=1).mean()) * 0.92, 4),
                                       "farbe": [round(float(x), 4) for x in haarton(hm2)]})

    # Kleidung aus MakeHuman-Kleidungsstücken (.mhclo der Community, CC0/CC-BY, siehe QUELLEN.md): modellierte
    # Schnitte mit Falten und eigenen Texturen; mhkleid=pfad1,pfad2 (je .mhclo), Name des Teils "Kleid_<Datei>"
    # Jeder Eintrag: pfad.mhclo[|stoff[|rrggbb[|rolle]]] (rolle: Materialname, siehe unten). stoff ist leinen, wolle, tuch, filz oder leder: dann wird der Stoff
    # aus stoffe/ in wahrer Größe (Texturen je etwa 27 cm) in die Texturkoordinaten des Stücks gebacken und mit der
    # Farbe getönt; die Normalkarte des Stücks (Falten, Nähte) bleibt und bekommt das Gewebe dazu. Ohne stoff bleiben
    # die Bilder des Stücks (die meisten Community-Stücke tragen moderne Drucke, die nicht zu 1750 passen).
    STOFFE = {"leinen": "kittel", "wolle": "beinlinge", "tuch": "umhang", "filz": "filz", "leder": "leder"}
    eintraege = [x for x in opt.get("mhkleid", "").split(",") if x]
    k_nr = {e: n_ for n_, e in enumerate(koerper_ids)}
    haut_tri = [tuple(k_nr[e] for e in d_) for d_ in dreiecke([ecken for g, ecken, _ in flaechen if g == "body"])]
    # Haut der Arme: dort keine Prüfung gegen die äußere Fläche (Ärmel jenseits des Armlochs einer Weste)
    haupt_knochen = [qnamen[ecken_jw[e][0][int(np.argmax(ecken_jw[e][1]))]] for e in koerper_ids]
    arm_haut = np.array([k_.startswith(("upperarm", "lowerarm", "hand")) for k_ in haupt_knochen], bool)
    hals_haut = np.array([k_.startswith(("neck", "head")) for k_ in haupt_knochen], bool)
    schulter_haut = arm_haut | np.array([k_.startswith("clavicle") for k_ in haupt_knochen], bool)
    passungen = [passe_proxy(Path(x.split("|")[0]), v) for x in eintraege]
    lagen, lagen_bedeckt = lege_lagen(passungen, v[koerper_ids],
                                      1.0 / s, haut_tri, arm_haut, hals_haut, schulter_haut,
                                      # lose: Schürzen und die Kapuze des Mönchs (ihr Halsteil reicht nur knapp
                                      # unter das Kinn; der Stehkragen der Kutte darunter wurde als verdeckt
                                      # weggeschnitten, am Hals lag die Haut frei, Rückmeldung 16.12.2026)
                                      [rolle_aus(x) in ("Schuerze", "Lederbahn")
                                       or "hood" in Path(x.split("|")[0]).stem.lower() for x in eintraege],
                                      frei_paare=beine_unter_rock(eintraege))
    # Das Hemd steckt im Rock: unter einem Rock (oder Kleid) entfällt, was unterhalb seines Bunds liegt. Hemdsaum und
    # Rock stehen dort beide lose ab (weiter als die Lagenregel reicht), der Saum stach sonst durch den Rock
    # (Magd, 11.12.2026). Nicht für Beinkleider (reichen unter das Knie), die unter der geschlitzten Kutte zu sehen sind.
    fuss_y, kopf_y = v[koerper_ids, 1].min(), v[koerper_ids, 1].max()
    for j_, eintrag_j in enumerate(eintraege):
        if not any(w in Path(eintrag_j.split("|")[0]).stem.lower() for w in ("skirt", "dress")) or not len(lagen[j_]):
            continue
        bund = lagen[j_][:, 1].max() - 0.03 / s
        for k_ in range(j_):
            if not len(lagen[k_]) or lagen[k_][:, 1].min() < fuss_y + 0.36 * (kopf_y - fuss_y):
                continue
            lagen_bedeckt[k_] = np.asarray(lagen_bedeckt[k_], bool) | (lagen[k_][:, 1] < bund)
    # Der Rock unter dem Mieder: was mehr als 4 cm über dessen Saum liegt (je Fach von 10° um die Mitte des Mieders),
    # ist nie zu sehen. Der gereihte Bund des Rocks stach mit seinen Falten sonst fleckig durch das Mieder (Kleid,
    # Magd, M5 15.12.2026); die Lagenregel schiebt nur Ecken, die groben Falten liegen dazwischen. Nur unter
    # geschlossenen Stücken (der Saum reicht in jedem Fach herum), nicht unter der vorn offenen Weste.
    fach_r = np.radians(10.0)
    for k_, eintrag_k in enumerate(eintraege):
        if rolle_aus(eintrag_k) != "Kittel" or not len(lagen[k_]):
            continue
        M_ = np.asarray(lagen[k_], np.float64)
        mitte_m = M_[:, [0, 2]].mean(0)
        def fach_von(P_):
            q_ = P_[:, [0, 2]] - mitte_m
            return np.floor((np.arctan2(q_[:, 0], q_[:, 1]) + np.pi) / fach_r).astype(np.int64)
        f_m = fach_von(M_)
        anzahl = int(np.ceil(2 * np.pi / fach_r))
        saum = np.full(anzahl + 1, np.inf)
        np.minimum.at(saum, f_m, M_[:, 1])
        if not np.isfinite(saum[:anzahl]).all():
            continue
        for j_, eintrag_j in enumerate(eintraege[:k_]):
            if not any(w in Path(eintrag_j.split("|")[0]).stem.lower() for w in ("skirt", "dress")) \
                    or not len(lagen[j_]):
                continue
            R_ = np.asarray(lagen[j_], np.float64)
            unter_mieder = (R_[:, 1] > saum[fach_von(R_)] + 0.04 / s) & (R_[:, 1] < M_[:, 1].max())
            tri_j = np.array(dreiecke([e for _, e, _ in passungen[j_][3]]), np.int64)
            lagen_bedeckt[j_] = inseln_weg(tri_j, np.asarray(lagen_bedeckt[j_], bool) | unter_mieder)
    # Hemd ohne Stehkragen: der Kragen des MakeHuman-Hemds steht mit Spitzen vorn auf, legte sich auf schmalem Hals in
    # Zacken (Magd, M5 15.12.2026) und passt nicht zum Leinenhemd um 1750 (runder, gereihter Halsausschnitt). Weg
    # fällt bis 8 cm um die Haut von Hals und Kopf, was am Hals liegt (bis 2.5 cm) oder von der Haut absteht (über
    # 2 cm: Kragenspitzen, Kragensteg); der Ausschnitt liegt damit am Halsansatz.
    baum_haut = cKDTree(v[koerper_ids])
    hals_k = np.array([k_.lower().startswith(("neck", "head")) for k_ in haupt_knochen], bool)
    baum_hals = cKDTree(v[koerper_ids][hals_k])
    for j_, eintrag_j in enumerate(eintraege):
        if rolle_aus(eintrag_j) != "Hemd" or not len(lagen[j_]):
            continue
        d_hals = baum_hals.query(lagen[j_])[0] * s
        d_haut = baum_haut.query(lagen[j_])[0] * s
        kragen = (d_hals < 0.08) & ((d_hals < 0.025) | (d_haut > 0.02))
        tri_j = np.array(dreiecke([e for _, e, _ in passungen[j_][3]]), np.int64)
        # mit den Dreiecken darum: weggelassen wird nur ein Dreieck aus lauter bedeckten Ecken, die halb erfassten
        # Dreiecke der Kragenspitzen standen sonst als Zacken
        if len(tri_j):
            kragen[tri_j[kragen[tri_j].any(axis=1)].ravel()] = True
        lagen_bedeckt[j_] = inseln_weg(tri_j, np.asarray(lagen_bedeckt[j_], bool) | kragen)
    # Unter einer Schürze liegen Rock und Mieder hinter deren innersten Faltentälern: die Rüsche am Saum ist tief
    # gefaltet, der Rock lief durch die Täler und war zwischen den Falten zu sehen, das dunkle Mieder stach fleckig
    # durch (Magd, 11./12.12.2026). Gemessen radial um die Mitte des Stücks, in Fächern von 4° und Schichten von 1 cm;
    # unterhalb des Saums läuft es über 6 cm aus. Untergrenze: Haut plus 6 mm plus 5 mm je Lage darunter (das Hemd
    # bleibt darunter). Nur Rock und Mieder/Weste (Rolle Kittel), nicht Hose und Hemd (Beine, Ärmel).
    H_ = v[koerper_ids]
    for a_, eintrag_a in enumerate(eintraege):
        if "apron" not in Path(eintrag_a.split("|")[0]).stem.lower() or not len(lagen[a_]):
            continue
        for j_, eintrag_j in enumerate(eintraege[:a_]):
            stamm_j = Path(eintrag_j.split("|")[0]).stem.lower()
            rock_j = any(w in stamm_j for w in ("skirt", "dress"))     # Hosen nicht: radial zögen sie die Beine zusammen
            if not (rolle_aus(eintrag_j) == "Kittel" or rock_j) or not len(lagen[j_]):
                continue
            unter = sum(1 for x in eintraege[:j_] if rolle_aus(x) not in ("Schuhleder",))
            R_, A_ = lagen[j_], lagen[a_]
            mitte = R_[:, [0, 2]].mean(0)

            def polar(P_):
                q_ = P_[:, [0, 2]] - mitte
                return np.arctan2(q_[:, 0], q_[:, 1]), np.linalg.norm(q_, axis=1)
            fach, schicht = np.radians(4.0), 0.01 / s

            def zelle(w_, y_):
                return (np.floor((w_ + np.pi) / fach).astype(np.int64), np.floor(y_ / schicht).astype(np.int64))
            w_a, r_a = polar(A_)
            fa, sa = zelle(w_a, A_[:, 1])
            innen = {}
            for f_, s_, r_ in zip(fa, sa, r_a):
                innen[(f_, s_)] = min(innen.get((f_, s_), np.inf), r_)
            w_h, r_h = polar(H_)
            fh, sh = zelle(w_h, H_[:, 1])
            haut_r = {}
            for f_, s_, r_ in zip(fh, sh, r_h):
                haut_r[(f_, s_)] = max(haut_r.get((f_, s_), 0.0), r_)
            saum_s = {}     # unterste Schicht der Schürze je Fach
            for f_, s_ in zip(fa, sa):
                saum_s[f_] = min(saum_s.get(f_, s_), s_)
            w_r, r_r = polar(R_)
            fr, sr = zelle(w_r, R_[:, 1])
            auslauf = int(round(0.06 / s / schicht))
            boden_abstand = (0.006 + 0.005 * unter) / s
            neu_r = r_r.copy()
            for e_ in range(len(R_)):
                f_, s_ = int(fr[e_]), int(sr[e_])
                if f_ not in saum_s:
                    continue
                t_ = 1.0
                if s_ < saum_s[f_]:     # unterhalb des Saums: auslaufen
                    t_ = 1.0 - (saum_s[f_] - s_) / auslauf
                    s_ = saum_s[f_]
                grenze = min((innen.get((ff, ss), np.inf) for ff in (f_ - 1, f_, f_ + 1) for ss in (s_ - 1, s_, s_ + 1)),
                             default=np.inf)
                if t_ <= 0 or not np.isfinite(grenze):
                    continue
                haut_hier = max((haut_r.get((ff, int(sr[e_])), 0.0) for ff in (f_ - 1, f_, f_ + 1)), default=0.0)
                ziel_r = max(grenze - 0.008 / s, haut_hier + boden_abstand)
                if ziel_r < r_r[e_]:
                    neu_r[e_] = r_r[e_] + (ziel_r - r_r[e_]) * t_
            faktor = neu_r / np.maximum(r_r, 1e-9)
            R_ = R_.copy()
            R_[:, 0] = mitte[0] + (R_[:, 0] - mitte[0]) * faktor
            R_[:, 2] = mitte[1] + (R_[:, 2] - mitte[1]) * faktor
            lagen[j_] = R_
    # Haut unter anliegender Kleidung ausblenden (für den Figurenbaukasten, haut_bedeckt): Die Listen der Schnitte
    # (delete_verts) sind vorsichtig und lassen Schulter und Achsel frei; dort stieß die Haut beim Senken der Arme
    # durch Hemd und Weste (M5, 15.12.2026). Weg fällt Haut an Schulter und Achsel, über der (bis 3 cm, außen) ein
    # Stück liegt, dessen Rand mindestens 4 cm entfernt ist (Säume, Ärmelenden und Ausschnitte bleiben offen). Nicht
    # unter losen Stücken (Schürze, Lederbahn) und nicht an Kopf, Hals (bis 6 cm darum) und Händen.
    if eintraege:
        H_k = v[koerper_ids]
        n_k = normalen(np.asarray(H_k, np.float64), np.asarray(haut_tri, np.int64))
        frei_k = np.array([k_.lower().startswith(("head", "neck", "hand", "thumb", "index", "middle", "ring", "pinky"))
                           for k_ in haupt_knochen], bool)
        if frei_k.any():      # um den Hals (bis 6 cm) bleibt die Haut: man sieht in Kragen und Ausschnitt hinein
            hals_k = np.array([k_.lower().startswith(("neck", "head")) for k_ in haupt_knochen], bool)
            frei_k |= cKDTree(H_k[hals_k]).query(H_k, distance_upper_bound=0.06 / s)[0] < 0.06 / s
        # nur an Schulter und Achsel (bis 8 cm von der Haut der Arme): anderswo verschieben sich die Lagen nicht so
        # stark, und unter durchbrochenem Stoff (Schnürung des Hemds, Alphamaske) sähe man sonst in das Stück hinein
        frei_k |= ~(cKDTree(H_k[arm_haut]).query(H_k, distance_upper_bound=0.08 / s)[0] < 0.08 / s)
        weg_k = np.zeros(len(koerper_ids), bool)
        for j_, eintrag_j in enumerate(eintraege):
            if rolle_aus(eintrag_j) in ("Schuerze", "Lederbahn") or not len(lagen[j_]):
                continue
            P_ = np.asarray(lagen[j_], np.float64)
            tri_ = np.array(dreiecke([e for _, e, _ in passungen[j_][3]]), np.int64)
            if len(tri_) and lagen_bedeckt[j_] is not None:
                # nur die bleibenden Flächen: weggeschnittene (Stehkragen des Hemds, Teile unter der Weste) decken
                # nichts, ihr Schnitt ist ein Rand (sonst Löcher neben dem Hals, Magd, M5 15.12.2026)
                tri_ = tri_[~np.asarray(lagen_bedeckt[j_], bool)[tri_].all(axis=1)]
            if not len(tri_):
                continue
            kanten = np.sort(np.concatenate([tri_[:, [0, 1]], tri_[:, [1, 2]], tri_[:, [2, 0]]]), axis=1)
            kk, anz = np.unique(kanten, axis=0, return_counts=True)
            rand = np.unique(kk[anz == 1])
            genutzt = np.unique(tri_)
            if len(rand):
                d_rand, _ = cKDTree(P_[rand]).query(P_[genutzt])
                innen = genutzt[d_rand > 0.04 / s]
            else:
                innen = genutzt
            if not len(innen):
                continue
            d_, nr_ = cKDTree(P_[innen]).query(H_k, distance_upper_bound=0.03 / s)
            ok_ = np.isfinite(d_)
            vor_ = np.zeros(len(H_k), bool)
            vor_[ok_] = np.einsum("ij,ij->i", P_[innen[nr_[ok_]]] - H_k[ok_], n_k[ok_]) > 0
            weg_k |= ok_ & vor_ & ~frei_k
        haut_bedeckt = sorted(set(haut_bedeckt) | {int(koerper_ids[i]) for i in np.flatnonzero(weg_k)})
    if verdeckungs_daten and eintraege:
        # Verdeckung mit allen Lagen in ihrer endgültigen Lage (ohne die Flächen, die unter einer äußeren entfallen)
        sichtbar = [um(np.asarray(l_))[~np.asarray(b_, bool)] if b_ is not None else um(np.asarray(l_))
                    for l_, b_ in zip(lagen, lagen_bedeckt)]
        verdeckungs_daten[0] = verdeckungs_gitter([V[koerper_ids]] + sichtbar)
    for eintrag, ecken_lage, bedeckt_lage in zip(eintraege, lagen, lagen_bedeckt):
        mh_pfad, *rest = eintrag.split("|")
        stoff = rest[0] if rest else ""
        ton_hex = rest[1] if len(rest) > 1 else "ffffff"
        rolle = rest[2] if len(rest) > 2 else ""
        ersatzbild = rest[3] if len(rest) > 3 else ""    # anderes Farbbild im Ordner des Stücks (umgefärbt)
        mhclo = Path(mh_pfad)
        kopf_mh = {}
        for z in open(mhclo, encoding="utf-8", errors="replace"):
            t_ = z.split()
            if t_ and t_[0] in ("material", "name"):
                kopf_mh[t_[0]] = " ".join(t_[1:])
        mm = lies_material(mhclo.parent / kopf_mh["material"]) if "material" in kopf_mh else {}
        stamm = mhclo.stem.lower()
        def mh_bild(schl, endung):
            q = ersatzbild if schl == "diffuseTexture" and ersatzbild else mm.get(schl)
            if not q or not (mhclo.parent / q).exists():
                return None
            return bild(mhclo.parent / q, f"{stamm}_{endung}.png", 2048)
        alpha_k = "MASK" if mm.get("transparent", "False").lower() == "true" else None
        obj_k = mhclo.parent / next(z.split()[1] for z in open(mhclo, encoding="utf-8", errors="replace")
                                    if z.startswith("obj_file"))
        # Stücke mit Stoffdicke (zwei Schalen, Normalen nach außen) einseitig zeichnen: beidseitig flimmerte die
        # Rückseite der äußeren Schale mit der nur Millimeter dahinter liegenden inneren (dunkle Flecken auf Abstand)
        doppelt_k = alpha_k is not None or not geschlossene_schale(obj_k)
        if stoff in STOFFE:
            farbe_k, normal_k = backe_stoff(obj_k, s, mhclo.parent / mm["normalmapTexture"]
                                            if mm.get("normalmapTexture") else None,
                                            REPO / "modelle" / "figuren" / "menschen" / "stoffe" / STOFFE[stoff],
                                            ziel, stamm)
            ton = tuple(int(ton_hex[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
            ton_lin = tuple(c ** 2.2 for c in ton) + (1.0,)     # glTF-Farbfaktoren sind linear
            # Materialname: die Rolle (Kittel, Beinlinge, Schuerze …), damit das Spiel Farbe je Figur und Faserglanz
            # wie bei den gebauten Stücken wählt; "gebacken": der Stoff liegt schon in wahrer Größe in der Textur
            m_k = gl.material(rolle or f"Kleid_{stoff}_{stamm}", farbe_k, ton_lin,
                              # getragenes, ungefettetes Leder (Schuhe des Mönchs, Lederbahn des Schmieds): matt wie die
                              # fertigen Stiefel (0,9); mit 0,7 glänzte es wie Kunststoff (Mängelliste, 18.12.2026)
                              rau=0.85 if stoff == "leder" else 0.95, doppelt=doppelt_k, normal_uri=normal_k, alpha=alpha_k)
            gl.g["materials"][m_k]["extras"] = {"gebacken": True}
        else:
            # fertiges Stück mit eigenen Bildern; eine Farbe außer ffffff tönt das Bild (Faktor, linear)
            ton_e = tuple((int(ton_hex[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)) + (1.0,)
            m_k = gl.material(f"Kleid_{stamm}", mh_bild("diffuseTexture", "farbe"), ton_e, rau=0.9, doppelt=doppelt_k,
                              normal_uri=mh_bild("normalmapTexture", "normal"), alpha=alpha_k)
        proxy(mhclo, f"Kleid_{stamm}", m_k, ecken_lage, bedeckt_lage,
              # Mantel und lange Jacke hängen wie ein Rock über beide Beine (rissen sonst im Sitzen dazwischen auf)
              rock=any(w in stamm for w in ROCK_WOERTER),
              haut_gew=rolle in ("Hemd", "Kittel"),
              # Gebrauchsspuren auch auf fertigen Stücken mit eigenen Bildern (Saumdreck, Flecken; 18.12.2026)
              abnutzung="leder" if stoff == "leder" or any(w in stamm for w in ("boot", "shoe")) else "stoff")
    # Strümpfe unter Rock und Kleid (Frauen): Wollstrümpfe bis über das Knie gehören um 1750 zur Kleidung jeder Frau.
    # Beim Knien liegt der Unterschenkel des hinteren Beins waagrecht am Boden; der Rock fällt seitlich flach daneben
    # und gab das nackte Schienbein frei (X2, 18.12.2026). Aus der Hilfsfläche Strumpfhose von der Stiefelkante (4 cm
    # hinein) bis 10 cm über das Knie; im Stiefel liegt der Strumpf auf der Haut (die dort ausgeblendet ist).
    if w and any(any(wort in Path(x.split("|")[0]).stem.lower() for wort in ("skirt", "dress")) for x in eintraege):
        haupt_s = lambda i: alle[ecken_jw[i][0][int(np.argmax(ecken_jw[i][1]))]]
        knie_s = 0.5 * (MHP["calf_l"][1] + MHP["calf_r"][1])
        stiefel_oben = {}
        for eintrag_b, lage_b in zip(eintraege, lagen):
            if any(wort in Path(eintrag_b.split("|")[0]).stem.lower() for wort in ("boot", "shoe")) and len(lage_b):
                P_b = um(np.asarray(lage_b, np.float64))
                for seite_ in (-1.0, 1.0):
                    auf_seite = P_b[:, 0] * seite_ > 0
                    if auf_seite.any():
                        stiefel_oben[seite_] = max(stiefel_oben.get(seite_, -np.inf), float(P_b[auf_seite, 1].max()))
        kante = lambda i: stiefel_oben.get(1.0 if V[i][0] > 0 else -1.0, SCHUH_RAND)
        def im_strumpf(i):
            return haupt_s(i).startswith(("thigh", "calf", "foot")) and kante(i) - 0.04 < V[i][1] < knie_s + 0.10
        sel_s = [e for g_, e, _ in flaechen if g_ == "helper-tights" and all(im_strumpf(i) for i in e)]
        if sel_s:
            ids_s = sorted({i for e in sel_s for i in e})
            n_s = normalen(V, np.array(dreiecke(sel_s)))
            lage_s = V.copy()
            for i in ids_s:
                # über der Stiefelkante 3 mm außen, darunter auf die Haut gezogen (sonst stäche er durch das Leder)
                t_ = min(max((V[i][1] - (kante(i) - 0.015)) / 0.02, 0.0), 1.0)
                lage_s[i] += n_s[i] * (-0.004 + 0.007 * t_)
            stoffe_s = REPO / "modelle" / "figuren" / "menschen" / "stoffe"
            lade_stoffe(stoffe_s)
            m_strumpf = gl.material("Struempfe", "../stoffe/beinlinge_farbe.jpg", (0.26, 0.24, 0.22, 1.0), rau=0.95,
                                    normal_uri="../stoffe/beinlinge_normal.jpg", rau_uri="../stoffe/beinlinge_rau.jpg")
            pos, nor, tex, jw, tri = zerlege_kasten(lage_s, n_s, sel_s, ecken_jw, 3.0)
            teil("Struempfe", pos, tex, jw, tri, m_strumpf, nor, "stoff")
            # Haut darunter ausblenden, bis 3 cm unter den oberen Rand (der Rand bleibt dicht)
            haut_bedeckt = sorted(set(haut_bedeckt) | {
                int(i) for i in koerper_ids if haupt_s(i).startswith(("thigh", "calf", "foot"))
                and kante(i) - 0.04 < V[i][1] < knie_s + 0.07})

    gl.schreibe(ziel / f"{name}.gltf")
    info = {"quelle": "MakeHuman 1.x (CC0)", "geschlecht": geschlecht, "alter": alter, "muskeln": muskeln,
            "gewicht": gewicht, "groesse": groesse, "haut": haut, "haare": haare, "massstab": round(float(s), 9), "arm_ab": round(float(arm_ab), 4),
            "hoehe_m": round(float((v[koerper_ids, 1].max() - boden) * s), 3), "haut_merkmale": haut_info,
            "kleidung": kleidung, "ueber": ueber, "bart": bart_art, "panzer": opt.get("panzer", ""),
            "straehnen": straehnen_info, "haut_bedeckt": haut_bedeckt}
    (ziel / "mensch.json").write_text(json.dumps(info, indent=1))
    print("gebaut:", name, info)


if __name__ == "__main__":
    main()
