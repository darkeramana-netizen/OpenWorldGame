extends SceneTree
## PULSE im Spiel (Engine-Modul, PulseKoerper an den realistischen Menschen, szenen/figuren/figur.gd): Eine Person
## steht an der Kante einer Stufe von 20 cm (ein Fuß oben, einer unten) und dann an einem Hang. Mit PULSE stehen beide
## Füße auf ihrem Boden; ohne sänke der obere Fuß in die Stufe.
## Aufruf: godot --headless --path . --script res://tests/test_pulse.gd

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
	if root.has_node("Eden"): root.get_node("Eden").immer_klar = true   # Wetter prüft test_eden.gd
	_lauf.call_deferred()


func kasten(welt: Node3D, mitte: Vector3, groesse: Vector3, kipp := 0.0) -> void:
	var k := StaticBody3D.new()
	var f := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = groesse
	f.shape = b
	k.add_child(f)
	welt.add_child(k)
	k.position = mitte
	k.rotation.z = kipp


## Knöchel beider Füße (Welt) nach den Modifikatoren: Godot setzt die Lagen nach dem Bild zurück, gültig sind sie
## nur im Signal skeleton_updated
var _gemessen := []
func _messe(sk: Skeleton3D) -> void:
	_gemessen = []
	for n in ["foot_l", "foot_r"]:
		_gemessen.append(sk.global_transform * sk.get_bone_global_pose(sk.find_bone(n)).origin)


func fuesse(person: Node3D) -> Array:
	var sk := person.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	if not sk.skeleton_updated.is_connected(_messe.bind(sk)):
		sk.skeleton_updated.connect(_messe.bind(sk))
	_gemessen = []
	for i in 3:
		await process_frame
	return _gemessen


func boden_unter(p: Vector3) -> float:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 1.0, p + Vector3.DOWN * 2.0)
	var t := root.get_world_3d().direct_space_state.intersect_ray(q)
	for i in 3:
		if t.is_empty():
			return NAN
		if not (t["collider"] as Node).is_in_group("personen"):
			return (t["position"] as Vector3).y
		q.from = (t["position"] as Vector3) + Vector3.DOWN * 0.02
		t = root.get_world_3d().direct_space_state.intersect_ray(q)
	return NAN


func _lauf() -> void:
	await process_frame
	pruefe(ClassDB.class_exists("PulseKoerper"), "Engine-Modul PULSE geladen (Klasse PulseKoerper)")
	var welt := Node3D.new()
	root.add_child(welt)
	kasten(welt, Vector3(0, -0.5, 0), Vector3(40, 1, 40))                   # Boden, Oberkante 0
	kasten(welt, Vector3(-5.0, 0.1, 0), Vector3(10, 0.2, 10))               # Stufe x < 0, Oberkante 0,2
	kasten(welt, Vector3(10, 0, 10), Vector3(8, 1, 8), deg_to_rad(15.0))     # Hang um z, Mitte (10, 10)
	var kamera := Camera3D.new()
	welt.add_child(kamera)
	kamera.position = Vector3(0, 1.5, 4)
	kamera.current = true
	var szene: PackedScene = load("res://szenen/figuren/person.tscn")
	var p: Node3D = szene.instantiate()
	p.anzeige_name = "Bürger Jost Probe"
	welt.add_child(p)
	# Blick nach -z: der linke Fuß (Figur nach +z oder −z gedreht, siehe unten) liegt auf einer Seite der Kante
	p.global_position = Vector3(0.0, 0.0, 0.0)
	var bis := Time.get_ticks_msec() + 30000
	while p.find_children("*", "Skeleton3D", true, false).is_empty() and Time.get_ticks_msec() < bis:
		await process_frame
	if p.find_children("*", "Skeleton3D", true, false).is_empty():
		pruefe(false, "Realistisches Modell gebaut")
		_ende()
		return
	var puls: Node = p.find_children("Pulse", "", true, false)[0] if not p.find_children("Pulse", "", true, false).is_empty() else null
	pruefe(puls != null, "Die Person hat PULSE (Füße, Becken, Neigung)")
	if puls == null:
		_ende()
		return
	for i in 60:
		await process_frame
	var f: Array = await fuesse(p)
	var oben: Vector3 = f[0] if (f[0] as Vector3).x < (f[1] as Vector3).x else f[1]
	var unten: Vector3 = f[1] if (f[0] as Vector3).x < (f[1] as Vector3).x else f[0]
	var k_hoehe: float = (oben.y - boden_unter(oben)) if oben.x < 0.0 else NAN
	print("       Füße: oben x %.2f y %.3f (Boden %.2f), unten x %.2f y %.3f (Boden %.2f)" % [oben.x, oben.y, boden_unter(oben),
		unten.x, unten.y, boden_unter(unten)])
	var hoehe_unten := unten.y - boden_unter(unten)
	pruefe(oben.x < -0.02 and unten.x > 0.02, "Die Füße stehen beiderseits der Kante (%.2f / %.2f)" % [oben.x, unten.x])
	pruefe(absf(k_hoehe - hoehe_unten) < 0.03 and hoehe_unten > 0.02 and hoehe_unten < 0.2,
		"Beide Knöchel gleich hoch über ihrem Boden (%.3f oben, %.3f unten): der obere Fuß steht auf der Stufe" % [k_hoehe, hoehe_unten])
	# PULSE aus: der obere Fuß stünde in der Stufe
	puls.set("staerke", 0.0)      # (active schaltet figur.gd nach dem Abstand wieder ein)
	for i in 10:
		await process_frame
	var g: Array = await fuesse(p)
	var oben_aus: Vector3 = g[0] if (g[0] as Vector3).x < (g[1] as Vector3).x else g[1]
	pruefe(oben_aus.y - boden_unter(oben_aus) < k_hoehe - 0.1, "Ohne PULSE sänke der Fuß in die Stufe (%.3f über dem Boden)" % (oben_aus.y - boden_unter(oben_aus)))
	puls.set("staerke", 1.0)
	puls.call("zuruecksetzen")
	# Hang: beide Füße auf dem geneigten Boden
	p.global_position = Vector3(10, 0, 10)
	p.global_position.y = boden_unter(p.global_position + Vector3.UP * 2.0)
	for i in 60:
		await process_frame
	var h: Array = await fuesse(p)
	var a0: float = (h[0] as Vector3).y - boden_unter(h[0])
	var a1: float = (h[1] as Vector3).y - boden_unter(h[1])
	pruefe(absf(a0 - a1) < 0.03 and a0 > 0.02 and a0 < 0.2, "Am Hang stehen beide Füße auf dem Boden (%.3f / %.3f)" % [a0, a1])
	pruefe(int(puls.call("boden_gefunden")) == 2, "Boden unter beiden Füßen gefunden (die Person selbst zählt nicht)")
	welt.queue_free()
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
