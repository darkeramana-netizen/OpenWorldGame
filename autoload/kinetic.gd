extends Node
## Geschosse über das Engine-Modul KINETIC (custodum-engine, Klasse KineticBallistik; docs/technik-weg.md).
##
## Eine Musketenkugel fliegt: Schwerkraft, Luftwiderstand der Rundkugel (abhängig von der Machzahl), Luftdichte aus
## der Temperatur (EDEN), Wind (EDEN), Streuung des glatten Laufs. Treffer kommen nach der Flugzeit (100 m: 0,3 s),
## die Wirkung hängt von der Energie beim Aufprall ab. Ohne Bibliothek (oder mit KINETIC_AUS=1): ein gerader
## Strahl wie bisher, Treffer sofort.

## Geschossarten: Mündungsgeschwindigkeit (m/s), Kugeldurchmesser (m, Blei), Streuung des Laufs (rad je Achse)
const ARTEN := {
	# Steinschlossmuskete um 1750, Kaliber .75, Kugel .69 (17,5 mm, 31,8 g); 420 m/s nach Beschussversuchen
	"muskete": {"geschwindigkeit": 420.0, "durchmesser": 0.0175, "streuung": 0.004},
}
## Energie, ab der eine Kugel volle Wirkung hat (J); die Musketenkugel hat sie bis etwa 75 m
const VOLLE_WIRKUNG := 1500.0
## Reichweite des geraden Ersatzstrahls ohne Bibliothek (m)
const ERSATZ_WEITE := 80.0

var aktiv := false
var ballistik: Node3D = null
var _rueckrufe := {}            # Kennung -> Callable(ziel: Object, ort: Vector3, energie: float), ziel null: verflogen


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	if ClassDB.class_exists("KineticBallistik") and OS.get_environment("KINETIC_AUS") == "":
		ballistik = ClassDB.instantiate("KineticBallistik")
		ballistik.name = "Ballistik"
		add_child(ballistik)
		ballistik.getroffen.connect(_getroffen)
		ballistik.verflogen.connect(_verflogen)
		aktiv = true


## Ein Schuss von ort in richtung. schuetze wird nicht getroffen; zielfehler (rad) kommt zur Streuung des Laufs
## (Zittern, Hast, bewegtes Ziel). rueckruf(ziel, ort, energie) kommt beim Treffer, mit ziel = null, wenn die Kugel
## nichts traf.
func schiessen(ort: Vector3, richtung: Vector3, art: String, schuetze: Node, maske: int, zielfehler: float,
		rueckruf: Callable) -> void:
	var geschoss: Dictionary = (ARTEN[art] as Dictionary).duplicate()
	geschoss["streuung"] = sqrt(pow(float(geschoss["streuung"]), 2.0) + zielfehler * zielfehler)
	geschoss["maske"] = maske
	var aus: Array[RID] = []
	if schuetze is CollisionObject3D:
		aus.append((schuetze as CollisionObject3D).get_rid())
	if aktiv:
		_luft_nachfuehren(ort)
		var id: int = ballistik.abfeuern(ort, richtung, geschoss, aus, null)
		_rueckrufe[id] = rueckruf
		return
	# Ersatz: gerader Strahl, Treffer sofort (mit Zielfehler gestreut)
	var r := richtung.normalized()
	if float(geschoss["streuung"]) > 0.0:
		var a := r.cross(Vector3.UP if absf(r.y) < 0.9 else Vector3.RIGHT).normalized()
		var b := r.cross(a)
		r = (r + a * randfn(0.0, geschoss["streuung"]) + b * randfn(0.0, geschoss["streuung"])).normalized()
	var q := PhysicsRayQueryParameters3D.create(ort, ort + r * ERSATZ_WEITE, maske, aus)
	var t := get_viewport().find_world_3d().direct_space_state.intersect_ray(q)
	var v0: float = geschoss["geschwindigkeit"]
	var e := 0.5 * 11340.0 * PI / 6.0 * pow(float(geschoss["durchmesser"]), 3.0) * v0 * v0
	if t.is_empty():
		rueckruf.call(null, ort + r * ERSATZ_WEITE, 0.0)
	else:
		rueckruf.call(t["collider"], t["position"], e)


## Wirkung eines Treffers mit dieser Energie (0 … 1)
static func wirkung(energie: float) -> float:
	return clampf(energie / VOLLE_WIRKUNG, 0.0, 1.0)


func _getroffen(id: int, ziel: Object, ort: Vector3, _normale: Vector3, _v: Vector3, energie: float, _daten: Variant) -> void:
	var r: Callable = _rueckrufe.get(id, Callable())
	_rueckrufe.erase(id)
	if r.is_valid():
		r.call(ziel if is_instance_valid(ziel) else null, ort, energie)


func _verflogen(id: int, ort: Vector3, _daten: Variant) -> void:
	var r: Callable = _rueckrufe.get(id, Callable())
	_rueckrufe.erase(id)
	if r.is_valid():
		r.call(null, ort, 0.0)


## Luft am Schützen: Temperatur und Wind aus EDEN (eine Kugel fliegt höchstens einige hundert Meter)
func _luft_nachfuehren(ort: Vector3) -> void:
	var eden := get_node_or_null("/root/Eden")
	if eden == null or not eden.has_method("zustand"):
		return
	var z: Dictionary = eden.zustand(ort)
	ballistik.temperatur = float(z.get("temperatur", 15.0))
	ballistik.wind = z.get("wind", Vector3.ZERO)
