extends SceneTree
## FORGE im Spiel (Engine-Klasse ForgeFlaeche, szenen/welt/burgbau.gd): Alle Burgbauten von Drachenstein einmal mit
## FORGE und einmal mit SurfaceTool und den Bausteinen in GDScript bauen (ohne Baucache) und vergleichen: gleiche
## Meshes (Oberflächen, Materialien, Punkte, Normalen, UV, Tangenten), gleiche Kollision. Dazu die Bauzeit.
## Aufruf: godot --headless --path . --script res://tests/test_forge.gd

const Baucache := preload("res://szenen/welt/baucache.gd")
const Burgbau := preload("res://szenen/welt/burgbau.gd")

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


## Baut die Region und gibt je Burgbau (Pfad) seine Meshes und Kollisionsformen zurück (in Baumreihenfolge; Namen wie
## @Node3D@188 vergibt Godot bei jedem Bau neu), dazu die Zeit bis alles bereit ist
func _baue(mit_forge: bool) -> Dictionary:
	Burgbau.forge_an = mit_forge
	var speicher := root.get_node("Speicher")
	var szene: Node = (load(speicher.REGIONEN["drachenstein"]) as PackedScene).instantiate()
	var t0 := Time.get_ticks_usec()
	root.add_child(szene)
	var zeit := [Time.get_ticks_usec() - t0]
	var aus := {}
	for n in szene.find_children("*", "Node3D", true, false):
		if not n is Burgbau:
			continue
		var teile := []
		for k in n.find_children("*", "", true, false):
			if k is MeshInstance3D and (k as MeshInstance3D).mesh is ArrayMesh:
				teile.append([_ohne_nummern(String(n.get_path_to(k))), (k as MeshInstance3D).mesh])
			elif k is CollisionShape3D and (k as CollisionShape3D).shape is ConcavePolygonShape3D:
				teile.append([_ohne_nummern(String(n.get_path_to(k))), ((k as CollisionShape3D).shape as ConcavePolygonShape3D).get_faces()])
		aus[String(szene.get_path_to(n))] = teile
	szene.free()
	return {"teile": aus, "ms": zeit[0] / 1000.0}


func _ohne_nummern(pfad: String) -> String:
	var r := RegEx.create_from_string("@([A-Za-z0-9]+)@[0-9]+")
	return r.sub(pfad, "@$1@", true)


func _gleich_v3(a: PackedVector3Array, b: PackedVector3Array, eps: float) -> bool:
	if a.size() != b.size():
		return false
	for i in a.size():
		if not (a[i] - b[i]).abs().x <= eps or not (a[i] - b[i]).abs().y <= eps or not (a[i] - b[i]).abs().z <= eps:
			return false
	return true


func _lauf() -> void:
	pruefe(ClassDB.class_exists("ForgeFlaeche"), "Engine-Modul FORGE geladen (ForgeFlaeche)")
	if not ClassDB.class_exists("ForgeFlaeche"):
		_ende()
		return
	_pruefe_rampe()
	root.get_node("Ladevorhang").aus = true
	root.get_node("Zellwelt").aus = true      # Zellen bleiben im Baum (sonst lägen sie als Vorrat in Platzhaltern)
	Baucache.aus = true
	root.get_node("Speicher").ordner = "user://test_forge_speicher/"
	var alt: Dictionary = await _baue(false)
	var neu: Dictionary = await _baue(true)
	Burgbau.forge_an = ClassDB.class_exists("ForgeFlaeche")
	print("       Region bereit: GDScript %.0f ms, FORGE %.0f ms" % [alt["ms"], neu["ms"]])
	var bauten := 0
	var meshes := 0
	var flaechen := 0
	var punkte := 0
	var abweichend: Array[String] = []
	for pfad: String in alt["teile"]:
		bauten += 1
		var ta: Array = alt["teile"][pfad]
		var tn: Array = neu["teile"].get(pfad, [])
		if ta.size() != tn.size():
			abweichend.append("%s: %d/%d Teile" % [pfad, ta.size(), tn.size()])
			continue
		for i in ta.size():
			var a: Variant = ta[i][1]
			var b: Variant = tn[i][1]
			if ta[i][0] != tn[i][0]:
				abweichend.append("%s: Teil %s/%s" % [pfad, ta[i][0], tn[i][0]])
				break
			if a is PackedVector3Array:
				# Kollision: Rundung in 32 Bit bei Koordinaten von einigen hundert Metern (gemessen 0,1 mm)
				if not _gleich_v3(a, b, 5e-4):
					var groesste := 0.0
					if (a as PackedVector3Array).size() == (b as PackedVector3Array).size():
						for j in (a as PackedVector3Array).size():
							groesste = maxf(groesste, ((a as PackedVector3Array)[j] - (b as PackedVector3Array)[j]).length())
					abweichend.append("%s/%s: Kollision (%d/%d Punkte, größte Abweichung %.6f m)" % [pfad, ta[i][0], (a as PackedVector3Array).size(), (b as PackedVector3Array).size(), groesste])
				continue
			meshes += 1
			var ma: ArrayMesh = a
			var mb: ArrayMesh = b
			if ma.get_surface_count() != mb.get_surface_count():
				abweichend.append("%s/%s: %d/%d Oberflächen" % [pfad, ta[i][0], ma.get_surface_count(), mb.get_surface_count()])
				continue
			for s in ma.get_surface_count():
				flaechen += 1
				var aa := ma.surface_get_arrays(s)
				var ab := mb.surface_get_arrays(s)
				var grund := ""
				if ma.surface_get_material(s) != mb.surface_get_material(s):
					grund = "Material"
				elif not _gleich_v3(aa[Mesh.ARRAY_VERTEX], ab[Mesh.ARRAY_VERTEX], 1e-4):
					grund = "Punkte"
				elif (aa[Mesh.ARRAY_NORMAL] == null) != (ab[Mesh.ARRAY_NORMAL] == null) or (aa[Mesh.ARRAY_NORMAL] != null and not _gleich_v3(aa[Mesh.ARRAY_NORMAL], ab[Mesh.ARRAY_NORMAL], 2e-3)):
					grund = "Normalen"
				elif (aa[Mesh.ARRAY_TEX_UV] == null) != (ab[Mesh.ARRAY_TEX_UV] == null) or (aa[Mesh.ARRAY_TEX_UV] != null and aa[Mesh.ARRAY_TEX_UV] != ab[Mesh.ARRAY_TEX_UV] and not _uv_nah(aa[Mesh.ARRAY_TEX_UV], ab[Mesh.ARRAY_TEX_UV])):
					grund = "UV"
				elif (aa[Mesh.ARRAY_TANGENT] == null) != (ab[Mesh.ARRAY_TANGENT] == null):
					grund = "Tangenten"
				elif (aa[Mesh.ARRAY_INDEX] == null) != (ab[Mesh.ARRAY_INDEX] == null) or (aa[Mesh.ARRAY_INDEX] != null and aa[Mesh.ARRAY_INDEX] != ab[Mesh.ARRAY_INDEX]):
					grund = "Indizes"
				if grund != "":
					abweichend.append("%s/%s Oberfläche %d (%s): %s" % [pfad, ta[i][0], s, ma.surface_get_material(s).resource_name if ma.surface_get_material(s) else "-", grund])
				punkte += (aa[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	print("       %d Bauten, %d Meshes, %d Oberflächen, %d Punkte verglichen" % [bauten, meshes, flaechen, punkte])
	for z in abweichend.slice(0, 12):
		print("       ", z)
	pruefe(bauten > 50 and punkte > 1000000 and abweichend.is_empty(),
		"Alle Burgbauten mit FORGE genau wie mit SurfaceTool (%d Abweichungen)" % abweichend.size())
	pruefe(float(neu["ms"]) < float(alt["ms"]) - 2000.0, "Neubau der Region ohne Baucache: %.1f s statt %.1f s" % [float(neu["ms"]) / 1000.0, float(alt["ms"]) / 1000.0])
	_ende()


## Schräge Lauffläche über Treppenstufen (szenen/welt/verformung.gd, fein): Nach der Verformung darf keine
## Stufenkante durch die Lauffläche stehen. Ungeteilt blieb die 7 m lange Fläche eben und die Kanten standen bis 11 cm
## hindurch (Stolperkante, die Häuser waren nicht mehr begehbar).
func _pruefe_rampe() -> void:
	var V = load("res://szenen/welt/verformung.gd")
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var a := Vector3(0, 0.02, 0); var b := Vector3(1.2, 0.02, 0); var c := Vector3(1.2, 4.02, -7.0); var d := Vector3(0, 4.02, -7.0)
	for q in [a, b, c, a, c, d]:
		st.set_normal(Vector3.UP)
		st.add_vertex(q)
	var rampe := ArrayMesh.new()
	st.commit(rampe)
	var geteilt: ArrayMesh = V.verforme(rampe, Transform3D(Basis(), Vector3(3.7, 0, -11.3)), 0, 1.0, true, PackedInt32Array([0]))
	var ungeteilt: ArrayMesh = V.verforme(rampe, Transform3D(Basis(), Vector3(3.7, 0, -11.3)), 0, 1.0, true)
	var kante_max := 0.0
	var f: PackedVector3Array = geteilt.get_faces()
	for i in range(0, f.size(), 3):
		for j in 3:
			kante_max = maxf(kante_max, f[i + j].distance_to(f[i + (j + 1) % 3]))
	# Stufenkanten auf der Lauffläche (2 cm darunter), mit dem Feld verschoben wie die Stufen im Bau
	var schlimmste_geteilt := INF
	var schlimmste_ungeteilt := INF
	for k in 21:
		for x in [0.2, 0.6, 1.0]:
			var p := Vector3(x, 4.0 * k / 21.0, -7.0 * k / 21.0)
			var pw := p + Vector3(3.7, 0, -11.3)
			var q: Vector3 = p + V.versatz(pw)
			schlimmste_geteilt = minf(schlimmste_geteilt, _hoehe_ueber(geteilt.get_faces(), q))
			schlimmste_ungeteilt = minf(schlimmste_ungeteilt, _hoehe_ueber(ungeteilt.get_faces(), q))
	print("       Rampe: Kanten bis %.2f m, Lauffläche über den Stufenkanten mindestens %.3f m (ungeteilt %.3f m)" % [kante_max, schlimmste_geteilt, schlimmste_ungeteilt])
	pruefe(kante_max <= V.FEIN_KANTE + 1e-4 and schlimmste_geteilt > 0.015,
		"Verformte Lauffläche über Treppenstufen: keine Stufenkante steht hindurch")


func _hoehe_ueber(faces: PackedVector3Array, q: Vector3) -> float:
	for i in range(0, faces.size(), 3):
		var t = Geometry3D.ray_intersects_triangle(q + Vector3.UP * 10.0, Vector3.DOWN, faces[i], faces[i + 1], faces[i + 2])
		if t != null:
			return (t as Vector3).y - q.y
	return INF


func _uv_nah(a: PackedVector2Array, b: PackedVector2Array) -> bool:
	if a.size() != b.size():
		return false
	for i in a.size():
		if a[i].distance_to(b[i]) > 1e-3:
			return false
	return true


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
