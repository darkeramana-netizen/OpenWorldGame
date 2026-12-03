// Haarkarten (Figurenbaukasten, Stufe 3): Strähnen aus dem Atlas (werkzeuge/haar_atlas.py), gefärbt mit der Haarfarbe.
// - Farbe: Grau des Atlas (je Haar etwas anders, zur Wurzel dunkler) mal Haarfarbe; zur Kopfhaut hin (Farbe R der
//   Ecke: Stelle auf dem Leithaar) zusätzlich dunkler, wie im Inneren echter Frisuren.
// - Deckung: weiche Kanten (Alpha zu Abdeckung), Spitzen laufen aus.
// - Glanz: anisotrop entlang der Fasern (Tangente aus den Karten, Richtung je Haar aus dem Atlas).
shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;

uniform sampler2D farbe_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D daten_tex : filter_linear_mipmap, repeat_disable;
uniform vec3 haarfarbe : source_color = vec3(0.24, 0.16, 0.1);
uniform float rauheit = 0.5;
uniform float glanz = 0.22;
uniform float anisotropie = 0.75;
uniform float schwelle = 0.35;
uniform float wurzel_dunkel = 0.72;

void fragment() {
	vec4 f = texture(farbe_tex, UV);
	vec4 d = texture(daten_tex, UV);
	float an_der_haut = 1.0 - smoothstep(0.0, 0.35, COLOR.r);       // nah an der Kopfhaut: im Schatten der Frisur
	vec3 ton = haarfarbe * mix(0.8, 1.18, d.a);
	ALBEDO = ton * f.r * mix(1.0, wurzel_dunkel, an_der_haut);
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
