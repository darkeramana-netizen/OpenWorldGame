extends DirectionalLight3D
## Bewegt die Sonne passend zur Spielzeit und dunkelt Himmel und Umgebung nachts ab.

@export var umgebung: WorldEnvironment
## Schwaches, bläuliches Licht, das nachts übernimmt.
@export var mond: DirectionalLight3D

const FARBE_MITTAG := Color(1.0, 0.96, 0.88)
const FARBE_DAEMMERUNG := Color(1.0, 0.55, 0.3)

## Himmelsfarben bei Tag, in der Dämmerung und nachts: [oben, Horizont].
const HIMMEL_TAG := [Color(0.22, 0.38, 0.62), Color(0.74, 0.73, 0.7)]
const HIMMEL_DAEMMERUNG := [Color(0.2, 0.2, 0.32), Color(0.75, 0.45, 0.3)]
const HIMMEL_NACHT := [Color(0.03, 0.05, 0.1), Color(0.12, 0.15, 0.22)]
## Dunst bei Tag: warm und golden (wie im Referenzbild der Burgfeste), nicht grau-blau.
const DUNST_TAG := Color(0.76, 0.7, 0.6)
## Grundlicht im Schatten: tagsüber warm (Licht, das von Stein und Boden zurückgeworfen wird), sonst wären Fels und
## Mauern im Schatten fast schwarzblau; nachts kühl.
const SCHATTEN_TAG := Color(0.7, 0.62, 0.52)
const SCHATTEN_NACHT := Color(0.12, 0.15, 0.22)
## Farbe des Himmels unter dem Horizont: fernes Meer
const MEER_FERN := Color(0.1, 0.2, 0.23)

var _himmel: ProceduralSkyMaterial


func _ready() -> void:
	if umgebung and umgebung.environment.sky:
		_himmel = umgebung.environment.sky.sky_material as ProceduralSkyMaterial


func _process(_delta: float) -> void:
	var anteil := Spielzeit.minuten / 1440.0
	var hoehe := sin((anteil - 0.25) * TAU)  # -1 nachts, 1 mittags
	# Die Sonne geht im Osten auf, steht mittags im Süden höchstens 58° hoch und geht im Westen unter.
	# Nie ganz senkrecht: So werfen Mauern und Türme auch mittags lange, lesbare Schatten.
	rotation_degrees.x = -maxf(hoehe, -0.2) * 58.0
	rotation_degrees.y = 90.0 - (anteil - 0.25) * 360.0
	var tag := clampf(hoehe * 2.0, 0.0, 1.0)
	# EDEN (autoload/eden.gd): Wolken dämpfen die Sonne und machen die Schatten weich, der Himmel wird grau
	var wolken := 0.0
	var eden := get_node_or_null("/root/Eden")
	if eden != null and not (eden.hier as Dictionary).is_empty():
		wolken = clampf(float(eden.hier["bewoelkung"]), 0.0, 1.0)
	var sonne_durch := 1.0 - 0.72 * smoothstep(0.35, 1.0, wolken)
	light_energy = tag * 1.5 * sonne_durch
	shadow_opacity = lerpf(1.0, 0.35, smoothstep(0.5, 1.0, wolken))
	# Ab dem Nachmittag wird das Licht allmählich golden (bis 1 ganz mittäglich, darunter wärmer)
	light_color = FARBE_DAEMMERUNG.lerp(FARBE_MITTAG, clampf(hoehe * 1.6, 0.0, 1.0))
	shadow_enabled = tag > 0.05
	if mond:
		mond.light_energy = (1.0 - tag) * 0.45
		mond.visible = tag < 0.99

	if umgebung:
		umgebung.environment.background_energy_multiplier = lerpf(0.6, 1.0, tag)
		umgebung.environment.ambient_light_energy = lerpf(0.5, 1.0, tag) * lerpf(1.0, 0.8, wolken)  # nachts bleibt Mondlicht
		umgebung.environment.ambient_light_color = SCHATTEN_NACHT.lerp(SCHATTEN_TAG, tag)
		umgebung.environment.fog_light_color = Color(0.08, 0.1, 0.15).lerp(DUNST_TAG, tag)
	if _himmel:
		# Nachts dunkel, in der Dämmerung warm, am Tag hell.
		var daemmerung := clampf(1.0 - absf(hoehe) * 4.0, 0.0, 1.0)
		var nacht := clampf(-hoehe * 4.0, 0.0, 1.0)
		for i in 2:
			var farbe: Color = HIMMEL_TAG[i].lerp(HIMMEL_DAEMMERUNG[i], daemmerung).lerp(HIMMEL_NACHT[i], nacht)
			# bedeckt: grau, so hell wie der Himmel ohne Wolken im Mittel
			var grau := Color(farbe.get_luminance(), farbe.get_luminance(), farbe.get_luminance()) * Color(0.95, 0.97, 1.0)
			farbe = farbe.lerp(grau * 0.85, smoothstep(0.3, 1.0, wolken) * 0.85)
			if i == 0:
				_himmel.sky_top_color = farbe
			else:
				_himmel.sky_horizon_color = farbe
				_himmel.ground_horizon_color = farbe
			# für die Spiegelung des Himmels im Wasser (wasser.gdshader), so hell wie der Hintergrund
			RenderingServer.global_shader_parameter_set("himmel_oben" if i == 0 else "himmel_horizont",
				farbe * lerpf(0.6, 1.0, tag))
		# Unter dem Horizont (hinter der Sichtweite der Kamera) liegt Meer, kein brauner Boden
		_himmel.ground_bottom_color = MEER_FERN.lerp(Color(0.02, 0.03, 0.05), clampf(-hoehe * 4.0, 0.0, 1.0))
