extends SceneTree
## Standhaltung herausschreiben (Rückmeldung 16.12.2026, Wache „verbuggt“): baut eine Figur mit einem Kleidungssatz,
## stellt sie wie für Bilder hin (PersonaBau.praesentieren, dazu die Teilknochen im Szenenbaum) und schreibt
##  - je Knochen die Skinning-Matrix der Standhaltung (globale Pose · Bindung⁻¹, ohne Figurmaßstab),
##  - je Fläche (Körper und Kleidungsstücke) die Ecken in Bindung und im Stand und die Dreiecke.
## mensch_bauen.py legt damit Waffenrock und Umhang im Stand an den Körper; die Messung im Test liest dieselben Daten.
## Aufruf: godot --headless --path . --script res://werkzeuge/stand_ausgabe.gd -- <satz> <geschlecht 0/1> <ziel.json>
##         [makro-json]
## Satz "-": ohne Kleidung und nur die Knochen (werkzeuge/persona_stand/stand_m.json, stand_w.json für
## persona_kleidung.py; neu schreiben, wenn sich Körper, Skelett oder Präsentationshaltung ändern).
var _ziel := ""
var _modell: Node3D
var _nackt: Node3D             # derselbe Körper ohne Kleidung: unter der Kleidung sind Körperflächen ausgeschnitten
var _n := 0
var _fertig := false
var _nur_knochen := false
var _nackt_matrizen: Array[Transform3D] = []   # Haut des nackten Körpers, im Signal seines Skeletts gelesen


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	_ziel = a[2]
	var makro := {"geschlecht": float(a[1]), "alter": 25.0, "muskeln": 0.5, "gewicht": 0.5, "groesse": 0.5}
	if a.size() > 3:
		var extra: Variant = JSON.parse_string(a[3])
		if extra is Dictionary:
			makro.merge(extra, true)
	var teile: Array = []
	_nur_knochen = a[0] == "-"
	for t: String in ([] if _nur_knochen else PersonaBau.kleidung(a[0])):
		if not t.ends_with("_fern") and not t.ends_with("_voll"):
			teile.append(t)
	_modell = PersonaBau.baue(makro, {}, null, teile)
	root.add_child(_modell)
	PersonaBau.praesentieren(_modell)
	_nackt = PersonaBau.baue(makro, {}, null, [])
	root.add_child(_nackt)
	_nackt.set_meta("arm_ab", _modell.get_meta("arm_ab", 0.0))   # gleiche Haltung der Arme wie bekleidet
	PersonaBau.praesentieren(_nackt)
	# Die Posen erst im Signal skeleton_updated lesen: nur dort enthalten sie die Modifikatoren (Teilknochen an Schulter
	# und Armen). Aus _process gelesen fehlten sie, und Körper, Kittel und Kettenhemd standen an Schultern und Armen
	# bis 8,6 cm anders als im Bild (Rückmeldung 16.12.2026: Kettenhemd stach im Bild durch den Waffenrock, gemessen nicht).
	var sk: Skeleton3D = _modell.get_node("Armature/Skeleton3D")
	sk.skeleton_updated.connect(func() -> void: _aktualisiert(sk))
	var skn: Skeleton3D = _nackt.get_node("Armature/Skeleton3D")
	skn.skeleton_updated.connect(func() -> void: _nackt_lesen(skn))


func _nackt_lesen(skn: Skeleton3D) -> void:
	if _n < 3:
		return
	var kn: MeshInstance3D = skn.get_node("Koerper")
	_nackt_matrizen = []
	for k in kn.skin.get_bind_count():
		_nackt_matrizen.append(skn.get_bone_global_pose(skn.find_bone(String(kn.skin.get_bind_name(k))))
			* kn.skin.get_bind_pose(k))


func _aktualisiert(sk: Skeleton3D) -> void:
	# nach den Modifikatoren (Teilknochen) dieses Bilds: Posen und gebackene Flächen passen zusammen
	if _n < 4 or _fertig or (_nackt_matrizen.is_empty() and not _nur_knochen):
		return
	_fertig = true
	var aus := {"knochen": {}, "flaechen": {}}
	var skin: Skin = null
	for c in sk.get_children():
		if c is MeshInstance3D:
			skin = (c as MeshInstance3D).skin
			break
	var matrizen: Array[Transform3D] = []
	for k in skin.get_bind_count():
		var name_ := String(skin.get_bind_name(k))
		var i := sk.find_bone(name_)
		var m := sk.get_bone_global_pose(i) * skin.get_bind_pose(k)
		matrizen.append(m)
		aus["knochen"][name_] = [m.basis.x.x, m.basis.y.x, m.basis.z.x, m.origin.x,
			m.basis.x.y, m.basis.y.y, m.basis.z.y, m.origin.y,
			m.basis.x.z, m.basis.y.z, m.basis.z.z, m.origin.z]
	for c in sk.get_children():
		if not c is MeshInstance3D or _nur_knochen:
			continue
		var mi := c as MeshInstance3D
		var roh := mi.mesh.surface_get_arrays(0)
		# jede Fläche mit ihrer eigenen Haut: Stücke mit Kettenknochen (Umhang, Waffenrock) haben eine andere
		# Reihenfolge der Bindungen als der Körper
		var eigene: Array[Transform3D] = matrizen
		if mi.skin != null and mi.skin != skin:
			eigene = []
			for k in mi.skin.get_bind_count():
				eigene.append(sk.get_bone_global_pose(sk.find_bone(String(mi.skin.get_bind_name(k))))
					* mi.skin.get_bind_pose(k))
		aus["flaechen"][String(mi.name)] = {"bind": _flach(roh[Mesh.ARRAY_VERTEX]),
			"stand": _flach(_skinnen(roh, eigene)), "dreiecke": Array(roh[Mesh.ARRAY_INDEX])}
		if OS.get_environment("STAND_GEWICHTE") != "":       # zum Untersuchen: Knochen und Gewichte je Ecke
			var namen_: Array = []
			var sk_: Skin = mi.skin if mi.skin != null else skin
			for k in sk_.get_bind_count():
				namen_.append(String(sk_.get_bind_name(k)))
			aus["flaechen"][String(mi.name)]["knochen_namen"] = namen_
			aus["flaechen"][String(mi.name)]["knochen"] = Array(roh[Mesh.ARRAY_BONES])
			aus["flaechen"][String(mi.name)]["gewichte"] = Array(roh[Mesh.ARRAY_WEIGHTS])
	if _nur_knochen:
		aus.erase("flaechen")
		_schreiben(aus)
		return
	var kn: MeshInstance3D = _nackt.get_node("Armature/Skeleton3D/Koerper")
	var rn := kn.mesh.surface_get_arrays(0)
	aus["flaechen"]["Koerper_voll"] = {"bind": _flach(rn[Mesh.ARRAY_VERTEX]), "stand": _flach(_skinnen(rn, _nackt_matrizen)),
		"dreiecke": Array(rn[Mesh.ARRAY_INDEX])}
	_schreiben(aus)


func _schreiben(aus: Dictionary) -> void:
	var f := FileAccess.open(_ziel, FileAccess.WRITE)
	f.store_string(JSON.stringify(aus, "", false))
	f.close()
	print("Standhaltung geschrieben: ", _ziel, " (", (aus.get("flaechen", {}) as Dictionary).keys(), ")")
	quit()


## lineares Skinning wie auf der Grafikkarte (ohne Darstellungsserver geht bake_mesh_from_current_skeleton_pose nicht)
func _skinnen(roh: Array, matrizen: Array[Transform3D]) -> PackedVector3Array:
	var v: PackedVector3Array = roh[Mesh.ARRAY_VERTEX]
	var kn: PackedInt32Array = roh[Mesh.ARRAY_BONES]
	var gw: PackedFloat32Array = roh[Mesh.ARRAY_WEIGHTS]
	var r := PackedVector3Array()
	r.resize(v.size())
	if kn.is_empty():
		return v
	var n := kn.size() / v.size()
	for i in v.size():
		var p := Vector3.ZERO
		for j in n:
			var w := gw[i * n + j]
			if w > 0.0:
				p += (matrizen[kn[i * n + j]] * v[i]) * w
		r[i] = p
	return r


func _flach(p: PackedVector3Array) -> Array:
	var r: Array = []
	r.resize(p.size() * 3)
	for i in p.size():
		r[3 * i] = snappedf(p[i].x, 0.00001)
		r[3 * i + 1] = snappedf(p[i].y, 0.00001)
		r[3 * i + 2] = snappedf(p[i].z, 0.00001)
	return r


func _process(_d: float) -> bool:
	_n += 1
	if _n > 60 and not _fertig:
		push_error("Standhaltung: kein Skelett-Update erhalten")
		quit(1)
	return _fertig
