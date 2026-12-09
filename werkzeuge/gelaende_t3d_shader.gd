extends SceneTree
## Erzeugt szenen/welt/gelaende_t3d_eden.gdshader: den Shader von Terrain3D mit unseren Einstellungen (doppelter
## Maßstab, Makrovariation, Projektion an Steilwänden, kein Hintergrund) und dazu das Wetter von EDEN am Boden
## (docs/g1-gelaende.md, Schritt 4):
## - Nässe dunkelt und glättet; Pfützen stehen in den Vertiefungen der Lagen (Fugen im Pflaster, Spuren im Weg,
##   Mulden zwischen Steinen: Höhenkarte der Lage) und zuerst in Senken des Geländes (Farbkarte von ATLAS, Alpha).
## - Schnee legt sich zuerst auf die Erhebungen der Struktur und auf flache Stellen, an Hängen nicht.
## - Jahreszeit: Grün welkt im Winter und in dürren Sommern zu Stroh, im Frühling helles junges Grün.
## - Unter Dächern (EDEN-Dachkarte) bleibt der Boden trocken und schneefrei.
## Neu erzeugen, wenn Terrain3D aktualisiert wird:
##   godot --headless --path . --script res://werkzeuge/gelaende_t3d_shader.gd

const ZIEL := "res://szenen/welt/gelaende_t3d_eden.gdshader"
const ANKER := "\t// Apply PBR"

const UNIFORMS := """
// EDEN (autoload/eden.gd): Wetter, Jahreszeit, Dachkarte
global uniform float eden_naesse;
global uniform float eden_schnee;
global uniform vec4 eden_pflanzen;
#include "res://szenen/eden/eden_dach.gdshaderinc"

"""

const WETTER := """	// --- EDEN: Wetter am Boden (werkzeuge/gelaende_t3d_shader.gd) ---
	{
		float frei = eden_frei(v_vertex);
		float struktur = mat.albedo_height.a;                         // Höhe der Lage: 0 Fuge/Mulde, 1 Erhebung
		float flach = smoothstep(0.8, 0.96, w_normal.y);
		float senke = clamp((0.5 - color_map.a) * 4.0, 0.0, 1.0);     // ATLAS: feuchte Senken
		float flecken = texture(noise_texture, uv * 0.004 + vec2(0.31, 0.77)).r;
		// Jahreszeit: grüne Lagen welken, im Frühling frisches Grün
		float gruen = clamp((mat.albedo_height.g - max(mat.albedo_height.r, mat.albedo_height.b)) * 8.0, 0.0, 1.0);
		vec3 stroh = vec3(dot(mat.albedo_height.rgb, vec3(0.3, 0.59, 0.11))) * vec3(1.45, 1.18, 0.62);
		float welk = clamp((1.0 - eden_pflanzen.w) * (0.75 + 0.5 * flecken), 0.0, 1.0) * gruen;
		mat.albedo_height.rgb = mix(mat.albedo_height.rgb, stroh, welk * 0.8)
			* mix(vec3(1.0), vec3(1.08, 1.12, 0.9), eden_pflanzen.y * 0.6 * gruen);
		// Nässe
		float n = eden_naesse * frei;
		mat.albedo_height.rgb *= mix(1.0, 0.64, n);
		roughness = mix(roughness, 0.3, n * 0.7);
		specular = mix(specular, 0.5, n);
		// Pfützen: der Wasserspiegel steigt mit der Nässe in den Vertiefungen, in Senken und Flecken zuerst
		float spiegel = n * flach * (0.12 + 0.3 * senke + 0.18 * smoothstep(0.45, 0.75, flecken));
		float pfuetze = clamp((spiegel - struktur) / 0.04, 0.0, 1.0);
		mat.albedo_height.rgb *= mix(1.0, 0.55, pfuetze);
		roughness = mix(roughness, 0.03, pfuetze);
		normal_map = mix(normal_map, vec3(0.5, 0.5, 1.0), pfuetze);
		mat.normal_map_depth = mix(mat.normal_map_depth, 0.0, pfuetze);
		// Schnee: zuerst auf den Erhebungen der Struktur und auf flachen Stellen
		float s_grenze = 1.0 - eden_schnee * 1.6 - (flecken - 0.5) * 0.15;
		float s = smoothstep(s_grenze, s_grenze + 0.12, struktur) * smoothstep(0.55, 0.85, w_normal.y) * frei
			* step(0.001, eden_schnee);
		mat.albedo_height.rgb = mix(mat.albedo_height.rgb, vec3(0.86, 0.88, 0.92), s);
		roughness = mix(roughness, 0.7, s);
		specular = mix(specular, 0.4, s);
		mat.normal_map_depth = mix(mat.normal_map_depth, mat.normal_map_depth * 0.35, s);
		mat.ao = mix(mat.ao, 1.0, s * 0.5);
	}

"""


func _initialize() -> void:
	if not ClassDB.class_exists("Terrain3D"):
		printerr("Terrain3D ist nicht geladen (addons/terrain_3d, einmal --import ausführen).")
		quit(1)
		return
	var t: Node3D = ClassDB.instantiate("Terrain3D")
	t.set("debug_level", 0)
	root.add_child(t)
	await process_frame
	var m: Resource = t.get("material")
	m.set("world_background", 0)          # NONE: außerhalb der Regionen kein Gelände
	m.set("auto_shader_enabled", false)
	m.set("dual_scaling_enabled", true)
	m.set("macro_variation_enabled", true)
	m.set("projection_enabled", true)
	m.set("shader_override_enabled", true)
	await process_frame
	var code: String = (m.get("shader_override") as Shader).code
	var version: String = t.call("get_version")
	t.free()

	var a := code.find("void vertex() {")
	var b := code.find(ANKER)
	if a < 0 or b < a or code.find("color_map") < 0 or code.find("noise_texture") < 0:
		printerr("Der Shader von Terrain3D %s hat einen anderen Aufbau; dieses Werkzeug muss angepasst werden." % version)
		quit(1)
		return
	var kopf := "// ERZEUGT von werkzeuge/gelaende_t3d_shader.gd aus dem Shader von Terrain3D %s, nicht von Hand ändern.\n" % version
	kopf += "// Terrain3D mit doppeltem Maßstab, Makrovariation und Projektion; dazu EDEN: Nässe, Pfützen nach der\n"
	kopf += "// Höhenstruktur der Lagen, Schnee auf Erhebungen, Jahreszeit, trocken unter Dächern.\n"
	var neu := kopf + code.substr(0, a) + UNIFORMS + code.substr(a, b - a) + WETTER + code.substr(b)
	var f := FileAccess.open(ZIEL, FileAccess.WRITE)
	f.store_string(neu)
	f.close()
	print("Geschrieben: %s (%d Zeilen, Terrain3D %s)" % [ZIEL, neu.count("\n"), version])
	quit()
