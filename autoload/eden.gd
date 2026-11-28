extends Node
## EDEN – Environmental Dynamics & Ecosystem Network (docs/07-eden.md). Stufe 1: Kern, Environment, Weather.
##
## Anbindung im Spiel: Der Rechenkern ist die C++-Klasse EdenKern aus dem Engine-Modul (custodum-engine/src/eden/),
## ohne Bibliothek die GDScript-Referenz szenen/eden/eden_kern.gd mit derselben Schnittstelle. Hier: Zeit und Ort an
## den Kern geben, den Zustand am Hörer an die Shader (globale Parameter) und die Darstellung
## (szenen/eden/eden_darstellung.gd) weiterreichen, Fragen der Verbraucher beantworten (Kampf, Wachen, Klang).

signal lage_gewechselt(name: String)

const KERN_GD := preload("res://szenen/eden/eden_kern.gd")
const DARSTELLUNG := preload("res://szenen/eden/eden_darstellung.gd")
const LAGE_NAMEN := {"klar": "Klarer Himmel", "heiter": "Heiter", "bewoelkt": "Bewölkt", "schauer": "Schauer",
	"regen": "Landregen", "sturm": "Sturm", "nebel": "Nebel"}
const JAHRESZEITEN := [&"winter", &"fruehling", &"sommer", &"herbst"]
const JAHRESZEIT_NAMEN := {&"winter": "Winter", &"fruehling": "Frühling", &"sommer": "Sommer", &"herbst": "Herbst"}

## Der Rechenkern (EdenKern aus C++ oder die GDScript-Referenz)
var kern: Object
## true, wenn der C++-Kern läuft
var nativ := false
## Für Tests, die kein Wetter prüfen: immer klarer Himmel
var immer_klar := false:
	set(w):
		immer_klar = w
		if kern != null:
			kern.set("immer_klar", w)
## Zustand am Hörer (Kamera), zehnmal je Sekunde
var hier := {}
## Pflanzen am Hörer (laub, frisch, faerbung, gras, schnee), zehnmal je Sekunde
var pflanzen := {}
var _takt := 0.0
var _letzte_lage := ""
var _darstellung: Node3D


func _init() -> void:
	# schon beim Erzeugen (Tests rufen den Kern, bevor _ready läuft)
	if ClassDB.class_exists("EdenKern") and OS.get_environment("EDEN_GDSCRIPT") == "":
		kern = ClassDB.instantiate("EdenKern")
		nativ = true
	else:
		kern = KERN_GD.new()
	kern.set("saat", 1750)
	kern.set("immer_klar", immer_klar)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	hier = zustand(Vector3.ZERO)
	_darstellung = DARSTELLUNG.new()
	_darstellung.name = "Darstellung"
	add_child(_darstellung)


func _process(delta: float) -> void:
	_takt -= delta
	if _takt > 0.0:
		return
	_takt = 0.1
	var ort := Vector3.ZERO
	var vp := get_viewport()
	var kamera := vp.get_camera_3d() if vp != null else null
	if kamera != null:
		ort = kamera.global_position
	hier = zustand(ort)
	pflanzen = vegetation(ort)
	var lage := lage_name(ort)
	if lage != _letzte_lage:
		_letzte_lage = lage
		lage_gewechselt.emit(lage)
	var w: Vector3 = hier["wind"]
	var staerke := Vector2(w.x, w.z).length()
	var richtung := Vector2(w.x, w.z) / staerke if staerke > 0.01 else Vector2(1, 0)
	RenderingServer.global_shader_parameter_set("eden_wind", Vector4(richtung.x, richtung.y, staerke, float(hier["boe"])))
	RenderingServer.global_shader_parameter_set("eden_naesse", float(hier["naesse"]))
	RenderingServer.global_shader_parameter_set("eden_schnee", float(hier["schneedecke"]))
	RenderingServer.global_shader_parameter_set("eden_pflanzen", Vector4(float(pflanzen["laub"]), float(pflanzen["frisch"]),
		float(pflanzen["faerbung"]), float(pflanzen["gras"])))
	RenderingServer.global_shader_parameter_set("eden_zweigschnee", float(pflanzen["schnee"]))


# ---------- Schnittstelle ----------

func zustand(ort: Vector3) -> Dictionary:
	return kern.zustand_bei(ort, _minuten())


func temperatur(ort: Vector3) -> float:
	return zustand(ort)["temperatur"]


func wind(ort: Vector3) -> Vector3:
	return zustand(ort)["wind"]


func regen(ort: Vector3) -> float:
	return zustand(ort)["regen"]


func nebel(ort: Vector3) -> float:
	return zustand(ort)["nebel"]


func naesse(ort: Vector3) -> float:
	return zustand(ort)["naesse"]


## Zustand der Pflanzen (EDEN Vegetation): laub, frisch, faerbung, gras, schnee (je 0..1)
func vegetation(ort: Vector3) -> Dictionary:
	return kern.vegetation_bei(ort, _minuten())


## Wie schnell man auf diesem Untergrund vorankommt (1 normal): Schlamm auf nassen Erdwegen, tiefer Schnee auf
## Wegen und Wiesen. untergrund wie Klang.untergrund ("erde", "gras", "stein", "holz").
func boden_faktor(untergrund: String, ort: Vector3) -> float:
	var z := zustand(ort)
	var nass := float(z["naesse"])
	var schnee := float(z["schneedecke"])
	match untergrund:
		"erde":
			return 1.0 - 0.22 * smoothstep(0.3, 0.9, nass) - 0.15 * smoothstep(0.2, 0.9, schnee)
		"gras":
			return 1.0 - 0.07 * smoothstep(0.4, 0.95, nass) - 0.2 * smoothstep(0.2, 0.9, schnee)
	return 1.0


## Sicht der Wachen und Gegner als Anteil (1 klarer Tag)
func sichtfaktor(ort: Vector3) -> float:
	return kern.sichtfaktor_bei(ort, _minuten())


## Wahrscheinlichkeit, dass eine Muskete unter freiem Himmel versagt
func zuendversager(ort: Vector3) -> float:
	return kern.zuendversager_bei(ort, _minuten())


func lage_jetzt(ort := Vector3.ZERO) -> String:
	return zustand(ort)["lage"]


func lage_name(ort := Vector3.ZERO) -> String:
	var z := zustand(ort)
	if float(z["schnee"]) > 0.05:
		return "Schneesturm" if z["lage"] == "sturm" else "Schneefall"
	return LAGE_NAMEN.get(z["lage"], "")


## Winter: Julmond bis Hornung; Frühling: Lenzing bis Wonnemond; Sommer: Brachet bis Ernting; Herbst: Scheiding bis Nebelung
func jahreszeit() -> StringName:
	var z := _spielzeit()
	var m: int = z.monat() if z != null else 3
	return JAHRESZEITEN[((m + 1) % 12) / 3]


func jahreszeit_name() -> String:
	return JAHRESZEIT_NAMEN[jahreszeit()]


## Eine Lage für eine Zeit erzwingen (Quests, Tests); stunden <= 0 hebt sie auf
func erzwinge(lage: String, stunden: float) -> void:
	kern.erzwinge(lage if stunden > 0.0 else "", _minuten(), _minuten() + stunden * 60.0)


func neues_spiel() -> void:
	aus_dict({"saat": randi() % 1000000})


func als_dict() -> Dictionary:
	return {"saat": int(kern.get("saat")), "lage": kern.erzwungen(), "lage_von": kern.erzwungen_von(),
		"lage_bis": kern.erzwungen_bis()}


func aus_dict(d: Dictionary) -> void:
	kern.set("saat", int(d.get("saat", 1750)))
	kern.erzwinge(String(d.get("lage", "")), float(d.get("lage_von", 0.0)), float(d.get("lage_bis", -1.0)))


func _spielzeit() -> Node:
	var baum := Engine.get_main_loop() as SceneTree
	return baum.root.get_node_or_null("Spielzeit") if baum != null else null


func _minuten() -> float:
	var z := _spielzeit()
	return z.absolute_minuten() if z != null else 720.0
