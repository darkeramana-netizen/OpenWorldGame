class_name Bewegungsprofil
## Bewegungsprofil einer Person (PERSONA Stufe 1): wie jemand steht, das Gewicht verlagert und den Fuß umsetzt. Fest
## aus Name, Alter, Geschlecht, Körperbau und Beruf, damit keine zwei Leute gleich stehen und dieselbe Person immer
## gleich. Die Werte unter "stand" gehen an PulseStand (Engine-Modul PULSE, src/pulse/stand.h, StandProfil); die
## übrigen steuern die Entscheidung in figur.gd (_stand_steuern): wie oft das Gewicht wechselt, welches Bein lieber
## trägt, wohin der Spielbeinfuß gestellt wird.
##
## Maßstab (docs/00-vision.md): Entspanntes Stehen nach der Anatomie, Becken über dem Standbein etwa 5–9° gekippt,
## die Lendenwirbel gleichen aus, die Schulterlinie steht gegen das Becken; ältere Leute verlagern weniger und
## langsamer, stehen mit mehr gebeugten Knien und wechseln öfter (die Beine ermüden); kräftige, junge Leute stehen
## lockerer und kippen mehr. Frauen kippen das Becken im Mittel etwas stärker (breiteres Becken).

## Armhaltung der Stehfamilien: frei hängende Arme folgen dem Lot (1), gehaltene Arme (auf dem Rücken, verschränkt,
## in die Hüften, gefaltet) bleiben, wie die Aufnahme sie hält (0), und bekommen keine Zugaben.
const ARME_FREI := {"locker": true, "alt": true, "muede": true, "fest": true}


## Profil einer Person. makro: Regler wie persona_werte (alter, geschlecht 0 Frau … 1 Mann, gewicht, muskeln); fehlt
## ein Wert, gilt das Mittel.
static func fuer(name: String, makro: Dictionary, beruf: String) -> Dictionary:
	var z := RandomNumberGenerator.new()
	z.seed = hash(name + "bewegung")
	var alter := float(makro.get("alter", 38.0))
	var frau := float(makro.get("geschlecht", 1.0)) < 0.5
	var gewicht := float(makro.get("gewicht", 0.5))
	var muskeln := float(makro.get("muskeln", 0.5))
	# 0 bis 1: wie weit das Alter die Bewegung einschränkt (ab 45 merklich, mit 72 deutlich)
	var alt := clampf((alter - 45.0) / 27.0, 0.0, 1.0)
	var kind := beruf == "kind"
	# Lockerheit: wie sehr jemand "hängen lässt" (Wachen stehen straffer, Knechte und Mägde lockerer)
	var locker := z.randf_range(-1.0, 1.0)
	if beruf in ["wache", "ritter", "zeugwart"]:
		locker -= 0.6
	elif beruf in ["knecht", "stallknecht", "pferdeknecht", "bauer", "fuhrmann", "magd", "fischer"]:
		locker += 0.3
	locker = clampf(locker, -1.0, 1.0)

	var stand := {}
	stand["kipp"] = clampf(0.10 + 0.025 * locker + (0.02 if frau else 0.0) - 0.035 * alt + z.randfn(0.0, 0.01),
		0.05, 0.16)
	stand["dreh"] = clampf(0.07 + 0.02 * locker + z.randfn(0.0, 0.012), 0.03, 0.11)
	stand["gegen"] = clampf(0.5 + z.randfn(0.0, 0.1) - 0.1 * alt, 0.3, 0.75)
	stand["gegen_dreh"] = clampf(0.5 + z.randfn(0.0, 0.1), 0.3, 0.7)
	stand["verlagern"] = clampf(0.9 - 0.25 * alt + 0.05 * locker, 0.6, 1.0)
	stand["ein"] = z.randf_range(0.025, 0.045) - 0.01 * gewicht
	stand["knie"] = clampf(0.035 + 0.035 * alt + z.randfn(0.0, 0.008), 0.02, 0.08)
	stand["hals"] = z.randf_range(0.3, 0.5)
	stand["ferse_max"] = 0.05 - 0.015 * alt
	# Arme: Der Arm auf der Seite des Standbeins hängt etwas zurück, der andere schwingt leicht vor und beugt den
	# Ellbogen (die Schulterlinie dreht gegen das Becken).
	stand["arm_vor_stand"] = -z.randf_range(0.02, 0.07)
	stand["arm_vor_spiel"] = z.randf_range(0.04, 0.1)
	stand["ellbogen_stand"] = z.randf_range(0.0, 0.06)
	stand["ellbogen_spiel"] = z.randf_range(0.08, 0.2)
	stand["finger"] = z.randf_range(0.8, 1.25)
	stand["finger_unterschied"] = z.randf_range(0.1, 0.3)
	stand["schritt_dauer"] = z.randf_range(0.42, 0.58) + 0.2 * alt + 0.05 * gewicht - (0.08 if kind else 0.0)
	stand["schritt_hoehe"] = z.randf_range(0.025, 0.045) - 0.01 * alt
	stand["verlagern_zeit"] = z.randf_range(0.18, 0.28) + 0.1 * alt

	var p := {"stand": stand}
	# Wechsel: Wie lange jemand auf einem Bein bleibt. Kinder zappeln, Alte wechseln öfter, Wachen halten aus.
	var dauer := z.randf_range(14.0, 34.0) * (1.0 - 0.35 * alt) * (0.4 if kind else 1.0)
	if beruf in ["wache", "ritter"]:
		dauer *= 1.4
	p["wechsel_min"] = dauer * 0.5
	p["wechsel_max"] = dauer * 1.6
	# Anteil der Wechsel, nach denen die Person kurz auf beiden Beinen steht
	p["beide_anteil"] = z.randf_range(0.1, 0.25) + 0.1 * alt
	# Lieblingsbein (+1 links, −1 rechts; die meisten Leute stehen lieber auf einem Bein) und wie stark
	p["lieblingsbein"] = 1 if z.randf() < 0.45 else -1
	p["lieblings_anteil"] = z.randf_range(0.5, 0.75)
	# Spielbeinfuß: nach vorn gestellt (Meter), auswärts gedreht (rad); mit dem Anteil seit_anteil zur Seite
	p["vor"] = [z.randf_range(0.04, 0.08), z.randf_range(0.1, 0.17) - 0.04 * alt]
	p["aus"] = [0.0, z.randf_range(0.02, 0.05)]
	p["dreh"] = [z.randf_range(0.08, 0.15), z.randf_range(0.2, 0.32)]
	p["seit_anteil"] = z.randf_range(0.1, 0.35)
	p["seit"] = [z.randf_range(0.06, 0.09), z.randf_range(0.1, 0.15)]

	# Gang (PERSONA Stufe 3, PulseGangbild): Armschwung je Seite (die meisten schwingen einen Arm etwas mehr), Drehen
	# des Rumpfs, Beckenbewegung (Frauen etwas mehr), Schrittlänge, Haltung. Alte gehen vorgeneigt mit kurzen
	# Schritten, wenig Armschwung, etwas breitbeiniger und auswärts; Schwere breitbeinig mit abgespreizten Armen.
	var z2 := RandomNumberGenerator.new()
	z2.seed = hash(name + "gang")
	var arm := z2.randf_range(0.75, 1.3) - 0.35 * alt + 0.1 * locker
	var ungleich := z2.randf_range(-0.15, 0.15)
	var gang := {}
	gang["arm_l"] = clampf(arm + ungleich, 0.35, 1.5)
	gang["arm_r"] = clampf(arm - ungleich, 0.35, 1.5)
	gang["rumpf"] = clampf(z2.randf_range(0.8, 1.2) - 0.2 * alt, 0.5, 1.3)
	gang["becken"] = clampf(z2.randf_range(0.8, 1.2) + (0.12 if frau else 0.0) - 0.15 * alt, 0.5, 1.4)
	gang["schritt"] = clampf(z2.randf_range(0.93, 1.06) - 0.12 * alt, 0.8, 1.08)
	gang["rumpf_vor"] = z2.randf_range(0.0, 0.04) + 0.13 * alt
	gang["kopf"] = z2.randf_range(-0.03, 0.05) + 0.05 * alt
	gang["schultern"] = z2.randf_range(-0.03, 0.05) + 0.03 * maxf(locker, 0.0)
	gang["arm_ab"] = z2.randf_range(0.0, 0.04) + 0.05 * gewicht + 0.02 * muskeln
	gang["ellbogen"] = z2.randf_range(0.0, 0.2) + 0.08 * alt
	gang["spur"] = z2.randf_range(0.0, 0.02) + 0.03 * gewicht + 0.02 * alt - (0.01 if frau else 0.0)
	gang["zehen"] = z2.randf_range(0.02, 0.12) + (0.03 if not frau else 0.0) + 0.05 * alt
	p["gang"] = gang
	# eigenes Gehtempo (Faktor auf das Tempo, das der Tagesablauf vorgibt)
	p["tempo"] = clampf(z2.randfn(1.0, 0.06) - 0.2 * alt + (0.05 if kind else 0.0), 0.72, 1.15)
	p["gewicht"] = gewicht
	return p


## Werte für PulseGangbild je Gangfamilie: Wer die Hände hält (auf dem Rücken, verschränkt, gefaltet), schwingt die
## Arme nicht; Müde lassen Kopf und Arme hängen und gehen kürzer.
static func gang_werte(profil: Dictionary, familie: String, arme_frei: bool) -> Dictionary:
	var g: Dictionary = profil["gang"].duplicate()
	if familie == "muede":
		g["kopf"] = float(g["kopf"]) + 0.08
		g["rumpf_vor"] = float(g["rumpf_vor"]) + 0.04
		g["schritt"] = float(g["schritt"]) - 0.05
		g["arm_l"] = float(g["arm_l"]) * 0.7
		g["arm_r"] = float(g["arm_r"]) * 0.7
		g["schultern"] = float(g["schultern"]) + 0.05
	if not arme_frei:
		for k in ["arm_l", "arm_r"]:
			g[k] = 1.0
		for k in ["arm_ab", "ellbogen", "schultern"]:
			g[k] = 0.0
	return g


## Gehtempo der Person als Faktor (Müde langsamer)
static func tempo(profil: Dictionary, familie: String) -> float:
	return float(profil["tempo"]) - (0.08 if familie == "muede" else 0.0)


## Werte für PulseStand je Zustand der Arme: frei hängende Arme folgen dem Lot und bekommen die Zugaben, gehaltene
## Arme (Familie mit gehaltenen Armen, Fackel, Schwert, Tragen, Reden mit Gesten) bleiben, wie die Animation sie hält.
static func stand_werte(profil: Dictionary, arme_frei: bool) -> Dictionary:
	var s: Dictionary = profil["stand"].duplicate()
	if not arme_frei:
		s["arme_lot"] = 0.0
		for k in ["arm_vor_stand", "arm_vor_spiel", "ellbogen_stand", "ellbogen_spiel"]:
			s[k] = 0.0
	else:
		s["arme_lot"] = 1.0
	return s


## Platz des Spielbeinfußes für den nächsten Wechsel: [vor, aus, dreh]
static func platz(profil: Dictionary, z: RandomNumberGenerator) -> Array:
	var d: Array = profil["dreh"]
	if z.randf() < float(profil["seit_anteil"]):
		var s: Array = profil["seit"]
		return [z.randf_range(0.0, 0.03), z.randf_range(s[0], s[1]), z.randf_range(d[0], d[1])]
	var v: Array = profil["vor"]
	var a: Array = profil["aus"]
	return [z.randf_range(v[0], v[1]), z.randf_range(a[0], a[1]), z.randf_range(d[0], d[1])]
