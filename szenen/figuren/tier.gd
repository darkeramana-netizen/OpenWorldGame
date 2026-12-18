@tool
class_name Tier
extends Node3D
## Ein Tier aus freien, realistischen Modellen (CC BY; Herkunft in modelle/tiere/QUELLEN.md): Pferd, Kuh, Schaf,
## Schwein, Hund, Katze, Wolf, Esel. Das Modell wird auf die echte Höhe gebracht und nach -z gedreht; Füße bei y = 0.
##
## Bewegung: Pferd und Esel bringen eigene Animationen mit (Stehen, Grasen, Gehen, Trab oder Galopp). Die übrigen
## Modelle haben höchstens ein Stehen; ihr Gehen und Traben legt PULSE (PulseGang, Engine-Modul) aus dem Skelett an:
## Schrittfolge und Fußweg sind schlupffrei für die Geschwindigkeit, die Animation läuft schneller oder langsamer mit.
## Ohne eigenes Stehen atmet das Tier (PulseGang.erzeuge_ruhe). Die Animationen entstehen einmal je Art.
##
## Verhalten (nur im Spiel): Mit einem Revier (Vieleck in Weltkoordinaten x, z) zieht das Tier darin umher: es steht
## eine Weile (Vieh grast dabei), sucht sich dann ein Ziel, zu dem der Weg frei ist (Strahl gegen Mauern, Zäune,
## Häuser), und geht hin. Scheue Tiere (Schafe, Katzen, Schweine) laufen vor dem Spieler weg, Hunde schließen sich
## ihm manchmal eine Weile an. Ohne Revier bleibt das Tier stehen (angebundene Pferde). Weit weg vom Spieler ruht
## das Verhalten. Eine mitbewegte Kollision hält den Spieler ab (Bodenstrahlen überspringen sie: Meta "tier").

@export_enum("Pferd", "Kuh", "Schaf", "Schwein", "Hund", "Katze", "Wolf", "Esel") var art: int = 0:
	set(wert):
		art = wert
		if is_inside_tree():
			_baue()
## Farbe des Fells (Alpha 0: wie im Modell). Sie tönt die Fellfarbe des Modells (Vervielfachung), Muster und
## Abzeichen bleiben erhalten; bei Pferden ohne Angabe wählt der Platz eines der PFERDEFELLE.
@export var fell: Color = Color(0, 0, 0, 0):
	set(wert):
		fell = wert
		if is_inside_tree():
			_baue()
## Revier (Welt x, z); leer: bleibt an seinem Platz
@export var revier := PackedVector2Array()

const DATEIEN := ["pferd", "kuh", "schaf", "schwein", "hund", "katze", "wolf", "esel"]
## Höhe bis zum höchsten Punkt (Kopf in Ruhehaltung) in Metern. Mittelalterliche Rassen waren kleiner als heutige:
## Pferde um 1,45 m Widerrist, Kühe um 1,15 m, Schweine hochbeinig und borstig.
const HOEHEN := [1.95, 1.45, 1.0, 0.85, 0.72, 0.3, 0.95, 1.4]
## Tönung, wenn keine Farbe angegeben ist (Vervielfachung der Modellfarbe): das Schaf wollweiß statt schneeweiß, der
## Wolf grauer (ohne die metallische Vorlage wirkte er weiß).
const TOENUNG := {2: Color(0.93, 0.89, 0.8), 6: Color(0.72, 0.69, 0.64)}
## Umgefärbte Farbtexturen (werkzeuge/tiere_umfaerben.py): Vervielfachen machte aus Schwarz kein Rot und aus Rosa nur
## dunkles Rosa. Die schwarzbunte Kuh (Holsteiner, eine Rasse des 19. Jahrhunderts) wird rotbunt wie das alte
## Landvieh, das rosige Mastschwein dunkel graubraun wie die alten Landschweine (18.12.2026).
const UMGEFAERBT := {1: "res://modelle/tiere/kuh_rotbunt.jpg", 3: "res://modelle/tiere/schwein_landschwein.jpg"}
## Fell je Art (tier_fell.gdshader, Musterecke Stufe 4): wie bunt, Rücken dunkler, Bauch heller, Beine dunkler,
## Dreck, Relief des Haarstrichs, Schimmer am Umriss. Vieh im Hof ist schmutziger als Hund und Katze.
const FELL := [
	{"saettigung": 0.8, "rueck_dunkel": 0.08, "bauch_hell": 0.08, "beine_dunkel": 0.0, "dreck": 0.3, "relief": 0.6, "schimmer": 0.3},   # Pferd: Beine im Modell schon dunkel
	{"saettigung": 0.7, "rueck_dunkel": 0.1, "bauch_hell": 0.1, "beine_dunkel": 0.1, "dreck": 0.8, "relief": 1.0, "schimmer": 0.3},
	{"saettigung": 0.6, "rueck_dunkel": 0.0, "bauch_hell": -0.1, "beine_dunkel": 0.0, "dreck": 0.5, "relief": 0.35, "schimmer": 0.2,
		"kontrast": 0.45, "normal_tiefe": 0.45, "durchlicht": 0.35},
	{"saettigung": 0.7, "rueck_dunkel": 0.15, "bauch_hell": 0.0, "beine_dunkel": 0.15, "dreck": 0.9, "relief": 1.3, "schimmer": 0.35},
	{"saettigung": 0.8, "rueck_dunkel": 0.12, "bauch_hell": 0.12, "beine_dunkel": 0.0, "dreck": 0.4, "relief": 1.0, "schimmer": 0.35},
	{"saettigung": 0.85, "rueck_dunkel": 0.1, "bauch_hell": 0.12, "beine_dunkel": 0.0, "dreck": 0.15, "relief": 1.0, "schimmer": 0.35},
	{"saettigung": 0.85, "rueck_dunkel": 0.15, "bauch_hell": 0.15, "beine_dunkel": 0.0, "dreck": 0.3, "relief": 1.0, "schimmer": 0.35},
	{"saettigung": 0.8, "rueck_dunkel": 0.08, "bauch_hell": 0.15, "beine_dunkel": 0.25, "dreck": 0.7, "relief": 1.0, "schimmer": 0.3},
]
const FELL_SHADER := preload("res://szenen/figuren/tier_fell.gdshader")
## Pferdefelle als Tönung des goldbraunen Modells (Vervielfachung; Beine, Mähne und Schweif bleiben dunkel): Brauner,
## Fuchs, Rappe, Falbe, Dunkelbrauner, heller Brauner (Mängelliste M30: nicht alle gleich)
const PFERDEFELLE := [Color(0.72, 0.56, 0.45), Color(0.95, 0.6, 0.4), Color(0.22, 0.2, 0.2), Color(1.0, 0.92, 0.72),
	Color(0.48, 0.36, 0.29), Color(0.86, 0.72, 0.6)]
## Gehen und Laufen in m/s
const GEHEN := [1.2, 0.8, 0.9, 0.8, 1.0, 0.8, 1.1, 1.0]
const LAUFEN := [5.0, 3.0, 3.2, 2.8, 4.5, 3.8, 5.0, 3.5]
## Kollision: halbe Breite, Höhe, halbe Länge
const KOERPER := [Vector3(0.32, 1.6, 1.05), Vector3(0.38, 1.35, 1.0), Vector3(0.3, 0.9, 0.55), Vector3(0.28, 0.8, 0.6),
	Vector3(0.18, 0.6, 0.4), Vector3(0.1, 0.28, 0.25), Vector3(0.2, 0.8, 0.5), Vector3(0.28, 1.3, 0.8)]
const SCHEU := [2, 3, 5]

## Skelett der Modelle ohne eigenes Gehen (PulseGang): Beinketten vom Oberarm bzw. Oberschenkel bis zum Röhrbein in der
## Reihenfolge hinten links, vorn links, hinten rechts, vorn rechts; Rumpf, Hals und Kopf, Schwanz. Knochennamen ohne
## die Nummer, die der glTF-Import anhängt („Neck1“ findet „Neck1_19“). Kopf: für die Blickrichtung.
const _KENCHOO := {   # Skelett der Modelle von kenchoo (Schaf, Hund, Wolf)
	"beine": [["BackLeg.L", "BackUpperLeg.L", "BackLowerLeg.L"], ["FrontUpperLeg.L", "FrontLowerLeg.L", "IKFrontLeg.L"],
		["BackLeg.R", "BackUpperLeg.R", "BackLowerLeg.R"], ["FrontUpperLeg.R", "FrontLowerLeg.R", "IKFrontLeg.R"]],
	"rumpf": "Body", "hals": ["Neck1", "Neck2", "Neck3", "Head"], "schwanz": ["Tail1", "Tail2", "Tail3", "Tail4"], "kopf": "Head"}
## Beugung der Gelenke im Schwung (PULSE, Bogenmaß am stärksten Gelenk): Hund, Wolf und Schaf haben schon in der
## Ruhe stark gewinkelte Hinterbeine; mit 0,7 klappte das Sprunggelenk im Schwung fast waagrecht um und die Pfote
## schleifte (Rückmeldung 11.12.2026).
const BEUGE := {0: 0.5, 2: 0.45, 4: 0.45, 6: 0.45}
const SKELETTE := {
	# Pferd (Akhal-Tekiner von Animal Animator, 18.12.2026): eigenes Stehen (Kauen), Trab und Galopp; der Schritt aus PULSE
	0: {"beine": [["DEF-femur.L", "DEF-tibia.L", "DEF-metatarsus.L"], ["DEF-humerus.L", "DEF-radius.L", "DEF-metacarpus.L"],
			["DEF-femur.R", "DEF-tibia.R", "DEF-metatarsus.R"], ["DEF-humerus.R", "DEF-radius.R", "DEF-metacarpus.R"]],
		"rumpf": "DEF-pelvis", "hals": ["DEF-neck_01", "DEF-neck_02", "DEF-neck_03", "DEF-neck_04", "DEF-neck_05"],
		"schwanz": ["DEF-tail_01", "DEF-tail_02", "DEF-tail_03", "DEF-tail_04"], "kopf": "DEF-head"},
	1: {"beine": [["Cow_l_HindLeg_HipSHJnt", "Cow_l_HindLeg_Knee1SHJnt"], ["Cow_l_FrontLeg_HipSHJnt", "Cow_l_FrontLeg_Knee1SHJnt"],
			["Cow_r_HindLeg_HipSHJnt", "Cow_r_HindLeg_Knee1SHJnt"], ["Cow_r_FrontLeg_HipSHJnt", "Cow_r_FrontLeg_Knee1SHJnt"]],
		"rumpf": "Cow_ROOTSHJnt", "hals": ["Cow_Neck_01SHJnt", "Cow_Neck_02SHJnt", "Cow_Neck_TopSHJnt"],
		"schwanz": ["Cow_Tail_01_01SHJnt", "Cow_Tail_01_02SHJnt", "Cow_Tail_01_04SHJnt"], "kopf": "Cow_Head_TopSHJnt"},
	2: _KENCHOO,
	3: {"beine": [["Bone.004", "Bone.005", "Bone.006"], ["Bone.010", "Bone.011", "Bone.012"], ["Bone.007", "Bone.008", "Bone.009"],
			["Bone.013", "Bone.014", "Bone.015"]],
		"rumpf": "_rootJoint", "hals": ["Bone.002", "Bone.003"], "schwanz": [], "kopf": "Bone.003"},
	4: _KENCHOO,
	5: {"beine": [["Wolf_l_HindLeg_HipSHJnt", "Wolf_l_HindLeg_Knee1SHJnt", "Wolf_l_HindLeg_Knee2SHJnt"],
			["Wolf_l_FrontLeg_HipSHJnt", "Wolf_l_FrontLeg_KneeSHJnt", "Wolf_l_FrontLeg_AnkleSHJnt"],
			["Wolf_r_HindLeg_HipSHJnt", "Wolf_r_HindLeg_Knee1SHJnt", "Wolf_r_HindLeg_Knee2SHJnt"],
			["Wolf_r_FrontLeg_HipSHJnt", "Wolf_r_FrontLeg_KneeSHJnt", "Wolf_r_FrontLeg_AnkleSHJnt"]],
		"rumpf": "Wolf_ROOTSHJnt", "hals": ["Wolf_Neck_01SHJnt", "Wolf_Neck_02SHJnt", "Wolf_Neck_TopSHJnt"],
		"schwanz": ["Wolf_Tail_01_02SHJnt", "Wolf_Tail_01_03SHJnt", "Wolf_Tail_01_04SHJnt", "Wolf_Tail_01_05SHJnt"],
		"kopf": "Wolf_Neck_TopSHJnt"},
	6: _KENCHOO,
}
## Kopf- und Beckenknochen der Modelle mit eigenen Animationen (für die Blickrichtung)
const KOEPFE := {7: ["Head", "Pelvis"]}

static var _szenen := {}
static var _mats := {}
static var _mass := {}          # Art -> {"skala", "drehung", "fuss", "einheit"}: einmal je Art aus der Haut gemessen
static var _bibliotheken := {}  # Art -> AnimationLibrary aus PULSE

enum Zustand { STEHEN, GEHEN, FLIEHEN, FOLGEN }

var _anim: AnimationPlayer
var _namen := {}
var _letzte := Vector3.INF
var _gang := 0.0
var _zustand := Zustand.STEHEN
var _ziel := Vector3.ZERO
var _warten := 0.0
var _pruef := 0.0
var _boden_takt := 0.0
var _folgen_bis := 0.0
var _ruhe := false
var _zufall := RandomNumberGenerator.new()


func _ready() -> void:
	_baue()
	if Engine.is_editor_hint():
		return
	add_to_group("tiere")
	_zufall.seed = hash(Vector2i(int(global_position.x * 10.0), int(global_position.z * 10.0)))
	_warten = _zufall.randf_range(1.0, 8.0)
	# mitbewegte Kollision (wie bei Gegnern auf Ebene 3): Spieler und Leute laufen nicht durch
	var k := AnimatableBody3D.new()
	k.name = "Koerper"
	k.collision_layer = 1
	k.collision_mask = 0
	k.set_meta("tier", true)     # Bodenstrahlen von Leuten und Tieren überspringen Tierkörper
	var form := CollisionShape3D.new()
	var box := BoxShape3D.new()
	var e: Vector3 = KOERPER[art]
	box.size = Vector3(e.x * 2.0, e.y, e.z * 2.0)
	form.shape = box
	form.position = Vector3(0, e.y / 2.0, 0)
	k.add_child(form)
	add_child(k)


func _baue() -> void:
	for k in get_children():
		if k.has_meta("tier_teil"):
			k.free()
	_anim = null
	var pfad := "res://modelle/tiere/%s.glb" % DATEIEN[art]
	if not _szenen.has(pfad):
		_szenen[pfad] = load(pfad) if ResourceLoader.exists(pfad) else null
	var s: PackedScene = _szenen[pfad]
	if s == null:
		return
	var m: Node3D = s.instantiate()
	m.set_meta("tier_teil", true)
	add_child(m)
	_fuesse_anhaengen(m)
	if not _mass.has(art):
		_mass[art] = _miss(m)
	var mass: Dictionary = _mass[art]
	m.scale = Vector3.ONE * float(mass["skala"])
	m.rotation.y = float(mass["drehung"])
	m.position = -(Basis(Vector3.UP, m.rotation.y) * (mass["fuss"] as Vector3)) * m.scale.x   # Mitte unter den Füßen auf 0
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		mi.visibility_range_end = 160.0
	_toene(m)
	var aps := m.find_children("*", "AnimationPlayer", true, false)
	_anim = aps[0] if not aps.is_empty() else null
	var skelett := m.find_children("*", "Skeleton3D", true, false)
	if _anim == null and not skelett.is_empty():
		_anim = AnimationPlayer.new()      # Modell ohne Animationen (Schwein): eigener Spieler
		m.add_child(_anim)
	if _anim == null:
		return
	if SKELETTE.has(art) and not skelett.is_empty():
		var bib := _pulse_bibliothek(skelett[0], float(mass["skala"]) * float(mass["einheit"]))
		if bib != null and not _anim.has_animation_library("pulse"):
			_anim.add_animation_library("pulse", bib)
	_ohne_wurzelbewegung(float(mass["skala"]) * float(mass["einheit"]))
	# eigene Animationen des Modells vor denen aus PULSE
	_namen.clear()
	for kurz in ["stehen", "grasen", "gehen", "traben", "laufen"]:
		for n in [kurz, "pulse/" + kurz]:
			if _anim.has_animation(n):
				_anim.get_animation(n).loop_mode = Animation.LOOP_LINEAR
				_namen[kurz] = n
				break
	_anim.playback_default_blend_time = 0.3
	if _namen.has("stehen"):
		_anim.play(_namen["stehen"])
		_anim.seek(fmod(absf(global_position.x * 1.7 + global_position.z), _anim.current_animation_length), true)


## Pfoten an die Beine hängen (Gerüst von kenchoo: Hund, Wolf, Schaf). Die Pfoten hängen an den IK-Zielen des
## Blender-Gerüsts (IKBackLeg, IKFrontLeg mit FFB, FF), die direkt an der Wurzel sitzen. Bewegte PULSE die Beine,
## blieben die Pfoten am Ruheort stehen, die Beine zogen sich wie Gummi dorthin (Rückmeldung: Laufanimationen der
## Tiere kaputt, 18.12.2026). Die IK-Ziele werden Kinder des untersten Beinknochens, ihre Lage in Ruhe bleibt; ihre
## Spuren in den eigenen Animationen des Modells (im Raum der Wurzel) fallen weg.
const PFOTEN := {"IKBackLeg.L": "BackLowerLeg.L", "IKBackLeg.R": "BackLowerLeg.R",
	"IKFrontLeg.L": "FrontLowerLeg.L", "IKFrontLeg.R": "FrontLowerLeg.R"}
func _fuesse_anhaengen(m: Node3D) -> void:
	if SKELETTE.get(art) != _KENCHOO:
		return
	var skelette := m.find_children("*", "Skeleton3D", true, false)
	if skelette.is_empty():
		return
	var sk: Skeleton3D = skelette[0]
	var weg := {}
	for pfote: String in PFOTEN:
		var b := _knochen(sk, pfote)
		var bein := _knochen(sk, PFOTEN[pfote])
		if b < 0 or bein < 0 or sk.get_bone_parent(b) == bein:
			continue
		var global := sk.get_bone_global_rest(b)
		sk.set_bone_parent(b, bein)
		sk.set_bone_rest(b, sk.get_bone_global_rest(bein).affine_inverse() * global)
		sk.reset_bone_pose(b)
		weg[sk.get_bone_name(b)] = true
		for k in sk.get_bone_children(b):
			weg[sk.get_bone_name(k)] = true
	# Beim Hund hängen zwei lose Teilchen (440 Punkte neben den Hinterpfoten, nicht Teil des Tiers) allein am
	# neutral_bone und blieben als dunkle Flecken am Boden liegen: auf Größe null ziehen.
	var neutral := _knochen(sk, "neutral_bone")
	if neutral >= 0:
		sk.set_bone_rest(neutral, Transform3D(Basis.from_scale(Vector3.ONE * 1e-4), Vector3.ZERO))
		sk.reset_bone_pose(neutral)
		weg[sk.get_bone_name(neutral)] = true
	if weg.is_empty():
		return
	for ap: AnimationPlayer in m.find_children("*", "AnimationPlayer", true, false):
		for n in ap.get_animation_list():
			var a := ap.get_animation(n)
			for t in range(a.get_track_count() - 1, -1, -1):
				var pfad := a.track_get_path(t)
				if pfad.get_subname_count() > 0 and weg.has(String(pfad.get_subname(0))):
					a.remove_track(t)


## Wurzelbewegung aus den eigenen Schleifen ziehen: Ein Gang, der nicht dort endet, wo er anfängt, trägt das Tier
## vorwärts (der Esel 1,4 m je Schritt), das Spiel bewegt es aber selbst. Der lineare Anteil wird abgezogen (das Wiegen
## bleibt), seine Geschwindigkeit merkt sich das Tier als Eigentempo der Animation. Einmal je Animation (geteilt).
static var _eigentempo := {}    # Animation -> m/s im Spiel
func _ohne_wurzelbewegung(einheit: float) -> void:
	for n in _anim.get_animation_list():
		if String(n).begins_with("pulse/"):
			continue
		var a := _anim.get_animation(n)
		if a.has_meta("ohne_wurzel"):
			continue
		a.set_meta("ohne_wurzel", true)
		var weg := 0.0
		for t in a.get_track_count():
			var k := a.track_get_key_count(t)
			if a.track_get_type(t) != Animation.TYPE_POSITION_3D or k < 2 or a.length <= 0.0:
				continue
			var anfang: Vector3 = a.track_get_key_value(t, 0)
			var ende: Vector3 = a.track_get_key_value(t, k - 1)
			var d := ende - anfang
			var span := Vector3.ZERO
			for i in k:
				span = span.max(((a.track_get_key_value(t, i) as Vector3) - anfang).abs())
			# nur Spuren, die wirklich wandern (mehr als ein Drittel ihres Ausschlags), nicht ein wenig offene Schleifen
			if d.length() < 0.34 * span.length() or d.length() < 1e-4:
				continue
			for i in k:
				var z := a.track_get_key_time(t, i) / a.length
				a.track_set_key_value(t, i, (a.track_get_key_value(t, i) as Vector3) - d * z)
			weg = maxf(weg, d.length())
		if weg * einheit / a.length > 0.2:      # darunter: Schleife nur ungenau geschlossen, kein Gang
			_eigentempo[a] = weg * einheit / a.length


## Maße eines Modells: Skala auf die echte Höhe, Drehung so, dass der Kopf nach -z blickt, Mitte unter den Füßen.
## Gemessen an der Haut im ersten Bild des eigenen Stehens (sonst in Ruhehaltung): Die Hülle der Netze stimmt bei
## Modellen aus FBX nicht (Zentimeter, Bindematrizen), und manche Ruhehaltung hängt den Schweif unter die Hufe.
func _miss(m: Node3D) -> Dictionary:
	var aps := m.find_children("*", "AnimationPlayer", true, false)
	if not aps.is_empty() and (aps[0] as AnimationPlayer).has_animation("stehen"):
		var ap: AnimationPlayer = aps[0]
		ap.play("stehen")
		ap.seek(0.0, true)
	var huelle := _huelle(m)
	var skelette := m.find_children("*", "Skeleton3D", true, false)
	var drehung := 0.0
	var einheit := 1.0
	if not skelette.is_empty():
		var sk: Skeleton3D = skelette[0]
		var zu_m := _relativ(sk, m)
		einheit = zu_m.basis.get_scale().x
		# Blick: vom Rumpf (Becken) zum Kopf
		var namen: Array = [SKELETTE[art]["kopf"], SKELETTE[art]["rumpf"]] if SKELETTE.has(art) else KOEPFE.get(art, ["", ""])
		var kopf := _knochen(sk, namen[0])
		var hinten := _knochen(sk, namen[1])
		if kopf >= 0 and hinten >= 0:
			var d := (zu_m * sk.get_bone_global_pose(kopf)).origin - (zu_m * sk.get_bone_global_pose(hinten)).origin
			# Drehung um y, die den Blick nach -z bringt (Basis(UP, w) dreht +z um w zu +x hin)
			drehung = PI - atan2(d.x, d.z)
	var hoch := maxf(huelle.size.y, 0.001)
	var mitte := huelle.get_center()
	return {"skala": HOEHEN[art] / hoch, "drehung": drehung, "fuss": Vector3(mitte.x, huelle.position.y, mitte.z), "einheit": einheit}


## Hülle der Haut in der jetzigen Haltung (Raum des Modells), aus einer Auswahl von Punkten je Fläche
static func _huelle(m: Node3D) -> AABB:
	var aabb := AABB()
	var erst := true
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		var sk := mi.get_node_or_null(mi.skeleton) as Skeleton3D
		if mi.mesh == null:
			continue
		if mi.skin == null or sk == null:
			var a: AABB = _relativ(mi, m) * mi.get_aabb()
			aabb = a if erst else aabb.merge(a)
			erst = false
			continue
		var bindung: Array[Transform3D] = []
		var zu_m := _relativ(sk, m)
		for i in mi.skin.get_bind_count():
			var b := mi.skin.get_bind_bone(i)
			if b < 0:
				b = sk.find_bone(mi.skin.get_bind_name(i))
			bindung.append(zu_m * sk.get_bone_global_pose(maxi(b, 0)) * mi.skin.get_bind_pose(i))
		for f in mi.mesh.get_surface_count():
			var arr := mi.mesh.surface_get_arrays(f)
			var punkte: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var knochen = arr[Mesh.ARRAY_BONES]
			var gewichte = arr[Mesh.ARRAY_WEIGHTS]
			if knochen == null or punkte.is_empty():
				continue
			var je: int = knochen.size() / punkte.size()
			for j in range(0, punkte.size(), maxi(1, punkte.size() / 600)):
				var p := Vector3.ZERO
				for k in je:
					var w: float = gewichte[j * je + k]
					if w > 0.0:
						p += w * (bindung[knochen[j * je + k]] * punkte[j])
				if erst:
					aabb = AABB(p, Vector3.ZERO)
					erst = false
				else:
					aabb = aabb.expand(p)
	return aabb


## Lage eines Knotens im Raum eines Vorfahren (ohne Szenenbaum: der Bau läuft auch vor dem Einhängen)
static func _relativ(n: Node, vorfahr: Node) -> Transform3D:
	var t := Transform3D()
	while n != null and n != vorfahr:
		if n is Node3D:
			t = (n as Node3D).transform * t
		n = n.get_parent()
	return t


## Knochen nach Namen ohne die Nummer, die der glTF-Import anhängt
static func _knochen(sk: Skeleton3D, name: String) -> int:
	if name == "":
		return -1
	var b := sk.find_bone(name)
	if b >= 0:
		return b
	for i in sk.get_bone_count():
		var n := sk.get_bone_name(i)
		if n.begins_with(name + "_") and n.substr(name.length() + 1).replace("_", "").is_valid_int():
			return i
	return -1


## Gehen, Traben und (ohne eigenes) Stehen aus PULSE, einmal je Art. einheit: Meter je Skeletteinheit im Spiel.
## Boden (Ursprung des Tiers, die Füße stehen dort) im Raum des Skeletts, über die Kette der Eltern (das Tier muss
## dafür noch nicht im Baum hängen)
func _boden_im_skelett(sk: Skeleton3D) -> Vector3:
	var t := Transform3D()
	var n: Node = sk
	while n != null and n != self:
		if n is Node3D:
			t = (n as Node3D).transform * t
		n = n.get_parent()
	return t.affine_inverse() * Vector3.ZERO


func _pulse_bibliothek(sk: Skeleton3D, einheit: float) -> AnimationLibrary:
	if _bibliotheken.has(art):
		return _bibliotheken[art]
	var bau_art: Dictionary = SKELETTE[art]
	# Modell mit eigenem Stehen (Pferd): PULSE rechnet von der Ruhehaltung aus, beim Pferd mit steil aufgerichtetem
	# Hals und waagrecht abstehendem Schweif. Die Ruhehaltung wird vorher das erste Bild des Stehens (die eigenen
	# Animationen speichern absolute Posen und bleiben unberührt; die Haut hängt an den Bindematrizen).
	if _anim.has_animation("stehen"):
		_anim.play("stehen")
		_anim.seek(0.0, true)
		for b in sk.get_bone_count():
			sk.set_bone_rest(b, sk.get_bone_pose(b))
	var echt := func(namen: Array) -> PackedStringArray:
		var r := PackedStringArray()
		for n in namen:
			var b := _knochen(sk, n)
			if b >= 0:
				r.append(sk.get_bone_name(b))
		return r
	var beine := []
	for kette in bau_art["beine"]:
		var k: PackedStringArray = echt.call(kette)
		if k.size() != kette.size():
			push_error("Tier %s: Beinkette unvollständig: %s" % [DATEIEN[art], kette])
			_bibliotheken[art] = null
			return null
		beine.append(k)
	var rumpf: PackedStringArray = echt.call([bau_art["rumpf"]])
	var wurzel := _anim.get_node_or_null(_anim.root_node)
	var bau := {"beine": beine, "rumpf": rumpf[0] if not rumpf.is_empty() else "",
		"hals": echt.call(bau_art["hals"]), "schwanz": echt.call(bau_art["schwanz"]),
		"pfad": String(wurzel.get_path_to(sk)) if wurzel != null else ".", "einheit": einheit,
		"beuge": BEUGE.get(art, 0.7), "boden": _boden_im_skelett(sk)}
	var bib := AnimationLibrary.new()
	bib.add_animation("gehen", PulseGang.erzeuge(sk, bau, 0, GEHEN[art]))
	bib.add_animation("traben", PulseGang.erzeuge(sk, bau, 1, LAUFEN[art] * 0.6))
	bib.add_animation("stehen", PulseGang.erzeuge_ruhe(sk, bau, 3.6))
	_bibliotheken[art] = bib
	return bib


## Fell tönen: Vervielfachung der Grundfarbe aller Flächen (Augen und Hufe werden mitgetönt, fällt bei der Größe nicht auf)
func _toene(m: Node3D) -> void:
	var farbe: Color = fell if fell.a > 0.0 else TOENUNG.get(art, Color(1, 1, 1))
	if fell.a <= 0.0 and art == 0:
		farbe = PFERDEFELLE[absi(hash(_platz())) % PFERDEFELLE.size()]
	if farbe.a <= 0.0:
		farbe = Color(1, 1, 1)
	var werte: Dictionary = FELL[art]
	# je Tier: Saat, weiße Fesseln (Pferde: meist keine, sonst eine bis vier)
	var z := RandomNumberGenerator.new()
	z.seed = hash(_platz()) ^ 0x5f3759df
	var saat := z.randf()
	var socken := Vector4.ZERO
	if art == 0 and z.randf() < 0.45:
		for b in 4:
			socken[b] = 1.0 if z.randf() < 0.45 else 0.0
	var tier_inv := global_transform.affine_inverse() if is_inside_tree() else Transform3D()
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		for f in mi.mesh.get_surface_count():
			var basis := mi.mesh.surface_get_material(f) as BaseMaterial3D
			if basis == null or basis.albedo_texture == null or basis.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
				continue
			var ton := Vector3(farbe.r, farbe.g, farbe.b)
			var schluessel := "%d|%s" % [basis.get_instance_id(), ton]
			if not _mats.has(schluessel):
				var neu := ShaderMaterial.new()
				neu.shader = FELL_SHADER
				var albedo := basis.albedo_texture
				if UMGEFAERBT.has(art):
					albedo = load(UMGEFAERBT[art])
				neu.set_shader_parameter("albedo_tex", albedo)
				neu.set_shader_parameter("farbe", ton * Vector3(basis.albedo_color.r, basis.albedo_color.g, basis.albedo_color.b))
				if basis.normal_enabled and basis.normal_texture != null:
					neu.set_shader_parameter("normal_tex", basis.normal_texture)
					neu.set_shader_parameter("mit_normal", true)
				if basis.roughness_texture != null:
					neu.set_shader_parameter("rau_tex", basis.roughness_texture)
					neu.set_shader_parameter("mit_rau", true)
				for w: String in werte:
					neu.set_shader_parameter(w, werte[w])
				_mats[schluessel] = neu
			mi.set_surface_override_material(f, _mats[schluessel])
		# Raum des Tiers je Netz (fest: das Netz hängt unbewegt unter dem Tier), Höhe und Abweichungen je Tier
		var r := tier_inv * mi.global_transform if is_inside_tree() else mi.transform
		mi.set_instance_shader_parameter("raum_x", Vector4(r.basis.x.x, r.basis.y.x, r.basis.z.x, r.origin.x))
		mi.set_instance_shader_parameter("raum_y", Vector4(r.basis.x.y, r.basis.y.y, r.basis.z.y, r.origin.y))
		mi.set_instance_shader_parameter("raum_z", Vector4(r.basis.x.z, r.basis.y.z, r.basis.z.z, r.origin.z))
		mi.set_instance_shader_parameter("hoehe", HOEHEN[art])
		mi.set_instance_shader_parameter("saat", saat)
		mi.set_instance_shader_parameter("socken", socken)


func _platz() -> Vector2i:
	return Vector2i(roundi(global_position.x * 2.0), roundi(global_position.z * 2.0)) if is_inside_tree() else Vector2i.ZERO


func _process(delta: float) -> void:
	if Engine.is_editor_hint() or _anim == null:
		return
	_verhalten(delta)
	var p := global_position
	var tempo := 0.0
	if _letzte != Vector3.INF and delta > 0.0:
		tempo = Vector2(p.x - _letzte.x, p.z - _letzte.z).length() / delta
	_letzte = p
	if tempo > 15.0:
		tempo = 0.0
	_gang = lerpf(_gang, tempo, clampf(delta * 6.0, 0.0, 1.0))
	var ziel: String = _namen.get("stehen", "")
	var s := 1.0
	if _gang > GEHEN[art] * 1.6 and (_namen.has("laufen") or _namen.has("traben")):
		# Galopp (eigene Animation, für LAUFEN gemacht) oder Trab (PULSE: schlupffrei bei 0,6 · LAUFEN)
		if _namen.has("laufen"):
			ziel = _namen["laufen"]
			s = _gang / _tempo_von(ziel, LAUFEN[art])
		else:
			ziel = _namen["traben"]
			s = _gang / _tempo_von(ziel, LAUFEN[art] * 0.6)
		s = clampf(s, 0.5, 1.8)
	elif _gang > 0.15:
		ziel = _namen.get("gehen", ziel)
		s = clampf(_gang / _tempo_von(ziel, GEHEN[art]), 0.5, 1.8)
	elif _ruhe and _namen.has("grasen"):
		ziel = _namen["grasen"]     # Vieh grast im Stehen
	elif _ruhe:
		s = 0.6                     # ruhiger Atem
	if ziel != "" and _anim.current_animation != ziel:
		_anim.play(ziel)
	_anim.speed_scale = s
	_laute(delta)


## Geschwindigkeit, für die eine Animation gemacht ist: PULSE nach Vorgabe, eigene nach ihrer Wurzelbewegung, sonst
## die Vorgabe der Art
func _tempo_von(name: String, vorgabe: float) -> float:
	var a := _anim.get_animation(name)
	return maxf(float(_eigentempo.get(a, vorgabe)), 0.3)


## Geräusche (autoload/klang.gd), nur bis 40 m um die Kamera: ab und zu ein Ruf der Art (Pferde wiehern oder schnauben,
## Hunde bellen, wenn jemand nahe kommt), Hufschlag, wenn ein Pferd geht oder läuft
const RUFE := ["pferd_schnauben", "kuh", "schaf", "schwein", "hund", "katze", "hund", ""]
const RUF_ABSTAND := [[12.0, 40.0], [20.0, 60.0], [10.0, 35.0], [6.0, 20.0], [25.0, 70.0], [30.0, 90.0], [20.0, 60.0], [0.0, 0.0]]
var _ruf_in := -1.0
var _war_nah := false
var _anschlag_sperre := 0.0
var _huf_weg := 0.0
func _laute(delta: float) -> void:
	var kamera := get_viewport().get_camera_3d()
	if kamera == null or kamera.global_position.distance_squared_to(global_position) > 1600.0:
		return
	var klang := get_node_or_null("/root/Klang")
	if klang == null or RUFE[art] == "":
		return
	if _ruf_in < 0.0:
		_ruf_in = randf_range(2.0, RUF_ABSTAND[art][1])
	_ruf_in -= delta
	# ein Hund schlägt an, wenn jemand nahe kommt: einmal beim Herankommen (dann erst wieder, wenn man sich entfernt
	# hat), höchstens alle 8 s. Vorher wurde der Zähler in jedem Bild auf null gesetzt, solange man nahe stand: Der
	# Hund bellte jedes Bild, ein schmerzhaftes Knattern (Rückmeldung 28.11.2026).
	var sp := _spieler()
	_anschlag_sperre = maxf(_anschlag_sperre - delta, 0.0)
	if art == 4 and sp != null:
		var nah := sp.global_position.distance_to(global_position) < 6.0
		if nah and not _war_nah and _anschlag_sperre <= 0.0:
			_ruf_in = randf_range(0.2, 0.8)
			_anschlag_sperre = 8.0
		_war_nah = nah
	if _ruf_in <= 0.0:
		_ruf_in = randf_range(RUF_ABSTAND[art][0], RUF_ABSTAND[art][1])
		var ruf: String = RUFE[art]
		if art == 0 and randf() < 0.3:
			ruf = "pferd_wiehern"
		klang.spiele(ruf, global_position + Vector3.UP * HOEHEN[art] * 0.8, -6.0 if art in [3, 5] else -2.0, 35.0)
	# Hufschlag auf Stein und Erde
	if art == 0 and _gang > 0.3:
		_huf_weg += _gang * delta
		if _huf_weg > 0.9:
			_huf_weg = 0.0
			klang.spiele("huf", global_position, -6.0, 25.0)


# ---------- Verhalten ----------

func _spieler() -> Node3D:
	return get_tree().get_first_node_in_group("spieler") as Node3D


func _verhalten(delta: float) -> void:
	var sp := _spieler()
	var weit := sp == null or sp.global_position.distance_to(global_position) > 70.0
	if weit or revier.size() < 3:
		return
	var zum_spieler := sp.global_position - global_position
	zum_spieler.y = 0.0
	var abstand := zum_spieler.length()
	# scheue Tiere laufen vor dem Spieler weg
	if art in SCHEU and abstand < 3.2 and _zustand != Zustand.FLIEHEN:
		var weg := -zum_spieler.normalized() * 5.0
		var z := _im_revier(global_position + weg)
		if _frei_bis(z):
			_zustand = Zustand.FLIEHEN
			_ziel = z
	# Hunde schließen sich dem Spieler manchmal an
	if art == 4 and _zustand == Zustand.STEHEN and abstand < 6.0 and _zufall.randf() < delta * 0.15:
		_zustand = Zustand.FOLGEN
		_folgen_bis = Time.get_ticks_msec() / 1000.0 + _zufall.randf_range(15.0, 35.0)
	match _zustand:
		Zustand.STEHEN:
			_warten -= delta
			_ruhe = art in [0, 1, 2, 3, 7]
			if _warten <= 0.0:
				_neues_ziel()
		Zustand.GEHEN, Zustand.FLIEHEN:
			var tempo: float = LAUFEN[art] if _zustand == Zustand.FLIEHEN else GEHEN[art]
			_gehe(delta, _ziel, tempo, 0.3)
		Zustand.FOLGEN:
			if Time.get_ticks_msec() / 1000.0 > _folgen_bis or abstand > 14.0:
				_zustand = Zustand.STEHEN
				_warten = _zufall.randf_range(3.0, 8.0)
			elif abstand > 2.4:
				_gehe(delta, _im_revier(sp.global_position - zum_spieler.normalized() * 1.8), GEHEN[art] * (2.0 if abstand > 5.0 else 1.0), 0.2)
			else:
				_schaue_zu(sp.global_position, delta)
	# Boden unter den Füßen
	_boden_takt -= delta
	if _boden_takt <= 0.0:
		_boden_takt = 0.3
		var von := global_position + Vector3.UP * 1.2
		var abfrage := PhysicsRayQueryParameters3D.create(von, von + Vector3.DOWN * 3.0, 1)
		for versuch in 3:
			var treffer := get_world_3d().direct_space_state.intersect_ray(abfrage)
			if not treffer:
				break
			if treffer.collider.has_meta("tier"):
				abfrage.exclude += [treffer.rid]
				continue
			global_position.y = treffer.position.y
			break


func _neues_ziel() -> void:
	for versuch in 8:
		var p := _zufallspunkt()
		if p.distance_to(global_position) < 1.5:
			continue
		if _frei_bis(p):
			_ziel = p
			_zustand = Zustand.GEHEN
			_ruhe = false
			return
	_warten = _zufall.randf_range(2.0, 5.0)


func _gehe(delta: float, ziel: Vector3, tempo: float, toleranz: float) -> void:
	var d := ziel - global_position
	d.y = 0.0
	if d.length() < toleranz:
		if _zustand != Zustand.FOLGEN:
			_zustand = Zustand.STEHEN
			_warten = _zufall.randf_range(4.0, 14.0)
		return
	var r := d.normalized()
	# Hindernis direkt voraus (anderes Tier, Mensch, Mauer): stehen bleiben und neu überlegen
	_pruef -= delta
	if _pruef <= 0.0:
		_pruef = 0.25
		if not _frei_bis(global_position + r * 1.2, true):
			_zustand = Zustand.STEHEN
			_warten = _zufall.randf_range(1.0, 3.0)
			return
	global_position += r * minf(tempo * delta, d.length())
	_schaue_zu(global_position + r, delta * 3.0)


func _schaue_zu(p: Vector3, delta: float) -> void:
	var d := p - global_position
	if Vector2(d.x, d.z).length() < 0.01:
		return
	rotation.y = lerp_angle(rotation.y, atan2(-d.x, -d.z), clampf(delta * 4.0, 0.0, 1.0))


## Ist der Weg dorthin frei? Strahl in Kniehöhe gegen Mauern, Zäune und Häuser (und auf Wunsch Leute und Tiere).
func _frei_bis(p: Vector3, auch_leute := false) -> bool:
	var h := clampf(HOEHEN[art] * 0.4, 0.2, 0.7)
	var von := global_position + Vector3.UP * h
	var nach := Vector3(p.x, global_position.y + h, p.z)
	var abfrage := PhysicsRayQueryParameters3D.create(von, nach, 1 | 2 | 4 if auch_leute else 1)
	var eigen := get_node_or_null("Koerper")
	if eigen:
		abfrage.exclude = [eigen.get_rid()]
	return get_world_3d().direct_space_state.intersect_ray(abfrage).is_empty()


func _zufallspunkt() -> Vector3:
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for q in revier:
		lo = lo.min(q)
		hi = hi.max(q)
	for versuch in 20:
		var q := Vector2(_zufall.randf_range(lo.x, hi.x), _zufall.randf_range(lo.y, hi.y))
		if Geometry2D.is_point_in_polygon(q, revier):
			return Vector3(q.x, global_position.y, q.y)
	return global_position


func _im_revier(p: Vector3) -> Vector3:
	var q := Vector2(p.x, p.z)
	if Geometry2D.is_point_in_polygon(q, revier):
		return p
	# auf den nächsten Randpunkt ziehen
	var bester := q
	var beste_d := INF
	for i in revier.size():
		var a := revier[i]
		var b := revier[(i + 1) % revier.size()]
		var r := Geometry2D.get_closest_point_to_segment(q, a, b)
		if r.distance_to(q) < beste_d:
			beste_d = r.distance_to(q)
			bester = r
	var mitte := Vector2.ZERO
	for v in revier:
		mitte += v
	mitte /= revier.size()
	bester = bester.lerp(mitte, 0.08)
	return Vector3(bester.x, p.y, bester.y)
