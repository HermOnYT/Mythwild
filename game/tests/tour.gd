extends Node
## Dev tool: godot --path game -- --tour=<name>[,<name>]   plays scripted scenes and saves screenshots to user://
var main: Main
func _init(m: Main) -> void: main = m
func shot(name: String, wait := .0) -> void:
	if wait > 0: await get_tree().create_timer(wait).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("user://%s.png" % name)
	print("shot ", name, " fps ", Engine.get_frames_per_second())
func _ready() -> void:
	seed(4)
	var want: PackedStringArray = OS.get_cmdline_user_args()[0].get_slice("=", 1).split(",")
	for w in want: await call(w)
	get_tree().quit()
func portraits() -> void:
	DirAccess.make_dir_recursive_absolute("res://assets/ui")
	for sp in Rules.species:
		var v := Viewer.new(Vector2(256, 256))
		main.ui.root.add_child(v)
		v.size = Vector2(256, 256)
		v.show_creature(sp, false, 1.95 if sp != "thornelope" else 2.2)
		v._spin = 0
		for i in 12: await get_tree().process_frame
		v.image().save_png("res://assets/ui/%s.png" % sp)
		v.queue_free()
func title() -> void: await shot("title", 3)
func start() -> void:
	Game.save_dir = "user://test"
	DirAccess.make_dir_recursive_absolute(Game.save_dir)
	Game.new_game()
	main.ui._close_screen()
	await main.begin()
	await shot("start", 2.5)
func party() -> void:
	main.ui.auto = true
	for x in [["cindle", 9], ["mossprig", 7], ["cragmaw", 14]]: Game.add_creature(Rules.make(x[0], x[1]))
	main.ui.auto = false
	main.refresh_companion()
	Game.give("silverchime", 4)
	Game.start_quest("echoes")
	await shot("walk", 1.5)
func menus() -> void:
	main.hold()
	for t in ["party", "wildlings", "satchel", "quests", "map", "settings", "shop"]:
		var m := MenuPanel.new(main, t)
		main.ui.hud.visible = false
		main.ui._show_screen(m)
		await shot("menu_" + t, .7)
	main.ui._close_screen()
	main.ui.hud.visible = true
	main.resume()
func talk() -> void:
	main.player.place(main.places.maren.global_position + Vector3(.3, 0, 2), PI)
	main.talk_shot(main.places.maren)
	main.ui.ask("Maren", "Which one walks with you?", ["Cindle, warm and stubborn", "Mossprig, slow and kind", "Thornelope, quick and proud"], ["cindle", "mossprig", "thornelope"])
	await shot("talk", 1.2)
	main.ui._shut_talk()
func battle() -> void:
	for x in [["thornelope", Vector3(-72, 0, 150)], ["cragmaw", Vector3(140, 0, -80)]]:
		Game.clock = 9.0
		main.player.place(main.world.on_ground(x[1]) + Vector3(6, 0, 0))
		await get_tree().create_timer(.3).timeout
		var w := main.spawn(x[0], 8, x[1])
		main.fight(w)
		await shot("b_%s_intro" % x[0], 1.8)
		while main.ui.battle == null or main.ui.battle._cmd == null: await get_tree().process_frame
		await shot("b_%s_menu" % x[0], .9)
		var p := main.ui.battle
		p.picked.emit({"kind": "move", "move": "sparkspit"})
		for i in 5: await shot("b_%s_%d" % [x[0], i], .5)
		while p._cmd == null: await get_tree().process_frame
		p.picked.emit({"kind": "chime", "item": "silverchime"})
		for i in 3: await shot("b_%s_c%d" % [x[0], i], .85)
		while main.ui.battle != null:
			if p._cmd: p.picked.emit({"kind": "run"})
			for n in main.ui.root.find_children("*", "LineEdit", true, false): n.text_submitted.emit("")
			await get_tree().create_timer(.2).timeout
		await get_tree().create_timer(1).timeout
func sights() -> void:
	for s in [["fen", Vector3(-150, 0, 34), 21.2, "clear", 1.2], ["rain", Vector3(-60, 0, 60), 11.0, "rain", 2.4], ["dusk", Vector3(-8, 0, 112), 19.2, "clear", 0.0], ["crag", Vector3(140, 0, -88), 9.0, "clear", -1.2], ["mere", Vector3(118, 0, 158), 7.0, "mist", -2.2], ["ruins", Vector3(-95, 0, -163), 10.0, "clear", 0.0], ["bridge", Vector3(24.5, 3, 33.9), 15.0, "clear", -.6], ["falls", Vector3(3, 0, -146), 12.0, "clear", .4]]:
		Game.clock = s[2]
		main.world.weather_now(s[3])
		main.world.rain = 1.0 if s[3] == "rain" else 0.0
		main.world.env.set_meta("mist", 1.0 if s[3] == "mist" else 0.0)
		main.player.place(main.world.on_ground(s[1]) + Vector3.UP * s[1].y, PI + s[4])
		main.companion.global_position = main.world.on_ground(s[1] + Vector3(1.5, 0, 1))
		main._spawn = 0
		await shot("s_" + s[0], 2.5)
func evolve() -> void:
	main.player.place(Vector3(-60, 0, 140))
	var w := main.spawn("mossprig", 5, Vector3(-55, 0, 140))
	Game.party.assign([Rules.make("cindle", 12)])
	main.ui.auto = true
	main.fight(w)
	while main.ui.battle == null or main.ui.battle.b.me.is_empty(): await get_tree().process_frame
	await get_tree().create_timer(5).timeout
	Game.party[0].hp = 40
	w.data.hp = 1
	while not main.ui.battle._log.text.begins_with("Something"): await get_tree().process_frame
	for i in 5: await shot("e_%d" % i, 1.3)
	main.ui.auto = false
func perf() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for q in 3:
		Game.settings.quality = q
		main.world.quality()
		for p in [["village", Vector3(-8, 0, 108)], ["forest", Vector3(-90, 0, -110)], ["fen", Vector3(-150, 0, 34)]]:
			main.player.place(p[1], PI)
			await get_tree().create_timer(1.2).timeout
			var times := []
			var last := Time.get_ticks_usec()
			for i in 200:
				await get_tree().process_frame
				times.append((Time.get_ticks_usec() - last) / 1000.0)
				last = Time.get_ticks_usec()
			times.sort()
			print("quality %d %-8s median %.1f ms, 99th %.1f ms" % [q, p[0], times[100], times[197]])
