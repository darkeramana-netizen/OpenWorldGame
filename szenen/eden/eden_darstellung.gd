extends Node3D
## Darstellung des EDEN-Wetters (docs/07-eden.md): Regen und Schnee als Teilchen um die Kamera (sie prallen an einem
## Höhenfeld der Umgebung ab: unter Dächern und in Häusern fällt nichts), Nebeldichte nach Wetterlage. Licht und Himmel
## dämpft szenen/welt/tageslicht.gd nach der Bewölkung; die Shader lesen die globalen Parameter (eden_wind, eden_naesse,
## eden_schnee, eden_pflanzen, eden_zweigschnee). Die Dachkarte (eden_dachkarte.gd) sagt den Shadern, wo freier Himmel
## ist; sie arbeitet nur bei Nässe oder Schnee. Unter Tage (autoload/klang.gd) bleiben Teilchen und Nebel aus.

const REGEN_MENGE := 7000
const SCHNEE_MENGE := 4000
const DACHKARTE := preload("res://szenen/eden/eden_dachkarte.gd")
## Tropfen nehmen das Licht des Himmels an und blenden vor der Kamera aus (Schnee bleibt beim festen Weiß)
const REGEN_SHADER := preload("res://szenen/eden/regen.gdshader")

var _regen: GPUParticles3D
var _schnee: GPUParticles3D
var _hoehenfeld: GPUParticlesCollisionHeightField3D
var dachkarte: Node
var _we: WorldEnvironment
var _umgebung: Environment
var _nebel_basis := -1.0
var _lichtnebel_basis := -1.0


func _ready() -> void:
	_regen = _teilchen(REGEN_MENGE, 1.4, Vector2(0.012, 0.55), Color(0.72, 0.76, 0.84, 0.32), false)
	_regen.name = "Regen"
	_schnee = _teilchen(SCHNEE_MENGE, 7.0, Vector2(0.035, 0.035), Color(0.95, 0.96, 1.0, 0.85), true)
	_schnee.name = "Schnee"
	_hoehenfeld = GPUParticlesCollisionHeightField3D.new()
	_hoehenfeld.name = "Daecher"
	_hoehenfeld.size = Vector3(70, 50, 70)
	_hoehenfeld.resolution = GPUParticlesCollisionHeightField3D.RESOLUTION_256
	_hoehenfeld.follow_camera_enabled = true
	add_child(_hoehenfeld)
	dachkarte = DACHKARTE.new()
	dachkarte.name = "Dachkarte"
	add_child(dachkarte)


func _teilchen(menge: int, dauer: float, groesse: Vector2, farbe: Color, schnee: bool) -> GPUParticles3D:
	var t := GPUParticles3D.new()
	t.amount = menge
	t.lifetime = dauer
	t.preprocess = dauer
	t.visibility_aabb = AABB(Vector3(-35, -30, -35), Vector3(70, 60, 70))
	t.emitting = false
	var p := ParticleProcessMaterial.new()
	p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(28, 0.5, 28)
	p.direction = Vector3(0, -1, 0)
	p.spread = 4.0 if not schnee else 25.0
	p.initial_velocity_min = 14.0 if not schnee else 0.8
	p.initial_velocity_max = 18.0 if not schnee else 1.6
	p.gravity = Vector3(0, -9.8, 0) if not schnee else Vector3(0, -0.6, 0)
	if schnee:
		p.turbulence_enabled = true
		p.turbulence_noise_strength = 0.6
		p.turbulence_influence_min = 0.05
		p.turbulence_influence_max = 0.15
	p.collision_mode = ParticleProcessMaterial.COLLISION_HIDE_ON_CONTACT
	t.process_material = p
	var quad := QuadMesh.new()
	quad.size = groesse
	if not schnee:
		var r := ShaderMaterial.new()
		r.shader = REGEN_SHADER
		r.set_shader_parameter("deckkraft", farbe.a)
		quad.material = r
		t.draw_pass_1 = quad
		add_child(t)
		return t
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = farbe
	m.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y if not schnee else BaseMaterial3D.BILLBOARD_ENABLED
	m.billboard_keep_scale = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	quad.material = m
	t.draw_pass_1 = quad
	add_child(t)
	return t


func _process(_delta: float) -> void:
	var eden := get_parent()
	var z: Dictionary = eden.get("hier")
	if z.is_empty():
		return
	var vp := get_viewport()
	var kamera := vp.get_camera_3d() if vp != null else null
	if kamera == null:
		_regen.emitting = false
		_schnee.emitting = false
		return
	dachkarte.aktiv = float(z["naesse"]) > 0.01 or float(z["schneedecke"]) > 0.01
	var klang := get_node_or_null("/root/Klang")
	var unter_tage: float = float(klang.get("_unter_tage")) if klang != null else 0.0
	var draussen := 1.0 - unter_tage
	var oben := kamera.global_position + Vector3.UP * 14.0
	var w: Vector3 = z["wind"]
	# Regen: Menge nach Stärke, schräg im Wind
	var regen := float(z["regen"]) * draussen
	_regen.emitting = regen > 0.02
	if _regen.emitting:
		_regen.amount_ratio = clampf(regen * 1.2, 0.05, 1.0)
		_regen.global_position = oben + Vector3(w.x, 0, w.z) * -0.6
		(_regen.process_material as ParticleProcessMaterial).gravity = Vector3(w.x * 0.9, -9.8, w.z * 0.9)
	var schnee := float(z["schnee"]) * draussen
	_schnee.emitting = schnee > 0.02
	if _schnee.emitting:
		_schnee.amount_ratio = clampf(schnee * 1.2, 0.05, 1.0)
		_schnee.global_position = oben + Vector3(w.x, 0, w.z) * -2.5
		(_schnee.process_material as ParticleProcessMaterial).gravity = Vector3(w.x * 0.35, -0.6, w.z * 0.35)
	_nebel(z, draussen)


## Nebeldichte nach Wetterlage (Grundwerte der Szene einmal merken)
func _nebel(z: Dictionary, draussen: float) -> void:
	if _we == null or not is_instance_valid(_we) or not _we.is_inside_tree():
		_umgebung = null
		var we := get_tree().root.find_children("*", "WorldEnvironment", true, false)
		if we.is_empty():
			return
		_we = we[0]
		_umgebung = _we.environment
		if _umgebung == null:
			return
		_nebel_basis = _umgebung.fog_density
		_lichtnebel_basis = _umgebung.volumetric_fog_density
	if _umgebung == null:
		return
	var dicht := (float(z["nebel"]) * 14.0 + float(z["niederschlag"]) * 2.5) * draussen
	_umgebung.fog_density = _nebel_basis * (1.0 + dicht)
	if _umgebung.volumetric_fog_enabled:
		_umgebung.volumetric_fog_density = _lichtnebel_basis * (1.0 + dicht * 0.5)
