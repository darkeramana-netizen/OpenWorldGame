extends Node
## Dachkarte (EDEN): Für jeden halben Meter um die Kamera die Höhe der obersten festen Fläche, gefunden mit einem
## Strahl von oben. Die Shader (szenen/eden/eden_dach.gdshaderinc) lassen Schnee und Nässe nur dort zu, wo eine Fläche
## selbst die oberste ist: unter Dächern, Decken und Gewölben bleibt es trocken, auch wenn Böden und Mauern dasselbe
## Material haben wie draußen. Am Fuß hoher Mauern bleibt ein schmaler Streifen frei, wie im Windschatten.
##
## Die Karte liegt ringförmig im Speicher (Weltzelle modulo Größe, die Textur wiederholt sich): Geht die Kamera weiter,
## werden nur die neu hinzukommenden Streifen abgetastet, höchstens strahlen_je_bild Strahlen je Bild, die nächsten
## zuerst. Die Karte arbeitet nur, solange es nass oder verschneit ist.

const N := 160                 # Zellen je Seite
const ZELLE := 0.5             # Meter je Zelle (Karte 80 m)
## Strahlen je Bild (Fotos und Prüfungen setzen mehr)
var strahlen_je_bild := 200
const UNBEKANNT := -100000.0   # noch nicht abgetastet: gilt als frei

var aktiv := false
var _bild: Image
var _textur: ImageTexture
var _gehalten := PackedInt64Array()   # je Platz: welche Weltzelle darin liegt (Schlüssel), -1 leer
var _offen: Array[Vector2i] = []
var _offen_ab := 0
var _ursprung := Vector2i(1 << 30, 1 << 30)   # Weltzelle der linken oberen Ecke des Fensters
var _geaendert := false
var _reihenfolge: Array[Vector2i] = []        # Versätze vom Mittelpunkt, nach Abstand sortiert


func _ready() -> void:
	_bild = Image.create_empty(N, N, false, Image.FORMAT_RF)
	_bild.fill(Color(UNBEKANNT, 0, 0))
	_textur = ImageTexture.create_from_image(_bild)
	_gehalten.resize(N * N)
	_gehalten.fill(-1)
	for x in N:
		for z in N:
			_reihenfolge.append(Vector2i(x - N / 2, z - N / 2))
	_reihenfolge.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.length_squared() < b.length_squared())
	RenderingServer.global_shader_parameter_set("eden_dach", _textur)
	RenderingServer.global_shader_parameter_set("eden_dach_rahmen", Vector4(0, 0, N * ZELLE, 0))


## Weltpunkt in Zellen
static func zelle_bei(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / ZELLE), floori(z / ZELLE))


static func _schluessel(c: Vector2i) -> int:
	return (int(c.x) + (1 << 30)) * (1 << 31) + (int(c.y) + (1 << 30))


func _platz(c: Vector2i) -> Vector2i:
	return Vector2i(posmod(c.x, N), posmod(c.y, N))


## Höhe der obersten Fläche an einem Weltpunkt (UNBEKANNT, wenn noch nicht abgetastet), für Prüfungen
func hoehe_bei(x: float, z: float) -> float:
	var c := zelle_bei(x, z)
	var p := _platz(c)
	if _gehalten[p.y * N + p.x] != _schluessel(c):
		return UNBEKANNT
	return _bild.get_pixel(p.x, p.y).r


## Noch abzutastende Zellen (0: Karte vollständig)
func offen() -> int:
	return _offen.size() - _offen_ab


func _process(_delta: float) -> void:
	if not aktiv:
		if _ursprung.x != 1 << 30:
			_leeren()
		return
	var vp := get_viewport()
	var kamera := vp.get_camera_3d() if vp != null else null
	if kamera == null:
		return
	var mitte := zelle_bei(kamera.global_position.x, kamera.global_position.z)
	var ursprung := mitte - Vector2i(N / 2, N / 2)
	# in kleinen Schritten (1 m) nachführen: dann kommen je Schritt nur zwei schmale Streifen hinzu
	if _ursprung.x == 1 << 30 or absi(ursprung.x - _ursprung.x) >= 2 or absi(ursprung.y - _ursprung.y) >= 2:
		_verschieben(ursprung, mitte)
	_abtasten(kamera.global_position.y)
	if _geaendert:
		_geaendert = false
		_textur.update(_bild)


func _leeren() -> void:
	_ursprung = Vector2i(1 << 30, 1 << 30)
	_offen.clear()
	_offen_ab = 0
	_gehalten.fill(-1)
	_bild.fill(Color(UNBEKANNT, 0, 0))
	_textur.update(_bild)
	RenderingServer.global_shader_parameter_set("eden_dach_rahmen", Vector4(0, 0, N * ZELLE, 0))


## Neues Fenster: die hinzukommenden Zellen vormerken (beim ersten Mal alle, von der Mitte aus)
func _verschieben(ursprung: Vector2i, mitte: Vector2i) -> void:
	var alt := _ursprung
	_ursprung = ursprung
	if alt.x == 1 << 30 or absi(ursprung.x - alt.x) >= N or absi(ursprung.y - alt.y) >= N:
		_offen.clear()
		_offen_ab = 0
		for v in _reihenfolge:
			_vormerken(mitte + v)
	else:
		for x in range(ursprung.x, ursprung.x + N):
			if x < alt.x or x >= alt.x + N:
				for z in range(ursprung.y, ursprung.y + N):
					_vormerken(Vector2i(x, z))
			else:
				# Spalte lag schon im alten Fenster: nur die neuen Reihen
				for z in range(ursprung.y, mini(alt.y, ursprung.y + N)):
					_vormerken(Vector2i(x, z))
				for z in range(maxi(alt.y + N, ursprung.y), ursprung.y + N):
					_vormerken(Vector2i(x, z))
	_geaendert = true
	RenderingServer.global_shader_parameter_set("eden_dach_rahmen",
		Vector4(ursprung.x * ZELLE, ursprung.y * ZELLE, N * ZELLE, 1.0))


func _vormerken(c: Vector2i) -> void:
	var p := _platz(c)
	var k := _schluessel(c)
	if _gehalten[p.y * N + p.x] == k:
		return
	_gehalten[p.y * N + p.x] = k
	_bild.set_pixel(p.x, p.y, Color(UNBEKANNT, 0, 0))
	_offen.append(c)


func _abtasten(kamera_hoehe: float) -> void:
	if _offen_ab >= _offen.size():
		return
	var welt := get_viewport().find_world_3d()
	if welt == null:
		return
	var raum := welt.direct_space_state
	var anfrage := PhysicsRayQueryParameters3D.new()
	anfrage.collision_mask = 1
	var oben := kamera_hoehe + 150.0
	var unten := kamera_hoehe - 250.0
	var n := 0
	while n < strahlen_je_bild and _offen_ab < _offen.size():
		var c := _offen[_offen_ab]
		_offen_ab += 1
		var platz := _platz(c)
		if _gehalten[platz.y * N + platz.x] != _schluessel(c):
			continue   # inzwischen von einer anderen Zelle belegt
		n += 1
		var x := (c.x + 0.5) * ZELLE
		var z := (c.y + 0.5) * ZELLE
		var h := UNBEKANNT
		var von := oben
		# Figuren (bewegliche Körper) zählen nicht als Dach: darunter weitersuchen
		for _versuch in 4:
			anfrage.from = Vector3(x, von, z)
			anfrage.to = Vector3(x, unten, z)
			var treffer := raum.intersect_ray(anfrage)
			if treffer.is_empty():
				break
			var ding: Object = treffer["collider"]
			var p: Vector3 = treffer["position"]
			if ding is CharacterBody3D or ding is RigidBody3D:
				von = p.y - 0.05
				continue
			h = p.y
			break
		_bild.set_pixel(platz.x, platz.y, Color(h, 0, 0))
		_geaendert = true
	if _offen_ab >= _offen.size():
		_offen.clear()
		_offen_ab = 0
	elif _offen_ab > 4096:
		_offen = _offen.slice(_offen_ab)
		_offen_ab = 0
