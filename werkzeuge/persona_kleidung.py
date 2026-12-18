"""Kleidung für den Figurenbaukasten (PERSONA): Kleidungssätze als Anhänge, die jeder Körperform folgen.

Jeder Satz wird mit werkzeuge/mensch_bauen.py auf einem neutralen Körper gebaut (Mann oder Frau, 25 Jahre, alles
mittel; Haar, Bart und Flicken weggelassen). Danach hängt jede Ecke jedes Kleidungsstücks an der nächsten Stelle der
Haut oder der Hilfsflächen von MakeHuman (Strumpfhose, Rock): drei Ecken mit Gewichten und ein Versatz, der wie bei
MakeHuman-Kleidung nach Körpermaßen skaliert wird. Die Knochengewichte bleiben die des Bauskripts, auch die der
Zusatzknochen (Ketten für Rock, Schürzen, Wappenrock, Umhang); deren Lage hängt ebenso am Körper.

Schreibt nach modelle/figuren/persona/:
  kleidung.bin.gz   Anhänge (Fassung 3: eigene Knochengewichte, Farben je Ecke, Zusatzknochen, verdeckte Haut)
  kleidung.json     je Stück: Satz, Material (Name, Farbe, Texturen, Rauheit, Durchsicht, beidseitig)

Aufruf aus dem Projektordner:  python3 werkzeuge/persona_kleidung.py MH_DATA SYSTEM_ASSETS
"""
import gzip, json, shutil, struct, subprocess, sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os  # noqa: E402
os.environ["PERSONA_TEILKNOCHEN"] = "1"     # Teilknochen an Schulter und Armen (mensch_bauen.TEILE)
import mensch_bauen as mb  # noqa: E402
from persona_daten import schreibe_text  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona"
MENSCHEN = REPO / "modelle" / "figuren" / "menschen"
NEUTRAL = "alter=25 muskeln=0.5 gewicht=0.5 groesse=0.5 haare=keine flicken=0 straehnen=0"
MHK = REPO / "werkzeuge" / "mhkleidung"
# Skinning der Standhaltung je Geschlecht (werkzeuge/stand_ausgabe.gd mit Satz "-"): Waffenrock und Umhang werden in
# dieser Haltung gefallen (mensch_bauen.py, Option stand). Neu schreiben, wenn sich Körper, Skelett oder die
# Präsentationshaltung ändern.
STAND = REPO / "werkzeuge" / "persona_stand"


def mhkleid(*stuecke):
    """Option mhkleid für mensch_bauen.py: je Stück (Ordner in werkzeuge/mhkleidung, Stoff, Farbe, Rolle[, Farbbild]),
    von innen nach außen (Lagen, mensch_bauen.lege_lagen). Das Farbbild ersetzt das der .mhmat (umgefärbte Fassung im
    selben Ordner, werkzeuge/umfaerben.py)."""
    teile = []
    for ordner, stoff, farbe, rolle, *bild in stuecke:
        mhclo = next((MHK / ordner).glob("*.mhclo"))
        teile.append(f"{mhclo}|{stoff}|{farbe}|{rolle}" + (f"|{bild[0]}" if bild else ""))
    return "kleidung=keine mhkleid=" + ",".join(teile)


# Kleidungsstücke: werkzeuge/mhkleidung (Herkunft und Lizenz in QUELLEN.md)
WACHE = mhkleid(("stiefel_wickel", "", "ffffff", ""), ("hose_wickel", "", "ffffff", ""), ("tunika_kette", "", "ffffff", ""))
# Übrige Leute (Rückmeldung 18.12.2026, nach der Wache): fertige Community-Stücke mit ihren eigenen Bildern statt
# einfacher Schnitte mit gebackenem Stoff. Wo die Vorlage ein unpassendes Druckmuster trägt (Blümchenrock, Schürze),
# nur der fertige Schnitt mit eigenem Wolle- oder Leinenbild. Eine Farbe außer ffffff tönt das eigene Bild.
HOSE = ("hose", "", "b29a78", "")     # graue Wollhose, bräunlich getönt
KITTEL = ("kittel_stick", "", "e0d4bc", "")       # dunkler Wollkittel mit gesticktem Kragen, leicht getönt
HEMD = ("hemd", "leinen", "c4b9a2", "Hemd")       # schlichtes Leinenhemd (Schnitt mit eigenem Leinenbild)
# unter dem Amtsrock: der Stickkittel hat einen offenen Ausschnitt (man sah Brust im Revers), der hochgeschlossene
# Wollpullover in hellem Naturton schließt ihn
PULLOVER_HELL = ("pullover", "", "d8cfbf", "")
STIEFEL_KURZ = ("stiefel_kurz_m", "", "ffffff", "")
STIEFEL_STULPE = ("stiefel_stulpe", "", "ffffff", "")
# Unterschiedliche Kittel je Beruf (Rückmeldung 18.12.2026): Knecht und Bauer im Stickkittel, Schmied im Leinenhemd
# unter der Lederschürze (die Schnürung vorn hat Lücken, allein getragen sah man Haut), Koch in heller Leinentunika mit
# brauner Borte, Fischer im ungefärbten Wollpullover; Männer ohne Beruf nach dem Namen im Stickkittel oder im braunen
# Wollpullover (figur.gd, _persona_satz). Frauen: das Kleid in gedämpftem Braun oder Blau (nach dem Namen), das kräftig rote nur für
# Frauen mit gehobenem Amt (Verwalterin, Hüterin, Werkmeisterin …; Rückmeldung: „Die rote Farbe ist schon krass“).
KLEID = ("kleid_lang", "", "ffffff", "")
SAETZE = {
    "kittel": "geschlecht=1 " + mhkleid(STIEFEL_STULPE, HOSE, KITTEL),
    "kittel_pullover": "geschlecht=1 " + mhkleid(STIEFEL_KURZ, ("hose", "", "8f8576", ""), ("pullover", "", "a88664", "")),
    "fischer": "geschlecht=1 " + mhkleid(STIEFEL_STULPE, ("hose", "", "8f8576", ""), ("pullover", "", "ffffff", "")),
    "kleid": "geschlecht=0 " + mhkleid(("stiefel_w", "", "ffffff", ""), KLEID[:4] + ("kleid_braun.png",)),
    "kleid_blau": "geschlecht=0 " + mhkleid(("stiefel_w", "", "ffffff", ""), KLEID[:4] + ("kleid_blau.png",)),
    "kleid_rot": "geschlecht=0 " + mhkleid(("stiefel_w", "", "ffffff", ""), KLEID[:4] + ("kleid_rot.png",)),
    "schmied": "geschlecht=1 " + mhkleid(STIEFEL_KURZ, HOSE, HEMD, ("schuerze_m", "leder", "7a5a3c", "Lederbahn")),
    "koch": "geschlecht=1 " + mhkleid(STIEFEL_KURZ, HOSE, ("tunika_hell", "", "eee4d0", "", "tunika_borte.png"),
                                     ("schuerze_m", "leinen", "ddd5c0", "Schuerze")),
    # Unter der Schürze das schlichte Leinenhemd: Schnürung und Rüschen der fertigen Bluse stachen durch den Latz;
    # die Damenstiefelchen (für Absätze geformt) knickten am flachen Fuß ein, daher die Mittelalterstiefel.
    "magd": "geschlecht=0 " + mhkleid(("stiefel_w", "", "ffffff", ""), HEMD,
                                     ("rock", "wolle", "8a7a64", "Beinlinge"),
                                     ("schuerze_w", "leinen", "ddd5c0", "Schuerze")),   # Kopftuch: figur.gd
    # Burgwache (Rückmeldung 18.12.2026, Richtung Burgenwelt statt streng 1750): fertige Community-Stücke mit ihren
    # eigenen Bildern (Tunika mit Kettenbrust, Wickelhose, Stiefel), nur gehäutet, keine Stoffsimulation. Vorher
    # selbst gebaut aus Wappenrock, Kettenhemd und Umhang mit Laufzeitstoff („sieht immer noch komplett komisch aus“).
    # Gehobene Männer (Rückmeldung 18.12.2026: „Gehobene Männerkleidung“). Der Orden kennt keinen Adel; der bessere
    # Rock steht für das Amt: Zollherr, Kaufmann, Haushofmeister, Ratsherr tragen den langen Gürtelmantel (weiß in der
    # Vorlage, dunkel umgefärbt) über Wollpullover und Hose, der Komtur die Kettenbrust mit Ordenswappen unter einer langen
    # offenen schwarzen Jacke.
    "amtsrock": "geschlecht=1 " + mhkleid(STIEFEL_STULPE, HOSE, PULLOVER_HELL, ("mantel_lang", "", "ffffff", "", "mantel_blau.png")),
    "amtsrock_braun": "geschlecht=1 " + mhkleid(STIEFEL_STULPE, HOSE, PULLOVER_HELL,
                                                ("mantel_lang", "", "ffffff", "", "mantel_braun.png")),
    "komtur": "geschlecht=1 " + mhkleid(("stiefel_wickel", "", "ffffff", ""), ("hose_wickel", "", "ffffff", ""),
                                        ("tunika_kette", "", "ffffff", ""),
                                        ("mantel_offen", "", "ffffff", "", "mantel_schwarz.png")),
    "wache": "geschlecht=1 " + WACHE,
    "wache_frau": "geschlecht=0 " + WACHE,
    # unter der Kutte dunkle Wollhosen (Beinkleider): wo die Kutte beim Sitzen und Knien zwischen den Beinen aufging,
    # sah man nackte Schenkel (18.12.2026)
    "moench": "geschlecht=1 " + mhkleid(("schuhe_m", "leder", "4a3426", "Schuhleder"), ("hose", "", "6e665a", ""),
                                        ("kutte", "", "ffffff", ""),
                                       ("kapuze", "", "ffffff", "")),
    # Zweite Lage (Musterecke Menschen): Gugel über dem Kittel; aus dem Bau nur das Stück "Gugel" (NUR), die Figur
    # trägt es zusätzlich zu ihrem Satz
    "gugel": "geschlecht=1 kleidung=kittel gugel=1 kittelfarbe=0.42,0.34,0.24 gugelfarbe=0.3,0.24,0.17",
    # Bärte (bis zu den Bärten aus Strähnen, Figurenbaukasten Schritt 3): die bisherigen Bartschichten
    "bart_voll": "geschlecht=1 kleidung=keine bart_art=voll",
    "bart_kurz": "geschlecht=1 kleidung=keine bart_art=kurz",
}
NUR = {"gugel": ("Gugel",)}     # Sätze, aus deren Bau nur diese Stücke übernommen werden (ohne verdeckte Haut)
KOERPERTEILE = ("Koerper", "Augen", "Brauen", "Wimpern", "Haare", "Bart", "Haarkarten", "Bartkarten")
# Bezugsmaße wie MakeHuman-Kleidung (Breite, Höhe, Tiefe des Körpers)
MASSE = {"x": (5399, 11998, 0), "y": (791, 881, 1), "z": (962, 5320, 2)}


def lies_gltf(datei):
    g = json.loads(datei.read_text())
    roh = (datei.parent / g["buffers"][0]["uri"]).read_bytes()

    def acc(i):
        a = g["accessors"][i]
        bv = g["bufferViews"][a["bufferView"]]
        typ = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a["componentType"]]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(roh, typ, a["count"] * n, off).reshape(a["count"], n) if n > 1 else \
            np.frombuffer(roh, typ, a["count"], off)
    return g, acc


def naechster_punkt_dreieck(p, a, b, c):
    """Nächster Punkt auf dem Dreieck abc zu p und seine baryzentrischen Gewichte (Ericson, Real-Time Collision Detection)."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0:
        return a, (1.0, 0.0, 0.0)
    bp = p - b
    d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3:
        return b, (0.0, 1.0, 0.0)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3)
        return a + ab * v, (1 - v, v, 0.0)
    cp = p - c
    d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6:
        return c, (0.0, 0.0, 1.0)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6)
        return a + ac * w, (1 - w, 0.0, w)
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        return b + (c - b) * w, (0.0, 1 - w, w)
    den = 1.0 / (va + vb + vc)
    v, w = vb * den, vc * den
    return a + ab * v + ac * w, (1 - v - w, v, w)


class Flaeche:
    """Haut und Hilfsflächen eines neutralen Körpers (Meter) zum Befestigen. haut: Maske der Dreiecke der Haut. Eine
    Ecke wird an die Haut gebunden, solange die Haut höchstens VORZUG_HAUT weiter weg ist als die nächste Hilfsfläche
    (Strumpfhose, Rock): Die Hilfsflächen folgen der Form nur grob; die Weste hing an der Taille ganz an ihnen und
    blieb beim dicken Mann am Rücken zurück (M5, 15.12.2026). Rocksäume und Schritt (weit weg von der Haut) bleiben an
    den Hilfsflächen."""
    VORZUG_HAUT = 0.03

    def __init__(self, V, tri, haut=None):
        self.V, self.tri = V, tri
        self.mitte = V[tri].mean(1)
        self.baum = cKDTree(self.mitte)
        self.haut_t = np.flatnonzero(haut) if haut is not None else None
        self.baum_haut = cKDTree(self.mitte[self.haut_t]) if self.haut_t is not None and len(self.haut_t) else None

    def _naechst(self, p, kand):
        beste = (1e9, None, None, None)
        for t in kand:
            q, w = naechster_punkt_dreieck(p, *self.V[self.tri[t]])
            d = float(np.linalg.norm(p - q))
            if d < beste[0]:
                beste = (d, t, w, q)
        return beste

    def binde(self, p):
        _, kand = self.baum.query(p, k=12)
        beste = self._naechst(p, kand)
        if self.baum_haut is not None:
            _, kand_h = self.baum_haut.query(p, k=12)
            haut_b = self._naechst(p, self.haut_t[np.atleast_1d(kand_h)])
            if haut_b[0] <= beste[0] + self.VORZUG_HAUT:
                beste = haut_b
        _, t, w, q = beste
        return self.tri[t], w, p - q


def main():
    mh, sysa = Path(sys.argv[1]), Path(sys.argv[2])
    v, vt, flaechen = mb.lies_obj(mh / "3dobjs" / "base.obj")
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    qnamen, qeltern, qwelt = mb.lies_quaternius()
    gruppen = ("body", "helper-tights", "helper-skirt")
    tri_all = np.array(mb.dreiecke([e for g, e, _ in flaechen if g in gruppen]))
    tri_haut = np.concatenate([np.full(len(mb.dreiecke([e])), g == "body", bool)
                               for g, e, _ in flaechen if g in gruppen])
    koerper_ids = sorted({i for g, e, _ in flaechen if g == "body" for i in e})
    # Armflächen: Der Umhang hängt vom Rumpf; an den Arm der A-Haltung gebunden, verschoben sich seine Seiten mit der
    # Armdicke anderer Körper zu eckigen Stufen (Wache, 16.12.2026). Ecken mit überwiegend Armgewicht (Oberarm abwärts).
    gw_mh = json.loads((mh / "rigs" / "default_weights.mhw").read_text())["weights"]
    arm_w = np.zeros(len(v))
    for kn, liste in gw_mh.items():
        if kn.startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal")):
            for i, w in liste:
                arm_w[i] += w
    tri_rumpf = ~(arm_w[tri_all] > 0.5).any(1)
    stuecke, info = [], {}
    verdeckt = {}   # Stück → Ecken des Grundkörpers, deren Haut es verdeckt
    probe = []      # Vergleichswerte: Ecken und Kettenknochen auf dem neutralen Körper
    # nur einige Sätze (zum Ausprobieren; die Datei enthält dann nur diese): PERSONA_SAETZE=wache,wache_frau
    auswahl = [x for x in os.environ.get("PERSONA_SAETZE", "").split(",") if x]
    for satz, opt in SAETZE.items():
        if auswahl and satz not in auswahl:
            continue
        name = f"_persona_{satz}"
        stand = STAND / ("stand_m.json" if float(opt.split("geschlecht=")[1].split()[0]) >= 0.5 else "stand_w.json")
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("mensch_bauen.py")), str(mh), str(sysa), name] +
                           (NEUTRAL + (" " if "bart_art" in opt else " bart_art=keiner ") + opt).split() +
                           ([f"stand={stand}"] if stand.exists() else []),
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(satz, "FEHLER", r.stderr[-600:])
            continue
        ordner = MENSCHEN / name
        g, acc = lies_gltf(ordner / f"{name}.gltf")
        mensch = json.loads((ordner / "mensch.json").read_text())
        # neutraler Körper wie im Bauskript (Meter): Boden, Maßstab
        geschl = float(opt.split("geschlecht=")[1].split()[0])
        vv, _, _ = mb.baue_koerper(mh, geschl, 25, 0.5, 0.5, 0.5)
        boden = vv[koerper_ids, 1].min()
        s = float(mensch["massstab"])     # volle Genauigkeit (gerundet lagen die Proben 0.3 mm daneben)
        Vm = (vv + np.array([0.0, -boden, 0.0])) * s
        flaeche = Flaeche(Vm, tri_all, tri_haut)
        flaeche_rumpf = Flaeche(Vm, tri_all[tri_rumpf], tri_haut[tri_rumpf])
        masse = {k: abs(vv[a][ax] - vv[b][ax]) for k, (a, b, ax) in MASSE.items()}
        # Knochen der Haut: Namen und Bindungen (Zusatzknochen: Ketten)
        sk = g["skins"][0]
        gelenk_namen = [g["nodes"][j]["name"] for j in sk["joints"]]
        gelenk_idx = {n: i for i, n in enumerate(gelenk_namen)}
        ibm = acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(np.float64)
        eltern = {}
        for j in sk["joints"]:
            for c in g["nodes"][j].get("children", []):
                eltern[g["nodes"][c]["name"]] = g["nodes"][j]["name"]
        zusatz = [n for n in gelenk_namen if n not in qnamen]
        zusatz_daten = []
        for n in zusatz:
            b = np.linalg.inv(ibm[gelenk_namen.index(n)])
            idx, w, off = (flaeche_rumpf if n.startswith("umhang") else flaeche).binde(b[:3, 3])
            zusatz_daten.append((n, eltern.get(n, "pelvis"), b[:3, :3], idx, w, off / s))

        def knochen_tabelle(joints, gewichte):
            """Knochen eines Stücks (lokale Tabelle) und seine Ketten samt Eltern (bis zu den Hauptknochen)."""
            benutzt = sorted({int(j) for jj, ww in zip(joints, gewichte) for j, x in zip(jj, ww) if x > 0})
            tabelle = [gelenk_namen[j] for j in benutzt]
            lokal = {j: i for i, j in enumerate(benutzt)}
            ketten = [z for z in zusatz_daten if z[0] in tabelle]
            namen_k = {z[0] for z in ketten}
            for z in zusatz_daten:
                if z[0] not in namen_k and any(k[1] == z[0] for k in ketten):
                    ketten.append(z)
                    namen_k.add(z[0])
            ketten.sort(key=lambda z: zusatz.index(z[0]))
            return tabelle, lokal, ketten
        for mi, m in enumerate(g["meshes"]):
            teil = m["name"]
            if satz.startswith("bart"):
                if not teil.startswith("Bart"):
                    continue
            elif teil.startswith(KOERPERTEILE):
                continue
            if satz in NUR and teil.removesuffix("_fern") not in NUR[satz]:
                continue
            prim = m["primitives"][0]
            at = prim["attributes"]
            pos = acc(at["POSITION"]).astype(np.float64)
            uv = acc(at["TEXCOORD_0"]).astype(np.float64)
            joints = acc(at["JOINTS_0"]).astype(np.int64)
            gewichte = acc(at["WEIGHTS_0"]).astype(np.float64)
            farben = acc(at["COLOR_0"]).astype(np.float64) if "COLOR_0" in at else None
            tri = acc(prim["indices"]).astype(np.int64).reshape(-1, 3)
            if not satz.startswith("bart") and "hood" not in teil.lower() and "Head" in gelenk_namen \
                    and "neck_01" in gelenk_namen:
                # Kragen und Ausschnitt erben von der Halshaut Gewichte am Kopfknochen; der Blick dreht den Kopf (bis
                # 140°), und der Kragen drehte mit (Rückmeldung 12.12.2026). Kleidung folgt dem Hals, nicht dem Kopf
                # (die Kapuze der Kutte sitzt auf dem Kopf und bleibt dort).
                kopf_j, hals_j = gelenk_namen.index("Head"), gelenk_namen.index("neck_01")
                joints, gewichte = joints.copy(), gewichte.copy()
                for e_ in np.nonzero(((joints == kopf_j) & (gewichte > 0)).any(1))[0]:
                    d_ = {}
                    for j_, w_ in zip(joints[e_], gewichte[e_]):
                        if w_ > 0:
                            j_ = hals_j if j_ == kopf_j else int(j_)
                            d_[j_] = d_.get(j_, 0.0) + w_
                    k_ = sorted(d_.items(), key=lambda kv: -kv[1])[:4]
                    joints[e_] = [j_ for j_, _ in k_] + [0] * (4 - len(k_))
                    gewichte[e_] = [w_ for _, w_ in k_] + [0.0] * (4 - len(k_))
            # Ecken an gleicher Stelle (Nähte der Texturkoordinaten, Kastenprojektion) sind eine Ecke des Anhangs:
            # Der Kern rechnet die Normalen je Ecke des Anhangs; getrennt ergäben die Nähte eckige Schattierungsfelder
            _, eindeutig, quelle = np.unique(np.round(pos / 1e-6).astype(np.int64), axis=0, return_index=True,
                                              return_inverse=True)
            quelle = quelle.ravel()
            fl_ = flaeche_rumpf if teil.removesuffix("_fern") == "Umhang" else flaeche
            bindung = [fl_.binde(pos[i]) for i in eindeutig]
            tabelle, lokal, ketten = knochen_tabelle(joints, gewichte)
            schluessel = f"kleidung/{satz}/{teil}"
            # Vergleichswerte für den Test von PERSONA (Engine): drei Ecken je Stück, dazu die Kettenknochen
            if not teil.endswith("_fern"):
                for i in (0, len(pos) // 3, len(pos) - 1):
                    probe.append("K %s %s %d %.9g %.9g %.9g" % (geschl, schluessel, i, *pos[i]))
                for z in ketten[:3]:
                    b = np.linalg.inv(ibm[gelenk_namen.index(z[0])])
                    probe.append("Z %s %s %s %.9g %.9g %.9g" % (geschl, schluessel, z[0], *b[:3, 3]))
            stuecke.append((schluessel, pos, uv, joints, gewichte, farben, tri, bindung, tabelle, lokal, ketten, s, masse, quelle))
            mat = g["materials"][prim["material"]] if "material" in prim else {}
            pbr = mat.get("pbrMetallicRoughness", {})

            def tex(eintrag):
                if not eintrag:
                    return ""
                uri = g["images"][g["textures"][eintrag["index"]]["source"]]["uri"]
                ziel_p = (ordner / uri).resolve()
                if ziel_p.parent == ordner.resolve():          # Textur nur dieses Bauten: mitnehmen
                    # gebackener Stoff (MakeHuman-Stücke) hängt nur am Stück, nicht am Satz: einmal für alle Sätze
                    neu = ZIEL / "kleidung" / (ziel_p.name if "_stoff_" in ziel_p.name else f"{satz}_{ziel_p.name}")
                    neu.parent.mkdir(exist_ok=True)
                    shutil.copy(ziel_p, neu)
                    return "res://" + str(neu.relative_to(REPO))
                return "res://" + str(ziel_p.relative_to(REPO))
            info[schluessel] = {
                "satz": satz, "teil": teil, "material": mat.get("name", ""),
                "farbe": pbr.get("baseColorFactor", [1, 1, 1, 1]), "rauheit": pbr.get("roughnessFactor", 0.9),
                "metall": pbr.get("metallicFactor", 0.0), "textur": tex(pbr.get("baseColorTexture")),
                "normal": tex(mat.get("normalTexture")), "rau_textur": tex(pbr.get("metallicRoughnessTexture")),
                "alpha": mat.get("alphaMode", "OPAQUE"), "beidseitig": mat.get("doubleSided", False),
                "fern": teil.endswith("_fern"), "verschleiss": farben is not None,
                "gebacken": bool(mat.get("extras", {}).get("gebacken", False)),
                # Abspreizen der Arme im Stand, mit dem das Stück gefallen ist (mensch_bauen.arme_abspreizen); PulseStand
                # stellt die Figur ebenso (PersonaBau.baue, Profil arm_ab); Zusatzstücke (NUR) tragen nichts dazu bei
                "arm_ab": 0.0 if satz in NUR else float(mensch.get("arm_ab", 0.0)),
            }
        # Lagen gemeinsam binden: Eine Ecke eines inneren Stücks, neben der bis 2 cm entfernt ein äußeres Stück liegt,
        # hängt an denselben Hautpunkten wie die nächste Ecke des äußeren Stücks (mit ihrem Abstand zu ihr). Sonst hängt
        # z. B. der Kragen des Hemds am Hals, die Weste darüber an der Schulter, und auf einem anderen Körper (dickerer
        # Hals, andere Schultern) verschieben sie sich gegeneinander: das Hemd stach in Fetzen durch (11.12.2026).
        if "mhkleid=" in opt:
            # Schürzen hängen lose (ihre Träger lägen sonst als Bindung im Hemd und zerrissen es), Schuhe sind keine Lage
            ordnung = [Path(x.split("|")[0]).stem.lower() for x in opt.split("mhkleid=")[1].split()[0].split(",")
                       if x.split("|")[-1] not in ("Schuerze", "Lederbahn", "Schuhleder")]
            nach_name = {st[0]: k for k, st in enumerate(stuecke) if st[0].startswith(f"kleidung/{satz}/")}

            def eckpunkte(k):
                st = stuecke[k]
                vertreter = np.zeros(len(st[7]), np.int64)
                vertreter[st[13]] = np.arange(len(st[1]))
                return st[1][vertreter]

            def angleichen(ki, andere):
                """Ecken von Stück ki übernehmen Bindung und Gewichte der nächsten Ecke der Stücke andere."""
                q = np.concatenate([eckpunkte(k) for k in andere])
                herkunft = [(k, u) for k in andere for u in range(len(stuecke[k][7]))]
                p_i = eckpunkte(ki)
                d, nr = cKDTree(q).query(p_i, distance_upper_bound=0.04)
                st = stuecke[ki]
                bindung_i = st[7]
                vertreter = np.zeros(len(st[7]), np.int64)
                vertreter[st[13]] = np.arange(len(st[1]))
                haupt = [gelenk_namen[int(st[3][e][int(np.argmax(st[4][e]))])] for e in vertreter]
                joints_i, gew_i = st[3].copy(), st[4].copy()
                for u in np.flatnonzero(np.isfinite(d)):
                    # nicht an den Armen: Ärmel neben dem Armloch der Weste bleiben am Arm
                    if haupt[u].startswith(("upperarm", "lowerarm", "hand", "foot", "ball")):
                        continue
                    k, uo = herkunft[nr[u]]
                    if d[u] < 0.02:
                        idx_o, w_o, off_o = stuecke[k][7][uo]
                        bindung_i[u] = (idx_o, w_o, off_o + (p_i[u] - q[nr[u]]))
                    # auch die Gewichte (bis 1.5 cm ganz, bis 4 cm abnehmend gemischt; ein harter Wechsel zerriss das
                    # Hemd neben den Trägern der Schürze): sonst laufen Hemd und Weste an Schulter und Hals
                    # auseinander, sobald die Arme sinken. Nur Hauptknochen, keine Ketten von Rock und Umhang
                    so = stuecke[k]
                    e_o = int(np.flatnonzero(so[13] == uo)[0])
                    if not all(gelenk_namen[int(j)] in qnamen for j, x in zip(so[3][e_o], so[4][e_o]) if x > 0):
                        continue
                    f = float(np.clip((0.04 - d[u]) / 0.025, 0.0, 1.0))
                    f = f * f * (3 - 2 * f)
                    for e in np.flatnonzero(st[13] == u):
                        mix = {}
                        for j, x in zip(joints_i[e], gew_i[e]):
                            if x > 0:
                                mix[int(j)] = mix.get(int(j), 0.0) + (1 - f) * float(x)
                        for j, x in zip(so[3][e_o], so[4][e_o]):
                            if x > 0:
                                mix[int(j)] = mix.get(int(j), 0.0) + f * float(x)
                        beste = sorted(mb.zusammenlegen(mix, gelenk_namen, gelenk_idx).items(), key=lambda kv: -kv[1])[:4]
                        summe = sum(x for _, x in beste) or 1.0
                        joints_i[e] = [j for j, _ in beste] + [0] * (4 - len(beste))
                        gew_i[e] = [x / summe for _, x in beste] + [0.0] * (4 - len(beste))
                tabelle_i, lokal_i, ketten_i = knochen_tabelle(joints_i, gew_i)
                stuecke[ki] = st[:3] + (joints_i, gew_i) + st[5:8] + (tabelle_i, lokal_i, ketten_i) + st[11:]

            # Beinkleider nicht an Rock, Kutte oder Mantel darüber: deren Gewichte hängen hinter der Beinachse zum
            # großen Teil am Becken (mensch_bauen, Rockgewichte); die Hose übernahm sie und riss im Stand und beim
            # Sitzen an Knie und Wade auf, darunter die nackte Haut (Mönch, Amtsrock; 18.12.2026)
            frei = mb.beine_unter_rock(ordnung)
            for fassung in ("", "_fern"):
                folge = [(o_, nach_name[n]) for o_, n in enumerate(f"kleidung/{satz}/Kleid_{x}{fassung}" for x in ordnung)
                         if n in nach_name]
                for a, (oi, ki) in enumerate(folge[:-1]):
                    andere = [k for oj, k in folge[a + 1:] if (oi, oj) not in frei]
                    if andere:
                        angleichen(ki, andere)
        # Haut unter der Kleidung (Fassung 3): die Ecken, die das Bauskript unter dem Stoff weglässt, gehören zum
        # nächsten Stück des Satzes (ohne ferne Fassungen und Stoffquellen; die bekommen die Liste ihres nahen Stücks)
        bedeckt = np.array(mensch.get("haut_bedeckt", []) if satz not in NUR else [], dtype=np.int64)
        eigene = [st for st in stuecke if st[0].startswith(f"kleidung/{satz}/")]
        nah = [st for st in eigene if not st[0].endswith(("_fern", "_voll"))]
        if len(bedeckt) and nah:
            abstaende = np.stack([cKDTree(st[1]).query(Vm[bedeckt])[0] for st in nah])
            wahl = abstaende.argmin(0)
            for k, st in enumerate(nah):
                verdeckt[st[0]] = bedeckt[wahl == k]
            for st in eigene:
                if st[0] not in verdeckt:
                    verdeckt[st[0]] = verdeckt.get(st[0].removesuffix("_fern").removesuffix("_voll"), np.zeros(0, np.int64))
        if not os.environ.get("PERSONA_BEHALTEN"):      # Zwischenstand zum Untersuchen behalten
            shutil.rmtree(ordner)
        print(satz, "ok", len([k for k in info if info[k]["satz"] == satz]), "Stücke,", len(zusatz), "Zusatzknochen")

    def schreibe_bindung(f, idx, w, off_mh):
        f.write(struct.pack("<3I3f3f", *[int(x) for x in idx], *[float(x) for x in w], *[float(x) for x in off_mh]))

    with open(ZIEL / "kleidung.bin", "wb") as f:
        f.write(b"PRSA")
        f.write(struct.pack("<II", 3, len(stuecke)))
        for schl, pos, uv, joints, gewichte, farben, tri, bindung, tabelle, lokal, ketten, s, masse, quelle in stuecke:
            schreibe_text(f, schl)
            f.write(struct.pack("<I", len(bindung)))
            for idx, w, off in bindung:
                schreibe_bindung(f, idx, w, off / s)
            for k in ("x", "y", "z"):
                a, b, _ = MASSE[k]
                f.write(struct.pack("<IIf", a, b, float(masse[k])))
            # Render-Ecken (glTF, nach Texturkoordinaten getrennt) → Ecken des Anhangs
            f.write(struct.pack("<I", len(pos)))
            f.write(quelle.astype("<u4").tobytes())
            f.write(np.column_stack([uv[:, 0], 1.0 - uv[:, 1]]).astype("<f4").tobytes())   # wie OBJ (v nach oben)
            f.write(struct.pack("<I", len(tri)))
            f.write(tri.astype("<u4").tobytes())                                              # Umlauf wie OBJ
            # Fassung 2: eigene Knochen und Gewichte, Farben, Zusatzknochen
            f.write(struct.pack("<I", len(tabelle)))
            for n in tabelle:
                schreibe_text(f, n)
            for jj, ww in zip(joints, gewichte):
                j4 = [lokal.get(int(j), 0) if x > 0 else 0 for j, x in zip(jj, ww)]
                f.write(struct.pack("<4H4f", *j4, *[float(x) for x in ww]))
            f.write(struct.pack("<B", 1 if farben is not None else 0))
            if farben is not None:
                f.write(farben.astype("<f4").tobytes())
            f.write(struct.pack("<I", len(ketten)))
            for n, e, rot, idx, w, off_mh in ketten:
                schreibe_text(f, n)
                schreibe_text(f, e)
                f.write(np.asarray(rot, "<f4").tobytes())
                schreibe_bindung(f, idx, w, off_mh)
            # Fassung 3: Ecken des Grundkörpers, deren Haut dieses Stück verdeckt
            v_ = np.asarray(verdeckt.get(schl, []), dtype="<u4")
            f.write(struct.pack("<I", len(v_)))
            f.write(v_.tobytes())
    roh = (ZIEL / "kleidung.bin").read_bytes()
    (ZIEL / "kleidung.bin.gz").write_bytes(gzip.compress(roh, 9))
    (ZIEL / "kleidung.bin").unlink()
    (ZIEL / "kleidung.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
    (ZIEL / "kleidung_probe.txt").write_text("\n".join(probe) + "\n")
    print(f"{len(stuecke)} Kleidungsstücke, {(ZIEL / 'kleidung.bin.gz').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
