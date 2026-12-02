# Where to edit everything (v75)

| What | Where | How |
|---|---|---|
| Enemy stats (HP, damage, speed, XP, coins, ranges, cooldowns) | `data/game_config.json` > `enemies` | Change a number, save, press F5. Only list the keys you want to change. |
| Player stats, movement, dash, attack timing, level-up | `data/game_config.json` > `player` | Same. |
| Area names, which enemies appear per stage | `data/game_config.json` > `areas` | Same. |
| NPC dialogue, item messages | `data/game_config.json` > `text` | Same. |
| **Final scene: Undead Warrior talking with Elder Marlock** (every line, who says it, how many) + the Rest In Peace card title/text | `data/final_dialogue.json` | Edit text, add or delete `{ "speaker", "text" }` blocks in `lines`, save, press F5. |
| Every sound, music track, background, UI picture, sprite sheet, font | `data/game_assets.tres` (Godot Inspector) | Drop a new file on a slot. |
| Enemy / NPC / memory / exit positions, enemy kinds, map art per area | `scenes/main.tscn` > `World/Areas` | Drag markers, change Texture. |
| Animations (fps, loop, frame order) | `scenes/characters/*.tscn` > SpriteFrames | Edit in the SpriteFrames panel. |
| HUD, menus, dialogue box, loading screen | `scenes/main.tscn` > `UI/Root`, `scenes/loading_screen.tscn` | Inspector. |
| Sprite sheets, backgrounds, audio files themselves | `assets/` | Edit in Aseprite / Krita / GIMP / Audacity, keep the same grid and 1800x540 backgrounds. |

## Still drawn or hard-coded in scripts
Projectile and effect shapes (`projectile.gd`, `fx_*.gd`), the ornate banner frames behind the info bar and message (`main.gd` `_draw_banner`), enemy health bars, tutorial step text (`tutorial.gd` `_build_steps()`), and the sound/volume tables at the top of `enemy.gd`.

## Not tested in Godot
This version was edited without running Godot. Open the project once, press F5, play through one area, and check the Output panel for errors. If `game_config.json` is deleted or broken the game falls back to the built-in values.

## Pause menu (v74)
The pause screen now uses the new silver/red design. Everything is editable in `scenes/main.tscn` > `UI/Root/PausePanel`:
`Menu` (TextureRect = the painted banner and button frames, `assets/ui/pause_menu.png`, no text baked in), and four real `Button` nodes
(`BtnResume`, `BtnSave`, `BtnControls`, `BtnMainMenu`) whose `text`, font, font size, colours, hover style and position you change in the Inspector.
The original mockup with the words baked in is kept at `assets/ui/source/pause_menu_mockup_with_text.png`; the previous purple version is `assets/ui/pause_menu_previous_purple.png.bak`.
Panel is hidden by default: click its eye icon in the Scene dock to see it in the 2D editor.

## v75 - remaining gaps closed
- `data/game_assets.tres` now has a slot for every sound and picture the code loads: added the six area music tracks
  (`graveyard_ambience`, `village_ambience`, `forest_ambience`, `cave_ambience`, `castle_ambience`, `arena_ambience`),
  `pause_title`, `pause_btn_normal`, `pause_btn_hover`, `inventory_frame`, `controls_screen` and `you_lose`. 85 slots in total.
  An empty slot still falls back to the original file.
- Area music volume: `data/game_config.json` > `audio` > `area_music_db` (per area 0-5, in dB).
- Pictures that live inside scenes are edited on their node, not in the slot list: crow / bat / flame / echo sprites and the
  crow caw (`scenes/props/*.tscn`), nameplates and the E-plate (`scenes/props/name_plate.tscn`), loading screen art and bar
  (`scenes/loading_screen.tscn`).
- Last two maps: `World/Areas/Area4` (Cursed Castle, boss = Undead Knight) and `World/Areas/Area5` (Final Arena, boss = Grave King)
  have the same editable `Background`, `GroundLine`, `Enemies`, `Boss`, `Exit` nodes as the first four. Elder Marlock appears in
  the Final Arena at run time after the Grave King falls (the farewell conversation: `data/final_dialogue.json`).
- Not run in Godot here: open the project once, press F5, and check the Output panel before presenting.
