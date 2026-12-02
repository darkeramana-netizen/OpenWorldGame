extends Node
## Märkte und Preise über das Engine-Modul CIVITAS (custodum-engine, Klasse CivitasWirtschaft; docs/technik-weg.md).
##
## Drachenstein, Riverlock und die Dörfer haben je einen Markt mit Vorräten, Betrieben und Preisen (daten/wirtschaft.json).
## An jedem neuen Spieltag rechnet CIVITAS einen Schritt: Wetter aus EDEN (bei Sturm bleiben die Fischer im Hafen,
## Regen halbiert den Fang), Jahreszeit (Ernte, Torfstich im Sommer, Brennstoff im Winter) und Handel (ab Alarmstufe 2
## kommt über Riverlock nichts mehr herein). Händler und Leute erzählen davon über Platzhalter in den Dialogen:
##   {ware}         Lage der eigenen Ware des Sprechers (Zuordnung über "sprecher" in daten/wirtschaft.json)
##   {markt:fisch}  Lage einer bestimmten Ware
##   {preis:brot}   Preis in Worten ("zwei Heller")
##   {lage}         die auffälligste Ware des Marktes, sonst nichts
## Bedingungen: "lage_fisch<60" (Vorrat in Prozent des Sollvorrats), "preis_salz>=150" (Prozent des Grundpreises).
## Ohne Bibliothek (oder mit CIVITAS_AUS=1) gelten die Grundpreise, und die Sätze bleiben gewöhnlich.

const DATEN := "res://daten/wirtschaft.json"
## echte Tage je Spieltag (das Jahr hat 84 Spieltage)
const TAGE_JE_SPIELTAG := 365.0 / 84.0
const ZAHLWOERTER := ["null", "einen", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn",
	"elf", "zwölf"]

var aktiv := false
var wirtschaft: RefCounted = null
var daten: Dictionary = {}
var tage := 0                  # gerechnete Tage (für Tests)


func _ready() -> void:
	daten = JSON.parse_string(FileAccess.get_file_as_string(DATEN)) if FileAccess.file_exists(DATEN) else {}
	if daten == null:
		daten = {}
	if ClassDB.class_exists("CivitasWirtschaft") and OS.get_environment("CIVITAS_AUS") == "" and not daten.is_empty():
		wirtschaft = ClassDB.instantiate("CivitasWirtschaft")
		aktiv = wirtschaft.lade(daten)
		if not aktiv:
			push_error("CIVITAS: " + String(wirtschaft.fehler()))
	Spielzeit.neuer_tag.connect(_neuer_tag)


func neues_spiel() -> void:
	tage = 0
	if wirtschaft != null:
		aktiv = wirtschaft.lade(daten)


func als_dict() -> Dictionary:
	return wirtschaft.zustand() if aktiv else {}


func aus_dict(d: Dictionary) -> void:
	if aktiv:
		wirtschaft.lade(daten)
		wirtschaft.setze_zustand(d)


## Markt der Region, in der man gerade ist
func markt_hier() -> String:
	return String((daten.get("regionen", {}) as Dictionary).get(Speicher.region, "dorf"))


# ---------- Tagesschritt ----------

func _neuer_tag(_tag: int) -> void:
	if not aktiv:
		return
	for markt: String in wirtschaft.maerkte():
		wirtschaft.schritt(markt, umwelt())
	tage += 1


## Was der heutige Tag beisteuert: Wetter über den Tag (EDEN), Monat, Handel, Güte der Ernte
func umwelt() -> Dictionary:
	var sturm := false
	var regen := 0.0
	var eden := get_node_or_null("/root/Eden")
	if eden != null and eden.get("kern") != null:
		var tag0 := float(Spielzeit.gesamttag()) * 1440.0
		for stunde in [3, 9, 15, 21]:
			var z: Dictionary = eden.kern.zustand_bei(Vector3.ZERO, tag0 + stunde * 60.0)
			sturm = sturm or String(z.get("lage", "")) == "sturm"
			regen += float(z.get("regen", 0.0)) / 4.0
	return {
		"monat": Spielzeit.monat() + 1,
		"erster_tag_im_monat": Spielzeit.tag_im_monat() == 1,
		"sturm": sturm,
		"regen": regen,
		"handel_offen": Spielstand.alarmstufe < 2,
		"ernte_faktor": ernte_faktor(Spielzeit.jahr),
		"tage": TAGE_JE_SPIELTAG,
	}


## Güte der Ernte eines Jahres: 1750 gewöhnlich, sonst fest aus Jahr und Wettersaat zwischen 0,75 und 1,15
func ernte_faktor(jahr: int) -> float:
	if jahr <= Spielzeit.STARTJAHR:
		return 1.0
	var z := RandomNumberGenerator.new()
	var eden := get_node_or_null("/root/Eden")
	z.seed = hash(jahr) ^ (int(eden.kern.get("saat")) if eden != null and eden.get("kern") != null else 0)
	return z.randf_range(0.75, 1.15)


# ---------- Abfragen ----------

func preis(gut: String, markt := "") -> float:
	var g: Dictionary = (daten.get("gueter", {}) as Dictionary).get(gut, {})
	if not aktiv:
		return float(g.get("grundpreis", 0.0))
	return float(wirtschaft.preis(markt if markt != "" else markt_hier(), gut))


func lage(gut: String, markt := "") -> float:
	return float(wirtschaft.lage(markt if markt != "" else markt_hier(), gut)) if aktiv else 1.0


func grund(gut: String, markt := "") -> String:
	return String(wirtschaft.grund(markt if markt != "" else markt_hier(), gut)) if aktiv else ""


## Zahlenwerte für Bedingungen: lage_<gut> (Prozent des Sollvorrats), preis_<gut> (Prozent des Grundpreises)
func zahlenwert(name: String) -> int:
	if name.begins_with("lage_"):
		return roundi(lage(name.substr(5)) * 100.0)
	if name.begins_with("preis_"):
		var gut := name.substr(6)
		var grund_preis := float(((daten.get("gueter", {}) as Dictionary).get(gut, {}) as Dictionary).get("grundpreis", 1.0))
		return roundi(preis(gut) / maxf(grund_preis, 0.001) * 100.0)
	return 0


# ---------- Sätze ----------

## Preis in Worten: "einen Heller", "zwei Heller", "einen Schilling und drei Heller"
static func preis_worte(heller_: float) -> String:
	var h := maxi(1, roundi(heller_))
	var s := h / 12
	var rest := h % 12
	var teile: Array[String] = []
	if s > 0:
		teile.append(("einen Schilling" if s == 1 else "%s Schillinge" % _zahl(s)))
	if rest > 0:
		teile.append(("einen Heller" if rest == 1 else "%s Heller" % _zahl(rest)))
	return " und ".join(teile)


static func _zahl(n: int) -> String:
	return ZAHLWOERTER[n] if n < ZAHLWOERTER.size() else str(n)


## Warum eine Ware knapp oder reichlich ist, als Satz (leer, wenn es keinen Grund gibt)
func grund_satz(gut: String, grund_: String) -> String:
	match grund_:
		"sturm":
			return "Seit dem Sturm bleiben die Boote im Hafen."
		"winter":
			return "Es ist Winter, jeder heizt, und gestochen wird erst wieder im Frühjahr." if gut == "torf" \
				else "Es ist Winter, da geht mehr davon weg."
		"handel_zu":
			return "Über Riverlock kommt nichts mehr herein, seit die Feuer brennen."
		"einsatz_knapp":
			return "Das Korn ist knapp, die Bäcker backen weniger." if gut == "brot" else "Es fehlt am Rohstoff."
		"ernte":
			return "Die Ernte ist eingebracht, die Speicher sind voll."
		"missernte":
			return "Die Ernte war schlecht in diesem Jahr."
		"ausfuhr":
			return "Die Händler aus Velmund kaufen alles auf."
	return ""


## Lage einer Ware als ein, zwei Sätze, z. B. „Fisch ist knapp: das Pfund kostet heute vier Heller statt zwei. Seit dem
## Sturm bleiben die Boote im Hafen.“
func markt_satz(gut: String, markt := "") -> String:
	var g: Dictionary = (daten.get("gueter", {}) as Dictionary).get(gut, {})
	if g.is_empty():
		return ""
	var anzeige: String = g.get("anzeige", gut)
	var einheit: String = g.get("einheit", "")
	var grund_preis := float(g.get("grundpreis", 1.0))
	var p := preis(gut, markt)
	var l := lage(gut, markt)
	var gleich := roundi(p) == roundi(grund_preis) or absf(p - grund_preis) < 0.2 * grund_preis
	# „Das Pfund Fisch“, „Der Topf“ (mit_ware: false, wenn der Name der Ware schon in der Einheit steckt)
	var was := einheit.substr(0, 1).to_upper() + einheit.substr(1) + (" " + anzeige if bool(g.get("mit_ware", true)) else "")
	var satz := ""
	if l < 0.35:
		satz = "%s ist kaum zu bekommen: %s kostet %s statt %s." % [anzeige, einheit, preis_worte(p), preis_worte(grund_preis)]
	elif l < 0.7 and not gleich:
		satz = "%s ist knapp: %s kostet heute %s statt %s." % [anzeige, einheit, preis_worte(p), preis_worte(grund_preis)]
	elif l > 1.5 and not gleich:
		satz = "%s gibt es reichlich: %s nur %s." % [anzeige, einheit, preis_worte(p)]
	elif not gleich:
		satz = "%s kostet %s, %s als sonst." % [was, preis_worte(p), "mehr" if p > grund_preis else "weniger"]
	else:
		satz = "%s kostet %s, wie immer." % [was, preis_worte(p)]
	var warum := grund_satz(gut, grund(gut, markt))
	return satz if warum == "" else satz + " " + warum


## Die auffälligste Ware des Marktes (größte Abweichung vom Sollvorrat), oder "" wenn alles gewöhnlich ist
func auffaellig(markt := "") -> String:
	if not aktiv:
		return ""
	var beste := ""
	var abweichung := 0.0
	for gut: String in (daten.get("gueter", {}) as Dictionary):
		var g: Dictionary = daten["gueter"][gut]
		if float(g.get("bedarf", 0.0)) <= 0.0:
			continue             # was niemand selbst kauft (Korn), fällt den Leuten nicht auf
		var a := absf(log(maxf(preis(gut, markt), 0.01) / float(g.get("grundpreis", 1.0))))
		if a > abweichung:
			abweichung = a
			beste = gut
	return beste if abweichung > log(1.3) else ""


## Ware eines Sprechers über Wortteile seines Namens ("Fischhändlerin Marit Hoff" → fisch)
func ware_von(sprecher: String) -> String:
	for teil: String in (daten.get("sprecher", {}) as Dictionary):
		if teil in sprecher:
			return daten["sprecher"][teil]
	return ""


## Platzhalter in Dialogtexten ersetzen (siehe oben)
func text_einsetzen(text: String, sprecher: String) -> String:
	if not "{" in text:
		return text
	if "{ware}" in text:
		var ware := ware_von(sprecher)
		text = text.replace("{ware}", (markt_satz(ware) + " ") if ware != "" else "")
	if "{lage}" in text:
		var gut := auffaellig()
		text = text.replace("{lage}", (markt_satz(gut) + " ") if gut != "" else "")
	var r := RegEx.create_from_string("\\{(markt|preis):([a-z_]+)\\}")
	for m in r.search_all(text):
		var ersatz := markt_satz(m.get_string(2)) if m.get_string(1) == "markt" else preis_worte(preis(m.get_string(2)))
		text = text.replace(m.get_string(0), ersatz)
	return text
