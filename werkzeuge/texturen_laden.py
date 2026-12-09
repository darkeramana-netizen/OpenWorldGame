"""Lädt fotogescannte Texturen von Poly Haven (polyhaven.com) und ambientCG (ambientcg.com), alle CC0,
nach texturen/.

Jede Textur wird unter unserem Namen abgelegt (<name>_farbe.jpg, <name>_normal.jpg, <name>_rau.jpg), so dass
Materialien, Geländeshader und Häuser sie ohne Änderung nutzen. Die echte Größe einer Kachel (Meter) schreibt
das Skript nach texturen/groessen.json; texturen_erzeugen.py liest sie für die Materialien.

Aufruf:  python3 werkzeuge/texturen_laden.py            # alle
         python3 werkzeuge/texturen_laden.py quader dach  # nur diese
         python3 werkzeuge/texturen_laden.py --hoehen     # nur die Höhenkarten (<name>_hoehe.jpg)
Danach:  python3 werkzeuge/texturen_erzeugen.py material  # Materialien mit den echten Kachelgrößen
"""
import io, json, sys, urllib.request
from pathlib import Path

from PIL import Image, ImageOps

ZIEL = Path(__file__).resolve().parent.parent / "texturen"

# unser Name → (Poly-Haven-Name, Auflösung, Graustufen für Einfärben)
QUELLEN = {
    "quader": ("castle_wall_slates", "2k", False),       # Mauern der Burgen
    "bruchstein": ("old_stone_wall", "2k", False),        # Kaimauern, Sockel, Häuser
    "basalt": ("rock_wall_08", "2k", False),              # Urkern, Bergfried
    "hellstein": ("medieval_blocks_05", "2k", False),     # Kirche, Palas, Rathaus
    "putz": ("white_plaster_02", "2k", False),            # Fachwerkfelder (stadthaeuser.gd färbt ein)
    "holz": ("weathered_planks", "2k", False),
    "dach": ("roof_tiles", "2k", False),                  # Ziegel
    "schiefer": ("roof_slates_03", "2k", False),          # Schieferdächer der Burgen
    "platten": ("monastery_stone_floor", "2k", False),    # Höfe und Böden
    "pflaster": ("cobblestone_floor_01", "2k", False),
    "stoff": ("rough_linen", "1k", True),
    "metall": ("rusty_metal_02", "1k", False),
    "fels": ("aerial_rocks_02", "2k", False),             # Gelände: Steilhänge, Burgberg
    "gras": ("acg:Grass004", "2k", False),               # ambientCG: grüne Wiese
    "erde": ("forest_ground_04", "2k", False),
    "sand": ("coast_sand_01", "1k", False),
    "schnee": ("snow_02", "1k", False),
    "sumpf": ("mud_forest", "1k", False),
    "stroh": ("acg:ThatchedRoof001A", "2k", False),  # Heu und Stroh der Ausstattung (Stufe A1)
}
API = "https://api.polyhaven.com"
# Texturen mit Höhenkarte (<name>_hoehe.jpg): Mauern, Böden, Dächer, Holz
MIT_HOEHE = {"quader", "bruchstein", "basalt", "hellstein", "holz", "dach", "schiefer", "platten", "pflaster", "putz"}
# Kantenlänge einer Kachel für ambientCG-Texturen (die API nennt keine Größe)
ACG_METER = {"Grass004": 2.0, "ThatchedRoof001A": 1.5}


def hole(url):
    anfrage = urllib.request.Request(url, headers={"User-Agent": "sorrowland-texturen"})
    with urllib.request.urlopen(anfrage, timeout=120) as antwort:
        return antwort.read()


def lade_acg(name, ac, aufl):
    import zipfile
    daten = hole(f"https://ambientcg.com/get?file={ac}_{aufl.upper()}-JPG.zip")
    with zipfile.ZipFile(io.BytesIO(daten)) as z:
        for endung, schluessel, modus in [("farbe", "Color", "RGB"), ("normal", "NormalGL", "RGB"), ("rau", "Roughness", "L")]:
            datei = next(n for n in z.namelist() if n.endswith(f"_{schluessel}.jpg"))
            bild = Image.open(io.BytesIO(z.read(datei))).convert(modus)
            if endung == "rau" and bild.width > 1024:
                bild = bild.resize((1024, 1024), Image.LANCZOS)
            bild.save(ZIEL / f"{name}_{endung}.jpg", quality=88, optimize=True)
    meter = ACG_METER.get(ac, 2.0)
    print(f"{name:10s} ← ambientCG {ac} ({aufl}, {meter} m)")
    return f"https://ambientcg.com/view?id={ac}", meter, {"ambientCG": "Lennart Demes"}


def lade(name):
    ph, aufl, grau = QUELLEN[name]
    if ph.startswith("acg:"):
        return lade_acg(name, ph[4:], aufl)
    dateien = json.loads(hole(f"{API}/files/{ph}"))
    info = json.loads(hole(f"{API}/info/{ph}"))
    for schluessel, endung, modus in [("Diffuse", "farbe", "RGB"), ("nor_gl", "normal", "RGB"), ("Rough", "rau", "L")]:
        url = dateien[schluessel][aufl]["jpg"]["url"]
        bild = Image.open(io.BytesIO(hole(url))).convert(modus)
        if grau and endung == "farbe":
            bild = ImageOps.autocontrast(bild.convert("L"), cutoff=1).convert("RGB")
        if endung == "rau" and bild.width > 1024:
            bild = bild.resize((1024, 1024), Image.LANCZOS)
        bild.save(ZIEL / f"{name}_{endung}.jpg", quality=88, optimize=True)
    if name in MIT_HOEHE:
        # Höhenkarte (Displacement) für Parallax und Fugenschatten im Steinshader, 1k reicht
        url = dateien["Displacement"]["1k"]["jpg"]["url"]
        bild = ImageOps.autocontrast(Image.open(io.BytesIO(hole(url))).convert("L"), cutoff=0.5)
        bild.save(ZIEL / f"{name}_hoehe.jpg", quality=90, optimize=True)
    meter = round(max(info.get("dimensions") or [2000]) / 1000.0, 2)
    print(f"{name:10s} ← {ph} ({aufl}, {meter} m)")
    return ph, meter, info.get("authors", {})


def lade_hoehen():
    """Nur die Höhenkarten nachladen (die übrigen Texturen bleiben, wie sie sind)."""
    for name in sorted(MIT_HOEHE):
        dateien = json.loads(hole(f"{API}/files/{QUELLEN[name][0]}"))
        url = dateien["Displacement"]["1k"]["jpg"]["url"]
        bild = ImageOps.autocontrast(Image.open(io.BytesIO(hole(url))).convert("L"), cutoff=0.5)
        bild.save(ZIEL / f"{name}_hoehe.jpg", quality=90, optimize=True)
        print(f"{name:10s} Höhenkarte")


if __name__ == "__main__":
    if sys.argv[1:] == ["--hoehen"]:
        lade_hoehen()
        sys.exit()
    namen = sys.argv[1:] or list(QUELLEN)
    groessen_datei = ZIEL / "groessen.json"
    groessen = json.loads(groessen_datei.read_text()) if groessen_datei.exists() else {}
    for name in namen:
        ph, meter, autoren = lade(name)
        quelle = ph if ph.startswith("http") else f"https://polyhaven.com/a/{ph}"
        groessen[name] = {"meter": meter, "quelle": quelle, "lizenz": "CC0",
                          "autoren": ", ".join(autoren)}
    groessen_datei.write_text(json.dumps(groessen, ensure_ascii=False, indent=1), encoding="utf-8")
    # Stilvorgabe: Helligkeit, Sättigung und Rauheit angleichen (Stufe M1)
    import angleichen
    angleichen.alle(nur=["texturen/"])
