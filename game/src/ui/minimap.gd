class_name MiniMap
extends Control
## The painted valley map: a player-centred roundel on the HUD, or the whole sheet in the menu.

var main: Main
var span := 150.0       ## metres across
var whole := false
var _tex: Texture2D = load("res://assets/terrain/map.png")


func _init(m: Main, s: Vector2, full := false) -> void:
	main = m
	whole = full
	custom_minimum_size = s
	size = s
	mouse_filter = MOUSE_FILTER_IGNORE


func _process(_d: float) -> void:
	if is_visible_in_tree(): queue_redraw()


func _spot(p: Vector3) -> Vector2:
	var mid := Vector2.ZERO if whole else Vector2(main.player.global_position.x, main.player.global_position.z)
	return size * .5 + (Vector2(p.x, p.z) - mid) * size.x / (512.0 if whole else span)


func _draw() -> void:
	if main.player == null: return
	var frame := Notch.outline(Rect2(Vector2.ZERO, size), 14 if whole else size.x * .29)
	var uv := PackedVector2Array()
	var here := Vector2(main.player.global_position.x, main.player.global_position.z)
	for v in frame: uv.append(((v - size * .5) / size.x * (512.0 if whole else span) + (Vector2.ZERO if whole else here)) / 512.0 + Vector2(.5, .5))
	draw_colored_polygon(frame, Kit.INK)
	draw_colored_polygon(frame, Color.WHITE, uv, _tex)
	var line := frame.duplicate()
	line.append(frame[0])
	draw_polyline(line, Color(Kit.INK, .9), 7, true)
	draw_polyline(line, Kit.GOLD, 2, true)
	if main.places:
		for m in [[main.places.maren.global_position, "wildlings", Kit.GOLD], [main.places.tobin.global_position, "shop", Kit.SKY], [main.world.props.waystone[0].origin, "home", Kit.PAPER]]: _pip(m[0], m[1], m[2])
	if whole:
		for r in Rules.spawns:
			if r == "vale": continue
			var s: Dictionary = Rules.spawns[r]
			draw_string_outline(Kit.HEAD, _spot(Vector3(s.at[0], 0, s.at[1])) - Vector2(80, 0), s.name, HORIZONTAL_ALIGNMENT_CENTER, 160, 25, 8, Kit.INK)
			draw_string(Kit.HEAD, _spot(Vector3(s.at[0], 0, s.at[1])) - Vector2(80, 0), s.name, HORIZONTAL_ALIGNMENT_CENTER, 160, 25, Kit.PAPER)
	var a := -main.player.body.rotation.y
	var at := _spot(main.player.global_position)
	var tri := PackedVector2Array()
	for v in [Vector2(0, 11), Vector2(7, -8), Vector2(0, -4), Vector2(-7, -8)]: tri.append(at + v.rotated(a))
	draw_colored_polygon(tri, Kit.CORAL)
	tri.append(tri[0])
	draw_polyline(tri, Kit.PAPER, 2, true)
	if not whole: draw_string(Kit.HEAD, Vector2(size.x * .5 - 7, 24), "N", HORIZONTAL_ALIGNMENT_CENTER, 14, 20, Kit.GOLD)


func _pip(p: Vector3, icon: String, color: Color) -> void:
	var at := _spot(p)
	if not Rect2(Vector2.ZERO, size).grow(-14).has_point(at): return
	draw_circle(at, 12, Color(Kit.INK, .85))
	draw_texture_rect(Kit.tex(icon), Rect2(at - Vector2(8, 8), Vector2(16, 16)), false, color)
