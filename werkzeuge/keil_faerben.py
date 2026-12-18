"""Weiße Fläche eines Kleidungsbildes in einem Rechteck im Ton des umgebenden Stoffs einfärben (etwas dunkler, wie die
Innenseite einer Falte).

Aufruf: python3 werkzeuge/keil_faerben.py <eingabe.png> <ausgabe.png> <x0,y0,x1,y1> [helligkeit]

Rechteck in Bruchteilen der Bildgröße (0..1, y von oben). Für das Kleid der Bürgerin (kleid_lang): Sein Rock hat vorn
einen weißen Keil in einer tiefen Falte. Im Stand liegt er verborgen, beim Sitzen und Knien öffnet sich die Falte und
er leuchtete als weißer Streifen zwischen den Knien und über dem Schienbein (18.12.2026). Weiß sind Bildpunkte mit
allen Kanälen über 0,75 und zwei Bildpunkte Rand (Mischtöne der Kante); ihr neuer Ton ist das Mittel des farbigen Stoffs ringsum (etwa 40 Bildpunkte), mal
helligkeit (Vorgabe 0,8), mit der feinen Helligkeitsschwankung des Weißen.
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, gaussian_filter


def keil_faerben(bild, kasten, helligkeit=0.8):
    rgb = bild[..., :3]
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = kasten
    im_kasten = np.zeros((h, w), bool)
    im_kasten[int(y0 * h):int(np.ceil(y1 * h)), int(x0 * w):int(np.ceil(x1 * w))] = True
    weiss = (rgb.min(2) > 0.75) & im_kasten
    kern = weiss.copy()
    # die geglättete Kante zum Stoff (Mischtöne) mitnehmen, sonst bleibt eine helle Linie
    weiss = binary_dilation(weiss, iterations=2) & im_kasten
    stoff = (rgb.max(2) > 0.1) & (rgb.min(2) <= 0.75)
    f = stoff.astype(np.float64)
    nenner = np.maximum(gaussian_filter(f, 40), 1e-4)
    ton = np.stack([gaussian_filter(rgb[..., k] * f, 40) / nenner for k in range(3)], -1)
    # feine Schwankung des Weißen (Gewebe, Schattierung im Bild) erhalten
    hell = rgb.mean(2) / np.maximum(gaussian_filter(np.where(kern, rgb.mean(2), 0.0), 8)
                                    / np.maximum(gaussian_filter(kern.astype(np.float64), 8), 1e-4), 1e-3)
    hell = np.where(kern, hell, 1.0)
    neu = np.clip(ton * helligkeit * hell[..., None], 0.0, 1.0)
    aus = bild.copy()
    aus[..., :3] = np.where(weiss[..., None], neu, rgb)
    return aus, int(weiss.sum())


if __name__ == "__main__":
    ein, aus_d, k = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
    hellig = float(sys.argv[4]) if len(sys.argv) > 4 else 0.8
    b = Image.open(ein)
    modus = b.mode
    a = np.asarray(b.convert("RGBA"), np.float64) / 255.0
    erg, n = keil_faerben(a, k, hellig)
    Image.fromarray((erg * 255.0 + 0.5).astype(np.uint8), "RGBA").convert(modus).save(aus_d)
    print(f"{n} Bildpunkte eingefärbt: {aus_d}")
