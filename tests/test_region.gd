extends SceneTree
## Prüft die Region Drachenstein: Gelände, Orte, Meer, Rand, Personen, Karte,
## Laufen über Hof und Brücke, Speichern und Laden, Umzug alter Spielstände.
## Starten: godot --headless --path . --script res://tests/test_region.gd

var fehler := 0
var orte: Array = []
var meldungen: Array = []
var D; var S; var SP


## Punkt im Hof aus Akt I (lokal wie in burg_hof.tscn, y über dem Hofboden) → Welt. Der Hof ist das Ordensvorwerk.
func hp(x: float, y: float, z: float) -> Vector3:
	return current_scene.get_node("BurgHof").to_global(Vector3(x, y, z))

## Spielerposition im Hof aus Akt I (lokal)
func im_hof() -> Vector3:
	return current_scene.get_node("BurgHof").to_local(spieler().global_position)

## Blickrichtung im Hof (lokal, Grad) → Welt
func hof_blick(grad: float) -> float:
	return grad + current_scene.get_node("BurgHof").rotation_degrees.y

func pruefe(bed: bool, was: String) -> void:
	if bed: print("OK     ", was)
	else:
		fehler += 1
		print("FEHLER ", was)

func spieler() -> Node:
	return current_scene.get_node("Spieler")

func setze(pos: Vector3, blick_grad: float = 0.0) -> void:
	spieler().global_position = pos
	spieler().velocity = Vector3.ZERO
	spieler().get_node("KameraDrehpunkt").rotation.y = deg_to_rad(blick_grad)
	for i in 6: await physics_frame

## Läuft nacheinander zu den Wegpunkten (nur x und z zählen). Gibt zurück, ob alle erreicht wurden.
func _ist_burgbau(n: Node) -> bool:
	var sk: Script = n.get_script()
	return sk != null and sk.resource_path == "res://szenen/welt/burgbau.gd"

func gehe_ueber(punkte: Array, zeit_pro_punkt: float = 20.0, genau: float = 0.8) -> bool:
	Input.action_press("vor")
	var alle := true
	for ziel: Vector2 in punkte:
		var ende := _sim_ms() + int(zeit_pro_punkt * 1000)
		var erreicht := false
		while _sim_ms() < ende:
			var p: Vector3 = spieler().global_position
			var weg := Vector2(ziel.x - p.x, ziel.y - p.z)
			if weg.length() < genau:
				erreicht = true
				break
			spieler().get_node("KameraDrehpunkt").rotation.y = atan2(-weg.x, -weg.y)
			await physics_frame
		alle = alle and erreicht
		if not erreicht:
			print("       nicht erreicht: Ziel %s, stehe bei %s" % [ziel, spieler().global_position.snapped(Vector3.ONE * 0.1)])
			break
	Input.action_release("vor")
	for i in 3: await physics_frame
	return alle

func druecke(code: Key) -> void:
	for gedrueckt in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = code
		e.keycode = code
		e.pressed = gedrueckt
		Input.parse_input_event(e)
		await process_frame
		await process_frame

func laufe(sekunden: float) -> void:
	Input.action_press("vor")
	var ende := _sim_ms() + int(sekunden * 1000)
	while _sim_ms() < ende:
		await physics_frame
	Input.action_release("vor")
	for i in 5: await physics_frame

func wechsle(aktion: Callable) -> void:
	aktion.call()
	await scene_changed
	for i in 5: await process_frame

## Steht oder geht gerade jemand an dieser Tür (dann darf sie offen sein: sie geht für die Leute der Burg auf)?
func _jemand_an(t: Node3D) -> bool:
	for p: Node3D in current_scene.get_tree().get_nodes_in_group("personen"):
		if p.visible and Vector2(p.global_position.x - t.global_position.x, p.global_position.z - t.global_position.z).length() < 4.0:
			return true
	return false


func _initialize() -> void:
	if root.has_node("Eden"): root.get_node("Eden").immer_klar = true   # Wetter prüft test_eden.gd
	await process_frame
	D = root.get_node("Dialog"); S = root.get_node("Spielstand"); SP = root.get_node("Speicher")
	SP.ordner = "user://speicher_test_region/"
	for p in ["auto", "schnell", "1", "2", "3"]: SP.loesche(p)
	S.ort_betreten.connect(func(n, _u): orte.append(n))
	S.meldung.connect(func(t): meldungen.append(t))

	await wechsle(func(): SP.neues_spiel("Wanderer"))
	var g = current_scene.get_node("Gelaende")
	pruefe(g.breite > 500 and g.tiefe > 400, "Gelände geladen (%d x %d Punkte)" % [g.breite, g.tiefe])
	var start: Vector3 = spieler().global_position
	pruefe(start.distance_to(hp(0, 0, 46)) < 0.5 and absf(start.y - g.hoehe_bei(start.x, start.z)) < 0.5, "Spieler steht am Start vor dem Tor des Ordensvorwerks auf dem Boden")

	# Laufen: vom Vorplatz durch das Tor in den Hof. Erst wenn das Laden fertig und die Eingabe frei ist (unter Last
	# dauerte das länger, die Figur stand dann still und die Prüfung schlug fehl)
	var lv := root.get_node("Ladevorhang")
	var bis := _sim_ms() + 60000
	while (lv.sichtbar or S.eingabe_gesperrt or root.get_node("Zellwelt").wartend() > 0) and _sim_ms() < bis:
		await physics_frame
	for i in 10: await physics_frame
	spieler().get_node("KameraDrehpunkt").rotation.y = deg_to_rad(hof_blick(0.0))
	var vorher: Vector3 = im_hof()
	await laufe(3.0)
	print("       Tor: von %s nach %s (Vorhang %s, gesperrt %s)" % [vorher.snapped(Vector3.ONE * 0.1), im_hof().snapped(Vector3.ONE * 0.1), lv.sichtbar, S.eingabe_gesperrt])
	pruefe(vorher.z - im_hof().z > 8.0 and absf(im_hof().y) < 0.6, "Mit W durch das Tor in den Hof gelaufen")

	# Rampen im Hof: zum Wehrgang und weiter auf den Wachturm, mit echtem Gehen
	await setze(hp(-6, 0.3, 28.5), hof_blick(90.0))
	await laufe(6.5)
	pruefe(im_hof().y > 7.8, "Rampe zum Wehrgang hinaufgelaufen (y=%.1f)" % im_hof().y)
	spieler().get_node("KameraDrehpunkt").rotation.y = deg_to_rad(hof_blick(180.0))
	await laufe(1.0)
	pruefe(im_hof().z > 30.0 and im_hof().y > 7.6, "Von der Rampe auf den Wehrgang getreten (%s)" % im_hof().snapped(Vector3.ONE * 0.1))
	# Wachturm in der Nordwestecke: hohler Rundturm (burgbau.gd). Den Westwehrgang entlang durch die Tür in die Kammer,
	# an der Wand die Holzrampe hinauf und durch die Luke auf die Plattform.
	var wt: Node3D = current_scene.get_node("BurgHof/Mauern/WachturmBau")
	var wtu: PackedFloat32Array = wt.tuerme
	var wc := Vector2(wtu[0], wtu[1])
	var wz: Dictionary = wt._turm_zugang(wc, wtu[4], wtu[3])
	var wstart: float = wt._plattform_rampe(wtu[4], wtu[3], int(wtu[5]), wz) if not wz.is_empty() else NAN
	pruefe(not wz.is_empty() and wz["tueren"].size() == 2 and not is_nan(wstart),
		"Wachturm hohl: zwei Türen zu den Wehrgängen, Rampe auf die Plattform")
	if not is_nan(wstart):
		var west := 0
		for j in wz["wege"].size():
			if absf((wz["wege"][j][0] as Vector2).x - (-31.0)) < 0.6:
				west = j
		var hw_ := func(q: Vector2) -> Vector2:
			var v: Vector3 = wt.to_global(Vector3(q.x, 0, q.y))
			return Vector2(v.x, v.z)
		var rm: float = wtu[4] - wt._turm_wand(wtu[4]) - 0.57
		# durch die Tür bis gut in die Kammer (sonst streift man im Türgewände), dann an die Rampe
		var tw: float = wz["tueren"][west]
		var weg_w: Array = [hw_.call(Vector2(-31, -20)), hw_.call(wz["wege"][west][0]), hw_.call(wz["wege"][west][1]),
			hw_.call(wc + Vector2(cos(tw), sin(tw)) * 2.2)]
		var n_ := int(ceil(wt.PLATTFORM_SPANNE / 0.25))
		for j in n_ + 1:
			var w_: float = wstart + 0.05 + (wt.PLATTFORM_SPANNE - 0.1) * j / n_
			weg_w.append(hw_.call(wc + Vector2(cos(w_), sin(w_)) * rm))
		# oben am Ende der Rampe geradeaus weiter auf die Plattform (die Luke liegt neben dem letzten Stück), dann zur Mitte
		var w_e: float = wstart + wt.PLATTFORM_SPANNE + 0.45
		weg_w.append(hw_.call(wc + Vector2(cos(w_e), sin(w_e)) * rm))
		weg_w.append(hw_.call(wc))
		await setze(hp(-31, 8.3, -12), hof_blick(0.0))
		var ok_ := await gehe_ueber(weg_w, 10.0, 0.6)
		pruefe(ok_ and im_hof().y > wtu[3] - 0.5, "Wehrgang entlang in den Wachturm und innen die Rampe hinauf auf die Plattform (y=%.1f)" % im_hof().y)

	# Orte
	# Die Stadtleute gehen dieselben Wege; damit keiner dem Testläufer im Weg steht, sind sie hier durchlässig
	# (ihre Wege prüft test_leben.gd).
	for p in current_scene.get_node("Personen/Stadtleben").get_children() + current_scene.get_node("Personen/Burgleben").get_children():
		if p is CollisionObject3D:
			p.collision_layer = 0
	# Torflügel (szenen/welt/fluegel.gd): am Tag stehen Stadttore und Vorburgtor offen, die Tore weiter hinein bleiben zu.
	# Ohne Eid lässt die Torwache niemanden durch und sagt warum; wer den Eid als Wächter geleistet hat, dem öffnet sie.
	var fluegel := current_scene.find_children("*", "Node3D", true, false).filter(func(n): return n is Fluegel)
	var tag_tore := fluegel.filter(func(n): return n.regel == "tag")
	var zu_tore := fluegel.filter(func(n): return n.regel == "zu")
	var tueren := fluegel.filter(func(n): return n.regel == "tuer")
	# Nach dem Durchgehen (z. B. einer Streife) bleibt ein Tor noch 6 s offen: bis zu 10 s warten, bis es zufällt
	var bis_zu := _sim_ms() + 10000
	while _sim_ms() < bis_zu and (zu_tore + tueren).any(func(n): return n.ist_offen() and not _jemand_an(n)):
		await physics_frame
	for f_ in zu_tore + tueren:
		if f_.ist_offen():
			var nah_: Array = []
			for p_: Node3D in current_scene.get_tree().get_nodes_in_group("personen"):
				if p_.visible and p_.global_position.distance_to(f_.global_position) < 8.0:
					nah_.append("%s %.1f m" % [p_.name, p_.global_position.distance_to(f_.global_position)])
			print("       offen: %s (%s) bei %s, nah: %s" % [f_.get_path(), f_.regel, f_.global_position.snapped(Vector3.ONE * 0.1), nah_])
	pruefe(tag_tore.size() >= 3 and zu_tore.size() >= 8 and tueren.size() >= 10 and tag_tore.all(func(n): return n.ist_offen())
			and zu_tore.all(func(n): return not n.ist_offen() or _jemand_an(n))   # die Wache öffnet Leuten der Burg (fluegel.gd)
			and tueren.all(func(n): return not n.ist_offen() or _jemand_an(n)),
			"Torflügel und Türen: %d Tore tagsüber offen, %d Tore und %d Türen zu" % [tag_tore.size(), zu_tore.size(), tueren.size()])
	var bei_osttor := func(a, b): return a if a.global_position.distance_to(Vector3(30.8, -8, 134)) < b.global_position.distance_to(Vector3(30.8, -8, 134)) else b
	var osttor: Node3D = zu_tore.reduce(bei_osttor)
	var feld: Vector3 = osttor.global_position - osttor.global_basis.z * 6.0
	var hof := Vector2(osttor.global_position.x, osttor.global_position.z) + Vector2(osttor.global_basis.z.x, osttor.global_basis.z.z) * 4.0
	await setze(Vector3(feld.x, g.hoehe_bei(feld.x, feld.z) + 0.4, feld.z))
	var durch := await gehe_ueber([hof], 8.0)
	pruefe(not durch and not osttor.ist_offen(), "Ohne Eid bleibt das Osttor der Vorburg zu (stehe %.1f m davor)" % Vector2(spieler().global_position.x - osttor.global_position.x, spieler().global_position.z - osttor.global_position.z).length())
	meldungen.clear()
	await druecke(KEY_E)
	if D.aktiv:
		D.beende()
	pruefe(meldungen.any(func(t): return "Torwache" in t), "Die Torwache sagt, warum sie nicht öffnet (%s)" % [meldungen])
	S.setze_flag("eid_waechter", true)
	durch = await gehe_ueber([hof], 15.0)
	pruefe(durch and osttor.global_position.distance_to(spieler().global_position) < 6.0, "Mit Eid öffnet die Torwache: durch das Osttor der Vorburg")
	# Wege der Burgfeste nach dem Grundriss (docs/bilder/grundriss-drachenstein-3.webp, die Wege hat der Spieler
	# eingezeichnet): vom Marktplatz durch die Stadt im Bogen um die Vorburg hinauf zum Vorburgtor, durch den Hof und das
	# Osttor hinab in den Burgbezirk, an der Mauer zur Rampe, durch das Rampentor in die Mittelburg, gleich rechts durch
	# das Zwingertor, im Zwinger an der Oberburg hinauf, durch ihr Südtor und ihr Tor zum Durchgang in den Palas
	await setze(Vector3(145.82, g.hoehe_bei(145.82, 142.94) + 0.3, 142.94))
	var hinauf := await gehe_ueber([Vector2(143.81, 147.13), Vector2(141.34, 166.16), Vector2(135.55, 185.79), Vector2(128.88, 202.81), Vector2(122.51, 215.44), Vector2(110.87, 225.13), Vector2(94.36, 232.88), Vector2(82.31, 237.56), Vector2(67.97, 239.07), Vector2(47.75, 238.38), Vector2(28.09, 232.25), Vector2(14.66, 224.28), Vector2(6.83, 214.84), Vector2(10.28, 207.82), Vector2(21.97, 210.91), Vector2(38.99, 213.54), Vector2(52.46, 213.78), Vector2(60.65, 207.06), Vector2(69.1, 191.24), Vector2(70.54, 176), Vector2(67, 161.5), Vector2(65.34, 149.53), Vector2(65.66, 141.1), Vector2(60.57, 140.51), Vector2(55.81, 139.89), Vector2(52.45, 139.83), Vector2(41.35, 139.73), Vector2(31.67, 136.49), Vector2(30.65, 132.21), Vector2(31.29, 127.78), Vector2(41.09, 124.29), Vector2(53.06, 118.6), Vector2(58.5, 111.1), Vector2(61.86, 94.69), Vector2(63.34, 75.74), Vector2(67.36, 59.27), Vector2(72.42, 43.06), Vector2(77.43, 26.18), Vector2(79.22, 15.27), Vector2(72.43, 14.49), Vector2(67.16, 24), Vector2(57.79, 40.9), Vector2(51.79, 49.8), Vector2(46.53, 55.26), Vector2(41.63, 57.01), Vector2(36.7, 58.43), Vector2(33.71, 54.64), Vector2(32.91, 48.99), Vector2(32.82, 43.95), Vector2(34.12, 31.07), Vector2(40.83, 10.36), Vector2(40.41, -11.12), Vector2(39.76, -23.18), Vector2(43.48, -35.25), Vector2(47.48, -48.01), Vector2(40.59, -54.17), Vector2(35.74, -51.75), Vector2(34.32, -48.62), Vector2(28.69, -47.48), Vector2(22.74, -46.32), Vector2(11.36, -41.69), Vector2(3.84, -43.09), Vector2(3.08, -48.4), Vector2(1.97, -53.69), Vector2(-0.03, -57.56), Vector2(-1.44, -62.49), Vector2(-2.52, -67.44), Vector2(-2.62, -76.85), Vector2(-5.2, -100.17)], 40.0)
	pruefe(hinauf and spieler().global_position.y > 15.5, "Durch Stadt, Vorburg, Mittelburg und Oberburg hinauf in den Palas (y=%.1f)" % spieler().global_position.y)
	pruefe(orte.has("Vorburg") and orte.has("Mittelburg") and orte.has("Oberburg · Wolfsfeste") and orte.has("Palas · Drachenhorst"),
			"Ortsnamen: Vorburg, Mittelburg, Oberburg, Palas")
	# Gelb: aus dem Palas zurück in den engen Zwinger, einmal außen um den Palas und durch die Pforte an das Ende des
	# Zwingers der Oberburg (eine Mauer trennt diesen Weg vom Durchgang zwischen den Toren)
	var gelb := await gehe_ueber([Vector2(-2.52, -67.44), Vector2(-1.44, -62.49), Vector2(-12.16, -61.95), Vector2(-28.29, -66), Vector2(-40.91, -76.4), Vector2(-50.38, -89.4), Vector2(-58.73, -105.19), Vector2(-67.91, -122.93), Vector2(-71.62, -143.47), Vector2(-70.77, -153.62), Vector2(-68.44, -162.22), Vector2(-61.72, -174.53), Vector2(-49.05, -183.98), Vector2(-33.34, -193.33), Vector2(-12.06, -192.05), Vector2(5.44, -187.77), Vector2(19.95, -182.9), Vector2(26.75, -165.65), Vector2(31.81, -144.88), Vector2(37.48, -120.81), Vector2(42.21, -100.02), Vector2(31.85, -78.67), Vector2(27.39, -67.54), Vector2(29.69, -64.04), Vector2(32, -60.52), Vector2(36.31, -57.18), Vector2(42.48, -55.67), Vector2(47.48, -48.01)], 40.0)
	pruefe(gelb and absf(spieler().global_position.y - 14.0) < 1.5, "Im engen Zwinger um den Palas an das Ende des Zwingers (y=%.1f)" % spieler().global_position.y)
	# Grün: durch den Zwinger hinab bis vor das Zwingertor der Mittelburg, im Zwinger an der Westseite der Oberburg nach
	# Norden, hinter Oberburg und Palas entlang und im Süden an der Ringmauer hinab an den Fuß der Rampe
	var gruen := await gehe_ueber([Vector2(43.48, -35.25), Vector2(39.76, -23.18), Vector2(40.41, -11.12), Vector2(40.83, 10.36), Vector2(34.12, 31.07), Vector2(32.82, 43.95), Vector2(32.91, 48.99), Vector2(33.71, 54.64), Vector2(32.82, 43.95), Vector2(25.2, 45.25), Vector2(15.24, 46.74), Vector2(2.05, 49.83), Vector2(-9.81, 48.79), Vector2(-16.75, 46), Vector2(-27.38, 39.48), Vector2(-39.61, 33.75), Vector2(-45, 25.45), Vector2(-48.05, 21), Vector2(-46.53, 6.75), Vector2(-44.42, -4.51), Vector2(-40.71, -16.58), Vector2(-33.45, -30.62), Vector2(-34.22, -44), Vector2(-38.16, -51.08), Vector2(-45.47, -58.21), Vector2(-54.89, -62.48), Vector2(-64.67, -75.12), Vector2(-74.38, -91.14), Vector2(-77.62, -106), Vector2(-82.73, -127.43), Vector2(-83.15, -148.91), Vector2(-80.53, -170.3), Vector2(-72.52, -195.5), Vector2(-63.87, -213.01), Vector2(-51.8, -225.77), Vector2(-36.62, -233.4), Vector2(-20.19, -229.71), Vector2(4.31, -221.97), Vector2(21.5, -217.32), Vector2(37.82, -206.89), Vector2(50.43, -192.47), Vector2(62.46, -176.98), Vector2(73.79, -161.77), Vector2(80.55, -140.81), Vector2(83.62, -111.48), Vector2(84.25, -79.26), Vector2(84.87, -47.04), Vector2(83.45, -27.43), Vector2(78.5, -5.85), Vector2(79.22, 15.27)], 40.0)
	pruefe(gruen and absf(spieler().global_position.y) < 1.5, "Außen um Oberburg und Palas hinab zum Fuß der Rampe (y=%.1f)" % spieler().global_position.y)
	# Treppen auf die Wehrgänge: jede hinauf und oben hinab auf den Wehrgang
	var tr: PackedFloat32Array = current_scene.get_node("Drachenstein/Burgen/Mauertreppen").treppen
	var treppen_ok := 0
	for k in range(0, tr.size(), 7):
		var fuss := Vector2(tr[k], tr[k + 1])
		var oben := Vector2(tr[k + 3], tr[k + 4])
		var r := (oben - fuss).normalized()
		await setze(Vector3(fuss.x - r.x * 1.5, tr[k + 2] + 0.4, fuss.y - r.y * 1.5))
		if await gehe_ueber([fuss, oben, oben + r * 1.3], 25.0, 0.5) and spieler().global_position.y > tr[k + 5] - 0.95 and spieler().global_position.y < tr[k + 5] + 0.3:   # oben auf dem Wehrgang
			treppen_ok += 1
		else:
			print("       Treppe %d nicht hinauf (stehe bei %s, Wehrgang %.1f)" % [k / 7, spieler().global_position.snapped(Vector3.ONE * 0.1), tr[k + 5] - 0.62])
	pruefe(tr.size() >= 70 and treppen_ok * 7 == tr.size(), "Treppen auf die Wehrgänge: %d von %d hinauf" % [treppen_ok, tr.size() / 7])
	# Hohle Rundtürme: vom Wehrgang (1 m vor der Tür, auf der Mauerachse) durch die Tür in die Kammer und zur anderen
	# Tür wieder hinaus; die Wege rechnet burgbau.gd aus (_turm_zugang). Weiter hinaus folgt der Wehrgang der Mauer, deren
	# Stücke verschieden hoch sein können.
	var turm_ok := 0
	var turm_alle := 0
	var unter_ok := 0
	var unter_alle := 0
	var tor_ok := 0
	var tor_alle := 0
	for bau in current_scene.find_children("*", "Node3D", true, false):
		# am Skript erkennen: der Federknochen-Simulator der Figuren (SpringBoneSimulator3D) bejaht beliebige
		# Eigenschaftsnamen mit "in"
		if not is_instance_valid(bau) or not _ist_burgbau(bau):
			continue
		var tu: PackedFloat32Array = bau.tuerme
		var i := 0
		while i + 6 < tu.size() and turm_alle < 8:
			var c := Vector2(tu[i], tu[i + 1])
			var z: Dictionary = bau._turm_zugang(c, tu[i + 4], tu[i + 3]) if int(tu[i + 5]) != 2 else {}
			if not z.is_empty() and z["tueren"].size() >= 2:
				turm_alle += 1
				var w0: Array = z["wege"][0]
				var w1: Array = z["wege"][1]
				var bw := func(q: Vector2) -> Vector2:     # Bau-lokal → Welt (der Vorwerkshof ist gedreht)
					var v: Vector3 = (bau as Node3D).to_global(Vector3(q.x, 0, q.y))
					return Vector2(v.x, v.z)
				var s0: Vector2 = bw.call(w0[0])
				await setze(Vector3(s0.x, (bau as Node3D).to_global(Vector3(0, float(z["stufen"][0]), 0)).y + 0.5, s0.y))
				if await gehe_ueber([bw.call(w0[1]), bw.call(c), bw.call(w1[1]), bw.call(w1[0])], 12.0, 0.6):
					turm_ok += 1
				else:
					print("       Turm nicht durchquert: %s bei %s (stehe bei %s)" % [bau.name, c, spieler().global_position.snapped(Vector3.ONE * 0.1)])
			i += 7
		# Untergeschoss für einen tieferen Wehrgang: durch dessen Tür, die Rampe an der Wand hinauf, durch die Luke in
		# die Kammer und zur Tür eines oberen Wehrgangs hinaus
		i = 0
		while i + 6 < tu.size():
			var cu := Vector2(tu[i], tu[i + 1])
			var zu: Dictionary = bau._turm_zugang(cu, tu[i + 4], tu[i + 3]) if int(tu[i + 5]) != 2 else {}
			if not zu.is_empty() and not (zu["unter"] as Dictionary).is_empty() and not (zu["unter"] as Dictionary).has("riegel"):
				unter_alle += 1
				var un: Dictionary = zu["unter"]
				var rm: float = tu[i + 4] - bau._turm_wand(tu[i + 4]) - 0.55
				var ra: Array = un["rampe"]
				var weg_u: Array = [un["weg"][1]]
				var n_ := int(ceil(float(ra[1]) / 0.3))
				for j in n_ + 1:
					var w_: float = float(ra[0]) + float(ra[1]) * j / n_
					weg_u.append(cu + Vector2(cos(w_), sin(w_)) * rm)
				var w_e: float = float(ra[0]) + float(ra[1]) + 0.35
				weg_u.append(cu + Vector2(cos(w_e), sin(w_e)) * (rm - 0.4))
				weg_u += [cu, zu["wege"][0][1], zu["wege"][0][0]]
				await setze(Vector3(un["weg"][0].x, float(un["boden"]) + 0.5, un["weg"][0].y))
				if await gehe_ueber(weg_u, 10.0, 0.6) and absf(spieler().global_position.y - float(zu["stufen"][0])) < 0.8:
					unter_ok += 1
				else:
					print("       Untergeschoss nicht hinauf: %s bei %s (stehe bei %s)" % [bau.name, cu, spieler().global_position.snapped(Vector3.ONE * 0.1)])
			i += 7
		# Tore mit hohlen Tortürmen: auf den Weg über dem Bogen, in beide Tortürme und durch ihre anderen Türen hinaus
		var to: PackedFloat32Array = bau.tore + bau.nachbar_tore
		var tb: PackedFloat32Array = bau.torbauten
		i = 0
		while i + 7 < to.size():
			var gm := Vector2(to[i], to[i + 1])
			var weg_y := maxf(to[i + 6], to[i + 4] + 3.4 + to[i + 5] / 2.0 + 1.0)
			var punkte := []
			var k := 0
			while k + 9 < tb.size():
				var tc := Vector2(tb[k], tb[k + 1])
				var tuv := Vector2(tb[k + 2], tb[k + 3]).normalized()
				var tnv := Vector2(-tuv.y, tuv.x) * signf(tb[k + 8] if tb[k + 8] != 0.0 else 1.0)
				if tb[k + 9] >= 1.0 and absf(tc.distance_to(gm) - (to[i + 5] / 2.0 + 2.6)) < 0.8:
					var zt: Dictionary = bau._torturm_zugang(tc, tuv, tnv, tb[k + 6] / 2.0, tb[k + 7] / 2.0, tb[k + 5], to)
					if not zt.is_empty() and zt["wege"].any(func(w): return (w as Vector2).distance_to(gm) < 1.0):
						punkte.append(tc)
						for w in zt["wege"]:
							if (w as Vector2).distance_to(gm) > 1.0:
								punkte += [w, tc]
						punkte.append(gm)
				k += 10
			if punkte.count(gm) == 2:
				tor_alle += 1
				await setze(Vector3(gm.x, weg_y + 0.5, gm.y))
				if await gehe_ueber(punkte, 12.0, 0.6):
					tor_ok += 1
				else:
					print("       Tor nicht überquert: %s bei %s (stehe bei %s)" % [bau.name, gm, spieler().global_position.snapped(Vector3.ONE * 0.1)])
			i += 8
	# Wehrgänge: über jede dritte Fuge zwischen zwei Mauerstücken (abseits der Türme, Sprung bis 3 m) vom einen Wehrgang
	# auf den anderen; an Höhensprüngen führen Rampen, an Ecken sind Brustwehr und Hofmauer auf Gehrung geschnitten
	var stuecke := []
	var hindernisse := []     # Türme: [Mitte, Abstand]
	for bau in current_scene.find_children("*", "Node3D", true, false):
		if not _ist_burgbau(bau):
			continue
		var mw: PackedFloat32Array = bau.mauern
		var k := 0
		while k + 9 < mw.size():
			if mw[k + 9] > 0.5:
				stuecke.append([Vector2(mw[k], mw[k + 1]), Vector2(mw[k + 2], mw[k + 3]), mw[k + 5], Vector2(mw[k + 7], mw[k + 8])])
			k += 10
		var tw: PackedFloat32Array = bau.tuerme
		k = 0
		while k + 6 < tw.size():
			hindernisse.append([Vector2(tw[k], tw[k + 1]), tw[k + 4] + 3.2])
			k += 7
		var tbw: PackedFloat32Array = bau.torbauten
		k = 0
		while k + 9 < tbw.size():
			hindernisse.append([Vector2(tbw[k], tbw[k + 1]), maxf(tbw[k + 6], tbw[k + 7]) * 0.71 + 3.2])
			k += 10
	var fugen_ok := 0
	var fugen_alle := 0
	var nr := 0
	for ia in stuecke.size():
		for ib in range(ia + 1, stuecke.size()):
			for ea in 2:
				for eb in 2:
					var A: Array = stuecke[ia]
					var B: Array = stuecke[ib]
					var fuge: Vector2 = A[ea]
					if fuge.distance_to(B[eb]) > 0.05 or absf(float(A[2]) - float(B[2])) > 12.0:
						continue
					if hindernisse.any(func(h): return fuge.distance_to(h[0]) < float(h[1])):
						continue
					nr += 1
					if nr % 3 != 0:
						continue
					var da: Vector2 = ((A[1 - ea] as Vector2) - fuge).normalized()
					var db: Vector2 = ((B[1 - eb] as Vector2) - fuge).normalized()
					var na := da.orthogonal() * signf(da.orthogonal().dot(A[3]))
					var nb := db.orthogonal() * signf(db.orthogonal().dot(B[3]))
					# vor dem Fuß einer Treppe beginnen (32°, eine halbe Dicke Abstand zur Fuge), nicht in ihren Stufen
					var steig: float = float(B[2]) - float(A[2])
					var la: float = minf(3.0, (A[0] as Vector2).distance_to(A[1]) * 0.5) if steig <= 1.0 \
						else minf(steig * 1.6 + 2.0, (A[0] as Vector2).distance_to(A[1]) * 0.95)
					var pa: Vector2 = fuge + da * la - na * 0.125
					var pb: Vector2 = fuge + db * minf(3.0, (B[0] as Vector2).distance_to(B[1]) * 0.5) - nb * 0.125
					var ecke: Vector2 = fuge - na * 0.125
					var nenner := da.x * db.y - da.y * db.x
					if absf(nenner) >= 0.17:
						var w0: Vector2 = nb * -0.125 - na * -0.125
						ecke += da * ((w0.x * db.y - w0.y * db.x) / nenner)
					fugen_alle += 1
					await setze(Vector3(pa.x, float(A[2]) + 0.6, pa.y))
					if await gehe_ueber([ecke, pb], 14.0, 0.6) and spieler().global_position.y > minf(A[2], B[2]) - 0.5:
						fugen_ok += 1
					else:
						print("       Fuge nicht überquert: %s (%.2f -> %.2f), stehe bei %s" % [fuge, A[2], B[2], spieler().global_position.snapped(Vector3.ONE * 0.1)])
	pruefe(fugen_alle >= 60 and fugen_ok >= fugen_alle * 0.9, "Wehrgänge: über %d von %d Fugen zwischen Mauerstücken gegangen" % [fugen_ok, fugen_alle])
	pruefe(turm_alle >= 4 and turm_ok == turm_alle, "Hohle Rundtürme: %d von %d auf dem Wehrgang durchquert" % [turm_ok, turm_alle])
	pruefe(unter_ok == unter_alle, "Untergeschosse in Rundtürmen (tieferer Wehrgang): %d von %d bis in die Kammer hinauf" % [unter_ok, unter_alle])
	pruefe(tor_alle >= 3 and tor_ok == tor_alle, "Tore: %d von %d auf dem Wehrgang über den Bogen durch beide Tortürme überquert" % [tor_ok, tor_alle])
	# Streifen der Mauerwachen: ab dem Kopf ihrer Treppe überall Boden ohne Sprünge über eine Stufe, keine Wand im Weg
	# (Türflügel ausgenommen, die öffnen sich vor Personen)
	var raum_s: PhysicsDirectSpaceState3D = current_scene.get_world_3d().direct_space_state
	var ohne: Array[RID] = []
	for k in current_scene.find_children("*", "", true, false):
		if k.has_method("unterwegs"):
			ohne.append(k.get_rid())
	var streifen := 0
	var streifen_ok := 0
	var streifen_m := 0.0
	for w_ in current_scene.get_node("Personen/Burgleben").get_children():
		if not String(w_.name).begins_with("Wehrgangwache"):
			continue
		streifen += 1
		var pk: Array[Vector3] = []
		for t_: String in String(w_.tagesablauf[0]).split(":", true, 1)[1].split("|")[0].split(";"):
			var z_ := t_.split_floats(",")
			pk.append(Vector3(z_[0], z_[1], z_[2]))
		var y_: float = pk[2].y
		var gut := true
		var wo := ""
		for i_ in range(2, pk.size() - 1):
			var fl := Vector2(pk[i_ + 1].x - pk[i_].x, pk[i_ + 1].z - pk[i_].z)
			streifen_m += fl.length()
			var n_ := maxi(1, int(fl.length() / 0.25))
			var r3 := Vector3(fl.x, 0, fl.y).normalized()
			for k_ in n_:
				var q_ := Vector2(pk[i_].x, pk[i_].z) + fl * (k_ + 1) / n_
				var ab := PhysicsRayQueryParameters3D.create(Vector3(q_.x, y_ + 1.5, q_.y), Vector3(q_.x, y_ - 2.5, q_.y), 1)
				ab.exclude = ohne
				var tr_s: Dictionary = raum_s.intersect_ray(ab)
				if not tr_s or absf(float(tr_s.position.y) - y_) > 0.45:
					gut = false
					wo = "Boden bei %s" % Vector3(q_.x, y_, q_.y).snapped(Vector3.ONE * 0.1)
					break
				y_ = tr_s.position.y
				var wq := PhysicsRayQueryParameters3D.create(Vector3(q_.x, y_ + 1.2, q_.y) - r3 * 0.25, Vector3(q_.x, y_ + 1.2, q_.y) + r3 * 0.25, 1)
				wq.exclude = ohne
				var tw_s: Dictionary = raum_s.intersect_ray(wq)
				if tw_s and not ((tw_s.collider as Node).get_parent() is Fluegel or (tw_s.collider as Node).get_parent().get_parent() is Fluegel):
					gut = false
					wo = "Wand bei %s (%s)" % [Vector3(q_.x, y_, q_.y).snapped(Vector3.ONE * 0.1), (tw_s.collider as Node).get_parent().name]
					break
			if not gut:
				break
		if gut:
			streifen_ok += 1
		else:
			print("       Streife von %s: %s" % [w_.name, wo])
	# Ausstattung und Hafenkram stehen auf dem Boden: nicht darin, nicht darüber, nicht in einer Wand; sitzende Tauben
	# sitzen auf einer Oberfläche
	var nicht_boden := [5, 6, 7, 9, 19, 20, 21, 22, 23, 24, 25, 26, 31, 39, 74, 75, 76]   # (74–76: Hängeschilder an der Wand)
	var ohne_a: Array[RID] = []
	var traeger: Array = []
	for k in current_scene.find_children("*", "Node3D", true, false):
		if (k.has_method("unterwegs") or k is CharacterBody3D or k.has_meta("tier")) and k is CollisionObject3D:
			ohne_a.append(k.get_rid())
		var sk = k.get_script()
		if sk and (String(sk.resource_path).ends_with("ausstattung.gd") or k.name == "Hafenausstattung"):
			traeger.append(k)
			for c in k.find_children("*", "CollisionObject3D", true, false):
				ohne_a.append(c.get_rid())
	for t_ in get_nodes_in_group("tiere"):
		if t_ is CollisionObject3D:
			ohne_a.append(t_.get_rid())
	var stuecke_alle := 0
	var stuecke_falsch: Array[String] = []
	var kram_orte: Array[Vector3] = []
	for k: Node3D in traeger:
		var st_: PackedFloat32Array = k.stuecke
		var sch := 5 if String(k.get_script().resource_path).ends_with("ausstattung.gd") else 7
		var i_ := 0
		while i_ + sch - 1 < st_.size():
			var art_ := int(st_[i_])
			if (sch == 5 and not art_ in nicht_boden and art_ != 29) or (sch == 7 and art_ in [5, 6, 7, 39]):
				stuecke_alle += 1
				var p_ := k.global_transform * Vector3(st_[i_ + 1], st_[i_ + 2], st_[i_ + 3])
				var ab_ := PhysicsRayQueryParameters3D.create(p_ + Vector3.UP * 1.8, p_ + Vector3.DOWN * 4.0, 1)
				ab_.exclude = ohne_a
				var tb_: Dictionary = raum_s.intersect_ray(ab_)
				if tb_.is_empty():
					# genau auf der Naht zweier Geländekacheln (z. B. x = 0) verfehlt ein senkrechter Strahl den Boden:
					# ein paar Zentimeter daneben noch einmal
					ab_.from += Vector3(0.013, 0.0, 0.017)
					ab_.to += Vector3(0.013, 0.0, 0.017)
					tb_ = raum_s.intersect_ray(ab_)
				var pq_ := PhysicsPointQueryParameters3D.new()
				pq_.position = p_ + Vector3.UP * 0.5
				pq_.exclude = ohne_a
				if tb_.is_empty() or absf(float(tb_.position.y) - p_.y) > 0.12 or not raum_s.intersect_point(pq_, 1).is_empty():
					stuecke_falsch.append("%s Art %d bei %s" % [k.name, art_, p_.snapped(Vector3.ONE * 0.1)])
				if (sch == 5 and art_ in [0, 1, 2]) or sch == 7:
					for q_: Vector3 in kram_orte:
						if Vector2(q_.x - p_.x, q_.z - p_.z).length() < 0.7:
							stuecke_falsch.append("%s Art %d bei %s steckt in einem anderen Stück" % [k.name, art_, p_.snapped(Vector3.ONE * 0.1)])
					kram_orte.append(p_)
			i_ += sch
	for t_ in current_scene.find_children("Schwarm*", "Node3D", true, false):
		# nur Tauben, die gerade sitzen (aufgescheucht von einer Wache auf dem Wehrgang fliegen sie, Zustand nicht RUHE)
		if t_.get("sitzend") and int(t_.get("_zustand")) == 0:
			for kind_ in t_.get_children():
				if kind_ is Node3D:
					var p_: Vector3 = (kind_ as Node3D).global_position
					var ab_ := PhysicsRayQueryParameters3D.create(p_ + Vector3.UP * 1.0, p_ + Vector3.DOWN * 3.0, 1)
					ab_.exclude = ohne_a
					var tb_: Dictionary = raum_s.intersect_ray(ab_)
					stuecke_alle += 1
					if tb_.is_empty() or absf(float(tb_.position.y) - p_.y) > 0.12:
						stuecke_falsch.append("Taube in %s bei %s" % [t_.name, p_.snapped(Vector3.ONE * 0.1)])
	# Hühner stehen auf dem Boden (Hof, Boden eines Baus)
	for t_ in current_scene.find_children("Schar*", "Node3D", true, false):
		if t_.get_script() == null or not String(t_.get_script().resource_path).ends_with("huehner.gd"):
			continue
		for kind_ in t_.get_children():
			if kind_ is Node3D and not kind_ is MeshInstance3D:
				var p_: Vector3 = (kind_ as Node3D).global_position
				var ab_ := PhysicsRayQueryParameters3D.create(p_ + Vector3.UP * 1.0, p_ + Vector3.DOWN * 3.0, 1)
				ab_.exclude = ohne_a
				var tb_: Dictionary = raum_s.intersect_ray(ab_)
				stuecke_alle += 1
				if tb_.is_empty() or absf(float(tb_.position.y) - p_.y) > 0.12:
					stuecke_falsch.append("Huhn in %s bei %s" % [t_.name, p_.snapped(Vector3.ONE * 0.1)])
	# Tiere (Pferde in den Boxen und vor dem Stall, Vieh, Hunde): der Rumpf steckt in keiner Wand. Strahlen zwischen
	# Mitte und den Enden des Rumpfs in beiden Richtungen (die Mauern sind Dreiecksformen, die nur von außen treffen)
	for t_ in current_scene.find_children("*", "Node3D", true, false):
		if not (t_ is Tier):
			continue
		stuecke_alle += 1
		var kt: Vector3 = Tier.KOERPER[t_.art]
		var vt := -(t_ as Node3D).global_transform.basis.z
		vt.y = 0.0
		vt = vt.normalized()
		var mt: Vector3 = (t_ as Node3D).global_position + Vector3.UP * kt.y * 0.7
		var ohne_t := ohne_a.duplicate()
		for c in t_.find_children("*", "CollisionObject3D", true, false):
			ohne_t.append((c as CollisionObject3D).get_rid())
		for e_: Vector3 in [vt * kt.z, -vt * kt.z, vt.cross(Vector3.UP) * kt.x, -vt.cross(Vector3.UP) * kt.x]:
			for r_ in [[mt, mt + e_], [mt + e_, mt]]:
				var qt := PhysicsRayQueryParameters3D.create(r_[0], r_[1], 1)
				qt.exclude = ohne_t
				var ht: Dictionary = raum_s.intersect_ray(qt)
				if not ht.is_empty() and not (ht.collider as Node).name.begins_with("Gelaende") and (ht.collider as Node).get_parent().name != "Gelaende":
					stuecke_falsch.append("Tier (Art %d) bei %s steckt in %s" % [t_.art, (t_ as Node3D).global_position.snapped(Vector3.ONE * 0.1), (ht.collider as Node).get_parent().name])
	for z_ in stuecke_falsch.slice(0, 8):
		print("       falsch platziert: %s" % z_)
	pruefe(stuecke_alle > 250 and stuecke_falsch.is_empty(),
			"Ausstattung, Hafenkram, Tauben, Hühner und Tiere: %d von %d auf dem Boden, keins in einer Wand" % [stuecke_alle - stuecke_falsch.size(), stuecke_alle])
	pruefe(streifen >= 8 and streifen_ok == streifen and streifen_m > 1000.0,
			"Mauerwachen: %d von %d Streifen ohne Lücke und Wand (zusammen %.0f m)" % [streifen_ok, streifen, streifen_m])
	# Vom Marktplatz auf den Westkai und über den Kai bis an den Kanal vor dem Wassertor
	await setze(Vector3(136, g.hoehe_bei(136, 86) + 0.3, 86))
	var fels := await gehe_ueber([Vector2(145.69, 79.75), Vector2(149.85, 68.99), Vector2(142, 63.5), Vector2(121, 61.5), Vector2(106, 52.5), Vector2(100, 27.5), Vector2(100, -0.5)], 30.0)
	pruefe(fels and absf(spieler().global_position.y + 17.4) < 0.6, "Über den Kai an den Kanal vor dem Wassertor (y=%.1f)" % spieler().global_position.y)
	pruefe(orte.has("Drachenhafen"), "Ortsname: Drachenhafen")
	# Vom Nordkai auf den Landungssteg bis an sein Ende (über dem Wasser, nicht hineingefallen)
	var steg := await gehe_ueber([Vector2(100, 17.5), Vector2(108, 17.5), Vector2(122, 17.5)], 20.0)
	pruefe(steg and absf(spieler().global_position.y + 17.4) < 0.5, "Auf dem Landungssteg bis an sein Ende (y=%.1f)" % spieler().global_position.y)
	await gehe_ueber([Vector2(108, 17.5), Vector2(100, 17.5), Vector2(100, -0.5)], 20.0)
	# Über die Krone der Kanalmauer durch das Wassertor in den Untergrundhafen, um das Becken herum und auf der anderen
	# Seite wieder hinaus auf den Ostkai zu den beiden Kränen
	var uh := await gehe_ueber([Vector2(97, -5.5), Vector2(89, -5.5), Vector2(85.5, -1), Vector2(34.5, -1), Vector2(34.5, -18),
			Vector2(85.5, -18), Vector2(89, -13.5), Vector2(97, -13.5)], 30.0)
	pruefe(uh and absf(spieler().global_position.y + 17.4) < 0.5 and orte.has("Untergrundhafen"),
			"Durch den Untergrundhafen auf die andere Seite des Kanals (y=%.1f)" % spieler().global_position.y)
	# am Tretradkran (105, -24.5; Kasten 3,2 × 3,2 m) außen vorbei: der gerade Weg ging mitten durch seinen Kasten, die
	# Figur rutschte nur zufällig um die Ecke und blieb nach wenigen Zentimetern anderem Anlauf daran hängen
	var kraene := await gehe_ueber([Vector2(101, -20), Vector2(103, -21.5), Vector2(107.6, -22.2), Vector2(110, -33), Vector2(116, -41), Vector2(126, -38.5), Vector2(132, -39)], 30.0)
	pruefe(kraene and absf(spieler().global_position.y + 17.4) < 0.5, "Über den Ostkai zu den Kränen (y=%.1f)" % spieler().global_position.y)
	await gehe_ueber([Vector2(126, -38.5), Vector2(116, -41), Vector2(110, -33), Vector2(101, -20), Vector2(97, -13.5), Vector2(89, -13.5), Vector2(85.5, -18),
			Vector2(34.5, -18), Vector2(34.5, -1), Vector2(85.5, -1), Vector2(89, -5.5), Vector2(97, -5.5), Vector2(100, -0.5)], 30.0)
	# Begehbare Gebäude (burgbau.gd, Art ab 10): von draußen durch die Tür hinein, bei mehreren Geschossen die erste
	# Treppe hinauf. Die Lage steht in den Werten des Baus.
	var gebaeude_ok := 0
	var gebaeude_alle := 0
	for bau in current_scene.find_children("*", "Node3D", true, false):
		if not is_instance_valid(bau) or not _ist_burgbau(bau):
			continue
		var w: PackedFloat32Array = bau.gebaeude
		# Torhäuser (Art 4) haben keine Tür unten: man betritt sie aus den Tortürmen (siehe "Tore" oben)
		if w.size() < 12 or int(w[11]) < 10 or int(w[11]) % 10 == 4:
			continue
		gebaeude_alle += 1
		var art := int(w[11]) % 10
		var gr := deg_to_rad(w[2])
		var nx := Vector2(cos(gr), -sin(gr))
		var uz := Vector2(sin(gr), cos(gr))
		if (int(w[11]) / 10) % 10 == 2:
			nx = -nx
			uz = -uz
		var c := Vector2(w[0], w[1])
		var B := w[3] / 2.0
		var L := w[4] / 2.0
		var fb := w[5] + 0.03
		var aus := uz if art == 1 else nx
		var tief := L if art == 1 else B
		var draussen := c + aus * (tief + 2.5)
		await setze(Vector3(draussen.x, maxf(g.hoehe_bei(draussen.x, draussen.y), fb) + 0.4, draussen.y))
		var drin := c + aus * (tief - 1.8)
		var ok := await gehe_ueber([c + aus * (tief + 0.5), drin], 15.0) and absf(spieler().global_position.y - fb) < 0.4
		var geschosse := 1 if art == 1 else maxi(1, int(w[7] / (4.6 if art == 3 else 3.6)))
		if ok and geschosse > 1:
			var gh := w[7] / geschosse
			var iL := L - 0.6
			var iB := B - 0.6
			var lauf := gh * 1.75
			var fuss := -iL + 0.9                 # Fuß der Treppe, davor ein Absatz am Giebel
			var q := -iB + 0.575                  # Mitte der Treppe
			# die Gasse in der Achse entlang bis vor den Giebel, dann am Giebel zur Treppe (die Raumfläche ist voll)
			ok = await gehe_ueber([c, c + uz * (fuss - 0.45), c + uz * (fuss - 0.45) + nx * (q + 1.6), c + uz * (fuss - 0.45) + nx * q], 15.0, 0.3) \
					and await gehe_ueber([c + uz * (fuss + lauf + 1.0) + nx * q], 15.0, 0.4) \
					and absf(spieler().global_position.y - (fb + gh)) < 0.4
		if ok:
			gebaeude_ok += 1
		else:
			print("       Gebäude nicht begehbar: %s (stehe bei %s)" % [bau.name, spieler().global_position.snapped(Vector3.ONE * 0.1)])
	pruefe(gebaeude_alle >= 8 and gebaeude_ok == gebaeude_alle,
			"Begehbare Gebäude: %d von %d durch die Tür betreten, Treppen hinauf" % [gebaeude_ok, gebaeude_alle])
	# Fachwerkhäuser in den Höfen (stadthaeuser.gd, begehbar): durch die Tür, an die Treppe und hinauf ins Obergeschoss
	var hh: Node3D = current_scene.get_node("Drachenstein/Burgen/Hofhaeuser")
	var hh_ok := 0
	var hh_alle := 0
	var hh2_ok := 0
	var hh2_alle := 0
	var hi := 0
	while hi < hh.haeuser.size() and hh_alle < 4:
		var hv: Vector4 = hh.haeuser[hi]
		var hf: int = hh.formen[hi]
		hi += 5
		var tr_l: Array = hh.get_script().treppen(hf)
		if tr_l.is_empty():
			continue
		hh_alle += 1
		var hb: float = hh.FORMEN[hf][0]
		var ht: float = hh.FORMEN[hf][1]
		var ba := Basis(Vector3.UP, deg_to_rad(hv.w))
		var hp := func(x: float, z: float) -> Vector2:
			var q: Vector3 = Vector3(hv.x, 0, hv.z) + ba * Vector3(x, 0, z)
			return Vector2(q.x, q.z)
		var t0: Array = tr_l[0]
		var xc: float = float(t0[0]) * (hb / 2.0 - 0.8)
		var zh: float = t0[1]
		var zv: float = t0[2]
		var vor: Vector2 = hp.call(0.0, ht / 2.0 + 1.6)
		await setze(Vector3(vor.x, hv.y + 0.4, vor.y))
		var ok_h := await gehe_ueber([hp.call(0.0, ht / 2.0 - 1.0), hp.call(0.0, ht / 2.0 - 1.9), hp.call(xc * 0.3, zv + 0.9),
				hp.call(xc, zv + 0.6)], 12.0, 0.4) and await gehe_ueber([hp.call(xc, zh + 0.35)], 15.0, 0.25)
		ok_h = ok_h and absf(spieler().global_position.y - (hv.y + 3.2)) < 0.45
		# mit zweitem Obergeschoss: oben hinten aus dem Loch, an der Rückwand hinüber zum Fuß der nächsten Treppe
		# (sie steigt von hinten nach vorn) und hinauf
		if ok_h and tr_l.size() >= 2:
			hh2_alle += 1
			var t1: Array = tr_l[1]
			var x1: float = float(t1[0]) * (hb / 2.0 - 0.8)
			var zo1: float = t1[1]
			var zf1: float = t1[2]
			var zr: float = maxf(-ht / 2.0 - 0.35 + 0.8, zf1 - 0.6)
			var ok2 := await gehe_ueber([hp.call(0.0, zh + 0.5), hp.call(0.0, zr), hp.call(x1, zr)], 12.0, 0.35) \
					and await gehe_ueber([hp.call(x1, zo1 - 0.4)], 15.0, 0.4)
			if ok2 and absf(spieler().global_position.y - (hv.y + 6.0)) < 0.45:
				hh2_ok += 1
			else:
				ok_h = false
		if ok_h:
			hh_ok += 1
		else:
			print("       Fachwerkhaus nicht hinauf: %s (stehe bei %s)" % [Vector3(hv.x, hv.y, hv.z), spieler().global_position.snapped(Vector3.ONE * 0.1)])
	pruefe(hh_alle >= 3 and hh_ok == hh_alle and hh2_alle >= 1,
			"Fachwerkhäuser: %d von %d durch die Tür betreten und die Treppe hinauf, %d davon auch die zweite Treppe an der Rückwand" % [hh_ok, hh_alle, hh2_ok])
	await setze(Vector3(100, g.hoehe_bei(100, -0.5) + 0.3, -0.5))   # zurück auf den Nordkai für den Weg zur Mole
	# Zurück zum Becken, über den Westkai zum Speicherkai, durch die Molenpforte über Mole und Brücken zu den Inseln
	var mole := await gehe_ueber([Vector2(100, -0.5), Vector2(100, 27.5), Vector2(106, 52.5),
			Vector2(121, 61.5), Vector2(166, 61.5), Vector2(186, 56.5), Vector2(191.5, 47.5), Vector2(191.5, 17.5), Vector2(191.5, -8.5), Vector2(201, -10),
			Vector2(212, -10), Vector2(292, -15.5), Vector2(300, -15), Vector2(382, 22), Vector2(450, 55)], 30.0)
	pruefe(mole and spieler().global_position.y > -18.5, "Durch die Molenpforte über Mole und Brücken zu den Inseln")
	pruefe(orte.has("Schwarzer Bergfried"), "Ortsname beim Betreten: Schwarzer Bergfried")
	# Landwege: durch das Nordtor herein und hinab in die Stadt; durch das Südtor in die Stadt
	await setze(Vector3(-50.34, g.hoehe_bei(-50.34, 189.94) + 0.3, 189.94))
	pruefe(await gehe_ueber([Vector2(-35.37, 188.04), Vector2(-26.41, 186.63), Vector2(-17, 186.53), Vector2(-8.3, 190.19), Vector2(-2.56, 198.79), Vector2(4.28, 208.32), Vector2(6.83, 214.84), Vector2(14.66, 224.28), Vector2(28.09, 232.25), Vector2(47.75, 238.38), Vector2(67.97, 239.07)], 30.0) and orte.has("Festungsstadt"), "Landweg: durch das Nordtor in die Stadt")
	await setze(Vector3(240.5, g.hoehe_bei(240.5, 118) + 0.3, 118))   # auf dem Küstenweg vor dem Südtor
	pruefe(await gehe_ueber([Vector2(242, 98), Vector2(236, 95), Vector2(230.88, 93.94), Vector2(222.35, 92.29), Vector2(214.01, 101.38), Vector2(198.29, 106.37), Vector2(178.2, 107.34), Vector2(168.69, 106.1)], 30.0), "Landweg: durch das Südtor in die Stadt")
	# Gravemarch nach dem Grundriss: von der Brückenpforte bis in den Burghof, durch Zwinger und geknicktes Tor
	var esme: Node3D = current_scene.get_node("Personen/TorwacheGravemarch")
	await setze(esme.global_position + Vector3(-2, 0.3, 0))
	var gm_mitte := Vector2(-600, -205)
	var labyrinth := []
	for punkt in [Vector2(58, -44), Vector2(45, -28), Vector2(35, -8), Vector2(32.5, 18), Vector2(20, 16), Vector2(0, 10),
			Vector2(-11, 8), Vector2(-11, 14.2), Vector2(-17.5, 14.2), Vector2(-17.5, 19), Vector2(-10, 24)]:
		labyrinth.append(gm_mitte + punkt)
	var im_hof := await gehe_ueber([Vector2(esme.global_position.x - 4, esme.global_position.z + 4)] + labyrinth)
	pruefe(im_hof and absf(spieler().global_position.y + 4.0) < 0.6, "Gravemarch: über die Brücke durch das Labyrinth bis in den Burghof")
	await setze(Vector3(-560, g.hoehe_bei(-560, -200) + 0.5, -200))
	pruefe(orte.has("Gravemarch"), "Ortsname beim Betreten: Gravemarch")
	await setze(Vector3(-650, 70.5, -364))
	pruefe(orte.has("Gravecrest"), "Ortsname beim Betreten: Gravecrest")

	# Meer: Wer hineinfällt, landet wieder an Land
	meldungen.clear()
	await setze(Vector3(420, -15, -150))
	for i in 120: await physics_frame
	pruefe(spieler().global_position.y > -19.0 and meldungen.has("Das Wächtermeer ist zu kalt zum Schwimmen."), "Aus dem Meer zurückgesetzt")
	meldungen.clear()
	await setze(Vector3(-895, 200, 0))
	pruefe(spieler().global_position.x > -880.0 and meldungen.size() > 0, "Am Rand der Region zurückgesetzt")

	# Personen der Region mit echter Taste E
	for eintrag in [["Bergwaechter", Vector3(-1.5, 0, 0)], ["Lotsin", Vector3(0, 0, 1.5)],
			["TorwacheGravecrest", Vector3(1.5, 0, 0)], ["PersonenAmBoden/Haendlerin", Vector3(0, 0, 1.6)],
			["TorwacheGravemarch", Vector3(1.0, 0, 1.0)], ["ArchivarinGravemarch", Vector3(0, 0, -1.4)]]:
		var person = current_scene.get_node("Personen/" + eintrag[0])
		var ziel: Vector3 = person.global_position + eintrag[1]
		ziel.y = maxf(ziel.y, g.hoehe_bei(ziel.x, ziel.z)) + 0.3
		await setze(ziel)
		await druecke(KEY_E)
		var offen: bool = D.aktiv
		# Alle Fragen durchgehen: immer die erste, bis nur noch der Abschied übrig ist.
		var n := 0
		while D.aktiv and n < 30:
			await druecke(KEY_1 if n < 6 else KEY_4)
			n += 1
		if D.aktiv: D.beende()
		pruefe(offen and person.visible, "Mit E angesprochen: " + person.anzeige_name)

	# Karte
	await setze(Vector3(0, 14.3, 46))
	var hud = current_scene.get_node("HUD")
	await druecke(KEY_M)
	pruefe(hud.get_node("%Karte").visible, "Karte mit M geöffnet")
	await process_frame
	var bild: TextureRect = hud.get_node("%KarteBild")
	var marke: Label = hud.get_node("%KarteMarke")
	var massstab := minf(bild.size.x / bild.texture.get_width(), bild.size.y / bild.texture.get_height())
	var versatz := (bild.size - bild.texture.get_size() * massstab) / 2.0
	var erwartet := bild.position + versatz + (Vector2(272, 491) + Vector2(spieler().global_position.x, spieler().global_position.z) / 5.0) * massstab
	pruefe((marke.position + marke.size / 2.0).distance_to(erwartet) < 2.0, "Markierung auf der Karte bei Drachenstein")
	await druecke(KEY_M)
	pruefe(not hud.get_node("%Karte").visible, "Karte mit M geschlossen")

	# Speichern und Laden in der Region
	var gm := Vector3(-560, g.hoehe_bei(-560, -205) + 0.2, -205)
	await setze(gm)
	pruefe(SP.speichern("1"), "In Gravemarch gespeichert")
	await setze(Vector3(0, 14.3, 46))
	await wechsle(func(): SP.laden("1"))
	pruefe(spieler().global_position.distance_to(gm) < 1.0, "Geladen: wieder vor Gravemarch")

	# Umzug eines Spielstands aus Akt I (Version 1, Hof als eigene Szene)
	var alt := {
		"version": 1,
		"spielstand": {"spieler_name": "Alt", "rang": 1, "flags": {"geloebnis": true, "aufgabe_steine": true},
			"zaehler": {"bruchsteine": 1}, "akte": [], "aufgehoben": ["/root/Hof/Bauhof/Bruchstein1"]},
		"spielzeit": {"jahr": 1750, "tag": 1, "minuten": 600},
		"spieler": {"position": [-10, 0, 10], "koerper": 0, "kamera": [0, 0]},
	}
	var datei := FileAccess.open(SP._pfad("2"), FileAccess.WRITE)
	datei.store_string(JSON.stringify(alt))
	datei.close()
	await wechsle(func(): SP.laden("2"))
	var steine := get_nodes_in_group("interagierbar").filter(func(n): return n.get("zaehler_name") == "bruchsteine")
	pruefe(steine.size() == 2 and not current_scene.has_node("BurgHof/Bauhof/Bruchstein1"), "Alter Spielstand: aufgehobener Stein bleibt weg")
	pruefe(spieler().global_position.distance_to(hp(-10, 0, 10)) < 1.0 and S.spieler_name == "Alt", "Alter Spielstand: Position im Hof (jetzt im Ordensvorwerk) stimmt")

	print("\nFehler: ", fehler)
	quit(fehler)


## Simulierte Zeit in Millisekunden (gezählte Physikschritte). Wanduhrzeit lief unter Last schneller als das Spiel:
## Die Figur kam in „3 Sekunden“ weniger weit, Wartezeiten liefen ab, bevor genug geschah (wackelnde Prüfungen).
func _sim_ms() -> int:
	return Engine.get_physics_frames() * 1000 / Engine.physics_ticks_per_second
