extends Node
## Ereignisse und Fristen über das Engine-Modul CHRONOS (custodum-engine, Klasse ChronosZeitplan; docs/technik-weg.md).
##
## Was mit der Zeit geschieht, steht als Daten in daten/ereignisse.json: der Sold zum Monatsanfang, die Fristen der
## Prüfer (Gold über dem Sold, der Bürge, das Gold des Fälschers), ein Schiff aus Velmund alle zehn Tage (bringt Salz,
## Eisen und Holz auf den Markt, CIVITAS), ein Boot, das im Sturm nicht zurückkommt. An jeder Tagesgrenze prüft CHRONOS
## alle Ereignisse; was fällig ist, wirkt wie eine Antwort im Dialog (setze, anzeige, verweis, meldung, ansehen …).
## Die Leute erzählen davon (Platzhalter {chronik}, Bedingungen chronik_neu, seit_<name>, zustand_<name>).
## Ohne Bibliothek (oder mit CHRONOS_AUS=1) prüft autoload/ereignisse.gd die Fristen wie bisher.

const DATEN := "res://daten/ereignisse.json"
## So viele Tage lang erzählen die Leute von einem Ereignis
const ERZAEHLT_TAGE := 5

var aktiv := false
var zeitplan: RefCounted = null
var ereignisse: Dictionary = {}


func _ready() -> void:
	var daten: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN)) if FileAccess.file_exists(DATEN) else null
	ereignisse = (daten as Dictionary).get("ereignisse", {}) if daten is Dictionary else {}
	if ClassDB.class_exists("ChronosZeitplan") and OS.get_environment("CHRONOS_AUS") == "" and not ereignisse.is_empty():
		zeitplan = ClassDB.instantiate("ChronosZeitplan")
		aktiv = zeitplan.lade(ereignisse)
		if not aktiv:
			push_error("CHRONOS: " + String(zeitplan.fehler()))
		zeitplan.beginne(Spielzeit.gesamttag() + 1)
	# (ereignisse.gd prüft dann nichts mehr selbst; Reihenfolge der Ereignisse wie in der Datei: Sold, dann Fristen)
	Spielzeit.neuer_tag.connect(_neuer_tag)


func neues_spiel() -> void:
	if aktiv:
		zeitplan.lade(ereignisse)
		var eden := get_node_or_null("/root/Eden")
		zeitplan.saat = int(eden.kern.get("saat")) if eden != null and eden.get("kern") != null else 1750
		zeitplan.beginne(Spielzeit.gesamttag() + 1)


func als_dict() -> Dictionary:
	return zeitplan.speichern() if aktiv else {}


func aus_dict(d: Dictionary) -> void:
	if not aktiv:
		return
	zeitplan.lade(ereignisse)
	if d.is_empty():
		neues_spiel()            # Spielstand von vor CHRONOS: Fristen beginnen neu (gemerkte Tage gelten weiter)
		return
	zeitplan.laden(d)


# ---------- Tagesgrenze ----------

func _neuer_tag(_tag: int) -> void:
	if not aktiv:
		return
	var heute := Spielzeit.gesamttag()
	if heute - int(zeitplan.letzter_tag()) > 1:
		zeitplan.ueberspringe(heute)     # Zeitsprung über Jahre (Ende des Probejahrs): nichts nachholen
	zeitplan.bis(heute, _bedingung, _zahl, _ausloesen)


func _bedingung(text: String) -> bool:
	for teil in text.split(",", false):
		teil = teil.strip_edges()
		var nicht := teil.begins_with("!")
		var kern := teil.substr(1) if nicht else teil
		if kern == "sturm_heute":
			var civitas := get_node_or_null("/root/Civitas")
			var sturm: bool = civitas != null and bool(civitas.umwelt().get("sturm", false))
			if sturm == nicht:
				return false
		elif not Spielstand.pruefe_bedingung(teil):
			return false
	return true


func _zahl(name: String) -> float:
	return float(Spielstand.zaehler_wert(name))


func _ausloesen(name: String, _tag: int) -> void:
	var e: Dictionary = ereignisse.get(name, {})
	var wirkung: Dictionary = e.get("wirkung", {})
	if String(wirkung.get("aufruf", "")) == "sold":
		Ereignisse.zahle_sold()
	if not wirkung.is_empty():
		Dialog.wirkungen_anwenden(wirkung)
	var lieferung: Dictionary = e.get("lieferung", {})
	var civitas := get_node_or_null("/root/Civitas")
	if not lieferung.is_empty() and civitas != null and civitas.aktiv:
		for gut: String in lieferung:
			if gut != "markt":
				civitas.wirtschaft.liefere(String(lieferung.get("markt", "drachenstein")), gut, float(lieferung[gut]))


# ---------- Abfragen ----------

## Tage seit dem letzten Eintreten (−1: nie)
func seit(name: String) -> int:
	return int(zeitplan.seit(name, Spielzeit.gesamttag())) if aktiv else -1


func zustand(name: String) -> bool:
	return aktiv and bool(zeitplan.zustand(name, Spielzeit.gesamttag()))


## Zahlenwerte für Bedingungen: seit_<name> (Tage, 9999 wenn nie), zustand_<name> (1/0), chronik_neu (1, wenn es etwas
## zu erzählen gibt)
func zahlenwert(name: String) -> int:
	if name.begins_with("seit_"):
		var s := seit(name.substr(5))
		return s if s >= 0 else 9999
	if name.begins_with("zustand_"):
		return 1 if zustand(name.substr(8)) else 0
	if name == "chronik_neu":
		return 1 if _neuestes_erzaehlbares() != "" else 0
	return 0


func _neuestes_erzaehlbares() -> String:
	if not aktiv:
		return ""
	var beste := ""
	var beste_seit := ERZAEHLT_TAGE + 1
	for name: String in ereignisse:
		if not (ereignisse[name] as Dictionary).has("erzaehlt"):
			continue
		var s := seit(name)
		if s >= 0 and s <= ERZAEHLT_TAGE and s < beste_seit:
			beste = name
			beste_seit = s
	return beste


static func tage_wort(tage: int) -> String:
	match tage:
		0:
			return "Heute"
		1:
			return "Gestern"
		2:
			return "Vorgestern"
	return "Vor %s Tagen" % ["", "", "", "drei", "vier", "fünf", "sechs", "sieben"][mini(tage, 7)] if tage <= 7 else "Vor einiger Zeit"


## Platzhalter {chronik}: was zuletzt geschah (fest je Sprecher und Tag gewählt), sonst nichts
func text_einsetzen(text: String, sprecher: String) -> String:
	if not "{chronik}" in text:
		return text
	var name := _neuestes_erzaehlbares()
	if name == "":
		return text.replace("{chronik}", "")
	var saetze: Array = ereignisse[name]["erzaehlt"]
	var satz: String = saetze[absi(hash(sprecher + str(Spielzeit.gesamttag()))) % saetze.size()]
	return text.replace("{chronik}", satz.replace("{tage}", tage_wort(seit(name))))
