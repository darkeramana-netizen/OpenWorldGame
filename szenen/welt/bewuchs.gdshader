shader_type spatial;
// Bäume, Büsche und Gras: Farbe aus Eckpunktfarbe mal Tönung je Exemplar (INSTANCE_CUSTOM.rgb),
// dazu ein leichtes Wiegen im Wind, das mit der Höhe über dem Boden zunimmt (INSTANCE_CUSTOM.a: Phase).
render_mode cull_disabled;

uniform float wind = 1.0;
// Wie stark sich ein Meter Höhe im Wind bewegt (Gras viel, Baumkronen wenig).
uniform float biegsamkeit = 0.03;
uniform sampler2D detail : source_color, filter_linear_mipmap, repeat_enable;
uniform float detail_staerke = 0.5;
uniform float rauheit = 0.9;
// Spitzen heller (Gras)
uniform float spitze_hell = 0.0;
uniform float spitze_hoehe = 1.0;
// Gras: wie der Boden beleuchten (Normale nach oben) und zum Rand des Grasbereichs hin kleiner werden.
uniform bool boden_normale = false;
uniform float ausblenden_ab = 100000.0;
uniform float ausblenden_bis = 100001.0;

// EDEN (autoload/eden.gd): Wind am Hörer – Richtung (x, z), Stärke in m/s, Böe
global uniform vec4 eden_wind;
// EDEN Vegetation: laub, frisch, faerbung, gras; Schnee auf Zweigen und Halmen; Schneedecke
global uniform vec4 eden_pflanzen;
global uniform float eden_zweigschnee;
global uniform float eden_schnee;
// 0 Gras, 1 sommergrün (Laubbäume, Büsche), 2 immergrün (Nadelbäume)
uniform int art = 0;

varying vec3 farbe;
varying vec3 welt;
varying float anteil_hoehe;

void vertex() {
	// Eckpunktfarben sind wie Texturen in sRGB gemeint; der Shader rechnet linear.
	farbe = pow(max(COLOR.rgb * INSTANCE_CUSTOM.rgb, vec3(0.0)), vec3(2.2));
	vec3 ort0 = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float abstand = length(ort0 - CAMERA_POSITION_WORLD);
	VERTEX.y *= 1.0 - smoothstep(ausblenden_ab, ausblenden_bis, abstand);
	if (boden_normale) {
		NORMAL = (inverse(MODEL_MATRIX) * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	}
	// Gras versinkt in der Schneedecke
	if (art == 0) {
		VERTEX.y *= 1.0 - 0.85 * smoothstep(0.1, 0.7, eden_schnee);
	}
	float hoehe = max(VERTEX.y - 0.3, 0.0);
	anteil_hoehe = clamp(VERTEX.y / spitze_hoehe, 0.0, 1.0);
	vec3 ort = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float t = TIME * 1.4 + INSTANCE_CUSTOM.a * 6.2831 + ort.x * 0.07 + ort.z * 0.05;
	float boe = 0.6 + 0.4 * sin(TIME * 0.37 + ort.x * 0.01);
	float w_eden = clamp(eden_wind.z / 4.0, 0.2, 5.0);
	VERTEX.x += sin(t) * biegsamkeit * hoehe * hoehe * wind * boe * w_eden;
	VERTEX.z += cos(t * 0.83) * biegsamkeit * 0.7 * hoehe * hoehe * wind * boe * w_eden;
	// im Wind neigen sich Gras und Büsche (Modellraum: nur um die Hochachse gedreht)
	vec2 richtung = (inverse(MODEL_MATRIX) * vec4(eden_wind.x, 0.0, eden_wind.y, 0.0)).xz;
	VERTEX.xz += normalize(richtung + vec2(0.0001)) * biegsamkeit * hoehe * hoehe * max(w_eden - 0.8, 0.0) * (0.6 + 0.6 * eden_wind.w);
	welt = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float d = texture(detail, welt.xz * 0.5 + welt.y * 0.35).g;
	vec3 f = farbe * mix(1.0, 0.55 + d * 1.1, detail_staerke);
	f *= 1.0 + spitze_hell * anteil_hoehe * anteil_hoehe;
	// Jahreszeiten (EDEN Vegetation)
	float hell = dot(f, vec3(0.3, 0.59, 0.11));
	if (art == 0) {
		// Gras: im Winter und in dürren Sommern strohfarben, im Frühling hell
		float welk = clamp((1.0 - eden_pflanzen.w) * (0.8 + 0.4 * d), 0.0, 1.0);
		f = mix(f, vec3(hell) * vec3(1.45, 1.18, 0.62), welk * 0.85);
		f *= mix(vec3(1.0), vec3(1.08, 1.14, 0.88), eden_pflanzen.y * 0.6);
	} else if (art == 1) {
		// einfache Laubbäume und Büsche (ohne einzelne Blätter): Herbstfarben, kahl braungrau
		vec3 herbst = mix(vec3(0.95, 0.66, 0.16), vec3(0.75, 0.3, 0.08), d) * hell * 2.4;
		f = mix(f, herbst, eden_pflanzen.z);
		f = mix(f, vec3(hell) * vec3(0.95, 0.82, 0.7) * 0.8, 1.0 - eden_pflanzen.x);
		f *= mix(vec3(1.0), vec3(1.1, 1.18, 0.82), eden_pflanzen.y);
	}
	// Schnee auf den Oberseiten
	if (eden_zweigschnee > 0.001) {
		float oben = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
		f = mix(f, vec3(0.86, 0.88, 0.92), eden_zweigschnee * smoothstep(0.1, 0.6, oben) * (art == 0 ? 0.6 : 0.8));
	}
	ALBEDO = f;
	if (boden_normale) {
		NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
		// Gras: am Fuß im Schatten der Nachbarhalme, die Spitzen lassen Licht durch
		AO = mix(0.35, 1.0, anteil_hoehe);
		AO_LIGHT_AFFECT = 0.35;
	}
	ROUGHNESS = rauheit;
	SPECULAR = 0.15;
	BACKLIGHT = f * (boden_normale ? 0.35 : 0.15);
}
