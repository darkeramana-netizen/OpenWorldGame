extends Node
## Messung und Diagnose über das Engine-Modul SCOPE (custodum-engine, Klasse ScopeMessung; docs/technik-weg.md).
##
## Alle Engine-Module messen ihre teuren Stellen selbst (Messpunkte wie „cloth.takt“, „pathfinder.suche“, „anima“,
## „sonora“ …); dieses Autoload schließt jedes Bild ab und misst die Bildzeit („bild“). GDScript misst eigene Stellen:
##   var t := Scope.beginne()  …  Scope.ende("anima.gd", t)
## F8 blendet die Messanzeige ein: Bildrate, Bildzeit und die teuersten Messpunkte (Mittel, p95, Spitze je Bild,
## Aufrufe), aus den letzten 300 Bildern. Das Messwerkzeug (werkzeuge/messen/messung.gd) schreibt den Bericht mit,
## werkzeuge/messen/vergleich.gd vergleicht zwei Messungen. Ohne Bibliothek (oder mit SCOPE_AUS=1) misst nichts.

## So oft wird die Anzeige erneuert (s)
const ANZEIGE_TAKT := 0.25
## So viele Messpunkte zeigt die Anzeige
const ANZEIGE_ZEILEN := 14

var aktiv := false
var messung: RefCounted = null
var _letztes_bild := 0
var _anzeige: CanvasLayer = null
var _text: Label = null
var _takt := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 100000          # nach allen anderen: das Bild ist dann fertig
	if ClassDB.class_exists("ScopeMessung") and OS.get_environment("SCOPE_AUS") == "":
		messung = ClassDB.instantiate("ScopeMessung")
		aktiv = true
	_letztes_bild = Time.get_ticks_usec()


func _process(delta: float) -> void:
	if not aktiv:
		return
	messung.ende("bild", _letztes_bild)
	_letztes_bild = Time.get_ticks_usec()
	messung.bild_ende()
	if _anzeige != null and _anzeige.visible:
		_takt -= delta
		if _takt <= 0.0:
			_takt = ANZEIGE_TAKT
			_text.text = anzeige_text()


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and (event as InputEventKey).physical_keycode == KEY_F8:
		umschalten()


## Startzeit für eine eigene Messung (µs); 0 ohne SCOPE
func beginne() -> int:
	return int(messung.beginne()) if aktiv else 0


func ende(zone: String, start: int) -> void:
	if aktiv and start > 0:
		messung.ende(zone, start)


func bericht() -> Dictionary:
	return messung.bericht() if aktiv else {}


func zuruecksetzen() -> void:
	if aktiv:
		messung.zuruecksetzen()


# ---------- Messanzeige (F8) ----------

func umschalten() -> void:
	if not aktiv:
		return
	if _anzeige == null:
		_anzeige = CanvasLayer.new()
		_anzeige.layer = 99
		var grund := PanelContainer.new()
		grund.position = Vector2(12, 12)
		var stil := StyleBoxFlat.new()
		stil.bg_color = Color(0.05, 0.05, 0.06, 0.78)
		stil.set_content_margin_all(10)
		grund.add_theme_stylebox_override("panel", stil)
		_text = Label.new()
		var schrift := SystemFont.new()
		schrift.font_names = PackedStringArray(["DejaVu Sans Mono", "Consolas", "monospace"])
		_text.add_theme_font_override("font", schrift)
		_text.add_theme_font_size_override("font_size", 14)
		grund.add_child(_text)
		_anzeige.add_child(grund)
		add_child(_anzeige)
		_anzeige.visible = false
	_anzeige.visible = not _anzeige.visible
	_takt = 0.0


## Text der Messanzeige: Bild, dann die teuersten Messpunkte
func anzeige_text() -> String:
	var b := bericht()
	var bild: Dictionary = b.get("bild", {})
	var zeilen: Array[String] = []
	var mittel := float(bild.get("mittel_ms", 0.0))
	zeilen.append("SCOPE · %d fps · Bild %.1f ms (p95 %.1f, Spitze %.1f) · %d Bilder" % [
		roundi(1000.0 / maxf(mittel, 0.001)), mittel, float(bild.get("p95_ms", 0.0)), float(bild.get("max_ms", 0.0)),
		int(bild.get("bilder", 0))])
	zeilen.append("%-24s %8s %8s %8s %9s" % ["Messpunkt", "Mittel", "p95", "Spitze", "Aufrufe"])
	var liste: Array = []
	for name: String in b:
		if name != "bild":
			liste.append([float(b[name]["mittel_ms"]), name])
	liste.sort()
	liste.reverse()
	for e: Array in liste.slice(0, ANZEIGE_ZEILEN):
		var z: Dictionary = b[e[1]]
		zeilen.append("%-24s %8.3f %8.3f %8.3f %9.1f" % [e[1], z["mittel_ms"], z["p95_ms"], z["max_ms"], z["aufrufe"]])
	return "\n".join(zeilen)
