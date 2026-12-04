extends SceneTree
## Sichtprüfung der Groom-Felder (K2) auf dem Kopf des neutralen Mannes; liest die Ausgabe von felder_bild.py.
## Aufruf: godot --path . --script res://werkzeuge/groom/felder_probe.gd -- <Ordner mit den Feldern> <Zielordner>
## (mit Grafik, z. B. xvfb-run und Vulkan). FELD = dichte | regionen | laenge (Karte auf der Haut), NADELN = 1 zeigt die Wuchsnadeln.
## KOPFHAUT = 1 mischt die Kopfhautmaske (kopfhaut_bild.py, K5) in die Haut. LUECKEN = 1 färbt die Haut grün (Lücken zählen). STRAEHNEN = 1 zeigt die Strähnen (straehnen_bild.py, K3), ALT = short02 o. ä. die alte Frisur zum Vergleich.
## Bilder: vorn, rechts, hinten, oben, ansatz (Stirn nah), wirbel (nah von hinten oben), schlaefe (rechts nah),
## fern (3 m, schräg von vorn), schraeg (nah, schräg von vorn rechts); Bart: gesicht, wange, unten, mund.
## ANSICHTEN = "vorn,schraeg" wählt aus.
## K6: LICHT = sonne|gegen|bedeckt|fackel, HAARFARBE = schwarz|braun|blond|rot|grau|dunkel, VARIANTE = a|b|c (Alpha),
## NORMALE_FEST = 1 (feste Normale nach außen).
var _n := 0
var _ziel := ""
var _k: Camera3D
var _ansichten := []
var _i := 0
var _fackel: OmniLight3D
const HAARFARBEN := {"schwarz": Color(0.035, 0.03, 0.028), "braun": Color(0.3, 0.2, 0.12), "blond": Color(0.72, 0.57, 0.36),
	"rot": Color(0.52, 0.2, 0.09), "grau": Color(0.58, 0.58, 0.56), "dunkel": Color(0.16, 0.1, 0.06)}
var _haarfarbe := Color(0.16, 0.1, 0.06)


func _initialize() -> void:
	var quelle: String = OS.get_cmdline_user_args()[0]
	_haarfarbe = HAARFARBEN.get(OS.get_environment("HAARFARBE"), _haarfarbe)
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
	# Lichtsatz wie Phase 2.6 (LICHT): sonne (Vorgabe), gegen (tief hinter dem Kopf), bedeckt, fackel (Nacht)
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
			_fackel = OmniLight3D.new()
			_fackel.light_color = Color(1.0, 0.62, 0.3)
			_fackel.light_energy = 2.5
			_fackel.omni_range = 4.0
			_fackel.shadow_enabled = true
			welt.add_child(_fackel)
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
	if OS.get_environment("KARTEN") != "":
		var b := FileAccess.get_file_as_bytes(quelle.path_join("karten.bin.gz")).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
		if not PersonaBau._koerper.lade_anhaenge(b):
			push_error("Karten: " + String(PersonaBau._koerper.fehler()))
		teile.append("groomprobe/karten")
	var alt := OS.get_environment("ALT")
	if alt != "":
		teile += [PersonaBau.haarform("haare/" + alt), PersonaBau.haarkarten("haare/" + alt), PersonaBau.kopfhaut("haare/" + alt)]
	var m: Node3D = PersonaBau.baue({"geschlecht": 1.0, "alter": 25}, {}, null, teile, "brownlight", _haarfarbe)
	welt.add_child(m)
	var feld := OS.get_environment("FELD")
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		if String(mi.name) == "Koerper" and OS.get_environment("KOPFHAUT") != "":
			# Kopfhaut im Hautmaterial (K5): Haarfarbe nach der Maske in die Haut gemischt (Detail, keine Schicht)
			var hm2 := (mi.get_active_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
			var farbe := Image.create(4, 4, false, Image.FORMAT_RGBA8)
			farbe.fill(_haarfarbe * 0.6)
			hm2.detail_enabled = true
			hm2.detail_blend_mode = BaseMaterial3D.BLEND_MODE_MIX
			hm2.detail_albedo = ImageTexture.create_from_image(farbe)
			hm2.detail_mask = _bild(quelle.path_join("kopfhaut.png"))
			mi.material_override = hm2
		elif String(mi.name) == "Koerper" and OS.get_environment("LUECKEN") != "":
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
		elif String(mi.name).begins_with("Groomprobe_karten"):
			# Karten aus dem Groom (K4) mit dem Material der bestehenden Haarkarten und dem gebackenen Atlas
			var km := (PersonaBau.haar_material(_haarfarbe) as ShaderMaterial).duplicate() as ShaderMaterial
			# Alpha-Verfahren (VARIANTE): a Schnitt mit Alpha zu Abdeckung, b dazu weicher Saum (Vorgabe), c gestreut + TAA
			var va := OS.get_environment("VARIANTE")
			if va == "a":
				km.next_pass = null
			elif va == "c":
				km.next_pass = null
				km.shader = load("res://szenen/figuren/haar_karten_streu.gdshader")
				root.use_taa = true
			var m3: ShaderMaterial = km
			while m3 != null:
				m3.set_shader_parameter("farbe_tex", _bild(quelle.path_join("karten_farbe.png")))
				m3.set_shader_parameter("daten_tex", _bild(quelle.path_join("karten_daten.png")))
				m3.set_shader_parameter("mip_ausgleich", float(OS.get_environment("MIP")) if OS.get_environment("MIP") != "" else 0.3)
				m3.set_shader_parameter("normale_fest", OS.get_environment("NORMALE_FEST") != "")
				# Haarlicht abstimmen (K6): GLANZ_R, GLANZ_TT, GLANZ_TRT, HAAR_RAUHEIT, STREUUNG
				for par: String in ["glanz_r", "glanz_tt", "glanz_trt", "haar_rauheit", "streuung"]:
					if OS.get_environment(par.to_upper()) != "":
						m3.set_shader_parameter(par, float(OS.get_environment(par.to_upper())))
				if OS.get_environment("SCHWELLE") != "":
					m3.set_shader_parameter("schwelle", float(OS.get_environment("SCHWELLE")))
				if m3.next_pass != null:
					m3.next_pass = m3.next_pass.duplicate()
				m3 = m3.next_pass as ShaderMaterial
			mi.material_override = km
			if OS.get_environment("KARTEN_FORM") != "":
				# Formprüfung: Kartenflächen deckend rot (wo liegen Karten, unabhängig von der Textur)
				var fm := StandardMaterial3D.new()
				fm.albedo_color = Color(0.8, 0.1, 0.1)
				fm.cull_mode = BaseMaterial3D.CULL_DISABLED
				if OS.get_environment("KARTEN_FORM") == "2":
					# Textur ohne Haarshader: Atlas mit Alpha, unbeleuchtet (Backen und UV prüfen)
					fm.albedo_color = Color(1, 0.2, 0.2)
					fm.albedo_texture = _bild(quelle.path_join("karten_farbe.png"))
					fm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
					fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				elif OS.get_environment("KARTEN_FORM") == "3":
					# Richtung: Datenatlas (B = Stelle, Wurzel dunkel … Spitze hellblau), deckend
					fm.albedo_color = Color(1, 1, 1)
					fm.albedo_texture = _bild(quelle.path_join("karten_daten.png"))
					fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				if OS.get_environment("KARTEN_FORM") == "4":
					# Vorgebackene Werte je Ecke: R Lage (0 innen … 1 außen), G Tiefe (0 außen … 1 tief), Schnitt am Atlas
					var sh := Shader.new()
					sh.code = "shader_type spatial; render_mode unshaded, cull_disabled; uniform sampler2D farbe_tex : filter_linear_mipmap; varying vec2 w; void vertex() { w = vec2(CUSTOM0.z, clamp(CUSTOM0.w - 1.0, 0.0, 1.0)); } void fragment() { ALBEDO = vec3(w.x, w.y, 0.0); ALPHA = texture(farbe_tex, UV).a; ALPHA_SCISSOR_THRESHOLD = 0.15; }"
					var dm := ShaderMaterial.new()
					dm.shader = sh
					dm.set_shader_parameter("farbe_tex", _bild(quelle.path_join("karten_farbe.png")))
					mi.material_override = dm
				else:
					mi.material_override = fm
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
		["fern", z + Vector3(-1.2, 0.1, 2.75), z + Vector3(0, -0.05, 0)],
		["schraeg", z + Vector3(-0.42, 0.08, 0.5), z + Vector3(0, 0.02, 0)],
		# Bart (B1): Gesicht nah von vorn, Wange rechts, von unten (Hals und Unterseite des Kiefers), Mund nah
		["gesicht", z + Vector3(-0.05, -0.06, 0.42), z + Vector3(0, -0.07, 0.08)],
		["wange", z + Vector3(-0.38, -0.06, 0.12), z + Vector3(-0.03, -0.07, 0.06)],
		["unten", z + Vector3(-0.08, -0.30, 0.36), z + Vector3(0, -0.10, 0.07)],
		["mund", z + Vector3(-0.04, -0.06, 0.28), z + Vector3(0, -0.06, 0.13)],
	]
	var nur := OS.get_environment("ANSICHTEN").split(",", false)
	if nur.size() > 0:
		_ansichten = _ansichten.filter(func(a: Array) -> bool: return String(a[0]) in nur)
	if _fackel != null:
		_fackel.position = z + Vector3(0.6, 0.1, 0.6)
	root.msaa_3d = Viewport.MSAA_4X
	_k = Camera3D.new()
	_k.fov = 30
	welt.add_child(_k)
	_k.current = true
	_setze()


var _bild_tex := {}
func _bild(pfad: String) -> Texture2D:
	if not _bild_tex.has(pfad):
		var b := Image.load_from_file(pfad)
		b.generate_mipmaps()
		_bild_tex[pfad] = ImageTexture.create_from_image(b)
	return _bild_tex[pfad]


var _roh_tex := {}
func _roh(name: String) -> Texture2D:
	if not _roh_tex.has(name):
		var b := Image.load_from_file(ProjectSettings.globalize_path("res://modelle/figuren/persona/haar/%s.png" % name))
		b.generate_mipmaps()
		_roh_tex[name] = ImageTexture.create_from_image(b)
	return _roh_tex[name]


func _setze() -> void:
	var a: Array = _ansichten[_i]
	_k.fov = 22 if a[0] in ["ansatz", "wirbel", "schlaefe", "gesicht", "wange", "unten", "mund"] else 30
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
