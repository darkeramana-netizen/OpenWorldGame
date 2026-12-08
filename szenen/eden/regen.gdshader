shader_type spatial;
// Regentropfen (eden_darstellung.gd): schmale, senkrecht ausgerichtete Striche, die das Licht des Himmels annehmen
// (hell grau am Tag, dunkel nachts) statt in fester Farbe zu leuchten. Die Enden laufen weich aus, und direkt vor der
// Kamera blenden die Striche aus: Dort wirkten sie im Rundgang (5.12.2026) als breite weiße Balken.
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;

global uniform vec4 himmel_horizont : source_color;
uniform float deckkraft = 0.3;
uniform float helligkeit = 1.1;
// ab dieser Entfernung (Meter) voll sichtbar, darunter ausgeblendet
uniform float nah_aus = 0.6;
uniform float nah_voll = 4.0;

void vertex() {
	// zur Kamera gedreht, aber senkrecht (wie BILLBOARD_FIXED_Y mit erhaltener Größe)
	vec3 y = vec3(0.0, 1.0, 0.0);
	vec3 z = normalize(cross(INV_VIEW_MATRIX[0].xyz, y));
	vec3 x = normalize(cross(y, z));
	mat4 dreh = mat4(vec4(x, 0.0), vec4(y, 0.0), vec4(z, 0.0), MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = VIEW_MATRIX * dreh * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0),
		vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0),
		vec4(0.0, 0.0, 0.0, 1.0));
	MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
}

void fragment() {
	float laengs = smoothstep(0.0, 0.3, UV.y) * smoothstep(1.0, 0.7, UV.y);
	float quer = 1.0 - abs(UV.x * 2.0 - 1.0);
	float nah = smoothstep(nah_aus, nah_voll, length(VERTEX));
	ALBEDO = himmel_horizont.rgb * helligkeit;
	ALPHA = deckkraft * laengs * quer * nah;
}
