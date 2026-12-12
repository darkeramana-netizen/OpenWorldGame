extends SceneTree
## Bewegungen aus Motion Capture (N1): bewegungen.glb ersetzt die gleichnamigen Quaternius-Animationen, die Gangarten
## laufen auf der Stelle mit geschlossener Schleife, die Füße berühren den Boden und dringen nicht ein, das Eigentempo
## aus bewegungen.json bestimmt die Abspielgeschwindigkeit; Herkunft belegt. Stufe 2: Sitzen (Sitzhöhe wie das
## Quaternius-Sitzen, auf dem die Bänke beruhen), Knien und Aufheben (einmalig, ohne Schleife).
## Aufruf: godot --headless --path . --script res://tests/test_bewegungen.gd

const NEU := ["Idle", "Idle_Talking", "Walk", "Jog_Fwd", "Sprint", "Sitting_Idle", "Sitting_Talking", "Crouch_Idle",
	"Idle_Ruecken", "Idle_Verschraenkt", "Idle_Hueften", "Idle_Links", "Idle_Rechts", "Idle_Links_Seit",
	"Idle_Rechts_Seit", "Idle_Ruecken_Links", "Idle_Ruecken_Rechts", "Idle_Verschraenkt_Links", "Idle_Verschraenkt_Rechts",
	"Idle_Hueften_Links", "Idle_Hueften_Rechts", "Idle_Alt", "Idle_Muede", "Idle_Moench"]
const EINMAL := ["PickUp_Table"]
## Beckenhöhe (Knochen pelvis, m) je Bewegung, sonst stehend 0,6–1,1
const BECKEN := {"Sitting_Idle": [0.5, 0.58], "Sitting_Talking": [0.5, 0.58], "Crouch_Idle": [0.35, 0.75],
	"PickUp_Table": [0.35, 1.1]}
const GANG := {"Walk": [1.0, 1.5], "Jog_Fwd": [2.8, 3.8], "Sprint": [3.6, 7.5]}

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
		if n.ends_with("Links") or n.ends_with("Rechts") or n.ends_with("_Seit"):
			_pruefe_standbein(ap, sk, n)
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


## Gewicht auf einem Bein (PERSONA Phase 1): Hüfte über dem Standbein höher, Schultern gegenläufig, Standbein fast
## gestreckt und Spielbein gebeugt, Becken und Kopf über dem Standfuß
func _pruefe_standbein(ap: AnimationPlayer, sk: Skeleton3D, n: String) -> void:
	var an := ap.get_animation(n)
	ap.play(n, 0.0)
	ap.seek(an.length * 0.5, true)
	var st := "l" if "Links" in n else "r"
	var sp := "r" if st == "l" else "l"
	var huefte := _ort(sk, "thigh_" + st).y - _ort(sk, "thigh_" + sp).y
	var schulter := _ort(sk, "upperarm_" + st).y - _ort(sk, "upperarm_" + sp).y
	var knie := func(s: String) -> float:
		return rad_to_deg((_ort(sk, "calf_" + s) - _ort(sk, "thigh_" + s)).angle_to(_ort(sk, "foot_" + s) - _ort(sk, "calf_" + s)))
	var waag := func(a: Vector3, b: Vector3) -> float: return Vector2(a.x - b.x, a.z - b.z).length()
	var becken := _ort(sk, "pelvis")
	var kopf := _ort(sk, "Head")
	var fs := _ort(sk, "foot_" + st)
	var fp := _ort(sk, "foot_" + sp)
	pruefe(huefte > 0.015 and schulter < -0.005 and knie.call(st) < 6.0 and knie.call(sp) > 8.0
		and waag.call(becken, fs) < waag.call(becken, fp) and waag.call(kopf, fs) < waag.call(kopf, fp),
		"%s: Hüfte über dem Standbein %+.1f cm, Schulter %+.1f cm, Knie %.1f° / %.1f°, Becken %.0f cm vom Standfuß"
		% [n, huefte * 100.0, schulter * 100.0, knie.call(st), knie.call(sp), waag.call(becken, fs) * 100.0])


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
		and f.stehhaltung() in Figur.STEHFAMILIEN[f.stehfamilie()],
		"die Figur steht in ihrer Stehhaltung (%s, Familie %s)" % [anim.current_animation, f.stehfamilie()])
	# Gewicht verlagern: nach einiger Zeit eine andere Haltung derselben Familie, mit langsamem Übergang
	var vorher := f.stehhaltung()
	var gesehen := {vorher: true}
	for i in 12:
		f._stand_wechseln(45.0)
		gesehen[f.stehhaltung()] = true
	var familie_gleich := true
	for h: String in gesehen:
		familie_gleich = familie_gleich and h in Figur.STEHFAMILIEN[f.stehfamilie()]
	pruefe(gesehen.size() >= 2 and familie_gleich, "die Figur verlagert das Gewicht: %s" % [gesehen.keys()])
	for i in 3:
		await process_frame
	pruefe(anim.current_animation == f.stehhaltung(), "sie spielt die neue Haltung (%s)" % anim.current_animation)
	var fest := Figur.new()
	fest._stehen = "Idle_Muede"
	fest._stand_wechseln(100.0)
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
	pruefe(gezaehlt.size() >= 5 and int(gezaehlt.get("Idle", 0)) < 5 and wache_ruecken >= 10 and kind.stehhaltung() == "Idle",
		"Stehhaltungen verschieden je Name: %s, Wachen mit Händen auf dem Rücken %d von 60" % [gezaehlt, wache_ruecken])
	kind.free()
	var v := float(Figur._eigentempo["Walk"])
	for i in 90:
		f.position.x += v / 60.0
		f._process(1.0 / 60.0)
	pruefe(anim.current_animation == "Walk" and absf(anim.speed_scale - 1.0) < 0.15,
		"bei %.2f m/s geht die Figur mit Abspieltempo %.2f" % [v, anim.speed_scale])
	f.free()
