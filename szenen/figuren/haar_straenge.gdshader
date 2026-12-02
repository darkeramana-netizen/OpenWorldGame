// Haar aus Strähnen (CLOTH, Stufe 3; Engine-Klasse HaarStraenge, figur.gd).
// Die Leithaare stehen je Bild in der Textur leit (x: Punkt, y: Leithaar, Weltkoordinaten). Jedes sichtbare Haar liegt
// zwischen drei Leithaaren (CUSTOM0.xyz: Nummern, CUSTOM1.xyz: Gewichte), zur Spitze hin zieht es sich zum ersten
// zusammen (Büschel, Strähnen). Es ist ein schmales Band, das sich zur Kamera dreht (CUSTOM1.w: Seite).
// Licht nach Kajiya-Kay mit zwei Glanzlinien wie bei echtem Haar: eine helle, zur Wurzel verschobene (an der
// Oberfläche gespiegelt) und eine farbige, zur Spitze verschobene (durch das Haar gegangen).
shader_type spatial;
render_mode world_vertex_coords, cull_disabled, depth_draw_opaque;

uniform sampler2D leit : filter_nearest, repeat_disable;
uniform int punkte = 8;
uniform vec3 kopf_mitte = vec3(0.0);
uniform vec3 farbe : source_color = vec3(0.12, 0.08, 0.05);
uniform float breite = 0.0007;              // Breite eines Haars an der Wurzel (m); ein Band steht für mehrere Haare
uniform float bueschel = 0.65;              // wie stark die Haare zur Spitze zum Büschel zusammenlaufen
uniform float glanz1 = 0.35;
uniform float glanz2 = 0.25;
uniform float verschiebung1 = -0.08;
uniform float verschiebung2 = 0.12;

varying vec3 tangente_welt;
varying vec3 normale_welt;
varying float entlang;
varying float ton;

vec3 leit_ort(int g, int k) {
	return texelFetch(leit, ivec2(clamp(k, 0, punkte - 1), g), 0).xyz;
}

vec3 haar_ort(ivec3 g, vec3 w, int k, float t) {
	// zur Spitze hin zum ersten Leithaar (Büschel)
	float b = bueschel * smoothstep(0.15, 1.0, t);
	vec3 ww = mix(w, vec3(1.0, 0.0, 0.0), b);
	return leit_ort(g.x, k) * ww.x + leit_ort(g.y, k) * ww.y + leit_ort(g.z, k) * ww.z;
}

void vertex() {
	ivec3 g = ivec3(CUSTOM0.xyz + 0.5);
	vec3 w = CUSTOM1.xyz;
	int k = int(CUSTOM0.w + 0.5);
	float t = float(k) / float(punkte - 1);
	// nicht jedes Haar ist gleich lang (COLOR.g: Länge 0,75 … 1): kürzere enden früher
	float laenge = COLOR.g;
	float t_l = t * laenge;
	float kf = t_l * float(punkte - 1);
	int k0 = int(floor(kf));
	float f = kf - float(k0);
	vec3 p0 = haar_ort(g, w, k0, t_l);
	vec3 p1 = haar_ort(g, w, k0 + 1, t_l);
	vec3 p = mix(p0, p1, f);
	vec3 tang = normalize(p1 - p0 + vec3(0.0, -1e-6, 0.0));
	// zur Kamera gedrehtes Band
	vec3 zur_kamera = normalize(CAMERA_POSITION_WORLD - p);
	vec3 seite = normalize(cross(tang, zur_kamera));
	float b = breite * (1.0 - 0.75 * t);
	VERTEX = p + seite * b * CUSTOM1.w;
	// Normale: vom Kopf weg (das Haar als Volumen beleuchtet), senkrecht zum Haar
	vec3 n = normalize(p - kopf_mitte);
	n = normalize(n - tang * dot(n, tang));
	NORMAL = n;
	tangente_welt = tang;
	normale_welt = n;
	entlang = t;
	ton = COLOR.r;
}

void fragment() {
	// an der Wurzel dunkler (Schatten im Haar), leichte Unterschiede je Haar
	float wurzel = mix(0.45, 1.0, smoothstep(0.0, 0.35, entlang));
	ALBEDO = farbe * wurzel * mix(0.8, 1.2, ton);
	ROUGHNESS = 0.6;
	// Spitze läuft aus
	ALPHA = 1.0 - smoothstep(0.85, 1.0, entlang);
	ALPHA_HASH_SCALE = 1.0;
}

void light() {
	vec3 t = normalize((VIEW_MATRIX * vec4(tangente_welt, 0.0)).xyz);
	vec3 n = NORMAL;
	vec3 l = LIGHT;
	vec3 v = VIEW;
	// Kajiya-Kay: diffus nach dem Winkel zwischen Haar und Licht, abgeschwächt auf der lichtabgewandten Seite
	float tl = dot(t, l);
	float diffus = sqrt(max(1.0 - tl * tl, 0.0));
	float seite = clamp(dot(n, l) * 0.6 + 0.4, 0.0, 1.0);
	DIFFUSE_LIGHT += diffus * seite * ATTENUATION * LIGHT_COLOR / PI;
	vec3 h = normalize(l + v);
	vec3 t1 = normalize(t + n * verschiebung1);
	vec3 t2 = normalize(t + n * verschiebung2);
	float th1 = dot(t1, h);
	float th2 = dot(t2, h);
	float s1 = pow(sqrt(max(1.0 - th1 * th1, 0.0)), 90.0) * glanz1;
	float s2 = pow(sqrt(max(1.0 - th2 * th2, 0.0)), 22.0) * glanz2;
	SPECULAR_LIGHT += (vec3(s1) + s2 * ALBEDO * 2.0) * seite * ATTENUATION * LIGHT_COLOR;
}
