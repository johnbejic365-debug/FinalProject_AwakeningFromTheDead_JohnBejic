# Editability proof — how to show it in Godot (about 3 minutes)

Open `project.godot` in Godot 4.x. **The editor shows a blank grey view until a scene is opened** (this is what the
"[empty]" tab in the screen recording means). In the FileSystem dock, double-click one of the scenes below.

| Open this scene | What it shows | What to edit live |
|---|---|---|
| `scenes/showcase/characters_gallery.tscn` | All 16 characters (player, 5 NPCs, 9 enemies, boss) side by side, animated | Click one > right-click > *Open in Editor* > select `Animated` > **SpriteFrames** panel: change fps, loop, frames |
| `scenes/showcase/maps_gallery.tscn` | The 6 area backgrounds, title and loading art | Replace a PNG in `assets/backgrounds/` (keep 1800x540) |
| `scenes/showcase/other_assets_gallery.tscn` | Tiles, items sheet, HUD and UI images | Select a Sprite2D > change `Texture` in the Inspector |
| `scenes/main.tscn` | The real game scene: `World/Areas/Area0..5` hold enemy, NPC, memory and exit markers and the ground of every map | Drag any marker; change `metadata/kind`; Ctrl+D to duplicate; then press F5 |
| `scenes/characters/<name>.tscn` | One character | Same SpriteFrames editing as above. `scripts/anim_sprite.gd` reads these, so the change shows in the running game |

## Quick live test for the professor
1. Open `scenes/characters/skeleton.tscn`, select `Animated`, in SpriteFrames set `walk` speed from 12 to 4, save.
2. Press F5, start a game: the skeleton walks visibly slower.
3. In `scenes/main.tscn`, drag `World/Areas/Area0/Enemies/Enemy01_Skeleton` somewhere else and run again.

## Honest limits
- The three `showcase` scenes are viewing/editing galleries; gameplay data lives in `main.tscn` and `scenes/characters/`.
- The player and enemies are still spawned by `scripts/main.gd` at run time (their look comes from the character scenes).
- These scenes were written and checked statically (paths, ids, node names). They were **not opened in Godot here**,
  so open each once before the defense and fix anything the Output panel reports.
- Keep dated screenshots of your own edits.
- Regenerate galleries with `python3 tools/scene/build_gallery_scenes.py` (overwrites hand edits to those three scenes).
