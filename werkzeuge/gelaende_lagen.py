"""Texturlagen des Geländes für Terrain3D (G1, docs/g1-gelaende.md).

Lädt CC0-Fotoscans (Poly Haven, ambientCG) in 2k, packt sie, wie Terrain3D sie braucht, und gleicht sie an die
Stilvorgabe an (docs/stil-vorgabe.md, Abschnitt 4):

- <name>_ah.webp: Farbe (RGB) und Höhe (Alpha, auf 0..1 gestreckt, verlustfrei)
- <name>_nr.webp: Normale im OpenGL-Format (RGB) und Rauheit (Alpha)

Übermalen (Stilvorgabe: gemalt statt nur fotografiert, Witcher-3-Richtung): Lagen aus Steinen (Pflaster) bekommen
Stein für Stein eigene Helligkeit und Wärme, aufgehellte Kanten, abgedunkelte Vertiefungen und Erde in den Fugen
(werkzeuge/stein_merkmale.py findet die Steine in der Höhenkarte). Die Werte stehen in UEBERMALEN.

Angleichen: Das Albedo-Mittel (sRGB-Helligkeit) wird in den Bereich der Materialart geschoben, die mittlere Rauheit
ebenso. Die Werte stehen bei jeder Lage unten. Ergebnis nach texturen/gelaende/, die Liste mit Kachelgröße und
Einstellungen nach daten/gelaende_lagen.json (gelesen von szenen/welt/gelaende_terrain3d.gd), die Quellen nach
texturen/gelaende/QUELLEN.md. Rohdaten bleiben in einem Zwischenordner außerhalb des Repositorys.

Aufruf:  python3 werkzeuge/gelaende_lagen.py [--roh <ordner>] [--alle] [name ...]
         (ohne Namen: nur fehlende Lagen; --alle: alle neu; mit Namen: nur diese neu)
"""
import io, json, sys, urllib.request, zipfile
from pathlib import Path

import numpy as np

from PIL import Image, ImageOps, ImageStat

WURZEL = Path(__file__).resolve().parent.parent
ZIEL = WURZEL / "texturen" / "gelaende"
LISTE = WURZEL / "daten" / "gelaende_lagen.json"
GROESSE = 2048

# Reihenfolge = Kennung in Terrain3D (0..31). Neue Lagen nur hinten anfügen: die Kennungen stehen in den Steuerkarten.
#   name, quelle, zweck, Albedo-Mittel (min, max), Rauheit (min, max), Entkachelung (Drehung, Verschiebung)
LAGEN = [
    ("wiese", "acg:Grass004", "Grundlage im Grünland", (55, 100), (0.75, 0.95), (0.3, 0.2)),
    ("wiese_trocken", "ph:grass_ground", "Kuppen, Südhänge, Wegränder", (70, 110), (0.8, 0.95), (0.3, 0.2)),
    ("waldboden", "ph:forrest_ground_01", "unter Bäumen, Hangfüße", (50, 95), (0.8, 1.0), (0.3, 0.2)),
    ("erde", "ph:forest_ground_04", "offene Stellen, Ränder", (60, 105), (0.8, 1.0), (0.3, 0.2)),
    ("feldweg", "ph:brown_mud_02", "Wege: festgetretene Erde", (65, 110), (0.8, 0.95), (0.25, 0.2)),
    ("kiesweg", "ph:gravel_ground_01", "befestigte Wege, Straßen", (85, 125), (0.8, 0.95), (0.3, 0.2)),
    # Feldsteinpflaster mit dunklen Schmutzfugen (vorher cobblestone_floor_01: kleine, gleichmäßige Würfel, die über
    # große Höfe zu einem hellen Teppich wurden)
    ("pflaster", "ph:cobblestone_floor_07", "Höfe, Gassen", (75, 115), (0.7, 0.9), (0.0, 0.0)),
    ("felsgrund", "ph:rocks_ground_01", "Höfe auf dem Burgfels, Pfade über Fels", (95, 145), (0.75, 0.9), (0.2, 0.2)),
    ("fels", "ph:lichen_rock", "Hänge ab etwa 35 Grad", (90, 150), (0.75, 0.95), (0.3, 0.2)),
    ("klippe", "ph:rock_face_03", "Steilwände", (85, 100), (0.75, 0.95), (0.2, 0.2)),
    ("geroell", "ph:rocks_ground_02", "Hangfüße unter Fels und Klippen", (85, 135), (0.8, 0.95), (0.3, 0.2)),
    ("sand", "ph:coast_sand_01", "Strand", (110, 160), (0.8, 0.95), (0.3, 0.2)),
    ("strandkies", "ph:coast_sand_04", "Brandungssaum, Ufer", (95, 140), (0.75, 0.9), (0.3, 0.2)),
    ("schlamm", "ph:brown_mud_03", "Senken, Sumpfränder, Viehtrieb", (50, 90), (0.6, 0.85), (0.3, 0.2)),
    ("sumpf", "ph:mud_forest", "Sumpfflächen", (45, 85), (0.6, 0.85), (0.3, 0.2)),
    ("acker", "ph:dry_mud_field_001", "Felder (Furchen)", (65, 105), (0.85, 1.0), (0.0, 0.2)),
    ("schnee", "ph:snow_02", "über der Schneegrenze", (200, 235), (0.6, 0.85), (0.3, 0.2)),
]
ACG_METER = {"Grass004": 2.0}
# Entsättigen (so viel Farbe bleibt): Der Scan der Steilwände ist orangebraun und stand neben den grauen Felsscans der
# Küste (modelle/felsen, mit --grau geladen) wie Erde; so passt er zum Burgfels und zu den Brocken davor.
GRAU = {"klippe": 0.4}
# Übermalen: Steinkontrast (Helligkeit von Stein zu Stein), Ton (warm/kühl), Kanten (hell) und Höhlungen (dunkel),
# Erde in den Fugen
UEBERMALEN = {"pflaster": {"stein": 0.5, "ton": 0.14, "kanten": 0.45, "fugen_erde": 0.55}}


def hole(url):
    anfrage = urllib.request.Request(url, headers={"User-Agent": "gelaende-lagen-werkzeug"})
    with urllib.request.urlopen(anfrage, timeout=300) as antwort:
        return antwort.read()


def lade_ph(kennung, roh):
    """Poly Haven: Farbe, Höhe, Normale (GL), Rauheit in 2k; Maße und Autoren aus der Beschreibung"""
    info = json.loads(hole(f"https://api.polyhaven.com/info/{kennung}"))
    dateien = json.loads(hole(f"https://api.polyhaven.com/files/{kennung}"))
    karten = {}
    for schluessel, art in [("Diffuse", "farbe"), ("Displacement", "hoehe"), ("nor_gl", "normal"), ("Rough", "rau")]:
        pfad = roh / f"{kennung}_{art}.jpg"
        if not pfad.exists():
            pfad.write_bytes(hole(dateien[schluessel]["2k"]["jpg"]["url"]))
        karten[art] = Image.open(pfad)
    meter = float(info["dimensions"][0]) / 1000.0
    autoren = ", ".join(info.get("authors", {}).keys())
    return karten, meter, f"https://polyhaven.com/a/{kennung}", autoren


def lade_acg(kennung, roh):
    """ambientCG: Zip mit Farbe, Höhe, Normale (GL), Rauheit in 2k"""
    pfad = roh / f"{kennung}_2K.zip"
    if not pfad.exists():
        pfad.write_bytes(hole(f"https://ambientcg.com/get?file={kennung}_2K-JPG.zip"))
    karten = {}
    with zipfile.ZipFile(pfad) as z:
        for art, schluessel in [("farbe", "Color"), ("hoehe", "Displacement"), ("normal", "NormalGL"), ("rau", "Roughness")]:
            datei = next(n for n in z.namelist() if n.endswith(f"_{schluessel}.jpg"))
            karten[art] = Image.open(io.BytesIO(z.read(datei)))
            karten[art].load()
    return karten, ACG_METER.get(kennung, 2.0), f"https://ambientcg.com/view?id={kennung}", "ambientCG (Lennart Demes)"


def helligkeit(bild):
    return ImageStat.Stat(bild.convert("L")).mean[0]


def in_bereich(wert, bereich):
    return min(max(wert, bereich[0]), bereich[1])


def _glatt(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def uebermale(farbe, hoehe, stein, ton, kanten, fugen_erde):
    """Malt einen Steinscan über (siehe oben). farbe: RGB-Bild, hoehe: L-Bild gleicher Größe"""
    import stein_merkmale
    klein = np.asarray(hoehe.resize((1024, 1024), Image.LANCZOS), dtype=np.float32) / 255.0
    r, g, b, _ = stein_merkmale.berechne(klein)
    groesse = farbe.size
    def gross(kanal):
        return np.asarray(Image.fromarray((kanal * 255.0).astype(np.uint8)).resize(groesse, Image.BILINEAR),
                          dtype=np.float32) / 255.0
    r, g, b = gross(r), gross(g), gross(b)
    h = np.asarray(hoehe, dtype=np.float32) / 255.0
    alb = np.asarray(farbe, dtype=np.float32) / 255.0
    auf_stein = _glatt(h, 0.2, 0.55)[..., None]
    alb = alb * (1.0 + ((r - 0.5) * 2.0 * stein * 0.5)[..., None] * auf_stein)
    w = ((g - 0.5) * 2.0)[..., None]
    alb = alb * np.concatenate([1.0 + w * ton * 0.5, np.ones_like(w), 1.0 - w * ton * 0.6], axis=-1)
    k = ((b - 0.5) * 2.0)[..., None]
    grau = (alb @ np.array([0.3, 0.59, 0.11], dtype=np.float32))[..., None]
    hell = (alb * 0.65 + grau * 0.35) * (1.0 + 0.6 * kanten)
    alb = alb + (hell - alb) * np.clip(k, 0.0, 1.0) * kanten
    alb = alb + (alb * np.array([0.55, 0.5, 0.45]) - alb) * np.clip(-k, 0.0, 1.0) * kanten
    # Erde in den Fugen: dunkel, warm, etwas gesättigt
    fuge = (1.0 - _glatt(h, 0.12, 0.42))[..., None] * fugen_erde
    erde = np.array([0.24, 0.19, 0.13], dtype=np.float32) * (0.75 + 0.5 * grau)
    alb = alb + (erde - alb) * fuge
    return Image.fromarray(np.clip(alb * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")


def packe(name, karten, albedo_bereich, rau_bereich):
    farbe = karten["farbe"].convert("RGB").resize((GROESSE, GROESSE), Image.LANCZOS)
    if name in GRAU:
        farbe = Image.blend(farbe.convert("L").convert("RGB"), farbe, GRAU[name])
    if name in UEBERMALEN:
        h_roh = ImageOps.autocontrast(karten["hoehe"].convert("L").resize((GROESSE, GROESSE), Image.LANCZOS), cutoff=1)
        farbe = uebermale(farbe, h_roh, **UEBERMALEN[name])
    # Albedo-Mittel in den Bereich der Stilvorgabe (Faktor auf alle Kanäle, Farbton bleibt)
    ist = helligkeit(farbe)
    soll = in_bereich(ist, albedo_bereich)
    if abs(soll - ist) > 0.5:
        f = soll / max(ist, 1.0)
        farbe = farbe.point(lambda v: min(255, int(round(v * f))))
    # Höhe auf den ganzen Bereich strecken (1 % abgeschnitten): die Mischung nach Höhenstruktur vergleicht die Lagen
    hoehe = ImageOps.autocontrast(karten["hoehe"].convert("L").resize((GROESSE, GROESSE), Image.LANCZOS), cutoff=1)
    ah = farbe.copy()
    ah.putalpha(hoehe)
    normal = karten["normal"].convert("RGB").resize((GROESSE, GROESSE), Image.LANCZOS)
    rau = karten["rau"].convert("L").resize((GROESSE, GROESSE), Image.LANCZOS)
    ist_r = ImageStat.Stat(rau).mean[0] / 255.0
    soll_r = in_bereich(ist_r, rau_bereich)
    if abs(soll_r - ist_r) > 0.005:
        d = int(round((soll_r - ist_r) * 255))
        rau = rau.point(lambda v: min(255, max(0, v + d)))
    nr = normal.copy()
    nr.putalpha(rau)
    ah.save(ZIEL / f"{name}_ah.webp", "WEBP", quality=92, alpha_quality=100, method=4)
    nr.save(ZIEL / f"{name}_nr.webp", "WEBP", quality=92, alpha_quality=100, method=4)
    return {"albedo_mittel": round(helligkeit(farbe), 1), "albedo_vorher": round(ist, 1),
            "rauheit_mittel": round(ImageStat.Stat(rau).mean[0] / 255.0, 3), "rauheit_vorher": round(ist_r, 3)}


IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://texturen/gelaende/{datei}"

[params]

compress/mode=2
compress/high_quality=true
compress/normal_map=2
mipmaps/generate=true
detect_3d/compress_to=0
"""


def schreibe_import(datei):
    # VRAM-komprimiert (BC7) mit Mipmaps, alle Lagen im selben Format (Terrain3D baut daraus Texture2DArrays);
    # normal_map=2 (aus): auch die Normalen behalten ihren Alphakanal (Rauheit)
    imp = ZIEL / (datei + ".import")
    if not imp.exists():
        imp.write_text(IMPORT.format(datei=datei))


def schreibe_liste(eintraege):
    LISTE.write_text(json.dumps({"groesse": GROESSE, "lagen": eintraege}, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")


def main():
    args = sys.argv[1:]
    roh = Path("/tmp/gelaende_lagen_roh")
    if "--roh" in args:
        i = args.index("--roh")
        roh = Path(args[i + 1])
        del args[i:i + 2]
    alle = "--alle" in args
    if alle:
        args.remove("--alle")
    roh.mkdir(parents=True, exist_ok=True)
    ZIEL.mkdir(parents=True, exist_ok=True)
    alt = {e["name"]: e for e in json.loads(LISTE.read_text(encoding="utf-8"))["lagen"]} if LISTE.exists() else {}
    eintraege = []
    for kennung, (name, quelle, zweck, albedo, rau, entkachelung) in enumerate(LAGEN):
        fertig = name in alt and (ZIEL / f"{name}_ah.webp").exists() and (ZIEL / f"{name}_nr.webp").exists()
        if (name not in args if args else not alle) and fertig:
            eintraege.append(alt[name])
            continue
        art, schluessel = quelle.split(":", 1)
        karten, meter, url, autoren = (lade_ph if art == "ph" else lade_acg)(schluessel, roh)
        werte = packe(name, karten, albedo, rau)
        for endung in ("ah", "nr"):
            schreibe_import(f"{name}_{endung}.webp")
        eintraege.append({"id": kennung, "name": name, "zweck": zweck, "meter": round(meter, 2), "quelle": url,
                          "lizenz": "CC0", "autoren": autoren, "entkachelung_drehung": entkachelung[0],
                          "entkachelung_verschiebung": entkachelung[1], **werte})
        print(f"{kennung:2d} {name:14s} {meter:5.2f} m  Albedo {werte['albedo_vorher']:.0f} -> {werte['albedo_mittel']:.0f}"
              f"  Rauheit {werte['rauheit_vorher']:.2f} -> {werte['rauheit_mittel']:.2f}")
        schreibe_liste(eintraege)   # nach jeder Lage: ein Abbruch verliert nichts
    schreibe_liste(eintraege)
    zeilen = ["# Quellen der Geländelagen", "",
              "Erzeugt von `werkzeuge/gelaende_lagen.py`: Fotoscans, gepackt für Terrain3D (Farbe + Höhe, Normale + "
              "Rauheit) und an die Stilvorgabe angeglichen. Alle CC0.", "",
              "| Lage | Quelle | Autoren | Lizenz | Kachel |", "|---|---|---|---|---|"]
    zeilen += [f"| {e['name']} | {e['quelle']} | {e['autoren']} | {e['lizenz']} | {e['meter']} m |" for e in eintraege]
    (ZIEL / "QUELLEN.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    # Grenzen der Materialarten (Stufe M1): gleicht nach, was die Ziele der Lagen offen lassen (Sättigung)
    import angleichen
    angleichen.alle(nur=["texturen/gelaende/"])


if __name__ == "__main__":
    main()
