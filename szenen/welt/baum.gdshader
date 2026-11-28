shader_type spatial;
// Bäume aus Fotoscans (werkzeuge/baum_laden.py, szenen/welt/bewuchs.gd): dieselben Texturen wie das importierte
// Material, dazu Wind. Der ganze Baum wiegt sich (mit der Höhe zunehmend, in Böen), das Laub flattert schneller und
// leichter, und gegen das Licht scheint es etwas durch.
render_mode cull_disabled;

uniform sampler2D farbe_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 farbe : source_color = vec4(1.0);
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool mit_normal = false;
uniform float normal_staerke = 1.0;
// Poly-Haven-ARM: Rot Umgebungsverdeckung, Grün Rauheit
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool mit_arm = false;
uniform float rauheit = 0.85;
uniform vec2 uv_massstab = vec2(1.0);
uniform vec2 uv_versatz = vec2(0.0);
uniform bool laub = false;
uniform float alpha_schwelle = 0.25;
// Höhe des Modells (Meter, ungeskaliert): Das Wiegen ist ein Anteil davon, so schwingen große und kleine Modelle gleich
uniform float modell_hoehe = 10.0;
uniform float wind = 1.0;
// Ausschlag der Spitze als Anteil der Höhe
uniform float wiegen = 0.012;
// Flattern der Blätter (Meter im Modell)
uniform float flattern = 0.03;
// Laub: Anteil der „Kugelnormale“ (vom Kronenmittelpunkt nach außen). Die Blattkarten liegen kreuz und quer; mit ihrer
// eigenen Normale war die Krone fleckig hell und fast schwarz (Rückmeldung 27.11.2026). So wird sie als Ganzes
// beleuchtet: oben und zur Sonne hell, innen und unten dunkler.
uniform float kugelnormale = 0.75;
// Höhe des Kronenmittelpunkts als Anteil der Modellhöhe
uniform float krone_mitte = 0.62;

// EDEN (autoload/eden.gd): Wind am Hörer – Richtung (x, z), Stärke in m/s, Böe
global uniform vec4 eden_wind;
// EDEN Vegetation: laub (0 kahl), frisch (Frühlingsgrün), faerbung (Herbst), gras; Schnee auf Zweigen
global uniform vec4 eden_pflanzen;
global uniform float eden_zweigschnee;
// Sommergrüne Art (Laubbäume, Büsche): verliert im Herbst das Laub; Nadelbäume nicht
uniform bool sommergruen = false;

varying float tonung;
varying float innen;
varying float blatt;

void vertex() {
	vec3 ort = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float anteil = clamp(VERTEX.y / modell_hoehe, 0.0, 1.2);
	float t = TIME * 0.9 + ort.x * 0.05 + ort.z * 0.04;
	float boe = 0.55 + 0.45 * sin(TIME * 0.27 + ort.x * 0.011 + ort.z * 0.007);
	// Windstärke aus EDEN: bei 4 m/s wie bisher, im Sturm (20 m/s) viel stärker und in Windrichtung geneigt
	float w_eden = clamp(eden_wind.z / 4.0, 0.2, 5.0);
	float boe_eden = 0.6 + 0.8 * eden_wind.w;
	vec2 biegen = vec2(sin(t) + 0.4 * sin(t * 2.3), 0.7 * cos(t * 0.83)) * wiegen * modell_hoehe * anteil * anteil * wind * boe
		* w_eden;
	// Neigen in Windrichtung (Modellraum: Bäume sind nur um die Hochachse gedreht)
	vec2 richtung = (inverse(MODEL_MATRIX) * vec4(eden_wind.x, 0.0, eden_wind.y, 0.0)).xz;
	biegen += normalize(richtung + vec2(0.0001)) * wiegen * modell_hoehe * anteil * anteil * max(w_eden - 1.0, 0.0) * 0.8 * boe_eden;
	VERTEX.xz += biegen;
	if (laub) {
		vec3 zur_mitte = VERTEX - vec3(0.0, modell_hoehe * krone_mitte, 0.0);
		vec3 kugel = normalize(zur_mitte + vec3(0.0001));
		NORMAL = normalize(mix(NORMAL, kugel, kugelnormale));
		// innen in der Krone dunkler (Eigenschatten), je Baum ein anderer Grünton
		innen = clamp(length(zur_mitte) / (modell_hoehe * 0.38), 0.0, 1.0);
		tonung = fract(sin(dot(ort.xz, vec2(12.9898, 78.233))) * 43758.5453);
		// je Blattbüschel (knapp ein Meter im Modell) ein fester Zufallswert: wann es sich färbt und abfällt
		vec3 zelle = floor(VERTEX * 1.2);
		blatt = fract(sin(dot(zelle, vec3(12.9898, 78.233, 37.719)) + tonung * 17.0) * 43758.5453);
		float f = sin(TIME * (4.3 + w_eden) + VERTEX.x * 3.1 + VERTEX.y * 2.3 + VERTEX.z * 1.7 + ort.z) * flattern * wind * (0.4 + boe)
			* min(w_eden, 3.0);
		VERTEX += NORMAL * f * clamp(anteil * 3.0, 0.0, 1.0);
	}
}

void fragment() {
	vec2 uv = UV * uv_massstab + uv_versatz;
	vec4 c = texture(farbe_tex, uv) * farbe;
	ALBEDO = c.rgb;
	// Alle Alpha-Ausgaben in beiden Zweigen setzen: Schrieb nur der Laubzweig Schwelle und Kantenglättung, blieben sie
	// fürs Holz auf den Vorgaben, und mit Forward+ wurde das Holz nahezu durchsichtig (Rückmeldung 28.11.2026:
	// unsichtbare Stämme; die einfache Grafik zeigte sie)
	float alpha_ = 1.0;
	if (laub) {
		ALBEDO *= mix(vec3(0.92, 1.0, 0.86), vec3(1.06, 1.02, 0.9), tonung) * mix(0.62, 1.0, innen);
		alpha_ = c.a;
		if (sommergruen) {
			// Herbst: Büschel färben sich nacheinander, je Baum eher gelb, orange oder rotbraun
			float herbst = clamp(eden_pflanzen.z * 1.5 - blatt * 0.5, 0.0, 1.0);
			vec3 gelb = vec3(0.95, 0.68, 0.16);
			vec3 rot = mix(vec3(0.85, 0.36, 0.08), vec3(0.5, 0.17, 0.07), blatt);
			vec3 herbstfarbe = mix(gelb, rot, smoothstep(0.25, 0.85, tonung)) * (dot(ALBEDO, vec3(0.3, 0.59, 0.11)) * 2.6);
			ALBEDO = mix(ALBEDO, herbstfarbe, herbst);
			// Frühling: junges, helles Grün
			ALBEDO *= mix(vec3(1.0), vec3(1.1, 1.18, 0.82), eden_pflanzen.y * (1.0 - herbst));
			// Laubfall und Austrieb: Büschel verschwinden einzeln (die Alpha-Schwelle schneidet sie weg)
			if (blatt > eden_pflanzen.x) {
				alpha_ = 0.0;
			}
		}
		// Fernfassung: Ihr Holz liegt im Rindenfeld oben links im Laub-Atlas (16 Pixel). In den kleinen Mipmaps mischt
		// sich dort die Durchsichtigkeit der Umgebung ein: dort immer deckend
		if (uv.x < 0.0176 && uv.y < 0.0176) {
			alpha_ = 1.0;
		}
		BACKLIGHT = ALBEDO * 0.6;
	}
	// Schnee auf den Oberseiten von Zweigen, Nadeln und Laub
	if (eden_zweigschnee > 0.001) {
		float oben = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
		float s = eden_zweigschnee * smoothstep(0.15, 0.65, oben) * (laub ? 0.85 : 0.7);
		ALBEDO = mix(ALBEDO, vec3(0.86, 0.88, 0.92), s);
		BACKLIGHT *= 1.0 - s;
	}
	ALPHA = alpha_;
	ALPHA_SCISSOR_THRESHOLD = laub ? alpha_schwelle : 0.0;
	ALPHA_ANTIALIASING_EDGE = laub ? 0.2 : 0.0;
	ALPHA_TEXTURE_COORDINATE = uv * vec2(textureSize(farbe_tex, 0));
	if (mit_normal) {
		NORMAL_MAP = texture(normal_tex, uv).rgb;
		NORMAL_MAP_DEPTH = normal_staerke;
	}
	if (mit_arm) {
		vec3 a = texture(arm_tex, uv).rgb;
		AO = a.r;
		ROUGHNESS = a.g;
	} else {
		ROUGHNESS = rauheit;
	}
	SPECULAR = 0.3;
}
