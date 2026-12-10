@tool
extends Node3D
## Felsmassiv im Burgbezirk (wie im Referenzbild): Der Grund zwischen den Burghöfen, dem Burgweg und der Ringmauer ist
## nackter Fels. Über das Gelände legt sich ein fein aufgelöstes Felsnetz (1 m) aus kantigen Felsbänken: flache Absätze,
## dazwischen fast senkrechte Stufen, die schräg und unregelmäßig laufen, und Klüfte zwischen den Blöcken. Wo der
## Fels hingehört, steht in der Geländemaske (Blau 0,5 = Felsgrund); auf Wegen (Rot) und in den Höfen (Blau 1) taucht
## das Netz unter den Boden, so dass keine Kante zu sehen ist. Der Fels liegt nie unter dem Gelände.

@export var gelaende: NodePath
## Bereich (Welt x, z, Breite, Tiefe), über den das Netz gelegt wird
@export var bereich := Rect2()
@export var material: Material
@export var raster := 1.0
@export var kachel := 32
@export var kollision := true
## Stellen ohne Fels (x, z, Radius), z. B. an den Treppen auf die Mauern
@export var frei := PackedVector3Array()
## Bewuchs auf den flachen Absätzen (wie im Referenzbild: Grasbüschel und Moospolster in Flecken, ab und zu Farn):
## Modelle wie bei felsen.gd ("res://…gltf#n"), je Modell eine Art (0 Gras, 1 Moos, 2 Farn)
@export var bewuchs_modelle := PackedStringArray()
@export var bewuchs_arten := PackedInt32Array()
## Anteil der Absatzfläche (je m²) mit einer Pflanze, in den Flecken
@export var bewuchs_dichte := 0.6
## Felsbrocken aus Fotoscans (Mängelliste M7, M18): Sie liegen halb eingegraben vor den Stufen zwischen den Felsbänken
## und verdecken deren glatte, kantige Flächen; vereinzelt liegen kleinere auf den Absätzen. Modelle wie bei felsen.gd,
## je Modell seine größte Ausdehnung in Metern (zum Skalieren) und eine Tönung.
@export var brocken_modelle := PackedStringArray()
@export var brocken_masse := PackedFloat32Array()
@export var brocken_farben := PackedColorArray()
## Wahrscheinlichkeit für einen Brocken je Rasterfeld (2,6 m) an einer Stufe
@export var brocken_dichte := 0.55
## Felswand-Platten aus Fotoscans an den steilen Stufen zwischen den Felsbänken (Mängelliste M7, M18): Sie bilden
## die Stufenflächen, die sonst als glatte, weich gerundete Netzflächen zu sehen sind. Lage je Modell wie bei der
## Fels-Haut (felssockel.gd, werkzeuge/bau/fels_wandlage.py: 7 Werte), dazu eine Tönung.
@export var platten_modelle := PackedStringArray()
@export var platten_lage := PackedFloat32Array()
@export var platten_farben := PackedColorArray()
## Wahrscheinlichkeit für eine Platte je Rasterfeld (3 m) an einer Stufe
@export var platten_dichte := 0.8
## Mauern (Paare von Endpunkten, Welt x/z): Daneben bleibt der Fels ein flacher Sockel, sonst wüchsen seine Blöcke über
## niedrige Mauern und in die Wege (Mängelliste M34). Volle Höhe erst ab `mauer_abstand` Metern.
@export var mauern := PackedVector2Array()
@export var mauer_abstand := 7.0
@export var mauer_sockel := 0.4
## Wege (Paare von Endpunkten): Am Hang neben einem Weg wird der Fels ebenso flach, aber über eine weitere Strecke
## (sonst stehen dort mannshohe, kantige Felszacken, Mängelliste M34 an der Rampe)
@export var wege := PackedVector2Array()
@export var weg_abstand := 14.0

const _M_ZELLE := 2.0
var _m_abstand := PackedFloat32Array()   # Nähe zu Mauern und Wegen je Rasterpunkt (2 m): 0 daran, 1 weit genug weg
var _m_n := Vector2i.ZERO

var _g: Node
var _maske: Image
var _m_ursprung := Vector2.ZERO
var _m_groesse := Vector2.ONE
var _band := FastNoiseLite.new()
var _kluft := FastNoiseLite.new()
var _fein := FastNoiseLite.new()
var _block := FastNoiseLite.new()     # Felsblöcke: je Zelle eine Höhe (Zellen entlang des Hangs gestreckt: Rippen)
var _naht := FastNoiseLite.new()      # Zellgrenzen: dort reißt eine Kluft ein
var _flecken := FastNoiseLite.new()   # wo auf den Absätzen etwas wächst
var _zufall := RandomNumberGenerator.new()
var _pflanzen := PackedFloat32Array() # für felsen.gd: Modell, x, y, z, Gier, Neigung, Größe
var _brocken := PackedFloat32Array()  # ebenso, für die Felsbrocken
var _brocken_felder := {}             # belegte Rasterfelder (je Feld höchstens ein Brocken)
var _zufall_brocken := RandomNumberGenerator.new()   # eigener Zufall: der Bewuchs bleibt, wie er war
var _platten := PackedFloat32Array()  # ebenso, für die Felswand-Platten
var _platten_felder := {}
var _zufall_platten := RandomNumberGenerator.new()


func _ready() -> void:
	if Engine.is_editor_hint():
		return
	_g = get_node_or_null(gelaende)
	if _g == null or bereich.size == Vector2.ZERO:
		return
	var mat: ShaderMaterial = _g.get("material") as ShaderMaterial
	if mat:
		var tex := mat.get_shader_parameter("maske") as Texture2D
		if tex:
			_maske = tex.get_image()
			if _maske and _maske.is_compressed():
				_maske.decompress()
		_m_ursprung = mat.get_shader_parameter("welt_ursprung")
		_m_groesse = mat.get_shader_parameter("welt_groesse")
	if _maske == null:
		return
	_band.seed = 77
	_band.frequency = 0.012
	_kluft.seed = 1234
	_kluft.noise_type = FastNoiseLite.TYPE_CELLULAR
	_kluft.frequency = 0.11
	_kluft.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	_fein.seed = 99
	_fein.frequency = 0.5
	_fein.fractal_octaves = 2
	for z: FastNoiseLite in [_block, _naht]:
		z.seed = 2025
		z.noise_type = FastNoiseLite.TYPE_CELLULAR
		z.frequency = 0.16
		z.cellular_jitter = 1.0
		z.fractal_type = FastNoiseLite.FRACTAL_NONE
	_block.cellular_return_type = FastNoiseLite.RETURN_CELL_VALUE
	_naht.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	_flecken.seed = 515
	_flecken.frequency = 0.07
	_zufall.seed = 8080
	_zufall_brocken.seed = 4711
	_zufall_platten.seed = 2311
	_mauer_raster()
	var nx := ceili(bereich.size.x / (kachel * raster))
	var nz := ceili(bereich.size.y / (kachel * raster))
	for kx in nx:
		for kz in nz:
			_baue_kachel(bereich.position + Vector2(kx, kz) * kachel * raster)
	_platten_am_hang()
	_setze_bewuchs()
	_setze_brocken()
	_setze_platten()


## Abstand zur nächsten Mauer auf einem 2-m-Raster über dem Bereich (nur bis mauer_abstand gerechnet)
func _mauer_raster() -> void:
	if mauern.size() < 2 and wege.size() < 2:
		return
	_m_n = Vector2i(ceili(bereich.size.x / _M_ZELLE) + 2, ceili(bereich.size.y / _M_ZELLE) + 2)
	_m_abstand.resize(_m_n.x * _m_n.y)
	_m_abstand.fill(1.0)
	for liste: Array in [[mauern, mauer_abstand], [wege, weg_abstand]]:
		var linien: PackedVector2Array = liste[0]
		var weite: float = liste[1]
		for k in range(0, linien.size() - 1, 2):
			var a := linien[k]
			var b := linien[k + 1]
			var lo := (Vector2(minf(a.x, b.x), minf(a.y, b.y)) - bereich.position - Vector2.ONE * weite) / _M_ZELLE
			var hi := (Vector2(maxf(a.x, b.x), maxf(a.y, b.y)) - bereich.position + Vector2.ONE * weite) / _M_ZELLE
			for iz in range(maxi(floori(lo.y), 0), mini(ceili(hi.y), _m_n.y - 1) + 1):
				for ix in range(maxi(floori(lo.x), 0), mini(ceili(hi.x), _m_n.x - 1) + 1):
					var p := bereich.position + Vector2(ix, iz) * _M_ZELLE
					var d := p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)) / weite
					var i := iz * _m_n.x + ix
					if d < _m_abstand[i]:
						_m_abstand[i] = d


## Nähe zu Mauern und Wegen (bilinear aus dem Raster): 0 daran, 1 weit genug weg (Mauer 7 m, Weg 14 m)
func _mauer_bei(x: float, z: float) -> float:
	if _m_abstand.is_empty():
		return 1.0
	var u := (Vector2(x, z) - bereich.position) / _M_ZELLE
	var ix := clampi(floori(u.x), 0, _m_n.x - 2)
	var iz := clampi(floori(u.y), 0, _m_n.y - 2)
	var fx := clampf(u.x - ix, 0.0, 1.0)
	var fz := clampf(u.y - iz, 0.0, 1.0)
	var i := iz * _m_n.x + ix
	return lerpf(lerpf(_m_abstand[i], _m_abstand[i + 1], fx), lerpf(_m_abstand[i + _m_n.x], _m_abstand[i + _m_n.x + 1], fx), fz)


## Die Brocken als felsen.gd-Kind, mit Kollision (vereinfachte Form der Scans)
func _setze_brocken() -> void:
	if _brocken.is_empty() or brocken_modelle.is_empty():
		return
	var f: Node3D = (load("res://szenen/welt/felsen.gd") as GDScript).new()
	f.name = "Brocken"
	f.set("farben", brocken_farben)
	f.set("kachel", 96.0)
	f.set("sichtweite", 450.0)      # prägen auch die Ansicht aus der Ferne (der Fels wirkte von oben wie Kies)
	f.set("zellgroesse", 96.0)
	f.set("zell_laden_ab", 520.0)   # über der Sichtweite, sonst ploppen sie auf
	f.set("modelle", brocken_modelle)
	f.set("stuecke", _brocken)
	add_child(f)


## Vor einer steilen Stufe (Dreieck abc) vielleicht ein Brocken, halb im Fels; auf flachen Absätzen selten ein kleiner
func _brocken_auf(a: Vector3, b: Vector3, c: Vector3, w: float) -> void:
	if brocken_modelle.is_empty() or w < 0.85:
		return
	var n := (b - a).cross(c - a).normalized()
	var m_ := (a + b + c) / 3.0
	var feld := Vector2i(floori(m_.x / 2.6), floori(m_.z / 2.6))
	if _brocken_felder.has(feld) or _mauer_bei(m_.x, m_.z) < 0.57:
		return
	var steil := absf(n.y) < 0.6
	var chance := brocken_dichte if steil else (brocken_dichte * 0.05 if absf(n.y) > 0.85 else brocken_dichte * 0.25)
	if _zufall_brocken.randf() > chance:
		return
	_brocken_felder[feld] = true
	var groesse := _zufall_brocken.randf_range(1.3, 2.6) if steil else _zufall_brocken.randf_range(0.6, 1.3)
	var lage := m_
	var waag := Vector3(n.x, 0.0, n.z)
	if waag.length() > 0.05:
		# in den Fels hinein: zur höheren Seite der Stufe
		waag = waag.normalized()
		if _punkt(m_.x + waag.x * 1.5, m_.z + waag.z * 1.5).y < _punkt(m_.x - waag.x * 1.5, m_.z - waag.z * 1.5).y:
			waag = -waag
		lage += waag * groesse * 0.3
	lage.y -= groesse * 0.3
	var modell := _zufall_brocken.randi() % brocken_modelle.size()
	var mass := brocken_masse[modell] if modell < brocken_masse.size() else 1.0
	_brocken.append_array([modell, lage.x, lage.y, lage.z, _zufall_brocken.randf_range(0.0, 360.0),
		_zufall_brocken.randf_range(-15.0, 25.0), groesse / maxf(mass, 0.01)])


## Auch steile Hänge im Bereich bekommen Felswand-Platten: das Gelände außerhalb des Felsgrunds und der flache Fels
## neben Mauern und Wegen (z. B. die Hänge an der Rampe). Dort zeigten sich weich gerundete Buckel, auf dem Gelände mit
## einer unter 45° gestreckten Felstextur (Terrain3D projiziert erst ab 45° seitlich). Die Platten treten wie Felsbänke
## aus dem Hang, Front talwärts, Fuß eingegraben; nicht auf Wegen, in Höfen und dicht an Mauern.
func _platten_am_hang() -> void:
	const L := 7
	const RASTER := 3.2
	if platten_modelle.is_empty() or platten_lage.size() < platten_modelle.size() * L:
		return
	var zufall := RandomNumberGenerator.new()
	zufall.seed = 6262
	for iz in int(bereich.size.y / RASTER):
		for ix in int(bereich.size.x / RASTER):
			var x := bereich.position.x + (ix + zufall.randf_range(0.1, 0.9)) * RASTER
			var z := bereich.position.y + (iz + zufall.randf_range(0.1, 0.9)) * RASTER
			# Im Felsgrund nur, wo der Fels neben Mauern und Wegen flach bleibt (dort folgt er dem Hang, ohne Stufen)
			var nah := _mauer_bei(x, z)
			if nah < 0.1 or (_gewicht(x, z) > 0.05 and nah >= 0.57):
				continue
			var h: float = maxf(_g.hoehe_bei(x, z), _punkt(x, z).y)
			var gx: float = (_g.hoehe_bei(x + 1.0, z) - _g.hoehe_bei(x - 1.0, z)) * 0.5
			var gz: float = (_g.hoehe_bei(x, z + 1.0) - _g.hoehe_bei(x, z - 1.0)) * 0.5
			var steil := Vector2(gx, gz).length()
			if steil < 0.6 or steil > 3.0 or zufall.randf() > platten_dichte:
				continue
			# Maske: nicht auf Wegen (Rot), in Höfen und auf Pflaster (Blau über 0,6), nicht am Loch
			var u := (Vector2(x, z) - _m_ursprung) / _m_groesse * Vector2(_maske.get_width(), _maske.get_height())
			var c := _maske.get_pixel(clampi(int(u.x), 0, _maske.get_width() - 1), clampi(int(u.y), 0, _maske.get_height() - 1))
			if c.r > 0.08 or c.b > 0.6 or _g.am_loch(x, z, 5.0):
				continue
			var feld := Vector2i(floori(x / 3.0), floori(z / 3.0))
			if _platten_felder.has(feld):
				continue
			_platten_felder[feld] = true
			var tal := -Vector2(gx, gz) / steil              # talwärts
			var m := zufall.randi() % platten_modelle.size()
			var lage := platten_lage.slice(m * L, m * L + L)
			var g := zufall.randf_range(2.2, 4.2) / lage[5]
			var tangente := Vector2(tal.y, -tal.x)
			var ort := Vector2(x, z) + tal * (0.3 - lage[4] * g) - tangente * lage[2] * g
			_platten.append_array([m, ort.x, h - lage[6] * g * 0.45 - lage[3] * g, ort.y,
				rad_to_deg(atan2(tal.x, tal.y)) + lage[1] + zufall.randf_range(-15.0, 15.0),
				lage[0] + zufall.randf_range(-6.0, 8.0), g])


## Die Felswand-Platten als felsen.gd-Kind, mit Kollision
func _setze_platten() -> void:
	if _platten.is_empty():
		return
	var f: Node3D = (load("res://szenen/welt/felsen.gd") as GDScript).new()
	f.name = "Platten"
	f.set("farben", platten_farben)
	f.set("kachel", 96.0)
	f.set("sichtweite", 450.0)
	f.set("zellgroesse", 96.0)
	f.set("zell_laden_ab", 520.0)
	f.set("modelle", platten_modelle)
	f.set("stuecke", _platten)
	add_child(f)


## An einer steilen Stufe (Dreieck abc) vielleicht eine aufgerichtete Felswand-Platte: Front talwärts knapp vor der
## Stufe, so hoch wie die Stufe und etwas mehr, der Fuß im unteren Absatz
func _platte_auf(a: Vector3, b: Vector3, c: Vector3, w: float) -> void:
	const L := 7
	if platten_modelle.is_empty() or platten_lage.size() < platten_modelle.size() * L or w < 0.85:
		return
	var n := (b - a).cross(c - a).normalized()
	if absf(n.y) > 0.75:
		return
	var m_ := (a + b + c) / 3.0
	var feld := Vector2i(floori(m_.x / 3.0), floori(m_.z / 3.0))
	if _platten_felder.has(feld) or _mauer_bei(m_.x, m_.z) < 0.57:
		return
	var waag := Vector2(n.x, n.z)
	if waag.length() < 0.05:
		return
	waag = waag.normalized()
	# talwärts: zur tieferen Seite der Stufe
	var vorn := _punkt(m_.x + waag.x * 1.8, m_.z + waag.y * 1.8)
	var hinten := _punkt(m_.x - waag.x * 1.8, m_.z - waag.y * 1.8)
	if vorn.y > hinten.y:
		waag = -waag
		var tausch := vorn
		vorn = hinten
		hinten = tausch
	var stufe := hinten.y - vorn.y
	if stufe < 0.7 or _zufall_platten.randf() > platten_dichte:
		return
	_platten_felder[feld] = true
	var m := _zufall_platten.randi() % platten_modelle.size()
	var lage := platten_lage.slice(m * L, m * L + L)
	var g := clampf((stufe + _zufall_platten.randf_range(0.3, 0.9)) / lage[6], 1.6 / lage[5], 4.8 / lage[5])
	var tangente := Vector2(waag.y, -waag.x)
	var ort := Vector2(m_.x, m_.z) + waag * (0.2 - lage[4] * g) - tangente * lage[2] * g
	var fuss := vorn.y - _zufall_platten.randf_range(0.2, 0.5)
	_platten.append_array([m, ort.x, fuss - lage[3] * g, ort.y,
		rad_to_deg(atan2(waag.x, waag.y)) + lage[1] + _zufall_platten.randf_range(-14.0, 14.0),
		lage[0] + _zufall_platten.randf_range(-6.0, 10.0), g])


## Die Pflanzen als felsen.gd-Kind (MultiMesh je Modell, ohne Kollision, in Kacheln für die Sichtweite)
func _setze_bewuchs() -> void:
	if _pflanzen.is_empty() or bewuchs_modelle.is_empty():
		return
	var f: Node3D = (load("res://szenen/welt/felsen.gd") as GDScript).new()
	f.name = "Bewuchs"
	f.set("farben", PackedColorArray())
	f.set("kachel", 96.0)       # groß genug, dass je Kachel und Modell mehrere Stücke zusammenkommen (Draw Calls)
	f.set("sichtweite", 260.0)
	f.set("zellgroesse", 96.0)      # erst gebaut, wenn der Spieler nah ist (Phase 2, docs/05-phase2-zellen.md)
	f.set("zell_laden_ab", 320.0)
	var ohne := PackedInt32Array()
	for m in bewuchs_modelle.size():
		ohne.append(m)
	f.set("ohne_kollision", ohne)
	f.set("modelle", bewuchs_modelle)
	f.set("stuecke", _pflanzen)
	add_child(f)


## Auf einem flachen Absatz (Dreieck abc mit nach oben weisender Normale) vielleicht eine Pflanze
func _bewuchs_auf(a: Vector3, b: Vector3, c: Vector3, w: float) -> void:
	if bewuchs_modelle.is_empty() or w < 0.6:
		return
	var n := (b - a).cross(c - a).normalized()
	if absf(n.y) < 0.88:
		return                                   # Stufen und Klüfte bleiben kahl
	var m_ := (a + b + c) / 3.0
	var fleck := _flecken.get_noise_2d(m_.x, m_.z)
	if fleck < -0.15 or _zufall.randf() > bewuchs_dichte * smoothstep(-0.15, 0.3, fleck):
		return
	# Stelle im Dreieck
	var r1 := _zufall.randf()
	var r2 := _zufall.randf()
	if r1 + r2 > 1.0:
		r1 = 1.0 - r1
		r2 = 1.0 - r2
	var q := a + (b - a) * r1 + (c - a) * r2
	# Art: Gras am häufigsten, dann Moos, selten Farn
	var wurf := _zufall.randf()
	var art := 0 if wurf < 0.55 else (1 if wurf < 0.9 else 2)
	var wahl: Array[int] = []
	for k in bewuchs_arten.size():
		if bewuchs_arten[k] == art:
			wahl.append(k)
	if wahl.is_empty():
		return
	var modell: int = wahl[_zufall.randi() % wahl.size()]
	var groesse := [_zufall.randf_range(1.0, 1.6), _zufall.randf_range(26.0, 40.0), _zufall.randf_range(0.8, 1.3)][art] as float
	_pflanzen.append_array([modell, q.x, q.y - 0.04, q.z, _zufall.randf_range(0.0, 360.0), 0.0, groesse])


## Wie stark hier Fels ist (0 bis 1): Felsgrund laut Maske, nicht auf Wegen
func _gewicht(x: float, z: float) -> float:
	var u := (Vector2(x, z) - _m_ursprung) / _m_groesse * Vector2(_maske.get_width(), _maske.get_height()) - Vector2(0.5, 0.5)
	var ix := clampi(int(floor(u.x)), 0, _maske.get_width() - 2)
	var iz := clampi(int(floor(u.y)), 0, _maske.get_height() - 2)
	var fx := clampf(u.x - ix, 0.0, 1.0)
	var fz := clampf(u.y - iz, 0.0, 1.0)
	var c := _maske.get_pixel(ix, iz).lerp(_maske.get_pixel(ix + 1, iz), fx).lerp(
		_maske.get_pixel(ix, iz + 1).lerp(_maske.get_pixel(ix + 1, iz + 1), fx), fz)
	var fels := smoothstep(0.3, 0.45, c.b) * (1.0 - smoothstep(0.6, 0.8, c.b))
	# An Löchern im Gelände (Gang zum Untergrundhafen) bleibt der Fels weg, sonst spannt er sich über die Öffnung
	if _g.am_loch(x, z, 4.0):
		return 0.0
	for f in frei:
		if Vector2(x - f.x, z - f.y).length() < f.z:
			return 0.0
	return fels * (1.0 - smoothstep(0.08, 0.35, c.r))


## Höhe der Felsoberfläche (ohne Rand-Überblendung)
func _fels(x: float, z: float, h: float) -> float:
	# Felsbänke: etwa alle 3,4 m eine Stufe; die Stufen laufen schräg (Verwerfung) und unregelmäßig
	var stufe := 3.4 + _band.get_noise_2d(x * 2.0, z * 2.0) * 1.0
	var schief := _band.get_noise_2d(x, z) * stufe * 0.9 + x * 0.03 - z * 0.02
	var b := (h + schief) / stufe
	var f := b - floorf(b)
	# unten in jeder Bank die steile Stufe, darüber der fast flache Absatz (leicht nach außen geneigt)
	var y := (floorf(b) + smoothstep(0.0, 0.1, f) - (1.0 - f) * 0.04) * stufe - schief
	# Klüfte zwischen den Blöcken
	var k := _kluft.get_noise_2d(x, z)
	y -= (1.0 - smoothstep(-0.95, -0.75, k)) * 0.9
	# Kanten und Flächen nicht glatt
	y += _fein.get_noise_2d(x, z) * 0.18
	# Auf steilem Grund (an den Mauern in schmalen Zwingern) würden die Stufen zu schmalen, hohen Zähnen:
	# dort nur flache Stufen und raue Oberfläche
	var gx: float = _g.hoehe_bei(x + 1.0, z) - _g.hoehe_bei(x - 1.0, z)
	var gz: float = _g.hoehe_bei(x, z + 1.0) - _g.hoehe_bei(x, z - 1.0)
	var steil := sqrt(gx * gx + gz * gz) * 0.5
	var staerke := 1.0 - smoothstep(0.35, 0.9, steil)
	y = h + (y - h) * staerke
	# Felsblöcke (wie im Modell des Spielers): Jede Zelle steht verschieden hoch, an den Grenzen reißt der Fels ein. Auf
	# steilem Grund (an den Felswänden unter den Höfen) werden daraus höhere Felszacken.
	var q := Vector2(x, z)
	var blockhoehe := (_block.get_noise_2d(q.x, q.y) + 1.0) * 0.5            # 0 bis 1
	var kluft := 1.0 - smoothstep(-0.97, -0.8, _naht.get_noise_2d(q.x, q.y))  # 1 in der Kluft
	var relief := lerpf(1.3, 2.6, 1.0 - staerke)
	y += blockhoehe * relief - kluft * 0.9 + _fein.get_noise_2d(x * 2.0, z * 2.0) * 0.15
	# nie mehr als 4,5 m über dem Gelände, an Mauern nur ein flacher Sockel
	var hoechstens := lerpf(mauer_sockel, 4.5, smoothstep(0.14, 1.0, _mauer_bei(x, z)))
	return clampf(y, h + 0.05, h + hoechstens)


func _punkt(x: float, z: float) -> Vector3:
	var h: float = _g.hoehe_bei(x, z)
	var w := _gewicht(x, z)
	if w <= 0.001:
		return Vector3(x, h - 0.8, z)
	return Vector3(x, lerpf(h - 0.8, _fels(x, z, h), smoothstep(0.0, 0.6, w)), z)


func _baue_kachel(start: Vector2) -> void:
	var n := kachel + 1
	var punkte: Array[Vector3] = []
	var gew := PackedFloat32Array()
	var irgendwo := false
	for iz in n:
		for ix in n:
			var x := start.x + ix * raster
			var z := start.y + iz * raster
			var w := _gewicht(x, z)
			gew.append(w)
			if w > 0.001:
				irgendwo = true
	if not irgendwo:
		return
	for iz in n:
		for ix in n:
			var k := iz * n + ix
			var x := start.x + ix * raster
			var z := start.y + iz * raster
			# nur Punkte in der Nähe von Fels brauchen die genaue Höhe
			var nah := gew[k] > 0.001
			if not nah:
				for d in [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1]]:
					var jx: int = ix + d[0]
					var jz: int = iz + d[1]
					if jx >= 0 and jx < n and jz >= 0 and jz < n and gew[jz * n + jx] > 0.001:
						nah = true
			# auch Punkte ohne Fels liegen auf ihrer echten Höhe (knapp unter dem Gelände), sonst entstehen Spitzen
			punkte.append(_punkt(x, z) if nah else Vector3(x, _g.hoehe_bei(x, z) - 0.8, z))
	# Verwittert statt zackig (Rückmeldung 26.11.2026: einzelne Rasterpunkte sprangen bis 2,6 m und bildeten spitze
	# Zähne): Höhen zweimal geglättet (Mitte doppelt gewichtet), nur über dem Gelände, nie darunter
	for durchgang in 2:
		var neu: Array[Vector3] = punkte.duplicate()
		for iz in range(1, n - 1):
			for ix in range(1, n - 1):
				var k := iz * n + ix
				if gew[k] <= 0.001:
					continue
				var summe := punkte[k].y * 4.0
				var gewicht := 4.0
				for d in [[-1, 0], [1, 0], [0, -1], [0, 1]]:
					summe += punkte[(iz + d[1]) * n + ix + d[0]].y * 2.0
					gewicht += 2.0
				for d in [[-1, -1], [1, -1], [-1, 1], [1, 1]]:
					summe += punkte[(iz + d[1]) * n + ix + d[0]].y
					gewicht += 1.0
				var h: float = _g.hoehe_bei(punkte[k].x, punkte[k].z)
				neu[k].y = maxf(summe / gewicht, minf(punkte[k].y, h + 0.05))
		punkte = neu
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)   # weiche Normalen: gerundete, verwitterte Felsbänke; Kanten und Körnung kommen aus der Textur
	var dreiecke := 0
	for iz in kachel:
		for ix in kachel:
			var a := iz * n + ix
			var b := a + 1
			var c := a + n
			var d := c + 1
			if gew[a] <= 0.001 and gew[b] <= 0.001 and gew[c] <= 0.001 and gew[d] <= 0.001:
				continue
			# im Uhrzeigersinn von oben gesehen (Vorderseite nach oben)
			for i in [a, b, d, a, d, c]:
				st.add_vertex(punkte[i])
			dreiecke += 2
			_bewuchs_auf(punkte[a], punkte[b], punkte[d], minf(gew[a], minf(gew[b], gew[d])))
			_bewuchs_auf(punkte[a], punkte[d], punkte[c], minf(gew[a], minf(gew[d], gew[c])))
			_brocken_auf(punkte[a], punkte[b], punkte[d], minf(gew[a], minf(gew[b], gew[d])))
			_brocken_auf(punkte[a], punkte[d], punkte[c], minf(gew[a], minf(gew[d], gew[c])))
			_platte_auf(punkte[a], punkte[b], punkte[d], minf(gew[a], minf(gew[b], gew[d])))
			_platte_auf(punkte[a], punkte[d], punkte[c], minf(gew[a], minf(gew[d], gew[c])))
	if dreiecke == 0:
		return
	st.generate_normals()
	var mesh := st.commit()
	if material:
		mesh.surface_set_material(0, material)
	var anzeige := MeshInstance3D.new()
	anzeige.name = "Fels_%d_%d" % [int(start.x), int(start.y)]
	anzeige.mesh = mesh
	add_child(anzeige)
	if kollision:
		var koerper := StaticBody3D.new()
		var form := CollisionShape3D.new()
		form.shape = mesh.create_trimesh_shape()
		koerper.add_child(form)
		anzeige.add_child(koerper)
