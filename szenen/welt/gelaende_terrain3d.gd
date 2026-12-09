extends RefCounted
## Darstellung des Geländes mit Terrain3D (addons/terrain_3d), Daten aus ATLAS (Engine-Modul, AtlasGelaende).
##
## Aufteilung (docs/g1-gelaende.md): ATLAS verfeinert die Höhen (2,5 m → 1 m), wendet das Regelwerk an
## (daten/gelaende_regeln.json, je Region ergänzbar) und liefert Steuerkarte (welche Lage wo), Farbkarte (Makrofarbe,
## Feuchte) und den Untergrund an jedem Punkt. Terrain3D zeichnet: feines Gitter um die Kamera, nach außen gröber,
## Lagen mit Höhenkarten gemischt, Entkachelung, Projektion an Steilwänden, Makrovariation, doppelter Maßstab in der
## Ferne. Kollision und hoehe_bei() kommen aus denselben verfeinerten Höhen (gelaende.gd).

const LAGEN := "res://daten/gelaende_lagen.json"
const REGELN := "res://daten/gelaende_regeln.json"
const TEXTUREN := "res://texturen/gelaende/"
## Shader mit EDEN (Nässe, Pfützen, Schnee); fehlt er, zeichnet Terrain3D mit seinem eigenen
const SHADER := "res://szenen/welt/gelaende_t3d_eden.gdshader"
## Größe einer Terrain3D-Region in Rasterpunkten
const REGION := 256
## Bit "Loch" in der Steuerkarte von Terrain3D
const LOCH_BIT := 4
## Rasterabstand der Pflasterflächen-Maske (m)
const STADT_RASTER := 2.0
## Mauerfuß (Stufe F1): Raster der Maske und Breite des Streifens vor Mauern, Türmen und Häusern (voll bis BAND_VOLL,
## auslaufend bis BAND_ENDE Meter vor der Wand)
const FUSS_RASTER := 1.0
const BAND_VOLL := 0.7
const BAND_ENDE := 2.6
const BURGBAU := "res://szenen/welt/burgbau.gd"
const STADTHAEUSER := "res://szenen/welt/stadthaeuser.gd"


static func verfuegbar() -> bool:
	return ClassDB.class_exists("Terrain3D") and ClassDB.class_exists("AtlasGelaende")


## Lagen aus daten/gelaende_lagen.json: Name → Kennung
static func lagen_kennungen() -> Dictionary:
	var info: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAGEN))
	var aus := {}
	if info is Dictionary:
		for l: Dictionary in info.get("lagen", []):
			aus[l["name"]] = int(l["id"])
	return aus


## Regelwerk: gemeinsame Regeln, dazu <Geländeordner>/regeln.json (Schlüssel ersetzen, Regeln anhängen). Textwerte
## in Bedingungen ("von": "schneegrenze") verweisen auf Schlüssel oberster Ebene oder Materialwerte der Region.
static func regelwerk(g: Node3D) -> Dictionary:
	var r: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(REGELN))
	var eigen_pfad: String = g.daten.path_join("regeln.json")
	if FileAccess.file_exists(eigen_pfad):
		var eigen: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(eigen_pfad))
		for k: String in eigen:
			if k == "regeln":
				(r["regeln"] as Array).append_array(eigen[k])
			else:
				r[k] = eigen[k]
	var sm := g.material as ShaderMaterial
	if sm != null and sm.get_shader_parameter("schneegrenze") != null:
		r["schneegrenze"] = float(sm.get_shader_parameter("schneegrenze"))
	r["wasserspiegel"] = g.meeresspiegel
	r["lagen"] = lagen_kennungen()
	for regel: Dictionary in r["regeln"]:
		for b: Dictionary in regel.get("wenn", []):
			for k in ["von", "bis"]:
				if b.get(k) is String:
					b[k] = float(r.get(b[k], 0.0))
	return r


## Masken der Region aus dem Geländematerial: weg/sumpf/hof (maske.png), flur, stadt (Pflasterflächen)
static func setze_masken(atlas: RefCounted, g: Node3D) -> void:
	var sm := g.material as ShaderMaterial
	var ursprung: Vector2 = g.ursprung
	var groesse: Vector2 = g.groesse()
	if sm != null and sm.get_shader_parameter("welt_ursprung") != null:
		ursprung = sm.get_shader_parameter("welt_ursprung")
		groesse = sm.get_shader_parameter("welt_groesse")
	var maske := _bild(sm.get_shader_parameter("maske") if sm != null else null)
	if maske == null:
		maske = Image.create(4, 4, false, Image.FORMAT_RGBA8)
	for name_ in ["weg", "sumpf", "hof"]:
		atlas.setze_maske(name_, maske, ursprung, groesse)
	var flur: Image = null
	if sm != null and sm.get_shader_parameter("mit_flur"):
		flur = _bild(sm.get_shader_parameter("flur"))
	if flur == null:
		flur = Image.create(4, 4, false, Image.FORMAT_RGBA8)
	atlas.setze_maske("flur", flur, ursprung, groesse)
	atlas.setze_maske("stadt", _stadtmaske(sm, g), g.ursprung, g.groesse())
	atlas.setze_maske("mauerfuss", mauerfussmaske(g), g.ursprung, g.groesse())


static func _bild(t: Variant) -> Image:
	if not t is Texture2D:
		return null
	var b := (t as Texture2D).get_image()
	if b == null:
		return null
	b = b.duplicate()
	if b.is_compressed():
		b.decompress()
	return b


## Mauerfuß (Stufe F1, Übergang Mauer–Boden statt harter Linie): R = 1 im Streifen vor den Wänden aller Bauten der
## Region (Mauerstücke, Rundtürme, Tortürme und Gebäude aus burgbau.gd; Bürgerhäuser aus stadthaeuser.gd), nach außen
## auslaufend. Die Regeln legen dort Erde und Geröll (Tropfkante, Trampelpfad, Bauschutt).
static func mauerfussmaske(g: Node3D) -> Image:
	var groesse: Vector2 = g.groesse()
	var w := maxi(2, ceili(groesse.x / FUSS_RASTER))
	var d := maxi(2, ceili(groesse.y / FUSS_RASTER))
	var bild := Image.create(w, d, false, Image.FORMAT_L8)
	var wurzel := g.get_parent()
	if wurzel == null:
		return bild
	# Grundrisse sammeln: [Mitte (Welt x/z), Achse u, halbe Länge, halbe Tiefe] als Quader; Kreise als [Mitte, Radius]
	var quader: Array = []
	var kreise: Array = []
	for n in wurzel.find_children("*", "Node3D", true, false):
		var s: Script = n.get_script()
		if s == null:
			continue
		var lage := (n as Node3D).global_transform
		if s.resource_path == BURGBAU:
			var m: PackedFloat32Array = n.get("mauern")
			for i in range(0, m.size() - 9, 10):
				var a := Vector2(m[i], m[i + 1])
				var b := Vector2(m[i + 2], m[i + 3])
				if a.distance_to(b) > 0.01:
					_quader_dazu(quader, lage, (a + b) / 2.0, (b - a).normalized(), a.distance_to(b) / 2.0, m[i + 6] / 2.0)
			var tu: PackedFloat32Array = n.get("tuerme")
			for i in range(0, tu.size() - 6, 7):
				var c := lage * Vector3(tu[i], 0.0, tu[i + 1])
				kreise.append([Vector2(c.x, c.z), tu[i + 4]])
			var tb: PackedFloat32Array = n.get("torbauten")
			for i in range(0, tb.size() - 9, 10):
				_quader_dazu(quader, lage, Vector2(tb[i], tb[i + 1]), Vector2(tb[i + 2], tb[i + 3]).normalized(), tb[i + 6] / 2.0, tb[i + 7] / 2.0)
			var ge: PackedFloat32Array = n.get("gebaeude")
			for i in range(0, ge.size() - 11, 12):
				var gier := deg_to_rad(ge[i + 2])
				_quader_dazu(quader, lage, Vector2(ge[i], ge[i + 1]), Vector2(cos(gier), -sin(gier)), ge[i + 3] / 2.0, ge[i + 4] / 2.0)
		elif s.resource_path == STADTHAEUSER:
			var hs: PackedVector4Array = n.get("haeuser")
			var fs: PackedInt32Array = n.get("formen")
			var formen: Array = s.get_script_constant_map()["FORMEN"]
			for i in hs.size():
				var f: int = fs[i] if i < fs.size() else i % formen.size()
				var gier := deg_to_rad(hs[i].w)
				_quader_dazu(quader, lage, Vector2(hs[i].x, hs[i].z), Vector2(cos(gier), -sin(gier)),
					float(formen[f][0]) / 2.0, float(formen[f][1]) / 2.0)
	var u0: Vector2 = g.ursprung
	for q: Array in quader:
		var mitte: Vector2 = q[0]
		var u: Vector2 = q[1]
		var hl: float = q[2]
		var ht: float = q[3]
		var nn := Vector2(-u.y, u.x)
		var r := hl + ht + BAND_ENDE
		_male(bild, u0, mitte, r, func(p: Vector2) -> float:
			var o := p - mitte
			var du := maxf(absf(o.dot(u)) - hl, 0.0)
			var dn := maxf(absf(o.dot(nn)) - ht, 0.0)
			return Vector2(du, dn).length())
	for k: Array in kreise:
		var mitte: Vector2 = k[0]
		var rad: float = k[1]
		_male(bild, u0, mitte, rad + BAND_ENDE, func(p: Vector2) -> float:
			return maxf(p.distance_to(mitte) - rad, 0.0))
	return bild


## Grundriss (in den Koordinaten des Knotens) in Welt-x/z umrechnen und merken
static func _quader_dazu(liste: Array, lage: Transform3D, mitte: Vector2, u: Vector2, hl: float, ht: float) -> void:
	var m := lage * Vector3(mitte.x, 0.0, mitte.y)
	var a := lage.basis * Vector3(u.x, 0.0, u.y)
	liste.append([Vector2(m.x, m.z), Vector2(a.x, a.z).normalized(), hl, ht])


## Streifen um einen Grundriss malen: abstand(p) ist der Abstand von der Wand (0 auf und in ihr)
static func _male(bild: Image, ursprung: Vector2, mitte: Vector2, radius: float, abstand: Callable) -> void:
	var x0 := clampi(floori((mitte.x - radius - ursprung.x) / FUSS_RASTER), 0, bild.get_width() - 1)
	var x1 := clampi(ceili((mitte.x + radius - ursprung.x) / FUSS_RASTER), 0, bild.get_width() - 1)
	var z0 := clampi(floori((mitte.y - radius - ursprung.y) / FUSS_RASTER), 0, bild.get_height() - 1)
	var z1 := clampi(ceili((mitte.y + radius - ursprung.y) / FUSS_RASTER), 0, bild.get_height() - 1)
	for z in range(z0, z1 + 1):
		for x in range(x0, x1 + 1):
			var p := ursprung + (Vector2(x, z) + Vector2(0.5, 0.5)) * FUSS_RASTER
			var a: float = abstand.call(p)
			if a >= BAND_ENDE:
				continue
			var v := 1.0 - smoothstep(BAND_VOLL, BAND_ENDE, a)
			if v > bild.get_pixel(x, z).r:
				bild.set_pixel(x, z, Color(v, v, v))


## Pflasterflächen (Vielecke pflaster_punkte / pflaster_laengen) als Maske: R = 1 innen
static func _stadtmaske(sm: ShaderMaterial, g: Node3D) -> Image:
	var groesse: Vector2 = g.groesse()
	var w := maxi(2, ceili(groesse.x / STADT_RASTER))
	var d := maxi(2, ceili(groesse.y / STADT_RASTER))
	var bild := Image.create(w, d, false, Image.FORMAT_RGBA8)
	if sm == null or sm.get_shader_parameter("pflaster_punkte") == null:
		return bild
	var punkte: PackedVector2Array = sm.get_shader_parameter("pflaster_punkte")
	var laengen: PackedInt32Array = sm.get_shader_parameter("pflaster_laengen")
	var anfang := 0
	for n in laengen:
		if n >= 3 and anfang + n <= punkte.size():
			var vieleck := punkte.slice(anfang, anfang + n)
			var rahmen := Rect2(vieleck[0], Vector2.ZERO)
			for p in vieleck:
				rahmen = rahmen.expand(p)
			var x0 := clampi(floori((rahmen.position.x - g.ursprung.x) / STADT_RASTER), 0, w - 1)
			var x1 := clampi(ceili((rahmen.end.x - g.ursprung.x) / STADT_RASTER), 0, w - 1)
			var z0 := clampi(floori((rahmen.position.y - g.ursprung.y) / STADT_RASTER), 0, d - 1)
			var z1 := clampi(ceili((rahmen.end.y - g.ursprung.y) / STADT_RASTER), 0, d - 1)
			for z in range(z0, z1 + 1):
				for x in range(x0, x1 + 1):
					var p: Vector2 = g.ursprung + (Vector2(x, z) + Vector2(0.5, 0.5)) * STADT_RASTER
					if Geometry2D.is_point_in_polygon(p, vieleck):
						bild.set_pixel(x, z, Color(1, 0, 0, 1))
		anfang += n
	return bild


## Legt den Terrain3D-Knoten unter g (gelaende.gd) an. atlas: AtlasGelaende mit verfeinerten Höhen und berechneter
## Landschaft.
static func baue(g: Node3D, atlas: RefCounted) -> Node3D:
	var t: Node3D = ClassDB.instantiate("Terrain3D")
	t.name = "Terrain3D"
	t.set("debug_level", 0)
	t.set("region_size", REGION)
	t.set("vertex_spacing", g.abstand)
	t.set("free_editor_textures", false)
	t.set("assets", _assets(g.abstand))
	t.set("mesh_lods", 7)
	t.set("mesh_size", 48)
	var m: Resource = t.get("material")
	m.set("world_background", 0)              # NONE: außerhalb der Daten kein Gelände
	m.set("auto_shader_enabled", false)
	m.set("dual_scaling_enabled", true)
	m.set("macro_variation_enabled", true)
	m.set("projection_enabled", true)
	if ResourceLoader.exists(SHADER):
		m.set("shader_override", load(SHADER))
		m.set("shader_override_enabled", true)
	g.add_child(t)
	t.set("collision_mode", 0)                # DISABLED: die Kollision baut gelaende.gd
	_stimme_material(m, g)
	_lade_karten(t, g, atlas)
	_folge_kamera.call_deferred(t)
	return t


## Stilmittel (docs/g1-gelaende.md Abschnitt 4) über die Parameter des Terrain3D-Materials
static func _stimme_material(m: Resource, g: Node3D) -> void:
	var werte := {
		"blend_sharpness": 0.87,            # Übergänge nach den Höhenkarten der Lagen, nicht weich verwaschen
		"macro_variation1": Color(0.95, 0.97, 0.9),
		"macro_variation2": Color(1.0, 0.97, 0.92),
		"macro_variation_slope": 0.333,
		"noise1_scale": 0.012,              # große, ruhige Farbflächen
		"noise2_scale": 0.045,
		"dual_scale_texture": 7,            # Fels in der Ferne mit größerem Maßstab
		"dual_scale_reduction": 0.3,
		"dual_scale_far": 170.0,
		"dual_scale_near": 60.0,
		"projection_threshold": 0.8,        # Projektion ab etwa 37° Hang
		"projection_angular_division": 2.0,
		"distant_normal_scale": 2.0,
	}
	var lagen := lagen_kennungen()
	if lagen.has("fels"):
		werte["dual_scale_texture"] = lagen["fels"]
	for k: String in werte:
		m.call("set_shader_param", k, werte[k])
	if g.has_meta("terrain3d_parameter"):
		var extra: Dictionary = g.get_meta("terrain3d_parameter")
		for k: String in extra:
			m.call("set_shader_param", k, extra[k])


## Lagen als Terrain3D-Texturen: Farbe + Höhe, Normale + Rauheit (werkzeuge/gelaende_lagen.py). Ohne Texturen
## ein grauer Platzhalter (sonst legt Terrain3D ein Karomuster über alles).
static func _assets(abstand: float) -> Resource:
	var assets: Resource = ClassDB.instantiate("Terrain3DAssets")
	var info: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAGEN))
	var anzahl := 0
	if info is Dictionary:
		for l: Dictionary in info.get("lagen", []):
			var ah: String = TEXTUREN + str(l["name"]) + "_ah.webp"
			var nr: String = TEXTUREN + str(l["name"]) + "_nr.webp"
			if not ResourceLoader.exists(ah) or not ResourceLoader.exists(nr):
				push_warning("Gelände: Lage %s fehlt (werkzeuge/gelaende_lagen.py)" % l["name"])
				continue
			var a: Resource = ClassDB.instantiate("Terrain3DTextureAsset")
			a.set("name", l["name"])
			a.set("albedo_texture", load(ah))
			a.set("normal_texture", load(nr))
			a.set("uv_scale", abstand / float(l.get("meter", 3.0)))
			a.set("detiling_rotation", float(l.get("entkachelung_drehung", 0.2)))
			a.set("detiling_shift", float(l.get("entkachelung_verschiebung", 0.25)))
			a.set("normal_depth", float(l.get("normalstaerke", 1.0)))
			a.set("ao_strength", float(l.get("ao", 0.5)))
			a.set("roughness", float(l.get("rauheit_versatz", 0.0)))
			assets.call("set_texture_asset", int(l["id"]), a)
			anzahl += 1
	if anzahl == 0:
		var farbe := Image.create(4, 4, true, Image.FORMAT_RGBA8)
		farbe.fill(Color(0.3, 0.32, 0.22, 0.5))
		farbe.generate_mipmaps()
		var normale := Image.create(4, 4, true, Image.FORMAT_RGBA8)
		normale.fill(Color(0.5, 0.5, 1.0, 0.8))
		normale.generate_mipmaps()
		var platzhalter: Resource = ClassDB.instantiate("Terrain3DTextureAsset")
		platzhalter.set("name", "Platzhalter")
		platzhalter.set("albedo_texture", ImageTexture.create_from_image(farbe))
		platzhalter.set("normal_texture", ImageTexture.create_from_image(normale))
		assets.call("set_texture_asset", 0, platzhalter)
	return assets


## Höhen, Steuer- und Farbkarte als Bilder in Terrain3D. Das Bild deckt ganze Regionen ab; um die Daten herum liegt
## ein Rand von einem Rasterpunkt mit der Randhöhe, alles weiter außen ist Loch.
static func _lade_karten(t: Node3D, g: Node3D, atlas: RefCounted) -> void:
	var br: int = g.breite
	var tf: int = g.tiefe
	var ox := roundi(g.ursprung.x / g.abstand)
	var oz := roundi(g.ursprung.y / g.abstand)
	var ax := floori((ox - 1) / float(REGION)) * REGION
	var az := floori((oz - 1) / float(REGION)) * REGION
	var w := ceili((ox + br + 1) / float(REGION)) * REGION - ax
	var d := ceili((oz + tf + 1) / float(REGION)) * REGION - az
	var x0 := ox - ax                          # erste Spalte der Daten
	var z0 := oz - az

	var hoehe := Image.create_empty(w, d, false, Image.FORMAT_RF)
	var steuer := Image.create_empty(w, d, false, Image.FORMAT_RF)
	var farbe := Image.create_empty(w, d, false, Image.FORMAT_RGBA8)
	var loch := PackedByteArray()
	loch.resize(4)
	loch.encode_u32(0, LOCH_BIT)
	var loch_zeile := PackedByteArray()
	for x in w:
		loch_zeile.append_array(loch)
	var s_daten := PackedByteArray()
	for z in d:
		s_daten.append_array(loch_zeile)
	steuer.set_data(w, d, false, Image.FORMAT_RF, s_daten)
	farbe.fill(Color(1, 1, 1, 0.5))

	var h_bild: Image = atlas.hoehenbild()
	var s_bild: Image = atlas.steuerbild()
	var f_bild: Image = atlas.farbbild()
	# Rand: ein Punkt rundum mit den Werten der Randpunkte (gegen einen Saum am Rand der Daten)
	for rand: Array in [[Rect2i(0, 0, br, tf), Vector2i(x0, z0)],
			[Rect2i(0, 0, br, 1), Vector2i(x0, z0 - 1)], [Rect2i(0, tf - 1, br, 1), Vector2i(x0, z0 + tf)],
			[Rect2i(0, 0, 1, tf), Vector2i(x0 - 1, z0)], [Rect2i(br - 1, 0, 1, tf), Vector2i(x0 + br, z0)]]:
		hoehe.blit_rect(h_bild, rand[0], rand[1])
		steuer.blit_rect(s_bild, rand[0], rand[1])
		farbe.blit_rect(f_bild, rand[0], rand[1])
	# Löcher (Tunnel, Abgänge) aus gelaende.gd
	# (über die Bytes: das Bitmuster ist als float gespeichert und darf nicht als Zahl umgerechnet werden)
	var lochmaske: PackedByteArray = g._loch_bild
	if lochmaske.has(1):
		var bytes := steuer.get_data()
		for i in lochmaske.size():
			if lochmaske[i] == 1:
				var o := ((z0 + i / br) * w + x0 + i % br) * 4
				bytes.encode_u32(o, bytes.decode_u32(o) | LOCH_BIT)
		steuer.set_data(w, d, false, Image.FORMAT_RF, bytes)
	var daten: Object = t.get("data")
	daten.call("import_images", [hoehe, steuer, farbe], Vector3(ax * g.abstand, 0.0, az * g.abstand), 0.0, 1.0)


## Terrain3D richtet das feine Gitter an der Kamera aus; die Kamera kann wechseln (Spieler, Messfahrt, Entwickler).
## Ungetypt: Wird das Gelände freigegeben (Regionswechsel), kommt der Timer mit einem freigegebenen Objekt.
static func _folge_kamera(ziel: Variant) -> void:
	if not is_instance_valid(ziel):
		return
	var t := ziel as Node3D
	if t == null or not t.is_inside_tree():
		return
	var kamera := t.get_viewport().get_camera_3d()
	if kamera != null and t.call("get_camera") != kamera:
		t.call("set_camera", kamera)
	t.get_tree().create_timer(0.25).timeout.connect(_folge_kamera.bind(t))
