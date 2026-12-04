extends SceneTree
## Probe (nicht im Repo): Köpfe aus dem Baukasten mit Augen, Brauen, Wimpern, Haaren; verschiedene Regler.
var _n := 0
var _ordner := ""
func _initialize() -> void:
	_ordner = OS.get_cmdline_user_args()[0]
	var welt := Node3D.new()
	root.add_child(welt)
	var umg := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.55, 0.6, 0.66)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.6, 0.62, 0.66)
	e.ambient_light_energy = 0.5
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	umg.environment = e
	welt.add_child(umg)
	var sonne := DirectionalLight3D.new()
	sonne.rotation_degrees = Vector3(-30, 25, 0)
	sonne.shadow_enabled = true
	sonne.directional_shadow_max_distance = 6.0
	welt.add_child(sonne)
	# Lichtstimmungen (2.6): sonne (Vorgabe), gegen (Sonne tief hinter den Köpfen), bedeckt, fackel (Nacht)
	match OS.get_environment("LICHT"):
		"gegen":
			sonne.rotation_degrees = Vector3(-12, 170, 0)
			sonne.light_energy = 1.6
		"bedeckt":
			sonne.visible = false
			e.background_color = Color(0.62, 0.64, 0.67)
			e.ambient_light_color = Color(0.72, 0.74, 0.78)
			e.ambient_light_energy = 1.1
		"fackel":
			sonne.visible = false
			e.background_color = Color(0.02, 0.025, 0.04)
			e.ambient_light_color = Color(0.1, 0.12, 0.2)
			e.ambient_light_energy = 0.25
			var fackel := OmniLight3D.new()
			fackel.light_color = Color(1.0, 0.62, 0.3)
			fackel.light_energy = 2.5
			fackel.omni_range = 4.0
			fackel.shadow_enabled = true
			fackel.position = Vector3(0.6, 1.75, 0.6)
			welt.add_child(fackel)
	var leute := [
		[{"geschlecht": 1.0, "alter": 32}, {}, ["augen/augen", "brauen/eyebrow001", "wimpern/eyelashes01",
			OS.get_environment("FRISUR") if OS.get_environment("FRISUR") != "" else "haare/short02", "bartkarten/voll", "bartschatten/haut"]],
		[{"geschlecht": 0.0, "alter": 26}, {}, ["augen/augen", "brauen/eyebrow010", "wimpern/eyelashes02", "haare/long01"]],
		[{"geschlecht": 1.0, "alter": 68, "gewicht": 0.7}, PersonaBau.ziele_aus_reglern({"nose-scale-horiz-decr|incr": 0.6, "chin-prominent-decr|incr": 0.5}),
			["augen/augen", "brauen/eyebrow003", "wimpern/eyelashes01", "haare/short04", "bartkarten/kurz", "bartschatten/haut"]],
	]
	# BART="groombart/bart_stoppeln,groombart/bart_kurz": Groom-Bärte (Maske in der Haut, B2) statt der Bartkarten für
	# den ersten und dritten Kopf ("-" lässt den Kopf ohne Bart)
	var baerte := OS.get_environment("BART").split(",", false)
	for j in baerte.size():
		var t: Array = leute[[0, 2][j]][2]
		for alt: String in ["bartkarten/voll", "bartkarten/kurz", "bartschatten/haut"]:
			t.erase(alt)
		if baerte[j] != "-":
			t.append(baerte[j])
	for i in leute.size():
		var teile: Array = leute[i][2].duplicate()
		for t: String in leute[i][2]:
			# wie im Spiel (Figur.persona_werte): Haarform und Karten statt der Haare von MakeHuman
			if t.begins_with("haare/") and PersonaBau.ist_groom(t):
				teile.erase(t)
				teile += PersonaBau.frisur_teile(t)      # Groom: Karten, Kopfhaut im Hautmaterial
			elif t.begins_with("haare/") and PersonaBau.haarkarten(t) != "" and PersonaBau.haarform(t) != "":
				teile.erase(t)
				teile += [PersonaBau.haarkarten(t)] if OS.get_environment("OHNE_FORM") != "" else [PersonaBau.haarform(t), PersonaBau.haarkarten(t)]
				if PersonaBau.kopfhaut(t) != "" and OS.get_environment("OHNE_KOPFHAUT") == "":
					teile.append(PersonaBau.kopfhaut(t))
		var m: Node3D = PersonaBau.baue(leute[i][0], leute[i][1], null, teile, ["brownlight", "green", "grey"][i],
			_haarfarbe(i, [Color(0.3, 0.2, 0.12), Color(0.45, 0.28, 0.15), Color(0.12, 0.1, 0.09)][i]))
		var an := AnimationPlayer.new()
		m.add_child(an)
		an.add_animation_library("", Figur._animationen_mensch())
		an.play("Idle")
		_variante(m)
		m.position = Vector3((i - 1) * 0.45, 0, 0)
		m.rotation.y = -0.25 * (i - 1)
		welt.add_child(m)
	var k := Camera3D.new()
	k.fov = 30
	welt.add_child(k)
	k.current = true
	var nah := OS.get_cmdline_user_args().size() > 1
	var kam := OS.get_environment("KAMERA").split_floats(",")
	if kam.size() == 6:
		k.fov = 30
		k.look_at_from_position(Vector3(kam[0], kam[1], kam[2]), Vector3(kam[3], kam[4], kam[5]))
	elif nah and OS.get_cmdline_user_args()[1] == "oben2":
		k.fov = 30
		k.look_at_from_position(Vector3(0.0, 2.05, 0.35), Vector3(0.0, 1.55, 0.0))
	elif nah and OS.get_cmdline_user_args()[1] == "ansatz":
		k.fov = 30
		k.look_at_from_position(Vector3(-0.30, 1.70, 0.42), Vector3(-0.44, 1.64, 0.04))
	elif nah and OS.get_cmdline_user_args()[1] == "ansatz2":
		k.fov = 30
		k.look_at_from_position(Vector3(0.10, 1.55, 0.40), Vector3(0.0, 1.50, 0.04))
	elif nah and OS.get_cmdline_user_args()[1] == "nah2":
		k.fov = 26
		k.look_at_from_position(Vector3(0.3, 1.5, 1.1), Vector3(0.0, 1.45, 0))
	elif nah:
		k.fov = 22
		k.look_at_from_position(Vector3(-0.14, 1.64, 1.2), Vector3(-0.45, 1.58, 0))
	else:
		k.look_at_from_position(Vector3(0, 1.55, 1.9), Vector3(0, 1.5, 0))
	var v := OS.get_environment("VARIANTE")
	root.msaa_3d = Viewport.MSAA_4X if v.ends_with("4") else (Viewport.MSAA_8X if v.ends_with("8") else Viewport.MSAA_2X)
	if v.begins_with("c"):
		root.use_taa = true
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)


## HAARFARBE: "schwarz,blond,rot" o. ä. (je Kopf), sonst die Vorgabe
func _haarfarbe(i: int, vorgabe: Color) -> Color:
	var namen := OS.get_environment("HAARFARBE").split(",", false)
	var tafel := {"schwarz": Color(0.035, 0.03, 0.028), "braun": Color(0.3, 0.2, 0.12), "blond": Color(0.72, 0.57, 0.36),
		"rot": Color(0.52, 0.2, 0.09), "grau": Color(0.58, 0.58, 0.56)}
	return tafel.get(namen[i], vorgabe) if i < namen.size() else vorgabe


## Vergleich Phase 2.2 (VARIANTE): a heute (Schnitt, Alpha zu Abdeckung), b mit weichem Saum (zweiter Durchgang),
## c gestreut mit TAA, ohne: keine Karten (Grundlast); Zahl am Ende: MSAA 4 bzw. 8
func _variante(m: Node3D) -> void:
	var v := OS.get_environment("VARIANTE")
	if OS.get_environment("KOPFHAUT_ROT") != "":
		for k: MeshInstance3D in m.find_children("Kopfhaut*", "MeshInstance3D", true, false):
			var rot := StandardMaterial3D.new()
			rot.albedo_color = Color(1, 0, 0)
			rot.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			rot.cull_mode = BaseMaterial3D.CULL_DISABLED
			k.material_override = rot
	for k: MeshInstance3D in m.find_children("Koerper", "MeshInstance3D", true, false):
		# Kopfhaut und Bart aus dem Groom (Masken im Hautshader): roh wie die Atlanten
		var haut := k.mesh.surface_get_material(0) as ShaderMaterial
		if haut != null and haut.resource_name == "Haut":
			var h2 := haut.duplicate() as ShaderMaterial
			for par: String in ["kopfhaut_maske", "bart_maske"]:
				var tex: Variant = haut.get_shader_parameter(par)
				if tex is Texture2D:
					h2.set_shader_parameter(par, _roh((tex as Texture2D).resource_path))
			k.material_override = h2
	for k: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		var n := String(k.name)
		if not (n.begins_with("Haarkarten") or n.begins_with("Bartkarten")):
			continue
		if v.begins_with("ohne"):
			k.visible = false
			continue
		var mat := (k.get_active_material(0) as ShaderMaterial).duplicate() as ShaderMaterial
		if v.begins_with("a"):
			mat.next_pass = null          # (b, der Saum, ist jetzt Standard)
		elif v.begins_with("c"):
			mat.next_pass = null
			mat.shader = load("res://szenen/figuren/haar_karten_streu.gdshader")
		# lavapipe dekodiert BC7 (VRAM-Kompression des Atlas) je Zugriff auf der CPU, das hängt: Atlas roh mit Mipmaps
		var m2: ShaderMaterial = mat
		while m2 != null:
			# (Groom-Frisuren: eigener Atlas, ebenso roh)
			for par: String in ["farbe_tex", "daten_tex"]:
				var tex := m2.get_shader_parameter(par) as Texture2D
				if tex != null:
					m2.set_shader_parameter(par, _roh(tex.resource_path))
			if m2.next_pass != null:
				m2.next_pass = m2.next_pass.duplicate()
			m2 = m2.next_pass as ShaderMaterial
		k.material_override = mat


var _roh_tex := {}
func _roh(pfad: String) -> Texture2D:
	if not _roh_tex.has(pfad):
		var b := Image.load_from_file(ProjectSettings.globalize_path(pfad))
		b.generate_mipmaps()
		_roh_tex[pfad] = ImageTexture.create_from_image(b)
	return _roh_tex[pfad]


var _zeiten: Array[float] = []
func _process(_d: float) -> bool:
	_n += 1
	if _n > 40:
		_zeiten.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
	if _n == 60:
		root.get_texture().get_image().save_png(_ordner.path_join("koepfe.png"))
		_zeiten.sort()
		print("Bild gespeichert; GPU-Zeit Median %.2f ms" % _zeiten[_zeiten.size() / 2])
	return _n > 60
