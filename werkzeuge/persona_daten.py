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

Aufruf aus dem Projektordner:  python3 werkzeuge/persona_daten.py MH_DATA
MH_DATA: Ordner makehuman/data aus dem MakeHuman-Repository (Grundkörper, targets, rigs, modifiers; alles CC0).
"""
import json, struct, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mensch_bauen as mb  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
ZIEL = REPO / "modelle" / "figuren" / "persona"
# Gruppen von Zielen, die der Baukasten nicht braucht (Gesichtsausdrücke kommen später gesondert; Maße und Asymmetrie
# sind Werkzeuge von MakeHuman)
OHNE = ("expression", "asym", "measure", "genitals")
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
        p = sorted(d.items(), key=lambda kv: -kv[1])[:4]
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
            hk = mb.hauptkind(n, kinder)
            f.write(struct.pack("<i", qidx[hk] if hk else -1))
            f.write(struct.pack("<B", 1 if n in RUMPF else 0))
            terme, versatz, art = gelenk_terme(n, skel, joints_v)
            f.write(struct.pack("<BI", art, len(terme)))
            for e, w in terme:
                f.write(struct.pack("<If", e, w))
            f.write(struct.pack("<3f", *versatz))

    # Ziele
    koerper_maske = np.zeros(len(v), bool)
    koerper_maske[koerper_ids] = True
    for ix in skel["joints"].values():          # die Gelenke folgen aus Hilfsecken: auch sie müssen sich mitbewegen
        koerper_maske[np.array(ix, dtype=np.int64)] = True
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
            # nur Ecken des Körpers und der Gelenke (die übrige Hilfsgeometrie von MakeHuman braucht der Baukasten nicht)
            behalten = koerper_maske[i]
            i, d = i[behalten], d[behalten]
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

    # Regler aus MakeHumans Reglerdefinitionen
    regler = []
    gesehen = set()
    for gruppe in json.loads((mh / "modifiers" / "modeling_modifiers.json").read_text()):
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
        pos_t = {}
        for n in qnamen:
            e = qeltern.get(n)
            if e is None:
                pos_t[n] = QP[n].copy()
                continue
            dq = QP[n] - QP[e]
            lq = np.linalg.norm(dq)
            lm = np.linalg.norm(MHP[n] - MHP[e])
            pos_t[n] = pos_t[e] + (dq * (lm / lq) if lq > 1e-5 and n not in ("pelvis",) else dq)
        korrektur = {}
        for n in qnamen:
            k = mb.hauptkind(n, kinder)
            if n in RUMPF:
                korrektur[n] = np.eye(3)
            elif k is None:
                korrektur[n] = korrektur[qeltern[n]]
            else:
                korrektur[n] = mb.drehung_von_zu(QP[k] - QP[n], MHP[k] - MHP[n])
        for n in qnamen:
            if mb.hauptkind(n, kinder) is None and n not in ("root", "Head"):
                korrektur[n] = korrektur[qeltern[n]]
        stich = [koerper_ids[k] for k in (0, 1000, 4000, 7000, 10000, 13000) if k < len(koerper_ids)]
        proben.append({
            "makro": {"geschlecht": p[0], "alter": p[1], "muskeln": p[2], "gewicht": p[3], "groesse": p[4]},
            "massstab": float(s),
            "ecken": {str(i): V[i].tolist() for i in stich if i < len(V)},
            "ruhe": {n: pos_t[n].tolist() for n in ("pelvis", "spine_03", "Head", "hand_l", "foot_r", "index_02_l")},
            "bindung_ort": {n: MHP[n].tolist() for n in ("pelvis", "Head", "hand_l", "foot_r", "index_02_l")},
            "bindung_dreh": {n: (korrektur[n] @ R[n]).tolist() for n in ("upperarm_l", "calf_r", "Head")},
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
    # gepackt (gzip; das Spiel entpackt mit PackedByteArray.decompress_dynamic)
    import gzip
    for n in ("koerper.bin", "ziele.bin"):
        roh = (ZIEL / n).read_bytes()
        (ZIEL / (n + ".gz")).write_bytes(gzip.compress(roh, 9))
        (ZIEL / n).unlink()
    groesse = sum(p.stat().st_size for p in ZIEL.glob("*.gz"))
    print(f"Körper: {len(v)} Ecken, {len(quelle)} Render-Ecken, {len(tri)} Dreiecke; {len(namen)} Ziele, "
          f"{len(regler)} Regler; {groesse / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
