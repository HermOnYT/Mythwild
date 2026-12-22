class_name Player
extends CharacterBody3D
## Third-person explorer: movement, camera, footsteps.

const RUN := 4.8
const SPRINT := 7.6
const SNEAK := 1.7
const JUMP := 5.6
const DEEP := -.95          ## ground lower than this is too deep to wade

var world: World
var body: Creature
var camera: Camera3D
var active := true          ## false while talking, in menus or in battle
var sneaking := false
var yaw := 0.0
var pitch := -.22
var _arm: SpringArm3D
var _pivot := Vector3.ZERO
var _zoom := 4.8
var _step := 0.0
var _foot := 0
var _safe := Vector3.ZERO
var _air := 0.0


func _init(w: World) -> void:
	world = w


func _ready() -> void:
	body = Creature.person("explorer")
	add_child(body)
	var c := CollisionShape3D.new()
	var s := CapsuleShape3D.new()
	s.radius = .32
	s.height = 1.7
	c.shape = s
	c.position.y = .85
	add_child(c)
	floor_max_angle = deg_to_rad(50)
	floor_snap_length = .45
	collision_layer = 2
	_arm = SpringArm3D.new()
	_arm.top_level = true
	var ball := SphereShape3D.new()
	ball.radius = .22
	_arm.shape = ball
	_arm.collision_mask = 1
	add_child(_arm)
	camera = Camera3D.new()
	camera.far = 2600
	camera.near = .08
	_arm.add_child(camera)


func place(p: Vector3, facing := 0.0) -> void:
	global_position = Vector3(p.x, maxf(world.height(p.x, p.z), p.y if p.y > 0 else -99.0) + .1, p.z)
	velocity = Vector3.ZERO
	body.rotation.y = facing
	yaw = facing + PI
	_pivot = global_position + Vector3.UP * 1.5
	_safe = global_position
	reset_physics_interpolation()


func _unhandled_input(e: InputEvent) -> void:
	if not active: return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_look(e.relative * .0026)
	elif e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP: _zoom = maxf(_zoom - .5, 2.4)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN: _zoom = minf(_zoom + .5, 9)


func _look(by: Vector2) -> void:
	by *= Game.settings.sensitivity
	yaw -= by.x
	pitch = clampf(pitch - by.y * (-1 if Game.settings.invert else 1), -1.2, .55)


func _physics_process(delta: float) -> void:
	var stick := Input.get_vector("left", "right", "forward", "back") if active else Vector2.ZERO
	sneaking = active and Input.is_action_pressed("sneak") and is_on_floor()
	var fast := active and Input.is_action_pressed("sprint") and not sneaking
	var top := SNEAK if sneaking else (SPRINT if fast else RUN)
	var wade := clampf(-world.height(global_position.x, global_position.z) / 1.2, 0, 1) if global_position.y < .1 else 0.0
	top *= 1 - wade * .5
	var want := Basis(Vector3.UP, yaw) * Vector3(stick.x, 0, stick.y) * top
	var flat := Vector3(velocity.x, 0, velocity.z)
	flat = flat.lerp(want, 1 - exp(-delta * (11.0 if is_on_floor() else 3.0)))
	flat = _shore(flat, delta)
	velocity = Vector3(flat.x, velocity.y - 15.5 * delta, flat.z)
	if is_on_floor():
		if active and Input.is_action_just_pressed("jump") and not sneaking:
			velocity.y = JUMP
			body.once("jump", false, 1.3)
			Sound.at("step1", global_position, .7)
		elif _air > .35:
			_land()
		_air = 0
		if world.height(global_position.x, global_position.z) > DEEP: _safe = global_position
	else:
		_air += delta
	move_and_slide()
	global_position.x = clampf(global_position.x, -224, 224)
	global_position.z = clampf(global_position.z, -224, 224)
	if global_position.y < -1.6 or global_position.y < world.height(global_position.x, global_position.z) - 2:
		place(_safe, body.rotation.y)
		Sound.play("splash0")
	_animate(flat.length(), stick, delta, wade)
	RenderingServer.global_shader_parameter_set("player_pos", global_position)


func _shore(v: Vector3, delta: float) -> Vector3:
	if global_position.y > .3: return v
	var p := global_position
	var ahead := func(d: Vector3) -> bool:
		var q := p + d.normalized() * (.35 + d.length() * delta)
		var h := world.height(q.x, q.z)
		return h > DEEP or h > world.height(p.x, p.z)
	if ahead.call(v): return v
	for w in [Vector3(v.x, 0, 0), Vector3(0, 0, v.z)]:
		if w.length() > .01 and ahead.call(w): return w
	return Vector3.ZERO


func _land() -> void:
	Sound.at("step2", global_position, 1.0, .8)
	Fx.burst(get_parent(), global_position + Vector3.UP * .1, ["8a7858", "c8b898"], 8, {"speed": 1.6, "size": .35, "kind": "puff", "add": false, "glow": 1.0, "spread": 85.0, "gravity": .4, "life": .6})


func _animate(speed: float, stick: Vector2, delta: float, wade: float) -> void:
	if stick.length() > .1 and speed > .3:
		var v := Vector3(velocity.x, 0, velocity.z)
		body.rotation.y = lerp_angle(body.rotation.y, atan2(v.x, v.z), 1 - exp(-delta * 12))
	if _air > .5: body.loop("fall")
	elif sneaking: body.loop("sneak" if speed > .3 else "sneakidle", maxf(speed / .9, .8))
	elif speed > 2.4: body.loop("run", clampf(speed / 3.4, 1.0, 1.9))
	elif speed > .25: body.loop("walk", clampf(speed / .8, .9, 2))
	else: body.loop("idle")
	if is_on_floor() and speed > .4:
		_step += speed * delta
		if _step > (1.15 if speed > 2.4 else .75):
			_step = 0
			_foot = (_foot + 1) % 4
			if wade > .05:
				Sound.at("splash%d" % _foot, global_position, .5, randf_range(.9, 1.1))
				Fx.ring(get_parent(), Vector3(global_position.x, .04, global_position.z), Color(.8, .95, 1), 1.6, .7)
			else: Sound.at("step%d" % _foot, global_position, .18 if sneaking else .45, randf_range(.9, 1.1))


func _process(delta: float) -> void:
	if active:
		var r := Input.get_vector("look_left", "look_right", "look_up", "look_down")
		_look(r * delta * 2.6)
	var goal := global_position + Vector3.UP * (1.05 if sneaking else 1.5)
	_pivot = _pivot.lerp(goal, 1 - exp(-delta * 14))
	_arm.global_position = _pivot + Basis(Vector3.UP, yaw) * Vector3(.35, 0, 0)
	_arm.global_rotation = Vector3(pitch, yaw, 0)
	_arm.spring_length = lerpf(_arm.spring_length, _zoom, 1 - exp(-delta * 8))
	var rush := clampf((Vector2(velocity.x, velocity.z).length() - RUN) / (SPRINT - RUN), 0, 1)
	camera.fov = lerpf(camera.fov, Game.settings.fov + rush * 7, 1 - exp(-delta * 5))
	body.param("dissolve", smoothstep(1.3, .6, _arm.get_hit_length()) * .7)  # never fill the screen with our own back
