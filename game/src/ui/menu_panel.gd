class_name MenuPanel
extends Control
## The field journal: party, wildling records, satchel, quests, map, shop and settings.

signal closed

const TABS := [["party", "team", "Party"], ["wildlings", "wildlings", "Wildlings"], ["satchel", "bag", "Satchel"], ["quests", "journal", "Quests"], ["map", "map", "Map"], ["settings", "settings", "Settings"]]

var main: Main
var tab := ""
var _body: Control
var _tabs: HBoxContainer
var _sel: Dictionary = {}
var _sp := ""


func _init(m: Main, first: String) -> void:
	main = m
	tab = first
	set_anchors_preset(PRESET_FULL_RECT)


func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	var dim := ColorRect.new()
	dim.color = Color(Kit.INK, .72)
	dim.set_anchors_preset(PRESET_FULL_RECT)
	add_child(dim)
	_tabs = Kit.box(false, 8)
	_body = MarginContainer.new()
	var col := Kit.box(true, 14, [_tabs, Kit.grow(_body, true, true)])
	var p := Kit.panel(col, Notch.make(Color(Kit.INK, .96), Kit.LINE, Color(Kit.GOLD, .28), 24, Vector2(34, 24)))
	add_child(p)
	p.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 0)
	for o in [["offset_left", 110], ["offset_right", -110], ["offset_top", 48], ["offset_bottom", -48]]: p.set(o[0], o[1])
	open(tab)


func open(t: String) -> void:
	tab = t
	Kit.clear(_tabs)
	var titled: bool = main.mode == Main.TITLE
	for x in TABS:
		if tab == "shop" or (titled and x[0] != "settings"): continue
		var b := Kit.button(x[2], open.bind(x[0]), x[1], 22)
		b.toggle_mode = true
		b.set_pressed_no_signal(x[0] == tab)
		_tabs.add_child(b)
	if tab == "shop": _tabs.add_child(Kit.label("Tobin's wares", 40, Kit.GOLD, Kit.HEAD))
	_tabs.add_child(Kit.grow(Control.new()))
	if not titled: _tabs.add_child(Kit.box(false, 6, [Kit.icon("coin", 24, Kit.GOLD), Kit.label(str(Game.coins), 24, Kit.GOLD, Kit.BOLD)]))
	_tabs.add_child(Kit.button("Close", func(): closed.emit(), "quit"))
	_draw_tab()


func _draw_tab() -> void:
	Kit.clear(_body)
	_body.add_child(call("_tab_" + tab))
	_focus_first.call_deferred(_body)


func _focus_first(n: Node) -> bool:
	for c in n.get_children():
		if c is Button and not c.disabled and c.is_visible_in_tree():
			c.grab_focus()
			return true
		if _focus_first(c): return true
	return false


func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("cancel") or e.is_action_pressed("menu") or (e.is_action_pressed("map") and tab == "map"):
		get_viewport().set_input_as_handled()
		closed.emit()


func _scroll(c: Control, w := 0.0) -> ScrollContainer:
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.follow_focus = true
	s.custom_minimum_size.x = w
	Kit.grow(c)
	s.add_child(c)
	return Kit.grow(s, w == 0, true)


# --- party ----------------------------------------------------------------

func _tab_party() -> Control:
	if Game.party.is_empty(): return Kit.label("Nobody walks with you yet. Speak with Maren by the waystone.", 24, Kit.PAPER2)
	if not (_sel in Game.party or _sel in Game.box): _sel = Game.party[0]
	var list := Kit.box(true, 7)
	for group in [["Party  %d/%d" % [Game.party.size(), Game.PARTY_MAX], Game.party], ["Sanctuary  %d" % Game.box.size(), Game.box]]:
		if group[1].is_empty(): continue
		list.add_child(Kit.label(group[0], 26, Kit.GOLD, Kit.HEAD))
		for c in group[1]:
			var b := Kit.button("", func():
				_sel = c
				_draw_tab())
			b.custom_minimum_size = Vector2(360, 68)
			if c == _sel: b.add_theme_stylebox_override("normal", Notch.make(Kit.INK3, Kit.GOLD, Color.TRANSPARENT, 9))
			var row := Kit.box(false, 12, [Kit.portrait(c.sp, 54), Kit.grow(Kit.box(true, 3, [Kit.box(false, 8, [Kit.grow(Kit.label(Rules.name_of(c), 21, Kit.PAPER, Kit.BOLD)), Kit.label("Lv %d" % c.level, 17, Kit.PAPER2)]), Bar.make(Vector2(200, 9), Kit.LEAF, float(c.hp) / Rules.stats(c).hp, true)]))])
			row.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 7)
			row.offset_left = 12
			row.offset_right = -14
			for k in row.find_children("*", "Control", true, false): k.mouse_filter = MOUSE_FILTER_IGNORE
			row.mouse_filter = MOUSE_FILTER_IGNORE
			b.add_child(row)
			list.add_child(b)
	return Kit.box(false, 28, [_scroll(list, 380), _creature_sheet(_sel)])


func _creature_sheet(c: Dictionary) -> Control:
	var s: Dictionary = Rules.species[c.sp]
	var st := Rules.stats(c)
	var v := Viewer.new(Vector2(400, 400))
	v.show_creature(c.sp, c.variant)
	v.creature.once("idle2")
	var acts := HFlowContainer.new()
	var at := Game.party.find(c)
	if at > 0 and c.hp > 0: acts.add_child(Kit.button("Walk with me", func(): _shift(func():
		Game.party.erase(c)
		Game.party.push_front(c)), "star", 18))
	if at >= 0 and Game.party.size() > 1: acts.add_child(Kit.button("To sanctuary", func(): _shift(func():
		Game.party.erase(c)
		Game.box.append(c)), "home", 18))
	if at < 0 and Game.party.size() < Game.PARTY_MAX: acts.add_child(Kit.button("Join party", func(): _shift(func():
		Game.box.erase(c)
		Game.party.append(c)), "team", 18))
	acts.add_child(Kit.button("Rename", func():
		await main.ui.name_creature(c)
		_draw_tab(), "journal", 18))
	acts.add_child(Kit.button("Call", func():
		v.creature.once("victory")
		Sound.play("cry_" + c.sp), "wildlings", 18))
	var left := Kit.box(true, 10, [Kit.panel(v, Notch.make(Color("0a1614"), Color(Kit.LINE, .6), Color.TRANSPARENT, 16, Vector2(4, 4))), acts, Kit.label(s.dex, 19, Kit.PAPER2, Kit.ITALIC, 400)])
	acts.custom_minimum_size.x = 400
	var chips := Kit.box(false, 8)
	for t in s.types: chips.add_child(Kit.chip(t))
	chips.add_child(_rarity(s.rarity))
	var name_row := Kit.box(false, 12, [Kit.label(Rules.name_of(c), 46, Kit.PAPER, Kit.HEAD)])
	if c.variant: name_row.add_child(Kit.box(false, 5, [Kit.icon("star", 24, Kit.GOLD), Kit.label("Prismatic", 18, Kit.GOLD, Kit.BOLD)]))
	var base := Rules.xp_for(c.level)
	var next := Rules.xp_for(c.level + 1)
	var right := Kit.box(true, 9, [name_row, Kit.label("Level %d %s  ·  %s nature  ·  Bond %d" % [c.level, s.cls, c.nature, c.bond], 19, Kit.PAPER2), chips, Kit.box(false, 12, [Kit.grow(Bar.make(Vector2(240, 14), Kit.LEAF, float(c.hp) / st.hp, true)), Kit.label("%d / %d health" % [c.hp, st.hp], 18)]), Kit.box(false, 12, [Kit.grow(Bar.make(Vector2(240, 8), Kit.SKY, float(c.xp - base) / (next - base))), Kit.label("%d to next level" % (next - c.xp), 18, Kit.PAPER2)])])
	var grid := GridContainer.new()
	grid.columns = 6
	grid.add_theme_constant_override("h_separation", 12)
	for k in Rules.STATS:
		if k == "hp": continue
		grid.add_child(Kit.label(Rules.STAT_NAMES[k], 18, Kit.PAPER2))
		var bar := Bar.make(Vector2(110, 9), Kit.GOLD, st[k] / 90.0)
		bar.size_flags_vertical = SIZE_SHRINK_CENTER
		grid.add_child(bar)
		grid.add_child(Kit.label(str(st[k]), 18, Kit.PAPER, Kit.BOLD))
	right.add_child(grid)
	for m in c.moves:
		var mv: Dictionary = Rules.moves[m]
		var col := Color(Rules.types[mv.type].color)
		right.add_child(Kit.panel(Kit.box(true, 0, [Kit.box(false, 9, [Kit.icon("type_" + mv.type, 19, col), Kit.grow(Kit.label(mv.name, 20, Kit.PAPER, Kit.BOLD)), Kit.label(("Power %d" % mv.pow if mv.pow else "Technique") + "  ·  Focus %d" % mv.cost, 16, Kit.PAPER2)]), Kit.label(mv.text, 17, Kit.PAPER2)]), Notch.make(Color(col, .09), Color(Kit.LINE, .6), Color.TRANSPARENT, 8, Vector2(16, 5), col)))
	if s.has("evo"): right.add_child(Kit.label("Something changes around level %d." % s.evo.level, 18, Kit.GOLD, Kit.ITALIC))
	return Kit.box(false, 28, [left, _scroll(right)])


func _rarity(r: String) -> Control:
	var c := Color(Rules.RARITY[r].color)
	return Kit.panel(Kit.label(r.capitalize(), 16, c, Kit.BOLD), Notch.make(Color(c, .12), Color(c, .5), Color.TRANSPARENT, 6, Vector2(9, 2)))


func _shift(go: Callable) -> void:
	go.call()
	Game.changed.emit()
	_draw_tab()


# --- records --------------------------------------------------------------

func _tab_wildlings() -> Control:
	if _sp == "": _sp = Rules.species.keys()[0]
	var grid := GridContainer.new()
	grid.columns = 2
	for k in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 10)
	var caught := 0
	for sp in Rules.species:
		var d: Dictionary = Game.dex.get(sp, {})
		if d.get("caught", 0) > 0: caught += 1
		var b := Kit.button(Rules.species[sp].name if d else "Unknown", func():
			_sp = sp
			_draw_tab(), "", 20)
		b.icon = Kit.portrait(sp, 90).texture
		b.expand_icon = true
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
		if d.is_empty():
			for s in ["icon_normal_color", "icon_hover_color", "icon_focus_color", "icon_pressed_color"]: b.add_theme_color_override(s, Color(.02, .06, .055))
		b.custom_minimum_size = Vector2(195, 170)
		if sp == _sp: b.add_theme_stylebox_override("normal", Notch.make(Kit.INK3, Kit.GOLD, Color.TRANSPARENT, 9))
		grid.add_child(b)
	var s: Dictionary = Rules.species[_sp]
	var d: Dictionary = Game.dex.get(_sp, {})
	var info := Kit.box(true, 12, [Kit.label(s.name if d else "Unknown", 52, Kit.PAPER, Kit.HEAD)])
	if d:
		var v := Viewer.new(Vector2(620, 400))
		v.show_creature(_sp)
		info.add_child(Kit.panel(v, Notch.make(Color("0a1614"), Color(Kit.LINE, .6), Color.TRANSPARENT, 16, Vector2(4, 4))))
		var chips := Kit.box(false, 8)
		for t in s.types: chips.add_child(Kit.chip(t))
		chips.add_child(_rarity(s.rarity))
		info.add_child(chips)
		info.add_child(Kit.label("%s  ·  %.1f m  ·  befriended %d" % [s.cls, s.height * s.scale, d.caught], 20, Kit.PAPER2))
		info.add_child(Kit.label(s.dex if d.caught else "Befriend one to write its page.", 23, Kit.PAPER, Kit.ITALIC, 620))
	info.add_child(Kit.label(s.hint, 20, Kit.GOLD, null, 620))
	return Kit.box(false, 30, [_scroll(Kit.box(true, 10, [Kit.label("%d of %d befriended" % [caught, Rules.species.size()], 26, Kit.GOLD, Kit.HEAD), grid]), 420), _scroll(info)])


# --- satchel and shop -----------------------------------------------------

func _tab_satchel() -> Control:
	var col := Kit.box(true, 8)
	for id in Game.bag:
		var it: Dictionary = Rules.items[id]
		var row := Kit.box(false, 16, [Kit.icon(id, 50), Kit.grow(Kit.box(true, 0, [Kit.label("%s  ×%d" % [it.name, Game.bag[id]], 24, Kit.PAPER, Kit.BOLD), Kit.label(it.text, 18, Kit.PAPER2)]))])
		if it.kind in ["heal", "revive"]:
			for c in Game.party:
				var full: bool = c.hp > 0 if it.kind == "revive" else (c.hp <= 0 or c.hp >= Rules.stats(c).hp)
				var b := Kit.button("", _use.bind(id, c))
				b.icon = Kit.portrait(c.sp, 40).texture
				b.expand_icon = true
				b.custom_minimum_size = Vector2(66, 56)
				b.tooltip_text = "%s  %d/%d" % [Rules.name_of(c), c.hp, Rules.stats(c).hp]
				b.disabled = full
				b.modulate.a = .4 if full else 1.0
				row.add_child(b)
		col.add_child(Kit.panel(row, Notch.make(Color(Kit.INK2, .7), Color(Kit.LINE, .5), Color.TRANSPARENT, 10, Vector2(16, 8), Color(it.color))))
	if Game.bag.is_empty(): col.add_child(Kit.label("Your satchel is empty. Berry bushes and herbs grow all over the valley.", 22, Kit.PAPER2))
	return _scroll(col)


func _use(id: String, c: Dictionary) -> void:
	var it: Dictionary = Rules.items[id]
	var top: int = Rules.stats(c).hp
	if it.kind == "revive": c.hp = int(top * .5)
	else: c.hp = mini(top, c.hp + int(it.heal))
	if id == "tonic": c.status = ""
	Sound.play("heal")
	Game.give(id, -1)
	_draw_tab()


func _tab_shop() -> Control:
	var col := Kit.box(true, 8)
	for id in Rules.items:
		var it: Dictionary = Rules.items[id]
		if not it.has("price"): continue
		var row := Kit.box(false, 16, [Kit.icon(id, 50), Kit.grow(Kit.box(true, 0, [Kit.label(it.name, 24, Kit.PAPER, Kit.BOLD), Kit.label(it.text, 18, Kit.PAPER2)])), Kit.label("you have %d" % Game.bag.get(id, 0), 18, Kit.MUTE)])
		for n in [1, 5]:
			var cost: int = int(it.price) * n
			var b := Kit.button("Buy %d   %d" % [n, cost], func():
				if Game.coins < cost: return
				Game.coins -= cost
				Game.give(id, n, true)
				open("shop"), "coin", 20)
			b.disabled = Game.coins < cost
			b.custom_minimum_size.x = 170
			row.add_child(b)
		col.add_child(Kit.panel(row, Notch.make(Color(Kit.INK2, .7), Color(Kit.LINE, .5), Color.TRANSPARENT, 10, Vector2(16, 8), Color(it.color))))
	return _scroll(col)


# --- quests, map, settings ------------------------------------------------

func _tab_quests() -> Control:
	var col := Kit.box(true, 12)
	for pass_ in [false, true]:
		for id in Game.quests:
			var q: Dictionary = Game.quests[id]
			if q.done != pass_: continue
			var info: Dictionary = Rules.quests[id]
			var card := Kit.box(true, 5, [Kit.box(false, 10, [Kit.grow(Kit.label(info.name, 32, Kit.LEAF if q.done else Kit.GOLD, Kit.HEAD)), Kit.label("Complete" if q.done else (info.giver if info.giver else "Elderwood"), 18, Kit.PAPER2)])])
			for i in info.stages.size():
				if i > q.stage and not q.done: break
				var s: Array = info.stages[i]
				var ok: bool = q.done or i < q.stage
				card.add_child(Kit.box(false, 10, [Kit.icon("tick" if ok else "target", 22, Kit.LEAF if ok else Kit.PAPER), Kit.label(s[1] + ("  %d/%d" % [q.n, s[2]] if s.size() > 2 and not ok else ""), 21, Kit.MUTE if ok else Kit.PAPER)]))
			var loot := Kit.box(false, 14, [Kit.label("Reward", 18, Kit.PAPER2), Kit.icon("coin", 22, Kit.GOLD), Kit.label(str(int(info.coins)), 19, Kit.GOLD)])
			for r in info.reward:
				loot.add_child(Kit.icon(r, 28))
				loot.add_child(Kit.label("×%d" % info.reward[r], 19))
			card.add_child(loot)
			col.add_child(Kit.panel(card, Notch.make(Color(Kit.INK2, .7), Color(Kit.LINE, .5), Color.TRANSPARENT, 12, Vector2(22, 12), Kit.LEAF if q.done else Kit.GOLD)))
	return _scroll(col)


func _tab_map() -> Control:
	var side := Kit.box(true, 14, [Kit.label("Willowmere Valley", 44, Kit.GOLD, Kit.HEAD), Kit.label("You are in %s." % Rules.spawns[main.world.region(main.player.global_position)].name, 22, Kit.PAPER)])
	for x in [["wildlings", Kit.GOLD, "Maren"], ["shop", Kit.SKY, "Tobin, who also trades"], ["home", Kit.PAPER, "Waystone: rest and save"]]: side.add_child(Kit.box(false, 10, [Kit.icon(x[0], 24, x[1]), Kit.label(x[2], 20)]))
	var found := 0
	for i in Places.SHARDS.size(): if Game.flags.get("shard%d" % i, false): found += 1
	var chests := 0
	for i in Places.CHESTS.size(): if Game.flags.get("chest%d" % i, false): chests += 1
	side.add_child(Kit.label("Echo Shards  %d/%d\nChests  %d/%d" % [found, Places.SHARDS.size(), chests, Places.CHESTS.size()], 22, Kit.PAPER2))
	return Kit.box(false, 36, [MiniMap.new(main, Vector2(690, 690), true), side])


func _tab_settings() -> Control:
	var col := Kit.box(true, 11)
	var row := func(name: String, c: Control): col.add_child(Kit.box(false, 20, [Kit.label(name, 22, Kit.PAPER, null, 260), c]))
	var set_ := func(k: String, v: Variant):
		Game.settings[k] = v
		Game.save_settings()
		if k in ["master", "music", "sfx"]: Sound.apply()
		elif k in ["fullscreen", "vsync"]: main.apply_window()
		elif k == "quality": main.world.quality()
	var pick := Kit.box(false, 8)
	for i in 3:
		var b := Kit.button(["Light", "Balanced", "Beautiful"][i], func():
			set_.call("quality", i)
			_draw_tab(), "", 20)
		b.toggle_mode = true
		b.set_pressed_no_signal(Game.settings.quality == i)
		pick.add_child(b)
	row.call("Graphics", pick)
	for t in [["Fullscreen", "fullscreen"], ["Vertical sync", "vsync"], ["Invert camera", "invert"]]:
		var b := Kit.button("On" if Game.settings[t[1]] else "Off", func():
			set_.call(t[1], not Game.settings[t[1]])
			_draw_tab(), "", 20)
		b.custom_minimum_size.x = 110
		row.call(t[0], b)
	for t in [["Master volume", "master", 0, 1], ["Music", "music", 0, 1], ["Effects", "sfx", 0, 1], ["Camera speed", "sensitivity", .2, 2.5], ["Field of view", "fov", 50, 90], ["Text speed", "text_speed", .5, 4]]:
		var s := HSlider.new()
		s.min_value = t[2]
		s.max_value = t[3]
		s.step = (t[3] - t[2]) / 40.0
		s.value = Game.settings[t[1]]
		s.custom_minimum_size = Vector2(360, 30)
		s.value_changed.connect(func(v: float): set_.call(t[1], v))
		row.call(t[0], s)
	if main.mode != Main.TITLE:
		var slots := Kit.box(false, 8)
		for i in Game.SLOTS:
			var d := Game.peek(i)
			slots.add_child(Kit.button("Slot %d%s" % [i + 1, "" if d.is_empty() else "  ·  " + d.when.substr(5, 11)], func():
				Game.pos = main.player.global_position
				Game.toast.emit("Saved to slot %d." % (i + 1) if Game.save(i) else "Could not write the save!", "save")
				_draw_tab(), "save", 19))
		row.call("Save to (replaces)", slots)
		col.add_child(Kit.box(false, 10, [Kit.button("Save and return to title", func():
			Game.pos = main.player.global_position
			if not Game.save(): Game.toast.emit("Could not write the save!", "save")
			else:
				get_tree().paused = false
				main.mode = Main.TITLE
				closed.emit()
				main.to_title(), "home"), Kit.button("Save and quit", func():
			Game.pos = main.player.global_position
			if Game.save(): get_tree().quit()
			else: Game.toast.emit("Could not write the save!", "save"), "quit")]))
	var keys := Kit.box(true, 7, [Kit.label("Controls", 32, Kit.GOLD, Kit.HEAD)])
	for k in [["Move", "W A S D"], ["Look", "Mouse"], ["Run", "Shift"], ["Creep", "Ctrl or C"], ["Jump", "Space"], ["Talk, gather, approach", "E"], ["Party and satchel", "Tab"], ["Map", "M"], ["Pause", "Esc"], ["Brace in battle", "Space as the blow lands"]]: keys.add_child(Kit.box(false, 16, [Kit.label(k[0], 19, Kit.PAPER2, null, 210), Kit.label(k[1], 19, Kit.PAPER, Kit.BOLD)]))
	return Kit.box(false, 50, [_scroll(col), keys])
