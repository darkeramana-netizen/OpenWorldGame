"""Stil-Inventur (docs/stil-vorgabe.md, Abschnitt 4): misst die Farb- und Rauheitstexturen aller Assets.

Aufruf: python3 werkzeuge/stil_messen.py [--md AUSGABE.md]

Je Farbtextur: mittlere sRGB-Helligkeit (Luma, nur deckende Pixel), mittlere Sättigung (HSV), Kantenlänge; je
Rauheitstextur der Mittelwert. Gruppiert nach Herkunft (Ordner). Die Werte sind die der Texturen; Tönungen, die ein
Material oder Skript darüber legt (albedo_color, Farbe der Tracht), sind nicht enthalten.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

WURZEL = Path(__file__).resolve().parents[1]
FARBE = re.compile(r"(diff|albedo|_col(or)?[._]|_farbe|basecolor|base_color)", re.I)
RAU = re.compile(r"(rough|_rau[._])", re.I)
BILDER = {".png", ".jpg", ".jpeg", ".webp"}


def messen(pfad, groesse=256):
    bild = Image.open(pfad)
    kante = max(bild.size)
    bild.thumbnail((groesse, groesse))
    a = np.asarray(bild.convert("RGBA"), np.float32) / 255.0
    deckend = a[..., 3] > 0.5
    if deckend.sum() < 16:
        return None
    rgb = a[..., :3][deckend]
    luma = 255.0 * (0.2126 * rgb[:, 0] + 0.7152 * rgb[:, 1] + 0.0722 * rgb[:, 2])
    hoch, tief = rgb.max(1), rgb.min(1)
    saett = np.where(hoch > 1e-4, (hoch - tief) / np.maximum(hoch, 1e-4), 0.0)
    return {"luma": float(luma.mean()), "luma_p5": float(np.percentile(luma, 5)),
            "luma_p95": float(np.percentile(luma, 95)), "saett": float(saett.mean()), "kante": kante}


def herkunft(rel):
    teile = rel.parts
    if teile[0] == "texturen":
        return "texturen (Gelände und Bauten)"
    if teile[0] == "modelle" and len(teile) > 2:
        if teile[1] == "figuren":
            # Dateien direkt in modelle/figuren/ sind die Quaternius-Figuren (modelle/QUELLEN.md)
            return "modelle/figuren/" + teile[2] if len(teile) > 3 else "modelle/figuren (Quaternius)"
        return "modelle/" + teile[1]
    return "/".join(teile[:2])


def main():
    zeilen = []
    for p in sorted(WURZEL.rglob("*")):
        if p.suffix.lower() not in BILDER or ".godot" in p.parts or p.parts[len(WURZEL.parts)] in ("docs", "tests"):
            continue
        rel = p.relative_to(WURZEL)
        art = "farbe" if FARBE.search(p.name) else "rau" if RAU.search(p.name) else None
        if art is None:
            continue
        m = messen(p)
        if m:
            zeilen.append((herkunft(rel), art, str(rel), m))
    gruppen = {}
    for g, art, rel, m in zeilen:
        gruppen.setdefault(g, {"farbe": [], "rau": []})[art].append((rel, m))
    aus = ["| Herkunft | Farbtexturen | Helligkeit Mittel (Spanne) | Sättigung | Rauheit Mittel | Kante px |",
           "|---|---|---|---|---|---|"]
    for g in sorted(gruppen):
        f, r = gruppen[g]["farbe"], gruppen[g]["rau"]
        if not f:
            continue
        l = [m["luma"] for _, m in f]
        s = [m["saett"] for _, m in f]
        k = [m["kante"] for _, m in f]
        rr = f"{np.mean([m['luma'] for _, m in r]) / 255:.2f}" if r else "–"
        aus.append(f"| {g} | {len(f)} | {np.mean(l):.0f} ({min(l):.0f}–{max(l):.0f}) | {np.mean(s):.2f} | {rr} | "
                   f"{int(np.median(k))} |")
    aus += ["", "| Textur | Helligkeit | p5–p95 | Sättigung |", "|---|---|---|---|"]
    for g, art, rel, m in sorted(zeilen):
        if art == "farbe":
            aus.append(f"| {rel} | {m['luma']:.0f} | {m['luma_p5']:.0f}–{m['luma_p95']:.0f} | {m['saett']:.2f} |")
    text = "\n".join(aus)
    if "--md" in sys.argv:
        Path(sys.argv[sys.argv.index("--md") + 1]).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
