@tool
extends Node3D
## Felssockel unter den Hofmauern (wie im Referenzbild): eine geschlossene, zerklüftete Felswand, die genau unter der
## Mauer am Hofrand entlangläuft und vom Mauerfuß bis unter den Boden reicht. Gebaut wird sie aus Säulen, die die
## Bauskripte (werkzeuge/bau/teil_felsen.py) am Hofrand setzen; benachbarte Säulen desselben Abschnitts werden zu einer
## Wand verbunden. Die Wand ist leicht nach außen geböscht, hat Felsbänder mit vorstehenden Absätzen und eine
## unregelmäßige Oberfläche. An Toren und Wegen beginnt ein neuer Abschnitt, dort bleibt sie offen.

## Je Säule: x, z, Normale x, Normale z (nach außen), oben (knapp unter dem Hofboden), unten (unter dem Gelände), Abschnitt
@export var saeulen := PackedFloat32Array():
	set(w):
		saeulen = w
		if is_inside_tree():
			_baue()
@export var material: Material:
	set(w):
		material = w
		if is_inside_tree():
			_baue()
@export var kollision := true
## Größe der Felsformen: 1 unter den Hofmauern, größer an der hohen Küste (Bänder, Ausbuchtungen und Risse wachsen mit)
@export var massstab := 1.0:
	set(w):
		massstab = w
		if is_inside_tree():
			_baue()

## Fels-Haut aus Fotoscans (Mängelliste M17): Felswand-Platten stehen überlappend in Reihen vor der Wand und bilden
## ihre Oberfläche; die erzeugte Wand ist dann nur noch der glatte Grund dahinter (Böschung und große Ausbuchtungen).
## Modelle wie bei felsen.gd. Je Modell 7 Werte aus werkzeuge/bau/fels_wandlage.py, die die Platte aufrichten (die
## Scans liegen 30–45° gekippt): Neigung, Gier (Grad), Mitte x, Unterkante y, Front z, Breite, Höhe (Meter, Größe 1).
## Dazu eine Tönung je Modell. Leer: keine Haut, die Wand trägt ihre eigenen Blöcke und Klüfte.
@export var haut_modelle := PackedStringArray()
@export var haut_lage := PackedFloat32Array()
@export var haut_farben := PackedColorArray()

const SCHRITT := 7
const ZEILE := 0.7          # Höhe einer Zeile im Gitter (Meter)
const ABSTAND := 1.6        # so weit steht die Wand oben vor der Mauerlinie (die Mauer ist 3 m dick)

var _rauschen := FastNoiseLite.new()
var _grob := FastNoiseLite.new()
var _bloecke := FastNoiseLite.new()     # Felsblöcke: je Zelle ein Wert, die Zellen hoch und schmal (Klüfte senkrecht)
var _klueft := FastNoiseLite.new()      # Abstand zur nächsten Zellgrenze: dort reißt der Fels tief ein


func _ready() -> void:
	_baue()


func _baue() -> void:
	for kind in get_children():
		kind.free()
	if saeulen.size() < SCHRITT * 2:
		return
	_rauschen.seed = 3141
	_rauschen.frequency = 0.35
	_rauschen.fractal_octaves = 3
	_grob.seed = 2718
	_grob.frequency = 0.06
	for zelle: FastNoiseLite in [_bloecke, _klueft]:
		zelle.seed = 4242
		zelle.noise_type = FastNoiseLite.TYPE_CELLULAR
		zelle.frequency = 0.22
		zelle.cellular_jitter = 0.9
		zelle.fractal_type = FastNoiseLite.FRACTAL_NONE
	_bloecke.cellular_return_type = FastNoiseLite.RETURN_CELL_VALUE
	_klueft.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0xFFFFFFFF)   # Flächen nicht glätten: kantige Bruchflächen wie gespaltener Fels
	@warning_ignore("integer_division")
	var n := saeulen.size() / SCHRITT
	for k in n - 1:
		var i := k * SCHRITT
		var j := (k + 1) * SCHRITT
		if saeulen[i + 6] != saeulen[j + 6]:
			continue        # anderer Abschnitt: hier bleibt die Wand offen (Tor, Weg)
		var zeilen := maxi(2, ceili(maxf(saeulen[i + 4] - saeulen[i + 5], saeulen[j + 4] - saeulen[j + 5]) / ZEILE))
		var aussen := Vector3(saeulen[i + 2] + saeulen[j + 2], 0.0, saeulen[i + 3] + saeulen[j + 3]).normalized()
		# Deckfläche oben: von der Mauer bis an die Felskante, damit von oben keine Lücke klafft
		_viereck(st, _mauer(i), _mauer(j), _punkt(j, 0.0), _punkt(i, 0.0), Vector3.UP)
		for z in zeilen:
			var t0 := float(z) / zeilen
			var t1 := float(z + 1) / zeilen
			_viereck(st, _punkt(i, t0), _punkt(j, t0), _punkt(j, t1), _punkt(i, t1), aussen)
		# Kappen an den Enden eines Abschnitts: vom Fels zurück an die Mauerlinie, damit man nicht dahinter schaut
		# Richtung weg vom Streifen aus der Geometrie (an Ecken wäre die Kantenrichtung unbestimmt)
		var weg := (_innen(j, 0.5) + _punkt(j, 0.5)) - (_innen(i, 0.5) + _punkt(i, 0.5))
		if k == 0 or saeulen[i - SCHRITT + 6] != saeulen[i + 6]:
			_kappe(st, i, zeilen, -weg)
		if k + 1 == n - 1 or saeulen[j + SCHRITT + 6] != saeulen[j + 6]:
			_kappe(st, j, zeilen, weg)
	st.generate_normals()
	var mesh := st.commit()
	if mesh.get_surface_count() == 0:
		return
	if material:
		mesh.surface_set_material(0, material)
	var anzeige := MeshInstance3D.new()
	anzeige.name = "Mesh"
	anzeige.mesh = mesh
	add_child(anzeige)
	if kollision and not Engine.is_editor_hint():
		var koerper := StaticBody3D.new()
		koerper.name = "Kollision"
		var form := CollisionShape3D.new()
		form.shape = mesh.create_trimesh_shape()
		koerper.add_child(form)
		add_child(koerper)
	_baue_haut(n)


## Die Fels-Haut als felsen.gd-Kind. Je Abschnitt (zwischen Toren und Wegen) entlang der Wand alle 0,4–0,7 Plattenbreiten
## ein Stapel von unten nach oben (versetzt begonnen), je Lage 0,55–0,8 Plattenhöhen höher, so dass sich die Platten überdecken. Die Front einer
## Platte steht 0,25 m vor dem glatten Grund; die oberste endet unter der Hofkante, die äußersten bleiben 1 m vor den
## Enden des Abschnitts (dort schließt die Kappe).
func _baue_haut(n: int) -> void:
	const L := 7
	if haut_modelle.is_empty() or haut_lage.size() < haut_modelle.size() * L:
		return
	var zufall := RandomNumberGenerator.new()
	zufall.seed = 9090
	var stuecke := PackedFloat32Array()
	var k := 0
	while k < n - 1:
		# Säulen k .. e-1 bilden einen Abschnitt
		var e := k + 1
		while e < n and saeulen[e * SCHRITT + 6] == saeulen[k * SCHRITT + 6]:
			e += 1
		var laenge := 0.0
		var bis := PackedFloat32Array([0.0])     # Weg entlang der Säulen
		for q in range(k + 1, e):
			laenge += Vector2(saeulen[q * SCHRITT], saeulen[q * SCHRITT + 1]).distance_to(
				Vector2(saeulen[(q - 1) * SCHRITT], saeulen[(q - 1) * SCHRITT + 1]))
			bis.append(laenge)
		var weg := zufall.randf_range(0.5, 1.5)
		var hoch := 0.0
		for q in range(k, e):
			hoch = maxf(hoch, saeulen[q * SCHRITT + 4] - saeulen[q * SCHRITT + 5])
		while weg < laenge - 1.0:
			# Große Wandscans (über 10 m breit) nur an hohen Wänden, sonst gleich große Platten wie ein Raster
			var m := zufall.randi() % haut_modelle.size()
			for versuch in 4:
				if haut_lage[m * L + 5] < 10.0 or (hoch > 9.0 and zufall.randf() < 0.5):
					break
				m = zufall.randi() % haut_modelle.size()
			var lage := haut_lage.slice(m * L, m * L + L)
			# An der hohen Küste (Maßstab über 1) sind auch die kleinen Platten größer
			var breite := zufall.randf_range(9.0, 14.0) if lage[5] >= 10.0 else zufall.randf_range(2.6, 6.2) * minf(massstab, 1.8)
			var groesse := breite / lage[5]
			_haut_stapel(stuecke, k, bis, weg, zufall, m, lage, groesse)
			weg += breite * zufall.randf_range(0.4, 0.7)
		k = e
	if stuecke.is_empty():
		return
	var f: Node3D = (load("res://szenen/welt/felsen.gd") as GDScript).new()
	f.name = "Haut"
	f.set("farben", haut_farben)
	f.set("sichtweite", 600.0)
	f.set("modelle", haut_modelle)
	f.set("stuecke", stuecke)
	add_child(f)


## Ein Stapel Platten an der Stelle `weg` (Meter ab Säule k) eines Abschnitts
func _haut_stapel(stuecke: PackedFloat32Array, k: int, bis: PackedFloat32Array, weg: float,
		zufall: RandomNumberGenerator, m: int, lage: PackedFloat32Array, groesse: float) -> void:
	var q := 1
	while q < bis.size() - 1 and bis[q] < weg:
		q += 1
	var i := (k + q - 1) * SCHRITT
	var j := (k + q) * SCHRITT
	var f := clampf((weg - bis[q - 1]) / maxf(bis[q] - bis[q - 1], 0.01), 0.0, 1.0)
	var oben := lerpf(saeulen[i + 4], saeulen[j + 4], f)
	var unten := lerpf(saeulen[i + 5], saeulen[j + 5], f)
	if oben - unten < 1.5:
		return
	var normale := Vector2(lerpf(saeulen[i + 2], saeulen[j + 2], f), lerpf(saeulen[i + 3], saeulen[j + 3], f)).normalized()
	var tangente := Vector2(normale.y, -normale.x)        # lokal +x nach der Gier (Basis um y)
	var gier := rad_to_deg(atan2(normale.x, normale.y)) + lage[1]
	var y := unten - zufall.randf_range(0.0, 0.45) * lage[6] * groesse   # Stapel versetzt beginnen: keine Zeilen
	var erste := true
	while y < oben - 0.6:
		var g := groesse * zufall.randf_range(0.75, 1.25)
		g = minf(g, (oben - 0.1 - y) / lage[6])              # nicht über die Hofkante
		if g * lage[6] < 0.9 and not erste:
			break
		var mitte_y := y + lage[6] * g * 0.5
		var t := clampf((oben - mitte_y) / maxf(oben - unten, 0.01), 0.0, 1.0)
		var grund := _punkt(i, t).lerp(_punkt(j, t), f)
		var vor := Vector2(grund.x, grund.z) + normale * (0.25 - lage[4] * g) - tangente * lage[2] * g
		stuecke.append_array([m, vor.x, y - lage[3] * g, vor.y, gier + zufall.randf_range(-12.0, 12.0),
			lage[0] + zufall.randf_range(-7.0, 5.0), g])
		y += lage[6] * g * zufall.randf_range(0.55, 0.8)
		erste = false


## Seitliche Kappe einer Säule: Fläche zwischen der Felsfront und der Mauerlinie über die ganze Höhe
func _kappe(st: SurfaceTool, i: int, zeilen: int, aussen: Vector3) -> void:
	for z in zeilen:
		var t0 := float(z) / zeilen
		var t1 := float(z + 1) / zeilen
		_viereck(st, _innen(i, t0), _punkt(i, t0), _punkt(i, t1), _innen(i, t1), aussen)


## Punkt auf der Mauerlinie (innen, hinter der Felsfront) bei t
func _innen(i: int, t: float) -> Vector3:
	var y := lerpf(saeulen[i + 4], saeulen[i + 5], t)
	return Vector3(saeulen[i] + saeulen[i + 2] * 0.9, y, saeulen[i + 1] + saeulen[i + 3] * 0.9)


## Punkt an der Mauer (oben, auf der Mauerlinie), dort beginnt die Deckfläche
func _mauer(i: int) -> Vector3:
	return Vector3(saeulen[i] + saeulen[i + 2] * 0.9, saeulen[i + 4], saeulen[i + 1] + saeulen[i + 3] * 0.9)


## Punkt der Felswand in Säule i bei t (0 oben, 1 unten)
func _punkt(i: int, t: float) -> Vector3:
	var x := saeulen[i]
	var z := saeulen[i + 1]
	var nx := saeulen[i + 2]
	var nz := saeulen[i + 3]
	var oben := saeulen[i + 4]
	var y := lerpf(oben, saeulen[i + 5], t)
	var tiefe := oben - y
	# Rauschen im Maßstab der Felsformen
	var m := massstab
	var rx := x / m
	var ry := y / m
	var rz := z / m
	# Böschung nach unten, dann gespaltener Fels: hohe, schmale Blöcke stehen verschieden weit vor, an ihren Grenzen
	# reißen tiefe senkrechte Klüfte ein; dazu Felsbänder mit vorstehenden Absätzen und eine feine Oberfläche
	var vor := ABSTAND + tiefe * 0.1
	# Hohe Küstenwände (Maßstab über 1): Der Fuß tritt weit vor (Schuttfuß einer Klippe) und entlang der Wand wechseln
	# vorspringende Felsrippen mit Buchten, unter der Hofkante beginnend. Vorher fast senkrecht: aus der Ferne ein
	# grauer Kasten unter der Burg (Fernsicht 28.11.2026)
	if m > 1.0:
		var unten_anteil := clampf(tiefe / maxf(oben - saeulen[i + 5], 1.0), 0.0, 1.0)
		vor += tiefe * 0.16 * unten_anteil
		vor += (_grob.get_noise_2d(rx * 0.35 + 77.0, rz * 0.35) + 0.25) * 2.2 * m * smoothstep(0.05, 0.35, t)
	vor += (_grob.get_noise_3d(rx, ry * 0.6, rz) + 0.4) * 0.6 * m          # große Ausbuchtungen
	if not haut_modelle.is_empty():
		return Vector3(x + nx * maxf(vor, 1.55), y, z + nz * maxf(vor, 1.55))   # Grund hinter der Fels-Haut
	vor += (_bloecke.get_noise_3d(rx, ry * 0.3, rz) + 0.3) * 1.5 * m       # Blöcke
	var naht := _klueft.get_noise_3d(rx, ry * 0.3, rz)                      # klein an den Zellgrenzen
	vor -= (1.0 - smoothstep(-0.98, -0.82, naht)) * 1.6 * m                 # tiefe Klüfte zwischen den Blöcken
	vor += _rauschen.get_noise_3d(x * 1.1, y * 1.4, z * 1.1) * 0.3         # feine Oberfläche (immer klein)
	vor -= absf(_rauschen.get_noise_3d(rx * 3.0, ry * 0.25, rz * 3.0)) * 0.5 * m   # feine senkrechte Risse
	vor += _band(rx, ry, rz) * m
	if t == 0.0:
		vor = ABSTAND + maxf(0.0, (_grob.get_noise_3d(rx, ry * 0.6, rz) + 0.4) * 1.0)   # oben dicht an der Mauer
	vor = maxf(vor, 1.55)
	var dy := 0.0 if t == 0.0 else _rauschen.get_noise_3d(rx + 50.0, ry, rz) * 0.25 * m
	return Vector3(x + nx * vor, y + dy, z + nz * vor)


## Felsbänder: etwa alle 3 m ein Absatz, der bis 0,7 m vorsteht, nicht überall; die Bänder laufen schräg und unregelmäßig
func _band(x: float, y: float, z: float) -> float:
	var hoehe := 3.2 + _grob.get_noise_2d(x * 0.7, z * 0.7) * 1.2
	var f := fposmod(y + _grob.get_noise_2d(x * 1.3 + 100.0, z * 1.3) * 3.5, hoehe) / hoehe
	var staerke := clampf(0.5 + _grob.get_noise_2d(x * 2.1 + 40.0, z * 2.1) * 1.2, 0.0, 1.0)   # nicht überall ein Absatz
	return (smoothstep(0.75, 0.95, f) * 0.7 - smoothstep(0.0, 0.2, f) * 0.15) * staerke


func _viereck(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, aussen: Vector3) -> void:
	var nrm := (b - a).cross(d - a)
	if nrm.dot(aussen) > 0.0:
		for p in [a, c, b, a, d, c]:
			st.add_vertex(p)
	else:
		for p in [a, b, c, a, c, d]:
			st.add_vertex(p)
