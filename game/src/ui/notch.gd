class_name Notch
extends StyleBox
## Panel frame with cut corners and an inset hairline: the shape everything in the interface is made of.

var bg := Color("0f1f1de8")
var line := Color("3b6259")
var inner := Color("f0b94a40")
var cut := 14.0
var accent := Color.TRANSPARENT  ## left edge stripe


static func make(p_bg: Color, p_line: Color, p_inner := Color.TRANSPARENT, p_cut := 14.0, pad := Vector2(18, 14), p_accent := Color.TRANSPARENT) -> Notch:
	var n := Notch.new()
	n.bg = p_bg
	n.line = p_line
	n.inner = p_inner
	n.cut = p_cut
	n.accent = p_accent
	n.content_margin_left = pad.x
	n.content_margin_right = pad.x
	n.content_margin_top = pad.y
	n.content_margin_bottom = pad.y
	return n


static func outline(r: Rect2, c: float) -> PackedVector2Array:
	c = minf(c, minf(r.size.x, r.size.y) * .5)
	var a := r.position
	var b := r.end
	return PackedVector2Array([Vector2(a.x + c, a.y), Vector2(b.x - c, a.y), Vector2(b.x, a.y + c), Vector2(b.x, b.y - c), Vector2(b.x - c, b.y), Vector2(a.x + c, b.y), Vector2(a.x, b.y - c), Vector2(a.x, a.y + c)])


func _draw(ci: RID, r: Rect2) -> void:
	if r.size.x < 4 or r.size.y < 4: return
	var p := outline(r, cut)
	if bg.a > 0: RenderingServer.canvas_item_add_polygon(ci, p, PackedColorArray([bg]))
	if accent.a > 0: RenderingServer.canvas_item_add_polygon(ci, PackedVector2Array([Vector2(r.position.x, r.position.y + cut), Vector2(r.position.x + 6, r.position.y + maxf(cut - 6, 0)), Vector2(r.position.x + 6, r.end.y - maxf(cut - 6, 0)), Vector2(r.position.x, r.end.y - cut)]), PackedColorArray([accent]))
	p.append(p[0])
	if line.a > 0: RenderingServer.canvas_item_add_polyline(ci, p, PackedColorArray([line]), 2.0, true)
	if inner.a > 0:
		var q := outline(r.grow(-5), cut - 2)
		q.append(q[0])
		RenderingServer.canvas_item_add_polyline(ci, q, PackedColorArray([inner]), 1.0, true)
