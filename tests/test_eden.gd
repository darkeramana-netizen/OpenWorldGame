extends SceneTree
## EDEN (docs/07-eden.md), Stufe 1: Kalender und Tageslauf, C++-Kern gleich der GDScript-Referenz, Jahreszeiten,
## Höhe, Wetterlagen und ihre Folgen (Sicht, Zündversager, Nässe), Speichern und Laden.
## Aufruf: godot --headless --path . --script res://tests/test_eden.gd

const KERN_GD := preload("res://szenen/eden/eden_kern.gd")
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
	var Z := root.get_node("Spielzeit")
	var E := root.get_node("Eden")
	# --- Kalender und Tageslauf ---
	Z.zuruecksetzen()
	pruefe(Z.datum_text() == "1. Ostermond 1750", "Spielbeginn am 1. Ostermond 1750 (%s)" % Z.datum_text())
	Z.minuten = 12 * 60.0
	var tag_tempo: float = Z.minuten_je_sekunde()
	Z.minuten = 2 * 60.0
	var nacht_tempo: float = Z.minuten_je_sekunde()
	pruefe(absf(16 * 60.0 / tag_tempo - 2700.0) < 1.0 and absf(8 * 60.0 / nacht_tempo - 900.0) < 1.0,
		"Tag 45 Minuten, Nacht 15 Minuten (%.0f s, %.0f s)" % [16 * 60.0 / tag_tempo, 8 * 60.0 / nacht_tempo])
	Z.tag = Z.TAGE_JE_JAHR
	Z.minuten = 1439.0
	Z.vorspulen(0.1)
	pruefe(Z.tag == 1 and Z.jahr == 1751 and Z.datum_text() == "1. Hartung 1751", "Jahreswechsel nach 84 Tagen (%s)" % Z.datum_text())
	Z.zuruecksetzen()

	# --- C++-Kern gleich der Referenz ---
	pruefe(ClassDB.class_exists("EdenKern"), "C++-Kern EdenKern ist geladen")
	if ClassDB.class_exists("EdenKern"):
		var a: Object = ClassDB.instantiate("EdenKern")
		var b: Object = KERN_GD.new()
		for k: Object in [a, b]:
			k.set("saat", 4711)
		var abweichung := 0.0
		var wo := ""
		var lagen_gleich := true
		for i in 400:
			var ort := Vector3(-800.0 + (i * 37) % 1600, -15.0 + (i * 13) % 180, -600.0 + (i * 53) % 1200)
			var m := 1440.0 + i * 97.0 * 60.0 / 7.0
			var za: Dictionary = a.zustand_bei(ort, m)
			var zb: Dictionary = b.zustand_bei(ort, m)
			if za["lage"] != zb["lage"]:
				lagen_gleich = false
			for schl in ["temperatur", "feuchte", "boe", "bewoelkung", "niederschlag", "regen", "schnee", "nebel", "naesse", "schneedecke"]:
				var d := absf(float(za[schl]) - float(zb[schl]))
				if d > abweichung:
					abweichung = d
					wo = "%s bei %s, %.0f" % [schl, ort, m]
			var dw := ((za["wind"] as Vector3) - (zb["wind"] as Vector3)).length()
			if dw > abweichung:
				abweichung = dw
				wo = "wind bei %s" % ort
			var ds := absf(float(a.sichtfaktor_bei(ort, m)) - float(b.sichtfaktor_bei(ort, m)))
			if ds > abweichung:
				abweichung = ds
				wo = "sicht"
		pruefe(lagen_gleich and abweichung < 0.002, "C++-Kern rechnet wie die GDScript-Referenz (größte Abweichung %.6f %s)" % [abweichung, wo])
		# Laufzeit: 1000 Abfragen
		var t0 := Time.get_ticks_usec()
		for i in 1000:
			a.zustand_bei(Vector3(i, 0, i), 5000.0 + i)
		var c_us := float(Time.get_ticks_usec() - t0) / 1000.0
		t0 = Time.get_ticks_usec()
		for i in 1000:
			b.zustand_bei(Vector3(i, 0, i), 5000.0 + i)
		var g_us := float(Time.get_ticks_usec() - t0) / 1000.0
		print("       Abfrage: C++ %.1f µs, GDScript %.1f µs" % [c_us, g_us])
		pruefe(c_us < g_us, "C++-Kern schneller als die Referenz (%.1f gegen %.1f µs je Abfrage)" % [c_us, g_us])

	# --- Klima ---
	var k: Object = E.kern
	k.set("saat", 99)
	var tag_m := func(monat: int, stunde: float) -> float:
		return (monat * 7 + 4) * 1440.0 + stunde * 60.0
	var sommer := 0.0
	var winter := 0.0
	for s in 10:
		sommer += float(k.zustand_bei(Vector3.ZERO, tag_m.call(6, 14.0) + s * 1440.0 * 0.3)["temperatur"])
		winter += float(k.zustand_bei(Vector3.ZERO, tag_m.call(0, 14.0) + s * 1440.0 * 0.3)["temperatur"])
	pruefe(sommer / 10.0 - winter / 10.0 > 15.0, "Heuet deutlich wärmer als Hartung (%.1f gegen %.1f °C)" % [sommer / 10.0, winter / 10.0])
	var unten: float = k.zustand_bei(Vector3(0, -15, 0), tag_m.call(4, 12.0))["temperatur"]
	var oben: float = k.zustand_bei(Vector3(0, 185, 0), tag_m.call(4, 12.0))["temperatur"]
	pruefe(unten - oben > 1.0, "In der Höhe kühler (%.1f unten, %.1f auf 185 m)" % [unten, oben])
	var mittag: float = k.zustand_bei(Vector3.ZERO, tag_m.call(5, 15.0))["temperatur"]
	var morgens: float = k.zustand_bei(Vector3.ZERO, tag_m.call(5, 4.0))["temperatur"]
	pruefe(mittag > morgens, "Nachmittags wärmer als vor Sonnenaufgang (%.1f gegen %.1f)" % [mittag, morgens])

	# --- Wetterfolge: alle Lagen kommen vor, je nach Jahreszeit ---
	var zaehl := {}
	for i in 2000:
		var l: String = k.zustand_bei(Vector3.ZERO, 1440.0 + i * 60.0 * 2.0)["lage"]
		zaehl[l] = int(zaehl.get(l, 0)) + 1
	pruefe(zaehl.size() >= 6, "Wetterlagen über ein Jahr: %s" % [zaehl])
	var schnee_im_winter := false
	for i in 400:
		var z: Dictionary = k.zustand_bei(Vector3.ZERO, (1 + i * 0.05) * 1440.0)
		if float(z["schnee"]) > 0.1:
			schnee_im_winter = true
	pruefe(schnee_im_winter, "Im Winter fällt Schnee")

	# --- Folgen: Regen, Nebel, Sicht, Zündversager, Nässe ---
	var ort := Vector3(10, 0, 10)
	Z.tag = 6 * 7 + 3          # Heuet, mittags: Regen fällt als Regen
	Z.minuten = 12 * 60.0
	E.immer_klar = false
	E.erzwinge("klar", 2.0)
	var sicht_klar: float = E.sichtfaktor(ort)
	var versager_klar: float = E.zuendversager(ort)
	pruefe(versager_klar == 0.0, "Bei klarem Himmel versagt keine Muskete")
	E.erzwinge("nebel", 2.0)
	var sicht_nebel: float = E.sichtfaktor(ort)
	pruefe(sicht_nebel < sicht_klar * 0.6, "Nebel verkürzt die Sicht (%.2f gegen %.2f)" % [sicht_nebel, sicht_klar])
	E.erzwinge("regen", 30.0)
	pruefe(E.zuendversager(ort) > 0.3, "Im Regen versagt die Muskete oft (%.2f)" % E.zuendversager(ort))
	var naesse_vorher: float = E.naesse(ort)
	Z.vorspulen(8.0)
	pruefe(E.naesse(ort) > naesse_vorher + 0.3, "Nach Stunden Regen ist der Boden nass (%.2f → %.2f)" % [naesse_vorher, E.naesse(ort)])
	pruefe(E.lage_name(ort) == "Landregen", "Name der Lage: %s" % E.lage_name(ort))

	# --- Speichern und Laden ---
	var d: Dictionary = E.als_dict()
	var vorher: Dictionary = E.zustand(ort)
	E.aus_dict({"saat": 1})
	E.aus_dict(d)
	var nachher: Dictionary = E.zustand(ort)
	pruefe(int(d["saat"]) == 99 and d["lage"] == "regen" and absf(float(vorher["temperatur"]) - float(nachher["temperatur"])) < 1e-6,
		"Saat und erzwungene Lage überstehen Speichern und Laden")
	E.immer_klar = true
	pruefe(E.lage_jetzt(ort) == "klar", "Schalter für Tests: immer klar")

	print("ERGEBNIS: %d OK, %d Fehler" % [_ok, _fehler])
	quit(1 if _fehler > 0 else 0)
