class_name Wild
extends Walker
## A wild creature. Temper decides how it reacts: calm ignores, shy flees, bold comes to look, fierce charges.

signal met(w: Wild)
enum {REST, ROAM, ALERT, FLEE, CHASE}

var player: Player
var state := REST
var frozen := false
var _t := 0.0
var _goal := Vector3.ZERO
var _mark: Label3D


func _ready() -> void:
	_t = randf_range(1, 5)
	_goal = global_position
	_mark = Label3D.new()
	_mark.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_mark.font = Kit.HEAD
	_mark.font_size = 110
	_mark.outline_size = 24
	_mark.outline_modulate = Color("0f1f1d")
	_mark.pixel_size = .006
	_mark.position.y = body.height + .55
	_mark.no_depth_test = true
	_mark.visible = false
	add_child(_mark)
	body.dissolve(1, 0, .8)


func aware() -> bool:
	return state in [ALERT, FLEE, CHASE]


func _mood(s: int, time: float, sign_text := "", color := Color.WHITE) -> void:
	state = s
	_t = time
	_mark.visible = sign_text != ""
	_mark.text = sign_text
	_mark.modulate = color


func _process(delta: float) -> void:
	if frozen: return
	_t -= delta
	var to := player.global_position - global_position
	var flat := Vector3(to.x, 0, to.z)
	var d := flat.length()
	if d > 90: return  # too far to matter; the spawner recycles it
	var temper: String = Rules.species[data.sp].temper
	var can: bool = player.active and not Game.lead().is_empty()
	if can and d < body.radius + 1.0 and absf(to.y) < 2.5:
		met.emit(self)
		return
	var sense := 13.0 * (.38 if player.sneaking else (1.25 if player.velocity.length() > 6 else 1.0))
	if flat.normalized().dot(basis.z) < -.2: sense *= .6  # it is facing away
	match state:
		REST, ROAM:
			if can and d < sense and temper != "calm":
				_mood(ALERT, .9, "!", Color("f0b94a"))
				body.cry()
			elif state == ROAM:
				var go := _goal - global_position
				go.y = 0
				step(go.normalized() * (.6 + body.height * .35), delta)
				if go.length() < 1.2 or _t < 0: _mood(REST, randf_range(2, 7))
			else:
				step(Vector3.ZERO, delta)
				if _t < 0:
					if randf() < .4:
						body.once("idle2")
						_t = randf_range(3, 6)
					else:
						_goal = global_position + Vector3(randf_range(-11, 11), 0, randf_range(-11, 11))
						_mood(ROAM, 9) if world.walkable(_goal) else _mood(REST, .3)
		ALERT:
			step(Vector3.ZERO, delta)
			face(player.global_position, delta)
			if _t < 0:
				if temper == "shy": _mood(FLEE, 5)
				else: _mood(CHASE, 9.0 if temper == "fierce" else 6.0, "!!" if temper == "fierce" else "?", Color("ea6a55") if temper == "fierce" else Color("74c0dd"))
		FLEE:
			step(-flat.normalized() * 6.4, delta)
			if _t < 0 or d > 32: _mood(REST, 3)
		CHASE:
			step(flat.normalized() * (6.2 if temper == "fierce" else 2.2), delta)
			if _t < 0 or d > 26 or not can: _mood(REST, 6)


func leave() -> void:
	frozen = true
	_mark.visible = false
	body.dissolve(0, 1, .7).tween_callback(queue_free)
