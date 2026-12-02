extends SceneTree
## LUMEN im Spiel (autoload/lumen.gd, Engine-Klasse LumenRegie): Lichtarten, Flackern nur in der Nähe, Ausblenden in
## der Ferne, Schatten-Budget je Grafikstufe mit Spielraum, Rückgabe der Grundwerte, Kosten je Bild.
## Aufruf: godot --headless --path . --script res://tests/test_lumen.gd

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


func licht(welt: Node3D, p: Vector3, farbe: Color, energie := 1.0, schatten := false) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.position = p
	l.light_color = farbe
	l.light_energy = energie
	l.omni_range = 8.0
	l.shadow_enabled = schatten
	welt.add_child(l)
	return l


func bilder(n: int) -> void:
	for i in n:
		await process_frame


func _lauf() -> void:
	await process_frame
	var L := root.get_node("Lumen")
	pruefe(L.aktiv and ClassDB.class_exists("LumenRegie"), "Engine-Modul LUMEN geladen (LumenRegie)")
	if not L.aktiv:
		_ende()
		return
	var R: Node = L.regie
	var WARM := Color(1.0, 0.8, 0.55)

	# Arten
	var probe := OmniLight3D.new()
	probe.light_color = WARM
	var a_kerze: int = L.art_von(probe)
	probe.light_color = Color(1.0, 0.6, 0.3)
	var a_kamin: int = L.art_von(probe)
	probe.light_color = Color(0.7, 0.8, 1.0)
	var a_kalt: int = L.art_von(probe)
	probe.set_meta("flackern", true)
	var a_unterwelt: int = L.art_von(probe)
	probe.set_meta("lumen_art", "laterne")
	var a_meta: int = L.art_von(probe)
	probe.free()
	pruefe(a_kerze == 1 and a_kamin == 3 and a_kalt == 0 and a_unterwelt == 2 and a_meta == 4,
		"Arten: warm Kerze, rot Kamin, kalt still, Unterwelt Fackel, Meta geht vor (%d %d %d %d %d)" % [a_kerze, a_kamin, a_kalt, a_unterwelt, a_meta])

	# Kleine Welt: Kamera am Ursprung, Lampen entlang x
	var welt := Node3D.new()
	root.add_child(welt)
	var kamera := Camera3D.new()
	welt.add_child(kamera)
	kamera.current = true
	var reihe: Array[OmniLight3D] = []
	for i in 6:
		reihe.append(licht(welt, Vector3(3.0 + i * 5.0, 2.0, 0.0), WARM, 1.0, i == 4))
	var kalt := licht(welt, Vector3(0, 3, 4), Color(0.7, 0.8, 1.0), 0.5)
	var fern := licht(welt, Vector3(0, 2, 90), WARM, 1.0)
	var eigen := licht(welt, Vector3(0, 2, -6), WARM, 1.0)
	eigen.distance_fade_enabled = true
	eigen.distance_fade_begin = 28.0
	var fackel := licht(welt, Vector3(-3, 2, 0), Color(1.0, 0.65, 0.35), 1.2)
	fackel.set_meta("lumen_art", "fackel")
	var vorher := int(R.anzahl())
	await bilder(3)
	pruefe(int(R.anzahl()) - vorher == 10, "Alle neuen Lichter gemeldet (%d)" % (int(R.anzahl()) - vorher))

	# Flackern: nahe Flammen ändern sich, kalte und ferne nicht
	var e_nah: Array[float] = []
	var e_fackel: Array[float] = []
	var e_kalt: Array[float] = []
	var e_fern: Array[float] = []
	var farben := {}
	for i in 40:
		await process_frame
		R.schritt(kamera.global_position, 1.0 / 30.0)
		e_nah.append(reihe[0].light_energy)
		e_fackel.append(fackel.light_energy)
		e_kalt.append(kalt.light_energy)
		e_fern.append(fern.light_energy)
		farben[fackel.light_color] = true
	var spanne := func(a: Array[float]) -> float: return a.max() - a.min()
	pruefe(spanne.call(e_nah) > 0.01 and absf((e_nah.reduce(func(s, x): return s + x, 0.0) / 40.0) - 1.0) < 0.06,
		"Kerze nahe der Kamera flackert um ihren Grundwert (Spanne %.3f)" % spanne.call(e_nah))
	pruefe(spanne.call(e_fackel) > spanne.call(e_nah), "Fackel flackert stärker (Spanne %.3f)" % spanne.call(e_fackel))
	pruefe(farben.size() > 5, "Die Farbe der Flamme wandert mit (%d Töne)" % farben.size())
	pruefe(spanne.call(e_kalt) == 0.0 and spanne.call(e_fern) == 0.0 and fern.light_energy == 1.0,
		"Kaltes Licht und ferne Flamme (90 m) stehen still")

	# Ausblenden
	pruefe(reihe[0].distance_fade_enabled and reihe[0].distance_fade_begin >= 40.0, "Lampen werden in der Ferne ausgeblendet (ab %.0f m)" % reihe[0].distance_fade_begin)
	pruefe(eigen.distance_fade_begin == 28.0, "Eigene Einstellung bleibt (Fachwerkhäuser 28 m)")

	# Schatten-Budget
	R.schatten = 2
	R.schritt(kamera.global_position, 0.3)
	var werfer := func() -> Array:
		var w := []
		for l: Light3D in welt.get_children().filter(func(n): return n is Light3D):
			if l.shadow_enabled:
				w.append(l)
		return w
	var w2: Array = werfer.call()
	pruefe(w2.size() == 2 and int(R.werfen()) == 2, "Budget 2: genau zwei Lichter werfen Schatten (%d)" % w2.size())
	pruefe(fackel in w2 and reihe[0] in w2, "Die nächsten werfen sie (Fackel und erste Lampe)")
	R.schatten = 0
	R.schritt(kamera.global_position, 0.3)
	pruefe((werfer.call() as Array).is_empty(), "Budget 0 (Niedrig): keine Schatten")
	R.schatten = 1
	kamera.position = Vector3(20.5, 2, 0)                          # zwischen Lampe 3 (18 m) und 4 (23 m, gebaut mit Schatten)
	R.schritt(kamera.global_position, 0.3)
	var w1: Array = werfer.call()
	pruefe(w1 == [reihe[4]], "Das Licht, das das Bauskript mit Schatten anlegt, geht vor")
	kamera.position = Vector3(20.0, 2, 0)                          # ohne Vorsprung wäre Lampe 3 schon vorn
	R.schritt(kamera.global_position, 0.3)
	pruefe(werfer.call() == [reihe[4]], "Kamera etwas weiter: die Auswahl bleibt (Spielraum)")
	kamera.position = Vector3(18.0, 2, 0)
	R.schritt(kamera.global_position, 0.3)
	pruefe(werfer.call() == [reihe[3]], "Direkt unter der Nachbarlampe: Wechsel")
	# Grafikstufe stellt das Budget
	var G := root.get_node("Grafik")
	var stufe_vorher: int = G.stufe
	G.setze(3)
	pruefe(int(R.schatten) == 8, "Episch: acht Lichter mit Schatten")
	G.setze(0)
	pruefe(int(R.schatten) == 0, "Niedrig: keine")
	G.setze(stufe_vorher)

	# Rückgabe: ohne LUMEN wieder die Grundwerte
	kamera.position = Vector3.ZERO
	R.schritt(kamera.global_position, 0.1)
	R.vergiss(fackel)
	pruefe(is_equal_approx(fackel.light_energy, 1.2) and fackel.light_color == Color(1.0, 0.65, 0.35), "Vergessen: Grundhelligkeit und Farbe zurück")
	R.flackern_an = false
	R.schritt(kamera.global_position, 0.1)
	pruefe(reihe[0].light_energy == 1.0, "Flackern aus: alle auf dem Grundwert")
	R.flackern_an = true

	# Kosten: 400 Lampen
	var viele := Node3D.new()
	welt.add_child(viele)
	for i in 400:
		licht(viele, Vector3(randf_range(-150, 150), 2, randf_range(-150, 150)), WARM)
	await bilder(2)
	R.schatten = 4
	var t := Time.get_ticks_usec()
	for i in 20:
		R.schritt(Vector3(0, 2, 0), 0.3)
	var ms := float(Time.get_ticks_usec() - t) / 20000.0
	pruefe(ms < 1.0, "400 Lampen mit Schattenwahl: %.3f ms je Bild" % ms)
	welt.queue_free()
	await bilder(2)
	R.schritt(Vector3.ZERO, 0.1)
	pruefe(int(R.anzahl()) == vorher, "Gelöschte Lichter fallen heraus")
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
