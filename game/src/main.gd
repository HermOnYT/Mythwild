class_name Main
extends Node3D
## Game flow: title, exploring, talking, battling. Owns the world and hands control between systems.

enum {TITLE, PLAY, BUSY}
const MAX_WILD := 11

var world: World
var player: Player
var companion: Companion
var places: Places
var ui: UI
var mode := TITLE
var wilds: Array[Wild] = []
var touring := false        ## scripted screenshots: leave the real mouse and keyboard alone
var _spawn := 0.0
var _region := ""
var _title_cam: Camera3D
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	get_tree().auto_accept_quit = false
	apply_window()
	ui = UI.new(self)
	add_child(ui)
	await ui.loading()
	world = World.new()
	add_child(world)
	world.build()
	player = Player.new(world)
	player.active = false
	add_child(player)
	player.place(Game.pos)
	player.visible = false
	_title_cam = Camera3D.new()
	_title_cam.far = 2600
	_title_cam.fov = 52
	add_child(_title_cam)
	to_title()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--tour"):
			touring = true
			get_viewport().set_disable_input(true)
			add_child(load("res://tests/tour.gd").new(self))


func apply_window() -> void:
	if DisplayServer.get_name() == "headless": return
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if Game.settings.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if Game.settings.vsync else DisplayServer.VSYNC_DISABLED)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST: quit()


func quit() -> void:
	if mode == PLAY:
		Game.pos = player.global_position
		Game.save()
	get_tree().quit()


func to_title() -> void:
	mode = TITLE
	player.active = false
	player.visible = false
	for w in wilds: w.queue_free()
	wilds.clear()
	if companion: companion.queue_free()
	companion = null
	if places: places.queue_free()
	places = null
	Game.clock = 17.6
	world.weather_now("clear")
	_title_cam.fov = 52
	_title_cam.make_current()
	Sound.music("title")
	ui.title()


## Starts play from whatever Game currently holds.
func begin() -> void:
	mode = BUSY
	await ui.fade(1, .5)
	player.visible = true
	player.place(Game.pos, PI if Game.party.is_empty() else 0.0)
	places = Places.new(self)
	add_child(places)
	await places.build()
	player.camera.make_current()
	refresh_companion()
	Sound.music("explore")
	_region = ""
	_spawn = 0
	ui.play()
	resume()
	await ui.fade(0, .8)
	if Game.party.is_empty(): Game.toast.emit("Someone by the waystone is waving.", "journal")


func resume() -> void:
	mode = PLAY
	player.active = true
	player.camera.make_current()
	if not touring: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func hold() -> void:
	mode = BUSY
	player.active = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func refresh_companion() -> void:
	var c := Game.lead()
	if companion:
		if companion.data == c and companion.body.sp == c.get("sp"):
			companion.visible = true
			return
		companion.queue_free()
		companion = null
	if c.is_empty(): return
	companion = Companion.new()
	companion.player = player
	add_child(companion)
	companion.setup(world, c, player.global_position - player.body.global_basis.z * 2 + player.body.global_basis.x * 1.5)
	companion.body.dissolve(1, 0, .6)


func face_to(n: Node3D) -> void:
	var d := n.global_position - player.global_position
	player.body.rotation.y = atan2(d.x, d.z)
	n.rotation.y = atan2(-d.x, -d.z)


## Over-the-shoulder two-shot for conversations; resume() hands the view back.
func talk_shot(n: Node3D) -> void:
	face_to(n)
	var back := (player.global_position - n.global_position).normalized()
	var side := back.cross(Vector3.UP)
	_title_cam.fov = 42
	_title_cam.look_at_from_position(n.global_position + back * 2.7 + side * 1.5 + Vector3.UP * 1.62, n.global_position + Vector3.UP * 1.12 + side * .1)
	_title_cam.make_current()


func _process(delta: float) -> void:
	if world == null: return
	if mode == TITLE:
		var t := Time.get_ticks_msec() * .00002
		var p := Vector3(-2 + sin(t * 3) * 5, 0, 44 + cos(t * 2) * 4)
		p.y = maxf(world.height(p.x, p.z), 0) + 3.4
		_title_cam.look_at_from_position(p, Vector3(-14, 9, -60))
		world.focus = p + Vector3(0, -2, -9)
		Game.clock = 17.6
		return
	var cam := get_viewport().get_camera_3d()
	world.focus = player.global_position if cam == player.camera else cam.global_position - cam.global_basis.z * 7
	if mode != PLAY:
		ui.prompt("")
		return
	Game.playtime += delta
	_spawner(delta)
	var here := world.region(player.global_position)
	if here != _region:
		if _region != "" or here != "vale": ui.banner(Rules.spawns[here].name)
		_region = here
	var t := places.nearest(player.global_position)
	var w := _near_wild()
	var pet: bool = t.is_empty() and w == null and companion != null and companion.global_position.distance_to(player.global_position) < 2.0 + companion.body.radius and player.velocity.length() < .5
	ui.prompt(places._label(t) if not t.is_empty() else ("Approach %s  ·  Lv %d" % [Rules.species[w.data.sp].name, w.data.level] if w else ("Pet %s" % Rules.name_of(companion.data) if pet else "")))
	if Input.is_action_just_pressed("interact"):
		if not t.is_empty(): _use(t)
		elif w: fight(w)
		elif pet: _pet()


func _unhandled_input(e: InputEvent) -> void:
	if mode != PLAY: return
	for a in [["pause", "settings"], ["menu", "party"], ["map", "map"]]:
		if e.is_action_pressed(a[0]):
			get_viewport().set_input_as_handled()
			hold()
			get_tree().paused = true
			await ui.menu(a[1])
			get_tree().paused = false
			if mode == BUSY:
				refresh_companion()
				resume()
			return


func _use(t: Dictionary) -> void:
	hold()
	await t.go.call()
	if mode == BUSY: resume()


func _pet() -> void:
	hold()
	face_to(companion)
	player.body.once("cheer")
	companion.body.once("victory")
	companion.body.cry()
	companion.data.bond = mini(companion.data.bond + 1, 100)
	Fx.burst(self, companion.body.centre() + Vector3.UP * .4, ["ea6a55", "ffd0dc"], 16, {"speed": 1.6, "gravity": 1.4, "kind": "spark", "life": 1.1})
	await get_tree().create_timer(1.3).timeout
	resume()


func _near_wild() -> Wild:
	if Game.lead().is_empty(): return null
	for w in wilds:
		if not w.frozen and w.global_position.distance_to(player.global_position) < 5.0 + w.body.radius: return w
	return null


func _spawner(delta: float) -> void:
	_spawn -= delta
	if _spawn > 0: return
	_spawn = .7
	for w in wilds.duplicate():
		if not is_instance_valid(w) or w.frozen: wilds.erase(w)
		elif w.global_position.distance_to(player.global_position) > 95:
			wilds.erase(w)
			w.queue_free()
	if wilds.size() >= MAX_WILD: return
	var a := _rng.randf() * TAU
	var p := world.on_ground(player.global_position + Vector3(cos(a), 0, sin(a)) * _rng.randf_range(26, 62))
	if not world.walkable(p) or Vector2(p.x + 8, p.z - 98).length() < 36: return  # the village stays peaceful
	var pick := Rules.pick_spawn(world.region(p), world.night > .5, world.rain > .4, _rng)
	spawn(pick[0], pick[1], p)


func spawn(sp: String, level: int, p: Vector3) -> Wild:
	var w := Wild.new()
	w.player = player
	w.world = world
	w.data = Rules.make(sp, level, _rng)
	w.body = Creature.create(sp, w.data.variant)
	w.add_child(w.body)
	w.position = world.on_ground(p)
	w.rotation.y = _rng.randf() * TAU
	add_child(w)
	w.met.connect(fight)
	wilds.append(w)
	return w


func fight(w: Wild) -> String:
	if mode != PLAY: return ""
	hold()
	var home := player.global_position
	var ambush := not w.aware() and player.sneaking
	for o in wilds: o.frozen = true
	for o in wilds: if o != w: o.visible = false
	w._mark.visible = false
	var b := Battle.new(self)
	add_child(b)
	var end := await b.run(w, ambush)
	await ui.fade(1, .3)
	b.queue_free()
	RenderingServer.global_shader_parameter_set("arena", Vector4.ZERO)
	wilds.erase(w)
	w.queue_free()
	for o in wilds:
		o.frozen = false
		o.visible = true
		if o.global_position.distance_to(home) < 16: o.leave()
	if end == "lost" or Game.lead().is_empty():  # both sides can fall in the same round
		Game.heal_party()
		var lose := int(Game.coins * .1)
		Game.coins -= lose
		home = Vector3(-8, 0, 101)
		Game.toast.emit("You wake by the waystone. %d coins lighter." % lose, "home")
	player.place(home, player.body.rotation.y)
	player.camera.make_current()
	refresh_companion()
	if companion: companion.global_position = world.on_ground(home - player.body.global_basis.z * 2.2)
	Sound.music("explore")
	resume()
	ui.fade(0, .4)
	return end
