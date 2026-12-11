# ---------- Naturdetails rund um Drachenstein (szenen/welt/felsen.gd) ----------
# Fotoscans von Poly Haven (modelle/natur/, CC0) und eigene Pilze (werkzeuge/pilze_erzeugen.py): umgestürzte Stämme mit
# Pilzen und Moos, Wurzelstöcke, Sträucher, Farne, Brennnesseln und trockene Äste. Sie liegen gehäuft in Waldflecken
# (eigenes Rauschen) und an Waldrändern, nicht in Stadt, Burgbezirk und Hafen, nicht auf Wegen und nicht im Wasser.
# Wird aus region_drachenstein.py nach teil_felsen.py ausgeführt (nutzt _frei, _wege, _tore, _gefaelle, _abstand).

NATURMODELLE = [
    "res://modelle/natur/dead_tree_trunk/dead_tree_trunk.gltf",            # 0 dünner Stamm, 3 m
    "res://modelle/natur/dead_tree_trunk_02/dead_tree_trunk_02.gltf",      # 1 dicker Stamm, 4 m
    "res://modelle/natur/root_cluster_01/root_cluster_01.gltf",            # 2 Wurzelstock
    "res://modelle/natur/dry_branches_medium_01/dry_branches_medium_01.gltf#0",
    "res://modelle/natur/dry_branches_medium_01/dry_branches_medium_01.gltf#1",
    "res://modelle/natur/dry_branches_medium_01/dry_branches_medium_01.gltf#2",
    "res://modelle/natur/pilze/pilze.gltf#0",                              # 6 Hallimasch
    "res://modelle/natur/pilze/pilze.gltf#1",                              # 7 Fliegenpilz
    "res://modelle/natur/pilze/pilze.gltf#2",                              # 8 Baumschwamm
] + [f"res://modelle/natur/shrub_02/shrub_02.gltf#{k}" for k in range(4)] \
  + [f"res://modelle/natur/shrub_03/shrub_03.gltf#{k}" for k in range(4)] \
  + ["res://modelle/natur/shrub_04/shrub_04.gltf"] \
  + [f"res://modelle/natur/nettle_plant/nettle_plant.gltf#{k}" for k in range(6)] \
  + [f"res://modelle/pflanzen/fern_02/fern_02.gltf#{k}" for k in range(4)] \
  + [f"res://modelle/pflanzen/moss_01/moss_01.gltf#{k}" for k in range(12)] \
  + [f"res://modelle/pflanzen/grass_medium_01/grass_medium_01.gltf#{k}" for k in range(17)]
STAMM, STAMM_DICK, WURZEL = 0, 1, 2
AESTE = [3, 4, 5]
HALLIMASCH, FLIEGENPILZ, SCHWAMM = 6, 7, 8
STRAUCH_GROSS = list(range(9, 13))
STRAUCH_KLEIN = list(range(13, 17)) + [17]
NESSEL = list(range(18, 24))
FARN_N = list(range(24, 28))
MOOS_N = list(range(28, 40))
GRAS_N = list(range(40, 57))

random.seed(2207)
_ring = WL(PD.RINGMAUER)


def _rauschen(x, z, f, saat):
    """Weiches Wertrauschen 0..1 (für Waldflecken)."""
    def zufall(i, j):
        return ((math.sin(i * 127.1 + j * 311.7 + saat * 74.7) * 43758.5453) % 1.0 + 1.0) % 1.0
    gx, gz = x * f, z * f
    i, j = math.floor(gx), math.floor(gz)
    u, v = gx - i, gz - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a, b = zufall(i, j), zufall(i + 1, j)
    c, d = zufall(i, j + 1), zufall(i + 1, j + 1)
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def _wald(x, z):
    return _rauschen(x, z, 0.012, 1) * 0.65 + _rauschen(x, z, 0.04, 2) * 0.35


NATUR = []


def _setze(m, x, y, z, gier, neigung, groesse):
    if m in NESSEL:
        groesse *= 3.0      # die Teile des Nesselmodells sind nur etwa 15 cm groß
    NATUR.append((m, round(x, 2), round(y, 2), round(z, 2), round(gier, 1), round(neigung, 1), round(groesse, 2)))


for gx in range(-360, 330, 3):
    for gz in range(-520, 555, 3):
        x, z = gx + random.uniform(-1.4, 1.4), gz + random.uniform(-1.4, 1.4)
        h = H(x, z)
        if h < -18.0 or h > 60:
            continue
        s = _gefaelle(x, z)[2]
        if s > 0.6:
            continue
        w = _wald(x, z)
        if w < 0.42 and random.random() > 0.15:
            continue
        im_zwinger = im_vieleck((x, z), _ring)
        if any(im_vieleck((x, z), v) for v in _frei) or (im_zwinger and (random.random() > 0.35 or s > 0.45)):
            continue
        if _abstand((x, z), _wege) < 4.0 or min(math.dist((x, z), t) for t in _tore) < 8.0:
            continue
        dicht = max(0.0, (w - 0.42) / 0.58)
        wurf = random.random()
        if im_zwinger:
            # im Zwinger: Gras, Nesseln und kleine Sträucher, nah an Mauern und Felsen dichter
            if wurf < 0.25:
                _setze(random.choice(STRAUCH_KLEIN + NESSEL + FARN_N), x, h - 0.05, z, random.uniform(0, 360), 0,
                       random.uniform(0.8, 1.3))
            continue
        if wurf < 0.012 * (0.3 + dicht):
            # umgestürzter Stamm (nur auf flachem Boden, sonst schwebt ein Ende): daneben Pilze am Boden, Moospolster,
            # an der Flanke Baumschwämme. Oberkante des Stamms über seinem Ursprung: dick 0,73, dünn 0,26 (je Größe 1).
            if s > 0.22:
                continue
            m = random.choice([STAMM, STAMM_DICK, STAMM_DICK])
            g = random.uniform(0.9, 1.5) if m == STAMM_DICK else random.uniform(1.2, 2.2)
            gier = random.uniform(0, 360)
            dicke = (1.06 if m == STAMM_DICK else 0.29) * g
            y_stamm = h - dicke * 0.2
            _setze(m, x, y_stamm, z, gier, 0, g)
            a = math.radians(gier)
            lx, lz = math.cos(a), -math.sin(a)          # entlang des Stamms (lokal x)
            laenge = (4.05 if m == STAMM_DICK else 3.05) * g
            for _ in range(random.randint(2, 6)):
                t = random.uniform(-0.4, 0.4) * laenge
                seite = random.choice((-1, 1))
                art = random.choice([HALLIMASCH, HALLIMASCH, SCHWAMM, MOOS_N[0], FLIEGENPILZ])
                if art == SCHWAMM and m == STAMM_DICK:
                    px, pz = x + lx * t - lz * dicke * 0.47 * seite, z + lz * t + lx * dicke * 0.47 * seite
                    _setze(SCHWAMM, px, y_stamm + 0.35 * g, pz, math.degrees(math.atan2(-lz * seite, lx * seite)) + 90, 0,
                           random.uniform(1.0, 1.8))
                else:
                    # am Boden direkt neben dem Stamm
                    abstand = dicke * 0.5 + random.uniform(0.05, 0.35)
                    px, pz = x + lx * t - lz * abstand * seite, z + lz * t + lx * abstand * seite
                    hb = H(px, pz)
                    if art == MOOS_N[0]:
                        _setze(random.choice(MOOS_N), px, hb - 0.01, pz, random.uniform(0, 360), 0, random.uniform(18, 30))
                    else:
                        _setze(HALLIMASCH if art == SCHWAMM else art, px, hb - 0.02, pz, random.uniform(0, 360), 0,
                               random.uniform(1.0, 1.6))
            # Brennnesseln und Farn am Stamm
            for _ in range(random.randint(1, 4)):
                t = random.uniform(-0.5, 0.5) * laenge
                seite = random.choice((-1, 1)) * random.uniform(0.6, 1.4)
                px, pz = x + lx * t - lz * seite, z + lz * t + lx * seite
                _setze(random.choice(NESSEL + FARN_N), px, H(px, pz) - 0.05, pz, random.uniform(0, 360), 0,
                       random.uniform(0.8, 1.4))
        elif wurf < 0.018 * (0.3 + dicht):
            # (Wurzelstock entfällt: flach auf dem Waldboden wirkte der Scan wie eine braune Erdplatte, Rückmeldung
            # 26.11.2026; der Zufall läuft gleich weiter, damit alles andere an seinem Platz bleibt)
            random.uniform(0, 360); random.uniform(0.6, 1.1)
        elif wurf < 0.03 * (0.3 + dicht):
            _setze(random.choice([FLIEGENPILZ, HALLIMASCH]), x, h - 0.02, z, random.uniform(0, 360), 0, random.uniform(1.0, 1.6))
        elif wurf < 0.06 * (0.2 + dicht):
            _setze(random.choice(AESTE), x, h - 0.05, z, random.uniform(0, 360), 0, random.uniform(0.8, 1.4))
        elif wurf < 0.13 * (0.2 + dicht):
            _setze(random.choice(FARN_N), x, h - 0.05, z, random.uniform(0, 360), 0, random.uniform(0.9, 1.6))
        elif wurf < 0.17 * (0.2 + dicht):
            _setze(random.choice(STRAUCH_GROSS), x, h - 0.1, z, random.uniform(0, 360), 0, random.uniform(0.6, 1.1))
        elif wurf < 0.22 * (0.15 + dicht):
            _setze(random.choice(STRAUCH_KLEIN + NESSEL), x, h - 0.05, z, random.uniform(0, 360), 0, random.uniform(0.8, 1.5))

# ---------- Unkraut in den Burghöfen (Musterecke, 11.12.2026) ----------
# Wo kein Fuß und kein Rad hinkommt, wächst es: am Fuß der Hofmauern und an den Hauswänden Grasbüschel, Moospolster
# dicht an der Wand und in feuchten Ecken Brennnesseln, gehäuft in Flecken (Rauschen), nicht durchgehend. Zwischen den
# Pflastersteinen abseits der Wege einzelne kleine Büschel. Frei bleiben Wege, Tore, Treppen, Türen, Vorplätze und alles,
# was schon steht (BURG_SPERREN, Ausstattung). Eigener Zufall, damit die Natur draußen an ihrem Platz bleibt.
_hb_z = random.Random(1112)
_hb_anfang = len(NATUR)
_hb_stuecke = [(a_[1], a_[3]) for a_ in BURG_AUSSTATTUNG] + [(a_[1], a_[3]) for a_ in HOF_DETAILS]
_hb_zahl = {"Mauerfuß": 0, "Hauswand": 0, "Fugen": 0}


def _hb_frei(q, wegabstand=1.0):
    if any(_im_poly(q, f_) for l_ in (_treppen_w, _tueren_w, _feste_w, _vorplaetze_w, BURG_SPERREN) for f_ in l_):
        return False
    if any(abstand_linie(w_, *q) < wegabstand for w_ in _alle_wege_w):
        return False
    if any(math.dist(q, t_) < 6.0 for t_ in _tore_w) or any(math.dist(q, (tx_, tz_)) < tr_ + 0.4 for tx_, tz_, tr_ in _runde_w):
        return False
    return all(math.dist(q, s_) > 0.7 for s_ in _hb_stuecke)


def _hb_setze(q, boden, wand_gier, art):
    """art: Mauerfuß/Hauswand (am Rand) oder Fugen (frei im Hof). wand_gier: Blickrichtung von der Wand weg."""
    wurf = _hb_z.random()
    if art == "Fugen":
        _setze(_hb_z.choice(GRAS_N), q[0], boden - 0.03, q[1], _hb_z.uniform(0, 360), 0, _hb_z.uniform(0.7, 1.1))
    elif wurf < 0.28:
        _setze(_hb_z.choice(MOOS_N), q[0], boden + 0.005, q[1], _hb_z.uniform(0, 360), 0, _hb_z.uniform(18, 30))
    elif wurf < 0.78:
        # Das Grasmodell ist nur 15–30 cm groß und licht: größer und zu zweit oder dritt, sonst verschwindet es
        # auf dem dunklen Pflaster (Bild der Musterecke, 11.12.2026)
        for _ in range(_hb_z.randint(2, 3)):
            _setze(_hb_z.choice(GRAS_N), q[0] + _hb_z.uniform(-0.15, 0.15), boden - 0.04, q[1] + _hb_z.uniform(-0.15, 0.15),
                   _hb_z.uniform(0, 360), 0, _hb_z.uniform(1.6, 2.6))
    else:
        _setze(_hb_z.choice(NESSEL), q[0], boden - 0.03, q[1], wand_gier + _hb_z.uniform(-40, 40), 0, _hb_z.uniform(1.0, 1.6))
    _hb_zahl[art] += 1


def _hb_rand(a_, b_, innen_, boden_, art, schritt=0.35, schwelle=0.4):
    """Entlang der Kante a→b, innen_ = Einheitsvektor von der Wand weg."""
    l_ = math.dist(a_, b_)
    if l_ < 0.5:
        return
    ux_, uz_ = (b_[0] - a_[0]) / l_, (b_[1] - a_[1]) / l_
    gier_ = math.degrees(math.atan2(innen_[0], innen_[1]))
    t_ = _hb_z.uniform(0, schritt)
    while t_ < l_:
        px_, pz_ = a_[0] + ux_ * t_, a_[1] + uz_ * t_
        t_ += schritt * _hb_z.uniform(0.6, 1.4)
        if _rauschen(px_, pz_, 0.22, 31) < schwelle or _hb_z.random() < 0.1:
            continue
        # dicht an der Wand: Moos und Gras in der Kehle, wenige Büschel weiter draußen
        d_ = 0.12 + _hb_z.random() ** 2 * 0.55
        q_ = (px_ + innen_[0] * d_, pz_ + innen_[1] * d_)
        hof_ = _hd_hof(q_)
        if hof_ is None or not _hb_frei(q_):
            continue
        _hb_setze(q_, boden_ if boden_ is not None else hof_[2], gier_, art)


# Fuß der Hofmauern: innere Mauerflucht = Mittellinie minus außen × halbe Dicke
for (_, ax_, az_, bx_, bz_, _, dicke_, aussen_) in MAUERSTUECKE:
    ix_, iz_ = -aussen_[0], -aussen_[1]
    a_ = (ax_ + ix_ * dicke_ / 2, az_ + iz_ * dicke_ / 2)
    b_ = (bx_ + ix_ * dicke_ / 2, bz_ + iz_ * dicke_ / 2)
    if _hd_hof(((a_[0] + b_[0]) / 2 + ix_, (a_[1] + b_[1]) / 2 + iz_)) is None:
        continue
    _hb_rand(a_, b_, (ix_, iz_), None, "Mauerfuß")
# An den Hauswänden der Hofhäuser (die Seite mit der Tür nur an den Ecken)
for haus_ in HOFHAEUSER:
    hx_, hy_, hz_, hg_, _ = haus_
    if _hd_hof((hx_, hz_)) is None:
        continue
    ecken_ = _haus_rechteck(haus_, 0.0)
    for k_ in range(4):
        a_, b_ = ecken_[k_], ecken_[(k_ + 1) % 4]
        mx_, mz_ = (a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2
        l_ = math.dist((mx_, mz_), (hx_, hz_))
        innen_ = ((mx_ - hx_) / l_, (mz_ - hz_) / l_)
        vorn_ = innen_[0] * math.sin(math.radians(hg_)) + innen_[1] * math.cos(math.radians(hg_)) > 0.7
        if vorn_:
            # vor der Tür nichts: nur die äußeren 0,8 m der Front
            lk_ = math.dist(a_, b_)
            u_ = ((b_[0] - a_[0]) / lk_, (b_[1] - a_[1]) / lk_)
            _hb_rand(a_, (a_[0] + u_[0] * 0.8, a_[1] + u_[1] * 0.8), innen_, hy_, "Hauswand", schwelle=0.3)
            _hb_rand((b_[0] - u_[0] * 0.8, b_[1] - u_[1] * 0.8), b_, innen_, hy_, "Hauswand", schwelle=0.3)
        else:
            _hb_rand(a_, b_, innen_, hy_, "Hauswand")
# Zwischen den Pflastersteinen: einzelne kleine Büschel, wo selten jemand geht
for n_, hof_w_, boden_ in _hd_hoefe:
    xs_, zs_ = [q[0] for q in hof_w_], [q[1] for q in hof_w_]
    flaeche_ = (max(xs_) - min(xs_)) * (max(zs_) - min(zs_))
    for _ in range(int(flaeche_ / 16)):
        q_ = (_hb_z.uniform(min(xs_), max(xs_)), _hb_z.uniform(min(zs_), max(zs_)))
        if not _drin_hof(q_, hof_w_) or _rauschen(q_[0], q_[1], 0.15, 37) < 0.55:
            continue
        if any(_im_poly(q_, h_) for h_ in _haeuser_w) or not _hb_frei(q_, wegabstand=2.2):
            continue
        _hb_setze(q_, boden_, 0.0, "Fugen")
print("Unkraut in den Burghöfen:", _hb_zahl)
# Eigener Knoten ohne „heben“: Das Anheben sucht von 3 m über dem Stück nach unten und traf an Mauern und Häusern
# Vorsprünge und auskragende Obergeschosse; die Büschel landeten dort oben statt am Fuß der Wand
HOFBEWUCHS = NATUR[_hb_anfang:]
del NATUR[_hb_anfang:]

# Nichts auf den Inseln und Brücken zum Schwarzen Bergfried (dort führt der Weg über die Mole)
NATUR = [n_ for n_ in NATUR if all(math.dist((n_[1], n_[3]), (ix_, iz_)) > ir_ for ix_, iz_, ir_ in
                                   [(300, -15, 11.0), (382, 22, 10.0), (462.4, 60.4, 10.0)])]
N("Natur", "Node3D", DS, f"""script = ExtResource("30_felsen")
zellgroesse = 128.0
zell_laden_ab = 364.0
modelle = PackedStringArray({", ".join(f'"{p}"' for p in NATURMODELLE)})
stuecke = PackedFloat32Array({", ".join(f"{v:.6g}" for st in NATUR for v in st)})
sichtweite = 300.0
kachel = 128.0
heben = PackedInt32Array({", ".join(str(m_) for m_ in range(len(NATURMODELLE)))})""")   # wo sich das Felsmassiv darüber legt
N("Hofbewuchs", "Node3D", DS, f"""script = ExtResource("30_felsen")
zellgroesse = 64.0
zell_laden_ab = 140.0
modelle = PackedStringArray({", ".join(f'"{p}"' for p in NATURMODELLE)})
stuecke = PackedFloat32Array({", ".join(f"{v:.6g}" for st in HOFBEWUCHS for v in st)})
sichtweite = 90.0
kachel = 32.0""")
_zaehl = lambda ms: sum(1 for n in NATUR if n[0] in ms)
print("Natur:", len(NATUR), "Stücke –", "Stämme", _zaehl([STAMM, STAMM_DICK]), "Wurzeln", _zaehl([WURZEL]),
      "Pilze", _zaehl([HALLIMASCH, FLIEGENPILZ, SCHWAMM]), "Sträucher", _zaehl(STRAUCH_GROSS + STRAUCH_KLEIN),
      "Nesseln", _zaehl(NESSEL), "Farn", _zaehl(FARN_N), "Moos", _zaehl(MOOS_N), "Äste", _zaehl(AESTE))
