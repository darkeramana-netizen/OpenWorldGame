extends SceneTree
## Bewegungen aus Motion Capture (N1): bewegungen.glb ersetzt die gleichnamigen Quaternius-Animationen, die Gangarten
## laufen auf der Stelle mit geschlossener Schleife, die Füße berühren den Boden und dringen nicht ein, das Eigentempo
## aus bewegungen.json bestimmt die Abspielgeschwindigkeit; Herkunft belegt. Stufe 2: Sitzen (Sitzhöhe wie das
## Quaternius-Sitzen, auf dem die Bänke beruhen), Knien und Aufheben (einmalig, ohne Schleife).
## Aufruf: godot --headless --path . --script res://tests/test_bewegungen.gd

const NEU := ["Idle", "Idle_Talking", "Walk", "Jog_Fwd", "Sprint", "Sitting_Idle", "Sitting_Talking", "Crouch_Idle",
	"Idle_Ruecken", "Idle_Verschraenkt", "Idle_Hueften", "Idle_Alt", "Idle_Muede", "Idle_Moench", "Walk_Schwer",
	"Walk_Stolz", "Walk_Ruecken", "Walk_Verschraenkt", "Walk_Moench"]
const EINMAL := ["PickUp_Table"]
## Beckenhöhe (Knochen pelvis, m) je Bewegung, sonst stehend 0,6–1,1
const BECKEN := {"Sitting_Idle": [0.5, 0.58], "Sitting_Talking": [0.5, 0.58], "Crouch_Idle": [0.35, 0.75],
	"PickUp_Table": [0.35, 1.1]}
const GANG := {"Walk": [1.0, 1.5], "Jog_Fwd": [2.8, 3.8], "Sprint": [3.6, 7.5], "Walk_Schwer": [0.8, 1.4],
	"Walk_Stolz": [0.8, 1.4], "Walk_Ruecken": [1.0, 1.5], "Walk_Verschraenkt": [1.0, 1.5], "Walk_Moench": [1.0, 1.5]}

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
	var info: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://modelle/figuren/bewegungen.json"))
	pruefe(info is Dictionary and (info as Dictionary).size() == NEU.size() + EINMAL.size(),
		"bewegungen.json beschreibt alle Bewegungen")
	var szene: Node = (load("res://modelle/figuren/bewegungen.glb") as PackedScene).instantiate()
	root.add_child(szene)
	var ap: AnimationPlayer = szene.get_node("AnimationPlayer")
	var sk: Skeleton3D = szene.find_children("*", "Skeleton3D", true, false)[0]
	var bib := Figur._animationen()
	for n: String in NEU:
		var an := bib.get_animation(n) if bib.has_animation(n) else null
		pruefe(an != null and absf(an.length - float(info[n]["dauer"])) < 0.02,
			"%s: die Figur nutzt die neue Bewegung (%.2f s)" % [n, an.length if an != null else 0.0])
		pruefe(an != null and an.loop_mode == Animation.LOOP_LINEAR, "%s läuft als Schleife" % n)
		_pruefe_schleife(ap.get_animation(n), n)
		await _pruefe_haltung(ap, sk, n)
		if n.begins_with("Idle") and n != "Idle_Talking":
			_pruefe_lot(ap, sk, n)
	for n: String in EINMAL:
		var an := bib.get_animation(n) if bib.has_animation(n) else null
		pruefe(an != null and absf(an.length - float(info[n]["dauer"])) < 0.02 and an.loop_mode == Animation.LOOP_NONE,
			"%s: die Figur nutzt die neue Bewegung einmalig (%.2f s)" % [n, an.length if an != null else 0.0])
		await _pruefe_haltung(ap, sk, n)
	for n: String in GANG:
		var v := float(Figur._eigentempo.get(n, 0.0))
		pruefe(v >= GANG[n][0] and v <= GANG[n][1] and is_equal_approx(v, float(info[n]["tempo"])),
			"%s: Eigentempo %.2f m/s aus bewegungen.json" % [n, v])
	pruefe(bib.has_animation("Hit_Chest") and bib.has_animation("Death01") and bib.has_animation("Sword_Attack"),
		"die übrigen Quaternius-Animationen bleiben (Treffer, Tod, Schwerthieb)")
	szene.free()
	await _pruefe_figur()
	var quellen := FileAccess.get_file_as_string("res://modelle/figuren/QUELLEN.md")
	pruefe("100STYLE" in quellen and "CC BY 4.0" in quellen and "mocap.cs.cmu.edu" in quellen
		and "EIA-0196217" in quellen, "QUELLEN.md nennt 100STYLE (CC BY 4.0) und die CMU-Datenbank")
	print("\nErgebnis: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)


## Erstes und letztes Bild jeder Drehspur gleich (kein Sprung an der Naht)
func _pruefe_schleife(an: Animation, n: String) -> void:
	var groesste := 0.0
	for t in an.get_track_count():
		if an.track_get_type(t) == Animation.TYPE_ROTATION_3D and an.track_get_key_count(t) > 1:
			var a: Quaternion = an.track_get_key_value(t, 0)
			var e: Quaternion = an.track_get_key_value(t, an.track_get_key_count(t) - 1)
			groesste = maxf(groesste, a.angle_to(e))
	pruefe(groesste < 0.01, "%s: Naht der Schleife %.4f rad" % [n, groesste])


## Über den Zyklus: Füße am Boden, nicht darunter; Becken auf der Stelle
func _pruefe_haltung(ap: AnimationPlayer, sk: Skeleton3D, n: String) -> void:
	var an := ap.get_animation(n)
	ap.play(n, 0.0)
	var tief := 1e9
	var tiefst_mittel := 0.0
	var becken_min := Vector3(1e9, 1e9, 1e9)
	var becken_max := -becken_min
	var schritte := 24
	var becken := sk.find_bone("pelvis")
	for i in schritte:
		ap.seek(an.length * i / schritte, true)
		var bild := 1e9
		for k in ["ball_l", "ball_r", "ball_leaf_l", "ball_leaf_r", "foot_l", "foot_r"]:
			bild = minf(bild, (sk.global_transform * sk.get_bone_global_pose(sk.find_bone(k))).origin.y)
		tief = minf(tief, bild)
		tiefst_mittel += bild / schritte
		var b := (sk.global_transform * sk.get_bone_global_pose(becken)).origin
		becken_min = becken_min.min(b)
		becken_max = becken_max.max(b)
	pruefe(tief > -0.02 and tief < 0.06, "%s: der tiefste Fußpunkt bei %.3f m (nicht im Boden)" % [n, tief])
	pruefe(tiefst_mittel < 0.08, "%s: ein Fuß steht (im Mittel %.3f m)" % [n, tiefst_mittel])
	var weg := maxf(becken_max.x - becken_min.x, becken_max.z - becken_min.z)
	pruefe(weg < 0.3, "%s: das Becken bleibt auf der Stelle (%.2f m)" % [n, weg])
	var hoehe: Array = BECKEN.get(n, [0.6, 1.1])
	pruefe(becken_min.y > hoehe[0] and becken_max.y < hoehe[1], "%s: Beckenhöhe %.2f–%.2f m" % [n, becken_min.y, becken_max.y])
	if n in GANG:
		var z := _aufsetzer(ap, sk, an)
		var gut := z.size() >= 4
		for x: float in z:
			gut = gut and absf(x - 1.0) < 0.1
		pruefe(gut, "%s: jeder Fuß setzt je Zyklus einmal hörbar auf (Abstände in Zyklen %s)" % [n, z])
	await process_frame


func _ort(sk: Skeleton3D, k: String) -> Vector3:
	return (sk.global_transform * sk.get_bone_global_pose(sk.find_bone(k))).origin


## Lot im Stehen (Rückmeldung 12.12.2026, "springen die grad Ski?"): Kopf im Mittel über den Sprunggelenken (vorn ist
## die Richtung der Füße), nicht 9–11 cm davor wie vorher; Knie des Standbeins nicht gebeugt wie beim Skispringen
func _pruefe_lot(ap: AnimationPlayer, sk: Skeleton3D, n: String) -> void:
	var an := ap.get_animation(n)
	ap.play(n, 0.0)
	var vor_kopf := 0.0
	var knie := 1e9
	for i in 12:
		ap.seek(an.length * i / 12.0, true)
		var mitte := (_ort(sk, "foot_l") + _ort(sk, "foot_r")) * 0.5
		var vorn := (_ort(sk, "ball_l") - _ort(sk, "foot_l")) + (_ort(sk, "ball_r") - _ort(sk, "foot_r"))
		vorn.y = 0.0
		vor_kopf += (_ort(sk, "Head") - mitte).dot(vorn.normalized()) / 12.0
		for s in ["l", "r"]:
			knie = minf(knie, rad_to_deg((_ort(sk, "calf_" + s) - _ort(sk, "thigh_" + s)).angle_to(
				_ort(sk, "foot_" + s) - _ort(sk, "calf_" + s))))
	var grenze := 0.08 if n == "Idle_Alt" else 0.05
	pruefe(absf(vor_kopf) < grenze and knie < 9.0,
		"%s: Kopf %+.1f cm vor den Sprunggelenken, gestrecktes Knie %.1f°" % [n, vor_kopf * 100.0, knie])


## Aufsetzer je Fuß über vier Zyklen bei 60 Bildern/s nach der Regel der Figur (Figur.fuss_aufsetzen): Abstände
## zwischen zwei Aufsetzern desselben Fußes in Zyklen (jeder sollte 1 sein)
func _aufsetzer(ap: AnimationPlayer, sk: Skeleton3D, an: Animation) -> Array:
	var abstaende := []
	var knochen := [sk.find_bone("foot_l"), sk.find_bone("foot_r")]
	for i in 2:
		var ruhe := sk.get_bone_global_rest(knochen[i]).origin.y
		var vorher := INF
		var sinkt := 0.0
		var letzter := -1
		for b in int(an.length * 60.0 * 4.0):
			ap.seek(fmod(b / 60.0, an.length), true)
			var y := sk.get_bone_global_pose(knochen[i]).origin.y
			if vorher != INF:
				var z := Figur.fuss_aufsetzen(y, vorher, 1.0 / 60.0, ruhe, sinkt)
				sinkt = z.y
				if z.x == 1.0:
					if letzter >= 0:
						abstaende.append(snappedf((b - letzter) / 60.0 / an.length, 0.01))
					letzter = b
			vorher = y
	return abstaende


## Eine Figur im Spiel: Gehen mit Eigentempo spielt die Gehbewegung etwa in Originalgeschwindigkeit
func _pruefe_figur() -> void:
	Figur.realistisch = true
	var f := Figur.new()
	f.beruf = "knecht"
	root.add_child(f)
	for i in 5:
		await process_frame
	var anim: AnimationPlayer = f.find_children("Anim", "AnimationPlayer", true, false)[0]
	pruefe(anim.current_animation == f.stehhaltung() and anim.current_animation in Figur.STEHHALTUNGEN
		and f.stehhaltung() == Figur.STEHFAMILIEN[f.stehfamilie()],
		"die Figur steht in ihrer Stehhaltung (%s, Familie %s)" % [anim.current_animation, f.stehfamilie()])
	await _pruefe_standbein(f)
	await _pruefe_zustaende(f)
	await _pruefe_aufrecht(f)
	var fest := Figur.new()
	fest._stehen = "Idle_Muede"
	pruefe(fest.stehhaltung() == "Idle_Muede", "eine von außen gesetzte Haltung bleibt")
	fest.free()
	# Stehhaltungen je Figur (PERSONA Phase 1): fest aus dem Namen, über viele Namen verschieden, Wachen oft mit den
	# Händen auf dem Rücken, Kinder locker
	var gezaehlt := {}
	var wache_ruecken := 0
	for i in 60:
		var g := Figur.new()
		g._name_text = "Probe %d" % i
		gezaehlt[g.stehhaltung()] = gezaehlt.get(g.stehhaltung(), 0) + 1
		g.beruf = "wache"
		g._stehen = ""
		if g.stehfamilie() == "ruecken":
			wache_ruecken += 1
		g.free()
	var kind := Figur.new()
	kind.beruf = "kind"
	kind._name_text = "Probe 1"
	pruefe(gezaehlt.size() >= 3 and int(gezaehlt.get("Idle", 0)) < 55 and wache_ruecken >= 10 and kind.stehhaltung() == "Idle",
		"Stehhaltungen verschieden je Name: %s, Wachen mit Händen auf dem Rücken %d von 60" % [gezaehlt, wache_ruecken])
	kind.free()
	_pruefe_profile()
	var v := float(Figur._eigentempo["Walk"])
	for i in 90:
		f.position.x += v / 60.0
		f._process(1.0 / 60.0)
	pruefe(anim.current_animation in Figur.GAENGE and anim.current_animation == f.gangart()
		and absf(anim.speed_scale - 1.0) < 0.25,
		"bei %.2f m/s geht die Figur mit Abspieltempo %.2f" % [v, anim.speed_scale])
	pruefe(f._stand.influence == 0.0 and int(f._stand.call("seite")) == 0,
		"beim Gehen ist das Standbein ausgeblendet (Einfluss %.2f)" % f._stand.influence)
	await _pruefe_gangbild(f, anim, v)
	f.free()


var _lage := {}
func _merke_lage(sk: Skeleton3D) -> void:
	for n in ["thigh_l", "thigh_r", "upperarm_l", "upperarm_r", "foot_l", "foot_r", "pelvis", "spine_01", "spine_03", "neck_01",
			"lowerarm_l", "lowerarm_r", "Head"]:
		_lage[n] = sk.get_bone_global_pose(sk.find_bone(n)).origin
	_lage["kopf_vor"] = sk.get_bone_global_pose(sk.find_bone("Head")).basis.z.normalized() \
		if sk.find_bone("Head") >= 0 else Vector3.ZERO


## Standbein zur Laufzeit (PERSONA Stufe 2, PulseStand): Die Figur steht gleich auf einem Bein (Hüfte dort höher,
## Schulter tiefer, Becken näher am Standfuß); beim Wechsel setzt sie den Spielbeinfuß um, und mit der Zeit
## steht sie auf beiden Seiten.
func _pruefe_standbein(f: Figur) -> void:
	pruefe(f._stand != null and f._stand.get_index() == f._stand.get_parent().get_node("Haltung").get_index() + 1 and f._stand.influence == 1.0,
		"PulseStand sitzt gleich nach der Haltung und wirkt im Stehen")
	if f._stand == null:
		return
	var sk: Skeleton3D = f._stand.get_parent()
	sk.skeleton_updated.connect(_merke_lage.bind(sk))
	await process_frame
	await process_frame
	var seite := int(f._stand.call("seite"))
	var st := "l" if seite > 0 else "r"
	var sp := "r" if seite > 0 else "l"
	var huefte := float(_lage["thigh_" + st].y - _lage["thigh_" + sp].y)
	var schulter := float(_lage["upperarm_" + st].y - _lage["upperarm_" + sp].y)
	var waag := func(a: Vector3, b: Vector3) -> float: return Vector2(a.x - b.x, a.z - b.z).length()
	var becken: Vector3 = _lage["pelvis"]
	pruefe(seite != 0 and huefte > 0.01 and schulter < 0.0
		and waag.call(becken, _lage["foot_" + st]) < waag.call(becken, _lage["foot_" + sp]),
		"im Stehen auf einem Bein (%+d): Hüfte %+.1f cm, Schulter %+.1f cm über der Gegenseite" % [seite, huefte * 100.0,
		schulter * 100.0])
	# Wechsel: Die Figur entscheidet neu; der entlastete Fuß hebt sich beim Umsetzen
	var seiten := {seite: true}
	var umgesetzt := false
	for runde in 10:
		f._stand_uhr = 0.0
		for i in 90:
			await process_frame
			umgesetzt = umgesetzt or bool(f._stand.call("setzt_um", 0)) or bool(f._stand.call("setzt_um", 1))
			if bool(f._stand.call("ruhig")) and i > 5:
				break
		seiten[int(f._stand.call("seite"))] = true
	pruefe(seiten.has(1) and seiten.has(-1) and umgesetzt,
		"die Figur verlagert das Gewicht auf beide Seiten %s und setzt dabei den Fuß um" % [seiten.keys()])
	sk.skeleton_updated.disconnect(_merke_lage)


## Zustände aus ANIMA (PERSONA Stufe 4): Müdigkeit, Kälte, Last, Eile, Angst und Gegenüber verändern Gang, Stand
## und Tempo; im Stehen wirkt das Gangbild nur mit der Haltung aus den Zuständen. Die Figur steht im Test.
func _pruefe_zustaende(f: Figur) -> void:
	var p := Bewegungsprofil.fuer("Probe 3", {"alter": 35.0}, "")
	var ruhig := Bewegungsprofil.gang_werte(p, "locker", true)
	var muede := Bewegungsprofil.gang_werte(p, "locker", true, {"muedigkeit": 1.0})
	var kalt := Bewegungsprofil.gang_werte(p, "locker", true, {"kaelte": 1.0})
	var eilig := Bewegungsprofil.gang_werte(p, "locker", true, {"eile": 1.0})
	var last := Bewegungsprofil.gang_werte(p, "locker", true, {"last": 1.0})
	pruefe(float(muede["kopf"]) > float(ruhig["kopf"]) + 0.08 and float(muede["schritt"]) < float(ruhig["schritt"])
		and float(muede["arm_l"]) < float(ruhig["arm_l"]) * 0.8,
		"müde: Kopf sinkt, kürzere Schritte, weniger Armschwung")
	pruefe(float(kalt["schultern"]) < float(ruhig["schultern"]) - 0.08 and float(kalt["ellbogen"]) > float(ruhig["ellbogen"])
		+ 0.3 and float(kalt["arm_l"]) < float(ruhig["arm_l"]) * 0.7,
		"kalt: Schultern hochgezogen, Ellbogen gebeugt, Arme am Leib")
	pruefe(float(eilig["schritt"]) > float(ruhig["schritt"]) and float(eilig["rumpf_vor"]) > float(ruhig["rumpf_vor"])
		and float(last["spur"]) > float(ruhig["spur"]) and float(last["rumpf_vor"]) > float(ruhig["rumpf_vor"]),
		"Eile: vorgeneigt mit langen Schritten; Last: vorgeneigt und breitbeinig")
	var t0 := Bewegungsprofil.tempo(p, "locker")
	pruefe(Bewegungsprofil.tempo(p, "locker", {"muedigkeit": 1.0}) < t0 - 0.08
		and Bewegungsprofil.tempo(p, "locker", {"last": 1.0}) < t0 - 0.06
		and Bewegungsprofil.tempo(p, "locker", {"kaelte": 1.0}) > t0, "Tempo: müde und mit Last langsamer, frierend schneller")
	var stand := Bewegungsprofil.stand_werte(p, true)
	var vor_herrn := Bewegungsprofil.stand_werte(p, true, {"gegenueber": 1.0})
	var schlapp := Bewegungsprofil.stand_werte(p, true, {"muedigkeit": 1.0})
	pruefe(float(vor_herrn["kipp"]) < float(stand["kipp"]) * 0.7 and float(schlapp["kipp"]) > float(stand["kipp"])
		and float(schlapp["knie"]) > float(stand["knie"]) and Bewegungsprofil.zustand_wechsel({"kaelte": 1.0}) < 0.6
		and Bewegungsprofil.beide_anteil(p, {"gegenueber": 1.0}) > float(p["beide_anteil"]) + 0.4,
		"Stehen: vor dem Herrn aufrecht auf beiden Beinen, müde in der Hüfte, frierend unruhig")
	# zur Laufzeit im Stehen: Schultern und Kopf folgen dem Zustand
	if f._gangbild == null:
		return
	var sk: Skeleton3D = f._gangbild.get_parent()
	sk.skeleton_updated.connect(_merke_lage.bind(sk))
	var messen := func(vorgabe: Dictionary) -> Array:
		f.zustand_vorgabe = vorgabe
		f._zustand_uhr = 0.0
		await create_timer(4.0).timeout
		var schulter := (float(_lage["upperarm_l"].y) + float(_lage["upperarm_r"].y)) * 0.5 - float(_lage["pelvis"].y)
		return [schulter, (_lage["kopf_vor"] as Vector3).y]
	var neutral: Array = await messen.call({})
	pruefe(absf(float(f._gangbild.get("staerke")) - 1.0) < 0.01 and absf(float(f._gangbild_ist["arm_l"]) - 1.0) < 0.01,
		"im Stehen wirkt das Gangbild nur mit der Haltung (Stärke %.2f)" % float(f._gangbild.get("staerke")))
	var frierend: Array = await messen.call({"kaelte": 1.0})
	var schlaefrig: Array = await messen.call({"muedigkeit": 1.0})
	f.zustand_vorgabe = {}
	sk.skeleton_updated.disconnect(_merke_lage)
	pruefe(float(frierend[0]) > float(neutral[0]) + 0.006,
		"frierend zieht die Figur die Schultern hoch (%+.1f cm)" % ((float(frierend[0]) - float(neutral[0])) * 100.0))
	pruefe(float(schlaefrig[1]) < float(neutral[1]) - 0.04,
		"müde sinkt der Kopf (Blickrichtung %+.2f gegen %+.2f)" % [float(schlaefrig[1]), float(neutral[1])])
	await create_timer(2.0).timeout


## Aufrecht und lebendig (Rückmeldung 13.12.2026: Oberkörper vorgebeugt, Arme angepresst, starr): Die Aufnahmen
## werden auf die Ruhelagen des Körpers übertragen (PulseUebertragung), der Brustkorb steht wie in Ruhe; die Arme
## hängen etwas vom Leib ab; der Kopf steht im Lot vor den Knöcheln; Atmen und Blick bewegen die stehende Figur.
func _pruefe_aufrecht(f: Figur) -> void:
	var sk: Skeleton3D = f._stand.get_parent() if f._stand != null else null
	if sk == null:
		pruefe(false, "Figur mit Skelett")
		return
	var u := sk.get_node_or_null("Uebertragung")
	var r := sk.get_node_or_null("PulseRegung")
	pruefe(u != null and u.get_index() == f._gangbild.get_index() + 1 and r != null
		and r.get_index() == f._stand.get_index() + 1 and f._pulse.get_index() == r.get_index() + 1,
		"Reihenfolge: Gangbild, Übertragung, Haltung, Stand, Regung, Füße")
	sk.skeleton_updated.connect(_merke_lage.bind(sk))
	var vor := (sk.global_transform.basis * Vector3(0, 0, 1)).normalized()
	var quer := (sk.global_transform.basis * Vector3(1, 0, 0)).normalized()
	var brust := []
	var arm := []
	var kopf := []
	var blick := []
	for i in 40:
		await create_timer(0.1).timeout
		# Neigung der Glieder gegen das Lot (+ vorn): Lende, Brustkorb, Hals
		var glied := func(a0: String, b0: String) -> float:
			var a: Vector3 = sk.global_transform.basis * (_lage[b0] - _lage[a0])
			return rad_to_deg(atan2(a.dot(vor), a.y))
		brust.append(Vector3(glied.call("pelvis", "spine_01"), glied.call("spine_03", "neck_01"),
			glied.call("neck_01", "Head")))
		for s2 in ["l", "r"]:
			var o: Vector3 = sk.global_transform.basis * (_lage["lowerarm_" + s2] - _lage["upperarm_" + s2])
			arm.append(rad_to_deg(atan2(absf(o.dot(quer)), -o.y)))
		var fuesse: Vector3 = (_lage["foot_l"] + _lage["foot_r"]) * 0.5
		kopf.append((sk.global_transform.basis * (_lage["Head"] - fuesse)).dot(vor) * 100.0)
		blick.append((_lage["kopf_vor"] as Vector3).x)
	sk.skeleton_updated.disconnect(_merke_lage)
	var mittel := func(w: Array) -> float:
		var s3 := 0.0
		for x: float in w:
			s3 += x
		return s3 / w.size()
	var rumpf := Vector3.ZERO
	for x: Vector3 in brust:
		rumpf += x / brust.size()
	# Rückmeldung 13.12.2026: Wirbelsäule wie beim stehenden Menschen (Gelenke der Wirbelkörper): Lende in leichter
	# Lordose (oben zurück), Brustkorb leicht vor, Hals rund 15–20° vor; kein Hohlkreuz, keine vorgestreckte Brust,
	# kein vorgereckter Hals
	pruefe(rumpf.x > -20.0 and rumpf.x < -4.0 and rumpf.y > 0.0 and rumpf.y < 15.0 and rumpf.z > 10.0 and rumpf.z < 26.0,
		"Wirbelsäule natürlich: Lende %+.1f°, Brustkorb %+.1f°, Hals %+.1f° gegen das Lot" % [rumpf.x, rumpf.y, rumpf.z])
	pruefe(arm.min() > 3.5, "Arme hängen vom Leib ab (mindestens %.1f°)" % arm.min())
	pruefe(mittel.call(kopf) > -4.0 and mittel.call(kopf) < 7.0, "Kopf im Lot vor den Knöcheln (%+.1f cm)" % mittel.call(kopf))
	pruefe(absf(float(r.get("staerke")) - 1.0) < 0.01 and blick.max() - blick.min() > 0.03,
		"die Figur steht nicht starr: Kopf und Blick bewegen sich (Spanne %.2f)" % (blick.max() - blick.min()))


## Bewegungsprofile (PERSONA Stufe 1): je Name verschieden, fest für denselben Namen; Alte kippen weniger und
## setzen langsamer um; es gibt Leute mit linkem und mit rechtem Lieblingsbein
func _pruefe_profile() -> void:
	var kipp: Array[float] = []
	var lieb := {}
	for i in 60:
		var p := Bewegungsprofil.fuer("Probe %d" % i, {"alter": 30.0, "geschlecht": 1.0}, "")
		kipp.append(float(p["stand"]["kipp"]))
		lieb[int(p["lieblingsbein"])] = true
	kipp.sort()
	var gleich := Bewegungsprofil.fuer("Hans", {"alter": 30.0}, "") == Bewegungsprofil.fuer("Hans", {"alter": 30.0}, "")
	var jung := Bewegungsprofil.fuer("Hans", {"alter": 25.0}, "")
	var alt := Bewegungsprofil.fuer("Hans", {"alter": 72.0}, "")
	pruefe(kipp[-1] - kipp[0] > 0.03 and lieb.size() == 2 and gleich
		and float(alt["stand"]["kipp"]) < float(jung["stand"]["kipp"])
		and float(alt["stand"]["schritt_dauer"]) > float(jung["stand"]["schritt_dauer"]),
		"Bewegungsprofile je Person: Beckenkippen %.2f bis %.2f rad, beide Lieblingsbeine, Alte ruhiger"
		% [kipp[0], kipp[-1]])


var _haende := []
func _merke_haende(sk: Skeleton3D) -> void:
	var hl := sk.get_bone_global_pose(sk.find_bone("hand_l")).origin
	var hr := sk.get_bone_global_pose(sk.find_bone("hand_r")).origin
	_haende.append([hl.z, hr.z])


## Eigener Gang (PERSONA Stufe 3, PulseGangbild): wirkt beim Gehen voll, gleich hinter der Animation; das Abspieltempo
## berücksichtigt die Schrittlänge; die Armschwünge zweier Personen unterscheiden sich; Gangarten und Gehtempo je
## Person verschieden.
func _pruefe_gangbild(f: Figur, anim: AnimationPlayer, v: float) -> void:
	pruefe(f._gangbild != null and f._gangbild.get_index() == 0 and is_equal_approx(float(f._gangbild.get("staerke")), 1.0)
		and f._gangbild_clip == anim.current_animation,
		"Gangbild wirkt beim Gehen (Stärke %.2f, Gang %s)" % [float(f._gangbild.get("staerke")) if f._gangbild else 0.0,
		f._gangbild_clip])
	if f._gangbild == null:
		return
	var schritt := float(f._gangbild_werte()["schritt"])
	var soll := v / (float(Figur._eigentempo[anim.current_animation]) * schritt)
	pruefe(absf(anim.speed_scale - soll) < 0.02, "Abspieltempo %.2f mit Schrittlänge %.2f" % [anim.speed_scale, schritt])
	# Ausschlag der Hände je Seite über einen Zyklus mit zwei verschiedenen Profilen
	var sk: Skeleton3D = f._gangbild.get_parent()
	sk.skeleton_updated.connect(_merke_haende.bind(sk))
	var ausschlag := func() -> Vector2:
		_haende.clear()
		for i in 70:
			f.position.x += v / 60.0
			f._process(1.0 / 60.0)
			await process_frame
		var lo := Vector2(1e9, 1e9)
		var hi := -lo
		for h: Array in _haende:
			lo = Vector2(minf(lo.x, h[0]), minf(lo.y, h[1]))
			hi = Vector2(maxf(hi.x, h[0]), maxf(hi.y, h[1]))
		return hi - lo
	# (das Profil setzt figur.gd jedes Bild aus dem Bewegungsprofil: dort ändern und die Glättung überspringen)
	var gang: Dictionary = f.bewegungsprofil()["gang"]
	var vorher := [gang["arm_l"], gang["arm_r"]]
	var arme := func(wert: float) -> void:
		gang["arm_l"] = wert
		gang["arm_r"] = wert
		f._gangbild_art = ""
		f._gangbild_ist = {}
	arme.call(1.4)
	var weit: Vector2 = await ausschlag.call()
	arme.call(0.5)
	var eng: Vector2 = await ausschlag.call()
	gang["arm_l"] = vorher[0]
	gang["arm_r"] = vorher[1]
	f._gangbild_art = ""
	sk.skeleton_updated.disconnect(_merke_haende)
	pruefe(weit.x > eng.x * 1.6 and weit.y > eng.y * 1.6,
		"Armschwung je Person: Hände schwingen %.0f/%.0f cm statt %.0f/%.0f cm" % [weit.x * 100, weit.y * 100, eng.x * 100,
		eng.y * 100])
	# Gangarten und Tempo über viele Leute
	var arten := {}
	var tempo_min := 9.0
	var tempo_max := 0.0
	var arm_unterschied := 0.0
	for i in 60:
		var g := Figur.new()
		g._name_text = "Probe %d" % i
		g.beruf = ["", "wache", "koch", "knecht", "magd", "ritter"][i % 6]
		arten[g.gangart()] = true
		tempo_min = minf(tempo_min, g.gehtempo())
		tempo_max = maxf(tempo_max, g.gehtempo())
		var w := g._gangbild_werte()
		arm_unterschied = maxf(arm_unterschied, absf(float(w["arm_l"]) - float(w["arm_r"])))
		g.free()
	var alt := Figur.new()
	alt._name_text = "Probe 1"
	alt._alter_jahre = 72.0
	alt._bewegung = Bewegungsprofil.fuer("Probe 1", {"alter": 72.0}, "")
	var jung := Bewegungsprofil.fuer("Probe 1", {"alter": 25.0}, "")
	pruefe(arten.size() >= 3 and tempo_max - tempo_min > 0.15 and arm_unterschied > 0.1
		and float(alt._bewegung["gang"]["rumpf_vor"]) > float(jung["gang"]["rumpf_vor"]) + 0.08
		and float(alt._bewegung["gang"]["schritt"]) < float(jung["gang"]["schritt"])
		and float(alt._bewegung["tempo"]) < float(jung["tempo"]),
		"Gang je Person: Gangarten %s, Tempo %.2f–%.2f, Arme bis %.2f ungleich, Alte vorgeneigt, kürzer, langsamer"
		% [arten.keys(), tempo_min, tempo_max, arm_unterschied])
	alt.free()
