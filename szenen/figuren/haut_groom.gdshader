// Haut mit Kopfhaut und Bart aus dem Groom (PERSONA Haar K5, Bart B2; docs/persona-groom.md).
// Bildet das Hautmaterial (persona_bau.gd haut_material: Albedo, Rauheit 0,65, Subsurface Scattering im Hautmodus
// 0,35) genau nach und mischt zwei Masken im UV der Haut ein, je in ihrer Farbe (wie das Detail von
// StandardMaterial3D im Modus MIX, das nur eine Maske kennt):
//   kopfhaut_maske  Wurzeln und Flaum der Groom-Frisur (K5), Farbe = Haarfarbe × kopfhaut_ton
//   bart_maske      Stoppeln und Kurzbart (B2): Schäfte auf der Haut und unter ihr, Farbe = Bartfarbe
// Keine Schicht über der Haut, keine Versätze.
shader_type spatial;
render_mode sss_mode_skin;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float rauheit = 0.65;
uniform float sss_staerke = 0.35;
uniform sampler2D kopfhaut_maske : hint_default_black, filter_linear_mipmap;
uniform vec3 kopfhaut_farbe : source_color = vec3(0.0);
uniform sampler2D bart_maske : hint_default_black, filter_linear_mipmap;
uniform vec3 bart_farbe : source_color = vec3(0.0);

void fragment() {
	vec3 a = texture(albedo_tex, UV).rgb;
	float kh = texture(kopfhaut_maske, UV).r;
	float bm = texture(bart_maske, UV).r;
	a = mix(a, kopfhaut_farbe, kh);
	a = mix(a, bart_farbe, bm);
	ALBEDO = a;
	ROUGHNESS = rauheit;
	// Haar streut das Licht nicht wie Haut: Wo die Masken Haar zeigen, weniger Subsurface Scattering (sonst verwischt
	// die Streuung im Bild das Licht der Haut über die feinen Haare, und der Bart wirkt hautfarben)
	SSS_STRENGTH = sss_staerke * (1.0 - kh) * (1.0 - bm);
}
