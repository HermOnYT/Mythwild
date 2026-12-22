class_name Battle
extends Node3D
## Directs one battle: turn order, camera, animation and effects. The numbers all come from Rules.

signal struck

var main: Main
var me: Dictionary          ## battler + "node"
var foe: Dictionary
var cam: Camera3D
var rng := RandomNumberGenerator.new()
var turn := 0
var _axis := Vector3.FORWARD
var _side := Vector3.RIGHT
var _mid := Vector3.ZERO
var _base := Transform3D()
var _fov := 55.0
var _shake := 0.0
var _move: Tween
var _wild: Wild
var _brace_at := -9.0
var _bracing := false


func _init(m: Main) -> void:
	main = m


func wait(t: float) -> void:
	await get_tree().create_timer(t).timeout


## Runs the battle to its end: "won", "caught", "fled" or "lost".
func run(wild: Wild, ambush: bool) -> String:
	_wild = wild
	rng.randomize()
	Sound.play("encounter")
	Sound.music("battle", .4)
	cam = Camera3D.new()
	cam.far = 2600
	add_child(cam)
	cam.global_transform = main.player.camera.global_transform
	cam.fov = main.player.camera.fov
	_base = cam.global_transform
	_fov = cam.fov
	await main.ui.flash_wipe()
	_find_arena(wild.global_position)
	cam.make_current()
	foe = Rules.battler(wild.data)
	foe.node = wild.body
	Game.see(foe.c.sp)
	wild.rotation = Vector3.ZERO
	wild.body.quaternion = Quaternion.IDENTITY
	if main.companion: main.companion.visible = false
	main.ui.battle_open(self)
	_stand(wild, _spot(foe, 1), -_axis)
	_send(Game.lead(), true)
	_stand_player()
	# establishing shot sweeps past the wild creature
	var f: Vector3 = foe.node.global_position
	var h: float = foe.node.height
	_cut(f - _axis * (2.2 + h * 1.3) + _side * (1.0 + h * .5) + Vector3.UP * (.4 + h * .3), f + Vector3.UP * h * .55, 50)
	shot(f - _axis * (3.2 + h * 1.5) - _side * (.8 + h * .4) + Vector3.UP * (.7 + h * .5), f + Vector3.UP * h * .5, 1.9, 46)
	foe.node.once("cast" if h > 1.2 else "idle2")
	foe.node.cry(h > 1.2)
	var rare := " A prismatic one!" if foe.c.variant else ""
	await say("A wild %s appears!%s" % [Rules.name_of(foe.c), rare], 1.5)
	if ambush:
		me.focus += 2
		await say("You caught it unaware. %s starts with extra Focus." % Rules.name_of(me.c), 1.1)
	await say("Go, %s!" % Rules.name_of(me.c), .2)
	_wide(.8)
	me.node.once("idle2")
	me.node.cry()
	await wait(.9)
	var end := ""
	while end == "":
		end = await _round()
	await _finish(end)
	return end


func _find_arena(near: Vector3) -> void:
	var space := get_world_3d().direct_space_state
	var best := 1e9
	var q := PhysicsShapeQueryParameters3D.new()
	var ball := SphereShape3D.new()
	ball.radius = 5.5
	q.shape = ball
	q.collision_mask = 1
	for i in 40:
		var p := near + (Vector3.ZERO if i == 0 else Vector3(cos(i * 2.4), 0, sin(i * 2.4)) * sqrt(i) * 3.0)
		p = main.world.on_ground(p)
		if not main.world.walkable(p): continue
		q.transform.origin = p + Vector3.UP * 7.2
		var cost := p.distance_to(near) * .06 + space.intersect_shape(q, 8).size() * 1.2
		for k in 8:
			var e := p + Vector3(cos(k * PI / 4), 0, sin(k * PI / 4)) * 5.5
			var dh := absf(main.world.height(e.x, e.z) - p.y)
			cost += dh * .5 + (3.0 if not main.world.walkable(e) else 0.0)
		if cost < best:
			best = cost
			_mid = p
	_axis = near - main.player.global_position
	_axis.y = 0
	_axis = _axis.normalized() if _axis.length() > .1 else Vector3.FORWARD
	_side = _axis.cross(Vector3.UP).normalized()
	RenderingServer.global_shader_parameter_set("arena", Vector4(_mid.x, _mid.y, _mid.z, 11))


func _spot(b: Dictionary, dir: int) -> Vector3:
	return main.world.on_ground(_mid + _axis * dir * (2.4 + b.node.radius)) + Vector3.UP * b.node.hover


func _stand(n: Node3D, p: Vector3, facing: Vector3) -> void:
	n.global_position = p
	n.rotation = Vector3(0, atan2(facing.x, facing.z), 0)


func _stand_player() -> void:
	var p := main.world.on_ground(_mid - _axis * (5.2 + me.node.radius) - _side * (1.8 + me.node.radius * .6))
	main.player.global_position = p
	main.player.velocity = Vector3.ZERO
	main.player.body.rotation.y = atan2(_axis.x, _axis.z)


func _send(c: Dictionary, first := false) -> void:
	if not first:
		var old: Creature = me.node
		old.dissolve(0, 1, .35).tween_callback(old.queue_free)
	me = Rules.battler(c)
	me.node = Creature.create(c.sp, c.variant)
	add_child(me.node)
	_stand(me.node, _spot(me, -1), _axis)
	me.node.dissolve(1, 0, .6)
	Fx.burst(self, me.node.centre(), ["f0b94a", "fff4cc"], 40, {"speed": 4.0, "kind": "spark"})
	Sound.play("charm_ok", .5, 1.2)
	main.ui.battle_refresh()


# --- camera ---------------------------------------------------------------

func _cut(p: Vector3, look: Vector3, fov := 55.0) -> void:
	if _move: _move.kill()
	_base = _aim(p, look)
	_fov = fov


func _aim(p: Vector3, look: Vector3) -> Transform3D:
	p.y = maxf(p.y, main.world.height(p.x, p.z) + .35)
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(look, p, 1))
	if hit and hit.position.distance_to(look) > 1.5: p = hit.position + (look - p).normalized() * .4
	return Transform3D(Basis(), p).looking_at(look)


func shot(p: Vector3, look: Vector3, time := .6, fov := 55.0) -> void:
	if _move: _move.kill()
	var a := _base
	var b := _aim(p, look)
	_move = create_tween().set_parallel()
	_move.tween_method(func(t: float): _base = a.interpolate_with(b, t), 0.0, 1.0, time).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_move.tween_property(self, "_fov", fov, time)


func _wide(time := .7) -> void:
	var a: Creature = me.node
	var b: Creature = foe.node
	var h := maxf(a.height, .8)
	var p := a.global_position - _axis * (3.0 + a.radius * 1.7) + _side * (1.9 + a.radius * 1.1) + Vector3.UP * (1.35 + h * .7)
	shot(p, a.centre().lerp(b.centre(), .55) + _side * .5 - Vector3.UP * .25, time, 54)


func _on(b: Dictionary, time := .45, side := 1.0) -> void:
	var n: Creature = b.node
	var h := maxf(n.height, .9)
	var f := n.global_basis.z
	shot(n.global_position + f * (1.7 + h * 1.15) + f.cross(Vector3.UP) * side * (1.1 + h * .75) + Vector3.UP * (.35 + h * .55), n.centre(), time, 48)


func _process(delta: float) -> void:
	if cam == null: return
	_shake = move_toward(_shake, 0, delta * 1.6)
	var t := Time.get_ticks_msec() * .001
	var o := Vector3(sin(t * .5), sin(t * .73) * .5, 0) * .06 + Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * _shake * .22
	cam.global_transform = _base.translated_local(o)
	cam.fov = _fov
	if _bracing and Input.is_action_just_pressed("ok"): _brace_at = t


# --- turns ----------------------------------------------------------------

func say(text: String, hold := .9) -> void:
	main.ui.battle_log(text)
	await wait(hold)


func _round() -> String:
	turn += 1
	main.ui.battle_refresh()
	_wide()
	var act: Dictionary = await main.ui.battle_action(self)
	main.ui.battle_log("")
	me.guard = false
	foe.guard = false
	match act.kind:
		"run":
			var odds := .55 + .1 * turn + (Rules.stat(me, "spd") - Rules.stat(foe, "spd")) / 120.0
			if rng.randf() < odds: return "fled"
			await say("%s blocks the way!" % Rules.name_of(foe.c))
		"swap":
			await say("%s, come back!" % Rules.name_of(me.c), .4)
			_send(act.creature)
			await say("Go, %s!" % Rules.name_of(me.c), .8)
		"item": await _use_item(act.item)
		"chime":
			if await _ring_chime(act.item): return "caught"
		"guard":
			me.guard = true
			me.focus = mini(me.focus + 1, Rules.MAX_FOCUS)
			me.node.once("guard", true)
			Sound.play("buff", .6)
			await say("%s braces itself." % Rules.name_of(me.c), .7)
	var plan := Rules.choose(foe, me, rng)
	var order := []
	if act.kind == "move":
		var a: float = Rules.stat(me, "spd") + 1000.0 * Rules.moves[act.move].get("priority", 0)
		var b: float = Rules.stat(foe, "spd") + 1000.0 * Rules.moves[plan].get("priority", 0)
		order = [[me, foe, act.move], [foe, me, plan]]
		if b > a: order.reverse()
	else: order = [[foe, me, plan]]
	for o in order:
		if o[0].c.hp <= 0 or o[1].c.hp <= 0: continue
		await _act(o[0], o[1], o[2])
	if me.guard: me.node.release()
	for b in [me, foe]:
		if b.c.status == "burn" and b.c.hp > 0:
			var d := maxi(1, int(b.max / 14.0))
			b.node.flash(Color("ff7a30"))
			Fx.burst(self, b.node.centre(), ["ff6a1c", "ffe27a"], 24, {"speed": 2.0, "gravity": 2.0, "kind": "puff"})
			_hurt(b, d, Color("ff9a50"))
			await say("%s is hurt by its burn." % Rules.name_of(b.c), .8)
		b.focus = mini(b.focus + 1, Rules.MAX_FOCUS)
	if foe.c.hp <= 0:
		await _faint(foe)
		if me.c.hp <= 0: await _faint(me)
		return "won"
	if me.c.hp <= 0:
		await _faint(me)
		if Game.lead().is_empty(): return "lost"
		var next: Dictionary = await main.ui.battle_swap(self)
		_send(next)
		await say("Go, %s!" % Rules.name_of(me.c), .8)
	return ""


func _act(a: Dictionary, d: Dictionary, move: String) -> void:
	var m: Dictionary = Rules.moves[move]
	var who := Rules.name_of(a.c)
	if a.sleep > 0:
		a.sleep -= 1
		if a.sleep > 0:
			await say("%s is fast asleep." % who, .9)
			return
		a.c.status = ""
		main.ui.battle_refresh()
		await say("%s wakes up!" % who, .7)
	a.focus -= int(m.cost)
	main.ui.battle_refresh()
	main.ui.battle_log("%s uses %s!" % [who, m.name])
	var n: Creature = a.node
	var t: Creature = d.node
	var home := n.global_position
	var melee: bool = m.fx == "slam"
	_on(a, .35, 1.0 if a == me else -1.0)
	await wait(.38)
	var clip := "attack" if melee else "cast"
	var length := n.once(clip, false, 1.1)
	var land: float = length * Creature.HIT_AT[clip]
	if m.pow >= 80: n.cry(true)
	if melee:
		var reach := home.distance_to(t.global_position) - (n.radius + t.radius) * .85
		var to := home + (t.global_position - home).normalized() * reach
		var tw := create_tween()
		tw.tween_interval(land * .25)
		tw.tween_property(n, "global_position", to, land * .7).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
		tw.tween_interval(.22)
		tw.tween_property(n, "global_position", home, .4).set_ease(Tween.EASE_IN_OUT).set_trans(Tween.TRANS_SINE)
	else:
		Fx.burst(self, n.centre(), Fx.TINT[m.type], 30, {"speed": 1.6, "gravity": 1.2, "life": land, "explode": .1, "kind": "spark", "radius": n.radius})
	await wait(land * .35)
	if m.fx != "aura": _on(d, land * .6, -1.0 if a == me else 1.0)
	_bracing = d == me and m.pow > 0
	if _bracing: main.ui.brace_hint(land * .65)
	await wait(land * .6)
	Sound.play("el_%s" % m.type if ResourceLoader.exists("res://assets/audio/el_%s.wav" % m.type) else "el_arcane", .8, rng.randf_range(.95, 1.05))
	var delay := Fx.cast(self, m, n, t)
	if delay > 0: await wait(delay)
	await _resolve(a, d, move, m)
	_bracing = false
	await wait(.55)


func _resolve(a: Dictionary, d: Dictionary, move: String, m: Dictionary) -> void:
	var t: Creature = d.node
	if m.pow > 0:
		var r := Rules.damage(a, d, move, rng)
		if r.miss:
			t.once("jump", false, 1.4)
			Sound.play("dodge")
			_popup(t, "Miss", Color("cfc7ae"))
			await wait(.4)
			return
		if d == me and Time.get_ticks_msec() * .001 - _brace_at < .4:
			r.dmg = maxi(1, int(r.dmg * .6))
			_popup(t, "Braced!", Color("74c0dd"), .5)
			Sound.play("buff", .8, 1.4)
		_brace_at = -9
		_hurt(d, r.dmg, Color("f0b94a") if r.crit else (Color("ff8a70") if r.eff > 1 else Color.WHITE), 1.45 if r.crit or r.eff > 1 else 1.0)
		t.flash(Color.WHITE)
		if d.c.hp > 0 and not d.guard: t.once("hit")
		_shake = clampf(r.dmg / float(d.max) * 1.6, .15, .8)
		Sound.play("hit_crit" if r.crit or r.eff > 1 else ("hit_weak" if r.eff < 1 else "hit_phys"))
		if r.crit or d.c.hp <= 0:  # hit-stop sells the weight of a big blow
			Engine.time_scale *= .12
			await get_tree().create_timer(.07, true, false, true).timeout
			Engine.time_scale /= .12
		if r.crit: await say("A critical blow!", .5)
		elif r.eff > 1: await say("It strikes a weakness!", .5)
		elif r.eff < 1: await say("It barely makes a mark.", .5)
		if m.has("drain"):
			_mend(a, maxi(1, int(r.dmg * m.drain)))
		if d.sleep > 0 and rng.randf() < .5:
			d.sleep = 0
			d.c.status = ""
			await say("%s is jolted awake!" % Rules.name_of(d.c), .6)
	elif rng.randf() * 100 >= m.acc:
		_popup(t, "Miss", Color("cfc7ae"))
		await say("It misses.", .6)
		return
	if m.has("heal"): _mend(a, int(a.max * m.heal))
	if d.c.hp <= 0 or rng.randf() >= m.get("chance", 0): return
	if m.has("status") and d.c.status == "":
		d.c.status = m.status
		if m.status == "lull": d.sleep = rng.randi_range(2, 3)
		Sound.play("debuff")
		await say("%s %s" % [Rules.name_of(d.c), "drifts off to sleep." if m.status == "lull" else "is burning!"], .7)
	for pair in [[a, "self"], [d, "foe"]]:
		if not m.has(pair[1]): continue
		var got := Rules.shift(pair[0], m[pair[1]])
		for s in got:
			Sound.play("buff" if got[s] > 0 else "debuff")
			_popup(pair[0].node, "%s %s" % [Rules.STAT_NAMES[s], "▲" if got[s] > 0 else "▼"], Color("8cc46a") if got[s] > 0 else Color("b18be0"), .3)
			await wait(.35)
	main.ui.battle_refresh()


func _hurt(b: Dictionary, dmg: int, color: Color, size := 1.0) -> void:
	b.c.hp = maxi(0, b.c.hp - dmg)
	_popup(b.node, str(dmg), color, 0, size)
	main.ui.battle_refresh()


func _mend(b: Dictionary, n: int) -> void:
	b.c.hp = mini(b.max, b.c.hp + n)
	_popup(b.node, "+%d" % n, Color("8cc46a"))
	Fx.burst(self, b.node.centre(), ["8cc46a", "eaffb0"], 30, {"speed": 1.5, "gravity": 2.0, "kind": "spark", "radius": b.node.radius})
	Sound.play("heal", .7)
	main.ui.battle_refresh()


func _popup(n: Creature, text: String, color: Color, rise := 0.0, size := 1.0) -> void:
	var l := Label3D.new()
	l.text = text
	l.font = Kit.HEAD
	l.font_size = 96
	l.outline_size = 26
	l.outline_modulate = Color("0f1f1d")
	l.modulate = color
	l.pixel_size = .0052 * size * (1 + n.height * .12)
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.render_priority = 10
	l.outline_render_priority = 9
	add_child(l)
	l.global_position = n.global_position + Vector3(randf_range(-.25, .25), n.height + .15 + rise, randf_range(-.25, .25))
	l.scale = Vector3.ONE * .3
	var t := l.create_tween()
	t.tween_property(l, "scale", Vector3.ONE, .22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.parallel().tween_property(l, "position:y", l.position.y + .55, .9).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	t.tween_property(l, "modulate:a", 0.0, .25)
	t.parallel().tween_property(l, "outline_modulate:a", 0.0, .25)
	t.tween_callback(l.queue_free)


func _faint(b: Dictionary) -> void:
	_on(b, .5)
	b.node.once("faint", true)
	b.node.cry()
	Sound.play("faint")
	await say("%s %s" % [Rules.name_of(b.c), "yields and slips away." if b == foe else "can't go on!"], 1.4)


func _use_item(id: String) -> void:
	var it: Dictionary = Rules.items[id]
	Game.give(id, -1)
	main.player.body.once("throw")
	await wait(.5)
	match it.kind:
		"heal":
			_mend(me, it.heal)
			if id == "tonic":
				me.c.status = ""
				me.sleep = 0
			await say("%s feels better." % Rules.name_of(me.c))
		"bait":
			foe.charm += .5
			foe.node.once("idle2")
			Fx.burst(self, foe.node.centre(), ["e2547a", "ffd0dc"], 26, {"speed": 1.6, "gravity": 1.5, "kind": "spark"})
			Sound.play("pickup")
			await say("%s nibbles the berry and calms down." % Rules.name_of(foe.c))


## Throws a chime at the wild creature. True if it chose to stay.
func _ring_chime(id: String) -> bool:
	Game.give(id, -1)
	var color := Color(Rules.items[id].color)
	var p := main.player
	var n: Creature = foe.node
	var hand := p.global_position + Vector3.UP * 1.5
	shot(hand - _axis * 2.2 + _side * 1.1 + Vector3.UP * .5, hand + _axis * 6, .45, 50)
	main.ui.battle_log("You throw a %s." % Rules.items[id].name)
	await wait(.4)
	var len := p.body.once("throw")
	await wait(len * .47)
	Sound.play("throw")
	var orb := Node3D.new()
	add_child(orb)
	var mesh := MeshInstance3D.new()
	mesh.mesh = main.world.parts_of("charm")[0][0]
	mesh.scale = Vector3.ONE * 1.5
	orb.add_child(mesh)
	var trail := Fx.trail(orb, "light", .16)
	orb.global_position = hand + _axis * .4
	var to := n.global_position + Vector3.UP * (n.height + .35)
	var from := orb.global_position
	_on(foe, .6)
	var tw := create_tween()
	tw.tween_method(func(t: float):
		orb.global_position = from.lerp(to, t) + Vector3.UP * sin(t * PI) * 1.6
		mesh.rotation = Vector3(t * 14, t * 9, 0), 0.0, 1.0, .6)
	await tw.finished
	trail.emitting = false
	mesh.rotation = Vector3.ZERO
	Sound.play("charm_hit")
	Fx.ring(self, to, color, 4, .5, false)
	Fx.burst(self, to, [color.to_html(false), "ffffff"], 40, {"speed": 5.0, "kind": "spark"})
	await wait(.25)
	Sound.play("charm_pull")
	n.dissolve(0, 1, .75, color)
	for i in 10: Fx.burst(self, n.global_position + Vector3(randf_range(-1, 1) * n.radius, randf() * n.height, randf_range(-1, 1) * n.radius), [color.to_html(false), "ffffff"], 5, {"dir": Vector3.UP, "spread": 30.0, "speed": 3.0, "gravity": 3.0, "kind": "spark"})
	await wait(.8)
	var ground := n.global_position + Vector3.UP * (.32 - n.hover)
	var drop := create_tween()
	drop.tween_property(orb, "global_position", ground, .4).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	shot(ground - _axis * 2.4 + _side * .7 + Vector3.UP * .55, ground, .5, 40)
	await wait(.6)
	var chance := Rules.capture_chance(foe, id)
	var caught := rng.randf() < chance
	var shakes := 3 if caught else (mini(2, int(rng.randf() / maxf(1 - chance, .1) * 3)))
	for i in shakes:
		Sound.play("charm_shake", 1, 1 + i * .12)
		Fx.ring(self, ground, color, 2.2, .6)
		var sh := create_tween()
		for a in [.5, -.42, .26, 0.0]: sh.tween_property(mesh, "rotation:z", a, .1)
		await wait(.85)
	if caught:
		Sound.play("charm_ok")
		Fx.light(self, ground + Vector3.UP * .5, color, 9, 1.0)
		Fx.burst(self, ground, [color.to_html(false), "fff4cc"], 90, {"speed": 5.5, "kind": "spark", "life": 1.2, "gravity": -2.0})
		await say("%s chose to come with you!" % Rules.name_of(foe.c), 1.5)
		orb.queue_free()
		return true
	orb.queue_free()
	Sound.play("charm_fail")
	Fx.burst(self, ground, [color.to_html(false), "ffffff"], 40, {"speed": 6.0, "kind": "spark"})
	n.dissolve(1, 0, .35, color)
	n.once("hit")
	n.cry()
	_on(foe, .3)
	await say(["It shook off the chime at once.", "It hesitated, then broke free.", "So close! It almost stayed."][shakes], 1.1)
	return false


func _finish(end: String) -> void:
	var names := []
	match end:
		"won", "caught":
			Sound.music("victory", .3)
			if me.c.hp > 0: me.node.once("victory", true)
			_on(me, .8)
			var xp := Rules.xp_reward(foe.c)
			var gold := 6 + int(foe.c.level) * 3
			if end == "won":
				Game.coins += gold
				await say("You earn %d coins." % gold, .9)
			for c in Game.party:
				if c.hp <= 0: continue
				var got := xp if c == me.c else int(xp * .5)
				var r := Rules.gain_xp(c, got)
				c.bond = mini(c.bond + 2, 100)
				main.ui.battle_refresh()
				if c == me.c: await say("%s gains %d experience." % [Rules.name_of(c), got], .9)
				if r.levels > 0:
					Sound.play("levelup")
					if c == me.c:
						Fx.burst(self, me.node.global_position, ["f0b94a", "fff4cc"], 90, {"dir": Vector3.UP, "spread": 22.0, "speed": 6.0, "gravity": -1.0, "life": 1.2, "kind": "spark", "radius": me.node.radius})
						Fx.ring(self, me.node.global_position + Vector3.UP * .1, Color("f0b94a"), 5, .7)
					await say("%s reached level %d!" % [Rules.name_of(c), c.level], 1.2)
				for m in r.learned: await say("%s learned %s!" % [Rules.name_of(c), Rules.moves[m].name], 1.1)
			for c in Game.party:
				if c.hp > 0 and Rules.can_evolve(c): await _evolve(c)
			if end == "caught":
				var kept: Dictionary = foe.c.duplicate(true)
				kept.status = ""
				var fits := Game.add_creature(kept)
				await main.ui.show_catch(kept, fits)
				Game.event("catch_any")
				Game.event("befriend_" + str(kept.sp))
		"fled": await say("You slip away.", .7)
		"lost": await say("Your companions are worn out. You carry them home.", 1.6)
	for c in Game.party:
		if c.status == "lull": c.status = ""  # nobody sleeps through the walk
	main.ui.battle_close()


func _evolve(c: Dictionary) -> void:
	var was := Rules.name_of(c)
	if c != me.c or me.node.sp != c.sp: _send(c)
	var n: Creature = me.node
	_on(me, .8)
	Sound.music("", .5)
	await say("Something is happening to %s…" % was, 1.4)
	Sound.play("evolve")
	var tw := create_tween()
	tw.tween_method(func(a: float): n.param("flash", Color(1, .9, .6, a)), 0.0, 1.0, 1.4)
	for i in 5:
		Fx.ring(self, n.global_position + Vector3.UP * .1, Color("f0b94a"), 4 + i, .8)
		Fx.burst(self, n.centre(), ["f0b94a", "ffffff"], 40, {"speed": 3.0 + i, "kind": "spark", "life": 1.0})
		await wait(.34)
	Rules.evolve(c)
	Game.see(c.sp)
	Game.dex[c.sp].caught += 1
	n.queue_free()
	me = Rules.battler(c)
	me.node = Creature.create(c.sp, c.variant)
	add_child(me.node)
	_stand(me.node, _spot(me, -1), _axis)
	me.node.flash(Color(1, .9, .6), 1.4)
	Fx.light(self, me.node.centre(), Color("ffd070"), 16, 1.5, 16)
	_shake = .7
	me.node.once("cast")
	me.node.cry(true)
	_on(me, .7, -1.0)
	main.ui.battle_refresh()
	Sound.music("victory", .2)
	await say("%s became %s!" % [was, Rules.species[c.sp].name], 2.4)
