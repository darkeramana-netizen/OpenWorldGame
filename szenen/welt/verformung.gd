extends RefCounted
## Handgemachte Unregelmäßigkeit der Bauten (Stufe F1, docs/stil-vorgabe.md Abschnitt 5): Bauskripte und
## Bausteine erzeugen exakte Geraden; echte Mauern bauchen aus, Kanten laufen nicht schnurgerade, Firste und Traufen
## hängen durch. Hier wird ein fertiges Mesh nachträglich verschoben:
##
## - versatz(): ein glattes Verschiebungsfeld im Raum (Summe weniger Sinuswellen in schrägen Richtungen). Es hängt
##   nur vom Ort ab, nicht vom Bauteil: Punkte, die zwei Teile gemeinsam haben, wandern gleich, es entstehen keine
##   Fugen. Waagrecht bis etwa 8 cm über einige Meter (Ausbauchen), dazu feiner (unruhige Kanten); senkrecht nur wenig,
##   damit Böden und Stufen eben bleiben.
## - Normalen und Tangenten folgen der Verformung exakt über die Ableitung des Felds (n' = (I - Jᵀ) n): die
##   Ausbauchungen zeigen sich im Streiflicht, nicht nur am Umriss.
## - durchbiegen(): First und Traufe eines Satteldachs hängen zur Mitte hin durch (an den Giebeln null).
##
## Das Feld ist für alle gleich (Burgbau in Weltkoordinaten, Häuser je Form in ihren eigenen Koordinaten mit
## eigener Saat), damit Mauern, Türme und Tore zusammenpassen.

## FORGE (Engine-Modul, ForgeFlaeche.verschiebe) rechnet die Punkte in C++; ohne die Bibliothek oder mit mit_forge = false
## dieselbe Rechnung in GDScript (tests/test_forge.gd vergleicht beide).
static var forge_da := ClassDB.class_exists("ForgeFlaeche") and OS.get_environment("FORGE_AUS") == ""

## Wellen: [Richtung der Verschiebung, Weite in m, Wellenlänge in m, Richtung der Welle (wird normiert), Phase]
const WELLEN := [
	# Ausbauchen (waagrecht), lang
	[Vector3(1, 0, 0), 0.034, 8.5, Vector3(0.31, 0.62, 0.72), 0.0],
	[Vector3(0, 0, 1), 0.034, 9.5, Vector3(0.77, 0.55, -0.33), 1.3],
	[Vector3(1, 0, 0), 0.022, 6.1, Vector3(-0.58, 0.41, 0.70), 2.1],
	[Vector3(0, 0, 1), 0.022, 5.7, Vector3(0.66, -0.47, 0.58), 3.7],
	[Vector3(1, 0, 0), 0.014, 13.0, Vector3(0.09, 0.95, 0.30), 4.4],
	[Vector3(0, 0, 1), 0.014, 12.0, Vector3(0.91, 0.20, 0.36), 5.2],
	# unruhige Kanten, kurz
	[Vector3(1, 0, 0), 0.006, 2.3, Vector3(0.52, 0.73, -0.44), 0.7],
	[Vector3(0, 0, 1), 0.006, 2.1, Vector3(-0.40, 0.68, 0.61), 2.9],
	# senkrecht: sehr schwach und lang (Setzungen), Böden bleiben eben
	[Vector3(0, 1, 0), 0.006, 11.0, Vector3(0.71, 0.0, 0.70), 1.9],
	[Vector3(0, 1, 0), 0.003, 4.3, Vector3(-0.35, 0.0, 0.94), 0.4],
]


## Verschiebung am Ort p (Saat verschiebt die Phasen; staerke skaliert)
static func versatz(p: Vector3, saat := 0, staerke := 1.0) -> Vector3:
	var d := Vector3.ZERO
	var i := 0
	for w: Array in WELLEN:
		var k: Vector3 = (w[3] as Vector3).normalized() * (TAU / float(w[2]))
		d += (w[0] as Vector3) * (float(w[1]) * sin(k.dot(p) + float(w[4]) + _phase(saat, i)))
		i += 1
	return d * staerke


static func _phase(saat: int, i: int) -> float:
	if saat == 0:
		return 0.0
	return fposmod(float(saat) * 2.399963 + float(i) * 0.7548777 * float(saat), TAU)


## Verformt alle Oberflächen von mesh (Punkte, Normalen, Tangenten) im Feld; lage bildet die Mesh-Koordinaten in die
## Koordinaten des Felds ab (Burgbau: Weltlage). Gibt ein neues ArrayMesh zurück (Materialien bleiben).
## fein: Oberflächen, die vorher in Dreiecke mit Kanten bis FEIN_KANTE geteilt werden. Nötig für schräge Laufflächen
## über Treppenstufen: Eine Ebene mit Punkten nur an den Enden bliebe eben, die Stufenkanten darunter folgen dem
## gekrümmten Feld, und über 7 m Länge stünden sie bis 11 cm durch die Lauffläche (Stolperkante).
## bleibt: Oberflächen, die unverändert übernommen werden (z. B. Flächen, die Kante an Kante an das Gelände stoßen).
static func verforme(mesh: ArrayMesh, lage := Transform3D(), saat := 0, staerke := 1.0, mit_forge := true,
		fein := PackedInt32Array(), bleibt := PackedInt32Array()) -> ArrayMesh:
	if mesh == null or staerke <= 0.0:
		return mesh
	# Wellen vorbereiten: Wellenvektor im Feld und in Mesh-Koordinaten zurückgeführt (lage ist starr)
	var b := lage.basis
	var bi := b.inverse()
	var achsen: Array[Vector3] = []
	var weiten: Array[float] = []
	var vektoren: Array[Vector3] = []
	var phasen: Array[float] = []
	var i := 0
	for w: Array in WELLEN:
		var k: Vector3 = (w[3] as Vector3).normalized() * (TAU / float(w[2]))
		achsen.append(bi * (w[0] as Vector3))                 # Verschiebung in Mesh-Koordinaten
		weiten.append(float(w[1]) * staerke)
		vektoren.append(b.transposed() * k)                    # k · (lage * p) = (Bᵀ k) · p + k · o
		phasen.append(k.dot(lage.origin) + float(w[4]) + _phase(saat, i))
		i += 1
	var n_w := WELLEN.size()
	var neu := ArrayMesh.new()
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		if s in bleibt:
			neu.add_surface_from_arrays(mesh.surface_get_primitive_type(s), arrays, [], {},
				mesh.surface_get_format(s) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
			neu.surface_set_material(s, mesh.surface_get_material(s))
			neu.surface_set_name(s, mesh.surface_get_name(s))
			continue
		if s in fein:
			arrays = unterteile(arrays, FEIN_KANTE)
		var punkte: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normalen: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL] != null else PackedVector3Array()
		var tangenten: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT] if arrays[Mesh.ARRAY_TANGENT] != null else PackedFloat32Array()
		var mit_n := normalen.size() == punkte.size()
		var mit_t := tangenten.size() == punkte.size() * 4
		# Normale vor der Verformung in UV2 (x, z; auf 0,25..0,75 verschoben, 0 heißt "keine"): stein.gdshader legt
		# seine Projektionen danach, sonst wanderte die Textur mit der leicht gekippten Normale
		if mit_n and arrays[Mesh.ARRAY_TEX_UV2] == null:
			var uv2 := PackedVector2Array()
			uv2.resize(punkte.size())
			for v in punkte.size():
				uv2[v] = Vector2(normalen[v].x, normalen[v].z) * 0.25 + Vector2(0.5, 0.5)
			arrays[Mesh.ARRAY_TEX_UV2] = uv2
		if mit_forge and forge_da:
			var aus: Array = ClassDB.class_call_static("ForgeFlaeche", "verschiebe", punkte, normalen, tangenten,
				PackedVector3Array(achsen), PackedFloat32Array(weiten), PackedVector3Array(vektoren), PackedFloat32Array(phasen))
			punkte = aus[0]
			normalen = aus[1]
			tangenten = aus[2]
		for v in (0 if mit_forge and forge_da else punkte.size()):
			var p := punkte[v]
			var d := Vector3.ZERO
			var jn := Vector3.ZERO     # Jᵀ n
			var jt := Vector3.ZERO     # J t
			var n := normalen[v] if mit_n else Vector3.ZERO
			var t := Vector3(tangenten[v * 4], tangenten[v * 4 + 1], tangenten[v * 4 + 2]) if mit_t else Vector3.ZERO
			for k in n_w:
				var winkel := vektoren[k].dot(p) + phasen[k]
				d += achsen[k] * (weiten[k] * sin(winkel))
				if mit_n or mit_t:
					var c := weiten[k] * cos(winkel)
					if mit_n:
						jn += vektoren[k] * (c * achsen[k].dot(n))
					if mit_t:
						jt += achsen[k] * (c * vektoren[k].dot(t))
			punkte[v] = p + d
			if mit_n:
				normalen[v] = (n - jn).normalized()
			if mit_t:
				var t2 := (t + jt).normalized()
				tangenten[v * 4] = t2.x
				tangenten[v * 4 + 1] = t2.y
				tangenten[v * 4 + 2] = t2.z
		arrays[Mesh.ARRAY_VERTEX] = punkte
		if mit_n:
			arrays[Mesh.ARRAY_NORMAL] = normalen
		if mit_t:
			arrays[Mesh.ARRAY_TANGENT] = tangenten
		neu.add_surface_from_arrays(mesh.surface_get_primitive_type(s), arrays, [], {},
			mesh.surface_get_format(s) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES if not s in fein else 0)
		neu.surface_set_material(s, mesh.surface_get_material(s))
		neu.surface_set_name(s, mesh.surface_get_name(s))
	return neu


## Größte Kantenlänge geteilter Flächen: Abweichung der Sehne vom Feld A·k²·l²/8 unter 1 mm
const FEIN_KANTE := 0.5


## Dreiecksliste (mit oder ohne Index) so teilen, dass keine Kante länger als max_kante ist: die längste Kante wird
## halbiert, bis alle passen. Ergebnis ohne Index; Punkte, Normalen und UV werden gemittelt, sonstige Kanäle fallen weg.
static func unterteile(arrays: Array, max_kante: float) -> Array:
	var p_in: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var n_in = arrays[Mesh.ARRAY_NORMAL]
	var uv_in = arrays[Mesh.ARRAY_TEX_UV]
	var idx = arrays[Mesh.ARRAY_INDEX]
	var mit_n: bool = n_in != null and (n_in as PackedVector3Array).size() == p_in.size()
	var mit_uv: bool = uv_in != null and (uv_in as PackedVector2Array).size() == p_in.size()
	var folge := PackedInt32Array(idx) if idx != null else PackedInt32Array(range(p_in.size()))
	var p_aus := PackedVector3Array()
	var n_aus := PackedVector3Array()
	var uv_aus := PackedVector2Array()
	var offen: Array = []   # je Dreieck drei Ecken als [Punkt, Normale, UV]
	for i in range(0, folge.size() - 2, 3):
		var ecken: Array = []
		for j in 3:
			var v := folge[i + j]
			ecken.append([p_in[v], n_in[v] if mit_n else Vector3.ZERO, uv_in[v] if mit_uv else Vector2.ZERO])
		offen.append(ecken)
	var m2 := max_kante * max_kante
	while not offen.is_empty():
		var d: Array = offen.pop_back()
		var laengste := -1
		var l2 := m2
		for j in 3:
			var l := (d[j][0] as Vector3).distance_squared_to(d[(j + 1) % 3][0])
			if l > l2:
				l2 = l
				laengste = j
		if laengste < 0:
			for e: Array in d:
				p_aus.append(e[0])
				n_aus.append(e[1])
				uv_aus.append(e[2])
			continue
		var a: Array = d[laengste]
		var b: Array = d[(laengste + 1) % 3]
		var c: Array = d[(laengste + 2) % 3]
		var m := [(a[0] + b[0]) * 0.5, ((a[1] + b[1]) * 0.5).normalized() if mit_n else Vector3.ZERO, (a[2] + b[2]) * 0.5]
		offen.append([a, m, c])   # Umlaufsinn bleibt
		offen.append([m, b, c])
	var aus: Array = []
	aus.resize(Mesh.ARRAY_MAX)
	aus[Mesh.ARRAY_VERTEX] = p_aus
	if mit_n:
		aus[Mesh.ARRAY_NORMAL] = n_aus
	if mit_uv:
		aus[Mesh.ARRAY_TEX_UV] = uv_aus
	return aus


## Satteldach: Punkte oberhalb von traufe sinken zur Mitte der Firstlänge hin (Parabel, an den Enden ±halbe_laenge
## null), am First um senkung, an der Traufe um 40 % davon. entlang_z: First entlang der lokalen z-Achse, sonst x.
static func durchbiegen(mesh: ArrayMesh, entlang_z: bool, halbe_laenge: float, traufe: float, first: float,
		senkung: float) -> ArrayMesh:
	if mesh == null or senkung <= 0.0 or halbe_laenge <= 0.0:
		return mesh
	var neu := ArrayMesh.new()
	var hoehe := maxf(first - traufe, 0.01)
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		var punkte: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normalen: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL] != null else PackedVector3Array()
		var mit_n := normalen.size() == punkte.size()
		for v in punkte.size():
			var p := punkte[v]
			if p.y <= traufe:
				continue
			var l := (p.z if entlang_z else p.x) / halbe_laenge
			var lc := clampf(l, -1.0, 1.0)
			var g := 0.4 + 0.6 * clampf((p.y - traufe) / hoehe, 0.0, 1.0)
			var bogen := 1.0 - lc * lc
			punkte[v].y = p.y - senkung * bogen * g
			if mit_n:
				# Ableitungen von dy nach l und y: die Normale kippt mit der Neigung der gebogenen Fläche
				var dl := (-senkung * g * (-2.0 * lc) / halbe_laenge) if absf(l) < 1.0 else 0.0
				var dy := -senkung * bogen * (0.6 / hoehe) if p.y < first else 0.0
				var n := normalen[v]
				# n' = (I - Jᵀ) n mit J = e_y ⊗ grad(dy)
				var grad := Vector3(0, dy, dl) if entlang_z else Vector3(dl, dy, 0)
				normalen[v] = (n - grad * n.y).normalized()
		arrays[Mesh.ARRAY_VERTEX] = punkte
		if mit_n:
			arrays[Mesh.ARRAY_NORMAL] = normalen
		neu.add_surface_from_arrays(mesh.surface_get_primitive_type(s), arrays, [], {},
			mesh.surface_get_format(s) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
		neu.surface_set_material(s, mesh.surface_get_material(s))
		neu.surface_set_name(s, mesh.surface_get_name(s))
	return neu
