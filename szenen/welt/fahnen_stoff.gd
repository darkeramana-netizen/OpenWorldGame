extends Node3D
## Fahnen und Banner aus der Nähe als echter Stoff (Engine-Modul CLOTH, Klasse Stoff, einrichten_flaeche), im Wind
## aus EDEN. Weiter weg bleibt das Tuch des Burgbaus mit dem Wind-Shader (Fahne_<i>, szenen/welt/fahne.gdshader).
##
## Je Fahne ein feines Netz (etwa 30 cm Maschen) mit denselben UV wie das Shader-Tuch: am Mast (Fahne) oder an der
## Stange (Banner) haftet es, der Rest hängt und weht frei. Banner bleiben vor ihrer Wand (Ebene). Abstufung im
## Modul: bis 30 m volle Schrittrate, sonst halbe; ab NAH wieder das Shader-Tuch. Beim Wechsel nach nah rechnet der
## Stoff eine Sekunde vor, damit er schon im Wind hängt. Fahnen aus leichtem Fahnentuch; Banner aus Wolle mit einer
## Saumstange unten (die unterste Reihe trägt ihr Gewicht: etwa so schwer wie das ganze Tuch).

const Burgbau := preload("res://szenen/welt/burgbau.gd")
## bis hier echter Stoff (Rückweg mit 10 m Spielraum)
const NAH := 90.0
const MASCHE := 0.3

var fahnen := PackedFloat32Array()
var _fahnen: Array = []      # je Fahne: {lage, mitte, quelle, arrays, haftung, stoff, aktiv}
var _takt := 0.0


func _ready() -> void:
	if not ClassDB.class_exists("Stoff"):
		return
	for nr in fahnen.size() / 7:
		var lage := Burgbau.fahne_lage(fahnen, nr)
		var start: Vector3 = lage["start"]
		var richtung: Vector3 = lage["richtung"]
		var quer: Vector3 = lage["quer"]
		var teile_l := clampi(roundi(richtung.length() / MASCHE), 12, 32)
		var teile_q := clampi(roundi(quer.length() / MASCHE), 4, 12)
		var ecken := PackedVector3Array()
		var normalen := PackedVector3Array()
		var uv := PackedVector2Array()
		var haftung := PackedFloat32Array()
		var masse := PackedFloat32Array()
		var banner := int(lage["art"]) == 1
		for ia in teile_l + 1:
			for ib in teile_q + 1:
				ecken.append(start + richtung * (float(ia) / teile_l) + quer * (float(ib) / teile_q))
				normalen.append(lage["uz"])
				uv.append(Vector2(float(ia) / teile_l, float(ib) / teile_q))
				haftung.append(1.0 if ia == 0 else 0.0)
				masse.append(float(teile_l) if banner and ia == teile_l else 1.0)
		var idx := PackedInt32Array()
		for ia in teile_l:
			for ib in teile_q:
				var a := ia * (teile_q + 1) + ib
				var b := a + teile_q + 1
				idx.append_array([a, b, b + 1, a, b + 1, a + 1])
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = ecken
		arrays[Mesh.ARRAY_NORMAL] = normalen
		arrays[Mesh.ARRAY_TEX_UV] = uv
		arrays[Mesh.ARRAY_INDEX] = idx
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		# Quelle: unsichtbar, gibt Lage und Material (der Stoff zeichnet selbst)
		var quelle := MeshInstance3D.new()
		quelle.name = "Quelle_%d" % nr
		quelle.mesh = mesh
		var mat := ShaderMaterial.new()
		mat.shader = load("res://szenen/welt/fahne.gdshader")
		mat.set_shader_parameter("art", float(lage["art"]))
		mat.set_shader_parameter("echt", true)
		quelle.material_override = mat
		quelle.visible = false
		add_child(quelle)
		_fahnen.append({"lage": lage, "mitte": start + richtung * 0.5 + quer * 0.5, "quelle": quelle, "arrays": arrays,
			"haftung": haftung, "masse": masse, "stoff": null, "aktiv": false, "phase": randf() * 100.0})


func _process(delta: float) -> void:
	if _fahnen.is_empty():
		return
	var vp := get_viewport()
	var kamera := vp.get_camera_3d() if vp != null else null
	var eden := get_node_or_null("/root/Eden")
	_takt -= delta
	var umschalten := _takt <= 0.0
	if umschalten:
		_takt = 0.25
	var t := Time.get_ticks_msec() * 0.001
	for f: Dictionary in _fahnen:
		var mitte: Vector3 = to_global(f["mitte"])
		if umschalten and kamera != null:
			var d := kamera.global_position.distance_to(mitte)
			var nah := d < (NAH + 10.0 if f["aktiv"] else NAH)
			if nah != f["aktiv"]:
				_schalte(f, nah, eden, mitte)
		if f["aktiv"] and eden != null:
			f["stoff"].set("luft", _luft(eden, mitte, t + float(f["phase"])))


## Wind am Tuch mit eigenen Böen (zwischen 50 und 130 % der Stärke, schneller wechselnd als an Figuren)
func _luft(eden: Node, ort: Vector3, t: float) -> Vector3:
	var w: Vector3 = eden.wind(ort)
	return w * (0.9 + 0.4 * sin(t * 1.9) * sin(t * 0.71 + 0.4))


func _schalte(f: Dictionary, nah: bool, eden: Node, mitte: Vector3) -> void:
	var nr: int = _fahnen.find(f)
	var fern := get_parent().get_node_or_null("Fahne_%d" % nr) as GeometryInstance3D
	if nah and f["stoff"] == null and not _einrichten(f):
		return
	f["aktiv"] = nah
	var stoff: MeshInstance3D = f["stoff"]
	stoff.visible = nah
	stoff.set("selbst_rechnen", nah)
	if fern != null:
		fern.visible = not nah
	if nah:
		# eine Sekunde vorrechnen: das Tuch hängt schon im Wind, wenn es sichtbar wird
		stoff.call("zuruecksetzen")
		if eden != null:
			stoff.set("luft", _luft(eden, mitte, 0.0))
		for i in 60:
			stoff.call("schritt", 1.0 / 60.0)


func _einrichten(f: Dictionary) -> bool:
	var quelle: MeshInstance3D = f["quelle"]
	var lage: Dictionary = f["lage"]
	var stoff: MeshInstance3D = ClassDB.instantiate("Stoff")
	stoff.name = "Stoff_" + String(quelle.name).trim_prefix("Quelle_")
	stoff.set("selbst_rechnen", false)
	add_child(stoff)
	stoff.call("stoffart_setzen", "wolle" if int(lage["art"]) == 1 else "fahnentuch")
	# Bewegungsraum: das freie Ende darf überall hin, die Weitbindungen halten die Länge
	stoff.set("spielraum", float(lage["laenge"]) * 2.0 + float(lage["breite"]))
	stoff.set("mitnahme", 1.0)
	stoff.set("daempfung", 0.12)
	stoff.set("abstufung", true)
	stoff.set("voll_bis", 30.0)
	stoff.set("halb_bis", NAH + 20.0)
	stoff.call("quelle_vorgeben", quelle.mesh, f["arrays"])
	if not stoff.call("einrichten_flaeche", quelle, f["haftung"], f["masse"]):
		stoff.queue_free()
		_fahnen.erase(f)
		return false
	stoff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	if int(lage["art"]) == 1:
		# Banner: die Wand liegt hinter der Stange (Fuß, Normale lokal z)
		var uz: Vector3 = lage["uz"]
		stoff.call("ebene_hinzufuegen", to_global(lage["fuss"]), (global_transform.basis * uz).normalized())
	f["stoff"] = stoff
	return true
