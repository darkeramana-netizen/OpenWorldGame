#!/usr/bin/env python3
"""Übernimmt ein Tiermodell aus einem Sketchfab-Download (scene.gltf, scene.bin, textures/) als eine .glb-Datei nach
modelle/tiere/.

Dabei werden
  * nur die angegebenen Animationen behalten und auf feste Namen umbenannt (stehen, gehen, traben, laufen, grasen ...),
    die übrigen samt ihren Daten entfernt,
  * die Texturen auf eine Höchstgröße verkleinert und als JPEG neben die .glb gelegt (PNG nur, wenn Transparenz
    gebraucht wird; „<ziel>_<bild>.jpg“; eingebettet würde Godot sie beim Import ein zweites Mal herausschreiben),
  * Netze, deren Name ein Muster enthält, auf Wunsch weggelassen (z. B. Sattel),
  * Netz-, Skelett- und Animationsdaten in eine .glb gepackt.

Aufruf:
  werkzeuge/tiere_uebernehmen.py QUELLE ZIEL.glb [--textur 1024] [--anim neu=alt ...] [--ohne Muster ...]
Beispiel:
  werkzeuge/tiere_uebernehmen.py ~/dl/2b40... modelle/tiere/esel.glb --textur 1024 \
      --anim stehen=H_Idle_01 --anim gehen=H_Walk --anim traben=H_Trot --anim grasen=H_Eat --ohne Saddle

Die Zuordnung der Modelle steht in modelle/tiere/QUELLEN.md (Herkunft, Lizenz, Aufruf).
"""
import argparse
import io
import json
import os
import struct
import sys

from PIL import Image


def lade(quelle):
    pfad = os.path.join(quelle, "scene.gltf")
    with open(pfad, encoding="utf-8") as f:
        g = json.load(f)
    puffer = []
    for b in g.get("buffers", []):
        with open(os.path.join(quelle, b["uri"]), "rb") as f:
            puffer.append(f.read())
    return g, puffer


def kurzname(name):
    return name.split("|")[-1]


def waehle_animationen(g, zuordnung):
    """zuordnung: Liste (neu, alt); alt passt auf den vollen Namen oder den Teil nach dem letzten „|“."""
    alle = g.get("animations", [])
    neu = []
    for ziel, alt in zuordnung:
        treffer = [a for a in alle if a.get("name") == alt or kurzname(a.get("name", "")) == alt]
        if not treffer:
            sys.exit("Animation nicht gefunden: %s (vorhanden: %s)" % (alt, [a.get("name") for a in alle]))
        a = dict(treffer[0])
        a["name"] = ziel
        neu.append(a)
    if neu:
        g["animations"] = neu
    else:
        g.pop("animations", None)


def lasse_netze_weg(g, muster):
    if not muster:
        return
    weg = set()
    for i, m in enumerate(g.get("meshes", [])):
        if any(p.lower() in m.get("name", "").lower() for p in muster):
            weg.add(i)
    for n in g.get("nodes", []):
        if n.get("mesh") in weg:
            del n["mesh"]
            n.pop("skin", None)
    print("weggelassen:", sorted(g["meshes"][i].get("name") for i in weg))


def genutzte_accessoren(g):
    genutzt = set()
    netze = {n["mesh"] for n in g.get("nodes", []) if "mesh" in n}
    for i in netze:
        for p in g["meshes"][i]["primitives"]:
            genutzt.update(p["attributes"].values())
            if "indices" in p:
                genutzt.add(p["indices"])
            for t in p.get("targets", []):
                genutzt.update(t.values())
    for s in g.get("skins", []):
        if "inverseBindMatrices" in s:
            genutzt.add(s["inverseBindMatrices"])
    for a in g.get("animations", []):
        for s in a["samplers"]:
            genutzt.add(s["input"])
            genutzt.add(s["output"])
    return genutzt


def genutzte_materialien(g):
    netze = {n["mesh"] for n in g.get("nodes", []) if "mesh" in n}
    mats = set()
    for i in netze:
        for p in g["meshes"][i]["primitives"]:
            if "material" in p:
                mats.add(p["material"])
    return mats


def textur_bilder(g, mats):
    """Bild-Index -> Rolle (farbe, normal, sonst) und ob Transparenz gebraucht wird"""
    rollen = {}
    for mi in mats:
        m = g["materials"][mi]
        pbr = m.get("pbrMetallicRoughness", {})
        sg = m.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {})
        transparent = m.get("alphaMode", "OPAQUE") != "OPAQUE"
        for schluessel, info, rolle in (
                ("baseColorTexture", sg.get("diffuseTexture"), "farbe"),
                ("metallicRoughnessTexture", sg.get("specularGlossinessTexture"), "sonst"),
                ("baseColorTexture", pbr.get("baseColorTexture"), "farbe"),
                ("metallicRoughnessTexture", pbr.get("metallicRoughnessTexture"), "sonst"),
                ("normalTexture", m.get("normalTexture"), "normal"),
                ("occlusionTexture", m.get("occlusionTexture"), "sonst"),
                ("emissiveTexture", m.get("emissiveTexture"), "farbe")):
            if info is None:
                continue
            bild = g["textures"][info["index"]]["source"]
            alpha = transparent and rolle == "farbe" and schluessel == "baseColorTexture"
            vorher = rollen.get(bild, (rolle, False))
            rollen[bild] = (rolle, vorher[1] or alpha)
    return rollen


def _texturverweise(m):
    """alle Texturverweise (Dictionaries mit „index“) eines Materials"""
    pbr = m.get("pbrMetallicRoughness", {})
    sg = m.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {})
    return [x for x in (pbr.get("baseColorTexture"), pbr.get("metallicRoughnessTexture"), m.get("normalTexture"),
                        m.get("occlusionTexture"), m.get("emissiveTexture"), sg.get("diffuseTexture"),
                        sg.get("specularGlossinessTexture")) if x is not None]


def entferne_unbenutzte_materialien(g):
    """Materialien, Texturen und Bilder, die kein verbliebenes Netz braucht, fallen weg; der Rest wird neu nummeriert."""
    mats = sorted(genutzte_materialien(g))
    mat_abbild = {alt: neu for neu, alt in enumerate(mats)}
    g["materials"] = [g["materials"][i] for i in mats]
    for m in g.get("meshes", []):
        for p in m["primitives"]:
            if "material" in p:
                p["material"] = mat_abbild[p["material"]]
    texs = sorted({v["index"] for m in g["materials"] for v in _texturverweise(m)})
    tex_abbild = {alt: neu for neu, alt in enumerate(texs)}
    g["textures"] = [g["textures"][i] for i in texs]
    for m in g["materials"]:
        for v in _texturverweise(m):
            v["index"] = tex_abbild[v["index"]]
    bilder = sorted({t["source"] for t in g["textures"]})
    bild_abbild = {alt: neu for neu, alt in enumerate(bilder)}
    g["images"] = [g["images"][i] for i in bilder]
    for t in g["textures"]:
        t["source"] = bild_abbild[t["source"]]
    for leer in ("materials", "textures", "images"):
        if not g[leer]:
            del g[leer]


def bild_daten(quelle, bild, groesse, alpha):
    im = Image.open(os.path.join(quelle, bild["uri"]))
    im.load()
    if max(im.size) > groesse:
        f = groesse / max(im.size)
        im = im.resize((max(1, round(im.size[0] * f)), max(1, round(im.size[1] * f))), Image.LANCZOS)
    aus = io.BytesIO()
    if alpha and im.mode in ("RGBA", "LA", "P"):
        im.convert("RGBA").save(aus, "PNG", optimize=True)
        return aus.getvalue(), "image/png"
    im.convert("RGB").save(aus, "JPEG", quality=88, optimize=True)
    return aus.getvalue(), "image/jpeg"


def baue_glb(quelle, g, puffer, groesse, ziel):
    accs = genutzte_accessoren(g)
    ansichten = sorted({g["accessors"][a]["bufferView"] for a in accs if "bufferView" in g["accessors"][a]})
    neu_bin = bytearray()
    neue_ansichten = []
    abbild = {}
    for v in ansichten:
        bv = g["bufferViews"][v]
        daten = puffer[bv.get("buffer", 0)][bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        while len(neu_bin) % 4:
            neu_bin.append(0)
        nb = {k: w for k, w in bv.items() if k not in ("buffer", "byteOffset")}
        nb["buffer"] = 0
        nb["byteOffset"] = len(neu_bin)
        abbild[v] = len(neue_ansichten)
        neue_ansichten.append(nb)
        neu_bin += daten
    # Accessoren neu nummerieren
    acc_abbild = {}
    neue_accs = []
    for a in sorted(accs):
        acc = dict(g["accessors"][a])
        if "bufferView" in acc:
            acc["bufferView"] = abbild[acc["bufferView"]]
        acc_abbild[a] = len(neue_accs)
        neue_accs.append(acc)
    netze = {n["mesh"] for n in g.get("nodes", []) if "mesh" in n}
    for i in netze:
        for p in g["meshes"][i]["primitives"]:
            p["attributes"] = {k: acc_abbild[w] for k, w in p["attributes"].items()}
            if "indices" in p:
                p["indices"] = acc_abbild[p["indices"]]
            if "targets" in p:
                p["targets"] = [{k: acc_abbild[w] for k, w in t.items()} for t in p["targets"]]
    # nicht mehr benutzte Netze entfernen (ihre Daten sind weg) und die übrigen neu nummerieren
    netz_abbild = {alt: neu for neu, alt in enumerate(sorted(netze))}
    g["meshes"] = [g["meshes"][i] for i in sorted(netze)]
    for n in g.get("nodes", []):
        if "mesh" in n:
            n["mesh"] = netz_abbild[n["mesh"]]
    for s in g.get("skins", []):
        if "inverseBindMatrices" in s:
            s["inverseBindMatrices"] = acc_abbild[s["inverseBindMatrices"]]
    for a in g.get("animations", []):
        for s in a["samplers"]:
            s["input"] = acc_abbild[s["input"]]
            s["output"] = acc_abbild[s["output"]]
    entferne_unbenutzte_materialien(g)
    # Bilder verkleinern und ablegen
    rollen = textur_bilder(g, range(len(g.get("materials", []))))
    for i, bild in enumerate(g.get("images", [])):
        rolle, alpha = rollen.get(i, ("sonst", False))
        if "uri" not in bild:
            continue
        daten, mime = bild_daten(quelle, bild, groesse, alpha)
        # als eigene Datei neben der .glb (Godot zöge eingebettete Bilder ohnehin heraus: doppelt im Projekt)
        stamm = os.path.splitext(os.path.basename(bild["uri"]))[0]
        datei = "%s_%s.%s" % (os.path.splitext(os.path.basename(ziel))[0], stamm, "png" if mime == "image/png" else "jpg")
        with open(os.path.join(os.path.dirname(ziel), datei), "wb") as f:
            f.write(daten)
        g["images"][i] = {"uri": datei, "name": stamm}
    while len(neu_bin) % 4:
        neu_bin.append(0)
    g["accessors"] = neue_accs
    g["bufferViews"] = neue_ansichten
    g["buffers"] = [{"byteLength": len(neu_bin)}]
    return bytes(neu_bin)


def schreibe_glb(ziel, g, bin_daten):
    j = json.dumps(g, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    while len(j) % 4:
        j += b" "
    laenge = 12 + 8 + len(j) + 8 + len(bin_daten)
    with open(ziel, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, laenge))
        f.write(struct.pack("<II", len(j), 0x4E4F534A))
        f.write(j)
        f.write(struct.pack("<II", len(bin_daten), 0x004E4942))
        f.write(bin_daten)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("quelle")
    ap.add_argument("ziel")
    ap.add_argument("--textur", type=int, default=1024, help="größte Kantenlänge der Texturen")
    ap.add_argument("--anim", action="append", default=[], help="neu=alt; ohne Angabe: keine Animation")
    ap.add_argument("--ohne", action="append", default=[], help="Netze weglassen, deren Name dies enthält")
    a = ap.parse_args()
    g, puffer = lade(a.quelle)
    waehle_animationen(g, [tuple(x.split("=", 1)) for x in a.anim])
    lasse_netze_weg(g, a.ohne)
    bin_daten = baue_glb(a.quelle, g, puffer, a.textur, a.ziel)
    schreibe_glb(a.ziel, g, bin_daten)
    print("%s: %.1f MB, Animationen %s" % (a.ziel, os.path.getsize(a.ziel) / 1e6,
                                          [x["name"] for x in g.get("animations", [])]))


if __name__ == "__main__":
    main()
