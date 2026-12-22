class_name Creature
extends Node3D
## A creature's body: model, materials, animation and voice. Knows nothing about battles or AI.

const CLIPS := ["idle", "idle2", "walk", "run", "turn", "jump", "attack", "cast", "hit", "guard", "victory", "faint"]
const HIT_AT := {"attack": .46, "cast": .55}  ## fraction of the clip when the blow lands
static var _shader: Shader = preload("res://shaders/creature.gdshader")

var sp := ""
var anim: AnimationPlayer
var mats: Array[ShaderMaterial] = []
var height := 1.0
var radius := .5
var hover := 0.0
var _once := ""


static func create(species_id: String, variant := false) -> Creature:
	var c := Creature.new()
	c.sp = species_id
	var d: Dictionary = Rules.species[species_id]
	c._build("res://assets/creatures/", d.model, d.scale, d.hue if variant else 0.0)
	c.height = d.height * d.scale
	c.radius = d.radius
	c.hover = d.get("float", 0.0)
	for m in c.mats: m.set_shader_parameter("sparkle", 1.0 if variant else 0.0)
	return c


static func person(model: String) -> Creature:
	var c := Creature.new()
	c._build("res://assets/characters/", model, 1.0, 0.0)
	c.height = 1.75
	return c


func _build(dir: String, model: String, s: float, hue: float) -> void:
	var body: Node3D = load(dir + model + ".glb").instantiate()
	body.scale = Vector3.ONE * s
	add_child(body)
	anim = body.find_children("*", "AnimationPlayer", true, false)[0]
	anim.playback_default_blend_time = .22
	anim.animation_finished.connect(_finished)
	for m: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
		for i in m.mesh.get_surface_count():
			var mat := ShaderMaterial.new()
			mat.shader = _shader
			mat.set_shader_parameter("hue", hue)
			if m.mesh.surface_get_material(i).resource_name == "body":
				mat.set_shader_parameter("textured", true)
				for t in ["albedo", "normal", "orm"]: mat.set_shader_parameter(t + "_tex", load("%s%s_%s.png" % [dir, model, t]))
			m.set_surface_override_material(i, mat)
			mats.append(mat)
		m.extra_cull_margin = 1.5
	loop("idle")
	anim.seek(randf() * 3.0)


func loop(clip: String, speed := 1.0) -> void:
	if _once != "": return
	if anim.current_animation != clip: anim.play(clip)
	anim.speed_scale = speed


## Plays a clip through and returns its length; the creature settles back to idle unless hold is set.
func once(clip: String, hold := false, speed := 1.0) -> float:
	_once = "hold" if hold else clip
	anim.stop(true)
	anim.play(clip, .12)
	anim.speed_scale = speed
	return anim.get_animation(clip).length / speed


func release() -> void:
	_once = ""
	loop("idle")


func _finished(_c: String) -> void:
	if _once != "hold": release()


func param(key: String, v: Variant) -> void:
	for m in mats: m.set_shader_parameter(key, v)


func flash(color: Color, time := .25) -> void:
	create_tween().tween_method(func(a: float): param("flash", Color(color, a)), .85, 0.0, time)


func dissolve(from: float, to: float, time: float, color := Color("ffc850")) -> Tween:
	param("dissolve_color", color)
	var t := create_tween()
	t.tween_method(func(v: float): param("dissolve", v), from, to, time)
	return t


func cry(loud := false) -> void:
	Sound.at(("roar_" if loud else "cry_") + sp, global_position, .9, randf_range(.95, 1.06))


func centre() -> Vector3:
	return global_position + Vector3.UP * height * .5
