extends SceneTree
## ATLAS im Spiel (Engine-Klasse AtlasGelaende, szenen/welt/gelaende.gd): Die Kacheln aus C++ sind in voller Auflösung
## genau die Kacheln des Skripts (Punkte, Normalen, Dreiecke, Löcher), haben Detailstufen ohne Spalt mit gemessenem
## Fehler und entstehen viel schneller. Höhenabfragen wie im Skript.
## Aufruf: godot --headless --path . --script res://tests/test_atlas.gd

const Gelaende := preload("res://szenen/welt/gelaende.gd")

var _ok := 0
var _fehler := 0


func pruefe(bedingung: bool, text: String) -> void:
	if bedingung:
		_ok += 1
		print("OK ", text)
	else:
		_fehler += 1
		print("FEHLER ", text)


func _initialize() -> void:
	_lauf.call_deferred()


func _lauf() -> void:
	pruefe(ClassDB.class_exists("AtlasGelaende"), "Engine-Modul ATLAS geladen (AtlasGelaende)")
	if not ClassDB.class_exists("AtlasGelaende"):
		_ende()
		return
	# Gelände von Drachenstein mit einem Loch (wie ein Tunnel) laden, ohne es zu bauen
	var g: Node3D = Gelaende.new()
	g.daten = "res://daten/gelaende/"
	g.loecher = PackedVector4Array([Vector4(100, 100, 112, 106)])
	g._lade()
	g._markiere_loecher()
	var a: RefCounted = ClassDB.instantiate("AtlasGelaende")
	pruefe(a.setze(g._hoehen, g._loch, g.breite, g.tiefe, g.abstand, g.ursprung), "Höhenfeld übernommen (%d × %d)" % [g.breite, g.tiefe])

	# Volle Auflösung gleich dem Skript: einige Kacheln, darunter die mit dem Loch und Randkacheln
	var loch_kx := int((100.0 - g.ursprung.x) / g.abstand) / 64 * 64
	var loch_kz := int((100.0 - g.ursprung.y) / g.abstand) / 64 * 64
	var gleich := true
	var mit_loch_ohne_stufen := false
	for k: Vector2i in [Vector2i(0, 0), Vector2i(320, 192), Vector2i(loch_kx, loch_kz), Vector2i(832, 576), Vector2i(448, 64)]:
		var nx := mini(64, g.breite - 1 - k.x)
		var nz := mini(64, g.tiefe - 1 - k.y)
		var alt: ArrayMesh = g._kachel_mesh(k.x, k.y, nx, nz)
		var d: Dictionary = a.kachel_daten(k.x, k.y, nx, nz, true)
		var arr := alt.surface_get_arrays(0)
		var p_alt: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var n_alt: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		var i_alt: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		var p_neu: PackedVector3Array = d["punkte"]
		var n_neu: PackedVector3Array = d["normalen"]
		var hier := p_alt.size() == p_neu.size() and i_alt == (d["indizes"] as PackedInt32Array)
		if hier:
			for i in p_alt.size():
				if not p_alt[i].is_equal_approx(p_neu[i]) or n_alt[i].distance_to(n_neu[i]) > 1e-3:
					hier = false
					break
		if not hier:
			var erste := ""
			for i in p_alt.size():
				if not p_alt[i].is_equal_approx(p_neu[i]) or n_alt[i].distance_to(n_neu[i]) > 1e-3:
					erste = "Punkt %d: %s/%s, Normale %s/%s" % [i, p_alt[i], p_neu[i], n_alt[i], n_neu[i]]
					break
			print("       ", erste, " Indizes gleich: ", i_alt == (d["indizes"] as PackedInt32Array))
			print("       Kachel %s weicht ab (%d/%d Punkte, %d/%d Indizes)" % [k, p_alt.size(), p_neu.size(), i_alt.size(), (d["indizes"] as PackedInt32Array).size()])
		gleich = gleich and hier
		if k == Vector2i(loch_kx, loch_kz):
			mit_loch_ohne_stufen = (d["stufen"] as Array).is_empty() and i_alt.size() < nx * nz * 6
	# (Normalen: Godot speichert sie im Mesh mit 16 Bit, daher 1e-3)
	pruefe(gleich, "Volle Auflösung genau wie das Skript (Punkte, Normalen, Dreiecke) in 5 Kacheln, auch mit Loch und am Rand")
	pruefe(mit_loch_ohne_stufen, "Kachel mit Loch: Dreiecke fehlen dort, keine Detailstufen")

	# Detailstufen über das ganze Gelände: dicht, Fehler gemessen, weniger Dreiecke
	var dicht := true
	var dreiecke_voll := 0
	var dreiecke_grob := 0
	var fehler_max := [0.0, 0.0, 0.0]
	for kz in range(0, g.tiefe - 1, 64):
		for kx in range(0, g.breite - 1, 64):
			var d: Dictionary = a.kachel_daten(kx, kz, mini(64, g.breite - 1 - kx), mini(64, g.tiefe - 1 - kz), true)
			dreiecke_voll += (d["indizes"] as PackedInt32Array).size() / 3
			var stufen: Array = d["stufen"]
			dreiecke_grob += ((stufen[-1]["indizes"] as PackedInt32Array).size() if not stufen.is_empty() else (d["indizes"] as PackedInt32Array).size()) / 3
			for i in stufen.size():
				dicht = dicht and int(stufen[i]["offene_kanten"]) == 0
				fehler_max[i] = maxf(fehler_max[i], float(stufen[i]["fehler"]))
	print("       Dreiecke voll %d, gröbste Stufe %d; größter Fehler je Stufe %.2f / %.2f / %.2f m" % [dreiecke_voll, dreiecke_grob, fehler_max[0], fehler_max[1], fehler_max[2]])
	pruefe(dicht, "Alle Detailstufen aller Kacheln dicht (Rand voll, kein Spalt)")
	pruefe(dreiecke_grob * 5 < dreiecke_voll, "Gröbste Stufe: weniger als ein Fünftel der Dreiecke (%d von %d)" % [dreiecke_grob, dreiecke_voll])

	# Das Mesh trägt die Stufen (Godot wählt sie nach dem Fehler auf dem Bild)
	var m: ArrayMesh = a.kachel_mesh(320, 192, 64, 64, true)
	var flaeche: Dictionary = RenderingServer.mesh_get_surface(m.get_rid(), 0)
	pruefe((flaeche.get("lods", []) as Array).size() == 3, "Mesh mit drei Detailstufen (%d)" % (flaeche.get("lods", []) as Array).size())

	# Höhenabfragen wie im Skript
	var gleich_h := true
	for i in 500:
		var x := randf_range(-900, 1300)
		var z := randf_range(-700, 750)
		gleich_h = gleich_h and absf(float(a.hoehe_bei(x, z)) - g.hoehe_bei(x, z)) < 1e-3 and absf(float(a.hoehe_dreieck(x, z)) - g.hoehe_dreieck(x, z)) < 1e-3
	pruefe(gleich_h, "Höhe (bilinear und auf den Dreiecken) wie im Skript an 500 Stellen")

	# Bauzeit aller Kacheln: Skript gegen ATLAS
	var t := Time.get_ticks_usec()
	for kz in range(0, 192, 64):
		for kx in range(0, 192, 64):
			g._kachel_mesh(kx, kz, 64, 64)
	var ms_alt := (Time.get_ticks_usec() - t) / 1000.0
	t = Time.get_ticks_usec()
	for kz in range(0, 192, 64):
		for kx in range(0, 192, 64):
			a.kachel_mesh(kx, kz, 64, 64, true)
	var ms_neu := (Time.get_ticks_usec() - t) / 1000.0
	pruefe(ms_neu * 5.0 < ms_alt, "Neun Kacheln: Skript %.0f ms, ATLAS mit Detailstufen %.0f ms" % [ms_alt, ms_neu])
	g.free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
