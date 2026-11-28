// EDEN Dachkarte (szenen/eden/eden_dachkarte.gd): Höhe der obersten festen Fläche je halbem Meter um die Kamera,
// ringförmig gespeichert (die Textur wiederholt sich alle eden_dach_rahmen.z Meter).
// eden_dach_rahmen: x, z Ursprung des gültigen Fensters (Meter), z Größe, w 1 wenn die Karte arbeitet
global uniform sampler2D eden_dach : filter_nearest, repeat_enable;
global uniform vec4 eden_dach_rahmen;

// 1 unter freiem Himmel, 0 unter einem Dach (außerhalb der Karte: frei)
float eden_frei(vec3 welt) {
	if (eden_dach_rahmen.w < 0.5) {
		return 1.0;
	}
	vec2 rel = welt.xz - eden_dach_rahmen.xy;
	if (rel.x < 0.0 || rel.y < 0.0 || rel.x >= eden_dach_rahmen.z || rel.y >= eden_dach_rahmen.z) {
		return 1.0;
	}
	float oben = texture(eden_dach, welt.xz / eden_dach_rahmen.z).r;
	return 1.0 - step(welt.y + 0.3, oben);
}
