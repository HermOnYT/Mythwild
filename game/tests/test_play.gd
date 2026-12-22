extends Node
## Plays the slice start to finish without a person: godot --headless --path game res://tests/test_play.tscn
var fails := 0
var main: Main


func ok(c: bool, what: String) -> void:
	print("  ok  " if c else "  FAIL  ", what)
	if not c: fails += 1


func use(label: String) -> bool:
	for t in main.places.things:
		if t.on and main.places._label(t) == label:
			main.player.place(t.at + Vector3(.8, 0, 0))
			await main._use(t)
			return true
	return false


func fight(sp: String, level: int) -> String:
	for i in 100:
		if main.mode == Main.PLAY: break
		await get_tree().create_timer(.1).timeout
	Game.heal_party()
	var at := main.world.on_ground(Vector3(-60, 0, 140))
	main.player.place(at)
	return await main.fight(main.spawn(sp, level, at + Vector3(4, 0, 0)))


func _ready() -> void:
	Engine.time_scale = 12
	Engine.max_fps = 0
	Game.save_dir = "user://test_play"
	DirAccess.make_dir_recursive_absolute(Game.save_dir)
	for i in Game.SLOTS: DirAccess.remove_absolute(Game.save_path(i))
	main = load("res://main.tscn").instantiate()
	add_child(main)
	while main.ui == null or main.world == null or main._title_cam == null: await get_tree().process_frame
	main.ui.auto = true
	Game.new_game()
	main.ui._close_screen()
	await main.begin()
	ok(await use("Talk to Maren") and Game.party.size() == 1 and Game.stage("first_light") == "catch_any", "Maren gives a first companion")
	ok(main.companion != null, "the companion follows")
	Game.give("reedchime", 90, true)
	Rules.gain_xp(Game.party[0], Rules.xp_for(11) - Game.party[0].xp)
	var ends := {}
	for i in 14:
		var e: String = await fight(["mossprig", "thornelope", "maravane"][i % 3], 5)
		ends[e] = ends.get(e, 0) + 1
		if ends.has("caught") and ends.has("won") and i > 4: break
	print("  battles ", ends)
	ok(ends.has("caught"), "a chime can catch")
	ok(Game.dex.size() >= 2 and Game.stage("first_light") == "return_maren", "catching advances the quest")
	await use("Talk to Maren")
	ok(Game.quests.first_light.done and Game.quests.has("echoes"), "Maren rewards and offers the next quest")
	for i in 5: await use("Take the Echo Shard")
	ok(Game.stage("echoes") == "return_maren", "all five shards can be found")
	await use("Talk to Maren")
	ok(Game.quests.echoes.done, "Scattered Echoes completes")
	await use("Talk to Tobin")
	ok(Game.stage("cracked") == "befriend_cragmaw", "Tobin gives his quest")
	Game.party[0].hp = Rules.stats(Game.party[0]).hp
	Game.party[0].xp = Rules.xp_for(12) - 1
	Game.party[0].level = 11
	Game.party[0].sp = "cindle"
	main.refresh_companion()
	for i in 6:
		await fight("mossprig", 3)
		if Game.party[0].sp == "scorchscale": break
	ok(Game.party[0].sp == "scorchscale" and main.companion.body.sp == "scorchscale", "Cindle evolves at 12")
	await use("Listen to the guardian")
	while main.places._busy: await get_tree().process_frame
	for i in main.places._tune.duplicate(): main.places._touch(i)
	ok(Game.quests.hymn.done, "the stones answer the melody")
	while await use("Open the chest"): pass
	ok(Game.bag.has("starchime"), "chests pay out")
	main.player.place(main.world.on_ground(Vector3(24.5, 0, 33.9)) + Vector3.UP * 0)
	await use("Rest at the waystone")
	var party := JSON.stringify(Game.party.map(func(c): return [c.sp, c.level, c.xp, c.moves]))
	ok(Game.peek(0).size() > 0, "resting saves")
	Game.new_game()
	ok(Game.load_slot(0) and JSON.stringify(Game.party.map(func(c): return [c.sp, c.level, c.xp, c.moves])) == party, "the save loads back")
	main.to_title()
	await get_tree().process_frame
	await main.begin()
	ok(main.mode == Main.PLAY and main.companion != null and not await use("Take the Echo Shard"), "a loaded game resumes with its world state")
	for i in Game.party.size(): Game.party[i].hp = 1
	Game.box.clear()
	Game.party = [Game.party[-1]]
	Game.party[0].level = 1
	Game.party[0].sp = "mossprig"
	Game.party[0].moves = ["bump"]
	Game.bag.clear()
	main.player.place(Vector3(-60, 0, 140))
	Game.party[0].hp = 1
	var end: String = await main.fight(main.spawn("cragmaw", 30, Vector3(-56, 0, 140)))
	ok(end == "lost" and Game.party[0].hp > 1 and main.player.global_position.distance_to(Vector3(-8, 7, 101)) < 4, "losing sends you home healed (%s, hp %d, at %s, mode %d)" % [end, Game.party[0].hp, main.player.global_position, main.mode])
	Game.party[0].hp = 1
	Game.party[0].status = "burn"
	Game.party[0].moves = ["shellup"]
	var frail := main.spawn("thornelope", 1, Vector3(-56, 0, 140))
	frail.data.status = "burn"
	frail.data.hp = 1
	frail.data.moves = ["tailwind"]
	end = await main.fight(frail)
	ok(end == "won" and not Game.lead().is_empty() and main.companion != null, "falling together with the foe still gets you home (%s)" % end)
	# real input: walk, refuse deep water, bump into something wild
	Engine.time_scale = 1
	Game.heal_party()
	for w in main.wilds: w.queue_free()
	main.wilds.clear()
	main._spawn = 1e9
	main.player.place(Vector3(-14, 0, 106), PI)
	main.player.yaw = 0
	Input.action_press("forward")
	Input.action_press("sprint")
	await get_tree().create_timer(1.5).timeout
	ok(main.player.global_position.z < 99, "holding forward runs (z %.1f)" % main.player.global_position.z)
	Engine.time_scale = 4
	main.player.place(Vector3(30, 0, 60), PI)
	main.player.yaw = -PI / 2
	var low := 9.0
	for i in 120:
		await get_tree().physics_frame
		low = minf(low, main.player.global_position.y)
	ok(low > -1.3, "the shore stops you before deep water (lowest %.2f)" % low)
	Input.action_release("forward")
	Input.action_release("sprint")
	Engine.time_scale = 12
	main.player.place(Vector3(-60, 0, 140))
	main.spawn("cragmaw", 2, Vector3(-55, 0, 140))
	for i in 100:
		await get_tree().create_timer(.2).timeout
		if main.mode == Main.BUSY: break
	ok(main.mode == Main.BUSY, "a fierce creature charges and starts the battle itself")
	while main.mode == Main.BUSY: await get_tree().process_frame
	# the bridge must carry the player over deep water
	var b: Array = main.world.info.bridge
	Engine.time_scale = 1
	main.player.active = false
	main.player.global_position = Vector3(b[0], 5, b[1])
	main.player.velocity = Vector3.ZERO
	await get_tree().create_timer(1.5).timeout
	ok(main.player.global_position.y > .5 and main.player.is_on_floor(), "the bridge is solid (y %.2f)" % main.player.global_position.y)
	print("play: ", "OK" if fails == 0 else "%d FAILED" % fails)
	get_tree().quit(fails)
