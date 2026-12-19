"""Baut szenen/welt/region_riverlock.tscn. Aufruf: python3 werkzeuge/bau/region_riverlock.py

Riverlock nach dem Grundriss (docs/bilder/grundriss-riverlock.webp), ohne Drehung: Norden oben,
die Valn fließt von Norden nach Süden. 1 Bildpunkt des Plans = 0,25 m, Ursprung ist die Mitte des
Mittelbaus über dem Fluss (Bildpunkt 810, 420).
"""
from pathlib import Path
exec(open(Path(__file__).resolve().parent / "grundlage.py", encoding="utf-8").read())
lade_hoehen("gelaende_riverlock")

grundgeruest("gelaende_riverlock", '''region_id = "riverlock"
wasserspiegel = -10.0
wasser_meldung = "Die Valn ist zu reißend zum Schwimmen."
grenze_min = Vector2(-290, -190)
grenze_max = Vector2(290, 190)
grenze_meldung = "Hier endet die Valnschlucht. Weiter geht es nur mit Erlaubnis des Landkomturs."
karte_ursprung = Vector2(1016, 494)
karte_meter_pro_pixel = 60.0''', wasser_name="Valn", wasser_hoehe=-10, wasser_groesse=(700, 500),
             wasser_parameter="\nshader_parameter/loch_radius = 0.0")

PX = 0.25
def P(px, py):
    return (round((px - 810) * PX, 2), round((py - 420) * PX, 2))

def lerp2(a, b, t):
    return (round(a[0] + (b[0] - a[0]) * t, 2), round(a[1] + (b[1] - a[1]) * t, 2))

teil("teil_mauern.py")

# ---------- Westburg und Ostburg (burgbau.gd: Mauern mit Anlauf, Wehrgang, Zinnen; Rundtürme mit Kegeldach) ----------
# Die Mauerzüge folgen dem Grundriss. Die Höfe liegen auf der Terrasse in Höhe 0 (werkzeuge/gelaende_riverlock.gd),
# ihr Boden ist Burghof (blau in der Maske). Bauten aus steinbau(): begehbar, eingerichtet nach Zweck.
MAUER_H = 8.0          # Wehrgang über dem Gelände
TURM_R = 4.5
WEST = [P(298, 115), P(555, 115), P(555, 380), P(552, 480), P(520, 645), P(415, 642), P(395, 625), P(390, 552),
        P(225, 540), P(240, 280), P(282, 268)]
OST = [P(1080, 175), P(1400, 175), P(1405, 230), P(1480, 315), P(1485, 480), P(1480, 620), P(1450, 700), P(1090, 660)]


def rundtuerme(name, eltern, punkte, ueber=6.0):
    """Rundtürme mit Kegeldach an den Ecken des Mauerzugs."""
    werte = []
    for x, z in punkte:
        h_ = [H(x + dx, z + dz) for dx in (-TURM_R, 0, TURM_R) for dz in (-TURM_R, 0, TURM_R)]
        werte += [x, z, min(h_) - 2.5, max(h_) + MAUER_H + ueber, TURM_R, 1, round(TURM_R * 1.9, 2)]
    N(name, "Node3D", eltern, f"""script = ExtResource("28_burgbau")
tuerme = PackedFloat32Array({_zahlen(werte)})""")


def vierkant(x, z, seite, oben, richtung=(1.0, 0.0), dach=0):
    """Eckiger Turm für torbauten (dach 0: Zinnenkrone, 1: Zeltdach)."""
    h_ = [H(x + dx, z + dz) for dx in (-seite / 2, 0, seite / 2) for dz in (-seite / 2, 0, seite / 2)]
    return [x, z, richtung[0], richtung[1], min(h_) - 3, max(h_) + oben, seite, seite, 1, dach]


def mauertreppen(ring, ziele):
    """Treppen vom Hof senkrecht hinauf auf den Wehrgang, am Mauerstück des Rings nahe jedem Zielpunkt."""
    werte = []
    for zx, zz in ziele:
        st = min((m_ for m_ in MAUERSTUECKE if m_[0] == ring),
                 key=lambda m_: abstand_linie([(m_[1], m_[2]), (m_[3], m_[4])], zx, zz))
        _, ax, az, bx, bz, oben, dicke, aussen = st
        l_ = math.dist((ax, az), (bx, bz))
        t_ = max(0.0, min(1.0, ((zx - ax) * (bx - ax) + (zz - az) * (bz - az)) / (l_ * l_)))
        px, pz = ax + (bx - ax) * t_, az + (bz - az) * t_
        ix, iz = -aussen[0], -aussen[1]
        top = (px + ix * dicke / 2, pz + iz * dicke / 2)
        fuss_y = H(top[0] + ix * 3, top[1] + iz * 3)
        lauf = (oben + 0.62 - fuss_y) * 1.6
        werte += [round(top[0] + ix * lauf, 2), round(top[1] + iz * lauf, 2), round(fuss_y, 2),
                  round(top[0], 2), round(top[1], 2), round(oben + 0.62, 2), 2.4]
    return werte


def bau(name, eltern, x, z, laenge, breite, hoehe, gier, mat="Material_mauer", dach="Material_dach_schiefer", art=None,
        zweck=0, dachhoehe=None):
    """Begehbarer Steinbau (steinbau) mit der Tür auf lokal +x (Gier 0: Osten, 180: Westen, -90: Süden, 90: Norden)."""
    return steinbau(name, eltern, x, z, laenge, breite, hoehe, gier=gier, mat=mat, dach=dach, art=art, begehbar=True,
                    zweck=zweck, dachhoehe=dachhoehe)


# ---------- A: Westburg (Westufer) ----------
WB = "Westburg"
N(WB, "Node3D", ".")
# Tor 1 (Äußere Toranlage) in der Südmauer mit Tortürmen; das Tor zum Vorwerk (5) in der Ostmauer ohne, das Vorwerk
# ist dort der Torbau
mauerring(WB + "Mauer", WB, WEST, MAUER_H, dicke=2.5, geschlossen=True, mitte=(-95, -5),
          tore={4: (0.76, 5.0, ""), 2: (0.5, 4.0, "", None, False)})
rundtuerme(WB + "Tuerme", WB, [WEST[i] for i in (0, 1, 4, 8)])
# Eckturm (8): eckig mit Zeltdach an der Westecke, Bergfried (13): Vierkant mit Zinnenkrone hinter dem Saal
_ew = (WEST[10][0] - WEST[9][0], WEST[10][1] - WEST[9][1])
_ewl = math.hypot(*_ew)
N(WB + "Bergfried", "Node3D", WB, f"""script = ExtResource("28_burgbau")
torbauten = PackedFloat32Array({_zahlen(vierkant(*WEST[9], 8.0, MAUER_H + 7, (_ew[0] / _ewl, _ew[1] / _ewl), 1)
                                        + vierkant(-94, -31, 13.0, 30.0))})""")
bau("GrosserSaal", WB, -94, -14, 22, 10, 9, -90, art=1, zweck=3)
bau("Kuechen", WB, -110, -22, 16, 8, 6, 180, zweck=1)
bau("Kapelle", WB, -75, -45, 12, 8, 8, 0, mat="Material_hell", art=1)
bau("Stall1", WB, -104, -65, 14, 7, 4.5, -90, mat="Material_holz", dach="Material_dach", zweck=4)
bau("Stall2", WB, -78, -64, 12, 8, 4.5, -90, mat="Material_holz", dach="Material_dach", zweck=4)
bau("Stall3", WB, -120, -56, 10, 7, 4.5, 0, mat="Material_holz", dach="Material_dach", zweck=4)
bau("Stall4", WB, -120, -44, 10, 7, 4.5, 0, mat="Material_holz", dach="Material_dach", zweck=4)
bau("InnereWache", WB, -118, 14, 10, 8, 7, 0, zweck=2)
# 5 · Vorwerk: überdachter Durchgang von der Westburg zum Westlichen Tor des Mittelbaus
for k, z in enumerate([-1.25, 6.25]):
    box(f"VorwerkWand{k}", WB, -59.6, 3.5, z, 9.8, 11, 1.5, "Material_mauer")
box("VorwerkDecke", WB, -59.6, 6.5, 2.5, 9.8, 1, 9, "Material_mauer")
satteldach("VorwerkDach", WB, -59.6, 7.0, 2.5, 9.6, 9.8, 3.2, gier=90.0)

# ---------- C: Ostburg (Ostufer) ----------
OB = "Ostburg"
N(OB, "Node3D", ".")
# Tor 23 (Äußere Toranlage) in der Südmauer, das Tor zum Vorwerk (27) in der Westmauer
mauerring(OB + "Mauer", OB, OST, MAUER_H, dicke=2.5, geschlossen=True, mitte=(115, 5),
          tore={6: (0.194, 5.0, ""), 7: (0.474, 4.0, "", None, False)})
rundtuerme(OB + "Tuerme", OB, [OST[i] for i in (0, 1, 3, 4, 5, 7)])
N(OB + "Bergfried", "Node3D", OB, f"""script = ExtResource("28_burgbau")
torbauten = PackedFloat32Array({_zahlen(vierkant(108.75, -22, 13.0, 30.0))})""")
bau("GrosserSaal", OB, 108.75, -5, 22, 10, 9, -90, art=1, zweck=3)
bau("Kuechen", OB, 125, -20, 16, 8, 6, 0, zweck=1)
bau("Kapelle", OB, 116, 37.5, 14, 8, 8, 0, mat="Material_hell", art=1)
bau("InnereWache", OB, 121, 20, 10, 8, 7, -90, zweck=2)
bau("Stall1", OB, 80, -12, 14, 8, 4.5, 0, mat="Material_holz", dach="Material_dach", zweck=4)
bau("Stall2", OB, 100, -50, 12, 7, 4.5, -90, mat="Material_holz", dach="Material_dach", zweck=4)
bau("Stall3", OB, 130, -50, 10, 7, 4.5, -90, mat="Material_holz", dach="Material_dach", zweck=4)
for k, z in enumerate([-1.25, 6.25]):
    box(f"VorwerkWand{k}", OB, 61.7, 3.5, z, 13.4, 11, 1.5, "Material_mauer")
box("VorwerkDecke", OB, 61.7, 6.5, 2.5, 13.4, 1, 9, "Material_mauer")
satteldach("VorwerkDach", OB, 61.7, 7.0, 2.5, 9.6, 13.4, 3.2, gier=90.0)

# Treppen auf die Wehrgänge, je Burg zwei
N("Mauertreppen", "Node3D", ".", f"""script = ExtResource("28_burgbau")
treppen = PackedFloat32Array({_zahlen(mauertreppen(WB + "Mauer", [P(270, 543), P(555, 330)])
                                       + mauertreppen(OB + "Mauer", [(115, -61), P(1483, 560)]))})""")

# ---------- Ausstattung der Höfe (szenen/welt/ausstattung.gd; Art, x, y, z, Gier) ----------
# Nichts vor Türen, Toren, Treppen und auf dem Weg vom Vorwerk zum Äußeren Tor. Die Höhe setzt ausstattung.gd (auf_boden).
E("Script", "res://szenen/welt/ausstattung.gd", "29_ausstattung")
HOF_STUECKE = [
    # Westburg: Brunnen in der Hofmitte, Waffenhof (3) mit Zielscheiben, Wirtschaft an Küche und Ställen
    (10, -100, 0, 2, 0), (42, -136, 0, -6, 90), (42, -136, 0, 0, 90), (42, -136, 0, 6, 90), (13, -128, 0, -10, 90),
    (48, -128, 0, 8, 90), (12, -91, 0, -57, 90), (19, -87, 0, -55, 90), (18, -121, 0, -33, 0), (56, -118, 0, -66, 0),
    (11, -117, 0, -28, 90), (46, -119, 0, -17, 0), (0, -108, 0, -10.5, 0), (0, -109.6, 0, -11, 30), (1, -107.4, 0, -11.8, 15),
    (2, -110.2, 0, -9.4, 0), (44, -70, 0, -33, 0), (4, -72, 0, 35, 30), (14, -98, 0, 47, 0), (22, -95, 0, 40, 200),
    (23, -108, 0, -8.5, 90), (45, -122, 0, 2, 0), (67, -113.5, 0, 18.5, 0),
    # Ostburg: Brunnen am Saal, Ställe im Norden, Waffenhof (25), Händler am Waffenhof
    (10, 138, 0, 4, 0), (12, 115, 0, -44, 90), (19, 118, 0, -40, 0), (18, 82, 0, -28, 0), (56, 88, 0, -52, 0),
    (11, 133, 0, -26, 0), (46, 134, 0, -14, 0), (13, 152, 0, -16, 90), (13, 152, 0, -8, 90), (48, 152, 0, 0, 90),
    (0, 145, 0, 15, 0), (0, 146.4, 0, 16.2, 40), (1, 144, 0, 25.5, 10), (2, 145.6, 0, 26.4, 0), (4, 150, 0, 40, 0),
    (14, 136, 0, 58, 0), (44, 106, 0, 40, 90), (22, 125, 0, 55, 30), (23, 140, 0, -20, 0), (49, 85, 0, 40, 0),
    (67, 113, 0, 3.5, 0),
]
N("HofAusstattung", "Node3D", ".", "script = ExtResource(\"29_ausstattung\")\nstuecke = PackedFloat32Array("
  + ", ".join(f"{v:.5g}" for st_ in HOF_STUECKE for v in st_) + ")")

# ---------- B: Mittelbau über dem Fluss ----------
# Unten (-14 bis 0): Hafenhalle mit Kais und Stegen, Schiffsdurchfahrt durch Bögen im Süden.
# Mitte (0 bis 6): Zoll und Kontrolle, der Weg von Tor zu Tor. Oben (ab 6): Großer Saal und Wehrgang.
MB = "Mittelbau"
N(MB, "Node3D", ".")
X0, X1, Z0, Z1 = -55, 55, -20, 20
D = 1.5
box("Nordwand", MB, 0, -4, Z0 + D / 2, X1 - X0, 20, D, "Material_mauer")
N("Suedwand", "CSGCombiner3D", MB, "use_collision = true")
box("Wand", MB + "/Suedwand", 0, -4, Z1 - D / 2, X1 - X0, 20, D, "Material_mauer", kollision=False)
for k, x in enumerate([-24, -12, 0, 12, 24]):
    N(f"Bogen{k}", "CSGBox3D", MB + "/Suedwand", f"{T(x, -9, Z1 - D / 2)}\noperation = 2\nsize = Vector3(9, 10, 3)")
for name, x, tor in [("Westwand", X0 + D / 2, "14 · Westliches Tor"), ("Ostwand", X1 - D / 2, "22 · Östliches Tor")]:
    N(name, "CSGCombiner3D", MB, "use_collision = true")
    box("Wand", f"{MB}/{name}", x, -4, 0, D, 20, Z1 - Z0, "Material_mauer", kollision=False)
    N("Tor", "CSGBox3D", f"{MB}/{name}", f"{T(x, 2.25, 2.5)}\noperation = 2\nsize = Vector3(3, 4.5, 5)")
# Ecktürme: Rundtürme mit Kegeldach (burgbau.gd), vom Flussbett bis über den Wehrgang
N("Ecktuerme", "Node3D", MB, f"""script = ExtResource("28_burgbau")
tuerme = PackedFloat32Array({_zahlen([v for x, z in [(-52.5, -19.5), (51, -19.5), (-52, 18.75), (50.5, 18.75)]
                                      for v in (x, z, -15.0, 14.0, 4.5, 1, 8.5)])})""")

# Unteres Geschoss: Kais, Steg an der Nordwand, zwei Bootsstege
KAI = -8.5
box("KaiWest", MB, -43.75, (KAI - 14) / 2, 0, 19.5, KAI + 14, 37, "Material_kai")
box("KaiOst", MB, 43.75, (KAI - 14) / 2, 0, 19.5, KAI + 14, 37, "Material_kai")
box("KaiNord", MB, 0, (KAI - 14) / 2, -16.75, 68, KAI + 14, 3.5, "Material_kai")
for k, x in enumerate([-10, 10]):
    box(f"Steg{k}", MB, x, KAI - 0.3, -2.5, 3, 0.6, 25, "Material_holz")
    for j, z in enumerate([-8, 2, 9]):
        zyl(f"Pfahl{k}_{j}", MB, x + 1.6, -11.5, z, 0.25, 6, "Material_holz", 6)
for k, x in enumerate([-40, 0, 40]):
    licht(f"LichtUnten{k}", MB, x, -3, 0, 22)
for k, (x, z, g) in enumerate([(0, -1, 90), (-21, -3, 90)]):
    box(f"Boot{k}", MB, x, -9.7, z, 12, 1.6, 3.4, "Material_holz", gier=g)
    zyl(f"Mast{k}", MB, x, -5.5, z, 0.2, 7, "Material_holz", 6, False)
for k, (x, z) in enumerate([(-48, -14), (-48, -10), (-50, -12), (47, 12), (49, 12), (48, 9)]):
    box(f"Fass{k}", MB, x, KAI + 0.6, z, 1.2, 1.2, 1.2, "Material_holz")
# Rampe vom Westkai hinauf ins Mittelgeschoss, mit Loch im Boden und Geländer
rampe("RampeUnten", MB, (-40, KAI, 14), (-40, 0, -12), 3.2)

# Mittleres Geschoss: Boden mit zwei Durchbrüchen für die Rampen
N("BodenMitte", "CSGCombiner3D", MB, "use_collision = true")
box("Platte", MB + "/BodenMitte", 0, -0.3, 0, X1 - X0 - 2 * D, 0.6, Z1 - Z0 - 2 * D, "Material_boden", kollision=False)
N("Loch", "CSGBox3D", MB + "/BodenMitte", f"{T(-40, -0.3, -7.5)}\noperation = 2\nsize = Vector3(3.6, 2, 9)")
box("GelaenderW", MB, -42.05, 0.55, -7.35, 0.3, 1.1, 9.3, "Material_holz")
box("GelaenderO", MB, -37.95, 0.55, -7.35, 0.3, 1.1, 9.3, "Material_holz")
box("GelaenderS", MB, -40, 0.55, -2.85, 4.4, 1.1, 0.3, "Material_holz")
# Trennwände mit Türen auf der Linie des Weges (z = 2.5); bei x = 30 zusätzlich Platz für die Rampe nach oben
for k, x in enumerate([-30, -16, 16, 30]):
    pfad = f"{MB}/Trennwand{k}"
    N(f"Trennwand{k}", "CSGCombiner3D", MB, "use_collision = true")
    z0 = -14 if x == 30 else Z0 + D
    box("Wand", pfad, x, 3, (z0 + Z1 - D) / 2, 0.6, 6, Z1 - D - z0, "Material_hell", kollision=False)
    N("Tuer", "CSGBox3D", pfad, f"{T(x, 1.5, 2.5)}\noperation = 2\nsize = Vector3(2, 3, 3)")
for name, x, text in [("Lager", -42, "17 · Lager & Kontrollräume"), ("Wachstube", -23, "18 · Wachstube"),
                      ("Verwaltung", 0, "19 · Zoll & Verwaltung"), ("Kontrolle", 23, "17 · Kontrollraum"),
                      ("LagerOst", 42, "17 · Lager")]:
    licht(f"Licht{name}", MB, x, 4.6, 6, 16)
for k, (x, z) in enumerate([(-50, 12), (-48, 15), (-46, 12), (-50, -15), (36, 12), (38, 15), (48, 14)]):
    box(f"Kiste{k}", MB, x, 0.6, z, 1.6, 1.2, 1.6, "Material_holz")
box("Wachtisch", MB, -23, 0.45, -8, 3, 0.9, 1.4, "Material_holz")
box("Waffenregal", MB, -28.5, 1.0, -12, 0.5, 2.0, 4, "Material_metall")
box("Zolltisch", MB, 0, 0.45, -4.5, 6, 0.9, 1.2, "Material_holz")
box("Waage", MB, 23, 0.6, -6, 2.0, 1.2, 2.0, "Material_metall")
# Rampe im östlichen Lager an der Nordwand hinauf ins obere Geschoss
rampe("RampeOben", MB, (20, 0, -16), (46, 6, -16), 3.2)

# Oberes Geschoss: Großer Saal (Ratssaal) in der Mitte, rundum der Wehrgang
N("BodenOben", "CSGCombiner3D", MB, "use_collision = true")
box("Platte", MB + "/BodenOben", 0, 5.7, 0, X1 - X0 - 2 * D, 0.6, Z1 - Z0 - 2 * D, "Material_boden", kollision=False)
N("Loch", "CSGBox3D", MB + "/BodenOben", f"{T(40.1, 5.7, -16)}\noperation = 2\nsize = Vector3(12.2, 2, 3.8)")
box("GelaenderObenS", MB, 40, 6.55, -13.95, 12.4, 1.1, 0.3, "Material_holz")
box("GelaenderObenW", MB, 33.85, 6.55, -16.2, 0.3, 1.1, 4.5, "Material_holz")
for name, x, z, sx, sz in [("BrustwehrNord", 0, Z0 + 0.4, X1 - X0, 0.8), ("BrustwehrSued", 0, Z1 - 0.4, X1 - X0, 0.8),
                           ("BrustwehrWest", X0 + 0.4, 0, 0.8, Z1 - Z0), ("BrustwehrOst", X1 - 0.4, 0, 0.8, Z1 - Z0)]:
    box(name, MB, x, 6.6, z, sx, 1.2, sz, "Material_mauer")
for (x1, z1, x2, z2, ax, az) in [(X0, Z0 + 0.4, X1, Z0 + 0.4, 0, -1), (X0, Z1 - 0.4, X1, Z1 - 0.4, 0, 1),
                                 (X0 + 0.4, Z0, X0 + 0.4, Z1, -1, 0), (X1 - 0.4, Z0, X1 - 0.4, Z1, 1, 0)]:
    # ohne die Stücke in den Ecktürmen
    zinnen_auf(x1 + (5 if x1 == x2 else 5) * (1 if x1 != x2 else 0), z1 + 5 * (1 if z1 != z2 else 0),
               x2 - 5 * (1 if x1 != x2 else 0), z2 - 5 * (1 if z1 != z2 else 0), 6.6, ax, az, rand=0.0)
zinnen_schreiben(MB)
OBEN = MB + "/Oben"
N("Oben", "Node3D", MB, T(0, 6, 0))
raum_lokal("GrosserSaal", OBEN, -30, -12, 30, 12, 7, [("W", 0), ("O", 0)], licht=True)
box("Ratstisch", OBEN, 0, 0.45, -3, 14, 0.9, 3, "Material_holz")
for k in range(6):
    box(f"StuhlN{k}", OBEN, -6 + k * 2.4, 0.55, -5.2, 0.8, 1.1, 0.8, "Material_holz")
    box(f"StuhlS{k}", OBEN, -6 + k * 2.4, 0.55, -0.8, 0.8, 1.1, 0.8, "Material_holz")
box("Wandteppich", OBEN, 0, 3.5, -11.3, 8, 3, 0.1, "Material_stoff", kollision=False)
licht("LichtSaal2", OBEN, 18, 5.5, 0, 16)
licht("LichtSaal3", OBEN, -18, 5.5, 0, 16)
satteldach("SaalDach", OBEN, 0, 7.0, 0, 24.4, 60.4, 6.5, gier=90.0)

# Kettensperren von den südlichen Tortürmen zu den Ufern (zur Zierde, ohne Kollision)
for k, (a, b) in enumerate([((-52, -2, 19), (-62.5, -9.6, 86)), ((50.5, -2, 19), (57.5, -9.6, 86))]):
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    waag = math.hypot(dx, dz)
    N(f"Kette{k}", "CSGBox3D", MB, f"""{T_kipp(round((a[0] + b[0]) / 2, 2), round((a[1] + b[1]) / 2, 2), round((a[2] + b[2]) / 2, 2), gier_zu(dx / waag, dz / waag), math.degrees(math.atan2(dy, waag)))}
size = Vector3({round(math.hypot(waag, dy), 2)}, 0.35, 0.35)
material = SubResource("Material_metall")""")
    zyl(f"Anker{k}", MB, b[0], -8.5, b[2], 0.8, 3, "Material_mauer", 8)
for k, (x, z, g) in enumerate([(-18, 55, 80), (24, 72, 100)]):
    box(f"Flussboot{k}", MB, x, -9.7, z, 12, 1.6, 3.4, "Material_holz", gier=g)
    zyl(f"FlussbootMast{k}", MB, x, -5.5, z, 0.2, 7, "Material_holz", 6, False)

# ---------- Personen ----------
N("Personen", "Node3D", ".")
person("Lotsin", "Personen", -44, KAI, 8, "Lotsin Wenna Kroll", "lotsin", 0, "0.2, 0.24, 0.3, 1", gier=-90)
person("TorwacheWestburg", "Personen", -89, 0, 49, "Torwächter Joost Mahr", "torwache_riverlock", 0, "0.35, 0.3, 0.15, 1", gier=180)
person("Zoellnerin", "Personen", 0, 0, -6.6, "Zöllnerin Mette Ruhl", "zoellnerin_riverlock", 0, "0.3, 0.32, 0.2, 1", gier=180,
       sichtbar_wenn="abschnitt!=nacht")  # nachts ist der Zoll geschlossen
person("ZollherrFalk", "Personen", 0, 6, -6.4, "Zollherr Hendrik Falk", "zollherr_falk", 0, "0.4, 0.3, 0.12, 1", gier=180)
# Ein Gesandter aus Valdrenn (als Salzhändler) verhandelt in der Ostburg mit dem Schreiber des Zollherrn.
person("Gesandter", "Personen", 140, 0, 20, "Orm Velsch, Händler aus Salzhain", "gesandter_valdrenn", 0, "0.45, 0.38, 0.22, 1")
person("Schreiber", "Personen", 140, 0, 22.2, "Schreiber Lukas Dorn", "schreiber_falk", 0, "0.3, 0.28, 0.24, 1",
       sichtbar_wenn="!kette_entschieden")
gespraech("GesandterUndSchreiber", "Gesandter", "Schreiber", [
    ("a", "Der König zahlt in Gold, nicht in Versprechen. Hundert Gulden für eine Nacht, in der die Kette im Wasser liegt."),
    ("b", "Der Zollherr sagt weder ja noch nein. Er will wissen, wann."),
    ("a", "Wenn das Korn reif ist. Und wenn der Beobachter des Ordens in Drachenstein sitzt statt hier."),
    ("b", "Dann sorgt dafür, dass er gerufen wird. Ich habe nichts gesagt."),
], "", "beobachtung_kette",
   "Belauscht in Riverlock: Ein Gesandter aus Valdrenn bietet hundert Gulden für eine Nacht, in der die Kette im Wasser liegt. Der Schreiber des Zollherrn verhandelt mit.",
   (140, 1, 21.1))
person("Beobachter", "Personen", -9, 6, -6.4, "Beobachter Aldo Venn", "beobachter_riverlock", 2, "0.1, 0.1, 0.12, 1", gier=180)

# Akt II, Nachrichtenkette: Das Pult des Schreibers im Zollraum. Tagsüber sitzt die Zöllnerin daneben.
N("PultDorn", "StaticBody3D", "Personen", f"""{T(-6, 0, -1)}
script = ExtResource("24_durchsuchbar")
anzeige_name = "Pult des Schreibers"
aktion_text = "Heimlich durchsuchen"
dialog_id = "pult_dorn"
bedingung = "kette_beobachter,!beweis_entwurf"
waechter = NodePath("../Zoellnerin")""")
box("Platte", "Personen/PultDorn", 0, 0.5, 0, 1.4, 1.0, 0.8, "Material_holz", kollision=False)
S('''[sub_resource type="BoxShape3D" id="PultForm"]
size = Vector3(1.4, 1.0, 0.8)''')
N("Form", "CollisionShape3D", "Personen/PultDorn", f"""{T(0, 0.5, 0)}
shape = SubResource("PultForm")""")

# ---------- Orte ----------
N("Orte", "Node3D", ".")
for i, (name, untertitel, x, y, z, sx, sy, sz) in enumerate([
    ("Riverlock", "Tor und Mund. Die Brücke ist der einzige Übergang.", 10, 0, 0, 340, 80, 170),
    ("Westburg", "Riverlock, Westufer", -100, 2, -10, 100, 20, 145),
    ("Ostburg", "Riverlock, Ostufer. Hier beginnt die Straße nach Valdrenn.", 115, 2, 5, 110, 20, 145),
    ("Mittelbau", "Zoll und Kontrolle über der Valn", 0, 3, 0, 108, 5.6, 38),
    ("Hafenhalle", "Unter der Brücke legen die Boote an.", 0, -6, 0, 106, 6, 38),
    ("Großer Saal", "Hier verhandelt der Zollherr. Der Beobachter des Ordens hört zu.", 0, 9, 0, 58, 6, 22),
]):
    bereich(f"Form_ort{i+1}", sx, sy, sz)
    N(f"Ort{i+1}", "Area3D", "Orte", f'''{T(x, y, z)}
script = ExtResource("13_ort")
ortsname = "{name}"
untertitel = "{untertitel}"''')
    N("Form", "CollisionShape3D", f"Orte/Ort{i+1}", f'shape = SubResource("Form_ort{i+1}")')

# ---------- Bewuchs: Burgen und Brücke bleiben frei ----------
bewuchs(frei_rechtecke=[(-100, -10, 110, 155), (115, 5, 120, 155), (0, 0, 120, 50)], wald_anteil=0.3, nadel_anteil=0.7)

# ---------- Sprungpunkte (Entwicklermenü, F10) ----------
N("Sprungpunkte", "Node3D", ".")
for name, x, y, z in [("Hafenhalle (Ankunft)", -46, -8.0, 4), ("Mittelbau, Zoll", 0, 0.5, 8), ("Großer Saal", -20, 6.5, 6),
                      ("Westburg, Tor", -90, 0.5, 46), ("Westburg, Hof", -80, 0.5, 0), ("Ostburg, Hof", 90, 0.5, 22),
                      ("Ostburg, Tor", 141, 0.5, 64)]:
    N(name.replace(",", "").replace(" ", "_").replace("(", "").replace(")", ""), "Marker3D", "Sprungpunkte",
      f'{T(x, y, z)}\nmetadata/anzeige = "{name}"')

# ---------- Ankunft per Schiff, Spieler und Oberfläche ----------
N("Ankuenfte", "Node3D", ".")
N("von_drachenstein", "Marker3D", "Ankuenfte", T(-46, KAI + 0.2, 4, 180), extra='groups=["ankunft"]')
N("von_ashenveil", "Marker3D", "Ankuenfte", T(-92.4, round(H(-92.4, 70) + 0.2, 2), 70), extra='groups=["ankunft"]')
ankunft("von_nordstrasse", -262, 115.6, -90)
ankunft("heilstube", -80, 0)
ankunft("von_suedstrasse", -163, 165, 0)
uebergang("ZurNordstrasse", (-280, round(H(-280, 116.5) + 2, 2), 116.5), (16, 40, 30), "nordstrasse", "von_riverlock",
          (-255, round(H(-255, 115) + 0.5, 2), 115), bedingung="")
uebergang("ZurSuedstrasse", (-161.6, round(H(-161.6, 184) + 2, 2), 184), (30, 40, 16), "suedstrasse", "von_riverlock",
          (-164, round(H(-164, 158) + 0.5, 2), 158), bedingung="")
schild("SchildNordstrasse", ".", -250, round(H(-250, 108) + 3, 2), 108, "Nordstraße → Drachenstein 225 km", 48)
schild("SchildSuedstrasse", ".", -172, round(H(-172, 150) + 3, 2), 150, "Südstraße → Ashenveil 185 km", 48)
spieler_und_oberflaeche(-80, 0, 0)
schreibe("region_riverlock.tscn")
