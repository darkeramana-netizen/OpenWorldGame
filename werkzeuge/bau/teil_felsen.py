# ---------- 3D-Felsen an den Klippen von Drachenstein (szenen/welt/felsen.gd) ----------
# Fotoscans von Poly Haven (modelle/felsen/, CC0). Gesucht werden Steilhänge außerhalb der Burgen, der Stadt und des
# Hafens: unter der Ringmauer zum Meer und ins Tal, und die Felsstufen zwischen den Burghöfen. Die Klippenscans liegen
# als Fels-Haut in Reihen entlang der Höhenlinien, überlappend und in die Wand gesetzt (Front hangabwärts); am Fuß
# liegen Geröll und Brocken, auf Absätzen wachsen Farn, Gras und Moos (modelle/pflanzen/).
# Wird aus region_drachenstein.py nach teil_drachenstein.py ausgeführt (H, PD, W, abstand_linie, im_vieleck).

E("Script", "res://szenen/welt/felsen.gd", "30_felsen")
FELSMODELLE = [
    # Pfad, Breite, Höhe (Meter, Front nach +z)
    ("res://modelle/felsen/coastal_cliff_02/coastal_cliff_02.gltf", 40.9, 10.1),
    ("res://modelle/felsen/namaqualand_cliff_02/namaqualand_cliff_02.gltf", 20.2, 7.2),
    ("res://modelle/felsen/coastal_cliff_04/coastal_cliff_04.gltf", 86.8, 11.0),
    ("res://modelle/felsen/rock_face_02/rock_face_02.gltf", 2.7, 2.5),
] + [(f"res://modelle/felsen/rock_moss_set_02/rock_moss_set_02.gltf#{k}", 1.8, 0.9) for k in range(7)]
GROSS, MITTEL, RIESIG, STUECK = 0, 1, 2, 3
BROCKEN = list(range(4, 11))
# Bewuchs auf den Absätzen der Klippen (modelle/pflanzen/): Farn, Grasbüschel, Moospolster
FARN = len(FELSMODELLE)
FELSMODELLE += [(f"res://modelle/pflanzen/fern_02/fern_02.gltf#{k}", 0, 0) for k in range(4)]
GRAS = len(FELSMODELLE)
FELSMODELLE += [(f"res://modelle/pflanzen/grass_medium_01/grass_medium_01.gltf#{k}", 0, 0) for k in range(17)]
MOOS = len(FELSMODELLE)
FELSMODELLE += [(f"res://modelle/pflanzen/moss_01/moss_01.gltf#{k}", 0, 0) for k in range(12)]
# Tönung: Die Scans aus Südafrika (namaqualand) und das Felsstück sind rötlich, sie passen sich dem grauen Fels an
# Alle Scans etwas heller, damit sie zum grauen Fels des Geländes und zum hellen Kalkstein der Mauern passen
# Küstenklippen hellgrau wie im Referenzbild (die Scans sind sonst fast schwarz)
FARBEN = {GROSS: "1.6, 1.58, 1.55, 1", RIESIG: "1.6, 1.58, 1.55, 1", MITTEL: "1.32, 1.38, 1.5, 1",
          STUECK: "1.4, 1.44, 1.5, 1", **{b_: "1.45, 1.44, 1.42, 1" for b_ in BROCKEN}}

random.seed(4711)
_frei = [WL(PD.VORBURG), WL(PD.BURGHOF2), WL(PD.BURGHOF3), WL(PD.KERNBURG), WL(PD.STADT), WL(PD.HAFEN_BEZIRK),
         WL(PD.ZWINGER_III), WL(PD.ZWINGER_KERNBURG)]
# Äußere Mauern bleiben frei; an den Burgmauern darf der Fels bis an den Mauerfuß reichen (die Burgen stehen auf ihm)
_mauern = [WL(PD.RINGMAUER + PD.RINGMAUER[:1]), WL(PD.STADTMAUER), WL(PD.HAFENMAUER_OST), WL(PD.RING_NORD), WL(PD.RING_SUED_OST)]
_ring_flaeche = WL(PD.RINGMAUER)
_wege = [WL(w) for w in PD.BURGWEGE] + [WL(PD.KAIWEG)] + [
    # Landstraßen vor den Toren (werkzeuge/gelaende_erzeuger.gd: WEG_GRAVEMARCH, WEG_NORD, WEG_KUESTE)
    [(-26.41, 186.63), (-35.4, 188.0), (-52, 190), (-120, 215), (-220, 170)],
    [(-380, -20), (-390, -130), (-360, -260), (-280, -380), (-150, -460), (20, -480), (150, -440), (230, -500)],
    [(-220, 170), (-300, 80), (-380, -20)],
    [(230.9, 93.9), (242, 96), (240, 150), (238, 215), (228, 262), (196, 302), (150, 335), (122, 390), (132, 470),
     (140, 540), (150, 615), (160, 690)],
    [(150, -430), (230, -500), (150, -560), (110, -610), (85, -660)]]
# Tore und Durchgänge, vor denen nichts liegen darf (dazu der Kai am Wassertor und das Felsentor)
_tore = [W(p) for p in PD.TORE.values()] + [W(PD.MOLENPFORTE), W((740, 420))]


def _gefaelle(x, z):
    """Hangabwärts-Richtung und Steilheit."""
    gx = (H(x + 1.5, z) - H(x - 1.5, z)) / 3.0
    gz = (H(x, z + 1.5) - H(x, z - 1.5)) / 3.0
    s = math.hypot(gx, gz)
    return (-gx / s, -gz / s, s) if s > 1e-6 else (0.0, 0.0, 0.0)


def _abstand(p, linien):
    return min(abstand_linie(l, *p) for l in linien)


# Wie weit die Front der Modelle vor ihrem Ursprung liegt (Meter, lokal +z): so tief kommen sie in die Wand
FRONT = {GROSS: 4.1, MITTEL: 2.2, RIESIG: 15.2, STUECK: 0.9}
REIHE = 6.5          # Höhe einer Felsreihe; die Stücke sind höher und überlappen die Reihe darüber
REIHE_KLEIN = 3.5    # an niedrigeren Wänden (unter den Burgen) kleinere Reihen


def _frei_fuer(umriss):
    return all(not any(im_vieleck(q, v) for v in _frei) and _abstand(q, _wege) > 6.5 and _abstand(q, _mauern) > 1.5
               and min(math.dist(q, t) for t in _tore) > 10.0 for q in umriss)


# Fels-Haut: Die Klippenscans liegen in Reihen entlang der Höhenlinien, Reihe über Reihe, nebeneinander überlappend und
# in die Wand gesetzt, so dass die Geländewand dahinter fast ganz verschwindet.
FELSSTUECKE = []
_reihen = {}         # Reihe → [(x, z, halbe Breite)]
kandidaten = []


def _kandidat(px, pz, nur_kueste=False):
    dx, dz, s = _gefaelle(px, pz)
    h0 = H(px, pz)
    if s < 1.3 or h0 < -24:      # nur echte Steilwände, nicht die Hänge im Zwinger
        return
    # an allen Steilwänden außerhalb der Höfe: außen an den Klippen und innen unter den Terrassen der Burghöfe
    if any(im_vieleck((px, pz), v) for v in _frei):
        return
    unten = min(H(px + dx * d, pz + dz * d) for d in (2, 4, 6, 10, 14, 20))
    if nur_kueste and unten > -21.0:   # an der übrigen Küste nur Wände, die ins Wasser abbrechen
        return
    oben = max(H(px - dx * d, pz - dz * d) for d in (2, 4, 6, 10, 14, 20))
    reihe_m = REIHE if oben - unten >= 14 else REIHE_KLEIN
    r = (h0 + 20.0) / reihe_m
    if abs(r - round(r)) > 0.25:
        return
    kandidaten.append((oben - unten, (reihe_m, round(r)), px, pz, dx, dz, oben, unten, s))


for x in range(-150, 330, 2):
    for z in range(-330, 330, 2):
        _kandidat(x + random.uniform(-0.8, 0.8), z + random.uniform(-0.8, 0.8))
# Felsküste (Mängelliste M8): auch die Klippen an der Ostküste und am Ufer der Bucht (werkzeuge/gelaende_erzeuger.gd)
_zufall_kueste = random.Random(808)
for x in range(-360, 340, 2):
    for z in range(-560, 744, 2):
        if -150 <= x < 330 and -330 <= z < 330:
            continue
        if H(x, z) > 0.0 or H(x, z) < -24.0:
            continue
        _kandidat(x + _zufall_kueste.uniform(-0.8, 0.8), z + _zufall_kueste.uniform(-0.8, 0.8), nur_kueste=True)
kandidaten.sort(reverse=True)

for hoehe, reihe, px, pz, dx, dz, oben, unten, steil in kandidaten:
    if hoehe < (5 if im_vieleck((px, pz), _ring_flaeche) else 8):   # Wände ab 8 m, unter den Terrassen ab 5 m
        continue
    reihe_m = reihe[0]
    reihe_h = -20.0 + reihe[1] * reihe_m
    if reihe_m == REIHE_KLEIN:
        m = random.choice([MITTEL, MITTEL, GROSS])
    elif reihe_h < -10 and hoehe > 20:
        m = random.choice([GROSS, GROSS, RIESIG])
    else:
        m = random.choice([GROSS, GROSS, GROSS, MITTEL, MITTEL])
    _, breite, mh = FELSMODELLE[m]
    groesse = reihe_m * 1.45 / mh * random.uniform(0.9, 1.15)
    nachbarn = _reihen.setdefault(reihe, [])
    if any(math.dist((px, pz), (qx, qz)) < max(hb, breite * groesse * 0.5) * 0.7 for qx, qz, hb in nachbarn):
        continue
    for _ in range(4):
        halb = breite * groesse * 0.45
        umriss = [(px - dz * t * halb, pz + dx * t * halb) for t in (-1.0, -0.5, 0.0, 0.5, 1.0)]
        if all(_gefaelle(qx, qz)[2] > 1.0 for qx, qz in umriss) and _frei_fuer(umriss):
            break
        groesse *= 0.75
    else:
        continue
    # Die Front liegt parallel zum Hang (um die Hangneigung nach hinten gekippt) und steht etwa 1 m davor; der Punkt
    # auf halber Höhe der Front sitzt über der Kandidatenstelle (px, H, pz).
    beta = math.radians(max(0.0, min(35.0, 90.0 - math.degrees(math.atan(steil)))))
    h0 = H(px, pz)
    passt = False
    for _ in range(3):
        a_, f_ = mh * groesse * 0.5, FRONT[m] * groesse
        y_mitte = a_ * math.cos(beta) + f_ * math.sin(beta)       # lokal gekippt, Mitte der Front
        z_mitte = -a_ * math.sin(beta) + f_ * math.cos(beta)
        oy = h0 - y_mitte
        ox, oz = px + dx * (1.0 - z_mitte), pz + dz * (1.0 - z_mitte)
        oben_stueck = oy + mh * groesse * math.cos(beta) + f_ * math.sin(beta)
        if oben_stueck <= oben + 0.5:
            passt = True
            break
        groesse *= 0.75           # oben an der Kante: kleiner, damit nichts über die Mauern ragt
    if not passt:
        continue
    gier = math.degrees(math.atan2(dx, dz)) + random.uniform(-8, 8)
    FELSSTUECKE.append((m, round(ox, 2), round(oy, 2), round(oz, 2), round(gier, 1), round(math.degrees(beta), 1),
                        round(groesse, 2)))
    nachbarn.append((px, pz, breite * groesse * 0.5))

# Geröll und Brocken am Fuß der Klippen an der Wasserlinie
# Nur große Blöcke, halb im Wasser (keine kleinen Brocken an der Wand, die wirken wie verstreuter Schutt)
for hoehe, reihe, px, pz, dx, dz, oben, unten, steil in [k for k in kandidaten if k[1][0] == REIHE][::5]:
    for k in range(2):
        qx, qz = px + dx * random.uniform(6, 14) + random.uniform(-3, 3), pz + dz * random.uniform(6, 14) + random.uniform(-3, 3)
        hq = H(qx, qz)
        if not -24.5 < hq < -19.0 or not _frei_fuer([(qx, qz)]):
            continue
        m = random.choice(BROCKEN)
        g = random.uniform(3.0, 5.0)
        FELSSTUECKE.append((m, round(qx, 2), round(max(hq, -21.5) - 0.3 * g, 2), round(qz, 2), round(random.uniform(0, 360), 1),
                            round(random.uniform(0, 20), 1), round(g, 2)))

# Felssockel unter den Hofmauern (wie im Referenzbild): eine geschlossene, zerklüftete Felswand, gebaut von
# szenen/welt/felssockel.gd aus Säulen am Hofrand (alle 1,6 m). Sie reicht vom Mauerfuß bis unter das Gelände. An Toren,
# Wegen und Nachbarhöfen beginnt ein neuer Abschnitt; dort bleibt sie offen.
E("Script", "res://szenen/welt/felssockel.gd", "31_felssockel")
E("Material", "res://material/felssockel.tres", "32_felssockel_mat")
_SOCKEL = []
_abschnitt = 0
_hang = 0
_hang_orte = []
_alle_hoefe = [WL(PD.VORBURG), WL(PD.BURGHOF2), WL(PD.BURGHOF3), WL(PD.KERNBURG)]
# Türme an den Hofmauern (aus teil_drachenstein.py): vor ihnen kein Sockel, sie stehen selbst auf dem Fels
_sockel_tuerme = [W(q) for q in _HOF_TUERME] if "_HOF_TUERME" in globals() else []
# Die Wege im Zwinger laufen dicht an der Mauer der Oberburg entlang: Dort steht der Sockel trotzdem (er steht
# meist 2 bis 4 m vor der Mauer, der Weg ist 6 m breit und 6,5 m von ihr entfernt)
_wege_sockel = [WL(w) for w in PD.BURGWEGE if w not in (PD.WEG_ZWINGER, PD.WEG_OBERBURG, PD.WEG_DURCHGANG)] + _wege[len(PD.BURGWEGE):]
# (Umriss, Hofhöhe oder None = Gelände innen, geschlossen?, Mitte oder None): die Höfe, der enge Zwinger des Palas
# und die Zwingermauer an der Südseite der Oberburg (offen, Höhe des Zwingers innen)
for umriss_, hof_h, geschlossen_, mitte_ in [
        (WL(PD.VORBURG), PD.H_VORBURG, True, None), (WL(PD.BURGHOF2), PD.H_BURGHOF2, True, None),
        (WL(PD.BURGHOF3), PD.H_KERNHOF, True, None), (WL(PD.KERNBURG), PD.H_KERNBURG, True, None),
        (WL(PD.ZWINGER_KERNBURG), PD.H_ZWINGER_KERNBURG, True, None),
        (WL(PD.ZWINGERMAUER_SUED), None, False, W(PD.MITTE_OBERBURG))]:
    mx_ = sum(q[0] for q in umriss_) / len(umriss_) if mitte_ is None else mitte_[0]
    mz_ = sum(q[1] for q in umriss_) / len(umriss_) if mitte_ is None else mitte_[1]
    ring_ = umriss_ + umriss_[:1] if geschlossen_ else umriss_
    _abschnitt += 1
    offen_ = True
    _hof_anfang = len(_SOCKEL)
    _erster_abschnitt = _abschnitt
    _anfang_frei = None                              # war der allererste Punkt des Rings frei?
    for a_, b_ in zip(ring_, ring_[1:]):
        l_ = math.dist(a_, b_)
        if l_ < 0.3:
            continue
        ux, uz = (b_[0] - a_[0]) / l_, (b_[1] - a_[1]) / l_
        nx, nz = -uz, ux
        if nx * ((a_[0] + b_[0]) / 2 - mx_) + nz * ((a_[1] + b_[1]) / 2 - mz_) < 0:
            nx, nz = -nx, -nz                         # nach außen
        n_ = max(1, int(l_ / 1.6))
        letzte_ = not geschlossen_ and b_ is ring_[-1]        # offener Linienzug: auch sein Endpunkt bekommt eine Säule
        for k_ in range(n_ + (1 if letzte_ else 0)):
            t_ = k_ / n_
            px, pz = a_[0] + (b_[0] - a_[0]) * t_, a_[1] + (b_[1] - a_[1]) * t_
            vx, vz = px + nx * 3.5, pz + nz * 3.5     # vor der Wand
            oben_ = (hof_h if hof_h is not None else H(px - nx * 2.5, pz - nz * 2.5)) - 0.15
            unten_ = min(H(px + nx * d_, pz + nz * d_) for d_ in (2.0, 4.0, 6.0, 9.0)) - 2.5
            frei_ = (oben_ - unten_ > 3.0 and _abstand((vx, vz), _wege_sockel) > 4.0
                     and min(math.dist((vx, vz), t) for t in _tore) > 9.0
                     and not any(im_vieleck((vx, vz), v) for v in _alle_hoefe)
                     and all(math.dist((px, pz), t) > 9.0 for t in _sockel_tuerme))
            if _anfang_frei is None:
                _anfang_frei = frei_
            if not frei_:
                if not offen_:
                    _abschnitt += 1
                    offen_ = True
                continue
            offen_ = False
            _SOCKEL += [round(px, 2), round(pz, 2), round(nx, 4), round(nz, 4), round(oben_, 2), round(unten_, 2), _abschnitt]
    # Ringschluss: Endet der Ring frei und war auch sein Anfang frei, gehören letzter und erster Lauf zusammen. Dann
    # bekommt der erste Lauf die Nummer des letzten und wird hinten angehängt, damit dort keine Kerbe bleibt.
    if geschlossen_ and _anfang_frei and not offen_ and len(_SOCKEL) > _hof_anfang:
        erster_ = []
        k_ = _hof_anfang
        while k_ < len(_SOCKEL) and _SOCKEL[k_ + 6] == _erster_abschnitt:
            erster_ += _SOCKEL[k_:k_ + 6] + [_abschnitt]
            k_ += 7
        if k_ < len(_SOCKEL):                       # sonst ist der ganze Ring ein einziger Lauf
            del _SOCKEL[_hof_anfang:k_]
            _SOCKEL += erster_
        else:
            _SOCKEL += _SOCKEL[_hof_anfang:_hof_anfang + 7]   # geschlossen: erste Säule hinten noch einmal
from collections import Counter as _Zaehler
_zahl = _Zaehler(_SOCKEL[k_ + 6] for k_ in range(0, len(_SOCKEL), 7))
_SOCKEL = [v_ for k_ in range(0, len(_SOCKEL), 7) if _zahl[_SOCKEL[k_ + 6]] > 1 for v_ in _SOCKEL[k_:k_ + 7]]   # einzelne Säulen bilden keine Wand
# Fels-Haut (Mängelliste M17): aufgerichtete Felswand-Platten aus drei Scans (entsättigt: rock_face_01 5 × 5 m,
# rock_face_02 3 × 3 m, namaqualand_cliff_02 20 × 9 m für hohe Wände). Die
# Scans liegen 45° gekippt; fels_wandlage.py misst die Drehung, die sie aufrichtet (vorher standen sie wie
# Regalbretter ab und wurden am 26.11.2026 abgeschaltet).
from fels_wandlage import wandlage as _wandlage
_HAUT = ["res://modelle/felsen/rock_face_01/rock_face_01.gltf", "res://modelle/felsen/rock_face_02_grau/rock_face_02_grau.gltf",
         "res://modelle/felsen/namaqualand_cliff_02_grau/namaqualand_cliff_02_grau.gltf"]
_hl_werte = [round(v_, 4) for p_ in _HAUT for v_ in _wandlage(p_).values()]
_haut = (f'haut_modelle = PackedStringArray({", ".join(chr(34) + p_ + chr(34) for p_ in _HAUT)})\n'
         f'haut_lage = PackedFloat32Array({", ".join(str(v_) for v_ in _hl_werte)})\n'
         'haut_farben = PackedColorArray(1.2, 1.15, 1.04, 1, 1.13, 1.08, 0.98, 1, 1.22, 1.17, 1.06, 1)')
N("Felssockel", "Node3D", DS, f"""script = ExtResource("31_felssockel")
saeulen = PackedFloat32Array({", ".join(f"{v:.6g}" for v in _SOCKEL)})
material = ExtResource("32_felssockel_mat")
{_haut}""")
print("Felssockel unter den Hofmauern:", len(_SOCKEL) // 7, "Säulen in", _abschnitt, "Abschnitten")

# Küstenfels (wie im Referenzbild): Wo vor der Ringmauer das Meer liegt, steht dieselbe zerklüftete, hellgraue
# Felswand vom Mauerfuß bis unter die Wasserlinie, statt der glatten, dunklen Geländewand.
_KUESTE = []
_k_abschnitt = 0
_k_hoehlen = [(_hl[k], _hl[k + 1]) for k in range(0, len(_hl), 7)] if "_hl" in globals() else []
_ring_pkt = WL(PD.RINGMAUER)
_rmx = sum(q[0] for q in _ring_pkt) / len(_ring_pkt)
_rmz = sum(q[1] for q in _ring_pkt) / len(_ring_pkt)
_k_offen = True
for a_, b_ in zip(_ring_pkt + _ring_pkt[:1], _ring_pkt[1:] + _ring_pkt[:2]):
    l_ = math.dist(a_, b_)
    if l_ < 0.3:
        continue
    ux, uz = (b_[0] - a_[0]) / l_, (b_[1] - a_[1]) / l_
    nx, nz = -uz, ux
    if nx * ((a_[0] + b_[0]) / 2 - _rmx) + nz * ((a_[1] + b_[1]) / 2 - _rmz) < 0:
        nx, nz = -nx, -nz
    n_ = max(1, int(l_ / 1.6))
    for k_ in range(n_):
        t_ = k_ / n_
        px, pz = a_[0] + (b_[0] - a_[0]) * t_, a_[1] + (b_[1] - a_[1]) * t_
        meer_ = min(H(px + nx * d_, pz + nz * d_) for d_ in (20.0, 30.0, 40.0)) < -21.0
        oben_ = H(px - nx * 1.5, pz - nz * 1.5) - 0.3     # am Mauerfuß (innen), davor fällt das Gelände steil ab
        frei_ = (meer_ and oben_ > -14.0 and min(math.dist((px, pz), t) for t in _tore) > 12.0
                 and all(math.dist((px, pz), h_) > 13.0 for h_ in _k_hoehlen)      # die Meereshöhlen bleiben offen
                 and not im_vieleck((px + nx * 4, pz + nz * 4), WL(PD.HAFEN_BEZIRK))
                 and not im_vieleck((px + nx * 4, pz + nz * 4), WL(PD.STADT)))
        if not frei_:
            if not _k_offen:
                _k_abschnitt += 1
                _k_offen = True
            continue
        _k_offen = False
        _KUESTE += [round(px, 2), round(pz, 2), round(nx, 4), round(nz, 4), round(oben_, 2), -23.0, 1000 + _k_abschnitt]
# Die Inseln mit den Brücken zum Schwarzen Bergfried (werkzeuge/gelaende_erzeuger.gd, INSELN): rundum Felsrand
_inseln = [(300, -15, 10.0), (382, 22, 9.0), (462.4, 60.4, 9.0)]
_bruecken_an = [W((755, 652))] + [(x_, z_) for x_, z_, _ in _inseln] + [(500.0, 100.0)]   # Mole, Inseln, Bergfried
for _ii, (_ix, _iz, _ir) in enumerate(_inseln):
    _n = max(12, int(math.tau * _ir * 0.62 / 1.6))
    _richtungen = [math.atan2(q_[1] - _iz, q_[0] - _ix) for q_ in (_bruecken_an[_ii], _bruecken_an[_ii + 2])]
    _abschn = 0
    for k_ in range(_n + 1):                       # geschlossen: die erste Säule am Ende noch einmal
        w_ = math.tau * (k_ % _n) / _n
        nx, nz = math.cos(w_), math.sin(w_)
        if any(abs((w_ - r_ + math.pi) % math.tau - math.pi) < 0.55 for r_ in _richtungen):
            _abschn += 1                           # an der Brücke offen
            continue
        # der Rand steht außen am Inselrand (ABSTAND und Ausbuchtungen nach außen), die Oberkante knapp unter der Insel,
        # damit die Brücken frei aufliegen
        _KUESTE += [round(_ix + nx * (_ir * 0.62 + 1.0), 2), round(_iz + nz * (_ir * 0.62 + 1.0), 2), round(nx, 4), round(nz, 4),
                    -18.3, -27.0, 2000 + _ii * 10 + _abschn]
_zahl = _Zaehler(_KUESTE[k_ + 6] for k_ in range(0, len(_KUESTE), 7))
_KUESTE = [v_ for k_ in range(0, len(_KUESTE), 7) if _zahl[_KUESTE[k_ + 6]] > 1 for v_ in _KUESTE[k_:k_ + 7]]
N("Kuestenfels", "Node3D", DS, f"""script = ExtResource("31_felssockel")
saeulen = PackedFloat32Array({", ".join(f"{v:.6g}" for v in _KUESTE)})
material = ExtResource("32_felssockel_mat")
massstab = 2.5
{_haut}""")
_kpkt = [(_KUESTE[k_], _KUESTE[k_ + 1]) for k_ in range(0, len(_KUESTE), 7)]
print("Küstenfels vor der Ringmauer:", len(_KUESTE) // 7, "Säulen")


# Bewuchs: auf Absätzen und Kanten bei den Felsen (nicht zu steil), Farn und Gras in Gruppen, dazu Moos und Brocken
_felsen = [(x, z) for m, x, y, z, *_ in FELSSTUECKE if m in (GROSS, MITTEL, RIESIG)] + _hang_orte[::4]
_bewuchs = 0
for x in range(-150, 330, 2):
    for z in range(-330, 330, 2):
        px, pz = x + random.uniform(-0.9, 0.9), z + random.uniform(-0.9, 0.9)
        dx, dz, s = _gefaelle(px, pz)
        h0 = H(px, pz)
        if not 0.2 < s < 0.85 or h0 < -18.5 or random.random() > 0.45:
            continue
        if not any(abs(px - fx) < 22 and abs(pz - fz) < 22 for fx, fz in _felsen):
            continue
        if any(im_vieleck((px, pz), v) for v in _frei) or _abstand((px, pz), _mauern) < 3.0 or _abstand((px, pz), _wege) < 4.5 \
                or min(math.dist((px, pz), t) for t in _tore) < 8.0:
            continue
        wurf = random.random()
        if wurf < 0.35:
            m, g = FARN + random.randrange(4), random.uniform(0.9, 1.5)
        elif wurf < 0.8:
            m, g = GRAS + random.randrange(17), random.uniform(0.8, 1.3)
        elif wurf < 0.95:
            m, g = MOOS + random.randrange(12), random.uniform(18, 30)   # das Moosmodell ist nur 2 cm groß
        else:
            m, g = random.choice(BROCKEN), random.uniform(0.8, 1.8)
        FELSSTUECKE.append((m, round(px, 2), round(h0 - 0.08, 2), round(pz, 2), round(random.uniform(0, 360), 1), 0.0, round(g, 2)))
        _bewuchs += 1

# Grün an den steilen Wänden (wie im Referenzbild): Moospolster, Gras und Farn in Nischen der Felswand, an die
# Neigung des Felsens angelegt; dichter, wo Wasser herabläuft (Rauschen), nicht unter der Hochwasserlinie
_wand = 0
for x in range(-150, 330, 2):
    for z in range(-330, 330, 2):
        px, pz = x + random.uniform(-0.9, 0.9), z + random.uniform(-0.9, 0.9)
        dx, dz, s = _gefaelle(px, pz)
        h0 = H(px, pz)
        if not 0.85 <= s < 3.0 or h0 < -17.5:
            continue
        feucht = 0.5 + 0.5 * math.sin(px * 0.11 + math.cos(pz * 0.07) * 3.0) * math.cos(pz * 0.09)
        if random.random() > 0.14 + 0.36 * feucht:     # dichter: Grün in Nischen und auf Absätzen wie im Referenzbild
            continue
        if any(im_vieleck((px, pz), v) for v in _frei) or _abstand((px, pz), _mauern) < 2.0 or _abstand((px, pz), _wege) < 4.5 \
                or min(math.dist((px, pz), t) for t in _tore) < 8.0:
            continue
        neigung = -math.degrees(math.atan(s))            # Pflanze steht senkrecht auf der Wand
        gier = math.degrees(math.atan2(dx, dz))
        wurf = random.random()
        if wurf < 0.55:
            m, g = MOOS + random.randrange(12), random.uniform(22, 36)
        elif wurf < 0.85:
            m, g = GRAS + random.randrange(17), random.uniform(0.7, 1.1)
        else:
            m, g = FARN + random.randrange(4), random.uniform(0.7, 1.1)
        FELSSTUECKE.append((m, round(px + dx * 0.15, 2), round(h0 - 0.12, 2), round(pz + dz * 0.15, 2), round(gier, 1), round(neigung, 1), round(g, 2)))
        _wand += 1
print("Grün an den Felswänden:", _wand)

# Vor den Meereshöhlen (teil_stadt.py) bleibt der Fels frei, sonst verdecken Brocken die Öffnungen
_hoehlen_orte = [(_hl[k], _hl[k + 1]) for k in range(0, len(_hl), 7)] if "_hl" in globals() else []
FELSSTUECKE = [f_ for f_ in FELSSTUECKE if all(math.dist((f_[1], f_[3]), h_) > (11.0 + 3.0 * f_[6] if f_[0] < 4 else 11.0) for h_ in _hoehlen_orte)]   # große Klippenmodelle reichen weit über ihren Ursprung
# Felsmassiv im Burgbezirk (szenen/welt/felsmassiv.gd): Der Grund zwischen den Höfen ist nackter, gestufter Fels.
# Darum liegen dort keine einzelnen Brocken, Platten und Pflanzen mehr; die Klippen außen vor der Ringmauer bleiben.
E("Script", "res://szenen/welt/felsmassiv.gd", "33_felsmassiv")
E("Material", "res://material/felsmassiv.tres", "34_felsmassiv_mat")
_rx = [q[0] for q in _ring_flaeche]
_rz = [q[1] for q in _ring_flaeche]
_frei_fels = []
for k_ in range(0, len(TREPPEN) if "TREPPEN" in globals() else 0, 7):
    fx_, fz_, _, tx_, tz_, _, _ = TREPPEN[k_:k_ + 7]
    for t_ in [i_ / 6 for i_ in range(-2, 7)]:
        _frei_fels += [fx_ + (tx_ - fx_) * t_, fz_ + (tz_ - fz_) * t_, 4.0]
# Im Bergfried (Erdgeschoss mit der Wendeltreppe in der Ecke) steht kein Fels
_bfm = W(PD.BERGFRIED_KERNBURG)
_frei_fels += [_bfm[0], _bfm[1], 9.6]
# Bewuchs auf den Absätzen des Felsmassivs (setzt felsmassiv.gd selbst, es kennt die Felsoberfläche): Grasbüschel
# und Moospolster. Kein Farn: auf dem trockenen, offenen Fels stand er als einzelner dunkler Wedel wie ein Fremdkörper.
_BEWUCHS_MASSIV = list(range(GRAS, GRAS + 17)) + list(range(MOOS, MOOS + 12))
# Felsbrocken aus Fotoscans vor den Stufen des Felsmassivs (Mängelliste M7, M18): Modell, größte Ausdehnung (m), Tönung
# (Farbtexturen beim Laden entsättigt: werkzeuge/felsen_laden.py --grau 0.15; die Tönung hellt wie bei den übrigen Brocken auf)
# Farbe: so grau und dunkel wie der Fels ringsum (vorher bis 1,45-fach aufgehellt: auf den Absätzen lagen dann helle,
# beige Kappen wie Pilze auf dem grauen Fels, Rundgang 21. und 26.11.2026)
BROCKEN_MASSIV = [("boulder_01", 1.4, "0.82, 0.84, 0.87, 1"), ("rock_07", 0.3, "0.9, 0.92, 0.95, 1"),
                  ("namaqualand_boulder_03", 2.6, "0.78, 0.8, 0.84, 1"), ("namaqualand_boulder_05", 1.2, "0.76, 0.78, 0.82, 1")]
# Mauern im Bereich des Felsmassivs (Mängelliste M34): daneben nur ein flacher Felssockel, keine Brocken
_fm_bereich = (min(_rx) - 10, min(_rz) - 10, max(_rx) + 10, max(_rz) + 10)
_fm_mauern = []
for _linie in MAUERLINIEN:
    for (ax_, az_), (bx_, bz_) in zip(_linie, _linie[1:]):
        if (max(ax_, bx_) >= _fm_bereich[0] and min(ax_, bx_) <= _fm_bereich[2]
                and max(az_, bz_) >= _fm_bereich[1] and min(az_, bz_) <= _fm_bereich[3]):
            _fm_mauern += [ax_, az_, bx_, bz_]
# und die Burgwege (Rampe, Zwingerweg …): am Hang daneben kein hoher Fels
_fm_wege = []
for _linie in [WL(w_) for w_ in PD.BURGWEGE]:
    for (ax_, az_), (bx_, bz_) in zip(_linie, _linie[1:]):
        _fm_wege += [ax_, az_, bx_, bz_]
# (Die Fels-Haut gilt auch für den Küstenfels unter der Ringmauer, dort größer.)
# Felswand-Platten an den steilen Stufen des Felsmassivs (Mängelliste M7, M18): dieselben aufgerichteten Scans wie die
# Fels-Haut, ohne den großen Wandscan (die Stufen sind 1–4 m hoch)
_PLATTEN = _HAUT[:2]
_platten = (f'platten_modelle = PackedStringArray({", ".join(chr(34) + p_ + chr(34) for p_ in _PLATTEN)})\n'
            f'platten_lage = PackedFloat32Array({", ".join(str(round(v_, 4)) for p_ in _PLATTEN for v_ in _wandlage(p_).values())})\n'
            'platten_farben = PackedColorArray(1.2, 1.15, 1.04, 1, 1.13, 1.08, 0.98, 1)')
N("Felsmassiv", "Node3D", DS, f"""script = ExtResource("33_felsmassiv")
mauern = PackedVector2Array({", ".join(f"{v:.2f}" for v in _fm_mauern)})
wege = PackedVector2Array({", ".join(f"{v:.2f}" for v in _fm_wege)})
gelaende = NodePath("../../Gelaende")
bereich = Rect2({min(_rx) - 2:.1f}, {min(_rz) - 2:.1f}, {max(_rx) - min(_rx) + 4:.1f}, {max(_rz) - min(_rz) + 4:.1f})
material = ExtResource("34_felsmassiv_mat")
frei = PackedVector3Array({", ".join(f"{v:.2f}" for v in _frei_fels)})
bewuchs_modelle = PackedStringArray({", ".join(f'"{FELSMODELLE[m_][0]}"' for m_ in _BEWUCHS_MASSIV)})
bewuchs_arten = PackedInt32Array({", ".join("0" if GRAS <= m_ < MOOS else ("1" if m_ >= MOOS else "2") for m_ in _BEWUCHS_MASSIV)})
brocken_modelle = PackedStringArray({", ".join(f'"res://modelle/felsen/{n_}/{n_}.gltf"' for n_, _, _ in BROCKEN_MASSIV)})
brocken_masse = PackedFloat32Array({", ".join(f"{m_}" for _, m_, _ in BROCKEN_MASSIV)})
brocken_farben = PackedColorArray({", ".join(f_ for _, _, f_ in BROCKEN_MASSIV)})
{_platten}""")   # gelaende ist ein NodePath (kein Node-Export)
_vorher = len(FELSSTUECKE)
FELSSTUECKE = [f_ for f_ in FELSSTUECKE if not im_vieleck((f_[1], f_[3]), _ring_flaeche)]
# Vor dem Küstenfels keine Klippenscans und kein Geröll (Pflanzen bleiben)
_knetz = {}
for q_ in _kpkt:
    _knetz.setdefault((int(q_[0] // 20), int(q_[1] // 20)), []).append(q_)
def _nah_kueste(x_, z_, r_=24.0):
    gx_, gz_ = int(x_ // 20), int(z_ // 20)
    return any(math.dist((x_, z_), q_) < r_ for i_ in (-1, 0, 1) for j_ in (-1, 0, 1) for q_ in _knetz.get((gx_ + i_, gz_ + j_), ()))
FELSSTUECKE = [f_ for f_ in FELSSTUECKE if f_[0] >= FARN or not _nah_kueste(f_[1], f_[3])]
print("Felsmassiv im Burgbezirk; dort entfernt:", _vorher - len(FELSSTUECKE), "Brocken, Platten und Pflanzen;",
      len(_fm_mauern) // 4, "Mauer- und", len(_fm_wege) // 4, "Wegstücke begrenzen den Fels")
N("Felsen", "Node3D", DS, f"""script = ExtResource("30_felsen")
modelle = PackedStringArray({", ".join(f'"{p}"' for p, _, _ in FELSMODELLE)})
farben = PackedColorArray({", ".join(FARBEN.get(m, "1, 1, 1, 1") for m in range(len(FELSMODELLE)))})
stuecke = PackedFloat32Array({", ".join(f"{v:.6g}" for st in FELSSTUECKE for v in st)})""")
print("Felsen:", len(FELSSTUECKE) - _bewuchs, "aus", len(kandidaten), "Stellen in Reihen, Bewuchs:", _bewuchs,
      {FELSMODELLE[m][0].split("/")[-1]: sum(1 for s in FELSSTUECKE if s[0] == m) for m in range(4)})
