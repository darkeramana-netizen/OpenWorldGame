extends SceneTree
## ARCHIVE im Spiel (autoload/speicher.gd, Engine-Klasse ArchivAblage): Spielstände als gepackte Ablage mit Prüfsumme,
## Beschreibung aus dem Kopf, drei Sicherungen; ein beschädigter Stand wird erkannt und die letzte Sicherung geladen
## (mit Hinweis), ein Absturz zwischen Schreiben und Umbenennen verliert nichts; alte Spielstände (Text) bleiben lesbar.
## Aufruf: godot --headless --path . --script res://tests/test_archive.gd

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


func _stand(geld: int) -> Dictionary:
	return {
		"version": 6, "gespeichert": "2026-12-02T10:00:00",
		"spielstand": {"spieler_name": "Probe", "rang": 4, "geld": geld, "flags": {"geloebnis": true}},
		"spielzeit": {"jahr": 1750, "tag": 23, "minuten": 600.0},
		"region": "drachenstein",
	}


func _verderbe(pfad: String) -> void:
	var f := FileAccess.open(pfad, FileAccess.READ_WRITE)
	f.seek(f.get_length() - 5)
	var b := f.get_8()
	f.seek(f.get_length() - 5)
	f.store_8(b ^ 0x5A)
	f.close()


func _lauf() -> void:
	await process_frame
	var SP := root.get_node("Speicher")
	pruefe(ClassDB.class_exists("ArchivAblage") and SP._ablage != null, "Engine-Modul ARCHIVE geladen (ArchivAblage)")
	if SP._ablage == null:
		_ende()
		return
	SP.ordner = "user://test_archive_speicher/"
	DirAccess.make_dir_recursive_absolute(SP.ordner)
	SP.loesche("1")
	SP.loesche("2")

	# Schreiben: Ablage, gepackt, Beschreibung im Kopf
	pruefe(SP._schreibe_daten("1", _stand(10)), "Spielstand geschrieben")
	var pfad: String = SP._pfad("1")
	pruefe(pfad.ends_with("platz_1.spiel") and SP._ablage.ist_ablage(pfad), "Als Ablage (platz_1.spiel)")
	# Packen: ein Spielstand in echter Größe (Akte, Märkte, Ereignisse)
	var gross := _stand(10)
	var akte := []
	for i in 150:
		akte.append({"text": "Verweis (Stufe 1): Posten vor der Ablösung verlassen. Eintrag %d" % i, "art": "verweis", "tag": 22 + i})
	gross["spielstand"]["akte"] = akte
	gross["civitas"] = root.get_node("Civitas").als_dict()
	gross["chronos"] = root.get_node("Chronos").als_dict()
	SP._schreibe_daten("2", gross)
	var text_laenge := JSON.stringify(gross, "\t").to_utf8_buffer().size()
	var datei_laenge := FileAccess.get_file_as_bytes(SP._pfad("2")).size()
	pruefe(datei_laenge * 3 < text_laenge, "Gepackt: %d statt %d Bytes" % [datei_laenge, text_laenge])
	SP.loesche("2")
	pruefe(SP.beschreibung("1").begins_with("Wächter Probe · 2. Ostermond 1750"), "Beschreibung aus dem Kopf: „%s“" % SP.beschreibung("1"))
	pruefe(int((SP._lies("1", true) as Dictionary)["spielstand"]["geld"]) == 10 and SP._hinweis_nach_laden == "", "Lesen ergibt den Stand, ohne Hinweis")

	# Sicherungen
	for g in [20, 30, 40]:
		SP._schreibe_daten("1", _stand(g))
	pruefe(FileAccess.file_exists(pfad + ".1") and FileAccess.file_exists(pfad + ".2") and FileAccess.file_exists(pfad + ".3"), "Drei Sicherungen")

	# Beschädigt: die letzte Sicherung wird geladen, mit Hinweis
	_verderbe(pfad)
	var gelesen: Dictionary = SP._lies("1", true)
	pruefe(int(gelesen["spielstand"]["geld"]) == 30 and "beschädigt" in SP._hinweis_nach_laden,
		"Beschädigter Stand erkannt, Sicherung geladen (Geld %d): „%s“" % [int(gelesen["spielstand"]["geld"]), SP._hinweis_nach_laden])
	SP._hinweis_nach_laden = ""
	pruefe(SP.existiert("1"), "Der Platz gilt weiter als belegt")
	SP._schreibe_daten("1", _stand(50))
	pruefe(int((SP._lies("1") as Dictionary)["spielstand"]["geld"]) == 50, "Danach wird normal weitergespeichert")

	# Absturz zwischen Schreiben und Umbenennen: der neue Stand liegt noch in der Zwischendatei
	DirAccess.rename_absolute(pfad, pfad + ".neu")
	pruefe(SP.existiert("1") and int((SP._lies("1", true) as Dictionary)["spielstand"]["geld"]) == 50,
		"Absturz beim Umbenennen: nichts verloren")
	SP._hinweis_nach_laden = ""
	DirAccess.remove_absolute(pfad + ".neu")

	# Alter Spielstand (reiner Text, platz_2.json) bleibt lesbar; der nächste Stand löst ihn ab
	var alt := FileAccess.open(SP._alter_pfad("2"), FileAccess.WRITE)
	alt.store_string(JSON.stringify(_stand(77)))
	alt.close()
	pruefe(SP.existiert("2") and int((SP._lies("2") as Dictionary)["spielstand"]["geld"]) == 77 and SP.beschreibung("2").begins_with("Wächter Probe"),
		"Alter Spielstand (Text) wird gelesen")
	SP._schreibe_daten("2", _stand(78))
	pruefe(not FileAccess.file_exists(SP._alter_pfad("2")) and SP._ablage.ist_ablage(SP._pfad("2")) and int((SP._lies("2") as Dictionary)["spielstand"]["geld"]) == 78,
		"Neu gespeichert: als Ablage, der alte Text ist abgelöst")

	# Löschen
	SP.loesche("1")
	SP.loesche("2")
	pruefe(not SP.existiert("1") and not FileAccess.file_exists(pfad + ".1") and not SP.existiert("2"), "Löschen entfernt Stand und Sicherungen")
	_ende()


func _ende() -> void:
	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
