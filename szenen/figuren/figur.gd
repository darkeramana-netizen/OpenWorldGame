@tool
class_name Figur
extends Node3D
## Ein Mensch: ein animiertes Modell (Quaternius, CC0; modelle/figuren) aus Körper, Kleidung, Haaren und Bart, oder
## (einfach = true, oder wenn die Modelle fehlen) die alte Figur aus einfachen Formen. Ordensleute (rock) tragen die
## Waldläufer-Tracht mit Gugel und Gürtel, alle anderen das Bauerngewand; die Farben kommen aus Tracht, Haut, Haar
## und Kordel. Die Figur misst selbst, wie schnell sie sich bewegt, und wählt danach Stehen, Gehen, Laufen oder
## Rennen; im Stand die Haltung (reden, sitzen, arbeiten, knien, fackel). Gilt für Personen, Spieler und Gegner.
## Füße bei y = 0, Größe etwa 1,8 m, Blick nach -z.

@export var tracht: Color = Color(0.15, 0.15, 0.17):
	set(wert):
		tracht = wert
		_faerben()
@export var haut: Color = Color(0.78, 0.6, 0.48):
	set(wert):
		haut = wert
		_faerben()
@export var haar: Color = Color(0.25, 0.18, 0.12):
	set(wert):
		haar = wert
		_faerben()
## 0 kurz, 1 lang, 2 Kapuze, 3 Hut, 4 Glatze
@export_range(0, 4) var frisur: int = 0:
	set(wert):
		frisur = wert
		if is_inside_tree():
			_plane_bau()
## Langer Rock über den Beinen (Ordenstracht, Gewand)
@export var rock: bool = true:
	set(wert):
		rock = wert
		if is_inside_tree():
			_plane_bau()
@export var kordel_farbe: Color = Color(0, 0, 0, 0):
	set(wert):
		kordel_farbe = wert
		_faerben()
## Breite (Schultern, Hüfte) und Größe als Faktoren
@export var breite: float = 1.0
@export var groesse: float = 1.0
## Alte Figur aus einfachen Formen statt des Modells (z. B. die Strohpuppe)
@export var einfach: bool = false:
	set(wert):
		einfach = wert
		if is_inside_tree():
			_plane_bau()
## -1: aus dem Namen (merkmale_aus), 0 Mann, 1 Frau
@export_range(-1, 1) var weiblich: int = -1:
	set(wert):
		weiblich = wert
		if is_inside_tree():
			_plane_bau()
## Haltung im Stand: "" stehen, "reden", "sitzen", "arbeiten", "knien", "fackel", "schwert"
@export var haltung: String = "":
	set(wert):
		if wert == haltung:
			return
		haltung = wert
		if _modell != null:
			_setze_handding()
@export var bart: bool = false
## Beruf für Kleidung und Zubehör: "schmied", "koch", "magd", "wache", "ritter", "geistlich", "fischer", "knecht",
## "haendler", "kind" oder "" (dann nach dem Namen gemischt)
@export var beruf: String = "":
	set(wert):
		beruf = wert
		if is_inside_tree():
			_plane_bau()

const MODELLE := "res://modelle/figuren/"
## Farben für Hosen und Schuhe (Hemd und Rock kommen aus der Tracht)
const HOSEN := [Color(0.3, 0.25, 0.2), Color(0.22, 0.22, 0.24), Color(0.38, 0.3, 0.2), Color(0.25, 0.28, 0.22),
	Color(0.42, 0.36, 0.3), Color(0.2, 0.17, 0.14)]
## Wollstrümpfe der Frauen unter dem Rock: dunkelgrau, ungefärbt grau, gedecktes Blau, braun
const STRUEMPFE := [Color(0.22, 0.21, 0.2), Color(0.4, 0.38, 0.34), Color(0.2, 0.22, 0.28), Color(0.3, 0.25, 0.2)]
const SCHUHE := [Color(0.22, 0.15, 0.1), Color(0.15, 0.11, 0.08), Color(0.3, 0.2, 0.12)]
## Schleifen-Animationen (die Bibliothek setzt sie beim Import nicht alle auf Wiederholen)
const SCHLEIFEN := ["Idle", "Idle_Talking", "Idle_Torch", "Walk", "Walk_Formal", "Jog_Fwd", "Sprint", "Sitting_Idle",
	"Sitting_Talking", "Crouch_Idle", "Crouch_Fwd", "Sword_Idle", "Fixing_Kneeling", "Swim_Idle", "Swim_Fwd", "Push",
	"Driving", "Dance", "Spell_Simple_Idle", "Pistol_Idle", "Idle_Ruecken", "Idle_Verschraenkt", "Idle_Hueften",
	"Idle_Alt", "Idle_Muede", "Idle_Moench", "Walk_Schwer", "Walk_Stolz", "Walk_Ruecken", "Walk_Verschraenkt",
	"Walk_Moench"]
## Gangarten (PERSONA Stufe 3): Wer im Stehen die Hände hält, hält sie auch beim Gehen; dazu schwerer und stolzer
## Gang nach Körperbau und Beruf (gangart()). PULSE formt jeden Gang je Person weiter (PulseGangbild).
const GANG_FAMILIEN := {"ruecken": "Walk_Ruecken", "verschraenkt": "Walk_Verschraenkt", "moench": "Walk_Moench"}
const GAENGE := ["Walk", "Walk_Schwer", "Walk_Stolz", "Walk_Ruecken", "Walk_Verschraenkt", "Walk_Moench"]
## Stehhaltungen (PERSONA, aus 100STYLE, werkzeuge/bewegungen_uebernehmen.py) in Familien je Haltung der Arme. Jede
## Figur hat eine Familie, fest aus dem Namen (stehfamilie()). Die Aufnahmen stehen auf beiden Beinen; das Gewicht
## auf ein Standbein legt PULSE zur Laufzeit (PulseStand, _stand_steuern), je Person verschieden (Bewegungsprofil),
## mit echtem Umsetzen des Spielbeinfußes.
const STEHFAMILIEN := {"locker": "Idle", "ruecken": "Idle_Ruecken", "verschraenkt": "Idle_Verschraenkt",
	"hueften": "Idle_Hueften", "alt": "Idle_Alt", "muede": "Idle_Muede", "moench": "Idle_Moench", "fest": "Idle"}
const STEHHALTUNGEN := ["Idle", "Idle_Ruecken", "Idle_Verschraenkt", "Idle_Hueften", "Idle_Alt", "Idle_Muede",
	"Idle_Moench"]
const STAND_UEBERGANG := 0.8     # Sekunden Überblendung zwischen Stehhaltungen
## Haltungen, in denen die Figur steht und das Gewicht verlagert (die übrigen sitzen, knien, arbeiten); in den
## genannten halten die Arme etwas
const STAND_HALTUNGEN := {"": false, "reden": true, "fackel": true, "schwert": true}
const HALTUNGEN := {"": "Idle", "reden": "Idle_Talking", "sitzen": "Sitting_Idle", "sitzend_reden": "Sitting_Talking",
	"arbeiten": "Interact",
	"knien": "Crouch_Idle", "fackel": "Idle_Torch", "schwert": "Sword_Idle"}

static var _szenen := {}
static var _bibliothek: AnimationLibrary
## Eigentempo der Gangarten in m/s (bewegungen.json): Gehen, Joggen, Rennen spielen mit Tempo / Eigentempo
static var _eigentempo := {"Walk": 1.45, "Jog_Fwd": 3.4, "Sprint": 6.0}
static var _bibliothek_mensch: AnimationLibrary
## Realistische Menschen aus MakeHuman (modelle/figuren/menschen, gebaut mit werkzeuge/mensch_bauen.py) statt der
## Quaternius-Körper, seit 26.11.2026 Standard (docs/grafik-richtung.md). Die alten Figuren zum Vergleich: Umgebungs-
## variable FIGUREN_REALISTISCH=0 (oder Projekteinstellung sorrowland/figuren_realistisch = false).
static var realistisch: bool = _realistisch_schalter()
static func _realistisch_schalter() -> bool:
	var e := OS.get_environment("FIGUREN_REALISTISCH")
	if e != "":
		return e != "0"
	return bool(ProjectSettings.get_setting("sorrowland/figuren_realistisch", true))
const MENSCHEN := "res://modelle/figuren/menschen/"
const HALTUNG := preload("res://szenen/figuren/haltung.gd")
## Vorrat (werkzeuge/menschen_vorrat.py): nach Geschlecht, Berufe mit eigener Kleidung aus Stoff
const MENSCHEN_MAENNER := ["mann_1", "mann_2", "mann_3", "mann_4", "mann_5", "mann_6"]
const MENSCHEN_FRAUEN := ["frau_1", "frau_2", "frau_3", "frau_4", "frau_5"]
## Körper mit Berufskleidung aus Stoff (Schürze, Lederschürze, Wappenrock mit Kettenhemd, Kutte): Beruf → [Männer, Frauen]
const MENSCHEN_BERUF := {"schmied": [["schmied"], []], "zeugwart": [["schmied"], []],
	"magd": [[], ["magd"]], "koch": [["koch"], ["magd"]], "wache": [["wache_1", "wache_2"], ["wache_frau"]],
	"ritter": [["wache_1", "wache_2"], ["wache_frau"]], "geistlich": [["moench"], []]}
var _stoff_ueber := false
var _wartet_auf_koerper := false   # realistischer Körper lädt noch im Hintergrund     # die Berufskleidung ist schon im Körper (Stoff), keine starren Platten anhängen
static var _modell_mats := {}
static var _koepfe := {}
var _anim: AnimationPlayer
## Füße, Becken und Neigung über PULSE (nah; PULSE_NAH)
var _pulse: SkeletonModifier3D = null
const PULSE_NAH := 25.0
var _modell: Node3D
var _name_text := ""
var _bau_geplant := false
var _einmal := ""        # laufende einmalige Animation (aktion)
var _gehalten: Array[Node3D] = []   # Waffen in der rechten Hand (halte)
var _blick: LookAtModifier3D
var _stehen := ""          # gewählte Stehhaltung (stehhaltung())
## Standbein zur Laufzeit (PulseStand, Engine-Modul PULSE) und das Bewegungsprofil der Person (Bewegungsprofil)
var _stand: SkeletonModifier3D = null
var _regung: SkeletonModifier3D = null
var _regung_art := ""
var _bewegung := {}
var _stand_uhr := -1.0     # Sekunden bis zum nächsten Gewichtswechsel
var _stand_zufall: RandomNumberGenerator
var _stand_arme := -1      # zuletzt an PulseStand gegebener Zustand der Arme (1 frei, 0 gehalten)
const STAND_NAH := 50.0    # bis hier verlagern die Leute sichtbar das Gewicht
## Eigener Gang (PulseGangbild, Engine-Modul PULSE): vor allen anderen Schichten
var _gangbild: SkeletonModifier3D = null
var _gangbild_clip := ""   # Gang, dessen Mittel das Gangbild gerade hat
static var _gang_mittel := {}   # Gang → Mittel der Drehungen (PulseGangbild.mittel_aus), einmal je Gang
var _alter_jahre := 38.0   # aus den Reglern der Person (persona_werte)
var _blickziel: Marker3D
var _anim_rest := 0.0      # noch nicht abgespielte Zeit (Animation in der Ferne seltener)
var _anim_takt := 0
var _stoff: SpringBoneSimulator3D     # schwingender Rock (realistische Menschen), nah aktiv
var _stoff_echt: Array = []           # echte Stoffe (Klasse Stoff aus dem Modul sorrowland), ganz nah statt Federknochen
var _stoff_nah := false
var _stoff_skelett: Skeleton3D        # echter Stoff wird erst eingerichtet, wenn die Figur das erste Mal nah kommt
static var _stoff_einrichtungen := {"bild": -1, "anzahl": 0}
static var _stoff_gewaermt := {}      # Modellpfade, deren Stoff schon einmal eingerichtet wurde
const STOFF_EINRICHTEN_JE_BILD := 2
const STOFF_NAH := 12.0               # bis hier echter Stoff (Rückweg mit 2 m Spielraum)

const HUEFTE := 0.93
const SCHULTER := 1.43
## Sichtweiten (Phase 1, docs/03-messgrundlage.md): Körper und Kleidung blenden bis SICHT_GROSS aus, kleine Teile
## (kürzer als KLEIN: Augen, Brauen, Gürtel, Armschienen, Hüte, Dinge in der Hand) schon bis SICHT_KLEIN und werfen
## keinen Schatten. Die Animation läuft nah jedes Bild, weiter weg seltener (ANIM_STUFEN: bis Abstand → jedes n-te
## Bild), außerhalb der Sichtweite gar nicht.
const SICHT_GROSS := 130.0
const SICHT_KLEIN := 35.0
const SICHT_FERN := 20.0     # realistische Menschen: ab hier die vereinfachte Fassung
const SICHT_RAND := 10.0
const KLEIN := 0.35
const ANIM_STUFEN := [[25.0, 1], [60.0, 2], [SICHT_GROSS, 4]]

var _teile := {}
var _phase: float = 0.0
var _gang: float = 0.0
var _letzte := Vector3.INF
var _atem: float = 0.0
static var _materialien := {}


func _ready() -> void:
	_plane_bau(true)


## Mehrere Eigenschaften ändern sich oft nacheinander (merkmale_aus, Tracht, Rock): einmal am Ende neu bauen.
## Der erste Bau (aus _ready) kommt in eine Warteschlange, die je Bild nur BAU_JE_BILD_US abarbeitet, die nächsten
## Figuren zuerst: Beim Laden einer Region sind es über hundert Figuren, alle in einem Bild gäbe einen Hänger
## (Phase 1, Punkt 2, docs/03-messgrundlage.md).
func _plane_bau(erstbau := false) -> void:
	if _bau_geplant:
		return
	_bau_geplant = true
	if erstbau and not Engine.is_editor_hint() and is_inside_tree():
		_warteschlange.append(self)
		if not get_tree().process_frame.is_connected(_bau_schritt):
			get_tree().process_frame.connect(_bau_schritt)
	else:
		_baue.call_deferred()


const BAU_JE_BILD_US := 4000
## Budget je Bild, solange der Ladevorhang steht (autoload/ladevorhang.gd): Man sieht nichts, ein langsames Bild stört
## nicht. Mit 4 ms entstand dort nur eine Figur je Bild (ein Bau kostet 20–150 ms), und jedes Bild trug dazu die
## Grundlast der Welt; in Drachenstein (198 Figuren, 9,5 s Bauzeit) lief die Warteschlange so über MAX_S hinaus.
const BAU_JE_BILD_VORHANG_US := 250000
static var hinter_vorhang := false
static var _warteschlange: Array = []   # Figuren (Node3D) mit geplantem ersten Bau


static func _bau_schritt() -> void:
	var baum := Engine.get_main_loop() as SceneTree
	var start := Time.get_ticks_usec()
	# ohne Typ: gelöschte Figuren ließen sich sonst nicht einmal übergeben
	_warteschlange = _warteschlange.filter(func(f: Variant) -> bool: return is_instance_valid(f) and f._bau_geplant)
	var kamera := baum.root.get_viewport().get_camera_3d()
	if kamera != null and _warteschlange.size() > 1:
		var k := kamera.global_position
		_warteschlange.sort_custom(func(a: Node3D, b: Node3D) -> bool:
			return a.global_position.distance_squared_to(k) < b.global_position.distance_squared_to(k))
	# mindestens eine je Bild, dann bis das Zeitbudget aufgebraucht ist
	while not _warteschlange.is_empty():
		var f = _warteschlange.pop_front()
		if is_instance_valid(f) and f._bau_geplant:
			f._baue()
		if Time.get_ticks_usec() - start > (BAU_JE_BILD_VORHANG_US if hinter_vorhang else BAU_JE_BILD_US):
			break
	if _warteschlange.is_empty() and baum.process_frame.is_connected(_bau_schritt):
		baum.process_frame.disconnect(_bau_schritt)


func _baue() -> void:
	_bau_geplant = false
	# gehaltene Waffen retten, bevor das alte Modell verschwindet
	for w in _gehalten:
		if is_instance_valid(w) and w.get_parent() != self:
			w.get_parent().remove_child(w)
			add_child(w)
	for k in get_children():
		if k.has_meta("figur_teil"):
			k.free()
	_teile.clear()
	_modell = null
	_anim = null
	_pulse = null
	_stand = null
	_gangbild = null
	_blick = null
	_stoff = null
	_stoff_echt = []
	_stoff_nah = false
	_stoff_skelett = null
	_karten_skelett = null
	_karten_haar = null
	_karten_mat = null
	_karten_nah = false
	if not einfach and not Engine.is_editor_hint() and _baue_modell():
		if _wartet_auf_koerper:
			return
		_faerben()
		_sichtweiten()
		return
	_baue_einfach()
	_sichtweiten()


## Erzeugt die Figur aus Formen. Aufbau: Glieder hängen an Gelenk-Knoten (Hüfte, Knie, Schulter, Ellbogen).
func _baue_einfach() -> void:
	scale = Vector3(breite, groesse, breite)
	var b := 1.0
	# Beine: Hüftgelenk → Oberschenkel, Kniegelenk → Unterschenkel, Stiefel
	for seite in [-1, 1]:
		var huefte := _gelenk("Huefte%d" % seite, self, Vector3(0.1 * seite, HUEFTE, 0))
		_glied(huefte, "hose", Vector3(0, -0.22, 0), _kapsel(0.085, 0.5))
		var knie := _gelenk("Knie%d" % seite, huefte, Vector3(0, -0.44, 0))
		_glied(knie, "hose", Vector3(0, -0.2, 0), _kapsel(0.07, 0.44))
		_glied(knie, "stiefel", Vector3(0, -0.36, 0), _kapsel(0.075, 0.24))
		_glied(knie, "stiefel", Vector3(0, -0.46, -0.06), _quader(Vector3(0.11, 0.07, 0.24)))
		_teile["huefte%d" % seite] = huefte
		_teile["knie%d" % seite] = knie
	# Rumpf, Gürtel, Rock
	var rumpf := _gelenk("Rumpf", self, Vector3(0, HUEFTE, 0))
	_teile["rumpf"] = rumpf
	_glied(rumpf, "tracht", Vector3(0, 0.28, 0), _rumpfform())
	_glied(rumpf, "guertel", Vector3(0, 0.05, 0), _zylinder(0.17, 0.17, 0.07))
	if rock:
		_glied(rumpf, "tracht", Vector3(0, -0.22, 0), _zylinder(0.18, 0.29, 0.5))
	# Kordel am Kragen (Rangabzeichen)
	_glied(rumpf, "kordel", Vector3(0, 0.5, -0.02), _zylinder(0.11, 0.13, 0.035))
	# Hals und Kopf
	var kopf := _gelenk("Kopf", rumpf, Vector3(0, SCHULTER - HUEFTE + 0.07, 0))
	_teile["kopf"] = kopf
	_glied(kopf, "haut", Vector3(0, 0.03, 0), _zylinder(0.05, 0.055, 0.1))
	_glied(kopf, "haut", Vector3(0, 0.17, 0), _kugel(0.105, 0.24))
	_glied(kopf, "haut", Vector3(0, 0.16, -0.1), _quader(Vector3(0.03, 0.05, 0.04)))   # Nase: zeigt, wohin sie schaut
	match frisur:
		0:
			_glied(kopf, "haar", Vector3(0, 0.22, 0.015), _kugel(0.112, 0.17))
		1:
			_glied(kopf, "haar", Vector3(0, 0.21, 0.02), _kugel(0.114, 0.2))
			_glied(kopf, "haar", Vector3(0, 0.08, 0.07), _quader(Vector3(0.2, 0.26, 0.07)))
		2:
			_glied(kopf, "tracht", Vector3(0, 0.19, 0.02), _kugel(0.13, 0.3))
			_glied(kopf, "tracht", Vector3(0, 0.06, 0.06), _zylinder(0.12, 0.17, 0.14))
		3:
			_glied(kopf, "haar", Vector3(0, 0.22, 0.015), _kugel(0.112, 0.17))
			_glied(kopf, "hut", Vector3(0, 0.28, 0), _zylinder(0.2, 0.2, 0.025))
			_glied(kopf, "hut", Vector3(0, 0.33, 0), _zylinder(0.1, 0.11, 0.1))
	# Arme: Schulter → Oberarm, Ellbogen → Unterarm, Hand
	for seite in [-1, 1]:
		var schulter := _gelenk("Schulter%d" % seite, rumpf, Vector3(0.21 * seite, SCHULTER - HUEFTE, 0))
		_glied(schulter, "tracht", Vector3(0, -0.14, 0), _kapsel(0.06, 0.32))
		var ellbogen := _gelenk("Ellbogen%d" % seite, schulter, Vector3(0, -0.28, 0))
		_glied(ellbogen, "tracht", Vector3(0, -0.12, 0), _kapsel(0.05, 0.28))
		_glied(ellbogen, "haut", Vector3(0, -0.28, 0), _kugel(0.045, 0.1))
		_teile["schulter%d" % seite] = schulter
		_teile["ellbogen%d" % seite] = ellbogen
	_faerben()


func _process(delta: float) -> void:
	if Engine.is_editor_hint() or (_teile.is_empty() and _anim == null):
		return
	# Eigene Geschwindigkeit über dem Boden messen: nur wenn sich die Lage geändert hat, über die Zeit seit der letzten
	# Änderung. Wer im Physiktakt bewegt wird (die Spielfigur, 60 je Sekunde), steht bei mehr Bildern je Sekunde in
	# manchen Bildern still; sonst sprang das Tempo zwischen 0 und dem Doppelten, die Animation wechselte an der Grenze
	# zum Sprint ständig und die Figur glitt (Rückmeldung 26.11.2026).
	var p := global_position
	_mess_zeit += delta
	if _letzte == Vector3.INF:
		_letzte = p
		_mess_zeit = 0.0
	elif p != _letzte:
		_tempo = Vector2(p.x - _letzte.x, p.z - _letzte.z).length() / maxf(_mess_zeit, 0.001)
		_letzte = p
		_mess_zeit = 0.0
		if _tempo > 12.0:
			_tempo = 0.0   # gesprungen (Laden, Reise): nicht gehen
	elif _mess_zeit > 0.12:
		_tempo = 0.0
	var tempo := _tempo
	if _anim != null:
		_bewege_modell(delta, tempo)
		_spiele_animation(delta)
		_schritte(delta, tempo)
		return
	_gang = lerpf(_gang, clampf(tempo / 1.6, 0.0, 1.6), clampf(delta * 8.0, 0.0, 1.0))
	_phase = fmod(_phase + delta * (2.2 + tempo * 2.4) * minf(_gang * 4.0, 1.0), TAU)
	_atem += delta
	var schwung := sin(_phase) * 0.55 * minf(_gang, 1.3)
	var beuge := maxf(0.0, -cos(_phase)) * 0.7 * minf(_gang, 1.3)
	var beuge2 := maxf(0.0, cos(_phase)) * 0.7 * minf(_gang, 1.3)
	_teile["huefte-1"].rotation.x = schwung
	_teile["huefte1"].rotation.x = -schwung
	_teile["knie-1"].rotation.x = -beuge
	_teile["knie1"].rotation.x = -beuge2
	_teile["schulter-1"].rotation.x = -schwung * 0.8
	_teile["schulter1"].rotation.x = schwung * 0.8
	_teile["schulter-1"].rotation.z = -0.08
	_teile["schulter1"].rotation.z = 0.08
	_teile["ellbogen-1"].rotation.x = 0.25 + maxf(0.0, schwung) * 0.4
	_teile["ellbogen1"].rotation.x = 0.25 + maxf(0.0, -schwung) * 0.4
	# Auf und ab beim Gehen, Atmen im Stand
	_teile["rumpf"].position.y = HUEFTE + absf(cos(_phase)) * 0.03 * minf(_gang, 1.0)
	_teile["rumpf"].rotation.x = 0.05 * minf(_gang, 1.0)
	_teile["kopf"].rotation.x = sin(_atem * 1.1) * 0.02


# ---------- Bausteine ----------

func _gelenk(name_: String, eltern: Node3D, ort: Vector3) -> Node3D:
	var g := Node3D.new()
	g.name = name_
	g.position = ort
	g.set_meta("figur_teil", true)
	eltern.add_child(g)
	return g


func _glied(eltern: Node3D, stoff: String, ort: Vector3, mesh: Mesh) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.position = ort
	m.set_meta("stoff", stoff)
	m.set_meta("figur_teil", true)
	eltern.add_child(m)
	return m


func _kapsel(r: float, h: float) -> CapsuleMesh:
	var m := CapsuleMesh.new()
	m.radius = r
	m.height = h
	m.radial_segments = 10
	m.rings = 3
	return m


func _kugel(r: float, h: float) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = r
	m.height = h
	m.radial_segments = 14
	m.rings = 8
	return m


func _zylinder(oben: float, unten: float, h: float) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.top_radius = oben
	m.bottom_radius = unten
	m.height = h
	m.radial_segments = 12
	m.rings = 1
	return m


func _quader(groesse_: Vector3) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = groesse_
	return m


## Rumpf: oben breiter (Schultern), unten schmaler, vorn und hinten flacher
func _rumpfform() -> Mesh:
	var m := CylinderMesh.new()
	m.top_radius = 0.2
	m.bottom_radius = 0.16
	m.height = 0.56
	m.radial_segments = 12
	m.rings = 2
	return m


# ---------- Farben ----------

func _faerben() -> void:
	if not is_inside_tree():
		return
	if _modell != null:
		_faerbe_modell()
		return
	var farben := {
		"tracht": tracht,
		"hose": tracht.darkened(0.35) if rock else tracht.darkened(0.15),
		"stiefel": Color(0.13, 0.1, 0.08),
		"guertel": Color(0.22, 0.15, 0.09),
		"haut": haut,
		"haar": haar,
		"hut": tracht.darkened(0.3),
		"kordel": kordel_farbe,
	}
	for m in find_children("*", "MeshInstance3D", true, false):
		if not m.has_meta("stoff"):
			continue
		var stoff: String = m.get_meta("stoff")
		var farbe: Color = farben.get(stoff, tracht)
		if stoff == "kordel":
			m.visible = farbe.a > 0.0
		m.material_override = _material(farbe, stoff)


static func _material(farbe: Color, stoff: String) -> StandardMaterial3D:
	var schluessel := "%s|%s" % [farbe.to_html(), stoff]
	if _materialien.has(schluessel):
		return _materialien[schluessel]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(farbe, 1.0)
	m.roughness = 0.55 if stoff == "haut" else (0.4 if stoff in ["stiefel", "guertel"] else 0.9)
	if stoff == "eisen":
		# geschmiedetes Eisen: Hammerschlag und Gebrauchsspuren aus der Metalltextur, matt mit hellen Kanten statt
		# glattem Chrom (dreiplanar im Raum des Teils, wandert also mit)
		# die Farbtextur ist rostig; gepflegtes Eisen der Wachen bekommt nur Rauheit und Relief daraus, die Farbe ist
		# Stahlgrau
		m.albedo_color = Color(farbe.r * 0.8, farbe.g * 0.8, farbe.b * 0.82)
		m.metallic = 0.85
		m.roughness = 1.0
		m.roughness_texture = load("res://texturen/metall_rau.jpg")
		m.normal_enabled = true
		m.normal_texture = load("res://texturen/metall_normal.jpg")
		m.normal_scale = 0.8
		m.uv1_triplanar = true
		m.uv1_scale = Vector3(5, 5, 5)
	if stoff == "glut":
		m.emission_enabled = true
		m.emission = Color(1.0, 0.55, 0.2)
		m.emission_energy_multiplier = 3.0
	# Kopfbedeckungen als Drehkörper (_drehkoerper: Texturkoordinaten in Einheiten von 12 cm): Strohgeflecht, Filz,
	# Leinen der Kittel; die Farbe kommt weiter aus farbe (Stroh, Tracht, Leinen)
	if stoff in ["stroh", "hut", "leinen", "kopftuch"]:
		var tex: String = {"stroh": "res://modelle/figuren/menschen/stoffe/geflecht_", "hut": "res://modelle/figuren/menschen/stoffe/filz_"}.get(stoff,
			"res://modelle/figuren/menschen/stoffe/kittel_")
		var hell := {"stroh": 1.6, "hut": 1.25, "leinen": 1.15, "kopftuch": 1.1}[stoff] as float
		m.albedo_texture = load(tex + "farbe.jpg")
		m.albedo_color = Color(clampf(farbe.r * hell, 0, 1), clampf(farbe.g * hell, 0, 1), clampf(farbe.b * hell, 0, 1))
		if stoff == "stroh":
			m.albedo_color = Color(1.0, 0.95, 0.82)      # das Geflecht hat seine Strohfarbe selbst
		m.normal_enabled = true
		m.normal_texture = load(tex + "normal.jpg")
		m.normal_scale = 1.0
		m.roughness_texture = load(tex + "rau.jpg")
		# die Rauheit steht im Grünkanal (kittel_rau.jpg hat Rot und Blau fast 0); mit dem Rotkanal (Vorgabe)
		# glänzten Haube, Kopftuch und Mütze wie Gummi (X4d, "Schwimmhaube")
		m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		m.roughness = 1.0
		m.uv1_scale = Vector3.ONE * (0.6 if stoff == "stroh" else 0.45)
		m.rim_enabled = stoff != "stroh"
		m.rim = 0.3
		m.rim_tint = 0.7
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		_materialien[schluessel] = m
		return m
	if stoff in ["tracht", "hose"]:
		# Gewebestruktur nur als Normalenkarte, die Farbe kommt aus der Tracht
		m.normal_enabled = true
		m.normal_texture = load("res://texturen/stoff_normal.jpg")
		m.normal_scale = 0.6
		m.uv1_triplanar = true
		m.uv1_scale = Vector3(6, 6, 6)
	_materialien[schluessel] = m
	return m


## Zufällige, aber feste Merkmale aus einem Text (z. B. dem Namen): Haut, Haar, Frisur.
func merkmale_aus(text: String) -> void:
	var h := absi(hash(text))
	var haeute := [Color(0.86, 0.68, 0.55), Color(0.78, 0.6, 0.48), Color(0.68, 0.5, 0.38), Color(0.55, 0.4, 0.3), Color(0.9, 0.74, 0.62)]
	var haare := [Color(0.2, 0.14, 0.09), Color(0.35, 0.24, 0.14), Color(0.55, 0.4, 0.22), Color(0.12, 0.1, 0.09), Color(0.6, 0.55, 0.5), Color(0.5, 0.25, 0.12)]
	_name_text = text
	bart = (h / 13) % 3 == 0
	haut = haeute[h % haeute.size()]
	haar = haare[(h / 7) % haare.size()]
	frisur = [0, 0, 1, 1, 3, 4][(h / 31) % 6]
	breite = 0.92 + ((h / 101) % 17) / 100.0
	groesse = 0.94 + ((h / 211) % 11) / 100.0
	scale = Vector3(breite, groesse, breite)


# ---------- Modell (Quaternius, CC0) ----------

static func _szene(pfad: String) -> PackedScene:
	if not _szenen.has(pfad):
		_szenen[pfad] = load(pfad) if ResourceLoader.exists(pfad) else null
	return _szenen[pfad]


## Ruhelagen des Skeletts, für das die Aufnahmen gemacht sind (Quaternius, animationen.glb), für PulseUebertragung
static var _quelle_ruhe := {}
## Übertragung auf die Körper der Leute (PULSE, PulseUebertragung; Rückmeldung 13.12.2026, Oberkörper vorgebeugt):
## Rumpf, Hals und Kopf folgen ihrer eigenen Ruhelage, Beine und Schlüsselbeine behalten die Weltdrehung der Aufnahme.
const UEBERTRAGUNG_RUHE := ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"]
const UEBERTRAGUNG_WELT := ["thigh_l", "thigh_r", "clavicle_l", "clavicle_r"]
## Aufrichtung (Grad um die Querachse, + nach vorn) je Knochen. Seit die Ruhelage des Skeletts den Versatz der
## Bindung hat (PERSONA, Rückmeldung 13.12.2026: Hals und Kopf waren gegen die Brust verschoben, Nacken eingekerbt,
## Rücken eingedellt), steht der Rumpf in seiner Ruhelage gerade wie der MakeHuman-Körper; keine Aufrichtung nötig.
const UEBERTRAGUNG_AUFRICHTEN := {}
static func _animationen() -> AnimationLibrary:
	if _bibliothek == null:
		var s := _szene(MODELLE + "animationen.glb")
		if s == null:
			return null
		var i := s.instantiate()
		var ap: AnimationPlayer = i.get_node("AnimationPlayer")
		_bibliothek = ap.get_animation_library("")
		var q := i.find_children("*", "Skeleton3D", true, false)
		if not q.is_empty() and ClassDB.class_exists("PulseUebertragung"):
			_quelle_ruhe = ClassDB.class_call_static("PulseUebertragung", "ruhelagen", q[0])
		i.free()
		# Motion-Capture-Bewegungen (werkzeuge/bewegungen_uebernehmen.py) ersetzen gleichnamige Quaternius-Animationen
		var b := _szene(MODELLE + "bewegungen.glb")
		if b != null:
			var bi := b.instantiate()
			var bib: AnimationLibrary = (bi.get_node("AnimationPlayer") as AnimationPlayer).get_animation_library("")
			for n in bib.get_animation_list():
				if _bibliothek.has_animation(n):
					_bibliothek.remove_animation(n)
				_bibliothek.add_animation(n, bib.get_animation(n))
			bi.free()
			var info: Variant = JSON.parse_string(FileAccess.get_file_as_string(MODELLE + "bewegungen.json"))
			if info is Dictionary:
				for n: String in info:
					if float(info[n].get("tempo", 0.0)) > 0.1:
						_eigentempo[n] = float(info[n]["tempo"])
		for n in _bibliothek.get_animation_list():
			_bibliothek.get_animation(n).loop_mode = Animation.LOOP_LINEAR if n in SCHLEIFEN else Animation.LOOP_NONE
	return _bibliothek


## Ob die Figur eine Frau ist: ausdrücklich gesetzt oder aus dem Vornamen geraten (Endung -a, -e, -i, -ke,
## oder ein Titel auf -in wie Ritterin, Händlerin).
func ist_weiblich() -> bool:
	if weiblich >= 0:
		return weiblich == 1
	var worte := _name_text.split(" ", false)
	if worte.is_empty():
		return false
	if worte[0].ends_with("in") and worte.size() > 1:
		return true
	var vorname: String = worte[-2] if worte.size() >= 2 else worte[0]
	vorname = vorname.to_lower()
	if vorname in ["uwe", "ove", "ole", "kalle", "jorin", "benedikt", "arne", "uwe", "jesse", "mike"]:
		return false
	return vorname.ends_with("a") or vorname.ends_with("e") or vorname.ends_with("i") or vorname.ends_with("ke")


## Hängt die Meshes einer glTF-Szene an das Skelett der Figur (gleiche Knochen); filter: nur Meshes mit diesem
## Namensteil, ohne: alle außer denen mit diesem Namensteil.
func _haenge_an(skelett: Skeleton3D, pfad: String, filter := "", ohne := "") -> void:
	var s := _szene(pfad)
	if s == null:
		return
	var i := s.instantiate()
	for m: MeshInstance3D in i.find_children("*", "MeshInstance3D", true, false):
		if filter != "" and not filter in String(m.name):
			continue
		if ohne != "" and ohne in String(m.name):
			continue
		m.owner = null
		m.get_parent().remove_child(m)
		skelett.add_child(m)
		m.skeleton = NodePath("..")
	i.free()


func _baue_modell() -> bool:
	var w := ist_weiblich()
	# Kinder (9 bis 13 Jahre) baut Persona mit Kinderkörper in natürlicher Größe (T1); die Fertigmodelle aus
	# modelle/figuren/menschen haben keine Kinder, dort bleibt es beim verkleinerten Quaternius-Körper
	if realistisch and (beruf != "kind" or _persona_an()):
		return _baue_mensch(w)
	var koerper_szene := _szene(MODELLE + ("Superhero_Female_FullBody.gltf" if w else "Superhero_Male_FullBody.gltf"))
	var bib := _animationen()
	if koerper_szene == null or bib == null:
		return false
	_modell = koerper_szene.instantiate()
	_modell.name = "Modell"
	_modell.set_meta("figur_teil", true)
	_modell.rotation.y = PI          # die Modelle blicken nach +z, die Figur nach -z
	if beruf == "kind":
		_modell.scale = Vector3.ONE * 0.7   # Erwachsenenkörper verkleinert (ohne Persona)
	add_child(_modell)
	var skelett: Skeleton3D = _modell.get_node("Armature/Skeleton3D")
	for m: MeshInstance3D in skelett.find_children("*", "MeshInstance3D", false, false):
		if m.name.begins_with("SuperHero") or m.name.begins_with("Superhero") or m.name.begins_with("Sphere"):
			m.mesh = _nur_kopf(m.mesh, m.skin, skelett)   # der Rumpf steckt in der Kleidung
	var g := "Female_" if w else "Male_"
	if rock:
		_haenge_an(skelett, MODELLE + g + "Ranger.gltf", "", "" if frisur == 2 else "Hood")
	else:
		_haenge_an(skelett, MODELLE + g + "Peasant.gltf")
		if frisur == 2:
			_haenge_an(skelett, MODELLE + g + "Ranger.gltf", "Hood")
	# Haare unter der Gugel weglassen; die Glatze hat keine
	var haare := ""
	var bedeckt := _kopfbedeckung(w) != ""
	match (4 if bedeckt and frisur == 1 else frisur):
		0: haare = "Hair_Buns" if w else "Hair_SimpleParted"
		1: haare = "Hair_Long"
		3: haare = "Hair_BuzzedFemale" if w else "Hair_Buzzed"
	if haare != "":
		_haenge_an(skelett, MODELLE + "haare/" + haare + ".gltf")
	if bart and not w:
		_haenge_an(skelett, MODELLE + "haare/Hair_Beard.gltf")
	if frisur == 3 and beruf in ["", "haendler"]:
		_hut(skelett)
	_zubehoer(skelett, w)
	_blick_einrichten(skelett)
	_setze_handding()
	_halte_alle()
	_anim = AnimationPlayer.new()
	_anim.name = "Anim"
	_modell.add_child(_anim)
	_anim.add_animation_library("", bib)
	_anim.playback_default_blend_time = 0.25
	_anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL   # siehe _spiele_animation
	_anim_takt = absi(hash(_name_text + str(get_instance_id()))) % 4                    # nicht alle im selben Bild
	_anim.play(_ruhe_animation())
	_anim.seek(fmod(absf(float(hash(_name_text))) * 0.001, 2.0), true)   # nicht alle im Gleichschritt
	return true


## Realistischer Mensch (Prototyp): fertiger Körper mit Kleidung aus modelle/figuren/menschen, am selben Skelett wie
## die Quaternius-Figuren; Hut, Zubehör, Blick und Handgriffe wie dort.
func _baue_mensch(w: bool) -> bool:
	if _persona_an():
		return _baue_mensch_fertig(w, "persona:" + _persona_satz(w), _persona_modell(w), true)
	var vorrat: Array = MENSCHEN_FRAUEN if w else MENSCHEN_MAENNER
	_stoff_ueber = false
	if MENSCHEN_BERUF.has(beruf) and not (MENSCHEN_BERUF[beruf][1 if w else 0] as Array).is_empty():
		vorrat = MENSCHEN_BERUF[beruf][1 if w else 0]
		_stoff_ueber = true
	var name_: String = vorrat[absi(hash(_name_text)) % vorrat.size()]
	var pfad := MENSCHEN + name_ + "/" + name_ + ".gltf"
	# Messung 22.11.2026: das erste Laden eines Menschen kostet 100 bis 1300 ms. Alle werden im Hintergrund geladen;
	# bis ihr Körper da ist, wartet die Figur (kein Stocken im Spiel).
	if not _szenen.has(pfad):
		_menschen_vorladen()
		var stand := ResourceLoader.load_threaded_get_status(pfad)
		if stand == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			get_tree().create_timer(0.25).timeout.connect(func() -> void:
				if is_instance_valid(self):
					_plane_bau(true))
			_wartet_auf_koerper = true
			return true
		if stand == ResourceLoader.THREAD_LOAD_LOADED:
			_szenen[pfad] = ResourceLoader.load_threaded_get(pfad)
	_wartet_auf_koerper = false
	var s := _szene(pfad)
	if s == null:
		return false
	return _baue_mensch_fertig(w, pfad, s.instantiate(), false)


## Gemeinsamer Teil für Menschen aus dem Vorrat (pfad: glTF) und aus dem Figurenbaukasten (pfad: "persona:<Satz>")
func _baue_mensch_fertig(w: bool, pfad: String, modell: Node3D, persona: bool) -> bool:
	var bib := _animationen_mensch()
	if modell == null or bib == null:
		if modell != null:
			modell.free()
		return false
	_modell = modell
	_modell.name = "Modell"
	_modell.set_meta("figur_teil", true)
	_modell.rotation.y = PI
	add_child(_modell)
	var skelett: Skeleton3D = _modell.get_node("Armature/Skeleton3D")
	# Natürliche Größe: Die Körper sind so skaliert, dass das Becken so hoch sitzt wie beim Skelett der Animationen;
	# Frauen (tieferes Becken) wurden dadurch 1,86 m groß, größer als die Männer (1,79 m). Das ganze Modell samt
	# Animation wird auf etwa 1,62 m (Frauen) bzw. 1,74 m (Männer) gebracht, die Streuung kommt von groesse.
	# (Figurenbaukasten: der Körper hat seine natürliche Größe schon aus den Reglern)
	var oben := _kopf_oben(skelett)
	if oben > 1.0 and not persona:
		_modell.scale = Vector3.ONE * ((1.62 if w else 1.74) / oben)
	# 2,5 cm höher: Die Leute stehen auf der Kollision des Geländes, das gezeichnete Netz liegt an Hängen etwas höher
	# (andere Dreiecksteilung), dazu das Relief des Pflasters; vorher verschwanden die Füße fast im Boden
	_modell.position.y = 0.025
	for k in skelett.get_children():
		if String(k.name).ends_with("_voll"):   # nur Quelle des echten Stoffs (stoff_echt_einrichten)
			k.visible = false
	# Arme an den Körper, Beine etwas zusammen (szenen/figuren/haltung.gd), vor allen anderen Modifikatoren
	var haltung_mod := SkeletonModifier3D.new()
	haltung_mod.set_script(HALTUNG)
	haltung_mod.name = "Haltung"
	skelett.add_child(haltung_mod)
	skelett.move_child(haltung_mod, 0)
	# Gewicht auf ein Standbein (Engine-Modul PULSE, PulseStand) gleich nach der Haltung, vor den Füßen auf dem Boden
	if ClassDB.class_exists("PulseStand") and OS.get_environment("PULSE_AUS") == "" and skelett.find_bone("thigh_l") >= 0:
		_stand = ClassDB.instantiate("PulseStand")
		_stand.name = "PulseStand"
		skelett.add_child(_stand)
		skelett.move_child(_stand, haltung_mod.get_index() + 1)
		_stand_arme = -1
		_stand_zufall = null
	# kleine Bewegungen (PULSE, PulseRegung): Atmen, Blick, Lot und Schwanken, Arme; nach dem Stand, vor den Füßen
	if ClassDB.class_exists("PulseRegung") and OS.get_environment("PULSE_AUS") == "" and skelett.find_bone("spine_03") >= 0:
		_regung = ClassDB.instantiate("PulseRegung")
		_regung.name = "PulseRegung"
		_regung.set("staerke", 0.0)
		_regung.set("stehen", 0.0)
		skelett.add_child(_regung)
		skelett.move_child(_regung, (_stand if _stand != null else haltung_mod).get_index() + 1)
		_regung_art = ""
	# eigener Gang (PULSE, PulseGangbild) vor allem anderen: er formt die Aufnahme selbst um
	if ClassDB.class_exists("PulseGangbild") and OS.get_environment("PULSE_AUS") == "" and skelett.find_bone("thigh_l") >= 0:
		_gangbild = ClassDB.instantiate("PulseGangbild")
		_gangbild.name = "PulseGangbild"
		_gangbild.set("staerke", 0.0)
		skelett.add_child(_gangbild)
		skelett.move_child(_gangbild, 0)
		_gangbild_clip = ""
		_gangbild_art = ""
	# die Aufnahmen auf die Ruhelagen dieses Körpers übertragen (gleich nach dem Gangbild)
	_animationen()
	if ClassDB.class_exists("PulseUebertragung") and OS.get_environment("PULSE_AUS") == "" and not _quelle_ruhe.is_empty() \
			and skelett.find_bone("spine_03") >= 0:
		var u: SkeletonModifier3D = ClassDB.instantiate("PulseUebertragung")
		u.name = "Uebertragung"
		u.call("quelle_setzen", _quelle_ruhe)
		u.call("knochen_setzen", PackedStringArray(UEBERTRAGUNG_RUHE), PackedStringArray(UEBERTRAGUNG_WELT))
		u.call("aufrichten_setzen", UEBERTRAGUNG_AUFRICHTEN)
		skelett.add_child(u)
		skelett.move_child(u, 1 if _gangbild != null else 0)
	# Füße auf den echten Boden, Becken, Neigung (Engine-Modul PULSE), gleich nach der Haltung
	if ClassDB.class_exists("PulseKoerper") and OS.get_environment("PULSE_AUS") == "" and skelett.find_bone("thigh_l") >= 0:
		_pulse = ClassDB.instantiate("PulseKoerper")
		_pulse.name = "Pulse"
		skelett.add_child(_pulse)
		var davor: Node = _regung if _regung != null else (_stand if _stand != null else haltung_mod)
		skelett.move_child(_pulse, davor.get_index() + 1)
	# Teilknochen (PersonaBau) gleich danach: sie brauchen die fertige Armpose, der Stoff ihre Lage
	var teil := skelett.get_node_or_null("Teilknochen")
	if teil != null:
		skelett.move_child(teil, (_pulse.get_index() if _pulse != null else haltung_mod.get_index()) + 1)
	# Wadenknochen langer Röcke (rock_wade.gd): nach der fertigen Beinpose, vor dem Stoff
	var wade := RockWade.new()
	if wade.einrichten(skelett):
		wade.name = "RockWade"
		skelett.add_child(wade)
		var vorher: Node = teil if teil != null else (_pulse if _pulse != null else haltung_mod)
		skelett.move_child(wade, vorher.get_index() + 1)
	else:
		wade.free()
	_stoff = stoff_einrichten(skelett)
	# echter Stoff erst nah (_stoff_umschalten): spart Einrichtung und Speicher für alle Figuren in der Ferne
	_stoff_skelett = skelett if ClassDB.class_exists("Stoff") and OS.get_environment("STOFF_AUS") == "" else null
	# Die erste Figur je Modell richtet ihn gleich beim Bau ein (meist hinter dem Ladevorhang): Danach liegt alles im
	# Zwischenspeicher des Moduls, und spätere Figuren brauchen unter 1 ms statt 6 bis 14 ms.
	if _stoff_skelett != null and not _stoff_gewaermt.has(pfad):
		_stoff_gewaermt[pfad] = true
		if not persona:          # (der Baukasten gibt die Daten seiner Stücke selbst vor, PersonaBau.baue)
			stoff_daten_vorgeben(pfad, skelett)
		_stoff_echt = stoff_echt_einrichten(skelett)
		if _stoff_echt.is_empty():
			_stoff_skelett = null
	haut_verfeinern(_modell)
	if _stoff != null:
		_stoff.reset.call_deferred()          # nach dem Aufstellen nicht vom Sprung an den Platz losschwingen
	if frisur == 3 and beruf in ["", "haendler"]:
		_hut(skelett)
	_zubehoer(skelett, w)
	# unter dem Eisenhut trägt man eine Polsterhaube, unter Kopftuch und Haube ist das Haar hochgebunden: keine Haare,
	# die durch Glocke oder Tuch stechen
	if _kopfbedeckung(w) in ["eisenhut", "kopftuch", "haube", "muetze"]:
		for k in skelett.get_children():
			# (auch die getönte Kopfhaut der Frisur: Sie stand als dunkler Block unter dem Haubenrand im Nacken)
			if k is MeshInstance3D and (String(k.name).begins_with("Haar") or String(k.name).begins_with("Kopfhaut")):
				k.visible = false
	# unter Hut, Haube, Mütze und Kopftuch keine Haarkarten (sie stünden durch den Stoff); die Hülle bleibt
	elif _kopfbedeckung(w) != "" or (frisur == 3 and beruf in ["", "haendler"]):
		for k in skelett.get_children():
			if k is MeshInstance3D and String(k.name).begins_with("Haarkarten"):
				k.visible = false
	elif not persona:
		_straehnen(skelett, pfad.get_base_dir())
	if persona and _straehnen_modul():
		_karten_skelett = skelett          # Haarkarten in Bewegung, erst nah (_haar_karten_umschalten)
	if not persona:
		_bart_straehnen(skelett, pfad.get_base_dir())
	_blick_einrichten(skelett)
	_setze_handding()
	_halte_alle()
	if getragen != "":
		trage.call_deferred(getragen)
	_anim = AnimationPlayer.new()
	_anim.name = "Anim"
	_modell.add_child(_anim)
	_anim.add_animation_library("", bib)
	_anim.playback_default_blend_time = 0.25
	_anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_anim_takt = absi(hash(_name_text + str(get_instance_id()))) % 4
	_anim.play(_ruhe_animation())
	_anim.seek(fmod(absf(float(hash(_name_text))) * 0.001, 2.0), true)
	return true


## Menschen aus dem Figurenbaukasten (PERSONA, szenen/figuren/persona_bau.gd), seit 3.12.2026 Standard; die festen
## Körper aus dem Vorrat zum Vergleich mit PERSONA_AUS=1. Jede Person bekommt aus ihrem Namen feste Regler: Alter,
## Statur, Größe, einige Gesichtsregler, Frisur, Brauen, Wimpern, Augenfarbe, Bart; die Kleidung nach dem Beruf.
const PERSONA_SAETZE := {"schmied": "schmied", "zeugwart": "schmied", "koch": "koch", "magd": "magd", "wache": "wache",
	"ritter": "wache", "geistlich": "moench", "fischer": "fischer"}
## Frauen mit gehobenem Amt tragen das rote Kleid (Rückmeldung 18.12.2026: das kräftige Rot nur für Leute von Stand,
## die übrigen Frauen gedämpft in Braun oder Blau); erkannt am Titel im Namen
const VORNEHME_TITEL := ["verwalterin", "hüterin", "werkmeisterin", "komturin", "rätin", "kauffrau", "meisterin",
	"zollherrin", "haushofmeisterin"]
## Männer mit Amt tragen den dunklen langen Gürtelmantel (Rückmeldung 18.12.2026: „Gehobene Männerkleidung“); der
## Orden kennt keinen Adel, der bessere Rock zeigt das Amt. Der Komtur trägt die Kettenbrust mit Ordenswappen und
## darüber die lange schwarze Jacke.
const VORNEHME_TITEL_M := ["zollherr", "haushofmeister", "kaufmann", "ratsherr", "verwalter", "tuchhändler",
	"bürgermeister", "vogt"]
## Frisuren um 1750 (Rückmeldung 11.12.2026: "die Haare passen bei vielen nicht"): Männer kurz oder lang mit Zopf im
## Nacken; Frauen mit zurückgebundenem Haar, meist unter Haube oder Tuch (_kopfbedeckung). Bob, offenes langes Haar
## und Pony über dem Auge sind Schnitte unserer Zeit; short02 wirkte als Topfschnitt.
## ponytail01 entfällt (12.12.2026): ein hoch angesetzter, abstehender Damenzopf unserer Zeit, starr am Kopf, der beim
## Neigen des Kopfes nach hinten abstand. Frauen tragen darum stets Haube oder Tuch; darunter liegt das Haar kurz an.
const PERSONA_FRISUREN_M := ["haare/short01", "haare/short03", "haare/short04"]
const PERSONA_FRISUREN_W := ["haare/short03"]
const PERSONA_AUGEN := ["brownlight", "brownlight", "brown", "blue", "lightblue", "grey", "green", "bluegreen"]
## Gesichtsregler, die je Person leicht streuen (Gruppen aus regler.json)
const PERSONA_GESICHT := ["nose", "chin", "cheek", "mouth", "eyes", "ears", "forehead", "eyebrows", "head"]

static func _persona_an() -> bool:
	return realistisch and OS.get_environment("PERSONA_AUS") == "" and PersonaBau.bereit()


func _persona_satz(w: bool) -> String:
	var satz: String = PERSONA_SAETZE.get(beruf, "kleid" if w else "kittel")
	if satz == "wache" and w:
		satz = "wache_frau"
	if satz == "koch" and w:
		satz = "magd"
	if satz in ["schmied", "moench", "fischer"] and w:
		satz = "kleid"
	_stoff_ueber = satz not in ["kittel", "kleid"]
	# Abwechslung fest je Name: Männer ohne eigenen Satz im Stickkittel oder Wollpullover, Frauen im braunen oder blauen
	# Kleid; Frauen mit gehobenem Amt im roten
	var los := absi(hash(_name_text + "kleidung")) % 2
	var klein_m := _name_text.to_lower()
	if not w and klein_m.contains("komtur"):
		satz = "komtur"
	elif not w and satz == "kittel" and VORNEHME_TITEL_M.any(func(t: String) -> bool: return klein_m.contains(t)):
		satz = "amtsrock_braun" if los == 1 else "amtsrock"
	elif satz == "kittel" and beruf == "" and los == 1:
		satz = "kittel_pullover"
	elif satz == "kleid":
		var klein := _name_text.to_lower()
		if VORNEHME_TITEL.any(func(t: String) -> bool: return klein.contains(t)):
			satz = "kleid_rot"
		elif los == 1:
			satz = "kleid_blau"
	return satz


## Größenregler, fest aus dem Namen (eigener Zufall, die übrigen Regler bleiben wie sie waren): zur Mitte gehäuft
## zwischen 0,30 und 0,56. Das gibt Männer von etwa 160 bis 183 cm (Mittel 170) und Frauen von 146 bis 170 cm (Mittel
## 156), wie um 1750 belegt; der frühere Bereich bis 0,65 machte Männer bis 196 und Frauen bis 182 cm groß.
func _groesse_wert() -> float:
	var z := RandomNumberGenerator.new()
	z.seed = hash(_name_text + "groesse")
	return (z.randf_range(0.30, 0.56) + z.randf_range(0.30, 0.56)) * 0.5


## Animation im Stillstand: die der Haltung, ohne Haltung die Stehhaltung der Figur
func _ruhe_animation() -> String:
	if haltung != "":
		return HALTUNGEN.get(haltung, "Idle")
	return stehhaltung()


## Stehhaltung einer Figur (PERSONA): die Aufnahme ihrer Familie (stehfamilie()), auf beiden Beinen; das Standbein
## kommt zur Laufzeit dazu (_stand_steuern).
func stehhaltung() -> String:
	if _stehen != "":
		return _stehen
	var gewaehlt: String = STEHFAMILIEN[stehfamilie()]
	if _anim == null:
		return gewaehlt          # noch ohne Animationen: erst merken, wenn geprüft werden kann
	_stehen = gewaehlt if _anim.has_animation(gewaehlt) else "Idle"
	return _stehen


## Familie der Stehhaltung (STEHFAMILIEN), fest aus dem Namen, gewichtet nach Beruf und Alter: Wachen oft mit den Händen
## auf dem Rücken, Geistliche mit gefalteten Händen, Alte gebeugt, Knechte auch einmal müde; die meisten locker. Kinder,
## die Spielerfigur und wer etwas trägt stehen locker (die Hände sind belegt) und ohne Wechsel.
func stehfamilie() -> String:
	if beruf == "kind" or getragen != "" or schritt_untergrund.is_valid():
		return "fest"
	var wahl := {"locker": 8.0, "ruecken": 1.0, "verschraenkt": 1.0}
	if beruf in ["wache", "ritter", "zeugwart"]:
		wahl = {"locker": 5.0, "ruecken": 3.0, "hueften": 1.5}
	elif beruf in ["moench", "nonne", "pfarrer", "priester", "kaplan"]:
		wahl = {"moench": 4.0, "locker": 1.0, "ruecken": 1.0}
	elif beruf in ["haendler", "koch", "schmied", "wirt"]:
		wahl["hueften"] = 1.0
		wahl["verschraenkt"] = 1.5
	elif beruf in ["knecht", "stallknecht", "pferdeknecht", "bauer", "fuhrmann", "magd"]:
		wahl["muede"] = 0.7
	if _alter_jahre > 58.0:
		wahl["alt"] = 4.0
		wahl.erase("hueften")
	var z := RandomNumberGenerator.new()
	z.seed = hash(_name_text + "stehen")
	var summe := 0.0
	for k: String in wahl:
		summe += float(wahl[k])
	var r := z.randf() * summe
	for k: String in wahl:
		r -= float(wahl[k])
		if r <= 0.0:
			return k
	return "locker"


## Bewegungsprofil der Person (Bewegungsprofil.fuer), einmal berechnet
func bewegungsprofil() -> Dictionary:
	if _bewegung.is_empty():
		var makro := {"alter": _alter_jahre}
		if realistisch:
			makro = persona_werte(ist_weiblich())["makro"]
		_bewegung = Bewegungsprofil.fuer(_name_text, makro, beruf)
	return _bewegung


## Gewicht verlagern (PERSONA Stufe 2): Niemand steht lange gleich. Im Stehen entscheidet die Figur nach ihrem
## Bewegungsprofil, auf welchem Bein sie steht und wohin sie den Spielbeinfuß stellt; PulseStand verlagert dann das
## Gewicht, hebt den entlasteten Fuß und setzt ihn um. Nach einer Weile (wechsel_min bis wechsel_max) wechselt sie,
## meist aufs andere Bein, das Lieblingsbein öfter, ab und zu kurz auf beide. Beim Gehen, Sitzen, Arbeiten blendet
## die Schicht aus. stehend: die Figur steht still in einer Haltung mit Stehen (STAND_HALTUNGEN).
func _stand_steuern(delta: float, stehend: bool) -> void:
	if _stand == null:
		return
	if not stehend:
		if _stand.influence > 0.0:
			_stand.influence = move_toward(_stand.influence, 0.0, delta / 0.25)
			if _stand.influence == 0.0:
				_stand.call("sofort", 0, 0.0, 0.0, 0.0)
				if _stand_zufall != null:
					_stand_uhr = _stand_zufall.randf_range(0.8, 3.0)   # nach dem Anhalten erst kurz auf beiden Beinen
		return
	var p := bewegungsprofil()
	var arme := 1 if _arme_frei_stehend() else 0
	if arme != _stand_arme or _stand_zustand_neu:
		_stand_arme = arme
		_stand_zustand_neu = false
		var werte: Dictionary = Bewegungsprofil.stand_werte(p, arme == 1, _zustand)
		# Arme abgespreizt über dickem Rock, wie die Kleidung gefallen ist (PersonaBau.baue); nur mit freien Armen
		werte["arm_ab"] = float(_modell.get_meta("arm_ab", 0.0)) if arme == 1 and _modell != null else 0.0
		_stand.call("profil_setzen", werte)
	_stand.influence = 1.0      # (beim Anhalten steht die Schicht auf beiden Beinen, das ist die Animation selbst)
	if _stand_zufall == null:
		# erstes Stehen: gleich auf dem Bein, das der Name will, ohne Umsetzen
		_stand_zufall = RandomNumberGenerator.new()
		_stand_zufall.seed = hash(_name_text + "wechsel")
		var platz := Bewegungsprofil.platz(p, _stand_zufall)
		_stand.call("sofort", _standbein_waehlen(p, 0), platz[0], platz[1], platz[2])
		_stand_uhr = _stand_zufall.randf_range(float(p["wechsel_min"]) * 0.3, float(p["wechsel_max"]))
		return
	_stand_uhr -= delta
	if _stand_uhr > 0.0 or not bool(_stand.call("ruhig")):
		return
	var jetzt := int(_stand.call("seite"))
	var neu := 0
	if jetzt != 0 and _stand_zufall.randf() < Bewegungsprofil.beide_anteil(p, _zustand):
		_stand_uhr = _stand_zufall.randf_range(1.5, 5.0)            # auf beiden Beinen nur kurz
	else:
		neu = _standbein_waehlen(p, jetzt)
		_stand_uhr = _stand_zufall.randf_range(float(p["wechsel_min"]), float(p["wechsel_max"])) \
			* Bewegungsprofil.zustand_wechsel(_zustand)
	var platz := Bewegungsprofil.platz(p, _stand_zufall)
	_stand.call("wuenschen", neu, platz[0], platz[1], platz[2])


## Gangart der Person (GAENGE): Hände wie im Stehen gehalten (GANG_FAMILIEN), sonst nach Körperbau und Beruf fest
## aus dem Namen: Schwere oft mit schwerem Gang, Ritter und Wachen unter 50 oft aufrecht und stolz; wer etwas trägt
## oder ein Kind ist, geht gewöhnlich.
func gangart() -> String:
	var familie := stehfamilie()
	if GANG_FAMILIEN.has(familie):
		return GANG_FAMILIEN[familie]
	if getragen != "" or beruf == "kind":
		return "Walk"
	var p := bewegungsprofil()
	var z := RandomNumberGenerator.new()
	z.seed = hash(_name_text + "gangart")
	var r := z.randf()
	if float(p.get("gewicht", 0.5)) > 0.7 and r < 0.7:
		return "Walk_Schwer"
	if beruf in ["ritter", "wache", "zeugwart"] and _alter_jahre < 50.0 and r < 0.5:
		return "Walk_Stolz"
	return "Walk"


## Gehtempo der Person als Faktor (Bewegungsprofil): Person und Spielzüge multiplizieren ihr Tempo damit
func gehtempo() -> float:
	return Bewegungsprofil.tempo(bewegungsprofil(), stehfamilie(), _zustand)


func _gangbild_werte() -> Dictionary:
	return Bewegungsprofil.gang_werte(bewegungsprofil(), stehfamilie(), not GANG_FAMILIEN.has(stehfamilie()), _zustand)


## Arme im Stehen frei (folgen dem Lot) nur ohne Haltung mit Händen, ohne Last und in einer Familie mit hängenden Armen
func _arme_frei_stehend() -> bool:
	return not bool(STAND_HALTUNGEN.get(haltung, true)) and getragen == "" \
		and Bewegungsprofil.ARME_FREI.has(stehfamilie())


## Zustände aus ANIMA (PERSONA Stufe 4, Bewegungsprofil.ZUSTAENDE), geglättet: alle 0,25 s gelesen, Eile und Angst
## folgen in einer halben Sekunde, die übrigen in anderthalb. zustand_vorgabe ersetzt einzelne Werte (Proben, Tests).
var _zustand := {}
var _zustand_ziel := {}
var _zustand_uhr := 0.0
var _stand_zustand_neu := false
var zustand_vorgabe := {}
func zustand() -> Dictionary:
	return _zustand


func _zustand_steuern(delta: float) -> bool:
	_zustand_uhr -= delta
	var neu := _zustand_uhr <= 0.0
	if neu:
		_zustand_uhr = 0.25
		_zustand_ziel = {}
		var anima := get_node_or_null("/root/Anima")
		var person := get_parent()
		if anima != null and person != null and anima.get("leiter") != null:
			_zustand_ziel = anima.leiter.zustand(person.get_instance_id())
		_zustand_ziel.merge(zustand_vorgabe, true)
	var aenderung := 0.0
	for k: String in Bewegungsprofil.ZUSTAENDE:
		var ziel := float(_zustand_ziel.get(k, 0.0))
		var ist := float(_zustand.get(k, ziel))
		var tau := 0.5 if k in ["eile", "angst"] else 1.5
		var wert := ist + (ziel - ist) * (1.0 - exp(-delta / tau))
		aenderung = maxf(aenderung, absf(wert - float(_stand_zustand.get(k, -1.0))))
		_zustand[k] = wert
	# PulseStand bekommt sein Profil neu, sobald sich ein Zustand merklich geändert hat
	if neu and aenderung > 0.03:
		_stand_zustand = _zustand.duplicate()
		_stand_zustand_neu = true
	return neu
var _stand_zustand := {}


## Eigener Gang (PERSONA Stufe 3): Das Gangbild wirkt beim Gehen (Gangarten GAENGE) und blendet beim Joggen, Rennen
## und Stehen aus; das Mittel der laufenden Aufnahme bekommt es einmal je Gang.
func _gangbild_steuern(delta: float, ziel: String) -> void:
	if _gangbild == null:
		return
	var geht := ziel in GAENGE
	var steht := not geht and _einmal == "" and _gang <= 0.25 and STAND_HALTUNGEN.has(haltung) \
		and ziel == _ruhe_animation()
	var neu := _zustand_steuern(delta)
	_regung_steuern(delta, geht, steht, neu)
	var s := float(_gangbild.get("staerke"))
	_gangbild.set("staerke", move_toward(s, 1.0 if geht or steht else 0.0, delta / 0.3))
	if not (geht or steht):
		_gangbild_ist = {}
		_gangbild_art = ""
		return
	var art := ("g" if geht else "s") + ("1" if _arme_frei_stehend() else "0")
	if neu or art != _gangbild_art:
		_gangbild_art = art
		_gangbild_ziel = _gangbild_werte() if geht else Bewegungsprofil.steh_werte(_zustand, _arme_frei_stehend())
	# Werte gleiten (Faktoren in 0,15 s, Haltung in 0,4 s), damit Anhalten, Losgehen und Zustände nicht springen
	if _gangbild_ist.is_empty() or s <= 0.0:
		_gangbild_ist = _gangbild_ziel.duplicate()
	else:
		var schnell := 1.0 - exp(-delta / 0.15)
		var langsam := 1.0 - exp(-delta / 0.4)
		for k: String in _gangbild_ziel:
			var f := schnell if k in ["arm_l", "arm_r", "rumpf", "becken", "schritt"] else langsam
			_gangbild_ist[k] = lerpf(float(_gangbild_ist.get(k, _gangbild_ziel[k])), float(_gangbild_ziel[k]), f)
	_gangbild.call("profil_setzen", _gangbild_ist)
	if geht and ziel != _gangbild_clip:
		_gangbild_clip = ziel
		if not _gang_mittel.has(ziel):
			_gang_mittel[ziel] = ClassDB.class_call_static("PulseGangbild", "mittel_aus", _anim.get_animation(ziel))
		_gangbild.call("mittel_setzen", _gang_mittel[ziel])
## Kleine Bewegungen (PERSONA, PulseRegung): Im Stehen und Gehen atmet die Figur und schaut umher; Lot, Schwanken und
## wandernde Arme nur im Stehen. Bei Arbeit, Sitzen und einmaligen Bewegungen blendet die Schicht aus.
func _regung_steuern(delta: float, geht: bool, steht: bool, neu: bool) -> void:
	if _regung == null:
		return
	_regung.set("staerke", move_toward(float(_regung.get("staerke")), 1.0 if geht or steht else 0.0, delta / 0.4))
	_regung.set("stehen", move_toward(float(_regung.get("stehen")), 1.0 if steht else 0.0, delta / 0.4))
	if neu or _regung_art == "":
		_regung_art = "x"
		_regung.call("profil_setzen", Bewegungsprofil.regung_werte(bewegungsprofil(), _zustand))
var _gangbild_ziel := {}
var _gangbild_ist := {}
var _gangbild_art := ""


## Neues Standbein (+1 links, −1 rechts): meist das andere als jetzt; von beiden Beinen aus nach dem Lieblingsbein
func _standbein_waehlen(p: Dictionary, jetzt: int) -> int:
	var lieb := int(p["lieblingsbein"])
	if jetzt == 0:
		return lieb if _stand_zufall.randf() < float(p["lieblings_anteil"]) else -lieb
	# auf dem Lieblingsbein bleibt man eher (dann nur Fuß neu stellen); sonst wechseln
	if jetzt == lieb and _stand_zufall.randf() < 0.25 * float(p["lieblings_anteil"]):
		return jetzt
	return -jetzt


## Regler einer Person, fest aus dem Namen
func persona_werte(w: bool) -> Dictionary:
	var z := RandomNumberGenerator.new()
	z.seed = hash(_name_text + "persona")
	var makro := {"geschlecht": z.randf_range(0.0, 0.08) if w else z.randf_range(0.92, 1.0),
		"alter": z.randf_range(9.0, 13.0) if beruf == "kind" else clampf(z.randfn(38.0, 13.0), 17.0, 72.0),
		"muskeln": z.randf_range(0.35, 0.6), "gewicht": z.randf_range(0.3, 0.7), "groesse": _groesse_wert(),
		"proportionen": z.randf_range(0.4, 0.7), "europaeisch": 1.0, "afrikanisch": z.randf_range(0.0, 0.08),
		"asiatisch": z.randf_range(0.0, 0.06), "brustgroesse": z.randf_range(0.3, 0.7), "brustfestigkeit": z.randf_range(0.3, 0.7)}
	if beruf in ["schmied", "wache", "ritter", "zeugwart"]:
		makro["muskeln"] = z.randf_range(0.6, 0.85)
	if beruf == "koch":
		makro["gewicht"] = z.randf_range(0.65, 0.9)
	# Anlage zur Körperbehaarung (M3), eigener Zufall: die Folge von z bleibt, die Leute sehen aus wie bisher
	var zh := RandomNumberGenerator.new()
	zh.seed = hash(_name_text + "behaarung")
	makro["behaarung"] = clampf(zh.randfn(0.3, 0.12), 0.05, 0.6) if w else clampf(zh.randfn(0.55, 0.2), 0.2, 1.0)
	var regler := {}
	var alle: Array = PersonaBau.regler()
	for r: Dictionary in alle:
		if String(r["gruppe"]) in PERSONA_GESICHT and z.randf() < 0.18:
			regler[r["name"]] = clampf(z.randfn(0.0, 0.3), -0.7, 0.7) if r["zweiseitig"] else z.randf_range(0.0, 0.35)
	var anhaenge := ["augen/augen", "brauen/eyebrow%03d" % (z.randi() % 12 + 1),
		"wimpern/eyelashes%02d" % ((z.randi() % 3 + 2) if w else (z.randi() % 2 + 1))]
	# kahl nur ältere Männer; unter der Kapuze der Kutte kein Haar (es stieß durch den Stoff)
	var kahl := frisur == 4 and not w and beruf != "kind" and float(makro["alter"]) > 45.0
	if not kahl and _persona_satz(w) != "moench":
		# alte Frisuren (Strähnenkarten über der Haarform, Stufe 3) und Groom-Frisuren (docs/persona-groom.md, K7)
		var liste: Array = (PERSONA_FRISUREN_W if w else PERSONA_FRISUREN_M) + PersonaBau.groom_frisuren("w" if w else "m")
		var f: String = liste[z.randi() % liste.size()]
		anhaenge += PersonaBau.frisur_teile(f)
	# Bärte: Groom-Bärte (B2: Stoppeln und Kurzbart im Hautmaterial, B3: Vollbart aus Karten) und zum Vergleich die
	# alten Bartkarten (Vollbart, kurz); Männer ohne Bart sind zum Teil seit ein paar Tagen unrasiert (Stoppeln)
	var groom_baerte: Array = PersonaBau.groom_baerte()
	if not w and float(makro["alter"]) > 17.0:
		var wurf := z.randf()
		if bart:
			if wurf < 0.25 and groom_baerte.has("groombart/bart_kurz"):
				anhaenge.append("groombart/bart_kurz")
			elif wurf < 0.4 and groom_baerte.has("groombart/bart_stoppeln"):
				anhaenge.append("groombart/bart_stoppeln")
			elif wurf < 0.8 and groom_baerte.has("bartkarten/bart_voll"):
				anhaenge.append("bartkarten/bart_voll")      # Vollbart aus dem Groom (B3), Wurzeln in der Haut
			else:
				var art := "voll" if z.randf() < 0.65 else "kurz"
				if PersonaBau.bartkarten(art) != "":
					anhaenge += [PersonaBau.bartkarten(art), "bartschatten/haut"]
				else:
					anhaenge += PersonaBau.kleidung("bart_" + art)
		elif wurf < 0.3 and groom_baerte.has("groombart/bart_stoppeln"):
			anhaenge.append("groombart/bart_stoppeln")
	# Haarfarbe der Figur; ab etwa 45 Jahren ergraut sie allmählich
	var grau := clampf((float(makro["alter"]) - 45.0) / 25.0, 0.0, 0.75) * z.randf_range(0.6, 1.0)
	var haarfarbe := haar.lerp(Color(0.62, 0.6, 0.57), grau)
	return {"makro": makro, "regler": PersonaBau.ziele_aus_reglern(regler), "anhaenge": anhaenge,
		"augenfarbe": PERSONA_AUGEN[z.randi() % PERSONA_AUGEN.size()], "haarfarbe": haarfarbe,
		"wetter": PersonaBau.wetter_fuer(float(makro["alter"]), beruf, z)}


func _persona_modell(w: bool) -> Node3D:
	var werte := persona_werte(w)
	_alter_jahre = float(werte["makro"]["alter"])
	var teile: Array = werte["anhaenge"]
	var satz := _persona_satz(w)
	teile += PersonaBau.kleidung(satz)
	_kleidung_waerme = float(KLEIDUNG_WAERME.get(satz, 0.4))
	if traegt_gugel(w, satz):
		teile += PersonaBau.kleidung("gugel")
		_kleidung_waerme += 0.2
	return PersonaBau.baue(werte["makro"], werte["regler"], null, teile, werte["augenfarbe"], werte["haarfarbe"],
		werte["wetter"])


## Stoff, der schwingt (realistische Menschen): Der Rock hängt an Knochenketten rock_<Kette>_<Glied>
## (werkzeuge/mensch_bauen.py). Ein SpringBoneSimulator3D lässt sie mit Schwerkraft, Trägheit und Luftwiderstand
## nachschwingen; Kapseln an Ober- und Unterschenkeln schieben den Stoff vor den Beinen her. Gibt den Simulator zurück
## (oder null, wenn das Modell keinen Rock hat).
static func stoff_einrichten(skelett: Skeleton3D) -> SpringBoneSimulator3D:
	# Ketten aller Stoffteile: Rock, Schürzen, Wappenrock vorn und hinten (rock_0_0 … <Präfix>_<Kette>_<Glied>)
	var ketten: Array = []      # [Wurzel, Ende]
	for praefix in ["rock", "schuerze", "lederschuerze", "wvorn", "whinten", "umhang"]:
		var c := 0
		while skelett.find_bone("%s_%d_0" % [praefix, c]) >= 0:
			var g := 0
			while skelett.find_bone("%s_%d_%d" % [praefix, c, g + 1]) >= 0:
				g += 1
			ketten.append(["%s_%d_0" % [praefix, c], "%s_%d_%d" % [praefix, c, g]])
			c += 1
	if ketten.is_empty():
		return null
	var sim := SpringBoneSimulator3D.new()
	sim.name = "Stoff"
	skelett.add_child(sim)
	sim.setting_count = ketten.size()
	var kurve := Curve.new()
	kurve.add_point(Vector2(0.0, 1.0))
	kurve.add_point(Vector2(1.0, 0.3))
	for c in ketten.size():
		var leder: bool = String(ketten[c][0]).begins_with("lederschuerze")
		sim.set_root_bone_name(c, ketten[c][0])
		sim.set_end_bone_name(c, ketten[c][1])
		sim.set_extend_end_bone(c, true)
		sim.set_end_bone_direction(c, SkeletonModifier3D.BONE_DIRECTION_PLUS_Y)
		sim.set_end_bone_length(c, 0.05)
		sim.set_radius(c, 0.012)
		# oben fast fest, zum Saum hin weich: so schwingt der Stoff unten, nicht als Ganzes; Leder ist steifer
		sim.set_stiffness(c, 6.0 if leder else 4.0)
		sim.set_stiffness_damping_curve(c, kurve)
		sim.set_drag(c, 0.7 if leder else 0.6)
		sim.set_gravity(c, 1.0)
		sim.set_enable_all_child_collisions(c, true)
	# Beine als Kapseln (entlang der Knochenachse y)
	for b: Array in [["thigh_l", 0.065], ["thigh_r", 0.065], ["calf_l", 0.05], ["calf_r", 0.05]]:
		var i := skelett.find_bone(b[0])
		var kind := skelett.find_bone("calf_l" if b[0] == "thigh_l" else "calf_r" if b[0] == "thigh_r" else
			"foot_l" if b[0] == "calf_l" else "foot_r")
		if i < 0 or kind < 0:
			continue
		var laenge := skelett.get_bone_rest(kind).origin.length()
		var k := SpringBoneCollisionCapsule3D.new()
		k.bone_name = b[0]
		k.radius = b[1]
		# am Oberschenkel erst unterhalb der Hüfte, sonst läge die Kapsel schon im Stand im Rock
		var anfang := laenge * (0.3 if b[0].begins_with("thigh") else 0.0)
		k.height = laenge - anfang + 2.0 * float(b[1])
		k.position_offset = Vector3(0, (anfang + laenge) * 0.5, 0)
		sim.add_child(k)
	return sim


## Echter Stoff (Modul sorrowland, docs/technik-weg.md): Rock, Schürzen, Wappenrock und Kettenhemd-Schoß werden nah
## als Tuch gerechnet (jede Stoffecke einzeln, Kollision mit den Beinen), weiter weg bleibt es bei den Federknochen.
## Ohne Bibliothek gibt es eine leere Liste, und alles bleibt wie bisher.
## Je Teil: [Nachgiebigkeit der Biegung, Dämpfung, Radius der Beinkapseln oben, unten, Bewegungsraum am Saum in m].
## Was über dem Rock hängt, hat dickere Kapseln (der Rock liegt dazwischen) und wenig Bewegungsraum: Bahnen sind flach
## und würden sonst hinter das Bein rutschen. Leder und Kettengeflecht sind schwer und steif.
## Dämpfung 26.11.2026 etwa verdoppelt und der Bewegungsraum des Rocks kleiner: Der Stoff schwang zu stark hin und her
## (dazu die Zeitkorrektur im Modul gegen das Zittern bei schwankender Bildzeit)
## 27.11.2026 noch einmal: flatterte zu viel. Dämpfung etwa verdoppelt, Biegung steifer, Bewegungsraum um ein Drittel kleiner.
const STOFF_TEILE := {
	"Kittelrock": [0.0002, 0.27, 0.075, 0.055, 0.1, "leinen"],
	"Kettenhemd_rock": [0.00005, 0.42, 0.085, 0.06, 0.055, "kettengeflecht"],
	"Schuerze": [0.0002, 0.32, 0.1, 0.075, 0.04, "leinen"],
	"Lederschuerze": [0.00003, 0.42, 0.105, 0.08, 0.035, "leder"],
	"Wappenrock": [0.00012, 0.32, 0.105, 0.08, 0.04, "wolle"],
	"Wappenrock_hinten": [0.00012, 0.32, 0.105, 0.08, 0.04, "wolle"],
	"Umhang": [0.00015, 0.4, 0.115, 0.09, 0.2, "wolle"],
}
## Umhang (Rückmeldung 17.12.2026, „Kleidung flattert extrem hin und her“): Er kommt fertig drapiert aus Blender
## (werkzeuge/stoff_blender.py) und geht im Spiel bis zur Hüfte fest mit dem Körper, darunter 30 cm Übergang; frei
## schwingt nur der untere Teil (Spielraum am Saum 20 statt 30 cm, Dämpfung 0,4 statt 0,25). Vorher haftete er nur bis
## 7 cm unter dem Nacken: Beim Gehen schlug er aus, knautschte und stand seitlich ab.
## UMHANG_HAFTUNG: [fest bis so weit unter der Hüfte, Übergang] in m
const UMHANG_HAFTUNG := [0.0, 0.3]
## Der Wappenrock darunter wird von den Beinen bewegt; damit er nicht durch den unten fest gehaltenen Umhang sticht,
## schiebt er ihn kräftiger hinaus (Anteil je Teilschritt, sonst 0,03; tests/test_cloth.gd)
const UMHANG_NACHGEBEN := 0.1
## Rumpfkapsel dick genug für Gesäß samt Rock und Wappenrock (sonst sticht der Wappenrock durch den Umhang)
const UMHANG_KAPSELN := [["pelvis", "spine_03", 0.19], ["spine_03", "neck_01", 0.13], ["upperarm_l", "lowerarm_l", 0.055],
	["upperarm_r", "lowerarm_r", 0.055]]
## Wind am Stoff (EDEN, Stoffart aus STOFF_TEILE): Der Körper schirmt Rock und Schürzen ab, daher nur ein Teil des
## Luftdrucks einer frei hängenden Bahn
const STOFF_WINDSCHATTEN := 0.6
## Teil → mögliche Partner (der erste vorhandene zählt): Das Teil hält Abstand zum Partner auf der Seite, auf der es in
## Ruhe liegt. Der Rock unter der Schürze ist von ihr verdeckt: Er weicht hart hinter die Schürze aus (STOFF_LAGE_HART),
## und die Schürze hängt frei. Umgekehrt stieß der schwingende Rock die Schürze bei jedem Schritt an (Rückmeldung
## 11.12.2026: flattert zu oft hin und her), und weich nachgebend stach er hindurch.
const STOFF_LAGEN := {
	"Kittelrock": ["Schuerze", "Lederschuerze"],
	"Wappenrock": ["Kettenhemd_rock", "Kittelrock"],
	"Wappenrock_hinten": ["Kettenhemd_rock", "Kittelrock"],
	"Kettenhemd_rock": ["Kittelrock"],
	"Umhang": ["Wappenrock_hinten", "Kettenhemd_rock", "Kittelrock"],
}
## verdeckte Teile, die hart ausweichen (sonst weich: je Teilschritt ein kleiner Teil, damit nichts zittert)
const STOFF_LAGE_HART := ["Kittelrock"]
## Unter Bahnen hat der Rock eine Aussparung (werkzeuge/mensch_bauen.py, hinter_bahn), unter dem Kettenhemd ist er nur
## ein schmaler Streifen: dann bleibt er nah an seinem Platz.
const STOFF_RAUM_RUHIG := 0.07
static func stoff_echt_einrichten(skelett: Skeleton3D) -> Array:
	var stoffe: Array = []
	if not ClassDB.class_exists("Stoff"):
		return stoffe
	var huefte_knochen := skelett.find_bone("thigh_l")
	var huefte := skelett.get_bone_global_rest(huefte_knochen).origin.y if huefte_knochen >= 0 else 0.9
	for teil: String in STOFF_TEILE:
		var sichtbar := skelett.find_child(teil, false, false) as MeshInstance3D
		if sichtbar == null or sichtbar.mesh == null:
			continue
		# unter Bahnen gibt es den Rock auch ohne Aussparung (<Teil>_voll): Quelle des Stoffs
		var quelle := skelett.find_child(teil + "_voll", false, false) as MeshInstance3D
		if quelle == null or quelle.mesh == null:
			quelle = sichtbar
		var werte: Array = STOFF_TEILE[teil]
		var raum: float = werte[4]
		if teil == "Kittelrock" and (skelett.has_node("Schuerze") or skelett.has_node("Lederschuerze") or
				skelett.has_node("Wappenrock") or skelett.has_node("Kettenhemd_rock")):
			raum = STOFF_RAUM_RUHIG
		var stoff: MeshInstance3D = ClassDB.instantiate("Stoff")
		# Stoffart (CLOTH) für den Luftdruck; Biegung, Dämpfung und Bewegungsraum sind je Teil abgestimmt (unten)
		if stoff.has_method("stoffart_setzen") and werte.size() > 5:
			stoff.call("stoffart_setzen", werte[5])
			stoff.set("luft_druck", float(stoff.get("luft_druck")) * STOFF_WINDSCHATTEN)
		stoff.set("spielraum", raum)
		# Abstufung im Modul: bis 6 m volle Schrittrate, weiter weg oder außer Sicht halbe (ab STOFF_NAH Federknochen)
		if stoff.has_method("einrichten_flaeche"):
			stoff.set("abstufung", true)
			stoff.set("voll_bis", 6.0)
			stoff.set("halb_bis", STOFF_NAH + 20.0)
		stoff.name = "Stoff_" + teil
		stoff.set("selbst_rechnen", false)
		stoff.set("biegung", werte[0])
		stoff.set("daempfung", werte[1])
		stoff.set_meta("stoff_echt", true)
		stoff.set_meta("quelle", teil)
		skelett.add_child(stoff)
		# Haftung: oben fest am Körper bis zur Hüfte (oder ab der Oberkante, wenn das Teil erst tiefer beginnt), dann
		# ein Übergang; der schmale Streifen unter dem Kettenhemd haftet nur oben (sonst kippt er als steifer Ring mit)
		var rampe := 0.04 if teil == "Kittelrock" and skelett.has_node("Kettenhemd_rock") else 0.12
		var fest_bis := huefte
		if teil == "Umhang":
			fest_bis = huefte - float(UMHANG_HAFTUNG[0])
			rampe = UMHANG_HAFTUNG[1]
			stoff.set("lage_nachgeben", UMHANG_NACHGEBEN)
			# der Umhang hängt vom Rücken lotrecht und liegt unten bis gut 20 cm hinter dem Wappenrock: weiter suchen
			stoff.set("lage_reichweite", 0.25)
			# grobes Netz (6–9 cm): mehr Abstand, damit keine Masche des Wappenrocks zwischen den Punkten durchsticht
			stoff.set("lage_abstand", 0.03)
		var ok: bool = stoff.call("einrichten_huefte", quelle, fest_bis, rampe)
		if quelle != sichtbar:
			quelle.visible = false
		if not ok:
			stoff.free()
			sichtbar.visible = true
			continue
		var kapseln: Array = [["thigh_l", "calf_l", werte[2]], ["thigh_r", "calf_r", werte[2]],
				["calf_l", "foot_l", werte[3]], ["calf_r", "foot_r", werte[3]]]
		if teil == "Umhang":
			kapseln += UMHANG_KAPSELN
		for b: Array in kapseln:
			stoff.call("kapsel_hinzufuegen", b[0], b[1], b[2])
		# zu Beginn fern: Teil mit Federknochen sichtbar, der Stoff wartet
		stoff.visible = false
		sichtbar.visible = true
		stoffe.append(stoff)
	# Flicken auf dem Rock hängen am Rockstoff (sonst blieben sie beim echten Stoff an den Rockknochen zurück)
	for st: Node in stoffe:
		if String(st.get_meta("quelle")) != "Kittelrock":
			continue
		for k in skelett.get_children():
			if k is MeshInstance3D and String(k.name).begins_with("Flicken") and not String(k.name).ends_with("_fern") \
					and k.get_aabb().get_center().y < 0.9:
				if st.call("anhaengen", k):
					k.visible = true   # fern weiter mit Federknochen; nah blendet _stoff_umschalten ihn aus
	# Lagen: was darüber hängt, bleibt vor dem Stoff darunter (sonst sticht der Rock durch die Schürze)
	var nach_teil := {}
	for st: Node in stoffe:
		nach_teil[String(st.get_meta("quelle"))] = st
	for oben: String in STOFF_LAGEN:
		for unten: String in STOFF_LAGEN[oben]:
			if nach_teil.has(oben) and nach_teil.has(unten):
				nach_teil[oben].call("unterlage_setzen", nach_teil[unten])
				if oben in STOFF_LAGE_HART:
					nach_teil[oben].set("lage_nachgeben", 1.0)
				break
	return stoffe


## Nah echter Stoff, fern Federknochen; beim Wechsel nach nah setzt sich der Stoff an seinen Platz am Körper.
func _stoff_umschalten(d: float) -> void:
	var nah := d < (STOFF_NAH + 2.0 if _stoff_nah else STOFF_NAH)
	if nah == _stoff_nah:
		return
	if nah and _stoff_echt.is_empty():
		# höchstens STOFF_EINRICHTEN_JE_BILD Figuren je Bild einrichten (sonst ein Hänger, wenn viele zugleich nah kommen)
		var bild := Engine.get_process_frames()
		if _stoff_einrichtungen["bild"] != bild:
			_stoff_einrichtungen["bild"] = bild
			_stoff_einrichtungen["anzahl"] = 0
		if _stoff_einrichtungen["anzahl"] >= STOFF_EINRICHTEN_JE_BILD:
			return
		_stoff_einrichtungen["anzahl"] += 1
		_stoff_echt = stoff_echt_einrichten(_stoff_skelett)
		if _stoff_echt.is_empty():
			_stoff_skelett = null   # nichts zu rechnen (kein Rock): bei den Federknochen bleiben
			return
	_stoff_nah = nah
	if nah:
		_stoff_takt_sicher()
	var skelett: Node = (_stoff_echt[0] as Node).get_parent()
	for st: MeshInstance3D in _stoff_echt:
		var quelle := skelett.get_node_or_null(String(st.get_meta("quelle"))) as MeshInstance3D
		if quelle != null:
			quelle.visible = not nah
			if nah:   # gefärbt wird erst nach dem Bau (Tracht): das Material des Teils übernehmen
				st.call("material_setzen", quelle.get_active_material(0))
		st.visible = nah
		if nah:
			st.call("zuruecksetzen")
	# Flicken auf dem Rock hängen an den Rockknochen und gingen beim echten Stoff nicht mit: nah ausblenden
	for k in skelett.get_children():
		if k is MeshInstance3D and String(k.name).begins_with("Flicken") and k.get_aabb().get_center().y < 0.9:
			k.visible = not nah
	if _stoff != null:
		_stoff.active = not nah


## Ein Takt für alle Stoffe (Modul sorrowland): rechnet am Ende jedes Bildes alle vorgemerkten Stoffe gemeinsam.
static var _stoff_takt: Node
func _stoff_takt_sicher() -> void:
	if is_instance_valid(_stoff_takt):   # (frisch angelegt hängt er erst am Ende des Bildes im Baum)
		return
	_stoff_takt = ClassDB.instantiate("StoffTakt")
	_stoff_takt.name = "StoffTakt"
	get_tree().root.add_child.call_deferred(_stoff_takt)


## Haar aus Strähnen (Engine-Klasse HaarStraenge, CLOTH Stufe 3; werkzeuge/mensch_bauen.py, wachse_leithaare): Die
## Leithaare des Modells (leithaare.bin, Angaben in mensch.json) werden am Kopf gerechnet (Schwerkraft, Trägheit, Wind,
## Kopf, Hals und Schultern), die Grafikkarte legt dazwischen die sichtbaren Haare aus (haar_straenge.gdshader). Die
## Haarhülle des Modells bleibt als dunkle Unterlage. Nur nah (STRAEHNEN_BIS). Noch in Arbeit: nur mit HAAR_AN=1.
const STRAEHNEN_BIS := 15.0
const HAAR_SHADER := preload("res://szenen/figuren/haar_straenge.gdshader")
var _haar: Node = null
static func _straehnen_info(ordner: String) -> Dictionary:
	var info_text := FileAccess.get_file_as_string(ordner + "/mensch.json")
	var info: Variant = JSON.parse_string(info_text) if info_text != "" else null
	if not info is Dictionary or not (info as Dictionary).has("straehnen"):
		return {}
	return info["straehnen"]


static func _punkte_lesen(datei: String) -> PackedVector3Array:
	var zahlen := FileAccess.get_file_as_bytes(datei).to_float32_array()
	var punkte := PackedVector3Array()
	punkte.resize(zahlen.size() / 3)
	for i in punkte.size():
		punkte[i] = Vector3(zahlen[3 * i], zahlen[3 * i + 1], zahlen[3 * i + 2])
	return punkte


func _straehnen_knoten(skelett: Skeleton3D, name_: String, farbe_: Array) -> Node:
	var haar: Node = ClassDB.instantiate("HaarStraenge")
	haar.name = name_
	var mat := ShaderMaterial.new()
	mat.shader = load(OS.get_environment("HAAR_SHADER")) if OS.get_environment("HAAR_SHADER") != "" else HAAR_SHADER
	# Farbe der Haarhülle (linear), etwas aufgehellt: auch dunkles Haar zeigt im Licht Braun
	mat.set_shader_parameter("farbe", Color(maxf(farbe_[0], 0.05), maxf(farbe_[1], 0.035), maxf(farbe_[2], 0.022)).linear_to_srgb())
	haar.material_override = mat
	haar.visibility_range_end = STRAEHNEN_BIS
	haar.visibility_range_end_margin = 2.0
	haar.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	skelett.add_child(haar)
	return haar


## Bart aus Strähnen (bart.bin): steif, kurze dünne Haare; nah statt der Bartschichten, die für die Ferne bleiben
func _bart_straehnen(skelett: Skeleton3D, ordner: String) -> void:
	if not _straehnen_an():
		return
	var st := _straehnen_info(ordner)
	if not st.has("bart"):
		return
	var b: Dictionary = st["bart"]
	var bart := _straehnen_knoten(skelett, "Bartstraehnen", b.get("farbe", [0.04, 0.03, 0.02]))
	var mat := bart.material_override as ShaderMaterial
	mat.set_shader_parameter("breite", 0.00045)
	mat.set_shader_parameter("bueschel", 0.35)
	if not bart.aufbauen(skelett, "Head", _punkte_lesen(ordner + "/bart.bin"), int(b["punkte"]),
			{"form_wurzel": 0.85, "form_spitze": 0.55, "biegung": 0.8, "daempfung": 0.2}):
		bart.queue_free()
		return
	bart.haare_erzeugen(int(OS.get_environment("BART_ANZAHL")) if OS.get_environment("BART_ANZAHL") != "" else 6000,
		absi(hash(_name_text + "bart")))
	for k in skelett.get_children():
		if k is MeshInstance3D and String(k.name).begins_with("Bart") and String(k.name) != "Bartstraehnen":
			(k as MeshInstance3D).visibility_range_begin = STRAEHNEN_BIS - 1.0
			(k as MeshInstance3D).visibility_range_begin_margin = 2.0


## Haarkarten in Bewegung (Figurenbaukasten, Stufe 3): Nah rechnet das Engine-Modul (HaarStraenge) Leithaare, die es
## aus den Karten selbst ableitet (je Ecke Leithaar und Stelle in der Eckfarbe), mit Schwerkraft, Trägheit, Wind und
## Zusammenstößen mit Kopf, Hals und Schultern; der Shader der Karten (haar_karten.gdshader) verschiebt jede Ecke mit
## ihrem Leithaar. Eingerichtet wird erst, wenn die Figur zum ersten Mal nah kommt (höchstens zwei je Bild); fern
## ruht die Rechnung und die Karten stehen still. Bärte sind steif und bleiben ohne Rechnung.
const KARTEN_NAH := 10.0
const KARTEN_PUNKTE := 8                  # Punkte je Leithaar
const KARTEN_EINRICHTEN_JE_BILD := 2
static var _karten_einrichtungen := {"bild": -1, "anzahl": 0}
var _karten_skelett: Skeleton3D = null
var _karten_haar: Node = null
var _karten_mat: ShaderMaterial = null
var _karten_nah := false


static func _straehnen_modul() -> bool:
	return ClassDB.class_exists("HaarStraenge") and OS.get_environment("HAAR_AUS") == ""


func _haar_karten_umschalten(d: float) -> void:
	var nah := d < (KARTEN_NAH + 2.0 if _karten_nah else KARTEN_NAH)
	if nah == _karten_nah:
		return
	if _karten_haar != null and not is_instance_valid(_karten_haar):
		_karten_skelett = null        # Modell ist weg (Neubau)
		_karten_haar = null
		return
	if nah and _karten_haar == null:
		var bild := Engine.get_process_frames()
		if _karten_einrichtungen["bild"] != bild:
			_karten_einrichtungen["bild"] = bild
			_karten_einrichtungen["anzahl"] = 0
		if _karten_einrichtungen["anzahl"] >= KARTEN_EINRICHTEN_JE_BILD:
			return
		_karten_einrichtungen["anzahl"] += 1
		_karten_haar = haar_karten_einrichten(_karten_skelett)
		if _karten_haar == null:
			_karten_skelett = null       # keine (sichtbaren) Haarkarten: nichts zu rechnen
			return
		_karten_mat = _karten_haar.get("ziel")
	_karten_nah = nah
	_karten_haar.set("rechnen", nah)
	_karten_mat.set_shader_parameter("physik", 1.0 if nah else 0.0)
	if _karten_mat.next_pass is ShaderMaterial:     # (weicher Saum der Karten: zweiter Durchgang)
		(_karten_mat.next_pass as ShaderMaterial).set_shader_parameter("physik", 1.0 if nah else 0.0)
	if _karten_haar.has_meta("form_material"):
		(_karten_haar.get_meta("form_material") as ShaderMaterial).set_shader_parameter("physik", 1.0 if nah else 0.0)
	if nah:
		_karten_haar.call("zuruecksetzen")


## Richtet die Rechnung für die sichtbaren Haarkarten am Skelett ein; gibt den HaarStraenge-Knoten zurück (oder null)
static func haar_karten_einrichten(skelett: Skeleton3D) -> Node:
	var karten: MeshInstance3D = null
	for k in skelett.get_children():
		if k is MeshInstance3D and String(k.name).begins_with("Haarkarten") and (k as MeshInstance3D).visible:
			karten = k
			break
	if karten == null or karten.skin == null or not _straehnen_modul():
		return null
	var bind := Transform3D()
	for i in karten.skin.get_bind_count():
		if karten.skin.get_bind_name(i) == &"Head":
			bind = karten.skin.get_bind_pose(i)
	var punkte: PackedVector3Array = ClassDB.class_call_static(&"HaarStraenge", &"leithaare_aus_karten", karten.mesh, bind,
		KARTEN_PUNKTE)
	if punkte.is_empty():
		return null
	# Kopfkugel aus den Wurzeln (im Raum des Körpers, y oben): Mitte zwischen den äußersten Wurzeln, eine halbe
	# Kopfbreite unter der höchsten; dann in den Raum des Kopfknochens
	var unten := Vector3.INF
	var oben := -Vector3.INF
	var zurueck := bind.affine_inverse()
	for i in range(0, punkte.size(), KARTEN_PUNKTE):
		unten = unten.min(zurueck * punkte[i])
		oben = oben.max(zurueck * punkte[i])
	var r := (oben.x - unten.x) * 0.5
	var mitte := bind * Vector3((oben.x + unten.x) * 0.5, oben.y - r, (oben.z + unten.z) * 0.5)
	# Halbmesser: knapp unter dem kleinsten Abstand eines Leithaarpunkts (in Ruhe liegt keiner in der Kugel, sonst
	# drückte sie Strähnen vom Kopf ab)
	for q in punkte:
		r = minf(r, q.distance_to(mitte))
	var lang := karten.mesh.get_aabb().size.y > 0.32
	var haar: Node = ClassDB.instantiate("HaarStraenge")
	haar.name = "Kartenphysik"
	skelett.add_child(haar)
	# langes Haar hält seine Form an der Wurzel und weht zur Spitze, kurzes bewegt sich nur wenig. Gedämpft wird die
	# Bewegung gegenüber dem Kopf (11.12.2026, vorher 0,04: Die Spitzen schwangen beim Gehen mit 6 bis 13 Hz nach;
	# Messung tests/_stoff_unruhe.gd)
	var werte := {"form_wurzel": 0.6, "form_spitze": 0.12, "biegung": 0.4, "daempfung": 0.35} if not lang else \
		{"form_wurzel": 0.4, "form_spitze": 0.04, "biegung": 0.2, "daempfung": 0.2}
	if not haar.aufbauen(skelett, "Head", punkte, KARTEN_PUNKTE, werte):
		haar.free()
		return null
	haar.setze_kopfkugel(mitte, r * 0.95 - 0.004)    # (abzüglich des Abstands, den die Haare halten)
	# Hals, Schultern, Rücken: ebenso nie so dick, dass ein Leithaar in Ruhe darin läge (Haar im Nacken)
	var im_koerper := PackedVector3Array()
	for q in punkte:
		im_koerper.append(zurueck * q)
	for k: Array in [["neck_01", "Head", 0.055], ["clavicle_l", "upperarm_l", 0.065], ["clavicle_r", "upperarm_r", 0.065],
			["spine_03", "neck_01", 0.1]]:
		var ka := skelett.find_bone(k[0])
		var kb := skelett.find_bone(k[1])
		if ka < 0 or kb < 0:
			continue
		var a := skelett.get_bone_global_rest(ka).origin
		var b := skelett.get_bone_global_rest(kb).origin
		var dicke: float = k[2]
		for q in im_koerper:
			dicke = minf(dicke, q.distance_to(Geometry3D.get_closest_point_to_segment(q, a, b)) * 0.95 - 0.004)
		if dicke > 0.01:
			haar.kapsel(k[0], k[1], dicke)
	# eigenes Material je Figur (der Versatz ist je Figur anders)
	var mat := (karten.get_active_material(0) as ShaderMaterial).duplicate() as ShaderMaterial
	# der weiche Saum (zweiter Durchgang) folgt denselben Leithaaren
	if mat.next_pass is ShaderMaterial:
		var saum := (mat.next_pass as ShaderMaterial).duplicate() as ShaderMaterial
		saum.set_shader_parameter("leit_versatz", haar.call("versatz_textur"))
		saum.set_shader_parameter("leit_punkte", KARTEN_PUNKTE)
		mat.next_pass = saum
	karten.set_surface_override_material(0, mat)
	haar.set("ziel", mat)
	# die Haarform darunter folgt denselben Leithaaren (gleiche Textur, je Bild erneuert)
	var form := skelett.get_node_or_null("Haarform_" + String(karten.name).trim_prefix("Haarkarten_")) as MeshInstance3D
	if form != null and form.get_active_material(0) is ShaderMaterial:
		var mat_f := (form.get_active_material(0) as ShaderMaterial).duplicate() as ShaderMaterial
		form.set_surface_override_material(0, mat_f)
		mat_f.set_shader_parameter("leit_versatz", haar.call("versatz_textur"))
		mat_f.set_shader_parameter("leit_punkte", KARTEN_PUNKTE)
		haar.set_meta("form_material", mat_f)
	return haar


## Strähnenhaar ist noch in Arbeit (nicht freigegeben): nur mit HAAR_AN=1
static func _straehnen_an() -> bool:
	return ClassDB.class_exists("HaarStraenge") and OS.get_environment("HAAR_AN") != "" and OS.get_environment("HAAR_AUS") == ""


func _straehnen(skelett: Skeleton3D, ordner: String) -> void:
	if not _straehnen_an():
		return
	var st := _straehnen_info(ordner)
	if not st.has("punkte") or not FileAccess.file_exists(ordner + "/leithaare.bin"):
		return
	var punkte := _punkte_lesen(ordner + "/leithaare.bin")
	var lang: bool = st.get("lang", false)
	var haar := _straehnen_knoten(skelett, "Straehnen", st.get("farbe", [0.05, 0.035, 0.022]))
	var werte := {"form_wurzel": 0.5, "form_spitze": 0.12, "biegung": 0.5} if not lang else \
		{"form_wurzel": 0.35, "form_spitze": 0.005, "biegung": 0.12}
	if not haar.aufbauen(skelett, "Head", punkte, int(st["punkte"]), werte):
		haar.queue_free()
		return
	var km: Array = st.get("kopf_mitte", [0.0, 0.05, 0.06])
	haar.setze_kopfkugel(Vector3(km[0], km[1], km[2]), float(st.get("kopf_radius", 0.07)))
	haar.kapsel("neck_01", "Head", 0.055)
	haar.kapsel("clavicle_l", "upperarm_l", 0.065)
	haar.kapsel("clavicle_r", "upperarm_r", 0.065)
	haar.kapsel("spine_03", "neck_01", 0.1)
	var anzahl_h := int(OS.get_environment("HAAR_ANZAHL")) if OS.get_environment("HAAR_ANZAHL") != "" else (12000 if lang else 9000)
	haar.haare_erzeugen(anzahl_h, absi(hash(_name_text)))
	_haar = haar
	# die Hülle darunter dunkler (Tiefe im Haar)
	for k in skelett.get_children():
		if k is MeshInstance3D and String(k.name).begins_with("Haare"):
			var m := k as MeshInstance3D
			for i in m.mesh.get_surface_count():
				var basis := m.mesh.surface_get_material(i) as StandardMaterial3D
				if basis != null:
					var dunkel: StandardMaterial3D = basis.duplicate()
					dunkel.albedo_color = basis.albedo_color * Color(0.45, 0.45, 0.45)
					dunkel.roughness = 1.0
					dunkel.metallic_specular = 0.0          # matt: sonst glänzt die Hülle als Kappe durch
					dunkel.anisotropy_enabled = false
					m.set_surface_override_material(i, dunkel)


## Haut und Augen der realistischen Menschen: Licht scheint durch die Haut (Subsurface Scattering im Hautmodus, an
## Ohren und Nase stärker), Augen glänzen feucht. Die Materialien werden je Vorlage einmal angelegt und geteilt.
static var _haut_mats := {}
static func haut_verfeinern(modell: Node) -> void:
	for m: MeshInstance3D in modell.find_children("*", "MeshInstance3D", true, false):
		if m.mesh == null:
			continue
		for i in m.mesh.get_surface_count():
			var basis := m.mesh.surface_get_material(i) as StandardMaterial3D
			if basis == null or not basis.resource_name in ["Haut", "Augen", "Haare", "Bart", "Brauen", "Wimpern", "Haarkarten", "Bartkarten"]:
				continue
			if basis.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA:   # (weich überblendet: Wimpern des Baukastens)
				continue
			if not _haut_mats.has(basis.get_instance_id()):
				var neu: StandardMaterial3D = basis.duplicate()
				if basis.resource_name == "Haut":
					neu.subsurf_scatter_enabled = true
					neu.subsurf_scatter_skin_mode = true
					neu.subsurf_scatter_strength = 0.35
				elif basis.resource_name == "Augen":
					neu.roughness = 0.3
				else:
					# Haar: weiche Kanten statt harter Schnitte (Alpha zu Abdeckung), leichter Glanz entlang der Strähnen
					neu.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE_AND_TO_ONE
					neu.alpha_scissor_threshold = 0.3
					if basis.resource_name in ["Haare", "Haarkarten", "Bartkarten"]:
						neu.anisotropy_enabled = true
						neu.anisotropy = 0.4 if basis.resource_name == "Haare" else 0.6
					if basis.resource_name in ["Haarkarten", "Bartkarten"]:
						# Karten: Normalen der Fläche darunter (weich wie ein Volumen), kein harter Glanz
						neu.specular_mode = BaseMaterial3D.SPECULAR_SCHLICK_GGX
						neu.metallic_specular = 0.35
				_haut_mats[basis.get_instance_id()] = neu
			m.set_surface_override_material(i, _haut_mats[basis.get_instance_id()])


static var _vorladen_gestartet := false
## Alle realistischen Menschen im Hintergrund laden (einmal, beim ersten Bedarf).
static func _menschen_vorladen() -> void:
	if _vorladen_gestartet:
		return
	_vorladen_gestartet = true
	var namen: Array = MENSCHEN_MAENNER + MENSCHEN_FRAUEN
	for liste: Array in MENSCHEN_BERUF.values():
		for teil: Array in liste:
			namen += teil
	for n: String in namen:
		var pfad := MENSCHEN + n + "/" + n + ".gltf"
		if ResourceLoader.exists(pfad) and not _szenen.has(pfad):
			ResourceLoader.load_threaded_request(pfad)
			if ResourceLoader.exists(_stoff_daten_pfad(pfad)):
				ResourceLoader.load_threaded_request(_stoff_daten_pfad(pfad))


static func _stoff_daten_pfad(modell: String) -> String:
	return modell.get_base_dir() + "/stoff_daten.res"


## Daten der Stoffquellen aus der Datei dem Modul vorgeben (werkzeuge/stoff_daten.gd). Sonst liest der Stoff sie beim
## ersten Mal von der Grafikkarte zurück und wartet dafür eine ganze Bildzeit der Grafikkarte (Messung 24.11.2026).
## Passt eine Angabe nicht zum Modell, nimmt das Modul sie nicht an und liest wie früher zurück.
static func stoff_daten_vorgeben(modell: String, skelett: Skeleton3D) -> void:
	var pfad := _stoff_daten_pfad(modell)
	var daten: Resource
	if ResourceLoader.load_threaded_get_status(pfad) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
		daten = ResourceLoader.load_threaded_get(pfad)
	elif ResourceLoader.exists(pfad):
		daten = load(pfad)
	if daten == null or not daten.has_meta("teile"):
		return
	var teile: Dictionary = daten.get_meta("teile")
	var stoff: Object = ClassDB.instantiate("Stoff")
	for teil: String in teile:
		var m := skelett.get_node_or_null(teil) as MeshInstance3D
		if m != null and m.mesh != null:
			stoff.call("quelle_vorgeben", m.mesh, teile[teil])
	stoff.free()


## Die Animationen für die MakeHuman-Körper: ohne Positionsspuren außer Wurzel und Becken, sonst zögen sie die
## Gelenke auf die Proportionen der Quaternius-Figur.
static func _animationen_mensch() -> AnimationLibrary:
	if _bibliothek_mensch == null:
		var bib := _animationen()
		if bib == null:
			return null
		_bibliothek_mensch = AnimationLibrary.new()
		for n in bib.get_animation_list():
			var an: Animation = bib.get_animation(n).duplicate(true)
			for t in range(an.get_track_count() - 1, -1, -1):
				if an.track_get_type(t) == Animation.TYPE_POSITION_3D:
					var pfad := String(an.track_get_path(t))
					if not (pfad.ends_with(":root") or pfad.ends_with(":pelvis")):
						an.remove_track(t)
			_bibliothek_mensch.add_animation(n, an)
	return _bibliothek_mensch


## Vom Grundkörper nur Kopf und Hals behalten: Dreiecke, deren Ecken alle überwiegend an Kopf- oder Halsknochen
## hängen. Einmal je Mesh berechnet und für alle Figuren geteilt.
static func _nur_kopf(mesh: Mesh, skin: Skin, skelett: Skeleton3D) -> Mesh:
	if _koepfe.has(mesh):
		return _koepfe[mesh]
	var behalten := {}
	for b in skin.get_bind_count():
		var name_ := String(skin.get_bind_name(b))
		if name_ == "":
			name_ = skelett.get_bone_name(skin.get_bind_bone(b))
		if name_ in ["Head", "neck_01"]:
			behalten[b] = true
	var neu := ImporterMesh.new()     # damit die Köpfe Detailstufen bekommen wie die importierte Kleidung
	for f in mesh.get_surface_count():
		var arr := mesh.surface_get_arrays(f)
		var knochen: PackedInt32Array = arr[Mesh.ARRAY_BONES]
		var gewichte: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
		var je := knochen.size() / maxi(1, (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		var neu_idx := PackedInt32Array()
		for t in range(0, idx.size(), 3):
			if _am_kopf(idx[t], je, knochen, gewichte, behalten) and _am_kopf(idx[t + 1], je, knochen, gewichte, behalten) \
					and _am_kopf(idx[t + 2], je, knochen, gewichte, behalten):
				neu_idx.append(idx[t])
				neu_idx.append(idx[t + 1])
				neu_idx.append(idx[t + 2])
		arr[Mesh.ARRAY_INDEX] = neu_idx
		for c in [Mesh.ARRAY_CUSTOM0, Mesh.ARRAY_CUSTOM1, Mesh.ARRAY_CUSTOM2, Mesh.ARRAY_CUSTOM3]:
			arr[c] = null
		var flags: int = mesh.surface_get_format(f) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS
		neu.add_surface(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, mesh.surface_get_material(f), "", flags)
	neu.generate_lods(25.0, 60.0, [])
	var fertig := neu.get_mesh()
	_koepfe[mesh] = fertig
	return fertig


static func _am_kopf(v: int, je: int, knochen: PackedInt32Array, gewichte: PackedFloat32Array, behalten: Dictionary) -> bool:
	var bester := -1
	var g := -1.0
	for k in je:
		if gewichte[v * je + k] > g:
			g = gewichte[v * je + k]
			bester = knochen[v * je + k]
	return behalten.has(bester)


## Waffe (Säbel, Muskete, Klinge eines Gegners) in die rechte Hand: der Knoten hängt an einem Griff am Handknochen,
## seine eigene Drehung (Ausholen, Blocken in kampf.gd) bleibt frei. Die Klinge zeigt beim Knoten nach -z.
func halte(waffe: Node3D) -> void:
	if einfach or waffe == null:
		return
	if not waffe in _gehalten:
		_gehalten.append(waffe)
	if _modell != null:
		_halte_alle()


func _halte_alle() -> void:
	if _modell == null:
		return
	var skelett: Skeleton3D = _modell.get_node("Armature/Skeleton3D")
	var griff := skelett.get_node_or_null("Waffenhand/Griff")
	if griff == null:
		var halter := BoneAttachment3D.new()
		halter.name = "Waffenhand"
		halter.bone_name = "hand_r"
		skelett.add_child(halter)
		griff = Node3D.new()
		griff.name = "Griff"
		griff.position = Vector3(0.0, 0.09, 0.03)
		griff.rotation = Vector3(PI / 2.0, 0.0, 0.0)   # -z der Waffe zeigt aus der Faust (+y der Hand)
		halter.add_child(griff)
	for w in _gehalten:
		if is_instance_valid(w) and w.get_parent() != griff:
			w.get_parent().remove_child(w)
			griff.add_child(w)
			w.position = Vector3.ZERO


## Fackel oder Schwert der Haltung in die rechte Hand (vorheriges entfernen)
func _setze_handding() -> void:
	var skelett: Skeleton3D = _modell.get_node("Armature/Skeleton3D")
	var alt := skelett.get_node_or_null("Handding")
	if alt:
		alt.free()
	if haltung in ["fackel", "schwert"]:
		_in_hand(skelett, haltung)
		_faerben()
		_sichtweiten()
	elif haltung == "arbeiten" and werkzeug() != "":
		_in_hand(skelett, werkzeug())
		_faerben()
		_sichtweiten()


## Leib für ANIMA (Stufe 4 von PERSONA): Wärme der Kleidung (0 Hemd … 1 Mantel), Last (Anteil dessen, was die Person
## tragen kann) und gemessenes Gehtempo. Temperatur, Wind und Tageszeit ergänzt autoload/anima.gd aus EDEN.
const KLEIDUNG_WAERME := {"kittel": 0.35, "kittel_pullover": 0.5, "fischer": 0.55, "kleid": 0.4, "kleid_blau": 0.4,
	"kleid_rot": 0.4, "magd": 0.4, "koch": 0.3, "schmied": 0.3, "moench": 0.75, "wache": 0.65, "wache_frau": 0.6,
	"amtsrock": 0.6, "amtsrock_braun": 0.6, "komtur": 0.75}
const LASTEN := {"eimer": 0.6, "kiste": 0.7, "holz": 0.5, "sack": 0.8}
var _kleidung_waerme := 0.45
func leib() -> Dictionary:
	return {"kleidung": clampf(_kleidung_waerme, 0.0, 1.0), "last": float(LASTEN.get(getragen, 0.0)), "tempo": _tempo}


## Etwas in der linken Hand tragen (Leute mit Arbeitsgängen, person.gd): "eimer" (mit Wasser), "kiste", "holz"
## (Scheite unter dem Arm), "sack"; "" legt es ab
var getragen := ""
func trage(was: String) -> void:
	getragen = was
	if _modell == null:
		return
	var skelett: Skeleton3D = _modell.get_node_or_null("Armature/Skeleton3D")
	if skelett == null:
		return
	var alt := skelett.get_node_or_null("Tragding")
	if alt:
		alt.free()
	if was == "":
		return
	var halter := BoneAttachment3D.new()
	halter.name = "Tragding"
	halter.bone_name = "hand_l"
	skelett.add_child(halter)
	var teile: Array = []        # [Mesh, Ort, Stoff]; lokal +y zeigt zu den Fingern (hinab)
	match was:
		"eimer":
			var z := CylinderMesh.new()
			z.top_radius = 0.15
			z.bottom_radius = 0.12
			z.height = 0.27
			z.radial_segments = 12
			teile.append([z, Vector3(0, 0.3, 0), "holz"])
			var w := CylinderMesh.new()
			w.top_radius = 0.135
			w.bottom_radius = 0.135
			w.height = 0.01
			teile.append([w, Vector3(0, 0.19, 0), "wasser"])
			teile.append([_quader(Vector3(0.3, 0.015, 0.015)), Vector3(0, 0.04, 0), "eisen"])
		"kiste":
			teile.append([_quader(Vector3(0.4, 0.3, 0.3)), Vector3(0, 0.2, 0.12), "holz"])
		"sack":
			var k := SphereMesh.new()
			k.radius = 0.2
			k.height = 0.5
			teile.append([k, Vector3(0, 0.28, 0.05), "leinen"])
		"holz":
			for i in 4:
				var sch := CylinderMesh.new()
				sch.top_radius = 0.05
				sch.bottom_radius = 0.05
				sch.height = 0.45
				sch.radial_segments = 6
				teile.append([sch, Vector3((i % 2) * 0.1 - 0.05, 0.12, 0.08 + (i / 2) * 0.09), "holz"])
	for t: Array in teile:
		var m := MeshInstance3D.new()
		m.mesh = t[0]
		m.position = t[1]
		if was == "holz":
			m.rotation.x = PI / 2.0
		m.set_meta("stoff", t[2])
		halter.add_child(m)
	_faerben()
	_sichtweiten()


## Werkzeug bei der Arbeit (Haltung "arbeiten"): nach Beruf und Name
func werkzeug() -> String:
	var n := _name_text.to_lower()
	for e: Array in [["holzhacker", "axt"], ["hinnerk scheit", "axt"], ["zimmermann", "hammer"], ["lehrling", "hammer"],
			["steinmetz", "hammer"], ["schmied", "hammer"], ["gärtner", "hacke"], ["kaplan", "buch"], ["schreiber", "buch"],
			["küster", "buch"], ["koch", "loeffel"], ["bäcker", "loeffel"], ["magd", "besen"], ["knecht", "forke"],
			["fischer", "netz"], ["stallknecht", "forke"]]:
		if e[0] in n:
			return e[1]
	match beruf:
		"schmied", "zeugwart":
			return "hammer"
		"magd":
			return "besen"
		"koch":
			return "loeffel"
		"knecht":
			return "forke"
		"geistlich":
			return "buch"
	return ""


## Fackel, Schwert oder Werkzeug in der rechten Hand
func _in_hand(skelett: Skeleton3D, was: String) -> void:
	var halter := BoneAttachment3D.new()
	halter.name = "Handding"
	halter.bone_name = "hand_r"
	skelett.add_child(halter)
	var teile: Array = []
	if was == "fackel":
		teile = [[Vector3(0.025, 0.55, 0.025), Vector3(0, 0.12, 0), "holz"], [Vector3(0.07, 0.12, 0.07), Vector3(0, 0.42, 0), "glut"]]
		var licht := OmniLight3D.new()
		licht.light_color = Color(1.0, 0.65, 0.35)
		licht.light_energy = 1.2
		licht.omni_range = 6.0
		licht.position = Vector3(0, 0.55, 0)
		licht.set_meta("lumen_art", "fackel")
		halter.add_child(licht)
	elif was == "schwert":
		teile = [[Vector3(0.035, 0.18, 0.035), Vector3(0, 0.02, 0), "griff"], [Vector3(0.2, 0.03, 0.04), Vector3(0, 0.12, 0), "eisen"],
			[Vector3(0.05, 0.8, 0.012), Vector3(0, 0.53, 0), "eisen"]]
	else:
		# Werkzeug: Stiel entlang der Hand (lokal y), gehalten etwas unter der Mitte
		match was:
			"hammer":
				teile = [[Vector3(0.03, 0.34, 0.03), Vector3(0, 0.1, 0), "holz"], [Vector3(0.05, 0.05, 0.13), Vector3(0, 0.27, 0.0), "eisen"]]
			"axt":
				teile = [[Vector3(0.035, 0.7, 0.035), Vector3(0, 0.2, 0), "holz"], [Vector3(0.025, 0.1, 0.16), Vector3(0, 0.5, 0.07), "eisen"]]
			"hacke":
				teile = [[Vector3(0.03, 1.1, 0.03), Vector3(0, 0.3, 0), "holz"], [Vector3(0.12, 0.03, 0.16), Vector3(0, 0.84, 0.07), "eisen"]]
			"forke":
				teile = [[Vector3(0.03, 1.2, 0.03), Vector3(0, 0.35, 0), "holz"], [Vector3(0.18, 0.03, 0.03), Vector3(0, 0.95, 0), "eisen"]]
				for z: float in [-0.07, 0.0, 0.07]:
					teile.append([Vector3(0.012, 0.22, 0.012), Vector3(z, 1.07, 0), "eisen"])
			"besen":
				teile = [[Vector3(0.03, 1.2, 0.03), Vector3(0, 0.25, 0), "holz"], [Vector3(0.12, 0.3, 0.12), Vector3(0, 0.95, 0), "stroh"]]   # lokal +y zeigt zu den Fingern (hinab)
			"loeffel":
				teile = [[Vector3(0.02, 0.45, 0.02), Vector3(0, 0.12, 0), "holz"], [Vector3(0.07, 0.09, 0.025), Vector3(0, 0.37, 0), "holz"]]
			"buch":
				teile = [[Vector3(0.17, 0.23, 0.045), Vector3(0, 0.08, 0.06), "leder"], [Vector3(0.155, 0.215, 0.05), Vector3(0.008, 0.08, 0.06), "leinen"]]
			"netz":
				teile = [[Vector3(0.25, 0.4, 0.05), Vector3(0, -0.12, 0.05), "netz"]]
	for t: Array in teile:
		var m := MeshInstance3D.new()
		m.mesh = _quader(t[0])
		m.position = t[1]
		m.set_meta("stoff", t[2])
		halter.add_child(m)


## Welche Kopfbedeckung der Beruf mit sich bringt ("" keine)
func _kopfbedeckung(w: bool) -> String:
	match beruf:
		"magd":
			return "kopftuch" if w else ""
		"koch":
			return "muetze"
		"wache":
			return "eisenhut"
		"fischer", "knecht":
			return "strohhut"
		"haendler":
			return "haube" if w else ""
	# Frauen und Mädchen um 1750 tragen das Haar bedeckt: meist Leinenhaube, sonst Kopftuch
	# (die festen Körper aus dem Vorrat, PERSONA_AUS=1, behalten zum Vergleich ihr langes Haar: einige ohne)
	if w and realistisch:
		var r := absi(hash(_name_text + "kopf")) % 100
		if not _persona_an():
			return "" if beruf == "kind" or r >= 80 else ("haube" if r < 60 else "kopftuch")
		return "haube" if r < 70 else "kopftuch"
	return ""


func _kopftuch_farbe() -> Color:
	var farben := [Color(0.82, 0.78, 0.68), Color(0.55, 0.2, 0.15), Color(0.3, 0.38, 0.5), Color(0.6, 0.55, 0.3)]
	return farben[absi(hash(_name_text + "t")) % farben.size()]


## Ein Teil am Knochen befestigen; ort und dreh sind im Raum des Skeletts gemeint (Blick nach +z), der Halter
## rechnet sie in den Raum des Knochens um, damit das Teil der Bewegung folgt.
func _anhaengen(skelett: Skeleton3D, knochen: String, mesh: Mesh, stoff: String, ort: Vector3, dreh := Basis()) -> void:
	var i := skelett.find_bone(knochen)
	if i < 0:
		return
	var halter := skelett.get_node_or_null("Zubehoer_" + knochen) as BoneAttachment3D
	if halter == null:
		halter = BoneAttachment3D.new()
		halter.name = "Zubehoer_" + knochen
		halter.bone_name = knochen
		skelett.add_child(halter)
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.set_meta("stoff", stoff)
	m.transform = _knochen_bindung(skelett, knochen).affine_inverse() * Transform3D(dreh, ort)
	halter.add_child(m)


func _knochen_ort(skelett: Skeleton3D, knochen: String) -> Vector3:
	return _knochen_bindung(skelett, knochen).origin if skelett.find_bone(knochen) >= 0 else Vector3.ZERO


## Lage eines Knochens, in der die Haut gebunden ist (Raum des Skeletts). Beim Figurenbaukasten weicht sie von der
## Ruhelage ab (der Kopfknochen liegt etwa 9 cm anders); Zubehör, das nach der Ruhelage saß, schwebte deshalb neben
## dem Körper. Ohne Haut mit Bindung (alte Modelle) die Ruhelage.
func _knochen_bindung(skelett: Skeleton3D, knochen: String) -> Transform3D:
	var koerper := skelett.get_node_or_null("Koerper") as MeshInstance3D
	if koerper != null and koerper.skin != null:
		for b in koerper.skin.get_bind_count():
			if koerper.skin.get_bind_name(b) == StringName(knochen):
				return koerper.skin.get_bind_pose(b).affine_inverse()
	var i := skelett.find_bone(knochen)
	return skelett.get_bone_global_rest(i) if i >= 0 else Transform3D()


## Kleidung und Zubehör nach Beruf: Schürzen, Kopftuch, Helm, Hüte, Wappenrock, Talar, Gürteltasche
func _zubehoer(skelett: Skeleton3D, w: bool) -> void:
	var becken := _knochen_ort(skelett, "pelvis")
	var brust := _knochen_ort(skelett, "spine_03")
	var kopf := _knochen_ort(skelett, "Head")
	var h := absi(hash(_name_text))
	var kasten := func(groesse_: Vector3) -> BoxMesh:
		var b := BoxMesh.new()
		b.size = groesse_
		return b
	# Realistische Menschen tragen Berufskleidung aus Stoff (Körper aus MENSCHEN_BERUF); wo es keinen gibt, bleibt es
	# beim Kittel: keine starren Platten als Schürze, Wappenrock oder Talar (sahen aus wie aufgeklebt)
	var platten := beruf
	if _stoff_ueber or (realistisch and beruf != "kind" and beruf != "haendler"):
		platten = ""
	match platten:
		"schmied", "zeugwart":
			_anhaengen(skelett, "spine_02", kasten.call(Vector3(0.4, 0.95, 0.02)), "leder", Vector3(0, brust.y - 0.42, 0.16))
			_anhaengen(skelett, "spine_03", kasten.call(Vector3(0.36, 0.02, 0.02)), "leder", Vector3(0, brust.y + 0.05, 0.15))
		"koch", "magd":
			_anhaengen(skelett, "pelvis", kasten.call(Vector3(0.38, 0.6, 0.015)), "leinen", Vector3(0, becken.y - 0.26, 0.14))
		"wache", "ritter":
			for seite: float in [1.0, -1.0]:
				_anhaengen(skelett, "spine_02", kasten.call(Vector3(0.42, 0.85, 0.02)), "wappen",
					Vector3(0, brust.y - 0.3, 0.155 * seite))
			_anhaengen(skelett, "spine_02", kasten.call(Vector3(0.12, 0.16, 0.012)), "zeichen", Vector3(0, brust.y - 0.05, 0.168))
		"geistlich":
			var talar := CylinderMesh.new()
			talar.top_radius = 0.2
			talar.bottom_radius = 0.34
			talar.height = becken.y - 0.05
			talar.radial_segments = 14
			_anhaengen(skelett, "pelvis", talar, "talar", Vector3(0, becken.y / 2.0 + 0.02, 0))
		"haendler":
			_anhaengen(skelett, "pelvis", kasten.call(Vector3(0.13, 0.16, 0.06)), "leder", Vector3(0.2, becken.y - 0.05, 0.06))
	# Gürteltasche bei manchen anderen auch
	if beruf in ["", "knecht", "fischer"] and h % 3 == 0:
		_anhaengen(skelett, "pelvis", kasten.call(Vector3(0.12, 0.14, 0.06)), "leder", Vector3(-0.2, becken.y - 0.05, 0.05))
	# Kopfbedeckungen nach der gemessenen Kopfform (Mitte des Schädels auf Stirnhöhe, Breite und Tiefe)
	var kf := _kopf_form(skelett)
	var oben: float = kf["oben"]
	var mitte: Vector3 = kf["mitte"]
	var vor := func(y: float, z: float) -> Vector3:      # Ort über der Kopfmitte (z nach vorn)
		return Vector3(mitte.x, y, mitte.z + z)
	match _kopfbedeckung(w):
		"kopftuch":
			# Leinentuch eng um den Schädel (aus der Haut gemessen): vorn am Haaransatz, über den Ohren, hinten bis
			# in den Nacken, dort geknotet; das Haar ist darunter hochgebunden (Haarhülle aus). Vorher ein Drehkörper
			# mit Zipfel: Er stand wie ein Fes auf dem Kopf.
			# (X4d) locker gebunden: hinten etwas Bausch und Falten, sonst lag es an wie eine Badekappe
			var tuch := _kopfhuelle(skelett, mitte, 0.006, 86.0, 114.0, 160.0, 0.012)
			if tuch != null:
				_huelle_anhaengen(skelett, tuch, "kopftuch")
				var knoten := SphereMesh.new()
				knoten.radius = 0.02
				knoten.height = 0.026
				knoten.radial_segments = 12
				knoten.rings = 6
				_huelle_anhaengen(skelett, tuch, "kopftuch", knoten, _huelle_punkt(tuch, 180.0, 150.0, 0.004), 180.0, 150.0)
			else:
				_anhaengen(skelett, "Head", _drehkoerper(_hutprofil("tuch"), kf["rx"], kf["rz"]), "kopftuch",
					vor.call(oben - KOPF_STIRN - 0.008, -0.01), Basis(Vector3.RIGHT, deg_to_rad(-34)))
		"muetze":
			_anhaengen(skelett, "Head", _drehkoerper(_hutprofil("muetze"), kf["rx"], kf["rz"]), "leinen", mitte)
		"eisenhut":
			# etwas länger als breit (wie ein Kopf) und etwas nach hinten gesetzt, sonst sticht der Hinterkopf durch
			_anhaengen(skelett, "Head", _eisenhut(), "eisen", vor.call(oben - 0.072, -0.012),
				Basis().scaled(Vector3(1.04, 1.0, 1.1)))
			# Polsterhaube aus Leinen darunter: bedeckt Scheitel, Hinterkopf und Ohren, das Gesicht bleibt frei
			var haube := SphereMesh.new()
			haube.radius = 0.1
			haube.height = 0.1
			haube.is_hemisphere = true
			haube.radial_segments = 24
			haube.rings = 8
			_anhaengen(skelett, "Head", haube, "leinen", vor.call(oben - 0.112, -0.012),
				Basis(Vector3.RIGHT, deg_to_rad(-38)).scaled(Vector3(0.95, 1.25, 1.12)))
		"strohhut":
			_anhaengen(skelett, "Head", _drehkoerper(_hutprofil("strohhut"), kf["rx"], kf["rz"]), "stroh", mitte)
		"haube":
			# Leinenhaube: über die Ohren, ohne Knoten
			# (X4d: vorher nur eng anliegend wie eine Badekappe) Leinenhaube um 1750: Kopfteil hinten gebauscht und
			# eingereiht, vorn ein Band, ums Gesicht eine gekräuselte Rüsche
			var haube_tuch := _kopfhuelle(skelett, mitte, 0.007, 84.0, 126.0, 148.0, 0.022, 0.026)
			if haube_tuch != null:
				_huelle_anhaengen(skelett, haube_tuch, "leinen")
			else:
				_anhaengen(skelett, "Head", _drehkoerper(_hutprofil("tuch"), kf["rx"], kf["rz"]), "leinen",
					vor.call(oben - KOPF_STIRN - 0.02, -0.005), Basis(Vector3.RIGHT, deg_to_rad(-16)))


## Oberkante des Kopfes im Raum des Skeletts: bei realistischen Menschen der Scheitel des Körpers (ohne Haare), sonst
## wie bisher 12 cm über dem Kopfknochen (Quaternius)
func _kopf_oben(skelett: Skeleton3D) -> float:
	var koerper := skelett.get_node_or_null("Koerper") as MeshInstance3D
	if koerper != null and koerper.mesh != null:
		return koerper.mesh.get_aabb().end.y
	return _knochen_ort(skelett, "Head").y + 0.12


## Form des Kopfes für Kopfbedeckungen (Raum des Skeletts): oben (Scheitel), mitte (Mitte des Schädels auf Stirnhöhe)
## und die Halbachsen rx (Breite), rz (Tiefe) dort, mit etwas Platz für das Haar. Bei realistischen Menschen aus der
## Haut gemessen: Die Köpfe des Figurenbaukastens sitzen anders über dem Kopfknochen als die alten, ein fester Versatz
## setzte Hüte und Hauben zu weit nach hinten.
const KOPF_STIRN := 0.075        # Stirnband einer Kopfbedeckung unter dem Scheitel
func _kopf_form(skelett: Skeleton3D) -> Dictionary:
	var oben := _kopf_oben(skelett)
	var kopf := _knochen_ort(skelett, "Head")
	var form := {"oben": oben, "mitte": Vector3(kopf.x, oben - KOPF_STIRN, kopf.z), "rx": 0.08, "rz": 0.1}
	var koerper := skelett.get_node_or_null("Koerper") as MeshInstance3D
	if koerper == null or koerper.mesh == null:
		return form
	var lo := Vector3(INF, 0, INF)
	var hi := Vector3(-INF, 0, -INF)
	var y0 := oben - KOPF_STIRN
	for p: Vector3 in koerper.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if absf(p.y - y0) < 0.008 and absf(p.x - kopf.x) < 0.14 and absf(p.z - kopf.z) < 0.2:
			lo = lo.min(p)
			hi = hi.max(p)
	if lo.x < hi.x:
		form["mitte"] = Vector3((lo.x + hi.x) * 0.5, y0, (lo.z + hi.z) * 0.5)
		form["rx"] = (hi.x - lo.x) * 0.5 + 0.007
		form["rz"] = (hi.z - lo.z) * 0.5 + 0.007
	return form


## Eng anliegende Hülle aus Tuch um den Schädel (Kopftuch, Haube), aus der Haut des Körpers gemessen: Um die Mitte
## (Stirnhöhe) wird in Kugelkoordinaten je Zelle der größte Hautabstand gesammelt, Lücken aufgefüllt und geglättet,
## dazu ein Abstand für Haar und Stoff. Die Hülle reicht von oben bis zum Polarwinkel (Grad, 0 = Scheitel, 90 = Höhe
## der Mitte) vorn, seitlich und hinten, dazwischen weich übergeblendet; am Rand ein schmaler Umschlag nach innen.
## Ursprung in der Mitte, Raum des Skeletts. null ohne vermessbaren Körper.
const HUELLE_AZ := 48
const HUELLE_POL := 30
const HUELLE_MAX := 165.0
func _kopfhuelle(skelett: Skeleton3D, mitte: Vector3, abstand: float, vorn: float, seite: float, hinten: float,
		bausch := 0.0, ruesche := 0.0) -> ArrayMesh:
	var koerper := skelett.get_node_or_null("Koerper") as MeshInstance3D
	if koerper == null or koerper.mesh == null:
		return null
	var haut := koerper.mesh.surface_get_arrays(0)
	var r := PackedFloat32Array()
	r.resize(HUELLE_AZ * (HUELLE_POL + 1))
	var qi := PackedInt32Array()          # je Zelle die Hautecke, deren Knochengewichte die Hülle übernimmt
	qi.resize(r.size())
	qi.fill(-1)
	var hv: PackedVector3Array = haut[Mesh.ARRAY_VERTEX]
	for e in hv.size():
		var d := hv[e] - mitte
		var l := d.length()
		if l > 0.17 or l < 0.03:
			continue
		var th := rad_to_deg(acos(clampf(d.y / l, -1.0, 1.0)))
		if th > HUELLE_MAX + 6.0:
			continue
		var j := clampi(roundi(th / HUELLE_MAX * HUELLE_POL), 0, HUELLE_POL)
		var i := posmod(roundi(atan2(d.x, d.z) / TAU * HUELLE_AZ), HUELLE_AZ)
		if l > r[j * HUELLE_AZ + i]:
			r[j * HUELLE_AZ + i] = l
			qi[j * HUELLE_AZ + i] = e
	# Lücken füllen: von den Nachbarn, die schon einen Wert haben
	for _runde in 12:
		var neu := r.duplicate()
		var fehlt := 0
		for j in HUELLE_POL + 1:
			for i in HUELLE_AZ:
				if r[j * HUELLE_AZ + i] > 0.0:
					continue
				var summe := 0.0
				var n := 0
				for dj: int in [-1, 0, 1]:
					for di: int in [-1, 0, 1]:
						var jj := j + dj
						if jj < 0 or jj > HUELLE_POL:
							continue
						var v := r[jj * HUELLE_AZ + posmod(i + di, HUELLE_AZ)]
						if v > 0.0:
							summe += v
							n += 1
				if n > 0:
					neu[j * HUELLE_AZ + i] = summe / n
					for di: int in [-1, 1, 0]:
						for dj: int in [-1, 1, 0]:
							var z := clampi(j + dj, 0, HUELLE_POL) * HUELLE_AZ + posmod(i + di, HUELLE_AZ)
							if r[z] > 0.0 and qi[z] >= 0:
								qi[j * HUELLE_AZ + i] = qi[z]
				else:
					fehlt += 1
		r = neu
		if fehlt == 0:
			break
	# Glätten, ohne unter die Haut zu fallen (Tuch spannt über Mulden)
	var roh := r.duplicate()
	for _runde in 4:
		var neu := r.duplicate()
		for j in HUELLE_POL + 1:
			for i in HUELLE_AZ:
				var summe := 0.0
				var n := 0
				for dj: int in [-1, 0, 1]:
					var jj := clampi(j + dj, 0, HUELLE_POL)
					for di: int in [-1, 0, 1]:
						summe += r[jj * HUELLE_AZ + posmod(i + di, HUELLE_AZ)]
						n += 1
				neu[j * HUELLE_AZ + i] = maxf(summe / n, roh[j * HUELLE_AZ + i])
		r = neu
	# unterhalb der Ohren fällt Tuch gerade herab statt sich über Nacken und Schultern zu weiten
	for j in range(1, HUELLE_POL + 1):
		if float(j) * HUELLE_MAX / HUELLE_POL > 110.0:
			for i in HUELLE_AZ:
				r[j * HUELLE_AZ + i] = minf(r[j * HUELLE_AZ + i], r[(j - 1) * HUELLE_AZ + i] + 0.004)
	var mesh_r := func(az: float, pol: float) -> float:     # bilinear in den Zellen, Grad
		var fj := clampf(pol / HUELLE_MAX * HUELLE_POL, 0.0, float(HUELLE_POL))
		var fi := posmod(az / 360.0 * HUELLE_AZ, float(HUELLE_AZ))
		var j0 := mini(int(fj), HUELLE_POL - 1)
		var i0 := int(fi) % HUELLE_AZ
		var tj := fj - j0
		var ti := fi - int(fi)
		var a := lerpf(r[j0 * HUELLE_AZ + i0], r[j0 * HUELLE_AZ + (i0 + 1) % HUELLE_AZ], ti)
		var b := lerpf(r[(j0 + 1) * HUELLE_AZ + i0], r[(j0 + 1) * HUELLE_AZ + (i0 + 1) % HUELLE_AZ], ti)
		return lerpf(a, b, tj)
	var richtung := func(az: float, pol: float) -> Vector3:
		var t := deg_to_rad(pol)
		var w := deg_to_rad(az)
		return Vector3(sin(t) * sin(w), cos(t), sin(t) * cos(w))
	var seg := HUELLE_AZ * (2 if bausch > 0.0 else 1)      # Kräuselfalten brauchen feinere Teilung
	var ringe := 16
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hb: PackedInt32Array = haut[Mesh.ARRAY_BONES] if haut[Mesh.ARRAY_BONES] != null else PackedInt32Array()
	var hg: PackedFloat32Array = haut[Mesh.ARRAY_WEIGHTS] if haut[Mesh.ARRAY_WEIGHTS] != null else PackedFloat32Array()
	var je := hb.size() / maxi(1, hv.size())
	var gebunden := je in [4, 8] and koerper.skin != null
	if je == 8:
		st.set_skin_weight_count(SurfaceTool.SKIN_8_WEIGHTS)
	var gewicht := func(az: float, pol: float) -> void:     # Knochengewichte der nächsten gemessenen Hautecke
		var z := clampi(roundi(pol / HUELLE_MAX * HUELLE_POL), 0, HUELLE_POL) * HUELLE_AZ + posmod(roundi(az / 360.0 * HUELLE_AZ), HUELLE_AZ)
		var e := maxi(qi[z], 0)
		st.set_bones(hb.slice(e * je, e * je + je))
		st.set_weights(hg.slice(e * je, e * je + je))
	# Bausch (Haube): das Kopfteil steht hinten und oben vom Schädel ab und ist in Falten eingereiht; vorn am Band
	# liegt die Haube an. Rüsche: ein gekräuselter Streifen am Rand, der ums Gesicht absteht und nach hinten ausläuft.
	var punkt := func(az: float, pol: float, grenze: float, vh: float) -> Vector3:
		var r_ := float(mesh_r.call(az, pol)) + abstand
		if bausch > 0.0:
			# Bausch um den Hinterkopf (Richtung hinten, etwas über der Mitte), zum Band und zum Scheitel hin flach;
			# eingereiht: Falten strahlen vom Band aus und verlaufen zum Boden hin
			var achse: Vector3 = richtung.call(180.0, 95.0)
			var wb := pow(maxf(0.0, (richtung.call(az, pol) as Vector3).dot(achse) * 0.5 + 0.5), 2.5) \
				* (1.0 - smoothstep(grenze - 22.0, grenze - 2.0, pol))
			var falte := sin(deg_to_rad(az) * 26.0 + sin(deg_to_rad(pol) * 3.0) * 1.3) * smoothstep(0.15, 0.6, wb) * smoothstep(8.0, 35.0, pol)
			r_ += bausch * wb + 0.004 * falte
		return richtung.call(az, pol) * r_
	var spalten: Array = []           # je Spalte die Punkte von oben bis zum Rand (und zurück bei Umschlag/Rüsche)
	var pole: Array = []
	for i in seg + 1:
		var az := 360.0 * float(i) / float(seg)
		var vh := 0.5 - 0.5 * cos(deg_to_rad(az))        # 0 vorn, 1 hinten
		var grenze := lerpf(vorn, seite, minf(vh * 2.0, 1.0)) if vh < 0.5 else lerpf(seite, hinten, vh * 2.0 - 1.0)
		var pkte: Array = []
		var pl: Array = []
		for k in ringe + 1:
			var pol := grenze * float(k) / float(ringe)
			pkte.append(punkt.call(az, pol, grenze, vh))
			pl.append(pol)
		var rand: Vector3 = pkte[ringe]
		var oberhalb: Vector3 = punkt.call(az, grenze - 6.0, grenze, vh)
		var laenge := ruesche * (1.0 - 0.8 * smoothstep(0.35, 0.85, vh))
		if laenge > 0.0:
			# Rüsche: drei Reihen nach außen (in Fortsetzung des Tuchs, aufgestellt), gewellt, und 2 mm innen zurück,
			# damit der Streifen von beiden Seiten Stoff zeigt
			var aussen := rand.normalized()
			var weiter := (rand - oberhalb).normalized()
			var d := (weiter * 0.45 + aussen * 0.9).normalized()
			var welle := 0.3 * laenge * sin(deg_to_rad(az) * 22.0)
			var hin: Array = []
			for k in range(1, 4):
				var t := float(k) / 3.0
				hin.append(rand + d * laenge * t + aussen * welle * t * t)
			pkte.append_array(hin)
			for k in range(2, -1, -1):
				pkte.append((hin[k] if k < 3 else rand) - aussen * 0.002 + d * 0.0005)
			pkte.append(rand - aussen * 0.003)
			for k in 7:
				pl.append(grenze)
		else:
			# Umschlag: 1 cm nach oben zurück und 3 mm nach innen
			pkte.append(rand.lerp(oberhalb, 0.6) - rand.normalized() * 0.003)
			pl.append(grenze)
		spalten.append(pkte)
		pole.append(pl)
	var zeilen: int = (spalten[0] as Array).size()
	for i in seg + 1:
		var az := 360.0 * float(i) / float(seg)
		var bogen := 0.0
		var vorher := Vector3.ZERO
		for k in zeilen:
			var p: Vector3 = spalten[i][k]
			if k > 0:
				bogen += p.distance_to(vorher)
			vorher = p
			st.set_uv(Vector2(az / 360.0 * 0.6 / 0.12, bogen / 0.12))
			if gebunden:
				gewicht.call(az, float(pole[i][k]))
				st.add_vertex(p + mitte)
			else:
				st.add_vertex(p)
	for i in seg:
		for k in zeilen - 1:
			var a := i * zeilen + k
			var b := (i + 1) * zeilen + k
			for j: int in [a, b, a + 1, a + 1, b, b + 1]:
				st.add_index(j)
	st.generate_normals()
	var m := st.commit()
	m.set_meta("grenze", [vorn, seite, hinten])
	m.set_meta("radien", r)
	m.set_meta("abstand", abstand)
	m.set_meta("gebunden", gebunden)
	m.set_meta("mitte", mitte)
	if gebunden:          # für angehängte Teile (Knoten): Gewichte an einer Stelle der Hülle
		m.set_meta("gewicht", func(az: float, pol: float) -> Array:
			var z := clampi(roundi(pol / HUELLE_MAX * HUELLE_POL), 0, HUELLE_POL) * HUELLE_AZ + posmod(roundi(az / 360.0 * HUELLE_AZ), HUELLE_AZ)
			var e := maxi(qi[z], 0)
			return [hb.slice(e * je, e * je + je), hg.slice(e * je, e * je + je), je])
	return m


## Eine Kopfhülle (oder ein Teil daran: teil mit Ort relativ zur Mitte, Gewichte an az/pol) wie die Haut an das
## Skelett binden, damit sie Nicken und Neigen des Halses mitmacht; ein starr am Kopfknochen hängendes Tuch tauchte
## hinten in den Hals. Ohne Hautgewichte starr am Kopf.
func _huelle_anhaengen(skelett: Skeleton3D, huelle: ArrayMesh, stoff: String, teil: Mesh = null, ort := Vector3.ZERO,
		az := 0.0, pol := 0.0) -> void:
	var mitte: Vector3 = huelle.get_meta("mitte")
	if not huelle.get_meta("gebunden"):
		_anhaengen(skelett, "Head", huelle if teil == null else teil, stoff, mitte + ort)
		return
	var mesh: Mesh = huelle
	if teil != null:
		var g: Array = (huelle.get_meta("gewicht") as Callable).call(az, pol)
		var st := SurfaceTool.new()
		st.create_from(teil, 0)
		var arr := st.commit_to_arrays()
		var n := (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		var ecken: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var knochen := PackedInt32Array()
		var gewichte := PackedFloat32Array()
		for k in n:
			ecken[k] += mitte + ort
			knochen.append_array(g[0])
			gewichte.append_array(g[1])
		arr[Mesh.ARRAY_VERTEX] = ecken
		arr[Mesh.ARRAY_BONES] = knochen
		arr[Mesh.ARRAY_WEIGHTS] = gewichte
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {},
			Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if int(g[2]) == 8 else 0)
		mesh = am
	var koerper := skelett.get_node("Koerper") as MeshInstance3D
	var m := MeshInstance3D.new()
	m.name = "Huelle_" + stoff
	m.mesh = mesh
	m.set_meta("stoff", stoff)
	skelett.add_child(m)
	m.skin = koerper.skin
	m.skeleton = NodePath("..")


## Punkt auf einer Kopfhülle (Grad wie dort) mit zusätzlichem Abstand nach außen, relativ zur Mitte
static func _huelle_punkt(huelle: ArrayMesh, az: float, pol: float, extra: float) -> Vector3:
	var r: PackedFloat32Array = huelle.get_meta("radien")
	var fj := clampi(roundi(pol / HUELLE_MAX * HUELLE_POL), 0, HUELLE_POL)
	var fi := posmod(roundi(az / 360.0 * HUELLE_AZ), HUELLE_AZ)
	var t := deg_to_rad(pol)
	var w := deg_to_rad(az)
	return Vector3(sin(t) * sin(w), cos(t), sin(t) * cos(w)) * (r[fj * HUELLE_AZ + fi] + float(huelle.get_meta("abstand")) + extra)


## Drehkörper um einen ovalen Kopf: profil aus Punkten (k, y, a), Radius je Richtung k · Oval + a (k = 1 liegt auf
## dem Oval rx, rz, a ist ein fester Abstand in Metern, etwa für eine runde Krempe). Das Profil ist geschlossen
## (außen, Rand, innen), damit man auch von unten keine Lücke sieht. Glatte Normalen, Texturkoordinaten nach Umfang
## und Profillänge in Metern.
static func _drehkoerper(profil: Array, rx: float, rz: float, seg := 48) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var laenge := [0.0]
	for k in range(1, profil.size()):
		var a: Vector3 = profil[k - 1]
		var b: Vector3 = profil[k]
		laenge.append(float(laenge[k - 1]) + Vector2(b.x * rx + b.z - a.x * rx - a.z, b.y - a.y).length())
	var ort := func(i: int, k: int) -> Vector3:
		var w := TAU * float(i) / float(seg)
		var c := cos(w)
		var s := sin(w)
		var oval := 1.0 / sqrt(c * c / (rx * rx) + s * s / (rz * rz))
		var q: Vector3 = profil[k]
		var r := q.x * oval + q.z
		return Vector3(c * r, q.y, s * r)
	for i in seg + 1:
		for k in profil.size():
			st.set_uv(Vector2(float(i) / float(seg) * TAU * 0.1 / 0.12, float(laenge[k]) / 0.12))
			st.add_vertex(ort.call(i % seg, k))
	var n := profil.size()
	for i in seg:
		for k in n - 1:
			var a := i * n + k
			var b := (i + 1) * n + k
			for j: int in [a, a + 1, b, b, a + 1, b + 1]:
				st.add_index(j)
	st.generate_normals()
	return st.commit()


## Profile der Kopfbedeckungen (k, y über dem Stirnband, a) von der Spitze außen über den Rand bis zur Spitze innen
static func _hutprofil(art: String) -> Array:
	var aussen: Array = []
	var innen: Array = []
	var rand: Array = []
	match art:
		"strohhut":     # flache, runde Glocke, breite, leicht hängende Krempe (Feldarbeit)
			for q: Vector2 in [Vector2(0.0, 0.104), Vector2(0.45, 0.1), Vector2(0.72, 0.091), Vector2(0.9, 0.075), Vector2(1.0, 0.05), Vector2(1.04, 0.0)]:
				aussen.append(Vector3(q.x, q.y, 0.006))
			rand = [Vector3(1.0, -0.004, 0.04), Vector3(1.0, -0.012, 0.09), Vector3(1.0, -0.022, 0.125),
				Vector3(1.0, -0.027, 0.128), Vector3(1.0, -0.019, 0.09), Vector3(1.0, -0.01, 0.04), Vector3(1.0, -0.006, 0.0)]
			for q: Vector2 in [Vector2(1.0, 0.0), Vector2(1.0, 0.05), Vector2(0.9, 0.072), Vector2(0.72, 0.088), Vector2(0.45, 0.097), Vector2(0.0, 0.1)]:
				innen.append(Vector3(q.x, q.y, 0.0))
		"filzhut":      # höhere Glocke, schmalere Krempe, am Rand leicht aufgebogen
			for q: Vector2 in [Vector2(0.0, 0.122), Vector2(0.6, 0.12), Vector2(0.9, 0.112), Vector2(1.0, 0.08), Vector2(1.03, 0.0)]:
				aussen.append(Vector3(q.x, q.y, 0.005))
			rand = [Vector3(1.0, -0.003, 0.035), Vector3(1.0, -0.004, 0.06), Vector3(1.0, 0.004, 0.08),
				Vector3(1.0, -0.002, 0.081), Vector3(1.0, -0.01, 0.06), Vector3(1.0, -0.008, 0.03), Vector3(1.0, -0.005, 0.0)]
			for q: Vector2 in [Vector2(1.0, 0.0), Vector2(1.0, 0.078), Vector2(0.9, 0.108), Vector2(0.6, 0.116), Vector2(0.0, 0.118)]:
				innen.append(Vector3(q.x, q.y, 0.0))
		"muetze":       # weiche Leinenmütze, oben gebauscht, unten ein Umschlag
			for q: Vector3 in [Vector3(0.0, 0.118, 0.004), Vector3(0.6, 0.112, 0.004), Vector3(0.95, 0.09, 0.006),
					Vector3(1.04, 0.05, 0.008), Vector3(1.0, 0.022, 0.009), Vector3(1.0, 0.018, 0.012), Vector3(1.0, -0.005, 0.012)]:
				aussen.append(q)
			rand = [Vector3(1.0, -0.012, 0.007)]
			for q: Vector2 in [Vector2(1.0, -0.006), Vector2(1.0, 0.02), Vector2(1.02, 0.05), Vector2(0.94, 0.086), Vector2(0.6, 0.108), Vector2(0.0, 0.114)]:
				innen.append(Vector3(q.x, q.y, 0.0))
		"tuch":         # dünnes Tuch, eng um den Schädel
			for q: Vector3 in [Vector3(0.0, 0.1, 0.004), Vector3(0.6, 0.093, 0.004), Vector3(0.92, 0.07, 0.004),
					Vector3(1.06, 0.032, 0.004), Vector3(1.08, 0.0, 0.004)]:
				aussen.append(q)
			rand = [Vector3(1.08, -0.004, 0.002)]
			for q: Vector3 in [Vector3(1.08, 0.0, 0.0), Vector3(1.06, 0.032, 0.0), Vector3(0.92, 0.068, 0.0),
					Vector3(0.6, 0.089, 0.0), Vector3(0.0, 0.096, 0.0)]:
				innen.append(q)
	return aussen + rand + innen


## Eisenhut (Kesselhut, 13.–15. Jh.): gewölbte Glocke mit leichtem Grat, Verstärkungsband mit Nieten, abfallende
## Krempe mit gerolltem Rand. Ein Drehkörper aus einem geschlossenen Profil (außen, Rand, unten, innen), damit man
## auch von unten keine Lücke sieht. Der Ursprung liegt auf Höhe des Bandes.
static var _eisenhut_mesh: ArrayMesh
static func _eisenhut() -> ArrayMesh:
	if _eisenhut_mesh != null:
		return _eisenhut_mesh
	var profil: Array[Vector2] = []       # (Radius, Höhe), von der Spitze außen herum bis zur Spitze innen
	for k in 13:                          # Glocke: oben leicht spitz (Grat), unten fast senkrecht
		var t := float(k) / 12.0
		var w := t * PI / 2.0
		profil.append(Vector2(0.122 * sin(w), 0.004 + 0.128 * pow(cos(w), 0.85)))
	profil.append_array([Vector2(0.127, 0.0), Vector2(0.13, -0.006), Vector2(0.128, -0.014),       # Band
		Vector2(0.16, -0.026), Vector2(0.19, -0.04), Vector2(0.212, -0.051),                           # Krempe
		Vector2(0.219, -0.056), Vector2(0.218, -0.063), Vector2(0.211, -0.062),                        # Rollrand
		Vector2(0.188, -0.047), Vector2(0.158, -0.032), Vector2(0.124, -0.018)])                       # unten zurück
	for k in range(12, -1, -1):           # innen, 4 mm dünner
		var t := float(k) / 12.0
		var w := t * PI / 2.0
		profil.append(Vector2(0.118 * sin(w), -0.012 + 0.14 * pow(cos(w), 0.85)))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const SEG := 40
	for i in SEG:
		var a0 := TAU * i / SEG
		var a1 := TAU * (i + 1) / SEG
		for k in profil.size() - 1:
			var p := profil[k]
			var q := profil[k + 1]
			var ecken := [Vector3(cos(a0) * p.x, p.y, sin(a0) * p.x), Vector3(cos(a0) * q.x, q.y, sin(a0) * q.x),
				Vector3(cos(a1) * q.x, q.y, sin(a1) * q.x), Vector3(cos(a1) * p.x, p.y, sin(a1) * p.x)]
			for j: int in [0, 1, 2, 0, 2, 3]:
				st.add_vertex(ecken[j])
	st.generate_normals()
	_eisenhut_mesh = st.commit()
	# Nieten am Band (eigene Fläche: SurfaceTool mischt Ecken ohne und mit Normalen nicht)
	var niete := SphereMesh.new()
	niete.radius = 0.0055
	niete.height = 0.008
	niete.radial_segments = 6
	niete.rings = 3
	var st2 := SurfaceTool.new()
	for i in 12:
		var a := TAU * (i + 0.5) / 12.0
		st2.append_from(niete, 0, Transform3D(Basis(Vector3.UP, -a), Vector3(cos(a) * 0.131, -0.007, sin(a) * 0.131)))
	st2.commit(_eisenhut_mesh)
	return _eisenhut_mesh


## Kopf dreht sich zu einem Ziel (schaue_auf), weich und innerhalb natürlicher Grenzen
func _blick_einrichten(skelett: Skeleton3D) -> void:
	var ziel := get_node_or_null("Blickziel") as Marker3D
	if ziel == null:
		ziel = Marker3D.new()
		ziel.name = "Blickziel"
		add_child(ziel)
	var blick := LookAtModifier3D.new()
	blick.name = "Blick"
	blick.bone_name = "Head"
	blick.forward_axis = SkeletonModifier3D.BONE_AXIS_PLUS_Z
	blick.primary_rotation_axis = Vector3.AXIS_Y
	blick.use_angle_limitation = true
	blick.symmetry_limitation = true
	blick.primary_limit_angle = deg_to_rad(140.0)
	blick.secondary_limit_angle = deg_to_rad(50.0)
	blick.duration = 0.5
	blick.influence = 0.0
	skelett.add_child(blick)
	blick.target_node = blick.get_path_to(ziel)
	_blick = blick
	_blickziel = ziel


## Den Kopf zu einem Punkt drehen (staerke 0 bis 1; 0: geradeaus)
func schaue_auf(punkt: Vector3, staerke: float, delta: float) -> void:
	if _blick == null or not is_instance_valid(_blick):
		return
	if staerke > 0.0:
		_blickziel.global_position = punkt
	_blick.influence = move_toward(_blick.influence, staerke, delta * 2.0)


## Breitkrempiger Filzhut am Kopfknochen
func _hut(skelett: Skeleton3D) -> void:
	# realistische Menschen: auf den Scheitel des Körpers (wie die anderen Kopfbedeckungen)
	if skelett.get_node_or_null("Koerper") != null:
		var kf := _kopf_form(skelett)
		_anhaengen(skelett, "Head", _drehkoerper(_hutprofil("filzhut"), kf["rx"], kf["rz"]), "hut", kf["mitte"])
		return
	var halter := BoneAttachment3D.new()
	halter.bone_name = "Head"
	skelett.add_child(halter)
	for teil: Array in [[0.2, 0.2, 0.02, 0.17], [0.1, 0.115, 0.11, 0.235]]:
		var m := MeshInstance3D.new()
		m.mesh = _zylinder(teil[0], teil[1], teil[2])
		m.position = Vector3(0, teil[3], 0.01)
		m.set_meta("stoff", "hut")
		halter.add_child(m)


func _faerbe_modell() -> void:
	var klar := func(c: Color, k: float) -> Color:
		return Color(clampf(c.r * k, 0.0, 1.6), clampf(c.g * k, 0.0, 1.6), clampf(c.b * k, 0.0, 1.6))
	var tracht_ton: Color = klar.call(tracht, 2.3)
	for m: MeshInstance3D in _modell.find_children("*", "MeshInstance3D", true, false):
		if m.mesh == null:              # (Kartenphysik: Rechenknoten ohne eigenes Gitter)
			continue
		if m.has_meta("stoff"):
			var st: String = m.get_meta("stoff")
			var farbe := {"hut": tracht.darkened(0.3), "holz": Color(0.35, 0.24, 0.14), "griff": Color(0.25, 0.16, 0.1),
				"eisen": Color(0.62, 0.63, 0.66), "glut": Color(1.0, 0.6, 0.25), "leder": Color(0.3, 0.19, 0.11),
				"leinen": Color(0.86, 0.83, 0.75), "stroh": Color(0.8, 0.68, 0.38), "kopftuch": _kopftuch_farbe(),
				"wappen": Color(0.55, 0.08, 0.06), "zeichen": Color(0.85, 0.65, 0.2),
				"talar": tracht.darkened(0.2), "netz": Color(0.45, 0.4, 0.3), "wasser": Color(0.12, 0.16, 0.16)}.get(st, tracht) as Color
			m.material_override = _material(farbe, st)
			continue
		var name_ := String(m.name)
		for i in m.mesh.get_surface_count():
			var basis := m.mesh.surface_get_material(i) as StandardMaterial3D
			if basis == null:
				continue
			var mat_name := basis.resource_name
			if basis.has_meta("persona_kleidung"):
				# Kleidung aus dem Figurenbaukasten: Ton der Figur und Gebrauchsspuren (kleidung.gdshader)
				m.set_surface_override_material(i, PersonaBau.kleidung_gebraucht(basis, _persona_ton(basis, name_),
					_gebrauch()))
				continue
			var ton := Color.WHITE
			if "Hair" in mat_name or "Hair" in name_ or "Eyebrows" in name_:
				ton = klar.call(haar, 2.4)
			elif "Superhero" in mat_name or "Regular" in mat_name:
				ton = klar.call(haut, 1.15)
			elif "Belt" in name_ and kordel_farbe.a > 0.0:
				ton = klar.call(kordel_farbe, 1.6)
			elif "Peasant" in mat_name or "Ranger" in mat_name:
				var h := absi(hash(_name_text))
				if "Legs" in name_:
					ton = klar.call(HOSEN[(h / 3) % HOSEN.size()], 2.3)
				elif "Feet" in name_:
					ton = klar.call(SCHUHE[(h / 5) % SCHUHE.size()], 2.3)
				else:
					ton = tracht_ton
			elif mat_name == "Kittel":          # realistischer Mensch: Stoffe sind grau, die Tracht färbt
				ton = klar.call(tracht, 1.7)
			elif mat_name == "Schuerze":
				ton = Color(0.86, 0.83, 0.75)
			elif mat_name == "Wappen":
				ton = klar.call(Color(0.55, 0.08, 0.06), 1.5)
			elif mat_name == "Beinlinge":
				ton = klar.call(HOSEN[(absi(hash(_name_text)) / 3) % HOSEN.size()], 1.4)
			elif mat_name == "Leder" and kordel_farbe.a > 0.0 and "Guertel" in name_:
				ton = klar.call(kordel_farbe, 1.6)
			elif mat_name in ["Haut", "Augen", "Brauen", "Wimpern", "Leder", "Schuhleder", "Haare", "Lederbahn", "Bart", "Kettenhemd", "Flicken", "Umhang", "Haarkarten", "Bartkarten", "Haarunterlage", "Bartschatten"]:
				continue
			elif "Eye" in mat_name:
				continue
			var schluessel := "%d|%s" % [basis.get_instance_id(), ton.to_html()]
			if not _modell_mats.has(schluessel):
				var neu: StandardMaterial3D = basis.duplicate()
				neu.albedo_color = ton
				_modell_mats[schluessel] = neu
			m.set_surface_override_material(i, _modell_mats[schluessel])


## Zweite Lage über dem Kittel (Musterecke Menschen): Gugel (Schulterkragen mit Kapuze) bei etwa jedem zweiten Mann,
## der draußen arbeitet; fest je Name
## Seit der Kleidung um 1750 (Hemd, Weste, Kniehose aus dem MakeHuman-Bestand, 11.12.2026) trägt niemand mehr die
## Gugel: Sie gehört ins Spätmittelalter und saß kastig über den neuen Schnitten. Der Satz bleibt für Vergleiche.
const GUGEL_AN := false
func traegt_gugel(w: bool, satz: String) -> bool:
	return GUGEL_AN and not w and satz == "kittel" and beruf in ["", "knecht", "bauer", "stallknecht", "pferdeknecht", "fuhrmann",
		"fischer", "hirte", "holzfaeller"] and absi(hash(_name_text + "gugel")) % 100 < 55


## Wollfarben der Gugel: braun, graubraun, verblasstes Krapprot, Waldgrün, Ocker
const GUGEL_FARBEN := [Color(0.36, 0.27, 0.19), Color(0.4, 0.37, 0.32), Color(0.5, 0.24, 0.17), Color(0.24, 0.3, 0.21),
	Color(0.55, 0.44, 0.25)]


## Ton eines Kleidungsstücks aus dem Figurenbaukasten: Kittel in der Tracht, Schürze Leinen, Beinlinge und Gürtel
## je Person; Leder, Umhang und Kettenhemd behalten die Farbe des Bauskripts. Wappenrock in gedecktem Krapprot
## (Stilvorgabe 7: gedeckte Farben, Wappenfarben als Akzent, aber gefärbt, nicht leuchtend).
func _persona_ton(basis: StandardMaterial3D, name_: String) -> Color:
	var klar := func(c: Color, k: float) -> Color:
		return Color(clampf(c.r * k, 0.0, 1.6), clampf(c.g * k, 0.0, 1.6), clampf(c.b * k, 0.0, 1.6))
	match basis.resource_name:
		"Kittel":
			return klar.call(tracht, 1.7)
		"Schuerze":
			return Color(0.8, 0.77, 0.69)
		"Wappen":
			return Color(0.56, 0.17, 0.12)
		"Gugel":
			return GUGEL_FARBEN[absi(hash(_name_text + "gugelfarbe")) % GUGEL_FARBEN.size()]
		"Beinlinge":
			return klar.call(HOSEN[(absi(hash(_name_text)) / 3) % HOSEN.size()], 1.4)
		"Struempfe":
			return klar.call(STRUEMPFE[absi(hash(_name_text + "strumpf")) % STRUEMPFE.size()], 1.4)
		"Leder":
			if kordel_farbe.a > 0.0 and "Guertel" in name_:
				return klar.call(kordel_farbe, 1.6)
	return basis.albedo_color


## Gebrauchsspuren der Kleidung (PersonaBau.gebrauch_fuer), fest je Name
var _gebrauch_werte := {}
func _gebrauch() -> Dictionary:
	if _gebrauch_werte.get("_fuer", "") != _name_text + "|" + beruf:
		var z := RandomNumberGenerator.new()
		z.seed = hash(_name_text + "gebrauch")
		_gebrauch_werte = PersonaBau.gebrauch_fuer(beruf, z)
		_gebrauch_werte["_fuer"] = _name_text + "|" + beruf
	return _gebrauch_werte


func hat_modell() -> bool:
	return _anim != null


## Spielt die Animation weiter: nah jedes Bild, weiter weg nur jedes n-te Bild (mit der aufgelaufenen Zeit), außerhalb
## der Sichtweite gar nicht (die Zeit läuft auf, damit die Bewegung beim Wiederauftauchen stimmt; höchstens 1 s).
func _spiele_animation(delta: float) -> void:
	_anim_rest = minf(_anim_rest + delta, 1.0)
	var kamera := get_viewport().get_camera_3d()
	var n := 1
	if kamera != null:
		var d := kamera.global_position.distance_to(global_position)
		if _stoff_skelett != null:
			_stoff_umschalten(d)
		if _karten_skelett != null and is_instance_valid(_karten_skelett):
			_haar_karten_umschalten(d)
		if _stoff != null and not _stoff_nah:
			_stoff.active = d < 30.0      # schwingender Stoff nur nah
		if _pulse != null:
			var nah := d < PULSE_NAH
			if nah and not _pulse.active:
				_pulse.call("zuruecksetzen")
			_pulse.active = nah
		if _stand != null:
			_stand.active = d < STAND_NAH
		if _gangbild != null:
			_gangbild.active = d < STAND_NAH
		if _regung != null:
			_regung.active = d < STAND_NAH
		n = 0
		for stufe: Array in ANIM_STUFEN:
			if d < float(stufe[0]):
				n = stufe[1]
				break
	if n == 0:
		return
	_anim_takt += 1
	if _anim_takt % n == 0:
		var schritt := _anim_rest
		_anim.advance(_anim_rest)
		_anim_rest = 0.0
		if _karten_nah and is_instance_valid(_karten_haar):
			_karten_haar.set("wind", _stoff_luft())
		if _stoff_nah:
			# Wind am Ort (EDEN) mit Böen je Figur; gerechnet wird am Ende des Bildes für alle Figuren gemeinsam,
			# verteilt auf alle Kerne (StoffTakt)
			var luft := _stoff_luft()
			for st in _stoff_echt:
				st.set("luft", luft)
				st.vormerken(schritt)


## Luftbewegung am Stoff: Wind aus EDEN, je Figur in eigenen Böen (zwischen 40 und 120 % der Stärke)
func _stoff_luft() -> Vector3:
	var eden := get_node_or_null("/root/Eden")
	if eden == null:
		return Vector3.ZERO
	var w: Vector3 = eden.wind(global_position)
	var t := Time.get_ticks_msec() * 0.001 + float(get_instance_id() % 997)
	return w * (0.8 + 0.4 * sin(t * 1.3) * sin(t * 0.47 + 1.1))


## Sichtweiten und Schatten aller Teile (nach jedem Bau): kleine Teile ohne Schatten und nur nah, große mit weichem
## Ausblenden am Ende der Sichtweite.
func _sichtweiten() -> void:
	for m: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		if m.mesh == null or m.has_meta("stoff_echt") or String(m.name).ends_with("_voll"):
			continue
		var klein := m.mesh.get_aabb().get_longest_axis_size() < KLEIN
		m.visibility_range_end = SICHT_KLEIN if klein else SICHT_GROSS
		m.visibility_range_end_margin = SICHT_RAND * (0.4 if klein else 1.0)
		m.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		# realistische Menschen: nah die volle Fassung, ab SICHT_FERN die vereinfachte (<Teil>_fern)
		var name_ := String(m.name)
		if name_.begins_with("Haarkarten") or name_.begins_with("Bartkarten"):
			m.visibility_range_end = SICHT_FERN      # Strähnen nur nah; weiter weg genügt die Hülle
			m.visibility_range_end_margin = 2.0
		elif name_.ends_with("_fern"):
			m.visibility_range_begin = SICHT_FERN
			m.visibility_range_begin_margin = 2.0
		elif m.get_parent() != null and m.get_parent().has_node(name_ + "_fern"):
			m.visibility_range_end = SICHT_FERN
			m.visibility_range_end_margin = 2.0
		if klein:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Einmalige Bewegung (z. B. "Sword_Attack", "Hit_Chest", "Interact", "PickUp_Table", "Death01"); danach geht es mit
## Stehen oder Gehen weiter (außer beim Tod).
func aktion(name_: String) -> void:
	if _anim == null or not _anim.has_animation(name_):
		return
	_einmal = name_
	_anim.play(name_, 0.15)


## Schritte (autoload/klang.gd) genau dann, wenn ein Fuß aufsetzt: Die Höhe der Fußknochen kommt aus der Animation;
## sinkt ein Fuß und steht dann (tiefster Punkt nahe seiner Ruhehöhe), ist das ein Schritt. Für Leute nur nahe der
## Kamera; die Spielfigur stellt Lautstärke und Untergrund selbst ein (schritt_laut, schritt_untergrund).
var _tempo := 0.0
var _mess_zeit := 0.0
var schritt_laut := -6.0
var schritt_untergrund := Callable()
var _fuss_y := [INF, INF]
var _fuss_sinkt := [0.0, 0.0]     # höchste Sinkgeschwindigkeit je Fuß (fuss_aufsetzen)
var _fuss_knochen := [-1, -1]
var _fuss_ruhe := [0.0, 0.0]
var _fuss_skelett: Skeleton3D = null
func _schritte(_delta: float, tempo: float) -> void:
	if tempo < 0.4 or _modell == null:
		_fuss_y = [INF, INF]
		return
	if schritt_untergrund.is_null():
		var kamera := get_viewport().get_camera_3d()
		if kamera == null or kamera.global_position.distance_squared_to(global_position) > 196.0:
			return
	if _fuss_skelett == null or not is_instance_valid(_fuss_skelett):
		_fuss_skelett = _modell.find_child("Skeleton3D", true, false) as Skeleton3D
		if _fuss_skelett == null:
			return
		for i in 2:
			_fuss_knochen[i] = _fuss_skelett.find_bone(["foot_l", "foot_r"][i])
			if _fuss_knochen[i] >= 0:
				_fuss_ruhe[i] = _fuss_skelett.get_bone_global_rest(_fuss_knochen[i]).origin.y
	for i in 2:
		if _fuss_knochen[i] < 0:
			continue
		var y := _fuss_skelett.get_bone_global_pose(_fuss_knochen[i]).origin.y
		if _fuss_y[i] != INF:
			var z := fuss_aufsetzen(y, _fuss_y[i], _delta, _fuss_ruhe[i], _fuss_sinkt[i])
			_fuss_sinkt[i] = z.y
			if z.x == 1.0:
				_schritt_hoeren(i)
		_fuss_y[i] = y


## Regel für das Aufsetzen eines Fußes (Knöchelhöhe y, im Bild davor vorher, Zeitschritt dt, Höhe in Ruhe; zustand:
## höchste Sinkgeschwindigkeit des laufenden Absenkens, 0 = sinkt nicht). Der Fuß sinkt aus der Schwungphase
## (schneller als 12 cm/s, mehr als 6 cm über der Ruhe; Wackeln im Stand, auch auf dem Ballen, zählt nicht); ein
## Schritt, sobald er nahe dem Boden (höchstens 6 cm über der Ruhe) auf weniger als 30 % dieser Geschwindigkeit
## abbremst. Unabhängig vom Tempo der Gangart: Aufnahmen aus Motion Capture bremsen den Fuß weich ab, feste
## Schwellen lösten je nach Abtastung früher oder später oder gar nicht aus (bis N1, 9.12.2026).
## Ergebnis: x = 1 bei einem Schritt, y = neuer Zustand.
static func fuss_aufsetzen(y: float, vorher: float, dt: float, ruhe: float, zustand: float) -> Vector2:
	var v := (y - vorher) / maxf(dt, 0.001)
	if zustand == 0.0:
		return Vector2(0.0, v if v < -0.12 and y > ruhe + 0.06 else 0.0)
	var spitze := minf(zustand, v)
	if v > 0.3 * spitze and y < ruhe + 0.06:
		return Vector2(1.0, 0.0)
	if v > 0.12:
		return Vector2(0.0, 0.0)
	return Vector2(0.0, spitze)


func _schritt_hoeren(fuss: int) -> void:
	var klang := get_node_or_null("/root/Klang")
	if klang == null:
		return
	var ort := global_position
	if _fuss_skelett != null:
		ort = _fuss_skelett.global_transform * _fuss_skelett.get_bone_global_pose(_fuss_knochen[fuss]).origin
	var spieler := schritt_untergrund.is_valid()
	# Leute nur in der Nähe hören (sonst klappert es bei zweihundert Figuren überall), leiser als der Spieler
	if not spieler:
		var kamera := get_viewport().get_camera_3d() if get_viewport() != null else null
		if kamera == null or kamera.global_position.distance_squared_to(ort) > 196.0:
			return
	var untergrund: String = schritt_untergrund.call() if spieler else klang.untergrund_gelaende(ort)
	klang.schritt(ort, untergrund, schritt_laut, 22.0 if spieler else 14.0)


func _bewege_modell(delta: float, tempo: float) -> void:
	if _einmal != "":
		_stand_steuern(delta, false)
		_gangbild_steuern(delta, _einmal)
		if _anim.current_animation == _einmal and _anim.is_playing():
			return
		if _einmal == "Death01":
			return
		_einmal = ""
	_gang = lerpf(_gang, tempo, clampf(delta * 6.0, 0.0, 1.0))
	_stand_steuern(delta, _gang <= 0.25 and STAND_HALTUNGEN.has(haltung))
	var ziel := _ruhe_animation()
	var tempo_anim := 1.0
	# mit Spielraum an den Grenzen (sonst wechselt die Animation hin und her)
	var jetzt := _anim.current_animation
	# Wechsel etwa beim geometrischen Mittel der Eigentempi (gleich weit zu schnell wie zu langsam abgespielt)
	if _gang > (4.2 if jetzt == "Sprint" else 4.6):
		ziel = "Sprint"
		tempo_anim = _gang / float(_eigentempo["Sprint"])
	elif _gang > (1.8 if jetzt in ["Jog_Fwd", "Sprint"] else 2.1):
		ziel = "Jog_Fwd"
		tempo_anim = _gang / float(_eigentempo["Jog_Fwd"])
	elif _gang > 0.25:
		ziel = gangart()
		if not _anim.has_animation(ziel):
			ziel = "Walk"
		# längere Schritte (Gangbild): entsprechend langsamer abspielen, sonst rutschen die Füße
		var schritt := float(_gangbild_ist.get("schritt", _gangbild_ziel.get("schritt", 1.0))) \
			if _gangbild != null and not _gangbild_ziel.is_empty() else 1.0
		tempo_anim = clampf(_gang / (float(_eigentempo.get(ziel, _eigentempo["Walk"])) * schritt), 0.4, 1.8)
	elif haltung == "arbeiten":
		tempo_anim = 0.8
	_gangbild_steuern(delta, ziel)
	if _anim.current_animation != ziel:
		var stand := ziel in STEHHALTUNGEN and _anim.current_animation in STEHHALTUNGEN
		_anim.play(ziel, STAND_UEBERGANG if stand else -1.0)
	_anim.speed_scale = tempo_anim
