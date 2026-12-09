extends DirectionalLight3D
## Bewegt die Sonne passend zur Spielzeit und stellt Licht und Atmosphäre nach Tageszeit, Wetter und Region ein:
## Sonne, Mond, Grundlicht im Schatten, Himmel, Dunst, Belichtung und Farbabstimmung. Die Werte rechnet Stimmung
## (szenen/welt/stimmung.gd) aus daten/stimmung.json (docs/stil-vorgabe.md, Stufe L1).

@export var umgebung: WorldEnvironment
## Schwaches, bläuliches Licht, das nachts übernimmt.
@export var mond: DirectionalLight3D

## Farbabstimmung nur neu berechnen, wenn sich ein Ton um mehr als das ändert (sonst jedes Bild ein neues Bild)
const KURVEN_SCHWELLE := 0.002

var stimmung: Stimmung
## Himmelsshader (szenen/welt/himmel.gdshader, Stufe L2)
var _himmel: ShaderMaterial
## Wolken, vom Wind verschoben (Zellen der Wolkenschicht)
var _wolken_versatz := Vector2(0.0, 0.0)
## Höhenwind gegenüber dem Bodenwind
const WIND_OBEN := 2.5
## Farbe unter dem Horizont aus der Szene (Drachenstein: fernes Meer), nachts dunkler
var _boden := Color(0.1, 0.1, 0.1)
var _kurven: ImageTexture
var _kurven_toene := PackedFloat32Array()
## zuletzt angewendete Werte (Tests, Messanzeige)
var werte: Dictionary = {}
## zuletzt angewendete Bedeckung (0 klar … 1 Regen), auch als globaler Shader-Parameter himmel_bedeckt
var bedeckt := 0.0


func _ready() -> void:
	var p := get_parent()
	var id: Variant = p.get("region_id") if p != null else null
	stimmung = Stimmung.new(String(id) if id != null else "")
	if umgebung and umgebung.environment.sky:
		_himmel = umgebung.environment.sky.sky_material as ShaderMaterial
		if _himmel and _himmel.get_shader_parameter("boden") != null:
			_boden = _himmel.get_shader_parameter("boden")


## Bedeckung aus dem Wetter (EDEN): dichte Wolken und Niederschlag nehmen die Sonne
static func bedeckung(z: Dictionary) -> float:
	if z.is_empty():
		return 0.0
	var wolken := clampf(float(z.get("bewoelkung", 0.0)), 0.0, 1.0)
	var nieder := clampf(float(z.get("niederschlag", 0.0)) * 2.0, 0.0, 1.0)
	var nebel := clampf(float(z.get("nebel", 0.0)) * 1.2, 0.0, 1.0)
	return clampf(maxf(maxf(smoothstep(0.35, 1.0, wolken), nieder), nebel * 0.8), 0.0, 1.0)


func _process(delta: float) -> void:
	var anteil := Spielzeit.minuten / 1440.0
	var hoehe := sin((anteil - 0.25) * TAU)  # -1 nachts, 1 mittags
	# Die Sonne geht im Osten auf, steht mittags im Süden höchstens 58° hoch und geht im Westen unter.
	# Nie ganz senkrecht: So werfen Mauern und Türme auch mittags lange, lesbare Schatten.
	rotation_degrees.x = -maxf(hoehe, -0.2) * 58.0
	rotation_degrees.y = 90.0 - (anteil - 0.25) * 360.0
	var eden := get_node_or_null("/root/Eden")
	bedeckt = bedeckung(eden.hier) if eden != null else 0.0
	werte = stimmung.werte(hoehe, bedeckt)
	var w := werte

	light_color = w["sonne_farbe"]
	light_energy = w["sonne_energie"]
	# Glanzlichter der Sonne (Wasser, nasse Steine) nur, wenn sie zu sehen ist
	light_specular = w["sonne_glanz"]
	shadow_opacity = w["schatten_deckung"]
	shadow_enabled = light_energy > 0.05
	if mond:
		mond.light_energy = w["mond_energie"]
		mond.light_specular = w["mond_glanz"]
		mond.visible = mond.light_energy > 0.005

	if umgebung:
		var env := umgebung.environment
		env.background_energy_multiplier = 1.0
		env.ambient_light_color = w["grundlicht_farbe"]
		env.ambient_light_energy = w["grundlicht_energie"]
		env.ambient_light_sky_contribution = w["himmel_anteil"]
		env.fog_light_color = w["dunst_farbe"]
		env.fog_aerial_perspective = w["luftperspektive"]
		env.fog_sun_scatter = w["sonnenstreuung"]
		env.fog_sky_affect = w["himmel_einfluss"]
		env.tonemap_exposure = w["belichtung"]
		env.adjustment_enabled = true
		env.adjustment_saturation = w["saettigung"]
		env.adjustment_contrast = w["kontrast"]
		_farbabstimmung(env, w["schatten_ton"], w["licht_ton"])
	if _himmel:
		_stelle_himmel(w, hoehe, eden, delta)
	# Bedeckung für Shader, die selbst auf die Sonne reagieren (wasser.gdshader: kein Glitzern unter Regenwolken)
	RenderingServer.global_shader_parameter_set("himmel_bedeckt", bedeckt)


## Himmelsshader: Verlauf und Wolkenlicht aus der Stimmung, Sonne und Mond aus den Lichtern, Wolkenmenge und Zug
## aus EDEN (Bewölkung, Wind)
func _stelle_himmel(w: Dictionary, hoehe: float, eden: Node, delta: float) -> void:
	var h := _himmel
	h.set_shader_parameter("himmel_oben", w["himmel_oben"])
	h.set_shader_parameter("himmel_horizont", w["himmel_horizont"])
	h.set_shader_parameter("boden", _boden.lerp(Color(0.02, 0.03, 0.05), clampf(-hoehe * 4.0, 0.0, 1.0)))
	h.set_shader_parameter("sonne_richtung", global_transform.basis.z)
	var sf: Color = w["sonne_farbe"]
	var sichtbar := clampf((hoehe + 0.06) / 0.1, 0.0, 1.0)     # die Scheibe sinkt unter den Horizont
	h.set_shader_parameter("sonne_farbe", Vector3(sf.r, sf.g, sf.b) * sichtbar)
	h.set_shader_parameter("daemmerung", clampf(1.0 - absf(hoehe - 0.02) / 0.28, 0.0, 1.0))
	h.set_shader_parameter("nacht", clampf((-hoehe - 0.05) / 0.2, 0.0, 1.0))
	if mond:
		h.set_shader_parameter("mond_richtung", mond.global_transform.basis.z)
	var wf: Color = w["wolken_farbe"]
	h.set_shader_parameter("wolken_licht", wf)
	h.set_shader_parameter("wolken_decke", wf * 0.85)
	var menge := 0.4
	if eden != null and not (eden.hier as Dictionary).is_empty():
		menge = clampf(float(eden.hier.get("bewoelkung", 0.4)), 0.0, 1.0)
		var wind: Vector3 = eden.hier.get("wind", Vector3.ZERO)
		var massstab := float(h.get_shader_parameter("wolken_massstab")) if h.get_shader_parameter("wolken_massstab") != null else 0.00045
		_wolken_versatz += Vector2(wind.x, wind.z) * WIND_OBEN * massstab * delta
	h.set_shader_parameter("wolken_menge", menge)
	h.set_shader_parameter("wolken_versatz", _wolken_versatz)
	h.set_shader_parameter("bedeckt", bedeckt)
	# für die Spiegelung des Himmels im Wasser (wasser.gdshader)
	RenderingServer.global_shader_parameter_set("himmel_oben", w["himmel_oben"])
	RenderingServer.global_shader_parameter_set("himmel_horizont", w["himmel_horizont"])


func _farbabstimmung(env: Environment, schatten: Color, licht: Color) -> void:
	var toene := PackedFloat32Array([schatten.r, schatten.g, schatten.b, licht.r, licht.g, licht.b])
	if _kurven != null and _kurven_toene.size() == 6:
		var gleich := true
		for i in 6:
			if absf(toene[i] - _kurven_toene[i]) > KURVEN_SCHWELLE:
				gleich = false
				break
		if gleich:
			return
	_kurven_toene = toene
	var bild := Stimmung.kurven(schatten, licht)
	if _kurven == null:
		_kurven = ImageTexture.create_from_image(bild)
	else:
		_kurven.update(bild)
	env.adjustment_color_correction = _kurven
