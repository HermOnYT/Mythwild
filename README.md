# Mythwild

A stylised 3D creature-collecting adventure for one player, built with Godot 4.8 (GDScript) and Blender 5.3 (Python). This is the first playable slice: one valley, six wildlings, four quests.

![Title](art/shots/title.png)
![Battle](art/shots/b_cragmaw_menu.png)

## Play

Clone with Git LFS, open `game/project.godot` in Godot 4.8 and press F5, or:

```
godot --path game --import     (first time only)
godot --path game
```

WASD move, mouse look, Shift run, Ctrl creep, Space jump, E interact, Tab party, M map, Esc settings. Gamepads are mapped but untested. In battle, press Space as a blow lands to brace.

## What is in the slice

- Valley of 512 m with village, forest, fen, meadow, lake, crag and waterfall; day and night, rain and mist.
- Six wildlings (Cindle, Scorchscale, Mossprig, Thornelope, Cragmaw, Maravane), each modelled, rigged and animated with 12 clips. Prismatic variants are 1 in 40.
- Wild creatures react by temper: calm, shy, bold or fierce. Creeping up unseen gives extra Focus.
- Turn-based battles on a Focus economy, with elements, statuses, bracing, chimes for capture, levels, moves and evolution.
- Party of four plus sanctuary, naming, wildling records, satchel, shop, quests, map, three save slots, graphics presets.
- Hidden Echo Shards, chests, foraging, and a melody puzzle at the ruins.

## Layout

| Path | What |
|---|---|
| `game/data/*.json` | Species, moves, types, items, spawns, quests, icons. Add content here first. |
| `game/src/rules.gd` | All battle and progression maths, no nodes |
| `game/src/game.gd` | Autoload: saved state, settings, input |
| `game/src/main.gd` | Flow between title, exploring, talking and battle |
| `game/src/world.gd`, `game/shaders/` | Terrain, props, water, sky, weather, grass |
| `game/src/battle.gd`, `fx.gd` | Battle direction, camera and effects |
| `game/src/places.gd` | People, shards, chests, foraging, puzzle |
| `game/src/ui/` | Interface |
| `art/scripts/`, `art/blend/` | Sources of every model, texture, map and sound |
| `art/ASSETS.md` | Asset register |

To add a wildling: write `art/scripts/<id>.py` (copy a similar one), run `bash art/build.sh <id>`, add it to `species.json` and `spawns.json`, add `cry_<id>`/`roar_<id>` in `audio.py`, then render its portrait with `-- --tour=portraits`. The rules test reports anything missing.

`art/build.sh` expects Blender at `../tools/blender/…`; edit the path at its top if yours differs.

## Checks

```
godot --headless --path game res://tests/test_rules.tscn    data, maths, saves, simulated battles
godot --headless --path game res://tests/test_play.tscn     plays the whole slice, about a minute
godot --path game -- --tour=title,start,party,sights,battle screenshots to user://
godot --path game -- --tour=start,party,perf                frame times per preset
python art/register.py                                      asset register, fails on unknown assets
```

Measured on a Radeon RX 9060 XT at 1080p, median frame: Light 2.6 ms, Balanced 5.0 ms, Beautiful 7.3 ms (worst of three places).

## Known issues

- Not tried on other hardware, and no exported build yet: it runs from Godot.
- No swimming. Deep water turns you back, so the Mirrormere islet is unreachable.
- Wildlings steer around obstacles with one ray, so they can still brush through thin props.
- Closing the window during a battle or conversation does not save; the last waystone or menu save stands.
- Godot reports a few leaked resources on exit, from particles still alive when it closes.
- Saves are plain JSON and can be edited.
