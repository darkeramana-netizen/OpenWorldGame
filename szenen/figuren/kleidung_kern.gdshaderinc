// Kleidung der Menschen aus dem Figurenbaukasten mit Gebrauchsspuren (Musterecke Menschen, 11.12.2026).
// Bildet das Kleidungsmaterial nach (persona_bau.gd kleidungs_material: Farbtextur × Farbe × Eckfarbe, Normalkarte,
// Rauheitskarte, Faserglanz am Umriss, Texturen in wahrer Größe) und legt darüber, was getragene Kleidung zeigt:
//   - Saum: Straßendreck und Spritzer unten am Rock, an Beinlingen und Schuhen; Stärke aus dem Alpha der Eckfarbe
//     (werkzeuge/mensch_bauen.py verschleiss: 1 am Boden, 0 ab Kniehöhe). So stimmt es auch am Stoff, den CLOTH in
//     Weltkoordinaten rechnet (die Eckfarben reisen mit, die Lage im Modell nicht).
//   - Flecken und ungleiche Färbung: aus der Eckfarbe (Stärke je Figur: flecken)
//   - ausgeblichen: wo die Sonne hinkommt (Flächen, die nach oben zeigen), heller und weniger bunt
//   - Leder: abgescheuerte, hellere Stellen
// Rauschen im UV (Kastenprojektion des Bauskripts, 3 Wiederholungen je Meter), damit es mit dem Stoff mitgeht.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 farbe : source_color = vec4(1.0);
uniform bool eckfarbe = false;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool mit_normal = false;
uniform float normal_staerke = 1.0;
uniform sampler2D rau_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool mit_rau = false;
uniform float rauheit = 0.9;
uniform float metall = 0.0;
uniform vec2 uv_skala = vec2(1.0);
uniform float faserglanz = 0.0;
uniform float faserglanz_ton = 0.7;
// Gebrauch je Figur (0–1)
uniform float dreck = 0.5;
uniform float flecken = 0.3;
uniform float verblichen = 0.3;
uniform float leder = 0.0;
uniform float saat = 0.0;

varying vec3 n_modell;

float _hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float _rauschen(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(_hash(i), _hash(i + vec2(1.0, 0.0)), f.x), mix(_hash(i + vec2(0.0, 1.0)), _hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Tupfen: je Zelle ein Punkt (Lage und Größe aus dem Hash), sichtbar mit Wahrscheinlichkeit dichte
float _tupfen(vec2 p, float dichte) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	float h = _hash(i + 0.37);
	if (h > dichte) {
		return 0.0;
	}
	vec2 mitte = vec2(0.3) + 0.4 * vec2(_hash(i + 11.3), _hash(i + 27.9));
	float r = 0.08 + 0.16 * _hash(i + 5.1);
	return smoothstep(r, r * 0.55, length(f - mitte));
}

float _fbm(vec2 p) {
	return _rauschen(p) * 0.55 + _rauschen(p * 2.03 + 17.0) * 0.3 + _rauschen(p * 4.1 + 41.0) * 0.15;
}

void vertex() {
	n_modell = NORMAL;
}

void fragment() {
	vec2 uv = UV * uv_skala;
	vec3 a = texture(albedo_tex, uv).rgb * farbe.rgb;
	float saum = 0.0;
	if (eckfarbe) {
		// Flecken und Färbung aus der Eckfarbe, je Figur stärker oder schwächer
		a *= mix(vec3(1.0), COLOR.rgb, 0.6 + 0.8 * flecken);
		saum = clamp(COLOR.a, 0.0, 1.0);
	}
	// Meter im Stoff (das UV hat 3 Wiederholungen je Meter), je Figur verschoben. Das UV springt an den Nähten der
	// Kastenprojektion: Große Flecken und ungleiche Färbung kommen daher aus der Eckfarbe (mensch_bauen.py
	// verschleiss, Rauschen im Raum); hier nur, was so klein ist, dass eine Naht nicht auffällt (11.12.2026: helle
	// Vierecke auf den Ärmeln).
	vec2 m = UV / 3.0 + vec2(saat * 7.31, saat * 3.17);
	// ausgeblichen, wo die Sonne hinkommt
	float hell = dot(a, vec3(0.3, 0.59, 0.11));
	float oben = smoothstep(0.1, 0.8, n_modell.y);
	a = mix(a, mix(vec3(hell), a, 0.55) * 1.18, oben * verblichen * (1.0 - leder) * 0.8);
	float f = 0.0;
	// Leder: abgescheuert (heller, matter)
	float scheuer = smoothstep(0.55, 0.8, _fbm(m * 9.0 + 2.0)) * leder;
	a = mix(a, a * 1.35 + vec3(0.02, 0.015, 0.01), scheuer * 0.6);
	// Saum: dünner Staubschleier von unten hinauf, darin einzelne Schlammspritzer, ganz unten ein dunkler Rand aus
	// nasser Erde (dort schleift der Stoff)
	float schleier = pow(saum, 1.6) * (0.6 + 0.8 * _fbm(m * 6.0 + 9.0)) * dreck;
	a = mix(a, a * vec3(0.68, 0.6, 0.5) + vec3(0.035, 0.028, 0.02), clamp(schleier, 0.0, 1.0) * 0.85);
	// Spritzer: runde Tupfen (je Zelle ein Punkt mit eigener Größe), unten dicht, nach oben selten
	float spritzer = max(_tupfen(m * 48.0, saum * 0.8 - 0.15), _tupfen(m * 105.0 + 3.7, saum * 0.9 - 0.1)) * dreck;
	float rand_erde = smoothstep(0.68, 0.9, saum + (_rauschen(m * 30.0) - 0.5) * 0.12) * dreck;
	float d = clamp(max(spritzer, rand_erde), 0.0, 1.0);
	a = mix(a, vec3(0.06, 0.045, 0.03), d * 0.85);
	ALBEDO = a;
	float r = rauheit;
	if (mit_rau) {
		r *= texture(rau_tex, uv).g;
	}
	ROUGHNESS = clamp(r + 0.12 * d + 0.1 * scheuer - 0.06 * f, 0.0, 1.0);
	METALLIC = metall;
	if (mit_normal) {
		NORMAL_MAP = texture(normal_tex, uv).rgb;
		NORMAL_MAP_DEPTH = normal_staerke;
	}
	if (faserglanz > 0.0) {
		RIM = faserglanz;
		RIM_TINT = faserglanz_ton;
	}
}
