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
	t = Time.get_ticks_usec()
	var mann := PersonaBau.baue({"geschlecht": 1.0, "alter": 30})
	var ms := float(Time.get_ticks_usec() - t) / 1000.0
	var skelett: Skeleton3D = mann.get_node("Armature/Skeleton3D")
	pruefe(skelett.get_bone_count() == 65 and skelett.find_bone("Head") >= 0 and skelett.find_bone("index_02_l") >= 0, "Skelett der Animationen (65 Knochen)")
	var koerper: MeshInstance3D = skelett.get_node("Koerper")
	pruefe(koerper.mesh != null and koerper.skin != null and koerper.skin.get_bind_count() == 65, "Körper mit Bindung an alle Knochen")
	pruefe(ms < 60.0, "Ein Mensch in %.1f ms gebaut" % ms)
	var h_mann := float(mann.get_meta("natur_hoehe"))
	var frau := PersonaBau.baue({"geschlecht": 0.0, "alter": 30})
	var kind := PersonaBau.baue({"geschlecht": 0.5, "alter": 8})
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
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
