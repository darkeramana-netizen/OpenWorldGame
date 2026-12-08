class_name Stimmung
extends RefCounted
## Licht und Atmosphäre einer Region (docs/stil-vorgabe.md, Stufe L1): rechnet aus Sonnenhöhe und Bewölkung die Werte
## für Sonne, Grundlicht, Himmel, Dunst und Farbabstimmung. Die Daten stehen in daten/stimmung.json („standard“ plus
## Abweichungen je Region). Angewendet von szenen/welt/tageslicht.gd; ohne Szene prüfbar (tests/test_stimmung.gd).
##
## Kern der Bildsprache: warme Sonne gegen kühles Grundlicht und blaue Ferne (warm-kalt-Kontrast). Bei dichten Wolken
## und Niederschlag (bedeckt) verschwindet die Sonne samt Glanzlichtern, alles wird kühl, grau und weicher.

const DATEN := "res://daten/stimmung.json"

var region := ""
var d: Dictionary = {}


func _init(name_region := "") -> void:
	region = name_region
	var alle: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATEN))
	if not alle is Dictionary or not (alle as Dictionary).has("standard"):
		push_error("Stimmung: %s fehlt oder ist fehlerhaft" % DATEN)
		return
	d = (alle["standard"] as Dictionary).duplicate(true)
	if (alle as Dictionary).has(region):
		_vereinen(d, alle[region])


static func _vereinen(ziel: Dictionary, quelle: Dictionary) -> void:
	for k in quelle:
		if ziel.get(k) is Dictionary and quelle[k] is Dictionary:
			_vereinen(ziel[k], quelle[k])
		else:
			ziel[k] = quelle[k]


static func _f(a: Array) -> Color:
	return Color(float(a[0]), float(a[1]), float(a[2]))


## Anteile der Tageszeiten aus der Sonnenhöhe (-1 Mitternacht, 1 Mittag)
static func anteile(hoehe: float) -> Dictionary:
	return {"tag": clampf(hoehe * 2.0, 0.0, 1.0), "daemmerung": clampf(1.0 - absf(hoehe) * 4.0, 0.0, 1.0),
		"nacht": clampf(-hoehe * 4.0, 0.0, 1.0),
		# Helligkeit des bedeckten Himmels: nachts fast dunkel
		"hell": clampf((hoehe + 0.2) * 2.5, 0.12, 1.0)}


## Wert über die Tageszeit mischen: tag → daemmerung → nacht, dann bedeckt darüber (in der Helligkeit der Tageszeit)
func _zeit(gruppe: Dictionary, a: Dictionary, bedeckt: float, schluessel := "") -> Color:
	var c := _f(gruppe["tag"]).lerp(_f(gruppe["daemmerung"]), a["daemmerung"]).lerp(_f(gruppe["nacht"]), a["nacht"])
	return c.lerp(_f(gruppe["bedeckt"]) * float(a["hell"]), bedeckt)


func _himmel(i: int, a: Dictionary, bedeckt: float) -> Color:
	var h: Dictionary = d["himmel"]
	var c := _f(h["tag"][i]).lerp(_f(h["daemmerung"][i]), a["daemmerung"]).lerp(_f(h["nacht"][i]), a["nacht"])
	return c.lerp(_f(h["bedeckt"][i]) * float(a["hell"]), bedeckt)


## Alle Werte für eine Sonnenhöhe und einen Bedeckungsgrad (0 klar … 1 dicht bewölkt mit Niederschlag)
func werte(hoehe: float, bedeckt: float) -> Dictionary:
	var a := anteile(hoehe)
	var s: Dictionary = d["sonne"]
	var sch: Dictionary = d["schatten"]
	var du: Dictionary = d["dunst"]
	var fa: Dictionary = d["farbe"]
	var be: Dictionary = d["belichtung"]
	# Sonne: ab dem Nachmittag allmählich golden; bedeckt kaum noch gerichtetes Licht, keine Glanzlichter
	var sonne := _f(s["daemmerung"]).lerp(_f(s["tag"]), clampf(hoehe * 1.6, 0.0, 1.0))
	sonne = sonne.lerp(Color(0.9, 0.92, 0.95), bedeckt)
	var sonne_energie: float = float(a["tag"]) * float(s["staerke"]) * lerpf(1.0, float(s["bedeckt_staerke"]), bedeckt)
	var nachtig: float = a["nacht"]
	return {
		"sonne_farbe": sonne,
		"sonne_energie": sonne_energie,
		"sonne_glanz": 1.0 - 0.95 * smoothstep(0.2, 0.8, bedeckt),
		"schatten_deckung": lerpf(1.0, 0.3, smoothstep(0.3, 0.9, bedeckt)),
		"mond_energie": (1.0 - float(a["tag"])) * float(d["mond"]["staerke"]) * lerpf(1.0, 0.3, bedeckt),
		# Der Mond ist viel lichtschwächer als die Sonne: nur ein matter Schimmer auf nassen Dächern und Steinen, hinter
		# Regenwolken keiner (vorher glänzten die Dächer nachts wie Metall)
		"mond_glanz": float(d["mond"].get("glanz", 0.3)) * (1.0 - smoothstep(0.2, 0.8, bedeckt)),
		"himmel_oben": _himmel(0, a, bedeckt),
		"himmel_horizont": _himmel(1, a, bedeckt),
		"wolken_farbe": _zeit(d["himmel"]["wolken"], a, bedeckt),
		"wolken_deckung": lerpf(float(d["himmel"]["wolken_deckung"][0]), float(d["himmel"]["wolken_deckung"][1]), bedeckt),
		"grundlicht_farbe": _zeit(sch, a, bedeckt),
		"grundlicht_energie": lerpf(float(sch["energie_nacht"]), float(sch["energie_tag"]), a["tag"])
			* lerpf(1.0, float(sch["energie_bedeckt"]), bedeckt),
		"himmel_anteil": float(sch["himmel_anteil"]),
		"dunst_farbe": _zeit(du, a, bedeckt),
		"luftperspektive": float(du["luftperspektive"]),
		"sonnenstreuung": float(du["sonnenstreuung"]) * (1.0 - bedeckt),
		"himmel_einfluss": float(du["himmel_einfluss"]),
		"saettigung": lerpf(lerpf(float(fa["saettigung"]), float(fa["nacht_saettigung"]), nachtig),
			float(fa["bedeckt_saettigung"]), bedeckt),
		"kontrast": lerpf(float(fa["kontrast"]), float(fa["bedeckt_kontrast"]), bedeckt),
		"belichtung": lerpf(lerpf(float(be["tag"]), float(be["nacht"]), nachtig), float(be["bedeckt"]),
			bedeckt * (1.0 - nachtig)),
		"schatten_ton": _f(fa["schatten_ton"]) * (1.0 - 0.6 * bedeckt),
		"licht_ton": _f(fa["licht_ton"]) * (1.0 - 0.8 * bedeckt) * (1.0 - nachtig),
	}


## Farbabstimmung als Kurven je Kanal (1D-Nachschlagetabelle für Environment.adjustment_color_correction): Schatten
## und Mitten zum schatten_ton, Lichter zum licht_ton; Schwarz und Weiß bleiben fest (kein milchiges Schwarz)
static func kurven(schatten_ton: Color, licht_ton: Color, breite := 256) -> Image:
	var bild := Image.create(breite, 1, false, Image.FORMAT_RGBF)
	for x in breite:
		var v := float(x) / float(breite - 1)
		var ws := 6.75 * v * (1.0 - v) * (1.0 - v)     # höchstens 1 bei v = 1/3
		var wl := 6.75 * v * v * (1.0 - v)             # höchstens 1 bei v = 2/3
		bild.set_pixel(x, 0, Color(clampf(v + schatten_ton.r * ws + licht_ton.r * wl, 0.0, 1.0),
			clampf(v + schatten_ton.g * ws + licht_ton.g * wl, 0.0, 1.0),
			clampf(v + schatten_ton.b * ws + licht_ton.b * wl, 0.0, 1.0)))
	return bild
