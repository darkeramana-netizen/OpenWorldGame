shader_type spatial;
// Dächer (Ziegel, Schiefer): Nachbau des bisherigen StandardMaterial3D (Welt-Triplanar, Schärfe 4, Normal- und
// Rauheitskarte; für die Dächer des Burgbaus mit UV-Koordinaten und tiefer Parallaxe wie Godots heightmap_deep_parallax)
// mit Folgen des Wetters aus EDEN (autoload/eden.gd): Regen macht die Deckung dunkel und glänzend,
// Schnee bleibt auf flacheren Dachflächen liegen (auf steilen nur in Flecken), nicht unter höheren Dächern
// (Dachkarte, szenen/eden/eden_dachkarte.gd).
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D farbe : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rauheit_tex : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normalen : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float rauheit = 1.0;
uniform float specular = 0.5;
uniform float normal_staerke = 1.0;
uniform vec3 uv_massstab = vec3(0.5);
uniform float schaerfe = 4.0;
// false: UV-Koordinaten der Fläche (Burgbau, Flächen mit _uv) statt Welt-Triplanar
uniform bool welt_dreifach = true;
// Tiefe Parallaxe (nur mit UV): Höhenkarte, Stärke wie heightmap_scale, Schichten
uniform bool mit_hoehe = false;
uniform sampler2D hoehe_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float hoehe_staerke = 2.0;
uniform int schichten_min = 6;
uniform int schichten_max = 16;
// Wie steil ein Dach sein darf, damit Schnee noch ganz liegen bleibt (Normale nach oben, 1 flach)
uniform float schnee_ab = 0.55;

global uniform float eden_naesse;
global uniform float eden_schnee;
#include "res://szenen/eden/eden_dach.gdshaderinc"

varying vec3 tri_gewicht;
varying vec3 tri_pos;
varying vec3 welt_pos;
varying vec3 welt_normale;
// Abwandlung je Haus (stadthaeuser.gd, INSTANCE_CUSTOM: r Helligkeit -1..1, b Flechten 0..1); ohne MultiMesh 0
varying vec4 haus;

void vertex() {
	if (welt_dreifach) {   // mit UV bleiben die Tangenten des Meshes
		TANGENT = vec3(0.0, 0.0, -1.0) * abs(NORMAL.x);
		TANGENT += vec3(1.0, 0.0, 0.0) * abs(NORMAL.y);
		TANGENT += vec3(1.0, 0.0, 0.0) * abs(NORMAL.z);
		TANGENT = normalize(TANGENT);
		BINORMAL = vec3(0.0, 1.0, 0.0) * abs(NORMAL.x);
		BINORMAL += vec3(0.0, 0.0, -1.0) * abs(NORMAL.y);
		BINORMAL += vec3(0.0, 1.0, 0.0) * abs(NORMAL.z);
		BINORMAL = normalize(BINORMAL);
	}
	welt_normale = normalize(mat3(MODEL_MATRIX) * NORMAL);
	haus = INSTANCE_CUSTOM;
	tri_gewicht = pow(abs(welt_normale), vec3(schaerfe));
	tri_gewicht /= dot(tri_gewicht, vec3(1.0));
	welt_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	tri_pos = welt_pos * uv_massstab * vec3(1.0, -1.0, 1.0);
}

vec4 dreifach(sampler2D s, vec3 g, vec3 p) {
	vec4 a = vec4(0.0);
	a += texture(s, p.xy) * g.z;
	a += texture(s, p.xz) * g.y;
	a += texture(s, p.zy * vec2(-1.0, 1.0)) * g.x;
	return a;
}

float zufall(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

float rauschen(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(zufall(i), zufall(i + vec2(1, 0)), u.x), mix(zufall(i + vec2(0, 1)), zufall(i + vec2(1, 1)), u.x), u.y);
}

void fragment() {
	vec3 alb;
	float rau;
	vec3 nk;
	if (welt_dreifach) {
		alb = albedo.rgb * dreifach(farbe, tri_gewicht, tri_pos).rgb;
		rau = dreifach(rauheit_tex, tri_gewicht, tri_pos).r * rauheit;
		nk = dreifach(normalen, tri_gewicht, tri_pos).rgb;
	} else {
		vec2 uv = UV * uv_massstab.xy;
		if (mit_hoehe) {
			// wie Godots tiefe Parallaxe (BaseMaterial3D, heightmap_deep_parallax)
			vec3 blick = normalize(normalize(-VERTEX + EYE_OFFSET) * mat3(TANGENT, -BINORMAL, NORMAL));
			float n_schichten = mix(float(schichten_max), float(schichten_min), abs(dot(vec3(0.0, 0.0, 1.0), blick)));
			float schicht = 1.0 / n_schichten;
			vec2 schritt = blick.xy * hoehe_staerke * 0.01 / n_schichten;
			vec2 ofs = uv;
			float tiefe_h = 1.0 - texture(hoehe_tex, ofs).r;
			float jetzt = 0.0;
			for (int i = 0; i < 64 && jetzt < tiefe_h; i++) {
				ofs -= schritt;
				tiefe_h = 1.0 - texture(hoehe_tex, ofs).r;
				jetzt += schicht;
			}
			vec2 vorher = ofs + schritt;
			float danach = tiefe_h - jetzt;
			float davor = (1.0 - texture(hoehe_tex, vorher).r) - jetzt + schicht;
			uv = mix(ofs, vorher, danach / (danach - davor));
		}
		alb = albedo.rgb * texture(farbe, uv).rgb;
		rau = texture(rauheit_tex, uv).r * rauheit;
		nk = texture(normalen, uv).rgb;
	}
	// je Haus etwas heller oder dunkler, ältere Dächer mit grauen Flechten in Flecken
	alb *= 1.0 + haus.r * 0.07;
	float flechten = haus.b * smoothstep(0.45, 0.8, rauschen(welt_pos.xz * 0.7 + welt_pos.y * 0.5));
	alb = mix(alb, vec3(dot(alb, vec3(0.3, 0.55, 0.15))) * vec3(0.95, 1.0, 0.9), flechten * 0.45);
	float tiefe = normal_staerke;
	if (eden_naesse > 0.001 || eden_schnee > 0.001) {
		float frei = eden_frei(welt_pos);
		float oben = normalize(welt_normale).y;
		// auf steileren Dächern rutscht Schnee ab: dort nur in Flecken, in den Fugen zuerst
		float flecken = rauschen(welt_pos.xz * 0.6) * 0.6 + rauschen(welt_pos.xz * 2.3) * 0.4;
		float halt = smoothstep(schnee_ab - 0.35, schnee_ab, oben + (flecken - 0.5) * 0.3);
		float s = smoothstep(0.0, 0.35, eden_schnee * halt + (dot(alb, vec3(0.33)) - 0.25) * 0.2 - (1.0 - halt) * 0.1)
			* smoothstep(0.05, 0.4, oben) * smoothstep(0.0, 0.5, eden_schnee) * frei;
		float nass = eden_naesse * frei * (1.0 - s);
		alb *= mix(1.0, 0.62, nass);
		rau = mix(rau, 0.25, nass * 0.85);
		alb = mix(alb, vec3(0.86, 0.88, 0.92), s);
		rau = mix(rau, 0.72, s);
		tiefe *= 1.0 - s * 0.8;
	}
	ALBEDO = alb;
	ROUGHNESS = rau;
	METALLIC = 0.0;
	SPECULAR = specular;
	NORMAL_MAP = nk;
	NORMAL_MAP_DEPTH = tiefe;
}
