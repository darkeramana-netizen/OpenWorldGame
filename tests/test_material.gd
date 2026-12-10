extends SceneTree
## Materialtest (Stufe M1, docs/stil-vorgabe.md Abschnitt 4 und 8): Jede Farbtextur der Umgebung und Ausstattung gehört
## zu einer Materialart (daten/materialarten.json) und liegt mit mittlerer Helligkeit (sRGB), Sättigung und der Rauheit
## ihrer Rauheitstextur in deren Bereich. Für die Baumaterialien (material/*.tres) zählt die wirksame Farbe aus Textur
## und Ton. Neue Assets ohne Zuordnung oder außerhalb der Bereiche fallen durch; angleichen mit
## werkzeuge/angleichen.py.
## Starten: godot --headless --path . --script res://tests/test_material.gd

const ARTEN := "res://daten/materialarten.json"
const KANTE := 128          # Messung an einer Stichprobe der Pixel (wie werkzeuge/angleichen.py)
const SCHWARZ := 3.0 / 255.0
const TOLERANZ_HELL := 3.0  # Messunterschied zum Werkzeug (anderes Verkleinern)
const TOLERANZ_SAETT := 0.02
const TOLERANZ_RAU := 0.02

var fehler := 0
var ok := 0


func _initialize() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ARTEN))
	var arten: Dictionary = d["arten"]
	var zuordnung: Array = d["zuordnung"]
	var texturen := _farbtexturen()
	pruefe(texturen.size() > 80, "Farbtexturen gefunden: %d" % texturen.size())
	var ohne: Array[String] = []
	var aussen: Array[String] = []
	var gezaehlt := 0
	for t: Dictionary in texturen:
		var rel: String = (t["pfad"] as String).trim_prefix("res://")
		var art: Variant = _art_von(rel, zuordnung)
		if art == null:
			continue
		if art == "?":
			ohne.append(rel)
			continue
		gezaehlt += 1
		var a: Dictionary = arten[art]
		var m := _miss_farbe(t["pfad"], t["deckung"], Color(1, 1, 1))
		var bef := _bewerte(m, a, t.get("rau", ""), t.get("kanal", 0))
		if bef != "":
			aussen.append("%s (%s): %s" % [rel, art, bef])
	pruefe(ohne.is_empty(), "Jede Farbtextur hat eine Materialart" + ("" if ohne.is_empty() else ": fehlt für " + ", ".join(ohne)))
	pruefe(aussen.is_empty(), "%d Farbtexturen in den Bereichen ihrer Art" % gezaehlt
		+ ("" if aussen.is_empty() else ":\n    " + "\n    ".join(aussen)))

	# Baumaterialien: Textur mal Ton
	var mats: Dictionary = d["materialien"]
	var falsch: Array[String] = []
	var n := 0
	for name: String in mats:
		if name.begins_with("_") or mats[name] == null:
			continue
		var mat: Material = load("res://material/%s.tres" % name)
		n += 1
		var bef := _bewerte_material(mat, arten[mats[name]])
		if bef != "":
			falsch.append("material/%s.tres (%s): %s" % [name, mats[name], bef])
	pruefe(falsch.is_empty(), "%d Baumaterialien mit ihrem Ton in den Bereichen" % n
		+ ("" if falsch.is_empty() else ":\n    " + "\n    ".join(falsch)))

	# Bürgerhäuser (szenen/welt/stadthaeuser.gd): Farben, die das Skript setzt
	var haeuser: Node3D = load("res://szenen/welt/stadthaeuser.gd").new()
	var haus_arten := {"quader": "stein", "bruchstein": "stein", "balken": "holz", "putz0": "putz", "putz1": "putz",
		"putz2": "putz", "dach0": "dach", "dach1": "dach", "dach2": "dach", "dach3": "dach"}
	var haus_falsch: Array[String] = []
	for name: String in haus_arten:
		var mat: Material = haeuser.call("_material", name)
		var bef := _bewerte_material(mat, arten[haus_arten[name]])
		if bef != "":
			haus_falsch.append("%s (%s): %s" % [name, haus_arten[name], bef])
	haeuser.free()
	pruefe(haus_falsch.is_empty(), "%d Materialien der Bürgerhäuser in den Bereichen" % haus_arten.size()
		+ ("" if haus_falsch.is_empty() else ":\n    " + "\n    ".join(haus_falsch)))

	# Ausstattung (szenen/welt/ausstattung.gd): Fotoscan-Familien der gebauten Arten (Stufe A1)
	var ausst: Object = load("res://szenen/welt/ausstattung.gd").new()
	var familien: Dictionary = ausst.get("FAMILIEN")
	var fam_falsch: Array[String] = []
	for name: String in familien:
		var art: String = familien[name][3]
		if not arten.has(art):
			fam_falsch.append("%s: Art %s fehlt" % [name, art])
			continue
		var bef := _bewerte_material(ausst.call("_material", name), arten[art])
		if bef != "":
			fam_falsch.append("%s (%s): %s" % [name, art, bef])
	if ausst is Node:
		(ausst as Node).free()
	pruefe(fam_falsch.is_empty() and familien.size() >= 29, "%d Fotoscan-Materialien der Ausstattung in den Bereichen" % familien.size()
		+ ("" if fam_falsch.is_empty() else ":\n    " + "\n    ".join(fam_falsch)))

	# Allgemein (Vorgabe Abschnitt 4): kein Material im Mittel unter 25 oder über 235
	var grenze: Array[String] = []
	for t: Dictionary in texturen:
		var rel: String = (t["pfad"] as String).trim_prefix("res://")
		if _art_von(rel, zuordnung) == null:
			continue
		var h: float = _miss_farbe(t["pfad"], t["deckung"], Color(1, 1, 1))["hell"]
		if h < 25.0 or h > 235.0:
			grenze.append("%s: %.0f" % [rel, h])
	pruefe(grenze.is_empty(), "Keine Textur im Mittel unter 25 oder über 235" + ("" if grenze.is_empty() else ": " + ", ".join(grenze)))

	# Übermalung (Stilvorgabe 1a): Mauern und Böden aus Stein mit Merkmalskarte; die Karte unterscheidet Steine
	# (viele verschiedene Werte im Rotkanal) und hat Kanten und Höhlungen (Blaukanal streut um 0,5)
	var ohne_merkmale: Array[String] = []
	for name_: String in ["mauer", "bruchstein", "pflaster", "boden"]:
		var sm := load("res://material/%s.tres" % name_) as ShaderMaterial
		var karte: Texture2D = sm.get_shader_parameter("merkmale") if sm != null else null
		if sm == null or not sm.get_shader_parameter("mit_merkmalen") or karte == null:
			ohne_merkmale.append(name_)
			continue
		var bild := karte.get_image()
		if bild.is_compressed():
			bild.decompress()
		var werte := {}
		var blau := 0.0
		var proben := 0
		for y in range(0, bild.get_height(), 16):
			for x in range(0, bild.get_width(), 16):
				var c := bild.get_pixel(x, y)
				werte[int(c.r * 255.0)] = true
				blau += absf(c.b - 0.5)
				proben += 1
		if werte.size() < 40 or blau / proben < 0.02:
			ohne_merkmale.append("%s (%d Steinwerte, Kanten %.3f)" % [name_, werte.size(), blau / proben])
	pruefe(ohne_merkmale.is_empty(), "Mauern und Steinböden übermalt (Merkmalskarte je Stein)"
		+ ("" if ohne_merkmale.is_empty() else ": " + ", ".join(ohne_merkmale)))

	print("ERGEBNIS: %d OK, %d Fehler" % [ok, fehler])
	quit(1 if fehler > 0 else 0)


func pruefe(bedingung: bool, text: String) -> void:
	if bedingung:
		ok += 1
		print("OK     ", text)
	else:
		fehler += 1
		print("FEHLER ", text)


func _art_von(rel: String, zuordnung: Array) -> Variant:
	for z: Array in zuordnung:
		if rel.match(z[0]):
			return z[1]
	return "?"


func _farbtexturen() -> Array[Dictionary]:
	var aus: Array[Dictionary] = []
	for n in _dateien("res://texturen", false):
		if n.ends_with("_farbe.jpg"):
			var r := n.replace("_farbe", "_rau")
			aus.append({"pfad": n, "deckung": false, "rau": r if FileAccess.file_exists(r) else "", "kanal": 0})
	for n in _dateien("res://texturen/gelaende", false):
		if n.ends_with("_ah.webp"):
			aus.append({"pfad": n, "deckung": false, "rau": n.replace("_ah", "_nr"), "kanal": 3})
	for n in _dateien("res://modelle", true):
		var datei := n.get_file()
		var endung := datei.get_extension().to_lower()
		if not endung in ["jpg", "png"] or not ("_diff_" in datei or datei.ends_with("_atlas.png")):
			continue
		var e := {"pfad": n, "deckung": endung == "png", "rau": "", "kanal": 0}
		for paar: Array in [["_rough_", 0], ["_arm_", 1]]:
			var q := (n.get_base_dir().path_join(datei.replace("_diff_", paar[0]))).get_basename() + ".jpg"
			if FileAccess.file_exists(q):
				e["rau"] = q
				e["kanal"] = paar[1]
				break
		aus.append(e)
	return aus


func _dateien(ordner: String, tief: bool) -> Array[String]:
	var aus: Array[String] = []
	var dir := DirAccess.open(ordner)
	if dir == null:
		return aus
	var namen := Array(dir.get_files())
	namen.sort()
	for f: String in namen:
		aus.append(ordner.path_join(f))
	if tief:
		for u: String in dir.get_directories():
			aus.append_array(_dateien(ordner.path_join(u), true))
	return aus


func _bild(pfad: String) -> Image:
	var img := Image.load_from_file(ProjectSettings.globalize_path(pfad))
	var s := float(KANTE) / maxf(img.get_width(), img.get_height())
	if s < 1.0:
		img.resize(maxi(1, int(img.get_width() * s)), maxi(1, int(img.get_height() * s)), Image.INTERPOLATE_NEAREST)
	return img


static func _lin(c: float) -> float:
	return c / 12.92 if c <= 0.04045 else pow((c + 0.055) / 1.055, 2.4)


static func _srgb(c: float) -> float:
	c = clampf(c, 0.0, 1.0)
	return c * 12.92 if c <= 0.0031308 else 1.055 * pow(c, 1.0 / 2.4) - 0.055


## Mittlere Helligkeit (sRGB 0-255) und Sättigung; ton wie im Shader (source_color: linear umgerechnet, multipliziert).
func _miss_farbe(pfad: String, deckung: bool, ton: Color) -> Dictionary:
	var img := _bild(pfad)
	if img.get_format() != Image.FORMAT_RGBA8:
		img.convert(Image.FORMAT_RGBA8)
	var tl := Vector3(_lin(ton.r), _lin(ton.g), _lin(ton.b))
	var mit_ton := not ton.is_equal_approx(Color(1, 1, 1))
	var daten := img.get_data()
	var summe_l := 0.0
	var summe_s := 0.0
	var zahl := 0
	for i in range(0, daten.size(), 4):
		var r := daten[i] / 255.0
		var g := daten[i + 1] / 255.0
		var b := daten[i + 2] / 255.0
		if r + g + b <= SCHWARZ or (deckung and daten[i + 3] <= 127):
			continue
		if mit_ton:
			r = _srgb(_lin(r) * tl.x)
			g = _srgb(_lin(g) * tl.y)
			b = _srgb(_lin(b) * tl.z)
		summe_l += 255.0 * (0.2126 * r + 0.7152 * g + 0.0722 * b)
		var hoch := maxf(r, maxf(g, b))
		if hoch > 1e-4:
			summe_s += (hoch - minf(r, minf(g, b))) / hoch
		zahl += 1
	if zahl == 0:
		return {"hell": 0.0, "saett": 0.0}
	return {"hell": summe_l / zahl, "saett": summe_s / zahl}


func _miss_rau(pfad: String, kanal: int) -> float:
	var img := _bild(pfad)
	var grau := img.get_format() in [Image.FORMAT_L8, Image.FORMAT_R8]
	img.convert(Image.FORMAT_RGBA8)
	if grau:
		kanal = 0
	var daten := img.get_data()
	var summe := 0.0
	for i in range(kanal, daten.size(), 4):
		summe += daten[i]
	return summe / (daten.size() / 4) / 255.0


func _bewerte(m: Dictionary, a: Dictionary, rau: String, kanal: int) -> String:
	var teile: Array[String] = []
	var h: Array = a["albedo"]
	if m["hell"] < h[0] - TOLERANZ_HELL or m["hell"] > h[1] + TOLERANZ_HELL:
		teile.append("Helligkeit %.0f statt %d–%d" % [m["hell"], h[0], h[1]])
	if m["saett"] > a["saett"] + TOLERANZ_SAETT:
		teile.append("Sättigung %.2f über %.2f" % [m["saett"], a["saett"]])
	if rau != "":
		var r := _miss_rau(rau, kanal)
		var b: Array = a["rau"]
		if r < b[0] - TOLERANZ_RAU or r > b[1] + TOLERANZ_RAU:
			teile.append("Rauheit %.2f statt %.2f–%.2f" % [r, b[0], b[1]])
	return ", ".join(teile)


static func _ton_text(c: Color) -> String:
	return "%.2f/%.2f/%.2f" % [c.r, c.g, c.b]


## Wirksame Farbe eines Materials (Farbtextur mal Ton) gegen die Bereiche einer Art; leer, wenn alles passt
func _bewerte_material(mat: Material, art: Dictionary) -> String:
	var tex: Texture2D
	var ton := Color(1, 1, 1)
	var rau_tex: Texture2D
	if mat is StandardMaterial3D:
		tex = mat.albedo_texture
		ton = mat.albedo_color
		rau_tex = mat.roughness_texture
	elif mat is ShaderMaterial:
		tex = mat.get_shader_parameter("farbe")
		for p: String in ["ton", "albedo"]:
			var v: Variant = mat.get_shader_parameter(p)
			if v is Color:
				ton = ton * (v as Color)
		for p: String in ["rauheit", "rauheit_tex"]:
			var r: Variant = mat.get_shader_parameter(p)
			if r is Texture2D:
				rau_tex = r
				break
	if tex == null:
		return "keine Farbtextur"
	var m := _miss_farbe(tex.resource_path, false, ton)
	var bef := _bewerte(m, art, rau_tex.resource_path if rau_tex else "", 0)
	return "" if bef == "" else "Ton %s: %s" % [_ton_text(ton), bef]

