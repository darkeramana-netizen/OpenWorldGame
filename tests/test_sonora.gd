extends SceneTree
## SONORA im Spiel (autoload/klang.gd, Engine-Klasse SonoraHoerer): Hall nach dem Raum (freies Feld, steinerner Saal,
## getäfelte Kammer), Geräusche hinter einer Mauer leiser und dumpfer, ferne Geräusche mit der Laufzeit des Schalls.
## Aufruf: godot --headless --path . --script res://tests/test_sonora.gd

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


func kasten(welt: Node3D, name_: String, mitte: Vector3, groesse: Vector3) -> void:
	var k := StaticBody3D.new()
	k.name = name_
	var f := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = groesse
	f.shape = b
	k.add_child(f)
	welt.add_child(k)
	k.position = mitte


## Hohler Raum (Wände 1 m dick) um die Mitte m, innen b × h × t
func raum(welt: Node3D, name_: String, m: Vector3, b: float, h: float, t: float) -> void:
	kasten(welt, name_ + "Boden", m + Vector3(0, -0.5, 0), Vector3(b + 2, 1, t + 2))
	kasten(welt, name_ + "Decke", m + Vector3(0, h + 0.5, 0), Vector3(b + 2, 1, t + 2))
	kasten(welt, name_ + "WandW", m + Vector3(-b / 2 - 0.5, h / 2, 0), Vector3(1, h, t + 2))
	kasten(welt, name_ + "WandO", m + Vector3(b / 2 + 0.5, h / 2, 0), Vector3(1, h, t + 2))
	kasten(welt, name_ + "WandN", m + Vector3(0, h / 2, -t / 2 - 0.5), Vector3(b, h, 1))
	kasten(welt, name_ + "WandS", m + Vector3(0, h / 2, t / 2 + 0.5), Vector3(b, h, 1))


func _lauf() -> void:
	await process_frame
	var K := root.get_node("Klang")
	var H: Node3D = K.hoerer
	pruefe(H != null and ClassDB.class_exists("SonoraHoerer"), "Engine-Modul SONORA geladen (SonoraHoerer)")
	if H == null:
		_ende()
		return
	pruefe(AudioServer.get_bus_index("Verdeckt_Leicht") >= 0 and AudioServer.get_bus_index("Verdeckt_Stark") >= 0, "Gedämpfte Busse angelegt")
	var welt := Node3D.new()
	root.add_child(welt)
	kasten(welt, "Gelaende", Vector3(0, -0.5, 0), Vector3(400, 1, 400))
	raum(welt, "Saal", Vector3(100, 0, 0), 24, 9, 14)                 # steinerner Saal
	raum(welt, "HolzKammer", Vector3(-100, 0, 0), 5, 2.6, 4)            # getäfelte Kammer
	kasten(welt, "Mauer", Vector3(0, 3, -10), Vector3(20, 6, 1.2))      # Mauer im Feld
	for i in 3:
		await physics_frame

	# Hall nach dem Raum
	var messe := func(ort: Vector3) -> Dictionary:
		H.global_position = ort
		H.sofort()
		return H.raum()
	var feld: Dictionary = messe.call(Vector3(0, 1.7, 30))
	var saal: Dictionary = messe.call(Vector3(100, 1.7, 0))
	var nass_saal: float = K._hall.wet
	var kammer: Dictionary = messe.call(Vector3(-100, 1.7, 0))
	print("       Nachhall: Feld %.2f s (Anteil %.2f), Saal %.2f s (Anteil %.2f), Kammer %.2f s (Anteil %.2f)" % [feld["nachhall"],
		feld["anteil"], saal["nachhall"], saal["anteil"], kammer["nachhall"], kammer["anteil"]])
	pruefe(float(feld["anteil"]) < 0.05, "Freies Feld: kein Hall")
	pruefe(float(saal["nachhall"]) > 1.5 and float(saal["anteil"]) > 0.2 and nass_saal > 0.2, "Steinerner Saal: langer Nachhall, Hall am Bus (%.2f)" % nass_saal)
	pruefe(float(kammer["nachhall"]) < float(saal["nachhall"]) * 0.5 and float(kammer["daempfung"]) > float(saal["daempfung"]),
		"Getäfelte Kammer: kurz und gedämpft (Holz)")

	# Verdeckung: hinter der Mauer leiser und dumpf, im Freien unverändert
	H.global_position = Vector3(0, 1.7, 0)
	H.sofort()
	K.spiele("tuer_auf", Vector3(0, 1.0, -18), 0.0, 40.0, 1.0, false)
	var hinter: AudioStreamPlayer3D = K._pool[(K._naechster - 1 + K.POOL) % K.POOL]
	K.spiele("tuer_auf", Vector3(8, 1.0, 6), 0.0, 40.0, 1.0, false)
	var frei: AudioStreamPlayer3D = K._pool[(K._naechster - 1 + K.POOL) % K.POOL]
	print("       hinter der Mauer: %.1f dB auf %s, frei: %.1f dB auf %s" % [hinter.volume_db, hinter.bus, frei.volume_db, frei.bus])
	pruefe(hinter.volume_db < -8.0 and hinter.volume_db >= -21.0 and String(hinter.bus) != "Geraeusche",
		"Hinter einer frei stehenden Mauer: leiser und dumpfer, aber über die Krone gebeugt noch zu hören")
	pruefe(absf(frei.volume_db) < 0.5 and String(frei.bus) == "Geraeusche", "Im Freien: unverändert")
	var v: Dictionary = H.verdeckung_bei(Vector3(-100, 1.5, 0))
	pruefe(float(v["daempfung_db"]) < hinter.volume_db, "Geschlossene Kammer von außen: stärker gedämpft (%.1f dB, Tiefpass %.0f Hz)" % [v["daempfung_db"], v["tiefpass_hz"]])

	# Laufzeit des Schalls: ein Schuss in 300 m
	H.temperatur = 15.0
	var vorher: int = K._verzoegert.size()
	K.spiele("schuss", Vector3(0, 1.0, 300), 6.0, 400.0)
	pruefe(K._verzoegert.size() == vorher + 1 and absf(float(K._verzoegert[-1][0]) - 0.882) < 0.02,
		"Schuss in 300 m kommt %.2f s später" % float(K._verzoegert[-1][0]))
	K._laufzeit(1.0)
	pruefe(K._verzoegert.size() == vorher, "Nach der Laufzeit erklingt er")
	welt.queue_free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
