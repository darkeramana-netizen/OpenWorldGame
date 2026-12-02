extends Node
## Speichern und Laden. Spielstände liegen als JSON in user://speicher/
## (unter Windows: %APPDATA%/Godot/app_userdata/Ordo Custodum_ Der zweite Eid/speicher).

const STANDARD_ORDNER := "user://speicher/"
## Die Regionen der Welt. Neue Spiele beginnen in der ersten.
const REGIONEN := {
	"drachenstein": "res://szenen/welt/region_drachenstein.tscn",
	"riverlock": "res://szenen/welt/region_riverlock.tscn",
	"ashenveil": "res://szenen/welt/region_ashenveil.tscn",
	"nordstrasse": "res://szenen/welt/region_nordstrasse.tscn",
	"suedstrasse": "res://szenen/welt/region_suedstrasse.tscn",
	"kuestenweg": "res://szenen/welt/region_kuestenweg.tscn",
}
const START_REGION := "drachenstein"
const HAUPTMENUE := "res://szenen/oberflaeche/hauptmenue.tscn"
## Manuelle Plätze im Pausemenü. "auto" und "schnell" kommen dazu.
const PLAETZE: Array[String] = ["1", "2", "3"]
## 1: Hof als eigene Szene (Akt I). 2: Hof liegt in der Region Drachenstein.
const VERSION := 6
const OBERBURG_MITTE := Vector3(1.06, 14.5, -3.19)   # Umzug alter Spielstände (Version 6)
const MARKT_MITTE := Vector3(145.0, -14.6, 111.5)
## Höhe des Hofs aus Akt I in der Region Drachenstein (werkzeuge/bau/plan_drachenstein.py, HOF_Y)
const HOF_Y := 14.0
## Seit Version 4 liegt der Hof aus Akt I als Ordensvorwerk vor der Stadt am Küstenweg (plan_drachenstein.py, VORWERK)
const VORWERK := Vector3(75.0, 1.0, 490.0)
const VORWERK_DREH := 90.0

## Position und Blickrichtung des Spielers aus dem geladenen Spielstand.
## Die Spielfigur holt sie sich beim Start ab.
var ausstehender_spieler: Dictionary = {}
## Ordner der Spielstände. Tests setzen einen eigenen, damit echte Spielstände unberührt bleiben.
var ordner: String = STANDARD_ORDNER:
	set(wert):
		ordner = wert
		DirAccess.make_dir_recursive_absolute(ordner)
## Die Region, in der der Spieler gerade ist. Setzt die Region selbst beim Betreten (region.gd).
var region: String = START_REGION
## Name des Ankunftsorts der letzten Reise (z. B. "von_drachenstein"). Übergänge an Wegen
## lassen nur dann Tage vergehen, wenn man am anderen Ende hereingekommen ist.
var letzte_ankunft: String = ""
## Wahr, solange die alte Szene abgebaut wird. Posten werten das Verlassen dann nicht als Fehler.
var wechselt_szene: bool = false

var _autospeichern_vorgemerkt := false
## ARCHIVE (Engine-Modul, Klasse ArchivAblage; docs/technik-weg.md): Spielstände sicher schreiben (erst in eine
## Zwischendatei, dann umbenennen), mit Prüfsumme, gepackt, mit drei Sicherungen je Platz; beim Laden der neueste heile
## Stand. Dateien platz_<n>.spiel. Alte Spielstände (platz_<n>.json, reiner Text) bleiben lesbar. Ohne Bibliothek oder
## mit ARCHIVE_AUS=1 wie bisher reiner Text.
var _ablage: RefCounted = null
## Hinweis, der nach dem Laden erscheint (z. B. wenn eine Sicherung statt des beschädigten Stands geladen wurde)
var _hinweis_nach_laden := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if ClassDB.class_exists("ArchivAblage") and OS.get_environment("ARCHIVE_AUS") == "":
		_ablage = ClassDB.instantiate("ArchivAblage")
	_alte_spielstaende_uebernehmen()
	DirAccess.make_dir_recursive_absolute(ordner)
	# Nach Rangwechsel und Zeitsprung automatisch speichern,
	# sobald Gespräch und Blende vorbei sind (siehe _process).
	Spielstand.rang_geaendert.connect(func(_r: int) -> void: _autospeichern_vorgemerkt = true)
	Spielstand.blende.connect(func(_t: String, art: String) -> void: _autospeichern_vorgemerkt = art != "spielende")


func _process(_delta: float) -> void:
	if _autospeichern_vorgemerkt and kann_speichern() and not get_tree().paused:
		_autospeichern_vorgemerkt = false
		speichern("auto")


func _unhandled_input(event: InputEvent) -> void:
	if not _im_spiel() or Dialog.aktiv or Spielstand.eingabe_gesperrt or get_tree().paused:
		return
	if event.is_action_pressed("schnellspeichern"):
		if speichern("schnell"):
			Spielstand.meldung.emit("Schnell gespeichert.")
	elif event.is_action_pressed("schnellladen"):
		if existiert("schnell"):
			laden("schnell")
		else:
			Spielstand.meldung.emit("Noch kein Schnellspeicherstand vorhanden.")


func neues_spiel(name: String) -> void:
	_autospeichern_vorgemerkt = false
	Spielstand.zuruecksetzen(name if name.strip_edges() != "" else "Vertriebener")
	Spielzeit.zuruecksetzen()
	Eden.neues_spiel()
	Civitas.neues_spiel()
	Chronos.neues_spiel()
	ausstehender_spieler = {}
	region = START_REGION
	letzte_ankunft = ""
	_wechsle_zu(REGIONEN[region])


## Reist in eine andere Region, z. B. per Schiff mit der Lotsin. Die Zeit läuft weiter,
## nach der Ankunft erscheint eine Blende (und danach wird automatisch gespeichert).
func reise(ziel: String, ankunft: String, stunden: float = 0.0, text: String = "") -> void:
	if not REGIONEN.has(ziel):
		push_error("Unbekannte Region: " + ziel)
		return
	Dialog.beende()
	Spielzeit.vorspulen(stunden)
	ausstehender_spieler = {"ankunft": ankunft}
	letzte_ankunft = ankunft
	region = ziel
	await _wechsle_zu(REGIONEN[ziel])
	if text != "":
		Spielstand.blende.emit(text, "zwischen")


func kann_speichern() -> bool:
	return _im_spiel() and not Dialog.aktiv and not Spielstand.eingabe_gesperrt


func speichern(platz: String) -> bool:
	if not kann_speichern():
		return false
	var daten := {
		"version": VERSION,
		"gespeichert": Time.get_datetime_string_from_system(false, true),
		"spielstand": Spielstand.als_dict(),
		"spielzeit": Spielzeit.als_dict(),
		"eden": Eden.als_dict(),
		"civitas": Civitas.als_dict(),
		"chronos": Chronos.als_dict(),
		"spieler": _spieler_daten(),
		"region": region,
		"letzte_ankunft": letzte_ankunft,
	}
	return _schreibe_daten(platz, daten)


## Einen fertigen Spielstand auf einen Platz schreiben (ARCHIVE oder reiner Text)
func _schreibe_daten(platz: String, daten: Dictionary) -> bool:
	var text := JSON.stringify(daten, "\t")
	if _ablage != null:
		if not _ablage.schreibe(_pfad(platz), text.to_utf8_buffer(), _beschreibung_aus(daten)):
			push_error("Speichern fehlgeschlagen: %s" % _ablage.fehler())
			return false
		if FileAccess.file_exists(_alter_pfad(platz)):
			DirAccess.remove_absolute(_alter_pfad(platz))   # vom neuen Stand desselben Platzes abgelöst
		return true
	var datei := FileAccess.open(_pfad(platz), FileAccess.WRITE)
	if datei == null:
		push_error("Speichern fehlgeschlagen: %s" % error_string(FileAccess.get_open_error()))
		return false
	datei.store_string(text)
	return true


func laden(platz: String) -> bool:
	var daten := _lies(platz, true)
	if daten.is_empty():
		return false
	_autospeichern_vorgemerkt = false
	Dialog.beende()
	_ziehe_um(daten)
	Spielstand.aus_dict(daten.get("spielstand", {}))
	Spielzeit.aus_dict(daten.get("spielzeit", {}))
	Eden.aus_dict(daten.get("eden", {}))
	if daten.has("civitas"):
		Civitas.aus_dict(daten["civitas"])
	else:
		Civitas.neues_spiel()     # Spielstand von vor CIVITAS: Märkte beginnen gewöhnlich
	Chronos.aus_dict(daten.get("chronos", {}))
	ausstehender_spieler = daten.get("spieler", {})
	region = daten.get("region", START_REGION)
	letzte_ankunft = daten.get("letzte_ankunft", "")
	if not REGIONEN.has(region):
		region = START_REGION
	_wechsle_zu(REGIONEN[region])
	return true


func existiert(platz: String) -> bool:
	if _ablage != null and (_ablage.existiert(_pfad(platz)) or _ablage.existiert(_pfad(platz) + ".neu")):
		return true
	return FileAccess.file_exists(_pfad(platz)) or FileAccess.file_exists(_alter_pfad(platz))


## Einen Platz ganz löschen: Stand, Sicherungen und einen alten Stand
func loesche(platz: String) -> void:
	if _ablage != null:
		_ablage.loesche(_pfad(platz))
	for p in [_pfad(platz), _alter_pfad(platz)]:
		if FileAccess.file_exists(p):
			DirAccess.remove_absolute(p)


## Kurzbeschreibung für die Menüs, z. B. "Anwärter Ansel · 2. Ostermond 1750 · 12.03.2027 14:05".
func beschreibung(platz: String) -> String:
	# Mit ARCHIVE steht die Beschreibung im Kopf der Datei (ohne den Stand zu entpacken)
	if _ablage != null and _ablage.existiert(_pfad(platz)):
		var kopf: Dictionary = _ablage.kopf(_pfad(platz))
		if bool(kopf.get("ok", false)):
			return String(kopf["beschreibung"])
	var daten := _lies(platz)
	if daten.is_empty():
		return "leer"
	return _beschreibung_aus(daten)


func _beschreibung_aus(daten: Dictionary) -> String:
	var stand: Dictionary = daten.get("spielstand", {})
	var zeit: Dictionary = daten.get("spielzeit", {})
	var rang: int = clampi(int(stand.get("rang", 0)), 0, Spielstand.RAENGE.size() - 1)
	var tag_: int = clampi(int(zeit.get("tag", Spielzeit.STARTTAG)), 1, Spielzeit.TAGE_JE_JAHR)
	return "%s %s · %d. %s %d · %s" % [
		Spielstand.RAENGE[rang], stand.get("spieler_name", "?"),
		(tag_ - 1) % Spielzeit.TAGE_JE_MONAT + 1, Spielzeit.MONATE[(tag_ - 1) / Spielzeit.TAGE_JE_MONAT],
		int(zeit.get("jahr", Spielzeit.STARTJAHR)), String(daten.get("gespeichert", "")).replace("T", " ").left(16)]


## Der zuletzt geschriebene Spielstand, für "Fortsetzen" im Hauptmenü. Leer, wenn es keinen gibt.
func neuester_platz() -> String:
	var bester := ""
	var beste_zeit := 0
	for platz in ["auto", "schnell"] + PLAETZE:
		if existiert(platz):
			var datei := _pfad(platz) if FileAccess.file_exists(_pfad(platz)) else _alter_pfad(platz)
			var zeit := FileAccess.get_modified_time(datei)
			if zeit > beste_zeit:
				beste_zeit = zeit
				bester = platz
	return bester


func zum_hauptmenue() -> void:
	Dialog.beende()
	Spielstand.eingabe_gesperrt = false
	_wechsle_zu(HAUPTMENUE)


## Wechselt die Szene. Regionen mit Ladebildschirm (autoload/ladevorhang.gd): die Datei im Hintergrund laden, aufbauen
## und den Vorhang erst heben, wenn die Darstellung ruhig läuft. Kehrt zurück, wenn der Vorhang weg ist.
func _wechsle_zu(szene: String) -> void:
	wechselt_szene = true
	get_tree().paused = false
	var vorhang := szene != HAUPTMENUE and not Ladevorhang.aus
	if vorhang:
		await Ladevorhang.zeige(REGIONEN.find_key(szene) if REGIONEN.find_key(szene) != null else "")
	var ps := await _lade_im_hintergrund(szene, vorhang)
	if vorhang:
		Ladevorhang.schritt("Baue die Welt auf …", 0.3)
		await get_tree().process_frame    # damit der Text auf dem Bild steht, bevor der Aufbau es anhält
		await get_tree().process_frame
	if ps != null:
		get_tree().change_scene_to_packed(ps)
	else:
		get_tree().change_scene_to_file(szene)
	await get_tree().scene_changed
	wechselt_szene = false
	if vorhang:
		await Ladevorhang.warte_und_blende_aus()
	if _hinweis_nach_laden != "":
		Spielstand.meldung.emit(_hinweis_nach_laden)
		_hinweis_nach_laden = ""


func _lade_im_hintergrund(szene: String, mit_fortschritt: bool) -> PackedScene:
	if ResourceLoader.load_threaded_request(szene, "PackedScene", true) != OK:
		return null
	var fortschritt := []
	while true:
		var status := ResourceLoader.load_threaded_get_status(szene, fortschritt)
		if status != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			break
		if mit_fortschritt and not fortschritt.is_empty():
			Ladevorhang.schritt("Lade die Karte …", 0.3 * float(fortschritt[0]))
		await get_tree().process_frame
	return ResourceLoader.load_threaded_get(szene) as PackedScene


## Bringt ältere Spielstände auf den aktuellen Aufbau der Welt.
func _ziehe_um(daten: Dictionary) -> void:
	if int(daten.get("version", 1)) < 2:
		# Der Hof war die Hauptszene, jetzt liegt er als "BurgHof" in der Region.
		# Seine Koordinaten sind gleich geblieben, nur die Knotenpfade ändern sich.
		var stand: Dictionary = daten.get("spielstand", {})
		var pfade: Array = stand.get("aufgehoben", [])
		for i in pfade.size():
			pfade[i] = String(pfade[i]).replace("/root/Hof/", "/root/Region/BurgHof/")
	if int(daten.get("version", 1)) < 3 and String(daten.get("region", START_REGION)) == START_REGION:
		# Drachenstein ist nach dem Grundriss neu gebaut: Der Hof aus Akt I liegt jetzt oben auf dem Grat (HOF_Y).
		# Wer im Hof stand, steht dort wieder; wer anderswo in der alten Stadt war, kommt vor das Tor des Hofs.
		var spieler: Dictionary = daten.get("spieler", {})
		var pos: Array = spieler.get("position", [])
		if pos.size() == 3:
			var x := float(pos[0])
			var z := float(pos[2])
			if absf(x) <= 33.0 and absf(z) <= 33.0:
				pos[1] = float(pos[1]) + HOF_Y
			elif x > -480.0:
				# alte Stadt, Hafen oder Bergfried (Gravemarch und Gravecrest im Westen sind gleich geblieben)
				spieler["position"] = [0.0, HOF_Y + 0.3, 46.0]   # vor dem Tor des Hofs (Version 4 zieht ihn ins Vorwerk)
		daten["letzte_ankunft"] = ""
	if int(daten.get("version", 1)) < 4 and String(daten.get("region", START_REGION)) == START_REGION:
		# Der Hof aus Akt I ist aus dem III. Burghof hinaus ins Ordensvorwerk gezogen: Wer im Hof oder vor
		# seinem Tor stand, steht an derselben Stelle im Vorwerk.
		var spieler: Dictionary = daten.get("spieler", {})
		var pos: Array = spieler.get("position", [])
		if pos.size() == 3:
			var lokal := Vector3(float(pos[0]), float(pos[1]) - HOF_Y, float(pos[2]))
			if absf(lokal.x) <= 33.0 and lokal.z >= -33.0 and lokal.z <= 50.0 and lokal.y > -1.0 and lokal.y < 15.0:
				var welt := VORWERK + Basis(Vector3.UP, deg_to_rad(VORWERK_DREH)) * lokal
				spieler["position"] = [welt.x, welt.y, welt.z]
				if spieler.has("kamera"):
					spieler["kamera"][1] = float(spieler["kamera"][1]) + deg_to_rad(VORWERK_DREH)
				if spieler.has("koerper"):
					spieler["koerper"] = float(spieler["koerper"]) + deg_to_rad(VORWERK_DREH)
	if int(daten.get("version", 1)) < 5 and String(daten.get("region", START_REGION)) == START_REGION:
		# Die Kernburg liegt jetzt fast auf der Höhe des III. Burghofs (+16 statt +38), der Zwingerweg um sie ist
		# entfallen: Wer hoch oben in der Kernburg oder ihrem Zwinger stand, steht jetzt im Hof der Kernburg.
		var spieler: Dictionary = daten.get("spieler", {})
		var pos: Array = spieler.get("position", [])
		if pos.size() == 3 and float(pos[1]) > 20.0 and absf(float(pos[0])) < 90.0 and float(pos[2]) < -50.0 and float(pos[2]) > -240.0:
			spieler["position"] = [-1.5, 16.5, -120.0]
	if int(daten.get("version", 1)) < 6 and String(daten.get("region", START_REGION)) == START_REGION:
		# Burg und Stadt sind nach dem dritten Grundriss neu gebaut: Wer in der Burg stand, steht in der Oberburg, wer in
		# der Stadt stand, auf dem Marktplatz (Hafen, Untergrundhafen und das Land draußen sind geblieben).
		var spieler: Dictionary = daten.get("spieler", {})
		var pos: Array = spieler.get("position", [])
		if pos.size() == 3 and absf(float(pos[0]) - 60.0) < 200.0 and absf(float(pos[2])) < 320.0:
			var x := float(pos[0])
			var z := float(pos[2])
			var y := float(pos[1])
			if y > -6.0 and x < 75.0:
				spieler["position"] = [OBERBURG_MITTE.x, OBERBURG_MITTE.y, OBERBURG_MITTE.z]
			elif y > -16.8 and x > 60.0 and z > 50.0:
				spieler["position"] = [MARKT_MITTE.x, MARKT_MITTE.y, MARKT_MITTE.z]


func _spieler_daten() -> Dictionary:
	var spieler := get_tree().get_first_node_in_group("spieler")
	if spieler == null:
		return {}
	return spieler.als_dict()


func _im_spiel() -> bool:
	return get_tree().get_first_node_in_group("spieler") != null


func _lies(platz: String, beim_laden := false) -> Dictionary:
	var text := ""
	if _ablage != null and (_ablage.existiert(_pfad(platz)) or _ablage.existiert(_pfad(platz) + ".neu")) \
			and (_ablage.ist_ablage(_pfad(platz)) or not FileAccess.file_exists(_pfad(platz))):
		var r: Dictionary = _ablage.lies(_pfad(platz))
		if bool(r.get("ok", false)):
			text = (r["daten"] as PackedByteArray).get_string_from_utf8()
			if beim_laden and int(r.get("stufe", 0)) != 0:
				_hinweis_nach_laden = "Der Spielstand war beschädigt (Absturz oder Datenträger). Geladen wurde %s." % \
					("der zuletzt geschriebene Stand" if int(r["stufe"]) < 0 else "die Sicherung vom %s" % \
						Time.get_datetime_string_from_unix_time(int(r.get("zeit", 0)), true).left(16))
				push_warning("Spielstand %s: %s; gelesen %s" % [platz, ", ".join(r.get("beschaedigt", [])), r.get("quelle", "")])
		elif beim_laden:
			push_error("Spielstand %s nicht lesbar: %s" % [platz, ", ".join(r.get("beschaedigt", []))])
	if text == "":
		# alter Stand (reiner Text), auch unter dem neuen Namen (z. B. von Hand oder von Tests geschrieben)
		for p in [_pfad(platz), _alter_pfad(platz)]:
			if FileAccess.file_exists(p) and (_ablage == null or not _ablage.ist_ablage(p)):
				text = FileAccess.get_file_as_string(p)
				break
	var daten: Variant = JSON.parse_string(text) if text != "" else null
	return daten if daten is Dictionary else {}


func _pfad(platz: String) -> String:
	return ordner + ("platz_%s.spiel" if _ablage != null else "platz_%s.json") % platz


## Name der Spielstände vor ARCHIVE (reiner Text)
func _alter_pfad(platz: String) -> String:
	return ordner + "platz_%s.json" % platz


## Das Spiel hieß bis 28.11.2026 „Sorrowland: In Silentio“; mit dem Namen wechselte Godots Benutzerordner. Gibt es im
## neuen Ordner noch keine Spielstände, werden die alten einmal herüberkopiert (der alte Ordner bleibt unberührt).
const ALTER_BENUTZERORDNER := "Sorrowland_ In Silentio"
func _alte_spielstaende_uebernehmen() -> void:
	if ordner != STANDARD_ORDNER:
		return                                  # Tests und Proben schreiben in eigene Ordner
	var ziel := ProjectSettings.globalize_path(STANDARD_ORDNER)
	if DirAccess.dir_exists_absolute(ziel) and not DirAccess.get_files_at(ziel).is_empty():
		return
	var quelle := OS.get_user_data_dir().get_base_dir().path_join(ALTER_BENUTZERORDNER).path_join("speicher")
	if not DirAccess.dir_exists_absolute(quelle):
		return
	DirAccess.make_dir_recursive_absolute(ziel)
	for datei in DirAccess.get_files_at(quelle):
		DirAccess.copy_absolute(quelle.path_join(datei), ziel.path_join(datei))
	print("Spielstände aus dem alten Benutzerordner übernommen: ", quelle)
