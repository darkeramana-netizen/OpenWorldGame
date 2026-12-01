extends Node
## Interaktion über das Engine-Modul NEXUS (custodum-engine, Klasse NexusWelt; docs/technik-weg.md).
##
## - Ziel des Spielers: was er anschaut (Blick der Kamera) und was er sehen kann (keine Wand dazwischen); schaut er auf
##   nichts, das Nächste, das er sehen kann.
## - Türen fragen, ob jemand kommt, über das Raster statt über alle Personen (Register: Gruppen „interagierbar“ und
##   „personen“, abgeglichen einmal je Sekunde und sobald sich eine Gruppe oder die Szene ändert; Orte der Personen
##   nahe der Kamera zehnmal je Sekunde).
## - Plätze: Wer sich unterstellt, bekommt einen eigenen Platz unter dem Dach (Abstand zu den anderen).
## Ohne Bibliothek (oder mit NEXUS_AUS=1) gilt das bisherige Verhalten (das Nächste in Reichweite).

## Abstand zwischen Leuten, die sich unterstellen (m), und wie weit vom Unterstand sie suchen
const PLATZ_ABSTAND := 0.8
const PLATZ_RADIUS := 4.0

var aktiv := false
var welt: Node3D = null


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	if ClassDB.class_exists("NexusWelt") and OS.get_environment("NEXUS_AUS") == "":
		welt = ClassDB.instantiate("NexusWelt")
		welt.name = "Welt"
		welt.gruppen = PackedStringArray(["interagierbar", "personen"])
		add_child(welt)
		aktiv = true


## Ziel des Spielers: vorn im Blick und sichtbar, sonst das nächste sichtbare in Reichweite (oder null).
## Die Kandidaten kommen frisch aus der Gruppe (das Register wird nur einmal je Sekunde abgeglichen).
func ziel_fuer(spieler: CollisionObject3D, blick: Vector3, reichweite: float) -> Node3D:
	var ort := spieler.global_position
	var r2 := reichweite * reichweite
	var kandidaten: Array[Node3D] = []
	for k: Node3D in get_tree().get_nodes_in_group("interagierbar"):
		if k != spieler and ort.distance_squared_to(k.global_position) <= r2:
			kandidaten.append(k)
	if kandidaten.is_empty():
		return null
	var augen := ort + Vector3.UP * 1.6
	var aus: Array[RID] = [spieler.get_rid()]
	welt.reichweite = reichweite
	welt.kegel_grad = 70.0
	var z: Node3D = welt.ziel_aus(kandidaten, ort, blick, augen, aus, spieler)
	if z == null:
		welt.kegel_grad = 180.0
		z = welt.ziel_aus(kandidaten, ort, blick, augen, aus, spieler)
	return z


## Kommt jemand (eine gehende Person) waagrecht näher als weite an diesen Ort?
func jemand_kommt(ort: Vector3, weite: float) -> bool:
	return welt.einer_nahe(ort, weite, 3.0, PackedStringArray(["personen"]), &"unterwegs")


## Eigener Platz für eine Person nahe dem Wunschort (begehbar und gedeckt, wenn die Laufkarte es weiß).
## Ohne NEXUS oder ohne freien Platz: der Wunschort.
func platz(person: Object, wunsch: Vector3) -> Vector3:
	if not aktiv:
		return wunsch
	var zulaessig := func(p: Vector3) -> bool:
		if Anima.aktiv and Anima.wegnetz != null:
			return Anima.wegnetz.begehbar(p) and Anima.wegnetz.gedeckt(p)
		return true
	var p: Vector3 = welt.platz_belegen(person.get_instance_id(), wunsch, PLATZ_ABSTAND, PLATZ_RADIUS, zulaessig)
	return wunsch if p == Vector3.INF else p


func platz_frei(person: Object) -> void:
	if aktiv:
		welt.platz_freigeben(person.get_instance_id())
