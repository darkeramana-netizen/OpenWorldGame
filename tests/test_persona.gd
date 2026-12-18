extends SceneTree
## Figurenbaukasten (Engine-Modul PERSONA, PersonaKoerper; szenen/figuren/persona_bau.gd): Körper aus Reglern mit
## Skelett für die Animationen, natürliche Größe, Gesichtsregler, Animation läuft.
## Aufruf: godot --headless --path . --script res://tests/test_persona.gd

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
	var t := Time.get_ticks_msec()
	pruefe(PersonaBau.bereit(), "Engine-Modul PERSONA und Daten geladen (%d ms)" % (Time.get_ticks_msec() - t))
	if not PersonaBau.bereit():
		_ende()
		return
	pruefe(PersonaBau.regler().size() > 200 and PersonaBau.makro().size() == 11, "Regler: %d Einzelregler, %d Makro-Regler" % [PersonaBau.regler().size(), PersonaBau.makro().size()])
	PersonaBau.baue({"geschlecht": 1.0, "alter": 30}).free()     # erster Bau lädt die Haut (einmal je Haut)
	t = Time.get_ticks_usec()
	var mann := PersonaBau.baue({"geschlecht": 1.0, "alter": 30})
	var ms := float(Time.get_ticks_usec() - t) / 1000.0
	var skelett: Skeleton3D = mann.get_node("Armature/Skeleton3D")
	# 65 Knochen der Animationen und 6 Teilknochen (Schulter, oberer Ober- und Unterarm je Seite, PERSONA Phase 1)
	pruefe(skelett.get_bone_count() == 71 and skelett.find_bone("Head") >= 0 and skelett.find_bone("index_02_l") >= 0, "Skelett der Animationen (65 Knochen) und 6 Teilknochen")
	# Präsentationshaltung: Arme hängen statt der A-Haltung der Bindung (Hand tiefer und näher am Körper)
	var vorzeigen := PersonaBau.baue({"geschlecht": 0.0, "alter": 30})
	var sk_v: Skeleton3D = vorzeigen.get_node("Armature/Skeleton3D")
	var i_hand := sk_v.find_bone("hand_l")
	var ko_v: MeshInstance3D = sk_v.get_node("Koerper")
	var hand_bind := Vector3.ZERO
	for b in ko_v.skin.get_bind_count():
		if ko_v.skin.get_bind_name(b) == &"hand_l":
			hand_bind = ko_v.skin.get_bind_pose(b).affine_inverse().origin
	var schulter := sk_v.get_bone_global_rest(sk_v.find_bone("upperarm_l")).origin
	var ap_v := PersonaBau.praesentieren(vorzeigen)
	# globale Lage aus den lokalen Posen (außerhalb des Baums rechnet das Skelett sie nicht nach)
	var global_aus_posen := func(k: int) -> Transform3D:
		var tr := Transform3D.IDENTITY
		while k >= 0:
			tr = sk_v.get_bone_pose(k) * tr
			k = sk_v.get_bone_parent(k)
		return tr
	var hand_v: Vector3 = (global_aus_posen.call(i_hand) as Transform3D).origin
	schulter = (global_aus_posen.call(sk_v.find_bone("upperarm_l")) as Transform3D).origin
	# Winkel des Arms zur Senkrechten: A-Haltung der Bindung rund 45°, hängend unter 20°
	var winkel := func(h: Vector3) -> float: return rad_to_deg((h - schulter).angle_to(Vector3.DOWN))
	pruefe(ap_v and winkel.call(hand_v) < 20.0 and winkel.call(hand_bind) > 30.0,
		"Präsentationshaltung: Arm %.0f° von der Senkrechten statt %.0f° in der Bindung" % [winkel.call(hand_v), winkel.call(hand_bind)])
	# natürlich und entspannt: Gewicht auf einem Bein (Hüfte über dem Standbein höher, Schultern gegenläufig)
	var hoehe_v := func(k: String) -> float: return (global_aus_posen.call(sk_v.find_bone(k)) as Transform3D).origin.y
	var huefte_v: float = hoehe_v.call("thigh_r") - hoehe_v.call("thigh_l")
	var schulter_v: float = hoehe_v.call("upperarm_r") - hoehe_v.call("upperarm_l")
	# (PULSE, PulseStand: das Spielbein links ist vorgestellt)
	var fuss_v := func(k: String) -> Vector3: return (global_aus_posen.call(sk_v.find_bone(k)) as Transform3D).origin
	var vor_v: float = (fuss_v.call("foot_l") as Vector3).z
	PersonaBau.praesentieren(vorzeigen, PersonaBau.PRAESENTATION, 1.0, {}, 0)     # (auf beiden Beinen zum Vergleich)
	vor_v -= (fuss_v.call("foot_l") as Vector3).z
	pruefe(huefte_v > 0.01 and schulter_v < 0.0 and vor_v > 0.06,
		"Präsentationshaltung mit Standbein: Hüfte %+.1f cm, Schulter %+.1f cm, Spielfuß %.0f cm vorgestellt"
		% [huefte_v * 100.0, schulter_v * 100.0, vor_v * 100.0])
	vorzeigen.free()
	var teil := skelett.get_node_or_null("Teilknochen")
	pruefe(teil != null and int(teil.call("anzahl")) == 6 and skelett.find_bone("upperarm_oben_r") >= 0 and
		skelett.get_bone_parent(skelett.find_bone("lowerarm_oben_l")) == skelett.find_bone("upperarm_l"), "Teilknochen mit Modifikator (6)")
	var koerper: MeshInstance3D = skelett.get_node("Koerper")
	pruefe(koerper.mesh != null and koerper.skin != null and koerper.skin.get_bind_count() == 71, "Körper mit Bindung an alle Knochen")
	pruefe(ms < 60.0, "Ein Mensch in %.1f ms gebaut (Haut schon geladen)" % ms)
	# Muskelrelief (Menschenmodell M2): im Hautshader je Figur nach Muskeln, Fett und Geschlecht
	var hm: Material = koerper.mesh.surface_get_material(0)
	var stark := PersonaBau.muskelrelief({"geschlecht": 1.0, "alter": 30, "muskeln": 0.9, "gewicht": 0.4})
	var dick := PersonaBau.muskelrelief({"geschlecht": 1.0, "alter": 30, "muskeln": 0.5, "gewicht": 0.95})
	var weib := PersonaBau.muskelrelief({"geschlecht": 0.0, "alter": 30, "muskeln": 0.6, "gewicht": 0.4})
	var kl := PersonaBau.muskelrelief({"geschlecht": 1.0, "alter": 6, "muskeln": 0.9, "gewicht": 0.4})
	pruefe(hm is ShaderMaterial and (hm as ShaderMaterial).get_shader_parameter("muskel_tex") != null
		and stark.x > 0.8 and stark.y == 0.0 and dick.x < 0.1 and weib.x == 0.0 and weib.y > 0.3 and kl.x == 0.0,
		"Muskelrelief in der Haut: kräftig %s, dick %s, Frau %s, Kind %s" % [stark, dick, weib, kl])
	# Körperbehaarung (Menschenmodell M3): Maske mit Rang je Haar, Behaarung je Figur
	var kh_m := PersonaBau.koerperhaar({"geschlecht": 1.0, "alter": 35, "behaarung": 0.9})
	var kh_w := PersonaBau.koerperhaar({"geschlecht": 0.0, "alter": 30, "behaarung": 0.9})
	var kh_j := PersonaBau.koerperhaar({"geschlecht": 1.0, "alter": 15, "behaarung": 0.9})
	var kh_k := PersonaBau.koerperhaar({"geschlecht": 1.0, "alter": 9, "behaarung": 0.9})
	var maske_ok := false
	if hm is ShaderMaterial and (hm as ShaderMaterial).get_shader_parameter("koerperhaar_maske") is Texture2D:
		maske_ok = ((hm as ShaderMaterial).get_shader_parameter("koerperhaar_maske") as Texture2D).resource_path.ends_with(
			"haut_koerperhaar.png") and float((hm as ShaderMaterial).get_shader_parameter("koerperhaar")) > 0.0
	pruefe(maske_ok and kh_m.x > 0.85 and kh_m.y == 1.0 and kh_w.x < 0.65 and kh_w.y == 0.0
		and kh_j.x > 0.0 and kh_j.x < kh_m.x and kh_k.x == 0.0,
		"Körperbehaarung: Mann %s, Frau %s, Junge 15 %s, Kind %s" % [kh_m, kh_w, kh_j, kh_k])
	var h_mann := float(mann.get_meta("natur_hoehe"))
	var frau := PersonaBau.baue({"geschlecht": 0.0, "alter": 30})
	var kind := PersonaBau.baue({"geschlecht": 0.5, "alter": 8})
	_pruefe_genitalien(hm, frau, kind)
	var h_frau := float(frau.get_meta("natur_hoehe"))
	var h_kind := float(kind.get_meta("natur_hoehe"))
	pruefe(h_mann > 1.65 and h_mann < 1.85 and h_frau < h_mann - 0.05 and h_kind < 1.35, "Natürliche Größe: Mann %.2f m, Frau %.2f m, Kind %.2f m" % [h_mann, h_frau, h_kind])
	# Gesichtsregler: Nase breiter ändert nur wenige Ecken
	var regler := PersonaBau.ziele_aus_reglern({"nose-scale-horiz-decr|incr": 1.0})
	pruefe(regler.has("nose/nose-scale-horiz-incr"), "Regler „Nase schmal/breit“ wirkt auf das Ziel")
	var breit := PersonaBau.baue({"geschlecht": 1.0, "alter": 30}, regler)
	var a: PackedVector3Array = (koerper.mesh as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var b: PackedVector3Array = ((breit.get_node("Armature/Skeleton3D/Koerper") as MeshInstance3D).mesh as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var anders := 0
	for i in a.size():
		anders += 1 if a[i].distance_to(b[i]) > 0.0001 else 0
	pruefe(anders > 50 and anders < 1500, "Nase breiter: %d von %d Ecken bewegt" % [anders, a.size()])
	# Anhänge folgen der Form: Haar auf einem breiteren Kopf sitzt anders
	pruefe(PersonaBau.anhaenge("haare").size() >= 8 and PersonaBau.anhaenge("brauen").size() >= 10 and PersonaBau.augenfarben().size() >= 5,
		"Anhänge: %d Frisuren, %d Brauen, %d Wimpern, %d Augenfarben" % [PersonaBau.anhaenge("haare").size(),
		PersonaBau.anhaenge("brauen").size(), PersonaBau.anhaenge("wimpern").size(), PersonaBau.augenfarben().size()])
	var mit := ["augen/augen", "haare/short02", "brauen/eyebrow001"]
	var k1 := PersonaBau.baue({"geschlecht": 1.0}, {}, null, mit)
	var k2 := PersonaBau.baue({"geschlecht": 1.0}, PersonaBau.ziele_aus_reglern({"head-scale-horiz-decr|incr": 1.0}), null, mit)
	var h1: MeshInstance3D = k1.get_node("Armature/Skeleton3D/Haare_short02")
	var h2: MeshInstance3D = k2.get_node("Armature/Skeleton3D/Haare_short02")
	pruefe(h1 != null and h1.skin != null and k1.get_node_or_null("Armature/Skeleton3D/Augen_augen") != null, "Haar, Augen und Brauen am Skelett")
	var breite := func(m: MeshInstance3D) -> float: return (m.mesh as ArrayMesh).get_aabb().size.x
	pruefe(breite.call(h2) > breite.call(h1) + 0.005, "Breiterer Kopf: das Haar wird mit breiter (%.1f → %.1f cm)" % [breite.call(h1) * 100.0, breite.call(h2) * 100.0])
	k1.free()
	k2.free()
	# Haar- und Bartkarten (Stufe 3): da, mit Leithaar und Stelle je Ecke; nah weht das Haar im Wind
	pruefe(PersonaBau.haarkarten("haare/long01") != "" and PersonaBau.bartkarten("voll") != "" and PersonaBau.bartkarten("kurz") != "",
		"Haarkarten zu den Frisuren, Bartkarten voll und kurz")
	if ClassDB.class_exists("HaarStraenge"):
		var spitzen := []
		var fehler := 0.0
		var leit := 0
		for wind in [Vector3.ZERO, Vector3(9, 0, 0)]:
			var k := PersonaBau.baue({"geschlecht": 0.0}, {}, null, ["haarform/long01", "haarkarten/long01", "bartkarten/voll", "bartschatten/haut"])
			root.add_child(k)
			var sk: Skeleton3D = k.get_node("Armature/Skeleton3D")
			var bart := sk.get_node_or_null("Bartkarten_vollbart") as MeshInstance3D
			if wind == Vector3.ZERO:
				pruefe(bart != null and bart.visible and sk.get_node_or_null("Bartschatten_haut") != null, "Bartkarten und Bartschatten am Skelett")
			if wind == Vector3.ZERO:
				_pruefe_leithaar_daten(sk)
				_pruefe_haaransatz()
				_pruefe_groom()
				_pruefe_groom_bart()
				_pruefe_atlas(sk)
				_pruefe_tiefe(sk)
			var haar := Figur.haar_karten_einrichten(sk)
			pruefe(haar != null, "Haarkarten in Bewegung eingerichtet (Wind %.0f m/s)" % wind.length())
			if haar == null:
				k.free()
				continue
			leit = haar.leit_anzahl()
			haar.set("wind", wind)
			for i in 90:
				await process_frame
			var l: PackedVector3Array = haar.leithaare()
			var m := Vector3.ZERO
			for i in range(Figur.KARTEN_PUNKTE - 1, l.size(), Figur.KARTEN_PUNKTE):
				m += l[i]
			spitzen.append(m / (l.size() / Figur.KARTEN_PUNKTE))
			fehler = maxf(fehler, haar.laengenfehler())
			var mat := haar.get("ziel") as ShaderMaterial
			var mat_f: ShaderMaterial = haar.get_meta("form_material") if haar.has_meta("form_material") else null
			pruefe(mat_f != null and mat_f.get_shader_parameter("leit_versatz") == mat.get_shader_parameter("leit_versatz"),
				"Die Haarform unter den Karten folgt denselben Leithaaren")
			pruefe(mat != null and mat.get_shader_parameter("leit_versatz") is Texture2D and int(mat.get_shader_parameter("leit_punkte")) == Figur.KARTEN_PUNKTE,
				"Versatz der Leithaare geht an das Material der Karten")
			var saum := mat.next_pass as ShaderMaterial if mat != null else null
			pruefe(saum != null and saum != (PersonaBau.haar_material(Color(0.45, 0.28, 0.15)) as ShaderMaterial).next_pass
				and saum.get_shader_parameter("leit_versatz") == mat.get_shader_parameter("leit_versatz"),
				"Der weiche Saum der Karten (zweiter Durchgang) folgt denselben Leithaaren, je Figur eigen")
			k.free()
		if spitzen.size() == 2:
			var weg: float = (spitzen[1] - spitzen[0]).x
			pruefe(leit > 200 and weg > 0.02 and fehler < 0.01,
				"Wind 9 m/s: Spitzen im Mittel %.1f cm mit dem Wind (%d Leithaare aus den Karten, Längenfehler %.1f mm)" % [weg * 100.0, leit, fehler * 1000.0])
	# Animation: die Hand bewegt sich gegenüber der Ruhehaltung
	root.add_child(mann)
	var an := AnimationPlayer.new()
	mann.add_child(an)
	an.add_animation_library("", Figur._animationen_mensch())
	an.play("Walk")
	var hand := skelett.find_bone("hand_l")
	var vorher := skelett.get_bone_global_pose(hand).origin
	for i in 20:
		await process_frame
	var nachher := skelett.get_bone_global_pose(hand).origin
	pruefe(vorher.distance_to(nachher) > 0.05, "Gehen bewegt das Skelett (Hand %.2f m)" % vorher.distance_to(nachher))
	for n in [frau, kind, breit]:
		n.free()
	_pruefe_wetterhaut()
	_pruefe_gebrauch()
	_pruefe_kleidung_passung()
	_pruefe_stand_wache()
	_ende()


## Haut mit Wetter, Alter und Arbeit (Musterecke Menschen): Zonen im Hautshader, Werte aus Alter und Beruf
func _pruefe_wetterhaut() -> void:
	var z := RandomNumberGenerator.new()
	z.seed = 7
	var knecht := PersonaBau.wetter_fuer(55.0, "knecht", z)
	var magd := PersonaBau.wetter_fuer(20.0, "magd", z)
	var schmied := PersonaBau.wetter_fuer(40.0, "schmied", z)
	pruefe(float(knecht["braeune"]) > float(magd["braeune"]) and float(knecht["falten"]) > float(magd["falten"])
		and float(schmied["roete"]) >= 0.55 and float(knecht["schmutz"]) > 0.3,
		"Wetterwerte: alter Knecht brauner und faltiger als junge Magd, Schmied rot vom Feuer, Knecht schmutzige Hände")
	var k := PersonaBau.baue({"geschlecht": 1.0, "alter": 55}, {}, null, [], "brownlight", Color(0.3, 0.2, 0.1), knecht)
	var haut := (k.get_node("Armature/Skeleton3D/Koerper") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	var zonen: Variant = haut.get_shader_parameter("zonen_tex") if haut != null else null
	pruefe(haut != null and zonen is Texture2D and absf(float(haut.get_shader_parameter("braeune"))
		- snappedf(float(knecht["braeune"]), 0.1)) < 0.001 and float(haut.get_shader_parameter("falten")) > 0.5,
		"Haut des Knechts: Zonenkarte und seine Werte im Hautshader")
	if zonen is Texture2D:
		var bild := (zonen as Texture2D).get_image()
		bild.decompress()
		var sonne := 0
		for i in 2000:
			if bild.get_pixel(i * 37 % bild.get_width(), i * 53 % bild.get_height()).r > 0.5:
				sonne += 1
		pruefe(sonne > 100 and sonne < 900, "Zonenkarte: Sonnenzone %d von 2000 Proben (Gesicht, Hals, Hände)" % sonne)
	k.free()


## Leithaar und Stelle je Ecke kommen in voller Genauigkeit an (CUSTOM0, Float): Eckfarben haben nur 8 Bit, damit
## fielen je rund vier Leithaare auf dieselbe Nummer (Fehler bis 3.12.2026). Jedes Leithaar der Frisur muss mit
## eigenen Karten vertreten sein.
func _pruefe_leithaar_daten(sk: Skeleton3D) -> void:
	var karten := sk.get_node_or_null("Haarkarten_long01") as MeshInstance3D
	var form := sk.get_node_or_null("Haarform_long01") as MeshInstance3D
	if karten == null:
		pruefe(false, "Haarkarten long01 am Skelett")
		return
	var arr := (karten.mesh as ArrayMesh).surface_get_arrays(0)
	var d = arr[Mesh.ARRAY_CUSTOM0]
	var ecken: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	if not d is PackedFloat32Array or (d as PackedFloat32Array).size() != ecken.size() * 4:
		pruefe(false, "Leithaar-Daten der Karten in CUSTOM0 (Float)")
		return
	var nummern := {}
	var hoechste := -1
	var ganz := true
	var schwerpunkt := {}
	for i in ecken.size():
		var h: float = d[4 * i + 1]
		ganz = ganz and absf(h - roundf(h)) < 1e-3 and d[4 * i + 3] > 0.5
		nummern[int(roundf(h))] = true
		hoechste = maxi(hoechste, int(roundf(h)))
		var schl := int(roundf(h)) * 32 + mini(31, int(d[4 * i] * 32.0))
		if not schwerpunkt.has(schl):
			schwerpunkt[schl] = [Vector3.ZERO, 0]
		schwerpunkt[schl][0] += ecken[i]
		schwerpunkt[schl][1] += 1
	# Streuung der Ecken um ihr Leithaar (Mittel je Leithaar und 1/32 der Länge): mit der alten 8-Bit-Nummer lagen hier
	# Strähnen von vier Leithaaren zusammen
	var streu := 0.0
	for i in ecken.size():
		var schl := int(roundf(d[4 * i + 1])) * 32 + mini(31, int(d[4 * i] * 32.0))
		streu += ecken[i].distance_to(schwerpunkt[schl][0] / float(schwerpunkt[schl][1]))
	streu /= float(ecken.size())
	var form_d = (form.mesh as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0] if form != null else null
	pruefe(ganz and nummern.size() == hoechste + 1 and nummern.size() >= 300 and form_d is PackedFloat32Array,
		"Leithaar je Ecke genau (CUSTOM0): %d Leithaare mit eigenen Karten, Nummern lückenlos, Haarform mit Daten" % nummern.size())
	pruefe(streu < 0.012, "Ecken liegen bei ihrem Leithaar (mittlere Streuung %.1f mm)" % (streu * 1000.0))


## Groom-Frisur (docs/persona-groom.md, K7): Karten mit eigenem Atlas und den Werten aus der Beschreibung, die
## Kopfhaut im Hautmaterial (keine Schicht, keine Haarform); alte Frisuren unverändert; die Karten bewegen sich
func _pruefe_groom() -> void:
	var g := PersonaBau.groom_frisuren("m")
	pruefe(g.has("haare/kurz_natur") and not PersonaBau.groom_frisuren("w").has("haare/kurz_natur"),
		"Groom-Frisuren geladen (Männer: %s)" % [g])
	pruefe(PersonaBau.frisur_teile("haare/kurz_natur") == ["haarkarten/kurz_natur"]
		and PersonaBau.frisur_teile("haare/short02").size() == 3,
		"Teile je Frisur: Groom nur Karten, alte Frisur Haarform, Karten und Kopfhaut")
	var farbe := Color(0.3, 0.2, 0.12)
	var k := PersonaBau.baue({"geschlecht": 1.0}, {}, null, PersonaBau.frisur_teile("haare/kurz_natur"), "brownlight", farbe)
	var sk: Skeleton3D = k.get_node("Armature/Skeleton3D")
	var karten := sk.get_node_or_null("Haarkarten_kurz_natur") as MeshInstance3D
	var ecken := 0
	var gross := Vector3.ZERO
	var mat: ShaderMaterial = null
	if karten != null:
		ecken = (karten.mesh as ArrayMesh).surface_get_array_len(0)
		gross = karten.mesh.get_aabb().size
		mat = karten.mesh.surface_get_material(0) as ShaderMaterial
	pruefe(ecken > 50000 and gross.x < 0.3 and gross.y < 0.3 and gross.z < 0.3,
		"Groom-Karten am Kopf: %d Ecken, Ausdehnung %.2f × %.2f × %.2f m" % [ecken, gross.x, gross.y, gross.z])
	var atlas := ""
	if mat != null and mat.get_shader_parameter("farbe_tex") is Texture2D:
		atlas = (mat.get_shader_parameter("farbe_tex") as Texture2D).resource_path
	pruefe(mat != null and atlas.ends_with("groom/kurz_natur_farbe.png") and is_equal_approx(float(mat.get_shader_parameter("mip_ausgleich")), 0.5)
		and bool(mat.get_shader_parameter("normale_fest")) and is_equal_approx(float(mat.get_shader_parameter("glanz_r")), 0.6)
		and mat.next_pass != null and bool((mat.next_pass as ShaderMaterial).get_shader_parameter("normale_fest")),
		"Groom-Material: eigener Atlas, Werte aus der Beschreibung (auch im Saum)")
	var haut := (sk.get_node("Koerper") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	pruefe(haut != null and haut.resource_name == "Haut" and haut.get_shader_parameter("kopfhaut_maske") is Texture2D
		and haut.get_shader_parameter("bart_maske") == null and haut.get_shader_parameter("albedo_tex") is Texture2D
		and is_equal_approx(float(haut.get_shader_parameter("rauheit")), 0.65)
		and is_equal_approx(float(haut.get_shader_parameter("sss_staerke")), 0.35)
		and sk.get_node_or_null("Kopfhaut_kurz_natur") == null and sk.get_node_or_null("Haarform_kurz_natur") == null,
		"Kopfhaut im Hautshader (Maske, Albedo, Rauheit, SSS wie die Haut), keine Schicht und keine Haarform")
	var alt := PersonaBau.baue({"geschlecht": 1.0}, {}, null, PersonaBau.frisur_teile("haare/short02"), "brownlight", farbe)
	var alt_haut := (alt.get_node("Armature/Skeleton3D/Koerper") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	var alt_mat := (alt.get_node("Armature/Skeleton3D/Haarkarten_short02") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	pruefe(alt_haut != null and alt_haut.get_shader_parameter("kopfhaut_maske") == null
		and alt_mat.get_shader_parameter("mip_ausgleich") in [null, 0.0]
		and alt_mat.get_shader_parameter("normale_fest") in [null, false], "Alte Frisur unverändert (Haut ohne Kopfhaut, Haarshader wie bisher)")
	alt.free()
	var bewegt := Figur.haar_karten_einrichten(sk)
	pruefe(bewegt != null, "Groom-Karten bewegen sich mit (Leithaare aus den Büscheln)")
	k.free()


## Groom-Bärte (docs/persona-groom.md, B2): Stoppeln und Kurzbart als Maske im Hautshader, keine Fläche; mit der
## Groom-Frisur beide Masken in einem Material; im Spiel tragen einige Männer Stoppeln oder Kurzbart, Frauen nie
func _pruefe_groom_bart() -> void:
	var baerte := PersonaBau.groom_baerte()
	pruefe(baerte.has("groombart/bart_stoppeln") and baerte.has("groombart/bart_kurz"), "Groom-Bärte geladen: %s" % [baerte])
	pruefe(not PersonaBau.groom_frisuren().has("haare/bart_stoppeln"), "Bärte zählen nicht als Frisur")
	var farbe := Color(0.2, 0.14, 0.1)
	var k := PersonaBau.baue({"geschlecht": 1.0}, {}, null, ["augen/augen", "groombart/bart_stoppeln"], "brownlight", farbe)
	var sk: Skeleton3D = k.get_node("Armature/Skeleton3D")
	var haut := (sk.get_node("Koerper") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	var maske: Variant = haut.get_shader_parameter("bart_maske") if haut != null else null
	pruefe(haut != null and haut.resource_name == "Haut" and maske is Texture2D
		and (maske as Texture2D).resource_path.ends_with("groom/bart_stoppeln_haut.png")
		and haut.get_shader_parameter("kopfhaut_maske") == null
		and (haut.get_shader_parameter("bart_farbe") as Color).is_equal_approx(Color(farbe.r * 0.85, farbe.g * 0.85, farbe.b * 0.85)),
		"Stoppeln im Hautshader (Maske, Bartfarbe = Haarfarbe × bart_ton)")
	pruefe(maske is Texture2D and (maske as Texture2D).get_image().has_mipmaps(),
		"Bartmaske mit Mipmaps (sonst flimmern die Haare in der Ferne)")
	var flaechen := 0
	for c in sk.get_children():
		if c is MeshInstance3D and String(c.name).to_lower().contains("bart"):
			flaechen += 1
	pruefe(flaechen == 0, "Groom-Bart ohne eigene Fläche (%d Bartknoten)" % flaechen)
	# Maske: Deckung nur im Gesicht unten, im Mittel dünn (einzelne Haare, kein Schleier)
	var bild := Image.load_from_file(ProjectSettings.globalize_path("res://modelle/figuren/persona/groom/bart_stoppeln_haut.png"))
	var summe := 0.0
	var belegt := 0
	for y in range(0, bild.get_height(), 8):
		for x in range(0, bild.get_width(), 8):
			var v := bild.get_pixel(x, y).r
			summe += v
			belegt += 1 if v > 0.02 else 0
	var anteil := float(belegt) / float((bild.get_height() / 8) * (bild.get_width() / 8))
	pruefe(anteil > 0.002 and anteil < 0.06 and summe / float(belegt) < 0.5,
		"Stoppelmaske: %.1f %% des UV belegt, mittlere Deckung %.2f" % [anteil * 100.0, summe / float(maxi(belegt, 1))])
	k.free()
	var beide := PersonaBau.baue({"geschlecht": 1.0}, {}, null, PersonaBau.frisur_teile("haare/kurz_natur") + ["groombart/bart_kurz"],
		"brownlight", farbe)
	var h2 := (beide.get_node("Armature/Skeleton3D/Koerper") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	pruefe(h2 != null and h2.get_shader_parameter("kopfhaut_maske") is Texture2D and h2.get_shader_parameter("bart_maske") is Texture2D,
		"Groom-Frisur und Kurzbart: beide Masken in einem Hautmaterial")
	beide.free()
	# Vollbart aus dem Groom (B3): Karten mit eigenem Atlas am Skelett, Wurzeln als Maske in der Haut, mit der Frisur
	# beide Masken
	pruefe(PersonaBau.ist_groom_bart("bartkarten/bart_voll") and not PersonaBau.ist_groom_bart("bartkarten/voll"),
		"Groom-Vollbart erkannt, alte Bartkarten nicht")
	var voll := PersonaBau.baue({"geschlecht": 1.0}, {}, null, PersonaBau.frisur_teile("haare/kurz_natur") + ["bartkarten/bart_voll"],
		"brownlight", farbe)
	var vsk: Skeleton3D = voll.get_node("Armature/Skeleton3D")
	var vk := vsk.get_node_or_null("Bartkarten_bart_vollbart") as MeshInstance3D
	var vmat: ShaderMaterial = vk.mesh.surface_get_material(0) as ShaderMaterial if vk != null else null
	var vatlas := ""
	if vmat != null and vmat.get_shader_parameter("farbe_tex") is Texture2D:
		vatlas = (vmat.get_shader_parameter("farbe_tex") as Texture2D).resource_path
	var vgross := vk.mesh.get_aabb().size if vk != null else Vector3.ZERO
	pruefe(vk != null and vk.visible and vatlas.ends_with("groom/bart_voll_farbe.png") and vgross.y > 0.06 and vgross.y < 0.2
		and (vk.mesh as ArrayMesh).surface_get_array_len(0) > 5000,
		"Vollbart-Karten am Skelett mit eigenem Atlas (Höhe %.2f m)" % vgross.y)
	var vh := (vsk.get_node("Koerper") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	var vm: Variant = vh.get_shader_parameter("bart_maske") if vh != null else null
	pruefe(vh != null and vm is Texture2D and (vm as Texture2D).resource_path.ends_with("groom/bart_voll_haut.png")
		and vh.get_shader_parameter("kopfhaut_maske") is Texture2D, "Vollbart: Wurzeln und Kopfhaut im Hautshader")
	voll.free()
	var ohne := PersonaBau.baue({"geschlecht": 1.0}, {}, null, ["augen/augen"], "brownlight", farbe)
	var oh := (ohne.get_node("Armature/Skeleton3D/Koerper") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	pruefe(oh != null and oh.get_shader_parameter("bart_maske") == null and oh.get_shader_parameter("kopfhaut_maske") == null,
		"ohne Groom: Hautshader (Wetter) ohne Bart- und Kopfhautmaske")
	ohne.free()
	# Verteilung im Spiel (Figur.persona_werte): Männer mit Stoppeln und Kurzbart, Frauen ohne
	var zahl := {"groombart/bart_stoppeln": 0, "groombart/bart_kurz": 0, "bartkarten/bart_voll": 0, "frau": 0}
	for i in 120:
		var f := Figur.new()
		f._name_text = "Mann %d" % i
		f.bart = i % 3 == 0
		var a: Array = f.persona_werte(false)["anhaenge"]
		for n: String in ["groombart/bart_stoppeln", "groombart/bart_kurz", "bartkarten/bart_voll"]:
			zahl[n] += 1 if a.has(n) else 0
		var aw: Array = f.persona_werte(true)["anhaenge"]
		zahl["frau"] += 1 if aw.any(func(x): return String(x).begins_with("groombart/") or String(x).begins_with("bartkarten/")) else 0
		f.free()
	pruefe(zahl["groombart/bart_stoppeln"] >= 15 and zahl["groombart/bart_kurz"] >= 3 and zahl["bartkarten/bart_voll"] >= 5
		and zahl["frau"] == 0,
		"Bärte im Spiel: %d Stoppeln, %d Kurzbart, %d Vollbart von 120 Männern; Frauen %d" % [zahl["groombart/bart_stoppeln"],
		zahl["groombart/bart_kurz"], zahl["bartkarten/bart_voll"], zahl["frau"]])
	# Kinder (T1): Alter 9 bis 13 Jahre, nie kahl, ohne Bart; als Persona gebaut in natürlicher Kindergröße
	var kinder_ok := 0
	for i in 40:
		var f := Figur.new()
		f._name_text = "Kind %d" % i
		f.beruf = "kind"
		f.frisur = 4
		f.bart = true
		var werte: Dictionary = f.persona_werte(i % 2 == 0)
		var a: Array = werte["anhaenge"]
		var alter := float(werte["makro"]["alter"])
		var frisur := a.any(func(x): return String(x).begins_with("haar") or String(x).begins_with("groom"))
		var bartlos := not a.any(func(x): return String(x).contains("bart"))
		kinder_ok += 1 if alter >= 9.0 and alter <= 13.0 and frisur and bartlos else 0
		f.free()
	pruefe(kinder_ok == 40, "Kinder: Alter 9–13, mit Frisur, ohne Bart (%d von 40)" % kinder_ok)
	var kind := Figur.new()
	kind._name_text = "Kind Probe"
	kind.beruf = "kind"
	var km: Node3D = kind._persona_modell(false)
	var kh := float(km.get_meta("natur_hoehe"))
	pruefe(kh > 1.2 and kh < 1.6, "Kind aus Persona: %.2f m groß (Erwachsene 1,6 bis 1,75 m)" % kh)
	km.free()
	kind.free()


## Haaransatz (Phase 2.3): jede Frisur mit Karten hat eine Kopfhaut-Schicht (getönt, zur Haargrenze auslaufend); die
## Haarform darunter läuft am Ansatz aus (Daten z: Deckung), statt als flacher Block über der Stirn zu stehen
func _pruefe_haaransatz() -> void:
	var ohne := []
	for f: String in Figur.PERSONA_FRISUREN_M + Figur.PERSONA_FRISUREN_W:
		if PersonaBau.haarkarten(f) != "" and PersonaBau.kopfhaut(f) == "":
			ohne.append(f)
	pruefe(ohne.is_empty(), "Kopfhaut-Schicht zu jeder Frisur mit Karten (fehlt: %s)" % [ohne])
	var k := PersonaBau.baue({"geschlecht": 1.0}, {}, null, ["haarform/short02", "haarkarten/short02", "kopfhaut/short02"])
	var sk: Skeleton3D = k.get_node("Armature/Skeleton3D")
	var form := sk.get_node_or_null("Haarform_short02") as MeshInstance3D
	var haut := sk.get_node_or_null("Kopfhaut_short02") as MeshInstance3D
	var aus := 0
	var voll := 0
	if form != null:
		var d: PackedFloat32Array = (form.mesh as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0]
		for i in range(0, d.size(), 4):
			aus += 1 if d[i + 2] < 0.05 else 0
			voll += 1 if d[i + 2] > 0.95 else 0
	pruefe(haut != null and haut.visible and aus > 50 and voll > aus,
		"Haarform läuft am Haaransatz aus (%d Ecken aus, %d voll), Kopfhaut darunter" % [aus, voll])
	# Die Kopfhaut folgt der Haut auch, wenn sich der Hals biegt: dieselben Knochengewichte wie die Haut unter ihr
	# (vorher starr am Kopf, sie stand hinter dem Kiefer als Fläche vom Hals ab)
	var kopf_kn := sk.find_bone("Head")
	var koerper := sk.get_node_or_null("Koerper") as MeshInstance3D
	var abw := 1.0
	var am_hals := 0
	if haut != null and koerper != null:
		var ka := (koerper.mesh as ArrayMesh).surface_get_arrays(0)
		var ha := (haut.mesh as ArrayMesh).surface_get_arrays(0)
		var kv: PackedVector3Array = ka[Mesh.ARRAY_VERTEX]
		var kopfanteil := func(arr: Array, i: int) -> float:
			var b: PackedInt32Array = arr[Mesh.ARRAY_BONES]
			var w: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
			var a := 0.0
			for j in 4:
				a += w[i * 4 + j] if b[i * 4 + j] == kopf_kn else 0.0
			return a
		var raster := {}
		for i in kv.size():
			var z := Vector3i((kv[i] / 0.01).floor())
			if not raster.has(z):
				raster[z] = []
			raster[z].append(i)
		abw = 0.0
		var hv: PackedVector3Array = ha[Mesh.ARRAY_VERTEX]
		for i in hv.size():
			var z := Vector3i((hv[i] / 0.01).floor())
			var best := 1e9
			var bi := -1
			for dx in range(-1, 2):
				for dy in range(-1, 2):
					for dz in range(-1, 2):
						for q: int in raster.get(z + Vector3i(dx, dy, dz), []):
							var d := kv[q].distance_squared_to(hv[i])
							if d < best:
								best = d
								bi = q
			if bi < 0:
				abw = 1.0
				continue
			var a: float = kopfanteil.call(ha, i)
			am_hals += 1 if a < 0.9 else 0
			# die Ecke liegt zwischen Hautecken (baryzentrisch gemischt): Abstand zur nächsten Hautecke als Spielraum
			abw = maxf(abw, absf(a - float(kopfanteil.call(ka, bi))) - minf(1.0, sqrt(best) / 0.01))
	pruefe(abw < 0.15 and am_hals > 20,
		"Kopfhaut mit den Gewichten der Haut (größte Abweichung des Kopfanteils %.2f, %d Ecken anteilig am Hals)" % [abw, am_hals])
	# Lücken (2.5): Die sichtbare Haarform hat überall Karten über sich (vorher lag am Wirbel eine kahle Fläche). Eine
	# Karte zählt nur, wenn sie über der Haarform liegt (in Richtung der Normale; die aufsteigenden Wurzelstücke
	# darunter verdecken nichts): Ecken und Dreiecksmitten der Karten in einem Gitter zu 1 cm
	var karten := sk.get_node_or_null("Haarkarten_short02") as MeshInstance3D
	var gitter := {}
	if karten != null:
		var ka := (karten.mesh as ArrayMesh).surface_get_arrays(0)
		var kp: PackedVector3Array = ka[Mesh.ARRAY_VERTEX]
		var ki: PackedInt32Array = ka[Mesh.ARRAY_INDEX]
		var punkte: Array[Vector3] = []
		punkte.assign(kp)
		for i in range(0, ki.size(), 3):
			punkte.append((kp[ki[i]] + kp[ki[i + 1]] + kp[ki[i + 2]]) / 3.0)
		for p: Vector3 in punkte:
			var z := Vector3i((p / 0.01).floor())
			if not gitter.has(z):
				gitter[z] = []
			gitter[z].append(p)
	var sichtbar := 0
	var frei := 0
	if form != null:
		var arr := (form.mesh as ArrayMesh).surface_get_arrays(0)
		var d: PackedFloat32Array = arr[Mesh.ARRAY_CUSTOM0]
		var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var nor: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		# Stellen auf den deckenden Dreiecken, etwa 5 mm auseinander (die Ecken allein liegen am Wirbel zu weit)
		var orte: Array[Vector3] = []
		var normalen: Array[Vector3] = []
		for t in range(0, idx.size(), 3):
			var a := idx[t]
			var b := idx[t + 1]
			var c := idx[t + 2]
			if minf(d[a * 4 + 2], minf(d[b * 4 + 2], d[c * 4 + 2])) < 0.5:
				continue
			var kante := maxf((pos[b] - pos[a]).length(), maxf((pos[c] - pos[a]).length(), (pos[c] - pos[b]).length()))
			var st := clampi(ceili(kante / 0.005), 1, 12)
			for u in st:
				for v in st - u:
					var g1 := (u + 1.0 / 3.0) / st
					var g2 := (v + 1.0 / 3.0) / st
					orte.append(pos[a] * (1.0 - g1 - g2) + pos[b] * g1 + pos[c] * g2)
					normalen.append((nor[a] * (1.0 - g1 - g2) + nor[b] * g1 + nor[c] * g2).normalized())
		for i in orte.size():
			sichtbar += 1
			var z := Vector3i((orte[i] / 0.01).floor())
			var gedeckt := false
			for dx in range(-1, 2):
				for dy in range(-1, 2):
					for dz in range(-1, 2):
						for p: Vector3 in gitter.get(z + Vector3i(dx, dy, dz), []):
							var o: Vector3 = p - orte[i]
							var h := o.dot(normalen[i])
							if h > -0.002 and h < 0.02 and (o - normalen[i] * h).length() < 0.01:
								gedeckt = true
			frei += 0 if gedeckt else 1
	pruefe(sichtbar > 0 and frei <= sichtbar * 0.001,
		"Haarform überall von Karten bedeckt (%d von %d Stellen der deckenden Haarform ohne Karte darüber)" % [frei, sichtbar])
	k.free()


# Strähnenatlas (werkzeuge/haar_atlas.py, PERSONA 2.4): drei Reihen (lang, kurz, kraus) zu je 8 Kartenarten, jede
# Karte mit Haaren; Mipmaps (sonst flimmern die feinen Haare in der Ferne); Bartkarten nutzen die krause Reihe
## Haarlicht (2.6): Tiefe im Haarvolumen je Ecke (CUSTOM0.w − 1, vorgebacken) für die Selbstverschattung. Außen
## liegen Karten fast ohne Tiefe, innen tiefe; die Gültigkeitsmarke (w ≥ 1) bleibt; der Bart hat keine Tiefe.
func _pruefe_tiefe(sk: Skeleton3D) -> void:
	var karten := sk.get_node_or_null("Haarkarten_long01") as MeshInstance3D
	var bart := sk.get_node_or_null("Bartkarten_vollbart") as MeshInstance3D
	var aussen := 0
	var innen := 0
	var gueltig := true
	var n := 0
	if karten != null:
		var d: PackedFloat32Array = (karten.mesh as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0]
		n = d.size() / 4
		for i in n:
			var w := d[i * 4 + 3]
			gueltig = gueltig and w >= 1.0 and w <= 2.0
			aussen += 1 if w < 1.1 else 0
			innen += 1 if w > 1.4 else 0
	var bart_flach := bart != null
	if bart != null:
		var d: PackedFloat32Array = (bart.mesh as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0]
		for i in range(3, d.size(), 4):
			bart_flach = bart_flach and absf(d[i] - 1.0) < 1e-4
	pruefe(n > 0 and gueltig and aussen > n / 10 and innen > n / 20 and bart_flach,
		"Tiefe im Haarvolumen je Ecke (%d Ecken: %d außen, %d tief; Bart ohne Tiefe)" % [n, aussen, innen])


func _pruefe_atlas(sk: Skeleton3D) -> void:
	var pfad := "res://modelle/figuren/persona/haar/haar_farbe.png"
	var bild := Image.load_from_file(ProjectSettings.globalize_path(pfad))
	var leer := []
	if bild != null:
		var reihen := [[0.0, 0.5], [0.5, 0.25], [0.75, 0.25]]
		for r in reihen.size():
			for sp in 8:
				var summe := 0.0
				for iy in 48:
					for ix in 24:
						var x := int((sp + (ix + 0.5) / 24.0) * bild.get_width() / 8.0)
						var y := int((reihen[r][0] + reihen[r][1] * (iy + 0.5) / 48.0) * bild.get_height())
						summe += bild.get_pixel(x, y).a
				if summe / (48.0 * 24.0) < 0.015:
					leer.append("%d/%d" % [r, sp])
	pruefe(bild != null and bild.get_width() == 4096 and bild.get_height() == 4096 and leer.is_empty(),
		"Strähnenatlas 4096 × 4096, alle 24 Karten mit Haaren (leer: %s)" % [leer])
	var mip := true
	for name in ["haar_farbe", "haar_daten"]:
		var cfg := ConfigFile.new()
		mip = mip and cfg.load("res://modelle/figuren/persona/haar/%s.png.import" % name) == OK \
			and bool(cfg.get_value("params", "mipmaps/generate", false))
	pruefe(mip, "Strähnenatlas mit Mipmaps importiert")
	var bart := sk.get_node_or_null("Bartkarten_vollbart") as MeshInstance3D
	var kraus := 0
	var alle := 0
	if bart != null:
		var uv: PackedVector2Array = (bart.mesh as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]
		alle = uv.size()
		for u in uv:
			kraus += 1 if u.y >= 0.75 else 0
	pruefe(alle > 0 and kraus > alle * 0.95, "Bartkarten aus der krausen Atlasreihe (%d von %d Ecken)" % [kraus, alle])


## Genitalien (Menschenmodell M4): Netz beim nackten Mann, Vulva als Textur in der Haut der Frau, nichts bei Kindern
func _pruefe_genitalien(haut_mann: Material, frau: Node3D, kind: Node3D) -> void:
	var g_m := PersonaBau.genitalien({"geschlecht": 1.0, "alter": 30})
	var g_w := PersonaBau.genitalien({"geschlecht": 0.0, "alter": 30})
	var g_k := PersonaBau.genitalien({"geschlecht": 1.0, "alter": 9})
	pruefe(g_m == ["genital/mann"] and g_w.is_empty() and g_k.is_empty(),
		"Genitalien je Figur: Mann %s, Frau %s, Kind %s" % [g_m, g_w, g_k])
	var nackt := PersonaBau.baue({"geschlecht": 1.0, "alter": 30}, {}, null, g_m)
	var gn := nackt.get_node_or_null("Armature/Skeleton3D/Genital_mann") as MeshInstance3D
	var gm: Material = gn.mesh.surface_get_material(0) if gn != null else null
	var ok_m := gm is ShaderMaterial and (gm as ShaderMaterial).get_shader_parameter("genital_feld") is Vector4 \
		and ((gm as ShaderMaterial).get_shader_parameter("genital_feld") as Vector4).z > 0.0 \
		and ((gm as ShaderMaterial).get_shader_parameter("genital_tex") as Texture2D).resource_path.ends_with("genital_haut.png")
	var ecken: int = gn.mesh.surface_get_array_len(0) if gn != null else 0
	pruefe(ok_m and ecken > 5000, "Nackter Mann: Genitalnetz mit %d Ecken und Detailtextur im Hautshader" % ecken)
	# Hautmaterial des Körpers beim Mann ohne Genitalfeld, bei der Frau mit der Vulva, beim Kind ohne
	var feld := func(m: Material) -> float:
		if not (m is ShaderMaterial):
			return -1.0
		var v: Variant = (m as ShaderMaterial).get_shader_parameter("genital_feld")
		return (v as Vector4).z if v is Vector4 else 0.0
	var hw: Material = (frau.get_node("Armature/Skeleton3D/Koerper") as MeshInstance3D).mesh.surface_get_material(0)
	var hk: Material = (kind.get_node("Armature/Skeleton3D/Koerper") as MeshInstance3D).mesh.surface_get_material(0)
	var vt: Variant = (hw as ShaderMaterial).get_shader_parameter("genital_tex") if hw is ShaderMaterial else null
	pruefe(feld.call(haut_mann) == 0.0 and feld.call(hw) > 0.0 and feld.call(hk) == 0.0 and vt is Texture2D
		and (vt as Texture2D).resource_path.ends_with("vulva_haut.png"),
		"Genitalfeld in der Haut: Mann %.3f, Frau %.3f (Vulva), Kind %.3f" % [feld.call(haut_mann), feld.call(hw), feld.call(hk)])
	# bei Frauen und Kindern wird das Netz nicht angehängt, auch wenn es verlangt wird
	var f2 := PersonaBau.baue({"geschlecht": 0.0, "alter": 30}, {}, null, ["genital/mann"])
	var k2 := PersonaBau.baue({"geschlecht": 1.0, "alter": 9}, {}, null, ["genital/mann"])
	pruefe(f2.get_node_or_null("Armature/Skeleton3D/Genital_mann") == null
		and k2.get_node_or_null("Armature/Skeleton3D/Genital_mann") == null, "Kein Genitalnetz bei Frau und Kind")
	for n: Node3D in [nackt, f2, k2]:
		n.free()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)


## Kleidung mit Gebrauchsspuren und zweite Lage (Musterecke Menschen): Saumhöhe im Alpha der Eckfarben (unten 1,
## oben 0), Kleidungsshader mit den Werten der Figur, Gugel als eigener Satz
func _pruefe_gebrauch() -> void:
	var k := PersonaBau.baue({"geschlecht": 1.0, "alter": 30}, {}, null, PersonaBau.kleidung("kittel") + PersonaBau.kleidung("gugel"))
	var sk := k.get_node("Armature/Skeleton3D")
	# Hose aus dem MakeHuman-Bestand (seit 11.12.2026), vorher gebaute Beinlinge
	var bein := sk.get_node_or_null("Kleid_pants_wool") as MeshInstance3D
	var gugel := sk.get_node_or_null("Gugel") as MeshInstance3D
	pruefe(bein != null and gugel != null, "Kittel mit Gugel gebaut (zweite Lage)")
	if bein != null:
		var arr := bein.mesh.surface_get_arrays(0)
		var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var farben: PackedColorArray = arr[Mesh.ARRAY_COLOR]
		var unten := 0.0
		var oben := 0.0
		var nu := 0
		var no := 0
		for i in pos.size():
			if pos[i].y < 0.2:
				unten += farben[i].a
				nu += 1
			elif pos[i].y > 0.7:
				oben += farben[i].a
				no += 1
		pruefe(nu > 0 and no > 0 and unten / nu > 0.6 and oben / no < 0.05,
			"Saumhöhe im Alpha der Eckfarben: unten %.2f, über dem Knie %.2f" % [unten / maxi(nu, 1), oben / maxi(no, 1)])
	if gugel != null:
		var hoehe := gugel.get_aabb()
		pruefe(hoehe.position.y > 1.0 and hoehe.end.y < 1.7, "Gugel liegt auf Schultern und Hals (%.2f–%.2f m)" % [hoehe.position.y, hoehe.end.y])
		var basis := gugel.mesh.surface_get_material(0) as StandardMaterial3D
		var z := RandomNumberGenerator.new()
		z.seed = 3
		var g := PersonaBau.gebrauch_fuer("knecht", z)
		var m := PersonaBau.kleidung_gebraucht(basis, Color(0.4, 0.3, 0.2), g) as ShaderMaterial
		pruefe(m != null and m.shader == PersonaBau.KLEIDUNG_BEIDSEITIG_SHADER and bool(m.get_shader_parameter("eckfarbe"))
			and float(m.get_shader_parameter("dreck")) >= 0.6 and m.get_shader_parameter("albedo_tex") is Texture2D,
			"Gugel im Kleidungsshader (beidseitig, Eckfarben, Dreck des Knechts)")
		pruefe(PersonaBau.kleidung_gebraucht(basis, Color(0.4, 0.3, 0.2), g) == m, "gleiche Werte teilen ein Material")
	# Burgwache aus fertigen Stücken (18.12.2026): Tunika mit Kettenbrust, Hose und Stiefel, nur gehäutet; kein Stück
	# der Wache wird zur Laufzeit als Stoff gerechnet (Wappenrock und Umhang flatterten und standen ab)
	var wk := PersonaBau.baue({"geschlecht": 1.0, "alter": 30}, {}, null, PersonaBau.kleidung("wache"))
	var wsk := wk.get_node("Armature/Skeleton3D") as Skeleton3D
	var stoffteile := []
	for n: String in Figur.STOFF_TEILE:
		if wsk.has_node(n):
			stoffteile.append(n)
	pruefe(wsk.has_node("Kleid_rehmanpolanski_viking_tunic") and stoffteile.is_empty(),
		"Wache: Tunika aus fertigem Stück, keine Laufzeitstoffe (%s)" % [stoffteile])
	wk.free()
	var w := RandomNumberGenerator.new()
	w.seed = 3
	var wache := PersonaBau.gebrauch_fuer("wache", w)
	pruefe(float(wache["dreck"]) <= 0.5, "Wachen halten ihre Kleidung sauberer")
	k.free()


## Menschenmodell M5/M6 (16.12.2026): alle Kleidungssätze auf dem neuen Körper für eine schlanke und eine dicke
## Figur des Satzgeschlechts. Jedes Stück wird gebaut, keine Kante wird zum Splitter (Spitzen der Kutte vor M5:
## Ecken bis 18 cm verschoben; Rocksaum in Zacken zu den Füßen, M6) und kein Stück reicht weit über den Körper hinaus.
const KLEIDUNG_FRAUEN := ["kleid", "kleid_blau", "kleid_rot", "magd", "wache_frau"]
func _pruefe_kleidung_passung() -> void:
	var saetze := PersonaBau.kleidungs_saetze()
	pruefe(saetze.size() >= 11, "Kleidungssätze: %d (%s)" % [saetze.size(), ", ".join(PackedStringArray(saetze))])
	for satz: String in saetze:
		var w := 0.0 if KLEIDUNG_FRAUEN.has(satz) else 1.0
		for gewicht: float in [0.4, 0.95]:
			var teile: Array = PersonaBau.kleidung(satz).filter(func(n: String) -> bool: return not n.ends_with("_fern"))
			var m := PersonaBau.baue({"geschlecht": w, "alter": 30, "gewicht": gewicht}, {}, null, teile)
			var sk := m.get_node("Armature/Skeleton3D")
			var koerper := (sk.get_node("Koerper") as MeshInstance3D).get_aabb().grow(0.45)
			var fehlt := []
			var laengste := 0.0
			var draussen := ""
			for n: String in teile:
				var mi := sk.get_node_or_null(NodePath(n.get_file())) as MeshInstance3D
				if mi == null or mi.mesh == null or mi.mesh.get_surface_count() == 0:
					fehlt.append(n.get_file())
					continue
				if not koerper.encloses(mi.get_aabb()):
					draussen = n.get_file()
				var arr := mi.mesh.surface_get_arrays(0)
				var pos: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
				for i in range(0, idx.size(), 3):
					laengste = maxf(laengste, maxf(pos[idx[i]].distance_to(pos[idx[i + 1]]),
						maxf(pos[idx[i + 1]].distance_to(pos[idx[i + 2]]), pos[idx[i + 2]].distance_to(pos[idx[i]]))))
			pruefe(fehlt.is_empty() and draussen == "" and laengste < float(GRENZE_KANTE.get(satz, 0.16)),
				"Satz %s (%s, Gewicht %.2f): %d Stücke%s, längste Kante %.1f cm%s" % [satz, "Frau" if w < 0.5 else "Mann",
				gewicht, teile.size(), (", fehlen " + str(fehlt)) if not fehlt.is_empty() else "", laengste * 100.0,
				(", ragt hinaus: " + draussen) if draussen != "" else ""])
			m.free()
## Längste Dreieckskante je Satz (Meter): Kutte mit großen Dreiecken der weiten Ärmel; der gezackte Rocksaum (M6)
## hatte 20 cm, die Spitzen der Kutte vor M5 69 cm
const GRENZE_KANTE := {"moench": 0.22}


## Wache im Stand (werkzeuge/stand_ausgabe.gd, dann werkzeuge/stand_messen.py --grenzen): Durchstiche zwischen den
## Kleidungsstücken und die Luft des Waffenrocks über dem Bauch (Rückmeldung 16.12.2026: Kettenhemd durch den Waffenrock,
## Waffenrock durch den Umhang, Ballon über dem Gürtel). Braucht python3 mit numpy und scipy (wie die Bauskripte).
func _pruefe_stand_wache() -> void:
	var ordner := OS.get_user_data_dir().path_join("stand_test")
	DirAccess.make_dir_recursive_absolute(ordner)
	for fall: Array in [["wache", "1"], ["wache_frau", "0"]]:
		var ziel := ordner.path_join("%s.json" % fall[0])
		DirAccess.remove_absolute(ziel)
		var ausgabe: Array = []
		var code := OS.execute(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"),
			"--script", "res://werkzeuge/stand_ausgabe.gd", "--", fall[0], fall[1], ziel], ausgabe, true)
		if code != 0 or not FileAccess.file_exists(ziel):
			pruefe(false, "Stand der %s herausgeschrieben (Rückgabe %d)" % [fall[0], code])
			continue
		ausgabe.clear()
		code = OS.execute("python3", [ProjectSettings.globalize_path("res://werkzeuge/stand_messen.py"), ziel, "--grenzen"],
			ausgabe, true)
		var zeilen := PackedStringArray()
		for z: String in "".join(PackedStringArray(ausgabe)).split("\n"):
			if z.begins_with("GRENZE") or z.contains(" durch "):
				zeilen.append(z.strip_edges())
		pruefe(code == 0, "Stand %s: Kleidung ohne Durchstiche über den Grenzen (Rückgabe %d)\n    %s" % [fall[0], code,
			"\n    ".join(zeilen)])

