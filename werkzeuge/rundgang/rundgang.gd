extends SceneTree
## Foto-Rundgang (docs/06-burg-standard.md, Abnahme): lädt eine Region und macht an festen Blickpunkten je ein Foto.
## Die Blickpunkte stehen als Daten in werkzeuge/rundgang/<region>.json (Kamera von, Ziel auf, Uhrzeit).
##
## Aufruf aus dem Projektordner (mit Grafik, also ohne --headless):
##   godot --path . --script res://werkzeuge/rundgang/rundgang.gd -- --grafik episch
## Weitere Angaben nach --: --region drachenstein, --nur 08_markt (nur Blickpunkte, deren Name so beginnt;
## mehrere mit Komma: --nur 14,15), --wetter klar (Wetterlage für alle Fotos, Standard klar, damit Rundgänge vergleichbar
## sind; „frei“ lässt das Wetter laufen; Namen in autoload/eden.gd LAGE_NAMEN), --aufloesung 1920x1080, --ausgabe <Ordner>,
## --zerlegen ja (Fehlersuche: je Blickpunkt weitere Fotos mit je einer abgeschalteten Sache, siehe _zerlegen). Die Fotos landen in user://rundgang/<region>_<Zeit>/ (unter Windows
## %APPDATA%\Godot\app_userdata\Ordo Custodum_ Der zweite Eid\rundgang\); der Ordner steht am Ende der Ausgabe.

const WARTEN_MIN := 90       # so viele Bilder je Blickpunkt mindestens (SDFGI, Schatten und Ausblenden setzen sich)
const WARTEN_MAX_S := 40.0

var _args := {}


func _initialize() -> void:
	_lies_args()
	var region: String = _args.get("region", "drachenstein")
	var punkte_datei: String = _args.get("punkte", "res://werkzeuge/rundgang/%s.json" % region)
	var daten: Variant = JSON.parse_string(FileAccess.get_file_as_string(punkte_datei))
	if not daten is Dictionary:
		printerr("Rundgang: Blickpunkte fehlen (%s)" % punkte_datei)
		quit(1)
		return
	var aufl: String = _args.get("aufloesung", "")
	if aufl.contains("x"):
		root.size = Vector2i(int(aufl.get_slice("x", 0)), int(aufl.get_slice("x", 1)))   # root ist das Fenster (get_window() ist hier noch leer)
	var zeit := Time.get_datetime_string_from_system().replace(":", "-")
	var ausgabe: String = _args.get("ausgabe", "user://rundgang/%s_%s/" % [region, zeit])
	DirAccess.make_dir_recursive_absolute(ausgabe)

	root.get_node("Ladevorhang").aus = true
	var speicher := root.get_node("Speicher")
	var spielzeit := root.get_node("Spielzeit")
	speicher.ordner = "user://rundgang_speicher/"
	speicher.region = region
	spielzeit.process_mode = Node.PROCESS_MODE_DISABLED
	var szene: Node = (load(speicher.REGIONEN[region]) as PackedScene).instantiate()
	root.add_child(szene)
	current_scene = szene
	for i in 10:
		await process_frame
	# Die Ausstattung meldet ihre Zellen erst bei der Zellwelt an, wenn alle Stücke auf dem Boden stehen (ausstattung.gd,
	# _setze_auf_boden); bis dahin wartet die Zellwelt auf nichts, und die ersten Fotos wären leer
	var ausstattung := szene.find_children("*", "Node3D", true, false).filter(func(n: Node) -> bool:
		return n.get("_bereit") != null)
	var bis := Time.get_ticks_msec() + 120000
	while ausstattung.any(func(n: Node) -> bool: return is_instance_valid(n) and not n.get("_bereit")) \
			and Time.get_ticks_msec() < bis:
		await process_frame
	# Alles auf dem Bildschirm (HUD, Entwickler-Anzeige, Meldungen) und den Spieler ausblenden
	for n in szene.find_children("*", "CanvasLayer", true, false):
		(n as CanvasLayer).visible = false
	var spieler := szene.get_node_or_null("Spieler")
	if spieler is Node3D:
		(spieler as Node3D).visible = false
	var gelaende := szene.get_node_or_null("Gelaende")
	var kamera := Camera3D.new()
	kamera.fov = 70.0
	kamera.far = 8000.0
	szene.add_child(kamera)
	kamera.make_current()
	var zw := root.get_node("Zellwelt")

	var nur: String = _args.get("nur", "")
	var liste := PackedStringArray()
	for p: Dictionary in daten["punkte"]:
		if nur != "" and not Array(nur.split(",")).any(func(v: String) -> bool: return String(p["name"]).begins_with(v)):
			continue
		spielzeit.minuten = float(p.get("uhr", 10.0)) * 60.0
		var wetter: String = _args.get("wetter", "klar")
		if wetter != "frei":
			root.get_node("Eden").erzwinge(wetter, 24.0)
		kamera.global_position = _v(p["von"])
		if gelaende != null and gelaende.has_method("hoehe_bei") and not p.get("unter_tage", false):
			var boden: float = gelaende.hoehe_bei(kamera.global_position.x, kamera.global_position.z)
			if kamera.global_position.y < boden + 0.3:
				printerr("Rundgang: %s steht unter dem Gelände (Kamera %.1f, Boden %.1f); bitte in der JSON-Datei anheben"
					% [p["name"], kamera.global_position.y, boden])
		var ziel := _v(p["auf"])
		var oben := Vector3.UP if absf((ziel - kamera.global_position).normalized().y) < 0.99 else Vector3.FORWARD
		var verdeckt := kamera.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(kamera.global_position, ziel))
		if not verdeckt.is_empty() and kamera.global_position.distance_to(verdeckt["position"]) < 6.0:
			printerr("Rundgang: %s blickt nach %.1f m auf %s (steht die Kamera in einem Gebäude?)"
				% [p["name"], kamera.global_position.distance_to(verdeckt["position"]), verdeckt["collider"].name])
		kamera.look_at(ziel, oben)
		zw.pruefe_sofort()
		var ende := Time.get_ticks_msec() + int(WARTEN_MAX_S * 1000.0)
		var bilder := 0
		var figuren := _figuren_nah()
		while (bilder < WARTEN_MIN or zw.wartend() > 0 or _wartend(figuren) > 0) and Time.get_ticks_msec() < ende:
			await process_frame
			bilder += 1
			if bilder % 30 == 0:      # nachgeladene Zellen bringen weitere Figuren
				figuren = _figuren_nah()
		# Schilder in der Welt (Ortsnamen, Namen der Personen) gehören zur Bedienung, nicht zum Bild; Zellen und
		# Personen legen sie beim Nachladen an, daher vor jedem Foto
		for n in szene.find_children("*", "Label3D", true, false):
			(n as Label3D).visible = false
		await process_frame
		var datei: String = ausgabe.path_join(String(p["name"]) + ".png")
		var bild := root.get_viewport().get_texture().get_image()
		if bild == null:
			printerr("Rundgang: kein Bild (ohne Grafik gestartet? Bitte ohne --headless)")
			continue
		bild.save_png(datei)
		liste.append("%s  (Uhr %.1f, Kamera %s → %s)" % [p["name"], float(p.get("uhr", 10.0)), str(p["von"]), str(p["auf"])])
		print("FOTO ", ProjectSettings.globalize_path(datei))
		if _args.get("zerlegen", "") == "ja":
			await _zerlegen(szene, ausgabe, String(p["name"]))
	var info := FileAccess.open(ausgabe.path_join("inhalt.txt"), FileAccess.WRITE)
	info.store_string("Rundgang %s, Grafik %s, Wetter %s, %s\n%s\n" % [region, root.get_node("Grafik").name_(),
		_args.get("wetter", "klar"), zeit, "\n".join(liste)])
	info.close()
	print("RUNDGANG fertig: %d Fotos in %s" % [liste.size(), ProjectSettings.globalize_path(ausgabe)])
	quit(0)


## Fehlersuche (--zerlegen ja): Zu jedem Blickpunkt weitere Fotos, auf denen je eine Sache fehlt (Sonnenschatten,
## Schattenhüllen, SSAO, Nässe, Objektgruppen) oder das Gelände anders gezeichnet ist (grau, ohne Licht, Normalen, volle
## Detailstufen). Fehlt ein Bildfehler auf einem dieser Fotos, ist sein Verursacher
## gefunden. Dateien: <Blickpunkt>__<Variante>.png
func _zerlegen(szene: Node, ausgabe: String, name_: String) -> void:
	var sonne := szene.find_child("Sonne", true, false) as DirectionalLight3D
	var umg := szene.find_children("*", "WorldEnvironment", true, false)
	var env: Environment = (umg[0] as WorldEnvironment).environment if not umg.is_empty() else null
	var eden := root.get_node("Eden")
	var mit_skript := func(namen: Array) -> Array:
		return szene.find_children("*", "Node3D", true, false).filter(func(n: Node) -> bool:
			var sk: Script = n.get_script()
			return sk != null and sk.resource_path.get_file().get_basename() in namen)
	var huellen: Array = szene.find_children("*_Schatten", "GeometryInstance3D", true, false).filter(func(n: Node) -> bool:
		return (n as GeometryInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
	# [Name, aus, wieder an]
	var varianten: Array = []
	if sonne != null:
		varianten.append(["sonnenschatten_aus", func() -> void:
			sonne.process_mode = Node.PROCESS_MODE_DISABLED
			sonne.shadow_enabled = false,
			func() -> void:
				sonne.process_mode = Node.PROCESS_MODE_INHERIT])
	varianten.append(["schattenhuellen_aus", func() -> void:
		for h: GeometryInstance3D in huellen:
			h.visible = false,
		func() -> void:
			for h: GeometryInstance3D in huellen:
				h.visible = true])
	if env != null:
		for e: Array in [["ssao_aus", "ssao_enabled"], ["sdfgi_aus", "sdfgi_enabled"], ["ssil_aus", "ssil_enabled"]]:
			var feld: String = e[1]
			if env.get(feld):
				varianten.append([e[0], func() -> void: env.set(feld, false), func() -> void: env.set(feld, true)])
	varianten.append(["naesse_aus", func() -> void:
		eden.process_mode = Node.PROCESS_MODE_DISABLED
		RenderingServer.global_shader_parameter_set("eden_naesse", 0.0),
		func() -> void:
			eden.process_mode = Node.PROCESS_MODE_INHERIT])
	var gruppen := {
		"burgbauten_aus": mit_skript.call(["burgbau", "turm"]),
		"haeuser_aus": mit_skript.call(["stadthaeuser"]),
		"ausstattung_aus": mit_skript.call(["ausstattung"]),
		"unterwelt_aus": szene.get_tree().get_nodes_in_group("unterwelt"),
		"figuren_aus": mit_skript.call(["person"]),
		"bewuchs_aus": mit_skript.call(["bewuchs"]),
		"lampen_aus": szene.find_children("*", "OmniLight3D", true, false) + szene.find_children("*", "SpotLight3D", true, false),
	}
	# Gelände selbst zerlegen: einfaches Grau (bleibt der Fehler, liegt er an Licht oder Geometrie), nur die Farbe des
	# Geländeshaders ohne Licht, seine Normalen als Farbe; dazu alle Detailstufen voll
	var kacheln: Array = []
	for gel: Node in szene.get_tree().get_nodes_in_group("gelaende"):
		kacheln += gel.find_children("Kachel_*", "MeshInstance3D", false, false)
	if not kacheln.is_empty():
		var alt: Material = (kacheln[0] as MeshInstance3D).material_override
		var grau := StandardMaterial3D.new()
		grau.albedo_color = Color(0.5, 0.5, 0.5)
		grau.roughness = 0.9
		var ersatz := {"gelaende_grau": grau}
		if alt is ShaderMaterial and (alt as ShaderMaterial).shader != null:
			var code: String = (alt as ShaderMaterial).shader.code
			for v: Array in [["gelaende_unbeleuchtet", ""], ["gelaende_normalen", "\tALBEDO = normale * 0.5 + 0.5;\n"]]:
				var sh := Shader.new()
				var neu := code.replace("shader_type spatial;", "shader_type spatial;\nrender_mode unshaded;")
				if v[1] != "":
					neu = neu.replace("\tROUGHNESS = rauheit;\n", "\tROUGHNESS = rauheit;\n" + v[1])
				sh.code = neu
				var m := (alt as ShaderMaterial).duplicate() as ShaderMaterial
				m.shader = sh
				ersatz[v[0]] = m
		for e: String in ersatz:
			var mat: Material = ersatz[e]
			varianten.append([e, func() -> void:
				for k: MeshInstance3D in kacheln:
					k.material_override = mat,
				func() -> void:
					for k: MeshInstance3D in kacheln:
						k.material_override = alt])
	var vp := root.get_viewport()
	var lod_alt := vp.mesh_lod_threshold
	varianten.append(["detailstufen_aus", func() -> void: vp.mesh_lod_threshold = 0.0,
		func() -> void: vp.mesh_lod_threshold = lod_alt])
	for g: String in gruppen:
		var knoten: Array = gruppen[g]
		if knoten.is_empty():
			continue
		varianten.append([g, func() -> void:
			for n: Node3D in knoten:
				if is_instance_valid(n):
					n.visible = false,
			func() -> void:
				for n: Node3D in knoten:
					if is_instance_valid(n):
						n.visible = true])
	for v: Array in varianten:
		(v[1] as Callable).call()
		for i in 40:    # Schatten, SDFGI und Bildraumeffekte setzen sich erst
			await process_frame
		var bild := root.get_viewport().get_texture().get_image()
		if bild != null:
			bild.save_png(ausgabe.path_join("%s__%s.png" % [name_, v[0]]))
		(v[2] as Callable).call()
		for i in 20:
			await process_frame
	print("ZERLEGT ", name_, ": ", varianten.size(), " Varianten")


func _v(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


func _lies_args() -> void:
	var a := OS.get_cmdline_user_args()
	var i := 0
	while i < a.size():
		if a[i].begins_with("--") and i + 1 < a.size() and not a[i + 1].begins_with("--"):
			_args[a[i].substr(2)] = a[i + 1]
			i += 2
		else:
			i += 1


## Figuren nahe der Kamera (realistische Menschen laden ihren Körper im Hintergrund; bis er da ist, fehlen sie im Bild)
func _figuren_nah() -> Array:
	var kamera := root.get_viewport().get_camera_3d()
	var liste := []
	for f in root.find_children("*", "Node3D", true, false):
		if f is Figur and (kamera == null or kamera.global_position.distance_to(f.global_position) < 80.0):
			liste.append(f)
	return liste


func _wartend(figuren: Array) -> int:
	var n := 0
	for f in figuren:
		if is_instance_valid(f) and (f._wartet_auf_koerper or f._bau_geplant):
			n += 1
	return n
