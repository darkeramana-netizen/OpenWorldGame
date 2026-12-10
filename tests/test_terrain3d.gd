extends SceneTree
## Tests für das Gelände nach G1 (docs/g1-gelaende.md): ATLAS verfeinert die Höhen auf 1 m und bestimmt die Lagen nach
## Regeln, Terrain3D zeichnet als einzige Darstellung. Geprüft: Höhen und Löcher in Terrain3D wie in gelaende.gd,
## Verfeinerung trifft die Ausgangsdaten, Steuerkarte gleich der Abfrage untergrund_bei(), Lagen plausibel (Hof
## gepflastert, Steilwand Fels, Ufer Sand oder Kies), Lagen als Texturen, Kollision auf Geländehöhe, Gitter folgt der
## Kamera, keine eigenen Kacheln mehr.
## Starten: godot --headless --path . --script res://tests/test_terrain3d.gd

const Terrain3DBau := preload("res://szenen/welt/gelaende_terrain3d.gd")
const REGION := "res://szenen/welt/region_drachenstein.tscn"

var fehler := 0
var ok := 0


func pruefe(bed: bool, was: String) -> void:
	if bed:
		ok += 1
		print("OK     ", was)
	else:
		fehler += 1
		print("FEHLER ", was)


func _initialize() -> void:
	if root.has_node("Eden"): root.get_node("Eden").immer_klar = true   # Wetter prüft test_eden.gd
	pruefe(Terrain3DBau.verfuegbar(), "Terrain3D und ATLAS geladen")
	var start := Time.get_ticks_msec()
	var r: Node = (load(REGION) as PackedScene).instantiate()
	root.add_child(r)
	print("       Region mit Gelände in %d ms" % (Time.get_ticks_msec() - start))
	for i in 4:
		await process_frame
	var g: Node3D = r.get_node("Gelaende")
	var t: Node3D = g.get_node_or_null("Terrain3D")
	pruefe(t != null, "Terrain3D-Knoten unter dem Gelände")
	if t == null:
		_ende()
		return
	var kacheln := g.get_children().filter(func(k: Node) -> bool: return k.name.begins_with("Kachel_")).size()
	pruefe(kacheln == 0 and g.get_node_or_null("Rand") != null, "Keine eigenen Kacheln (%d), Randwände da" % kacheln)

	# Verfeinerung: 1 m, alle 5 m genau die Ausgangsdaten
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(g.daten.path_join("hoehen.json")))
	var roh := FileAccess.get_file_as_bytes(g.daten.path_join("hoehen.r32")).to_float32_array()
	var rb := int(info["breite"])
	var ra := float(info["abstand"])
	pruefe(is_equal_approx(g.abstand, 1.0) and g.breite == roundi((rb - 1) * ra) + 1,
		"Raster 1 m (%d × %d Punkte statt %d × %d)" % [g.breite, g.tiefe, rb, int(info["tiefe"])])
	var abw_roh := 0.0
	for iz in range(0, int(info["tiefe"]), 14):
		for ix in range(0, rb, 2):
			abw_roh = maxf(abw_roh, absf(g.hoehe_bei(g.ursprung.x + ix * ra, g.ursprung.y + iz * ra) - roh[iz * rb + ix]))
	pruefe(abw_roh < 0.001, "Verfeinerte Höhen treffen die Ausgangsdaten (größte Abweichung %.4f m)" % abw_roh)

	# Terrain3D: Höhen, Löcher, Steuerkarte an einer Stichprobe
	var daten: Object = t.get("data")
	var atlas: RefCounted = g.atlas
	var zufall := RandomNumberGenerator.new()
	zufall.seed = 7
	var max_abw := 0.0
	var loch_falsch := 0
	var steuer_falsch := 0
	for i in 4000:
		var ix := zufall.randi_range(0, g.breite - 1)
		var iz := zufall.randi_range(0, g.tiefe - 1)
		var p := Vector3(g.ursprung.x + ix * g.abstand, 0.0, g.ursprung.y + iz * g.abstand)
		var loch: bool = g._loch_bild[iz * g.breite + ix] == 1
		if bool(daten.call("get_control_hole", p)) != loch:
			loch_falsch += 1
		if not loch:
			max_abw = maxf(max_abw, absf(float(daten.call("get_height", p)) - g._h(ix, iz)))
		var u: Dictionary = atlas.untergrund_bei(p.x, p.z)
		if int(daten.call("get_control_base_id", p)) != int(u["grundlage"]) \
				or int(daten.call("get_control_overlay_id", p)) != int(u["auflage"]):
			steuer_falsch += 1
	pruefe(max_abw < 0.001, "Höhen an 4000 Rasterpunkten gleich (größte Abweichung %.4f m)" % max_abw)
	pruefe(loch_falsch == 0, "Löcher an denselben Rasterpunkten (%d abweichend)" % loch_falsch)
	pruefe(steuer_falsch == 0, "Steuerkarte gleich untergrund_bei() (%d abweichend)" % steuer_falsch)
	var loch_mitte := Vector3((g.loecher[0].x + g.loecher[0].z) / 2.0, 0.0, (g.loecher[0].y + g.loecher[0].w) / 2.0)
	pruefe(bool(daten.call("get_control_hole", loch_mitte)), "Tunnel-Loch %s ist offen" % loch_mitte)
	var aussen := Vector3(g.ursprung.x - 3.0 * g.abstand, 0.0, g.ursprung.y + 100.0)
	pruefe(bool(daten.call("get_control_hole", aussen)), "Außerhalb der Daten kein Gelände (Loch)")

	# Lagen plausibel
	var lagen := Terrain3DBau.lagen_kennungen()
	pruefe(lagen.size() >= 17, "%d Lagen in daten/gelaende_lagen.json" % lagen.size())
	var zaehler := {"steil": 0, "steil_fels": 0, "ufer": 0, "ufer_sand": 0, "hof": 0, "hof_pflaster": 0, "hof_rein": 0}
	var maske: Image = Terrain3DBau._bild((g.material as ShaderMaterial).get_shader_parameter("maske"))
	var mu: Vector2 = (g.material as ShaderMaterial).get_shader_parameter("welt_ursprung")
	var mg: Vector2 = (g.material as ShaderMaterial).get_shader_parameter("welt_groesse")
	for i in 40000:
		var x := zufall.randf_range(g.ursprung.x + 2, g.ursprung.x + g.groesse().x - 2)
		var z := zufall.randf_range(g.ursprung.y + 2, g.ursprung.y + g.groesse().y - 2)
		var h: float = g.hoehe_bei(x, z)
		var n: Vector3 = Vector3(g.hoehe_bei(x - 1, z) - g.hoehe_bei(x + 1, z), 2.0, g.hoehe_bei(x, z - 1) - g.hoehe_bei(x, z + 1)).normalized()
		var hang := rad_to_deg(acos(n.y))
		var lage: String = g.untergrund_bei(x, z)["lage"]
		var uv := (Vector2(x, z) - mu) / mg
		var m := maske.get_pixel(clampi(int(uv.x * maske.get_width()), 0, maske.get_width() - 1),
				clampi(int(uv.y * maske.get_height()), 0, maske.get_height() - 1))
		if hang > 65.0:
			zaehler["steil"] += 1
			zaehler["steil_fels"] += 1 if lage in ["fels", "klippe"] else 0
		elif h - g.meeresspiegel < 0.3 and h > g.meeresspiegel - 0.5 and hang < 10.0:
			zaehler["ufer"] += 1
			zaehler["ufer_sand"] += 1 if lage in ["sand", "strandkies"] else 0
		elif m.b > 0.95 and hang < 25.0:
			zaehler["hof"] += 1
			# gepflastert: Pflaster als Grundlage oder unter Erde (Stilvorgabe 1a: benutzte Höfe mit Erde in Flecken
			# und am Mauerfuß); reines Pflaster soll aber überwiegen
			var u_hof: Dictionary = g.untergrund_bei(x, z)
			zaehler["hof_pflaster"] += 1 if lage == "pflaster" or u_hof["auflage"] == "pflaster" else 0
			zaehler["hof_rein"] += 1 if lage == "pflaster" else 0
	print("       Stichprobe: ", zaehler)
	# Mauerfuß (F1): dicht vor den Mauern Erde oder Geröll, deutlich öfter als 8 m davor
	var fuss := {"nah": 0, "nah_erde": 0, "nah_geroell": 0, "fern": 0, "fern_erde": 0, "fern_geroell": 0}
	for bau: Node in r.find_children("*", "Node3D", true, false):
		if bau.get_script() == null or bau.get_script().resource_path != "res://szenen/welt/burgbau.gd":
			continue
		var m: PackedFloat32Array = bau.get("mauern")
		for i in range(0, m.size() - 9, 10):
			var a := Vector2(m[i], m[i + 1])
			var b := Vector2(m[i + 2], m[i + 3])
			var feld := Vector2(m[i + 7], m[i + 8])
			for s: float in [0.25, 0.5, 0.75]:
				var q := a.lerp(b, s)
				for paar: Array in [["nah", m[i + 6] / 2.0 + 0.4], ["fern", m[i + 6] / 2.0 + 8.0]]:
					var p := q + feld * float(paar[1])
					var u: Dictionary = g.untergrund_bei(p.x, p.y)
					if u["lage"] in ["pflaster", "felsgrund", "fels", "klippe", "sand", "strandkies"]:
						continue   # gepflastert, felsig oder Ufer: dort gibt es keinen Erdstreifen
					fuss[paar[0]] += 1
					fuss[paar[0] + "_erde"] += 1 if u["lage"] in ["erde", "geroell"] else 0
					fuss[paar[0] + "_geroell"] += 1 if u["lage"] == "geroell" or u["auflage"] == "geroell" else 0
	print("       Mauerfuß: ", fuss)
	var anteil_nah := float(fuss["nah_erde"]) / maxf(fuss["nah"], 1.0)
	var anteil_fern := float(fuss["fern_erde"]) / maxf(fuss["fern"], 1.0)
	var geroell_nah := float(fuss["nah_geroell"]) / maxf(fuss["nah"], 1.0)
	var geroell_fern := float(fuss["fern_geroell"]) / maxf(fuss["fern"], 1.0)
	pruefe(fuss["nah"] > 30 and anteil_nah > 0.8 and geroell_nah > geroell_fern + 0.15,
		"Mauerfuß: vor den Mauern Erde oder Geröll (%.0f %%, in 8 m %.0f %%), Geröll %.0f %% gegen %.0f %%"
		% [anteil_nah * 100, anteil_fern * 100, geroell_nah * 100, geroell_fern * 100])
	pruefe(zaehler["steil"] > 20 and zaehler["steil_fels"] >= zaehler["steil"] * 0.95, "Steilwände (über 65°) sind Fels oder Klippe")
	pruefe(zaehler["ufer"] > 20 and zaehler["ufer_sand"] >= zaehler["ufer"] * 0.9, "Flaches Ufer ist Sand oder Strandkies")
	pruefe(zaehler["hof"] > 20 and zaehler["hof_pflaster"] >= zaehler["hof"] * 0.95
		and zaehler["hof_rein"] >= zaehler["hof"] * 0.6,
		"Burghöfe sind gepflastert (%.0f %% Pflaster als Grundlage, der Rest mit Erde darüber)"
		% (100.0 * zaehler["hof_rein"] / maxf(zaehler["hof"], 1.0)))

	# Lagen als Texturen
	var assets: Resource = t.get("assets")
	var anzahl := int(assets.call("get_texture_count"))
	pruefe(anzahl == lagen.size(), "Alle Lagen als Texturen in Terrain3D (%d von %d)" % [anzahl, lagen.size()])
	var mat: Resource = t.get("material")
	pruefe(not bool(mat.get("show_checkered")) and bool(mat.get("dual_scaling_enabled")) and bool(mat.get("macro_variation_enabled")),
		"Kein Karomuster; doppelter Maßstab und Makrovariation an")

	# Kollision: Strahl von oben trifft auf hoehe_bei
	var raum := (r as Node3D).get_world_3d().direct_space_state
	var treffer := 0
	for p: Vector2 in [Vector2(0, 0), Vector2(-300, 120), Vector2(250, -200), Vector2(-600, 400)]:
		var anfrage := PhysicsRayQueryParameters3D.create(Vector3(p.x, 400, p.y), Vector3(p.x, -100, p.y))
		var e := raum.intersect_ray(anfrage)
		if not e.is_empty() and absf(e.position.y - g.hoehe_bei(p.x, p.y)) < 0.05:
			treffer += 1
		elif not e.is_empty():
			print("       Strahl bei %s traf %s auf %.2f (Gelände %.2f)" % [p, e.collider, e.position.y, g.hoehe_bei(p.x, p.y)])
	pruefe(treffer >= 3, "Kollision auf Geländehöhe (%d von 4 Strahlen, Rest auf Bauten)" % treffer)

	var kamera := r.get_viewport().get_camera_3d()
	for i in 20:
		await process_frame
	pruefe(kamera != null and t.call("get_camera") == kamera, "Terrain3D folgt der aktiven Kamera")
	pruefe(int(t.get("collision_mode")) == 0, "Terrain3D baut keine eigene Kollision")
	r.free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [ok, fehler])
	quit(1 if fehler > 0 else 0)
