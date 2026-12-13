"""Umriss-Vergleich Menschenmodell gegen Vorlage (M1, 13.12.2026): vier Ansichten nebeneinander (vorn, rechts, hinten,
links) vor einfarbigem Grund. Je Ansicht Breite des Umrisses je Körperhöhe (0 = Scheitel, 1 = Sohle), dazu vorderer
und hinterer Rand in der Seitenansicht. Aufruf: python3 umriss_vergleich.py vorlage.png render.png [bild_aus.png]"""
import sys
import numpy as np
from PIL import Image

HOEHEN = {"Hals": 0.135, "Schulter": 0.185, "Brust": 0.25, "Taille": 0.38, "Hüfte": 0.47, "Schritt": 0.52,
          "Oberschenkel": 0.58, "Knie": 0.72, "Wade": 0.80, "Knöchel": 0.95}


def maske(datei):
    a = np.asarray(Image.open(datei).convert("RGB")).astype(float)
    # Grund je Zeile aus den Randspalten (Verlauf der Vorlage)
    grund = np.concatenate([a[:, :12], a[:, -12:]], axis=1).mean(axis=1, keepdims=True)
    d = np.abs(a - grund).sum(axis=2)
    return d > 45


def figuren(m):
    spalten = m.any(axis=0)
    teile, an = [], None
    for x, v in enumerate(spalten):
        if v and an is None:
            an = x
        if not v and an is not None:
            if x - an > 25:
                teile.append((an, x))
            an = None
    # nahe Stücke (Hand neben Körper) zusammenlegen, bis vier Figuren übrig sind
    while len(teile) > 4:
        i = min(range(len(teile) - 1), key=lambda k: teile[k + 1][0] - teile[k][1])
        teile[i] = (teile[i][0], teile[i + 1][1]); del teile[i + 1]
    return teile


def profil(m, x0, x1):
    f = m[:, x0:x1]
    zeilen = np.where(f.any(axis=1))[0]
    oben, unten = zeilen[0], zeilen[-1]
    h = unten - oben
    erg = {}
    for n, t in HOEHEN.items():
        y = int(oben + t * h)
        xs = np.where(f[y])[0]
        erg[n] = (xs[-1] - xs[0]) / h if len(xs) else 0, (xs[0]) / h, (xs[-1]) / h
    return erg, h


def lauf_mitte(zeile, mitte):
    """Breite des zusammenhängenden Stücks einer Zeile, das die Mitte enthält (Rumpf ohne abstehende Arme)."""
    xs = np.where(zeile)[0]
    if not zeile[mitte]:
        return 0
    l = mitte
    while l > 0 and zeile[l - 1]:
        l -= 1
    r = mitte
    while r < len(zeile) - 1 and zeile[r + 1]:
        r += 1
    return r - l + 1


def merkmale(m, x0, x1, seite):
    f = m[:, x0:x1]
    zs = np.where(f.any(axis=1))[0]
    oben, unten = zs[0], zs[-1]
    h = unten - oben
    fuss = np.where(f[unten - int(0.02 * h):unten].any(axis=0))[0]
    mitte = int(fuss.mean()) if not seite else None
    def breite(y):
        z = f[oben + y]
        if seite:
            xs = np.where(z)[0]
            return (xs[-1] - xs[0]) if len(xs) else 0
        c = mitte
        xs = np.where(z)[0]
        # Mitte des Rumpfs in dieser Zeile: Mittelpunkt des Stücks nahe der Fußmitte
        return lauf_mitte(z, c) if z[c] else 0
    def band(a, b, wahl):
        werte = [(breite(y), y) for y in range(int(a * h), int(b * h))]
        return wahl(werte)
    e = {}
    hals = band(0.08, 0.22, min); e["Hals"] = hals[0] / h
    if seite:
        e["Brust (tief)"] = band(0.18, 0.32, max)[0] / h
        e["Taille (tief)"] = band(0.33, 0.45, min)[0] / h
        e["Gesäß (tief)"] = band(0.44, 0.56, max)[0] / h
        e["Wade (tief)"] = band(0.72, 0.85, max)[0] / h
        e["Knöchel (tief)"] = band(0.86, 0.93, min)[0] / h
    else:
        e["Schulter+Arme"] = max(((np.where(f[oben + y])[0][-1] - np.where(f[oben + y])[0][0]) if f[oben + y].any() else 0)
                                 for y in range(int(0.14 * h), int(0.30 * h))) / h
        e["Brust"] = band(0.24, 0.30, max)[0] / h
        e["Taille"] = band(0.33, 0.45, min)[0] / h
        e["Hüfte"] = band(0.44, 0.52, max)[0] / h
        e["Halslage"] = hals[1] / h
    return e


def main():
    v, r = maske(sys.argv[1]), maske(sys.argv[2])
    fv, fr = figuren(v), figuren(r)
    for k, name in [(0, "vorn"), (1, "seitlich")]:
        a, b = merkmale(v, *fv[k], k == 1), merkmale(r, *fr[k], k == 1)
        print(f"-- {name}")
        for n in a:
            print(f"  {n:16} Vorlage {a[n]:.3f}  Modell {b[n]:.3f}  {100 * (b[n] - a[n]) / max(a[n], 1e-3):+5.0f}%")


def main_alt():
    v, r = maske(sys.argv[1]), maske(sys.argv[2])
    fv, fr = figuren(v), figuren(r)
    ans = ["vorn", "seite", "hinten", "seite2"]
    print(f"{'':14}" + "".join(f"{a:>22}" for a in ans[:2]))
    pv = [profil(v, *x) for x in fv]
    pr = [profil(r, *x) for x in fr]
    for n in HOEHEN:
        z = f"{n:14}"
        for k in range(2):
            a, b = pv[k][0][n][0], pr[k][0][n][0]
            z += f"   {a:5.3f} {b:5.3f} {100*(b-a)/max(a,1e-3):+5.0f}%"
        print(z)




def ueberlagern(vorlage, render, aus, bild_vorlage=None):
    """Vorlage als Bild, darüber der Umriss des Renders (cyan), auf gleiche Höhe (Sohle bis Scheitel) gebracht."""
    from PIL import ImageFilter
    v, r = maske(vorlage), maske(render)
    fv, fr = figuren(v), figuren(r)
    grund = Image.open(vorlage).convert("RGB")
    teile = []
    for (a0, a1), (b0, b1) in zip(fv, fr):
        zv = np.where(v[:, a0:a1].any(axis=1))[0]
        zr = np.where(r[:, b0:b1].any(axis=1))[0]
        hv, hr = zv[-1] - zv[0], zr[-1] - zr[0]
        s = hv / hr
        stueck = Image.fromarray((r[zr[0]:zr[-1] + 1, b0:b1] * 255).astype(np.uint8))
        stueck = stueck.resize((max(1, int((b1 - b0) * s)), hv + 1))
        rand = np.asarray(stueck.filter(ImageFilter.FIND_EDGES)) > 60
        # Mitte ausrichten: Schwerpunkt der Füße (unterste 3 %)
        fv_x = np.where(v[zv[-1] - int(0.03 * hv):zv[-1], a0:a1].any(axis=0))[0].mean() + a0
        sr = np.asarray(stueck) > 127
        fr_x = np.where(sr[-int(0.03 * hv):].any(axis=0))[0].mean()
        teile.append((rand, int(fv_x - fr_x), zv[0]))
    g = np.asarray(grund).copy()
    for rand, x0, y0 in teile:
        ys, xs = np.where(rand)
        ys, xs = ys + y0, xs + x0
        ok = (xs >= 0) & (xs < g.shape[1]) & (ys < g.shape[0])
        g[ys[ok], xs[ok]] = (0, 255, 255)
    Image.fromarray(g).save(aus)


if __name__ == "__main__" and len(sys.argv) > 3:
    ueberlagern(sys.argv[1], sys.argv[2], sys.argv[3])

if __name__ == "__main__" and len(sys.argv) == 3:
    main()
