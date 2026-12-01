extends SceneTree
## KINETIC im Spiel (autoload/kinetic.gd, Engine-Klasse KineticBallistik): Musketenkugel gegen eine Scheibe in 100 m
## (Flugzeit, Fall, Restenergie), Wind, der Schütze trifft sich nicht selbst, Trefferquote eines hastigen Schützen
## auf einen Mann in 10 und 25 m.
## Aufruf: godot --headless --path . --script res://tests/test_kinetic.gd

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


func kasten(welt: Node3D, mitte: Vector3, groesse: Vector3) -> StaticBody3D:
	var k := StaticBody3D.new()
	var f := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = groesse
	f.shape = b
	k.add_child(f)
	welt.add_child(k)
	k.position = mitte
	return k


var _treffer := []


func _merke(id: int, ziel: Object, ort: Vector3, _n: Vector3, _v: Vector3, energie: float, _d: Variant) -> void:
	_treffer.append({"id": id, "ziel": ziel, "ort": ort, "energie": energie, "bild": Engine.get_physics_frames()})


func _lauf() -> void:
	await process_frame
	var K := root.get_node("Kinetic")
	pruefe(K.aktiv and ClassDB.class_exists("KineticBallistik"), "Engine-Modul KINETIC geladen (KineticBallistik)")
	if not K.aktiv:
		_ende()
		return
	var B: Node3D = K.ballistik
	B.wind = Vector3.ZERO
	B.temperatur = 15.0
	B.getroffen.connect(_merke)
	var welt := Node3D.new()
	root.add_child(welt)
	var scheibe := kasten(welt, Vector3(0, 1.5, -100.5), Vector3(20, 6, 1))   # Vorderseite bei z = −100
	for i in 3:
		await physics_frame

	# Flugbahn ohne Welt: Fall auf 100 m
	var bahn: PackedVector3Array = B.flugbahn(Vector3(0, 1.5, 0), Vector3(0, 0, -1), {}, 0.5, 1.0 / 240.0)
	var fall := NAN
	for i in range(1, bahn.size()):
		if bahn[i].z <= -100.0:
			fall = 1.5 - bahn[i].y
			break
	pruefe(fall > 0.3 and fall < 0.45, "Flugbahn: auf 100 m fällt die Kugel %.2f m" % fall)

	# Schuss auf die Scheibe in 100 m: ohne Streuung
	var start := Engine.get_physics_frames()
	var id: int = B.abfeuern(Vector3(0, 1.5, 0), Vector3(0, 0, -1), {"streuung": 0.0}, [], null)
	for i in 60:
		await physics_frame
		if not _treffer.is_empty():
			break
	pruefe(_treffer.size() == 1 and _treffer[0]["id"] == id and _treffer[0]["ziel"] == scheibe, "Die Kugel trifft die Scheibe in 100 m")
	if _treffer.size() == 1:
		var t: Dictionary = _treffer[0]
		var flug := float(t["bild"] - start) / Engine.physics_ticks_per_second
		pruefe(flug > 0.25 and flug < 0.36, "Treffer nach der Flugzeit (%.2f s), nicht sofort" % flug)
		pruefe(absf(1.5 - (t["ort"] as Vector3).y - fall) < 0.02, "Einschlag %.2f m unter dem Haltepunkt" % (1.5 - (t["ort"] as Vector3).y))
		pruefe(float(t["energie"]) > 1150.0 and float(t["energie"]) < 1500.0, "Restenergie %.0f J (an der Mündung 2805 J)" % t["energie"])
	# Seitenwind 6 m/s von links
	_treffer.clear()
	B.wind = Vector3(6, 0, 0)
	B.abfeuern(Vector3(0, 1.5, 0), Vector3(0, 0, -1), {"streuung": 0.0}, [], null)
	for i in 60:
		await physics_frame
		if not _treffer.is_empty():
			break
	B.wind = Vector3.ZERO
	pruefe(_treffer.size() == 1 and (_treffer[0]["ort"] as Vector3).x > 0.1, "Seitenwind versetzt die Kugel (%.2f m)" % ((_treffer[0]["ort"] as Vector3).x if _treffer.size() == 1 else NAN))

	# Der Schütze trifft sich nicht selbst (Start in seinem Körper)
	_treffer.clear()
	var schuetze := kasten(welt, Vector3(30, 1, 0), Vector3(1, 2, 1))
	var wand := kasten(welt, Vector3(30, 1.5, -20.5), Vector3(4, 4, 1))
	await physics_frame
	B.abfeuern(Vector3(30, 1.5, 0), Vector3(0, 0, -1), {"streuung": 0.0}, [schuetze.get_rid()], null)
	for i in 30:
		await physics_frame
	pruefe(_treffer.size() == 1 and _treffer[0]["ziel"] == wand, "Der Schütze trifft sich nicht selbst")

	# Ein hastiger Schütze (Zielfehler wie die Gesetzlosen) auf einen Mann (0,6 × 1,8 m) in 10 und 25 m
	scheibe.queue_free()
	var quote := {}
	for weite in [10.0, 25.0]:
		var mann := kasten(welt, Vector3(100, 0.9, -weite), Vector3(0.6, 1.8, 0.3))
		var fang := kasten(welt, Vector3(100, 1, -weite - 5.0), Vector3(30, 30, 1))      # Fangwand dahinter
		await physics_frame
		var getroffen := [0, 0]
		for i in 200:
			K.schiessen(Vector3(100, 1.45, 0), Vector3(100, 1.25, -weite) - Vector3(100, 1.45, 0), "muskete", null, 1, 0.03,
				func(ziel: Object, _o: Vector3, _e: float) -> void:
					getroffen[1] += 1
					if ziel == mann:
						getroffen[0] += 1)
		for i in 40:
			await physics_frame
		quote[weite] = float(getroffen[0]) / maxf(float(getroffen[1]), 1.0)
		print("       %.0f m: %d von %d Kugeln treffen" % [weite, getroffen[0], getroffen[1]])
		mann.queue_free()
		fang.queue_free()
	pruefe(quote[10.0] > 0.45 and quote[10.0] < 0.85 and quote[25.0] > 0.1 and quote[25.0] < quote[10.0] - 0.15,
		"Trefferquote auf einen Mann: 10 m %.0f %%, 25 m %.0f %%" % [quote[10.0] * 100.0, quote[25.0] * 100.0])
	pruefe(is_equal_approx(K.wirkung(3000.0), 1.0) and K.wirkung(750.0) < 0.6, "Wirkung nach Restenergie")
	welt.queue_free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
