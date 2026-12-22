class_name Bar
extends Control
## Notched meter with a trailing ghost, so losses read at a glance.

var value := 1.0: set = _set_value
var color := Color("8cc46a")
var health := false          ## recolours green, amber, red as it empties
var _shown := 1.0
var _ghost := 1.0


static func make(size_: Vector2, c: Color, v := 1.0, is_health := false) -> Bar:
	var b := Bar.new()
	b.custom_minimum_size = size_
	b.color = c
	b.health = is_health
	b.value = v
	b._shown = v
	b._ghost = v
	return b


func _set_value(v: float) -> void:
	value = clampf(v, 0, 1)
	queue_redraw()


func _process(delta: float) -> void:
	if is_equal_approx(_shown, value) and is_equal_approx(_ghost, value): return
	_shown = move_toward(_shown, value, delta * 2.2)
	_ghost = maxf(_shown, move_toward(_ghost, value, delta * .5))
	queue_redraw()


func _draw() -> void:
	var c := size.y * .5
	draw_colored_polygon(Notch.outline(Rect2(Vector2.ZERO, size), c), Color("0a1614"))
	var col := color
	if health: col = Color("ea6a55") if value < .25 else (Color("f0b94a") if value < .5 else color)
	for l in [[_ghost, Color("f5ecd6b0")], [_shown, col]]:
		var w: float = (size.x - 4) * l[0]
		if w > 3: draw_colored_polygon(Notch.outline(Rect2(2, 2, w, size.y - 4), c - 1), l[1])
	if (size.x - 4) * _shown > 8: draw_rect(Rect2(c, 3, (size.x - 4) * _shown - c * 1.4, maxf(size.y * .18, 1)), Color(1, 1, 1, .32))
