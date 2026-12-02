// Haar aus Strähnen (CLOTH, Stufe 3; Engine-Klasse HaarStraenge, figur.gd).
// Die Leithaare stehen je Bild in der Textur leit (x: Punkt, y: Leithaar, Weltkoordinaten). Jedes sichtbare Haar liegt
// zwischen drei Leithaaren (CUSTOM0.xyz: Nummern, CUSTOM1.xyz: Gewichte), zur Spitze hin zieht es sich zum ersten
// zusammen (Büschel, Strähnen). Es ist ein schmales Band, das sich zur Kamera dreht (CUSTOM1.w: Seite).
// Licht: eingebaute anisotrope Beleuchtung mit der Tangente entlang des Haars (der Glanz liegt als Band quer über den
// Strähnen); eine eigene light()-Funktion und BACKLIGHT
// hängen im Software-Vulkan (lavapipe) beim Übersetzen.
shader_type spatial;
render_mode world_vertex_coords, cull_disabled, depth_draw_opaque;

uniform sampler2D leit : filter_nearest, repeat_disable;
uniform int punkte = 8;
uniform vec3 kopf_mitte = vec3(0.0);
uniform vec3 farbe : source_color = vec3(0.12, 0.08, 0.05);
uniform float breite = 0.0007;              // Breite eines Haars an der Wurzel (m); ein Band steht für mehrere Haare
uniform float bueschel = 0.65;              // wie stark die Haare zur Spitze zum Büschel zusammenlaufen
uniform float rauheit = 0.5;
uniform float anisotropie = 0.85;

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
	// Richtung des Haars; ein Glied der Länge null (Spitze) zeigt nach unten
	vec3 d = p1 - p0;
	float dl = length(d);
	vec3 tang = dl > 1e-7 ? d / dl : vec3(0.0, -1.0, 0.0);
	// zur Kamera gedrehtes Band; zeigt das Haar genau zur Kamera, quer dazu irgendeine Seite (sonst NaN-Ecken)
	vec3 zur_kamera = normalize(CAMERA_POSITION_WORLD - p);
	vec3 quer = cross(tang, zur_kamera);
	float ql = length(quer);
	vec3 seite = ql > 1e-5 ? quer / ql : normalize(cross(tang, abs(tang.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
	float b = breite * (1.0 - 0.75 * t);
	VERTEX = p + seite * b * CUSTOM1.w;
	// Normale: vom Kopf weg (das Haar als Volumen beleuchtet), senkrecht zum Haar
	vec3 n = normalize(p - kopf_mitte + vec3(0.0, 1e-5, 0.0));
	vec3 n2 = n - tang * dot(n, tang);
	n = length(n2) > 1e-5 ? normalize(n2) : seite;
	NORMAL = n;
	// Tangente entlang des Haars: die eingebaute anisotrope Beleuchtung zieht den Glanz quer über die Strähnen
	TANGENT = tang;
	BINORMAL = cross(n, tang);
	entlang = t;
	ton = COLOR.r;
}

void fragment() {
	// an der Wurzel dunkler (Schatten im Haar), leichte Unterschiede je Haar
	float wurzel = mix(0.45, 1.0, smoothstep(0.0, 0.35, entlang));
	ALBEDO = farbe * wurzel * mix(0.8, 1.2, ton);
	ROUGHNESS = rauheit;
	SPECULAR = 0.2;
	ANISOTROPY = anisotropie;
	// Spitze läuft aus
	ALPHA = 1.0 - smoothstep(0.92, 1.0, entlang);
	ALPHA_HASH_SCALE = 1.0;
}
