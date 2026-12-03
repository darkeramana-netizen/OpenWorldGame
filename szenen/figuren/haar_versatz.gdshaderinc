// Bewegtes Haar (Figurenbaukasten, Stufe 3): Das Engine-Modul (HaarStraenge) rechnet die Leithaare und gibt je Bild
// ihren Versatz gegen die Ruhelage (Weltraum) als leit_versatz (Breite: Punkte je Leithaar, Höhe: Leithaare). Jede
// Ecke folgt ihrem Leithaar (daten.y, CUSTOM0) an ihrer Stelle (daten.x, 0 Wurzel … 1 Spitze); daten.w = 1 markiert
// gültige Daten (Formen ohne Daten bleiben still); physik 0 = still. CUSTOM0 statt Eckfarbe: die hat nur 8 Bit.
uniform sampler2D leit_versatz : filter_nearest, repeat_disable;
uniform int leit_punkte = 0;
uniform float physik = 0.0;

vec3 haar_versatz(vec4 daten, mat4 modell) {
	if (physik <= 0.0 || leit_punkte < 2 || daten.w < 0.5) {
		return vec3(0.0);
	}
	ivec2 groesse = textureSize(leit_versatz, 0);
	int h = int(round(daten.y));
	if (h < 0 || h >= groesse.y || groesse.x != leit_punkte) {
		return vec3(0.0);
	}
	float s = clamp(daten.x, 0.0, 1.0) * float(leit_punkte - 1);
	int k0 = min(int(floor(s)), leit_punkte - 2);
	float f = s - float(k0);
	vec3 d = mix(texelFetch(leit_versatz, ivec2(k0, h), 0).xyz, texelFetch(leit_versatz, ivec2(k0 + 1, h), 0).xyz, f);
	// gegen kaputte Werte und Sprünge (sie würden das Bild aufhängen bzw. Haar durch die Welt ziehen)
	if (any(isnan(d)) || any(isinf(d)) || length(d) > 1.0) {
		return vec3(0.0);
	}
	return (inverse(modell) * vec4(d, 0.0)).xyz * physik;
}
