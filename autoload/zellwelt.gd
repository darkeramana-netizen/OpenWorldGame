extends Node
## Lädt Zellinhalte nach ihrem Abstand zum Spieler nach und gibt ferne wieder frei (docs/05-phase2-zellen.md).
##
## Ein Zellinhalt ist ein Knoten, der sich mit melde() anmeldet und diese Methoden hat:
##   zell_rechteck() -> Rect2          Grundfläche in Welt-x/z (für den Abstand)
##   zell_abstand() -> float           geladen, solange der Spieler näher ist (entladen erst ab + PUFFER)
##   zell_dateien() -> PackedStringArray  Dateien, die vorher im Hintergrund geladen werden (darf leer sein)
##   zell_bauen()                      Inhalt aufbauen (Hauptthread)
##   zell_leeren()                     Inhalt freigeben
##
## Wahlweise zusätzlich:
##   zell_vorrang() -> float           > 1 früher (z. B. Kollision), < 1 später (Standard 1)
##
## Entscheiden, was geladen sein soll, in welcher Reihenfolge gebaut und was frei wird, tut das Engine-Modul ORBIT
## (custodum-engine/src/orbit, Klasse OrbitPlaner, docs/technik-weg.md): Reihenfolge nach Abstand und Vorrang, vor der
## Kamera früher; Vorausschau entlang der Bewegung (lädt voraus, gibt Angesteuertes nicht frei); Zeitbudget je Bild mit
## gelernten Aufbaukosten (startet am Ende eines Bildes keinen teuren Aufbau mehr); Entladen erst mit Puffer hinter dem
## Ladeabstand; wahlweise Speicherbudget. Hier geschieht nur das Laden und Bauen: Dateien im Hintergrund vorladen,
## Inhalte auf dem Hauptthread bauen und freigeben. Ohne Bibliothek (oder mit ORBIT_GDSCRIPT=1) gilt das bisherige
## Verfahren in GDScript (nach Sorrow-Engine, ohne Vorausschau, Blick und gelernte Kosten).

## Entladen erst so viel weiter weg als geladen (Meter)
const PUFFER := 32.0
## So oft wird geprüft, was geladen sein soll (Sekunden)
const PRUEF_S := 0.2
## Zeit je Bild für den Aufbau (ms); mindestens ein Inhalt je Bild wird gebaut
const BUDGET_MS := 3.0
## Zeit je Bild, solange der Ladebildschirm steht
const BUDGET_VORHANG_MS := 40.0
## Höchstens so viele Dateien gleichzeitig im Hintergrund
const MAX_VORLADEN := 4

## true: alle gemeldeten Inhalte werden sofort gebaut (wie ohne Zellen), z. B. für Werkzeuge und Vergleichsmessungen
## (Startargument --ohne-zellen)
var aus := "--ohne-zellen" in OS.get_cmdline_user_args()
## Feste Position statt der Kamera (für Tests); null: aktive Kamera
var ziel_position: Variant = null
## Feste Geschwindigkeit des Beobachters statt der gemessenen (für Tests); null: aus der Bewegung
var ziel_geschwindigkeit: Variant = null
## Der Planer aus dem Engine-Modul ORBIT (null: GDScript-Verfahren)
var orbit: Object = null
## Zähler für Tests und Messungen
var gebaut := 0
var geleert := 0
## Längster Aufbau eines einzelnen Inhalts und Summe aller Aufbauten (ms), für die Messung
var groesster_bau_ms := 0.0
var bau_ms_summe := 0.0

enum { LEER, VORLADEN, BEREIT, GEBAUT }

var _inhalte: Array = []          # gemeldete Knoten
var _stufe := {}                  # Instanz-ID -> LEER/VORLADEN/BEREIT/GEBAUT
var _laden: Array = []            # nach Abstand sortiert: sollen geladen sein, sind es aber noch nicht
var _seit_pruefung := 0.0
var _neu_pruefen := false
var _knoten := {}                 # ORBIT: Instanz-ID -> Knoten
var _letzte_pos: Variant = null
var _letzte_zeit := 0
var _geschw := Vector3.ZERO


func _init() -> void:
	if ClassDB.class_exists("OrbitPlaner") and OS.get_environment("ORBIT_GDSCRIPT") == "":
		orbit = ClassDB.instantiate("OrbitPlaner")
		orbit.set("puffer", PUFFER)
		orbit.set("max_vorladen", MAX_VORLADEN)


## Meldet einen Zellinhalt an. Er wird gebaut, sobald der Spieler nah genug ist (bei aus sofort).
func melde(n: Node) -> void:
	if n in _inhalte:
		return
	_inhalte.append(n)
	_stufe[n.get_instance_id()] = LEER
	if orbit != null:
		_knoten[n.get_instance_id()] = n
		orbit.melden(n.get_instance_id(), n.zell_rechteck(), n.zell_abstand(), not n.zell_dateien().is_empty(),
			n.zell_vorrang() if n.has_method("zell_vorrang") else 1.0)
	if aus:
		_baue(n)
		return
	_neu_pruefen = true


func abmelde(n: Variant) -> void:
	if not is_instance_valid(n):
		_aufraeumen()
		return
	_inhalte.erase(n)
	_laden.erase(n)
	var id := (n as Object).get_instance_id()
	_stufe.erase(id)
	if orbit != null:
		_knoten.erase(id)
		orbit.abmelden(id)


func ist_gebaut(n: Node) -> bool:
	if orbit != null:
		return orbit.stufe(n.get_instance_id()) == GEBAUT
	return _stufe.get(n.get_instance_id(), LEER) == GEBAUT


## Inhalte, die schon gebaut sein sollten, es aber noch nicht sind (für den Ladebildschirm)
func wartend() -> int:
	if _neu_pruefen:
		_pruefe()
	return orbit.wartend() if orbit != null else _laden.size()


## Alle gemeldeten Inhalte sofort bauen (ohne Budget); gibt zurück, wie viele es waren. Für Berechnungen, die die
## ganze Welt sehen müssen (Pflanzen der Bäume, bewuchs.gd); die nächste Prüfung gibt Fernes wieder frei.
func baue_alle() -> int:
	_aufraeumen()
	var n := 0
	for k: Node in _inhalte:
		if not ist_gebaut(k):
			_verwerfe_vorrat(k)
			_baue(k)
			n += 1
	_laden.clear()
	return n


## Alles neu bewerten (z. B. nach einem Sprung des Spielers)
func pruefe_sofort() -> void:
	_pruefe()


func _process(delta: float) -> void:
	if _inhalte.is_empty():
		return
	var t := Scope.beginne()
	_takt_zellwelt(delta)
	Scope.ende("zellwelt.gd", t)


func _takt_zellwelt(delta: float) -> void:
	_seit_pruefung += delta
	if _neu_pruefen or _seit_pruefung >= PRUEF_S:
		_pruefe()
	_baue_mit_budget()


## Position, um die geladen wird
func position_() -> Vector3:
	if ziel_position != null:
		return ziel_position
	var vp := get_viewport()
	var kamera := vp.get_camera_3d() if vp != null else null
	return kamera.global_position if kamera != null else Vector3.ZERO


static func abstand_zu(rechteck: Rect2, p: Vector3) -> float:
	var q := Vector2(clampf(p.x, rechteck.position.x, rechteck.end.x), clampf(p.z, rechteck.position.y, rechteck.end.y))
	return q.distance_to(Vector2(p.x, p.z))


func _pruefe() -> void:
	_seit_pruefung = 0.0
	_neu_pruefen = false
	_aufraeumen()
	if orbit != null:
		_pruefe_orbit()
		return
	var p := position_()
	var soll: Array = []
	for n: Node in _inhalte:
		var d := abstand_zu(n.zell_rechteck(), p)
		var grenze: float = n.zell_abstand()
		var stufe: int = _stufe[n.get_instance_id()]
		if stufe == GEBAUT:
			if d > grenze + PUFFER:
				_leere(n)
		elif d <= grenze:
			soll.append([d, n])
		elif stufe != LEER:
			_verwerfe_vorrat(n)          # war vorgeladen, ist wieder zu weit weg
	soll.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	_laden = soll.map(func(e: Array) -> Node: return e[1])
	var laufend := 0
	for n: Node in _laden:
		if _stufe[n.get_instance_id()] == VORLADEN:
			laufend += 1
	for n: Node in _laden:
		if laufend >= MAX_VORLADEN:
			break
		if _stufe[n.get_instance_id()] == LEER:
			_vorladen(n)
			laufend += 1


func _vorladen(n: Node) -> void:
	var dateien: PackedStringArray = n.zell_dateien()
	var angefragt := false
	for d in dateien:
		if ResourceLoader.exists(d) and ResourceLoader.load_threaded_get_status(d) == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			ResourceLoader.load_threaded_request(d, "", false, ResourceLoader.CACHE_MODE_IGNORE)
			angefragt = true
	_stufe[n.get_instance_id()] = VORLADEN if angefragt else BEREIT


func _vorrat_fertig(n: Node) -> bool:
	for d in n.zell_dateien():
		var s := ResourceLoader.load_threaded_get_status(d)
		if s == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return false
	return true


func _verwerfe_vorrat(n: Node) -> void:
	for d in n.zell_dateien():
		if ResourceLoader.load_threaded_get_status(d) == ResourceLoader.THREAD_LOAD_LOADED:
			ResourceLoader.load_threaded_get(d)
	_stufe[n.get_instance_id()] = LEER


## Budget je Bild (größer, solange der Ladebildschirm steht)
func _budget_ms() -> float:
	var vorhang := get_node_or_null("/root/Ladevorhang")
	return BUDGET_VORHANG_MS if vorhang != null and vorhang.get("sichtbar") == true else BUDGET_MS


func _baue_mit_budget() -> void:
	if orbit != null:
		_baue_orbit()
		return
	if _laden.is_empty():
		return
	var budget := _budget_ms()
	var start := Time.get_ticks_usec()
	var laufend := 0
	for n: Variant in _laden:
		if is_instance_valid(n) and _stufe.get((n as Node).get_instance_id(), LEER) == VORLADEN:
			laufend += 1
	var i := 0
	while i < _laden.size():
		var n: Variant = _laden[i]
		if not is_instance_valid(n):
			_laden.remove_at(i)
			continue
		var id := (n as Node).get_instance_id()
		var stufe: int = _stufe.get(id, LEER)
		if stufe == VORLADEN and _vorrat_fertig(n):
			stufe = BEREIT
			_stufe[id] = BEREIT
			laufend -= 1
		if stufe == LEER and laufend < MAX_VORLADEN:
			_vorladen(n)
			stufe = _stufe[id]
			if stufe == VORLADEN:
				laufend += 1
		if stufe != BEREIT:
			i += 1
			continue
		_laden.remove_at(i)
		_baue(n)
		if (Time.get_ticks_usec() - start) / 1000.0 >= budget:
			break


func _baue(n: Node) -> void:
	var t := Time.get_ticks_usec()
	var speicher := OS.get_static_memory_usage()
	n.zell_bauen()
	var ms := (Time.get_ticks_usec() - t) / 1000.0
	groesster_bau_ms = maxf(groesster_bau_ms, ms)
	bau_ms_summe += ms
	_stufe[n.get_instance_id()] = GEBAUT
	gebaut += 1
	if orbit != null:
		orbit.gebaut(n.get_instance_id(), ms, maxf(float(OS.get_static_memory_usage() - speicher) / 1048576.0, 0.0))


# ---------- ORBIT ----------

## Beobachter für den Planer: Ort, Geschwindigkeit (aus der Bewegung, ohne Sprünge) und Blickrichtung der Kamera
func _beobachter() -> void:
	var p := position_()
	var jetzt := Time.get_ticks_msec()
	if ziel_geschwindigkeit != null:
		_geschw = ziel_geschwindigkeit
	elif _letzte_pos != null:
		var dt := (jetzt - _letzte_zeit) / 1000.0
		var weg: Vector3 = p - (_letzte_pos as Vector3)
		if dt >= 0.05:
			# mehr als 60 m/s ist ein Sprung (Reise, Laden), keine Bewegung
			var v := weg / dt if weg.length() < 60.0 * dt else Vector3.ZERO
			_geschw = _geschw.lerp(v, 0.5)
		elif weg.length() > 1.0:
			_geschw = Vector3.ZERO
	if _letzte_pos == null or (jetzt - _letzte_zeit) >= 50 or ziel_geschwindigkeit != null:
		_letzte_pos = p
		_letzte_zeit = jetzt
	var blick := Vector3.ZERO
	var vp := get_viewport()
	var kamera := vp.get_camera_3d() if vp != null else null
	if kamera != null and ziel_position == null:
		blick = -kamera.global_basis.z
	orbit.beobachter(p, _geschw, blick)


func _pruefe_orbit() -> void:
	_beobachter()
	var plan: Dictionary = orbit.pruefen()
	for id: int in plan["leeren"]:
		var n: Variant = _knoten.get(id)
		if is_instance_valid(n):
			(n as Node).zell_leeren()
			_stufe[id] = LEER
			geleert += 1
	for id: int in plan["verwerfen"]:
		var n: Variant = _knoten.get(id)
		if is_instance_valid(n):
			_verwerfe_vorrat(n)
	for id: int in plan["vorladen"]:
		_orbit_vorladen(id)


func _orbit_vorladen(id: int) -> void:
	var n: Variant = _knoten.get(id)
	if not is_instance_valid(n):
		return
	_vorladen(n)
	if _stufe.get(id, LEER) == BEREIT:
		orbit.vorladen_fertig(id)       # nichts zu laden (Datei fehlt oder schon im Speicher)


func _baue_orbit() -> void:
	if orbit.wartend() == 0:
		return
	# Vorgeladenes, das fertig ist, freigeben
	for id: int in orbit.ladeliste():
		if orbit.stufe(id) == VORLADEN:
			var n: Variant = _knoten.get(id)
			if is_instance_valid(n) and _vorrat_fertig(n):
				orbit.vorladen_fertig(id)
	var budget := _budget_ms()
	var start := Time.get_ticks_usec()
	while true:
		var id: int = orbit.naechster((Time.get_ticks_usec() - start) / 1000.0, budget)
		for v: int in orbit.vorladen_angefordert():
			_orbit_vorladen(v)
		if id < 0:
			break
		var n: Variant = _knoten.get(id)
		if not is_instance_valid(n):
			orbit.abmelden(id)
			continue
		_baue(n)


## Zahlen für die Messung
func zahlen() -> Dictionary:
	var z := {"gemeldet": _inhalte.size(), "gebaut": gebaut, "geleert": geleert,
		"groesster_bau_ms": snappedf(groesster_bau_ms, 0.1), "bau_ms_summe": snappedf(bau_ms_summe, 0.1),
		"planer": "ORBIT" if orbit != null else "GDScript"}
	if orbit != null:
		var s: Dictionary = orbit.statistik()
		z["speicher_mb"] = snappedf(float(s["speicher_mb"]), 0.1)
		z["speicher_geleert"] = s["speicher_geleert"]
	return z


func _leere(n: Node) -> void:
	n.zell_leeren()
	_stufe[n.get_instance_id()] = LEER
	geleert += 1


func _aufraeumen() -> void:
	var gueltig: Array = []
	for n: Variant in _inhalte:
		if is_instance_valid(n) and (n as Node).is_inside_tree():
			gueltig.append(n)
	if gueltig.size() == _inhalte.size():
		return
	_inhalte = gueltig
	var ids := {}
	for n: Node in _inhalte:
		ids[n.get_instance_id()] = true
	for id: int in _stufe.keys():
		if not ids.has(id):
			_stufe.erase(id)
			if orbit != null:
				orbit.abmelden(id)
				_knoten.erase(id)
	_laden = _laden.filter(func(n: Variant) -> bool: return is_instance_valid(n) and ids.has((n as Node).get_instance_id()))
