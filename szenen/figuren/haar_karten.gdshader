// Haarkarten (Figurenbaukasten, Stufe 3): Strähnen aus dem Atlas (werkzeuge/haar_atlas.py), gefärbt mit der Haarfarbe.
// - Farbe: Grau des Atlas (je Haar etwas anders, zur Wurzel dunkler) mal Haarfarbe; die inneren Lagen dunkler (im
//   Schatten der äußeren, wie im Inneren echter Frisuren).
// - Deckung: weiche Kanten (Alpha zu Abdeckung), Spitzen laufen aus.
// - Glanz: anisotrop entlang der Fasern (Tangente aus den Karten, Richtung je Haar aus dem Atlas).
// - Bewegung (nah, physik = 1): Das Engine-Modul (HaarStraenge, Ziel-Material) rechnet die Leithaare mit Schwerkraft,
//   Trägheit, Wind und Zusammenstößen und gibt je Bild ihren Versatz gegen die Ruhelage (Weltraum) als leit_versatz;
//   jede Ecke folgt ihrem Leithaar (Farbe G × 1000) an ihrer Stelle (Farbe R, 0 Wurzel … 1 Spitze).
shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;

uniform sampler2D farbe_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D daten_tex : filter_linear_mipmap, repeat_disable;
uniform vec3 haarfarbe : source_color = vec3(0.24, 0.16, 0.1);
uniform float rauheit = 0.5;
uniform float glanz = 0.16;
uniform float anisotropie = 0.55;
uniform float schwelle = 0.35;
uniform float wurzel_dunkel = 0.78;
#include "res://szenen/figuren/haar_versatz.gdshaderinc"

void vertex() {
	VERTEX += haar_versatz(COLOR, MODEL_MATRIX);
}

void fragment() {
	vec4 f = texture(farbe_tex, UV);
	vec4 d = texture(daten_tex, UV);
	// innere Lagen liegen im Schatten der äußeren (Farbe B der Ecke: Lage 0 innen … 1 außen)
	float lage_schatten = mix(wurzel_dunkel, 1.0, COLOR.b);
	vec3 ton = haarfarbe * mix(0.85, 1.12, d.a);
	ALBEDO = ton * f.r * lage_schatten;
	ALPHA = f.a;
	ALPHA_SCISSOR_THRESHOLD = schwelle;
	ALPHA_ANTIALIASING_EDGE = schwelle;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(farbe_tex, 0));
	ROUGHNESS = rauheit;
	SPECULAR = glanz;
	// Glanz entlang der Fasern: die Strähne läuft in v (Binormale), je Haar etwas geneigt
	ANISOTROPY = anisotropie;
	ANISOTROPY_FLOW = normalize(vec2((d.r - 0.5) * 2.0, 1.0));
}
