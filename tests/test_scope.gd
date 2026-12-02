extends SceneTree
## SCOPE im Spiel (autoload/scope.gd, Engine-Klasse ScopeMessung): Messpunkte der Module je Bild (KINETIC, CIVITAS,
## EDEN …), eigene Messpunkte aus GDScript, die Messanzeige (F8) und der Vergleich zweier Messungen
## (werkzeuge/messen/vergleich.gd).
## Aufruf: godot --headless --path . --script res://tests/test_scope.gd

const Vergleich := preload("res://werkzeuge/messen/vergleich.gd")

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
	await process_frame
	var SC := root.get_node("Scope")
	pruefe(SC.aktiv and ClassDB.class_exists("ScopeMessung"), "Engine-Modul SCOPE geladen (ScopeMessung)")
	if not SC.aktiv:
		_ende()
		return
	SC.zuruecksetzen()

	# Module arbeiten lassen: ein Schuss (KINETIC im Physiktakt), ein Markttag (CIVITAS, mit Wetter aus EDEN)
	var welt := Node3D.new()
	root.add_child(welt)
	var k := StaticBody3D.new()
	var f := CollisionShape3D.new()
	f.shape = BoxShape3D.new()
	(f.shape as BoxShape3D).size = Vector3(10, 10, 1)
	k.add_child(f)
	welt.add_child(k)
	k.position = Vector3(0, 0, -30)
	root.get_node("Kinetic").ballistik.abfeuern(Vector3(0, 0, 0), Vector3(0, 0, -1), {}, [], null)
	root.get_node("Spielzeit").vorspulen(24.0)
	# eigener Messpunkt aus GDScript: 2 ms Arbeit
	var t: int = SC.beginne()
	var bis := Time.get_ticks_usec() + 2000
	while Time.get_ticks_usec() < bis:
		pass
	SC.ende("probe.gd", t)
	for i in 30:
		await physics_frame
	var b: Dictionary = SC.bericht()
	print("       Messpunkte: ", ", ".join(b.keys()))
	pruefe(b.has("bild") and int(b["bild"]["bilder"]) >= 20, "Jedes Bild abgeschlossen (%d Bilder)" % int(b.get("bild", {}).get("bilder", 0)))
	pruefe(b.has("kinetic") and float(b["kinetic"]["aufrufe"]) > 0.0, "KINETIC misst sich selbst (Flug der Kugel)")
	pruefe(b.has("civitas") and b.has("eden") and b.has("chronos"), "CIVITAS, EDEN und CHRONOS messen sich selbst (Markttag)")
	pruefe(b.has("probe.gd") and float(b["probe.gd"]["max_ms"]) >= 1.9 and float(b["probe.gd"]["max_ms"]) < 5.0,
		"Eigener Messpunkt aus GDScript: %.2f ms" % float(b.get("probe.gd", {}).get("max_ms", 0.0)))

	# Messanzeige: F8 blendet ein und aus
	var e := InputEventKey.new()
	e.physical_keycode = KEY_F8
	e.pressed = true
	Input.parse_input_event(e)
	await process_frame
	await process_frame
	pruefe(SC._anzeige != null and SC._anzeige.visible, "F8 blendet die Messanzeige ein")
	var text: String = SC.anzeige_text()
	pruefe(text.begins_with("SCOPE") and "kinetic" in text and "Mittel" in text, "Anzeige: Bild und Messpunkte\n" + text.substr(0, 300))
	Input.parse_input_event(e)
	await process_frame
	await process_frame
	pruefe(not SC._anzeige.visible, "F8 blendet sie wieder aus")

	# Vergleich zweier Messungen
	var alt := {"name": "alt", "messfahrt": {"fps_mittel": 100.0, "frame_ms": {"p50": 10.0, "p95": 14.0, "p99": 20.0}},
		"module": {"kinetic": {"mittel_ms": 0.50, "p95_ms": 0.9}, "pathfinder.suche": {"mittel_ms": 1.0, "p95_ms": 3.0}}}
	var neu := {"name": "neu", "messfahrt": {"fps_mittel": 110.0, "frame_ms": {"p50": 9.1, "p95": 13.9, "p99": 16.0}},
		"module": {"kinetic": {"mittel_ms": 0.80, "p95_ms": 1.2}, "pathfinder.suche": {"mittel_ms": 0.4, "p95_ms": 1.0}, "sonora": {"mittel_ms": 0.1, "p95_ms": 0.2}}}
	var zeilen: Array = Vergleich.zeilen(alt, neu)
	var urteil := func(name: String) -> String:
		for z: Dictionary in zeilen:
			if z["name"] == name:
				return z["urteil"]
		return "?"
	pruefe(urteil.call("Messfahrt: fps im Mittel") == "besser" and urteil.call("Messfahrt: Bild p50 (ms)") == "besser"
		and urteil.call("Messfahrt: Bild p95 (ms)") == "gleich" and urteil.call("Modul kinetic: Mittel (ms)") == "schlechter"
		and urteil.call("Modul pathfinder.suche: Mittel (ms)") == "besser" and urteil.call("Modul sonora: Mittel (ms)") == "neu",
		"Vergleich: besser, schlechter, gleich und neu richtig erkannt")
	var bericht: String = Vergleich.vergleiche(alt, neu)
	pruefe("Zusammen: 5 besser, 2 schlechter" in bericht, "Vergleich als Text:\n" + bericht.substr(0, 400))
	welt.queue_free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
