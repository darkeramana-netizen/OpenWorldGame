// Bartschatten (Figurenbaukasten): dünne Schicht über der Haut der Bartfläche, Deckung aus dem Alpha der Eckfarbe
// (Bartmaske, weich zum Rand). Zur Kamera hin um wenige Millimeter versetzt gezeichnet, damit die Haut sie nicht
// stellenweise verdeckt (die Schicht liegt nur 0,4 mm über der Haut; ohne Versatz zerfiel sie in Dreiecksflecken).
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, skip_vertex_transform, specular_schlick_ggx;

uniform vec3 ton : source_color = vec3(0.18, 0.12, 0.07);
uniform float staerke = 0.95;
uniform float versatz = 0.002;

void vertex() {
	vec3 ansicht = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX = ansicht - normalize(ansicht) * versatz;
	NORMAL = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	ALBEDO = ton;
	ALPHA = COLOR.a * staerke;
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
}
