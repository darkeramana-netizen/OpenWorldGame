"""Datenpaket für den Figurenbaukasten (Engine-Modul PERSONA, custodum-engine src/persona) aus MakeHuman (CC0).

Schreibt nach modelle/figuren/persona/:
  koerper.bin.gz  Grundkörper (Ecken in MakeHuman-Maßen, Körperflächen mit UV, Knochengewichte auf das Skelett der
               Quaternius-Figuren zusammengelegt), dazu je Knochen: Eltern, Ruhelage der Quaternius-Figur, Hauptkind
               und wie sein Gelenk aus den Ecken des Körpers folgt (Mittel von Eckengruppen, wie werkzeuge/mensch_bauen.py)
  ziele.bin.gz    alle Ziele (Formänderungen) dünn besetzt: Name, Ecken (16 Bit), Verschiebungen (16 Bit mit Maßstab)
  regler.json  Regler für den Charaktereditor und die Leute im Spiel (aus MakeHumans Reglerdefinitionen) und die
               Makro-Regler (Geschlecht, Alter, Muskeln, Gewicht, Größe, Proportionen, Herkunft, Brust)
  probe.json   Vergleichswerte für den Test des Engine-Moduls: für einige Regler die Ecken und Knochen, gerechnet mit
               werkzeuge/mensch_bauen.py

Aufruf aus dem Projektordner:  python3 werkzeuge/persona_daten.py MH_DATA SYSTEM_ASSETS
MH_DATA: Ordner makehuman/data aus dem MakeHuman-Repository (Grundkörper, targets, rigs, modifiers; alles CC0);
SYSTEM_ASSETS: entpackte MakeHuman-Systemassets (Haare, Brauen, Wimpern, Augen, Häute; CC0).
  anhaenge.bin.gz  Anhänge (Augen, Brauen, Wimpern, Frisuren): je Ecke drei Körperecken, Gewichte, Versatz,
                   Bezugsmaße; Geometrie mit UV; anhaenge.json und anhaenge/ die Materialien
  haeute.json      Hauttexturen je Alter, Geschlecht und Herkunft (haeute/)
"""
import json, struct, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os  # noqa: E402
os.environ["PERSONA_TEILKNOCHEN"] = "1"     # Teilknochen an Schulter und Armen (mensch_bauen.TEILE)
import mensch_bauen as mb  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona"
# Gruppen von Zielen, die der Baukasten nicht braucht (Gesichtsausdrücke kommen später gesondert; Asymmetrie ist ein
# Werkzeug von MakeHuman). Maße (Hals-, Oberarm-, Wadenumfang, Schulterabstand …) und Genitalien sind seit dem
# Menschenmodell nach Vorlagen (M1, 13.12.2026) dabei: ohne sie fehlten Nacken, Trapez und ein vollständiger Körper.
OHNE = ("expression", "asym")
# Knochen, deren Lage aus MakeHuman unverändert bleibt (Rumpf, Hals, Kopf: in A- und T-Haltung gleich)
RUMPF = ("root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head")


def schreibe_text(f, s):
    b = s.encode("utf-8")
    f.write(struct.pack("<H", len(b)))
    f.write(b)


def gelenk_terme(qname, skel, joints_v):
    """Wie das Gelenk eines Quaternius-Knochens aus den Ecken folgt: Liste (Ecke, Gewicht), Versatz, Art (0 linear,
    1 Wurzel: x 0, y Boden, z wie das Becken)."""
    def kopf(b):
        return joints_v[skel["bones"][b]["head"]]

    def schwanz(b):
        return joints_v[skel["bones"][b]["tail"]]
    s = "L" if qname.endswith("_l") else "R"
    basis = qname[:-2] if qname.endswith(("_l", "_r")) else qname
    finger = {"thumb": 1, "index": 2, "middle": 3, "ring": 4, "pinky": 5}
    feste = {"spine_01": "spine04", "spine_02": "spine03", "spine_03": "spine02", "neck_01": "neck01", "Head": "head",
             "clavicle": "clavicle.%s", "upperarm": "upperarm01.%s", "lowerarm": "lowerarm01.%s", "hand": "wrist.%s",
             "thigh": "upperleg01.%s", "calf": "lowerleg01.%s", "foot": "foot.%s"}
    gruppen = []
    versatz = [0.0, 0.0, 0.0]
    art = 0
    if basis in feste:
        gruppen = [(kopf(feste[basis] % s if "%s" in feste[basis] else feste[basis]), 1.0)]
    elif basis == "pelvis":
        gruppen = [(kopf("upperleg01.L"), 0.5), (kopf("upperleg01.R"), 0.5)]
        versatz = [0.0, -0.03, 0.0]
    elif basis == "root":
        gruppen = [(kopf("upperleg01.L"), 0.5), (kopf("upperleg01.R"), 0.5)]
        art = 1
    elif basis == "ball":
        gruppen = [(kopf(f"toe{i}-1.{s}"), 0.2) for i in range(1, 6)]
    elif basis == "ball_leaf":
        gruppen = [(schwanz(f"toe{i}-1.{s}"), 0.2) for i in range(1, 6)]
    else:
        teile = basis.split("_")
        n = int(teile[1])
        fi = finger[teile[0]]
        gruppen = [(kopf(f"finger{fi}-{n}.{s}") if n <= 3 else schwanz(f"finger{fi}-3.{s}"), 1.0)]
    terme = {}
    for ecken, w in gruppen:
        for e in ecken:
            terme[int(e)] = terme.get(int(e), 0.0) + w / len(ecken)
    return sorted(terme.items()), versatz, art


def main():
    mh = Path(sys.argv[1])
    ZIEL.mkdir(parents=True, exist_ok=True)
    v, vt, flaechen = mb.lies_obj(mh / "3dobjs" / "base.obj")
    skel = json.loads((mh / "rigs" / "default.mhskel").read_text())
    joints_v = {n: np.array(ix) for n, ix in skel["joints"].items()}
    mh_eltern = {b: d["parent"] for b, d in skel["bones"].items() if d["parent"]}
    gw = json.loads((mh / "rigs" / "default_weights.mhw").read_text())["weights"]
    qnamen, qeltern, qwelt = mb.lies_quaternius()
    qidx = {n: i for i, n in enumerate(qnamen)}

    # Knochengewichte je Ecke, auf die Quaternius-Knochen zusammengelegt (wie mensch_bauen.py)
    je_ecke = [dict() for _ in range(len(v))]
    for b, liste in gw.items():
        q = mb.mh_zu_q(b, mh_eltern)
        for i, wt in liste:
            je_ecke[i][q] = je_ecke[i].get(q, 0.0) + wt

    def vier(d):
        p = sorted(mb.zusammenlegen(d).items(), key=lambda kv: -kv[1])[:4]
        sm = sum(x for _, x in p) or 1.0
        return [qidx[k] for k, _ in p] + [0] * (4 - len(p)), [x / sm for _, x in p] + [0.0] * (4 - len(p))
    ecken_jw = [vier(d) if d else ([qidx["pelvis"], 0, 0, 0], [1.0, 0, 0, 0]) for d in je_ecke]

    # Körperflächen mit UV: Render-Ecken sind die Paare (Ecke, UV)
    koerper_fl = [(e, t) for g, e, t in flaechen if g == "body"]
    koerper_ids = sorted({i for e, _ in koerper_fl for i in e})
    paare, quelle, uvs, tri = {}, [], [], []
    for ecken, uv in koerper_fl:
        ids = []
        for e, t in zip(ecken, uv):
            k = (e, t)
            if k not in paare:
                paare[k] = len(quelle)
                quelle.append(e)
                uvs.append(vt[t] if t >= 0 else (0.0, 0.0))
            ids.append(paare[k])
        for k in range(1, len(ids) - 1):
            tri.append((ids[0], ids[k], ids[k + 1]))

    kinder = {}
    for n in qnamen:
        if n in qeltern:
            kinder.setdefault(qeltern[n], []).append(n)

    with open(ZIEL / "koerper.bin", "wb") as f:
        f.write(b"PRSK")
        f.write(struct.pack("<I", 1))
        f.write(struct.pack("<I", len(v)))
        f.write(v.astype("<f4").tobytes())
        f.write(struct.pack("<I", len(koerper_ids)))
        f.write(np.array(koerper_ids, "<u4").tobytes())
        f.write(struct.pack("<I", len(quelle)))
        f.write(np.array(quelle, "<u4").tobytes())
        f.write(np.array(uvs, "<f4").tobytes())
        f.write(struct.pack("<I", len(tri)))
        f.write(np.array(tri, "<u4").tobytes())
        for j, w in ecken_jw:
            f.write(struct.pack("<4H", *j))
            f.write(struct.pack("<4f", *w))
        f.write(struct.pack("<I", len(qnamen)))
        f.write(struct.pack("<f", float(qwelt["pelvis"][1, 3] - qwelt["root"][1, 3])))
        for n in qnamen:
            schreibe_text(f, n)
            f.write(struct.pack("<i", qidx[qeltern[n]] if n in qeltern else -1))
            r = qwelt[n][:3, :3] / np.linalg.norm(qwelt[n][:3, :3], axis=0)
            f.write(np.asarray(qwelt[n][:3, 3], "<f4").tobytes())
            f.write(np.asarray(r, "<f4").tobytes())          # zeilenweise
            # Teilknochen: Hauptkind und Gelenk wie ihr Hauptknochen (gleiche Lage und Bindung)
            haupt = mb.teilknochen().get(n, n)
            hk = mb.hauptkind(haupt, kinder)
            f.write(struct.pack("<i", qidx[hk] if hk else -1))
            f.write(struct.pack("<B", 1 if n in RUMPF else 0))
            terme, versatz, art = gelenk_terme(haupt, skel, joints_v)
            f.write(struct.pack("<BI", art, len(terme)))
            for e, w in terme:
                f.write(struct.pack("<If", e, w))
            f.write(struct.pack("<3f", *versatz))
        # Detailstufen des Körpers (Dreieckslisten über denselben Render-Ecken; die Vernetzung ist bei allen Körpern
        # gleich, also einmal für den neutralen Körper): Kantenlänge des Fehlers in Metern → Dreiecke
        import meshoptimizer as mo
        pos_r = (v[quelle] - np.array([0.0, v[koerper_ids, 1].min(), 0.0])) * 0.1      # etwa Meter
        flach = np.array(tri, dtype=np.uint32).ravel()
        stufen = []
        for anteil, fehler in ((0.35, 0.004), (0.12, 0.012), (0.04, 0.03)):
            ziel_n = int(len(flach) * anteil) // 3 * 3
            neu_ = np.zeros(len(flach), dtype=np.uint32)
            n_ = mo.simplify(neu_, flach, np.ascontiguousarray(pos_r.astype(np.float32)), len(flach), len(pos_r), 12, ziel_n, 0.05)
            if n_ >= 3:
                stufen.append((fehler, neu_[:n_]))
        f.write(struct.pack("<I", len(stufen)))
        for fehler, idx in stufen:
            f.write(struct.pack("<fI", fehler, len(idx) // 3))
            f.write(idx.astype("<u4").tobytes())

    # Ziele
    # alle Ecken: auch die Hilfsgeometrie folgt den Zielen (Gelenke, Augen, Wimpern, Haar, Strumpfhose und Rock für die
    # Kleidung)
    namen = []
    with open(ZIEL / "ziele.bin", "wb") as f:
        f.write(b"PRSZ")
        f.write(struct.pack("<I", 2))
        dateien = sorted(p for p in (mh / "targets").rglob("*.target")
                         if p.relative_to(mh / "targets").parts[0] not in OHNE)
        anzahl_pos = f.tell()
        f.write(struct.pack("<I", 0))
        for p in dateien:
            rel = str(p.relative_to(mh / "targets").with_suffix("")).replace("\\", "/")
            i, d = mb.lies_ziel(p)
            if len(i) == 0:
                continue
            # Verschiebungen als 16-Bit-Ganzzahlen mit einem Maßstab je Ziel (Genauigkeit unter 0,01 mm)
            skala = max(float(np.abs(d).max()), 1e-9) / 32767.0
            schreibe_text(f, rel)
            f.write(struct.pack("<If", len(i), skala))
            f.write(i.astype("<u2").tobytes())
            f.write(np.round(d / skala).astype("<i2").tobytes())
            namen.append(rel)
        f.seek(anzahl_pos)
        f.write(struct.pack("<I", len(namen)))

    # Anhänge (MakeHuman-Systemassets, CC0): Augen, Brauen, Wimpern, Frisuren. Jede Ecke hängt an drei Ecken des
    # Körpers (Gewichte) mit einem Versatz, der nach Körpermaßen skaliert wird (x_scale … : zwei Ecken und ein Maß)
    anhang_info = {}
    anhang_ordner = ZIEL / "anhaenge"
    anhang_ordner.mkdir(exist_ok=True)
    sysa = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    anhaenge = []
    if sysa is not None:
        for d in sorted((sysa / "hair").iterdir()):
            if (d / f"{d.name}.mhclo").exists():
                anhaenge.append(("haare", d.name, d / f"{d.name}.mhclo"))
        for d in sorted((sysa / "eyebrows").iterdir()):
            if (d / f"{d.name}.mhclo").exists():
                anhaenge.append(("brauen", d.name, d / f"{d.name}.mhclo"))
        for d in sorted((sysa / "eyelashes").iterdir()):
            if (d / f"{d.name}.mhclo").exists():
                anhaenge.append(("wimpern", d.name, d / f"{d.name}.mhclo"))
        anhaenge.append(("augen", "augen", sysa / "eyes" / "low-poly" / "low-poly.mhclo"))
    with open(ZIEL / "anhaenge.bin", "wb") as f:
        f.write(b"PRSA")
        f.write(struct.pack("<II", 1, len(anhaenge)))
        for art, name, datei in anhaenge:
            kopf = {}
            for z in open(datei, encoding="utf-8", errors="replace"):
                t = z.split()
                if t and t[0] in ("x_scale", "y_scale", "z_scale", "obj_file", "material"):
                    kopf[t[0]] = t[1:]
            _, bezug, pvt, pf, _ = mb.passe_proxy(datei, v)
            schreibe_text(f, f"{art}/{name}")
            f.write(struct.pack("<I", len(bezug)))
            for ix, ws, off in bezug:
                f.write(struct.pack("<3I3f3f", *ix, *ws, *off))
            for achse in ("x_scale", "y_scale", "z_scale"):
                if achse in kopf:
                    a, b, dd = kopf[achse]
                    f.write(struct.pack("<IIf", int(a), int(b), float(dd)))
                else:
                    f.write(struct.pack("<IIf", 0, 0, 0.0))
            paare, quelle_a, uv_a, tri_a = {}, [], [], []
            for _, ecken, uvs in pf:
                ids = []
                for e, t in zip(ecken, uvs):
                    k = (e, t)
                    if k not in paare:
                        paare[k] = len(quelle_a)
                        quelle_a.append(e)
                        uv_a.append(pvt[t] if t >= 0 else (0.0, 0.0))
                    ids.append(paare[k])
                for k in range(1, len(ids) - 1):
                    tri_a.append((ids[0], ids[k], ids[k + 1]))
            f.write(struct.pack("<I", len(quelle_a)))
            f.write(np.array(quelle_a, "<u4").tobytes())
            f.write(np.array(uv_a, "<f4").tobytes())
            f.write(struct.pack("<I", len(tri_a)))
            f.write(np.array(tri_a, "<u4").tobytes())
            # Material: Texturen (Farbe in durchsichtige Bereiche ausgeblutet), Werte
            mat = mb.lies_material(datei.parent / kopf["material"][0]) if "material" in kopf else {}
            if art == "augen":
                mat = mb.lies_material(sysa / "eyes" / "materials" / "brown.mhmat")
                mat["_ordner"] = sysa / "eyes" / "materials"
            ordner_m = mat.pop("_ordner", datei.parent)
            eintrag = {"art": art, "alpha": art in ("haare", "brauen", "wimpern"), "rauheit": {"haare": 0.6, "brauen": 0.9,
                       "wimpern": 0.9, "augen": 0.15}[art]}
            for schl, ziel_n in (("diffuseTexture", "farbe"), ("normalmapTexture", "normal")):
                if mat.get(schl) and (ordner_m / mat[schl]).exists():
                    from PIL import Image
                    im = Image.open(ordner_m / mat[schl])
                    gr = 1024 if art == "haare" else 512
                    if max(im.size) > gr:
                        im = im.resize((gr, gr), Image.LANCZOS)
                    if ziel_n == "farbe" and im.mode in ("RGBA", "LA", "P"):
                        im = mb.ausbluten(im)
                    dateiname = f"{art}_{name}_{ziel_n}.png"
                    im.save(anhang_ordner / dateiname, optimize=True)
                    eintrag[ziel_n] = "anhaenge/" + dateiname
            anhang_info[f"{art}/{name}"] = eintrag
    # Augenfarben (alle Augenmaterialien von MakeHuman), für die Wahl im Charaktereditor
    if sysa is not None:
        from PIL import Image
        farben_a = {}
        for mm in sorted((sysa / "eyes" / "materials").glob("*.mhmat")):
            m_ = mb.lies_material(mm)
            if m_.get("diffuseTexture") and (mm.parent / m_["diffuseTexture"]).exists():
                im = Image.open(mm.parent / m_["diffuseTexture"])
                if max(im.size) > 512:
                    im = im.resize((512, 512), Image.LANCZOS)
                im.save(anhang_ordner / f"augen_{mm.stem}.png", optimize=True)
                farben_a[mm.stem] = f"anhaenge/augen_{mm.stem}.png"
        anhang_info["augenfarben"] = farben_a
    (ZIEL / "anhaenge.json").write_text(json.dumps(anhang_info, indent=1, ensure_ascii=False))
    # Häute (MakeHuman-Systemassets, CC0): Farbtextur je Alter, Geschlecht und Herkunft
    if sysa is not None:
        from PIL import Image
        haut_ordner = ZIEL / "haeute"
        haut_ordner.mkdir(exist_ok=True)
        haeute = {}
        for d in sorted((sysa / "skins").iterdir()):
            if not d.is_dir() or not d.name.split("_")[0] in ("young", "middleage", "old") or "special" in d.name:
                continue
            m_ = mb.lies_material(d / f"{d.name}.mhmat")
            if not m_.get("diffuseTexture") or not (d / m_["diffuseTexture"]).exists():
                continue
            im = Image.open(d / m_["diffuseTexture"]).convert("RGB")
            if max(im.size) > 2048:
                im = im.resize((2048, 2048), Image.LANCZOS)
            im.save(haut_ordner / f"{d.name}.jpg", quality=90)
            haeute[d.name] = "haeute/" + d.name + ".jpg"
        (ZIEL / "haeute.json").write_text(json.dumps(haeute, indent=1))

    # Regler aus MakeHumans Reglerdefinitionen
    regler = []
    gesehen = set()
    gruppen = json.loads((mh / "modifiers" / "modeling_modifiers.json").read_text())
    gruppen += json.loads((mh / "modifiers" / "measurement_modifiers.json").read_text())
    for gruppe in gruppen:
        g = gruppe["group"]
        if g.startswith("macrodetails") or g in OHNE:
            continue
        for m in gruppe["modifiers"]:
            if "target" not in m:
                continue
            t = m["target"]
            if "min" in m:
                name = f"{t}-{m['min']}|{m['max']}"
                ziele = [f"{g}/{t}-{m['min']}", f"{g}/{t}-{m['max']}"]
            else:
                name = t
                ziele = [f"{g}/{t}"]
            if name in gesehen or not all(z in namen for z in ziele):
                continue
            gesehen.add(name)
            regler.append({"name": name, "gruppe": g, "ziele": ziele, "zweiseitig": len(ziele) == 2})
    makro = [
        {"name": "geschlecht", "bereich": [0.0, 1.0], "grund": 0.5},
        {"name": "alter", "bereich": [1.0, 90.0], "grund": 25.0},
        {"name": "muskeln", "bereich": [0.0, 1.0], "grund": 0.5},
        {"name": "gewicht", "bereich": [0.0, 1.0], "grund": 0.5},
        {"name": "groesse", "bereich": [0.0, 1.0], "grund": 0.5},
        {"name": "proportionen", "bereich": [0.0, 1.0], "grund": 0.5},
        {"name": "afrikanisch", "bereich": [0.0, 1.0], "grund": 0.0},
        {"name": "asiatisch", "bereich": [0.0, 1.0], "grund": 0.0},
        {"name": "europaeisch", "bereich": [0.0, 1.0], "grund": 1.0},
        {"name": "brustgroesse", "bereich": [0.0, 1.0], "grund": 0.5},
        {"name": "brustfestigkeit", "bereich": [0.0, 1.0], "grund": 0.5},
    ]
    (ZIEL / "regler.json").write_text(json.dumps({"makro": makro, "regler": regler}, indent=1, ensure_ascii=False))

    # Vergleichswerte: Körper und Knochen wie mensch_bauen.py (Geschlecht, Alter, Muskeln, Gewicht, Größe)
    proben = []
    for p in [(1.0, 25, 0.5, 0.5, 0.5), (1.0, 45, 0.6, 0.75, 0.4), (0.0, 33, 0.5, 0.6, 0.5), (0.0, 66, 0.5, 0.55, 0.65)]:
        vv, _, _ = mb.baue_koerper(mh, *p)
        boden = vv[koerper_ids, 1].min()
        J = {"kopf": lambda b: vv[skel["joints"][skel["bones"][b]["head"]]].mean(0),
             "schwanz": lambda b: vv[skel["joints"][skel["bones"][b]["tail"]]].mean(0), "boden": boden}
        mh_becken = mb.mh_ort("pelvis", J)
        s = (qwelt["pelvis"][1, 3] - qwelt["root"][1, 3]) / (mh_becken[1] - boden)
        um = lambda q: (np.asarray(q) + np.array([0.0, -boden, 0.0])) * s
        V = um(vv)
        MHP = {q: um(mb.mh_ort(q, J)) for q in qnamen}
        R = {n: qwelt[n][:3, :3] / np.linalg.norm(qwelt[n][:3, :3], axis=0) for n in qnamen}
        QP = {n: qwelt[n][:3, 3] for n in qnamen}
        korrektur = {}
        for n in qnamen:
            k = mb.hauptkind(n, kinder)
            if n in RUMPF:
                korrektur[n] = np.eye(3)
            elif n in mb.teilknochen():
                korrektur[n] = korrektur[mb.teilknochen()[n]]
            elif k is None:
                korrektur[n] = korrektur[qeltern[n]]
            else:
                korrektur[n] = mb.drehung_von_zu(QP[k] - QP[n], MHP[k] - MHP[n])
        for n in qnamen:
            if mb.hauptkind(n, kinder) is None and n not in ("root", "Head") and n not in mb.teilknochen():
                korrektur[n] = korrektur[qeltern[n]]
        # Ruhelage: Versatz zum Elternknochen wie in der Bindung (wie mensch_bauen.py und PERSONA)
        pos_t = {}
        for n in qnamen:
            e = qeltern.get(n)
            if e is None:
                pos_t[n] = QP[n].copy()
            elif n == "pelvis":
                pos_t[n] = pos_t[e] + (QP[n] - QP[e])
            else:
                pos_t[n] = pos_t[e] + korrektur[e].T @ (MHP[n] - MHP[e])
        anhang_probe = {}
        if sysa is not None:
            for art_, name_ in (("haare", "short02"), ("brauen", "eyebrow001"), ("augen", "augen")):
                datei_ = sysa / ("eyes/low-poly/low-poly.mhclo" if art_ == "augen" else
                                 {"haare": "hair", "brauen": "eyebrows"}[art_] + f"/{name_}/{name_}.mhclo")
                pe_, _, _, _, _ = mb.passe_proxy(datei_, vv)
                anhang_probe[f"{art_}/{name_}"] = {str(i): um(pe_[i]).tolist() for i in (0, len(pe_) // 2, len(pe_) - 1)}
        stich = [koerper_ids[k] for k in (0, 1000, 4000, 7000, 10000, 13000) if k < len(koerper_ids)]
        proben.append({
            "makro": {"geschlecht": p[0], "alter": p[1], "muskeln": p[2], "gewicht": p[3], "groesse": p[4]},
            "massstab": float(s),
            "ecken": {str(i): V[i].tolist() for i in stich if i < len(V)},
            "ruhe": {n: pos_t[n].tolist() for n in ("pelvis", "spine_03", "Head", "hand_l", "foot_r", "index_02_l")},
            "bindung_ort": {n: MHP[n].tolist() for n in ("pelvis", "Head", "hand_l", "foot_r", "index_02_l")},
            "bindung_dreh": {n: (korrektur[n] @ R[n]).tolist() for n in ("upperarm_l", "calf_r", "Head")},
            "anhaenge": anhang_probe,
        })
    (ZIEL / "probe.json").write_text(json.dumps(proben, indent=1))
    # dasselbe als einfacher Text für den eigenständigen Test der Engine (ohne JSON-Leser)
    with open(ZIEL / "probe.txt", "w") as f:
        for p_ in proben:
            m = p_["makro"]
            f.write("P %g %g %g %g %g %.9g\n" % (m["geschlecht"], m["alter"], m["muskeln"], m["gewicht"], m["groesse"],
                                                p_["massstab"]))
            for i, e in p_["ecken"].items():
                f.write("E %s %.9g %.9g %.9g\n" % (i, *e))
            for n, e in p_["ruhe"].items():
                f.write("R %s %.9g %.9g %.9g\n" % (n, *e))
            for n, e in p_["bindung_ort"].items():
                f.write("B %s %.9g %.9g %.9g\n" % (n, *e))
            for n, m3 in p_["bindung_dreh"].items():
                f.write("D %s %s\n" % (n, " ".join("%.9g" % x for zeile in m3 for x in zeile)))
            for n, ecken_ in p_.get("anhaenge", {}).items():
                for i, e in ecken_.items():
                    f.write("A %s %s %.9g %.9g %.9g\n" % (n, i, *e))
    # gepackt (gzip; das Spiel entpackt mit PackedByteArray.decompress_dynamic)
    import gzip
    for n in ("koerper.bin", "ziele.bin", "anhaenge.bin"):
        roh = (ZIEL / n).read_bytes()
        (ZIEL / (n + ".gz")).write_bytes(gzip.compress(roh, 9))
        (ZIEL / n).unlink()
    groesse = sum(p.stat().st_size for p in ZIEL.glob("*.gz"))
    print(f"Körper: {len(v)} Ecken, {len(quelle)} Render-Ecken, {len(tri)} Dreiecke; {len(namen)} Ziele, "
          f"{len(regler)} Regler; {groesse / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
