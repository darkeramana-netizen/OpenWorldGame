extends SceneTree
## CHRONOS im Spiel (autoload/chronos.gd, Engine-Klasse ChronosZeitplan): Sold zum Monatsanfang, die Frist der Prüfer
## (Gold über dem Sold), ein Schiff aus Velmund alle zehn Tage (Salz für den Markt), Boote im Sturm, die Leute erzählen
## davon, Speichern und Laden, kein Sold für übersprungene Jahre.
## Aufruf: godot --headless --path . --script res://tests/test_chronos.gd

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


func _merke(_s: String, text: String, _o: Array) -> void:
	_zeile = text


func _tage(n: int) -> void:
	root.get_node("Spielzeit").vorspulen(24.0 * n)


## Tage bis zum nächsten Monatsanfang (1. Tag des Monats beginnt)
func _bis_monatsanfang() -> void:
	var Z := root.get_node("Spielzeit")
	_tage(1)
	while Z.tag_im_monat() != 1:
		_tage(1)


func _lauf() -> void:
	await process_frame
	var C := root.get_node("Chronos")
	var S := root.get_node("Spielstand")
	var Z := root.get_node("Spielzeit")
	var E := root.get_node("Eden")
	var D := root.get_node("Dialog")
	pruefe(C.aktiv and ClassDB.class_exists("ChronosZeitplan"), "Engine-Modul CHRONOS geladen (ChronosZeitplan)")
	if not C.aktiv:
		_ende()
		return
	pruefe(C.zeitplan.namen().size() == 6, "Sechs Ereignisse aus daten/ereignisse.json (%s)" % ", ".join(C.zeitplan.namen()))
	D.zeile_gezeigt.connect(_merke)
	root.get_node("Speicher").region = "drachenstein"
	S.zuruecksetzen("Probe")
	Z.zuruecksetzen()
	root.get_node("Civitas").neues_spiel()
	C.neues_spiel()
	E.immer_klar = true

	# Sold: Wächter (Rang 4) bekommen drei Schillinge zum Monatsanfang, einmal je Monat
	S.setze_rang(4)
	var geld: int = S.geld
	_bis_monatsanfang()
	var nach_einem: int = S.geld
	_tage(6)
	var vor_dem_naechsten: int = S.geld
	_tage(1)
	pruefe(nach_einem - geld == 36 and vor_dem_naechsten == nach_einem and S.geld - nach_einem == 36,
		"Sold zum Monatsanfang: drei Schillinge, einmal je Monat")

	# Frist der Prüfer: Gold angenommen (wie im Dialog), nicht gemeldet → nach drei Tagen Anzeige
	D.wirkungen_anwenden({"setze": ["gold_angenommen"], "merke_tag": "gold_tag"})
	_tage(2)
	var vorher: bool = S.hat_flag("gold_angezeigt")
	_tage(1)
	pruefe(not vorher and S.hat_flag("gold_angezeigt") and int(S.verfahren.get("stufe", 0)) == 3,
		"Gold nicht gemeldet: am dritten Tag Anzeige (Stufe %d)" % int(S.verfahren.get("stufe", 0)))
	S.zuruecksetzen("Probe")
	S.setze_rang(4)
	D.wirkungen_anwenden({"setze": ["gold_angenommen"], "merke_tag": "gold_tag"})
	_tage(1)
	S.setze_flag("gold_gemeldet")
	_tage(5)
	pruefe(not S.hat_flag("gold_angezeigt") and S.verfahren.is_empty(), "Gold gemeldet: keine Anzeige")

	# Schiff aus Velmund: alle zehn Tage, zwei Tage im Hafen, Salz für den Markt
	S.alarmstufe = 1
	var anzahl: int = C.zeitplan.anzahl("velmund_schiff")
	var salz_vorher: float = root.get_node("Civitas").wirtschaft.vorrat("drachenstein", "salz")
	while C.seit("velmund_schiff") != 0:
		salz_vorher = root.get_node("Civitas").wirtschaft.vorrat("drachenstein", "salz")
		_tage(1)
	pruefe(C.zustand("velmund_schiff") and S.pruefe_bedingung("zustand_velmund_schiff>=1"), "Das Schiff liegt im Hafen (Weltzustand)")
	var salz_nach: float = root.get_node("Civitas").wirtschaft.vorrat("drachenstein", "salz")
	pruefe(salz_nach > salz_vorher + 1500.0, "Es bringt Salz auf den Markt (%.0f → %.0f Pfund)" % [salz_vorher, salz_nach])
	_tage(10)
	pruefe(C.zeitplan.anzahl("velmund_schiff") == anzahl + 2 and C.seit("velmund_schiff") == 0, "Zehn Tage später das nächste")
	S.alarmstufe = 2
	_tage(12)
	pruefe(C.seit("velmund_schiff") >= 12, "Ab Alarmstufe 2 kommt kein Schiff")
	S.alarmstufe = 1

	# Boote im Sturm (Zufall, fest aus der Saat): in höchstens vierzig Sturmtagen geht eines verloren (20 % je Sturmtag), die Fischer erzählen davon
	C.zeitplan.saat = 1750      # fester Zufall für den Test
	E.immer_klar = false        # sonst hält EDEN das Wetter klar, auch gegen den erzwungenen Sturm
	E.erzwinge("sturm", 24.0 * 41)
	var boote: int = C.zeitplan.anzahl("boot_verloren")
	for i in 40:
		_tage(1)
		if C.zeitplan.anzahl("boot_verloren") > boote:
			break
	E.erzwinge("", 0.0)
	E.immer_klar = true
	pruefe(C.zeitplan.anzahl("boot_verloren") > boote, "Im Sturm kommt ein Boot nicht zurück (%d)" % (C.zeitplan.anzahl("boot_verloren") - boote))
	var satz: String = C.text_einsetzen("{chronik}", "Fischer Probe")
	pruefe(satz.begins_with("Heute") and "Boot" in satz, "Die Leute erzählen davon: „%s“" % satz.substr(0, 80))
	_tage(1)
	satz = C.text_einsetzen("{chronik}", "Fischer Probe")
	pruefe(satz.begins_with("Gestern") and S.pruefe_bedingung("chronik_neu>=1") and S.pruefe_bedingung("seit_boot_verloren<2"),
		"Am nächsten Tag: „%s“" % satz.substr(0, 40))
	_tage(6)
	pruefe(C.text_einsetzen("{chronik}", "Fischer Probe") == "" or not "Boot" in C.text_einsetzen("{chronik}", "Fischer Probe"),
		"Nach einer Woche erzählt man nichts mehr davon")

	# Speichern und Laden
	var stand: Dictionary = JSON.parse_string(JSON.stringify(C.als_dict()))
	var seit_schiff: int = C.seit("velmund_schiff")
	var chronik_vorher: int = (C.zeitplan.chronik() as Array).size()
	C.neues_spiel()
	C.aus_dict(stand)
	pruefe(C.seit("velmund_schiff") == seit_schiff and (C.zeitplan.chronik() as Array).size() == chronik_vorher,
		"Speichern und Laden (über JSON): gleiche Läufe und Chronik")

	# Zeitsprung über ein Jahr (Ende des Probejahrs): kein Sold für die übersprungenen Monate
	geld = S.geld
	Z.zeitsprung(1)
	_tage(1)
	pruefe(S.geld - geld <= 36, "Zeitsprung über ein Jahr: höchstens ein Sold, nicht zwölf (%d Heller)" % (S.geld - geld))
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
