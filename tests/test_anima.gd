extends SceneTree
## ANIMA und PATHFINDER im Spiel (autoload/anima.gd): Laufkarte aus der Physik vermessen (Boden, Mauer mit Durchgang,
## überdachter Stand, Treppe auf eine Bühne), Wege, Unterstand; Leute stellen sich bei Regen unter, die Wache bleibt;
## nach einem Schuss flieht die Bürgerin auf einem Weg, der nicht durch die Mauer führt.
## Aufruf: godot --headless --path . --script res://tests/test_anima.gd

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


func kasten(welt: Node3D, mitte: Vector3, groesse: Vector3) -> void:
	var k := StaticBody3D.new()
	var f := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = groesse
	f.shape = b
	k.add_child(f)
	welt.add_child(k)
	k.position = mitte


## Mauer bei x = 10 (z −10 bis 25), Wege um beide Enden; überdachter Stand (x 20–24, z 0–4, Dach auf 3 m);
## Treppe (x 30–35, Stufen von 0,25 m) auf eine Bühne (x 35–40) auf 2,5 m
func baue(welt: Node3D) -> void:
	kasten(welt, Vector3(20, -0.5, 20), Vector3(80, 1, 80))           # Boden (Oberkante 0)
	kasten(welt, Vector3(10.25, 1.5, 7.5), Vector3(0.5, 3, 35))       # Mauer z −10 … 25
	kasten(welt, Vector3(22, 3.1, 2), Vector3(4, 0.2, 4))              # Dach
	for i in 10:
		kasten(welt, Vector3(30.25 + i * 0.5, 0.125 + i * 0.125, 15), Vector3(0.5, 0.25 + i * 0.25, 3))
	kasten(welt, Vector3(37.5, 1.25, 15), Vector3(5, 2.5, 3))          # Bühne, Oberkante 2,5 m


func _lauf() -> void:
	await process_frame
	var A := root.get_node("Anima")
	pruefe(A.aktiv, "Engine-Module ANIMA und PATHFINDER geladen")
	if not A.aktiv:
		_ende()
		return
	var welt := Node3D.new()
	root.add_child(welt)
	baue(welt)
	var kamera := Camera3D.new()
	welt.add_child(kamera)
	kamera.position = Vector3(15, 30, 15)
	kamera.current = true
	for i in 3:
		await physics_frame
	var W: Node = A.wegnetz
	var t0 := Time.get_ticks_msec()
	W.sofort(Vector3(15, 0, 15), 40.0)
	var st: Dictionary = W.statistik()
	print("       Laufkarte: %d Kacheln, %d Strahlen in %d ms" % [st["kacheln"], st["strahlen"], Time.get_ticks_msec() - t0])
	pruefe(W.bereit(Vector3(15, 0, 15), 40.0), "Laufkarte um den Ort vermessen")
	pruefe(W.begehbar(Vector3(5, 0, 5)) and not W.begehbar(Vector3(10.25, 0, 5)), "Boden begehbar, in der Mauer nicht")
	pruefe(W.gedeckt(Vector3(22, 0, 2)) and not W.gedeckt(Vector3(15, 0, 15)), "Unter dem Dach gedeckt, im Freien nicht")
	# Zwischenspeicher: Kachel speichern, entfernen und wieder laden ergibt dieselben Flächen
	var daten: PackedByteArray = W.kachel_daten(0, 0)
	var vorher_fl: Array = W.flaechen(Vector3(22, 0, 2))
	pruefe(not daten.is_empty() and W.kachel_laden(0, 0, daten) and W.flaechen(Vector3(22, 0, 2)) == vorher_fl,
		"Kachel speichern und laden: dieselben Flächen (%d Bytes)" % daten.size())
	pruefe(not W.kachel_laden(0, 0, daten.slice(0, daten.size() - 3)), "Beschädigte Kacheldaten werden abgelehnt")
	var weg: PackedVector3Array = W.suche(Vector3(5, 0, 5), Vector3(15, 0, 5))
	var durch := false
	var vorher := Vector3(5, 0, 5)
	for p in weg:
		for i in 21:
			var q := vorher.lerp(p, i / 20.0)
			if q.x > 9.9 and q.x < 10.6 and q.z > -10.0 and q.z < 25.0:
				durch = true
		vorher = p
	pruefe(not weg.is_empty() and not durch, "Weg um das Ende der Mauer herum (%d Punkte)" % weg.size())
	if durch:
		print("       Weg: ", weg)
	var hoch: PackedVector3Array = W.suche(Vector3(25, 0, 15), Vector3(38, 2.5, 15))
	pruefe(not hoch.is_empty() and absf(hoch[hoch.size() - 1].y - 2.5) < 0.1, "Über die Treppe auf die Bühne")
	var dach: Vector3 = W.unterstand(Vector3(15, 0, 6), 30.0)
	pruefe(dach != Vector3.INF and dach.x > 20.0 and dach.x < 24.0 and dach.z < 4.0, "Nächster Unterstand: unter dem Dach")

	# Leute: Bürgerin und Wache im Freien, dann Regen
	var szene: PackedScene = load("res://szenen/figuren/person.tscn")
	var buergerin: Node3D = szene.instantiate()
	buergerin.anzeige_name = "Bürgerin Anna Probe"
	welt.add_child(buergerin)
	buergerin.global_position = Vector3(16, 0, 8)
	var wache: Node3D = szene.instantiate()
	wache.anzeige_name = "Wache Probe Vier"
	welt.add_child(wache)
	wache.global_position = Vector3(17, 0, 9)
	for i in 10:
		await process_frame
	var E := root.get_node("Eden")
	E.immer_klar = false
	E.erzwinge("regen", 6.0)
	var bis := Time.get_ticks_msec() + 15000
	while Time.get_ticks_msec() < bis and not W.gedeckt(buergerin.global_position):
		await process_frame
	pruefe(W.gedeckt(buergerin.global_position), "Bei Regen stellt sich die Bürgerin unter (%.1f, %.1f)" % [buergerin.global_position.x, buergerin.global_position.z])
	pruefe(wache.global_position.distance_to(Vector3(17, 0, 9)) < 0.5, "Die Wache bleibt auf dem Posten")
	E.erzwinge("", 0.0)
	E.immer_klar = true
	# Leib (PERSONA Stufe 4): Die Leute melden Kleidung, Last und Tempo, EDEN Temperatur und Wind; ANIMA gibt Müdigkeit,
	# Kälte, Eile und Gegenüber zurück, und die Figur übernimmt sie geglättet
	var zw: Dictionary = A.leiter.zustand(wache.get_instance_id())
	pruefe(zw.has("muedigkeit") and zw.has("kaelte") and zw.has("eile") and zw.has("gegenueber")
		and wache.get_node("Figur").zustand().has("kaelte"),
		"ANIMA kennt den Leib der Wache (müde %.2f, kalt %.2f)" % [float(zw.get("muedigkeit", -1)), float(zw.get("kaelte", -1))])
	var id := buergerin.get_instance_id()
	A.leiter.koerper(id, {"temperatur": -6.0, "wind": 6.0, "kleidung": 0.2, "tempo": 0.0})
	A.leiter.wetter(id, 0.0, true)
	for i in 20:
		A.leiter.denken(A.jetzt() + 30.0 * (i + 1), Vector3(16, 0, 8))
	var kalt := float(A.leiter.zustand(id)["kaelte"])
	pruefe(kalt > 0.8, "Im Frost bei Wind friert die Bürgerin nach einer Weile (%.2f)" % kalt)
	pruefe(A.tagesmuede_um(2.0) > 0.7 and A.tagesmuede_um(12.0) == 0.0 and A.tagesmuede_um(22.5) > 0.4,
		"Müdigkeit aus der Tageszeit: nachts müde, mittags wach, spät abends müde")

	# Schuss auf der anderen Seite der Bürgerin: sie flieht, ohne durch die Mauer zu gehen
	var b2: Node3D = szene.instantiate()
	b2.anzeige_name = "Bürger Hans Probe"
	welt.add_child(b2)
	b2.global_position = Vector3(13, 0, 5)
	for i in 10:
		await process_frame
	var spur: Array[Vector3] = []
	b2.hoere_laerm(Vector3(18, 0, 5), "schuss")
	var eile := 0.0
	for i in 240:
		await physics_frame
		spur.append(b2.global_position)
		eile = maxf(eile, float(A.leiter.zustand(b2.get_instance_id()).get("eile", 0.0)))
	var ging_durch := false
	for p in spur:
		if p.x > 9.9 and p.x < 10.6 and p.z > -10.0 and p.z < 25.0:
			ging_durch = true
	pruefe(b2.global_position.distance_to(Vector3(18, 0, 5)) > 9.0 and not ging_durch,
		"Nach dem Schuss flieht der Bürger auf einem echten Weg (%.1f m entfernt, nicht durch die Mauer)" % b2.global_position.distance_to(Vector3(18, 0, 5)))
	pruefe(eile > 0.7, "Wer flieht, eilt (Eile %.2f)" % eile)
	welt.queue_free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
