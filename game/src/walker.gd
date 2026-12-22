class_name Walker
extends Node3D
## Anything that walks the terrain on its own legs: ground snapping, steering, gait selection.

var world: World
var body: Creature
var data: Dictionary
var _speed := 0.0
var _clock := 0.0
var _blocked := false
var _slope := Vector3.UP


func setup(w: World, c: Dictionary, at: Vector3) -> void:
	world = w
	data = c
	body = Creature.create(c.sp, c.variant)
	add_child(body)
	global_position = w.on_ground(at)
	rotation.y = randf() * TAU


func step(want: Vector3, delta: float) -> void:
	_clock -= delta
	var top := want.length()
	if top > .05:
		var dir := want / top
		if _clock <= 0:  # look ahead a few times a second, not every frame
			_clock = .16
			var from := global_position + Vector3.UP * .8
			var q := PhysicsRayQueryParameters3D.create(from, from + dir * (1.4 + body.radius), 1)
			_blocked = not get_world_3d().direct_space_state.intersect_ray(q).is_empty() or not world.walkable(global_position + dir * 1.6)
		if _blocked: dir = dir.rotated(Vector3.UP, 1.25)
		rotation.y = lerp_angle(rotation.y, atan2(dir.x, dir.z), 1 - exp(-delta * 6))
	_speed = lerpf(_speed, top, 1 - exp(-delta * 5))
	if _speed > .05:
		var next := global_position + basis.z * _speed * delta
		if world.walkable(next) or not world.walkable(global_position): global_position = next
	var y := world.height(global_position.x, global_position.z)
	global_position.y = lerpf(global_position.y, maxf(y, -.2) + body.hover, 1 - exp(-delta * 14))
	_slope = _slope.lerp(world.normal(global_position.x, global_position.z), 1 - exp(-delta * 6))
	var up := (basis.inverse() * _slope).lerp(Vector3.UP, .35).normalized()
	body.quaternion = Quaternion(Vector3.UP, up)
	var size := maxf(body.height, .6)
	if _speed > 2.2 + size * .35: body.loop("run", clampf(_speed / (2.6 + size), .8, 1.7))
	elif _speed > .15: body.loop("walk", clampf(_speed / (.5 + size * .45), .7, 1.9))
	else: body.loop("idle")


func face(p: Vector3, delta := 1.0) -> void:
	var d := p - global_position
	if Vector2(d.x, d.z).length() > .01: rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), 1 - exp(-delta * 6))
