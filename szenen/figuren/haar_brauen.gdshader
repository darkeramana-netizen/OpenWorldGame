// Brauen (Figurenbaukasten): Textur von MakeHuman (fast schwarz), in der Haarfarbe gefärbt; weich überblendet statt
// harter Alpha-Kante (feine Haare zerfielen sonst in einzelne dunkle Pünktchen).
shader_type spatial;
render_mode cull_disabled, depth_draw_never;

uniform sampler2D textur : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 haarfarbe : source_color = vec3(0.24, 0.16, 0.1);
uniform float mittel = 0.045;
uniform float ton = 0.55;

void fragment() {
	vec4 t = texture(textur, UV);
	float hell = dot(t.rgb, vec3(0.3, 0.5, 0.2)) / mittel;
	ALBEDO = haarfarbe * ton * clamp(hell, 0.6, 1.3);
	ALPHA = clamp(t.a * 1.6, 0.0, 1.0);
	ROUGHNESS = 0.9;
	SPECULAR = 0.2;
}
