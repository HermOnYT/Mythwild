class_name UI
extends CanvasLayer
## HUD, dialogue, toasts, fades and the title. Battle and menu screens live in their own panels.

signal advanced
signal answered(i: int)

var main: Main
var auto := false            ## tests: answer everything instantly
var root := Control.new()
var hud := Control.new()
var _prompt: PanelContainer
var _prompt_label: Label
var _toasts: VBoxContainer
var _quest: VBoxContainer
var _lead: VBoxContainer
var _banner: Label
var _talk: PanelContainer
var _screen: Control
var _shade: ColorRect
var _clock: Label
var battle: BattlePanel


func _init(m: Main) -> void:
	main = m
	process_mode = PROCESS_MODE_ALWAYS
	layer = 5


func _ready() -> void:
	var e := InputEventKey.new()
	e.physical_keycode = KEY_E
	InputMap.action_add_event("ui_accept", e)
	root.theme = Kit.theme()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	_build_hud()
	_toasts = Kit.box(true, 8)
	_toasts.alignment = BoxContainer.ALIGNMENT_END
	root.add_child(_toasts)
	_toasts.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
	_toasts.offset_left = -420
	_toasts.offset_right = -28
	_toasts.offset_top = 250
	_toasts.offset_bottom = -250
	_toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shade = ColorRect.new()
	_shade.color = Color("0b1615")
	_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shade.z_index = 50
	root.add_child(_shade)
	Game.toast.connect(toast)
	Game.changed.connect(refresh)
	Game.quest_moved.connect(_quest_note)


func _build_hud() -> void:
	hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.visible = false
	root.add_child(hud)
	var map := MiniMap.new(main, Vector2(188, 188))
	hud.add_child(map)
	Kit.pin(map, Control.PRESET_TOP_RIGHT, Vector2(-28, 24))
	_clock = Kit.shadowed(Kit.label("", 18, Kit.PAPER2, Kit.BOLD))
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_clock.custom_minimum_size.x = 188
	hud.add_child(_clock)
	Kit.pin(_clock, Control.PRESET_TOP_RIGHT, Vector2(-28, 216))
	_quest = Kit.box(true, 6)
	hud.add_child(_quest)
	_quest.position = Vector2(30, 26)
	_lead = Kit.box(true, 7)
	hud.add_child(_lead)
	Kit.pin(_lead, Control.PRESET_BOTTOM_LEFT, Vector2(28, -28))
	_prompt_label = Kit.label("", 22)
	_prompt = Kit.panel(Kit.box(false, 12, [Kit.panel(Kit.label("E", 20, Kit.INK, Kit.BOLD), Notch.make(Kit.GOLD, Kit.GOLD, Color.TRANSPARENT, 5, Vector2(10, 1))), _prompt_label]), Notch.make(Color(Kit.INK, .86), Kit.LINE, Color.TRANSPARENT, 12, Vector2(14, 8)))
	hud.add_child(_prompt)
	Kit.pin(_prompt, Control.PRESET_CENTER_BOTTOM, Vector2(0, -120))
	_banner = Kit.shadowed(Kit.label("", 74, Kit.PAPER, Kit.HEAD), 14)
	_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner.modulate.a = 0
	_banner.custom_minimum_size.x = 900
	hud.add_child(_banner)
	Kit.pin(_banner, Control.PRESET_CENTER_TOP, Vector2(0, 120))


func _process(_d: float) -> void:
	if hud.visible:
		_clock.text = "%02d:%02d  ·  %s" % [int(Game.clock), int(fmod(Game.clock, 1) * 60), {"clear": "Clear" if main.world.night < .5 else "Starlit", "rain": "Rain", "mist": "Mist"}[main.world.weather]]


func _input(e: InputEvent) -> void:
	if _talk and (e.is_action_pressed("ok") or (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT)) and not _talk.has_meta("options"):
		get_viewport().set_input_as_handled()
		advanced.emit()


# --- HUD ------------------------------------------------------------------

func play() -> void:
	_close_screen()
	hud.visible = true
	refresh()


func refresh() -> void:
	if _quest == null: return
	Kit.clear(_quest)
	for id in Game.quests:
		var q: Dictionary = Game.quests[id]
		if q.done: continue
		var s: Array = Rules.quests[id].stages[q.stage]
		var count := "  %d/%d" % [q.n, s[2]] if s.size() > 2 else ""
		_quest.add_child(Kit.panel(Kit.box(true, 0, [Kit.label(Rules.quests[id].name, 25, Kit.GOLD, Kit.HEAD), Kit.label(s[1] + count, 18, Kit.PAPER, null, 310)]), Notch.make(Color(Kit.INK, .72), Color(Kit.LINE, .5), Color.TRANSPARENT, 10, Vector2(16, 7), Kit.GOLD)))
	Kit.clear(_lead)
	var lead := Game.lead()
	for c in Game.party:
		var st := Rules.stats(c)
		var on: bool = c == lead
		var side := Kit.box(true, 3, [Kit.box(false, 8, [Kit.grow(Kit.label(Rules.name_of(c), 24 if on else 19, Kit.PAPER if c.hp > 0 else Kit.MUTE, Kit.HEAD if on else Kit.BOLD)), Kit.label("Lv %d" % c.level, 16, Kit.PAPER2)]), Bar.make(Vector2(170 if on else 130, 11 if on else 8), Kit.LEAF, float(c.hp) / st.hp, true)])
		_lead.add_child(Kit.panel(Kit.box(false, 10, [Kit.portrait(c.sp, 54 if on else 34), side]), Notch.make(Color(Kit.INK, .78 if on else .6), Kit.GOLD if on else Color(Kit.LINE, .5), Color.TRANSPARENT, 10, Vector2(12, 5))))
	_lead.reset_size()
	Kit.pin(_lead, Control.PRESET_BOTTOM_LEFT, Vector2(28, -28))


func prompt(text: String) -> void:
	_prompt.visible = text != ""
	if _prompt_label.text == text: return
	_prompt_label.text = text
	_prompt.reset_size()
	Kit.pin(_prompt, Control.PRESET_CENTER_BOTTOM, Vector2(0, -120))


func toast(text: String, icon := "star") -> void:
	var p := Kit.panel(Kit.box(false, 12, [Kit.icon(icon, 30), Kit.label(text, 20, Kit.PAPER, Kit.BOLD, 290)]), Notch.make(Color(Kit.INK, .9), Kit.LINE, Color.TRANSPARENT, 10, Vector2(14, 8), Kit.GOLD))
	_toasts.add_child(p)
	if _toasts.get_child_count() > 5: _toasts.get_child(0).queue_free()
	p.modulate.a = 0
	var t := p.create_tween()
	t.tween_property(p, "modulate:a", 1.0, .2)
	t.tween_interval(3.4)
	t.tween_property(p, "modulate:a", 0.0, .5)
	t.tween_callback(p.queue_free)


func banner(text: String) -> void:
	_banner.text = text
	var t := _banner.create_tween()
	t.tween_property(_banner, "modulate:a", 1.0, .7)
	t.tween_interval(1.7)
	t.tween_property(_banner, "modulate:a", 0.0, 1.0)


func _quest_note(id: String) -> void:
	var q: Dictionary = Game.quests[id]
	if q.done:
		Sound.play("levelup")
		banner("%s complete" % Rules.quests[id].name)
	elif q.stage == 0 and q.n == 0: toast("New quest: %s" % Rules.quests[id].name, "journal")


func fade(to: float, time: float) -> void:
	var t := create_tween()
	t.tween_property(_shade, "color:a", to, time)
	await t.finished


func flash_wipe() -> void:
	hud.visible = false
	for i in 2:
		_shade.color = Color(1, .95, .8, .75)
		await get_tree().create_timer(.07).timeout
		_shade.color.a = 0
		await get_tree().create_timer(.07).timeout
	_shade.color = Color("0b1615")
	await fade(0, .5)


# --- dialogue -------------------------------------------------------------

func say(who: String, text: String) -> void:
	if auto: return
	_open_talk(who, text, [], [])
	var l: Label = _talk.find_child("text", true, false)
	l.visible_ratio = 0
	var t := l.create_tween()
	t.tween_property(l, "visible_ratio", 1.0, text.length() * .02 / Game.settings.text_speed)
	await advanced
	if l.visible_ratio < 1:
		t.kill()
		l.visible_ratio = 1
		await advanced
	Sound.play("ui_ok", .3)
	_shut_talk()


func ask(who: String, text: String, options: Array, faces := []) -> int:
	if auto: return 0
	_open_talk(who, text, options, faces)
	var i: int = await answered
	_shut_talk()
	return i


func _open_talk(who: String, text: String, options: Array, faces: Array) -> void:
	_shut_talk()
	hud.visible = false
	var l := Kit.label(text, 27, Kit.PAPER, null, 860)
	l.name = "text"
	l.custom_minimum_size.y = 76
	var col := Kit.box(true, 8, [Kit.label(who, 34, Kit.GOLD, Kit.HEAD), l])
	if options.is_empty(): col.add_child(Kit.label("E  continue", 17, Kit.MUTE, Kit.BOLD))
	else:
		var row := Kit.box(not faces.is_empty() == false, 10)
		for i in options.size():
			var b := Kit.button(options[i], func(): answered.emit(i))
			if i < faces.size():
				b.icon = Kit.portrait(faces[i], 100).texture
				b.expand_icon = true
				b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
				b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
				b.custom_minimum_size = Vector2(280, 190)
				b.add_theme_constant_override("icon_max_width", 140)
			row.add_child(b)
		col.add_child(row)
		row.get_child(0).grab_focus.call_deferred()
	_talk = Kit.panel(col, Notch.make(Color(Kit.INK, .94), Kit.LINE, Color(Kit.GOLD, .3), 20, Vector2(34, 20)))
	if not options.is_empty(): _talk.set_meta("options", true)
	root.add_child(_talk)
	Kit.pin(_talk, Control.PRESET_CENTER_BOTTOM, Vector2(0, -44))


func _shut_talk() -> void:
	if _talk: _talk.queue_free()
	_talk = null
	hud.visible = main.mode != Main.TITLE and battle == null


func name_creature(c: Dictionary) -> void:
	if auto: return
	var edit := LineEdit.new()
	edit.placeholder_text = Rules.species[c.sp].name
	edit.text = c.nick
	edit.max_length = 14
	edit.custom_minimum_size = Vector2(360, 0)
	var done := func(_t := ""):
		c.nick = edit.text.strip_edges()
		answered.emit(0)
	edit.text_submitted.connect(done)
	var v := Viewer.new(Vector2(420, 330))
	var p := Kit.panel(Kit.box(true, 14, [Kit.label("Give your friend a name?", 36, Kit.GOLD, Kit.HEAD), v, edit, Kit.button("That's the one", done, "tick")]), Notch.make(Color(Kit.INK, .95), Kit.LINE, Color(Kit.GOLD, .3), 20, Vector2(34, 24)))
	root.add_child(p)
	Kit.pin(p, Control.PRESET_CENTER)
	v.show_creature(c.sp, c.variant)
	edit.grab_focus()
	await answered
	p.queue_free()
	Game.changed.emit()


func show_catch(c: Dictionary, fits: bool) -> void:
	if auto: return
	await name_creature(c)
	if not fits: toast("%s is resting at the waystone sanctuary" % Rules.name_of(c), "home")


# --- battle ---------------------------------------------------------------

func battle_open(b: Battle) -> void:
	battle = BattlePanel.new(b, self)
	root.add_child(battle)
	_toasts.visible = false
	root.move_child(_shade, -1)


func battle_refresh() -> void: if battle: battle.refresh()
func battle_log(t: String) -> void: if battle: battle.say(t)
func brace_hint(t: float) -> void: if battle: battle.brace(t)
func battle_action(b: Battle) -> Dictionary: return await battle.action(b)
func battle_swap(_b: Battle) -> Dictionary: return await battle.swap(true)


func battle_close() -> void:
	if battle: battle.queue_free()
	battle = null
	hud.visible = true
	_toasts.visible = true
	refresh()


# --- screens --------------------------------------------------------------

func _show_screen(s: Control) -> void:
	_close_screen()
	_screen = s
	_toasts.visible = main.mode == Main.TITLE
	root.add_child(s)
	root.move_child(_shade, -1)


func _close_screen() -> void:
	if _screen: _screen.queue_free()
	_screen = null
	_toasts.visible = true


func menu(tab: String) -> void:
	hud.visible = false
	Sound.play("ui_open")
	var m := MenuPanel.new(main, tab)
	_show_screen(m)
	await m.closed
	Sound.play("ui_back")
	if _screen == m: _close_screen()
	if main.mode != Main.TITLE: hud.visible = true


func shop() -> void:
	if auto: return
	await menu("shop")


func loading() -> void:
	_shade.color.a = 1
	var l := Kit.label("Mythwild", 90, Kit.GOLD, Kit.HEAD)
	l.z_index = 60
	var c := CenterContainer.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.z_index = 60
	c.add_child(Kit.box(true, 4, [l, Kit.label("Waking the valley…", 22, Kit.MUTE)]))
	_show_screen(c)
	for i in 3: await get_tree().process_frame


func title() -> void:
	hud.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	var g := TextureRect.new()
	g.texture = Fx.ramp([Color(Kit.INK, .82), Color(Kit.INK, .35), Color(Kit.INK, 0)], [0, .55, 1])
	g.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	g.stretch_mode = TextureRect.STRETCH_SCALE
	g.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	g.offset_right = 860
	c.add_child(g)
	var name_ := Kit.shadowed(Kit.label("Mythwild", 168, Kit.PAPER, Kit.HEAD), 18)
	var col := Kit.box(true, 10, [name_, Kit.shadowed(Kit.label("The valley has started humming again.", 28, Kit.GOLD, Kit.ITALIC)), Control.new()])
	col.get_child(2).custom_minimum_size.y = 26
	var newest := -1
	for i in Game.SLOTS:
		var d := Game.peek(i)
		if not d.is_empty() and (newest < 0 or d.when > Game.peek(newest).when): newest = i
	var list := []
	if newest >= 0: list.append(["Continue", "home", func(): _start(newest)])
	list.append(["New journey", "star", func(): _slots(true)])
	if newest >= 0: list.append(["Load", "save", func(): _slots(false)])
	list.append(["Settings", "settings", func():
		await menu("settings")
		title()])
	list.append(["Quit", "quit", func(): main.quit()])
	for l in list:
		var b := Kit.button(l[0], l[2], l[1], 26)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.custom_minimum_size = Vector2(320, 54)
		b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		col.add_child(b)
	c.add_child(col)
	Kit.pin(col, Control.PRESET_CENTER_LEFT, Vector2(96, 0))
	_show_screen(c)
	col.get_child(3).grab_focus()
	fade(0, 1.2)


func _slots(fresh: bool) -> void:
	var col := Kit.box(true, 12, [Kit.label("New journey" if fresh else "Load a journey", 46, Kit.GOLD, Kit.HEAD), Kit.label("Pick a slot. Starting over replaces what is in it." if fresh else "Pick up where you left off.", 20, Kit.PAPER2)])
	for i in Game.SLOTS:
		var d := Game.peek(i)
		var text := "Slot %d   ·   empty" % (i + 1) if d.is_empty() else "Slot %d   ·   %s   ·   %d wildlings   ·   %d min   ·   %s" % [i + 1, ", ".join(d.party.map(func(p): return "%s Lv %d" % [Rules.name_of(p), p.level])) if d.party else "no companions yet", d.dex.size(), int(d.playtime / 60), d.when.left(16)]
		var b := Kit.button(text, func():
			if fresh and not d.is_empty():
				if await _confirm("Replace the journey in slot %d? It can't be brought back." % (i + 1)): _begin_new(i)
			elif fresh: _begin_new(i)
			else: _start(i), "save")
		b.disabled = d.is_empty() and not fresh
		b.custom_minimum_size = Vector2(760, 62)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		col.add_child(b)
	col.add_child(Kit.button("Back", title, "quit"))
	var c := CenterContainer.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.add_child(Kit.panel(col, Notch.make(Color(Kit.INK, .94), Kit.LINE, Color(Kit.GOLD, .3), 22, Vector2(40, 30))))
	_show_screen(c)
	for b in col.get_children():
		if b is Button and not b.disabled:
			b.grab_focus()
			break


func _confirm(text: String) -> bool:
	_open_talk("Are you sure?", text, ["Keep it", "Replace it"], [])
	var i: int = await answered
	_shut_talk()
	return i == 1


func _begin_new(i: int) -> void:
	Game.new_game()
	Game.slot = i
	_close_screen()
	main.begin()


func _start(i: int) -> void:
	if not Game.load_slot(i):
		toast("That save could not be read.", "save")
		return
	_close_screen()
	main.begin()
