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
static var _kleidung: Dictionary = {}
static var _haar: Dictionary = {}
const HAAR_SHADER := preload("res://szenen/figuren/haar_karten.gdshader")
const HAAR_SAUM_SHADER := preload("res://szenen/figuren/haar_karten_saum.gdshader")
const UNTERLAGE_SHADER := preload("res://szenen/figuren/haar_unterlage.gdshader")
const BRAUEN_SHADER := preload("res://szenen/figuren/haar_brauen.gdshader")
const BARTSCHATTEN_SHADER := preload("res://szenen/figuren/haar_bartschatten.gdshader")
const HAUT_GROOM_SHADER := preload("res://szenen/figuren/haut_groom.gdshader")
const KLEIDUNG_SHADER := preload("res://szenen/figuren/kleidung.gdshader")
const KLEIDUNG_BEIDSEITIG_SHADER := preload("res://szenen/figuren/kleidung_beidseitig.gdshader")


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
	var kl := FileAccess.get_file_as_bytes(DATEN + "kleidung.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
	if not kl.is_empty() and not k.lade_anhaenge(kl):
		push_error("PERSONA: " + String(k.fehler()))
	var hd := FileAccess.get_file_as_bytes(DATEN + "haar.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
	if not hd.is_empty() and not k.lade_anhaenge(hd):
		push_error("PERSONA: " + String(k.fehler()))
	var hj: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN + "haar.json"))
	_haar = hj if hj is Dictionary else {}
	# Groom-Frisuren (werkzeuge/groom/frisur_bauen.py, docs/persona-groom.md): eigene Karten, Atlas und Kopfhaut im
	# Hautmaterial, neben den alten Frisuren
	if FileAccess.file_exists(DATEN + "groom.bin.gz"):
		var gd := FileAccess.get_file_as_bytes(DATEN + "groom.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
		if not gd.is_empty() and not k.lade_anhaenge(gd):
			push_error("PERSONA: " + String(k.fehler()))
		var gj: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN + "groom.json"))
		if gj is Dictionary:
			_haar.merge(gj)
	# Genitalien (Menschenmodell M4, werkzeuge/persona_genitalien.py): Anhang "genital/mann" in der Haut der Figur
	if FileAccess.file_exists(DATEN + "genital.bin.gz"):
		var ge := FileAccess.get_file_as_bytes(DATEN + "genital.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
		if not ge.is_empty() and not k.lade_anhaenge(ge):
			push_error("PERSONA: " + String(k.fehler()))
	var kj: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN + "kleidung.json"))
	_kleidung = kj if kj is Dictionary else {}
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


## Anhänge für eine unbekleidete Figur (Menschenmodell M4): beim erwachsenen Mann das Netz "genital/mann"; Frauen
## tragen die Vulva als Textur in der Haut, Kinder bekommen nichts. Bekleidete Leute im Spiel brauchen das nicht.
static func genitalien(makro_: Dictionary) -> Array:
	if float(makro_.get("geschlecht", 0.5)) >= 0.5 and float(makro_.get("alter", 25.0)) >= 12.0 \
			and not _genital_info("genital/mann").is_empty():
		return ["genital/mann"]
	return []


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


## Haut mit Wetter, Alter und Arbeit (Musterecke Menschen) und mit Kopfhaut und Bart aus dem Groom (K5, B2): eigener
## Hautshader (haut_groom.gdshader), der das Hautmaterial nachbildet, die Zonen der Haut (haut_zonen.png,
## werkzeuge/persona_haut.py) nach den Werten der Figur färbt und zwei Masken im UV der Haut einmischt: die Kopfhaut
## der Groom-Frisur in der Haarfarbe (× kopfhaut_ton: Wurzeln dunkler als das Haar) und Stoppeln oder Kurzbart in der
## Haarfarbe (× bart_ton). frisur: "haarkarten/kurz_natur" oder ""; bart: "groombart/bart_stoppeln" oder "".
## wetter: {"braeune", "roete", "schmutz", "falten"} je 0–1 (falten bis 2); fehlende Werte aus dem Alter. Die Werte
## werden auf Zehntel gerundet, damit sich Figuren mit ähnlichen Werten ein Material teilen.
static func haut_mit_groom(basis: Material, frisur: String, bart: String, haarfarbe: Color, wetter: Dictionary = {},
		makro_: Dictionary = {}) -> Material:
	var g: Dictionary = _haar.get("haarkarten/" + frisur.get_file(), {}) if frisur != "" else {}
	var b: Dictionary = _haar.get(bart, {}) if bart != "" else {}
	if not (basis is StandardMaterial3D):
		return basis
	var w := {}
	for k: String in ["braeune", "roete", "schmutz", "falten"]:
		w[k] = snappedf(clampf(float(wetter.get(k, 0.5 if k == "falten" else 0.0)), 0.0, 2.0), 0.1)
	var mr := muskelrelief(makro_)
	var kh := koerperhaar(makro_)
	# Vulva (M4) als Relief und Tönung in der Haut erwachsener Frauen; unter Kleidung unsichtbar
	var vulva := not makro_.is_empty() and float(makro_.get("geschlecht", 0.5)) < 0.5 \
		and float(makro_.get("alter", 25.0)) >= 12.0
	var schl := "groomhaut:%d:%s:%s:%s:%s:%s:%s:%s" % [basis.get_instance_id(), frisur.get_file(), bart.get_file(),
		haarfarbe.to_html(false), str(w.values()), str(mr), str(kh), str(vulva)]
	if not _materialien.has(schl):
		var sm := basis as StandardMaterial3D
		var m := ShaderMaterial.new()
		m.resource_name = "Haut"
		m.shader = HAUT_GROOM_SHADER
		m.set_shader_parameter("albedo_tex", sm.albedo_texture)
		m.set_shader_parameter("rauheit", sm.roughness)
		m.set_shader_parameter("sss_staerke", sm.subsurf_scatter_strength)
		if ResourceLoader.exists(DATEN + "haut_zonen.png"):
			m.set_shader_parameter("zonen_tex", load(DATEN + "haut_zonen.png"))
		for k: String in w:
			m.set_shader_parameter(k, w[k])
		if ResourceLoader.exists(DATEN + "haut_muskeln.png"):
			m.set_shader_parameter("muskel_tex", load(DATEN + "haut_muskeln.png"))
			m.set_shader_parameter("muskel_mann", mr.x)
			m.set_shader_parameter("muskel_frau", mr.y)
		if kh.x > 0.0 and ResourceLoader.exists(DATEN + "haut_koerperhaar.png"):
			# Körperhaar etwas dunkler als das Kopfhaar
			var ton := haarfarbe * 0.85
			m.set_shader_parameter("koerperhaar_maske", load(DATEN + "haut_koerperhaar.png"))
			m.set_shader_parameter("koerperhaar", kh.x)
			m.set_shader_parameter("koerperhaar_geschlecht", kh.y)
			m.set_shader_parameter("koerperhaar_farbe", Color(ton.r, ton.g, ton.b))
		if vulva:
			_genital_setzen(m, "genital/frau")
		if g.has("kopfhaut_maske"):
			var ton := haarfarbe * float((g.get("darstellung", {}) as Dictionary).get("kopfhaut_ton", 0.6))
			m.set_shader_parameter("kopfhaut_maske", load(DATEN + String(g["kopfhaut_maske"])))
			m.set_shader_parameter("kopfhaut_farbe", Color(ton.r, ton.g, ton.b))
		if b.has("bart_maske"):
			var ton := haarfarbe * float((b.get("darstellung", {}) as Dictionary).get("bart_ton", 0.8))
			m.set_shader_parameter("bart_maske", load(DATEN + String(b["bart_maske"])))
			m.set_shader_parameter("bart_farbe", Color(ton.r, ton.g, ton.b))
		_materialien[schl] = m
	return _materialien[schl]


## Haut der Genitalien (Menschenmodell M4): das Hautmaterial der Figur mit der Detailtextur über ihrem Feld im UV
## (werkzeuge/persona_genitalien.py, genital.json); geteilt je Hautmaterial
static var _genital := {}
static func genital_material(haut: Material, name_: String) -> Material:
	if not (haut is ShaderMaterial):
		return haut
	if _genital_info(name_).is_empty():
		return haut
	var schl := "genital:%d:%s" % [haut.get_instance_id(), name_]
	if not _materialien.has(schl):
		var m := (haut as ShaderMaterial).duplicate() as ShaderMaterial
		_genital_setzen(m, name_)
		_materialien[schl] = m
	return _materialien[schl]


static func _genital_info(name_: String) -> Dictionary:
	if _genital.is_empty():
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN + "genital.json")) \
			if FileAccess.file_exists(DATEN + "genital.json") else null
		_genital = j if j is Dictionary else {"_": {}}
	return _genital.get(name_, {})


## Detailtextur der Genitalien ins Material: beim Mann im Material des Anhangs, bei der Frau (Vulva, kein eigenes
## Netz) gleich in der Haut des Körpers
static func _genital_setzen(m: ShaderMaterial, name_: String) -> void:
	var info := _genital_info(name_)
	if info.is_empty():
		return
	var f: Array = info["feld"]
	m.set_shader_parameter("genital_tex", load(DATEN + String(info["textur"])))
	m.set_shader_parameter("genital_feld", Vector4(f[0], f[1], f[2], f[3]))
	m.set_shader_parameter("genital_hoehe", float(info.get("hoehe", 0.0012)))


## Muskelrelief der Haut (Menschenmodell M2, werkzeuge/persona_muskeln.py) aus den Makro-Reglern: x Mann, y Frau
## (nach dem Geschlecht gemischt). Sichtbar wird es mit Muskeln und verschwindet unter Fett; Kinder und Alte
## weniger. Auf Zehntel gerundet (Materialien werden geteilt).
static func muskelrelief(makro_: Dictionary) -> Vector2:
	if makro_.is_empty():
		return Vector2.ZERO
	var mu := float(makro_.get("muskeln", 0.5))
	var fe := float(makro_.get("gewicht", 0.5))
	var al := float(makro_.get("alter", 25.0))
	var st := clampf(0.45 + 1.3 * (mu - 0.5) - 1.5 * (fe - 0.5), 0.0, 1.2)
	st *= clampf((al - 10.0) / 8.0, 0.0, 1.0) * (1.0 - 0.4 * clampf((al - 50.0) / 30.0, 0.0, 1.0))
	var g := clampf(float(makro_.get("geschlecht", 0.5)), 0.0, 1.0)
	return Vector2(snappedf(st * g, 0.1), snappedf(st * (1.0 - g), 0.1))


## Körperbehaarung der Haut (Menschenmodell M3, werkzeuge/persona_koerperhaar.py) aus den Makro-Reglern: x Behaarung
## (0 … 1, Rang der sichtbaren Haare), y Geschlecht (1 Mann). Erwachsene Männer 0,35 … 0,95 je Person (fest aus
## "behaarung" in makro_, sonst aus Alter und Muskeln), Frauen weniger; Kinder keine, in der Pubertät wachsend, im
## Alter etwas dichter an Brust und Rücken. Auf Zehntel gerundet (Materialien werden geteilt).
static func koerperhaar(makro_: Dictionary) -> Vector2:
	if makro_.is_empty():
		return Vector2.ZERO
	var al := float(makro_.get("alter", 25.0))
	var g := clampf(float(makro_.get("geschlecht", 0.5)), 0.0, 1.0)
	var anlage := float(makro_.get("behaarung", 0.45 + 0.3 * (float(makro_.get("muskeln", 0.5)) - 0.5)))
	var reife := clampf((al - 11.0) / 9.0, 0.0, 1.0)
	var st := anlage * reife * (1.0 + 0.15 * clampf((al - 30.0) / 30.0, 0.0, 1.0))
	if g < 0.5:
		st = minf(st, 0.6)
	return Vector2(snappedf(clampf(st, 0.0, 1.0), 0.1), 1.0 if g >= 0.5 else 0.0)


## Wetter, Alter und Arbeit in der Haut aus Alter und Beruf (Werte für haut_mit_groom); fest je Name (z).
## Draußen Arbeitende sind braun und rot im Gesicht, Schmied und Koch rot vom Feuer, Hände schmutzig nach Arbeit.
const DRAUSSEN := ["", "bauer", "knecht", "wache", "pferdeknecht", "stallknecht", "fuhrmann", "zimmermann",
	"steinmetz", "gaertner", "fischer", "jaeger", "holzfaeller", "hirte", "soldat", "ritter", "knappe"]
static func wetter_fuer(alter: float, beruf: String, z: RandomNumberGenerator) -> Dictionary:
	var draussen := beruf in DRAUSSEN
	var feuer := beruf in ["schmied", "koch", "baecker"]
	var w := {
		"braeune": z.randf_range(0.45, 0.85) if draussen else z.randf_range(0.1, 0.4),
		"roete": z.randf_range(0.3, 0.7) if (draussen or feuer) else z.randf_range(0.1, 0.4),
		"schmutz": z.randf_range(0.4, 0.8) if beruf in ["schmied", "bauer", "knecht", "stallknecht", "pferdeknecht",
			"zimmermann", "steinmetz", "gaertner", "holzfaeller"] else z.randf_range(0.0, 0.3),
		# Falten: jung kaum, ab 40 deutlich, Alte stark; Wetter macht die Haut älter
		"falten": clampf(0.35 + (alter - 25.0) / 30.0 + (0.2 if draussen else 0.0), 0.3, 1.8),
	}
	if feuer:
		w["roete"] = maxf(float(w["roete"]), 0.55)
	if beruf == "kind":
		w["falten"] = 0.2
		w["schmutz"] = z.randf_range(0.2, 0.6)
	return w


## Groom-Bärte: "groombart/bart_stoppeln" … (Stoppeln und Kurzbart nur als Maske im Hautmaterial, B2) und
## "bartkarten/bart_voll" (Vollbart aus Karten mit Wurzeln im Hautmaterial, B3)
static func groom_baerte() -> Array:
	var aus := []
	if bereit():
		for n: String in _haar:
			if n.begins_with("groombart/") or ist_groom_bart(n):
				aus.append(n)
	aus.sort()
	return aus


## Groom-Bart mit Karten ("bartkarten/bart_voll"; die alten "bartkarten/voll" sind es nicht)
static func ist_groom_bart(anhang: String) -> bool:
	return anhang.begins_with("bartkarten/") and bereit() and bool((_haar.get(anhang, {}) as Dictionary).get("groom", false))


## Kleidungssätze (werkzeuge/persona_kleidung.py): kittel, kittel_pullover, fischer, amtsrock, amtsrock_braun, komtur, kleid, kleid_blau, kleid_rot, schmied,
## koch, magd, wache, wache_frau, moench
static func kleidungs_saetze() -> Array:
	var saetze := {}
	for n: String in _kleidung:
		saetze[_kleidung[n]["satz"]] = true
	return saetze.keys()


## Stücke eines Satzes (Namen für baue(…, anhaenge_)), samt ferner Fassungen (<Teil>_fern)
static func kleidung(satz: String) -> Array:
	var aus := []
	if bereit():
		for n: String in _kleidung:
			if String(_kleidung[n]["satz"]) == satz:
				aus.append(n)
	return aus


## Stücke, die figur.gd als Stoff rechnet (Figur.STOFF_TEILE); ihre Daten gibt der Baukasten dem Stoff vor
const STOFF_STUECKE := {"Kittelrock": true, "Kettenhemd_rock": true, "Schuerze": true, "Lederschuerze": true,
	"Wappenrock": true, "Wappenrock_hinten": true, "Umhang": true}
static var _stoff_helfer: Object = null
static func _stoff_quelle(mesh: Mesh, felder: Array) -> void:
	if _stoff_helfer == null:
		_stoff_helfer = ClassDB.instantiate("Stoff")
	_stoff_helfer.call("quelle_vorgeben", mesh, felder)


## Gewebte Stoffe (Materialname → Stärke des Faserglanzes am Umriss)
const GEWEBE := {"Kittel": 0.3, "Schuerze": 0.3, "Wappen": 0.3, "Beinlinge": 0.35, "Struempfe": 0.35, "Umhang": 0.4, "Flicken": 0.3,
	"Hemd": 0.3, "Haube": 0.3, "Kutte": 0.35}


static func kleidungs_material(name_: String) -> Material:
	var schl := "kleidung:" + name_
	if not _materialien.has(schl):
		var info: Dictionary = _kleidung.get(name_, {})
		var m := StandardMaterial3D.new()
		m.resource_name = String(info.get("material", "Kleidung"))
		var f: Array = info.get("farbe", [1, 1, 1, 1])
		m.albedo_color = Color(f[0], f[1], f[2], f[3]).linear_to_srgb()   # glTF-Farbfaktoren sind linear
		if String(info.get("textur", "")) != "":
			m.albedo_texture = load(info["textur"])
		if String(info.get("normal", "")) != "":
			m.normal_enabled = true
			m.normal_texture = load(info["normal"])
		if String(info.get("rau_textur", "")) != "":
			m.roughness_texture = load(info["rau_textur"])
			m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		m.roughness = float(info.get("rauheit", 0.9))
		m.metallic = float(info.get("metall", 0.0))
		if String(info.get("alpha", "OPAQUE")) == "MASK":
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			m.alpha_scissor_threshold = 0.4
		if bool(info.get("beidseitig", false)):
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		if bool(info.get("verschleiss", false)):
			m.vertex_color_use_as_albedo = true      # Abnutzung und Schmutz (werkzeuge/mensch_bauen.py, verschleiss)
		m.set_meta("persona_kleidung", true)
		if GEWEBE.has(m.resource_name):
			# Gewebe: Fasern streuen Licht an flachen Winkeln (heller Saum an den Umrissen statt Kunststoffglanz), das
			# Gewebe ist nah als Relief zu sehen; die Texturen (Poly Haven, je etwa 27 cm) auf ihre wahre Größe
			m.rim_enabled = true
			m.rim = GEWEBE[m.resource_name]
			m.rim_tint = 0.7
			m.normal_scale = 1.2
			# Kastenprojektion des Bauskripts: 3 Wiederholungen je Meter; Stücke aus dem MakeHuman-Bestand tragen den
			# Stoff schon in wahrer Größe in ihrer Textur (gebacken, werkzeuge/mensch_bauen.py backe_stoff)
			if not bool(info.get("gebacken", false)):
				m.uv1_scale = Vector3.ONE * (3.7 / 3.0)
		_materialien[schl] = m
	return _materialien[schl]


## Kleidung mit Gebrauchsspuren (Musterecke Menschen): aus dem Kleidungsmaterial (kleidungs_material) und dem Ton der
## Figur ein Material mit kleidung.gdshader (Saumdreck, Flecken, ungleich gefärbt, ausgeblichen, Leder abgescheuert).
## gebrauch: {"dreck", "flecken", "verblichen", "saat"} (gebrauch_fuer); Werte auf Zehntel gerundet, damit Figuren
## mit ähnlichen Werten ein Material teilen. Kettengeflecht (Durchsicht) bleibt, wie es ist.
const LEDER := ["Leder", "Schuhleder", "Lederbahn"]
static func kleidung_gebraucht(basis: StandardMaterial3D, ton: Color, gebrauch: Dictionary) -> Material:
	if basis.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or basis.metallic > 0.5:
		return basis
	var w := {}
	for k: String in ["dreck", "flecken", "verblichen", "saat"]:
		w[k] = snappedf(clampf(float(gebrauch.get(k, 0.3)), 0.0, 1.0), 0.1)
	var schl := "gebraucht:%d:%s:%s" % [basis.get_instance_id(), ton.to_html(), str(w.values())]
	if not _materialien.has(schl):
		var m := ShaderMaterial.new()
		m.resource_name = basis.resource_name
		m.shader = KLEIDUNG_BEIDSEITIG_SHADER if basis.cull_mode == BaseMaterial3D.CULL_DISABLED else KLEIDUNG_SHADER
		m.set_shader_parameter("albedo_tex", basis.albedo_texture)
		m.set_shader_parameter("farbe", ton)
		m.set_shader_parameter("eckfarbe", basis.vertex_color_use_as_albedo)
		if basis.normal_enabled and basis.normal_texture != null:
			m.set_shader_parameter("mit_normal", true)
			m.set_shader_parameter("normal_tex", basis.normal_texture)
			m.set_shader_parameter("normal_staerke", basis.normal_scale)
		if basis.roughness_texture != null:
			m.set_shader_parameter("mit_rau", true)
			m.set_shader_parameter("rau_tex", basis.roughness_texture)
		m.set_shader_parameter("rauheit", basis.roughness)
		m.set_shader_parameter("metall", basis.metallic)
		m.set_shader_parameter("uv_skala", Vector2(basis.uv1_scale.x, basis.uv1_scale.y))
		if basis.rim_enabled:
			m.set_shader_parameter("faserglanz", basis.rim)
			m.set_shader_parameter("faserglanz_ton", basis.rim_tint)
		m.set_shader_parameter("leder", 1.0 if basis.resource_name in LEDER else 0.0)
		for k: String in w:
			m.set_shader_parameter(k, w[k])
		_materialien[schl] = m
	return _materialien[schl]


## Gebrauch der Kleidung aus dem Beruf; fest je Name (z). Wer auf Hof und Feld arbeitet, hat Dreck am Saum und
## ausgeblichene Schultern; Koch und Schmied Flecken; Wachen und Geistliche halten ihre Kleidung sauberer.
static func gebrauch_fuer(beruf: String, z: RandomNumberGenerator) -> Dictionary:
	var draussen := beruf in DRAUSSEN
	var g := {"dreck": z.randf_range(0.6, 1.0) if draussen else z.randf_range(0.35, 0.7),
		"flecken": z.randf_range(0.15, 0.5), "verblichen": z.randf_range(0.45, 0.85) if draussen else z.randf_range(0.15, 0.4),
		"saat": z.randf()}
	match beruf:
		"koch", "schmied", "magd":
			g["flecken"] = z.randf_range(0.5, 0.9)
		"wache", "ritter", "geistlich":
			g["dreck"] = z.randf_range(0.25, 0.5)
			g["flecken"] = z.randf_range(0.05, 0.25)
	return g


## Bartschatten: dunkle, durchsichtige Schicht über der Haut der Bartfläche (Deckung aus der Bartmaske, Ton aus
## der Haarfarbe: die Haut unter dem Bart ist von den Haarstoppeln getönt)
static func bartschatten_material(staerke: float, haarfarbe: Color, dunkel := 0.6) -> Material:
	var schl := "bartschatten:%.2f:%.2f:%s" % [staerke, dunkel, haarfarbe.to_html(false)]
	if not _materialien.has(schl):
		var m := ShaderMaterial.new()
		m.shader = BARTSCHATTEN_SHADER
		m.resource_name = "Bartschatten"
		var ton := haarfarbe * dunkel
		m.set_shader_parameter("ton", Color(ton.r, ton.g, ton.b))
		m.set_shader_parameter("staerke", staerke)
		_materialien[schl] = m
	return _materialien[schl]


## Bartkarten ("voll", "kurz") als Anhang-Name, oder "" wenn es keine gibt
static func bartkarten(art: String) -> String:
	var n := "bartkarten/" + art
	return n if bereit() and _haar.has(n) else ""


## Haarform unter den Haarkarten, die sich mit ihnen bewegt ("haare/short02" → "haarform/short02"), oder ""
static func haarform(frisur: String) -> String:
	var n := "haarform/" + frisur.get_file()
	return n if bereit() and _haar.has(n) else ""


## Kopfhaut unter einer Frisur ("haare/short02" → "kopfhaut/short02"; in der Haarfarbe getönt, zur Haargrenze
## auslaufend), oder "" wenn es keine gibt
static func kopfhaut(frisur: String) -> String:
	var n := "kopfhaut/" + frisur.get_file()
	return n if bereit() and _haar.has(n) else ""


## Groom-Frisur ("haare/kurz_natur"): Karten aus dem Groom mit eigenem Atlas, Kopfhaut im Hautmaterial
static func ist_groom(frisur: String) -> bool:
	return bereit() and bool((_haar.get("haarkarten/" + frisur.get_file(), {}) as Dictionary).get("groom", false))


## Anhänge, aus denen eine Frisur besteht: Groom-Frisur nur die Karten (die Kopfhaut kommt ins Hautmaterial);
## alte Frisur Haarform, Karten und getönte Kopfhaut; ohne Karten die Haare von MakeHuman selbst
static func frisur_teile(frisur: String) -> Array:
	if ist_groom(frisur):
		return [haarkarten(frisur)]
	if haarkarten(frisur) != "" and haarform(frisur) != "":
		var teile := [haarform(frisur), haarkarten(frisur)]
		if kopfhaut(frisur) != "":
			teile.append(kopfhaut(frisur))
		return teile
	return [frisur]


## Namen der Groom-Frisuren ("haare/kurz_natur" …); geschlecht "m" oder "w" wählt nach der Beschreibung aus
static func groom_frisuren(geschlecht := "") -> Array:
	var aus := []
	if not bereit():
		return aus
	for n: String in _haar:
		var g: Dictionary = _haar[n]
		if n.begins_with("haarkarten/") and bool(g.get("groom", false)) and (geschlecht == "" or String(g.get("geschlecht", "")) in ["", geschlecht]):
			aus.append("haare/" + n.get_file())
	aus.sort()
	return aus


## Haarkarten zu einer Frisur ("haare/short02" → "haarkarten/short02"), oder "" wenn es keine gibt
static func haarkarten(frisur: String) -> String:
	var n := "haarkarten/" + frisur.get_file()
	return n if bereit() and _haar.has(n) else ""


## Material der Haar- und Bartkarten; frisur: Groom-Frisur ("kurz_natur") mit eigenem Atlas und den Werten aus ihrer
## Beschreibung (K6: Deckung in den Mipmaps, Schwelle, feste Normale, Glanz), sonst der gemeinsame Atlas
static func haar_material(farbe: Color, frisur := "") -> Material:
	var schl := "haarkarten:" + farbe.to_html() + ":" + frisur
	if not _materialien.has(schl):
		var m := ShaderMaterial.new()
		m.resource_name = "Haarkarten"
		m.shader = HAAR_SHADER
		# frisur: Name der Groom-Frisur ("kurz_natur") oder voller Anhang ("bartkarten/bart_voll", B3)
		var schluessel := frisur if "/" in frisur else "haarkarten/" + frisur
		var g: Dictionary = _haar.get(schluessel, {}) if frisur != "" else {}
		if bool(g.get("groom", false)):
			m.set_shader_parameter("farbe_tex", load(DATEN + String(g["farbe"])))
			m.set_shader_parameter("daten_tex", load(DATEN + String(g["daten"])))
			var d: Dictionary = g.get("darstellung", {})
			for par: String in ["mip_ausgleich", "schwelle", "normale_fest", "glanz_r", "haar_rauheit"]:
				if d.has(par):
					m.set_shader_parameter(par, d[par])
		else:
			m.set_shader_parameter("farbe_tex", load(DATEN + "haar/haar_farbe.png"))
			m.set_shader_parameter("daten_tex", load(DATEN + "haar/haar_daten.png"))
		m.set_shader_parameter("haarfarbe", farbe)
		# weicher Saum (Phase 2.2, Vergleich in docs/persona-haar.md): die dünnen Haare, die der Kern bei der Schwelle
		# abschneidet, halbdurchsichtig darüber
		var saum := m.duplicate() as ShaderMaterial
		saum.shader = HAAR_SAUM_SHADER
		m.next_pass = saum
		_materialien[schl] = m
	return _materialien[schl]


## Haarform von MakeHuman unter den Karten: matt, dunkel, in der Haarfarbe (sie deckt nur die Kopfhaut)
static func haar_unterlage(frisur: String, farbe: Color) -> Material:
	var schl := "unterlage:" + frisur + ":" + farbe.to_html()
	if not _materialien.has(schl):
		var basis := anhang_material(frisur) as StandardMaterial3D
		var m := ShaderMaterial.new()
		m.resource_name = "Haarunterlage"
		m.shader = UNTERLAGE_SHADER
		# die Haartextur der Haarform bleibt (Strähnen, weicher Rand), in der Haarfarbe getönt und dunkler (sie liegt
		# unter den Karten im Schatten); deckend bis weit in den weichen Rand (Schwelle 0,06: die Textur ist an der
		# Naht der beiden Kopfhälften halb durchsichtig)
		m.set_shader_parameter("textur", basis.albedo_texture)
		m.set_shader_parameter("haarfarbe", farbe)
		# weicher Saum (Phase 2.2, Vergleich in docs/persona-haar.md): die dünnen Haare, die der Kern bei der Schwelle
		# abschneidet, halbdurchsichtig darüber
		var saum := m.duplicate() as ShaderMaterial
		saum.shader = HAAR_SAUM_SHADER
		m.next_pass = saum
		_materialien[schl] = m
	return _materialien[schl]


## Brauen in der Haarfarbe, etwas dunkler als das Kopfhaar (die Texturen von MakeHuman sind fast schwarz, im Mittel
## etwa 0,045: die Farbe hebt sie auf den Ton des Haars)
static func brauen_material(name_: String, haarfarbe: Color) -> Material:
	var schl := "brauen:" + name_ + ":" + haarfarbe.to_html(false)
	if not _materialien.has(schl):
		var m := ShaderMaterial.new()
		m.resource_name = "Brauen"
		m.shader = BRAUEN_SHADER
		m.set_shader_parameter("textur", (anhang_material(name_) as StandardMaterial3D).albedo_texture)
		m.set_shader_parameter("haarfarbe", haarfarbe)
		m.set_shader_parameter("mittel", 0.045)
		m.set_shader_parameter("ton", 0.7)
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
		if String(info.get("art", "")) == "wimpern":
			# Wimpern: weich überblendet (mit harter Alpha-Kante zerfallen die feinen Haare in Pünktchen)
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		elif bool(info.get("alpha", false)):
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
		augenfarbe := "brownlight", haarfarbe := Color(0.24, 0.16, 0.1), wetter: Dictionary = {}) -> Node3D:
	if not bereit():
		return null
	# Groom-Bärte sind keine Flächen, sondern Masken im Hautmaterial (B2)
	var flaechen := PackedStringArray()
	var groombart := ""
	for n: String in anhaenge_:
		if n.begins_with("genital/") and not genitalien(makro_).has(n):
			continue               # nie bei Frauen oder Kindern
		if n.begins_with("groombart/"):
			groombart = n
		else:
			flaechen.append(n)
			if ist_groom_bart(n):
				groombart = n          # Wurzeln des Vollbarts im Hautmaterial, die Karten als Fläche (B3)
	var e: Dictionary = _koerper.baue(makro_, ziele, flaechen)
	var modell := Node3D.new()
	modell.name = "Modell"
	var armatur := Node3D.new()
	armatur.name = "Armature"
	modell.add_child(armatur)
	var skelett := Skeleton3D.new()
	skelett.name = "Skeleton3D"
	armatur.add_child(skelett)
	var knochen: Array = e["knochen"]
	var ruhe_welt := {}
	var bind_welt := {}
	for i in knochen.size():
		var k: Dictionary = knochen[i]
		skelett.add_bone(k["name"])
		ruhe_welt[k["name"]] = k["ruhe"]
		bind_welt[k["name"]] = k["bind"]
	for i in knochen.size():
		var k: Dictionary = knochen[i]
		var eltern: int = k["eltern"]
		var ruhe: Transform3D = k["ruhe"]
		if eltern >= 0:
			skelett.set_bone_parent(i, eltern)
			ruhe = (knochen[eltern]["ruhe"] as Transform3D).affine_inverse() * ruhe
		skelett.set_bone_rest(i, ruhe)
	# Kettenknochen (Rock, Schürzen, Umhang) ins Skelett: erst alle anlegen, dann die Eltern setzen, Eltern vor Kind.
	# Die Liste kommt je Kleidungsstück und ist nicht immer nach Eltern geordnet (ein Glied kann vor seinem Elternglied
	# aus einem anderen Stück kommen); in einem Durchgang blieben Glieder ohne Eltern (Federketten mit Fehler „End bone
	# must be … a child of the root bone“) und der Kern setzte ihre Ruhelage gleich der Bindung. Deshalb hier die
	# Ruhelage wie im Kern aus dem Elternknochen: ruhe = ruhe_eltern · bind_eltern⁻¹ · bind.
	var zusatz: Array = e.get("zusatz", [])
	for z: Dictionary in zusatz:
		skelett.add_bone(z["name"])
		bind_welt[z["name"]] = z["bind"]
	var offen := zusatz.duplicate()
	while not offen.is_empty():
		var rest: Array = []
		for z: Dictionary in offen:
			var eltern: String = z["eltern"]
			if skelett.find_bone(eltern) >= 0 and not ruhe_welt.has(eltern):
				rest.append(z)          # Elternglied noch nicht gesetzt
				continue
			var i := skelett.find_bone(z["name"])
			var bind: Transform3D = z["bind"]
			var ruhe: Transform3D = z["ruhe"]
			if ruhe_welt.has(eltern):
				skelett.set_bone_parent(i, skelett.find_bone(eltern))
				ruhe = (ruhe_welt[eltern] as Transform3D) * (bind_welt[eltern] as Transform3D).affine_inverse() * bind
				skelett.set_bone_rest(i, (ruhe_welt[eltern] as Transform3D).affine_inverse() * ruhe)
			else:
				skelett.set_bone_rest(i, ruhe)
			ruhe_welt[z["name"]] = ruhe
		if rest.size() == offen.size():     # Zyklus (kommt nicht vor): ohne Eltern lassen
			for z: Dictionary in rest:
				skelett.set_bone_rest(skelett.find_bone(z["name"]), z["ruhe"])
				ruhe_welt[z["name"]] = z["ruhe"]
			break
		offen = rest
	skelett.reset_bone_poses()
	# eine Bindung für alle Meshes der Figur (Nummern aus der gemeinsamen Knochentabelle)
	var skin := Skin.new()
	for kn: String in (e["knochen_namen"] as PackedStringArray):
		skin.add_named_bind(kn, (bind_welt[kn] as Transform3D).affine_inverse())
	var koerper := MeshInstance3D.new()
	koerper.name = "Koerper"
	koerper.mesh = e["mesh"]
	koerper.skin = skin
	# Materialien auf der Fläche (nicht als Überschreibung): figur.gd färbt und verfeinert nach Materialnamen
	var haut_mat: Material = haut if haut != null else haut_material(haut_fuer(makro_))
	var groomfrisur := ""
	for n: String in anhaenge_:
		if n.begins_with("haarkarten/") and ist_groom(n):
			groomfrisur = n
	haut_mat = haut_mit_groom(haut_mat, groomfrisur, groombart, haarfarbe, wetter, makro_)
	(koerper.mesh as ArrayMesh).surface_set_material(0, haut_mat)
	skelett.add_child(koerper)
	koerper.skeleton = NodePath("..")
	var anh: Dictionary = e.get("anhaenge", {})
	for n: String in anh:
		var mi := MeshInstance3D.new()
		# Knotennamen: Kleidung nach dem Stück, sonst Art_Name mit großem Anfang ("Haare_short02", "Haarkarten_short02",
		# "Bartkarten_vollbart"); Bärte mit "…bart", denn figur.gd blendet Knoten auf "_voll" aus (Quellen des Stoffs)
		mi.name = n.get_file() if n.begins_with("kleidung/") else (n.left(1).to_upper() + n.substr(1).replace("/", "_"))
		if n.begins_with("bartkarten/"):
			mi.name = "Bartkarten_" + n.get_file() + "bart"
		mi.mesh = anh[n]["mesh"]
		mi.skin = skin
		var mat: Material
		if n.begins_with("kleidung/"):
			mat = kleidungs_material(n)
		elif n.begins_with("haarkarten/") and ist_groom(n):
			mat = haar_material(haarfarbe, n.get_file())
		elif ist_groom_bart(n):
			mat = haar_material(haarfarbe, n)
		elif n.begins_with("haarkarten/") or n.begins_with("bartkarten/"):
			mat = haar_material(haarfarbe)
		elif n.begins_with("kopfhaut/"):
			mat = bartschatten_material(0.9, haarfarbe, 0.4)      # Kopfhaut unter dem Haar: dunkel, im Schatten der Haare
		elif n.begins_with("bartschatten/"):
			mat = bartschatten_material(0.95 if anhaenge_.has("bartkarten/voll") else 0.8, haarfarbe)
		elif n.begins_with("haarform/"):
			mat = haar_unterlage("haare/" + n.get_file(), haarfarbe)
		elif n.begins_with("haare/") and anhaenge_.has("haarkarten/" + n.get_file()):
			mat = haar_unterlage(n, haarfarbe)
		elif n.begins_with("brauen/"):
			mat = brauen_material(n, haarfarbe)
		elif n.begins_with("genital/"):
			mat = genital_material(haut_mat, n)
		else:
			mat = anhang_material(n, augenfarbe)
		(mi.mesh as ArrayMesh).surface_set_material(0, mat)
		# Daten der Stücke, die als Stoff gerechnet werden, dem Stoff vorgeben (sonst liest er sie von der Grafikkarte
		# zurück); nur diese, die Daten bleiben bis zum Ende der Figur im Speicher
		var teil_name := n.get_file()
		if (anh[n] as Dictionary).has("felder") and ClassDB.class_exists("Stoff") and \
				(STOFF_STUECKE.has(teil_name.trim_suffix("_voll")) or teil_name.begins_with("Flicken")) and not teil_name.ends_with("_fern"):
			_stoff_quelle(mi.mesh, anh[n]["felder"])
		skelett.add_child(mi)
		mi.skeleton = NodePath("..")
	_teilknochen_einrichten(skelett, bind_welt)
	# Mit dickem Rock (Kettenhemdschoß) hängen die Arme leicht abgespreizt, die Hände liegen außen auf dem Stoff; die
	# Stücke sind in dieser Haltung gefallen (werkzeuge/mensch_bauen.py, arme_abspreizen). PulseStand stellt sie so.
	var arm_ab := 0.0
	for n: String in anh:
		if _kleidung.has(n):
			arm_ab = maxf(arm_ab, float((_kleidung[n] as Dictionary).get("arm_ab", 0.0)))
	modell.set_meta("arm_ab", arm_ab)
	modell.scale = Vector3.ONE * float(e["figur_skala"])
	modell.set_meta("natur_hoehe", e["natur_hoehe"])
	return modell


## Präsentationshaltung (PERSONA): stellt ein gebautes Modell in eine natürliche, entspannte Stehhaltung (Aufnahme
## PRAESENTATION, dazu über PULSE das Gewicht auf dem rechten Bein: Becken gekippt, Schultern gegenläufig, Spielbein
## vorgestellt, Arme ungleich, Finger verschieden locker) statt der Haltung der Bindung (A-Haltung, Arme schräg vom
## Körper), etwa für Vorschau, Editor oder Bilder. Getrennt von Skelett und Bindung: Nur die Posen der Knochen werden
## gesetzt, auch außerhalb des Szenenbaums. profil: Werte für PulseStand (Bewegungsprofil.stand_werte), leer: Mittel.
## Gibt zurück, ob es die Animation gab.
const PRAESENTATION := "Idle"
const PRAESENTATION_STANDBEIN := -1                      # rechts
const PRAESENTATION_PLATZ := [0.11, 0.01, 0.22]          # Spielbeinfuß: vor, auswärts (m), Zehen nach außen (rad)
static func praesentieren(modell: Node3D, animation := PRAESENTATION, zeit := 1.0, profil := {},
		standbein := PRAESENTATION_STANDBEIN) -> bool:
	var bib: AnimationLibrary = Figur._animationen_mensch()
	var skelett: Skeleton3D = modell.get_node_or_null("Armature/Skeleton3D")
	if bib == null or skelett == null or not bib.has_animation(animation):
		return false
	var an := bib.get_animation(animation)
	var t := fmod(zeit, maxf(an.length, 0.001))
	for spur in an.get_track_count():
		var pfad := an.track_get_path(spur)
		var i := skelett.find_bone(String(pfad.get_concatenated_subnames()))
		if i < 0:
			continue
		match an.track_get_type(spur):
			Animation.TYPE_ROTATION_3D:
				skelett.set_bone_pose_rotation(i, an.rotation_track_interpolate(spur, t))
			Animation.TYPE_POSITION_3D:
				skelett.set_bone_pose_position(i, an.position_track_interpolate(spur, t))
	# auf die Ruhelagen dieses Körpers übertragen (wie im Spiel, PulseUebertragung): Rumpf aufrecht
	if ClassDB.class_exists("PulseUebertragung") and not Figur._quelle_ruhe.is_empty():
		var u: Object = ClassDB.instantiate("PulseUebertragung")
		u.call("quelle_setzen", Figur._quelle_ruhe)
		u.call("knochen_setzen", PackedStringArray(Figur.UEBERTRAGUNG_RUHE), PackedStringArray(Figur.UEBERTRAGUNG_WELT))
		u.call("aufrichten_setzen", Figur.UEBERTRAGUNG_AUFRICHTEN)
		u.call("anwenden_auf", skelett)
		u.free()
	if standbein != 0 and ClassDB.class_exists("PulseStand"):
		var st: Object = ClassDB.instantiate("PulseStand")
		var pr := profil.duplicate()
		pr["arm_ab"] = float(modell.get_meta("arm_ab", 0.0))
		st.call("profil_setzen", pr)
		var platz := PRAESENTATION_PLATZ
		st.call("sofort", standbein, platz[0], platz[1], platz[2])
		st.call("anwenden_auf", skelett)
		st.free()
	umhang_lotrecht(skelett)
	# Globale Posen neu rechnen lassen: Außerhalb des Szenenbaums (Bilder, Standausgabe aus _initialize) markiert Godot
	# gesetzte Posen nicht als geändert; hatte das Skelett seine globalen Lagen schon einmal gerechnet (PulseStand liest
	# die globale Ruhe), blieben sie stehen. Bilder und Standdaten zeigten so die Aufnahme ohne Standbein und Arme aus
	# PULSE. set_bone_rest markiert den ganzen Teilbaum, auch außerhalb des Baums.
	for i in skelett.get_parentless_bones():
		skelett.set_bone_rest(i, skelett.get_bone_rest(i))
	return true


## Der Umhang hängt an Ketten umhang_<Kette>_<Glied> mit der Wurzel am Rücken (spine_03). Ohne Stoffrechnung (Vorschau,
## Bilder) drehte er jede Neigung des Rumpfs mit und stand unten schräg vom Körper ab (Rückmeldung 16.12.2026 „Umhang
## sieht komisch aus“). Die Kettenwurzeln bekommen die Drehung, mit der sie wie in der Bindung lotrecht hängen; im Spiel
## übernimmt das die Stoffrechnung mit der Schwerkraft.
static func umhang_lotrecht(skelett: Skeleton3D) -> void:
	var c := 0
	while skelett.find_bone("umhang_%d_0" % c) >= 0:
		var i := skelett.find_bone("umhang_%d_0" % c)
		var eltern := skelett.get_bone_parent(i)
		if eltern >= 0:
			# Lagen selbst aus den Posen zusammensetzen: außerhalb des Szenenbaums sind die zwischengespeicherten
			# globalen Posen nicht aktuell
			var b_eltern := _kette_welt(skelett, eltern, true).basis.orthonormalized()
			var b_ziel := _kette_welt(skelett, i, false).basis.orthonormalized()
			skelett.set_bone_pose_rotation(i, (b_eltern.inverse() * b_ziel).get_rotation_quaternion())
		c += 1


static func _kette_welt(skelett: Skeleton3D, i: int, pose: bool) -> Transform3D:
	var t := Transform3D.IDENTITY
	while i >= 0:
		t = (skelett.get_bone_pose(i) if pose else skelett.get_bone_rest(i)) * t
		i = skelett.get_bone_parent(i)
	return t


## Teilknochen (PERSONA Phase 1): Hilfsknochen neben Ober- und Unterarm mit den Gewichten von Schulter, oberem Oberarm
## und oberem Unterarm (MakeHuman shoulder01, upperarm01, lowerarm01). Sie nehmen nur einen Anteil der Bewegung ihres
## Hauptknochens mit, Schwenk und Drehung getrennt; mit linearem Skinning allein knickt sonst die Schulter beim Heben ein
## und Ober- und Unterarm drehen sich an einer Stelle zusammen wie ein Bonbonpapier.
## [Hilfsknochen, Hauptknochen, Kind des Hauptknochens (Drehachse), Anteil Schwenk, Anteil Drehung]
const TEILKNOCHEN := [["clavicle_schulter", "upperarm", "lowerarm", 0.5, 0.0],
	["upperarm_oben", "upperarm", "lowerarm", 1.0, 0.5],
	["lowerarm_oben", "lowerarm", "hand", 1.0, 0.35]]


## Richtet den Modifikator PulseTeilknochen (Engine-Modul PULSE) ein, wenn die Daten Teilknochen haben. Bezug ist die
## lokale Drehung des Hauptknochens in der Bindung (dort verformt nichts), die Achse die Richtung zum Kind. figur.gd
## schiebt ihn hinter Haltung und PULSE, damit er die fertige Pose der Arme sieht.
static func _teilknochen_einrichten(skelett: Skeleton3D, bind_welt: Dictionary) -> void:
	if not ClassDB.class_exists("PulseTeilknochen"):
		return
	var tk: SkeletonModifier3D = null
	for seite: String in ["_l", "_r"]:
		for t: Array in TEILKNOCHEN:
			var helfer: String = t[0] + seite
			var quelle: String = t[1] + seite
			var kind: String = t[2] + seite
			var iq := skelett.find_bone(quelle)
			if skelett.find_bone(helfer) < 0 or iq < 0 or not bind_welt.has(kind) or not bind_welt.has(quelle):
				continue
			var ie := skelett.get_bone_parent(iq)
			var b_quelle: Transform3D = bind_welt[quelle]
			var b_eltern: Transform3D = bind_welt[skelett.get_bone_name(ie)] if ie >= 0 else Transform3D.IDENTITY
			var bezug := (b_eltern.affine_inverse() * b_quelle).basis.orthonormalized().get_rotation_quaternion()
			var achse := (b_quelle.affine_inverse() * (bind_welt[kind] as Transform3D)).origin
			if achse.length() < 1e-6:
				continue
			if tk == null:
				tk = ClassDB.instantiate("PulseTeilknochen")
				tk.name = "Teilknochen"
				skelett.add_child(tk)
			tk.call("teil_hinzufuegen", helfer, quelle, bezug, achse.normalized(), t[3], t[4])
