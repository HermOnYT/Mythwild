class_name Companion
extends Walker
## The lead party creature, walking beside the player.

var player: Player


func _process(delta: float) -> void:
	if not visible: return
	var side := player.body.global_basis.x * (1.1 + body.radius) - player.body.global_basis.z * (.9 + body.radius)
	var to := player.global_position + side - global_position
	to.y = 0
	var d := to.length()
	if d > 22:
		global_position = world.on_ground(player.global_position - player.body.global_basis.z * 3)
		body.dissolve(1, 0, .5)
		return
	step(to / maxf(d, .01) * clampf((d - .7) * 2.4, 0, 8.6) if d > 1.1 or _speed > .6 else Vector3.ZERO, delta)
	if d < 1.2 and _speed < .3: face(player.global_position + player.body.global_basis.z * 6, delta * .4)
	if randf() < delta * .05 and _speed < .1: body.once("idle2")
