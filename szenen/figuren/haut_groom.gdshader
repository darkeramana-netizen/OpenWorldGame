// Haut der Menschen aus dem Figurenbaukasten (PERSONA): Hautfarbe der MakeHuman-Haut, dazu je Figur Wetter, Alter
// und Arbeit (Musterecke Menschen, 11.12.2026) und Kopfhaut und Bart aus dem Groom (K5, B2; docs/persona-groom.md).
//   zonen_tex       Zonen im UV des Körpers (werkzeuge/persona_haut.py): R Sonne (Gesicht, Hals, Hände, Unterarme),
//                   G Röte (Nase, Wangen, Ohren), B Glanz (Stirn, Nase, Lippen), A Hände
//   braeune         Wetter: Gesicht, Hals und Hände dunkler und wärmer, fleckig wie echte Bräune
//   roete           Röte an Nase, Wangen und Ohren (Wind, Kälte, Feuer, Wein)
//   schmutz         Erde und Ruß an den Händen, dort auch rauer
//   falten          Relief aus der Haut selbst: die Hochpassanteile der Farbtextur (Falten, Poren der Vorlage) als
//                   Höhen, über Bildschirmableitungen auf die Normale gelegt (keine Tangenten, keine eigene Karte);
//                   bei Alten stärker
//   muskel_tex      Muskelrelief im UV (werkzeuge/persona_muskeln.py): R Mann, G Frau, 0,5 = 0, ±1 = ±MUSKEL_H;
//                   muskel_mann / muskel_frau: Stärke je Figur aus Muskeln, Fett und Geschlecht
//                   (PersonaBau.muskelrelief), als Höhe wie die Falten auf die Normale gelegt
//   genital_tex     Genitalien (Menschenmodell M4, werkzeuge/persona_genitalien.py): RGB Tönung, A Höhe (±genital_hoehe)
//                   über dem Feld genital_feld (Ursprung, Größe) im UV; nur im Material des Anhangs gesetzt, Stärke
//                   über die Eckfarbe R; Eckfarbe A: Körperhaar erlaubt (der Körper hat keine Eckfarben: weiß)
//   kopfhaut_maske  Wurzeln und Flaum der Groom-Frisur (K5), Farbe = Haarfarbe × kopfhaut_ton
//   bart_maske      Stoppeln und Kurzbart (B2): Schäfte auf der Haut und unter ihr, Farbe = Bartfarbe
//   koerperhaar_maske  Körperbehaarung (Menschenmodell M3, werkzeuge/persona_koerperhaar.py), jedes Haar gezeichnet:
//                   R Deckung Mann, G Rang Mann, B Deckung Frau, A Rang Frau. Sichtbar sind die Haare mit Rang unter
//                   koerperhaar (Behaarung der Figur, PersonaBau.koerperhaar); koerperhaar_geschlecht mischt Mann
//                   und Frau, Farbe = Haarfarbe × Ton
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
uniform sampler2D koerperhaar_maske : hint_default_black, filter_linear_mipmap_anisotropic;
uniform float koerperhaar : hint_range(0.0, 1.0) = 0.0;
uniform float koerperhaar_geschlecht : hint_range(0.0, 1.0) = 1.0;
uniform vec3 koerperhaar_farbe : source_color = vec3(0.0);
uniform sampler2D zonen_tex : hint_default_black, filter_linear_mipmap;
uniform float braeune : hint_range(0.0, 1.0) = 0.0;
uniform float roete : hint_range(0.0, 1.0) = 0.0;
uniform float schmutz : hint_range(0.0, 1.0) = 0.0;
uniform float falten : hint_range(0.0, 2.0) = 0.0;
uniform sampler2D muskel_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform float muskel_mann : hint_range(0.0, 1.5) = 0.0;
uniform float muskel_frau : hint_range(0.0, 1.5) = 0.0;
const float MUSKEL_H = 0.006;
uniform sampler2D genital_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform vec4 genital_feld = vec4(0.0);
uniform float genital_hoehe = 0.0012;

float _hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

// weiches Rauschen im UV (Bräune und Schmutz sind nie gleichmäßig)
float _rauschen(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(_hash(i), _hash(i + vec2(1.0, 0.0)), f.x), mix(_hash(i + vec2(0.0, 1.0)), _hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float _hell(vec3 c) {
	return dot(c, vec3(0.3, 0.59, 0.11));
}

void fragment() {
	vec3 a = texture(albedo_tex, UV).rgb;
	// Genitalien (M4): Detailtextur über ihrem Feld im UV, Stärke aus der Eckfarbe R (am Übergang zur Haut 0)
	float gh = 0.0;
	if (genital_feld.z > 0.0) {
		// beim Netz der Genitalien liegt das UV ganz im Feld; am Körper (Vulva) nur die Schamgegend
		vec2 gu = (UV - genital_feld.xy) / genital_feld.zw;
		if (gu.x >= 0.0 && gu.y >= 0.0 && gu.x <= 1.0 && gu.y <= 1.0) {
			vec4 gt = texture(genital_tex, gu);
			a *= mix(vec3(1.0), gt.rgb, COLOR.r);
			gh = (gt.a * 2.0 - 1.0) * genital_hoehe * COLOR.r;
		}
	}
	vec4 z = texture(zonen_tex, UV);
	float fleck = _rauschen(UV * 38.0) * 0.6 + _rauschen(UV * 110.0) * 0.4;
	// Wetter: gebräunt (dunkler, wärmer), fleckig
	float sonne = z.r * braeune * (0.7 + 0.6 * fleck);
	// (gebräunte Haut wird vor allem dunkler; ein starker Farbzug nach Gelb-Rot wirkte im Bild orange, X4c)
	a = mix(a, a * vec3(0.8, 0.72, 0.66), clamp(sonne, 0.0, 1.0) * 0.8);
	// Röte (die Maske ist an Wangen und Nase schwach, darum verstärkt)
	float rot = clamp(z.g * 2.2, 0.0, 1.0) * roete * (0.8 + 0.4 * fleck);
	a = mix(a, a * vec3(1.0, 0.82, 0.8), rot * 0.75);
	// Hände: Erde und Ruß in Flecken, in Falten mehr (dunkle Stellen der Vorlage)
	float dreck = z.a * schmutz * smoothstep(0.25, 0.75, _rauschen(UV * 70.0) + (0.5 - _hell(a) * 1.5) * 0.4);
	a = mix(a, vec3(0.05, 0.04, 0.03), dreck * 0.55);
	float kh = texture(kopfhaut_maske, UV).r;
	float bm = texture(bart_maske, UV).r;
	a = mix(a, kopfhaut_farbe, kh);
	a = mix(a, bart_farbe, bm);
	// Körperhaar: nur Haare mit Rang unter der Behaarung der Figur (weicher Übergang, damit die Dichte stetig wächst)
	float kk = 0.0;
	if (koerperhaar > 0.0) {
		vec4 km = texture(koerperhaar_maske, UV);
		float sm = km.r * (1.0 - smoothstep(koerperhaar - 0.04, koerperhaar + 0.04, km.g));
		float sf = km.b * (1.0 - smoothstep(koerperhaar - 0.04, koerperhaar + 0.04, km.a));
		kk = clamp(mix(sf, sm, koerperhaar_geschlecht) * 1.2, 0.0, 1.0) * COLOR.a;
		a = mix(a, koerperhaar_farbe, kk);
	}
	// Sättigung deckeln: Hautfarben bleiben bei Tageslicht gedämpft (MakeHuman-Vorlagen und Wetter zusammen trieben
	// sie ins Orange, X4c)
	float l = _hell(a);
	vec3 farbe = a - vec3(l);
	float satt = max(max(abs(farbe.r), abs(farbe.g)), abs(farbe.b)) / max(l, 0.02);
	a = vec3(l) + farbe * min(1.0, 0.6 / max(satt, 1e-4));
	ALBEDO = a;
	ROUGHNESS = clamp(rauheit - 0.16 * z.b + 0.15 * dreck, 0.3, 1.0);
	// Relief aus dem Hochpass der Farbe (Falten dunkel = tiefer), Ableitung nach Mikkelsen (Bump ohne Tangenten)
	if (falten > 0.0 || muskel_mann + muskel_frau > 0.0 || genital_feld.z > 0.0) {
		// Höhe in Metern: ein Helligkeitsunterschied von 0,1 sind etwa 0,15 mm. Die feinste Stufe (Poren, Rauschen der
		// Vorlage) bleibt draußen: sie machte die Haut im Bild körnig und rau wie Leder (X4c); nur Falten zählen
		float h = (_hell(textureLod(albedo_tex, UV, 1.5).rgb) - _hell(textureLod(albedo_tex, UV, 4.0).rgb)) * 0.0015 * falten;
		// Muskeln: große Formen, sie bleiben auch in der Ferne (eigene Ausblendung unten)
		vec2 mk = texture(muskel_tex, UV).rg * 2.0 - 1.0;
		float hm = (mk.r * muskel_mann + mk.g * muskel_frau) * MUSKEL_H;
		vec3 dpdx = dFdx(VERTEX);
		vec3 dpdy = dFdy(VERTEX);
		vec3 r1 = cross(dpdy, NORMAL);
		vec3 r2 = cross(NORMAL, dpdx);
		float det = dot(dpdx, r1);
		// in der Ferne (ein Bildpunkt deckt viele Texel) ausblenden, sonst flimmert es; die Muskeln später
		float nah = 1.0 - smoothstep(1.5, 5.0, -VERTEX.z);
		float nah_m = 1.0 - smoothstep(8.0, 25.0, -VERTEX.z);
		float hg = h * nah + hm * nah_m + gh * (1.0 - smoothstep(2.0, 8.0, -VERTEX.z));
		vec3 grad = sign(det) * (dFdx(hg) * r1 + dFdy(hg) * r2);
		NORMAL = normalize(abs(det) * NORMAL - grad);
	}
	// Haar streut das Licht nicht wie Haut: Wo die Masken Haar zeigen, weniger Subsurface Scattering (sonst verwischt
	// die Streuung im Bild das Licht der Haut über die feinen Haare, und der Bart wirkt hautfarben)
	SSS_STRENGTH = sss_staerke * (1.0 - kh) * (1.0 - bm) * (1.0 - kk);
}
