class_name Rules
## Pure game rules over plain dictionaries. No nodes, no input, so everything here is unit-testable.

static var types: Dictionary = _load("types")
static var moves: Dictionary = _load("moves")
static var species: Dictionary = _load("species")
static var items: Dictionary = _load("items")
static var spawns: Dictionary = _load("spawns")
static var quests: Dictionary = _load("quests")

const STATS := ["hp", "atk", "def", "mag", "res", "spd"]
const STAT_NAMES := {"hp": "Vitality", "atk": "Might", "def": "Guard", "mag": "Magic", "res": "Ward", "spd": "Swiftness"}
const RARITY := {"common": {"catch": 1.0, "color": "#c9d3c0"}, "uncommon": {"catch": .78, "color": "#7fce7a"}, "rare": {"catch": .5, "color": "#62b4f0"}}
const NATURES := {"Playful": ["spd", "def"], "Shy": ["res", "atk"], "Fiery": ["atk", "res"], "Curious": ["mag", "hp"], "Lazy": ["hp", "spd"], "Loyal": ["def", "mag"]}
const MAX_FOCUS := 6
const MAX_LEVEL := 50
const VARIANT_ODDS := 40  # one in this many wild creatures is prismatic


static func _load(name: String) -> Dictionary:
	var d = JSON.parse_string(FileAccess.get_file_as_string("res://data/%s.json" % name))
	assert(d is Dictionary, "data/%s.json is invalid" % name)
	return d


static func make(sp: String, level: int, rng := RandomNumberGenerator.new()) -> Dictionary:
	var c := {"sp": sp, "level": level, "xp": xp_for(level), "nick": "", "nature": NATURES.keys()[rng.randi() % NATURES.size()], "gift": {}, "variant": rng.randi() % VARIANT_ODDS == 0, "status": "", "bond": 0}
	for s in STATS:
		c.gift[s] = rng.randi_range(0, 15)
	c.moves = []
	for m in learnable(sp, level): learn(c, m)  # learn() guarantees a free move
	c.hp = stats(c).hp
	return c


static func name_of(c: Dictionary) -> String:
	return c.nick if c.nick != "" else species[c.sp].name


static func learnable(sp: String, level: int) -> Array:
	return species[sp].learn.filter(func(l): return l[0] <= level).map(func(l): return l[1])


static func stats(c: Dictionary) -> Dictionary:
	var out := {}
	for s in STATS:
		var v: float = (species[c.sp].base[s] * 2.0 + c.gift[s]) * c.level / 60.0
		v = v + 14 + c.level if s == "hp" else v + 5
		if NATURES[c.nature][0] == s: v *= 1.1
		if NATURES[c.nature][1] == s: v *= .92
		out[s] = int(v)
	return out


static func xp_for(level: int) -> int:
	return int(pow(level, 2.6) * 2.2)


static func effectiveness(atk: String, defs: Array) -> float:
	var m := 1.0
	for d in defs:
		if d in types[atk].beats: m *= 1.6
		elif atk == d or atk in types[d].beats: m *= .6
	return m


## Free moves are elementally neutral, so a bad match-up never costs you your fallback.
static func matchup(move: String, sp: String) -> float:
	return 1.0 if moves[move].cost == 0 else effectiveness(moves[move].type, species[sp].types)


## A battler wraps a creature with everything that only lasts for the battle.
static func battler(c: Dictionary) -> Dictionary:
	var s := stats(c)
	return {"c": c, "stats": s, "max": s.hp, "stage": {"atk": 0, "def": 0, "mag": 0, "res": 0, "spd": 0}, "focus": 3, "guard": false, "sleep": 0, "charm": 0.0}


static func stat(b: Dictionary, s: String) -> float:
	var n: int = b.stage[s]
	return b.stats[s] * ((2.0 + n) / 2.0 if n >= 0 else 2.0 / (2.0 - n))


static func usable(b: Dictionary) -> Array:
	return b.c.moves.filter(func(m): return moves[m].cost <= b.focus)


static func damage(a: Dictionary, d: Dictionary, move: String, rng: RandomNumberGenerator) -> Dictionary:
	var m: Dictionary = moves[move]
	if rng.randf() * 100 >= m.acc:
		return {"miss": true, "dmg": 0, "eff": 1.0, "crit": false}
	var phys: bool = m.kind == "phys"
	var ratio := stat(a, "atk" if phys else "mag") / maxf(stat(d, "def" if phys else "res"), 1)
	var eff := matchup(move, d.c.sp)
	var crit := rng.randf() < .08
	var v: float = ((a.c.level * .4 + 2) * m.pow * ratio / 38.0 + 2) * eff * rng.randf_range(.9, 1.0)
	if m.cost > 0 and m.type in species[a.c.sp].types: v *= 1.25
	if crit: v *= 1.6
	if a.c.status == "burn" and phys: v *= .7
	if d.guard: v *= .45
	return {"miss": false, "dmg": maxi(1, int(v)), "eff": eff, "crit": crit}


## Average damage, for the AI.
static func damage_guess(a: Dictionary, d: Dictionary, move: String) -> float:
	var phys: bool = moves[move].kind == "phys"
	return (a.c.level * .4 + 2) * moves[move].pow * stat(a, "atk" if phys else "mag") / maxf(stat(d, "def" if phys else "res"), 1) / 38.0 * matchup(move, d.c.sp)


## Applies stages; returns {stat: actual change}.
static func shift(b: Dictionary, by: Dictionary) -> Dictionary:
	var out := {}
	for s in by:
		var was: int = b.stage[s]
		b.stage[s] = clampi(was + int(by[s]), -4, 4)
		if b.stage[s] != was: out[s] = b.stage[s] - was
	return out


static func capture_chance(b: Dictionary, chime: String) -> float:
	var hurt: float = 1.0 - float(b.c.hp) / b.max
	var p: float = .34 * RARITY[species[b.c.sp].rarity].catch * items[chime].power * (1 + hurt * 1.7) * (1 + b.charm)
	if b.c.status == "lull": p *= 1.6
	elif b.c.status != "": p *= 1.25
	return clampf(p * (1 - maxf(b.c.level - 8, 0) * .008), .03, .97)


static func xp_reward(foe: Dictionary) -> int:
	var base := 0.0
	for s in STATS: base += species[foe.sp].base[s]
	return int(base * foe.level / 22.0 + 12)


## Returns {levels, learned}. New moves fill empty slots; otherwise they replace the weakest known one of the same cost class.
static func gain_xp(c: Dictionary, xp: int) -> Dictionary:
	var out := {"levels": 0, "learned": []}
	c.xp += xp
	while c.level < MAX_LEVEL and c.xp >= xp_for(c.level + 1):
		var before: int = stats(c).hp
		c.level += 1
		out.levels += 1
		if c.hp > 0: c.hp += stats(c).hp - before
		for l in species[c.sp].learn:
			if l[0] == c.level and not l[1] in c.moves:
				learn(c, l[1])
				out.learned.append(l[1])
	return out


static func learn(c: Dictionary, move: String) -> void:
	if c.moves.size() < 4:
		c.moves.append(move)
		return
	# always keep one free move, so a creature can never be left without an action
	var free: Array = c.moves.filter(func(m): return moves[m].cost == 0)
	var pool: Array = c.moves.filter(func(m): return moves[m].cost > 0 or free.size() > 1)
	pool.sort_custom(func(a, b): return moves[a].pow < moves[b].pow)
	c.moves[c.moves.find(pool[0])] = move


static func can_evolve(c: Dictionary) -> bool:
	return species[c.sp].has("evo") and c.level >= species[c.sp].evo.level


static func evolve(c: Dictionary) -> void:
	var frac: float = float(c.hp) / stats(c).hp
	c.sp = species[c.sp].evo.to
	c.hp = maxi(1, int(stats(c).hp * frac))


static func heal(c: Dictionary) -> void:
	c.hp = stats(c).hp
	c.status = ""


## Wild creatures weigh damage against cost, and brace when they are spent.
static func choose(a: Dictionary, d: Dictionary, rng: RandomNumberGenerator) -> String:
	var best := ""
	var top := -1.0
	for m in usable(a):
		var mv: Dictionary = moves[m]
		var v: float = mv.pow * matchup(m, d.c.sp) * mv.acc / 100.0
		if mv.kind == "status":
			v = 48.0
			if mv.has("status") and d.c.status != "": v = 0
			if mv.has("heal"): v = 120.0 if a.c.hp < a.max * .4 else 0.0
			if mv.has("self") and mv.self.values()[0] + a.stage[mv.self.keys()[0]] > 2: v = 0
			if mv.has("foe") and d.stage[mv.foe.keys()[0]] <= -2: v = 0
		elif damage_guess(a, d, m) >= d.c.hp: v += 200  # finish it
		v *= rng.randf_range(.55, 1.3)
		if v > top:
			top = v
			best = m
	return best


static func pick_spawn(region: String, night: bool, rain: bool, rng: RandomNumberGenerator) -> Array:
	var pool: Array = spawns[region].table.filter(func(e): return e[4] == "any" or e[4] == ("night" if night else "day") or (e[4] == "rain" and rain))
	var sum := 0.0
	for e in pool: sum += e[1]
	var r := rng.randf() * sum
	for e in pool:
		r -= e[1]
		if r <= 0: return [e[0], rng.randi_range(e[2], e[3])]
	return [pool[0][0], int(pool[0][2])]
