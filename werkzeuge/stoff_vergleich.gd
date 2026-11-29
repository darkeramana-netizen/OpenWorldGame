extends SceneTree
## Probe für das Stoffmodul (CLOTH): alle Menschenmodelle mit echtem Stoff, Körper und Beine bewegen sich nach einem
## festen Muster, 150 Schritte zu 1/60 s (ein Strang, ohne Takt). Schreibt alle Stoffpunkte in eine Datei, damit sich
## zwei Fassungen der Bibliothek vergleichen lassen.
## Aufruf: godot --headless --path . --script res://werkzeuge/stoff_vergleich.gd -- <ausgabe.txt> [<vergleich.txt>]

const MENSCHEN := "res://modelle/figuren/menschen/"
const Figur := preload("res://szenen/figuren/figur.gd")


func _initialize() -> void:
	_lauf.call_deferred()


func _lauf() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args()
	var welt := Node3D.new()
	root.add_child(welt)
	var modelle: Array = []      # [Modell, Skelett, Stoffe]
	var x := -8.0
	for name_ in DirAccess.get_directories_at(MENSCHEN):
		var pfad := MENSCHEN + name_ + "/" + name_ + ".gltf"
		if not ResourceLoader.exists(pfad):
			continue
		var modell: Node3D = (load(pfad) as PackedScene).instantiate()
		welt.add_child(modell)
		modell.position = Vector3(x, 0, 0)
		x += 1.5
		var skelett: Skeleton3D = modell.get_node("Armature/Skeleton3D")
		await process_frame
		Figur.stoff_daten_vorgeben(pfad, skelett)
		var neu: Array = Figur.stoff_echt_einrichten(skelett)
		# STOFF_OHNE="Umhang,…": diese Teile weglassen (Vergleich mit einem Stand ohne sie)
		for weg in OS.get_environment("STOFF_OHNE").split(",", false):
			for st: Node in neu.duplicate():
				if String(st.get_meta("quelle")) == weg:
					neu.erase(st)
					st.queue_free()
		for st: MeshInstance3D in neu:
			st.visible = true
			# STOFF_STUFE=1: halbe Schrittrate (Abstufung im Modul), zum Messen
			if OS.get_environment("STOFF_STUFE") != "":
				st.set("stufe", int(OS.get_environment("STOFF_STUFE")))
		modelle.append([modell, skelett, neu])
	# STOFF_LUFT="x,y,z": Wind am Stoff (m/s)
	var luft := Vector3.ZERO
	if OS.get_environment("STOFF_LUFT") != "":
		var w := OS.get_environment("STOFF_LUFT").split(",")
		luft = Vector3(float(w[0]), float(w[1]), float(w[2]))
	var dt := 1.0 / 60.0
	var t0 := Time.get_ticks_usec()
	var schritte := 0
	for i in 150:
		var t := i * dt
		for m: Array in modelle:
			var modell: Node3D = m[0]
			var sk: Skeleton3D = m[1]
			modell.position.z = t * 1.4                         # gehen
			modell.rotation.y = sin(t * 0.8) * 0.4              # sich umsehen
			for seite in [["thigh_l", 1.0], ["thigh_r", -1.0]]:
				var k := sk.find_bone(seite[0])
				if k >= 0:
					var w: float = sin(t * 6.0) * 0.5 * float(seite[1])
					sk.set_bone_pose_rotation(k, sk.get_bone_rest(k).basis.get_rotation_quaternion() * Quaternion(Vector3.RIGHT, w))
			for st: Object in m[2]:
				st.set("luft", luft)
				st.call("schritt", dt)
				schritte += 1
	var us := float(Time.get_ticks_usec() - t0) / maxf(schritte, 1)
	var zeilen := PackedStringArray()
	var punkte := 0
	for m: Array in modelle:
		for st: Object in m[2]:
			var orte: PackedVector3Array = st.call("orte")
			punkte += orte.size()
			for p in orte:
				zeilen.append("%.6f %.6f %.6f" % [p.x, p.y, p.z])
	print("STOFFE %d, Punkte %d, %.0f µs je Stoff und Bild" % [schritte / 150, punkte, us])
	if args.size() > 0:
		var f := FileAccess.open(args[0], FileAccess.WRITE)
		f.store_string("\n".join(zeilen))
		f.close()
	if args.size() > 1 and FileAccess.file_exists(args[1]):
		var alt := FileAccess.get_file_as_string(args[1]).split("\n")
		var groesste := 0.0
		var summe := 0.0
		var nan := false
		for i in mini(alt.size(), zeilen.size()):
			var a := alt[i].split(" ")
			var b := zeilen[i].split(" ")
			for k in 3:
				var d := absf(float(a[k]) - float(b[k]))
				if is_nan(d):
					nan = true
				groesste = maxf(groesste, d)
				summe += d
		print("VERGLEICH Punkte %d gegen %d, größte Abweichung %.6f m, mittlere %.4f m%s" % [zeilen.size(), alt.size(),
			groesste, summe / maxf(zeilen.size() * 3, 1), " (NaN!)" if nan else ""])
	quit()
