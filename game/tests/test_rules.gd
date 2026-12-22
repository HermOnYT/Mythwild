extends Node
## Headless rules and save checks: godot --headless --path game res://tests/test_rules.tscn

var fails := 0


func ok(cond: bool, what: String) -> void:
	if not cond:
		fails += 1
		printerr("FAIL ", what)


func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for sp in Rules.species:  # data integrity
		var s: Dictionary = Rules.species[sp]
		for l in s.learn: ok(Rules.moves.has(l[1]), "%s learns unknown %s" % [sp, l[1]])
		for t in s.types: ok(Rules.types.has(t), "%s type %s" % [sp, t])
		if s.has("evo"): ok(Rules.species.has(s.evo.to), sp + " evolves to nothing")
		for f in ["%s.glb", "%s_albedo.png", "%s_normal.png", "%s_orm.png"]: ok(ResourceLoader.exists("res://assets/creatures/" + f % s.model), "missing " + f % s.model)
		for snd in ["cry_", "roar_"]: ok(ResourceLoader.exists("res://assets/audio/%s%s.wav" % [snd, sp]), "missing %s%s" % [snd, sp])
		var c := Rules.make(sp, 20, rng)
		for l in range(1, 51): ok(Rules.make(sp, l, rng).moves.any(func(m): return Rules.moves[m].cost == 0), "%s Lv %d has no free move" % [sp, l])
		var scene: Node = load("res://assets/creatures/%s.glb" % s.model).instantiate()
		var ap: AnimationPlayer = scene.find_children("*", "AnimationPlayer", true, false)[0]
		for a in Creature.CLIPS: ok(ap.has_animation(a), "%s has no '%s' (%s)" % [sp, a, ap.get_animation_list()])
		scene.free()
	for m in Rules.moves.values(): ok(Rules.types.has(m.type), "move type " + m.name)
	for r in Rules.spawns:
		for e in Rules.spawns[r].table: ok(Rules.species.has(e[0]), "spawn " + e[0])
		for n in [true, false]: ok(Rules.species.has(Rules.pick_spawn(r, n, false, rng)[0]), "empty table " + r)
	ok(is_equal_approx(Rules.effectiveness("fire", ["nature"]), 1.6), "fire beats nature")
	ok(is_equal_approx(Rules.effectiveness("nature", ["fire"]), .6), "fire resists nature")
	var c := Rules.make("cindle", 5, rng)
	var r := Rules.gain_xp(c, Rules.xp_for(12) - c.xp)
	ok(c.level == 12 and r.levels == 7, "levelling")
	ok(c.moves.size() == 4 and "scorchclaw" in c.moves, "learned moves %s" % [c.moves])
	ok(c.moves.any(func(m): return Rules.moves[m].cost == 0), "keeps a free move")
	ok(Rules.can_evolve(c), "can evolve")
	Rules.evolve(c)
	ok(c.sp == "scorchscale" and c.hp <= Rules.stats(c).hp, "evolved")
	var b := Rules.battler(Rules.make("mossprig", 4, rng))
	var full := Rules.capture_chance(b, "reedchime")
	b.c.hp = 1
	ok(Rules.capture_chance(b, "reedchime") > full * 2, "weakening helps capture")
	var brute := Rules.battler(Rules.make("cragmaw", 30, rng))
	var tiny := Rules.battler(Rules.make("mossprig", 1, rng))
	var hits := 0
	for i in 40: if Rules.moves[Rules.choose(brute, tiny, rng)].pow > 0: hits += 1
	ok(hits == 40, "the AI takes a sure knockout (%d/40)" % hits)
	# simulated battles must always finish, and an even match should not be a formality
	var turns := 0
	var wins := 0
	for i in 300:
		var x := Rules.battler(Rules.make("cindle", 6, rng))
		var y := Rules.battler(Rules.make("mossprig", 5, rng))
		var n := 0
		while x.c.hp > 0 and y.c.hp > 0 and n < 80:
			for p in [[x, y], [y, x]]:
				var m := Rules.choose(p[0], p[1], rng)
				ok(m != "", "always has a move")
				p[0].focus = mini(p[0].focus - int(Rules.moves[m].cost) + 1, Rules.MAX_FOCUS)
				if Rules.moves[m].pow > 0: p[1].c.hp = maxi(0, p[1].c.hp - Rules.damage(p[0], p[1], m, rng).dmg)
				if p[1].c.hp <= 0: break
			n += 1
		turns += n
		wins += int(y.c.hp <= 0)
	print("avg battle %.1f turns, cindle wins %d/300" % [turns / 300.0, wins])
	ok(turns / 300.0 > 2.5 and turns / 300.0 < 12, "battle length")
	# save round trip, in a scratch folder so real saves are never touched
	Game.save_dir = "user://test"
	DirAccess.make_dir_recursive_absolute(Game.save_dir)
	Game.new_game()
	Game.add_creature(c)
	Game.event("talk_maren")
	Game.pos = Vector3(1, 2, 3)
	ok(Game.save(0), "save")
	Game.new_game()
	ok(Game.party.is_empty(), "new game clears party")
	ok(Game.load_slot(0), "load")
	ok(Game.party.size() == 1 and Game.party[0].sp == "scorchscale" and Game.party[0].level is int, "party restored")
	ok(Game.quests.first_light.stage == 1 and Game.pos == Vector3(1, 2, 3), "quest and position restored")
	FileAccess.open(Game.save_path(1), FileAccess.WRITE).store_string("{broken")
	ok(not Game.load_slot(1), "corrupt save is refused")
	Game.event("catch_any")
	Game.event("return_maren")
	ok(Game.quests.first_light.done and Game.bag.get("silverchime", 0) == 5, "quest reward")
	for i in 6: Game.add_creature(Rules.make("mossprig", 3, rng))
	ok(Game.party.size() == Game.PARTY_MAX and Game.box.size() == 3, "overflow goes to storage")
	print("rules: %s" % ("OK" if fails == 0 else "%d FAILED" % fails))
	get_tree().quit(mini(fails, 1))
