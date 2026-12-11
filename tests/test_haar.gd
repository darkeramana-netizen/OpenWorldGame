extends SceneTree
## Strähnenhaar (Engine-Klasse HaarStraenge, CLOTH Stufe 3; figur.gd): Menschen ohne Kopfbedeckung bekommen Haare aus
## gerechneten Leithaaren; die Leithaare behalten ihre Länge, folgen dem Kopf, fallen bei langem Haar und dringen nicht
## in den Kopf ein. Aufruf: godot --headless --path . --script res://tests/test_haar.gd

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


func figur(name_: String, w: int) -> Node3D:
	var f: Node3D = load("res://szenen/figuren/figur.gd").new()
	f.weiblich = w
	f.beruf = ""
	# Vorrat: den gewünschten Körper über den Namen treffen, ohne Kopfbedeckung (Frauen tragen meist Haube oder Tuch)
	var vorrat: Array = f.MENSCHEN_FRAUEN if w == 1 else f.MENSCHEN_MAENNER
	for v in 2000:
		if vorrat[absi(hash("p%d" % v)) % vorrat.size()] == name_:
			f._name_text = "p%d" % v
			if f._kopfbedeckung(w == 1) == "":
				break
	root.add_child(f)
	return f


func haar_von(f: Node3D) -> Node:
	var ende := Time.get_ticks_msec() + 30000
	while Time.get_ticks_msec() < ende:
		var h := f.find_child("Straehnen", true, false)
		if h != null:
			return h
		await process_frame
	return null


func _lauf() -> void:
	await process_frame
	OS.set_environment("HAAR_AN", "1")      # Strähnenhaar ist im Spiel noch abgeschaltet
	OS.set_environment("PERSONA_AUS", "1")  # die Leithaare gehören zu den festen Körpern (Baukasten: Schritt 3)
	pruefe(ClassDB.class_exists("HaarStraenge"), "Engine-Klasse HaarStraenge geladen")
	Figur.realistisch = true
	var mann := figur("mann_2", 0)
	var h: Node = await haar_von(mann)
	pruefe(h != null and int(h.leit_anzahl()) > 200, "Mann ohne Kopfbedeckung: Strähnenhaar (%d Leithaare)" % (int(h.leit_anzahl()) if h else 0))
	if h == null:
		_ende()
		return
	pruefe((h as MeshInstance3D).mesh != null and (h as MeshInstance3D).mesh.get_surface_count() == 1, "Gitter der sichtbaren Haare erzeugt")
	for i in 60:
		await process_frame
	pruefe(float(h.laengenfehler()) < 0.0005, "Leithaare behalten ihre Länge (%.2f mm)" % (float(h.laengenfehler()) * 1000.0))
	# Drehen: die Wurzeln folgen dem Kopf
	var vorher: PackedVector3Array = h.leithaare()
	mann.rotation.y += PI / 2
	for i in 30:
		await process_frame
	var nachher: PackedVector3Array = h.leithaare()
	var mitte_v := Vector3.ZERO
	var mitte_n := Vector3.ZERO
	for i in range(0, vorher.size(), 6):
		mitte_v += vorher[i]
		mitte_n += nachher[i]
	var n := float(vorher.size() / 6)
	var kopf := mann.global_position + Vector3(0, 1.6, 0)
	var dv := (mitte_v / n - kopf) * Vector3(1, 0, 1)
	var dn := (mitte_n / n - kopf) * Vector3(1, 0, 1)
	pruefe(dv.length() < 0.001 or absf(dv.normalized().dot(dn.normalized())) < 0.5 or dv.distance_to(dn) < 0.02,
		"Die Haare drehen mit dem Kopf (Wurzelmitte von %s nach %s)" % [str(dv.snapped(Vector3.ONE * 0.001)), str(dn.snapped(Vector3.ONE * 0.001))])
	# Langes Haar: fällt, bleibt außerhalb des Kopfes
	var frau := figur("frau_5", 1)
	var hf: Node = await haar_von(frau)
	pruefe(hf != null, "Frau mit langem Haar: Strähnenhaar")
	if hf != null:
		# erst wenn das Haar an seinem Platz in der Welt ist (im ersten Bild stehen die Leithaare noch im Raum des
		# Kopfknochens; unter Last kommt der Test sonst genau dann an)
		for i in 5:
			await process_frame
		var start: PackedVector3Array = hf.leithaare()
		for i in 120:
			await process_frame
		var jetzt: PackedVector3Array = hf.leithaare()
		# gegen die Wurzel des eigenen Haars gemessen (die Figur stellt sich auf, der Kopf bewegt sich mit)
		var bewegt := 0.0
		var p_: int = 12
		for i in jetzt.size():
			var w := (i / p_) * p_
			bewegt = maxf(bewegt, (jetzt[i] - jetzt[w]).distance_to(start[i] - start[w]))
		pruefe(float(hf.laengenfehler()) < 0.0005, "Langes Haar behält seine Länge (%.2f mm)" % (float(hf.laengenfehler()) * 1000.0))
		pruefe(bewegt < 0.25, "Langes Haar bleibt in Form (größte Bewegung %.1f cm in zwei Sekunden)" % (bewegt * 100.0))
	# Kopfbedeckung: keine Strähnen (stünden durch den Stoff)
	var wache: Node3D = load("res://szenen/figuren/figur.gd").new()
	wache.beruf = "wache"
	wache.weiblich = 0
	wache._name_text = "Wache Test"
	root.add_child(wache)
	for i in 90:
		await process_frame
	pruefe(wache.find_child("Straehnen", true, false) == null, "Unter dem Eisenhut keine Strähnen")
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
