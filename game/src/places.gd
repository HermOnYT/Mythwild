class_name Places
extends Node3D
## Everything in the world you can walk up to and press E on.

const SHARDS := [Vector3(-46, 0, -172), Vector3(150, 0, -97), Vector3(-178, 0, 8), Vector3(-112, 0, 182), Vector3(58, 0, 58)]
const CHESTS := [[Vector3(-68, 0, -158), "silverchime", 2], [Vector3(178, 0, -118), "tonic", 2], [Vector3(-192, 0, 48), "starchime", 1], [Vector3(-34, 0, 186), "silverchime", 2], [Vector3(120, 0, 150), "dawnfeather", 1], [Vector3(96, 0, 20), "reedchime", 5]]
const TONES := [Color("ea6a55"), Color("f0b94a"), Color("48c8e8")]

var main: Main
var world: World
var things: Array[Dictionary] = []  ## {at, r, label (String or Callable), go: Callable, on: bool}
var maren: Creature
var tobin: Creature
var _tune: Array[int] = []
var _heard: Array[int] = []
var _stones: Array[Node3D] = []
var _busy := false


func _init(m: Main) -> void:
	main = m
	world = m.world


func thing(at: Vector3, r: float, label: Variant, go: Callable) -> Dictionary:
	var t := {"at": at, "r": r, "label": label, "go": go, "on": true}
	things.append(t)
	return t


func nearest(p: Vector3) -> Dictionary:
	var best := {}
	var top := 1.0
	for t in things:
		var k: float = p.distance_to(t.at) / t.r
		if t.on and k < top and _label(t) != "":
			top = k
			best = t
	return best


func _label(t: Dictionary) -> String:
	return t.label if t.label is String else t.label.call()


func model(name: String, at: Vector3, size := 1.0, turn := 0.0) -> Node3D:
	var n := Node3D.new()
	for p in world.parts_of(name):
		var m := MeshInstance3D.new()
		m.mesh = p[0]
		m.transform = p[1]
		n.add_child(m)
	n.scale = Vector3.ONE * size
	n.rotation.y = turn
	n.position = at
	add_child(n)
	return n


## Nearest dry, level, unobstructed ground to a hand-placed point.
func _clear(p: Vector3) -> Vector3:
	var space := get_world_3d().direct_space_state
	for i in 200:
		var q := world.on_ground(p + Vector3(cos(i * 2.4), 0, sin(i * 2.4)) * sqrt(i) * .9)
		if world.walkable(q) and world.normal(q.x, q.z).y > .82 and space.intersect_ray(PhysicsRayQueryParameters3D.create(q + Vector3.UP * 12, q + Vector3.UP * .3, 1)).is_empty(): return q
	return world.on_ground(p)


func build() -> void:
	await get_tree().physics_frame  # colliders must exist before we look for clear ground
	await get_tree().physics_frame
	maren = _person("maren", _clear(Vector3(-4.6, 0, 98.6)), PI * .2)
	thing(maren.global_position, 2.6, "Talk to Maren", _maren)
	tobin = _person("tobin", _clear(Vector3(5, 0, 122)), -PI * .8)
	thing(tobin.global_position, 2.6, "Talk to Tobin", _tobin)
	var ws: Vector3 = world.props.waystone[0].origin
	thing(ws, 3.6, "Rest at the waystone", _rest)
	for i in SHARDS.size(): _shard(i)
	for i in CHESTS.size(): _chest(i)
	for t: Transform3D in world.props.berrybush: _forage(t.origin, 2.0, "Pick sweetberries", "sweetberry", null)
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for i in 26:
		var p := _clear(Vector3(rng.randf_range(-190, 170), 0, rng.randf_range(-170, 190)))
		_forage(p, 1.8, "Gather moss salve", "salve", model("herb", p, 1.2, rng.randf() * TAU))
	_ruins()


func _person(id: String, at: Vector3, turn: float) -> Creature:
	var c := Creature.person(id)
	add_child(c)
	c.global_position = at
	c.rotation.y = turn
	var b := StaticBody3D.new()
	var s := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = .35
	cap.height = 1.7
	s.shape = cap
	s.position.y = .85
	b.add_child(s)
	c.add_child(b)
	return c


func _forage(at: Vector3, r: float, label: String, item: String, node: Node3D) -> void:
	var t := thing(at, r, label, Callable())
	t.go = func():
		Game.give(item, randi_range(1, 2))
		Sound.play("pickup")
		Fx.burst(self, at + Vector3.UP * .6, ["8cc46a", "ffd0dc"], 16, {"speed": 2.0, "kind": "leaf", "add": false, "glow": 1.0})
		t.on = false
		if node: node.visible = false
		get_tree().create_timer(240, false).timeout.connect(func():
			t.on = true
			if node: node.visible = true)


func _shard(i: int) -> void:
	var key := "shard%d" % i
	if Game.flags.get(key, false): return
	var p := _clear(SHARDS[i])
	var n := model("crystal_a", p + Vector3.UP * .75, .22)
	var glow := Fx.ambient(n, 26, 2.2, Vector3(2.5, 4, 2.5), .05, Color("48e8d8"), Vector3(0, .6, 0), 4.0)
	glow.local_coords = false
	var l := OmniLight3D.new()
	l.light_color = Color("48e8d8")
	l.omni_range = 7
	l.light_energy = 2.4
	n.add_child(l)
	n.create_tween().set_loops().tween_property(n, "rotation:y", TAU, 5.0).from(0.0)
	var t := thing(p, 2.4, "Take the Echo Shard", Callable())
	t.go = func():
		t.on = false
		Game.flags[key] = true
		Game.give("echoshard")
		Sound.play("chest")
		Fx.burst(self, p + Vector3.UP, ["48e8d8", "ffffff"], 70, {"speed": 5.0, "kind": "spark"})
		n.queue_free()
		if Game.quests.has("echoes"): Game.event("shards")


func _chest(i: int) -> void:
	var key := "chest%d" % i
	var p := _clear(CHESTS[i][0])
	var n := model("chest", p, 1.0, i * 1.3)
	if Game.flags.get(key, false): return
	var t := thing(p, 2.2, "Open the chest", Callable())
	t.go = func():
		t.on = false
		Game.flags[key] = true
		Sound.play("chest")
		Fx.light(self, p + Vector3.UP, Color("ffd070"), 6, 1.2)
		Fx.burst(self, p + Vector3.UP * .6, ["f0b94a", "ffffff"], 50, {"dir": Vector3.UP, "spread": 40.0, "speed": 5.0, "kind": "spark"})
		n.create_tween().tween_property(n, "scale", Vector3(1.12, .86, 1.12), .12).from(Vector3.ONE * 1.1)
		Game.give(CHESTS[i][1], CHESTS[i][2])
		Game.coins += 25


# --- people ---------------------------------------------------------------

func _maren() -> void:
	var ui := main.ui
	main.talk_shot(maren)
	maren.loop("talk")
	if Game.party.is_empty():
		await ui.say("Maren", "You made it over the pass! Then you'll have heard it too: the valley has started humming again.")
		await ui.say("Maren", "Out here nobody travels alone. Three wildlings came down to the green this morning, and I think they were waiting for you.")
		var names := ["cindle", "mossprig", "thornelope"]
		while true:
			var k: int = await ui.ask("Maren", "Which one walks with you?", ["Cindle, warm and stubborn", "Mossprig, slow and kind", "Thornelope, quick and proud"], names)
			var sp: String = names[k]
			if await ui.ask("Maren", "%s. \"%s\" Sure?" % [Rules.species[sp].name, Rules.species[sp].dex], ["Yes, come with me", "Let me think"]) == 0:
				var c := Rules.make(sp, 5)
				Game.add_creature(c)
				main.refresh_companion()
				Sound.play("charm_ok")
				await ui.name_creature(c)
				break
		await ui.say("Maren", "Good. When you meet something wild, let it show you what it can do, then throw a chime. A tired creature listens better, and a sweetberry never hurts.")
		await ui.say("Maren", "Creep up on the shy ones. The fierce ones will come to you.")
		Game.event("talk_maren")
	elif Game.stage("first_light") == "return_maren" or Game.stage("echoes") == "return_maren":
		if Game.stage("echoes") == "return_maren":
			await ui.say("Maren", "All five… Hold them together. Hear that? It's the same tune the old stones hum in the Elderwood.")
			Game.give("echoshard", -Game.bag.get("echoshard", 0), true)
		else:
			await ui.say("Maren", "A new friend already! The chime only asks. They always decide. Remember that.")
		Game.event("return_maren")
		if not Game.quests.has("echoes"):
			await ui.say("Maren", "One more thing. Echo Shards have been turning up, slivers of an old song. I know of five. Would you look for them?")
			Game.start_quest("echoes")
			var have: int = Game.bag.get("echoshard", 0)
			if have > 0: Game.event("shards", have)
			await ui.say("Maren", "They give off a blue-green light, so you'll spot them best at dusk. And Tobin, by the tent, is looking for someone brave.")
	elif not Game.quests.first_light.done:
		await ui.say("Maren", "Weaken it a little, then throw a chime. You'll feel it when it decides to stay.")
	else:
		await ui.say("Maren", ["Rest at the waystone whenever you need to. It remembers you.", "Maravanes come down to the Mirrormere, and to the fen when it rains.", "If two of the same kind look different, look twice. Prismatic ones are one in forty.", "The ruins in the Elderwood hum a tune. Three stones, three notes."].pick_random())
	maren.loop("idle")


func _tobin() -> void:
	var ui := main.ui
	main.talk_shot(tobin)
	tobin.loop("talk")
	if Game.party.is_empty():
		await ui.say("Tobin", "Talk to Maren first, by the waystone. Nobody should wander about here alone.")
	elif Game.stage("cracked") == "return_tobin":
		await ui.say("Tobin", "That's one! Look at the light in it. My gran swore they were just boulders with a temper.")
		Game.event("return_tobin")
	else:
		if not Game.quests.has("cracked"):
			await ui.say("Tobin", "Hear the rumbling, off past the bridge? That's the Cragspire. Something up there is walking around with half a mountain on its back.")
			await ui.say("Tobin", "Befriend a Cragmaw and show me, and I'll make it worth your while. Take a few level nines at least.")
			Game.start_quest("cracked")
			if Game.dex.get("cragmaw", {}).get("caught", 0) > 0: Game.event("befriend_cragmaw")
		if await ui.ask("Tobin", "Want a look at the wares?", ["Show me", "Not now"]) == 0: await ui.shop()
	tobin.loop("idle")


func _rest() -> void:
	main.player.body.once("cheer")
	Sound.play("heal")
	var p: Vector3 = world.props.waystone[0].origin
	Fx.ring(self, p + Vector3.UP * .3, Color("48e8d8"), 14, 1.1)
	Fx.burst(self, p + Vector3.UP * 1.5, ["48e8d8", "ffffff"], 90, {"speed": 4.0, "kind": "spark", "life": 1.4, "gravity": .5})
	Game.heal_party()
	Game.pos = main.player.global_position
	Game.toast.emit("Party rested. Game saved." if Game.save() else "Party rested, but the game could not be saved!", "save")
	await get_tree().create_timer(.8).timeout


# --- the humming stones ---------------------------------------------------

func _ruins() -> void:
	var g: Transform3D = world.props.guardian[0]
	for i in 3:
		var p := _clear(g.origin + Vector3((i - 1) * 4.2, 0, 7.5 + absf(i - 1) * -1.6))
		var s := model("waystone", p, .42)
		var l := OmniLight3D.new()
		l.light_color = TONES[i]
		l.light_energy = 1.2
		l.omni_range = 5
		l.position.y = 3
		s.add_child(l)
		_stones.append(s)
		thing(p, 2.0, func(): return "" if _tune.is_empty() or _busy else "Touch the stone", _touch.bind(i))
	thing(_clear(g.origin + Vector3(0, 0, 3.4)), 3.0, func(): return "" if _busy or Game.flags.get("hymn", false) else "Listen to the guardian", _listen)


func _ring(i: int) -> void:
	Sound.at("chime%d" % i, _stones[i].global_position, 1.3)
	var p := _stones[i].global_position + Vector3.UP * 1.2
	Fx.light(self, p, TONES[i], 9, .6, 9)
	Fx.ring(self, p, TONES[i], 3.4, .5, false)
	Fx.burst(self, p, [TONES[i].to_html(false), "ffffff"], 22, {"speed": 2.6, "kind": "spark"})


func _listen() -> void:
	Game.start_quest("hymn")
	_busy = true
	_tune.clear()
	_heard.clear()
	for i in 5: _tune.append(randi() % 3)
	Game.toast.emit("The guardian hums. Listen, then touch the stones in order.", "wildlings")
	_play_tune()


func _play_tune() -> void:
	await get_tree().create_timer(1.0).timeout
	for i in _tune:
		_ring(i)
		await get_tree().create_timer(.7).timeout
	_busy = false


func _touch(i: int) -> void:
	_ring(i)
	_heard.append(i)
	if _heard[-1] != _tune[_heard.size() - 1]:
		Sound.play("charm_fail", .7)
		Game.toast.emit("That wasn't it. Listen again.", "wildlings")
		_tune.clear()
	elif _heard.size() == _tune.size():
		_tune.clear()
		Game.flags["hymn"] = true
		var g: Vector3 = world.props.guardian[0].origin
		Fx.light(self, g + Vector3.UP * 3, Color("48e8d8"), 16, 3, 22)
		for k in 5: Fx.burst(self, g + Vector3.UP * k, ["48e8d8", "ffffff"], 60, {"speed": 5.0, "kind": "spark", "life": 1.8, "gravity": 1.0, "radius": 1.5})
		Sound.play("evolve")
		Game.event("hymn")
