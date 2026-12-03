// Haarkarten (Figurenbaukasten, Stufe 3): Strähnen aus dem Atlas (werkzeuge/haar_atlas.py), gefärbt mit der Haarfarbe.
// - Farbe: Grau des Atlas (je Haar etwas anders, zur Wurzel dunkler) mal Haarfarbe; die inneren Lagen dunkler (im
//   Schatten der äußeren, wie im Inneren echter Frisuren).
// - Deckung: weiche Kanten (Alpha zu Abdeckung), Spitzen laufen aus.
// - Licht: eigenes Haarlicht nach Kajiya-Kay mit zwei Glanzbändern wie bei echtem Haar (Marschner): ein helles,
//   zur Spitze verschobenes (Reflexion an der Oberfläche) und ein breiteres, in der Haarfarbe getöntes, zur Wurzel
//   verschobenes (Licht, das durch das Haar läuft), dieses je Haar gesprenkelt; dazu weich umlaufendes Streulicht.
//   Faserrichtung: Binormale (Tangenten aus den UV, Engine), je Haar leicht geneigt (Atlas); Stärke je Haar aus der
//   Helligkeit des Atlas, damit der Glanz in Fasern statt in Flächen liegt.
// - Bewegung (nah, physik = 1): Das Engine-Modul (HaarStraenge, Ziel-Material) rechnet die Leithaare mit Schwerkraft,
//   Trägheit, Wind und Zusammenstößen und gibt je Bild ihren Versatz gegen die Ruhelage (Weltraum) als leit_versatz;
//   jede Ecke folgt ihrem Leithaar an ihrer Stelle (Daten je Ecke in CUSTOM0: x Stelle 0 Wurzel … 1 Spitze,
//   y Nummer des Leithaars, z Lage 0 innen … 1 außen; Float, denn Eckfarben haben nur 8 Bit).
shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;

uniform sampler2D farbe_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D daten_tex : filter_linear_mipmap, repeat_disable;
uniform vec3 haarfarbe : source_color = vec3(0.24, 0.16, 0.1);
uniform float rauheit = 0.75;
uniform float glanz = 0.04;
uniform float anisotropie = 0.55;
uniform float schwelle = 0.35;
uniform float wurzel_dunkel = 0.78;
#include "res://szenen/figuren/haar_versatz.gdshaderinc"

varying flat float leithaar;
varying float lage;
void vertex() {
	VERTEX += haar_versatz(CUSTOM0, MODEL_MATRIX);
	leithaar = CUSTOM0.y;
	lage = CUSTOM0.z;
}

varying vec3 faser;        // Faserrichtung (Ansichtsraum, Wurzel → Spitze)
varying float streu;       // Zufall je Haar (Atlas) für Verschiebung und Sprenkel der Glanzbänder
varying float faser_hell;  // Helligkeit des Haars im Atlas (Glanz nur auf den Haaren, nicht flächig)

uniform float glanz_hell = 0.1;     // helles Glanzband (Oberfläche)
uniform float glanz_farbe = 0.5;     // getöntes Glanzband (durch das Haar)
uniform float schaerfe_hell = 260.0;
uniform float schaerfe_farbe = 60.0;
uniform float verschiebung = 0.12;

void fragment() {
	vec4 f = texture(farbe_tex, UV);
	vec4 d = texture(daten_tex, UV);
	// innere Lagen liegen im Schatten der äußeren (Lage 0 innen … 1 außen)
	float lage_schatten = mix(wurzel_dunkel, 1.0, lage);
	vec3 ton = haarfarbe * mix(0.85, 1.12, d.a);
	// Strähnen im Großen: jedes Leithaar mit seinen Karten etwas heller oder dunkler, leicht im Ton
	// verschoben; so zerfällt das Haar in Strähnen statt einer gleichmäßig gestrichenen Fläche
	float gruppe = fract(sin(floor(leithaar + 0.5) * 12.9898) * 43758.5453);
	ton *= mix(0.72, 1.18, gruppe) * vec3(1.0, mix(0.96, 1.03, gruppe), mix(0.92, 1.05, gruppe));
	ALBEDO = ton * f.r * lage_schatten;
	ALPHA = f.a;
	ALPHA_SCISSOR_THRESHOLD = schwelle;
	ALPHA_ANTIALIASING_EDGE = schwelle;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(farbe_tex, 0));
	ROUGHNESS = rauheit;
	SPECULAR = glanz;
	// Faser: Richtung von v (Binormale aus den Tangenten der Engine, weich je Ecke)
	vec3 b = normalize(BINORMAL);
	vec3 t = normalize(TANGENT);
	// je Haar geneigt (Atlas R: Wuchsrichtung in der Karte)
	faser = normalize(b + t * (d.r - 0.5) * 2.0);
	streu = d.a;
	faser_hell = f.r;
}

void light() {
	vec3 l = LIGHT;
	vec3 v = VIEW;
	vec3 n = NORMAL;
	float nl = dot(n, l);
	// Streulicht: weich um den Kopf herum (Haar ist durchscheinend, keine harte Schattengrenze)
	float diffus = clamp((nl + 0.45) / 1.45, 0.0, 1.0);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * diffus / PI;
	vec3 h = normalize(l + v);
	// zwei verschobene Fasern: zur Spitze (hell) und zur Wurzel (getönt)
	float s = (streu - 0.5) * 0.35;
	vec3 t1 = normalize(faser + n * (-verschiebung + s));
	vec3 t2 = normalize(faser + n * (verschiebung * 1.6 + s));
	float th1 = dot(t1, h);
	float th2 = dot(t2, h);
	float k1 = pow(sqrt(max(1.0 - th1 * th1, 0.0)), schaerfe_hell);
	float k2 = pow(sqrt(max(1.0 - th2 * th2, 0.0)), schaerfe_farbe);
	float sprenkel = smoothstep(0.25, 0.85, streu);
	float sichtbar = smoothstep(-0.2, 0.3, nl) * ATTENUATION * faser_hell * faser_hell;
	vec3 farbig = ALBEDO / max(max(ALBEDO.r, max(ALBEDO.g, ALBEDO.b)), 0.02);
	SPECULAR_LIGHT += LIGHT_COLOR * sichtbar * (glanz_hell * k1 + glanz_farbe * k2 * sprenkel * farbig * 0.6) / PI;
}
