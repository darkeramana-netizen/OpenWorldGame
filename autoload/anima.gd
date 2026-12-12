extends Node
## Verhalten und Wege der Leute über die Engine-Module ANIMA und PATHFINDER (custodum-engine, docs/technik-weg.md).
##
## ANIMA (Klasse AnimaLeiter) entscheidet je Person, was sie tut: Tagesablauf, fliehen, zurückweichen, zum Lärm eilen,
## warnen, sich bei Regen unterstellen (Wahrnehmung, Gedächtnis, Persönlichkeit, Rolle). PATHFINDER (Knoten Wegnetz)
## vermisst die Welt um die Kamera in Kacheln und liefert echte Wege (Treppen, Durchgänge, Stockwerke), Fluchtpunkte
## und Unterstände. Die Personen (szenen/figuren/person.gd) führen aus: gehen, Haltung, Zuruf.
##
## Laufkarten-Zwischenspeicher: Vermessene Kacheln kommen nach user://wegnetz/<Schlüssel>/ (Schlüssel wie im Baucache:
## Skripte, Geländedaten und die Szene der Region; ändert sich etwas, wird neu vermessen). Vermessen kostet in
## Drachenstein etwa 140 ms je Kachel (32 × 32 m), verteilt auf 1 ms je Bild (hinter dem Ladebildschirm 25 ms); aus dem
## Speicher geladen etwa 1 ms.
##
## Ohne Bibliothek (oder mit ANIMA_AUS=1) ist aktiv = false, und die Personen verhalten sich wie bisher (gerade Wege,
## Reaktionen in person.gd).

## Umkreis um die Kamera, in dem die Laufkarte vermessen wird (m)
const KARTE_UMKREIS := 72.0
## Wetter und Lage je Person so oft (s)
const WETTER_TAKT := 2.0

var aktiv := false
var leiter: Object = null
var wegnetz: Node = null
var _personen := {}            # Instanz-ID -> Person
var _laerm_zuletzt := {}       # "art@ort" -> Bild (gleicher Lärm von vielen gemeldet: einmal)
var _takt_karte := 0.0
var _takt_wetter := 0.0
var _takt_ort := 0.0
var _ordner := ""               # Laufkarten-Zwischenspeicher der jetzigen Region ("" ohne)
var _ordner_szene := ""
var geladen := 0                # Kacheln aus dem Zwischenspeicher (für Tests und Messung)
var gespeichert := 0


func _init() -> void:
	if ClassDB.class_exists("AnimaLeiter") and ClassDB.class_exists("Wegnetz") and OS.get_environment("ANIMA_AUS") == "":
		leiter = ClassDB.instantiate("AnimaLeiter")
		aktiv = true


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	if aktiv:
		wegnetz = ClassDB.instantiate("Wegnetz")
		wegnetz.name = "Wegnetz"
		add_child(wegnetz)
		wegnetz.kachel_fertig.connect(_kachel_speichern)


static func jetzt() -> float:
	return Time.get_ticks_msec() / 1000.0


## Person anmelden; Persönlichkeit fest aus dem Namen (dieselbe Person verhält sich immer gleich)
func melde(person: Node3D, wache: bool) -> void:
	if not aktiv:
		return
	var z := RandomNumberGenerator.new()
	z.seed = hash(String(person.get("anzeige_name")))
	var mut := z.randf_range(0.65, 0.9) if wache else z.randf_range(0.15, 0.8)
	var pflicht := z.randf_range(0.85, 0.95) if wache else z.randf_range(0.3, 0.7)
	var neugier := z.randf_range(0.2, 0.8)
	leiter.anlegen(person.get_instance_id(), "wache" if wache else "buerger", mut, pflicht, neugier, person.global_position)
	_personen[person.get_instance_id()] = person


func abmelde(person: Object) -> void:
	if not aktiv:
		return
	_personen.erase(person.get_instance_id())
	leiter.entfernen(person.get_instance_id())


## Lärm (Schuss, Kampf, Schrei) für alle: wer ihn hört, entscheidet ANIMA; hinter Wänden halb so weit
func laerm(ort: Vector3, art: String) -> void:
	if not aktiv:
		return
	var schl := "%s@%s" % [art, (ort * 2.0).round()]
	if _laerm_zuletzt.get(schl, -1) == Engine.get_process_frames():
		return
	_laerm_zuletzt[schl] = Engine.get_process_frames()
	# Orte sofort nachführen (sonst bis 0,25 s alt; frisch Hingestellte stünden noch am Ort der Anmeldung)
	for id: int in _personen:
		var p: Variant = _personen[id]
		if is_instance_valid(p):
			leiter.ort_setzen(id, (p as Node3D).global_position)
	var gedaempft := {}
	var welt := get_viewport().find_world_3d() if get_viewport() != null else null
	if welt != null:
		var raum := welt.direct_space_state
		var q := PhysicsRayQueryParameters3D.new()
		q.collision_mask = 1
		for id: int in _personen:
			var p: Variant = _personen[id]
			if not is_instance_valid(p) or (p as Node3D).global_position.distance_to(ort) > 60.0:
				continue
			q.from = ort + Vector3.UP * 1.5
			q.to = (p as Node3D).global_position + Vector3.UP * 1.5
			q.exclude = [(p as CollisionObject3D).get_rid()] if p is CollisionObject3D else []
			var t := raum.intersect_ray(q)
			gedaempft[id] = not t.is_empty() and not (t["collider"] as Node).is_in_group("personen")
	leiter.laerm(ort, art, jetzt(), gedaempft)


func waffe_gesehen(person: Node3D, ort: Vector3) -> void:
	if aktiv:
		leiter.waffe_gesehen(person.get_instance_id(), ort, jetzt())


func angekommen(person: Node3D) -> void:
	if aktiv:
		leiter.angekommen(person.get_instance_id())


func arbeit(person: Node3D, arbeitet: bool) -> void:
	if aktiv:
		leiter.arbeit(person.get_instance_id(), arbeitet)


# ---------- Wege (PATHFINDER) ----------

## Weg von nach (Wegpunkte ohne den Start). Ohne Laufkarte dort: gerade.
func weg(von: Vector3, nach: Vector3) -> Array[Vector3]:
	var aus: Array[Vector3] = []
	if aktiv:
		var p: PackedVector3Array = wegnetz.suche(von, nach)
		if not p.is_empty():
			aus.assign(p)
			return aus
	aus.append(nach)
	return aus


## Fluchtpunkt: erreichbar, möglichst weit von der Gefahr; ohne Laufkarte gerade fort
func flucht(von: Vector3, gefahr: Vector3, weite: float) -> Vector3:
	if aktiv:
		var z: Vector3 = wegnetz.fluchtpunkt(von, gefahr, weite)
		if z != Vector3.INF:
			return z
	var d := von - gefahr
	d.y = 0.0
	d = d.normalized() if d.length() > 0.1 else Vector3(randf() - 0.5, 0, randf() - 0.5).normalized()
	return von + d * weite


## nächster Unterstand (überdacht, erreichbar) oder Vector3.INF
func unterstand(von: Vector3, radius: float) -> Vector3:
	return wegnetz.unterstand(von, radius) if aktiv else Vector3.INF


# ---------- Laufkarten-Zwischenspeicher ----------

## Ordner der jetzigen Region ("" ohne Szenendatei, z. B. in Tests mit gebauter Welt)
func _cache_ordner() -> String:
	var szene := get_tree().current_scene
	var pfad := szene.scene_file_path if szene != null else ""
	if pfad == "" or "--ohne-baucache" in OS.get_cmdline_user_args():
		return ""
	if pfad != _ordner_szene:
		_ordner_szene = pfad
		var Baucache: GDScript = load("res://szenen/welt/baucache.gd")
		var schl: String = ("wegnetz1|" + String(Baucache._code_md5()) + "|" + FileAccess.get_md5(pfad)).md5_text()
		_ordner = "user://wegnetz/%s_%s/" % [pfad.get_file().get_basename(), schl]
		DirAccess.make_dir_recursive_absolute(_ordner)
	return _ordner


func _kachel_speichern(kx: int, kz: int) -> void:
	var o := _cache_ordner()
	if o == "":
		return
	var daten: PackedByteArray = wegnetz.kachel_daten(kx, kz)
	var f := FileAccess.open(o + "k_%d_%d.bin" % [kx, kz], FileAccess.WRITE)
	if f != null:
		f.store_32(daten.size())
		f.store_buffer(daten.compress(FileAccess.COMPRESSION_ZSTD))
		gespeichert += 1


## Fehlende Kacheln aus dem Zwischenspeicher laden (höchstens n), den Rest vermisst das Wegnetz
func karte_vorbereiten(ort: Vector3, radius: float, n := 16) -> void:
	var o := _cache_ordner()
	if o != "":
		for k: Vector2i in wegnetz.fehlende(ort, radius):
			if n <= 0:
				break
			var datei := o + "k_%d_%d.bin" % [k.x, k.y]
			if not FileAccess.file_exists(datei):
				continue
			var f := FileAccess.open(datei, FileAccess.READ)
			var groesse := f.get_32()
			var roh := f.get_buffer(f.get_length() - 4).decompress(groesse, FileAccess.COMPRESSION_ZSTD)
			if wegnetz.kachel_laden(k.x, k.y, roh):
				geladen += 1
			n -= 1
	wegnetz.vorbereiten(ort, radius)


func _process(delta: float) -> void:
	if not aktiv or _personen.is_empty():
		return
	var _t := Scope.beginne()
	_takt_anima(delta)
	Scope.ende("anima.gd", _t)


## Müdigkeit aus der Tageszeit (0 … 1): ab 20 Uhr steigt sie, nachts ist man müde, morgens nach dem Aufstehen
## (5 bis 7 Uhr) klingt sie ab.
func tagesmuede() -> float:
	var uhr := get_node_or_null("/root/Spielzeit")
	if uhr == null:
		return 0.0
	return tagesmuede_um(fmod(float(uhr.absolute_minuten()), 1440.0) / 60.0)


static func tagesmuede_um(stunde: float) -> float:
	if stunde < 5.0:
		return 0.8
	if stunde < 7.0:
		return 0.8 * (1.0 - smoothstep(5.0, 7.0, stunde))
	return 0.8 * smoothstep(19.5, 23.5, stunde)


func _takt_anima(delta: float) -> void:
	var vp := get_viewport()
	var kamera := vp.get_camera_3d() if vp != null else null
	var beob := kamera.global_position if kamera != null else Vector3.ZERO
	var vorhang := get_node_or_null("/root/Ladevorhang")
	wegnetz.ms_je_bild = 25.0 if vorhang != null and vorhang.get("sichtbar") == true else 1.0
	_takt_karte -= delta
	if _takt_karte <= 0.0:
		_takt_karte = 0.5
		karte_vorbereiten(beob, KARTE_UMKREIS)
	_takt_ort -= delta
	var orte := _takt_ort <= 0.0
	if orte:
		_takt_ort = 0.25
	_takt_wetter -= delta
	var wetter := _takt_wetter <= 0.0
	if wetter:
		_takt_wetter = WETTER_TAKT
	var eden := get_node_or_null("/root/Eden")
	for id: int in _personen.keys():
		var p: Variant = _personen[id]
		if not is_instance_valid(p):
			_personen.erase(id)
			leiter.entfernen(id)
			continue
		var pos := (p as Node3D).global_position
		if orte:
			leiter.ort_setzen(id, pos)
		if wetter and eden != null and (p as Node3D).visible:
			var draussen: bool = not wegnetz.gedeckt(pos)
			leiter.wetter(id, float(eden.regen(pos)) + float(eden.zustand(pos)["schnee"]) * 0.7, draussen)
			var figur := (p as Node).get_node_or_null("Figur")
			if figur != null and figur.has_method("leib"):
				var leib: Dictionary = figur.leib()
				leib["temperatur"] = float(eden.temperatur(pos))
				leib["wind"] = (eden.wind(pos) as Vector3).length()
				leib["tagesmuede"] = tagesmuede()
				leiter.koerper(id, leib)
	for id: int in leiter.denken(jetzt(), beob):
		var p: Variant = _personen.get(id)
		if is_instance_valid(p) and (p as Node).has_method("anima_handlung"):
			p.anima_handlung(leiter.entscheidung(id))
