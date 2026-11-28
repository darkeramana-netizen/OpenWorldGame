extends Node
## Spielzeit und Tagesablauf des Ordens.
## Lore: Alltag und Rituale, Abschnitt 1 (Der Tag) und 1.2 (Die Stille-Stunde).

signal minute_vergangen(minute: int)
signal abschnitt_gewechselt(abschnitt: StringName)
signal stille_gewechselt(aktiv: bool)
## Ein neuer Tag hat begonnen (für Sold, Prüfer und andere Ereignisse, siehe ereignisse.gd).
signal neuer_tag(tag: int)

## Tageslauf (docs/07-eden.md): Der helle Tag (TAG_BEGINN bis TAG_ENDE) dauert sekunden_tag echte Sekunden, die
## Nacht sekunden_nacht – zusammen eine Stunde. Nächte sind dunkel und gefährlich, aber nicht langatmig.
@export var sekunden_tag: float = 2700.0
@export var sekunden_nacht: float = 900.0
const TAG_BEGINN := 5 * 60
const TAG_ENDE := 21 * 60

const STARTJAHR := 1750
## Kalender (docs/07-eden.md): zwölf Monate zu sieben Tagen, damit man in einem Spieldurchgang alle Jahreszeiten
## erlebt. Ein Jahr sind 84 Tage, etwa 84 Spielstunden.
const TAGE_JE_MONAT := 7
const MONATE := ["Hartung", "Hornung", "Lenzing", "Ostermond", "Wonnemond", "Brachet", "Heuet", "Ernting",
	"Scheiding", "Gilbhart", "Nebelung", "Julmond"]
const TAGE_JE_JAHR := 84
## Spielbeginn: 1. Ostermond
const STARTTAG := 3 * TAGE_JE_MONAT + 1

## Beginn jedes Tagesabschnitts in Minuten nach Mitternacht.
const ABSCHNITTE: Array = [
	[0, &"nacht"],
	[5 * 60, &"morgengrauen"],
	[7 * 60, &"vormittag"],
	[12 * 60, &"mittag"],
	[13 * 60, &"nachmittag"],
	[19 * 60, &"stille_stunde"],
	[20 * 60, &"nacht"],
]

const ANZEIGENAMEN: Dictionary = {
	&"nacht": "Nacht – Nachtwache",
	&"morgengrauen": "Morgengrauen – Wachwechsel",
	&"vormittag": "Vormittag – Arbeit",
	&"mittag": "Mittag – gemeinsames Mahl",
	&"nachmittag": "Nachmittag – Arbeit und Übung",
	&"stille_stunde": "Dämmerung – Stille-Stunde",
}

var jahr: int = STARTJAHR
var tag: int = STARTTAG     # Tag im Jahr, 1 bis TAGE_JE_JAHR
var minuten: float = 6.0 * 60.0
var abschnitt: StringName = &""
var stille_aktiv: bool = false


func _ready() -> void:
	_aktualisiere(true)


func _process(delta: float) -> void:
	var vorher := int(minuten)
	minuten += delta * minuten_je_sekunde()
	_tageswechsel()
	if int(minuten) != vorher:
		minute_vergangen.emit(int(minuten))
		_aktualisiere()


## Wie schnell die Spielzeit gerade läuft (Spielminuten je echter Sekunde): am Tag langsamer als nachts
func minuten_je_sekunde() -> float:
	if minuten >= TAG_BEGINN and minuten < TAG_ENDE:
		return float(TAG_ENDE - TAG_BEGINN) / sekunden_tag
	return float(1440 - (TAG_ENDE - TAG_BEGINN)) / sekunden_nacht


## Spult die Zeit vor (Taste T, Arbeit an der Werkbank).
func vorspulen(stunden: float) -> void:
	minuten += stunden * 60.0
	_tageswechsel()
	minute_vergangen.emit(int(minuten))
	_aktualisiere()


## Springt Jahre weiter, etwa am Ende des Probejahrs. Danach ist es Vormittag.
func zeitsprung(jahre: int) -> void:
	jahr += jahre
	tag = STARTTAG
	minuten = 7.0 * 60.0
	minute_vergangen.emit(int(minuten))
	_aktualisiere()


## Fortlaufende Minuten seit Spielbeginn, um Dauern über Mitternacht hinweg zu messen.
func absolute_minuten() -> float:
	return float(gesamttag()) * 1440.0 + minuten


func uhrzeit_text() -> String:
	var m := int(minuten)
	return "%02d:%02d" % [m / 60, m % 60]


func datum_text() -> String:
	return "%d. %s %d" % [tag_im_monat(), monat_name(), jahr]


## Monat 0 (Hartung) bis 11 (Julmond)
func monat() -> int:
	return clampi((tag - 1) / TAGE_JE_MONAT, 0, 11)


func monat_name() -> String:
	return MONATE[monat()]


func tag_im_monat() -> int:
	return (tag - 1) % TAGE_JE_MONAT + 1


## Anteil am Jahr (0 am 1. Hartung, wächst bis 1), mit der Tageszeit
func jahresanteil() -> float:
	return (float(tag - 1) + minuten / 1440.0) / TAGE_JE_JAHR


func abschnitt_name() -> String:
	return ANZEIGENAMEN.get(abschnitt, "")


static func abschnitt_bei(minute: float) -> StringName:
	var ergebnis: StringName = &"nacht"
	for eintrag: Array in ABSCHNITTE:
		if minute >= eintrag[0]:
			ergebnis = eintrag[1]
	return ergebnis


func zuruecksetzen() -> void:
	jahr = STARTJAHR
	tag = STARTTAG
	minuten = 6.0 * 60.0
	_aktualisiere(true)


func als_dict() -> Dictionary:
	return {"jahr": jahr, "tag": tag, "minuten": minuten}


func aus_dict(daten: Dictionary) -> void:
	jahr = int(daten.get("jahr", STARTJAHR))
	tag = clampi(int(daten.get("tag", STARTTAG)), 1, TAGE_JE_JAHR)
	minuten = float(daten.get("minuten", 360.0))
	_aktualisiere(true)


func _tageswechsel() -> void:
	while minuten >= 1440.0:
		minuten -= 1440.0
		tag += 1
		if tag > TAGE_JE_JAHR:
			tag = 1
			jahr += 1
		neuer_tag.emit(tag)


## Fortlaufende Tage seit Beginn des Startjahrs, um Fristen zu messen.
func gesamttag() -> int:
	return (jahr - STARTJAHR) * TAGE_JE_JAHR + tag


func _aktualisiere(erzwingen: bool = false) -> void:
	var neu := abschnitt_bei(minuten)
	if neu != abschnitt or erzwingen:
		abschnitt = neu
		abschnitt_gewechselt.emit(abschnitt)
	var stille := abschnitt == &"stille_stunde"
	if stille != stille_aktiv or erzwingen:
		stille_aktiv = stille
		stille_gewechselt.emit(stille_aktiv)
