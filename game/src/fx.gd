class_name Fx
## Particle recipes and battle effects, all built in code from soft procedural sprites.

const TINT := {"nature": ["8fd64a", "eaffb0"], "fire": ["ff6a1c", "ffe27a"], "water": ["2f9fe8", "c8f6ff"], "earth": ["b98647", "f0d8a8"], "wind": ["9fe8d6", "ffffff"], "arcane": ["c860e8", "ffd0ff"], "light": ["ffe28a", "ffffff"], "ice": ["8fdcff", "ffffff"], "lightning": ["ffe04a", "ffffff"], "shadow": ["6a4aa8", "c8a8ff"]}
static var _tex: Dictionary = {}


static func sprite(kind: String) -> ImageTexture:
	if _tex.has(kind): return _tex[kind]
	var s := 64
	var im := Image.create(s, s, true, Image.FORMAT_RGBA8)
	for y in s:
		for x in s:
			var p := Vector2(x + .5, y + .5) / s * 2.0 - Vector2.ONE
			var r := p.length()
			var a := 0.0
			match kind:
				"soft": a = pow(clampf(1 - r, 0, 1), 1.6)
				"spark": a = clampf(1 - r, 0, 1) * .4 + clampf(.10 / (absf(p.x * p.y) * 12 + .06) - .25, 0, 1) * clampf(1 - r, 0, 1)
				"ring": a = smoothstep(.62, .82, r) * smoothstep(1.0, .88, r)
				"leaf": a = 1.0 if absf(p.y) < (1 - p.x * p.x) * .42 else 0.0
				"puff": a = clampf(1.15 - r - .18 * sin(atan2(p.y, p.x) * 5), 0, 1); a = smoothstep(0, .35, a)
				"drop": a = smoothstep(.16, .0, absf(p.x)) * smoothstep(1, .2, absf(p.y))
			im.set_pixel(x, y, Color(1, 1, 1, a))
	im.generate_mipmaps()
	_tex[kind] = ImageTexture.create_from_image(im)
	return _tex[kind]


static func quad(kind: String, size: float, glow: float, add := true, stretch := 1.0) -> QuadMesh:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if add else BaseMaterial3D.BLEND_MODE_MIX
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.billboard_keep_scale = true
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = sprite(kind)
	m.albedo_color = Color(glow, glow, glow)
	m.disable_receive_shadows = true
	var q := QuadMesh.new()
	q.size = Vector2(size, size * stretch)
	q.material = m
	return q


static func ramp(colors: Array, stops: Array) -> GradientTexture1D:
	var g := Gradient.new()
	g.colors = PackedColorArray(colors)
	g.offsets = PackedFloat32Array(stops)
	var t := GradientTexture1D.new()
	t.gradient = g
	return t


static func curve(points: Array) -> CurveTexture:
	var c := Curve.new()
	for p in points: c.add_point(p)
	var t := CurveTexture.new()
	t.curve = c
	return t


static func emitter(parent: Node, n: int, life: float, mesh: Mesh) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = life
	p.draw_pass_1 = mesh
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ParticleProcessMaterial.new()
	m.gravity = Vector3.ZERO
	p.process_material = m
	parent.add_child(p)
	return p


static func ambient(parent: Node, n: int, life: float, box: Vector3, size: float, col: Color, drift: Vector3, glow: float) -> GPUParticles3D:
	var p := emitter(parent, n, life, quad("soft", size * 2.4, glow))
	p.visibility_aabb = AABB(-box * 1.5, box * 3)
	var m: ParticleProcessMaterial = p.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = box
	m.direction = drift.normalized()
	m.initial_velocity_min = drift.length() * .5
	m.initial_velocity_max = drift.length() * 1.5
	m.turbulence_enabled = true
	m.turbulence_noise_strength = .5
	m.turbulence_influence_min = .04
	m.turbulence_influence_max = .10
	m.scale_min = .5
	m.scale_max = 1.3
	m.color_ramp = ramp([Color(col, 0), col, Color(col, .3), col, Color(col, 0)], [0, .2, .5, .75, 1])
	return p


static func leaves(parent: Node) -> GPUParticles3D:
	var q := quad("leaf", .13, 1.0, false)
	(q.material as StandardMaterial3D).billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED
	(q.material as StandardMaterial3D).cull_mode = BaseMaterial3D.CULL_DISABLED
	var p := emitter(parent, 46, 9, q)
	p.visibility_aabb = AABB(Vector3(-30, -16, -30), Vector3(60, 30, 60))
	var m: ParticleProcessMaterial = p.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(24, 2, 24)
	m.gravity = Vector3(.25, -.28, .12)
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 1.6
	m.angle_max = 360
	m.particle_flag_rotate_y = true
	m.angular_velocity_max = 160
	m.color_initial_ramp = ramp([Color("9ec43a"), Color("e8b53a"), Color("6fa030")], [0, .5, 1])
	return p


static func rain(parent: Node) -> GPUParticles3D:
	var p := emitter(parent, 2600, .9, quad("drop", .055, 1.1, false, 16))
	(p.draw_pass_1 as QuadMesh).material.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	p.visibility_aabb = AABB(Vector3(-20, -20, -20), Vector3(40, 40, 40))
	var m: ParticleProcessMaterial = p.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(17, 2, 17)
	m.direction = Vector3(.08, -1, 0)
	m.spread = 1
	m.initial_velocity_min = 17
	m.initial_velocity_max = 21
	m.color = Color(.8, .9, 1, .62)
	return p


static func fire(parent: Node, at: Vector3) -> void:
	var p := emitter(parent, 36, .8, quad("puff", .5, 1.0))
	p.position = at
	var m: ParticleProcessMaterial = p.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = .2
	m.direction = Vector3.UP
	m.spread = 12
	m.initial_velocity_min = .9
	m.initial_velocity_max = 1.7
	m.scale_curve = curve([Vector2(0, .5), Vector2(.3, 1), Vector2(1, 0)])
	m.color_ramp = ramp([Color("fff0a0"), Color("ff8a2a"), Color("c02a1000")], [0, .4, 1])


static func mist(parent: Node, at: Vector3) -> void:
	var p := emitter(parent, 46, 4, quad("puff", 5, .7, false))
	p.position = at
	p.visibility_aabb = AABB(Vector3(-20, -4, -20), Vector3(40, 24, 40))
	var m: ParticleProcessMaterial = p.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(7, .4, 2)
	m.direction = Vector3(0, 1, .7)
	m.spread = 35
	m.initial_velocity_min = .6
	m.initial_velocity_max = 2.0
	m.scale_curve = curve([Vector2(0, .4), Vector2(1, 1.4)])
	m.color_ramp = ramp([Color(.9, .97, 1, 0), Color(.9, .97, 1, .22), Color(.9, .97, 1, 0)], [0, .25, 1])


## One-shot burst that frees itself. opt: speed, size, life, gravity, spread, dir, kind, glow, radius
static func burst(parent: Node, at: Vector3, colors: Array, n := 30, opt := {}) -> void:
	var life: float = opt.get("life", .7)
	var p := emitter(parent, n, life, quad(opt.get("kind", "soft"), opt.get("size", .22), opt.get("glow", 1.5), opt.get("add", opt.get("kind", "soft") == "spark")))
	p.global_position = at
	p.one_shot = true
	p.explosiveness = opt.get("explode", .95)
	var m: ParticleProcessMaterial = p.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = opt.get("radius", .15)
	m.direction = opt.get("dir", Vector3.UP)
	m.spread = opt.get("spread", 180.0)
	m.initial_velocity_min = opt.get("speed", 4.0) * .35
	m.initial_velocity_max = opt.get("speed", 4.0)
	m.damping_min = opt.get("damp", 2.0)
	m.damping_max = opt.get("damp", 2.0) * 1.5
	m.gravity = Vector3(0, opt.get("gravity", -3.0), 0)
	m.angle_max = 360
	m.angular_velocity_max = 220
	m.scale_min = .5
	m.scale_max = 1.4
	m.scale_curve = curve([Vector2(0, .7), Vector2(.2, 1), Vector2(1, 0)])
	var a := Color(colors[0])
	m.color_ramp = ramp([Color(colors[1]), a, Color(a, 0)], [0, .3, 1])
	p.emitting = true
	p.get_tree().create_timer(life * 2 + .3).timeout.connect(p.queue_free)


static func ring(parent: Node, at: Vector3, color: Color, size: float, time := .5, flat := true) -> void:
	var m := MeshInstance3D.new()
	var q := quad("ring", 1, 1, false)
	q.material.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED if flat else BaseMaterial3D.BILLBOARD_ENABLED
	q.material.cull_mode = BaseMaterial3D.CULL_DISABLED
	q.material.albedo_color = Color(color * 1.5, .85)
	m.mesh = q
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(m)
	m.global_position = at
	if flat: m.rotation.x = -PI / 2
	m.scale = Vector3.ONE * .2
	var t := m.create_tween().set_parallel()
	t.tween_property(m, "scale", Vector3.ONE * size, time).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	t.tween_property(q.material, "albedo_color", Color(color, 0), time)
	t.chain().tween_callback(m.queue_free)


static func light(parent: Node, at: Vector3, color: Color, energy := 6.0, time := .5, reach := 8.0) -> void:
	var l := OmniLight3D.new()
	l.light_color = color
	l.omni_range = reach
	l.light_energy = energy
	parent.add_child(l)
	l.global_position = at
	var t := l.create_tween()
	t.tween_property(l, "light_energy", 0.0, time)
	t.tween_callback(l.queue_free)


## Trail of particles that rides a moving node.
static func trail(node: Node3D, type: String, size := .3) -> GPUParticles3D:
	var p := emitter(node, 60, .5, quad("soft", size * 1.7, 1.35, type == "light"))
	p.local_coords = false
	var m: ParticleProcessMaterial = p.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = size * .4
	m.spread = 180
	m.initial_velocity_max = .6
	m.scale_curve = curve([Vector2(0, 1), Vector2(1, 0)])
	var a := Color(TINT[type][0])
	m.color_ramp = ramp([Color(TINT[type][1]).lerp(a, .5), a, Color(a, 0)], [0, .3, 1])
	return p


## Plays a move's visuals. Returns seconds until the blow should land.
static func cast(parent: Node3D, move: Dictionary, a: Creature, b: Creature) -> float:
	var c: Array = TINT[move.type]
	var from := a.centre() + (b.global_position - a.global_position).normalized() * a.radius
	var to := b.centre()
	var foot := b.global_position + Vector3.UP * .1
	match move.fx:
		"bolt":
			for i in 5:
				var orb := Node3D.new()
				parent.add_child(orb)
				orb.global_position = from
				trail(orb, move.type, .26)
				var side := (to - from).cross(Vector3.UP).normalized() * randf_range(-1.1, 1.1) + Vector3.UP * randf_range(.1, 1.0)
				var tw := orb.create_tween()
				tw.tween_interval(i * .05)
				tw.tween_method(func(t: float): orb.global_position = from.lerp(to, t) + side * sin(t * PI), 0.0, 1.0, .34).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
				tw.tween_interval(.5)
				tw.tween_callback(orb.queue_free)
			return .36
		"beam":
			var beam := MeshInstance3D.new()
			var cyl := CylinderMesh.new()
			cyl.top_radius = .5
			cyl.bottom_radius = .28
			cyl.height = 1
			var mat := StandardMaterial3D.new()
			mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.albedo_color = Color(c[0]) * 1.5
			mat.rim_enabled = true
			cyl.material = mat
			beam.mesh = cyl
			parent.add_child(beam)
			beam.look_at_from_position(from.lerp(to, .5), to, Vector3.UP)
			beam.rotate_object_local(Vector3.RIGHT, -PI / 2)
			beam.scale = Vector3(.1, from.distance_to(to), .1)
			var tw := beam.create_tween()
			tw.tween_property(beam, "scale:x", 1.0, .10)
			tw.parallel().tween_property(beam, "scale:z", 1.0, .10)
			for i in 6: tw.tween_property(beam, "scale:x", 1.25 if i % 2 else .85, .06)
			tw.tween_property(mat, "albedo_color", Color(0, 0, 0, 0), .18)
			tw.tween_callback(beam.queue_free)
			for i in 9: burst(parent, from.lerp(to, i / 8.0), c, 14, {"speed": 2.5, "size": .4, "life": .6, "gravity": .6})
			light(parent, from.lerp(to, .5), Color(c[0]), 12, .7, 14)
			return .14
		"erupt":
			for i in 7:
				var p := foot + Vector3(cos(i * 2.4), 0, sin(i * 2.4)) * b.radius * .5 * sqrt(i)
				parent.get_tree().create_timer(i * .05).timeout.connect(func():
					burst(parent, p, c, 26, {"dir": Vector3.UP, "spread": 16.0, "speed": 8.5, "size": .42, "life": .8, "gravity": -9.0, "kind": "leaf" if move.type == "nature" else "puff"})
					burst(parent, p, ["6b4f38", "a08060"], 8, {"spread": 40.0, "speed": 5.0, "size": .35, "add": false, "glow": 1.0, "gravity": -12.0, "kind": "puff"}))
			ring(parent, foot, Color(c[0]), 6, .7)
			light(parent, to, Color(c[0]), 10, .8, 12)
			return .22
		"pulse":
			for i in 3: parent.get_tree().create_timer(i * .12).timeout.connect(func(): ring(parent, a.global_position + Vector3.UP * .3 * (i + 1), Color(c[0]), 13, .6))
			burst(parent, from, c, 50, {"speed": 8.0, "size": .2, "kind": "spark"})
			return .34
		"cloud":
			for i in 5: burst(parent, to + Vector3(randf_range(-.6, .6), randf_range(-.3, .6), randf_range(-.6, .6)), c, 12, {"speed": .9, "size": 1.1, "life": 1.5, "gravity": .3, "kind": "puff", "glow": 1.0, "explode": .4})
			return .5
		"drain":
			for i in 8:
				var orb := Node3D.new()
				parent.add_child(orb)
				orb.global_position = to
				trail(orb, move.type, .18)
				var off := Vector3(randf_range(-1, 1), randf_range(.2, 1.4), randf_range(-1, 1))
				var tw := orb.create_tween()
				tw.tween_interval(.15 + i * .05)
				tw.tween_method(func(t: float): orb.global_position = to.lerp(a.centre(), t) + off * sin(t * PI), 0.0, 1.0, .5)
				tw.tween_interval(.5)
				tw.tween_callback(orb.queue_free)
			burst(parent, to, c, 24, {"speed": 3.0})
			return .12
		"aura":
			ring(parent, a.global_position + Vector3.UP * .1, Color(c[0]), a.radius * 5, .8)
			burst(parent, a.global_position + Vector3.UP * .2, c, 60, {"dir": Vector3.UP, "spread": 25.0, "speed": 3.5, "gravity": 1.0, "life": 1.1, "radius": a.radius, "size": .2, "explode": .5, "kind": "spark"})
			return .4
	burst(parent, to, c, 34, {"speed": 6.0, "size": .3, "kind": "spark"})  # slam
	ring(parent, to, Color(c[1]), 3.2, .32, false)
	return 0.0
