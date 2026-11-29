extends SceneTree
## CLOTH im Spiel (Engine-Modul, Klasse Stoff): Fahnen und Banner aus der Nähe als echter Stoff im Wind aus EDEN
## (szenen/welt/fahnen_stoff.gd), Abstufung nach Entfernung, Figurenstoff mit Stoffart und Wind.
## Aufruf: godot --headless --path . --script res://tests/test_cloth.gd

const FahnenStoff := preload("res://szenen/welt/fahnen_stoff.gd")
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
	pruefe(ClassDB.class_exists("Stoff"), "Engine-Modul CLOTH geladen (Klasse Stoff)")
	if not ClassDB.class_exists("Stoff"):
		_ende()
		return
	var eden := root.get_node("Eden")
	eden.immer_klar = false
	eden.erzwinge("sturm", 24.0)
	var welt := Node3D.new()
	root.add_child(welt)
	var kamera := Camera3D.new()
	welt.add_child(kamera)
	kamera.current = true
	kamera.position = Vector3(0, 8, 25)
	kamera.look_at(Vector3(0, 6, 0))
	# eine Fahne am Mast (Gier 0) und ein Banner an einer Wand bei (6, 8, 0), Gier 180: die Wand liegt bei z = 0,
	# das Banner davor auf der Seite -z; der Sturm (aus West bis Südwest, nach +z) drückt es gegen die Wand
	var fs: Node3D = FahnenStoff.new()
	fs.set("fahnen", PackedFloat32Array([0, 0, 0, 0, 1.6, 3.8, 0, 6, 8, 0, 180, 1.6, 3.8, 1]))
	welt.add_child(fs)
	for i in 3:
		await process_frame
	var stoffe := fs.find_children("Stoff_*", "", false, false)
	pruefe(stoffe.size() == 2, "Aus der Nähe: beide Tücher als echter Stoff (%d)" % stoffe.size())
	if stoffe.size() < 2:
		_ende()
		return
	var fahne: Node = fs.get_node("Stoff_0")
	var banner: Node = fs.get_node("Stoff_1")
	pruefe(fahne.visible and banner.visible, "Echter Stoff sichtbar")
	for i in 90:
		await process_frame
	var wind: Vector3 = eden.wind(Vector3(0, 6, 0))
	var richtung := Vector3(wind.x, 0, wind.z).normalized()
	# freies Ende der Fahne: ab 40 % der Länge, gemittelt
	var orte: PackedVector3Array = fahne.call("orte")
	var mast_oben := Vector3(0, 3.8 * 0.9 + 1.6 + 2.0 - 0.25, 0)
	var ende := Vector3.ZERO
	var n := 0
	for p in orte:
		if Vector2(p.x, p.z).length() > 1.5:
			ende += p
			n += 1
	ende /= maxf(n, 1)
	var weg := (ende - mast_oben)
	pruefe(n > 0 and Vector2(weg.x, weg.z).normalized().dot(Vector2(richtung.x, richtung.z)) > 0.7,
		"Im Sturm weht die Fahne mit dem Wind (Richtung %.2f)" % Vector2(weg.x, weg.z).normalized().dot(Vector2(richtung.x, richtung.z)))
	var laenge_ok := true
	for p in orte:
		if p.distance_to(mast_oben) > 3.8 * 1.06 + 1.7:
			laenge_ok = false
	pruefe(laenge_ok, "Das Tuch reißt nicht aus (bleibt in Länge und Breite)")
	# Banner: Wand bei z = 0, Normale -z; kein Punkt dahinter, und der Wind drückt es wirklich an die Wand
	var hinter := 0
	var groesstes_z := -1e9
	for p in banner.call("orte"):
		if (p as Vector3).z > 0.001:
			hinter += 1
		groesstes_z = maxf(groesstes_z, (p as Vector3).z)
	pruefe(wind.z > 2.0 and hinter == 0 and groesstes_z > -0.05,
		"Banner liegt im Wind an der Wand an, nicht dahinter (%d Punkte dahinter, nächster %.3f m)" % [hinter, groesstes_z])
	pruefe(int(fahne.get("stufe")) <= 1, "Abstufung nah: volle oder halbe Rate (%d)" % int(fahne.get("stufe")))
	# weit weg: zurück zum Shader-Tuch
	kamera.position = Vector3(0, 8, 400)
	for i in 30:
		await process_frame
	pruefe(not fahne.visible and not banner.visible and not bool(fahne.get("selbst_rechnen")),
		"Aus der Ferne: kein echter Stoff, keine Rechnung")
	# Stoffarten im Modul
	var s: Object = ClassDB.instantiate("Stoff")
	s.call("stoffart_setzen", "leder")
	var leder_druck: float = s.get("luft_druck")
	s.call("stoffart_setzen", "fahnentuch")
	pruefe(float(s.get("luft_druck")) > leder_druck and leder_druck > 0.0, "Stoffarten: Fahnentuch fängt mehr Wind als Leder")
	s.free()
	welt.queue_free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
