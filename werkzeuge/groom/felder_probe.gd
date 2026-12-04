extends SceneTree
## Sichtprüfung der Groom-Felder (K2) auf dem Kopf des neutralen Mannes; liest die Ausgabe von felder_bild.py.
## Aufruf: godot --path . --script res://werkzeuge/groom/felder_probe.gd -- <Ordner mit den Feldern> <Zielordner>
## (mit Grafik, z. B. xvfb-run und Vulkan). FELD = dichte | regionen | laenge (Karte auf der Haut), NADELN = 1 zeigt die Wuchsnadeln.
## LUECKEN = 1 färbt die Haut grün (Lücken zählen). STRAEHNEN = 1 zeigt die Strähnen (straehnen_bild.py, K3), ALT = short02 o. ä. die alte Frisur zum Vergleich.
## Bilder: vorn, rechts, hinten, oben, ansatz (Stirn nah), wirbel (nah von hinten oben), schlaefe (rechts nah).
var _n := 0
var _ziel := ""
var _k: Camera3D
var _ansichten := []
var _i := 0


func _initialize() -> void:
	var quelle: String = OS.get_cmdline_user_args()[0]
	_ziel = OS.get_cmdline_user_args()[1]
	var welt := Node3D.new()
	root.add_child(welt)
	var umg := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.55, 0.6, 0.66)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.7, 0.72, 0.76)
	e.ambient_light_energy = 0.9
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	umg.environment = e
	welt.add_child(umg)
	var sonne := DirectionalLight3D.new()
	sonne.rotation_degrees = Vector3(-40, 20, 0)
	sonne.light_energy = 0.8
	welt.add_child(sonne)
	PersonaBau.bereit()
	var teile := ["augen/augen", "brauen/eyebrow001", "wimpern/eyelashes01"]
	if OS.get_environment("NADELN") != "":
		var b := FileAccess.get_file_as_bytes(quelle.path_join("nadeln.bin.gz")).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
		if not PersonaBau._koerper.lade_anhaenge(b):
			push_error("Nadeln: " + String(PersonaBau._koerper.fehler()))
		teile.append("groomprobe/nadeln")
	if OS.get_environment("STRAEHNEN") != "":
		var b := FileAccess.get_file_as_bytes(quelle.path_join("straehnen.bin.gz")).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
		if not PersonaBau._koerper.lade_anhaenge(b):
			push_error("Strähnen: " + String(PersonaBau._koerper.fehler()))
		teile.append("groomprobe/straehnen")
	var alt := OS.get_environment("ALT")
	if alt != "":
		teile += [PersonaBau.haarform("haare/" + alt), PersonaBau.haarkarten("haare/" + alt), PersonaBau.kopfhaut("haare/" + alt)]
	var m: Node3D = PersonaBau.baue({"geschlecht": 1.0, "alter": 25}, {}, null, teile, "brownlight", Color(0.16, 0.1, 0.06))
	welt.add_child(m)
	var feld := OS.get_environment("FELD")
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		if String(mi.name) == "Koerper" and OS.get_environment("LUECKEN") != "":
			# Lückenprobe: Haut grün und unbeleuchtet, der Anteil grüner Pixel im Haarbereich sind Lücken
			var gm := StandardMaterial3D.new()
			gm.albedo_color = Color(0, 1, 0)
			gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			mi.material_override = gm
		elif String(mi.name) == "Koerper" and feld != "":
			var mat := (mi.get_active_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
			var bild := Image.load_from_file(quelle.path_join(feld + ".png"))
			bild.generate_mipmaps()
			mat.detail_enabled = true
			mat.detail_albedo = ImageTexture.create_from_image(bild)
			mat.detail_blend_mode = BaseMaterial3D.BLEND_MODE_MIX
			mi.material_override = mat
		elif String(mi.name).begins_with("Groomprobe_straehnen"):
			var sm := StandardMaterial3D.new()
			sm.vertex_color_use_as_albedo = true
			sm.roughness = 0.5
			# die flachen Bänder spiegeln den Himmel streifend (Fresnel) und wirken dann grau wie Kopfhaut;
			# für die Formprüfung ohne Glanz (das Haarlicht kommt mit den Karten, K6)
			sm.metallic_specular = 0.0
			sm.cull_mode = BaseMaterial3D.CULL_DISABLED
			mi.material_override = sm
		elif String(mi.name).begins_with("Groomprobe"):
			var nm := StandardMaterial3D.new()
			nm.vertex_color_use_as_albedo = true
			nm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			nm.cull_mode = BaseMaterial3D.CULL_DISABLED
			mi.material_override = nm
		elif String(mi.name).begins_with("Haarkarten"):
			# lavapipe dekodiert BC7 je Zugriff auf der CPU: Atlas roh laden (wie in der Kopfprobe)
			var hm := (mi.get_active_material(0) as ShaderMaterial).duplicate() as ShaderMaterial
			var m2: ShaderMaterial = hm
			while m2 != null:
				m2.set_shader_parameter("farbe_tex", _roh("haar_farbe"))
				m2.set_shader_parameter("daten_tex", _roh("haar_daten"))
				if m2.next_pass != null:
					m2.next_pass = m2.next_pass.duplicate()
				m2 = m2.next_pass as ShaderMaterial
			mi.material_override = hm
	# Kopfmitte aus dem Kopfknochen
	var sk: Skeleton3D = m.find_children("*", "Skeleton3D", true, false)[0]
	var kopf := sk.get_bone_global_pose(sk.find_bone("Head")).origin * m.scale
	var z := kopf + Vector3(0, 0.035, 0.01)
	_ansichten = [
		["vorn", z + Vector3(0, 0.03, 0.62), z],
		["rechts", z + Vector3(-0.62, 0.03, 0.0), z],
		["hinten", z + Vector3(0, 0.05, -0.62), z],
		["oben", z + Vector3(0, 0.62, -0.08), z],
		["ansatz", z + Vector3(-0.12, 0.08, 0.30), z + Vector3(-0.02, 0.05, 0.09)],
		["wirbel", z + Vector3(-0.03, 0.30, -0.18), z + Vector3(-0.01, 0.10, -0.06)],
		["schlaefe", z + Vector3(-0.36, 0.0, 0.04), z + Vector3(-0.07, -0.005, 0.025)],
	]
	root.msaa_3d = Viewport.MSAA_4X
	_k = Camera3D.new()
	_k.fov = 30
	welt.add_child(_k)
	_k.current = true
	_setze()


var _roh_tex := {}
func _roh(name: String) -> Texture2D:
	if not _roh_tex.has(name):
		var b := Image.load_from_file(ProjectSettings.globalize_path("res://modelle/figuren/persona/haar/%s.png" % name))
		b.generate_mipmaps()
		_roh_tex[name] = ImageTexture.create_from_image(b)
	return _roh_tex[name]


func _setze() -> void:
	var a: Array = _ansichten[_i]
	_k.fov = 22 if a[0] in ["ansatz", "wirbel", "schlaefe"] else 30
	_k.look_at_from_position(a[1], a[2], Vector3(0, 0, -1) if a[0] == "oben" else Vector3.UP)


func _process(_d: float) -> bool:
	_n += 1
	if _n == 12:
		root.get_texture().get_image().save_png(_ziel.path_join(String(_ansichten[_i][0]) + ".png"))
		_i += 1
		_n = 0
		if _i >= _ansichten.size():
			print("Bilder gespeichert")
			return true
		_setze()
	return false
