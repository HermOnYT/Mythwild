class_name Viewer
extends SubViewportContainer
## Turntable for one creature; drag to spin.

var _vp := SubViewport.new()
var _pivot := Node3D.new()
var _cam := Camera3D.new()
var _spin := .4
var creature: Creature


func _init(s: Vector2) -> void:
	custom_minimum_size = s
	stretch = true
	_vp.own_world_3d = true
	_vp.transparent_bg = true
	_vp.msaa_3d = Viewport.MSAA_4X
	add_child(_vp)
	_vp.add_child(_pivot)
	_vp.add_child(_cam)
	_cam.fov = 30
	for l in [[Vector3(-35, -40, 0), Color("fff0d0"), 1.7], [Vector3(-15, 150, 0), Color("70b8d0"), .9]]:
		var d := DirectionalLight3D.new()
		d.rotation_degrees = l[0]
		d.light_color = l[1]
		d.light_energy = l[2]
		_vp.add_child(d)
	var e := WorldEnvironment.new()
	e.environment = Environment.new()
	e.environment.background_mode = Environment.BG_COLOR
	e.environment.background_color = Color(0, 0, 0, 0)
	e.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.environment.ambient_light_color = Color("b8d0d8")
	e.environment.ambient_light_energy = .55
	e.environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	_vp.add_child(e)


func show_creature(sp: String, variant := false, away := 2.45) -> void:
	if creature: creature.queue_free()
	creature = Creature.create(sp, variant)
	_pivot.add_child(creature)
	_pivot.rotation.y = .5
	var r := maxf(creature.height, creature.radius * 2.0)
	_cam.look_at_from_position(Vector3(0, creature.height * .8, r * away), Vector3(0, creature.height * .47, 0))


func image() -> Image:
	return _vp.get_texture().get_image()


func _process(delta: float) -> void:
	_pivot.rotation.y += _spin * delta


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
		_spin = 0
		_pivot.rotation.y += e.relative.x * .01
	elif e is InputEventMouseButton and e.pressed and e.double_click and creature: creature.once("victory")
