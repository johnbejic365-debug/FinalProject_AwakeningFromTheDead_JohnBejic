# Editing Guide — Awakening From The Dead (Godot 4)

Open `project.godot` in Godot 4.x, then open `scenes/main.tscn`. Before v59 this scene was an empty `Node2D`
(everything was created by code at run time), so the 2D editor showed a blank grey view. It now contains a real node tree.

## What you can edit visually (in the editor, no code)

| Node in `main.tscn` | What it controls | How to edit |
|---|---|---|
| `TitleBackground` (Sprite2D) | Title-menu art | Change `Texture`, `Position`, `Scale` in the Inspector |
| `World/Background` (Sprite2D) | Level art preview. At run time `main.gd` swaps its texture for each of the 6 areas (`BG_PATHS`) | Move it to frame the level; to change an area's art, replace the PNG in `assets/backgrounds/` (keep 1800x540) |
| `World/Ground` (StaticBody2D) + `CollisionShape2D` | The walkable floor. **The width of its RectangleShape2D is the level width** (`world_width`, also used for the camera limit and area exits) | Drag the shape handles, or edit `Size` in the Inspector |
| `World/PlayerStart` (Marker2D) | Where the player spawns / respawns | Drag the marker |
| `UI/Root/HUD` and its children | LV / XP / COINS / POTIONS / SOUL / HP labels, icons, frame, health bar | Select any child and move/resize it, change font size/colour in the Inspector |
| `UI/Root/DialoguePanel` (+ `Frame`, `Text`) | The ornate dialogue box | Move/resize, change font, or swap `Frame`'s texture. (The panel is hidden automatically when the game starts.) |
| `scenes/loading_screen.tscn` | Loading screen look and timings (`boot_time`, `new_game_time`, `area_change_time` are exported properties) | Edit in the editor |

Tip: set `DialoguePanel` visible/invisible with the eye icon to see the HUD behind it.


## Swap ANY sound, music, background, UI picture, sprite sheet or the font (data/game_assets.tres)
Open `res://data/game_assets.tres` in the Godot editor. The Inspector lists every asset the game loads from code, in groups:
Music and sounds / Backgrounds / Pause menu, HUD and UI art / Character, enemy and NPC sprite sheets / Font.
Drag a new file onto a slot (or click the slot > Load) and save (Ctrl+S): the game uses it from then on. Clearing a slot
falls back to the original file in `assets/`. Nothing in the code needs to change.
- Arrows, magic orbs (green / blue / purple) and the Soul Slash wave are PNGs in `assets/sprites/` too (`projectile_*.png`, `fx_soul_slash.png`); paint over them or point the slot at your own picture. Clear the slot to get the old drawn shapes back.

- The Wraith's attack: a glowing orb with rings swells at its hands (drawn in code, `scripts/fx_vortex.gd`), then it fires a spinning blue vortex with energy streaks trailing behind (`projectile.gd`, kind `vortex`) that collapses where it hits. The vortex picture is `assets/sprites/fx_wraith_vortex.png` (24 frames, 6 columns x 4 rows of 256 px), slot `fx_wraith_vortex` in `data/game_assets.tres`. Size: `VORTEX_SCALE` in `projectile.gd`. Clear the slot and the Wraith fires the plain blue orb instead.

- The Necromancer's attack: a purple orb with rings swells at his staff tip, then he fires a purple comet (dark core, bright rim, long flame tail with embers) that bursts in purple sparks where it hits. It is drawn in code (`projectile.gd`, kind `comet`, `_draw_comet`; `scripts/fx_arcane_burst.gd` for the burst). Size: `COMET_HEAD_R` and `COMET_TRAIL_POINTS` at the top of `projectile.gd`; colours are the `Color(...)` values inside `_draw_comet`.
- Sprite sheets: swapping the picture keeps the same frame grid (`scripts/sprite_defs.gd`, or the SpriteFrames in
  `scenes/characters/<name>.tscn`). Keep the same frame size / rows, or edit the animation there.
- Backgrounds must stay 1800x540 and the characters' feet stand at y=475.
- Loading-screen art and the HUD pieces placed in scenes (`main.tscn`, `loading_screen.tscn`) are edited in those scenes.
- New files: put them in `assets/<folder>/`, then run `python3 tools/assets/build_game_assets.py` to add their slots.

## What is still defined in code (edit the value, not the scene)

| Thing | File → name | Notes |
|---|---|---|
| Area names / background list | `scripts/main.gd` → `AREA_NAMES`, `BG_PATHS` | |
| Enemies per stage | `main.gd` → `BASE_ENEMY_COUNT` (6), `ENEMIES_PER_STAGE` (+1) | gives 6,7,8,9,10,11 |
| Which enemy kinds appear in each stage | `main.gd` → `ENEMY_POOLS` | |
| Enemy stats (HP, damage, speed, XP, coins, boss) | `scripts/enemy.gd` → `KINDS` | one line per enemy |
| Player stats, level-up formula | `scripts/player.gd` → `gain_xp()` and the variables at the top | |
| NPC positions and dialogue lines | `main.gd` → `_spawn_npcs()`, `_talk()` | |
| Memory fragment positions | `main.gd` → `_spawn_pickups()` | |
| HUD info bar (ENEMIES LEFT / MEMORIES / [E]), area name, pause/inventory/title menus | `main.gd` → `build_ui()` | drawn procedurally; constants such as `HUD_SCALE`, `DLG_W`, `DLG_Y` |
| Input map (keys) | Project → Project Settings → Input Map | |

## Regenerating `main.tscn`
`python3 tools/scene/build_main_scene.py` rewrites the scene from scratch (this would discard hand edits).
Normally just edit in the editor and save.

## Checking the project without Godot
`python3 tools/verify/verify_project.py` runs static checks (duplicate functions, missing files, expected scene nodes,
background sizes). Output of the last run is in `docs/VERIFICATION_REPORT.txt`.

## If something breaks
`main.gd` looks nodes up by path (e.g. `World/Ground`). If you rename or delete one, the game falls back to creating
it in code, so it will still run, but your editor changes to that node will no longer apply.


## v60: enemies, NPCs, memories and exits are now scene nodes
Open `scenes/main.tscn` → `World/Areas`. There is one group per level (`Area0` … `Area5`). Only `Area0` is visible in the editor; click the
eye icon on another area to see it (the previews are hidden automatically when the game runs).

| Node | What it is | Edit it by |
|---|---|---|
| `AreaN/Enemies/EnemyNN_<Kind>` (Marker2D + `Preview` sprite) | one enemy spawn; position = feet position | drag it; change `Metadata → kind` (Skeleton, Zombie, Slime, Ghoul, Bone Archer, Wraith, Undead Knight, Necromancer); duplicate (Ctrl+D) to add one, delete to remove |
| `Area5/Boss` | where the Grave King spawns (only after all other Area5 enemies are defeated) | drag it |
| `AreaN/NPCs/NPC_<Name>` | NPC or glowing interactable | drag it; edit `Metadata → text` for the dialogue, `display_name` is the name the code looks for (`_talk()` in main.gd) – do not rename it unless you also change `_talk()` |
| `AreaN/Memories/MemoryNN` | memory-fragment pickup | drag it |
| `AreaN/Exit` | walking past this x moves to the next area | drag it |

The number of enemies per stage is simply the number of markers in `Enemies`. If you delete a whole group, the old values in `main.gd`
(`ENEMY_POOLS`, `BASE_ENEMY_COUNT`, hard-coded NPC list) are used instead. Stats per enemy kind (HP, damage, speed) are still in `scripts/enemy.gd → KINDS`.

### Editing the art
Sprite sheets are plain PNG grids; frame size and rows are in `scripts/sprite_defs.gd`. Open them in Aseprite/Krita/GIMP, keep the grid, save, and Godot re-imports automatically.
Backgrounds must stay 1800x540. `docs/ASSET_MANIFEST.csv` lists every file and the tool to edit it with. There are no layered source files (.psd/.aseprite/.kra) in the repo — if you have them, add them in a `source_art/` folder.

### Regenerating the scene
`python3 tools/scene/build_main_scene.py` rewrites `main.tscn` and **discards editor changes**. After v60, edit in the editor instead and do not run it.


## v61: characters are Godot scenes, maps are nodes
* **Characters**: `scenes/characters/<name>.tscn` (skeleton, zombie, lysa, undead_warrior ...). Open one, select `Animated` (AnimatedSprite2D), open the **SpriteFrames** panel at the bottom.
  You can change the speed (fps), the loop flag, reorder / add / delete frames, and rename animations. **The game reads these values at run time** (`_sheet_from_scene()` in `scripts/anim_sprite.gd`): row, frame count, fps and loop of every animation come from the scene.
  Still in `sprite_defs.gd`: frame size, scale, foot position, sheet path. Constraint: an animation's frames must be consecutive cells of ONE row of the sheet starting at the left (that is how the game plays them). To use new art, replace the PNG with the same grid, or change the grid values in `sprite_defs.gd` and rebuild with `tools/scene/build_character_scenes.py` (this overwrites hand edits in the character scenes).
* **Maps**: `World/Areas/AreaN/Background` is the map art of that level; change its **Texture** in the Inspector (keep 1800 px wide, 540 high) and the game uses it. The same node previews the map in the editor (v62: all six areas are visible at the same time, stacked top to bottom in the 2D view; press F or use the mouse wheel / middle-mouse drag to move between them).
* **Enemies / NPCs on the map** are instances of the character scenes, so what you see in the editor is the real character.


## Showcase galleries (added)
`scenes/showcase/characters_gallery.tscn`, `maps_gallery.tscn`, `other_assets_gallery.tscn` show every character, map and UI asset in the 2D editor. See `docs/EDITABILITY_PROOF.md` for the demo steps.


## v63: flames, echo objects and name plates are scenes (no longer drawn in code)
These three things used to be painted by `main.gd` every frame, so they could not be selected or edited in the editor
(and the editor only showed a blue triangle for a memory fragment). They are now real scenes in `scenes/props/`:

| Scene | What it is | Edit it by |
|---|---|---|
| `memory_flame.tscn` | the animated blue flame of a memory fragment, plus its `[E]` label | `Flame` > SpriteFrames (speed, frames) or swap `assets/sprites/flame_blue_sheet.png` (8 frames of 48x64, feet at bottom centre); `EPrompt` = font/colour/text of the label |
| `echo_object.tscn` | Grave Echo / Memory Shrine / Ritual Record / Throne Key / Final Choice: `Shadow`, `Glow`, violet `Flame`, `Pedestal`, floating `Crystal`, 3 `Spark` nodes | change any node's Texture / colour / position; bob height, pulse and spark orbit are exported values on the root (`scripts/echo_object.gd`); pictures: `assets/ui/echo_pedestal.png`, `echo_crystal.png`, `assets/sprites/flame_violet_sheet.png`, `echo_glow.png` |
| `name_plate.tscn` | skull-cap name plate + `[E]` plate | `Left / Band / Right / Notch / EPlate` textures, `Title` and `EKey` font + colour; `title` is a property on the root. The band stretches to fit the name automatically (`scripts/name_plate.gd`, `@tool`, so you see it in the editor) |

* In `scenes/main.tscn` every memory marker now previews the real flame and every Grave Echo / shrine / record / key marker previews the real
  echo object, so the editor matches the game. Drag the marker to move it (the prop is spawned at the marker's x).
* `main.gd` instances these scenes (`MemoryFlameScene`, `EchoObjectScene`, `NamePlateScene`) and only toggles the prompts.
* The flame pictures were rendered from the old in-code pixel pattern by `tools/props/build_prop_assets.py`; after that they are ordinary PNGs - paint over them.
* The asset slots `echo_crystal`, `echo_pedestal`, `eplate`, `nameplate_*` were removed from `data/game_assets.tres`: those textures are now set in the scenes above.
* `scenes/showcase/other_assets_gallery.tscn` also shows the three prop scenes.

## v64: all menus, the info bar, the tutorial and the Soul Barrier are scene nodes too
Open `scenes/main.tscn` > `UI/Root`. These nodes now exist there and the game uses them (the old code that built them is only a fallback if a node is deleted):

| Node | What it is |
|---|---|
| `HUD`, `DialoguePanel` | (already scene nodes) top bar, HP bar, labels; NPC dialogue box |
| `InfoBar` (+ `Frame`, `Seg1-3`, `AreaLabel`) | the ENEMIES LEFT / MEMORIES / [E] interact bar and the area name |
| `Message` (+ `Frame`, `Label2`) | the red message banner |
| `MenuPanel` + `BtnNewGame/BtnContinue/BtnControls/BtnQuit` | title menu click areas (the art is in `assets/ui/title_screen.png`) |
| `PausePanel` + `Menu` + 4 buttons | pause menu (v65 design): `Menu` = painted banner + button frames (`assets/ui/pause_menu.png`, no text on the buttons); each `Btn*` is a real Button whose `text` is the caption, hover glow is its Hover style |
| `InventoryPanel` + `Frame`, texts, `BtnClose` | inventory / character page |
| `ControlsPanel` + `Art` | painted controls page |
| `EndPanel`, `LosePanel` (+ `Logo`, `Hint`) | ending background, YOU LOSE screen |

Panels that are hidden in the game (pause, inventory, controls, lose, end, menu) start with the eye icon off: click the eye in the Scene dock to see and edit them.
Every button has metadata `action` = the name of the function it calls (set in the Inspector > Metadata), so you can re-label, move or restyle buttons without touching code.
Textures for these live in the nodes themselves (the slots `pause_*`, `inventory_frame`, `controls_screen`, `you_lose` were removed from `game_assets.tres`).

Tutorial: `scenes/ui/tutorial_panel.tscn` (frame, `Title`, `Body`, `Hint`, progress bars `Bar` / `BarDone`) and `scenes/props/soul_barrier.tscn`
(glow layers, `Sparks` particles, label, and the `Wall` collision; move the root to move the wall). The step texts stay in `_build_steps()` of `scripts/tutorial.gd`.

### Still built by code (not scene nodes)
* The ornate red/steel frames behind the info bar and message banner (`_draw_banner`, `_draw_pixel_banner` in `main.gd`) and the HP-fill stretch (`_draw_hp_fill`).
* Enemy shadow + floating health bar and the "GRAVE KING" boss name (`enemy.gd` `_draw`), the player's small draws.
* Effects: projectiles, Soul Slash, vortex, arcane burst (`projectile.gd`, `fx_slash.gd`, `fx_vortex.gd`, `fx_arcane_burst.gd`) - they are drawn from shapes, not pictures.
* The ending screens' text and frames (built when an ending is reached), numbers such as enemy stats (`enemy.gd` KINDS, `player.gd`).
All pictures, fonts and sounds used by them are still swappable through `data/game_assets.tres`.


(v65) The old pause pictures `pause_title.png`, `pause_btn_normal.png`, `pause_btn_hover.png` are no longer used by the scene; they only serve the code fallback in `main.gd`.


## v66: bats and crows are scenes
Where they are: they fly across the top of every map (graveyard to final arena). Before they were created by `bats.gd` / `crows.gd` (deleted) and could not be seen in the editor.
| Scene | What |
|---|---|
| `scenes/props/bat.tscn`, `crow.tscn` | ONE flyer. The sheet is the Sprite2D texture (Hframes = frames); size, darkness, height, speed, flap speed and bobbing are Inspector values (script `flyer.gd`). The crow has a `Voice` child node = the caw sound. |
| `scenes/props/bats.tscn`, `crows.tscn` | the spawner of an area: `flyer_scene` and `counts` (how many in graveyard, village, forest, cave, castle, arena). |
In `scenes/main.tscn` > `World/Areas/Area0/Ambient` there are 2 crow and 2 bat preview copies so you can see and select them in the editor (they only sit still there; at runtime the spawner makes the real ones).
The slots `crow_sheet`, `crow_caw` were removed from `game_assets.tres`; set those in the scenes instead.

## Ending map (Rest In Peace) - editable in main.tscn
`World/Areas/Area6` (below the Final Arena in the 2D view) is the very last map, the ending.
* `Background` - swap the Texture (or move/scale/crop it). The game shows it filling the 960x540 screen, centred.
* `Hero` / `Marlock` - drag the markers to move the warrior and Elder Marlock; change the `Preview` scale to resize them.
* `ScreenFrame` (white box) is exactly what the player sees. Dialogue text is in data/final_dialogue.json.
