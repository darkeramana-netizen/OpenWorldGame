shader_type spatial;
// Wände der Bürgerhäuser (szenen/welt/stadthaeuser.gd): Stein, Putz und Fachwerkbalken mit UV, Normal-, Rauheits- und
// Höhenkarte (tiefe Parallaxe wie Godots heightmap_deep_parallax). Stufe F1 (docs/stil-vorgabe.md Abschnitt 5):
// - jedes Haus etwas anders: über INSTANCE_CUSTOM des MultiMesh (r Helligkeit -1..1, g Vergrauung des Holzes 0..1,
//   b zusätzlicher Schmutz 0..1, a Farbton des Putzes -1..1; 0 ist der Grundton);
// - Verwitterung nach Ursache: Spritzwasser und Schmutz am Sockel (dunkler, grünlich, unregelmäßig hoch), großflächig
//   ungleiche Patina, Holz außen vergraut;
// - Nässe aus EDEN (Wände unter freiem Himmel dunkler und glänzender, unter Dachüberständen weniger).
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform vec4 ton : source_color = vec4(1.0);
uniform sampler2D farbe : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rauheit_tex : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normalen : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 uv_massstab = vec2(0.5);
uniform bool mit_hoehe = false;
uniform sampler2D hoehe_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float hoehe_staerke = 1.0;
uniform int schichten_min = 6;
uniform int schichten_max = 16;
// 0 Stein, 1 Putz, 2 Holz
uniform int art = 0;
// Spritzwasserzone über dem Erdgeschossboden (m) und wie stark sie dunkelt
uniform float sockel_hoehe = 0.55;
uniform float sockel_staerke = 0.5;

global uniform float eden_naesse;
global uniform float eden_schnee;
#include "res://szenen/eden/eden_dach.gdshaderinc"

varying vec4 haus;          // INSTANCE_CUSTOM
varying float lokal_y;      // Höhe im Haus (0 = Erdgeschossboden)
varying vec3 welt_pos;
varying vec3 welt_normale;

void vertex() {
	haus = INSTANCE_CUSTOM;
	lokal_y = VERTEX.y;
	welt_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	welt_normale = normalize(mat3(MODEL_MATRIX) * NORMAL);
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
	vec2 uv = UV * uv_massstab;
	if (mit_hoehe) {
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
	vec3 alb = ton.rgb * texture(farbe, uv).rgb;
	float rau = texture(rauheit_tex, uv).r;
	vec3 nk = texture(normalen, uv).rgb;

	// je Haus: Helligkeit und (Putz) Farbton
	alb *= 1.0 + haus.r * 0.09;
	if (art == 1) {
		alb *= mix(vec3(1.0), vec3(1.04, 1.0, 0.93), clamp(haus.a, 0.0, 1.0));    // wärmer, ockerfarben
		alb *= mix(vec3(1.0), vec3(0.95, 0.98, 1.03), clamp(-haus.a, 0.0, 1.0));   // kühler, kalkgrau
	}
	// Holz außen vergraut: Sonne und Regen bleichen das Lignin, silbergrau statt braun
	if (art == 2) {
		float l = dot(alb, vec3(0.2126, 0.7152, 0.0722));
		float grau = clamp(0.25 + haus.g * 0.6 + (rauschen(welt_pos.xz * 0.4 + welt_pos.y * 0.3) - 0.5) * 0.25, 0.0, 0.9);
		alb = mix(alb, vec3(l) * vec3(1.18, 1.18, 1.22), grau * 0.75);
		rau = mix(rau, 0.9, grau * 0.5);
	}
	// großflächige Patina: ungleich verwittert, nie eine einheitliche Fläche
	float patina = rauschen(welt_pos.xz * 0.23 + welt_pos.y * 0.17) * 0.6 + rauschen(welt_pos.xz * 0.9 - welt_pos.y * 0.6) * 0.4;
	alb *= mix(0.9, 1.04, patina);
	// Spritzwasser am Sockel: dunkler und grünlich, unregelmäßig hoch, nach oben auslaufend
	float wand = 1.0 - smoothstep(0.4, 0.75, abs(welt_normale.y));
	float rand = sockel_hoehe * (0.7 + 0.6 * rauschen(vec2(dot(welt_pos.xz, vec2(0.7, 0.7)) * 1.3, 0.0)));
	float sockel = (1.0 - smoothstep(rand * 0.3, rand, lokal_y)) * step(-0.3, lokal_y) * wand;
	float schmutz = sockel_staerke * (0.7 + 0.6 * haus.b);
	alb = mix(alb, alb * vec3(0.58, 0.6, 0.5), sockel * schmutz);
	alb = mix(alb, vec3(0.13, 0.15, 0.09), sockel * sockel * schmutz * 0.35 * float(art != 2));
	rau = mix(rau, 1.0, sockel * 0.3);

	float tiefe = 1.0;
	if (eden_naesse > 0.001) {
		float frei = eden_frei(welt_pos);
		// Wände nehmen Schlagregen auf, weniger als Dächer; am Sockel Spritzwasser zuerst
		float nass = eden_naesse * frei * mix(0.55, 1.0, sockel);
		alb *= mix(1.0, 0.7, nass);
		rau = mix(rau, 0.35, nass * 0.7);
	}
	ALBEDO = alb;
	ROUGHNESS = rau;
	METALLIC = 0.0;
	NORMAL_MAP = nk;
	NORMAL_MAP_DEPTH = tiefe;
}
