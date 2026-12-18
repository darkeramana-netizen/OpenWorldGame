shader_type spatial;
render_mode cull_disabled;
// Fell der Tiere (Musterecke Stufe 4, 11.12.2026). Bildet das Material der Modelle nach (Farbtextur, Normalkarte,
// Rauheit) und legt darüber, was echtes Fell im Hof zeigt:
//   - matt: Fell streut das Licht, kein Speckglanz (manche Modelle kamen metallisch oder glatt); weicher Schimmer am
//     Umriss, wo das Licht durch die Haarspitzen fällt
//   - Farbe: die Tönung der Art (tier.gd), etwas weniger bunt als die Vorlage; jedes Tier ein wenig anders
//   - Zeichnung: Rücken dunkler, Bauch heller (Gegenschattierung), bei Pferd und Esel dunklere Beine; weiße Fesseln
//     je Bein nach Zufall (Pferde)
//   - Dreck: Hufe und Fesseln schlammig, Spritzer am Bauch, Staub auf dem Rücken
//   - Haar: feiner Strich aus dem Hochpass der Farbtextur als Relief (wie die Haut der Menschen)
// Höhe und Seiten im Raum des Tiers (Füße bei 0, Kopf nach -z): je Netz eine feste Abbildung (instance uniform
// raum_x, raum_y, raum_z, Zeilen von Tier⁻¹ · Netz), Höhe des Tiers in hoehe.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool mit_normal = false;
uniform sampler2D rau_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool mit_rau = false;
uniform vec3 farbe = vec3(1.0);
uniform float saettigung = 0.8;
uniform float rauheit = 0.85;
uniform float rueck_dunkel = 0.15;
uniform float bauch_hell = 0.12;
uniform float beine_dunkel = 0.0;
uniform float dreck = 0.5;
uniform float relief = 1.0;
uniform float schimmer = 0.35;
// Wolle (Schaf, 18.12.2026): Kontrast zum örtlichen Mittel der Farbtextur (1 = Vorlage; harte dunkle Rillen zwischen
// den Locken wirkten wie zerknittertes Papier), Stärke der Normalkarte, Durchlicht durch die Faserspitzen
uniform float kontrast = 1.0;
uniform float normal_tiefe = 0.8;
uniform float durchlicht = 0.15;

instance uniform vec4 raum_x = vec4(1.0, 0.0, 0.0, 0.0);
instance uniform vec4 raum_y = vec4(0.0, 1.0, 0.0, 0.0);
instance uniform vec4 raum_z = vec4(0.0, 0.0, 1.0, 0.0);
instance uniform float hoehe = 1.0;
instance uniform float saat = 0.0;
instance uniform vec4 socken = vec4(0.0);   // weiß je Bein: vorn links, vorn rechts, hinten links, hinten rechts

varying vec3 p_tier;
varying vec3 n_tier;

float _hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float _rauschen(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(_hash(i), _hash(i + vec2(1.0, 0.0)), f.x), mix(_hash(i + vec2(0.0, 1.0)), _hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float _lum(vec3 c) {
	return dot(c, vec3(0.3, 0.59, 0.11));
}

void vertex() {
	p_tier = vec3(dot(raum_x.xyz, VERTEX) + raum_x.w, dot(raum_y.xyz, VERTEX) + raum_y.w, dot(raum_z.xyz, VERTEX) + raum_z.w);
	n_tier = normalize(vec3(dot(raum_x.xyz, NORMAL), dot(raum_y.xyz, NORMAL), dot(raum_z.xyz, NORMAL)));
}

void fragment() {
	vec4 t = texture(albedo_tex, UV);
	vec3 a = mix(texture(albedo_tex, UV, 4.0).rgb, t.rgb, kontrast);
	// Tönung der Art, dann weniger bunt; jedes Tier etwas heller oder dunkler, wärmer oder kühler
	a *= farbe;
	a = mix(vec3(_lum(a)), a, saettigung);
	float ich = fract(saat * 13.7);
	a *= (0.9 + 0.2 * ich) * vec3(1.0 + 0.04 * (fract(saat * 7.3) - 0.5), 1.0, 1.0 - 0.05 * (fract(saat * 7.3) - 0.5));
	float h = clamp(p_tier.y / max(hoehe, 0.1), 0.0, 1.2);
	// Gegenschattierung: Rücken (Normale nach oben) dunkler, Bauch (nach unten) heller
	float rueck = smoothstep(0.2, 0.9, n_tier.y) * smoothstep(0.45, 0.7, h);
	float bauch = smoothstep(0.2, 0.8, -n_tier.y);
	a *= 1.0 - rueck_dunkel * rueck;
	a = mix(a, a * 1.25 + vec3(0.03, 0.025, 0.02), bauch_hell * bauch);
	// dunkle Beine (Pferd, Esel): unter dem Bauch zu den Hufen hin
	float bein = smoothstep(0.42, 0.18, h);
	a *= 1.0 - beine_dunkel * bein;
	// weiße Fesseln: je Bein (Seite aus x, vorn oder hinten aus z) bis etwa 15 % der Höhe, oben weich ausfransend
	int nr = (p_tier.z < 0.0 ? 0 : 2) + (p_tier.x < 0.0 ? 0 : 1);
	float weiss = socken[nr] * smoothstep(0.15 + 0.03 * _rauschen(UV * 60.0), 0.11, h) * step(0.035, h);
	a = mix(a, vec3(0.78, 0.75, 0.7), weiss);
	// Haarstrich: Hochpass der Helligkeit als Relief (Ableitungen im Bild), fern ausgeblendet
	// (mit der Mip-Stufe des Bildpunkts: fest Stufe 0 flimmerte in der Ferne, Rückmeldung 11.12.2026 am Schaf)
	float fein = _lum(texture(albedo_tex, UV).rgb) - _lum(texture(albedo_tex, UV, 3.0).rgb);
	float abst = length(VERTEX);
	float rel = relief * (1.0 - smoothstep(3.0, 12.0, abst));
	vec3 dpdx = dFdx(VERTEX), dpdy = dFdy(VERTEX);
	float dhx = dFdx(fein) * 0.006 * rel, dhy = dFdy(fein) * 0.006 * rel;
	vec3 r1 = cross(dpdy, NORMAL), r2 = cross(NORMAL, dpdx);
	float det = dot(dpdx, r1);
	vec3 n_neu = NORMAL;
	if (abs(det) > 1e-12) {
		n_neu = normalize(abs(det) * NORMAL - sign(det) * (dhx * r1 + dhy * r2));
	}
	// Dreck: Hufe und Fesseln schlammig, darüber Spritzer bis zum Bauch, Staub auf dem Rücken
	float schlamm = smoothstep(0.16, 0.03, h + (_rauschen(UV * 40.0 + saat) - 0.5) * 0.05) * dreck;
	// Spritzer: weiche Kante über die Bildpunktbreite, ausgeblendet, wo sie kleiner als ein Bildpunkt würden
	float sp_r = _rauschen(UV * 140.0 + saat * 3.0);
	float sp_b = max(fwidth(sp_r), 1e-4);
	float sp_fern = 1.0 - smoothstep(0.25, 0.6, length(fwidth(UV * 140.0)));
	float spritz = smoothstep(0.72 - sp_b, 0.72 + sp_b, sp_r) * sp_fern * smoothstep(0.5, 0.15, h) * dreck * 0.8;
	float staub = rueck * dreck * 0.25 * _rauschen(UV * 9.0 + saat);
	a = mix(a, a * vec3(0.95, 0.9, 0.82) + vec3(0.05, 0.045, 0.035), staub);
	float d = clamp(max(schlamm * (1.0 - weiss * 0.4), spritz), 0.0, 1.0);
	a = mix(a, vec3(0.085, 0.065, 0.045), d * 0.8);
	ALBEDO = a;
	float r = rauheit;
	if (mit_rau) {
		r = mix(r, r * texture(rau_tex, UV).g, 0.3);
	}
	ROUGHNESS = clamp(max(r, 0.62) + 0.1 * d, 0.0, 1.0);
	METALLIC = 0.0;
	SPECULAR = 0.3;
	NORMAL = n_neu;
	if (mit_normal) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
		NORMAL_MAP_DEPTH = normal_tiefe;
	}
	RIM = schimmer;
	RIM_TINT = 0.6;
	BACKLIGHT = a * durchlicht;
}
