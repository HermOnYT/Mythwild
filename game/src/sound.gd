extends Node
## Autoload "Sound": pooled effects, crossfading music, layered ambience.

const DIR := "res://assets/audio/"
var _pool: Array[AudioStreamPlayer] = []
var _pool3: Array[AudioStreamPlayer3D] = []
var _next := 0
var _music: Array[AudioStreamPlayer] = []
var _song := ""
var _beds: Dictionary = {}


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	for b in ["Music", "SFX"]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
	for i in 12:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		add_child(p)
		_pool.append(p)
		var q := AudioStreamPlayer3D.new()
		q.bus = "SFX"
		q.unit_size = 9
		q.max_distance = 70
		add_child(q)
		_pool3.append(q)
	for i in 2:
		var p := AudioStreamPlayer.new()
		p.bus = "Music"
		add_child(p)
		_music.append(p)
	apply()


func apply() -> void:
	for b in [["Master", "master"], ["Music", "music"], ["SFX", "sfx"]]:
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index(b[0]), linear_to_db(maxf(Game.settings[b[1]], .0001)))


func play(sfx: String, vol := 1.0, pitch := 1.0) -> void:
	_next = (_next + 1) % _pool.size()
	_start(_pool[_next], sfx, vol, pitch)


func at(sfx: String, where: Vector3, vol := 1.0, pitch := 1.0) -> void:
	_next = (_next + 1) % _pool3.size()
	_pool3[_next].position = where
	_start(_pool3[_next], sfx, vol, pitch)


func _start(p: Node, sfx: String, vol: float, pitch: float) -> void:
	p.stream = load(DIR + sfx + ".wav")
	p.volume_db = linear_to_db(vol)
	p.pitch_scale = pitch
	p.play()


func music(song: String, fade := 1.5) -> void:
	if song == _song: return
	_song = song
	var old := _music[0]
	_music.reverse()
	var now := _music[0]
	var t := create_tween().set_parallel()
	t.tween_property(old, "volume_db", -60.0, fade)
	t.chain().tween_callback(old.stop)
	if song == "": return
	var s: AudioStreamOggVorbis = load(DIR + "mus_%s.ogg" % song)
	s.loop = song != "victory"
	now.stream = s
	now.volume_db = -40.0
	now.play()
	create_tween().tween_property(now, "volume_db", 0.0, fade * .7)


## Ambient beds are always running; callers just move their volume (0..1) every frame.
func bed(name: String, vol: float) -> void:
	if not _beds.has(name):
		var p := AudioStreamPlayer.new()
		var s: AudioStreamOggVorbis = load(DIR + "amb_%s.ogg" % name)
		s.loop = true
		p.stream = s
		p.bus = "SFX"
		p.volume_db = -60
		add_child(p)
		p.play()
		_beds[name] = p
	_beds[name].volume_db = linear_to_db(maxf(lerpf(db_to_linear(_beds[name].volume_db), vol, .03), .0008))
