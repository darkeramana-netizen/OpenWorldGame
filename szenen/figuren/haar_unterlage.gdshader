// Haarunterlage (Figurenbaukasten, Stufe 3): die Haarform von MakeHuman unter den Haarkarten. Matt und dunkel in der
// Haarfarbe; die Strähnen der Textur nur, wo sie deckt: Am weichen Rand ist die Textur fast schwarz (ohne Farbe
// unter dem Alpha), dort sonst ein schwarzer Saum am Haaransatz. Auch für die Brauen (fast schwarze Textur, in der
// Haarfarbe gefärbt: mittel = Helligkeit der Textur, ton = Helligkeit gegen das Haar). Brauen und die alte Haarform
// haben keine Eckfarbe (COLOR weiß, physik 0): sie bleiben still.
shader_type spatial;
render_mode cull_disabled;

uniform sampler2D textur : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 haarfarbe : source_color = vec3(0.24, 0.16, 0.1);
uniform float schwelle = 0.2;
uniform float mittel = 0.45;
uniform float ton = 0.88;
#include "res://szenen/figuren/haar_versatz.gdshaderinc"

void vertex() {
	VERTEX += haar_versatz(COLOR, MODEL_MATRIX);    // (Haarform unter den Karten: bewegt sich mit ihnen)
}

void fragment() {
	vec4 t = texture(textur, UV);
	// Helligkeit gegen das Mittel der Textur gestellt, erst bei voller Deckung
	float hell = dot(t.rgb, vec3(0.3, 0.5, 0.2)) / mittel;
	ALBEDO = haarfarbe * ton * mix(1.0, clamp(hell, 0.6, 1.3), smoothstep(0.35, 0.8, t.a));
	ALPHA = t.a;
	ALPHA_SCISSOR_THRESHOLD = schwelle;
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
}
