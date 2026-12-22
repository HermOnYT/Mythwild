extends Node
## Autoload "Game": everything that is saved, plus settings and input bindings.

signal changed           ## party, bag, quests or dex moved; UI refreshes
signal toast(text: String, icon: String)
signal quest_moved(id: String)

const PARTY_MAX := 4
const SLOTS := 3
const VERSION := 1
const ACTIONS := {
	"forward": [KEY_W, KEY_UP], "back": [KEY_S, KEY_DOWN], "left": [KEY_A, KEY_LEFT], "right": [KEY_D, KEY_RIGHT], "jump": [KEY_SPACE], "sprint": [KEY_SHIFT], "sneak": [KEY_CTRL, KEY_C],
	"interact": [KEY_E], "menu": [KEY_TAB, KEY_I], "map": [KEY_M], "pause": [KEY_ESCAPE], "ok": [KEY_ENTER, KEY_E, KEY_SPACE], "cancel": [KEY_ESCAPE, KEY_BACKSPACE]}
const PAD := {"jump": JOY_BUTTON_A, "interact": JOY_BUTTON_X, "ok": JOY_BUTTON_A, "cancel": JOY_BUTTON_B, "menu": JOY_BUTTON_Y, "pause": JOY_BUTTON_START, "map": JOY_BUTTON_BACK, "sneak": JOY_BUTTON_RIGHT_STICK, "sprint": JOY_BUTTON_LEFT_STICK}
const AXES := {"forward": [JOY_AXIS_LEFT_Y, -1], "back": [JOY_AXIS_LEFT_Y, 1], "left": [JOY_AXIS_LEFT_X, -1], "right": [JOY_AXIS_LEFT_X, 1], "look_left": [JOY_AXIS_RIGHT_X, -1], "look_right": [JOY_AXIS_RIGHT_X, 1], "look_up": [JOY_AXIS_RIGHT_Y, -1], "look_down": [JOY_AXIS_RIGHT_Y, 1]}

var party: Array = []
var box: Array = []
var bag: Dictionary = {}
var coins := 0
var dex: Dictionary = {}      ## species -> {seen, caught}
var quests: Dictionary = {}   ## id -> {stage, n, done}
var flags: Dictionary = {}
var pos := Vector3(-8, 8, 104)
var clock := 8.5              ## hour of day
var playtime := 0.0
var slot := 0
var save_dir := "user://"
var settings := {"quality": 2, "fullscreen": false, "vsync": true, "master": .8, "music": .6, "sfx": .8, "sensitivity": 1.0, "invert": false, "fov": 65.0, "text_speed": 1.0}


func _ready() -> void:
	for a in ACTIONS.keys() + AXES.keys():
		if not InputMap.has_action(a): InputMap.add_action(a, .3)
		for k in ACTIONS.get(a, []):
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(a, e)
		if PAD.has(a):
			var b := InputEventJoypadButton.new()
			b.button_index = PAD[a]
			InputMap.action_add_event(a, b)
		if AXES.has(a):
			var m := InputEventJoypadMotion.new()
			m.axis = AXES[a][0]
			m.axis_value = AXES[a][1]
			InputMap.action_add_event(a, m)
	var f := ConfigFile.new()
	if f.load("user://settings.cfg") == OK:
		for k in settings: settings[k] = f.get_value("settings", k, settings[k])


func save_settings() -> void:
	var f := ConfigFile.new()
	for k in settings: f.set_value("settings", k, settings[k])
	f.save("user://settings.cfg")


func new_game() -> void:
	party = []; box = []; dex = {}; flags = {}; coins = 40; clock = 8.5; playtime = 0.0; pos = Vector3(-8, 8, 104)
	bag = {"reedchime": 10, "salve": 3, "sweetberry": 2}
	quests = {"first_light": {"stage": 0, "n": 0, "done": false}}
	changed.emit()


func lead() -> Dictionary:
	for c in party:
		if c.hp > 0: return c
	return {}


func give(item: String, n := 1, quiet := false) -> void:
	bag[item] = bag.get(item, 0) + n
	if bag[item] <= 0: bag.erase(item)
	if n > 0 and not quiet: toast.emit("%s%s" % [Rules.items[item].name, " ×%d" % n if n > 1 else ""], item)
	changed.emit()


func see(sp: String) -> void:
	if not dex.has(sp):
		dex[sp] = {"seen": 1, "caught": 0}
		toast.emit("New entry: %s" % Rules.species[sp].name, "wildlings")
		changed.emit()


func add_creature(c: Dictionary) -> bool:
	see(c.sp)
	dex[c.sp].caught += 1
	var fits := party.size() < PARTY_MAX
	(party if fits else box).append(c)
	changed.emit()
	return fits


func heal_party() -> void:
	for c in party: Rules.heal(c)
	changed.emit()


## Quests advance on named events, so world code never needs to know quest layout.
func event(what: String, n := 1) -> void:
	for id in quests.keys():
		var q: Dictionary = quests[id]
		if q.done: continue
		var stages: Array = Rules.quests[id].stages
		var s: Array = stages[q.stage]
		if s[0] != what: continue
		q.n += n
		if q.n < (s[2] if s.size() > 2 else 1):
			quest_moved.emit(id)
			continue
		q.stage += 1
		q.n = 0
		if q.stage >= stages.size():
			q.stage = stages.size() - 1
			q.done = true
			for i in Rules.quests[id].reward: give(i, int(Rules.quests[id].reward[i]))
			coins += int(Rules.quests[id].coins)
		quest_moved.emit(id)
	changed.emit()


func start_quest(id: String) -> void:
	if not quests.has(id):
		quests[id] = {"stage": 0, "n": 0, "done": false}
		quest_moved.emit(id)
		changed.emit()


func stage(id: String) -> String:
	if not quests.has(id) or quests[id].done: return ""
	return Rules.quests[id].stages[quests[id].stage][0]


func save_path(s: int) -> String:
	return save_dir.path_join("save%d.json" % s)


func save(s := slot) -> bool:
	slot = s
	var data := {"version": VERSION, "party": party, "box": box, "bag": bag, "coins": coins, "dex": dex, "quests": quests, "flags": flags, "pos": [pos.x, pos.y, pos.z], "clock": clock, "playtime": playtime, "when": Time.get_datetime_string_from_system(false, true)}
	# write beside the old save, then swap, so a crash can never leave a half-written file
	var tmp := save_path(s) + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null: return false
	f.store_string(JSON.stringify(data))
	var ok := f.get_error() == OK
	f.close()
	return ok and DirAccess.rename_absolute(tmp, save_path(s)) == OK


func peek(s: int) -> Dictionary:
	if not FileAccess.file_exists(save_path(s)): return {}
	var d = JSON.parse_string(FileAccess.get_file_as_string(save_path(s)))
	return d if d is Dictionary and d.get("version") == VERSION and d.has("party") else {}


func load_slot(s: int) -> bool:
	var d := peek(s)
	if d.is_empty(): return false
	slot = s; bag = d.bag; coins = int(d.coins); dex = d.dex; quests = d.quests; flags = d.flags; clock = d.clock; playtime = d.playtime
	pos = Vector3(d.pos[0], d.pos[1], d.pos[2])
	party = d.party.filter(func(c): return Rules.species.has(c.sp)); box = d.box.filter(func(c): return Rules.species.has(c.sp))
	for c in party + box:  # JSON has only floats
		for k in ["level", "xp", "hp", "bond"]: c[k] = int(c[k])
	for i in bag: bag[i] = int(bag[i])
	for q in quests.values():
		q.stage = int(q.stage); q.n = int(q.n)
	changed.emit()
	return true
