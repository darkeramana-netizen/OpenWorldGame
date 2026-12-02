extends SceneTree
## CIVITAS im Spiel (autoload/civitas.gd, Engine-Klasse CivitasWirtschaft): Märkte aus daten/wirtschaft.json, eine
## ruhige Woche, Sturm (Fisch knapp, die Fischhändlerin sagt warum), Alarm (Salz wird teuer), der Winter (Torf),
## Speichern und Laden, Preise in Worten, Märkte je Region, Bedingungen in Dialogen.
## Aufruf: godot --headless --path . --script res://tests/test_civitas.gd

var _ok := 0
var _fehler := 0


func pruefe(bedingung: bool, text: String) -> void:
	if bedingung:
		_ok += 1
		print("OK ", text)
	else:
		_fehler += 1
		print("FEHLER ", text)


func _initialize() -> void:
	_lauf.call_deferred()


var _zeile := ""


func _merke(_sprecher: String, text: String, _optionen: Array) -> void:
	_zeile = text


## Erste Zeile eines Dialogs, dann zum Knoten über die Antwort mit diesem Text
func _sage(dialog: String, sprecher: String, antwort := "") -> String:
	var D := root.get_node("Dialog")
	D.starte(dialog, sprecher)
	if antwort != "":
		var knoten: Dictionary = D._knoten
		if knoten.has("weiter") and not knoten.has("optionen"):
			D.waehle(0)
		for i in D._sichtbare_optionen.size():
			if antwort in String(D._sichtbare_optionen[i]["text"]):
				D.waehle(i)
				break
	var z := _zeile
	D.beende()
	return z


func _tage(n: int) -> void:
	root.get_node("Spielzeit").vorspulen(24.0 * n)


func _lauf() -> void:
	await process_frame
	var C := root.get_node("Civitas")
	var S := root.get_node("Spielstand")
	var E := root.get_node("Eden")
	var Z := root.get_node("Spielzeit")
	pruefe(C.aktiv and ClassDB.class_exists("CivitasWirtschaft"), "Engine-Modul CIVITAS geladen (CivitasWirtschaft)")
	if not C.aktiv:
		_ende()
		return
	pruefe(Array(C.wirtschaft.maerkte()) == ["drachenstein", "riverlock", "dorf"] and C.wirtschaft.gueter().size() == 9,
		"Drei Märkte, neun Güter aus daten/wirtschaft.json")
	root.get_node("Dialog").zeile_gezeigt.connect(_merke)
	root.get_node("Speicher").region = "drachenstein"
	S.alarmstufe = 1
	C.neues_spiel()

	# Preise in Worten
	pruefe(C.preis_worte(1.0) == "einen Heller" and C.preis_worte(2.4) == "zwei Heller" and C.preis_worte(14.0) == "einen Schilling und zwei Heller"
		and C.preis_worte(24.0) == "zwei Schillinge", "Preise in Worten (%s, %s)" % [C.preis_worte(14.0), C.preis_worte(24.0)])

	# Ruhige Woche
	E.erzwinge("klar", 24.0 * 8)
	_tage(7)
	pruefe(C.tage == 7, "Jeder Spieltag ein Schritt (%d)" % C.tage)
	pruefe(absf(C.preis("brot") - 1.0) < 0.3 and absf(C.preis("fisch") - 2.0) < 0.6,
		"Ruhige Woche: Brot %.2f, Fisch %.2f Heller" % [C.preis("brot"), C.preis("fisch")])
	var gruss := _sage("haendlerin", "Händlerin Grete Lohm")
	pruefe("Frisches Brot, einen Heller der Laib" in gruss, "Grete Lohm nennt den Brotpreis: „%s“" % gruss.substr(0, 60))
	var marit := _sage("stadt_haendler", "Fischhändlerin Marit Hoff", "Wie läuft der Handel?")
	pruefe(marit.begins_with("Das Pfund Fisch kostet zwei Heller"), "Die Fischhändlerin über ihre Ware: „%s“" % marit.substr(0, 70))

	# Sturm: zwei Tage bleiben die Fischer im Hafen
	E.erzwinge("sturm", 48.0)
	_tage(2)
	E.erzwinge("klar", 24.0 * 3)
	var f: float = C.preis("fisch")
	marit = _sage("stadt_haendler", "Fischhändlerin Marit Hoff", "Wie läuft der Handel?")
	pruefe(f > 3.0 and C.grund("fisch") == "sturm", "Nach dem Sturm: Fisch %.2f Heller, Grund %s" % [f, C.grund("fisch")])
	pruefe("Sturm" in marit and "statt zwei" in marit, "Sie sagt es: „%s“" % marit.substr(0, 110))
	pruefe(S.pruefe_bedingung("lage_fisch<70") and not S.pruefe_bedingung("lage_brot<70"), "Bedingungen: lage_fisch<70 gilt, lage_brot<70 nicht")
	var buerger := _sage("stadt_buerger", "Bürgerin Hedda Korn", "Wie lebt es sich")
	pruefe("Fisch" in buerger, "Die Bürgerin erwähnt, was auffällt: „%s“" % buerger.substr(0, 80))
	_tage(3)
	pruefe(C.preis("fisch") < 2.6, "Drei ruhige Tage danach: Fisch wieder %.2f Heller" % C.preis("fisch"))

	# Speichern und Laden
	var gespeichert: Dictionary = C.als_dict()
	var p_vorher: float = C.preis("korn")
	C.neues_spiel()
	C.aus_dict(JSON.parse_string(JSON.stringify(gespeichert)))
	pruefe(absf(C.preis("korn") - p_vorher) < 1e-6 and absf(C.preis("fisch") - float(gespeichert["drachenstein"]["preis"][2])) < 1e-6,
		"Speichern und Laden (über JSON) ergibt dieselben Preise")

	# Alarm: über Riverlock kommt nichts mehr; Salz wird über Wochen teuer
	S.alarmstufe = 2
	_tage(10)
	var salz := _sage("kaufmann_velmund", "Kaufmann aus Velmund", "Was führt Euch hierher?")
	pruefe(C.preis("salz") > 6.0 and C.grund("salz") == "handel_zu", "Nach zehn Tagen Alarm: Salz %.1f Heller statt vier" % C.preis("salz"))
	pruefe("Riverlock" in salz, "Der Kaufmann: „%s“" % salz.substr(0, 110))
	S.alarmstufe = 1
	_tage(5)

	# Winter: Torf wird teurer (mehr Bedarf, kein Stich)
	var torf_sommer: float = C.preis("torf")
	while Z.monat() != 0:      # bis in den Hartung
		_tage(1)
	pruefe(C.preis("torf") > torf_sommer * 1.2 and C.grund("torf") == "winter", "Im Hartung: Torf %.1f Heller (im Sommer %.1f)" % [C.preis("torf"), torf_sommer])

	# Märkte je Region
	root.get_node("Speicher").region = "riverlock"
	var r: String = C.markt_hier()
	root.get_node("Speicher").region = "nordstrasse"
	pruefe(r == "riverlock" and C.markt_hier() == "dorf", "Märkte je Region: Riverlock, sonst Dorf")
	root.get_node("Speicher").region = "drachenstein"
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
