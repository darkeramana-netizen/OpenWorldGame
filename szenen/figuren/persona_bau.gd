class_name PersonaBau
## Figurenbaukasten im Spiel (Engine-Modul PERSONA, Klasse PersonaKoerper; docs/technik-weg.md): baut aus Reglern
## einen Menschen mit Skelett, das die vorhandenen Animationen versteht (Armature/Skeleton3D, Knochen wie die
## Quaternius-Figuren). Daten: modelle/figuren/persona (werkzeuge/persona_daten.py, MakeHuman CC0).
##   var modell := PersonaBau.baue({"geschlecht": 1.0, "alter": 40, "gewicht": 0.6}, {"nose/nose-scale-horiz-incr": 0.4})
## Regler für den Charaktereditor: PersonaBau.regler() (Name, Gruppe, Ziele, zweiseitig) und PersonaBau.makro().

const DATEN := "res://modelle/figuren/persona/"

static var _koerper: RefCounted = null
static var _regler_daten: Dictionary = {}


static func bereit() -> bool:
	if _koerper != null:
		return true
	if not ClassDB.class_exists("PersonaKoerper"):
		return false
	var k: RefCounted = ClassDB.instantiate("PersonaKoerper")
	var kd := FileAccess.get_file_as_bytes(DATEN + "koerper.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
	var zd := FileAccess.get_file_as_bytes(DATEN + "ziele.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
	if not k.lade(kd, zd):
		push_error("PERSONA: " + String(k.fehler()))
		return false
	_koerper = k
	var r: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN + "regler.json"))
	_regler_daten = r if r is Dictionary else {}
	return true


static func regler() -> Array:
	return _regler_daten.get("regler", []) if bereit() else []


static func makro() -> Array:
	return _regler_daten.get("makro", []) if bereit() else []


## Reglerwerte (Name aus regler(), −1 … 1 bzw. 0 … 1) in Zielgewichte umsetzen
static func ziele_aus_reglern(werte: Dictionary) -> Dictionary:
	var aus := {}
	for r: Dictionary in regler():
		if not werte.has(r["name"]):
			continue
		var w := float(werte[r["name"]])
		var ziele: Array = r["ziele"]
		if r["zweiseitig"]:
			if w < 0.0:
				aus[ziele[0]] = -w
			elif w > 0.0:
				aus[ziele[1]] = w
		else:
			aus[ziele[0]] = clampf(w, 0.0, 1.0)
	return aus


## Ein Mensch: Node3D „Modell“ mit Armature/Skeleton3D und dem Körper (MeshInstance3D „Koerper“), auf seine natürliche
## Größe skaliert. ziele: Zielname → Gewicht (oder ziele_aus_reglern).
static func baue(makro_: Dictionary, ziele: Dictionary = {}, haut: Material = null) -> Node3D:
	if not bereit():
		return null
	var e: Dictionary = _koerper.baue(makro_, ziele)
	var modell := Node3D.new()
	modell.name = "Modell"
	var armatur := Node3D.new()
	armatur.name = "Armature"
	modell.add_child(armatur)
	var skelett := Skeleton3D.new()
	skelett.name = "Skeleton3D"
	armatur.add_child(skelett)
	var knochen: Array = e["knochen"]
	var skin := Skin.new()
	for i in knochen.size():
		var k: Dictionary = knochen[i]
		skelett.add_bone(k["name"])
	for i in knochen.size():
		var k: Dictionary = knochen[i]
		var eltern: int = k["eltern"]
		var ruhe: Transform3D = k["ruhe"]
		if eltern >= 0:
			skelett.set_bone_parent(i, eltern)
			ruhe = (knochen[eltern]["ruhe"] as Transform3D).affine_inverse() * ruhe
		skelett.set_bone_rest(i, ruhe)
		skin.add_named_bind(k["name"], (k["bind"] as Transform3D).affine_inverse())
	skelett.reset_bone_poses()
	var koerper := MeshInstance3D.new()
	koerper.name = "Koerper"
	koerper.mesh = e["mesh"]
	koerper.skin = skin
	if haut != null:
		koerper.material_override = haut
	skelett.add_child(koerper)
	koerper.skeleton = NodePath("..")
	modell.scale = Vector3.ONE * float(e["figur_skala"])
	modell.set_meta("natur_hoehe", e["natur_hoehe"])
	return modell
