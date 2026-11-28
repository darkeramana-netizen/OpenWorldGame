extends RefCounted
## EDEN-Kern, GDScript-Referenz (docs/07-eden.md). Dieselbe Schnittstelle und dieselbe Rechnung wie die C++-Klasse
## EdenKern im Modul (custodum-engine/src/eden/kern.cpp); tests/test_eden.gd vergleicht beide. Reine Rechnung aus
## Saat, Weltzeit (absolute Spielminuten wie Spielzeit.absolute_minuten) und Ort, ohne Szenenbezug.
##
## Kalender: Jahr zu 84 Tagen (12 Monate zu 7 Tagen), Tag 1 beginnt bei 1440 absoluten Minuten.

## Wetterlagen in fester Reihenfolge (Index wie im C++-Kern): Bewölkung, Niederschlag, Nebel, Wind von, Wind bis
const LAGEN := ["klar", "heiter", "bewoelkt", "schauer", "regen", "sturm", "nebel"]
const WERTE := [
	[0.05, 0.0, 0.0, 1.5, 4.0],
	[0.3, 0.0, 0.0, 2.5, 6.0],
	[0.75, 0.0, 0.05, 3.5, 8.0],
	[0.8, 0.45, 0.05, 5.0, 11.0],
	[0.95, 0.7, 0.15, 4.0, 9.0],
	[1.0, 0.85, 0.1, 15.0, 24.0],
	[0.6, 0.0, 0.85, 0.0, 2.0],
]
## Gewichte je Jahreszeit (Winter, Frühling, Sommer, Herbst)
const GEWICHTE := [
	[2.0, 2.0, 4.0, 1.5],
	[2.0, 3.0, 4.0, 2.0],
	[3.0, 3.0, 2.0, 3.0],
	[1.0, 3.0, 2.0, 2.0],
	[2.0, 2.0, 1.0, 3.0],
	[1.5, 0.5, 0.8, 2.0],
	[2.5, 1.0, 0.4, 3.0],
]
const UEBERGANG_H := 1.5
const FRONT_M_JE_H := 25000.0
const MEER := -19.4
const TAGE_JE_JAHR := 84.0
const MASKE := 0xFFFFFFFF

var saat := 1750:
	set(w):
		saat = w
		zuruecksetzen()
var immer_klar := false:
	set(w):
		immer_klar = w
		_langsam.clear()
var _erzwungen := -1
var _erzwungen_von := -1.0
var _erzwungen_bis := -1.0
## Abschnitte der Wetterfolge: [Beginn (h), Dauer (h), Lage (Index), Windrichtung (Grad, woher)]
var _abschnitte: Array = []
var _langsam := {}


func zuruecksetzen() -> void:
	_abschnitte.clear()
	_langsam.clear()


## Lage erzwingen von der Weltzeit von_minuten bis bis_minuten (vorher bleibt das Wetter, wie es war: der Boden ist
## nicht rückwirkend nass); leerer Name hebt auf
func erzwinge(lage: String, von_minuten: float, bis_minuten: float) -> void:
	_erzwungen = LAGEN.find(lage)
	_erzwungen_von = von_minuten if _erzwungen >= 0 else -1.0
	_erzwungen_bis = bis_minuten if _erzwungen >= 0 else -1.0
	_langsam.clear()


func erzwungen_von() -> float:
	return _erzwungen_von


func erzwungen() -> String:
	return LAGEN[_erzwungen] if _erzwungen >= 0 else ""


func erzwungen_bis() -> float:
	return _erzwungen_bis


func zustand_bei(ort: Vector3, minuten: float) -> Dictionary:
	var h := minuten / 60.0
	var w := _wetter(ort, h)
	var t := _temperatur(ort, minuten, w)
	var niederschlag: float = w["niederschlag"]
	var schnee := niederschlag if t < 0.5 else 0.0
	var stunde := fposmod(minuten, 1440.0) / 60.0
	var morgen := smoothstep(3.0, 5.5, stunde) * (1.0 - smoothstep(8.0, 10.5, stunde))
	var feuchte := clampf(0.55 + 0.35 * niederschlag + 0.15 * float(w["bewoelkung"]), 0.0, 1.0)
	var windstill := 1.0 - smoothstep(1.5, 4.5, (w["wind"] as Vector3).length())
	var tief := 1.0 - smoothstep(10.0, 60.0, ort.y - MEER)
	var nebel := maxf(float(w["nebel"]), morgen * windstill * feuchte * (0.35 + 0.4 * tief))
	return {
		"temperatur": t, "feuchte": feuchte, "wind": w["wind"], "boe": w["boe"], "bewoelkung": w["bewoelkung"],
		"niederschlag": niederschlag, "regen": niederschlag - schnee, "schnee": schnee, "nebel": nebel,
		"naesse": _naesse(ort, minuten), "schneedecke": _schneedecke(ort, minuten), "lage": LAGEN[w["lage"]],
	}


## Sicht als Anteil (1 klarer Tag): Nebel, Niederschlag und Nacht verkürzen sie
func sichtfaktor_bei(ort: Vector3, minuten: float) -> float:
	var z := zustand_bei(ort, minuten)
	var stunde := fposmod(minuten, 1440.0) / 60.0
	var hell := smoothstep(4.5, 6.5, stunde) * (1.0 - smoothstep(19.5, 21.5, stunde))
	var f := (1.0 - 0.7 * float(z["nebel"]) - 0.35 * float(z["niederschlag"])) * lerpf(0.45, 1.0, hell)
	return clampf(f, 0.15, 1.0)


## Wahrscheinlichkeit eines Zündversagers unter freiem Himmel (feuchtes Pulver)
func zuendversager_bei(ort: Vector3, minuten: float) -> float:
	var z := zustand_bei(ort, minuten)
	return clampf(float(z["regen"]) * 0.6 + maxf(float(z["nebel"]) - 0.4, 0.0) * 0.15, 0.0, 0.7)


## Zustand der Pflanzen (EDEN Vegetation): laub (sommergrüne Bäume und Büsche, 0 kahl), frisch (helles Frühlingsgrün),
## faerbung (Herbst), gras (0 braun oder verdorrt, 1 saftig), schnee (auf Zweigen und Halmen). Austrieb und Herbst
## verschieben sich mit der Höhe (0,8 % des Jahres je 100 m) und von Jahr zu Jahr um bis zu ±1,5 %.
func vegetation_bei(ort: Vector3, minuten: float) -> Dictionary:
	var z := zustand_bei(ort, minuten)
	var j := _jahresanteil(minuten)
	var jahr := int(floor((minuten / 1440.0 - 1.0) / TAGE_JE_JAHR))
	var verzug := clampf((ort.y - MEER) / 100.0, 0.0, 6.0) * 0.008 + (_zufall(jahr + 1000, 11) - 0.5) * 0.03
	var fr := j - verzug
	var he := j + verzug
	var austrieb := smoothstep(0.17, 0.28, fr)
	var gras := lerpf(0.3, 1.0, smoothstep(0.15, 0.28, fr)) if j < 0.6 else lerpf(0.3, 1.0, 1.0 - smoothstep(0.80, 0.95, he))
	var sommer := smoothstep(0.45, 0.55, j) * (1.0 - smoothstep(0.68, 0.75, j))
	gras -= sommer * (1.0 - float(z["naesse"])) * 0.4
	return {
		"laub": austrieb * (1.0 - smoothstep(0.82, 0.92, he)),
		"frisch": austrieb * (1.0 - smoothstep(0.33, 0.42, fr)),
		"faerbung": smoothstep(0.70, 0.84, he),
		"gras": clampf(gras, 0.0, 1.0),
		"schnee": clampf(maxf(float(z["schneedecke"]) * 1.5, float(z["schnee"]) * 0.8), 0.0, 1.0),
	}


# ---------- Innen ----------

## Festgelegte 32-Bit-Mischfunktion (gleich im C++-Kern): Zufallswert 0..1 aus Saat und zwei Zahlen
func _zufall(i: int, j: int) -> float:
	var h := (saat * 0x27D4EB2D) & MASKE
	h ^= (i * 0x165667B1) & MASKE
	h = (h ^ ((j * 0x9E3779B1) & MASKE)) & MASKE
	h ^= h >> 15
	h = (h * 0x2C1B3C6D) & MASKE
	h ^= h >> 12
	h = (h * 0x297A2D39) & MASKE
	h ^= h >> 15
	return float(h & 0xFFFFFF) / 16777216.0


static func _jahresanteil(minuten: float) -> float:
	return fposmod(minuten / 1440.0 - 1.0, TAGE_JE_JAHR) / TAGE_JE_JAHR


func _abschnitt_bei(h: float) -> int:
	if _abschnitte.is_empty():
		_abschnitte.append([0.0, 12.0, 1, 250.0])
	while float(_abschnitte[-1][0]) + float(_abschnitte[-1][1]) <= h:
		var k := _abschnitte.size()
		var beginn := float(_abschnitte[-1][0]) + float(_abschnitte[-1][1])
		var monat := int(floor(_jahresanteil(beginn * 60.0) * 12.0))
		var jz := ((monat + 1) % 12) / 3
		var summe := 0.0
		for l in GEWICHTE.size():
			summe += GEWICHTE[l][jz]
		var r := _zufall(k, 1) * summe
		var lage := 1
		for l in GEWICHTE.size():
			r -= GEWICHTE[l][jz]
			if r <= 0.0:
				lage = l
				break
		if lage == int(_abschnitte[-1][2]) and _zufall(k, 2) < 0.6:
			lage = 1 if lage != 1 else 2
		var dauer := lerpf(6.0, 30.0, _zufall(k, 3))
		if lage == 5:
			dauer *= 0.5
		var richtung := 250.0 + (_zufall(k, 4) - 0.5) * 140.0
		_abschnitte.append([beginn, dauer, lage, richtung])
	var lo := 0
	var hi := _abschnitte.size() - 1
	while lo < hi:
		var mi := (lo + hi + 1) / 2
		if float(_abschnitte[mi][0]) <= h:
			lo = mi
		else:
			hi = mi - 1
	return lo


func _wetter(ort: Vector3, h: float) -> Dictionary:
	h = maxf(h, 0.0)
	var a: Array = _abschnitte[_abschnitt_bei(h)]
	var zug := deg_to_rad(float(a[3]) + 180.0)
	var versatz_h := (ort.x * sin(zug) + ort.z * cos(zug)) / FRONT_M_JE_H
	var hl := maxf(h - versatz_h, 0.0)
	var i := _abschnitt_bei(hl)
	var cur: Array = _abschnitte[i]
	var ende := float(cur[0]) + float(cur[1])
	var nxt_i := _abschnitt_bei(ende + 0.01)
	var nxt: Array = _abschnitte[nxt_i]
	var mix := smoothstep(ende - UEBERGANG_H, ende, hl)
	var lage: int = cur[2]
	var lage_b: int = nxt[2]
	if immer_klar:
		lage = 0
		lage_b = 0
		mix = 0.0
	elif _erzwungen >= 0 and h * 60.0 >= _erzwungen_von and h * 60.0 < _erzwungen_bis:
		lage = _erzwungen
		lage_b = _erzwungen
		mix = 0.0
	var p: Array = WERTE[lage]
	var q: Array = WERTE[lage_b]
	var bewoelkung := lerpf(p[0], q[0], mix)
	var niederschlag := lerpf(p[1], q[1], mix)
	var nebel := lerpf(p[2], q[2], mix)
	if lage == 3:
		niederschlag *= smoothstep(0.35, 0.7, 0.5 + 0.5 * sin(hl * 2.1 + _zufall(i, 5) * 6.0))
	var staerke := lerpf(lerpf(p[3], p[4], _zufall(i, 6)), lerpf(q[3], q[4], _zufall(nxt_i, 6)), mix)
	var richtung := lerp_angle(deg_to_rad(float(cur[3])), deg_to_rad(float(nxt[3])), mix)
	richtung += sin(hl * 0.7 + _zufall(i, 7) * 6.0) * 0.25
	var boe := clampf(0.5 + 0.5 * sin(hl * 37.0) * sin(hl * 13.3 + 1.7), 0.0, 1.0)
	staerke *= 0.85 + 0.3 * boe
	var nach := richtung + PI
	var wind := Vector3(sin(nach), 0.0, cos(nach)) * staerke * (1.0 + clampf((ort.y - MEER) / 150.0, 0.0, 0.6))
	return {"lage": lage, "bewoelkung": bewoelkung, "niederschlag": niederschlag, "nebel": nebel, "wind": wind,
		"boe": boe}


func _temperatur(ort: Vector3, minuten: float, w: Dictionary) -> float:
	var t := 10.0 - 12.0 * cos(TAU * (_jahresanteil(minuten) - 0.04))
	var stunde := fposmod(minuten, 1440.0) / 60.0
	t += 5.0 * (1.0 - 0.6 * float(w["bewoelkung"])) * sin(TAU * (stunde - 9.0) / 24.0)
	t -= 0.0065 * maxf(ort.y - MEER, 0.0)
	t -= 3.0 * float(w["niederschlag"])
	return t


func _naesse(ort: Vector3, minuten: float) -> float:
	var schl := Vector4i(floori(ort.x / 200.0), floori(ort.z / 200.0), floori(minuten / 10.0), 0)
	if _langsam.has(schl):
		return _langsam[schl]
	var h := minuten / 60.0
	var summe := 0.0
	for k in 18:
		var hk := h - k * 2.0
		if hk < 0.0:
			break
		summe += float(_wetter(ort, hk)["niederschlag"]) * exp(-k * 2.0 / 10.0)
	var n := clampf(summe * 0.45, 0.0, 1.0)
	_merke(schl, n)
	return n


func _schneedecke(ort: Vector3, minuten: float) -> float:
	var schl := Vector4i(floori(ort.x / 200.0), floori(ort.z / 200.0), floori(minuten / 10.0), 1)
	if _langsam.has(schl):
		return _langsam[schl]
	var h := minuten / 60.0
	var decke := 0.0
	for k in range(36, -1, -1):
		var hk := h - k * 3.0
		if hk < 0.0:
			continue
		var w := _wetter(ort, hk)
		var t := _temperatur(ort, hk * 60.0, w)
		if t < 0.5:
			decke += float(w["niederschlag"]) * 0.12
		else:
			decke -= 0.012 * (t - 0.5)
		decke = clampf(decke, 0.0, 1.0)
	_merke(schl, decke)
	return decke


func _merke(schl: Vector4i, wert: float) -> void:
	if _langsam.size() > 4000:
		_langsam.clear()
	_langsam[schl] = wert
