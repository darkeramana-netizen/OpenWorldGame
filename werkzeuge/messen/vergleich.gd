extends SceneTree
## Vergleicht zwei Messungen des Messwerkzeugs (werkzeuge/messen/messung.gd), etwa vor und nach einer Änderung (SCOPE,
## docs/technik-weg.md): Laden, Bildzeiten der Messfahrt, Hänger, Render-CPU und Grafikkarte, Draw Calls, Dreiecke,
## Speicher und die Messpunkte der Module. Je Zeile alt, neu, Unterschied und ob es besser oder schlechter wurde
## (ab 5 % und einem spürbaren Betrag; sonst „gleich“).
##
##   godot --headless --path . --script res://werkzeuge/messen/vergleich.gd -- <alt.json> <neu.json> [--ausgabe <datei.txt>]

## Ab so viel Prozent zählt ein Unterschied
const SCHWELLE_PROZENT := 5.0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var dateien: Array[String] = []
	var ausgabe := ""
	var i := 0
	while i < args.size():
		if args[i] == "--ausgabe" and i + 1 < args.size():
			ausgabe = args[i + 1]
			i += 2
			continue
		dateien.append(args[i])
		i += 1
	if dateien.size() != 2:
		printerr("Aufruf: vergleich.gd -- <alt.json> <neu.json> [--ausgabe <datei.txt>]")
		quit(2)
		return
	var a: Variant = JSON.parse_string(FileAccess.get_file_as_string(dateien[0]))
	var b: Variant = JSON.parse_string(FileAccess.get_file_as_string(dateien[1]))
	if not a is Dictionary or not b is Dictionary:
		printerr("Messung nicht lesbar: ", dateien[0] if not a is Dictionary else dateien[1])
		quit(2)
		return
	var text := vergleiche(a, b)
	print(text)
	if ausgabe != "":
		var f := FileAccess.open(ausgabe, FileAccess.WRITE)
		if f != null:
			f.store_string(text)
	quit(0)


## Wert unter einem Pfad ("messfahrt/frame_ms/p95"), NAN wenn es ihn nicht gibt
static func wert(e: Dictionary, pfad: String) -> float:
	var x: Variant = e
	for teil in pfad.split("/"):
		if not x is Dictionary or not (x as Dictionary).has(teil):
			return NAN
		x = x[teil]
	return float(x) if (x is float or x is int) else NAN


## Eine Zeile: Name, alt, neu, Unterschied, Urteil; hoeher_besser für fps; min_betrag: kleinere Unterschiede zählen nicht
static func zeile(name: String, alt: float, neu: float, hoeher_besser := false, min_betrag := 0.05) -> Dictionary:
	var urteil := "gleich"
	var prozent := NAN
	if not is_nan(alt) and not is_nan(neu):
		prozent = (neu - alt) / maxf(absf(alt), 1e-9) * 100.0
		if absf(prozent) >= SCHWELLE_PROZENT and absf(neu - alt) >= min_betrag:
			var besser := (neu > alt) == hoeher_besser
			urteil = "besser" if besser else "schlechter"
	elif is_nan(alt) and not is_nan(neu):
		urteil = "neu"
	elif not is_nan(alt) and is_nan(neu):
		urteil = "fehlt"
	return {"name": name, "alt": alt, "neu": neu, "prozent": prozent, "urteil": urteil}


static func zeilen(a: Dictionary, b: Dictionary) -> Array:
	var z: Array = []
	z.append(zeile("Laden: Einhängen und _ready (ms)", wert(a, "laden/einhaengen_und_ready_ms"), wert(b, "laden/einhaengen_und_ready_ms"), false, 5.0))
	z.append(zeile("Laden: bis 5 Bilder (ms)", wert(a, "laden/bis_5_bilder_ms"), wert(b, "laden/bis_5_bilder_ms"), false, 5.0))
	z.append(zeile("Spielbar nach (ms)", wert(a, "vorhang/spielbar_ms"), wert(b, "vorhang/spielbar_ms"), false, 20.0))
	z.append(zeile("Messfahrt: fps im Mittel", wert(a, "messfahrt/fps_mittel"), wert(b, "messfahrt/fps_mittel"), true, 0.5))
	for q in ["p50", "p95", "p99"]:
		z.append(zeile("Messfahrt: Bild %s (ms)" % q, wert(a, "messfahrt/frame_ms/" + q), wert(b, "messfahrt/frame_ms/" + q)))
	z.append(zeile("Messfahrt: Hänger über 33 ms", wert(a, "messfahrt/haenger_ueber_33ms"), wert(b, "messfahrt/haenger_ueber_33ms"), false, 1.0))
	z.append(zeile("Messfahrt: Render-CPU p50 (ms)", wert(a, "messfahrt/render_cpu_ms/p50"), wert(b, "messfahrt/render_cpu_ms/p50")))
	z.append(zeile("Messfahrt: Grafikkarte p50 (ms)", wert(a, "messfahrt/gpu_ms/p50"), wert(b, "messfahrt/gpu_ms/p50")))
	z.append(zeile("Messfahrt: Grafikkarte p95 (ms)", wert(a, "messfahrt/gpu_ms/p95"), wert(b, "messfahrt/gpu_ms/p95")))
	z.append(zeile("Messfahrt: Draw Calls p95", wert(a, "messfahrt/draw_calls/p95"), wert(b, "messfahrt/draw_calls/p95"), false, 10.0))
	z.append(zeile("Messfahrt: Dreiecke p95", wert(a, "messfahrt/dreiecke/p95"), wert(b, "messfahrt/dreiecke/p95"), false, 10000.0))
	z.append(zeile("Speicher max (MB)", wert(a, "messfahrt/speicher_mb/max"), wert(b, "messfahrt/speicher_mb/max"), false, 5.0))
	z.append(zeile("Grafikspeicher max (MB)", wert(a, "messfahrt/grafikspeicher_mb/max"), wert(b, "messfahrt/grafikspeicher_mb/max"), false, 5.0))
	# Messpunkte der Module: alle aus beiden Messungen
	var namen := {}
	for e: Dictionary in [a, b]:
		for n: String in (e.get("module", {}) as Dictionary):
			namen[n] = true
	var liste := namen.keys()
	liste.sort()
	for n: String in liste:
		z.append(zeile("Modul %s: Mittel (ms)" % n, wert(a, "module/%s/mittel_ms" % n), wert(b, "module/%s/mittel_ms" % n), false, 0.02))
		z.append(zeile("Modul %s: p95 (ms)" % n, wert(a, "module/%s/p95_ms" % n), wert(b, "module/%s/p95_ms" % n), false, 0.05))
	return z


static func vergleiche(a: Dictionary, b: Dictionary) -> String:
	var t: PackedStringArray = []
	t.append("Vergleich: alt „%s“ (%s) → neu „%s“ (%s)" % [a.get("name", "?"), a.get("zeit", "?"), b.get("name", "?"), b.get("zeit", "?")])
	t.append("Region %s, Strecke %s; Grafik %s → %s" % [b.get("region", "?"), b.get("strecke", "?"), a.get("grafik", "?"), b.get("grafik", "?")])
	t.append("%-44s %12s %12s %9s  %s" % ["", "alt", "neu", "Änderung", "Urteil"])
	var besser := 0
	var schlechter := 0
	for z: Dictionary in zeilen(a, b):
		if is_nan(float(z["alt"])) and is_nan(float(z["neu"])):
			continue
		var p := "" if is_nan(float(z["prozent"])) else "%+.1f %%" % float(z["prozent"])
		t.append("%-44s %12s %12s %9s  %s" % [z["name"], _zahl(z["alt"]), _zahl(z["neu"]), p, z["urteil"]])
		besser += 1 if z["urteil"] == "besser" else 0
		schlechter += 1 if z["urteil"] == "schlechter" else 0
	t.append("Zusammen: %d besser, %d schlechter (Schwelle %.0f %%)" % [besser, schlechter, SCHWELLE_PROZENT])
	return "\n".join(t) + "\n"


static func _zahl(x: float) -> String:
	if is_nan(x):
		return "–"
	return "%.0f" % x if absf(x) >= 1000.0 else ("%.2f" % x if absf(x) >= 1.0 else "%.3f" % x)
