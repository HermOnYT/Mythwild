class_name BattlePanel
extends Control
## Battle screen: two nameplates, the log line, and the command panel.

signal picked(act: Dictionary)

var b: Battle
var ui: UI
var _plates := {}
var _log: Label
var _log_box: PanelContainer
var _cmd: PanelContainer
var _hint: Label


func _init(battle: Battle, owner_ui: UI) -> void:
	b = battle
	ui = owner_ui
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	_log = Kit.label("", 26, Kit.PAPER)
	_log.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_log_box = Kit.panel(_log, Notch.make(Color(Kit.INK, .88), Kit.LINE, Color.TRANSPARENT, 14, Vector2(34, 11)))
	_log_box.visible = false
	add_child(_log_box)
	_hint = Kit.shadowed(Kit.label("SPACE  brace!", 32, Kit.SKY, Kit.HEAD), 10)
	_hint.visible = false
	add_child(_hint)
	Kit.pin(_hint, PRESET_CENTER_BOTTOM, Vector2(0, -170))


func say(text: String) -> void:
	_log_box.visible = text != ""
	_log.text = text
	_log_box.reset_size()
	Kit.pin(_log_box, PRESET_CENTER_BOTTOM, Vector2(0, -56))


func brace(t: float) -> void:
	_hint.visible = true
	get_tree().create_timer(t + .25).timeout.connect(func(): _hint.visible = false)


func refresh() -> void:
	for k in ["foe", "me"]:
		var x: Dictionary = b.foe if k == "foe" else b.me
		if x.is_empty(): continue
		if _plates.has(k) and _plates[k].c != x.c or (_plates.has(k) and _plates[k].sp != x.c.sp):
			_plates[k].node.queue_free()
			_plates.erase(k)
		if not _plates.has(k): _plate(k, x)
		var p: Dictionary = _plates[k]
		p.hp.value = float(x.c.hp) / x.max
		p.num.text = "%d / %d" % [x.c.hp, x.max]
		p.level.text = "Lv %d" % x.c.level
		if k == "me":
			var base := Rules.xp_for(x.c.level)
			p.xp.value = float(x.c.xp - base) / maxf(Rules.xp_for(x.c.level + 1) - base, 1)
		p.focus.queue_redraw()
		Kit.clear(p.tags)
		if x.c.status != "": p.tags.add_child(_tag("Burning" if x.c.status == "burn" else "Lulled", Kit.CORAL if x.c.status == "burn" else Color("b18be0")))
		if x.charm > 0: p.tags.add_child(_tag("Charmed", Color("e2547a")))
		for s in x.stage:
			if x.stage[s] != 0: p.tags.add_child(_tag("%s %+d" % [Rules.STAT_NAMES[s], x.stage[s]], Kit.LEAF if x.stage[s] > 0 else Kit.MUTE))


func _tag(text: String, c: Color) -> Control:
	return Kit.panel(Kit.label(text, 15, c.lerp(Kit.PAPER, .3), Kit.BOLD), Notch.make(Color(c, .2), Color(c, .6), Color.TRANSPARENT, 5, Vector2(8, 1)))


func _plate(k: String, x: Dictionary) -> void:
	var p := {"c": x.c, "sp": x.c.sp, "hp": Bar.make(Vector2(300, 16), Kit.LEAF, float(x.c.hp) / x.max, true), "num": Kit.label("", 17, Kit.PAPER2, Kit.BOLD), "level": Kit.label("", 20, Kit.PAPER2, Kit.BOLD), "focus": Control.new(), "tags": Kit.box(false, 5), "xp": Bar.make(Vector2(300, 6), Kit.SKY, 0)}
	p.focus.custom_minimum_size = Vector2(130, 18)
	p.focus.draw.connect(func():
		for i in Rules.MAX_FOCUS:
			var at := Vector2(9 + i * 21, 9)
			var d := PackedVector2Array([at + Vector2(0, -8), at + Vector2(8, 0), at + Vector2(0, 8), at + Vector2(-8, 0)])
			var now: Dictionary = b.foe if k == "foe" else b.me
			p.focus.draw_colored_polygon(d, Kit.GOLD if i < now.focus else Color("0a1614"))
			d.append(d[0])
			p.focus.draw_polyline(d, Kit.GOLD.darkened(.35), 1.5, true))
	var chips := Kit.box(false, 6)
	for t in Rules.species[x.c.sp].types: chips.add_child(Kit.chip(t))
	var head := Kit.box(false, 10, [Kit.grow(Kit.label(Rules.name_of(x.c), 32, Kit.PAPER, Kit.HEAD)), p.level])
	if x.c.variant: head.add_child(Kit.icon("star", 24, Kit.GOLD))
	if k == "foe" and Game.dex.get(x.c.sp, {}).get("caught", 0) > 0: head.add_child(Kit.icon("tick", 22, Kit.LEAF))
	var col := Kit.box(true, 5, [head, p.hp])
	if k == "me": col.add_child(p.xp)
	col.add_child(Kit.box(false, 12, [Kit.grow(p.focus), p.num]))
	col.add_child(Kit.box(false, 8, [chips, p.tags]))
	p.node = Kit.panel(Kit.box(false, 14, [Kit.portrait(x.c.sp, 86), col]), Notch.make(Color(Kit.INK, .85), Kit.LINE, Color(Kit.GOLD, .2), 16, Vector2(18, 10)))
	add_child(p.node)
	Kit.pin(p.node, PRESET_TOP_RIGHT if k == "foe" else PRESET_BOTTOM_LEFT, Vector2(-32, 28) if k == "foe" else Vector2(32, -32))
	_plates[k] = p


# --- commands -------------------------------------------------------------

func _open(content: Control) -> void:
	if _cmd: _cmd.queue_free()
	say("")
	_cmd = Kit.panel(content, Notch.make(Color(Kit.INK, .9), Kit.LINE, Color(Kit.GOLD, .25), 18, Vector2(20, 16)))
	add_child(_cmd)
	Kit.pin(_cmd, PRESET_BOTTOM_RIGHT, Vector2(-32, -32))


func action(battle: Battle) -> Dictionary:
	if ui.auto: return _auto(battle)
	var act := {}
	while act.is_empty() or act.kind in ["bag", "chimes", "party", "back"]:
		match act.get("kind", "back"):
			"back": _root()
			"chimes": _items(["chime"])
			"bag": _items(["heal", "bait"])
			"party":
				var c := await swap(false)
				if not c.is_empty(): act = {"kind": "swap", "creature": c}
				else: act = {"kind": "back"}
				continue
		act = await picked
	_cmd.queue_free()
	_cmd = null
	return act


func _root() -> void:
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 10)
	var first: Button
	for m in b.me.c.moves:
		var btn := _move_button(m)
		grid.add_child(btn)
		if first == null and not btn.disabled: first = btn
	var row := Kit.box(false, 8)
	for a in [["Chime", "chime", {"kind": "chimes"}], ["Satchel", "bag", {"kind": "bag"}], ["Swap", "swap", {"kind": "party"}], ["Guard", "shield", {"kind": "guard"}], ["Run", "run", {"kind": "run"}]]:
		var btn := Kit.button(a[0], func(): picked.emit(a[2]), a[1], 19)
		btn.disabled = a[0] == "Swap" and Game.party.filter(func(c): return c.hp > 0).size() < 2
		row.add_child(Kit.grow(btn))
	_open(Kit.box(true, 12, [grid, row]))
	if first: first.grab_focus()


func _move_button(id: String) -> Button:
	var m: Dictionary = Rules.moves[id]
	var c := Color(Rules.types[m.type].color)
	var btn := Kit.button("", func(): picked.emit({"kind": "move", "move": id}))
	btn.custom_minimum_size = Vector2(300, 78)
	btn.disabled = m.cost > b.me.focus
	btn.tooltip_text = m.text
	btn.add_theme_stylebox_override("normal", Notch.make(Color(Kit.INK2, .95).lerp(c, .10), Kit.LINE, Color.TRANSPARENT, 10, Vector2(18, 8), c))
	btn.add_theme_stylebox_override("hover", Notch.make(Kit.INK3.lerp(c, .22), Kit.GOLD, Color.TRANSPARENT, 10, Vector2(18, 8), c))
	btn.add_theme_stylebox_override("pressed", Notch.make(Kit.INK3.lerp(c, .4), Kit.GOLD, Color.TRANSPARENT, 10, Vector2(18, 8), c))
	var pips := Control.new()
	pips.custom_minimum_size = Vector2(m.cost * 15, 16)
	pips.draw.connect(func():
		for i in int(m.cost): pips.draw_colored_polygon(PackedVector2Array([Vector2(7 + i * 15, 2), Vector2(13 + i * 15, 8), Vector2(7 + i * 15, 14), Vector2(1 + i * 15, 8)]), Kit.GOLD))
	var eff := Rules.matchup(id, b.foe.c.sp)
	var note := "free" if m.cost == 0 else ""
	if m.pow > 0 and eff != 1: note = "strong" if eff > 1 else "weak"
	var kind := "Power %d" % m.pow if m.pow > 0 else "Technique"
	var col := Kit.box(true, 0, [Kit.box(false, 8, [Kit.icon("type_" + m.type, 20, c), Kit.grow(Kit.label(m.name, 23, Kit.PAPER, Kit.BOLD)), pips]), Kit.box(false, 8, [Kit.grow(Kit.label(kind, 16, Kit.PAPER2)), Kit.label(note, 16, {"strong": Kit.LEAF, "weak": Kit.CORAL}.get(note, Kit.MUTE), Kit.BOLD)])])
	col.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 10)
	col.offset_left = 20
	col.offset_right = -14
	col.modulate.a = .45 if btn.disabled else 1.0
	_ignore(col)
	btn.add_child(col)
	return btn


func _ignore(c: Control) -> void:
	c.mouse_filter = MOUSE_FILTER_IGNORE
	for k in c.get_children(): _ignore(k)


func _items(kinds: Array) -> void:
	var col := Kit.box(true, 8, [Kit.label("Throw a chime" if "chime" in kinds else "Satchel", 30, Kit.GOLD, Kit.HEAD)])
	for id in Game.bag:
		var it: Dictionary = Rules.items[id]
		if not it.kind in kinds: continue
		var text := "%s  ×%d" % [it.name, Game.bag[id]]
		if it.kind == "chime":
			var p := Rules.capture_chance(b.foe, id)
			text += "    " + ("very likely" if p > .75 else ("good odds" if p > .5 else ("a chance" if p > .28 else "unlikely")))
		var btn := Kit.button(text, func(): picked.emit({"kind": "chime" if it.kind == "chime" else "item", "item": id}), id)
		btn.tooltip_text = it.text
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.custom_minimum_size.x = 420
		col.add_child(btn)
	if col.get_child_count() == 1: col.add_child(Kit.label("Nothing here right now.", 20, Kit.MUTE))
	col.add_child(Kit.button("Back", func(): picked.emit({"kind": "back"})))
	_open(col)
	for c in col.get_children():
		if c is Button:
			c.grab_focus()
			break


## Returns the chosen creature, or {} if the player backs out.
func swap(forced: bool) -> Dictionary:
	if ui.auto: return Game.lead()
	var col := Kit.box(true, 8, [Kit.label("Who goes next?" if forced else "Swap companion", 30, Kit.GOLD, Kit.HEAD)])
	for i in Game.party.size():
		var c: Dictionary = Game.party[i]
		var btn := Kit.button("%s   Lv %d   %d/%d" % [Rules.name_of(c), c.level, c.hp, Rules.stats(c).hp], func(): picked.emit({"kind": "swap", "creature": c}))
		btn.icon = Kit.portrait(c.sp, 40).texture
		btn.expand_icon = true
		btn.add_theme_constant_override("icon_max_width", 44)
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.custom_minimum_size = Vector2(420, 56)
		btn.disabled = c.hp <= 0 or c == b.me.c
		col.add_child(btn)
	if not forced: col.add_child(Kit.button("Back", func(): picked.emit({"kind": "back"})))
	_open(col)
	for c in col.get_children():
		if c is Button and not c.disabled:
			c.grab_focus()
			break
	var act: Dictionary = await picked
	_cmd.queue_free()
	_cmd = null
	return act.get("creature", {})


func _unhandled_input(e: InputEvent) -> void:
	if _cmd and e.is_action_pressed("cancel"): picked.emit({"kind": "back"})


func _auto(battle: Battle) -> Dictionary:
	if battle.foe.c.hp < battle.foe.max * .5 and Game.bag.get("reedchime", 0) > 0 and battle.turn < 14: return {"kind": "chime", "item": "reedchime"}
	return {"kind": "move", "move": Rules.choose(battle.me, battle.foe, battle.rng)}
