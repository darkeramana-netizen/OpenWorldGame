// Gemeinsamer Teil der Haarkarten-Shader (haar_karten.gdshader, Kern; haar_karten_saum.gdshader, weicher Saum;
// haar_karten_streu.gdshader, gestreute Deckung). Beschreibung in haar_karten.gdshader.
uniform sampler2D farbe_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D daten_tex : filter_linear_mipmap, repeat_disable;
uniform vec3 haarfarbe : source_color = vec3(0.24, 0.16, 0.1);
uniform float rauheit = 0.75;
uniform float glanz = 0.04;
uniform float schwelle = 0.35;
uniform float wurzel_dunkel = 0.78;
// Deckung in den Mipmaps erhalten (Golus, „Anti-aliased Alpha Test“): Feine Haare verlieren beim Verkleinern ihre
// Deckung und fallen unter die Schwelle; Alpha wird je Mipmap-Stufe um diesen Anteil angehoben. 0 = aus (alte
// Frisuren unverändert), Groom-Karten mit echten Einzelhaaren (K4) etwa 0,3.
uniform float mip_ausgleich = 0.0;
// Feste Normale (K6): Bei beidseitigen Karten dreht Godot die Normale zur Kamera; Groom-Karten tragen eine Normale nach
// außen (quer zur Faser, von der Kopfhaut weg, aus der Strähne). Sie gilt dann von beiden Seiten, so dass Licht von
// hinten als Gegenlicht zählt. Aus = alte Frisuren unverändert.
uniform bool normale_fest = false;
#include "res://szenen/figuren/haar_versatz.gdshaderinc"

varying flat float leithaar;
varying float lage;
varying float tiefe;       // Tiefe im Haarvolumen (0 außen … 1 tief, vorgebacken: werkzeuge/haar_karten.py)
void vertex() {
	VERTEX += haar_versatz(CUSTOM0, MODEL_MATRIX);
	leithaar = CUSTOM0.y;
	lage = CUSTOM0.z;
	tiefe = clamp(CUSTOM0.w - 1.0, 0.0, 1.0);
}

varying vec3 faser;        // Faserrichtung (Ansichtsraum, Wurzel → Spitze)
varying float streu;       // Zufall je Haar (Atlas) für Verschiebung und Sprenkel der Glanzbänder
varying float faser_hell;  // Helligkeit des Haars im Atlas (Glanz nur auf den Haaren, nicht flächig)
varying vec3 grundton;     // Farbe des Haars ohne Atlas und Lagenschatten: Absorption im Haar (Marschner TT, TRT)

// Haarlicht (2.6): Marschner-Näherung nach Karis (Physically Based Hair Shading in Unreal, 2016). Drei Wege des
// Lichts an einer Faser: R Spiegelung an der Oberfläche (weiß, zur Spitze verschoben), TT durch das Haar hindurch
// (Gegenlicht, gefärbt), TRT innen gespiegelt (getöntes, breiteres Glanzband zur Wurzel). Längs der Faser je eine
// Gauß-Keule (Neigung der Schuppen alpha, Breite aus der Rauheit), quer dazu die Verteilung um die Faser.
uniform float haar_rauheit = 0.32;        // Breite der Glanzbänder längs der Faser
uniform float schuppen = 0.06;            // Neigung der Schuppen (rad): verschiebt R zur Spitze, TT und TRT zur Wurzel
uniform float glanz_r = 2.5;
uniform float glanz_tt = 1.0;
uniform float glanz_trt = 1.6;
uniform float streuung = 1.15;            // Anteil des vielfach gestreuten Lichts (weich, gefärbt)
uniform float selbstschatten = 0.5;       // wie stark das Haar Licht schluckt, das tiefer eindringt

void fragment() {
	vec4 f = texture(farbe_tex, UV);
	vec4 d = texture(daten_tex, UV);
	f.a = clamp(f.a * (1.0 + max(textureQueryLod(farbe_tex, UV).y, 0.0) * mip_ausgleich), 0.0, 1.0);
	// innere Lagen liegen im Schatten der äußeren (Lage 0 innen … 1 außen)
	float lage_schatten = mix(wurzel_dunkel, 1.0, lage);
	// je Haar (Atlas A) etwas heller oder dunkler und leicht im Ton verschoben (echtes Haar ist nie einfarbig)
	vec3 ton = haarfarbe * mix(0.85, 1.12, d.a)
		* vec3(1.0, mix(0.97, 1.02, fract(d.a * 7.13)), mix(0.93, 1.05, fract(d.a * 3.71)));
	// Strähnen im Großen: jedes Leithaar mit seinen Karten etwas heller oder dunkler, leicht im Ton
	// verschoben; so zerfällt das Haar in Strähnen statt einer gleichmäßig gestrichenen Fläche
	float gruppe = fract(sin(floor(leithaar + 0.5) * 12.9898) * 43758.5453);
	ton *= mix(0.72, 1.18, gruppe) * vec3(1.0, mix(0.96, 1.03, gruppe), mix(0.92, 1.05, gruppe));
	ALBEDO = ton * f.r * lage_schatten;
	grundton = clamp(ton, vec3(0.002), vec3(0.98));
#if defined(HAAR_SAUM)
	// weicher Saum (zweiter Durchgang): nur die dünnen Teile, die der Kern abgeschnitten hat, überblendet; sehr
	// dünne Reste nicht (mit Mipmaps läge sonst ein heller Schleier um die Frisur)
	if (f.a >= schwelle || f.a < 0.07) {
		discard;
	}
	ALPHA = f.a;
#elif defined(HAAR_STREU)
	// gestreute Deckung (Alpha Hash): je Pixel zufällig an oder aus, glättet sich mit TAA
	ALPHA = f.a;
	ALPHA_HASH_SCALE = 1.0;
#else
	ALPHA = f.a;
	ALPHA_SCISSOR_THRESHOLD = schwelle;
	ALPHA_ANTIALIASING_EDGE = schwelle;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(farbe_tex, 0));
#endif
	if (normale_fest && !FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	ROUGHNESS = rauheit;
	SPECULAR = glanz;
	// Faser: Richtung von v (Binormale aus den Tangenten der Engine, weich je Ecke)
	vec3 b = normalize(BINORMAL);
	vec3 t = normalize(TANGENT);
	// je Haar geneigt (Atlas R: Wuchsrichtung in der Karte)
	faser = normalize(b + t * (d.r - 0.5) * 2.0);
	streu = d.a;
	faser_hell = f.r;
}

float keule(float x, float breite) {
	return exp(-0.5 * x * x / (breite * breite)) / (2.5066283 * breite);
}

float fresnel_haar(float cos_t) {
	// Schlick, Brechzahl des Haars 1,55 (f0 ≈ 0,0465)
	float m = 1.0 - clamp(cos_t, 0.0, 1.0);
	float m2 = m * m;
	return 0.04652 + (1.0 - 0.04652) * m2 * m2 * m;
}

void light() {
	vec3 l = LIGHT;
	vec3 v = VIEW;
	vec3 n = NORMAL;
	vec3 t = faser;
	float nl = dot(n, l);
	// Winkel zur Faser: Längs (sin θ) und um die Faser (cos φ zwischen den Projektionen auf die Querebene)
	float sin_l = clamp(dot(l, t), -1.0, 1.0);
	float sin_v = clamp(dot(v, t), -1.0, 1.0);
	vec3 lq = l - t * sin_l;
	vec3 vq = v - t * sin_v;
	float cos_phi = dot(lq, vq) * inversesqrt(max(dot(lq, lq) * dot(vq, vq), 1e-6));
	float cos_halb = sqrt(clamp(0.5 + 0.5 * cos_phi, 0.0, 1.0));
	float cos_d = cos(0.5 * abs(asin(sin_v) - asin(sin_l)));
	float b = haar_rauheit * haar_rauheit;
	// Schuppen je Haar etwas verschieden geneigt (Sprenkel der Glanzbänder)
	float s = schuppen * (0.75 + 0.5 * streu);
	vec3 c = grundton;
	// R: Spiegelung an der Oberfläche
	float m_r = keule(sin_l + sin_v + 2.0 * s, b);
	float spec = m_r * 0.25 * cos_halb * fresnel_haar(sqrt(clamp(0.5 + 0.5 * dot(l, v), 0.0, 1.0))) * glanz_r;
	// TT: durch das Haar (Gegenlicht); Weg im Haar abhängig vom Austrittspunkt h
	float m_tt = keule(sin_l + sin_v - s, b * 0.5);
	float eta = 1.19 / cos_d + 0.36 * cos_d;
	float a = 1.0 / eta;
	float h_tt = cos_halb * (1.0 + a * (0.6 - 0.8 * cos_phi));
	float f_tt = fresnel_haar(cos_d * sqrt(clamp(1.0 - h_tt * h_tt, 0.0, 1.0)));
	vec3 durch_tt = pow(c, vec3(sqrt(clamp(1.0 - h_tt * h_tt * a * a, 0.0, 1.0)) / (2.0 * cos_d)));
	vec3 tt = m_tt * exp(-3.65 * cos_phi - 3.98) * (1.0 - f_tt) * (1.0 - f_tt) * durch_tt * glanz_tt;
	// TRT: innen gespiegelt, getönt und breiter
	float m_trt = keule(sin_l + sin_v - 4.0 * s, b * 2.0);
	float f_trt = fresnel_haar(cos_d * 0.5);
	vec3 durch_trt = pow(c, vec3(0.8 / cos_d));
	vec3 trt = m_trt * exp(17.0 * cos_phi - 16.78) * (1.0 - f_trt) * (1.0 - f_trt) * f_trt * durch_trt * glanz_trt;
	// Selbstverschattung: Licht, das tief ins Haar muss, wird geschluckt und durch die Haarfarbe getönt; von hinten
	// (Licht gegen die Normale) ist der Weg durch das Haar länger
	float weg = tiefe * mix(1.0, 2.0, clamp(0.5 - 0.5 * nl, 0.0, 1.0));
	vec3 schatten = exp(-selbstschatten * weg) * pow(c / max(max(c.r, max(c.g, c.b)), 0.02), vec3(0.5 * weg));
	// vielfach gestreutes Licht (Karis): weich um den Kopf (Haar ist durchscheinend), in der Haarfarbe
	float kajiya = 1.0 - abs(dot(t, l));
	float umlauf = clamp((nl + 0.45) / 1.45, 0.0, 1.0);
	float diffus = mix(umlauf, kajiya, 0.33) * streuung;
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * diffus * schatten / PI;
	// Glanz nur auf den Haaren (Atlas), nicht flächig auf den Lücken
	float auf_haar = faser_hell * faser_hell;
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * auf_haar * (vec3(spec) * schatten + (tt + trt) * schatten) / PI;
}
