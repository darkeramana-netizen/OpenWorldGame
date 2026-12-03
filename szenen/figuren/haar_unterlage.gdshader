// Haarunterlage (Figurenbaukasten, Stufe 3): die Haarform von MakeHuman unter den Haarkarten. Matt und dunkel in der
// Haarfarbe; die Strähnen der Textur nur, wo sie deckt: Am weichen Rand ist die Textur fast schwarz (ohne Farbe
// unter dem Alpha), dort sonst ein schwarzer Saum am Haaransatz (mittel = Helligkeit der Textur, ton = Helligkeit
// gegen das Haar). Die alte Haarform ohne Daten (CUSTOM0) bleibt still (physik 0).
// Sie wird um wenige Millimeter von der Kamera weg gezeichnet (zurueck): Die Formen von MakeHuman sind stellenweise
// dicker als der Abstand der Karten über ihrer Mitte und verdeckten sonst ganze Seiten der Karten (langes Haar).
shader_type spatial;
render_mode cull_disabled, skip_vertex_transform;

uniform sampler2D textur : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 haarfarbe : source_color = vec3(0.24, 0.16, 0.1);
uniform float schwelle = 0.2;
uniform float mittel = 0.45;
uniform float ton = 1.05;
uniform float zurueck = 0.005;
#include "res://szenen/figuren/haar_versatz.gdshaderinc"

varying float form_deckung;
void vertex() {
	// Deckung je Ecke (Daten z): aus, wo keine Karte darüber liegt (werkzeuge/haar_karten.py); ohne Daten voll
	form_deckung = CUSTOM0.w > 0.5 ? CUSTOM0.z : 1.0;
	VERTEX += haar_versatz(CUSTOM0, MODEL_MATRIX);    // (Haarform unter den Karten: bewegt sich mit ihnen)
	vec3 ansicht = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX = ansicht + normalize(ansicht) * zurueck;
	NORMAL = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec4 t = texture(textur, UV);
	// Helligkeit gegen das Mittel der Textur gestellt, erst bei voller Deckung
	float hell = dot(t.rgb, vec3(0.3, 0.5, 0.2)) / mittel;
	ALBEDO = haarfarbe * ton * mix(1.0, clamp(hell, 0.6, 1.3), smoothstep(0.35, 0.8, t.a));
	ALPHA = t.a * form_deckung;
	ALPHA_SCISSOR_THRESHOLD = schwelle;
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
}
