extends SceneTree
## Tests für Licht und Atmosphäre (Stufe L1, szenen/welt/stimmung.gd, szenen/welt/tageslicht.gd, daten/stimmung.json):
## die Regeln der Stilvorgabe (docs/stil-vorgabe.md, Abschnitt 2) als Messung.
## Starten: godot --headless --path . --script res://tests/test_stimmung.gd

var fehler := 0


func pruefe(bed: bool, was: String) -> void:
	if bed:
		print("OK     ", was)
	else:
		fehler += 1
		print("FEHLER ", was)


## Farbtemperatur grob: > 0 warm (rot über blau), < 0 kühl
func waerme(c: Color) -> float:
	return (c.r - c.b) / maxf(c.get_luminance(), 0.001)


func saettigung(c: Color) -> float:
	var hoch := maxf(c.r, maxf(c.g, c.b))
	return (hoch - minf(c.r, minf(c.g, c.b))) / maxf(hoch, 0.001)


func _initialize() -> void:
	var s := Stimmung.new("drachenstein")
	pruefe(not s.d.is_empty(), "Stimmung geladen (standard plus drachenstein)")
	for r: String in ["drachenstein", "riverlock", "ashenveil", "nordstrasse", "suedstrasse", "kuestenweg", "gibtsnicht"]:
		var t := Stimmung.new(r)
		var w := t.werte(0.8, 0.0)
		pruefe(w.size() > 15 and (w["sonne_farbe"] as Color).a == 1.0, "Region %s liefert alle Werte" % r)
	# Eine Region überschreibt nur, was sie angibt
	var a := Stimmung.new("ashenveil")
	pruefe(a.d["farbe"]["saettigung"] < s.d["farbe"]["saettigung"] and a.d["sonne"]["staerke"] == s.d["sonne"]["staerke"],
		"Ashenveil: eigene Sättigung, Sonne vom Standard")

	# Mittag, klar: warme Sonne gegen kühle Schatten, blaue Ferne, blauer Himmel
	var m := s.werte(0.8, 0.0)
	print("       Mittag: Sonne %s, Schatten %s, Dunst %s" % [m["sonne_farbe"], m["grundlicht_farbe"], m["dunst_farbe"]])
	pruefe(waerme(m["sonne_farbe"]) > 0.1, "Mittag: Sonne warm")
	pruefe(waerme(m["grundlicht_farbe"]) < -0.2, "Mittag: Grundlicht im Schatten kühl")
	pruefe(waerme(m["dunst_farbe"]) < -0.2, "Mittag: Dunst und Ferne bläulich, nicht sandfarben")
	pruefe((m["himmel_oben"] as Color).b > (m["himmel_oben"] as Color).r * 2.5, "Mittag: Himmel oben tiefblau")
	pruefe(waerme(m["himmel_horizont"]) < 0.0, "Mittag: Horizont kühl")
	pruefe(m["sonne_glanz"] > 0.95 and m["sonne_energie"] > 1.5, "Mittag: Sonne kräftig mit Glanzlichtern")
	pruefe(m["saettigung"] > 1.0 and m["kontrast"] > 1.0, "Mittag: Farbe und Kontrast angehoben")

	# Goldene Stunde: Sonne und Horizont deutlich wärmer als mittags
	var g := s.werte(0.12, 0.0)
	pruefe(waerme(g["sonne_farbe"]) > waerme(m["sonne_farbe"]) + 0.3, "Abend: Sonne golden")
	pruefe(waerme(g["himmel_horizont"]) > 0.2, "Abend: Horizont warm")

	# Nacht: blau, lesbar, Mond statt Sonne
	var n := s.werte(-0.8, 0.0)
	pruefe(n["sonne_energie"] < 0.01 and n["mond_energie"] > 0.3, "Nacht: Mond statt Sonne")
	pruefe(waerme(n["grundlicht_farbe"]) < -0.3 and (n["grundlicht_farbe"] as Color).get_luminance() > 0.1,
		"Nacht: Grundlicht blau und nicht schwarz")
	pruefe(n["belichtung"] > m["belichtung"], "Nacht: Belichtung höher (Umrisse lesbar)")
	pruefe(n["mond_glanz"] > 0.0 and n["mond_glanz"] < 0.5, "Nacht: Mond glänzt nur matt (keine Metalldächer)")
	pruefe(s.werte(-0.8, 1.0)["mond_glanz"] < 0.01, "Nacht im Regen: kein Mondglanz")

	# Regen am Mittag: keine Sonne, keine Glanzlichter, kühl-grau, weniger Sättigung
	var r := s.werte(0.8, 1.0)
	print("       Regen: Dunst %s, Himmel %s" % [r["dunst_farbe"], r["himmel_horizont"]])
	pruefe(r["sonne_energie"] < 0.3, "Regen: kaum gerichtetes Licht")
	pruefe(r["sonne_glanz"] < 0.1, "Regen: keine Sonne im Wasser")
	pruefe(r["schatten_deckung"] < 0.5, "Regen: weiche, schwache Schatten")
	pruefe(waerme(r["dunst_farbe"]) < -0.1 and saettigung(r["dunst_farbe"]) < 0.25, "Regen: Dunst kühl-grau")
	pruefe(absf((r["dunst_farbe"] as Color).get_luminance() - (r["himmel_horizont"] as Color).get_luminance()) < 0.1,
		"Regen: Dunst so hell wie der Horizont (keine harte Kante zwischen Meer und Himmel)")
	pruefe(r["saettigung"] < 1.0, "Regen: Farben gedämpft")
	pruefe(r["wolken_deckung"] >= 0.99, "Regen: Wolkendecke geschlossen")

	# Bedeckung aus dem Wetter
	var TL := load("res://szenen/welt/tageslicht.gd")
	pruefe(TL.bedeckung({}) == 0.0 and TL.bedeckung({"bewoelkung": 0.2, "niederschlag": 0.0, "nebel": 0.0}) == 0.0,
		"Bedeckung: klar ergibt 0")
	pruefe(TL.bedeckung({"bewoelkung": 0.9, "niederschlag": 0.6, "nebel": 0.0}) > 0.95, "Bedeckung: Landregen ergibt fast 1")
	var halb: float = TL.bedeckung({"bewoelkung": 0.65, "niederschlag": 0.0, "nebel": 0.0})
	pruefe(halb > 0.2 and halb < 0.8, "Bedeckung: bewölkt dazwischen (%.2f)" % halb)

	# Farbkurven: Schwarz und Weiß fest, Schatten kühler, Lichter wärmer, steigend
	var k := Stimmung.kurven(m["schatten_ton"], m["licht_ton"])
	var schw := k.get_pixel(0, 0)
	var weiss := k.get_pixel(255, 0)
	pruefe(schw.r < 0.001 and schw.b < 0.001 and weiss.r > 0.999 and weiss.b > 0.999, "Kurven: Schwarz und Weiß bleiben")
	var tief := k.get_pixel(85, 0)
	var hell := k.get_pixel(170, 0)
	pruefe(tief.b > tief.r and hell.r > hell.b, "Kurven: Schatten kühl, Lichter warm")
	var steigt := true
	for x in range(1, 256):
		for c in 3:
			if k.get_pixel(x, 0)[c] < k.get_pixel(x - 1, 0)[c]:
				steigt = false
	pruefe(steigt, "Kurven: jeder Kanal steigt (keine Umkehr)")

	# Im Baum: Tageslicht wendet die Werte an
	var wurzel := Node3D.new()
	wurzel.set_script(load("res://szenen/welt/region.gd"))
	wurzel.set("region_id", "drachenstein")
	var we := WorldEnvironment.new()
	we.environment = Environment.new()
	var himmel := ShaderMaterial.new()
	himmel.shader = load("res://szenen/welt/himmel.gdshader")
	we.environment.sky = Sky.new()
	we.environment.sky.sky_material = himmel
	wurzel.add_child(we)
	var sonne := DirectionalLight3D.new()
	sonne.set_script(TL)
	sonne.set("umgebung", we)
	wurzel.add_child(sonne)
	root.add_child(wurzel)
	var eden := root.get_node("Eden")
	var sz := root.get_node("Spielzeit")
	sz.process_mode = Node.PROCESS_MODE_DISABLED
	sz.minuten = 12 * 60.0
	eden.erzwinge("klar", 24.0)
	eden.hier = eden.zustand(Vector3.ZERO)   # sonst erst nach dem nächsten Takt von EDEN (0,1 s)
	for i in 5:
		await process_frame
	var env := we.environment
	pruefe(waerme(sonne.light_color) > 0.1 and waerme(env.ambient_light_color) < -0.2 and waerme(env.fog_light_color) < -0.2,
		"Im Spiel, Mittag klar: Sonne warm, Schatten und Dunst kühl")
	pruefe(env.adjustment_color_correction != null and (himmel.get_shader_parameter("himmel_oben") as Color).b > 0.5,
		"Im Spiel: Farbabstimmung und blauer Himmel gesetzt")
	# Himmel (L2): Sonne steht oben und ist sichtbar, keine Dämmerung, keine Sterne, Wolkenmenge von EDEN
	var sr: Vector3 = himmel.get_shader_parameter("sonne_richtung")
	pruefe(sr.y > 0.5 and (himmel.get_shader_parameter("sonne_farbe") as Vector3).length() > 0.5
		and float(himmel.get_shader_parameter("daemmerung")) < 0.01 and float(himmel.get_shader_parameter("nacht")) < 0.01,
		"Himmel mittags: Sonne hoch und sichtbar, keine Dämmerung, keine Sterne")
	pruefe(absf(float(himmel.get_shader_parameter("wolken_menge")) - float(eden.hier["bewoelkung"])) < 0.001
		and float(himmel.get_shader_parameter("bedeckt")) < 0.1, "Himmel klar: Wolkenmenge von EDEN, keine geschlossene Decke")
	var versatz_vorher: Vector2 = himmel.get_shader_parameter("wolken_versatz")
	for i in 10:
		await process_frame
	var wind: Vector3 = eden.hier["wind"]
	var zug := (himmel.get_shader_parameter("wolken_versatz") as Vector2) - versatz_vorher
	pruefe(wind.length() < 0.1 or zug.dot(Vector2(wind.x, wind.z)) > 0.0, "Wolken ziehen mit dem Wind (%s bei Wind %s)" % [zug, wind])
	# Abend: Sonne am Horizont, Dämmerung, später Nacht mit Sternen
	sz.minuten = 18 * 60.0 + 10.0
	for i in 3:
		await process_frame
	pruefe(float(himmel.get_shader_parameter("daemmerung")) > 0.6, "Himmel am Abend: Dämmerung (%.2f)" % float(himmel.get_shader_parameter("daemmerung")))
	sz.minuten = 23 * 60.0
	for i in 3:
		await process_frame
	pruefe(float(himmel.get_shader_parameter("nacht")) > 0.9 and (himmel.get_shader_parameter("sonne_farbe") as Vector3).length() < 0.01,
		"Himmel nachts: Sterne, keine Sonnenscheibe")
	sz.minuten = 12 * 60.0
	pruefe(sonne.light_specular > 0.9, "Im Spiel, klar: Glanzlichter der Sonne")
	eden.erzwinge("regen", 24.0)
	eden.hier = eden.zustand(Vector3.ZERO)
	for i in 5:
		await process_frame
	print("       Regen im Spiel: Bedeckung %.2f, Sonne %.2f, Glanz %.2f" % [
		TL.bedeckung(eden.hier), sonne.light_energy, sonne.light_specular])
	pruefe(sonne.light_specular < 0.2 and sonne.light_energy < 0.5, "Im Spiel, Regen: Sonne und Glanzlichter weg")
	pruefe(float(sonne.get("bedeckt")) > 0.9, "Im Spiel, Regen: Bedeckung für das Wasser gesetzt")
	pruefe(float(himmel.get_shader_parameter("bedeckt")) > 0.9, "Himmel im Regen: geschlossene Wolkendecke")
	pruefe(waerme(env.fog_light_color) < 0.0, "Im Spiel, Regen: Dunst nicht sandfarben")
	eden.erzwinge("", 0.0)
	wurzel.free()
	print("\nFehler: %d" % fehler)
	quit(1 if fehler > 0 else 0)
