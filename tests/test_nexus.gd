extends SceneTree
## NEXUS im Spiel (autoload/nexus.gd, Engine-Klasse NexusWelt): Ziel des Spielers nach Blick und Sicht (nicht durch
## Wände), Türen öffnen für gehende Leute über die Nähe-Abfrage, Leute stellen sich bei Regen verteilt unter ein Dach.
## Aufruf: godot --headless --path . --script res://tests/test_nexus.gd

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


func ding(welt: Node3D, ort: Vector3, name_: String) -> Node3D:
	var d := Node3D.new()
	d.name = name_
	welt.add_child(d)
	d.global_position = ort
	d.add_to_group("interagierbar")
	return d


func _lauf() -> void:
	await process_frame
	var N := root.get_node("Nexus")
	pruefe(N.aktiv and ClassDB.class_exists("NexusWelt"), "Engine-Modul NEXUS geladen (NexusWelt)")
	if not N.aktiv:
		_ende()
		return
	var welt := Node3D.new()
	root.add_child(welt)
	kasten(welt, Vector3(0, -0.5, 0), Vector3(200, 1, 200))

	# --- Ziel des Spielers: ein Körper am Ursprung, Blick nach −z ---
	var spieler := CharacterBody3D.new()
	var form := CollisionShape3D.new()
	form.shape = CapsuleShape3D.new()
	form.position.y = 0.9
	spieler.add_child(form)
	welt.add_child(spieler)
	spieler.global_position = Vector3(0, 0, 0)
	var vorn := ding(welt, Vector3(0, 0, -2.5), "Vorn")
	var seite := ding(welt, Vector3(1.6, 0, 0.2), "Seite")
	var hinter_wand := ding(welt, Vector3(-1.2, 0, -1.2), "HinterWand")
	kasten(welt, Vector3(-0.75, 1.5, -0.75), Vector3(0.2, 3, 1.4)).rotation.y = deg_to_rad(45.0)   # Wand schräg davor
	for i in 3:
		await physics_frame
	N.welt.abgleichen()
	pruefe(N.ziel_fuer(spieler, Vector3(0, 0, -1), 3.0) == vorn, "Blick nach vorn: das Ding vorn (nicht das nähere seitlich)")
	pruefe(N.ziel_fuer(spieler, Vector3(1, 0, 0), 3.0) == seite, "Blick nach rechts: das Ding rechts")
	var links: Node3D = N.ziel_fuer(spieler, Vector3(-1, 0, -1).normalized(), 3.0)
	pruefe(links != hinter_wand, "Nicht durch die Wand: %s" % [links.name if links != null else "nichts"])
	vorn.remove_from_group("interagierbar")
	seite.remove_from_group("interagierbar")
	N.welt.abgleichen()
	pruefe(N.ziel_fuer(spieler, Vector3(0, 0, 1), 3.0) == null, "Nur ein Ding hinter der Wand: kein Ziel")
	hinter_wand.remove_from_group("interagierbar")
	var hinten := ding(welt, Vector3(0, 0, 2.0), "Hinten")
	N.welt.abgleichen()
	pruefe(N.ziel_fuer(spieler, Vector3(0, 0, -1), 3.0) == hinten, "Schaut man auf nichts: das Nächste, das man sehen kann")
	hinten.remove_from_group("interagierbar")

	# --- Tür: öffnet für eine gehende Person (Nähe-Abfrage über NEXUS) ---
	var tuer: Node3D = Fluegel.new()
	tuer.regel = "tuer"
	welt.add_child(tuer)
	tuer.global_position = Vector3(30, 0, 0)
	var szene: PackedScene = load("res://szenen/figuren/person.tscn")
	var gast: Node3D = szene.instantiate()
	gast.anzeige_name = "Bürger Probe Tür"
	welt.add_child(gast)
	gast.global_position = Vector3(30, 0, 4)
	for i in 10:
		await process_frame
	N.welt.abgleichen()
	pruefe(not tuer._jemand_kommt(spieler, false), "Tür: niemand in der Nähe")
	gast.global_position = Vector3(30.5, 0, 1.0)
	gast._route.assign([Vector3(30.5, 0, -4)])
	N.welt.orte_nachfuehren()
	pruefe(tuer._jemand_kommt(spieler, false), "Tür: eine gehende Person kommt (über NEXUS)")
	gast._route.clear()
	pruefe(not tuer._jemand_kommt(spieler, false), "Tür: wer still daneben steht, hält sie nicht auf")
	gast.queue_free()

	# --- Regen: sechs Leute stellen sich unter ein Dach (x 50–54, z 0–3), jeder auf einen eigenen Platz ---
	kasten(welt, Vector3(52, 3.1, 1.5), Vector3(4, 0.2, 3))
	var kamera := Camera3D.new()
	welt.add_child(kamera)
	kamera.position = Vector3(52, 20, 8)
	kamera.current = true
	var A := root.get_node("Anima")
	for i in 3:
		await physics_frame
	A.wegnetz.sofort(Vector3(52, 0, 4), 30.0)
	var leute: Array[Node3D] = []
	for i in 6:
		var p: Node3D = szene.instantiate()
		p.anzeige_name = "Bürgerin Probe %d" % i
		welt.add_child(p)
		p.global_position = Vector3(48 + i * 1.5, 0, 9 + (i % 2))
		leute.append(p)
	for i in 10:
		await process_frame
	var E := root.get_node("Eden")
	E.immer_klar = false
	E.erzwinge("regen", 6.0)
	var bis := Time.get_ticks_msec() + 25000
	var gedeckt := 0
	while Time.get_ticks_msec() < bis:
		await process_frame
		gedeckt = leute.filter(func(p: Node3D) -> bool: return A.wegnetz.gedeckt(p.global_position) and not p.unterwegs()).size()
		if gedeckt >= 5:
			break
	E.erzwinge("", 0.0)
	E.immer_klar = true
	var min_abstand := 1e9
	var da := leute.filter(func(p: Node3D) -> bool: return A.wegnetz.gedeckt(p.global_position) and not p.unterwegs())
	for i in da.size():
		for j in range(i + 1, da.size()):
			var d := Vector2(da[i].global_position.x - da[j].global_position.x, da[i].global_position.z - da[j].global_position.z)
			min_abstand = minf(min_abstand, d.length())
	print("       gedeckt %d von 6, belegte Plätze %d, kleinster Abstand %.2f m" % [gedeckt, N.welt.plaetze_belegt(), min_abstand])
	pruefe(gedeckt >= 5, "Bei Regen stehen die Leute unter dem Dach (%d von 6)" % gedeckt)
	# (gemessen zwischen denen, die angekommen sind) Plätze liegen 0,8 m auseinander; wer ankommt, hält mit etwas Spiel an (ohne NEXUS: 0,00 m, alle auf einem Punkt)
	pruefe(min_abstand > 0.4 and N.welt.plaetze_belegt() >= 5, "Jeder auf eigenem Platz, nicht alle auf einem Fleck (kleinster Abstand %.2f m)" % min_abstand)
	welt.queue_free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
