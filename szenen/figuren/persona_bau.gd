class_name PersonaBau
## Figurenbaukasten im Spiel (Engine-Modul PERSONA, Klasse PersonaKoerper; docs/technik-weg.md): baut aus Reglern
## einen Menschen mit Skelett, das die vorhandenen Animationen versteht (Armature/Skeleton3D, Knochen wie die
## Quaternius-Figuren). Daten: modelle/figuren/persona (werkzeuge/persona_daten.py, MakeHuman CC0).
##   var modell := PersonaBau.baue({"geschlecht": 1.0, "alter": 40, "gewicht": 0.6}, {"nose/nose-scale-horiz-incr": 0.4})
## Regler für den Charaktereditor: PersonaBau.regler() (Name, Gruppe, Ziele, zweiseitig) und PersonaBau.makro().

const DATEN := "res://modelle/figuren/persona/"

static var _koerper: RefCounted = null
static var _regler_daten: Dictionary = {}
static var _anhang_info: Dictionary = {}
static var _haeute: Dictionary = {}
static var _materialien: Dictionary = {}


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
	var ad := FileAccess.get_file_as_bytes(DATEN + "anhaenge.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
	if not ad.is_empty() and not k.lade_anhaenge(ad):
		push_error("PERSONA: " + String(k.fehler()))
	_koerper = k
	var r: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN + "regler.json"))
	_regler_daten = r if r is Dictionary else {}
	var a: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN + "anhaenge.json"))
	_anhang_info = a if a is Dictionary else {}
	var h: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN + "haeute.json"))
	_haeute = h if h is Dictionary else {}
	return true


## Namen der Anhänge ("haare/short02", "brauen/eyebrow001", "wimpern/eyelashes01", "augen/augen" …)
static func anhaenge(art := "") -> Array:
	if not bereit():
		return []
	var aus := []
	for n: String in _anhang_info:
		if n == "augenfarben":
			continue
		if art == "" or String(_anhang_info[n]["art"]) == art:
			aus.append(n)
	aus.sort()
	return aus


## Haut, die zu Alter, Geschlecht und Herkunft passt (MakeHuman-Häute: young/middleage/old, Herkunft, Geschlecht)
static func haut_fuer(makro_: Dictionary) -> String:
	var alter := float(makro_.get("alter", 25.0))
	var stufe := "young" if alter < 35.0 else ("middleage" if alter < 58.0 else "old")
	var g := "male" if float(makro_.get("geschlecht", 0.5)) >= 0.5 else "female"
	var herkunft := {"african": float(makro_.get("afrikanisch", 0.0)), "asian": float(makro_.get("asiatisch", 0.0)),
		"caucasian": float(makro_.get("europaeisch", 1.0))}
	var beste := "caucasian"
	for hk: String in herkunft:
		if herkunft[hk] > herkunft[beste]:
			beste = hk
	var name_ := "%s_%s_%s" % [stufe, beste, g]
	if not _haeute.has(name_):
		name_ = "young_%s_%s" % [beste, g]
	return name_ if _haeute.has(name_) else ("young_caucasian_male" if _haeute.has("young_caucasian_male") else "")


static func haut_material(name_: String) -> Material:
	var schl := "haut:" + name_
	if not _materialien.has(schl):
		var m := StandardMaterial3D.new()
		m.resource_name = "Haut"
		if _haeute.has(name_):
			m.albedo_texture = load(DATEN + String(_haeute[name_]))
		m.roughness = 0.65
		m.subsurf_scatter_enabled = true
		m.subsurf_scatter_skin_mode = true
		m.subsurf_scatter_strength = 0.35
		_materialien[schl] = m
	return _materialien[schl]


## Augenfarben (Namen aus MakeHuman: brown, brownlight, blue, bluegreen, green, grey …)
static func augenfarben() -> Array:
	return (_anhang_info.get("augenfarben", {}) as Dictionary).keys() if bereit() else []


static func anhang_material(name_: String, augenfarbe := "") -> Material:
	var schl := "anhang:" + name_ + ":" + augenfarbe
	if not _materialien.has(schl):
		var info: Dictionary = _anhang_info.get(name_, {})
		var m := StandardMaterial3D.new()
		m.resource_name = String(info.get("art", "Anhang")).capitalize()
		if info.has("farbe"):
			m.albedo_texture = load(DATEN + String(info["farbe"]))
		var farben_a: Dictionary = _anhang_info.get("augenfarben", {})
		if String(info.get("art", "")) == "augen" and farben_a.has(augenfarbe):
			m.albedo_texture = load(DATEN + String(farben_a[augenfarbe]))
		if info.has("normal"):
			m.normal_enabled = true
			m.normal_texture = load(DATEN + String(info["normal"]))
		m.roughness = float(info.get("rauheit", 0.8))
		if bool(info.get("alpha", false)):
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			m.alpha_scissor_threshold = 0.3
			m.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE_AND_TO_ONE
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		_materialien[schl] = m
	return _materialien[schl]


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
## Größe skaliert. ziele: Zielname → Gewicht (oder ziele_aus_reglern); haut: eigenes Material (sonst die passende Haut);
## anhaenge_: Namen der Anhänge (Augen, Brauen, Wimpern, Frisur), sie folgen der Form des Körpers; augenfarbe: aus
## augenfarben().
static func baue(makro_: Dictionary, ziele: Dictionary = {}, haut: Material = null, anhaenge_: Array = [],
		augenfarbe := "brownlight") -> Node3D:
	if not bereit():
		return null
	var e: Dictionary = _koerper.baue(makro_, ziele, PackedStringArray(anhaenge_))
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
	koerper.material_override = haut if haut != null else haut_material(haut_fuer(makro_))
	skelett.add_child(koerper)
	koerper.skeleton = NodePath("..")
	var anh: Dictionary = e.get("anhaenge", {})
	for n: String in anh:
		var mi := MeshInstance3D.new()
		mi.name = n.replace("/", "_")
		mi.mesh = anh[n]
		mi.skin = skin
		mi.material_override = anhang_material(n, augenfarbe)
		skelett.add_child(mi)
		mi.skeleton = NodePath("..")
	modell.scale = Vector3.ONE * float(e["figur_skala"])
	modell.set_meta("natur_hoehe", e["natur_hoehe"])
	return modell
