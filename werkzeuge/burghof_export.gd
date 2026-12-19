extends SceneTree
## Schreibt einen Ausschnitt einer Region (Bauten, CSG, Modelle und Gelände) als glTF, z. B. für den Vergleich in
## Unreal (docs/unreal-testprojekt.md, Schritt B). Alle Zellen werden geladen; Figuren, Bewuchs, Schattenkörper und
## Unterwelt bleiben weg.
## Ausgabe:
##   <ziel>.glb                 alles Gebaute (Burgbau, CSG) in Weltkoordinaten, ein Netz je Material, dazu das Gelände
##   teile/teil_<n>.glb         jedes fertige Modell (Fotoscans, Ausstattung) und MultiMesh-Stück einmal
##   <ziel>_teile.json          je Teil seine Lagen in der Welt (Ursprung und Basis, Godot-Koordinaten)
##   <ziel>_materialien.json    je Platzhaltermaterial Texturen (Pfade im Spielordner), Kachelgröße, Tönung
## Materialien sind benannte Platzhalter ohne Texturen: Die meisten sind weltbezogen dreifach projiziert und lassen
## sich nicht über glTF übertragen; der Import baut sie aus der Materialliste nach.
##   godot --path . --resolution 640x360 --script res://werkzeuge/burghof_export.gd -- <ziel.glb> [x0 z0 x1 z1] [region]
## Nicht mit --headless: Der Platzhalter-Renderer liefert für MultiMesh-Instanzen nur Einheitsmatrizen, dann stehen
## alle Häuser, Fässer und Felsen im Ursprung. Gebautes (ArrayMesh, CSG) wäre auch ohne Renderer richtig.
## Ohne Rechteck: Oberburg von Drachenstein mit Umfeld; für den Blick 17_oberburg samt Bergfried -80 -210 80 60.
## NUR_ZAEHLEN=1: nur zählen und Materialliste schreiben.

var _ziel := ""
var _rechteck := Rect2(-75, -135, 150, 195)
var _region := "drachenstein"
var _namen := {}   # Materialname → Anzahl Flächen


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.is_empty():
		push_error("Ziel fehlt")
		quit(1)
		return
	_ziel = a[0]
	if a.size() >= 5:
		_rechteck = Rect2(float(a[1]), float(a[2]), float(a[3]) - float(a[1]), float(a[4]) - float(a[2]))
	if a.size() >= 6:
		_region = a[5]
	_lauf.call_deferred()


func _lauf() -> void:
	await process_frame
	var speicher: Node = root.get_node("Speicher")
	speicher.ordner = "user://burghof_export_speicher/"
	root.get_node("Spielstand").zuruecksetzen("Export")
	speicher.ausstehender_spieler = {}
	speicher.region = _region
	var instanz: Node = (load(speicher.REGIONEN[_region]) as PackedScene).instantiate()
	# Zellen nicht nach Abstand zum Spieler nachladen, sondern alle sofort
	for n in _alle(instanz):
		if "zell_laden_ab" in n:
			n.set("zell_laden_ab", 0.0)
	root.add_child(instanz)
	current_scene = instanz
	for i in 10:
		await process_frame
	var aus := Node3D.new()
	aus.name = "Region_" + _region
	_durchlaufe(instanz, instanz)
	var anzahl := _anzahl
	var anzahl_lagen := 0
	for id in _teile:
		anzahl_lagen += (_teile[id]["lagen"] as Array).size()
	print("EXPORT: %d Teile mit %d Lagen" % [_teile.size(), anzahl_lagen])
	var gelaende := _gelaende(instanz)
	var fm := FileAccess.open(_ziel.get_basename() + "_materialien.json", FileAccess.WRITE)
	fm.store_string(JSON.stringify(_beschreibung, "\t"))
	fm.close()
	if OS.get_environment("NUR_ZAEHLEN") != "":
		for id in _teile:
			print("EXPORT TEIL: %s %d Lagen" % [_teile[id]["name"], (_teile[id]["lagen"] as Array).size()])
		for k in _puffer:
			print("EXPORT MATERIAL: %s %d Dreiecke" % [k, (_puffer[k] as Puffer).idx.size() / 3])
		gelaende.free()
		quit()
		return
	var f := FileAccess.open(_ziel.get_basename() + "_teile.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(_schreibe_teile(), "\t"))
	f.close()
	print("EXPORT: %d Teile, %d Materialien (%d ms)" % [anzahl, _puffer.size(), Time.get_ticks_msec()])
	for k in _puffer:
		var pf: Puffer = _puffer[k]
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = pf.ecken
		arr[Mesh.ARRAY_NORMAL] = pf.normalen
		arr[Mesh.ARRAY_TEX_UV] = pf.uv
		arr[Mesh.ARRAY_INDEX] = pf.idx
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		am.surface_set_material(0, _platzhalter_je[k])
		var mi := MeshInstance3D.new()
		mi.name = k
		mi.mesh = am
		aus.add_child(mi)
		print("EXPORT MATERIAL: %s %d Flächen, %d Dreiecke" % [k, _namen[k], pf.idx.size() / 3])
	aus.add_child(gelaende)
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	var fehler := doc.append_from_scene(aus, st)
	if fehler == OK:
		fehler = doc.write_to_filesystem(st, _ziel)
	print("EXPORT: %s -> %s" % [error_string(fehler), _ziel])
	instanz.free()
	aus.free()
	quit(0 if fehler == OK else 1)


const MODELLDATEIEN := [".glb", ".gltf", ".fbx", ".blend", ".obj"]
var _anzahl := 0
## Fertige Modelle (Fotoscans, Ausstattung) und MultiMesh-Stücke: jedes Mesh einmal als eigene Datei, dazu seine Lagen
## Mesh-ID → {"nr", "mesh", "lagen": [[Ursprung x, y, z, Basis x.x … z.z] (Godot-Welt)]}
var _teile := {}


func _ist_modell(pfad: String) -> bool:
	var p := pfad.get_slice("::", 0)
	for e in MODELLDATEIEN:
		if p.ends_with(e):
			return true
	return false


func _merke(mesh: Mesh, t: Transform3D) -> void:
	var h := t * mesh.get_aabb()
	if not _rechteck.intersects(Rect2(h.position.x, h.position.z, h.size.x, h.size.z)):
		return
	var name_ := _materialname(mesh.surface_get_material(0)) if mesh.get_surface_count() > 0 else "ohne"
	if BEWUCHS.any(func(b: String) -> bool: return name_.contains(b)):
		return
	var id := mesh.get_instance_id()
	if not _teile.has(id):
		_teile[id] = {"nr": _teile.size(), "mesh": mesh, "name": name_, "lagen": []}
		for f in mesh.get_surface_count():
			_platzhalter(mesh.surface_get_material(f), _schluessel(mesh.surface_get_material(f)))
	var b := t.basis
	(_teile[id]["lagen"] as Array).append([t.origin.x, t.origin.y, t.origin.z, b.x.x, b.x.y, b.x.z, b.y.x, b.y.y,
			b.y.z, b.z.x, b.z.y, b.z.z])


## Fertige Modelle und MultiMeshes als Teile mit Lagen merken, alles Gebaute in die Puffer
func _durchlaufe(n: Node, wurzel: Node, im_modell := false) -> void:
	if n != wurzel and _ausgenommen(n, wurzel):
		return
	if n is Node3D and not (n as Node3D).visible:
		return
	if n != wurzel and _ist_modell(n.scene_file_path):
		im_modell = true
	if n is GeometryInstance3D and (n as GeometryInstance3D).cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
		var ueber: Material = (n as GeometryInstance3D).material_override
		if n is CSGShape3D:
			var c := n as CSGShape3D
			if c.is_root_shape():
				_anzahl += _sammle(c.bake_static_mesh(), c.global_transform, ueber)
		elif n is MeshInstance3D:
			var m := n as MeshInstance3D
			if m.mesh != null and (im_modell or _ist_modell(m.mesh.resource_path)) and ueber == null:
				_merke(m.mesh, m.global_transform)
			else:
				_anzahl += _sammle(m.mesh, m.global_transform, ueber, m)
		elif n is MultiMeshInstance3D:
			var mm := (n as MultiMeshInstance3D).multimesh
			if mm != null and mm.mesh != null and not (mm.mesh is QuadMesh or mm.mesh is PlaneMesh):
				var zahl := mm.visible_instance_count if mm.visible_instance_count >= 0 else mm.instance_count
				for i in zahl:
					var t: Transform3D = (n as Node3D).global_transform * mm.get_instance_transform(i)
					if ueber == null:
						_merke(mm.mesh, t)
					else:
						_anzahl += _sammle(mm.mesh, t, ueber)
	for k in n.get_children():
		_durchlaufe(k, wurzel, im_modell)


## Jedes Teil als eigene glb mit benannten Platzhaltern (Texturen stehen in <ziel>_materialien.json)
func _schreibe_teile() -> Array:
	var ordner := _ziel.get_base_dir().path_join("teile")
	DirAccess.make_dir_recursive_absolute(ordner)
	var liste := []
	for id in _teile:
		var t: Dictionary = _teile[id]
		var mesh: Mesh = t["mesh"]
		var neu := ArrayMesh.new()
		for s in mesh.get_surface_count():
			if mesh is ArrayMesh and (mesh as ArrayMesh).surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
				continue
			var arrays := mesh.surface_get_arrays(s)
			if arrays.is_empty() or arrays[Mesh.ARRAY_VERTEX] == null:
				continue
			# Knochen und Formziele fallen weg (statische Teile)
			arrays[Mesh.ARRAY_BONES] = null
			arrays[Mesh.ARRAY_WEIGHTS] = null
			neu.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			var m := mesh.surface_get_material(s)
			neu.surface_set_material(neu.get_surface_count() - 1, _platzhalter(m, _schluessel(m)))
		if neu.get_surface_count() == 0:
			continue
		var mi := MeshInstance3D.new()
		mi.name = "teil_%d_%s" % [t["nr"], t["name"]]
		mi.mesh = neu
		var doc := GLTFDocument.new()
		var st := GLTFState.new()
		var datei := "teil_%d.glb" % t["nr"]
		var fehler := doc.append_from_scene(mi, st)
		if fehler == OK:
			fehler = doc.write_to_filesystem(st, ordner.path_join(datei))
		mi.free()
		var dreiecke := 0
		for s in neu.get_surface_count():
			dreiecke += neu.surface_get_array_index_len(s) / 3 if neu.surface_get_array_index_len(s) > 0 \
					else neu.surface_get_array_len(s) / 3
		print("EXPORT TEIL: %s %s %d Lagen, %d Dreiecke, %s" % [datei, t["name"], (t["lagen"] as Array).size(),
				dreiecke, error_string(fehler)])
		liste.append({"datei": datei, "name": t["name"], "lagen": t["lagen"]})
	return liste


func _alle(n: Node) -> Array[Node]:
	var r: Array[Node] = [n]
	for k in n.get_children():
		r.append_array(_alle(k))
	return r


## Figuren, Spieler, Oberfläche, Himmel und Meer gehören nicht zum Bauvergleich
func _ausgenommen(n: Node, wurzel: Node) -> bool:
	var p := String(wurzel.get_path_to(n))
	for teil in ["Unterwelt", "Personen", "Spieler", "Meer", "Fernmeer", "Fernberge", "Gelaende", "Hud", "Pause", "Entwickler"]:
		if p.begins_with(teil) or p.contains("/" + teil):
			return true
	return n.get_script() != null and String(n.get_script().resource_path).contains("figuren")


## Bewuchs bleibt weg (Unreal bekommt eigenen); Namen der Godot-Materialien
const BEWUCHS := ["grass", "moss", "nettle", "fern", "shrub", "bluete", "kraut", "shader_baum", "bewuchs", "blatt", "gras"]

## Ecken, Normalen, UV und Indizes eines Materials in Weltkoordinaten (ein Netz je Material)
class Puffer:
	var ecken := PackedVector3Array()
	var normalen := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()

var _puffer := {}   # Material → Puffer

## Nimmt ein Netz in die Puffer auf, wenn seine Hülle das Rechteck berührt.
func _sammle(mesh: Mesh, t: Transform3D, ueber: Material, quelle: MeshInstance3D = null) -> int:
	if mesh == null or mesh.get_surface_count() == 0:
		return 0
	var h := t * mesh.get_aabb()
	if not _rechteck.intersects(Rect2(h.position.x, h.position.z, h.size.x, h.size.z)):
		return 0
	var nb := t.basis.inverse().transposed()
	var genommen := 0
	for s in mesh.get_surface_count():
		if mesh is ArrayMesh and (mesh as ArrayMesh).surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
			continue
		var m: Material = ueber
		if m == null:
			m = quelle.get_active_material(s) if quelle != null else mesh.surface_get_material(s)
		var name_ := _schluessel(m)
		if BEWUCHS.any(func(b: String) -> bool: return name_.contains(b)):
			continue
		var arrays := mesh.surface_get_arrays(s)
		if arrays.is_empty() or arrays[Mesh.ARRAY_VERTEX] == null:
			continue
		var ecken: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normalen: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL] != null else PackedVector3Array()
		var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV] if arrays[Mesh.ARRAY_TEX_UV] != null else PackedVector2Array()
		var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		if idx.is_empty():
			idx.resize(ecken.size())
			for i in ecken.size():
				idx[i] = i
		_platzhalter(m, name_)
		if not _puffer.has(name_):
			_puffer[name_] = Puffer.new()
		var pf: Puffer = _puffer[name_]
		var basis_ := pf.ecken.size()
		var e2 := PackedVector3Array()
		e2.resize(ecken.size())
		var n2 := PackedVector3Array()
		n2.resize(ecken.size())
		var u2 := PackedVector2Array()
		u2.resize(ecken.size())
		for i in ecken.size():
			e2[i] = t * ecken[i]
			n2[i] = (nb * normalen[i]).normalized() if i < normalen.size() else Vector3.UP
			u2[i] = uv[i] if i < uv.size() else Vector2.ZERO
		var i2 := PackedInt32Array()
		i2.resize(idx.size())
		for i in idx.size():
			i2[i] = idx[i] + basis_
		if t.basis.determinant() < 0.0:
			for i in range(0, i2.size() - 2, 3):
				var z := i2[i + 1]
				i2[i + 1] = i2[i + 2]
				i2[i + 2] = z
		pf.ecken.append_array(e2)
		pf.normalen.append_array(n2)
		pf.uv.append_array(u2)
		pf.idx.append_array(i2)
		genommen = 1
	return genommen


var _platzhalter_je := {}
var _beschreibung := {}   # Materialname → Texturen und Werte des Godot-Materials (für den Nachbau in Unreal)


func _pfad(t: Variant) -> String:
	return (t as Texture2D).resource_path.trim_prefix("res://") if t is Texture2D else ""


func _beschreibe(m: Material) -> Dictionary:
	var d := {}
	if m is ShaderMaterial:
		var sm := m as ShaderMaterial
		d["shader"] = sm.shader.resource_path.get_file() if sm.shader != null else ""
		d["farbe"] = _pfad(sm.get_shader_parameter("farbe"))
		d["normal"] = _pfad(sm.get_shader_parameter("normalen"))
		var rau: Variant = sm.get_shader_parameter("rauheit")
		d["rau"] = _pfad(rau if rau != null else sm.get_shader_parameter("rauheit_tex"))
		d["hoehe"] = _pfad(sm.get_shader_parameter("hoehe"))
		var meter: Variant = sm.get_shader_parameter("meter")
		d["meter"] = float(meter) if meter != null else 2.5
		var ton: Variant = sm.get_shader_parameter("ton")
		if ton == null:
			ton = sm.get_shader_parameter("albedo")
		if ton is Color:
			d["ton"] = [(ton as Color).r, (ton as Color).g, (ton as Color).b]
		elif ton is Vector3:
			d["ton"] = [(ton as Vector3).x, (ton as Vector3).y, (ton as Vector3).z]
	elif m is BaseMaterial3D:
		var b := m as BaseMaterial3D
		d["farbe"] = _pfad(b.albedo_texture)
		d["normal"] = _pfad(b.normal_texture) if b.normal_enabled else ""
		d["rau"] = _pfad(b.roughness_texture)
		d["ton"] = [b.albedo_color.r, b.albedo_color.g, b.albedo_color.b]
		d["rauheit"] = b.roughness
		d["metall"] = b.metallic
		d["weltbezogen"] = b.uv1_triplanar
		d["meter"] = 1.0 / b.uv1_scale.x if b.uv1_triplanar and b.uv1_scale.x > 0.0 else 0.0
		d["leuchten"] = b.emission_enabled
		d["uv_skala"] = [b.uv1_scale.x, b.uv1_scale.y]
		d["rau_kanal"] = b.roughness_texture_channel
		d["beidseitig"] = b.cull_mode == BaseMaterial3D.CULL_DISABLED
		d["durchsicht"] = b.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED
		if m is ORMMaterial3D:
			d["orm"] = _pfad((m as ORMMaterial3D).orm_texture)
	return d

func _platzhalter(m: Material, name_: String) -> Material:
	_namen[name_] = int(_namen.get(name_, 0)) + 1
	if not _platzhalter_je.has(name_):
		var p := StandardMaterial3D.new()
		p.resource_name = name_
		if m is StandardMaterial3D:
			p.albedo_color = (m as StandardMaterial3D).albedo_color
			p.roughness = (m as StandardMaterial3D).roughness
		_platzhalter_je[name_] = p
		_beschreibung[name_] = _beschreibe(m)
	return _platzhalter_je[name_]


## Name des Platzhalters: Materialname, bei getönten Kopien mit der Tönung (gleiches Modell, andere Farbe)
func _schluessel(m: Material) -> String:
	var n := _materialname(m)
	if m is BaseMaterial3D and not (m as BaseMaterial3D).albedo_color.is_equal_approx(Color.WHITE):
		n += "_" + (m as BaseMaterial3D).albedo_color.to_html(false)
	return n


func _materialname(m: Material) -> String:
	if m == null:
		return "ohne"
	if m.resource_name != "":
		return m.resource_name.validate_filename()
	if m.resource_path != "":
		return m.resource_path.get_file().get_basename()
	if m is StandardMaterial3D and (m as StandardMaterial3D).albedo_texture != null:
		return "tex_" + (m as StandardMaterial3D).albedo_texture.resource_path.get_file().get_basename()
	if m is ShaderMaterial and (m as ShaderMaterial).shader != null:
		return "shader_" + (m as ShaderMaterial).shader.resource_path.get_file().get_basename()
	return "unbenannt"


## Gelände im Rechteck als Raster (1 m) aus hoehe_bei(), je Untergrund (ATLAS-Lage) ein Netz "gelaende_<lage>".
## Die gepackten Lagentexturen (Terrain3D: Farbe+Höhe, Normale+Rauheit) werden als PNG nach <ziel>/texturen/ entpackt.
func _gelaende(wurzel: Node) -> Node3D:
	var g: Node = wurzel.get_node("Gelaende")
	var nx := int(_rechteck.size.x)
	var nz := int(_rechteck.size.y)
	var ecken := PackedVector3Array()
	var uv := PackedVector2Array()
	var lage := PackedStringArray()
	for iz in nz + 1:
		for ix in nx + 1:
			var x := _rechteck.position.x + ix
			var z := _rechteck.position.y + iz
			ecken.append(Vector3(x, g.hoehe_bei(x, z), z))
			uv.append(Vector2(x, z) / 4.0)
			var u: Dictionary = g.untergrund_bei(x, z)
			lage.append(u["auflage"] if float(u["mischung"]) > 0.5 else u["lage"])
	var je_lage := {}   # Lage → Puffer (nur die Indizes)
	for iz in nz:
		for ix in nx:
			var i := iz * (nx + 1) + ix
			for d in [[i, i + 1, i + nx + 1], [i + 1, i + nx + 2, i + nx + 1]]:
				var l: String = lage[d[0]]
				if lage[d[1]] == lage[d[2]]:
					l = lage[d[1]]
				if not je_lage.has(l):
					je_lage[l] = Puffer.new()
				(je_lage[l] as Puffer).idx.append_array(PackedInt32Array(d))
	# Normalen über das ganze Raster (sonst Kanten an den Lagengrenzen)
	var normalen := PackedVector3Array()
	normalen.resize(ecken.size())
	for iz in nz + 1:
		for ix in nx + 1:
			var x0 := ecken[iz * (nx + 1) + maxi(ix - 1, 0)]
			var x1 := ecken[iz * (nx + 1) + mini(ix + 1, nx)]
			var z0 := ecken[maxi(iz - 1, 0) * (nx + 1) + ix]
			var z1 := ecken[mini(iz + 1, nz) * (nx + 1) + ix]
			normalen[iz * (nx + 1) + ix] = (z1 - z0).cross(x1 - x0).normalized()
	var meter := {}
	var lagen: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://daten/gelaende_lagen.json"))
	if lagen is Dictionary:
		for e: Dictionary in lagen["lagen"]:
			meter[e["name"]] = float(e.get("meter", 2.0))
	var knoten := Node3D.new()
	knoten.name = "Gelaende"
	for l: String in je_lage:
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = ecken
		arr[Mesh.ARRAY_NORMAL] = normalen
		arr[Mesh.ARRAY_TEX_UV] = uv
		arr[Mesh.ARRAY_INDEX] = (je_lage[l] as Puffer).idx
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		var name_ := "gelaende_" + l
		var p := StandardMaterial3D.new()
		p.resource_name = name_
		am.surface_set_material(0, p)
		var d := _lagentexturen(l)
		d["meter"] = meter.get(l, 2.0)
		d["weltbezogen"] = true
		d["ton"] = [1.0, 1.0, 1.0]
		_beschreibung[name_] = d
		var mi := MeshInstance3D.new()
		mi.name = name_
		mi.mesh = am
		knoten.add_child(mi)
		print("EXPORT GELAENDE: %s %d Dreiecke" % [l, (je_lage[l] as Puffer).idx.size() / 3])
	return knoten


## Entpackt <lage>_ah und <lage>_nr (texturen/gelaende/) in Farbe, Normale und Rauheit; Pfade relativ zur Ausgabe
func _lagentexturen(l: String) -> Dictionary:
	var ordner := _ziel.get_base_dir().path_join("texturen")
	DirAccess.make_dir_recursive_absolute(ordner)
	var d := {"ausgabe": true, "farbe": "", "normal": "", "rau": ""}
	var ah := Image.load_from_file(ProjectSettings.globalize_path("res://texturen/gelaende/%s_ah.webp" % l))
	var nr := Image.load_from_file(ProjectSettings.globalize_path("res://texturen/gelaende/%s_nr.webp" % l))
	if ah != null and not ah.is_empty():
		ah.convert(Image.FORMAT_RGB8)
		ah.save_png(ordner.path_join("%s_farbe.png" % l))
		d["farbe"] = "texturen/%s_farbe.png" % l
	if nr != null and not nr.is_empty():
		nr.convert(Image.FORMAT_RGBA8)
		var rau := Image.create(nr.get_width(), nr.get_height(), false, Image.FORMAT_L8)
		for y in nr.get_height():
			for x in nr.get_width():
				rau.set_pixel(x, y, Color(nr.get_pixel(x, y).a, 0, 0))
		var n := nr.duplicate() as Image
		n.convert(Image.FORMAT_RGB8)
		n.save_png(ordner.path_join("%s_normal.png" % l))
		rau.save_png(ordner.path_join("%s_rau.png" % l))
		d["normal"] = "texturen/%s_normal.png" % l
		d["rau"] = "texturen/%s_rau.png" % l
	return d
