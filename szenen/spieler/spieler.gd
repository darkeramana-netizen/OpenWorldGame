extends CharacterBody3D
## Die Spielfigur: Laufen, Kamera, Ansprechen von Personen und Dingen.

signal ziel_gewechselt(ziel: Node)

@export var gehen: float = 4.0
@export var rennen: float = 7.0
@export var sprungkraft: float = 4.5
@export var maus_empfindlichkeit: float = 0.003
## Wie nah man an Personen und Dinge herangehen muss, um sie mit E anzusprechen (Meter).
@export var reichweite: float = 3.0

const KORDELFARBEN := {
	"schwarz": Color(0.05, 0.05, 0.05),
	"grau": Color(0.55, 0.55, 0.58),
	"golden": Color(0.85, 0.65, 0.2),
	"doppelt golden": Color(1.0, 0.8, 0.3),
}

## Geduckt und leise (Strg): langsamer, aber man wird beim Belauschen nicht so leicht bemerkt.
var schleicht: bool = false
## Das Objekt, das mit E angesprochen wird (Person oder Gegenstand).
var ziel: Node = null
var _sichere_position := Vector3.ZERO
## Wasser und Rand kommen von der Region: Wer hineingerät, wird zur letzten sicheren Stelle zurückgesetzt.
var _region: Region = null
## Hierhin wird man nach einer schweren Verwundung gebracht, wenn die Region keine Heilstube hat.
var _startposition := Vector3.ZERO

var _schwerkraft: float = ProjectSettings.get_setting("physics/3d/default_gravity")
## Flugmodus (nur im Debug-Build, F11 oder Entwicklermenü): frei durch die Welt fliegen, ohne Schwerkraft und
## Kollision, die Kamera im Kopf. WASD in Blickrichtung, Leertaste hoch, Strg runter, Umschalt schnell.
var fliegt := false
const FLUG_TEMPO := 16.0
const FLUG_SCHNELL := 5.0

@onready var _kamera_drehpunkt: Node3D = $KameraDrehpunkt
@onready var _koerper: Node3D = $Koerper
@onready var _figur = $Koerper/Figur


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	Dialog.gestartet.connect(_bei_dialogstart)
	Dialog.beendet.connect(_bei_dialogende)
	Spielstand.rang_geaendert.connect(func(_r: int) -> void: _zeige_kordel())
	_zeige_kordel()
	_region = Region.von(self)
	# Nach dem Laden eines Spielstands an die gespeicherte Stelle setzen, nach einer Reise an den Ankunftsort.
	if not Speicher.ausstehender_spieler.is_empty():
		if Speicher.ausstehender_spieler.has("ankunft"):
			_setze_an_ankunft(Speicher.ausstehender_spieler["ankunft"])
		else:
			aus_dict(Speicher.ausstehender_spieler)
		Speicher.ausstehender_spieler = {}
	# Nie unter der Geländeoberfläche beginnen, sonst kann die Figur durchfallen.
	var gelaende := get_tree().get_first_node_in_group("gelaende")
	if gelaende != null:
		var boden: float = gelaende.hoehe_bei(global_position.x, global_position.z)
		if global_position.y < boden + 0.05:
			global_position.y = boden + 0.05
	_sichere_position = global_position
	_startposition = global_position


func _unhandled_input(event: InputEvent) -> void:
	if OS.is_debug_build() and event is InputEventKey and event.pressed and not event.echo \
			and event.physical_keycode == KEY_F11:
		get_viewport().set_input_as_handled()
		schalte_flugmodus(not fliegt)
		return
	if Dialog.aktiv or Spielstand.eingabe_gesperrt:
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_kamera_drehpunkt.rotation.y -= event.relative.x * maus_empfindlichkeit
		_kamera_drehpunkt.rotation.x = clampf(
			_kamera_drehpunkt.rotation.x - event.relative.y * maus_empfindlichkeit,
			deg_to_rad(-89.0 if fliegt else -60.0), deg_to_rad(89.0 if fliegt else 30.0))
	elif event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("interagieren") and ziel != null:
		get_viewport().set_input_as_handled()
		ziel.interagieren(self)
	elif event.is_action_pressed("zeit_vorspulen"):
		Spielzeit.vorspulen(1.0)


## Flugmodus ein- oder ausschalten (Entwicklerwerkzeug, siehe fliegt)
func schalte_flugmodus(an: bool) -> void:
	if not OS.is_debug_build():
		return
	fliegt = an
	$Kollision.disabled = an
	_koerper.visible = not an
	var arm: SpringArm3D = $KameraDrehpunkt/Federarm
	arm.spring_length = 0.0 if an else 4.5
	arm.position.x = 0.0 if an else 0.6
	velocity = Vector3.ZERO
	if not an:
		_kamera_drehpunkt.rotation.x = clampf(_kamera_drehpunkt.rotation.x, deg_to_rad(-60.0), deg_to_rad(30.0))
		# Nicht im Boden landen: auf das Gelände setzen, wenn man darunter ist
		var gelaende := get_tree().get_first_node_in_group("gelaende")
		if gelaende != null:
			var boden: float = gelaende.hoehe_bei(global_position.x, global_position.z)
			global_position.y = maxf(global_position.y, boden + 0.3)
	Spielstand.meldung.emit("Flugmodus an (F11): WASD, Leertaste hoch, Strg runter, Umschalt schnell" if an else "Flugmodus aus")


func _fliege(delta: float) -> void:
	var eingabe := Input.get_vector("links", "rechts", "vor", "zurueck")
	var basis := _kamera_drehpunkt.global_basis
	var richtung := basis.x * eingabe.x + basis.z * eingabe.y
	if Input.is_action_pressed("springen"):
		richtung += Vector3.UP
	if Input.is_action_pressed("schleichen"):
		richtung += Vector3.DOWN
	var tempo := FLUG_TEMPO * (FLUG_SCHNELL if Input.is_action_pressed("rennen") else 1.0)
	global_position += richtung.normalized() * tempo * delta if richtung != Vector3.ZERO else Vector3.ZERO
	velocity = Vector3.ZERO


func _physics_process(delta: float) -> void:
	if fliegt:
		_fliege(delta)
		return
	if not is_on_floor():
		velocity.y -= _schwerkraft * delta

	var eingabe := Vector2.ZERO
	if not Dialog.aktiv and not Spielstand.eingabe_gesperrt:
		eingabe = Input.get_vector("links", "rechts", "vor", "zurueck")
		if Input.is_action_just_pressed("springen") and is_on_floor():
			velocity.y = sprungkraft

	# Bewegung relativ zur Blickrichtung der Kamera.
	var richtung := (Basis(Vector3.UP, _kamera_drehpunkt.rotation.y) * Vector3(eingabe.x, 0.0, eingabe.y)).normalized()
	schleicht = not Dialog.aktiv and not Spielstand.eingabe_gesperrt and Input.is_action_pressed("schleichen")
	_koerper.scale.y = 0.8 if schleicht else 1.0
	var tempo: float = (gehen * 0.45 if schleicht else (rennen if Input.is_action_pressed("rennen") else gehen)) * $Kampf.tempo_faktor() * _boden_tempo(delta)
	if richtung != Vector3.ZERO:
		velocity.x = richtung.x * tempo
		velocity.z = richtung.z * tempo
		if not $Kampf.gezogen:  # mit gezogener Waffe dreht kampf.gd die Figur zur Kamera
			_koerper.rotation.y = lerp_angle(_koerper.rotation.y, atan2(-richtung.x, -richtung.z), 10.0 * delta)
	else:
		velocity.x = move_toward(velocity.x, 0.0, tempo * 10.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, tempo * 10.0 * delta)

	var war_am_boden := is_on_floor()
	var fallen := velocity.y
	move_and_slide()
	_schritte(delta, war_am_boden, fallen)
	_pruefe_grenzen()
	_aktualisiere_ziel()


## Schritte (autoload/klang.gd): Die Figur meldet jeden Fußkontakt aus der Animation (figur.gd, _schritte); hier
## kommen Lautstärke und Untergrund dazu (der Körper, auf dem man steht: Bau, Holz, Gelände nach der Maske). Dazu ein
## Aufsetzen nach einem Sprung oder Fall.
var _unter: Object = null
var _boden_takt := 0.0
var _boden_wert := 1.0
## Schlamm und tiefer Schnee bremsen (EDEN), viermal je Sekunde neu
func _boden_tempo(delta: float) -> float:
	_boden_takt -= delta
	if _boden_takt <= 0.0:
		_boden_takt = 0.25
		var eden := get_node_or_null("/root/Eden")
		var klang := get_node_or_null("/root/Klang")
		if eden != null and klang != null and is_on_floor():
			_boden_wert = eden.boden_faktor(klang.untergrund(_unter if is_instance_valid(_unter) else null, global_position), global_position)
		else:
			_boden_wert = 1.0
	return _boden_wert


func _schritte(_delta: float, war_am_boden: bool, fallen: float) -> void:
	var klang := get_node_or_null("/root/Klang")
	if klang == null:
		return
	for i in get_slide_collision_count():
		var k := get_slide_collision(i)
		if k.get_normal().y > 0.6:
			_unter = k.get_collider()
			break
	if _figur != null and _figur.schritt_untergrund.is_null():
		_figur.schritt_untergrund = func() -> String: return klang.untergrund(_unter if is_instance_valid(_unter) else null, global_position)
	if _figur != null:
		_figur.schritt_laut = -10.0 if schleicht else 0.0
	if is_on_floor() and not war_am_boden and fallen < -4.0:
		klang.schritt(global_position, klang.untergrund(_unter if is_instance_valid(_unter) else null, global_position), 2.0)


func _in_wasserdichtem_bau(p: Vector3) -> bool:
	for bau in get_tree().get_nodes_in_group("wasserdicht"):
		if bau.enthaelt(p):
			return true
	return false


func _pruefe_grenzen() -> void:
	if _region == null:
		return
	var p := global_position
	var r := _region
	var draussen := p.x < r.grenze_min.x or p.z < r.grenze_min.y or p.x > r.grenze_max.x or p.z > r.grenze_max.y
	var unter_wasser := p.y < r.wasserspiegel - 1.0 and not _in_wasserdichtem_bau(p)
	if unter_wasser or draussen:
		global_position = _sichere_position
		velocity = Vector3.ZERO
		Spielstand.meldung.emit(r.grenze_meldung if draussen else r.wasser_meldung)
	elif is_on_floor() and p.y > r.wasserspiegel + 0.3:
		_sichere_position = p


## Stellt die Figur an einen Ankunftsort (Marker3D in der Gruppe "ankunft") und dreht sie in seine Richtung.
func _setze_an_ankunft(name: String) -> void:
	for marke: Node3D in get_tree().get_nodes_in_group("ankunft"):
		if marke.name == name:
			global_position = marke.global_position
			_koerper.rotation.y = marke.global_rotation.y
			_kamera_drehpunkt.rotation = Vector3(deg_to_rad(-10.0), marke.global_rotation.y, 0.0)
			return
	push_warning("Ankunftsort fehlt: " + name)


func als_dict() -> Dictionary:
	return {
		"position": [global_position.x, global_position.y, global_position.z],
		"koerper": _koerper.rotation.y,
		"kamera": [_kamera_drehpunkt.rotation.x, _kamera_drehpunkt.rotation.y],
		"kampf": $Kampf.als_dict(),
	}


## Getroffen von einem Gegner (siehe kampf.gd).
func treffer(schaden: float, quelle: Node3D, art: String = "hieb") -> void:
	$Kampf.treffer(schaden, quelle, art)


## Nach einer schweren Verwundung: zur Heilstube der Region (Ankunftsort "heilstube") oder zum Anfang.
func zur_heilstube() -> void:
	var ziel := _startposition
	for marke: Node3D in get_tree().get_nodes_in_group("ankunft"):
		if marke.name == "heilstube":
			ziel = marke.global_position
	global_position = ziel
	velocity = Vector3.ZERO
	_sichere_position = ziel


func aus_dict(daten: Dictionary) -> void:
	var p: Array = daten.get("position", [])
	if p.size() == 3:
		global_position = Vector3(p[0], p[1], p[2])
	_koerper.rotation.y = daten.get("koerper", 0.0)
	var k: Array = daten.get("kamera", [])
	if k.size() == 2:
		_kamera_drehpunkt.rotation = Vector3(k[0], k[1], 0.0)
	if daten.has("kampf"):
		$Kampf.aus_dict(daten["kampf"])


func _bei_dialogstart(_id: String) -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _bei_dialogende(_id: String) -> void:
	if not get_tree().paused:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _zeige_kordel() -> void:
	var farbe: Variant = KORDELFARBEN.get(Spielstand.kordel_name())
	_figur.kordel_farbe = farbe if farbe != null else Color(0, 0, 0, 0)
	# Ab dem Knappen trägt man die Tracht des Ordens, vorher die eigene Kleidung.
	_figur.rock = Spielstand.rang >= 2
	_figur.tracht = Color(0.14, 0.14, 0.16) if Spielstand.rang >= 2 else Color(0.32, 0.27, 0.21)


## Sucht das nächste ansprechbare Objekt in Reichweite.
## Bewusst über den Abstand statt über einen Area3D-Bereich: Die Physik-Engine Jolt
## (Standard seit Godot 4.6) meldet StaticBody3D in Bereichen nicht.
## Mit NEXUS (autoload/nexus.gd): was die Figur anschaut und sehen kann, sonst das Nächste, das sie sehen kann.
func _aktualisiere_ziel() -> void:
	var naechstes: Node3D = null
	if Nexus.aktiv:
		var blick := -_kamera_drehpunkt.global_basis.z
		naechstes = Nexus.ziel_fuer(self, blick, reichweite)
	else:
		var beste_distanz := reichweite * reichweite
		for kandidat: Node3D in get_tree().get_nodes_in_group("interagierbar"):
			var distanz := global_position.distance_squared_to(kandidat.global_position)
			if distanz < beste_distanz:
				beste_distanz = distanz
				naechstes = kandidat
	if naechstes != ziel:
		ziel = naechstes
		ziel_gewechselt.emit(ziel)
