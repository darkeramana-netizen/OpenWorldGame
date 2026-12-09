// Himmel (Stufe L2, docs/stil-vorgabe.md): Verlauf aus der Stimmung (daten/stimmung.json), farbige Dämmerung nach
// Richtung (warm zur Sonne, gegenüber der rosa Gegenschein über dem bläulichen Erdschatten), Sonne mit Hof, Mond und
// Sterne, Wolken auf einer Schicht in der Höhe, von der Sonne angestrahlt: helle Lichtseite, dunkle dicke Unterseiten,
// Silberrand gegen die Sonne. Menge und Zug der Wolken kommen von EDEN (Bewölkung, Wind).
// Die Werte setzt szenen/welt/tageslicht.gd in jedem Bild (Wolkenzug aus dem Wind von EDEN).
shader_type sky;
render_mode use_debanding;


// Verlauf und Boden (Stimmung)
uniform vec3 himmel_oben : source_color = vec3(0.13, 0.3, 0.64);
uniform vec3 himmel_horizont : source_color = vec3(0.56, 0.68, 0.84);
uniform vec3 boden : source_color = vec3(0.1, 0.12, 0.14);
uniform float verlauf_kurve = 0.45;            // < 1: das Blau reicht weit herunter
// Sonne und Mond (Richtung zur Lichtquelle, Farbe mal Stärke)
uniform vec3 sonne_richtung = vec3(0.0, 0.5, -0.86);
uniform vec3 sonne_farbe = vec3(1.0, 0.94, 0.84);
uniform float sonne_scheibe = 24.0;            // Helligkeit der Scheibe
uniform float sonne_groesse = 0.9995;          // Kosinus des Scheibenrands (etwa 1,8°)
uniform vec3 mond_richtung = vec3(0.5, 0.6, 0.6);
uniform vec3 mond_farbe = vec3(0.6, 0.7, 0.9);
// Dämmerung: 0 am Tag und nachts, 1 mit der Sonne am Horizont
uniform float daemmerung = 0.0;
uniform vec3 gegenschein : source_color = vec3(0.62, 0.48, 0.6);   // Venusgürtel
uniform vec3 erdschatten : source_color = vec3(0.3, 0.36, 0.5);
// Wolken
uniform float wolken_menge : hint_range(0.0, 1.0) = 0.4;   // EDEN: Bewölkung
uniform float bedeckt : hint_range(0.0, 1.0) = 0.0;        // geschlossene Decke (Regen, Nebel)
uniform vec3 wolken_licht : source_color = vec3(1.0, 1.0, 1.0);   // Farbe der beleuchteten Seite (Stimmung)
uniform vec3 wolken_decke : source_color = vec3(0.55, 0.58, 0.63); // Farbe der geschlossenen Decke
uniform vec2 wolken_versatz = vec2(0.0);       // vom Wind verschoben (tageslicht.gd)
uniform float wolken_massstab = 0.00045;       // Zellen je Meter auf der Wolkenschicht
uniform float wolken_hoehe = 1800.0;           // Meter
uniform float nacht : hint_range(0.0, 1.0) = 0.0;          // Sterne


float zufall(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float wert_rauschen(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(zufall(i), zufall(i + vec2(1.0, 0.0)), u.x),
		mix(zufall(i + vec2(0.0, 1.0)), zufall(i + vec2(1.0, 1.0)), u.x), u.y);
}

// Wolkenform: große Ballen (wenige Oktaven gedreht), ausgefranste Ränder (feine Oktaven)
float fbm(vec2 p, int oktaven) {
	float s = 0.0;
	float a = 0.5;
	mat2 dreh = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8));
	for (int i = 0; i < oktaven; i++) {
		s += a * wert_rauschen(p);
		p = dreh * p * 2.03 + vec2(1.7, 9.2);
		a *= 0.5;
	}
	return s;
}

float dichte(vec2 p, int oktaven) {
	float abdeckung = mix(0.18, 0.95, wolken_menge);
	float f = fbm(p, oktaven);
	// ausgedehnte Ballen statt gleichmäßiger Flecken: Grundform mit großen Zellen
	f = f * 0.75 + wert_rauschen(p * 0.25 + vec2(3.1, 7.7)) * 0.35;
	return smoothstep(1.0 - abdeckung, 1.0 - abdeckung + 0.32, f);
}

// Henyey-Greenstein: Streuung nach vorn (Silberrand, Hof um die Sonne)
float phase(float c, float g) {
	float g2 = g * g;
	return (1.0 - g2) / (4.0 * PI * pow(1.0 + g2 - 2.0 * g * c, 1.5));
}

void sky() {
	vec3 d = normalize(EYEDIR);
	vec3 l = normalize(sonne_richtung);
	float c_sonne = dot(d, l);
	bool fein = !AT_CUBEMAP_PASS;

	// --- Verlauf mit farbiger Dämmerung ---
	float oben = pow(clamp(d.y, 0.0, 1.0), verlauf_kurve);
	vec2 dxz = length(d.xz) > 1e-4 ? normalize(d.xz) : vec2(1.0, 0.0);
	vec2 lxz = length(l.xz) > 1e-4 ? normalize(l.xz) : vec2(1.0, 0.0);
	float zur_sonne = dot(dxz, lxz) * 0.5 + 0.5;            // 1 zur Sonne, 0 abgewandt
	vec3 horizont = himmel_horizont;
	// abgewandt: der Horizont kühlt, darüber ein rosa Band (Gegenschein), am Horizont der blaue Erdschatten
	float gegen = daemmerung * (1.0 - zur_sonne);
	float hell = max(dot(himmel_horizont, vec3(0.299, 0.587, 0.114)), 0.02);
	vec3 band = gegenschein * hell * 1.15;
	vec3 schatten = erdschatten * hell * 0.9;
	horizont = mix(horizont, mix(schatten, band, smoothstep(0.02, 0.14, d.y)), gegen * 0.85);
	// zur Sonne hin wärmer und heller
	horizont *= 1.0 + daemmerung * pow(zur_sonne, 4.0) * 0.35;
	vec3 farbe = mix(horizont, himmel_oben, oben);
	// Hof um die Sonne (Dunst): am Tag weiß-golden, in der Dämmerung kräftig orange
	farbe += sonne_farbe * (phase(c_sonne, 0.76) * 0.06 + phase(c_sonne, 0.2) * 0.25 * daemmerung) * (1.0 - bedeckt * 0.8);

	// Nacht: Sterne (nur oben, nicht durch Wolken)
	vec3 sterne = vec3(0.0);
	if (fein && nacht > 0.01 && d.y > 0.0) {
		vec2 sp = d.xz / (d.y + 0.35) * 220.0;
		float z = zufall(floor(sp));
		vec2 m = fract(sp) - 0.5;
		float punkt = smoothstep(0.08, 0.0, length(m)) * step(0.985, z);
		sterne = vec3(punkt * (z - 0.985) * 70.0) * nacht * smoothstep(0.0, 0.25, d.y);
	}

	// Sonne und Mond als Scheiben
	vec3 scheiben = vec3(0.0);
	scheiben += sonne_farbe * sonne_scheibe * smoothstep(sonne_groesse - 0.00015, sonne_groesse, c_sonne);
	float c_mond = dot(d, normalize(mond_richtung));
	scheiben += mond_farbe * 1.6 * smoothstep(0.99955, 0.9997, c_mond) * nacht;

	// --- Wolken ---
	float durch = 1.0;          // wie viel vom Himmel dahinter durchscheint
	vec3 wolken = vec3(0.0);
	if (d.y > 0.0) {
		vec2 p = d.xz / (d.y + 0.06) * wolken_hoehe * wolken_massstab + wolken_versatz;
		int okt = fein ? 6 : 3;
		float dn = dichte(p, okt);
		if (dn > 0.001) {
			// Selbstschatten: Dichte auf dem Weg zur Sonne (in der Schicht)
			float weg = 0.0;
			if (fein) {
				vec2 schritt = l.xz / max(l.y + 0.15, 0.15) * 0.06;
				for (int i = 1; i <= 3; i++) {
					weg += dichte(p + schritt * float(i), 4);
				}
			} else {
				weg = dn * 2.0;
			}
			float licht = exp(-weg * 1.1);
			// Licht von der Sonne (gedämpft durch die Dicke), Grundlicht vom Himmel (oben blau, unten dunkler)
			vec3 sonne_auf = wolken_licht * sonne_farbe * (licht * 0.9 + 0.1);
			vec3 umgebung = mix(himmel_horizont, himmel_oben, 0.5) * 0.55 * mix(1.0, 0.6, dn);
			vec3 w = umgebung + sonne_auf * 0.75;
			// Silberrand: dünne Ränder gegen die Sonne leuchten auf
			float rand = dn * (1.0 - dn) * 4.0;
			w += sonne_farbe * wolken_licht * phase(c_sonne, 0.65) * rand * 1.4 * licht;
			// dicke Wolken haben dunklere Unterseiten
			w *= mix(1.0, 0.72, smoothstep(0.55, 1.0, dn) * (1.0 - licht));
			// zum Horizont hin im Dunst auflösen
			float ferne = smoothstep(0.0, 0.16, d.y);
			float deck = dn * ferne;
			wolken = w * deck;
			durch = 1.0 - deck;
		}
	}
	// geschlossene Decke bei Regen und Nebel: graue, leicht gegliederte Fläche bis zum Horizont
	if (bedeckt > 0.0) {
		float struktur = d.y > 0.0 ? fbm(d.xz / (d.y + 0.1) * 0.9 + wolken_versatz * 0.6, fein ? 4 : 2) : 0.5;
		vec3 decke = wolken_decke * mix(0.82, 1.08, struktur) * mix(0.9, 1.0, clamp(d.y * 3.0, 0.0, 1.0));
		float b = bedeckt * smoothstep(-0.05, 0.05, d.y);
		wolken = mix(wolken, decke, b);
		durch = mix(durch, 0.0, b);
		farbe = mix(farbe, decke, bedeckt * 0.6);
	}

	vec3 himmel = (farbe + sterne + scheiben) * durch + wolken;
	// unter dem Horizont: Boden (fernes Meer, Ebene), am Horizont weich übergeblendet
	COLOR = mix(boden, himmel, smoothstep(-0.03, 0.01, d.y));
}
