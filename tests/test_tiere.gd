extends SceneTree
## Tiere (szenen/figuren/tier.gd, T1): realistische Modelle in echter Größe, Blick nach -z, Füße auf dem Boden;
## eigene Animationen (Pferd, Esel) ohne Wurzelbewegung, Gangarten der übrigen aus PULSE (PulseGang) mit bewegten
## Beinen; Fellfarben getönt; Herkunft belegt.
## Aufruf: godot --headless --path . --script res://tests/test_tiere.gd

const TIER := preload("res://szenen/figuren/tier.gd")
const NAMEN := ["Pferd", "Kuh", "Schaf", "Schwein", "Hund", "Katze", "Wolf", "Esel"]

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
	pruefe(ClassDB.class_exists("PulseGang"), "Engine-Modul PULSE mit PulseGang geladen")
	var tiere: Array[Node3D] = []
	var t0 := Time.get_ticks_msec()
	for a in NAMEN.size():
		var t: Node3D = TIER.new()
		t.art = a
		t.position = Vector3(a * 4.0, 0, 0)
		root.add_child(t)
		tiere.append(t)
	var bauzeit := Time.get_ticks_msec() - t0
	await process_frame
	for a in NAMEN.size():
		_pruefe_tier(tiere[a], a)
	pruefe(bauzeit < 8000, "Acht Tiere gebaut in %d ms (Messen und Gangarten einmal je Art)" % bauzeit)
	# ein zweites Tier derselben Art nutzt Maße und Gangarten weiter
	t0 = Time.get_ticks_usec()
	var zweites: Node3D = TIER.new()
	zweites.art = 2
	root.add_child(zweites)
	var ms := float(Time.get_ticks_usec() - t0) / 1000.0
	pruefe(ms < 60.0 and zweites._anim.get_animation_library("pulse") == tiere[2]._anim.get_animation_library("pulse"),
		"Weiteres Schaf in %.1f ms, Gangarten geteilt" % ms)
	_pruefe_esel(tiere[7])
	_pruefe_felle()
	_pruefe_quellen()
	_ende()


func _modell(t: Node3D) -> Node3D:
	for k in t.get_children():
		if k.has_meta("tier_teil"):
			return k
	return null


func _pruefe_tier(t: Node3D, a: int) -> void:
	var name: String = NAMEN[a]
	var m := _modell(t)
	pruefe(m != null, "%s: Modell geladen (%s.glb)" % [name, TIER.DATEIEN[a]])
	if m == null:
		return
	# Größe und Füße: Hülle der Haut im Raum des Tiers
	var huelle: AABB = m.transform * TIER._huelle(m)
	var soll: float = TIER.HOEHEN[a]
	pruefe(absf(huelle.size.y - soll) < soll * 0.05 and absf(huelle.position.y) < soll * 0.03,
		"%s: %.2f m hoch (soll %.2f), Füße bei %.3f m" % [name, huelle.size.y, soll, huelle.position.y])
	pruefe(huelle.size.z > huelle.size.x, "%s: länger als breit, längs zu z (%.2f × %.2f m)" % [name, huelle.size.z, huelle.size.x])
	# Blick nach -z: der Kopf liegt vorn
	var sk: Skeleton3D = m.find_children("*", "Skeleton3D", true, false)[0]
	var kopf_name: String = TIER.SKELETTE[a]["kopf"] if TIER.SKELETTE.has(a) else TIER.KOEPFE[a][0]
	var kopf := TIER._knochen(sk, kopf_name)
	var kopf_z := (TIER._relativ(sk, t) * sk.get_bone_global_pose(kopf)).origin.z
	pruefe(kopf >= 0 and kopf_z < huelle.get_center().z - huelle.size.z * 0.2, "%s: Kopf vorn (z %.2f, Mitte %.2f)" % [name, kopf_z, huelle.get_center().z])
	# Animationen
	var namen: Dictionary = t._namen
	pruefe(namen.has("stehen") and namen.has("gehen") and (namen.has("traben") or namen.has("laufen")),
		"%s: Stehen, Gehen, Traben oder Laufen (%s)" % [name, ", ".join(namen.values())])
	if a == 0:
		# Pferd: Stehen, Trab und Galopp aus dem Modell, der Schritt aus PULSE
		pruefe(String(namen["gehen"]).begins_with("pulse/") and namen["traben"] == "traben" and namen["laufen"] == "laufen",
			"Pferd: Schritt aus PULSE, Trab und Galopp aus dem Modell")
	elif TIER.SKELETTE.has(a):
		pruefe(String(namen["gehen"]).begins_with("pulse/") and String(namen["traben"]).begins_with("pulse/"),
			"%s: Gang und Trab aus PULSE" % name)
	# Gehen bewegt die Füße: Weg des untersten Gelenks eines Hinterbeins über einen Zyklus
	var ap: AnimationPlayer = t._anim
	ap.play(namen["gehen"], 0.0)
	var laenge := ap.current_animation_length
	var fuss := _fuss(sk, a)
	var lo := Vector3.INF
	var hi := -Vector3.INF
	for i in 12:
		ap.seek(laenge * i / 12.0, true)
		var p := (TIER._relativ(sk, t) * sk.get_bone_global_pose(fuss)).origin
		lo = lo.min(p)
		hi = hi.max(p)
	pruefe(hi.z - lo.z > soll * 0.12 and hi.y - lo.y > soll * 0.015,
		"%s: Beim Gehen schwingt der Hinterfuß (%.2f m vor und zurück, %.2f m Hub)" % [name, hi.z - lo.z, hi.y - lo.y])
	# Modelle von kenchoo: Die Pfoten hingen an IK-Zielknochen an der Wurzel und blieben stehen, während die Beine
	# liefen (Gummibeine). Jetzt hängen sie am Unterschenkel: ihr Abstand dazu bleibt über den Zyklus gleich.
	if TIER.SKELETTE.get(a) == TIER._KENCHOO:
		var pfote := TIER._knochen(sk, "IKBackLeg.L")
		var unter := TIER._knochen(sk, "BackLowerLeg.L")
		var spanne := Vector2(INF, -INF)
		for i in 12:
			ap.seek(laenge * i / 12.0, true)
			var d := sk.get_bone_global_pose(pfote).origin.distance_to(sk.get_bone_global_pose(unter).origin)
			spanne = Vector2(minf(spanne.x, d), maxf(spanne.y, d))
		pruefe(pfote >= 0 and sk.get_bone_parent(pfote) == unter and spanne.y - spanne.x < spanne.y * 0.02,
			"%s: Pfote folgt dem Bein (Abstand zum Unterschenkel %.3f–%.3f)" % [name, spanne.x, spanne.y])
	if a == 4:
		var neutral := TIER._knochen(sk, "neutral_bone")
		pruefe(neutral >= 0 and sk.get_bone_global_pose(neutral).basis.get_scale().x < 0.01,
			"Hund: lose Teilchen am neutral_bone ausgeblendet")
	ap.play(namen["stehen"], 0.0)


## unterstes Gelenk des linken Hinterbeins (Fessel oder Sprunggelenk)
func _fuss(sk: Skeleton3D, a: int) -> int:
	if TIER.SKELETTE.has(a):
		var kette: Array = TIER.SKELETTE[a]["beine"][0]
		return TIER._knochen(sk, kette[kette.size() - 1])
	return TIER._knochen(sk, {7: "L_Foot"}[a])


func _pruefe_esel(esel: Node3D) -> void:
	var ap: AnimationPlayer = esel._anim
	var a := ap.get_animation("gehen")
	var wandert := false
	for t in a.get_track_count():
		if a.track_get_type(t) == Animation.TYPE_POSITION_3D and a.track_get_key_count(t) > 1:
			var d := (a.track_get_key_value(t, a.track_get_key_count(t) - 1) as Vector3) - (a.track_get_key_value(t, 0) as Vector3)
			wandert = wandert or d.length() > 1.0
	var tempo := float(esel._eigentempo.get(a, 0.0))
	pruefe(not wandert and tempo > 0.6 and tempo < 1.4,
		"Esel: Gehen ohne Wurzelbewegung, Eigentempo %.2f m/s (Animation läuft mit dem echten Tempo)" % tempo)


## Fellfarbe einer Fläche: Tönung des Fellshaders (tier_fell.gdshader), sonst die Farbe des Standardmaterials.
func _fellfarbe(mi: MeshInstance3D) -> Vector3:
	var mat := mi.get_surface_override_material(0)
	if mat is ShaderMaterial:
		return (mat as ShaderMaterial).get_shader_parameter("farbe")
	if mat is BaseMaterial3D:
		var c := (mat as BaseMaterial3D).albedo_color
		return Vector3(c.r, c.g, c.b)
	return Vector3.ONE


func _pruefe_felle() -> void:
	var farben := {}
	for i in 12:
		var p: Node3D = TIER.new()
		p.art = 0
		p.position = Vector3(i * 7.3, 0, -20.0 - i * 3.1)
		root.add_child(p)
		var m := _modell(p)
		for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
			farben[str(_fellfarbe(mi))] = true
			break
	pruefe(farben.size() >= 3, "Pferde je nach Platz verschieden gefärbt (%d Felle bei 12 Pferden)" % farben.size())
	# Kuh und Schwein: umgefärbte Farbtexturen (werkzeuge/tiere_umfaerben.py); Mittel der Textur rotbraun bzw. dunkel
	for paar in [[1, "kuh_rotbunt.jpg", "Kuh rotbunt (keine schwarzbunte Holsteinerin im Mittelalter)"],
			[3, "schwein_landschwein.jpg", "Schwein dunkel graubraun (kein rosiges Mastschwein)"]]:
		var tier: Node3D = TIER.new()
		tier.art = paar[0]
		root.add_child(tier)
		var gut := false
		var mittel := Color()
		for mi: MeshInstance3D in _modell(tier).find_children("*", "MeshInstance3D", true, false):
			var mat := mi.get_surface_override_material(0) as ShaderMaterial
			var tex: Texture2D = mat.get_shader_parameter("albedo_tex") if mat != null else null
			if tex != null and tex.resource_path.ends_with(paar[1]):
				var bild := tex.get_image()
				if bild.is_compressed():
					bild.decompress()
				bild.resize(16, 16)
				for y in 16:
					for x in 16:
						mittel += bild.get_pixel(x, y) / 256.0
				gut = (mittel.r > mittel.b + 0.08) if paar[0] == 1 else (mittel.get_luminance() < 0.3)
		pruefe(gut, "%s (Mittel %s)" % [paar[2], mittel])
	pruefe(float(TIER.FELL[2].get("kontrast", 1.0)) < 0.8,
		"Schaf: Wolle mit gemildertem Kontrast (Rillen wirkten wie zerknittertes Papier)")


func _pruefe_quellen() -> void:
	var text := FileAccess.get_file_as_string("res://modelle/tiere/QUELLEN.md")
	var fehlt := []
	for d in TIER.DATEIEN:
		if not (d + ".glb") in text:
			fehlt.append(d)
	pruefe(fehlt.is_empty() and "CC BY 4.0" in text, "Herkunft und Lizenz aller Tiere in modelle/tiere/QUELLEN.md %s" % [fehlt])


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
