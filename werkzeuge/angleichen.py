"""Gleicht Farb- und Rauheitstexturen an die Stilvorgabe an (docs/stil-vorgabe.md, Abschnitt 4; Stufe M1).

Fremde Assets gehen nie roh ins Spiel (Vorgabe Abschnitt 1, „Eine Hand“). Jede Farbtextur gehört nach
daten/materialarten.json zu einer Materialart; liegt ihre mittlere Helligkeit, Sättigung oder die Rauheit der
zugehörigen Rauheitstextur außerhalb des Bereichs der Art, wird sie hineingeschoben, mit etwas Abstand zum Rand:

- Sättigung: jede Farbe ein Stück zum Grau gleicher Helligkeit hin (Muster und Kontrast bleiben).
- Helligkeit: linear (vor der sRGB-Kurve) mit einem Faktor, so dass das Mittel im Bereich liegt.
- Rauheit: um einen festen Betrag verschoben (Muster bleibt), nur die Rauheit, nicht AO oder Metall.

Liegt ein Wert schon im Bereich, bleibt die Datei unangetastet. Ein zweiter Lauf ändert also nichts. Die Lade-
werkzeuge (texturen_laden.py, modell_laden.py, baum_laden.py, gelaende_lagen.py) rufen das am Ende auf; geprüft wird
es von tests/test_material.gd mit denselben Bereichen.

Aufruf:  python3 werkzeuge/angleichen.py            # angleichen und berichten
         python3 werkzeuge/angleichen.py --pruefen  # nur berichten
"""
import fnmatch
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

WURZEL = Path(__file__).resolve().parents[1]
ARTEN_DATEI = WURZEL / "daten" / "materialarten.json"
RAND = 0.06          # Abstand zum Rand des Bereichs beim Hineinschieben (Anteil der Spanne)
MESS_KANTE = 128     # Messung an einer Stichprobe der Pixel (nächster Nachbar, kein Mischen; so misst auch der Test)
SCHWARZ = 3.0 / 255.0  # Summe R+G+B darunter: ungenutzte Atlasfläche, nicht gemessen


def lade_arten():
    d = json.loads(ARTEN_DATEI.read_text(encoding="utf-8"))
    return d["arten"], d["zuordnung"]


def art_von(rel, zuordnung):
    """Name der Materialart; None für ausdrücklich ausgenommene Texturen, "?" für nicht zugeordnete."""
    for muster, art in zuordnung:
        if fnmatch.fnmatch(rel, muster):
            return art
    return "?"


def farbtexturen():
    """Alle Farbtexturen mit ihrer Rauheit: (Pfad, Alpha ist Deckung?, Rauheitspfad, Kanal oder None)."""
    aus = []
    for p in sorted((WURZEL / "texturen").glob("*_farbe.jpg")):
        r = p.with_name(p.name.replace("_farbe", "_rau"))
        aus.append((p, False, r if r.exists() else None, 0))
    for p in sorted((WURZEL / "texturen" / "gelaende").glob("*_ah.webp")):
        aus.append((p, False, p.with_name(p.name.replace("_ah", "_nr")), 3))
    for p in sorted((WURZEL / "modelle").rglob("*")):
        n = p.name
        if p.suffix.lower() not in (".jpg", ".png") or not ("_diff_" in n or n.endswith("_atlas.png")):
            continue
        rau, kanal = None, 0
        for ersatz, k in (("_rough_", 0), ("_arm_", 1)):
            q = p.with_name(n.replace("_diff_", ersatz)).with_suffix(".jpg")
            if q.exists():
                rau, kanal = q, k
                break
        aus.append((p, n.endswith(".png"), rau, kanal))
    return aus


def srgb_zu_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_zu_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def klein(bild):
    s = MESS_KANTE / max(bild.size)
    if s >= 1.0:
        return bild
    return bild.resize((max(1, int(bild.size[0] * s)), max(1, int(bild.size[1] * s))), Image.NEAREST)


def farbwerte(bild, mit_deckung):
    """RGB (0..1, sRGB) der gemessenen Pixel: bei Deckung nur deckende, sonst alle; ohne reines Schwarz (ungenutzte
    Flächen im Texturatlas, kein Material ist so dunkel)."""
    a = np.asarray(bild.convert("RGBA"), np.float32) / 255.0
    rgb = a[..., :3].reshape(-1, 3)
    gilt = rgb.sum(1) > SCHWARZ
    if mit_deckung:
        gilt &= a[..., 3].reshape(-1) > 0.5
    return rgb[gilt]


def helligkeit(rgb):
    return float((255.0 * (0.2126 * rgb[:, 0] + 0.7152 * rgb[:, 1] + 0.0722 * rgb[:, 2])).mean())


def saettigung(rgb):
    hoch, tief = rgb.max(1), rgb.min(1)
    return float(np.where(hoch > 1e-4, (hoch - tief) / np.maximum(hoch, 1e-4), 0.0).mean())


def entsaettigen(rgb, t):
    lum = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2])[..., None]
    return lum + (rgb - lum) * t


def aufhellen(rgb, k):
    return linear_zu_srgb(srgb_zu_linear(rgb) * k)


def suche(f, ziel, lo, hi, steigend=True, schritte=30):
    """Wert x in [lo, hi] mit f(x) ≈ ziel (f monoton)."""
    for _ in range(schritte):
        m = 0.5 * (lo + hi)
        if (f(m) < ziel) == steigend:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


def ziel_in(wert, bereich):
    """Ziel innerhalb des Bereichs, oder None, wenn der Wert schon drin liegt."""
    lo, hi = bereich
    if lo <= wert <= hi:
        return None
    rand = (hi - lo) * RAND
    return lo + rand if wert < lo else hi - rand


def speichere(bild, pfad):
    if pfad.suffix == ".webp":
        bild.save(pfad, "WEBP", quality=92, alpha_quality=100, method=4)
    elif pfad.suffix == ".png":
        bild.save(pfad, optimize=True)
    else:
        bild.save(pfad, quality=92, optimize=True)


def gleiche_farbe_an(pfad, deckung, art, schreiben):
    bild = Image.open(pfad)
    modus = bild.mode
    rgb_k = farbwerte(klein(bild), deckung)
    l0, s0 = helligkeit(rgb_k), saettigung(rgb_k)
    t, k = 1.0, 1.0
    s_ziel = art["saett"] - 0.02 if s0 > art["saett"] else None
    if s_ziel is not None:
        t = suche(lambda x: saettigung(entsaettigen(rgb_k, x)), s_ziel, 0.0, 1.0)
    l_mitte = helligkeit(entsaettigen(rgb_k, t))
    l_ziel = ziel_in(l_mitte, art["albedo"])
    if l_ziel is not None:
        k = suche(lambda x: helligkeit(aufhellen(entsaettigen(rgb_k, t), x)), l_ziel, 0.05, 30.0)
    if t == 1.0 and k == 1.0:
        return None
    if schreiben:
        a = np.asarray(bild.convert("RGBA"), np.float32) / 255.0
        rgb = aufhellen(entsaettigen(a[..., :3], t), k)
        neu = np.concatenate([rgb, a[..., 3:]], -1)
        aus = Image.fromarray((np.clip(neu, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
        speichere(aus if modus == "RGBA" else aus.convert("RGB"), pfad)
    rgb_n = aufhellen(entsaettigen(rgb_k, t), k)
    return f"Helligkeit {l0:.0f}→{helligkeit(rgb_n):.0f}, Sättigung {s0:.2f}→{saettigung(rgb_n):.2f}"


def rauheit_mittel(bild, kanal):
    a = np.asarray(klein(bild), np.float32) / 255.0
    return float((a if a.ndim == 2 else a[..., kanal]).mean())


def gleiche_rauheit_an(pfad, kanal, art, schreiben):
    bild = Image.open(pfad)
    if bild.mode == "L":
        kanal = 0
    r0 = rauheit_mittel(bild, kanal)
    ziel = ziel_in(r0, art["rau"])
    if ziel is None:
        return None
    a_k = np.asarray(klein(bild), np.float32) / 255.0
    werte = a_k if a_k.ndim == 2 else a_k[..., kanal]
    d = suche(lambda x: float(np.clip(werte + x, 0, 1).mean()), ziel, -1.0, 1.0)
    if schreiben:
        a = np.asarray(bild, np.float32) / 255.0
        if a.ndim == 2:
            a = np.clip(a + d, 0, 1)
        else:
            a[..., kanal] = np.clip(a[..., kanal] + d, 0, 1)
        speichere(Image.fromarray((a * 255 + 0.5).astype(np.uint8), bild.mode), pfad)
    return f"Rauheit {r0:.2f}→{float(np.clip(werte + d, 0, 1).mean()):.2f}"


def alle(schreiben=True, nur=None):
    """Gleicht alle Farbtexturen (oder die unter den Pfaden in nur) an. Gibt die Zahl der geänderten Dateien zurück."""
    arten, zuordnung = lade_arten()
    geaendert = 0
    rau_erledigt = set()
    for pfad, deckung, rau, kanal in farbtexturen():
        rel = pfad.relative_to(WURZEL).as_posix()
        if nur and not any(rel.startswith(n) for n in nur):
            continue
        name = art_von(rel, zuordnung)
        if name is None:
            continue
        if name == "?":
            print(f"{rel}: keine Materialart (daten/materialarten.json ergänzen)")
            continue
        art = arten[name]
        meldungen = []
        m = gleiche_farbe_an(pfad, deckung, art, schreiben)
        if m:
            meldungen.append(m)
            geaendert += 1
        if rau is not None and rau not in rau_erledigt:
            rau_erledigt.add(rau)
            m = gleiche_rauheit_an(rau, kanal, art, schreiben)
            if m:
                meldungen.append(m)
                geaendert += 1
        if meldungen:
            print(f"{rel} ({name}): " + "; ".join(meldungen))
    print(("Geändert: " if schreiben else "Abweichend: ") + str(geaendert))
    return geaendert


if __name__ == "__main__":
    alle(schreiben="--pruefen" not in sys.argv)
