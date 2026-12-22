class_name Kit
## Interface vocabulary: palette, fonts, icons and small builders shared by every screen.

const INK := Color("0f1f1d")
const INK2 := Color("17302c")
const INK3 := Color("22443e")
const LINE := Color("3b6259")
const PAPER := Color("f5ecd6")
const PAPER2 := Color("cfc7ae")
const MUTE := Color("93a89b")
const GOLD := Color("f0b94a")
const CORAL := Color("ea6a55")
const LEAF := Color("8cc46a")
const SKY := Color("74c0dd")
static var HEAD: Font = load("res://assets/fonts/grenze-gotisch-latin-700-normal.woff2")
static var BODY: Font = load("res://assets/fonts/alegreya-sans-latin-500-normal.woff2")
static var BOLD: Font = load("res://assets/fonts/alegreya-sans-latin-700-normal.woff2")
static var ITALIC: Font = load("res://assets/fonts/alegreya-sans-latin-500-italic.woff2")
static var _svg: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/icons.json"))
static var _icons: Dictionary = {}
static var _theme: Theme


static func theme() -> Theme:
	if _theme: return _theme
	var t := Theme.new()
	t.default_font = BODY
	t.default_font_size = 21
	t.set_color("font_color", "Label", PAPER)
	var pad := Vector2(18, 9)
	t.set_stylebox("normal", "Button", Notch.make(Color(INK2, .92), LINE, Color.TRANSPARENT, 9, pad))
	t.set_stylebox("hover", "Button", Notch.make(INK3, GOLD, Color.TRANSPARENT, 9, pad))
	t.set_stylebox("pressed", "Button", Notch.make(GOLD, GOLD, Color.TRANSPARENT, 9, pad))
	t.set_stylebox("hover_pressed", "Button", Notch.make(GOLD, GOLD, Color.TRANSPARENT, 9, pad))
	t.set_stylebox("disabled", "Button", Notch.make(Color(INK, .7), Color(LINE, .4), Color.TRANSPARENT, 9, pad))
	t.set_stylebox("focus", "Button", Notch.make(Color.TRANSPARENT, GOLD, Color(GOLD, .35), 9, pad))
	t.set_font("font", "Button", BOLD)
	for c in [["font_color", PAPER], ["font_hover_color", PAPER], ["font_focus_color", PAPER], ["font_pressed_color", INK], ["font_hover_pressed_color", INK], ["font_disabled_color", Color(MUTE, .6)]]: t.set_color(c[0], "Button", c[1])
	t.set_stylebox("panel", "PanelContainer", Notch.make(Color(INK, .93), LINE, Color(GOLD, .22)))
	t.set_stylebox("normal", "LineEdit", Notch.make(Color("0a1614"), LINE, Color.TRANSPARENT, 9, pad))
	t.set_stylebox("focus", "LineEdit", Notch.make(Color.TRANSPARENT, GOLD, Color.TRANSPARENT, 9, pad))
	t.set_color("font_color", "LineEdit", PAPER)
	var track := StyleBoxFlat.new()
	track.bg_color = Color("0a1614")
	track.border_color = LINE
	track.set_border_width_all(1)
	track.content_margin_top = 4
	track.content_margin_bottom = 4
	var fill := StyleBoxFlat.new()
	fill.bg_color = GOLD
	t.set_stylebox("slider", "HSlider", track)
	t.set_stylebox("grabber_area", "HSlider", fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", fill)
	for k in ["grabber", "grabber_highlight"]: t.set_icon(k, "HSlider", tex("grab"))
	var thumb := StyleBoxFlat.new()
	thumb.bg_color = LINE
	thumb.set_content_margin_all(4)
	t.set_stylebox("grabber", "VScrollBar", thumb)
	t.set_stylebox("grabber_highlight", "VScrollBar", fill)
	t.set_stylebox("scroll", "VScrollBar", StyleBoxEmpty.new())
	t.set_stylebox("focus", "ScrollContainer", StyleBoxEmpty.new())
	_theme = t
	return t


static func tex(name: String) -> Texture2D:
	if not _icons.has(name):
		var im := Image.new()
		var svg: String = _svg.get(name, "<svg xmlns='http://www.w3.org/2000/svg' width='24' height='24'><path d='M12 3 21 12 12 21 3 12Z' fill='#f5ecd6' stroke='#0f1f1d' stroke-width='2'/></svg>")
		im.load_svg_from_string(svg, 1.0 if name == "grab" else 4.0)
		im.generate_mipmaps()
		_icons[name] = ImageTexture.create_from_image(im)
	return _icons[name]


static func icon(name: String, size: float, color := Color.WHITE) -> TextureRect:
	var r := TextureRect.new()
	r.texture = tex(name)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	r.custom_minimum_size = Vector2(size, size)
	r.modulate = color
	r.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


static func portrait(sp: String, size: float, known := true) -> TextureRect:
	var r := icon("star", size)
	var path := "res://assets/ui/%s.png" % sp
	if ResourceLoader.exists(path): r.texture = load(path)
	if not known: r.modulate = Color(.02, .06, .055)
	return r


static func label(text: String, size := 21, color := PAPER, font: Font = null, wrap := 0.0) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if font: l.add_theme_font_override("font", font)
	if wrap > 0:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = wrap
	return l


static func shadowed(l: Label, w := 6) -> Label:
	l.add_theme_constant_override("outline_size", w)
	l.add_theme_color_override("font_outline_color", Color(INK, .85))
	return l


static func box(vertical: bool, gap := 10, children := []) -> BoxContainer:
	var b: BoxContainer = VBoxContainer.new() if vertical else HBoxContainer.new()
	b.add_theme_constant_override("separation", gap)
	for c in children: b.add_child(c)
	return b


static func panel(child: Control = null, style: StyleBox = null) -> PanelContainer:
	var p := PanelContainer.new()
	if style: p.add_theme_stylebox_override("panel", style)
	if child: p.add_child(child)
	return p


static func button(text: String, go: Callable, icon_name := "", size := 21) -> Button:
	var b := Button.new()
	b.text = text
	b.add_theme_font_size_override("font_size", size)
	if icon_name != "":
		b.icon = tex(icon_name)
		b.expand_icon = true
		b.add_theme_constant_override("icon_max_width", size + 5)
	b.focus_entered.connect(func(): Sound.play("ui_move", .35))
	b.mouse_entered.connect(func(): if not b.disabled: b.grab_focus())
	b.pressed.connect(func():
		Sound.play("ui_ok", .5)
		go.call())
	return b


static func chip(type: String) -> PanelContainer:
	var c := Color(Rules.types[type].color)
	return panel(box(false, 5, [icon("type_" + type, 16, c), label(Rules.types[type].name, 16, c.lerp(PAPER, .35), BOLD)]), Notch.make(Color(c, .16), Color(c, .6), Color.TRANSPARENT, 6, Vector2(9, 2)))


static func grow(c: Control, h := true, v := false) -> Control:
	if h: c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if v: c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return c


static func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()


static func pin(c: Control, preset: int, off := Vector2.ZERO) -> Control:
	c.set_anchors_and_offsets_preset(preset, Control.PRESET_MODE_MINSIZE)
	c.position += off
	c.grow_horizontal = [Control.GROW_DIRECTION_END, Control.GROW_DIRECTION_BOTH, Control.GROW_DIRECTION_BEGIN][int(c.anchor_left * 2)] if c.anchor_left == c.anchor_right else Control.GROW_DIRECTION_BOTH
	c.grow_vertical = [Control.GROW_DIRECTION_END, Control.GROW_DIRECTION_BOTH, Control.GROW_DIRECTION_BEGIN][int(c.anchor_top * 2)] if c.anchor_top == c.anchor_bottom else Control.GROW_DIRECTION_BOTH
	return c
