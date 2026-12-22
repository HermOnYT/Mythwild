class_name World
extends Node3D
## The Willowmere valley: terrain, props, water, sky, weather and ambience. Layout data comes from art/scripts/terrain.py.

const N := 513
const HALF := 256.0
const DAY_SECONDS := 1200.0
## name -> [view distance, collider, sway]. Colliders: cyl radius | "mesh" | "hull" | null
const PROPS := {
	"oak_a": [420, .48, 0], "oak_b": [420, .48, 0], "tall_a": [420, .42, 0], "tall_b": [420, .42, 0], "birch": [380, .2, 0], "mushtree_a": [420, .5, 0], "mushtree_b": [420, .65, 0], "mushtree_c": [300, .3, 0],
	"cliff_a": [520, "hull", 0], "cliff_b": [520, "hull", 0], "spire": [520, "hull", 0], "rock_a": [240, "hull", 0], "rock_b": [240, "hull", 0], "rock_c": [240, "hull", 0], "crystal_a": [300, "hull", 0], "crystal_b": [300, "hull", 0],
	"bush": [150, null, .10], "bush_low": [120, null, .1], "berrybush": [150, null, .1], "log": [140, "hull", 0], "fern": [75, null, .22], "bigleaf": [90, null, .25], "daisy": [65, null, .5], "poppy": [95, null, .22], "bluebell": [65, null, .5], "plume": [95, null, .16], "shroom": [60, null, 0], "glowcap": [100, null, 0], "lilypad": [90, null, 0]}
const LEAF := {"oak": ["1b4a17", "4d8f22", "b4d63c"], "tall": ["0f4526", "2f8a35", "9ed443"], "birch": ["8a4a10", "d8901c", "ffd447"], "bush": ["1f5a1a", "5aa526", "c4e044"], "berrybush": ["174a24", "3a8a34", "92c84a"]}
## hour: sky top, horizon, cloud, cloud shade, light colour, light energy, ambient energy, fog
const SKY := [
	[0.0, "0a1438", "1d3560", "2c3d63", "16213f", "8fb0ff", .85, 1.35, "1a2f52"], [4.8, "0f1d48", "33507a", "3a4a72", "1c2848", "8fb0ff", .75, 1.3, "28446a"], [6.2, "2c5aa0", "ffb27a", "ffd0b0", "9a7898", "ffa860", 1.0, .75, "c89a90"], [8.0, "2470c8", "a8dcea", "fff6ea", "9ab4d0", "ffe6bc", 1.75, .95, "9ccbdc"],
	[13.0, "1a68cc", "a4e0f0", "ffffff", "9fbcd8", "fff2d8", 1.95, 1.0, "9cd0e2"], [17.0, "2a66b8", "ffd9a0", "fff0d8", "b098a8", "ffd08c", 1.7, .92, "d2b89a"], [19.0, "35488c", "f7a474", "ffc4a0", "7a5a88", "ffb27c", 1.0, .95, "a8848c"], [20.2, "152050", "54507e", "4a4a78", "242c50", "8fa8ff", .7, 1.3, "3c426a"], [24.0, "0a1438", "1d3560", "2c3d63", "16213f", "8fb0ff", .85, 1.35, "1a2f52"]]

var heights: PackedFloat32Array
var info: Dictionary
var props: Dictionary = {}       ## name -> Array[Transform3D]
var night := 0.0
var rain := 0.0
var weather := "clear"
var focus := Vector3.ZERO        ## what the grass, particles and spawner follow
var sun: DirectionalLight3D
var env: Environment
var _sky: ShaderMaterial
var _grass: Array[ShaderMaterial] = []
var _grass_nodes: Array[MultiMeshInstance3D] = []
var _ground: ShaderMaterial
var _lamps: Array[OmniLight3D] = []
var _fx: Dictionary = {}
var _weather_left := 150.0
var _biome: Image
var _wind := 0.0
var _noise: Texture2D = load("res://assets/terrain/noise.png")


func build() -> void:
	heights = FileAccess.get_file_as_bytes("res://assets/terrain/height.bin").to_float32_array()
	info = JSON.parse_string(FileAccess.get_file_as_string("res://assets/terrain/world.json"))
	_biome = (load("res://assets/terrain/biome.png") as Texture2D).get_image()
	if _biome.is_compressed(): _biome.decompress()
	_terrain()
	_water()
	_atmosphere()
	_place_props()
	_grass_field()
	_particles()
	quality()
	weather_now("clear")
	_process(0)


func height(x: float, z: float) -> float:
	var u := clampf(x + HALF, 0, N - 1.001)
	var v := clampf(z + HALF, 0, N - 1.001)
	var i := int(u)
	var j := int(v)
	var a := j * N + i
	return lerpf(lerpf(heights[a], heights[a + 1], u - i), lerpf(heights[a + N], heights[a + N + 1], u - i), v - j)


func normal(x: float, z: float) -> Vector3:
	return Vector3(height(x - 1, z) - height(x + 1, z), 2, height(x, z - 1) - height(x, z + 1)).normalized()


func on_ground(p: Vector3) -> Vector3:
	return Vector3(p.x, height(p.x, p.z), p.z)


## True where a walking creature or person can stand.
func walkable(p: Vector3) -> bool:
	return height(p.x, p.z) > .15 and normal(p.x, p.z).y > .72 and maxf(absf(p.x), absf(p.z)) < 214


func region(p: Vector3) -> String:
	var best := "vale"
	var top := 1.0
	for r in Rules.spawns:
		var s: Dictionary = Rules.spawns[r]
		var k: float = Vector2(p.x - s.at[0], p.z - s.at[1]).length() / s.r
		if k < top and r != "vale":
			top = k
			best = r
	return best


func _ground_params(m: ShaderMaterial) -> void:
	for t in ["splat", "biome", "noise"]: m.set_shader_parameter(t + "_map", load("res://assets/terrain/%s.png" % t))
	m.set_shader_parameter("height_map", _ground.get_shader_parameter("height_map"))


func _mat(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % shader)
	m.set_shader_parameter("noise_map", _noise)
	return m


func _terrain() -> void:
	_ground = _mat("terrain")
	_ground.set_shader_parameter("height_map", ImageTexture.create_from_image(Image.create_from_data(N, N, false, Image.FORMAT_RF, heights.to_byte_array())))
	_ground_params(_ground)
	var tile := PlaneMesh.new()
	tile.size = Vector2(64, 64)
	tile.subdivide_width = 63
	tile.subdivide_depth = 63
	tile.material = _ground
	for i in 8:
		for j in 8:
			var m := MeshInstance3D.new()
			m.mesh = tile
			m.position = Vector3(i * 64 - 224, 0, j * 64 - 224)
			m.custom_aabb = AABB(Vector3(-32, -8, -32), Vector3(64, 100, 64))
			add_child(m)
	var shape := HeightMapShape3D.new()
	shape.map_width = N
	shape.map_depth = N
	shape.map_data = heights
	_body().add_child(_shape(shape, Transform3D()))
	var far := MeshInstance3D.new()
	var fm := PlaneMesh.new()
	fm.size = Vector2(3600, 3600)
	fm.subdivide_width = 299
	fm.subdivide_depth = 299
	fm.material = _mat("far")
	far.mesh = fm
	far.custom_aabb = AABB(Vector3(-1800, -40, -1800), Vector3(3600, 500, 3600))
	far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(far)


func _body() -> StaticBody3D:
	var b := StaticBody3D.new()
	add_child(b)
	return b


func _shape(s: Shape3D, t: Transform3D) -> CollisionShape3D:
	var c := CollisionShape3D.new()
	c.shape = s
	c.transform = t
	return c


func _water() -> void:
	var m := _mat("water")
	_ground_params(m)
	var w := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(500, 500)
	p.subdivide_width = 99
	p.subdivide_depth = 99
	p.material = m
	w.mesh = p
	w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(w)
	# waterfall: a curved sheet hung from the cliff lip
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var at: Array = info.river[0]
	for i in 25:
		var v := i / 24.0
		for j in 13:
			var u := j / 12.0
			st.set_uv(Vector2(u, v))
			var x: float = at[0] + (u - .5) * lerpf(9, 15, v)
			var z: float = at[1] - lerpf(26, 5.5, v)
			st.add_vertex(Vector3(x, maxf(height(x, z), -.5) + .8 + 2.2 * sin(v * PI) + .4 * sin(u * 9), z + 2.0 * sin(v * PI)))
	for i in 24:
		for j in 12:
			var a := i * 13 + j
			for k in [a, a + 13, a + 1, a + 1, a + 13, a + 14]: st.add_index(k)
	st.generate_normals()
	st.set_material(_mat("fall"))
	var f := MeshInstance3D.new()
	f.mesh = st.commit()
	add_child(f)


func _atmosphere() -> void:
	env = Environment.new()
	_sky = _mat("sky")
	var sky := Sky.new()
	sky.sky_material = _sky
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = .75
	env.ambient_light_color = Color("8fb0c8")
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.0
	env.tonemap_white = 5.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.14
	env.adjustment_contrast = 1.04
	env.glow_enabled = true
	env.glow_intensity = .35
	env.glow_bloom = .06
	env.glow_hdr_threshold = 1.15
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_aerial_perspective = .35
	env.fog_sky_affect = 0.0
	env.fog_sun_scatter = .12
	env.ssao_radius = 1.6
	env.ssao_intensity = 2.2
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.light_angular_distance = .6
	sun.shadow_blur = 1.3
	sun.directional_shadow_blend_splits = true
	sun.shadow_normal_bias = 1.4
	add_child(sun)


## Loads a prop's meshes with the project materials applied: [[Mesh, Transform3D], ...]
func parts_of(name: String) -> Array:
	var out := []
	var scene: Node3D = load("res://assets/env/%s.glb" % name).instantiate()
	for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for i in m.mesh.get_surface_count():
			var mat: ShaderMaterial
			if m.mesh.surface_get_material(i).resource_name == "leaf":
				mat = _mat("leaf")
				var key := name.get_slice("_", 0)
				mat.set_shader_parameter("leaf_tex", load("res://assets/env/leaf_%s.png" % ("round" if key in ["birch", "tall"] else "broad")))
				for k in 3: mat.set_shader_parameter(["dark", "mid", "lit"][k], Color(LEAF[key][k]))
			else:
				mat = _mat("prop")
				mat.set_shader_parameter("sway", PROPS[name][2] if PROPS.has(name) else 0.0)
				if name in ["lantern", "cottage"]: mat.set_shader_parameter("night_glow", 6.0)
				if name.begins_with("mushtree"): mat.set_shader_parameter("night_glow", .7)
				if name == "glowcap": mat.set_shader_parameter("glow", .35); mat.set_shader_parameter("night_glow", .7)
			m.mesh.surface_set_material(i, mat)
		out.append([m.mesh, m.transform])
	scene.free()
	return out


func _place_props() -> void:
	var raw := FileAccess.get_file_as_bytes("res://assets/terrain/props.bin").to_float32_array()
	var solid := _body()
	for name: String in info.props:
		var list: Array[Transform3D] = []
		for i in int(info.props[name][1]):
			var o := (int(info.props[name][0]) + i) * 5
			list.append(Transform3D(Basis(Vector3.UP, raw[o + 3]).scaled(Vector3.ONE * raw[o + 4]), Vector3(raw[o], raw[o + 1], raw[o + 2])))
		props[name] = list
		_spread(name, list, PROPS[name][0] if PROPS.has(name) else 460)
		_collide(solid, name, list)
	var b: Array = info.bridge
	var bt: Array[Transform3D] = [Transform3D(Basis(Vector3.UP, deg_to_rad(b[2])).scaled(Vector3(1.7, 1.35, 2.0)), Vector3(b[0], 1.15, b[1]))]
	_spread("bridge", bt, 460)
	_collide(solid, "bridge", bt)
	for t: Transform3D in props.lantern:
		var l := OmniLight3D.new()
		l.position = t * Vector3(.58, 2.0, 0)
		l.light_color = Color("ffb858")
		l.omni_range = 11
		l.distance_fade_enabled = true
		l.distance_fade_begin = 70
		add_child(l)
		_lamps.append(l)
	var fire := OmniLight3D.new()
	fire.position = props.campfire[0].origin + Vector3.UP * .9
	fire.light_color = Color("ff8a3c")
	fire.omni_range = 9
	fire.light_energy = 2
	add_child(fire)
	Fx.fire(self, props.campfire[0].origin + Vector3.UP * .2)


## Splits instances into chunks so culling and distance fading work per area.
func _spread(name: String, list: Array[Transform3D], dist: float) -> void:
	var cell := 32.0 if dist < 110 else 86.0
	var chunks := {}
	for t in list:
		var k := Vector2i(floori(t.origin.x / cell), floori(t.origin.z / cell))
		if not chunks.has(k): chunks[k] = []
		chunks[k].append(t)
	for part in parts_of(name):
		for k in chunks:
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = part[0]
			mm.instance_count = chunks[k].size()
			var c := Vector3(k.x + .5, 0, k.y + .5) * cell
			for i in chunks[k].size():
				var t: Transform3D = chunks[k][i] * part[1]
				mm.set_instance_transform(i, Transform3D(t.basis, t.origin - c))
			var n := MultiMeshInstance3D.new()
			n.multimesh = mm
			n.position = c
			if dist < 300:
				n.visibility_range_end = dist
				n.visibility_range_end_margin = dist * .15
				n.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
			if dist < 100: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(n)


func _collide(body: StaticBody3D, name: String, list: Array[Transform3D]) -> void:
	var kind: Variant = PROPS[name][1] if PROPS.has(name) else ("mesh" if name not in ["campfire", "fence"] else "hull")
	if kind == null: return
	if kind is float:
		for t in list:
			var s := CylinderShape3D.new()
			s.radius = kind * t.basis.x.length()
			s.height = 6
			body.add_child(_shape(s, Transform3D(Basis(), t.origin + Vector3.UP * 2.5)))
		return
	for part in parts_of(name):
		var hull: PackedVector3Array = part[0].create_convex_shape(true, true).points if kind == "hull" else part[0].get_faces()
		for t in list:  # physics shapes must not be scaled, so bake the transform into the points
			var s: Shape3D = ConvexPolygonShape3D.new() if kind == "hull" else ConcavePolygonShape3D.new()
			if kind == "hull": s.points = Transform3D(t.basis, Vector3.ZERO) * hull
			else: s.set_faces(Transform3D(t.basis, Vector3.ZERO) * hull)
			body.add_child(_shape(s, Transform3D(Basis(), t.origin)))


func _grass_field() -> void:
	var mesh: Mesh = parts_of("grass")[0][0]
	for ring in [[56.0, 1.0, 0.0, 52000], [170.0, 1.25, 26.0, 60000]]:
		var m := _mat("grass")
		_ground_params(m)
		m.set_shader_parameter("size", ring[0])
		m.set_shader_parameter("tall", ring[1])
		m.set_shader_parameter("near_fade", ring[2])
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mesh
		mm.instance_count = ring[3]
		var side := ceili(sqrt(ring[3]))
		var rng := RandomNumberGenerator.new()
		rng.seed = 3
		var buf := PackedFloat32Array()
		buf.resize(ring[3] * 12)
		var fat: float = 1.0 if ring[2] == 0 else 2.4
		var order := range(int(ring[3]))
		order.shuffle()  # so lowering visible_instance_count thins evenly
		for i: int in int(ring[3]):
			var k: int = order[i]
			var a := rng.randf() * TAU
			var w := rng.randf_range(.8, 1.25) * fat
			var o := i * 12
			buf[o] = cos(a) * w; buf[o + 2] = sin(a) * w; buf[o + 3] = (k % side + rng.randf()) / side * ring[0]
			buf[o + 5] = w / fat * (1.0 if fat == 1.0 else 1.15)
			buf[o + 8] = -sin(a) * w; buf[o + 10] = cos(a) * w; buf[o + 11] = (k / side + rng.randf()) / side * ring[0]
		mm.buffer = buf
		var n := MultiMeshInstance3D.new()
		n.multimesh = mm
		n.material_override = m
		n.custom_aabb = AABB(Vector3(-HALF, -5, -HALF), Vector3(512, 120, 512))
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(n)
		_grass.append(m)
		_grass_nodes.append(n)


func _particles() -> void:
	_fx.pollen = Fx.ambient(self, 150, 7.0, Vector3(22, 5, 22), .035, Color(1, .95, .6, .9), Vector3(.35, .08, .2), 2.0)
	_fx.fireflies = Fx.ambient(self, 110, 6.0, Vector3(24, 3, 24), .07, Color(.75, 1, .35), Vector3(0, .1, 0), 6.0)
	_fx.spores = Fx.ambient(self, 220, 9.0, Vector3(26, 6, 26), .06, Color(.4, 1, .9), Vector3(.1, .22, 0), 4.0)
	_fx.leaves = Fx.leaves(self)
	_fx.rain = Fx.rain(self)
	var at: Array = info.river[0]
	Fx.mist(self, Vector3(at[0], .8, at[1] - 4))


func quality() -> void:
	var q: int = Game.settings.quality
	env.ssao_enabled = q > 0
	env.ssil_enabled = q > 2
	env.volumetric_fog_enabled = q > 1
	env.volumetric_fog_density = .006
	env.volumetric_fog_length = 90
	env.volumetric_fog_anisotropy = .55
	env.volumetric_fog_sky_affect = 0.0
	env.volumetric_fog_ambient_inject = .1
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if q > 0 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = [70, 120, 170, 220][q]
	RenderingServer.directional_shadow_atlas_set_size([2048, 4096, 4096, 8192][q], true)
	for i in 2:
		var mm := _grass_nodes[i].multimesh
		mm.visible_instance_count = int(mm.instance_count * [.25, .55, 1.0, 1.0][q])
	var vp := get_viewport()
	vp.msaa_3d = Viewport.MSAA_DISABLED if q < 2 else (Viewport.MSAA_2X if q == 2 else Viewport.MSAA_4X)
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if q < 2 else Viewport.SCREEN_SPACE_AA_DISABLED
	vp.scaling_3d_scale = .75 if q == 0 else 1.0
	vp.mesh_lod_threshold = [4.0, 2.0, 1.0, .7][q]


func weather_now(w: String) -> void:
	weather = w
	_weather_left = randf_range(160, 320) if w == "clear" else randf_range(70, 130)


func _process(delta: float) -> void:
	if heights.is_empty(): return
	Game.clock = fmod(Game.clock + delta * 24.0 / DAY_SECONDS, 24.0)
	_weather_left -= delta
	if _weather_left <= 0: weather_now(["rain", "mist"].pick_random() if weather == "clear" else "clear")
	var t: float = Game.clock
	var i := 0
	while SKY[i + 1][0] <= t and i < SKY.size() - 2: i += 1
	var a: Array = SKY[i]
	var b: Array = SKY[i + 1]
	var f := smoothstep(0, 1, inverse_lerp(a[0], b[0], t))
	var mixc := func(k: int) -> Color: return Color(a[k]).lerp(Color(b[k]), f)
	night = clampf(1.0 - smoothstep(4.8, 6.4, t) + smoothstep(18.8, 20.3, t), 0, 1)
	rain = move_toward(rain, 1.0 if weather == "rain" else 0.0, delta * .12)
	var mist: float = move_toward(env.get_meta("mist", 0.0), 1.0 if weather == "mist" else 0.0, delta * .08)
	env.set_meta("mist", mist)
	# the moon takes over the same light while the sun is down
	var day := t > 5.4 and t < 19.6
	var u := inverse_lerp(5.4, 19.6, t) if day else inverse_lerp(19.6, 29.4, t if t > 12 else t + 24)
	var arc := lerpf(.12, .88, u) * PI
	var dir := Vector3(cos(arc), sin(arc) * .95, .42).normalized()
	sun.look_at_from_position(Vector3.ZERO, -dir)
	var swap := clampf(minf(u, 1 - u) * 14, 0, 1)
	sun.light_color = mixc.call(5)
	sun.light_energy = lerpf(a[6], b[6], f) * .8 * swap * (1 - rain * .55)
	var grey := Color("6f8290").lerp(Color("141c2c"), night)
	var hz: Color = mixc.call(2).lerp(grey, rain * .75)
	_sky.set_shader_parameter("top", mixc.call(1).lerp(grey * .7, rain * .8))
	_sky.set_shader_parameter("horizon", hz)
	_sky.set_shader_parameter("cloud", mixc.call(3).lerp(grey, rain * .6))
	_sky.set_shader_parameter("shade", mixc.call(4).lerp(grey * .6, rain * .7))
	_sky.set_shader_parameter("sun_col", sun.light_color)
	_sky.set_shader_parameter("sun_dir", dir)
	_sky.set_shader_parameter("cover", .42 + rain * .5 + mist * .15)
	_sky.set_shader_parameter("stars", night * (1 - rain))
	env.ambient_light_energy = lerpf(a[7], b[7], f) * .62 * (1 - rain * .15)
	var reg := region(focus)
	var fen := clampf(1.3 - Vector2(focus.x + 160, focus.z - 30).length() / 75.0, 0, 1)
	env.fog_light_color = mixc.call(8).lerp(grey, rain * .6).lerp(Color("7fa88a").lerp(Color("1d4a50"), night), fen * .5)
	env.fog_density = lerpf(.0015, .0045, rain) + mist * .010 + fen * .0045
	env.volumetric_fog_density = .0012 + .012 * mist + .010 * fen + .004 * rain
	for l in _lamps: l.light_energy = 2.6 * night
	_wind += delta * lerpf(1.0, 1.9, rain)
	RenderingServer.global_shader_parameter_set("wind_time", _wind)
	RenderingServer.global_shader_parameter_set("wind_power", lerpf(.8, 1.7, rain))
	RenderingServer.global_shader_parameter_set("wetness", rain)
	RenderingServer.global_shader_parameter_set("night", night)
	for m in _grass: m.set_shader_parameter("centre", focus)
	for k in _fx: _fx[k].global_position = focus + Vector3.UP * (11.0 if k in ["rain", "leaves"] else 2.5)
	_fx.pollen.emitting = night < .5 and rain < .3
	_fx.fireflies.emitting = night > .5 and rain < .3
	_fx.spores.emitting = fen > .25
	_fx.leaves.emitting = reg in ["forest", "vale"]
	_fx.rain.emitting = rain > .2
	var near_river := 1e9
	for p in info.river: near_river = minf(near_river, Vector2(focus.x - p[0], focus.z - p[1]).length())
	Sound.bed("forest", (1 - night) * (1 - rain * .7) * (.25 if reg == "crag" else .7) * (1 - fen * .6))
	Sound.bed("night", night * (1 - rain * .7) * .6)
	Sound.bed("fen", fen * .7)
	Sound.bed("crag", .7 if reg == "crag" else 0.0)
	Sound.bed("water", clampf(1.15 - near_river / 42.0, 0, .7))
	Sound.bed("rain", rain * .8)
