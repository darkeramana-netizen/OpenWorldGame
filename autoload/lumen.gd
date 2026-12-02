extends Node
## Lichtregie über das Engine-Modul LUMEN (custodum-engine, Klasse LumenRegie; docs/technik-weg.md).
##
## Jede Lampe und jedes Feuer (OmniLight3D, SpotLight3D) wird beim Eintritt in den Baum gemeldet. LUMEN
## - lässt Flammen flackern, Helligkeit und Farbe (dunkler wird röter), nur in der Nähe der Kamera (40 m);
## - blendet Lichter in der Ferne aus, wenn sie nicht schon eine eigene Einstellung haben;
## - gibt nur den wichtigsten Lichtern nahe der Kamera Schatten (Budget je Grafikstufe: Niedrig 0, Mittel 2, Hoch 4,
##   Episch 8), mit Spielraum, damit die Auswahl nicht springt. Lichter, die das Bauskript mit Schatten anlegt, gehen vor.
## Art eines Lichts: Meta "lumen_art" ("kerze", "fackel", "kamin", "laterne", "still"); sonst Meta "flackern" →
## Fackel (Unterwelt), warmes Licht → Kerze (sehr rotes → Kamin, Kohlebecken), alles andere still (Tageslichtschächte).
## Ohne Bibliothek (oder mit LUMEN_AUS=1) bleibt alles wie gebaut; die Unterwelt flackert dann selbst.

const ARTEN := {"still": 0, "kerze": 1, "fackel": 2, "kamin": 3, "laterne": 4}

var aktiv := false
var regie: Node = null


func _ready() -> void:
	if not ClassDB.class_exists("LumenRegie") or OS.get_environment("LUMEN_AUS") != "":
		return
	regie = ClassDB.instantiate("LumenRegie")
	regie.name = "Regie"
	add_child(regie)
	aktiv = true
	var grafik := get_node_or_null("/root/Grafik")
	regie.schatten = int(grafik.wert("licht_schatten")) if grafik != null else 4
	get_tree().node_added.connect(_knoten_neu)
	for l in get_tree().root.find_children("*", "Light3D", true, false):
		_knoten_neu(l)


func _knoten_neu(n: Node) -> void:
	if n is OmniLight3D or n is SpotLight3D:
		_melde.call_deferred(n)          # erst wenn das Licht fertig eingestellt ist


func _melde(l: Light3D) -> void:
	if is_instance_valid(l) and l.is_inside_tree():
		regie.melde(l, art_von(l))


## Art eines Lichts (Zahl für LumenRegie)
static func art_von(l: Light3D) -> int:
	if l.has_meta("lumen_art"):
		return int(ARTEN.get(String(l.get_meta("lumen_art")), 0))
	if l.has_meta("flackern"):
		return ARTEN["fackel"]
	var c := l.light_color
	if c.r >= 0.9 and c.b <= 0.7 and c.g > c.b:
		return ARTEN["kamin"] if c.g < 0.7 else ARTEN["kerze"]
	return ARTEN["still"]
